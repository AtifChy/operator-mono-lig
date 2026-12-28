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
