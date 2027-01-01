"""Roof colours from the free 2026 aerial photo (GeoDanmark orthophoto 12.5 cm, CC BY 4.0). One number per roof: no picture is copied into the map."""
import os,glob,json,numpy as np
from affine import Affine
from rasterio.features import rasterize
import opendata
from common import ROOT
E0,N0_=587000,6139800
def files():
    import rasterio
    return [(rasterio.open(f),f) for f in sorted(glob.glob(opendata.O+'GeoDKO12,5cm_2026_*.tif'))]
def cut(F,b,pad=1):
    """pixels (h,w,3) of box b (local metres) with its transform, from the sheet that holds most of it"""
    import rasterio
    from rasterio.windows import from_bounds
    best=None
    for r,f in F:
        q=r.bounds;x0,x1=max(b[0]-pad+E0,q.left),min(b[2]+pad+E0,q.right);y0,y1=max(b[1]-pad+N0_,q.bottom),min(b[3]+pad+N0_,q.top)
        if x1-x0>1 and y1-y0>1 and (best is None or (x1-x0)*(y1-y0)>best[0]): best=((x1-x0)*(y1-y0),r,x0,y0,x1,y1)
    if best is None: return None
    _,r,x0,y0,x1,y1=best;w=from_bounds(x0,y0,x1,y1,r.transform).round_offsets().round_lengths();a=r.read([1,2,3],window=w)
    return np.moveaxis(a,0,2),r.window_transform(w)
def roof(F,p):
    q=p.buffer(-.7)
    if q.is_empty or q.area<3: q=p.buffer(-.3)
    if q.is_empty: return None
    c=cut(F,p.bounds)
    if c is None: return None
    a,t=c;t=Affine.translation(-E0,-N0_)*t;m=rasterize([(q,1)],out_shape=a.shape[:2],transform=t,fill=0,dtype=np.uint8).astype(bool);v=a[m].astype(float)
    if len(v)<60: return None
    l=v.mean(1);k=(l>=np.percentile(l,45))&(l<=np.percentile(l,92));return [round(float(x),1) for x in np.median(v[k],0)]+[round(float(np.percentile(l,90)-np.percentile(l,15)),1)]
def colours(ps):
    """{roofs.key: colour} for these outlines, kept between builds"""
    import pickle,roofs
    f=opendata.O+'roofcol.pkl'
    if os.environ.get('ODM_OLD') or not (os.path.exists(f) or glob.glob(opendata.O+'GeoDKO12,5cm_2026_*.tif')): return {}
    D=pickle.load(open(f,'rb')) if os.path.exists(f) else {};T=[p for p in ps if roofs.key(p) not in D]
    if T:
        F=files()
        if F:
            for p in T: D[roofs.key(p)]=roof(F,p)
            g=f+str(os.getpid());pickle.dump(D,open(g,'wb'));os.replace(g,f)
    return D
def clear(c):
    """take the blue haze of the photo away and bring the sunlit value down to the colour of the material"""
    r,g,b=[max(0,(v-h)/(255-h)) for v,h in zip(c[:3],(26,40,50))];m=(r+g+b)/3;k=1.6 if r>1.12*b else .35;o=[max(.1,min(.86,(m+(v-m)*k)*.84)) for v in(r,g,b)];return tuple(int(255*v) for v in o)
def dress(b,c):
    """material and colour of the roof as the photo shows it"""
    if not c or b.t.get('roof:colour') or b.rm=='glassroof' or (getattr(b,'fact',None) or {}).get('rc'): return
    r,g,l=clear(c);red=r/max(g,1);flat=b.rs=='flat' or max([np.hypot(*q[:2]) for _,P in(getattr(b,'meas',None) or []) for q in P],default=.5)<.14
    if b.rm=='copper' and g>r: return
    if flat: b.rm='felt'
    elif red>1.28: b.rm='tile'
    elif b.rm=='tile' and red<1.1 and b.style not in('old','timber','b1900'): b.rm='slate'
    elif b.rm=='felt' and not flat and b.p.area<400: b.rm='slate'
    b.rc=(r,g,l)
if __name__=='__main__':
    for c in((225,160,130),(90,100,110),(172,178,183),(120,80,75)): print(c,clear(c))
