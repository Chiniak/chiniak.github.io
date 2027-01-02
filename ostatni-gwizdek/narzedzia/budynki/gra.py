"""Sprite'y budynkow do gry 'Ostatni gwizdek' (noc, rzut i skala gry).
Skala gry: 1 kafel = 32 px swiata = 3.2 m (10 px/m), dzialka 7x3 kafli = 22.4 x 9.6 m.
Wysokosci sciskane ZS (budynki nizsze, zeby nie zaslanialy ulic).
Wyjscie: ../wyniki/gra/*.webp + manifest.json (origin = piksel naroznika NW dzialki, z=0).
Uzycie: python3 gra.py [nazwa ...]"""
import sys, os, json
ARGS, sys.argv = sys.argv[1:], sys.argv[:1]
import numpy as np
from PIL import Image, ImageDraw
import textures as T
from textures import PPM, shade, jitter
T.NIGHT = 0.42
T.SHOP_LIT = True
import geometry as G
import buildings as B
import pub
import extra as X
import herb
from render import Scene, render, grade, ZF, F_EMISSIVE, F_DOUBLE

pub.NAME = ""
pub.WIN_LIT = True
pub.PROPS = False
pub.PL = True                 # polska piwiarnia z lat 90., nie angielski pub
pub.GREEN = (78, 58, 40)      # brazowa stolarka i lamperia
pub.GOLD = (150, 140, 118)    # matowe listwy zamiast zlota

OUT = "../wyniki/gra"
os.makedirs(OUT, exist_ok=True)
LW, LD = 22.4, 9.6
ZS = 0.66
GPM = 10.0          # px swiata gry na metr
SS = 2.0            # rozdzielczosc sprite'a wzgledem px swiata (RS=2)
NIGHT = dict(sun=(-0.35, 0.55, 0.9), sun_col=(0.30, 0.34, 0.46), sky_col=(0.24, 0.27, 0.38))
SIGN_BG = (16, 18, 24)


def zpx(z):
    return round(z * ZS * ZF * GPM, 2)


# ------------------------------------------------------------ parter: szeroka witryna / pub
_orig_facade = T.tenement_facade


def facade(w_m, floors, rng, style, ground="shop", ground_text="SKLEP", sign_bg=(40, 60, 110),
           sign_fg=(240, 230, 200), gable=False, firewall=False):
    if ground not in ("wide", "pubg"):
        return _orig_facade(w_m, floors, rng, style, ground, ground_text, sign_bg, sign_fg, gable, firewall)
    img, h = _orig_facade(w_m, floors, rng, style, "none", ground_text, sign_bg, sign_fg, gable, firewall)
    img = img.convert("RGB")
    d = ImageDraw.Draw(img)
    W, H = img.size
    gy = H - 4.2 * PPM
    wall = style["wall"]
    if ground == "wide":
        d.rectangle([0, gy + 0.1 * PPM, W, H], fill=shade(wall, 0.8))
        nb = max(1, int(round(w_m / 4.6)))
        bw = (W - 0.6 * PPM) / nb
        for i in range(nb):
            x0 = 0.3 * PPM + i * bw + 0.18 * PPM
            x1 = 0.3 * PPM + (i + 1) * bw - 0.18 * PPM
            T.shopfront(d, x0, x1, gy + 0.35 * PPM, H, rng, wall, "", SIGN_BG, (255, 255, 255),
                        door_side="r" if i % 2 else "l", frame=(46, 44, 42))
    else:  # pub
        GREEN, GOLD = pub.GREEN, pub.GOLD
        d.rectangle([0, gy, W, H], fill=GREEN)
        n = max(2, int(w_m / 2.6))
        sw = W / n
        dk = n // 2
        for i in range(n):
            x0, x1 = i * sw + 0.25 * PPM, (i + 1) * sw - 0.25 * PPM
            if i == dk:
                pub.pub_door(d, x0 + 0.2 * PPM, x1 - 0.2 * PPM, H, rng)
            else:
                pub.pub_window(d, x0, x1, H, rng)
    # wspolny szyld na cala szerokosc (napis dopisuje gra)
    sb = (0.3 * PPM, gy + 0.15 * PPM, W - 0.3 * PPM, gy + 1.0 * PPM)
    if ground == "wide":
        d.rectangle(sb, fill=SIGN_BG)
        d.rectangle(sb, outline=(70, 72, 78), width=2)
    else:
        d.rectangle(sb, fill=(22, 40, 30))
        d.rectangle(sb, outline=pub.GOLD, width=2)
    return T.weather(img, rng, dirt=0.06, streaks=False, grain=0.02), h


T.tenement_facade = facade
SIGN_Z = (zpx(3.2), zpx(4.05))
GLASS_Z = (zpx(0.45), zpx(2.95))


def styles(rng, n):
    ok = [i for i in range(len(B.STYLES)) if i not in (1, 2, 5, 6)]  # ochra/zolty swieca jak okna w nocy
    idx = rng.permutation(ok)[:n]
    return [B.STYLES[i] for i in idx]


ROOFS = ["gable", "gable", "mansard", "hip", "flat"]


def row(sc, rng, orient, widths, floors, ground=None, last_corner=False):
    """Szereg kamienic wzdluz frontu. orient 'h': front poludnie, 'v': front wschod."""
    sts = styles(rng, len(widths))
    pos = 0.0
    for i, w in enumerate(widths):
        g = ground[i] if ground else ("gate" if rng.random() < 0.45 else "plain")
        roof = ROOFS[rng.integers(0, len(ROOFS))]
        last = i == len(widths) - 1
        if orient == "h":
            x0, x1, y0, y1 = pos, pos + w, 0.0, LD
            fw = ("w",) if (last and last_corner) else ("w", "e")
            front = ("s", "e") if (last and last_corner) else ("s",)
        else:
            x0, x1, y0, y1 = 0.0, LD, pos, pos + w
            fw = ("n",) if (last and last_corner) else ("n", "s")
            front = ("e", "s") if (last and last_corner) else ("e",)
        B.kamienica(sc, rng, x0, y0, x1, y1, floors[i], front, roof, sts[i], g,
                    ("", SIGN_BG, (255, 255, 255)), firewalls=fw, awning=False)
        pos += w


def fit(sc, n0, sx, sy, tx, ty):
    for k in range(n0, len(sc.V)):
        sc.V[k] = [[p[0] * sx + tx, p[1] * sy + ty, p[2]] for p in sc.V[k]]


