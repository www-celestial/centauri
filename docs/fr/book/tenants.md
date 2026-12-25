# Une base par tenant

La tâche : donner à chaque tenant (un cabinet des factures, un client d'un SaaS) une base à lui sur le serveur de
Cepheus, à côté de celle de la plateforme, qui garde les comptes ; l'ouvrir à sa première requête, la fermer quand
personne ne s'en sert, lancer ses jobs à leur heure, la déplacer sur un autre serveur, la sauvegarder et la restaurer
seule. L'exemple est `examples/tenants`. Le code est `src/app/tenants.ce` (le pool, le fermeur, le réveil, le
déplacement), `src/app/migrate.ce` (`MigrateTenant`) et `src/admin/pages/databases.ce` (la page « Bases de données »).

Ce qu'elle utilise : `APP_TENANT_DATABASES=own` ; le `home` d'`app.Module` et d'`app.Kind` ; `r.Db` et `r.Platform` ;
`app.TenantDb`, `app.EachTenant`, `app.ForTenant`, `app.AdminIn` ; côté Cepheus, un jeton pour `t-*`, un jeton
d'admin, `idle_close`, `cepheus db list --details` et `cepheus backup` ; `apptest.Start(App, settings =
{TenantDatabases: "own"})` et `apptest.Isolated(App, modes = ["shared", "own"])`.

![L'app lit la base de la plateforme (r.Platform) et celle du tenant de l'appelant (r.Db), celle de chaque tenant sur le même serveur de Cepheus, fermée quand personne ne s'en sert et rouverte à sa requête suivante](images/tenants-databases.svg)

## 1. Une base pour tous, ou une chacun

Par défaut (`shared`), les choses de tous les tenants sont dans une base, chacune avec son `Tenant`, et `app.Own` tient
chaque tenant à ce qui est à lui ([s'inscrire et se connecter](sign-up.md)) : le plus simple, et le bon choix pour la
plupart des apps. Choisissez `own` quand les données d'un tenant doivent être à part : un contrat ou une loi qui le
demande, un tenant à restaurer seul depuis la sauvegarde de la nuit, à remettre entier quand il part, ou à déplacer
sur un serveur à lui quand il grandit. Cela coûte une connexion par tenant ouvert, les migrations des tenants passent
dans chaque base, et une recherche à travers les tenants ouvre chacun.

C'est Cepheus seulement : avec un `APP_DATABASE_URL` de PostgreSQL, MySQL ou SQLite, l'app ne démarre pas, et dit
pourquoi (`APP_TENANT_DATABASES=own needs Cepheus: APP_DATABASE_URL is postgres.`). Sans serveur (en dev, dans les
tests), la base de chaque tenant est une fourche en mémoire, `fork:/t-<id>`, gardée pour le processus.

## 2. Les réglages

| réglage | valeurs | ce qu'il fait |
|---|---|---|
| `APP_TENANT_DATABASES` | `shared` (défaut), `own` | une base pour tous ; ou une chacun, `t-<id>` sur le serveur de la plateforme |
| `APP_CEPHEUS_ADMIN_TOKEN` | un jeton de Cepheus | celui de l'admin, qui ajoute et supprime les bases des tenants |
| `APP_TENANT_IDLE` | secondes (600) | combien de temps la connexion d'un tenant reste ouverte une fois que personne ne s'en sert |
| `APP_TENANTS_AT_ONCE` | 1 à 1000 (8) | les tenants qu'`app.EachTenant` et les recherches de l'admin ouvrent à la fois |

Le fermeur passe toutes les 30 secondes, ou toutes les `APP_TENANT_IDLE` secondes quand c'est plus court (une seconde
au moins).

## 3. Côté Cepheus

La base de la plateforme est celle que nomme `APP_DATABASE_URL` (`cepheus://127.0.0.1:7400/platform`) ; celle de
chaque tenant est `t-<id>` sur le même serveur, la même URL avec un autre chemin. Deux jetons :

```text
cepheus token add app  --database platform=write --database 't-*=write' --config cluster.toml   # APP_CEPHEUS_TOKEN
cepheus token add boss --database platform=read --admin --config cluster.toml                    # APP_CEPHEUS_ADMIN_TOKEN
```

Celui de l'app écrit dans la base de la plateforme et dans chaque `t-*` ; celui de l'admin ajoute et supprime les
bases, et lit celle de la plateforme, où sa connexion s'ouvre. Avec beaucoup de tenants, `idle_close = 300` dans le
`[storage]` de `cluster.toml` ferme aussi sur le serveur une base qu'aucune connexion ne tient, 300 secondes après
(sur un serveur seul, pas sur un réplica ni dans un cluster Raft) ; elle se rouvre à la connexion suivante. `cepheus
db list --details` donne de chaque base son état (ouverte ou fermée), son dernier usage, sa taille et sa dernière
sauvegarde ; la page « Bases de données » lit la même chose, par `cepheus.ListDatabases`.

