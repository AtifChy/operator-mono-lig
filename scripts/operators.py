"""Draw local ligatures using the supplied face's proportions and punctuation."""

import json
import math
import sys
from pathlib import Path

import pathops
from fontTools.agl import UV2AGL
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

from outlines import glyph_xml
import operator_arrows
import operator_brackets

REGISTRY = Path(__file__).resolve().parents[1] / "definitions" / "operators.txt"


def merged(drawing):
    """Resolve overlaps before CFF export so even-odd rasterizers keep the joins."""
    path = pathops.Path()
    drawing.replay(path.getPen())
    path.simplify()
    result = RecordingPen()
    path.draw(result)
    return result


def polygon(pen, *points):
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()


def rail(pen, left, right, y, thickness):
    half = thickness / 2
    polygon(pen, (left, y - half), (left, y + half),
            (right, y + half), (right, y - half))


def hash_pair(pen, text, w, y, stroke, place, component):
    """Extend the hash rails to meet a bracket, or its leg into a baseline."""
    reverse = text == "]#"
    center = (1.39 if reverse else .61) * w
    half = stroke * .43
    h = .56 * w
    base = y - h
    foot = component("_")[1][1]
    for side in (-1, 1):
        x = center + side * .19 * w
        extended = "_" in text and side == 1
        bottom = foot if extended else base
        lean = .08*w if extended else .06*w
        polygon(pen, (x - lean - half, bottom), (x + .06*w - half, y + h),
                (x + .06*w + half, y + h), (x - lean + half, bottom))
    # The hash rails and bracket meet on the same contour centerline.
    # Mixing the native bracket's reverse winding with the rails can
    # punch out holes. Use matching clockwise paths at all junctions.
    joint = (2 - 1.28 if reverse else 1.28) * w
    offset_y = .245 if text == "#{" else .19
    for offset in (-offset_y, offset_y):
        left, right = center - .47*w, center + .47*w
        if reverse:
            left = joint
        elif text in ("#(", "#[", "#{"):
            right = joint + (.04*w if text == "#(" else 0)
        elif text == "#=":
            right = 1.88*w
        rail(pen, left, right, y + offset*w, stroke)
    if text in ("#[", "]#"):
        _, low, _, high = component("]" if reverse else "[")[1]
        rail(pen, joint - half, joint + half, (high+low)/2, high-low)
        tip = (.14 if reverse else 1.86)*w
        for level in (low+half, high-half):
            rail(pen, min(joint, tip), max(joint, tip), level, 2*half)
    elif text == "#(":
        end = 1.79*w
        _, low, _, high = component("(")[1]
        pen.moveTo((end, low))
        pen.curveTo((end-.69*w-half, y-.36*w), (end-.69*w-half, y+.36*w), (end, high))
        pen.lineTo((end+half, high-stroke))
        pen.curveTo((end-.69*w+half, y+.32*w), (end-.69*w+half, y-.32*w), (end+half, low+stroke))
        pen.closePath()
    elif text == "#{":
        # Leave an open notch at the waist between the two horizontal bars.
        t = min(2*half, .165*w)
        _, low, _, high = component("{")[1]
        for side in (-1, 1):
            h = high-y if side == 1 else y-low
            def pt(x, dy):
                return joint + x, y + side * dy
            p = pen if side == 1 else ReverseContourPen(pen)
            p.moveTo(pt(-t/2, 0))
            p.lineTo(pt(-t/2, .45*w))
            p.curveTo(pt(-t/2, h-.04*w), pt(.08*w, h), pt(.36*w, h))
            p.lineTo(pt(.57*w, h))
            p.lineTo(pt(.57*w, h-t))
            p.lineTo(pt(.36*w, h-t))
            p.curveTo(pt(.08*w+t/2, h-t), pt(t/2, h-.04*w-t), pt(t/2, .45*w))
            p.lineTo(pt(t/2, 0))
            p.closePath()
        rail(pen, joint-.23*w, joint, y, t*.76)
    elif "_" in text:
        end = (2.74 if text == "#_(" else 1.88) * w
        rail(pen, center + .11*w - half, end, foot + half, 2*half)
        if text == "#_(":
            pen.moveTo((end, foot))
            pen.curveTo((2.03*w, foot + .4*w), (2.03*w, y + .38*w), (end, y + .78*w))
            pen.lineTo((end + half, y + .78*w - stroke))
            pen.curveTo((2.03*w + stroke, y + .33*w), (2.03*w + stroke, foot + .47*w),
                        (end + half, foot + 2*half))
            pen.closePath()
    elif text != "#=":
        place(text[-1], 1.56*w, y if text == "#:" else None, .79*w, 1.36*w)


