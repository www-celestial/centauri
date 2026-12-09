# Search

The task: find a client or an invoice of the office by its words as one types, the best first, the words found in
bold, among the things of the user's own office only, and never one that his role may not read; and a search across
every office for the super-admin, in the admin pages. The example is `examples/invoices`. The code is
`src/app/search.ce` (the endpoint),
`src/api/hits.ce` (its contract), `src/app/data` (`Match`, `Snippet`, `Highlight`) and, in the page, Ceres's
`web.SearchBox`.

What it uses: a field of text that says its language, `data.Text(search = "en")`; `data.Match`; `app.Search` and
`app.Searchable`; the contract `api.Search` (`GET /search`), `api.SearchOf` for another; `api.AdminSearch`
(`GET /admin/search`); `web.SearchBox(web.Searching(p))` in the page.

## 1. Fields found by their words

A field of text is searched when it says its language: `data.Text(search = "en")`, or `"fr"`, `"de"`... Its words are
cut, their accents and case folded (*elodie* finds *Élodie*), brought to their stem by the analyzer of that language
(*invoices* finds *invoice*), and kept in the index of each database: Cepheus's own (BM25F, with its plugin
`cepheus_search`), PostgreSQL's `tsvector` with a GIN index, MySQL's `FULLTEXT`, SQLite's FTS5. On PostgreSQL the
accents go through the extension `unaccent`, which Centauri makes in the database when it is missing (the database's
owner may; else run `CREATE EXTENSION unaccent` there once). The invoices find a client by his name, and an invoice by
the name it is billed to:

```cesia norun hide=code
(* For the check of this page: the packages its code uses, and the names it takes from the invoices of
   examples/invoices, unknown here. *)
use deps/www-celestial/centauri/src/admin
use deps/www-celestial/centauri/src/admin/pages
use deps/www-celestial/centauri/src/api
use deps/www-celestial/centauri/src/app
use deps/www-celestial/centauri/src/app/data
use deps/www-celestial/centauri/src/auth
use deps/www-celestial/centauri/src/flags
use deps/www-celestial/centauri/src/hooks
use deps/www-celestial/centauri/src/jobs
use deps/www-celestial/ceres/src/web
use std/check
use std/json
ExportCountry = json.Parse("{}")!
Module = json.Parse("{}")!
Report = json.Parse("{}")!
Roles = json.Parse("{}")!
SearchOf = json.Parse("{}")!
Settings = json.Parse("{}")!
```

```cesia norun
(* src/invoices/kinds.ce *)
Client = app.Kind("client", {Tenant: data.Link(), Name: data.Text(search = "en"), Search: data.Text(), Email: data.Text(),
  Key: data.Text(unique = true), City: data.Text(), Overdue: data.Bool(), Country: data.Text()})
Invoice = app.Kind("invoice", {Tenant: data.Link(), Number: data.Int(), Client: data.Link(), BillTo: data.Text(search = "en"),
  Search: data.Text(), Date: data.Date(), Due: data.Date(), Status: data.Text(), Total: data.Money(2), PaidAt: data.Date(),
  Scan: data.Link(), Acknowledged: data.Date()}, title = "Number")
```

