# Writes docs/book/images/photos-flow.svg and its French docs/fr/book/images/photos-flow.svg, the figure of the chapter
# A profile photo: boxes, texts, and arrows drawn as lines and triangles (the site shows no <marker>). Run from the root:
#   python3 -I tools/photos-flow-svg.py docs/book/images/photos-flow.svg docs/fr/book/images/photos-flow.svg
import sys
L = {
 'en': dict(title="A photo from its upload to the page: images.Store keeps it with the job of its variants in one group; the job makes 12 variants; the page gets a picture whose signed addresses are served and cached for a year",
  head="A profile photo, from its upload to the page", page="the page", body1="the file as the body,", body2="4 MB from a phone", gets="gets a picture: waiting",
  store="images.Store, in the request", s1="1. the format, from its bytes", s2="2. its size, from its header, in the", s2b="walled worker: no pixel decoded",
  s3="3. the original, sealed, private", s4="4. one group: the image, the job,", s4b="the profile, the old one deleted",
  ceph1="the image and its job,", ceph2="written together or not at all", ceph3="the vault: bytes sealed", ceph4="with the tenant's key",
  j1="decoded once, upright, sRGB", j2="160, 320, 640, 1280 px", j3="x AVIF, WebP, JPEG = 12 files", j4="no metadata, never enlarged", j5="then BlurHash, state ready",
  a1="SIG: HMAC of tenant, image,", a2="version, size, fit, format", br="the browser, a CDN", b1="picks AVIF, then the", b2="width of its screen", b3="the BlurHash meanwhile,", b4="cached for a year after",
  srcset="Srcset of signed addresses"),
 'fr': dict(title="Une photo, de son envoi à la page : images.Store la garde avec le job de ses variantes dans un même groupe ; le job fait 12 variantes ; la page reçoit une image dont les adresses signées sont servies et gardées en cache un an",
  head="Une photo de profil, de son envoi à la page", page="la page", body1="le fichier comme corps,", body2="4 MB depuis un téléphone", gets="reçoit une image : waiting",
  store="images.Store, dans la requête", s1="1. le format, d'après ses octets", s2="2. sa taille, d'après son en-tête, dans le", s2b="worker emmuré : aucun pixel décodé",
  s3="3. l'original, scellé, privé", s4="4. un groupe : l'image, le job,", s4b="le profil, l'ancienne supprimée",
  ceph1="l'image et son job,", ceph2="écrits ensemble ou pas du tout", ceph3="le vault : octets scellés", ceph4="avec la clé du tenant",
  j1="décodée une fois, droite, sRGB", j2="160, 320, 640, 1280 px", j3="x AVIF, WebP, JPEG = 12 fichiers", j4="sans métadonnées, jamais agrandie", j5="puis BlurHash, état ready",
  a1="SIG : HMAC du tenant, de l'image,", a2="version, taille, fit, format", br="le navigateur, un CDN", b1="prend AVIF, puis la", b2="largeur de son écran", b3="le BlurHash en attendant,", b4="en cache un an ensuite",
  srcset="Srcset d'adresses signées"),
}
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace("'", '&#39;')
def arrow(x1, y1, x2, y2):
    if y1 == y2:
        d = 1 if x2 > x1 else -1
        return f'<line class="a" x1="{x1}" y1="{y1}" x2="{x2 - 7*d}" y2="{y2}"/><polygon class="h2" points="{x2},{y2} {x2-8*d},{y2-4} {x2-8*d},{y2+4}"/>'
    return f'<line class="a" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2 - 7}"/><polygon class="h2" points="{x2},{y2} {x2-4},{y2-8} {x2+4},{y2-8}"/>'
for lang, out in (('en', sys.argv[1]), ('fr', sys.argv[2])):
    t = {k: esc(v) for k, v in L[lang].items()}
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="760" height="372" viewBox="0 0 760 372">
<title>{t["title"]}</title>
<style>text{{font-family:system-ui, sans-serif;font-size:12px;fill:#1f2328}}.h{{font-weight:600;font-size:13px}}.s{{fill:#57606a}}.m{{font-family:ui-monospace, monospace;font-size:11px}}.a{{stroke:#57606a;stroke-width:1.4}}.h2{{fill:#57606a}}.p{{fill:#eef3fb;stroke:#3366cc}}.d{{fill:#f3f0ff;stroke:#7048e8}}.j{{fill:#fff4e6;stroke:#e8590c}}.b{{fill:#ebfbee;stroke:#2f9e44}}</style>
<rect width="760" height="372" fill="#fff"/>
<text class="h" x="16" y="24">{t["head"]}</text>
<rect class="p" x="16" y="44" width="170" height="112" rx="8"/>
<text class="h" x="28" y="66">{t["page"]}</text>
<text class="m" x="28" y="88">POST /me/photo</text>
<text class="s" x="28" y="106">{t["body1"]}</text>
<text class="s" x="28" y="122">{t["body2"]}</text>
<text class="s" x="28" y="142">{t["gets"]}</text>
<rect class="d" x="236" y="44" width="250" height="150" rx="8"/>
<text class="h" x="248" y="66">{t["store"]}</text>
<text x="248" y="88">{t["s1"]}</text>
<text x="248" y="106">{t["s2"]}</text>
<text x="262" y="122">{t["s2b"]}</text>
<text x="248" y="140">{t["s3"]}</text>
<text x="248" y="158">{t["s4"]}</text>
<text x="262" y="174">{t["s4b"]}</text>
<rect class="d" x="536" y="44" width="208" height="112" rx="8"/>
<text class="h" x="548" y="66">Cepheus</text>
<text x="548" y="88">{t["ceph1"]}</text>
<text x="548" y="106">{t["ceph2"]}</text>
<text class="s" x="548" y="130">{t["ceph3"]}</text>
<text class="s" x="548" y="146">{t["ceph4"]}</text>
<rect class="j" x="536" y="214" width="208" height="134" rx="8"/>
<text class="h" x="548" y="236">job centauri.images</text>
<text x="548" y="258">{t["j1"]}</text>
<text x="548" y="276">{t["j2"]}</text>
<text x="548" y="294">{t["j3"]}</text>
<text x="548" y="312">{t["j4"]}</text>
<text x="548" y="330">{t["j5"]}</text>
<rect class="b" x="236" y="236" width="250" height="112" rx="8"/>
<text class="h" x="248" y="258">/_images/SIG/ID/640x0-inside.webp</text>
<text x="248" y="280">{t["a1"]}</text>
<text x="248" y="296">{t["a2"]}</text>
<text class="s" x="248" y="318">public, max-age=31536000, immutable</text>
<text class="s" x="248" y="334">ETag, nosniff, sandbox</text>
<rect class="p" x="16" y="236" width="170" height="112" rx="8"/>
<text class="h" x="28" y="258">{t["br"]}</text>
<text x="28" y="280">{t["b1"]}</text>
<text x="28" y="296">{t["b2"]}</text>
<text class="s" x="28" y="318">{t["b3"]}</text>
<text class="s" x="28" y="334">{t["b4"]}</text>
{arrow(186, 100, 232, 100)}
{arrow(486, 100, 532, 100)}
{arrow(640, 156, 640, 210)}
{arrow(536, 292, 490, 292)}
{arrow(236, 292, 190, 292)}
{arrow(100, 156, 100, 232)}
<text class="s" x="106" y="200">{t["srcset"]}</text>
</svg>
'''
    open(out, 'w').write(svg)
