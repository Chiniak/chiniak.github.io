"""Nawierzchnie miasta z lat 90. (kafle bez szwow, 2 px tekstury = 1 px swiata gry, 10 px swiata = 1 m):
asfalt, bruk (kostka w rzedach), kocie lby, trylinka, plyty drogowe, trawa, klepisko, tluczen.
Wkleja do stalej ULICE w index.html. Uzycie: python3 nawierzchnie.py"""
import os, re, io, base64
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from PIL import Image
R = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(1993)


def szum(n, s, k=1.0):
    a = gaussian_filter(rng.standard_normal((n, n)), s, mode="wrap"); return k * a / a.std()


def swiatlo(h, k):      # cieniowanie mapy wysokosci, swiatlo z polnocnego zachodu
    return 1 + k * ((np.roll(h, 1, 0) - np.roll(h, -1, 0)) * -1 + (np.roll(h, 1, 1) - np.roll(h, -1, 1)) * -1) / 2


def kamienie(pkt, n, spoina, ton):   # komorki Woronoja: wysokosc kopulki + ton kamienia
    y, x = np.mgrid[0:n, 0:n] + .5
    d, i = cKDTree(pkt % n, boxsize=n).query(np.c_[x.ravel(), y.ravel()], k=2)
    e = (d[:, 1] - d[:, 0]).reshape(n, n); i = i[:, 0].reshape(n, n)
    t = 1 + ton * rng.standard_normal(len(pkt)); w = np.clip(e / spoina, 0, 1)
    return w, t[i], i


def kolor(j, baza, w=None, fuga=(20, 20, 21)):
    c = j[..., None] * np.array(baza, float)
    return c if w is None else c * w[..., None] + np.array(fuga, float) * (1 - w[..., None])


def asfalt():
    n = 512; j = 1 + szum(n, 40, .05) + szum(n, 9, .035) + szum(n, .7, .07)
    zw = rng.random((n, n)); j[zw > .985] *= 1.35; j[zw < .02] *= .7
    return kolor(j, (62, 64, 69))


