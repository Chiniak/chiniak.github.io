"""Dzielnica miasta (inspiracja: polska starowka). Uzycie: python3 miasto.py [seed] [K]"""
import sys
import numpy as np
from PIL import Image, ImageDraw
import textures as T
import geometry as G
import buildings as B
import pub
from render import Scene, render, grade, F_DOUBLE

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 11
K = float(sys.argv[2]) if len(sys.argv) > 2 else 12
rng = np.random.default_rng(SEED)
sc = Scene()
S = B.solid

# ------------------------------------------------------------------ nawierzchnie
asph = sc.texture(T.asphalt(rng), wrap=True)
asph2 = sc.texture(T.asphalt(rng, base=(64, 64, 68)), wrap=True)
slab = sc.texture(T.slabs(rng, base=(150, 147, 140)), wrap=True)
cob = sc.texture(T.cobbles(rng, base=(132, 116, 108)), wrap=True)
cob2 = sc.texture(T.cobbles(rng, base=(110, 108, 106), stone=0.16), wrap=True)
grs = sc.texture(T.grass(rng), wrap=True)
dirt_img = T.grass(rng)
dirt_a = np.asarray(dirt_img).astype(np.float32) * 0.5 + np.array([120, 105, 80]) * 0.5
dirt = sc.texture(Image.fromarray(dirt_a.astype(np.uint8)), wrap=True)
curb = sc.texture(T.weather(Image.new("RGB", (64, 32), (170, 166, 158)), rng, dirt=0, streaks=False), wrap=True)


def ground_box(x0, y0, x1, y1, top, h=0.15, tile=4.0):
    G.box(sc, x0, y0, 0.0, x1, y1, h, {"n": curb, "e": curb, "s": curb, "w": curb, "t": top}, tile=tile)


def flat(x0, y0, x1, y1, tex, z=0.0, tile=8.0):
    G.cap(sc, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, tex, tile)


# jezdnie
flat(0, 48, 104, 60, asph)
flat(37.5, 0, 45.5, 48, asph)
flat(37.5, 60, 45.5, 104, asph)
# chodniki
for (a, b) in ((0, 37.5), (45.5, 104)):
    ground_box(a, 44.5, b, 48, slab)
    ground_box(a, 60, b, 63.5, slab)
for (a, b) in ((0, 44.5), (63.5, 104)):
    ground_box(34, a, 37.5, b, slab)
    ground_box(45.5, a, 49, b, slab)
# kwartaly
ground_box(0, 0, 34, 44.5, dirt)
ground_box(49, 0, 104, 44.5, cob, tile=4.0)
ground_box(0, 63.5, 34, 104, asph2, tile=8.0)
ground_box(49, 63.5, 104, 104, asph2, tile=8.0)
# rynek: pasy z granitowych plyt
for x in range(53, 104, 12):
    flat(x, 0.1, x + 0.8, 44.4, cob2, z=0.152, tile=2.0)
flat(49.1, 37.5, 103.9, 38.3, cob2, z=0.152, tile=2.0)
# trawniki
flat(49.2, 63.7, 103.8, 67.6, grs, z=0.152, tile=6.0)
flat(54, 99, 79.5, 103.8, grs, z=0.152, tile=6.0)
flat(0.2, 95, 33.8, 103.8, grs, z=0.152, tile=6.0)
flat(2, 2, 18, 28, grs, z=0.152, tile=6.0)

# ------------------------------------------------------------------ oznakowanie poziome, torowisko
white = S(sc, (215, 212, 200))
rail = S(sc, (120, 118, 112))
bed = sc.texture(T.cobbles(rng, base=(95, 92, 90), stone=0.25), wrap=True)
flat(0, 51.7, 104, 56.4, bed, z=0.004, tile=4.0)
for yr in (52.3, 53.735, 54.4, 55.835):
    flat(0, yr - 0.05, 104, yr + 0.05, rail, z=0.01, tile=1.0)
for x in np.arange(0, 104, 6):
    if 36 < x < 46:
        continue
    flat(x, 49.0 + 1.6, x + 3, 49.0 + 1.72, white, z=0.008, tile=1.0)
    flat(x, 57.4, x + 3, 57.52, white, z=0.008, tile=1.0)
for y in list(np.arange(0, 42, 6)) + list(np.arange(66, 104, 6)):
    flat(41.44, y, 41.56, y + 3, white, z=0.008, tile=1.0)
# przejscia dla pieszych (zebry)
for (x0, x1) in ((29.0, 33.0), (50.0, 54.0)):
    for y in np.arange(48.4, 59.8, 1.0):
        flat(x0, y, x1, y + 0.5, white, z=0.009, tile=1.0)
for (y0, y1) in ((40.0, 44.0), (64.0, 68.0)):
    for x in np.arange(37.9, 45.3, 1.0):
        flat(x, y0, x + 0.5, y1, white, z=0.009, tile=1.0)
# linie parkingu komendy
for x in np.arange(3, 31, 2.8):
    flat(x, 65.0, x + 0.1, 70.0, white, z=0.16, tile=1.0)
# kratki sciekowe
grate = S(sc, (40, 40, 40))
for x in np.arange(8, 104, 16):
    flat(x, 48.1, x + 0.6, 48.4, grate, z=0.007, tile=1.0)
    flat(x, 59.6, x + 0.6, 59.9, grate, z=0.007, tile=1.0)

