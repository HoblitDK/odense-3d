"""Walls as they are in the slanted aerial photos (2025, 10 cm): colour, windows and doors of every wall, as numbers.
No picture is copied into the map. walls.py x0 n0 x1 n1 [sheet.jpg]: measure the houses in a box -> data/raw/oblique/walls.pkl
"""
import os,sys,json,pickle,math,warnings,numpy as np
from scipy import ndimage as nd
from common import ROOT,dtm
import oblique,rectify
warnings.filterwarnings('ignore')
OFF=np.array([587000.,6139800.]);FILE=os.environ.get('ODM_WALLS') or oblique.OUT+'/walls.pkl';STEP=.06
_C=None;_I={};_S=None
def cams():
    global _C
    if _C is None:
        F=json.load(open(oblique.OUT+'/items_2025.json'));T=json.load(open(ROOT+'/data/oblique_cal.json'));G=json.load(open(oblique.OUT+'/ties.json')) if os.path.exists(oblique.OUT+'/ties.json') else {}
        _C=[rectify.Cam(f) for f in F if f['properties']['direction']!='nadir' and f['id'] in T]
        for c in _C: c.ties=G.get(c.id,0)
        _C=[c for c in _C if os.path.exists(f'{oblique.OUT}/2025/{c.id}.tif')]
    return _C
def read(c,x0,y0,x1,y1):
    import rasterio
    from rasterio.windows import Window
    if c.id not in _I:
        if len(_I)>40: _I.pop(next(iter(_I))).close()
        _I[c.id]=rasterio.open(f'{oblique.OUT}/2025/{c.id}.tif')
    return np.moveaxis(_I[c.id].read([1,2,3],window=Window(x0,y0,x1-x0,y1-y0)),0,2).astype(np.float32)
def hidden(P,C):
    """which of the points (k,3 local) are behind something in the height model, seen from camera C"""
    import roofs
    d=roofs.dsm();v=C-P;v/=np.linalg.norm(v[:,:2],axis=1)[:,None];o=np.zeros(len(P),bool)
    for t in np.r_[np.arange(.9,8,.5),np.arange(8,46,1.1)]:
        q=P+v*t;h=d.at(q[:,0],q[:,1]);o|=np.nan_to_num(h)>q[:,2]+.35
    return o
def look(a,b,z0,z1,n=3):
    """straightened picture of a wall a->b (outside to the right of a->b), metres local: [(image, weight, camera, sun)]"""
    L=float(np.linalg.norm(np.subtract(b,a)));P=rectify.wall_grid(np.add(a,OFF),np.add(b,OFF),z0,z1,STEP);m=P.reshape(-1,3).mean(0);d=np.subtract(b,a)/L;o=np.array([d[1],-d[0],0]);R=[]
    for c in cams():
        v=c.C-m;r=np.linalg.norm(v);q=float(v@o/r)
        if q<.3 or not c.sees(P[[0,0,-1,-1],[0,-1,0,-1]],40).all(): continue
        x,y,z=c.project(m);e=math.hypot(x/c.size[0]-.5,y/c.size[1]-.5);R.append((q*2400/z*(1-.35*e)*(1 if c.ties>=8 else .75 if c.ties>=4 else .3),c,q))
    R.sort(key=lambda r:-r[0]);O=[]
    g=P[::10,::8];G=g.reshape(-1,3)-np.r_[OFF,0]
    for s,c,q in R[:6]:
        h=hidden(G+o*.25,c.C-np.r_[OFF,0]).reshape(g.shape[:2]);f=1-h.mean()
        if f<.45: continue
        x,y,_=c.project(P);x0,y0=int(x.min())-2,int(y.min())-2;I=read(c,x0,y0,int(x.max())+4,int(y.max())+4);J=rectify.sample(I,x-x0,y-y0);H=np.kron(h,np.ones((10,8),bool))[:P.shape[0],:P.shape[1]]
        O.append((J,H,s*f,c,o))
    O.sort(key=lambda r:-r[2]);return O[:n]
