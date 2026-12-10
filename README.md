# Centauri

Centauri is a backend framework for [Cesia](https://github.com/www-celestial/cesia-lang). You describe each endpoint
once, write a plain function that answers it, and you get accounts, roles, tenants, an admin and tests that run the
whole app in memory. Its data lives in [Cepheus](https://github.com/www-celestial/cepheus).

**Documentation: https://www-celestial.github.io/centauri/** (in French: https://www-celestial.github.io/centauri/fr/)

## Install

Centauri is a Cesia package. In a project made with `cesia new`, one command adds it, and Cepheus with it:

```bash
cesia pkg add github.com/www-celestial/centauri@v0.5.1 src/app src/api src/auth src/apptest
```

It needs Cesia 1.3 or later.

## A first app

A small API of notes: each user signs up, writes notes and lists them. Two files.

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

Each route is a label above the function that answers it: `@Post` and `@Get` say the method, the path, the shape of
what comes in (`Body`) and goes out (`Out`), and the role. `from = ["src/notes"]` gives the module the routes labelled
in that package: there is no list to keep.

This app is [`examples/notes`](https://github.com/www-celestial/centauri/tree/main/examples/notes). From a clone of
this repository, start it with its database in memory:

```bash
cd examples/notes
cesia pkg install
cesia do serve
```

and talk to it from another terminal:

```bash
curl -c jar -H 'Content-Type: application/json' -H 'Origin: http://localhost:8080' \
  -d '{"Email": "ana@example.com", "Password": "correct horse 12", "Name": "Ana"}' localhost:8080/auth/signup
curl -b jar -H 'Content-Type: application/json' -H 'Origin: http://localhost:8080' \
  -d '{"Text": "Buy milk"}' localhost:8080/notes
curl -b jar localhost:8080/notes
```

The last one answers `{"Rows":[{"Id":65542,"Text":"Buy milk"}]}`. An empty note gets a `422` that names the field,
a request without a session a `401`, and each note is written with who wrote it and why. `cesia test` runs the
example's tests, which do the same in memory, with no server.

## How it fits

Centauri is one piece of a small family that works together. [Cesia](https://www-celestial.github.io/cesia-lang/) is
the language; [Cepheus](https://www-celestial.github.io/cepheus/) is the database your app keeps its data in;
Centauri is the web framework on top; [Ceres](https://www-celestial.github.io/ceres/) draws the pages, in a window or
in the browser, and Centauri's own admin pages are made with it. You can write all of it in
[Cemacs](https://www-celestial.github.io/cemacs/), and test your pages in Firefox with
[Ceti](https://www-celestial.github.io/ceti/).

## Learn more

Start with [Basics](docs/book/basics.md): a route, a label above its handler, its parameters, a body checked by a shape,
errors, accounts, the database, a role, a page, settings and a test, each in a few lines with what it answers. Then the
book follows one real app, the invoices of an office, one task per chapter:

- [Your first API](docs/book/first-api.md): contracts, checks, pages of results, rights by role and by tenant.
- [Sign up and sign in](docs/book/sign-up.md), then [passkeys and two-factor](docs/book/passkeys.md) and
  [signing in with Google](docs/book/google.md).
- [Tests without a server](docs/book/testing.md) and [settings and deployment](docs/book/settings.md).
- [The admin pages](docs/book/admin.md), [live pages](docs/book/live.md), [background jobs](docs/book/nightly-report.md),
  [search](docs/book/search.md), and [every chapter](docs/book/index.md).

Centauri is young: below 1.0, its API may still change with what real apps teach. MIT licence.
