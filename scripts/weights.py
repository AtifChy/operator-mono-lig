"""Derive standard XLight, Medium and Bold XMLs from existing ligature designs."""

import argparse
import json
from pathlib import Path

import pathops
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen

from outlines import glyph_xml, read_outline

ROOT = Path(__file__).resolve().parents[1] / "ligature"
WEIGHTS = {"XLight": 200, "Medium": 500, "Bold": 700}


def thin(outline, pen):
    # The standard Light and XLight '=' stems measure 52 and 38 units.
    # Subtract seven units on each side, including the edges of counters.
    path = pathops.Path()
    outline.draw(path.getPen())
    path.simplify()
    stroke = pathops.Path(path)
    stroke.stroke(14, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 3)
    reduced = pathops.op(path, stroke, pathops.PathOp.DIFFERENCE)
    if not 0 < reduced.area < path.area:
        raise ValueError("Invalid XLight outline")
    reduced.draw(pen)


def files(weight, italic):
    suffix = "Italic" if italic else ""
    style = weight + suffix
    face = "OperatorMonoLig-" + style
    light = ROOT / ("OperatorMonoLig-Light" + suffix) / "glyphs"
    source = light if weight == "XLight" else ROOT / ("OperatorMonoSSmLig-" + style) / "glyphs"
    width, _ = read_outline(light / "equal_equal.liga.xml")
    bold = weight == "Bold"
    windows_style = ("Bold " + suffix).strip() if bold else suffix or "Regular"
    yield "generated", "Regenerate with python scripts/weights.py\n"
    yield "names.json", json.dumps({
        "fontName": face,
        "familyName": "Operator Mono Lig",
        "foundry": "H&Co",
        "version": "1.200",
        "fontStyle": weight + (" Italic" if italic else ""),
        "windowsFontStyle": windows_style,
    }, indent=2) + "\n"
    mac = int(bold) + 2 * int(italic)
    selection = 32 * int(bold) + int(italic) or 64
    yield "config.xml", f"""<ttFont>
    <head><macStyle value="00000000 {mac:08b}"/></head>
    <OS_2>
        <fsSelection value="00000000 {selection:08b}"/>
        <usWeightClass value="{WEIGHTS[weight]}"/>
    </OS_2>
</ttFont>
"""
    for template in sorted(light.glob("*.xml")):
        if ".run." in template.name:
            continue  # runs.py derives each face's segments from its own arrows.
        target = "glyphs/" + template.name
        if not template.name.endswith(".liga.xml"):
            # Blank cells and Powerline symbols already have standard metrics.
            yield target, template.read_text()
            continue
        if "." in template.name.removesuffix(".liga.xml"):
            continue  # Legacy numbered alternates are excluded by index.js.
        original_width, outline = read_outline(source / template.name)
        pen = T2CharStringPen(None, None)
        if weight == "XLight":
            thin(outline, pen)
        else:
            scale = width / original_width
            outline.draw(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
        yield target, glyph_xml(template.stem, width, pen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for weight in WEIGHTS:
        for italic in (False, True):
            face = ROOT / ("OperatorMonoLig-" + weight + ("Italic" if italic else ""))
            outputs = dict(files(weight, italic))
            for name, text in outputs.items():
                path = face / name
                if args.check:
                    if not path.exists() or path.read_text() != text:
                        raise SystemExit(f"Missing or stale: {path}")
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(text.encode())
            print(face.name, sum(n.endswith(".liga.xml") for n in outputs), "ligatures")


if __name__ == "__main__":
    main()