# ------------------------------------------------------------ dzialki
def house(orient, seed):
    def f(sc):
        rng = np.random.default_rng(seed)
        widths = [[7.4, 7.6, 7.4], [11.2, 11.2], [6.4, 9.6, 6.4], [5.6, 5.6, 5.6, 5.6]][seed % 4]
        fl = [int(rng.integers(1, 3)) for _ in widths]
        if seed % 3 == 0:
            fl[len(fl) // 2] = 2
        row(sc, rng, orient, widths, fl, last_corner=rng.random() < 0.5)
        return {}
    return f


def shop(orient, seed):
    def f(sc):
        rng = np.random.default_rng(seed)
        st = B.STYLES[[0, 7, 9, 4, 3][seed % 5]]
        if orient == "h":
            B.kamienica(sc, rng, 0, 0, LW, LD, 2, ("s",), "gable", st, "wide", ("", SIGN_BG, (255, 255, 255)),
                        firewalls=("w", "e"), awning=False)
            face = "s"
        else:
            B.kamienica(sc, rng, 0, 0, LD, LW, 2, ("e",), "gable", st, "wide", ("", SIGN_BG, (255, 255, 255)),
                        firewalls=("n", "s"), awning=False)
            face = "e"
        return {"sign": [face, 0.3 * GPM, (LW - 0.3) * GPM, *SIGN_Z],
                "glass": [face, 0.5 * GPM, (LW - 0.5) * GPM, *GLASS_Z]}
    return f


def pub_lot(orient, seed):
    def f(sc):
        rng = np.random.default_rng(seed)
        st = B.STYLES[[8, 10, 0][seed % 3]]
        if orient == "h":
            B.kamienica(sc, rng, 0, 0, 10.4, LD, 2, ("s",), "gable", st, "plain", None, firewalls=("w", "e"),
                        awning=False)
            n0 = len(sc.V)
            pub.build(sc, rng, 0.0, 0.0, with_ground=False)
            fit(sc, n0, 1.0, LD / 10.0, 10.4, 0.0)
            u0, u1 = 10.4 + 0.2, 10.4 + 9.6
        else:
            B.kamienica(sc, rng, 0, 0, LD, 12.4, 2, ("e",), "gable", st, "plain", None, firewalls=("n", "s"),
                        awning=False)
            n0 = len(sc.V)
            pub.build(sc, rng, 0.0, 0.0, with_ground=False)
            fit(sc, n0, LD / 12.0, 1.0, 0.0, 12.4)
            u0, u1 = 0.2 * LD / 12.0, 9.6 * LD / 12.0
        return {"sign": ["s", u0 * GPM, u1 * GPM, zpx(3.35), zpx(4.05)]}
    return f


# ------------------------------------------------------------ dworzec (17 x 7 kafli = 54.4 x 22.4 m)
def station_wall(L, h, rng, gate_u=None, clock=False):
    W, H = int(L * PPM), int(h * PPM)
    img = T.brick_wall(W, H, rng, base=(132, 60, 44))
    d = ImageDraw.Draw(img)
    stone = (200, 190, 168)
    d.rectangle([0, 0, W, 0.5 * PPM], fill=stone)
    d.rectangle([0, H - 0.6 * PPM, W, H], fill=shade(stone, 0.8))
    d.rectangle([0, H * 0.42, W, H * 0.42 + 0.18 * PPM], fill=stone)
    n = max(1, int(L / 3.4))
    for i in range(n):
        cx = (i + 0.5) * W / n
        if gate_u is not None and abs(cx - gate_u * PPM) < 4.5 * PPM:
            continue
        T.window(d, cx, 1.1 * PPM, 1.7, 3.6, rng, frame=(70, 60, 50), wall=(132, 60, 44), deco="frame", arch=True,
                 lit_p=0.9)
    if gate_u is not None:
        gx = gate_u * PPM
        d.rectangle([gx - 3.6 * PPM, H - 5.0 * PPM, gx + 3.6 * PPM, H], fill=stone)
        d.pieslice([gx - 3.0 * PPM, H - 6.2 * PPM, gx + 3.0 * PPM, H - 0.2 * PPM], 180, 360, fill=(255, 220, 150))
        d.rectangle([gx - 3.0 * PPM, H - 3.2 * PPM, gx + 3.0 * PPM, H], fill=(255, 226, 160))
        for k in (-1.5, 0, 1.5):
            d.rectangle([gx + k * PPM - 3, H - 4.6 * PPM, gx + k * PPM + 3, H], fill=(60, 50, 40))
        d.line([(gx - 3 * PPM, H - 2.4 * PPM), (gx + 3 * PPM, H - 2.4 * PPM)], fill=(60, 50, 40), width=5)
        T.sign(d, (gx - 4.2 * PPM, 0.75 * PPM, gx + 4.2 * PPM, 1.75 * PPM), "DWORZEC", (20, 30, 50), (255, 205, 80),
               rng)
    return T.weather(img, rng, dirt=0.15, streaks=True)


def glass_roof_tex(rng):
    img = Image.new("RGB", (240, 240), (60, 74, 92))
    d = ImageDraw.Draw(img)
    for y in range(0, 240, 20):
        for x in range(0, 240, 40):
            c = jitter((84, 100, 120), rng, 14) if rng.random() < 0.8 else (190, 150, 95)
            d.rectangle([x + 3, y + 3, x + 37, y + 17], fill=c)
    return img


def station(sc):
    rng = np.random.default_rng(29)
    X1, Y1, hw = 54.4, 22.4, 7.0
    wtex = sc.texture(station_wall(X1, hw, rng))
    etex = sc.texture(station_wall(Y1, hw, rng, gate_u=Y1 / 2))
    G.wall(sc, (X1, Y1), (0, Y1), 0, hw, wtex)
    G.wall(sc, (X1, 0), (X1, Y1), 0, hw, etex)
    G.wall(sc, (0, 0), (X1, 0), 0, hw, wtex)
    G.wall(sc, (0, Y1), (0, 0), 0, hw, etex)
    stone = B.solid(sc, (190, 180, 160))
    G.ring(sc, [(0, 0), (X1, 0), (X1, Y1), (0, Y1)], G.offset_poly([(0, 0), (X1, 0), (X1, Y1), (0, Y1)], -0.6), hw,
           stone, 1.0)
    # przeszklona hala lukowa wzdluz x
    gl = sc.texture(glass_roof_tex(rng), wrap=True)
    rib = B.solid(sc, (44, 48, 54))
    K, R, rise = 14, Y1 / 2 - 0.6, 6.5
    ym = Y1 / 2
    pt = lambda x, k: (x, ym - R * np.cos(np.pi * k / K), hw + rise * np.sin(np.pi * k / K))
    for k in range(K):
        a, b = pt(0.6, k), pt(0.6, k + 1)
        c, e = pt(X1 - 0.6, k + 1), pt(X1 - 0.6, k)
        sc.quad(a, np.subtract(e, a), np.subtract(b, a), gl, (X1 - 1.2) / 6.0, 1.0, flags=0)
    for x in np.arange(0.6, X1, 3.2):
        for k in range(K):
            a = np.array(pt(x, k)); b = np.array(pt(x, k + 1))
            nrm = np.array([0, a[1] - ym, (a[2] - hw) * R / rise]); nrm /= np.linalg.norm(nrm) + 1e-9
            sc.quad(a + nrm * 0.12 - (0.12, 0, 0), (0.24, 0, 0), b - a, rib, flags=F_DOUBLE)
    # szczyty z luneta (wschod widoczny)
    lun = B.solid(sc, (168, 128, 78))
    for xx, s in ((X1 + 0.01, 1), (-0.01, -1)):
        pts = [(xx, ym - R * np.cos(np.pi * k / K), hw + rise * np.sin(np.pi * k / K)) for k in range(K + 1)]
        G.poly(sc, pts, lun, (0, 1, 0), (0, 0, 1), 4.0, hint=(s, 0, 0), flags=F_EMISSIVE if s > 0 else 0)
        for t in np.linspace(-0.75, 0.75, 5):
            yy = ym + R * t
            zt = hw + rise * np.sqrt(max(0.0, 1 - t * t))
            G.box(sc, xx - 0.1, yy - 0.12, hw, xx + 0.1, yy + 0.12, zt, rib)
        G.box(sc, xx - 0.1, ym - R * 0.9, hw + rise * 0.42, xx + 0.1, ym + R * 0.9, hw + rise * 0.42 + 0.2, rib)
    # wieza zegarowa SE
    tw = 4.4
    tx0, ty0 = X1 - tw - 0.4, Y1 - tw - 0.4
    ttex = sc.texture(T.weather(T.brick_wall(int(tw * PPM), int(15 * PPM), rng, base=(128, 58, 42)), rng, dirt=0.12))
    G.box(sc, tx0, ty0, 0, tx0 + tw, ty0 + tw, 15.0, {"n": ttex, "e": ttex, "s": ttex, "w": ttex, "t": stone})
    ck = Image.new("RGB", (160, 160), (104, 48, 36))
    cd = ImageDraw.Draw(ck)
    cd.ellipse([14, 14, 146, 146], fill=(250, 240, 210), outline=(40, 40, 40), width=6)
    for k in range(12):
        a = k * np.pi / 6
        cd.line([(80 + 54 * np.cos(a), 80 + 54 * np.sin(a)), (80 + 62 * np.cos(a), 80 + 62 * np.sin(a))],
                fill=(30, 30, 30), width=4)
    cd.line([(80, 80), (80, 34)], fill=(20, 20, 20), width=6)
    cd.line([(80, 80), (112, 92)], fill=(20, 20, 20), width=5)
    ckt = sc.texture(ck)
    G.panel(sc, (tx0 + tw - 0.6, ty0 + tw), (tx0 + 0.6, ty0 + tw), 11.0, 14.6, ckt, out=0.05)
    G.panel(sc, (tx0 + tw, ty0 + 0.6), (tx0 + tw, ty0 + tw - 0.6), 11.0, 14.6, ckt, out=0.05)
    cop = sc.texture(T.roof_copper(rng), wrap=True)
    G.box(sc, tx0 - 0.3, ty0 - 0.3, 15.0, tx0 + tw + 0.3, ty0 + tw + 0.3, 15.5, stone)
    G.pyramid(sc, tx0 + tw / 2, ty0 + tw / 2, 15.5, tw * 0.75, 5.0, cop, tile=2.0)
    return {"origin_m": (0, 0)}


# ------------------------------------------------------------ stadion (17 x 7 kafli, skala 6 m / kafel)
GOAL_MPT = 6.0


def stadium(sc):
    rng = np.random.default_rng(1923)
    FX, FY = 17 * GOAL_MPT, 7 * GOAL_MPT
    g, Dn, Ds, Dw = 2.0, 7.0, 7.0, 4.5
    px, py = Dw + g, Dn + g
    PL, PW = FX - 2 * g - 2 * Dw, FY - 2 * g - Dn - Ds
    pt = sc.texture(X.pitch_tex(105, 68, g * 105 / PL, rng))
    G.poly(sc, [(px - g, py - g, 0.02), (px + PL + g, py - g, 0.02), (px + PL + g, py + PW + g, 0.02),
                (px - g, py + PW + g, 0.02)], pt, (1, 0, 0), (0, -1, 0), 1.0, origin=(px - g, py + PW + g, 0.02),
           uscale=PL + 2 * g, vscale=PW + 2 * g, hint=(0, 0, 1))
    pal = None
    north = sc.texture(X.seats_tex(PL + 4, np.hypot(Dn, 6), rng, fans=0.9, letters="KOGUT"))
    south = sc.texture(X.seats_tex(PL + 4, np.hypot(Ds, 7), rng, fans=0.6))
    west = sc.texture(X.seats_tex(PW + 4, np.hypot(Dw, 4), rng, fans=0.6, letters="KSK"))
    east = sc.texture(X.seats_tex(PW + 4, np.hypot(Dw, 4), rng, fans=0.3, away=(0.55, 0.9)))
    ban = Image.new("RGB", (int((PL + 4) * 20), 40), X.CONCRETE)
    bd = ImageDraw.Draw(ban)
    texts = ["DUMA MIASTA", "ULTRAS KSK", "KOGUT TO MY", "ZAWSZE WIERNI", "1923"]
    x = 30
    while x < ban.size[0] - 260:
        b = X.banner_tex(texts[rng.integers(0, len(texts))], rng).resize((240, 36))
        ban.paste(b, (int(x), 2)); x += 260 + rng.integers(0, 60)
    nf = sc.texture(T.weather(ban, rng, dirt=0.2, streaks=False))
    X.stand(sc, rng, (px - 2, py - g), (1, 0), (0, -1), PL + 4, Dn, 6, north,
            sc.texture(X.stand_back_tex(PL + 4, 9.2, rng)), front_tex=nf)
    X.stand(sc, rng, (px + PL + 2, py + PW + g), (-1, 0), (0, 1), PL + 4, Ds, 7, south,
            sc.texture(X.stand_back_tex(PL + 4, 10.2, rng, "main")), roof=True)
    X.stand(sc, rng, (px - g, py + PW + 2), (0, -1), (-1, 0), PW + 4, Dw, 4, west,
            sc.texture(X.stand_back_tex(PW + 4, 7.2, rng)))
    X.stand(sc, rng, (px + PL + g, py - 2), (0, 1), (1, 0), PW + 4, Dw, 4, east,
            sc.texture(X.stand_back_tex(PW + 4, 7.2, rng, "away")))
    ft = sc.texture(X.fence_tex(), wrap=True)
    sc.quad((px - 2, py - g + 0.3, 2.0), (PL + 4, 0, 0), (0, 0, 3.0), ft, (PL + 4) / 2.0, 1.0, flags=F_DOUBLE)
    at = sc.texture(X.ads_tex(rng, 2 * (PL + PW)))
    m = 1.2
    G.wall(sc, (px + PL + m, py - m), (px - m, py - m), 0, 0.9, at)
    G.wall(sc, (px - m, py - m), (px - m, py + PW + m), 0, 0.9, at)
    wt = B.solid(sc, (240, 240, 240))
    nt = sc.texture(X.net_tex(), wrap=True)
    for gx, s in ((px, -1), (px + PL, 1)):
        y_a, y_b = py + PW / 2 - 3.66, py + PW / 2 + 3.66
        for yy in (y_a, y_b):
            G.box(sc, gx - 0.06, yy - 0.06, 0, gx + 0.06, yy + 0.06, 2.44, wt)
        G.box(sc, gx - 0.06, y_a - 0.06, 2.38, gx + 0.06, y_b + 0.06, 2.5, wt)
        sc.quad((gx + s * 1.8, y_a, 0), (0, 7.32, 0), (0, 0, 2.2), nt, 3, 1, flags=F_DOUBLE)
        sc.quad((gx, y_a, 2.44), (s * 1.8, 0, 0), (0, 7.32, -0.24), nt, 1, 3, flags=F_DOUBLE)
    st = sc.texture(X.scoreboard_tex())
    zt = 2.0 + 6 + 1.2
    sx = px + PL / 2
    G.box(sc, sx - 6.2, py - g - Dn + 0.1, zt, sx + 6.2, py - g - Dn + 1.1, zt + 4.6, B.solid(sc, (30, 30, 32)))
    G.panel(sc, (sx + 6.0, py - g - Dn + 1.1), (sx - 6.0, py - g - Dn + 1.1), zt + 0.3, zt + 4.3, st,
            flags=F_EMISSIVE, out=0.02)
    steel = B.solid(sc, (110, 112, 115))
    for xx in (sx - 4, sx + 4):
        G.box(sc, xx - 0.2, py - g - Dn + 0.3, zt - 1, xx + 0.2, py - g - Dn + 0.7, zt, steel)
    return {"tiles": [32, 13]}


# ------------------------------------------------------------ bloki z wielkiej plyty na dzialce 7x3
# szary beton ginie w nocy, wiec bloki dostaja jasniejsza poswiate niz kamienice
BLOK_NIGHT = dict(sun=(-0.05, 0.6, 0.9), sun_col=(0.46, 0.48, 0.56), sky_col=(0.52, 0.54, 0.64))
BLOK_D = 8.4    # glebokosc; reszta dzialki to balkony i schody


def blok(orient, seed, floors=5, mural=False, L=LW, Dp=BLOK_D, klatki=2):
    def f(sc):
        w0, b0 = T.weather, G.box
        h = 1.2 + floors * 2.8 + 1

        def weather(img, rng, dirt=0.3, **k):   # brud nie gasi zapalonych szyb
            o = w0(img, rng, dirt=min(0.75, dirt * 1.4), **k)
            a = np.asarray(img.convert("RGB")).astype(int)
            lit = (a[..., 0] >= 248) & (a[..., 1] > 150) & (a[..., 0] - a[..., 2] > 90)
            return Image.composite(img.convert("RGB"), o.convert("RGB"), Image.fromarray((lit * 255).astype(np.uint8)))

        def box(s, x0, y0, z0, x1, y1, z1, *a, **k):   # niskie bloki nie mialy wind
            if floors <= 5 and abs(z1 - (h + 2.6)) < 1e-6:
                return
            return b0(s, x0, y0, z0, x1, y1, z1, *a, **k)
        T.weather, G.box = weather, box
        try:
            X.NR_SZCZYT = False      # numer ze szczytu maluje gra, prawdziwy dla kazdego budynku
            X.blok(sc, np.random.default_rng(seed), 0, 0, L=L, Dp=Dp, floors=floors, entrances=klatki, mural=mural)
        finally:
            T.weather, G.box = w0, b0
        if orient == "v":   # obrot: front z poludnia na wschod
            sc.V = [[(p[1], LW - p[0], p[2]) for p in q] for q in sc.V]
            sc.HINT = [(n[1], -n[0], n[2]) if n is not None else None for n in sc.HINT]
        return {}
    return f


# ------------------------------------------------------------ render
JOBS = {}
for o in ("h", "v"):
    for s in range(4):
        JOBS[f"house_{o}{s}"] = (house(o, 100 + s * 7 + (o == "v") * 50), "lot", o)
    JOBS[f"shop_{o}"] = (shop(o, 3 if o == "h" else 4), "lot", o)
    JOBS[f"pub_{o}"] = (pub_lot(o, 5 if o == "h" else 6), "lot", o)
JOBS["blok_h0"] = (blok("h", 7), "lot", "h")
JOBS["blok_h1"] = (blok("h", 5, mural=True), "lot", "h")
JOBS["blok_v0"] = (blok("v", 9), "lot", "v")
JOBS["blok_v1"] = (blok("v", 12), "lot", "v")
JOBS["blok_w"] = (blok("h", 11, floors=11), "lot", "h")   # wiezowiec, 10 pieter
JOBS["blok_wv"] = (blok("v", 14, floors=11), "lot", "v")
JOBS["blok_h2"] = (blok("h", 21), "lot", "h")


def pawilon(orient, seed, L=LW):      # osiedlowy pawilon handlowy: parterowy, plaski dach z okapem, witryny na calej dlugosci
    def f(sc):
        rng = np.random.default_rng(seed); D = 8.6; h = 4.1; PP = T.PPM
        def sciana(l, witr):
            W, H = int(l * PP), int(h * PP); im = Image.new("RGB", (W, H), (158, 154, 144)); d = ImageDraw.Draw(im)
            for x in np.arange(0, l, 1.2): d.line([(x * PP, 0), (x * PP, H)], fill=(132, 128, 120), width=2)
            d.rectangle([0, H - .45 * PP, W, H], fill=(104, 98, 90))
            if witr:
                n = int(l // 3.2); w = l / n; dr = {1, n - 2} if n > 4 else {n // 2}
                for i in range(n):
                    x0, x1 = (i * w + .16) * PP, ((i + 1) * w - .16) * PP; y0, y1 = H - 3.0 * PP, H - (.04 if i in dr else .5) * PP
                    d.rectangle([x0 - 4, y0 - 4, x1 + 4, y1], fill=(74, 78, 82)); T.glass(d, (x0, y0, x1, y1), rng, "shop" if rng.random() < .8 or n < 5 else False)
                    if i in dr:
                        for q in (.34, .66): d.line([(x0 + (x1 - x0) * q, y0), (x0 + (x1 - x0) * q, y1)], fill=(70, 74, 78), width=6)
                        d.line([(x0, y0 + .7 * PP), (x1, y0 + .7 * PP)], fill=(70, 74, 78), width=5)
                    else:
                        for _ in range(9): q = rng.uniform(x0 + 3, x1 - 12); e = rng.uniform(.25, .9) * PP; d.rectangle([q, y1 - e, q + rng.uniform(7, 15), y1 - 2], fill=tuple(int(v) for v in rng.uniform(60, 190, 3)))
                        d.line([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], fill=(70, 74, 78), width=4)
            else:
                for i in range(int(l // 2.9)): x = (1.2 + i * 2.9) * PP; d.rectangle([x, H - 2.9 * PP, x + 1.1 * PP, H - 2.1 * PP], fill=(38, 44, 52), outline=(90, 90, 88), width=3)
            return sc.texture(T.weather(im, rng, dirt=.35))
        G.wall(sc, (L, D), (0, D), 0, h, sciana(L, True)); G.wall(sc, (0, 0), (L, 0), 0, h, sciana(L, False))
        G.wall(sc, (L, 0), (L, D), 0, h, sciana(D, False)); G.wall(sc, (0, D), (0, 0), 0, h, sciana(D, False))
        tar = sc.texture(T.roof_tar(rng), wrap=True, key="tarp"); kol = B.solid(sc, [(58, 84, 112), (122, 54, 48), (62, 96, 78)][seed % 3]); be = B.solid(sc, (140, 138, 132)); ce = B.solid(sc, (84, 86, 90))
        G.box(sc, -.25, -.2, h, L + .25, D + .85, h + .75, {"n": kol, "e": kol, "s": kol, "w": kol, "t": be}); G.box(sc, .15, .2, h + .75, L - .15, D + .45, h + .78, tar, tile=6)
        for k in range(3 if L > 15 else 1): x = L * (.2 + .28 * k); G.box(sc, x, 2.4, h + .75, x + 1.1, 3.5, h + 1.5, ce); G.box(sc, x + 1.6, 5.2, h + .75, x + 2.0, 5.6, h + 1.3, be)
        G.box(sc, .2, D, 0, L - .2, D + .9, .16, be)
        if orient == "v":
            sc.V = [[(q[1], L - q[0], q[2]) for q in v] for v in sc.V]; sc.HINT = [(n[1], -n[0], n[2]) if n is not None else None for n in sc.HINT]
        return {"sign": ["s" if orient == "h" else "e", .6 * GPM, (L - .6) * GPM, zpx(h + .06), zpx(h + .7)], "glass": ["s" if orient == "h" else "e", .5 * GPM, (L - .5) * GPM, zpx(.5), zpx(3.0)]}
    return f


for _o in "hv":
    for _s in (0, 1): JOBS[f"paw_{_o}{_s}"] = (pawilon(_o, 31 + _s + 2 * (_o == "v")), "lot", _o)
    JOBS[f"pawm_{_o}"] = (pawilon(_o, 35 + (_o == "v"), 12.8), "lot", _o)
# osiedla stoja pod prawdziwymi katami z mapy: po jednym modelu na kat (OSIEDLA.katy), srodek modulu w (0, 0)
def pod_katem(f, L, kat):
    def g(sc):
        meta = f(sc) or {}; c, s = np.cos(np.radians(kat)), np.sin(np.radians(kat))
        q = lambda x, y: (x * c - y * s, x * s + y * c)
        sc.V = [[(*q(p[0] - L / 2, p[1] - sc.POL), p[2]) for p in v] for v in sc.V]
        sc.HINT = [(*q(n[0], n[1]), n[2]) if n is not None else None for n in sc.HINT]
        return meta
    return g


def polowa(f, d):
    def g(sc): sc.POL = d; return f(sc)
    return g


import re as _re
_m = _re.search(r'const OSIEDLA=\{"katy":(\[.*?\])', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../index.html"), encoding="utf8").read())
for _k, _kat in enumerate(json.loads(_m[1]) if _m else []):
    for _n, _f, _L, _d in ((f"bl{_k}a", blok("h", 7 + _k * 31), LW, 4.48), (f"bl{_k}b", blok("h", 21 + _k * 37), LW, 4.48), (f"mu{_k}", blok("h", 5, mural=True), LW, 4.48),
                           (f"wz{_k}", blok("h", 11 + _k * 29, floors=11, L=16.32, klatki=1), 16.32, 4.48), (f"pk{_k}", blok("h", 13 + _k * 23, floors=10, L=16.32, Dp=15.6, klatki=1), 16.32, 8.32),
                           (f"pw{_k}", pawilon("h", 31 + _k), LW, 4.48), (f"pm{_k}", pawilon("h", 35 + _k, 12.8), 12.8, 4.48)):
        JOBS[_n] = (pod_katem(polowa(_f, _d), _L, _kat), "lot", None)
JOBS["station"] = (station, "station", None)
JOBS["stadium"] = (stadium, "stadium", None)


# ------------------------------------------------------------ obiekty miejskie (wlasny rozmiar dzialki w kaflach)
def obrot(sc, L):           # front z poludnia na wschod
    sc.V = [[(p[1], L - p[0], p[2]) for p in q] for q in sc.V]
    sc.HINT = [(n[1], -n[0], n[2]) if n is not None else None for n in sc.HINT]


def ob_kosciol(sc):
    B.kosciol(sc, np.random.default_rng(31), 0.6, 1.6); return {"tiles": [13, 5]}


def ob_szpital(sc):
    B.szpital(sc, np.random.default_rng(32), 0.5, 0.5); return {"tiles": [13, 10]}


def ob_komenda(sc):
    B.komenda(sc, np.random.default_rng(33), 0, 0, 24, 15.5, 3, "e"); return {"tiles": [8, 5]}


def ob_ratusz(sc):
    rng = np.random.default_rng(34)
    B.kamienica(sc, rng, 0, 0, 19, 12.6, 3, ("s", "e"), "hip", B.STYLES[0], "gate", ("", SIGN_BG, (255, 255, 255)))
    stone = B.solid(sc, (176, 160, 132)); cop = sc.texture(T.roof_copper(rng), wrap=True, key="copper")
    face = Image.new("RGB", (120, 560), (168, 150, 120)); d = ImageDraw.Draw(face)
    for y in range(0, 560, 20): d.line([0, y, 120, y], fill=(150, 134, 106))
    for y in (190, 300, 410): d.rectangle([48, y, 72, y + 46], fill=(40, 42, 50), outline=(205, 190, 160), width=4)
    d.ellipse([24, 60, 96, 132], fill=(252, 226, 150), outline=(70, 56, 40), width=5)
    d.line([60, 96, 60, 70], fill=(30, 26, 22), width=5); d.line([60, 96, 78, 104], fill=(30, 26, 22), width=5)
    t = sc.texture(face); x0, y0, x1, y1 = 7, 3.8, 12, 8.8; th = 27
    for k, (a, b) in B.faces_of(x0, y0, x1, y1).items(): G.wall(sc, a, b, 0, th, t)
    G.box(sc, x0 - .4, y0 - .4, th, x1 + .4, y1 + .4, th + .6, stone)
    G.pyramid(sc, 9.5, 6.3, th + .6, 3.2, 5, cop, tile=2.0, n=8, rot=np.pi / 8)
    G.cylinder(sc, 9.5, 6.3, 1.1, th + 4, th + 6.5, cop, None, n=8, su=4)
    G.pyramid(sc, 9.5, 6.3, th + 6.5, 1.5, 8, cop, tile=2.0, n=8, rot=np.pi / 8)
    return {"tiles": [6, 4]}


def ob_fabryka(sc):
    rng = np.random.default_rng(35)
    br = next(s for s in (B.STYLES[8],))
    B.kamienica(sc, rng, 0, 0, 41, 15.5, 4, ("s", "e"), "flat", br, "none", ("", SIGN_BG, (255, 255, 255)))
    b = sc.texture(T.brick_wall(160, 160, rng), wrap=True, key="komin")
    G.cylinder(sc, 6, 5, 1.7, 10, 44, b, None, n=12, su=4)
    G.cylinder(sc, 6, 5, 1.95, 43, 44.6, b, B.solid(sc, (30, 28, 28)), n=12, su=4)
    return {"tiles": [13, 5]}


def ob_garaze(orient):
    def f(sc):
        g = T.graffiti; T.graffiti = lambda *a, **k: None
        try: X.garaze(sc, np.random.default_rng(36 + (orient == "v")), .7, .2, n=7)
        finally: T.graffiti = g
        if orient == "v": obrot(sc, LW)
        return {"tiles": [7, 2] if orient == "h" else [2, 7]}
    return f


# ------------------------------------------------------------ Olsztyn
def _cegla(w, h, rng, okna=(), ostre=True, lit=.35):   # gotycka sciana z cegly; okna: (x, y_od_ziemi, szer, wys)
    im = T.brick_wall(int(w * PPM), int(h * PPM), rng, base=(150, 66, 46)); d = ImageDraw.Draw(im)
    for x, y, a, b in okna:
        c = (255, 214, 120) if rng.random() < lit else (30, 32, 42)
        X0, X1, Y0, Y1 = (x - a / 2) * PPM, (x + a / 2) * PPM, (h - y - b) * PPM, (h - y) * PPM
        d.rectangle([X0 - 4, Y0, X1 + 4, Y1], fill=(96, 44, 32))
        if ostre: d.polygon([(X0 - 4, Y0), ((X0 + X1) / 2, Y0 - a * PPM * .9), (X1 + 4, Y0)], fill=(96, 44, 32)); d.polygon([(X0, Y0), ((X0 + X1) / 2, Y0 - a * PPM * .7), (X1, Y0)], fill=c)
        d.rectangle([X0, Y0, X1, Y1], fill=c); d.line([(X0 + X1) / 2, Y0, (X0 + X1) / 2, Y1], fill=(50, 34, 26), width=2)
    return im


def _schodki(sc, x0, x1, y0, y1, z, h, tex, n=4):      # szczyt schodkowy wzdluz x
    for k in range(n):
        q = (x1 - x0) / 2 * k / n
        G.box(sc, x0 + q, y0, z + h * k / n, x1 - q, y1, z + h * (k + 1) / n, tex)


def ob_brama(sc):           # Wysoka Brama: przejazd na osi N-S, blendy, schodkowy szczyt
    rng = np.random.default_rng(41); W, D, H, a = 12.0, 9.0, 21.0, 2.9
    im = _cegla(W, H, rng, [(x, y, .7, 2.0) for y in (6.5, 10.4, 14.3) for x in (2, 4, 6, 8, 10)], lit=.25); d = ImageDraw.Draw(im)
    for x in np.arange(1.2, W, 2.4):
        d.rectangle([x * PPM, 1.2 * PPM, (x + .9) * PPM, 4.3 * PPM], fill=(206, 192, 168))
    G.poly(sc, [(0, D, 5), (W, D, 5), (W, D, H), (0, D, H)], sc.texture(im.crop((0, 0, im.size[0], int((H - 5) * PPM)))), (1, 0, 0), (0, 0, 1), 1, origin=(0, D, 5), uscale=W, vscale=H - 5, hint=(0, 1, 0))
    b = sc.texture(T.brick_wall(160, 160, rng, base=(150, 66, 46)), wrap=True, key="gotyk"); dark = B.solid(sc, (26, 20, 20))
    c = W / 2
    G.box(sc, 0, 0, 0, c - a, D, 5, b, tile=4); G.box(sc, c + a, 0, 0, W, D, 5, b, tile=4)
    for k in range(8):       # ostrolukowe podniebienie
        q = a * (1 - (k / 8) ** 2); z = 2.6 + 2.4 * k / 8
        G.box(sc, c - a, .05, z, c - q, D - .05, z + .32, b); G.box(sc, c + q, .05, z, c + a, D - .05, z + .32, b)
    e = sc.texture(_cegla(D, H, rng, [(x, y, .7, 1.8) for y in (6.5, 10.4, 14.3) for x in (2.3, 4.5, 6.7)], lit=.3))
    G.wall(sc, (W, 0), (W, D), 0, H, e); G.wall(sc, (0, D), (0, 0), 0, H, e); G.wall(sc, (0, 0), (W, 0), 5, H, b)
    rt = sc.texture(T.roof_tiles(rng), wrap=True, key="dach")
    G.gable_roof(sc, 0, .8, W, D - .8, H, 6, rt, b, axis="y", ov=0)
    for y in (0, D - .8): _schodki(sc, 0, W, y, y + .8, H, 7, b, 5)
    X2, Y0, Y1, h = 18.6, .8, 8.2, 13.6        # nizsza przybudowka od wschodu, cztery kondygnacje, dach prostopadly do bramy
    for k, (p, q) in B.faces_of(W, Y0, X2, Y1).items():
        if k == "w": continue
        L = float(np.hypot(q[0] - p[0], q[1] - p[1]))
        G.wall(sc, p, q, 0, h, sc.texture(_cegla(L, h, rng, [(x, y, .8, 1.6) for y in (1.4, 4.6, 7.8, 10.8) for x in np.arange(1.3, L - .6, 2.0)], ostre=False)))
    G.gable_roof(sc, W, Y0, X2, Y1, h, 4.6, rt, b, axis="x", ov=.1)
    return {"tiles": [6, 3]}


def ob_gazeta(sc):          # Dom "Gazety Olsztynskiej": czerwona cegla, odbudowany w 1989
    rng = np.random.default_rng(61); W, D, H = 18.6, 12.2, 9.4; jas = (196, 178, 146)
    def sciana(L, n, drzwi=False):
        im = _cegla(L, H, rng); d = ImageDraw.Draw(im); px = lambda v: v * PPM
        for y0 in (.0, 4.7, H - .55): d.rectangle([0, px(H - y0 - .42), px(L), px(H - y0)], fill=(112, 48, 36)); d.line([0, px(H - y0 - .42), px(L), px(H - y0 - .42)], fill=(190, 104, 76), width=3)
        for x in np.arange(.3, L - .2, .62): d.rectangle([px(x), px(.98), px(x + .3), px(1.35)], fill=(108, 46, 34))       # zabki pod gzymsem
        for f, y in enumerate((1.3, 5.7)):
            for i in range(n):
                x = L * (i + .5) / n; a, h = .62, 2.1
                if drzwi and f == 0 and i == n // 2:
                    d.rectangle([px(x - .95), px(H - 3.5), px(x + .95), px(H)], fill=jas); d.rectangle([px(x - .7), px(H - 3.2), px(x + .7), px(H)], fill=(70, 42, 28)); d.rectangle([px(x - .55), px(H - 3.0), px(x + .55), px(H - 2.3)], fill=(255, 214, 120)); d.line([px(x), px(H - 2.3), px(x), px(H)], fill=(30, 18, 14), width=3); continue
                c = (255, 214, 120) if rng.random() < .4 else (34, 38, 50)
                d.pieslice([px(x - a - .22), px(H - y - h - .62), px(x + a + .22), px(H - y - h + .5)], 180, 360, fill=(104, 42, 32))
                d.rectangle([px(x - a), px(H - y - h), px(x + a), px(H - y)], fill=c, outline=(224, 216, 198), width=5)
                d.line([px(x), px(H - y - h), px(x), px(H - y)], fill=(224, 216, 198), width=3); d.line([px(x - a), px(H - y - h * .66), px(x + a), px(H - y - h * .66)], fill=(224, 216, 198), width=3)
                d.rectangle([px(x - a - .12), px(H - y), px(x + a + .12), px(H - y + .16)], fill=jas)
        return sc.texture(im)
    for k, (p, q) in B.faces_of(0, 0, W, D).items():
        G.wall(sc, p, q, 0, H, sciana(float(np.hypot(q[0] - p[0], q[1] - p[1])), 7 if k in ("s", "n") else 4, k == "s"))
    b = sc.texture(T.brick_wall(160, 160, rng, base=(150, 60, 42)), wrap=True, key="gazeta"); rt = sc.texture(T.roof_tiles(rng), wrap=True, key="dach")
    G.gable_roof(sc, 0, 0, W, D, H, 6.4, rt, b, axis="x", ov=.3)
    for x in (W * .22, W * .78):                         # lukarny od strony placu
        G.box(sc, x - 1.0, D - 3.6, H + .8, x + 1.0, D - .9, H + 3.0, b); G.gable_roof(sc, x - 1.0, D - 4.6, x + 1.0, D - .9, H + 3.0, 1.1, rt, b, axis="y", ov=.1)
        G.box(sc, x - .5, D - .92, H + 1.2, x + .5, D - .86, H + 2.6, sc.texture(Image.new("RGB", (8, 8), (255, 214, 120))))
    c = W / 2; G.box(sc, c - 2.6, D - .7, H, c + 2.6, D, H + 2.6, b); _schodki(sc, c - 2.6, c + 2.6, D - .7, D, H + 2.6, 2.6, b, 4)       # szczyt nad wejsciem
    G.box(sc, c - .6, D - .04, H + 1.0, c + .6, D + .03, H + 2.9, sc.texture(Image.new("RGB", (8, 8), (40, 44, 56))))
    for x in (3.0, W - 3.0): G.box(sc, x - .5, D / 2 - .5, H + 4, x + .5, D / 2 + .5, H + 8.2, b)
    G.box(sc, c - 1.5, D, 0, c + 1.5, D + .55, .32, B.solid(sc, (120, 116, 108)))
    return {"tiles": [6, 4]}


def _gotyk(sc, rng): return sc.texture(T.brick_wall(160, 160, rng, base=(150, 66, 46)), wrap=True, key="gotyk")


def _kamienie(rng, w=256, h=96):   # cokol z polnych glazow
    im = Image.new("RGB", (w, h), (96, 84, 74)); d = ImageDraw.Draw(im)
    for y in range(0, h + 12, 15):
        for x in range(-8, w + 12, 21):
            g = int(rng.integers(92, 142)); a, b, r, s = x + rng.integers(-4, 5), y + rng.integers(-3, 4), rng.integers(8, 13), rng.integers(6, 9)
            d.ellipse([a - r, b - s, a + r, b + s], fill=(g, int(g * .93), int(g * .86)), outline=(66, 58, 52))
    return im


def _tynk(sc, L, h, rng, ty, brama=None, n=None):   # dwukondygnacyjna sciana tynkowana z oknami; brama: (x, polowa szerokosci, wysokosc)
    im = T.plaster_wall(int(L * PPM), int(h * PPM), rng, ty); d = ImageDraw.Draw(im); q = lambda a, b, c, e, f: d.rectangle([a * PPM, (h - e) * PPM, c * PPM, (h - b) * PPM], fill=f)
    j = tuple(min(255, c + 26) for c in ty); q(0, 0, L, 1.0, (122, 112, 100)); q(0, h - .5, L, h, j); q(0, h - .62, L, h - .5, (140, 124, 96)); n = n or max(1, int(round(L / 3.1)))
    for f, y in enumerate((1.5, 5.3)[:2 if h > 7 else 1]):
        for k in range(n):
            x = L * (k + .5) / n
            if brama and f == 0 and abs(x - brama[0]) < brama[1] + .9: continue
            q(x - .78, y - .2, x + .78, y + 2.3, j); q(x - .58, y, x + .58, y + 2.1, (255, 214, 120) if rng.random() < .35 else (34, 38, 50)); q(x - .03, y, x + .03, y + 2.1, (232, 226, 210)); q(x - .58, y + 1.4, x + .58, y + 1.47, (232, 226, 210)); q(x - .86, y - .28, x + .86, y - .14, (150, 134, 106))
    if brama:
        x, a, b = brama
        for r, c in ((a + .45, (176, 164, 142)), (a, (30, 24, 24))): q(x - r, 0, x + r, b, c); d.pieslice([(x - r) * PPM, (h - b - r) * PPM, (x + r) * PPM, (h - b + r) * PPM], 180, 360, fill=c)
    return sc.texture(im)


def _okno_kaplicy(d, h, x, y, w, b):                # ostrolukowe okno w pobielonej prostokatnej ramie
    X = lambda v: v * PPM; Y = lambda v: (h - v) * PPM
    d.rectangle([X(x - w), Y(y + b + w * 1.5), X(x + w), Y(y - .3)], fill=(206, 194, 170))
    for r, c in ((w * .72, (150, 90, 68)), (w * .58, (252, 210, 124))): d.rectangle([X(x - r), Y(y + b), X(x + r), Y(y)], fill=c); d.polygon([(X(x - r), Y(y + b)), (X(x), Y(y + b + r * 1.7)), (X(x + r), Y(y + b))], fill=c)
    for u in (-.2, .2): d.line([X(x + u * w), Y(y + b + .3), X(x + u * w), Y(y)], fill=(70, 50, 36), width=3)
    for v in np.arange(y + .6, y + b, .7): d.line([X(x - w * .58), Y(v), X(x + w * .58), Y(v)], fill=(70, 50, 36), width=2)


def ob_zamek(sc):           # zamek kapituly w skali 1:1 (54 x 58 m): rzut i przekroje wg Steinbrechta, zdjecia z medievalheritage.eu
    rng = np.random.default_rng(42); b = _gotyk(sc, rng); rt = sc.texture(T.roof_tiles(rng), wrap=True, key="dach"); wap = B.solid(sc, (208, 196, 172)); dr = B.solid(sc, (44, 32, 25)); ciem = B.solid(sc, (28, 26, 32)); sw = sc.texture(Image.new("RGB", (8, 8), (255, 214, 120))); ka = sc.texture(_kamienie(rng), wrap=True, key="glazy")
    def mury(x0, y0, x1, y1, h, okna, fn=None):
        for k, (p, q) in B.faces_of(x0, y0, x1, y1).items():
            L = float(np.hypot(q[0] - p[0], q[1] - p[1])); im = _cegla(L, h, rng, okna.get(k, ()), ostre=False, lit=.4)
            if fn: fn(k, ImageDraw.Draw(im), L)
            G.wall(sc, p, q, 0, h, sc.texture(im))
    G.box(sc, 2.5, 18, 0, 38.6, 45, .05, sc.texture(_kamienie(rng, 320, 320), wrap=True, key="bruk-dz"), tile=5); G.cylinder(sc, 19, 31, 9, 0, .12, B.solid(sc, (44, 62, 34)), B.solid(sc, (44, 62, 34)), n=24)
    G.cylinder(sc, 14, 29, 1.7, 0, 1.0, ka, ciem, n=14, su=3); G.box(sc, 22.7, 30.7, .1, 23.3, 31.2, 2.0, B.solid(sc, (128, 120, 108)))     # studnia i baba pruska
    # skrzydlo polnocne z kruzgankiem od dziedzinca
    mury(0, .6, 40.5, 13.6, 14, {"s": [(x, 11.4, .9, 1.1) for x in np.arange(2.5, 39, 4)], "e": [(x, 10.8, .8, 1.0) for x in (3, 6.5, 10)]})
    G.gable_roof(sc, 0, .6, 40.5, 13.6, 14, 9.6, rt, b, axis="x", ov=.1)
    im = _cegla(38, 7.6, rng); d = ImageDraw.Draw(im); px = PPM; d.rectangle([0, (7.6 - 3.6) * px, 38 * px, (7.6 - 3.25) * px], fill=(214, 204, 184))
    for x in np.arange(2, 37.5, 3.1):
        for r, c in ((1.25, (104, 48, 34)), (1.0, (196, 160, 96) if rng.random() < .6 else (52, 56, 66))): d.rectangle([(x - r) * px, (7.6 - 5.4) * px, (x + r) * px, (7.6 - 4.0) * px], fill=c); d.polygon([((x - r) * px, (7.6 - 5.4) * px), (x * px, (7.6 - 5.4 - r * 1.25) * px), ((x + r) * px, (7.6 - 5.4) * px)], fill=c)
        for u in (-.5, 0, .5): d.line([(x + u) * px, (7.6 - 6) * px, (x + u) * px, (7.6 - 4) * px], fill=(40, 34, 30), width=2)
        d.rectangle([(x - .35) * px, (7.6 - 2.3) * px, (x + .35) * px, (7.6 - .9) * px], fill=(34, 32, 38))
    G.wall(sc, (38, 18), (0, 18), 0, 7.6, sc.texture(im.transpose(Image.FLIP_LEFT_RIGHT))); G.wall(sc, (38, 13.6), (38, 18), 0, 7.6, b, su=1, sv=2); G.poly(sc, [(0, 18.5, 7.5), (38.3, 18.5, 7.5), (38.3, 13.5, 10.6), (0, 13.5, 10.6)], rt, (1, 0, 0), (0, -1, 0), 4, hint=(0, 1, 1))
    for k, y in enumerate(np.arange(2.3, 12.6, 1.2)):                        # blendy szczytu od miasta
        z = 9.2 * (1 - abs(y - 7.1) / 6.5)
        if z > 1.4: G.box(sc, 40.5, y - .36, 14.5, 40.58, y + .36, 14.2 + z - .6, wap)
    for k in range(18): u = k / 18; G.box(sc, 40.1, .6 + 6.5 * u, 14 + 9.6 * u, 40.7, 13.6 - 6.5 * u, 14 + 9.6 * (u + 1 / 18) + .3, b)
    # mur zachodni nad Lyna
    G.box(sc, .5, 13.6, 0, 2.7, 47.5, 10.5, b, tile=4); G.box(sc, .3, 13.6, 10.5, 2.9, 47.5, 10.8, rt)
    # skrzydlo poludniowe: cokol z glazow, hurdycja, schodkowy szczyt od miasta
    Y0, Y1, h = 45.0, 56.3, 15.0
    def detal(k, d, L):
        if k == "s":
            _okno_kaplicy(d, h, L - 4.2, 5.2, 1.5, 3.4)
            for x in np.arange(3, L - 8, 4.2): d.rectangle([(x - .1) * PPM, (h - 8.6) * PPM, (x + .1) * PPM, (h - 7.2) * PPM], fill=(34, 26, 26))
            for x in np.arange(.5, L - 9, 1.1):                              # romby z ciemnej zendrowki
                for a, e in ((0, 1.1), (1.1, 0)): d.line([(x + a) * PPM, (h - 2.6) * PPM, (x + e) * PPM, (h - 4.4) * PPM], fill=(76, 40, 36), width=4)
        if k == "e": _okno_kaplicy(d, h, L / 2, 5.0, 1.6, 3.8)
    mury(8.5, Y0, 40.5, Y1, h, {"e": [(x, 12.2, .8, 1.3) for x in (1.6, 4.3, 7, 9.7)]}, detal)
    G.box(sc, 8.4, Y0, 0, 40.65, Y1 + .15, 1.9, ka, tile=5)
    des = Image.new("RGB", (512, 128), (66, 48, 36)); d = ImageDraw.Draw(des)
    for y in range(0, 128, 16): c = int(rng.integers(58, 84)); d.rectangle([0, y, 512, y + 13], fill=(c, int(c * .74), int(c * .56)))
    for x in range(0, 512, 64): d.rectangle([x, 0, x + 7, 128], fill=(30, 21, 16))
    des = sc.texture(des, wrap=True, key="hurdycja"); G.box(sc, 8.6, Y1, 11.6, 39.6, Y1 + 1.15, 14.9, des, tile=3.2)
    for x in np.arange(9, 39.6, 1.25):
        G.box(sc, x - .16, Y1, 11.1, x + .16, Y1 + 1.15, 11.6, dr); G.box(sc, x - .14, Y1, 10.4, x + .14, Y1 + .6, 11.1, dr); G.box(sc, x - .12, Y1, 9.7, x + .12, Y1 + .25, 10.4, dr)
    G.gable_roof(sc, 8.5, Y0, 40.2, Y1, h, 8.8, rt, b, axis="x", ov=1.3)
    m = (Y0 + Y1) / 2
    for k in range(6):
        q = (Y1 - Y0) / 2 * k / 6; z = h + 9.4 * (k + 1) / 6; G.box(sc, 39.7, Y0 + q, h, 40.7, Y1 - q, z, b, tile=4)
        for y in (Y0 + q + .35, Y1 - q - .35): G.box(sc, 39.8, y - .32, z, 40.75, y + .32, z + 1.1, b, tile=4); G.pyramid(sc, 40.27, y, z + 1.1, .5, .7, rt)
    for y in np.arange(Y0 + .95, Y1 - .5, 1.57):
        z = 9.2 * (1 - abs(y - m) / 5.7); G.box(sc, 40.7, y - .48, h + .5, 40.76, y + .48, h + max(1.2, z), B.solid(sc, (176, 112, 88)))
        if z > 2.5: G.box(sc, 40.7, y - .28, h + 1.4, 40.82, y + .28, h + 2.5, ciem)
        if z > 5.6: G.box(sc, 40.7, y - .28, h + 4.4, 40.82, y + .28, h + 5.4, ciem)
    G.box(sc, 40.7, Y0, h - .1, 40.8, Y1, h + .3, wap); G.box(sc, 25, m - .5, h + 6, 26, m + .5, h + 11, b)
    # baszta: kwadratowy dol, okragla gora z jasnymi pasami, stozkowy helm z 1926
    G.box(sc, 0, 46.9, 0, 9.6, 56.9, 16, b, tile=4); G.box(sc, -.1, 46.8, 0, 9.7, 57.0, 1.9, ka, tile=5); cx, cy = 4.8, 51.9
    G.cylinder(sc, cx, cy, 4.7, 16, 35, b, None, n=28, su=7)
    for z in (29.6, 32.0): G.cylinder(sc, cx, cy, 4.78, z, z + .6, wap, None, n=28)
    G.cylinder(sc, cx, cy, 5.0, 32.9, 35.6, b, ciem, n=28, su=7)
    for a in np.arange(-30, 130, 20): u, v = cx + 5.0 * np.cos(np.radians(a)), cy + 5.0 * np.sin(np.radians(a)); G.cylinder(sc, u, v, .34, 33.9, 34.7, ciem, ciem, n=8)
    for a, z in ((70, 20), (20, 24), (55, 27)): u, v = cx + 4.66 * np.cos(np.radians(a)), cy + 4.66 * np.sin(np.radians(a)); G.cylinder(sc, u, v, .36, z, z + 1.3, sw if z == 24 else ciem, ciem, n=8)
    G.pyramid(sc, cx, cy, 35.5, 5.6, 10.0, rt, tile=2.6, n=28, rot=0); G.cylinder(sc, cx, cy, .16, 44, 48, B.solid(sc, (70, 74, 72)), None, n=6); G.box(sc, cx - .05, cy, 47.0, cx + .05, cy + 1.3, 47.7, B.solid(sc, (70, 74, 72)))
    # skrzydlo palacowe z 1758 od strony miasta, pod tynkiem, z brama na dziedziniec
    X0, X1, h = 38.6, 53.6, 9.4; ty = (206, 180, 118)
    for k, (p, q) in B.faces_of(X0, .6, X1, 45.6).items():
        L = float(np.hypot(q[0] - p[0], q[1] - p[1])); G.wall(sc, p, q, 0, h, _tynk(sc, L, h, rng, ty, (4.6 if k == "e" else L - 4.6, 1.7, 2.6) if k in "ew" else None))
    G.hip_roof(sc, X0, .6, X1, 45.6, h, 7.4, rt, ov=.5)
    for y in (12, 24, 36): G.box(sc, 44.4, y - .5, h + 4, 45.4, y + .5, h + 8.8, b)
    return {"tiles": [17, 18]}


def ob_basteja(sc):         # zewnetrzny mur zamku nad sama Lyna: okragla basteja, dom przy bastei, mur od polnocy
    rng = np.random.default_rng(71); b = _gotyk(sc, rng); rt = sc.texture(T.roof_tiles(rng), wrap=True, key="dach"); ka = sc.texture(_kamienie(rng), wrap=True, key="glazy"); W, D = 25.6, 64.0
    def mur(x0, y0, x1, y1, h): G.box(sc, x0, y0, 0, x1, y1, h, b, tile=4); G.box(sc, x0 - .08, y0 - .08, 0, x1 + .08, y1 + .08, .9, ka, tile=5); G.box(sc, x0 - .12, y0 - .12, h, x1 + .12, y1 + .12, h + .3, rt, tile=3)
    mur(.3, 1.4, 1.7, 46, 6.6); mur(.3, .2, W, 1.5, 6.6); mur(16.4, 61.4, W, 62.6, 5.4)
    for y in (12, 24, 36): G.box(sc, 1.7, y - .7, 0, 3.0, y + .7, 4.6, b, tile=4)
    G.cylinder(sc, 5.6, 50.5, 5.4, 0, 1.0, ka, None, n=26, su=6); G.cylinder(sc, 5.6, 50.5, 5.3, 1.0, 9.4, b, None, n=26, su=7); G.pyramid(sc, 5.6, 50.5, 9.3, 5.8, 3.0, rt, tile=2.6, n=26, rot=0)
    h = 6.2; X0, X1, Y0, Y1 = 6.4, 16.6, 47, 62.8                            # dom pod tynkiem, szczytem do ulicy
    for k, (p, q) in B.faces_of(X0, Y0, X1, Y1).items(): L = float(np.hypot(q[0] - p[0], q[1] - p[1])); G.wall(sc, p, q, 0, h, _tynk(sc, L, h, rng, (176, 158, 124), (L / 2, .7, 2.0) if k == "s" else None, 3 if L < 12 else 4))
    G.gable_roof(sc, X0, Y0, X1, Y1, h, 5.6, rt, sc.texture(T.weather(Image.new("RGB", (160, 160), (176, 158, 124)), rng, dirt=.15), wrap=True, key="tynk-b"), axis="y", ov=.3)
    G.box(sc, 11, Y1, h + 1.2, 12, Y1 + .05, h + 2.6, sc.texture(Image.new("RGB", (8, 8), (255, 214, 120)))); G.box(sc, 10.6, 52, h + 4, 11.6, 53, h + 7.6, b)
    return {"tiles": [8, 20]}


def ob_murz(w, d):          # proste odcinki zewnetrznego muru
    def f(sc):
        rng = np.random.default_rng(72); b = _gotyk(sc, rng); rt = sc.texture(T.roof_tiles(rng), wrap=True, key="dach"); ka = sc.texture(_kamienie(rng), wrap=True, key="glazy"); X, Y = w * 3.2, d * 3.2
        x0, x1, y0, y1 = (0, X, .2, 1.5) if w > d else (.9, 2.2, 0, Y)
        G.box(sc, x0, y0, 0, x1, y1, 6.6, b, tile=4); G.box(sc, x0 - .05, y0 - .08, 0, x1 + .05, y1 + .08, .9, ka, tile=5); G.box(sc, x0 - .1, y0 - .12, 6.6, x1 + .1, y1 + .12, 6.9, rt, tile=3)
        for u in np.arange(6, max(X, Y) - 2, 12): G.box(sc, *((u - .7, y1, 0, u + .7, y1 + 1.2, 4.6) if w > d else (x1, u - .7, 0, x1 + .9, u + .7, 4.6)), b, tile=4)
        return {"tiles": [w, d]}
    return f


def ob_przygrodek(sc):      # dlugi budynek przedzamcza z ceglami i murem pruskim w szczycie, mur i jasny domek nad dawna fosa
    rng = np.random.default_rng(73); b = _gotyk(sc, rng); rt = sc.texture(T.roof_tiles(rng), wrap=True, key="dach"); ka = sc.texture(_kamienie(rng), wrap=True, key="glazy"); h = 5.6
    for k, (p, q) in B.faces_of(0, .6, 30, 9.2).items():
        L = float(np.hypot(q[0] - p[0], q[1] - p[1])); im = _cegla(L, h, rng, [(x, 2.2, .9, 1.3) for x in np.arange(2.2, L - 1, 3.5)], ostre=False, lit=.4); ImageDraw.Draw(im).rectangle([0, (h - 4.7) * PPM, L * PPM, (h - 4.45) * PPM], fill=(108, 46, 34)); G.wall(sc, p, q, 0, h, sc.texture(im))
    G.box(sc, -.08, .5, 0, 30.1, 9.3, 1.2, ka, tile=5)
    pr = Image.new("RGB", (400, 400), (150, 70, 50)); pr.paste(T.brick_wall(400, 400, rng, base=(158, 84, 60))); d = ImageDraw.Draw(pr)
    for v in range(0, 400, 80): d.rectangle([v, 0, v + 13, 400], fill=(58, 44, 36)); d.rectangle([0, v, 400, v + 13], fill=(58, 44, 36))
    G.gable_roof(sc, 0, .6, 30, 9.2, h, 5.2, rt, sc.texture(pr, wrap=True, key="pruski"), axis="x", ov=.3)
    for x in (9, 20): G.box(sc, x - .45, 5, h + 2, x + .45, 5.9, h + 6.4, B.solid(sc, (190, 180, 162)))
    G.box(sc, 30, 7.4, 0, 45.2, 8.6, 4.6, b, tile=4); G.box(sc, 29.9, 7.3, 4.6, 45.2, 8.7, 4.9, rt, tile=3)
    X0, X1, Y0, Y1, h = 45.2, 53.4, .8, 15, 7.4                             # domek na ceglanym podmurowaniu
    for k, (p, q) in B.faces_of(X0, Y0, X1, Y1).items():
        L = float(np.hypot(q[0] - p[0], q[1] - p[1])); im = Image.new("RGB", (int(L * PPM), int(h * PPM))); im.paste(T.plaster_wall(int(L * PPM), int(h * PPM), rng, (222, 210, 176))); im.paste(_cegla(L, 3.4, rng), (0, int((h - 3.4) * PPM))); d = ImageDraw.Draw(im)
        for x in np.arange(1.9, L - .8, 3.4): d.rectangle([(x - .5) * PPM, (h - 6.2) * PPM, (x + .5) * PPM, (h - 4.6) * PPM], fill=(255, 214, 120) if rng.random() < .5 else (34, 44, 46), outline=(240, 236, 224), width=4)
        G.wall(sc, p, q, 0, h, sc.texture(im))
    G.gable_roof(sc, X0, Y0, X1, Y1, h, 4.4, rt, B.solid(sc, (222, 210, 176)), axis="y", ov=.3); G.box(sc, 49, 6, h + 2.4, 49.8, 6.8, h + 5.6, b)
    return {"tiles": [17, 5]}


def ob_amfi(sc):            # amfiteatr wpuszczony w sucha fose: scena pod murem miejskim, lawki lukiem na skarpie od strony miasta
    rng = np.random.default_rng(74); b = _gotyk(sc, rng); ka = sc.texture(_kamienie(rng), wrap=True, key="glazy"); rt = sc.texture(T.roof_tiles(rng), wrap=True, key="dach"); W, D, gl = 38.4, 35.2, 4.2; cx, cy, r0, dr, n = 8.5, 17.0, 9.5, 1.75, 10
    be = sc.texture(T.weather(Image.new("RGB", (160, 160), (128, 124, 116)), rng, dirt=.3), wrap=True, key="beton-a"); dk = B.solid(sc, (132, 92, 56)); g0 = np.random.default_rng(5).normal(0, 1, (256, 256)); g0 = sum(np.roll(g0, (a, b), (0, 1)) for a in range(3) for b in range(3)) / 3
    tr = sc.texture(Image.fromarray(np.clip(np.array([40, 54, 31]) + g0[..., None] * np.array([7, 9, 6]), 0, 255).astype("uint8")), wrap=True, key="trawa-a")
    def z(x, y):
        r = np.hypot(x - cx, y - cy); return min(0.0, max(-gl, -gl + (r - r0) * gl / (n * dr), -(D - y) * .36, -(W - x) * .36))
    N = 32; gx, gy = np.linspace(1.2, W, N + 1), np.linspace(1.0, D, N + 1)
    for i in range(N):
        for j in range(N):
            a, c, e, f = gx[i], gx[i + 1], gy[j], gy[j + 1]; P = [(a, e, z(a, e)), (c, e, z(c, e)), (c, f, z(c, f)), (a, f, z(a, f))]; t = be if max(p[2] for p in P) <= -gl + .01 else tr
            for q in ((0, 1, 2), (0, 2, 3)): G.poly(sc, [P[k] for k in q], t, (1, 0, 0), (0, -1, 0), 6, origin=(0, 0, 0), hint=(0, 0, 1))
    # mur miejski za scena (od zachodu) i mur grobli od polnocy: zchodza na dno fosy
    im = _cegla(D, gl + 5, rng, lit=0); d = ImageDraw.Draw(im); H = gl + 5
    for y in np.arange(3.5, D - 2, 4.7):
        for r, c in ((1.5, (110, 48, 36)), (1.25, (96, 84, 72))): d.rectangle([(y - r) * PPM, (H - 3.4) * PPM, (y + r) * PPM, (H - .8) * PPM], fill=c); d.pieslice([(y - r) * PPM, (H - 3.4 - r) * PPM, (y + r) * PPM, (H - 3.4 + r) * PPM], 180, 360, fill=c)
    im = sc.texture(im); L = W - 1.2; im2 = sc.texture(_cegla(L, gl + 1.1, rng, lit=0))
    for k in range(40):                                                      # mury ucinane linia skarpy
        a, c = D * k / 40, D * (k + 1) / 40; G.poly(sc, [(1.2, a, z(1.2, a) - .05), (1.2, c, z(1.2, c) - .05), (1.2, c, 5), (1.2, a, 5)], im, (0, -1, 0), (0, 0, 1), 1, origin=(1.2, D, -gl), uscale=D, vscale=H, hint=(1, 0, 0))
        a, c = 1.2 + L * k / 40, 1.2 + L * (k + 1) / 40; G.poly(sc, [(a, 1, z(a, 1) - .05), (c, 1, z(c, 1) - .05), (c, 1, 1.1), (a, 1, 1.1)], im2, (1, 0, 0), (0, 0, 1), 1, origin=(1.2, 1, -gl), uscale=L, vscale=gl + 1.1, hint=(0, 1, 0))
    G.box(sc, 0, D - .02, 0, 1.2, D, 5, b, tile=4); G.box(sc, -.1, 0, 5, 1.35, D + .05, 5.35, rt, tile=3); G.box(sc, W - .02, 0, 0, W, 1, 1.1, b); G.box(sc, 1.2, -.05, 1.1, W, 1.1, 1.35, B.solid(sc, (140, 134, 122)))
    # scena z desek i zaplecze
    G.box(sc, 2.6, 9.5, -gl, 11.2, 24.5, -gl + 1.0, be, tile=4)
    for k in range(20): G.box(sc, 2.6, 9.5 + k * .75, -gl + 1.0, 11.2, 9.5 + k * .75 + .7, -gl + 1.06 + .01 * (k % 2), B.solid(sc, ((104, 76, 50), (112, 82, 54), (98, 70, 46))[k % 3]))
    for y in (11, 22.2): G.box(sc, 3.4, y, -gl + 1, 4.9, y + 1.6, -gl + 3.6, B.solid(sc, (26, 26, 30))); G.box(sc, 4.9, y + .2, -gl + 1.3, 4.95, y + 1.4, -gl + 3.4, B.solid(sc, (62, 62, 68)))
    # dach sceny: lekki, oparty o mur i cztery stalowe slupy, uniesiony ku widowni
    st = B.solid(sc, (86, 92, 94)); Ya, Yb, Xa, Xb, za, zb = 8.6, 25.4, 1.2, 12.0, .9, 2.6; dz = lambda x: za + (zb - za) * (x - Xa) / (Xb - Xa)
    bl = Image.new("RGB", (256, 256), (92, 98, 98)); d = ImageDraw.Draw(bl)
    for x in range(0, 256, 16): d.rectangle([x, 0, x + 6, 256], fill=(112, 118, 117)); d.line([x + 8, 0, x + 8, 256], fill=(66, 71, 73), width=2)
    bl = sc.texture(T.weather(bl, rng, dirt=.25), wrap=True, key="blacha-sceny"); ds = B.solid(sc, (104, 74, 50))
    G.poly(sc, [(Xa, Ya, za + .3), (Xb, Ya, zb + .3), (Xb, Yb, zb + .3), (Xa, Yb, za + .3)], bl, (0, 1, 0), (1, 0, 0), 4, origin=(0, 0, 0), hint=(0, 0, 1))
    G.poly(sc, [(Xa, Ya, za), (Xb, Ya, zb), (Xb, Yb, zb), (Xa, Yb, za)], ds, (0, 1, 0), (1, 0, 0), 4, hint=(0, 0, -1))
    G.poly(sc, [(Xa, Yb, za - .1), (Xb, Yb, zb - .1), (Xb, Yb, zb + .34), (Xa, Yb, za + .34)], ds, (1, 0, 0), (0, 0, 1), 4, hint=(0, 1, 0)); G.box(sc, Xb - .05, Ya, zb - .25, Xb + .12, Yb, zb + .36, ds)
    for y in (9.2, 24.8):
        for x in (3.0, 10.8): G.box(sc, x - .13, y - .13, -gl, x + .13, y + .13, dz(x), st)
    for y in np.arange(10.4, 24.5, 2.2): G.box(sc, Xb - .5, y - .18, zb - .75, Xb - .15, y + .18, zb - .3, B.solid(sc, (34, 34, 38)))      # reflektory pod okapem
    for k in range(3): G.box(sc, 6 + k * .9, 24.5, -gl, 6.9 + k * .9, 25.6, -gl + .33 * (k + 1), be)
    # rzedy lawek na betonowych stopniach, trzy przejscia ze schodkami
    for k in range(n - 1):
        r = r0 + (k + .25) * dr; zz = -gl + (k + .9) * gl / n
        for a in np.arange(-56, 57, 4.0):
            A, C = np.radians(a), np.radians(a + 4); pr = min(abs(a + 2 - u) for u in (-28, 0, 28)) < 2.1; pt = lambda q, t: (cx + q * np.cos(t), cy + q * np.sin(t))
            if max(pt(r + 1.3, A)[1], pt(r + 1.3, C)[1]) > D - 2.5 or min(pt(r + 1.3, A)[1], pt(r + 1.3, C)[1]) < 1.6: continue
            def blok(q0, q1, z0, z1, t): G.prism(sc, [pt(q0, A), pt(q1, A), pt(q1, C), pt(q0, C)][::1], z0, z1, t, t)
            if pr: blok(r - .2, r + .7, zz - .5, zz, be); blok(r + .7, r + 1.55, zz - .3, zz + .22, be); continue
            blok(r - .15, r + 1.3, zz - .6, zz, be); blok(r + .35, r + .85, zz + .34, zz + .46, dk)
            for t in (A + .01, C - .012): u, v = pt(r + .6, t); G.box(sc, u - .1, v - .1, zz, u + .1, v + .1, zz + .34, be)
    for x, y in ((26, 3), (30.5, 30)): G.box(sc, x - .09, y - .09, z(x, y), x + .09, y + .09, 7, B.solid(sc, (70, 74, 76))); G.box(sc, x - .5, y - .5, 7, x + .1, y + .5, 7.5, sc.texture(Image.new("RGB", (8, 8), (255, 236, 180))))
    return {"tiles": [12, 11]}


def ob_stary(sc):           # stary ratusz 1949-2003: cztery skrzydla wokol podworka, pod tynkiem, bez wiezyczki
    rng = np.random.default_rng(43); h = 8.2; W, D = 25.0, 34.8
    rt = sc.texture(T.roof_tiles(rng), wrap=True, key="dach"); ty = (198, 180, 144)
    pl = sc.texture(T.weather(Image.new("RGB", (160, 160), ty), rng, dirt=.12), wrap=True, key="tynk-ratusz")
    def sciana(L, h, drzwi=()):
        im = T.plaster_wall(int(L * PPM), int(h * PPM), rng, ty); d = ImageDraw.Draw(im); q = lambda a, b, c, e, f, **k: d.rectangle([a * PPM, (h - e) * PPM, c * PPM, (h - b) * PPM], fill=f, **k)
        q(0, 0, L, .9, (128, 118, 104)); q(0, h - .5, L, h, (222, 210, 184)); q(0, h - .62, L, h - .5, (140, 124, 96))
        if h > 6: q(0, 4.15, L, 4.45, (220, 208, 182)); q(0, 4.05, L, 4.15, (146, 130, 102))
        n = max(1, int(round((L - 1.2) / 2.9)))
        for f, y in enumerate((1.35, 5.0) if h > 6 else (1.35,)):
            for k in range(n):
                x = L * (k + .5) / n; a, b = .55, 1.95
                if f == 0 and k in drzwi:
                    q(x - 1.15, 0, x + 1.15, 3.5, (222, 210, 184)); q(x - .85, 0, x + .85, 3.15, (74, 46, 30)); q(x - .7, 2.35, x + .7, 2.95, (255, 214, 120)); d.line([x * PPM, (h - 2.35) * PPM, x * PPM, h * PPM], fill=(34, 20, 14), width=3); continue
                q(x - a - .2, y - .18, x + a + .2, y + b + .2, (222, 210, 184)); q(x - a, y, x + a, y + b, (255, 214, 120) if rng.random() < .42 else (34, 38, 50))
                d.line([x * PPM, (h - y - b) * PPM, x * PPM, (h - y) * PPM], fill=(232, 226, 210), width=4); d.line([(x - a) * PPM, (h - y - b * .68) * PPM, (x + a) * PPM, (h - y - b * .68) * PPM], fill=(232, 226, 210), width=4)
                q(x - a - .28, y - .26, x + a + .28, y - .14, (150, 134, 106))
        return sc.texture(im)
    def skrz(x0, y0, x1, y1, h, rh, os, drzwi={}):
        for k, (p, q) in B.faces_of(x0, y0, x1, y1).items(): G.wall(sc, p, q, 0, h, sciana(float(np.hypot(q[0] - p[0], q[1] - p[1])), h, drzwi.get(k, ())))
        G.gable_roof(sc, x0, y0, x1, y1, h, rh, rt, pl, axis=os, ov=.35)
    skrz(0, 4, 10.4, 30, h, 6.2, "y")                                # skrzydlo zachodnie
    skrz(0, 0, W - .6, 11.2, h, 6.2, "x", {"e": (1,)})               # polnocne
    skrz(W - 5.6, 11.2, W - .6, 24.6, h, 3.4, "y", {"e": (3,)})           # polnocno-wschodnie, miedzywojenne
    skrz(0, D - 10.2, W, D, h, 7.2, "x", {"s": (4,), "e": (1,)})     # poludniowe, najstarsze
    G.box(sc, 10, 11, 0, 19.6, 24.8, .04, B.solid(sc, (96, 92, 86))); c = B.solid(sc, (40, 44, 56)); okn = sc.texture(Image.new("RGB", (8, 8), (255, 214, 120)))
    for x in (0, W - .45):                                            # murki szczytowe nad polacia
        for k in range(14): u = k / 14; G.box(sc, x, D - 10.2 + 5.1 * u, h + 7.2 * u, x + .45, D - 5.1 * u, h + 7.2 * (u + 1 / 14) + .35, pl)
    for y, z, a in ((D - 7.6, 1.0, .35), (D - 6.1, 1.3, .55), (D - 4.1, 1.3, .55), (D - 2.6, 1.0, .35)):   # okienka w szczycie od wschodu
        G.box(sc, W - .02, y - a - .1, h + .7, W + .03, y + a + .1, h + .9 + z, B.solid(sc, (222, 210, 184))); G.box(sc, W, y - a, h + .8, W + .05, y + a, h + .8 + z, okn if a > .5 else c)
    kam = B.solid(sc, (150, 142, 128)); p = 25.0 * 4.5 / 8                 # kamienny portal od poludnia
    for x in (p - 1.35, p + 1.0): G.box(sc, x, D, 0, x + .35, D + .3, 3.5, kam)
    G.box(sc, p - 1.55, D, 3.5, p + 1.55, D + .42, 3.95, kam); G.box(sc, p - 1.5, D, 0, p + 1.5, D + .7, .28, kam)
    for x, y in ((6.5, D - 5.6), (18, D - 5.6), (5.6, 15), (5.6, 21), (14, 6)): G.box(sc, x - .45, y - .7, h + 4, x + .45, y + .7, h + 8.2, sc.texture(T.brick_wall(120, 120, rng), wrap=True, key="brick_small"))
    return {"tiles": [8, 11]}


def ob_katedra(sc):         # sw. Jakub: gotycka hala 59 x 25 m na osi pn.-pd., wieza od poludnia, wtopiona w korpus
    rng = np.random.default_rng(46); W, D, h = 24.6, 59.0, 13.0; xw, tw = W / 2, 10.0
    b = sc.texture(T.brick_wall(160, 160, rng, base=(150, 66, 46)), wrap=True, key="gotyk"); rt = sc.texture(T.roof_tiles(rng, (132, 62, 46)), wrap=True, key="dachk"); ka = B.solid(sc, (170, 160, 140)); cop = sc.texture(T.roof_copper(rng), wrap=True, key="copper")
    x0, x1 = .9, W - .9
    for k, (p, q) in B.faces_of(x0, 0, x1, D).items():
        L = float(np.hypot(q[0] - p[0], q[1] - p[1])); n = 8 if L > 30 else 3
        ok = [(L * (i + .5) / n, 3.0, 1.9, 6.6) for i in range(n)] if k != "s" else [(3.6, 3, 1.7, 6.2), (L - 3.6, 3, 1.7, 6.2)]
        G.wall(sc, p, q, 0, h, sc.texture(_cegla(L, h, rng, ok, lit=.55)))
    G.gable_roof(sc, x0, 0, x1, D - 1, h, 14.5, rt, b, axis="y", ov=0)
    _schodki(sc, x0, x1, 0, .9, h, 15.2, b, 9); _schodki(sc, x0, x1, D - 1, D, h, 14.6, b, 9)
    for i in range(9):                                   # przypory
        y = .6 + (D - 1.2) * i / 8
        for a, c in ((0, x0), (x1, W)): G.box(sc, a, y - .55, 0, c, y + .55, 9.4, b, tile=4); G.box(sc, a, y - .6, 9.4, c, y + .6, 9.7, ka)
    th = 37.0; y0, y1 = D - tw, D + .25; a, c = xw - tw / 2, xw + tw / 2
    im = _cegla(tw, th, rng, [(x, y, 1.0, 3.4) for y in (14, 20, 26, 31.2) for x in (2.2, 5, 7.8)], lit=.12); d = ImageDraw.Draw(im)
    for y in (12.4, 18.4, 24.4, 30.0, 36.0): d.rectangle([0, (th - y - .35) * PPM, tw * PPM, (th - y) * PPM], fill=(190, 172, 140))
    fr = im.copy(); d = ImageDraw.Draw(fr); px = PPM                     # portal ostrolukowy i okno nad nim
    for r, k in ((2.1, (96, 44, 32)), (1.75, (172, 100, 74)), (1.4, (58, 36, 26))): d.rectangle([(5 - r) * px, (th - 3.6) * px, (5 + r) * px, th * px], fill=k); d.polygon([((5 - r) * px, (th - 3.6) * px), (5 * px, (th - 3.6 - r * 1.5) * px), ((5 + r) * px, (th - 3.6) * px)], fill=k)
    d.ellipse([4.1 * px, (th - 33.0 + 20.6) * px, 5.9 * px, (th - 33.0 + 22.4) * px], fill=(252, 226, 150), outline=(70, 56, 40), width=5)
    for k, (p, q) in B.faces_of(a, y0, c, y1).items(): G.wall(sc, p, q, 0, th, sc.texture(fr if k == "s" else im))
    for u in (a, c): G.box(sc, u - .8, D - 1.2, 0, u + .8, D + .9, 11.5, b, tile=4); G.pyramid(sc, u, D - .1, 11.5, 1.1, 1.6, b, tile=4)
    G.box(sc, a - .3, y0 - .3, th, c + .3, y1 + .3, th + .5, ka); cy = (y0 + y1) / 2
    G.pyramid(sc, xw, cy, th + .5, 6.6, 7.0, rt, tile=2.5, n=4); G.cylinder(sc, xw, cy, 1.9, th + 5.2, th + 9.4, cop, None, n=8, su=4); G.pyramid(sc, xw, cy, th + 9.4, 2.5, 8.5, cop, tile=2.0, n=8, rot=np.pi / 8)
    return {"tiles": [8, 19]}


def ob_ewang(sc):           # kosciol ewangelicki Chrystusa Zbawiciela: neogotyk z czerwonej cegly, wieza od ul. Zamkowej
    rng = np.random.default_rng(47); W, h = 15.4, 9.5; b = sc.texture(T.brick_wall(160, 160, rng, base=(158, 62, 44)), wrap=True, key="neo"); rt = sc.texture(T.roof_slate(rng), wrap=True, key="lupek"); ka = B.solid(sc, (176, 164, 142))
    for k, (p, q) in B.faces_of(.8, 4, W - .8, 27).items():
        L = float(np.hypot(q[0] - p[0], q[1] - p[1])); n = 5 if L > 18 else 2
        G.wall(sc, p, q, 0, h, sc.texture(_cegla(L, h, rng, [(L * (i + .5) / n, 2.4, 1.3, 4.6) for i in range(n)] if L > 18 else [(2.4, 2.4, 1.1, 4.4), (L - 2.4, 2.4, 1.1, 4.4)], lit=.6)))
    G.gable_roof(sc, .8, 4, W - .8, 27, h, 9.6, rt, b, axis="y", ov=.25); _schodki(sc, .8, W - .8, 26.4, 27.1, h, 10, b, 7)
    G.box(sc, 4, 0, 0, W - 4, 4, 8, b, tile=4); G.hip_roof(sc, 4, 0, W - 4, 6, 8, 5, rt)
    for i in range(6):
        for a, c in ((0, .8), (W - .8, W)): y = 4.6 + 21.8 * i / 5; G.box(sc, a, y - .4, 0, c, y + .4, 7, b, tile=4)
    a, c, y0, y1, th = W / 2 - 3, W / 2 + 3, 23.6, 29.6, 24.0
    im = _cegla(6, th, rng, [(x, y, .9, 2.8) for y in (11, 18.5) for x in (1.9, 4.1)], lit=.3); fr = _cegla(6, th, rng, [(3, 0, 1.9, 3.2), (3, 6.6, 1.5, 2.2), (1.9, 11, .9, 2.8), (4.1, 11, .9, 2.8), (1.9, 18.5, .9, 2.8), (4.1, 18.5, .9, 2.8)], lit=.4)
    for k, (p, q) in B.faces_of(a, y0, c, y1).items(): G.wall(sc, p, q, 0, th, sc.texture(fr if k == "s" else im))
    for z in (9.6, 16.8, th): G.box(sc, a - .2, y0 - .2, z, c + .2, y1 + .2, z + .35, ka)
    for u in (a, c):
        for v in (y0, y1): G.box(sc, u - .5, v - .5, th, u + .5, v + .5, th + 1.8, b); G.pyramid(sc, u, v, th + 1.8, .8, 2.4, rt, tile=2)
    G.pyramid(sc, W / 2, (y0 + y1) / 2, th + .35, 3.4, 15, rt, tile=2.0, n=8, rot=np.pi / 8)
    return {"tiles": [5, 9]}


# kamienice rynku z lat 50.: podcienia, pietra pod sgraffitem, szczyty stylizowane na renesans i barok
RYN = [((206, 170, 112), (122, 76, 48)), ((186, 120, 92), (236, 214, 176)), ((150, 164, 138), (78, 84, 70)), ((214, 200, 168), (140, 70, 50)), ((188, 148, 84), (88, 60, 44)), ((160, 150, 150), (96, 60, 56))]


def _sgraffito(d, X0, Y0, X1, Y1, c, rodzaj, rng):      # pas dekoracji wydrapany w tynku
    w = X1 - X0; s = Y1 - Y0
    if rodzaj == 0:
        n = max(2, int(w / s))
        for k in range(n):
            x = X0 + w * (k + .5) / n; r = s * .36; d.ellipse([x - r, Y0 + s / 2 - r, x + r, Y0 + s / 2 + r], outline=c, width=4); d.line([x - r, Y0 + s / 2, x + r, Y0 + s / 2], fill=c, width=3); d.line([x, Y0 + s / 2 - r, x, Y0 + s / 2 + r], fill=c, width=3)
    elif rodzaj == 1:
        n = max(3, int(w / s * 1.3)); p = []
        for k in range(n * 2 + 1): p.append((X0 + w * k / (2 * n), Y0 + (s * .18 if k % 2 else s * .82)))
        d.line(p, fill=c, width=5)
        for k in range(n): x = X0 + w * (k + .5) / n; d.ellipse([x - 5, Y1 - s * .32, x + 5, Y1 - s * .32 + 10], fill=c)
    else:
        n = max(2, int(w / s * .9))
        for k in range(n):
            x = X0 + w * (k + .5) / n
            for a in (-1, 1): d.arc([x - s * .5 + a * s * .22, Y0 + s * .15, x + s * .5 + a * s * .22, Y1 - s * .12], 200 if a > 0 else 250, 290 if a > 0 else 340, fill=c, width=4)
            d.polygon([(x, Y0 + s * .15), (x + s * .15, Y0 + s * .5), (x, Y0 + s * .85), (x - s * .15, Y0 + s * .5)], fill=c)
    for y in (Y0, Y1): d.line([X0, y, X1, y], fill=c, width=4)


def _postac(d, x, y, h, c):                             # stojaca postac w sgraffito (rzemieslnik, mieszczka)
    d.ellipse([x - h * .09, y - h, x + h * .09, y - h * .8], fill=c); d.polygon([(x - h * .13, y - h * .76), (x + h * .13, y - h * .76), (x + h * .2, y), (x - h * .2, y)], fill=c)
    d.line([(x - h * .12, y - h * .72), (x - h * .28, y - h * .45), (x - h * .12, y - h * .36)], fill=c, width=5); d.line([(x + h * .12, y - h * .72), (x + h * .3, y - h * .9)], fill=c, width=5)


def _rynkowa(sc, seed, W, D, napis=None):
    rng = np.random.default_rng(700 + seed); wall, c = RYN[seed % len(RYN)]; z1, FH = 3.7, 3.05; h = z1 + 2 * FH + .55; g = 2.7
    im = T.plaster_wall(int(W * PPM), int((h - z1) * PPM), rng, wall); d = ImageDraw.Draw(im); H = h - z1; px = PPM
    n = max(3, int(round(W / 3.0))); ram = tuple(min(255, int(v * 1.0 + 40)) for v in wall)
    _sgraffito(d, 8, (H - .52) * px, W * px - 8, (H - .08) * px, c, seed % 3, rng)
    _sgraffito(d, 8, .1 * px, W * px - 8, .46 * px, c, (seed + 1) % 3, rng)
    for f in (0, 1):
        y = .95 + f * FH
        for k in range(n):
            x = W * (k + .5) / n; a, b = .52, 1.6
            d.rectangle([(x - a - .16) * px, (H - y - b - .16) * px, (x + a + .16) * px, (H - y + .14) * px], fill=ram); d.rectangle([(x - a) * px, (H - y - b) * px, (x + a) * px, (H - y) * px], fill=(255, 214, 120) if rng.random() < .4 else (34, 38, 50))
            d.line([x * px, (H - y - b) * px, x * px, (H - y) * px], fill=(236, 230, 214), width=4); d.line([(x - a) * px, (H - y - b * .66) * px, (x + a) * px, (H - y - b * .66) * px], fill=(236, 230, 214), width=3)
            if k < n - 1:
                X = W * (k + 1) / n
                if f == 1 and seed % 2 == 0: _postac(d, X * px, (H - y + .05) * px, 1.55 * px, c)
                else: _sgraffito(d, (X - .42) * px, (H - y - 1.35) * px, (X + .42) * px, (H - y - .35) * px, c, (seed + f) % 3, rng)
    G.wall(sc, (W, D), (0, D), z1, h, sc.texture(im))
    pl = sc.texture(T.weather(Image.new("RGB", (160, 160), tuple(int(v * .9) for v in wall)), rng, dirt=.12), wrap=True); cok = B.solid(sc, tuple(int(v * .72) for v in wall)); ciem = B.solid(sc, (58, 54, 50))
    for k, (p, q) in B.faces_of(0, 0, W, D).items():
        if k != "s": G.wall(sc, p, q, 0, h, pl)
    w = Image.new("RGB", (int(W * px), int(z1 * px)), (96, 84, 70)); e = ImageDraw.Draw(w); m = max(2, int(round(W / 3.3))); S = W / m
    for k in range(m):                                  # witryny w glebi podcieni
        a, b = (k * S + .5) * px, ((k + 1) * S - .5) * px
        e.rectangle([a, .9 * px, b, (z1 - .5) * px], fill=(255, 206, 126), outline=(70, 46, 32), width=7); e.line([(a + b) / 2, .9 * px, (a + b) / 2, (z1 - .5) * px], fill=(70, 46, 32), width=5)
        for _ in range(5): X = rng.uniform(a + 12, b - 40); e.rectangle([X, (z1 - .5) * px - rng.uniform(16, 44), X + 24, (z1 - .5) * px - 4], fill=tuple(int(v) for v in rng.integers(70, 190, 3)))
    G.wall(sc, (W - .1, D - g), (.1, D - g), 0, z1, sc.texture(w))
    for k in range(m + 1):                              # filary i luki
        x = min(max(k * S, .42), W - .42); G.box(sc, x - .42, D - .8, 0, x + .42, D, z1, cok)
    for k in range(m):
        x0, x1 = (k * S + .42 if k else .84), ((k + 1) * S - .42 if k < m - 1 else W - .84); x, a = (x0 + x1) / 2, (x1 - x0) / 2
        for u in range(7):
            q = a * np.sqrt(max(0, 1 - ((u + 1) / 7.6) ** 2)); z = 2.2 + 1.5 * u / 7
            G.box(sc, x0, D - .8, z, x - q, D, z + .23, cok); G.box(sc, x + q, D - .8, z, x1, D, z + .23, cok)
    G.box(sc, 0, D - .02, z1 - .1, W, D + .14, z1 + .1, cok); G.box(sc, 0, D - .05, h - .12, W, D + .22, h + .1, cok)
    rt = sc.texture(T.roof_tiles(rng, [(150, 68, 48), (128, 60, 45), (138, 74, 52)][seed % 3]), wrap=True, key=("dachr", seed % 3)); cegla = sc.texture(T.brick_wall(120, 120, rng), wrap=True, key="brick_small")
    if napis:
        G.gable_roof(sc, 0, 0, W, D, h, 5.6, rt, pl, axis="x", ov=.12); im = Image.new("RGB", (int((W - 2) * 40), 48), (52, 24, 22)); q = ImageDraw.Draw(im); F = T.font(T.FONT_B, 40)
        q.text((im.size[0] / 2, 24), napis, fill=(255, 226, 150), font=F, anchor="mm"); G.wall(sc, (W - 1, D + .2), (1, D + .2), z1 + .02, z1 + .62, sc.texture(im))
        for x in np.arange(2, W - 1, 3.0): G.box(sc, x - .7, D - 2.6, h + .9, x + .7, D - .9, h + 2.5, pl); G.gable_roof(sc, x - .7, D - 3.6, x + .7, D - .9, h + 2.5, .8, rt, pl, axis="y", ov=.1); G.box(sc, x - .4, D - .92, h + 1.2, x + .4, D - .86, h + 2.2, sc.texture(Image.new("RGB", (8, 8), (255, 214, 120))))
    else:
        rh = 5.4; G.gable_roof(sc, 0, 0, W, D - .5, h, rh, rt, pl, axis="y", ov=0)
        if seed % 3 == 0: _schodki(sc, 0, W, D - .5, D, h, rh + .7, pl, 5)                       # renesansowy, schodkowy
        elif seed % 3 == 1:                                                                     # barokowy, falisty
            for k in range(14):
                u = k / 14; a = W / 2 * (1 - u ** 1.5 * .8) * (1 - .1 * np.sin(u * 12.5)); G.box(sc, W / 2 - a, D - .5, h + (rh + .6) * u, W / 2 + a, D, h + (rh + .6) * (u + 1 / 14), pl)
        else:                                                                                   # trojkatny z attyka
            for k in range(12): a = W / 2 * (1 - k / 12.5); G.box(sc, W / 2 - a, D - .5, h + rh * k / 12, W / 2 + a, D, h + rh * (k + 1) / 12, pl)
        o = Image.new("RGB", (96, 96), wall); q = ImageDraw.Draw(o); q.ellipse([10, 10, 86, 86], outline=c, width=8); q.rectangle([34, 24, 62, 74], fill=(255, 214, 120) if seed % 2 else (36, 40, 52), outline=ram, width=4)
        G.wall(sc, (W / 2 + .95, D + .03), (W / 2 - .95, D + .03), h + .7, h + 2.6, sc.texture(o))
    G.box(sc, W * .28 - .4, D * .35, h + 1.5, W * .28 + .4, D * .35 + 1.2, h + 5.6, cegla)


def ob_ryn(o, seed, n, napis=None):
    def f(sc):
        W = n * 3.2; _rynkowa(sc, seed, W, 15.4, napis)
        if o == "v": obrot(sc, W)
        return {"tiles": [n, 5] if o == "h" else [5, n]}
    return f


def ob_urania(sc):          # hala Urania 1978: pierscien 70 m, kopula do 27 m, elewacja z plyt metalowych nad przeszklonym parterem
    rng = np.random.default_rng(44); C = 35.2; R = 33.6; n = 48; q = 4096
    szklo = Image.new("RGB", (q, 190), (70, 74, 80)); d = ImageDraw.Draw(szklo)
    for i in range(128):
        x = i * 32; k = i % 16
        if k in (7, 8): d.rectangle([x, 20, x + 31, 190], fill=(255, 226, 160)); d.line([x + 15, 60, x + 15, 190], fill=(60, 50, 40), width=3)   # wejscia
        else: d.rectangle([x + 2, 26, x + 29, 150], fill=(206, 164, 92) if rng.random() < .5 else (50, 60, 78)); d.line([x + 2, 84, x + 29, 84], fill=(70, 74, 80), width=5)
        d.line([x, 0, x, 190], fill=(120, 122, 126), width=5)
    blacha = Image.new("RGB", (q, 220), (196, 202, 210)); d = ImageDraw.Draw(blacha)
    for i in range(96):
        x = i * q / 96; c = int(rng.integers(-9, 10)); d.rectangle([x, 0, x + q / 96, 220], fill=(204 + c, 210 + c, 218 + c))
        d.rectangle([x + 9, 30, x + q / 96 - 9, 190], fill=(168 + c, 175 + c, 186 + c)); d.line([x + 9, 30, x + q / 96 - 9, 30], fill=(240, 244, 250), width=4); d.line([x, 0, x, 220], fill=(96, 100, 108), width=3)
        if rng.random() < .3: d.line([x + 20, 190, x + 20, 190 + int(rng.integers(8, 28))], fill=(120, 92, 70), width=4)      # zacieki
    rdza = B.solid(sc, (112, 118, 126)); roof = B.solid(sc, (134, 140, 148)); roof2 = B.solid(sc, (130, 136, 144)); rib = B.solid(sc, (166, 172, 180))
    G.cylinder(sc, C, C, R + .9, 0, .5, B.solid(sc, (120, 118, 112)), None, n=n, su=1)                    # cokol
    G.cylinder(sc, C, C, R - 1.6, .5, 4.6, sc.texture(szklo), None, n=n, su=1)
    G.cylinder(sc, C, C, R + 1.0, 4.6, 5.2, rdza, rdza, n=n, su=1)
    G.cylinder(sc, C, C, R + 1.0, 5.2, 10.4, sc.texture(blacha), None, n=n, su=1)
    G.cylinder(sc, C, C, R + 1.3, 10.4, 11.2, rib, rib, n=n, su=1)
    for i in range(24):                                          # slupy podtrzymujace wieniec
        t = 2 * np.pi * i / 24; x, y = C + (R + .2) * np.cos(t), C + (R + .2) * np.sin(t); G.box(sc, x - .3, y - .3, .5, x + .3, y + .3, 4.6, rib)
    a = np.linspace(0, 2 * np.pi, n + 1); m = 9
    prof = [((R - .2) * np.cos(t), 11.0 + 15.0 * np.sin(t)) for t in np.linspace(0, np.pi / 2, m)]
    for j, ((r0, z0), (r1, z1)) in enumerate(zip(prof, prof[1:])):
        for i in range(n):
            k = [(C + r * np.cos(t), C + r * np.sin(t), z) for r, z, t in ((r0, z0, a[i]), (r0, z0, a[i + 1]), (max(r1, .01), z1, a[i + 1]), (max(r1, .01), z1, a[i]))]
            u = (a[i] + a[i + 1]) / 2; w = (j + .5) / (m - 1) * np.pi / 2
            G.poly(sc, k, rib if i % 6 == 0 else roof if (i + j) % 2 else roof2, (-np.sin(u), np.cos(u), 0), (np.cos(u), np.sin(u), 0), 4.0, hint=(np.cos(u) * np.cos(w), np.sin(u) * np.cos(w), np.sin(w)))
    G.cylinder(sc, C, C, 2.2, 25.6, 27, rib, rdza, n=16, su=1)                                            # swietlik
    zi = [B.solid(sc, c) for c in ((44, 66, 40), (52, 76, 44), (38, 58, 38))]; kr = B.solid(sc, (126, 124, 118))
    for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):              # klomby w naroznikach dzialki, poza okregiem
        f = lambda v, o: v if not o else 2 * C - v
        for u, v in ((1.4, 1.4), (4.0, 1.6), (1.6, 4.0), (6.6, 1.5), (1.5, 6.6), (3.9, 3.9)):
            x, y = f(u, sx), f(v, sy); r = rng.uniform(.8, 1.15); G.cylinder(sc, x, y, r, 0, .7, zi[rng.integers(3)], None, n=8, su=1); G.pyramid(sc, x, y, .7, r, .8, zi[rng.integers(3)], tile=2.0, n=8, rot=.3)
    return {"tiles": [22, 22]}


def ob_urania2(sc):         # mala sala i zaplecze przy hali (niski pawilon od poludnia)
    rng = np.random.default_rng(46); X1, Y1, h = 44.8, 11.6, 6.6
    def sciana(L):
        im = T.plaster_wall(int(L * PPM), int(h * PPM), rng, (164, 160, 150)); d = ImageDraw.Draw(im); H = im.size[1]
        d.rectangle([0, 0, im.size[0], int(.9 * PPM)], fill=(122, 128, 138)); d.rectangle([0, H - int(.7 * PPM), im.size[0], H], fill=(92, 90, 86))
        for x in np.arange(1.2, L - 2.4, 2.9):
            lit = rng.random() < .5; d.rectangle([x * PPM, 1.5 * PPM, (x + 2.2) * PPM, 3.6 * PPM], fill=(250, 212, 132) if lit else (46, 54, 70), outline=(118, 120, 124), width=4); d.line([(x + 1.1) * PPM, 1.5 * PPM, (x + 1.1) * PPM, 3.6 * PPM], fill=(118, 120, 124), width=4)
        return im, d, H
    im, d, H = sciana(X1)
    for x in (20.6, 23.2): d.rectangle([x * PPM, H - 2.6 * PPM, (x + 2.2) * PPM, H], fill=(255, 224, 156), outline=(110, 74, 46), width=6)
    e, _, _ = sciana(Y1); pl = B.solid(sc, (150, 146, 138)); pa = B.solid(sc, (78, 78, 82)); bet = B.solid(sc, (156, 154, 148))
    G.box(sc, 0, 0, 0, X1, Y1, h, {"s": sc.texture(im), "e": sc.texture(e), "n": pl, "w": pl, "t": pa})
    G.box(sc, -.2, Y1 - .3, h, X1 + .2, Y1 + .1, h + .5, bet); G.box(sc, X1 - .3, 0, h, X1 + .1, Y1, h + .5, bet)
    G.box(sc, 19, Y1, 3.0, 27, Y1 + 1.2, 3.35, bet)
    for x, y in ((8, 4), (16, 7), (33, 4), (39, 7)): G.box(sc, x, y, h, x + 2, y + 1.6, h + 1.1, B.solid(sc, (112, 114, 118)))      # wentylatory
    return {"tiles": [14, 4]}


def maska_napisu(t, rz=84):  # napis jako siatka 0/1, przyciety do liter
    f = T.font(T.FONT_B, 200); im = Image.new("L", (int(f.getlength(t)) + 40, 300), 0); ImageDraw.Draw(im).text((20, 150), t, font=f, fill=255, anchor="lm")
    im = im.crop(im.getbbox()); return np.asarray(im.resize((max(1, im.size[0] * rz // im.size[1]), rz))) > 127


def litery(sc, m, ya, yb, x, z, h, lico, bok, gr=.55):  # przestrzenne litery stojace wzdluz y (ya = poczatek napisu, po lewej), licem na wschod
    H, W = m.shape; u = (yb - ya) / W; v = h / H
    for r in range(H):
        k = np.flatnonzero(np.diff(np.r_[0, m[r].astype(int), 0]))
        for a, b in zip(k[::2], k[1::2]):
            G.box(sc, x, ya + b * u, z + h - (r + 1) * v, x + gr, ya + a * u, z + h - r * v, {"s": bok, "n": bok, "w": bok, "t": bok})
            G.wall(sc, (x + gr, ya + b * u), (x + gr, ya + a * u), z + h - (r + 1) * v, z + h - r * v, lico, (b - a) / W, 1 / H, (a / W, 1 - (r + 1) / H), F_EMISSIVE)


def ob_stadion(sc):         # trybuna kryta stadionu OSiR (1978): front na wschod, 4 dachy jak w obrysach planu, schody w brazowych balustradach
    rng = np.random.default_rng(78); L = 144.0
    S = lambda *c: B.solid(sc, c)
    bet, betj, betc, braz, slup, okap, drew, drew2 = S(142, 140, 134), S(168, 166, 158), S(104, 103, 100), S(150, 70, 40), S(52, 38, 34), S(198, 152, 52), S(158, 124, 78), S(124, 104, 78)
    kam = T.plaster_wall(256, 256, rng, (196, 172, 134)); d = ImageDraw.Draw(kam)          # piaskowiec lozy honorowej
    for y in range(0, 256, 32):
        for x in range(-(y // 32 % 2) * 32, 256, 64): d.rectangle([x, y, x + 64, y + 32], outline=(150, 130, 100), width=2)
    kam = sc.texture(kam, wrap=True, key="piask")
    bl = Image.new("RGB", (1024, 1024), (126, 128, 126)); d = ImageDraw.Draw(bl)          # blacha falista, arkusze o roznym stopniu zuzycia
    for i in range(8):
        for j in range(4): c = int(rng.integers(-9, 8)); d.rectangle([i * 128, j * 256, i * 128 + 128, j * 256 + 256], fill=(126 + c, 127 + c, 124 + c))
    for x in range(0, 1024, 16): d.rectangle([x, 0, x + 5, 1024], fill=(94, 97, 98)); d.rectangle([x + 9, 0, x + 12, 1024], fill=(146, 149, 148))
    for j in range(1, 4): d.line([0, j * 256, 1024, j * 256], fill=(84, 86, 86), width=4)
    for _ in range(26): x, y = int(rng.integers(0, 64)) * 16, int(rng.integers(0, 900)); d.rectangle([x, y, x + 5, y + int(rng.integers(30, 120))], fill=(106, 90, 78))
    bl = sc.texture(bl, wrap=True, key="falista")
    n, x0, x1, z0, z1 = 17, 8.5, 23.6, 9.4, 1.3; dx = (x1 - x0) / n; dz = (z0 - z1) / (n - 1); V0, V1 = 62.0, 84.0
    # tyl trybuny: sciana, zaplecze i klatki schodowe od zachodu
    G.box(sc, 4.2, 0, 0, x0, L, z0, {"s": bet, "e": bet, "n": bet, "w": bet, "t": betc})
    for y in np.arange(8, L - 10, 24.0):
        for z, k in ((0, 0), (4.6, 1)): G.box(sc, .6, y + 5 * k, z + 1.2, 4.2, y + 5 * k + 7, z + 1.6, betj); G.box(sc, .5, y + 5 * k, z + 1.6, .7, y + 5 * k + 7, z + 2.8, braz)
    # stopnie trybuny
    for i in range(n):
        z = z0 - i * dz; a = x0 + i * dx
        for y0, y1 in ((0, V0), (V1, L)):
            G.box(sc, a, y0, 0, a + dx, y1, z, {"s": bet, "e": betc, "n": bet, "t": bet})
            for k in range(int(round((y1 - y0) / 10.3))):
                w = (y1 - y0) / round((y1 - y0) / 10.3); p, q = y0 + k * w + .9, y0 + (k + 1) * w - .9
                G.box(sc, a + .28, p, z + .36, a + .66, q, z + .44, drew if k % 2 == 0 else drew2)
                for u in np.linspace(p + .2, q - .2, 5): G.box(sc, a + .38, u - .06, z, a + .56, u + .06, z + .36, betc)
                if k: G.box(sc, a, y0 + k * w - .7, z, a + dx * .5, y0 + k * w + .7, z + dz * .5, betj)        # przejscia
    # loza honorowa: szerokie tarasy z piaskowca
    for i, (a, b, z) in enumerate(((x0, 12.6, 8.0), (12.6, 16.6, 5.8), (16.6, 20.6, 3.6), (20.6, 25.0, 1.6))):
        G.box(sc, a, V0, 0, b, V1, z, {"s": kam, "e": kam, "n": kam, "t": betj}, tile=3.0)
        G.box(sc, b - .45, V0, z, b, V1, z + .9, {"s": kam, "e": kam, "n": kam, "w": kam, "t": betj}, tile=3.0)
        if i < 3:
            for r in (1.0, 2.1):
                for y in np.arange(V0 + 1.5, V1 - 1.4, 1.0):
                    if abs(y - (V0 + V1) / 2) > 1.6: G.box(sc, a + r, y, z + .4, a + r + .5, y + .7, z + .5, drew)
    for y in (V0, V1): G.box(sc, x0, y - .25, 0, 25.0, y + .25, 3.2, kam, tile=3.0)
    # murek i przejscie przed pierwszym rzedem
    for y0, y1 in ((0, V0), (V1, L)):
        G.box(sc, x1, y0, 0, 25.2, y1, .7, {"s": bet, "e": betc, "n": bet, "t": betj}); G.box(sc, 25.0, y0, .7, 25.2, y1, .8, betj)
        for z in (1.2, 1.7): G.box(sc, 25.05, y0, z, 25.13, y1, z + .08, S(58, 112, 84))
        for y in np.arange(y0, y1 + .1, 3.0): G.box(sc, 25.02, y, .7, 25.16, y + .12, 1.8, S(58, 112, 84))
    # dachy: cztery plaszczyzny wedlug obrysow z planu, blacha falista z zoltym okapem, ciemne slupy i dzwigary
    for y0, y1, xa, xb, h in ((-.6, 36.4, 2.6, 17.8, 13.0), (37, 96.4, 3.4, 18.8, 13.5), (97, 125.4, 3.8, 19.0, 13.0), (126, 144.8, 3.6, 18.6, 12.5)):
        up = .9
        G.poly(sc, [(xa, y0, h), (xb, y0, h + up), (xb, y1, h + up), (xa, y1, h)], bl, (0, 1, 0), (1, 0, 0), 30.0, hint=(0, 0, 1))
        G.box(sc, xb - .1, y0, h + up - .75, xb + .1, y1, h + up + .06, okap)
        for y in (y0, y1): G.poly(sc, [(xa, y, h - .7), (xb, y, h + up - .75), (xb, y, h + up + .05), (xa, y, h + .05)], okap, (1, 0, 0), (0, 0, 1), 2.0, flags=F_DOUBLE, hint=(0, 1, 0))
        m = max(3, int(round((y1 - y0) / 7.5)))
        for y in np.linspace(y0 + 2, min(y1 - 2, L - 3.2), m):
            G.box(sc, 7.9, y - .22, 0, 8.4, y + .22, h, slup)
            G.poly(sc, [(8, y, h - 2.2), (xb - .3, y, h + up - 1.1), (xb - .3, y, h + up - .7), (8, y, h - .2)], slup, (1, 0, 0), (0, 0, 1), 2.0, flags=F_DOUBLE, hint=(0, 1, 0))
        for k in range(int((y1 - y0) / 11)):                     # lampy pod dachem
            y = y0 + 5.5 + k * 11; G.box(sc, 15.8, y, h + .1, 16.3, y + 1.6, h + .25, S(255, 232, 170), flags=F_EMISSIVE)
    # na dachu: nazwa klubu z osobnych liter i tablica sponsora (marka Kormoran weszla na rynek w 1994)
    rama = S(70, 74, 80)
    def stelaz(y0, y1, x, z, h):                                  # slupki, zastrzaly i dwie belki za literami
        for y in np.linspace(y0, y1, max(3, int((y1 - y0) / 4.5))):
            G.box(sc, x - .5, y - .09, z - .5, x - .32, y + .09, z + h, rama)
            G.poly(sc, [(x - 3.2, y - .07, z - .35), (x - 3.0, y - .07, z - .35), (x - .4, y - .07, z + h * .8), (x - .6, y - .07, z + h * .8)], rama, (1, 0, 0), (0, 0, 1), 2.0, flags=F_DOUBLE, hint=(0, 1, 0))
        for k in (.12, .8): G.box(sc, x - .34, y0, z + h * k, x - .2, y1, z + h * k + .2, rama)
    litery(sc, maska_napisu("STOMIL OLSZTYN"), 85.0, 38.6, 17.3, 15.0, 6.6, S(160, 164, 170), S(44, 84, 150)); stelaz(39, 85, 17.3, 14.3, 7.2)
    hb = herb.herb(); m = np.asarray(hb.getchannel("A").resize((150, 150))) > 127; tl = Image.new("RGB", hb.size, (226, 196, 52)); tl.paste(hb, (0, 0), hb); tl = tl.point(lambda v: int(v * .5))
    litery(sc, m, 96.2, 86.6, 17.3, 14.7, 13.6, sc.texture(tl), S(150, 128, 40), .3); stelaz(88.4, 94.4, 17.3, 14.3, 10.5)
    im = herb.kormoran().point(lambda v: int(v * .74))
    G.box(sc, 17.0, 99.2, 14.9, 17.25, 123.4, 21.6, rama); G.wall(sc, (17.3, 99.4), (17.3, 123.2), 15.1, 21.4, sc.texture(im), flags=F_EMISSIVE); stelaz(99.8, 122.8, 17.3, 13.9, 7.2)
    # szczyt poludniowy: sciana swietlicy klubowej (w latach 90. Muzeum Sportu) i schody na trybune
    im = T.concrete_panels(int(15 * PPM), int(5.2 * PPM), rng, color=(166, 162, 152)); d = ImageDraw.Draw(im); H = im.size[1]
    for x in (1.0, 3.4, 5.8): d.rectangle([x * PPM, H - 2.9 * PPM, (x + 1.9) * PPM, H - 1.1 * PPM], fill=(252, 216, 140) if x != 3.4 else (46, 54, 70), outline=(92, 62, 42), width=6); d.line([(x + .95) * PPM, H - 2.9 * PPM, (x + .95) * PPM, H - 1.1 * PPM], fill=(92, 62, 42), width=5)
    d.rectangle([8.4 * PPM, H - 2.5 * PPM, 10.2 * PPM, H], fill=(96, 60, 40), outline=(60, 40, 30), width=6); d.rectangle([8.65 * PPM, H - 2.2 * PPM, 9.95 * PPM, H - 1.1 * PPM], fill=(250, 214, 142))
    T.sign(d, (1.0 * PPM, H - 4.3 * PPM, 10.2 * PPM, H - 3.3 * PPM), "MUZEUM SPORTU", (36, 62, 96), (236, 232, 218), rng)
    G.wall(sc, (17.0, L + .05), (4.2, L + .05), 0, 5.2, sc.texture(im.crop((0, 0, int(12.8 * PPM), H))))
    for i in range(12):                                          # bieg na podest i na gore
        G.box(sc, 4.4 + i * .62, L + .3, 0, 5.02 + i * .62, L + 2.9, 6.4 - i * .5, {"s": betc, "e": betj, "n": bet, "t": betj}) if i > 5 else None
    G.box(sc, 2.2, L + .3, 2.9, 8.2, L + 2.9, 3.3, betj); G.box(sc, 2.2, L + 2.75, 3.3, 8.2, L + 2.95, 4.3, braz); G.box(sc, 2.2, L + 2.6, 0, 2.6, L + 2.9, 2.9, slup); G.box(sc, 7.7, L + 2.6, 0, 8.1, L + 2.9, 2.9, slup)
    G.poly(sc, [(8.1, L + 2.95, 3.2), (12.0, L + 2.95, .2), (12.0, L + 2.95, 1.25), (8.1, L + 2.95, 4.3)], braz, (1, 0, 0), (0, 0, 1), 2.0, flags=F_DOUBLE, hint=(0, 1, 0))
    return {"tiles": [8, 46]}


def ob_kasa(sc):            # kasy biletowe przy wejsciu glownym
    rng = np.random.default_rng(79); X1, Y1, h = 9.2, 5.0, 3.5
    im = T.plaster_wall(int(X1 * PPM), int(h * PPM), rng, (176, 158, 116)); d = ImageDraw.Draw(im); H = im.size[1]
    d.rectangle([0, H - int(.6 * PPM), im.size[0], H], fill=(96, 92, 86))
    for x in (.9, 3.4, 5.9): d.rectangle([x * PPM, H - 2.1 * PPM, (x + 1.5) * PPM, H - 1.1 * PPM], fill=(255, 220, 146), outline=(56, 96, 74), width=7); d.line([(x + .5) * PPM, H - 2.1 * PPM, (x + .5) * PPM, H - 1.1 * PPM], fill=(56, 96, 74), width=4); d.line([(x + 1) * PPM, H - 2.1 * PPM, (x + 1) * PPM, H - 1.1 * PPM], fill=(56, 96, 74), width=4); d.rectangle([(x - .1) * PPM, H - 1.1 * PPM, (x + 1.6) * PPM, H - .98 * PPM], fill=(128, 126, 120))
    T.sign(d, (2.9 * PPM, H - 3.25 * PPM, 6.3 * PPM, H - 2.4 * PPM), "KASY", (40, 74, 58), (238, 232, 212), rng)
    pl = sc.texture(T.plaster_wall(int(Y1 * PPM), int(h * PPM), rng, (168, 150, 110)))
    G.box(sc, .2, .6, 0, .2 + X1, .6 + Y1, h, {"s": sc.texture(im), "e": pl, "n": pl, "w": pl, "t": B.solid(sc, (80, 80, 82))})
    G.box(sc, 0, .4, h, X1 + .5, Y1 + 1.3, h + .28, {"s": B.solid(sc, (196, 152, 56)), "e": B.solid(sc, (186, 142, 52)), "n": pl, "w": pl, "t": B.solid(sc, (92, 92, 94))})
    return {"tiles": [3, 2]}


# ---- dworzec: perony, pociagi, autobusy, stoiska
_TOR = (.7675, -.6411)                                   # kierunek torow na planie (40 st. do siatki)
def skos(sc, cx, cy):                                    # x = wzdluz torow, y = w strone widza
    a, b = _TOR; f = lambda p: (cx + p[0] * a - p[1] * b, cy + p[0] * b + p[1] * a, p[2]); g = lambda n: (n[0] * a - n[1] * b, n[0] * b + n[1] * a, n[2])
    sc.V = [[f(p) for p in q] for q in sc.V]; sc.HINT = [g(n) if n is not None else None for n in sc.HINT]


def _swiatlo(sc, c=(255, 232, 176)): return sc.texture(Image.new("RGB", (8, 8), c), key=f"sw{c}")


def _scianka(sc, L, H, tlo, rys):                         # prostokatna tekstura, rys(d, X, Y) w metrach od lewego dolnego rogu
    im = Image.new("RGB", (int(L * PPM), int(H * PPM)), tlo); d = ImageDraw.Draw(im)
    def q(a, b, c, e, f, **k): d.rectangle([a * PPM, (H - e) * PPM, c * PPM, (H - b) * PPM], fill=f, **k)
    rys(d, q); return sc.texture(im)


def ob_peronw(v):           # 21 m peronu wyspowego z wiata: v 0 lawki, 1 zejscie do tunelu, 2 kiosk, 3 sam peron bez wiaty
    def f(sc):
        rng = np.random.default_rng(80 + v); L = 10.45; H = .85
        pl = T.weather(Image.new("RGB", (256, 256), (116, 113, 106)), rng, dirt=.3); d = ImageDraw.Draw(pl)
        for k in range(0, 256, 32): d.line([k, 0, k, 256], fill=(88, 86, 81), width=2); d.line([0, k, 256, k], fill=(88, 86, 81), width=2)
        pl = sc.texture(pl, wrap=True, key="peron"); be = sc.texture(T.weather(Image.new("RGB", (160, 160), (126, 122, 114)), rng, dirt=.4), wrap=True, key="beton-p"); st = B.solid(sc, (74, 84, 88)); bi = B.solid(sc, (196, 192, 178)); dk = B.solid(sc, (116, 82, 52))
        G.box(sc, -L, -2.9, 0, L, 2.9, H, {"s": be, "e": be, "n": be, "w": be, "t": pl}, tile=4)
        for y in (-2.5, 2.3): G.box(sc, -L, y, H, L, y + .2, H + .02, bi)
        if v == 3:
            for x in (-6, 5): G.box(sc, x - .07, -.07, H, x + .07, .07, 6, st); G.box(sc, x - .5, -.2, 5.9, x + .5, .2, 6.1, _swiatlo(sc))
            G.box(sc, -2, -.3, H + .4, 0, .3, H + .5, dk); skos(sc, 8, 8); return {"tiles": [5, 5]}
        for x in (-7, 0, 7): G.box(sc, x - .18, -.18, H, x + .18, .18, 4.5, st)
        zw = 4.3; zk = 5.0; G.box(sc, -L, -.35, zw - .25, L, .35, zw, st)
        bl = sc.texture(T.weather(Image.new("RGB", (160, 160), (104, 104, 102)), rng, dirt=.35), wrap=True, key="papa")
        for s in (-1, 1): G.poly(sc, [(-L, 0, zw), (L, 0, zw), (L, s * 2.75, zk), (-L, s * 2.75, zk)], bl, (1, 0, 0), (0, 1, 0), 4, origin=(0, 0, 0), hint=(0, 0, 1)); G.poly(sc, [(-L, 0, zw - .12), (L, 0, zw - .12), (L, s * 2.75, zk - .2), (-L, s * 2.75, zk - .2)], st, (1, 0, 0), (0, 1, 0), 4, hint=(0, 0, -1))
        def okap(d, q):
            q(0, 0, 2 * L, .06, (60, 64, 66))
            if v == 0: q(6.2, 0, 14.7, .62, (28, 44, 84)); T.sign(d, (6.2 * PPM, 0, 14.7 * PPM, .62 * PPM), "OLSZTYN GŁÓWNY", (28, 44, 84), (238, 238, 228), rng)
        G.box(sc, -L, 2.75, zk - .5, L, 2.83, zk + .12, {"s": _scianka(sc, 2 * L, .62, (150, 148, 140), okap), "e": bi, "n": bi, "w": bi, "t": bi})
        for x in np.arange(-8.5, 9, 3.4): G.box(sc, x - .8, 1.7, zk - .5, x + .8, 1.9, zk - .42, _swiatlo(sc))
        for x in ((-4, 3.4) if v == 0 else (-8.6,)): G.box(sc, x - 1, 1.2, H + .42, x + 1, 1.7, H + .5, dk); G.box(sc, x - .8, 1.35, H, x - .7, 1.55, H + .42, st); G.box(sc, x + .7, 1.35, H, x + .8, 1.55, H + .42, st)
        if v == 1:                                              # schody do tunelu w balustradzie
            ci = B.solid(sc, (22, 22, 26)); G.box(sc, -5, .6, H, 4, 2.1, H + .03, ci)
            for k in range(7): G.box(sc, 4 - .36 * (k + 1), .7, H + .03, 4 - .36 * k, 2.0, H + .05, B.solid(sc, (118 - 13 * k,) * 3))
            for y in (.55, 2.1): G.box(sc, -5, y, H, 4, y + .1, H + 1.0, be)
            G.box(sc, -5.1, .55, H, -5, 2.2, H + 1.0, be)
        if v == 2: G.box(sc, -3, .3, H, 2, 2.1, H + 2.6, {"s": _scianka(sc, 5, 2.6, (64, 88, 112), lambda d, q: (q(.4, .9, 4.6, 2.0, (255, 222, 150)), [q(x, .9, x + .06, 2.0, (50, 56, 60)) for x in (1.8, 3.2)], [q(.5 + .3 * k, .95, .7 + .3 * k, 1.3 + .1 * (k % 3), ((170, 50, 40), (50, 90, 150), (210, 170, 60))[k % 3]) for k in range(13)], T.sign(d, (.4 * PPM, .08 * PPM, 4.6 * PPM, .5 * PPM), "PRASA NAPOJE", (190, 40, 34), (250, 244, 226), rng))), "e": st, "n": st, "w": st, "t": bl})
        skos(sc, 8, 8); return {"tiles": [5, 5]}
    return f


def ob_wagon(rodz):         # en57a/b/c = jednostka podmiejska, eu07, wagon
    def f(sc):
        rng = np.random.default_rng(hash(rodz) % 1000 if 0 else sum(map(ord, rodz))); en = rodz.startswith("en57"); eu = rodz == "eu07"; L = 10.35 if en else 7.95 if eu else 12.1
        dol, gora, dach = ((34, 62, 118), (206, 166, 62), (112, 114, 112)) if en else ((30, 66, 42), (122, 152, 104), (96, 98, 96)) if eu else ((62, 72, 44), (62, 72, 44), (92, 92, 88)); z0, z1 = 1.05, 3.75; h = z1 - z0; lit = (255, 226, 156)
        def bok(d, q):
            q(0, 0, 2 * L, .95, dol); q(0, .95, 2 * L, h, gora)
            if not eu: q(0, .12, 2 * L, .18, tuple(int(c * .7) for c in dol))
            if eu:
                for x in (2.6, 5.2, 7.9, 10.6, 13.2): q(x - .55, 1.3, x + .55, 2.0, (38, 44, 48)); [q(x - .55, 1.3 + .1 * k, x + .55, 1.34 + .1 * k, (84, 98, 80)) for k in range(7)]
                for x in (1.1, 14.8): q(x - .35, 1.2, x + .35, 2.1, (255, 230, 170) if x < 2 else (40, 50, 58))
                T.sign(d, (6.6 * PPM, (h - .75) * PPM, 9.3 * PPM, (h - .3) * PPM), "EU07-212", dol, (226, 220, 196), rng); return
            drz = (5.2, 15.4) if en else (1.1, 23.1)
            for x in drz:
                w = .68 if en else .42; q(x - w, .05, x + w, 2.25, tuple(int(c * .86) for c in gora), outline=(40, 42, 44), width=3); q(x - w + .14, 1.15, x - .07, 2.05, lit); q(x + .07, 1.15, x + w - .14, 2.05, lit)
            x = 1.3 if en else 2.6
            while x < 2 * L - (1.2 if en else 2.4):
                if all(abs(x - a) > 1.3 for a in drz): q(x - .52, 1.1, x + .52, 2.0, lit if rng.random() < .82 else (54, 62, 70), outline=(150, 146, 132), width=3); q(x - .52, 1.72, x + .52, 1.76, (120, 110, 88))
                x += 1.42 if en else 1.9
        def czolo(d, q):
            q(0, 0, 2.9, .95, dol); q(0, .95, 2.9, h, gora); q(0, .5, 2.9, .9, (206, 66, 44) if eu else (216, 176, 70))
            for a, b in ((.2, 1.3), (1.6, 2.7)): q(a, 1.45, b, 2.25, (46, 56, 66))
            for a in (.45, 2.45): d.ellipse([(a - .17) * PPM, (h - .87) * PPM, (a + .17) * PPM, (h - .53) * PPM], fill=(255, 244, 206))
        s = _scianka(sc, 2 * L, h, gora, bok); e = _scianka(sc, 2.9, h, gora, czolo) if rodz in ("en57c", "eu07") else B.solid(sc, tuple(int(c * .6) for c in dol)); dk = B.solid(sc, (34, 32, 31)); dt = sc.texture(T.weather(Image.new("RGB", (160, 160), dach), rng, dirt=.35), wrap=True, key="dach-w")
        G.box(sc, -L, -1.45, z0, L, 1.45, z1, {"s": s, "e": e, "n": dk, "w": dk, "t": dt})
        for a, z in ((1.25, .2), (.85, .36)): G.box(sc, -L + .15, -a, z1, L - .15, a, z1 + z, dt, tile=4)
        G.box(sc, -L + 1, -1.1, .55, L - 1, 1.1, z0, dk); rd = B.solid(sc, (74, 66, 60))
        for c in ((-L + 3, L - 3) if not eu else (-4, 4)):
            G.box(sc, c - 1.9, -1.2, .35, c + 1.9, 1.25, .95, dk)
            for w in (-1.2, 1.2):
                for k in range(10):
                    a, b = np.pi * 2 * k / 10, np.pi * 2 * (k + 1) / 10; G.poly(sc, [(c + w, 1.32, .5), (c + w + .48 * np.cos(a), 1.32, .5 + .48 * np.sin(a)), (c + w + .48 * np.cos(b), 1.32, .5 + .48 * np.sin(b))], rd, (1, 0, 0), (0, 0, 1), 1, hint=(0, 1, 0))
        if rodz in ("en57b", "eu07"):
            for c in ((0,) if not eu else (-5, 5)):
                G.box(sc, c - .9, -.8, z1 + .4, c + .9, .8, z1 + .5, B.solid(sc, (150, 60, 44)))
                for y in (-.7, .7): G.box(sc, c - .05, y - .03, z1 + .5, c + .05, y + .03, z1 + 1.7, rd)
                G.box(sc, c - .12, -.95, z1 + 1.7, c + .12, .95, z1 + 1.78, rd)
        elif not en or 1:
            for c in np.arange(-L + 2.5, L - 2, 3.6): G.box(sc, c - .25, -.25, z1 + .36, c + .25, .25, z1 + .55, rd)
        skos(sc, 8, 8); return {"tiles": [5, 5]}
    return f


def ob_autobus(v):          # Autosan H9 PKS (0, 1) dziobem na zachod, miejski Ikarus 260 (2) dziobem na wschod; bok do widza
    def f(sc):
        rng = np.random.default_rng(90 + v); L = 10.6 if v < 2 else 11.0; z0, z1 = .42, 3.05; h = z1 - z0; ciem = (40, 48, 58)
        dol, gora = ((172, 52, 38), (222, 214, 190)) if v == 0 else ((40, 84, 140), (214, 212, 198)) if v == 1 else ((190, 58, 34), (214, 176, 84))
        def bok(d, q):
            q(0, 0, L, 1.05, dol); q(0, 1.05, L, h, gora); q(0, .98, L, 1.08, (226, 220, 204))
            for k in range(7): a = (1.5 if v < 2 else .5) + k * 1.28; q(a, 1.2, a + 1.16, 2.1, (255, 228, 160) if v == 2 or rng.random() < .25 else ciem)
            if v < 2: q(.25, 1.15, 1.3, 2.1, ciem)
            else:
                for a in (.9, 5.0, 9.4): q(a, .1, a + 1.2, 2.15, ciem, outline=(200, 190, 160), width=3); q(a + .57, .1, a + .63, 2.15, (200, 190, 160))
            T.sign(d, (5.0 * PPM, (h - .85) * PPM, 8.4 * PPM, (h - .28) * PPM), "PKS OLSZTYN" if v < 2 else "MPK OLSZTYN", dol, (244, 238, 220), rng)
        dk = B.solid(sc, (30, 29, 29)); da = sc.texture(T.weather(Image.new("RGB", (160, 160), tuple(int(c * .8) for c in gora)), rng, dirt=.3), wrap=True); X = L / 2
        G.box(sc, -X, -1.25, z0, X, 1.25, z1, {"s": _scianka(sc, L, h, gora, bok), "e": B.solid(sc, dol), "n": dk, "w": B.solid(sc, gora), "t": da}); G.box(sc, -X + .2, -1.05, z1, X - .2, 1.05, z1 + .12, da, tile=4); G.box(sc, -X + .3, -1.15, .15, X - .3, 1.15, z0, dk)
        for x in ((-X + 2.2, X - 2.5) if v < 2 else (-X + 2.6, X - 2.4)):
            for k in range(12):
                a, b = np.pi * 2 * k / 12, np.pi * 2 * (k + 1) / 12
                for r, c, dy in ((.5, (24, 23, 23), .02), (.24, (150, 148, 140), .04)): G.poly(sc, [(x, 1.25 + dy, .5), (x + r * np.cos(a), 1.25 + dy, .5 + r * np.sin(a)), (x + r * np.cos(b), 1.25 + dy, .5 + r * np.sin(b))], B.solid(sc, c), (1, 0, 0), (0, 0, 1), 1, hint=(0, 1, 0))
        skos(sc, 8, 8); return {"tiles": [5, 5]}
    return f


def ob_wiatapks(sc):        # jedna dluga wiata wzdluz skrzydla PKS, 11 stanowisk; tablice z numerami przodem do widza
    rng = np.random.default_rng(95); D = 31; be = sc.texture(T.weather(Image.new("RGB", (160, 160), (122, 119, 112)), rng, dirt=.35), wrap=True, key="beton-p"); st = B.solid(sc, (78, 88, 92)); pa = sc.texture(T.weather(Image.new("RGB", (160, 160), (98, 98, 97)), rng, dirt=.35), wrap=True, key="papa"); dk = B.solid(sc, (122, 86, 54)); bi = B.solid(sc, (176, 173, 162))
    G.box(sc, -3.1, -D, 0, 3.1, D, .2, be, tile=4)
    for y in np.arange(-D + 2, D, 5.8): G.box(sc, -.2, y - .18, .2, .2, y + .18, 3.5, st)
    G.box(sc, -3.2, -D, 3.5, 3.2, D, 3.8, {"s": bi, "e": bi, "n": bi, "w": bi, "t": pa}, tile=4)
    for k in range(11):
        y = -D + 4.2 + 5.3 * k; n = str(k + 1)
        G.box(sc, 3.2, y, 2.95, 4.5, y + .1, 4.05, {"s": _scianka(sc, 1.3, 1.1, (238, 204, 70), lambda d, q: T.sign(d, (0, 0, 1.3 * PPM, 1.1 * PPM), n, (238, 204, 70), (24, 24, 26), rng)), "e": st, "n": st, "w": st, "t": st}); G.box(sc, 2.2, y - 2, .6, 2.7, y + .2, .68, dk)
    skos(sc, 8, 8); return {"tiles": [5, 5]}


def _dachp(sc, x0, y0, x1, y1, h, rng, n):               # plaski dach z papy: attyka, swietliki, wywietrzniki
    bt = B.solid(sc, (166, 162, 150)); pa = sc.texture(T.weather(Image.new("RGB", (200, 200), (86, 85, 84)), rng, dirt=.5), wrap=True, key="papa-d"); m = B.solid(sc, (108, 108, 106))
    for a in ((x0, y0, x1, y0 + .35), (x0, y1 - .35, x1, y1), (x0, y0, x0 + .35, y1), (x1 - .35, y0, x1, y1)): G.box(sc, a[0], a[1], h, a[2], a[3], h + .4, bt)
    for k in range(n):
        x, y = rng.uniform(x0 + 2, x1 - 3), rng.uniform(y0 + 2, y1 - 4); w = rng.choice([.5, .7, 1.3]); G.box(sc, x, y, h, x + w, y + .7, h + rng.uniform(.5, 1.3), m)
    return pa


def _pokr(sc, tx, b):
    x0, y0, x1, y1, z = b; G.poly(sc, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], tx, (1, 0, 0), (0, 1, 0), 5, hint=(0, 0, 1))


def _neon(sc, x0, x1, y, z, hh, napis):                  # litery na stelazu na dachu
    W = int((x1 - x0) * PPM); H = int(hh * PPM); im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); s = H * 1.3; f = T.font(T.FONT_B, s)
    while f.getlength(napis) > W * .98: s -= 1; f = T.font(T.FONT_B, s)
    d.text((W / 2, H / 2), napis, font=f, fill=(186, 220, 255, 255), anchor="mm", stroke_width=int(PPM * .03), stroke_fill=(92, 150, 220, 255))
    for a in np.linspace(.03, .97, 12): G.box(sc, x0 + (x1 - x0) * a - .03, y - .8, z - .5, x0 + (x1 - x0) * a + .03, y - .7, z + hh * .6, B.solid(sc, (60, 62, 66)))
    G.wall(sc, (x1, y), (x0, y), z, z + hh, sc.texture(im))


def _reklama(d, q, x0, z0, x1, z1, napis, tlo, kol, rng, H): T.sign(d, (x0 * PPM, (H - z1) * PPM, x1 * PPM, (H - z0) * PPM), napis, tlo, kol, rng, border=(60, 60, 60))


def ob_dworzec(sc):         # skrzydlo kolejowe 96,5 x 24 m z 1971 r.; wnetrze litery L po lewej, za skrzydlem PKS krotki koniec
    rng = np.random.default_rng(45); L = 96.5; h = 8.6; X = L / 2; Y = 12.0; bet = (170, 165, 152)
    def front(d, q):
        for x in np.arange(0, L, 3.1): q(x, 0, x + .05, h, (146, 141, 130))
        q(0, 0, L, .35, (120, 117, 110)); g0, g1 = 9.2, 65.2; q(g0, .35, g1, 6.9, (44, 52, 60)); x = g0
        while x < g1 - .3:
            lit = rng.random() < .8; c = (232, 180, 104) if lit else (70, 84, 96); q(x + .1, 3.15, x + 1.3, 6.75, c); q(x + .1, 4.9, x + 1.3, 5.0, (120, 124, 124))
            q(x + .1, .4, x + 1.3, 2.95, (126, 134, 138) if rng.random() < .68 else (232, 180, 104)); q(x + .1, 1.6, x + 1.3, 1.66, (92, 98, 102)); x += 1.4
        for c in (28.3, 51.2): q(c - 3.6, .35, c + 3.6, 2.95, (255, 230, 168)); [q(c - 3.6 + 1.2 * k, .35, c - 3.52 + 1.2 * k, 2.95, (70, 76, 80)) for k in range(7)]; q(c - 3.6, 2.5, c + 3.6, 2.58, (70, 76, 80))
        for a, z, b, w, n, t_, k in ((1.2, 3.2, 8.2, 6.2, "KANTOR", (226, 186, 52), (150, 24, 20)), (12.2, 1.1, 18.4, 2.7, "PRASA TYTOŃ", (38, 78, 140), (244, 240, 226)), (34.4, 1.0, 41.4, 2.7, "BAR CZYNNY 24H", (176, 44, 34), (250, 240, 214)), (57.0, 1.1, 63.6, 2.7, "KSERO FOTO", (44, 110, 74), (244, 240, 226)), (36, 4.6, 46, 6.4, "HURTOWNIA DYWANÓW", (232, 226, 208), (30, 70, 130)), (14, 4.6, 22, 6.4, "VIDEO KASETY", (46, 40, 92), (244, 206, 70))): _reklama(d, q, a, z, b, w, n, t_, k, rng, h)
        for z in (1.0, 4.6): [q(87.2 + 1.5 * k, z, 88.5 + 1.5 * k, z + 1.9, (255, 220, 150) if rng.random() < .5 else (50, 60, 72), outline=(190, 188, 176), width=3) for k in range(6)]
        d.ellipse([22.2 * PPM, .25 * PPM, 23.6 * PPM, 1.65 * PPM], fill=(255, 250, 226), outline=(40, 42, 46), width=5); d.line([22.9 * PPM, .95 * PPM, 22.9 * PPM, .45 * PPM], fill=(20, 20, 20), width=4); d.line([22.9 * PPM, .95 * PPM, 23.2 * PPM, 1.1 * PPM], fill=(20, 20, 20), width=4)
    bk = B.solid(sc, bet); pa = _dachp(sc, -X, -Y, X, Y, h, rng, 34); wy = B.solid(sc, (186, 181, 168)); st = B.solid(sc, (84, 90, 92))
    G.box(sc, -X, -Y, 0, X, Y, h, {"s": _scianka(sc, L, h, bet, front), "e": bk, "n": bk, "w": bk, "t": None}); _pokr(sc, pa, (-X, -Y, X, Y, h))
    for k in range(9): G.box(sc, -36 + 7 * k, -2, h, -32 + 7 * k, 2, h + .55, {"s": bk, "e": bk, "n": bk, "w": bk, "t": B.solid(sc, (150, 146, 118))})
    for c in (28.3 - X, 51.2 - X):                            # skrzydlate zadaszenia wejsc
        o = [(c - 5, Y, 3.1), (c + 5, Y, 3.1), (c + 5, Y + 7, 4.5), (c - 5, Y + 7, 4.5)]; G.poly(sc, [(a, b, z + .35) for a, b, z in o], wy, (1, 0, 0), (0, 1, 0), 4, hint=(0, -.2, 1)); G.poly(sc, o, st, (1, 0, 0), (0, 1, 0), 4, hint=(0, .2, -1))
        G.poly(sc, [(c - 5, Y + 7, 4.5), (c + 5, Y + 7, 4.5), (c + 5, Y + 7, 4.85), (c - 5, Y + 7, 4.85)], wy, (1, 0, 0), (0, 0, 1), 4, hint=(0, 1, 0)); G.poly(sc, [(c + 5, Y, 3.1), (c + 5, Y + 7, 4.5), (c + 5, Y + 7, 4.85), (c + 5, Y, 3.45)], wy, (0, 1, 0), (0, 0, 1), 4, hint=(1, 0, 0))
        for x in (-2.6, 2.6): G.box(sc, c + x - .25, Y + 3.6, 0, c + x + .25, Y + 4.1, 3.9, bk)
    _neon(sc, -36, -4, Y - .8, h + .7, 2.3, "DWORZEC KOLEJOWY")
    skos(sc, 8, 8); return {"tiles": [5, 5]}


def ob_pks(sc):             # skrzydlo autobusowe 59,5 x 21,4 m, prostopadle do kolejowego; do widza szczyt z pasami okien
    rng = np.random.default_rng(46); X = 10.7; Y = 29.75; h = 8.6; bet = (170, 165, 152)
    def szczyt(d, q):
        for x in np.arange(0, 2 * X, 3.05): q(x, 0, x + .05, h, (146, 141, 130))
        q(0, 0, 2 * X, .35, (120, 117, 110))
        for s in range(3):
            for z in (1.0, 4.6):
                for k in range(4): a = 1.1 + 6.6 * s + 1.5 * k; q(a, z, a + 1.38, z + 2.1, (255, 222, 152) if rng.random() < .68 else (52, 62, 74), outline=(190, 188, 176), width=3); q(a, z + 1.35, a + 1.38, z + 1.42, (190, 188, 176))
        _reklama(d, q, 7.9, .9, 13.3, 3.2, "OPONY", (28, 44, 96), (246, 206, 60), rng, h); _reklama(d, q, 1.2, 3.35, 9.4, 4.4, "WCZASY NAD MORZEM", (236, 232, 214), (30, 100, 150), rng, h); _reklama(d, q, 14.4, 3.35, 20.2, 4.4, "BIURO PODRÓŻY", (190, 52, 36), (250, 240, 214), rng, h)
    def bok(d, q):
        for z in (1.0, 4.6):
            for k in range(36): a = 1 + 1.6 * k; q(a, z, a + 1.45, z + 2.1, (255, 222, 152) if rng.random() < .75 else (52, 62, 74))
    bk = B.solid(sc, bet); pa = _dachp(sc, -X, -Y, X, Y, h, rng, 20)
    G.box(sc, -X, -Y, 0, X, Y, h, {"s": _scianka(sc, 2 * X, h, bet, szczyt), "e": _scianka(sc, 2 * Y, h, bet, bok), "n": bk, "w": bk, "t": None}); _pokr(sc, pa, (-X, -Y, X, Y, h))
    for k in range(6): G.box(sc, -3, -24 + 8 * k, h, 3, -20.5 + 8 * k, h + .55, {"s": bk, "e": bk, "n": bk, "w": bk, "t": B.solid(sc, (150, 146, 118))})
    _neon(sc, -X + .3, X - .3, Y - .8, h + .7, 1.7, "DWORZEC AUTOBUSOWY")
    skos(sc, 8, 8); return {"tiles": [5, 5]}


def ob_biurowiec(sc):       # wiezowiec PKP z 1973 r., 36,5 m, pasy okien i betonu plukanego, lacznik do skrzydla PKS na wysokosci pietra
    rng = np.random.default_rng(47); X = 4.6; Y = 10.8; H = 36.5; z0 = 4.3; bet = (186, 182, 170)
    def el(W):
        def r(d, q):
            for f in range(11):
                z = .95 + 2.9 * f; q(0, z - .1, W, z + 1.65, (58, 64, 70)); n = int(W / 1.45)
                for k in range(n): a = .35 + k * (W - .7) / n; q(a, z, a + (W - .7) / n - .12, z + 1.5, (255, 220, 146) if rng.random() < .2 else (66, 80, 96)); q(a, z + 1.0, a + (W - .7) / n - .12, z + 1.06, (186, 184, 174))
            for x in np.arange(0, W, 2.2): q(x, 0, x + .04, H - z0, (160, 156, 146))
        return _scianka(sc, W, H - z0, bet, r)
    bk = B.solid(sc, bet); dk = B.solid(sc, (62, 64, 66)); pa = _dachp(sc, -X, -Y, X, Y, H, rng, 6)
    G.box(sc, -X + 1.6, -Y + 2, 0, X - 1.6, Y - 2.2, z0, {"s": _scianka(sc, 2 * X - 3.2, z0, (96, 98, 98), lambda d, q: (q(.5, .2, 5.5, 2.8, (255, 228, 166)), [q(.5 + 1.25 * k, .2, .58 + 1.25 * k, 2.8, (60, 64, 68)) for k in range(5)])), "e": dk, "n": dk, "w": dk, "t": dk})
    for x in (-X + .4, X - .9):
        for y in np.arange(-Y + .4, Y, 5.0): G.box(sc, x, y, 0, x + .5, y + .5, z0, bk)
    G.box(sc, -X, -Y, z0, X, Y, H, {"s": el(2 * X), "e": el(2 * Y), "n": bk, "w": bk, "t": None}); _pokr(sc, pa, (-X, -Y, X, Y, H))
    G.box(sc, -2, -4, H, 2.4, 3, H + 2.6, bk); G.box(sc, -.06, 4, H, .06, 4.12, H + 6, dk)
    G.box(sc, X, -5.4, z0, X + 7.6, -1.2, z0 + 3.4, {"s": _scianka(sc, 7.6, 3.4, bet, lambda d, q: [q(.3 + 1.2 * k, .9, 1.35 + 1.2 * k, 2.5, (255, 220, 146) if k % 2 else (66, 80, 96)) for k in range(6)]), "e": bk, "n": bk, "w": bk, "t": None}); _pokr(sc, pa, (X, -5.4, X + 7.6, -1.2, z0 + 3.4))
    skos(sc, 8, 8); return {"tiles": [5, 5]}


def ob_przyst(sc):          # wiata przystanku miejskiego pod dworcem
    rng = np.random.default_rng(49); st = B.solid(sc, (62, 92, 76)); be = B.solid(sc, (120, 117, 110)); dk = B.solid(sc, (128, 88, 52)); da = sc.texture(T.weather(Image.new("RGB", (160, 160), (70, 104, 84)), rng, dirt=.4), wrap=True)
    G.box(sc, -2.9, -.9, 0, 2.9, .9, .12, be); G.box(sc, -2.6, -.75, .4, 2.6, -.68, 2.2, {"s": _scianka(sc, 5.2, 1.8, (92, 108, 112), lambda d, q: [q(1.3 * k, 0, 1.3 * k + .08, 1.8, (62, 92, 76)) for k in range(4)] + [q(.3, .5, 1.0, 1.5, (232, 226, 206))]), "e": st, "n": st, "w": st, "t": st})
    for x in (-2.7, 2.6): G.box(sc, x, -.75, 0, x + .1, -.65, 2.4, st); G.box(sc, x, .6, 0, x + .1, .7, 2.4, st)
    G.box(sc, -1.9, -.55, .48, 1.4, -.1, .56, dk); G.box(sc, -2.95, -1, 2.4, 2.95, .95, 2.52, {"s": st, "e": st, "n": st, "w": st, "t": da}, tile=3)
    G.box(sc, -2.1, .95, 2.2, 2.1, 1.0, 2.75, {"s": _scianka(sc, 4.2, .55, (240, 206, 70), lambda d, q: T.sign(d, (0, 0, 4.2 * PPM, .55 * PPM), "DWORZEC GŁÓWNY", (240, 206, 70), (24, 24, 24), rng)), "e": st, "n": st, "w": st, "t": st}); skos(sc, 8, 8); return {"tiles": [5, 5]}


def ob_taxi(sc):            # slupek postoju
    rng = np.random.default_rng(48); st = B.solid(sc, (70, 74, 78)); G.box(sc, -.06, -.06, 0, .06, .06, 3, st)
    G.box(sc, -.8, -.1, 2.9, .8, .1, 3.7, {"s": _scianka(sc, 1.6, .8, (255, 214, 90), lambda d, q: T.sign(d, (0, 0, 1.6 * PPM, .8 * PPM), "TAXI", (255, 214, 90), (24, 22, 20), rng)), "e": st, "n": st, "w": st, "t": st}); skos(sc, 8, 8); return {"tiles": [5, 5]}


def ob_stoisko(v):          # dworcowe budki: przyczepa z zapiekankami, blaszaki i rzad lozek-szczek
    def f(sc):
        rng = np.random.default_rng(100 + v); sw = (255, 226, 156); st = B.solid(sc, (96, 100, 102))
        if v == 4:                                                # szczeki
            for k in range(5):
                x = .25 + 3.18 * k; c = ((52, 96, 72), (150, 60, 44), (60, 82, 124), (176, 140, 60), (88, 90, 94))[k]; o = k not in (1, 4); m = B.solid(sc, c)
                tow = lambda d, q: [q(.2 + .27 * i, .5 + .55 * r, .42 + .27 * i, .9 + .55 * r, tuple(int(a) for a in rng.integers(70, 230, 3))) for i in range(10) for r in range(3)]
                G.box(sc, x, .5, 0, x + 2.95, 2.1, 2.3, {"s": _scianka(sc, 2.95, 2.3, sw, lambda d, q: (tow(d, q), q(0, 0, 2.95, .45, c))) if o else _scianka(sc, 2.95, 2.3, c, lambda d, q: [q(0, .2 * i, 2.95, .2 * i + .03, tuple(int(a * .7) for a in c)) for i in range(12)]), "e": m, "n": m, "w": m, "t": m})
                if o: G.poly(sc, [(x, 2.1, 2.3), (x + 2.95, 2.1, 2.3), (x + 2.95, 3.1, 2.75), (x, 3.1, 2.75)], m, (1, 0, 0), (0, 1, 0), 1, hint=(0, 0, 1)); G.box(sc, x + .1, 2.1, .6, x + 2.85, 2.8, .72, st)
            sc.V = [[(p[0] - 8, p[1] - 1.6, p[2]) for p in q] for q in sc.V]; skos(sc, 8, 8); return {"tiles": [5, 5]}
        napis, c = (("ZAPIEKANKI", (226, 218, 196)), ("HOT-DOGI FRYTKI", (200, 62, 40)), ("KASETY", (44, 76, 128)), ("KWIATY GAZETY", (54, 104, 66)))[v]; W = 4.8 if v else 4.6; X = .7; h = 2.5; z0 = .45 if v == 0 else 0
        def prz(d, q):
            q(.5, .9, W - .5, 1.95, sw); q(0, .25, W, .38, (200, 70, 44) if v == 0 else tuple(int(a * .7) for a in c)); q(0, .9 - .07, W, .9, (180, 176, 164))
            for k in range(12): q(.6 + .29 * k, .95, .8 + .29 * k, 1.2 + .12 * (k % 3), tuple(int(a) for a in rng.integers(60, 220, 3)))
            T.sign(d, (.25 * PPM, .06 * PPM, (W - .25) * PPM, .48 * PPM), napis, (196, 44, 34) if v != 1 else (244, 204, 70), (252, 244, 220) if v != 1 else (160, 30, 24), rng)
        m = sc.texture(T.weather(Image.new("RGB", (160, 160), c), rng, dirt=.3), wrap=True)
        G.box(sc, X, .5, z0, X + W, 2.5, z0 + h, {"s": _scianka(sc, W, h, c, prz), "e": m, "n": m, "w": m, "t": m}); G.box(sc, X + .4, 2.5, z0 + 2.0, X + W - .4, 3.1, z0 + 2.06, B.solid(sc, (190, 50, 38)))
        if v == 0:
            G.box(sc, X + .15, .6, z0 + h, X + W - .15, 2.4, z0 + h + .15, m); G.box(sc, X + W, 1.45, .5, X + W + 1.0, 1.6, .6, st)
            for k in range(10): a, b = np.pi * 2 * k / 10, np.pi * 2 * (k + 1) / 10; G.poly(sc, [(X + 2.3, 2.53, .35), (X + 2.3 + .35 * np.cos(a), 2.53, .35 + .35 * np.sin(a)), (X + 2.3 + .35 * np.cos(b), 2.53, .35 + .35 * np.sin(b))], B.solid(sc, (28, 27, 27)), (1, 0, 0), (0, 0, 1), 1, hint=(0, 1, 0))
        else: G.box(sc, X + W - 1, .9, h, X + W - .6, 1.3, h + .5, st)
        sc.V = [[(p[0] - 3.1, p[1] - 1.5, p[2]) for p in q] for q in sc.V]; skos(sc, 8, 8); return {"tiles": [5, 5]}
    return f


def _granit(sc, rng, c, key, fw=1.2, fh=.75):            # okladzina z ciosanych plyt: spoiny mijane, kazda plyta w innym odcieniu
    im = Image.new("RGB", (480, 480), c); d = ImageDraw.Draw(im); w, h = int(480 / round(4.8 / fw)), int(480 / round(4.8 / fh))
    for j in range(480 // h):
        for i in range(-1, 480 // w + 1):
            x = i * w + (j % 2) * w // 2; k = int(rng.integers(-13, 14)); d.rectangle([x, j * h, x + w, j * h + h], fill=tuple(v + k for v in c), outline=tuple(int(v * .6) for v in c), width=3)
    return sc.texture(T.weather(im, rng, dirt=.3), wrap=True, key=key)


def ob_szubienice(sc):      # pomnik X. Dunikowskiego z 1954 r.: dwa granitowe pylony na cokolach, miedzy nimi schody; strona z rzezbami do widza
    rng = np.random.default_rng(54); gr = (168, 166, 160); gp = _granit(sc, rng, gr, "granit-j"); gc = _granit(sc, rng, (108, 110, 113), "granit-c", 1.6, 1.2)
    js = B.solid(sc, (222, 218, 207)); rz = B.solid(sc, (196, 193, 184)); ce = B.solid(sc, (146, 144, 139)); st = sc.texture(T.weather(Image.new("RGB", (200, 200), (150, 148, 142)), rng, dirt=.35), wrap=True, key="stopien")
    pk = Image.new("RGB", (320, 320), (74, 76, 78)); d = ImageDraw.Draw(pk)
    for i in range(8):
        for j in range(8): k = int(rng.integers(-9, 10)); d.rectangle([i * 40, j * 40, i * 40 + 40, j * 40 + 40], fill=(88 + k, 86 + k, 80 + k), outline=(50, 49, 46), width=3)
    _pokr(sc, sc.texture(T.weather(pk, rng, dirt=0, streaks=False), wrap=True, key="chodnik-p"), (0, 0, 19.2, 9.6, .02))
    for i in range(6): G.box(sc, 6.0, 1.9, .25 * i, 13.2, 8.6 - .48 * i, .25 * (i + 1), st, tile=3)          # schody i podest miedzy cokolami
    for a in (5.9, 12.7): G.box(sc, a, 6.3, 0, a + .6, 8.9, .95, gc, tile=4.8)
    for x0 in (.4, 13.2): G.box(sc, x0, 1.5, 0, x0 + 5.6, 6.4, 3.0, gc, tile=4.8); G.box(sc, x0 - .08, 1.42, 3.0, x0 + 5.68, 6.48, 3.14, ce)
    z0, z1 = 3.14, 14.9
    def plask(d, q):                                       # pylon wschodni: sceny wojny i pokoju
        W, H = 3.7, z1 - z0; lin = (92, 91, 88); jas = (196, 194, 186); P = lambda x, z: (x * PPM, (H - z) * PPM)
        for z in np.arange(0, H, .75): d.line([P(0, z), P(W, z)], fill=(136, 134, 129), width=3)
        for k in range(16): z = .75 * k; [d.line([P(x, z), P(x, z + .75)], fill=(140, 138, 133), width=3) for x in ((1.2, 2.5) if k % 2 else (.6, 1.9, 3.1))]
        def pas(pts, w=7): d.line([P(x + .05, z - .05) for x, z in pts], fill=jas, width=w, joint="curve"); d.line([P(*p) for p in pts], fill=lin, width=w, joint="curve")
        pas([(.25, 1.5), (.9, 2.5), (3.4, 1.1), (3.1, .35), (1.0, .4), (.25, 1.5)], 9); pas([(1.3, 2.35), (1.6, 3.0), (2.5, 2.7), (2.5, 1.7)], 9); pas([(2.5, 2.6), (3.55, 2.9)], 10)   # czolg
        for x, z, r in ((.85, 1.45, .36), (1.5, 1.1, .32), (2.1, .9, .3), (2.65, .72, .27)): d.ellipse([*P(x - r, z + r), *P(x + r, z - r)], outline=lin, width=8); d.ellipse([*P(x - r * .4, z + r * .4), *P(x + r * .4, z - r * .4)], fill=lin)
        for k in range(5): pas([(.3, 3.6 + .28 * k), (1.7, 3.95 + .28 * k), (3.4, 3.5 + .28 * k)], 6)                          # skiby pola
        pas([(.5, 5.2), (3.2, 5.5)], 9); pas([(.5, 5.2), (.35, 5.7), (.9, 5.55)], 7); pas([(.6, 6.1), (3.3, 6.1)], 8)             # karabiny
        for x in np.arange(.6, 3.3, .42): pas([(x, 6.5), (x + .15, 7.6)], 6)                                                    # snopy
        pas([(.5, 8.1), (1.2, 9.0), (1.9, 8.1)], 7); pas([(2.0, 8.1), (2.0, 9.5), (2.5, 9.5), (2.5, 8.1)], 7); pas([(2.8, 8.1), (2.8, 9.1), (3.2, 9.1), (3.2, 8.1)], 7); pas([(.4, 8.05), (3.4, 8.05)], 8)   # domy i kominy
    tx = _scianka(sc, 3.7, z1 - z0, gr, plask); xa = 14.15
    G.box(sc, xa, 2.7, z0, xa + 3.7, 5.4, z1 - 1.3, gp, tile=4.8); G.box(sc, xa - .12, 2.6, z1 - 1.3, xa + 3.82, 5.55, z1, gp, tile=4.8)
    G.box(sc, xa, 5.4, z0, xa + 3.7, 5.52, z1 - 1.3, {"s": tx, "e": ce, "n": None, "w": ce, "t": js})
    xb = 1.35                                              # pylon zachodni: zolnierz wykuty pod nawisem
    G.box(sc, xb, 2.5, z0, xb + 3.7, 4.2, z1 - 1.5, gp, tile=4.8); G.box(sc, xb - .12, 2.4, z1 - 1.5, xb + 3.82, 5.95, z1, gp, tile=4.8)
    G.box(sc, xb + 3.0, 4.2, z0, xb + 3.7, 4.9, z1 - 1.5, gp, tile=4.8); G.box(sc, xb + .3, 4.2, z0, xb + 3.0, 5.9, z0 + 1.0, gp, tile=4.8)
    c = xb + 1.6; z = z0 + 1.0
    def bryla(x, y, r0, r1, za, zb, t=rz, sp=1.0, n=10):     # sciety stozek o splaszczonym rzucie
        a = np.linspace(0, 2 * np.pi, n + 1)
        for i in range(n):
            u = (a[i] + a[i + 1]) / 2; p = [(x + r0 * np.cos(a[i]), y + sp * r0 * np.sin(a[i]), za), (x + r0 * np.cos(a[i + 1]), y + sp * r0 * np.sin(a[i + 1]), za), (x + r1 * np.cos(a[i + 1]), y + sp * r1 * np.sin(a[i + 1]), zb), (x + r1 * np.cos(a[i]), y + sp * r1 * np.sin(a[i]), zb)]
            G.poly(sc, p, t, (-np.sin(u), np.cos(u), 0), (0, 0, 1), 3, hint=(np.cos(u), np.sin(u), .15))
        G.poly(sc, [(x + r1 * np.cos(v), y + sp * r1 * np.sin(v), zb) for v in a[:-1]], t, (1, 0, 0), (0, 1, 0), 3, hint=(0, 0, 1))
    for s in (-1, 1): G.box(sc, c + s * .48 - .3, 4.5, z, c + s * .48 + .3, 5.6, z + .32, ce); bryla(c + s * .48, 4.85, .36, .42, z + .25, z + 1.7, ce); bryla(c + s * .45, 4.85, .44, .5, z + 1.7, z + 3.0)     # buty, nogi
    bryla(c, 4.85, 1.12, .88, z + 2.7, z + 4.2, rz, .62); bryla(c, 4.85, .92, .92, z + 4.15, z + 4.38, ce, .64); bryla(c, 4.85, .88, 1.16, z + 4.38, z + 6.3, rz, .6); bryla(c, 4.85, 1.16, .45, z + 6.3, z + 6.75, rz, .6)
    for s in (-1, 1): bryla(c + s * 1.16, 4.9, .24, .32, z + 3.2, z + 6.3, rz, 1, 8); bryla(c + s * 1.16, 4.95, .22, .22, z + 2.85, z + 3.2, js, 1, 8)
    bryla(c, 4.95, .34, .4, z + 6.7, z + 7.1, js); bryla(c, 4.95, .42, .42, z + 7.1, z + 7.75, js); bryla(c, 4.95, .62, .5, z + 7.7, z + 7.95, ce); bryla(c, 4.95, .5, .2, z + 7.95, z + 8.3, ce)
    G.box(sc, c + .95, 5.3, z + 1.1, c + 1.1, 5.45, z + 7.2, ce)   # karabin przy boku
    return {"tiles": [6, 3]}


def ob_planetarium(sc):     # Planetarium Lotow Kosmicznych (1973) i BWA: wg zdjec z lat 70. z Archiwum Panstwowego w Olsztynie; wejscie, schody i plac od zachodu, skrzydla BWA od wschodu i poludnia.
    # Modelowane frontem ku +x, na koncu odbijane do prawdziwego polozenia (x -> 54,8 - x) i podnoszone o Hb (schody przed wejsciem rysuje plan miasta)
    rng = np.random.default_rng(73); bet = (206, 203, 194); be = sc.texture(T.weather(Image.new("RGB", (200, 200), bet), rng, dirt=.4), wrap=True, key="beton-j"); dk = B.solid(sc, (46, 44, 43)); gz = B.solid(sc, (152, 149, 141))
    pa = sc.texture(T.weather(Image.new("RGB", (200, 200), (112, 111, 108)), rng, dirt=0, streaks=False), wrap=True, key="zwir-d"); blacha = B.solid(sc, (134, 136, 138)); sch = B.solid(sc, (162, 159, 151))
    im = Image.new("RGB", (300, 300), (150, 140, 122)); d = ImageDraw.Draw(im)                                              # parter z kamiennych plytek
    for j in range(12):
        for i in range(-1, 7): k = int(rng.integers(-16, 17)); d.rectangle([i * 50 + (j % 2) * 25, j * 25, i * 50 + (j % 2) * 25 + 50, j * 25 + 25], fill=(146 + k, 136 + k, 118 + k), outline=(98, 91, 79), width=2)
    ka = sc.texture(im, wrap=True, key="kamien-p")
    def zal(L):                                            # drewniane zaluzje pierwszego pietra, za nimi swiatlo
        def r(d, q):
            for x in np.arange(0, L, 1.55): q(x + .1, .2, x + 1.45, 3.1, (214, 150, 76) if rng.random() < .55 else (34, 32, 33))
            for z in np.arange(.08, 3.3, .27): q(0, z, L, z + .17, (92, 72, 58)); q(0, z + .13, L, z + .17, (140, 114, 92))
            for x in np.arange(0, L + .1, 3.1): q(x, 0, x + .07, 3.3, (60, 50, 43))
        return _scianka(sc, L, 3.3, (36, 32, 31), r)
    def pasmo(L, h, a, b, pr=.65):                          # pas okien w jasnej scianie
        def r(d, q):
            q(.5, a, L - .5, b, (226, 223, 213)); n = max(1, round((L - 1) / 1.5)); w = (L - 1) / n
            for k in range(n): x = .5 + k * w; q(x + .07, a + .07, x + w - .07, b - .07, (228, 178, 106) if rng.random() < pr else (58, 68, 80)); q(x + .07, b - .55, x + w - .07, b - .48, (226, 223, 213))
        return _scianka(sc, L, h, bet, r)
    # wzgorze: nasyp pod skrzydlami, opada na poludnie i wschod, plotek z kamienia u dolu
    zi = sc.texture(T.weather(Image.new("RGB", (256, 256), (50, 64, 36)), rng, dirt=0, streaks=False), wrap=True, key="skarpa-g"); pl = sc.texture(T.weather(Image.new("RGB", (256, 256), (136, 132, 122)), rng, dirt=0, streaks=False), wrap=True, key="plyty-d"); hz = 3.3
    Hb = 3.6; _pokr(sc, zi, (-6, 0, 54.8, 70.4, .03 - Hb)); nz = -2.7; ty = 31.0; gx, gy, dx, dy = 44.6, 63.6, 50.4, 69.6
    G.poly(sc, [(0, ty, hz), (gx, ty, hz), (gx, gy, hz), (0, gy, hz)], pl, (1, 0, 0), (0, 1, 0), 4, hint=(0, 0, 1))
    G.poly(sc, [(0, gy, hz), (gx, gy, hz), (dx, dy, nz), (0, dy, nz)], zi, (1, 0, 0), (0, 1, 0), 6, hint=(0, .4, 1)); G.poly(sc, [(gx, ty, hz), (dx, ty, nz), (dx, dy, nz), (gx, gy, hz)], zi, (0, 1, 0), (1, 0, 0), 6, hint=(.4, 0, 1))
    km = sc.texture(_kamienie(rng), wrap=True, key="mur-k"); G.box(sc, -5.6, dy, -Hb, dx + .6, dy + .6, nz + .35, km, tile=3); G.box(sc, dx, ty + 1, -Hb, dx + .6, dy + .6, nz + .35, km, tile=3); G.box(sc, -6, .6, -Hb, -5.4, dy + .6, nz + .35, km, tile=3)
    G.poly(sc, [(0, .8, hz), (0, gy, hz), (-5.4, dy, nz), (-5.4, .8, nz)], zi, (0, 1, 0), (1, 0, 0), 6, hint=(-.4, 0, 1)); G.poly(sc, [(0, gy, hz), (0, dy, nz), (-5.4, dy, nz)], zi, (1, 0, 0), (0, 1, 0), 6, hint=(0, .4, 1)); G.poly(sc, [(0, .8, hz), (19, .8, hz), (19, 33, hz), (0, 33, hz)], pl, (1, 0, 0), (0, 1, 0), 4, hint=(0, 0, 1))
    gl = [B.solid(sc, c) for c in ((158, 153, 142), (138, 133, 124), (174, 168, 155))]; kz = [B.solid(sc, c) for c in ((44, 66, 40), (54, 78, 46), (70, 84, 42), (92, 78, 38))]
    for k in range(190):                                   # glazy i krzewinki na skarpie
        if k > 120: y, t = rng.uniform(2, 68), rng.uniform(.08, .95); x = -5.4 * t
        elif k % 3: x, t = rng.uniform(1, 47), rng.uniform(.08, .95); y = gy + t * (dy - gy)
        else: y, t = rng.uniform(ty + 2, 66), rng.uniform(.08, .95); x = gx + t * (dx - gx)
        z = hz - t * (hz - nz); r = rng.uniform(.25, .6)
        if rng.random() < .5: G.pyramid(sc, x, y, z - .1, r, r * 1.0, gl[rng.integers(3)], n=6, rot=rng.uniform(0, 3))
        else: G.cylinder(sc, x, y, r * 1.15, z - .2, z + r * .8, kz[rng.integers(4)], kz[rng.integers(4)], n=7); G.pyramid(sc, x, y, z + r * .8, r * 1.15, r * .6, kz[rng.integers(4)], n=7)
    # korpus: cofniety parter z kamienia, nad nim wysunieta plyta, zaluzje i plaski dach
    X0, X1, Y0, Y1 = 19.0, 50.6, .8, 31.2; w0 = 49.7; hp, hz1, hz2, hd = 4.1, 5.4, 8.7, 9.25; yt = 22.4    # yt: koniec zaluzji, dalej taras
    def wej(d, q):                                         # od lewej = od poludnia
        L = Y1 - Y0; q(0, 0, L, .25, (104, 98, 88)); a = L - 15.6; q(a, .25, a + 7.0, 3.45, (226, 222, 210))
        for k in range(5): q(a + .1 + 1.38 * k, .3, a + 1.36 + 1.38 * k, 2.4, (226, 176, 104)); q(a + .1 + 1.38 * k, 2.52, a + 1.36 + 1.38 * k, 3.35, (232, 186, 116))
        for k in (1, 2, 3): q(a + .72 + 1.38 * k, .3, a + .76 + 1.38 * k, 2.1, (70, 66, 60))
        f = T.font(T.FONT_B, 1.0 * PPM)
        for s, x in (("BWA", a - 4.6), ("PLANETARIUM", a + 7.2)): d.text((x * PPM + 2, .95 * PPM + 4), s, font=f, fill=(60, 54, 46)); d.text((x * PPM, .95 * PPM), s, font=f, fill=(230, 196, 138))
    G.box(sc, X0, Y0 + 1, -Hb, X1, Y1 + 4, 0, ka, tile=5); G.box(sc, X1 - 1, 4.9, -Hb, 54.8, 22.0, 0, sch)
    L = Y1 - Y0; im = Image.new("RGB", (int(L * PPM), int(4.1 * PPM))); d = ImageDraw.Draw(im)
    for j in range(0, im.size[1], 25):
        for i in range(-50, im.size[0], 50): k = int(rng.integers(-16, 17)); o = (j // 25 % 2) * 25; d.rectangle([i + o, j, i + o + 50, j + 25], fill=(146 + k, 136 + k, 118 + k), outline=(98, 91, 79), width=2)
    wej(d, lambda a, b, c, e, f, **k: d.rectangle([a * PPM, (4.1 - e) * PPM, c * PPM, (4.1 - b) * PPM], fill=f, **k))
    G.box(sc, X0, Y0 + 1.5, 0, w0, Y1, hp, {"n": dk, "e": sc.texture(im), "s": ka, "w": dk, "t": None})
    G.box(sc, X0, Y0, hp, X1, Y1, hz1, be, tile=5); G.box(sc, X0 + .4, Y0 + .3, hp - .12, X1 - .3, Y1, hp, dk)
    for y in (3.5, 9, 15, 21): G.box(sc, w0 + .4, y, hp - .18, X1 - .5, y + .8, hp - .1, _swiatlo(sc))
    G.box(sc, X0, Y0 + .1, hz1, X1 - .15, yt, hz2, {"n": dk, "e": zal(yt - Y0 - .1), "s": be, "w": dk, "t": None}, )
    G.box(sc, X0, yt, hz1 - 1.0, 43.6, Y1, hz2, {"n": dk, "e": pasmo(Y1 - yt, hz2 - hz1 + 1, 1.0, 3.2, .8), "s": be, "w": dk, "t": None})     # za tarasem
    for y in (25.3, 28.2, 31.0): G.box(sc, X1 - .7, y - .1, hz1, X1 - .5, y + .1, hz2, dk)
    G.box(sc, X0 - .2, Y0 - .2, hz2, X1 + .15, Y1 + .3, hd, {"n": be, "e": be, "s": be, "w": be, "t": None}, tile=5); G.box(sc, X1 - .1, Y0 - .3, hd - .1, X1 + .25, Y1 + .4, hd + .08, dk); _pokr(sc, pa, (X0 - .2, Y0 - .2, X1 + .1, Y1 + .3, hd)); G.box(sc, X0, Y1 + .2, hd - .1, X1 + .25, Y1 + .4, hd + .08, dk)
    for x, y, w in ((21, 4, 1.2), (22, 27, 1.6), (46, 27, .9), (26, 28, .7), (47, 3, .7), (21, 20, .8)): G.box(sc, x, y, hd, x + w, y + w * .8, hd + .8, blacha)
    for i in range(9): G.box(sc, X1 - 3.2, Y1 + .1 + .42 * i, -Hb, X1 - .9, Y1 + .52 + .42 * i, 4.6 - .3 * i, sch)    # schodki z tarasu na skarpe
    G.box(sc, X1 - .9, Y1, -Hb, X1 - .7, Y1 + 4, 4.1, be, tile=5)
    # kopula 15 m z plaskich plyt na zebrach
    cx, cy, R, n, m = 35.5, 12.6, 7.9, 18, 6; zs = hd - .2
    sz = [sc.texture(T.weather(Image.new("RGB", (160, 160), c), rng, dirt=.3)) for c in ((190, 190, 186), (178, 179, 177), (200, 199, 193), (170, 171, 170))]; zb = B.solid(sc, (116, 116, 115))
    G.cylinder(sc, cx, cy, R + .25, hd, hd + 1.0, be, zb, n=n); a = np.linspace(0, 2 * np.pi, n + 1); th = np.linspace(-.02, np.pi / 2, m + 1); pk = lambda t, h, r=R: (cx + r * np.cos(h) * np.cos(t), cy + r * np.cos(h) * np.sin(t), zs + 1.0 + r * 1.06 * np.sin(h))
    for j in range(m):
        for i in range(n):
            u, w = (a[i] + a[i + 1]) / 2, (th[j] + th[j + 1]) / 2; hn = (np.cos(u) * np.cos(w), np.sin(u) * np.cos(w), np.sin(w)); q = [pk(a[i], th[j]), pk(a[i + 1], th[j]), pk(a[i + 1], th[j + 1]), pk(a[i], th[j + 1])]
            if j == m - 1: q = q[:3]
            G.poly(sc, q, sz[int(rng.integers(4))], (-np.sin(u), np.cos(u), 0), (0, 0, 1), 3, hint=hn)
            e = .016; G.poly(sc, [pk(a[i] - e / max(np.cos(th[j]), .12), th[j], R + .05), pk(a[i] + e / max(np.cos(th[j]), .12), th[j], R + .05), pk(a[i] + e / max(np.cos(th[j + 1]), .12), th[j + 1], R + .05), pk(a[i] - e / max(np.cos(th[j + 1]), .12), th[j + 1], R + .05)], zb, (1, 0, 0), (0, 0, 1), 3, hint=hn)
            if j: G.poly(sc, [pk(a[i], th[j] - .013, R + .04), pk(a[i + 1], th[j] - .013, R + .04), pk(a[i + 1], th[j] + .013, R + .04), pk(a[i], th[j] + .013, R + .04)], zb, (1, 0, 0), (0, 0, 1), 3, hint=hn)
    # parterowe skrzydla BWA dookola atrium
    def skrz(x0, y0, x1, y1, h, s=None, e=None, w=None):
        G.box(sc, x0, y0, hz, x1, y1, h, {"n": be, "e": e or be, "s": s or be, "w": w or be, "t": None}, tile=None); _pokr(sc, pa, (x0, y0, x1, y1, h))
        for b in ((x0 - .1, y0 - .1, x1 + .1, y0 + .25), (x0 - .1, y1 - .25, x1 + .1, y1 + .1), (x0 - .1, y0, x0 + .25, y1), (x1 - .25, y0, x1 + .1, y1)): G.box(sc, b[0], b[1], h, b[2], b[3], h + .35, gz)
    hs = 7.3; Hs = hs - hz; kol = [(66, 150, 70), (30, 70, 190), (28, 160, 170), (214, 120, 150), (226, 150, 50), (160, 196, 60), (70, 130, 214), (40, 50, 130)]
    def knapp(d, q):                                       # kompozycja S. Knappa: 205 emaliowanych blach w kola i polkule
        q(1.0, .25, 15.6, 3.7, (96, 99, 101)); H = Hs; sc_ = lambda c: tuple(int(v * .55) for v in c)
        for x in np.arange(1.0, 15.7, .73): q(x, .25, x + .03, 3.7, (124, 128, 128))
        for z in np.arange(.25, 3.8, .69): q(1.0, z, 15.6, z + .03, (124, 128, 128))
        for i in range(20):
            for j in range(5):
                if rng.random() < .1: continue
                r = .27; x, z = 1.0 + .73 * (i + .5), .25 + .69 * (j + .5); a_, b_, c_ = rng.permutation(len(kol))[:3]
                if rng.random() < .16 and i < 19 and j < 4: r = .64; x += .36; z += .34
                for f, c in ((1, kol[a_]), (.68, (236, 238, 226) if rng.random() < .4 else kol[b_]), (.36, kol[c_])): d.ellipse([(x - r * f) * PPM, (H - z - r * f) * PPM, (x + r * f) * PPM, (H - z + r * f) * PPM], fill=sc_(c))
    skrz(.4, ty + 1.2, 15.4, 62.4, hs, _scianka(sc, 15, Hs, bet, lambda d, q: [(q(x, 1.0, x + 2.2, 2.7, (226, 223, 213)), q(x + .1, 1.1, x + 1.05, 2.6, (228, 178, 106) if k != 1 else (58, 68, 80)), q(x + 1.15, 1.1, x + 2.1, 2.6, (228, 178, 106) if k else (58, 68, 80))) for k, x in enumerate((1.4, 6.2, 11))]), None, pasmo(61.2 - ty, Hs, 1.1, 3.0)); skrz(.4, 1.0, 18.9, ty + 1.2, hs, None, None, pasmo(ty + .2, Hs, 1.1, 3.0, .5))
    G.box(sc, 15.4, 33.5, hz, 15.55, 50.2, hs, be); G.wall(sc, (15.6, 33.5), (15.6, 50.2), hz, hs, _scianka(sc, 16.7, Hs, (112, 110, 106), knapp), flags=F_EMISSIVE)   # podswietlona reflektorem
    skrz(15.4, 51.0, 43.4, 62.4, hs, pasmo(28, Hs, 1.1, 3.0), pasmo(11.4, Hs, 1.1, 3.0)); skrz(34.0, ty + .4, 43.4, 51.0, hs, None, pasmo(20 - .4, Hs, 1.1, 3.0))
    for y in np.arange(48.4, 51, .62): G.box(sc, 15.6, y, hs + .1, 34, y + .14, hs + .32, sch)                                  # betonowa pergola
    G.cylinder(sc, 25, 41.5, 3.0, hz, hz + .06, blacha, B.solid(sc, (120, 121, 122)), n=20)
    for x, y, r in ((25, 42.3, .75), (23.4, 40.6, .45), (26.9, 40.4, .45)):   # kamienne kule
        for k in range(5): h0, h1 = np.pi * k / 5 - np.pi / 2, np.pi * (k + 1) / 5 - np.pi / 2; zz = hz + r; [G.poly(sc, [(x + r * np.cos(h) * np.cos(t), y + r * np.cos(h) * np.sin(t), zz + r * np.sin(h)) for t, h in ((u, h0), (u + .63, h0), (u + .63, h1), (u, h1))], gl[2], (1, 0, 0), (0, 0, 1), 2, hint=(np.cos(u + .3) * np.cos((h0 + h1) / 2), np.sin(u + .3) * np.cos((h0 + h1) / 2), np.sin((h0 + h1) / 2))) for u in np.arange(0, 6.28, .63)]
    for x, y, s in ((31.3, 34.6, 1.0), (18.2, 35, .6)):       # srebrny swierk i krzewy w atrium
        for k in range(5): G.pyramid(sc, x, y, hz + .6 + 1.5 * s * k, (2.1 - .36 * k) * s, 2.3 * s, B.solid(sc, [(70, 92, 92), (62, 84, 86)][k % 2]), n=9, rot=.3 * k)
    for k in range(16): x, y = (rng.uniform(17, 33), rng.uniform(33, 35.4)) if k % 2 else (rng.uniform(30.5, 33.2), rng.uniform(35, 47)); r = rng.uniform(.45, .85); G.cylinder(sc, x, y, r, hz, hz + r * .9, kz[k % 4], None, n=7); G.pyramid(sc, x, y, hz + r * .9, r, r * .7, kz[(k + 1) % 4], n=7)
    for k in range(16): x, y, q = rng.uniform(51.8, 54), rng.uniform(33, 69), rng.uniform(.4, .9); G.cylinder(sc, x, y, q, -Hb, -Hb + q * .6, kz[k % 4], None, n=7); G.pyramid(sc, x, y, -Hb + q * .6, q, q * .7, kz[(k + 1) % 4], n=7)
    _pokr(sc, _granit(sc, rng, (88, 86, 81), "plyty-c", 1.2, .6), (51, .5, 54.8, 30, .05 - Hb))
    f = lambda v: np.array([54.8 - v[0], v[1], v[2] + Hb]); sc.V = [[f(q[0]), f(q[2]), f(q[1])] for q in sc.V]; sc.UV = [[u[0], u[2], u[1]] for u in sc.UV]; sc.HINT = [(-h[0], h[1], h[2]) for h in sc.HINT]
    return {"tiles": [19, 22]}


def ob_murp(sc):            # niski murek z granitowych plyt miedzy placem Dunikowskiego a aleja, za nim jalowce
    rng = np.random.default_rng(55); g = _granit(sc, rng, (150, 148, 143), "granit-m", 1.6, .8); c = B.solid(sc, (128, 127, 123)); kz = [B.solid(sc, v) for v in ((40, 64, 44), (48, 74, 48), (36, 56, 42))]
    G.box(sc, .2, .5, 0, 25.4, 1.1, .75, g, tile=4.8); G.box(sc, .1, .42, .75, 25.5, 1.18, .88, c)
    for k in range(34): x, y = .8 + .73 * k + rng.uniform(-.2, .2), rng.uniform(1.9, 2.6); r = rng.uniform(.45, .7); G.cylinder(sc, x, y, r, 0, .45, kz[k % 3], None, n=8); G.pyramid(sc, x, y, .45, r, .45, kz[(k + 1) % 3], n=8, rot=.4)
    return {"tiles": [8, 1]}


def kam(orient, seed):      # waska dzialka 4x3: jedna albo dwie wyzsze kamienice srodmiejskie
    def f(sc):
        rng = np.random.default_rng(seed)
        w, fl = [([12.8], [3]), ([6.4, 6.4], [3, 2]), ([7.2, 5.6], [2, 3]), ([12.8], [2])][seed % 4]
        row(sc, rng, orient, w, fl, last_corner=seed % 2 == 0)
        return {"tiles": [4, 3] if orient == "h" else [3, 4]}
    return f


def bez_dodatkow(f):        # bez graffiti i bez ladowiska na dachu szpitala
    def g(sc):
        g0, h0 = T.graffiti, B.helipad_tex
        T.graffiti = lambda *a, **k: None
        B.helipad_tex = lambda: Image.new("RGB", (64, 64), (70, 72, 78))
        try: return f(sc)
        finally: T.graffiti, B.helipad_tex = g0, h0
    return g


def ob_sklepik(nr):         # maly brazowy sklepik z lat 90. przy Dworcowej: deski, krata, blaszany daszek
    def f(sc):
        rng = np.random.default_rng(580 + nr); PP = T.PPM; L, D, h = 6.0, 4.4, 2.9; br = [(98, 66, 42), (84, 58, 40)][nr]
        def deski(l, front):
            W, H = int(l * PP), int(h * PP); im = Image.new("RGB", (W, H), br); d = ImageDraw.Draw(im); n = int(l / .16)
            for i in range(n):
                k = rng.uniform(.82, 1.12); d.rectangle([i * W / n, 0, (i + 1) * W / n - 2, H], fill=tuple(int(c * k) for c in br)); d.line([i * W / n, 0, i * W / n, H], fill=tuple(int(c * .5) for c in br), width=2)
            d.rectangle([0, H - .3 * PP, W, H], fill=(70, 68, 66))
            if front:
                q = lambda a, b, c, e, k: d.rectangle([a * PP, H - e * PP, c * PP, H - b * PP], fill=k)
                a = .55 if nr else 2.2; q(a - .08, .92, a + 3.28, 2.28, (52, 36, 26)); q(a, 1, a + 3.2, 2.2, (255, 206, 120))
                for i in range(26): x = a + .1 + rng.uniform(0, 2.95); y = 1.02 + .4 * rng.integers(0, 3); q(x, y, x + rng.uniform(.07, .16), y + rng.uniform(.14, .3), tuple(int(v) for v in rng.uniform(70, 200, 3)))
                for y in (1.4, 1.8): q(a, y - .03, a + 3.2, y, (110, 74, 44))
                for x in np.arange(a, a + 3.25, .2): q(x - .018, 1, x + .018, 2.2, (40, 42, 46))
                x = 4.4 if nr else .6; q(x - .07, 0, x + 1.07, 2.2, (46, 32, 24)); q(x, .05, x + 1, 2.13, (66, 44, 30)); q(x + .18, 1.15, x + .82, 1.95, (250, 200, 116)); q(x + .84, .95, x + .9, 1.1, (190, 186, 170))
            return sc.texture(T.weather(im, rng, dirt=.3))
        G.wall(sc, (L, D), (0, D), 0, h, deski(L, True)); G.wall(sc, (0, 0), (L, 0), 0, h, deski(L, False)); G.wall(sc, (L, 0), (L, D), 0, h, deski(D, False)); G.wall(sc, (0, D), (0, 0), 0, h, deski(D, False))
        dach = B.solid(sc, (62, 52, 46)); be = B.solid(sc, (120, 118, 112)); G.box(sc, -.2, -.2, h, L + .2, D + .75, h + .22, {"n": dach, "e": dach, "s": dach, "w": dach, "t": sc.texture(T.roof_tar(rng), wrap=True, key="tars")}, tile=5)
        from PIL import ImageFont
        sz = Image.new("RGB", (900, 150), (224, 210, 170)); d = ImageDraw.Draw(sz); fo = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 104); d.text((450, 74), ["SPOŻYWCZY", "WARZYWA"][nr], font=fo, fill=(120, 40, 30), anchor="mm"); d.rectangle([4, 4, 895, 145], outline=(120, 40, 30), width=6)
        G.wall(sc, (5.1, D + .78), (.9, D + .78), h + .02, h + .72, sc.texture(sz)); G.box(sc, .9, D + .66, h + .02, 5.1, D + .76, h + .72, dach)
        x = 4.4 if nr else .6; G.box(sc, x - .2, D, 0, x + 1.2, D + .7, .16, be); G.box(sc, L - .9, D * .35, h + .2, L - .5, D * .35 + .4, h + .9, be)
        for i in range(3): a = (2.4 if nr else 4.1) + i * .5; G.box(sc, a, D + .12, 0, a + .44, D + .5, .3, B.solid(sc, [(150, 50, 40), (60, 92, 60), (150, 130, 60)][i]))
        obrot(sc, L); return {"tiles": [2, 2]}
    return f


for _n, _f in (("sklepik0", ob_sklepik(0)), ("sklepik1", ob_sklepik(1)), ("kosciol", ob_kosciol), ("szpital", ob_szpital), ("komenda", ob_komenda), ("ratusz", ob_ratusz),
               ("fabryka", ob_fabryka), ("brama", ob_brama), ("zamek", ob_zamek), ("basteja", ob_basteja), ("murz_h", ob_murz(12, 1)), ("murz_v", ob_murz(1, 7)), ("przygrodek", ob_przygrodek), ("amfi", ob_amfi), ("stary", ob_stary), ("urania", ob_urania), ("urania2", ob_urania2), ("dworzec", ob_dworzec), ("pks", ob_pks), ("biurowiec", ob_biurowiec), ("taxi", ob_taxi), ("szubienice", ob_szubienice), ("murp", ob_murp), ("planetarium", ob_planetarium), ("przyst", ob_przyst), *[(f"peronw{k}", ob_peronw(k)) for k in range(4)], *[(k, ob_wagon(k)) for k in ("en57a", "en57b", "en57c", "eu07", "wagon")], *[(f"autobus{k}", ob_autobus(k)) for k in range(3)], ("wiatapks", ob_wiatapks), *[(f"stoisko{k}", ob_stoisko(k)) for k in range(5)], ("stadion", ob_stadion), ("kasa", ob_kasa), ("gazeta", ob_gazeta), ("katedra", ob_katedra), ("ewang", ob_ewang), *[(f"rynv{k}", ob_ryn("v", k, 3)) for k in range(6)], *[(f"rynh{k}", ob_ryn("h", k + 1, 3)) for k in range(3)], ("staromiejska", ob_ryn("h", 3, 5, "RESTAURACJA STAROMIEJSKA")), ("garaze_h", ob_garaze("h")), ("garaze_v", ob_garaze("v"))):
    JOBS["ob_" + _n] = (bez_dodatkow(_f), "ob", None)
for _o in ("h", "v"):
    for _s in range(4):
        JOBS[f"kam_{_o}{_s}"] = (bez_dodatkow(kam(_o, 200 + _s + 20 * (_o == "v"))), "lot", _o)


# ------------------------------------------------------------ kamienice poza starowka: pod prawdziwym katem (KAMIENICE.katy), front do widza, glebokosc 11,2 m
KGL = 11.2


def kdom(seed, widths, floors, roofs, ground=None, witryna=False):      # zwarty szereg: slepe sciany po bokach, dachy kalenica wzdluz ulicy
    def f(sc):
        rng = np.random.default_rng(seed); x = 0.0; sts = styles(rng, len(widths))
        for i, w in enumerate(widths):
            g = "wide" if witryna else ground[i] if ground else ("gate" if rng.random() < .5 else "plain")
            st = B.STYLES[[0, 7, 9, 4, 3][seed % 5]] if witryna else sts[i]
            B.kamienica(sc, rng, x, 0, x + w, KGL, floors[i], ("s",), roofs[i], st, g, ("", SIGN_BG, (255, 255, 255)), firewalls=("w", "e"), awning=False); x += w
        return {"sign": ["s", .3 * GPM, (x - .3) * GPM, *SIGN_Z], "glass": ["s", .5 * GPM, (x - .5) * GPM, *GLASS_Z]} if witryna else {}
    return f


def kwolny(seed):           # dom wolnostojacy: okna ze wszystkich stron
    def f(sc):
        rng = np.random.default_rng(seed); B.kamienica(sc, rng, 0, 0, 9.6, KGL, 1 + seed % 2, ("s",), ("hip", "gable")[seed // 2 % 2], styles(rng, 1)[0], "gate" if seed % 3 == 0 else "plain", ("", SIGN_BG, (255, 255, 255)), firewalls=(), awning=False); return {}
    return f


def kpub(seed):
    def f(sc):
        rng = np.random.default_rng(seed); B.kamienica(sc, rng, 0, 0, 6.0, KGL, 2, ("s",), "gable", B.STYLES[[8, 10, 0][seed % 3]], "plain", None, firewalls=("w", "e"), awning=False)
        n0 = len(sc.V); pub.build(sc, rng, 0.0, 0.0, with_ground=False); fit(sc, n0, 1.0, KGL / 10.0, 6.0, 0.0)
        return {"sign": ["s", 6.2 * GPM, 15.6 * GPM, zpx(3.35), zpx(4.05)]}
    return f


_m = _re.search(r'const KAMIENICE=\{"katy":(\[.*?\])', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../index.html"), encoding="utf8").read())
for _k, _kat in enumerate(json.loads(_m[1]) if _m else []):
    _r = lambda n: ("gable", "gable", "mansard", "gable", "flat", "gable", "hip")[(_k * 3 + n) % 7]; _f = lambda n: 2 + (_k + n) % 2
    for _n, _b, _L in ((f"kd{_k}a", kdom(300 + _k, [9.6], [3], [_r(0)], ["gate"]), 9.6), (f"kd{_k}b", kdom(330 + _k, [9.6], [2], ["gable"], ["plain"]), 9.6), (f"kd{_k}c", kdom(360 + _k, [9.6], [_f(0)], [_r(2)], ["plain"]), 9.6),
                       (f"ke{_k}a", kdom(390 + _k, [12.8], [3], [_r(1)], ["gate"]), 12.8), (f"ke{_k}b", kdom(420 + _k, [12.8], [2], [_r(4)], ["gate"]), 12.8), (f"kf{_k}", kdom(450 + _k, [8.0, 8.0], [_f(1), _f(0)], ["gable", _r(5)], ["gate", "plain"]), 16.0),
                       (f"kw{_k}", kwolny(480 + _k), 9.6), (f"ks{_k}", kdom(510 + _k, [12.8], [2], ["gable"], witryna=True), 12.8), (f"kp{_k}", kpub(540 + _k), 16.0)):
        JOBS[_n] = (bez_dodatkow(pod_katem(polowa(_b, KGL / 2), _L, _kat)), "lot", None)


def run(name):
    fn, kind, o = JOBS[name]
    sc = Scene()
    meta = fn(sc) or {}
    gpm = GPM
    K = gpm * SS
    info = {}
    if kind == "stadium":
        img = render(sc, K=K, ss=2, ao_dirs=8, transparent=True, margin=6, night=True, zs=0.8,
                     sun=(-0.3, 0.4, 1.0), sun_col=(0.78, 0.80, 0.82), sky_col=(0.26, 0.29, 0.38), info=info)
    else:
        img = render(sc, K=K, ss=2, ao_dirs=8, transparent=True, margin=6, night=True, zs=ZS, info=info, **(BLOK_NIGHT if name.startswith(("bl", "wz", "pk", "mu", "pw", "pm", "paw", "ob_")) else NIGHT))
    img = grade(img, sat=0.9, contrast=1.05, warm=(1.0, 1.0, 1.0))
    a = np.asarray(img.getchannel("A"))
    ys, xs = np.nonzero(a > 6)
    x0, y0 = max(xs.min() - 2, 0), max(ys.min() - 2, 0)
    img = img.crop((x0, y0, xs.max() + 3, ys.max() + 3))
    ox, oy = info["origin"][0] - x0, info["origin"][1] - y0
    img.save(f"{OUT}/{name}.webp", "WEBP", quality=84, method=6)
    img.save(f"{OUT}/{name}.png")
    meta.update(dict(name=name, kind=kind, orient=o, w=img.size[0] / SS, h=img.size[1] / SS,
                     ox=round(ox / SS, 2), oy=round(oy / SS, 2)))
    if kind == "stadium":
        meta["mscale"] = gpm
    json.dump(meta, open(f"{OUT}/{name}.json", "w"))
    print(name, img.size, os.path.getsize(f"{OUT}/{name}.webp") // 1024, "KB", flush=True)
    return meta


if __name__ == "__main__":
    names = ARGS or list(JOBS)
    mf = os.environ.get("MANIFEST", f"{OUT}/manifest.json")
    man = json.load(open(mf)) if os.path.exists(mf) else {}
    for n in names:
        man[n] = run(n)
        json.dump(man, open(mf, "w"), indent=1)