# ------------------------------------------------------------------ budynki
ST = B.STYLES
SH = B.SHOPS
# pierzeja poludniowa kwartalu NW (fronty na poludnie)
B.kamienica(sc, rng, 0, 31, 7.5, 44.5, 4, ("s",), "gable", ST[0], "shop", SH[0], firewalls=("e",))
B.kamienica(sc, rng, 7.5, 31, 15, 44.5, 5, ("s",), "mansard", ST[2], "shop2", SH[3])
B.kamienica(sc, rng, 15, 31, 22, 44.5, 3, ("s",), "flat", ST[3], "shop", SH[7])
pub.build(sc, rng, ox=22, oy=34.5, with_ground=False)
# pierzeja wschodnia (fronty na wschod, na ulice poprzeczna)
B.kamienica(sc, rng, 20, 21, 34, 34.5, 5, ("e",), "gable", ST[4], "shop", SH[1], firewalls=("n",))
B.kamienica(sc, rng, 20, 10, 34, 21, 4, ("e",), "hip", ST[8], "shop2", SH[5], firewalls=("n", "s"))
B.kamienica(sc, rng, 20, 0, 34, 10, 5, ("e",), "mansard", ST[6], "gate", SH[2], firewalls=("s",))
# oficyna w podworzu
B.kamienica(sc, rng, 0, 0, 9, 22, 4, ("e",), "gable", ST[7], "plain", firewalls=("n",), awning=False)
# garaze blaszaki w podworzu
garage = Image.new("RGB", (240, 100), (120, 125, 120))
gd = ImageDraw.Draw(garage)
for i in range(4):
    gd.rectangle([i * 60 + 4, 10, i * 60 + 56, 100], fill=T.jitter((110, 115, 110), rng, 25))
    for yy in range(14, 100, 6):
        gd.line([(i * 60 + 4, yy), (i * 60 + 56, yy)], fill=(90, 95, 90))
T.graffiti(gd, (4, 20, 236, 95), rng, n=4)
gt = sc.texture(T.weather(garage, rng, dirt=0.3))
G.box(sc, 10, 2, 0, 18, 6, 2.5, {"s": gt, "e": gt, "n": gt, "w": gt, "t": S(sc, (90, 92, 95))})

# rynek: pierzeja polnocna
xs = [49, 56.5, 64, 71, 79.5, 87, 95.5, 104]
floors = [4, 5, 3, 4, 5, 4, 4]
roofs = ["gable", "flat", "gable", "mansard", "gable", "hip", "gable"]
for i in range(7):
    fw = ("w", "e") if 0 < i < 6 else (("e",) if i == 0 else ("w",))
    B.kamienica(sc, rng, xs[i], 0, xs[i + 1], 13, floors[i], ("s",), roofs[i], ST[(i * 5 + 1) % len(ST)],
                ["shop", "shop2", "shop"][i % 3], SH[(i * 3 + 4) % len(SH)], firewalls=fw,
                turret="se" if i == 6 else None)
B.kosciol(sc, rng, 60, 22)
B.kiosk(sc, rng, 52, 39.5)
for x in (54, 72, 90):
    B.bench(sc, x, 42.5)
tt = B.trees(sc, rng, 4)
for x in (52, 102):
    for y in (18, 28):
        B.tree(sc, rng, tt, x, y)
for x in (64, 78, 92):
    B.tree(sc, rng, tt, x, 41.5, 0.9)

# kwartal SW: komenda policji + parking
B.komenda(sc, rng, 4, 76, 30, 94, floors=4, front="e")
for i, x in enumerate(np.arange(4.4, 31, 2.8)):
    if i % 3 == 2:
        continue
    B.car(sc, rng, x, 67.6, axis="y", kind="police" if i % 2 == 0 else "car", flip=True)
for x in (6, 16, 26):
    B.tree(sc, rng, tt, x, 99)

# kwartal SE: szpital
B.szpital(sc, rng, 54, 68)
B.ambulans(sc, rng, 76, 89.5, axis="x")
B.ambulans(sc, rng, 64, 95, axis="x")
for x in (57, 60.5):
    B.car(sc, rng, x, 89, axis="y")
for x in (58, 70, 84, 98):
    B.tree(sc, rng, tt, x, 65.5)
for x in (58, 66, 74):
    B.tree(sc, rng, tt, x, 101.5, 0.8)

# ------------------------------------------------------------------ ulica: tramwaj, auta, latarnie, drzewa
B.tram(sc, rng, 58, 53.0)
B.car(sc, rng, 14, 50.3, "x", flip=True)
B.car(sc, rng, 23, 50.3, "x", flip=True)
B.car(sc, rng, 88, 57.7, "x")
B.car(sc, rng, 66, 57.7, "x")
B.car(sc, rng, 8, 57.7, "x", kind="police")
B.car(sc, rng, 39.5, 20, "y")
B.car(sc, rng, 43.5, 80, "y", flip=True)
B.car(sc, rng, 39.5, 88, "y")
for x in (6, 24, 58, 76, 94):
    B.lamp(sc, x, 47.4, 0, 1)
    B.lamp(sc, x + 9, 60.6, 0, -1)
for y in (8, 26, 72, 90):
    B.lamp(sc, 46.1, y, -1, 0)
for x in (10, 20, 30):
    B.tree(sc, rng, tt, x, 61.8)
for x in (60, 70, 82, 100):
    B.tree(sc, rng, tt, x, 46.4, 0.9)
for (x, y) in ((36.5, 62.5), (46.5, 46.0), (55, 61.5), (12, 46.2)):
    B.bin_(sc, x, y)

print("trojkatow:", len(sc.V), "tekstur:", len(sc.tex))
img = render(sc, K=K, ss=2, ao_dirs=10, margin=20)
img = grade(img, sat=0.82, contrast=1.07)
out = f"miasto_{SEED}.png"
img.convert("RGB").save(out)
print("zapisano", out, img.size)
