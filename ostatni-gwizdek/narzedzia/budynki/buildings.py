"""Budynki miasta (inspiracja: polska starowka, Krakow/Wroclaw): kamienice, kosciol gotycki z cegly,
komenda policji, szpital + pojazdy, tramwaj, drzewa, latarnie, kiosk."""
import numpy as np
from PIL import Image, ImageDraw
import textures as T
from textures import PPM, shade, jitter
import geometry as G
from render import F_EMISSIVE, F_DOUBLE

GF, FH = 4.2, 3.3


def solid(sc, color, key=None):
    return sc.texture(Image.new("RGB", (8, 8), color), wrap=True, key=key or ("solid", color))


def faces_of(x0, y0, x1, y1):
    return {"n": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)),
            "s": ((x1, y1), (x0, y1)), "w": ((x0, y1), (x0, y0))}


def face_point(a, b, f):
    a = np.asarray(a, float); b = np.asarray(b, float)
    return b + (a - b) * f


def outward(a, b):
    t = (np.asarray(b, float) - np.asarray(a, float)); t /= np.linalg.norm(t)
    return np.array([t[1], -t[0]])


# ===================================================================== KAMIENICA

STYLES = [
    dict(wall=T.PLASTER["krem"], deco="lintel", frame=(235, 232, 220), piano_nobile=True),
    dict(wall=T.PLASTER["ochra"], deco="pediment", frame=(240, 236, 222)),
    dict(wall=T.PLASTER["losos"], deco="rich", frame=(230, 228, 214), arch_top=True),
    dict(wall=T.PLASTER["zielen"], deco="frame", frame=(240, 238, 228), shutters=(70, 95, 70)),
    dict(wall=T.PLASTER["blekit"], deco="lintel", frame=(238, 236, 228), balcony=True),
    dict(wall=T.PLASTER["zolty"], deco="pediment", frame=(235, 235, 225), arch_top=True),
    dict(wall=T.PLASTER["roz"], deco="rich", frame=(235, 232, 225)),
    dict(wall=T.PLASTER["szary"], deco="lintel", frame=(215, 212, 205), bands=False),
    dict(wall=(150, 72, 52), brick=True, brick_col=(142, 64, 46), deco="lintel", frame=(225, 222, 210)),
    dict(wall=T.PLASTER["bialy"], deco="frame", frame=(200, 200, 195), balcony=True),
    dict(wall=T.PLASTER["terakota"], deco="pediment", frame=(235, 225, 205)),
    dict(wall=T.PLASTER["mieta"], deco="rich", frame=(240, 240, 232), arch_top=True),
]
SHOPS = [("APTEKA", (30, 110, 60), (240, 240, 230)), ("PIEKARNIA", (140, 90, 40), (250, 235, 200)),
         ("KANTOR", (30, 40, 90), (250, 210, 60)), ("SPOŻYWCZY", (150, 40, 35), (245, 240, 225)),
         ("KEBAB", (200, 150, 30), (120, 20, 20)), ("LOMBARD", (20, 20, 20), (230, 190, 70)),
         ("KWIACIARNIA", (60, 100, 60), (240, 240, 230)), ("BAR MLECZNY", (40, 80, 140), (245, 245, 240)),
         ("ZAKŁAD FRYZJERSKI", (110, 40, 90), (245, 235, 245)), ("KSIĘGARNIA", (70, 50, 35), (235, 210, 150)),
         ("TOTO-LOTEK", (200, 40, 40), (250, 240, 90)), ("OPTYK", (20, 70, 110), (240, 240, 240)),
         ("MONOPOLOWY", (20, 20, 25), (230, 60, 60)), ("CUKIERNIA", (190, 120, 140), (255, 250, 245))]


def awning_tex(rng, c1=None):
    c1 = c1 or [(150, 40, 40), (40, 90, 60), (40, 60, 120), (170, 120, 40)][rng.integers(0, 4)]
    img = Image.new("RGB", (120, 60), (230, 225, 210))
    d = ImageDraw.Draw(img)
    for x in range(0, 120, 20):
        d.rectangle([x, 0, x + 9, 60], fill=c1)
    d.rectangle([0, 50, 120, 60], fill=shade(c1, 0.8))
    return T.weather(img, rng, dirt=0.15, streaks=False)


def railing_tex():
    img = Image.new("RGBA", (80, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 79, 4], fill=(35, 35, 35, 255))
    d.rectangle([0, 36, 79, 39], fill=(35, 35, 35, 255))
    for x in range(2, 80, 6):
        d.line([(x, 0), (x, 39)], fill=(35, 35, 35, 255), width=2)
    return img


