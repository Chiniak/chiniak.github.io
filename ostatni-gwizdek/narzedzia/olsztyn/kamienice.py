"""Kamienice poza starowka pod prawdziwym katem: stykajace sie domy tworza jedna prosta pierzeje wzdluz ulicy, bez schodkow.
Uruchamiac po osiedla.py, przed adresy.py i podworka.py: kamienice.py katalog_z_parquet -> podmienia 'const KAMIENICE=...' w index.html.
zast: numery dzialek z OLSZTYN zastapione przez te domy; domy: [x*10, y*10, kat, typ, widoczny koniec pierzei]
typy: 0 dom 9,6 m, 1 dom 12,8 m, 2 dwa domy 16 m, 3 wolnostojacy 9,6 m (wszystkie glebokosci 11,2 m)"""
import sys, os
D = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(D, "generuj.py"), encoding="utf8").read()
exec(src.split("# --- czego")[0])
from shapely.strtree import STRtree
CENTRUM, STARE = (eval(re.search(rf"^{n} = (.*)$", src, re.M)[1]) for n in ("CENTRUM", "STARE"))
p = os.path.join(D, "../../index.html"); s = open(p, encoding="utf8").read()
O = json.loads(re.search(r"const OLSZTYN=(\{.*?\});?\n", s)[1]); OS = json.loads(re.search(r"const OSIEDLA=(\{.*?\});\n", s)[1]); dz = O["dzialki"]; wym = ((7, 3), (3, 7), (4, 3), (3, 4)); pom = set(OS["pomin"])
GL = 3.5; SZ = {3: 0, 4: 1, 5: 2}
bud = [(g if g.is_valid else g.buffer(0), r) for g, r in R("building")]; bt = STRtree([g for g, _ in bud])
box = lambda i: shapely.box(dz[3 * i], dz[3 * i + 1], dz[3 * i] + wym[dz[3 * i + 2] % 4][0], dz[3 * i + 1] + wym[dz[3 * i + 2] % 4][1])
obszar = re.search(r"^OBSZAR = (.*)$", open(os.path.join(D, "starowka.py"), encoding="utf8").read(), re.M)[1]; Polygon = shapely.Polygon; STAROWKA = unary_union([STARE, eval(obszar)])
zast = [i for i in range(len(dz) // 3) if dz[3 * i + 2] < 4 and i not in pom and not STAROWKA.contains(box(i).centroid)]
J = set()
for i in zast:
    b = box(i); j = max(bt.query(b), key=lambda q: bud[q][0].intersection(b).area, default=None)
    if j is not None and bud[j][0].intersection(b).area > 1.5: J.add(int(j))
J = sorted(J); G = [bud[j][0] for j in J]
def kat90(g):      # kierunek scian: wazony dlugoscia odcinkow obrysu, modulo 90 stopni
    c = np.array(g.convex_hull.exterior.coords if g.geom_type != "Polygon" else g.exterior.coords); d = np.diff(c, axis=0); L = np.hypot(*d.T); a = np.arctan2(d[:, 1], d[:, 0]) * 4
    return math.degrees(math.atan2((L * L * np.sin(a)).sum(), (L * L * np.cos(a)).sum())) / 4 % 90
r90 = lambda a, b: (a - b + 45) % 90 - 45
A = [kat90(g) for g in G]; T_ = STRtree(G); ojc = list(range(len(G)))
def kor(i):
    while ojc[i] != i: i = ojc[i]
    return i
for i, g in enumerate(G):
    for j in T_.query(g.buffer(.35)):
        if j > i and g.distance(G[j]) < .3 and abs(r90(A[i], A[j])) < 8: ojc[kor(i)] = kor(int(j))
gr = collections.defaultdict(list)
for i in range(len(G)): gr[kor(i)].append(i)
GR = []
for L in gr.values():
    w = [G[i].area for i in L]; a0 = A[L[int(np.argmax(w))]]; a = (a0 + np.average([r90(A[i], a0) for i in L], weights=w)) % 90
    GR.append((unary_union([G[i].buffer(.15, join_style=2) for i in L]).buffer(-.14, join_style=2), a, len(L)))
# --- katy: 8 kierunkow siatki ulic, kazdy takze obrocony o 90 stopni
wa = np.array([g.area for g, _, _ in GR]); ka = np.array([a for _, a, _ in GR]); K8 = [float(x) for x in np.linspace(3, 87, 8)]
for _ in range(80):
    pr = np.array([np.argmin([abs(r90(x, y)) for y in K8]) for x in ka])
    for j in range(8):
        m = pr == j
        K8[j] = (K8[j] + np.average([r90(x, K8[j]) for x in ka[m]], weights=wa[m])) % 90 if m.any() else float(ka[np.argmax([min(abs(r90(x, y)) for y in K8) * v ** .5 for x, v in zip(ka, wa)])])
nor = lambda a: (a + 135) % 180 - 135
KAT = sorted({round(nor(a + q), 1) for a in K8 for q in (0, 90)}); print("katy", KAT, "sredni blad", round(float(np.average([min(abs(r90(x, y)) for y in K8) for x in ka], weights=wa)), 2), "grup", len(GR))
# --- pierzeje: w ukladzie grupy najdluzsze paski glebokosci 11,2 m
KR = .25; OSIE = unary_union([shapely.LineString(np.array(q).reshape(-1, 2) / 10) for k, _, q in O["ulice"] if len(q) >= 4 and k not in ("alejka", "kolej", "przedept")]); shapely.prepare(OSIE)
def paski(g, na):      # na: przejscie z ukladu grupy na mape
    x0, y0, x1, y1 = g.bounds; x0 -= 1; y0 -= 1; nx, ny = int((x1 - x0 + 1) / KR) + 1, int((y1 - y0 + 1) / KR) + 1
    X, Y = np.meshgrid(x0 + (np.arange(nx) + .5) * KR, y0 + (np.arange(ny) + .5) * KR); m = shapely.contains_xy(g, X, Y).astype(float); z = np.zeros_like(m); w = []; ul_ = np.minimum(shapely.distance(OSIE, shapely.points(*na(X, Y))), 12)      # przy rownym pokryciu wygrywa polozenie blizej ulicy
    while True:
        best = None
        for os_ in (0, 1):
            M, Z, V = (m, z, ul_) if os_ == 0 else (m.T, z.T, ul_.T); S = np.pad(M, ((1, 0), (1, 0))).cumsum(0).cumsum(1); Q = np.pad(Z, ((1, 0), (1, 0))).cumsum(0).cumsum(1); h = int(GL / KR)
            for n in range(3, int(M.shape[1] * KR) + 1):
                l = int(n / KR)
                if M.shape[0] < h or M.shape[1] < l: break
                f = lambda T: T[h:, l:] - T[:-h, l:] - T[h:, :-l] + T[:-h, :-l]
                v = f(S); u = v - .75 * (h * l - v) - .09 * l / KR * V[h // 2:h // 2 + v.shape[0], l // 2:l // 2 + v.shape[1]] * (n > 3); u[f(Q) > 0] = -1e9; i = np.unravel_index(u.argmax(), u.shape)
                if u[i] > -1e8 and v[i] > .56 * h * l and (best is None or u[i] > best[0]): best = (u[i], os_, i, n, l)
        if best is None: return w
        _, os_, (a, b), n, l = best; h = int(GL / KR)
        for M in (m, z):
            M = M if os_ == 0 else M.T; M[a:a + h, b:b + l] = 0 if M is (m if os_ == 0 else m.T) else 1
        (m if os_ == 0 else m.T)[a:a + h, b:b + l] = 0; (z if os_ == 0 else z.T)[a:a + h, b:b + l] = 1
        cx, cy = (b + l / 2) * KR, (a + h / 2) * KR; w.append(((x0 + cx, y0 + cy) if os_ == 0 else (x0 + cy, y0 + cx), os_ * 90, n))
def podzial(n, los):      # szerokosci domow w pierzei dlugosci n
    o = []
    while n:
        k = [x for x in (3, 4, 5) if n - x == 0 or n - x >= 3]; x = k[los.choice(len(k), p=(lambda q: q / q.sum())(np.array([{3: 1., 4: 1.3, 5: .6}[i] for i in k])))]; o.append(int(x)); n -= x
    return o
PR = dict(aleja=3.2, tramw=1.9, glowna=1.6, jezdnia=1.2, ulica=1.25, boczna=1, alejka=.3, kolej=1, przedept=.1)
def ulice(ch): return unary_union([shapely.LineString(np.array(q).reshape(-1, 2) / 10).buffer(PR.get(k, .95) + (.1 if k in ("alejka", "przedept") else ch)) for k, _, q in O["ulice"] if len(q) >= 4])
tor = [ulice(1.15), ulice(.3)]; [shapely.prepare(t) for t in tor]
ROZ = ((7, 2.8), (5.1, 2.8), (7, 2.8), (4, 2.8), (5.1, 5.2)); pro = lambda x, y, a, n, d: affinity.rotate(shapely.box(x - n / 2, y - d / 2, x + n / 2, y + d / 2), a, origin=(x, y))
blo = [pro(x / 10, y / 10, OS["katy"][k], *ROZ[t]) for x, y, k, t, _ in OS["bloki"]]; BT = STRtree(blo)
los = np.random.default_rng(7); P_ = []
for g, a, n in GR:
    k = K8[int(np.argmin([abs(r90(a, y)) for y in K8]))]; c = g.centroid; g0 = affinity.rotate(g, -a, origin=c); ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a)); w = paski(g0, lambda X, Y: (c.x + (X - c.x) * ca - (Y - c.y) * sa, c.y + (X - c.x) * sa + (Y - c.y) * ca))
    for (x, y), o, l in w:
        q = affinity.rotate(shapely.Point(x, y), k if abs(k - a) < 45 else a + r90(k, a), origin=c); P_.append((q.x, q.y, KAT.index(min(KAT, key=lambda t: abs((t - nor(k + o) + 90) % 180 - 90))) , l, g.area, len(w) == 1))
SIA = collections.defaultdict(list); stoi = []
def kolizja(q):
    x0, y0, x1, y1 = [int(v // 12) for v in q.bounds]
    return any(stoi[i].intersection(q).area > .04 for X in range(x0, x1 + 1) for Y in range(y0, y1 + 1) for i in SIA[X, Y])
def dodaj(q):
    x0, y0, x1, y1 = [int(v // 12) for v in q.bounds]; stoi.append(q)
    for X in range(x0, x1 + 1):
        for Y in range(y0, y1 + 1): SIA[X, Y].append(len(stoi) - 1)
PRZ = sorted([(v, u) for v in np.arange(-2.4, 2.41, .3) for u in np.arange(-1.6, 1.61, .4)], key=lambda q: math.hypot(q[0], q[1] * 1.3))
domy = []; odrz = skr = 0; prz = []
for x, y, k, l, ar, sam in sorted(P_, key=lambda q: -q[3]):
    th = KAT[k]; ux, uy = math.cos(math.radians(th)), math.sin(math.radians(th)); ok = None; l0 = l; x0, y0 = x, y
    while l >= 3 and not ok:
        for t in tor:
            for konc in ((0,) if l == l0 else ((l0 - l) / 2, (l - l0) / 2)):      # skracanie z jednego albo drugiego konca
                for dv, du in PRZ if l > l0 - 3 else PRZ[:60]:
                    X, Y = x0 + ux * (du + konc) - uy * dv, y0 + uy * (du + konc) + ux * dv; q = pro(X, Y, th, l, GL)
                    if t.intersects(q) or kolizja(q) or any(blo[j].distance(q) < 1 for j in BT.query(q.buffer(1))): continue
                    ok = (X, Y, q); break
                if ok: break
            if ok: break
        if not ok: l -= 1; skr += 1
    if not ok: odrz += 1; continue
    X, Y, q = ok; dodaj(q); prz.append(math.hypot(X - x0, Y - y0)); S_ = podzial(l, los); u = -l / 2; kon = len(S_) - 1 if th > -45 else 0
    for i, n in enumerate(S_):
        m = u + n / 2; u += n; domy.append([round((X + ux * m) * 10), round((Y + uy * m) * 10), k, 3 if sam and l == 3 else SZ[n], int(i == kon)])
t = dict(katy=KAT, zast=zast, domy=domy); j = "const KAMIENICE=" + json.dumps(t, separators=(",", ":")) + ";"
s = re.sub(r"const KAMIENICE=.*", lambda _: j, s, count=1) if "const KAMIENICE=" in s else s.replace("const MIASTA={", j + "\nconst MIASTA={", 1)
open(p, "w", encoding="utf8").write(s)
print("budynki", len(G), "dzialki zastapione", len(zast), "pierzeje", len(P_), "odrzucone", odrz, "skrocenia", skr, "domy", len(domy), collections.Counter(d[3] for d in domy), "najdluzsza", max(q[3] for q in P_), "przesuniecie sr/max", round(float(np.mean(prz)), 2), round(max(prz), 2), "uzyte katy", len({d[2] for d in domy}), "KB", len(j) // 1024)
