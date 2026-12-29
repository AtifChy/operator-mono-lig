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
        # Fit whole lobes between joins. Single-headed arrows have a
        # trough at each end, so the two directions mirror one another.
        heads = len(prefix) + len(suffix)
        # Leave daylight inside each chevron. Overlapping contours otherwise
        # knock out the tip under even-odd rasterization in Chromium.
        clearance = .22 * width + .85 * stroke
        if prefix:
            start += clearance
        if suffix:
            end -= clearance
        lobes = 2 * shaft.count("~") + heads
        amplitude = width * .125
        if heads == 1 or shaft == "-~":
            amplitude = -amplitude
        mid = (start + end) / 2
        a = mid if shaft.startswith("-") else start
        b = mid if shaft.endswith("-") else end
        quarter = (b - a) / (2 * lobes)

        # Cubic Hermite interpolation of sin at quarter periods. The
        # control offset at a zero crossing is amplitude * (pi/2) / 3.
        knots = []
        for i in range(2 * lobes + 1):
            peak = amplitude if i % 4 < 2 else -amplitude
            rise = 0 if i % 2 else peak * .5235987756
            if (i == 0 and (prefix or a != start)) or (
                    i == 2 * lobes and (suffix or b != end)):
                rise = 0
            knots.append((a + i * quarter, peak if i % 2 else 0, rise))

        def edge(y, direction):
            points = knots[::direction]
            dx = direction * quarter / 3
            for (x0, y0, r0), (x1, y1, r1) in zip(points, points[1:]):
                pen.curveTo((x0 + dx, y + y0 + direction * r0),
                            (x1 - dx, y + y1 - direction * r1), (x1, y + y1))

        # Trace the bar and wave together to avoid seams at the joins.
        top, bottom = axis + half, axis - half
        pen.moveTo((start, top))
        if a != start:
            pen.lineTo((a, top))
        edge(top, 1)
        if b != end:
            pen.lineTo((end, top))
        pen.lineTo((end, bottom))
        if b != end:
            pen.lineTo((b, bottom))
        edge(bottom, -1)
        if a != start:
            pen.lineTo((start, bottom))
        pen.closePath()
    else:
        bar(start, end, axis)
