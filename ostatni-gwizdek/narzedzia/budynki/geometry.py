"""Bryly: sciany po obrysie, prostopadlosciany, dachy (dwuspadowy, kopertowy, mansardowy, plaski
z attyka), gzymsy, kominy, lukarny, rekwizyty (kosze, worki, skrzynki, latarnie, samochody)."""
import numpy as np
from render import F_DOUBLE, F_SHADOW_ONLY, F_CAMERA_ONLY, F_EMISSIVE

Z = np.array([0, 0, 1.0])


def poly(sc, pts, tex, udir, vdir, tile=1.0, origin=None, flags=0, hint=None, uscale=None, vscale=None):
    """Plaski wielokat wypukly (wachlarz). UV = rzut na udir/vdir, podzielony przez tile."""
    pts = [np.asarray(p, float) for p in pts]
    o = pts[0] if origin is None else np.asarray(origin, float)
    udir = np.asarray(udir, float); udir /= np.linalg.norm(udir)
    vdir = np.asarray(vdir, float); vdir /= np.linalg.norm(vdir)
    us = uscale if uscale else tile; vs = vscale if vscale else tile
    uv = [(((p - o) @ udir) / us, ((p - o) @ vdir) / vs) for p in pts]
    if hint is None:
        hint = np.cross(pts[1] - pts[0], pts[2] - pts[0])
    for i in range(1, len(pts) - 1):
        sc.tri(pts[0], pts[i], pts[i + 1], uv[0], uv[i], uv[i + 1], tex, flags, hint)


def wall(sc, a, b, z0, z1, tex, su=1.0, sv=1.0, uv0=(0, 0), flags=0):
    """Sciana od a do b (2D). Zewnatrz jest po lewej przy chodzeniu w kierunku ekran-zgodnym
    (obrys podawany: polnoc->wschod->poludnie->zachod)."""
    a = np.array([a[0], a[1], z0], float); b = np.array([b[0], b[1], z0], float)
    sc.quad(a, b - a, [0, 0, z1 - z0], tex, -su, sv, (uv0[0] + su, uv0[1]), flags)


def walls_loop(sc, pts, z0, z1, texs):
    n = len(pts)
    for i in range(n):
        t = texs[i] if isinstance(texs, (list, tuple)) else texs
        if t is None:
            continue
        if isinstance(t, tuple):
            wall(sc, pts[i], pts[(i + 1) % n], z0, z1, t[0], t[1], t[2])
        else:
            wall(sc, pts[i], pts[(i + 1) % n], z0, z1, t)


def ring(sc, outer, inner, z, tex, tile=1.0):
    """Pierscien (np. czapa attyki) miedzy obrysem zewnetrznym a wewnetrznym."""
    n = len(outer)
    for i in range(n):
        a, b = outer[i], outer[(i + 1) % n]; c, d = inner[(i + 1) % n], inner[i]
        cap(sc, [a, b, c, d], z, tex, tile)


def cap(sc, pts, z, tex, tile=4.0, flags=0):
    p3 = [(p[0], p[1], z) for p in pts]
    poly(sc, p3, tex, (1, 0, 0), (0, -1, 0), tile, origin=(0, 0, z), flags=flags, hint=Z)


def offset_poly(pts, d):
    """Przesuniecie obrysu wypuklego na zewnatrz o d (obrys w kolejnosci jak w walls_loop)."""
    pts = [np.asarray(p, float) for p in pts]
    n = len(pts)
    lines = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        t = (b - a) / np.linalg.norm(b - a)
        out = np.array([t[1], -t[0]])  # lewa strona (u x z)
        lines.append((a + out * d, t))
    res = []
    for i in range(n):
        p1, t1 = lines[i - 1]; p2, t2 = lines[i]
        A = np.array([t1, -t2]).T
        s = np.linalg.solve(A, p2 - p1)
        res.append(p1 + t1 * s[0])
    return res


