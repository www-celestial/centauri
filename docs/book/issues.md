# Issues: a bug found, fixed and proven fixed

The task: in production, paying an invoice fails now and then with an error. Find it among the others, see who it
hits and since when, fix it, ship the fix in version 1.4, and know, with numbers, that it is really fixed; then catch
it at once if it ever comes back.

What it uses: nothing to write in a handler. Every error of the app becomes an event of an **issue**, kept in Cepheus
beside the app's data, and the admin pages show them under **Activity > Issues**. Two settings matter: `APP_VERSION`,
the version that runs, and `APP_ISSUES`, on by default.

A few words first. An **issue** is every event of one bug: the same error, met a thousand times, is one issue of a
thousand events, not a thousand lines of log. What tells two events of one bug from two bugs is the **fingerprint** of
an error, a short hash of what does not change from one event to the next (section 2). An issue is **resolved** when
someone says the bug is fixed; it **regressed** when an event of a version that should have the fix comes again. A
**deploy** is the start of a new version of the app. Sentry and GlitchTip, the best known trackers of errors, use the
same words; [section 9](#9-beside-sentry-and-glitchtip) says what each does better.

## 1. An error in production, and its issue

The invoices with a month of data and their admin pages, the issues of that month in them:

```sh
cd examples/invoices
cesia build --target wasm admin/page.ce
cesia do admin-serve
# http://127.0.0.1:8090/admin, super@app.test, "correct horse super"
```

**Activity > Issues** lists the issues, the last seen first. The chips filter them by state, with the count of each;
`/` goes to the search (title, place, kind or fingerprint); a click on a title of a column sorts by it. The side bar
says **1 regressed** in red as soon as one is; the dashboard's strip, the issues new in the last 24 hours and the
regressions.

![The page Issues of the admin: the chips Unresolved 2, Regressed 1, Resolved 1, Ignored 1, All 5; the search; a table of two unresolved issues, a TypeError of the pages and a refusal of the bank, with their events, users, version and when they were last seen; Issues in the side bar with 1 regressed in red.](images/admin-issues.png)

Where the events come from, with nothing to write:

| an error | its issue | where |
|---|---|---|
| a handler's `Err` that is the server's fault (a 500, the database away, a file system error) | kind `err:` and the `Kind` of the error (`err:io`, `err:cepheus.unreachable`), its place the route | `src/app/serve.ce` |
| a handler that stops on a bug (a key missing, a field of `missing`) | kind `cesia`, its place the file of the app the bug is in; the client gets a 500 with the number of its request, nothing of the bug | Cesia's `http.Serve(failed = ...)`, [std/http](https://github.com/www-celestial/cesia/blob/main/docs/book/http.md) |
| a live action that stops on a bug | the same, its route the action's name | Cesia's `live.Route(failed = ...)` |
| a job's try that fails | kind `cesia` for a bug, `err:` and its kind for an `Err`, its place the job | `src/jobs/jobs.ce` |
| an error of a page (JavaScript, a promise rejected, a trap of WebAssembly, a refusal of the CSP, a file that didn't load) | kind its type, its place its two innermost frames; `Untrusted`: anybody can send one | `POST /telemetry`, [telemetry](telemetry.md#4-what-the-pages-tell) |
| an error the app tells itself | `app.Report(r, {Message, Kind, ...})`, anywhere: a queue's message that failed, a partner that answered nonsense | the app |

An answer the app chose makes none: an `app.Fail` of 4xx is the client's mistake, a `Fail(503)` a door closed on
purpose; only `Fail(500)` says the server failed.

Recording costs a request nothing while it doesn't fail: the hooks are values carried in the server's options. A
request that fails hands its error to the **recorder** of its process, one message, and answers at once; the recorder,
started at the first error, gathers the events of each issue and writes each at most once a second: its counts exact,
a few of its events kept as **samples** (the first of each version, and the newest, at most `APP_ISSUES_RATE` a minute).
Its line of log names the issue: `"Issue":"c97551acdcc80b82"`.

## 2. One issue per bug: the fingerprint

The fingerprint of an error is 16 hexadecimal digits of the BLAKE2b of three things:

- its **kind**: `cesia` for a bug of Cesia, `err:` and its kind for an `Err`, the type of a page's error;
- its **place**: for a bug, the file of the app it is in, its line left out (a line moved by a fix elsewhere keeps its
  issue); a bug in `std/` or `deps/` takes the route too; for a page, its two innermost frames, file and function; for
  any other, its route or its job;
- its **message**, with what changes from one event to the next masked: numbers, ids, quoted values, addresses.

| the message | as its fingerprint sees it |
|---|---|
| `Invoice 42 was not found.` | `Invoice <n> was not found.` |
| `This dictionary has no key: the text "Rate".` | `This dictionary has no key: the text <q>.` |
| `Can't reach 10.0.0.12:5432.`, `Can't reach [2001:db8::7]:5432.` | `Can't reach <ip>.` |
| `Hash mismatch: a3f9c2d1e8b74f60 is not 0b1c2d3e4f5a6978.` | `Hash mismatch: <id> is not <id>.` |
| `Card 4111111111111111 of ana@example.com refused.` | `Card <number> of <email> refused.` |

The last line is masked before it is even kept: an issue holds no address of mail, no run of 6 digits (a card, a
phone), no token, no query of an address, in its title, its message, its stack or its samples, from the server and
from the pages alike (the masks of [telemetry](telemetry.md#4-what-the-pages-tell)). The users and the tenants an issue
met are kept as hashes keyed by the app's secret, counted exactly up to 64, then by a HyperLogLog (Flajolet and
others, 2007) of 256 registers, within about 6.5 %.

The same bug met by a page and by its server, one in Cesia compiled to WebAssembly and the other on the server, has
the same kind and the same file: one issue, of both sides (`Side` says `client,server`).

**An app's own groups.** An `Err` with a `Fingerprint`, as `result.Err({Kind: "gateway", Message: m, Fingerprint:
"bank"})`, or `app.Report(r, {Message: m, Fingerprint: "bank"})`, makes its own group, whatever its message says.
`APP_ISSUES_GROUPS` names groups by rule, `name=pattern` with commas, the pattern matched against "kind place message",
`*` any run: `APP_ISSUES_GROUPS="bank=err:gateway*,db=err:cepheus*"`.

## 3. The fix, resolved in 1.4

The issue opened shows its message, the file of the bug, its events a day, the users and tenants it met (9 users of
5 offices), its versions (1.3 only) and its route. The bug: an invoice without a tax line has no rate to read.

```diff
-  rate = office.Rates[invoice.Tax]
+  rate = dict.GetOr(invoice.Tax, office.Rate, office.Rates)   (* no tax line: the office's rate *)
```

The fix goes out in 1.4. The app knows its version by `APP_VERSION` (the version `app.Of` gives when unset), and each
start of a version it has not started before writes a **deploy**, an event `deploy` that the charts mark. In the sheet,
**Resolve in this version** with 1.4: the events of 1.3 that still come, from a server not yet updated or a page left
open, are expected; an event of 1.4 or later is a regression.

| state | what it means | the next event of it |
|---|---|---|
| unresolved (`open`) | nobody said it is fixed | counted |
| resolved, **now** (Resolve) | fixed in the version that runs | of this version or a later one, after now: regressed |
| resolved **in a version** (Resolve in this version) | fixed in that version, deployed or not yet | of that version or a later one: regressed; of an older one: expected |
| resolved **in the next version** | fixed in what is not deployed yet | of a version after the one that runs: regressed |
| ignored, for an hour, a day, until 100 more, for good | not worth a look now | counted; open again when its time or its count is past |
| regressed | resolved, and it came back | counted, alerted once |

A version written as dotted numbers is compared as numbers (1.10 is after 1.9); any other, as a commit's hash, by the
time of its first deploy. Each change of a state is an event of the history (`issue-resolved`, `issue-ignored`,
`issue-reopened`, `issue-assigned`, `issue-note`), with who did it: the audit trail of the admin lists them. Several
issues checked in the table are resolved, ignored, reopened or assigned at once.

## 4. The proof

Five days later, the issue resolved in 1.4:

![The sheet of the issue This dictionary has no key: the text "Rate", resolved: a green card that says 0 events in the 120 h since 1.4 started and 6500 requests on its routes; under 0.462 per 1,000 requests at 95 % by the rule of three; a chance under one in a million had nothing changed; 4.4 per 1,000 before; the route's p99 340.4 ms before, 40.9 ms after; then its events a day for 30 days, which stop at the dashed line of 1.4.](images/admin-issue-proof.png)

Each line of the card, and why it is a proof:

- **0 events in the 120 h since 1.4 started**: the events of 1.4 and later, counted exactly, from the first start of 1.4.
- **6500 requests on its routes**: no event means little if nobody paid an invoice since. The admin's sampler, which
  reads the counters of each process every second for the dashboard, writes each minute the requests of each route,
  their 5xx and a sketch of their times, an hour a thing, at no cost to a request. The proof counts the whole hours
  after the fix only: the hour of the fix is in neither side.
- **under 0.462 per 1,000 requests, at 95 %**: the **rule of three** (Hanley and Lippman-Hand, 1983). With no event in
  n trials, the rate is under 3/n with 95 % confidence: no event in 6,500 requests puts it under 3 in 6,500.
- **a chance under one in a million**: had the fix done nothing, at the rate of before (29 events in 6,587 requests of
  the same length of time before the deploy), seeing none in 6,500 requests had a chance of (1 − r)^n, here 3.5 × 10⁻¹³.
- **before and after**: the rate of the issue per 1,000 requests and per hour, and the 99th percentile of the times of
  its routes, from a DDSketch (Masson, Rim and Lee, 2019) that merges the minutes of every process with no loss, within
  1 %. A fix that removes an error by making the route slower shows here.

A proof can only be as good as its counts: `APP_ISSUES_KEEP` (30 days) bounds how far back the before goes, and an app
whose admin module does not run has no counts of requests; the card then says the events alone.

## 5. A regression caught

The export's bug, resolved two weeks ago, came back in 1.4:

![The sheet of the issue Can't read the field "Country" of missing, regressed: a red card that says Regressed in 1.4, resolved, it came back, its first event of that version the first sample of 1.4 below; the buttons Resolve, Resolve in the next version, Resolve in this version, Ignore and Assign to me; its events a day, with the dashed line of 1.4 and the green line of its resolve.](images/admin-issue-regressed.png)

Its first event of 1.4 is kept as a sample, with its message, its stack, its route, the request's number and its
trace. The state is `regressed`, the side bar says **1 regressed** in red, and an alert goes (section 6).

An issue only the pages told (every event `Untrusted`) is anybody's to make up: it never alerts, new, regressed or in a
spike, unless `APP_ISSUES_CLIENT_ALERTS=on`. It is still listed, counted and resolved like any other.

## 6. Alerts

Every `APP_ISSUES_ALERT_WAIT` seconds (60), the admin module claims the issues that wait for an alert and sends one mail
for all of them to the super-admins (or `APP_ISSUES_MAIL`), and one webhook each to `APP_ISSUES_HOOK`, in one write of
Cepheus with the claims: of several processes, one sends. Three alerts, each on unless `APP_ISSUES_ALERTS` leaves it
out (`none` for none): **new** (a first event), **regressed**, and **spike** (an hour with at least
`APP_ISSUES_SPIKE_MIN` events, 20, and `APP_ISSUES_SPIKE` times, 10, its mean hour of the 24 before; once in 6 hours at
most). Past `APP_ISSUES_ALERTS_MOST` (20) in an hour, they are held and counted in one event `issue-alert-held`: a flood
of errors is one mail a minute, and twenty an hour at most.

The mail, plain text (no title of an error goes in its subject, nor any markup anywhere):

```text
Subject: invoices: 1 issue, 1 regressed

Regressed in 1.4: Can't read the field "Country" of missing.
  cesia at src/invoices/month.ce, 41 events, version 1.4
  https://invoices.example/admin/#/issues/66445
```

The webhook, signed as [Standard Webhooks](partner.md) writes it (`webhook-id`, `webhook-timestamp`,
`webhook-signature`, HMAC-SHA256 under `APP_ISSUES_HOOK_SECRET`), sent by a job tried again after a backoff, never to
an address of this machine or a private network:

```json
{"type":"issue.regressed","timestamp":"2026-12-02T10:09:44Z","data":{"id":66445,"fingerprint":"8b7313120039c709",
"alert":"regressed","state":"regressed","title":"Can't read the field \"Country\" of missing.","kind":"cesia",
"place":"src/invoices/month.ce","side":"server","events":41,"users":4,"version":"1.4","first":"2026-11-12T12:03:22Z",
"last":"2026-12-02T10:09:44Z","url":"https://invoices.example/admin/#/issues/66445"}}
```

A receiver of Centauri checks it with `hooks.Verify`, as any webhook ([partner](partner.md)). Each alert sent is an
event `issue-alert`, in the admin's events and log.

## 7. The settings

| variable | default | what |
|---|---|---|
| `APP_VERSION` | the version of `app.Of` | the version that runs: each event carries it, each new one is a deploy; OpenTelemetry's `service.version` and the admin's brand too |
| `APP_ISSUES`, `APP_ISSUES_CLIENT` | `on`, `on` | the issues; the errors of the pages among them |
| `APP_ISSUES_MOST`, `APP_ISSUES_SAMPLES`, `APP_ISSUES_RATE`, `APP_ISSUES_KEEP` | 5000, 10, 10, 30 days | the issues kept at most (past them, one issue `overflow` counts the others), the samples of each, the samples a minute of each, the days of counts an hour |
| `APP_ISSUES_GROUPS` | none | the app's own groups, `name=pattern` with commas |
| `APP_ISSUES_TRACE_LINK` | none | the address of a trace in a viewer, `{trace}` in it, as `http://127.0.0.1:16686/trace/{trace}` |
| `APP_ISSUES_ALERTS`, `APP_ISSUES_MAIL` | `new,regressed,spike`, the super-admins | which alerts; to whom by mail |
| `APP_ISSUES_HOOK`, `APP_ISSUES_HOOK_SECRET` | none | a webhook for the alerts and its secret (`whsec_`, a secret: masked) |
| `APP_ISSUES_ALERT_WAIT`, `APP_ISSUES_ALERTS_MOST`, `APP_ISSUES_CLIENT_ALERTS` | 60 s, 20, `off` | the alerts of a minute in one mail; the most an hour; the alerts of what only the pages told |
| `APP_ISSUES_SPIKE`, `APP_ISSUES_SPIKE_MIN` | 10, 20 | a spike: so many times its mean hour, and so many events at least |

The API, for the role super only, served by every app (`api.AdminOfIssues`): `GET /admin/issues` (a state, a search),
`GET /admin/issues/:id` (an issue whole, its samples and its proof), `POST /admin/issues/:id/state`,
`PUT /admin/issues/:id/assignee`, `POST /admin/issues/:id/notes`, `POST /admin/issues/bulk`,
`GET /admin/issues/summary` (the dashboard's strip).

## 8. What an attacker or a flood tries

Each threat with its test, in `tests/issues.test.ce`:

| threat | defense | test |
|---|---|---|
| a flood of one error | counts exact, samples at most `APP_ISSUES_RATE` a minute, one write a second an issue; past 10,000 errors waiting for the recorder, dropped and counted (`centauri_issues_dropped_total`) | `isFloodBounded` (3,000 events: one issue, 3,000 counted, 12 samples at most) |
| more groups than the app should keep (made-up messages) | `APP_ISSUES_MOST` issues, then one issue `overflow` counts the rest; 20 versions, 20 routes, 10 browsers, 50 notes an issue; counts an hour for `APP_ISSUES_KEEP` days | `isGroupsBounded`, `isResolvedNowAndProvenByItsRoutes` (the hours of the routes let go) |
| personal data in a message, a stack, an address | masked before anything is kept, on the server and from the pages: mail, runs of 6 digits, tokens (a whole JSON Web Token), queries; users and tenants kept as keyed hashes, a sample naming its account only with `APP_TELEMETRY_USER=on`, as the telemetry | `isPersonalDataMasked`, `isUsersCounted` |
| markup in an error | kept as a text; the admin gets JSON and draws text; the mail is plain text, its subject holds counts only | `isMarkupKeptAsText`, `isAlertedOnceByMailAndHook` |
| errors made up by a page | `Untrusted`; an issue only pages told alerts nothing unless `APP_ISSUES_CLIENT_ALERTS=on`; the limits of `/telemetry` | `isPagesOnlyIssueQuiet` |
| a spam of alerts | one mail a round, `APP_ISSUES_ALERTS_MOST` an hour, then held and counted; a spike once in 6 hours | `isAlertsCappedAnHour` |
| two processes alerting twice | each claim an `Expect` of its alert in the group of the mail: one wins | `isAlertedOnceByMailAndHook` (a second round sends nothing) |
| a tenant reading the platform's issues | every endpoint of the role super; a tenant's owner gets 403 | `isForTheSuperAdminsOnly`; admin `isEveryEndpointForSuperOnly` |
| a bug in the recorder itself | it runs supervised: a bug is logged, counted, and it starts again on the same channel | `isFloodBounded` and the rest run through it |

## 9. Beside Sentry and GlitchTip

What it costs, measured by `bench/issues.ce` in the program, without the network (7 rounds of 2,000 calls, the order
alternated, the time of the recorder's grouping and writes counted in; pinned to one physical core, a load of 5 to 6
on 8 cores from other work, each run in a scope of 3 GB):

| a call | `APP_ISSUES=off` | on |
|---|---|---|
| a request that answers 200 | 22.1 µs [14.0, 27.3] | 19.1 µs [14.8, 25.2]: the same (Mann-Whitney, p = 0.62) |
| a request whose `Err` is a 500 | 36.2 µs [29.5, 46.7] | 98.8 µs [88.6, 313.7] (p < 0.001) |
| an error of a page, with its stack | 0.6 µs | 170.2 µs [65.2, 416.9] (p < 0.001) |

Medians [min, max]. A request that answers pays nothing: beside Centauri's main on `bench/micro.ce`, the seven
requests of that bench show no difference the measure can see (p from 0.05 to 0.90, and the one at 0.05 faster on
this side). An error pays its masking, its fingerprint and its share of the writes, 60 to 170 µs, once. An issue keeps
375 to 693 bytes of values in Cepheus, a sample 281 on average.

What each groups, on one set of 29 real-looking errors of 14 bugs (numbers, ids, quoted keys, addresses, tokens; the
corpus and its replay are in the job's notes of measure): Centauri makes **14** issues; the rules of Sentry's
parameterization (its source, `parameterization.py`, replayed by hand on the message, with no stack) make **18**,
splitting a quoted key, a token and an id like `user42`; GlitchTip, which hashes the title as it came, makes **29**, one
an event. None merged two bugs.

| | Centauri | Sentry self-hosted | GlitchTip |
|---|---|---|---|
| what runs | nothing more: the app's own processes and its Cepheus | about 40 containers (Kafka, ClickHouse, Snuba, Relay, Symbolicator, Redis, PostgreSQL...) | Django and PostgreSQL 14+, Valkey optional |
| its documented needs | the issues' kinds in the app's database | 4 cores, 16 GB of RAM and 16 GB of swap, 20 GB of disk | 512 MB of RAM (256 MB all in one) |
| a request with no error | nothing (a value in the server's options) | nothing on the server, an SDK in the app | the same |
| grouping | kind, the file of the app, the message masked | the stack's in-app frames first, then type and value parameterized; an AI (Seer) merges near issues | title, culprit and type, as they came |
| resolved in a version, regressions | yes, with the proof of the fix on the routes' requests | yes, and resolved in a commit | yes |
| personal data | masked before it is kept, both sides | scrubbed on the server by its rules | as the SDK sent it |

Where they win: they take errors from any program in any language through Sentry's SDKs, one tracker for many apps;
Sentry groups by the functions of a stack and reads source maps and debug files, ties an issue to the commit that made
it, and has years of integrations (Slack, Jira, GitHub); GlitchTip watches uptime too. Centauri's issues are for an app
of Centauri: no service to run, the proof of a fix from the app's own requests, and the same issue for a bug met by a
page and by its server.

## Further reading

- James A. Hanley and Abby Lippman-Hand, *If nothing goes wrong, is everything all right? Interpreting zero
  numerators*, JAMA 249(13), 1983: the rule of three.
- Philippe Flajolet, Éric Fusy, Olivier Gandouet and Frédéric Meunier, *HyperLogLog: the analysis of a near-optimal
  cardinality estimation algorithm*, AofA 2007: the users counted past 64.
- Charles Masson, Jee E. Rim and Homin K. Lee, *DDSketch: a fast and fully-mergeable quantile sketch with
  relative-error guarantees*, PVLDB 12(12), 2019: the p99 of the routes.
- Sentry, [Event grouping](https://docs.sentry.io/concepts/data-management/event-grouping/) and
  [Issue states](https://docs.sentry.io/product/issues/states-triage/); GlitchTip,
  [its sources](https://gitlab.com/glitchtip/glitchtip-backend) (`apps/event_ingest`).
