# Recherche

La tâche : un champ de recherche en haut des factures qui trouve une facture, un client ou une note par ses mots pendant
qu'on tape, la meilleure d'abord, les mots trouvés en gras, parmi les choses du cabinet de l'utilisateur seulement, et
jamais une que son rôle n'a pas le droit de lire ; et une recherche dans toute l'app pour le super-admin. Le code est
`src/app/search.ce` (l'endpoint), `src/api/hits.ce` (son contrat), `src/app/data` (`Match`, `Snippet`, `Highlight`)
et, dans la page, le `web.SearchBox` de Ceres.

Ce qu'elle utilise : un champ de texte qui dit sa langue, `data.Text(search = "fr")` ; `data.Match` ; `app.Search` et
`app.Searchable` ; le contrat `api.Search` (`GET /search`), `api.SearchOf` pour un autre ; `api.AdminSearch`
(`GET /admin/search`) ; `web.SearchBox(web.Searching(p))` dans la page.

## 1. Des champs trouvés par leurs mots

Un champ de texte est cherché quand il dit sa langue : `data.Text(search = "fr")`, ou `"en"`, `"de"`... Ses mots sont
découpés et ramenés à leur racine par l'analyseur de cette langue (*factures* trouve *facture*), et gardés dans l'index
de chaque base : celui de Cepheus (BM25F, avec son plugin `cepheus_search`), le `tsvector` de PostgreSQL avec un index
GIN, le `FULLTEXT` de MySQL, le FTS5 de SQLite.

```cesia norun
Invoice = app.Kind("invoice", {Tenant: data.Link(), Number: data.Text(search = "fr"), Client: data.Text(search = "fr"),
  Note: data.Text(search = "fr"), Total: data.Money(2)}, title = "Number")
Client = app.Kind("client", {Tenant: data.Link(), Name: data.Text(search = "fr"), City: data.Text()})
Note = app.Kind("note", {Tenant: data.Link(), Author: data.Link(), Text: data.Text(search = "fr")})
```

`data.Match(x, fields, q, s)` dans un `Find` garde les choses dont les champs contiennent les mots de `q`, et donne leur
score dans `s`, d'autant plus haut qu'elles répondent mieux : la même question et le même ordre sur chaque base
([Bases de données](databases.md)).

## 2. Un endpoint pour l'app

`app.Search(kinds)` est le module de la recherche : un endpoint, `GET /search`, sur les kinds qu'il nomme, chacun un kind
ou un `app.Searchable` qui en dit plus.

```cesia norun
Search = app.Search([app.Searchable(Invoice, label = "Facture", path = id -> "/invoices/$id"),
  app.Searchable(Client, label = "Client", path = id -> "/clients/$id"),
  app.Searchable(Note, where = (x, r, v) -> [[x, Note.Author, r.User.Id]])])
App = app.Of([auth.Module(), Invoices, Search], name = "invoices")
```

`label` nomme le kind dans une page, `path` donne l'adresse de la page d'un résultat, `title` le champ qui nomme un
résultat (le `title` du kind par défaut), `fields` les champs cherchés, chacun avec un poids (`[Invoice.Number, 2]`),
`role` le rôle dont les utilisateurs trouvent le kind, `where` d'autres conditions de `Where` que chaque résultat remplit
(une note de son auteur seulement).

```text
GET /search?Q=brun&Kinds=invoice,client
{"Rows": [{"Kind": "invoice", "Label": "Facture", "Id": 1017, "Score": 3.21, "Path": "/invoices/1017",
           "Title": {"Text": "1017", "Marks": []},
           "Snippet": {"Text": "Atelier Brun, échéance le 13 décembre", "Marks": [[8, 12]], "Field": "Client"}}, ...],
 "Total": 11, "After": "..."}
```

Le contrat est `api.Search`, typé comme tous les autres :

```cesia norun
Marked = check.Record({Text: check.Text(0, 2000), Marks: check.List(check.List(check.Int(0, 100000), 2, 2), 0, 200), Field: check.Text(0, 100, optional = true)})
SearchHit = check.Record({Kind: check.Text(1, 100), Label: check.Text(0, 100), Id: check.Id(), Title: Marked, Snippet: Marked,
  Score: check.Float(-1e15, 1e15), Path: check.Text(0, 2000, optional = true)})
SearchQuery = check.Record({Q: check.Text(0, 200), Kinds: check.Text(0, 1000, optional = true), After: check.Text(0, 4096, optional = true)})
Search = SearchOf()   (* GET /search, tout utilisateur connecté, 20 résultats par page, 120 appels par minute *)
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
- **La règle du kind** : `where` en écarte d'autres (les notes des autres).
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

Le `web.SearchBox` de Ceres est le champ, et `web.Searching` le branche sur cet endpoint en une ligne :

```cesia norun
web.Header("Factures", actions = [web.SearchBox(web.Searching(p), hint = "/")])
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
pages d'admin (`/data/invoice/1017`). La page *Données* de l'admin a son champ de recherche au-dessus de la liste des
kinds ; `/` y amène le focus.

## 8. Tests

```cesia norun
t = apptest.Start(App, settings = {DatabaseUrl: "sqlite"})?
ana = t.SignUp({Email: "ana@example.com", Password: "correct horse 12", Name: "Ana", Tenant: "Ana & Co"})?
_ = ana.Call(AddInvoice, {Number: "1017", Client: "Atelier Brun"})?
got = ana.Call(api.Search, {Q: "brun"})?
got.Total --> 1
```

`tests/search.test.ce` lance chaque test sur un fork de Cepheus et sur SQLite : un utilisateur ne trouve que les choses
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
