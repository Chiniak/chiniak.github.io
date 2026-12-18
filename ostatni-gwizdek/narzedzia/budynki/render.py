"""Mini-silnik do prerenderowanej grafiki izometrycznej (styl RTS ~2000-2004).
Trojkaty z teksturami, z-bufor, cienie od slonca (shadow map + PCF), ambient occlusion
z kilku kierunkow nieba, oswietlenie cieple slonce / chlodne niebo, supersampling.
Wspolrzedne swiata w metrach: x = wschod, y = poludnie, z = gora.
"""
import numpy as np
from PIL import Image

ZF = 1.2247449  # wysokosc pionowego metra na ekranie (rzut dimetryczny 2:1)
CAM = np.array([1.0, 1.0, 0.8164966]); CAM /= np.linalg.norm(CAM)

F_DOUBLE = 1      # dwustronny (bez odrzucania tylnych scian)
F_SHADOW_ONLY = 2 # tylko rzuca cien, niewidoczny
F_CAMERA_ONLY = 4 # widoczny, nie rzuca cienia
F_NOCAST = 8      # nie rzuca cienia (ziemia)
F_CATCHER = 16    # niewidzialna ziemia lapiaca cien (sprite'y)
F_EMISSIVE = 32   # swieci (neon) - bez oswietlenia


class Scene:
    def __init__(self):
        self.tex, self.tex_wrap, self.tex_alpha = [], [], []
        self.V, self.UV, self.TI, self.FL, self.HINT = [], [], [], [], []
        self._cache = {}

    def texture(self, img, wrap=False, key=None):
        if key is not None and key in self._cache:
            return self._cache[key]
        a = np.asarray(img.convert("RGBA")).astype(np.float32) / 255.0
        self.tex.append(a)
        self.tex_wrap.append(wrap)
        self.tex_alpha.append(bool((a[..., 3] < 0.99).any()))
        idx = len(self.tex) - 1
        if key is not None:
            self._cache[key] = idx
        return idx

    def tri(self, a, b, c, ta, tb, tc, tex, flags=0, hint=None):
        self.V.append([a, b, c]); self.UV.append([ta, tb, tc])
        self.TI.append(tex); self.FL.append(flags)
        self.HINT.append(hint if hint is not None else (0, 0, 0))

    def quad(self, o, u, v, tex, su=1.0, sv=1.0, uv0=(0.0, 0.0), flags=0, hint=None):
        o = np.asarray(o, float); u = np.asarray(u, float); v = np.asarray(v, float)
        p0, p1, p2, p3 = o, o + u, o + u + v, o + v
        s0, t0 = uv0
        self.tri(p0, p1, p2, (s0, t0), (s0 + su, t0), (s0 + su, t0 + sv), tex, flags, hint)
        self.tri(p0, p2, p3, (s0, t0), (s0 + su, t0 + sv), (s0, t0 + sv), tex, flags, hint)

    def extend(self, other_tris):
        for t in other_tris:
            self.tri(*t)


def _normals(V, HINT):
    n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    flip = (HINT * n).sum(1) < 0
    n[flip] *= -1
    return n


def sample(tex, u, v, wrap):
    H, W = tex.shape[:2]
    if wrap:
        x = (u % 1.0) * W - 0.5
        y = ((1.0 - v) % 1.0) * H - 0.5
    else:
        x = np.clip(u, 0, 1) * W - 0.5
        y = np.clip(1.0 - v, 0, 1) * H - 0.5
    x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64)
    fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    if wrap:
        x0m, x1m = x0 % W, (x0 + 1) % W
        y0m, y1m = y0 % H, (y0 + 1) % H
    else:
        x0m, x1m = np.clip(x0, 0, W - 1), np.clip(x0 + 1, 0, W - 1)
        y0m, y1m = np.clip(y0, 0, H - 1), np.clip(y0 + 1, 0, H - 1)
    c = (tex[y0m, x0m] * (1 - fx) * (1 - fy) + tex[y0m, x1m] * fx * (1 - fy) +
         tex[y1m, x0m] * (1 - fx) * fy + tex[y1m, x1m] * fx * fy)
    return c


