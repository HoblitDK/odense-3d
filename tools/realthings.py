"""Trees and lamp posts where they really stand: GeoDanmark points, and tree crowns found in the height model."""
import os,numpy as np,shapely
from scipy.ndimage import gaussian_filter,maximum_filter,uniform_filter
from scipy.spatial import cKDTree
from shapely.geometry import Point,Polygon,LineString
from shapely.ops import unary_union
import opendata
from common import dtm,inside,B_BOX,AREA_IN,poly_of
LOG={}
def canopy(bld):
    """tree tops: local high points that are neither house, car nor post -> [(x,n,height,crown radius)], bushes the same"""
    import roofs
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    d=roofs.dsm();T=opendata.H('Terraen');C=np.nan_to_num(d.a-T.a);hh,w=C.shape;tr=from_origin(d.x0,d.n1,d.r,d.r)
    M=rasterize([(p.buffer(.9),1) for p in bld],out_shape=(hh,w),transform=tr,fill=0,dtype=np.uint8).astype(bool);C[M]=0;C[C<.4]=0;C[C>38]=0
    S=gaussian_filter(C,1.3);full=uniform_filter((C>1.6).astype(np.float32),7);rough=np.sqrt(np.maximum(uniform_filter(C*C,7)-uniform_filter(C,7)**2,0))
    def tops(lo,hi,win,cov):
        k=(S==maximum_filter(S,win))&(S>lo)&(S<hi)&(full>cov);j,i=np.nonzero(k);return j,i
    out=[]
    for lo,hi,win in((6.5,40,15),(2.6,6.5,9)):
        j,i=tops(lo,hi,win,.3)
        for a,b in zip(j,i):
            q=C[max(0,a-3):a+4,max(0,b-3):b+4];h=float(np.percentile(q,92))
            if rough[a,b]<.25: continue # a smooth top is a roof or a lorry
            r=0
            for k in range(1,22): # how far the crown reaches
                ring=[S[min(hh-1,max(0,a+int(round(k*np.sin(t))))),min(w-1,max(0,b+int(round(k*np.cos(t)))))] for t in np.arange(0,6.28,.785)]
                if np.median(ring)<h*.33: break
                r=k
            out.append((d.x0+(b+.5)*d.r,d.n1-(a+.5)*d.r,h,max(.8,r*d.r)))
    return out
def fences(B,bld):
    """measured hedges, fences and walls [(line, kind, height)]: height and thickness read in the height model, the kind follows from them (ESTIMATED)"""
    import pickle
    f=opendata.O+'fences.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    O=opendata.H('Overflade');T=opendata.H('Terraen');C=np.nan_to_num(O.a-T.a);r=O.r;out=[];t=shapely.STRtree(bld)
    at=lambda x,n:C[np.clip(((O.n1-n)/r).astype(int),0,C.shape[0]-1),np.clip(((x-O.x0)/r).astype(int),0,C.shape[1]-1)]
    for g,a in opendata.geo()['Hegn']:
        for l in getattr(g,'geoms',[g]):
            l=LineString(np.asarray(l.coords)[:,:2])
            if l.length<1.5 or B.intersects(l): continue
            u=np.arange(.4,l.length,.8);P=shapely.get_coordinates(shapely.line_interpolate_point(l,u));Q=shapely.get_coordinates(shapely.line_interpolate_point(l,np.minimum(u+.3,l.length)));d=Q-P;d/=np.linalg.norm(d,axis=1)[:,None]+1e-9;n=np.c_[-d[:,1],d[:,0]]
            X=np.stack([at(*(P+n*o).T) for o in np.arange(-1.6,1.7,.4)]);k=~np.isin(np.arange(len(P)),t.query(shapely.points(P),predicate='dwithin',distance=.9)[0])
            if k.sum()<1: k[:]=True
            S=np.median(X[:,k],1);h=S[2:7].max();th=(S>.5*h).sum()*.4 if h>.3 else 0
            kind=next((v for w,v in(('Lev','hedge'),('Tr','wire')) if str(a.get('hegnstype')).startswith(w)),None) or ('wire' if h<.55 else 'hedge' if th>=1.2 or h>2.3 else 'fence')
            out.append((l,kind,float(np.clip(h,.7,2.2) if h<=2.6 else 1.8) if kind!='wire' else 1.2))
    pickle.dump(out,open(f,'wb'));return out
