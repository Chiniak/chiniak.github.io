"""Ulice do gry z generatora generuj_kafelek.py: pas jezdni (4 rozne odcinki), skrzyzowanie bez linii, plyty chodnika.
2 px tekstury = 1 px swiata gry; jezdnia 76 px swiata, plyta chodnika 16 px. Wkleja do stalej ULICE w index.html.
Uzycie: python3 ulica.py"""
import os, re, io, base64, tempfile, contextlib
from multiprocessing import Pool
import numpy as np
from PIL import Image
R = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(R, "generuj_kafelek.py"), encoding="utf8").read().split("# --- kafelek izometryczny")[0]


def odcinek(a):
    seed, studzienka, linia = a
    s = re.sub(r"^SEED = .*$", f"SEED = {seed}", SRC, flags=re.M)
    s = s.replace('tex.save(f"asfalt_tekstura_{SEED}.png")', "")
    s = s.replace("for _ in range(9):\n    c = crack(", "for _ in range(6):\n    c = crack(")
    if not studzienka: s = re.sub(r"0\.4\)\), 30\b|, 30\ndx = ", lambda m: m[0].replace("30", "-20"), s)
    if not linia:
        s = s.replace("albedo += (line * wear)", "albedo += (0 * line * wear)")
        s = s.replace("gutter *= road_mask", "gutter *= 0 * road_mask").replace("0.35 * cast", "0 * cast").replace("0.2 * ao", "0 * ao")
    g = {}
    exec(compile(s, "odcinek", "exec"), g)
    return g["color"]


def noc(c, k, barwa):      # przyciemnienie z zachowaniem kontrastu
    return np.clip(c * k * np.array(barwa), 0, 1)


def webp(a, size, q):
    im = Image.fromarray((a * 255).astype(np.uint8)).resize(size, Image.LANCZOS)
    b = io.BytesIO(); im.save(b, "WEBP", quality=q, method=6); return b.getvalue()


if __name__ == "__main__":
    with Pool(5) as p:
        *cz, skrz = p.map(odcinek, [(7, 1, 1), (12, 0, 1), (23, 1, 1), (41, 0, 1), (58, 0, 0)])
    F = 48                 # odcinki przenikaja sie na F px, wiec nie widac szwow
    pas = np.concatenate([c[104:408] for c in cz], 1)
    for i in range(4):
        w = np.linspace(0, 1, F)[None, :, None]; x = i * 512
        pas[:, x:x + F] = cz[i - 1][104:408, :F] * (1 - w) + cz[i][104:408, :F] * w
    chod = np.concatenate([np.concatenate([c[24:88], c[424:488]]) for c in cz])
    out = {"jezdnia": webp(noc(pas, .78, (.96, .98, 1.06)), (1024, 152), 80),
           "skrzyz": webp(noc(skrz[104:408, 104:408], .78, (.96, .98, 1.06)), (152, 152), 80),
           "chodnik": webp(noc(chod, .56, (.97, .98, 1.05)), (256, 256), 78)}
    for k, v in out.items():
        open(os.path.join(R, "..", "grafiki", "asfalt", f"gra_{k}.webp"), "wb").write(v); print(k, len(v) // 1024, "KB")
    P = os.path.join(R, "..", "..", "index.html"); t = open(P, encoding="utf8").read()
    line = "const ULICE={" + ",".join(f'"{k}":"data:image/webp;base64,{base64.b64encode(v).decode()}"' for k, v in out.items()) + "};\n"
    t, n = re.subn(r"const ULICE=\{.*?\};\n", lambda _: line, t)
    if not n: t = t.replace("const BMAN={", line + "const BMAN={", 1)
    open(P, "w", encoding="utf8").write(t)
