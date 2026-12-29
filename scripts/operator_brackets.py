"""Optically group functional operators using each face's own symbols."""

from fontTools.misc.bezierTools import splitCubicAtT
from fontTools.pens.transformPen import TransformPen

SEQUENCES = """$> *> +> <$ <$> <* <*> <+ <+> <> <<< >>> <|> <|| <|||
||> |||> ||| :< :<: :> :>: <: <:< <:> >: >:< >:>""".split()


def dollar(text, width, axis, component, pen):
    """Splice each chevron into the native dollar at its matching terminal."""
    outline, (x0, y0, x1, y1) = component("$")
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    center = (len(text) / 2 + {"<$": .4, "$>": -.4, "<$>": 0}[text]) * width
    p = TransformPen(pen, (1, 0, 0, 1, center - cx, axis - cy))
    ops = outline.value

    def toward(a, b, t):
        return tuple(u + (v - u) * t for u, v in zip(a, b))

    # Both terminals are short cuts between two cubics. Trim those curves
    # before the cut and carry their tangents into the joined diagonal.
    joins = {}
    for i, (op, args) in enumerate(ops):
        if op == "lineTo" and abs(args[0][0] - cx) > .28 * width:
            char = "<" if args[0][0] < cx else ">"
            if char in text:
                joins[i-1] = char
    if len(joins) != len(text) - 1:
        raise ValueError(f"Unrecognized dollar terminals for {text}")

    i = 0
    while i < len(ops):
        op, args = ops[i]
        if i not in joins:
            getattr(p, op)(*args)
            i += 1
            continue
        char = joins[i]
        sign = 1 if char == ">" else -1
        shape, (l, b, r, t) = component(char)
        dx = cx + sign * width * .81 - (l + r) / 2
        dy = cy - (b + t) / 2
        # Native order: free cap, outer tip, joined cap, inner tip.
        v = [(x + dx, y + dy) for _, points in shape.value for x, y in points]
        start, _ = splitCubicAtT(ops[i-1][1][-1], *args, .18)
        _, end = splitCubicAtT(ops[i+1][1][-1], *ops[i+2][1], .82)
        # Parallel straight edges from the tip, with a short tangent blend
        # into the dollar. Derive the slope from the actual stem and tip.
        inner, outer = start[-1], end[0]
        slope = 1.22 * (inner[1] + outer[1] - v[6][1] - v[2][1]) / (
            v[6][0] + v[2][0] - inner[0] - outer[0])

        def blend(tip, base, handle):
            dx = tip[0] - base[0]
            join = (tip[0] - .54 * dx, tip[1] + .54 * dx * slope)
            tangent = toward(base, handle, .16 * dx / (handle[0] - base[0]))
            return tangent, toward(join, tip, -.28), join

        a, b, joint = blend(v[6], inner, start[2])
        p.curveTo(*start[1:])
        p.curveTo(a, b, joint)
        for j in (6, 7, 0, 1, 2):
            p.lineTo(v[j])
        a, b, joint = blend(v[2], outer, end[1])
        p.lineTo(joint)
        p.curveTo(b, a, outer)
        p.curveTo(*end[1:])
        i += 3


def diamond(pen, width, axis, component):
    """Miter the native diagonals instead of overlapping their cut ends."""
    def vertices(char, sign):
        shape, (l, b, r, t) = component(char)
        dx = width + sign * .83 * width - (l if sign < 0 else r)
        dy = axis - (b + t) / 2
        return [(x + dx, y + dy) for _, points in shape.value for x, y in points]

    left, right = vertices("<", -1), vertices(">", 1)

    def meet(a, b, c, d):
        u, v = b[0] - a[0], b[1] - a[1]
        x, y = d[0] - c[0], d[1] - c[1]
        scale = ((c[0] - a[0]) * y - (c[1] - a[1]) * x) / (u*y - v*x)
        return a[0] + scale*u, a[1] + scale*v

    for a, b, c, d in ((1, 0, 2, 3), (5, 4, 6, 7)):
        pen.moveTo(left[a])
        pen.lineTo(left[c])
        pen.lineTo(meet(left[c], left[d], right[a], right[b]))
        pen.lineTo(right[a])
        pen.lineTo(right[c])
        pen.lineTo(meet(right[c], right[d], left[a], left[b]))
        pen.closePath()


def draw(text, width, axis, place, pen, stroke, component):
    center = len(text) * width / 2

    def polygon(*points):
        pen.moveTo(points[0])
        for point in points[1:]:
            pen.lineTo(point)
        pen.closePath()

    def bar(x, height):
        left, right = x - stroke / 2, x + stroke / 2
        polygon((left, axis - height), (left, axis + height),
                (right, axis + height), (right, axis - height))

    def angle(char, x):
        place(char, x, axis, width, 2 * width)

    if text == "<>":
        diamond(pen, width, axis, component)
        return

    if text == "|||":
        for i in (-1, 0, 1):
            bar(center + i * width, .78 * width)
        return

    if text in ("<||", "<|||", "||>", "|||>"):
        # The pipe nearest the chevron closes the head.
        sign = 1 if text.startswith("<") else -1
        count = len(text) - 2
        char = "<" if sign == 1 else ">"
        l, b, r, t = component(char)[1]
        step = .86 * width
        x = center - sign * count * step / 2
        angle(char, x)
        base = x + sign * ((r-l)/2 - .32 * stroke)
        # Follow the source angle's winding at the two intersections.
        half = (t-b)/2
        polygon((base-stroke/2, axis-half), (base+stroke/2, axis-half),
                (base+stroke/2, axis+half), (base-stroke/2, axis+half))
        for i in range(1, count + 1):
            bar(base + sign * i * step, half)
        return

    mark = text.strip("<>")
    if mark == "$":
        dollar(text, width, axis, component, pen)
        return
    if mark in ("|", "*", "+"):
        step = (.64 if mark == "|" else .94) * width
        x = center
        if len(text) == 2:
            shift = step / 2
            x += shift if text.startswith("<") else -shift
        if mark == "|":
            bar(x, .71 * width)
        else:
            place(mark, x, axis, .91 * width, 1.55 * width)
        for sign, char in ((-1, "<"), (1, ">")):
            if char not in text:
                continue
            angle(char, x + sign * step)
        return

    # Preserve the native colon pairings and nested chevrons.
    advance = .77 if text in ("<<<", ">>>") else .83
    spans = [width * (.53 if char == ":" else advance) for char in text]
    x = (len(text) * width - sum(spans)) / 2
    for char, span in zip(text, spans):
        if char in "<>":
            angle(char, x + span / 2)
        else:
            place(char, x + span / 2, axis, span * .85, width * .84)
        x += span