def kamienica(sc, rng, x0, y0, x1, y1, floors, front=("s",), roof="gable", style=None, ground="shop",
              shop=None, firewalls=("w", "e"), turret=None, awning=True, balcony=None, roof_col=None):
    style = style if style is not None else STYLES[rng.integers(0, len(STYLES))]
    shop = shop if shop is not None else SHOPS[rng.integers(0, len(SHOPS))]
    h = GF + floors * FH + 0.9
    F = faces_of(x0, y0, x1, y1)
    back_style = dict(style); back_style.update(deco=None, bands=False, shutters=None, arch_top=False,
                                                piano_nobile=False, balcony=False)
    if not back_style.get("brick"):
        back_style["wall"] = shade(style["wall"], 0.88)
    shop_spans = {}
    for k, (a, b) in F.items():
        L = np.linalg.norm(np.subtract(b, a))
        if k in front:
            img, _ = T.tenement_facade(L, floors, rng, style, ground=ground, ground_text=shop[0], sign_bg=shop[1],
                                       sign_fg=shop[2])
            shop_spans[k] = (0.3 / L, 0.62) if ground == "shop" else ((0.3 / L, 0.5 - 0.2 / L) if ground == "shop2" else None)
        elif k in firewalls:
            img, _ = T.tenement_facade(L, floors, rng, back_style, firewall=True)
        else:
            img, _ = T.tenement_facade(L, floors, rng, back_style, ground="gate" if rng.random() < 0.4 else "plain")
        G.wall(sc, a, b, 0.0, h, sc.texture(img))
    # dach
    rc = roof_col or [(150, 68, 48), (128, 60, 45), (82, 86, 94), (110, 70, 52)][rng.integers(0, 4)]
    rtex = sc.texture(T.roof_tiles(rng, rc), wrap=True, key=("roof", rc))
    gwall = sc.texture(T.weather(Image.new("RGB", (160, 160), shade(style["wall"], 0.9)), rng, dirt=0.1), wrap=True)
    brick = sc.texture(T.brick_wall(120, 120, rng), wrap=True, key="brick_small")
    ctop = solid(sc, (55, 52, 50))
    fr = front[0]
    axis = "x" if fr in ("s", "n") else "y"
    depth = (y1 - y0) if axis == "x" else (x1 - x0)
    dwin = sc.texture(dormer_tex(rng, style), key=None)
    if roof == "gable":
        rh = min(depth * 0.42, 6.0)
        G.gable_roof(sc, x0, y0, x1, y1, h, rh, rtex, gwall, axis=axis, ov=0.35, gable_tiles=4.0)
        _dormers(sc, rng, x0, y0, x1, y1, h, rh, fr, depth, dwin, rtex, gwall, slope=True)
        _chimneys(sc, rng, x0, y0, x1, y1, h + rh * 0.7, h + rh + 1.4, axis, brick, ctop)
    elif roof == "mansard":
        G.mansard(sc, x0, y0, x1, y1, h, rtex, sc.texture(T.roof_slate(rng), wrap=True, key="slate"), h1=2.8, inset=1.0,
                  h2=1.2)
        _dormers(sc, rng, x0, y0, x1, y1, h, 2.8, fr, depth, dwin, sc.texture(T.roof_slate(rng), wrap=True, key="slate"),
                 gwall, slope=False)
        _chimneys(sc, rng, x0, y0, x1, y1, h + 2.8, h + 5.2, axis, brick, ctop)
    elif roof == "hip":
        rh = min(depth * 0.35, 5.0)
        G.hip_roof(sc, x0, y0, x1, y1, h, rh, rtex)
        _chimneys(sc, rng, x0, y0, x1, y1, h + rh * 0.5, h + rh + 1.2, axis, brick, ctop)
    else:  # plaski z attyka
        tar = sc.texture(T.roof_tar(rng), wrap=True, key="tar")
        fp = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        inner = G.offset_poly(fp, -0.3)
        G.cap(sc, inner, h - 0.4, tar, 6.0)
        att = sc.texture(attic_tex(rng, style), wrap=True)
        G.walls_loop(sc, fp, h, h + 1.3, [(att, np.linalg.norm(np.subtract(fp[(i + 1) % 4], fp[i])) / 4.0, 1.0)
                                          for i in range(4)])
        G.walls_loop(sc, inner[::-1], h - 0.4, h + 1.3, [(gwall, 4.0, 0.5)] * 4)
        G.ring(sc, G.offset_poly(fp, 0.05), inner, h + 1.3, solid(sc, shade(style["wall"], 1.1)), 1.0)
        _chimneys(sc, rng, x0, y0, x1, y1, h - 0.4, h + 2.2, axis, brick, ctop)
    # markiza nad sklepem
    for k, span in shop_spans.items():
        if span is None or not awning:
            continue
        a, b = F[k]
        p0 = face_point(a, b, span[0]); p1 = face_point(a, b, span[1])
        n = outward(a, b)
        at = sc.texture(awning_tex(rng))
        o = np.array([p1[0], p1[1], 3.75]); u = np.array([p0[0] - p1[0], p0[1] - p1[1], 0])
        v = np.array([n[0] * 1.3, n[1] * 1.3, -0.6])
        sc.quad(o, u, v, at, 1.0 * np.linalg.norm(u) / 2.0, 1.0, flags=F_DOUBLE)
    # balkony (3D)
    if balcony if balcony is not None else style.get("balcony"):
        a, b = F[fr]
        L = np.linalg.norm(np.subtract(b, a))
        nwin = max(1, int(L / 2.3))
        if nwin >= 3:
            rail = sc.texture(railing_tex())
            slab = solid(sc, shade(style["wall"], 0.8))
            n = outward(a, b)
            for i in (nwin // 2,) if nwin < 5 else (1, nwin - 2):
                c = face_point(a, b, (i + 0.5) / nwin)
                t = (np.asarray(a, float) - np.asarray(b, float)); t /= np.linalg.norm(t)
                for f in range(1, floors):
                    zt = GF + (f + 1) * FH - 0.75
                    zb = zt - 1.75 - 0.05
                    q0, q1 = c - t * 1.15, c + t * 1.15
                    pts = [q0, q1, q1 + n * 0.95, q0 + n * 0.95]
                    if fr in ("s", "e"):
                        pts = [q1, q0, q0 + n * 0.95, q1 + n * 0.95] if fr == "s" else pts
                    _slab(sc, q0, q1, n, zb - 0.15, zb, slab)
                    for (pa, pb) in ((q0 + n * 0.95, q1 + n * 0.95), (q0, q0 + n * 0.95), (q1 + n * 0.95, q1)):
                        sc.quad((pa[0], pa[1], zb), (pb[0] - pa[0], pb[1] - pa[1], 0), (0, 0, 1.0), rail,
                                max(1.0, np.linalg.norm(pb - pa) / 1.0), 1.0, flags=F_DOUBLE)
    # wiezyczka narozna
    if turret:
        corner = {"se": (x1, y1), "sw": (x0, y1), "ne": (x1, y0)}[turret]
        r = 1.8
        tt = T.tenement_facade(2 * np.pi * r, floors, rng, dict(style, balcony=False, shutters=None), ground="plain")[0]
        tid = sc.texture(tt)
        n = 14
        pts = [(corner[0] + r * np.cos(2 * np.pi * i / n), corner[1] + r * np.sin(2 * np.pi * i / n)) for i in range(n)]
        for i in range(n):
            pa, pb = pts[i], pts[(i + 1) % n]
            G.wall(sc, pa, pb, GF, h + 2.2, tid, 1.0 / n, (h + 2.2 - GF) / (h + 2.2), uv0=(i / n, GF / (h + 2.2)))
        G.box(sc, corner[0] - r - 0.15, corner[1] - 0.1, h + 2.2, corner[0] - r + 0.01, corner[1] + 0.1, h + 2.21,
              solid(sc, (80, 80, 80)))
        cop = sc.texture(T.roof_copper(rng), wrap=True, key="copper")
        G.cylinder(sc, corner[0], corner[1], r + 0.25, h + 2.2, h + 2.5, solid(sc, shade(style["wall"], 1.1)), None, n=n)
        G.pyramid(sc, corner[0], corner[1], h + 2.5, r + 0.3, 5.5, cop, tile=2.0, n=n, rot=0)
        G.box(sc, corner[0] - 0.05, corner[1] - 0.05, h + 8.0, corner[0] + 0.05, corner[1] + 0.05, h + 9.2,
              solid(sc, (60, 60, 60)))
        # wspornik pod wiezyczka
        G.pyramid(sc, corner[0], corner[1], GF, r, -0.01, solid(sc, shade(style["wall"], 0.8)), n=n, rot=0)
    return h


def _slab(sc, q0, q1, n, z0, z1, tex):
    pts = [tuple(q0), tuple(q1), tuple(q1 + n * 0.95), tuple(q0 + n * 0.95)]
    # porzadek obrysu zgodny z walls_loop (zewnatrz po lewej): sprawdz znak
    p = np.array(pts)
    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    if area < 0:
        pts = pts[::-1]
    G.prism(sc, pts, z0, z1, tex, tex)


def dormer_tex(rng, style):
    W, H = int(1.6 * PPM), int(1.7 * PPM)
    img = Image.new("RGB", (W, H), shade(style["wall"], 0.95))
    d = ImageDraw.Draw(img)
    T.window(d, W / 2, 0.25 * PPM, 0.95, 1.2, rng, frame=style.get("frame", (230, 230, 220)), wall=style["wall"],
             deco=None, lit_p=0.05)
    return T.weather(img, rng, dirt=0.1, streaks=False)


def attic_tex(rng, style):
    W, H = int(4 * PPM), int(1.3 * PPM)
    c = shade(style["wall"], 1.05)
    img = Image.new("RGB", (W, H), c)
    d = ImageDraw.Draw(img)
    for x in np.arange(0, W, 0.5 * PPM):  # tralki / blendy attyki
        d.rectangle([x + 4, 0.35 * PPM, x + 0.5 * PPM - 4, H - 0.2 * PPM], fill=shade(c, 0.78))
        d.ellipse([x + 4, 0.25 * PPM, x + 0.5 * PPM - 4, 0.55 * PPM], fill=shade(c, 0.78))
    d.rectangle([0, 0, W, 0.18 * PPM], fill=shade(c, 1.15))
    return T.weather(img, rng, dirt=0.1, streaks=False)


def _dormers(sc, rng, x0, y0, x1, y1, h, rh, fr, depth, dtex, rtex, side, slope=True):
    if fr == "s":
        L = x1 - x0
        n = max(1, int(L / 4.5))
        for i in range(n):
            cx = x0 + (i + 0.5) * L / n
            yf = y1 - (1.2 if slope else 0.35)
            zb = h + (rh * (y1 + 0.35 - yf) / (depth / 2 + 0.35) if slope else 0.35) - 0.2
            G.dormer(sc, cx, yf, zb, 1.6, 1.8, dtex, rtex, side, depth=2.0, face="s")
    elif fr == "e":
        L = y1 - y0
        n = max(1, int(L / 4.5))
        for i in range(n):
            cy = y0 + (i + 0.5) * L / n
            xf = x1 - (1.2 if slope else 0.35)
            zb = h + (rh * (x1 + 0.35 - xf) / (depth / 2 + 0.35) if slope else 0.35) - 0.2
            G.dormer(sc, cy, xf, zb, 1.6, 1.8, dtex, rtex, side, depth=2.0, face="e")


def _chimneys(sc, rng, x0, y0, x1, y1, zb, zt, axis, brick, top):
    for _ in range(rng.integers(1, 4)):
        if axis == "x":
            x = rng.uniform(x0 + 1, x1 - 1); y = (y0 + y1) / 2 + rng.uniform(-1.5, 0.5)
        else:
            y = rng.uniform(y0 + 1, y1 - 1); x = (x0 + x1) / 2 + rng.uniform(-1.5, 0.5)
        G.chimney(sc, x, y, zb, zt + rng.uniform(-0.3, 0.6), brick, top, s=rng.uniform(0.6, 1.0))


# ===================================================================== KOSCIOL

GOTH = (132, 58, 42)


def church_wall(w_m, h_m, rng, nwin=0, win_w=2.0, win_h=8.0, kind="nave", portal=False, clock=False, belfry=False):
    W, H = int(w_m * PPM), int(h_m * PPM)
    img = T.brick_wall(W, H, rng, base=GOTH)
    d = ImageDraw.Draw(img)
    # zendrowka: wzor rombow z ciemnych, szkliwionych cegiel
    ph, pw = 0.14 * PPM, 0.42 * PPM
    for r in range(int(H / ph)):
        for c in range(int(W / pw) + 1):
            if (r + c) % 6 == 0 or (r - c) % 6 == 0:
                x = c * pw - (pw / 2) * (r % 2); y = H - (r + 1) * ph
                d.rectangle([x + 1, y + 1, x + pw - 1, y + ph - 1], fill=jitter((58, 40, 38), rng, 6))
    stone = (180, 172, 155)
    d.rectangle([0, H - 1.0 * PPM, W, H], fill=stone)  # cokol
    d.rectangle([0, H - 1.0 * PPM, W, H - 0.92 * PPM], fill=shade(stone, 1.15))
    for i in range(nwin):
        cx = (i + 0.5) * W / nwin
        top = H - (1.0 + 2.0 + win_h) * PPM if kind == "nave" else H * 0.3
        T.window(d, cx, top, win_w, win_h, rng, wall=GOTH, deco=None, pointed=True, sill=True, lit_p=0)
    if belfry:
        for i in range(2):
            cx = (i + 0.5) * W / 2
            top = 1.2 * PPM
            T.window(d, cx, top, 1.3, 4.0, rng, wall=GOTH, deco=None, pointed=True, sill=True, lit_p=0)
            for yy in np.arange(top + 1.2 * PPM, top + 4.0 * PPM, 0.3 * PPM):  # zaluzje
                d.line([(cx - 0.55 * PPM, yy), (cx + 0.55 * PPM, yy)], fill=(70, 55, 45), width=3)
    if clock:
        cx, cy, r = W / 2, 7.5 * PPM, 1.3 * PPM
        d.ellipse([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6], fill=stone)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(230, 226, 210))
        for k in range(12):
            a = 2 * np.pi * k / 12
            d.line([(cx + np.cos(a) * r * 0.8, cy + np.sin(a) * r * 0.8), (cx + np.cos(a) * r * 0.95, cy + np.sin(a) * r * 0.95)],
                   fill=(30, 30, 30), width=3)
        d.line([(cx, cy), (cx + r * 0.5, cy - r * 0.3)], fill=(30, 30, 30), width=5)
        d.line([(cx, cy), (cx - r * 0.1, cy - r * 0.8)], fill=(30, 30, 30), width=3)
    if portal:
        cx = W / 2
        for k, (ww, col) in enumerate(((3.6, shade(stone, 1.0)), (3.0, shade(stone, 0.8)), (2.4, shade(stone, 0.65)))):
            x0, x1 = cx - ww / 2 * PPM, cx + ww / 2 * PPM
            y0 = H - 5.6 * PPM + k * 0.3 * PPM
            d.polygon([(x0, H), (x0, y0 + ww * 0.5 * PPM), (cx, y0 - 0.2 * PPM), (x1, y0 + ww * 0.5 * PPM), (x1, H)], fill=col)
        d.rectangle([cx - 0.95 * PPM, H - 3.4 * PPM, cx + 0.95 * PPM, H], fill=(80, 50, 30))
        d.line([(cx, H - 3.4 * PPM), (cx, H)], fill=(50, 30, 20), width=3)
        for yy in np.arange(H - 3.2 * PPM, H, 0.4 * PPM):
            d.line([(cx - 0.9 * PPM, yy), (cx + 0.9 * PPM, yy)], fill=(60, 40, 25), width=1)
    # fryz arkadowy pod okapem
    for x in np.arange(0, W, 0.6 * PPM):
        d.arc([x, 0.3 * PPM, x + 0.6 * PPM, 0.9 * PPM], 0, 180, fill=(80, 40, 30), width=3)
    return T.weather(img, rng, dirt=0.25)