def prism(sc, pts, z0, z1, side_tex, top_tex, side_tile=None, top_tile=4.0, flags=0):
    n = len(pts)
    for i in range(n):
        a, b = np.asarray(pts[i], float), np.asarray(pts[(i + 1) % n], float)
        L = np.linalg.norm(b - a)
        if side_tile:
            wall(sc, a, b, z0, z1, side_tex, L / side_tile, (z1 - z0) / side_tile, flags=flags)
        else:
            wall(sc, a, b, z0, z1, side_tex, flags=flags)
    if top_tex is not None:
        cap(sc, pts, z1, top_tex, top_tile, flags)


def box(sc, x0, y0, z0, x1, y1, z1, faces, tile=None, flags=0):
    """faces: dict n/e/s/w/t -> tex (albo jeden tex dla wszystkich). tile: powtarzanie tekstury w m."""
    if not isinstance(faces, dict):
        faces = {k: faces for k in "nestw"}
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    keys = "nesw"
    for i, k in enumerate(keys):
        t = faces.get(k)
        if t is None:
            continue
        a, b = np.asarray(pts[i], float), np.asarray(pts[(i + 1) % 4], float)
        L = np.linalg.norm(b - a)
        if tile:
            wall(sc, a, b, z0, z1, t, L / tile, (z1 - z0) / tile, flags=flags)
        else:
            wall(sc, a, b, z0, z1, t, flags=flags)
    if faces.get("t") is not None:
        cap(sc, pts, z1, faces["t"], tile or 4.0, flags)


def gable_roof(sc, x0, y0, x1, y1, z, rh, roof_tex, gable_tex, axis="x", ov=0.35, tile=4.0, gable_tiles=None):
    if axis == "x":
        ym = (y0 + y1) / 2
        a = ym - (y0 - ov)
        L = (x1 - x0) + 2 * ov
        sl = np.hypot(a, rh)
        sc.quad((x0 - ov, y0 - ov, z), (L, 0, 0), (0, a, rh), roof_tex, L / tile, sl / tile, hint=(0, -1, 1))
        sc.quad((x1 + ov, y1 + ov, z), (-L, 0, 0), (0, -a, rh), roof_tex, L / tile, sl / tile, hint=(0, 1, 1))
        if gable_tex is not None:
            gt = gable_tiles
            sc.tri((x1, y0, z), (x1, y1, z), (x1, ym, z + rh), (1 if not gt else (y1 - y0) / gt, 0), (0, 0),
                   (0.5 if not gt else (ym - y0) / gt, 1 if not gt else rh / gt), gable_tex, 0, (1, 0, 0))
            sc.tri((x0, y1, z), (x0, y0, z), (x0, ym, z + rh), (1 if not gt else (y1 - y0) / gt, 0), (0, 0),
                   (0.5 if not gt else (ym - y0) / gt, 1 if not gt else rh / gt), gable_tex, 0, (-1, 0, 0))
    else:
        xm = (x0 + x1) / 2
        a = xm - (x0 - ov)
        L = (y1 - y0) + 2 * ov
        sl = np.hypot(a, rh)
        sc.quad((x0 - ov, y1 + ov, z), (0, -L, 0), (a, 0, rh), roof_tex, L / tile, sl / tile, hint=(-1, 0, 1))
        sc.quad((x1 + ov, y0 - ov, z), (0, L, 0), (-a, 0, rh), roof_tex, L / tile, sl / tile, hint=(1, 0, 1))
        if gable_tex is not None:
            gt = gable_tiles
            sc.tri((x1, y1, z), (x0, y1, z), (xm, y1, z + rh), (1 if not gt else (x1 - x0) / gt, 0), (0, 0),
                   (0.5 if not gt else (xm - x0) / gt, 1 if not gt else rh / gt), gable_tex, 0, (0, 1, 0))
            sc.tri((x0, y0, z), (x1, y0, z), (xm, y0, z + rh), (1 if not gt else (x1 - x0) / gt, 0), (0, 0),
                   (0.5 if not gt else (xm - x0) / gt, 1 if not gt else rh / gt), gable_tex, 0, (0, -1, 0))


