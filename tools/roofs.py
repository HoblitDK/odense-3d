"""Real roofs: shape, pitch and height of every house measured in the height model (DHM Overflade, 0.4 m).

fit(polygon) gives pieces [(polygon, planes)] with absolute heights. Each piece is the lowest of a few planes, which covers flat,
lean-to, gabled, hipped, half-hipped and mansard roofs. A profile is taken across and along the piece; where it jumps or has a
valley the piece is cut there and both halves are measured again.
"""
import numpy as np,shapely,math
from shapely.geometry import Polygon,Point,LineString
import opendata
from common import dtm
_D={}
def dsm():
    if 'd' not in _D:_D['d']=opendata.H('Overflade')
    return _D['d']
def cells(p,inset):
    d=dsm();q=p.buffer(-inset)
    if q.is_empty or q.area<1.5: q=p.buffer(-inset/2)
    if q.is_empty: return None
    x0,n0,x1,n1=q.bounds;i0,i1=int((x0-d.x0)/d.r),int((x1-d.x0)/d.r)+1;j0,j1=int((d.n1-n1)/d.r),int((d.n1-n0)/d.r)+1
    i,j=np.meshgrid(np.arange(i0,i1+1),np.arange(j0,j1+1));i=i.ravel();j=j.ravel();x=d.x0+(i+.5)*d.r;n=d.n1-(j+.5)*d.r;k=shapely.contains_xy(q,x,n)
    h=d.a[np.clip(j[k],0,d.a.shape[0]-1),np.clip(i[k],0,d.a.shape[1]-1)];f=np.isfinite(h);return np.c_[x[k],n[k],h][f]
def segments(t,h,w,K=4,pen=.05):
    """best split of a profile into at most K straight lines; returns [(t0,t1,slope,offset)]"""
    n=len(t)
    S=[np.r_[0,np.cumsum(v)] for v in(w,w*t,w*h,w*t*t,w*t*h,w*h*h)]
    i,j=np.meshgrid(np.arange(n+1),np.arange(n+1),indexing='ij');W,T,Y,TT,TY,YY=[s[j]-s[i] for s in S];D=W*TT-T*T;ok=(j-i>=2)&(D>1e-9);D=np.where(ok,D,1)
    a=np.where(ok,(W*TY-T*Y)/D,0);b=np.where(ok,(Y-a*T)/np.maximum(W,1e-9),0);C=np.where(ok,np.maximum(YY-a*TY-b*Y,0),1e9)+pen*w.sum()/max(n,1)*3
    B=[C[0].copy()];P=[np.zeros(n+1,int)]
    for k in range(1,K): M=B[-1][:,None]+C;P.append(M.argmin(0));B.append(M.min(0))
    k=int(np.argmin([x[n] for x in B]));e=n;o=[]
    while k>=0: s=P[k][e] if k else 0;o.append((s,e,a[s,e],b[s,e]));e=s;k-=1
    return o[::-1]
def profile(t,h,step=.4,q=50):
    lo,hi=t.min(),t.max();n=max(3,int((hi-lo)/step)+1);k=np.clip(((t-lo)/max(hi-lo,1e-6)*n).astype(int),0,n-1);T=[];Hh=[];W=[]
    o=np.argsort(k,kind='stable');kk=k[o];cut=np.r_[0,np.flatnonzero(np.diff(kk))+1,len(kk)]
    for a,b in zip(cut,cut[1:]):
        if b-a>=1: T.append(t[o[a:b]].mean());Hh.append(np.percentile(h[o[a:b]],q));W.append(1.)
    return np.array(T),np.array(Hh),np.array(W)
def halves(p,d,x):
    """cut p by the line d.q = x"""
    d=np.asarray(d);c=np.array(p.centroid.coords[0]);o=c+d*(x-c@d);t=np.array([-d[1],d[0]])*400
    A=p.intersection(Polygon([o-t,o+t,o+t-d*400,o-t-d*400]));B=p.intersection(Polygon([o-t,o+t,o+t+d*400,o-t+d*400]))
    return [g for q in(A,B) for g in(getattr(q,'geoms',[q])) if g.geom_type=='Polygon' and g.area>.6]
