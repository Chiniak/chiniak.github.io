"""Detale blokow z wielkiej plyty: balkony, wejscia do klatek (daszek, schody, drzwi), anteny i kominki.
Uklad jak w extra.blok: front na poludnie (+y), y1 = lico sciany frontowej, metry."""
import numpy as np
from PIL import Image, ImageDraw
import textures as T
from textures import shade, jitter
import geometry as G
from buildings import solid
from render import F_DOUBLE, F_EMISSIVE, F_CAMERA_ONLY

Q = 48            # piksele tekstury na metr
FH = 2.8          # wysokosc kondygnacji
SLAB = 0.14       # grubosc plyty balkonu
BW, BD = 3.1, 1.2 # szerokosc i wysieg balkonu
RH = 1.05         # wysokosc balustrady
LAND = 0.45       # poziom podestu przed klatka
CONC = (158, 157, 151)
STEEL = (92, 95, 98)


def px(v):
    return max(1, int(round(v * Q)))


def _night():
    return bool(T.NIGHT)


def _rust(d, x, y, rng, n=3, length=0.35):
    for k in range(n):
        d.line([(x + k, y), (x + k, y + px(rng.uniform(0.3, 1) * length))], fill=(112, 74, 50))


# ------------------------------------------------------------------ tekstury balkonu

def parapet_tex(w, c, rng, kind):
    """Wypelnienie balustrady miedzy slupkami: blacha falista, plyty albo prety (alfa)."""
    W, H = px(w), px(RH - 0.14)
    if kind == "prety":
        img = Image.new("RGBA", (W, H), c + (0,)); d = ImageDraw.Draw(img)
        for x in np.arange(0, W, 0.13 * Q):
            d.rectangle([x, 0, x + 1, H], fill=c + (255,))
        for y in (0, H - 3):
            d.rectangle([0, y, W, y + 2], fill=c + (255,))
        return img
    img = Image.new("RGB", (W, H), c); d = ImageDraw.Draw(img)
    if kind == "blacha":
        for x in np.arange(0, W, 0.16 * Q):
            d.rectangle([x, 0, x + 1, H], fill=shade(c, 1.22))
            d.rectangle([x + 4, 0, x + 6, H], fill=shade(c, 0.72))
    else:  # plyty
        n = max(1, round(w / 0.78))
        for k in range(n):
            a, b = W * k / n, W * (k + 1) / n
            d.rectangle([a + 1, 1, b - 2, H - 2], fill=shade(c, rng.uniform(0.92, 1.08)))
            d.line([(a, 0), (a, H)], fill=shade(c, 0.5), width=2)
            for yy in (5, H - 6):
                d.point([(a + 5, yy), (b - 6, yy)], fill=shade(c, 0.45))
    for _ in range(int(w * 1.3)):
        _rust(d, rng.integers(0, W), 0, rng, n=int(rng.integers(1, 3)))
    d.rectangle([0, H - 3, W, H], fill=shade(c, 0.6))
    return T.weather(img, rng, dirt=0.22, streaks=True)


def slab_tex(w, rng):
    img = Image.new("RGB", (px(w), px(SLAB) + 2), CONC); d = ImageDraw.Draw(img)
    for _ in range(int(w * 2)):
        x = rng.integers(0, img.width)
        d.line([(x, 0), (x, img.height)], fill=(118, 104, 90), width=int(rng.integers(1, 4)))
    return img


def glazing_tex(w, h, rng, frame, n, curtain):
    W, H = px(w), px(h)
    img = Image.new("RGB", (W, H), frame); d = ImageDraw.Draw(img)
    lit = _night() and curtain is not None
    for k in range(n):
        a, b = W * k / n + 2, W * (k + 1) / n - 3
        T.glass(d, (a, 3, b, H - 4), rng, lit, None)
        if curtain:
            d.rectangle([a, 3, b, H * 0.55], fill=curtain)
            for x in np.arange(a + 3, b, 5):
                d.line([(x, 3), (x, H * 0.55)], fill=shade(curtain, 0.84))
    for k in range(n + 1):
        x = W * k / n
        d.rectangle([x - 2, 0, x + 1, H], fill=frame)
    d.rectangle([0, H * 0.27, W, H * 0.27 + 2], fill=frame)  # lufciki
    d.rectangle([0, H - 4, W, H], fill=shade(frame, 0.7))
    return img


