# Search

The task: a search box at the top of the invoices that finds an invoice, a client or a note by its words as one types,
the best first, the words found in bold, among the things of the user's own office only, and never one that his role
may not read; and a search across the whole app for the super-admin. The code is `src/app/search.ce` (the endpoint),
`src/api/hits.ce` (its contract), `src/app/data` (`Match`, `Snippet`, `Highlight`) and, in the page, Ceres's
`web.SearchBox`.

What it uses: a field of text that says its language, `data.Text(search = "en")`; `data.Match`; `app.Search` and
`app.Searchable`; the contract `api.Search` (`GET /search`), `api.SearchOf` for another; `api.AdminSearch`
(`GET /admin/search`); `web.SearchBox(web.Searching(p))` in the page.

## 1. Fields found by their words

A field of text is searched when it says its language: `data.Text(search = "en")`, or `"fr"`, `"de"`... Its words are
cut and brought to their stem by the analyzer of that language (*invoices* finds *invoice*), and kept in the index of
each database: Cepheus's own (BM25F, with its plugin `cepheus_search`), PostgreSQL's `tsvector` with a GIN index,
MySQL's `FULLTEXT`, SQLite's FTS5.

```cesia norun
Invoice = app.Kind("invoice", {Tenant: data.Link(), Number: data.Text(search = "en"), Client: data.Text(search = "en"),
  Note: data.Text(search = "en"), Total: data.Money(2)}, title = "Number")
Client = app.Kind("client", {Tenant: data.Link(), Name: data.Text(search = "en"), City: data.Text()})
Note = app.Kind("note", {Tenant: data.Link(), Author: data.Link(), Text: data.Text(search = "en")})
```

`data.Match(x, fields, q, s)` in a `Find` keeps the things whose fields hold the words of `q`, and gives their score
in `s`, higher the better: the same question and the same order on every database ([Databases](databases.md)).

## 2. One endpoint for the app

`app.Search(kinds)` is the module of the search: one endpoint, `GET /search`, over the kinds it names, each a kind or
an `app.Searchable` that says more of it.

```cesia norun
Search = app.Search([app.Searchable(Invoice, label = "Invoice", path = id -> "/invoices/$id"),
  app.Searchable(Client, label = "Client", path = id -> "/clients/$id"),
  app.Searchable(Note, where = (x, r, v) -> [[x, Note.Author, r.User.Id]])])
App = app.Of([auth.Module(), Invoices, Search], name = "invoices")
```

`label` names the kind in a page, `path` gives the address of a hit's page, `title` the field that names a hit (the
kind's `title` by default), `fields` the fields searched, each with a weight (`[Invoice.Number, 2]`), `role` the role
whose users find the kind, `where` more conditions of `Where` that each hit meets (a note of its author only).

```text
GET /search?Q=brun&Kinds=invoice,client
{"Rows": [{"Kind": "invoice", "Label": "Invoice", "Id": 1017, "Score": 3.21, "Path": "/invoices/1017",
           "Title": {"Text": "1017", "Marks": []},
           "Snippet": {"Text": "Atelier Brun, due on 13 December", "Marks": [[8, 12]], "Field": "Client"}}, ...],
 "Total": 11, "After": "..."}
```

The contract is `api.Search`, typed as any other:

```cesia norun
Marked = check.Record({Text: check.Text(0, 2000), Marks: check.List(check.List(check.Int(0, 100000), 2, 2), 0, 200), Field: check.Text(0, 100, optional = true)})
SearchHit = check.Record({Kind: check.Text(1, 100), Label: check.Text(0, 100), Id: check.Id(), Title: Marked, Snippet: Marked,
  Score: check.Float(-1e15, 1e15), Path: check.Text(0, 2000, optional = true)})
SearchQuery = check.Record({Q: check.Text(0, 200), Kinds: check.Text(0, 1000, optional = true), After: check.Text(0, 4096, optional = true)})
Search = SearchOf()   (* GET /search, any user signed in, 20 hits a page, 120 calls a minute *)
```

`api.SearchOf(path, role, size, limit)` makes another: `app.Search(kinds, endpoint = api.SearchOf(path = "/find",
size = 10))`. `Kinds` keeps the search to some kinds, by their names; `Total`, on the first page, is how many hits
there are; `After` asks the next page.

## 3. The walls hold

A search reads more than any other endpoint, so every wall of the app holds in it, and its tests run on each
backend:

