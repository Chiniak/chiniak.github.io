"""Podworka kamienic i garaze: prawdziwe male budynki (garaze, komorki, trafostacje, altany) pod prawdziwym katem i dojazdy na podworka.
Uruchamiac po osiedla.py: podworka.py katalog_z_parquet -> podmienia 'const PODWORKA=...' w index.html.
szopy: po 7 liczb [x*10, y*10, kat, dlugosc w dm, glebokosc w dm, typ, strony z drzwiami (1 przod, 3 przod i tyl)]; przod to strona +y w ukladzie bryly
typy: 0 garaze murowane, 1 blaszaki, 2 komorki, 3 trafostacja, 4 altana"""
import sys, os
D = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(D, "generuj.py"), encoding="utf8").read().split("# --- czego")[0])
from shapely.strtree import STRtree
CENTRUM = eval(re.search(r"^CENTRUM = (.*)$", open(os.path.join(D, "generuj.py"), encoding="utf8").read(), re.M)[1])
p = os.path.join(D, "../../index.html"); s = open(p, encoding="utf8").read()
O = json.loads(re.search(r"const OLSZTYN=(\{.*?\});?\n", s)[1]); OS = json.loads(re.search(r"const OSIEDLA=(\{.*?\});\n", s)[1]); dz = O["dzialki"]; wym = ((7, 3), (3, 7), (4, 3), (3, 4)); pom = set(OS["pomin"])
RA = shapely.box(2, 2, W - 2, H - 2); lin = lambda q: shapely.LineString(np.array(q).reshape(-1, 2) / 10)
dzi = [shapely.box(dz[i], dz[i + 1], dz[i] + wym[dz[i + 2] % 4][0], dz[i + 1] + wym[dz[i + 2] % 4][1]) for i in range(0, len(dz), 3) if dz[i + 2] < 4 and i // 3 not in pom]; LT = STRtree(dzi)
bl = [shapely.Point(q[0] / 10, q[1] / 10) for q in OS["bloki"]]; BT = STRtree(bl)
U = [(k, lin(q)) for k, _, q in O["ulice"] if len(q) >= 4]; osie = unary_union([g for k, g in U if k not in ("alejka", "kolej", "przedept")]); ul = osie.buffer(3.4)
ogr = unary_union([shapely.Polygon(np.array(q).reshape(-1, 2) / 10) for k, q in O["strefy"] if k == "ogrody"]).buffer(0)
blisko = lambda tr, g, d: len(tr.query(g.buffer(d), predicate="intersects"))
# --- male budynki
M = []
for g, r in R("building"):
    g = g if g.is_valid else g.buffer(0); c = r["class"]; m2 = g.area * 10.24
    if not RA.contains(g) or c not in (None, "garage", "garages", "outbuilding", "shed", "hut", "service") or nm(r): continue
    gar = c in ("garage", "garages")
    if m2 < 8 or not gar and m2 >= 62 or any(dzi[j].intersection(g).area > .2 * g.area for j in LT.query(g)): continue
    q = list(shapely.minimum_rotated_rectangle(g).exterior.coords)[:4]; a, b = math.dist(q[0], q[1]) * 3.2, math.dist(q[1], q[2]) * 3.2; ang = math.degrees(math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]))
    if b > a: a, b = b, a; ang += 90
    if gar and b < 9 and a < 1.35 * b and a < 9: a, b = b, a; ang += 90       # pojedynczy garaz: brama w krotszym boku
    if b < 1.8: continue
    nb, nk = blisko(BT, g, 11), blisko(LT, g, 11); x, y = shapely.minimum_rotated_rectangle(g).centroid.coords[0]
    t = (0 if a > 11 or b > 9 else 1) if gar else 4 if ogr.contains(g.centroid) else 3 if 20 <= m2 and a < 1.7 * b and nb and nb >= nk else 2
    if t == 2 and not nk and not nb and m2 > 30: t = 1
    M.append([x, y, ang, a, min(b, 15), t, g])
DR = unary_union([g for g, r in R("segment") if r["subtype"] == "road" and r["class"] in ("service", "living_street", "track", "unknown") and g.intersects(RA)])
szopy = []
for x, y, an, a, b, t, g in M:
    c, s_ = math.cos(math.radians(an)), math.sin(math.radians(an)); f = lambda k: shapely.Point(x - s_ * k * (b / 6.4 + 1.2), y + c * k * (b / 6.4 + 1.2)).distance(DR) + (0 if c * k - s_ * k > 0 else .8)
    if f(-1) < f(1): an += 180      # drzwi od strony dojazdu, a przy remisie od strony widocznej
    szopy += [round(x * 10), round(y * 10), round((an + 180) % 360 - 180), round(a * 10), round(b * 10), t, 3 if t == 0 and b > 9.5 else 1]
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
