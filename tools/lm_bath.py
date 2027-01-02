"""Odense Havnebad: the harbour bath, shaped like a ship. White row of 13 gabled bathing huts, glazed sauna with a white beam, red and white striped tower
(one walks in through it), one pool with a shallow end, round concrete seat, ring sign on a pole, bench all along the railing, rusty sheet piling.
Plan from OpenStreetMap; places and heights measured in the slanted aerial photos and the straight-down photo of 2025/2026 (Klimadatastyrelsen, CC BY 4.0), to about 0.2 m.
Looks compared with pictures on visitodense.com (only looked at). ESTIMATED: depth of the basin, inside of the sauna and the tower passage, door leaves, lifeguard chair, lettering.
Local frame: s along the huts from the north end, t from the quay side across the deck, h above the deck."""
import math,numpy as np,shapely
from common import *
from landmarks import bx,beam
from meshio import Mesh
DECK=2.0;Z=DECK+.1                       # height of the ground model and of the drawn deck, metres DVR90
BATH,GW,GE,HUTS,TOWER=487162563,1126484698,1126484700,1126484701,1126484702
# three pale yellow boxes on the steps of the square: corners of the roof measured in four slanted photos (the map's outlines lie 1.2 m too far west). n, e, s, w
YEL={463627466:((555.21,1176.01),(559.02,1169.56),(554.39,1166.78),(550.58,1173.23)),463627467:((571.49,1147.89),(575.2,1141.42),(570.66,1138.75),(566.89,1145.15)),463627468:((587.62,1119.68),(591.45,1113.15),(586.83,1110.38),(583.,1116.83))}
SKIP={HUTS,TOWER,*YEL}                   # all drawn here
V=lambda *a:np.array(a,float)
O=V(513.0,1166.4);D=V(.501,-.8655);D/=np.linalg.norm(D);E=V(-D[1],D[0])
def P(s,t): return O+D*s+E*t
def rect(s0,s1,t0,t1): return Polygon([P(s0,t0),P(s1,t0),P(s1,t1),P(s0,t1)])
WHITE=(236,236,231);RED=(160,40,54);IRON=(44,46,50);RUST=(112,66,48);SEAT=(206,202,190);CONC=(176,175,170)
POOL=rect(17.1,50.6,6.5,18.9);TC=V(533.82,1172.4);HS,HT=(0.,50.5),(.25,3.3)   # pool, middle of the tower, huts
def outline():
    """the mapped outline with rounded ends: the map has one point every five metres"""
    Q=[(516.4,1181.4),(521.2,1183.5),(527.8,1183.1),(532.4,1179.9),(535.1,1175.2),(559.2,1131.8),(559.4,1124.1),(555.8,1119.3),(549.8,1117.5),(542.4,1119.2),(537.8,1123.1),(513.0,1166.4),(511.8,1172.9),(513.3,1178.0)]
    Q=[V(*q) for q in Q];n=len(Q);U=[];o=[]
    for i in range(n):
        a,b=Q[i]-Q[i-1],Q[(i+1)%n]-Q[i];la,lb=np.linalg.norm(a),np.linalg.norm(b)
        u=a/la if la>20 else b/lb if lb>20 else a/la*lb+b/lb*la;U.append(u/np.linalg.norm(u))
    for i in range(n):
        p,q,u,v=Q[i],Q[(i+1)%n],U[i],U[(i+1)%n];L=np.linalg.norm(q-p);k=1 if L>20 else 5
        for j in range(k): t=j/k;o.append(p*(2*t**3-3*t*t+1)+u*L*(t**3-2*t*t+t)+q*(3*t*t-2*t**3)+v*L*(t**3-t*t))
    return shapely.geometry.polygon.orient(Polygon(o).buffer(0),1)
_g={}
def gang(i):
    """the two gangways over the water"""
    if not _g:
        for o in load_osm():
            if o['id'] in(GW,GE): _g[o['id']]=poly_of(o)
    return _g[i]
def full():
    """everything that ships have to stay clear of"""
    return unary_union([outline().buffer(.4),gang(GW),gang(GE)])
# ---------- ground ----------
def level():
    """one flat deck. Called from lm_harbour.terrain after the quays have been levelled"""
    import common
    p=outline().buffer(.6);a,b,c,d=map(int,p.bounds);X,N=np.meshgrid(np.arange(a-1,c+2),np.arange(b-1,d+2));m=shapely.contains_xy(p,X,N);S=common._H[b-1-GN:d+2-GN,a-1-GX:c+2-GX];S[m]=DECK
def terrain():
    """gangways become bridges with water below, and the pool a hole in the deck"""
    import surfaces,bridges;G=surfaces.Ground
    if hasattr(G,'_bath'): return
    G._bath=b=G.build;dk=bridges.decks;geo=G.deckgeo
    def decks():
        r=dk()
        for i in(GW,GE):
            p=gang(i)
            if p.intersects(AREA): q=np.array(p.centroid.coords[0]);w=E if i==GE else -E;v=np.array(p.exterior.coords)@w;q0,q1=q-w*(q@w-v.min()+1),q+w*(v.max()-q@w+1);r.append({'p':p,'d':w,'s0':v.min(),'s1':v.max(),'h0':float(dtm(*q0)[()] if np.ndim(dtm(*q0))==0 else dtm(*q0)[0]),'h1':float(np.ravel(dtm(*q1))[0]),'bath':1})
        return r
    def build(g):
        c=np.array(gang(GE).buffer(.03,join_style='mitre').exterior.coords);g.osm=[*g.osm,{'type':'way','id':-GE,'t':{'natural':'water'},'g':c,'nd':[('b',i) for i in range(len(c)-1)]+[('b',0)]}]
        b(g)
        if POOL.intersects(AREA): g.out=[[m,l,p.difference(POOL) if p.intersects(POOL) else p] for m,l,p in g.out]
    def deckgeo(g,*a,**k): # these two have rails of their own
        q=g.decks;g.decks=[d for d in q if 'bath' not in d]
        try: geo(g,*a,**k)
        finally: g.decks=q
    bridges.decks=decks;G.build=build;G.deckgeo=deckgeo