def hip_roof(sc, x0, y0, x1, y1, z, rh, tex, ov=0.35, tile=4.0):
    X0, Y0, X1, Y1 = x0 - ov, y0 - ov, x1 + ov, y1 + ov
    dx, dy = X1 - X0, Y1 - Y0
    if dx >= dy:
        r = dy / 2
        top = [(X0 + r, (Y0 + Y1) / 2, z + rh), (X1 - r, (Y0 + Y1) / 2, z + rh)]
        faces = [
            ([(X0, Y0, z), (X1, Y0, z), top[1], top[0]], (1, 0, 0)),
            ([(X1, Y0, z), (X1, Y1, z), top[1]], (0, 1, 0)),
            ([(X1, Y1, z), (X0, Y1, z), top[0], top[1]], (-1, 0, 0)),
            ([(X0, Y1, z), (X0, Y0, z), top[0]], (0, -1, 0)),
        ]
    else:
        r = dx / 2
        top = [((X0 + X1) / 2, Y0 + r, z + rh), ((X0 + X1) / 2, Y1 - r, z + rh)]
        faces = [
            ([(X0, Y0, z), (X1, Y0, z), top[0]], (1, 0, 0)),
            ([(X1, Y0, z), (X1, Y1, z), top[1], top[0]], (0, 1, 0)),
            ([(X1, Y1, z), (X0, Y1, z), top[1]], (-1, 0, 0)),
            ([(X0, Y1, z), (X0, Y0, z), top[0], top[1]], (0, -1, 0)),
        ]
    for pts, ud in faces:
        p = [np.asarray(q, float) for q in pts]
        nrm = np.cross(p[1] - p[0], p[2] - p[0])
        if nrm[2] < 0:
            nrm = -nrm
        vd = np.cross(nrm, ud)
        if vd[2] < 0:
            vd = -vd
        poly(sc, p, tex, ud, vd, tile, origin=p[0], hint=nrm)


def mansard(sc, x0, y0, x1, y1, z, tex_low, tex_top, h1=2.6, inset=0.9, h2=1.0, tile=4.0):
    """Dach mansardowy: strome dolne polacie + lagodna gora (kopertowa)."""
    X0, Y0, X1, Y1 = x0 - 0.2, y0 - 0.2, x1 + 0.2, y1 + 0.2
    I0, J0, I1, J1 = x0 + inset, y0 + inset, x1 - inset, y1 - inset
    lo = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
    hi = [(I0, J0), (I1, J0), (I1, J1), (I0, J1)]
    uds = [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0)]
    for i in range(4):
        a, b = lo[i], lo[(i + 1) % 4]; c, d = hi[(i + 1) % 4], hi[i]
        p = [np.array([a[0], a[1], z]), np.array([b[0], b[1], z]), np.array([c[0], c[1], z + h1]),
             np.array([d[0], d[1], z + h1])]
        nrm = np.cross(p[1] - p[0], p[2] - p[0])
        if nrm[2] < 0:
            nrm = -nrm
        vd = np.cross(nrm, uds[i]); vd = vd if vd[2] > 0 else -vd
        poly(sc, p, tex_low, uds[i], vd, tile, origin=p[0], hint=nrm)
    hip_roof(sc, I0, J0, I1, J1, z + h1, h2, tex_top, ov=0.0, tile=tile)


def dormer(sc, cx, y_face, z_base, w, h, face_tex, roof_tex, side_tex, depth=1.6, face="s"):
    """Lukarna na polaci; face 's' (+y) lub 'e' (+x). Bryla wchodzi w dach (z-bufor sam przytnie)."""
    if face == "s":
        x0, x1 = cx - w / 2, cx + w / 2
        y1 = y_face; y0 = y_face - depth
        box(sc, x0, y0, z_base, x1, y1, z_base + h, {"s": face_tex, "e": side_tex, "w": side_tex})
        gable_roof(sc, x0, y0, x1, y1 + 0.15, z_base + h, w * 0.4, roof_tex, side_tex, axis="y", ov=0.12, tile=2.0)
    else:
        y0, y1 = cx - w / 2, cx + w / 2
        x1 = y_face; x0 = y_face - depth
        box(sc, x0, y0, z_base, x1, y1, z_base + h, {"e": face_tex, "s": side_tex, "n": side_tex})
        gable_roof(sc, x0, y0, x1 + 0.15, y1, z_base + h, w * 0.4, roof_tex, side_tex, axis="x", ov=0.12, tile=2.0)


