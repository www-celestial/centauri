# Databases

The task: run the invoices on the database the office already has, PostgreSQL, MySQL or MariaDB, or on one file with
SQLite, instead of Cepheus; set the app up in a browser at its first launch; later, move all its data to another
database without losing a thing. The code is `src/app/data` (the data API and its SQL), `src/app/setup.ce` (the setup
page) and `src/app/settings.ce` (the file of settings).

What it uses: one URL, `APP_DATABASE_URL`; the package `data`, whose calls are Cepheus's; a table a kind; the setup
page and its one-time code; `data.Move`.

## 1. One URL

The database is a setting, `DatabaseUrl`, read from `APP_DATABASE_URL` (or from the file of settings, part 5). Its
scheme chooses the backend:

| URL | Backend |
|---|---|
| `cepheus://localhost:7400/app` | Cepheus, as before (`APP_CEPHEUS_URL` still works, and its token) |
| `postgres://app:secret@localhost:5432/app` | PostgreSQL (`postgresql://` too) |
| `mysql://app:secret@localhost:3306/app` | MySQL, or MariaDB (`mariadb://` too) |
| `sqlite:app.db` | SQLite, a file beside the app |
| none, in dev | a fork of Cepheus in memory, which keeps nothing |

```text
$ APP_DATABASE_URL=sqlite:invoices.db cesia do serve
{"level":"info","message":"ready","App":"invoices","Profile":"dev","Port":8080}
```

