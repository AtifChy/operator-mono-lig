const test = require('node:test')
const assert = require('node:assert/strict')
const { gencalt } = require('../calt')

test('prefers longer operators and emits one lookup per sequence', () => {
  const glyphs = ['a_b.liga', 'a_b_c.liga', 'a_b.liga', 'a.spacer']
  const output = gencalt(glyphs.map(name => ({ name, glyph: name })))
  assert.deepEqual(output.match(/lookup \w+/g), ['lookup a_b_c', 'lookup a_b'])
  assert.match(output, /sub a\.spacer b' by a_b\.liga;/)
})

test('preserves the existing one-component rule output', () => {
  assert.equal(
    gencalt([{ name: 'arrow.liga', glyph: 'arrow' }]),
    'feature calt {\n\nlookup arrow {\n  sub arrow by arrow;\n} arrow;\n\n} calt;\n'
  )
})

test('generates rules for sequences longer than four components', () => {
  const output = gencalt([{ name: 'a_b_c_d_e_f.liga', glyph: 'a_b_c_d_e_f' }])

  assert.match(output, /lookup a_b_c_d_e_f \{/)
  assert.match(output, /ignore sub a a' b c d e f;/)
  assert.match(output, /ignore sub a' b c d e f f;/)
  assert.match(output, /sub a\.spacer b\.spacer c\.spacer d\.spacer e\.spacer f'\s+by a_b_c_d_e_f;/)
  assert.match(output, /sub a'\s+b\s+c\s+d\s+e\s+f\s+by a\.spacer;/)
  assert.match(output, /\} a_b_c_d_e_f;/)
})

test('handles component indices with multiple digits', () => {
  const output = gencalt([{ name: 'a_b_c_d_e_f_g_h_i_j.liga', glyph: 'a_b_c_d_e_f_g_h_i_j' }])

  assert.match(output, /sub a\.spacer\s+b\.spacer\s+c\.spacer\s+d\.spacer\s+e\.spacer\s+f\.spacer\s+g\.spacer\s+h\.spacer\s+i\.spacer\s+j'\s+by a_b_c_d_e_f_g_h_i_j;/)
  assert.match(output, /sub a'\s+b\s+c\s+d\s+e\s+f\s+g\s+h\s+i\s+j\s+by a\.spacer;/)
})