def kosciol(sc, rng, x0, y0):
    """Nawa wzdluz x: x0+8 .. x0+34, szer. 13, wieza 8x8 na zachodzie, absyda na wschodzie."""
    nx0, nx1, ny0, ny1 = x0 + 8, x0 + 34, y0, y0 + 13
    hw, rh = 15.0, 10.5
    L = nx1 - nx0
    side = sc.texture(church_wall(L, hw, rng, nwin=6, win_w=2.0, win_h=8.0))
    side_n = sc.texture(church_wall(L, hw, rng, nwin=6, win_w=2.0, win_h=8.0, portal=False))
    F = faces_of(nx0, ny0, nx1, ny1)
    G.wall(sc, *F["s"], 0, hw, side)
    G.wall(sc, *F["n"], 0, hw, side_n)
    rtex = sc.texture(T.roof_tiles(rng, (120, 58, 44)), wrap=True, key="church_roof")
    btex = sc.texture(T.brick_wall(160, 160, rng, base=GOTH), wrap=True, key="goth_brick")
    G.gable_roof(sc, nx0, ny0, nx1, ny1, hw, rh, rtex, btex, axis="x", ov=0.4, gable_tiles=4.0)
    # przypory po stronie poludniowej
    stone = solid(sc, (175, 168, 150))
    for i in range(7):
        x = nx0 + i * L / 6
        G.box(sc, x - 0.5, ny1, 0, x + 0.5, ny1 + 1.3, 11.5, btex, tile=4.0)
        G.box(sc, x - 0.55, ny1, 11.5, x + 0.55, ny1 + 1.4, 11.7, stone)
        G.pyramid(sc, x, ny1 + 0.7, 11.7, 0.75, 1.6, btex, tile=4.0, n=4)
        G.box(sc, x - 0.5, ny0 - 1.3, 0, x + 0.5, ny0, 11.5, btex, tile=4.0)
    # absyda (pol osmiokata) na wschodzie
    cx, cy, r = nx1, (ny0 + ny1) / 2, 6.5
    angs = np.linspace(-np.pi / 2, np.pi / 2, 5)
    pts = [(cx + r * np.cos(a), cy + r * np.sin(a)) for a in angs]
    seg = sc.texture(church_wall(np.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]), hw, rng, nwin=1, win_w=1.8,
                                 win_h=8.0))
    for i in range(4):
        G.wall(sc, pts[i], pts[i + 1], 0, hw, seg)
    apex = np.array([cx, cy, hw + rh])
    for i in range(4):
        a = np.array([pts[i][0], pts[i][1], hw]); b = np.array([pts[i + 1][0], pts[i + 1][1], hw])
        # lekki okap
        nrm = np.cross(b - a, apex - a)
        G.poly(sc, [a, b, apex], rtex, b - a, np.cross(nrm, b - a) * (1 if np.cross(nrm, b - a)[2] > 0 else -1), 4.0,
               hint=nrm if nrm[2] > 0 else -nrm)
    # wieza
    tx0, tx1, ty0, ty1 = x0, x0 + 8.5, y0 + 2.25, y0 + 10.75
    th = 36.0
    tw_s = sc.texture(tower_wall(8.5, th, rng, portal=False))
    tw_w = sc.texture(tower_wall(8.5, th, rng, portal=True))
    TF = faces_of(tx0, ty0, tx1, ty1)
    G.wall(sc, *TF["s"], 0, th, tw_s)
    G.wall(sc, *TF["e"], 0, th, tw_s)
    G.wall(sc, *TF["n"], 0, th, tw_s)
    G.wall(sc, *TF["w"], 0, th, tw_w)
    # przypory narozne wiezy
    for (bx, by) in ((tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)):
        G.box(sc, bx - 0.7, by - 0.7, 0, bx + 0.7, by + 0.7, 14.0, btex, tile=4.0)
        G.pyramid(sc, bx, by, 14.0, 1.0, 1.4, btex, tile=4.0)
    # galeria + sygnaturki + iglica
    G.prism(sc, G.offset_poly([(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)], 0.3), th, th + 0.4, stone, None)
    cop = sc.texture(T.roof_copper(rng), wrap=True, key="copper")
    G.ring(sc, G.offset_poly([(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)], 0.3),
           [(tx0 + 1, ty0 + 1), (tx1 - 1, ty0 + 1), (tx1 - 1, ty1 - 1), (tx0 + 1, ty1 - 1)], th + 0.4, stone, 1.0)
    for (bx, by) in ((tx0 + 0.3, ty0 + 0.3), (tx1 - 0.3, ty0 + 0.3), (tx1 - 0.3, ty1 - 0.3), (tx0 + 0.3, ty1 - 0.3)):
        G.box(sc, bx - 0.4, by - 0.4, th, bx + 0.4, by + 0.4, th + 2.0, btex, tile=4.0)
        G.pyramid(sc, bx, by, th + 2.0, 0.6, 3.5, cop, tile=2.0, n=8, rot=0)
    tcx, tcy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
    G.pyramid(sc, tcx, tcy, th + 0.4, 4.6, 6.0, cop, tile=2.0, n=8, rot=np.pi / 8)  # helm dolny
    G.cylinder(sc, tcx, tcy, 1.6, th + 4.5, th + 7.5, cop, None, n=8, su=4)  # latarnia
    G.pyramid(sc, tcx, tcy, th + 7.5, 2.0, 15.0, cop, tile=2.0, n=8, rot=np.pi / 8)  # iglica
    gold = solid(sc, (210, 175, 70))
    G.box(sc, tcx - 0.07, tcy - 0.07, th + 22.0, tcx + 0.07, tcy + 0.07, th + 24.5, gold)
    G.box(sc, tcx - 0.07, tcy - 0.6, th + 23.4, tcx + 0.07, tcy + 0.6, th + 23.55, gold)
    G.cylinder(sc, tcx, tcy, 0.25, th + 22.0, th + 22.5, gold, gold, n=8)
    return th + 24.5


