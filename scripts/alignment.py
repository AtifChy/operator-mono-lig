"""Compare compiled ligature ink bounds to their original characters, in cells."""
import csv
import sys
from functools import lru_cache
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

from shaping import sequences


def measure(path):
    with TTFont(path) as font:
        glyphs = font.getGlyphSet()
        cmap = font.getBestCmap()
        width = glyphs["equal"].width

        @lru_cache(None)
        def bounds(name):
            pen = BoundsPen(glyphs)
            glyphs[name].draw(pen)
            return pen.bounds

        for name, text in sequences(Path("ligature"), path.stem):
            boxes = [bounds(cmap[ord(c)]) for c in text]
            left = min(i*width + b[0] for i, b in enumerate(boxes))
            right = max(i*width + b[2] for i, b in enumerate(boxes))
            low, high = min(b[1] for b in boxes), max(b[3] for b in boxes)
            x0, y0, x1, y1 = bounds(name)
            start = (len(text)-1) * width
            yield (path.stem, text, (y1-y0)/(high-low), (x1-x0)/(right-left),
                   (x0+x1+2*start-left-right)/(2*width), (y0+y1-low-high)/(2*width),
                   (x0+x1+2*start-len(text)*width)/(2*width))


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("face", "text", "height_ratio", "width_ratio", "dx", "dy", "center_x"))
    for path in sorted(Path("build").glob("*.otf")):
        for face, text, *metrics in measure(path):
            writer.writerow([face, text, *(round(v, 3) for v in metrics)])