def breaks(t,sg,h):
    """where the profile is not the lowest of its lines: a jump or a valley -> position"""
    best=None
    for (i,j,a,b),(k,l,c,d) in zip(sg,sg[1:]):
        x=(t[j-1]+t[k])/2;jump=abs((a*x+b)-(c*x+d));dep=(c-a)*min(t[j-1]-t[i],t[l-1]-t[k])*.5
        s=jump if jump>.8 and min(j-i,l-k)>=3 else dep if dep>.55 and c-a>.25 else 0
        if s and (best is None or s>best[0]): best=(s,x)
    return best
def model(P,x,n): return np.min([a*x+b*n+c for a,b,c in P],0)
def flatbit(q,c):
    """a part too narrow to measure by itself: level, at the height of the nearest points"""
    m=q.centroid;k=np.argsort(np.hypot(c[:,0]-m.x,c[:,1]-m.y))[:6];return [(q,[(0.,0.,float(np.median(c[k,2])))],.1)]
def refine(P,c,it=7):
    """turn and lift the planes until they lie on the points. Dormers and chimneys stick out and count little"""
    if len(c)<12 or all(math.hypot(a,b)<.03 for a,b,_ in P): return P
    X=np.c_[c[:,:2]-c[:,:2].mean(0),np.ones(len(c))];m=c[:,:2].mean(0);h=c[:,2];Q=np.array([(a,b,d+a*m[0]+b*m[1]) for a,b,d in P])
    for k in range(it+1):
        V=X@Q.T;own=V.argmin(1);r=h-V.min(1);w=1/(1+(r/.14)**2)*np.where(r>.12,.35,1)
        ang=0;tot=0 # common direction of the slopes, modulo a right angle
        if k>=it-3:
            z=sum(n_*np.exp(4j*math.atan2(q[1],q[0])) for q,n_ in zip(Q,np.bincount(own,minlength=len(Q))) if math.hypot(*q[:2])>.12)
            if abs(z)>0: ang=np.angle(z)/4;tot=1
        N=Q.copy()
        for i in range(len(Q)):
            s=own==i
            if s.sum()<9: continue
            g=math.hypot(*Q[i,:2]);A=X[s];W=w[s]+1e-4
            if tot and g>.12:
                t=math.atan2(Q[i,1],Q[i,0]);e=ang+round((t-ang)/(math.pi/2))*math.pi/2
                if abs(t-e)<.2:
                    D=np.array([math.cos(e),math.sin(e)]);B=np.c_[A[:,:2]@D,A[:,2]];x=np.linalg.lstsq(B*W[:,None]**.5,h[s]*W**.5,rcond=None)[0];N[i]=(D[0]*x[0],D[1]*x[0],x[1]);continue
            if np.ptp(A[:,0])<.9 or np.ptp(A[:,1])<.9: continue
            x=np.linalg.lstsq(A*W[:,None]**.5,h[s]*W**.5,rcond=None)[0]
            if math.hypot(*x[:2])<2.2: N[i]=x
        Q=N
    return [(float(a),float(b),float(d-a*m[0]-b*m[1])) for a,b,d in Q]
