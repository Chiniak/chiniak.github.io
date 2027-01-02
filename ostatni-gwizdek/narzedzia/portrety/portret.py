"""Portret jednostki do UI: wsciekly lysy kibic w bomberce, komiksowy realizm, rdzawa metalowa ramka.
Proceduralnie: mapa wysokosci twarzy -> normalne -> oswietlenie (cieple swiatlo + czerwona raca z boku)
-> tusz i kreskowanie -> ramka. Uzycie: python3 portret.py [seed]"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 7
rng = np.random.default_rng(SEED)
W, H = 640, 800          # obraz roboczy (2x), wynik 320x400 + mala ikona
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)


def blur(a, r):
    a = np.asarray(a, np.float32)
    k = int(3 * r) + 1
    t = np.arange(-k, k + 1, dtype=np.float32)
    g = np.exp(-(t / r) ** 2 / 2); g /= g.sum()
    p = np.pad(a, k, mode="edge")
    p = sum(g[i] * p[:, i:i + a.shape[1]] for i in range(2 * k + 1))
    p = sum(g[i] * p[i:i + a.shape[0], :] for i in range(2 * k + 1))
    return p.astype(np.float32)


def noise(scale, octaves=4):
    out = np.zeros((H, W), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(2, int(scale / 2 ** o))
        g = rng.random((H // s + 2, W // s + 2)).astype(np.float32)
        im = Image.fromarray(g, "F").resize((W + 2 * s, H + 2 * s), Image.BICUBIC)
        out += np.asarray(im, np.float32)[s:s + H, s:s + W] * amp
        tot += amp; amp *= 0.5
    return out / tot


def gauss(u, v, u0, v0, su, sv, rot=0.0):
    c, s = np.cos(rot), np.sin(rot)
    du, dv = u - u0, v - v0
    a, b = du * c + dv * s, -du * s + dv * c
    return np.exp(-(a / su) ** 2 - (b / sv) ** 2)


def seg_dist(px, py, ax, ay, bx, by):
    abx, aby = bx - ax, by - ay
    t = np.clip(((px - ax) * abx + (py - ay) * aby) / (abx * abx + aby * aby), 0, 1)
    return np.hypot(px - ax - t * abx, py - ay - t * aby)


def poly_dist(px, py, pts):
    d = np.full(px.shape, 1e9, np.float32)
    for a, b in zip(pts[:-1], pts[1:]):
        d = np.minimum(d, seg_dist(px, py, *a, *b))
    return d


# ------------------------------------------------------------------ geometria
cx, cy, rx, ry = 318.0, 318.0, 168.0, 200.0
u = (X - cx) / rx
v = (Y - cy) / ry
U0 = 0.07                      # lekki obrot w prawo (3/4)
uf = u - U0                    # wspolrzedne twarzy

# glowa: jajo, szersza czaszka, kwadratowa szczeka
rxv = 1.0 - 0.10 * np.clip(v, 0, 1) ** 1.6
ee = 2.0 + 0.5 * np.clip((v + 0.2) / 0.8, 0, 1)
r = (np.abs(u / rxv) ** ee + np.abs(v) ** 2.0)
head = np.clip(1 - r, 0, 1)
hh = np.sqrt(head) * 1.0
mhead = r < 1

# rysy (w jednostkach glowy)
h = hh.copy()
s = 1.0
h += 0.13 * gauss(uf, v, 0, -0.10, 0.62, 0.075)                      # luk brwiowy
h += 0.05 * gauss(uf, v, 0, -0.17, 0.12, 0.05)                        # zmarszczenie nad nosem
h -= 0.10 * gauss(uf, v, -0.33, 0.04, 0.18, 0.10)                     # oczodoly
h -= 0.10 * gauss(uf, v, 0.33, 0.04, 0.18, 0.10)
h += 0.06 * gauss(uf, v, -0.33, 0.05, 0.09, 0.045)                    # galki oczne
h += 0.06 * gauss(uf, v, 0.33, 0.05, 0.09, 0.045)
for k in np.linspace(0, 1, 12):                                       # nos (grzbiet -> czubek)
    h += (0.03 + 0.09 * k ** 1.5) * gauss(uf, v, 0.01 + 0.02 * k, 0.0 + 0.33 * k, 0.10 + 0.05 * k, 0.09)
h += 0.06 * gauss(uf, v, -0.10, 0.36, 0.06, 0.05) + 0.06 * gauss(uf, v, 0.13, 0.36, 0.06, 0.05)  # skrzydelka
h -= 0.05 * gauss(uf, v, -0.06, 0.40, 0.035, 0.02) + 0.05 * gauss(uf, v, 0.09, 0.40, 0.035, 0.02)
h += 0.07 * gauss(uf, v, -0.46, 0.22, 0.16, 0.10) + 0.07 * gauss(uf, v, 0.48, 0.22, 0.16, 0.10)  # kosci policzkowe
h += 0.08 * gauss(uf, v, 0.02, 0.86, 0.22, 0.10)                      # podbrodek
h += 0.06 * gauss(u, v, -0.72, 0.50, 0.16, 0.18) + 0.06 * gauss(u, v, 0.76, 0.50, 0.16, 0.18)   # zuchwa
h -= 0.05 * gauss(u, v, -0.86, -0.22, 0.10, 0.16) - 0.0 - 0.0
h -= 0.05 * gauss(u, v, 0.88, -0.22, 0.10, 0.16)
# bruzdy nosowo-wargowe (wscieklosc)
for sgn in (-1, 1):
    d = poly_dist(uf, v, [(sgn * 0.14, 0.36), (sgn * 0.24, 0.48), (sgn * 0.27, 0.62)])
    h -= 0.025 * np.exp(-(d / 0.03) ** 2)
    h += 0.025 * np.exp(-((d - 0.06) / 0.05) ** 2)
# zmarszczki czola i lwia zmarszczka
for k, vv in enumerate((-0.52, -0.43, -0.35)):
    d = np.abs(v - vv - 0.035 * np.cos(uf * 3.0 + k) - 0.012 * np.sin(uf * 11 + k * 2))
    fade = np.clip(1 - np.abs(uf) / (0.42 - k * 0.06), 0, 1) ** 0.7
    h -= 0.011 * np.exp(-(d / 0.016) ** 2) * fade
for sgn in (-1, 1):
    d = seg_dist(uf, v, sgn * 0.05, -0.08, sgn * 0.03, -0.24)
    h -= 0.03 * np.exp(-(d / 0.014) ** 2)
# blizna na czaszce
dsc = poly_dist(uf, v, [(-0.55, -0.62), (-0.42, -0.70), (-0.28, -0.74)])
h += 0.012 * np.exp(-(dsc / 0.012) ** 2)

# usta otwarte (krzyk)
mu, mv, mw, mh_ = 0.03, 0.60, 0.27, 0.12
mouth_r = ((uf - mu) / mw) ** 2 + ((v - mv) / (mh_ * (1 - 0.35 * np.clip((uf - mu) / mw, -1, 1) ** 2))) ** 2
mmouth = mouth_r < 1
h -= 0.09 * np.clip(1 - mouth_r, 0, 1) ** 0.7
lip_ring = np.exp(-((np.sqrt(mouth_r) - 1.12) / 0.12) ** 2)
h += 0.025 * lip_ring * (1 + 0.8 * (v > mv))
mteeth = mmouth & (v < mv - mh_ * 0.30) & (np.abs(uf - mu) < mw * 0.80)
mlteeth = mmouth & (v > mv + mh_ * 0.6) & (np.abs(uf - mu) < mw * 0.55)
mtongue = mmouth & (v > mv + mh_ * 0.15) & ~mlteeth

# uszy
ear = np.zeros_like(h); mear = np.zeros_like(mhead)
for sgn, ue in ((-1, -1.0), (1, 1.07)):
    er = ((u - ue) / 0.13) ** 2 + ((v - 0.07) / 0.2) ** 2
    m = (er < 1) & ~mhead
    eh = 0.55 * np.sqrt(np.clip(1 - er, 0, 1)) - 0.12 * gauss(u, v, ue + sgn * 0.01, 0.06, 0.06, 0.1)
    ear = np.where(m, eh, ear); mear |= m

# szyja
nr = ((X - cx - 8) / 118.0) ** 4 + 0 * Y
nw = 126 + 70 * np.clip((Y - 560) / 90, 0, 1) ** 1.5      # kark rozszerza sie w kapturowe miesnie
mneck = (np.abs(X - cx - 4) < nw) & (Y > cy + 0.45 * ry) & ~mhead
neck = np.sqrt(np.clip(1 - ((X - cx - 4) / (nw + 6)) ** 2, 0, 1)) * 0.8
for sgn in (-1, 1):                                       # sciegna
    d = seg_dist(X, Y, cx + sgn * 60, cy + 0.85 * ry, cx + sgn * 30, 660)
    neck += 0.07 * np.exp(-(d / 16) ** 2)
d = seg_dist(X, Y, cx + 92, 500, cx + 80, 600)                     # nabrzmiala zyla
neck += 0.03 * np.exp(-(d / 4) ** 2)

# kurtka (bomber): ramiona + sciagacz kolnierza + szalik klubowy
sh_y = 600.0
jr = np.abs((X - cx) / 370.0) ** 4 + ((Y - 900) / 320.0) ** 2
mjacket = (jr < 1) & (Y > 590)
jacket = np.sqrt(np.clip(1 - jr, 0, 1)) * 0.9
wr = noise(120, 2)
jacket += 0.07 * np.sin((X - cx) * 0.035 + (Y - 700) * 0.02 + wr * 5)      # pikowane faldy nylonu
jacket += 0.05 * np.sin((Y - 600) * 0.06 + wr * 3) * (np.abs(X - cx) > 170)
collar_d = np.abs(np.hypot((X - cx - 4) / 1.55, (Y - 640)) - 118)
mcollar = (collar_d < 24) & (Y > 600) & mjacket
collar = 1.0 + 0.04 * np.cos(np.arctan2(Y - 640, X - cx) * 90)
opening = np.hypot((X - cx - 4) / 1.55, (Y - 640)) < 118 - 20
mjacket &= ~opening
mshirt = opening & (Y > 690 + 0.004 * (X - cx) ** 2)
mneck &= Y < 760
# szalik w paski (zielono-bialy) zawiazany z przodu
mscarf = np.zeros((H, W), bool)
scarf = 1.05 + 0.03 * np.sin(Y * 0.3)

# zlozenie warstw (z-bufor "na sztywno": glowa > uszy > szalik > kolnierz > szyja > kurtka)
Z = np.full((H, W), -1.0, np.float32)
M = np.zeros((H, W), np.int32)    # 0 tlo,1 skora,2 kurtka,3 kolnierz,4 szalik,5 usta,6 zeby,7 jezyk,8 ucho
def put(mask, hval, mid, scale):
    global Z
    Z = np.where(mask, hval * scale, Z)
    M[mask] = mid
put(mjacket, jacket, 2, 120)
put(mneck, neck, 1, 150)
put(mshirt, np.full((H, W), 0.9, np.float32), 9, 150)
put(mjacket, jacket, 2, 120)
put(mcollar, collar, 3, 130)
put(mscarf, scarf, 4, 135)
put(mear, ear, 8, 150)
put(mhead, h, 1, 140)
M[mhead & mmouth] = 5
M[mhead & mteeth] = 6
M[mhead & mlteeth] = 6
M[mhead & mtongue] = 7
fg = M > 0

# ------------------------------------------------------------------ swiatlo
Zs = np.where(fg, Z, 0)
Zs = blur(Zs, 2.0)
gy, gx = np.gradient(Zs)
nrm = np.dstack([-gx, -gy, np.ones_like(gx)])
nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
# zgrubne nierownosci skory i tkaniny
bump = noise(6, 2) - 0.5
nrm[..., 0] += bump * 0.12 * (M == 1); nrm[..., 1] += bump * 0.12 * (M == 1)
nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)


def lam(d):
    d = np.asarray(d, np.float32); d = d / np.linalg.norm(d)
    return np.clip(nrm @ d, 0, 1)


key = lam([-0.55, -0.65, 0.55])                    # cieple z gory-lewej (latarnia)
rim = lam([0.95, -0.05, 0.22]) ** 2.2              # czerwona raca z prawej
fill = lam([-0.2, 0.4, 0.9])
ao = np.clip(1 - (blur(Zs, 9) - Zs) * 0.035, 0.35, 1.0)
ao2 = np.clip(1 - (blur(Zs, 3) - Zs) * 0.09, 0.25, 1.0)
ao = ao * ao2
# cien rzucany przez glowe na szyje/kurtke (prosto: przesuniety obrys)
hs = np.roll(np.roll((mhead | mear).astype(np.float32), 34, 0), 22, 1)
cast = 1 - 0.55 * blur(hs, 10) * (~(mhead | mear))

# albedo
skin = np.array([196, 138, 108], np.float32) / 255
alb = np.zeros((H, W, 3), np.float32)
tone = (noise(40, 4) - 0.5)
alb[:] = skin
alb *= (1 + 0.12 * tone)[..., None]
redn = gauss(uf, v, 0.0, 0.28, 0.55, 0.25) * 0.5 + gauss(uf, v, 0, -0.5, 0.9, 0.25) * 0.3   # zaczerwienienie
alb[..., 1] -= 0.08 * redn; alb[..., 2] -= 0.06 * redn
scalp = np.clip(-v - 0.3, 0, 1)
alb += 0.05 * scalp[..., None]
# zarost (szczecina) na szczece i wardze
stub = (np.clip((v - 0.28) * 2.2, 0, 1) ** 1.5 * np.clip((1.0 - np.abs(uf)) * 4, 0, 1)).astype(np.float32)
stub = np.maximum(stub, 0.5 * gauss(uf, v, 0.02, 0.48, 0.25, 0.06))
stub *= (~mmouth)
dots = (rng.random((H, W)) < 0.35).astype(np.float32)
alb *= (1 - stub * (0.14 + 0.2 * dots))[..., None]
alb[..., 2] += 0.03 * stub
# brwi (zmarszczone, V)
for sgn in (-1, 1):
    pts = [(sgn * 0.60, -0.20), (sgn * 0.36, -0.15), (sgn * 0.12, -0.05)]
    d = poly_dist(uf, v, pts)
    hair = (d < 0.042 - 0.012 * np.abs(np.abs(uf) - 0.36) / 0.3) & (rng.random((H, W)) < 0.8)
    alb[hair & mhead] = [0.16, 0.11, 0.09]
# oczy (zmruzone, przekrwione)
for ue in (-0.33, 0.33):
    er = ((uf - ue) / 0.115) ** 2 + ((v - 0.058) / 0.040) ** 2
    lid = v < 0.055 - 0.032 + 0.018 + 0.08 * ((uf - ue) * np.sign(ue)) * 0      # gorna powieka ciezka
    me = (er < 1) & mhead
    alb[me] = [0.86, 0.78, 0.70]
    ir = np.hypot((uf - ue - 0.015) / 0.04, (v - 0.062) / 0.04)
    alb[me & (ir < 1)] = [0.30, 0.26, 0.20]
    alb[me & (ir < 0.45)] = [0.03, 0.02, 0.02]
    lidm = me & (v < 0.058 - 0.006)
    alb[lidm] *= 0.4
    gl = np.hypot(uf - ue + 0.01, v - 0.045) < 0.008
    alb[gl & me] = [1.0, 0.95, 0.9]
alb[M == 5] = [0.28, 0.08, 0.07]
alb[M == 6] = [0.80, 0.74, 0.60]
alb[M == 7] = [0.46, 0.13, 0.13]
lipm = (lip_ring > 0.5) & mhead & ~mmouth
alb[lipm] *= [1.02, 0.84, 0.84]
# uszy
alb[M == 8] = skin * [1.05, 0.92, 0.9]
# kurtka: czarna/oliwkowa nylonowa z polyskiem, kolnierz sciagacz, pomaranczowa podszewka
jac = np.array([0.15, 0.17, 0.13])
alb[M == 2] = jac
alb[M == 3] = np.where((((np.arctan2(Y - 640, X - cx) * 90 / np.pi) % 2) < 1)[..., None], [0.09, 0.09, 0.08], [0.05, 0.05, 0.05])[M == 3]
lining = (M == 2) & (np.abs(X - cx - 4) < 34 - 0.0 * Y) & (Y > 700)
alb[lining] = [0.85, 0.40, 0.08]
zipl = (M == 2) & (np.abs(X - cx - 4 - 34) < 3) & (Y > 700)
alb[zipl] = [0.55, 0.55, 0.52]
cstripe = (M == 3) & (np.abs(collar_d - 6) < 4)
alb[cstripe] = [0.12, 0.40, 0.20]
alb[M == 9] = [0.06, 0.06, 0.07]
# szalik zielono-bialy
stripe = ((Y + X * 0.25) // 22).astype(int) % 2 == 0
alb[(M == 4) & stripe] = [0.12, 0.42, 0.22]
alb[(M == 4) & ~stripe] = [0.86, 0.86, 0.80]

# oswietlenie
key_c = np.array([1.05, 0.86, 0.66]); rim_c = np.array([1.15, 0.28, 0.16]); amb_c = np.array([0.14, 0.16, 0.24])
light = (key[..., None] * key_c * 1.05 * cast[..., None] + fill[..., None] * amb_c * 1.2) * ao[..., None] \
    + rim[..., None] * rim_c * 0.85
col = alb * light
# polysk lysej glowy i nylonu
hv = np.array([-0.55, -0.65, 0.55]) + np.array([0, 0, 1.0]); hv /= np.linalg.norm(hv)
spec = np.clip(nrm @ hv, 0, 1)
gloss = np.where(M == 1, 0.55 * np.clip(-v + 0.1, 0, 1) + 0.12, 0.0) + np.where(M == 2, 0.35, 0.0)
col += (spec ** 28 * gloss)[..., None] * np.array([1.0, 0.92, 0.82])
hr = np.array([0.95, -0.05, 0.22]) + np.array([0, 0, 1.0]); hr /= np.linalg.norm(hr)
col += ((np.clip(nrm @ hr, 0, 1) ** 30) * gloss * 0.8)[..., None] * np.array([1.0, 0.35, 0.25])
# pot na czole
sweat = (rng.random((H, W)) < 0.00025) & mhead & (v < -0.25) & (np.abs(uf) < 0.5)
sw = blur(sweat.astype(np.float32), 1.0) * 6
col += np.clip(sw, 0, 1)[..., None] * 0.35

# ------------------------------------------------------------------ tlo: noc, dym, poswiata racy
bgv = np.clip(1 - np.hypot((X - 560) / 420, (Y - 250) / 520), 0, 1)
smoke = noise(90, 5)
bg = np.zeros((H, W, 3), np.float32)
bg[:] = [0.05, 0.05, 0.08]
bg += (bgv ** 1.6 * (0.6 + 0.6 * smoke))[..., None] * np.array([0.62, 0.12, 0.07])
bg += (np.clip(1 - np.hypot((X - 90) / 260, (Y - 120) / 260), 0, 1) ** 2 * smoke)[..., None] * np.array([0.30, 0.24, 0.14])
# rozmyte sylwetki tlumu w tle
crowd = np.zeros((H, W), np.float32)
for _ in range(14):
    hx, hy = rng.uniform(0, W), rng.uniform(430, 560)
    rr = rng.uniform(26, 42)
    crowd = np.maximum(crowd, (np.hypot(X - hx, Y - hy) < rr).astype(np.float32))
    crowd = np.maximum(crowd, ((np.abs(X - hx) < rr * 1.9) & (Y > hy + rr * 0.8)).astype(np.float32))
crowd = blur(crowd, 4)
bg = bg * (1 - 0.75 * crowd[..., None])
img = np.where(fg[..., None], col, bg)

# ------------------------------------------------------------------ komiks: tusz + kreskowanie
lum = img @ np.array([0.3, 0.55, 0.15])
edge_m = np.zeros((H, W), bool)
for dy, dx in ((0, 1), (1, 0)):
    edge_m |= (M != np.roll(np.roll(M, dy, 0), dx, 1))
zj = np.abs(Zs - np.roll(Zs, 1, 0)) + np.abs(Zs - np.roll(Zs, 1, 1))
lap = blur(Zs, 1.5) - blur(Zs, 4)
crease = (lap < -1.9) & fg & (M != 1)
ink = blur((edge_m | (zj > 6) | crease).astype(np.float32), 0.9)
ink = np.clip(ink * 1.6, 0, 1)
# wewnetrzne kontury oczu/ust
img = img * (1 - 0.85 * ink[..., None])
# kreskowanie w cieniach
hatch1 = ((X + Y) % 7 < 1.4)
hatch2 = ((X - Y) % 7 < 1.4)
dark = blur(lum, 2)
hat = (hatch1 & (dark < 0.11)) | (hatch2 & (dark < 0.05))
img = np.where((hat & fg)[..., None], img * 0.45, img)
# posteryzacja (lekka) + kontrast + ziarno
img = np.clip(img, 0, 1)
q = 14.0
img = np.round(img ** 0.95 * q) / q * 0.55 + img * 0.45
img = np.clip((img - 0.5) * 1.12 + 0.5, 0, 1)
img += (rng.random((H, W, 1)) - 0.5) * 0.035
# winieta
vig = np.clip(1 - np.hypot((X - W / 2) / (W * 0.75), (Y - H / 2) / (H * 0.75)) ** 2, 0.35, 1)
img *= vig[..., None]
portrait = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
portrait = portrait.crop((40, 70, W - 40, H - 30)).resize((W, H), Image.LANCZOS)


# ------------------------------------------------------------------ rdzawa metalowa ramka
def frame(inner, b=44):
    iw, ih = inner.size
    FW, FH = iw + 2 * b, ih + 2 * b
    yy, xx = np.mgrid[0:FH, 0:FW].astype(np.float32)
    n1 = np.asarray(Image.fromarray((rng.random((FH // 4 + 1, FW // 4 + 1)) * 255).astype(np.uint8))
                    .resize((FW, FH), Image.BICUBIC), np.float32) / 255
    n2 = np.asarray(Image.fromarray((rng.random((FH // 16 + 1, FW // 16 + 1)) * 255).astype(np.uint8))
                    .resize((FW, FH), Image.BICUBIC), np.float32) / 255
    steel = np.array([0.42, 0.43, 0.44])
    m = np.zeros((FH, FW, 3), np.float32) + steel
    # fazowanie: swiatlo z gory-lewej
    dl, dt, dr, db = xx, yy, FW - 1 - xx, FH - 1 - yy
    dmin = np.minimum(np.minimum(dl, dt), np.minimum(dr, db))
    bevel = np.where((dt <= np.minimum(dl, np.minimum(dr, db))) | (dl <= np.minimum(dt, np.minimum(dr, db))), 1.25, 0.68)
    inner_edge = dmin > b - 10
    bevel = np.where(inner_edge, 2.0 - bevel, bevel)          # wewnetrzny skos odwrotnie
    m *= bevel[..., None]
    m *= (0.85 + 0.3 * n1)[..., None]
    # szczotkowanie
    m *= (0.95 + 0.05 * np.sin(yy * 1.7 + n1 * 8))[..., None]
    # rdza: plamy + zacieki w dol od nitow
    edge = np.clip(1 - dmin / (b * 0.9), 0, 1)                      # rdza od zewnetrznej krawedzi i naroznikow
    corner = np.clip(1 - np.minimum(np.hypot(dl, dt), np.minimum(np.hypot(dr, dt), np.minimum(np.hypot(dl, db), np.hypot(dr, db)))) / (b * 2.5), 0, 1)
    rust = np.clip((n2 - 0.62) * 4 + (n1 - 0.5) * 1.4 + edge * 0.5 + corner * 0.9, 0, 1)
    rust_c = np.array([0.45, 0.20, 0.08]) * (0.7 + 0.6 * n1)[..., None]
    m = m * (1 - rust[..., None]) + rust_c * rust[..., None]
    out = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(out)
    # rowek i linie fazy
    d.rectangle([6, 6, FW - 7, FH - 7], outline=(30, 28, 26), width=2)
    d.rectangle([b - 10, b - 10, FW - b + 9, FH - b + 9], outline=(24, 22, 20), width=3)
    # nity
    for (px, py) in [(b / 2, b / 2), (FW - b / 2, b / 2), (b / 2, FH - b / 2), (FW - b / 2, FH - b / 2),
                     (FW / 2, b / 2), (FW / 2, FH - b / 2), (b / 2, FH / 2), (FW - b / 2, FH / 2)]:
        d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(40, 36, 32))
        d.ellipse([px - 7, py - 8, px + 6, py + 5], fill=(150, 148, 142))
        d.ellipse([px - 4, py - 6, px + 1, py - 1], fill=(215, 212, 204))
        for k in range(int(rng.integers(2, 5))):                          # zaciek rdzy
            x0 = px + rng.uniform(-5, 5)
            d.line([(x0, py + 8), (x0 + rng.uniform(-2, 2), py + 8 + rng.uniform(10, 30))],
                   fill=(110, 52, 22), width=2)
    # rysy
    for _ in range(60):
        x0, y0 = rng.uniform(0, FW), rng.uniform(0, FH)
        if b < x0 < FW - b and b < y0 < FH - b:
            continue
        a = rng.uniform(0, np.pi)
        L = rng.uniform(6, 26)
        d.line([(x0, y0), (x0 + np.cos(a) * L, y0 + np.sin(a) * L)], fill=(200, 196, 188), width=1)
    # tabliczka z ksywa
    pw, ph = 270, 50
    px0, py0 = FW / 2 - pw / 2, FH - b - ph / 2 - 4
    d.rectangle([px0 - 3, py0 - 3, px0 + pw + 3, py0 + ph + 3], fill=(26, 24, 22))
    d.rectangle([px0, py0, px0 + pw, py0 + ph], fill=(70, 66, 60))
    d.rectangle([px0 + 3, py0 + 3, px0 + pw - 3, py0 + ph - 3], outline=(110, 104, 96), width=2)
    try:
        from PIL import ImageFont
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    except Exception:
        f = None
    d.text((FW / 2, py0 + ph / 2 + 1), "BULCH", font=f, fill=(232, 196, 90), anchor="mm")
    # wnetrze: cien na portrecie od ramki
    out.paste(inner, (b, b))
    a = np.asarray(out).astype(np.float32) / 255
    sh = np.zeros((FH, FW), np.float32)
    ins = (xx >= b) & (xx < FW - b) & (yy >= b) & (yy < FH - b)
    dist_in = np.minimum(np.minimum(xx - b, yy - b), np.minimum(FW - b - 1 - xx, FH - b - 1 - yy))
    sh = np.where(ins, np.clip(1 - dist_in / 22, 0, 1) ** 2 * 0.7, 0)
    a *= (1 - sh)[..., None]
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    # nakladka tabliczki ponad cieniem (rysujemy jeszcze raz)
    d = ImageDraw.Draw(out)
    d.rectangle([px0 - 3, py0 - 3, px0 + pw + 3, py0 + ph + 3], fill=(26, 24, 22))
    d.rectangle([px0, py0, px0 + pw, py0 + ph], fill=(70, 66, 60))
    d.rectangle([px0 + 3, py0 + 3, px0 + pw - 3, py0 + ph - 3], outline=(110, 104, 96), width=2)
    for qx in (px0 + 10, px0 + pw - 10):
        d.ellipse([qx - 4, py0 + ph / 2 - 4, qx + 4, py0 + ph / 2 + 4], fill=(160, 156, 148))
    d.text((FW / 2, py0 + ph / 2 + 1), "BULCH", font=f, fill=(232, 196, 90), anchor="mm")
    return out


full = frame(portrait)
full = full.filter(ImageFilter.UnsharpMask(radius=1.4, percent=50, threshold=2))
full.save(f"portret_kibic_{SEED}_duzy.png")
small = full.resize((full.width // 2, full.height // 2), Image.LANCZOS)
small.save(f"portret_kibic_{SEED}.png")
icon = full.resize((128, 162), Image.LANCZOS)
icon.save(f"portret_kibic_{SEED}_ikona.png")
print("ok", full.size, small.size)
