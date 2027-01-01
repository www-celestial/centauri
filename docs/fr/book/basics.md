# Les bases

Les choses les plus simples, une à la fois : un projet, une route, ses paramètres, un corps vérifié par une forme, les
erreurs, les comptes, la base de données, un rôle, une page, les réglages et un test, puis un contrat partagé avec une
page, et ce qui garde une app rapide quand elle grandit. Chaque route est une étiquette au-dessus de la fonction qui
lui répond. Chaque section ajoute quelques lignes à une seule petite app et montre ce qu'elle répond, comme curl
l'affiche. L'app entière est
[`examples/hello`](https://github.com/www-celestial/centauri/tree/main/examples/hello), et ses tests vérifient chaque
réponse de cette page.

## 1. Un nouveau projet

Centauri est un package de Cesia. Créez un projet, puis ajoutez-y Centauri ; Cepheus, la base de données, vient avec :

```text
$ cesia new hello
std/ holds the libraries of Cesia 1.3.3.
Created hello. Run it: cd hello && cesia do run
$ cd hello
$ cesia pkg add github.com/www-celestial/centauri@v0.7.0 src/app src/api src/auth src/apptest
deps/www-celestial/centauri: v0.7.0, src/api, src/app, src/app/data, src/apptest, src/auth, src/i18n, src/jobs, src/mail.
deps/www-celestial/cepheus: v0.2.0, cesia/cepheus, its engine, its plugin cepheus_search, its plugin cepheus_dl, its plugin cepheus_formula.
```

Un programme Cesia n'a que les permissions qu'on lui donne. Dans `cesia.toml`, remplacez la tâche `run` qu'a écrite
`cesia new` par une tâche `serve`, et dites ce que les tests peuvent utiliser :

```toml norun
[tasks.serve]
file = "src/main.ce"
allow = ["native=cepheus", "ffi=sodium", "env", "net"]

[test]
allow = ["native=cepheus", "ffi=sodium"]
```

`native=cepheus` fait tourner le moteur de Cepheus, `ffi=sodium` hache les mots de passe, `env` lit les réglages et
`net` sert.

## 2. La plus petite app

Une app est une liste de modules ; un module sert des routes ; une route est un endpoint (une adresse de l'API avec sa
méthode HTTP) et la fonction qui y répond. L'étiquette `@Get`, sur la ligne au-dessus d'une fonction, en fait une
route : ici `GET /hello`, pour tout le monde (`Role = api.Public`), dont la réponse est un record avec un texte
(`Out`) :

```cesia norun
(* src/hello/hello.ce *)
use deps/www-celestial/centauri/src/api
use deps/www-celestial/centauri/src/app {Delete, Get, Post, Serve}
use std/check

@Get("/hello", Out = check.Record({Text: check.Text()}), Role = api.Public)
hello(r) = {Text: "Hello!"}

App = app.Of([app.Module("hello", from = ["src/hello"])], name = "hello")
```

`{Delete, Get, Post, Serve}` après le `use` d'`app` apporte ses étiquettes, à côté d'`app.` lui-même : `@Get` ici,
les autres plus bas. `from = ["src/hello"]` donne au
module chaque route étiquetée dans le package `src/hello`, le chemin tel qu'un `use` le nomme : aucune liste de routes
à tenir. Un chemin mal écrit arrête le démarrage, sur sa ligne :
`src/helo is no package of this program (did you mean src/hello?)`.

Le programme qui la sert, `src/main.ce` :

```text
use deps/www-celestial/centauri/src/app
use src/hello

app.Run(hello.App)
```

```text
$ cesia do serve
> cesia run --allow native=cepheus,ffi=sodium,env,net src/main.ce
{"time":"2026-12-10T07:30:19.997Z","level":"warn","message":"no APP_DATABASE_URL: the database is in memory, and nothing is kept"}
{"time":"2026-12-10T07:30:20.010Z","level":"info","message":"ready","App":"hello","Profile":"dev","Port":8080,"Ms":14.203071594238281}
```

Depuis un autre terminal :

```text
$ curl -s localhost:8080/hello
{"Text":"Hello!"}
```

Le handler (la fonction qui répond) reçoit la requête `r` et rend une valeur ; Centauri l'envoie en JSON, à travers
le `Out` de l'endpoint, donc seuls les champs que `Out` déclare sortent. Après un changement du code, arrêtez le serveur
avec Ctrl+C et relancez-le. `@Post`, `@Put`, `@Patch` et `@Delete` font les autres méthodes.

## 3. Un paramètre de chemin

`:name` dans le chemin est un paramètre : le handler le lit dans `r.Params`, comme un texte.

```cesia norun
@Get("/hello/:name", Out = check.Record({Text: check.Text()}), Role = api.Public)
helloName(r) = {Text: "Hello, $(r.Params.name)!"}
```

Écrivez-la sous la première, dans le même fichier, et relancez : le module la prend, et il prend de même la route de
chaque section plus bas. Rien d'autre ne change.

```text
$ curl -s localhost:8080/hello/Ana
{"Text":"Hello, Ana!"}
```

## 4. Les paramètres de la requête

Les paramètres après `?` sont lus à travers une forme, `Query` : chacun est vérifié et converti dans son type avant que
le handler le voie, qui les reçoit en second argument. Un paramètre facultatif prend sa valeur par défaut.

```cesia norun
@Get("/add", Query = check.Record({A: check.Int(), B: check.Int(optional = true, default = 0)}), Out = check.Record({Sum: check.Int()}),
  Role = api.Public)
add(r, q) = {Sum: q.A + q.B}
```

```text
$ curl -s 'localhost:8080/add?A=2&B=3'
{"Sum":5}
$ curl -s 'localhost:8080/add?A=2'
{"Sum":2}
$ curl -s 'localhost:8080/add?A=two'
{"type":"about:blank","title":"Bad Request","status":400,"detail":"Check the query.","instance":"urn:request:017a30-7309473770","errors":{"A":"A whole number from -1073741823 to 1073741823."}}
```

Un paramètre faux n'atteint jamais le handler : la réponse est un `400` qui le nomme.

## 5. Un corps JSON, vérifié par une forme

Un POST prend son corps à travers une forme aussi, `Body`. Celle-ci dit ce qu'est un contact, et le handler rend ce qui
est arrivé :

```cesia norun
ContactIn = check.Record({Name: check.Text(1, 80), Email: check.Email()})

@Post("/echo", Body = ContactIn, Out = ContactIn, Role = api.Public)
echo(r, x) = x
```

```text
$ curl -s -H 'Content-Type: application/json' -d '{"Name": " Ana ", "Email": "Ana@Example.com", "Admin": true}' localhost:8080/echo
{"Name":"Ana","Email":"ana@example.com"}
$ curl -s -H 'Content-Type: application/json' -d '{"Name": "", "Email": "ana"}' localhost:8080/echo
{"type":"about:blank","title":"Unprocessable Content","status":422,"detail":"Check the fields.","instance":"urn:request:017a30-7309486999","errors":{"Name":"Text of 1 to 80 bytes.","Email":"An e-mail address, as ada@example.com."}}
```

La forme a nettoyé ce qui est arrivé avant que le handler le voie : le nom sans ses espaces autour, l'e-mail en
minuscules, et `Admin`, un champ que la forme ne nomme pas, retiré. La première réponse est un `201 Created`, comme
chaque POST avec un corps qui réussit. Un corps faux donne un `422` avec chaque champ faux et son message, qu'une page
montre à côté du champ. Les formes sont celles de `std/check` : `check.Text`, `check.Int`, `check.Email`,
`check.OneOf`, `check.List`, `check.Record`... Sans `Content-Type: application/json`, le corps est lu comme un
formulaire HTML.

## 6. Les codes de statut et les erreurs

Centauri choisit le statut d'une réponse qui réussit : `200`, `201` pour un POST avec un corps, `204` pour un endpoint
sans `Out`. Un handler qui refuse rend `app.Fail(status, message, fields)` :

```cesia norun
use std/math

@Get("/divide", Query = check.Record({A: check.Int(), B: check.Int()}), Out = check.Record({Quotient: check.Int()}), Role = api.Public)
defn divide(r, q)
  if q.B == 0
    return app.Fail(400, "Check the query.", fields = {B: "Not 0: nothing divides by 0."})
  end
  {Quotient: math.Div(q.A, q.B)}
end
```

```text
$ curl -s 'localhost:8080/divide?A=7&B=2'
{"Quotient":3}
$ curl -s 'localhost:8080/divide?A=7&B=0'
{"type":"about:blank","title":"Bad Request","status":400,"detail":"Check the query.","instance":"urn:request:017a30-7309499379","errors":{"B":"Not 0: nothing divides by 0."}}
$ curl -s localhost:8080/nowhere
{"type":"about:blank","title":"Not Found","status":404,"detail":"There is no such address.","instance":"urn:request:017a30-7309505690"}
```

Chaque erreur sort sous la même forme, Problem Details (RFC 9457) : `status`, `title`, `detail` (le message),
`errors` (les champs), et `instance`, le numéro de la requête, que sa ligne du log porte aussi. `app.Missing(message)`
est `app.Fail(404, message)`. Celles que Centauri donne de lui-même :

| statut | quand |
|---|---|
| `400` | une query que sa forme refuse |
| `401` | un endpoint réservé aux personnes connectées, sans session |
| `403` | un rôle que l'utilisateur n'a pas |
| `404` | pas d'adresse de ce nom, ou pas de chose de ce numéro |
| `409` | une écriture qui en a croisé une autre, comme une valeur qui doit être unique |
| `422` | un corps que sa forme refuse |
| `500` | un bug : en prod le client ne reçoit que le numéro de sa requête, et le log a le reste |

## 7. Les comptes : s'inscrire et se connecter

`auth.Module()` sert les comptes : `POST /auth/signup`, `POST /auth/signin`, `POST /auth/signout` et d'autres.
Mettez-le en premier dans l'app. Ici l'app est pour une seule équipe (`Tenancy: "single"`), dont le premier compte est
le propriétaire :

```cesia norun
use deps/www-celestial/centauri/src/auth

@Get("/me", Out = check.Record({Id: check.Id(), Roles: check.List(check.Text())}), Role = "member")
me(r) = {Id: r.User.Id, Roles: r.User.Roles}

App = app.Of([auth.Module(), app.Module("hello", from = ["src/hello"])], name = "hello", defaults = {Tenancy: "single"})
```

`Role = "member"` demande une session : `r.User` est celui qui demande, son `Id`, son `Tenant` (son équipe) et ses
`Roles`. Une inscription, puis une connexion, chacune en une ligne ; `-c ana` garde le cookie de la session dans un
fichier nommé `ana`, et `-b ana` l'envoie :

```text
$ curl -s localhost:8080/me
{"type":"about:blank","title":"Unauthorized","status":401,"detail":"Sign in first.","instance":"urn:request:017a30-7309512375"}
$ curl -s -c ana -H 'Content-Type: application/json' -H 'Origin: http://localhost:8080' -d '{"Email": "ana@example.com", "Password": "correct horse 12", "Name": "Ana"}' localhost:8080/auth/signup
{"User":65539,"Email":"ana@example.com","Name":"Ana","Tenant":65538,"TenantName":"","Roles":["owner","admin","member"],"Super":false,"Checked":false}
$ curl -s -c ana -H 'Content-Type: application/json' -H 'Origin: http://localhost:8080' -d '{"Email": "ana@example.com", "Password": "correct horse 12"}' localhost:8080/auth/signin
{"User":65539,"Email":"ana@example.com","Name":"Ana","Tenant":65538,"TenantName":"","Roles":["owner","admin","member"],"Super":false,"Checked":false}
$ curl -s -b ana localhost:8080/me
{"Id":65539,"Roles":["owner","admin","member"]}
$ curl -s -c bo -H 'Content-Type: application/json' -H 'Origin: http://localhost:8080' -d '{"Email": "bo@example.com", "Password": "correct horse 34", "Name": "Bo"}' localhost:8080/auth/signup
{"User":65545,"Email":"bo@example.com","Name":"Bo","Tenant":65538,"TenantName":"","Roles":["member"],"Super":false,"Checked":false}
$ curl -s -b bo localhost:8080/me
{"Id":65545,"Roles":["member"]}
```

Ana est arrivée la première : elle est propriétaire (owner), donc admin et membre aussi. Bo est membre. Une requête
qui change quelque chose avec le cookie d'une session doit dire de quel site elle vient, comme un navigateur le fait
avec `Origin` : c'est pourquoi les lignes curl d'un POST ou d'un DELETE l'envoient. Un mot de passe a 12 caractères au
moins.

## 8. La base de données

Un kind est une sorte de chose que la base garde, avec ses champs. Chaque contact appartient à une équipe : son
`Tenant`, écrit depuis `r.User.Tenant`, jamais depuis la requête.

```cesia norun
use deps/www-celestial/centauri/src/app/data

Contact = app.Kind("contact", {Tenant: data.Link(), Name: data.Text(), Email: data.Text()})
ContactOut = check.Record({Id: check.Id(), Name: check.Text(), Email: check.Email()})

@Post("/contacts", Body = ContactIn, Out = ContactOut, Role = "member")
defn addContact(r, x)
  id = data.Insert(Contact, {Tenant: r.User.Tenant, Name: x.Name, Email: x.Email}, r.Db, by = r.User.Id, why = r.Why)?
  app.Own(Contact, id, r)
end

@Get("/contacts/:id", Out = ContactOut, Role = "member")
contact(r) = app.Own(Contact, r.Params.id, r)

@Get("/contacts", Out = api.Page(ContactOut, 20), Role = "member")
contacts(r) = data.Find(3, (c, n, m) -> {Where: [[c, Contact.Tenant, r.User.Tenant], [c, Contact.Name, n], [c, Contact.Email, m]],
  Give: {Id: c, Name: n, Email: m}, Sort: [c], Limit: r.Limit, After: r.After}, r.Db)
```

Le module nomme ses kinds, `app.Module("hello", kinds = [Contact], from = ["src/hello"])`, et la base crée ce qui lui
manque au démarrage : aucune migration à écrire.

- `data.Insert` écrit une nouvelle chose et rend son id ; `by` et `why` gardent qui l'a écrite et depuis quelle route.
- `app.Own(kind, id, r)` lit une chose de l'équipe de l'utilisateur, avec son `Id` : la chose d'une autre équipe, une
  chose qui n'existe pas ou un id qui n'est pas un nombre donnent tous le même `404`, et personne n'apprend ce qui
  existe ailleurs.
- `data.Find` pose une question à 3 variables, ici le contact `c`, son nom `n` et son e-mail `m` : les contacts de
  l'équipe, triés par id. Avec `api.Page`, une liste vient par pages de 20 ; la page suivante se demande avec
  `?After=`, le curseur que la réponse donne quand il y en a d'autres.

```text
$ curl -s -b ana -H 'Content-Type: application/json' -H 'Origin: http://localhost:8080' -d '{"Name": "Zoé", "Email": "zoe@example.com"}' localhost:8080/contacts
{"Id":65549,"Name":"Zoé","Email":"zoe@example.com"}
$ curl -s -b ana -H 'Content-Type: application/json' -H 'Origin: http://localhost:8080' -d '{"Name": "Max", "Email": "max@example.com"}' localhost:8080/contacts
{"Id":65550,"Name":"Max","Email":"max@example.com"}
$ curl -s -b ana localhost:8080/contacts
{"Rows":[{"Id":65549,"Name":"Zoé","Email":"zoe@example.com"},{"Id":65550,"Name":"Max","Email":"max@example.com"}]}
$ curl -s -b bo localhost:8080/contacts/65549
{"Id":65549,"Name":"Zoé","Email":"zoe@example.com"}
$ curl -s -b ana localhost:8080/contacts/99
{"type":"about:blank","title":"Not Found","status":404,"detail":"There is no such thing.","instance":"urn:request:017a30-7309815076"}
```

Bo lit Zoé : ils sont de la même équipe. Sans `APP_DATABASE_URL` la base est en mémoire, et un redémarrage la vide :
après un redémarrage, inscrivez-vous de nouveau (les ids peuvent alors être autres que ceux-ci). Un serveur Cepheus,
PostgreSQL, MySQL, MariaDB ou SQLite la gardent (chapitre [Bases de données](databases.md)).

## 9. Une route pour un rôle

Une route nomme le rôle qu'elle demande. Seul un admin supprime un contact :

```cesia norun
@Delete("/contacts/:id", Role = "admin")
defn deleteContact(r)
  c = app.Own(Contact, r.Params.id, r)?
  data.Delete(Contact, c.Id, r.Db, by = r.User.Id, why = r.Why)?
  missing
end
```

```text
$ curl -s -b bo -H 'Origin: http://localhost:8080' -X DELETE localhost:8080/contacts/65550
{"type":"about:blank","title":"Forbidden","status":403,"detail":"This is for the role admin.","instance":"urn:request:017a30-7309821026"}
$ curl -s -o /dev/null -w '%{http_code}\n' -b ana -H 'Origin: http://localhost:8080' -X DELETE localhost:8080/contacts/65550
204
$ curl -s -b ana localhost:8080/contacts
{"Rows":[{"Id":65549,"Name":"Zoé","Email":"zoe@example.com"}]}
```

Centauri vérifie le rôle avant que le handler tourne : sans session c'est un `401`, avec une session sans le rôle un
`403`. Les rôles d'une app sont une table, chaque rôle avec ceux qu'il comprend ; celle de Centauri est `owner` (un
`admin` et un `member` aussi), `admin` (un `member` aussi) et `member`. Une app donne la sienne avec
`app.Of(..., roles = {...})`, et un rôle qui n'est pas dans la table arrête le démarrage : un rôle mal écrit n'ouvre
jamais une route. La route n'a pas de `Out`, donc sa réponse est un `204 No Content`.

## 10. Une page, ou des fichiers statiques

`pages = app.Static("public")` dans `app.Of` sert les fichiers du dossier `public/` tels qu'ils sont : `/` sert
`index.html`, `/about` sert `about.html`, et un chemin sans fichier reçoit un `404`.

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Hello</title>
</head>
<body>
<h1>Hello</h1>
<p>A page of plain HTML, served by the app.</p>
</body>
</html>
```

Le serveur lit le dossier : donnez-lui `read=public` dans la tâche `serve`, `allow = ["native=cepheus",
"ffi=sodium", "env", "net", "read=public"]`, et dans `[test]` pour un test qui demande une page.

```text
$ curl -s localhost:8080/
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Hello</title>
<meta property="og:type" content="website">
<meta property="og:site_name" content="hello">
<meta property="og:title" content="Hello">
<meta property="og:url" content="http://localhost:8080/">
<meta name="twitter:card" content="summary">
<meta name="robots" content="noindex">
</head>
<body>
<h1>Hello</h1>
<p>A page of plain HTML, served by the app.</p>
</body>
</html>
```

Centauri ajoute les balises qu'un lien partagé montre, et tient les moteurs de recherche à l'écart tant que le
profil n'est pas `prod`. Une page appelle les endpoints avec `fetch`, depuis un script dans un fichier à lui : les pages
interdisent les scripts écrits dans la page. La même app peut servir à la place des templates, une app d'une seule page
ou des pages de Ceres (chapitre [Fronts](fronts.md)).

## 11. Les réglages

Chaque réglage est lu une fois au démarrage, depuis l'environnement : `APP_` et son nom, `APP_PORT` pour `Port`
(8080), `APP_DATABASE_URL`, `APP_PROFILE` (`dev`, `test` ou `prod`)... Une app ajoute les siens, chacun avec sa forme
et sa valeur par défaut, et ses handlers les lisent dans `r.Settings` :

```cesia norun
@Get("/welcome", Out = check.Record({Text: check.Text()}), Role = api.Public)
welcome(r) = {Text: r.Settings.Welcome}

App = app.Of([auth.Module(), app.Module("hello", kinds = [Contact], from = ["src/hello"])], name = "hello", defaults = {Tenancy: "single"},
  pages = app.Static("public"), settings = {Welcome: check.Text(1, 200, optional = true, default = "Welcome!")})
```

Voilà l'app telle que `examples/hello/src/hello/hello.ce` l'a : la route de la section 13 y est aussi, et n'ajoute
rien à `App`.

```text
$ APP_PORT=8081 APP_WELCOME='Hi there!' cesia do serve
> cesia run --allow native=cepheus,ffi=sodium,env,net,read=public src/main.ce
{"time":"2026-12-10T07:21:56.839Z","level":"warn","message":"no APP_DATABASE_URL: the database is in memory, and nothing is kept"}
{"time":"2026-12-10T07:21:56.870Z","level":"info","message":"ready","App":"hello","Profile":"dev","Port":8081,"Ms":32.8369140625}
$ curl -s localhost:8081/welcome
{"Text":"Hi there!"}
$ APP_PORT=eighty cesia do serve
> cesia run --allow native=cepheus,ffi=sodium,env,net,read=public src/main.ce
centauri: APP_PORT: a whole number from 0 to 65535.
```

Un réglage faux arrête le démarrage, avec chaque réglage faux nommé. `defaults` change les valeurs par défaut de
Centauri pour cette app, que l'environnement remplace encore. Tous les réglages, et les profils, sont dans le chapitre
[Réglages, profils et déploiement](settings.md).

## 12. Un test

`apptest.Start(App)` fait tourner l'app en mémoire, sur une base à elle : pas de serveur, pas de port. Ses clients
appellent les endpoints par leurs contrats : `t.Anyone()` est un visiteur, `t.SignUp(...)` un nouveau compte. Une route
écrite par une étiquette n'a pas de nom dans le code : `route("GET /hello")` prend son contrat dans `App.Endpoints`,
par sa méthode et son chemin. Un test
est une fonction dont le nom commence par `is` et une majuscule, qui rend `true`, dans un fichier dont le nom finit par
`.test.ce`. Celui-ci est à côté de l'app, dans son package, et voit ses noms :

```cesia norun
(* src/hello/hello.test.ce *)
use deps/www-celestial/centauri/src/apptest
use std/list

(* The contract of a route that a label declared, by its name. *)
route(name) = list.FindFirst(x -> x.Name == name, App.Endpoints)

isHelloSaid() = apptest.Start(App)?.Anyone().Call(route("GET /hello"))?.Text == "Hello!"

defn isContactKept()
  t = apptest.Start(App)?
  ana = t.SignUp({Email: "ana@example.com", Password: "correct horse 12", Name: "Ana"})?
  made = ana.Call(route("POST /contacts"), {Name: "Zoé", Email: "zoe@example.com"})?
  ana.Call(route("GET /contacts/:id"), {id: made.Id})?.Name == "Zoé" and ana.Call(route("POST /contacts"), {Name: "", Email: "zoe"}).Error.Status == 422
end

isIsolated() = apptest.Isolated(App)?
```

```text
$ cesia test
3 passed, 0 failed
```

`c.Call(endpoint, x)` rend un `Ok` de la réponse, ou un `Err` de son `Status`, son `Message` et ses `Fields` ; les
paramètres du chemin sont pris dans `x` par leurs noms. `apptest.Isolated(App)` appelle chaque endpoint de l'app comme
l'utilisateur d'une équipe avec les ids des choses d'une autre, et échoue si une réponse les montre.
`examples/hello/tests/answers.test.ce` vérifie de la même façon chaque réponse de cette page.

## 13. Un contrat partagé avec une page

Une étiquette garde l'endpoint d'une route à côté de son handler. Quand une page de Ceres, un autre programme Cesia ou
un test appelle la route par son contrat, l'endpoint est une valeur dans un package à lui, qu'ils `use` aussi, et
l'étiquette au-dessus du handler est `@Serve` avec elle :

```cesia norun
(* src/hello/endpoints/endpoints.ce: the contract, which the pages read too *)
use deps/www-celestial/centauri/src/api
use std/check

Shout = api.Get("/shout/:word", out = check.Record({Text: check.Text()}), role = api.Public)
```

```cesia norun hide=code
(* For the check of this page: the package src/hello/endpoints, as e, unknown here. *)
e = {Shout: Shout}
```

```cesia norun
(* src/hello/hello.ce, beside use src/hello/endpoints as e *)
use std/text

@Serve(e.Shout)
shout(r) = {Text: text.Upper(r.Params.word)}
```

`api.Get` prend les options de `@Get`, écrites en minuscules. Le module prend cette route comme les autres : son
`from` nomme le package du handler, pas celui du contrat.

```text
$ curl -s localhost:8080/shout/hey
{"Text":"HEY"}
```

Un test l'appelle par sa valeur, comme une page : `t.Anyone().Call(e.Shout, {word: "hey"})`. Écrite sans étiquette,
la même route est `app.Serve(e.Shout, shout)` dans le `serve = [...]` du module.

## 14. Rapide et scalable

Ce dont une app est faite ne coûte rien à chaque requête : ses réglages, ses étiquettes et ses services sont lus une
fois, au démarrage, et une requête va de la table des routes droit à son handler. Quand l'app grandit :

- **Chaque cœur** : `cesia run --workers 4` sert le port avec 4 processus ([Réglages](settings.md#4-en-production)).
- **Plusieurs serveurs** sur une base, avec le même `APP_SECRET` ; `APP_LIMITS=database` compte les limites pour tous
  ([S'inscrire et se connecter](sign-up.md#des-limites-partagées-par-les-serveurs)), et chaque écriture atteint chaque
  écran en direct ([En direct](live.md#2-pas-de-broker--les-écritures-sont-les-événements)).
- **Des lectures tout près** : sur la machine de Cepheus elles sont servies dans la mémoire de l'app elle-même, et
  `?read=follower` dans l'URL d'un cluster les sert au membre qui répond le premier
  ([Cepheus](https://www-celestial.github.io/cepheus/server.html#local-reads-g15)).
- **Des pages par un curseur** : `api.Page` lit une page après son curseur, quelle que soit la taille de la table
  ([Votre première API](first-api.md#5-une-liste-par-pages)).
- **Le travail après la réponse** : un job de fond tourne hors de la requête, dans chaque processus ([Le rapport de
  chaque nuit](nightly-report.md)).
- **Des fichiers depuis la mémoire**, avec leur `ETag` et leur forme brotli
  ([Fronts](fronts.md#1-une-app-quatre-fronts)) ; des images que chaque cache garde ([Une photo de
  profil](photos.md#4-ses-adresses)).
- **Des sessions gardées** par chaque processus pendant `APP_SESSION_CACHE` secondes ([S'inscrire et se
  connecter](sign-up.md#3-les-sessions)).
- **HTTP/3** : `APP_HTTP3=on`, les mêmes routes sur QUIC ([Quand la connexion
  tombe](connection.md#9-ce-que-quic-ajoute-et-quand-on-revient-à-tcp)).
- **Où va le temps** : le temps de chaque requête dans sa ligne du log, `/metrics`, et les traces avec `APP_OTEL=on`
  ([Télémétrie](telemetry.md)).

## La suite

Les tutoriels font les vraies tâches d'une vraie app, les factures d'un cabinet, une tâche par chapitre :

- [Votre première API](first-api.md) : les contrats, les formes, les pages de résultats, les droits par rôle et par
  équipe.
- [S'inscrire et se connecter](sign-up.md) : les comptes, leurs sessions, leurs défenses.
- [Des tests sans serveur ni Docker](testing.md) et [Réglages, profils et déploiement](settings.md).
- [Services, routes et commandes par annotation](services.md) : chaque étiquette, les services qu'un handler reçoit par
  les noms de ses paramètres, et les commandes du programme.
- [Tous les chapitres](index.md).