def fit(p,obb,split,depth=0,axis=None):
    """-> [(polygon,planes,error)]"""
    c=cells(p,.6 if p.area>30 else .4)
    if c is None or len(c)<8: return None
    o=obb(p)
    if not o: return None
    if depth==0 and o[5]<.86 and p.area>30:
        ps=split(p.simplify(.25))
        if len(ps)>1:
            # wings at the same flat height stay one piece
            med=np.median(c[:,2])
            if np.percentile(np.abs(c[:,2]-med),85)<.22: return [(p,[(0,0,float(med))],float(np.percentile(np.abs(c[:,2]-med),60)))]
            R=[fit(q,obb,split,1) or flatbit(q,c) for q in ps];return [r for q in R for r in q]
    best=None
    for u in((o[1],o[2]) if axis is None else (axis,)):
        u=np.asarray(u,float);v=np.array([-u[1],u[0]]);s,t=c[:,:2]@u,c[:,:2]@v;h=c[:,2];L=np.ptp(s);mid=np.abs(s-(s.max()+s.min())/2)<max(L*.3,.9)
        T,Hh,W=profile(t[mid],h[mid])
        if len(T)<3: continue
        sg=segments(T,Hh,W);P=[(v[0]*a,v[1]*a,b) for _,_,a,b in sg];br=breaks(T,sg,Hh)
        S,Hs,Ws=profile(s,h-0*s,.4,88);sl=segments(S,Hs,Ws,4);b2=breaks(S,sl,Hs);top=np.percentile(h,92);E=[]
        for (i,j,a,b),sgn in((sl[0],1),(sl[-1],-1)):
            if a*sgn>.28 and len(sl)>1: E.append((u[0]*a,u[1]*a,b))
        Q=P+E;e0=np.abs(model(P,c[:,0],c[:,1])-h);e1=np.abs(model(Q,c[:,0],c[:,1])-h)
        if E and np.mean(np.minimum(e1,1))<np.mean(np.minimum(e0,1))-.01: P,er=Q,e1
        else: er=e0
        N=refine(P,c);e2=np.abs(model(N,c[:,0],c[:,1])-h)
        if np.median(e2)+.3*np.mean(np.minimum(e2,1))<np.median(er)+.3*np.mean(np.minimum(er,1)): P,er=N,e2
        r=(float(np.mean(np.minimum(er,1.2))),P,er,u,v,br,b2)
        if best is None or r[0]<best[0]-.015: best=r
    if not best: return None
    sc,P,er,u,v,br,b2=best;score=lambda e:np.median(e)+.3*np.mean(np.minimum(e,1))
    if np.median(er)>.05 and len(c)>40: # try plain saddle roofs of several pitches as a start; dormers can mislead the profile
        cur=score(er);h=c[:,2]
        for w in((v,u) if o[3]<1.6*o[4] else (v,)):
            t=c[:,:2]@w;lo,W=t.min(),np.ptp(t);H=np.percentile(h,93)
            for f in(.35,.5,.65):
                for a,b in((.45,.45),(.95,.95),(.4,.95),(.95,.4)):
                    m=lo+W*f;N=refine([(w[0]*a,w[1]*a,H-a*m),(-w[0]*b,-w[1]*b,H+b*m)],c,5);e=np.abs(model(N,c[:,0],c[:,1])-h);q=score(e)
                    if q<cur-.008: cur=q;P,er=N,e;u,v=(u,v) if w is v else (v,u)
        sc=float(np.mean(np.minimum(er,1.2)))
    if depth<5 and p.area>24 and sc>.09 and (br or b2):
        for b,d in sorted([(b,d) for b,d in((br,v),(b2,u)) if b],key=lambda q:-q[0][0]):
            hs=halves(p,d,b[1])
            if len(hs)<2 or min(g.area for g in hs)<5: continue
            R=[fit(g,obb,split,depth+1,u if d is u else None) for g in hs]
            if all(R):
                R=[r for q in R for r in q];n=sum(r[2]*r[0].area for r in R)/p.area
                if n<sc*.72: return R
    if len(P)>1: # a near-vertical line along an edge is the wall seen by the laser, not the roof
        W=model(P,c[:,0],c[:,1]);P=[q for q in P if math.hypot(*q[:2])<1.7 or (W>=q[0]*c[:,0]+q[1]*c[:,1]+q[2]-1e-6).mean()>.16] or P[:1]
    k=[i for i in range(len(P)) if (model(P,c[:,0],c[:,1])>=P[i][0]*c[:,0]+P[i][1]*c[:,1]+P[i][2]-1e-6).mean()>.015] or [0];P=[P[i] for i in k]
    if all(math.hypot(a,b)<.055 for a,b,_ in P): P=[(0.,0.,float(np.median(c[:,2])))]
    return [(p,[tuple(map(float,q)) for q in P],sc)]
