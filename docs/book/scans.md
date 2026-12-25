# The scan of an invoice

The task: an accountant joins the scan of an invoice (a PDF, a JPEG or a PNG, 10 MB at most), kept with the
database, sealed for his office; anyone of the office reads it back, whole or the pages a viewer asks by ranges; and
nobody passes a page of HTML off as a PDF, sends a file of a gigabyte, or reads another office's scan. The code is
`src/app/files.ce` (and the bodies in pieces of `std/http`), its tests `tests/files.test.ce`; the invoices' scan is
`scan` and `scanFile` in `examples/invoices/src/invoices/month.ce`, checked by `isScanKeptAndReadByRanges`.

What it uses: `api.Upload`, a body read in pieces as it comes (never whole), its type checked by its first bytes,
`app.Store` into Cepheus's vault by parts, `app.Download` with `Range`.

## 1. The contract

```cesia norun hide=code
(* For the check of this page: the packages its code uses, and the names it takes from the invoices of
   examples/invoices, unknown here. *)
use deps/www-celestial/centauri/src/api
use deps/www-celestial/centauri/src/app
use deps/www-celestial/cepheus/cesia/cepheus
use std/check
use std/dict
use std/value
use std/json
Invoice = json.Parse("{}")!
Scans = json.Parse("{}")!
e = json.Parse("{}")!
```

```cesia norun
Scan = api.Upload("/invoices/:id/scan", ["application/pdf", "image/jpeg", "image/png"], most = 10485760,
  out = check.Record({File: check.Id(), Size: check.Int(0)}), role = "accountant")
ScanFile = api.Get("/invoices/:id/scan", out = api.File(), role = "accountant")
```

A page sends the file itself as the body, with its type and its name: `fetch("/invoices/7/scan?name=scan.pdf", {method:
"POST", body: file, headers: {"content-type": file.type}})`. The handler gets `file`, `{Name, Type, Size, Read}`:

```cesia norun
@app.Serve(e.Scan)
defn scan(r, file)
  inv = app.Own(Invoice, r.Params.id, r)?
  f = app.Store(Scans, file, r)?
  cepheus.Write([cepheus.Expect(inv.Id, Invoice.Scan, dict.Get("Scan", inv)), cepheus.Add(inv.Id, Invoice.Scan, f)], r.Db, by = r.User.Id, why = r.Why)?
  {File: f, Size: file.Size}
end

@app.Serve(e.ScanFile)
defn scanFile(r)
  inv = app.Own(Invoice, r.Params.id, r)?
  if value.IsMissing(dict.Get("Scan", inv))
    return app.Missing("This invoice has no scan.")
  end
  app.Download(Scans, inv.Scan, r)
end
```

`Scans = app.Files("scan")` is its kind: each thing a file, with its tenant, name, size, type, parts, owner.

## 2. A body in pieces

