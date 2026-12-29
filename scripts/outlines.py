"""Read and write standalone Type 2 outlines in the project's XML format."""

from types import SimpleNamespace
from xml.etree import ElementTree as ET

from fontTools.misc.psCharStrings import T2CharString
from fontTools.pens.boundsPen import BoundsPen


def read_outline(source):
    root = ET.parse(source).getroot()
    width = int(root.attrib["width"])
    private = SimpleNamespace(nominalWidthX=0, defaultWidthX=width, Subrs=[])
    original = T2CharString(private=private)
    original.fromXML("CharString", {}, [root.findtext("CharString")])
    return width, original


def glyph_xml(target, width, pen, *, horizontal_edges=()):
    result = pen.getCharString(optimize=False)
    if horizontal_edges:
        deltas = [y - prev for y, prev in zip(horizontal_edges, [0, *horizontal_edges])]
        result.program[:0] = [*deltas, "hstem"]
    result.private = SimpleNamespace(nominalWidthX=0, defaultWidthX=width, Subrs=[])
    bounds = BoundsPen(None)
    result.draw(bounds)
    lsb = round(bounds.bounds[0])
    lines = []
    operands = []
    for token in result.program:
        operands.append(str(token))
        if isinstance(token, str):
            lines.append("        " + " ".join(operands))
            operands = []
    result.compile()
    return "\n".join([
        f'<Glyph name="{target}" lsb="{lsb}" width="{width}">',
        "    <CharString>", *lines, "    </CharString>",
        "    <Subrs/>", "    <GlobalSubrs/>", "</Glyph>", "",
    ])