QUAY=Polygon([(538.,1181.),(558.6,1145.2),(568.5,1150.8),(549.5,1183.9)])
def surf(osm):
    # the quay east of the bath has a timber floor up to the steps of the square
    return [('wood',unary_union([gang(GW),gang(GE),QUAY])),('concrete',unary_union([poly_of(o) for o in osm if o['id']==BATH] or [Polygon()]))]
# ---------- helpers ----------
def face(M,mat,Q,col,out):
    Q=np.asarray(Q,float);n=np.cross(Q[1]-Q[0],Q[2]-Q[0])
    if n@np.asarray(out,float)<0: Q=Q[::-1]
    u=Q[1]-Q[0];u=u/max(np.linalg.norm(u),1e-9);n=np.cross(u,Q[2]-Q[0]);v=np.cross(n/max(np.linalg.norm(n),1e-9),u);M.add(mat,Q,[(0,i,i+1) for i in range(1,len(Q)-1)],np.c_[(Q-Q[0])@u,(Q-Q[0])@v],col)
def box_(M,mat,s0,s1,t0,t1,h0,h1,col,bottom=False): bx(M,mat,P((s0+s1)/2,(t0+t1)/2),D,E,s1-s0,t1-t0,Z+h0,Z+h1,col,bottom)
def tube(M,mat,p,r,h0,h1,col,n=12,r1=None,cap=True):
    r1=r if r1 is None else r1;t=np.arange(n+1)/n*2*math.pi;d=np.c_[np.cos(t),np.sin(t)];A=np.r_[np.c_[p+d*r,np.full(n+1,Z+h0)],np.c_[p+d*r1,np.full(n+1,Z+h1)]]
    M.add(mat,A,[f for i in range(n) for f in((i,i+1,n+2+i),(i,n+2+i,n+1+i))],np.r_[np.c_[t*r,t*0],np.c_[t*r,t*0+h1-h0]],col,np.tile(np.c_[d,np.zeros(n+1)],(2,1)))
    if cap and r1>.01: M.add(mat,A[n+1:2*n+1],[(0,i,i+1) for i in range(1,n-1)],A[n+1:2*n+1,:2],col)
def disc(M,mat,c,u,out,r,col,n=14,r0=0):
    """round plate (or ring from r0) standing on a wall: c middle (x,n,h), u along the wall"""
    t=np.arange(n)/n*2*math.pi;f=lambda q:[(*(V(*c[:2])+u*math.cos(a)*q),c[2]+math.sin(a)*q) for a in t]
    if not r0: face(M,mat,f(r),col,(*out,0));return
    a,b=f(r),f(r0)
    for i in range(n): j=(i+1)%n;face(M,mat,[a[i],a[j],b[j],b[i]],col,(*out,0))
def fence(M,a,b,n,h=1.2,step=1.6,z=None):
    """railing with dark posts and wire mesh between a top and a bottom bar"""
    L=np.linalg.norm(b-a)
    if L<.1: return
    z=Z if z is None else z;u=(b-a)/L;k=max(1,round(L/step))
    for g,w in((h,.055),(.16,.035)): beam(M,'metal',(*a,z+g),(*b,z+g),w,IRON)
    M.quad('railglass',(*a,z+.16),(*b,z+.16),(*b,z+h),(*a,z+h),(74,78,82))
    for i in range(k): q=a+(b-a)*i/k;bx(M,'metal',q,u,n,.06,.06,z-.1,z+h+.03,IRON)
# ---------- parts ----------
def hull(C,F,N):
    """rusty sheet piling with a red-brown capping beam, grey barnacles at the water"""
    from lm_harbour import ZW
    o=outline();F.flat('concrete',o.difference(poly_of([q for q in load_osm() if q['id']==BATH][0]).buffer(.01)).buffer(0) if 0 else Polygon(o.buffer(.3).exterior,[o.buffer(-.25).exterior]),Z+.012,(150,92,70))
    l=LineString(o.buffer(.12).exterior.coords);n=int(l.length/1.2);R=np.random.default_rng(5)
    q=[V(*l.interpolate(i/n,True).coords[0]) for i in range(n+1)]
    for a,b in zip(q,q[1:]):
        L=np.linalg.norm(b-a);d=(b-a)/L;w=V(d[1],-d[0])
        if w@((a+b)/2-V(536,1151))<0: w=-w
        c=tuple(v*R.uniform(.82,1.08) for v in (70,48,42))
        face(F,'concrete',[(*a,ZW-.5),(*b,ZW-.5),(*b,Z-.3),(*a,Z-.3)],c,(*w,0));face(F,'concrete',[(*(a+w*.2),Z-.42),(*(b+w*.2),Z-.42),(*(b+w*.2),Z+.012),(*(a+w*.2),Z+.012)],RUST,(*w,0));face(N,'concrete',[(*(a+w*.2),Z-.42),(*(b+w*.2),Z-.42),(*b,Z-.42),(*a,Z-.42)],(54,36,30),(0,0,-1));face(F,'lit',[(*(a+w*.215),Z-.05),(*(b+w*.215),Z-.05),(*(b+w*.215),Z+.005),(*(a+w*.215),Z+.005)],(226,206,176),(*w,0))
        x=[a,a+d*L*.12+w*.3,a+d*L*.5+w*.3,a+d*L*.62,b]
        for k,(u,v) in enumerate(zip(x,x[1:])):
            e=v-u;m=V(e[1],-e[0]);m=m if m@w>0 else -m;f=.8 if k==3 else 1
            face(N,'concrete',[(*u,ZW-.4),(*v,ZW-.4),(*v,Z-.42),(*u,Z-.42)],tuple(t*f for t in c),(*m,0))
            e_=m/np.linalg.norm(m)*.012;h=ZW+.42+R.uniform(-.12,.12);face(N,'concrete',[(*(u+e_),ZW-.1),(*(v+e_),ZW-.1),(*(v+e_),h),(*(u+e_),h)],(122,116,104),(*m,0))
