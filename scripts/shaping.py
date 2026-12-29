#!/usr/bin/env python3
"""Regression-check calt ligatures in locally built font files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from fontTools.agl import AGL2UV, UV2AGL
from fontTools.ttLib import TTFont
import uharfbuzz as hb

REGISTRY = Path(__file__).resolve().parents[1] / "definitions" / "operators.txt"


def generated_sequences():
    for text in REGISTRY.read_text().split():
        yield "_".join(UV2AGL[ord(c)] for c in text) + ".liga", text


def sequences(xml_root: Path, face: str) -> list[tuple[str, str]]:
    """Return (target glyph name, source text) for one font face."""
    result = []
    for path in sorted((xml_root / face / "glyphs").glob("*.liga.xml")):
        name = path.name.removesuffix(".liga.xml")
        parts = name.split("_")
        if parts and all(part in AGL2UV for part in parts):
            result.append((name + ".liga", "".join(chr(AGL2UV[p]) for p in parts)))
    if (xml_root / face / "glyphs" / "equal.run.start.xml").exists():
        result.extend(generated_sequences())
    return result


def shape(font, text: str, enabled: bool):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, {"calt": enabled})
    return [(info.codepoint, pos.x_advance) for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions)]


def run_cases():
    for length in (5, 6, 25, 128, 1024):
        yield "#" * length, (["numbersign.run.start"] +
                             ["numbersign.run.middle"] * (length - 2) +
                             ["numbersign.run.end"])
    for char, stem, minimum in (("-", "hyphen", 3), ("=", "equal", 4)):
        for left, right in (("", ""), ("<", ""), ("", ">"), ("<", ">")):
            # Existing arrow drawings cover shafts through four characters.
            for length in (5 if left or right else minimum, 6, 21, 22, 24, 128):
                text = left + char * length + right
                parts = ["left" if left else "start"]
                parts += ["middle"] * (len(text) - 2)
                parts += ["right" if right else "end"]
                yield text, [f"{stem}.run.{part}" for part in parts]


def check_font(font_path: Path, xml_root: Path) -> tuple[int, int]:
    cases = sequences(xml_root, font_path.stem)
    if not cases:
        print(f"FAIL {font_path}: no default ligature XML sequences for face {font_path.stem}", file=sys.stderr)
        return 0, 1
    with TTFont(font_path) as font:
        order = font.getGlyphOrder()
    hb_font = hb.Font(hb.Face(font_path.read_bytes()))
    glyph_ids = {name: gid for gid, name in enumerate(order)}
    passed = failed = 0
    for target, text in cases:
        if target not in glyph_ids:
            print(f"FAIL {font_path.name}: missing expected glyph {target}")
            failed += 1
            continue
        plain, enabled = shape(hb_font, text, False), shape(hb_font, text, True)
        expected = glyph_ids[target]
        prefix = target.removesuffix(".liga").split("_")[:-1]
        spacers = [glyph_ids.get(p + ".spacer") for p in prefix]
        if len(plain) != len(text) or len(enabled) != len(plain):
            print(f"FAIL {font_path.name}: {text!r} changed glyph count")
            failed += 1
        elif plain == enabled or [gid for gid, _ in enabled[:-1]] != spacers:
            print(f"FAIL {font_path.name}: {text!r} did not substitute expected spacers")
            failed += 1
        elif enabled[-1][0] != expected:
            print(f"FAIL {font_path.name}: {text!r} ended in glyph ID {enabled[-1][0]}, expected {expected} ({target})")
            failed += 1
        elif len({advance for _, advance in plain + enabled}) != 1:
            print(f"FAIL {font_path.name}: {text!r} does not preserve uniform advances")
            failed += 1
        else:
            print(f"PASS {font_path.name}: {text!r} -> {target} ({expected})")
            passed += 1
    if (xml_root / font_path.stem / "glyphs" / "equal.run.start.xml").exists():
        for text in ("0xF", "0xff", "0x2", "0x", "0xG"):
            expected = shape(hb_font, text, False)
            if len(text) > 2 and text[2] in "0123456789abcdefABCDEF":
                expected[1] = (glyph_ids.get("multiply"), expected[1][1])
            if shape(hb_font, text, True) == expected:
                passed += 1
                print(f"PASS {font_path.name}: {text!r}")
            else:
                failed += 1
                print(f"FAIL {font_path.name}: {text!r} hex context")
        for text, names in run_cases():
            plain = shape(hb_font, text, False)
            enabled = shape(hb_font, text, True)
            expected = [(glyph_ids.get(name), advance)
                        for name, (_, advance) in zip(names, plain)]
            if len(plain) != len(text) or enabled != expected:
                print(f"FAIL {font_path.name}: {text!r} incorrect run or advances")
                failed += 1
            else:
                print(f"PASS {font_path.name}: {text!r}")
                passed += 1
    return passed, failed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", nargs="+", type=Path, help="selected built OTF/TTF faces")
    parser.add_argument("--xml-root", type=Path, default=Path("ligature"),
                        help="root containing face-name/glyphs/*.liga.xml")
    args = parser.parse_args(argv)
    failures = 0
    for path in args.fonts:
        if not path.is_file():
            print(f"FAIL missing font: {path}", file=sys.stderr)
            failures += 1
            continue
        try:
            _, failed = check_font(path, args.xml_root)
            failures += failed
        except (OSError, RuntimeError) as exc:
            print(f"FAIL {path}: {exc}", file=sys.stderr)
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
