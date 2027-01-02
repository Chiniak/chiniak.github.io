"""Uklada dzialki starowki z prawdziwych obrysow domow: zwarte pierzeje zamiast pojedynczych prostokatow.
Uzycie: starowka.py real.json maska.json   (obrysy z planu miasta; maska: kratki wolne od ulic i zabytkow)
Podmienia dzialki w OLSZTYN w index.html tylko wewnatrz OBSZAR."""
import json, sys, os, random, re
import shapely
from shapely.geometry import Polygon, Point
os.chdir(os.path.dirname(os.path.abspath(__file__)))
OBSZAR = Polygon([(51, 462.5), (70, 462.5), (76, 446), (90, 447.5), (104, 453), (117, 466), (117, 476), (104, 480), (103.5, 513), (116, 519), (118, 526), (99, 537), (88.5, 554), (70, 561), (55, 558), (41, 528), (46, 505), (39, 501), (39, 486), (51, 486)])
POZA = ("Zamek", "Wysoka Brama", "Stary Ratusz", "Gazeta", "Ewangelicki", "Bazylika")
real = json.load(open(sys.argv[1])); m = json.load(open(sys.argv[2])); wolne = {tuple(c) for c in m["wolne"]}
P = []
for b in real["b"]:
    p = Polygon(b[3], b[4]).buffer(0)
    if p.area > 2.2 and OBSZAR.contains(p.centroid) and not any(k in (b[0] or "") for k in POZA) and b[2] not in ("shelter", "roof", "carport", "hut"): P.append(p)
U = shapely.union_all(P).buffer(.12).buffer(-.12); shapely.prepare(U)
x0, y0, x1, y1 = [int(v) for v in U.bounds]; pok = {}
for y in range(y0 - 2, y1 + 3):
    for x in range(x0 - 2, x1 + 3):
        q = shapely.box(x, y, x + 1, y + 1)
        if U.intersects(q): pok[x, y] = U.intersection(q).area
WYM = [(7, 3), (3, 7), (4, 3), (3, 4)]
kand = []
for (k, (w, h)) in enumerate(WYM):
    for y in range(y0 - 3, y1 + 3):
        for x in range(x0 - 3, x1 + 3):
            c = [(x + i, y + j) for j in range(h) for i in range(w)]
            if all(q in wolne for q in c):
                s = sum(pok.get(q, 0) for q in c)
                if s > w * h * .5: kand.append((s - .8 * (w * h - s) + (.6 if k < 2 else 0), x, y, k, c))
na = {}
for n, q in enumerate(kand):
    for c in q[4]: na.setdefault(c, []).append(n)
kol = [set() for _ in kand]
for n, q in enumerate(kand): kol[n] = {a for c in q[4] for a in na[c]} - {n}
def uloz(wyb, zab, los):
    kolej = sorted((n for n in range(len(kand)) if n not in zab and n not in wyb), key=lambda n: -kand[n][0] - los.random() * 5)
    for n in kolej:
        if n not in zab: wyb.add(n); zab |= kol[n] | {n}
    return wyb
los = random.Random(4); best = uloz(set(), set(), los); wart = lambda w: sum(kand[n][0] for n in w); bw = wart(best)
import time; t0 = time.time()
while time.time() - t0 < 45:                 # wyjmij sasiedztwo i uloz od nowa
    c = kand[los.choice(list(best))]; R = los.choice((5, 7, 10)); w = {n for n in best if abs(kand[n][1] - c[1]) > R or abs(kand[n][2] - c[2]) > R}; z = set(w)
    for n in w: z |= kol[n]
    w = uloz(w, z, los); v = wart(w)
    if v >= bw: best, bw = w, v
D = sorted((kand[n][2], kand[n][1], kand[n][3]) for n in best)
zaj = {c for n in best for c in kand[n][4]}
print("domy", len(D), "obrys", round(U.area), "pokryte", round(sum(pok.get(c, 0) for c in zaj)), "poza obrysem", round(sum(1 - pok.get(c, 0) for c in zaj)))
F = "../../index.html"; t = open(F, encoding="utf8").read(); i = t.index("const OLSZTYN=") + 14; j = t.index("\n", i); o = json.loads(t[i:j].rstrip(";")); d = o["dzialki"]
st = []
for n in range(0, len(d), 3):
    w, h = WYM[d[n + 2] % 4]
    if not OBSZAR.contains(Point(d[n] + w / 2, d[n + 1] + h / 2)): st += d[n:n + 3]
print("usuniete", (len(d) - len(st)) // 3); o["dzialki"] = [v for y, x, k in D for v in (x, y, k)] + st
open(F, "w", encoding="utf8").write(t[:i] + json.dumps(o, ensure_ascii=False, separators=(",", ":")) + ";" + t[j:])