def rim(C,N,F):
    """bench and railing along the edge, open at the huts, the tower and the gangways"""
    o=outline();gap=unary_union([rect(-.3,51.,-3,4),Polygon([TC+D*x*4.3+E*y*2.9 for x,y in((-1,-1),(1,-1),(1,1),(-1,1))])])
    for off,kind in((.1,'rail'),(.62,'seat')):
        for g in [o.buffer(-off).exterior.difference(gap)]:
            for s in ([g] if g.geom_type=='LineString' else shapely.line_merge(g).geoms if hasattr(shapely.line_merge(g),'geoms') else [shapely.line_merge(g)]):
                n=max(1,round(s.length/1.6));q=[V(*s.interpolate(i/n,True).coords[0]) for i in range(n+1)]
                for a,b in zip(q,q[1:]):
                    L=np.linalg.norm(b-a)
                    if L<.1: continue
                    d=(b-a)/L;w=V(d[1],-d[0]);m=(a+b)/2
                    if w@(m-V(536,1151))<0: w=-w
                    if kind=='rail': fence(N,a,b,w,1.2,1.6);continue
                    bx(F,'wood',m,d,w,L+.06,.46,Z+.4,Z+.46,SEAT,True);bx(N,'concrete',a+d*.1,d,w,.14,.36,Z,Z+.4,(150,150,146));face(N,'wood',[(*(a+w*.24),Z+.06),(*(b+w*.24),Z+.06),(*(b+w*.24),Z+.4),(*(a+w*.24),Z+.4)],(120,116,108),(*-w,0))
                if kind=='rail': bx(N,'metal',q[-1],D,E,.06,.06,Z-.1,Z+1.23,IRON);C.P.solid.append(s.buffer(.22))
                else: C.P.solid.append(s.buffer(.2))
def pool(C,F,N):
    """tiled basin: shallow north end, a slope, deep part with two lines; water 8 cm below the white edge. Depths ESTIMATED"""
    s0,s1,t0,t1=17.1,50.6,6.5,18.9;B=[(s0,-.95,(128,204,216)),(23.,-1.1,(128,204,216)),(23.01,-1.1,(44,128,164)),(26.2,-1.9,(44,128,164)),(26.21,-1.9,(70,150,184)),(49.5,-1.9,(70,150,184)),(49.51,-1.2,(112,184,204)),(s1,-1.2,(112,184,204))]
    for (a,h,c),(b,k,_) in zip(B,B[1:]):
        Q=lambda s,t,z:(*P(s,t),Z+z);face(F,'poollit',[Q(a,t0,h),Q(b,t0,k),Q(b,t1,k),Q(a,t1,h)],c,(0,0,1) if b-a>.1 else (*-D,.01))
        for t,g in((t0,1),(t1,-1)): face(F,'poollit',[Q(a,t,h),Q(b,t,k),Q(b,t,.04),Q(a,t,.04)],tuple(v*.93 for v in c),(*(E*g),0))
    for s,h,g,c in((s0,-.95,1,(140,206,216)),(s1,-1.2,-1,(120,188,206))): face(F,'poollit',[(*P(s,t0),Z+h),(*P(s,t1),Z+h),(*P(s,t1),Z+.04),(*P(s,t0),Z+.04)],c,(*(D*g),0))
    face(F,'railglass',[(*P(s,t),Z-.08) for s,t in((s0,t0),(s1,t0),(s1,t1),(s0,t1))],(96,176,204),(0,0,1))
    for t in(8.9,16.3): face(N,'frame',[(*P(s,t+o),Z-1.88) for s,o in((26.6,-.07),(49.,-.07),(49.,.07),(26.6,.07))],(206,228,232),(0,0,1))
    w=.42
    for a,b,c,d in((s0-w,s1+w,t0-w,t0),(s0-w,s1+w,t1,t1+w),(s0-w,s0,t0,t1),(s1,s1+w,t0,t1)): box_(F,'frame',a,b,c,d,-.05,.05,(228,230,226))
    for a,b,c,d in((s0-.72,s1+.72,t0-.72,t0-w),(s0-.72,s1+.72,t1+w,t1+.72),(s0-.72,s0-w,t0-w,t1+w),(s1+w,s1+.72,t0-w,t1+w)): box_(F,'metal',a,b,c,d,-.05,.018,(74,76,78)) # grating of the overflow channel
    for k in range(13): x=s0+(s1-s0)*(k+.5)/13;[box_(N,'metal',x-.05,x+.05,t-.06,t+.06,.05,.054,(60,62,64)) for t in(t0-w/2,t1+w/2)]
    for k in range(int((s1-23.4)/.45)): x=23.4+k*.45;box_(N,'frame',x,x+.3,12.65,12.75,-.13,-.03,RED if k%4<2 else (240,240,238))   # lane rope
    beam(N,'metal',(*P(23.2,12.7),Z-.085),(*P(s1,12.7),Z-.085),.02,(220,220,220))
    for s in(33.,35.): # two bent water spouts on the east side
        A=[(*P(s,t1+.62),Z),(*P(s,t1+.62),Z+1.35),(*P(s,t1+.45),Z+1.72),(*P(s,t1+.1),Z+1.86),(*P(s,t1-.3),Z+1.72),(*P(s,t1-.5),Z+1.5)]
        for a,b in zip(A,A[1:]): beam(N,'metal',a,b,.09,(200,204,206))
        C.P.solid.append(Point(P(s,t1+.62)).buffer(.12))
    C.P.solid.append(POOL.buffer(.2))
    for s,t,u in((38.3,t1,E),(18.2,t1,E),(49.6,t0,-E),(30.,t0,-E)): # bent grab rails and steps into the water
        for o in(-.3,.3):
            q=P(s+o,t);A=[(*(q-u*.18),Z-1.1),(*(q-u*.18),Z+.55),(*(q+u*.05),Z+.82),(*(q+u*.42),Z+.72),(*(q+u*.6),Z)]
            for a,b in zip(A,A[1:]): beam(N,'metal',a,b,.045,(196,200,202))
        for h in(-.15,-.42,-.69): beam(N,'metal',(*(P(s-.3,t)-u*.18),Z+h),(*(P(s+.3,t)-u*.18),Z+h),.06,(196,200,202))
