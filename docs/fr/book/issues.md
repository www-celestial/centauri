# Incidents : un bug trouvé, corrigé, et prouvé corrigé

La tâche : en production, payer une facture échoue de temps en temps avec une erreur. La trouver parmi les autres,
voir qui elle touche et depuis quand, la corriger, livrer la correction dans la version 1.4, et savoir, chiffres à
l'appui, qu'elle est vraiment corrigée ; puis la rattraper aussitôt si elle revient un jour.

Ce qu'il faut : rien à écrire dans un *handler* (la fonction qui répond à une requête). Chaque erreur de l'app devient
un événement d'un **incident**, gardé dans Cepheus à côté des données de l'app, et les pages d'administration les
montrent sous **Activité > Incidents**. Deux réglages comptent : `APP_VERSION`, la version qui tourne, et `APP_ISSUES`,
allumé par défaut.

Quelques mots d'abord. Un **incident** (une *issue*, en anglais, le mot de Sentry) est l'ensemble des événements d'un
même bug : la même erreur, rencontrée mille fois, est un incident de mille événements, pas mille lignes de log. Ce qui
distingue deux événements d'un même bug de deux bugs est l'**empreinte** d'une erreur (sa *fingerprint*), un court
hachage de ce qui ne change pas d'un événement à l'autre (section 2). Un incident est **résolu** quand quelqu'un dit
que le bug est corrigé ; il est **revenu** (*regressed*, une régression) quand un événement arrive d'une version qui
devrait avoir la correction. Un **déploiement** (*deploy*) est le démarrage d'une nouvelle version de l'app. Sentry et
GlitchTip, les outils de suivi des erreurs les plus connus, emploient les mêmes mots ;
[la section 9](#9-à-côté-de-sentry-et-glitchtip) dit ce que chacun fait mieux.

## 1. Une erreur en production, et son incident

Les factures avec un mois de données et leurs pages d'administration, les incidents de ce mois dedans :

```sh
cd examples/invoices
cesia build --target wasm admin/page.ce
cesia do admin-serve
# http://127.0.0.1:8090/admin, super@app.test, "correct horse super"
```

**Activité > Incidents** liste les incidents, les derniers vus d'abord. Les puces (*chips*) les filtrent par état, avec
le nombre de chacun ; `/` mène à la recherche (titre, endroit, type ou empreinte) ; un clic sur le titre d'une colonne
trie par elle. La barre de côté dit **1 revenu** en rouge dès qu'il y en a un ; le bandeau du tableau de bord, les
incidents nouveaux des dernières 24 heures et les régressions.

![La page Incidents de l'administration : les puces Non résolus 2, Revenus 1, Résolus 1, Ignorés 1, Tout 5 ; la recherche ; un tableau de deux incidents non résolus, une TypeError des pages et un refus de la banque, avec leurs événements, leurs utilisateurs, leur version et le moment où on les a vus la dernière fois ; Incidents dans la barre de côté avec 1 revenu en rouge.](images/admin-issues.png)

D'où viennent les événements, sans rien écrire :

| une erreur | son incident | où |
|---|---|---|
| un `Err` d'un handler qui est la faute du serveur (un 500, la base de données absente, une erreur du système de fichiers) | type `err:` et le `Kind` de l'erreur (`err:io`, `err:cepheus.unreachable`), son endroit la route | `src/app/serve.ce` |
| un handler qui s'arrête sur un bug (une clé absente, un champ de `missing`) | type `cesia`, son endroit le fichier de l'app où est le bug ; le client reçoit un 500 avec le numéro de sa requête, rien du bug | `http.Serve(failed = ...)` de Cesia, [std/http](https://github.com/www-celestial/cesia/blob/main/docs/book/http.md) |
| une action live qui s'arrête sur un bug | de même, sa route le nom de l'action | `live.Route(failed = ...)` de Cesia |
| un essai d'un job qui échoue | type `cesia` pour un bug, `err:` et son kind pour un `Err`, son endroit le job | `src/jobs/jobs.ce` |
| une erreur d'une page (JavaScript, une promesse rejetée, un piège de WebAssembly, un refus de la CSP, un fichier qui n'a pas chargé) | type son genre, son endroit ses deux cadres (*frames*) les plus profonds ; `Untrusted` : n'importe qui peut en envoyer une | `POST /telemetry`, [la télémétrie](telemetry.md#4-ce-que-disent-les-pages) |
| une erreur que l'app dit elle-même | `app.Report(r, {Message, Kind, ...})`, n'importe où : le message d'une file qui a échoué, un partenaire qui a répondu n'importe quoi | l'app |

Une réponse que l'app a choisie n'en fait aucun : un `app.Fail` en 4xx est l'erreur du client, un `Fail(503)` une
porte fermée exprès ; seul `Fail(500)` dit que le serveur a échoué.

Enregistrer ne coûte rien à une requête tant qu'elle n'échoue pas : les crochets (*hooks*) sont des valeurs portées
dans les options du serveur. Une requête qui échoue donne son erreur à l'**enregistreur** de son processus, un message,
et répond aussitôt ; l'enregistreur, lancé à la première erreur, rassemble les événements de chaque incident et écrit
chacun au plus une fois par seconde : ses comptes exacts, quelques-uns de ses événements gardés comme **échantillons**
(le premier de chaque version, et le plus récent, au plus `APP_ISSUES_RATE` par minute). Sa ligne de log nomme
l'incident : `"Issue":"c97551acdcc80b82"`.

## 2. Un incident par bug : l'empreinte

L'empreinte d'une erreur est 16 chiffres hexadécimaux du BLAKE2b (une fonction de hachage) de trois choses :

- son **type** : `cesia` pour un bug de Cesia, `err:` et son kind pour un `Err`, le genre d'une erreur d'une page ;
- son **endroit** : pour un bug, le fichier de l'app où il est, sa ligne laissée de côté (une ligne déplacée par une
  correction ailleurs garde son incident) ; un bug dans `std/` ou `deps/` prend aussi la route ; pour une page, ses deux
  cadres les plus profonds, fichier et fonction ; pour tout autre, sa route ou son job ;
- son **message**, ce qui change d'un événement à l'autre masqué : nombres, identifiants, valeurs entre guillemets,
  adresses.

| le message | tel que son empreinte le voit |
|---|---|
| `Invoice 42 was not found.` | `Invoice <n> was not found.` |
| `This dictionary has no key: the text "Rate".` | `This dictionary has no key: the text <q>.` |
| `Can't reach 10.0.0.12:5432.`, `Can't reach [2001:db8::7]:5432.` | `Can't reach <ip>.` |
| `Hash mismatch: a3f9c2d1e8b74f60 is not 0b1c2d3e4f5a6978.` | `Hash mismatch: <id> is not <id>.` |
| `Card 4111111111111111 of ana@example.com refused.` | `Card <number> of <email> refused.` |

La dernière ligne est masquée avant même d'être gardée : un incident ne tient aucune adresse de mail, aucune suite de 6
chiffres (une carte, un téléphone), aucun jeton (*token*), aucune requête d'une adresse, dans son titre, son message,
sa pile d'appels (*stack*) ou ses échantillons, du serveur comme des pages (les masques de
[la télémétrie](telemetry.md#4-ce-que-disent-les-pages)). Les utilisateurs et les tenants qu'un incident a touchés sont
gardés comme des hachages à la clé du secret de l'app, comptés exactement jusqu'à 64, puis par un HyperLogLog (un
compteur approché ; Flajolet et d'autres, 2007) de 256 registres, à environ 6,5 % près.

Le même bug rencontré par une page et par son serveur, l'une en Cesia compilé en WebAssembly et l'autre sur le serveur,
a le même type et le même fichier : un seul incident, des deux côtés (`Side` dit `client,server`).

**Les groupes de l'app.** Un `Err` avec une `Fingerprint`, comme `result.Err({Kind: "gateway", Message: m, Fingerprint:
"bank"})`, ou `app.Report(r, {Message: m, Fingerprint: "bank"})`, fait son propre groupe, quoi que dise son message.
`APP_ISSUES_GROUPS` nomme des groupes par règle, `nom=motif` séparés par des virgules, le motif comparé à « type endroit
message », `*` pour n'importe quelle suite : `APP_ISSUES_GROUPS="bank=err:gateway*,db=err:cepheus*"`.

## 3. La correction, résolue dans 1.4

L'incident ouvert montre son message, le fichier du bug, ses événements par jour, les utilisateurs et les tenants qu'il
a touchés (9 utilisateurs de 5 cabinets), ses versions (1.3 seulement) et sa route. Le bug : une facture sans ligne de
taxe n'a pas de taux à lire.

```diff
-  rate = office.Rates[invoice.Tax]
+  rate = dict.GetOr(invoice.Tax, office.Rate, office.Rates)   (* no tax line: the office's rate *)
```

La correction part dans 1.4. L'app connaît sa version par `APP_VERSION` (la version que donne `app.Of` quand il n'est
pas mis), et chaque démarrage d'une version qu'elle n'a pas encore démarrée écrit un **déploiement**, un événement
`deploy` que les graphiques marquent. Dans le panneau, **Résoudre dans cette version** avec 1.4 : les événements de
1.3 qui arrivent encore, d'un serveur pas encore à jour ou d'une page restée ouverte, sont attendus ; un événement de
1.4 ou d'après est une régression.

| état | ce qu'il veut dire | son prochain événement |
|---|---|---|
| non résolu (`open`) | personne n'a dit qu'il est corrigé | compté |
| résolu **maintenant** (Résoudre) | corrigé dans la version qui tourne | de cette version ou d'une plus récente, après maintenant : revenu |
| résolu **dans une version** (Résoudre dans cette version) | corrigé dans cette version, déployée ou pas encore | de cette version ou d'une plus récente : revenu ; d'une plus ancienne : attendu |
| résolu **dans la prochaine version** | corrigé dans ce qui n'est pas encore déployé | d'une version après celle qui tourne : revenu |
| ignoré, une heure, un jour, jusqu'à 100 de plus, pour de bon | ne vaut pas un regard maintenant | compté ; ouvert de nouveau quand son temps ou son compte est passé |
| revenu (`regressed`) | résolu, et il est revenu | compté, alerté une fois |

Une version écrite en nombres séparés de points est comparée comme des nombres (1.10 vient après 1.9) ; toute autre,
comme le hachage d'un commit, par l'heure de son premier déploiement. Chaque changement d'état est un événement de
l'historique (`issue-resolved`, `issue-ignored`, `issue-reopened`, `issue-assigned`, `issue-note`), avec qui l'a fait :
la piste d'audit de l'administration les liste. Plusieurs incidents cochés dans le tableau sont résolus, ignorés,
rouverts ou attribués d'un coup.

## 4. La preuve

Cinq jours plus tard, l'incident résolu dans 1.4 :

![Le panneau de l'incident This dictionary has no key: the text "Rate", résolu : une carte verte qui dit 0 événement dans les 120 h depuis le démarrage de 1.4 et 6500 requêtes sur ses routes ; sous 0,462 pour 1 000 requêtes à 95 % par la règle de trois ; une chance de moins d'une sur un million si rien n'avait changé ; 4,4 pour 1 000 avant ; le p99 de la route 340,4 ms avant, 40,9 ms après ; puis ses événements par jour sur 30 jours, qui s'arrêtent à la ligne en tirets de 1.4.](images/admin-issue-proof.png)

Chaque ligne de la carte, et pourquoi c'est une preuve :

- **0 événement dans les 120 h depuis le démarrage de 1.4** : les événements de 1.4 et d'après, comptés exactement,
  depuis le premier démarrage de 1.4.
- **6500 requêtes sur ses routes** : aucun événement ne veut pas dire grand-chose si personne n'a payé de facture depuis.
  L'échantillonneur de l'administration, qui lit les compteurs de chaque processus chaque seconde pour le tableau de
  bord, écrit chaque minute les requêtes de chaque route, leurs 5xx et un résumé de leurs temps, une chose par heure,
  sans rien coûter à une requête. La preuve ne compte que les heures entières après la correction : l'heure de la
  correction n'est d'aucun côté.
- **sous 0,462 pour 1 000 requêtes, à 95 %** : la **règle de trois** (Hanley et Lippman-Hand, 1983). Sans aucun
  événement en n essais, le taux est sous 3/n avec une confiance de 95 % : aucun événement en 6 500 requêtes le met sous
  3 sur 6 500.
- **une chance de moins d'une sur un million** : si la correction n'avait rien fait, au taux d'avant (29 événements en
  6 587 requêtes de la même durée avant le déploiement), n'en voir aucun en 6 500 requêtes avait une chance de
  (1 − r)^n, ici 3,5 × 10⁻¹³.
- **avant et après** : le taux de l'incident pour 1 000 requêtes et par heure, et le 99ᵉ centile (p99, le temps sous
  lequel restent 99 % des requêtes) de ses routes, d'un DDSketch (un résumé des temps ; Masson, Rim et Lee, 2019) qui
  fusionne sans perte les minutes de chaque processus, à 1 % près. Une correction qui enlève une erreur en rendant la
  route plus lente se voit ici.

Une preuve ne vaut que ce que valent ses comptes : `APP_ISSUES_KEEP` (30 jours) borne jusqu'où remonte l'avant, et une
app dont le module d'administration ne tourne pas n'a pas de compte de requêtes ; la carte ne dit alors que les
événements.

## 5. Une régression rattrapée

Le bug de l'export, résolu il y a deux semaines, est revenu dans 1.4 :

![Le panneau de l'incident Can't read the field "Country" of missing, revenu : une carte rouge qui dit Revenu dans 1.4, résolu, il est revenu, son premier événement de cette version le premier échantillon de 1.4 plus bas ; les boutons Résoudre, Résoudre dans la prochaine version, Résoudre dans cette version, Ignorer et Me l'attribuer ; ses événements par jour, avec la ligne en tirets de 1.4 et la ligne verte de sa résolution.](images/admin-issue-regressed.png)

Son premier événement de 1.4 est gardé comme échantillon, avec son message, sa pile d'appels, sa route, le numéro de
la requête et sa trace. L'état est `regressed`, la barre de côté dit **1 revenu** en rouge, et une alerte part
(section 6).

Un incident que seules les pages ont dit (chaque événement `Untrusted`) peut être inventé par n'importe qui : il
n'alerte jamais, ni nouveau, ni revenu, ni en pic, sauf avec `APP_ISSUES_CLIENT_ALERTS=on`. Il est quand même listé,
compté et résolu comme les autres.

## 6. Les alertes

Toutes les `APP_ISSUES_ALERT_WAIT` secondes (60), le module d'administration réclame les incidents qui attendent une
alerte et envoie un mail pour eux tous aux super-admins (ou à `APP_ISSUES_MAIL`), et un webhook (un message HTTP signé
envoyé à un autre service) chacun à `APP_ISSUES_HOOK`, dans une seule écriture de Cepheus avec les réclamations : de
plusieurs processus, un seul envoie. Trois alertes, chacune allumée sauf si `APP_ISSUES_ALERTS` la laisse de côté
(`none` pour aucune) : **nouveau** (*new*, un premier événement), **revenu** (*regressed*), et **pic** (*spike*, une
heure d'au moins `APP_ISSUES_SPIKE_MIN` événements, 20, et `APP_ISSUES_SPIKE` fois, 10, son heure moyenne des 24
d'avant ; une fois en 6 heures au plus). Au-delà de `APP_ISSUES_ALERTS_MOST` (20) en une heure, elles sont retenues et
comptées dans un événement `issue-alert-held` : une avalanche d'erreurs fait un mail par minute, et vingt par heure au
plus.

Le mail, en texte simple (aucun titre d'erreur dans son sujet, aucun balisage nulle part) :

```text
Subject: invoices: 1 issue, 1 regressed

Regressed in 1.4: Can't read the field "Country" of missing.
  cesia at src/invoices/month.ce, 41 events, version 1.4
  https://invoices.example/admin/#/issues/66445
```

Le webhook, signé comme l'écrit [Standard Webhooks](partner.md) (`webhook-id`, `webhook-timestamp`,
`webhook-signature`, un HMAC-SHA256 sous `APP_ISSUES_HOOK_SECRET`), envoyé par un job réessayé après une attente,
jamais vers une adresse de cette machine ou d'un réseau privé :

```json
{"type":"issue.regressed","timestamp":"2026-12-02T10:09:44Z","data":{"id":66445,"fingerprint":"8b7313120039c709",
"alert":"regressed","state":"regressed","title":"Can't read the field \"Country\" of missing.","kind":"cesia",
"place":"src/invoices/month.ce","side":"server","events":41,"users":4,"version":"1.4","first":"2026-11-12T12:03:22Z",
"last":"2026-12-02T10:09:44Z","url":"https://invoices.example/admin/#/issues/66445"}}
```

Un récepteur fait avec Centauri le vérifie par `hooks.Verify`, comme tout webhook ([le partenaire](partner.md)). Chaque
alerte envoyée est un événement `issue-alert`, dans les événements et le log de l'administration.

## 7. Les réglages

| variable | par défaut | quoi |
|---|---|---|
| `APP_VERSION` | la version de `app.Of` | la version qui tourne : chaque événement la porte, chaque nouvelle est un déploiement ; aussi le `service.version` d'OpenTelemetry et la marque de l'administration |
| `APP_ISSUES`, `APP_ISSUES_CLIENT` | `on`, `on` | les incidents ; les erreurs des pages parmi eux |
| `APP_ISSUES_MOST`, `APP_ISSUES_SAMPLES`, `APP_ISSUES_RATE`, `APP_ISSUES_KEEP` | 5000, 10, 10, 30 jours | les incidents gardés au plus (au-delà, un incident `overflow` compte les autres), les échantillons de chacun, les échantillons par minute de chacun, les jours de comptes par heure |
| `APP_ISSUES_GROUPS` | aucun | les groupes de l'app, `nom=motif` séparés par des virgules |
| `APP_ISSUES_TRACE_LINK` | aucun | l'adresse d'une trace dans un visualiseur, `{trace}` dedans, comme `http://127.0.0.1:16686/trace/{trace}` |
| `APP_ISSUES_ALERTS`, `APP_ISSUES_MAIL` | `new,regressed,spike`, les super-admins | quelles alertes ; à qui par mail |
| `APP_ISSUES_HOOK`, `APP_ISSUES_HOOK_SECRET` | aucun | un webhook pour les alertes et son secret (`whsec_`, un secret : masqué) |
| `APP_ISSUES_ALERT_WAIT`, `APP_ISSUES_ALERTS_MOST`, `APP_ISSUES_CLIENT_ALERTS` | 60 s, 20, `off` | les alertes d'une minute dans un seul mail ; le plus par heure ; les alertes de ce que seules les pages ont dit |
| `APP_ISSUES_SPIKE`, `APP_ISSUES_SPIKE_MIN` | 10, 20 | un pic : tant de fois son heure moyenne, et au moins tant d'événements |

L'API, pour le rôle super seulement, servie par chaque app (`api.AdminOfIssues`) : `GET /admin/issues` (un état, une
recherche), `GET /admin/issues/:id` (un incident entier, ses échantillons et sa preuve), `POST /admin/issues/:id/state`,
`PUT /admin/issues/:id/assignee`, `POST /admin/issues/:id/notes`, `POST /admin/issues/bulk`,
`GET /admin/issues/summary` (le bandeau du tableau de bord).

## 8. Ce que tentent un attaquant ou une avalanche

Chaque menace avec son test, dans `tests/issues.test.ce` :

| menace | défense | test |
|---|---|---|
| une avalanche d'une même erreur | comptes exacts, échantillons au plus `APP_ISSUES_RATE` par minute, une écriture par seconde et par incident ; au-delà de 10 000 erreurs qui attendent l'enregistreur, laissées et comptées (`centauri_issues_dropped_total`) | `isFloodBounded` (3 000 événements : un incident, 3 000 comptés, 12 échantillons au plus) |
| plus de groupes que l'app ne devrait garder (des messages inventés) | `APP_ISSUES_MOST` incidents, puis un incident `overflow` compte le reste ; 20 versions, 20 routes, 10 navigateurs, 50 notes par incident ; des comptes par heure pendant `APP_ISSUES_KEEP` jours | `isGroupsBounded`, `isResolvedNowAndProvenByItsRoutes` (les heures des routes laissées partir) |
| des données personnelles dans un message, une pile d'appels, une adresse | masquées avant que rien ne soit gardé, sur le serveur et depuis les pages : mails, suites de 6 chiffres, jetons (un JSON Web Token entier), requêtes ; utilisateurs et tenants gardés comme hachages à clé, un échantillon ne nommant son compte qu'avec `APP_TELEMETRY_USER=on`, comme la télémétrie | `isPersonalDataMasked`, `isUsersCounted` |
| du balisage dans une erreur | gardé comme texte ; l'administration reçoit du JSON et dessine du texte ; le mail est en texte simple, son sujet ne tient que des comptes | `isMarkupKeptAsText`, `isAlertedOnceByMailAndHook` |
| des erreurs inventées par une page | `Untrusted` ; un incident que seules les pages ont dit n'alerte pas sauf avec `APP_ISSUES_CLIENT_ALERTS=on` ; les limites de `/telemetry` | `isPagesOnlyIssueQuiet` |
| une rafale d'alertes | un mail par tour, `APP_ISSUES_ALERTS_MOST` par heure, puis retenues et comptées ; un pic une fois en 6 heures | `isAlertsCappedAnHour` |
| deux processus qui alertent deux fois | chaque réclamation un `Expect` de son alerte dans le groupe du mail : un seul gagne | `isAlertedOnceByMailAndHook` (un second tour n'envoie rien) |
| un tenant qui lit les incidents de la plateforme | chaque endpoint du rôle super ; le propriétaire d'un tenant reçoit 403 | `isForTheSuperAdminsOnly` ; admin `isEveryEndpointForSuperOnly` |
| un bug dans l'enregistreur lui-même | il tourne surveillé : un bug est écrit dans le log, compté, et il repart sur le même canal | `isFloodBounded` et les autres passent par lui |

## 9. À côté de Sentry et GlitchTip

Ce que cela coûte, mesuré par `bench/issues.ce` dans le programme, sans le réseau (7 tours de 2 000 appels, l'ordre
alterné, le temps du regroupement et des écritures de l'enregistreur compté dedans ; épinglé sur un cœur physique, une
charge de 5 à 6 sur 8 cœurs venue d'autres travaux, chaque lancement dans un scope de 3 Go) :

| un appel | `APP_ISSUES=off` | on |
|---|---|---|
| une requête qui répond 200 | 22,1 µs [14,0, 27,3] | 19,1 µs [14,8, 25,2] : la même (Mann-Whitney, p = 0,62) |
| une requête dont l'`Err` est un 500 | 36,2 µs [29,5, 46,7] | 98,8 µs [88,6, 313,7] (p < 0,001) |
| une erreur d'une page, avec sa pile d'appels | 0,6 µs | 170,2 µs [65,2, 416,9] (p < 0,001) |

Médianes [min, max]. Une requête qui répond ne paie rien : à côté du main de Centauri sur `bench/micro.ce`, les sept
requêtes de ce banc ne montrent aucune différence que la mesure voie (p de 0,05 à 0,90, et celle à 0,05 plus rapide de
ce côté-ci). Une erreur paie son masquage, son empreinte et sa part des écritures, 60 à 170 µs, une fois. Un incident
garde 375 à 693 octets de valeurs dans Cepheus, un échantillon 281 en moyenne.

Ce que chacun regroupe, sur un même ensemble de 29 erreurs réalistes de 14 bugs (nombres, identifiants, clés entre
guillemets, adresses, jetons ; le corpus et son rejeu sont dans les notes de mesure du travail) : Centauri fait **14**
incidents ; les règles de paramétrage de Sentry (sa source, `parameterization.py`, rejouée à la main sur le message,
sans pile d'appels) en font **18**, et séparent une clé entre guillemets, un jeton et un identifiant comme `user42` ;
GlitchTip, qui hache le titre tel qu'il est arrivé, en fait **29**, un par événement. Aucun n'a fusionné deux bugs.

| | Centauri | Sentry auto-hébergé | GlitchTip |
|---|---|---|---|
| ce qui tourne | rien de plus : les processus de l'app et son Cepheus | une quarantaine de conteneurs (Kafka, ClickHouse, Snuba, Relay, Symbolicator, Redis, PostgreSQL...) | Django et PostgreSQL 14+, Valkey en option |
| ses besoins documentés | les kinds des incidents dans la base de l'app | 4 cœurs, 16 Go de RAM et 16 Go de swap, 20 Go de disque | 512 Mo de RAM (256 Mo tout en un) |
| une requête sans erreur | rien (une valeur dans les options du serveur) | rien sur le serveur, un SDK dans l'app | de même |
| le regroupement | type, fichier de l'app, message masqué | d'abord les cadres de l'app dans la pile, puis type et valeur paramétrés ; une IA (Seer) fusionne les incidents proches | titre, coupable (*culprit*) et type, tels qu'ils sont arrivés |
| résolu dans une version, régressions | oui, avec la preuve de la correction sur les requêtes des routes | oui, et résolu dans un commit | oui |
| données personnelles | masquées avant d'être gardées, des deux côtés | nettoyées sur le serveur par ses règles | telles que le SDK les a envoyées |

Là où ils gagnent : ils prennent les erreurs de n'importe quel programme, dans n'importe quel langage, par les SDK de
Sentry, un seul outil pour beaucoup d'apps ; Sentry regroupe par les fonctions d'une pile et lit les source maps et les
fichiers de débogage, relie un incident au commit qui l'a fait, et a des années d'intégrations (Slack, Jira, GitHub) ;
GlitchTip surveille aussi la disponibilité. Les incidents de Centauri sont pour une app de Centauri : aucun service à
faire tourner, la preuve d'une correction tirée des requêtes de l'app elle-même, et le même incident pour un bug
rencontré par une page et par son serveur.

## Pour aller plus loin

- James A. Hanley et Abby Lippman-Hand, *If nothing goes wrong, is everything all right? Interpreting zero
  numerators*, JAMA 249(13), 1983 : la règle de trois.
- Philippe Flajolet, Éric Fusy, Olivier Gandouet et Frédéric Meunier, *HyperLogLog: the analysis of a near-optimal
  cardinality estimation algorithm*, AofA 2007 : les utilisateurs comptés au-delà de 64.
- Charles Masson, Jee E. Rim et Homin K. Lee, *DDSketch: a fast and fully-mergeable quantile sketch with
  relative-error guarantees*, PVLDB 12(12), 2019 : le p99 des routes.
- Sentry, [Event grouping](https://docs.sentry.io/concepts/data-management/event-grouping/) et
  [Issue states](https://docs.sentry.io/product/issues/states-triage/) ; GlitchTip,
  [ses sources](https://gitlab.com/glitchtip/glitchtip-backend) (`apps/event_ingest`).
