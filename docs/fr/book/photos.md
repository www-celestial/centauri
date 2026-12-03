# Une photo de profil

La tâche : un membre envoie une photo depuis son téléphone, de 12 mégapixels et 4 MB ; chaque page la montre nette sur
chaque écran et légère sur chaque réseau, dans le format que chaque navigateur lit le mieux ; une page garde sa place et
montre un flou de ses couleurs pendant qu'elle charge ; l'endroit où elle a été prise ne quitte jamais le serveur ; une
nouvelle photo remplace l'ancienne, et une photo supprimée emporte ses copies avec elle. Et personne ne fait décoder une
bombe au serveur, ne fait servir un script comme une image, ne lui demande des tailles qu'il n'a jamais offertes, ni ne
voit la photo d'un autre cabinet. Le code est dans `src/images/images.ce` (ses contrats dans `src/images/endpoints`), ses
tests dans `tests/images.test.ce` ; l'exemple est le module `profile` de `examples/notes`, vérifié par
`isSentShownReplacedDeleted` dans `examples/notes/tests/profile.test.ce`.

Ce qu'il utilise : [std/image](https://github.com/www-celestial/cesia/blob/main/docs/book/images.md) (libvips, dans un
worker emmuré : un processus à part, enfermé par le noyau), les fichiers du [scan d'une facture](scans.md) (`app.Files`,
un corps de requête lu en morceaux, le vault de Cepheus), un [job](nightly-report.md) (une tâche de fond) dans le groupe
de l'écriture, et la clé de l'app pour les adresses signées.

![De l'envoi à la page : la photo gardée, ses variantes faites par un job, servies à des adresses signées](images/photos-flow.svg)

## 1. Le module, le kind, le contrat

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

Une app liste le module des images avec ses kinds d'images (un kind est un type de choses que la base garde). Un kind
d'images est un kind de fichiers (chaque chose un fichier, avec son tenant, son nom, sa taille, son type, ses parties,
son propriétaire), avec ce que std/image en a lu : sa largeur et sa hauteur une fois redressée, son format, ses images
(frames) et sa transparence, le hash de ses octets, son état, son placeholder.

```cesia norun
Photos = images.Kind("profile_photo")
Profile = app.Kind("profile", {Tenant: cepheus.Link(), User: cepheus.Link(), Key: cepheus.Text(unique = true), Photo: cepheus.Link()})
```

`images.Module(kinds = [Photos])` apporte le kind des variantes, les réglages `APP_IMAGE_*`, les jobs qui font et
enlèvent les variantes, l'adresse qui les sert, le script des placeholders, et les endpoints de l'admin. Une app sans
lui n'en charge rien.

Le contrat : un envoi d'image (`ie.ImageUpload`, un [`api.Upload`](scans.md#1-le-contrat) des types d'images, 20 MB au
plus par défaut), et ce dont une page a besoin pour en montrer une, `ie.Picture` :

```cesia norun
SetPhoto = ie.ImageUpload("/me/photo", most = 10485760, out = ie.Picture, role = "member", about = "Sends my photo.")
MyPhoto = api.Get("/me/photo", out = ie.Picture, role = "member", about = "My photo.")
DropPhoto = api.Delete("/me/photo", role = "member", about = "Deletes my photo.")
```

Une page envoie le fichier lui-même comme corps : `fetch("/me/photo?name=" + encodeURIComponent(file.name), {method:
"POST", body: file, headers: {"content-type": file.type}})`, et reçoit l'image en retour :

```json
{"Id": 65547, "Width": 1600, "Height": 1200, "State": "ready", "Sizes": "96px", "BlurHash": "LLFF:5M{IAWW~WxZt8Rk$et8oMM{",
 "Src": "/_images/6c0e…/65547/640x0-inside.jpeg",
 "Srcset": "/_images/9a41…/65547/160x0-inside.jpeg 160w, /_images/…/320x0-inside.jpeg 320w, … 1280w",
 "Sources": [{"Type": "image/avif", "Srcset": "… 160w, … 1280w"}, {"Type": "image/webp", "Srcset": "…"}]}
```

## 2. L'envoi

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

`images.Store(Photos, file, r, ops, replaces)` vérifie, dans cet ordre, et garde :

