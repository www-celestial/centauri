# Changer le schéma sans rien arrêter

La tâche : les clients reçoivent un pays. Les clients créés avant qu'il existe reçoivent « FR », une seule fois,
qu'un seul processus démarre la nouvelle version ou dix au même moment, et pendant que l'ancienne version sert encore.
Puis un champ renommé, un autre qui change de type, un autre retiré, sans rien arrêter de l'app (l'application, le
serveur et ses pages). Le code est dans `src/app/migrate.ce`, ses tests dans `tests/migrate.test.ce` ; le changement de l'app des factures est
`Countries` dans `examples/invoices/src/invoices/module.ce`, vérifié par `isSchemaChangedWithoutAStop`.

Ce qu'il utilise : des champs ajoutés à un kind (une sorte de chose dans la base de données, comme les factures ou les
clients), sans migration (un programme qui change les données ou leur forme d'une version à l'autre) ;
`app.Migration`, `app.Fill` ; la manière *expand, then contract* (étendre, puis resserrer) ; et les changements d'un
champ (`app.Rename`, `app.Retype`, `app.Drop`, `app.Alter`).

## 1. Ce qui ne demande pas de migration

Un champ ou un kind ajouté est déclaré par Cepheus au démarrage (`Connect` déclare ce qui manque) : rien à écrire.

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

