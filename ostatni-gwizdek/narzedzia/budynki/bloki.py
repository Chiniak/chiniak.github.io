"""Sprite'y blokow z wielkiej plyty (extra.blok) na bialym tle i przezroczyste. Uzycie: python3 bloki.py"""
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
    T.weather=lambda img,rng,dirt=.3,**k:w0(img,rng,dirt=min(.75,dirt*D),**k)
    D=dirt
    h=1.2+floors*2.8+1
    def b2(sc,x0,y0,z0,x1,y1,z1,*a,**k):
        if floors<=5 and abs(z1-(h+2.6))<1e-6: return   # niskie bloki nie mialy wind
        return box(sc,x0,y0,z0,x1,y1,z1,*a,**k)
    G.box=b2
    sc=Scene(); X.blok(sc,np.random.default_rng(seed),0,0,L=L,floors=floors,pastel=pastel,entrances=ent,mural=mural)
    kw=dict(sun=(-.35,.55,.9),sun_col=(.30,.34,.46),sky_col=(.24,.27,.38),night=True) if night else dict(sun=(-.42,.62,.95),sun_col=(.38,.38,.38),sky_col=(1.12,1.14,1.18))
    im=grade(render(sc,K=20,ss=2,transparent=True,margin=30,verbose=False,**kw),sat=.8,warm=(1,1,1))
    T.weather=w0; G.box=box
    im=im.crop(im.getchannel("A").getbbox())
    im.save(OUT+name+"_przezroczysty.png")
    bg=Image.new("RGBA",(im.width+80,im.height+80),(18,20,24) if night else (255,255,255)); bg.alpha_composite(im,(40,40)); bg.convert("RGB").save(OUT+name+".png")
    print(name,im.size,flush=True)
job("blok_4_pietra",5,36,3,None,False,7)
job("blok_4_pietra_noc",5,36,3,None,False,7,night=True)
job("blok_10_pieter",11,36,2,None,False,11)
job("blok_mural",5,29,2,None,True,5)
