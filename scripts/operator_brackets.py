"""Optically group functional operators using each face's own symbols."""

from math import hypot

SEQUENCES = """$> *> +> <$ <$> <* <*> <+ <+> <> <<< >>> <|> <|| <|||
||> |||> ||| :< :<: :> :>: <: <:< <:> >: >:< >:>""".split()


def draw(text, width, axis, place, pen, stroke):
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

    # Offset the inside diagonals along their normals. The surrounding pen
    # applies the face's slant to both contours together.
    if text == "<>":
        dx, dy = .86 * width, .57 * width
        scale = 1 - .92 * stroke * hypot(dx, dy) / (dx * dy)
        polygon((center - dx, axis), (center, axis + dy),
                (center + dx, axis), (center, axis - dy))
        polygon((center - dx * scale, axis), (center, axis - dy * scale),
                (center + dx * scale, axis), (center, axis + dy * scale))
        return

    if text == "|||":
        for i in (-1, 0, 1):
            bar(center + i * width, .78 * width)
        return

    if text in ("<||", "<|||", "||>", "|||>"):
        # The pipe nearest the chevron closes the head.
        sign = 1 if text.startswith("<") else -1
        count = len(text) - 2
        depth, height = 1.17 * width, .74 * width
        step = .78 * width
        tip = center - sign * (depth + count * step) / 2
        base = tip + sign * depth
        inset = .92 * stroke * hypot(depth, height) / height
        inner = base - sign * stroke
        rise = height * (depth - stroke - inset) / depth
        polygon((tip, axis), (base, axis + sign * height),
                (base, axis - sign * height))
        polygon((tip + sign * inset, axis), (inner, axis - sign * rise),
                (inner, axis + sign * rise))
        for i in range(1, count + 1):
            bar(base + sign * (i * step - stroke / 2), .69 * width)
        return

    mark = text.strip("<>")
    if mark == "$":
        # Retain the native diagonal stem and asymmetric terminals. Join
        # only the lower left and upper right arms, leaving the others open.
        x = center + {"<$": .32, "$>": -.32, "<$>": 0}[text] * width
        place("$", x, axis, width, 1.6 * width)
        for sign, char in ((-1, "<"), (1, ">")):
            if char not in text:
                continue
            def point(dx, dy):
                return x + sign * width * dx, axis + sign * width * dy

            reach = 1.16 if len(text) == 3 else .93
            h = .46 * stroke / width
            inset = h * hypot(reach - .32, .41) / .41
            # Match the counterclockwise outer contour of the source dollar.
            polygon(point(reach + inset, 0), point(.35, .405 + h),
                    point(.23, .42 + h), point(.23, .42 - h),
                    point(.35, .405 - h), point(reach - inset, 0),
                    point(.49, -.36 + h), point(.49, -.36 - h))
        return
    if mark in ("|", "*", "+"):
        gap = (.27 if mark == "|" else .56) * width
        depth = (.72 if len(text) == 3 else .65) * width
        height = (.56 if mark == "|" else .53) * width
        thickness = .92 * stroke * hypot(depth, height)
        offset = thickness / (2 * height)
        x = center
        if len(text) == 2:
            shift = (gap + depth + offset - .44 * width) / 2
            x += shift if text.startswith("<") else -shift
        if mark == "|":
            bar(x, .71 * width)
        else:
            place(mark, x, axis, .91 * width, 1.55 * width)
        for sign, char in ((-1, "<"), (1, ">")):
            if char not in text:
                continue
            end = x + sign * gap
            tip = end + sign * depth
            outer = height + thickness / (2 * depth)
            inner = height - thickness / (2 * depth)
            polygon((tip + sign * offset, axis), (end, axis - sign * outer),
                    (end, axis - sign * inner), (tip - sign * offset, axis),
                    (end, axis + sign * inner), (end, axis + sign * outer))
        return

    # Preserve the native colon pairings and nested chevrons.
    advance = .62 if text in ("<<<", ">>>") else .83
    spans = [width * (.53 if char == ":" else advance) for char in text]
    x = (len(text) * width - sum(spans)) / 2
    for char, span in zip(text, spans):
        max_width = width * .74 if char in "<>" else span * .85
        max_height = width * (.84 if char == ":" else 1.12)
        place(char, x + span / 2, axis, max_width, max_height)
        x += span
