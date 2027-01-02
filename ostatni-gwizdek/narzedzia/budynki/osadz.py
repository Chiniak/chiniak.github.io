"""Wkleja sprite'y z ../wyniki/gra (webp + json) do BART/BMAN w index.html. Uzycie: python3 osadz.py nazwa ... [-nazwa_do_usuniecia ...]"""
import sys, json, base64, re, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
P = "../../index.html"; t = open(P, encoding="utf8").read()
m = re.search(r"const BMAN=(\{.*?\});\n", t); man = json.loads(m[1])
USUN = [n[1:] for n in sys.argv[1:] if n[0] == "-"]; NOWE = [n for n in sys.argv[1:] if n[0] != "-"]
for n in USUN:
    man.pop(n, None); t = re.sub(r'"%s":"data:image/webp;base64,[^"]*",?\n?' % n, "", t)
m = re.search(r"const BMAN=(\{.*?\});\n", t)
for n in NOWE:
    j = json.load(open(f"../wyniki/gra/{n}.json"))
    man[n] = {k: v for k, v in j.items() if k not in ("name", "kind", "orient")}
t = t[:m.start(1)] + json.dumps(man, separators=(",", ":")) + t[m.end(1):]
for n in NOWE:
    b = '"%s":"data:image/webp;base64,%s"' % (n, base64.b64encode(open(f"../wyniki/gra/{n}.webp", "rb").read()).decode())
    t, k = re.subn(r'"%s":"data:image/webp;base64,[^"]*"' % n, lambda _: b, t)
    if not k: t = t.replace("const BART={", "const BART={" + b + ",\n", 1)
open(P, "w", encoding="utf8").write(t)