At the start, the app makes the tables of the kinds the database lacks and adds the columns of new fields: a new field
needs no migration, as on Cepheus. A field that changed its type stops the start, and names it: that change is a
migration of the app, `app.Retype`, as a rename and a drop are ([Change the schema without a stop](schema.md)). On SQL, the bytes of files go where `FilesUrl`
says: `file:files` by default (a folder beside the app), or `s3://KEY:SECRET@bucket/prefix?region=eu-west-3` (AWS, or
any server of S3's API with `&endpoint=https://...`).

Spring Boot does the same with `spring.datasource.url` and Hibernate's `ddl-auto=update`; here there is nothing else to
set, and no driver to add.

## 2. The data API

Every module of Centauri and every app reads and writes through the package `data`, whose calls are Cepheus's, with
the same names, arguments and answers: `Kind`, `Insert`, `Get`, `Update`, `Write` with `Add`, `Retract`, `Expect` and
`Incr`, `Find`, `Watch`, `Delete`, `Put` and `Read`. An app moves to it by its `use` line and its prefix:

```text
before:  use deps/www-celestial/cepheus/cesia/cepheus      cepheus.Find(2, (c, n) -> ..., r.Db)
after:   use deps/www-celestial/centauri/src/app/data      data.Find(2, (c, n) -> ..., r.Db)
```

On Cepheus, each call is Cepheus's own: an app that keeps calling `cepheus.*` keeps working on Cepheus, unchanged. On
SQL, the same question is compiled to one `SELECT`:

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

The last line is refused, as Cepheus refuses it: invoices link to the client (`to = "client"`). A group of `Write` is
one transaction; `Expect` is checked inside it; a unique field is a unique index; the errors have the same `Code`
(`unique`, `conflict`, `invalid`, `missing`...), with `Kind` `"data"` instead of `"cepheus"`, and give the same
statuses (409 for a conflict).

## 3. What each backend gives

| | Cepheus | PostgreSQL | MySQL, MariaDB | SQLite |
|---|---|---|---|---|
| groups of writes, `Expect`, unique, links | yes | one transaction | one transaction | one transaction |
| `Find`: patterns, `Optional`, `Not`, `Or`, aggregates, `Sort`, `After`, `Limit` | yes | one `SELECT` | one `SELECT` | one `SELECT` |
| `Watch` | pushed by the server | this process at once, others within a second | the same | the same |
| `Fork`, the database of a GET in dev | in memory | a transaction rolled back | the same | the same |
| history | Cepheus's | an audit table a kind, `data.History` | the same | the same |
| rules, `Rule` and `Never` | derived as it writes | asked again after each group | the same | the same |
| files, `Put` and `Read` | its vault | a folder or S3, sealed with the owner's key | the same | the same |
| full-text search, `Match` ([Search](search.md)) | BM25F, its plugin `cepheus_search` | `tsvector`, GIN index | `FULLTEXT` | FTS5, BM25 |
| OWL (`Same`), SPARQL | yes | no | no | no |
| `data.Transaction`, `data.Sql` | no | yes | yes | yes |

What a backend can't do is an `Err` of `Code` `"unavailable"` that says why, never a silent difference. The audit
table of a kind, `invoice__history`, keeps each change of a thing as django-simple-history keeps it: the fields after
it, the group, when, by whom and why. `Erase` destroys the key of an owner: no file sealed with it can be read again,
from the folder, the bucket or a copy of them. `Erase(id, db, kind = K)` erases a thing, the right to be forgotten: on
Cepheus its facts leave the journal, the runs and a replica's copy at the next compaction; on SQL its row is deleted as
`Delete` deletes it, with the things a `cascade` takes, and their rows of the audit table before it go in the same
transaction (the row of the erasure stays, its fields empty: who, when and why), the key of each that owns files
destroyed. The end of an account uses it ([sign up and sign in](sign-up.md#8-the-users-own-account)). Rules on SQL are right, and slower than on Cepheus as the database grows:
each group asks every rule again.

Each kind is a table, `client`, its fields columns in small letters with `_` (`paid_at`), a field of many values a table
of its own (`client__tags`), a date in milliseconds, money in cents (its scale): the tables are plain enough for a
report in SQL, with `data.Sql(db)` and `std/sql`.

## 4. Tests on each backend

`apptest.Start` runs an app on a fork of Cepheus in memory, as before; with `settings = {DatabaseUrl: "sqlite"}` (or a
`postgres://`, `mysql://` URL), on a database of the test's own. The whole suite of Centauri runs on each:

```sh
tools/suite-on.sh sqlite
tools/suite-on.sh postgres://postgres@127.0.0.1:5432/postgres --allow net=127.0.0.1:5432
tools/suite-on.sh mysql://root:secret@127.0.0.1:3306/mysql --allow net=127.0.0.1:3306
```

An app's tests run the same way in the app's folder, with `deps/www-celestial/centauri/tools/suite-on.sh`. Each test
on PostgreSQL or MySQL makes a schema, or a database, of its own, `t`, the second it was made, `_` and 8 hexadecimal
digits; the tables stay there after the run, to drop.

## 5. The first launch

In production, with `APP_SETTINGS_FILE` and no database, the app doesn't stop: it serves its setup page, and prints the
address with a code, once, as Jupyter prints its token:

```text
$ APP_PROFILE=prod APP_SETTINGS_FILE=/var/lib/invoices/settings.ce cesia do serve
centauri: the first launch. Open the setup page, which writes /var/lib/invoices/settings.ce:

    http://127.0.0.1:8080/setup?code=5d0c2e7b19a4f3c86e21b0d9a7f4c3e1
```

The page, as Gitea's install page, asks for the database (with a button that tests the connection and makes its
tables), the first administrator (his e-mail and password), the name of the site, its public address and its
language. Without the code, or with a wrong one, it answers 403; after 20 wrong codes it takes none. Once sent, it
writes the file, with a new `Secret`, and the app starts on it. `APP_SETUP=on` shows the page again.

The file is the one source of the settings beside the environment, which overrides it: a container or a script writes
the same file, or the same variables, and never needs the page.

```text
(* The settings of this app, written by its setup page. APP_ and a name in capitals, in the environment,
   overrides a line: APP_DATABASE_URL overrides DatabaseUrl. Keep this file to its owner: it holds secrets. *)
DatabaseUrl = "postgres://invoices:secret@db/invoices"
Langs = "fr"
Origin = "https://invoices.example.com"
Secret = "9f3c..."
SiteName = "Cabinet Martin"
```

The task that serves needs the right to read it and, for the page, to write it: `read=settings.ce` and
`write=settings.ce` in its `allow`, or the folder that holds it.

## 6. Move all the data

From the admin pages, Settings, Database: the URL of an empty database of any backend, and Move all the data. Or, for a
large one, the app stopped:

```sh
APP_MOVE_TO=postgres://invoices@db/invoices cesia do move
```

Each thing is read and written through `data.Move`, as Django's `dumpdata` then `loaddata`: its fields, then its files
(read, then sealed again with the keys of the new database), then its links. On SQL, the things keep their ids; on
Cepheus they get new ones and the links follow. The file of settings then names the new database, which the app uses
from its next start. The history stays with the old database.

## 7. Where it comes from

The SQL side follows Django's backends (`django/db/backends`, BSD) for the types and the schema made at the start,
SQLAlchemy's dialects (MIT) for the quoting of each database, Ecto's adapters (Apache-2.0) for a write as one
transaction, and Mozilla's Mentat (Apache-2.0) for Datalog compiled to SQL; the audit tables are those of
django-simple-history (BSD); the setup page is Gitea's install page (MIT), and its code Jupyter's token (BSD); the move
is `manage.py dumpdata` and `loaddata`. The full-text search is each database's own: PostgreSQL's chapter 12, MySQL's
`FULLTEXT`, SQLite's FTS5, and on Cepheus its own (BM25F); S3's requests are signed by AWS's Signature Version 4.
