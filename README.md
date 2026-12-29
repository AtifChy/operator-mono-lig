# Operator Mono Ligatures

[![All Contributors](https://img.shields.io/badge/all_contributors-6-orange.svg?style=flat-square)](#contributors-)

<img src="./images/operator-mono-lig.png" />

This project will generate new OpenType fonts for [Operator Mono](https://www.typography.com/fonts/operator/styles/) that includes ligatures similar to
those found in the popular [Fira Code](https://github.com/tonsky/FiraCode) font.

These ligatures were custom created using [Glyphs](https://glyphsapp.com/).
There are even italic versions of the ligatures.

The default build includes 158 fixed sequences and contextual rules for
long dividers, arrows and hexadecimal prefixes. The 98 operators listed in
[`definitions/operators.txt`](definitions/operators.txt) are drawn at build
time from your font's punctuation, stroke width and italic angle. For
example, `0xFF` uses the font's multiplication sign for `x` only when a
hex digit follows. The underlying text stays unchanged.

Use the Python interpreter that has FontTools and skia-pathops installed. The build calls
`python` on Windows or `python3` elsewhere; set `PYTHON` to override the
executable. Run `python scripts/audit.py --built` with uharfbuzz installed
to check coverage against the 154-string Fira Code 6.2 sample.

All 18 faces support continuous dividers and arrows with either or both
heads. Type three or more hyphens or four or more equals signs for a plain
divider. Two or more `#` characters form a continuous hash divider of any
length. Short operators such as `--`, `==` and `===` keep their own designs.

```text
------------------------   =====================
<----------------------    <======================
---------------------->    ======================>
<--------------------->    <=====================>
```

Enable `calt` in your editor. Long lines use repeated one-cell segments
with no fixed length limit within a shaping run. Some editors split text
at syntax highlighting boundaries. Regenerate segments after the other
outlines with `python scripts/runs.py`; use `--check` for verification.

Short arrows use fixed-length drawings, including:

```text
--->  ---->  <---  <----  <-->  <--->  <---->
===>  ====>  <===  <====  <==>  <===>  <====>
```

The build uses the checked-in XML. To regenerate these unhinted outlines
from each face's three-cell arrows, run `python scripts/arrows.py` with
FontTools installed. Use `--check` to verify them without writing files.
See the [coverage audit](definitions/README.md) for the Fira Code sample.

Book, Light and their italics also include `::`, `!!`, `;;`, `<<`, `>>`,
`<<=`, `</>`, `+=`, `-=`, `*=`, `/=`, `www` and triple single and double
quotes. These outlines scale the corresponding SSm designs to the standard
cell width without carrying over size-specific hints. Regenerate with
`python scripts/parity.py` followed by `node genspacers.js`, or verify the
outlines with `python scripts/parity.py --check`.

## 🎉 What's New in Version 2.5

<img src="./images/new-ligatures-2.5.png"/>

## 🎉 What's New in Version 2

<img src="./images/new-ligatures.png"/>

All new redesigned ligatures with better hinting. Updated font generation to support advanced OpenType features
like those found in Fira Code. For example, the cursor now moves inside the ligature. It also handles repeating
characters properly.

<img src="./images/caret-position.gif" />

## 👀 <a href="https://htmlpreview.github.io/?https://github.com/kiliman/operator-mono-lig/blob/master/images/preview/normal/index.html">Click here to see preview images of all ligatures</a>

With the awesome help from [Mark Skelton](https://github.com/mskelton), we now have the full set of ligatures for
the following fonts. Thanks Mark, and thanks to all of you who have been patiently waiting for these ligatures to be completed.

- Operator Mono SSm Light/Light Italic
- Operator Mono SSm Book/Book Italic
- Operator Mono SSm Medium/Medium Italic
- Operator Mono SSm Bold/Bold Italic
- Operator Mono Light/Light Italic
- Operator Mono Book/Book Italic
- Operator Mono XLight/XLight Italic
- Operator Mono Medium/Medium Italic
- Operator Mono Bold/Bold Italic

### Regenerating the additional standard weights

The standard family uses weights 200 (XLight), 300 (Light), 400 (Book),
500 (Medium) and 700 (Bold). Windows links Book and Bold and their italics
under `Operator Mono Lig`.

The normal build uses checked-in glyphs. To regenerate the six faces marked
`generated` after changes to the Light or SSm designs, run
`python scripts/weights.py` with FontTools and `skia-pathops==0.9.2`.
Add `--check` to verify the files without changing them. XLight reduces
Light's stroke widths by 14 units. Medium and Bold scale their corresponding
SSm outlines to 550-unit cells. Generated outlines have no manual hinting.

## ☑️ Take the poll

Which font weight of Operator Mono do you use? Also note difference between Screen Smart (SSm) and regular version. This will help prioritize the order of development.

[![](https://api.gh-polls.com/poll/01C6T4C3FBG21KVS7FAW7Z09B2/Operator%20Mono%20SSm%20Book)](https://api.gh-polls.com/poll/01C6T4C3FBG21KVS7FAW7Z09B2/Operator%20Mono%20SSm%20Book/vote)
[![](https://api.gh-polls.com/poll/01C6T4C3FBG21KVS7FAW7Z09B2/Operator%20Mono%20SSm%20Medium)](https://api.gh-polls.com/poll/01C6T4C3FBG21KVS7FAW7Z09B2/Operator%20Mono%20SSm%20Medium/vote)
[![](https://api.gh-polls.com/poll/01C6T4C3FBG21KVS7FAW7Z09B2/Operator%20Mono%20SSm%20Light)](https://api.gh-polls.com/poll/01C6T4C3FBG21KVS7FAW7Z09B2/Operator%20Mono%20SSm%20Light/vote)
[![](https://api.gh-polls.com/poll/01C6T4C3FBG21KVS7FAW7Z09B2/Operator%20Mono%20Book)](https://api.gh-polls.com/poll/01C6T4C3FBG21KVS7FAW7Z09B2/Operator%20Mono%20Book/vote)
[![](https://api.gh-polls.com/poll/01C6T4C3FBG21KVS7FAW7Z09B2/Operator%20Mono%20Medium)](https://api.gh-polls.com/poll/01C6T4C3FBG21KVS7FAW7Z09B2/Operator%20Mono%20Medium/vote)
[![](https://api.gh-polls.com/poll/01C6T4C3FBG21KVS7FAW7Z09B2/Operator%20Mono%20Light)](https://api.gh-polls.com/poll/01C6T4C3FBG21KVS7FAW7Z09B2/Operator%20Mono%20Light/vote)

> NOTE: Because _Operator Mono_ is not a free font, you must have the original font files. This utility
> will merge the ligature definitions into a copy of the original font. The new font family is named _Operator Mono Lig_ so you can install it side-by-side with the original font.

## Prerequisites

- The original _Operator Mono_ font... of course.
- Python (v2.7+)
  - **NOTE**: For Mac, the default system Python v2.7 doesn't work. Make sure you install Python 3.
- Node.js
- Install _fonttools_ from https://github.com/fonttools/fonttools
  - Windows/Linux: `pip install fonttools skia-pathops`
    - **NOTE**: For Windows you should use a console with administrative permissions if your Python sit under `C:\PythonX`
    - **NOTE**: For Linux in WSL/WSL2, ensure that _fonttools_ is added to PATH after install. Alternatively, consider installing via `sudo apt install fonttools`.
  - Mac: `pip3 install fonttools skia-pathops` (from Python 3)

## Live playground

After building, run `npm install` (including dev dependencies) and
`npm run playground`. Open [Ligature Lab](http://127.0.0.1:4173/).
The server listens on loopback. It serves the matching local originals
and patched fonts, Monaco and Fira Code Regular 6.2. Set `PORT` to change ports.

Edit any pane to compare identical text. Select an operator to magnify it,
or type it into Inspect. The ligatures switch affects the patched pane;
the other two remain references. Reviews are stored locally in this browser
per face and sequence. The page reloads font data after a rebuild without
resetting the editor. Use `Ctrl+C` in the server terminal to stop it.

For a static comparison of chevron and dollar joins across all built faces,
run `uv run --no-project --with fonttools --with uharfbuzz --with freetype-py --with pillow python scripts/specimen.py --angles --size 14`.
Open `build/angles-14.png`. Repeat with `--size 48` to inspect the curves.

## Installation

Once all the prerequisites have been installed, clone this repo or download latest release from [Releases](https://github.com/kiliman/operator-mono-lig/releases) and unzip.

Place your licensed OpenType files in `fonts/` or one level below it, for
example `fonts/Operator Mono/` and `fonts/Operator Mono SSm/`. The build
checks `fonts/` first, then its subfolders, then `original/`.
Intermediate TTX files go in `build/` and
source files are left untouched. Use filenames without spaces, for example:

- OperatorMonoSSm-Book.otf
- OperatorMonoSSm-BookItalic.otf
- OperatorMono-Light.otf
- OperatorMono-LightItalic.otf
- etc.

Finally, run the following commands to install npm dependencies and build the font files. The new font files will be placed in the `build` folder. You can now install these fonts on your system.

```sh
npm install

# Windows PowerShell
.\build.bat
# Or run with uv to supply the Python dependencies:
uv run --no-project --with fonttools --with skia-pathops cmd /c build.bat

# Linux/Mac
./build.sh
```

### Docker

If you use Docker, you can also use the executable Docker image [here](https://github.com/drod3763/kiliman-operator-mono-lig-docker). It handles all the prerequisite installation for you, you just need to:

1. Clone the repo [located here](https://github.com/drod3763/kiliman-operator-mono-lig-docker).
1. Copy your _Operator Mono_ OpenType files into the `input` folder.
1. From the command line run:
   ```sh
   docker-compose run --rm operator-mono-lig
   ```

The image will build and execute the conversion. The new font files will be generated into the `build` folder.

## Configure Your Code Editor

You can now select the newly generated font in your code editor. Make sure you enable font ligatures and set the desired font weight if using Windows. The code block below shows what this might look like if using VS Code.

```json
  "editor.fontFamily": "OperatorMonoSSmLig-Book",
  "editor.fontLigatures": true,
  // for Windows
  "editor.fontFamily": "Operator Mono SSm Lig",
  "editor.fontLigatures": true,
  "editor.fontWeight": "500",   // adjust for desired weight
```

## 🔧 Customize the generated font

By default, all available ligatures will be added to the generated font. However, if you don't like a particular
ligature, or would prefer to use an alternate glyph, you can create a `profiles.ini` file in the `./original` folder
to configure how the font should be built.

You can create one or more profiles. Each profile will have a set of directives. You can specify alternate glyphs for
a given ligature. You can also prevent a ligature from being added.

Each profile will be listed with `[profile name]` (the first profile should be named default). The generated font will
include the profile name. For example `[Go]` would generate the font: _Operator Mono Lig Go_. This way you can configure
a different set of ligatures for each language in your favorite code editor.

```ini
# name of profile (one or more sections, first should be name default)
[default]
# glyph=altglyph
greater_equal.liga=greater_equal.2.liga

# do not include glyph (add ! prefix)
!equal_equal.liga

# another optional section (will create a font named Operator Mono Lig Go)
[Go]
... add custom directives for this font ...
```

## 😍 Thank You

Thanks to Hoefler&Co for making such an amazing font. It makes writing code truly pleasurable.

Thanks also to all of you for your kinds words of encouragement and feedback. I really
appreciate it.

## ✨ Contributors

Thanks goes to these wonderful people ([emoji key](https://allcontributors.org/docs/en/emoji-key)):

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<!-- prettier-ignore-start -->
<!-- markdownlint-disable -->
<table>
  <tbody>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/kiliman"><img src="https://avatars3.githubusercontent.com/u/47168?v=4?s=100" width="100px;" alt="Kiliman"/><br /><sub><b>Kiliman</b></sub></a><br /><a href="https://github.com/kiliman/operator-mono-lig/commits?author=kiliman" title="Code">💻</a> <a href="https://github.com/kiliman/operator-mono-lig/commits?author=kiliman" title="Documentation">📖</a> <a href="#design-kiliman" title="Design">🎨</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/mskelton"><img src="https://avatars3.githubusercontent.com/u/25914066?v=4?s=100" width="100px;" alt="Mark Skelton"/><br /><sub><b>Mark Skelton</b></sub></a><br /><a href="#design-mskelton" title="Design">🎨</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/drod3763"><img src="https://avatars2.githubusercontent.com/u/7785716?v=4?s=100" width="100px;" alt="Derick Rodriguez"/><br /><sub><b>Derick Rodriguez</b></sub></a><br /><a href="https://github.com/kiliman/operator-mono-lig/commits?author=drod3763" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/amitkparekh"><img src="https://avatars3.githubusercontent.com/u/7276308?v=4?s=100" width="100px;" alt="Amit Parekh"/><br /><sub><b>Amit Parekh</b></sub></a><br /><a href="https://github.com/kiliman/operator-mono-lig/commits?author=amitkparekh" title="Documentation">📖</a> <a href="#design-amitkparekh" title="Design">🎨</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/CandySunPlus"><img src="https://avatars0.githubusercontent.com/u/502700?v=4?s=100" width="100px;" alt="NikSun"/><br /><sub><b>NikSun</b></sub></a><br /><a href="#design-CandySunPlus" title="Design">🎨</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Jakob6174"><img src="https://avatars3.githubusercontent.com/u/40262817?v=4?s=100" width="100px;" alt="Jakob Pearson"/><br /><sub><b>Jakob Pearson</b></sub></a><br /><a href="https://github.com/kiliman/operator-mono-lig/commits?author=Jakob6174" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Kilua99"><img src="https://avatars.githubusercontent.com/u/44760686?v=4?s=100" width="100px;" alt="kilua99"/><br /><sub><b>kilua99</b></sub></a><br /><a href="https://github.com/kiliman/operator-mono-lig/commits?author=Kilua99" title="Documentation">📖</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/GlorifiedBicycle"><img src="https://avatars.githubusercontent.com/u/71753585?v=4?s=100" width="100px;" alt="Reland Boyle"/><br /><sub><b>Reland Boyle</b></sub></a><br /><a href="https://github.com/kiliman/operator-mono-lig/commits?author=GlorifiedBicycle" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="http://killua.me/"><img src="https://avatars.githubusercontent.com/u/457822?v=4?s=100" width="100px;" alt="Luigi"/><br /><sub><b>Luigi</b></sub></a><br /><a href="https://github.com/kiliman/operator-mono-lig/commits?author=killua99" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/tweks"><img src="https://avatars.githubusercontent.com/u/564556?v=4?s=100" width="100px;" alt="Tomek Weksej"/><br /><sub><b>Tomek Weksej</b></sub></a><br /><a href="https://github.com/kiliman/operator-mono-lig/commits?author=tweks" title="Code">💻</a></td>
    </tr>
  </tbody>
</table>

<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->

<!-- ALL-CONTRIBUTORS-LIST:END -->

This project follows the [all-contributors](https://github.com/all-contributors/all-contributors) specification. Contributions of any kind welcome!
