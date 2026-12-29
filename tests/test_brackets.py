"""Check generated joins on locally built faces when available."""

from math import hypot
from pathlib import Path

import pytest
from fontTools.agl import UV2AGL
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont


@pytest.mark.parametrize("path", sorted((Path(__file__).parents[1] / "build").glob("*.otf")))
def test_native_brackets(path):
    with TTFont(path) as font:
        glyphs = font.getGlyphSet()

        def outline(text):
            name = "_".join(UV2AGL[ord(c)] for c in text)
            pen = RecordingPen()
            glyphs[name + (".liga" if len(text) > 1 else "")].draw(pen)
            return pen.value

        def contours(text):
            return sum(op == "moveTo" for op, _ in outline(text))

        for text in ("<$", "$>", "<$>"):
            # Chevrons extend the dollar's outer contour. Its counters vary
            # by weight and must survive the splice unchanged.
            assert contours(text) == contours("$"), text
            assert sum(op == "curveTo" for op, _ in outline(text)) == (
                sum(op == "curveTo" for op, _ in outline("$")) + 2 * (len(text) - 1)
            ), text
            # The two new curves per arm must follow the dollar's tangents.
            ops = outline(text)
            pattern = ["curveTo"] * 2 + ["lineTo"] * 4 + ["curveTo"] * 2
            joins = [i for i in range(len(ops)) if
                     [op for op, _ in ops[i:i+8]] == pattern]
            assert len(joins) == len(text) - 1
            for i in joins + [j + 6 for j in joins]:
                args = ops[i][1]
                (x0, y0), (x, y) = args[-2:]
                x1, y1 = ops[i+1][1][0]
                u, v = x-x0, y-y0
                a, b = x1-x, y1-y
                assert u*a + v*b > 0, text
                assert abs(u*b - v*a) <= 2 * (hypot(u, v) + hypot(a, b)), text
        for text in ("~>", "~~>", "<~", "<~~", "<~>"):
            assert contours(text) == 1, text
        # Each diamond contour has two flat tips and two single corners.
        assert contours("<>") == 2
        assert sum(op == "lineTo" for op, _ in outline("<>")) == 10

        def edges(text):
            result = []
            for op, args in outline(text):
                if op == "lineTo":
                    result.append(tuple(a - b for a, b in zip(args[0], last)))
                if args:
                    last = args[-1]
            return result

        for char in "<>":
            # CFF rounds translated coordinates independently.
            for dx, dy in edges(char):
                assert any(abs(x-dx) <= 1 and abs(y-dy) <= 1
                           for x, y in edges("<+>")), (char, dx, dy)