def huts(C,F,N):
    """13 gables side by side, white boards, seamed metal roofs; the ridges run across the row"""
    (s0,s1),(t0,t1)=HS,HT;w=(s1-s0)/13;ev,rg=2.45,3.95;Q=lambda s,t,h:(*P(s,t),Z+h);C.P.solid.append(rect(s0,s1,t0,t1))
    for i in range(13):
        a,b,m=s0+i*w,s0+(i+1)*w,s0+(i+.5)*w
        for t,g in((t0,-1),(t1,1)): face(F,'frame',[Q(a,t,-.1),Q(b,t,-.1),Q(b,t,ev),Q(m,t,rg),Q(a,t,ev)],WHITE,(*(E*g),0))
        for p,g in((a,-1),(b,1)):
            face(F,'frame',[Q(p,t0-.06,ev+.02),Q(p,t1+.06,ev+.02),Q(m,t1+.06,rg+.04),Q(m,t0-.06,rg+.04)],(232,233,231),(*(D*g),1))
            for k in(1,2,3,4): f=k/5;x=p+(m-p)*f;h=ev+(rg-ev)*f+.045;beam(N,'frame',Q(x,t0-.05,h),Q(x,t1+.05,h),.035,(198,200,200))
        for t,g in((t0,-1),(t1,1)): # boards: fine shadow joints
            for k in range(1,13): x=a+w*k/13;h=ev+(rg-ev)*(1-abs(x-m)/(w/2));face(N,'frame',[Q(x-.012,t+g*.008,0),Q(x+.012,t+g*.008,0),Q(x+.012,t+g*.008,h-.02),Q(x-.012,t+g*.008,h-.02)],(196,198,196),(*(E*g),0))
            for x0,x1 in((a,m),(b,m)): beam(N,'metal',Q(x0,t+g*.05,ev+.01),Q(x1,t+g*.05,rg+.03),.07,(214,216,214))
        if i: beam(N,'metal',Q(a,t0+.1,ev-.02),Q(a,t0-.75,ev-.08),.07,IRON) # water spouts on the quay side
        if 6<=i<12: box_(N,'metal',b-.07,b+.07,t0-.03,t0,0,ev-.75,(66,68,72));box_(N,'metal',a+.1,b,t0-.025,t0,ev-.8,ev-.75,(120,122,124))
    for s,g,i in((s0,-1,0),(s1,1,12)): face(F,'frame',[Q(s,t0,-.1),Q(s,t1,-.1),Q(s,t1,ev),Q(s,t0,ev)],WHITE,(*(D*g),0))
    m=P(s0-.015,1.75);disc(N,'glassroof',(*m,Z+1.5),E,-D,.36,(26,32,38));disc(N,'frame',(*(m-D*.01),Z+1.5),E,-D,.43,(190,194,194),14,.34)   # porthole at the north end
    m=P(s1+.015,1.75);disc(N,'frame',(*m,Z+1.55),E,D,.36,(96,106,116),16,.24)
    # red double door of the west gangway
    q=13.7;box_(F,'frame',q-1.,q+1.,t0-.05,t0,0,2.15,RED);box_(N,'metal',q-.012,q+.012,t0-.07,t0-.04,.05,2.1,(96,24,34));box_(N,'frame',q-.5,q+.5,t0-.1,t0-.02,2.35,2.6,(40,44,50))
    for x in(-.16,.16): box_(N,'metal',q+x-.02,q+x+.02,t0-.12,t0-.06,.9,1.25,(206,206,202))
    for y,l in((1.62,1.3),(1.42,.9)): box_(N,'frame',q-l/2,q+l/2,t0-.056,t0-.05,y,y+.09,(232,226,224))
    for i in(4,5,6): # changing rooms
        for x in(-.95,.95):
            c=s0+(i+.5)*w+x;box_(N,'frame',c-.46,c+.46,t1,t1+.05,0,2.14,(224,224,219));box_(N,'wood',c-.38,c+.38,t1+.03,t1+.056,.03,2.06,(104,62,50));box_(N,'metal',c+.24,c+.3,t1+.05,t1+.1,.95,1.1,(200,200,198))
    box_(N,'frame',23.1,23.9,t1,t1+.04,1.45,1.75,(52,58,66))
    for c,g in((27.6,1),(34.9,1),(37.1,-1),(44.,1)): # open cubicles, each behind a white screen
        box_(N,'wood',c-.55,c+.55,t1,t1+.03,.02,2.0,(122,88,64));box_(F,'frame',c-.85,c+.85,t1+.95,t1+1.01,.08,1.95,WHITE,True);box_(F,'frame',c+g*.85-.03,c+g*.85+.03,t1,t1+1.,.08,1.95,WHITE,True);C.P.solid.append(rect(c-.9,c+.9,t1,t1+1.05))
        for x in(-.35,.35): beam(N,'metal',Q(c+x,t1+.04,1.55),Q(c+x,t1+.16,1.55),.03,(190,192,192))
    box_(N,'frame',s1+.15,s1+.75,2.2,2.9,0,1.05,(56,92,150));box_(N,'frame',s1+.12,s1+.78,2.17,2.93,1.05,1.12,(44,76,128));C.P.solid.append(rect(s1,s1+.8,2.1,3.))   # blue bin
