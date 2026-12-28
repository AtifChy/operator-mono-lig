const fs = require('fs')
const path = require('path')

for (const face of fs.readdirSync('./ligature')) {
  const dir = path.join('ligature', face, 'glyphs')
  const reference = fs.readFileSync(path.join(dir, 'equal_equal.liga.xml'), 'utf8')
  const width = reference.match(/width="(\d+)"/)[1]
  const spacers = new Set()
  for (const file of fs.readdirSync(dir)) {
    if (!/^[^.]+\.liga\.xml$/.test(file)) continue
    const components = file.split('.')[0].split('_')
    for (const name of components.slice(0, -1)) spacers.add(`${name}.spacer`)
  }
  for (const name of spacers) {
    const file = path.join(dir, `${name}.xml`)
    const xml = fs.existsSync(file)
      ? fs.readFileSync(file, 'utf8')
      : `<Glyph name="${name}" lsb="0" width="${width}">
<CharString>
    endchar
</CharString>
<Subrs/>
<GlobalSubrs/>
</Glyph>`
    const updated = xml.replace(/width="\d+"/, `width="${width}"`)
    if (updated !== xml || !fs.existsSync(file)) fs.writeFileSync(file, updated)
  }
}
