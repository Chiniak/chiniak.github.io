"""Wnetrza osiedli blokow: podjazdy, chodniki, parkingi i place zabaw z mapy, wiezowce z prawdziwej liczby pieter, pawilony.
Uruchamiac po generuj.py: osiedla.py katalog_z_parquet -> podmienia 'const OSIEDLA=...' i kody dzialek w OLSZTYN (8-11 wiezowiec, 12-15 pawilon)."""
import sys, os
D = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(D, "generuj.py"), encoding="utf8").read().split("# --- czego")[0])
CENTRUM = eval(re.search(r"^CENTRUM = (.*)$", open(os.path.join(D, "generuj.py"), encoding="utf8").read(), re.M)[1])
from shapely.strtree import STRtree
p = os.path.join(D, "../../index.html"); s = open(p, encoding="utf8").read()
O = json.loads(re.search(r"const OLSZTYN=(\{.*?\});?\n", s)[1]); dz = O["dzialki"]; wym = ((7, 3), (3, 7), (4, 3), (3, 4))
bud = [(g if g.is_valid else g.buffer(0), r) for g, r in R("building")]; bt = STRtree([g for g, _ in bud])
L = []
for i in range(0, len(dz), 3):
    w, h = wym[dz[i + 2] % 4]; c = shapely.Point(dz[i] + w / 2, dz[i + 1] + h / 2); j = [q for q in bt.query(c) if bud[q][0].contains(c)]
    L.append([c, 4 <= dz[i + 2] < 12, bud[j[0]][1] if j else None])
bl = np.array([[c.x, c.y] for c, b, _ in L if b]); ka = np.array([[c.x, c.y] for c, b, _ in L if not b]); wie = paw = 0
for i, (c, b, r) in enumerate(L):
    k = dz[3 * i + 2] % 4; f = (r and r["num_floors"]) or 0; ile = lambda A, d: int((np.hypot(A[:, 0] - c.x, A[:, 1] - c.y) < d).sum())
    if b:
        if f >= 8: dz[3 * i + 2] = 8 + k; wie += 1
    elif not CENTRUM.contains(c) and f <= 2 and ile(bl, 15) >= 3 and ile(ka, 10) <= 3 and (not r or r["class"] not in ("church", "school", "chapel", "hospital", "industrial", "monastery")): dz[3 * i + 2] = 12 + k; paw += 1
pole = unary_union([shapely.Point(q).buffer(13) for q in bl]).difference(CENTRUM).intersection(RAMA)
U = [(k, shapely.LineString(np.array(q).reshape(-1, 2) / 10)) for k, _, q in O["ulice"] if len(q) >= 4]
sz = dict(glowna=5.5, aleja=6.5, jezdnia=4, alejka=1.6, kolej=2)
ul = unary_union([g.buffer(sz.get(k, 3.6)) for k, g in U]); alej = unary_union([g.buffer(1.5) for k, g in U if k == "alejka"]); osie = unary_union([g for k, g in U if k not in ("alejka", "kolej")])
SEG = [(g, r["class"]) for g, r in R("segment") if r["subtype"] == "road" and g.intersects(pole)]
def linie(g, minl, tol=.35): return [pkt(q.simplify(tol).coords) for q in czesci(linemerge(g) if g.geom_type == "MultiLineString" else g, "LineString") if q.length > minl]
dr = unary_union([g for g, c in SEG if c in ("service", "living_street")]).intersection(pole).difference(unary_union([osie.buffer(1.2), alej]))
ch0 = unary_union([g for g, c in SEG if c in ("footway", "path", "steps", "pedestrian", "cycleway")]).intersection(pole).difference(unary_union([alej, dr.buffer(.6)]))
def odc(g): return [q for q in czesci(linemerge(g) if g.geom_type == "MultiLineString" else g, "LineString")]
# chodniki wzdluz ulic gra rysuje sama; z map zostaja podworka i krotkie dojscia do ulicy
ch = unary_union([q for q in odc(ch0.difference(ul)) if q.length > 1.5] + [q for q in odc(ch0.intersection(ul)) if q.length < 7 and q.distance(osie) < 2.5])
cele = unary_union([osie.buffer(3.4), alej.buffer(1), dr.buffer(1.5)]); dom = unary_union([shapely.box(dz[i] - .8, dz[i + 1] - .8, dz[i] + wym[dz[i + 2] % 4][0] + 1.4, dz[i + 1] + wym[dz[i + 2] % 4][1] + 1.4) for i in range(0, len(dz), 3)])
for _ in range(8):      # bez sciezek urwanych w trawie: koniec musi dochodzic do czegos
    Q = odc(unary_union(ch) if isinstance(ch, list) else ch); n = collections.Counter((round(e[0], 1), round(e[1], 1)) for q in Q for e in (q.coords[0], q.coords[-1]))
    def dobry(e): return n[(round(e[0], 1), round(e[1], 1))] > 1 or cele.contains(shapely.Point(e)) or dom.contains(shapely.Point(e))
    Z = [q for q in Q if dobry(q.coords[0]) and dobry(q.coords[-1])]; ch = unary_union(Z)
    if len(Z) == len(Q): break
Q = odc(dr); drz_ = STRtree(Q); dos = {i for i, q in enumerate(Q) if q.distance(osie) < 2.5}      # podjazd musi sie laczyc z ulica
while True:
    nowe = {j for i in dos for j in drz_.query(Q[i].buffer(.6)) if Q[j].distance(Q[i]) < .5} - dos
    if not nowe: break
    dos |= nowe
dr = unary_union([Q[i] for i in dos])
pk = []
for g, r in R("infrastructure"):
    if r["class"] == "parking" and "Polygon" in g.geom_type and g.centroid.within(pole) and 8 < g.area < 260 and g.intersection(ul).area < .3 * g.area:
        q = list(shapely.minimum_rotated_rectangle(g).exterior.coords)[:4]
        if g.area / shapely.Polygon(q).area > .6: pk.append(pkt(q))
pz = [[int(g.centroid.x), int(g.centroid.y)] for g, r in R("land_use") if r["class"] == "playground" and g.centroid.within(pole)]
bo = []
for g, r in R("land_use"):
    if r["class"] == "pitch" and g.centroid.within(pole) and 12 < g.area < 400:
        q = list(shapely.minimum_rotated_rectangle(g).exterior.coords)[:4]; a, b = math.dist(q[0], q[1]), math.dist(q[1], q[2]); q = q if a > b else q[1:] + q[:1]
        if g.intersection(ul).area < 1: bo.append(pkt(q))
t = dict(drogi=linie(dr, 4), chodniki=linie(ch, 3), parkingi=pk, zabawy=pz, boiska=bo)
j = "const OSIEDLA=" + json.dumps(t, separators=(",", ":")) + ";"; o = "const OLSZTYN=" + json.dumps(O, ensure_ascii=False, separators=(",", ":")) + ";"
s = re.sub(r"const OLSZTYN=.*", lambda _: o, s, count=1)
s = re.sub(r"const OSIEDLA=.*", lambda _: j, s, count=1) if "const OSIEDLA=" in s else s.replace("const MIASTA={", j + "\nconst MIASTA={", 1)
open(p, "w", encoding="utf8").write(s)
print({k: len(v) for k, v in t.items()}, "wiezowce", wie, "pawilony", paw, "KB", len(j) // 1024)
