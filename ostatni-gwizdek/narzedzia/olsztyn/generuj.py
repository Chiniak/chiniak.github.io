"""Plan Olsztyna 1:1 do gry: prawdziwe ulice, obrysy budynkow, Lyna, tory i parki.
Dane: Overture Maps (drogi, woda i zielen z OpenStreetMap, licencja ODbL).
Uzycie: generuj.py katalog_z_parquet  ->  podmienia 'const OLSZTYN=...' w index.html
Kratka = 3.2 m. Mapa obrocona o 22.2 st., zeby al. Pilsudskiego szla wzdluz osi x."""
import sys, os, json, math, re, collections
import numpy as np, pyarrow.parquet as pq, shapely
from shapely import affinity
from shapely.ops import unary_union, linemerge
P = sys.argv[1]; W, H = 816, 608
LA0, LO0, A, OX, OY = 53.7783, 20.4801, math.radians(22.2), 128, 404
def K(lo, la):
    x = (np.asarray(lo) - LO0) * 111320 * math.cos(math.radians(LA0)) / 3.2; y = -(np.asarray(la) - LA0) * 111320 / 3.2
    return x * math.cos(A) + y * math.sin(A) + OX, -x * math.sin(A) + y * math.cos(A) + OY
def geo(b): return shapely.transform(shapely.from_wkb(b), lambda a: np.stack(K(a[:, 0], a[:, 1]), 1))
def R(n): return [(geo(r["geometry"]), r) for r in pq.read_table(f"{P}/{n}.parquet").to_pylist()]
nm = lambda r: ((r["names"] or {}).get("primary") or "")
RAMA = shapely.box(0, 0, W, H); RAMA2 = shapely.box(-3, -3, W + 3, H + 3)
czesci = lambda g, t: [q for q in getattr(g, "geoms", [g]) if q.geom_type == t and not q.is_empty]
pkt = lambda c: [int(round(v * 10)) for p in c for v in p[:2]]

# --- czego w latach 90. nie bylo
NOWE_ULICE = ("Artyleryjska", "Bohaterów Bitwy", "Mazowieckiego", "Nowa Niepodległości", "Kuronia", "Most świętej Barbary", "Tramwajowa", "Obiegowa", "Płoskiego")
NOWE_BUD = ("Aura", "Centaurus", "Hampton", "Warmia Towers", "McDonald", "KFC", "Biedronka", "Lidl", "Inka", "Amic", "Best Western", "Carrefour", "Żabka", "Apartament", "Browary Park", "Lodolandia")
SKROT = {"Aleja Marszałka Józefa Piłsudskiego": "al. Piłsudskiego", "Aleja Wojska Polskiego": "al. Wojska Polskiego", "Aleja Niepodległości": "al. Niepodległości", "Aleja Warszawska": "al. Warszawska"}
def nazwa(n):
    if not n: return ""
    if n in SKROT: return SKROT[n]
    for a, b in (("Aleja ", "al. "), ("Plac ", "pl. "), ("plac ", "pl. "), ("Most ", "most ")):
        if n.startswith(a): return b + n[len(a):]
    return "ul. " + n

# --- ulice: odcinki o tej samej nazwie laczone w dlugie linie, na wezlach w najprostszym kierunku
def polacz(ls):
    L = [list(map(tuple, np.round(l.coords, 3))) for g in [linemerge(ls) if len(ls) > 1 else ls[0]] for l in getattr(g, "geoms", [g])]
    while True:
        E = collections.defaultdict(list)
        for i, l in enumerate(L):
            if l[0] != l[-1]: E[l[0]].append((i, 0)); E[l[-1]].append((i, 1))
        b = None
        for p, e in E.items():
            for x in range(len(e)):
                for y in range(x + 1, len(e)):
                    if e[x][0] == e[y][0]: continue
                    d = []
                    for i, k in (e[x], e[y]):
                        q = L[i][-2] if k else L[i][1]; v = np.subtract(q, p); d.append(v / (np.linalg.norm(v) + 1e-9))
                    c = float(d[0] @ d[1])
                    if c < -.8 and (b is None or c < b[0]): b = (c, e[x], e[y])
        if b is None: return [shapely.LineString(l) for l in L]
        (i, a), (j, c) = b[1], b[2]; u = L[i] if a else L[i][::-1]; v = L[j][::-1] if c else L[j]
        L = [l for k, l in enumerate(L) if k not in (i, j)] + [u + v[1:]]
