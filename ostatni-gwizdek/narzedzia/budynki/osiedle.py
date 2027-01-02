"""Druga mapa: stadion KS Kogut + osiedle z wielkiej plyty. Uzycie: python3 osiedle.py [seed] [K]"""
import sys
import numpy as np
from PIL import Image
import textures as T
import geometry as G
import buildings as B
import extra as X
from render import Scene, render, grade

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 21
K = float(sys.argv[2]) if len(sys.argv) > 2 else 10
rng = np.random.default_rng(SEED)
sc = Scene()
S = B.solid

asph = sc.texture(T.asphalt(rng), wrap=True)
asph2 = sc.texture(T.asphalt(rng, base=(64, 64, 68)), wrap=True)
slab = sc.texture(T.slabs(rng, base=(150, 147, 140)), wrap=True)
grs = sc.texture(T.grass(rng), wrap=True)
curb = sc.texture(T.weather(Image.new("RGB", (64, 32), (170, 166, 158)), rng, dirt=0, streaks=False), wrap=True)
sand = sc.texture(T.weather(Image.new("RGB", (64, 64), (205, 185, 140)), rng, dirt=0, streaks=False, grain=0.08), wrap=True)
white = S(sc, (215, 212, 200))


def gbox(x0, y0, x1, y1, top, tile=4.0):
    G.box(sc, x0, y0, 0.0, x1, y1, 0.15, {"n": curb, "e": curb, "s": curb, "w": curb, "t": top}, tile=tile)


def flat(x0, y0, x1, y1, tex, z=0.0, tile=8.0):
    G.cap(sc, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, tex, tile)


# stadion (plac 120x92 + 4 m)
TWx, TWy = X.stadium(sc, rng, 4, 4)
# ulica wzdluz x pod stadionem
flat(0, 104, 128, 114, asph)
gbox(0, 100, 128, 104, slab)
gbox(0, 114, 128, 118, slab)
for x in np.arange(0, 128, 6):
    flat(x, 108.94, x + 3, 109.06, white, z=0.008, tile=1.0)
for x in np.arange(56, 60.5, 1.0):
    flat(x, 104.3, x + 0.5, 113.7, white, z=0.009, tile=1.0)
# osiedle
gbox(0, 118, 128, 176, grs, tile=6.0)
flat(0, 136, 128, 142, asph2, z=0.152)  # osiedlowa uliczka / parking
for x in np.arange(2, 126, 2.7):
    flat(x, 136.2, x + 0.08, 138.6, white, z=0.16, tile=1.0)
flat(40, 145, 52, 157, sand, z=0.153, tile=4.0)  # piaskownica / plac zabaw
for (x0, y0, x1, y1) in ((10, 134, 12, 136), (60, 134, 62, 136), (95, 134, 97, 136), (24, 142, 26, 162)):
    flat(x0, y0, x1, y1, slab, z=0.153, tile=4.0)

X.blok(sc, rng, 4, 121, L=57.6, floors=11, pastel=None, entrances=4, mural=True)
X.blok(sc, rng, 70, 121, L=50.4, floors=5, pastel=1, entrances=3, mural=False)
X.blok(sc, rng, 4, 160, L=36, floors=5, pastel=3, entrances=3, mural=False)
X.garaze(sc, rng, 60, 162, n=10)
for (x, y) in ((30, 146), (34, 146), (100, 148)):
    X.trzepak(sc, x, y)
# hustawka + zjezdzalnia (proste bryly)
iron = S(sc, (180, 60, 50))
for yy in (147, 150):
    G.box(sc, 43, yy, 0.15, 43.1, yy + 0.1, 2.4, iron)
G.box(sc, 43, 147, 2.3, 43.1, 150.1, 2.4, iron)
G.box(sc, 47, 151, 0.15, 49, 152.5, 1.6, S(sc, (60, 120, 190)))
# auta na parkingu osiedlowym
for i, x in enumerate(np.arange(3.3, 124, 2.7)):
    if rng.random() < 0.55:
        B.car(sc, rng, x, 138.4, "y", flip=bool(i % 2))
# auta na ulicy, autobus kibicow? (tramwaj)
for (x, y, f) in ((20, 106.5, True), (75, 106.5, True), (40, 111.5, False), (110, 111.5, False)):
    B.car(sc, rng, x, y, "x", flip=f)
B.car(sc, rng, 92, 106.5, "x", kind="police", flip=True)
B.car(sc, rng, 98, 106.5, "x", kind="police", flip=True)
tt = B.trees(sc, rng, 4)
for x in np.arange(8, 128, 14):
    B.tree(sc, rng, tt, x, 116.3, 0.9)
for (x, y) in ((66, 128), (66, 150), (124, 150), (56, 168), (100, 172), (2, 150), (14, 150), (112, 160)):
    B.tree(sc, rng, tt, x, y)
for x in (10, 40, 70, 100):
    B.lamp(sc, x, 102.4, 0, 1)
for (x, y) in ((30, 116.5), (90, 116.5), (60, 101.5)):
    B.bin_(sc, x, y)
B.kiosk(sc, rng, 112, 100.5)

print("trojkatow:", len(sc.V))
img = render(sc, K=K, ss=2, ao_dirs=10, margin=20)
img = grade(img, sat=0.82, contrast=1.07)
img.convert("RGB").save(f"osiedle_{SEED}.png")
print("ok", img.size)
