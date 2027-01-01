# Basics

The simplest things, one at a time: a project, a route, its parameters, a body checked by a shape, errors, accounts,
the database, a role, a page, settings and a test, then a contract shared with a page, and what keeps an app fast as it
grows. Each route is a label above the function that answers it. Each section adds a few lines to one small app and
shows what it answers, as curl prints it. The whole app is
[`examples/hello`](https://github.com/www-celestial/centauri/tree/main/examples/hello), and its tests check every answer
of this page.

## 1. A new project

Centauri is a package of Cesia. Make a project, then add Centauri to it; Cepheus, the database, comes with it:

```text
$ cesia new hello
std/ holds the libraries of Cesia 1.3.3.
Created hello. Run it: cd hello && cesia do run
$ cd hello
$ cesia pkg add github.com/www-celestial/centauri@v0.7.0 src/app src/api src/auth src/apptest
deps/www-celestial/centauri: v0.7.0, src/api, src/app, src/app/data, src/apptest, src/auth, src/i18n, src/jobs, src/mail.
deps/www-celestial/cepheus: v0.2.0, cesia/cepheus, its engine, its plugin cepheus_search, its plugin cepheus_dl, its plugin cepheus_formula.
```

A program of Cesia gets only the permissions it is given. In `cesia.toml`, replace the task `run` that `cesia new`
wrote with a task `serve`, and say what the tests may use:

```toml norun
[tasks.serve]
file = "src/main.ce"
allow = ["native=cepheus", "ffi=sodium", "env", "net"]

[test]
allow = ["native=cepheus", "ffi=sodium"]
```

`native=cepheus` runs the engine of Cepheus, `ffi=sodium` hashes the passwords, `env` reads the settings and `net`
serves.

## 2. The smallest app

An app is a list of modules; a module serves routes; a route is an endpoint and the function that answers it. The
label `@Get` on the line above a function makes it a route: here `GET /hello`, for anyone (`Role = api.Public`), whose
answer is a record with a text (`Out`):

```cesia norun
(* src/hello/hello.ce *)
use deps/www-celestial/centauri/src/api
use deps/www-celestial/centauri/src/app {Delete, Get, Post, Serve}
use std/check

@Get("/hello", Out = check.Record({Text: check.Text()}), Role = api.Public)
hello(r) = {Text: "Hello!"}

App = app.Of([app.Module("hello", from = ["src/hello"])], name = "hello")
```

`{Delete, Get, Post, Serve}` after the `use` of `app` brings its labels, beside `app.` itself: `@Get` here, the
others further down. `from = ["src/hello"]` gives the module
every route labelled in the package `src/hello`, the path as a `use` names it: no list of routes to keep. A path
written wrong stops the start, on its line: `src/helo is no package of this program (did you mean src/hello?)`.

The program that serves it, `src/main.ce`:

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

From another terminal:

```text
$ curl -s localhost:8080/hello
{"Text":"Hello!"}
```

The handler gets the request `r` and gives a value; Centauri sends it as JSON, through the endpoint's `Out`, so only
the fields `Out` declares leave. After a change of the code, stop the server with Ctrl+C and serve again. `@Post`,
`@Put`, `@Patch` and `@Delete` make the other methods.

## 3. A path parameter

`:name` in the path is a parameter: the handler reads it in `r.Params`, as a text.

```cesia norun
@Get("/hello/:name", Out = check.Record({Text: check.Text()}), Role = api.Public)
helloName(r) = {Text: "Hello, $(r.Params.name)!"}
```

Write it under the first, in the same file, and serve again: the module takes it, and so it takes the route of each
section below. Nothing else changes.

```text
$ curl -s localhost:8080/hello/Ana
{"Text":"Hello, Ana!"}
```

## 4. Query parameters

The parameters after `?` are read through a shape, `Query`: each is checked and turned into its type before the
handler sees it, which gets them as its second argument. A parameter that is optional takes its default.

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

A wrong parameter never reaches the handler: the answer is a `400` that names it.

## 5. A JSON body, checked by a shape

A POST takes its body through a shape too, `Body`. This one says what a contact is, and the handler gives back what
came in:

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

The shape cleaned what came in before the handler saw it: the name trimmed, the e-mail in small letters, and `Admin`,
a field the shape doesn't name, dropped. The first answer is a `201 Created`, as every POST with a body that works.
A wrong body gives a `422` with each wrong field and its message, which a page shows beside the field. The shapes are
those of `std/check`: `check.Text`, `check.Int`, `check.Email`, `check.OneOf`, `check.List`, `check.Record`... Without
`Content-Type: application/json`, the body is read as a form of HTML.

## 6. Status codes and errors

Centauri chooses the status of an answer that works: `200`, `201` for a POST with a body, `204` for an endpoint with no
`Out`. A handler that refuses gives `app.Fail(status, message, fields)`:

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

Every error leaves in the same form, Problem Details (RFC 9457): `status`, `title`, `detail` (the message), `errors`
(the fields), and `instance`, the number of the request, which its line in the log has too. `app.Missing(message)` is
`app.Fail(404, message)`. The ones Centauri gives by itself:

| status | when |
|---|---|
| `400` | a query that its shape refuses |
| `401` | an endpoint for the signed-in, without a session |
| `403` | a role the user doesn't have |
| `404` | no such address, or no such thing |
| `409` | a write that met another, as a value that must be unique |
| `422` | a body that its shape refuses |
| `500` | a bug: in prod the client gets only the number of its request, and the log has the rest |

## 7. Accounts: sign up and sign in

`auth.Module()` serves the accounts: `POST /auth/signup`, `POST /auth/signin`, `POST /auth/signout` and more. Put it
first in the app. Here the app is for one team (`Tenancy: "single"`), whose first account is its owner:

```cesia norun
use deps/www-celestial/centauri/src/auth

@Get("/me", Out = check.Record({Id: check.Id(), Roles: check.List(check.Text())}), Role = "member")
me(r) = {Id: r.User.Id, Roles: r.User.Roles}

App = app.Of([auth.Module(), app.Module("hello", from = ["src/hello"])], name = "hello", defaults = {Tenancy: "single"})
```

`Role = "member"` asks for a session: `r.User` is who asks, his `Id`, his `Tenant` (his team) and his `Roles`. A
sign-up, then a sign-in, each one line; `-c ana` keeps the cookie of the session in a file named `ana`, and `-b ana`
sends it:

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

Ana came first: she is the owner, so an admin and a member too. Bo is a member. A request that changes something
with a session's cookie must say which site it comes from, as a browser does with `Origin`: that is why the curl lines
of a POST or a DELETE send it. A password has 12 characters at least.

## 8. The database

A kind is a sort of thing the database keeps, with its fields. Each contact belongs to a team: its `Tenant`, written
from `r.User.Tenant`, never from the request.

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

The module names its kinds, `app.Module("hello", kinds = [Contact], from = ["src/hello"])`, and the database makes what
it lacks at the start: no migration to write.

- `data.Insert` writes a new thing and gives its id; `by` and `why` keep who wrote it and from which route.
- `app.Own(kind, id, r)` reads a thing of the user's team, with its `Id`: another team's thing, a thing that isn't
  there or an id that is no number all give the same `404`, so nobody learns what exists elsewhere.
- `data.Find` asks a question of 3 variables, here the contact `c`, its name `n` and its e-mail `m`: the contacts of
  the team, sorted by id. With `api.Page`, a list comes by pages of 20; the next page is asked with `?After=`, the
  cursor that the answer gives when there is more.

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

Bo reads Zoé: they are of the same team. Without `APP_DATABASE_URL` the database is in memory, and a restart empties
it: after one, sign up again (the ids may then differ from these). A Cepheus server, PostgreSQL, MySQL, MariaDB or
SQLite keep it (chapter [Databases](databases.md)).

## 9. A route for a role

A route names the role it needs. Only an admin deletes a contact:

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

Centauri checks the role before the handler runs: no session is a `401`, a session without the role a `403`. The roles
of an app are a table, each role with those it includes; Centauri's own is `owner` (an `admin` and a `member` too),
`admin` (a `member` too) and `member`. An app gives its own with `app.Of(..., roles = {...})`, and a role that is no
role of the table stops the start, so a role written wrong never opens a route. The route has no `Out`, so its answer
is a `204 No Content`.

## 10. A page, or static files

`pages = app.Static("public")` in `app.Of` serves the files of the folder `public/` as they are: `/` serves
`index.html`, `/about` serves `about.html`, and a path with no file gets a `404`.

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

The server reads the folder: give it `read=public` in the task `serve`, `allow = ["native=cepheus", "ffi=sodium",
"env", "net", "read=public"]`, and in `[test]` for a test that asks for a page.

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

Centauri adds the tags that a shared link shows, and keeps search engines away until the profile is `prod`. A page
calls the endpoints with `fetch`, from a script in a file of its own: the pages forbid scripts written inside them. The
same app can serve templates, a single-page app or pages of Ceres instead (chapter [Fronts](fronts.md)).

## 11. Settings

Every setting is read once at the start, from the environment: `APP_` and its name, `APP_PORT` for `Port` (8080),
`APP_DATABASE_URL`, `APP_PROFILE` (`dev`, `test` or `prod`)... An app adds its own, each with its shape and its
default, and its handlers read them in `r.Settings`:

```cesia norun
@Get("/welcome", Out = check.Record({Text: check.Text()}), Role = api.Public)
welcome(r) = {Text: r.Settings.Welcome}

App = app.Of([auth.Module(), app.Module("hello", kinds = [Contact], from = ["src/hello"])], name = "hello", defaults = {Tenancy: "single"},
  pages = app.Static("public"), settings = {Welcome: check.Text(1, 200, optional = true, default = "Welcome!")})
```

This is the app as `examples/hello/src/hello/hello.ce` has it: the route of section 13 is there too, and adds nothing
to `App`.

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

A wrong setting stops the start, with every wrong one named. `defaults` changes Centauri's defaults for this app,
which the environment still overrides. Every setting, and the profiles, are in the chapter
[Settings, profiles and deployment](settings.md).

## 12. A test

`apptest.Start(App)` runs the app in memory, on a database of its own: no server, no port. Its clients call the
endpoints by their contracts: `t.Anyone()` is a visitor, `t.SignUp(...)` a new account. A route written as a label has
no name in the code: `route("GET /hello")` takes its contract from `App.Endpoints`, by its method and its path. A test
is a function whose name starts with `is` and a capital, which gives `true`, in a file whose name ends with `.test.ce`.
This one sits beside the app, in its package, and sees its names:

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

`c.Call(endpoint, x)` gives an `Ok` of the answer, or an `Err` of its `Status`, `Message` and `Fields`; the parameters
of the path are taken from `x` by their names. `apptest.Isolated(App)` calls every endpoint of the app as the user of
one team with the ids of another's things, and fails if any answer shows them. `examples/hello/tests/answers.test.ce`
checks every answer of this page the same way.

## 13. A contract shared with a page

A label keeps a route's endpoint beside its handler. When a page of Ceres, another program of Cesia or a test calls
the route by its contract, the endpoint is a value in a package of its own, which they `use` too, and the label above
the handler is `@Serve` with it:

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

`api.Get` takes the options of `@Get`, written in small letters. The module takes this route as the others: its
`from` names the package of the handler, not the contract's.

```text
$ curl -s localhost:8080/shout/hey
{"Text":"HEY"}
```

A test calls it by its value, as a page does: `t.Anyone().Call(e.Shout, {word: "hey"})`. Written without a label,
the same route is `app.Serve(e.Shout, shout)` in the module's `serve = [...]`.

## 14. Fast and scalable

What an app is made of costs nothing at each request: its settings, its labels and its services are read once, at the
start, and a request goes from the table of routes straight to its handler. As the app grows:

- **Every core**: `cesia run --workers 4` serves the port with 4 processes ([Settings](settings.md#4-production)).
- **Several servers** on one database, with the same `APP_SECRET`; `APP_LIMITS=database` counts the limits for all
  ([Sign up and sign in](sign-up.md#limits-shared-by-the-servers)), and each write reaches every live screen
  ([Live](live.md#2-no-broker-the-writes-are-the-events)).
- **Reads close by**: on Cepheus's machine they are served in the app's own memory, and `?read=follower` in the URL of a
  cluster serves them at the member that answers first
  ([Cepheus](https://www-celestial.github.io/cepheus/server.html#local-reads-g15)).
- **Pages by a cursor**: `api.Page` reads one page after its cursor, whatever the size of the table ([Your first
  API](first-api.md#5-a-list-by-pages)).
- **Work after the answer**: a background job runs outside the request, in every process ([The report of each
  night](nightly-report.md)).
- **Files from memory**, with their `ETag` and their brotli form ([Fronts](fronts.md#1-one-app-four-fronts)); images
  that every cache keeps ([A profile photo](photos.md#4-its-addresses)).
- **Sessions kept** by each process for `APP_SESSION_CACHE` seconds ([Sign up and sign in](sign-up.md#3-sessions)).
- **HTTP/3**: `APP_HTTP3=on`, the same routes over QUIC ([When the connection
  drops](connection.md#9-what-quic-adds-and-when-it-falls-back)).
- **Where the time goes**: each request's time in its log line, `/metrics`, and traces with `APP_OTEL=on`
  ([Telemetry](telemetry.md)).

## Next

The tutorials do the real tasks of a real app, the invoices of an office, one task a chapter:

- [Your first API](first-api.md): contracts, shapes, pages of results, the rights by role and by team.
- [Sign up and sign in](sign-up.md): the accounts, their sessions, their defenses.
- [Tests without a server or Docker](testing.md) and [Settings, profiles and deployment](settings.md).
- [Services, routes and commands by annotation](services.md): every label, the services a handler gets by the names
  of its parameters, and the commands of the program.
- [Every chapter](index.md).
