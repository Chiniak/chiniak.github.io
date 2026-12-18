"""Narozny pub z cegly: neon z piwem, graffiti na roletach, smietniki. Asset na bialym tle + PNG z alfa.
Uzycie: python3 pub.py [seed]"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import textures as T
from textures import PPM, shade, jitter
import geometry as G
from render import Scene, render, grade, F_EMISSIVE, F_CATCHER, F_DOUBLE

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 5
rng = np.random.default_rng(SEED)

GREEN = (34, 62, 46)
GOLD = (205, 170, 85)
BRICK = (128, 58, 42)
STONE = (196, 186, 166)
H_WALL = 11.0
GF = 4.2
NAME = "PUB  POD  KOGUTEM"  # pusty = goly szyld (napis dorysowuje gra)
WIN_LIT = False  # noc: zapalone okna pubu
PROPS = True
# PL = True: polska piwiarnia/bar z lat 90. zamiast angielskiego pubu (tynk zamiast cegly,
# brazowa stolarka, firanki na cala wysokosc, kaseton "BAR", bez klimatyzatora i talerza)
PL = False
PLASTER = (150, 142, 128)

# obrys z incietym naroznikiem (wejscie na rogu)
FP = [(0, 0), (12, 0), (12, 7.8), (9.8, 10), (0, 10)]


def pub_window(d, x0, x1, H, rng, curtain=True):
    """Okno pubu w parterze (wspolrzedne w px, H = wysokosc obrazu)."""
    y0, y1 = H - 3.15 * PPM, H - 0.78 * PPM
    d.rectangle([x0, y0, x1, y1], fill=GREEN)
    gx0, gy0, gx1, gy1 = x0 + 5, y0 + 5, x1 - 5, y1 - 5
    T.glass(d, (gx0, gy0, gx1, gy1), rng, WIN_LIT)
    if PL:
        ty = gy0 + (gy1 - gy0) * 0.18
        d.line([(gx0, ty), (gx1, ty)], fill=GREEN, width=4)
        d.line([((gx0 + gx1) / 2, ty), ((gx0 + gx1) / 2, gy1)], fill=GREEN, width=3)
        if curtain:  # firanka: polprzezroczysty bialy tiul z falami
            ov = Image.new("RGBA", d._image.size, (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            od.rectangle([gx0 + 1, ty + 3, gx1 - 1, gy1 - 1], fill=(235, 232, 222, 120))
            for k in np.arange(gx0 + 2, gx1 - 1, 5):
                od.line([(k, ty + 3), (k, gy1 - 1)], fill=(255, 252, 240, 70), width=2)
            od.line([(gx0, ty + 4), (gx1, ty + 4)], fill=(200, 196, 186, 200), width=2)
            d._image.paste(Image.alpha_composite(d._image.convert("RGBA"), ov).convert(d._image.mode))
        d.rectangle([x0, y1, x1, H], fill=shade(GREEN, 0.8))
        return
    # naswietle u gory - drobne szybki
    ty = gy0 + (gy1 - gy0) * 0.22
    d.line([(gx0, ty), (gx1, ty)], fill=GREEN, width=4)
    for k in np.linspace(gx0, gx1, 6)[1:-1]:
        d.line([(k, gy0), (k, ty)], fill=GREEN, width=2)
    d.line([((gx0 + gx1) / 2, ty), ((gx0 + gx1) / 2, gy1)], fill=GREEN, width=4)
    if curtain:  # zazdrostka do polowy
        cy = gy0 + (gy1 - gy0) * 0.62
        d.rectangle([gx0 + 2, cy, gx1 - 2, gy1], fill=(196, 176, 140))
        for k in np.arange(gx0 + 3, gx1 - 2, 4):
            d.line([(k, cy), (k, gy1)], fill=(170, 150, 118))
        d.line([(gx0, cy), (gx1, cy)], fill=(120, 90, 50), width=2)
    # cokol z plycinami
    d.rectangle([x0, y1, x1, H], fill=shade(GREEN, 0.9))
    d.rectangle([x0 + 6, y1 + 6, x1 - 6, H - 6], outline=GOLD, width=1)


def pub_door(d, x0, x1, H, rng, color=GREEN):
    y0 = H - 3.15 * PPM
    if PL:
        d.rectangle([x0, y0, x1, H], fill=shade(color, 0.8))
        mid = (x0 + x1) / 2
        for a, b in ((x0 + 4, mid - 2), (mid + 2, x1 - 4)):
            d.rectangle([a, y0 + 6, b, H - 4], fill=color)
            T.glass(d, (a + 4, y0 + 12, b - 4, H - 0.9 * PPM), rng, WIN_LIT)
        for xx in (mid - 7, mid + 7):
            d.line([(xx, y0 + (H - y0) * 0.45), (xx, y0 + (H - y0) * 0.7)], fill=(170, 172, 168), width=3)
        return
    d.rectangle([x0, y0, x1, H], fill=shade(color, 0.85))
    mid = (x0 + x1) / 2
    for a, b in ((x0 + 4, mid - 2), (mid + 2, x1 - 4)):
        d.rectangle([a, y0 + 6, b, H - 4], fill=color)
        T.glass(d, (a + 5, y0 + 14, b - 5, y0 + (H - y0) * 0.55), rng)
        d.rectangle([a + 5, y0 + (H - y0) * 0.62, b - 5, H - 12], outline=GOLD, width=1)
    d.line([(mid - 6, y0 + (H - y0) * 0.58), (mid - 6, y0 + (H - y0) * 0.68)], fill=GOLD, width=3)
    d.line([(mid + 6, y0 + (H - y0) * 0.58), (mid + 6, y0 + (H - y0) * 0.68)], fill=GOLD, width=3)


def steel_door(d, x0, x1, H, rng):
    y0 = H - 2.3 * PPM
    d.rectangle([x0 - 4, y0 - 4, x1 + 4, H], fill=(70, 70, 72))
    d.rectangle([x0, y0, x1, H], fill=(118, 122, 120))
    for yy in np.arange(y0 + 8, H, 10):
        d.line([(x0 + 3, yy), (x1 - 3, yy)], fill=(105, 108, 106))
    d.rectangle([x1 - 10, y0 + (H - y0) * 0.5, x1 - 5, y0 + (H - y0) * 0.5 + 4], fill=(40, 40, 40))
    T.graffiti(d, (x0 + 2, y0 + 10, x1 - 2, H - 8), rng, n=2)
    # naklejki
    for _ in range(4):
        px, py = rng.uniform(x0, x1 - 8), rng.uniform(y0 + 10, H - 20)
        d.rectangle([px, py, px + 7, py + 5], fill=jitter((200, 200, 200), rng, 60))


def posters(d, x0, x1, y0, y1, rng, n=4):
    for _ in range(n):
        w, h = rng.uniform(0.45, 0.7) * PPM, rng.uniform(0.6, 0.9) * PPM
        if x1 - w <= x0 or y1 - h <= y0:
            continue
        px, py = rng.uniform(x0, x1 - w), rng.uniform(y0, y1 - h)
        c = jitter([(220, 210, 60), (210, 70, 60), (230, 230, 225), (70, 120, 190)][rng.integers(0, 4)], rng, 15)
        d.rectangle([px, py, px + w, py + h], fill=c)
        d.rectangle([px + 3, py + 4, px + w - 3, py + h * 0.35], fill=shade(c, 0.5))
        for k in range(3):
            yy = py + h * (0.5 + 0.13 * k)
            d.line([(px + 4, yy), (px + w - 4, yy)], fill=shade(c, 0.4), width=2)
        if rng.random() < 0.5:  # podarty rog
            d.polygon([(px + w, py + h), (px + w - 10, py + h), (px + w, py + h - 12)], fill=BRICK)


def glow(img, cx, cy, rx, ry, color, strength=0.55):
    """Poswiata neonu wypalona na scianie."""
    W, H = img.size
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(max(rx, ry) * 0.5))
    a = np.asarray(img).astype(np.float32)
    k = np.asarray(m).astype(np.float32)[..., None] / 255 * strength
    a = a + (np.array(color) - a * 0.3) * k
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def facade(w_m, kind, rng):
    """kind: 'front' (poludnie), 'side' (wschod, boczna uliczka), 'corner', 'back'."""
    W, H = int(w_m * PPM), int(H_WALL * PPM)
    img = T.plaster_wall(W, H, rng, PLASTER) if PL else T.brick_wall(W, H, rng, base=BRICK)
    d = ImageDraw.Draw(img)
    gy = H - GF * PPM
    # kamienny pas nad parterem + gzyms pod attyka
    d.rectangle([0, gy - 0.35 * PPM, W, gy], fill=STONE)
    d.rectangle([0, gy, W, gy + 0.06 * PPM], fill=shade(STONE, 0.55))
    d.rectangle([0, 0.0, W, 0.5 * PPM], fill=shade(PLASTER if PL else BRICK, 0.9))
    d.rectangle([0, 0.5 * PPM, W, 0.72 * PPM], fill=STONE)
    d.rectangle([0, 0.72 * PPM, W, 0.8 * PPM], fill=shade(STONE, 0.5))
    # pietra
    n = max(1, int(round(w_m / 2.6)))
    xs = [(i + 0.5) * W / n for i in range(n)]
    for f in range(2):
        top = gy - (f + 1) * 3.2 * PPM + 0.75 * PPM
        for i, x in enumerate(xs):
            if kind == "back" and rng.random() < 0.3:
                continue
            boarded = kind in ("side", "back") and rng.random() < 0.12
            T.window(d, x, top, 1.1, 1.7, rng, frame=(220, 218, 208), wall=STONE, deco="lintel", lit_p=0.04)
            if boarded:  # zabita dechami
                d.rectangle([x - 0.55 * PPM, top, x + 0.55 * PPM, top + 1.7 * PPM], fill=(120, 95, 65))
                for yy in np.arange(top + 4, top + 1.7 * PPM, 9):
                    d.line([(x - 0.55 * PPM, yy), (x + 0.55 * PPM, yy)], fill=(90, 70, 48), width=2)
    # parter
    if kind == "front":
        d.rectangle([0, gy + 0.08 * PPM, W, H], fill=GREEN)
        T.sign(d, (0.2 * PPM, gy + 0.15 * PPM, W - 0.2 * PPM, gy + 0.85 * PPM), NAME, GREEN, GOLD, rng,
               serif=True, border=GOLD)
        segs = np.linspace(0.25 * PPM, W - 0.25 * PPM, 4)
        pub_window(d, segs[0], segs[1] - 0.2 * PPM, H, rng)
        pub_window(d, segs[1] + 0.2 * PPM, segs[2] - 0.2 * PPM, H, rng)
        # trzecie okno: roleta opuszczona z graffiti
        x0, x1 = segs[2] + 0.2 * PPM, segs[3]
        pub_window(d, x0, x1, H, rng)
        T.roller_shutter(d, (x0, H - 3.15 * PPM, x1, H - 0.05 * PPM), rng, color=(146, 148, 146), tags=True, down=1.0)
        for x in segs:
            d.rectangle([x - 0.12 * PPM, gy + 0.9 * PPM, x + 0.12 * PPM, H], fill=shade(GREEN, 1.25))
            d.rectangle([x - 0.16 * PPM, gy + 0.9 * PPM, x + 0.16 * PPM, gy + 1.05 * PPM], fill=GOLD)
        img = glow(img, (segs[0] + segs[1]) / 2, H - 2.0 * PPM, 1.3 * PPM, 0.9 * PPM, (255, 60, 80))
    elif kind == "corner":
        d.rectangle([0, gy + 0.08 * PPM, W, H], fill=GREEN)
        T.sign(d, (0.15 * PPM, gy + 0.15 * PPM, W - 0.15 * PPM, gy + 0.85 * PPM), "BAR" if PL else "PUB", GREEN, GOLD, rng,
               serif=True, border=GOLD)
        pub_door(d, W / 2 - 0.85 * PPM, W / 2 + 0.85 * PPM, H, rng)
        d.rectangle([W / 2 - 1.0 * PPM, H - 0.1 * PPM, W / 2 + 1.0 * PPM, H], fill=(110, 105, 98))  # prog
        posters(d, 0.05 * PPM, W / 2 - 0.95 * PPM, H - 2.6 * PPM, H - 0.9 * PPM, rng, n=2)
        img = glow(img, W / 2, gy - 1.2 * PPM, 1.3 * PPM, 1.0 * PPM, (255, 70, 60), 0.6)
    elif kind == "side":
        d.rectangle([0, gy + 0.08 * PPM, W * 0.55, H], fill=GREEN)
        T.sign(d, (0.2 * PPM, gy + 0.15 * PPM, W * 0.55 - 0.1 * PPM, gy + 0.85 * PPM), "PIWO * BILARD * MECZE",
               GREEN, GOLD, rng, serif=True, border=GOLD)
        pub_window(d, 0.35 * PPM, W * 0.27, H, rng, curtain=False)
        pub_window(d, W * 0.29, W * 0.53, H, rng)
        T.roller_shutter(d, (W * 0.29, H - 3.15 * PPM, W * 0.53, H - 0.05 * PPM), rng, tags=True, down=0.55)
        img = glow(img, W * 0.15, H - 2.0 * PPM, 1.2 * PPM, 0.9 * PPM, (255, 200, 60))
        d = ImageDraw.Draw(img)
        # zaplecze: stalowe drzwi + zabezpieczone okno
        steel_door(d, W * 0.64, W * 0.64 + 1.0 * PPM, H, rng)
        T.window(d, W * 0.88, H - 3.0 * PPM, 0.9, 1.1, rng, wall=STONE, deco=None, lit_p=0)
        for k in np.arange(W * 0.88 - 0.45 * PPM, W * 0.88 + 0.45 * PPM, 5):  # kraty
            d.line([(k, H - 3.05 * PPM), (k, H - 1.85 * PPM)], fill=(40, 40, 40), width=1)
        T.graffiti(d, (W * 0.58, H - 1.7 * PPM, W - 5, H - 0.25 * PPM), rng, n=3)
    else:  # back
        steel_door(d, W * 0.3, W * 0.3 + 1.0 * PPM, H, rng)
        T.graffiti(d, (5, H - 1.8 * PPM, W - 5, H - 0.2 * PPM), rng, n=3)
    d = ImageDraw.Draw(img)
    if kind in ("front", "side"):
        posters(d, W * 0.02, W * 0.98, gy - 2.9 * PPM, gy - 0.9 * PPM, rng, n=0)
    return T.weather(img, rng, dirt=0.25)


def neon_tex(text=None, mug=False, color=(255, 70, 90), w=200, h=80):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if mug:
        y = (230, 190, 50, 255); wh = (245, 245, 235, 255)
        d.rounded_rectangle([w * 0.25, h * 0.25, w * 0.65, h * 0.92], radius=6, outline=y, width=5)
        d.arc([w * 0.55, h * 0.38, w * 0.85, h * 0.78], -90, 90, fill=y, width=5)
        for cx in (0.3, 0.42, 0.54, 0.62):
            d.ellipse([w * cx - 9, h * 0.08, w * cx + 9, h * 0.32], outline=wh, width=4)
        for k in (0.4, 0.5):
            d.line([(w * k, h * 0.4), (w * k, h * 0.82)], fill=y, width=3)
    else:
        f = T.font(T.FONT_B, h * 0.8)
        while f.getlength(text) > w * 0.92:
            f = T.font(T.FONT_B, f.size - 2)
        for wdt, c in ((5, color + (255,)), (2, (255, 225, 230, 255))):
            d.text((w / 2, h / 2), text, font=f, fill=(0, 0, 0, 0), stroke_width=wdt, stroke_fill=c, anchor="mm")
    return img


def neon_box_tex(rng):
    """Skrzynka-kaseton 'PUB' (w PL: 'BAR') z neonem (front)."""
    img = Image.new("RGB", (160, 100), (22, 22, 26))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 159, 99], outline=(60, 60, 64), width=4)
    f = T.font(T.FONT_B, 62)
    for wdt, c in ((7, (140, 20, 40)), (4, (255, 60, 80)), (1, (255, 220, 225))):
        d.text((80, 52), "BAR" if PL else "PUB", font=f, fill=(22, 22, 26), stroke_width=wdt, stroke_fill=c, anchor="mm")
    return img


def plastic_tex(color, rng, text=None):
    img = Image.new("RGB", (60, 60), color)
    d = ImageDraw.Draw(img)
    for x in range(4, 60, 9):
        d.line([(x, 0), (x, 60)], fill=shade(color, 0.85), width=2)
    if text:
        d.text((30, 30), text, font=T.font(T.FONT_B, 14), fill=(230, 230, 230), anchor="mm")
    return T.weather(img, rng, dirt=0.3, streaks=False)


def build(sc, rng, ox=0.0, oy=0.0, with_ground=True):
    def P(x, y):
        return (x + ox, y + oy)
    fp = [P(*p) for p in FP]
    lens = [np.linalg.norm(np.subtract(fp[(i + 1) % 5], fp[i])) for i in range(5)]
    kinds = ["back", "side", "corner", "front", "back"]
    texs = [sc.texture(facade(lens[i], kinds[i], rng)) for i in range(5)]
    G.walls_loop(sc, fp, 0.0, H_WALL, texs)
    # attyka + gzyms (wysunieta, obrys przesuniety)
    stone = sc.texture(T.weather(Image.new("RGB", (64, 64), STONE), rng, dirt=0.1, streaks=False), wrap=True)
    brick = sc.texture(T.brick_wall(160, 160, rng, base=BRICK), wrap=True)
    wall_t = sc.texture(T.plaster_wall(160, 160, rng, PLASTER), wrap=True) if PL else brick
    cor = G.offset_poly(fp, 0.28)
    G.prism(sc, cor, H_WALL - 0.55, H_WALL - 0.3, stone, stone, side_tile=1.0)
    par = G.offset_poly(fp, 0.05)
    G.prism(sc, par, H_WALL - 0.3, H_WALL + 0.6, wall_t, None, side_tile=4.0)
    G.prism(sc, G.offset_poly(fp, 0.12), H_WALL + 0.6, H_WALL + 0.72, stone, None, side_tile=1.0)
    inner = G.offset_poly(fp, -0.35)
    G.ring(sc, G.offset_poly(fp, 0.12), inner, H_WALL + 0.72, stone, 1.0)
    G.walls_loop(sc, inner[::-1], H_WALL + 0.6, H_WALL + 0.72, [(stone, 1.0, 1.0)] * len(inner))
    tar = sc.texture(T.roof_tar(rng), wrap=True)
    G.cap(sc, inner, H_WALL + 0.1, tar, 6.0)
    # wewnetrzna strona attyki (widac z gory)
    inner_rev = inner[::-1]
    G.walls_loop(sc, inner_rev, H_WALL + 0.1, H_WALL + 0.6, [(wall_t, 4.0, 0.5 / 4.0)] * len(inner_rev))
    # na dachu: kominy, wentylacja, antena, talerz
    ch_top = sc.texture(Image.new("RGB", (16, 16), (50, 48, 46)), wrap=True)
    G.chimney(sc, ox + 2.0, oy + 2.0, H_WALL, H_WALL + 2.2, brick, ch_top)
    G.chimney(sc, ox + 7.5, oy + 1.6, H_WALL, H_WALL + 1.9, brick, ch_top, s=0.9)
    metal = sc.texture(T.weather(Image.new("RGB", (64, 64), (150, 152, 150)), rng, dirt=0.2), wrap=True)
    G.box(sc, ox + 4.0, oy + 5.0, H_WALL + 0.1, ox + 5.6, oy + 6.2, H_WALL + 1.0, metal, tile=1.0)
    G.box(sc, ox + 9.0, oy + 4.2, H_WALL + 0.1, ox + 9.5, oy + 4.7, H_WALL + 0.9, metal, tile=1.0)
    G.box(sc, ox + 2.8, oy + 7.0, H_WALL + 0.1, ox + 2.9, oy + 7.1, H_WALL + 3.2, metal)  # maszt anteny
    for zz in (H_WALL + 2.4, H_WALL + 2.9):
        G.box(sc, ox + 2.2, oy + 7.02, zz, ox + 3.5, oy + 7.08, zz + 0.05, metal)
    dark = sc.texture(Image.new("RGB", (8, 8), (40, 40, 42)), wrap=True)
    # rynny / rury spustowe
    for (x, y) in (P(12.05, 0.2), P(-0.15, 9.8), P(9.6, 10.05)):
        G.box(sc, x, y, 0.0, x + 0.12, y + 0.12, H_WALL - 0.3, dark)
    # klimatyzator na scianie wschodniej + talerz satelitarny (nie w Polsce lat 90.)
    if not PL:
        _ac_dish(sc, ox, oy, metal, dark)
    _rest(sc, rng, ox, oy, P, dark, with_ground)


def _ac_dish(sc, ox, oy, metal, dark):
    G.box(sc, ox + 12.0, oy + 2.0, 5.2, ox + 12.35, oy + 2.9, 5.8, metal, tile=1.0)
    white = sc.texture(Image.new("RGB", (8, 8), (200, 200, 196)), wrap=True)
    G.cylinder(sc, ox + 12.25, oy + 4.6, 0.35, 8.2, 8.25, white, white, n=12)
    G.box(sc, ox + 12.0, oy + 4.55, 8.0, ox + 12.25, oy + 4.65, 8.25, dark)


def _rest(sc, rng, ox, oy, P, dark, with_ground):
    # neon 'PIWO' w oknie frontu, kufel w oknie bocznym, kaseton PUB nad drzwiami
    p_neon = sc.texture(neon_tex("PIWO", color=(255, 60, 90)))
    G.panel(sc, (ox + 2.95, oy + 10), (ox + 0.6, oy + 10), 1.9, 2.75, p_neon, flags=F_EMISSIVE, out=0.03)
    m_neon = sc.texture(neon_tex(mug=True, w=120, h=120))
    G.panel(sc, (ox + 12, oy + 6.1), (ox + 12, oy + 7.2), 1.6, 2.7, m_neon, flags=F_EMISSIVE, out=0.03)
    box_t = sc.texture(neon_box_tex(rng))
    # kaseton PUB z neonem nad wejsciem na scietym rogu
    a = np.array(P(12, 7.8)); b = np.array(P(9.8, 10))
    mid = (a + b) / 2
    nrm = np.array([1, 1]) / np.sqrt(2)
    t = (b - a) / np.linalg.norm(b - a)
    c0, c1 = mid - t * 0.8, mid + t * 0.8
    G.prism(sc, [tuple(c0), tuple(c1), tuple(c1 + nrm * 0.22), tuple(c0 + nrm * 0.22)], 4.4, 5.05, dark, dark)
    G.panel(sc, c0, c1, 4.42, 5.03, box_t, flags=F_EMISSIVE, out=0.235)
    # rog: lampa nad drzwiami
    G.box(sc, mid[0] + 0.0, mid[1] + 0.0, 3.6, mid[0] + 0.25, mid[1] + 0.25, 3.75, dark)

    if with_ground:
        ground(sc, rng, ox, oy)
    if PROPS:
        props(sc, rng, ox, oy)


def ground(sc, rng, ox, oy):
    sl = sc.texture(T.slabs(rng, base=(150, 147, 140)), wrap=True)
    curb = sc.texture(T.weather(Image.new("RGB", (64, 32), (170, 166, 158)), rng, dirt=0, streaks=False), wrap=True)
    # chodnik (plyty) z kraweznikiem
    G.box(sc, ox - 1.0, oy - 1.0, 0.0, ox + 15.5, oy + 13.5, 0.15,
          {"n": curb, "e": curb, "s": curb, "w": curb, "t": sl}, tile=4.0)
    asph = sc.texture(T.asphalt(rng), wrap=True)
    # pas jezdni przy kraweznikach (z wolnym brzegiem)
    G.cap(sc, [(ox + 15.5, oy - 1.0), (ox + 18.5, oy - 1.0), (ox + 18.5, oy + 16.5), (ox + 15.5, oy + 16.5)], 0.0, asph, 8.0)
    G.cap(sc, [(ox - 1.0, oy + 13.5), (ox + 15.5, oy + 13.5), (ox + 15.5, oy + 16.5), (ox - 1.0, oy + 16.5)], 0.0, asph, 8.0)
    # niewidzialna ziemia lapiaca cien dookola
    G.cap(sc, [(ox - 8, oy - 8), (ox + 26, oy - 8), (ox + 26, oy + 26), (ox - 8, oy + 26)], -0.01,
          sc.texture(Image.new("RGB", (4, 4), (255, 255, 255))), 8.0, flags=F_CATCHER)


def props(sc, rng, ox, oy):
    z = 0.15
    green_bin = sc.texture(plastic_tex((48, 92, 60), rng, "MPO"), wrap=True)
    grey_bin = sc.texture(plastic_tex((90, 94, 96), rng), wrap=True)
    brown_bin = sc.texture(plastic_tex((95, 70, 45), rng, "BIO"), wrap=True)
    lid = sc.texture(Image.new("RGB", (8, 8), (40, 44, 42)), wrap=True)
    cont = sc.texture(plastic_tex((128, 132, 128), rng), wrap=True)
    # duzy kontener 1100 l z uchylona klapa
    x, y = ox + 13.3, oy + 0.3
    G.box(sc, x, y, z + 0.2, x + 1.4, y + 1.2, z + 1.3, cont, tile=1.0)
    G.box(sc, x - 0.03, y - 0.03, z + 1.3, x + 1.43, y + 1.23, z + 1.38, lid)
    dark = sc.texture(Image.new("RGB", (8, 8), (28, 28, 28)), wrap=True)
    for (wx, wy) in ((x + 0.1, y + 0.1), (x + 1.1, y + 0.1), (x + 0.1, y + 0.9), (x + 1.1, y + 0.9)):
        G.box(sc, wx, wy, z, wx + 0.2, wy + 0.2, z + 0.2, dark)
    # pojemniki na kolkach
    for i, (t, dx) in enumerate(((green_bin, 0.0), (grey_bin, 0.75), (brown_bin, 1.5))):
        bx, by = ox + 12.45, oy + 3.0 + dx
        if bx > ox + 13.6:
            continue
        G.box(sc, bx, by, z, bx + 0.7, by + 0.62, z + 1.0, t, tile=1.0)
        G.box(sc, bx - 0.03, by - 0.03, z + 1.0, bx + 0.75, by + 0.65, z + 1.06, lid)
    # worki ze smieciami
    bag = sc.texture(T.weather(Image.new("RGB", (32, 32), (30, 30, 34)), rng, dirt=0, streaks=False, grain=0.2), wrap=True)
    for _ in range(6):
        bx, by = ox + 12.7 + rng.uniform(0, 1.4), oy + 1.6 + rng.uniform(0, 0.25)
        G.pyramid(sc, bx, by, z, rng.uniform(0.3, 0.42), rng.uniform(0.45, 0.65), bag, tile=1.0, n=6,
                  rot=rng.uniform(0, 1))
    # metalowy kosz uliczny przy wejsciu
    galv = sc.texture(T.weather(Image.new("RGB", (64, 64), (140, 142, 138)), rng, dirt=0.2), wrap=True)
    cx, cy = ox + 13.2, oy + 11.8
    G.cylinder(sc, cx, cy, 0.28, z, z + 0.85, galv, dark, n=12, su=3)
    # skrzynki po piwie
    crate_r = sc.texture(plastic_tex((180, 40, 35), rng, "PIWO"), wrap=True)
    crate_y = sc.texture(plastic_tex((200, 160, 30), rng), wrap=True)
    for i in range(4):
        t = crate_r if i % 2 == 0 else crate_y
        G.box(sc, ox + 12.3, oy + 0.15 + (i // 2) * 0.45, z + (i % 2) * 0.3,
              ox + 12.7, oy + 0.55 + (i // 2) * 0.45, z + 0.3 + (i % 2) * 0.3, t, tile=0.4)
    # rozdeptane kartony
    card = sc.texture(T.weather(Image.new("RGB", (32, 32), (160, 128, 85)), rng, dirt=0, streaks=False), wrap=True)
    G.cap(sc, [(ox + 13.0, oy + 2.4), (ox + 13.9, oy + 2.3), (ox + 14.0, oy + 3.1), (ox + 13.1, oy + 3.2)], z + 0.02,
          card, 1.0)
    # latarnia
    lamp = sc.texture(Image.new("RGB", (8, 8), (48, 54, 52)), wrap=True)
    lx, ly = ox + 3.0, oy + 13.0
    G.box(sc, lx - 0.08, ly - 0.08, z, lx + 0.08, ly + 0.08, z + 6.0, lamp)
    G.box(sc, lx - 0.05, ly - 0.05, z + 5.9, lx + 0.05, ly + 1.1, z + 6.0, lamp)
    G.box(sc, lx - 0.18, ly + 0.85, z + 5.75, lx + 0.18, ly + 1.35, z + 5.95, lamp)
    # pacholki
    for k in range(3):
        G.cylinder(sc, ox + 14.9, oy + 9.0 - k * 1.6, 0.09, z, z + 0.8, lamp, lamp, n=8)


if __name__ == "__main__":
    sc = Scene()
    build(sc, rng)
    print("trojkatow:", len(sc.V))
    img = render(sc, K=30, ss=2, ao_dirs=10, transparent=True, margin=30)
    img = grade(img, sat=0.82, contrast=1.08)
    a = np.asarray(img.getchannel("A"))
    ys, xs = np.nonzero(a > 10)
    img = img.crop((max(xs.min() - 20, 0), max(ys.min() - 20, 0), xs.max() + 20, ys.max() + 20))
    img.save(f"pub_{SEED}_alfa.png")
    white = Image.new("RGBA", img.size, (255, 255, 255, 255))
    white.alpha_composite(img)
    white.convert("RGB").save(f"pub_{SEED}_biale_tlo.png")
    print("ok", img.size)
