# Centauri

Centauri is the backend framework of Cesia, on the database Cepheus: an app is a list of modules, each a record of its
kinds, its rules and its routes; a route is an endpoint of a contract and the function that answers it, declared by a
label above that function, `@Get("/hello", ...)`, which the module takes from its package. Everything an app may want to
choose is a setting, with a default: one tenant or many, sign-up open, by invitation or closed, the limits, the roles,
the lockouts, proof of work, the providers to sign in with, the second factor, the languages. The first chapter, Basics,
shows the simplest things one at a time; the others are tutorials: each does a real task of a real app, the invoices of
an office, step by step, and ends on tests that pass. The app of the tutorials is in
[`examples/invoices`](https://github.com/www-celestial/centauri/tree/main/examples/invoices), with its tests.

1. [Basics](basics.md): the simplest things, one at a time, each with what it answers: a new project, a route, its path
   and query parameters, a JSON body checked by a shape, status codes and errors, accounts, the database, a route for a
   role, a page, settings and a test, each route a label above its handler; a contract shared with a page, and what
   keeps an app fast and scalable.
2. [Your first API](first-api.md): a resource checked by its shapes, listed by pages and filters, with its rights by
   role and by tenant: contracts, routes labelled above their handlers (`@app.Serve`), shapes, the output filtered,
   errors as Problem Details, pages by a cursor, `app.Own`, OpenAPI; and a module from the generator, `cesia do
   new-module`.
3. [Sign up and sign in](sign-up.md): accounts, passwords, sessions, signing out everywhere, tenants, invitations,
   roles, and the defenses: limits, lockouts, proof of work, the trap for bots, other sites refused, headers.
4. [Pay an invoice once](pay-once.md): a group of writes, all or nothing, `Expect` for a payment made once, numbers
   without a gap (`app.Next`), `app.Retry`, and who paid it: the history of Cepheus and the events of Centauri.
5. [Settings, profiles and deployment](settings.md): `APP_*` read once through a shape, the profiles dev, test and
   prod, health, metrics, a stop that loses no request, TLS, an image.
6. [Tests without a server or Docker](testing.md): `apptest`, an app in memory, clients that sign up and call; the
   three tests Centauri makes of any app, `Isolated`, `Fuzz`, `Surface`.
7. [Sign up with an e-mail check, and a forgotten password](check-email.md): addresses checked by the link of a mail,
   before a session or after, a new password by the link of a mail, the same answer whether an address has an account
   or not (mail, background jobs, codes kept as their hash).
8. [The report of each night](nightly-report.md): a mail at 06:00 in Paris, one run a day whatever the servers, tried
   again when the server of mail is down (jobs in the group of their write, schedules of cron with real zones,
   retries, the dead list, SMTP over TLS, Postmark).
9. [The scan of an invoice](scans.md): a file sent as it comes, its type checked by its first bytes, kept in Cepheus's
   vault by parts, read back by ranges (`api.Upload`, `app.Store`, `app.Download`, `Range`).
10. [The unpaid invoices, live](live.md): every page changes as the database does, from any server, without a broker
    (WebSocket, `cepheus.Watch`, the session and the rights, the endpoints as actions).
11. [When the connection drops](connection.md): a page that stays usable through a break and carries on after it
    without a reload: the line that says it, actions kept and run once (`Idempotency-Key`), live views that miss
    nothing, a change over a change shown as a conflict (`app.Unchanged`), uploads and downloads that go on
    (`client.Upload`, `client.Download`).
12. [Tell a partner, and take his answers](partner.md): webhooks signed as Standard Webhooks, tried again, received once;
    calls that never reach the app's own network (SSRF); `Idempotency-Key`.
13. [Change the schema without a stop](schema.md): migrations run once whatever the processes, a field filled, expand then
    contract, and a field renamed, retyped or dropped (`app.Rename`, `app.Retype`, `app.Drop`).
14. [Sign in with Google](google.md): Google, Microsoft, Apple, GitHub or any provider of OpenID Connect, by the code
    and PKCE, the ID token checked by the provider's keys, an account linked by a verified address or made at the
    first sign-in (`SignInWith`, `OidcLink`, `OidcSignUp`, `apptest.Provider`).
15. [Passkeys and two-factor](passkeys.md): passkeys of WebAuthn made and used, a sign-up without a password, TOTP
    and recovery codes, the second step of a sign-in on every way in, asked of everyone or of some roles, and a lost
    device (`apptest.Device`, `t.SetUp`).
16. [An API for a partner](partner-api.md): a key of a program with some of its maker's roles, shown once, sent as
    `Authorization: Bearer`, limited apart, revoked; the OpenAPI document and a client generated from it.
17. [Translate the app](languages.md): catalogues of messages shared with the pages, plurals of CLDR, the account's
    language then the browser's, the errors and the mails translated, French shipped, the admin pages in French too
    (`i18n`, `Langs`).
18. [Open a feature to one office](flags.md): feature flags for everyone, a share of the users, a tenant or a user,
    turned from the admin pages without a restart (`flags`).
19. [Security](security.md): each threat of the OWASP Top 10, and the others, with Centauri's defense and its test.
20. [The administration](administration.md): the endpoints of the super-admin pages, and what they show.
21. [The admin pages](admin.md): the pages of the super-admin in the browser, in WebAssembly (a live dashboard, users,
    tenants, events, issues, log, jobs, webhooks, files, settings, the data of every kind changed in place, the audit trail,
    the keys of programs, the feature flags, a user's second factors), a picture at each step, your own admin page for
    the invoices, and the pages in French.
22. [Telemetry](telemetry.md): a slow click found through its trace, from the page to the reads of Cepheus, in Jaeger
    (`APP_OTEL`, OpenTelemetry's traces, metrics and logs); what the pages tell their app of each visit, their speed,
    errors, devices and journey, and what the law lets it keep without asking (`APP_TELEMETRY_*`).
23. [Issues](issues.md): a bug found among the app's errors, fixed, resolved in version 1.4 and proven fixed by the
    requests of its routes since, then a regression caught and alerted (`APP_VERSION`, `APP_ISSUES_*`).
24. [A profile photo](photos.md): a photo sent from a phone, its format read from its bytes and its size from its
    header before a pixel is decoded, its variants for `srcset` made by a job (AVIF, WebP and JPEG, upright, never
    enlarged, without the phone's place), served at signed addresses cached for a year, a BlurHash while it loads,
    replaced and deleted with its variants (`images.Kind`, `images.Store`, `images.Picture`, `APP_IMAGE_*`).
25. [Services, routes and commands by annotation](services.md): a handler's parameters that get the services of their
    names, bound once at the start (`provide`, `@Service`, `@Maker`), routes declared above their handlers (`@Get`,
    `@Post`, `@Serve`), commands of the app's program (`@Command`), every problem of the start at once, a fake in a test
    in one line.
26. [Databases](databases.md): the invoices on PostgreSQL, MySQL or MariaDB, or SQLite instead of Cepheus, by one URL
    (`APP_DATABASE_URL`); what each backend gives; the setup page of the first launch and its one-time code; all the
    data moved to another database (`data`, `data.Move`).
27. [Fronts](fronts.md): the same app served as pages of templates with htmx, plain files, a single-page app or a page
    of Ceres at real paths (`app.Templates`, `app.Static`, `app.Spa`, `app.Ceres`); plain HTML forms beside JSON; what
    a search engine reads, `robots.txt`, `sitemap.xml` and the tags of shared links.
28. [Search](search.md): a search box that finds the invoices and the clients by their words as one types, the best
    first, the words in bold, in the user's office only and never past his role's rights, a page at a time by a sealed
    cursor, and the admin's search across the offices (`data.Match`, `app.Search`, `api.Search`, `web.SearchBox`).
29. [A database for each tenant](tenants.md): each office in a database of its own on the server of Cepheus, opened at
    its first request and closed when unused, its jobs run when due, moved to another server, backed up and restored
    alone (`APP_TENANT_DATABASES=own`, `r.Db`, `r.Platform`, the page « Databases »).

The reference of the packages, every public name with its parameters, is under [Reference](ref/index.html).
