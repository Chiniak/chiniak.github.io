"""Prawdziwe numery domow (panstwowy rejestr adresow przez Overture Maps) przypisane do dzialek w OLSZTYN.
Uruchamiac na koncu, po generuj.py, starowka.py, osiedla.py i kamienice.py: adresy.py katalog_z_parquet -> podmienia 'const ADRESY=...'.
Kolejnosc jak w OLSZTYN.dzialki: [nr ulicy, numer], 0 gdy budynek nie ma adresu."""
import sys, os
D = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(D, "generuj.py"), encoding="utf8").read().split("# --- czego")[0])
src = open(os.path.join(D, "generuj.py"), encoding="utf8").read(); exec(src[src.index("SKROT = "):src.index('    return "ul. " + n') + len('    return "ul. " + n')])
from shapely.strtree import STRtree
from shapely import affinity
p = os.path.join(D, "../../index.html"); s = open(p, encoding="utf8").read()
dz = json.loads(re.search(r"const OLSZTYN=(\{.*?\});?\n", s)[1])["dzialki"]; wym = ((7, 3), (3, 7), (4, 3), (3, 4)); N0 = len(dz) // 3
OS = json.loads(re.search(r"const OSIEDLA=(\{.*?\});\n", s)[1]); KA = json.loads(re.search(r"const KAMIENICE=(\{.*?\});\n", s)[1]); ZA = set(KA["zast"]); NB = len(OS["bloki"]); BL = [[*q[:2], OS["katy"][q[2]], q[3]] for q in OS["bloki"]] + [[*q[:2], KA["katy"][q[2]], q[3] + 5] for q in KA["domy"]]; N = N0 + len(BL); ROZ = ((7, 2.8), (5.1, 2.8), (7, 2.8), (4, 2.8), (5.1, 5.2), (3, 3.5), (4, 3.5), (5, 3.5), (3, 3.5))      # bloki z OSIEDLA stoja pod katem, za dzialkami
ADR = []; byl = set()
for r in pq.read_table(f"{P}/address.parquet").to_pylist():
    g = geo(r["geometry"]); k = (r["street"], (r["number"] or "").upper())
    if r["street"] and r["number"] and RAMA2.contains(g) and k not in byl: byl.add(k); ADR.append((g, *k))
bud = [g if g.is_valid else g.buffer(0) for g, _ in R("building")]; bt = STRtree(bud); at = STRtree([a[0] for a in ADR])
C = []; W_ = collections.defaultdict(list)
for i in range(N0):
    w, h = wym[dz[3 * i + 2] % 4]; b = shapely.box(dz[3 * i], dz[3 * i + 1], dz[3 * i] + w, dz[3 * i + 1] + h); C.append(b)
    if dz[3 * i + 2] >= 4 or i in ZA: continue      # osiedla maja wlasna liste
    q = max(bt.query(b), key=lambda j: bud[j].intersection(b).area, default=None)
    if q is not None and bud[q].intersection(b).area > 1.5: W_[int(q)].append(i)
for i, (x, y, an, ty) in enumerate(BL):
    m, g = ROZ[ty]; b = affinity.rotate(shapely.box(x / 10 - m / 2, y / 10 - g / 2, x / 10 + m / 2, y / 10 + g / 2), an, origin=(x / 10, y / 10)); C.append(b)
    q = max(bt.query(b), key=lambda j: bud[j].intersection(b).area, default=None)
    if q is not None and bud[q].intersection(b).area > 1.5: W_[int(q)].append(N0 + i)
wyn = [None] * N; uzyte = set()
def rozdaj(dzialki, adr, lim):
    par = sorted((C[i].centroid.distance(ADR[a][0]), i, a) for i in dzialki for a in adr)
    for nowe in (1, 0):      # najpierw kazdemu inny numer, potem reszta dlugiego budynku bierze najblizszy
        for d, i, a in par:
            if wyn[i] is None and d < lim and not (nowe and a in uzyte): wyn[i] = a; uzyte.add(a)
for q, L in W_.items():
    adr = [int(a) for a in at.query(bud[q].buffer(.7)) if bud[q].distance(ADR[a][0]) < .7]
    if adr: rozdaj(L, adr, 99)
wew = sum(v is not None for v in wyn)
for d, i, a in sorted((C[i].distance(ADR[a][0]), i, int(a)) for i in range(N) if wyn[i] is None and (i >= N0 or dz[3 * i + 2] < 4 and i not in ZA) for a in at.query(C[i].buffer(4))):      # adres obok budynku
    if wyn[i] is None and a not in uzyte and d < 4: wyn[i] = a; uzyte.add(a)
ul = sorted({ADR[a][1] for a in wyn if a is not None}); t = dict(u=[nazwa(u) for u in ul], a=[[ul.index(ADR[a][1]), ADR[a][2]] if a is not None else 0 for a in wyn]); t['b'] = t['a'][N0:]; t['a'] = t['a'][:N0]; t['k'] = t['b'][NB:]; t['b'] = t['b'][:NB]
j = "const ADRESY=" + json.dumps(t, ensure_ascii=False, separators=(",", ":")) + ";"
s = re.sub(r"const ADRESY=.*", lambda _: j, s, count=1) if "const ADRESY=" in s else s.replace("const MIASTA={", j + "\nconst MIASTA={", 1)
open(p, "w", encoding="utf8").write(s)
print("kamienic", len(t["k"]), "bez numeru", t["k"].count(0), "blokow", NB, "bez numeru", t["b"].count(0), "dzialek", N, "w budynku", wew, "obok", sum(v is not None for v in wyn) - wew, "bez", sum(v is None for v in wyn), "ulic", len(ul), "KB", len(j) // 1024, "najdluzsze", sorted({v[1] for v in t["a"] + t["b"] if v}, key=len)[-6:])
