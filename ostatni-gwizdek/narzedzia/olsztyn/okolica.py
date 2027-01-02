"""Co jest w danym miejscu planu: schody, sciezki, parkingi, rzezby, budynki (w kratkach gry).
Uzycie: okolica.py katalog_z_parquet x0 y0 x1 y1"""
import sys, os
B = [float(v) for v in sys.argv[2:6]]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "generuj.py"), encoding="utf8").read().split("# --- czego")[0])
B = shapely.box(*B)
for n in ("segment", "infrastructure", "land_use", "building"):
    for g, r in R(n):
        if not g.intersects(B) or r["class"] in ("grass", "kerb", "waste_basket", "crossing"): continue
        if "Line" in g.geom_type:
            for q in czesci(g.intersection(B).simplify(.4), "LineString"): print(n, r["class"], nm(r), [(round(x, 1), round(y, 1)) for x, y in q.coords])
        else: print(n, r["class"], nm(r), [round(v, 1) for v in g.bounds])