Le contrat prend le nouveau champ comme optionnel, avec une valeur par défaut. (Un contrat dit ce que prend chaque
endpoint, ce qu'il rend et le rôle qu'il demande ; il est lu par le serveur et par les pages. Un endpoint est une
adresse de l'API avec sa méthode HTTP, comme `POST /clients`.) Une page de l'ancienne version, qui ne l'envoie pas,
marche donc toujours (*never break user space* : ne jamais casser ce qui marche chez ceux qui s'en servent ;
`apptest.Surface` dit quand un changement casserait un client, un programme ou une page qui appelle l'API).

## 2. Une migration : les données qui bougent

```cesia norun
Countries = app.Migration("2026-11-26 clients get a country", app.Fill(Client, "Country", c -> "FR"))
Module = app.Module("invoices", (* ... *) migrations = [Countries])
```

- Une migration a un nom, unique et jamais réutilisé, et une exécution, `run(env)`, qui rend un `Ok` ou un `Err`.
- Les migrations tournent avant que l'app serve, dans l'ordre des modules et de leurs listes, **chacune une fois**. Le
  premier processus écrit son fait (`centauri_migration`, son nom unique ; un fait est une donnée de Cepheus, qui dit
  qu'une chose a un champ d'une valeur) et la lance ; les autres attendent son fait `done`. Un processus qui meurt en
  plein milieu la laisse au suivant, une fois son lease passé (un bail : le temps pendant lequel la migration reste à
  lui ; 60 s, renouvelé tant qu'elle tourne). Une migration qui échoue arrête le démarrage, avec son erreur, et tourne
  de nouveau au démarrage suivant (`isOnceAcrossProcesses`, `isTakenAgainAfterItsLease`, `isFailedThenRunAgain`).
- `app.Fill(kind, field, f)` donne le champ à chaque chose (*thing* dans le code) qui ne l'a pas, `f(thing)` étant sa
  valeur. Il écrit 500 choses par groupe (un groupe d'écritures, que Cepheus applique en entier ou pas du tout), chacune
  seulement si elle ne l'a toujours pas (`Expect`). Un client écrit entre-temps par la nouvelle version garde donc son
  propre pays (`isFilledWithoutOverwriting`). Relancé, il remplit ce qui reste : il supporte d'être lancé deux fois.
- `apptest.Start` les lance aussi : les tests d'une app tournent donc sur son schéma migré.

```java
// Spring Boot: Flyway, a file of SQL a version, its table flyway_schema_history, a lock of the database while it
// runs; the same expand and contract by hand, as every database without downtime asks
-- V7__clients_country.sql
ALTER TABLE client ADD COLUMN country varchar(2);
UPDATE client SET country = 'FR' WHERE country IS NULL;   -- one transaction over the whole table: batches by hand for a big one
```

## 3. Sans rien arrêter : étendre, puis resserrer

Une version qui change le schéma tourne un moment à côté de l'ancienne. Les workers de `cesia run --workers` (les
processus qui servent la même app) sont remplacés un par un après un `HUP` ; ou bien les serveurs, un par un, derrière
le load balancer (ce qui répartit les requêtes entre les serveurs). Un changement se fait donc par étapes,
chacune une version qui marche avec celle d'avant :

1. **Expand** (étendre) : ajouter le nouveau champ ; la nouvelle version l'écrit, le lit s'il est là, et prend une
   valeur par défaut quand il n'y est pas ; une migration remplit les anciennes choses.
2. Faire passer les lecteurs au nouveau champ : chaque version qui tourne désormais le lit.
3. **Contract** (resserrer) : ne plus écrire l'ancien champ. Ses faits restent dans l'historique de Cepheus.

## 4. Renommer un champ, changer son type, le retirer

Une migration peut changer un champ lui-même : `app.Rename`, `app.Retype`, `app.Drop` et `app.Alter`, dans les
`migrations` d'un module comme les autres. Elles sont faites quand la base de données s'ouvre, avant que les kinds
soient déclarés, chacune une seule fois : donnez-les à chaque démarrage, un changement déjà fait ne fait rien, et de dix
processus qui démarrent au même moment, un seul le fait pendant que les autres attendent.

```cesia norun
(* the kind now: City is Town, Zip an int, no more Fax *)
Client = app.Kind("client", {Tenant: data.Link(), Town: data.Text(), Zip: data.Int()})

Clients = app.Module("clients", kinds = [Client], migrations = [
  app.Rename(Client, "City", "Town"),
  app.Retype(Client, "Zip", z -> text.Number(z)),   (* or "int": a text read as a number *)
  app.Drop(Client, "Fax"),
])
```

Le kind est celui que l'app déclare maintenant : `Rename` nomme l'ancien nom du champ, `Drop` un champ que le kind n'a
plus. La fonction de `Retype` fait chaque nouvelle valeur à partir d'une ancienne (missing : pas de valeur ; un `Err`
arrête le démarrage, et le changement reprend où il s'est arrêté au suivant) ; le nom d'un type, `"text"`, `"int"`,
`"float"` ou `"bool"`, fait la conversion évidente. `app.Alter(Client, "Email")` change le reste d'un champ comme le
kind le déclare maintenant, `unique`, le `to` et le `onDelete` d'un lien, `within`, `search`, et vérifie ce qu'il
contient.

| | Cepheus | PostgreSQL, MySQL, MariaDB | SQLite |
|---|---|---|---|
| Rename | un groupe : la propriété garde son id et ses faits | `ALTER TABLE ... RENAME COLUMN` | de même |
| Retype | une nouvelle propriété remplie par groupes pendant que les écritures continuent, puis la bascule | une nouvelle colonne remplie par lots pendant que les écritures continuent, puis la bascule | de même ; la bascule refait la table |
| Drop | retiré tout de suite, ses faits balayés, gardés dans l'historique | `ALTER TABLE ... DROP COLUMN` | de même |

En SQL, un renommage et un retrait sont faits dans la transaction du schéma, sous son verrou ; la colonne d'audit d'un
champ renommé est renommée avec lui, et celle d'un champ retiré reste, l'historique de ses valeurs. Un type change comme
[pgroll](https://github.com/xataio/pgroll) le change (étendre, puis resserrer) : une colonne du nouveau type à côté de
l'ancienne, remplie par lots par la fonction, chaque ligne écrite seulement si son ancienne valeur est encore celle
lue, pour qu'une écriture de l'ancienne version pendant ce temps ne soit jamais perdue : un passage suivant prend les
lignes écrites depuis. Puis la bascule, en une transaction qui arrête un instant les écritures de la table : les
dernières lignes converties, l'ancienne colonne retirée et la nouvelle qui prend son nom. Le `ALTER TABLE` de SQLite ne
change le type d'aucune colonne : sa bascule refait la table, comme [sa documentation](https://sqlite.org/lang_altertable.html)
le dit (section 7). Un seul processus remplit, sous un bail de 30 secondes dans la table `centauri_changes` ; les autres
attendent sa bascule, ou prennent le bail d'un processus mort. En SQL un champ de plusieurs valeurs garde son type :
étendez-le puis resserrez-le à la main (section 3).

Une version de l'app plus ancienne que sa base s'arrête à son démarrage, avec ce que son champ est devenu :
`client/City was renamed client/Town (a change of the schema): this program's schema is older than the database's:
start it with the new one`. Un processus de l'ancienne version qui tourne encore garde un champ renommé sur Cepheus (la
propriété est la même) ; en SQL son prochain appel sur une colonne qui n'est plus là reçoit les mêmes mots. Déployez
donc la nouvelle version, puis arrêtez l'ancienne (`cesia run --workers` remplace ses workers après un `HUP`).

Un kind déclaré avec un champ d'un autre type que celui de la base, sans son `Retype`, arrête le démarrage (`declared
already as another kind of property` sur Cepheus) : Centauri ajoute quel changement donner. Gardez un seul `Retype` par
champ : il convertit vers ce que le kind déclare maintenant. Les tests sont `isChangedOnCepheus`, `isChangedOnSqlite`
et `isFilledOnceWhileWritten`. Construit sur `RenameField`, `AlterField` et `RemoveField` de Django (BSD), pgroll
(Apache-2.0), la copie en ligne de gh-ost (MIT), et le changement de schéma en ligne de F1 (Rae et al., VLDB 2013),
comme les changements de Cepheus lui-même.

Ensuite : [Se connecter avec Google](google.md).