def chimney(sc, x, y, z0, z1, brick_tex, top_tex, s=0.7):
    box(sc, x - s / 2, y - s / 2, z0, x + s / 2, y + s / 2, z1, {"n": brick_tex, "e": brick_tex, "s": brick_tex,
                                                                     "w": brick_tex, "t": top_tex}, tile=1.5)
    box(sc, x - s / 2 - 0.08, y - s / 2 - 0.08, z1, x + s / 2 + 0.08, y + s / 2 + 0.08, z1 + 0.15,
        {"n": top_tex, "e": top_tex, "s": top_tex, "w": top_tex, "t": top_tex}, tile=1.0)


def cylinder(sc, cx, cy, r, z0, z1, side_tex, top_tex, n=10, su=1.0):
    pts = [(cx + r * np.cos(2 * np.pi * i / n), cy + r * np.sin(2 * np.pi * i / n)) for i in range(n)]
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        wall(sc, a, b, z0, z1, side_tex, su / n, 1.0, uv0=(su * i / n, 0))
    if top_tex is not None:
        cap(sc, pts, z1, top_tex, 2 * r)


def pyramid(sc, cx, cy, z0, base, h, tex, tile=2.0, n=4, rot=np.pi / 4):
    pts = [np.array([cx + base * np.cos(rot - 2 * np.pi * i / n), cy + base * np.sin(rot - 2 * np.pi * i / n), z0])
           for i in range(n)]
    apex = np.array([cx, cy, z0 + h])
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        nrm = np.cross(b - a, apex - a)
        if nrm[2] < 0:
            nrm = -nrm
        ud = b - a
        vd = np.cross(nrm, ud); vd = vd if vd[2] > 0 else -vd
        poly(sc, [a, b, apex], tex, ud, vd, tile, origin=a, hint=nrm)


def billboard(sc, x, y, z, w, h, tex, flags=0):
    """Plaszczyzna zwrocona do kamery (drzewa) + druga, zwrocona do slonca, tylko dla cienia."""
    from render import SUN
    r = np.array([1.0, -1.0, 0]) / np.sqrt(2)
    sc.quad((x - r[0] * w / 2, y - r[1] * w / 2, z), r * w, (0, 0, h), tex, flags=flags | F_CAMERA_ONLY | F_DOUBLE)
    s = SUN[:2] / np.linalg.norm(SUN[:2])
    r2 = np.array([s[1], -s[0], 0])
    sc.quad((x - r2[0] * w / 2, y - r2[1] * w / 2, z), r2 * w, (0, 0, h), tex, flags=F_SHADOW_ONLY | F_DOUBLE)


def panel(sc, a, b, z0, z1, tex, flags=0, out=0.0):
    """Plaski panel (szyld, neon) odsuniety o 'out' od sciany a->b."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([t[1], -t[0]])
    a2, b2 = a + n * out, b + n * out
    wall(sc, a2, b2, z0, z1, tex, flags=flags)


def hanging_sign(sc, x, y, z, w, h, tex, normal_axis="x", frame_tex=None):
    """Szyld na wysiegniku, prostopadly do sciany (dwustronny)."""
    if normal_axis == "x":  # sciana o normalnej +x -> szyld w plaszczyznie x-z
        sc.quad((x, y, z), (w, 0, 0), (0, 0, h), tex, flags=F_DOUBLE)
        if frame_tex is not None:
            box(sc, x - 0.05, y - 0.03, z + h, x + w + 0.1, y + 0.03, z + h + 0.06, frame_tex)
    else:
        sc.quad((x, y, z), (0, w, 0), (0, 0, h), tex, flags=F_DOUBLE)
        if frame_tex is not None:
            box(sc, x - 0.03, y - 0.05, z + h, x + 0.03, y + w + 0.1, z + h + 0.06, frame_tex)