def brace_pipe(pen, text, width, axis, stroke):
    """Mirror one brace in two-cell space before applying the face's slant."""
    direction = 1 if text == "{|" else -1
    t = stroke / width
    # Keep enough daylight between the flat terminals and the upright at 14px.
    pipe = 1.63
    end = pipe - t / 2 - .14
    def point(x, y):
        return (width * (1 + direction * (x - 1)), axis + width * y)

    polygon(pen, point(pipe-t/2, -.75), point(pipe-t/2, .75),
            point(pipe+t/2, .75), point(pipe+t/2, -.75))
    pen.moveTo(point(end, .75))
    pen.lineTo(point(.88, .75))
    pen.curveTo(point(.58, .75), point(.49, .66), point(.49, .42))
    pen.lineTo(point(.49, .26))
    pen.curveTo(point(.49, .11), point(.42, t/2), point(.19, t/2))
    pen.lineTo(point(.19, -t/2))
    pen.curveTo(point(.42, -t/2), point(.49, -.11), point(.49, -.26))
    pen.lineTo(point(.49, -.42))
    pen.curveTo(point(.49, -.66), point(.58, -.75), point(.88, -.75))
    pen.lineTo(point(end, -.75))
    pen.lineTo(point(end, -.75+t))
    pen.lineTo(point(.88, -.75+t))
    pen.curveTo(point(.58+t, -.75+t), point(.49+t, -.66+t), point(.49+t, -.42))
    pen.lineTo(point(.49+t, -.26))
    pen.curveTo(point(.49+t, -.1), point(.49+t*.6, -.04), point(.42+t*.4, 0))
    pen.curveTo(point(.49+t*.6, .04), point(.49+t, .1), point(.49+t, .26))
    pen.lineTo(point(.49+t, .42))
    pen.curveTo(point(.49+t, .66-t), point(.58+t, .75-t), point(.88, .75-t))
    pen.lineTo(point(end, .75-t))
    pen.closePath()


def rise_edge(pen, start, end, side):
    """Offset one shared S curve so the stroke stays even around the bend."""
    a, b = (sum(pair) / 2 for pair in (start, end))
    reach = (b.real - a.real) * .49
    c, d = a + reach, b - reach

    def point(t):
        u = 1 - t
        center = u**3*a + 3*u*u*t*c + 3*u*t*t*d + t**3*b
        tangent = u*u*(c-a) + 2*u*t*(d-c) + t*t*(b-d)
        normal = 1j * tangent / abs(tangent)
        # Blend the native endpoint widths and preserve their small x offsets.
        mix = t*t*(3-2*t)
        delta = (1-mix)*(start[0]-start[1]) + mix*(end[0]-end[1])
        return center + side * (normal*delta.imag + normal.imag**2*delta.real) / 2

    def xy(z):
        return z.real, z.imag

    # Cubic Hermite segments share positions and tangents at every knot.
    steps = 6
    for k in range(steps + 1):
        t = 1 - k/steps if side > 0 else k/steps
        z = point(t)
        h = .0001
        handle = -side * (point(t+h) - point(t-h)) / (6*h*steps)
        if k:
            pen.curveTo(xy(previous), xy(z-handle), xy(z))
        previous = z + handle