def cloth_tex(kind, c):
    img = Image.new("RGBA", (24, 32), c + (0,)); d = ImageDraw.Draw(img); f = c + (255,); s = shade(c, 0.8) + (255,)
    if kind == "koszulka":
        d.polygon([(6, 0), (18, 0), (23, 8), (19, 11), (18, 9), (18, 31), (6, 31), (6, 9), (5, 11), (0, 8)], fill=f)
        d.line([(14, 8), (14, 31)], fill=s)
    elif kind == "spodnie":
        d.polygon([(5, 0), (19, 0), (21, 31), (14, 31), (12, 10), (10, 31), (3, 31)], fill=f)
    else:
        d.rectangle([0, 0, 23, 29], fill=f)
        for x in (7, 15):
            d.line([(x, 2), (x, 29)], fill=s)
        d.rectangle([0, 23, 23, 25], fill=s)
    return img


def carpet_tex(c):
    img = Image.new("RGB", (48, 40), c); d = ImageDraw.Draw(img); e = (196, 172, 118)
    d.rectangle([3, 3, 44, 36], outline=e, width=2)
    d.polygon([(24, 8), (38, 20), (24, 32), (10, 20)], fill=shade(c, 0.55), outline=e)
    d.rectangle([0, 37, 47, 39], fill=(214, 204, 180))
    return img


def flowers_tex(rng):
    img = Image.new("RGBA", (48, 16), (58, 96, 44, 0)); d = ImageDraw.Draw(img)
    for _ in range(60):
        x, y = rng.integers(0, 48), rng.integers(3, 16)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=tuple(int(v) for v in jitter((58, 96, 44), rng, 14)) + (255,))
    c = [(206, 44, 52), (226, 96, 140), (236, 232, 224)][rng.integers(0, 3)]
    for _ in range(14):
        x, y = rng.integers(2, 46), rng.integers(2, 12)
        d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=c + (255,))
    return img


# ------------------------------------------------------------------ balkon

def satellite(sc, x, y, z):
    """Czasza na wysiegniku za balustrada, zwrocona na poludnie i lekko w gore."""
    st = solid(sc, STEEL); wh = solid(sc, (206, 207, 204)); bk = solid(sc, (128, 130, 130))
    n = np.array([-0.30, 0.86, 0.42]); n /= np.linalg.norm(n)
    u = np.cross([0, 0, 1.0], n); u /= np.linalg.norm(u); v = np.cross(n, u)
    c = np.array([x, y, z]); r = 0.36
    G.box(sc, x - 0.025, y - 0.28, z - 0.42, x + 0.025, y - 0.23, z + 0.02, st)
    G.box(sc, x - 0.025, y - 0.28, z - 0.03, x + 0.025, y - 0.03, z + 0.02, st)
    a = np.linspace(0, 2 * np.pi, 17)[:-1]
    rim = [c + u * np.cos(t) * r + v * np.sin(t) * r + n * 0.07 for t in a]
    for i in range(16):  # wklesla czasza: srodek cofniety wzgledem obrzeza
        p, q = rim[i], rim[(i + 1) % 16]
        sc.tri(c, p, q, (0, 0), (1, 0), (1, 1), wh, 0, np.cross(p - c, q - c) * np.sign(np.cross(p - c, q - c) @ n))
        sc.tri(c - n * .01, p, q, (0, 0), (1, 0), (1, 1), bk, F_CAMERA_ONLY, -n)
    f = c + n * 0.42 - v * 0.08
    sc.quad(c - v * r * 0.9 + n * 0.06 - u * 0.012, u * 0.024, f - (c - v * r * 0.9 + n * 0.06), st, flags=F_DOUBLE)
    G.box(sc, f[0] - 0.05, f[1] - 0.05, f[2] - 0.05, f[0] + 0.05, f[1] + 0.05, f[2] + 0.05, solid(sc, (60, 62, 64)))


