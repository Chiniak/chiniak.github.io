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
L = []; BU = []
for i in range(0, len(dz), 3):
    w, h = wym[dz[i + 2] % 4]; c = shapely.Point(dz[i] + w / 2, dz[i + 1] + h / 2); bo_ = shapely.box(dz[i], dz[i + 1], dz[i] + w, dz[i + 1] + h); jb = max(bt.query(bo_), key=lambda q: bud[q][0].intersection(bo_).area, default=None); BU.append(None if jb is None or bud[jb][0].intersection(bo_).area < 1.5 else int(jb)); j = [q for q in bt.query(c) if bud[q][0].contains(c)]
    L.append([c, 4 <= dz[i + 2] < 12, bud[j[0]][1] if j else None])
bl = np.array([[c.x, c.y] for c, b, _ in L if b]); ka = np.array([[c.x, c.y] for c, b, _ in L if not b]); wie = paw = 0
for i, (c, b, r) in enumerate(L):
    k = dz[3 * i + 2] % 4; f = (r and r["num_floors"]) or 0; ile = lambda A, d: int((np.hypot(A[:, 0] - c.x, A[:, 1] - c.y) < d).sum())
    if b:
        if f >= 8: dz[3 * i + 2] = 8 + k; wie += 1
    elif not CENTRUM.contains(c) and f <= 2 and ile(bl, 15) >= 3 and ile(ka, 10) <= 3 and (not r or r["class"] not in ("church", "school", "chapel", "hospital", "industrial", "monastery")): dz[3 * i + 2] = 12 + k; paw += 1
