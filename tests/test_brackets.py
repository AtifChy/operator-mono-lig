"""Check generated joins on locally built faces when available."""

from math import hypot, radians, tan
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

        # The tilde replaces the lower sweep, preserving the native counter.
        original, joined = outline("@"), outline("~@")
        assert contours("~@") == contours("@")
        assert original[0] not in joined
        assert original[1] not in joined
        counter = next(i for i, (op, _) in enumerate(original) if i and op == "moveTo")
        # Italic overhangs may shift the entire drawing inside its cells.
        offset = joined[-len(original[counter:])][1][0][0] - original[counter][1][0][0]
        def shifted(ops, dx):
            return [(op, tuple((x+dx, y) for x, y in pts)) for op, pts in ops]
        assert joined[-len(original[counter:]):] == shifted(original[counter:], offset)
        tilde = outline("~")
        # Recover translation from the left terminal, independently of @.
        cut = next(args[0] for op, args in joined if op == "lineTo" and args[0][0] < 0)
        for segment in shifted(tilde[5:8], cut[0] - tilde[6][1][0][0]):
            assert segment in joined
        # The trough should be visibly lighter than the unjoined tilde.
        i = next(i for i, (op, args) in enumerate(joined)
                 if op == "lineTo" and args[0] == cut)
        thickness = joined[i-3][1][-1][1] - joined[i+2][1][-1][1]
        native = tilde[3][1][-1][1] - tilde[0][1][-1][1]
        assert .70 * native < thickness < .90 * native
        # Opposite points along the rise should grow gradually into the arch.
        # Measure in the same upright coordinates used to draw the stroke.
        slant = tan(radians(-font["post"].italicAngle))
        widths = []
        for k in range(7):
            x, y = joined[i-3-k][1][-1]
            u, v = joined[i+2+k][1][-1]
            widths.append(hypot(x-u-slant*(y-v), y-v))
        assert max(abs(a-b) for a, b in zip(widths, widths[1:])) < .16 * thickness

        for text in ("<$", "$>", "<$>"):
            # Chevrons extend the dollar's outer contour. Its counters vary
            # by weight and must survive the splice unchanged.
            assert contours(text) == contours("$"), text
            assert sum(op == "curveTo" for op, _ in outline(text)) == (
                sum(op == "curveTo" for op, _ in outline("$")) + 2 * (len(text) - 1)
            ), text
            # The two new curves per arm must follow the dollar's tangents.
            ops = outline(text)
            pattern = ["curveTo"] * 2 + ["lineTo"] * 6 + ["curveTo"] * 2
            joins = [i for i in range(len(ops)) if
                     [op for op, _ in ops[i:i+len(pattern)]] == pattern]
            assert len(joins) == len(text) - 1
            for j in joins:
                # Both straight edges of an arm must remain parallel, even
                # after applying italic shear and rounding to font units.
                (x0, y0), (x1, y1), (x2, y2), (x3, y3) = (
                    ops[j+k][1][-1] for k in (1, 2, 7, 6))
                dx, dy = x1-x0, y1-y0
                ex, ey = x3-x2, y3-y2
                assert abs(dx*ey - dy*ex) <= 2 * (hypot(dx, dy) + hypot(ex, ey))
            for i in joins + [j + 8 for j in joins]:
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
