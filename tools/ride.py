"""Riding lines: gateways through buildings, the class map, and way lines moved clear of walls and water."""
import bridges,heapq,collections,numpy as np,shapely
from common import *
from surfaces import W,DRIVE,width,SURF
from landmarks import CUSTOM
from scipy.ndimage import distance_transform_edt
S=2;W_,H_=(X1-X0)*S,(N1-N0)*S
CL={'asphalt':1,'asphalt2':2,'cycle':3,'slab':4,'setts':5,'cobble':6,'gravel':7,'ballast':10,'concrete':4,'wood':4,'rubber':7,'soil':16,'grass':0,'litter':32}
WANT,MIN=1.15,.5     # clearance in metres: what a line should have, and what a bicycle just gets through
SKIP=('steps','corridor')
def gateways(osm,g,inside):
    """OSM puts passages through a house on layer -1. Short ones that join two streets are at ground level: add them to the ways. Returns lines and a log."""
    nodes={n for w in g.ways if w['h'] not in SKIP for n in w['nd']};have={w['id'] for w in g.ways};out=[];log=[]
    for o in osm:
        t=o['t'];h=t.get('highway')
        if 'g' not in o or h not in W or h in SKIP or o['id'] in have or 'tunnel' not in t: continue
        l=LineString(o['g'])
        if not AREA_IN.contains(l): continue
        why='private or indoor' if t.get('indoor')=='yes' or t.get('access') in('private','no') or t.get('foot')=='no' else f'underground, {l.length:.0f} m' if l.length>24 or t.get('tunnel')=='culvert' else 'an underpass, not through a house' if not inside(l) else 'leads only into a basement' if not(o['nd'][0] in nodes and o['nd'][-1] in nodes) else None
        if why: log.append(f'not ridden: way {o["id"]} ({h}) at {l.centroid.x:.0f},{l.centroid.y:.0f}: {why}');continue
        g.ways.append({'id':o['id'],'h':h,'w':min(width(t),3.2),'l':l,'t':{k:v for k,v in t.items() if k not in('layer','tunnel')},'br':False,'nd':o['nd'],'mat':SURF.get(t.get('surface'),'asphalt'),'gate':1});out.append(l)
    if out: # paving under the gateway
        u=unary_union([l.buffer(1.6,cap_style='flat') for l in out]);add=[]
        for q in g.out:
            if q[0] in('grass','soil','litter') and q[2].intersects(u): add.append(q[2].intersection(u));q[2]=q[2].difference(u)
        if add: g.out.append(['slab',.1,unary_union(add)])
    return out,log
def openings(lines):
    """a gateway has to cut the wall on both sides, also when its line ends exactly at the wall"""
    r=[]
    for l in lines:
        c=np.array(l.coords);f=lambda v:v/max(np.linalg.norm(v),1e-6);c[0]-=f(c[1]-c[0])*.9;c[-1]+=f(c[-1]-c[-2])*.9;r.append(LineString(c))
    return r
THIN={'metal','railglass','fabric','frame','steel','leaf','bark','hedge','grass','glow','paint'}
def drawn(g,b,M):
    """where the walls of a hand-made house stand outside its outline on the map: outline and walls together, or None"""
    S_=[]
    for mat,L in M.m.items():
        if mat.split('_')[0] in THIN: continue
        for P,F,*_ in L:
            T=P[F];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);l=np.linalg.norm(n,axis=1);ok=(l>1e-6)&(np.abs(n[:,2])<.15*np.maximum(l,1e-9));T=T[ok]
            if not len(T): continue
            z=g.h(T[:,:,0].mean(1),T[:,:,1].mean(1))+1.;T=T[(T[:,:,2].min(1)<z)&(T[:,:,2].max(1)>z)];z=z[:0] if not len(T) else g.h(T[:,:,0].mean(1),T[:,:,1].mean(1))+1.
            for t,h in zip(T,z): # cut at chest height
                q=[]
                for i in range(3):
                    u,v=t[i],t[(i+1)%3]
                    if (u[2]<h)!=(v[2]<h): q.append(u[:2]+(v[:2]-u[:2])*(h-u[2])/(v[2]-u[2]))
                if len(q)==2 and math.dist(*q)>.15: S_.append(q)
    if not S_: return None
    L=shapely.linestrings(np.array(S_));d=shapely.distance(L,b.p);L=L[(d<3.5)&~shapely.covered_by(L,b.p.buffer(.3))]
    if not len(L): return None
    U=unary_union([b.p.buffer(.05),unary_union(list(L)).buffer(.2)]);U=U.union(U.buffer(1.7,join_style='mitre').buffer(-1.75,join_style='mitre'));U=unary_union([Polygon(q.exterior,[r for r in q.interiors if Polygon(r).area>12]) for q in polys(U)])
    return U if U.area-b.p.area>1 else None