def sauna(C,F,N):
    """glass room between the first three huts and a long white beam on thin posts"""
    s0,s1=1.1,11.7;t0,t1,tg=HT[1],6.5,5.35;Q=lambda s,t,h:(*P(s,t),Z+h);G=(34,44,52)
    face(F,'glassroof',[Q(s0+.1,t0,2.3),Q(s1,t0,2.3),Q(s1,tg,2.14),Q(s0+.1,tg,2.14)],(70,88,98),(0,0,1))
    face(F,'glassroof',[Q(s0+.1,tg,.02),Q(s1,tg,.02),Q(s1,tg,2.1),Q(s0+.1,tg,2.1)],G,(*E,0))
    for s,g in((s0+.1,-1),(s1,1)): face(F,'glassroof',[Q(s,t0,.02),Q(s,tg,.02),Q(s,tg,2.14),Q(s,t0,2.3)],G,(*(D*g),0))
    k=11
    for i in range(k+1):
        s=s0+.1+(s1-s0-.1)*i/k;beam(N,'metal',Q(s,t0,2.33),Q(s,tg,2.17),.05,IRON);box_(N,'metal',s-.03,s+.03,tg-.02,tg+.05,0,2.12,IRON)
    for h in(.03,2.06): box_(N,'metal',s0+.1,s1,tg-.02,tg+.05,h,h+.07,IRON)
    for s in(s0+.1,s1):
        for t in(t0+.06,(t0+tg)/2,tg): box_(N,'metal',s-.035,s+.035,t-.03,t+.03,0,2.18,IRON)
    box_(N,'metal',5.9,5.95,tg+.05,tg+.1,.85,1.3,(206,208,206))
    box_(F,'frame',s0,s1,tg,t1,2.08,2.5,WHITE,True);box_(N,'metal',s0+.05,s1-.05,5.88,5.94,2.5,2.52,(170,172,170))
    for s in(s0,s1-.28): box_(F,'frame',s,s+.28,tg+.15,t1,0,2.08,WHITE)
    for s in(3.75,6.4,9.05): box_(N,'frame',s-.06,s+.06,t1-.16,t1-.04,0,2.08,WHITE)
    for a,b in((1.5,3.6),(3.9,5.4),(6.55,8.9),(9.2,11.3)): box_(N,'wood',a,b,tg+.1,tg+.52,.4,.46,(170,132,94),True);[box_(N,'metal',x-.03,x+.03,tg+.14,tg+.48,0,.4,IRON) for x in(a+.2,b-.2)]
    tube(N,'metal',P(6.9,t0+.35),.11,2.2,3.5,(206,208,206),8)   # stove pipe
    box_(N,'frame',s1+.15,s1+.6,t1-.5,t1-.05,0,1.1,WHITE);tube(N,'frame',P(-.2,8.),.27,0,.95,(224,224,220),10)
    C.P.solid+=[rect(s0,s1+.6,t0,tg+.1),*[rect(s-.1,s+.1,t1-.2,t1) for s in(3.75,6.4,9.05)],rect(s0,s0+.3,tg,t1),rect(s1-.3,s1+.6,tg,t1),Point(P(-.2,8.)).buffer(.27),rect(s0,s1,tg,tg+.55)]
