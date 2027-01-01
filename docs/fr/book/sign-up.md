# S'inscrire et se connecter

La tâche : quelqu'un crée un compte pour son cabinet et en devient l'owner (le propriétaire). Il invite un comptable,
qui s'inscrit avec l'invitation et rejoint le cabinet. Chacun se connecte avec son e-mail et son mot de passe, voit
ses sessions (une session est le temps où un utilisateur reste connecté), se déconnecte de l'une ou de toutes. Et
personne n'entre en devinant, par un bot (un programme qui se fait passer pour un visiteur) ou depuis un autre site.
Sur Centauri, c'est une ligne de l'app (l'application, le serveur et ses pages), `auth.Module()`, et des réglages. Ce
chapitre dit ce qu'elle fait, et comment la changer. Le code est dans `src/auth/`, ses tests dans
`tests/auth.test.ce`, et l'app des factures s'en sert dans `examples/invoices`.

Ce qu'il utilise :

- Argon2id (la fonction qui calcule l'empreinte d'un mot de passe) ;
- des sessions faites d'un token (un jeton : un texte secret qui prouve un droit) coupé en deux ;
- le cookie (un petit texte que le navigateur garde et renvoie à chaque requête) `__Host-sid` ;
- les tenants (un tenant est un client de la plateforme, comme un cabinet ou une entreprise, avec ses données à lui),
  plusieurs ou un seul ;
- l'inscription ouverte, sur invitation ou fermée ;
- les rôles ;
- la déconnexion partout ;
- les limites (le nombre de requêtes permis dans un temps donné), les blocages ;
- la preuve de travail (proof of work : un petit calcul que le navigateur doit faire avant d'envoyer, qui coûte cher à
  un robot) ;
- le champ piège (un champ caché du formulaire, que seul un bot remplit) ;
- CSRF (cross-site request forgery : une requête envoyée par la page d'un autre site, avec le cookie de
  l'utilisateur) ;
- les headers de sécurité (les en-têtes que porte chaque réponse HTTP).

## 1. Le module des comptes

```cesia norun hide=code
(* For the check of this page: the packages its code uses, and the names it takes from the invoices of
   examples/invoices, unknown here. *)
use deps/www-celestial/centauri/src/api
use deps/www-celestial/centauri/src/app
use deps/www-celestial/centauri/src/app/data
use deps/www-celestial/centauri/src/apptest
use deps/www-celestial/centauri/src/auth
use std/bug
use std/check
use std/crypto
use std/io
use std/result
use std/sys
use std/test
use std/value
use std/json
Roles = json.Parse("{}")!
Hello = json.Parse("{}")!
ana = json.Parse("{}")!
invoices = json.Parse("{}")!
status = json.Parse("{}")!
db = missing   (* of an app *)
```

```cesia norun
App = app.Of([auth.Module(), invoices.Module], name = "invoices", roles = Roles, defaults = {MemberRoles: "accountant"})
```

Il sert le contrat `api.Accounts` (package api, `src/api/auth.ce`), qu'une page lit comme tout autre. Un contrat dit ce
que prend un endpoint (une adresse de l'API avec sa méthode HTTP, comme `POST /clients`), ce qu'il rend et le rôle
qu'il demande ; il est lu par le serveur et par les pages :

| endpoint | ce qu'il fait |
|---|---|
| `POST /auth/signup` | crée un compte et le connecte ; dans une app à plusieurs tenants, crée aussi son tenant, dont il est l'owner |
| `POST /auth/signin` | connecte : un cookie de session revient |
| `POST /auth/signout`, `/auth/signout-all` | termine cette session, ou toutes les sessions de l'utilisateur |
| `GET /auth/me`, `/auth/sessions`, `DELETE /auth/sessions/:id` | qui est connecté, ses sessions, en terminer une |
| `POST /auth/password` | un nouveau mot de passe : l'ancien est demandé, les autres sessions sont terminées |
| `GET /auth/challenge` | un défi de preuve de travail, quand il en faut un |
| `GET /auth/members`, `POST /auth/invites`, `PUT /auth/members/:id/roles`, `DELETE /auth/members/:id`, `POST /auth/members/:id/reset` | les membres du tenant, pour ses admins |
| `POST /auth/join`, `GET /auth/tenants`, `POST /auth/tenant` | prendre une invitation avec un compte, les tenants de l'utilisateur, entrer dans un autre |

Une app qui demande plus à l'inscription le dit dans son contrat, `SignUp = api.SignUpOf({Phone: check.Text(6, 20)})`,
et le donne au module, `auth.Module(signUp = SignUp, facts = f)`. `f(user, tenant, x)` rend les faits (les données de
Cepheus : chacun dit qu'une chose a un champ d'une valeur) qu'elle écrit dans le même groupe que le compte (un groupe
d'écritures, que Cepheus applique en entier ou pas du tout). Le compte et les faits de l'app existent ensemble, ou
aucun des deux.

## 2. Les mots de passe

Un mot de passe n'est gardé que par son hash (une empreinte : un nombre calculé à partir d'un texte, d'où on ne peut
pas revenir au texte) Argon2id (RFC 9106 ; les réglages de libsodium, une bibliothèque de cryptographie : 64 MiB,
2 passes), soit environ 65 ms d'un cœur. Les hashs se calculent sur des threads (des fils d'exécution) à eux, au plus
`APP_HASH_SLOTS` à la fois (2 par défaut), chacun avec au plus 64 autres qui attendent. Un flot de connexions prend donc
une mémoire bornée, et reçoit un 503 (le code HTTP « service indisponible ») au-delà. Un mot de passe a de
`APP_PASSWORD_MIN` (12 par défaut) à 128 octets, et aucune règle de composition (NIST SP 800-63B, 5.1.1.2, n'en
conseille aucune). Un login (l'identifiant de connexion) qui n'existe pas est vérifié contre le hash d'un mot de passe
tiré au hasard : il prend donc autant de temps, et reçoit la même réponse. Le temps et les mots d'une réponse ne disent
à personne quels comptes existent (`isUnknownLoginAnsweredAsAWrongPassword`).

Un nouveau mot de passe, à l'inscription, à un changement ou à une réinitialisation, est aussi refusé quand il fait
partie des mots de passe qui ont fuité ailleurs, ceux qu'un attaquant essaie en premier (NIST SP 800-63B, 5.1.1.2 ;
OWASP ASVS 5.0, 6.2.12) : un 422, son champ disant « Ce mot de passe figure dans une liste de mots de passe divulgués :
choisissez-en un autre. » `APP_BREACHED` dit contre quoi :

- `hibp`, le défaut en prod : l'API par plage (range API) de Have I Been Pwned, un service qui recense les mots de
  passe fuités. Elle ne reçoit que les 5 premiers chiffres hexadécimaux du SHA-1 du mot de passe (une empreinte de
  40 chiffres), rien d'autre, et répond tous les hashs qui commencent ainsi, avec de faux hashs en plus
  (`Add-Padding`) pour que la taille de sa réponse ne dise rien non plus : c'est le k-anonymat (Junade Ali, 2018 ;
  Li, Pal, Ali, Sullivan, Chatterjee et Ristenpart, « Protocols for Checking Compromised Credentials », CCS 2019). Elle
  répond en `APP_BREACHED_TIMEOUT` (2 000 ms), sinon `APP_BREACHED_FAIL` décide : `allow` (le défaut : le mot de passe
  est pris, un avertissement dans le journal et la métrique `centauri_breached_total{result="unchecked"}`) ou `refuse`
  (un 503 : réessayez dans un moment). `APP_BREACHED_URL` nomme un miroir propre à l'app.