Centauri serves an `api.Upload` with a route of `std/http` that takes its body in pieces (`http.Route(..., stream =
most)`): a body larger than one read, or than `APP_MAX_BODY`, comes to the handler as it reads it, a piece at a time (64
KiB at most), so the server never holds it whole. A body larger than `most` is a `413` before anything runs; a client
that sent `Expect: 100-continue` (curl does, for a large body) is told to go on only when the handler reads, so a
request refused first (a `401`, a type the endpoint doesn't take) never sends its body. Each piece has the request's
timeout, and the whole a second more for each 64 KiB: a client that sends a byte a minute is closed, one on a slow line
is not.

## 3. Its type, by its first bytes

The `Content-Type` a client sends proves nothing: Centauri believes it only when the file's first bytes say so
(`%PDF-` for a PDF, the signature of PNG, `FF D8 FF` for JPEG, `GIF8`, `RIFF....WEBP`, `PK` for zip and the files of
Office, UTF-8 without a NUL for text and CSV). A page of HTML sent as a PDF, a script sent as a PNG are a `415`
(`isTypeTrustedByItsBytesOnly`). And a file never runs in the app's origin: a download is an attachment
(`Content-Disposition: attachment`), its type never sniffed by the browser (`X-Content-Type-Options: nosniff`), under
`Content-Security-Policy: sandbox`, which forbids scripts if it is opened anyway.

## 4. In the vault, by parts

`app.Store(Scans, file, r)` stores the file as it comes, by parts of `APP_UPLOAD_PART` bytes (1 MiB), each a file of
Cepheus's vault (`cepheus.Put`: compressed, sealed with the key of its owner, the office, stored once), then one thing
of `Scans` that names them in order. One part at most is in memory. Cepheus has no `Put` of a file in pieces yet (it is
proposed); until then a file is its parts, which also keeps each request to Cepheus under its frame of 16 MiB. A file
cut short, or a part the database refuses, leaves no file: the parts written are deleted. Erasing the office's key
(`cepheus.Erase`) makes all its scans unreadable, on every disk and every copy. In a test, or in dev without a server,
the database is a fork, which holds no file: the parts are then facts of the fork, and the code is the same.

In [a database of its own](tenants.md), a tenant is no thing (his number there is another thing's, or nobody's): his
files still name him as their `Owner`, and are sealed with the key of that database, which goes whole with him; there
is then no key of the office's to erase.

Two arguments say more, and they are two things:

```cesia norun
use src/app

Scans = app.Files("scan")

officeScan(r, file, patient) = app.Store(Scans, file, r, sealer = patient)                    (* the office's file, sealed under the patient's key *)
ownScan(r, file, patient) = app.Store(Scans, file, r, owner = r.User.Id, sealer = patient)    (* the user's own file, sealed the same *)
ownPlain(r, file) = app.Store(Scans, file, r, owner = r.User.Id, sealer = 0)                  (* the user's own, sealed with the key of the database *)
```

- `sealer`, the thing whose key seals the bytes: any thing of `r.Db`, the database of the request, or 0 for the key of
  the database itself. The file keeps it as `Sealer` (itself, for 0). Erase that thing (`data.Erase`), and the bytes of
  every file sealed under it are read no more, those of an upload that was cut and went on too. Use it whenever the key is that of a patient, a case, a folder.
- `owner`, whose file it is: a user or a tenant, by his number on the platform, whatever the database; the tenant unless
  given. The export of an account holds the files whose `Owner` is the user, and the end of his account erases them.

Read the thing with `app.Own` before you give it: `Store` doesn't check that a patient is one of the user's office, and a
`sealer` that is missing (the `app.IdOf` of a bad number) is a 404, never a file sealed some other way. A copy of a file
that you write yourself takes its `Owner` and its `Sealer` both, and shares its `Parts`: `app.EraseFile` on one of the two
takes the bytes of the other, for good. `images.Store` takes the two arguments, for an image and
its variants.

`owner` without `sealer` is the older form: it names both at once. It is right for a user's own files with one database
for all. When each tenant has its own, a number there may be a thing's and a user's too, as every database numbers its
things from the same start; `Store` then records which one it is:

| the `owner` given alone | the file is |
|---|---|
| the asking user, `r.User.Id` | his; when a thing there has his number, the bytes are sealed under it as before, and the log warns |
| a thing there, no member of the tenant having its number | the thing's (`LocalOwner`), in no account's |
| another user, no thing there having his number | that user's |
| both a thing there and a member of the tenant | nobody can tell: the log warns, and an administrator [settles it](tenants.md#6-the-page--databases-) |

Give a `sealer`, and there is nothing to tell.

In dev on a server of Cepheus, a GET reads a fork of the database, which holds no file either: `app.Download` and
`app.Contents` read the bytes on the server it was made from.

`app.Download(Scans, id, r)` sends it part by part, reading only the parts under the range asked:

| `Range` | answer |
|---|---|
| none | `200`, the whole file |
| `bytes=0-99`, `bytes=900-`, `bytes=-100` | `206` and `Content-Range: bytes 900-999/1000` |
| starting past the end | `416` and `Content-Range: bytes */1000` |
| several ranges, another unit, a syntax it doesn't read | `200`, the whole file (as RFC 9110 allows) |

## 5. What it defends against

| threat | defense | test |
|---|---|---|
| a page of HTML or a script stored as a PDF, then opened in the app's origin (stored XSS) | the type believed by its first bytes only; downloads as attachments, never sniffed, sandboxed | `isTypeTrustedByItsBytesOnly`, `isStoredByPartsAndReadByRanges` |
| a file too large, or many at once, to fill the memory or the disk (upload bombs) | `most` refused before a byte is read; the body never whole (one part, one piece); `APP_UPLOADS_AT_ONCE` (16) uploads at once in a process, then `503`; Centauri never decodes a file, so a zip or an image that unpacks to gigabytes stays its own size | `isTooLargeRefused`, `isUploadsAtOnceBounded`, `isStreamedOverTheNetwork` |
| a slow upload that holds a connection (slowloris) | each piece within the timeout, the whole within the timeout plus a second a 64 KiB | `tests/net/http-pieces.ce` of Cesia |
| a name that climbs out of a folder (`../../etc/passwd`), or adds a header | a file names no path (its bytes are in the database); its name kept as its last part, without control characters or quotes | `isNameKeptHarmless` |
| another office's scan, by its id | `app.Own` (404) | `isOtherTenantsFileHidden`, `apptest.Isolated` |
| a range that wraps or overflows | a range read as one of numbers of 15 digits at most; past the end a `416` | `isStoredByPartsAndReadByRanges` |

## 6. An upload cut on the way

An upload cut on the way goes on from the bytes the app holds, sent with an `Idempotency-Key` (the headers of the tus
protocol, on this same endpoint), and a download cut goes on by `Range` and `If-Range`: [When the connection
drops](connection.md#6-uploads-and-downloads-that-go-on).

Next: [The unpaid invoices, live](live.md).