def tower(C,F,N):
    """tapering tower in red and white bands with portholes; the east gangway leads through it"""
    H=6.85;LEV=[0,1.03,2.27,3.35,4.55,5.75,H];COL=[RED,WHITE,RED,WHITE,RED,WHITE];hl=lambda h:4.1-.425*h/H;hw=lambda h:1.8-.225*h/H
    def W(side,x,h,o=0): # point on a wall: x along it, o outwards
        if side in'EW': g=1 if side=='E' else -1;k=x*hl(h)/hl(0);q=TC+D*k+E*g*(hw(h)+o)
        else: g=1 if side=='S' else -1;k=x*hw(h)/hw(0);q=TC+E*k+D*g*(hl(h)+o)
        return (*q,Z+h)
    OUT={'E':E,'W':-E,'S':D,'N':-D};A=1.3;top=2.27
    def pane(M,side,x0,x1,h0,h1,col,o=0,mat='frame'): face(M,mat,[W(side,x0,h0,o),W(side,x1,h0,o),W(side,x1,h1,o),W(side,x0,h1,o)],col,(*OUT[side],.05))
    for side in'EWSN':
        R=hl(0) if side in'EW' else hw(0)
        for a,b,c in zip(LEV,LEV[1:],COL):
            a=-.1 if a==0 else a
            if side in'EW' and a<top: pane(F,side,-R,-A,a,b,c);pane(F,side,A,R,a,b,c)
            else: pane(F,side,-R,R,a,b,c)
        for x in np.arange(-R+.6,R-.3,.6): # joints of the cladding
            if side in'EW' and abs(x)<A+.1: pane(N,side,x-.01,x+.01,top+.02,H,(170,150,150),.006)
            else: pane(N,side,x-.01,x+.01,.02,H,(170,150,150),.006)
        disc(N,'glassroof',W(side,0,3.95,.03),D if side in'EW' else E,OUT[side],.29,(30,38,46));disc(N,'frame',W(side,0,3.95,.045),D if side in'EW' else E,OUT[side],.37,(188,192,192),14,.28)
    pane(N,'W',-2.9,-A,1.03,top,RED,.012);pane(N,'W',A,2.6,1.03,top,RED,.012)
    # the way through
    for x,g in((-A,1),(A,-1)): a,b=TC+D*x-E*hw(0),TC+D*x+E*hw(0);face(F,'frame',[(*a,Z-.1),(*b,Z-.1),(*b,Z+top),(*a,Z+top)],RED,(*(D*g),0))
    face(F,'frame',[(*(TC+D*x+E*y*hw(0)),Z+top) for x,y in((-A,-1),(A,-1),(A,1),(-A,1))],(214,206,202),(0,0,-1))
    for side in'EW': pane(N,side,-A-.06,-A,0,top,(228,226,222),.03);pane(N,side,A,A+.06,0,top,(228,226,222),.03);pane(N,side,-A-.06,A+.06,top,top+.07,(228,226,222),.03)
    # deck side: folded awning, two doors, hatch with a shutter. East side: notice board
    a,b=V(*W('W',-1.45,2.33,.16)),V(*W('W',1.45,2.33,.16));bx(N,'fabric',((a+b)/2)[:2],D,E,2.9,.3,Z+2.24,Z+2.42,(186,52,64),True)
    pane(N,'W',-2.66,-1.62,.02,2.1,(214,214,210),.03,'frame');pane(N,'W',-2.58,-1.7,.1,2.02,(188,192,192),.04,'frame')
    pane(N,'W',1.62,2.46,.02,2.12,WHITE,.03,'frame');pane(N,'W',1.72,2.36,.12,2.02,(34,44,52),.04,'glassroof')
    pane(N,'W',2.78,3.86,1.12,2.02,WHITE,.03,'frame');pane(N,'W',2.9,3.74,1.24,1.9,(30,40,48),.04,'glassroof')
    pane(N,'S',-1.35,-.5,1.14,2.1,WHITE,.03,'frame');pane(N,'S',-1.28,-.57,1.26,1.9,(34,44,52),.04,'glassroof');q=V(*W('S',-1.3,1.6,.34)[:2]);bx(N,'frame',q,E,D,.06,.7,Z+1.1,Z+2.05,WHITE,True)
    c=W('S',.62,1.62,.03);disc(N,'frame',c,E,D,.34,(206,62,48),14,.2)   # lifebuoy
    for k in range(4): t=math.pi/4+k*math.pi/2;bx(N,'frame',V(*c[:2])+E*math.cos(t)*.27+D*.012,E,D,.1,.02,c[2]+math.sin(t)*.27-.06,c[2]+math.sin(t)*.27+.06,(238,238,234))
    # parapet, roof, plant
    R=lambda x,y,h,k=0:(*(TC+D*x*(hl(H)-k)+E*y*(hw(H)-k)),Z+h);K=[(-1,-1),(1,-1),(1,1),(-1,1)]
    for (x0,y0),(x1,y1) in zip(K,K[1:]+K[:1]):
        face(F,'frame',[R(x0,y0,H),R(x1,y1,H),R(x1,y1,H,.26),R(x0,y0,H,.26)],(240,240,236),(0,0,1));o=V(-(x0+x1)/2,-(y0+y1)/2);face(F,'frame',[R(x0,y0,H,.26),R(x1,y1,H,.26),R(x1,y1,H-1.35,.26),R(x0,y0,H-1.35,.26)],(206,208,206),(*(D*o[0]+E*o[1]),0))
    face(F,'felt',[R(x,y,H-1.35,.26) for x,y in K],(92,96,100),(0,0,1))
    def rb(x,y,sx,sy,h0,h1,c,mat='metal'): bx(N,mat,TC+D*x+E*y,D,E,sx,sy,Z+h0,Z+h1,c)
    rb(-.9,.1,1.2,.9,H-1.35,H-.95,(206,208,206));rb(-2.6,.75,.62,.62,H-1.35,H+.55,(34,42,48));rb(-2.1,-.2,.5,.9,H-1.35,H-.6,(150,156,158))
    for x in(-1.8,-2.2,-2.6): q=TC+D*x-E*.5;beam(N,'metal',(*q,Z+H-1.35),(*q,Z+H-.3),.07,(168,172,174))
    q=TC-D*3.35-E*1.2;beam(N,'metal',(*q,Z+H-1.),(*q,Z+H+1.75),.05,(210,212,212));beam(N,'metal',(*(q-E*.2),Z+H+1.6),(*(q+E*.2),Z+H+1.6),.035,(210,212,212))
    for g in(-1,1): C.P.solid.append(Polygon([TC+D*(g*A if x<0 else g*4.1)+E*y*1.8 for x,y in((-1,-1),(1,-1),(1,1),(-1,1))]))