def classmap(g,bd,solid=(),lines=(),walls=()):
    """0.5 m class map; 8 water, 9 building, 12 other solid things. Bits 6-7 hold the height of the paving above the terrain: 0, 1 = 0.07 m, 2 = 0.10 m. Use value & 15 for the class"""
    from PIL import Image,ImageDraw
    im=Image.new('L',(W_,H_),0);d=ImageDraw.Draw(im)
    def draw(p,v):
        for q in polys(p):
            f=lambda r:[((x-X0)*S,(N1-n)*S) for x,n in np.asarray(r.coords)[:,:2]]
            if q.interiors: # mask for holes
                a,b,c,e=q.bounds;bx=(max(0,int((a-X0)*S)-1),max(0,int((N1-e)*S)-1),min(W_,int((c-X0)*S)+2),min(H_,int((N1-b)*S)+2))
                if bx[2]<=bx[0] or bx[3]<=bx[1]: continue
                m=Image.new('L',(bx[2]-bx[0],bx[3]-bx[1]),0);md=ImageDraw.Draw(m);sh=lambda r:[(x-bx[0],y-bx[1]) for x,y in f(r)];md.polygon(sh(q.exterior),fill=255)
                for r in q.interiors: md.polygon(sh(r),fill=0)
                im.paste(v,bx,m)
            else: d.polygon(f(q.exterior),fill=v)
    for m,l,p in g.out[::-1]: draw(p,CL.get(m,0)+(0 if l<.03 else 64 if l<.085 else 128))
    a=np.array(im);lift=a&240;im=Image.fromarray(a&15);d=ImageDraw.Draw(im)
    draw(g.water.difference(g.deckU),8)
    import landmarks
    for b in bd.bs:
        if b.id in landmarks.OPEN or b.id in landmarks.SKIPB: continue
        if b.t.get('building') not in('roof','carport') and num(b.t.get('layer'),0)<1 or b.hero and b.t.get('building')!='roof': draw(b.p,9)
    for p in walls: draw(p,9)
    # the pixel grid makes walls up to 0.5 m thicker: reopen real gaps beside and between houses where a path runs, right up to the drawn wall
    a=np.array(im);B=[b.p for b in bd.bs];T=STRtree(B);im.paste(0,(0,0,W_,H_))
    for l in [w['l'] for w in g.ways if w['h'] not in SKIP]+list(lines):
        for q in polys(l.buffer(.8)):
            i=T.query(q.buffer(.5),predicate='intersects')
            if len(i): draw(q.difference(unary_union([B[k] for k in i]+[u for u in walls if u.distance(l)>.05 and u.intersects(q)])),1)
    a[(np.array(im)==1)&(a==9)]=4;im=Image.fromarray(a);d=ImageDraw.Draw(im)
    for l in bd.passages: draw(l.buffer(1.7),4)
    a=np.array(im);a[a==8]=4
    for p in [*solid,*bridges.rails_solid()]: draw(p,12)
    # hedges, fences and posts right beside a mapped path leave it open: the map's lines are less exact than a path is wide
    b=np.array(im);im.paste(0,(0,0,W_,H_))
    for w in g.ways:
        if w['h'] not in SKIP and '_lo' not in w['t']: draw((w['l'] if g.water.distance(w['l'])>1 else w['l'].difference(g.water)).buffer(.75),1)
    k=(np.array(im)==1)&((b==12)|(b==8));b[k]=a[k]
    im=Image.fromarray(b);d=ImageDraw.Draw(im);[draw(p,12) for p in bridges.wings_solid()];return Image.fromarray(np.array(im)|lift)
