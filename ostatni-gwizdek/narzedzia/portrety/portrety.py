"""Portrety postaci do UI 'Ostatni gwizdek' - kazda postac unikatowa.
Proceduralnie: mapa wysokosci (glowa, rysy, wlosy, nakrycia glowy, ubranie) -> normalne -> swiatlo
(cieple z lewej + kolorowe z prawej) -> tusz, kreskowanie -> rdzawa metalowa ramka z tabliczka.
Uzycie: python3 portrety.py [klucz ...]   (bez argumentow: wszystkie + arkusz)"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 640, 800
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
OUT = os.path.dirname(os.path.abspath(__file__)) + "/postacie"
os.makedirs(OUT, exist_ok=True)


# ------------------------------------------------------------------ narzedzia
def blur(a, r):
    a = np.asarray(a, np.float32)
    k = int(3 * r) + 1
    t = np.arange(-k, k + 1, dtype=np.float32)
    g = np.exp(-(t / r) ** 2 / 2); g /= g.sum()
    p = np.pad(a, k, mode="edge")
    p = sum(g[i] * p[:, i:i + a.shape[1]] for i in range(2 * k + 1))
    p = sum(g[i] * p[i:i + a.shape[0], :] for i in range(2 * k + 1))
    return p.astype(np.float32)


def noise(rng, scale, octaves=4, sx=1.0, sy=1.0):
    out = np.zeros((H, W), np.float32); amp = tot = 0.0; amp = 1.0
    for o in range(octaves):
        s = max(2, int(scale / 2 ** o))
        gw, gh = int(W / s / sx) + 3, int(H / s / sy) + 3
        g = rng.random((gh, gw)).astype(np.float32)
        im = Image.fromarray(g, "F").resize((int(gw * s * sx), int(gh * s * sy)), Image.BICUBIC)
        out += np.asarray(im, np.float32)[:H, :W] * amp
        tot += amp; amp *= 0.5
    return out / tot


def gauss(u, v, u0, v0, su, sv):
    return np.exp(-((u - u0) / su) ** 2 - ((v - v0) / sv) ** 2)


def seg_dist(px, py, ax, ay, bx, by):
    abx, aby = bx - ax, by - ay
    t = np.clip(((px - ax) * abx + (py - ay) * aby) / (abx * abx + aby * aby + 1e-9), 0, 1)
    return np.hypot(px - ax - t * abx, py - ay - t * aby)


def poly_dist(px, py, pts):
    d = np.full(px.shape, 1e9, np.float32)
    for a, b in zip(pts[:-1], pts[1:]):
        d = np.minimum(d, seg_dist(px, py, *a, *b))
    return d


def C(c):
    return np.array(c, np.float32) / (255 if max(c) > 1.5 else 1)


def mix(a, b, t):
    return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t


# ------------------------------------------------------------------ portret
class Canvas:
    def __init__(self):
        self.Z = np.full((H, W), -1e3, np.float32)
        self.alb = np.zeros((H, W, 3), np.float32)
        self.gloss = np.zeros((H, W), np.float32)
        self.ID = np.zeros((H, W), np.int32)
        self.nid = 1

    def put(self, mask, z, alb, gloss=0.0, ink=True):
        mask = mask.astype(bool)
        if not mask.any():
            return 0
        z = np.broadcast_to(np.asarray(z, np.float32), (H, W))
        self.Z[mask] = z[mask]
        a = np.asarray(alb, np.float32)
        if a.ndim == 1:
            self.alb[mask] = a
        else:
            self.alb[mask] = a[mask]
        g = np.broadcast_to(np.asarray(gloss, np.float32), (H, W))
        self.gloss[mask] = g[mask]
        i = self.nid if ink else 0
        self.ID[mask] = i if ink else self.ID[mask]
        self.nid += 1
        return i


def portrait(p):
    rng = np.random.default_rng(p.get("seed", 1))
    cv = Canvas()
    skin = C(p["skin"])
    cx, cy = 320.0 + p.get("dx", 0), 330.0 + p.get("dy", 0)
    rx, ry = p.get("rx", 150.0), p.get("ry", 188.0)
    U0 = p.get("turn", 0.06)
    fat = p.get("fat", 0.0)
    u = (X - cx) / rx
    v = (Y - cy) / ry
    uf = u - U0

    # ---- glowa
    jaw = p.get("jaw", 0.0) + fat * 0.6
    rxv = 1.0 - (0.12 - 0.12 * jaw) * np.clip(v, 0, 1) ** 1.6 - 0.06 * p.get("narrow", 0) * np.clip(v, 0, 1)
    ee = 2.0 + (0.4 + 0.5 * jaw) * np.clip((v + 0.2) / 0.8, 0, 1)
    r = np.abs(u / rxv) ** ee + np.abs(v) ** 2.0
    mhead = r < 1
    h = np.sqrt(np.clip(1 - r, 0, 1))
    h += 0.13 * gauss(uf, v, 0, -0.10, 0.62, 0.075) * p.get("brow_ridge", 1.0)
    for s_ in (-1, 1):
        h -= 0.10 * gauss(uf, v, s_ * 0.33, 0.04, 0.18, 0.10)
        h += 0.06 * gauss(uf, v, s_ * 0.33, 0.05, 0.09, 0.045)
        h += 0.07 * gauss(uf, v, s_ * 0.47, 0.22, 0.16, 0.10) * p.get("cheek", 1.0)
        h += 0.06 * gauss(u, v, s_ * 0.74, 0.50, 0.16, 0.18) * (1 + jaw)
        h -= 0.05 * gauss(u, v, s_ * 0.87, -0.22, 0.10, 0.16)
    # nos (rozmiar, zlamanie)
    ns, bend = p.get("nose", 1.0), p.get("broken", 0.0)
    for k in np.linspace(0, 1, 12):
        bu = 0.01 + 0.02 * k + bend * 0.06 * np.sin(k * np.pi)
        h += (0.03 + 0.09 * k ** 1.5) * ns * gauss(uf, v, bu, 0.33 * k * (0.9 + 0.1 * ns),
                                                     (0.10 + 0.05 * k) * (0.8 + 0.2 * ns), 0.09)
    h += 0.06 * gauss(uf, v, -0.10 * ns, 0.36, 0.06, 0.05) + 0.06 * gauss(uf, v, 0.13 * ns, 0.36, 0.06, 0.05)
    h += 0.08 * gauss(uf, v, 0.02, 0.86, 0.22, 0.10) * p.get("chin", 1.0)
    if fat:
        h += 0.06 * fat * gauss(uf, v, 0, 0.98, 0.5, 0.09)          # podbrodek podwojny
        h += 0.05 * fat * (gauss(uf, v, -0.5, 0.45, 0.22, 0.2) + gauss(uf, v, 0.5, 0.45, 0.22, 0.2))
    exp = p.get("expr", "angry")
    if p.get("folds", 0.5) > 0:
        for s_ in (-1, 1):
            d = poly_dist(uf, v, [(s_ * 0.14, 0.36), (s_ * 0.24, 0.48), (s_ * 0.27 + 0.04 * p.get("smile", 0) * s_, 0.62)])
            h -= 0.025 * p.get("folds", 0.5) * 2 * np.exp(-(d / 0.03) ** 2)
            h += 0.025 * p.get("folds", 0.5) * 2 * np.exp(-((d - 0.06) / 0.05) ** 2)
    wr = p.get("wrinkles", 0.6)
    for k, vv in enumerate((-0.52, -0.43, -0.35)):
        d = np.abs(v - vv - 0.035 * np.cos(uf * 3.0 + k) - 0.012 * np.sin(uf * 11 + k * 2))
        fade = np.clip(1 - np.abs(uf) / (0.42 - k * 0.06), 0, 1) ** 0.7
        h -= 0.011 * wr * np.exp(-(d / 0.016) ** 2) * fade
    if p.get("brow_in", 0.6) > 0.3:
        for s_ in (-1, 1):
            d = seg_dist(uf, v, s_ * 0.05, -0.08, s_ * 0.03, -0.24)
            h -= 0.03 * p["brow_in"] * np.exp(-(d / 0.014) ** 2)

    # ---- usta
    mu, mv = 0.03 + p.get("mouth_shift", 0.0), 0.60
    mw = p.get("mouth_w", 0.26)
    op = p.get("open", 0.0)
    sm = p.get("smile", 0.0)
    t = (uf - mu) / mw
    inside = np.abs(t) < 1
    q = np.clip(1 - t * t, 0, 1)
    asym = p.get("sneer", 0.0) * t      # krzywy usmiech
    yc = mv - sm * 0.07 * t * t - asym * 0.03
    o = op * 0.13 * q ** 0.8
    upper, lower = yc - o * 0.35, yc + o * 0.65
    mcav = inside & (v > upper) & (v < lower) & (o > 0.004)
    mline = inside & (np.abs(v - yc) < 0.004 + 0.004 * q) & ~mcav
    mlipU = inside & (v <= upper) & (v > upper - 0.028 * q ** 0.5)
    mlipL = inside & (v >= np.maximum(lower, yc)) & (v < np.maximum(lower, yc) + 0.042 * q ** 0.5)
    h -= 0.09 * np.clip(o / 0.13, 0, 1) * mcav
    h += 0.022 * (mlipU | mlipL) + 0.012 * mlipL

    # ---- uszy
    ears = []
    for s_, ue in ((-1, -1.0 - p.get("ears", 0) * 0.06), (1, 1.06 + p.get("ears", 0) * 0.06)):
        es = 1 + p.get("ears", 0) * 0.35
        er = ((u - ue) / (0.13 * es)) ** 2 + ((v - 0.07) / (0.2 * es)) ** 2
        m = (er < 1) & ~mhead
        eh = 0.55 * np.sqrt(np.clip(1 - er, 0, 1)) - 0.12 * gauss(u, v, ue + s_ * 0.01, 0.06, 0.06, 0.1)
        ears.append((m, eh, ue))

    # ---- szyja
    nk = (p.get("neck", 118.0) + fat * 30) * 0.8
    ncx = cx + 4
    nw = nk + 95 * np.clip((Y - 545) / 110, 0, 1) ** 1.8
    mneck = (np.abs(X - ncx) < nw) & (Y > cy + 0.45 * ry) & ~mhead & (Y < 780)
    neck = np.sqrt(np.clip(1 - ((X - ncx) / (nw + 6)) ** 2, 0, 1)) * 0.8
    for s_ in (-1, 1):
        d = seg_dist(X, Y, cx + s_ * 60, cy + 0.85 * ry, cx + s_ * 30, 660)
        neck += 0.06 * np.exp(-(d / 16) ** 2)
    if exp in ("angry", "shout"):
        d = seg_dist(X, Y, cx + 92, 500, cx + 80, 600)
        neck += 0.03 * np.exp(-(d / 4) ** 2)

    # ---- albedo skory
    tone = noise(rng, 40, 4) - 0.5
    salb = np.broadcast_to(skin, (H, W, 3)).copy() * (1 + 0.12 * tone)[..., None]
    redn = gauss(uf, v, 0.0, 0.28, 0.55, 0.25) * 0.5 * p.get("flush", 1.0) + gauss(uf, v, 0, -0.5, 0.9, 0.25) * 0.3
    salb[..., 1] -= 0.08 * redn; salb[..., 2] -= 0.06 * redn
    salb += 0.04 * np.clip(-v - 0.3, 0, 1)[..., None]
    dots = (rng.random((H, W)) < 0.35).astype(np.float32)
    fh = p.get("facial", "stubble")
    hair_c = C(p.get("hair_c", (40, 30, 22)))
    stub_amt = {"none": 0.0, "stubble": 1.0, "light": 0.5}.get(fh, 0.6)
    if stub_amt:
        st = (np.clip((v - 0.28) * 2.2, 0, 1) ** 1.5 * np.clip((1.0 - np.abs(uf)) * 4, 0, 1))
        st = np.maximum(st, 0.5 * gauss(uf, v, 0.02, 0.48, 0.25, 0.06))
        salb *= (1 - stub_amt * st * (0.14 + 0.2 * dots))[..., None]
    if p.get("acne"):
        sp = (rng.random((H, W)) < 0.0009) & mhead & (np.abs(uf) < 0.6)
        salb[blur(sp.astype(np.float32), 1.5) > 0.08] *= [1.0, 0.7, 0.68]
    if p.get("freckles"):
        sp = (rng.random((H, W)) < 0.004) & (gauss(uf, v, 0, 0.2, 0.5, 0.12) > 0.3)
        salb[sp] *= 0.78
    if p.get("glitter"):
        sp = (rng.random((H, W)) < 0.003) & (gauss(uf, v, 0, 0.15, 0.6, 0.12) > 0.3)
        salb[sp] = [1.0, 0.85, 1.0]
    lip_c = skin * np.array([1.0, 0.80, 0.80])
    salb[mlipU | mlipL] = mix(salb[mlipU | mlipL], C(p["lip_c"]) if p.get("lip_c") else lip_c, 0.7 if not p.get("lip_c") else 0.85)
    # brwi
    bin_ = p.get("brow_in", 0.6)
    braise = p.get("brow_raise", (0.0, 0.0))
    for i, s_ in enumerate((-1, 1)):
        rz = braise[i]
        pts = [(s_ * 0.62, -0.18 - rz * 0.5), (s_ * 0.36, -0.17 - rz - 0.02 * (1 - bin_)), (s_ * 0.12, -0.12 + bin_ * 0.07 - rz * 0.6)]
        d = poly_dist(uf, v, pts)
        th = p.get("brow_th", 0.04)
        hair = (d < th - 0.012 * np.abs(np.abs(uf) - 0.36) / 0.3) & (rng.random((H, W)) < 0.8)
        salb[hair] = C(p.get("brow_c", p.get("hair_c", (40, 28, 20)))) * 0.8
        h += 0.012 * hair
    # oczy
    eo = p.get("eye_open", 1.0)
    look = p.get("look", 0.0)
    iris = C(p.get("iris", (70, 60, 45)))
    eyes = np.zeros((H, W), bool)
    for i, ue in enumerate((-0.33, 0.33)):
        o_e = eo * (p.get("wink", (1, 1))[i])
        er = ((uf - ue) / 0.115) ** 2 + ((v - 0.058) / (0.040 * o_e + 1e-3)) ** 2
        me = (er < 1) & mhead
        eyes |= me
        salb[me] = [0.86, 0.78, 0.70] if not p.get("bloodshot") else [0.86, 0.66, 0.6]
        ir = np.hypot((uf - ue - 0.015 - look) / 0.042, (v - 0.062) / 0.042)
        salb[me & (ir < 1)] = iris
        salb[me & (ir < 0.45)] = [0.03, 0.02, 0.02]
        salb[me & (v < 0.058 - 0.006 * o_e)] *= 0.45
        if p.get("lashes"):
            lash = (np.abs(((uf - ue) / 0.125) ** 2 + ((v - 0.058) / (0.044 * o_e + 1e-3)) ** 2 - 1.15) < 0.25) & (v < 0.058)
            salb[lash & mhead] = [0.06, 0.04, 0.04]
        gl = np.hypot(uf - ue + 0.01 - look * 0.5, v - 0.045) < 0.009
        salb[gl & me] = [1.0, 0.95, 0.9]
        if p.get("bags"):
            bg_ = gauss(uf, v, ue, 0.12, 0.12, 0.03)
            salb *= (1 - 0.12 * bg_)[..., None]
    # usta - kolory
    salb[mcav] = [0.30, 0.08, 0.07]
    salb[mline] = [0.25, 0.10, 0.08]
    if p.get("teeth", op > 0.2):
        tu = mcav & (v < upper + np.minimum(0.04, o * 0.9)) & (np.abs(t) < 0.82)
        salb[tu] = [0.82, 0.76, 0.62]
        if p.get("gap"):
            salb[tu & (np.abs(uf - mu) < 0.012)] = [0.2, 0.05, 0.05]
        if p.get("gold_tooth"):
            salb[tu & (np.abs(uf - mu - 0.08) < 0.03)] = [0.95, 0.72, 0.2]
        if op > 0.5:
            tl = mcav & (v > lower - 0.03) & (np.abs(t) < 0.55)
            salb[tl] = [0.78, 0.72, 0.58]
            tg = mcav & (v > yc + o * 0.25) & ~tl
            salb[tg] = [0.48, 0.14, 0.14]
    # blizny
    for sc_ in p.get("scars", []):
        d = poly_dist(uf, v, sc_)
        m = d < 0.011
        salb[m] = mix(salb[m], [0.85, 0.62, 0.58], 0.7)
        h += 0.01 * np.exp(-(d / 0.012) ** 2)
    if p.get("tattoo"):
        pass

    hs = p.get("hair", "bald")
    strands0 = noise(rng, 4, 2, sx=0.3, sy=3.0)
    if hs == "long":
        wav = 0.05 * np.sin(v * 17 + u * 3) + 0.04 * (noise(rng, 18, 2) - 0.5)
        back = (np.abs(u) < 1.20 + wav - 0.18 * np.clip(v - 0.9, 0, 2) ** 1.5) & (v > -0.6) & (v < 1.62 + 0.12 * np.cos(u * 6)) & ~mhead
        back |= ((u / 1.12) ** 2 + ((v + 0.02) / 1.06) ** 2 < 1) & ~mhead
        cv.put(back, 60 + 30 * np.sqrt(np.clip(1 - (u / 1.25) ** 2, 0, 1)), C(p["hair_c"]) * (0.6 + 0.6 * strands0)[..., None], 0.35)
    if hs == "headscarf":
        hsc = C(p.get("band_c", (120, 60, 60)))
        outer = ((u / 1.18) ** 2 + ((v + 0.02) / 1.12) ** 2 < 1) | ((np.abs(u) < 0.9 - 0.3 * np.clip(v - 0.9, 0, 1)) & (v > 0.6) & (v < 1.35))
        flo = noise(rng, 12, 1)
        pat = np.where(((np.hypot((X % 40) - 20, (Y % 40) - 20) < 7) & (flo > p.get("dots", 0.35)))[..., None], C((230, 200, 90)), hsc)
        pat = pat * (0.8 + 0.4 * noise(rng, 30, 2))[..., None]
        cv.put(outer & ~mhead, 70 + 60 * np.sqrt(np.clip(1 - (u / 1.18) ** 2, 0, 1)), pat, 0.1)
    cv.put(mneck, neck * 150, salb, 0.1)
    for m, eh, ue in ears:
        cv.put(m, eh * 150, salb * [1.04, 0.92, 0.9], 0.1)
    cv.put(mhead, h * 140, salb, np.clip(-v + 0.1, 0, 1) * p.get("shine", 0.55) + 0.1)
    # dodatkowe granice tuszu: oczy/usta
    cv.ID[eyes] = 900
    cv.ID[mcav] = 901

    # ---- zarost
    if fh in ("beard", "goatee", "mustache", "horseshoe"):
        strands = noise(rng, 5, 2, sx=0.35, sy=2.5)
        hc = hair_c * (0.75 + 0.5 * strands)[..., None]
        bm = np.zeros((H, W), bool); bz = np.zeros((H, W), np.float32)
        if fh == "beard":
            bm = (mhead & (v > 0.22 - 0.0 * np.abs(uf)) & ~((np.abs(uf - 0.02) < 0.17) & (v < 0.44))
                  & ~(mcav | mlipL | (mlipU & (v > 0.5))))
            bm &= ~((np.abs(uf) < 0.70) & (v < 0.30 + 0.25 * (np.abs(uf) < 0.5)) & (v < 0.33))
            below = ((uf / 0.62) ** 2 + ((v - 0.95) / 0.30) ** 2 < 1) & ~mhead
            bm |= below
            bz = h * 140 + 9 + 6 * strands
            bz = np.where(below, 120 + 20 * np.sqrt(np.clip(1 - (uf / 0.62) ** 2 - ((v - 0.95) / 0.3) ** 2, 0, 1)), bz)
        if fh in ("mustache", "horseshoe", "beard"):
            d = poly_dist(uf, v, [(-0.27, 0.56 if fh != "horseshoe" else 0.85), (-0.22, 0.49), (0.0, 0.47), (0.26, 0.49),
                                  (0.31, 0.56 if fh != "horseshoe" else 0.85)])
            mm = (d < 0.04) & mhead & (v > 0.44)
            bm |= mm; bz = np.where(mm, h * 140 + 10 + 4 * strands, bz)
        if fh == "goatee":
            gm = mhead & (np.abs(uf - 0.02) < 0.2 - 0.1 * np.clip(v - 0.7, 0, 1)) & (v > lower + 0.03) & ~mlipL
            mm = mhead & (np.abs(uf - 0.02) < 0.26) & (np.abs(v - 0.49) < 0.025)
            bm |= gm | mm; bz = np.where(bm, h * 140 + 8, bz)
        cv.put(bm, bz, hc, 0.05)

    # ---- wlosy / nakrycia glowy
    tmp_ = np.clip((np.abs(uf) - 0.62) / 0.24, 0, 1)
    hairline = -0.45 + 0.12 * np.abs(uf) ** 2 + p.get("recede", 0.0) + 0.5 * tmp_ * tmp_ * (3 - 2 * tmp_)
    hairline = np.minimum(hairline, 0.06)
    scalp = mhead & (v < hairline)
    strands = noise(rng, 4, 2, sx=0.4, sy=2.0)
    if hs == "buzz":
        st = (rng.random((H, W)) < 0.6).astype(np.float32) * 0.65
        a = cv.alb.copy()
        a[scalp] = mix(a[scalp], hair_c, st[scalp][:, None])
        cv.alb[scalp] = a[scalp]
    elif hs in ("short", "side", "mullet", "spiky", "curly", "long"):
        exp_r = (np.abs(u / 1.05) ** 2 + ((v + 0.05) / 1.02) ** 2) < 1
        hm = (exp_r & (v < hairline + 0.02)) | (exp_r & (np.abs(u) > 0.84) & (v < 0.12)) & ~mhead | scalp
        hm &= ~(mhead & (v > hairline + 0.03) & (np.abs(u) < 0.84))
        hz = np.sqrt(np.clip(1 - (u / 1.05) ** 2 - ((v + 0.05) / 1.02) ** 2, 0, 1)) * 145 + 6
        hc = hair_c * (0.7 + 0.6 * strands)[..., None]
        if hs == "side":   # przedzialek
            d = np.abs(uf + 0.35)
            hc = hc * (1 - 0.45 * np.exp(-(d / 0.02) ** 2) * (v < -0.3))[..., None]
            hz += 8 * np.exp(-((uf - 0.1) / 0.35) ** 2) * (v < -0.4)
        if hs == "curly":
            cn = noise(rng, 10, 2)
            hz += 12 * cn; hc = hair_c * (0.6 + 0.8 * cn)[..., None]
            hm |= ((u / 1.15) ** 2 + ((v + 0.1) / 1.05) ** 2 < 1) & (cn > 0.45) & (v < hairline + 0.02)
        if hs == "long":   # grzywka zaczesana na bok + pasma po bokach twarzy
            hm |= mhead & (v < -0.20 - 0.30 * np.clip(uf + 0.35, 0, 1.2) ** 1.4 + 0.02 * np.sin(uf * 31))
            hm |= mhead & (np.abs(u) > 0.80 - 0.10 * np.clip(-v, 0, 1) + 0.03 * np.sin(v * 23)) & (v < 0.75)
            hc = C(p["hair_c"]) * (0.6 + 0.6 * strands0)[..., None]
        if hs == "mullet":
            ml = (np.abs(u) < 1.02) & (v > -0.1) & (v < 0.75 + 0.1 * np.sin(u * 30)) & ~mhead & (np.abs(u) > 0.6)
            hm |= ml
        cv.put(hm, hz, hc, 0.25)
        if hs == "spiky":
            sk = np.zeros((H, W), bool); sz = np.zeros((H, W), np.float32)
            for k in range(13):
                a0 = np.pi * (0.08 + 0.84 * k / 12) + rng.uniform(-0.05, 0.05)
                bx, by = cx + np.cos(np.pi - a0) * rx * 0.92, cy - np.sin(a0) * ry * 0.78
                L = rng.uniform(70, 115)
                tx, ty = bx + np.cos(np.pi - a0) * L * 0.7, by - np.sin(a0) * L
                wdt = rng.uniform(26, 38)
                d = seg_dist(X, Y, bx, by, tx, ty)
                tt = np.clip(((X - bx) * (tx - bx) + (Y - by) * (ty - by)) / ((tx - bx) ** 2 + (ty - by) ** 2), 0, 1)
                m = d < wdt * (1 - tt)
                sk |= m; sz = np.maximum(sz, np.where(m, 150 - tt * 30 + 20 * (1 - d / (wdt * (1 - tt) + 1e-3)), 0))
            sc_ = hair_c * (0.8 + 0.4 * strands)[..., None]
            tip = mix(sc_, C(p.get("hair_tip", (255, 240, 120))), np.clip((330 - Y) / 260, 0, 1)[..., None])
            cv.put(sk & ~mhead | (sk & (v < hairline)), sz + 2, tip, 0.35)
    elif hs == "headscarf":
        hsc = C(p.get("band_c", (120, 60, 60)))
        cover = mhead & ((v < -0.33 + 0.05 * np.abs(uf)) | (np.abs(uf) > 0.80 - 0.15 * np.clip(v, 0, 1)))
        flo = noise(rng, 12, 1)
        pat = np.where(((np.hypot((X % 40) - 20, (Y % 40) - 20) < 7) & (flo > p.get("dots", 0.35)))[..., None], C((230, 200, 90)), hsc)
        cv.put(cover, h * 140 + 12, pat * (0.8 + 0.4 * noise(rng, 30, 2))[..., None], 0.1)
        fr = mhead & (v < -0.28 + 0.05 * np.abs(uf)) & (v > -0.36) & (np.abs(uf) < 0.6)
        cv.alb[fr] = mix(cv.alb[fr], C(p["hair_c"]), 0.8)
        knot = np.hypot((uf - 0.05) / 1.3, v - 1.15) < 0.09
        cv.put(knot, 175, hsc * 0.85, 0.1)
    elif hs == "flatcap":
        tw = C(p.get("cap_c", (110, 96, 78)))
        crown = ((u / 1.10) ** 2 + ((v + 0.30) / 0.70) ** 2 < 1) & (v < -0.30)
        twd = (0.75 + 0.5 * (((X + Y) // 3 % 2) * 0.3 + noise(rng, 3, 1) * 0.7))
        cv.put(crown, 150 + 25 * np.sqrt(np.clip(1 - (u / 1.1) ** 2 - ((v + 0.3) / 0.7) ** 2, 0, 1)), tw * twd[..., None], 0.05)
        brim = ((uf / 0.78) ** 2 + ((v + 0.27) / 0.10) ** 2 < 1) & (v > -0.32)
        cv.put(brim, 178, tw * 0.8, 0.05)
        cv.alb[mhead & (v > -0.28) & (v < -0.08)] *= 0.62
        side = mhead & (np.abs(u) > 0.82) & (v > -0.3) & (v < 0.2)
        cv.alb[side] = mix(cv.alb[side], C(p["hair_c"]), 0.8)
    elif hs == "bandana":
        bm = mhead & (v < -0.30 + 0.06 * np.abs(uf))
        bm |= ((np.abs(u / 1.04) ** 2 + ((v + 0.03) / 1.02) ** 2) < 1) & (v < -0.28 + 0.06 * np.abs(uf))
        band = C(p.get("band_c", (140, 28, 58)))
        pat = noise(rng, 10, 1)
        bc = np.broadcast_to(band, (H, W, 3)) * (0.85 + 0.3 * noise(rng, 30, 2))[..., None]
        dd = ((np.hypot((X % 34) - 17, (Y % 30) - 15)) < 5) & (pat > 0.4)
        bc = np.where(dd[..., None], [0.92, 0.88, 0.8], bc)
        bz = np.sqrt(np.clip(1 - (u / 1.04) ** 2 - ((v + 0.03) / 1.02) ** 2, 0, 1)) * 145 + 8
        cv.put(bm, bz, bc, 0.1)
        kn = ((u + 1.0) / 0.14) ** 2 + ((v + 0.2) / 0.1) ** 2 < 1
        tails = (seg_dist(u, v, -1.0, -0.2, -1.25, 0.25) < 0.06) | (seg_dist(u, v, -1.0, -0.2, -1.15, 0.35) < 0.05)
        cv.put((kn | tails) & ~mhead, 40, band * 0.8, 0.1)
        side = mhead & (np.abs(u) > 0.84) & (v > -0.3) & (v < 0.25)
        cv.alb[side] = mix(cv.alb[side], hair_c, 0.7)
    elif hs == "cap":
        cc = C(p.get("cap_c", (47, 58, 82)))
        crown = ((u / 1.06) ** 2 + ((v + 0.12) / 0.98) ** 2 < 1) & (v < -0.28)
        cz = np.sqrt(np.clip(1 - (u / 1.06) ** 2 - ((v + 0.12) / 0.98) ** 2, 0, 1)) * 150 + 10
        seam = np.exp(-((uf - 0.0) / 0.012) ** 2)
        cv.put(crown, cz, cc * (1 - 0.3 * seam)[..., None] * (0.9 + 0.2 * noise(rng, 6, 1))[..., None], 0.15)
        logo = crown & (np.hypot(uf, v + 0.47) < 0.09)
        cv.alb[logo] = C(p.get("cap_logo", (220, 220, 220)))
        brim = ((uf - 0.02) / 0.80) ** 2 + ((v + 0.25) / 0.15) ** 2 < 1
        brim &= v > -0.30
        cv.put(brim, 175 + 20 * (v + 0.25), cc * 0.75, 0.2)
        cv.alb[mhead & (v > -0.28) & (v < -0.05)] *= 0.55          # cien pod daszkiem
    elif hs == "police":
        navy = C(p.get("cap_c", (70, 84, 112)))
        crown = ((u / 1.22) ** 2 + ((v + 0.50) / 0.42) ** 2 < 1) & (v < -0.36)
        cz = 160 + 30 * np.sqrt(np.clip(1 - (u / 1.22) ** 2 - ((v + 0.5) / 0.42) ** 2, 0, 1))
        cv.put(crown, cz, navy * (0.9 + 0.2 * noise(rng, 8, 1))[..., None], 0.2)
        bandm = (np.abs(u) < 1.02) & (v > -0.42) & (v < -0.27) & ((u / 1.05) ** 2 + ((v + 0.3) / 0.9) ** 2 < 1)
        chk = (((X - cx) // 13).astype(int) + ((Y - 0) // 13).astype(int)) % 2 == 0
        bcol = np.where(chk[..., None], [0.09, 0.11, 0.18], [0.08, 0.10, 0.16])   # granatowy otok, bez szachownicy
        cv.put(bandm, 170, bcol, 0.1)
        peak = ((uf / 0.82) ** 2 + ((v + 0.22) / 0.12) ** 2 < 1) & (v > -0.27)
        cv.put(peak, 182, C((10, 10, 12)), 0.9)
        badge = np.hypot(uf, v + 0.47) < 0.07
        cv.put(badge & crown, 172, C((200, 200, 205)), 0.9)
        cv.alb[mhead & (v > -0.27) & (v < -0.02)] *= 0.6
    elif hs == "hood":
        hood_c = C(p.get("hood_c", (40, 40, 46)))
        outer = (u / 1.32) ** 2 + ((v + 0.05) / 1.22) ** 2 < 1
        opening = (uf / 0.92) ** 2 + ((v - 0.12) / 0.98) ** 2 < 1
        rim_m = outer & ~opening
        hz = np.sqrt(np.clip(1 - (u / 1.32) ** 2 - ((v + 0.05) / 1.22) ** 2, 0, 1)) * 150 + 20
        folds = noise(rng, 40, 2)
        cv.put(rim_m | (outer & ~mhead), hz + 15 * folds, hood_c * (0.8 + 0.4 * folds)[..., None], 0.05)
        shade = np.clip(1 - (v + 0.8) / 0.9, 0, 1) * 0.75
        m = opening & mhead
        cv.alb[m] *= (1 - shade[m])[:, None]

    # ---- okulary
    gl_ = p.get("glasses")
    if gl_:
        lens_c = C(gl_[1]) if gl_[1] is not None else C((0, 0, 0))
        lm = np.zeros((H, W), bool)
        for ue in (-0.33, 0.33):
            if gl_[0] == "rect":
                lm |= (np.abs(uf - ue) < 0.17) & (np.abs(v - 0.06) < 0.07)
            elif gl_[0] == "round":
                lm |= np.hypot(uf - ue, (v - 0.06) * 1.0) < 0.15
            else:
                lm |= (np.abs(uf - ue) < 0.2) & (np.abs(v - 0.05) < 0.075 - 0.04 * ((uf - ue) * np.sign(ue)) ** 2 * 10)
        bridge = (np.abs(uf) < 0.14) & (np.abs(v - 0.02) < 0.018)
        refl = np.clip(1 - np.abs((uf + v * 0.8) % 0.33 - 0.12) / 0.05, 0, 1) * 0.5
        lc = lens_c + refl[..., None] * 0.6
        frame_m = lm & ~np.roll(np.roll(lm, 4, 0), 4, 1) | lm & ~np.roll(np.roll(lm, -4, 0), -4, 1)
        if gl_[1] is not None:
            cv.put(lm, h * 140 + 22, lc, 0.9)
        else:
            cv.gloss[lm] = 0.9
            cv.alb[lm] = cv.alb[lm] * 0.92 + 0.06
            k1 = np.roll(np.roll(lm, 3, 0), 3, 1); k2 = np.roll(np.roll(lm, -3, 0), -3, 1)
            frame_m = (lm & ~(k1 & k2))
        cv.put(bridge | frame_m, h * 140 + 24, C(gl_[2]), 0.7)

    # ---- kolczyk
    if p.get("earring"):
        m, eh, ue = ears[0]
        ec = np.hypot(u - ue + 0.02, v - 0.25) < 0.035
        cv.put(ec, 90, C((240, 200, 80)), 1.0)

    # ---- tors / ubranie
    sw_ = p.get("shoulders", 370.0) + fat * 40
    jr = np.abs((X - cx) / sw_) ** 4 + ((Y - 900) / 320.0) ** 2
    torso = (jr < 1) & (Y > 590)
    tz = np.sqrt(np.clip(1 - jr, 0, 1)) * 0.9 * 120
    wn = noise(rng, 120, 2)
    tz += 120 * 0.07 * np.sin((X - cx) * 0.035 + (Y - 700) * 0.02 + wn * 5)
    cl = p.get("cloth", "bomber")
    c1, c2 = C(p.get("c1", (40, 44, 36))), C(p.get("c2", (140, 28, 58)))
    ac = np.broadcast_to(c1, (H, W, 3)).copy() * (0.9 + 0.2 * noise(rng, 20, 2))[..., None]
    gls = {"suit": 0.1, "coat": 0.05, "cardigan": 0.0, "bomber": 0.35, "leather": 0.7, "tracksuit": 0.4, "hivis": 0.15, "shirt": 0.1, "hoodie": 0.02,
           "harrington": 0.08}[cl]
    open_r = np.hypot((X - cx - 4) / 1.55, (Y - 640))
    under = None
    if cl in ("bomber", "harrington"):
        opening = open_r < 98
        torso &= ~opening
        collar_d = np.abs(open_r - 118)
        under = opening & (Y > 690 + 0.004 * (X - cx) ** 2)
        cv.put(torso, tz, ac, gls)
        mcol = (collar_d < 24) & (Y > 600) & (jr < 1)
        if cl == "bomber":
            ang = np.arctan2(Y - 640, X - cx)
            rib = np.where(((ang * 90 / np.pi) % 2 < 1)[..., None], c1 * 0.5 + 0.03, c1 * 0.3)
            rib = np.where((np.abs(collar_d - 6) < 4)[..., None], c2, rib)
            cv.put(mcol, 132 + 4 * np.cos(ang * 90), rib, 0.1)
            lin = (np.abs(X - cx - 4) < 34) & (Y > 700) & torso
            cv.alb[lin] = [0.85, 0.40, 0.08]
        else:
            tart = ((((X // 10) + (Y // 10)) % 3 == 0) | (X % 23 < 3) | (Y % 23 < 3))
            tc = np.where(tart[..., None], [0.15, 0.25, 0.15], C(p.get("tartan", (158, 31, 31))))
            cv.put(mcol, 132, tc, 0.05)
        cv.put(under, 150, C(p.get("under", (140, 28, 58))), 0.05)
    elif cl == "tracksuit":
        cv.put(torso, tz, ac, gls)
        coll = (np.abs(X - cx - 4) < nk + 22) & (Y > 560) & (Y < 640) & ~mhead
        cv.put(coll, 150 + 0 * Y, c1 * 0.9, gls)
        zp = (np.abs(X - cx - 4) < 3) & (Y > 560)
        cv.alb[zp & (torso | coll)] = [0.75, 0.75, 0.72]
        for s_ in (-1, 1):
            for k in (0, 1):
                d = seg_dist(X, Y, cx + s_ * (150 + k * 16), 610, cx + s_ * (380 + k * 16), 760)
                cv.alb[(d < 5) & torso] = c2
        cv.ID[coll] = 950
    elif cl == "leather":
        vopen = (np.abs(X - cx - 4) < (Y - 600) * 0.55) & (Y > 600)
        cv.put(torso & ~vopen, tz, ac, gls)
        lap = (np.abs(np.abs(X - cx - 4) - (Y - 600) * 0.55 - 26) < 26) & torso & (Y > 610)
        cv.put(lap, tz + 12, c1 * 1.15, gls)
        cv.put(vopen & (Y > 640) & torso.__or__(vopen) & (jr < 1), 150, C(p.get("under", (30, 30, 34))), 0.05)
        for d in (seg_dist(X, Y, cx - 230, 690, cx - 150, 790), seg_dist(X, Y, cx + 160, 700, cx + 240, 780)):
            cv.alb[(d < 3) & torso] = [0.8, 0.8, 0.78]
        patch = (np.hypot(X - cx + 260, Y - 740) < 34) & torso
        cv.alb[patch] = c2
        cv.alb[(np.hypot(X - cx + 260, Y - 740) < 14) & torso] = [0.9, 0.85, 0.7]
    elif cl == "hivis":
        cv.put(torso, tz, ac * 1.05, gls)
        for yy in (690, 745):
            cv.alb[(np.abs(Y - yy) < 9) & torso] = [0.78, 0.80, 0.82]
            cv.gloss[(np.abs(Y - yy) < 9) & torso] = 0.9
        coll = (open_r < 125) & (open_r > 98) & (Y > 600) & (jr < 1)
        cv.put(coll, 135, C((240, 240, 240)), 0.05)
        under = (open_r < 98) & (Y > 640)
        cv.put(under, 150, C((240, 240, 240)), 0.05)
        tie = (np.abs(X - cx - 4) < 14 - (Y - 660) * -0.05) & (Y > 650) & under
        cv.put(tie, 152, C((20, 22, 30)), 0.1)
        radio = (np.abs(X - cx - 190) < 26) & (np.abs(Y - 680) < 44)
        cv.put(radio, 170, C((25, 25, 28)), 0.4)
        cv.alb[radio & (np.abs(Y - 650) < 6) & (np.abs(X - cx - 190) < 18)] = [0.2, 0.5, 0.25]
        cv.ID[radio] = 960
    elif cl == "shirt":
        cv.put(torso, tz, ac, gls)
        if p.get("stripes"):
            sc_ = C(p["stripes"])
            cv.alb[torso & (((X - cx + 400) // 38) % 2 == 0)] = sc_ * (0.9 + 0.2 * noise(rng, 20, 2))[torso & (((X - cx + 400) // 38) % 2 == 0)][:, None]
        vn = (np.abs(X - cx - 4) < (Y - 610) * 0.5) & (Y > 610) & (Y < 700)
        trim = vn & ~(np.abs(X - cx - 4) < (Y - 626) * 0.5)
        cv.put(vn & ~trim, 150, salb, 0.1)
        cv.put(trim, 152, c2, 0.1)
        badge = (np.hypot(X - cx - 160, Y - 740) < 26) & torso
        cv.alb[badge] = c2; cv.alb[(np.hypot(X - cx - 160, Y - 740) < 12) & torso] = [0.95, 0.8, 0.3]
    elif cl in ("suit", "coat", "cardigan"):
        depth = {"suit": 0.55, "coat": 0.35, "cardigan": 0.45}[cl]
        vopen = (np.abs(X - cx - 4) < (Y - 600) * depth + 40) & (Y > 600)
        if cl == "cardigan":
            knit = 0.85 + 0.25 * (np.sin(X * 0.9) * 0.5 + 0.5) * (np.sin(Y * 0.5) * 0.5 + 0.5)
            ac = ac * knit[..., None]
        cv.put(torso & ~vopen, tz, ac, gls)
        lap = (np.abs(np.abs(X - cx - 4) - (Y - 600) * depth - 40 - 22) < 22) & torso & (Y > 605)
        if cl != "cardigan":
            cv.put(lap, tz + 12, c1 * (1.15 if cl == "suit" else 1.25), gls)
        else:
            for yy in (720, 770):
                cv.alb[(np.hypot(X - cx - 4 - (yy - 600) * depth - 52, Y - yy) < 7) & torso] = [0.55, 0.45, 0.3]
        shirt_c = C(p.get("under", (235, 235, 230)))
        cv.put(vopen & (jr < 1.05), 150, shirt_c, 0.05)
        if p.get("tie"):
            tie = (np.abs(X - cx - 4) < 10 + (Y - 640) * 0.06) & (Y > 625) & vopen
            cv.put(tie, 153, C(p["tie"]) * (1 - 0.15 * ((((X + Y) // 8) % 2)))[..., None], 0.2)
            kn = (np.abs(X - cx - 4) < 14) & (Y > 612) & (Y < 632)
            cv.put(kn, 154, C(p["tie"]) * 0.9, 0.2)
        if cl == "suit":
            col_ = (np.abs(np.abs(X - cx - 4) - 34) < 22) & (Y > 588) & (Y < 625) & ~mhead
            cv.put(col_, 156, shirt_c, 0.05)
    elif cl == "hoodie":
        cv.put(torso, tz, ac, gls)
        for s_ in (-1, 1):
            d = seg_dist(X, Y, cx + s_ * 50, 615, cx + s_ * 58, 730)
            cv.put((d < 5) & torso, tz + 8, C((210, 210, 210)), 0.2)
        pk = (np.abs(X - cx) < 170) & (Y > 770)
        cv.alb[pk & torso & (np.abs(Y - 772) < 3)] *= 0.5
    if under is not None:
        pass
    # szalik
    sc_ = p.get("scarf")
    if sc_:
        ring_ = np.abs(np.hypot((X - cx) / 1.35, Y - 600) - 112) < 24
        ring_ &= (Y > 575) & ~mhead
        cols = [C(c) for c in sc_]
        idx = (((X - cx) * 0.6 + Y * 0.3) // 18).astype(int) % len(cols)
        scol = np.stack([cols[i] for i in range(len(cols))])[idx]
        cv.put(ring_, 158 + 6 * np.sin(X * 0.08), scol * (0.9 + 0.2 * noise(rng, 15, 1))[..., None], 0.05)
    # lancuch
    if p.get("chain"):
        d = np.abs(np.hypot((X - cx - 4) / 1.4, Y - 560) - 100)
        m = (d < 4) & (Y > 600) & (((X + Y) // 6) % 2 == 0)
        cv.put(m, 160, C((235, 190, 70)), 1.0)
    # sluchawki na szyi
    if p.get("headphones"):
        band = (np.abs(np.hypot((X - cx) / 1.5, Y - 575) - 100) < 7) & (Y > 560)
        cv.put(band, 165, C((30, 30, 34)), 0.6)
        for s_ in (-1, 1):
            cup = np.hypot((X - cx - s_ * 150) / 0.8, Y - 600) < 40
            cv.put(cup, 180 - 10 * np.hypot(X - cx - s_ * 150, Y - 600) / 40, C(p.get("hp_c", (208, 107, 255))), 0.6)
            cv.alb[cup & (np.hypot((X - cx - s_ * 150) / 0.8, Y - 600) < 20)] = [0.12, 0.12, 0.14]
    # tatuaz na szyi
    if p.get("tattoo"):
        tcx, tcy = cx - 70, 560
        star = np.zeros((H, W), bool)
        for k in range(5):
            a0 = -np.pi / 2 + k * 2 * np.pi / 5
            a1 = -np.pi / 2 + ((k + 2) % 5) * 2 * np.pi / 5
            star |= seg_dist(X, Y, tcx + 30 * np.cos(a0), tcy + 30 * np.sin(a0), tcx + 30 * np.cos(a1), tcy + 30 * np.sin(a1)) < 3
        tm = star & (cv.ID != 0) & (Y > cy + 0.5 * ry) & mneck
        cv.alb[tm] = mix(cv.alb[tm], [0.12, 0.22, 0.3], 0.75)

    # ---------------------------------------------------------------- swiatlo
    fg = cv.Z > -1e2
    Zs = blur(np.where(fg, cv.Z, 0), 2.0)
    gy, gx = np.gradient(Zs)
    nrm = np.dstack([-gx, -gy, np.ones_like(gx)])
    bump = noise(rng, 6, 2) - 0.5
    nrm[..., :2] += bump[..., None] * 0.1
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)

    def lam(d):
        d = np.asarray(d, np.float32); d = d / np.linalg.norm(d)
        return np.clip(nrm @ d, 0, 1)
    key = lam([-0.55, -0.65, 0.55])
    rim = lam([0.95, -0.05, 0.22]) ** 2.2
    fill = lam([-0.2, 0.4, 0.9])
    ao = np.clip(1 - (blur(Zs, 9) - Zs) * 0.035, 0.35, 1.0) * np.clip(1 - (blur(Zs, 3) - Zs) * 0.09, 0.25, 1.0)
    hsm = np.roll(np.roll(mhead.astype(np.float32), 34, 0), 22, 1)
    cast = 1 - 0.55 * blur(hsm, 10) * (~mhead)
    key_c = C(p.get("key_c", (1.05, 0.86, 0.66)))
    rim_c = C(p.get("rim_c", (1.15, 0.28, 0.16)))
    light = (key[..., None] * key_c * 1.05 * cast[..., None] + fill[..., None] * C((0.14, 0.16, 0.24)) * 1.2) \
        * ao[..., None] + rim[..., None] * rim_c * p.get("rim", 0.85)
    col = cv.alb * light
    hv = np.array([-0.55, -0.65, 1.55]); hv /= np.linalg.norm(hv)
    spec = np.clip(nrm @ hv, 0, 1)
    col += (spec ** 28 * cv.gloss)[..., None] * key_c * 0.9
    hr = np.array([0.95, -0.05, 1.22]); hr /= np.linalg.norm(hr)
    col += ((np.clip(nrm @ hr, 0, 1) ** 30) * cv.gloss * 0.8)[..., None] * rim_c * 0.7

    # ---------------------------------------------------------------- tlo
    bgv = np.clip(1 - np.hypot((X - 560) / 420, (Y - 250) / 520), 0, 1)
    smoke = noise(rng, 90, 5)
    bg = np.zeros((H, W, 3), np.float32) + C(p.get("bg", (0.05, 0.05, 0.08)))
    bg += (bgv ** 1.6 * (0.6 + 0.6 * smoke))[..., None] * rim_c * 0.5
    bg += (np.clip(1 - np.hypot((X - 90) / 260, (Y - 120) / 260), 0, 1) ** 2 * smoke)[..., None] * key_c * 0.3
    crowd = np.zeros((H, W), np.float32)
    for _ in range(14):
        hx, hy = rng.uniform(0, W), rng.uniform(430, 560)
        rr = rng.uniform(26, 42)
        crowd = np.maximum(crowd, (np.hypot(X - hx, Y - hy) < rr).astype(np.float32))
        crowd = np.maximum(crowd, ((np.abs(X - hx) < rr * 1.9) & (Y > hy + rr * 0.8)).astype(np.float32))
    bg *= (1 - 0.75 * blur(crowd, 4))[..., None]
    if p.get("bg_fx") == "lasers":
        for k in range(6):
            a = rng.uniform(-0.6, 0.6)
            d = np.abs((X - 600) * np.sin(a) - (Y - 0) * np.cos(a) + rng.uniform(-200, 200))
            bg += np.exp(-(d / 3) ** 2)[..., None] * C(((0.9, 0.3, 1.0), (0.2, 1.0, 0.9))[k % 2]) * 0.6
    if p.get("bg_fx") == "blues":
        bg += (np.clip(1 - np.hypot((X - 80) / 300, (Y - 200) / 300), 0, 1) ** 2)[..., None] * C((0.1, 0.25, 0.9)) * 0.7
    img = np.where(fg[..., None], col, bg)

    # ---------------------------------------------------------------- komiks
    lum = img @ np.array([0.3, 0.55, 0.15])
    ID = cv.ID
    edge = (ID != np.roll(ID, 1, 0)) | (ID != np.roll(ID, 1, 1))
    zj = np.abs(Zs - np.roll(Zs, 1, 0)) + np.abs(Zs - np.roll(Zs, 1, 1))
    ink = np.clip(blur((edge | (zj > 6)).astype(np.float32), 0.9) * 1.6, 0, 1)
    img = img * (1 - 0.85 * ink[..., None])
    dark = blur(lum, 2)
    hat = (((X + Y) % 7 < 1.4) & (dark < 0.11)) | (((X - Y) % 7 < 1.4) & (dark < 0.05))
    img = np.where((hat & fg)[..., None], img * 0.45, img)
    img = np.clip(img, 0, 1)
    img = np.round(img ** 0.95 * 14) / 14 * 0.55 + img * 0.45
    img = np.clip((img - 0.5) * 1.12 + 0.5, 0, 1)
    img += (rng.random((H, W, 1)) - 0.5) * 0.035
    vig = np.clip(1 - np.hypot((X - W / 2) / (W * 0.75), (Y - H / 2) / (H * 0.75)) ** 2, 0.35, 1)
    img *= vig[..., None]
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    return im.crop((40, 70, W - 40, H - 30)).resize((W, H), Image.LANCZOS)


# ------------------------------------------------------------------ ramka
def frame(inner, name, accent, seed):
    rng = np.random.default_rng(seed + 99)
    b = 44
    iw, ih = inner.size
    FW, FH = iw + 2 * b, ih + 2 * b
    yy, xx = np.mgrid[0:FH, 0:FW].astype(np.float32)

    def nz(s):
        g = (rng.random((FH // s + 2, FW // s + 2)) * 255).astype(np.uint8)
        return np.asarray(Image.fromarray(g).resize(((FW // s + 2) * s, (FH // s + 2) * s), Image.BICUBIC),
                          np.float32)[:FH, :FW] / 255
    n1, n2 = nz(4), nz(16)
    dl, dt, dr, db = xx, yy, FW - 1 - xx, FH - 1 - yy
    dmin = np.minimum(np.minimum(dl, dt), np.minimum(dr, db))
    m = np.zeros((FH, FW, 3), np.float32) + [0.42, 0.43, 0.44]
    bevel = np.where((dt <= np.minimum(dl, np.minimum(dr, db))) | (dl <= np.minimum(dt, np.minimum(dr, db))), 1.25, 0.68)
    bevel = np.where(dmin > b - 10, 2.0 - bevel, bevel)
    m *= bevel[..., None] * (0.85 + 0.3 * n1)[..., None] * (0.95 + 0.05 * np.sin(yy * 1.7 + n1 * 8))[..., None]
    corner = np.clip(1 - np.minimum(np.minimum(np.hypot(dl, dt), np.hypot(dr, dt)),
                                    np.minimum(np.hypot(dl, db), np.hypot(dr, db))) / (b * 2.5), 0, 1)
    rust = np.clip((n2 - 0.62) * 4 + (n1 - 0.5) * 1.4 + np.clip(1 - dmin / (b * 0.9), 0, 1) * 0.5 + corner * 0.9, 0, 1)
    rc = np.array([0.45, 0.20, 0.08]) * (0.7 + 0.6 * n1)[..., None]
    m = m * (1 - rust[..., None]) + rc * rust[..., None]
    out = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8))
    out.paste(inner, (b, b))
    a = np.asarray(out).astype(np.float32) / 255
    ins = (xx >= b) & (xx < FW - b) & (yy >= b) & (yy < FH - b)
    din = np.minimum(np.minimum(xx - b, yy - b), np.minimum(FW - b - 1 - xx, FH - b - 1 - yy))
    a *= (1 - np.where(ins, np.clip(1 - din / 22, 0, 1) ** 2 * 0.7, 0))[..., None]
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(out)
    d.rectangle([6, 6, FW - 7, FH - 7], outline=(30, 28, 26), width=2)
    d.rectangle([b - 10, b - 10, FW - b + 9, FH - b + 9], outline=(24, 22, 20), width=3)
    for (px, py) in [(b / 2, b / 2), (FW - b / 2, b / 2), (b / 2, FH - b / 2), (FW - b / 2, FH - b / 2),
                     (FW / 2, b / 2), (b / 2, FH / 2), (FW - b / 2, FH / 2)]:
        d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(40, 36, 32))
        d.ellipse([px - 7, py - 8, px + 6, py + 5], fill=(150, 148, 142))
        d.ellipse([px - 4, py - 6, px + 1, py - 1], fill=(215, 212, 204))
        for k in range(int(rng.integers(2, 5))):
            x0 = px + rng.uniform(-5, 5)
            d.line([(x0, py + 8), (x0 + rng.uniform(-2, 2), py + 8 + rng.uniform(10, 30))], fill=(110, 52, 22), width=2)
    for _ in range(60):
        x0, y0 = rng.uniform(0, FW), rng.uniform(0, FH)
        if b < x0 < FW - b and b < y0 < FH - b:
            continue
        an, L = rng.uniform(0, np.pi), rng.uniform(6, 26)
        d.line([(x0, y0), (x0 + np.cos(an) * L, y0 + np.sin(an) * L)], fill=(200, 196, 188), width=1)
    f = ImageFont.truetype(FONT, 30)
    pw = max(200, int(f.getlength(name)) + 70); ph = 50
    px0, py0 = FW / 2 - pw / 2, FH - b - ph / 2 - 4
    d.rectangle([px0 - 3, py0 - 3, px0 + pw + 3, py0 + ph + 3], fill=(26, 24, 22))
    d.rectangle([px0, py0, px0 + pw, py0 + ph], fill=(70, 66, 60))
    d.rectangle([px0 + 3, py0 + 3, px0 + pw - 3, py0 + ph - 3], outline=(110, 104, 96), width=2)
    for qx in (px0 + 12, px0 + pw - 12):
        d.ellipse([qx - 4, py0 + ph / 2 - 4, qx + 4, py0 + ph / 2 + 4], fill=(160, 156, 148))
    d.text((FW / 2, py0 + ph / 2 + 1), name, font=f, fill=accent, anchor="mm")
    return out


# ------------------------------------------------------------------ obsada
CLUB = (140, 28, 58)       # bordo
GOLD = (255, 197, 61)
SKIN_L, SKIN_M, SKIN_T, SKIN_D = (224, 179, 148), (217, 169, 138), (201, 144, 110), (120, 80, 58)
CAST = {
    "mac": dict(name="MAC", acc=GOLD, seed=11, skin=SKIN_L, hair="side", hair_c=(150, 112, 70), facial="light",
                expr="cold", open=0.0, smile=0.15, sneer=0.6, brow_in=0.35, brow_raise=(0.0, 0.04), eye_open=0.8,
                look=0.0, iris=(70, 95, 120), cloth="harrington", c1=(48, 58, 82), under=CLUB, scarf=[CLUB, GOLD],
                chain=True, turn=-0.06, key_c=(1.05, 0.9, 0.7), rim_c=(1.1, 0.8, 0.25), wrinkles=0.3, folds=0.3,
                scars=[[(0.38, -0.26), (0.46, -0.12)]], shine=0.15, neck=112),
    "nippy": dict(name="NIPPY", acc=(154, 208, 255), seed=12, skin=(230, 189, 156), hair="cap", hair_c=(42, 32, 24),
                  cap_c=(47, 58, 82), cap_logo=(154, 208, 255), facial="none", expr="sly", open=0.25, smile=0.6,
                  sneer=-0.5, teeth=True, gap=True, brow_in=0.0, brow_raise=(0.06, -0.02), eye_open=0.75, look=0.035,
                  rx=128, ry=180, narrow=1.0, ears=1.0, nose=1.25, acne=True, cloth="tracksuit", c1=CLUB,
                  c2=(154, 208, 255), turn=0.1, rim_c=(0.3, 0.6, 1.2), neck=88, shoulders=320, flush=0.4,
                  cheek=0.6, wrinkles=0.0),
    "banger": dict(name="BANGER", acc=(255, 107, 61), seed=13, skin=SKIN_L, hair="buzz", hair_c=(70, 48, 30),
                   facial="stubble", expr="shout", open=1.0, smile=-0.3, mouth_w=0.3, teeth=True, brow_in=1.0,
                   eye_open=0.9, broken=0.8, nose=1.15, cloth="bomber", c1=(32, 36, 30), under=CLUB, turn=0.08,
                   rim_c=(1.3, 0.35, 0.12), rim=1.0, bloodshot=True, wrinkles=0.8,
                   scars=[[(-0.45, -0.55), (-0.3, -0.62)]], tattoo=True, flush=1.4),
    "disco": dict(name="DISCO", acc=(208, 107, 255), seed=14, skin=(231, 193, 162), hair="spiky", hair_c=(224, 91, 208),
                  hair_tip=(255, 240, 140), facial="none", expr="grin", open=0.45, smile=1.0, teeth=True,
                  brow_in=-0.2, brow_raise=(0.05, 0.05), glasses=("round", (0.55, 0.15, 0.7), (230, 230, 240)),
                  earring=True, glitter=True, headphones=True, cloth="hoodie", c1=(30, 30, 36), turn=-0.04,
                  key_c=(0.9, 0.7, 1.05), rim_c=(0.3, 1.1, 1.0), bg_fx="lasers", rx=140, ry=182, wrinkles=0.0,
                  folds=0.7, neck=100),
    "rusty": dict(name="RUSTY", acc=(201, 201, 207), seed=15, skin=SKIN_M, hair="bandana", band_c=CLUB,
                  hair_c=(110, 60, 30), facial="beard", expr="grim", open=0.0, smile=-0.25, brow_in=0.7,
                  eye_open=0.7, cloth="leather", c1=(22, 22, 24), c2=CLUB, under=(40, 40, 44), turn=0.05,
                  rim_c=(0.9, 0.9, 1.0), rx=162, ry=192, jaw=0.4, bags=True, wrinkles=1.0, earring=True,
                  scars=[[(0.42, -0.02), (0.52, 0.22)]], neck=135, shoulders=400),
    "tank": dict(name="TANK", acc=(127, 217, 122), seed=16, skin=SKIN_L, hair="bald", facial="stubble", expr="angry",
                 open=0.55, smile=-0.6, teeth=True, brow_in=1.0, eye_open=0.85, fat=1.0, rx=170, ry=192,
                 cloth="bomber", c1=(40, 46, 36), under=CLUB, turn=0.0, rim_c=(0.5, 1.1, 0.4), neck=140,
                 scars=[[(-0.55, -0.62), (-0.42, -0.7), (-0.28, -0.74)]], wrinkles=0.8, shine=0.7, flush=1.2),
    "kibic": dict(name="KIBIC", acc=(255, 255, 255), seed=17, skin=(226, 182, 150), hair="curly", hair_c=(106, 74, 42),
                  facial="none", expr="cheer", open=0.8, smile=0.8, teeth=True, brow_in=-0.3,
                  brow_raise=(0.06, 0.06), eye_open=1.1, freckles=True, cloth="shirt", c1=CLUB, c2=(255, 255, 255),
                  scarf=[CLUB, (240, 240, 240)], turn=0.03, rim_c=(1.0, 0.85, 0.6), rx=140, ry=180, wrinkles=0.0,
                  neck=100),
    "rywal": dict(name="RYWAL", acc=(140, 180, 255), seed=18, skin=SKIN_M, hair="short", hair_c=(43, 32, 22),
                  facial="stubble", expr="snarl", open=0.35, smile=-0.4, sneer=0.8, teeth=True, brow_in=0.9,
                  eye_open=0.8, cloth="shirt", c1=(29, 79, 156), c2=(233, 238, 248), stripes=(233, 238, 248),
                  turn=-0.08, rim_c=(0.25, 0.45, 1.3), key_c=(0.9, 0.9, 1.0), bg_fx="blues", nose=1.1),
    "rywal_lysy": dict(name="RYWAL", acc=(140, 180, 255), seed=31, skin=(214, 160, 128), hair="bald", facial="horseshoe",
                       hair_c=(120, 90, 60), expr="shout", open=0.9, smile=-0.5, mouth_w=0.3, teeth=True, brow_in=1.0,
                       eye_open=0.95, bloodshot=True, fat=0.4, rx=166, ry=186, jaw=0.6, broken=1.0, nose=1.2,
                       cloth="bomber", c1=(24, 40, 78), under=(233, 238, 248), scarf=[(29, 79, 156), (233, 238, 248)],
                       turn=0.07, rim_c=(0.3, 0.55, 1.4), rim=1.1, bg_fx="blues", wrinkles=0.9, flush=1.5,
                       scars=[[(-0.4, -0.5), (-0.2, -0.42)]], neck=140, shoulders=410, tattoo=True),
    "rywal_mlody": dict(name="RYWAL", acc=(140, 180, 255), seed=32, skin=(236, 198, 170), hair="hood",
                        hood_c=(29, 60, 128), hair_c=(200, 170, 110), facial="none", expr="sly", open=0.2, smile=0.5,
                        sneer=-0.7, teeth=True, brow_in=0.2, eye_open=0.7, look=-0.04, rx=126, ry=176, narrow=1.0,
                        nose=0.9, acne=True, freckles=True, cloth="tracksuit", c1=(29, 79, 156), c2=(233, 238, 248),
                        turn=-0.1, key_c=(0.95, 0.95, 1.05), rim_c=(0.4, 0.7, 1.4), wrinkles=0.0, folds=0.2,
                        neck=82, shoulders=300, earring=True),
    "rywal_rudy": dict(name="RYWAL", acc=(140, 180, 255), seed=33, skin=(238, 196, 168), hair="mullet",
                       hair_c=(176, 84, 36), facial="beard", expr="grin", open=0.5, smile=0.9, teeth=True, gap=True,
                       brow_in=-0.1, brow_raise=(0.07, 0.0), eye_open=0.9, iris=(70, 130, 90), freckles=True,
                       rx=150, ry=196, cheek=1.3, ears=0.6, cloth="harrington", c1=(220, 222, 214), tartan=(30, 70, 150),
                       under=(29, 79, 156), turn=0.04, rim_c=(0.3, 0.5, 1.3), bg_fx="blues", wrinkles=0.4,
                       flush=1.6, neck=115),
    "rywal_okulary": dict(name="RYWAL", acc=(140, 180, 255), seed=34, skin=(196, 140, 104), hair="short",
                          hair_c=(20, 18, 16), recede=0.12, facial="stubble", expr="cold", open=0.0, smile=-0.1,
                          sneer=0.5, brow_in=0.6, eye_open=0.7, glasses=("wrap", (0.08, 0.12, 0.25), (20, 20, 24)),
                          rx=142, ry=200, jaw=0.3, nose=1.3, chin=1.4, cloth="leather", c1=(20, 24, 40),
                          c2=(29, 79, 156), under=(233, 238, 248), chain=True, turn=-0.07, key_c=(0.95, 0.9, 0.95),
                          rim_c=(0.25, 0.4, 1.3), rim=1.0, wrinkles=0.6, neck=125, shoulders=390,
                          scars=[[(0.3, 0.15), (0.5, 0.3)]]),
    "szef": dict(name="SZEF", acc=(233, 238, 248), seed=19, skin=SKIN_M, hair="buzz", hair_c=(27, 20, 16),
                 facial="goatee", expr="cold", open=0.15, smile=0.1, sneer=1.0, teeth=True, gold_tooth=True,
                 brow_in=0.5, brow_raise=(0.0, 0.05), eye_open=0.65, fat=0.6, rx=165, ry=195, jaw=0.5,
                 cloth="leather", c1=(18, 18, 22), c2=(29, 79, 156), under=(233, 238, 248), chain=True,
                 turn=-0.05, rim_c=(0.3, 0.5, 1.3), scars=[[(0.12, -0.3), (0.28, 0.0)], [(-0.5, 0.3), (-0.35, 0.45)]],
                 wrinkles=0.9, bags=True, neck=145, shoulders=410),
    "policjant": dict(name="POLICJA", acc=(90, 169, 255), seed=20, skin=(222, 170, 140), hair="police",
                      hair_c=(60, 45, 35), facial="mustache", expr="stern", open=0.0, smile=-0.2, brow_in=0.6,
                      eye_open=0.8, cloth="suit", c1=(66, 82, 112), under=(150, 166, 196), tie=(24, 28, 44),
                      turn=0.06, key_c=(1.0, 0.95, 0.85), rim_c=(0.25, 0.4, 1.4), rim=1.0, bg_fx="blues",
                      wrinkles=0.7, bags=True, neck=118),
    "policjantka": dict(name="POLICJA", acc=(90, 169, 255), seed=41, skin=(232, 190, 164), hair="police",
                        hair_c=(120, 78, 44), facial="none", expr="stern", open=0.0, smile=-0.1, brow_in=0.3,
                        eye_open=0.95, lashes=True, lip_c=(160, 70, 74), rx=130, ry=172, nose=0.75, chin=0.6,
                        brow_th=0.025, brow_ridge=0.5, wrinkles=0.0, folds=0.0, shoulders=310, neck=82,
                        cloth="suit", c1=(66, 82, 112), under=(150, 166, 196), tie=(24, 28, 44), turn=-0.07,
                        rim_c=(0.25, 0.4, 1.4), rim=1.0, bg_fx="blues"),
    "drogowka": dict(name="DROGÓWKA", acc=(90, 169, 255), seed=42, skin=(226, 174, 144), hair="police",
                     cap_c=(226, 226, 220), hair_c=(40, 32, 26), facial="stubble", expr="stern", open=0.0,
                     smile=-0.3, brow_in=0.5, eye_open=0.8, cloth="leather", c1=(34, 36, 46), under=(150, 166, 196),
                     turn=0.07, rim_c=(0.25, 0.4, 1.4), rim=1.0, bg_fx="blues", wrinkles=0.5, neck=116),
    "sierzant": dict(name="POLICJA", acc=(90, 169, 255), seed=43, skin=(226, 168, 140), hair="police",
                     hair_c=(150, 146, 140), facial="mustache", expr="grumpy", open=0.0, smile=-0.4, brow_in=0.5,
                     eye_open=0.65, fat=0.9, cloth="suit", c1=(58, 72, 100), under=(150, 166, 196), tie=(24, 28, 44),
                     turn=-0.05, rim_c=(0.25, 0.4, 1.4), rim=1.0, bg_fx="blues", wrinkles=1.3, bags=True, flush=1.4),
    "prewencja": dict(name="PREWENCJA", acc=(90, 169, 255), seed=44, skin=(218, 168, 138), hair="cap",
                      cap_c=(58, 70, 58), cap_logo=(200, 190, 140), hair_c=(50, 38, 28), facial="stubble", expr="angry",
                      open=0.0, smile=-0.5, brow_in=0.9, eye_open=0.75, cloth="harrington", c1=(70, 84, 68),
                      tartan=(50, 60, 50), under=(40, 46, 40), turn=0.05, rim_c=(0.25, 0.4, 1.4), rim=1.0,
                      bg_fx="blues", jaw=0.3, neck=128),
    "diler": dict(name="DILER", acc=(195, 139, 255), seed=21, skin=SKIN_D, hair="hood", hood_c=(36, 36, 42),
                  hair_c=(20, 18, 18), facial="goatee", expr="smirk", open=0.0, smile=0.35, sneer=-0.8,
                  brow_in=0.2, brow_raise=(0.0, -0.03), eye_open=0.7, look=-0.03, chain=True, gold_tooth=True,
                  cloth="hoodie", c1=(36, 36, 42), turn=-0.07, key_c=(0.9, 0.8, 0.7), rim_c=(0.8, 0.45, 1.2),
                  wrinkles=0.1, shine=0.4, iris=(40, 28, 20)),
    "babcia": dict(name="PRZECHODNIA", acc=(230, 210, 170), seed=31, skin=(226, 186, 160), hair="headscarf",
                   band_c=(120, 40, 50), hair_c=(200, 198, 192), facial="none", expr="tsk", open=0.0, smile=-0.5,
                   brow_in=0.6, eye_open=0.75, glasses=("round", None, (150, 120, 60)), wrinkles=1.6, folds=1.0,
                   bags=True, rx=138, ry=176, narrow=1.0, cloth="coat", c1=(92, 64, 44), under=(200, 190, 170),
                   turn=0.08, key_c=(1.05, 0.92, 0.75), rim_c=(0.8, 0.6, 0.4), rim=0.5, neck=92, shoulders=320,
                   cheek=1.3, nose=1.1, shine=0.05, iris=(90, 110, 120)),
    "biznesmen": dict(name="PRZECHODZIEŃ", acc=(200, 210, 230), seed=32, skin=(224, 184, 156), hair="side",
                      hair_c=(70, 66, 62), recede=0.06, facial="none", expr="worried", open=0.2, smile=-0.3,
                      teeth=False, brow_in=-0.5, brow_raise=(0.05, 0.05), eye_open=1.15,
                      glasses=("rect", None, (30, 30, 34)), cloth="suit", c1=(36, 42, 60), tie=(150, 30, 40),
                      turn=-0.05, key_c=(1.0, 0.95, 0.85), rim_c=(0.6, 0.7, 1.0), rim=0.6, wrinkles=1.0,
                      rx=148, ry=192, neck=108),
    "studentka": dict(name="PRZECHODNIA", acc=(255, 190, 200), seed=33, skin=(236, 198, 172), hair="long",
                      hair_c=(176, 132, 80), facial="none", expr="annoyed", open=0.0, smile=-0.15, sneer=0.3,
                      brow_in=0.25, brow_raise=(0.0, 0.05), eye_open=1.0, lashes=True, lip_c=(170, 60, 70),
                      iris=(70, 110, 80), earring=True, rx=128, ry=170, narrow=1.0, nose=0.75, chin=0.6,
                      brow_th=0.025, brow_ridge=0.5, cheek=0.8, wrinkles=0.0, folds=0.0, cloth="cardigan",
                      c1=(60, 90, 70), under=(220, 210, 190), shoulders=300, neck=78, turn=0.07,
                      key_c=(1.05, 0.9, 0.78), rim_c=(0.9, 0.5, 0.7), rim=0.6, shine=0.15, flush=0.5),
    "dziadek": dict(name="PRZECHODZIEŃ", acc=(210, 200, 180), seed=34, skin=(214, 166, 136), hair="flatcap",
                    cap_c=(108, 96, 80), hair_c=(225, 225, 220), facial="mustache", expr="grumpy", open=0.0,
                    smile=-0.4, brow_in=0.4, brow_th=0.05, brow_c=(220, 220, 215), eye_open=0.6, bags=True,
                    wrinkles=1.8, folds=1.2, nose=1.3, cloth="coat", c1=(70, 72, 68), under=(180, 170, 150),
                    scarf=[(90, 30, 30), (60, 20, 20)], turn=-0.09, key_c=(1.05, 0.9, 0.72), rim_c=(0.7, 0.7, 0.9),
                    rim=0.5, neck=100, flush=1.3, ears=0.7),
    # --- przechodnie, druga tura
    "punk": dict(name="PRZECHODZIEŃ", acc=(150, 230, 120), seed=51, skin=(230, 188, 162), hair="spiky",
                 hair_c=(70, 150, 60), hair_tip=(190, 230, 80), facial="none", expr="sneer", open=0.0, sneer=0.8,
                 brow_in=0.5, eye_open=0.8, earring=True, rx=138, ry=184, cloth="leather", c1=(28, 28, 32),
                 under=(150, 30, 34), neck=100, turn=0.07, chain=True, wrinkles=0.1, rim_c=(0.5, 1.0, 0.4)),
    "pani": dict(name="PRZECHODNIA", acc=(230, 180, 200), seed=52, skin=(230, 184, 158), hair="curly",
                 hair_c=(140, 62, 38), facial="none", expr="tsk", open=0.0, smile=-0.3, brow_in=0.2, lashes=True,
                 lip_c=(176, 50, 64), earring=True, rx=142, ry=176, nose=0.9, chin=0.7, brow_th=0.022, brow_ridge=0.5,
                 cheek=1.2, wrinkles=0.7, folds=0.6, cloth="coat", c1=(120, 60, 84), under=(226, 214, 200),
                 shoulders=320, neck=88, turn=-0.06, key_c=(1.05, 0.92, 0.78), rim_c=(0.9, 0.5, 0.7), rim=0.6),
    "ksiadz": dict(name="PRZECHODZIEŃ", acc=(220, 220, 220), seed=53, skin=(226, 180, 152), hair="side", recede=0.1,
                   hair_c=(110, 104, 98), facial="none", expr="worried", open=0.0, smile=0.15, brow_in=-0.3,
                   eye_open=0.9, glasses=("round", None, (60, 54, 44)), cloth="suit", c1=(18, 18, 22),
                   under=(20, 20, 24), turn=0.05, wrinkles=1.1, flush=1.2, rim_c=(0.8, 0.7, 0.5), rim=0.6, neck=108),
    "handlarz": dict(name="PRZECHODZIEŃ", acc=(240, 200, 120), seed=54, skin=(214, 160, 128), hair="mullet",
                     hair_c=(50, 36, 26), facial="mustache", expr="smirk", open=0.0, smile=0.3, brow_in=0.1,
                     eye_open=0.75, chain=True, gold_tooth=True, cloth="tracksuit", c1=(40, 96, 120), turn=-0.06,
                     wrinkles=0.8, flush=1.2, rim_c=(1.0, 0.8, 0.4), rim=0.6),
    "metal": dict(name="PRZECHODZIEŃ", acc=(180, 180, 200), seed=55, skin=(224, 182, 156), hair="long",
                  hair_c=(44, 34, 28), facial="goatee", expr="annoyed", open=0.0, smile=-0.2, brow_in=0.4,
                  eye_open=0.75, cloth="leather", c1=(54, 76, 110), under=(18, 18, 20), rx=136, ry=186, neck=104,
                  turn=0.07, wrinkles=0.2, rim_c=(0.5, 0.6, 1.0), rim=0.6),
    "zolnierz": dict(name="ŻOŁNIERZ", acc=(170, 200, 140), seed=56, skin=(224, 176, 146), hair="buzz",
                     hair_c=(80, 58, 38), facial="none", expr="smirk", open=0.0, smile=0.2, brow_in=0.1, ears=0.8,
                     cloth="harrington", c1=(86, 92, 62), tartan=(70, 76, 50), under=(110, 106, 76), turn=-0.07,
                     wrinkles=0.0, freckles=True, neck=112, rim_c=(0.7, 0.8, 0.5), rim=0.6),
    "listonosz": dict(name="LISTONOSZ", acc=(240, 190, 90), seed=57, skin=(220, 168, 138), hair="police",
                      cap_c=(44, 56, 84), hair_c=(90, 70, 50), facial="mustache", expr="worried", open=0.0, smile=0.1,
                      brow_in=-0.1, eye_open=0.9, cloth="coat", c1=(44, 56, 84), under=(170, 182, 204), tie=(30, 34, 50),
                      turn=0.06, wrinkles=0.8, flush=1.2, rim_c=(0.9, 0.7, 0.4), rim=0.6),
    "uczen": dict(name="PRZECHODZIEŃ", acc=(255, 170, 90), seed=58, skin=(236, 196, 170), hair="cap",
                  cap_c=(180, 40, 44), cap_logo=(240, 236, 226), hair_c=(120, 84, 50), facial="none", expr="worried",
                  open=0.1, smile=0.1, brow_in=-0.3, eye_open=1.15, freckles=True, rx=130, ry=166, nose=0.75, chin=0.6,
                  ears=0.7, brow_th=0.025, brow_ridge=0.4, wrinkles=0.0, folds=0.0, cloth="tracksuit", c1=(60, 96, 170),
                  shoulders=290, neck=76, turn=0.07, rim_c=(1.0, 0.7, 0.4), rim=0.6),
    "elegantka": dict(name="PRZECHODNIA", acc=(240, 210, 170), seed=59, skin=(236, 196, 170), hair="short",
                      hair_c=(206, 170, 104), facial="none", expr="annoyed", open=0.0, smile=-0.1, brow_in=0.1,
                      eye_open=0.9, lashes=True, lip_c=(190, 30, 44), earring=True, rx=128, ry=174, nose=0.75, chin=0.65,
                      brow_th=0.022, brow_ridge=0.5, wrinkles=0.1, folds=0.1, cloth="coat", c1=(176, 148, 108),
                      under=(30, 28, 30), scarf=[(150, 30, 44), (176, 60, 66)], shoulders=300, neck=78, turn=-0.07,
                      rim_c=(1.0, 0.8, 0.5), rim=0.6, shine=0.15),
    "zakonnica": dict(name="SIOSTRA", acc=(220, 220, 230), seed=60, skin=(232, 190, 164), hair="headscarf",
                      band_c=(26, 26, 30), dots=9, hair_c=(232, 230, 224), facial="none", expr="worried", open=0.0,
                      smile=0.15, brow_in=-0.2, eye_open=0.9, glasses=("round", None, (110, 100, 80)), rx=132, ry=172,
                      nose=0.85, chin=0.7, wrinkles=0.8, cloth="coat", c1=(24, 24, 28), under=(228, 226, 220),
                      shoulders=310, neck=86, turn=0.06, rim_c=(0.6, 0.7, 1.0), rim=0.5),
    "robotnik": dict(name="PRZECHODZIEŃ", acc=(255, 170, 70), seed=61, skin=(208, 154, 122), hair="cap",
                     cap_c=(60, 68, 86), cap_logo=(60, 68, 86), hair_c=(70, 54, 40), facial="stubble", expr="grumpy",
                     open=0.0, smile=-0.3, brow_in=0.3, eye_open=0.7, bags=True, cloth="harrington", c1=(70, 84, 112),
                     tartan=(60, 72, 96), under=(150, 120, 90), turn=-0.06, wrinkles=1.2, flush=1.4,
                     rim_c=(1.0, 0.7, 0.35), rim=0.6),
    "wasacz": dict(name="PRZECHODZIEŃ", acc=(220, 200, 170), seed=62, skin=(222, 170, 140), hair="side", recede=0.14,
                   hair_c=(74, 54, 38), facial="mustache", expr="stern", open=0.0, smile=-0.1, brow_in=0.2, eye_open=0.85,
                   fat=0.3, cloth="leather", c1=(92, 62, 42), under=(190, 176, 150), turn=0.06, wrinkles=0.9, flush=1.2,
                   rim_c=(1.0, 0.75, 0.45), rim=0.6),
}


def run(key):
    p = CAST[key]
    im = portrait(p)
    full = frame(im, p["name"], p["acc"], p["seed"])
    full.save(f"{OUT}/{key}_duzy.png")
    full.resize((full.width // 2, full.height // 2), Image.LANCZOS).save(f"{OUT}/{key}.png")
    full.resize((128, 156), Image.LANCZOS).save(f"{OUT}/{key}_ikona.png")
    print(key, flush=True)
    return full


def sheet(keys):
    ims = [Image.open(f"{OUT}/{k}.png") for k in keys]
    w, h = ims[0].size
    cols = 4 if len(ims) > 6 else len(ims)
    rows = (len(ims) + cols - 1) // cols
    s = Image.new("RGB", (cols * w + (cols + 1) * 12, rows * h + (rows + 1) * 12), (18, 18, 22))
    for i, im in enumerate(ims):
        s.paste(im, (12 + (i % cols) * (w + 12), 12 + (i // cols) * (h + 12)))
    s.save(f"{OUT}/arkusz_postaci.png")


if __name__ == "__main__":
    keys = sys.argv[1:] or list(CAST)
    for k in keys:
        run(k)
    if not sys.argv[1:]:
        sheet(list(CAST))
