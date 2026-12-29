"""Joined arrow, turnstile and wave operators, in upright cell coordinates."""

import math

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.transformPen import TransformPen

SEQUENCES = """-< -<< ->> -| -~ <-< <-| <<- <<->> <=| =>> >- >-> >>-
_|_ |- |-> |=> ||- ~- ~> ~~> <~ <~> <~~ ~~""".split()


def draw(pen, text, width, axis, stroke, component):
    half = stroke / 2
    left = width * .16
    right = len(text) * width - left
    _, bottom, _, top = component("|")[1]

    def polygon(*points):
        pen.moveTo(points[0])
        for point in points[1:]:
            pen.lineTo(point)
        pen.closePath()

    def bar(x0, x1, y):
        polygon((x0, y + half), (x1, y + half),
                (x1, y - half), (x0, y - half))

    if text == "_|_":
        center = (left + right) / 2
        bar(left, right, bottom + half)
        polygon((center - half, top), (center + half, top),
                (center + half, bottom + half), (center - half, bottom + half))
        return

    inner_x = {}
    tip_x = {}

    def terminal(chars, x, direction):
        for char in chars:
            if char == "|":
                edge = x + direction * stroke
                low, high = sorted((x, edge))
                polygon((low, top), (high, top), (high, bottom), (low, bottom))
                x += direction * width * .43
                join = edge - direction * half
                continue
            outline, (x0, y0, x1, y1) = component(char)
            dx = x - (x0 if direction == 1 else x1)
            dy = axis - (y0 + y1) / 2
            # Match the shaft's clockwise winding so overlaps stay filled.
            area = AreaPen(None)
            outline.replay(area)
            target = ReverseContourPen(pen) if area.value > 0 else pen
            outline.replay(TransformPen(target, (1, 0, 0, 1, dx, dy)))
            v = [pt for _, args in outline.value for pt in args]
            inner_x[direction] = dx + v[5][0]
            tip_x[direction] = dx + (x0 if char == "<" else x1)

            # Join inside the tip, including when it points into the shaft.
            join = dx + (x0 + half if char == "<" else x1 - half)
            x += direction * width * .62
        return join if chars else x

    prefix = text[:len(text) - len(text.lstrip("<>|"))]
    suffix = text[len(text.rstrip("<>|")):]
    start = terminal(prefix, left, 1)
    end = terminal(suffix[::-1], right, -1)
    shaft = text[len(prefix):len(text) - len(suffix)]
    if shaft == "=":
        offset = width * .2
        # Follow the native diagonals out from the tip to each rail.
        inset = offset * 1.2
        for y in (axis + offset, axis - offset):
            bar(start + (inset if prefix.startswith("<") else 0),
                end - (inset if suffix.endswith(">") else 0), y)
    elif "~" in shaft:
        # Flow a constant-width normal-offset sine wave into the chevron
        # crotch with symmetric daylight between the inner arms.
        amplitude = width * .085

        def offset(x, y, dy, d2y, side):
            s2 = 1 + dy * dy
            s = math.sqrt(s2)
            s3 = s2 * s
            return (
                (x - side * half * dy / s, y + side * half / s),
                (1 - side * half * d2y / s3, dy - side * half * dy * d2y / s3),
            )

        if prefix or suffix:
            phase = .10 * math.pi
            xl = inner_x[1] if prefix else left
            xr = inner_x[-1] if suffix else right
            tildes = shaft.count("~")
            if suffix and not prefix:
                k = 2 * tildes + 1
                t_a, t_b = -k * math.pi, phase
                omega = (t_b - t_a) / (xr - xl)
                for _ in range(2):
                    slope = abs(amplitude * omega * math.cos(t_a))
                    a_x = left + half * slope / math.hypot(1, slope)
                    omega = (t_b - t_a) / (xr - a_x)
                b_x = xr + .45 * (tip_x[-1] - xr)
                x_ref, t_ref = a_x, t_a
            elif prefix and not suffix:
                k = 2 * tildes + 1
                t_a, t_b = -phase, k * math.pi
                omega = (t_b - t_a) / (xr - xl)
                for _ in range(2):
                    slope = abs(amplitude * omega * math.cos(t_b))
                    b_x = right - half * slope / math.hypot(1, slope)
                    omega = (t_b - t_a) / (b_x - xl)
                a_x = xl + .45 * (tip_x[1] - xl)
                x_ref, t_ref = xl, t_a
            else:
                m = tildes + 1
                t_a, t_b = -phase, phase + 2 * m * math.pi
                omega = (t_b - t_a) / (xr - xl)
                a_x = xl + .45 * (tip_x[1] - xl)
                b_x = xr + .45 * (tip_x[-1] - xr)
                x_ref, t_ref = xl, t_a

            def eval_offset(x, side):
                t = t_ref + omega * (x - x_ref)
                s_t = math.sin(t)
                y = axis + amplitude * s_t
                dy = amplitude * omega * math.cos(t)
                d2y = -amplitude * omega * omega * s_t
                return offset(x, y, dy, d2y, side)

            steps = max(12, int(round((b_x - a_x) / (width * .08))))
            xs = [a_x + (b_x - a_x) * i / steps for i in range(steps + 1)]
            pen.moveTo(eval_offset(xs[0], 1)[0])
            for x0, x1 in zip(xs, xs[1:]):
                dx = (x1 - x0) / 3
                p0, d0 = eval_offset(x0, 1)
                p1, d1 = eval_offset(x1, 1)
                pen.curveTo(
                    (p0[0] + dx * d0[0], p0[1] + dx * d0[1]),
                    (p1[0] - dx * d1[0], p1[1] - dx * d1[1]),
                    p1,
                )
            pen.lineTo(eval_offset(xs[-1], -1)[0])
            for x0, x1 in zip(xs[::-1], xs[-2::-1]):
                dx = (x1 - x0) / 3
                p0, d0 = eval_offset(x0, -1)
                p1, d1 = eval_offset(x1, -1)
                pen.curveTo(
                    (p0[0] + dx * d0[0], p0[1] + dx * d0[1]),
                    (p1[0] - dx * d1[0], p1[1] - dx * d1[1]),
                    p1,
                )
            pen.closePath()
        else:
            lobes = 2 * shaft.count("~")
            if shaft == "-~":
                amplitude = -amplitude
            mid = (start + end) / 2
            free_left = not shaft.startswith("-")
            free_right = not shaft.endswith("-")
            a = mid if shaft.startswith("-") else start
            b = mid if shaft.endswith("-") else end
            # Inset free wave ends so their perpendicular caps stay inside [left, right].
            for _ in range(2):
                quarter = (b - a) / (2 * lobes)
                slope = abs(amplitude) * math.pi / (2 * quarter)
                pad = half * slope / math.hypot(1, slope)
                a = mid if shaft.startswith("-") else (left + pad if free_left else start)
                b = mid if shaft.endswith("-") else (right - pad if free_right else end)
            quarter = (b - a) / (2 * lobes)
            omega = math.pi / (2 * quarter)

            def eval_offset(i, u, side):
                if i == 0 and shaft.startswith("-"):
                    peak = amplitude
                    y = axis + peak * (3 * u * u - 2 * u * u * u)
                    dy = peak * (6 * u - 6 * u * u) / quarter
                    d2y = peak * (6 - 12 * u) / (quarter * quarter)
                elif i == 2 * lobes - 1 and shaft.endswith("-"):
                    peak = amplitude * math.sin(i * math.pi / 2)
                    y = axis + peak * (1 - 3 * u * u + 2 * u * u * u)
                    dy = peak * (-6 * u + 6 * u * u) / quarter
                    d2y = peak * (-6 + 12 * u) / (quarter * quarter)
                else:
                    t = (i + u) * (math.pi / 2)
                    s_t = math.sin(t)
                    y = axis + amplitude * s_t
                    dy = amplitude * omega * math.cos(t)
                    d2y = -amplitude * omega * omega * s_t
                return offset(a + (i + u) * quarter, y, dy, d2y, side)

            # Two cubic Hermite segments per quarter-period keep stroke width even.
            def trace_edge(side, reverse=False):
                indices = range(2 * lobes - 1, -1, -1) if reverse else range(2 * lobes)
                pairs = ((1.0, 0.5), (0.5, 0.0)) if reverse else ((0.0, 0.5), (0.5, 1.0))
                step = -quarter / 6 if reverse else quarter / 6
                for i in indices:
                    for u0, u1 in pairs:
                        p0, d0 = eval_offset(i, u0, side)
                        p1, d1 = eval_offset(i, u1, side)
                        pen.curveTo(
                            (p0[0] + step * d0[0], p0[1] + step * d0[1]),
                            (p1[0] - step * d1[0], p1[1] - step * d1[1]),
                            p1,
                        )

            top_start, _ = eval_offset(0, 0.0, 1)
            bot_end, _ = eval_offset(2 * lobes - 1, 1.0, -1)
            if shaft.startswith("-"):
                pen.moveTo((start, axis + half))
                pen.lineTo(top_start)
            else:
                pen.moveTo(top_start)
            trace_edge(1, reverse=False)
            if shaft.endswith("-"):
                pen.lineTo((end, axis + half))
                pen.lineTo((end, axis - half))
                pen.lineTo(bot_end)
            else:
                pen.lineTo(bot_end)
            trace_edge(-1, reverse=True)
            if shaft.startswith("-"):
                pen.lineTo((start, axis - half))
            pen.closePath()
    else:
        bar(start, end, axis)