def tower_wall(w_m, h_m, rng, portal=False):
    img = church_wall(w_m, h_m, rng, nwin=0, portal=portal, clock=True, belfry=True)
    d = ImageDraw.Draw(img)
    W, H = img.size
    # blendy (slepe okna) na srodkowych kondygnacjach + gzymsy
    for lvl in range(3):
        y = H - (10.0 + lvl * 7.5) * PPM
        d.rectangle([0, y, W, y + 0.25 * PPM], fill=(178, 170, 152))
        for i in range(3):
            cx = (i + 0.5) * W / 3
            d.rectangle([cx - 0.4 * PPM, y - 5.5 * PPM, cx + 0.4 * PPM, y - 0.6 * PPM], fill=(110, 48, 36))
            d.pieslice([cx - 0.4 * PPM, y - 5.9 * PPM, cx + 0.4 * PPM, y - 5.1 * PPM], 180, 360, fill=(110, 48, 36))
    return img


# ===================================================================== KOMENDA POLICJI

POL_BLUE = (28, 52, 120)


def komenda_facade(w_m, floors, rng, kind="front"):
    fh = 3.4
    h = floors * fh + 1.0
    W, H = int(w_m * PPM), int(h * PPM)
    img = T.concrete_panels(W, H, rng, color=(168, 166, 158), pw=3.0, ph=fh)
    d = ImageDraw.Draw(img)
    for f in range(floors):
        yb = H - f * fh * PPM
        if f == 0:
            d.rectangle([0, yb - fh * PPM, W, yb], fill=(130, 128, 122))
        # pasmo okien
        y0, y1 = yb - fh * PPM + 0.9 * PPM, yb - 0.9 * PPM
        T.glass(d, (0.4 * PPM, y0, W - 0.4 * PPM, y1), rng)
        for x in np.arange(0.4 * PPM, W - 0.3 * PPM, 1.5 * PPM):
            d.rectangle([x, y0, x + 0.12 * PPM, y1], fill=(90, 92, 90))
        d.rectangle([0.4 * PPM, y0, W - 0.4 * PPM, y0 + 4], fill=(90, 92, 90))
        d.rectangle([0.4 * PPM, y1, W - 0.4 * PPM, y1 + 0.12 * PPM], fill=(195, 195, 190))
        if f == 0:
            for x in np.arange(0.5 * PPM, W - 0.4 * PPM, 7):  # kraty w parterze
                d.line([(x, y0), (x, y1)], fill=(40, 42, 45), width=2)
            # rolety z graffiti na czesci parteru
            if kind == "side":
                T.roller_shutter(d, (W * 0.6, y0, W * 0.85, y1), rng, tags=True)
    # niebieski pas z napisem pod 1. pietrem
    yb = H - fh * PPM
    d.rectangle([0, yb - 0.1 * PPM, W, yb + 0.75 * PPM], fill=POL_BLUE)
    if kind == "front":
        T.sign(d, (W * 0.12, yb, W * 0.88, yb + 0.65 * PPM), "KOMENDA MIEJSKA POLICJI", POL_BLUE, (245, 245, 245), rng)
        # gwiazda-odznaka
        cx, cy, r = W * 0.06, yb + 0.33 * PPM, 0.3 * PPM
        pts = []
        for k in range(10):
            a = -np.pi / 2 + k * np.pi / 5
            rr = r if k % 2 == 0 else r * 0.45
            pts.append((cx + np.cos(a) * rr, cy + np.sin(a) * rr))
        d.polygon(pts, fill=(220, 190, 60))
        # wejscie: szklane drzwi
        ex = W / 2
        d.rectangle([ex - 1.6 * PPM, H - 3.0 * PPM, ex + 1.6 * PPM, H], fill=(70, 72, 75))
        T.glass(d, (ex - 1.5 * PPM, H - 2.9 * PPM, ex + 1.5 * PPM, H), rng)
        d.line([(ex, H - 2.9 * PPM), (ex, H)], fill=(70, 72, 75), width=4)
        d.rectangle([ex - 1.5 * PPM, H - 1.3 * PPM, ex + 1.5 * PPM, H - 1.2 * PPM], fill=(70, 72, 75))
        T.sign(d, (ex - 0.8 * PPM, H - 3.0 * PPM - 0.5 * PPM, ex + 0.8 * PPM, H - 3.0 * PPM), "POLICJA", POL_BLUE,
               (250, 250, 250), rng)
    else:
        T.sign(d, (W * 0.3, yb, W * 0.7, yb + 0.65 * PPM), "POLICJA", POL_BLUE, (245, 245, 245), rng)
    d.rectangle([0, 0, W, 0.9 * PPM], fill=(150, 148, 140))
    T.graffiti(d, (5, H - 1.5 * PPM, W * 0.3, H - 0.2 * PPM), rng, n=1)
    return T.weather(img, rng, dirt=0.28), h