## 4. `r.Db`, `r.Platform`, et le home de chaque kind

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

Une route d'un module des tenants a `r.Db`, la base du tenant de l'appelant, et `r.Platform`, celle de la plateforme ;
un kind vit où le dit le `home` de son module, sauf s'il nomme le sien :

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

Avec une base pour tous, `r.Db` et `r.Platform` sont la même base, et le même code tourne. Les comptes, l'admin, les
flags et les webhooks sont des modules de home `"platform"` : le `r.Db` de leurs routes est celle de la plateforme. Les
jobs, les fichiers, les clés d'idempotence et les passages des migrations sont de `"both"` : chaque base a les siens.
Les règles d'un module vivent là où vivent ses kinds : la base de chaque tenant définit les règles de ses modules à
chaque ouverture, comme l'app définit celles de la plateforme à chaque démarrage. Un lien typé (`data.Link(to =
"plan")`) d'un kind d'un home vers un kind de l'autre ne pourrait jamais tenir : l'app ne démarre pas, et le nomme ;
prenez `data.Link()` sans `to`. Le kind d'une personne d'une app (`auth.Module(person = ...)`) est de home
`"platform"` (ou `"both"`) : son profil est celui du compte ; un kind du home des tenants arrête le démarrage.

## 5. La base d'un tenant, depuis son inscription

- **L'inscription.** Le compte et le tenant sont écrits dans la base de la plateforme, le tenant `making`, avec un job
  qui le termine, dans le même groupe ; la deuxième étape ajoute `t-<id>` par le jeton d'admin, y écrit ce que garde
  l'inscription de l'app, et rend le tenant `ready`. Une étape qui échoue est relancée par son job ; en attendant, les
  requêtes du tenant reçoivent 503, `This space is being prepared`.
- **La première requête.** Le pool ouvre la base du tenant une fois, quelles que soient les requêtes qui la demandent
  au même moment, définit ses règles, passe les migrations des tenants qu'elle n'a pas passées (son `Schema` dit la
  dernière), puis sert.
- **Personne ne s'en sert.** `APP_TENANT_IDLE` secondes après sa dernière requête, son dernier job ou son dernier écran
  en direct, le fermeur ferme sa connexion ; la requête suivante la rouvre. Un téléchargement compte jusqu'à son dernier
  morceau : le tenant reste ouvert tant qu'un lecteur lent le prend, et jusqu'à `APP_TIMEOUT` secondes (60) sans un
  morceau pris, pour qu'un lecteur arrêté ne retienne rien longtemps. Le déplacement d'un tenant ne l'attend pas : le
  téléchargement est coupé, et reprend par son `Range`.
- **Un job arrive à son heure.** Chaque tenant ouvert lance ses jobs comme la plateforme les siens, sous le même
  `APP_JOB_WORKERS`, que `own` veut au-dessus de 0 : les jobs d'un tenant tournent dans les processus qui l'ont ouvert.
  Un tenant fermé garde l'heure de son prochain job (`WakeAt`, sur le tenant de la plateforme) ; le réveil l'ouvre
  alors. Une planification (`jobs.Every`) tourne sur la base de la plateforme : `app.EachTenant(env, (tenant, db) ->
  ...)` passe par les tenants, `APP_TENANTS_AT_ONCE` à la fois.
- **Une page publique d'un tenant** (un lien envoyé par mail, le webhook d'un partenaire) connaît son tenant par son
  URL : `app.ForTenant(tenant, r)` donne `r` avec le `Db` de ce tenant. L'adresse d'une image nomme son tenant
  (`?Tenant=65537`), que couvre sa signature.
- **La fin d'un compte** efface ce qui est à la personne dans la base de chaque tenant, ceux qu'elle a quittés aussi,
  et son export donne une section par tenant dont elle est membre ou où quelque chose est à elle : la base de chaque
  tenant est lue, `APP_TENANTS_AT_ONCE` à la fois pour un effacement.

## 6. La page « Bases de données »

La page « Bases de données » du super-admin donne une ligne par tenant : sa base, son état (en création, prête, en
déplacement), si ce processus l'a ouverte, son dernier usage, sa taille et sa dernière sauvegarde comme son serveur les
donne (rien pour une fourche, comme ici), et la dernière de ses migrations. Une ligne l'ouvre ou la ferme tout de
suite, et la déplace.

![La page « Bases de données » des factures avec une base par tenant : cinq cabinets, trois ouverts, deux fermés](images/admin-databases.png)

Déplacer un tenant sur un autre serveur de Cepheus : donnez l'URL d'une base de ce serveur que lit le jeton d'admin
(`cepheus://10.0.4.12:7400/platform`) ; son chemin devient `t-<id>`. Le tenant est `moving` aussitôt (ses requêtes
reçoivent 503), un job de la plateforme copie chaque chose avec son numéro, si bien que les liens des choses de la
plateforme vers lui et les siens vers elles restent justes (`data.Copy` ; les champs que donnent des règles y sont
redonnés par elles), son `Database` devient la nouvelle URL, et l'ancienne base est supprimée ; une copie qui échoue
jette la nouvelle et laisse le tenant où il était. Avec plusieurs processus, chacun suit les déplacements à chaque
passage de son fermeur : un tenant `moving`, ou dont la base n'est plus là où il l'a ouverte, n'y prend plus de
requête et se ferme dès que rien ne le tient. Sur un serveur, le job attend d'abord deux de ces passages (une minute) :
une requête ou un job d'un autre processus qui écrit encore dans le tenant après eux peut être perdu. Un tenant qu'une
requête ou un job du processus du job tient encore après un passage n'est pas déplacé : le job échoue, le tenant prêt
là où il était.