def join(O):
    """one picture out of several: the best one, others shifted onto it, hidden parts filled from the others"""
    I,H,s,c,o=O[0];M=[np.where(H[...,None],np.nan,I)];g=I.mean(2);g=g-nd.gaussian_filter(g,12)
    for J,K,t,_,_ in O[1:]:
        h=J.mean(2);h=h-nd.gaussian_filter(h,12);F=np.fft.ifft2(np.fft.fft2(g)*np.fft.fft2(h).conj()).real;j,i=F.shape;R=12;w=np.full((2*R+1,2*R+1),-1e9)
        for a in range(-R,R+1):
            for b in range(-R,R+1): w[a+R,b+R]=F[a%j,b%i]
        a,b=np.unravel_index(w.argmax(),w.shape);a-=R;b-=R;J=np.roll(J,(a,b),(0,1));J=J*(np.nanmean(M[0],(0,1))/np.maximum(J.mean((0,1)),1));M.append(np.where(np.roll(K,(a,b),(0,1))[...,None],np.nan,J))
    with warnings.catch_warnings():
        warnings.simplefilter('ignore');A=np.nanmean(np.stack(M[:2]),0) if len(M)>1 else M[0];A=np.where(np.isnan(A),np.nanmean(np.stack(M),0),A)
    return A