- `file:CHEMIN` : une liste propre à l'app, lue une fois au démarrage, un mot de passe par ligne ou le SHA-1 de l'un en
  hexadécimal (`HASH` ou `HASH:NOMBRE`, comme les fichiers de Pwned Passwords), `#` pour un commentaire ; un mot de
  passe est aussi vérifié en minuscules, sans espaces autour.
- `off`, le défaut en dev et en test.

Un refus fait un événement `breached` ; la métrique compte `found` (trouvé), `clean` (propre) et `unchecked` (pas
vérifié).

```cesia norun
defn isRefusedByAList()
  path = "$(test.Temp())/leaked.txt"
  sys.Write(path, "# passwords that leaked\ncorrect horse 12\n")?
  t = apptest.Start(App, settings = {Breached: "file:$path"})?
  got = t.Anyone().Call(api.SignUp, {Email: "ana@example.com", Password: "correct horse 12", Name: "Ana"})
  result.IsErr(got) and got.Error.Status == 422 and got.Error.Fields.Password != ""
end
```

Après chaque changement de la façon dont un compte se connecte, son utilisateur reçoit un mail qui dit ce qui a changé,
et quoi faire si ce n'était pas lui : un mot de passe changé ou remis par une réinitialisation, TOTP activé ou retiré,
de nouveaux codes de secours, un code de secours utilisé, une passkey ajoutée ou retirée, les facteurs remis à zéro
par un administrateur. Le mail, dans la langue de l'utilisateur, porte un lien qui fixe un nouveau mot de passe (il vit
`APP_RESET_TIME`, et met fin à toutes les sessions quand il sert), puis demande de remettre le second facteur. C'est un
job (une tâche de fond : `centauri.changed`, réessayé tant que le mail échoue) écrit avec le changement, pour qu'aucun
changement ne parte sans son mail ; son texte est le `Mails.Changed` du module, qu'une app remplace comme les autres.