def komenda(sc, rng, x0, y0, x1, y1, floors=4, front="e"):
    F = faces_of(x0, y0, x1, y1)
    h = None
    for k, (a, b) in F.items():
        L = np.linalg.norm(np.subtract(b, a))
        img, h = komenda_facade(L, floors, rng, kind="front" if k == front else "side")
        G.wall(sc, a, b, 0, h, sc.texture(img))
    tar = sc.texture(T.roof_tar(rng), wrap=True, key="tar")
    fp = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    inner = G.offset_poly(fp, -0.3)
    G.cap(sc, inner, h - 0.5, tar, 6.0)
    cw = solid(sc, (150, 148, 140))
    G.walls_loop(sc, inner[::-1], h - 0.5, h, [(cw, 1, 1)] * 4)
    G.ring(sc, fp, inner, h, solid(sc, (175, 173, 165)), 1.0)
    metal = sc.texture(T.weather(Image.new("RGB", (64, 64), (150, 152, 150)), rng, dirt=0.2), wrap=True, key="metal")
    for _ in range(4):
        ax, ay = rng.uniform(x0 + 2, x1 - 4), rng.uniform(y0 + 2, y1 - 4)
        G.box(sc, ax, ay, h - 0.5, ax + rng.uniform(1.2, 2.5), ay + rng.uniform(1, 2), h + rng.uniform(0.6, 1.3), metal,
              tile=1.0)
    # maszt radiowy (kratownica uproszczona)
    mx, my = x0 + 3, y0 + 3
    dark = solid(sc, (60, 60, 62))
    for (dx, dy) in ((0, 0), (0.8, 0), (0, 0.8), (0.8, 0.8)):
        G.box(sc, mx + dx, my + dy, h - 0.5, mx + dx + 0.08, my + dy + 0.08, h + 12, dark)
    for zz in np.arange(h, h + 12, 1.5):
        G.box(sc, mx, my, zz, mx + 0.88, my + 0.88, zz + 0.06, dark)
    G.box(sc, mx + 0.3, my + 0.3, h + 12, mx + 0.5, my + 0.5, h + 15, dark)
    redl = solid(sc, (230, 40, 30))
    G.box(sc, mx + 0.25, my + 0.25, h + 15, mx + 0.55, my + 0.55, h + 15.3, redl)
    # daszek nad wejsciem
    a, b = F[front]
    c = face_point(a, b, 0.5); n = outward(a, b)
    t = (np.asarray(a, float) - np.asarray(b, float)); t /= np.linalg.norm(t)
    q0, q1 = c - t * 2.6, c + t * 2.6
    _slab_n(sc, q0, q1, n, 2.2, 3.3, 3.55, solid(sc, (140, 140, 138)))
    for q in (q0 + n * 2.0, q1 + n * 2.0):
        G.box(sc, q[0] - 0.12, q[1] - 0.12, 0, q[0] + 0.12, q[1] + 0.12, 3.3, solid(sc, (120, 120, 118)))
    # flaga
    flag_t = Image.new("RGB", (60, 36), (240, 240, 240)); ImageDraw.Draw(flag_t).rectangle([0, 18, 60, 36], fill=(210, 30, 50))
    ft = sc.texture(flag_t)
    fx, fy = c[0] + n[0] * 3.2 + t[0] * 4, c[1] + n[1] * 3.2 + t[1] * 4
    G.box(sc, fx - 0.06, fy - 0.06, 0, fx + 0.06, fy + 0.06, 9.0, solid(sc, (200, 200, 200)))
    sc.quad((fx, fy, 7.4), (t[0] * 2.4, t[1] * 2.4, 0), (0, 0, 1.45), ft, flags=F_DOUBLE)
    return h