def clean(R):
    """a rough part (a tree over the roof, a mast, a bird) takes over the planes of the smooth part it touches most"""
    if not R or len(R)<2: return R
    A=sum(r[0].area for r in R);med=np.median([eave(r[0],r[1]) for r in R]);bad=[r[2]>.33 and r[0].area<.5*A or eave(r[0],r[1])>med+45 for r in R]
    if all(bad) or sum(r[0].area for r,b in zip(R,bad) if not b)<.3*A: return R
    o=[]
    for r,b in zip(R,bad):
        if b:
            c=[(r[0].buffer(.1).intersection(q[0]).area,k) for k,(q,w) in enumerate(zip(R,bad)) if not w];v,k=max(c)
            if v>.05:
                P=R[k][1];e=eave(*R[k][:2]);r=(r[0],P if eave(r[0],P)>e-1 else [(0.,0.,e)],.3)
        o.append(r)
    return o
# ---------- results are kept on disk: measuring every house takes minutes ----------
CACHE=opendata.O+'roofs.pkl'
def key(p): c=p.centroid;return (round(c.x,1),round(c.y,1),round(p.area,1),len(p.exterior.coords),len(p.interiors))
def _one(p):
    from buildings import obb,split
    try: return clean(fit(p,obb,split))
    except Exception as e: return None
def pre(P):
    """measure all polygons that are not known yet, several at once"""
    import pickle,os,multiprocessing as mp
    if 'c' not in _D: _D['c']=pickle.load(open(CACHE,'rb')) if os.path.exists(CACHE) else {}
    C=_D['c'];T={key(p):p for p in P if key(p) not in C}
    if not T: return
    if len(T)>150 and mp.current_process().name=='MainProcess':
        with mp.Pool(int(os.environ.get('ODM_JOBS','5'))) as pool: R=pool.map(_one,list(T.values()),chunksize=40)
    else: R=[_one(p) for p in T.values()]
    C.update(zip(T,R))
    if mp.current_process().name=='MainProcess': pickle.dump(C,open(CACHE+'.new','wb'));os.replace(CACHE+'.new',CACHE)
def eave(p,P):
    q=np.array(p.exterior.coords);h=model(P,q[:,0],q[:,1]);return float(np.percentile(h,12))
def low(b):
    """measured eave height over the ground, 0 when unknown"""
    R=_D.get('c',{}).get(key(b.p))
    if not R: return 0.
    q=np.array(b.p.exterior.coords);return min(eave(p,P) for p,P,_ in R)-float(np.percentile(dtm(q[:,0],q[:,1]),25))
def groups(p):
    """a house with parts of clearly different eave height -> [(polygon)] one for each height, each with its own measured roof"""
    from shapely.ops import unary_union
    k=key(p);R=_D['c'].get(k)
    if not R or len(R)<2 or p.area<40: return [p]
    e=[eave(q,P) for q,P,_ in R];up=list(range(len(R)))
    def f(i):
        while up[i]!=i: i=up[i]
        return i
    for i in range(len(R)):
        for j in range(i):
            if abs(e[i]-e[j])<1.3 and R[i][0].buffer(.05).intersection(R[j][0]).area>.05: up[f(i)]=f(j)
    G={}
    for i in range(len(R)): G.setdefault(f(i),[]).append(i)
    if len(G)<2: return [p]
    o=[]
    for g in G.values():
        u=unary_union([R[i][0].buffer(.015,join_style='mitre') for i in g]).buffer(-.015,join_style='mitre').simplify(.02)
        if u.geom_type!='Polygon' or u.area<7: return [p] # slivers: keep the house in one piece
        u=shapely.geometry.polygon.orient(u,1);o.append((u,[R[i] for i in g]))
    for u,r in o: _D['c'][key(u)]=r
    return [u for u,_ in sorted(o,key=lambda q:-q[0].area)]