NB=[(a,b,(a*a+b*b)**.5/S) for a in(-1,0,1) for b in(-1,0,1) if a or b]
class Clear:
    def __init__(s,cm): s.d=distance_transform_edt(~np.isin(np.asarray(cm)&15,(8,9,12)))/S
    def ij(s,p): return int((N1-p[1])*S),int((p[0]-X0)*S)
    def xy(s,i,j): return X0+(j+.5)/S,N1-(i+.5)/S
    def at(s,p):
        i,j=s.ij(p);return s.d[i,j] if 0<=i<H_ and 0<=j<W_ else 9.
    def seg(s,a,b):
        n=max(1,int(math.dist(a,b)*3));return min(s.at((a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n)) for k in range(n+1))
    def near(s,p,r=3.5):
        """closest spot with room for a bicycle"""
        i,j=s.ij(p);R=int(r*S);best=None
        for a in range(max(0,i-R),min(H_,i+R+1)):
            for b in range(max(0,j-R),min(W_,j+R+1)):
                d=s.d[a,b];q=s.xy(a,b);e=math.dist(q,p)
                if d>=MIN and e<=r:
                    c=e+2.5*max(0,WANT-d)
                    if best is None or c<best[0]: best=(c,q)
        return best and best[1]
    def path(s,a,b,line,r):
        """cheapest way from a to b inside a corridor around the source line"""
        x0,y0,x1,y1=line.buffer(r).bounds;i0,j0=s.ij((x0,y1));i1,j1=s.ij((x1,y0));i0,j0=max(i0,0),max(j0,0);i1,j1=min(i1,H_-1),min(j1,W_-1);I,J=np.mgrid[i0:i1+1,j0:j1+1];D=shapely.distance(line,shapely.points(X0+(J+.5)/S,N1-(I+.5)/S));d=s.d[i0:i1+1,j0:j1+1]
        C=np.where((D<=r)&(d>=MIN),1+5*np.clip(WANT+.25-d,0,1)+.12*D,np.inf);f=lambda p:(min(max(s.ij(p)[0]-i0,0),C.shape[0]-1),min(max(s.ij(p)[1]-j0,0),C.shape[1]-1));A,B=f(a),f(b);C[A]=min(C[A],3);C[B]=min(C[B],3)
        G={A:0};P={};h=[(0,A)]
        while h:
            g,u=heapq.heappop(h)
            if u==B: break
            if g>G[u]: continue
            for di,dj,w in NB:
                v=(u[0]+di,u[1]+dj)
                if 0<=v[0]<C.shape[0] and 0<=v[1]<C.shape[1] and C[v]<1e9:
                    c=g+w*C[v]
                    if c<G.get(v,1e18): G[v]=c;P[v]=u;heapq.heappush(h,(c,v))
        if B not in G: return None
        q=[B]
        while q[-1]!=A: q.append(P[q[-1]])
        q=[s.xy(i+i0,j+j0) for i,j in q[::-1]];q[0],q[-1]=tuple(a),tuple(b);o=[q[0]];k=0  # straighten where there is room
        while k<len(q)-1:
            m=k+1;lim=min(s.at(q[k]),WANT)
            for n in range(len(q)-1,k,-1):
                if s.seg(q[k],q[n])>=min(WANT-.1,min(s.at(c) for c in q[k:n+1])): m=n;break
            o.append(q[m]);k=m
        return o
