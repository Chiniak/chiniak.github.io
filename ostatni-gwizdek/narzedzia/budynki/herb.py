"""Herb klubu i znak sponsora. Herb MOKS Stomil Olsztyn 1945 narysowany od nowa wedlug logo od autora gry (uklad 462 x 461). Zwraca obraz RGBA."""
import math
from PIL import Image, ImageDraw
import textures as T

ZOL, GRAN, BIAL = (226, 196, 52, 255), (52, 36, 150, 255), (238, 238, 234, 255)


def krzywa(p, n=14):       # gladka linia przez punkty (Catmull-Rom)
    o = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        for k in range(n):
            t = k / n
            o.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return o + [p[-1]]


def herb(k=3):
    im = Image.new("RGBA", (462 * k, 461 * k)); d = ImageDraw.Draw(im); S = lambda q: [(x * k, y * k) for x, y in q]
    lustro = lambda q: [(470 - x, y) for x, y in q]
    # wieniec: liscie (czubek, nasada, wygiecie krawedzi lewej i prawej)
    for (x0, y0), (x1, y1), w0, w1 in (((98, 95), (123, 142), 17, -7), ((113, 142), (112, 199), 27, 3), ((127, 146), (114, 201), 6, -12), ((104, 200), (107, 264), 38, 2), ((117, 203), (108, 266), 5, -14),
                                       ((79, 262), (107, 342), 22, -24), ((106, 262), (120, 332), 9, -11), ((101, 336), (158, 389), 26, -22), ((116, 326), (156, 378), 10, -12), ((126, 396), (208, 387), 26, -12)):
        dx, dy = x1 - x0, y1 - y0; n = math.hypot(dx, dy); luk = lambda w: [((1 - t) ** 2 * x0 + 2 * t * (1 - t) * ((x0 + x1) / 2 - dy / n * w * 1.25) + t * t * x1, (1 - t) ** 2 * y0 + 2 * t * (1 - t) * ((y0 + y1) / 2 + dx / n * w * 1.25) + t * t * y1) for t in [q / 14 for q in range(15)]]
        for m in (luk(w0) + luk(w1)[::-1],): d.polygon(S(m), fill=ZOL); d.polygon(S(lustro(m)), fill=ZOL)
    d.line(S(krzywa([(190, 372), (222, 388), (246, 406)])), fill=ZOL, width=5 * k); d.line(S(krzywa([(280, 372), (248, 388), (224, 406)])), fill=ZOL, width=5 * k)
    bok = krzywa([(98, 76), (121, 104), (129, 140), (124, 185), (118, 232), (124, 288), (150, 342), (194, 373), (235, 383)])
    gora = krzywa([(130, 36), (160, 50), (197, 57), (235, 59)])
    tarcza = gora + lustro(gora)[::-1] + lustro(bok) + bok[::-1]
    d.polygon(S(tarcza), fill=BIAL); d.line(S(tarcza + tarcza[:2]), fill=ZOL, width=9 * k, joint="curve")
    gr, dr = (lambda x: 72 - ((x - 235) / 78) ** 2 * 10), (lambda x: 370 - ((x - 235) / 78) ** 2 * 20)
    for a, b in ((157, 202), (211, 258), (267, 312)):
        xs = [a + (b - a) * i / 8 for i in range(9)]
        d.polygon(S([(x, gr(x)) for x in xs] + [(b, 88), (a, 88)]), fill=GRAN); d.polygon(S([(a, 257), (b, 257)] + [(x, dr(x)) for x in xs[::-1]]), fill=GRAN)
        for y in (137, 197): d.rectangle([a * k, y * k, b * k, (y + 12) * k], fill=GRAN)
    f = T.font(T.FONT_B, 42 * k)
    for t, y, w in (("MOKS", 113, 132), ("STOMIL", 174, 156), ("OLSZTYN", 234, 186)):
        m = Image.new("L", (int(f.getlength(t)) + 8, 60 * k)); ImageDraw.Draw(m).text((4, 30 * k), t, font=f, fill=255, anchor="lm"); m = m.crop(m.getbbox()).resize((w * k, 33 * k))
        im.paste(GRAN, (int((235 - w / 2) * k), int((y - 16.5) * k)), m)
    wst = [(180, 406), (235, 414), (290, 406), (286, 440), (235, 448), (176, 440)]
    d.polygon(S(wst), fill=BIAL); d.line(S(wst + wst[:1]), fill=ZOL, width=4 * k); d.text((235 * k, 429 * k), "1945", font=T.font(T.FONT_B, 25 * k), fill=(196, 160, 30, 255), anchor="mm")
    return im.crop(im.getbbox())


PTAK = [(9.5, 45), (30, 46.5), (50, 49.5), (60, 52), (67, 54), (68, 49), (93, 30), (151, 30), (152.5, 33), (125, 54.5), (146, 85), (132, 96), (128, 96), (126.5, 101), (114, 109), (81, 109), (51, 69), (45, 63), (35, 57.5), (20, 51.5), (9.5, 48.5)]


def kormoran(W=1560, H=420):   # tablica: czarny ptak i nazwa na zoltym tle, wedlug logo od autora gry
    z, cz = (240, 214, 20), (18, 18, 20); im = Image.new("RGB", (W * 2, H * 2), z); d = ImageDraw.Draw(im); k = H * 2 / 125; S = lambda q: [(x * k * .93 + 20, y * k * .93 + 16) for x, y in q]
    for x in range(0, W * 2, W // 3): d.line([x, 0, x, H * 2], fill=(214, 190, 18), width=6)
    d.polygon(S(PTAK), fill=cz)
    for q in ([(65, 51), (94, 90)], [(113, 40.5), (95.5, 53), (129, 102)]): d.line(S(q), fill=z, width=int(4.2 * k), joint="curve")
    (x, y), = S([(53, 57.5)]); d.ellipse([x - 3.6 * k, y - 3.6 * k, x + 3.6 * k, y + 3.6 * k], fill=z)
    f = T.font("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 400); t = "\u0138ormoran"; m = Image.new("L", (int(f.getlength(t)) + 300, 600)); ImageDraw.Draw(m).text((150, 300), t, font=f, fill=255, anchor="lm")
    m = m.transform(m.size, Image.AFFINE, (1, .2, -60, 0, 1, 0), Image.BICUBIC); m = m.crop(m.getbbox()); x0 = int(162 * k * .93); m = m.resize((W * 2 - x0 - 70, int(H * .92))); im.paste(cz, (x0, int(H * .56)), m)
    d.rectangle([0, 0, W * 2 - 1, H * 2 - 1], outline=(120, 108, 20), width=16)
    return im.resize((W, H), Image.LANCZOS)