def wave_at(pen, face):
    """Continue the tilde into the native @ arch, omitting its lower sweep."""
    wave = face.component("~")[0].value
    at = face.component("@")[0].value
    w = face.width
    # Move the two originals closer without scaling either outline.
    inset = round(.055 * w)
    advance = w - 2 * inset
    p = TransformPen(pen, (1, 0, 0, 1, face.slant * face.axis + inset, 0))
    right = TransformPen(p, (1, 0, 0, 1, advance, 0))
    # Find the descending outer arc by geometry; the italic has more nodes.
    i = next(i for i, (op, args) in enumerate(at) if op == "curveTo"
             and at[i-1][1][-1][1] > face.axis > args[-1][1]
             and args[-1][0] < .25 * w)
    crown = tuple(complex(*at[j][1][-1]) + advance for j in (i-1, 3))
    right.moveTo(at[3][1][-1])
    for op, args in at[4:i]:
        getattr(right, op)(*args)
    # Widen and slightly lift the tilde trough, retaining the left terminal.
    middle = (complex(*wave[3][1][-1]) + complex(*wave[0][1][-1])) / 2
    middle += (.048 + .025j)*w
    half = .44j * face.stroke
    trough = middle + half, middle - half
    rise_edge(p, trough, crown, 1)
    _, b, c = wave[4][1]
    p.curveTo((middle.real-.15*w, trough[0].imag), b, c)
    for op, args in wave[5:8]:
        getattr(p, op)(*args)
    p.curveTo(wave[8][1][0], (middle.real-.18*w, trough[1].imag),
              (middle.real, trough[1].imag))
    rise_edge(p, trough, crown, -1)
    p.closePath()
    counter = next(j for j in range(i+1, len(at)) if at[j][0] == "moveTo")
    for op, args in at[counter:]:
        getattr(right, op)(*args)


