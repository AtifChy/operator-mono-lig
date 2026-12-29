const $ = id => document.getElementById(id)
const panes = [...document.querySelectorAll('.editors > div')]
const zoom = [...document.querySelectorAll('.zoom span')]
const examples = {
  'Visual review': `// Wave arrows
~>   ~~>   <~   <~~
<~>  ~~    ~-   -~    ~@

// Functional operators
<$   <$>   $>
<*   <*>   *>
<+   <+>   +>
<|>  <||   <|||   ||>   |||>

// Comparisons
=!=   =/=   =:=   /==   <>
<=    >=    !=    !==   ===

// Brackets and pipes
[|   |]   {|   |}   </>
<<<  >>>  |||  <<=

// Hash operators
#!   #(   #:   #=   #?
#[   #_   #_(  #{   ]#
##   ###  ####

// Arithmetic
**   ***   +++   %%   ___`,
  'Comments': `/*   */   /*/   /**/
/* comment */
//   ///   **   ***`,
  'Functional': `<$   <$>   $>
<*   <*>   *>
<+   <+>   +>
<|>  <||   <|||   ||>   |||>`,
  'Long dividers': ['-', '=', '#'].map(c => c.repeat(24)).concat(
    ['-', '='].flatMap(c => ['<'+c.repeat(23), c.repeat(23)+'>', '<'+c.repeat(22)+'>'])
  ).join('\n'),
  'Code sample': `const limit = 0xFF;
const id = user?.id ?? 0;
if (id !== 0 && id <= limit) {
  return [...items, ...more];
}

const square = x => x ** 2;
/* TODO: test empty arrays */
const ok = a >= b || b != 42;`
}
const editors = []
let model, samples, revision, fontNames = [], faces, serial = 0
const reviewKey = () => `proof:${$('face').value}:${$('token').value}`
const status = text => { $('live').textContent = text; $('live').classList.toggle('ready', text === 'Live') }
const failure = error => { console.error(error); status('Loading failed · check console') }

function inspect() {
  const text = $('token').value
  $('cells').textContent = `${text.length} cell${text.length === 1 ? '' : 's'}`
  $('review').value = localStorage.getItem(reviewKey()) || 'Unreviewed'
  zoom.forEach(el => {
    el.textContent = text
    el.style.fontSize = Math.max(10, Math.min(100, el.parentElement.clientHeight * .68, (el.parentElement.clientWidth - 20) / (.64 * Math.max(1, text.length)))) + 'px'
  })
}

function update() {
  const size = Number($('size').value)
  $('px').value = `${size} px`
  $('state').textContent = $('calt').checked ? 'On' : 'Off'
  document.body.classList.toggle('grid', $('grid').checked)
  editors.forEach((editor, i) => {
    const enabled = i === 2 || (i === 1 && $('calt').checked)
    const settings = `"calt" ${+enabled}, "liga" ${+enabled}`
    zoom[i].style.fontFamily = fontNames[i]
    zoom[i].style.fontFeatureSettings = settings
    editor.updateOptions({fontFamily: fontNames[i], fontLigatures: settings,
      fontSize: size, lineHeight: Math.round(size * Number($('leading').value))})
  })
  inspect()
}

async function load() {
  const name = $('face').value
  const id = ++serial
  const version = faces[name]
  status('Loading…')
  const files = [`/original/${name}.otf`, `/patched/${name}.otf`, '/fira.woff2']
  const fonts = await Promise.all(files.map((url, i) =>
    new FontFace(`Proof${id}Pane${i}`, `url("${url}?v=${version}")`).load()))
  if (id !== serial) return
  for (const face of document.fonts) if (fontNames.includes(face.family)) document.fonts.delete(face)
  fonts.forEach(font => document.fonts.add(font))
  fontNames = fonts.map(font => font.family)
  revision = version
  update()
  monaco.editor.remeasureFonts()
  status('Live')
}

async function refresh() {
  const data = await (await fetch('/manifest')).json()
  const selected = $('face').value
  if (!faces || Object.keys(faces).join() !== Object.keys(data.faces).join()) {
    $('face').replaceChildren()
    for (const name of Object.keys(data.faces)) {
      const label = name.replace('OperatorMonoSSmLig-', 'SSm · ').replace('OperatorMonoLig-', 'Standard · ').replace('Italic',' Italic')
      $('face').add(new Option(label, name))
    }
    if (data.faces[selected]) $('face').value = selected
    else if (data.faces['OperatorMonoLig-Medium']) $('face').value = 'OperatorMonoLig-Medium'
  }
  faces = data.faces
  samples = data.samples
  if (!$('face').value) return status('Build the fonts first')
  if (faces[$('face').value] !== revision) await load()
  else status('Live')
}

