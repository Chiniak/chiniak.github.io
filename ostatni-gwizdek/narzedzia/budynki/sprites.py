"""Pojedyncze budynki jako sprite'y PNG (alfa + cien) i arkusz zbiorczy.
Uzycie: python3 sprites.py [K]"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
import textures as T
import geometry as G
import buildings as B
import pub
import extra as X
from render import Scene, render, grade, F_CATCHER

K = float(sys.argv[1]) if len(sys.argv) > 1 else 22
OUT = "../wyniki/sprite"
os.makedirs(OUT, exist_ok=True)
ST, SH = B.STYLES, B.SHOPS


def catcher(sc):
    V = np.array(sc.V).reshape(-1, 3)
    x0, y0 = V[:, 0].min() - 2, V[:, 1].min() - 2
    hmax = V[:, 2].max()
    x1, y1 = V[:, 0].max() + hmax * 0.9 + 2, V[:, 1].max() + 4
    G.cap(sc, [(x0, y0 - hmax * 1.4), (x1, y0 - hmax * 1.4), (x1, y1), (x0, y1)], -0.01,
          sc.texture(Image.new("RGB", (4, 4), (255, 255, 255))), 8.0, flags=F_CATCHER)


def k_a(sc, rng):
    B.kamienica(sc, rng, 0, 0, 9, 14, 4, ("s",), "gable", ST[0], "shop", SH[0], firewalls=("e", "w"))


def k_b(sc, rng):
    B.kamienica(sc, rng, 0, 0, 12, 14, 5, ("s",), "mansard", ST[4], "shop2", SH[9], firewalls=("e", "w"), balcony=True)


def k_c(sc, rng):
    B.kamienica(sc, rng, 0, 0, 14, 14, 5, ("s", "e"), "hip", ST[2], "shop2", SH[2], firewalls=("w", "n"),
                turret="se")


def k_d(sc, rng):
    B.kamienica(sc, rng, 0, 0, 8, 13, 3, ("s",), "flat", ST[3], "shop", SH[7], firewalls=("e", "w"))


def k_e(sc, rng):
    B.kamienica(sc, rng, 0, 0, 14, 10, 4, ("e",), "gable", ST[8], "shop", SH[12], firewalls=("n", "s"))


def k_f(sc, rng):
    B.kamienica(sc, rng, 0, 0, 10, 13, 4, ("s",), "hip", ST[5], "gate", SH[1], firewalls=("e", "w"))


def church(sc, rng):
    B.kosciol(sc, rng, 0, 0)


def police(sc, rng):
    B.komenda(sc, rng, 0, 0, 24, 16, 4, "e")
    for i, y in enumerate((2, 5, 11, 14)):
        B.car(sc, rng, 28.5, y, "x", kind="police" if i % 2 == 0 else "car", flip=True)


def hospital(sc, rng):
    B.szpital(sc, rng, 0, 0)
    B.ambulans(sc, rng, 22, 21.5, "x")
    B.ambulans(sc, rng, 12, 27, "x")


def pubb(sc, rng):
    pub.build(sc, rng, 0, 0, with_ground=False)


def stadion(sc, rng):
    X.stadium(sc, rng, 0, 0)


def blok_szary(sc, rng):
    X.blok(sc, rng, 0, 0, L=57.6, floors=11, pastel=None, entrances=4, mural=True)
    X.trzepak(sc, 20, 16)
    for i, x in enumerate((6, 10.5, 30, 44)):
        B.car(sc, rng, x, 19.5, "y")


def blok_pastel(sc, rng):
    X.blok(sc, rng, 0, 0, L=36, floors=5, pastel=1, entrances=3, mural=False)
    X.trzepak(sc, 12, 15)
    B.car(sc, rng, 26, 18, "y")


ITEMS = [("kamienica_dwuspadowa", k_a), ("kamienica_mansardowa_balkony", k_b), ("kamienica_narozna_wiezyczka", k_c),
         ("kamienica_attyka", k_d), ("kamienica_ceglana", k_e), ("kamienica_brama", k_f), ("kosciol_gotycki", church),
         ("komenda_policji", police), ("szpital_miejski", hospital), ("pub_narozny", pubb),
         ("blok_wielka_plyta", blok_szary), ("blok_pastelowy", blok_pastel), ("stadion", stadion)]

LABELS = {"kamienica_dwuspadowa": "Kamienica (dach dwuspadowy)", "kamienica_mansardowa_balkony": "Kamienica mansardowa",
          "kamienica_narozna_wiezyczka": "Kamienica narożna z wieżyczką", "kamienica_attyka": "Kamienica z attyką",
          "kamienica_ceglana": "Kamienica ceglana", "kamienica_brama": "Kamienica z bramą",
          "kosciol_gotycki": "Kościół gotycki", "komenda_policji": "Komenda Policji",
          "szpital_miejski": "Szpital Miejski", "pub_narozny": "Pub narożny",
          "blok_wielka_plyta": "Blok z wielkiej płyty (11 p.)", "blok_pastelowy": "Blok po termomodernizacji",
          "stadion": "Stadion Miejski KS Kogut"}

imgs = []
for i, (name, fn) in enumerate(ITEMS):
    if os.path.exists(f"{OUT}/{name}.png"):
        imgs.append((name, Image.open(f"{OUT}/{name}.png"))); continue
    rng = np.random.default_rng(100 + i)
    sc = Scene()
    fn(sc, rng)
    catcher(sc)
    img = render(sc, K=K, ss=1 if name == 'stadion' else 2, ao_dirs=10, transparent=True, margin=30, verbose=False)
    img = grade(img, sat=0.82, contrast=1.07)
    a = np.asarray(img.getchannel("A"))
    ys, xs = np.nonzero(a > 12)
    img = img.crop((max(xs.min() - 12, 0), max(ys.min() - 12, 0), xs.max() + 12, ys.max() + 12))
    img.save(f"{OUT}/{name}.png")
    imgs.append((name, img))
    print(name, img.size, flush=True)

# arkusz zbiorczy na bialym tle (ta sama skala dla wszystkich)
cols = 4
pad = 30
imgs = [it for it in imgs if it[0] != 'stadion']
rows = [imgs[i:i + cols] for i in range(0, len(imgs), cols)]
widths = [sum(im.size[0] for _, im in r) + pad * (len(r) + 1) for r in rows]
heights = [max(im.size[1] for _, im in r) + 50 for r in rows]
W, H = max(widths), sum(heights) + pad * 2
sheet = Image.new("RGBA", (W, H), (255, 255, 255, 255))
d = ImageDraw.Draw(sheet)
f = T.font(T.FONT_B, 22)
y = pad
for r, rh in zip(rows, heights):
    x = pad
    for name, im in r:
        sheet.alpha_composite(im, (x, y + rh - 50 - im.size[1]))
        d.text((x + im.size[0] / 2, y + rh - 22), LABELS[name], font=f, fill=(40, 40, 40), anchor="mm")
        x += im.size[0] + pad
    y += rh
sheet.convert("RGB").save("../wyniki/arkusz_budynkow.png")
print("arkusz", sheet.size)