def raster(P, D, W, H, ids, UV, TI, scene):
    zb = np.full((H, W), -np.inf, np.float32)
    idb = np.full((H, W), -1, np.int32)
    B1 = np.zeros((H, W), np.float32); B2 = np.zeros((H, W), np.float32)
    eps = 1e-4
    for k in range(len(P)):
        p = P[k]
        x0 = max(int(np.floor(p[:, 0].min())), 0); x1 = min(int(np.ceil(p[:, 0].max())), W - 1)
        y0 = max(int(np.floor(p[:, 1].min())), 0); y1 = min(int(np.ceil(p[:, 1].max())), H - 1)
        if x1 < x0 or y1 < y0:
            continue
        (ax, ay), (bx, by), (cx, cy) = p
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(area) < 1e-9:
            continue
        X = (np.arange(x0, x1 + 1, dtype=np.float32) + 0.5)[None, :]
        Y = (np.arange(y0, y1 + 1, dtype=np.float32) + 0.5)[:, None]
        w1 = ((X - ax) * (cy - ay) - (Y - ay) * (cx - ax)) / area
        w2 = ((bx - ax) * (Y - ay) - (by - ay) * (X - ax)) / area
        w0 = 1 - w1 - w2
        m = (w0 >= -eps) & (w1 >= -eps) & (w2 >= -eps)
        if not m.any():
            continue
        d = D[k]
        z = d[0] * w0 + d[1] * w1 + d[2] * w2
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        m &= z > sub
        t = TI[k]
        if scene.tex_alpha[t] and m.any():
            uv = UV[k]
            yy, xx = np.nonzero(m)
            a0, a1, a2 = w0[yy, xx], w1[yy, xx], w2[yy, xx]
            u = uv[0, 0] * a0 + uv[1, 0] * a1 + uv[2, 0] * a2
            v = uv[0, 1] * a0 + uv[1, 1] * a1 + uv[2, 1] * a2
            tex = scene.tex[t]
            Ht, Wt = tex.shape[:2]
            if scene.tex_wrap[t]:
                xi = ((u % 1.0) * Wt).astype(int) % Wt; yi = (((1 - v) % 1.0) * Ht).astype(int) % Ht
            else:
                xi = np.clip((u * Wt).astype(int), 0, Wt - 1); yi = np.clip(((1 - v) * Ht).astype(int), 0, Ht - 1)
            keep = tex[yi, xi, 3] > 0.5
            m[yy[~keep], xx[~keep]] = False
        if not m.any():
            continue
        sub[m] = z[m]
        idb[y0:y1 + 1, x0:x1 + 1][m] = ids[k]
        B1[y0:y1 + 1, x0:x1 + 1][m] = w1[m]
        B2[y0:y1 + 1, x0:x1 + 1][m] = w2[m]
    return zb, idb, B1, B2


class ShadowMap:
    def __init__(self, scene, V, UV, TI, FL, direction, ppm):
        s = np.asarray(direction, float); s /= np.linalg.norm(s)
        e1 = np.cross(s, [0, 0, 1.0]); e1 /= np.linalg.norm(e1)
        e2 = np.cross(e1, s)
        self.s, self.e1, self.e2, self.ppm = s, e1, e2, ppm
        sel = np.nonzero((FL & (F_CAMERA_ONLY | F_NOCAST | F_CATCHER)) == 0)[0]
        Vs = V[sel]
        P = np.stack([Vs @ e1, Vs @ e2], -1) * ppm
        self.off = P.reshape(-1, 2).min(0) - 4
        P = P - self.off
        Wd, Hd = (P.reshape(-1, 2).max(0) + 4).astype(int)
        D = Vs @ s
        self.zb, _, _, _ = raster(P, D, Wd, Hd, sel, UV[sel], TI[sel], scene)
        self.W, self.H = Wd, Hd

    def lit(self, pts, bias=0.06, pcf=1):
        u = (pts @ self.e1) * self.ppm - self.off[0]
        v = (pts @ self.e2) * self.ppm - self.off[1]
        d = pts @ self.s + bias
        acc = np.zeros(len(pts), np.float32); n = 0
        for oy in range(-pcf, pcf + 1):
            for ox in range(-pcf, pcf + 1):
                xi = np.clip((u + ox).astype(int), 0, self.W - 1)
                yi = np.clip((v + oy).astype(int), 0, self.H - 1)
                acc += d >= self.zb[yi, xi]
                n += 1
        return acc / n


