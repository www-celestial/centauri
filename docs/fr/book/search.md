# Recherche

La tâche : trouver un client ou une facture du cabinet par ses mots pendant qu'on tape, le meilleur d'abord, les mots
trouvés en gras, parmi les choses du cabinet de l'utilisateur seulement, et jamais une que son rôle n'a pas le droit de
lire ; et une recherche dans tous les cabinets pour le super-admin, dans les pages d'admin. L'exemple est
`examples/invoices`. Le code est `src/app/search.ce` (l'endpoint), `src/api/hits.ce` (son contrat), `src/app/data` (`Match`, `Snippet`, `Highlight`)
et, dans la page, le `web.SearchBox` de Ceres.

Ce qu'elle utilise : un champ de texte qui dit sa langue, `data.Text(search = "fr")` ; `data.Match` ; `app.Search` et
`app.Searchable` ; le contrat `api.Search` (`GET /search`), `api.SearchOf` pour un autre ; `api.AdminSearch`
(`GET /admin/search`) ; `web.SearchBox(web.Searching(p))` dans la page.

## 1. Des champs trouvés par leurs mots

Un champ de texte est cherché quand il dit sa langue : `data.Text(search = "fr")`, ou `"en"`, `"de"`... Ses mots sont
découpés, leurs accents et leur casse effacés (*elodie* trouve *Élodie*), ramenés à leur racine par l'analyseur de
cette langue (*factures* trouve *facture*), et gardés dans l'index de chaque base : celui de Cepheus (BM25F, avec son
plugin `cepheus_search`), le `tsvector` de PostgreSQL avec un index GIN, le `FULLTEXT` de MySQL, le FTS5 de SQLite. Sur
PostgreSQL les accents passent par l'extension `unaccent`, que Centauri crée dans la base quand elle manque (le
propriétaire de la base le peut ; sinon lancez une fois `CREATE EXTENSION unaccent` dans celle-ci). Les factures
trouvent un client par son nom, et une facture par le nom à qui elle est facturée :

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

Un champ qui devient cherchable ne demande aucune migration : au démarrage de l'app, la base indexe ce que le champ
contient déjà, sur Cepheus comme en SQL (la table FTS5 de SQLite refaite et remplie, l'index de PostgreSQL, celui de
MySQL). `app.Alter` sert à un champ qui devient unique ou qui pointe ailleurs, dont les valeurs doivent être vérifiées.
`Search`, le nom replié, reste le filtre de la liste des clients par le début d'un nom (`data.Prefix`).

`data.Match(x, fields, q, s)` dans un `Find` garde les choses dont les champs contiennent les mots de `q`, et donne leur
score dans `s`, d'autant plus haut qu'elles répondent mieux : la même question et le même ordre sur chaque base
([Bases de données](databases.md)).

## 2. Un endpoint pour l'app

`app.Search(kinds)` est le module de la recherche : un endpoint, `GET /search`, sur les kinds qu'il nomme, chacun un kind
ou un `app.Searchable` qui en dit plus.

```cesia norun
(* src/invoices/module.ce *)
Search = app.Search([app.Searchable(Client, label = "Client", role = "admin", path = id -> "/clients/$id"),
  app.Searchable(Invoice, label = "Invoice", path = id -> "/invoices/$id")])
App = app.Of([auth.Module(), jobs.Module(every = [Report]), hooks.Module(), flags.Module([ExportCountry]),
  admin.Module(folder = "admin"), Module, Search], name = "invoices", roles = Roles, settings = Settings)
```

`label` nomme le kind dans une page (son nom en titre par défaut : `Salary` pour `salary`), dans la langue de
l'utilisateur quand le catalogue de l'app l'a (les `messages` d'`app.Of` : *Facture* pour `Invoice` en français, comme
le disent les factures) ; `path` donne l'adresse de la page d'un résultat ; `role` le rôle dont les
utilisateurs trouvent le kind : un admin du cabinet, qui lit les clients (`GET /clients` est à lui), tandis qu'un
comptable ne trouve que les factures. `title` est le champ qui nomme un résultat : le `title` du kind par défaut (le
`Number` d'une facture, montré en chiffres), sinon son premier champ de texte (le `Name` d'un client). `fields` choisit
les champs cherchés, chacun avec un poids (`[Client.Name, 2]`), et `where` ajoute des conditions de `Where` que chaque
résultat remplit (`(x, r, v) -> [[x, Invoice.Status, "unpaid"]]` : les impayées seulement).

