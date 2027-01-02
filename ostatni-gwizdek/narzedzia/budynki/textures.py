"""Proceduralne tekstury: elewacje kamienic, cegla, okna, witryny, szyldy, rolety z graffiti,
dachy, nawierzchnie. Rozdzielczosc: PPM pikseli na metr."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PPM = 40
NIGHT = None      # tryb nocny: prawdopodobienstwo zapalonego okna
SHOP_LIT = False  # tryb nocny: oswietlone witryny
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_COND = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"

PLASTER = {
    "krem": (222, 207, 172), "ochra": (205, 165, 98), "losos": (200, 138, 112),
    "zielen": (163, 182, 142), "blekit": (156, 176, 190), "szary": (170, 165, 155),
    "zolty": (220, 190, 108), "roz": (208, 160, 152), "bialy": (216, 213, 203),
    "terakota": (172, 96, 72), "brudny": (150, 142, 128), "mieta": (175, 196, 178),
}


def font(path, size):
    try:
        return ImageFont.truetype(path, max(6, int(size)))
    except OSError:
        return ImageFont.load_default()


def noise(w, h, scale, rng):
    """Szum wartosci (gladki) w zakresie ~[-1,1]."""
    sw, sh = max(2, int(w / scale) + 2), max(2, int(h / scale) + 2)
    n = Image.fromarray((rng.random((sh, sw)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(n).astype(np.float32) / 127.5 - 1


def weather(img, rng, dirt=0.18, streaks=True, grain=0.035):
    """Brud, zacieki, ziarno - starzenie elewacji."""
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255.0
    h, w = a.shape[:2]
    n1 = noise(w, h, 60, rng); n2 = noise(w, h, 12, rng)
    g = rng.standard_normal((h, w)).astype(np.float32)
    f = 1 + 0.06 * n1 + 0.04 * n2 + grain * g
    yy = np.linspace(0, 1, h)[:, None]
    f *= 1 - dirt * (yy ** 6) - dirt * 0.5 * np.exp(-yy * 25)  # brud przy ziemi i pod okapem
    if streaks:
        st = np.zeros((h, w), np.float32)
        for _ in range(int(w / 25)):
            x = rng.integers(0, w); y0 = rng.integers(0, h); L = rng.integers(h // 10, h // 3)
            wd = rng.integers(2, 7)
            st[y0:y0 + L, x:x + wd] += np.linspace(0.12, 0, min(L, h - y0))[:, None] * rng.uniform(0.4, 1)
        st = np.asarray(Image.fromarray((np.clip(st, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))) / 255.0
        f *= 1 - st
    a = np.clip(a * f[..., None], 0, 1)
    out = Image.fromarray((a * 255).astype(np.uint8))
    if img.mode == "RGBA":
        out.putalpha(img.getchannel("A"))
    return out


def shade(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


def jitter(c, rng, amt=12):
    return tuple(int(max(0, min(255, v + rng.integers(-amt, amt + 1)))) for v in c)


# ---------------------------------------------------------------- sciany

def brick_wall(w, h, rng, base=(140, 66, 48), mortar=(150, 140, 125), bw=0.42, bh=0.14):
    img = Image.new("RGB", (w, h), mortar)
    d = ImageDraw.Draw(img)
    pw, ph = bw * PPM, bh * PPM
    rows = int(h / ph) + 2
    for r in range(rows):
        off = (pw / 2) * (r % 2)
        y = h - (r + 1) * ph
        x = -off
        while x < w:
            c = jitter(shade(base, rng.uniform(0.82, 1.12)), rng, 8)
            if rng.random() < 0.04:
                c = shade(base, 0.6)  # przypalona cegla
            d.rectangle([x + 1, y + 1, x + pw - 1, y + ph - 1], fill=c)
            x += pw
    return img


def plaster_wall(w, h, rng, color):
    img = Image.new("RGB", (w, h), color)
    return img


def concrete_panels(w, h, rng, color=(160, 158, 150), pw=3.0, ph=3.0):
    img = Image.new("RGB", (w, h), color)
    d = ImageDraw.Draw(img)
    for x in np.arange(0, w, pw * PPM):
        d.line([(x, 0), (x, h)], fill=shade(color, 0.7), width=2)
    for y in np.arange(h, 0, -ph * PPM):
        d.line([(0, y), (w, y)], fill=shade(color, 0.7), width=2)
    for _ in range(int(w * h / 4000)):
        x, y = rng.integers(0, w), rng.integers(0, h)
        d.point((x, y), fill=shade(color, rng.uniform(0.8, 1.1)))
    return img


# ---------------------------------------------------------------- okna

def glass(d, box, rng, lit=False, curtain=None):
    x0, y0, x1, y1 = box
    if lit == "shop":
        top, bot = (246, 222, 156), (236, 170, 96)
    elif lit and NIGHT is not None:
        top, bot = (255, 214, 120), (250, 160, 64)
    elif lit:
        top, bot = (230, 205, 140), (190, 150, 90)
    else:
        top, bot = (98, 118, 135), (38, 46, 58)
    h = max(1, int(y1 - y0))
    for i in range(h):
        t = i / h
        c = tuple(int(top[k] * (1 - t) + bot[k] * t) for k in range(3))
        d.line([(x0, y0 + i), (x1, y0 + i)], fill=c)
    refl = rng.uniform(0.1, 0.5)  # losowane zawsze, zeby wersja nocna miala ten sam uklad co dzienna
    if not lit:  # odblask po skosie, przyciety do szyby
        wdt = x1 - x0
        sx = x0 + wdt * refl
        for i in range(h):
            a = sx - wdt * 0.4 * i / h
            if a + wdt * 0.25 > x0:
                d.line([(max(x0, a), y0 + i), (min(x1, a + wdt * 0.25), y0 + i)], fill=(120, 140, 155))
        d.rectangle([x0, y0, x1, y1], outline=None)
    if curtain:
        cw = (x1 - x0) * rng.uniform(0.18, 0.3)
        d.rectangle([x0, y0, x0 + cw, y1], fill=curtain)
        d.rectangle([x1 - cw, y0, x1, y1], fill=curtain)


def window(d, cx, y_top, w_m, h_m, rng, frame=(225, 222, 210), wall=(200, 190, 170), deco="lintel",
           arch=False, shutters=None, pointed=False, panes=4, lit_p=0.06, sill=True):
    w, h = w_m * PPM, h_m * PPM
    x0, y0, x1, y1 = cx - w / 2, y_top, cx + w / 2, y_top + h
    fw = max(2, int(0.07 * PPM))
    reveal = shade(wall, 0.55)
    # obramienie (opaska) jasniejsza
    if deco in ("frame", "pediment", "lintel", "rich"):
        b = 0.12 * PPM
        d.rectangle([x0 - b, y0 - b, x1 + b, y1 + b * 0.3], fill=shade(wall, 1.12))
    if arch or pointed:
        r = w / 2
        if pointed:
            pts = [(x0, y0 + r)]
            for t in np.linspace(0, 1, 12):
                a = np.pi * (1 - t)
                pts.append((cx + (w / 2) * np.cos(a) * (1 - 0.0), y0 + r - r * 1.6 * np.sin(a) * (0.5 + 0.5 * np.sin(a))))
            pts.append((x1, y0 + r)); pts += [(x1, y1), (x0, y1)]
            d.polygon(pts, fill=reveal)
            inner = [(px + (fw if px < cx else -fw) * 0.8, py + fw) for px, py in pts]
            d.polygon(inner, fill=(40, 48, 60))
        else:
            d.pieslice([x0, y0, x1, y0 + w], 180, 360, fill=reveal)
            d.rectangle([x0, y0 + r, x1, y1], fill=reveal)
    else:
        d.rectangle([x0, y0, x1, y1], fill=reveal)
    gx0, gy0, gx1, gy1 = x0 + fw * 1.6, y0 + fw * 1.6, x1 - fw * 0.6, y1 - fw * 0.6
    curtain = jitter((200, 190, 170), rng, 30) if rng.random() < 0.35 else None
    lit = rng.random() < (NIGHT if (NIGHT is not None and lit_p > 0) else lit_p)
    if pointed:
        pass
    elif arch:
        r = (gx1 - gx0) / 2
        tmp = Image.new("L", (int(x1 - x0 + 4), int(y1 - y0 + 4)), 0)
        glass(d, (gx0, gy0 + r * 0.6, gx1, gy1), rng, lit, curtain)
        d.pieslice([gx0, gy0, gx1, gy0 + 2 * r], 180, 360, fill=(70, 86, 102))
        d.rectangle([gx0, gy0 + r - 1, gx1, gy0 + r + fw * 0.6], fill=frame)
    else:
        glass(d, (gx0, gy0, gx1, gy1), rng, lit, curtain)
    if not pointed:
        # rama i szprosy
        d.rectangle([gx0, gy0, gx1, gy1], outline=frame, width=fw)
        mx = (gx0 + gx1) / 2
        d.line([(mx, gy0 + (0 if not arch else (gx1 - gx0) / 2)), (mx, gy1)], fill=frame, width=fw)
        if panes >= 4:
            ty = gy0 + (gy1 - gy0) * 0.33 + (0 if not arch else (gx1 - gx0) * 0.3)
            d.line([(gx0, ty), (gx1, ty)], fill=frame, width=fw)
        # cien od wneki (gora + lewa)
        d.rectangle([gx0, gy0, gx1, gy0 + fw * 1.2], fill=shade(reveal, 0.7))
    else:
        # witraz - kolorowe plamki
        for _ in range(int(w * h / 18)):
            px = rng.uniform(x0 + fw, x1 - fw); py = rng.uniform(y0 + w * 0.6, y1 - fw)
            c = [(130, 40, 40), (40, 60, 130), (150, 130, 50), (40, 100, 70), (60, 60, 90)][rng.integers(0, 5)]
            d.rectangle([px, py, px + 2, py + 2], fill=c)
        for k in range(1, 4):
            yy = y0 + w * 0.6 + (y1 - y0 - w * 0.6) * k / 4
            d.line([(x0 + fw, yy), (x1 - fw, yy)], fill=(70, 70, 70), width=1)
        d.line([(cx, y0 + w * 0.2), (cx, y1)], fill=(110, 100, 90), width=max(1, fw // 2))
    if sill:
        d.rectangle([x0 - 0.06 * PPM, y1, x1 + 0.06 * PPM, y1 + 0.08 * PPM], fill=shade(wall, 1.2))
        d.rectangle([x0 - 0.06 * PPM, y1 + 0.08 * PPM, x1 + 0.06 * PPM, y1 + 0.13 * PPM], fill=shade(wall, 0.7))
    if deco == "pediment":
        d.polygon([(x0 - 0.2 * PPM, y0 - 0.15 * PPM), (x1 + 0.2 * PPM, y0 - 0.15 * PPM), (cx, y0 - 0.55 * PPM)],
                  fill=shade(wall, 1.15), outline=shade(wall, 0.75))
    elif deco in ("lintel", "rich"):
        d.rectangle([x0 - 0.18 * PPM, y0 - 0.3 * PPM, x1 + 0.18 * PPM, y0 - 0.15 * PPM], fill=shade(wall, 1.15))
        d.rectangle([x0 - 0.18 * PPM, y0 - 0.15 * PPM, x1 + 0.18 * PPM, y0 - 0.1 * PPM], fill=shade(wall, 0.7))
        if deco == "rich":
            d.ellipse([cx - 0.15 * PPM, y0 - 0.62 * PPM, cx + 0.15 * PPM, y0 - 0.32 * PPM], fill=shade(wall, 1.2),
                      outline=shade(wall, 0.8))
    if shutters:
        sw = w * 0.48
        for sx in (x0 - sw - 1, x1 + 1):
            d.rectangle([sx, y0, sx + sw, y1], fill=shutters)
            for yy in np.arange(y0 + 3, y1, 4):
                d.line([(sx + 2, yy), (sx + sw - 2, yy)], fill=shade(shutters, 0.75))


# ---------------------------------------------------------------- parter: witryny, szyldy, rolety

def sign(d, box, text, bg, fg, rng, serif=False, border=None):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=bg)
    if border:
        d.rectangle(box, outline=border, width=2)
    h = y1 - y0
    size = h * 0.72
    f = font(FONT_SERIF if serif else FONT_B, size)
    while f.getlength(text) > (x1 - x0) * 0.92 and size > 6:
        size -= 1
        f = font(FONT_SERIF if serif else FONT_B, size)
    tw = f.getlength(text)
    d.text(((x0 + x1) / 2 - tw / 2, (y0 + y1) / 2), text, font=f, fill=fg, anchor="lm")


def graffiti(d, box, rng, n=3):
    x0, y0, x1, y1 = box
    cols = [(220, 60, 60), (60, 160, 220), (240, 220, 60), (60, 200, 90), (230, 230, 230), (200, 80, 200), (20, 20, 20),
            (255, 140, 30)]
    words = ["KSW", "HOOL", "ULTRAS", "RKS", "RYJEK", "ZOMBI", "OI!", "ZGODA", "JP", "KIBICE", "DUMA", "1906",
             "BRUM", "MKS", "TAG", "WIOCHA", "UFO", "KOSA"]
    for _ in range(n):
        c = cols[rng.integers(0, len(cols))]; c2 = cols[rng.integers(0, len(cols))]
        bw, bh = x1 - x0, y1 - y0
        size = rng.uniform(0.28, 0.6) * bh
        f = font(FONT_B, size)
        txt = words[rng.integers(0, len(words))]
        tx = rng.uniform(x0, max(x0 + 1, x1 - f.getlength(txt)))
        ty = rng.uniform(y0 + size * 0.5, max(y0 + size * 0.6, y1 - size * 0.5))
        # obrys (bubble) + wypelnienie
        for ox in (-2, 0, 2):
            for oy in (-2, 0, 2):
                d.text((tx + ox, ty + oy), txt, font=f, fill=c2, anchor="lm")
        d.text((tx, ty), txt, font=f, fill=c, anchor="lm")
    for _ in range(n * 2):  # bazgroly / tagi
        c = cols[rng.integers(0, len(cols))]
        pts = []
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        for _ in range(rng.integers(4, 9)):
            x += rng.normal(0, 6); y += rng.normal(0, 4)
            pts.append((x, y))
        d.line(pts, fill=c, width=2)


def roller_shutter(d, box, rng, color=(150, 150, 148), tags=True, down=1.0):
    x0, y0, x1, y1 = box
    yb = y0 + (y1 - y0) * down
    d.rectangle([x0, y0 - 0.25 * PPM, x1, y0], fill=shade(color, 0.8))  # skrzynka rolety
    d.rectangle([x0, y0, x1, yb], fill=color)
    for yy in np.arange(y0, yb, 0.09 * PPM):
        d.line([(x0, yy), (x1, yy)], fill=shade(color, 0.72))
        d.line([(x0, yy + 1), (x1, yy + 1)], fill=shade(color, 1.1))
    if tags:
        graffiti(d, (x0 + 3, y0 + 3, x1 - 3, yb - 3), rng, n=int(max(1, (x1 - x0) / 60)))
    d.rectangle([x0, yb - 3, x1, yb], fill=shade(color, 0.5))


def shopfront(d, x0, x1, y0, y1, rng, wall, text, sign_bg, sign_fg, door_side=None, frame=(60, 50, 40),
              shutter=0.0, tags=False, serif=False):
    """Witryna sklepu: szyld u gory, szyby, drzwi. y0 = gora parteru (pod szyld), y1 = ziemia."""
    sh = 0.55 * PPM
    sign(d, (x0, y0, x1, y0 + sh), text, sign_bg, sign_fg, rng, serif=serif)
    gy0 = y0 + sh + 0.12 * PPM
    gy1 = y1 - 0.45 * PPM
    d.rectangle([x0, gy0, x1, y1], fill=frame)
    w = x1 - x0
    dw = 1.0 * PPM
    if door_side is None:
        door_side = "r" if rng.random() < 0.5 else "l"
    if door_side == "r":
        dx0, dx1 = x1 - dw - 0.1 * PPM, x1 - 0.1 * PPM
        wx0, wx1 = x0 + 0.1 * PPM, dx0 - 0.12 * PPM
    else:
        dx0, dx1 = x0 + 0.1 * PPM, x0 + 0.1 * PPM + dw
        wx0, wx1 = dx1 + 0.12 * PPM, x1 - 0.1 * PPM
    glass(d, (wx0, gy0 + 3, wx1, gy1), rng, "shop" if SHOP_LIT else False)
    # towar za szyba
    for _ in range(int((wx1 - wx0) / 8)):
        px = rng.uniform(wx0 + 3, wx1 - 6); py = rng.uniform(gy1 - 0.6 * PPM, gy1 - 4)
        d.rectangle([px, py, px + rng.integers(3, 7), gy1 - 2], fill=jitter((150, 120, 90), rng, 60))
    d.rectangle([wx0, gy1, wx1, y1 - 0.08 * PPM], fill=shade(frame, 1.3))  # cokol
    glass(d, (dx0 + 3, gy0 + 3, dx1 - 3, y1), rng, "shop" if SHOP_LIT else False)
    d.rectangle([dx0, gy0, dx1, y1], outline=frame, width=4)
    d.line([(dx1 - 8, (gy0 + y1) / 2), (dx1 - 8, (gy0 + y1) / 2 + 10)], fill=(200, 190, 120), width=2)
    if shutter > 0:
        roller_shutter(d, (wx0, gy0, wx1, y1 - 0.1 * PPM), rng, tags=tags, down=shutter)


def gate(d, cx, y1, rng, wall, w_m=2.4, h_m=3.6, color=(70, 55, 40)):
    w, h = w_m * PPM, h_m * PPM
    x0, x1, y0 = cx - w / 2, cx + w / 2, y1 - h
    d.rectangle([x0 - 0.2 * PPM, y0 - 0.2 * PPM, x1 + 0.2 * PPM, y1], fill=shade(wall, 1.12))
    d.pieslice([x0, y0, x1, y0 + w], 180, 360, fill=shade(wall, 0.4))
    d.rectangle([x0, y0 + w / 2, x1, y1], fill=color)
    d.pieslice([x0 + 6, y0 + 6, x1 - 6, y0 + w - 6], 180, 360, fill=shade(color, 0.7))
    d.line([(cx, y0 + w / 2), (cx, y1)], fill=shade(color, 0.6), width=3)
    for k in range(1, 4):
        yy = y0 + w / 2 + (h - w / 2) * k / 4
        d.line([(x0 + 4, yy), (x1 - 4, yy)], fill=shade(color, 0.75), width=2)
    graffiti(d, (x0 + 4, y1 - 1.4 * PPM, x1 - 4, y1 - 0.2 * PPM), rng, n=1)


# ---------------------------------------------------------------- pelna elewacja kamienicy

def tenement_facade(w_m, floors, rng, style, ground="shop", ground_text="SKLEP", sign_bg=(40, 60, 110),
                    sign_fg=(240, 230, 200), gable=False, firewall=False):
    """Zwraca (obraz, wysokosc_m). style: dict(wall, brick, deco, frame, shutters, arch_top)."""
    gh = 4.2
    fh = 3.3
    h_m = gh + floors * fh + 0.9
    W, H = int(w_m * PPM), int(h_m * PPM)
    wall = style["wall"]
    if style.get("brick"):
        img = brick_wall(W, H, rng, base=style.get("brick_col", (140, 66, 48)))
    else:
        img = plaster_wall(W, H, rng, wall)
    d = ImageDraw.Draw(img)
    if firewall:
        # slepa sciana szczytowa: wyblakla stara reklama + zacieki
        if rng.random() < 0.6:
            txt = ["MLECZARNIA", "ZAKŁADY MIĘSNE", "PRALNIA", "SKUP BUTELEK", "FOTO", "TOTO-LOTEK"][rng.integers(0, 6)]
            y = H * rng.uniform(0.15, 0.4)
            sign(d, (W * 0.1, y, W * 0.9, y + 1.6 * PPM), txt, shade(wall, 0.85), shade((180, 60, 50), 1.0), rng)
        graffiti(d, (5, H - 2.2 * PPM, W - 5, H - 0.3 * PPM), rng, n=2)
        return weather(img, rng, dirt=0.28), h_m
    # boniowanie parteru
    gy = H - gh * PPM
    if not style.get("brick"):
        d.rectangle([0, gy, W, H], fill=shade(wall, 0.9))
        for yy in np.arange(gy + 0.45 * PPM, H, 0.45 * PPM):
            d.line([(0, yy), (W, yy)], fill=shade(wall, 0.7), width=2)
    # gzyms nad parterem
    d.rectangle([0, gy - 0.25 * PPM, W, gy], fill=shade(wall, 1.15))
    d.rectangle([0, gy, W, gy + 0.08 * PPM], fill=shade(wall, 0.6))
    # pietra
    nwin = max(1, int(w_m / 2.3))
    xs = [(i + 0.5) * W / nwin for i in range(nwin)]
    for f in range(floors):
        top = gy - (f + 1) * fh * PPM + 0.75 * PPM
        deco = style.get("deco", "lintel")
        if f == 0 and style.get("piano_nobile"):
            deco = "pediment"
        arch = style.get("arch_top") and f == floors - 1
        for x in xs:
            window(d, x, top, 1.15, 1.75 if not arch else 1.85, rng, frame=style.get("frame", (225, 222, 210)),
                   wall=wall, deco=deco, arch=arch, shutters=style.get("shutters"), lit_p=0.05)
        if style.get("bands", True):
            d.rectangle([0, top + 1.75 * PPM + 0.25 * PPM, W, top + 1.75 * PPM + 0.35 * PPM], fill=shade(wall, 1.08))
    # balkon (malowany) na 1. pietrze srodkowym
    if style.get("balcony") and nwin >= 3:
        x = xs[nwin // 2]
        by = gy - fh * PPM + 0.75 * PPM + 1.85 * PPM
        d.rectangle([x - 1.1 * PPM, by, x + 1.1 * PPM, by + 0.15 * PPM], fill=shade(wall, 0.8))
        for k in np.arange(x - 1.05 * PPM, x + 1.05 * PPM, 6):
            d.line([(k, by - 0.9 * PPM), (k, by)], fill=(40, 40, 40), width=1)
        d.line([(x - 1.1 * PPM, by - 0.9 * PPM), (x + 1.1 * PPM, by - 0.9 * PPM)], fill=(40, 40, 40), width=2)
    # gzyms koronujacy
    d.rectangle([0, 0, W, 0.9 * PPM], fill=shade(wall, 0.95))
    d.rectangle([0, 0.55 * PPM, W, 0.75 * PPM], fill=shade(wall, 1.2))
    for k in np.arange(4, W, 0.3 * PPM):
        d.rectangle([k, 0.75 * PPM, k + 0.12 * PPM, 0.85 * PPM], fill=shade(wall, 1.15))  # kostkowanie
    d.rectangle([0, 0.85 * PPM, W, 0.95 * PPM], fill=shade(wall, 0.65))
    # parter
    if ground == "shop":
        shopfront(d, 0.3 * PPM, W * 0.62, gy + 0.35 * PPM, H, rng, wall, ground_text, sign_bg, sign_fg,
                  shutter=rng.choice([0, 0, 0.35, 1.0]), tags=True)
        gate(d, W * 0.82, H, rng, wall, w_m=min(2.4, w_m * 0.28))
    elif ground == "shop2":
        half = W / 2
        shopfront(d, 0.3 * PPM, half - 0.2 * PPM, gy + 0.35 * PPM, H, rng, wall, ground_text, sign_bg, sign_fg, "r")
        t2 = ["KANTOR", "APTEKA", "PIEKARNIA", "KEBAB", "LOMBARD", "FRYZJER", "MONOPOL", "OPTYK"][rng.integers(0, 8)]
        shopfront(d, half + 0.2 * PPM, W - 0.3 * PPM, gy + 0.35 * PPM, H, rng, wall, t2,
                  jitter((120, 40, 40), rng, 50), (245, 240, 220), "l", shutter=rng.choice([0, 1.0]), tags=True)
    elif ground == "gate":
        gate(d, W / 2, H, rng, wall)
        for x in xs:
            if abs(x - W / 2) > 1.8 * PPM:
                window(d, x, gy + 0.9 * PPM, 1.1, 1.6, rng, wall=wall, deco=None, lit_p=0)
    else:
        for x in xs:
            window(d, x, gy + 0.9 * PPM, 1.1, 1.6, rng, wall=wall, deco=None, lit_p=0)
    # graffiti przy ziemi
    if rng.random() < 0.7:
        graffiti(d, (5, H - 1.6 * PPM, W - 5, H - 0.25 * PPM), rng, n=1)
    return weather(img, rng, dirt=0.22), h_m


# ---------------------------------------------------------------- dachy

def roof_tiles(rng, color=(158, 72, 50), size_m=4):
    S = int(size_m * PPM)
    img = Image.new("RGB", (S, S), shade(color, 0.6))
    d = ImageDraw.Draw(img)
    rh, tw = 0.3 * PPM, 0.24 * PPM
    for r in range(int(S / rh)):
        y = r * rh
        off = (r % 2) * tw / 2
        x = -off
        while x < S:
            c = jitter(shade(color, rng.uniform(0.85, 1.12)), rng, 6)
            if rng.random() < 0.05:
                c = jitter((90, 100, 60), rng, 10)  # mech
            d.rectangle([x + 1, y, x + tw - 1, y + rh - 2], fill=c)
            d.line([(x + 1, y + rh - 3), (x + tw - 1, y + rh - 3)], fill=shade(c, 1.15))
            x += tw
    return weather(img, rng, dirt=0.0, streaks=False, grain=0.05)


def roof_slate(rng, color=(78, 82, 90), size_m=4):
    return roof_tiles(rng, color, size_m)


def roof_copper(rng, size_m=4):
    S = int(size_m * PPM)
    base = (92, 140, 118)
    img = Image.new("RGB", (S, S), base)
    d = ImageDraw.Draw(img)
    for x in np.arange(0, S, 0.5 * PPM):
        d.line([(x, 0), (x, S)], fill=shade(base, 1.25), width=2)
        d.line([(x + 2, 0), (x + 2, S)], fill=shade(base, 0.75), width=1)
    a = np.asarray(img).astype(np.float32)
    n = noise(S, S, 10, rng)
    a *= (1 + 0.12 * n)[..., None]
    a[..., 0] += 15 * np.clip(-n, 0, 1)  # brazowe przebarwienia
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def roof_tar(rng, color=(88, 86, 84), size_m=6):
    S = int(size_m * PPM)
    img = Image.new("RGB", (S, S), color)
    a = np.asarray(img).astype(np.float32)
    a *= (1 + 0.08 * noise(S, S, 30, rng) + 0.06 * rng.standard_normal((S, S)))[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for y in np.arange(0, S, 1.0 * PPM):
        d.line([(0, y), (S, y)], fill=shade(color, 0.85))
    return img


def flat(color, size=8):
    return Image.new("RGB", (size, size), color)


# ---------------------------------------------------------------- nawierzchnie

def asphalt(rng, size_m=8, base=(72, 72, 76)):
    S = int(size_m * 20)
    a = np.ones((S, S, 3), np.float32) * np.array(base)
    n = noise(S, S, 25, rng) * 0.07 + noise(S, S, 5, rng) * 0.05 + rng.standard_normal((S, S)) * 0.06
    a *= (1 + n)[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for _ in range(5):  # pekniecia
        x, y = rng.uniform(0, S), rng.uniform(0, S); ang = rng.uniform(0, 6.3)
        pts = [(x, y)]
        for _ in range(rng.integers(6, 15)):
            ang += rng.normal(0, 0.5); x += np.cos(ang) * 4; y += np.sin(ang) * 4
            pts.append((x, y))
        d.line(pts, fill=shade(base, 0.55), width=1)
    return img


def slabs(rng, size_m=4, base=(150, 148, 140), slab=0.5, ppm=40):
    S = int(size_m * ppm)
    img = Image.new("RGB", (S, S), shade(base, 0.65))
    d = ImageDraw.Draw(img)
    p = slab * ppm
    for i in range(int(size_m / slab)):
        for j in range(int(size_m / slab)):
            c = shade(base, rng.uniform(0.9, 1.06))
            d.rectangle([i * p + 1, j * p + 1, (i + 1) * p - 1, (j + 1) * p - 1], fill=c)
    return weather(img, rng, dirt=0, streaks=False, grain=0.05)


def cobbles(rng, size_m=4, base=(128, 118, 112), stone=0.2, ppm=40):
    S = int(size_m * ppm)
    img = Image.new("RGB", (S, S), shade(base, 0.55))
    d = ImageDraw.Draw(img)
    p = stone * ppm
    for j in range(int(size_m / stone)):
        off = (j % 2) * p / 2
        for i in range(int(size_m / stone) + 1):
            x = i * p - off
            c = jitter(shade(base, rng.uniform(0.82, 1.12)), rng, 8)
            d.rounded_rectangle([x + 1, j * p + 1, x + p - 1, (j + 1) * p - 1], radius=2, fill=c)
            d.line([(x + 2, j * p + 2), (x + p - 3, j * p + 2)], fill=shade(c, 1.15))
    return img


def grass(rng, size_m=6):
    S = int(size_m * 30)
    a = np.ones((S, S, 3), np.float32) * np.array([88, 110, 58])
    a *= (1 + 0.15 * noise(S, S, 20, rng) + 0.12 * rng.standard_normal((S, S)))[..., None]
    a[..., 0] += 18 * np.clip(noise(S, S, 35, rng), 0, 1)  # wydeptane, pozolkle placki
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- sprite drzewa

def tree_sprite(rng, w_px=220, h_px=300, color=(70, 100, 50)):
    img = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = w_px / 2
    d.polygon([(cx - 7, h_px), (cx + 7, h_px), (cx + 4, h_px * 0.45), (cx - 4, h_px * 0.45)], fill=(70, 55, 40, 255))
    cy = h_px * 0.38
    for _ in range(170):
        a = rng.uniform(0, 2 * np.pi); r = rng.uniform(0, 1) ** 0.6
        x = cx + np.cos(a) * r * w_px * 0.42
        y = cy + np.sin(a) * r * h_px * 0.33
        rad = rng.uniform(10, 22)
        # jasniej w lewo-gore
        lt = 0.75 + 0.5 * (-(x - cx) / w_px - (y - cy) / h_px) + rng.uniform(-0.1, 0.1)
        c = tuple(int(np.clip(v * lt, 0, 255)) for v in jitter(color, rng, 12))
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=c + (255,))
    for _ in range(500):
        x, y = rng.uniform(0, w_px), rng.uniform(0, h_px * 0.75)
        if img.getpixel((int(x), int(y)))[3] > 0:
            c = img.getpixel((int(x), int(y)))
            d.point((x, y), fill=shade(c[:3], rng.uniform(0.7, 1.3)) + (255,))
    return img