## 3. Les sessions

Le cookie est `id.secret` : `id` est la chose (*thing* dans le code) de la session dans Cepheus, `secret` 32 octets
tirés au hasard par le noyau. La base de données ne garde que le hash BLAKE2b du secret : une copie volée de la base
n'ouvre donc aucune session (`isNoSecretKept`). Une requête lit la session par son id (dans la mémoire du programme),
calcule le hash du secret et compare en temps constant. Il n'y a aucune recherche par la valeur du secret, qu'une
mesure du temps pourrait apprendre.

Chaque processus garde ensuite ce qu'il a lu, pendant `APP_SESSION_CACHE` secondes (2 par défaut, jusqu'à 60 ; 0 ne
garde rien), dans l'état qui compte aussi ses limites. Les requêtes suivantes de cette session, pendant ces secondes, ne
lisent rien dans la base, et leur session et toutes leurs limites sont lues et comptées dans des tables du processus,
celles de std/fiber, sans message à son état. La clé sous laquelle c'est gardé est le BLAKE2b du cookie entier : une recherche par cette clé
ne dit donc rien du secret par son temps. Un cookie fait à la main, ou un id volé avec un autre secret, est un cookie
jamais vu : il est lu dans la base comme avant, et refusé (`isForgedCookieNobodyBesideAKeptOne`). Un cookie qui ne
nomme personne est gardé comme « personne » : un navigateur qui continue d'envoyer une session terminée ne coûte pas
de lecture non plus. Le temps qu'un changement met à être vu :

| un changement | dans le serveur qui l'a fait, chacun des workers de `--workers` (les processus qui servent la même app) | dans un autre serveur, ou écrit directement dans Cepheus |
|---|---|---|
| la déconnexion, la déconnexion partout, une session terminée, un nouveau mot de passe | à la requête suivante | en `APP_SESSION_CACHE` secondes au plus |
| un rôle donné ou retiré, un membre sorti, un utilisateur désactivé ou fait super-admin (l'administrateur de toute la plateforme, au-dessus des tenants), par les routes (un endpoint et la fonction qui y répond) des comptes | à la requête suivante | en `APP_SESSION_CACHE` secondes au plus |
| la fin de la session elle-même, par inactivité ou en tout | exacte : ce qui est gardé finit avec elle | exacte |

Une écriture d'un utilisateur connecté, par les routes des comptes, fait oublier toutes les sessions que garde son
serveur, dans chaque worker de `--workers` (la table des sessions est partagée par son nom, et vidée pour tous) : la
requête suivante de chacune relit sa session (`isRoleTakenSeenAtOnce`, `isSignedOutForGood`,
`isRemovedMemberOut`, `isDisabledBySuper`). Une écriture qu'aucune route des comptes n'a faite est vue quand ce qui
était gardé arrive à sa fin (`isChangeOutsideSeenWithinSessionCache`).

```text
Set-Cookie: __Host-sid=65581.9f2c...e41a; Path=/; Max-Age=2592000; HttpOnly; SameSite=Strict; Secure
```

- `__Host-` : le navigateur exige `Secure`, `Path=/` et aucun `Domain`, donc aucun sous-domaine ne peut le poser. En
  http simple (dev sur une autre machine du réseau), c'est `sid`, sans `Secure`.
- `HttpOnly` : aucun script de la page ne le lit (le vol du token par XSS, cross-site scripting : un script d'un
  attaquant glissé dans la page) ; `SameSite=Strict` : aucune page d'un autre site ne l'envoie.
- Une session finit après `APP_SESSION_IDLE` secondes sans être vue (8 heures) et `APP_SESSION_MAX` en tout
  (30 jours). Un nouveau secret à chaque connexion (pas de fixation de session : un attaquant ne peut pas faire garder
  à la victime, après sa connexion, un secret qu'il connaît d'avance). Se déconnecter la retire, donc une copie volée
  du cookie ne vaut plus rien ensuite (`isSignedOutForGood`). Un utilisateur désactivé, ou sorti de son tenant, est
  dehors à sa requête suivante.
- Une app native garde le même `id.secret` dans le Keychain ou le Keystore (les coffres à secrets d'Apple et
  d'Android) et l'envoie dans un header `Cookie` : une seule manière.

Chaque requête a alors `r.User` : `{Id, Tenant, Member, Session, Roles, Super, Email, Name, Until}`, ses rôles avec
tous les rôles qu'ils incluent, et `Until`, l'heure où sa session finit si elle n'est pas revue d'ici là.

## 4. Tenants, inscription, invitations

| réglage | valeurs | ce qu'il fait |
|---|---|---|
| `APP_TENANCY` | `multi` (défaut), `single` | plusieurs tenants, chacun créé par son premier owner ; ou un seul pour tout le monde, dont le premier utilisateur est l'owner |
| `APP_SIGN_UP` | `open` (défaut), `invite`, `closed` | tout le monde s'inscrit ; seulement avec une invitation ; personne (les comptes sont faits par un admin) |
| `APP_OWNER_ROLES`, `APP_MEMBER_ROLES` | des rôles, séparés par des virgules | les rôles de qui crée un tenant (`owner`), et de qui rejoint le tenant unique (`member`) |
| `APP_INVITE_TIME` | secondes | la durée d'une invitation (une semaine) |
| `APP_TENANT_DATABASES` | `shared` (défaut), `own` | les tenants dans une base ; ou chacun dans la sienne sur le serveur de Cepheus, avec `APP_CEPHEUS_ADMIN_TOKEN`, `APP_TENANT_IDLE` et `APP_TENANTS_AT_ONCE` ([Une base par tenant](tenants.md)) |

Un admin d'un tenant invite : `POST /auth/invites {Email, Roles}` donne un code une seule fois (seul son hash est
gardé), pour cet e-mail seulement. S'inscrire avec ce code, ou faire `POST /auth/join` avec un compte, crée un membre
avec ces rôles, une seule fois (`isByInvitationOnly`). Une invitation n'abaisse jamais les rôles : un membre qui en prend une garde tous ses rôles et
gagne ceux qu'elle porte et qu'il n'a pas (`isOwnerKeptByAnInvitation`), et un tenant garde toujours un owner : le
dernier ne peut être ni retiré ni rétrogradé, ni par les admins du tenant ni par l'administration (`isLastOwnerKept`,
409). L2 l'envoie par mail.

