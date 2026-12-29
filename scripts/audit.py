"""Compare default glyph inventories with a reproducible Fira Code sample."""

import argparse
import hashlib
import io
import zipfile
from collections import defaultdict
from pathlib import Path

from fontTools.agl import toUnicode
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "definitions" / "fira-code-6.2.txt"
ZIP_SHA256 = "0949915ba8eb24d89fd93d10a7ff623f42830d7c5ffc3ecbf960e4ecad3e3e79"

# Contextual substitutions can use several glyphs without a named .liga.
# Exercise representative lengths of extensible operators.
PROBES = r"""
.= =:= =/= =!= <-< <<- <-- <- <-> -> --> ->> >-> <=< <== <<->> <=> => ==> =>> >=>
>>- >- -< -<< =<< <-| <=| |-> |=> <:> >:< >:> <:< :>: :<: :> :< >: <: \n \\ 0xF
__ ___ ==== =~ !~ /= /== -| _|_ |- ||- ## ### #### += -= *= <<= >>=
"""


def refresh(archive):
    import uharfbuzz as hb

    data = archive.read_bytes()
    if hashlib.sha256(data).hexdigest() != ZIP_SHA256:
        raise ValueError("Expected the official Fira_Code_v6.2.zip")
    with zipfile.ZipFile(io.BytesIO(data)) as files:
        raw = files.read("ttf/FiraCode-Regular.ttf")
    font = hb.Font(hb.Face(raw))

    def shape(text, enabled):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf, {"calt": enabled})
        return [g.codepoint for g in buf.glyph_infos]

    names = TTFont(io.BytesIO(raw)).getGlyphOrder()
    candidates = {toUnicode(n) for n in names if n.endswith(".liga")}
    candidates.update(PROBES.split())
    for n in range(1, 5):
        for stroke in "-=":
            candidates.update([left + stroke * n + right
                               for left, right in [("<", ""), ("", ">"), ("<", ">")]])
    active = sorted(s for s in candidates if len(s) > 1 and shape(s, True) != shape(s, False))
    REFERENCE.parent.mkdir(exist_ok=True)
    REFERENCE.write_text("\n".join(active) + "\n", encoding="utf-8")


def inventory(directory):
    return frozenset(toUnicode(p.stem) for p in directory.glob("*.liga.xml")
                     if "." not in p.stem.removesuffix(".liga"))


def audit_builds(reference):
    import uharfbuzz as hb
    from fontTools.pens.boundsPen import BoundsPen
    from shaping import generated_sequences, shape

    paths = sorted((ROOT / "build").glob("OperatorMono*Lig-*.otf"))
    if not paths:
        raise SystemExit("No default builds found")
    failures = 0
    for path in paths:
        font = hb.Font(hb.Face(path.read_bytes()))
        missing = []
        for text in sorted(reference):
            plain, active = shape(font, text, False), shape(font, text, True)
            if (plain == active or len(active) != len(text)
                    or any(gid == 0 for gid, _ in active)
                    or [a for _, a in active] != [a for _, a in plain]):
                missing.append(text)
        print(f"{path.stem}: {len(reference) - len(missing)}/{len(reference)}")
        if missing:
            print("Missing or changed spacing:", *missing)
            failures += 1
        with TTFont(path) as source:
            glyphs = source.getGlyphSet()
            cell = glyphs["equal"].width
            for name, text in generated_sequences():
                if name not in glyphs:
                    print(f"{path.name}: missing {name}")
                    failures += 1
                    continue
                bounds = BoundsPen(glyphs)
                glyphs[name].draw(bounds)
                if (not bounds.bounds or bounds.bounds[0] < -(len(text) - 1) * cell - .5
                        or bounds.bounds[2] > cell + .5):
                    print(f"{path.name}: {text} outside cells: {bounds.bounds}")
                    failures += 1
    if failures:
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", type=Path, metavar="Fira_Code_v6.2.zip")
    parser.add_argument("--built", action="store_true", help="verify actual calt output with HarfBuzz")
    args = parser.parse_args()
    if args.refresh:
        refresh(args.refresh)
    reference = set(REFERENCE.read_text(encoding="utf-8").splitlines())
    if args.built:
        return audit_builds(reference)
    generated = set((ROOT / "definitions" / "operators.txt").read_text().split())
    groups = defaultdict(list)
    for directory in sorted((ROOT / "ligature").glob("*/glyphs")):
        supported = inventory(directory) | generated | {"0xF"}
        if (directory / "equal.run.middle.xml").exists():
            supported |= {"===="}
        groups[supported].append(directory.parent.name)
    for supported, faces in groups.items():
        print(", ".join(faces))
        print(f"{len(supported)} sample and default sequences; {len(reference & supported)}/{len(reference)} declared reference matches")
        print("Missing:", *sorted(reference - supported))
        print("Outside sample:", *sorted(supported - reference))


if __name__ == "__main__":
    main()
