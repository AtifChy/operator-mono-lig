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

// Fixed operators have first refusal. A single forward pass then carries
// the shaft through any remaining run, one monospaced cell at a time.
const runRule = stem => {
  const run = `${stem}.run`
  const prev = `[${run}.left ${run}.start ${run}.middle]`
  const tail = stem === 'equal' ? 'equal equal equal' : 'hyphen hyphen'
  return `lookup ${stem}_run {
  sub ${run}.middle greater' by ${run}.right;
  sub ${prev} ${stem}' [${stem} greater] by ${run}.middle;
  sub ${prev} ${stem}' by ${run}.end;
  sub less' ${stem} ${tail} by ${run}.left;
  sub ${stem}' ${tail} by ${run}.start;
} ${stem}_run;`
}

const gencalt = (ligatures, { hex = false } = {}) => {
  const rules = new Map()
  ligatures
    .filter(l => l.name.endsWith('.liga') || l.name !== l.glyph)
    .map(l => l.glyph)
    .sort((a, b) => b.split('_').length - a.split('_').length || (a < b ? -1 : 1))
    .forEach(glyph => {
      const [label] = glyph.split('.')
      if (!rules.has(label)) rules.set(label, makeRule(label, glyph))
    })
  const available = new Set(ligatures.map(l => l.glyph))
  if (hex) {
    rules.set('hex_prefix', `lookup hex_prefix {
  sub zero x' [zero one two three four five six seven eight nine a b c d e f A B C D E F] by multiply;
} hex_prefix;`)
  }
  for (const stem of ['hyphen', 'equal']) {
    if (['start', 'middle', 'end', 'left', 'right'].every(part => available.has(`${stem}.run.${part}`))) {
      rules.set(`${stem}_run`, runRule(stem))
    }
  }
  if (['start', 'middle', 'end'].every(part => available.has(`numbersign.run.${part}`))) {
    // The existing two-, three- and four-cell drawings take precedence.
    rules.set('numbersign_run', `lookup numbersign_run {
  sub [numbersign.run.start numbersign.run.middle] numbersign' numbersign by numbersign.run.middle;
  sub [numbersign.run.start numbersign.run.middle] numbersign' by numbersign.run.end;
  sub numbersign' numbersign numbersign numbersign numbersign by numbersign.run.start;
} numbersign_run;`)
  }
  return `feature calt {\n\n${[...rules.values()].join('\n\n')}\n\n} calt;\n`
}

exports.gencalt = gencalt