def openings(A,eave):
    """colour of the wall and the openings in it [(middle, z0, width, height, how sure)], metres from the left end and above the ground. None when not readable"""
    h,w=A.shape[:2];k=~np.isnan(A[...,0]);B=np.nan_to_num(A);z=(h-np.arange(h)-.5)*STEP;band=(z>.05)&(z<eave-.1);use=k&band[:,None];cover=float(k.mean())
    if use.sum()<250: return None,None,0
    core=k&((z>.4)&(z<eave-.25))[:,None];V=B[core if core.sum()>250 else use];l=V.mean(1);med=np.median(V[(l>np.percentile(l,35))],0)
    for _ in range(4): D=np.linalg.norm(V-med,axis=1);med=np.median(V[D<=np.percentile(D,45)],0)
    # the light changes down the wall (shadow of the houses opposite): follow the wall slowly from row to row
    L=B.mean(2);ref=max(med.mean(),8);rw=np.array([np.percentile(L[y][k[y]],58) if k[y].sum()>8 else ref for y in range(h)]);rw=nd.gaussian_filter1d(nd.median_filter(rw,min(61,2*(h//2)-1),mode='nearest'),3);g=np.clip(ref/np.maximum(rw,6),.5,2.8);G=nd.gaussian_filter(B*g[:,None,None],(.9,.9,0))
    S=np.linalg.norm(G-med,axis=2)/ref;v=S[core] if core.sum()>250 else S[use];lo=np.percentile(v,30);hi=np.percentile(v,96)
    if hi<.075: return med,[],cover
    S=nd.grey_opening(nd.grey_closing(S,(7,7)),(4,4)) # glazing bars and frames belong to the window
    v=S[core] if core.sum()>250 else S[use];lo=np.percentile(v,25);t=float(np.clip(.42*np.percentile(v,90),max(.045,1.35*lo),.17))
    a=_find(S,t,use,h,w)
    # second way: upright edges (window sides and bars). Shadow lines, plinths and light that changes down the wall have none
    X=nd.gaussian_filter(B,(1.3,.7,0));E=np.abs(X[:,2:]-X[:,:-2]).max(2)/np.maximum(nd.gaussian_filter(L,4)[:,1:-1],25);E=np.pad(E,((0,0),(1,1)));bad=nd.binary_dilation(~k,np.ones((5,5)));E[bad]=0
    E=nd.grey_opening(nd.grey_closing(E,(5,9)),(4,5));v=E[use];te=float(np.clip(.45*np.percentile(v,88),max(.035,1.5*np.percentile(v,25)),.2));e=_find(E,te,use,h,w)
    D=np.linalg.norm(G-med,axis=2);D[~use]=np.nan # gaps between dark windows have upright edges too: the find must differ more from the wall than what is beside it
    def real(q):
        p,y,W,H,v=q;i=np.nanmean(D[y:y+H,p:p+W]);o=np.r_[D[y:y+H,max(0,p-5):max(0,p-1)].ravel(),D[y:y+H,p+W+1:p+W+5].ravel()];return not np.isfinite(o).any() or i>1.12*np.nanmean(o)
    eo=[q for q in e[0] if real(q)];eo=eo if len(eo)>.7*len(e[0]) else [];la=_like(a[0])
    O,I=(eo,e[1]) if la<2.2 and _like(eo)>1.15*la+.5 or la<4 and _like(eo)>1.8*la else a
    if O and np.median([L[y+1:y+H-1,p+1:p+W-1].mean()/ref*np.median(g[y:y+H]) for p,y,W,H,v in O])>1.04 and np.median([L[y+1:y+H-1,p+1:p+W-1].std()/max(L[y:y+H,p:p+W].mean(),1) for p,y,W,H,v in O])<.1: return med,[[0,9,.1,.1,0]],cover # light and even: wall between wide dark windows, not windows
    O=_more(O,nd.gaussian_filter(L,.7),use,I)
    return _finish(O,I,h,w,med,cover)
def _more(O,Y,use,I):
    """windows of a house are alike: the mean picture of those found is laid over the whole wall, also the part in shade"""
    from scipy.signal import fftconvolve as fc
    g={}
    for q in O: g.setdefault((q[1],q[3]),[]).append(q)
    ok=[q for (y,H),v in g.items() if len(v)>1 and .8<H*STEP<2.4 for q in v if .5<q[2]*STEP<2.2]
    if len(ok)<3: return O
    a=int(np.median([q[2] for q in ok]));b=int(np.median([q[3] for q in ok]));ok=[q for q in ok if abs(q[2]-a)<.3*a and abs(q[3]-b)<.3*b];m=4;h,w=Y.shape;T=[]
    for q in ok:
        x=q[0]+(q[2]-a)//2;y=q[1]+(q[3]-b)//2
        if y-m<0 or x-m<0 or y+b+m>h or x+a+m>w: continue
        t=Y[y-m:y+b+m,x-m:x+a+m];t=t-t.mean();T.append(t/max(t.std(),1e-3))
    if len(T)<2: return O
    M=np.mean(T,0)
    def near(t): # slide each one onto the mean so that the shared picture is sharp
        return max(((np.roll(t,(i,j),(0,1))*M).mean(),i,j) for i in range(-3,4) for j in range(-3,4))[1:]
    T=[np.roll(t,near(t),(0,1)) for t in T];M=np.mean(T,0)
    if M.std()<.45: return O # they are not alike
    M=(M-M.mean())/M.std();n=M.size;o=np.ones(M.shape)
    if M.shape[0]>=h or M.shape[1]>=w: return O
    s1=fc(Y,o,'valid');s2=fc(Y*Y,o,'valid');sd=np.sqrt(np.maximum(s2/n-(s1/n)**2,1e-3));r=fc(Y,M[::-1,::-1],'valid')/n/sd;u=fc(use.astype(float),o,'valid')/n;r[(u<.8)|(sd<.025*np.maximum(s1/n,20))]=-1
    self=[max(r[max(0,q[1]-m-5):q[1]-m+6,max(0,q[0]-m-6):q[0]-m+7].max(initial=-1),-1) for q in ok];bar=max(.5,min(.72,.78*float(np.median(self))))
    F=[];r=r.copy()
    while len(F)<250:
        i,j=np.unravel_index(r.argmax(),r.shape);v=float(r[i,j])
        if v<bar: break
        F.append((j+m,i+m,a,b,v));r[max(0,i-int(b*1.15)):i+int(b*1.15)+1,max(0,j-int(a*1.05)):j+int(a*1.05)+1]=-1
    if len(F)<max(3,.6*len(ok)): return O
    # rows: middle value of their height; lone finds that fit neither a row nor a column go
    F.sort(key=lambda q:q[1]);R=[]
    for q in F:
        if R and q[1]-np.median([k[1] for k in R[-1]])<.45/STEP: R[-1].append(q)
        else: R.append([q])
    cols=[q[0] for q in F];G=[]
    for v in R:
        y=int(np.median([q[1] for q in v]))
        for q in v:
            if len(v)>1 or sum(abs(c-q[0])<5 for c in cols)>1: G.append((q[0],y,a,b,q[4]))
    hit=lambda q,o:max(0,min(q[0]+q[2],o[0]+o[2])-max(q[0],o[0]))*max(0,min(q[1]+q[3],o[1]+o[3])-max(q[1],o[1]))/min(q[2]*q[3],o[2]*o[3])
    return G+[q for q in O if all(hit(q,k)<.2 for k in G)]
def _like(O):
    """how much finds look like a house front: several alike in a row"""
    g={}
    for p,y,W,H,v in O: g.setdefault((y,H),[]).append((p,W,v))
    n=0
    for (y,H),q in g.items():
        W=np.array([x[1] for x in q])*STEP
        if len(q)>1 and .8<H*STEP<2.3: n+=sum(min(1,x[2]*1.6) for x in q if abs(x[1]*STEP-np.median(W))<.3*np.median(W) and .5<x[1]*STEP<2.4)
        n-=.5*(W>2.6).sum()
    return n
def _find(S,t,use,h,w):
    F=np.clip((S-t)/t,-1,1.3);F[~use]=-.25;I=np.zeros((h+1,w));I[1:]=np.cumsum(F,0);O=[];free=np.ones((h,w),bool);mg=4
    def segs(y0,y1,r):
        on=np.r_[0,(r>0).astype(int),0];a=np.flatnonzero(np.diff(on)==1);b=np.flatnonzero(np.diff(on)==-1);o=[];edge=np.minimum(((I[y0]-I[max(0,y0-mg)])/mg),0)*0+np.maximum((I[y0]-I[max(0,y0-mg)])/max(1,y0-max(0,y0-mg)),0)+np.maximum((I[min(h,y1+mg)]-I[y1])/max(1,min(h,y1+mg)-y1),0)
        for p,q in zip(a,b):
            W=(q-p)*STEP
            if W<.42 or W>4.2 or not free[y0:y1,p:q].all(): continue
            v=r[p:q].mean()
            if v<.22: continue
            parts=[(p,q)]
            if W>1.5: # several windows that run together come apart at a higher bar
                for u in(.25,.45,.65,.85):
                    k2=np.r_[0,(r[p:q]>u).astype(int),0];a2=np.flatnonzero(np.diff(k2)==1);b2=np.flatnonzero(np.diff(k2)==-1);c2=[(p+i,p+j) for i,j in zip(a2,b2) if (j-i)*STEP>.38]
                    if len(c2)>1: parts=[(i-1,j+1) for i,j in c2];break
            for i,j in parts: o.append((i,j,r[i:j].mean(),float((r[i:j].sum()-.9*edge[i:j].sum()-4/len(parts))*(y1-y0))))
        return [x for x in o if x[3]>0]
    q=3 if h>130 else 2;ys=range(2,h-9,q);C=[(y,y+d) for y in ys for d in range(11,40,q) if y+d<h-1]
    if not C: return O,I
    Y=np.array(C);RR=nd.gaussian_filter1d((I[Y[:,1]]-I[Y[:,0]])/(Y[:,1]-Y[:,0])[:,None],1.2,axis=1);top=np.maximum(RR,0).sum(1)*(Y[:,1]-Y[:,0])*1.36;order=np.argsort(-top);memo={}
    for turn in range(9): # the best row of windows first, then the next
        b=None
        for c in order:
            if top[c]<max(70,b[0] if b else 0): break # cannot beat the best one
            y0,y1=C[c];o=memo.get(c)
            if o is None: o=memo[c]=segs(y0,y1,RR[c])
            sc=sum(x[3] for x in o)*(1+.06*min(len(o),6))
            if o and (b is None or sc>b[0]): b=(sc,y0,y1,o)
        if b is None or b[0]<70: break
        _,y0,y1,o=b
        for p,q,v,_ in o: O.append((p,y0,q-p,y1-y0,min(1,v)));free[max(0,y0-3):y1+3,max(0,p-3):q+3]=False
        memo={c:v for c,v in memo.items() if C[c][0]>=y1+3 or C[c][1]<=y0-3}
    return O,I
def _finish(O,I,h,w,med,cover):
    lim=h-int(.95/STEP)
    for i,(p,y,W,H,v) in enumerate(O): # a tall find is a door only when it is different from the wall right down to the step
        if y+H>h-int(.5/STEP) and H*STEP>1.5 and lim-y>10:
            a,b_=h-int(.75/STEP),h-int(.25/STEP)
            if (I[b_,p:p+W]-I[a,p:p+W]).sum()/(W*(b_-a))<.3: O[i]=(p,y,W,lim-y,v)
    dr=[i for i,q in enumerate(O) if q[1]+q[3]>h-int(.5/STEP) and q[3]*STEP>1.5]
    if len(dr)>2: # a row of doors is a row of windows over a dark base: keep the surest
        f=lambda i:(I[h-int(.2/STEP),O[i][0]:O[i][0]+O[i][2]]-I[h-int(.8/STEP),O[i][0]:O[i][0]+O[i][2]]).mean()
        for i in sorted(dr,key=f)[:-1]: p,y,W,H,v=O[i];O[i]=(p,y,W,max(9,lim-y),v)
    base={}
    for p,y,W,H,v in O: base.setdefault((y,H),[]).append((p,W))
    if base:
        (y,H),v=max(base.items(),key=lambda k:len(k[1]))
        if len(v)>2 and H*STEP<2:
            for _ in range(5):
                bst=None
                for y2 in range(2,h-H-1):
                    if any(abs(y2-k[0])*STEP<2.1 for k in base): continue
                    a=[(I[y2+H,p:p+W]-I[y2,p:p+W]).sum()/(W*H) for p,W in v];m=float(np.median(a))
                    if m>.0 and (bst is None or m>bst[0]): bst=(m,y2,a)
                if bst is None: break
                n=[q for q,a in zip(v,bst[2]) if a>-.25];base[(bst[1],H)]=n;O+=[(p,bst[1],W,H,.35) for p,W in n]
    rw={}
    for p,y,W,H,v in O: rw.setdefault((y,H),[]).append((p,W))
    rw={k:v for k,v in rw.items() if len(v)>1};cols=[(p+W/2,W) for v in rw.values() for p,W in v]
    for (y,H),v in rw.items(): # a window that is found in the other floors and is faint here
        W=float(np.median([q[1] for q in v]));sp=np.diff(sorted(q[0]+q[1]/2 for q in v));cand=[c for c,w_ in cols if abs(w_-W)<.5*W];own=len(cand)
        if len(sp)>1: m=np.median(sp);x=sorted(q[0]+q[1]/2 for q in v);cand+=[a+(b-a)*i/round((b-a)/m) for a,b in zip(x,x[1:]) for i in range(1,int(round((b-a)/m))) if round((b-a)/m)>1]
        for ci,c in enumerate(cand):
            best=max(((I[y+H,max(0,int(c-W/2)+j):int(c+W/2)+j].sum()-I[y,max(0,int(c-W/2)+j):int(c+W/2)+j].sum())/(W*H),j) for j in range(-6,7));p=int(c-W/2)+best[1]
            if best[0]>(-.3 if ci<own else .02) and p>1 and p+W<w-1 and all(p+W<q[0]+1 or q[0]+q[1]<p+1 for q in v): v.append((p,W));O.append((p,y,W,H,.3+max(0,best[0])))
    # never two on the same spot: the one that lines up with most others stays
    al=lambda q:sum(abs(q[1]-k[1])<3 and abs(q[3]-k[3])<4 for k in O)+sum(abs(q[0]+q[2]/2-k[0]-k[2]/2)<4 for k in O)
    K=[]
    for q in sorted(O,key=lambda q:-al(q)-q[4]):
        if all(max(0,min(q[0]+q[2],k[0]+k[2])-max(q[0],k[0]))*max(0,min(q[1]+q[3],k[1]+k[3])-max(q[1],k[1]))<.15*min(q[2]*q[3],k[2]*k[3]) for k in K): K.append(q)
    O=K
    return med,[[round((x+a/2)*STEP,2),round((h-y-b)*STEP,2),round(a*STEP,2),round(b*STEP,2),round(float(v),2)] for x,y,a,b,v in O],cover
def measure(b,edges):
    """{wall key: record} for house b"""
    O={}
    for a,c,top in edges:
        L=float(np.linalg.norm(c-a))
        if L<2.2: continue
        V=look(a,c,b.z,b.z+top+.1)
        if not V: continue
        A=join(V);m,R,cv=openings(A,top)
        if m is None: continue
        O[key(a,c)]=dict(col=[round(float(v),1) for v in m],sun=sunny(V[0][4]),open=R,cover=round(cv,2),n=len(V),L=round(L,2),top=round(top,2));O[key(a,c)]['_A']=A
    return O
def _some(L):
    class H: pass
    o={}
    for z,e in L:
        b=H();b.z=z
        for k,r in measure(b,e).items(): r.pop('_A');o[k]=r
    return o
def sunny(o): return bool(o[0]*math.sin(math.radians(165))+o[1]*math.cos(math.radians(165))>.12) # 21 March, 11-12 o'clock
def key(a,c): return tuple(round(float(v),1) for v in(*a,*c))
def edges(bd,b):
    import buildings
    c=np.array(b.p.exterior.coords);c=c if b.p.exterior.is_ccw else c[::-1];o=[]
    for a,e in zip(c,c[1:]):
        for p,q in bd.runs(b,a,e):
            L=np.linalg.norm(q-p)
            if L<2.2: continue
            d=(q-p)/L;n=np.array([d[1],-d[0]])
            if bd.neighbour(b,(p+q)/2+n*.35): continue
            up=buildings.lift(b,buildings.roof_pieces(b,None),p,q) if b.rs!='flat' and getattr(b,'meas',None) else 0;o.append((p,q,b.eave+(up if up>=1.3 else 0)))
    return o
_D=None
def data():
    global _D
    if _D is None:
        _D=pickle.load(open(FILE,'rb')) if os.path.exists(FILE) and not os.environ.get('ODM_OLD') else {}
        # a wall that faces the sun can still lie in the shadow of a tree or a neighbour: dark and bluish light in the photo
        for r in _D.values():
            c=r['col']
            if r['sun'] and sum(c)<380 and c[0]<.9*c[2]: r['sun']=False;r['cast']=True
    return _D
def tidy(r):
    """measured openings -> rows of equal windows [(z0, h, [(middle, width, door)])]. None: not sure enough, the rules decide; []: surely a blank wall"""
    L,T=r['L'],r['top'];O=[o for o in r['open'] if .4<o[2]<4.3 and .5<o[3]<3.3 and o[1]>-.15 and not(o[1]<.5 and o[3]<1.55) and o[0]>.3 and o[0]<L-.3];edge=lambda o:o[0]-o[2]/2<.12 or o[0]+o[2]/2>L-.12
    mid=[o for o in O if not edge(o)];O=mid+[o for o in O if edge(o) and sum(abs(o[1]-q[1])<.25 and abs(o[2]-q[2])<.35*q[2] for q in mid)>1]
    O+=[[o[0],o[1],o[2]-.15,o[3],o[4]] for o in r['open'] if o not in O and o[1]<.5 and 1.6<o[3]<2.8 and .8<o[2]<1.7 and .4<o[0]<L-.4]
    door=[o for o in O if o[1]<.5 and .75<o[2]<2.9 and o[3]>=1.55];win=[o for o in O if o not in door]
    if not win and not door: return [] if r['cover']>.85 and not r['open'] and (r['sun'] or L<3.5) else None
    if r['cover']<.6: return None
    rows=[]
    for o in sorted(win,key=lambda o:-o[4]*o[2]):
        m=o[1]+o[3]/2
        for q in rows:
            if abs(q[0]-m)<.75: q[1].append(o);break
        else: rows.append([m,[o]])
    R=[]
    for m,q in rows:
        w=float(np.median([o[2] for o in q]));h=float(np.median([o[3] for o in q]));z=float(np.median([o[1] for o in q]));q=[o for o in q if .5*w<o[2]<2.2*w]
        if len(q)<2 and L>6 and len(win)<3: continue
        if r['sun'] and sum(r['col'])>600: z-=.1;h+=.2;w+=.12;q=[[o[0],o[1],o[2]+.12] for o in q]
        R.append((z,h,sorted((o[0],w if abs(o[2]-w)<.4*w else o[2],0) for o in q)))
    n=sum(len(q[2]) for q in R)
    if n<(1 if L<5 or door else 2): return None
    if L>9 and n*3.9<L*max(1,len(R)*.6) and not r['sun']: return None
    if R and not r['sun']:
        big=max(R,key=lambda q:len(q[2]));g=np.diff([o[0] for o in big[2]])
        if len(big[2])<3 and L>5.5 or any(h<.75 or o[1]>3 for z,h,q in R for o in q) or len(g)>1 and g.max()>3.4*np.median(g): return None
    if len(door)>2: return None
    R.sort();D=sorted((o[0],min(o[2],1.9),1) for o in door)
    if D:
        if R and R[0][0]<2.1: R[0]=(R[0][0],R[0][1],sorted([w for w in R[0][2] if all(abs(w[0]-d[0])>(w[1]+d[1])/2+.05 for d in D)]+D))
        else: R.insert(0,(.9,1.3,D))
    return R
SH=(2.05,1.98,1.72) # a wall in shade against the same wall in the sun; set again by ratio()
def paint(r):
    """colour of the wall material out of the photo"""
    c=np.array(r['col'],float)
    if not r['sun']: c=np.minimum(c*SH,246)
    c=(c-(14,20,26))/(255-np.array((14,20,26)));m=c.mean();c=m+(c-m)*1.12;return tuple(int(max(26,min(238,v*236))) for v in c)
def dress(b,ks):
    """colour, floors and openings of a house from its measured walls"""
    D=data();R={k:D[k] for k in ks if k in D}
    if not R: return
    b.wrec={k:tidy(r) for k,r in R.items()};f=getattr(b,'fact',None) or {};g=sorted((r for r in R.values() if r['cover']>.6),key=lambda r:-(r['sun']*3+1)*r['L'])
    if g and f.get('wc') and g[0]['sun'] and b.wm=='plaster': # street pictures give the tone, the aerial photo the real strength
        c=paint(g[0]);b.wc=tuple(int(.5*v+.5*w) for v,w in zip(b.wc,c));b.seenwall=True
    if g and not f.get('wc') and not b.t.get('building:colour') and b.style!='gartner':
        t=sum(r['L'] for r in g if r['sun']==g[0]['sun']);c=tuple(int(sum(paint(r)[i]*r['L'] for r in g if r['sun']==g[0]['sun'])/t) for i in range(3));l=sum(c)/3;red=c[0]/max(c[2],1)
        if b.wm in('brick','plaster') and not f.get('wall'):
            if l>188 or l>150 and red<1.3: b.wm='plaster'
            elif red>1.5 and l<165: b.wm='brick'
        b.wc=c;b.seenwall=True
    Z=sorted(z+h/2 for k,q in b.wrec.items() if q and R[k]['top']<b.eave+.6 for z,h,w in q if sum(1 for o in w if not o[2])>1);B=[]
    for z in Z:
        if B and z-B[-1][-1]<1.1: B[-1].append(z)
        else: B.append([z])
    m=[float(np.median(q)) for q in B if q]
    if m and m[0]<2.9 and b.style!='gartner' and len(m)<9:
        n=len(m);d=np.diff(m)
        if n==1 or (d>2.1).all() and (d<4.6).all():
            if b.eave-m[-1]>2.9: return # a floor above that was not read
            b.L=n;b.g=b.eave if n==1 else (m[0]+m[1])/2+.15;b.fh=b.eave-b.g if n==2 else float(np.median(d[1:])) if n>2 else b.eave
def rows(b,a,c): return (getattr(b,'wrec',None) or {}).get(key(a,c))
if __name__=='__main__':
    import build,time
    from shapely.geometry import box
    x0,n0,x1,n1=map(float,sys.argv[1:5]);osm,g,bd=build.setup();t=time.time();D=pickle.load(open(FILE,'rb')) if os.path.exists(FILE) else {};S=[];n=0;B=[b for b in bd.bs if box(x0,n0,x1,n1).contains(b.p.centroid) and b.eave>2 and b.p.area>20]
    D={k:v for k,v in D.items()}
    jobs=int(os.environ.get('ODM_JOBS',1));ds=sorted(((b,edges(bd,b)) for b in B),key=lambda q:(q[0].p.centroid.x//150,q[0].p.centroid.y))
    if jobs>1 and len(B)>60:
        from multiprocessing import Pool
        class H: pass
        L=[(b.z,[(a,c,t) for a,c,t in e]) for b,e in ds];L=[L[i:i+25] for i in range(0,len(L),25)]
        if os.environ.get('ODM_ON'): L=[q for q in L if not all(D.get(key(a,c),{}).get('v')==2 for z,e in q for a,c,t in e)] # go on after a stop
        with Pool(jobs,maxtasksperchild=6) as P: # new workers now and then, so that the photo memory is given back
            for i,q in enumerate(P.imap_unordered(_some,L)):
                [r.__setitem__('v',2) for r in q.values()];D.update(q);n+=len(q)
                if i%20==19: print(i+1,'of',len(L),round(time.time()-t),'s',flush=True);pickle.dump(D,open(FILE,'wb'))
    else:
        for b,e in ds:
            for k,r in measure(b,e).items():
                A=r.pop('_A');D[k]=r;n+=1
                if len(sys.argv)>5: S.append((A,r))
    pickle.dump(D,open(FILE,'wb'));print(len(B),'houses',n,'walls',round(time.time()-t,1),'s')
    if S:
        from PIL import Image,ImageDraw
        W,H=1900,1900;o=Image.new('RGB',(W,H));d=ImageDraw.Draw(o);x=y=rh=0;Z=2
        for A,r in S:
            i=Image.fromarray(np.nan_to_num(A).clip(0,255).astype(np.uint8));i=i.resize((i.width*Z,i.height*Z))
            if x+i.width>W: x=0;y+=rh+14;rh=0
            if y+i.height>H: break
            o.paste(i,(x,y));d.rectangle((x,y+i.height,x+i.width,y+i.height+8),fill=tuple(int(v) for v in r['col']))
            for c,zb,w,h,f in r['open']: s=Z/STEP;d.rectangle((x+(c-w/2)*s,y+i.height-(zb+h)*s,x+(c+w/2)*s,y+i.height-zb*s),outline=(255,0,0))
            s=Z/STEP
            for z,h,q in tidy(r) or []:
                for c,w,dr in q: d.rectangle((x+(c-w/2)*s,y+i.height-((0 if dr else z)+(2.1 if dr else h))*s,x+(c+w/2)*s,y+i.height-(0 if dr else z)*s),outline=(0,160,255) if dr else (0,255,60),width=2)
            x+=i.width+8;rh=max(rh,i.height)
        o.save(sys.argv[5])