Une app d'un seul tenant peut vivre sans aucun mail. Son premier compte se crée par un code du serveur, et non par le premier
venu : avec `APP_SIGN_UP=invite`, une commande de l'app appelle `auth.Found(keys, db)` et affiche le code, qui inscrit une
personne, avec n'importe quelle adresse, comme owner. Il sert une fois, pendant un jour ; un nouveau prend sa place, et il n'y
en a plus dès que l'app a un owner (`isFirstAccountByItsCode`, `isCodeOfFirstAccountBounded`). `short = true` en fait un qu'une
personne tape, comme `7KQ4-M2XT-9FHD`, et que vingt codes faux annulent (`isCodeTypedByHand`) :

```cesia norun
made = auth.Found(crypto.Open()!, db)!
io.Print("https://app.example/start#$(made.Code)")     (* after the #: the browser sends it to no server *)
```

Les autres sont invités par un lien, sans adresse non plus : `auth.NewInvite(roles, keys, db)` donne `{Code, Ends, Id, Things}`.
Le code sert une fois, pendant une semaine, pour une inscription avec n'importe quelle adresse, ou pour `POST /auth/join`. Ce que
l'app garde de l'invitation s'écrit dans le même groupe (`data.New(1000)` est l'invitation), et `joined` de `auth.Module` le
donne à qui arrive, dans le groupe de son inscription (`isInvitedWithoutAddress`, `isTakenByOneOfMany`, `isInvitationBounded`) :

```cesia norun
Guest = app.Kind("guest", {User: data.Link(), Invite: data.Link()})
accounts = auth.Module(joined = (user, invite, db) -> result.Ok([data.Add(data.New(50), Guest.User, user), data.Add(data.New(50), Guest.Invite, invite)]))

inviting(r) = auth.NewInvite(["guest"], r.Env.Keys, r.Db, now = r.Now, by = r.User.Id)     (* in an endpoint, for who may invite *)
takenBack(id, r) = data.Write(app.Gone(auth.Invite, id, r.Db)?, r.Db, by = r.User.Id)
```

`auth.EndAccount(user, r)` termine le compte d'un membre depuis un endpoint de l'app : il sort aussitôt, un job efface ses
données, et son adresse redevient libre (`isAccountEnded`).

