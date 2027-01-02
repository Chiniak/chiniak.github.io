"""Podworka kamienic i garaze: prawdziwe male budynki (garaze, komorki, trafostacje, altany) pod prawdziwym katem i dojazdy na podworka.
Uruchamiac po osiedla.py i kamienice.py: podworka.py katalog_z_parquet -> podmienia 'const PODWORKA=...' w index.html.
szopy: po 7 liczb [x*10, y*10, kat, dlugosc w dm, glebokosc w dm, typ, strony z drzwiami (1 przod, 3 przod i tyl)]; przod to strona +y w ukladzie bryly
typy: 0 garaze betonowe (klapa albo podwojne drzwi), 1 blaszaki (nieuzywane), 2 komorki, 3 trafostacja, 4 altana"""
import sys, os
D = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(D, "generuj.py"), encoding="utf8").read().split("# --- czego")[0])
from shapely.strtree import STRtree
CENTRUM = eval(re.search(r"^CENTRUM = (.*)$", open(os.path.join(D, "generuj.py"), encoding="utf8").read(), re.M)[1])
p = os.path.join(D, "../../index.html"); s = open(p, encoding="utf8").read()
O = json.loads(re.search(r"const OLSZTYN=(\{.*?\});?\n", s)[1]); OS = json.loads(re.search(r"const OSIEDLA=(\{.*?\});\n", s)[1]); dz = O["dzialki"]; wym = ((7, 3), (3, 7), (4, 3), (3, 4)); pom = set(OS["pomin"])
RA = shapely.box(2, 2, W - 2, H - 2); lin = lambda q: shapely.LineString(np.array(q).reshape(-1, 2) / 10)
from shapely import affinity; KA = json.loads(re.search(r"const KAMIENICE=(\{.*?\});\n", s)[1]); za = set(KA["zast"])
dzi = [shapely.box(dz[i], dz[i + 1], dz[i] + wym[dz[i + 2] % 4][0], dz[i + 1] + wym[dz[i + 2] % 4][1]) for i in range(0, len(dz), 3) if dz[i + 2] < 4 and i // 3 not in pom and i // 3 not in za] + [affinity.rotate(shapely.box(x / 10 - n / 2, y / 10 - 1.75, x / 10 + n / 2, y / 10 + 1.75), KA["katy"][k], origin=(x / 10, y / 10)) for x, y, k, t_, _ in KA["domy"] for n in ((3, 4, 5, 3)[t_],)]; LT = STRtree(dzi)
bl = [shapely.Point(q[0] / 10, q[1] / 10) for q in OS["bloki"]]; BT = STRtree(bl)
U = [(k, lin(q)) for k, _, q in O["ulice"] if len(q) >= 4]; osie = unary_union([g for k, g in U if k not in ("alejka", "kolej", "przedept")]); ul = osie.buffer(3.4)
ogr = unary_union([shapely.Polygon(np.array(q).reshape(-1, 2) / 10) for k, q in O["strefy"] if k == "ogrody"]).buffer(0)
blisko = lambda tr, g, d: len(tr.query(g.buffer(d), predicate="intersects"))
DR = unary_union([g for g, r in R("segment") if r["subtype"] == "road" and r["class"] in ("service", "living_street", "track", "unknown") and g.intersects(RA)])
# --- male budynki
M = []
for g, r in R("building"):
    g = g if g.is_valid else g.buffer(0); c = r["class"]; m2 = g.area * 10.24
    if not RA.contains(g) or c not in (None, "garage", "garages", "outbuilding", "shed", "hut", "service") or nm(r): continue
    gar = c in ("garage", "garages")
    if m2 < 8 or not gar and m2 >= 62 or any(dzi[j].intersection(g).area > .2 * g.area for j in LT.query(g)): continue
    q = list(shapely.minimum_rotated_rectangle(g).exterior.coords)[:4]; a, b = math.dist(q[0], q[1]) * 3.2, math.dist(q[1], q[2]) * 3.2; ang = math.degrees(math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]))
    if b > a: a, b = b, a; ang += 90
    # plan czesto nie podaje rodzaju: ok. 3 x 6 m (albo rzad takiej glebokosci) tuz przy dojezdzie to garaz, nie komorka
    if not gar and c is None and not ogr.contains(g.centroid) and g.distance(DR) * 3.2 < 11 and (2.6 <= b <= 4.3 and 4.9 <= a <= 7.6 or 4.9 <= b <= 7.6 and a >= 5.4): gar = True
    if gar and b < 9 and a < 1.35 * b and a < 9: a, b = b, a; ang += 90       # pojedynczy garaz: brama w krotszym boku
    elif gar and b < 4.5 and a < 9: a, b = b, a; ang += 90
    if b < 1.8: continue
    nb, nk = blisko(BT, g, 11), blisko(LT, g, 11); x, y = shapely.minimum_rotated_rectangle(g).centroid.coords[0]
    t = 0 if gar else 4 if ogr.contains(g.centroid) else 3 if 20 <= m2 and a < 1.7 * b and nb and nb >= nk else 2
    if t == 2 and not nk and not nb and m2 > 30: t = 0
    M.append([x, y, ang, a, min(b, 15), t, g])
