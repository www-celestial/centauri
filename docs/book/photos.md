# A profile photo

The task: a member sends a photo from his phone, of 12 megapixels and 4 MB; every page shows it sharp on every screen and
light on every network, in the format each browser reads best; a page keeps its place and shows a blur of its colours
while it loads; the place where it was taken never leaves the server; a new photo replaces the old one, and a photo
deleted takes its copies with it. And nobody makes the server decode a bomb, serves a script as an image, asks it for
sizes it never offered, or sees another office's photo. The code is `src/images/images.ce` (its contracts in
`src/images/endpoints`), its tests `tests/images.test.ce`; the example is the module `profile` of `examples/notes`,
checked by `isSentShownReplacedDeleted` in `examples/notes/tests/profile.test.ce`.

What it uses: [std/image](https://github.com/www-celestial/cesia/blob/main/docs/book/images.md) (libvips, in a walled
worker), the files of [the scan of an invoice](scans.md) (`app.Files`, a body read in pieces, Cepheus's vault), a
[job](nightly-report.md) in the group of the write, and the app's key for the signed addresses.

![From the upload to the page: the photo kept, its variants made by a job, served at signed addresses](images/photos-flow.svg)

## 1. The module, the kind, the contract

```cesia norun hide=code
(* For the check of this page: the packages its code uses. *)
use deps/www-celestial/cepheus/cesia/cepheus
use deps/www-celestial/centauri/src/api
use deps/www-celestial/centauri/src/app
use deps/www-celestial/centauri/src/auth
use deps/www-celestial/centauri/src/images
use deps/www-celestial/centauri/src/images/endpoints as ie
use std/dict
use std/result
use std/value
```

An app lists the images module with its kinds of images. A kind of images is a kind of files (each thing a file, with
its tenant, name, size, type, parts, owner) with what std/image read of it: its width and height upright, its format,
frames and transparency, the hash of its bytes, its state, its placeholder.

```cesia norun
Photos = images.Kind("profile_photo")
Profile = app.Kind("profile", {Tenant: cepheus.Link(), User: cepheus.Link(), Key: cepheus.Text(unique = true), Photo: cepheus.Link()})
```

`images.Module(kinds = [Photos])` brings the kind of the variants, the settings `APP_IMAGE_*`, the jobs that make and
take away the variants, the address that serves them, the script of the placeholders, and the admin's endpoints. An
app without it loads none of it.

The contract: an upload of an image (`ie.ImageUpload`, an [`api.Upload`](scans.md#1-the-contract) of the types of
images, 20 MB at most by default), and what a page needs to show one, `ie.Picture`:

```cesia norun
SetPhoto = ie.ImageUpload("/me/photo", most = 10485760, out = ie.Picture, role = "member", about = "Sends my photo.")
MyPhoto = api.Get("/me/photo", out = ie.Picture, role = "member", about = "My photo.")
DropPhoto = api.Delete("/me/photo", role = "member", about = "Deletes my photo.")
```

A page sends the file itself as the body: `fetch("/me/photo?name=" + encodeURIComponent(file.name), {method: "POST",
body: file, headers: {"content-type": file.type}})`, and gets the picture back:

```json
{"Id": 65547, "Width": 1600, "Height": 1200, "State": "ready", "Sizes": "96px", "BlurHash": "LLFF:5M{IAWW~WxZt8Rk$et8oMM{",
 "Src": "/_images/6c0e…/65547/640x0-inside.jpeg",
 "Srcset": "/_images/9a41…/65547/160x0-inside.jpeg 160w, /_images/…/320x0-inside.jpeg 320w, … 1280w",
 "Sources": [{"Type": "image/avif", "Srcset": "… 160w, … 1280w"}, {"Type": "image/webp", "Srcset": "…"}]}
```

## 2. The upload

```cesia norun
defn profileOf(user, r)
  rows = cepheus.Find(1, p -> {Where: [[p, Profile.Key, "$user"], [p, Profile.Tenant, r.User.Tenant]], Give: {Id: p}}, r.Db)?
  if value.Len(rows) == 0
    return result.Ok(missing)
  end
  result.Ok(dict.Put("Id", rows[1].Id, cepheus.Get(Profile, rows[1].Id, r.Db)?))
end

defn set(r, file)
  p = profileOf(r.User.Id, r)?
  old = if value.IsMissing(p) missing else dict.Get("Photo", p) end
  ops = if value.IsMissing(p) app.Facts(Profile, cepheus.New(2), {Tenant: r.User.Tenant, User: r.User.Id, Key: "$(r.User.Id)", Photo: cepheus.New(1)})
    else [cepheus.Expect(p.Id, Profile.Photo, old), cepheus.Add(p.Id, Profile.Photo, cepheus.New(1))] end
  id = images.Store(Photos, file, r, ops = ops, replaces = old)?
  images.Picture(images.Own(Photos, id, r)?, r.Env, sizes = "96px")
end
```

`images.Store(Photos, file, r, ops, replaces)` checks, in this order, and keeps:

1. The whole body, read as it comes (a body larger than `most` is a `413` before a byte is read; an upload cut short
   goes on from the bytes the app holds, [as a scan's](connection.md#6-uploads-and-downloads-that-go-on)).
2. Its format, from its bytes by `image.Type`, never from its name nor from the type its client sent: a page of HTML or
   an SVG sent as a PNG is a `415`, as are bytes of no image. JPEG, PNG, WebP, AVIF, HEIC, JPEG XL, GIF and TIFF are
   taken. SVG is refused, unless `APP_IMAGE_SVG=raster`: then it is taken and only ever served drawn as pixels, so its
   scripts never reach a browser.
3. Its size, from its header, read in std/image's walled worker before a pixel is decoded: past `APP_IMAGE_PIXELS` (50
   million, frames counted) it is a `413`. A PNG of 69 bytes that says 100,000 x 100,000 pixels (30 GB once decoded, a
   *decompression bomb*) stops there; one that takes more than `APP_IMAGE_SECONDS` to read is a `422`.
4. The original, kept as it came, as a file of `Photos` in Cepheus's vault, sealed with the key of its tenant, private:
   it is never served to anyone but through the app's own `app.Download` (an attachment, sandboxed, never cached).
5. In the same group of facts: the image, the job of its variants, the app's own facts (`ops`, here the profile that
   links it), and the deletion of the image it `replaces`. All of it is written, or none.

The answer comes before any variant exists: `State` is `"waiting"`, and the page may show the placeholder of its colour
or a spinner. The variants follow within a second or two.

## 3. The variants

The job `centauri.images` reads the image once, upright (the orientation a phone wrote in its Exif applied) and in sRGB
(a photo of a wide gamut or a CMYK scan converted), at the largest width it needs, and makes from those pixels each
variant:

- each width of `APP_IMAGE_WIDTHS` (160, 320, 640, 1280) under the photo's own, then its own when it is narrower than the
  widest: never enlarged, so a photo of 500 pixels has 160, 320 and 500;
- in each format of `APP_IMAGE_FORMATS` (AVIF, WebP, JPEG; the last is the fallback of `<img>`): JPEG progressive, at
  the qualities of `APP_IMAGE_JPEG_QUALITY`, `APP_IMAGE_WEBP_QUALITY` and `APP_IMAGE_AVIF_QUALITY` (80, 80, 50), AVIF at
  the effort 2 of 10 (section 11 says why); PNG instead of JPEG for an image with transparency; an animation (with
  `APP_IMAGE_ANIMATED=keep`) in WebP and GIF, its first frame otherwise;
- without any metadata: no Exif, no XMP, no IPTC, no comment, so neither the phone's position nor its maker reach a
  variant (`isPhonePlaceLeftOut`); and nothing after the image's end, so a JPEG followed by a script and a zip gives
  plain JPEGs (`isPolyglotDefused`).

![The four widths of a photo, as srcset offers them](images/photos-variants.png)

Each variant is a file of the kind `centauri_image_variant`, under a unique key: the image, the version of its bytes,
the variant. A job run twice (a server stopped in the middle, a retry) makes only what is missing, and two that race
write one each (`isJobRunTwiceKeptOnce`). A variant is written only while the image's version is there: an image
deleted or replaced meanwhile gets none. Then the placeholder, and the state `"ready"`. A job that fails is tried again,
8 times; then the image is `"failed"`, and the admin shows it.

## 4. Its addresses

A variant is served at an address that the server signs:

```text
/_images/SIG/ID/WIDTHxHEIGHT-FIT.FORMAT
/_images/2c86b3d1f0a4e7c95b1d3e8f6a2c4b07/65547/640x0-inside.webp
```

`SIG` is HMAC-SHA-256, under the app's key (from `APP_SECRET`), of the tenant, the image, the version of its bytes and
the variant; it is compared in constant time. A width changed, an id, a format, a fit, a signature taken to another
image or tenant, an address cut, missing or written another way (`0640x0`): all `404`, the same answer as an image
that doesn't exist (`isSignedAddressTamperProof`). A variant is answered with:

| header | value | why |
|---|---|---|
| `Content-Type` | the type of its bytes, as stored | never guessed |
| `Cache-Control` | `public, max-age=31536000, immutable` | a year, by the browser and every CDN, never asked again: a new photo has new addresses |
| `ETag` | the version of the file | a `304` to a cache that asks anyway |
| `X-Content-Type-Options` | `nosniff` | never read as another type |
| `Content-Security-Policy` | `default-src 'none'; sandbox` | no script, if it is opened as a page |
| `Cross-Origin-Resource-Policy` | `cross-origin` | a mail or another site of yours may show it |
| `Accept-Ranges` | `bytes` | ranges, as any file |

With `APP_IMAGE_ACCESS=tenant`, a variant is cached by the browser only (`private`) and served to a session of its
tenant only: for the photos of a medical file, not for avatars.

## 5. On the page

`images.Picture(img, env, sizes)` gives the picture of section 1: `Srcset` in the fallback format, a source of each
other format, `Src` (the largest width up to 640, for the browsers without srcset), the size (the page keeps its place
before it loads), the placeholder. `sizes` says how wide the page shows it, as HTML's: `"96px"` for an avatar,
`"(max-width: 600px) 100vw, 50vw"` for a photo in a column. For a page made on the server, `images.Html` writes the
element, every value escaped:

```cesia norun
defn card(img, env)
  images.Html(images.Picture(img, env, sizes = "96px"), "Ana's photo", class = "avatar")
end
```

```html
<picture>
  <source type="image/avif" srcset="/_images/…/160x0-inside.avif 160w, … 1280w" sizes="96px">
  <source type="image/webp" srcset="/_images/…/160x0-inside.webp 160w, … 1280w" sizes="96px">
  <img src="/_images/…/640x0-inside.jpeg" srcset="… 160w, … 1280w" sizes="96px" width="1600" height="1200"
       alt="Ana's photo" loading="lazy" decoding="async" class="avatar" data-blurhash="LLFF:5M{IAWW~WxZt8Rk$et8oMM{">
</picture>
<script src="/_images/placeholder.js" defer></script>
```

The browser takes the first format it reads (AVIF in Chrome, Firefox and Safari 16 and later, WebP in older ones, JPEG
in any), then the width that fills 96 CSS pixels on its screen: 160 on a screen of 1x, 320 on 2x and 3x. A Ceres page
reads the same `Picture` from the endpoint.

## 6. The placeholder

While the photo loads, the page shows its *placeholder*. Two kinds, as `APP_IMAGE_PLACEHOLDER` says (`blurhash`, `lqip`,
`both` or `none`): a [BlurHash](https://blurha.sh), 28 characters that say its colours as 4 x 3 waves of cosines, drawn
by the page; or an LQIP (a *low-quality image placeholder*), the photo 16 pixels wide as a WebP in an address of
`data:`, which the browser draws itself.

![The photo, its BlurHash as the page draws it, its LQIP](images/photos-placeholder.png)

The default is BlurHash, by these measures (two photos of 1500 x 1000 and 1780 x 2728, 11 runs each, the median and the
extremes, 2026-12-03, load 2.8 to 3.7):

| | BlurHash | LQIP |
|---|---|---|
| bytes in the page, for each photo | 28 | 175 and 199 (base64 doesn't compress) |
| time to make it on the server, from the pixels the job decoded | 9.1 ms [6.7, 12.3] and 12.8 ms [12.1, 15.4] | 10.5 ms [6.2, 30.3] and 13.8 ms [12.0, 15.7] |
| what the page needs | the script `/_images/placeholder.js`: 3.3 KB (1.5 KB compressed), once, cached a day; 0.2 ms to draw 32 x 32 pixels | nothing but a CSP that allows `img-src data:`, which Centauri's default (`default-src 'self'`) refuses |

The time on the server is the same; a page of 20 photos carries 560 bytes of BlurHash against 3.7 KB of LQIP; and the
LQIP needs the app to open its CSP to addresses of `data:`, which a page that shows what its users wrote should not.
The script draws each BlurHash on a canvas of 32 x 32 pixels laid under the `<img>` and stretched to its size (no
address of `data:` or `blob:` either), and takes it away as the image comes; its decoding is BlurHash's reference, each
cosine computed once for its column or row (0.2 ms against the reference's 0.86 ms, in Node 26, the same pixels to one
unit). `centauriImages.all(element)` draws those of a part of the page added later. A page without scripts, or a mail,
takes `lqip` or `both`.

## 7. Sizes the app never listed

A page that needs a square of 200 pixels for a card asks the server for its address; the browser gets it made at its
first request, then kept as a variant like the others:

```cesia norun
defn square(img, env)
  images.Url(img, env, width = 200, height = 200, fit = "attention", format = "avif")
end
```

`fit` is `image.Resize`'s (`"inside"`, `"cover"`, `"contain"`, `"fill"`) or a cover that keeps what matters:
`"attention"` (what a person looks at first: a face, skin, saturated colours) or `"entropy"` (the most detail).
`expires` (seconds since 1970) gives an address that answers `404` after it, for a link in a mail. Only the server
signs, so a client can't ask a size the app didn't give it; and what the app gives is bounded:
`APP_IMAGE_MAX_SIDE` (4096 pixels a side), `APP_IMAGE_SIZES` (when set, `200x200,64x64`, the only sizes made on demand),
a format of `APP_IMAGE_FORMATS` or of the image's own, and `APP_IMAGES_AT_ONCE` (4) made at once in a process, a
`503` past it (`isOnDemandBounded`). `APP_IMAGE_RESIZE=off` serves the listed variants only.

## 8. Replaced, deleted

A photo sent again replaces the old one in the group that keeps it: the old one's hash is retracted at once, so all its
addresses answer `404` at once, and the job `centauri.images.drop` takes its variants and its bytes away, a hundred at a
time. `images.Delete(Photos, id, r, ops)` does the same for a photo deleted:

```cesia norun
defn drop(r)
  p = profileOf(r.User.Id, r)?
  if value.IsMissing(p) or value.IsMissing(dict.Get("Photo", p))
    return app.Missing("You have no photo.")
  end
  images.Delete(Photos, p.Photo, r, ops = [cepheus.Expect(p.Id, Profile.Photo, p.Photo), cepheus.Retract(p.Id, Profile.Photo, p.Photo)])
end
```

A CDN that cached a variant keeps it until it is asked to forget it; its address, which nobody can make again, leads
to nothing else.

## 9. In the admin

The admin's Files page shows, for an app with the module, its images, the latest first, of a state or a kind: each
one's kind, name, pixels, format, bytes, state and variants. The one chosen opens in a new tab, has its variants made
again (after a change of `APP_IMAGE_WIDTHS` or `APP_IMAGE_FORMATS`, or a job that died), or is deleted with them; below,
the jobs that make the variants, run again from there when dead. The admin pages draw on a canvas, and Ceres has no
widget of an image yet: an image opens in the browser's own tab, and the table shows no thumbnail.

## 10. What it defends against

| threat | defense | test |
|---|---|---|
| a page of HTML, an SVG with a script, or any bytes sent as a PNG, then shown in the app's origin (stored XSS) | the format read from the bytes; SVG refused, or served drawn as pixels only; every variant re-encoded, `nosniff`, sandboxed | `isTypeReadFromTheBytes`, `isCachedForAYear` |
| a polyglot: a JPEG followed by a script and a zip, a GIF that is also JavaScript | the original private, an attachment, sandboxed; the variants made from the pixels only: nothing after the image remains | `isPolyglotDefused` |
| a decompression bomb: a PNG of 69 bytes that says 100,000 x 100,000 pixels | its size read from its header in the worker, refused (`413`) before a pixel is decoded; its bytes not kept | `isBombRefusedBeforeDecoding` |
| a decoder taken over by a crafted file (as CVE-2023-4863 of libwebp) | the decoders run in std/image's worker, behind seccomp and Landlock, never in the server's process; a crash or a time past `APP_IMAGE_SECONDS` is the image's error, not the server's | std/image's own tests |
| the place where a photo was taken, its phone, a comment, leaked by its variants | no metadata kept in a variant; the original never public | `isPhonePlaceLeftOut` |
| a name that climbs out of a folder, or adds a header | a file names no path; its name kept as its last part, without control characters or quotes | `isNameKeptHarmless` |
| sizes asked by the thousand to fill the disk and the CPU | only signed addresses; sizes bounded and listed; a few made at once | `isOnDemandBounded`, `isSignedAddressTamperProof` |
| an address changed (width, id, format, fit), signed for another image or tenant, expired, cut, missing | HMAC-SHA-256 of all of it under the app's key, compared in constant time; `404` alike | `isSignedAddressTamperProof` |
| another office's photo, by its id | `images.Own` (the tenant checked, `404`); with `APP_IMAGE_ACCESS=tenant`, its variants too | `isOtherTenantsPhotoHidden`, `apptest.Isolated` |
| a job run twice, or two at once | a unique key for each variant; written only while the image's version is there | `isJobRunTwiceKeptOnce`, `isReplacedThenDeleted` |
| markup in a name or an alt text written into the page | every value of `images.Html` escaped | `isHtmlEscaped` |

## 11. What it costs

Measured by `bench/images.ce`, in memory (apptest, a fork of the database, no network), on a lane of 4 cores, 11
rounds each, the median and the extremes (2026-12-03, load 2.4 to 3.8), for two photos of a camera: one of 1500 x
1000 pixels and 330 KB, one of 1780 x 2728 and 599 KB.

| | 1500 x 1000 | 1780 x 2728 |
|---|---|---|
| the upload, in the request (`images.Store`: format, header, original, job) | 2.6 ms [1.9, 11.4] | 4.2 ms [2.6, 16.4] |
| the job: 12 variants and the BlurHash, the photo decoded once | 670 ms [601, 1076] | 1154 ms [1008, 1550] |
| a variant served (its WebP of 640 pixels, 65 and 84 KB) | 0.31 ms [0.18, 0.45] | 0.28 ms [0.19, 0.58] |
| a `304` to a cache that asks again | 0.24 ms [0.14, 0.31] | 0.17 ms [0.14, 0.60] |
| a square of 200 pixels in AVIF, at the first request of its address | 69 ms [58, 106] | 62 ms [58, 109] |

The request is short because it decodes nothing: the photo's header is all it reads. With a real Cepheus, the
original's parts are forced to the disk of the vault before the answer, as [a scan's](scans.md#6-what-it-costs) are.
The job's time is mostly AVIF's. At its encoder's own effort, the four AVIFs of the first photo took 4.2 s and those of
the second 12.3 s; at the effort 2 of std/image's 10, which Centauri takes when `APP_IMAGE_EFFORT` is 0, they take 324
and 610 ms, for 1.7 and 3.3 % more bytes (effort 1 is faster again, but 13 % larger on the second photo: bytes that
every visitor carries). A variant served is a read of a file the job kept; a CDN in front serves it without asking the
app again for a year.

## 12. The settings

| Setting | Default | What |
|---|---|---|
| `APP_IMAGE_WIDTHS`, `APP_IMAGE_FORMATS` | `160,320,640,1280`, `avif,webp,jpeg` | the widths of the variants, never larger than the image; their formats, the last the fallback of `<img>` (`avif`, `webp`, `jpeg`, `png`, `jxl`, `gif`) |
| `APP_IMAGE_JPEG_QUALITY`, `APP_IMAGE_WEBP_QUALITY`, `APP_IMAGE_AVIF_QUALITY`, `APP_IMAGE_EFFORT` | 80, 80, 50, 0 | the quality of each format, 1 to 100; the effort of the encoders, 1 (fastest) to 10 (smallest); 0: AVIF at 2, the others at their encoder's own ([section 11](#11-what-it-costs)) |
| `APP_IMAGE_PIXELS`, `APP_IMAGE_SECONDS`, `APP_IMAGE_MAX_SIDE` | 50,000,000, 30 s, 4096 | the most pixels of an image, frames counted; the most time to read or make one; the largest side made on demand |
| `APP_IMAGE_SVG`, `APP_IMAGE_ANIMATED`, `APP_IMAGE_PLACEHOLDER` | `refuse`, `first`, `blurhash` | SVG refused or `raster`; an animation's `first` frame or all of them (`keep`); `blurhash`, `lqip`, `both` or `none` |
| `APP_IMAGE_ACCESS`, `APP_IMAGE_RESIZE`, `APP_IMAGE_SIZES`, `APP_IMAGES_AT_ONCE` | `public`, `signed`, none, 4 | variants cached by everyone, or by the browser and for the tenant only (`tenant`); sizes made on demand (`signed`) or not (`off`); the only sizes made on demand (`200x200,64x64`); how many are made at once in a process |

A wrong setting stops the start with its reason (`APP_IMAGE_WIDTHS=160,abc`, a format no encoder writes).

## Beside the others

```ruby
# Rails, Active Storage: variants made at the first request of their URL (signed with the app's secret), or in a job
# with preprocessed, by image_processing on libvips or ImageMagick in the app's process; the type by Marcel (its bytes,
# then its name)
class User < ApplicationRecord
  has_one_attached :avatar do |a|
    a.variant :thumb, resize_to_limit: [160, 160], format: :webp, preprocessed: true
  end
end
# <%= image_tag user.avatar.variant(:thumb) %>: one size, one format; srcset and <picture> written by hand
```

```javascript
// Next.js, next/image: a srcset of widths, WebP or AVIF by Accept (images.formats), made at the first request by sharp
// in the server's process; any width of deviceSizes and imageSizes for anyone (no signature); blurDataURL is an LQIP
<Image src={user.photoUrl} alt="Ana" width={96} height={96} sizes="96px" placeholder="blur" blurDataURL={user.lqip} />
```

Both decode in the process that serves the app, where a flaw of a decoder is a flaw of the server; Centauri decodes in
a walled worker. Active Storage makes the sizes the app declares, Next.js any of its widths for any client, Centauri the
listed ones by a job and the others only at an address it signed. imgproxy, a server of its own beside the app, signs
its addresses as Centauri does, and has the same walls only if you build them around it. Their speed is not measured
here.

Next: back to [the index](index.md).
