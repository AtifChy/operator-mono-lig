"""Make one-cell divider and arrow segments from each face's arrow outlines."""

import argparse
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen

from outlines import glyph_xml, read_outline


def arrowhead(source, left):
    width, outline = read_outline(source)
    recording = RecordingPen()
    outline.draw(recording)
    if any(op not in ("moveTo", "lineTo", "closePath") for op, _ in recording.value):
        raise ValueError(f"{source}: expected straight edges")
    if sum(op == "moveTo" for op, _ in recording.value) != 1:
        raise ValueError(f"{source}: expected a single contour")
    points = [(x + (2 * width if left else 0), y)
              for _, args in recording.value for x, y in args]
    # Cut each head at its inner cell boundary. The crossings also
    # give the exact vertical spans of this face's one or two bars.
    head, heights = [], []
    boundary = width if left else 0
    for (x, y), (nx, ny) in zip(points, points[1:] + points[:1]):
        if (x < boundary) == left:
            head.append((x, y))
        if (x < boundary) != (nx < boundary):
            if y != ny:
                raise ValueError(f"{source}: non-horizontal shaft")
            heights.append(y)
            head.append((boundary, y))
    heights.sort()
    pen = T2CharStringPen(None, None)
    pen.moveTo(head[0])
    for point in head[1:]:
        pen.lineTo(point)
    pen.closePath()
    return width, heights, pen


def segments(directory, stem):
    width, heights, right = arrowhead(directory / f"{stem}_{stem}_greater.liga.xml", False)
    other_width, other_heights, left = arrowhead(directory / f"less_{stem}_{stem}.liga.xml", True)
    if (width != other_width or len(heights) != (4 if stem == "equal" else 2)
            or len(heights) != len(other_heights)
            or any(abs(a - b) > 1 for a, b in zip(heights, other_heights))):
        raise ValueError(f"{directory}: incompatible {stem} shafts")
    for part, pen in (("left", left), ("right", right)):
        name = f"{stem}.run.{part}"
        yield name, glyph_xml(name, width, pen, horizontal_edges=heights)

    # A small overhang on connecting edges avoids hairline gaps when the
    # renderer rounds consecutive glyph origins to different pixel columns.
    margin = round(width * .14)
    for part, left, right in (("start", margin, width + 25),
                              ("middle", -25, width + 25),
                              ("end", -25, width - margin)):
        pen = T2CharStringPen(None, None)
        for bottom, top in zip(heights[::2], heights[1::2]):
            pen.moveTo((left, bottom))
            pen.lineTo((right, bottom))
            pen.lineTo((right, top))
            pen.lineTo((left, top))
            pen.closePath()
        name = f"{stem}.run.{part}"
        yield name, glyph_xml(name, width, pen, horizontal_edges=heights)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / "ligature"
    for directory in sorted(root.glob("*/glyphs")):
        for stem in ("hyphen", "equal"):
            for name, xml in segments(directory, stem):
                path = directory / f"{name}.xml"
                if args.check:
                    if not path.exists() or path.read_text() != xml:
                        raise SystemExit(f"Missing or stale: {path}")
                else:
                    path.write_bytes(xml.encode())


if __name__ == "__main__":
    main()