def railing(sc, xa, xb, y1, zb, c, rng, kind):
    """Slupki, pochwyt i wypelnienie z przeswitem nad plyta (bez nakladania sie plaszczyzn)."""
    st = solid(sc, shade(c, 0.62) if kind != "prety" else c); hand = solid(sc, (186, 186, 180) if kind != "prety" else shade(c, 1.15))
    key = ("par", kind, c, int(rng.integers(0, 4)))
    ft = sc.texture(parapet_tex(xb - xa - 0.1, c, rng, kind), key=key)
    sd = sc.texture(parapet_tex(BD - 0.1, c, rng, kind), key=key + ("bok",))
    yf = y1 + BD - 0.06; z0, z1 = zb + 0.10, zb + RH - 0.04
    fl = F_DOUBLE if kind == "prety" else 0
    if kind == "prety":
        sc.quad((xa + 0.05, yf, z0), (xb - xa - 0.1, 0, 0), (0, 0, z1 - z0), ft, flags=fl)
        for x in (xa + 0.04, xb - 0.04):
            sc.quad((x, yf, z0), (0, -(BD - 0.1), 0), (0, 0, z1 - z0), sd, flags=fl)
    else:
        G.box(sc, xa + 0.05, yf - 0.02, z0, xb - 0.05, yf + 0.02, z1, {"s": ft, "n": ft})
        for x in (xa + 0.04, xb - 0.04):
            G.box(sc, x - 0.02, y1, z0, x + 0.02, yf - 0.02, z1, {"e": sd, "w": sd})
    for x in np.linspace(xa + 0.03, xb - 0.03, 5):
        G.box(sc, x - 0.025, yf - 0.05, zb, x + 0.025, yf + 0.045, z1, st)
    G.box(sc, xa - 0.01, yf - 0.05, z1, xb + 0.01, yf + 0.06, zb + RH + 0.01, hand)
    for x in (xa + 0.03, xb - 0.03):
        G.box(sc, x - 0.04, y1, z1, x + 0.04, yf - 0.05, zb + RH + 0.01, hand)


