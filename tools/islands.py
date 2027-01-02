"""Traffic islands, planted strips between the lanes and raised cycle tracks, from the measured road edges of GeoDanmark (Vejkant, Helle). What covers them
(grass, planting, asphalt or paving) is read as one colour per island in the free aerial photo of 2026, compared with the road beside it; the kind of plants is ESTIMATED."""
import os,numpy as np,shapely
from shapely.ops import polygonize,unary_union
from shapely.strtree import STRtree
import opendata
from common import polys
def grid(f,k):
    x0,n0,x1,n1=f.bounds;X,N=[v.ravel() for v in np.meshgrid(np.arange(x0+k/2,x1,k),np.arange(n0+k/2,n1,k))];i=shapely.contains_xy(f,X,N);return X[i],N[i]
def cover(F,p):
    """grass, soil, cycle or slab"""
    import ortho
    L=p.length/2;w=2*p.area/p.length;long='cycle' if L>25 and 1<w<4.2 else 'slab';r=p.buffer(1.6)
    c=ortho.cut(F,r.bounds,0) if F else None
    if c is None or min(c[0].shape[:2])<5: return long
    a,t=c;yy,xx=np.mgrid[:a.shape[0],:a.shape[1]];E=t.a*(xx+.5)+t.c-ortho.E0;N=t.e*(yy+.5)+t.f-ortho.N0_;q=p.buffer(-.35);q=p if q.is_empty else q
    v=a[shapely.contains_xy(q,E,N)].astype(float);o=a[shapely.contains_xy(r.difference(p.buffer(.3)),E,N)].astype(float)
    if len(v)<12 or len(o)<12: return long
    f=lambda u:(u[:,0]-u[:,2])/(u.mean(1)+12)
    if (f(v)>np.percentile(f(o),40)+.1).mean()<(.42 if w>1.7 and o.mean()>95 else .7): return long # narrow or in the shade: be sure
    g=np.median((2*v[:,1]-v[:,0]-v[:,2])/(v.mean(1)+12));return 'grass' if g>.02 else 'soil' if v.mean()<165 or w>1.6 else 'slab'
def load(EXT,road,ways,cyc=()):
    """[(polygon, cover)] inside the road surface. ways: middle lines of what drives there; a face that one of them follows is a lane, not an island"""
    if not os.path.exists(opendata.O+'geo.pkl') or os.environ.get('ODM_OLD'): return []
    G=opendata.geo();x0,n0,x1,n1=EXT.bounds;E=[shapely.force_2d(g) for k in('Vejkant','Helle') for g,a in G.get(k,[])];E=[g for g in E if g.intersects(EXT)];road=unary_union([road]);shapely.prepare(road);wt=STRtree(ways) if ways else None;ct=STRtree(cyc) if len(cyc) else None;out=[]
    try: import ortho;F=ortho.files()
    except Exception: F=[]
    for f in polygonize(unary_union(E)):
        w=2*f.area/f.length
        if not 1.2<f.area<6000 or w>9: continue
        X,N=grid(f,max(.35,(f.area/60)**.5))
        if len(X)<2 or shapely.contains_xy(road,X,N).mean()<.6: continue
        if wt is not None and sum(ways[i].intersection(f).length for i in wt.query(f,predicate='intersects'))>.25*f.length/2: continue
        m='cycle' if ct is not None and sum(cyc[i].intersection(f).length for i in ct.query(f,predicate='intersects'))>.25*f.length/2 else cover(F,f)
        out.append((f,m))
    return out
def sheet(I,out):
    """a picture of 40 islands on the photo, only to look at"""
    from PIL import Image,ImageDraw
    import ortho
    F=ortho.files();I=sorted(I,key=lambda q:-q[0].area);o=Image.new('RGB',(1600,1100));d=ImageDraw.Draw(o)
    for i,k in enumerate(np.linspace(0,len(I)*.55,40).astype(int)):
        p,m=I[k];c=p.representative_point();X,Y=i%8*200,i//8*220;q=ortho.cut(F,(c.x-15,c.y-15,c.x+15,c.y+15),0)
        if q is None: continue
        o.paste(Image.fromarray(q[0]).resize((198,198)),(X,Y));d.line([(X+min(max((x-c.x+15)*6.6,0),198),Y+min(max((c.y+15-n)*6.6,0),198)) for x,n in np.array(p.exterior.segmentize(1).coords)],fill=(255,0,0));d.text((X+3,Y+202),f'{m} {p.area:.0f} m2 {c.x:.0f},{c.y:.0f}',fill=(255,255,255))
    o.save(out)
if __name__=='__main__':
    import sys,pickle,json,gzip,collections
    from shapely.geometry import LineString,box
    W=json.loads(gzip.open('web/data/world.glz').read());P=np.array(W['pts'])[:,:2]*[1,-1];way,cy=[[LineString(P[q['p']]) for q in W['ways'] if len(q['p'])>1 and not q.get('u') and (q['h']=='cycleway' if k else q['h'] not in('footway','path','steps','cycleway'))] for k in(0,1)]
    I=load(box(-2400,-2400,2400,2400),pickle.load(open('work/road.pkl','rb')),way,cy);print(len(I),collections.Counter(m for _,m in I),{k:round(sum(p.area for p,m in I if m==k)) for k in('grass','soil','slab','cycle')})
    T=np.array(json.load(open('work/inroad.json'))['tree']);u=unary_union([p for p,m in I]).buffer(.6);print('trees inside',shapely.contains_xy(u,T[:,0],T[:,1]).sum(),'of',len(T));sheet(I,sys.argv[1])