def draw_group(pen, text, width, axis, stroke, place, component):
    """Optically group punctuation, centering operators on the math axis."""
    length = len(text) * width
    center = length / 2
    if text == "___":
        place("_", center, None, length, width, stretch=True)
        return
    if "#" in text:
        hash_pair(pen, text, width, axis, stroke, place, component)
        return
    if text in ("{|", "|}"):
        _, low, _, high = component("{" if "{" in text else "}")[1]
        brace_pipe(TransformPen(pen, (1, 0, 0, (high-low)/(1.5*width), 0, (low+high)/2)),
                   text, width, 0, stroke)
        return
    if text in ("[|", "|]"):
        side = 1 if text[0] == "|" else -1
        outer = center + side * width * .63
        inner = center - side * width * .26
        _, low, _, high = component("|")[1]
        axis = (high+low)/2
        rail(pen, outer - stroke/2, outer + stroke/2, axis, high-low)
        for sign in (-1, 1):
            rail(pen, min(outer, inner), max(outer, inner),
                 axis + sign * (high-low-stroke)/2, stroke)
        x = center - side * width * .49
        place("|", x, None, width, 2*width)
        return
    if text in ("/==", "=/="):
        x = center if text == "=/=" else width * .6
        half = stroke * .52
        _, low, _, high = component("/")[1]
        h = (high-low)/2
        mid = (high+low)/2
        dx = width * .42
        polygon(pen, (x - dx - half, low), (x + dx - half, high),
                (x + dx + half, high), (x - dx + half, low))
        for offset in (-width * .2, width * .2):
            start = width * .14 if text == "=/=" else x + (axis+offset-mid)*dx/h
            rail(pen, start, length - width * .14, axis + offset, stroke)
        return
    if text in ("=!=", "=:="):
        # Keep the central symbol clear between the two equality arms.
        gap = width * .32
        for side in (-1, 1):
            span = center - gap - .14 * width
            place("=", center + side * (gap + span / 2), axis, span, width, stretch=True)
        place(text[1], center, axis, 2 * gap - .14 * width, width * 1.32)
        return
    if text in ("/\\", "\\/"):
        _, low, _, high = component("/")[1]
        if text == "\\/":
            high, low = low, high
        half = stroke * .61
        polygon(pen, (center - .82 * width, low), (center - half, high),
                (center + half, high), (center + .82 * width, low),
                (center + .82 * width - 2 * half, low),
                (center, high + math.copysign(2 * half, low - high)),
                (center - .82 * width + 2 * half, low))
        return
    if text in ("//", "///"):
        for i in range(len(text)):
            x = center + (i - (len(text) - 1) / 2) * width * .57
            place("/", x, None, 2*width, 2*width)
        return
    if text in ("/*", "*/", "/*/"):
        # Give the star its own cell and keep both slashes identical in /*/.
        for i, char in enumerate(text):
            x = (i + .5) * width
            if char == "*":
                place(char, x, axis + width * .12, width * .92, width * .91)
            else:
                place(char, x, axis, width, width * 1.62)
        return
    if text == "+++":
        rail(pen, width * .12, length - width * .12, axis, stroke)
        for x in (center - width * .92, center, center + width * .92):
            rail(pen, x - stroke/2, x + stroke/2, axis, width * .88)
        return
    if text in ("**", "***"):
        for i in range(len(text)):
            x = center + (i - (len(text)-1)/2) * width * .97
            place("*", x, None, width, width)
        return
    if text in ("..", "...", ":::"):
        step = {".": .56, ":": .59}[text[0]] * width
        for i, char in enumerate(text):
            x = center + (i - (len(text) - 1) / 2) * step
            place(char, x, None if char == "." else axis, step * .88, width * 1.2)
        return
    # Group the remaining paired forms according to their actual ink bounds.
    # Retain baseline punctuation and align brackets by optical center.
    widths = {".": .28, ":": .31, "!": .37, "|": .27, "_": .74}
    sizes = [widths.get(c, .82) * width for c in text]
    gap = width * .13
    x = center - (sum(sizes) + (len(text) - 1) * gap) / 2
    for char, size in zip(text, sizes):
        y = None if char in ".!_?" else axis
        place(char, x + size / 2, y, size, width * 1.42)
        x += size + gap