def balkon(sc, rng, cx, y1, zb, c, kind="blacha", top=False):
    xa, xb = cx - BW / 2, cx + BW / 2
    stx = sc.texture(slab_tex(BW, rng), key=("bslab", int(rng.integers(0, 3))))
    flo = solid(sc, (128, 122, 114))
    G.box(sc, xa, y1, zb - SLAB, xb, y1 + BD, zb, {"s": stx, "e": stx, "w": stx, "t": flo})
    railing(sc, xa, xb, y1, zb, c, rng, kind)
    yf = y1 + BD - 0.06
    if kind != "prety" and rng.random() < 0.17:  # zabudowa ponad balustrada, samoróbka z lat 90.
        fr = [(206, 204, 194), (122, 82, 52), (150, 154, 154)][rng.integers(0, 3)]
        cu = [(212, 204, 180), (196, 178, 160), None][rng.integers(0, 3)]
        z0, z1 = zb + RH + 0.01, zb + FH - SLAB
        G.box(sc, xa + 0.03, y1, z0, xb - 0.03, yf + 0.03, z1,
              {"s": sc.texture(glazing_tex(BW - .06, z1 - z0, rng, fr, 4, cu)),
               "e": sc.texture(glazing_tex(BD - .06, z1 - z0, rng, fr, 2, cu)), "w": solid(sc, fr)})
        if top:  # ostatnie pietro nie ma nad soba plyty: daszek z blachy
            G.box(sc, xa - 0.05, y1, z1, xb + 0.05, y1 + BD + 0.1, z1 + 0.06, solid(sc, (124, 128, 130)))
        return
    r = rng.random()
    if r < 0.24:  # pranie na sznurkach tuz za balustrada
        wire = solid(sc, (150, 152, 152)); yl, zl = y1 + 0.98, zb + 1.86
        for x in (xa + 0.06, xb - 0.06):
            G.box(sc, x - 0.02, yl - 0.02, zb + RH, x + 0.02, yl + 0.02, zl + 0.03, solid(sc, STEEL))
        G.box(sc, xa + 0.06, yl - 0.012, zl - 0.012, xb - 0.06, yl + 0.012, zl + 0.012, wire)
        x = xa + 0.22
        while x < xb - 0.6:
            col = [(176, 62, 58), (226, 226, 220), (70, 92, 144), (206, 178, 84), (122, 150, 170), (52, 56, 66)][rng.integers(0, 6)]
            k = ("koszulka", "spodnie", "recznik")[rng.integers(0, 3)]
            w, h = {"koszulka": (0.5, 0.62), "spodnie": (0.42, 0.85), "recznik": (0.5, 0.66)}[k]
            sc.quad((x, yl + 0.015, zl - h), (w, 0, 0), (0, 0, h), sc.texture(cloth_tex(k, col), key=(k, col)), flags=F_DOUBLE)
            x += w + rng.uniform(0.05, 0.3)
    elif r < 0.34:  # dywan przewieszony przez balustrade
        col = [(134, 44, 42), (104, 62, 40), (52, 74, 62)][rng.integers(0, 3)]
        x = xa + rng.uniform(0.3, 1.5); ct = sc.texture(carpet_tex(col), key=("dywan", col)); z = zb + RH
        G.box(sc, x, yf - 0.09, z - 0.72, x + 1.1, yf + 0.085, z + 0.035, {"s": ct, "e": solid(sc, shade(col, .7)), "w": solid(sc, shade(col, .7)), "t": solid(sc, col)})
    elif r < 0.56:  # skrzynki z kwiatami
        for x in (xa + 0.35, xa + 1.65):
            G.box(sc, x, yf + 0.06, zb + 0.82, x + 1.05, yf + 0.24, zb + 1.0, solid(sc, (118, 74, 52)))
            sc.quad((x - 0.03, yf + 0.16, zb + 0.96), (1.1, 0, 0), (0, 0, 0.34), sc.texture(flowers_tex(rng)), flags=F_DOUBLE)
    if rng.random() < 0.3:  # szafka / graty pod sciana
        col = [(112, 84, 58), (168, 164, 152), (92, 104, 96)][rng.integers(0, 3)]
        G.box(sc, xb - 0.75, y1 + 0.02, zb, xb - 0.12, y1 + 0.45, zb + rng.uniform(0.9, 1.5), {"s": solid(sc, col), "e": solid(sc, shade(col, .8)), "t": solid(sc, shade(col, 1.15))})
    if rng.random() < 0.13:
        satellite(sc, xb - 0.35, yf + 0.3, zb + RH + 0.34)


# ------------------------------------------------------------------ wejscie do klatki

def door_tex(rng, c, num):
    """Drzwi dwuskrzydlowe 2.0 x 2.2 m z naswietlem i szyba zbrojona; lekko zuzyte."""
    W, H = px(2.0), px(2.2)
    img = Image.new("RGB", (W, H), shade(c, 0.75)); d = ImageDraw.Draw(img)
    lit = _night()
    T.glass(d, (4, 4, W - 5, px(0.34)), rng, lit)
    d.line([(W / 2, 4), (W / 2, px(0.34))], fill=c, width=3)
    for k in (0, 1):
        a, b = 4 + k * (W / 2 - 2), W / 2 - 1 + k * (W / 2 - 4)
        d.rectangle([a, px(0.42), b, H], fill=c)
        T.glass(d, (a + 7, px(0.54), b - 7, px(1.34)), rng, lit)
        for x in np.arange(a + 7, b - 7, 6):
            d.line([(x, px(0.54)), (x, px(1.34))], fill=(96, 104, 106) if not lit else (206, 150, 76))
        d.rectangle([a + 7, px(1.46), b - 7, H - 9], fill=shade(c, 0.84), outline=shade(c, 0.66))
        d.rectangle([a, H - 7, b, H], fill=(104, 104, 100))
    d.line([(W / 2, px(0.42)), (W / 2, H)], fill=shade(c, 0.45), width=2)
    for x in (W / 2 - 7, W / 2 + 5):
        d.rectangle([x, px(1.3), x + 2, px(1.56)], fill=(206, 206, 198))
    return T.weather(img, rng, dirt=0.15, streaks=False)


