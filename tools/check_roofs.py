"""Finds buildings whose roof does not cover the footprint. check_roofs.py"""
import sys,os;sys.path.insert(0,os.path.dirname(__file__));sys.stdout.reconfigure(encoding='utf8')
from build import setup;from common import *;from meshio import Mesh
bd=setup()[2];bad=[];n=0
for b in bd.bs:
    if b.p.area<20 or b.t.get('building') in('roof','carport'): continue
    for hero in((True,) if b.hero else (False,)):
        M=Mesh();bd.win=[];bd.signs=[]
        try: bd.build(b,M,hero)
        except Exception as e: bad.append((0,b.id,b.name,str(e)[:60],b.hero,b.c));continue
        T=[]
        for m,(P,F,N,*_) in M.merged().items():
            a,c,d=P[F[:,0]],P[F[:,1]],P[F[:,2]];k=np.cross(c-a,d-a);up=k[:,2]>1e-3
            T+=[Polygon(t[:,:2]) for t in np.stack([a,c,d],1)[up]]
        rng_=np.random.default_rng(1);x0,y0,x1,y1=b.p.bounds;q=rng_.uniform((x0,y0),(x1,y1),(900,2));pts=shapely.points(q);pts=pts[shapely.contains(b.p.buffer(-.4),pts)][:250];n+=1
        if not len(pts) or not T: continue
        tr=STRtree(T);i=np.unique(tr.query(pts,predicate='intersects')[0]);cov=len(i)/len(pts)
        if cov<.97: bad.append((round(cov,2),b.id,b.name,b.rs,b.hero,[round(v) for v in b.c],round(b.p.area),b.style,len(b.parts)))
print(n,'checked, missing roof:',len(bad))
for x in sorted(bad,key=lambda x:x[0])[:30]: print(x)
