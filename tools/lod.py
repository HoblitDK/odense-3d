"""Distant copy of every tile: one mesh with flat colours (texture averages baked in), coarse ground, plain houses. Saved as x_y.lod.glz."""
import re,os,numpy as np,shapely
from common import *
from surfaces import cells,EXT
import bridges
from meshio import Mesh,tri,write_glb
from PIL import Image
def tints():
    """linear average colour per material: texture mean times the material colour in materials.js"""
    js=open(os.path.join(ROOT,'web','js','materials.js'),encoding='utf8').read();o={};mean={}
    for name,tx,opt in re.findall(r"(\w+):std\((null|'\w+'),(?:0|\[[^\]]*\]),\{(.*?)\}\)",js):
        c=re.search(r'\bc:0x([0-9a-f]{6})',opt);t=np.ones(3)
        if c: t=(np.array([int(c[1][i:i+2],16) for i in(0,2,4)])/255)**2.2
        tx=tx.strip("'")
        if tx!='null':
            if tx not in mean: mean[tx]=((np.asarray(Image.open(os.path.join(ROOT,'web','tex',tx+'.jpg')).convert('RGB').resize((64,64)))/255.)**2.2).reshape(-1,3).mean(0)
            t=t*mean[tx]
        o[name]=t
    for k in('brick','plaster','concrete','wood','cladding'): o[k+'_w']=o[k]
    return o
SKIP={'paint','railglass','metal','steel'}
def ground(g,keys):
    """coarse ground per tile"""
    L={k:Mesh() for k in keys}
    def put(mat,p,lift,deck,s):
        for (i,j),c in cells(p,TILE):
            if (i,j) not in L: continue
            for _,cc in cells(c,s):
                for q in polys(cc):
                    if q.area<.05: continue
                    v,f=tri(q)
                    if len(f): L[i,j].add(mat,np.c_[v,g.h(v[:,0],v[:,1],deck)+lift],f,v*0,(255,255,255),(0,0,1))
    for mat,lift,p in g.out:
        put(mat,p.difference(g.deckU).intersection(EXT),lift,False,32)
        put(mat,p.intersection(g.deckU),lift,True,16)
    under=EXT.difference(g.water.buffer(.5))
    put('grass',under,-.35,False,16)  # closes the hairline gaps between coarse pieces
    for wi,((p,z),lv) in enumerate(zip(g.waterlv,g.wl)):
        for k,c in cells(p.buffer(0 if wi in g.basin else 1.2).intersection(EXT),TILE):
            for q in (polys(c) if lv.t is None else [q for _,cc in cells(c,32) for q in polys(cc)]) if k in L else []: L[k].flat('water',q,z,(255,255,255),hf=lv)
    D={k:Mesh() for k in keys};bridges.ground(g,L,True);g.deckgeo(D,True)
    for k in D: L[k].extend(D[k])
    return L
T_=None
def write(path,parts):
    """parts: merged meshes to join"""
    global T_
    if T_ is None: T_=tints()
    M={}
    for m in parts:
        for mat,(P,F,N,uv,col,u1) in m.items():
            if mat in SKIP: continue
            t=np.ones(3) if mat=='water' else T_.get(mat,np.full(3,.4))**(1/2.2);M.setdefault('water' if mat=='water' else 'lod',[]).append((P,F,N,uv*0,np.clip(col,0,255)*t,u1 if mat.endswith('_w') else u1*0))
    o={}
    for k,L in M.items():
        n=0;Fs=[]
        for c in L: Fs.append(c[1]+n);n+=len(c[0])
        o[k]=[np.concatenate([c[0] for c in L]),np.concatenate(Fs)]+[np.concatenate([c[i] for c in L]) for i in(2,3,4,5)]
    write_glb(path,{'lod':o});return os.path.getsize(path),sum(len(v[1]) for v in o.values())