def notice_tex(rng):
    img = Image.new("RGB", (28, 36), (84, 62, 44)); d = ImageDraw.Draw(img)
    d.rectangle([2, 2, 25, 33], fill=(150, 160, 160))
    for a in ((4, 5, 13, 17), (15, 4, 23, 14), (5, 20, 12, 30), (14, 18, 23, 31)):
        d.rectangle(a, fill=(232, 228, 210))
        for y in range(a[1] + 2, a[3] - 1, 3):
            d.line([(a[0] + 2, y), (a[2] - 2, y)], fill=(120, 120, 120))
    return img


def number_tex(num):
    img = Image.new("RGB", (48, 48), (232, 232, 226)); d = ImageDraw.Draw(img)
    d.rectangle([3, 3, 44, 44], fill=(28, 56, 118))
    d.text((24, 24), str(num), font=T.font(T.FONT_B, 34), fill=(240, 240, 236), anchor="mm")
    return img


def wejscie(sc, rng, cx, y1, num, color, kind=0):
    """Podest ze schodami i poreczami, drzwi, daszek oparty na scianie bocznej (kind 0) lub slupkach (kind 1)."""
    conc = sc.texture(T.weather(Image.new("RGB", (128, 64), CONC), rng, dirt=0.25), key=("wconc", kind))
    step = solid(sc, (168, 166, 159)); riser = solid(sc, (118, 116, 110)); st = solid(sc, STEEL)
    x0, x1 = cx - 1.5, cx + 1.5
    yp = y1 + 1.35                                   # krawedz podestu
    G.box(sc, x0, y1, 0, x1, yp, LAND, {"s": riser, "e": conc, "w": conc, "t": step}, tile=None)
    for k in (1, 2):                                 # kazdy stopien od ziemi, nic nie wisi
        z = LAND * (3 - k) / 3
        G.box(sc, x0 + 0.1, yp + 0.32 * (k - 1), 0, x1 - 0.1, yp + 0.32 * k, z, {"s": riser, "e": conc, "w": conc, "t": step})
    G.box(sc, cx - 0.55, y1 + 0.15, LAND, cx + 0.55, y1 + 0.75, LAND + 0.02, solid(sc, (62, 62, 60)))  # wycieraczka z kraty
    # portal i drzwi
    door = sc.texture(door_tex(rng, color, num)); jam = solid(sc, (132, 131, 125))
    zt = LAND + 2.2
    for a, b in ((cx - 1.16, cx - 1.0), (cx + 1.0, cx + 1.16)):
        G.box(sc, a, y1, LAND, b, y1 + 0.1, zt + 0.12, jam)
    G.box(sc, cx - 1.0, y1, zt, cx + 1.0, y1 + 0.1, zt + 0.12, jam)
    G.panel(sc, (cx + 1.0, y1), (cx - 1.0, y1), LAND, zt, door, out=0.03)
    G.box(sc, cx + 1.24, y1, LAND + 1.1, cx + 1.42, y1 + 0.06, LAND + 1.5, solid(sc, (176, 178, 176)))  # domofon
    # daszek: plyta, opierzenie i papa z lekkim obrzezem
    zc, dep = LAND + 2.5, 1.3
    G.box(sc, x0 - 0.15, y1, zc, x1 + 0.15, y1 + dep, zc + 0.16, {"s": sc.texture(slab_tex(3.3, rng)), "e": conc, "w": conc})
    fl = solid(sc, (104, 108, 110)); tar = solid(sc, (74, 73, 72)); zr = zc + 0.16
    G.box(sc, x0 - 0.18, y1 + dep - 0.06, zr, x1 + 0.18, y1 + dep + 0.03, zr + 0.09, fl)
    for x in (x0 - 0.18, x1 + 0.09):
        G.box(sc, x, y1, zr, x + 0.09, y1 + dep - 0.06, zr + 0.09, fl)
    G.cap(sc, [(x0 - 0.09, y1), (x1 + 0.09, y1), (x1 + 0.09, y1 + dep - 0.06), (x0 - 0.09, y1 + dep - 0.06)], zr + 0.01, tar)
    # podpory
    if kind == 0:
        G.box(sc, x0 - 0.1, y1, 0, x0 + 0.06, y1 + dep - 0.06, zc, conc)
        G.panel(sc, (x0 + 0.06, y1 + 0.35), (x0 + 0.06, y1 + 0.95), LAND + 1.05, LAND + 1.8, sc.texture(notice_tex(rng)), out=0.02)
        posts = (x1 - 0.06,)
    else:
        posts = (x0 + 0.06, x1 - 0.06)
    for x in posts:
        G.box(sc, x - 0.045, y1 + dep - 0.2, LAND, x + 0.045, y1 + dep - 0.11, zc, st)
    # porecze przy schodach
    for x in (x0 + 0.06, x1 - 0.06):
        for y, z in ((yp - 0.06, LAND), (yp + 0.58, 0.0)):
            G.box(sc, x - 0.025, y - 0.025, z, x + 0.025, y + 0.025, z + 0.95, st)
        for off in (0.9, 0.5):
            sc.quad((x + 0.025, yp - 0.06, LAND + off), (0, 0.64, -LAND), (0, 0, 0.06), st, flags=F_DOUBLE)
            sc.quad((x - 0.025, yp - 0.06, LAND + off + 0.06), (0, 0.64, -LAND), (0.05, 0, 0), st, flags=F_DOUBLE)
    # numer klatki nad daszkiem i lampa (pod daszkiem bylaby niewidoczna)
    G.box(sc, cx - 0.3, y1, zr + 0.3, cx + 0.3, y1 + 0.04, zr + 0.9, {"s": sc.texture(number_tex(num)), "e": st, "t": st})
    G.box(sc, cx + 0.55, y1, zr + 0.45, cx + 0.75, y1 + 0.2, zr + 0.65, solid(sc, (255, 206, 120) if _night() else (222, 220, 206)),
          flags=F_EMISSIVE if _night() else 0)


