"""Stadion miejski (klub fikcyjny KS KOGUT 1923) i bloki z wielkiej plyty."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import textures as T
from textures import PPM, shade, jitter
import geometry as G
from buildings import solid
from render import F_EMISSIVE, F_DOUBLE, F_CAMERA_ONLY, F_SHADOW_ONLY

CLUB_G = (30, 110, 60)
CLUB_W = (235, 235, 230)
CONCRETE = (158, 156, 150)


def v3(p, z):
    return np.array([p[0], p[1], z], float)


# ===================================================================== tekstury stadionu

def seats_tex(L, slope, rng, fans=0.5, letters=None, ppm=16, palette=None, away=None):
    W, H = int(L * ppm), int(slope * ppm)
    img = Image.new("RGB", (W, H), CONCRETE)
    d = ImageDraw.Draw(img)
    row = 0.8 * ppm
    palette = palette or [CLUB_G, CLUB_W]
    sector = 12 * ppm
    # maska liter z krzeselek
    lm = None
    if letters:
        lm = Image.new("L", (W, H), 0)
        f = T.font(T.FONT_B, H * 0.75)
        ImageDraw.Draw(lm).text((W / 2, H / 2), letters, font=f, fill=255, anchor="mm")
        lm = np.asarray(lm)
    nrows = int(H / row)
    for r in range(nrows):
        y1 = H - r * row
        y0 = y1 - row
        d.rectangle([0, y1 - 2, W, y1], fill=shade(CONCRETE, 1.15))  # krawedz stopnia
        d.rectangle([0, y0, W, y0 + 2], fill=shade(CONCRETE, 0.7))
        for x in np.arange(2, W - 4, 0.5 * ppm):
            sx = int(x // sector)
            c = palette[sx % len(palette)]
            if lm is not None and lm[int(min(H - 1, y0 + row * 0.5)), int(min(W - 1, x + 2))] > 0:
                c = CLUB_W if c == CLUB_G else CLUB_G
            if away and away[0] <= x / W <= away[1]:
                c = (180, 40, 40)
            d.rectangle([x, y0 + row * 0.25, x + 0.38 * ppm, y0 + row * 0.75], fill=c)
            d.rectangle([x, y0 + row * 0.2, x + 0.38 * ppm, y0 + row * 0.32], fill=shade(c, 0.7))
            # kibic
            p = fans if not (away and away[0] <= x / W <= away[1]) else 0.85
            if rng.random() < p:
                sc_ = [CLUB_G, CLUB_G, CLUB_W, CLUB_W, (30, 30, 35), (30, 30, 35), (60, 60, 70)]
                if away and away[0] <= x / W <= away[1]:
                    sc_ = [(180, 30, 30), (230, 230, 230), (30, 30, 30)]
                cc = sc_[rng.integers(0, len(sc_))]
                d.rectangle([x - 1, y0 + row * 0.15, x + 0.4 * ppm, y0 + row * 0.7], fill=cc)
                d.ellipse([x + 1, y0 - 1, x + 0.3 * ppm, y0 + row * 0.25], fill=jitter((215, 175, 145), rng, 25))
        # schody (przejscia) co sektor
    for x in np.arange(0, W, sector):
        d.rectangle([x - 0.5 * ppm, 0, x + 0.5 * ppm, H], fill=shade(CONCRETE, 0.92))
        for y in np.arange(0, H, row / 2):
            d.line([(x - 0.5 * ppm, y), (x + 0.5 * ppm, y)], fill=shade(CONCRETE, 0.75))
    return T.weather(img, rng, dirt=0.05, streaks=False, grain=0.03)


def pitch_tex(PL, PW, g, rng, ppm=12):
    W, H = int((PL + 2 * g) * ppm), int((PW + 2 * g) * ppm)
    img = Image.new("RGB", (W, H), (70, 105, 50))
    d = ImageDraw.Draw(img)
    ox, oy = g * ppm, g * ppm
    sw = PL * ppm / 14
    for i in range(14):
        c = (92, 140, 62) if i % 2 == 0 else (80, 126, 55)
        d.rectangle([ox + i * sw, oy, ox + (i + 1) * sw, oy + PW * ppm], fill=c)
    a = np.asarray(img).astype(np.float32)
    n = T.noise(W, H, 40, rng)
    a *= (1 + 0.06 * n + 0.04 * rng.standard_normal((H, W)))[..., None]
    # wydeptane bramki
    for gx in (ox + 6 * ppm, ox + (PL - 6) * ppm):
        yy, xx = np.mgrid[0:H, 0:W]
        m = np.exp(-(((xx - gx) / (5 * ppm)) ** 2 + ((yy - H / 2) / (7 * ppm)) ** 2))
        a = a * (1 - m[..., None] * 0.35) + np.array([120, 100, 70]) * m[..., None] * 0.35
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    wl = (230, 232, 225)
    lw = max(2, int(0.12 * ppm))
    P = lambda x, y: (ox + x * ppm, oy + y * ppm)
    d.rectangle([*P(0, 0), *P(PL, PW)], outline=wl, width=lw)
    d.line([P(PL / 2, 0), P(PL / 2, PW)], fill=wl, width=lw)
    r = 9.15 * ppm
    cx, cy = P(PL / 2, PW / 2)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=wl, width=lw)
    d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=wl)
    for side in (0, 1):
        x0 = 0 if side == 0 else PL
        s = 1 if side == 0 else -1
        bw, bd = min(40.3, PW * 0.78), 16.5
        d.rectangle([*sorted_pts(P(x0, PW / 2 - bw / 2), P(x0 + s * bd, PW / 2 + bw / 2))], outline=wl, width=lw)
        d.rectangle([*sorted_pts(P(x0, PW / 2 - 9.16), P(x0 + s * 5.5, PW / 2 + 9.16))], outline=wl, width=lw)
        px, py = P(x0 + s * 11, PW / 2)
        d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=wl)
        d.arc([px - r, py - r, px + r, py + r], -53 if side == 0 else 127, 53 if side == 0 else 233, fill=wl, width=lw)
    return img


def sorted_pts(a, b):
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))


def stand_back_tex(L, h, rng, kind="plain"):
    W, H = int(L * PPM / 2), int(h * PPM / 2)  # 20 px/m
    p = PPM / 2
    img = T.concrete_panels(W, H, rng, color=CONCRETE, pw=6.0 / 2, ph=3.0 / 2)
    d = ImageDraw.Draw(img)
    for x in np.arange(0, W, 6 * p):  # zebra konstrukcyjne
        d.rectangle([x, 0, x + 0.6 * p, H], fill=shade(CONCRETE, 1.1))
        d.rectangle([x + 0.6 * p, 0, x + 0.8 * p, H], fill=shade(CONCRETE, 0.7))
    gates = max(2, int(L / 25))
    for i in range(gates):
        gx = (i + 0.5) * W / gates
        d.rectangle([gx - 2 * p, H - 3.2 * p, gx + 2 * p, H], fill=(55, 58, 60))
        for k in np.arange(gx - 2 * p, gx + 2 * p, 5):
            d.line([(k, H - 3.2 * p), (k, H)], fill=(95, 98, 100), width=1)
        lab = ["WEJŚCIE " + "ABCDEFGH"[i], "SEKTOR GOŚCI", "KASY"][0 if kind != "away" else 1]
        T.sign(d, (gx - 2.2 * p, H - 4.2 * p, gx + 2.2 * p, H - 3.4 * p), lab, (30, 90, 50) if kind != "away" else (150, 30, 30),
               (245, 245, 240), rng)
    if kind == "main":
        T.sign(d, (W * 0.25, H * 0.12, W * 0.75, H * 0.12 + 2.4 * p), "STADION MIEJSKI  KS KOGUT 1923", CONCRETE, CLUB_G, rng)
        cx, cy = W * 0.5, H * 0.45
        d.ellipse([cx - 2.2 * p, cy - 2.2 * p, cx + 2.2 * p, cy + 2.2 * p], fill=CLUB_G, outline=CLUB_W, width=4)
        d.text((cx, cy), "KSK", font=T.font(T.FONT_B, 1.4 * p), fill=CLUB_W, anchor="mm")
        for i in range(4):  # kasy biletowe
            kx = W * 0.08 + i * 1.6 * p
            d.rectangle([kx, H - 2.6 * p, kx + 1.2 * p, H - 1.3 * p], fill=(60, 70, 80))
        T.sign(d, (W * 0.06, H - 3.3 * p, W * 0.06 + 6.6 * p, H - 2.7 * p), "KASY BILETOWE", (200, 170, 40), (20, 20, 20), rng)
    for _ in range(int(L / 8)):
        T.graffiti(d, (rng.uniform(0, W * 0.9), H - 2.8 * p, W, H - 0.2 * p), rng, n=1)
    return T.weather(img, rng, dirt=0.3)


def ads_tex(rng, L):
    brands = ["BROWAR KOGUT", "STAL-MET", "TOTO-LOTEK", "KANTOR EURO", "PIEKARNIA JAN", "AUTO-KOMIS", "MLECZARNIA",
              "BUD-POL", "KEBAB ALI", "RADIO MIASTO"]
    W, H = int(L * 20), 18
    img = Image.new("RGB", (W, H), (30, 30, 30))
    d = ImageDraw.Draw(img)
    x = 0
    while x < W:
        w = rng.integers(120, 200)
        bg = [(200, 30, 30), (30, 60, 150), (240, 200, 30), (30, 120, 60), (240, 240, 240), (20, 20, 20), (230, 120, 20)][rng.integers(0, 7)]
        fg = (20, 20, 20) if sum(bg) > 500 else (245, 245, 245)
        T.sign(d, (x, 0, x + w - 2, H), brands[rng.integers(0, len(brands))], bg, fg, rng)
        x += w
    return img


def fence_tex():
    img = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = (40, 44, 46, 255)
    for x in range(0, 64, 4):
        d.line([(x, 0), (x, 95)], fill=c, width=1)
    for y in (0, 30, 60, 94):
        d.rectangle([0, y, 63, y + 2], fill=c)
    d.rectangle([0, 0, 3, 95], fill=c)
    return img


def net_tex():
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for k in range(0, 64, 6):
        d.line([(k, 0), (k, 63)], fill=(235, 235, 235, 255), width=1)
        d.line([(0, k), (63, k)], fill=(235, 235, 235, 255), width=1)
    return img


def banner_tex(text, rng, bg=None, fg=None):
    bg = bg or [CLUB_G, CLUB_W, (20, 20, 20)][rng.integers(0, 3)]
    fg = fg or (CLUB_W if bg != CLUB_W else CLUB_G)
    img = Image.new("RGB", (400, 60), bg)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 399, 59], outline=fg, width=3)
    d.text((200, 31), text, font=T.font(T.FONT_B, 40), fill=fg, anchor="mm")
    return T.weather(img, rng, dirt=0.1, streaks=False)


def scoreboard_tex():
    img = Image.new("RGB", (360, 120), (12, 12, 14))
    d = ImageDraw.Draw(img)
    f = T.font(T.FONT_B, 34)
    d.text((180, 30), "KS KOGUT  2 : 1  GOŚCIE", font=f, fill=(255, 170, 30), anchor="mm")
    d.text((180, 82), "74:12", font=T.font(T.FONT_B, 40), fill=(240, 60, 40), anchor="mm")
    d.rectangle([0, 0, 359, 119], outline=(70, 70, 70), width=6)
    return img


def floodlight_tex():
    img = Image.new("RGB", (120, 60), (40, 40, 42))
    d = ImageDraw.Draw(img)
    for i in range(6):
        for j in range(3):
            d.ellipse([4 + i * 19, 4 + j * 19, 18 + i * 19, 18 + j * 19], fill=(245, 245, 225))
    return img


def player_sprite(shirt, shorts, rng, gk=False):
    img = Image.new("RGBA", (24, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    skin = jitter((215, 175, 145), rng, 30)
    d.ellipse([8, 0, 16, 9], fill=skin + (255,))
    d.rectangle([6, 9, 18, 30], fill=shirt + (255,))
    d.rectangle([2, 11, 6, 26], fill=shirt + (255,)); d.rectangle([18, 11, 22, 26], fill=shirt + (255,))
    d.rectangle([7, 30, 17, 40], fill=shorts + (255,))
    d.rectangle([7, 40, 11, 60], fill=skin + (255,)); d.rectangle([13, 40, 17, 60], fill=skin + (255,))
    d.rectangle([7, 52, 11, 62], fill=shirt + (255,)); d.rectangle([13, 52, 17, 62], fill=shirt + (255,))
    d.rectangle([6, 61, 12, 64], fill=(20, 20, 20, 255)); d.rectangle([12, 61, 18, 64], fill=(20, 20, 20, 255))
    return img


def corrugated(rng, color=(150, 154, 156)):
    img = Image.new("RGB", (80, 80), color)
    d = ImageDraw.Draw(img)
    for x in range(0, 80, 5):
        d.line([(x, 0), (x, 80)], fill=shade(color, 0.8), width=2)
    return T.weather(img, rng, dirt=0.1, streaks=False)


# ===================================================================== trybuna

def stand(sc, rng, origin, along, out, L, D, H, seat_tex, back_tex, z0=2.0, front_tex=None, roof=False):
    o = np.asarray(origin, float); a = np.asarray(along, float); n = np.asarray(out, float)
    P = lambda u, v, z: np.array([*(o + a * u + n * v), z])
    a3 = np.array([a[0], a[1], 0.0]); n3 = np.array([n[0], n[1], 0.0])
    slope = np.hypot(D, H)
    sdir = (n3 * D + np.array([0, 0, H])) / slope
    # siedziska
    G.poly(sc, [P(0, 0, z0), P(L, 0, z0), P(L, D, z0 + H), P(0, D, z0 + H)], seat_tex, a3, sdir, 1.0,
           origin=P(0, 0, z0), uscale=L, vscale=slope, hint=-n3 + np.array([0, 0, 1.0]))
    # sciana frontowa (od boiska)
    ft = front_tex or solid(sc, shade(CONCRETE, 0.95))
    G.poly(sc, [P(0, 0, 0), P(L, 0, 0), P(L, 0, z0), P(0, 0, z0)], ft, a3, (0, 0, 1), 1.0, origin=P(0, 0, 0),
           uscale=L if front_tex else 4.0, vscale=z0 if front_tex else 4.0, hint=-n3)
    # sciana tylna (na zewnatrz)
    G.poly(sc, [P(L, D, 0), P(0, D, 0), P(0, D, z0 + H + 1.2), P(L, D, z0 + H + 1.2)], back_tex, -a3, (0, 0, 1), 1.0,
           origin=P(L, D, 0), uscale=L, vscale=z0 + H + 1.2, hint=n3)
    # boki
    side = solid(sc, shade(CONCRETE, 0.9))
    for u, s in ((0, -1), (L, 1)):
        G.poly(sc, [P(u, 0, 0), P(u, D, 0), P(u, D, z0 + H + 1.2), P(u, D - 0.6, z0 + H + 1.2), P(u, 0, z0)], side,
               n3, (0, 0, 1), 4.0, hint=a3 * s)
    # murek na gorze
    top = solid(sc, shade(CONCRETE, 1.05))
    G.poly(sc, [P(0, D - 0.6, z0 + H + 1.2), P(L, D - 0.6, z0 + H + 1.2), P(L, D, z0 + H + 1.2), P(0, D, z0 + H + 1.2)],
           top, a3, n3, 4.0, hint=(0, 0, 1))
    G.poly(sc, [P(0, D - 0.6, z0 + H), P(L, D - 0.6, z0 + H), P(L, D - 0.6, z0 + H + 1.2), P(0, D - 0.6, z0 + H + 1.2)],
           top, a3, (0, 0, 1), 4.0, hint=-n3)
    if roof:
        zr = z0 + H + 5.0
        rt = sc.texture(roof_top_tex(L, D + 2, rng))
        G.poly(sc, [P(0, -1.0, zr - 0.8), P(L, -1.0, zr - 0.8), P(L, D + 1.0, zr), P(0, D + 1.0, zr)], rt, a3,
               (n3 * (D + 2) + np.array([0, 0, 0.8])) / np.hypot(D + 2, 0.8), 1.0, origin=P(0, -1.0, zr - 0.8),
               uscale=L, vscale=np.hypot(D + 2, 0.8), hint=(0, 0, 1))
        G.poly(sc, [P(L, -1.0, zr - 0.8), P(0, -1.0, zr - 0.8), P(0, -1.0, zr - 1.4), P(L, -1.0, zr - 1.4)],
               solid(sc, (60, 62, 64)), a3, (0, 0, 1), 4.0, hint=-n3)
        col = solid(sc, (70, 72, 75))
        for u in np.linspace(2, L - 2, max(3, int(L / 14))):
            q = P(u, D + 0.4, 0)
            G.box(sc, q[0] - 0.3, q[1] - 0.3, 0, q[0] + 0.3, q[1] + 0.3, zr, col)
            # wiazary na dachu
            p0 = P(u, D + 1.0, zr + 0.01); p1 = P(u, -1.0, zr - 0.79)
            mn, mx = np.minimum(p0, p1), np.maximum(p0, p1)
            G.box(sc, mn[0] - 0.12, mn[1] - 0.12, zr, mx[0] + 0.12, mx[1] + 0.12, zr + 1.2, col)


def roof_top_tex(L, D, rng):
    img = corrugated(rng).resize((int(L * 8), int(D * 8)))
    img = Image.new("RGB", (int(L * 8), int(D * 8)), (150, 154, 156))
    d = ImageDraw.Draw(img)
    for x in range(0, img.size[0], 6):
        d.line([(x, 0), (x, img.size[1])], fill=(122, 126, 128), width=2)
    d.text((img.size[0] / 2, img.size[1] / 2), "KS KOGUT", font=T.font(T.FONT_B, img.size[1] * 0.55), fill=CLUB_G,
           anchor="mm")
    return T.weather(img.rotate(180), rng, dirt=0.15, streaks=False)


def stadium(sc, rng, x0, y0, PL=80.0, PW=52.0, g=6.0, D=14.0, players=True):
    """Zwraca wymiary calkowite (szer, gl). Boisko w (x0+D+g, y0+D+g)."""
    px, py = x0 + D + g, y0 + D + g
    TWx, TWy = PL + 2 * g + 2 * D, PW + 2 * g + 2 * D
    # plac wokol + murawa
    slab = sc.texture(T.slabs(rng, base=(140, 138, 132), slab=1.0), wrap=True, key="plac")
    G.cap(sc, [(x0 - 4, y0 - 4), (x0 + TWx + 4, y0 - 4), (x0 + TWx + 4, y0 + TWy + 4), (x0 - 4, y0 + TWy + 4)], 0.0,
          slab, 4.0)
    pt = sc.texture(pitch_tex(PL, PW, g, rng))
    G.poly(sc, [(px - g, py - g, 0.02), (px + PL + g, py - g, 0.02), (px + PL + g, py + PW + g, 0.02),
                (px - g, py + PW + g, 0.02)], pt, (1, 0, 0), (0, -1, 0), 1.0, origin=(px - g, py + PW + g, 0.02),
           uscale=PL + 2 * g, vscale=PW + 2 * g, hint=(0, 0, 1))
    # trybuny
    north = sc.texture(seats_tex(PL + 4, np.hypot(D, 8), rng, fans=0.88, letters="KOGUT"))
    west = sc.texture(seats_tex(PW + 4, np.hypot(D, 6), rng, fans=0.55, letters="KSK"))
    south = sc.texture(seats_tex(PL + 4, np.hypot(D, 10), rng, fans=0.6))
    east = sc.texture(seats_tex(PW + 4, np.hypot(D, 6), rng, fans=0.25, away=(0.55, 0.9)))
    ban = Image.new("RGB", (int((PL + 4) * 20), 40), CONCRETE)
    bd = ImageDraw.Draw(ban)
    texts = ["DUMA MIASTA", "ULTRAS KSK", "KOGUT TO MY", "ZAWSZE WIERNI", "1923"]
    x = 30
    while x < ban.size[0] - 260:
        b = banner_tex(texts[rng.integers(0, len(texts))], rng).resize((240, 36))
        ban.paste(b, (int(x), 2)); x += 260 + rng.integers(0, 60)
    north_front = sc.texture(T.weather(ban, rng, dirt=0.2, streaks=False))
    stand(sc, rng, (px - 2, py - g), (1, 0), (0, -1), PL + 4, D, 8, north,
          sc.texture(stand_back_tex(PL + 4, 11.2, rng)), front_tex=north_front)
    stand(sc, rng, (px + PL + 2, py + PW + g), (-1, 0), (0, 1), PL + 4, D, 10, south,
          sc.texture(stand_back_tex(PL + 4, 13.2, rng, "main")), roof=True)
    stand(sc, rng, (px - g, py + PW + 2), (0, -1), (-1, 0), PW + 4, D, 6, west,
          sc.texture(stand_back_tex(PW + 4, 9.2, rng)))
    stand(sc, rng, (px + PL + g, py - 2), (0, 1), (1, 0), PW + 4, D, 6, east,
          sc.texture(stand_back_tex(PW + 4, 9.2, rng, "away")))
    # klatki (plot) przed trybunami polnocna i wschodnia (sektor gosci)
    ft = sc.texture(fence_tex(), wrap=True)
    sc.quad((px - 2, py - g + 0.3, 2.0), (PL + 4, 0, 0), (0, 0, 3.0), ft, (PL + 4) / 2.0, 1.0, flags=F_DOUBLE)
    sc.quad((px + PL + g - 0.3, py - 2, 2.0), (0, PW + 4, 0), (0, 0, 3.5), ft, (PW + 4) / 2.0, 1.0, flags=F_DOUBLE)
    # bandy reklamowe
    at = sc.texture(ads_tex(rng, 2 * (PL + PW)))
    m = 3.0
    G.wall(sc, (px + PL + m, py - m), (px - m, py - m), 0, 0.9, at)  # lico do boiska (poludnie)
    G.wall(sc, (px - m, py - m), (px - m, py + PW + m), 0, 0.9, at)
    # bramki
    wt = solid(sc, (240, 240, 240))
    nt = sc.texture(net_tex(), wrap=True)
    for gx, s in ((px, -1), (px + PL, 1)):
        y_a, y_b = py + PW / 2 - 3.66, py + PW / 2 + 3.66
        for yy in (y_a, y_b):
            G.box(sc, gx - 0.06, yy - 0.06, 0, gx + 0.06, yy + 0.06, 2.44, wt)
        G.box(sc, gx - 0.06, y_a - 0.06, 2.38, gx + 0.06, y_b + 0.06, 2.5, wt)
        sc.quad((gx + s * 1.8, y_a, 0), (0, 7.32, 0), (0, 0, 2.2), nt, 3, 1, flags=F_DOUBLE)
        sc.quad((gx, y_a, 2.44), (s * 1.8, 0, 0), (0, 7.32, -0.24), nt, 1, 3, flags=F_DOUBLE)
        for yy in (y_a, y_b):
            sc.quad((gx, yy, 0), (s * 1.8, 0, 0), (0, 0, 2.44), nt, 1, 1, flags=F_DOUBLE)
    # maszty oswietleniowe w narozach
    steel = solid(sc, (110, 112, 115))
    fl = sc.texture(floodlight_tex())
    for (cx, cy) in ((x0 + D * 0.5, y0 + D * 0.5), (x0 + TWx - D * 0.5, y0 + D * 0.5),
                     (x0 + D * 0.5, y0 + TWy - D * 0.5), (x0 + TWx - D * 0.5, y0 + TWy - D * 0.5)):
        G.box(sc, cx - 0.6, cy - 0.6, 0, cx + 0.6, cy + 0.6, 4, steel)
        G.box(sc, cx - 0.35, cy - 0.35, 4, cx + 0.35, cy + 0.35, 38, steel)
        for zz in np.arange(6, 38, 3.0):
            G.box(sc, cx - 0.45, cy - 0.45, zz, cx + 0.45, cy + 0.45, zz + 0.15, steel)
        dx, dy = np.sign(px + PL / 2 - cx), np.sign(py + PW / 2 - cy)
        G.box(sc, cx - 3.2, cy - 3.2, 38, cx + 3.2, cy + 3.2, 38.3, steel)
        G.box(sc, cx - 2.4, cy - 2.4, 38.3, cx + 2.4, cy + 2.4, 41.3, {"n": fl, "e": fl, "s": fl, "w": fl,
                                                                     "t": steel}, flags=F_EMISSIVE)
    # tablica wynikow na szczycie trybuny polnocnej
    st = sc.texture(scoreboard_tex())
    zt = 2.0 + 8 + 1.2
    sx = px + PL / 2
    G.box(sc, sx - 6.2, py - g - D + 0.1, zt, sx + 6.2, py - g - D + 1.1, zt + 4.6, solid(sc, (30, 30, 32)))
    G.panel(sc, (sx + 6.0, py - g - D + 1.1), (sx - 6.0, py - g - D + 1.1), zt + 0.3, zt + 4.3, st, flags=F_EMISSIVE,
            out=0.02)
    for xx in (sx - 4, sx + 4):
        G.box(sc, xx - 0.2, py - g - D + 0.3, zt - 1, xx + 0.2, py - g - D + 0.7, zt, steel)
    # zawodnicy
    if players:
        home = [sc.texture(player_sprite(CLUB_G, CLUB_W, rng)) for _ in range(3)]
        away = [sc.texture(player_sprite((200, 40, 40), (30, 30, 30), rng)) for _ in range(3)]
        gk = sc.texture(player_sprite((230, 200, 30), (30, 30, 30), rng))
        ref = sc.texture(player_sprite((20, 20, 20), (20, 20, 20), rng))
        from geometry import billboard
        for team, side in ((home, 0.3), (away, 0.62)):
            for k in range(10):
                bx = px + PL * (side + rng.uniform(-0.18, 0.18)); by = py + PW * rng.uniform(0.1, 0.9)
                billboard(sc, bx, by, 0.02, 0.75, 1.85, team[k % 3])
        billboard(sc, px + 2.0, py + PW / 2, 0.02, 0.75, 1.9, gk)
        billboard(sc, px + PL - 2.0, py + PW / 2, 0.02, 0.75, 1.9, gk)
        billboard(sc, px + PL * 0.5, py + PW * 0.4, 0.02, 0.75, 1.85, ref)
        G.cylinder(sc, px + PL * 0.47, py + PW * 0.55, 0.15, 0.02, 0.3, wt, wt, n=6)
    return TWx, TWy


# ===================================================================== BLOK Z WIELKIEJ PLYTY

PASTELS = [(222, 200, 150), (205, 165, 150), (170, 190, 205), (190, 205, 165), (225, 215, 200)]


def blok_facade(L, floors, rng, kind="front", pastel=None, entrances=4, mural=False):
    fh = 2.8
    h = 1.2 + floors * fh + 1.0
    W, H = int(L * PPM), int(h * PPM)
    base = (150, 150, 145)
    img = Image.new("RGB", (W, H), base)
    d = ImageDraw.Draw(img)
    bay = 3.6
    nb = int(L / bay)
    bw = W / nb
    # plyty: kolory (termomodernizacja w pasy na klatkach) lub surowy beton
    for i in range(nb):
        if pastel is not None:
            c = PASTELS[(i // max(1, nb // entrances) + pastel) % len(PASTELS)]
        else:
            c = jitter(base, rng, 6)
        d.rectangle([i * bw, 0, (i + 1) * bw, H - 1.2 * PPM], fill=c)
    # fugi miedzy plytami
    for i in range(nb + 1):
        d.line([(i * bw, 0), (i * bw, H - 1.2 * PPM)], fill=(110, 110, 105), width=2)
    for f in range(floors + 1):
        y = H - 1.2 * PPM - f * fh * PPM
        d.line([(0, y), (W, y)], fill=(110, 110, 105), width=2)
    d.rectangle([0, H - 1.2 * PPM, W, H], fill=(120, 118, 112))  # cokol / piwnica
    if mural:  # sciana szczytowa z muralem klubowym
        m0, m1 = H * 0.12, H * 0.78
        d.rectangle([W * 0.08, m0, W * 0.92, m1], fill=CLUB_G)
        d.rectangle([W * 0.08, m0 + (m1 - m0) * 0.42, W * 0.92, m0 + (m1 - m0) * 0.58], fill=CLUB_W)
        cx, cy = W / 2, m0 + (m1 - m0) * 0.25
        r = W * 0.22
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CLUB_W, outline=(20, 20, 20), width=4)
        # kogut (stylizowany)
        d.polygon([(cx - r * 0.5, cy + r * 0.4), (cx - r * 0.1, cy - r * 0.5), (cx + r * 0.3, cy - r * 0.6),
                   (cx + r * 0.55, cy - r * 0.2), (cx + r * 0.2, cy + r * 0.5)], fill=(200, 40, 30))
        d.polygon([(cx + r * 0.25, cy - r * 0.6), (cx + r * 0.4, cy - r * 0.85), (cx + r * 0.55, cy - r * 0.6)],
                  fill=(220, 30, 30))
        d.text((W / 2, m0 + (m1 - m0) * 0.5), "KS KOGUT", font=T.font(T.FONT_B, W * 0.12), fill=CLUB_G, anchor="mm")
        d.text((W / 2, m0 + (m1 - m0) * 0.75), "1923 · DUMA DZIELNICY", font=T.font(T.FONT_B, W * 0.06), fill=CLUB_W,
               anchor="mm")
        T.graffiti(d, (5, H - 3 * PPM, W - 5, H - 0.3 * PPM), rng, n=4)
        return T.weather(img, rng, dirt=0.3), h
    if kind == "gable":
        d.text((W / 2, H * 0.2), str(rng.integers(3, 40)), font=T.font(T.FONT_B, W * 0.25), fill=(90, 90, 88), anchor="mm")
        T.graffiti(d, (5, H - 3 * PPM, W - 5, H - 0.3 * PPM), rng, n=3)
        return T.weather(img, rng, dirt=0.3), h
    ent_bays = set(int((k + 0.5) * nb / entrances) for k in range(entrances)) if kind == "front" else set()
    for i in range(nb):
        cx = (i + 0.5) * bw
        for f in range(floors):
            yb = H - 1.2 * PPM - f * fh * PPM
            if i in ent_bays:
                # klatka schodowa: pionowy pas okien (polpietra)
                T.window(d, cx, yb - fh * PPM * 0.55 - 0.6 * PPM, 1.0, 1.0, rng, frame=(200, 200, 195), wall=base,
                         deco=None, lit_p=0.0, panes=2, sill=False)
                continue
            if kind == "front" and i % 2 == 1:
                # wneka balkonowa: drzwi + okno (balkon dobudowany w 3D)
                d.rectangle([cx - 1.5 * PPM, yb - 2.5 * PPM, cx + 1.5 * PPM, yb], fill=shade(base, 0.7))
                T.glass(d, (cx - 1.3 * PPM, yb - 2.3 * PPM, cx - 0.5 * PPM, yb - 0.05 * PPM), rng)
                T.window(d, cx + 0.45 * PPM, yb - 2.2 * PPM, 1.4, 1.3, rng, frame=(230, 230, 228), wall=base, deco=None,
                         lit_p=0.06, panes=2, sill=False)
            else:
                T.window(d, cx, yb - 2.1 * PPM, 1.5 if kind == "front" else 1.2, 1.4, rng,
                         frame=(230, 230, 228) if rng.random() < 0.7 else (120, 80, 50), wall=base, deco=None,
                         lit_p=0.06, panes=2)
        if i in ent_bays:
            yb = H
            d.rectangle([cx - 1.0 * PPM, yb - 2.4 * PPM, cx + 1.0 * PPM, yb], fill=(80, 70, 55))
            T.glass(d, (cx - 0.85 * PPM, yb - 2.25 * PPM, cx + 0.85 * PPM, yb - 1.0 * PPM), rng)
            d.rectangle([cx - 0.85 * PPM, yb - 1.0 * PPM, cx + 0.85 * PPM, yb], fill=(95, 85, 65))
            d.rectangle([cx + 1.1 * PPM, yb - 1.6 * PPM, cx + 1.35 * PPM, yb - 1.1 * PPM], fill=(60, 60, 60))  # domofon
            num = sorted(ent_bays).index(i) + 1
            d.rectangle([cx - 0.3 * PPM, yb - 3.3 * PPM, cx + 0.3 * PPM, yb - 2.8 * PPM], fill=(30, 60, 120))
            d.text((cx, yb - 3.05 * PPM), str(num), font=T.font(T.FONT_B, 0.4 * PPM), fill=(240, 240, 240), anchor="mm")
            T.graffiti(d, (cx - 3 * PPM, yb - 2.2 * PPM, cx - 1.2 * PPM, yb - 0.2 * PPM), rng, n=1)
    # okienka piwniczne
    for i in range(nb):
        cx = (i + 0.5) * bw
        if i not in ent_bays:
            d.rectangle([cx - 0.4 * PPM, H - 0.9 * PPM, cx + 0.4 * PPM, H - 0.5 * PPM], fill=(40, 40, 40))
    for _ in range(int(L / 10)):
        T.graffiti(d, (rng.uniform(0, W * 0.9), H - 2.0 * PPM, W, H - 0.2 * PPM), rng, n=1)
    # zacieki pod fugami
    return T.weather(img, rng, dirt=0.32, streaks=True), h


def blok(sc, rng, x0, y0, L=60.0, Dp=12.0, floors=11, pastel=None, entrances=4, mural=True):
    """Blok wzdluz x, front (wejscia, balkony) na poludnie (+y)."""
    x1, y1 = x0 + L, y0 + Dp
    front, h = blok_facade(L, floors, rng, "front", pastel, entrances)
    back, _ = blok_facade(L, floors, rng, "back", pastel, entrances)
    gab_e, _ = blok_facade(Dp, floors, rng, "gable", pastel, mural=mural)
    gab_w, _ = blok_facade(Dp, floors, rng, "gable", pastel)
    G.wall(sc, (x1, y1), (x0, y1), 0, h, sc.texture(front))
    G.wall(sc, (x0, y0), (x1, y0), 0, h, sc.texture(back))
    G.wall(sc, (x1, y0), (x1, y1), 0, h, sc.texture(gab_e))
    G.wall(sc, (x0, y1), (x0, y0), 0, h, sc.texture(gab_w))
    # dach
    tar = sc.texture(T.roof_tar(rng), wrap=True, key="tar")
    fp = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    inner = G.offset_poly(fp, -0.25)
    G.cap(sc, inner, h - 0.5, tar, 6.0)
    rim = solid(sc, (135, 135, 130))
    G.walls_loop(sc, inner[::-1], h - 0.5, h, [(rim, 1, 1)] * 4)
    G.ring(sc, fp, inner, h, rim, 1.0)
    conc = solid(sc, (150, 150, 146))
    bay = 3.6
    nb = int(L / bay)
    bw = L / nb
    ent_bays = sorted(set(int((k + 0.5) * nb / entrances) for k in range(entrances)))
    ant = solid(sc, (70, 70, 72))
    for i in ent_bays:
        # maszynownia windy nad klatka + antena
        cx = x1 - (i + 0.5) * bw  # lewa krawedz tekstury przy x1? (tekstura frontu: lewo = zachod)
        cx = x0 + (i + 0.5) * bw
        G.box(sc, cx - 1.6, y0 + 3, h - 0.5, cx + 1.6, y0 + 7.5, h + 2.6, {"n": conc, "e": conc, "s": conc, "w": conc,
                                                                           "t": tar}, tile=4.0)
        G.box(sc, cx + 2.0, y0 + 5, h - 0.5, cx + 2.1, y0 + 5.1, h + 5.5, ant)
        G.box(sc, cx + 1.4, y0 + 5.02, h + 4.5, cx + 2.7, y0 + 5.08, h + 4.56, ant)
        # daszek nad wejsciem
        G.box(sc, cx - 1.6, y1, 2.6, cx + 1.6, y1 + 1.5, 2.8, conc)
        # schodki
        G.box(sc, cx - 1.3, y1, 0, cx + 1.3, y1 + 1.2, 0.3, solid(sc, (130, 128, 124)))
    # balkony 3D w co drugim przesle (nie na klatkach)
    rails = [(170, 60, 50), (60, 90, 130), (150, 150, 146), (200, 170, 60), (90, 120, 80)]
    glass = sc.texture(Image.new("RGB", (8, 8), (70, 85, 100)), wrap=True, key="bglass")
    for i in range(nb):
        if i % 2 != 1 or i in ent_bays:
            continue
        cx = x0 + (i + 0.5) * bw
        rc = rails[(i // 2) % len(rails)] if pastel is None else (225, 225, 220)
        rtx = sc.texture(rail_tex(rc, rng), key=("rail", rc))
        for f in range(floors):
            zb = 1.2 + f * 2.8
            G.box(sc, cx - 1.6, y1, zb - 0.12, cx + 1.6, y1 + 1.2, zb, conc)
            if rng.random() < 0.18:  # zabudowany balkon
                G.box(sc, cx - 1.6, y1, zb, cx + 1.6, y1 + 1.2, zb + 2.5, {"s": glass, "e": glass, "w": glass, "t": conc})
                G.box(sc, cx - 1.6, y1 + 1.15, zb, cx + 1.6, y1 + 1.2, zb + 1.0, rtx)
                continue
            G.box(sc, cx - 1.6, y1 + 1.1, zb, cx + 1.6, y1 + 1.2, zb + 1.05, {"s": rtx, "n": rtx, "t": conc})
            G.box(sc, cx - 1.6, y1, zb, cx - 1.5, y1 + 1.2, zb + 1.05, {"w": rtx, "e": rtx, "t": conc})
            G.box(sc, cx + 1.5, y1, zb, cx + 1.6, y1 + 1.2, zb + 1.05, {"w": rtx, "e": rtx, "t": conc})
            if rng.random() < 0.25:  # talerz satelitarny
                G.cylinder(sc, cx + 1.1, y1 + 1.0, 0.32, zb + 1.3, zb + 1.36, solid(sc, (215, 215, 212)),
                           solid(sc, (215, 215, 212)), n=10)
            if rng.random() < 0.2:  # pranie
                for k in range(4):
                    c = [(220, 60, 60), (240, 240, 240), (60, 90, 170), (230, 200, 60)][rng.integers(0, 4)]
                    xx = cx - 1.2 + k * 0.6
                    G.box(sc, xx, y1 + 0.6, zb + 1.3, xx + 0.45, y1 + 0.63, zb + 1.9, solid(sc, c))
    return h


def rail_tex(c, rng):
    img = Image.new("RGB", (64, 20), c)
    d = ImageDraw.Draw(img)
    for x in range(0, 64, 6):
        d.line([(x, 0), (x, 20)], fill=shade(c, 0.8), width=2)
    d.rectangle([0, 0, 64, 2], fill=shade(c, 0.6))
    return T.weather(img, rng, dirt=0.3, streaks=False)


def trzepak(sc, x, y):
    c = solid(sc, (70, 90, 120))
    for yy in (y, y + 2.5):
        G.box(sc, x - 0.05, yy - 0.05, 0, x + 0.05, yy + 0.05, 1.6, c)
    G.box(sc, x - 0.05, y - 0.05, 1.55, x + 0.05, y + 2.55, 1.62, c)
    G.box(sc, x - 0.05, y - 0.05, 1.0, x + 0.05, y + 2.55, 1.05, c)


def garaze(sc, rng, x0, y0, n=8, axis="x"):
    w = 3.0
    img = Image.new("RGB", (int(n * w * 20), 50), (120, 125, 120))
    d = ImageDraw.Draw(img)
    for i in range(n):
        c = jitter([(110, 115, 110), (130, 90, 60), (80, 100, 130), (140, 140, 70)][rng.integers(0, 4)], rng, 15)
        d.rectangle([i * 60 + 4, 6, i * 60 + 56, 50], fill=c)
        for yy in range(9, 50, 4):
            d.line([(i * 60 + 4, yy), (i * 60 + 56, yy)], fill=shade(c, 0.8))
    T.graffiti(d, (4, 10, img.size[0] - 4, 48), rng, n=n // 2)
    t = sc.texture(T.weather(img, rng, dirt=0.3))
    side = solid(sc, (115, 118, 115))
    roof = solid(sc, (80, 82, 85))
    G.box(sc, x0, y0, 0, x0 + n * w, y0 + 6, 2.5, {"s": t, "e": side, "w": side, "n": side, "t": roof})