def bruk():             # kostka granitowa ok. 13x10 px tekstury, rzedy w poprzek ulicy (kolumny tekstury)
    n = 320; y, x = np.mgrid[0:n, 0:n] + .5
    x = (x + szum(n, 16, 1.2)) % n; k = (x // 10).astype(int) % 32; of = rng.uniform(0, 12.8, 32)
    y = (y + of[k] + szum(n, 7, .7)) % n; m = (y // 12.8).astype(int) % 25
    sz = rng.normal(0, .5, (32, 25))[k, m]
    d = np.minimum(np.minimum(x % 10, 10 - x % 10), np.minimum(y % 12.8, 12.8 - y % 12.8)) + sz * .5
    w = np.clip((d - .5) / 2, 0, 1); t = (1 + .13 * rng.standard_normal((32, 25)))[k, m]
    h = gaussian_filter(np.sqrt(w), .8, mode="wrap")
    return kolor(t * swiatlo(h, .9) * (1 + szum(n, 30, .08) + szum(n, .6, .04)), (86, 84, 85), np.clip(w * 1.3, 0, 1), (24, 23, 22))


def kocie():
    n = 384; m = 24; P = (np.stack(np.meshgrid(np.arange(m), np.arange(m)), -1).reshape(-1, 2) + .5) * n / m
    P = P + rng.uniform(-5, 5, P.shape)
    w, t, i = kamienie(P, n, 7, .17)
    h = gaussian_filter(np.sqrt(w), 1.3, mode="wrap") * 1.7
    bar = rng.normal(0, 5, (len(P), 1)) * np.array([[1, .2, -.9]])
    return kolor(t * swiatlo(h, 1.0) * (1 + szum(n, 26, .08)), (88, 83, 76), np.clip(w * 1.6, 0, 1), (27, 25, 22)) + bar[i] * w[..., None]


def trylinka():
    a = 18; b = a * np.sqrt(3) / 2; nx, ny = 18, 20; n = nx * a; P = []
    for k in range(ny):
        for m in range(nx): P.append(((m + (k % 2) / 2) * a, (k + .5) * n / ny))
    w, t, i = kamienie(np.array(P), n, 2.6, .09)
    brak = rng.random(len(P)) < .03; t = np.where(brak[i], t * .6, t)
    h = gaussian_filter(w, .7, mode="wrap")
    return kolor(t * swiatlo(h, .5) * (1 + szum(n, 30, .08) + szum(n, .6, .05)), (91, 90, 87), w)


def plyty():            # plyty drogowe 3 x 1,5 m, fugi zalane asfaltem, obtluczone narozniki
    n = 480; y, x = np.mgrid[0:n, 0:n]; kw, kh = 60, 30
    r = y // kh; xx = (x + (r % 2) * 30) % n; c = xx // kw
    dx = np.minimum(xx % kw, kw - xx % kw); dy = np.minimum(y % kh, kh - y % kh)
    t = 1 + .08 * rng.standard_normal((n // kh, n // kw)); d = np.minimum(dx, dy) + szum(n, 2, .7)
    nar = dx + dy + szum(n, 1.5, 1.0) + 9 * (rng.random((n // kh, n // kw))[r, c] > .3)
    w = np.clip(d / 2.2, 0, 1) * np.clip((nar - 5) / 3, .15, 1)
    j = t[r, c] * (1 + szum(n, 22, .07) + szum(n, 5, .04) + szum(n, .6, .05))
    pek = np.abs(szum(n, 14)) < .022; j[pek & (t[r, c] > 1.03)] *= .55
    return kolor(j, (92, 91, 88), w, (21, 21, 23))


def trawa():
    n = 512; g = 1 + szum(n, 34, .13) + szum(n, 8, .09) + szum(n, (1.4, .6), .17)
    c = kolor(g, (41, 52, 31)); z = np.clip(szum(n, 17) - 1.15, 0, 1)[..., None]
    return c * (1 - z * .8) + kolor(1 + szum(n, .7, .1), (62, 53, 41)) * z * .8


def ziemia():
    n = 384; j = 1 + szum(n, 28, .1) + szum(n, 7, .07) + szum(n, .7, .09)
    c = kolor(j, (64, 56, 46)); zw = rng.random((n, n)); c[zw > .992] *= 1.5
    t = np.clip(szum(n, 11) - 1.2, 0, 1)[..., None]; return c * (1 - t * .6) + np.array((38, 47, 29)) * t * .6


def tluczen():
    n = 256; P = rng.uniform(0, n, (2600, 2)); w, t, i = kamienie(P, n, 2.5, .25)
    return kolor(t * swiatlo(gaussian_filter(w, .6, mode="wrap"), .8), (74, 67, 60), w, (22, 20, 18))


if __name__ == "__main__":
    P = os.path.join(R, "..", "..", "index.html"); t = open(P, encoding="utf8").read()
    m = re.search(r"const ULICE=\{(.*?)\};\n", t); cz = [c for c in re.findall(r'"\w+":"[^"]*"', m[1]) if c.startswith('"chodnik"')]
    for f, q in ((asfalt, 74), (bruk, 72), (kocie, 72), (trylinka, 72), (plyty, 74), (trawa, 62), (ziemia, 66), (tluczen, 62)):
        im = Image.fromarray(np.clip(f(), 0, 255).astype(np.uint8)); b = io.BytesIO(); im.save(b, "WEBP", quality=q, method=6)
        open(os.path.join(R, "..", "grafiki", "asfalt", f"gra_{f.__name__}.webp"), "wb").write(b.getvalue())
        cz.append(f'"{f.__name__}":"data:image/webp;base64,{base64.b64encode(b.getvalue()).decode()}"'); print(f.__name__, im.size, len(b.getvalue()) // 1024, "KB")
    t = t[:m.start()] + "const ULICE={" + ",".join(cz) + "};\n" + t[m.end():]
    open(P, "w", encoding="utf8").write(t)
