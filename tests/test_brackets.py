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
        for text in ("~>", "~~>", "<~", "<~~", "~~", "~-", "-~"):
            assert contours(text) == 1, text
        assert contours("<~>") == 3
        for text in ("~>", "~~>", "<~", "<~~"):
            # Ensure no flat horizontal shelf between the wave and head.
            last = None
            for op, args in outline(text):
                if op == "lineTo":
                    dx, dy = args[0][0] - last[0], args[0][1] - last[1]
                    assert not (abs(dx) > 25 and abs(dy) <= 2), (text, last, args[0])
                if args:
                    last = args[-1]
        tilde_ys = [pt[1] for _, args in tilde for pt in args]
        tilde_h = max(tilde_ys) - min(tilde_ys)
        for text in ("~~", "~-", "-~"):
            ys = [pt[1] for _, args in outline(text) for pt in args]
            assert .98 * tilde_h <= max(ys) - min(ys) <= 1.12 * tilde_h, text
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

        def unsheared_contours(text):
            groups = []
            for op, args in outline(text):
                if op == "moveTo":
                    groups.append([])
                if args:
                    x, y = args[-1]
                    groups[-1].append((x - slant * y, y))
            return groups

        def line_dist(a, b, pt):
            dx, dy = b[0] - a[0], b[1] - a[1]
            return abs((pt[0] - a[0]) * dy - (pt[1] - a[1]) * dx) / hypot(dx, dy)

        bar_pts = [pt for c in unsheared_contours("|") for pt in c]
        bar_low = min(y for _, y in bar_pts)
        bar_high = max(y for _, y in bar_pts)
        for text in ("<||", "<|||", "||>", "|||>"):
            char = "<" if text.startswith("<") else ">"
            nv = unsheared_contours(char)[0]
            native_arm = (line_dist(nv[0], nv[1], nv[6]) + line_dist(nv[2], nv[3], nv[5])) / 2
            groups = unsheared_contours(text)
            assert len(groups) == len(text), text
            all_y = [y for c in groups for _, y in c]
            assert abs(min(all_y) - bar_low) <= 2, text
            assert abs(max(all_y) - bar_high) <= 2, text

            def diag_edges(pts):
                return [(a, b) for a, b in zip(pts, pts[1:] + pts[:1])
                        if abs(b[0] - a[0]) > 200 and abs(b[1] - a[1]) > 200]

            outer = next(c for c in groups if len(c) == 6)
            inner = next(c for c in groups if len(c) == 4 and diag_edges(c))
            outer_diags = diag_edges(outer)
            inner_diags = diag_edges(inner)
            assert len(outer_diags) == 2 and len(inner_diags) == 2, text
            spans = [abs(b[1] - a[1]) for a, b in outer_diags]
            assert abs(spans[0] - spans[1]) <= 2, (text, spans)
            for a, b in outer_diags:
                slope = (b[1] - a[1]) / (b[0] - a[0])
                ia, ib = min(inner_diags, key=lambda e: abs((e[1][1] - e[0][1]) / (e[1][0] - e[0][0]) - slope))
                for pt in (ia, ib):
                    d = line_dist(a, b, pt)
                    assert .94 * native_arm <= d <= 1.06 * native_arm, (text, d, native_arm)