CENTRUM = shapely.Polygon([(20, 395), (95, 380), (60, 300), (20, 250), (30, 90), (210, 90), (250, 130), (330, 95), (345, 150), (330, 330), (400, 420), (300, 480), (190, 500), (140, 610), (30, 610), (0, 560)])
STARE = shapely.Polygon([(40, 450), (84, 440), (118, 455), (122, 520), (104, 572), (62, 574), (36, 520)])
seg = R("segment"); gr = collections.defaultdict(list); tory = []; waski = []
parki = unary_union([g.buffer(0) for g, r in R("land_use") if r["class"] in ("park", "cemetery", "garden") and "Polygon" in g.geom_type and g.area > 150])
woda = unary_union([g.buffer(0) for g, r in R("water") if "Polygon" in g.geom_type and g.area > 12] + [g.buffer(1.7) for g, r in R("water") if "Line" in g.geom_type and "yna" in nm(r)]).intersection(RAMA2)
for g, r in seg:
    c, n = r["class"], nm(r)
    if "Line" not in g.geom_type or not g.intersects(RAMA): continue
    if r["subtype"] == "rail":
        if c == "standard_gauge": tory.append(g)
        continue
    if any(x in n for x in NOWE_ULICE): continue
    if c in ("trunk", "primary", "secondary", "tertiary", "residential", "living_street", "unclassified", "pedestrian"): gr[(n, {"trunk": "primary"}.get(c, c))].append(g)
    elif c == "footway" and g.length > 9 and g.intersects(parki) or c in ("footway", "path", "steps") and g.intersects(woda): waski.append(g)
ulice = []
RANG = {"primary": 0, "secondary": 1, "tertiary": 2, "residential": 3, "unclassified": 3, "living_street": 4, "pedestrian": 5}
def rodzaj(c, n, g, grupa):
    s = g.interpolate(.5, normalized=True); h = sum(map(ord, n)) % 10
    if c in ("primary", "secondary", "tertiary"):
        pr = [g.interpolate(t, normalized=True) for t in np.linspace(.1, .9, 9)]; inne = [o for o in grupa if o is not g]
        d = sum(any(1.2 < o.distance(p) < 8 for o in inne) for p in pr)
        if d >= 5: return "jezdnia"
        return "ulica" if c == "tertiary" else "glowna"
    if STARE.contains(s): return "zaulek"
    if c == "pedestrian": return "deptak"
    if CENTRUM.contains(s): return "boczna" if h < 5 else "bruk" if h < 8 else "kocie"
    return ("boczna", "plyty", "trylinka", "boczna", "plyty", "bruk", "boczna", "trylinka", "plyty", "boczna")[h]
nazwy = [""]
def dodaj(k, n, g, tol=.3):
    for q in czesci(g.intersection(RAMA2), "LineString"):
        if q.length < 5: continue
        q = q.simplify(tol)
        if n not in nazwy: nazwy.append(n)
        ulice.append([k, nazwy.index(n), pkt(q.coords)])
wsz = {k: polacz(v) for k, v in gr.items()}
byname = collections.defaultdict(list)
for (n, c), v in wsz.items():
    if c in ("primary", "secondary", "tertiary"): byname[n] += v
for (n, c), v in sorted(wsz.items(), key=lambda t: RANG[t[0][1]]):
    for g in sorted(v, key=lambda g: -g.length): dodaj(rodzaj(c, n, g, byname[n]), nazwa(n), g)
for g in polacz(waski): dodaj("alejka", "", g, .4)
for g in polacz(tory):
    if g.length > 40: dodaj("kolej", "", g, .4)

# --- teren
def wiel(g, minp=30, tol=.6): return [pkt(q.simplify(tol).exterior.coords[:-1]) for q in czesci(g.intersection(RAMA2), "Polygon") if q.area > minp]
przem = unary_union([g.buffer(0) for g, r in R("land_use") if r["class"] in ("industrial", "railway", "works") and "Polygon" in g.geom_type])
ogr = unary_union([g.buffer(0) for g, r in R("land_use") if r["class"] in ("allotments",) and "Polygon" in g.geom_type])
strefy = [["kam", pkt(CENTRUM.exterior.coords[:-1])], ["stare", pkt(STARE.exterior.coords[:-1])]] + [[k, p] for k, g in (("przem", przem), ("ogrody", ogr), ("park", parki)) for p in wiel(g)]

# --- budynki: obrys wypelniany dzialkami 7x3, 3x7, 4x3 i 3x4 kratki
zaj = np.zeros((H, W), bool); dz = []; X, Y = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)
OB = {}
def wypelnij(g, rodz):
    x0, y0, x1, y1 = [int(v) for v in (*np.floor(g.bounds[:2]), *np.ceil(g.bounds[2:]))]
    x0, y0, x1, y1 = max(0, x0 - 2), max(0, y0 - 2), min(W, x1 + 2), min(H, y1 + 2)
    if x1 - x0 < 3 or y1 - y0 < 3: return
    sx, sy = np.meshgrid(np.arange(x0, x1, .5) + .25, np.arange(y0, y1, .5) + .25)
    m = shapely.contains_xy(g, sx, sy).astype(float); m = m.reshape((y1 - y0), 2, (x1 - x0), 2).mean((1, 3))
    wym = {"blok": ((7, 3), (3, 7)), "wiez": ((7, 3),), "kam": ((7, 3), (3, 7), (4, 3), (3, 4)), "stare": ((4, 3), (3, 4), (7, 3), (3, 7))}[rodz]
    while True:
        b = None; S = np.pad(m, ((1, 0), (1, 0))).cumsum(0).cumsum(1); Z = np.pad(zaj[y0:y1, x0:x1], ((1, 0), (1, 0))).cumsum(0).cumsum(1)
        for w, h in wym:
            if m.shape[0] < h or m.shape[1] < w: continue
            f = lambda Q: Q[h:, w:] - Q[:-h, w:] - Q[h:, :-w] + Q[:-h, :-w]
            s = f(S); s[f(Z) > 0] = 0; i = np.unravel_index(s.argmax(), s.shape); v = s[i]; prog = {"blok": .5, "kam": .56, "stare": .4}[rodz] * w * h if rodz != "wiez" else 0
            if rodz == "wiez": prog = 6
            if v > prog and (b is None or v > b[0]): b = (v, i, w, h)
        if b is None: return
        _, (j, i), w, h = b; zaj[y0 + j:y0 + j + h, x0 + i:x0 + i + w] = True; m[j:j + h, i:i + w] = 0
        dz.append([x0 + int(i), y0 + int(j), {(7, 3): 0, (3, 7): 1, (4, 3): 2, (3, 4): 3}[(w, h)] + {"kam": 0, "stare": 0, "blok": 4, "wiez": 8}[rodz]])
        if rodz == "wiez": return
