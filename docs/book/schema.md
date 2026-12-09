# Change the schema without a stop

The task: the clients get a country; the clients made before it existed get "FR", once, whether one process starts
the new version or ten at the same moment, and while the old version still serves; then a field renamed, one of another
type and one dropped, without a stop. The code is `src/app/migrate.ce`, its tests `tests/migrate.test.ce`; the
invoices' change is `Countries` in `examples/invoices/src/invoices/module.ce`, checked by `isSchemaChangedWithoutAStop`.

What it uses: fields added to a kind (no migration), `app.Migration`, `app.Fill`, the way of *expand, then contract*,
and the changes of a field (`app.Rename`, `app.Retype`, `app.Drop`, `app.Alter`).

## 1. What needs no migration

A field or a kind added is declared by Cepheus at the start (`Connect` declares what is missing): nothing to write.

```cesia norun hide=code
(* For the check of this page: the packages its code uses, and the names it takes from the invoices of
   examples/invoices, unknown here. *)
use deps/www-celestial/centauri/src/app
use deps/www-celestial/centauri/src/app/data
use deps/www-celestial/cepheus/cesia/cepheus
use std/check
use std/text
```

```cesia norun
Client = app.Kind("client", {Tenant: cepheus.Link(), Name: cepheus.Text(), (* ... *) City: cepheus.Text(), Overdue: cepheus.Bool(), Country: cepheus.Text()})
ClientIn = check.Record({Name: check.Text(1, 120), Email: check.Email(), City: check.Text(0, 80, optional = true, default = ""),
  Country: check.Text(2, 2, optional = true, default = "FR")})
```

The contract takes the new field as optional, with a default: a page of the old version, which doesn't send it, still
works (*never break user space*; `apptest.Surface` says when a change would break a client).

## 2. A migration: the data that moves

```cesia norun
Countries = app.Migration("2026-11-26 clients get a country", app.Fill(Client, "Country", c -> "FR"))
Module = app.Module("invoices", (* ... *) migrations = [Countries])
```

- A migration has a name, unique and never reused, and a run, `run(env)`, an `Ok` or an `Err`.
- They run before the app serves, in the order of the modules and of their lists, **each once**: the first process
  writes its fact (`centauri_migration`, its name unique) and runs it, the others wait for its fact `done`; a process
  that dies in its middle leaves it to the next once its lease passes (60 s, renewed while it runs); one that fails
  stops the start, with its error, and runs again at the next start (`isOnceAcrossProcesses`,
  `isTakenAgainAfterItsLease`, `isFailedThenRunAgain`).
- `app.Fill(kind, field, f)` gives the field to each thing that lacks it, `f(thing)` its value, 500 things a group, each
  only if it still lacks it (`Expect`): a client written meanwhile by the new version keeps its own country
  (`isFilledWithoutOverwriting`). Run again, it fills what is left: it bears being run twice.
- `apptest.Start` runs them too, so the tests of an app run on its migrated schema.

```java
// Spring Boot: Flyway, a file of SQL a version, its table flyway_schema_history, a lock of the database while it
// runs; the same expand and contract by hand, as every database without downtime asks
-- V7__clients_country.sql
ALTER TABLE client ADD COLUMN country varchar(2);
UPDATE client SET country = 'FR' WHERE country IS NULL;   -- one transaction over the whole table: batches by hand for a big one
```

## 3. Without a stop: expand, then contract

A version that changes the schema runs beside the old one for a moment (the workers of `cesia run --workers` are
replaced one by one after a `HUP`, or the servers one by one behind the load balancer). So a change goes in steps, each
a version that works with the one before:

1. **Expand**: add the new field; the new version writes it, reads it if it is there, and takes a default when it is
   not; a migration fills the old things.
2. Move the readers to the new field: every version that runs now reads it.
3. **Contract**: stop writing the old field. Its facts stay in the history of Cepheus.

## 4. Rename a field, change its type, drop it

A migration can change a field itself: `app.Rename`, `app.Retype`, `app.Drop` and `app.Alter`, in a module's
`migrations` as the others. They are made when the database opens, before the kinds are declared, each once: give them
at every start, a change done does nothing, and of ten processes that start at the same moment one makes it while the
others wait.

```cesia norun
(* the kind now: City is Town, Zip an int, no more Fax *)
Client = app.Kind("client", {Tenant: data.Link(), Town: data.Text(), Zip: data.Int()})

Clients = app.Module("clients", kinds = [Client], migrations = [
  app.Rename(Client, "City", "Town"),
  app.Retype(Client, "Zip", z -> text.Number(z)),   (* or "int": a text read as a number *)
  app.Drop(Client, "Fax"),
])
```

The kind is the one the app declares now: `Rename` names the field's former name, `Drop` a field the kind no longer
has. `Retype`'s function makes each new value from an old one (missing: no value; an `Err` stops the start, and the
change goes on from where it stopped at the next); the name of a type, `"text"`, `"int"`, `"float"` or `"bool"`, makes
the obvious conversion. `app.Alter(Client, "Email")` changes the rest of a field as the kind declares it now, `unique`,
a link's `to` and `onDelete`, `within`, `search`, and checks what it holds against it.

| | Cepheus | PostgreSQL, MySQL, MariaDB | SQLite |
|---|---|---|---|
| Rename | one group: the property keeps its id and its facts | `ALTER TABLE ... RENAME COLUMN` | the same |
| Retype | a new property filled in groups while the writes go on, then switched | a new column filled in batches while the writes go on, then switched | the same; the switch makes the table again |
| Drop | retired at once, its facts swept, kept in the history | `ALTER TABLE ... DROP COLUMN` | the same |

On SQL, a rename and a drop are made in the transaction of the schema, under its lock; the audit column of a renamed
field is renamed with it, and that of a dropped one stays, the history of its values. A type changes as
[pgroll](https://github.com/xataio/pgroll) changes it (expand, then contract): a column of the new type beside the old
one, filled in batches by the function, each row written only if its old value is still the one read, so that a write
of the old version meanwhile is never lost: a pass after takes the rows written since. Then the switch, in one
transaction that stops the table's writes for a moment: the last rows converted, the old column dropped and the new one
given its name. SQLite's `ALTER TABLE` changes no column's type: its switch makes the table again, as
[its documentation](https://sqlite.org/lang_altertable.html) says (section 7). One process fills, under a lease of 30
seconds in the table `centauri_changes`; the others wait for its switch, or take the lease of one that died. On SQL a
field of many values keeps its type: expand and contract it by hand (section 3).

A version of the app older than its database stops at its start, told what became of its field:
`client/City was renamed client/Town (a change of the schema): this program's schema is older than the database's:
start it with the new one`. A process of the old version that still runs keeps a renamed field on Cepheus (the property
is the same); on SQL its next call on a column that is gone gets the same words. So roll the new version out, and stop
the old one (`cesia run --workers` replaces its workers after a `HUP`).

A kind declared with a field of another type than the database's, without its `Retype`, stops the start
(`declared already as another kind of property` on Cepheus): Centauri adds which change to give. Keep one `Retype` of a
field: it converts to what the kind declares now. The tests are `isChangedOnCepheus`, `isChangedOnSqlite` and
`isFilledOnceWhileWritten`. Built on Django's `RenameField`, `AlterField` and `RemoveField` (BSD), pgroll (Apache-2.0),
gh-ost's online copy (MIT), and F1's online schema change (Rae et al., VLDB 2013), as Cepheus's own changes are.

Next: [Sign in with Google](google.md).
