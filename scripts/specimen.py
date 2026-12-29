"""Render local build proofs with HarfBuzz and FreeType (requires Pillow)."""

import argparse
from pathlib import Path

import freetype
import uharfbuzz as hb
from PIL import Image, ImageDraw

from shaping import sequences


def render(image, path, rows, size, top):
    face = freetype.Face(str(path))
    face.set_pixel_sizes(0, size)
    font = hb.Font(hb.Face(path.read_bytes()))
    font.scale = (size * 64, size * 64)
    ImageDraw.Draw(image).text((16, top), f"{path.stem}   {size}px", fill=90)
    for i, text in enumerate(rows):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf, {"calt": True})
        x = 16 * 64
        baseline = top + 22 + i * (size + 10) + size
        for glyph, pos in zip(buf.glyph_infos, buf.glyph_positions):
            face.load_glyph(glyph.codepoint, freetype.FT_LOAD_RENDER)
            slot = face.glyph
            bitmap = slot.bitmap
            if bitmap.width and bitmap.rows:
                mask = Image.frombytes("L", (bitmap.width, bitmap.rows), bytes(bitmap.buffer))
                left = round((x + pos.x_offset) / 64) + slot.bitmap_left
                y = baseline - slot.bitmap_top - round(pos.y_offset / 64)
                image.paste(0, (left, y), mask)
            x += pos.x_advance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=24)
    parser.add_argument("--angles", action="store_true",
                        help="Inspect chevron joins and dollar terminals across faces")
    args = parser.parse_args()
    fonts = sorted(Path("build").glob("*.otf"))
    if not fonts:
        parser.error("build a default face first")
    proofs = []
    for path in fonts:
        cases = sorted(text for _, text in sequences(Path("ligature"), path.stem))
        if args.angles:
            proofs.append((path, ["<>  <$  <$>  $>  <+>  <*>  <|>  <||  ||>",
                                  "~>  ~~>  <~  <~~  <~>  ~@  <<<  >>>  :<:  <:>"]))
        elif cases:
            rows = ["  ".join(cases[i:i + 12]) for i in range(0, len(cases), 12)]
            rows.append("0xF   0xff   0x1234   0xG")
            rows.append("#  ##  ###  ####  #####  " + "#" * 25)
            for char in "-=":
                rows.append(f"{char * 24}  <{char * 8}  {char * 8}>  <{char * 8}>")
            proofs.append((path, rows))
    if not proofs:
        parser.error("no matching default glyph sets")
    width = max(len(row) for _, rows in proofs for row in rows)
    height = sum(36 + len(rows) * (args.size + 10) for _, rows in proofs)
    image = Image.new("L", (40 + round(width * args.size * .625), height), 255)
    top = 8
    for path, rows in proofs:
        render(image, path, rows, args.size, top)
        top += 36 + len(rows) * (args.size + 10)
    label = "angles" if args.angles else "specimen"
    image.save(f"build/{label}-{args.size}.png")


if __name__ == "__main__":
    main()
