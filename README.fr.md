# Centauri

Centauri est un framework backend pour [Cesia](https://github.com/www-celestial/cesia-lang). On décrit chaque endpoint
une fois, on écrit une simple fonction qui y répond, et l'on a des comptes, des rôles, des tenants (les clients de la
plateforme, chacun avec ses données), une administration et des tests qui font tourner toute l'app en mémoire. Ses
données vivent dans [Cepheus](https://github.com/www-celestial/cepheus).

**Documentation en français : https://www-celestial.github.io/centauri/fr/** (en anglais : https://www-celestial.github.io/centauri/)

## Installation

Centauri est un package de Cesia. Dans un projet créé par `cesia new`, une commande l'ajoute, et Cepheus avec lui :

```bash
cesia pkg add github.com/www-celestial/centauri@v0.5.0 src/app src/api src/auth src/apptest
```

Il lui faut Cesia 1.3 ou plus récent.

## Une première app

Une petite API de notes : chaque utilisateur s'inscrit, écrit des notes et les liste. Deux fichiers.

```cesia norun
(* src/notes/notes.ce: the kind, its routes, the app *)
use deps/www-celestial/centauri/src/api
use deps/www-celestial/centauri/src/app {Get, Post}
use deps/www-celestial/centauri/src/app/data
use deps/www-celestial/centauri/src/auth
use std/check

Kind = app.Kind("note", {Tenant: data.Link(), Text: data.Text()})
Note = check.Record({Id: check.Id(), Text: check.Text()})

@Post("/notes", Body = check.Record({Text: check.Text(1, 500)}), Out = Note, Role = "member")
defn add(r, x)
  made = data.Insert(Kind, {Tenant: r.User.Tenant, Text: x.Text}, r.Db, by = r.User.Id, why = r.Why)?
  app.Own(Kind, made, r)
end

@Get("/notes", Out = api.Page(Note, 20), Role = "member")
list(r) = data.Find(2, (n, t) -> {Where: [[n, Kind.Tenant, r.User.Tenant], [n, Kind.Text, t]], Give: {Id: n, Text: t}, Sort: [n], Limit: r.Limit, After: r.After}, r.Db)

App = app.Of([auth.Module(), app.Module("notes", kinds = [Kind], from = ["src/notes"])], defaults = {Tenancy: "single"})
```

```cesia norun
(* src/main.ce *)
use deps/www-celestial/centauri/src/app
use src/notes

app.Run(notes.App)
```

Chaque route est une étiquette au-dessus de la fonction qui lui répond : `@Post` et `@Get` disent la méthode, le
chemin, la forme de ce qui entre (`Body`) et de ce qui sort (`Out`), et le rôle. `from = ["src/notes"]` donne au
module les routes étiquetées dans ce package : aucune liste à tenir.

Cette app est [`examples/notes`](https://github.com/www-celestial/centauri/tree/main/examples/notes). Depuis un clone
de ce dépôt, lancez-la avec sa base en mémoire :

```bash
cd examples/notes
cesia pkg install
cesia do serve
```

et parlez-lui depuis un autre terminal :

```bash
curl -c jar -H 'Content-Type: application/json' -H 'Origin: http://localhost:8080' \
  -d '{"Email": "ana@example.com", "Password": "correct horse 12", "Name": "Ana"}' localhost:8080/auth/signup
curl -b jar -H 'Content-Type: application/json' -H 'Origin: http://localhost:8080' \
  -d '{"Text": "Buy milk"}' localhost:8080/notes
curl -b jar localhost:8080/notes
```

La dernière répond `{"Rows":[{"Id":65542,"Text":"Buy milk"}]}`. Une note vide reçoit un `422` qui nomme le champ, une
requête sans session un `401`, et chaque note est écrite avec qui l'a écrite et pourquoi. `cesia test` lance les tests
de l'exemple, qui font la même chose en mémoire, sans serveur.

## Comment il s'insère

Centauri est une pièce d'une petite famille qui marche ensemble. [Cesia](https://www-celestial.github.io/cesia-lang/)
est le langage ; [Cepheus](https://www-celestial.github.io/cepheus/) est la base où votre app garde ses données ;
Centauri est le framework web au-dessus ; [Ceres](https://www-celestial.github.io/ceres/) dessine les pages, dans une
fenêtre ou dans le navigateur, et les pages d'administration de Centauri sont faites avec lui. Vous pouvez écrire le
tout dans [Cemacs](https://www-celestial.github.io/cemacs/), et tester vos pages dans Firefox avec
[Ceti](https://www-celestial.github.io/ceti/).

## Pour aller plus loin

Commencez par [Les bases](docs/fr/book/basics.md) : une route, une étiquette au-dessus de son handler, ses paramètres,
un corps vérifié par une forme, les erreurs, les comptes, la base de données, un rôle, une page, les réglages et un
test, chacun en quelques lignes avec ce qu'il répond. Puis le livre suit une vraie app, les factures d'un cabinet, une
tâche par chapitre :

- [Votre première API](docs/fr/book/first-api.md) : les contrats, les vérifications, les pages de résultats, les droits
  par rôle et par tenant.
- [S'inscrire et se connecter](docs/fr/book/sign-up.md), puis [les passkeys et la double authentification](docs/fr/book/passkeys.md)
  et [la connexion avec Google](docs/fr/book/google.md).
- [Des tests sans serveur](docs/fr/book/testing.md) et [les réglages et le déploiement](docs/fr/book/settings.md).
- [Les pages d'administration](docs/fr/book/admin.md), [les pages en direct](docs/fr/book/live.md),
  [les tâches de fond](docs/fr/book/nightly-report.md), [la recherche](docs/fr/book/search.md), et
  [tous les chapitres](docs/fr/book/index.md).

Centauri est jeune : avant la 1.0, son API peut encore changer avec ce qu'apprennent les vraies apps. Licence MIT.