SUN = np.array([-0.42, 0.62, 0.95])


def render(scene, K=10, ss=2, sun=SUN, ao_dirs=10, margin=24, transparent=False, bg=(0.08, 0.08, 0.09),
           sun_col=(1.0, 0.93, 0.80), sky_col=(0.62, 0.68, 0.80), shadow_ppm=None, verbose=True,
           night=False, zs=1.0, info=None):
    V = np.array(scene.V, np.float64)
    if zs != 1.0:
        V = V.copy(); V[..., 2] *= zs
    UV = np.array(scene.UV, np.float64)
    TI = np.array(scene.TI, np.int64)
    FL = np.array(scene.FL, np.int64)
    NR = _normals(V, np.array(scene.HINT, float))
    sun = np.asarray(sun, float); sun /= np.linalg.norm(sun)
    Ks = K * ss
    if shadow_ppm is None:
        shadow_ppm = Ks * 0.75

    facing = (NR @ CAM) > 1e-5
    vis = ((FL & F_SHADOW_ONLY) == 0) & (facing | ((FL & F_DOUBLE) != 0) | ((FL & F_CATCHER) != 0))
    sel = np.nonzero(vis)[0]
    Vs = V[sel]
    P = np.stack([(Vs[..., 0] - Vs[..., 1]) * Ks, ((Vs[..., 0] + Vs[..., 1]) * 0.5 - Vs[..., 2] * ZF) * Ks], -1)
    mn = P.reshape(-1, 2).min(0) - margin * ss
    P -= mn
    W, H = (P.reshape(-1, 2).max(0) + margin * ss).astype(int)
    D = Vs @ CAM
    # rysuj od najdalszych (mniej nadpisan)
    order = np.argsort(D.mean(1))
    if verbose:
        print(f"  raster {len(sel)} trojkatow, {W}x{H}")
    zb, idb, B1, B2 = raster(P[order], D[order], W, H, sel[order], UV[sel][order], TI[sel][order], scene)

    if verbose:
        print("  cienie...")
    sm = ShadowMap(scene, V, UV, TI, FL, sun, shadow_ppm)
    aos = []
    if ao_dirs:
        rng = np.random.default_rng(3)
        for i in range(ao_dirs):
            az = 2 * np.pi * (i + rng.random() * 0.5) / ao_dirs
            el = np.radians(28 + 40 * ((i * 7) % ao_dirs) / ao_dirs)
            d = [np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)]
            aos.append(ShadowMap(scene, V, UV, TI, FL, d, max(4.0, shadow_ppm * 0.4)))

    valid = idb >= 0
    ids = idb[valid]
    b1 = B1[valid].astype(np.float64); b2 = B2[valid].astype(np.float64); b0 = 1 - b1 - b2
    pos = V[ids, 0] * b0[:, None] + V[ids, 1] * b1[:, None] + V[ids, 2] * b2[:, None]
    uv = UV[ids, 0] * b0[:, None] + UV[ids, 1] * b1[:, None] + UV[ids, 2] * b2[:, None]
    nrm = NR[ids].copy()
    dbl = (FL[ids] & F_DOUBLE) != 0
    back = dbl & ((nrm @ CAM) < 0)
    nrm[back] *= -1
    tid = TI[ids]
    alb = np.zeros((len(ids), 4), np.float32)
    order = np.argsort(tid, kind="stable")
    st = tid[order]
    bounds = np.flatnonzero(np.diff(st)) + 1
    for grp in np.split(order, bounds):
        if len(grp) == 0:
            continue
        t = tid[grp[0]]
        alb[grp] = sample(scene.tex[t], uv[grp, 0], uv[grp, 1], scene.tex_wrap[t])

    if verbose:
        print("  oswietlenie...")
    pts = pos + nrm * 0.07
    lit = sm.lit(pts, bias=0.05, pcf=1)
    ndl = np.clip(nrm @ sun, 0, 1)
    if aos:
        ao = np.mean([a.lit(pts, bias=0.12, pcf=1) for a in aos], axis=0)
    else:
        ao = np.ones(len(ids))
    sky = (0.55 + 0.25 * np.clip(nrm[:, 2], -1, 1)) * (0.30 + 0.70 * ao)
    light = sky[:, None] * np.array(sky_col) + (ndl * lit)[:, None] * np.array(sun_col) * 1.05
    emis = (FL[ids] & F_EMISSIVE) != 0
    if night:
        # swiatlo latarni od ulicy: cieple, slabnie z wysokoscia (z w metrach realnych)
        zr = pos[:, 2] / zs
        street = np.clip(1 - zr / 9.0, 0, 1) ** 1.6 * (0.25 + 0.75 * ao) * (1 - np.clip(nrm[:, 2], 0, 1) * 0.6)
        light = light + street[:, None] * np.array([1.0, 0.62, 0.30]) * 0.55
        r_, g_, b_ = alb[:, 0], alb[:, 1], alb[:, 2]
        glow = (r_ > 0.88) & (g_ > 0.50) & ((r_ - b_) > 0.30 * r_) & (b_ < 0.86) & ~((FL[ids] & F_CATCHER) != 0)
        emis = emis | glow
    col = alb[:, :3] * light
    col[emis] = alb[emis, :3] * (1.25 if night else 1.15)
    col = np.clip(col, 0, 1)

    catcher = (FL[ids] & F_CATCHER) != 0
    out = np.zeros((H, W, 4), np.float32)
    rgb = np.zeros((len(ids), 3)); a = np.ones(len(ids))
    rgb[:] = col
    if catcher.any():
        sh = (1 - lit[catcher]) * 0.85 + np.clip(0.8 - ao[catcher], 0, 1) * 1.5
        rgb[catcher] = 0.05
        a[catcher] = np.clip(sh * 0.75, 0, 1)
    out[valid, :3] = rgb
    out[valid, 3] = a
    if night and emis.any():
        from PIL import ImageFilter
        em = np.zeros((H, W, 3), np.float32)
        tmp = np.zeros((len(ids), 3), np.float32); tmp[emis] = rgb[emis]
        em[valid] = tmp
        eim = Image.fromarray((np.clip(em, 0, 1) * 255).astype(np.uint8))
        bl = np.asarray(eim.filter(ImageFilter.GaussianBlur(3.5 * ss))).astype(np.float32) / 255
        out[..., :3] += bl * 0.9 * (out[..., 3:4] > 0)
    if info is not None:
        info["origin"] = (-mn / ss).tolist()
    if not transparent:
        bg = np.array(bg)
        out[..., :3] = out[..., :3] * out[..., 3:4] + bg * (1 - out[..., 3:4])
        out[..., 3] = 1
    img = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")
    if ss > 1:
        img = img.resize((W // ss, H // ss), Image.LANCZOS)
    return img


def grade(img, sat=0.85, contrast=1.06, warm=(1.02, 1.0, 0.96), sharpen=True):
    """Lekko wyblakla, 'pre-renderowana' kolorystyka z ok. 2002 r."""
    from PIL import ImageEnhance, ImageFilter
    a = img.getchannel("A")
    rgb = img.convert("RGB")
    rgb = ImageEnhance.Color(rgb).enhance(sat)
    rgb = ImageEnhance.Contrast(rgb).enhance(contrast)
    arr = np.asarray(rgb).astype(np.float32) * np.array(warm)
    rgb = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    if sharpen:
        rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    rgb.putalpha(a)
    return rgb