# ------------------------------------------------------------------ dach

def antena(sc, x, y, z, h=4.2):
    """Zbiorcza antena: maszt i dwie anteny kierunkowe Yagi."""
    st = solid(sc, (84, 86, 88)); al = solid(sc, (158, 160, 160))
    G.box(sc, x - 0.15, y - 0.15, z, x + 0.15, y + 0.15, z + 0.2, solid(sc, (120, 119, 114)))
    G.box(sc, x - 0.035, y - 0.035, z, x + 0.035, y + 0.035, z + h, st)
    for zz, L, n, w in ((z + h - 0.1, 1.9, 7, 0.42), (z + h - 1.1, 1.5, 4, 0.75)):
        G.box(sc, x - L * 0.35, y - 0.02, zz - 0.02, x + L * 0.65, y + 0.02, zz + 0.02, al)
        for k in range(n):
            xx = x - L * 0.35 + L * k / (n - 1); ww = w * (1 - 0.35 * k / (n - 1))
            G.box(sc, xx - 0.015, y - ww, zz - 0.015, xx + 0.015, y + ww, zz + 0.02, al)


def kominek(sc, x, y, z):
    """Murowany komin wentylacyjny z czapa."""
    br = solid(sc, (140, 138, 131)); dk = solid(sc, (44, 44, 44)); cp = solid(sc, (160, 159, 153))
    G.box(sc, x - 0.75, y - 0.3, z, x + 0.75, y + 0.3, z + 1.0, br)
    for k in range(4):
        G.panel(sc, (x - 0.38 + k * 0.34, y + 0.3), (x - 0.6 + k * 0.34, y + 0.3), z + 0.62, z + 0.86, dk, out=0.01)
    G.panel(sc, (x + 0.75, y - 0.12), (x + 0.75, y + 0.12), z + 0.62, z + 0.86, dk, out=0.01)
    G.box(sc, x - 0.85, y - 0.4, z + 1.0, x + 0.85, y + 0.4, z + 1.1, cp)
