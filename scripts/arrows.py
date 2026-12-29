"""Extend the shafts of the existing three-cell arrow outlines."""

import argparse
from pathlib import Path
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from outlines import glyph_xml, read_outline

ROOT = Path(__file__).resolve().parents[1] / "ligature"


def recipes():
    for shaft in ("hyphen", "equal"):
        for left, right in [([], ["greater"]), (["less"], []), (["less"], ["greater"])]:
            def name(count):
                return "_".join(left + [shaft] * count + right) + ".liga"

            start = 3 - len(left) - len(right)
            for count in range(start + 1, 5):
                yield name(start), name(count), count - start, 2 if shaft == "hyphen" else 4


def extend(source, target, cells, expected_edges):
    width, original = read_outline(source)
    outline = RecordingPen()
    original.draw(outline)
    pen = T2CharStringPen(None, None)
    # The drawing origin is the final cell. Move only the left half of
    # the drawing, preserving both heads, stroke thickness and italic slant.
    split = -width / 2
    crossings = 0
    for op, points in outline.value:
        if op == "closePath":
            x, y = first
        elif op in ("moveTo", "lineTo"):
            (x, y), = points
        else:
            raise ValueError(f"{source}: unsupported {op}")
        if op == "moveTo":
            first = (x, y)
        elif (previous[0] < split) != (x < split):
            if abs(previous[1] - y) > 1:
                raise ValueError(f"{source}: cut would distort an angled edge")
            crossings += 1
        previous = (x, y)
        if op == "closePath":
            pen.closePath()
        else:
            shifted = x - cells * width if x < split else x
            getattr(pen, op)((shifted, y))
    if crossings != expected_edges:
        raise ValueError(f"{source}: expected {expected_edges} shaft edges, got {crossings}")
    return glyph_xml(target, width, pen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify committed outlines without writing")
    args = parser.parse_args()
    count = 0
    for directory in sorted(ROOT.glob("*/glyphs")):
        if (directory.parent / "generated").exists():
            continue  # weights.py transforms complete sets, including these arrows.
        for source, target, cells, edges in recipes():
            path = directory / (target + ".xml")
            xml = extend(directory / (source + ".xml"), target, cells, edges)
            if args.check:
                if not path.exists() or path.read_text() != xml:
                    raise SystemExit(f"Missing or stale: {path}")
            else:
                path.write_bytes(xml.encode())
            count += 1
    print(f"{count} arrows {'verified' if args.check else 'generated'}")


if __name__ == "__main__":
    main()
