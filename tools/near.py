"""List buildings: near.py x n r   (local metres)"""
import sys;sys.stdout.reconfigure(encoding='utf8')
from common import *
import buildings,surfaces
osm=load_osm();L=buildings.load(osm,None)
A=sys.argv[1:]
for k in range(0,len(A),3):
    x,n,r=map(float,A[k:k+3]);print('==',x,n,r)
    for b in L:
        if b.p.distance(Point(x,n))<r:
            b.t={k:v for k,v in b.t.items() if not k.startswith(('addr','source','osak','ref','name:','wiki','check'))}
            print(b.id,b.k,b.name,[round(c) for c in b.c],round(b.p.area),b.style,b.wm,b.wc,b.rm,b.rs,'L',b.L,'eave',round(b.eave,1),b.year,'parts',len(b.parts),str(b.t)[:220])
            for q in b.parts[:60]:print('    P',q.id,[round(c,1) for c in q.c],round(q.p.area,1),{k:v for k,v in q.t.items() if k.split(':')[0] in('height','min_height','roof','building') and k!='building:part'})