def order(P):
    """the two slopes that face each other first, as the rules for ridges and dormers expect"""
    b=None
    for i in range(len(P)):
        for j in range(i):
            u,v=np.array(P[i][:2]),np.array(P[j][:2]);a,c=np.linalg.norm(u),np.linalg.norm(v)
            if min(a,c)>.15 and u@v<-.9*a*c and (b is None or min(a,c)*(1 if max(a,c)<1.35 else .3)>b[0]): b=(min(a,c)*(1 if max(a,c)<1.35 else .3),j,i)
    return ([P[b[1]],P[b[2]]]+[p for k,p in enumerate(P) if k not in b[1:]],True) if b else (P,False)
def steep(P): return max(math.hypot(a,b) for a,b,_ in P)
def lifted(R,z,ring):
    """planes that dive under the eave of a real house (fitted to a bush, a lean-to or the yard beside it) are turned about their top edge, so that every wall keeps at least door height"""
    H=[]
    for p,P,_ in R:
        q=np.array(shapely.segmentize(p.exterior,.6).coords);on=shapely.distance(ring,shapely.points(q))<.15;H+=list(model(P,q[on][:,0],q[on][:,1])-z)
    if not H or min(H)>1.95: return R
    lim=max(2.15,.6*float(np.percentile(H,25)));o=[]
    for p,P,e in R:
        q=np.array(shapely.segmentize(p.exterior,.4).coords);i=p.representative_point();q=np.vstack([q,[i.x,i.y]]);V=np.array([a*q[:,0]+w*q[:,1]+c for a,w,c in P]);m=V.argmin(0);N=[]
        for k,(a,w,c) in enumerate(P):
            h=V[k][m==k]-z
            if not len(h) or h.min()>=lim-.2: N.append((a,w,c));continue
            t=float(h.max())
            if t<lim+.25: N.append((0.,0.,z+max(lim,float(np.median(h)))));continue
            f=(t-lim)/(t-float(h.min()));N.append((a*f,w*f,(t+z)*(1-f)+c*f))
        o.append((p,N,e))
    return o
def boxed(R):
    """a large roof that is level nearly everywhere ends at a wall, not in a slope: the steep planes along its edge come from measurements that mix roof and ground"""
    o=[]
    for p,P,e in R:
        if p.area>150 and len(P)>1:
            x0,y0,x1,y1=p.bounds;st=max(.7,math.sqrt(p.area)/40);X,Y=np.meshgrid(np.arange(x0,x1,st),np.arange(y0,y1,st));m=shapely.contains_xy(p,X.ravel(),Y.ravel());x,y=X.ravel()[m],Y.ravel()[m]
            if len(x)>30:
                k=np.array([a*x+w*y+c for a,w,c in P]).argmin(0);lv=[i for i,(a,w,_) in enumerate(P) if math.hypot(a,w)<.14];n=sum((k==i).sum() for i in lv)
                if lv and n>.6*len(x):
                    global BOX;BOX+=1;P=[P[i] for i in lv]
        o.append((p,P,e))
    return o
