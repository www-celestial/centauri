// The notes of the page of plain files: read from GET /notes as JSON (fetch asks for JSON: Sec-Fetch-Dest is empty),
// and added by POST /notes.
const rows = document.getElementById('rows')
async function show () {
  const got = await fetch('/notes', { headers: { accept: 'application/json' } })
  const page = await got.json()
  rows.replaceChildren(...(page.Rows.length ? page.Rows : [null]).map(n => {
    const li = document.createElement('li')
    li.textContent = n === null ? 'No notes yet.' : n.Text
    return li
  }))
}
document.getElementById('add').addEventListener('submit', async ev => {
  ev.preventDefault()
  const text = ev.target.elements.Text
  const sent = await fetch('/notes', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ Text: text.value }) })
  if (sent.ok) { text.value = ''; show() }
})
show()
