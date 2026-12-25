# A database for each tenant

The task: give each tenant (an office of the invoices, a customer of a SaaS) a database of its own on the server of
Cepheus, beside the platform's, which keeps the accounts; open it at its first request, close it when nobody uses it,
run its jobs when they come due, move it to another server, and back it up and restore it alone. The example is
`examples/tenants`. The code is `src/app/tenants.ce` (the pool, the closer, the waker, the move), `src/app/migrate.ce`
(`MigrateTenant`) and `src/admin/pages/databases.ce` (the page « Databases »).

What it uses: `APP_TENANT_DATABASES=own`; the `home` of `app.Module` and `app.Kind`; `r.Db` and `r.Platform`;
`app.TenantDb`, `app.EachTenant`, `app.ForTenant`, `app.AdminIn`; on the side of Cepheus, a token for `t-*`, an admin
token, `idle_close`, `cepheus db list --details` and `cepheus backup`; `apptest.Start(App, settings = {TenantDatabases:
"own"})` and `apptest.Isolated(App, modes = ["shared", "own"])`.

![The app reads the platform's database (r.Platform) and the database of the caller's tenant (r.Db), each tenant's on the same server of Cepheus, closed when unused and opened again at its next request](images/tenants-databases.svg)

## 1. One database for all, or one each

By default (`shared`), the things of every tenant are in one database, each with its `Tenant`, and `app.Own` keeps
each tenant to its own ([Sign-up](sign-up.md)): the simplest, and right for most apps. Choose `own` when a tenant's
data must be apart: a contract or a law that asks for it, a tenant to restore alone from last night's backup, to hand
over whole when it leaves, or to move to a server of its own when it grows. It costs a connection for each tenant
open, the tenants' migrations run in each database, and a search across tenants opens each one.

It is Cepheus only: with an `APP_DATABASE_URL` of PostgreSQL, MySQL or SQLite the app does not start, and says why
(`APP_TENANT_DATABASES=own needs Cepheus: APP_DATABASE_URL is postgres.`). Without a server (in dev, in the tests),
each tenant's database is a fork in memory, `fork:/t-<id>`, kept for the process.

## 2. The settings

| setting | values | what it does |
|---|---|---|
| `APP_TENANT_DATABASES` | `shared` (default), `own` | one database for all; or one each, `t-<id>` on the platform's server |
| `APP_CEPHEUS_ADMIN_TOKEN` | a token of Cepheus | the admin's, that adds and drops the tenants' databases |
| `APP_TENANT_IDLE` | seconds (600) | how long a tenant's connection stays open once nobody uses it |
| `APP_TENANTS_AT_ONCE` | 1 to 1000 (8) | the tenants that `app.EachTenant` and the admin's searches open at once |

The closer passes every 30 seconds, or every `APP_TENANT_IDLE` seconds when that is shorter (one second at least).

## 3. On the side of Cepheus

The platform's database is the one that `APP_DATABASE_URL` names (`cepheus://127.0.0.1:7400/platform`); each tenant's
is `t-<id>` on the same server, the same URL with another path. Two tokens:

```text
cepheus token add app  --database platform=write --database 't-*=write' --config cluster.toml   # APP_CEPHEUS_TOKEN
cepheus token add boss --database platform=read --admin --config cluster.toml                    # APP_CEPHEUS_ADMIN_TOKEN
```

The app's writes in the platform's database and in every `t-*`; the admin's adds and drops the databases, and reads the
platform's, where its connection opens. With many tenants, `idle_close = 300` in the `[storage]` of `cluster.toml`
closes on the server too a database that no connection holds, 300 seconds after (a single server's, not a replica's
nor a Raft cluster's); it opens again at the next connection. `cepheus db list --details` gives each database's state
(open or closed), last use, size and last backup; the page « Databases » reads the same, by `cepheus.ListDatabases`.

## 4. `r.Db`, `r.Platform`, and the home of each kind

```cesia norun hide=code
(* For the check of this page: the packages its code uses, and the app of the tests. *)
use deps/www-celestial/centauri/src/api
use deps/www-celestial/centauri/src/app
use deps/www-celestial/centauri/src/app/data
use deps/www-celestial/centauri/src/apptest
use std/check
use std/json
App = json.Parse("{}")!
```

A route of a module of the tenants has `r.Db`, the database of the caller's tenant, and `r.Platform`, the platform's;
a kind lives where its module's `home` says, unless it names its own:

```cesia norun
Note = app.Kind("note", {Tenant: data.Link(), Text: data.Text()})                     (* in each tenant's database *)
Plan = app.Kind("plan", {Tenant: data.Link(), Seats: data.Int()}, home = "platform")  (* in the platform's *)
AddNote = api.Post("/notes", body = check.Record({Text: check.Text(1, 200)}), role = "member")

defn addNote(r, x)
  plans = data.Find(1, (p, n) -> {Where: [[p, Plan.Tenant, r.User.Tenant], [p, Plan.Seats, n]], Give: {Seats: n}}, r.Platform)?
  made = data.Insert(Note, {Tenant: r.User.Tenant, Text: x.Text}, r.Db, by = r.User.Id, why = r.Why)?
  app.Own(Note, made, r)
end

Notes = app.Module("notes", kinds = [Note, Plan], serve = [app.Serve(AddNote, addNote)])   (* home = "tenant" *)
```

With one database for all, `r.Db` and `r.Platform` are the same database, and the same code runs. The accounts, the
admin, the flags and the webhooks are modules of home `"platform"`: their routes' `r.Db` is the platform's. The jobs,
the files, the keys of idempotency and the runs of the migrations are of `"both"`: each database has its own. The rules
of a module live where its kinds do: each tenant's database defines its modules' rules at each open, as the app
defines the platform's at each start. A typed link (`data.Link(to = "plan")`) from a kind of one home to a kind of the
other could never hold: the app does not start, and names it; use `data.Link()` without `to`. An app's kind of a
person (`auth.Module(person = ...)`) is of home `"platform"` (or `"both"`): its profile is the account's; one of the
tenants' home stops the start.

## 5. A tenant's database, from its sign-up on

- **Sign-up.** The account and the tenant are written in the platform's database, the tenant `making`, with a job that
  finishes it in the same group; the second step adds `t-<id>` by the admin token, writes there what the app's
  sign-up keeps, and makes the tenant `ready`. A step that fails is run again by its job; meanwhile the tenant's
  requests get 503, `This space is being prepared`.
- **The first request.** The pool opens the tenant's database once, whatever the requests that ask at the same moment,
  defines its rules, runs the tenants' migrations it did not run (its `Schema` says the last), then serves.
- **Nobody uses it.** `APP_TENANT_IDLE` seconds after its last request, job or live screen, the closer closes its
  connection; the next request opens it again. A download counts to its last piece: the tenant stays open while a slow
  reader takes it, and until `APP_TIMEOUT` seconds (60) without a piece taken, so that a reader who stopped holds
  nothing for long. A move of the tenant doesn't wait for it: the download is cut, and goes on by its `Range`.
- **A job comes due.** Each open tenant runs its jobs as the platform runs its own, under the same `APP_JOB_WORKERS`,
  which `own` wants above 0: a tenant's jobs run in the processes that have it open. A tenant closed keeps the time of
  its next job (`WakeAt`, on the platform's tenant); the waker opens it then. A schedule (`jobs.Every`) runs on the
  platform's database: `app.EachTenant(env, (tenant, db) -> ...)` goes through the tenants, `APP_TENANTS_AT_ONCE` at a
  time.
- **A public page of a tenant** (a link sent by mail, a webhook of a partner) knows its tenant by its URL:
  `app.ForTenant(tenant, r)` gives `r` with that tenant's `Db`. The address of an image names its tenant
  (`?Tenant=65537`), which its signature covers.
- **The end of an account** erases what is the person's in every tenant's database, those they left too, and their
  export gives a section for each tenant they belong to or where something is theirs: every tenant's database is
  read, `APP_TENANTS_AT_ONCE` at a time for an erasure.

## 6. The page « Databases »

The super-admin's page « Databases » lists a row a tenant: its database, its state (being made, ready, being moved),
whether this process has it open, its last use, its size and its last backup as its server gives them (none for a
fork, as here), and the last of its migrations. A row opens or closes it now, and moves it.

![The page « Databases » of the invoices with a database for each tenant: five offices, three open, two closed](images/admin-databases.png)

Moving a tenant to another server of Cepheus: give the URL of a database of that server that the admin token reads
(`cepheus://10.0.4.12:7400/platform`); its path becomes `t-<id>`. The tenant is `moving` at once (its requests get 503),
a job of the platform copies every thing with its number, so the links of the platform's things to it and its own to
theirs stay true (`data.Copy`; the fields that rules give are given again there), its `Database` becomes the new URL,
and the old database is dropped; a copy that fails throws the new one away and leaves the tenant where it was. With
several processes, each follows the moves at its closer's pass: a tenant `moving`, or whose database is no longer
where it opened it, takes no new request there and closes once nothing holds it. On a server, the job first waits two
of these passes (a minute): a request or a job of another process that still writes to the tenant after them may be
lost. A tenant that a request or a job of the job's own process still holds after a pass is not moved: the job fails,
the tenant ready where it was.

**Files to settle.** The button « Files to settle » of a tenant lists the files that may be a user's and may be a
thing's of its database, both having the number their `Owner` is: those stored with an `owner` and no `sealer`
([scans](scans.md#4-in-the-vault-by-parts)) that the user didn't store himself, as the history of the database says.
No export gives them, the end of an account leaves them, and the event `account-deleted` and the log name them
(tenant/kind/id). Give each to the user, and it is in his export and erased with his account, at once when that account
is deleted already; or to the thing, and it is no account's. The same by program: `GET` and `POST
/admin/databases/:tenant/files`, with `{"Kind": "scan", "Id": 65590, "Of": "user"}` or `"thing"`. The `GET` reads the
history of 1000 files at most and answers `Rows` and `After`: ask again with `?After=` until it is missing, even when
`Rows` is empty. A file that the user didn't store, dated before his account, is taken for the thing's and isn't listed:
look at those yourself when the accounts were imported after their files. Settle them before a
move: the history stays behind, so that the files a user stored himself before this version are then to settle too.

The admin's pages of the jobs, the files and the data take the tenant in their address (`?tenant=65537`), and read
the platform's without one. An app's own admin route does the same: its endpoint takes a `Tenant` in its query, and
its handler reads through `app.AdminIn(r, dict.Get("Tenant", q), r2 -> ...)`, `r2.Db` that tenant's database.

## 7. Backups

`cepheus backup --config cluster.toml /var/backups/cepheus` copies every database of the server while it serves, the
closed ones too, into a folder of the day; `cepheus restore` puts one back, alone: a tenant restored to last night
leaves the others as they are ([Cepheus's backups](https://www-celestial.github.io/cepheus/production.html#backups)).
Restore the platform's database with the tenants', or its tenants' rows (`Database`, `State`, `Schema`) may name
databases that are no more, or no more as they say.

## 8. Tests

```cesia norun
t = apptest.Start(App, settings = {TenantDatabases: "own"})?
u = t.SignUp({Email: "ana@example.com", Password: "correct horse 12", Name: "Ana"})?
t.TenantDb(u)?                                             (* her tenant's database; t.Db is the platform's *)
apptest.Isolated(App, modes = ["shared", "own"])?          (* each mode on an app of its own *)
```

`t.Make` and `t.Snapshot` write and read each kind in its home. Centauri's `tests/tenants.test.ce` and
`tests/admin.test.ce` run the pool, the closer, the waker and the move on forks; `examples/tenants/run.sh` runs five
tenants on a real server, each written, closed by `idle_close` and read again.

## 9. Where it comes from

A schema for each tenant and a command that migrates them one after the other: django-tenants. A pool that opens a
connection once for the fibers that ask at the same moment: Go's singleflight; that closes it once idle: HikariCP's
`idleTimeout`. A queue of jobs a tenant: Oban's prefixes. The sign-up in two steps, the second run again by its job: a
saga (Garcia-Molina and Salem 1987), its job written in the same group as the account, a transactional outbox.
