"""Lane arrows: the aerial photo gives a ragged blob; here it is replaced by the painted arrow that fits it best (own drawing after the Danish standard shapes), or left out."""
import math,numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity
def _t():
    head=[(3.1,-.45),(5,0),(3.1,.45)];sh=lambda a,b:Polygon([(a,-.1),(b,-.1),(b,.1),(a,.1)])
    side=lambda s,a=3.0:unary_union([Polygon([(a-.75,.1*-s),(a+.35,.1*s),(a+.35,.55*s),(a+.1,.55*s),(a+.1,.3*s),(a-.75,.1*s)]).buffer(0),Polygon([(a-.5,.5*s),(a+.95,.5*s),(a+.3,1.25*s)])])
    S=unary_union([sh(0,3.15),Polygon(head)]);o={'S':S}
    for s,n in((1,'L'),(-1,'R')): o[n]=unary_union([sh(0,2.35),side(s)]);o['S'+n]=unary_union([S,side(s,1.9)])
    o['LR']=unary_union([o['L'],o['R']])
    return {k:affinity.translate(v.buffer(.001),-2.5,0) for k,v in o.items()}
T=_t()
def fit(p,ang,least=.4,flips=(1,)):
    """p: blob, ang: direction of the traffic in that lane. Returns (polygon,kind,score) or None"""
    c=p.centroid;q=affinity.rotate(affinity.translate(p,-c.x,-c.y),-ang,origin=(0,0),use_radians=True);a,b,d,e=q.bounds;L=d-a;W=e-b
    if not 3<L<8.5 or W>3 or W>.8*L: return None
    best=(0,)
    for k,t in T.items():
        for fl in flips:
            for ln in(L,5.0):
                f=ln/5;v=affinity.scale(t,f*fl,(.85+.15*f)*fl,origin=(0,0));x0,y0,x1,y1=v.bounds
                for dx in((a+d)/2-(x0+x1)/2,-v.centroid.x):
                    for dy in((b+e)/2-(y0+y1)/2,-v.centroid.y):
                        w=affinity.translate(v,dx,dy);wb=w.buffer(.1);i=wb.intersection(q).area;s=i/(wb.area+q.area-i)
                        if s>best[0]: best=(s,w,k)
    if best[0]<least: return None
    return affinity.translate(affinity.rotate(best[1],ang,origin=(0,0),use_radians=True),c.x,c.y),best[2],best[0]