BOX=0
def apply(b,obb,split):
    """measured roof on a building: pieces relative to the eave, eave height, kind. False when the height model does not fit"""
    k=key(b.p)
    if k not in _D.get('c',{}): pre([b.p])
    R=_D['c'][k]
    if not R: return False
    A=sum(r[0].area for r in R);D=[]
    for p,P,_ in R:
        c=cells(p,.5)
        if c is not None and len(c): D.append(np.abs(model(P,c[:,0],c[:,1])-c[:,2]))
    err=float(np.median(np.concatenate(D))) if D else 9 # half of the points: trees, dormers and chimneys may stick out
    if err>.45 or A<.9*b.p.area: return False
    xy=np.array(b.p.exterior.coords);z=b.z;lo=[]
    R=boxed(R)
    if b.p.area>45 and b.style!='shed' and b.t.get('building') not in('garage','garages','carport','shed','roof','greenhouse'): R=lifted(R,z,b.p.exterior)
    if b.p.area>45 and max(steep(P) for _,P,_ in R)>1.85: return False # steeper than 61 degrees: the fit followed a wall or a tree, the rules make a better roof
    for p,P,_ in R:
        q=np.array(p.exterior.coords);h=model(P,q[:,0],q[:,1]);on=np.array([b.p.exterior.distance(Point(w))<.15 for w in q]);lo+=list(h[on] if on.any() else h)
    E=float(np.percentile(lo,4))
    if E-z<1.9 or E-z>75: 
        if max(lo)-z<1.5 or E-z>75: return False # nothing stands here in the height model
        E=max(E,z+1.5) if b.p.area<45 else z+1.9
    if b.style=='shed' and E-z>6: # no shed is that high
        if b.p.area<28: return False # a tree over a small shed
        b.style=getattr(getattr(b,'main',None),'style','func');b.style='func' if b.style=='shed' else b.style;b.fh=2.9;b.g=2.9;b.L=1;b.ty=None # a stair tower or wing of the house beside it
    s=[steep(P) for _,P,_ in R];O=[order([(a,bb,c-E) for a,bb,c in P]) for _,P,_ in R];b.meas=[(p,o[0]) for (p,_,_),o in zip(R,O)];b.merr=err;old=b.eave;b.eave=E-z
    if b.style!='shed' and b.p.area>50 and b.eave<2.45 and b.t.get('building') not in('garage','garages','carport','shed','roof','greenhouse','stable','barn','farm_auxiliary'): b.eave=min(2.45,b.eave+.55) # the height model has the edge of the overhang, and the wall stands further in: doors and windows need the real height
    tops=[float(model(P,*[np.array([v]) for v in p.representative_point().coords[0]])[0]) for p,P in b.meas];flat=max(s)<.06 and max(tops)-min(tops)<.5
    if flat: b.eave+=float(np.mean(tops));b.meas=[(b.p,[(0,0,0)])]
    hip=any(o[1] and sum(1 for q in o[0][2:] if math.hypot(*q[:2])>.25 and abs(q[0]*o[0][0][0]+q[1]*o[0][0][1])<.4*math.hypot(*q[:2])*math.hypot(*o[0][0][:2])) for o in O)
    b.rs='flat' if flat else 'hipped' if hip else 'gabled' if any(o[1] for o in O) else 'multi';b.pitch=math.atan(max(s));b.rise=None;b.span=8
    if flat and b.rm in('tile','slate'): b.rm='felt';b.rc=(96,96,98)
    elif not flat and b.rm=='felt' and max(s)>.3: b.rm='tile' if b.style in('old','timber','b1900','func') else 'slate';b.rc=(168,92,68) if b.rm=='tile' else (104,106,110)
    # floors follow the measured height
    if b.style!='shed' and not getattr(b,'sacral',False):
        off=old-b.g-b.fh*(b.L-1);n=b.L;f=(b.eave-off)/n;ref=b.fh;big=getattr(b,'ty',None) in('industry','hall','market')
        known=(getattr(b,'fact',None) or {}).get('floors')
        if not known or not 1.95<f<5.2:
            if b.eave>40: return True
            while f>ref*1.38 and not(big and n==1 and b.eave<8): n+=1;f=(b.eave-off)/n
            while n>1 and f<max(2.25,ref*.74): n-=1;f=(b.eave-off)/n
        b.L=n;b.fh=b.g=max(1.9,f)
    return True