def things(C,F,N):
    # round concrete seat with a smaller disc on top
    c=V(525.75,1167.45);tube(F,'concrete',c,2.42,-.05,.46,(140,146,150),28);tube(F,'concrete',V(526.45,1167.3),.98,.46,.74,(150,156,160),20);C.P.solid.append(Point(c).buffer(2.42))
    # two long white benches with slatted backs beside the tower
    for a,b in(((526.75,1173.45),(529.35,1169.75)),((528.35,1174.75),(530.35,1171.45))):
        a,b=V(*a),V(*b);L=np.linalg.norm(b-a);d=(b-a)/L;w=V(-d[1],d[0]);m=(a+b)/2;bx(F,'frame',m,d,w,L,.1,Z+.08,Z+.9,WHITE,True);bx(F,'frame',m,d,w,L,.42,Z+.9,Z+.95,WHITE,True);C.P.solid.append(LineString([a,b]).buffer(.24))
        for k in range(int(L/.3)+1): bx(N,'frame',a+d*min(L-.03,k*.3+.03),d,w,.05,.36,Z,Z+.9,(222,222,218))
    # sign: on one side of the pole half a broad ring, on the other half a thin one; white, lit at night
    p=V(517.05,1174.1);tube(F,'frame',p,.13,0,7.05,WHITE,10,.1);bx(N,'metal',p,D,E,.5,.5,Z,Z+.05,(180,182,182));C.P.solid.append(Point(p).buffer(.18));h=5.75;Q=lambda a,r,g,o:(*(p-D*g*r*math.sin(a)+E*o),Z+h+r*math.cos(a))
    for g,r0,r1 in((1,.66,1.3),(-1,.64,.78)):
        for k in range(14):
            a,b=math.pi*k/14,math.pi*(k+1)/14;m=(a+b)/2;o=V(*(-D*g*math.sin(m)),math.cos(m))
            for e in(-.07,.07): face(F,'lit',[Q(a,r0,g,e),Q(b,r0,g,e),Q(b,r1,g,e),Q(a,r1,g,e)],(238,236,230),(*(E*e),0))
            for R,w in((r1,o),(r0,-o)): face(N,'frame',[Q(a,R,g,-.07),Q(b,R,g,-.07),Q(b,R,g,.07),Q(a,R,g,.07)],(222,220,214),w)
    for q in((520.5,1181.3),(528.3,1178.2),(544.9,1121.9),(551.3,1121.2)): # folded parasols
        q=V(*q);tube(N,'metal',q,.035,0,3.1,(190,192,192),6);tube(N,'fabric',q,.1,1.0,1.35,(232,231,224),8,.21,False);tube(N,'fabric',q,.21,1.35,2.9,(236,235,228),8,.05);tube(N,'concrete',q,.34,0,.1,(150,150,148),10);C.P.solid.append(Point(q).buffer(.34))
    for q in((518.35,1170.75),(551.,1124.3)): q=V(*q);tube(N,'frame',q,.24,0,.95,(228,228,224),10);tube(N,'metal',q,.2,.95,1.0,IRON,10);C.P.solid.append(Point(q).buffer(.25))
    # lifeguard chair
    q=V(541.9,1156.3);bx(N,'frame',q,D,E,.6,.55,Z+1.45,Z+1.52,(190,40,44),True);bx(N,'frame',q+E*.27,D,E,.6,.05,Z+1.5,Z+2.15,(190,40,44),True)
    for x in(-.28,.28):
        for y in(-.25,.25): beam(N,'metal',(*(q+D*x*1.5+E*y*1.6),Z),(*(q+D*x+E*y),Z+1.48),.05,(226,226,222))
    for k in(.35,.7,1.05): beam(N,'metal',(*(q-D*.4-E*.37),Z+k),(*(q+D*.4-E*.37),Z+k),.04,(226,226,222))
    C.P.solid.append(Point(q).buffer(.5))
    q=V(547.5,1119.3);d=V(.96,-.28);bx(N,'frame',q,d,V(.28,.96),.9,.04,Z+.72,Z+1.12,(240,240,236),True)   # notice on the railing
    # slim dark post with a spotlight at the south end. The map's own lamp is put in too small to see: it gives the light on the deck at night
    q=V(548.9,1122.9);u=(V(541,1140)-q);u/=np.linalg.norm(u);tube(N,'metal',q,.06,0,4.9,IRON,8,.045);C.P.put('lamp',q,math.atan2(u[1],u[0]),.01,1,solid=.12)
    bx(N,'metal',q+u*.22,u,V(-u[1],u[0]),.34,.2,Z+4.5,Z+4.68,IRON,True);bx(N,'frame',q+u*.24,u,V(-u[1],u[0]),.26,.15,Z+4.485,Z+4.5,(255,246,222),True);bx(N,'metal',q-u*.14,u,V(-u[1],u[0]),.18,.1,Z+4.1,Z+4.22,IRON,True)
def gangways(C,F,N):
    """steel frames with mesh, wooden floor, a beam each side"""
    for i,w in((GE,E),(GW,-E)):
        p=gang(i);c=V(*p.centroid.coords[0]);v=np.array(p.exterior.coords);x,y=(v-c)@w,(v-c)@D;L,B=(x.max()-x.min())/2,(y.max()-y.min())/2-.12;zf=lambda q:float(C.P.g.h(q[0],q[1],True)[0])+.1
        for g in(-1,1):
            a,b=c-w*L+D*g*B,c+w*L+D*g*B;za,zb=zf(a+w*.05-D*g*.3),zf(b-w*.05-D*g*.3);z=(za+zb)/2
            beam(F,'metal',(*a,z-.2),(*b,z-.2),.3,(70,74,78));fence(N,a+w*.1,b-w*.05,D,1.15,1.25,z);C.P.solid.append(LineString([a+w*.3,b]).buffer(.12))
        bx(F,'wood',c,w,D,2*L,2*B,z-.3,z-.05,(70,62,54),True);beam(N,'metal',(*(c-D*B),z-.4),(*(c+D*B),z-.4),.2,(64,68,72))
        for s in(-L+.2,0,L-.2): bx(N,'steel',c+w*s,D,w,2*B,.1,z+.004,z+.014,(132,134,136))
        q=c+w*(L-.9)+D*(-B if i==GE else B)
        for o in(-.33,.33): bx(N,'frame',q+w*o,w,D,.58,.05,z+.6,z+1.55,(240,240,237),True)
