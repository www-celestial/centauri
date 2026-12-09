# Fronts: pages of templates, plain files, a single-page app or Ceres

The task: the notes of an office, a small app whose pages a person reads in a browser and a search engine reads too,
served by the front the team knows: pages rendered by the server with htmx, plain HTML, CSS and JavaScript, the build of
React, Vue or Svelte, or a page of Ceres. The endpoints stay the same in each: a browser that goes to `/notes` gets a
page, a program that asks `/notes` gets its JSON. The whole app is in
[`examples/fronts`](https://github.com/www-celestial/centauri/tree/main/examples/fronts), one front a folder, with its
tests.

It is built on proven work, named where it applies: Django's template views and `django.contrib.sitemaps` (BSD), Go's
`html/template` for the escaping by place (BSD, through Cesia's `http.Template`), Mustache's spec for the language of
the templates, htmx's `HX-Request`, `HX-Target` and `HX-Boosted` headers (htmx docs), the fallback of Vite's dev server
and Netlify's `/* /index.html 200` rule for single-page apps, Netlify's pretty URLs for plain files, React Router's
`BrowserRouter` for the routes of Ceres at real paths (MIT), the Open Graph protocol (ogp.me) and sitemaps.org.

## 1. One app, four fronts

`pages` of `app.Of` names the front, one value:

| `pages =` | its folder | a browser at `/notes` | a program at `/notes` |
|---|---|---|---|
| `app.Templates("templates", files = "public")` | `notes.html`, `_nav.html`, `error.html`... and `public/` (CSS, images) | `notes.html` rendered with the value of `GET /notes` | JSON |
| `app.Static("static")` | plain files, `about.html` at `/about` | `notes.html`, whose script calls the endpoint | JSON |
| `app.Spa("spa")`, or `"spa"` as before | the build: `index.html`, `assets/` | `index.html`, whose routes show the page | JSON |
| `app.Ceres("web")` | `page.ce`, built to `page.wasm` | the page of Ceres, at the route `/notes` | JSON |

```cesia norun
(* src/office/office.ce *)
use deps/www-celestial/centauri/src/api
use deps/www-celestial/centauri/src/app
use deps/www-celestial/centauri/src/app/data
use std/check
use std/dict
use std/text
use std/value

Note = app.Kind("note", {Text: data.Text(), Made: data.Date()}, title = "Text")
NoteOut = check.Record({Id: check.Id(), Text: check.Text()})

Home = api.Get("/", out = check.Record({Title: check.Text()}), role = api.Public, about = "What the office has to remember: things to buy, people to call.")
List = api.Get("/notes", query = check.Record({Starts: check.Text(0, 40, optional = true)}), out = api.Page(NoteOut, 20), role = api.Public,
  about = "The notes of the office, the newest first, those that start with a text.")
One = api.Get("/notes/:id", out = NoteOut, role = api.Public, about = "One note of the office.")
Add = api.Post("/notes", body = check.Record({Text: check.Text(1, 200)}), out = NoteOut, role = api.Public, about = "Adds a note.")

defn listed(r, q)
  some = value.IsText(q.Starts) and q.Starts != ""
  data.Find(2, (n, t) -> {Where: if some [[n, Note.Text, t], data.Prefix(t, q.Starts)] else [[n, Note.Text, t]] end, Give: {Id: n, Text: t},
    Sort: [data.Desc(n)], Limit: r.Limit, After: r.After}, r.Db)
end

defn one(r)
  id = text.Number(r.Params.id)
  got = if value.IsInt(id) data.Get(Note, id, r.Db)? else missing end
  if value.IsMissing(got) or value.IsMissing(dict.Get("Text", got)) app.Missing() else {Id: id, Text: got.Text} end
end

defn add(r, x)
  id = data.Insert(Note, {Text: x.Text, Made: r.Now}, r.Db, why = r.Why)?
  {Id: id, Text: x.Text}
end

Notes = app.Module("notes", kinds = [Note], serve = [app.Serve(Home, r -> {Title: "Office notes"}), app.Serve(List, listed),
  app.Serve(One, one, Page = "note.html"), app.Serve(Add, add)])

App = app.Of([Notes], name = "office", pages = app.Templates("templates", files = "public"),
  defaults = {SiteName: "Office notes", SiteDescription: "The notes of a small office, served by each front of Centauri."})
```

The endpoint is the route, whatever the front: Centauri tells a browser that goes to a page (`Sec-Fetch-Dest:
document`, as every current browser sends; an `Accept` of `text/html` for an older one) from a script's `fetch` and a
program, and answers each. The files of a front are read once at the start and answered from memory with their ETag
(a `304` for a browser that holds them) and their brotli form (`x.br` beside `x`); in the profile dev they are read
again at each request, so that a page changed shows at once. A file whose path is an endpoint's stops the start.

## 2. Pages of templates, and htmx

`templates/notes.html` is the page of `GET /notes`, `index.html` that of `GET /`; a route names another
(`app.Serve(One, one, Page = "note.html")`, or `Page = ` in `@Get`). A page gets the value of its endpoint, its output
shape keeping only its fields, and `Query`, the fields of the request's query:

```html
<form method="get" action="/notes" role="search">
  <label for="starts">Notes that start with</label>
  <input id="starts" type="search" name="Starts" value="{{Query.Starts}}" hx-get="/notes" hx-target="#rows" hx-trigger="input changed delay:300ms">
  <button>Search</button>
</form>
<ul id="rows">
  {{#Rows}}<li><a href="/notes/{{Id}}">{{Text}}</a></li>{{/Rows}}
  {{^Rows}}<li>No notes yet.</li>{{/Rows}}
</ul>
```

The language is Mustache's core: `{{Name}}` escaped for the place where it lands, by Cesia's `http.Template` (text,
attribute, URL, script, style, as Go's `html/template`: a `javascript:` address never reaches an `href`), `{{{Name}}}`
as it is, sections, inverted sections, comments and partials (`{{> _nav}}` is `_nav.html`); no code in a page. Each page
is cut once at the start: a page that is no endpoint's, an endpoint's page that isn't there, or a tag left open stops
the start, every problem named at once.

```cesia norun
use deps/www-celestial/centauri/src/app
t = app.Mustache("<ul>{{#Rows}}<li><a href=\"{{Url}}\">{{Text}}</a></li>{{/Rows}}</ul>").Value
app.Render(t, {Rows: [{Url: "/notes/1", Text: "milk & eggs"}, {Url: "javascript:alert(1)", Text: "<b>"}]}) --> "<ul><li><a href=\"/notes/1\">milk &amp; eggs</a></li><li><a href=\"about:invalid#zCesiaz\">&lt;b&gt;</a></li></ul>"
```

A request of htmx (`HX-Request: true`) whose `HX-Target` names an element of the page written with its id in full
(`id="rows"`) gets that element's content alone, rendered for the query it sent; a boosted link (`HX-Boosted`) or a
restore of the history gets the whole page. The example ships htmx 2.0.11 (Zero-Clause BSD) in
`public/htmx.min.js`, which `app.Templates`' files serve at `/htmx.min.js`, and its `_head.html` loads it with
`<script src="/htmx.min.js" defer>` beside `<meta name="htmx-config" content='{"includeIndicatorStyles": false}'>`
(the app's Content-Security-Policy allows no inline style, which htmx's indicators would add). An app copies both, or
the htmx it prefers; without it, the same page works with plain links and forms.

```text
$ curl -H 'hx-request: true' -H 'hx-target: rows' 'http://localhost:8080/notes?Starts=milk'
  <li><a href="/notes/65537">milk &amp; eggs</a></li>
```

`error.html`, when there is one, is the page of the errors of a browser's requests (`{{Status}}`, `{{Title}}`,
`{{Detail}}`, `{{#Errors}}{{Field}}: {{Message}}{{/Errors}}`); a program still gets Problem Details.

## 3. Forms

An endpoint takes a plain HTML form, `application/x-www-form-urlencoded` (WHATWG URL) or `multipart/form-data` (RFC
7578), beside JSON, read through the same shape with the same `422`: the fields of a form are texts, read as a query's
are. A box that isn't checked sends nothing, which a field true or false reads as `false` (as Django's `BooleanField`);
a name sent twice is a list; `Lines.2.Qty` is the field `Qty` of the second item of `Lines`.

```cesia norun
use deps/www-celestial/centauri/src/app
use std/check
Shape = check.Record({Text: check.Text(), Pinned: check.Bool(), Tags: check.List(check.Text())})
app.Formed(Shape, app.FormFields("Text=milk+%26+eggs&Tags=home&Tags=shop")) --> {Text: "milk & eggs", Pinned: "false", Tags: ["home", "shop"]}
```

After a browser's form, an endpoint without a page of its own answers by Post/Redirect/Get: a `303` to the page the
form was sent from (its `Referer`, a path of this app only), and for a `422` the page of the error, or the endpoint's
own page with `Errors` and `Form`, the fields sent, to show them again. htmx gets the endpoint's answer. A form of
another site is refused at the door, as every request that changes something (`Origin`, `Sec-Fetch-Site`): no token to
put in each form. An upload endpoint (`api.Upload`) takes `<input type="file">` in a form of `multipart/form-data`: it
gets the file alone, its type checked by its first bytes as ever. A page that needs a session sends a browser to
`APP_SIGN_IN_PAGE` with `?next=` the address it asked for (`HX-Redirect` for htmx); a program gets its `401`.

## 4. Plain files, a single-page app, Ceres

**Plain files** (`app.Static("static")`, `public` by default: `site/` is where `cesia doc --site` writes): a path
serves its file, `/about` serves `about.html` and `/docs/` `docs/index.html`, as Netlify's pretty URLs; a path that
names none gets `404.html` when there is one. The pages call the endpoints by `fetch`, which asks for JSON.

**A single-page app** (`app.Spa("dist")`, or `pages = "dist"` as before): its files as they are, and its `index.html`
for any path that names no file and has no extension, the rule of Vite's dev server and of Netlify's `/* /index.html
200`; its client routes (React Router, Vue Router, the History API) show the page. A file that isn't there stays a
`404`, and a script's `fetch` of no route gets no page.

**Ceres** (`app.Ceres("web")`): the page of `web/page.ce`, compiled by `cesia build --target wasm web/page.ce`, at `/`
and at any path that names no file. Centauri makes the page that loads it when the folder has no `index.html`, its
canvas with `data-base=""`: the routes of the page are the paths of the address with the History API, `/about`, no
`#` (an `index.html` of your own says `data-base` on its canvas). The admin pages are at real paths the same way:
`/admin/users`.

```text
$ curl -H 'sec-fetch-dest: document' http://localhost:8080/about
...
<div id="page"><canvas data-path="/" data-base=""></canvas></div>
<script type="module" src="/page.js"></script>
```

## 5. What a search engine reads

- `robots.txt` (RFC 9309): the whole site in the profile prod; nothing in dev and test, which no search engine should
  keep; `APP_ROBOTS=allow|deny|off` decides otherwise, `APP_ROBOTS_HIDE` lists paths to leave (the admin's always),
  and it names the sitemap.
- `sitemap.xml` (sitemaps.org): the public `GET` endpoints of one address that have a page, every page of plain files,
  `/` for a single-page app and Ceres, and the paths the app gives (`app.Of(..., sitemap = env -> ["/notes/7", {Path:
  "/notes/8", Changed: t}])`, as Django's `Sitemap.items` and `lastmod`); past 50,000 addresses, an index of
  `sitemap-1.xml`, `sitemap-2.xml`... It needs `APP_ORIGIN`: a sitemap gives whole addresses.
- In each page, the tags it lacks: `<meta name="description">` (the endpoint's `about`, else `APP_SITE_DESCRIPTION`),
  the canonical link, Open Graph (`og:title` from the page's `<title>`, `og:description`, `og:url`, `og:type`,
  `og:site_name`, `og:image` from `APP_SITE_IMAGE`), the Twitter card, and `noindex` for a page that isn't public or
  outside prod. A page that writes its own tag keeps it.

```text
$ curl -H 'sec-fetch-dest: document' http://localhost:8080/notes
<title>Notes</title>
<meta name="description" content="The notes of the office, the newest first, those that start with a text.">
<meta property="og:url" content="http://localhost:8080/notes">
<link rel="canonical" href="http://localhost:8080/notes">
```

Lighthouse gives the page `/notes` of the example 100 in SEO and 100 in accessibility.

## 6. Its tests

```cesia norun hide=code
(* For the check of this page: the package src/office of examples/fronts, unknown here. *)
use std/json
office = json.Parse("{}")!
```

```cesia norun
(* tests/fronts.test.ce, beside use src/office *)
use deps/www-celestial/centauri/src/apptest
use std/json
use std/text

browser = [{Name: "sec-fetch-dest", Value: "document"}, {Name: "accept", Value: "text/html"}]

defn isAPageForABrowserJsonForAProgram()
  t = apptest.Start(office.App("templates"))?
  _ = t.Raw("POST", "/notes", body = json.Text({Text: "<call Ana>"}), headers = [{Name: "content-type", Value: "application/json"}])
  page = t.Raw("GET", "/notes", headers = browser)
  part = t.Raw("GET", "/notes", headers = [{Name: "hx-request", Value: "true"}, {Name: "hx-target", Value: "rows"}])
  text.Contains("&lt;call Ana&gt;", page.Body) and json.Parse(t.Raw("GET", "/notes").Body).Value.Rows[1].Text == "<call Ana>" and
    not text.Contains("<html", part.Body)
end
```

## 7. Beside Django

Django renders a template with the context of a view, and a JSON API is another view (Django REST Framework): two
routes, two codes. Here the endpoint is one: its contract, its rights, its limits and its tests hold for the page and
for the JSON. `django.contrib.sitemaps` needs a class per section; here the public routes are the sitemap, and the app
adds what its data knows.