def lines(g,bd,cm):
    """ridden ways with their lines moved clear of obstacles. Returns ways (nd, c) and a log"""
    K1=Clear(cm);K2=bridges.clear(K1,g,cm);K=K1;use=collections.Counter(n for w in g.ways if w['h'] not in SKIP for n in set(w['nd']));mv={};out=[];log=[];new=0;nsh=0
    inb=lambda p:inside(p[0],p[1],3)
    for w in g.ways: # a kink of less than 1.5 m that turns back is a drawing slip in the map: nobody can ride it
        c=[tuple(q) for q in w['l'].coords];nd=list(w['nd']);k=1
        while len(c)>2 and k<len(c)-1:
            u,v=np.subtract(c[k],c[k-1]),np.subtract(c[k+1],c[k]);a,b=math.hypot(*u[:2]),math.hypot(*v[:2])
            if use[nd[k]]==1 and min(a,b)<1.5 and u[:2]@v[:2]<-.3*a*b: del c[k],nd[k]
            else: k+=1
        if len(c)<len(w['nd']): w['l']=LineString(c);w['nd']=nd
    for w in g.ways:
        if w['h'] in SKIP: continue
        K=K2 if '_lo' in w['t'] else K1
        for k,(n,c) in enumerate(zip(w['nd'],w['l'].coords)):
            if n not in mv and (use[n]>1 or k in(0,len(w['nd'])-1)): mv[n]=tuple(c) if not inb(c) or K.at(c)>=WANT else K.near(c) or tuple(c)
    for w in g.ways:
        if w['h'] in SKIP: continue
        K=K2 if '_lo' in w['t'] else K1
        C=[tuple(c) for c in w['l'].coords];nd=w['nd'];anc=[i for i,n in enumerate(nd) if n in mv or K.at(C[i])>=WANT or not inb(C[i])];N=[nd[anc[0]]];Q=[mv.get(nd[anc[0]],C[anc[0]])];parts=[]
        for a,b in zip(anc,anc[1:]):
            p,q=mv.get(nd[a],C[a]),mv.get(nd[b],C[b]);sub=[p,*C[a+1:b],q];m=min(K.seg(u,v) for u,v in zip(sub,sub[1:])) if inb(p) and inb(q) else 9
            if m<WANT-.15:
                src=LineString(C[a:b+1]) if C[a:b+1][0]!=C[a:b+1][-1] else LineString(sub);r=None;mr=0
                for e in(2.5,5,8): # widen the corridor only when there is no room closer to the source line
                    k=K.path(p,q,src,e);mk=min(K.seg(u,v) for u,v in zip(k,k[1:])) if k else 0
                    if mk>mr+.2: r,mr=k,mk
                    if mr>=.75: break
                if r is None:
                    if m<MIN: # really blocked: end the way here
                        c=LineString(sub).centroid;B=[x for x in (bd.bs[i] for i in bd.tree.query(LineString(sub),predicate='intersects'))];log.append(f'blocked: way {w["id"]} ({w["h"]}) at {c.x:.0f},{c.y:.0f}: '+(f'building {B[0].id}' if B else 'no room'))
                        parts.append((N,Q));N=[nd[b]];Q=[q];continue
                else:
                    if mr>m: sub=r;nsh+=1
            for c in sub[1:-1]: new+=1;N.append(('x',new));Q.append(c)
            N.append(nd[b]);Q.append(q)
        parts.append((N,Q))
        for N,Q in parts:
            if len(N)>1: out.append({**w,'nd':N,'l':LineString(Q)})
    log.append(f'riding lines: {sum(1 for w in g.ways if w["h"] not in SKIP)} ways, {sum(1 for w in g.ways if w["h"] not in SKIP for n,c in zip(w["nd"],w["l"].coords) if n in mv and math.dist(mv[n],c)>.05)} nodes moved, {nsh} stretches moved')
    return out,log
# ---------- openings in the finished building meshes ----------
def _split(poly,pl):
    """cut a convex polygon (rows of attributes, first three x,n,h) by plane a*x+b*n+c*h<=d. Returns (inside, outside)"""
    s=poly[:,:3]@pl[:3]-pl[3]
    if (s<=1e-6).all(): return poly,None
    if (s>=-1e-6).all(): return None,poly
    I,O=[],[];n=len(poly)
    for k in range(n):
        a,b,sa,sb=poly[k],poly[(k+1)%n],s[k],s[(k+1)%n]
        if sa<=0: I.append(a)
        if sa>=0: O.append(a)
        if sa*sb<0: m=a+(b-a)*(sa/(sa-sb));I.append(m);O.append(m)
    return (np.array(I) if len(I)>2 else None),(np.array(O) if len(O)>2 else None)
