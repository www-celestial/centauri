# Fronts : pages de templates, fichiers simples, une app d'une seule page ou Ceres

La tâche : les notes d'un bureau, une petite app dont une personne lit les pages dans un navigateur et qu'un moteur de
recherche lit aussi, servie par le front (la partie de l'app qui tourne dans le navigateur) que l'équipe connaît : des
pages rendues par le serveur avec htmx, du HTML, du CSS et du JavaScript simples, le build de React, Vue ou Svelte, ou
une page de Ceres. Les endpoints restent les mêmes dans chacun : un navigateur qui va sur `/notes` reçoit une page, un
programme qui demande `/notes` reçoit son JSON. Toute l'app est dans
[`examples/fronts`](https://github.com/www-celestial/centauri/tree/main/examples/fronts), un front par dossier, avec
ses tests.

Elle repose sur des travaux éprouvés, nommés là où ils servent : les vues à templates de Django et
`django.contrib.sitemaps` (BSD), `html/template` de Go pour l'échappement selon la place (BSD, par `http.Template` de
Cesia), la spécification de Mustache pour la langue des templates, les en-têtes `HX-Request`, `HX-Target` et
`HX-Boosted` de htmx (sa documentation), le repli du serveur de développement de Vite et la règle `/* /index.html 200`
de Netlify pour les apps d'une seule page, les adresses propres de Netlify pour les fichiers simples, le
`BrowserRouter` de React Router pour les routes de Ceres à de vrais chemins (MIT), le protocole Open Graph (ogp.me) et
sitemaps.org.

## 1. Une app, quatre fronts

`pages` de `app.Of` nomme le front, une seule valeur :

| `pages =` | son dossier | un navigateur sur `/notes` | un programme sur `/notes` |
|---|---|---|---|
| `app.Templates("templates", files = "public")` | `notes.html`, `_nav.html`, `error.html`... et `public/` (CSS, images) | `notes.html` rendue avec la valeur de `GET /notes` | du JSON |
| `app.Static("static")` | des fichiers simples, `about.html` à `/about` | `notes.html`, dont le script appelle l'endpoint | du JSON |
| `app.Spa("spa")`, ou `"spa"` comme avant | le build : `index.html`, `assets/` | `index.html`, dont les routes montrent la page | du JSON |
| `app.Ceres("web")` | `page.ce`, compilée en `page.wasm` | la page de Ceres, à la route `/notes` | du JSON |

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

L'endpoint est la route, quel que soit le front : Centauri distingue un navigateur qui va sur une page
(`Sec-Fetch-Dest: document`, que tout navigateur actuel envoie ; un `Accept` de `text/html` pour un plus ancien) du
`fetch` d'un script et d'un programme, et répond à chacun. Les fichiers d'un front sont lus une fois au démarrage et
servis depuis la mémoire avec leur ETag (un `304` pour un navigateur qui les a déjà) et leur forme brotli (`x.br` à
côté de `x`) ; dans le profil dev ils sont relus à chaque requête, pour qu'une page changée se voie aussitôt. Un
fichier dont le chemin est celui d'un endpoint arrête le démarrage.

## 2. Pages de templates, et htmx

`templates/notes.html` est la page de `GET /notes`, `index.html` celle de `GET /` ; une route en nomme une autre
(`app.Serve(One, one, Page = "note.html")`, ou `Page = ` dans `@Get`). Une page reçoit la valeur de son endpoint, dont
la forme de sortie ne garde que ses champs, et `Query`, les champs de la query de la requête :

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

La langue est le cœur de Mustache : `{{Name}}` échappé pour la place où il arrive, par `http.Template` de Cesia (texte,
attribut, URL, script, style, comme `html/template` de Go : une adresse `javascript:` n'atteint jamais un `href`),
`{{{Name}}}` tel quel, sections, sections inversées, commentaires et partials (`{{> _nav}}` est `_nav.html`) ; pas de
code dans une page. Chaque page est découpée une fois au démarrage : une page qui n'est celle d'aucun endpoint, la page
d'un endpoint qui n'est pas là, ou une balise laissée ouverte arrête le démarrage, chaque problème nommé à la fois.

```cesia norun
use deps/www-celestial/centauri/src/app
t = app.Mustache("<ul>{{#Rows}}<li><a href=\"{{Url}}\">{{Text}}</a></li>{{/Rows}}</ul>").Value
app.Render(t, {Rows: [{Url: "/notes/1", Text: "milk & eggs"}, {Url: "javascript:alert(1)", Text: "<b>"}]}) --> "<ul><li><a href=\"/notes/1\">milk &amp; eggs</a></li><li><a href=\"about:invalid#zCesiaz\">&lt;b&gt;</a></li></ul>"
```

Une requête de htmx (`HX-Request: true`) dont `HX-Target` nomme un élément de la page écrit avec son id en entier
(`id="rows"`) reçoit le contenu de cet élément seul, rendu pour la query qu'elle a envoyée ; un lien boosté
(`HX-Boosted`) ou une restauration de l'historique reçoit la page entière. L'exemple fournit htmx 2.0.11 (Zero-Clause
BSD) dans `public/htmx.min.js`, que les fichiers d'`app.Templates` servent à `/htmx.min.js`, et son `_head.html` le
charge avec `<script src="/htmx.min.js" defer>` à côté de `<meta name="htmx-config" content='{"includeIndicatorStyles":
false}'>` (la Content-Security-Policy de l'app n'autorise aucun style en ligne, que les indicateurs de htmx
ajouteraient). Une app copie les deux, ou le htmx qu'elle préfère ; sans lui, la même page marche avec des liens et
des formulaires simples.

```text
$ curl -H 'hx-request: true' -H 'hx-target: rows' 'http://localhost:8080/notes?Starts=milk'
  <li><a href="/notes/65537">milk &amp; eggs</a></li>
```

`error.html`, quand il y en a une, est la page des erreurs des requêtes d'un navigateur (`{{Status}}`, `{{Title}}`,
`{{Detail}}`, `{{#Errors}}{{Field}}: {{Message}}{{/Errors}}`) ; un programme reçoit toujours des Problem Details.

## 3. Formulaires

Un endpoint prend un formulaire HTML simple, `application/x-www-form-urlencoded` (URL du WHATWG) ou
`multipart/form-data` (RFC 7578), à côté du JSON, lu par la même forme avec le même `422` : les champs d'un formulaire
sont des textes, lus comme ceux d'une query. Une case non cochée n'envoie rien, ce qu'un champ vrai ou faux lit comme
`false` (comme le `BooleanField` de Django) ; un nom envoyé deux fois est une liste ; `Lines.2.Qty` est le champ `Qty`
du deuxième élément de `Lines`.

```cesia norun
use deps/www-celestial/centauri/src/app
use std/check
Shape = check.Record({Text: check.Text(), Pinned: check.Bool(), Tags: check.List(check.Text())})
app.Formed(Shape, app.FormFields("Text=milk+%26+eggs&Tags=home&Tags=shop")) --> {Text: "milk & eggs", Pinned: "false", Tags: ["home", "shop"]}
```

Après le formulaire d'un navigateur, un endpoint sans page à lui répond par Post/Redirect/Get : un `303` vers la page
d'où le formulaire est parti (son `Referer`, un chemin de cette app seulement), et pour un `422` la page de l'erreur, ou
la page de l'endpoint avec `Errors` et `Form`, les champs envoyés, pour les montrer de nouveau. htmx reçoit la réponse
de l'endpoint. Un formulaire d'un autre site est refusé à la porte, comme toute requête qui change quelque chose
(`Origin`, `Sec-Fetch-Site`) : pas de jeton à mettre dans chaque formulaire. Un endpoint d'envoi de fichier
(`api.Upload`) prend `<input type="file">` dans un formulaire `multipart/form-data` : il reçoit le fichier seul, son
type vérifié par ses premiers octets comme toujours. Une page qui demande une session envoie un navigateur à
`APP_SIGN_IN_PAGE` avec `?next=` l'adresse demandée (`HX-Redirect` pour htmx) ; un programme reçoit son `401`.

## 4. Fichiers simples, une app d'une seule page, Ceres

**Fichiers simples** (`app.Static("static")`, `public` par défaut : `site/` est là où écrit `cesia doc --site`) : un
chemin sert son fichier, `/about` sert `about.html` et `/docs/` `docs/index.html`, comme les adresses propres de
Netlify ; un chemin qui n'en nomme aucun reçoit `404.html` quand il y en a un. Les pages appellent les endpoints par
`fetch`, qui demande du JSON.

**Une app d'une seule page** (`app.Spa("dist")`, ou `pages = "dist"` comme avant) : ses fichiers tels quels, et son
`index.html` pour tout chemin qui ne nomme aucun fichier et n'a pas d'extension, la règle du serveur de développement
de Vite et du `/* /index.html 200` de Netlify ; ses routes côté client (React Router, Vue Router, l'API History)
montrent la page. Un fichier absent reste un `404`, et le `fetch` d'un script vers aucune route ne reçoit pas de page.

**Ceres** (`app.Ceres("web")`) : la page de `web/page.ce`, compilée par `cesia build --target wasm web/page.ce`, à
`/` et à tout chemin qui ne nomme aucun fichier. Centauri fait la page qui la charge quand le dossier n'a pas
d'`index.html`, son canvas avec `data-base=""` : les routes de la page sont les chemins de l'adresse avec l'API
History, `/about`, sans `#` (un `index.html` à vous dit `data-base` sur son canvas). Les pages d'administration sont à
de vrais chemins de la même façon : `/admin/users`.

```text
$ curl -H 'sec-fetch-dest: document' http://localhost:8080/about
...
<div id="page"><canvas data-path="/" data-base=""></canvas></div>
<script type="module" src="/page.js"></script>
```

## 5. Ce que lit un moteur de recherche

- `robots.txt` (RFC 9309) : tout le site dans le profil prod ; rien en dev et en test, qu'aucun moteur de recherche ne
  devrait garder ; `APP_ROBOTS=allow|deny|off` en décide autrement, `APP_ROBOTS_HIDE` liste les chemins à laisser
  (celui de l'administration toujours), et il nomme le sitemap.
- `sitemap.xml` (sitemaps.org) : les endpoints `GET` publics d'une seule adresse qui ont une page, chaque page de
  fichiers simples, `/` pour une app d'une seule page et pour Ceres, et les chemins que donne l'app
  (`app.Of(..., sitemap = env -> ["/notes/7", {Path: "/notes/8", Changed: t}])`, comme `Sitemap.items` et `lastmod` de
  Django) ; au-delà de 50 000 adresses, un index de `sitemap-1.xml`, `sitemap-2.xml`... Il lui faut `APP_ORIGIN` : un
  sitemap donne des adresses entières.
- Dans chaque page, les balises qui lui manquent : `<meta name="description">` (l'`about` de l'endpoint, sinon
  `APP_SITE_DESCRIPTION`), le lien canonique, Open Graph (`og:title` tiré du `<title>` de la page, `og:description`,
  `og:url`, `og:type`, `og:site_name`, `og:image` tiré d'`APP_SITE_IMAGE`), la carte Twitter, et `noindex` pour une
  page qui n'est pas publique ou hors de prod. Une page qui écrit sa propre balise la garde.

```text
$ curl -H 'sec-fetch-dest: document' http://localhost:8080/notes
<title>Notes</title>
<meta name="description" content="The notes of the office, the newest first, those that start with a text.">
<meta property="og:url" content="http://localhost:8080/notes">
<link rel="canonical" href="http://localhost:8080/notes">
```

Lighthouse donne à la page `/notes` de l'exemple 100 en SEO et 100 en accessibilité.

## 6. Ses tests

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

## 7. À côté de Django

Django rend un template avec le contexte d'une vue, et une API JSON est une autre vue (Django REST Framework) : deux
routes, deux codes. Ici l'endpoint est un seul : son contrat, ses droits, ses limites et ses tests valent pour la page
et pour le JSON. `django.contrib.sitemaps` demande une classe par section ; ici les routes publiques sont le sitemap, et
l'app ajoute ce que ses données savent.