def _slab_n(sc, q0, q1, n, depth, z0, z1, tex):
    pts = [q0, q1, q1 + n * depth, q0 + n * depth]
    p = np.array(pts)
    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    if area < 0:
        pts = pts[::-1]
    G.prism(sc, [tuple(x) for x in pts], z0, z1, tex, tex)


# ===================================================================== SZPITAL

def szpital_facade(w_m, floors, rng, kind="plain", wall=(214, 208, 192)):
    fh = 3.4
    h = floors * fh + 1.2
    W, H = int(w_m * PPM), int(h * PPM)
    img = Image.new("RGB", (W, H), wall)
    d = ImageDraw.Draw(img)
    # pas parteru: jasnozielona lamperia (PRL)
    d.rectangle([0, H - fh * PPM, W, H], fill=(150, 178, 150))
    nwin = max(1, int(w_m / 2.6))
    for f in range(floors):
        yb = H - f * fh * PPM
        top = yb - fh * PPM + 0.9 * PPM
        for i in range(nwin):
            cx = (i + 0.5) * W / nwin
            if f == 0 and kind == "entrance" and abs(cx - W * 0.25) < 3.5 * PPM:
                continue
            T.window(d, cx, top, 1.4, 1.6, rng, frame=(225, 225, 225), wall=wall, deco=None, lit_p=0.08, panes=2)
        d.rectangle([0, yb - 0.12 * PPM, W, yb], fill=shade(wall, 0.85))
    d.rectangle([0, 0, W, 1.0 * PPM], fill=shade(wall, 0.92))
    if kind in ("entrance", "name"):
        T.sign(d, (W * 0.2, 0.1 * PPM, W * 0.8, 0.95 * PPM), "SZPITAL MIEJSKI", shade(wall, 0.92), (40, 70, 140), rng)
    if kind == "entrance":
        ex = W * 0.25
        d.rectangle([ex - 2.6 * PPM, H - 3.0 * PPM, ex + 2.6 * PPM, H], fill=(80, 82, 85))
        T.glass(d, (ex - 2.4 * PPM, H - 2.85 * PPM, ex + 2.4 * PPM, H), rng)
        for x in (ex - 1.2 * PPM, ex, ex + 1.2 * PPM):
            d.line([(x, H - 2.85 * PPM), (x, H)], fill=(80, 82, 85), width=4)
    if kind in ("entrance", "cross"):
        cx, cy, s = W * (0.06 if kind == "entrance" else 0.5), H - (fh + 1.6) * PPM, 0.6 * PPM
        d.rectangle([cx - s * 1.4, cy - s * 1.4, cx + s * 1.4, cy + s * 1.4], fill=(245, 245, 245))
        d.rectangle([cx - s * 0.35, cy - s, cx + s * 0.35, cy + s], fill=(200, 30, 35))
        d.rectangle([cx - s, cy - s * 0.35, cx + s, cy + s * 0.35], fill=(200, 30, 35))
    T.graffiti(d, (5, H - 1.4 * PPM, W * 0.25, H - 0.2 * PPM), rng, n=1)
    return T.weather(img, rng, dirt=0.22), h


def helipad_tex():
    img = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([4, 4, 196, 196], fill=(90, 92, 95, 255), outline=(235, 235, 235, 255), width=8)
    f = T.font(T.FONT_B, 110)
    d.text((100, 104), "H", font=f, fill=(235, 235, 235, 255), anchor="mm")
    return img


def szpital(sc, rng, x0, y0):
    """L: skrzydlo A (x0..x0+40, y0..y0+14, 5 kond.), skrzydlo B (x0+26..x0+40, y0+14..y0+30, 4 kond.)."""
    A = (x0, y0, x0 + 40, y0 + 14)
    B = (x0 + 26, y0 + 14, x0 + 40, y0 + 30)
    hA = hB = None
    FA = faces_of(*A)
    for k, (a, b) in FA.items():
        L = np.linalg.norm(np.subtract(b, a))
        kind = {"s": "entrance", "e": "cross", "n": "name", "w": "plain"}[k]
        img, hA = szpital_facade(L, 5, rng, kind)
        G.wall(sc, a, b, 0, hA, sc.texture(img))
    FB = faces_of(*B)
    for k in ("e", "s", "w"):
        a, b = FB[k]
        L = np.linalg.norm(np.subtract(b, a))
        img, hB = szpital_facade(L, 4, rng, {"e": "plain", "s": "cross", "w": "plain"}[k])
        G.wall(sc, a, b, 0, hB, sc.texture(img))
    tar = sc.texture(T.roof_tar(rng, (96, 94, 90)), wrap=True, key="tar2")
    rim = solid(sc, (190, 186, 175))
    for (bx0, by0, bx1, by1), hh in ((A, hA), (B, hB)):
        fp = [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)]
        inner = G.offset_poly(fp, -0.3)
        G.cap(sc, inner, hh - 0.6, tar, 6.0)
        G.walls_loop(sc, inner[::-1], hh - 0.6, hh, [(rim, 1, 1)] * 4)
        G.ring(sc, fp, inner, hh, rim, 1.0)
    # maszynownia windy + ladowisko
    metal = sc.texture(T.weather(Image.new("RGB", (64, 64), (160, 160, 158)), rng, dirt=0.2), wrap=True, key="metal")
    G.box(sc, x0 + 3, y0 + 3, hA - 0.6, x0 + 8, y0 + 8, hA + 2.6, solid(sc, (190, 186, 175)))
    G.box(sc, x0 + 10, y0 + 9, hA - 0.6, x0 + 12, y0 + 11, hA + 0.8, metal, tile=1.0)
    hp = sc.texture(helipad_tex())
    zH = hA - 0.55
    G.poly(sc, [(x0 + 26, y0 + 2, zH), (x0 + 36, y0 + 2, zH), (x0 + 36, y0 + 12, zH), (x0 + 26, y0 + 12, zH)], hp,
           (1, 0, 0), (0, -1, 0), 10.0, origin=(x0 + 26, y0 + 12, zH), hint=(0, 0, 1))
    for (ax, ay) in ((x0 + 15, y0 + 4), (x0 + 18, y0 + 4), (x0 + 15, y0 + 8)):
        G.box(sc, ax, ay, hA - 0.6, ax + 2.0, ay + 2.4, hA + 0.9, metal, tile=1.0)
    G.box(sc, x0 + 34, y0 + 22, hB - 0.6, x0 + 35.2, y0 + 23.2, hB + 6.0, sc.texture(T.brick_wall(80, 160, rng), wrap=True),
          tile=2.0)
    # wiata izby przyjec przy skrzydle B (strona zachodnia)
    roof_c = solid(sc, (200, 200, 200))
    G.box(sc, x0 + 18, y0 + 18, 3.6, x0 + 26, y0 + 25, 3.9, roof_c)
    red = sc.texture(_er_sign(), key="er")
    G.panel(sc, (x0 + 18, y0 + 25), (x0 + 18, y0 + 18), 3.6, 3.9, red, out=0.01)
    sc.quad((x0 + 26, y0 + 25, 3.6), (-8, 0, 0), (0, 0, 0.3), red)
    for (px, py) in ((x0 + 18.3, y0 + 18.3), (x0 + 18.3, y0 + 24.7)):
        G.box(sc, px - 0.15, py - 0.15, 0, px + 0.15, py + 0.15, 3.6, solid(sc, (170, 170, 170)))
    # glowne wejscie - daszek
    G.box(sc, x0 + 6, y0 + 14, 3.4, x0 + 14, y0 + 17, 3.7, roof_c)
    for px in (x0 + 6.3, x0 + 13.7):
        G.box(sc, px - 0.15, y0 + 16.5, 0, px + 0.15, y0 + 16.8, 3.4, solid(sc, (170, 170, 170)))
    return hA