**Les fichiers à trancher.** Le bouton « Fichiers à trancher » d'un tenant liste les fichiers qui peuvent être à un
utilisateur ou à une chose de sa base, tous deux ayant le numéro de leur `Owner` : ceux gardés avec un `owner` et sans
`sealer` ([les scans](scans.md#4-dans-le-vault-par-parties)), et que l'utilisateur n'a pas gardés lui-même d'après
l'historique de la base. Aucun export ne les donne, la fin d'un compte les laisse, et l'événement `account-deleted` et
le log les nomment (tenant/kind/id). Donnez chacun à l'utilisateur, et il est dans son export et effacé avec son compte,
tout de suite quand ce compte est déjà supprimé ; ou à la chose, et il n'est dans aucun compte. La même chose par
programme : `GET` et `POST /admin/databases/:tenant/files`, avec `{"Kind": "scan", "Id": 65590, "Of": "user"}` ou
`"thing"`. Le `GET` lit l'historique de 1000 fichiers au plus et répond `Rows` et `After` : redemandez avec `?After=`
jusqu'à ce qu'il manque, même quand `Rows` est vide. Un fichier que l'utilisateur n'a pas gardé lui-même, daté d'avant son
compte, est pris pour celui de la chose et n'est pas listé : regardez ceux-là vous-même quand les comptes ont été importés
après leurs fichiers. Tranchez-les avant un déplacement : l'historique reste derrière, et les fichiers qu'un utilisateur a gardés
lui-même avant cette version sont alors à trancher aussi.

Les pages de l'admin des jobs, des fichiers et des données prennent le tenant dans leur adresse (`?tenant=65537`), et
lisent celle de la plateforme sans lui. Une route d'admin de l'app fait de même : son endpoint prend un `Tenant` dans
sa query, et son handler lit par `app.AdminIn(r, dict.Get("Tenant", q), r2 -> ...)`, `r2.Db` la base de ce tenant.

## 7. Sauvegardes

`cepheus backup --config cluster.toml /var/backups/cepheus` copie chaque base du serveur pendant qu'il sert, les
fermées aussi, dans un dossier du jour ; `cepheus restore` en remet une, seule : un tenant restauré à la nuit dernière
laisse les autres comme ils sont ([les sauvegardes de Cepheus](https://www-celestial.github.io/cepheus/production.html#backups)).
Restaurez la base de la plateforme avec celles des tenants, sinon les lignes de ses tenants (`Database`, `State`,
`Schema`) peuvent nommer des bases qui ne sont plus, ou plus comme elles le disent.

## 8. Tests

```cesia norun
t = apptest.Start(App, settings = {TenantDatabases: "own"})?
u = t.SignUp({Email: "ana@example.com", Password: "correct horse 12", Name: "Ana"})?
t.TenantDb(u)?                                             (* her tenant's database; t.Db is the platform's *)
apptest.Isolated(App, modes = ["shared", "own"])?          (* each mode on an app of its own *)
```

`t.Make` et `t.Snapshot` écrivent et lisent chaque kind dans son home. Les `tests/tenants.test.ce` et
`tests/admin.test.ce` de Centauri font tourner le pool, le fermeur, le réveil et le déplacement sur des fourches ;
`examples/tenants/run.sh` fait tourner cinq tenants sur un vrai serveur, chacun écrit, fermé par `idle_close` et relu.

## 9. D'où ça vient

Un schéma par tenant et une commande qui les migre l'un après l'autre : django-tenants. Un pool qui ouvre une
connexion une fois pour les fibres qui la demandent au même moment : le singleflight de Go ; qui la ferme une fois
inutilisée : l'`idleTimeout` de HikariCP. Une file de jobs par tenant : les préfixes d'Oban. L'inscription en deux
étapes, la seconde relancée par son job : une saga (Garcia-Molina et Salem 1987), son job écrit dans le même groupe que
le compte, une boîte d'envoi transactionnelle (transactional outbox).
