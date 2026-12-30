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
    arm_slope = {}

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
            arm_slope[direction] = abs((v[4][1] - v[5][1]) / (v[4][0] - v[5][0]))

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
        # Match Operator Mono's native tilde excursion with swooping tails and
        # an elliptical calligraphic nib that keeps bold crests open.
        _, y0, _, y1 = component("~")[1]
        amplitude = ((y1 - y0 - stroke) / 2) * 1.06
        rx = .60 * half
        ry = half
        rx2, ry2 = rx * rx, ry * ry
        tail = .34 * math.pi

        def pad_x(slope):
            return rx2 * slope / math.sqrt(ry2 + rx2 * slope * slope)

        def offset(x, y, dy, d2y, side):
            q = ry2 + rx2 * dy * dy
            s = math.sqrt(q)
            c = side * rx2 * ry2 * d2y / (q * s)
            return (
                (x - side * rx2 * dy / s, y + side * ry2 / s),
                (1 - c, dy - c * dy),
            )

        if prefix or suffix:
            # Derive reference max slope from ~~ so every arrow shares its curviness.
            a_tt, b_tt = left, 2 * width - left
            t_tt = 4 * math.pi + 2 * tail
            for _ in range(3):
                om_tt = t_tt / (b_tt - a_tt)
                p_tt = pad_x(abs(amplitude * om_tt * math.cos(tail)))
                a_tt, b_tt = left + p_tt, 2 * width - left - p_tt
            ref_slope = amplitude * (t_tt / (b_tt - a_tt))

            if prefix and suffix:
                # Draw <~> as a disconnected floating wave centered between < and >,
                # matching ~~'s rhythm and Fira Code's bracketed <~>.
                center = (left + right) / 2
                half_span = (1.54 * width) / 2
                w_left = center - half_span
                w_right = center + half_span
                t_start, t_end = -tail, 4 * math.pi + tail
                a, b = w_left, w_right
                arrow_amp = amplitude
                for _ in range(4):
                    omega = (t_end - t_start) / (b - a)
                    arrow_amp = min(amplitude, ref_slope / omega)
                    p0 = pad_x(abs(arrow_amp * omega * math.cos(t_start)))
                    a = w_left + p0
                    b = w_right - p0
                omega = (t_end - t_start) / (b - a)
                arrow_amp = min(amplitude, ref_slope / omega)

                def eval_wave(x, side):
                    t = t_start + omega * (x - a)
                    s_t = math.sin(t)
                    y = axis + arrow_amp * s_t
                    dy = arrow_amp * omega * math.cos(t)
                    d2y = -arrow_amp * omega * omega * s_t
                    return offset(x, y, dy, d2y, side)

                steps = max(20, int(round((b - a) / (width * .05))))
                xs = [a + (b - a) * i / steps for i in range(steps + 1)]
                pen.moveTo(eval_wave(xs[0], 1)[0])
                for x0, x1 in zip(xs, xs[1:]):
                    dx = (x1 - x0) / 3
                    p0, d0 = eval_wave(x0, 1)
                    p1, d1 = eval_wave(x1, 1)
                    pen.curveTo(
                        (p0[0] + dx * d0[0], p0[1] + dx * d0[1]),
                        (p1[0] - dx * d1[0], p1[1] - dx * d1[1]),
                        p1,
                    )
                pen.lineTo(eval_wave(xs[-1], -1)[0])
                for x0, x1 in zip(xs[::-1], xs[-2::-1]):
                    dx = (x1 - x0) / 3
                    p0, d0 = eval_wave(x0, -1)
                    p1, d1 = eval_wave(x1, -1)
                    pen.curveTo(
                        (p0[0] + dx * d0[0], p0[1] + dx * d0[1]),
                        (p1[0] - dx * d1[0], p1[1] - dx * d1[1]),
                        p1,
                    )
                pen.closePath()
            else:
                tildes = shaft.count("~")
                # 1 tilde -> 3 half-waves (1.5 cycles); 2 tildes -> 7 half-waves (3.5 cycles).
                k = 4 * tildes - 1
                ramp_t = (.85 if tildes == 2 else 1.0) * math.pi
                arrow_tail = (.15 if tildes == 2 else .34) * math.pi
                xl_head = inner_x[1] + .85 * half / arm_slope[1] if prefix else left
                xr_head = inner_x[-1] - .85 * half / arm_slope[-1] if suffix else right

                # Start and end the periodic core at troughs, easing smoothly into
                # the center of each chevron crotch with symmetric arm daylight.
                t_lo = -(k - .5) * math.pi
                t_hi = -.5 * math.pi
                t_start = t_lo - (ramp_t if prefix else (.5 * math.pi + arrow_tail))
                t_end = t_hi + (ramp_t if suffix else (.5 * math.pi + arrow_tail))

                a_x = xl_head
                b_x = xr_head
                arrow_amp = amplitude
                for _ in range(4):
                    omega = (t_end - t_start) / (b_x - a_x)
                    arrow_amp = min(amplitude, ref_slope / omega)
                    if not prefix:
                        a_x = left + pad_x(abs(arrow_amp * omega * math.cos(t_start)))
                    if not suffix:
                        b_x = right - pad_x(abs(arrow_amp * omega * math.cos(t_end)))
                omega = (t_end - t_start) / (b_x - a_x)
                arrow_amp = min(amplitude, ref_slope / omega)

                def eval_offset(x, side):
                    t = t_start + omega * (x - a_x)
                    if prefix and t < t_lo:
                        u = (t - t_start) / ramp_t
                        k_e = math.pi * omega / ramp_t
                        y = axis - .5 * arrow_amp * (1 - math.cos(math.pi * u))
                        dy = -.5 * arrow_amp * k_e * math.sin(math.pi * u)
                        d2y = -.5 * arrow_amp * k_e * k_e * math.cos(math.pi * u)
                    elif suffix and t > t_hi:
                        u = (t - t_hi) / ramp_t
                        k_e = math.pi * omega / ramp_t
                        y = axis - .5 * arrow_amp * (1 + math.cos(math.pi * u))
                        dy = .5 * arrow_amp * k_e * math.sin(math.pi * u)
                        d2y = .5 * arrow_amp * k_e * k_e * math.cos(math.pi * u)
                    else:
                        s_t = math.sin(t)
                        y = axis + arrow_amp * s_t
                        dy = arrow_amp * omega * math.cos(t)
                        d2y = -arrow_amp * omega * omega * s_t
                    return offset(x, y, dy, d2y, side)

                a_stub = inner_x[1] + .45 * (tip_x[1] - inner_x[1]) if prefix else a_x
                b_stub = inner_x[-1] + .45 * (tip_x[-1] - inner_x[-1]) if suffix else b_x

                steps = max(24, int(round((b_x - a_x) / (width * .04))))
                xs = [a_x + (b_x - a_x) * i / steps for i in range(steps + 1)]
                if prefix:
                    pen.moveTo((a_stub, axis + half))
                    pen.lineTo(eval_offset(xs[0], 1)[0])
                else:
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
                if suffix:
                    pen.lineTo((b_stub, axis + half))
                    pen.lineTo((b_stub, axis - half))
                    pen.lineTo(eval_offset(xs[-1], -1)[0])
                else:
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
                if prefix:
                    pen.lineTo((a_stub, axis - half))
                pen.closePath()
        else:
            lobes = 2 * shaft.count("~")
            free_left = not shaft.startswith("-")
            free_right = not shaft.endswith("-")
            ease_t = .75 * math.pi
            t_start = -tail if free_left else (.5 * math.pi - ease_t)
            t_end = lobes * math.pi + tail if free_right else ((lobes - .5) * math.pi + ease_t)
            a = start + .42 * (end - start) if shaft.startswith("-") else start
            b = start + .58 * (end - start) if shaft.endswith("-") else end
            for _ in range(3):
                omega = (t_end - t_start) / (b - a)
                if free_left:
                    a = left + pad_x(abs(amplitude * omega * math.cos(t_start)))
                if free_right:
                    b = right - pad_x(abs(amplitude * omega * math.cos(t_end)))
            omega = (t_end - t_start) / (b - a)

            def eval_offset(x, side):
                t = t_start + omega * (x - a)
                if shaft.startswith("-") and t < .5 * math.pi:
                    u = (t - t_start) / ease_t
                    k_e = math.pi * omega / ease_t
                    y = axis + .5 * amplitude * (1 - math.cos(math.pi * u))
                    dy = .5 * amplitude * k_e * math.sin(math.pi * u)
                    d2y = .5 * amplitude * k_e * k_e * math.cos(math.pi * u)
                elif shaft.endswith("-") and t > (lobes - .5) * math.pi:
                    u = (t - (lobes - .5) * math.pi) / ease_t
                    k_e = math.pi * omega / ease_t
                    peak = amplitude * math.sin((lobes - .5) * math.pi)
                    y = axis + .5 * peak * (1 + math.cos(math.pi * u))
                    dy = -.5 * peak * k_e * math.sin(math.pi * u)
                    d2y = -.5 * peak * k_e * k_e * math.cos(math.pi * u)
                else:
                    s_t = math.sin(t)
                    y = axis + amplitude * s_t
                    dy = amplitude * omega * math.cos(t)
                    d2y = -amplitude * omega * omega * s_t
                return offset(x, y, dy, d2y, side)

            steps = max(16, int(round((b - a) / (width * .05))))
            xs = [a + (b - a) * i / steps for i in range(steps + 1)]
            top_start, _ = eval_offset(xs[0], 1)
            bot_end, _ = eval_offset(xs[-1], -1)
            if shaft.startswith("-"):
                pen.moveTo((start, axis + half))
                pen.lineTo(top_start)
            else:
                pen.moveTo(top_start)
            for x0, x1 in zip(xs, xs[1:]):
                dx = (x1 - x0) / 3
                p0, d0 = eval_offset(x0, 1)
                p1, d1 = eval_offset(x1, 1)
                pen.curveTo(
                    (p0[0] + dx * d0[0], p0[1] + dx * d0[1]),
                    (p1[0] - dx * d1[0], p1[1] - dx * d1[1]),
                    p1,
                )
            if shaft.endswith("-"):
                pen.lineTo((end, axis + half))
                pen.lineTo((end, axis - half))
                pen.lineTo(bot_end)
            else:
                pen.lineTo(bot_end)
            for x0, x1 in zip(xs[::-1], xs[-2::-1]):
                dx = (x1 - x0) / 3
                p0, d0 = eval_offset(x0, -1)
                p1, d1 = eval_offset(x1, -1)
                pen.curveTo(
                    (p0[0] + dx * d0[0], p0[1] + dx * d0[1]),
                    (p1[0] - dx * d1[0], p1[1] - dx * d1[1]),
                    p1,
                )
            if shaft.startswith("-"):
                pen.lineTo((start, axis - half))
            pen.closePath()
    else:
        bar(start, end, axis)
