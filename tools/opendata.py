"""GeoDanmark and the height model in local coordinates, clipped to the map area.
opendata.py  -> data/raw/open/geo.pkl : {entity: [(geometry, attributes)]}
H('Overflade') / H('Terraen') -> mosaic of the 0.4 m height model with .at(x,n)
"""
import os,sys,glob,sqlite3,pickle,numpy as np,shapely
from shapely import wkb
from shapely.affinity import translate
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,ROOT+'/tools');O=ROOT+'/data/raw/open/'
if not os.path.exists(O): O=os.path.dirname(os.path.dirname(ROOT))+'/data/raw/open/' # a test copy uses the data of the map it came from
E0,N0=587000,6139800
DULL={'fid','datafordeleropdateringstid','datafordelerrowid','datafordelerrowversion','datafordelerregisterimportsequencenumber','objectid','feltliste','id_namespace','tempid','registreringsspecifikation','dataansvar','forretningshaendelse','forretningsomraade','forretningsproces','registreringsaktoer','registreringtil','virkningsaktoer','virkningtil','virkningfra'}
def extract():
    from area import AREA
    A=translate(AREA.buffer(25),E0,N0);b=A.bounds;shapely.prepare(A);out={}
    for f in sorted(glob.glob(O+'*.gpkg')):
        e=os.path.basename(f)[:-5];c=sqlite3.connect(f);t,g=c.execute('select table_name,column_name from gpkg_geometry_columns').fetchone()
        col=[r[1] for r in c.execute(f'pragma table_info("{t}")')];gi=col.index(g);L=[]
        for r in c.execute(f'select * from "{t}"'):
            q=r[gi]
            if not q: continue
            n=[0,32,48,48,64][(q[3]>>1)&7]
            if n==32:
                x0,x1,y0,y1=np.frombuffer(q[8:40],'<f8' if q[3]&1 else '>f8')
                if x1<b[0] or x0>b[2] or y1<b[1] or y0>b[3]: continue
            m=wkb.loads(bytes(q[8+n:]))
            if m.intersects(A): L.append((translate(m,-E0,-N0),{k:v for k,v in zip(col,r) if k not in DULL and k!=g and v is not None}))
        out[e]=L
    pickle.dump(out,open(O+'geo.pkl','wb'));return out
def geo():return pickle.load(open(O+'geo.pkl','rb'))
class H:
    """heights from the 1 km squares, north up, cell centres"""
    def __init__(s,kind,box=None):
        import rasterio,re
        from area import AREA
        b=box or AREA.buffer(20).bounds;s.r=.4;s.x0=np.floor((b[0]+E0)/s.r)*s.r-E0;s.n1=np.ceil((b[3]+N0)/s.r)*s.r-N0;w=int((b[2]-s.x0)/s.r)+2;h=int((s.n1-b[1])/s.r)+2;s.a=np.full((h,w),np.nan,np.float32)
        for f in glob.glob(O+kind+'_*.tif'):
            with rasterio.open(f) as d:
                x=d.bounds.left-E0;n=d.bounds.top-N0;i=int(round((x-s.x0)/s.r));j=int(round((s.n1-n)/s.r));W,Hh=d.width,d.height
                i0,j0,i1,j1=max(0,i),max(0,j),min(w,i+W),min(h,j+Hh)
                if i1<=i0 or j1<=j0: continue
                v=d.read(1,window=((j0-j,j1-j),(i0-i,i1-i))).astype(np.float32);v[v==d.nodata]=np.nan;s.a[j0:j1,i0:i1]=v
    def at(s,x,n):
        u=(np.asarray(x,float)-s.x0)/s.r-.5;v=(s.n1-np.asarray(n,float))/s.r-.5;i=np.clip(u.astype(int),0,s.a.shape[1]-2);j=np.clip(v.astype(int),0,s.a.shape[0]-2);a=np.clip(u-i,0,1);b=np.clip(v-j,0,1);A=s.a
        return (A[j,i]*(1-a)+A[j,i+1]*a)*(1-b)+(A[j+1,i]*(1-a)+A[j+1,i+1]*a)*b
if __name__=='__main__':
    from collections import Counter
    for e,L in extract().items():
        K=Counter((k,str(v)[:26]) for g,a in L for k,v in a.items() if k not in('id_lokalid','registreringfra') and not isinstance(v,float))
        print(e,len(L),L[0][0].geom_type if L else '',[(a,b,c) for (a,b),c in K.most_common(60) if a not in('status','geometristatus','planstedfaestelsesmetode','vertikalstedfaestelsesmetode','plannoejagtighed','vertikalnoejagtighed','kommunekode')][:10])