def objects(osm):
    if not os.path.exists(opendata.O+'geo.pkl') or os.environ.get('ODM_OLD'): return osm
    import pickle
    G=opendata.geo();P=[p for o in osm if o['type']!='node' and 'building' in o['t'] for p in [poly_of(o)] if p is not None];f=opendata.O+'canopy.pkl'
    if os.path.exists(f): top=pickle.load(open(f,'rb'))
    else: top=canopy(P);pickle.dump(top,open(f,'wb'))
    top=sorted(top,key=lambda q:-q[2]);X=np.array([q[:2] for q in top]);t=cKDTree(X);keep=np.ones(len(X),bool)
    for i,q in enumerate(top): # lower tops under a wide crown belong to it
        if keep[i]:
            for j in t.query_ball_point(X[i],min(6,max(1.9,q[3]*.8))):
                if j>i: keep[j]=False
    top=[q for q,k in zip(top,keep) if k];N=[];n=0
    gt=np.array([(g.x,g.y) for g,_ in G['Trae']]);X=np.array([q[:2] for q in top]);used=set();t=cKDTree(X)
    for x,y in gt: # mapped trees: height and crown from the nearest top
        ds,j=t.query((x,y));q=top[j] if ds<4.5 and j not in used else None
        if q: used.add(j)
        N.append((x,y,q[2] if q else None,q[3] if q else None,1))
    N+=[(*q,2) for j,q in enumerate(top) if j not in used]
    B=B_BOX.buffer(4);shapely.prepare(B);N=[q for q in N if inside(q[0],q[1],1) and not B.contains(Point(q[0],q[1]))];T=cKDTree(np.array([q[:2] for q in N]));out=[]
    lamps=np.array([(g.x,g.y) for g,_ in G['Mast'] if inside(g.x,g.y,1) and not B.contains(Point(g.x,g.y))]);L=cKDTree(lamps);c=dict(tree=0,row=0,lamp=0,bar=0);KI={};F=fences(B,P);FT=shapely.STRtree([l for l,_,_ in F])
    for o in osm:
        k=o['t']
        if k.get('natural')=='tree' and 'p' in o and not B.contains(Point(o['p'])):
            e={a:k[a] for a in('genus','species','leaf_type') if a in k};ds,j=T.query(o['p'])
            if e and ds<4: KI[j]=e # the kind of tree from OpenStreetMap
            if o['id']<0 and 'pic' not in k or T.query(o['p'])[0]<4: c['tree']+=1;continue
        if k.get('natural')=='tree_row' and 'g' in o and not B.contains(Point(o['g'][0])): c['row']+=1;continue
        if k.get('highway')=='street_lamp' and 'p' in o and not B.contains(Point(o['p'])) and L.query(o['p'])[0]<(35 if o['id']<0 else 7): c['lamp']+=1;continue
        if k.get('barrier') in('hedge','fence','wall') and 'g' in o and len(o['g'])>1:
            l=LineString(o['g']);q=[F[i][0] for i in FT.query(l,predicate='dwithin',distance=2)]
            if q and not B.intersects(l) and l.intersection(unary_union([v.buffer(2) for v in q])).length>.5*l.length: c['bar']+=1;continue
        out.append(o)
    for i,(l,k,h) in enumerate(F): out.append({'id':-7*10**7-i,'type':'way','nd':[],'t':{'barrier':'hedge' if k=='hedge' else 'fence','height':f'{h:.2f}','real':'1',**({'fence_type':'chain_link'} if k=='wire' else {'fence_type':'wood'} if k=='fence' and h>1.35 else {})},'g':np.asarray(l.coords)})
    for i,(x,y,h,r,s) in enumerate(N):
        k={'natural':'tree','real':str(s),**KI.get(i,{})}
        if h: k['height']=f'{h:.1f}';k['diameter_crown']=f'{2*r:.1f}'
        out.append({'id':-9*10**7-i,'type':'node','t':k,'p':(float(x),float(y))})
    for i,(x,y) in enumerate(lamps): out.append({'id':-8*10**7-i,'type':'node','t':{'highway':'street_lamp','real':'1'},'p':(float(x),float(y))})
    LOG.update(fences=len(F),kinds=str({k:sum(q[1]==k for q in F) for k in('hedge','fence','wire')}),trees=len(N),mapped=sum(q[4]==1 for q in N),lamps=len(lamps),**{'dropped '+a:b for a,b in c.items()});return out
if __name__=='__main__':
    from common import load_osm
    import outlines,time
    a=time.time();o=outlines.apply(load_osm());b=time.time();o=objects(o);print(round(b-a),round(time.time()-b),LOG);h=[float(q['t']['height']) for q in o if q['t'].get('real') and 'height' in q['t']];r=[float(q['t']['diameter_crown']) for q in o if 'height' in q['t'] and q['t'].get('real')];print(np.percentile(h,[5,25,50,75,95]),np.percentile(r,[5,25,50,75,95]))