1. Le corps entier, lu à mesure qu'il arrive (un corps plus grand que `most` est un `413` avant qu'un octet soit lu ; un
   envoi coupé reprend à partir des octets que l'app a déjà, [comme celui d'un
   scan](connection.md#6-des-envois-et-des-téléchargements-qui-reprennent)).
2. Son format, d'après ses octets par `image.Type`, jamais d'après son nom ni d'après le type que son client a annoncé :
   une page HTML ou un SVG envoyé comme PNG est un `415`, comme des octets qui ne sont pas une image. JPEG, PNG, WebP,
   AVIF, HEIC, JPEG XL, GIF et TIFF sont pris. Le SVG est refusé, sauf avec `APP_IMAGE_SVG=raster` : il est alors pris,
   et n'est jamais servi que dessiné en pixels, si bien que ses scripts n'atteignent jamais un navigateur.
3. Sa taille, d'après son en-tête, lue dans le worker emmuré de std/image avant qu'un pixel soit décodé : au-delà de
   `APP_IMAGE_PIXELS` (50 millions, frames comptées), c'est un `413`. Un PNG de 69 octets qui annonce 100 000 x 100 000
   pixels (30 GB une fois décodé, une *bombe de décompression*) s'arrête là ; une image qui prend plus de
   `APP_IMAGE_SECONDS` à lire est un `422`.
4. L'original, gardé tel qu'il est arrivé, comme fichier de `Photos` dans le vault de Cepheus, scellé avec la clé de son
   tenant, privé : il n'est jamais servi à personne, sauf par le `app.Download` de l'app elle-même (en pièce jointe, dans
   un sandbox, jamais mis en cache).
5. Dans le même groupe de faits : l'image, le job de ses variantes, les faits de l'app elle-même (`ops`, ici le profil
   qui la lie) et la suppression de l'image qu'elle remplace (`replaces`). Tout est écrit, ou rien.

La réponse arrive avant qu'aucune variante n'existe : `State` vaut `"waiting"`, et la page peut montrer le placeholder
de sa couleur ou un indicateur d'attente. Les variantes suivent en une seconde ou deux.

## 3. Les variantes

Le job `centauri.images` lit l'image une seule fois, redressée (l'orientation qu'un téléphone a écrite dans son Exif est
appliquée) et en sRGB (une photo d'un gamut large ou un scan CMYK est convertie), à la plus grande largeur dont il a
besoin, et fait de ces pixels chaque variante :

- chaque largeur de `APP_IMAGE_WIDTHS` (160, 320, 640, 1280) en dessous de celle de la photo, puis la sienne quand elle
  est plus étroite que la plus grande : jamais agrandie, si bien qu'une photo de 500 pixels a 160, 320 et 500 ;
- dans chaque format de `APP_IMAGE_FORMATS` (AVIF, WebP, JPEG ; le dernier est le repli de `<img>`) : le JPEG progressif,
  aux qualités de `APP_IMAGE_JPEG_QUALITY`, `APP_IMAGE_WEBP_QUALITY` et `APP_IMAGE_AVIF_QUALITY` (80, 80, 50), l'AVIF à
  l'effort 2 sur 10 (la section 11 dit pourquoi) ; du PNG au lieu du JPEG pour une image transparente ; une animation
  (avec `APP_IMAGE_ANIMATED=keep`) en WebP et en GIF, sa première frame sinon ;
- sans aucune métadonnée : ni Exif, ni XMP, ni IPTC, ni commentaire, si bien que ni la position du téléphone ni sa
  marque n'atteignent une variante (`isPhonePlaceLeftOut`) ; et rien après la fin de l'image, si bien qu'un JPEG suivi
  d'un script et d'un zip donne de simples JPEG (`isPolyglotDefused`).

![Les quatre largeurs d'une photo, telles que srcset les offre](images/photos-variants.png)

Chaque variante est un fichier du kind `centauri_image_variant`, sous une clé unique : l'image, la version de ses
octets, la variante. Un job lancé deux fois (un serveur arrêté au milieu, une nouvelle tentative) ne fait que ce qui
manque, et deux qui se croisent en écrivent une chacune (`isJobRunTwiceKeptOnce`). Une variante n'est écrite que tant
que la version de l'image est là : une image supprimée ou remplacée entre-temps n'en reçoit aucune. Puis le placeholder,
et l'état `"ready"`. Un job qui échoue est relancé, 8 fois ; ensuite l'image est `"failed"`, et l'admin la montre.

## 4. Ses adresses

Une variante est servie à une adresse que le serveur signe :

```text
/_images/SIG/ID/WIDTHxHEIGHT-FIT.FORMAT
/_images/2c86b3d1f0a4e7c95b1d3e8f6a2c4b07/65547/640x0-inside.webp
```

`SIG` est un HMAC-SHA-256, sous la clé de l'app (tirée de `APP_SECRET`), du tenant, de l'image, de la version de ses
octets et de la variante ; il est comparé en temps constant (un temps qui ne dépend pas de l'endroit où deux signatures
diffèrent). Une largeur changée, un id, un format, un fit, une signature portée sur une autre image ou un autre tenant,
une adresse coupée, absente ou écrite autrement (`0640x0`) : tous `404`, la même réponse que pour une image qui n'existe
pas (`isSignedAddressTamperProof`). Une variante est servie avec :

| en-tête | valeur | pourquoi |
|---|---|---|
| `Content-Type` | le type de ses octets, tel que gardé | jamais deviné |
| `Cache-Control` | `public, max-age=31536000, immutable` | un an, par le navigateur et chaque CDN, jamais redemandée : une nouvelle photo a de nouvelles adresses |
| `ETag` | la version du fichier | un `304` à un cache qui redemande quand même |
| `X-Content-Type-Options` | `nosniff` | jamais lue comme un autre type |
| `Content-Security-Policy` | `default-src 'none'; sandbox` | aucun script, si elle est ouverte comme une page |
| `Cross-Origin-Resource-Policy` | `cross-origin` | un mail ou un autre de vos sites peut la montrer |
| `Accept-Ranges` | `bytes` | des plages, comme tout fichier |

Avec `APP_IMAGE_ACCESS=tenant`, une variante n'est gardée en cache que par le navigateur (`private`) et n'est servie
qu'à une session de son tenant : pour les photos d'un dossier médical, pas pour des avatars.

## 5. Dans la page

`images.Picture(img, env, sizes)` donne l'image de la section 1 : `Srcset` dans le format de repli, une source pour
chaque autre format, `Src` (la plus grande largeur jusqu'à 640, pour les navigateurs sans srcset), la taille (la page
garde sa place avant que l'image charge), le placeholder. `sizes` dit à quelle largeur la page la montre, comme celui
d'HTML : `"96px"` pour un avatar, `"(max-width: 600px) 100vw, 50vw"` pour une photo dans une colonne. Pour une page faite
sur le serveur, `images.Html` écrit l'élément, chaque valeur échappée :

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

Le navigateur prend le premier format qu'il lit (AVIF dans Chrome, Firefox et Safari 16 et suivants, WebP dans les plus
anciens, JPEG dans tous), puis la largeur qui remplit 96 pixels CSS sur son écran : 160 sur un écran 1x, 320 en 2x et en
3x. Une page Ceres lit le même `Picture` depuis l'endpoint.

## 6. Le placeholder

Pendant que la photo charge, la page montre son *placeholder* (ce qui tient sa place). Deux sortes, selon
`APP_IMAGE_PLACEHOLDER` (`blurhash`, `lqip`, `both` ou `none`) : un [BlurHash](https://blurha.sh), 28 caractères qui
disent ses couleurs comme 4 x 3 vagues de cosinus, dessiné par la page ; ou un LQIP (*low-quality image placeholder*,
une image de basse qualité), la photo large de 16 pixels en WebP dans une adresse `data:`, que le navigateur dessine
lui-même.

![La photo, son BlurHash tel que la page le dessine, son LQIP](images/photos-placeholder.png)

Le défaut est BlurHash, d'après ces mesures (deux photos de 1500 x 1000 et 1780 x 2728, 11 essais chacune, la médiane et
les extrêmes, 2026-12-03, charge 2,8 à 3,7) :

| | BlurHash | LQIP |
|---|---|---|
| octets dans la page, pour chaque photo | 28 | 175 et 199 (le base64 ne se compresse pas) |
| temps pour le faire sur le serveur, depuis les pixels que le job a décodés | 9,1 ms [6,7, 12,3] et 12,8 ms [12,1, 15,4] | 10,5 ms [6,2, 30,3] et 13,8 ms [12,0, 15,7] |
| ce dont la page a besoin | le script `/_images/placeholder.js` : 3,3 KB (1,5 KB compressé), une fois, en cache un jour ; 0,2 ms pour dessiner 32 x 32 pixels | rien qu'une CSP qui permet `img-src data:`, ce que le défaut de Centauri (`default-src 'self'`) refuse |

Le temps sur le serveur est le même ; une page de 20 photos porte 560 octets de BlurHash contre 3,7 KB de LQIP ; et le
LQIP demande à l'app d'ouvrir sa CSP (la politique qui dit à la page ce qu'elle peut charger) aux adresses `data:`, ce
qu'une page qui montre ce que ses utilisateurs ont écrit ne devrait pas faire. Le script dessine chaque BlurHash sur un
canvas de 32 x 32 pixels posé sous le `<img>` et étiré à sa taille (sans adresse `data:` ni `blob:` non plus), et
l'enlève quand l'image arrive ; son décodage est celui de la référence de BlurHash, chaque cosinus calculé une seule
fois pour sa colonne ou sa ligne (0,2 ms contre 0,86 ms pour la référence, dans Node 26, les mêmes pixels à une unité
près). `centauriImages.all(element)` dessine ceux d'une partie de la page ajoutée plus tard. Une page sans script, ou un
mail, prend `lqip` ou `both`.

## 7. Des tailles que l'app n'a jamais listées

Une page qui a besoin d'un carré de 200 pixels pour une carte demande son adresse au serveur ; le navigateur la fait
faire à sa première requête, puis elle est gardée comme une variante parmi les autres :

```cesia norun
defn square(img, env)
  images.Url(img, env, width = 200, height = 200, fit = "attention", format = "avif")
end
```

`fit` est celui d'`image.Resize` (`"inside"`, `"cover"`, `"contain"`, `"fill"`) ou un cover qui garde ce qui compte :
`"attention"` (ce qu'une personne regarde d'abord : un visage, la peau, les couleurs saturées) ou `"entropy"` (le plus
de détail). `expires` (en secondes depuis 1970) donne une adresse qui répond `404` après cet instant, pour un lien dans
un mail. Seul le serveur signe, si bien qu'un client ne peut pas demander une taille que l'app ne lui a pas donnée ; et
ce que l'app donne est borné : `APP_IMAGE_MAX_SIDE` (4096 pixels de côté), `APP_IMAGE_SIZES` (quand il est donné,
`200x200,64x64`, les seules tailles faites à la demande), un format de `APP_IMAGE_FORMATS` ou celui de l'image, et
`APP_IMAGES_AT_ONCE` (4) faites en même temps dans un processus, un `503` au-delà (`isOnDemandBounded`).
`APP_IMAGE_RESIZE=off` ne sert que les variantes listées.

## 8. Remplacée, supprimée

Une photo envoyée de nouveau remplace l'ancienne dans le groupe qui la garde : le hash de l'ancienne est retiré tout de
suite, si bien que toutes ses adresses répondent `404` tout de suite, et le job `centauri.images.drop` enlève ses
variantes et ses octets, cent à la fois. `images.Delete(Photos, id, r, ops)` fait de même pour une photo supprimée :

```cesia norun
defn drop(r)
  p = profileOf(r.User.Id, r)?
  if value.IsMissing(p) or value.IsMissing(dict.Get("Photo", p))
    return app.Missing("You have no photo.")
  end
  images.Delete(Photos, p.Photo, r, ops = [cepheus.Expect(p.Id, Profile.Photo, p.Photo), cepheus.Retract(p.Id, Profile.Photo, p.Photo)])
end
```

Un CDN qui a gardé une variante en cache la garde jusqu'à ce qu'on lui demande de l'oublier ; son adresse, que personne
ne peut refaire, ne mène à rien d'autre.

## 9. Dans l'admin

La page Fichiers de l'admin montre, pour une app qui a le module, ses images, les plus récentes d'abord, d'un état ou
d'un kind : pour chacune son kind, son nom, ses pixels, son format, ses octets, son état et ses variantes. Celle qu'on
choisit s'ouvre dans un nouvel onglet, fait refaire ses variantes (après un changement de `APP_IMAGE_WIDTHS` ou de
`APP_IMAGE_FORMATS`, ou un job mort), ou est supprimée avec elles ; en dessous, les jobs qui font les variantes, relancés
de là quand ils sont morts. Les pages de l'admin dessinent sur un canvas, et Ceres n'a pas encore de widget d'image : une
image s'ouvre dans un onglet du navigateur, et le tableau ne montre pas de vignette.

## 10. Ce contre quoi il protège

| menace | défense | test |
|---|---|---|
| une page HTML, un SVG avec un script, ou des octets quelconques envoyés comme PNG, puis montrés dans l'origine de l'app (XSS stockée) | le format lu dans les octets ; le SVG refusé, ou servi seulement dessiné en pixels ; chaque variante réencodée, `nosniff`, dans un sandbox | `isTypeReadFromTheBytes`, `isCachedForAYear` |
| un polyglotte : un JPEG suivi d'un script et d'un zip, un GIF qui est aussi du JavaScript | l'original privé, en pièce jointe, dans un sandbox ; les variantes faites des seuls pixels : rien de ce qui suit l'image ne reste | `isPolyglotDefused` |
| une bombe de décompression : un PNG de 69 octets qui annonce 100 000 x 100 000 pixels | sa taille lue dans son en-tête dans le worker, refusée (`413`) avant qu'un pixel soit décodé ; ses octets pas gardés | `isBombRefusedBeforeDecoding` |
| un décodeur pris en main par un fichier forgé (comme CVE-2023-4863 de libwebp) | les décodeurs tournent dans le worker de std/image, derrière seccomp et Landlock, jamais dans le processus du serveur ; un crash ou un temps au-delà de `APP_IMAGE_SECONDS` est l'erreur de l'image, pas celle du serveur | les tests de std/image |
| l'endroit où une photo a été prise, son téléphone, un commentaire, qui fuient par ses variantes | aucune métadonnée gardée dans une variante ; l'original jamais public | `isPhonePlaceLeftOut` |
| un nom qui sort d'un dossier, ou qui ajoute un en-tête | un fichier ne nomme aucun chemin ; son nom gardé comme sa dernière partie, sans caractères de contrôle ni guillemets | `isNameKeptHarmless` |
| des tailles demandées par milliers pour remplir le disque et le CPU | des adresses signées seulement ; des tailles bornées et listées ; quelques-unes faites à la fois | `isOnDemandBounded`, `isSignedAddressTamperProof` |
| une adresse changée (largeur, id, format, fit), signée pour une autre image ou un autre tenant, expirée, coupée, absente | un HMAC-SHA-256 de tout cela sous la clé de l'app, comparé en temps constant ; `404` pareil | `isSignedAddressTamperProof` |
| la photo d'un autre cabinet, par son id | `images.Own` (le tenant vérifié, `404`) ; avec `APP_IMAGE_ACCESS=tenant`, ses variantes aussi | `isOtherTenantsPhotoHidden`, `apptest.Isolated` |
| un job lancé deux fois, ou deux en même temps | une clé unique pour chaque variante ; écrite seulement tant que la version de l'image est là | `isJobRunTwiceKeptOnce`, `isReplacedThenDeleted` |
| du balisage dans un nom ou un texte alt écrit dans la page | chaque valeur d'`images.Html` échappée | `isHtmlEscaped` |

## 11. Ce que ça coûte

Mesuré par `bench/images.ce`, en mémoire (apptest, une copie de la base, sans réseau), sur une voie de 4 cœurs, 11
essais chacun, la médiane et les extrêmes (2026-12-03, charge 2,4 à 3,8), pour deux photos d'appareil : l'une de 1500 x
1000 pixels et 330 KB, l'autre de 1780 x 2728 et 599 KB.

| | 1500 x 1000 | 1780 x 2728 |
|---|---|---|
| l'envoi, dans la requête (`images.Store` : format, en-tête, original, job) | 2,6 ms [1,9, 11,4] | 4,2 ms [2,6, 16,4] |
| le job : 12 variantes et le BlurHash, la photo décodée une fois | 670 ms [601, 1076] | 1154 ms [1008, 1550] |
| une variante servie (son WebP de 640 pixels, 65 et 84 KB) | 0,31 ms [0,18, 0,45] | 0,28 ms [0,19, 0,58] |
| un `304` à un cache qui redemande | 0,24 ms [0,14, 0,31] | 0,17 ms [0,14, 0,60] |
| un carré de 200 pixels en AVIF, à la première requête de son adresse | 69 ms [58, 106] | 62 ms [58, 109] |

La requête est courte parce qu'elle ne décode rien : l'en-tête de la photo est tout ce qu'elle lit. Avec un vrai
Cepheus, les parties de l'original sont écrites sur le disque du vault avant la réponse, comme [celles d'un
scan](scans.md#6-ce-que-ça-coûte). Le temps du job est surtout celui de l'AVIF. À l'effort par défaut de son encodeur,
les quatre AVIF de la première photo prenaient 4,2 s et ceux de la seconde 12,3 s ; à l'effort 2 sur les 10 de
std/image, que Centauri prend quand `APP_IMAGE_EFFORT` vaut 0, ils prennent 324 et 610 ms, pour 1,7 et 3,3 % d'octets
en plus (l'effort 1 est encore plus rapide, mais 13 % plus gros sur la seconde photo : des octets que chaque visiteur
porte). Une variante servie est la lecture d'un fichier que le job a gardé ; un CDN devant la sert sans redemander à
l'app pendant un an.

## 12. Les réglages

| Réglage | Défaut | Quoi |
|---|---|---|
| `APP_IMAGE_WIDTHS`, `APP_IMAGE_FORMATS` | `160,320,640,1280`, `avif,webp,jpeg` | les largeurs des variantes, jamais plus grandes que l'image ; leurs formats, le dernier étant le repli de `<img>` (`avif`, `webp`, `jpeg`, `png`, `jxl`, `gif`) |
| `APP_IMAGE_JPEG_QUALITY`, `APP_IMAGE_WEBP_QUALITY`, `APP_IMAGE_AVIF_QUALITY`, `APP_IMAGE_EFFORT` | 80, 80, 50, 0 | la qualité de chaque format, de 1 à 100 ; l'effort des encodeurs, de 1 (le plus rapide) à 10 (le plus petit) ; 0 : l'AVIF à 2, les autres à celui de leur encodeur ([section 11](#11-ce-que-ça-coûte)) |
| `APP_IMAGE_PIXELS`, `APP_IMAGE_SECONDS`, `APP_IMAGE_MAX_SIDE` | 50 000 000, 30 s, 4096 | le plus de pixels d'une image, frames comptées ; le plus de temps pour en lire ou en faire une ; le plus grand côté fait à la demande |
| `APP_IMAGE_SVG`, `APP_IMAGE_ANIMATED`, `APP_IMAGE_PLACEHOLDER` | `refuse`, `first`, `blurhash` | le SVG refusé ou `raster` ; la première frame d'une animation (`first`) ou toutes (`keep`) ; `blurhash`, `lqip`, `both` ou `none` |
| `APP_IMAGE_ACCESS`, `APP_IMAGE_RESIZE`, `APP_IMAGE_SIZES`, `APP_IMAGES_AT_ONCE` | `public`, `signed`, aucun, 4 | les variantes en cache chez tous, ou chez le navigateur et pour le tenant seulement (`tenant`) ; des tailles faites à la demande (`signed`) ou non (`off`) ; les seules tailles faites à la demande (`200x200,64x64`) ; combien sont faites en même temps dans un processus |

Un mauvais réglage arrête le démarrage avec sa raison (`APP_IMAGE_WIDTHS=160,abc`, un format qu'aucun encodeur n'écrit).

## À côté des autres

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

Les deux décodent dans le processus qui sert l'app, où une faille d'un décodeur est une faille du serveur ; Centauri
décode dans un worker emmuré. Active Storage fait les tailles que l'app déclare, Next.js n'importe laquelle de ses
largeurs pour n'importe quel client, Centauri celles qui sont listées par un job et les autres seulement à une adresse
qu'il a signée. imgproxy, un serveur à part à côté de l'app, signe ses adresses comme Centauri, et n'a les mêmes murs
que si vous les construisez autour de lui. Leur vitesse n'est pas mesurée ici.

Ensuite : retour à [l'index](index.md).