class Face:
    def __init__(self, font):
        self.glyphs = font.getGlyphSet()
        self.cmap = font.getBestCmap()
        self.width = self.glyphs["equal"].width
        self.slant = math.tan(math.radians(-font["post"].italicAngle))
        self.cache = {}
        equal, (_, bottom, _, top) = self.component("=")
        self.axis = (top + bottom) / 2
        levels = sorted({y for _, args in equal.value for _, y in args})
        self.stroke = levels[1] - levels[0]

    def component(self, char):
        if char not in self.cache:
            recording = RecordingPen()
            # Remove the native slant before positioning; shear the whole
            # composition once, including any custom geometry.
            self.glyphs[self.cmap[ord(char)]].draw(
                TransformPen(recording, (1, 0, -self.slant, 1, 0, 0)))
            bounds = BoundsPen(None)
            recording.replay(bounds)
            self.cache[char] = recording, bounds.bounds
        return self.cache[char]

    def hashes(self, name, count, part=None):
        # Use the same slanted stems and horizontal rails for the short
        # drawings and repeating segments. Keep the joins on the cell edges.
        pen = RecordingPen()
        w = self.width
        left = -(count - 1) * w
        x0 = left + (round(.07 * w) if part in (None, "start") else -25)
        x1 = w - (round(.07 * w) if part in (None, "end") else -25)
        edges = []
        for sign in (-1, 1):
            y = round(self.axis + sign * w * .19 - self.stroke / 2)
            edges.extend((y, y + self.stroke))
            polygon(pen, (x0, y), (x0, y + self.stroke),
                    (x1, y + self.stroke), (x1, y))
        half = self.stroke * .43
        height = w * .55
        shift = height * (.1 + self.slant)
        for cell in range(count):
            for fraction in (.30, .70):
                x = left + (cell + fraction) * w
                polygon(pen, (x - shift - half, self.axis - height),
                        (x + shift - half, self.axis + height),
                        (x + shift + half, self.axis + height),
                        (x - shift + half, self.axis - height))
        result = T2CharStringPen(None, None)
        merged(pen).replay(result)
        return glyph_xml(name, w, result, horizontal_edges=edges)

    def draw(self, name, text):
        if set(text) == {"#"}:
            return self.hashes(name, len(text))
        drawing = RecordingPen()
        dx = -(len(text) - 1) * self.width - self.slant * self.axis
        pen = TransformPen(drawing, (1, 0, self.slant, 1, dx, 0))

        def place(char, center_x, center_y, max_width, max_height, stretch=False):
            outline, (x0, y0, x1, y1) = self.component(char)
            sy = min(1, max_height / (y1 - y0))
            sx = max_width / (x1 - x0)
            if not stretch:
                sx = sy = min(sx, sy)
            x = center_x - sx * (x0 + x1) / 2
            y = 0 if center_y is None else center_y - sy * (y0 + y1) / 2
            outline.replay(TransformPen(pen, (sx, 0, 0, sy, x, y)))

        if text == "~@":
            wave_at(pen, self)
        elif text in operator_arrows.SEQUENCES:
            operator_arrows.draw(pen, text, self.width, self.axis, self.stroke, self.component)
        elif text in operator_brackets.SEQUENCES:
            operator_brackets.draw(text, self.width, self.axis, place, pen, self.stroke, self.component)
        else:
            draw_group(pen, text, self.width, self.axis, self.stroke, place, self.component)
        wave_arrow = "~" in text and (("<" in text) != (">" in text))
        if text in operator_arrows.SEQUENCES or "#" in text or text in (
                "+++", "=/=", "/==", "[|", "|]", "<||", "<|||", "||>", "|||>"):
            drawing = merged(drawing)
        if wave_arrow and sum(op == "moveTo" for op, _ in drawing.value) != 1:
            raise ValueError(f"Expected a single connected outline for {text}")
        if text == "<~>" and sum(op == "moveTo" for op, _ in drawing.value) != 3:
            raise ValueError(f"Expected 3 disconnected outlines for {text}")
        # Shearing a full-width underline or a bold tail can move it into a
        # neighboring cell. Fit just the overhang, leaving the advance fixed.
        bounds = BoundsPen(None)
        drawing.replay(bounds)
        x0, _, x1, _ = bounds.bounds
        left = -(len(text) - 1) * self.width
        scale = min(1, len(text) * self.width / (x1 - x0))
        offset = 0
        if text in ("[|", "|]", "{|", "|}", "#!", "#:", "#?", "#_(", "#_"):
            offset = (left + self.width - (x0+x1)*scale)/2
        shift = max(left - x0 * scale, min(offset, self.width - x1 * scale))
        result = T2CharStringPen(None, None)
        drawing.replay(TransformPen(result, (scale, 0, 0, 1, shift, 0)))
        return glyph_xml(name, self.width, result)


def generate(font):
    face = Face(font)
    output = {}
    for part in ("start", "middle", "end"):
        name = "numbersign.run." + part
        output[name] = face.hashes(name, 1, part)
    for text in REGISTRY.read_text().split():
        parts = [UV2AGL[ord(c)] for c in text]
        name = "_".join(parts) + ".liga"
        output[name] = face.draw(name, text)
        for part in parts[:-1]:
            spacer = part + ".spacer"
            output[spacer] = (f'<Glyph name="{spacer}" width="{face.width}" lsb="0">'
                              '<CharString>endchar</CharString><Subrs/><GlobalSubrs/></Glyph>')
    return output


if __name__ == "__main__":
    with TTFont(sys.argv[1]) as source:
        print(json.dumps(generate(source)))
