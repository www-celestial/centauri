# Changelog

## 0.7.0 (2027-01-01)

An app of a single tenant runs without any mail: its owner, its invited people and their new passwords go by codes and links.

### An app of a single tenant without any mail

- New: `auth.Found` gives the code of the first account, the owner's, for a command of the server: with `APP_SIGN_UP=invite`,
  nobody becomes the owner by being the first to come. With `short = true` the code is one that a person types, as
  `7KQ4-M2XT-9FHD`, and twenty wrong ones end it.
- New: the `facts` of `auth.Module` may refuse a sign-up, with `app.Fail`.
- New: `POST /auth/members/:id/reset` gives an admin a code for a new password of a member, and `auth.NewPassword` gives it to a
  command of the server.
- New: `auth.Fresh(r)` asks that the session be a fresh one, for the grave acts of an app's own endpoints.
- New: with `APP_FRESH_FACTORS=on`, making or taking away a passkey, beginning the app of codes and leaving a provider ask a fresh
  session too: one left open for an hour adds no way to sign in. Off, as before, by default.
- New: `auth.NewInvite` makes an invitation for whoever holds its code, without any address known before, and writes with it what
  the app keeps of it; `joined`, of `auth.Module`, gives what the app promised in the group of the sign-up. Two who send a code
  at the same moment: one enters.
- New: `auth.EndAccount(user, r)` ends the account of another person from an endpoint of the app's own.

Nothing to change in an app.

## 0.6.1 (2027-01-01)

### People signed in are counted one by one

- Fixed: every request counted against its address, the ones of people signed in too: an office behind one address shared
  600 requests a minute, and its people met a 429 while each was far from their own limit. A person signed in is now
  counted by `APP_LIMIT_USER` and `APP_LIMIT_TENANT`, and all those behind one address together by ten times
  `APP_LIMIT_IP`, so that many accounts don't lift the limit of an address. The same holds for the keys of programs. `APP_LIMIT_IP`
  stays for the requests that nobody signed, and the limits of sign-in and sign-up don't change. Nothing to change in an app.
- Fixed: `ceres.css`, the style that Centauri makes for a page of Ceres, counted as a request of its address; it is counted
  with the files of the front.

## 0.6.0 (2026-12-30)

It stands on [Cepheus 0.2.0](https://github.com/www-celestial/cepheus/releases/tag/v0.2.0): its engine speaks to a server of 0.1.0 too.

- **A database for each tenant**: `APP_TENANT_DATABASES=own` keeps each tenant in a database of its own, open while it is used.
- **Safer screens and sessions**: a right taken away, a sign-out or another tenant entered reach at once what is open.
- **An endpoint that handles repeats itself**: `idempotent = true` keeps none of its answers in the database for a retry.
- **Files**: uploads cut short go on, sealed under the key of the thing that owns them.

### A page that an endpoint makes itself

- New: `own = true` on `api.Get` says that the answer of the endpoint is what a browser shows, a page or a file: an app whose front is
  Ceres or a single-page app no longer puts its own page at that address. Nothing to change in an app.

### The places of the live screens

- Fixed: tabs that vanished without a word (killed, or their network cut) still counted among the 16 screens of a session for
  `APP_RESUME_TIME`, and kept a new tab out. The 17th now takes the place of the screen silent for longest; it is refused
  only when 16 tabs are really there. A page that comes back in time still finds its screen.

### The first batches of a page's telemetry

- Fixed: two batches of a new view at the same moment both made it, and the second was refused with a 409 and a line in the
  log; it now completes the view of the first.

### What lasts as long as the process survives a bug

- Fixed: a bug in the keeper of a module (`start`), in the dispatcher of the jobs or in a schedule ended it in silence until the
  next start of the app. It is now told in the log, and the work starts again after a second, then more slowly while the bug
  comes back. New: `app.Steady(name, fn)`, for an app's own works of this kind.
- Fixed: a schedule whose slot could not be written, the database being away, waited for the next one; it is tried again each
  minute while its `late` lasts. A dispatcher whose watch of the ready jobs ended makes another one.

### The files of a front have their own limit

- Fixed: the files of a front counted as requests of their address, some ten each time a page opened, so that a few
  people behind one address, or some tabs opened at once, met a 429 for `page.js` and an empty screen. They are now
  counted apart, ten times `APP_LIMIT_IP` a minute for an address. Nothing to change in an app.

### Fuzz within the body that an app reads

- Fixed: `apptest.Fuzz` built the largest value that each shape allows, gigabytes for lists of lists of long texts, and the
  test ran out of memory. No input is larger now than the app's `MaxBody`: a list at its highest has its items at
  their lowest where they don't all fit, and each inner text and list is then tried at its highest by itself. One input is in
  memory at a time. `apptest.Edges` and `apptest.Breaks` take `most`, the bytes of JSON that their values hold in, 1 MB by
  default; `apptest.EdgesOf` gives the same values as functions, made one by one. Nothing to change in an app.
- New: `sent = (t, u, e) -> {Space: u.Tenant}` on `apptest.Fuzz` and `apptest.Isolated` says what a real call of an endpoint
  carries, so that an app which first checks who asks has its handlers tested, and not that check alone.

### A right taken away while a screen opens

- Fixed: a role taken away, a sign-out or an account disabled in the instant a live screen was opening, after its session was
  read and before its guard watched it, left the screen open with its shows until the session's next change or its
  end. The guard now reads the session again once it watches it. It also tries again after 5 seconds when that read
  or the watch fails; it could stay blind for up to an hour. Nothing to change in an app.

### A tab left on another tenant

- Several tabs of a browser share one session: once it enters another tenant, a tab still open on the first one no
  longer acts in the second. The tag a live screen stamps its actions with (`Who`) and the check of a screen that comes
  back count the tenant beside the account: an action asked in one tenant is refused (403) in another, and a screen of
  one is never resumed in the other. An app of a single tenant, or without tenants, keeps the tags it had. In an app of
  several, the actions a page still had waiting while this version was installed are refused once, to be asked again.
- `api.Members`, `api.Invite`, `api.SetRoles` and `api.RemoveMember` take `Space`, the id of the tenant the page is open on, optional: a
  409 (`Code` `tenant`) when the session is in another one, before anything is read or done. Without it, as before.
- What the signed-in user does to his account, or as himself, takes `Who`, the id of the user the page is open for, optional:
  `api.EditProfile` (and `EditProfileOf`), `ChangePassword`, `SetLang`, `SwitchTenant`, `Join`, the four endpoints of the members
  above, and in their query `SignOut` and `SignOutAll`. A 409 (`Code` `user`) when somebody else signed in in the same browser
  meanwhile, before anything is read or done. Without it, as before. No row of Centauri carries these two names where an app could
  send it back: a member's row (`User`) or a tenant's (`Tenant`) sent back is taken as it was.
- `auth.Tenant.Round` counts the changes of the memberships of a tenant and of their roles, for who keeps something made
  of its members.

### An endpoint that handles repeats itself

- `idempotent = true` on `api.Post`, `api.Put`, `api.Patch` and `api.Delete` (`Idempotent = true` on their labels): the
  `Idempotency-Key` of its requests is accepted and ignored, nothing of its answers is kept in the database, and
  `APP_IDEMPOTENCY_KEY=required` asks it for no key. The OpenAPI document says it, `x-idempotent: true`. Without it, an
  endpoint keeps its answers for a retry as before ([Sent twice, done once](docs/book/partner.md)).

### A database for each tenant

- `APP_TENANT_DATABASES=own`, on Cepheus: each tenant in a database of its own, `t-<id>` on the platform's server,
  beside the platform's, which keeps the accounts ([A database for each tenant](docs/book/tenants.md)). A pool opens a
  tenant's database at its first ask, once whatever the fibers that ask at the same moment, and closes it once nobody
  used it for `APP_TENANT_IDLE` seconds (600); `APP_CEPHEUS_ADMIN_TOKEN` adds and drops the databases;
  `APP_TENANTS_AT_ONCE` (8) bounds `app.EachTenant` and the admin's searches. One database for all (`shared`) stays
  the default, and the same code runs on both.
- The `home` of a module, a kind, a migration: `"tenant"` (an app's, by default), `"platform"` (the accounts, the
  admin, the flags, the webhooks) or `"both"` (the jobs, the files, the keys of idempotency); `app.KindsOf`,
  `app.ChangesOf` and `app.RulesOf` give each home's, a module's rules live where its kinds do, and the start stops on
  a typed link from one home to the other.
- A request has `r.Db`, its tenant's database, and `r.Platform`, the platform's; a live screen holds its tenant's;
  `app.TenantDb`, `app.HoldTenant`, `app.ForTenant` (a public route that knows its tenant by its URL).
- The sign-up in two steps when each tenant has its own: the account and the tenant written with a job that finishes
  it, then the tenant's database made and the app's facts written there once; its requests get 503 meanwhile. The
  export and the erasure of a person read and write every tenant's database, those they left too. The address of an
  image names its tenant (`?Tenant=`). `own` wants `APP_JOB_WORKERS` above 0.
- Each tenant runs its jobs while open, under the same `APP_JOB_WORKERS`; a closed one keeps the time of its next job
  (`WakeAt`), and the waker opens it then. The tenants' migrations run in each database at its open (its `Schema`
  says the last); a new key reseals the secrets of every database.
- The admin: the page « Databases » (each tenant's database, its state, open or closed, its last use, size and last
  backup as Cepheus gives them; open, close and move it now), the tenant in the address of the pages of the jobs, the
  files and the data (`?tenant=`), the database and the state on a tenant's page. A move copies every thing with its
  number (`data.Copy`), the fields that rules give left to the rules; each process follows it at its closer's pass
  (`app.FollowMoves`), and it fails rather than close a database that a request still holds. `api.Post` and `api.Delete` take a `query`, and
  an admin route of an app reads a tenant's database through `app.AdminIn`.
