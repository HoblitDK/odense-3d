"""Real road edges: for every street the distance to the measured edge on both sides, every 2 m (GeoDanmark Vejkant)."""
import os,sys,numpy as np,shapely
from shapely import STRtree
from shapely.geometry import LineString,Polygon,Point
from shapely.ops import unary_union
import opendata
_E=None
def edges():
    """segments (x0,n0,x1,n1) of road edges and of path edges, with a search tree"""
    global _E
    if _E is None:
        R={'road':[],'path':[]}
        for g,a in opendata.geo()['Vejkant']:
            t=str(a.get('type'));k='road' if t.startswith('K') or t.startswith('Intern') else 'path'
            for l in getattr(g,'geoms',[g]):
                c=np.asarray(l.coords)[:,:2];R[k]+=[np.r_[p,q] for p,q in zip(c,c[1:])]
        _E={k:(np.array(v),STRtree(shapely.linestrings(np.array(v).reshape(-1,2,2)))) for k,v in R.items()}
    return _E
def smooth(v,ok,s):
    """fill what was not seen from the neighbours and take out spikes"""
    if ok.sum()<2: return None
    i=np.arange(len(v));m=np.median(v[ok]);ok=ok&(np.abs(v-m)<np.maximum(1.3,.45*m))
    if ok.mean()<.35: return None
    v=np.interp(i,i[ok],v[ok]);p=np.pad(v,2,'edge');return np.median(np.stack([p[k:k+len(v)] for k in range(5)]),0)
def strip(l,w,kind,far=9.,cut=(0,0)):
    """(polygon, mean width, centre line) of a way between its measured edges, or None"""
    S,t=edges()[kind];L=l.length
    if L<5: return None
    n=max(3,int(L/2)+1);u=np.linspace(0,L,n);P=shapely.get_coordinates(shapely.line_interpolate_point(l,u));A=shapely.get_coordinates(shapely.line_interpolate_point(l,np.clip(u-1,0,L)));B=shapely.get_coordinates(shapely.line_interpolate_point(l,np.clip(u+1,0,L)))
    d=B-A;d/=np.linalg.norm(d,axis=1)[:,None]+1e-9;N=np.c_[-d[:,1],d[:,0]];R=[]
    for sg in(1,-1):
        v=np.full(n,np.nan)
        ray=shapely.linestrings(np.stack([P-N*sg*.0,P+N*sg*far],1));i,j=t.query(ray,predicate='intersects')
        for a,b in zip(i,j):
            x0,y0,x1,y1=S[b];e=np.array([x1-x0,y1-y0]);e/=np.linalg.norm(e)+1e-9
            if abs(e@d[a])<.8: continue # an edge that crosses the street belongs to a side street
            q=np.array([x0,y0])-P[a];r=N[a]*sg;cr=r[0]*e[1]-r[1]*e[0];k=(q[0]*e[1]-q[1]*e[0])/cr if abs(cr)>1e-6 else np.nan
            if k>.5 and not k>=v[a]: v[a]=k
        ok=~np.isnan(v);f=smooth(np.nan_to_num(v),ok,sg)
        if f is None: return None
        R.append(f)
    for k in(0,1): # the measured edge lies behind a cycle track: the kerb is in front of it
        if cut[k] and np.median(R[0]+R[1])>w+cut[k]*.7: R[k]=np.maximum(R[k]-cut[k],1.2)
    W=R[0]+R[1]
    if not (.5*w<np.median(W)<2.1*w+1) or np.median(W)<(2.4 if kind=='road' else 1.1): return None
    a,b=P+N*R[0][:,None],P-N*R[1][:,None];q=[Polygon([a[k],a[k+1],b[k+1],b[k]]) for k in range(n-1)];q=[x if x.is_valid else x.convex_hull for x in q]
    mid=LineString((a+b)/2);return unary_union(q).buffer(.02),float(np.median(W)),mid
def on(): return os.path.exists(opendata.O+'geo.pkl') and not os.environ.get('ODM_OLD')
if __name__=='__main__':
    from common import *;import surfaces,time,collections
    t0=time.time();osm=load_osm();C=collections.defaultdict(list);miss=collections.Counter()
    for o in osm:
        t=o['t']
        if 'g' not in o or t.get('highway') not in surfaces.W or not LineString(o['g']).intersects(AREA): continue
        h=t['highway'];k='road' if h in surfaces.DRIVE else 'path';w=surfaces.width(t);r=strip(LineString(o['g']),w,k)
        if r: C[h].append((r[1],w))
        else: miss[h]+=1
    for h,v in C.items(): v=np.array(v);print(h,len(v),'miss',miss[h],'real',np.percentile(v[:,0],[10,50,90]).round(1),'was',np.median(v[:,1]),'diff',np.median(np.abs(v[:,0]-v[:,1])).round(2))
    print(round(time.time()-t0))
