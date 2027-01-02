"""Proceduralny, bezszwowy kafelek: popekany asfalt + chodnik, studzienka, smieci.
Styl: pre-renderowane 3D z gier RTS ~2003 (mapa wysokosci + oswietlenie z lewej-gory).
Wyniki: tekstura kwadratowa (bezszwowa), kafelek izometryczny (romb, PNG z alfa) i podglad siatki.
Uzycie: python3 generuj_kafelek.py [seed]
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 7
rng = np.random.default_rng(SEED)
S = 512  # rozmiar tekstury kwadratowej


def periodic_noise(size, scale, rng):
    """Szum okresowy (bezszwowy) przez filtr w dziedzinie czestotliwosci."""
    white = rng.standard_normal((size, size))
    f = np.fft.fftfreq(size)
    fx, fy = np.meshgrid(f, f)
    r = np.sqrt(fx**2 + fy**2) + 1e-6
    spec = np.fft.fft2(white) * np.exp(-(r * scale) ** 2) / r**0.5
    n = np.real(np.fft.ifft2(spec))
    return (n - n.mean()) / (n.std() + 1e-9)


def wrap_draw(draw_fn):
    """Rysuje element 9 razy (z przesunieciem o S), zeby przechodzil przez krawedzie."""
    for ox in (-S, 0, S):
        for oy in (-S, 0, S):
            draw_fn(ox, oy)


# --- uklad pasow (w osi Y) ---
SIDE_A = (0, 88)        # chodnik gorny
CURB_A = (88, 104)      # kraweznik gorny
ROAD = (104, 408)       # jezdnia
CURB_B = (408, 424)     # kraweznik dolny
SIDE_B = (424, 512)     # chodnik dolny

ys = np.arange(S)[:, None] * np.ones((1, S))
xs = np.ones((S, 1)) * np.arange(S)[None, :]

albedo = np.zeros((S, S, 3))
height = np.zeros((S, S))

# --- jezdnia: asfalt ---
road_mask = (ys >= ROAD[0]) & (ys < ROAD[1])
n_big = periodic_noise(S, 40, rng)
n_mid = periodic_noise(S, 8, rng)
grain = rng.standard_normal((S, S))
asph = 0.31 + 0.035 * n_big + 0.025 * n_mid + 0.035 * grain
# jasne ziarna kruszywa
stones = rng.random((S, S)) > 0.985
asph = asph + stones * 0.12
asph_rgb = np.stack([asph * 0.98, asph * 0.98, asph * 1.03], -1)
albedo[road_mask] = asph_rgb[road_mask]
height[road_mask] = (0.04 * n_mid + 0.05 * grain)[road_mask]

# laty (ciemniejszy, nowszy asfalt) i plamy oleju
patch_img = Image.new("L", (S, S), 0)
pd = ImageDraw.Draw(patch_img)
for _ in range(3):
    x0 = rng.integers(0, S); y0 = rng.integers(ROAD[0] + 20, ROAD[1] - 90)
    w = rng.integers(50, 130); h = rng.integers(35, 70)
    wrap_draw(lambda ox, oy: pd.rectangle([x0 + ox, y0 + oy, x0 + w + ox, y0 + h + oy], fill=255))
patch = np.asarray(patch_img) / 255.0
albedo -= patch[..., None] * 0.07
height += patch * 0.35

oil_img = Image.new("L", (S, S), 0)
od = ImageDraw.Draw(oil_img)
for _ in range(4):
    x0 = rng.integers(0, S); y0 = rng.integers(ROAD[0] + 30, ROAD[1] - 50)
    r = rng.integers(12, 30)
    wrap_draw(lambda ox, oy: od.ellipse([x0 - r + ox, y0 - r * 0.6 + oy, x0 + r + ox, y0 + r * 0.6 + oy], fill=180))
oil = np.asarray(oil_img.filter(ImageFilter.GaussianBlur(7))) / 255.0 * road_mask
albedo -= oil[..., None] * np.array([0.10, 0.10, 0.08])

# wyblakla przerywana linia srodkowa (okres 128 dzieli 512 -> bezszwowo)
mid = (ROAD[0] + ROAD[1]) // 2
line = (np.abs(ys - mid) < 4) & ((xs % 128) < 72)
wear = np.clip(0.55 + 0.35 * periodic_noise(S, 6, rng), 0, 1)
albedo += (line * wear)[..., None] * np.array([0.36, 0.35, 0.30])

# --- chodniki: plyty betonowe 64 px ---
side_mask = ((ys >= SIDE_A[0]) & (ys < SIDE_A[1])) | ((ys >= SIDE_B[0]) & (ys < SIDE_B[1]))
slab_tone = np.zeros((S, S))
for sy0 in list(range(SIDE_A[0] - 20, SIDE_A[1], 64)) + list(range(SIDE_B[0], SIDE_B[1] + 20, 64)):
    for sx0 in range(0, S, 64):
        t = rng.normal(0, 0.03)
        slab_tone[max(sy0, 0):min(sy0 + 64, S), sx0:sx0 + 64] = t
conc = 0.52 + slab_tone + 0.03 * periodic_noise(S, 12, rng) + 0.03 * grain
conc_rgb = np.stack([conc * 1.02, conc * 1.0, conc * 0.95], -1)
albedo[side_mask] = conc_rgb[side_mask]
height[side_mask] = 1.0
# fugi miedzy plytami (wiersze siatki liczone od krawedzi chodnika)
joint_x = (xs % 64) < 2
joint_y = (((ys - SIDE_A[1]) % 64) >= 62) & ((ys >= SIDE_A[0]) & (ys < SIDE_A[1])) | \
          ((((ys - SIDE_B[0]) % 64) < 2) & (ys >= SIDE_B[0]))
joints = (joint_x | joint_y) & side_mask
albedo[joints] *= 0.55
height[joints] -= 0.25

# --- krawezniki (jasny granit, wyzszy) ---
curb_mask = ((ys >= CURB_A[0]) & (ys < CURB_A[1])) | ((ys >= CURB_B[0]) & (ys < CURB_B[1]))
curb = 0.60 + 0.03 * grain + 0.02 * n_mid
albedo[curb_mask] = np.stack([curb, curb * 0.99, curb * 0.96], -1)[curb_mask]
height[curb_mask] = 1.35
curb_joint = curb_mask & ((xs % 96) < 2)
albedo[curb_joint] *= 0.6
# zaokraglenie kraweznika (profil)
for a, b in (CURB_A, CURB_B):
    prof = np.sin(np.clip((ys - a) / (b - a), 0, 1) * np.pi)
    height += ((ys >= a) & (ys < b)) * prof * 0.25

# rynsztok: ciemny pas brudu przy kraweznikach
gutter = np.exp(-((ys - ROAD[0]) / 9.0) ** 2) + np.exp(-((ys - ROAD[1]) / 9.0) ** 2)
gutter *= road_mask * (0.6 + 0.4 * np.clip(periodic_noise(S, 5, rng), -1, 1))
albedo -= gutter[..., None] * np.array([0.06, 0.06, 0.05])
albedo += gutter[..., None] * np.array([0.015, 0.008, -0.01])  # brazowy osad


# --- pekniecia (bladzenie losowe z zawijaniem) ---
def crack(x, y, steps, ang, width, region):
    img = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(img)
    pts = [(x, y)]
    for _ in range(steps):
        ang += rng.normal(0, 0.45)
        x += np.cos(ang) * 5; y += np.sin(ang) * 5
        y = float(np.clip(y, region[0] + 2, region[1] - 2))
        pts.append((x, y))
        if rng.random() < 0.06:  # rozgalezienie
            sub = crack(x, y, steps // 3, ang + rng.choice([-1, 1]) * 1.1, max(1, width - 1), region)
            img = Image.fromarray(np.maximum(np.asarray(img), np.asarray(sub)))
            d = ImageDraw.Draw(img)
    wrap_draw(lambda ox, oy: d.line([(px + ox, py + oy) for px, py in pts], fill=255, width=width))
    return img


crack_acc = np.zeros((S, S))
for _ in range(9):
    c = crack(rng.uniform(0, S), rng.uniform(ROAD[0] + 10, ROAD[1] - 10), rng.integers(25, 60),
              rng.uniform(0, 2 * np.pi), int(rng.integers(1, 3)), ROAD)
    crack_acc = np.maximum(crack_acc, np.asarray(c) / 255.0)
for reg in (SIDE_A, SIDE_B):
    for _ in range(3):
        c = crack(rng.uniform(0, S), rng.uniform(reg[0] + 5, reg[1] - 5), rng.integers(6, 15),
                  rng.uniform(0, 2 * np.pi), 1, reg)
        crack_acc = np.maximum(crack_acc, np.asarray(c) / 255.0)
# sieć drobnych pekniec "krokodylich" w jednym miejscu jezdni
cx0, cy0 = rng.uniform(0, S), rng.uniform(ROAD[0] + 60, ROAD[1] - 60)
for _ in range(14):
    c = crack(cx0 + rng.normal(0, 30), cy0 + rng.normal(0, 22), rng.integers(4, 9),
              rng.uniform(0, 2 * np.pi), 1, ROAD)
    crack_acc = np.maximum(crack_acc, np.asarray(c) / 255.0)
crack_soft = np.asarray(Image.fromarray((crack_acc * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))) / 255.0
albedo *= (1 - 0.65 * crack_acc)[..., None]
albedo *= (1 - 0.15 * crack_soft)[..., None]
height -= crack_acc * 0.6

# --- studzienka kanalizacyjna ---
mx, my, mr = int(rng.integers(60, S - 60)), ROAD[0] + int((ROAD[1] - ROAD[0]) * rng.uniform(0.25, 0.4)), 30
dx = (xs - mx + S / 2) % S - S / 2
dy = ys - my
rr = np.sqrt(dx**2 + dy**2)
lid = rr < mr - 4
rim = (rr >= mr - 4) & (rr < mr + 2)
ring_dirt = (rr >= mr + 2) & (rr < mr + 7)
iron = 0.30 + 0.03 * grain
# wzor: koncentryczne pierscienie + kratka
pattern = ((np.abs(((rr) % 7) - 3.5) < 1.0) & (rr < mr - 9)) | \
          ((((dx + dy) % 8 < 2) | ((dx - dy) % 8 < 2)) & (rr < mr - 14))
iron_rgb = np.stack([iron * 1.05, iron * 0.95, iron * 0.85], -1)  # rdzawy odcien
albedo[lid] = iron_rgb[lid]
albedo[lid & pattern] *= 1.35
height[lid] = 0.1 + pattern[lid] * 0.18
albedo[rim] = np.array([0.38, 0.36, 0.34])
height[rim] = 0.32
albedo[ring_dirt] *= 0.78
# rdza wokol pokrywy
rust = np.exp(-((rr - mr) / 6) ** 2) * (0.5 + 0.5 * np.clip(periodic_noise(S, 4, rng), 0, 1))
albedo += rust[..., None] * np.array([0.05, 0.015, -0.02])

# --- smieci ---
litter_alb = Image.new("RGBA", (S, S), (0, 0, 0, 0))
litter_h = Image.new("L", (S, S), 0)
la = ImageDraw.Draw(litter_alb)
lh = ImageDraw.Draw(litter_h)


def put(poly_fn, color, h):
    wrap_draw(lambda ox, oy: (poly_fn(la, ox, oy, color), poly_fn(lh, ox, oy, h)))


def rand_pos(prefer_gutter=True):
    x = rng.uniform(0, S)
    if prefer_gutter and rng.random() < 0.65:
        edge = rng.choice([ROAD[0] + rng.uniform(3, 25), ROAD[1] - rng.uniform(3, 25)])
        return x, edge
    reg = [SIDE_A, SIDE_B, ROAD][rng.integers(0, 3)]
    return x, rng.uniform(reg[0] + 6, reg[1] - 6)


def quad(cx, cy, w, h, a):
    c, s = np.cos(a), np.sin(a)
    return [(cx + c * px - s * py, cy + s * px + c * py) for px, py in
            ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


# papiery / gazety
for _ in range(9):
    x, y = rand_pos(); w, h = rng.uniform(7, 16), rng.uniform(5, 11); a = rng.uniform(0, np.pi)
    col = tuple(int(v) for v in rng.choice([[205, 200, 185], [190, 185, 170], [215, 210, 200], [175, 165, 140]]))
    put(lambda d, ox, oy, c, x=x, y=y, w=w, h=h, a=a: d.polygon([(px + ox, py + oy) for px, py in quad(x, y, w, h, a)],
                                                               fill=c if isinstance(c, int) else c + (255,)), col, 60)
# puszki (czerwone/niebieskie/srebrne walce)
for _ in range(6):
    x, y = rand_pos(); a = rng.uniform(0, np.pi)
    col = tuple(int(v) for v in rng.choice([[150, 35, 30], [40, 70, 140], [160, 160, 165], [60, 110, 50]]))
    put(lambda d, ox, oy, c, x=x, y=y, a=a: d.polygon([(px + ox, py + oy) for px, py in quad(x, y, 10, 5, a)],
                                                      fill=c if isinstance(c, int) else c + (255,)), col, 140)
# niedopalki
for _ in range(22):
    x, y = rand_pos(); a = rng.uniform(0, np.pi)
    put(lambda d, ox, oy, c, x=x, y=y, a=a: d.polygon([(px + ox, py + oy) for px, py in quad(x, y, 4, 1.6, a)],
                                                      fill=c if isinstance(c, int) else c + (255,)), (215, 175, 110), 30)
# butelka (zielone szklo) i odlamki
x, y = rand_pos(); a = rng.uniform(0, np.pi)
put(lambda d, ox, oy, c: d.polygon([(px + ox, py + oy) for px, py in quad(x, y, 18, 6, a)],
                                    fill=c if isinstance(c, int) else c + (255,)), (40, 90, 45), 150)
for _ in range(10):
    gx, gy = x + rng.normal(0, 12), y + rng.normal(0, 8)
    put(lambda d, ox, oy, c, gx=gx, gy=gy: d.rectangle([gx + ox, gy + oy, gx + 1.5 + ox, gy + 1.5 + oy],
                                                       fill=c if isinstance(c, int) else c + (255,)), (90, 150, 90), 40)
# suche liscie w rynsztokach
for _ in range(25):
    x, y = rand_pos(); r = rng.uniform(2, 4)
    col = tuple(int(v) for v in rng.choice([[120, 85, 40], [100, 70, 35], [140, 105, 50]]))
    put(lambda d, ox, oy, c, x=x, y=y, r=r: d.ellipse([x - r + ox, y - r * 0.6 + oy, x + r + ox, y + r * 0.6 + oy],
                                                     fill=c if isinstance(c, int) else c + (255,)), col, 25)

la_arr = np.asarray(litter_alb).astype(float) / 255.0
lmask = la_arr[..., 3:4]
lit_rgb = la_arr[..., :3] * (0.85 + 0.15 * rng.random((S, S, 1)))
albedo = albedo * (1 - lmask) + lit_rgb * lmask
height += np.asarray(litter_h) / 255.0 * 0.5
# cien kontaktowy pod smieciami
lshadow = np.asarray(Image.fromarray((lmask[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))) / 255.0
albedo *= (1 - 0.25 * np.roll(np.roll(lshadow, 2, 0), 2, 1) * (1 - lmask[..., 0]))[..., None]

# --- oswietlenie "pre-render": normalne z mapy wysokosci (okresowe roznice) ---
hs = np.asarray(Image.fromarray(((height - height.min()) / (np.ptp(height) + 1e-9) * 255).astype(np.uint8))
                .filter(ImageFilter.GaussianBlur(0.8))).astype(float) / 255.0 * np.ptp(height)
k = 6.0
gx = (np.roll(hs, -1, 1) - np.roll(hs, 1, 1)) * k
gy = (np.roll(hs, -1, 0) - np.roll(hs, 1, 0)) * k
nrm = np.stack([-gx, -gy, np.ones_like(gx)], -1)
nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
light = np.array([-0.55, -0.6, 0.58]); light /= np.linalg.norm(light)
diff = np.clip((nrm * light).sum(-1), 0, 1)
shade = 0.45 + 0.75 * diff
# cien rzucany przez kraweznik na jezdnie (swiatlo z gory -> cien pod gornym kraweznikiem)
cast = np.exp(-np.clip(ys - CURB_A[1], 0, None) / 6.0) * (ys >= CURB_A[1]) * road_mask
shade *= (1 - 0.35 * cast)
# ambient occlusion przy dolnym kraweznik
ao = np.exp(-np.clip(CURB_B[0] - ys, 0, None) / 5.0) * road_mask
shade *= (1 - 0.2 * ao)

color = albedo * shade[..., None]
# lekki chlodny/zielonkawy filtr typowy dla gier z tamtych lat + kontrast
color = color * np.array([0.97, 1.0, 0.98])
color = np.clip((color - 0.5) * 1.08 + 0.5, 0, 1)
tex = Image.fromarray((color * 255).astype(np.uint8), "RGB")
tex.save(f"asfalt_tekstura_{SEED}.png")


# --- kafelek izometryczny (romb 2:1) z bezszwowej tekstury ---
def iso_tile(tex_arr, W, H, ss=3):
    Wt, Ht = W * ss, H * ss
    yy, xx = np.mgrid[0:Ht, 0:Wt].astype(float) + 0.5
    ddx = (xx - Wt / 2) / (Wt / 2)
    ddy = yy / (Ht / 2)
    u = (ddx + ddy) / 2
    v = (ddy - ddx) / 2
    inside = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
    ui = (u * S).astype(int) % S
    vi = (v * S).astype(int) % S
    rgb = tex_arr[vi, ui]
    a = inside[..., None] * 255
    big = Image.fromarray(np.concatenate([rgb, a], -1).astype(np.uint8), "RGBA")
    return big.resize((W, H), Image.LANCZOS)


tex_arr = np.asarray(tex)
iso = iso_tile(tex_arr, 256, 128)
iso.save(f"asfalt_iso_256x128_{SEED}.png")
iso_big = iso_tile(tex_arr, 512, 256)
iso_big.save(f"asfalt_iso_512x256_{SEED}.png")

# --- podglad: siatka 5x5 kafelkow izometrycznych ---
W, H = 256, 128
N = 5
prev = Image.new("RGBA", (W * N, H * N + H), (20, 20, 22, 255))
for i in range(N):
    for j in range(N):
        px = (i - j) * W // 2 + (N - 1) * W // 2
        py = (i + j) * H // 2 + H // 4
        prev.alpha_composite(iso, (px, py))
prev.convert("RGB").save(f"podglad_siatki_{SEED}.png")
print("ok", SEED)
