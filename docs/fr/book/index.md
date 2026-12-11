# Centauri

Centauri est le framework backend de Cesia, sur la base de données Cepheus : le code sur lequel on bâtit le serveur
d'une app (l'application, le serveur et ses pages). Une app est une liste de modules, chacun un record (une valeur faite
de champs nommés) de ses kinds (un kind : une sorte de chose dans la base de données, comme les factures ou les
clients), de ses règles et de ses routes. Une route est un endpoint (une adresse de l'API avec sa méthode HTTP, comme
`POST /clients`) d'un contrat (ce qu'un endpoint prend, ce qu'il rend et le rôle qu'il demande, lu par le serveur et par
les pages), et la fonction qui y répond, déclarée par une étiquette au-dessus de cette fonction, `@Get("/hello", ...)`,
que le module prend dans son package. Tout ce qu'une app peut vouloir choisir est un réglage, avec un défaut : un tenant
(un client de la plateforme, comme un cabinet ou une entreprise, avec ses données à lui) ou plusieurs, l'inscription
ouverte, sur invitation ou fermée, les limites, les rôles, les blocages, la preuve de travail (proof of work : un petit
calcul que le navigateur doit faire avant d'envoyer, qui coûte cher à un robot), les fournisseurs (providers, comme
Google) avec lesquels se connecter, le second facteur, les langues. Le premier chapitre, Les bases, montre les choses
les plus simples une à la fois ; les autres sont des tutoriels : chacun fait une vraie tâche d'une vraie app, les
factures d'un cabinet, pas à pas, et finit sur des tests qui passent. L'app des tutoriels est dans
[`examples/invoices`](https://github.com/www-celestial/centauri/tree/main/examples/invoices), avec ses tests.

1. [Les bases](basics.md) : les choses les plus simples, une à la fois, chacune avec ce qu'elle répond : un nouveau
   projet, une route, ses paramètres de chemin et de requête, un corps JSON vérifié par une forme, les codes de statut
   et les erreurs, les comptes, la base de données, une route pour un rôle, une page, les réglages et un test, chaque
   route une étiquette au-dessus de son handler ; un contrat partagé avec une page, et ce qui garde une app rapide et
   scalable.
2. [Votre première API](first-api.md) : une ressource vérifiée par ses formes (une forme dit ce qu'une valeur doit être
   : un texte de 1 à 120 octets, un nombre entier...), listée par pages et par filtres, avec ses droits par rôle et par
   tenant. Les contrats, les routes étiquetées au-dessus de leurs handlers (`@app.Serve`), les formes, la sortie
   filtrée, les erreurs en Problem Details (le format standard des erreurs d'une API HTTP, RFC 9457), les pages par un
   curseur, `app.Own`, OpenAPI ; et un module fait par le générateur, `cesia do new-module`.
3. [S'inscrire et se connecter](sign-up.md) : les comptes, les mots de passe, les sessions (une session : le temps où
   un utilisateur reste connecté), la déconnexion partout, les tenants, les invitations, les rôles, et les défenses :
   les limites, les blocages, la preuve de travail, le piège à bots (un bot : un programme qui se fait passer pour un
   visiteur), les autres sites refusés, les headers (les lignes d'en-tête des réponses HTTP).
4. [Payer une facture une seule fois](pay-once.md) : un groupe d'écritures, tout ou rien, `Expect` pour un paiement
   fait une seule fois, des numéros sans trou (`app.Next`), `app.Retry`, et qui l'a payée : l'historique de Cepheus et
   les événements de Centauri.
5. [Réglages, profils et déploiement](settings.md) : les `APP_*` lus une fois à travers une forme, les profils dev,
   test et prod, la santé (health), les métriques, un arrêt qui ne perd aucune requête, TLS, une image (de conteneur).
6. [Des tests sans serveur ni Docker](testing.md) : `apptest`, une app en mémoire, des clients qui s'inscrivent et
   appellent ; les trois tests que Centauri fait de toute app, `Isolated`, `Fuzz`, `Surface`.
7. [S'inscrire avec une vérification de l'e-mail, et un mot de passe oublié](check-email.md) : des adresses vérifiées
   par le lien d'un mail, avant une session ou après, un nouveau mot de passe par le lien d'un mail, la même réponse
   qu'une adresse ait un compte ou non (le mail ; les jobs en arrière-plan, des travaux faits hors de la requête ; des
   codes gardés sous forme de hash, une empreinte d'où on ne peut pas revenir au code).
8. [Le rapport de chaque nuit](nightly-report.md) : un mail à 06:00 à Paris, une exécution par jour quel que soit le
   nombre de serveurs, réessayé quand le serveur de mail est en panne (les jobs dans le groupe de leur écriture ; des
   schedules, des horaires de cron sur de vrais fuseaux horaires ; les nouvelles tentatives, la liste des morts, SMTP
   sur TLS, Postmark).
9. [Le scan d'une facture](scans.md) : un fichier reçu à mesure qu'il arrive, son type vérifié par ses premiers octets,
   gardé par parties dans le vault de Cepheus (son coffre de fichiers), relu par plages (`api.Upload`, `app.Store`,
   `app.Download`, `Range`).
10. [Les factures impayées, en direct](live.md) : chaque page change quand la base de données change, depuis n'importe
    quel serveur, sans broker, l'intermédiaire qui d'habitude passe les messages d'un serveur à l'autre (WebSocket ;
    `cepheus.Watch`, une question à la base qui se relance à chaque changement ; la session et les droits ; les
    endpoints comme actions).
11. [Quand la connexion tombe](connection.md) : une page qui reste utilisable pendant une coupure et reprend
    après sans recharger : la ligne qui le dit, les actions gardées et faites une seule fois (`Idempotency-Key`),
    les vues live qui ne manquent rien, un changement par-dessus un changement montré comme un conflit
    (`app.Unchanged`), des envois et des téléchargements qui reprennent (`client.Upload`, `client.Download`).
12. [Prévenir un partenaire, et prendre ses réponses](partner.md) : des webhooks (des appels HTTP que l'app envoie à un
    partenaire quand quelque chose arrive) signés selon Standard Webhooks, réessayés, reçus une seule fois ; des appels
    qui n'atteignent jamais le réseau de l'app elle-même (SSRF : une requête qu'un attaquant fait faire au serveur) ;
    `Idempotency-Key` (le header qui fait qu'une requête envoyée deux fois n'est faite qu'une fois).
13. [Changer le schéma sans rien arrêter](schema.md) : des migrations (des programmes qui changent les données ou leur
    forme d'une version à l'autre) lancées une seule fois quel que soit le nombre de processus, un champ rempli,
    étendre puis resserrer (*expand, then contract*), et un champ renommé, changé de type ou retiré (`app.Rename`,
    `app.Retype`, `app.Drop`).
14. [Se connecter avec Google](google.md) : Google, Microsoft, Apple, GitHub ou tout fournisseur d'OpenID Connect, par
    le code et PKCE, l'ID token (le jeton que le fournisseur signe pour dire qui s'est connecté) vérifié par les clés du
    fournisseur, un compte lié par une adresse vérifiée ou créé à la première connexion (`SignInWith`, `OidcLink`,
    `OidcSignUp`, `apptest.Provider`).
15. [Passkeys et double authentification](passkeys.md) : des passkeys (des clés d'accès gardées par l'appareil, qui
    remplacent le mot de passe) de WebAuthn créées et utilisées, une inscription sans mot de passe, TOTP (le code à six
    chiffres d'une app d'authentification, qui change toutes les 30 secondes) et les codes de secours, la seconde étape
    d'une connexion sur chaque voie d'entrée, demandée à tous ou à certains rôles, et un appareil perdu
    (`apptest.Device`, `t.SetUp`).
16. [Une API pour un partenaire](partner-api.md) : une clé de programme (un secret qu'un programme envoie à la place de
    la session d'une personne) avec certains des rôles de celui qui l'a créée, montrée une fois, envoyée comme
    `Authorization: Bearer`, limitée à part, révoquée ; le document OpenAPI et un client généré à partir de lui.
17. [Traduire l'app](languages.md) : des catalogues de messages partagés avec les pages, les pluriels de CLDR (les
    règles de pluriel d'Unicode pour chaque langue), la langue du compte puis celle du navigateur, les erreurs et les
    mails traduits, le français fourni, les pages d'administration en français aussi (`i18n`, `Langs`).
18. [Ouvrir une fonction à un seul cabinet](flags.md) : des feature flags (des interrupteurs qui ouvrent une fonction)
    pour tout le monde, une part des utilisateurs, un tenant ou un utilisateur, basculés depuis les pages
    d'administration sans redémarrage (`flags`).
19. [Sécurité](security.md) : chaque menace du Top 10 de l'OWASP (la liste des dix risques les plus courants des
    applications web), et les autres, avec la défense de Centauri et son test.
20. [L'administration](administration.md) : les endpoints des pages du super-admin (l'administrateur de toute la
    plateforme, au-dessus des tenants), et ce qu'ils montrent.
21. [Les pages d'administration](admin.md) : les pages du super-admin dans le navigateur, en WebAssembly (le code
    compilé que le navigateur exécute). Elles montrent un tableau de bord en direct, les utilisateurs, les tenants, les
    événements, les incidents, le log (le journal du processus), les jobs, les webhooks, les fichiers, les réglages, les données de
    chaque kind changées sur place, la piste d'audit, les clés de programme, les feature flags, les seconds facteurs
    d'un utilisateur. Avec une image à chaque étape, votre propre page d'administration pour les factures, et les pages
    en français.
22. [Télémétrie](telemetry.md) : un clic lent retrouvé grâce à sa trace (l'histoire d'une requête, étape par étape),
    de la page jusqu'aux lectures de Cepheus, dans Jaeger (`APP_OTEL`, les traces, les métriques et les logs
    d'OpenTelemetry) ; ce que les pages disent à leur app de chaque visite, leur vitesse, leurs erreurs, leurs appareils
    et leur parcours, et ce que la loi la laisse garder sans demander (`APP_TELEMETRY_*`).
23. [Incidents](issues.md) : un bug trouvé parmi les erreurs de l'app, corrigé, résolu dans la version 1.4 et prouvé
    corrigé par les requêtes de ses routes depuis, puis une régression rattrapée et alertée (`APP_VERSION`,
    `APP_ISSUES_*`).
24. [Une photo de profil](photos.md) : une photo envoyée depuis un téléphone, son format lu dans ses octets et sa
    taille dans son en-tête avant qu'un pixel soit décodé, ses variantes pour `srcset` faites par un job (AVIF, WebP et
    JPEG, redressées, jamais agrandies, sans l'endroit où le téléphone était), servies à des adresses signées gardées en
    cache un an, un BlurHash pendant qu'elle charge, remplacée et supprimée avec ses variantes (`images.Kind`,
    `images.Store`, `images.Picture`, `APP_IMAGE_*`).
25. [Services, routes et commandes par annotation](services.md) : les paramètres d'un handler qui reçoivent les services
    de leurs noms, liés une fois au démarrage (`provide`, `@Service`, `@Maker`), des routes déclarées au-dessus de leurs
    handlers (`@Get`, `@Post`, `@Serve`), les commandes du programme de l'app (`@Command`), tous les problèmes du
    démarrage à la fois, une imitation dans un test en une ligne.
26. [Bases de données](databases.md) : les factures sur PostgreSQL, MySQL ou MariaDB, ou SQLite au lieu de Cepheus,
    par une seule URL (`APP_DATABASE_URL`) ; ce que donne chaque moteur ; la page d'installation du premier lancement et
    son code à usage unique ; toutes les données déplacées vers une autre base (`data`, `data.Move`).
27. [Fronts](fronts.md) : la même app servie en pages de templates avec htmx, en fichiers simples, en app d'une seule
    page ou en page de Ceres à de vrais chemins (`app.Templates`, `app.Static`, `app.Spa`, `app.Ceres`) ; des
    formulaires HTML simples à côté du JSON ; ce que lit un moteur de recherche, `robots.txt`, `sitemap.xml` et les
    balises des liens partagés.
28. [Recherche](search.md) : un champ de recherche qui trouve les factures et les clients par leurs mots pendant qu'on
    tape, les meilleurs d'abord, les mots en gras, dans le cabinet de l'utilisateur seulement et jamais au-delà des
    droits de son rôle, une page à la fois par un curseur scellé, et la recherche de l'admin à travers les cabinets
    (`data.Match`, `app.Search`, `api.Search`, `web.SearchBox`).
29. [Une base par tenant](tenants.md) : chaque cabinet dans une base à lui sur le serveur de Cepheus, ouverte à sa
    première requête et fermée quand personne ne s'en sert, ses jobs lancés à leur heure, déplacée sur un autre
    serveur, sauvegardée et restaurée seule (`APP_TENANT_DATABASES=own`, `r.Db`, `r.Platform`, la page « Bases de
    données »).

La référence des packages (un package : un dossier de fichiers Cesia groupés sous un nom), chaque nom public avec ses
paramètres, est sous [Référence](ref/index.html).