Un membre qui a perdu son mot de passe s'adresse à un admin : `POST /auth/members/:id/reset` donne `{Code, Ends}`, pour
`POST /auth/reset`, qui sert une fois, pendant `APP_RESET_TIME`. Qui le tient entre à la place de ce membre : l'admin doit donc
avoir chacun de ses rôles, et une session fraîche. Le deuxième facteur reste demandé, et le code n'est dans aucun événement
(`isNewPasswordByAnAdmin`, `isNewPasswordRefused`, `isSecondFactorKept`). Avec plusieurs tenants, c'est refusé : le compte sert
dans d'autres. `auth.NewPassword(user, keys, db)` fait le même code pour une commande du serveur, comme quand le seul owner a
perdu le sien.

Personne ne donne ni ne retire un rôle qu'il n'a pas lui-même : un admin ne fait pas d'owner, et ne retire rien à un
owner. Un tenant garde au moins un owner (`isNoRaiseOfOwnRoles`).

## 5. Contre les essais au hasard et les bots

| défense | réglage (défaut) | ce que rencontre un attaquant |
|---|---|---|
| limite des connexions par adresse | `APP_SIGN_IN_PER_IP` (20 par minute) | un 429 (le code « trop de requêtes ») avec `Retry-After` |
| limite des inscriptions par adresse | `APP_SIGN_UP_PER_IP` (10 par heure) | un 429 |
| nouveaux tenants par heure, pour tous | `APP_TENANTS_PER_HOUR` (100) | un 429 : pas de flot de tenants |
| blocage d'un login | `APP_LOCK_AFTER` (5), `APP_LOCK_MOST` (900 s) | après 5 échecs de suite, une attente de 1 s, puis 2, 4... jusqu'à 15 minutes, pour toutes les adresses ; le bon mot de passe attend aussi |
| preuve de travail | `APP_POW` (`attack`), `APP_POW_BITS` (18), `APP_POW_AFTER` (50) | sous attaque (50 connexions ratées dans la dernière minute, ou 3 pour ce login), un 428 (le code « condition préalable requise ») avec un défi : 2^18 hashs pour le client, un pour le serveur, une réponse qui ne sert qu'une fois |
| champ piège | `APP_HONEYPOT` (`Website`) | une inscription dont le champ caché est rempli est refusée, et fait un événement `bot` |
| limites de chaque requête | `APP_LIMIT_IP` (600), `APP_LIMIT_USER` (1 200), `APP_LIMIT_TENANT` (6 000) par minute | un 429 |
| un mot de passe qui a fuité | `APP_BREACHED` (`hibp` en prod) | un 422 : en choisir un autre ([mots de passe](#2-les-mots-de-passe)) |

Les échecs d'un login sont comptés dans la base, donc chaque worker et chaque serveur les voit. Les limites sont
comptées d'abord en mémoire, dans la mémoire que partagent les workers de `--workers` (GCRA, le generic cell rate
algorithm : un seul nombre par clé) : 600 par minute, c'est 600 par minute pour le serveur, quel que soit son nombre de
workers. Avec `APP_LIMITS=database`, ce qui passe là est compté aussi dans la base, pour que 20 connexions par minute
soient 20 pour tous les serveurs de l'app, et pas 20 chacun (plus bas). Le blocage retarde plutôt qu'il ne ferme : un attaquant qui essaie
le login d'une victime ne peut pas la tenir dehors longtemps, et chaque essai lui coûte une preuve de travail dès que
l'attaque est vue.

La preuve de travail, du côté du client, quand une connexion répond un 428 :

```text
1. GET /auth/challenge, or the challenge of the 428: {"Challenge": "1794528600.18.9c41...e0.5d2f...", "Bits": 18}
2. find a nonce n such that BLAKE2b-256("<challenge>.<n>") starts with 18 bits at zero
3. send again, with "Proof": "<challenge>:<n>"
```

`auth.Solve(challenge, keys)` fait l'étape 2 en Cesia, pour un test ou un programme ; une page la fait en WebAssembly
(le code compilé que le navigateur exécute).

### Des limites partagées par les serveurs

`APP_LIMITS=database` compte chaque limite, celles de chaque requête et celles du tableau plus haut, aussi dans la base
de l'app, par l'API des données : Cepheus, PostgreSQL, MySQL et SQLite pareil. Un compteur par clé et par fenêtre de la
période de la limite ; le bord de la fenêtre, où des fenêtres fixes laisseraient passer deux fois la limite, est
adouci par le compteur à fenêtre glissante de Cloudflare (la fenêtre d'avant compte pour la part que la fenêtre
glissante couvre encore). La clé d'un compteur est un BLAKE2b avec la clé d'`APP_SECRET` : la base ne garde ni adresse
ni identifiant. Un compteur part deux périodes après le début de sa fenêtre.

`APP_LIMITS_SYNC` dit à quel rythme chaque serveur écrit :

- 1 (seconde, le défaut) : chaque serveur compte dans sa mémoire, et chaque seconde ajoute ce qu'il a compté dans la
  base et lit les totaux des autres : une écriture par clé et par seconde ; pendant cette seconde, les serveurs
  peuvent laisser passer ensemble ce que chacun compte avant d'avoir des nouvelles des autres.
- 0 : chaque requête s'ajoute dans la base et lit le total, exact ; une écriture par limite et par requête.

Ce que la mémoire du serveur refuse ne demande jamais rien à la base. Une base qui échoue laisse passer les requêtes
(une limite n'arrête jamais une app dont la base est en panne), c'est écrit dans le journal une fois par minute, et
chaque serveur compte seul en attendant. Le défaut, `server`, compte dans la mémoire du serveur seulement, comme avant.

```cesia norun
defn isSharedExactly()
  (* two servers of the app on one database: an endpoint of 3 a minute, 3 for both *)
  s = {Limits: "database", LimitsSync: 0}
  t1 = apptest.Start(App, settings = s)?
  t1.SignUp(ana)?
  t2 = apptest.Start(App, settings = s, on = t1)?
  a1 = t1.SignIn(ana.Email, ana.Password)?
  a2 = t2.SignIn(ana.Email, ana.Password)?
  got = [status(c.Call(Hello, {Name: "Ana"})) for c in [a1, a2, a1, a2]]
  value.Equal(got, [200, 200, 200, 429])
end
```

## 6. Les autres sites, et les headers

- Une requête qui change quelque chose depuis une page d'un autre site (`Sec-Fetch-Site: cross-site`, ou une `Origin`
  autre que `APP_ORIGIN`) reçoit un 403 (le code « interdit »), et la session de son cookie n'est jamais lue (CSRF).
  Pas de token à porter dans les formulaires.
- La page d'un partenaire (une origine de `APP_CORS` ; une origine est le schéma, l'hôte et le port d'un site) peut
  lire les réponses, et demande avant d'écrire (le preflight CORS : une requête que le navigateur envoie d'abord pour
  demander la permission) ; elle n'a pas de session (jamais de credentials, les cookies et identifiants que le
  navigateur joindrait ; jamais `*`).
