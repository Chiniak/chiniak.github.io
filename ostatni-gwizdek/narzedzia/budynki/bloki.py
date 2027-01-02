"""Sprite'y blokow z wielkiej plyty (extra.blok) na bialym tle i przezroczyste. Uzycie: python3 bloki.py [nazwa ...]"""
import sys,os
R=os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode=True; sys.path.insert(0,R); os.chdir(R)
import numpy as np
from PIL import Image
import textures as T, geometry as G, extra as X
from render import Scene,render,grade
OUT=os.path.join(R,"..","grafiki","bloki","")
box=G.box
def job(name,floors,L,ent,pastel,mural,seed,night=False,dirt=1.5):
    if night: T.NIGHT=0.42
    else: T.NIGHT=0.0
    w0=T.weather
    def weather(img,rng,dirt=.3,**k):
        o=w0(img,rng,dirt=min(.75,dirt*D),**k)
        if not night: return o
        a=np.asarray(img.convert("RGB")).astype(int); r,g,b=a[...,0],a[...,1],a[...,2]
        lit=(r>=248)&(g>150)&(r-b>90)   # brud nie gasi zapalonych szyb
        return Image.composite(img.convert("RGB"),o.convert("RGB"),Image.fromarray((lit*255).astype(np.uint8)))
    T.weather=weather
    D=dirt; K=30
    h=1.2+floors*2.8+1
    def b2(sc,x0,y0,z0,x1,y1,z1,*a,**k):
        if floors<=5 and abs(z1-(h+2.6))<1e-6: return   # niskie bloki nie mialy wind
        return box(sc,x0,y0,z0,x1,y1,z1,*a,**k)
    G.box=b2
    sc=Scene(); X.blok(sc,np.random.default_rng(seed),0,0,L=L,floors=floors,pastel=pastel,entrances=ent,mural=mural)
    kw=dict(sun=(-.35,.55,.9),sun_col=(.30,.34,.46),sky_col=(.24,.27,.38),night=True) if night else dict(sun=(-.42,.62,.95),sun_col=(.38,.38,.38),sky_col=(1.12,1.14,1.18))
    im=grade(render(sc,K=K,ss=2,transparent=True,margin=30,verbose=False,**kw),sat=.8,warm=(1,1,1))
    T.weather=w0; G.box=box
    im=im.crop(im.getchannel("A").getbbox())
    im.save(OUT+name+"_przezroczysty.png")
    bg=Image.new("RGBA",(im.width+80,im.height+80),(18,20,24) if night else (255,255,255)); bg.alpha_composite(im,(40,40)); bg.convert("RGB").save(OUT+name+".png")
    print(name,im.size,flush=True)
JOBS=[("blok_4_pietra",5,36,3,None,False,7),("blok_4_pietra_noc",5,36,3,None,False,7,True),
      ("blok_10_pieter",11,36,2,None,False,11),("blok_mural",5,29,2,None,True,5)]
if __name__=="__main__":   # kazdy blok w osobnym procesie; nazwy w argumentach = tylko te bloki
    from multiprocessing import Pool
    todo=[j for j in JOBS if not sys.argv[1:] or j[0] in sys.argv[1:]]
    with Pool(min(len(todo),os.cpu_count() or 1)) as p: p.starmap(job,todo,chunksize=1)
