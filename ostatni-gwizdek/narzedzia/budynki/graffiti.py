"""Graffiti z polskiego osiedla lat 90.: tagi, napisy od reki, throw-upy, srebra, postacie i symbole, warstwami.
Zadnych czcionek: litery to szkielety kresek, ktore kazdy "autor" rysuje po swojemu (pochylenie, drzenie, grubosc),
a farba ma odkurz, przeswity i zacieki. Kluby i ksywy sa zmyslone. sciana() maluje caly pas muru."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

# barwy lakierow w sprayu; czerwien <= 212, bo nocny render traktuje jasne cieple barwy jak swiatlo
CZARNY, SREBRNY, BIALY = (22, 22, 25), (176, 180, 184), (212, 212, 206)
KOLORY = [(184, 36, 34), (38, 74, 158), (28, 116, 62), (204, 158, 36), (104, 46, 124), (202, 92, 34), (40, 138, 156), (196, 84, 128)]

# szkielety liter w kwadracie 0..1 (y w dol); "~" = krzywa wygladzana
_S = {
 "A": ["-0,1 .5,0 1,1", "-.16,.64 .88,.6"], "B": ["-.05,0 .05,1", "~.05,.02 .8,.08 .8,.4 .1,.48", "~.1,.48 .98,.55 .95,.95 .05,1"],
 "C": ["~.95,.18 .6,0 .1,.2 .05,.75 .5,1 .98,.82"], "D": ["-.08,0 .08,1", "~.08,.02 .85,.15 .95,.7 .5,.98 .08,1"],
 "E": ["-.95,.02 .08,0 .05,1 .98,.96", "-.08,.48 .8,.48"], "F": ["-.95,0 .08,.02 .05,1", "-.08,.46 .78,.44"],
 "G": ["~.95,.15 .5,0 .05,.35 .15,.9 .7,1 .95,.72", "-.5,.58 .96,.56 .94,1"], "H": ["-.06,0 .05,1", "-.94,0 .95,1", "-.05,.52 .95,.46"],
 "I": ["-.5,0 .5,1"], "J": ["~.7,0 .74,.6 .6,.96 .25,1 .05,.75", "-.3,0 1,0"], "K": ["-.06,0 .06,1", "-.95,0 .1,.55 .98,1"],
 "L": ["-.1,0 .06,.98 .95,.94"], "Ł": ["-.25,0 .22,.98 .98,.94", "-0,.6 .6,.34"], "M": ["-.02,1 .12,0 .5,.62 .88,0 1,1"],
 "N": ["-.05,1 .08,0 .92,1 .95,0"], "O": ["~.5,0 .06,.3 .12,.85 .55,1 .96,.65 .85,.12 .45,0"],
 "P": ["-.08,0 .06,1", "~.08,.02 .9,.08 .9,.48 .1,.56"], "R": ["-.08,0 .06,1", "~.08,.02 .88,.08 .86,.44 .1,.52", "-.35,.52 .98,1"],
 "S": ["~.92,.1 .5,0 .08,.2 .45,.48 .94,.7 .6,1 .04,.88"], "T": ["-0,.04 1,0", "-.5,.02 .48,1"],
 "U": ["~.06,0 .06,.7 .45,1 .9,.75 .94,0"], "W": ["-0,0 .24,1 .5,.35 .76,1 1,0"], "X": ["-.02,0 .98,1", "-.96,0 .04,1"],
 "V": ["-0,0 .5,1 1,0"], "Y": ["-.02,0 .5,.5", "-.98,0 .5,.5 .42,1"], "Z": ["-.04,.04 .95,0 .04,1 .98,.95"],
 "1": ["-.2,.25 .6,0 .55,1"], "2": ["~.06,.25 .45,0 .9,.25 .6,.62 .06,.98", "-.06,.98 .96,.96"], "3": ["~.08,.1 .7,0 .85,.3 .4,.47 .95,.7 .6,1 .04,.9"], "4": ["-.7,1 .68,0 .04,.68 .98,.64"],
 "5": ["-.9,0 .2,.02 .15,.42", "~.15,.42 .8,.42 .92,.8 .5,1 .05,.9"], "6": ["~.8,0 .2,.35 .08,.8 .5,1 .92,.75 .6,.5 .12,.68"],
 "9": ["~.88,.35 .5,.52 .1,.3 .4,0 .85,.15 .85,.6 .6,1"], "!": ["-.5,0 .46,.66", "-.45,.94 .46,1"], "+": ["-.5,.25 .5,.8", "-.2,.52 .8,.52"],
 "'": ["-.5,0 .42,.25"], "-": ["-.1,.5 .9,.5"], " ": []}
LIT = {k: [(s[0] == "~", np.array([[float(v) for v in p.split(",")] for p in s[1:].split()])) for s in v] for k, v in _S.items()}
WASKIE = {"I": .35, "!": .4, "'": .35, "1": .6, " ": .5, "M": 1.2, "W": 1.25, "+": .8}

KSYWY = ["SIWY", "KOSA", "RUDY", "BYKU", "ZOMBI", "REKS", "MESK", "ZORK", "DYZIO", "KEFIR", "SZNUR", "OSET", "LUMP", "FAZA", "BRUD", "TOLEK"]
RZUTY = ["KSK", "ZOK", "BUM", "RAP", "SKOK", "FAZA", "OSA", "DYM", "REKS", "KOGUT", "MOB", "BRUD"]
HASLA = ["KOGUT PANY", "KSK '94", "OI!", "PUNK", "HIP-HOP", "TU BYŁEM", "NUDA", "ULTRAS KSK", "HWDP", "WAKACJE '95", "RAP 4-EVER", "KOCHAM ANKE"]


def gladka(p, n=9):
    """Krzywa Catmulla-Roma przez punkty."""
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); t = np.linspace(0, 1, n, endpoint=False)[:, None]; o = []
    for a, b, c, d in zip(p[:-3], p[1:-2], p[2:-1], p[3:]):
        o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(o + [p[-2][None]])


class Kafel:
    """Przezroczysty kawalek muru, na ktorym powstaje jeden malunek."""
    def __init__(s, w, h, rng, S):
        s.w, s.h, s.rng, s.S = int(w) + 2, int(h) + 2, rng, S
        s.im = Image.new("RGBA", (s.w, s.h), (0, 0, 0, 0))

    def maska(s):
        m = Image.new("L", (s.w, s.h), 0); return m, ImageDraw.Draw(m)

    def farba(s, m, c, kryc=.93, mgla=.35):
        """Natrysk: miekki brzeg, nierowne krycie i drobny odkurz dookola."""
        S = s.S; a = np.asarray(m.filter(ImageFilter.GaussianBlur(S * .006))).astype(np.float32) / 255
        szum = np.asarray(Image.fromarray((s.rng.random((s.h // 9 + 2, s.w // 9 + 2)) * 255).astype(np.uint8)).resize((s.w, s.h), Image.BICUBIC)) / 255.
        a *= kryc * (.82 + .18 * szum)
        if mgla:
            o = np.asarray(m.filter(ImageFilter.GaussianBlur(S * .03))) / 255.
            a = np.maximum(a, o * mgla * (.35 + .9 * (s.rng.random((s.h, s.w)) < .4)))
        L = Image.new("RGBA", (s.w, s.h), tuple(c) + (0,)); L.putalpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)))
        s.im.alpha_composite(L)


def kreska(d, p, w, koniec=True):
    q = [tuple(v) for v in p]; d.line(q, fill=255, width=max(1, int(w)), joint="curve")
    if koniec:
        r = w / 2
        for x, y in (q if w > 5 else (q[0], q[-1])):
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)


def napis(txt, h, rng, drz=.05, odstep=.25, szer=.62, pochyl=.0, skok=.06, ostre=False):
    """Zwraca liste liter, kazda jako lista linii (px), i szerokosc. Kazde wystapienie litery wychodzi inaczej."""
    x = 0; out = []
    for z in txt:
        w = h * szer * WASKIE.get(z, 1) * rng.uniform(.86, 1.16); hh = h * rng.uniform(.88, 1.12); dy = (h - hh) / 2 + rng.normal(0, skok) * h
        rot = rng.normal(0, .06); L = []
        for kr, p in LIT[z]:
            q = p + rng.normal(0, drz, p.shape)
            if kr and not ostre:
                q = gladka(q)
            q = np.stack([q[:, 0] * w, q[:, 1] * hh], 1); c = np.array([w / 2, hh / 2]); q = q - c
            q = np.stack([q[:, 0] - q[:, 1] * (rot + pochyl), q[:, 1] + q[:, 0] * rot], 1) + c
            L.append(q + [x, dy])
        out.append(L); x += w + h * odstep * rng.uniform(.7, 1.3)
    return out, x


def przesun(L, dx, dy):
    return [[q + [dx, dy] for q in l] for l in L]


def zacieki(k, L, c, w, ile, dl=.3):
    m, d = k.maska(); P = [q for l in L for q in l]
    for _ in range(ile):
        q = P[k.rng.integers(len(P))]; x, y = q[k.rng.integers(len(q))]; g = k.rng.uniform(.25, 1) * dl * k.S
        kreska(d, [(x, y), (x + k.rng.normal(0, 1), y + g)], max(2, w * .22)); r = max(1.5, w * .17)
        d.ellipse([x - r, y + g - r, x + r, y + g + r * 1.6], fill=255)
    k.farba(m, c, mgla=0)


def losuj(rng, lista):
    return lista[int(rng.integers(len(lista)))]


# ------------------------------------------------------------------ malunki (kazdy zwraca obraz RGBA)

def tag(rng, S, c=None, h=None):
    """Podpis markerem albo cienkim sprayem, jednym ruchem, z ozdobnikiem."""
    h = (h or rng.uniform(.24, .46)) * S; c = c or losuj(rng, [CZARNY, CZARNY, CZARNY, SREBRNY, BIALY] + KOLORY[:5])
    L, w = napis(losuj(rng, KSYWY), h, rng, .085, rng.uniform(-.06, .08), rng.uniform(.5, .72), rng.uniform(.1, .5), .1)
    p = h * .7; k = Kafel(w + 2 * p, h + 2 * p, rng, S); L = przesun(L, p, p); m, d = k.maska(); g = rng.uniform(.028, .05) * S
    for l in L:
        for q in l: kreska(d, q, g)
    for a, b in zip(L[:-1], L[1:]):          # reka nie odrywa sie od muru
        if a and b and rng.random() < .45: kreska(d, gladka(np.array([a[-1][-1], (a[-1][-1] + b[0][0]) / 2 + [0, h * .12], b[0][0]])), g * .7)
    r = rng.random(); y = p + h * 1.22
    if r < .45:                               # zamaszyste podkreslenie ze strzalka
        u = gladka(np.array([[p + w * .95, y - h * .1], [p + w * .3, y + h * .12], [p * .7, y + h * .02], [p + w * .5, y + h * .2], [p + w * 1.05, y - h * .02]]))
        kreska(d, u, g); e = u[-1]; kreska(d, [e + [-h * .2, -h * .14], e, e + [-h * .14, h * .2]], g)
    elif r < .65:                             # korona
        x = p + w * .2; kreska(d, [(x, p * .8), (x - h * .08, p * .25), (x + h * .2, p * .6), (x + h * .32, p * .12), (x + h * .46, p * .6), (x + h * .72, p * .25), (x + h * .64, p * .8), (x, p * .8)], g * .8)
    elif r < .8:                              # aureola
        d.ellipse([p + w * .25, p * .2, p + w * .6, p * .62], outline=255, width=int(g * .8))
    k.farba(m, c)
    if rng.random() < .4: zacieki(k, L, c, g * 2, 3, .22)
    return k.im


def haslo(rng, S, txt=None, h=None, c=None, skresl=False):
    """Haslo nasmarowane gruba dysza, krzywo, z zaciekami."""
    txt = txt or losuj(rng, HASLA); h = (h or rng.uniform(.34, .58)) * S; c = c or losuj(rng, [CZARNY, CZARNY, BIALY] + KOLORY[:4])
    L, w = napis(txt, h, rng, .05, .22, .58, rng.uniform(-.08, .15), .07)
    p = h * .45; k = Kafel(w + 2 * p, h + 2 * p + .3 * S, rng, S); L = przesun(L, p, p); m, d = k.maska(); g = rng.uniform(.055, .08) * S
    for l in L:
        for q in l: kreska(d, q, g)
    k.farba(m, c, kryc=.9); zacieki(k, L, c, g, int(2 + len(txt) * .5), .32)
    if skresl:                                # przekreslone przez konkurencje
        c2 = losuj(rng, KOLORY[:3]); m, d = k.maska()
        kreska(d, gladka(np.array([[p * .5, p + h * .7], [p + w * .3, p + h * .3], [p + w * .6, p + h * .65], [p + w, p + h * .25]])), g * 1.1)
        kreska(d, gladka(np.array([[p * .6, p + h * .25], [p + w * .4, p + h * .6], [p + w, p + h * .75]])), g); k.farba(m, c2)
    return k.im


def rzut(rng, S, h=None):
    """Throw-up: pulchne, zachodzace na siebie litery, dwa kolory, obrys i blik."""
    h = (h or rng.uniform(.75, 1.1)) * S; f, o = losuj(rng, [(SREBRNY, CZARNY), (SREBRNY, KOLORY[1]), (BIALY, KOLORY[0]), (KOLORY[3], CZARNY), (KOLORY[6], CZARNY), (KOLORY[7], KOLORY[4]), (BIALY, CZARNY), (KOLORY[5], CZARNY)])
    L, w = napis(losuj(rng, RZUTY), h, rng, .045, .06, .6, rng.uniform(-.1, .2), .08)
    p = h * .45; k = Kafel(w + 2 * p, h + 2 * p, rng, S); L = przesun(L, p, p); g = h * .34; ob = max(4, .05 * S)
    cien = np.array([.06, .07]) * S
    m, d = k.maska()                          # cien z przesuniecia
    for l in L:
        for q in l: kreska(d, q + cien, g + 2 * ob)
    k.farba(m, o)
    for l in L:                               # kazda litera przykrywa poprzednia
        m, d = k.maska(); m2, d2 = k.maska()
        for q in l: kreska(d, q, g + 2 * ob); kreska(d2, q + rng.normal(0, .01 * S, 2), g)
        k.farba(m, o, .97, .15); k.farba(m2, f, .95, 0)
    m, d = k.maska()
    for l in L:
        if l:
            q = l[0]; a = q[0] + [-g * .2, -g * .18]; b = q[min(len(q) - 1, max(1, len(q) // 3))] + [-g * .2, -g * .1]
            kreska(d, [a, a + (b - a) * .45], g * .1); kreska(d, [a + (b - a) * .62, a + (b - a) * .68], g * .1)
    k.farba(m, BIALY if f != BIALY else SREBRNY, 1, 0)
    zacieki(k, L, o, ob * 1.5, 4, .2)
    return k.im


def wrzuta(rng, S, h=1.5, txt=None):
    """Duza praca: kanciaste, splecione litery z bryla 3D, chmura w tle, przejscie barw, strzalki i bliki."""
    h = h * S; txt = txt or losuj(rng, ["KOGUT", "REKS", "ZORK", "FAZA", "MESK"]); c1, c2, tlo, blk = losuj(rng, [
        (SREBRNY, (116, 124, 136), KOLORY[1], CZARNY), ((206, 168, 44), (186, 44, 34), (34, 90, 134), CZARNY), ((60, 156, 172), (36, 56, 140), (190, 96, 40), (38, 22, 52)),
        (SREBRNY, (150, 154, 160), KOLORY[0], CZARNY)])
    L, w = napis(txt, h, rng, .035, .02, .66, .12, .05, ostre=True)
    p = h * .42; k = Kafel(w + 2 * p, h * 1.12 + 2 * p, rng, S); L = przesun(L, p, p); g = h * .23; ob = .045 * S
    m, d = k.maska()                          # chmura
    for x in np.arange(p * .6, p + w, h * .24):
        for y in (p + h * .1, p + h * .55, p + h * .95):
            r = h * rng.uniform(.22, .34); xx, yy = x + rng.normal(0, h * .05), y + rng.normal(0, h * .05); d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=255)
    jas = tuple(min(208, int(v * 1.35 + 30)) for v in tlo); k.farba(m.filter(ImageFilter.MaxFilter(9)), jas, .9); k.farba(m, tlo, .88, 0)

    def belka(d, q, g, dx=0):                 # scieta koncowka zamiast okraglej
        for a, b in zip(q[:-1], q[1:]):
            t = (b - a) / (np.linalg.norm(b - a) + 1e-6); n = np.array([-t[1], t[0]]); s = t * g * .38 + np.array([g * .16, 0])
            d.polygon([tuple(v + dx) for v in (a - s + n * g / 2, b + s + n * g / 2, b + t * g * .3 - n * g / 2, a - t * g * .3 - n * g / 2)], fill=255)
    for l in L:                               # strzalka wyrasta z ostatniej kreski niektorych liter
        if l and rng.random() < .5:
            q = l[-1]; e = q[-1]; t = e - q[-2]; t = t / (np.linalg.norm(t) + 1e-6); n = np.array([-t[1], t[0]])
            z = e + t * g * .7; l.append(np.array([e, z])); l.append(np.array([z + n * g * .75 - t * g * .5, z + t * g * .5])); l.append(np.array([z - n * g * .75 - t * g * .5, z + t * g * .5]))
    m, d = k.maska()
    for i in range(0, int(.17 * S), 3):       # bryla
        for l in L:
            for q in l: belka(d, q, g + 2 * ob, np.array([-i, i * .8]))
    k.farba(m, blk, .97, .2)
    grad = np.linspace(0, 1, k.h)[:, None, None]; grad = np.clip((grad - .25) * 2, 0, 1)
    kol = np.array(c1)[None, None] * (1 - grad) + np.array(c2)[None, None] * grad
    for l in L:
        m, d = k.maska(); m2, d2 = k.maska()
        for q in l: belka(d, q, g + 2 * ob); belka(d2, q, g)
        k.farba(m, blk, .97, 0)
        F = Image.fromarray(np.broadcast_to(kol, (k.h, k.w, 3)).astype(np.uint8)).convert("RGBA"); F.putalpha(m2.filter(ImageFilter.GaussianBlur(S * .005)))
        k.im.alpha_composite(F)
        m3, d3 = k.maska()                    # pekniecia, kropki i jasna krawedz w wypelnieniu
        for q in l: kreska(d3, q + [-g * .24, -g * .2], g * .07)
        for _ in range(5):
            q = l[rng.integers(len(l))] if l else None
            if q is not None:
                x, y = q[rng.integers(len(q))] + rng.normal(0, g * .5, 2); r = g * rng.uniform(.04, .12); d3.ellipse([x - r, y - r, x + r, y + r], fill=255)
        k.farba(ImageChops.multiply(m3, m2), BIALY, .9, 0)
    m, d = k.maska()                          # gwiazdki-bliki
    for _ in range(4):
        x, y = p + rng.random() * w, p + rng.uniform(-.1, .5) * h; r = h * rng.uniform(.06, .12)
        d.polygon([(x, y - r), (x + r * .15, y - r * .15), (x + r, y), (x + r * .15, y + r * .15), (x, y + r), (x - r * .15, y + r * .15), (x - r, y), (x - r * .15, y - r * .15)], fill=255)
    k.farba(m, BIALY, 1, .3)
    return k.im


def postac(rng, S, h=1.6):
    """Hiphopowiec w czapce z daszkiem i bluzie, typowa postac obok wrzuty."""
    h *= S; k = Kafel(h * .95, h * 1.05, rng, S); skora, bluza, czapka = (190, 142, 104), losuj(rng, KOLORY[:3]), losuj(rng, [KOLORY[3], KOLORY[0], BIALY])
    o = .035 * S; s = -1 if rng.random() < .5 else 1

    def P(pts, kr=True):
        q = np.array([[(.475 + s * .84 * (x - .52)) * h, y * h] for x, y in pts]) + rng.normal(0, h * .004, (len(pts), 2))
        return gladka(np.vstack([q, q[:1]])) if kr else q

    def plama(pts, c, kr=True):
        q = P(pts, kr); m, d = k.maska(); d.polygon([tuple(v) for v in q], fill=255); k.farba(m, c, .96, .1)
        m, d = k.maska(); kreska(d, np.vstack([q, q[:1]]), o); k.farba(m, CZARNY, .96, 0)

    def linia(pts, c=CZARNY, g=1.0):
        m, d = k.maska(); kreska(d, P(pts + [pts[-1]], True)[:-10] if len(pts) > 2 else P(pts, False), o * g); k.farba(m, c, .96, 0)
    plama([(.06, 1.02), (.1, .78), (.3, .66), (.68, .66), (.88, .78), (.94, 1.02)], bluza)
    plama([(.3, .7), (.34, .6), (.66, .6), (.7, .7), (.5, .78)], tuple(int(v * .7) for v in bluza))   # kaptur
    plama([(.28, .3), (.26, .52), (.38, .69), (.6, .7), (.73, .54), (.74, .3), (.5, .2)], skora)
    plama([(.24, .42), (.2, .46), (.24, .54), (.29, .5)], skora)                                     # ucho
    plama([(.24, .33), (.24, .16), (.42, .05), (.64, .08), (.76, .2), (.76, .32), (.5, .29)], czapka)
    plama([(.5, .28), (.78, .22), (1.0, .27), (.99, .33), (.74, .35), (.5, .35)], tuple(int(v * .72) for v in czapka))
    plama([(.4, .38), (.56, .38), (.57, .47), (.42, .47)], CZARNY, False); plama([(.61, .38), (.76, .38), (.74, .47), (.62, .47)], CZARNY, False)
    linia([(.29, .4), (.4, .4)]); linia([(.43, .405), (.49, .405)], BIALY, .7); linia([(.64, .405), (.69, .405)], BIALY, .7)
    plama([(.57, .46), (.68, .53), (.6, .56), (.53, .53)], skora); plama([(.46, .6), (.58, .585), (.68, .6), (.6, .645), (.5, .64)], (150, 62, 58))
    linia([(.36, .74), (.42, .88), (.52, .93), (.62, .87), (.66, .74)], KOLORY[3], 1.1)               # lancuch
    linia([(.18, .84), (.2, 1.0)]); linia([(.82, .84), (.8, 1.0)])
    return k.im


def symbol(rng, S, co=None, r=None, c=None):
    """Symbole rysowane od reki."""
    co = co or losuj(rng, ["anarchia", "pacyfa", "serce", "korona", "pilka", "buzka", "ludzik", "czaszka", "kogut", "strzalka", "gwiazda"])
    r = (r or rng.uniform(.2, .36)) * S; c = c or losuj(rng, [CZARNY, CZARNY, BIALY] + KOLORY[:5]); k = Kafel(r * 3.4, r * 3.4 + .2 * S, rng, S); o = r * 1.7
    m, d = k.maska(); g = rng.uniform(.035, .055) * S

    def K(pts, kr=False, gr=1.0):
        q = np.array(pts, float) + rng.normal(0, .035, (len(pts), 2)); q = q * r + o; kreska(d, gladka(q) if kr else q, g * gr); return q

    def kolo(x=0, y=0, a=1.0):                # nigdy nie domkniete idealnie
        t = np.linspace(-.3, 2 * np.pi + .15, 12) + rng.random() * 6; K(np.stack([x + a * np.cos(t), y + a * np.sin(t)], 1), True)
    if co == "anarchia": kolo(); K([(-.8, 1.15), (.05, -1.2), (.8, 1.2)]); K([(-1.25, .3), (1.3, .15)])
    elif co == "pacyfa": kolo(); K([(0, -1), (0, 1)]); K([(-.7, .72), (0, 0), (.72, .7)])
    elif co == "serce":
        K([(0, -.35), (-.5, -.95), (-1.05, -.35), (-.5, .45), (0, 1.05), (.55, .4), (1.05, -.4), (.5, -.95), (0, -.35)], True)
        K([(-1.5, .7), (1.45, -.75)]); K([(1.1, -.8), (1.45, -.75), (1.35, -.4)])
        for z, x in (("A", -.62), ("+", -.18), ("M", .2)):
            for kr, p in LIT[z]: K([(x + a * .42, -.3 + b * .5) for a, b in p], kr, .7)
    elif co == "korona": K([(-.9, .6), (-1.1, -.5), (-.45, .1), (0, -.9), (.45, .1), (1.1, -.5), (.9, .6), (-.9, .6)]); K([(-.85, .85), (.9, .85)])
    elif co == "pilka":
        kolo(); q = [(.38 * np.sin(t), -.38 * np.cos(t)) for t in np.arange(6) * 2 * np.pi / 5]; d.polygon([tuple(v) for v in np.array(q) * r + o], fill=255)
        for x, y in q[:5]: K([(x, y), (x * 2.4, y * 2.4)], gr=.8)
    elif co == "buzka": kolo(); K([(-.35, -.4), (-.33, -.12)], gr=1.4); K([(.35, -.4), (.33, -.1)], gr=1.4); K([(-.6, .2), (-.25, .6), (.25, .6), (.62, .15)], True)
    elif co == "ludzik": kolo(0, -.8, .36); K([(0, -.45), (.03, .4)]); K([(-.75, -.5), (0, -.15), (.7, -.65)]); K([(-.5, 1.2), (.03, .4), (.55, 1.2)])
    elif co == "czaszka":
        K([(-.5, .55), (-.95, .1), (-.8, -.75), (0, -1.1), (.8, -.75), (.95, .1), (.5, .55)], True); K([(-.5, .5), (-.45, 1.05), (.45, 1.05), (.5, .5)])
        for x in (-.4, .4): d.ellipse([o + (x - .24) * r, o - .38 * r, o + (x + .24) * r, o + .12 * r], fill=255)
        K([(0, .2), (-.1, .42), (.12, .42), (0, .2)])
        for x in (-.16, .16): K([(x, .7), (x, 1.05)], gr=.7)
    elif co == "kogut":                       # glowa koguta: grzebien, dziob, korale
        K([(-.9, 1.15), (-.65, .2), (-.6, -.3), (-.2, -.55), (.3, -.45), (.5, -.1), (.35, .3), (.45, 1.1)], True)
        K([(-.62, -.3), (-.85, -.85), (-.45, -.65), (-.35, -1.2), (-.02, -.75), (.25, -1.15), (.35, -.45)], True); K([(.48, -.25), (1.1, .02), (.45, .12)])
        K([(.4, .2), (.62, .5), (.45, .75), (.3, .4)], True); d.ellipse([o + .08 * r, o - .28 * r, o + .24 * r, o - .1 * r], fill=255)
    elif co == "strzalka": K([(-1.2, .5), (-.4, -.3), (.1, .3), (1.1, -.6)], True, 1.3); K([(.55, -.75), (1.15, -.65), (1.1, -.05)], gr=1.3)
    else: K([(0, -1.1), (.65, .9), (-1, -.3), (1.05, -.35), (-.65, .9), (0, -1.1)])
    k.farba(m, c)
    if rng.random() < .5: zacieki(k, [[np.array([[o - r * .5, o + r * .8], [o + r * .4, o + r * .8]])]], c, g, 2, .25)
    return k.im


def zamalowane(rng, S):
    """Lata farby po administracji: walek, nierowne brzegi, odcien obok koloru sciany."""
    w, h = rng.uniform(.9, 2.2) * S, rng.uniform(.5, 1.0) * S; k = Kafel(w, h, rng, S); m, d = k.maska(); s = .22 * S
    for y in np.arange(s * .6, h - s * .4, s * .85):
        d.rectangle([rng.uniform(.02, .12) * w, y - s / 2, w * rng.uniform(.86, .98), y + s / 2], fill=255)
    b = int(rng.integers(104, 156)); k.farba(m, (b, b - 1, b - 8), .78, 0); return k.im


# ------------------------------------------------------------------ zageszczona sciana

def sciana(img, box, rng, ppm, gestosc=1.0, duze=True, jasnosc=1.0, praca=None):
    """Zamalowuje pas muru `box` (px obrazu img) warstwami: stare pod spodem, swieze tagi w wolnych miejscach."""
    x0, y0, x1, y1 = (int(round(v)) for v in box); w, h = x1 - x0, y1 - y0
    if w < 8 or h < 8:
        return img
    S = ppm * 2; W, H = w * 2, h * 2; L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); zaj = np.zeros((H // 8 + 1, W // 8 + 1), np.float32)
    wm, hm = w / ppm, h / ppm; ile = lambda v: int(v * wm * hm * gestosc / 2 + rng.random())

    def klej(t, kryc=1.0, kat=4, x=None, y=None, prob=14):
        if t.width > W * 1.02 or t.height > H * 1.02:    # za duze na ten kawalek muru
            f = min(W / t.width, H / t.height); t = t.resize((max(1, int(t.width * f)), max(1, int(t.height * f))), Image.LANCZOS)
        t = t.rotate(rng.normal(0, kat), Image.BICUBIC, expand=False)
        if kryc < 1: t.putalpha(t.getchannel("A").point(lambda v: int(v * kryc)))
        a = np.asarray(t.getchannel("A").resize((max(1, t.width // 8), max(1, t.height // 8)), Image.BOX)) / 255.; best = None
        for _ in range(1 if x is not None else prob):
            px = int(x * S - t.width / 2) if x is not None else int(rng.uniform(0, max(1, W - t.width))); py = int(H - t.height if y is None else y * S) if x is not None else int(rng.uniform(0, max(1, H - t.height)))
            px, py = min(max(px, 0), max(0, W - t.width)), min(max(py, 0), max(0, H - t.height)); z = zaj[py // 8:py // 8 + a.shape[0], px // 8:px // 8 + a.shape[1]]
            k = float((z * a[:z.shape[0], :z.shape[1]]).sum())
            if best is None or k < best[0]: best = (k, px, py)
        _, px, py = best; L.alpha_composite(t, (px, py)); z = zaj[py // 8:py // 8 + a.shape[0], px // 8:px // 8 + a.shape[1]]
        z += a[:z.shape[0], :z.shape[1]] * (1.0 if kryc > .6 else .15)
    for _ in range(ile(.3)): klej(zamalowane(rng, S), kat=1)
    for _ in range(ile(1.1)): klej(losuj(rng, [tag, haslo, symbol])(rng, S), rng.uniform(.3, .5))     # wyblakle
    if duze and wm > 7 and hm > 1.8:
        lewo = rng.random() < .5; u = lambda v: v if lewo else wm - v
        klej(wrzuta(rng, S, min(1.25, hm * .5), praca), x=u(wm * .32), kat=1.5); klej(postac(rng, S, min(1.9, hm * .74)), x=u(wm * .645), kat=1)
        klej(rzut(rng, S, .85), x=u(wm * .85), kat=4)
        klej(haslo(rng, S, "ZATORZE", .42, CZARNY, True), x=u(wm * .84), y=.05, kat=3)
    elif duze and wm > 1.4:
        klej(rzut(rng, S, min(.85, hm * .5)), prob=5)
    for _ in range(ile(.45)): klej(haslo(rng, S), kat=5)
    for _ in range(ile(.75)): klej(symbol(rng, S), kat=8)
    for _ in range(ile(1.7)): klej(tag(rng, S), kat=7, prob=18)
    for _ in range(ile(1.0)): klej(tag(rng, S, h=rng.uniform(.14, .2)), kat=9, prob=18)                # drobne markerem
    return naloz(img, L, x0, y0, ppm, jasnosc)


def naloz(img, L, x0, y0, ppm, jasnosc=1.0):
    """Zmniejsza warstwe farby 2x i kladzie na mur; faktura betonu przebija przez farbe."""
    w, h = L.width // 2, L.height // 2
    L = L.convert("RGBa").resize((w, h), Image.BOX).convert("RGBA"); tlo = img.crop((x0, y0, x0 + w, y0 + h)).convert("RGB")
    a = np.asarray(tlo).astype(np.float32).mean(2); f = np.clip(a / (np.asarray(tlo.convert("L").filter(ImageFilter.GaussianBlur(ppm * .3))) + 1.), .8, 1.15)[..., None]
    q = np.asarray(L).astype(np.float32); al = q[..., 3:] / 255 * .94; wyn = np.asarray(tlo) * (1 - al) + np.minimum(q[..., :3] * f * jasnosc, 220) * al
    img.paste(Image.fromarray(np.clip(wyn, 0, 255).astype(np.uint8)), (x0, y0)); return img


def mural(img, box, rng, ppm, zielen, jasnosc=1.0):
    """Mural KS Kogut malowany walkiem i pedzlem przez kibicow: nierowne litery, kogut na pilce, zacieki."""
    x0, y0, x1, y1 = (int(v) for v in box); S = ppm * 2; k = Kafel(2 * (x1 - x0) - 2, 2 * (y1 - y0) - 2, rng, S); W, H = k.w, k.h
    ZOLTY, CZER = KOLORY[3], KOLORY[0]

    def falisty(a, b, c, d_):                 # prostokat z reki
        t = np.linspace(0, 1, 9); n = lambda: rng.normal(0, .025 * S, 9)
        return np.vstack([np.stack([a + (c - a) * t, b + n()], 1), np.stack([c + n(), b + (d_ - b) * t], 1), np.stack([c + (a - c) * t, d_ + n()], 1), np.stack([a + n(), d_ + (b - d_) * t], 1)])

    def plama(q, c, obr=0, o=CZARNY, kryc=.95):
        q = np.asarray(q); m, d = k.maska(); d.polygon([tuple(v) for v in q], fill=255); k.farba(m, c, kryc, 0)
        if obr: m, d = k.maska(); kreska(d, np.vstack([q, q[:1]]), obr); k.farba(m, o, .95, 0)
    e = .1 * S; plama(falisty(e, e, W - e, H - e), zielen, .09 * S, BIALY)
    m, d = k.maska()                          # slady walka
    for x in np.arange(.3 * S, W - .3 * S, .27 * S): d.line([(x, .2 * S), (x + rng.normal(0, 4), H - .2 * S)], fill=int(rng.integers(20, 70)), width=int(rng.integers(3, 14)))
    k.farba(m, tuple(int(v * .6) for v in zielen), 1, 0)
    cx, cy, r = W / 2, H * .3, H * .245; t = np.linspace(0, 2 * np.pi, 40)[:-1]
    for a in np.linspace(0, 2 * np.pi, 21)[:-1]:            # promienie za kolem
        u = lambda z, R: (cx + R * np.cos(z), cy + R * np.sin(z)); plama([u(a - .06, r), u(a + .06, r), u(a + .03, r * 1.16), u(a - .03, r * 1.16)], BIALY)
    plama(np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1) + rng.normal(0, .012 * S, (39, 2)), BIALY, .1 * S)
    P = lambda pts: np.array(pts, float) * r * .88 + [cx - r * .03, cy - r * .02]; o = .065 * S

    def kr(pts, c, g, obw=True, gl=True):     # pociagniecie pedzla z czarnym obrysem
        q = gladka(P(pts)) if gl else P(pts)
        for cc, gg in (((CZARNY, g + 1.6 * o),) if obw else ()) + ((c, g),):
            m, d = k.maska(); kreska(d, q, gg); k.farba(m, cc, .96, 0)
    bl = lambda pts, c: plama(gladka(P(pts + pts[:1])), c, o)
    for pts, c in (([(-.3, .12), (-.75, .02), (-.95, .38)], zielen), ([(-.3, .05), (-.8, -.25), (-1.0, .1)], CZER), ([(-.28, 0), (-.72, -.5), (-.98, -.22)], zielen), ([(-.24, -.02), (-.5, -.7), (-.82, -.55)], CZER)):
        kr(pts, c, r * .13)                   # piora ogona
    bl([(.28, .62), (.5, .72), (.52, .95), (.28, 1.02), (.08, .92), (.1, .7)], BIALY)                # pilka
    plama(P([(.3, .74), (.4, .81), (.36, .92), (.24, .92), (.2, .81)]), CZARNY)
    kr([(.16, .36), (.2, .5), (.28, .62)], ZOLTY, r * .05); kr([(-.1, .36), (-.14, .62), (-.12, .9)], ZOLTY, r * .05)
    kr([(-.32, .95), (-.12, .88), (.06, .96)], ZOLTY, r * .045)
    for x, y in ((.28, -.84), (.42, -.88), (.55, -.8)): bl([(x - .08, y + .2), (x - .07, y), (x + .02, y - .07), (x + .09, y + .03), (x + .08, y + .2)], CZER)
    bl([(.58, -.42), (.68, -.3), (.62, -.14), (.52, -.24)], CZER)                                     # korale
    bl([(.24, -.66), (.42, -.74), (.6, -.64), (.6, -.44), (.56, -.2), (.6, .05), (.42, .34), (.1, .44), (-.24, .34), (-.42, .08), (-.34, -.1), (-.02, -.06), (.14, -.3)], (196, 92, 36))
    for dx in (0, .1, .2): kr([(.22 + dx, -.36), (.16 + dx, -.16), (.22 + dx, -.02)], ZOLTY, r * .035, False)
    bl([(.16, .0), (.12, .22), (-.14, .28), (-.38, .12), (-.1, .06)], zielen); kr([(.02, .12), (-.1, .19), (-.24, .14)], BIALY, r * .03, False)
    plama(P([(.58, -.62), (.86, -.5), (.58, -.42)]), ZOLTY, o)
    m, d = k.maska(); q = P([(.46, -.56)])[0]; d.ellipse([q[0] - r * .055, q[1] - r * .055, q[0] + r * .055, q[1] + r * .055], fill=255); k.farba(m, CZARNY, 1, 0)

    def litery(txt, y, h, c, obr, maxw):      # grube litery pedzlem, kazda troche inna
        L, w = napis(txt, h, rng, .022, .3, .62, 0, .025, ostre=False); f = min(1, maxw / w); L = [[q * [f, 1] + [(W - (w - h * .3) * f) / 2, y] for q in l] for l in L]
        for cc, g, dx in ((obr, h * .3, (.05 * S, .05 * S)), (obr, h * .3, (0, 0)), (c, h * .17, (0, 0))):
            m, d = k.maska()
            for l in L:
                for q in l: kreska(d, q + dx, g)
            k.farba(m, cc, .96, 0)
        return L
    plama(falisty(.3 * S, H * .6, W - .3 * S, H * .785), BIALY, .05 * S)
    litery("KS KOGUT", H * .632, H * .12, zielen, CZARNY, W * .8); zacieki(k, [[np.array([[W * v, H * .775]])] for v in (.14, .3, .47, .66, .82)], BIALY, .2 * S, 7, .55)
    litery("DUMA DZIELNICY", H * .835, H * .06, BIALY, CZARNY, W * .84)
    litery("1923", H * .925, H * .04, ZOLTY, CZARNY, W * .3)
    return naloz(img, k.im, x0, y0, ppm, jasnosc)


if __name__ == "__main__":                    # podglad: python3 graffiti.py plik.png
    import sys
    r = np.random.default_rng(4); t = Image.new("RGB", (1200, 290), (128, 127, 122)); sciana(t, (10, 10, 1190, 280), r, 100); t.save(sys.argv[1])
