import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from scripts.shaping import check_font, generated_sequences, run_cases, sequences
from fontTools.agl import UV2AGL

ROOT = Path(__file__).resolve().parents[1]


def test_standard_weights_share_default_sequences():
    root = ROOT / "ligature"
    reference = sequences(root, "OperatorMonoLig-Book")
    assert reference
    for weight in ("XLight", "Light", "Book", "Medium", "Bold"):
        for suffix in ("", "Italic"):
            face = "OperatorMonoLig-" + weight + suffix
            assert sequences(root, face) == reference, face


def test_reference_is_covered_without_duplicate_sequences():
    reference = set((ROOT / "definitions/fira-code-6.2.txt").read_text().splitlines())
    for face in (ROOT / "ligature").iterdir():
        if not (face / "glyphs").is_dir():
            continue
        fixed = [text for _, text in sequences(face.parent, face.name)]
        assert len(set(fixed)) == len(fixed)
        assert reference <= set(fixed) | {s for s, _ in run_cases()} | {"0xF"}


def build_font(path, cases, omit_target=None, glyphs=None):
    components = {name for target, _ in cases for name in target.removesuffix(".liga").split("_")}
    targets = {name for name, _ in cases if name != omit_target}
    hex_chars = "0123456789abcdefABCDEFGx"
    if glyphs:
        components.update(UV2AGL[ord(c)] for c in hex_chars)
        components.add("multiply")
    names = [".notdef", *sorted(components)]
    names += sorted({p + ".spacer" for target in targets
                     for p in target.removesuffix(".liga").split("_")[:-1]})
    names += sorted(targets)
    segments = sorted(p.stem for p in glyphs.glob("*.run.*.xml")) if glyphs else []
    if glyphs:
        segments += ["numbersign.run." + part for part in ("start", "middle", "end")]
    names += segments
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(names)
    pen = TTGlyphPen(None)
    glyph = pen.glyph()
    fb.setupGlyf({name: glyph for name in names})
    metrics = {name: (600, 0) for name in names}
    if glyphs:
        generated = {name for name, _ in generated_sequences()}
        generated.update(name for name in segments if name.startswith("numbersign.run."))
        generated.update(part + ".spacer" for name, _ in generated_sequences()
                         for part in name.split("_")[:-1])
        cell = int(ET.parse(glyphs / "equal_equal.liga.xml").getroot().attrib["width"])
        for name in names:
            if name in generated and not (glyphs / (name + ".xml")).exists():
                metrics[name] = (cell, 0)
            elif name.endswith((".spacer", ".liga")) or name in segments:
                attrs = ET.parse(glyphs / (name + ".xml")).getroot().attrib
                assert attrs["name"] == name
                metrics[name] = (int(attrs["width"]), int(attrs["lsb"]))
            else:
                metrics[name] = (cell, 0)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    cmap = {
        ord(char): component
        for target, text in cases
        for component, char in zip(target.removesuffix(".liga").split("_"), text)
    }
    if glyphs:
        cmap.update({ord(c): UV2AGL[ord(c)] for c in hex_chars})
    fb.setupCharacterMap(cmap)
    fb.setupNameTable({"familyName": "Shaping Test", "styleName": "Regular"})
    fb.setupOS2()
    fb.setupPost()
    fb.setupMaxp()

    feature_input = [
        {"name": name, "glyph": name} for name, _ in cases if name != omit_target
    ]
    feature_input.extend({"name": name, "glyph": name} for name in segments)
    js = """const fs=require('fs'); const {gencalt}=require('./calt.js');
    process.stdout.write(gencalt(JSON.parse(fs.readFileSync(0,'utf8')), {hex: process.argv[1]==='yes'}));"""
    result = subprocess.run(
        ["node", "-e", js, "yes" if glyphs else "no"], cwd=ROOT, input=json.dumps(feature_input),
        text=True, capture_output=True, check=True,
    )
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

    addOpenTypeFeaturesFromString(fb.font, result.stdout)
    fb.save(path)


def test_real_calt_generator_shapes_all_face_default_sequences(tmp_path):
    xml_root = ROOT / "ligature"
    faces = sorted(
        path.name for path in xml_root.iterdir()
        if path.is_dir() and sequences(xml_root, path.name)
    )
    assert faces
    for face in faces:
        cases = sequences(xml_root, face)
        font_path = tmp_path / f"{face}.ttf"
        build_font(font_path, cases, glyphs=xml_root / face / "glyphs")
        passed, failed = check_font(font_path, xml_root)
        assert passed == len(cases) + len(list(run_cases())) + 5
        assert failed == 0


def test_missing_expected_glyph_fails(tmp_path):
    xml_root = tmp_path / "xml"
    glyphs = xml_root / "TestFace" / "glyphs"
    glyphs.mkdir(parents=True)
    (glyphs / "less_equal.liga.xml").touch()
    font_path = tmp_path / "TestFace.ttf"
    build_font(font_path, [("less_equal.liga", "<=")], omit_target="less_equal.liga")

    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "shaping.py"),
         "--xml-root", str(xml_root), str(font_path)],
        cwd=ROOT, text=True, capture_output=True,
    )
    assert result.returncode == 1
    assert "missing expected glyph less_equal.liga" in result.stdout
