"""Adapt selected SSm ligatures to the corresponding standard face."""

import argparse
from pathlib import Path

from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from outlines import glyph_xml, read_outline

ROOT = Path(__file__).resolve().parents[1] / "ligature"
NAMES = """
asterisk_equal colon_colon exclam_exclam greater_greater hyphen_equal
less_less_equal less_less less_slash_greater plus_equal quotedbl_quotedbl_quotedbl
quotesingle_quotesingle_quotesingle semicolon_semicolon slash_equal w_w_w
""".split()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    count = 0
    for target in sorted(ROOT.glob("OperatorMonoLig-*/glyphs")):
        if (target.parent / "generated").exists():
            continue
        style = target.parent.name.split("-")[1]
        source = ROOT / f"OperatorMonoSSmLig-{style}" / "glyphs"
        width, _ = read_outline(target / "equal_equal.liga.xml")
        for name in NAMES:
            path = target / f"{name}.liga.xml"
            source_width, outline = read_outline(source / path.name)
            scale = width / source_width
            pen = T2CharStringPen(None, None)
            outline.draw(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
            xml = glyph_xml(path.stem, width, pen)
            if args.check:
                if not path.exists() or path.read_text() != xml:
                    raise SystemExit(f"Missing or stale: {path}")
            else:
                path.write_bytes(xml.encode())
            count += 1
    print(f"{count} standard glyphs {'verified' if args.check else 'generated'}")


if __name__ == "__main__":
    main()