```text
GET /search?Q=martin
{"Rows": [{"Kind": "client", "Label": "Client", "Id": 65537, "Score": 1.73, "Path": "/clients/65537",
           "Title": {"Text": "Ada Martin", "Marks": [[4, 10]]}, "Snippet": {"Text": "Ada Martin", "Marks": [[4, 10]], "Field": "Name"}},
          {"Kind": "invoice", "Label": "Invoice", "Id": 65539, "Score": 1.73, "Path": "/invoices/65539",
           "Title": {"Text": "1", "Marks": []}, "Snippet": {"Text": "Ada Martin", "Marks": [[4, 10]], "Field": "BillTo"}}, ...],
 "Total": 4}
```

Le contrat est `api.Search`, typé comme tous les autres :

```cesia norun
Marked = check.Record({Text: check.Text(0, 2000), Marks: check.List(check.List(check.Int(0, 100000), 2, 2), 0, 200), Field: check.Text(0, 100, optional = true)})
SearchHit = check.Record({Kind: check.Text(1, 100), Label: check.Text(0, 100), Id: check.Id(), Title: Marked, Snippet: Marked,
  Score: check.Float(-1e15, 1e15), Path: check.Text(0, 2000, optional = true)})
SearchQuery = check.Record({Q: check.Text(0, 200), Kinds: check.Text(0, 1000, optional = true), After: check.Text(0, 4096, optional = true)})
Search = SearchOf()   (* GET /search, any user signed in, 20 hits a page, 120 calls a minute *)
```

`api.SearchOf(path, role, size, limit)` en fait un autre : `app.Search(kinds, endpoint = api.SearchOf(path = "/find",
size = 10))`. `Kinds` limite la recherche à certains kinds, par leurs noms ; `Total`, sur la première page, dit combien
il y a de résultats ; `After` demande la page suivante.

## 3. Les murs tiennent

Une recherche lit plus que tout autre endpoint, donc chaque mur de l'app y tient, et ses tests tournent sur chaque
backend :

- **Le tenant** : un kind de tenants (son champ `Tenant`) est cherché parmi les choses du tenant de l'utilisateur
  seulement.
- **Le rôle** : un `Searchable` d'un `role` est cherché pour ses utilisateurs seulement ; un rôle à droits (les `rights`
  d'`app.Of`, [Sécurité](security.md)) ne cherche jamais dans un kind qu'il ne lit pas : ses résultats ne sont ni montrés
  ni comptés dans `Total`.
- **La règle du kind** : `where` en écarte d'autres (les factures payées, les notes des autres).
- **Le curseur** : `After` est scellé par le serveur pour cet endpoint, ce tenant et cette question ; celui d'une autre
  recherche, d'un autre tenant ou fabriqué est un `400`.
- **La limite** : 120 appels par minute pour un même appelant, puis `429` ; un champ de recherche demande une fois que
  la frappe se pose, pas à chaque lettre.

## 4. Classés, et marqués

Chaque kind est cherché avec `data.Match`, par score, et les résultats de tous les kinds sont fusionnés par leur score,
comme Elasticsearch cherche dans plusieurs index en une requête ; une égalité est départagée par le nom du kind, puis
l'id, si bien qu'une page après l'autre, par `After` (le `search_after` d'Elasticsearch : la place du dernier résultat,
pas un décalage), ne manque aucun résultat et n'en montre aucun deux fois, même quand des choses sont ajoutées.

Chaque résultat a son titre et l'extrait de son meilleur champ, celui où ses mots sont le plus trouvés, chacun
`{Text, Marks}` : `Marks` sont les plages d'octets `[début, fin]` (depuis 0, `fin` exclue) des mots trouvés, qu'une page
dessine en gras. Sur Cepheus elles viennent de son analyseur (`data.Highlight`, `cepheus.Snippet`) : *factures* marque
*facture* ; en SQL de `data.Snippet`, qui marque les mots tels que tapés. Un extrait est coupé entre deux mots et jamais
au milieu d'un caractère.

