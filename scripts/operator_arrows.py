"""Joined arrow, turnstile and wave operators, in upright cell coordinates."""

SEQUENCES = """-< -<< ->> -| -~ <-< <-| <<- <<->> <=| =>> >- >-> >>-
_|_ |- |-> |=> ||- ~- ~> ~~> <~ <~> <~~ ~~""".split()


def draw(pen, text, width, axis, stroke):
    half = stroke / 2
    left = width * .16
    right = len(text) * width - left
    height = width * .51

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
        bar(left, right, axis - height)
        polygon((center - half, axis + height), (center + half, axis + height),
                (center + half, axis - height), (center - half, axis - height))
        return

    def terminal(chars, x, direction):
        for char in chars:
            if char == "|":
                edge = x + direction * stroke
                low, high = sorted((x, edge))
                polygon((low, axis + height), (high, axis + height),
                        (high, axis - height), (low, axis - height))
                x += direction * width * .43
                join = edge - direction * half
                continue
            # Point away from the shaft for a normal head, inward for a tail.
            outward = (char == "<") == (direction == 1)
            depth = width * .59
            tip = x if outward else x + direction * depth
            sign = direction if outward else -direction
            back = tip + sign * depth
            pts = [(tip, axis + half), (back, axis + height + half),
                   (back + sign * half, axis + height - half),
                   (tip + sign * stroke * 1.18, axis),
                   (back + sign * half, axis - height + half),
                   (back, axis - height - half), (tip, axis - half)]
            polygon(*(pts if sign == 1 else pts[::-1]))
            join = tip + direction * half
            x += direction * width * .62
        return join if chars else x

    prefix = text[:len(text) - len(text.lstrip("<>|"))]
    suffix = text[len(text.rstrip("<>|")):]
    start = terminal(prefix, left, 1)
    end = terminal(suffix[::-1], right, -1)
    shaft = text[len(prefix):len(text) - len(suffix)]
    if shaft == "=":
        offset = width * .2
        for y in (axis + offset, axis - offset):
            bar(start + (offset if prefix.startswith("<") else 0),
                end - (offset if suffix.endswith(">") else 0), y)
    elif "~" in shaft:
        # Use the same winding as the heads where the contours overlap.
        step = (end - start) / len(shaft)
        for i, char in enumerate(shaft):
            a, b = start + step * i, start + step * (i + 1)
            if char == "-":
                bar(a, b, axis)
                continue
            amplitude = width * .46
            pen.moveTo((a, axis + half))
            pen.curveTo((a + step * .35, axis + half + amplitude),
                        (b - step * .35, axis + half - amplitude), (b, axis + half))
            pen.lineTo((b, axis - half))
            pen.curveTo((b - step * .35, axis - half - amplitude),
                        (a + step * .35, axis - half + amplitude), (a, axis - half))
            pen.closePath()
    else:
        bar(start, end, axis)
