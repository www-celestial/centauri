// The build of a single-page app, as Vite leaves it in dist/: its routes in the address with the History API (as React
// Router's BrowserRouter does), the server giving index.html for each path that names no file. Its data from the app's
// endpoints as JSON.
const root = document.getElementById('root')
const el = (tag, text, attrs = {}) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; Object.assign(e, attrs); return e }
const json = async path => (await fetch(path, { headers: { accept: 'application/json' } })).json()

const routes = [
  [/^\/$/, async () => [el('h1', 'Office notes'), el('p', 'What the office has to remember: things to buy, people to call.')]],
  [/^\/notes$/, async () => {
    const page = await json('/notes')
    const list = el('ul')
    for (const n of page.Rows) { const li = el('li'); li.append(el('a', n.Text, { href: '/notes/' + n.Id })); list.append(li) }
    if (!page.Rows.length) list.append(el('li', 'No notes yet.'))
    return [el('h1', 'Notes'), list]
  }],
  [/^\/notes\/(\d+)$/, async id => {
    const got = await fetch('/notes/' + id, { headers: { accept: 'application/json' } })
    if (!got.ok) return [el('h1', 'No such note')]
    const n = await got.json()
    return [el('h1', 'Note ' + n.Id), el('p', n.Text)]
  }]
]

async function show () {
  for (const [re, view] of routes) {
    const m = location.pathname.match(re)
    if (m) { root.replaceChildren(...await view(...m.slice(1))); document.title = root.querySelector('h1').textContent; return }
  }
  root.replaceChildren(el('h1', 'Nothing here'))
}
// a link of this app goes in the page: a new entry of the history, no request for a page
document.addEventListener('click', ev => {
  const a = ev.target.closest('a[href]')
  if (!a || a.origin !== location.origin || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.button !== 0) return
  ev.preventDefault()
  history.pushState(null, '', a.pathname)
  show()
})
addEventListener('popstate', show)
show()