def gate(b,M,win,passages):
    """cut every gateway through building b out of its mesh and line it with walls and a ceiling. Returns the windows that are left"""
    ls=[l for l in passages if l.distance(b.p)<1.5]
    if not ls or b.minh>2.4: return win
    R=unary_union([l.buffer(1.62,cap_style='flat',join_style='mitre') for l in openings(ls)]);ins=R.intersection(b.p);xy=shapely.get_coordinates(ins)
    if not len(xy): return win
    z=dtm(xy[:,0],xy[:,1]);top=max(b.z+min(3.3,b.eave-.5),float(z.max())+2.15);pr=[]
    for l in ls:
        c=np.array(l.coords)
        for k,(p,q) in enumerate(zip(c,c[1:])):
            L=np.linalg.norm(q-p)
            if L<.05: continue
            d=(q-p)/L;n=np.array([-d[1],d[0]]);e0,e1=(.9 if k==0 else .3),(.9 if k==len(c)-2 else .3)
            pr.append((LineString([p-d*e0,q+d*e1]).buffer(1.62,cap_style='flat').bounds,np.array([(*n,0,n@p+1.6),(*-n,0,-(n@p)+1.6),(*d,0,d@q+e1),(*-d,0,-(d@p)+e0),(0,0,1,top)])))
    for mat in list(M.m):
        o=[]
        for ch in M.m[mat]:
            P,F,N,uv,col,u1=ch;a,c=P.min(0),P.max(0);hit=[q for bb,q in pr if a[2]<top and a[0]<bb[2] and c[0]>bb[0] and a[1]<bb[3] and c[1]>bb[1]]
            if not hit: o.append(ch);continue
            A=np.c_[P,N,uv,col,u1].astype(float);T=[A[f] for f in F];ch2=False
            for q in hit:
                nt=[]
                for t in T:
                    inn=t;out=[]
                    for pl in q:
                        inn,x=_split(inn,pl)
                        if x is not None: out.append(x)
                        if inn is None: break
                    if inn is None: nt.append(t)
                    else: nt+=out;ch2=True
                T=nt
            if not ch2: o.append(ch);continue
            V=[];G=[];n=0
            for t in T: V.append(t);G+=[(n,n+k,n+k+1) for k in range(1,len(t)-1)];n+=len(t)
            if G: V=np.concatenate(V);o.append((V[:,:3],np.array(G),V[:,3:6],V[:,6:8].astype(np.float32),V[:,8:11],V[:,11:13].astype(np.float32)))
        if o: M.m[mat]=o
        else: del M.m[mat]
    wm,col=('wood',(150,106,72)) if b.id in CUSTOM else (b.wm,tuple(v*.86 for v in b.wc));e=b.p.boundary.buffer(.015)
    for r in polys(ins) if ins.area>1.5 else []:
        for ring in [r.exterior]+list(r.interiors):
            for s in [ring.difference(e)]:
                for s in ([s] if s.geom_type=='LineString' else getattr(s,'geoms',[])):
                    c=np.array(s.coords)
                    for p,q in zip(c,c[1:]):
                        L=np.linalg.norm(q-p)
                        if L<.03: continue
                        m=(p+q)/2;d=(q-p)/L
                        if not r.contains(Point(m[0]+d[1]*.04,m[1]-d[0]*.04)): p,q=q,p
                        z0=float(dtm(*m))-.35;M.quad(wm,(*p,z0),(*q,z0),(*q,top),(*p,top),col,[(0,z0),(L,z0),(L,top),(0,top)])
        M.flat('plaster',r,top,(196,190,180),True)
    return [w for w in win if w[2]>top-.3 or not R.intersects(LineString([(w[0]-w[4]*(w[5]/2-.12),w[1]+w[3]*(w[5]/2-.12)),(w[0]+w[4]*(w[5]/2-.12),w[1]-w[3]*(w[5]/2-.12))]))]
def terraces(b,M,rides):
    """leave out balcony rails and slabs at ground level where a path runs through them"""
    u=unary_union([l.buffer(.6) for l in rides]) if len(rides) else None
    if u is None or not u.intersects(b.p.buffer(2.5)): return
    shapely.prepare(u)
    for mat in('railglass','metal','concrete'):
        if mat in M.m: M.m[mat]=[c for c in M.m[mat] if not((lambda a,d:d[2]-a[2]<1.3 and a[2]<dtm(a[0],a[1])+2.1 and u.intersects(box(a[0]-.01,a[1]-.01,d[0]+.01,d[1]+.01)))(c[0].min(0),c[0].max(0)))]
        if mat in M.m and not M.m[mat]: del M.m[mat]