- **The tenant**: a kind of tenants (its field `Tenant`) is searched among the user's tenant's things only.
- **The role**: a `Searchable` of a `role` is searched for its users only; a role of rights (`app.Of`'s `rights`,
  [Security](security.md)) never searches a kind it doesn't read: its hits are neither shown nor counted in `Total`.
- **The kind's own rule**: `where` keeps more out (the notes of others).
- **The cursor**: `After` is sealed by the server for this endpoint, this tenant and this query; one of another search,
  of another tenant or made up is a `400`.
- **The limit**: 120 calls a minute by one caller, then `429`; a search box asks once typing rests, not at each letter.

## 4. Ranked, and marked

Each kind is searched with `data.Match`, by score, and the hits of all the kinds are merged by their score, as
Elasticsearch searches several indices in one query; a tie is broken by the kind's name, then the id, so that a page
after another, by `After` (Elasticsearch's `search_after`: the place of the last hit, not an offset), misses no hit and
shows none twice, even as things are added.

Each hit has its title and the snippet of its best field, the field where its words are found most, each
`{Text, Marks}`: `Marks` are the byte ranges `[start, stop]` (from 0, `stop` excluded) of the words found, which a page
draws in bold. On Cepheus they come from its analyzer (`data.Highlight`, `cepheus.Snippet`): *invoices* marks
*invoice*; on SQL from `data.Snippet`, which marks the words as typed. A snippet is cut between words and never inside
a character.

```cesia
use deps/www-celestial/centauri/src/app/data
data.Snippet("The invoice of March is late; pay it.", "late", "en").Marks --> [[24, 28]]
```

## 5. The search box of the page

Ceres's `web.SearchBox` is the field, and `web.Searching` wires it to this endpoint in one line:

```cesia norun
web.Header("Invoices", actions = [web.SearchBox(web.Searching(p), hint = "/")])
```

The text goes to `GET /search` once typing rests a quarter of a second, the hits come in a list under the field, the
words in bold, and Enter or a click goes to a hit's `Path`, a route of the page. The keys and what a screen reader hears
are those of the ARIA Authoring Practices' combobox: Ceres's book has its page, *SearchBox*.

## 6. Cepheus and its plugin

On Cepheus, `Match` is Cepheus's own full-text search, in its plugin `cepheus_search`: `cesia pkg install` brings it
with Cepheus's package, beside its engine (`deps/www-celestial/cepheus/native/cepheus_search-TAG.cmxs`, locked), and a
server of Cepheus carries it in its `cepheus` command. Without the plugin, a search is an `Err` of `Code`
`"unavailable"` that says how to turn it on, never a silent empty answer; `Prefix` still finds by the start of a field.

## 7. The admin's search

`GET /admin/search` (`api.AdminSearch`) is the super-admin's: every kind of the app that has a searchable field, across
the tenants (`Tenant` keeps one), 50 hits a page, a hit's `Path` the page of the thing in the admin pages
(`/data/invoice/1017`). The page *Data* of the admin has its search box over the list of kinds; `/` takes the focus to
it.

## 8. Tests

```cesia norun
t = apptest.Start(App, settings = {DatabaseUrl: "sqlite"})?
ana = t.SignUp({Email: "ana@example.com", Password: "correct horse 12", Name: "Ana", Tenant: "Ana & Co"})?
_ = ana.Call(AddInvoice, {Number: "1017", Client: "Atelier Brun"})?
got = ana.Call(api.Search, {Q: "brun"})?
got.Total --> 1
```

`tests/search.test.ce` runs each test on a fork of Cepheus and on SQLite: a user finds his tenant's things only, a role
of rights never sees nor counts a kind it doesn't read, a kind's `where` holds, the pages come in order by the sealed
cursor, which no other search takes, the limit holds, and the admin finds across tenants.

## 9. Where it comes from

The endpoint follows Elasticsearch's search API (several indices in one query, hits by `_score`, `highlight` with the
field's analyzer, `track_total_hits`, `search_after`) and Django's `contrib.postgres.search` (`SearchVector` over
weighted fields, `SearchRank`, `SearchHeadline`). The search box is the ARIA Authoring Practices' combobox whose list
autocompletes (W3C), and behaves as Algolia's DocSearch and InstantSearch (MIT) and the comboboxes of Radix UI and
Headless UI (MIT). Spring Boot does it with Hibernate Search, over Lucene or Elasticsearch, a server more to run.
