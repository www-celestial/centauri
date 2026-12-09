# Sécurité

Voici chaque menace du Top 10:2025 de l'OWASP (la liste des dix risques les plus graves des applications web, que
tient la fondation OWASP), et les autres que rencontre une app (l'application, le serveur et ses pages) faite de
comptes et de tenants (un tenant : un client de la plateforme, comme un cabinet ou une entreprise, avec ses données à
lui). Pour chacune : la défense de Centauri, active par défaut, et le test qui la prouve. Les tests sont dans
`src/app/app.test.ce` (app), `tests/auth.test.ce` (auth), `tests/apptest.test.ce` (apptest), `tests/breached.test.ce`
(breached), `tests/rotation.test.ce` (rotation), `tests/limits.test.ce` (limits), `tests/rights.test.ce` (rights) et
`examples/invoices/tests/invoices.test.ce` (invoices).

| menace | défense | test |
|---|---|---|
| **A01** broken access control (un contrôle d'accès cassé) : les données d'un autre lues ou changées par leur id (IDOR, l'insecure direct object reference) | le rôle sur l'endpoint (une adresse de l'API avec sa méthode HTTP, comme `POST /clients`) : 401, 403 ; le tenant tiré de `r.User`, jamais de la requête ; `app.Own` (404, jamais 403) ; la sortie à travers sa forme (ce qu'une valeur doit être : un texte de 1 à 120 octets, un nombre entier...) | `apptest.Isolated` sur chaque endpoint, et lui qui attrape une route (un endpoint et la fonction qui y répond) sans `app.Own` (apptest `isLeakCaught`) ; invoices `isOfficesApart`, `isAccountantSeesInvoicesOnly` ; app `isMadeOwnedAndNumbered` |
| des rôles élevés par quelqu'un qui ne les a pas | personne ne donne ni ne retire un rôle qu'il n'a pas ; un tenant garde toujours un owner (un propriétaire) ; un rôle mal écrit dans un contrat (ce qu'un endpoint prend, ce qu'il rend et le rôle qu'il demande, lu par le serveur et par les pages) arrête le démarrage | auth `isNoRaiseOfOwnRoles` ; app `isRoleWrittenWrongRefused`, `isRoleChecked` |
| des champs qui fuient (API3:2023), ou qu'un expéditeur ajoute | `check.Out` n'envoie que les champs déclarés ; `check.Read` laisse tomber les autres | app `isOutputFilteredAndErrorsHidden`, `isMadeOwnedAndNumbered` ; std/check `isInvoiceRead` |
| **A02** security misconfiguration (une sécurité mal réglée) | trois profils fixes (un profil est une manière de lancer l'app : dev, test ou prod) ; prod refuse de démarrer sans https, sans secret et sans base de données, et nomme chacun ; des headers (des lignes d'information en tête d'une réponse) sur chaque réponse ; ni OpenAPI (le format standard qui décrit une API HTTP) ni détail des erreurs en prod | app `isSecurityHeaders`, `isOpenApiInTestOnly`, `isOutputFilteredAndErrorsHidden` ; l'exemple de `Read` en prod |
| **A03** supply chain (la chaîne d'approvisionnement : le code d'autres projets que l'app embarque) | aucun paquet venu d'autres : Centauri, Cesia, Cepheus sont les nôtres ; `deps/` vérifié fichier par fichier par `cesia.lock` ; libsodium et OpenSSL, fuzzés par leurs projets (le fuzz : un test qui envoie en masse des entrées tirées au hasard ou cassées) | Cesia refuse un fichier dont l'empreinte diffère de celle de `cesia.lock` |
| **A04** cryptographic failures (des erreurs de cryptographie) | Argon2id (la fonction qui calcule l'empreinte d'un mot de passe) ; le BLAKE2b des secrets des sessions (une session : le temps où un utilisateur reste connecté), comparé en temps constant (la durée de la comparaison ne trahit pas où les textes diffèrent) ; les curseurs (la marque d'où reprend la page suivante d'une liste) scellés (chiffrés et authentifiés, par XSalsa20-Poly1305) sous une clé pour chaque endpoint et chaque tenant, les challenges (les défis que le navigateur doit résoudre) sous HMAC-SHA-256 ; le hasard du noyau ; aucun algorithme choisi par le client (pas de JWT, les JSON Web Tokens) | auth `isNoSecretKept`, `isForgedCookieNobody` ; app `isPagedBySealedCursors`, `isCursorOfBeforeRead` |
| **A05** injection (des données reçues qui deviennent du code) | une question à Cepheus est une structure, ses valeurs ne sont jamais du code ; du JSON en entrée, du JSON en sortie ; une cellule de CSV qui commence par `=`, `+`, `-`, `@` reçoit un `'` devant | `apptest.Fuzz` avec du SQL, du HTML et des formules ; invoices `isCsvOfTheFilter` |
| **A06** insecure design (une conception qui n'est pas sûre) | des écritures avec `Expect`, des numéros avec `Incr` dans le groupe (un groupe : des écritures faites toutes ensemble, ou pas du tout), `unique` ; aucune transaction ouverte entre deux requêtes ; un GET ne fait que lire | invoices `isPaidOnceAtTheSameMoment`, `isNumberedInOrderAtOnce` ; app `isGetThatWritesRefused` |
| **A07** authentication failures (des erreurs d'authentification) | des sessions coupées en deux, `__Host-`, `HttpOnly`, `SameSite=Strict`, une nouvelle à chaque connexion ; les échecs comptés, et des délais qui doublent ; la même réponse, dans le même temps, pour un identifiant inconnu ; des sessions qui prennent fin ; une déconnexion pour de bon ; les sessions qu'un processus garde (`APP_SESSION_CACHE`, 2 s), gardées sous le BLAKE2b de leur cookie (un petit texte que le navigateur garde et renvoie à chaque requête), oubliées tout de suite par une écriture des comptes faite dans ce processus ; ailleurs, l'écriture est vue en moins de ces secondes | auth `isLockedAfterFailures`, `isUnknownLoginAnsweredAsAWrongPassword`, `isSignedOutForGood`, `isSessionIdleAndOld`, `isForgedCookieNobody`, `isPasswordChanged`, `isDisabledBySuper`, `isRoleTakenSeenAtOnce`, `isChangeOutsideSeenWithinSessionCache`, `isForgedCookieNobodyBesideAKeptOne` |
| **A08** integrity failures (des données acceptées sans vérifier leur intégrité) | aucune désérialisation d'objets (refaire des objets du programme à partir d'octets reçus) : le JSON devient des valeurs, puis passe par une forme ; un curseur ou un challenge fait à la main est refusé | app `isPagedBySealedCursors` ; invoices `isBadCursorRefused` ; auth `isProofOfWorkAsked` (forgé) |
| **A09** logging and alerting failures (des journaux et des alertes qui manquent) | chaque écriture avec qui et pourquoi (Cepheus) ; les connexions, les échecs, les blocages, les refus, les invitations, les rôles, en événements ; des métriques des refus ; aucun secret, corps, cookie ni query (la partie de l'adresse après `?`) dans un log (le journal où le serveur note ce qu'il fait) | auth `isEventsAndAdministration`, `isNoSecretKept` (les logs aussi) |
| **A10** exceptional conditions (des cas exceptionnels mal traités) | les erreurs sont des valeurs, envoyées en Problem Details (le format standard des erreurs d'une API HTTP, RFC 9457) ; une panic (un arrêt sur une erreur du programme) n'arrête que sa fiber (un fil d'exécution léger, à l'intérieur du processus) et répond un 500, sans détail en prod ; un délai pour chaque requête | `apptest.Fuzz` (aucun 500), et lui qui attrape un handler (la fonction qui répond à une requête) qui échoue (apptest `isCrashCaught`) |
| cross-site request forgery (CSRF : une requête envoyée depuis un autre site, avec le cookie de l'utilisateur) | une écriture venue d'un autre site est refusée (le `Sec-Fetch-Site` du navigateur, sinon `Origin` ; `Origin: null` compte comme un autre site), son cookie jamais lu ; une écriture qui porte le cookie d'une session sans aucun des deux headers est refusée aussi, comme le veut la règle de sûreté de l'OWASP (plus bas) ; SameSite=Strict | app `isOtherSiteRefused`, `isCookieWithoutOriginRefused` ; invoices `isOtherOriginRefused` |
| déni de service (rendre le serveur incapable de répondre) | des limites par adresse (IPv6 par /64), par utilisateur, par tenant, par endpoint, une requête refusée à cause de son rôle comptée aussi ; les bornes de std/http (tête, corps, temps, mémoire) ; les hash de mots de passe (un hash : une empreinte, un nombre calculé à partir d'un texte, d'où on ne peut pas revenir au texte) calculés dans un nombre borné de places ; les événements de refus écrits une fois par minute et par clé ; les limites comptées pour tout le serveur, dans la mémoire que ses workers partagent, si bien que `--workers 4` ne donne pas quatre fois chaque limite ; les tables des limites et des sessions gardées bornées, élaguées avec un quart de marge, pour qu'un flot de nouvelles adresses ou de nouveaux cookies n'élague jamais à chaque requête ; avec `APP_LIMITS=database`, les limites comptées aussi dans la base, pour que dix serveurs ne donnent pas dix fois chaque limite ([inscription](sign-up.md#des-limites-partagées-par-les-serveurs)) | app `isLimited`, `isFloodOfKeysPrunedWithRoom`, `isFloodOfSessionsBounded` ; auth `isSignUpLimitedByAddressAndTenantsByHour` ; limits `isSharedExactlyOnBoth`, `isSharedAtEachSyncOnBoth`, `isSignInLimitShared` |
| un mot de passe qui a fuité ailleurs, le premier qu'essaie tout attaquant (credential stuffing : des identifiants volés essayés sur d'autres sites) | un nouveau mot de passe (inscription, changement, réinitialisation) vérifié contre ceux qui ont fuité : l'API par plage de Have I Been Pwned sous k-anonymat (5 chiffres hexadécimaux de son SHA-1 envoyés, des réponses remplies de faux), ou une liste propre à l'app ; un 422 sur son champ ; quand le service ne répond pas, `APP_BREACHED_FAIL` (`allow` par défaut, écrit dans le journal, ou `refuse`) ([inscription](sign-up.md#2-les-mots-de-passe)) | breached `isRefusedByAListOnBoth`, `isRefusedByTheRangeApiOnBoth`, `isServiceDownAsTheSettingsSay`, `isOffByDefaultOutOfProd` |
| un compte pris sans qu'on le voie : son mot de passe ou son second facteur changé par un autre | un mail après chaque changement d'un mot de passe (changé, réinitialisé), de TOTP (activé, retiré, nouveaux codes de secours, un code utilisé), d'une passkey (ajoutée, retirée), des facteurs remis à zéro par un administrateur, dans la langue de l'utilisateur : ce qui a changé, et si ce n'était pas lui, un lien qui fixe un nouveau mot de passe et met fin à toutes les sessions | breached `isChangeMailedOnBoth`, `isNoticeInTheUsersLanguage` |
| `APP_SECRET` qui a fuité, ou qu'il faut changer | `APP_SECRET_OLD` : ce que l'ancien secret a scellé ou signé s'ouvre encore, `app.Reseal` le scelle à nouveau sous le nouveau et dit quand c'est fini ; les codes de secours gardés par un trousseau jusqu'à ce qu'il n'en reste aucun de plus vieux (plus bas) | rotation `isRotatedOnBoth`, `isCursorOpenedByTheOldKeyOnly`, `isOldSecretChecked` |
| un rôle qui ne doit jamais voir certains kinds (un comptable extérieur) | les `rights` d'`app.Of` : les requêtes de ce rôle reçoivent une base qui ne lit et n'ajoute que ses kinds, avec les règles du token par kind de Cepheus sur chaque backend, et sur Cepheus le token propre au rôle (`APP_ROLE_TOKENS`) (plus bas) | rights `isWalledOnBoth`, `isRestrictedAsCepheusTokens`, `isTokenOfTheRoleAskedInProd`, `isRightsCheckedAtTheStart` |
| les bots (des programmes qui se font passer pour des visiteurs) | la preuve de travail (proof of work : un petit calcul que le navigateur doit faire avant d'envoyer, qui coûte cher à un robot) sous attaque, chaque réponse ne servant qu'une fois ; le champ piège ; les nouveaux tenants plafonnés par heure | auth `isProofOfWorkAsked`, `isProofOfWorkUnderAttack`, `isBotTrapped`, `isSignUpLimitedByAddressAndTenantsByHour` |
| le vol d'un token (un jeton : un texte secret qui prouve un droit) | aucun token dans la page ; le cookie illisible pour un script ; une session terminée l'est tout de suite, dans chaque worker de `--workers` aussi (les processus qui servent l'app : leurs sessions gardées sont vidées ensemble), et en moins de `APP_SESSION_CACHE` secondes (2) quand elle est terminée directement dans Cepheus, par un autre serveur | auth `isSignedOutForGood`, `isSessionsListedAndEnded`, `isChangeOutsideSeenWithinSessionCache` |
| une API qui casse (*never break user space* : ne jamais casser ce qui marche chez ceux qui s'en servent) | la surface (ce sur quoi les clients de l'API comptent) comparée à chaque test | `apptest.Surface`, et lui qui attrape ce qui casse (apptest `isSurfaceKept`) |

Une requête qui change quelque chose (toute méthode sauf `GET`, `HEAD` et `OPTIONS`), qui porte le cookie d'une session
(`__Host-sid`, `sid` en http simple) et n'envoie ni `Origin` ni `Sec-Fetch-Site` reçoit un `403` : tout navigateur
envoie `Origin` avec une telle requête, et `Sec-Fetch-Site` depuis 2023 ; une requête sans aucun des deux vient donc d'un
vieux navigateur ou d'un programme qui a gardé un cookie, et la cheat sheet CSRF de l'OWASP dit que des headers absents ne
prouvent pas qu'une requête vient de la même origine. Un programme utilise une clé (`Authorization: Bearer`, qu'aucune
page d'un autre site ne peut ajouter) : il n'est pas touché, pas plus qu'une requête sans cookie de session, ni une
lecture. Avant, une telle requête comptait comme venant de l'app. Le refus est un événement `origin` et un compte de
`centauri_refused_total{reason="origin"}`, et sa réponse dit quoi envoyer. Un site qui doit encore servir de tels clients
met `APP_NO_ORIGIN=allow`, et reprend le risque : un navigateur qui n'envoie aucun des deux headers pourrait alors être
amené à écrire par une page d'un autre site (son cookie est `SameSite=Strict`, que tout navigateur depuis 2020 retient sur
une requête d'un autre site ; un plus ancien, non).

```text
POST /invoices          cookie: __Host-sid=...                          403 (APP_NO_ORIGIN=refuse, the default)
POST /invoices          cookie: __Host-sid=...   Origin: https://app      201
POST /invoices          cookie: __Host-sid=...   Sec-Fetch-Site: same-origin   201
POST /invoices          cookie: __Host-sid=...   Origin: null             403
POST /invoices          Authorization: Bearer 12.k...                     201 (a key: no cookie to steal)
```

Une requête qui n'écrit rien paie un test de plus, celui de sa méthode ; une écriture avec `Origin` ou
`Sec-Fetch-Site`, rien de plus.

Les menaces de L2, le premier mois (les jobs, le courrier, les fichiers, les écrans en direct, les webhooks et les
appels). Un job est un travail fait en arrière-plan, hors de la requête ; un webhook, un appel HTTP que l'app envoie à
un partenaire quand quelque chose arrive. Chaque menace a son test dans `tests/jobs.test.ce`, `tests/mail.test.ce`,
`tests/checks.test.ce`, `tests/files.test.ce`, `tests/live.test.ce`, `tests/calls.test.ce`, `tests/migrate.test.ce`,
et le `tests/net/http-pieces.ce` de Cesia :

| menace | défense | test |
|---|---|---|
| **A10 (2021)** server-side request forgery (SSRF) : un appel fait pour quelqu'un d'autre vers cette machine ou son réseau (`169.254.169.254`, `localhost`, `10.0.0.1`) | `app.Call` vérifie l'adresse que la connexion a atteinte, avant tout octet (ceux de TLS aussi), contre les blocs spéciaux d'IPv4 et d'IPv6 (les adresses mapped, NAT64 et 6to4 lues comme de l'IPv4) ; chaque écriture d'une adresse (`2130706433`, `0x7f000001`, `127.1`, `0177.0.0.1`) est l'adresse à laquelle elle connecte ; `APP_CALL_ALLOW` nomme les hôtes qui ont le droit d'être privés | calls `isPrivateInEverySpelling`, `isCallToThisMachineRefusedBeforeAByte` (le service n'entend rien) |
| la SSRF par DNS rebinding : un nom qui donne une adresse publique à la vérification, et une adresse privée à la connexion | aucune vérification avant la connexion : l'adresse vérifiée est celle de la connexion (`net.Peer`), sans seconde recherche du nom | calls `isCallToThisMachineRefusedBeforeAByte` (un nom de `/etc/hosts` résolu en 127.0.1.1) |
| la SSRF par une redirection, par un utilisateur dans l'adresse, par du http en clair | les redirections ne sont suivies que si on le demande, et chacune est alors vérifiée comme la première ; un utilisateur dans une adresse est refusé ; https, sauf autorisation | calls `isAllowedHostAndItsRedirects`, `isCallShapeChecked` |
| un webhook envoyé à une adresse privée | le job est mort tout de suite, le service n'est jamais atteint | calls `isPrivateEndpointDeadAtOnce` |
| un webhook forgé : un message fait ou changé par quelqu'un qui n'a pas le secret | HMAC-SHA256 sur l'id, l'horodatage et le corps (Standard Webhooks), comparé en temps constant ; n'importe laquelle des signatures envoyées | calls `isReceivedOnceAndForgeriesRefused`, `isSignedAsStandardWebhooks` |
| le rejeu d'un webhook (replay) : un message intercepté et envoyé de nouveau | son heure à moins de 5 minutes ; son id gardé unique dans Cepheus, dans le groupe de ce qu'il fait : fait une seule fois | calls `isReceivedOnceAndForgeriesRefused` |
| le secret d'un webhook lu dans la base de données | scellé sous la clé de l'app ; donné une seule fois | calls `isSentSignedAndTriedAgain` |
| les upload bombs (des envois faits pour saturer le serveur) : un fichier trop gros, beaucoup à la fois, un envoi lent | au-delà du maximum d'octets, refusé avant qu'un octet soit lu ; le corps par morceaux, jamais entier ; les uploads (les envois de fichiers) en même temps bornés (503) ; chaque morceau dans le délai ; aucun fichier décodé | files `isTooLargeRefused`, `isUploadsAtOnceBounded`, `isStreamedOverTheNetwork` ; Cesia `http-pieces` |
| un fichier qui ment sur son type, ouvert dans l'origine de l'app (une origine : le début d'une adresse, son schéma, son hôte et son port), une stored XSS (un script glissé dans les données, qui s'exécute ensuite dans la page d'un autre) | le type cru d'après ses premiers octets ; les téléchargements en pièces jointes, nosniff, `sandbox` | files `isTypeTrustedByItsBytesOnly`, `isStoredByPartsAndReadByRanges` |
| les tours de chemins : un nom qui remonte hors d'un dossier, ou qui ajoute un header | un fichier ne nomme aucun chemin ; son nom est sa dernière partie, nettoyée ; un nom de fuseau horaire de tzdata est vérifié aussi | files `isNameKeptHarmless` ; jobs `isZoneNameChecked` |
| l'injection de headers dans un mail : une fin de ligne dans une adresse, un sujet ou un nom | chacune refusée ; des adresses simples de la RFC 5321 ; la RFC 2047 pour le reste ; le texte en base64 | mail `isHeaderInjectionRefused` |
| du courrier en clair, ou envoyé à un serveur qui n'est pas celui qui est nommé | smtps, ou STARTTLS exigé ; le certificat vérifié contre les autorités du système ou `APP_MAIL_CA` | mail `isSentByStartTlsOnly`, `isUntrustedCertificateRefused` |
| un job empoisonné : un job qui bloquerait la file (une sorte inconnue, des arguments qui ne vont pas, une panic, une exécution sans fin) | mort tout de suite, ou en échec et réessayé, ou arrêté au-delà de son maximum ; son erreur gardée sur une ligne, 1 000 octets ; les autres tournent | jobs `isPoisonDeadOrStopped` |
| un job lancé deux fois par deux processus | pris par un groupe qui exige qu'il soit prêt ; un bail (le temps pendant lequel un processus le tient pour lui seul) renouvelé tant qu'il tourne | jobs `isTakenOnceByTwoAtOnce`, `isTakenBackFromADeadProcess` |
| l'énumération par l'inscription (apprendre quelles adresses ont un compte) | `SignUpAnswer = neutral` : la même réponse, octet pour octet, après le même travail ; le propriétaire de l'adresse prévenu | checks `isSignUpNeutral` |
| l'énumération par un mot de passe oublié | toujours `202`, toujours une écriture ; le mail seulement à un compte | checks `isPasswordSetByItsMail` |
| le lien d'un mail utilisé deux fois, en retard, ou pour autre chose ; son code lu dans la base de données | une seule fois, avec sa fin et sa sorte ; seulement son hash ; dans le fragment du lien (la partie de l'adresse après `#`, que le navigateur n'envoie jamais au serveur) | checks `isCheckedBeforeASession`, `isOldLinkRefused`, `isNoCodeKept` |
| la boîte d'un inconnu remplie de nos mails | `MailsPerHour` par adresse | checks `isStrangersBoxNotFilled` |
| un écran en direct d'un autre site, sans session, d'un rôle qu'on n'a pas, ou gardé après une déconnexion | SameOrigin à l'upgrade (le passage de la connexion HTTP au WebSocket) ; la session de son cookie ; le rôle et la forme de chaque show (une liste en direct qu'une page demande par son nom) ; les écrans d'une session terminés avec elle | live `isRefusedWithoutRights`, `isEndedBySignOut` |
| les lignes d'un autre tenant sur un écran | le serveur écrit la question, avec le tenant dedans | live `isShownAsWritesComeAcrossServers` |
| une requête envoyée deux fois qui s'exécute deux fois (un paiement) | `Idempotency-Key` gardée unique dans Cepheus, avec le hash de sa requête | calls `isIdempotencyKeyRunOnce`, `isIdempotencyKeyRequiredAndChecked` |
| une action renvoyée après une connexion tombée qui s'exécute deux fois | chaque action d'une page porte la clé faite quand elle a été demandée ; l'écran gardé pendant la coupure fait une seule fois une action qu'il a entendue (`Heard`), un nouvel écran reçoit la première réponse par la clé ; la clé est celle du compte, donc une reconnexion la garde | drop `isActionSentAgainRunOnce`, `isKeyOfTheAccountAfterASignInAgain` ; std/live `isEachActionRunOnceThroughBreaks` (40 actions à travers un réseau coupé au hasard) |
| une clé reprise pour une autre requête | le hash de la requête gardé avec sa clé : un autre corps est un 422, rien n'est fait | drop `isKeyForAnotherBodyRefused` |
| la personne suivante sur un navigateur qui envoie les actions de la première (une outbox, la file des actions en attente, rejouée après une déconnexion) | chaque écran donne à sa page une étiquette de son compte ; la page en marque ses actions et abandonne celles d'un autre compte ; l'application refuse une action dont l'étiquette n'est pas celle de son écran (403) | drop `isScreenOfAnotherAccountNotResumed` ; std/live `isActionOfAnotherWhoRefused` |
| un écran repris avec le jeton d'un autre, ou pour d'autres données | un jeton seul ne reprend rien : le compte et les shows demandés doivent être ceux de l'écran, sinon un nouvel écran | drop `isScreenOfAnotherAccountNotResumed` ; std/live `isTokenOfAnotherPageRefused` |
| QUIC (le transport de HTTP/3, sur UDP) utilisé pour inonder une autre adresse de réponses (l'amplification), ou pour remplir le serveur de handshakes (les échanges qui ouvrent une connexion) | un client prouve qu'il est bien à son adresse (Retry, RFC 9000 8.1 : un jeton que le serveur lui donne et qu'il doit rapporter) avant que le serveur lui envoie plus de 3 fois ce qu'il a envoyé ; un flot de handshakes ne laisse aucun état derrière lui, 1 000 handshakes à la fois au plus | Cesia `tests/quic/threats.ce` : 0,12 fois les octets reçus avec Retry, 0,78 à 1,04 sans ; 2 000 Initials (les premiers paquets d'un handshake) depuis 2 000 ports : des Retry en retour, 0,09 fois les octets, 7 Mo de mémoire en plus |
| une connexion déplacée vers une autre adresse par un paquet rejoué depuis celle-ci (une fausse migration ; la migration fait suivre une connexion quand l'adresse du client change) ; un client suivi à ses connection ids (les numéros qui désignent sa connexion dans chaque paquet) | un paquet déjà vu est jeté avant qu'aucun chemin ne change, un nouveau chemin est vérifié avant que le serveur lui envoie plus de 3 fois ce qui en est venu ; les ids du serveur sont aléatoires, nouveaux pour chaque connexion, et un client qui se déplace en prend un nouveau | Cesia `tests/quic/threats.ce` : un paquet rejoué depuis un nouveau port ne reçoit rien ; la nouvelle adresse que donne un NAT (le routeur qui partage une adresse entre plusieurs machines) garde la connexion |
| la table de QPACK (la compression des headers de HTTP/3) remplie pour prendre la mémoire ; un flot de streams (les flux d'une connexion QUIC, un par requête) | la table fait 0 octet, une insertion ou une référence termine la connexion ; la tête d'une requête (sa ligne et ses headers) fait 16 KiB au plus (431) ; 100 streams à la fois, chaque tête dans le délai | Cesia `tests/quic/threats.ce` : 1 000 requêtes à la fois, toutes avec leur réponse |
| un paiement rejoué dans les early data de TLS (0-RTT : des données envoyées avant la fin du handshake) | chaque ticket (ce que TLS donne au client pour reprendre sa session) ne sert qu'une fois (le serveur d'OpenSSL le reprend quand il sert) ; une requête en 0-RTT, ou qu'un proxy (un serveur intermédiaire placé devant) y a prise, et qui change quelque chose, reçoit un 425 (RFC 8470), un GET reçoit sa réponse | Cesia `tests/quic/early.ce` (un POST en 0-RTT : 425), `tests/quic/threats.ce` (les premiers paquets d'une connexion, rejoués une fois celle-ci finie : leur requête pas servie une seconde fois) |
| WebTransport (le canal d'une page sur HTTP/3, comme WebSocket sur TCP) demandé par un autre site ; une session qui reçoit les cookies d'un autre | la même vérification de l'origine que pour WebSocket (`http.SameOrigin`) sur le CONNECT de la session (la requête qui l'ouvre) ; une session demandée sans `APP_WEBTRANSPORT=on` reçoit un 400 ; une session, qui ne porte aucun cookie, reçoit ceux de sa page par un ticket demandé avec eux (même origine), servi une fois dans les 30 s : déjà servi, forgé ou en retard, 403 | `tests/http3.test.ce` `isSessionOfWebTransport` ; Cesia `tests/quic/webtransport.ce` |
| la file d'actions d'une page qui remplit sa mémoire, ou l'application | au plus `APP_OUTBOX_COUNT` actions et `APP_OUTBOX_BYTES` attendent, la suivante refusée tout de suite ; chaque action passe par la porte, ses limites aussi ; un écran garde au plus `APP_RESUME_BYTES` de trames, et finit au-delà pendant une coupure | Ceres `isOutboxBounded` ; std/live `isBufferBounded` |
| un changement mis en attente pendant une coupure qui écrase le changement de quelqu'un fait entre-temps | la page envoie ce qu'elle a vu (`Centauri-Base`) ; `app.Unchanged` refuse un champ changé (409 avec les deux valeurs) et met des `Expect` sur les autres dans la même écriture | drop `isChangeOverAChangeRefused` ; Ceres `isConflictShownWithItsChoices` |
| une tempête de reconnexions après un redémarrage | des attentes tirées au hasard sous une borne qui double (*full jitter*, 0,5 à 30 s) | `bench/storm.ce` (1 000 pages) |
| un téléchargement repris qui mélange deux versions d'un fichier | un `ETag` fort ; un `If-Range` d'une autre version reçoit le fichier entier | drop `isDownloadNeverAMix` |
| une migration lancée deux fois, ou à moitié | son fait unique, son bail, son état ; un remplissage qui n'écrase jamais | migrate `isOnceAcrossProcesses`, `isFilledWithoutOverwriting`, `isTakenAgainAfterItsLease` |

Les menaces des pages d'administration, chacune avec son test dans `tests/admin.test.ce`, et dans un navigateur,
`examples/invoices/tools/admin-shot.sh` :

| menace | défense | test |
|---|---|---|
| une porte dérobée : un endpoint des pages qui saute une vérification | aucun : les pages appellent les endpoints du rôle super à travers la porte (ce que Centauri vérifie à l'entrée de chaque requête), par HTTP ou par les actions de l'écran en direct ; le module n'ajoute que trois shows en direct, du rôle super | admin `isEveryEndpointForSuperOnly`, `isLiveForSuperOnly` |
| les pages utilisées sans session, ou par un utilisateur qui n'est pas super-admin (l'administrateur de toute la plateforme, au-dessus des tenants) | 401 et 403 sur chaque endpoint et chaque show ; la connexion d'un compte qui n'est pas celui d'un super-admin est déconnectée tout de suite | admin `isEveryEndpointForSuperOnly`, `isLiveForSuperOnly` ; le test dans le navigateur |
| une cross-site request forgery contre un super-admin | une écriture d'un autre site refusée avant que son cookie soit lu ; l'écran ouvert depuis l'origine de l'app seulement ; `SameSite=Strict` | admin `isCrossSiteRefused` ; live `isRefusedWithoutRights` |
| un secret envoyé à la page : le hash d'un mot de passe ou d'une session, le secret d'un webhook, un réglage | les champs `app.Kind(..., secret)` masqués par le serveur, jamais changés ; les réglages masqués par `check.Masked` ; le champ du mot de passe : un point par caractère dans l'arbre de la page, et un champ de saisie de mot de passe | admin `isSecretNeverSent`, `isEditCheckedByTheKind` ; le test dans le navigateur (`signIn`) |
| un champ mis à une valeur d'un autre type, une valeur unique déjà prise, une règle violée, par le navigateur des données (la page Données) | chaque champ lu à travers la forme de son type de Cepheus, un champ faux nommé ; Cepheus vérifie les valeurs uniques et les règles | admin `isEditCheckedByTheKind` |
| un changement que personne ne peut retracer | chaque changement est un événement, avec son utilisateur, son adresse et sa route, qui nomme les champs et jamais leurs valeurs ; l'historique de Cepheus garde qui et pourquoi | admin `isEditCheckedByTheKind`, `isJobCancelledAndRetried` |
| l'injection de scripts dans les pages (XSS, cross-site scripting) | aucun HTML fait à partir des données : la page est dessinée dans un canvas (une zone de dessin de la page) depuis Cesia ; le DOM caché (l'arbre des éléments de la page, ici caché sous le dessin) garde les textes comme du texte ; aucun script à elle dans `index.html`, la Content-Security-Policy (le header qui dit au navigateur ce qu'une page a le droit de charger et de lancer) n'autorise que les scripts de l'app et son WebAssembly (le code compilé que le navigateur exécute), aucun framing (la page montrée dans le cadre d'un autre site) | admin `isPagesServedWithTheirHeaders` |
| un fichier hors du dossier des pages, ou leur source, lu par son chemin | les pages sont une table de noms lue au démarrage ; `..` ou un nom qui n'y est pas donne 404 ; les fichiers `.ce` sont laissés de côté | admin `isPagesServedWithTheirHeaders` |
| un flot de requêtes par les pages | chaque action passe par les limites de l'adresse, de l'utilisateur et du tenant ; les écrans d'une session (16) et leurs shows (64) sont bornés | app `isLimited` ; live `isRefusedWithoutRights` |

Les menaces de L3 : la connexion par un fournisseur (provider), comme Google ; les passkeys (des clés d'accès gardées
par l'appareil, qui remplacent le mot de passe) ; le second facteur ; les clés de programme (des *API keys* : un secret
qu'un programme envoie à la place d'une personne connectée) ; les langues. Chacune a son test dans
`tests/oidc.test.ce` (oidc), `tests/passkeys.test.ce` (passkeys), `tests/second.test.ce` (second),
`tests/keys.test.ce` (keys), `tests/people.test.ce` (people), `tests/words.test.ce` (words), et
`examples/invoices/tests/l3.test.ce` (l3) :

| menace | défense | test |
|---|---|---|
| la substitution de token : un ID token (le jeton que le fournisseur signe pour dire qui s'est connecté) d'une autre app, ou d'une autre connexion | `aud` est le client de cette app, et `azp` quand il y en a plusieurs ; `nonce` est un BLAKE2b du secret du cookie de ce navigateur | oidc `isTokenOfAnotherAppOrSignInRefused` |
| le mix-up (un mélange entre fournisseurs) : la réponse d'un fournisseur prise pour celle d'un autre, le code d'une connexion envoyé au mauvais fournisseur | le `iss` de la réponse vérifié quand il est donné, et exigé quand le fournisseur dit qu'il le donne (RFC 9207) ; le code envoyé seulement au token endpoint du fournisseur du flow (le parcours de la connexion), tiré de son propre discovery document (le document où un fournisseur publie ses adresses) | oidc `isMixUpRefused`, `isIssuerAskedWhenPromised` |
| le rejeu d'un flow : une fin envoyée deux fois | le flow prend fin à sa première fin, par une écriture qui exige qu'il soit encore là | oidc `isFinishedOnce` |
| la CSRF du callback (l'adresse où le fournisseur renvoie le navigateur), le login CSRF : une connexion commencée dans le navigateur de l'attaquant, finie dans celui de la victime | `state` est un BLAKE2b du secret du cookie du navigateur qui l'a commencée (`__Host-oidc`, `SameSite=Strict`), comparé en temps constant ; la fin refusée depuis un autre site ; le callback n'écrit rien | oidc `isLoginCsrfRefused`, `isCallbackPassedOn`, `isFlowCookieGuarded` |
| l'open redirect (un retour vers un autre site) de `Return` | seulement un chemin de l'app : un `/` qui n'est pas suivi d'un autre, ni `\` ni caractère de contrôle, 2 000 octets au plus ; sinon `/` | oidc `isReturnKeptInTheApp` |
| le JWKS spoofing (de fausses clés pour le jeu de clés du fournisseur, son *JSON Web Key Set*) : des clés qu'un token nomme en lui-même, `alg: none`, HS256 avec la clé publique du fournisseur | les algorithmes sont ceux de l'app (RS256, PS256, ES256, EdDSA) ; `none` et les HMAC refusés ; la clé prise dans le jeu du fournisseur, par `kid` et par type ; `jwk`, `jku`, `x5u`, `x5c` jamais lus | oidc `isForgedTokenRefused` ; les clés changées, relues : `isRotationRead` |
| un token expiré, ou venu du futur | `exp` et `iat`, avec une minute de décalage | oidc `isTokenOfAnotherAppOrSignInRefused` |
| une adresse non vérifiée utilisée pour prendre un compte | un compte lié seulement par une adresse que le fournisseur dit vérifiée, comme le dit `OidcLink` ; le `xms_edov` de Microsoft | oidc `isLinkedOnlyByAVerifiedAddress`, `isMicrosoftAndAppleRead`, `isAddressCheckedByTheProvider` |
| un texte d'un fournisseur montré à l'utilisateur | seuls les codes d'erreur d'OAuth 2.0 et d'OpenID Connect sont nommés | oidc `isProviderTextNotShown` |
| la force brute sur TOTP (le code à six chiffres d'une app d'authentification, qui change toutes les 30 secondes) | `StepTries` codes par ticket ; les échecs de l'utilisateur dans Cepheus, avec le délai qui double ; `SignInPerIp` | second `isGuessingStopped` |
| le rejeu de TOTP : un code vu et retapé | le pas du dernier code accepté est gardé ; un code de ce pas ou d'un pas plus ancien est refusé ; l'écriture exige l'ancien pas | second `isCodeTakenOnce` |
| un code de secours réutilisé | chaque code prend fin quand il sert, par une écriture qui exige qu'il soit encore là | second `isRecoveryCodeOnce` |
| un ticket de la seconde étape forgé, d'une autre étape, ou en retard | `id.secret`, son hash gardé, comparé en temps constant ; `StepTime` | second `isTicketForgedRefused` |
| les secrets de TOTP et les codes de secours lus dans une copie de la base de données | le secret scellé (XSalsa20-Poly1305), les codes en BLAKE2b avec une clé, sous une clé tirée d'`APP_SECRET` | second `isSecretSealed` |
| TOTP désactivé par qui ne tient qu'une session | un code de l'app de codes ou un code de secours demandé | second `isTurnedOffOnlyWithACode` ; installé de nouveau à la connexion suivante quand les réglages le demandent, `isTurnedOffThenSetUpAgainWhenAsked` |
| la réponse d'une passkey venue d'un site de phishing (un faux site qui imite le vrai pour voler ce qu'on y tape), pour une autre relying party (la partie qui se fie à l'appareil : le site), d'une autre cérémonie (un échange entre le serveur et l'appareil, dans les mots de WebAuthn), dans un cadre (une page d'un autre site incluse dans la page) | l'origine (`APP_ORIGIN`, `PasskeyOrigins`), le SHA-256 de `RpId`, le type et le challenge de la cérémonie, `crossOrigin` et `topOrigin` | passkeys `isPhishingRefused`, `isMadeOnlyHere`, `isTicketAndAssertionOnce` |
| une passkey clonée : son compteur qui recule | un compteur qui doit croître quand l'un ou l'autre côté compte ; un événement `passkey-cloned` ; refusée avec `PasskeyCounter = refuse` | passkeys `isClonedKeyRefused`, `isCounterOfZeroTaken` |
| la vérification de l'utilisateur sautée | `PasskeyCheck = required` : un appareil qui n'a vérifié personne est refusé ; sinon, la seconde étape | passkeys `isVerificationAsked` |
| une clé d'API qui fuit dans un log | aucun header dans une ligne du log ; les événements nomment l'id de la clé, jamais son secret | keys `isKeyNeverInLogsNorEvents` |
| une clé copiée depuis la base de données | seulement le BLAKE2b de son secret | keys `isKeyOfTheDatabaseUseless` |
| une clé utilisée au-delà de ses rôles | ses rôles sont ceux de son créateur qu'on lui a donnés et qu'il a encore, vérifiés à chaque endpoint ; un créateur désactivé ou parti y met fin | keys `isKeyBoundToItsRoles` ; l3 `isPartnerApiWithItsKey`, `isKeyBoundToItsMaker` |
| une clé utilisée sur les comptes | la porte refuse une clé sur les endpoints du module des comptes | keys `isKeyNoPerson` |
| une clé utilisée après son échéance | `Ends` lu à chaque requête | keys `isKeyEnded` |
| une clé utilisée après sa révocation | ses faits retirés ; tout de suite dans chaque worker de ce serveur, en moins de `APP_SESSION_CACHE` secondes dans un autre serveur | keys `isKeyRevokedEverywhere` ; people `isKeysSeenAndRevokedBySuper` |
| un flot de requêtes d'un programme | `KeyLimit` par minute pour chaque clé, et les limites de l'adresse et du tenant | keys `isKeyLimitedApart` |
| l'injection par le header des langues : une fin de ligne, un script, 5 000 langues dans `Accept-Language` | le header lu seulement comme des tags de langue, 400 octets et 20 langues ; une des `Langs` dans `Content-Language` | words `isLanguageHeaderInjectionHarmless` |
| un second facteur sauté par une autre voie d'entrée | l'étape après un mot de passe, un fournisseur, une passkey que son appareil n'a pas vérifiée, le lien d'une vérification, un nouveau mot de passe, l'entrée dans un tenant, une invitation acceptée | second `isAskedOnEveryWayIn` ; oidc `isSecondFactorAfterTheProvider` ; passkeys `isVerificationAsked` ; l3 `isPasskeyAndTwoFactor` |
| le code d'une invitation lu dans une réponse ou dans la base de données | avec `Mail`, un job le crée et l'envoie par mail ; son hash gardé | people `isTenantAdminInvitingByMail`, `isInvitedByMail` |

Les menaces des pages en français, chacune avec son test dans `tests/translated.test.ce` (translated),
`src/admin/pages/pages.test.ce` (pages), `examples/invoices/tests/l3.test.ce` (l3), et le test dans le navigateur avec
`LANG=fr` :

| menace | défense | test |
|---|---|---|
| du balisage (markup : des balises HTML) dans une traduction, ou dans un texte tapé ou gardé, transformé en HTML dans une page | une traduction est un texte : le canvas le dessine, le DOM caché le reçoit comme du texte (`textContent`, `aria-label`) ; la porte l'envoie dans du JSON de type `application/problem+json`, avec nosniff | translated `isATranslationATextNotMarkup` ; pages `isATranslationATextNotMarkup` ; l'étape `markup` du test dans le navigateur (aucun élément fait de `<b>` ou de `<img onerror>`) |
| un texte sans sa traduction, ou avec une traduction vide, montré vide ou dans une phrase cassée | un texte qui manque au catalogue, ou dont la traduction est vide, se montre en anglais ; un test parcourt les pages pour chaque texte dit, et échoue sur un texte sans français, sur un nom de valeur perdu (`{N}`), sur une valeur écrite dans un texte | pages `isMissingEnglishNeverEmpty` ; translated `isEveryTextOfTheAdminInFrench`, `isCentaurisCatalogueWhole`, `isAnUntranslatedTextFound` ; l3 `isAdminInFrench` |
| un header `Accept-Language` fait pour injecter, envoyé à une page ou à son écran en direct | lu seulement comme des tags (400 octets, 20 langues) ; la réponse est la même, sauf son `Content-Language`, une des `Langs` ; une action de l'écran reçoit le header de son ouverture, lu de la même façon | translated `isBadAcceptLanguageOnlyTheLanguage`, `isActInTheBrowsersLanguage` |

Les menaces de la télémétrie, celle d'OpenTelemetry (`APP_OTEL`) et celle des pages (`APP_TELEMETRY_CLIENT`), chacune
avec son test dans `tests/otel.test.ce` (otel), `tests/telemetry.test.ce` (telemetry) et le `tests/net/otel.ce` de
Cesia (std/otel) :

| menace | défense | test |
|---|---|---|
| un flot de `/telemetry` | 300 batches (des lots de mesures qu'envoie une page) par minute et par adresse (429 au-delà), 64 Kio par batch (413), `APP_TELEMETRY_MOST` batches par minute pour le processus, au-delà desquels un batch est jeté avec un 204 (une réponse sans contenu) et compté, sans rien écrire ; les limites de la porte | telemetry `isFloodBounded` |
| des données inventées par une page ou par un bot | lues à travers leur forme (des textes bornés, des nombres dans leur plage, tout autre champ jeté) ; seulement les routes, les noms d'actions et les sortes d'erreurs que l'app connaît ; une vue écrite seulement par sa propre session ; tout marqué `Untrusted` (pas digne de confiance), utilisé pour aucune décision de l'app | telemetry `isWhatAPageSaysMasked`, `isViewOfAnotherSessionUntouched`, `isBatchKeptAsAView` |
| des données personnelles qui fuient par une adresse, une erreur, un span (une étape d'une requête, avec son début et sa durée) | la page masque ses textes, et l'app à nouveau : les adresses de mail, les suites de 6 chiffres, les tokens de 24 caractères, la query et le fragment d'une adresse ; un referrer (la page d'où vient le visiteur) gardé comme son origine ; les spans nommés par leur route, jamais par un chemin ; l'`url.full` d'un appel sans son chemin ni sa query ; ni adresse ni compte, sauf si les réglages le disent et, avec `APP_TELEMETRY_CONSENT=ask`, si le visiteur a dit oui | telemetry `isWhatAPageSaysMasked`, `isVisitorNamedOnlyAsSaidAndAsked` ; otel `isRequestTracedWithItsReads`, `isClientNamedOnlyAsTheSettingsSay`, `isCallAndJobInTheTrace` |
| du balisage dans ce que dit une page, montré dans l'admin | gardé comme un texte ; les pages de l'admin le reçoivent dans du JSON (`application/json`, nosniff) et le dessinent comme du texte dans leur canvas | telemetry `isMarkupKeptAsText` ; le `isPagesServedWithTheirHeaders` de l'admin |
| une fingerprint du visiteur (une empreinte qui reconnaît un appareil sans cookie) | seulement les client hints de basse entropie (les informations courtes que le navigateur donne de lui-même), ni canvas, ni polices, ni audio lus, ni hint de haute entropie ; une session d'un onglet, dans son `sessionStorage` ; le décalage de l'horloge, pas son fuseau ; le Global Privacy Control (le signal du navigateur qui dit « ne me suivez pas ») et une opposition respectés : rien n'est envoyé | le `web/telemetry.js` de Ceres (ses lectures sont listées dans [la télémétrie](telemetry.md#4-ce-que-disent-les-pages)) |
| des labels sans fin dans les métriques (une méthode ou une route inventée) | aucun label ne tient ce qu'écrit un client : une route est son motif, et une requête qu'aucune route ne prend ne compte dans aucune ; la méthode de `http_requests_total`, et d'un span, est l'une des dix que connaît OpenTelemetry ou `_OTHER` (`http.KnownMethod`) | std/otel `-- methods made up by clients: bounded where they are counted`, `-- a method made up by a client` |
| un collector (le programme qui reçoit les traces) lent, parti, ou qui demande d'attendre | une file de `APP_OTEL_QUEUE` qui ne fait jamais attendre une requête : au-delà, jetés et comptés (`otel_dropped_total`) ; de nouveaux essais avec le full jitter (une attente tirée au hasard sous une borne qui double) ou `Retry-After`, cinq au plus ; chaque export dans une fiber à lui | std/otel `-- a dead collector never slows a request` (2 000 requêtes en moins d'une seconde), `-- a queue past its size drops, and counts`, `-- the collector asks to wait` |
| un `traceparent` (le header qui porte une trace d'un programme à l'autre) venu d'Internet, pour choisir une trace ou forcer son sampling (le tri qui ne garde qu'une part des traces) | `APP_OTEL_TRUST=restart` : une nouvelle trace, son sampling celui de l'app, un lien vers celle donnée ; un `traceparent` mal formé ignoré ; `tracestate` jeté, ou gardé dans 512 octets et 32 membres quand on le croit | otel `isTraceparentFromOutsideRestarted` ; std/otel `-- a traceparent from the internet` |
| les données d'une requête non gardée qui partent | aucun span d'elle n'est créé, ni de ses enfants ; ses lignes info restent dehors ; seulement son propre span quand elle a échoué ou a été lente (`APP_OTEL_ALWAYS`) | otel `isNotSampledLeavingNothing` ; std/otel `-- not sampled: nothing of it leaves` |
| une route de l'app prise par celle de Centauri | une app qui sert elle-même `POST /telemetry` la garde ; ses pages ne disent alors rien | telemetry `isOwnTelemetryRouteKept` |
| la clé d'un fournisseur dans un log | `APP_OTEL_HEADERS` est un secret : masqué dans l'admin, jamais écrit dans un log | app `isAdminOfTheApp` (les réglages masqués) |

Les menaces des incidents (une avalanche d'une même erreur, des groupes inventés, des données personnelles dans un
message, du balisage, des erreurs qu'invente une page, une rafale d'alertes, un tenant qui lit les incidents de la
plateforme), chacune avec sa défense et son test dans `tests/issues.test.ce`, sont dans
[Incidents](issues.md#8-ce-que-tentent-un-attaquant-ou-une-avalanche).

La réponse neutre d'une inscription est venue avec L2 (`SignUpAnswer`, avec le courrier) ; l'authentification à
plusieurs facteurs et les passkeys (L3) sont faites : TOTP et codes de secours, passkeys, connexion par un fournisseur,
et le second facteur sur chaque voie d'entrée ; et maintenant le troisième mur (des rôles qui ne voient que certains
kinds ; un kind : une sorte de chose dans la base de données, comme les factures ou les clients), les nouveaux mots de
passe vérifiés contre ceux qui ont fuité, un mail après chaque changement d'un mot de passe ou d'un second facteur, le
changement d'`APP_SECRET`, et des limites partagées par les serveurs.

## Changer APP_SECRET

Chaque clé de l'app vient d'`APP_SECRET` : les secrets de TOTP et ceux des endpoints des webhooks, scellés dans la base
(chiffrés et authentifiés), les codes de secours gardés en BLAKE2b avec une clé (un hash qu'on ne peut refaire sans la
clé), les curseurs des pages, les challenges de la preuve de travail, les adresses signées des images. Un nouveau
secret seul les rendrait tous illisibles d'un coup. `APP_SECRET_OLD` donne les secrets d'avant, séparés par des
virgules, comme le font `SECRET_KEY_FALLBACKS` de Django et les rotations des chiffreurs de messages de Rails : ce
qu'un ancien secret a scellé ou signé s'ouvre encore, et tout ce qui est nouveau est scellé et signé sous le nouveau
seulement. À son démarrage, un processus qui a `APP_SECRET_OLD` scelle à nouveau sous le nouveau secret chaque valeur
qu'un ancien a scellée (`app.Reseal` ; chaque écriture attend la valeur qu'elle a lue, si bien que tous les processus
peuvent le faire en même temps), puis dit que c'est fini : une ligne du journal, `secret rotation: done, APP_SECRET_OLD
can be taken away`, et un événement `secret` dans l'admin. Un code de secours ne peut pas être haché à nouveau sans le
code, que seul l'utilisateur a : les anciennes clés vont dans un trousseau de la base, scellé sous le nouveau secret, et
ne servent qu'à ces codes, jusqu'à ce qu'il n'en reste aucun de plus vieux que le changement. Les sessions et les clés
des programmes sont des hashs de leurs propres secrets tirés au hasard, et les octets des fichiers sur SQL sont scellés
avec une clé de leur propriétaire gardée dans la base : aucun ne vient d'`APP_SECRET`, et un changement de secret les
laisse comme ils sont. OWASP ASVS 5.0 (V13) demande que les secrets soient gardés à part du code, et qu'on puisse les
changer.

Quand le secret a fuité (une copie des réglages, un journal, un ancien employé), ou une fois par an :

1. Tirer un nouveau secret : `openssl rand -base64 48`.
2. Démarrer chaque serveur avec `APP_SECRET` le nouveau et `APP_SECRET_OLD` l'ancien (tous à la fois, ou l'un après
   l'autre : chacun ouvre ce que les autres scellent).
3. Attendre la ligne `secret rotation: done` (ou l'événement `secret` dans l'admin). `Unopened` au-dessus de 0 compte
   des valeurs scellées sous un secret qu'aucun des deux ne donne : elles viennent d'un secret perdu avant ; le journal
   n'en nomme aucune.
4. Redémarrer chaque serveur sans `APP_SECRET_OLD`. Tout s'ouvre, les codes de secours aussi ; les curseurs des pages
   et les adresses signées des images faits avant sont refusés (une page redemande, un curseur vit quelques minutes).
5. Après une fuite, aussi : les sessions ne viennent pas du secret et restent, mais ce qui a fuité avec lui peut
   demander le même soin : de nouveaux tokens de Cepheus et de nouvelles clés des fournisseurs si la même copie les
   avait, les sessions d'un utilisateur terminées (`POST /admin/users/:id/signout`) si son compte est en doute, et les
   événements des jours d'avant relus.

```sh
export APP_SECRET="$(openssl rand -base64 48)" APP_SECRET_OLD="$(cat /etc/invoices/secret)"
cesia run --workers 4 --allow ... src/main.ce    # then, once "secret rotation: done" shows, again without APP_SECRET_OLD
```

Un module déclare les champs qu'il scelle avec `app.SealedField(Kind.Field, "usage")` (`Module(..., sealed = [...])`),
et une app les siens (`app.Of(..., sealed = [...])`) ; `app.Seal(texte, "usage", env)` et `app.Unseal(texte, "usage",
env)` les scellent et les ouvrent, sous la clé de cet usage tirée du secret. Le test, sur un fork de Cepheus et sur
SQLite :

```cesia norun hide=code
(* For the check of this page: the packages its code uses, and the names it takes from the invoices of
   examples/invoices, unknown here. *)
use deps/www-celestial/centauri/src/app
use deps/www-celestial/centauri/src/apptest
use deps/www-celestial/centauri/src/auth
use std/json
App = json.Parse("{}")!
Books = json.Parse("{}")!
Client = json.Parse("{}")!
Invoice = json.Parse("{}")!
new = json.Parse("{}")!
old = json.Parse("{}")!
```

```cesia norun
t1 = apptest.Start(App, settings = {Secret: old})?
(* ... TOTP turned on, recovery codes, a webhook's secret sealed *)
t2 = apptest.Start(App, settings = {Secret: new, SecretOld: old}, on = t1)?   (* the same database, a new secret *)
done = app.Reseal(t2.Env)?          (* {Resealed: 2, Unopened: 0, Kept: 1, Done: true} *)
t3 = apptest.Start(App, settings = {Secret: new}, on = t1)?   (* the old one gone: TOTP and recovery codes still work *)
```

## Des rôles qui ne voient que certains kinds

Le troisième mur, après le rôle de chaque endpoint et le tenant de chaque chose : un rôle dont les requêtes ne lisent et
n'ajoutent que certains kinds, quoi que fassent ses handlers (les fonctions qui traitent les requêtes). Un comptable
extérieur lit les clients et les factures, ajoute des factures, et les salaires ne sont jamais à lui, même à travers un
endpoint ouvert par erreur à tout utilisateur connecté :

```cesia norun
App = app.Of([auth.Module(), Books], roles = {owner: ["admin"], admin: ["accountant"], accountant: []},
  rights = {accountant: app.Rights(read = [Client, Invoice], add = [Invoice])})
```

Les requêtes d'un utilisateur dont tous les rôles tombent sous des rôles à `rights` (ici, un comptable seul ; un admin
inclut le comptable, et n'est pas restreint) reçoivent en `r.Db` une base qui ne fait que ce que les droits permettent,
avec les règles du token par kind de Cepheus (G16) : `Get` ne donne que les faits des kinds lus (un salaire par son id
est un 404), un `Find` ou un `Watch` qui nomme un kind non lu, même dans `Not`, `Or`, `And`, `Optional` ou `Match`, est
un 403, une écriture n'ajoute qu'aux kinds permis, un `Incr` vers un autre kind et un lien vers un kind non lu sont
refusés, et les règles, les transactions SQL et le SQL sous la base sont refusés (ils lisent tous les kinds). Les
routes des modules de Centauri (les comptes, l'admin, les jobs...) gardent la base de l'app ; un super-admin n'est
jamais restreint. Un rôle ou un kind des `rights` que l'app n'a pas l'arrête à son démarrage.

Sur Cepheus, chacun de ces rôles a son propre token, dont le serveur tient les droits, si bien que même un bug de l'app
ne peut pas aller au-delà : `APP_ROLE_TOKENS` les donne, et en prod un rôle sans son token arrête le démarrage, en
nommant la commande :

```sh
cepheus token add books-accountant --database "books=read:client,invoice;add:invoice" --config /etc/cepheus/cluster.toml > /etc/books/accountant.token
export APP_ROLE_TOKENS="accountant=$(cat /etc/books/accountant.token)"
```

Sur PostgreSQL, MySQL et SQLite, la vérification est celle de Centauri seulement : SQL n'a pas de token par kind. Son
équivalent là-bas est un utilisateur de la base par rôle, avec des `GRANT` sur les tables du rôle (`GRANT SELECT ON
client, invoice TO accountant; GRANT INSERT ON invoice TO accountant;`), que PostgreSQL et MySQL ont et que Centauri ne
crée pas ; SQLite n'a pas d'utilisateurs du tout.