szopy = []
# stykajace sie garaze maja bramy po tej samej stronie
GA = [i for i, q in enumerate(M) if q[5] == 0]; GT = STRtree([M[i][6] for i in GA]); gl = {}
def str_(q, k): return shapely.Point(q[0] - math.sin(math.radians(q[2])) * k * (q[4] / 6.4 + 1.2), q[1] + math.cos(math.radians(q[2])) * k * (q[4] / 6.4 + 1.2)).distance(DR)
WY = {i: str_(M[i], -1) - str_(M[i], 1) for i in GA}      # > 0: lepiej od przodu
for i in GA:
    gl[i] = sum(WY[GA[j]] * (1 if math.cos(math.radians(M[GA[j]][2] - M[i][2])) > 0 else -1) for j in GT.query(M[i][6].buffer(1.6), predicate="intersects") if abs(math.sin(math.radians(M[GA[j]][2] - M[i][2]))) < .35)
for i_, q in enumerate(M):      # drzwi od strony dojazdu, a przy remisie od strony widocznej
    c, s_ = math.cos(math.radians(q[2])), math.sin(math.radians(q[2])); f = lambda k: str_(q, k) + (0 if c * k - s_ * k > 0 else .8)
    if (gl[i_] < 0 if i_ in gl and abs(gl[i_]) > .2 else f(-1) < f(1)): q[2] += 180
# stykajace sie garaze z bramami w te sama strone: jeden prosty rzad zamiast schodkow
oj = {i: i for i in GA}
def kor(i):
    while oj[i] != i: i = oj[i]
    return i
for i in GA:
    for j in GT.query(M[i][6].buffer(.3), predicate="intersects"):
        j = GA[j]; w = math.radians(M[i][2]); d = (M[j][1] - M[i][1]) * math.cos(w) - (M[j][0] - M[i][0]) * math.sin(w)
        if j > i and abs((M[j][2] - M[i][2] + 180) % 360 - 180) < 12 and abs(d) < .45 and max(M[i][4], M[j][4]) < 10: oj[kor(i)] = kor(j)
GR = collections.defaultdict(list)
for i in GA: GR[kor(i)].append(i)
rz = 0; zl = set()
for L_ in GR.values():
    if len(L_) < 2: continue
    an0 = M[L_[0]][2]; w_ = [M[i][3] for i in L_]; xs, ys = np.array([M[i][0] for i in L_]), np.array([M[i][1] for i in L_]); an = an0 + np.average([(M[i][2] - an0 + 180) % 360 - 180 for i in L_], weights=w_)
    k = max(range(len(L_)), key=lambda k: abs(xs[k] - xs.mean()) + abs(ys[k] - ys.mean())); 
    if len(L_) > 3:      # kierunek rzedu z polozenia garazy, gdy zgadza sie z katem scian
        v = np.linalg.svd(np.c_[xs - xs.mean(), ys - ys.mean()])[2][0]; e = (math.degrees(math.atan2(v[1], v[0])) - an + 90) % 180 - 90; an += e if abs(e) < 7 else 0
    c, s_ = math.cos(math.radians(an)), math.sin(math.radians(an)); u = (xs * c + ys * s_); v = np.average(ys * c - xs * s_, weights=w_); h = np.array(w_) / 6.4; u0, u1 = (u - h).min(), (u + h).max(); m = (u0 + u1) / 2
    M[L_[0]][:6] = [m * c - v * s_, m * s_ + v * c, an, (u1 - u0) * 3.2, float(np.average([M[i][4] for i in L_], weights=w_)), 0]; zl |= set(L_[1:]); rz += 1
M = [q for i, q in enumerate(M) if i not in zl]; print("rzedy garazy", rz, "z", len(zl) + rz)
for x, y, an, a, b, t, g in M: szopy += [round(x * 10), round(y * 10), round((an + 180) % 360 - 180), round(a * 10), round(b * 10), t, 3 if t == 0 and b > 9.5 else 1]
# --- dojazdy na podworka: tam, gdzie nie siegaja podjazdy osiedli; musza sie laczyc z ulica
pole = unary_union([q.buffer(10) for q in dzi] + [q[6].buffer(8) for q in M if q[5] < 2]).intersection(RA)
OSD = unary_union([lin(q) for q in OS["drogi"]]); pko = unary_union([shapely.Polygon(np.array(q).reshape(-1, 2) / 10) for q in OS["parkingi"]])
czl = lambda g: czesci(linemerge(g) if g.geom_type == "MultiLineString" else g, "LineString")
Q = czl(DR.intersection(pole).difference(unary_union([osie.buffer(1.2), OSD.buffer(1.3), pko]))); T_ = STRtree(Q); cel = unary_union([osie.buffer(2.5), OSD.buffer(1.8)]); dos = {i for i, q in enumerate(Q) if q.intersects(cel)}
while True:
    nowe = {int(j) for i in dos for j in T_.query(Q[i].buffer(.6)) if Q[j].distance(Q[i]) < .5} - dos
    if not nowe: break
    dos |= nowe
drogi = []
for q in czl(unary_union([Q[i] for i in dos])):
    if q.length < 3: continue
    m = q.interpolate(.5, normalized=True); k = 0 if CENTRUM.contains(m) and q.length < 45 and (round(m.x) * 7 + round(m.y)) % 5 else 1      # 0 kocie lby, 1 ubita ziemia ze zuzlem
    drogi.append([k] + pkt(q.simplify(.3).coords))
t = dict(szopy=szopy, drogi=drogi); j = "const PODWORKA=" + json.dumps(t, separators=(",", ":")) + ";"
s = re.sub(r"const PODWORKA=.*", lambda _: j, s, count=1) if "const PODWORKA=" in s else s.replace("const MIASTA={", j + "\nconst MIASTA={", 1)
open(p, "w", encoding="utf8").write(s)
print("male budynki", len(szopy) // 7, collections.Counter(szopy[5::7]), "dojazdy", len(drogi), collections.Counter(q[0] for q in drogi), "KB", len(j) // 1024)
