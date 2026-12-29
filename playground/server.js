const http = require('node:http')
const fs = require('node:fs')
const path = require('node:path')

const root = path.resolve(__dirname, '..')
const port = Number(process.env.PORT || 4173)
const vs = path.join(root, 'node_modules/monaco-editor/min/vs')
const assets = new Map()
for (const file of ['index.html', 'app.js', 'style.css']) {
  assets.set('/' + file, path.join(__dirname, file))
}
assets.set('/fira.woff2', path.join(root, 'node_modules/firacode/distr/woff2/FiraCode-Regular.woff2'))
const types = { '.js': 'text/javascript', '.html': 'text/html', '.css': 'text/css',
  '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.otf': 'font/otf' }

function manifest() {
  const folder = path.join(root, 'fonts')
  const sources = [folder]
  if (fs.existsSync(folder)) {
    for (const d of fs.readdirSync(folder, { withFileTypes: true })) {
      if (d.isDirectory()) sources.push(path.join(folder, d.name))
    }
  }
  sources.push(path.join(root, 'original'))
  const faces = {}
  for (const name of fs.readdirSync(path.join(root, 'ligature'))) {
    if (!/^OperatorMono(SSm)?Lig-\w+$/.test(name)) continue
    const original = name.replace('Lig-', '-') + '.otf'
    const source = sources.map(s => path.join(s, original)).find(p => fs.existsSync(p))
    const built = path.join(root, 'build', name + '.otf')
    if (!source || !fs.existsSync(built)) continue
    assets.set(`/original/${name}.otf`, source)
    assets.set(`/patched/${name}.otf`, built)
    faces[name] = `${fs.statSync(source).mtimeMs}-${fs.statSync(built).mtimeMs}`
  }
  return faces
}

const samples = new Set(fs.readFileSync(path.join(root, 'definitions/fira-code-6.2.txt'), 'utf8').trim().split(/\s+/))
for (const s of fs.readFileSync(path.join(root, 'definitions/operators.txt'), 'utf8').trim().split(/\s+/)) samples.add(s)
for (const s of ['+=', '-=', '*=', '"""', "'''", '---', '-------->', '<========>', '########']) samples.add(s)

http.createServer((req, res) => {
  const fail = code => { res.writeHead(code); res.end() }
  if (!['GET', 'HEAD'].includes(req.method) ||
      ![`localhost:${port}`, `127.0.0.1:${port}`].includes(req.headers.host)) return fail(403)
  const url = req.url.split('?')[0]
  res.setHeader('Cross-Origin-Resource-Policy', 'same-origin')
  res.setHeader('Cache-Control', 'no-store')
  if (url === '/manifest') {
    res.setHeader('Content-Type', 'application/json')
    return res.end(JSON.stringify({ faces: manifest(), samples: [...samples] }))
  }
  let file = assets.get(url === '/' ? '/index.html' : url)
  if (url.startsWith('/vs/') && !url.includes('..') && /^\/vs\/[\w./-]+$/.test(url)) {
    file = path.join(vs, url.slice(4))
    res.setHeader('Cache-Control', 'private, max-age=3600')
  }
  if (!file || !types[path.extname(file)]) return fail(404)
  fs.readFile(file, (err, data) => {
    if (err) return fail(404)
    res.setHeader('Content-Type', types[path.extname(file)])
    res.end(data)
  })
}).listen(port, '127.0.0.1', () => console.log(`Ligature Lab: http://127.0.0.1:${port}`))