def _er_sign():
    img = Image.new("RGB", (400, 30), (200, 30, 35))
    d = ImageDraw.Draw(img)
    d.text((200, 15), "IZBA PRZYJĘĆ  +  SOR", font=T.font(T.FONT_B, 22), fill=(250, 250, 250), anchor="mm")
    return img


# ===================================================================== POJAZDY

def car_tex(color, rng, kind="car", L=4.2, H=0.85):
    W, Hh = int(L * PPM), int(H * PPM)
    img = Image.new("RGB", (W, Hh), color)
    d = ImageDraw.Draw(img)
    d.rectangle([0, Hh * 0.72, W, Hh], fill=(30, 30, 32))
    d.line([(0, Hh * 0.35), (W, Hh * 0.35)], fill=(200, 200, 200), width=2)
    for x in (W * 0.4, W * 0.66):
        d.line([(x, 2), (x, Hh * 0.72)], fill=shade(color, 0.6), width=1)
    for x in (W * 0.18, W * 0.8):
        d.ellipse([x - Hh * 0.38, Hh * 0.38, x + Hh * 0.38, Hh * 1.14], fill=(20, 20, 20))
        d.ellipse([x - Hh * 0.16, Hh * 0.6, x + Hh * 0.16, Hh * 0.92], fill=(130, 130, 130))
    if kind == "police":
        d.rectangle([0, Hh * 0.38, W, Hh * 0.62], fill=POL_BLUE)
        d.text((W / 2, Hh * 0.5), "POLICJA", font=T.font(T.FONT_B, Hh * 0.24), fill=(255, 255, 255), anchor="mm")
    return T.weather(img, rng, dirt=0.25, streaks=False)


def car_end_tex(color, rear=False):
    img = Image.new("RGB", (72, 34), color)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 24, 72, 34], fill=(30, 30, 32))
    c = (190, 30, 30) if rear else (235, 235, 215)
    d.rectangle([3, 8, 16, 16], fill=c); d.rectangle([56, 8, 69, 16], fill=c)
    if not rear:
        d.rectangle([20, 10, 52, 16], fill=(40, 40, 40))
    d.rectangle([22, 18, 50, 23], fill=(220, 220, 220))
    return img


def cabin_tex():
    img = Image.new("RGB", (80, 24), (40, 48, 58))
    d = ImageDraw.Draw(img)
    for x in (0, 38, 77):
        d.rectangle([x, 0, x + 3, 24], fill=(50, 50, 52))
    d.line([(8, 4), (30, 4)], fill=(120, 140, 155), width=2)
    return img


def car(sc, rng, x, y, axis="x", color=None, kind="car", flip=False):
    color = color or [(150, 30, 30), (40, 60, 110), (200, 200, 190), (60, 90, 60), (120, 110, 90), (30, 30, 30),
                      (170, 140, 40), (90, 40, 30), (140, 150, 160)][rng.integers(0, 9)]
    if kind == "police":
        color = (235, 235, 235)
    L, Wd = (4.3, 1.75)
    side = sc.texture(car_tex(color, rng, kind, L))
    front = sc.texture(car_end_tex(color)); rear = sc.texture(car_end_tex(color, True))
    top = solid(sc, color)
    cab = sc.texture(cabin_tex(), key="cabin")
    if axis == "x":
        x0, x1, y0, y1 = x - L / 2, x + L / 2, y - Wd / 2, y + Wd / 2
        fe, re = ("e", "w") if not flip else ("w", "e")
        G.box(sc, x0, y0, 0.15, x1, y1, 1.0, {"n": side, "s": side, fe: front, re: rear, "t": top})
        cx0 = x0 + (1.1 if not flip else 0.9); cx1 = cx0 + 2.2
        G.box(sc, cx0, y0 + 0.1, 1.0, cx1, y1 - 0.1, 1.55, {"n": cab, "s": cab, "e": cab, "w": cab, "t": top})
        if kind == "police":
            G.box(sc, cx0 + 0.9, y0 + 0.3, 1.55, cx0 + 1.2, y1 - 0.3, 1.7, solid(sc, (40, 90, 230)), flags=F_EMISSIVE)
    else:
        x0, x1, y0, y1 = x - Wd / 2, x + Wd / 2, y - L / 2, y + L / 2
        fe, re = ("s", "n") if not flip else ("n", "s")
        G.box(sc, x0, y0, 0.15, x1, y1, 1.0, {"e": side, "w": side, fe: front, re: rear, "t": top})
        cy0 = y0 + (1.1 if not flip else 0.9); cy1 = cy0 + 2.2
        G.box(sc, x0 + 0.1, cy0, 1.0, x1 - 0.1, cy1, 1.55, {"n": cab, "s": cab, "e": cab, "w": cab, "t": top})
        if kind == "police":
            G.box(sc, x0 + 0.3, cy0 + 0.9, 1.55, x1 - 0.3, cy0 + 1.2, 1.7, solid(sc, (40, 90, 230)), flags=F_EMISSIVE)


def ambulans(sc, rng, x, y, axis="x"):
    L, Wd, Hh = 5.8, 2.1, 2.7
    img = Image.new("RGB", (int(L * PPM), int(Hh * PPM)), (238, 236, 225))
    d = ImageDraw.Draw(img)
    W, H = img.size
    d.rectangle([0, H * 0.55, W, H * 0.68], fill=(210, 35, 35))
    d.rectangle([0, H * 0.68, W, H * 0.76], fill=(225, 200, 40))
    d.text((W * 0.55, H * 0.35), "AMBULANS", font=T.font(T.FONT_B, H * 0.13), fill=(200, 30, 30), anchor="mm")
    T.glass(d, (W * 0.05, H * 0.12, W * 0.22, H * 0.45), rng)
    for xx in (W * 0.18, W * 0.8):
        d.ellipse([xx - H * 0.13, H * 0.78, xx + H * 0.13, H * 1.04], fill=(20, 20, 20))
    side = sc.texture(img)
    endt = sc.texture(car_end_tex((238, 236, 225)))
    top = solid(sc, (230, 230, 225))
    if axis == "x":
        G.box(sc, x - L / 2, y - Wd / 2, 0.2, x + L / 2, y + Wd / 2, Hh, {"n": side, "s": side, "e": endt, "w": endt, "t": top})
        G.box(sc, x + L / 2 - 1.4, y - 0.8, Hh, x + L / 2 - 1.1, y + 0.8, Hh + 0.15, solid(sc, (40, 90, 240)), flags=F_EMISSIVE)
    else:
        G.box(sc, x - Wd / 2, y - L / 2, 0.2, x + Wd / 2, y + L / 2, Hh, {"e": side, "w": side, "n": endt, "s": endt, "t": top})
        G.box(sc, x - 0.8, y + L / 2 - 1.4, Hh, x + 0.8, y + L / 2 - 1.1, Hh + 0.15, solid(sc, (40, 90, 240)), flags=F_EMISSIVE)