- `apptest.Start(App, settings = {TenantDatabases: "own"})`, `t.TenantDb(u)`, `t.Make` and `t.Snapshot` in each
  kind's home, and `apptest.Isolated(App, modes = ["shared", "own"])`; `examples/tenants`, five tenants on a server of
  Cepheus, each written, closed and read again.

### Fixes

- `app.Private`, and so `app.Call` and what calls an address given by a user, refuse four more ranges of IPv6 that aren't
  the public Internet: `fec0::/10` (the private one of before), `5f00::/16`, `3fff::/20` and `100:0:0:1::/64`, as IANA's
  registry has them. An app that has a service there names it in the setting `CallAllow`, as for any private address.
- When each tenant has its own database, `app.Store` without an `owner` is taken by a server of Cepheus: it named the
  tenant, no thing of that database ("the owner N is not a thing of t-N"), or, when the tenant's number was that of
  another thing there, sealed the file under the key of that one. The bytes are sealed under the key of the database
  (`app.SealerOf`), and the file's `Owner` stays the tenant. A file of nobody (no tenant, no `owner`) is taken too: "no
  thing #0 to link to". The files stored before are read as they were.
- `app.Store` takes `sealer`, the thing whose key seals the bytes, kept in the file as `Sealer`, apart from `owner`, whose
  file it is, a user or a tenant ([In the vault, by parts](docs/book/scans.md#4-in-the-vault-by-parts)). `owner` alone
  names both, as before. `images.Store` takes both, for an image and its variants. A `sealer` that is missing is a 404;
  `Sealer` and `LocalOwner` in `fields` are not the app's to give, unless its kind has a field of that name of its own.
- When each tenant has its own database, a file whose `owner` was a thing of that database went in the export of the user
  who had the same number on the platform, and was erased with his account. `Store` now records which one an `owner`
  given alone is: the asking user when it has his number, else the thing (`LocalOwner`), and warns when it can't tell. A
  file stored before is the user's when the history of the database says he stored it himself. Another one, dated before
  his account, is not his, and isn't listed (check an app whose accounts were imported after their files). Any other
  whose `Owner` has a user's number is given to no one and erased for no one: the export lists it (`unsettled`), the log
  and the event `account-deleted` name it, and the page « Databases » settles it ([Files to
  settle](docs/book/tenants.md#6-the-page--databases-)).
  **To check in an app with a database for each tenant:** look for `owner =` in its calls of `app.Store` and give a
  `sealer` instead, or beside it for a user's file; open « Files to settle » for each tenant, before a tenant is moved
  and before an account is erased; read again the accounts erased already, whose files by `owner = r.User.Id` were
  erased then, some of a thing of the same number with them. A file stored before without an `owner` may be sealed under
  the thing that has the tenant's number: it is read as it was, and erasing that thing makes it unreadable.
- An upload that goes on after a cut is never taken by the keeper while its bytes come, however long after its beginning
  (its client got a 201 for a file that couldn't be read), and a file and the record of its upload change in one group: an
  upload that the server holds no more is told to begin again (`Upload-Offset: 0`). Of two requests that go on with one
  upload at once (`APP_IDEMPOTENCY_LEASE`, or `APP_IDEMPOTENCY_KEY=ignored`), the first to end makes the file, and the
  other drops what it stored itself and nothing more.
- All the parts of an upload cut and gone on with are sealed under its file's own `sealer` or `owner`: those that came
  before the cut could stay under another key, still read once that thing was erased. Files stored before by such an
  upload stay as they are.
- The export of an account goes on past a file whose key was erased or whose bytes are gone, marked `Erased` or `Lost`:
  one of them stopped the whole export for good. `app.Store` gives the error of a file that the server makes itself, no
  more "cut short". `app.EraseFile` erases the parts out of the history too.
- A `HEAD` of a download holds no tenant open.
- When each tenant has its own database, a download keeps its tenant open to its last piece: past the end of the request,
  the closer could close the database under a slow reader, whose file was cut ("this database was closed"). A reader who
  takes nothing for `APP_TIMEOUT` seconds holds it no more ([From its sign-up on](docs/book/tenants.md#5-a-tenants-database-from-its-sign-up-on)).
- When each tenant has its own database, an upload cut short goes on: what the app held of it was written in the
  tenant's database and looked for in the platform's, so that `HEAD` always said 0. Those that nobody goes on with are
  deleted in the open tenants' databases too.
- An upload cut within its first bytes, or whose handler keeps nothing of it, answers `Upload-Offset: 0` and lets its
  `Idempotency-Key` go: the same upload sent again got the 400 of the first for a day.
- In dev on a server of Cepheus, a GET reads the bytes of a file (`app.Download`, `app.Contents`, `app.Sent`): it reads
  a fork, which holds no file, and answered 500 or a file cut at its first byte. `tools/files-on-cepheus.sh` runs the
  files on a real server, with one database for all and with one each.
- Every membership has its `Key`, `user/tenant`, unique: a sign-up (with its tenant, by an invitation, in a single
  tenant, by a passkey or a provider) wrote none, so that a question by `auth.Member.Key` missed those and only the
  joins were guarded. A sign-up now takes the ids of the user and of his tenant in a first group, then writes everything
  in one as before; `facts(user, tenant, x)` gets those ids, whatever `APP_TENANT_DATABASES`.
- The memberships of an existing database get their `Key` at the next start, by a migration of the module of the
  accounts, run once whatever the processes (500 a group). A user who is a member of a tenant twice keeps both rows: the
  one that had the `Key`, else the oldest, has it, and the log names the other by its ids. Stop the processes of the
  version before first: a sign-up they make after the migration has no `Key`.
- `data.Move` to Cepheus, which gives new ids, writes the `Key` of the memberships again with them.

## 0.5.1 (2026-12-10)

### Book

- A first chapter, [Basics](docs/book/basics.md): a new project, a route, its path and query parameters, a JSON body
  checked by a shape, status codes and errors, accounts, the database, a route for a role, a page, settings and a
  test, each in a few lines with the answers curl prints. Its app is `examples/hello`, whose tests check every answer
  of the page.
- The book shows Centauri alone: the code of other frameworks and the comparisons with them are gone, in English and
  in French.
- Routes by annotation are the way the docs teach, `@Get("/hello", ...)` above its handler and `app.Module(from =
  [...])`: in Basics (with a contract shared with a page, `@Serve(e.X)`, and what keeps an app fast and scalable), the
  README, `examples/hello` and `examples/notes`, the module `cesia do new-module` writes, and `examples/invoices` with
  the tutorials that quote it (`@app.Serve(e.X)`, its contracts read by its pages); in English and in French.

### Fixes

- A module's `from` that names a package the program doesn't load, or one with no route and no command labelled,
  stops the start on its line and names the near package (`src/helo is no package of this program (did you mean
  src/hello?)`), where it gave an app without those routes and said nothing.

- `apptest.TestCerts` makes its authority and certificate in a folder of its own and moves it into place whole: test
  files run side by side on a fresh checkout could read an authority and a certificate of two different makings, and a
  TLS test failed now and then.

## 0.5.0 (2026-12-10)

The first release: an app takes Centauri, Cepheus and Ceres with `cesia pkg add` (the README's Install), and `cesia pkg
install` brings them with Cepheus's engine; `tools/deps.sh`, which copied them from checkouts, is gone. Its number
follows the milestones below, 0.1.0 to 0.4.0, which were never tagged. Centauri needs Cesia 1.3, Cepheus 0.1 and Ceres
0.1. Versions below v1.0.0 are experimental: an API may still change with what real apps teach.

- **Five databases, one URL**: Cepheus, PostgreSQL, MySQL or MariaDB, or SQLite, chosen by `APP_DATABASE_URL`, and
  set up in a browser at the first launch.
- **Fronts**: one value of `pages`, and each endpoint serves the page to a browser and JSON to a program.
- **Accounts**: sign up and sign in, a person's own profile, the export and the end of their account (GDPR), leaked
  passwords refused.
- **Search, images, a field changed without a stop**, time zones for jobs, and `cesia run --workers N` as one server.
- **Running it**: every error of the app grouped as an issue, OpenTelemetry, HTTP/3 behind a setting.
- **Licence**: MIT.

### Search

Search: an app finds its things by their words, on every backend, through one endpoint; the chapter Search says it all.
Nothing breaks: an app without `app.Search` is as before, and `data.Match` keeps its arguments and answers.

- `data.Match` on Cepheus is Cepheus's own full-text search (BM25F, its plugin `cepheus_search`), with the same
  answers as on SQL; a Cepheus without the plugin answers an `Err` of `Code` `"unavailable"` that says how to turn it
  on.
- `app.Search(kinds)` serves `GET /search` (`api.Search`, or another of `api.SearchOf(path, role, size, limit)`): the
  hits of every kind ranked together by their score, each with its title and the snippet of its best field, its words
  marked (`{Text, Marks}`), `Total` on the first page, the next page by `After`, a cursor sealed for its search, tenant
  and endpoint. `app.Searchable(kind, fields, title, label, role, where, path)` says how a kind is found.
- Its walls: the user's tenant's things only, the kinds his role may search and read (a kind a role of rights doesn't
  read is neither shown nor counted), a kind's own `where`, the endpoint's limit (120 calls a minute).
- `GET /admin/search` (`api.AdminSearch`): every searchable kind, across tenants; the admin's page Data has its search
  box (Ceres's `web.SearchBox`), in English and in French.
- A hit's `Label` is its `Searchable`'s label, else the kind's name as a title (`Salary`), said in the language of the
  request from the app's catalogue; the admin's search gives each kind the label of the app's search.
- `data.Highlight` marks a text by Cepheus's analyzer of its language; `data.Snippet` cuts between words, never inside
  a character.
- A hit's title that is a number (an invoice's `Number`) is shown as its digits.
- On PostgreSQL a searchable field folds its accents too (*elodie* finds *Élodie*), as on the other backends: its
  language's configuration goes through the extension `unaccent`, which Centauri makes when it is missing (the
  database's owner may), and an index made before is made again once.
- `examples/invoices` finds a client by his name and an invoice by the name it is billed to (`search = "en"`, no
  migration: the database indexes what a field holds when it becomes searchable), the clients for an admin of the
  office only; its admin page Unpaid has a search box of the invoices of every office.
- Needs Cepheus's plugin `cepheus_search` for `Match` on Cepheus, and Ceres's `web.SearchBox` for the admin's page.

### Every front

Every front ships: an app chooses one value of `pages`, and its endpoints serve the page to a browser and JSON to a
program; what a search engine reads comes from the routes. The chapter Fronts says it all, with `examples/fronts`, the
same app in each front. Nothing breaks: `pages = "dist"` is `app.Spa("dist")`, and an app without a front is as before.

- `app.Templates("pages", files = "public")`: pages rendered by the server with the value of their endpoint
  (`pages/notes.html` is `GET /notes`'s, `Page = "note.html"` in `app.Serve` and `@Get` names another), in Mustache's
  core (`app.Mustache`, `app.Render`), each value escaped for its place by Cesia's `http.Template`; htmx's
  `HX-Request` with `HX-Target` gets the content of that element alone (`app.RenderPart`); `error.html` for the errors
  of a browser; every page cut once at the start, a page of no endpoint or a template that doesn't cut stopping it.
- `app.Static("public")`: plain files at pretty addresses (`/about` is `about.html`), `404.html`. `app.Spa("dist")`: the
  build of a single-page app, its `index.html` for any path that names no file. `app.Ceres("web")`: a page of Ceres
  whose routes are the paths of the address (History API, no `#`); the admin pages too, at `/admin/users`, and a
  browser at an admin endpoint's address gets the page.
- Forms: `application/x-www-form-urlencoded` and `multipart/form-data` beside JSON, read by the endpoint's shape (a
  box not checked is false, a name sent twice a list, `Lines.2.Qty`); Post/Redirect/Get after a browser's form, the
  page of a `422` with the fields to fix; a file of `<input type="file">` to an `api.Upload`; `APP_SIGN_IN_PAGE` for a
  page that needs a session. A request with another body is a `415` as before.
- `robots.txt` (`APP_ROBOTS`, `APP_ROBOTS_HIDE`: the whole site in prod, nothing in dev and test), `sitemap.xml` of
  the public pages and of `app.Of(..., sitemap = env -> [...])` (`APP_SITEMAP`, an index past 50,000 addresses), and in
  each page the `<meta>` description, canonical link, Open Graph and Twitter card tags it lacks (`APP_SITE_NAME`,
  `APP_SITE_DESCRIPTION`, `APP_SITE_IMAGE`, `APP_SITE_TWITTER`); `noindex` for a page that isn't public. Lighthouse:
  100 in SEO and accessibility on the example's page.
- The files of a front, and the admin's, take more media types (images, fonts, `xml`, `map`, `mjs`, `webmanifest`...).
- `examples/fronts` ships htmx 2.0.11 (Zero-Clause BSD, its notice in `THIRD-PARTY-NOTICES.md`) in `public/`, loaded
  by its `_head.html` with the indicators' inline style turned off, which the Content-Security-Policy refuses.
- Needs Cesia's `check.Read` that reads a list of texts (a form's name sent twice), and Ceres's routes at real paths
  (`data-base`).

### The user's own account

The user's own account: his profile, a new e-mail address, the export of his data and the end of his account, on every
backend through `data`, as the GDPR asks (articles 15, 17 and 20); the chapter Sign up and sign in says it all. Nothing
breaks: `auth.Module()` takes new parameters with defaults, and serves new endpoints beside the old ones.

- `POST /auth/reauthenticate` takes the password, or a code of the second factor, again: the session is fresh for
  `APP_REAUTH_TIME` (300 s). A change of address, an export, the end of an account or a tenant, and the fields an app
  calls sensitive ask a fresh session; else a 403 whose Problem Details say `again`.
- `GET` and `PATCH /auth/profile`: the name, the language, and the fields of the app's own kind of person
  (`auth.Module(person = Person, sensitive = [...], profile = api.ProfileOf(Extra), editProfile = api.EditProfileOf(Extra))`).
- `POST /auth/email` mails a link to the new address; `POST /auth/email/confirm` changes it and sends the old one a
  notice; `POST /auth/email/undo`, by the notice's link, takes it back, ends every session and mails a link to set a new
  password. A link serves once.
- `POST /auth/account/export` makes the export by a job, one at a time, and mails a link; `GET /auth/account/export`
  streams it, as JSON, to its owner signed in, for `APP_EXPORT_TIME` (a day). Others' data and secret fields are never
  in it.
- `DELETE /auth/account` is refused, with the tenants named (`tenants`), to the only owner of a tenant, and to the last
  super-admin; else every session ends and a job erases his data (`centauri_*` things that link to him, the things of
  `auth.Module(mine = [...])`, his person, his files and their key, invitations to him, jobs that named him), then mails
  him goodbye. The things of his tenants stay. `DELETE /auth/tenant` erases a tenant; `DELETE /admin/users/:id` is the
  super-admin's, and the admin page of a user has its button.
- `data.Erase(id, db, kind = K, by, why)` erases a thing: Cepheus's `Erase`; on SQL a `DELETE` and its rows of the
  audit table in the same transaction, and the vault key of a thing that owns files. `data.Erase(owner, db)` is as before.
- `app.Store` takes a file of unknown size (`Size` missing); `app.EraseFile(kind, id, r)` erases a file and its parts.
- The French catalogue has the new messages and mails.

### Services by name, routes and commands by annotation

Services by name, and routes and commands declared by annotation (the chapter Services, routes and commands by
annotation, and `examples/tasks`). It needs the Cesia that ships annotations and `std/inject`. Nothing breaks: a handler
of today, which takes `r`, or `r` and its input, is called as before, and an app without commands serves whatever its
command line says.

- A parameter of a handler after `r` and its input, without a default, gets the service of its name, bound once at the
  start: routes, live screens (after `s, args`), jobs (after `job, env`) and commands (after `args, env`). Services come
  from `provide` on `app.Module`, `app.Of` and `apptest.Start` (the last winning), and from the `@Service` and `@Maker`
  of `std/inject` in the app's packages (`app.Of(from = [...])` keeps some). A function under `New` and a capital makes
  a service (`NewPayments` makes `payments`); Centauri gives `settings`, and `env` without `Db` and `ReadDb`. The start
  stops on every problem at once, one line each: a name that nothing gives, with the near one; two modules that provide
  one name; a cycle of makers; a maker's `Err`.
- `@Get`, `@Post`, `@Put`, `@Patch` and `@Delete` above a handler declare its route, with the options of `api.Get` and
  the others; `app.Serve` is now an annotation too, `@Serve(e.Pay)`, and stays the call `app.Serve(e.Pay, pay)` of a
  module's `serve`, which gives a value with the same `Endpoint` and `Handler`. `app.Module(from = ["src/tasks"])` takes
  the routes and commands labelled in those packages.
- Commands of an app's program: `@Command("seed", Help = "...")` above `seed(args, env)`, or `app.Command(...)` in a
  module's or the app's `commands`. `app.Run` runs the one its command line names after the same start, prints what it
  gives and ends; `help` lists them; `app.RunCommand(env, args)` and the test's `t.Command(name, args)` run one.

### Databases

Databases: an app runs on Cepheus, PostgreSQL, MySQL or MariaDB, or SQLite, chosen by one URL (`APP_DATABASE_URL`),
and is set up in a browser at its first launch. Nothing breaks for an app on Cepheus: `APP_CEPHEUS_URL` and its token
work as before, an app that calls `cepheus.*` keeps working on Cepheus, and the package `data` ships inside `src/app`,
so the `take` of an app's `cesia.toml` needs no change. The book's chapter Databases says it all.

- `data` (`src/app/data`): one data API whose calls are Cepheus's (`Kind`, `Insert`, `Get`, `Update`, `Write`, `Find`,
  `Watch`, `Delete`, `Put`, `Read`, `Fork`, `Rule`, `Define`...), on Cepheus each call Cepheus's own, on SQL a table a
  kind, a group of writes one transaction, a question one `SELECT` (or its rows from SQL and the rest as Cepheus does
  it), `Watch` asked again when the groups move, `Fork` a transaction rolled back, rules asked again after each group.
  Every module of Centauri reads and writes through it; `app.Kind` is `data.Kind`.
- What only Cepheus had: `data.History`, from an audit table a kind (`kind__history`); files in a folder or in S3
  (`APP_FILES_URL`, `file:DIR` or `s3://...`, signed by Signature Version 4), sealed with the key of their owner, which
  `Erase` destroys; full-text search with `Text(search = "fr")` and `data.Match`, on PostgreSQL's `tsvector`, MySQL's
  `FULLTEXT` and SQLite's FTS5. What a backend can't do (OWL's `Same`, SPARQL; `Match` on a Cepheus without its
  plugin; SQL's `data.Transaction` and `data.Sql` on Cepheus) is an `Err` of `Code` `"unavailable"`. An error of SQL
  has the `Code` of Cepheus's (`unique`, `conflict`, `invalid`...) and `Kind` `"data"`, and the same status.
- The first launch: with `APP_SETTINGS_FILE` and no database in prod (or `APP_SETUP=on`), `app.Run` serves a setup
  page reached with a code it prints once: the database with a test of its connection, the first administrator (a
  module's `first`, auth's `MakeSuper`), the site's name (`APP_SITE_NAME`), its address, its language; it writes the
  file of settings, `settings.ce` (`app.Parsed`, `app.Written`), with a new `Secret`, then starts. The environment
  overrides the file.
- Move: all the data to another database, empty, of any backend (`data.Move`, ids kept on SQL, links followed on
  Cepheus, files sealed again, the history left behind), from the admin pages (Settings, Database;
  `GET /admin/database`, `POST /admin/move`) or `app.Move` (`APP_MOVE_TO=... cesia do move`).
- Tests: `apptest.Start(a, settings = {DatabaseUrl: "sqlite"})` (or a `postgres://`, `mysql://` URL) runs on a database
  of the test's own; `tools/suite-on.sh` runs the whole suite on one.

### Time zones and HTTP caching

Time zones and HTTP caching from Cesia's std (`std/date` and `std/http` of Cesia 1.3). Nothing breaks: `jobs.Zone`,
`jobs.Offset`, `jobs.Instant` and `jobs.Posix` keep their names and results.

- The zone of a schedule is read by `date.Zone` of `std/date`, which took Centauri's reader of TZif files: `jobs.Zone`
  and the others are now a few lines over it, and a zone's rule holds for every year after its last change, where it
  stopped at 2100. A slot the clock skips still runs at the first minute after it.
- `/openapi.json` has the `ETag` of its bytes and `Cache-Control: no-cache`, and answers a tool that holds it with a
  `304`. The shelved files (the admin's) take their conditions from `http.Cached`, `If-None-Match` as RFC 9110 reads
  it, a list of tags or `*`, and their brotli bytes have an `ETag` of their own (`"...-br"`), so that a cache never
  gives the brotli bytes for the plain ones. The pages of the app (its `dist/`) have `ETag` and `Last-Modified`, and a
  `304` for a browser that holds them, by `http.FileResponse`.

### A field changed without a stop

A field renamed, retyped or dropped without a stop (the book's chapter Change the schema without a stop, section 4).
It needs Cepheus's changes of the schema (`cepheus.Rename`, `Migrate`, `Drop`, `Alter`). Nothing breaks for an app that
has none: `app.Rename`, `app.Retype` and `app.Drop` stopped the start, and now make the change.

- `app.Rename(kind, from, to)`, `app.Retype(kind, field, convert)` (a function of the old value, or `"text"`, `"int"`,
  `"float"`, `"bool"`), `app.Drop(kind, field)` and the new `app.Alter(kind, field)` (unique, a link's `to` and
  `onDelete`, `within`, `search`), among a module's `migrations`: made when the database opens, before the kinds are
  declared, once whatever the processes that start, then marked done as the other migrations. `app.Of` keeps them in
  `Changes`, which `app.Run` and `apptest.Start` give to `data.Open`.
- `data.Rename`, `data.Migrate`, `data.Drop`, `data.Alter`, Cepheus's, and `migrations` on `data.Open` and `data.Fork`.
  On Cepheus they are `cepheus.Connect`'s and `cepheus.Fork`'s. On PostgreSQL, MySQL, MariaDB and SQLite: `ALTER TABLE
  ... RENAME COLUMN` and `DROP COLUMN` in the transaction of the schema (the audit column renamed, or kept as history);
  a type as pgroll's expand and contract, a new column filled in batches while the writes go on, each row written only
  if its old value is still the one read, then switched in one transaction that stops the table's writes (on SQLite
  the table made again, as sqlite.org/lang_altertable.html says); one process fills under a lease of 30 seconds in the
  new table `centauri_changes`, the others wait. On SQL a field of many values keeps its type.
- A program older than its database stops at its start, told what became of its field (`client/City was renamed
  client/Town (a change of the schema): ...`, `... was dropped`, `... is an int since a change of the schema (it was a
  text)`); one that still runs gets the same words when it calls a column that is gone. A field whose type changed
  without its `Retype` names the change to give (`app.Retyped`).
- On SQL, `Get` and `History` name the columns they read: a column that a newer version adds (a field, a change of
  type under way) leaves the statements of an older process as they were, where PostgreSQL refused its cached plan.

### Security

Security: leaked passwords refused, a mail after each change of a way to sign in, `APP_SECRET` rotated, limits shared
by the servers, and roles that see only some kinds; the chapters Security, Settings and Sign up say it all. Nothing
breaks: each is a new setting or parameter whose default is as before, but the check of leaked passwords, on in prod
(`APP_BREACHED=off` turns it off).

- A new password (sign-up, change, reset) is refused (422) when it leaked: Have I Been Pwned's range API under
  k-anonymity (the first 5 hexadecimal digits of its SHA-1 sent, `Add-Padding`), or a list of the app's own
  (`APP_BREACHED=hibp | file:PATH | off`, `hibp` in prod); `APP_BREACHED_TIMEOUT` (2 s) and `APP_BREACHED_FAIL`
  (`allow` or `refuse`) when the service doesn't answer; `APP_BREACHED_URL` for a mirror. As Spring Security's and
  Django's password checks; NIST SP 800-63B, OWASP ASVS 5.0 6.2.12.
- A mail after a password changed or reset, TOTP turned on or off, new recovery codes, a recovery code used, a passkey
  added or removed, the factors reset by an administrator: what changed, and a link that sets a new password and ends
  every session if it wasn't the user (the job `centauri.changed`, `auth.Module`'s `Mails.Changed`), in his language.
- `APP_SECRET_OLD`: the secrets before `APP_SECRET`, whose seals and signatures still open (TOTP, webhooks' secrets,
  recovery codes, cursors, proof of work, images), as Django's `SECRET_KEY_FALLBACKS` and Rails' rotations;
  `app.Reseal` seals everything again under the new one at the start, says `secret rotation: done` and writes an
  event `secret`; recovery codes kept by a keyring in the database (`centauri_keyring`) until none older is left. New:
  `app.Seal`, `app.Unseal`, `app.SealedField`, `app.HashedField`, `Module(..., sealed)`, `Of(..., sealed)`,
  `app.SecretKeys`, `app.HashKeys`; `apptest.Start(..., on = t)` starts an app on another test's database.
- `APP_LIMITS=database`: every limit counted in the database too, through the data API on every backend, so that it is
  one for all the servers (a counter a key and a window, as Rack::Attack and django-ratelimit, its edge smoothed by
  Cloudflare's sliding window; `APP_LIMITS_SYNC`, 1 s, syncs as Kong's "cluster" policy, 0 counts each request). The
  memory of the server stays the first check. New: the kind `centauri_hits`, `app.SharedAdmit`, `app.SyncLimits`,
  `app.PruneHits`; `app.Kind(..., audit)`.
- `app.Of(..., rights = {accountant: app.Rights(read = [Client, Invoice], add = [Invoice])})`: the requests of that
  role get a database that reads and adds only its kinds (`data.Restrict`, `data.Rights`: the rules of Cepheus's token
  per kind on every backend, a 403 past them); on Cepheus, `APP_ROLE_TOKENS` gives the role its own token, required in
  prod, the start naming the `cepheus token add` that makes it. On SQL the check is Centauri's (a database user per
  role with GRANTs is the counterpart, not made by Centauri).
- An invitation never lowers a member: `POST /auth/join` by a member of the tenant keeps all their roles and adds those of the invitation they lack (it replaced them, so an invitation to the owner's address demoted them); the administration's role change refuses to leave a tenant without an owner, as the members' routes already did.

### Images

Images: a photo uploaded, its variants for `srcset` made by a job, served at signed addresses, its placeholder,
replaced and deleted with its variants. Nothing breaks: a new module (`images.Module`, package `src/images`, its
contracts in `src/images/endpoints`) that an app lists or not; the files API grows without a change of what it did;
three endpoints of the role super in their own package `src/api/images` (`AdminImages`, `AdminImageAgain`,
`AdminImageDelete`), so an app without images loads none of them at start.

- `images.Kind(name)`: a kind of files with what std/image read of each image (width and height upright, format,
  frames, transparency, the hash of its bytes, state, placeholder). `images.Store` keeps an upload of
  `endpoints.ImageUpload`: its format read from its bytes by `image.Type` (an SVG or a page of HTML sent as a PNG is a
  `415`; SVG refused unless `APP_IMAGE_SVG=raster`), its size read from its header in std/image's walled worker before
  a pixel is decoded (`APP_IMAGE_PIXELS`, a bomb is a `413`), the original private and sealed, and in the same group
  the job of its variants, the app's own facts and the deletion of the image it replaces.
- The job `centauri.images`: each width of `APP_IMAGE_WIDTHS` under the image's own (never enlarged) in each format of
  `APP_IMAGE_FORMATS` (AVIF at the effort 2 of 10: 13 to 20 times faster than its encoder's own, for 2 to 3 % more
  bytes; WebP, JPEG; PNG for transparency; WebP and GIF for an animation kept), upright, in sRGB,
  without metadata, each under a unique key (a job run twice makes only what is missing); then BlurHash or LQIP
  (`APP_IMAGE_PLACEHOLDER`, BlurHash by default: 28 bytes in a page against 175 to 199, the same time to make, and no
  `data:` in the CSP). A job that fails is tried again; past its tries the image is `failed`.
- `/_images/SIG/ID/WxH-FIT.FORMAT`: HMAC-SHA-256 under the app's key of the tenant, the image, the version of its
  bytes and the variant, compared in constant time; `Cache-Control: public, max-age=31536000, immutable` (`private`
  and the tenant only with `APP_IMAGE_ACCESS=tenant`), a strong ETag and `304`, `nosniff`, a sandbox. `images.Url`
  signs a size the app never listed, made at its first request within `APP_IMAGE_MAX_SIDE`, `APP_IMAGE_SIZES` and
  `APP_IMAGES_AT_ONCE` (`APP_IMAGE_RESIZE=off`: none), with an expiry when asked.
- `images.Picture` (srcset of each format, fallback, size, placeholder, state), `images.Html` (the `<picture>`
  element, every value escaped), `/_images/placeholder.js` (draws each BlurHash on a canvas while its image loads),
  `images.Delete` (its addresses `404` at once, its variants and bytes taken away by `centauri.images.drop`).
- The files API, for any file: `app.Files(name, more)` for a kind's own fields, `app.FileOf`, `app.Store`'s `ops`
  written in the group of the file, `app.Gather`, `app.Contents`, `app.Remove`, `app.Sent` (the answer `Download`
  gives, with a `304` for `If-None-Match` when asked), `app.Matches`, `app.Brands`; the types read from the first bytes
  add JPEG XL, TIFF, AVIF, HEIC and SVG.
- The admin's Files page: the images, opened, their variants made again, deleted; the jobs of the variants.
- `examples/notes`: the module `profile`, a profile photo from its upload to its deletion. The book: [A profile
  photo](docs/book/photos.md).

### Every core

Every core: an app under `cesia run --workers N` is one server. Its limits, its sessions kept, its values remembered,
the admin's log and `/metrics` are the server's, in the memory its workers share (Cesia's `fiber.Table` and
`fiber.Ring` with `shared`); 4 workers no longer give 4 times each limit, and a sign-out, a role taken or a key revoked
is seen by every worker at its next request. A request pushes its line of the admin's log without a message to the
state's fiber, and an event of the door is written once a minute by the server. One process serves as before.

### Speed

Speed: a start does less, and a request takes a turn at its door. Nothing breaks: no API changes, and every feature
does what it did; what a start no longer does, the first use of the feature does.

- `/openapi.json` (profiles dev and test) is written at its first request and kept for the process, no longer at the
  start: 15 million instructions fewer at the start of an app with accounts; prod, which never serves it, never pays it.
- std/otel is loaded only by an app with OpenTelemetry on, std/tls only by an app with a certificate (`APP_CERT`): the
  code that names them moved to functions of their own, which only those apps call.
- A request's first stage ends before its admission at the door, with a turn of the scheduler (`sys.Sleep(0)` in
  `door`, `src/app/state.ce`): the doors of a round's requests run one after the other, while their code is in the
  core's caches (cohort scheduling). With the state's tables a door no longer waited for the state's answer, and a
  server under load had lost 13 % of its requests a second. /hello with 64 connections on one core: 25,412 requests a
  second against 23,090 without the turn, the p50 2.38 ms against 2.83; with one connection the same; about 0.2 µs a
  request in the program. The book's Speed tells how it was measured, how to measure it again, and why a second turn,
  after the route, waits.

### Issues

Issues: every error of the app grouped, resolved in a version, its regressions alerted, the proof of a fix. Nothing
breaks: three kinds more (`centauri_issue`, `centauri_issue_event`, `centauri_route_hour`), the endpoints of the role
super `api.AdminOfIssues`, and a page of the admin; `APP_ISSUES=off` records nothing.

- Every error grouped by its fingerprint into an issue (`src/app/issues.ce`): a handler's `Err` of the server, a
  handler or a live action that stops on a bug (Cesia's `failed` of `http.Serve` and `live.Route`: the client gets a
  500 of Problem Details with its request's number, the bug goes to the log and its issue), a job's failed try, a
  page's error, and `app.Report(r, error)` for an app's own. The fingerprint: the kind, the file of the app (its line
  left out) or the route, and the message with its numbers, ids, quoted values and addresses masked; an `Err`'s
  `Fingerprint` or `APP_ISSUES_GROUPS` for an app's own groups. Counts exact, samples bounded (`APP_ISSUES_RATE`,
  `APP_ISSUES_SAMPLES`), issues bounded (`APP_ISSUES_MOST`, then one issue `overflow`), users and tenants as keyed
  hashes (exact to 64, then a HyperLogLog), personal data masked before anything is kept. A request that doesn't fail
  pays nothing; one that fails sends one message to the recorder of its process, which writes each issue at most once
  a second, supervised.
- States: open, resolved now, in a version or in the next, ignored for a time or until more events, regressed.
  `APP_VERSION` (OpenTelemetry's `service.version` and the admin's brand too) and a `deploy` event at each new
  version. The proof of a fix: the events since the version started, the requests on its routes (written each minute
  by the admin's sampler, `centauri_route_hour`), the rule of three, the chance of none had nothing changed, the rate
  and the routes' p99 before and after.
- Alerts in the admin module (`src/admin/alerts.ce`): new, regressed, spike (`APP_ISSUES_ALERTS`), one mail a minute
  to the super-admins or `APP_ISSUES_MAIL`, a webhook signed as Standard Webhooks to `APP_ISSUES_HOOK`
  (`APP_ISSUES_HOOK_SECRET`), claimed once whatever the processes, `APP_ISSUES_ALERTS_MOST` an hour; nothing for what
  only pages told unless `APP_ISSUES_CLIENT_ALERTS=on`. `hooks.Stamp`.
- The admin's page Issues: chips of the states with counts, search, bulk actions, an issue's sheet with its chart
  (deploys and resolve marked), the proof, its samples and notes; Issues in the side bar, the new issues and the
  regressions in the dashboard's strip. The invoices filled with a month of issues; `bench/issues.ce`.
- `app.Masked` masks a whole JSON Web Token, and leaves a word with no digit at once.

### OpenTelemetry

OpenTelemetry and the telemetry of the pages. Nothing breaks: `APP_OTEL` is off by default; the pages' telemetry is
on, adds three kinds that the admin lists and a route, `POST /telemetry`, and keeps only what the CNIL lets a site
measure without asking.

- `APP_OTEL=on`: traces, metrics and logs to a collector of OpenTelemetry (`APP_OTEL_ENDPOINT`, OTLP over HTTP,
  `APP_OTEL_PROTOCOL` protobuf or JSON, `APP_OTEL_COMPRESSION`, `APP_OTEL_HEADERS`). Each request a span named by its
  route, its reads and writes of Cepheus its children, `app.Call` a child that carries `traceparent` on (its host and
  port, never its path), a job a trace of its own linked to the request that asked for it, a mail's sending, a live
  action the child or the link of the page's click; `Server-Timing` tells a page its trace. Sampling
  (`APP_OTEL_SAMPLE`, `APP_OTEL_ALWAYS`, `APP_OTEL_SLOW`), a `traceparent` from outside restarted with a link
  (`APP_OTEL_TRUST`), `APP_OTEL_SIGNALS`, `APP_OTEL_SERVICE`, `APP_OTEL_QUEUE`, `APP_OTEL_EVERY`,
  `APP_OTEL_METRICS_EVERY`; the client's address and account only as `APP_TELEMETRY_IP` and `APP_TELEMETRY_USER` say.
  The exports on one connection kept open to the collector, https with `APP_OTEL_CA` for an authority of its own.
  With `APP_OTEL` off a request costs what it did (`bench/micro.ce`, no difference to measure).
  A request that no route took is named by its method alone, `HTTP` when OpenTelemetry doesn't know it: never a word
  a client made up.
- The pages' telemetry (`APP_TELEMETRY_CLIENT`, on): `POST /telemetry` takes their batches, bounded (300 a minute an
  address, 64 KiB, `APP_TELEMETRY_MOST` a minute for the process), masks them again, and keeps
  `centauri_client_view` (a load of a page: Web Vitals, navigation, WebAssembly, frames, live screen, device,
  journey), `centauri_client_action` and `centauri_client_error`, `Untrusted`, `APP_TELEMETRY_KEEP` days, as fields
  what the data pages sort and count by (41 in all, since each field costs every start) and the rest in `Detail`, a
  JSON object (`app.Split`, `app.Flat`); the country
  and city from a database of DB-IP (`APP_TELEMETRY_GEO`, `APP_TELEMETRY_GEO_FILE`, MMDB read in Cesia); the address
  and the account only as said, and with `APP_TELEMETRY_CONSENT=ask` once the visitor said yes. With `APP_OTEL` on,
  the actions are spans and the errors lines of the service `<app>-browser`.
- `examples/invoices/tools/trace-serve.ce`: the invoices with OpenTelemetry on, for the tutorial; `bench/otel.ce`.
- The book: [Telemetry](docs/book/telemetry.md), the settings and the Security rows of telemetry.

### HTTP/3 and WebTransport

HTTP/3 and WebTransport, two settings, both off by default: nothing changes until an app turns them on.

- `APP_HTTP3=on` serves the same routes over HTTP/3 (QUIC) beside TCP, on `APP_HTTP3_PORT` (0, the default, is
  `APP_PORT`, where browsers look): every response of TCP says so (`Alt-Svc`), and browsers come over QUIC by
  themselves. It needs `APP_CERT` and `APP_KEY`; a system without Cesia's QUIC (ngtcp2 on OpenSSL 3.5, which a
  release of Cesia carries) leaves TCP alone, with a warning at the start. A connection survives the phone's change
  of address (migration), a returning page asks at once (0-RTT, a request that changes something gets 425), and
  `APP_HTTP3_CONGESTION` picks how fast it sends: `bbr` (the default, the fastest on every lossy link measured),
  `cubic` or `reno`.
- `APP_WEBTRANSPORT=on` lets the live screens take WebTransport sessions on `/live`, with the same frames and the same
  resume; the admin pages race it against WebSocket and keep the first that works (`<meta name="webtransport">`).
- `app.Listen(env, listener)`: serves an app as `Run` does once started, on a listener of one's own (a test's).
- The book: [When the connection drops](docs/book/connection.md) gains what QUIC adds and when it falls back, with a
  measured migration (Cesia's server keeps the connection: 155 ms to the next byte over 25 ms each way and 1 % lost,
  against 222 ms for a new connection) and why HTTP/3 stays off by default; settings and security rows.

### A write with the cookie of a session says where it comes from

- A request that changes something (any method but `GET`, `HEAD`, `OPTIONS`), carries the cookie of a session and
  sends neither `Origin` nor `Sec-Fetch-Site` gets a `403` of Problem Details that says what to send: it counted as the
  app's own, and OWASP's CSRF cheat sheet says that missing headers are no evidence of a request of the same origin
  (every browser sends `Origin` with such a request, and `Sec-Fetch-Site` since 2023). `Origin: null` was, and stays,
  another site. A refusal is an event `origin` and a count of `centauri_refused_total{reason="origin"}`.
- What an old client now gets: a browser, nothing new; a program with a key (`Authorization: Bearer`), nothing new; a
  read, or a request without the cookie of a session, nothing new; a program that signed in with a password and sends
  its cookie to write, a `403`: it sends `Origin: <APP_ORIGIN>` (or uses a key). `APP_NO_ORIGIN=allow` (default
  `refuse`) gives the old behaviour to a site that must serve such clients, with its risk ([security](docs/book/security.md)).
- `apptest`'s requests carry `Sec-Fetch-Site: same-origin`, as a page of a browser sends them; `t.Handle` sends a
  request as it is.
- What it costs: a request that writes nothing pays one test more, of its method, about 240 instructions of the 97,000
  of a GET in the program (0.25 %, the least of 11 processes); a write with `Origin` or `Sec-Fetch-Site`, or without
  the cookie of a session, nothing more. The door looks for the cookie only on a write with neither header: 1.4 µs
  (`app.Unproven`, a session's cookie among 4); refused, with its event and count, such a write costs 16.1 µs, against
  58.2 µs for a write that passes (the median of 11 rounds in one process).

### The admin as the pages of a web app

- On the web the admin is laid out as the pages of a web site (Ceres's `web.Shell`), by default: the app and its pages
  in a side bar by what they are about (Data, People, Activity, Setup) with their counts and the jobs that failed,
  where one is at the top, the palette of Ctrl+K, the buttons of the density and of the theme, who is signed in and
  Sign out at the foot; a phone gets a drawer, rows as cards and the sheet over the whole window.
- A thing of the data opens in a sheet beside its list, at its own address (`/admin/#/data/invoice/65616`), each field
  with its name over its input; a change not saved is asked about in the sheet, inline. The fields an app keeps for
  itself are left out (Search, those a rule gives; `pages.Kind(fields = [...])` names those shown instead), a link
  shows the title of the thing it names as a link to its page, and the activity of the thing comes under its fields.
- Every kind's page, one way for all: its name in capitals and plural with its count in the side bar, chips of the
  values of a field of few with their counts, a search over its texts (/), New for a kind of the app
  (`pages.Kind(create = false)` closes it), a box before each row and a band of the kind's actions and Delete for the
  rows checked, each asked first; amounts with two decimals, grouped as the language writes them (1,280.50 €,
  1 280,50 €). Their endpoints: `GET /admin/data/:kind?Where=&Search=`, `GET /admin/data/:kind/facets`,
  `GET /admin/data/:kind/:id/history`, `POST /admin/data/:kind`, `DELETE /admin/data/:kind/:id`; `app.Kind(title = ...)`
  names the field a link shows.
- The sheet of a thing titled by the thing (Invoice 3) with its state beside it; a link in one line with Pick, a choice
  among the things of its kind; a day in a calendar; the kind's state a choice among its values; an amount with its
  currency (`pages.Kind(currency = "€")`); a phone's cards titled by the thing, with their boxes to check.
- The dashboard watches the platform: a strip of its state, six graphs of its real numbers that share a crosshair, over
  15 minutes, an hour, a day or a week, the log live by level with a pause, the first steps of a fresh app.
- Settings, Look: the theme, the density of the rows, the layout on the web (pages, or the dock of a desktop tool) and
  tabs for the pages opened, each kept on the machine; `AdminTheme` gives the theme of a machine that chose none.

### The admin as a desktop tool, its pages at their own addresses

- The admin pages laid out as a desktop tool, in Ceres's `web.Dock`: the pages in an outliner at the left (Platform,
  Activity, Data with the app's kinds first and the platform's own in a row closed at first, Configuration, the app's
  own pages), the page in the center, the thing chosen in the details at the right, the events, the log and the jobs
  at the bottom, the app, Refresh and Sign out in a toolbar, the connection, who is signed in and the counts in a
  status bar; the layout kept by the browser. The theme is a setting, `AdminTheme`: `dark` (the default), `light`, or
  `system`.
- Each page at its own address, the admin's with the page after a `#` (`/admin/#/users`): Back and Forward go through
  the pages visited, an address kept or shared opens its page (after the sign-in when the session is gone), a row of
  the outliner opens in a new tab with Ctrl or the middle button; a table found again has its order, its scroll and
  its row chosen.
- A thing changed in the details and not saved holds the way to another page, which asks first: save and leave, leave
  without saving, or stay; closing the tab asks too. While no thing is chosen, the details show the kind: its name,
  its module, its fields with their types.

The admin pages in French, and the book in French. Nothing breaks: every endpoint answers as it did. What changes,
each additive: in an app of several languages (`APP_LANGS`), `GET /auth/me` sends `Content-Language`, the language the
app speaks to that user, and the actions of a live screen carry the browser's language, so their errors come in it;
`pages.Run` takes `words`; an English page shows `1 row` where it showed `1 rows`. The admin pages need Ceres's
`web.App(say = ...)`.

- The admin pages speak English or French: the language of `GET /auth/me`'s `Content-Language` (the account's, else
  the browser's, among the app's languages), every text through `pages.Say` and a catalogue, `pages.Words` (254
  texts: titles, the menu, buttons, columns, help lines, empty lists, questions, the band of keys of Ceres, the errors
  of the screen), numbers as French writes them (`pages.Num`: `12 345,5`, a narrow space that no line breaks), times
  day first (`26/11/2026 09:22:01`, `pages.Local`; `pages.DayFirst` reads one typed so), plurals by CLDR; a text
  without its French shows in English, never empty; `<html lang>` set for screen readers. An app's own pages say their
  texts with `pages.Say(text, args)`, and give their French to `pages.Run(words = ...)`, after Centauri's; the titles
  of `Page`, `Kind`, `Column`, `Action` and `Run` are said where they show. The invoices' admin page in French.
- `apptest.Untranslated(paths, words, lang)`: the texts of pages that a catalogue doesn't give in a language (a text
  said without its translation, an empty one, a name of a value lost or added, a value written into a text, a text
  given straight to a widget of Ceres), and the catalogue's own entries.
- `i18n`: a plural reads a number written with spaces between its thousands (`12 345`); an empty translation gives
  the English.
- The book in French, `docs/fr/book/`, chapter for chapter, checked by `cesia doc --site` as Cesia's and Cepheus's
  are: the same headings, blocks byte for byte and links; `README.fr.md`. Every block of the book says its language,
  so that the site colors the Cesia ones, and each page's Cesia blocks are checked as one program.
- A picture at each step of the admin pages in the book, in English and in French, taken again by `tools/shots.sh`
  (`examples/invoices/tools/admin-shot.ce` with `DOCS`); the browser test of the admin plays in French too
  (`LANG=fr`), each page checked to fit the window and markup typed into a field kept a text.
- `tools/example.sh` puts every package of Centauri and its tools from the checkout in an example, over its release;
  `bench/words.ce`, what a text said costs.
- Fixes: the site check passes again (README's link to `examples/notes`, `jobs`' doc).

### When the connection drops

A page carries on: a drop of seconds to minutes (a wifi lost, wifi to 4G, a laptop
asleep, a restart or a deploy, a proxy that cuts idle connections) no longer shows, and nothing is lost or doubled.
Nothing breaks: a request without an `Idempotency-Key` takes the path it took, every endpoint answers as it did, and a
page of before still connects (std/live's version 1). What changes, each a setting with its old way kept: a key is the
account's, not the session's (`APP_IDEMPOTENCY_SCOPE=session` for before); a page's actions asked while it is away wait
and go once it is back (`APP_OUTBOX=off` for before, a refusal at once); an upload sent with an `Idempotency-Key`
holds it (a cut keeps its parts, its final answer is kept). It needs Cesia's branch `offline` (std/live version 2,
live.js, `websocket.Dial`'s `last`) and Ceres's (the page's client, `web.Connection`, `web.Conflicts`).

- The live screen of a page is kept `APP_RESUME_TIME` seconds (120) and `APP_RESUME_BYTES` of frames (1 MiB) after
  its connection breaks, for the page that comes back with the same account and the same shows, from any address: it
  gets every change of the break, once. Past that, a new screen whose answers replace the rows, said in the page.
- Each action of a page carries the key made when it was asked, its `Idempotency-Key`: sent again after a break, it
  runs once, on the screen kept (`Heard`) or on a new one (its key). An action stamped with another account is
  refused (403). The page's settings come with its screen: `APP_OUTBOX`, `APP_OUTBOX_COUNT`, `APP_OUTBOX_BYTES`,
  `APP_OUTBOX_WAIT`, `APP_RECONNECT_FIRST`, `APP_RECONNECT_MAX`, `APP_PING_EVERY`, `APP_DEAD_AFTER`.
- `app.Unchanged(kind, id, current, r)`: a change refused (a 409 whose `conflict` lists each field seen and now) when
  what the page saw (`Centauri-Base`, `web.Act`'s `base`) changed meanwhile, else the `Expect`s of it for the same
  write. `PATCH /admin/data/:kind/:id` checks what the admin saw.
- `APP_IDEMPOTENCY_SCOPE` (`account`, `session`), `APP_IDEMPOTENCY_LEASE` (0: a key a stopped server left running is
  refused until `APP_IDEMPOTENCY_TIME`; else let go after it).
- Uploads go on after a cut, with the headers of tus 1.0 on the app's own endpoint: `HEAD` answers `Upload-Offset`,
  a POST with `Upload-Offset` and `Upload-Length` sends the rest, a wrong offset gets a 409 with the right one; the
  kind `centauri_upload`; a cut left alone is forgotten with its parts after `APP_IDEMPOTENCY_TIME`. Downloads have a
  strong `ETag` and honour `If-Range`.
- `src/client`: `Upload` and `Download`, which go on by themselves after a cut.
- The admin pages: the band says the state of the connection (`web.Connection`), the conflicts with Keep mine and
  Take theirs (`web.Conflicts`), a sign-in in the page when the session ended while away, the changes kept; a list
  asked again keeps its rows until the new ones come.
- The book: [When the connection drops](docs/book/connection.md), in English and in French, with its pictures taken
  by `tools/shots.sh`; Security's rows of these threats; Settings.
- Tests: `tests/drop.test.ce` (10), the invoices' `tests/drop.test.ce` (4), the browser test `cesia do drop-shot`
  (Chrome's offline mode, a proxy that drops TCP connections, a restart on the same database); `bench/drop.ce`,
  `bench/storm.ce`.

### The dashboard's history

- `admin.series` is the history of the process, sampled once for every page that watches it (each screen sampled for
  itself before): from the start of the app (from the first page that asks when `AdminPath` is `off`), a point a
  second for 15 minutes and a point a minute for 7 days, bounded in memory (about 6.6 MB once full, with the ten
  minutes' ring). A page asks `{"Seconds": 900, "Minutes": 10080, "Tens": 1008}` at most, and gets them at once, 500
  a frame; with no arguments, the last 300 seconds as before, the ones already sampled at once. A tick costs 0.012 ms
  while no request comes (the metrics are read only when a request came; 0.26 ms before, for each page open), 0.9 ms
  at 1,000 requests a second.
- `PointRow` gains `Step` (1, a second's point; 60, a minute's; 600, ten minutes'), `Screens` (the live screens open
  on the process), `SignedIn` and `FailedSignIns`. A minute's `P50` and `P99` are those of all its requests, within
  1 % (DDSketch).
- A third ring, a point every ten minutes for 7 days (1,008 points, `Step` 600), asked by `Tens` (0 to 1,008, none
  unless given): its counts the sums of its minutes, its `P50` and `P99` those of all its requests (the minutes'
  sketches merged). `{"Seconds": 900, "Minutes": 60, "Tens": 1008}` is 1,968 points, about 410 KB of JSON, where all
  the minutes were 10,980 points and 2.3 MB.
- `PointRow` gains `Cpu` (the share of a core over the second, in percent), `Memory` (bytes in RAM), `DiskUsed` and
  `DiskTotal` (the file system of the folder of the new setting `AdminDisk`), each absent where the system doesn't
  tell it, from Cesia's `sys.Usage()` and `sys.Disk(path)`. A database's writes have no source yet.
- `GET /admin/series?Step=1|60|600&Count=n`, the history as columns (`{Step, Ats, Cols}`), oldest first: 83 KB for
  the 900 seconds, 6 KB for the 60 last minutes, 96 KB for the 1,008 ten minutes, where the rows of `admin.series`
  were 412 KB. The admin module serves it.
- The metric `centauri_signins_total{result}`, `ok` or `failed`; `app.Screens` (the live screens open) and
  `app.Times` (the times of the requests the log kept since a line) in the state of a process; `env.Own`, a table of
  what a module keeps for the life of the process.

## 0.4.0 (not released)

The third batch, L3: signing in with a provider, passkeys and two-factor, keys of programs, languages, feature flags,
and the generator of modules. Nothing of 0.3 breaks: every endpoint answers as it did, and the new ones are added.
What changes for an app of 0.3, each additive: `Account` gains `Lang` (optional, given once the user chose one or his
browser named one of the app's languages at his sign-up); `Invite` takes `Mail`, and its answer's `Code` and `Ends` are
optional (absent when `Mail` sends the code); `AdminUser` gains `Factors` (optional); the user's kind gains `Lang` and
`Handle`; the OpenAPI document lists the scheme `key` beside `session` on every endpoint a key may call; a request
with `Authorization: Bearer` and no cookie of a session is a program's, its key decides (one with the cookie is read as
before). With the defaults,
a user may turn TOTP on (`APP_TWO_FACTOR=optional`), and then his sign-ins ask its code; set `off` for none. It needs
Cesia's branch `centauri-l3` (`std/crypto` through OpenSSL, `std/cbor`).

- `auth`, signing in with a provider of OpenID Connect: Google, Microsoft (`MicrosoftTenant`, its `{tenantid}`
  issuer, `xms_edov`), Apple (`form_post`, its client secret signed by the app, ES256), GitHub (OAuth 2.0 and its API),
  any provider by `OidcIssuer`, and the app's own (`Provider`, `Module(providers = ...)`); `Google`, `Microsoft`,
  `Apple`, `Github`, `OidcSettings`, `Claimed`, `ClientSecret`, `SafeReturn`; the kinds `Identity` and `Flow`; the
  code with PKCE, the state, the nonce and the verifier drawn from the secret of a cookie `__Host-oidc`; the callback
  passed on to the page in a fragment; the ID token checked by the provider's keys, kept by their `Cache-Control` and
  read again once a minute at most for an unknown `kid`, its `iss`, `aud`, `azp`, `exp`, `iat`, `nonce`, and RFC
  9207's `iss`; an account linked by a verified address (`OidcLink`), made at a first sign-in (`OidcSignUp`), linked
  from the account and unlinked unless it is the last way in. JWS and JWK (`JwtParts`, `KeyOf`, `KeysOf`, `VerifyJwt`,
  `SignJwt`, `PemDer`): RS256, PS256, ES256 and EdDSA only, no `none`, no HMAC, no key a token brings.
- `auth`, passkeys (WebAuthn level 3): the kinds `Passkey` and `Ceremony`; `AuthData`, `CoseKey`, `B64u`, `Unb64u`;
  the ceremonies of two calls, a ticket whose secret is the challenge, once; the origin (`PasskeyOrigins`), no frame,
  the hash of the relying party (`RpId`, `RpName`), the user present and verified (`PasskeyCheck`), ES256, EdDSA,
  RS256, PS256, attestation `none`, a counter that may not go back (`PasskeyCounter`), the flag of backup kept; a
  sign-up with a passkey and no password; `Passkeys`, `PasskeyTime`.
- `auth`, two-factor: TOTP (RFC 6238; `TotpAlgorithm`, `TotpDigits`, `TotpPeriod`, `TotpSkew`, `TotpIssuer`) and 10
  recovery codes, the secret sealed and the codes keyed under a key of `APP_SECRET`, each code once; the kinds `Totp`,
  `Recovery`, `Step`; `TotpCode`, `Base32`, `Unbase32`; the second step of a sign-in, a ticket in the `401`'s Problem
  Details (`second`), `StepTime`, `StepTries`, the failures and the delay that doubles; asked of everyone or of roles
  (`TwoFactor`, `TwoFactorRoles`, `super`), set up at the sign-in that asks it, and on every way in (a password, a
  provider, a passkey its device didn't verify, the check of an address, a new password, a tenant entered, an
  invitation taken, a sign-up); `Passwords` off for an app of passkeys and providers alone.
- `auth`, keys of programs: the kind `Key`, `BearerOf`; `Authorization: Bearer id.secret`, its BLAKE2b kept, shown
  once, with some of its maker's roles, its end in days, its own limit (`KeyLimit`), never on the endpoints of the
  accounts, revoked at its next request, named in the why of each write; invitations by mail (`InvitePage`, the job
  `centauri.invite`, the mail `Invite` of `Mails`); `PUT /auth/lang`.
- `api`: `Providers`, `OidcStart`, `OidcBack`, `OidcBackPost`, `OidcFinish`, `Unlink`, `OidcEndpoints`, `ProviderRow`,
  `SignedIn`; `PasskeyNew`, `PasskeyAdd`, `Passkeys`, `PasskeyRemove`, `PasskeyStart`, `PasskeySignIn`,
  `PasskeySignUpStart`, `PasskeySignUp`, `PasskeyEndpoints`, `Ceremony`, `PasskeyRow`; `MyFactors`, `TotpStart`,
  `TotpConfirm`, `TotpOff`, `NewRecovery`, `Second`, `SecondSetup`, `SecondFactor`, `TotpSetup`, `Factors`; `NewKey`,
  `Keys`, `RevokeKey`, `KeysOfTenant`, `KeyRow`; `SetLang`; `FlagsOn`, `AdminFlags`, `AdminFlag`, `FlagEndpoints`,
  `FlagRow`; for the super-admin `AdminEndSession` (`DELETE /admin/sessions/:id`), `AdminResetFactors`
  (`POST /admin/users/:id/factors/reset`), `AdminInvite` (`POST /admin/tenants/:id/invites`), `AdminKeys`
  (`GET /admin/keys`), `AdminRevokeKey` (`DELETE /admin/keys/:id`), `AdminKeyRow`; `OpenApi` names the scheme `key`.
- `i18n`, new: `Catalog(lang, messages)` (a catalogue of one language, its messages a list of pairs, each message and
  its text or its plural forms), `Of` (catalogues joined, the last winning), `Say` (with values, or a message filled in
  read against the templates), `Match`,
  `Plural` (CLDR 49: ar, de, en, es, fr, it, ja, ko, nl, pl, pt, pt-PT, ru, sv, tr, uk, zh), `Best` (Accept-Language),
  and `Centauri`, the French of Centauri's words, std/check's and HTTP's.
- `app`: the setting `Langs`; `Module` and `Of` take `messages`, a catalogue of `i18n`; `Say`, `SayIn`, `Lang`; Problem Details translated at
  the door, with `Content-Language`; `Remember`, `Recall`, `Forget`, values kept in the state of the process; an
  endpoint may be `Cross`, the one request of another site the door takes (`OidcBackPost`); Problem Details carry
  `second`.
- `flags`, new: `Flag`, `Module`, `On`, `OnFor`, the kind `Set`, `Settings` (`FlagsRefresh`): for everyone, a share of
  the users by a hash, a tenant, a user, the most precise winning; facts in Cepheus read in memory.
- `gen`, new, and `tools/new-module.ce`: `cesia do new-module NAME [KIND]` writes a module and its test that passes,
  never over a file (`Files`, `Write`, `Words`, `Main`).
- `admin/pages`: the pages Keys and Flags; a user's ways in and second factors, taken away when he lost his device;
  a session ended alone; an invitation by mail from a tenant's page; the second step at the sign-in, and the setup of
  TOTP when the app asks it.
- `apptest`: `Provider`, `Rotate`, `Begun`, `CodeFor`, `Finished`, `ProviderSignIn`, `TestCerts`, `ProviderKey` (a
  provider of OpenID Connect over https on this machine); `Device`, `Made`, `Signed` (a device of passkeys);
  `t.SetUp` (a second factor set up when the settings stopped a sign-in at it).
- Fixes in `apptest`: `Fuzz` wrote a text that is no UTF-8 as JSON and panicked; it sends its bytes as they are now.
  `t.Code` read 64 bytes after `#code=`; it reads the code to its end now (an invitation's code is 48). `Isolated`'s
  mark `zqa` could be found in a random token of an answer (hex, base64url); it is `zqa.` now, which none holds.
- The example: the invoices sign in with Google, take passkeys and TOTP, give their partner a key, speak English and
  French (`src/invoices/words`, `Langs: "en,fr"`), and open the export with the country to one office (the flag
  `export.country`); `tests/l3.test.ce` checks tutorials 12 to 16; `src/filled` has a key and the flag; the test in a
  browser revokes a key and turns the flag on. The notes: `src/tickets` and `tests/tickets.test.ce`, made by the
  generator, and the task `new-module`.
- The book: tutorials 12 to 16 (Sign in with Google, Passkeys and two-factor, An API for a partner, Translate the app,
  Open a feature to one office), with Spring Boot beside; the generator in Your first API; Security (the threats of
  L3), Settings, the administration, the admin pages.

Found by the review of L3 before its release, and done: a key of a program does no more than its maker may (his roles
in the tenant at each request; a maker disabled or taken out ends it); a user asked a second factor turns his TOTP off
with a code and sets it up again at his next sign-in (his own way to a new phone); an answer of a provider whose
discovery says it names itself (`authorization_response_iss_parameter_supported`) is refused without `iss`; an account
linked by an address its provider verified gets that address checked, and one whose address is not checked yet signs
in by a provider only once checked (`EmailCheck=required`); `GET /auth/me` gives `Lang`; the plurals of es, tr and ar
read the value itself, as CLDR does (`"1.0"` is `one` in es); the OpenAPI document gives the scheme `key` only to the
endpoints a key may call (not those of the accounts nor of the super-admins); `PUT /admin/flags/:name` refuses `On` with
`Percent`; with `Passwords=off`, `/auth/forgot`, `/auth/reset` and `/auth/password` are refused too; a passkey's
sign-up asks its proof of work and counts its address once, at its options. The catalogues of i18n are lists of pairs
(`i18n.Catalog(lang, pairs)`, joined by `i18n.Of`), never a dictionary written with texts as keys: a page in
WebAssembly loads them as the server does.

Speed, on Cesia's branch `natives` (its tables of `std/fiber`, its native `encode.Base64`, its pool of domains for slow
calls): the state's rate limits, the sessions it keeps and the values it remembers (`Remember`, `Recall`, `Forget`)
live in tables that a request reads and counts in place, with no message to the state's fiber; a test's clock is a
table of one key. The same limits (GCRA, all of them or none), the same bounds, the same forget; a kept session holds
its user's limits, made once. In the program (`bench/micro.ce`, 21 runs, medians): a signed-in request 38.0 µs instead
of 44.8, a public one 22.5 instead of 24.9, a page 142 instead of 158 ([Speed](https://github.com/www-celestial/centauri/blob/dc7010fe9cb3/docs/book/speed.md)). Tests:
`isSessionAtItsEndReadAgain`, `isSessionReadBeforeAForgetKeptOut`, `isForgedSessionKeyNobody`. Nothing an app writes
changes; `env.State` is now a record of the state's channel and tables, where it was the channel.

## 0.3.0 (not released)

The admin pages. Nothing of 0.2 changes: an app without `admin.Module()` serves what it served; every new field of an
answer is optional, every new query field too.

- `admin`: the module of the super-admin's pages, `admin.Module(folder, entry, title)`: the pages that the app built
  (`cesia build --target wasm admin/page.ce`) served at `APP_ADMIN_PATH` (`/admin`, or `off`) from memory, with their
  ETag, a 304, their brotli, under the headers of security and the door; three live shows of the role super,
  `admin.series` (a point of the dashboard each second), `admin.events`, `admin.logs`.
- `admin/pages`: the pages, in Cesia with Ceres, in WebAssembly: sign-in, dashboard, users, a user, tenants, a tenant,
  events, log, jobs, webhooks, files, settings, data, audit; `pages.Run`, `Page`, `Kind`, `Column`, `Action`, and the
  tools of a page (`Call`, `Lister`, `ListRows`, `ListState`, `More`, `Again`, `Chosen`, `Confirm`, `Question`,
  `Replied`, `Local`, `Cell`).
- `app`: `Kind` takes `secret`, fields the administration never sends nor changes (Centauri's hashes and a webhook's
  secret are); `Module` takes `pages`; `Shelf`, `Shelved`, `Mount` serve a folder of built files; `Tail`, the lines of
  the log since a number; `api.AdminEdit` (`PATCH /admin/data/:kind/:id`) changes a thing through the shapes of its
  types; `GET /admin/events` takes `Route`, `Since`, `Until`; an action of the live screen gives `Instance` and
  `Retry` with its problem.
- `jobs`: `Cancel` and `api.AdminJobCancel`; `GET /admin/jobs` takes `Kind`; a retry and a cancel are events.
- The example: `examples/invoices/admin/page.ce` (the unpaid invoices of every office, Mark paid, the invoices' columns),
  `AdminInvoices` and `AdminPay` of the role super, `src/filled` (a month of data), `cesia do admin-serve`, the test in
  Chrome `tools/admin-shot.sh`.
- The book: The admin pages (with your own admin page, Django's admin beside), the administration, Security (the
  threats of the admin pages), Settings, Speed.

## 0.2.0 (not released)

The second batch, L2: what an app of management asks in its first month. Nothing of 0.1 changes: every app of 0.1
runs as it did (the module of the accounts brings the module of the jobs along, and every new setting has the default
of 0.1's behaviour); the request of 0.1 costs the same (Speed).

- `jobs`: durable background jobs on Cepheus (`Kind`, `Later` in the group of the write, `Stop`), taken once by a
  group that expects them ready, leased and renewed, tried again after a full jitter, dead after their tries and
  retried (`Retry`, `api.AdminJobs`, `api.AdminJobRetry`), taken back from a process that died; workers woken by a
  `cepheus.Watch`; schedules (`Every`) of cron on the clock of a zone read from tzdata (summer time included), one run
  a slot across servers by a unique key; `Module`; in tests `t.RunJobs()`, `t.Jobs()`.
- `mail`: `Send` and `Later`, by `smtps://`, `smtp://` with STARTTLS required, `postmark://`, `file://`, `log:`,
  `test:` (`APP_MAIL_URL`); every header checked; refused for good or for later; in tests `t.Mails()`.
- `auth`: addresses checked by the link of a mail (`APP_EMAIL_CHECK` off, required, later), forgotten passwords
  (`Forgot`, `Reset`), the neutral answer of a sign-up (`APP_SIGN_UP_ANSWER`), codes kept as their hash, serving
  once, `APP_MAILS_PER_HOUR`; `Checked` in the account; `auth.Ends`, the end of a session's screens.
- `app`: files (`Files`, `Store`, `Download` with `Range`, `Raw`), `api.Upload` served with the body in pieces and
  its type by its first bytes; live screens (`Live`) at `/live` with the session, the rights and the endpoints as
  actions; migrations (`Migration`, `Fill`, `Migrate`, and `Rename`, `Retype`, `Drop` that say A2 is needed);
  `Call` with its deadline, retries and its checks of addresses (`Private`); `Idempotency-Key` at the door;
  `Module` takes `jobs`, `verify`, `migrations`, `ends`.
- `hooks`: Standard Webhooks sent (`Add`, `Later`, signed, tried again, 410 turns an endpoint off) and received
  (`Verify`, the id kept in the group of what it does), `Sign`, `Module`.
- `apptest`: modules verified and migrations run at the start; `t.SignUp` follows the link of the mail; `t.Code`,
  `Drained`.
- The book: tutorials 6 to 11, with Spring Boot beside; Security, Settings and Speed for L2. The invoices of the
  example in their first month (`examples/invoices/tests/month.test.ce`).

## 0.1.0 (not released)

The first batch, L1.

- `api`: endpoints as values (`Get`, `Post`, `Put`, `Patch`, `Delete`, `Upload`, `Live`), pages by a cursor
  (`Page`), file answers (`File`), OpenAPI 3.2 made from them (`OpenApi`); Centauri's own contracts, those of the
  accounts (`Accounts`) and of the administration (`AdminOfApp`, `AdminOfAccounts`).
- `app`: modules and routes as records (`Module`, `Serve`, `Of`), `Run`, settings from `APP_*` with three profiles,
  errors as Problem Details (`Fail`, `Missing`), limits per address, user, tenant and endpoint (GCRA), the guards of
  origin (CSRF), CORS and the headers of security, a GET that only reads, sealed cursors, `Own`, `Next`, `Retry`,
  `Facts`, `Gone`, events of the history (`Note`), health, metrics, the app's administration.
- `auth`: accounts with Argon2id, sessions as a token cut in two in `__Host-sid`, tenants many or one, sign-up open,
  by invitation or closed, members and roles, signing out everywhere, lockouts that double, proof of work under attack,
  a trap field for bots, a cap on new tenants an hour, the accounts' administration, `Admin` for the first super-admin.
- `apptest`: apps in memory on a fork (`Start`), clients that sign up and call, and three tests made for any app:
  `Isolated`, `Fuzz`, `Surface`.
- The book: seven chapters, five of them tutorials with Spring Boot beside; `examples/invoices`, Cepheus's invoices
  rewritten on Centauri.

The cost of a request, after L1 (the measures in the book's chapter Speed):

- One round trip to the state of the process a request, for its session and all its limits; each process keeps the
  sessions it read for `APP_SESSION_CACHE` seconds (2 by default, 0 for none), under the BLAKE2b of their cookie, and a
  write of a signed-in user through the routes of the accounts forgets them at once; `r.User.Until`, the end of the
  session unless it is seen again. A request refused by its role now counts in the limits too.
- The output of each endpoint, its page size, its status and the labels of its metric made once at the start; the
  headers of security of a JSON answer made once; the request at the door made at once, its log line sent as it is.
- A cursor seals its row alone, under a key for its endpoint and tenant; a cursor of before still reads.
- `bench/micro.ce` measures std/http with Centauri's question of a page too.