- Chaque réponse a `Content-Security-Policy` (`APP_CSP` : aucun script sauf ceux de l'app et son WebAssembly, pas de
  framing, la page montrée dans le cadre d'une autre), `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: same-origin`, `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy`,
  `Cache-Control: no-store`, et en https `Strict-Transport-Security` pour deux ans.

## 7. Ses tests

```cesia norun
defn isLockedAfterFailures()
  t = apptest.Start(App, settings = {LockAfter: "3"})?
  t.SignUp(ana)?
  codes = [status(t.SignIn("ana@example.com", "wrong password $k")) for k in 1..4]
  bug.Assert(value.Equal(codes, [401, 401, 401, 429]), "locked at the 4th: $codes")
  t.Advance(2)
  result.IsOk(t.SignIn("ana@example.com", "correct horse 12"))
end
```

`tests/auth.test.ce` a un test par menace : deviner (`isLockedAfterFailures`), des comptes trouvés par leur réponse
(`isUnknownLoginAnsweredAsAWrongPassword`), une preuve de travail rejouée ou forgée (`isProofOfWorkAsked`), l'attaque
vue (`isProofOfWorkUnderAttack`), les bots (`isBotTrapped`), les flots (`isSignUpLimitedByAddressAndTenantsByHour`),
une session volée (`isSignedOutForGood`, `isSessionIdleAndOld`, `isForgedCookieNobody`), des secrets dans la base ou
dans les logs, les journaux où le serveur écrit ce qui se passe (`isNoSecretKept`), des rôles élevés
(`isNoRaiseOfOwnRoles`), un membre sorti (`isRemovedMemberOut`), un utilisateur désactivé (`isDisabledBySuper`), ce
que chaque processus garde des sessions (`isRoleTakenSeenAtOnce`, `isChangeOutsideSeenWithinSessionCache`,
`isForgedCookieNobodyBesideAKeptOne`), et les réglages des tenants et de l'inscription (`isSingleTenant`,
`isByInvitationOnly`).