```cesia
use deps/www-celestial/centauri/src/app/data
data.Snippet("The invoice of March is late; pay it.", "late", "en").Marks --> [[24, 28]]
```

## 5. Le champ de recherche de la page

Le `web.SearchBox` de Ceres est le champ, et `web.Searching` le branche sur cet endpoint en une ligne, dans n'importe
quelle page Ceres de l'app :

```cesia norun hide=code
(* For the check of this page: the page of the example, unknown here. *)
use std/json
p = json.Parse("{}")!
```

```cesia norun
web.Header("Invoices", actions = [web.SearchBox(web.Searching(p), hint = "/")])
```

Le texte part vers `GET /search` une fois que la frappe s'est posée un quart de seconde, les résultats arrivent dans une
liste sous le champ, les mots en gras, et Entrée ou un clic mène au `Path` d'un résultat, une route de la page. Les
touches et ce qu'entend un lecteur d'écran sont ceux du combobox des ARIA Authoring Practices : le livre de Ceres a sa
page, *SearchBox*.

## 6. Cepheus et son plugin

Sur Cepheus, `Match` est la recherche plein texte de Cepheus lui-même, dans son plugin `cepheus_search` :
`cesia pkg install` l'apporte avec le package de Cepheus, à côté de son moteur
(`deps/www-celestial/cepheus/native/cepheus_search-TAG.cmxs`, verrouillé), et un serveur de Cepheus le porte dans sa
commande `cepheus`. Sans le plugin, une recherche est un `Err` de `Code` `"unavailable"` qui dit comment l'activer,
jamais une réponse vide en silence ; `Prefix` trouve toujours par le début d'un champ.

## 7. La recherche de l'admin

`GET /admin/search` (`api.AdminSearch`) est celle du super-admin : chaque kind de l'app qui a un champ cherché, à travers
les tenants (`Tenant` en garde un), 50 résultats par page, le `Path` d'un résultat étant la page de la chose dans les
pages d'admin (`/data/invoice/65539`), son `Label` celui que la recherche de l'app donne à son kind (sinon le nom du
kind en titre), dans la langue du super-admin. La page *Données* de l'admin a son champ de recherche au-dessus de la liste des
kinds ; `/` y amène le focus. La page d'admin des factures elles-mêmes, *Impayées*, en a un pour les factures seules,
par `Kinds`, un résultat ouvert dans le navigateur de données ([Les pages d'admin](admin.md)) :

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

Les tests de l'exemple tournent sur un fork de Cepheus, et sur SQLite par le `tools/suite-on.sh` de Centauri, dans le
dossier de l'exemple : `sh ../../tools/suite-on.sh sqlite tests/invoices.test.ce`. Le `tests/search.test.ce` de
Centauri lance chacun des siens sur les deux : un utilisateur ne trouve que les choses
de son tenant, un rôle à droits ne voit ni ne compte jamais un kind qu'il ne lit pas, le `where` d'un kind tient, les
pages viennent dans l'ordre par le curseur scellé, qu'aucune autre recherche n'accepte, la limite tient, et l'admin
trouve à travers les tenants.

## 9. D'où ça vient

L'endpoint suit l'API de recherche d'Elasticsearch (plusieurs index en une requête, résultats par `_score`,
`highlight` avec l'analyseur du champ, `track_total_hits`, `search_after`) et le `contrib.postgres.search` de Django
(`SearchVector` sur des champs pondérés, `SearchRank`, `SearchHeadline`). Le champ de recherche est le combobox à liste
qui complète des ARIA Authoring Practices (W3C), et se comporte comme DocSearch et InstantSearch d'Algolia (MIT) et les
combobox de Radix UI et de Headless UI (MIT). Spring Boot le fait avec Hibernate Search, sur Lucene ou Elasticsearch,
un serveur de plus à faire tourner.