for g, r in sorted(R("building"), key=lambda t: -t[0].area):
    n, c = nm(r), r["class"] or ""
    if not g.is_valid: g = g.buffer(0)
    s = g.centroid
    if not RAMA.contains(s): continue
    if n and any(x in n for x in ("Zamek Kap", "Wysoka Brama", "Stary Ratusz", "Kościół pw", "Bazylika", "Ewangelicki Kościół", "Komenda Wojewódzka Policji", "Specjalistyczny Szpital Dziec")): OB[n] = (s.x, s.y); 
    if any(x in n for x in NOWE_BUD) or c in ("garage", "garages", "kiosk", "roof", "static_caravan", "greenhouse", "parking", "hangar", "castle") or "Zamek Kap" in n or "Brama" in n: continue
    m2 = g.area * 10.24
    if m2 < 62 or m2 > 2200 and (c in ("retail", "commercial") or not CENTRUM.contains(s)) or m2 > 9000: continue
    q = shapely.minimum_rotated_rectangle(g).exterior.coords; a, b = sorted((math.dist(q[0], q[1]) * 3.2, math.dist(q[1], q[2]) * 3.2)); f = r["num_floors"] or 0
    if f >= 9 and b < 42: k = "wiez"
    elif not CENTRUM.contains(s) and b > 27 and 8.5 < a < 24: k = "blok"
    else: k = "stare" if STARE.contains(s) else "kam"
    wypelnij(g, k)
t = {"w": W, "h": H, "nazwy": nazwy, "ulice": ulice, "strefy": strefy, "woda": wiel(woda, 10, .35), "dzialki": [v for d in dz for v in d]}
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../index.html"); s = open(p, encoding="utf8").read()
j = "const OLSZTYN=" + json.dumps(t, ensure_ascii=False, separators=(",", ":")) + ";"
s = re.sub(r"const OLSZTYN=.*", lambda _: j, s, count=1) if "const OLSZTYN=" in s else s.replace("const MIASTA={", "/* Plan z narzedzia/olsztyn/generuj.py. Dane: © OpenStreetMap, Overture Maps (ODbL) */\n" + j + "\nconst MIASTA={", 1)
open(p, "w", encoding="utf8").write(s)
print("ulic", len(ulice), collections.Counter(u[0] for u in ulice), "dzialek", len(dz), collections.Counter(d[2] for d in dz), "KB", len(j) // 1024)
for k, v in OB.items(): print(k, [round(x) for x in v])
for k, v in dict(stadion=(20.50925, 53.773), dworzec=(20.4985, 53.7857), ratusz=(20.4787, 53.7789), urania=(20.4955, 53.7732), targ=(20.4762, 53.7777), jozef=(20.4898, 53.7902)).items(): print(k, [round(float(x)) for x in K(*v)])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(20, 15))
for k, q in strefy + [["woda", w] for w in t["woda"]]: ax.fill(np.array(q[::2]) / 10, np.array(q[1::2]) / 10, color=dict(kam="#eee", stare="#fdc", przem="#ddb", ogrody="#cec", park="#aca", woda="#6ad")[k])
for x, y, d in dz:
    w, h = ((7, 3), (3, 7), (4, 3), (3, 4))[d % 4]; ax.add_patch(plt.Rectangle((x, y), w, h, color=("#a54", "#667", "#224")[d // 4]))
for k, n, q in ulice: ax.plot(np.array(q[::2]) / 10, np.array(q[1::2]) / 10, lw=dict(glowna=3, jezdnia=2, kolej=.5, alejka=.4).get(k, 1.3), color=dict(kolej="k", alejka="g", jezdnia="r", glowna="r").get(k, "b"))
ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.set_aspect(1); ax.grid(alpha=.4); ax.set_xticks(range(0, W, 50)); ax.set_yticks(range(0, H, 50)); fig.tight_layout(); fig.savefig(f"{P}/plan1do1.png", dpi=80)
