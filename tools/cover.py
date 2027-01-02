"""What covers the ground where no map says it: asphalt, light paving or plants, read from the infrared and red bands of the free aerial photo of 2026 (GeoDanmark, CC BY 4.0).
Only outlines and a class are kept, no picture. asphalt: grey and no plants; slab: light and warm. Bare earth and bushes without leaves stay what they were."""
import os,pickle,numpy as np,shapely
from shapely.geometry import shape,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
import opendata
from common import polys
K=.5;FILE=opendata.O+'cover.pkl'
def sheet(f):
    """classes of one photo sheet: 1 asphalt, 2 slab, 3 plants, 0 unknown"""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.features import shapes,sieve
    from scipy.ndimage import gaussian_filter,distance_transform_edt,median_filter
    from affine import Affine
    import ortho
    r=rasterio.open(f);b=r.bounds;w,h=int((b.right-b.left)/K),int((b.top-b.bottom)/K);a=r.read([1,2,3,4],out_shape=(4,h,w),resampling=Resampling.average).astype(np.float32);R,G,B,I=[gaussian_filter(v,.8) for v in a]
    s=R+G+B;v=(I-R)/(I+R+1);warm=(R-B)/(s/3+8);dark=(I<22)|(v<-.24);c=np.zeros(v.shape,np.uint8)
    c[v<.035]=1;c[(v<.05)&(warm>.03)&(s>330)]=2;c[(v<.05)&(warm>.03)&(s<=330)]=4;c[v>=.11]=3;bad=dark|(s<1)
    j=distance_transform_edt(bad,return_distances=False,return_indices=True);far=distance_transform_edt(bad);c=c[j[0],j[1]];c[far*K>7]=0
    c=median_filter(c,5);c=sieve(c,70);t=Affine(K,0,b.left-ortho.E0,0,-K,b.top-ortho.N0_);o=[]
    for g,k in shapes(c,mask=(c>0)&(c<4),transform=t):
        p=shape(g).simplify(.75)
        if p.area>16: o.append((int(k),p if p.is_valid else p.buffer(0)))
    return o
def all():
    if os.path.exists(FILE): return pickle.load(open(FILE,'rb'))
    import ortho
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(8) as x: o=[q for l in x.map(sheet,[f for _,f in ortho.files()]) for q in l]
    pickle.dump(o,open(FILE,'wb'));return o
def ov(f,*a):
    """an overlay that cannot fail on nearly equal edges: again on a 1 mm grid"""
    try: return f(*a)
    except shapely.errors.GEOSException: return f(*[shapely.set_precision(unary_union([p for p in polys(shapely.make_valid(q)) if p.area>1e-4]),.001) for q in a],grid_size=.001)
def fill(free,bld,keep,M,amin=22):
    """[(material, area)] for the free ground. bld: houses, keep: places where the map knows better"""
    if os.environ.get('ODM_OLD'): return []
    if free.is_empty: return []
    try: C=all()
    except Exception as e: print('cover',e);return []
    S=[(k,p) for k,p in C if k in M];t=STRtree([p for _,p in S]);H=STRtree(bld);x0,n0,x1,n1=free.bounds;out={m:[] for m in M.values()};Z=128;shapely.prepare(free)
    for x in np.arange(np.floor(x0/Z)*Z,x1,Z):
        for n in np.arange(np.floor(n0/Z)*Z,n1,Z):
            c=box(x,n,x+Z,n+Z);i=t.query(c,predicate='intersects')
            if not len(i) or not free.intersects(c): continue
            c9=c.buffer(6);f=free.intersection(c9).difference(keep);h=[bld[j] for j in H.query(c9,predicate='intersects')];f=f.difference(unary_union(h)) if h else f
            if f.is_empty: continue
            done=None
            for k in M:
                q=[S[j][1] for j in t.query(c9,predicate='intersects') if S[j][0]==k]
                if not q: continue
                g=ov(shapely.intersection,ov(shapely.intersection,unary_union(q),f).buffer(-1.7,quad_segs=4).buffer(3,quad_segs=4).buffer(-1.2,quad_segs=4).simplify(.12),f);g=unary_union([p for p in polys(g) if p.area>amin])
                if done is not None: g=ov(shapely.difference,g,done)
                if g.is_empty: continue
                done=g if done is None else done.union(g);out[M[k]].append((c,g))
            if done is None: continue
            rest=ov(shapely.difference,f,done);thin=ov(shapely.difference,rest,rest.buffer(-.7).buffer(.75)) # narrow strips of grass between paving and a wall belong to the paving
            for m in out:
                if out[m] and out[m][-1][0] is c:
                    g=out[m][-1][1];a=[p for p in polys(thin) if p.area>.05 and p.buffer(.05).intersects(g)];thin=ov(shapely.difference,thin,unary_union(a)) if a else thin;out[m][-1]=(c,ov(shapely.intersection,ov(shapely.intersection,unary_union([g,*[p.buffer(.03,join_style='mitre') for p in a]]),f),c).simplify(.2))
    return [(m,unary_union([g for _,g in v if not g.is_empty])) for m,v in out.items() if v]
if __name__=='__main__':
    import time;t=time.time();C=all();print(len(C),{k:round(sum(p.area for q,p in C if q==k)) for k in(1,2,3)},round(time.time()-t),'s')
