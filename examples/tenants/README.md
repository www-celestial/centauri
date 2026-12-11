# A database for each tenant

The notes of each team, in a database of Cepheus of its own; the accounts and the teams in the platform's. `app.ce` is
the app of a shared database, with one setting more, `TenantDatabases = "own"` (its default here): its routes read
`r.Db`, which is the database of the caller's team. The app adds that database (`t-<id>`) at the team's sign-up,
opens it at its first request, and closes it when nobody has used it for `APP_TENANT_IDLE` seconds; the server then
closes it too (`idle_close`), and opens it again at the next request.

## Run it

From Centauri's checkout, which puts its deps in place (Cepheus, and Centauri from the checkout):

```sh
tools/example.sh examples/tenants
examples/tenants/run.sh
```

`run.sh` starts a server of Cepheus in a folder of its own, the app on it, signs up 5 teams, writes and reads a note
in each, waits until the server has closed their 5 databases, reads the notes again (each team its own, and only its
own), prints `5 tenants: ok`, and stops both. `CESIA` and `CEPHEUS` name the commands when they are not on the PATH;
`DB_PORT` and `APP_PORT` the ports (7490 and 8490).

## What the server needs

- A database for the platform (here `platform`), whose URL the app takes in `APP_DATABASE_URL`; the tenants'
  databases are named from it, its path becoming `t-<id>`.
- A token for the app that writes the platform's database and every tenant's: `--database platform=write --database
  't-*=write'` (`APP_CEPHEUS_TOKEN`).
- An admin's token that adds and drops the tenants' databases, through a connection to the platform's, which it reads:
  `--database platform=read --admin` (`APP_CEPHEUS_ADMIN_TOKEN`).
- `idle_close` in `[storage]`, for a server of many tenants: a database nobody holds is closed after that many seconds.

The book's chapter [A database for each tenant](../../docs/book/tenants.md) says the rest: the homes of the kinds, the
migrations of each tenant, the page « Databases » of the admin, and moving a tenant to another server.
