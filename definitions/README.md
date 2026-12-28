`fira-code-6.2.txt` is a sample of strings that change glyph IDs with
`calt` enabled in Fira Code Regular 6.2. It includes named ligatures and
contextual probes, including several lengths of arrows. A change can affect
only part of a probe. This is neither an exhaustive list of contexts nor a
visual comparison.

Run `python scripts/audit.py` with Python 3.9+ and FontTools to compare
the sample against default XML names in every face. This counts exact
sequence matches before profile overrides. To reproduce the sample, install
uharfbuzz and run `python scripts/audit.py --refresh Fira_Code_v6.2.zip`
with the [official archive](https://github.com/tonsky/FiraCode/releases/download/6.2/Fira_Code_v6.2.zip).
The script checks the archive digest and reads the reference font in memory.

Run `npm test` for rule generation tests. With Node, FontTools, uharfbuzz
and pytest installed, run `python -m pytest tests` to compile `calt` into
synthetic fonts and exercise the defaults for all faces. To check real
builds, run `python scripts/shaping.py build/OperatorMonoLig-Book.otf`
and append any other default face paths. The checker verifies spacer IDs,
the final glyph, cell count and uniform advances with `calt` on and off.

With `freetype-py` and `Pillow` installed alongside FontTools and uharfbuzz,
run `python scripts/specimen.py --size 14` to render the default builds
into `build/specimen-14.png`. Omit `--size` for a 24 px proof.
