# Bases de données

La tâche : faire tourner les factures sur la base que le cabinet a déjà, PostgreSQL, MySQL ou MariaDB, ou sur un seul
fichier avec SQLite, au lieu de Cepheus ; régler l'app dans un navigateur à son premier lancement ; plus tard, déplacer
toutes ses données vers une autre base sans rien perdre. Le code est `src/app/data` (l'API des données et son SQL),
`src/app/setup.ce` (la page d'installation) et `src/app/settings.ce` (le fichier de réglages).

Ce qu'elle utilise : une seule URL, `APP_DATABASE_URL` ; le package `data`, dont les appels sont ceux de Cepheus ; une
table par kind ; la page d'installation et son code à usage unique ; `data.Move`.

## 1. Une seule URL

La base est un réglage, `DatabaseUrl`, lu dans `APP_DATABASE_URL` (ou dans le fichier de réglages, partie 5). Son
schéma (le début de l'URL) choisit le moteur :

| URL | Moteur |
|---|---|
| `cepheus://localhost:7400/app` | Cepheus, comme avant (`APP_CEPHEUS_URL` marche toujours, avec son token) |
| `postgres://app:secret@localhost:5432/app` | PostgreSQL (`postgresql://` aussi) |
| `mysql://app:secret@localhost:3306/app` | MySQL, ou MariaDB (`mariadb://` aussi) |
| `sqlite:app.db` | SQLite, un fichier à côté de l'app |
| aucune, en dev | un fork de Cepheus en mémoire, qui ne garde rien |

```text
$ APP_DATABASE_URL=sqlite:invoices.db cesia do serve
{"level":"info","message":"ready","App":"invoices","Profile":"dev","Port":8080}
```

Au démarrage, l'app crée les tables des kinds qui manquent à la base et ajoute les colonnes des nouveaux champs : un
nouveau champ ne demande pas de migration, comme sur Cepheus. Un champ qui a changé de type arrête le démarrage, et le
nomme : ce changement-là est une migration de l'app, `app.Retype`, comme un renommage et un retrait
([Changer le schéma sans arrêt](schema.md)). En SQL, les octets des fichiers vont là où `FilesUrl` le dit :
`file:files` par défaut (un dossier à côté de l'app), ou
`s3://KEY:SECRET@bucket/prefix?region=eu-west-3` (AWS, ou tout serveur de l'API de S3 avec `&endpoint=https://...`).

Spring Boot fait de même avec `spring.datasource.url` et le `ddl-auto=update` de Hibernate ; ici il n'y a rien d'autre
à régler, et aucun driver (pilote) à ajouter.

## 2. L'API des données

Chaque module de Centauri et chaque app lit et écrit à travers le package `data`, dont les appels sont ceux de
Cepheus, avec les mêmes noms, arguments et réponses : `Kind`, `Insert`, `Get`, `Update`, `Write` avec `Add`, `Retract`,
`Expect` et `Incr`, `Find`, `Watch`, `Delete`, `Put` et `Read`. Une app y passe par sa ligne `use` et son préfixe :

```text
before:  use deps/www-celestial/cepheus/cesia/cepheus      cepheus.Find(2, (c, n) -> ..., r.Db)
after:   use deps/www-celestial/centauri/src/app/data      data.Find(2, (c, n) -> ..., r.Db)
```

Sur Cepheus, chaque appel est celui de Cepheus : une app qui garde ses appels `cepheus.*` continue de marcher sur
Cepheus, sans changement. En SQL, la même question devient un seul `SELECT` :

```cesia norun
use deps/www-celestial/centauri/src/app/data
use std/result
Client = data.Kind("client", {Name: data.Text(), City: data.Text(), Tags: data.Text(many = true)})
Invoice = data.Kind("invoice", {Client: data.Link(to = "client"), Total: data.Money(2)})
db = data.Open("sqlite::memory:", [Client, Invoice])!
ada = data.Insert(Client, {Name: "Ada", City: "Lyon", Tags: ["vip"]}, db)!
data.Insert(Invoice, {Client: ada, Total: 120.5}, db)!
data.Insert(Invoice, {Client: ada, Total: 80}, db)!
data.Find(3, (i, c, t) -> {Where: [[i, Invoice.Client, c], [i, Invoice.Total, t]], Give: {Client: c, Sum: data.Sum(t), N: data.Count()}}, db) --> result.Ok([{Client: ada, Sum: 200.5, N: 2}])
data.Get(Client, ada, db)!.Tags --> ["vip"]
data.Delete(Client, ada, db) then result.IsErr() --> true
```

La dernière ligne est refusée, comme Cepheus la refuse : des factures pointent vers le client (`to = "client"`). Un
groupe de `Write` est une seule transaction ; `Expect` y est vérifié ; un champ unique est un index unique ; les erreurs
ont le même `Code` (`unique`, `conflict`, `invalid`, `missing`...), avec le `Kind` `"data"` au lieu de `"cepheus"`, et
donnent les mêmes statuts (409 pour un conflit).

## 3. Ce que donne chaque moteur

| | Cepheus | PostgreSQL | MySQL, MariaDB | SQLite |
|---|---|---|---|---|
| groupes d'écritures, `Expect`, unique, liens | oui | une transaction | une transaction | une transaction |
| `Find` : motifs, `Optional`, `Not`, `Or`, agrégats, `Sort`, `After`, `Limit` | oui | un `SELECT` | un `SELECT` | un `SELECT` |
| `Watch` | poussé par le serveur | ce processus tout de suite, les autres en moins d'une seconde | pareil | pareil |
| `Fork`, la base d'un GET en dev | en mémoire | une transaction annulée | pareil | pareil |
| historique | celui de Cepheus | une table d'audit par kind, `data.History` | pareil | pareil |
| règles, `Rule` et `Never` | dérivées à l'écriture | redemandées après chaque groupe | pareil | pareil |
| fichiers, `Put` et `Read` | son coffre (vault) | un dossier ou S3, scellés avec la clé du propriétaire | pareil | pareil |
| recherche plein texte, `Match` ([Recherche](search.md)) | BM25F, son plugin `cepheus_search` | `tsvector`, index GIN | `FULLTEXT` | FTS5, BM25 |
| OWL (`Same`), SPARQL | oui | non | non | non |
| `data.Transaction`, `data.Sql` | non | oui | oui | oui |

Ce qu'un moteur ne sait pas faire est un `Err` de `Code` `"unavailable"` qui dit pourquoi, jamais une différence
silencieuse. La table d'audit d'un kind, `invoice__history`, garde chaque changement d'une chose comme
django-simple-history le garde : les champs après le changement, le groupe, quand, par qui et pourquoi. `Erase` détruit
la clé d'un propriétaire : aucun fichier scellé avec elle ne peut plus être lu, ni du dossier, ni du bucket, ni d'une
de leurs copies. `Erase(id, db, kind = K)` efface une chose, le droit à l'oubli : sur Cepheus ses faits quittent le
journal, les runs et la copie d'une réplique à la compaction suivante ; en SQL sa ligne est supprimée comme `Delete`
la supprime, avec les choses qu'un `cascade` emporte, et leurs lignes de la table d'audit d'avant partent dans la même
transaction (la ligne de l'effacement reste, ses champs vides : qui, quand et pourquoi), la clé de chacune qui possède
des fichiers détruite. La fin d'un compte s'en sert ([s'inscrire et se connecter](sign-up.md#8-le-compte-de-chacun)). Les règles en SQL sont justes, et plus lentes que sur Cepheus à mesure que la base grandit : chaque
groupe redemande chaque règle.

Chaque kind est une table, `client`, ses champs des colonnes en minuscules avec `_` (`paid_at`), un champ à plusieurs
valeurs une table à lui (`client__tags`), une date en millisecondes, l'argent en centimes (son échelle) : les tables
sont assez simples pour un rapport en SQL, avec `data.Sql(db)` et `std/sql`.

## 4. Les tests sur chaque moteur

`apptest.Start` fait tourner une app sur un fork de Cepheus en mémoire, comme avant ; avec
`settings = {DatabaseUrl: "sqlite"}` (ou une URL `postgres://`, `mysql://`), sur une base à lui. Toute la suite de
Centauri tourne sur chacun :

```sh
tools/suite-on.sh sqlite
tools/suite-on.sh postgres://postgres@127.0.0.1:5432/postgres --allow net=127.0.0.1:5432
tools/suite-on.sh mysql://root:secret@127.0.0.1:3306/mysql --allow net=127.0.0.1:3306
```

Les tests d'une app tournent de la même façon dans son dossier, avec `deps/www-celestial/centauri/tools/suite-on.sh`.
Chaque test sur PostgreSQL ou MySQL crée un schéma, ou une base, à lui : `t`, la seconde où il a été créé, `_` et 8
chiffres hexadécimaux ; ses tables y restent après la série, à supprimer.

## 5. Le premier lancement

En production, avec `APP_SETTINGS_FILE` et sans base, l'app ne s'arrête pas : elle sert sa page d'installation, et
affiche l'adresse avec un code, une seule fois, comme Jupyter affiche son token :

```text
$ APP_PROFILE=prod APP_SETTINGS_FILE=/var/lib/invoices/settings.ce cesia do serve
centauri: the first launch. Open the setup page, which writes /var/lib/invoices/settings.ce:

    http://127.0.0.1:8080/setup?code=5d0c2e7b19a4f3c86e21b0d9a7f4c3e1
```

La page, comme la page d'installation de Gitea, demande la base (avec un bouton qui teste la connexion et crée ses
tables), le premier administrateur (son e-mail et son mot de passe), le nom du site, son adresse publique et sa langue.
Sans le code, ou avec un mauvais, elle répond 403 ; après 20 mauvais codes elle n'en prend plus aucun. Une fois
envoyée, elle écrit le fichier, avec un nouveau `Secret`, et l'app démarre dessus. `APP_SETUP=on` remontre la page.

Le fichier est la seule source des réglages à côté de l'environnement, qui passe avant lui : un conteneur ou un script
écrit le même fichier, ou les mêmes variables, et n'a jamais besoin de la page.

```text
(* The settings of this app, written by its setup page. APP_ and a name in capitals, in the environment,
   overrides a line: APP_DATABASE_URL overrides DatabaseUrl. Keep this file to its owner: it holds secrets. *)
DatabaseUrl = "postgres://invoices:secret@db/invoices"
Langs = "fr"
Origin = "https://invoices.example.com"
Secret = "9f3c..."
SiteName = "Cabinet Martin"
```

La tâche qui sert l'app a besoin du droit de le lire et, pour la page, de l'écrire : `read=settings.ce` et
`write=settings.ce` dans son `allow`, ou le dossier qui le contient.

## 6. Déplacer toutes les données

Depuis les pages d'admin, Réglages, Base de données : l'URL d'une base vide de n'importe quel moteur, et Déplacer
toutes les données. Ou, pour une grosse base, l'app arrêtée :

```sh
APP_MOVE_TO=postgres://invoices@db/invoices cesia do move
```

Chaque chose est lue et écrite à travers `data.Move`, comme le `dumpdata` puis `loaddata` de Django : ses champs, puis
ses fichiers (lus, puis scellés de nouveau avec les clés de la nouvelle base), puis ses liens. En SQL, les choses gardent
leurs ids ; sur Cepheus elles en reçoivent de nouveaux et les liens suivent. Le fichier de réglages nomme ensuite la
nouvelle base, que l'app utilise à son prochain démarrage. L'historique reste dans l'ancienne base.

## 7. D'où ça vient

Le côté SQL suit les backends de Django (`django/db/backends`, BSD) pour les types et le schéma créé au démarrage, les
dialectes de SQLAlchemy (MIT) pour la façon de citer les noms dans chaque base, les adaptateurs d'Ecto (Apache-2.0) pour
une écriture en une seule transaction, et Mentat de Mozilla (Apache-2.0) pour le Datalog traduit en SQL ; les tables
d'audit sont celles de django-simple-history (BSD) ; la page d'installation est celle de Gitea (MIT), et son code le
token de Jupyter (BSD) ; le déplacement est `manage.py dumpdata` et `loaddata`. La recherche plein texte est celle de
chaque base : le chapitre 12 de PostgreSQL, le `FULLTEXT` de MySQL, le FTS5 de SQLite, et sur Cepheus la sienne (BM25F) ; les
requêtes vers S3 sont
signées par la Signature Version 4 d'AWS.