function theme() {
  const light = document.documentElement.classList.contains('light')
  $('theme').textContent = light ? '☾' : '☼'
  monaco.editor.defineTheme('proof', {base:light ? 'vs':'vs-dark', inherit:true, rules:[],
    colors:{'editor.background':light?'#ffffff':'#20212a','editor.foreground':light?'#21232d':'#eee5c8',
      'editorLineNumber.foreground':light?'#818699':'#767992'}})
  monaco.editor.setTheme('proof')
}

async function start() {
  theme()
  model = monaco.editor.createModel(examples['Visual review'], 'plaintext')
  panes.forEach((pane, i) => {
    pane.dataset.name = ['Original', 'Patched', 'Fira Code'][i]
    const editor = monaco.editor.create(pane.appendChild(document.createElement('div')), {model, theme:'proof', ariaLabel:pane.dataset.name,
      automaticLayout:true, minimap:{enabled:false}, folding:false, renderLineHighlight:'none',
      bracketPairColorization:{enabled:false}, matchBrackets:'never',
      scrollBeyondLastLine:false, lineNumbersMinChars:3, padding:{top:12,bottom:12},
      overviewRulerLanes:0, scrollbar:{verticalScrollbarSize:8,horizontalScrollbarSize:8},
      wordWrap:'off', stickyScroll:{enabled:false}, renderWhitespace:'none', links:false})
    editors.push(editor)
    editor.onDidScrollChange(e => {
      if (e.scrollTopChanged) editors.forEach(other => {
        if (other !== editor && other.getScrollTop() !== e.scrollTop) other.setScrollTop(e.scrollTop)
      })
    })
    editor.onDidChangeCursorSelection(({selection}) => {
      const text = model.getValueInRange(selection)
      if (text && !text.includes('\n')) { $('token').value = text; inspect() }
    })
  })
  // Apply after creating the panes, which initialize their shared model.
  model.updateOptions({tabSize:2, indentSize:2, bracketColorizationOptions: {enabled:false, independentColorPoolPerBracketType:false}})
  await refresh()
  const categories = {
    'Waves': /~/, 'Arrows': /[<>].*[-=]|[-=].*[<>]/, 'Pipes & brackets': /[|[\]{}]/,
    'Hashes': /#/, 'Comparison & math': /[=+*%]/, 'Colons': /:/, 'All operators': /./
  }
  for (const [label, re] of Object.entries(categories)) {
    const tokens = samples.filter(s => re.test(s))
    examples[label] = tokens.map((s,i) => (i ? (i%4 ? '   ' : '\n') : '') + s).join('')
  }
  for (const name of Object.keys(examples)) $('category').add(new Option(name,name))
  $('category').onchange = $('reset').onclick = () => {
    model.setValue(examples[$('category').value])
    editors.forEach(editor => editor.setScrollPosition({scrollTop:0,scrollLeft:0}))
  }
  $('theme').onclick = () => { document.documentElement.classList.toggle('light'); theme() }
  $('fold').onclick = () => {
    const folded = document.body.classList.toggle('folded')
    $('fold').textContent = folded ? 'Show zoom' : 'Hide zoom'
    $('fold').setAttribute('aria-expanded', String(!folded))
    inspect()
  }
  $('review').onchange = () => localStorage.setItem(reviewKey(), $('review').value)
  $('face').onchange = () => load().catch(failure)
  $('token').oninput = inspect
  for (const key of ['size','grid','calt','leading']) $(key).oninput = update
  for (const [key, step] of [['prev',-1],['next',1]]) $(key).onclick = () => {
    const items = [...new Set(model.getValue().split(/\s+/).filter(t => samples.includes(t)))]
    const list = items.length ? items : samples
    const i = list.indexOf($('token').value)
    $('token').value = list[(i + step + list.length) % list.length]
    inspect()
  }
  window.addEventListener('resize', inspect)
  setInterval(() => refresh().catch(failure), 2500)
}
require.config({paths: {vs:'/vs'}})
require(['vs/editor/editor.main'], () => start().catch(failure), failure)