def boxes(C):
    """three pale yellow boxes with a free-standing wall at the south end; they glow at night. Two have a dark roof behind the edge, the southern one is open"""
    Y=(232,225,170);CO=(240,237,214);DK=(58,60,62)
    for i,k in YEL.items():
        if not Polygon(k).intersects(AREA): continue
        k=[V(*q) for q in k];c=sum(k)/4;F,N=C.F(c),C.N(c);top=7.22;C.P.solid.append(Polygon(k));op=i==463627468
        gz=lambda q:float(C.P.g.h(q[0],q[1],True)[0])+.1;inn=[q+(c-q)/np.linalg.norm(c-q)*.62 for q in k]
        for j in range(4):
            a,b=k[j],k[(j+1)%4];L=np.linalg.norm(b-a);d=(b-a)/L;n=V(d[1],-d[0]);n=n if n@((a+b)/2-c)>0 else -n
            face(F,'lit',[(*a,1.1),(*b,1.1),(*b,top),(*a,top)],Y,(*n,0));face(F,'frame',[(*a,top),(*b,top),(*inn[(j+1)%4],top),(*inn[j],top)],CO,(0,0,1));face(F,'frame',[(*inn[j],top),(*inn[(j+1)%4],top),(*inn[(j+1)%4],3.2 if op else 6.9),(*inn[j],3.2 if op else 6.9)],CO,(*-n,0))
            for x in np.arange(.5,L-.2,.5): trim_=a+d*x+n*.006;face(N,'frame',[(*(trim_-d*.008),1.2),(*(trim_+d*.008),1.2),(*(trim_+d*.008),top),(*(trim_-d*.008),top)],(204,198,150),(*n,0))
            def door(x,w,h,col=DK):
                q=a+d*x+n*.02;z=gz(a+d*x+n*.7);bx(N,'frame',q,d,n,w+.14,.05,z-.05,z+h+.07,CO);bx(N,'metal',q+n*.02,d,n,w,.05,z,z+h,col)
            def sign(x,h,r=.3): q=a+d*x+n*.05;disc(N,'frame',(*q,gz(a+d*x+n*.7)+h),d,n,r,(244,244,240))
            if j==0: # towards the square
                for x in((1.5,6.) if op else (1.4,3.5,6.1)): door(x,.95,2.1)
                if not op: sign(2.45,1.7)
            if j==2: # towards the basin; runs from south to north
                if i==463627466: door(6.25,.9,2.1);sign(6.3,3.6,.34);sign(2.4,1.8,.26)
                if i==463627467: door(5.7,1.9,2.1);door(1.2,.9,2.2)
        face(F,'felt' if not op else 'concrete',[(*q,3.25 if op else 6.9) for q in inn],(82,86,94) if not op else (150,150,146),(0,0,1))
        u=(k[2]-k[1])/np.linalg.norm(k[2]-k[1]);v=V(-u[1],u[0]);v=v if v@(k[1]-c)>0 else -v;m=(k[1]+k[2])/2+v*1.15-u*.35;z=gz(m);bx(F,'lit',m,u,v,5.2,.3,1.1,6.45,Y);bx(F,'frame',m,u,v,5.24,.34,6.45,6.5,CO);C.P.solid.append(LineString([m-u*2.6,m+u*2.6]).buffer(.18))
def boards(near):
    """the planks of the timber quay are weathered grey: other colour on the ground that is already there"""
    q=QUAY.buffer(.05)
    for M in near.values():
        L=M.m.get('wood',[])
        for i,(A,F,N,uv,col,u1) in enumerate(L):
            k=shapely.contains_xy(q,A[:,0],A[:,1])&(N[:,2]>.8)
            if k.any(): c=np.array(col,float);c[k]=(138,134,128);L[i]=(A,F,N,uv,c,u1)
def extra(PP,near,far):
    if not outline().intersects(AREA): return
    from lm_harbour import Ctx
    o=outline() # trees and benches that other rules have put on the deck
    for k in('tree','bench','bin','lamp','bollard','rack'): PP.I[k]=[q for q in PP.I.get(k,[]) if not o.contains(Point(q[0],-q[2]))]
    g=unary_union([gang(GW).buffer(1.5),QUAY.buffer(1),*[Polygon(k).buffer(2.5) for k in YEL.values()]]);PP.I['tree']=[q for q in PP.I['tree'] if not g.contains(Point(q[0],-q[2]))];PP.solid[:]=[q for q in PP.solid if not(q.area<4 and o.union(g).contains(q.centroid))]
    boards(near);C=Ctx(PP,near,far);F,N=Mesh(),Mesh();hull(C,F,N);rim(C,N,F);pool(C,F,N);huts(C,F,N);sauna(C,F,N);tower(C,F,N);things(C,F,N);gangways(C,F,N);boxes(C)
    c=V(536,1151);C.F(c).extend(F);C.N(c).extend(N);print('bath: triangles far',F.tris(),'near',F.tris()+N.tris())
