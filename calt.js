const makeRule = (label, glyph) => {
  const sequence = label.split('_')
  if (sequence.length === 1) {
    return `lookup ${label} {\n  sub ${label} by ${glyph};\n} ${label};`
  }

  const [first, ...rest] = sequence
  const last = sequence.length - 1
  const lines = [
    `lookup ${label} {`,
    `  ignore sub ${first} ${first}' ${rest.join(' ')};`,
    `  ignore sub ${first}' ${rest.join(' ')} ${sequence[last]};`,
  ]

  // Keep one cell per character. Each step sees the spacers from earlier cells.
  for (let position = last; position >= 0; position--) {
    const input = sequence.map((item, i) => {
      if (i < position) return `${item}.spacer`
      if (i === position) return `${item}'`
      return item
    })
    const output = position === last ? glyph : `${sequence[position]}.spacer`
    lines.push(`  sub ${input.join(' ')} by ${output};`)
  }
  lines.push(`} ${label};`)
  return lines.join('\n')
}

const gencalt = ligatures => {
  const rules = new Map()
  ligatures
    .filter(l => l.name.endsWith('.liga') || l.name !== l.glyph)
    .map(l => l.glyph)
    .sort((a, b) => b.split('_').length - a.split('_').length || (a < b ? -1 : 1))
    .forEach(glyph => {
      const [label] = glyph.split('.')
      if (!rules.has(label)) rules.set(label, makeRule(label, glyph))
    })
  return `feature calt {\n\n${[...rules.values()].join('\n\n')}\n\n} calt;\n`
}

exports.gencalt = gencalt
