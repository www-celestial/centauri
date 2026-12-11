# Writes docs/book/images/tenants-databases.svg and its French docs/fr/book/images/tenants-databases.svg, the figure of
# the chapter A database for each tenant: the app and its pool, the platform's database and the tenants' on a server of
# Cepheus, one of them closed; boxes, texts, and arrows drawn as lines and triangles (the site shows no <marker>). Run
# from the root:
#   python3 -I tools/tenants-svg.py docs/book/images/tenants-databases.svg docs/fr/book/images/tenants-databases.svg
import sys
L = {
 'en': dict(title="The app reads the platform's database (r.Platform) and the database of the caller's tenant (r.Db), each tenant's on the same server of Cepheus, closed when unused and opened again at its next request",
  head="A database for each tenant", app="the app, each process", a1="a request of a member:", a2="r.User, then the pool", a3="opens its tenant's database", a4="once, whatever the requests", a4b="that ask at the same moment",
  a5="a connection a tenant open,", a6="closed when unused for", a6b="APP_TENANT_IDLE seconds", server="a server of Cepheus", platform="platform",
  p1="the accounts, the tenants (each one's Database, State, Schema, WakeAt),", p2="the members, sessions, keys, events, issues: the kinds of home platform",
  t1="its clients, its invoices,", t2="its jobs, its files,", t3="their history", closed="t-65549, closed", c1="unused for idle_close s:", c2="opened again at its", c3="next request or job",
  note="cepheus backup copies every database, closed ones too;", note2="cepheus db list --details: each one's state, last use, size, last backup", rp="r.Platform", rd="r.Db"),
 'fr': dict(title="L'app lit la base de la plateforme (r.Platform) et celle du tenant de l'appelant (r.Db), celle de chaque tenant sur le même serveur de Cepheus, fermée quand personne ne s'en sert et rouverte à sa requête suivante",
  head="Une base par tenant", app="l'app, chaque processus", a1="une requête d'un membre :", a2="r.User, puis le pool", a3="ouvre la base de son tenant", a4="une fois, quelles que soient", a4b="les requêtes du même moment",
  a5="une connexion par tenant ouvert,", a6="fermée quand inutilisée", a6b="APP_TENANT_IDLE secondes", server="un serveur de Cepheus", platform="platform",
  p1="les comptes, les tenants (de chacun Database, State, Schema, WakeAt),", p2="membres, sessions, clés, événements, issues : les kinds de home platform",
  t1="ses clients, factures,", t2="ses jobs, ses fichiers,", t3="leur historique", closed="t-65549, fermée", c1="inutilisée idle_close s :", c2="rouverte à sa requête", c3="ou à son job suivant",
  note="cepheus backup copie toutes les bases, fermées comprises ;", note2="cepheus db list --details : état, dernier usage, taille, sauvegarde", rp="r.Platform", rd="r.Db"),
}
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace("'", '&#39;')
def arrow(x1, y1, x2, y2):
    d = 1 if x2 > x1 else -1
    return f'<line class="a" x1="{x1}" y1="{y1}" x2="{x2 - 7*d}" y2="{y2}"/><polygon class="h2" points="{x2},{y2} {x2-8*d},{y2-4} {x2-8*d},{y2+4}"/>'
def tenant(x, name, t):
    return f'''<rect class="b" x="{x}" y="190" width="148" height="100" rx="8"/>
<text class="h" x="{x + 12}" y="212">{name}</text>
<text x="{x + 12}" y="234">{t["t1"]}</text>
<text x="{x + 12}" y="252">{t["t2"]}</text>
<text class="s" x="{x + 12}" y="272">{t["t3"]}</text>'''
for lang, out in (('en', sys.argv[1]), ('fr', sys.argv[2])):
    t = {k: esc(v) for k, v in L[lang].items()}
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="760" height="362" viewBox="0 0 760 362">
<title>{t["title"]}</title>
<style>text{{font-family:system-ui, sans-serif;font-size:12px;fill:#1f2328}}.h{{font-weight:600;font-size:13px}}.s{{fill:#57606a}}.l{{font-family:ui-monospace, monospace;font-size:9px;fill:#3366cc}}.a{{stroke:#57606a;stroke-width:1.4}}.h2{{fill:#57606a}}.p{{fill:#eef3fb;stroke:#3366cc}}.d{{fill:#f3f0ff;stroke:#7048e8}}.j{{fill:#fff4e6;stroke:#e8590c}}.b{{fill:#ebfbee;stroke:#2f9e44}}.f{{fill:none;stroke:#57606a;stroke-dasharray:5 4}}</style>
<rect width="760" height="362" fill="#fff"/>
<text class="h" x="16" y="24">{t["head"]}</text>
<rect class="p" x="16" y="60" width="196" height="230" rx="8"/>
<text class="h" x="28" y="82">{t["app"]}</text>
<text x="28" y="106">{t["a1"]}</text>
<text x="28" y="124">{t["a2"]}</text>
<text x="28" y="142">{t["a3"]}</text>
<text class="s" x="28" y="160">{t["a4"]}</text>
<text class="s" x="28" y="176">{t["a4b"]}</text>
<text x="28" y="214">{t["a5"]}</text>
<text class="s" x="28" y="232">{t["a6"]}</text>
<text class="s" x="28" y="248">{t["a6b"]}</text>
<rect class="f" x="272" y="44" width="484" height="306" rx="10"/>
<text class="s" x="284" y="62">{t["server"]}</text>
<rect class="d" x="284" y="76" width="460" height="76" rx="8"/>
<text class="h" x="296" y="98">{t["platform"]}</text>
<text x="296" y="118">{t["p1"]}</text>
<text x="296" y="136">{t["p2"]}</text>
{tenant(284, "t-65537", t)}
{tenant(440, "t-65543", t)}
<rect class="j" x="596" y="190" width="148" height="100" rx="8"/>
<text class="h" x="608" y="212">{t["closed"]}</text>
<text x="608" y="234">{t["c1"]}</text>
<text x="608" y="252">{t["c2"]}</text>
<text x="608" y="270">{t["c3"]}</text>
<text class="s" x="284" y="318">{t["note"]}</text>
<text class="s" x="284" y="336">{t["note2"]}</text>
<text class="l" x="215" y="106">{t["rp"]}</text>
{arrow(212, 114, 280, 114)}
<text class="l" x="215" y="234">{t["rd"]}</text>
{arrow(212, 242, 280, 242)}
</svg>
'''
    with open(out, 'w') as f:
        f.write(svg)