`tests/breached.test.ce`, sur un fork de Cepheus et sur SQLite : un mot de passe d'une liste refusé à l'inscription, au
changement et à la réinitialisation (`isRefusedByAListOnBoth`), l'API par plage à travers un faux serveur, qui voit 5
chiffres et le remplissage demandé (`isRefusedByTheRangeApiOnBoth`), le service en panne comme `APP_BREACHED_FAIL` le
dit (`isServiceDownAsTheSettingsSay`), éteint hors de la prod (`isOffByDefaultOutOfProd`), et les mails de chaque
changement, leur lien qui fixe un nouveau mot de passe (`isChangeMailedOnBoth`), dans la langue de l'utilisateur
(`isNoticeInTheUsersLanguage`). `tests/limits.test.ce` : deux apps sur une même base, exactement
(`isSharedExactlyOnBoth`), à chaque synchronisation (`isSharedAtEachSyncOnBoth`), les connexions d'une adresse
(`isSignInLimitShared`), et chaque serveur seul par défaut (`isServerAloneByDefault`).

## 8. Le compte de chacun

Les droits du RGPD, comme les guides de la CNIL les demandent : voir ses données et les emporter (articles 15 et 20),
et être oublié (article 17) ; et ce dont chaque compte a besoin en plus : son profil, et une nouvelle adresse e-mail.
Les parcours : un changement d'adresse par un lien envoyé à la nouvelle, un avis à l'ancienne ; une session fraîche
après une connexion ou un mot de passe redonné ; la fin d'un compte refusée au seul owner d'un tenant tant qu'il ne l'a
pas donné ou supprimé, puis un job qui efface ; un export fait par un job et envoyé par mail. OWASP ASVS 4.0 V3.7.1
demande de se ré-authentifier (prouver de nouveau que c'est bien soi) avant chacun d'eux.

| endpoint | ce qu'il fait |
|---|---|
| `POST /auth/reauthenticate {Password}` ou `{Code}` | le mot de passe, ou un code du second facteur, redonné : la session est fraîche pendant `APP_REAUTH_TIME` (300 s) ; un faux compte comme une connexion ratée |
| `GET /auth/profile`, `PATCH /auth/profile` | le nom, l'adresse, la langue, et les champs de la personne de l'app ; un champ que l'app dit sensible demande une session fraîche |
| `POST /auth/email {Email}` | une session fraîche, puis un lien à la nouvelle adresse (`APP_EMAIL_TIME`, une heure) ; l'adresse ne change que quand il sert |
| `POST /auth/email/confirm {Code}` | le code de ce lien : l'adresse change, un avis part à l'ancienne |
| `POST /auth/email/undo {Code}` | le code de l'avis (`APP_UNDO_TIME`, une semaine) : l'ancienne adresse revient, toutes les sessions finissent, un lien pour choisir un nouveau mot de passe |
| `POST /auth/account/export`, `GET /auth/account/export` | une session fraîche, puis un job écrit toutes ses données en JSON et envoie un lien vers `APP_EXPORT_PAGE` ; le téléchargement est à lui, connecté, pendant `APP_EXPORT_TIME` (un jour), en flux ; un export à la fois |
| `DELETE /auth/account` | une session fraîche ; refusé (409) tant qu'il est le seul owner d'un tenant, que l'erreur nomme, ou le dernier super-admin ; puis le compte est désactivé, chaque session finit, un job efface ses données et lui dit au revoir par mail |
| `DELETE /auth/tenant` | un owner, une session fraîche : le tenant et chaque chose à lui effacés, ses fichiers illisibles |
| `DELETE /admin/users/:id` | un super-admin fait de même pour un utilisateur qui l'a demandé autrement (une lettre, un mail) |

Un endpoint de l'app dont l'acte est grave demande la même chose à sa session : `auth.Fresh(r)?` à son début.

Une page qui reçoit un 403 dont `again` est vrai demande le mot de passe, l'envoie à `/auth/reauthenticate`, et
renvoie sa requête. Un utilisateur qui se connecte par une passkey ou un fournisseur seulement se reconnecte : une
session commencée il y a moins de `APP_REAUTH_TIME` est fraîche. Les pages des liens, `APP_EMAIL_PAGE`
(`/change-email`) et `APP_UNDO_PAGE` (`/undo-email`), lisent le code dans le fragment, comme la page de la vérification
d'une adresse.

Les champs que l'app ajoute à ses utilisateurs sont un kind à elle dont les faits sont sur la chose de l'utilisateur, sa
personne ; le module les montre dans le profil, les change, les exporte et les efface, et demande une session fraîche
pour les sensibles. `mine` nomme ce qui est encore à l'utilisateur, les notes qu'il a écrites :

```cesia norun
Person = app.Kind("person", {Phone: data.Text(), City: data.Text()})
Extra = {Phone: check.Text(6, 20, optional = true), City: check.Text(0, 60, optional = true)}
Accounts = auth.Module(person = Person, sensitive = ["Phone"], mine = [invoices.Note.Author], profile = api.ProfileOf(Extra),
  editProfile = api.EditProfileOf(Extra))
```

Ce que la fin d'un compte efface, sur Cepheus par son `Erase` (les faits quittent le journal, les runs et la copie
d'une réplique à la compaction suivante) et en SQL par un `DELETE` des lignes et de leurs lignes des tables d'audit :
l'utilisateur, chaque chose de Centauri qui le lie (ses adhésions, sessions, codes, seconds facteurs, passkeys,
fournisseurs, flags, événements, la télémétrie de ses pages, ses exports), les choses de `mine`, sa personne, ses
fichiers et leur clé du coffre, les invitations à son adresse, les échecs de son identifiant et les jobs qui le
nommaient. Ce qui reste : les choses de ses tenants qui le nomment, une facture qu'il a faite, une clé de programme, une
invitation qu'il a envoyée ; elles sont au tenant, d'autres en ont besoin (une facture se garde dix ans par la loi), et
leur lien tient maintenant un numéro qui ne nomme personne. L'événement `account-deleted` reste aussi, avec ce numéro
et sans adresse. Un lien vers les utilisateurs de sorte `refuse` retient l'effacement : son job est réessayé et se voit
dans les jobs morts, donc un lien vers `centauri_user` dit `clear` ou `cascade`.