def tram(sc, rng, x0, y, sections=2, L=13.5):
    Wd, Hh = 2.5, 3.3
    for s in range(sections):
        img = Image.new("RGB", (int(L * PPM), int(Hh * PPM)), (225, 215, 185))
        d = ImageDraw.Draw(img)
        W, H = img.size
        d.rectangle([0, H * 0.6, W, H * 0.88], fill=(170, 35, 40))
        d.rectangle([0, H * 0.88, W, H], fill=(40, 40, 40))
        T.glass(d, (W * 0.03, H * 0.18, W * 0.97, H * 0.52), rng)
        for xx in np.linspace(W * 0.03, W * 0.97, 9):
            d.rectangle([xx - 3, H * 0.18, xx + 3, H * 0.52], fill=(225, 215, 185))
        for xx in (W * 0.18, W * 0.62):
            d.rectangle([xx, H * 0.18, xx + 1.3 * PPM, H * 0.88], fill=(150, 150, 150))
            T.glass(d, (xx + 4, H * 0.22, xx + 1.3 * PPM - 4, H * 0.8), rng)
        d.text((W * 0.9, H * 0.72), "8", font=T.font(T.FONT_B, H * 0.15), fill=(245, 240, 220), anchor="mm")
        T.graffiti(d, (W * 0.3, H * 0.6, W * 0.55, H * 0.86), rng, n=1)
        side = sc.texture(T.weather(img, rng, dirt=0.2, streaks=False))
        end = Image.new("RGB", (100, 132), (225, 215, 185))
        de = ImageDraw.Draw(end)
        de.rectangle([0, 80, 100, 116], fill=(170, 35, 40)); T.glass(de, (8, 14, 92, 66), rng)
        de.rectangle([20, 2, 80, 12], fill=(20, 20, 20))
        de.text((50, 7), "8  RYNEK", font=T.font(T.FONT_B, 9), fill=(255, 170, 0), anchor="mm")
        endt = sc.texture(end)
        xs = x0 + s * (L + 0.4)
        G.box(sc, xs, y - Wd / 2, 0.35, xs + L, y + Wd / 2, Hh, {"n": side, "s": side, "e": endt, "w": endt,
                                                                   "t": solid(sc, (130, 130, 128))})
        G.box(sc, xs + 3, y - 0.7, Hh, xs + 6, y + 0.7, Hh + 0.35, solid(sc, (110, 110, 110)))
    dark = solid(sc, (40, 40, 40))
    px = x0 + 4.5
    G.box(sc, px - 0.9, y - 0.05, Hh + 0.35, px + 0.9, y + 0.05, Hh + 1.2, dark)
    G.box(sc, px - 0.05, y - 0.9, Hh + 1.2, px + 0.05, y + 0.9, Hh + 1.26, dark)


# ===================================================================== RESZTA

def trees(sc, rng, n=4):
    out = []
    for i in range(n):
        col = [(70, 100, 50), (82, 108, 52), (60, 90, 55), (95, 105, 50)][i % 4]
        out.append(sc.texture(T.tree_sprite(rng, 240, 330, col)))
    return out


def tree(sc, rng, texs, x, y, s=1.0):
    w, h = 6.0 * s * rng.uniform(0.85, 1.15), 9.5 * s * rng.uniform(0.85, 1.15)
    from geometry import billboard
    billboard(sc, x, y, 0.1, w, h, texs[rng.integers(0, len(texs))])


def lamp(sc, x, y, dx=0.0, dy=1.0, z=0.15):
    c = solid(sc, (48, 54, 52))
    G.box(sc, x - 0.08, y - 0.08, z, x + 0.08, y + 0.08, z + 6.0, c)
    ex, ey = x + dx * 1.1, y + dy * 1.1
    G.box(sc, min(x, ex) - 0.05, min(y, ey) - 0.05, z + 5.9, max(x, ex) + 0.05, max(y, ey) + 0.05, z + 6.0, c)
    G.box(sc, ex - 0.2, ey - 0.2, z + 5.75, ex + 0.2, ey + 0.2, z + 5.95, c)


def kiosk(sc, rng, x, y):
    img = Image.new("RGB", (int(2.6 * PPM), int(2.6 * PPM)), (60, 110, 80))
    d = ImageDraw.Draw(img)
    W, H = img.size
    T.glass(d, (6, H * 0.3, W - 6, H * 0.75), rng)
    for _ in range(20):
        px, py = rng.uniform(8, W - 12), rng.uniform(H * 0.32, H * 0.72)
        d.rectangle([px, py, px + 6, py + 8], fill=jitter((180, 160, 120), rng, 70))
    T.sign(d, (4, 4, W - 4, H * 0.22), "KIOSK", (200, 150, 30), (30, 30, 30), rng)
    T.graffiti(d, (4, H * 0.78, W - 4, H - 4), rng, n=1)
    t = sc.texture(T.weather(img, rng))
    G.box(sc, x, y, 0.15, x + 2.6, y + 2.0, 2.75, {"n": t, "e": t, "s": t, "w": t})
    G.box(sc, x - 0.25, y - 0.25, 2.75, x + 2.85, y + 2.25, 2.95, solid(sc, (60, 60, 60)))


def bench(sc, x, y, axis="x"):
    wood = solid(sc, (110, 80, 50)); iron = solid(sc, (40, 40, 40))
    if axis == "x":
        G.box(sc, x, y, 0.55, x + 1.8, y + 0.5, 0.62, wood)
        G.box(sc, x, y, 0.62, x + 1.8, y + 0.08, 1.0, wood)
        for xx in (x + 0.1, x + 1.6):
            G.box(sc, xx, y, 0.15, xx + 0.08, y + 0.5, 0.55, iron)
    else:
        G.box(sc, x, y, 0.55, x + 0.5, y + 1.8, 0.62, wood)
        G.box(sc, x, y, 0.62, x + 0.08, y + 1.8, 1.0, wood)
        for yy in (y + 0.1, y + 1.6):
            G.box(sc, x, yy, 0.15, x + 0.5, yy + 0.08, 0.55, iron)


def bin_(sc, x, y):
    G.cylinder(sc, x, y, 0.25, 0.15, 0.95, solid(sc, (70, 80, 70)), solid(sc, (25, 25, 25)), n=10)