# --- bloki i pawilony pod prawdziwym katem: jeden budynek to jedna prosta linia segmentow 22,4 m, osobne budynki sie nie stykaja
prost = lambda g: max([(math.dist(c[j], c[j + 1]), math.degrees(math.atan2(c[j + 1][1] - c[j][1], c[j + 1][0] - c[j][0]))) for c in [list(shapely.minimum_rotated_rectangle(g).exterior.coords)] for j in (0, 1)])
rodz = {}
for i, q in enumerate(BU):
    if q is not None and dz[3 * i + 2] >= 4: rodz.setdefault(q, []).append(dz[3 * i + 2] // 4)
rodz = {q: 2 if v.count(3) * 2 > len(v) else 1 if v.count(2) * 2 >= len(v) else 0 for q, v in rodz.items()}
# budynki zapisane na mapie w kawalkach (stykaja sie sciana) ida razem
wsp = [g for k in (0, 1, 2) for g in czesci(unary_union([bud[q][0].buffer(.08, join_style=2) for q, v in rodz.items() if v == k]), "Polygon")]; typ = [k for k in (0, 1, 2) for g in czesci(unary_union([bud[q][0].buffer(.08, join_style=2) for q, v in rodz.items() if v == k]), "Polygon")]
czesc = []      # (wielokat, typ): zwarte albo naprawde lamane w schodki
for g, k in zip(wsp, typ):
    a, an = prost(g); wyp = g.area / max(shapely.minimum_rotated_rectangle(g).area, .1)
    if wyp >= .72: czesc.append((g, k, 0)); continue
    skl = [bud[q][0] for q, v in rodz.items() if v == k and bud[q][0].intersection(g).area > .5 * bud[q][0].area]
    if len(skl) > 1: czesc += [(s_, k, 0) for s_ in skl if s_.area > 9]
    else: czesc.append((g, k, 1))
lam = 0
def linia(g, k, schodki):      # srodki segmentow w ukladzie budynku
    a, an = prost(g); an = (an + 135) % 180 - 135; c = shapely.minimum_rotated_rectangle(g).centroid; G0 = affinity.rotate(g, -an, origin=c); b_ = g.area / a; M = 5.1 if k == 1 else 7 if k == 0 or a > 5.4 else 4; gl = k == 1 and b_ > 4.4; n = max(1, round(a / M) if k == 1 else int(a / M + .42)); P_ = []
    for i in range(n):
        x = c.x + (i - (n - 1) / 2) * M; w = G0.intersection(shapely.box(x - M / 2, c.y - 60, x + M / 2, c.y + 60)); P_.append([x, w.centroid.y if schodki and w.area > 3 else c.y])
    if schodki and max(q[1] for q in P_) - min(q[1] for q in P_) < 1.2: P_ = [[x, c.y] for x, _ in P_]
    return [(lambda z: (z.x, z.y))(affinity.rotate(shapely.Point(q), an, origin=c)) for q in P_], (an + 135) % 180 - 135, M, 5.2 if gl else 2.8
tor = unary_union([shapely.LineString(np.array(q).reshape(-1, 2) / 10).buffer(dict(aleja=3.2, tramw=1.9, glowna=1.6, jezdnia=1.2, ulica=1.25, boczna=1, alejka=.3, kolej=1, przedept=.1).get(k, .95) + .25) for k, _, q in O["ulice"] if len(q) >= 4])
Z = [(*linia(g, k, s_), k, s_, g) for g, k, s_ in czesc]
# wiezowce maja klatki co ok. 16,3 m: 33 m = 2, 49 m = 3, 65 m = 4 (dwa dwuklatkowe zlaczone, np. Dworcowa 58)
wa = np.array([len(z[0]) for z in Z], float); ka_ = np.array([z[1] for z in Z]); kol = lambda a, b: (a - b + 90) % 180 - 90
KAT = [float(x) for x in np.quantile(ka_, np.linspace(.02, .98, 14))]
for _ in range(60):
    pr = np.array([np.argmin([abs(kol(x, y)) for y in KAT]) for x in ka_])
    for j in range(len(KAT)):
        m_ = pr == j
        if m_.any(): KAT[j] = (KAT[j] + np.average([kol(x, KAT[j]) for x in ka_[m_]], weights=wa[m_]) + 135) % 180 - 135
        else: KAT[j] = float(ka_[np.argmax([min(abs(kol(x, y)) for y in KAT) for x in ka_])])
KAT = sorted(round(float(x), 1) for x in KAT); print("katy", KAT, "sredni blad", round(float(np.average([min(abs(kol(x, y)) for y in KAT) for x in ka_], weights=wa)), 1))
def prk(x, y, an, M, D_): return affinity.rotate(shapely.box(x - M / 2, y - D_ / 2, x + M / 2, y + D_ / 2), an, origin=(x, y))
bloki = []; stoi = []; odrz = 0
for P_, an, M, D_, k, s_, g in sorted(Z, key=lambda z: -len(z[0])):
    ki = min(range(len(KAT)), key=lambda j: abs(kol(an, KAT[j]))); th = KAT[ki]; c = np.mean(P_, 0); d = math.radians(kol(th, an)); P_ = [(c[0] + (x - c[0]) * math.cos(d) - (y - c[1]) * math.sin(d), c[1] + (x - c[0]) * math.sin(d) + (y - c[1]) * math.cos(d)) for x, y in P_]
    ux, uy = math.cos(math.radians(th)), math.sin(math.radians(th)); ok = None; T_ = STRtree(stoi) if stoi else None
    while P_ and not ok:
        for dv, du in sorted([(v, u) for v in (0, .5, -.5, 1, -1, 1.6, -1.6, 2.3, -2.3) for u in (0, .8, -.8, 1.6, -1.6, 2.6, -2.6)], key=lambda q: math.hypot(*q)):
            Q = [(x + ux * du - uy * dv, y + uy * du + ux * dv) for x, y in P_]; R_ = [prk(x, y, th, M, D_) for x, y in Q]
            if any(q.intersects(tor) for q in R_) or T_ and any(T_.geometries[j].distance(q) < 1.2 for q in R_ for j in T_.query(q.buffer(1.2))): continue
            ok = Q; break
        if not ok: P_ = P_[1:] if len(P_) % 2 else P_[:-1]; odrz += 1
    if ok:
        stoi += [prk(x, y, th, M, D_) for x, y in ok]; lam += bool(s_ and len(ok) > 1)
        kon = len(ok) - 1 if th > -45 else 0      # widoczny szczyt: tam gra maluje numer
        bloki += [[round(x * 10), round(y * 10), ki, 0 if k == 0 else (4 if D_ > 3 else 1) if k == 1 else 2 if M == 7 else 3, int(i_ == kon)] for i_, (x, y) in enumerate(ok)]
DOMY = unary_union([q.buffer(1.2) for q in stoi])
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
cele = unary_union([osie.buffer(3.4), alej.buffer(1), dr.buffer(1.5)]); dom = DOMY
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
# dzialki kamienic wciete w budynki osiedla (generuj.py dzieli obrys po siatce) wypadaja
obr = unary_union([s_.buffer(.6) for s_ in stoi] + [bud[q][0] for q in rodz])
pomin = [i for i in range(0, len(dz) // 3) if dz[3 * i + 2] < 4 and obr.intersection(shapely.box(dz[3 * i], dz[3 * i + 1], dz[3 * i] + wym[dz[3 * i + 2] % 4][0], dz[3 * i + 1] + wym[dz[3 * i + 2] % 4][1])).area > 1]
print('pominiete dzialki', len(pomin))
t = dict(katy=KAT, pomin=pomin, bloki=bloki, drogi=linie(dr, 4), chodniki=linie(ch, 3), parkingi=pk, zabawy=pz, boiska=bo)
j = "const OSIEDLA=" + json.dumps(t, separators=(",", ":")) + ";"; o = "const OLSZTYN=" + json.dumps(O, ensure_ascii=False, separators=(",", ":")) + ";"
s = re.sub(r"const OLSZTYN=.*", lambda _: o, s, count=1)
s = re.sub(r"const OSIEDLA=.*", lambda _: j, s, count=1) if "const OSIEDLA=" in s else s.replace("const MIASTA={", j + "\nconst MIASTA={", 1)
open(p, "w", encoding="utf8").write(s)
print("lamane", lam, "odrzucone segmenty", odrz, {k: len(v) for k, v in t.items()}, "wiezowce", wie, "pawilony", paw, "KB", len(j) // 1024, "modeli", sorted({(b[3], b[2]) for b in bloki}).__len__())