A field that becomes searchable needs no migration: as the app starts, the database indexes what the field holds
already, on Cepheus as on SQL (SQLite's FTS5 table made again and filled, PostgreSQL's index, MySQL's). `app.Alter`
is for a field that becomes unique or links elsewhere, whose values must be checked. `Search`, the name folded, stays
the filter of the list of clients by the start of a name (`data.Prefix`).

`data.Match(x, fields, q, s)` in a `Find` keeps the things whose fields hold the words of `q`, and gives their score
in `s`, higher the better: the same question and the same order on every database ([Databases](databases.md)).

## 2. One endpoint for the app

`app.Search(kinds)` is the module of the search: one endpoint, `GET /search`, over the kinds it names, each a kind or
an `app.Searchable` that says more of it.

```cesia norun
(* src/invoices/module.ce *)
Search = app.Search([app.Searchable(Client, label = "Client", role = "admin", path = id -> "/clients/$id"),
  app.Searchable(Invoice, label = "Invoice", path = id -> "/invoices/$id")])
App = app.Of([auth.Module(), jobs.Module(every = [Report]), hooks.Module(), flags.Module([ExportCountry]),
  admin.Module(folder = "admin"), Module, Search], name = "invoices", roles = Roles, settings = Settings)
```

`label` names the kind in a page (its name as a title by default: `Salary` for `salary`), in the user's language when
the app's catalogue has it (`app.Of`'s `messages`: *Facture* for `Invoice` in French, as the invoices say); `path`
gives the address of a hit's page; `role` the role whose users find the kind:
an admin of the office, who reads the clients (`GET /clients` is his), while an accountant finds the invoices only.
`title` is the field that names a hit: the kind's `title` by default (an invoice's `Number`, shown as its digits), else
its first field of text (a client's `Name`). `fields` chooses the fields searched, each with a weight
(`[Client.Name, 2]`), and `where` adds conditions of `Where` that each hit meets (`(x, r, v) -> [[x, Invoice.Status,
"unpaid"]]`: the unpaid ones only).

```text
GET /search?Q=martin
{"Rows": [{"Kind": "client", "Label": "Client", "Id": 65537, "Score": 1.73, "Path": "/clients/65537",
           "Title": {"Text": "Ada Martin", "Marks": [[4, 10]]}, "Snippet": {"Text": "Ada Martin", "Marks": [[4, 10]], "Field": "Name"}},
          {"Kind": "invoice", "Label": "Invoice", "Id": 65539, "Score": 1.73, "Path": "/invoices/65539",
           "Title": {"Text": "1", "Marks": []}, "Snippet": {"Text": "Ada Martin", "Marks": [[4, 10]], "Field": "BillTo"}}, ...],
 "Total": 4}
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
- **The kind's own rule**: `where` keeps more out (the invoices that are paid, the notes of others).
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

Ceres's `web.SearchBox` is the field, and `web.Searching` wires it to this endpoint in one line, in any page of Ceres
of the app:

```cesia norun hide=code
(* For the check of this page: the page of the example, unknown here. *)
use std/json
p = json.Parse("{}")!
```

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
(`/data/invoice/65539`), its `Label` the one the app's search gives its kind (else the kind's name as a title), in the
super-admin's language. The page *Data* of the admin has its search box over the list of kinds; `/` takes the focus to
it. The invoices' own admin page, *Unpaid*, has one for the invoices alone, by `Kinds`, a hit opened in the data
browser ([The admin pages](admin.md)):

```cesia norun hide=code
(* For the check of this page: the page of the example, unknown here. *)
use std/json
p = json.Parse("{}")!
```

```cesia norun
(* examples/invoices/admin/page.ce *)
web.Header(pages.Say("Unpaid invoices"), actions = [web.SearchBox(web.Searching(p, action = api.AdminSearch.Name, kinds = ["invoice"]),
  label = pages.Say("Search the invoices"), placeholder = pages.Say("Search the invoices"), width = 300, hint = "/")])
```

## 8. Tests

```cesia norun hide=code
(* For the check of this page: the office of the tests of examples/invoices, unknown here. *)
use std/json
accountant = json.Parse("{}")!
office = json.Parse("{}")!
```

```cesia norun
(* examples/invoices/tests/invoices.test.ce: the office of Ada, her clients Ada Martin and Élodie Bo, three invoices *)
s = office()?
s.Ada.Call(api.Search, {Q: "martin"})?.Total --> 4             (* her client and his three invoices *)
s.Ada.Call(api.Search, {Q: "elodie"})?.Rows[1].Title.Text --> "Élodie Bo"
accountant(s)?.Call(api.Search, {Q: "martin"})?.Total --> 3    (* the invoices: an accountant doesn't read the clients *)
s.T.Super()?.Call(api.AdminSearch, {Q: "martin", Kinds: "invoice"})?.Total --> 3
```

The example's tests run on a fork of Cepheus, and on SQLite by Centauri's `tools/suite-on.sh`, in the example's
folder: `sh ../../tools/suite-on.sh sqlite tests/invoices.test.ce`. Centauri's `tests/search.test.ce` runs each of its own on both: a user finds his tenant's things only, a role
of rights never sees nor counts a kind it doesn't read, a kind's `where` holds, the pages come in order by the sealed
cursor, which no other search takes, the limit holds, and the admin finds across tenants.

## 9. Where it comes from

The endpoint follows Elasticsearch's search API (several indices in one query, hits by `_score`, `highlight` with the
field's analyzer, `track_total_hits`, `search_after`) and Django's `contrib.postgres.search` (`SearchVector` over
weighted fields, `SearchRank`, `SearchHeadline`). The search box is the ARIA Authoring Practices' combobox whose list
autocompletes (W3C), and behaves as Algolia's DocSearch and InstantSearch (MIT) and the comboboxes of Radix UI and
Headless UI (MIT). Spring Boot does it with Hibernate Search, over Lucene or Elasticsearch, a server more to run.