L'export est un objet JSON : `Format` (`centauri-export/1`), `Made`, `App`, puis une liste pour chaque kind,
`centauri_user`, le kind de la personne, `centauri_member`, `centauri_session`, `centauri_event` et les autres, puis
`files`, chacun avec ses octets en base64. Les champs secrets (l'empreinte d'un mot de passe, un secret de TOTP) n'y
sont jamais, ni les choses d'un autre utilisateur. Un fichier dont la clé a été effacée depuis a son nom, sa taille et sa
date avec `"Erased":true` à la place de son `Content` (`"Lost":true` quand ses octets ont disparu), et l'export continue.
Quand chaque tenant a sa base, un fichier qui peut être à l'utilisateur ou à une chose du même numéro n'est pas donné :
`unsettled` liste son tenant, son kind et son numéro. La fin du compte le laisse aussi ; le log et l'événement
`account-deleted` le nomment, et un super-admin [tranche](tenants.md#6-la-page--bases-de-données-). Les pages d'admin montrent chaque étape comme un événement :
`reauthenticated`, `profile`, `email-asked`, `email-changed`, `email-undone`, `export-asked`, `tenant-delete`,
`tenant-deleted`, `user-erased`, `account-deleted`.

| réglage | défaut | ce que c'est |
|---|---|---|
| `APP_REAUTH_TIME` | 300 | les secondes où une session reste fraîche |
| `APP_FRESH_FACTORS` | `off` | `on` : ajouter ou retirer un moyen d'entrer demande aussi une session fraîche ([passkeys](passkeys.md)) |
| `APP_EMAIL_TIME`, `APP_UNDO_TIME` | 3600, 604800 | la vie du lien vers une nouvelle adresse, et de celui qui la reprend |
| `APP_EXPORT_TIME` | 86400 | la vie d'un export une fois prêt |
| `APP_EMAIL_PAGE`, `APP_UNDO_PAGE`, `APP_EXPORT_PAGE` | `/change-email`, `/undo-email`, `/account` | les pages qu'ouvrent les liens |

```cesia norun
defn isEmailChangedByItsLink()
  t = apptest.Start(App)?
  a = t.SignUp(ana)?
  a.Call(api.ChangeEmail, {Email: "ana2@example.com"})?
  t.RunJobs()?
  bug.Assert(a.Call(api.Me)?.Email == "ana@example.com", "unchanged until the link is used")
  t.Anyone().Call(api.EmailConfirm, {Code: t.Code("ana2@example.com")})?
  a.Call(api.Me)?.Email == "ana2@example.com"
end
```

`tests/account.test.ce` fait chacun sur un fork de Cepheus et sur SQLite : une session fraîche demandée
(`isFreshAskedOnBoth`), le profil (`isProfileEditedOnBoth`), l'adresse, son avis, son retour en arrière et un lien qui
sert deux fois (`isEmailChangedByItsLinkOnBoth`), l'export, son contenu, les données des autres absentes, sa fin et un
à la fois (`isExportedOnBoth`), le seul owner refusé puis le tenant supprimé (`isDeleteRefusedToTheOnlyOwnerOnBoth`),
les données parties, la table d'audit de SQL aussi, chaque session finie, le mail d'au revoir, la note de Bo gardée
(`isAccountErasedOnBoth`), l'effacement par un super-admin (`isErasedByASuperAdmin`), et un job d'effacement tué à
mi-chemin puis relancé (`isErasureGoingOnAfterACrash`).
