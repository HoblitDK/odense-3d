"""Street front of Odense Banegård Center and the light rail stop in front of it.
Measured: place and size of nearly all openings, letters and clock in the slanted aerial photos of 2025 (Klimadatastyrelsen, CC BY 4.0), heights in the height
model (DHM), shelters, platforms, kerbs, bus lane and poles in the height model, GeoDanmark and the free orthophoto of 2026 (looked at, never copied). Looks follow
free photos on Wikimedia Commons (looked at, never copied). ESTIMATED: depth of recesses, steel sizes, brick sizes and shades, ground floor behind trees and cars."""
import math,random,numpy as np,shapely
import common,surfaces
from common import *
from meshio import tri
from landmarks import bx,trim,beam
import lm_station as A,lm_station_b as B
from surfaces import tkey,Ground
from lm_station import tube,wire
BR=(214,182,142);BRD=(150,112,82);ZN=(136,144,150);ZD=(66,72,79);DK=(46,50,54);ST=(48,51,55);BROWN=(106,94,89);GLS=(70,84,94);OAK=(150,112,80)
C0=np.array([817.2,504.]);U=np.array([56.3,4.])/math.hypot(56.3,4.);V=np.array([-U[1],U[0]])      # front of the building: s along it, t into it
W=lambda s,t:C0+U*s+V*t
st=lambda p:(float((np.asarray(p)-C0)@U),float((np.asarray(p)-C0)@V))
SQ=lambda *r:Polygon([W(*q) for q in r])
TOP=31.;TER=30.
# ---------- tracks, platforms, paving ----------
TRACK={762047410:((831.3,486.7),(831.3,486.1)),851826171:((831.5,483.3),(831.5,482.85))}   # one corner of each track lies 0.5 m beside the rails of the 2026 photo
def tracks(osm):
    for o in osm:
        if o['t'].get('amenity')=='bicycle_parking' and o['id']<0 and 'p' in o and RAMP.buffer(1).contains(Point(o['p'])): o['t']={}
        if o['id']==369715765: [o['t'].pop(k,None) for k in('layer','bridge')] # the ramp of the car park is made here, no bridge
        if o['id'] in(1346969866,1346969867,1346969868,305913837): o['t']={} # the low path below the ramp is left out
        if o['id'] in TRACK and 'g' in o:
            a,b=TRACK[o['id']];d=np.hypot(*(o['g']-a).T);i=int(d.argmin())
            if d[i]<.25: o['g'][i]=b
def line(k): # the two tracks beside the platforms, west to east
    return LineString([(803.2,484.3),(831.3,486.1),(866.4,488.7)] if k else [(803.4,481.0),(831.5,482.85),(866.9,485.4)])
def side(k,x0,x1,o,step=1.5): # points beside a track, o metres away from the other track
    l=line(k);X=np.linspace(x0,x1,max(2,int((x1-x0)/step)+1));c=np.array(l.coords);n=np.interp(X,c[:,0],c[:,1]);a=.0685;s=1 if k else -1
    return np.c_[X-math.sin(a)*o*s,n+math.cos(a)*o*s]
EDGE=1.42;LIFT=.27;DEP={1:3.5,0:2.9};X0_,X1_=805.,857.
def deck(k): a=side(k,X0_,X1_,EDGE);b=side(k,X0_,X1_,EDGE+DEP[k]);return Polygon([*a,*b[::-1]]).buffer(0)
DK_={k:deck(k) for k in(0,1)}
def level(x): return 13.35-.0067*(np.asarray(x,float)-806)          # the tracks fall evenly here (height model)
def liftf(k):
    l=LineString(side(k,X0_-3,X1_+3,EDGE))
    def f(x,n):
        x=np.asarray(x,float);n=np.asarray(n,float);d=shapely.distance(l,shapely.points(x,n));e=np.clip((x-X0_)/5,0,1)*np.clip((X1_-x)/9,0,1)
        return dtm(x,n)+LIFT*e*(np.clip((DEP[1]-d)/.9,0,1) if k else 1.)
    return f
LF={k:liftf(k) for k in(0,1)}
_decks0=A._decks
A._decks=lambda:_decks0()+[(DK_[k],0.,LF[k]) for k in(0,1)]+[(RAMP,0.,rampz)]
def terrain():
    i0,j0=796-common.GX,470-common.GN;H=common._H[j0:j0+30,i0:i0+74];X,N=np.meshgrid(np.arange(796,870),np.arange(470,500))
    z=Polygon([*side(0,802,860,EDGE+DEP[0]-.1),*side(1,802,860,EDGE+DEP[1]-.3)[::-1]]);w=np.clip(1-shapely.distance(z,shapely.points(X,N))/2.5,0,1);w=w*w*(3-2*w);H[:]=H*(1-w)+level(X)*w;terrain_n()
BUS=Polygon([(776,491.5),(788,491.2),(801,491.6),(815,491.9),(832,492.9),(845,493.8),(850,494.5),(862,494.8),(880,495),(900,495),(920,497.2),(940,496.9),(958,495.5),(960,501),(950,502.3),(940,502.9),(900,502.9),(880,502.3),(862,501.3),(845,500.5),(832,499.6),(822,499.3),(809,498.6),(804,497.6),(797,499),(791,504),(787,508),(784,504),(780,497)]).buffer(1.5).buffer(-3).buffer(1.5)
ISL=Polygon([(780.5,494.6),(788,493.9),(784.6,499)])
CYC=LineString([(743.3,468),(789.9,473.5),(803.8,475.1),(811,475.8),(832,477),(845,477.7),(870,478.6),(900,479),(930,478.9),(957,478)])
BAND=Polygon([(742,466),(790,471),(812,473),(870,475.5),(985,475),(985,508),(962,512),(945,509.5),(900,511),(812,520),(796,512),(790,506),(780,492.5),(742,481.5)])
def _tint(c): return ','.join(f'{(v/255)**2.2:.4f}' for v in c)
def rebrick(g):
    """gives the paving of this stretch its own brick: yellow on tracks, platforms and squares, grey in the bus lane, dark red-brown on the cycle path, mixed strips along the kerbs"""
    cyc=CYC.buffer(1.4,cap_style='flat');bus=BUS.difference(ISL)
    strips=unary_union([bus.buffer(1.45).difference(bus),cyc.buffer(1.2).difference(cyc),ISL]).intersection(BAND).difference(unary_union([l.buffer(1.75) for l,k,t in g.rails if k=='tram']))
    road=unary_union([p for m,l,p in g.out if m=='asphalt']).difference(bus);o=[];take=lambda m,l,p:o.append([m,l,p]) if not p.is_empty else 0;soft={'klinker','slab','asphalt2','cycle','setts','teglgul','tegl','teglgraa','concrete'}
    for m,l,p in g.out:
        q=p.intersection(bus);p=p.difference(bus);take('klgraa',0,q)
        if m=='klinker': take('klgul',l,p.difference(unary_union([cyc,strips])));take('klroed',l,p.intersection(cyc));take('klbland',l,p.intersection(strips).difference(cyc));continue
        if m in soft:
            i=p.intersection(BAND);take('klroed',l,i.intersection(cyc));take('klbland',l,i.intersection(strips).difference(cyc));take('klgul',l,i.difference(unary_union([cyc,strips])));p=p.difference(BAND)
        take(m,l,p)
    g.out=o;g.kerbroad=g.kerbroad.union(bus).buffer(.05).buffer(-.05)
_init,_build=Ground.__init__,Ground.build
def init(g,osm): tracks(osm);_init(g,osm)
def build(g): _build(g);rebrick(g);repave_north(g)
Ground.__init__,Ground.build=init,build
import ride
ride.CL.update({k:5 for k in('klgul','klbland','klroed','klgraa')})
# ---------- drawing ----------
def panel(M,mat,p,d,n,s0,s1,z0,z1,o,col,uv=0):
    a,b=p+d*s0+n*o,p+d*s1+n*o;M.quad(mat,(*a,z0),(*b,z0),(*b,z1),(*a,z1),col,[(s0+uv,z0),(s1+uv,z0),(s1+uv,z1),(s0+uv,z1)])
CLEAR=(.03,.07,.29,.33,.56,.6,.63,.82,.86,.9)     # rooms without curtains, see the glass in materials.js
def pane(s,p,z,n,w,h,ty,col=DK,k=0): s.win.append((p[0],p[1],z,n[0],n[1],w,h,ty,*col,CLEAR[int(k*7+p[0]*3+z*5)%len(CLEAR)]))
def holed(M,mat,col,p,d,n,L,z0,z1,ops,uv=0):
    """wall with openings (x0,x1,y0,y1)"""
    Y=sorted({z0,z1,*[min(max(v,z0),z1) for r in ops for v in r[2:4]]})
    for y0,y1 in zip(Y,Y[1:]):
        x=0
        for r in sorted([r for r in ops if r[2]<y1-1e-4 and r[3]>y0+1e-4]):
            if r[0]>x+.004: panel(M,mat,p,d,n,x,r[0],y0,y1,0,col,uv)
            x=max(x,r[1])
        if L>x+.004: panel(M,mat,p,d,n,x,L,y0,y1,0,col,uv)
def reveal(M,mat,col,p,d,n,r,q,rec,sill=None):
    """sides of an opening r=(x0,x1,y0,y1) at the wall, narrowing to q at depth rec"""
    a=lambda x,y,o:(*(p+d*x-n*o),y);(x0,x1,y0,y1),(u0,u1,v0,v1)=r,q;k=tuple(v*.9 for v in col)
    M.quad(mat,a(x0,y0,0),a(u0,v0,rec),a(u0,v1,rec),a(x0,y1,0),k);M.quad(mat,a(u1,v0,rec),a(x1,y0,0),a(x1,y1,0),a(u1,v1,rec),k)
    M.quad(mat,a(u0,v1,rec),a(u1,v1,rec),a(x1,y1,0),a(x0,y1,0),tuple(v*.8 for v in col));M.quad(mat,a(x0,y0,0),a(x1,y0,0),a(u1,v0,rec),a(u0,v0,rec),sill or col)
def glaze(s,M,hero,p,d,n,r,rec,nx,ny,ty,col=DK,shop=None):
    x0,x1,y0,y1=r
    if not hero: panel(M,'glassroof',p,d,n,x0,x1,y0,y1,.05,GLS);return
    w,h=(x1-x0)/nx,(y1-y0)/ny
    for i in range(nx):
        for j in range(ny):
            q=p+d*(x0+w*(i+.5))-n*(rec-.02)
            if shop is not None and j==0: s.addwin(q,y0,n,w,h,ty,col,i,(shop[0],(shop[1]+i*.13)%1))
            else: pane(s,q,y0+h*j,n,w,h,ty,col,i*3+j)
def front(s,M,hero,z0):
    """main front: left block with clock, wedge-shaped recess with the glass hall, office part with ribbon windows. s 0-81 m"""
    n=-V;G=13.25;big=[(4.1,9.15,G,24.5),(10.15,15.2,G,24.5)]
    rib=[(a,a+5.1,b,b+1.1) for b in(18.,26.3) for a in(48.5,54.55,60.55,66.6)]+[(a,a+5.1,22.2,23.3) for a in(60.55,66.6)]
    shops=[(48.5,53.6,G,17.),(54.55,59.65,G,17.),(66.6,71.7,G,17.)];door=(78.5,79.6,G,15.5);slot=(19.8,20.35,G,25.3);rec=(20.35,47.6,G,25.3);D=.95
    ops=big+rib+shops+[door]+([slot,rec] if hero else [])
    holed(M,'brick',BR,C0,U,n,81.,z0,TOP,ops if hero else [])
    R=lambda r,d,q=None:reveal(M,'brick',BR,C0,U,n,r,q or r,d) if hero else None
    for i,r in enumerate(big): # shop, dark band for signs, two storeys of glass with a pale band between them
        R(r,.45);x0,x1=r[:2];glaze(s,M,hero,C0,U,n,(x0,x1,G,16.3),.45,2,1,4,DK,(1,.3+.4*i));glaze(s,M,hero,C0,U,n,(x0,x1,17.3,19.7),.45,2,1,2);glaze(s,M,hero,C0,U,n,(x0,x1,20.45,24.5),.45,2,2,2)
        o=-.4 if hero else .05;panel(M,'metal',C0,U,n,x0,x1,16.3,17.3,o,(34,36,39));panel(M,'metal',C0,U,n,x0,x1,19.7,20.45,o,(74,84,92))
    for r in rib: R(r,.22);glaze(s,M,hero,C0,U,n,r,.22,2,1,7);hero and trim(M,'metal',(W(r[0],0)+W(r[1],0))/2+n*.02,U,n,5.2,.1,r[2]-.14,r[2],(150,154,156))
    for i,r in enumerate(shops): R(r,.35);glaze(s,M,hero,C0,U,n,(*r[:2],G,15.3),.35,3,1,4,DK,(2 if i else 3,.2+.3*i));panel(M,'cladding',C0,U,n,r[0],r[1],15.3,17.,-.25 if hero else .05,(168,174,178) if i<2 else (44,47,50))
    if hero: R(door,.3);panel(M,'metal',C0,U,n,*door,-.28,(86,92,96))
    # recess: its back wall runs at a slant and meets the front at s 47.6
    p=W(20.35,D) if hero else C0;e=W(47.6,0)-W(20.35,D);L=float(np.linalg.norm(e));d=e/L;m=np.array([d[1],-d[0]]);gl=(1.95,L-.12,G,24.05)
    if hero:
        holed(M,'brick',BR,p,d,m,L,z0,25.3,[gl]);a,b,c=W(20.35,0),W(47.6,0),p;M.quad('brick',(*c,z0),(*a,z0),(*a,25.3),(*c,25.3),BRD);M.quad('brick',(*a,z0),(*c,z0),(*c,25.3),(*a,25.3),BRD)
        M.add('brick',[(*a,25.3),(*b,25.3),(*c,25.3)],[(0,2,1)],[(0,0),(27,0),(0,1)],BRD,(0,0,-1))
        q=slot;panel(M,'brick',C0,U,n,q[0],q[1],z0,25.3,-1.5,(70,54,44));M.quad('brick',(*W(19.8,0),z0),(*W(19.8,1.5),z0),(*W(19.8,1.5),25.3),(*W(19.8,0),25.3),BRD);M.quad('brick',(*W(19.8,1.5),25.3),(*W(20.35,1.5),25.3),(*W(20.35,0),25.3),(*W(19.8,0),25.3),BRD)
        reveal(M,'metal',(120,126,130),p,d,m,gl,gl,.3)
        w=(gl[1]-gl[0])/10
        for i in range(10):
            for j in range(4):
                x=gl[0]+w*(i+.5);z=G+2.7*j;q=p+d*x-m*.28
                if j==0 and i<2: # main doors below a flat canopy
                    for k in(-1,1): pane(s,q+d*k*w/4,z,m,w/2,2.3,6,(60,64,68),i)
                    panel(M,'metal',p,d,m,x-w/2,x+w/2,z+2.3,z+2.7,-.26,(52,56,60));continue
                if j==0: s.addwin(q,z,m,w,2.7,2,(92,100,106),i,(1 if i%3 else 2,(.17*i)%1))
                else: pane(s,q,z,m,w,2.7,2,(120,128,134),i+j*3)
        for x in(4.95,7.5): tube(M,'metal',p+d*(x+1.95)-m*.55,G,24,.11,.11,8,(196,200,202),False)
        c=p+d*(gl[0]+w)+m*.5;bx(M,'metal',c,d,m,2*w,1.2,G+2.42,G+2.56,(50,54,58),True)
    else: panel(M,'glassroof',C0,U,n,22.3,47.5,G,24.05,.05,GLS);panel(M,'brick',C0,U,n,19.8,20.35,G,25.3,.05,(70,54,44))
    if hero: # joints and string lines in the brick, coping, notch above the slot
        for a,b in((.0,4.1),(9.15,10.15),(15.2,19.8)):
            for z in(14.55,15.95,17.3): panel(M,'brick',C0,U,n,a,b,z,z+.07,.012,BRD)
        panel(M,'brick',C0,U,n,20.35,47.6,25.3,25.38,.012,BRD);panel(M,'metal',C0,U,n,19.8,20.35,29.9,TOP,.012,(92,98,103))
    for s0,s1 in((0,81.),): trim(M,'metal',W((s0+s1)/2,0)+n*.0,U,n,s1-s0,.1,TOP-.05,TOP+.1,(104,110,115))
    # clock: twelve loose bars and two hands straight on the brick, 2.0 m radius (photos). The hands stand still
    c=W(9.75,0);CK=(150,152,150)
    def bar(a,r0,r1,w,o0,o1,col):
        q=np.array([math.sin(a),math.cos(a)]);t=np.array([q[1],-q[0]]);f=lambda r,k,o:(*(c+U*(q[0]*r+t[0]*k)+n*o),27.8+q[1]*r+t[1]*k);P=[(r0,-w),(r0,w),(r1,w),(r1,-w)]
        a_=[f(r,k,o1) for r,k in P];b_=[f(r,k,o0) for r,k in P];nn=np.cross(np.subtract(a_[1],a_[0]),np.subtract(a_[3],a_[0]));fl=nn[:2]@n<0
        M.quad('metal',*(a_[::-1] if fl else a_),col)
        if hero:
            for i in range(4): j=(i+1)%4;q_=(b_[i],b_[j],a_[j],a_[i]);M.quad('metal',*(q_[::-1] if fl else q_),tuple(v*.72 for v in col))
    for i in range(12): bar(i*math.pi/6,1.3,1.98,.085,.12 if hero else .03,.3 if hero else .06,CK)
    for h,r,w in(((13+7/60)/12,1.05,.1),(7/60,1.55,.075)): bar(h*2*math.pi,-.3,r,w,.3 if hero else .07,.4 if hero else .09,(206,208,206))
    if hero: bar(0,-.1,.1,.1,0,.3,CK)
def east(s,M,hero,a,e,z0):
    """eastern part: brown metal fronts with deep brick-lined windows between brick piers"""
    c0=np.array([898.,507.8]);uc=np.array([60.,4.])/math.hypot(60,4);L=float(np.linalg.norm(e-a));d=(e-a)/L;n=np.array([d[1],-d[0]]);x0=float((a-c0)@uc);R=[]
    k=0 if x0<10 else 1 if x0<24 else 2 if x0<29 else 3;top=(31.,30.8,30.8,30.1)[k];dz=(-.6,.6,0,1.4)[k]
    if k==2: holed(M,'brick',BR,a,d,n,L,z0,top,[]);return top
    big=[[(.8,5.6,17.,27.5)],[(21.9,26.9,15.5,22.)],0,[(36.4,42.2,14.1,20.6)]][k]
    small=[[(6.7,11.7,25.2,27.6),(6.7,11.7,21.,23.4),(6.7,11.7,16.9,19.1)],[(15.9,20.8,23.8,26.1),(21.9,26.9,23.8,26.1),(15.9,20.8,19.7,22.1),(15.9,20.8,15.5,17.8)],0,[(36.4,42.2,22.5,24.8)]+[(x,x+5,y,y+2.3) for x in(44.2,50.2) for y in(22.5,18.3,14.1)]][k]
    shop=[[(.9,5.5),(6.8,11.6)],[(18,21.3),(22.,26.6)],0,[(36.5,42.1),(44.3,49.1),(50.3,55.1)]][k];F=lambda r:(r[0]-x0,r[1]-x0,r[2]+dz,r[3]+dz);ok=lambda r:r[0]>.05 and r[1]<L-.05
    big,small=[[F(r) for r in q if ok(F(r))] for q in(big,small)];sh=[(a_-x0,b_-x0,12.95,15.35) for a_,b_ in shop if a_-x0>.05 and b_-x0<L-.05];P=12.4 if k==0 else L+1 # pier
    sh=[r for r in sh if all(r[3]<q[2]-.05 or q[0]>r[1] or q[1]<r[0] for q in big+small)]
    ops=big+small+sh
    if k==0: holed(M,'cladding',BROWN,a,d,n,12.4,z0,top,ops if hero else []);holed(M,'brick',BR,a+d*12.4,d,n,L-12.4,z0,top,[])
    else: holed(M,'cladding',BROWN,a,d,n,L,z0,top,ops if hero else [])
    for i,r in enumerate(big+small):
        q=(r[0]+.5,r[1]-.9,r[2]+.35,r[3]-.05) if r in big else (r[0]+.95,r[1]-.35,r[2]+.75,r[3]-.05)
        if hero: reveal(M,'brick',BR,a,d,n,r,q,1.0,(226,190,150));glaze(s,M,hero,a,d,n,q,1.0,2,3 if r in big else 1,2 if r in big else 7)
        else: panel(M,'brick',a,d,n,*r,.03,(190,150,112));panel(M,'glassroof',a,d,n,*q,.06,GLS)
    for i,r in enumerate(sh):
        if hero: reveal(M,'cladding',BROWN,a,d,n,r,r,.3)
        glaze(s,M,hero,a,d,n,r,.3,2,1,4,DK,((i+k)%4,(.3*i+.2*k)%1))
    if hero:
        for x in np.arange(1.2,min(P,L),1.2): # joints between the metal sheets
            for y0,y1 in((top-3.2,top),): panel(M,'metal',a,d,n,x,x+.025,y0,y1,.008,(78,68,65))
        for y in np.arange(16,top,1.25):
            if not any(r[2]-.05<y<r[3]+.05 for r in big+small): panel(M,'metal',a,d,n,0,min(P,L),y,y+.025,.008,(78,68,65))
    trim(M,'metal',(a+e)/2,d,n,L,.1,top-.05,top+.12,(92,98,103));return top
def south(s,M,hero,S):
    N={}
    for a,e in B.edges(S):
        L=float(np.linalg.norm(e-a));d=(e-a)/L;n=np.array([d[1],-d[0]]);z0=min(B.zb(a),B.zb(e))-.6;(s0,t0),(s1,t1)=st(a),st(e);z1=TOP
        if n[1]<-.8 and s1<82 and t0<1 and s0>-.5:
            if s0<5: front(s,M,hero,z0)
            continue
        if n[1]<-.8 and s0>80: z1=east(s,M,hero,a,e,z0);continue
        ops=[]
        if s1<1 and t0<12 and t0>t1 and L>3: # west wall beside the hostel: two small windows and a smooth brick corner
            ops=[(L-1.55,L-.45,z,z+1.15) for z in(19.4,27.6)] if t1<2 else []
        elif n[1]>.8 and L>20: # back, towards Adamsgade: two rows of ribbon windows
            k=max(1,round(L/6.05));w=L/k;ops=[(w*i+.5,w*(i+1)-.5,z,z+1.1) for i in range(k) for z in((18.,26.3) if s0<57 and z0>0 and st(a)[0]<57 else (18.,22.2,26.3))];z1=30.5
            if st((a+e)/2)[0]<57: ops=[r for r in ops if r[3]<21.4]     # the hall across the tracks joins above
        elif n[0]>.7: z1=30.1
        holed(M,'brick',BR,a,d,n,L,z0,z1,ops if hero else [])
        for r in ops:
            if hero: reveal(M,'brick',BR,a,d,n,r,r,.22)
            glaze(s,M,hero,a,d,n,r,.22,2 if r[1]-r[0]>2 else 1,1,7 if r[1]-r[0]>2 else 4)
        trim(M,'metal',(a+e)/2,d,n,L,.1,z1-.05,z1+.1,(104,110,115))
    # terrace behind the parapet
    w=SQ((-9,-9),(109.4,-9),(109.4,40),(-9,40))
    for p,z in((S.intersection(w),TER),(S.difference(w),29.6)):
        for q in polys(p): M.flat('felt',q,z,(112,114,114))
    for q in polys(S.difference(S.buffer(-.34,join_style='mitre')).intersection(SQ((-9,-.6),(81,-.6),(81,2),(-9,2)))): M.flat('metal',q,TOP+.1,(104,110,115))
    for x0,x1 in((0,26.9),(29.8,81)): a,b=W(x1,.34),W(x0,.34);M.quad('brick',(*a,TER),(*b,TER),(*b,TOP+.1),(*a,TOP+.1),BR)
    # top floor: zinc, its roof rises towards the back
    RZ=lambda x,n:36.+.093*(((np.asarray(x)-C0[0])*V[0]+(np.asarray(n)-C0[1])*V[1])-2.2)
    P=Polygon([W(*q) for q in((6.2,2.2),(133.2,2.2),(128.6,18.8),(57,19.3),(34,19.6),(26.6,20),(26.6,24.2),(6.2,24.2))]);lo=Polygon([W(*q) for q in((1.7,1.5),(19,1.5),(19,2.3),(6.3,2.3),(6.3,20),(1.7,20))])
    M.flat('metalroof',P,0,(112,119,125),hf=RZ);M.flat('metalroof',lo,33.7,(124,131,137))
    def zinc(p,top,seam=.62):
        for a,e in B.edges(p):
            L=float(np.linalg.norm(e-a));d=(e-a)/L;n=np.array([d[1],-d[0]]);za,zb=float(top(*a)),float(top(*e));fr=n[1]<-.9
            M.quad('cladding',(*a,TER),(*e,TER),(*e,zb),(*a,za),ZN);beam(M,'metal',(*(a+n*.04),za+.04),(*(e+n*.04),zb+.04),.2,(98,106,113))
            if hero and (fr or L<12):
                for x in np.arange(.4,L,seam): trim(M,'metal',a+d*x+n*.02,d,n,.035,.045,TER+.4,za+(zb-za)*x/L-.1,(116,124,131),False)
                if fr:
                    for x in np.arange(3,L,6.): trim(M,'metal',a+d*x+n*.03,d,n,.28,.07,TER+.4,za-.1,(104,112,119),False)
    zinc(P,RZ);zinc(lo,lambda x,n:33.7)
    # dark eave with a gutter along the eastern four fifths, low wall with a few windows under it
    n=-V;a,b=W(30,1.55),W(112,1.55);M.quad('cladding',(*a,TER),(*b,TER),(*b,33.1),(*a,33.1),(150,157,162));m=W(71,1.)
    bx(M,'cladding',m,U,V,82,2.3,33.05,33.3,ZD,True);beam(M,'metal',(*W(30,-.2),33.2),(*W(112,-.2),33.2),.2,(84,91,98))
    for x in(30.5,44,56.6,78.5,91.5,105): glaze(s,M,hero,W(0,1.55),U,n,(x,x+2.8,31.75,32.65),.0,1,1,7)
    if hero:
        for x in np.arange(32.3,112,12.05): beam(M,'metal',(*W(x,-.2),33.15),(*W(x,1.5),32.5),.09,(112,119,125));tube(M,'metal',W(x,1.48),TER,33.1,.05,.05,6,(112,119,125),False)
    # glass lift tower
    x0,x1,t0,t1,zt=27.05,29.75,.25,2.7,37.15;q=[W(x0,t0),W(x1,t0),W(x1,t1),W(x0,t1)]
    for i in range(4):
        a,e=q[i],q[(i+1)%4];L=float(np.linalg.norm(e-a));d=(e-a)/L;nn=np.array([d[1],-d[0]]);M.quad('glassroof',(*a,TER),(*e,TER),(*e,zt),(*a,zt),(122,142,156));bx(M,'metal',a,d,nn,.2,.2,TER,zt,(112,120,127))
        if hero:
            for z in np.arange(31.2,zt,1.45): trim(M,'metal',(a+e)/2+nn*.02,d,nn,L,.05,z,z+.1,(128,136,143))
            trim(M,'metal',(a+e)/2+nn*.02,d,nn,.1,.05,TER,zt,(128,136,143))
    c=sum(q)/4;bx(M,'metal',c,U,V,x1-x0+.35,t1-t0+.35,zt,zt+.28,(104,112,119),True)
    c=W(74.8,15);bx(M,'cladding',c,U,V,4.6,4.8,36.9,39.5,(150,156,160));B.plant(M,Polygon([W(*r) for r in((36,6),(128,6),(125,16),(36,17))]),37.2,7,4,1.1)
    tube(M,'metal',W(3.6,1.2),TER,TER+8,.05,.04,6,(230,230,230))
# ---------- north side: wing with parking decks and the round car park ----------
CC=np.array([863.3,624.5]);RR=15.9;MET=(132,138,142);RAMP0,RAMP1=654.,641.
pt=lambda t,r=RR:CC+np.array([math.cos(t),math.sin(t)])*r
RAMP=Polygon([(854.5,654),(854.8,648),(855.5,644.3),(856.9,641),(857.6,638.6),(867.2,638.6),(865.9,641),(863.4,645),(862.2,648.7),(861.6,654)])
def rampz(x,n): t=np.clip((RAMP0-np.asarray(n,float))/(RAMP0-RAMP1),0,1);return 14.2+1.75*(t*.75+t*t*(3-2*t)*.25)
def terrain_n():
    """the height model holds the ramp as a lump and the stairwells beside it as pits: level ground here, the ramp is a deck of its own"""
    i0,j0=846-common.GX,632-common.GN;H=common._H[j0:j0+26,i0:i0+32];X,N=np.meshgrid(np.arange(846,878),np.arange(632,658))
    z=unary_union([RAMP.buffer(.5),box(851,637,870,647)]);w=np.clip(1-shapely.distance(z,shapely.points(X,N))/2.5,0,1);w=w*w*(3-2*w);H[:]=H*(1-w)+(14.1+.02*(N-640).clip(0,14))*w
ISLE=[Polygon([(799+x/16,700-y/16) for x,y in q]).buffer(.8).buffer(-.8) for q in(
 [(780,575),(830,590),(880,625),(888,740),(893,830),(905,900),(925,960),(850,1000),(760,1100),(540,1100),(60,1130),(30,1090),(60,1050),(400,965),(405,900),(420,840),(500,760),(640,690),(700,620)],
 [(1100,535),(1180,530),(1220,600),(1240,860),(1305,1000),(1305,1050),(1265,1085),(1240,1050),(1180,990),(1060,950),(1025,880),(1008,820),(1000,740),(1000,640),(1035,590)])]
PATH=LineString([(799+x/16,700-y/16) for x,y in((0,895),(190,870),(330,800),(450,690),(560,590),(640,480),(640,400),(620,320),(660,190),(760,70),(870,0))]).buffer(1.35,cap_style='flat')
NORTH=Polygon([(798,626),(806,622),(842,624),(848,622),(879,625),(885,625),(890,621),(903,621.5),(901,636),(897,664),(884,668),(878,676),(880,690),(868,701),(850,699),(842,690),(837,676),(834,668),(820,655),(798,646.5)])
EASTYARD=Polygon([(846,628),(879,626),(890,621),(903,621.5),(901,636),(897,664),(881,667),(876,655),(846,650)])      # paved, no lawn (orthophoto)
ROUND=Point(857,681.5).buffer(8.6)
def repave_north(g):
    yel=unary_union(ISLE+[PATH]).difference(RAMP);low=unary_union([g.kerbroad,ISLE[1].buffer(5),EASTYARD]).intersection(NORTH).difference(unary_union([yel,RAMP.buffer(.3),Point(*CC).buffer(RR+1.5),ROUND])).buffer(-.4).buffer(.4);o=[];hard={'klinker','slab','asphalt','asphalt2','cycle','setts','teglgul','tegl','teglgraa','concrete','klgul','klgraa','gravel'}
    for m,l,p in g.out:
        if m in hard or m not in('water','paint'):
            z=(NORTH if m in hard else EASTYARD).difference(ROUND);q=p.intersection(z);p=p.difference(z)
            for k,r,f in(('klgul',q.intersection(yel),.1),('klgraa',q.intersection(low),0),('klgraa',q.difference(unary_union([yel,low])),.1)):
                if not r.is_empty: o.append([k,f if m in hard or k=='klgul' else l if r is not None and f else 0,r])
        if not p.is_empty: o.append([m,l,p])
    g.out=o;g.kerbroad=g.kerbroad.difference(NORTH.difference(ROUND)).union(low).buffer(.03).buffer(-.03)
def arc(M,mat,t0,t1,z0,z1,col,r=RR,n=1,inside=False,uv=None):
    T=np.linspace(t0,t1,n+1)
    for a,b in zip(T,T[1:]):
        p,q=pt(a,r),pt(b,r);u0,u1=a*r,b*r;Q=[(*p,z0),(*q,z0),(*q,z1),(*p,z1)];t=[(u0,z0),(u1,z0),(u1,z1),(u0,z1)]
        if uv: t=[(y,x) for x,y in t]
        M.quad(mat,*(Q[::-1] if inside else Q),col,t[::-1] if inside else t)
def drum(s,M,hero):
    """round car park: brick below, ten rows of grey perforated metal above, drive-in over a ramp, road through the ground floor"""
    D=math.radians;BT=20.8;ZT=31.75;rn=random.Random(5);n=48 if hero else 16;A0,A1=D(1.5),D(186.);st_=(A1-A0)/n
    k=lambda a:A0+round((D(a)-A0)/st_)*st_
    ent=(k(76),k(112),16.05,19.75);gates=[(k(8),k(21),14.0,17.5),(k(160),k(173),14.0,17.5)]
    cuts=sorted([ent,*gates]);a=A0
    seg=lambda t0,t1:max(1,round((t1-t0)/st_))
    for t0,t1,z0,z1 in cuts:
        if t0>a+.001: arc(M,'brick',a,t0,13.4,BT,BR,n=seg(a,t0))
        arc(M,'brick',t0,t1,z1,BT,BR,n=seg(t0,t1))
        if z0>15: arc(M,'brick',t0,t1,13.4,z0,BR,n=seg(t0,t1))
        a=t1
    arc(M,'brick',a,A1,13.4,BT,BR,n=seg(a,A1))
    for t0,t1,z0,z1 in cuts: # dark rooms behind the openings
        dp=7. if z0>15 else 5.;DKC=(74,72,70);p0,p1,q0,q1=pt(t0),pt(t1),pt(t0,RR-dp),pt(t1,RR-dp)
        if not hero: arc(M,'metal',t0,t1,z0,z1,(30,31,33),RR-.25,seg(t0,t1));continue
        M.quad('concrete',(*q0,z0),(*q1,z0),(*q1,z1),(*q0,z1),DKC if z0>15 else (40,40,41))
        two(M,'brick',[(*p0,z0),(*q0,z0),(*q0,z1),(*p0,z1)],(128,100,76));two(M,'brick',[(*p1,z0),(*q1,z0),(*q1,z1),(*p1,z1)],(128,100,76))
        T=np.linspace(t0,t1,seg(t0,t1)+1)
        for u,v in zip(T,T[1:]):
            two(M,'concrete',[(*pt(u),z1),(*pt(v),z1),(*pt(v,RR-dp),z1),(*pt(u,RR-dp),z1)],(112,110,106))
            if z0>15: two(M,'concrete',[(*pt(u),z0),(*pt(v),z0),(*pt(v,RR-dp),z0),(*pt(u,RR-dp),z0)],(104,104,103))
    # metal: panels in ten rows, joints moved by half a panel from row to row
    h=(ZT-BT)/10;hole=(D(106),D(116.4),29.55,30.75)
    if hero:
        for j in range(10):
            z0,z1=BT+j*h,BT+(j+1)*h;i=-(j%2)
            while i<n:
                t0,t1=A0+max(i,0)*st_,A0+min(i+2,n)*st_;v=rn.uniform(.95,1.05);arc(M,'cladding',t0,t1,z0,z1,tuple(c*v for c in MET),n=seg(t0,t1),uv=1)
                if i>0: arc(M,'metal',t0-.0022,t0+.0022,z0,z1,(206,212,214),RR+.03)
                i+=2
            arc(M,'metal',A0,A1,z0-.03,z0+.035,(206,212,214),RR+.035,n)
        for o in range(2): t=hole[0]+o*(hole[1]-hole[0])/2;arc(M,'frame',t+.006,t+(hole[1]-hole[0])/2-.006,hole[2],hole[3],(206,216,222),RR+.05)
    else: arc(M,'cladding',A0,A1,BT,ZT,MET,n=n);arc(M,'frame',hole[0],hole[1],hole[2],hole[3],(200,210,216),RR+.05)
    arc(M,'metal',A0,A1,ZT,ZT+.14,(158,164,168),RR+.06,n);arc(M,'concrete',A0,A1,25.,ZT+.14,(176,174,168),RR-.4,n,True)
    # turning ramp to the roof deck, inner wall and the machines in the middle
    zr=lambda t:30.0-1.2*max(t,0);RI=8.;T=np.linspace(A0,A1,n+1)
    for a,b in zip(T,T[1:]):
        M.quad('metal',(*pt(a,RR-.4),ZT+.14),(*pt(a,RR+.06),ZT+.14),(*pt(b,RR+.06),ZT+.14),(*pt(b,RR-.4),ZT+.14),(158,164,168));M.quad('felt',(*pt(a,RI),zr(a)),(*pt(a,RR-.4),zr(a)),(*pt(b,RR-.4),zr(b)),(*pt(b,RI),zr(b)),(150,150,147))
        M.quad('concrete',(*pt(a,RI),25),(*pt(b,RI),25),(*pt(b,RI),30.9),(*pt(a,RI),30.9),(184,182,176));M.quad('concrete',(*pt(b,RI-.25),30.1),(*pt(a,RI-.25),30.1),(*pt(a,RI-.25),30.9),(*pt(b,RI-.25),30.9),(176,174,168));M.quad('metal',(*pt(a,RI-.25),30.9),(*pt(a,RI),30.9),(*pt(b,RI),30.9),(*pt(b,RI-.25),30.9),(196,196,192))
        M.add('felt',[(*CC,30.1),(*pt(a,RI-.2),30.1),(*pt(b,RI-.2),30.1)],[(0,1,2)],[(0,0),(1,0),(1,1)],(104,106,108),(0,0,1))
    E=(1,0),(0,1)
    bx(M,'cladding',(852.4,626.1),*E,7,4.4,24,30.9,(158,164,168),True)
    for c,w,d_,nx,ny in(((864.1,629.7),8.2,2.3,5,2),((862.2,625.3),7.8,2.3,5,2),((852.4,626.1),6.8,4.1,5,3)):
        bx(M,'metal',c,*E,w,d_,30.1,31.3,(222,222,216),True)
        if hero:
            for i in range(nx):
                for j in range(ny): tube(M,'metal',(c[0]-w/2+(i+.5)*w/nx,c[1]-d_/2+(j+.5)*d_/ny),31.3,31.42,.42,.42,10,(52,56,60))
    bx(M,'cladding',(869.,626.2),*E,3.6,3.,30.1,32.1,(120,126,130),True)
    sg=lambda t,z,w,h_,tx,l,o:s.signs.append([*pt(t,RR+o),z,math.cos(t),math.sin(t),w,h_,tx,l]);sg(D(94),20.25,5.6,.6,'PARKERINGSHUS',1,.27)
    if hero: # pier between in and out, boards
        t=D(93);p=pt(t,RR-.4);d=np.array([math.sin(t),-math.cos(t)]);f=pt(t,1)-CC;bx(M,'metal',p,d,f,.3,.3,16.05,19.75,(206,208,206));q=pt(D(86.5),RR-.05);d=np.array([math.sin(D(86.5)),-math.cos(D(86.5))]);f=pt(D(86.5),1)-CC
        q=pt(D(101.5),RR-.05);d=np.array([math.sin(D(101.5)),-math.cos(D(101.5))]);f=pt(D(101.5),1)-CC
        bx(M,'metal',q-d*.25,d,f,3.0,.16,18.75,19.6,(20,22,26),True);bx(M,'metal',q-d*-1.65,d,f,.75,.18,18.75,19.6,(24,74,160),True)
        for x,z,w,c in((-.9,19.32,1.4,(214,216,216)),(-.9,19.02,1.1,(214,216,216)),(.75,19.32,.35,(70,200,90)),(.75,19.02,.35,(214,60,50))):
            o=q+d*(x-.25)+f*.1;M.quad('frame',(*(o+d*w/2),z-.06),(*(o-d*w/2),z-.06),(*(o-d*w/2),z+.07),(*(o+d*w/2),z+.07),c)
        s.signs.append([*(q+d*1.65+f*.12),19.17,*f,.5,.6,'P',1])
        q=pt(D(114.5),RR);f=pt(D(114.5),1)-CC
        for r,c,o in((.38,(196,44,42),.06),(.28,(226,226,222),.08)): d=np.array([-f[1],f[0]]);P=[(*(q+f*o+d*math.cos(a)*r),18.4+math.sin(a)*r) for a in np.arange(12)*math.pi/6];M.add('frame',P,[(0,i,i+1) for i in range(1,11)],[(0,0)]*12,c,(*f,0))
        s.signs.append([*(q+f*.1),18.4,*f,.42,.17,'2,1 m',0])
def wing(s,M,hero,N):
    T=30.;PT=31.2;G=14.1;ZB=20.7
    M.flat('felt',N,T,(158,157,152))
    for a,e in B.edges(N):
        L=float(np.linalg.norm(e-a));d=(e-a)/L;n=np.array([d[1],-d[0]]);m=(a+e)/2;z0=13.3
        if L<.05 or m[1]>622 and 834<m[0]<842.3: continue
        cap=lambda x0,x1:trim(M,'metal',a+d*(x0+x1)/2,d,n,x1-x0,.16,PT-.06,PT+.08,(168,172,174))
        back=lambda x0,x1:M.quad('brick',(*(a+d*x1-n*.3),T),(*(a+d*x0-n*.3),T),(*(a+d*x0-n*.3),PT+.08),(*(a+d*x1-n*.3),PT+.08),(176,142,108))
        if n[1]>.8 and 847<m[0]<879: # inside the round part
            M.quad('brick',(*a,z0),(*e,z0),(*e,T),(*a,T),BR);continue
        if n[1]>.8 and (L>20 or 842<m[0]<847.5): # metal above two rows of windows
            w=6.3 if L>20 else L;c=int((L-1.5)//w) if L>20 else 1;op=[(w*i+.5,w*(i+1)-.5,z,y) for i in range(c) for z,y in((15.,17.5),(18.6,19.9))];x1=w*c if L>20 else L
            holed(M,'brick',BR,a,d,n,L,z0,ZB,op if hero else []);panel(M,'brick',a,d,n,x1,L,ZB,PT,0,BR)
            for i,r in enumerate(op):
                if hero: reveal(M,'brick',BR,a,d,n,r,r,.3)
                glaze(s,M,hero,a,d,n,r,.3,4,1,4 if r[2]<16 else 7,DK,(2+i%2,.13*i%1) if r[2]<16 else None)
            panel(M,'cladding',a,d,n,0,x1,ZB,PT-.3,.0,MET)
            if hero:
                for j,z in enumerate(np.linspace(ZB,PT-.3,11)):
                    panel(M,'metal',a,d,n,0,x1,z-.03,z+.03,.035,(206,212,214))
                    for x in np.arange(2.1*(.5+.5*(j%2)),x1,2.1):
                        if j<10: panel(M,'metal',a,d,n,x-.02,x+.02,z,z+1.02,.03,(206,212,214))
            panel(M,'metal',a,d,n,0,x1,PT-.3,PT,0,(120,126,131));cap(0,L);back(0,L)
            if L>20:
                sg=lambda x,z,w_,h_,t,l:s.signs.append([*(a+d*x+n*.14),z,*n,w_,h_,t,l]);sg(14.6,28.7,21.6,.95,'ODENSE BANEGÅRD CENTER',1);sg(4.1,23.35,1.5,.5,'DSB',1);sg(4.6,22.3,2.6,.5,'FYNBUS',1)
            continue
        if n[0]>.8 and L>3 or n[0]>.8 and m[0]>884: # east: brick with two dark gateways
            op=[r for r in((L-16.9,L-10.6,13.9,18.1),(L-8.6,L-3.4,13.9,18.1)) if r[0]>.2] if L>15 else [];holed(M,'brick',BR,a,d,n,L,z0,PT,op if hero else [])
            for r in op:
                if hero: reveal(M,'brick',BR,a,d,n,r,r,1.2)
                panel(M,'metal',a,d,n,*r,-1.2 if hero else .04,(44,47,51))
            cap(0,L);back(0,L);continue
        if n[0]<-.8 and L>8: # west: three fields of brick, pierced figure, entrance under white letters
            op=[(1.,5.8,14.1,17.1),(7.4,11.9,14.1,17.1)];holed(M,'brick',BR,a,d,n,L,z0,PT,op if hero else [])
            for i,r in enumerate(op):
                if hero: reveal(M,'brick',BR,a,d,n,r,r,.5)
                glaze(s,M,hero,a,d,n,r,.5,4,1,4,DK,(i+1,.3+.3*i))
            for x in(6.9,12.9): panel(M,'brick',a,d,n,x-.05,x+.05,17.5,PT,.02,BRD)
            f=lambda x,z:(*(a+d*x+n*.03),z);DD=(44,42,42);P=[f(9.9+math.cos(t)*.95,29.5+math.sin(t)*.95) for t in np.arange(14)*math.pi/7];M.add('metal',P,[(0,i,i+1) for i in range(1,13)],[(0,0)]*14,DD,(*n,0))
            for q in(1,-1): H=[(.12,21.),(.12,26.9),(.5,27.6),(1.2,27.9),(1.9,27.6),(2.35,26.8),(2.3,25.9),(1.7,24.2)];P=[f(9.9+q*x,z) for x,z in(H if q<0 else H)];k=[(0,i+1,i) for i in range(1,7)];M.add('metal',P,k if q>0 else [(x,z,y) for x,y,z in k],[(0,0)]*8,DD,(*n,0))
            s.signs.append([*(a+d*9.8+n*.14),17.6,*n,5.8,.5,'BANEGÅRD CENTER',1]);cap(0,L);back(0,L);continue
        if n[1]<-.5 and L>10: # towards the tracks
            holed(M,'brick',BR,a,d,n,L,z0,ZB,[]);panel(M,'cladding',a,d,n,0,L,ZB,PT,0,MET);cap(0,L);back(0,L)
            if hero: [panel(M,'metal',a,d,n,0,L,z-.03,z+.03,.03,(206,212,214)) for z in np.linspace(ZB,PT-.3,11)]
            continue
        M.quad('brick',(*a,z0),(*e,z0),(*e,PT),(*a,PT),BR);cap(0,L) if L>.6 else 0
    if hero:
        for i in range(11):
            for y0,y1 in((616.,621.3),(605.2,610.)):
                x=809.5+i*6.9+(0 if y0>610 else 1)
                if not 834<x<843 and x<884: M.flat('paint',Polygon([(x,y0),(x+.1,y0),(x-.15,y1),(x-.25,y1)]),T+.02,(228,228,222))
        a=np.array([835,622.2]);e=np.array([805.5,620.6]);L=np.linalg.norm(e-a);beam(M,'metal',(*a,PT+.75),(*e,PT+.75),.05,(150,156,160));[bx(M,'metal',a+(e-a)*t,(1,0),(0,1),.05,.05,PT,PT+.75,(150,156,160)) for t in np.arange(0,1,2/L)]
    M.quad('brick',(842.15,622.5,13.3),(834.9,622.25,13.3),(834.9,622.25,PT),(842.15,622.5,PT),BR)
    # stair tower: brick frame round a glass front
    a,e=np.array([841.,624.25]),np.array([834.4,623.9]);L=float(np.linalg.norm(e-a));d=(e-a)/L;n=np.array([d[1],-d[0]]);ZT=34.1;r=(.85,L-.85,14.1,28.6);holed(M,'brick',BR,a,d,n,L,13.3,ZT,[r] if hero else []);q=[a,e,e-n*7,a-n*7]
    for i in(1,2,3): u,v=q[i],q[(i+1)%4];M.quad('brick',(*u,13.3),(*v,13.3),(*v,ZT),(*u,ZT),BR)
    for i in range(4): u,v=q[i],q[(i+1)%4];beam(M,'metal',(*u,ZT),(*v,ZT),.18,(170,174,176))
    M.flat('felt',Polygon(q),ZT-.02,(90,92,94));bx(M,'cladding',sum(q)/4,d,n,1.6,1.4,ZT,ZT+.7,(190,192,192),True)
    if hero:
        reveal(M,'brick',BR,a,d,n,r,r,.55);w=(r[1]-r[0])/4
        for i in range(4):
            for j in range(6):
                z=14.1+j*14.5/6;c=a+d*(r[0]+w*(i+.5))-n*.53
                if j==0 and i in(1,2): pane(s,c,z,n,w,14.5/6,6,(120,128,134),i)
                else: pane(s,c,z,n,w,14.5/6,2,(120,128,134),i+j)
        bx(M,'metal',a+d*L/2+n*.4,d,n,r[1]-r[0],1.9,16.55,16.72,(70,76,82),True)
    else: panel(M,'glassroof',a,d,n,*r,.04,GLS)
RACKS=((829.5,635,645),(837.3,634.5,651),(842.8,635,658.5),(848.1,646,661),(852.6,646,660.5),(864.4,650.5,661),(867.9,648,662),(873.2,648,662))
LAMPS=((863.7,662),(871.2,666.7),(875.7,656.9),(876.2,645.4),(880.4,635.8),(829.3,645.7),(837.1,653.8),(853,661.2),(847.7,663.7),(828.4,660),(849.3,679.7),(856.4,688.3),(864.8,681),(857.6,672.7),(875.7,683.3),(876.2,676.1),(837.9,678.4),(839,687.3))
def forecourt(P,near,far):
    if tkey((860,645)) not in near: return
    zone=unary_union([box(826,625.5,882,668),EASTYARD,RAMP]).difference(box(800,600,827,668));R=random.Random(11)
    for k,L in P.I.items():
        if k in('lamp','rack','pbike','bush','tree','grassy','holly','bench','sign','cab','bollard','table','pot'): L[:]=[q for q in L if not(len(q)>2 and (zone.contains(Point(q[0],-q[2])) or k=='lamp' and any(math.hypot(q[0]-x,-q[2]-n)<4 for x,n in LAMPS)))]
    for k in('cyc','pbike','car','p_car','scooter'): 
        if k in P.I: P.I[k][:]=[q for q in P.I[k] if not(len(q)>2 and RAMP.buffer(.6).contains(Point(q[0],-q[2])))]
    print('obc: on the ramp',{k for k,L in P.I.items() for q in L if len(q)>2 and RAMP.contains(Point(q[0],-q[2]))})
    P.I['tree'][:]=[q for q in P.I['tree'] if not box(806,621,850,634).union(box(857,598,886,607)).contains(Point(q[0],-q[2]))]   # none there in the orthophoto
    zg=lambda x,n:float(dtm(x,n))+.1
    P.solid.append(RAMP);put=P.put;P.put=lambda k,p,*a,**kw: False if k in('rack','pbike') and RAMP.contains(Point(p)) else put(k,p,*a,**kw)
    for x,n0,n1 in RACKS:
        for n in np.arange(n0,n1,.95): P.I['rack'].append([round(x,2),round(zg(x,n),2),round(-n,2),0,1,0])
        for n in np.arange(n0,n1,.475):
            if R.random()<.8: P.I['pbike'].append([round(x+R.uniform(-.12,.12),2),round(zg(x,n),2),round(-n,2),round(R.choice((0,math.pi))+R.uniform(-.1,.1),3),1,R.randrange(6)])
        P.solid.append(box(x-.9,n0-.3,x+.9,n1+.3))
    for x,n in LAMPS:
        z=zg(x,n);M=near.get(tkey((x,n)));F=far.get(tkey((x,n)));BL=(84,104,118)
        if M is None: continue
        tube(F,'metal',(x,n),z-.1,z+4.9,.07,.055,6,BL,False);tube(M,'metal',(x,n),z,z+.9,.1,.1,8,BL);tube(F,'frame',(x,n),z+4.9,z+5.12,.2,.46,10,(226,228,222));tube(F,'metal',(x,n),z+5.12,z+5.18,.52,.5,10,(176,184,188));P.solid.append(Point(x,n).buffer(.12));P.I['lamp'].append([round(x,2),round(z,2),round(-n,2),0,.01,1])
    for x,n in((853.7,655.5),(853.8,658),(854,660.5),(862.7,655.5),(862.9,658),(863.2,660.3),(866,663.9),(868.4,665.6),(874.4,660),(875,654),(875.4,649),(851,662.6)): z=zg(x,n);M=near[tkey((x,n))];tube(M,'metal',(x,n),z,z+.95,.07,.065,8,(40,44,48));P.solid.append(Point(x,n).buffer(.08))
    # ramp: brick side walls with a pale coping and a steel rail, lane lines
    for side_,W_ in((0,[(854.5,654),(854.8,648),(855.5,644.3),(856.9,641),(857.5,639.3)]),(1,[(861.6,654),(862.2,648.7),(863.4,645),(865.9,641),(866.9,639.8)])):
        c=np.array(shapely.segmentize(LineString(W_),1.6).coords)
        for a,e in zip(c,c[1:]):
            if side_: a,e=e,a
            # outside lies to the right when walking south on the west side... keep both faces
            L=float(np.linalg.norm(e-a));d=(e-a)/L;n=np.array([d[1],-d[0]]);M=near[tkey(a)];F=far[tkey(a)];za,ze=float(rampz(*a))+.1,float(rampz(*e))+.1;h=.85;o=n*.15
            for g,col in((o,BR),(-o,BR)): two(F,'brick',[(*(a+g),13.6),(*(e+g),13.6),(*(e+g),ze+h),(*(a+g),za+h)],col)
            two(F,'concrete',[(*(a+o*1.3),za+h),(*(e+o*1.3),ze+h),(*(e-o*1.3),ze+h),(*(a-o*1.3),za+h)],(196,192,184));beam(M,'metal',(*a,za+h+.35),(*e,ze+h+.35),.055,(150,156,160));bx(M,'metal',a,d,n,.05,.05,za+h,za+h+.35,(150,156,160));P.solid.append(LineString([a,e]).buffer(.15))
        two(near[tkey(c[0])],'brick',[(c[0][0]-.15,654,13.8),(c[0][0]+.15,654,13.8),(c[0][0]+.15,654,15.15),(c[0][0]-.15,654,15.15)],BR)
    c=np.array(shapely.segmentize(LineString([(858.1,654),(858.4,648.5),(859.4,644.6),(862,640)]),1.5).coords);M=near[tkey((858,648))]
    for a,e in zip(c,c[1:]):
        d=(e-a)/np.linalg.norm(e-a);o=np.array([-d[1],d[0]])*.07;q=[(*(v),float(rampz(*v))+.125) for v in(a-o,e-o,e+o,a+o)];M.quad('paint',*q,(232,232,228))
def obc(s,b,M,hero):
    b.minh=9.;S,up,N,rot=B.obc_parts();south(s,M,hero,S);B.obc_hall(s,b,M,hero);wing(s,M,hero,N);drum(s,M,hero)
    if hero: # names on the shelters and the two words on the brick wall
        sg=lambda p,n,z,w,h,t,l:s.signs.append([*p,z,*n,w,h,t,l])
        for c,a,k,_ in SHELTER: u,f=frame(a,k);z=zs(c,k);sg(np.array(c)-f*.47,f,z+2.2,2.3,.2,'Odense Ban\u0435gård',1) # the e is a look-alike letter: signs.js drops names that equal a measured sign within 32 m
        for x,z,w,t in((51.,22.95,1.5,'DSB'),(51.,21.6,2.7,'FYNBUS')): sg(W(x+w/2,-.1),-V,z,w,.5,t,0)
# ---------- the stop ----------
SHELTER=[((825.6,489.05),.068,1,0),((836.45,489.95),.068,1,1),((843.5,490.35),.068,1,0),((826.25,479.2),.055,0,0),((837.2,480.05),.06,0,1)]   # centre, direction, side (1 north), with information wall
def frame(a,k): u=np.array([math.cos(a),math.sin(a)]);v=np.array([-u[1],u[0]]);return u,(-v if k else v)   # f looks at the track
def zs(c,k): return float(LF[k](*c))+.1
def two(M,mat,P,col): M.quad(mat,*P,col);M.quad(mat,*P[::-1],col)
def shelter(M,F,c,a,k,info):
    """steel frames open to the track: upright slabs at the back bend into arms that carry a glass roof; glass back and ends, oak seats"""
    u,f=frame(a,k);c=np.array(c);z=zs(c,k);L=5.7;q=lambda x,y,h:(*(c+u*x+f*y),z+h);BK=-.78;FT=.98;hb,hf=2.52,2.86;rz=lambda y:hb+(hf-hb)*(y-BK)/(FT-BK)
    X=[-L/2+.05,-.97,.97,L/2-.05]
    for x in X:
        p=c+u*x;bx(F,'metal',p+f*(BK+.13),u,f,.1,.34,z-.1,z+hb-.1,ST);beam(M,'metal',q(x,BK+.02,rz(BK)-.14),q(x,FT,rz(FT)-.05),.1,ST);beam(M,'metal',q(x,BK+.05,hb-.45),q(x,BK+.45,rz(BK+.45)-.1),.1,ST)
    for y,w in((BK,.17),(FT,.15)): beam(F,'metal',q(-L/2-.05,y,rz(y)-.02),q(L/2+.05,y,rz(y)-.02),w,(38,41,45))
    for x in(-L/2-.04,L/2+.04): beam(M,'metal',q(x,BK,rz(BK)-.02),q(x,FT,rz(FT)-.02),.12,ST)
    F.quad('railglass',*([q(-L/2,BK,rz(BK)),q(L/2,BK,rz(BK)),q(L/2,FT,rz(FT)),q(-L/2,FT,rz(FT))]),(206,222,228))
    for i in range(30): x=-L/2+.1+i*(L-.2)/29;two(M,'frame',[q(x-.035,BK+.08,rz(BK+.08)-.01),q(x+.035,BK+.08,rz(BK+.08)-.01),q(x+.035,FT-.08,rz(FT-.08)-.01),q(x-.035,FT-.08,rz(FT-.08)-.01)],(214,222,224))   # white stripes in the roof glass
    def glass(a_,b_): # upright pane from a_ to b_ (x,y) with two frosted bands
        F.quad('railglass',q(*a_,.12),q(*b_,.12),q(*b_,2.14),q(*a_,2.14),(160,178,184))
        for h0,h1 in((.86,.98),(1.42,1.54)): two(M,'railglass',[q(*a_,h0),q(*b_,h0),q(*b_,h1),q(*a_,h1)],(240,244,244))
    for x0,x1 in zip(X,X[1:]):
        if info and x0==X[0]: continue
        glass((x0+.06,BK+.06),(x1-.06,BK+.06))
    for x in(X[0],X[3]): glass((x,BK+.32),(x,BK+1.32));bx(M,'metal',c+u*x+f*(BK+1.34),u,f,.05,.05,z,z+2.14,ST)
    bx(M,'metal',c+f*(BK+.2),u,f,L-.2,.1,z+2.14,z+2.46,(30,33,36),True)
    def seat(x,w):
        for y in(-.16,0,.16): bx(M,'wood',c+u*x+f*(BK+.62+y),u,f,w,.13,z+.43,z+.48,OAK,True)
        for e in(-w/2+.15,w/2-.15): bx(M,'metal',c+u*(x+e)+f*(BK+.62),u,f,.06,.42,z,z+.43,ST)
    if info:
        x=(X[0]+X[1])/2;p=c+u*x+f*(BK+.2);bx(F,'metal',p,u,f,1.86,.42,z,z+2.3,(52,55,60));P_=lambda x0,x1,y0,y1,col,m='frame':M.quad(m,*([(*(p+u*(x0 if k else x1)+f*.22),z+y0),(*(p+u*(x1 if k else x0)+f*.22),z+y0),(*(p+u*(x1 if k else x0)+f*.22),z+y1),(*(p+u*(x0 if k else x1)+f*.22),z+y1)]),col)
        P_(-.78,-.12,.95,2.0,(214,216,212));P_(.12,.78,1.5,1.98,(26,34,52));P_(.2,.72,.98,1.36,(178,40,38));seat(0,1.5);seat(1.9,1.5)
        for i in range(7): P_(-.72,-.18,1.86-i*.12,1.9-i*.12,(120,122,122),'paint')
    else: seat(-1.9,1.5);seat(1.9,1.5)
def bench(M,c,a,k):
    """wooden bench with a back that leans"""
    u,f=frame(a,k);c=np.array(c);z=zs(c,k);WD=(138,122,106)
    for i in range(4): bx(M,'wood',c+f*(-.18+i*.13),u,f,2.1,.1,z+.43,z+.47,WD,True)
    for i in range(4): y=.55+i*.11;beam(M,'wood',(*(c-u*1.05-f*(.27+i*.045)),z+y),(*(c+u*1.05-f*(.27+i*.045)),z+y),.075,WD)
    for x in(-.8,.8):
        bx(M,'metal',c+u*x,u,f,.07,.42,z+.36,z+.43,ST);bx(M,'metal',c+u*x-f*.05,u,f,.08,.1,z,z+.4,ST);beam(M,'metal',(*(c+u*x-f*.24),z+.4),(*(c+u*x-f*.44),z+.95),.05,ST);beam(M,'metal',(*(c+u*x*1.3-f*.3),z+.66),(*(c+u*x*1.3+f*.22),z+.66),.045,ST)
def pole(M,c,z,h,col=(52,56,61),r=.15): tube(M,'metal',c,z-.2,z+h,r,r*.9,12,col);tube(M,'metal',c,z,z+.06,r+.14,r+.14,12,(70,74,78))
POLES=((814.6,489.35),(815.1,478.3),(848.3,491.2),(848.5,480.35))
def stop(P,near,far):
    NR=lambda p:near[tkey(p)] if tkey(p) in near else None
    if NR((830,485)) is None or tkey((850,485)) not in near: return
    zone=unary_union([DK_[0],DK_[1]]).buffer(.6)
    for k,L in P.I.items(): # what the general rules put on the platforms goes; the trees are measured and stay
        if k in('bench','bin','lamp','rack','pbike','sign','busstop','bush','cab','holly','pot','table','bollard','signal','grassy'): L[:]=[q for q in L if not(len(q)>2 and zone.contains(Point(q[0],-q[2])))]
        if k=='tree':
            for q in L:
                if zone.contains(Point(q[0],-q[2])): q[4]=min(q[4],.62);q[1]=round(float(LF[1 if -q[2]>485 else 0](q[0],-q[2]))+.05,2)
        if k=='busstop':
            for q in L:
                if BUS.contains(Point(q[0],-q[2])) and -q[2]>496: q[2]=round(q[2]-3.4,2)
        if k in('cover','drain'): L[:]=[q for q in L if not(len(q)>2 and Point(q[0],-q[2]).within(zone.buffer(-.4)))]
    P.solid[:]=[q for q in P.solid if q.area>9 or not zone.contains(q.centroid)]
    for c,a,k,i in SHELTER:
        u,f=frame(a,k);c=np.array(c);shelter(NR(c),far[tkey(c)],c,a,k,i);P.solid.append(Polygon([c+u*x+f*y for x,y in((-2.8,-.75),(2.8,-.75),(2.8,-.1),(-2.8,-.1))]))
        for x in(0.,): q=c+u*x;P.I['lamp'].append([round(q[0],2),round(zs(c,k),2),round(-q[1],2),0,.01,1])
    for c,a,k in(((817.6,489.0),.068,1),((818.4,478.75),.055,0),((844.,480.45),.06,0)): bench(NR(c),c,a,k);P.solid.append(Point(c).buffer(.8))
    for c,k in(((821.4,489.1),1),((847.3,490.9),1),((822.1,479.0),0),((841.2,480.25),0)): z=zs(c,k);M=NR(c);tube(M,'metal',c,z,z+.95,.25,.25,12,(58,61,65));tube(M,'metal',c,z+1.,z+1.04,.26,.26,12,(40,43,46));tube(M,'metal',c,z+.9,z+1.0,.2,.2,8,(18,19,20),False);P.solid.append(Point(c).buffer(.3))
    # platform edges: grey granite blocks with a pale line of slabs, guide strip for the blind
    for k in(0,1):
        e=side(k,X0_,X1_,EDGE,.9);i1=side(k,X0_,X1_,EDGE+.34,.9);g0,g1=(side(k,X0_,X1_,EDGE+o,.9) for o in(.62,.72));h0,h1=(side(k,808,852,EDGE+o,.9) for o in(1.02,1.42));zt=lambda q,o=.0:float(LF[k](*q))+.1+o
        for j in range(len(e)-1):
            a,b=e[j],e[j+1];c,d=i1[j],i1[j+1];M=NR(a)
            if M is None: continue
            col=(150,150,148) if j%2 else (138,138,137);F=far[tkey(a)];o=1 if k else -1;q=[(*a,float(dtm(*a))+.02),(*b,float(dtm(*b))+.02),(*b,zt(b,.015)),(*a,zt(a,.015))];F.quad('granite',*(q if k else [q[1],q[0],q[3],q[2]]),tuple(v*.78 for v in col))
            q=[(*a,zt(a,.015)),(*b,zt(b,.015)),(*d,zt(d,.015)),(*c,zt(c,.015))];M.quad('granite',*(q if k else q[::-1]),col)
            q=[(*g0[j],zt(g0[j],.012)),(*g0[j+1],zt(g0[j+1],.012)),(*g1[j+1],zt(g1[j+1],.012)),(*g1[j],zt(g1[j],.012))];M.quad('granite',*(q if k else q[::-1]),(196,198,198))
        for j in range(len(h0)-1):
            q=[(*v,zt(v,.012)) for v in(h0[j],h0[j+1],h1[j+1],h1[j])];M=NR(h0[j]);M.quad('granite',*(q if k else q[::-1]),(158,160,162))
            for r in(.14,.38,.62,.86): # raised ribs of the guide strip
                x0,x1=h0[j]+(h1[j]-h0[j])*(r-.05),h0[j+1]+(h1[j+1]-h0[j+1])*(r-.05);y0,y1=h0[j]+(h1[j]-h0[j])*(r+.05),h0[j+1]+(h1[j+1]-h0[j+1])*(r+.05);q=[(*v,zt(v,.02)) for v in(x0,x1,y1,y0)];M.quad('granite',*(q if k else q[::-1]),(126,128,130))
    # back of the south platform: low wall and a fence of flat upright bars
    b=side(0,X0_,X1_,EDGE+DEP[0],1.45)
    for a,e in zip(b,b[1:]):
        M=NR(a);L=float(np.linalg.norm(e-a));d=(e-a)/L;n=np.array([d[1],-d[0]]);za,ze=float(LF[0](*a))+.1,float(LF[0](*e))+.1;far[tkey(a)].quad('granite',(*a,za-.5),(*e,ze-.5),(*e,ze+.02),(*a,za+.02),(150,150,148))
        if a[0]>851: continue
        m=(a+e)/2-n*.1;z=(za+ze)/2;bx(M,'metal',m,d,n,L,.05,z+1.05,z+1.1,ST,True);bx(M,'metal',m,d,n,L,.04,z+.1,z+.14,ST,True);bx(M,'metal',a-n*.1,d,n,.07,.07,z,z+1.1,ST);P.solid.append(LineString([a-n*.1,e-n*.1]).buffer(.08))
        for x in np.arange(.12,L,.12): p=a+d*x-n*.1;two(M,'metal',[(*(p-d*.009-n*.02),z+.14),(*(p+d*.009+n*.02),z+.14),(*(p+d*.009+n*.02),z+1.05),(*(p-d*.009-n*.02),z+1.05)],ST)
    # poles of the overhead line at both ends, with cross wires and the hanging displays
    for i,c in enumerate(POLES):
        k=1-i%2;z=float(dtm(*c))+.1;pole(far[tkey(c)],c,z,8.4);P.solid.append(Point(c).buffer(.25));u,f=frame(.066,k);c=np.array(c);M=NR(c)
        for w in(7.0,): beam(M,'metal',(*(c-f*.9),z+w-.25),(*(c+f*2.9),z+w+.5),.07,ST)
        if i<2: # display
            p=c+f*1.5;beam(M,'metal',(*c,z+3.65),(*(c+f*2.5),z+3.65),.13,ST);bx(M,'metal',p,f,u,1.7,.2,z+3.02,z+3.45,(24,26,29),True);[beam(M,'metal',(*(p+f*x),z+3.45),(*(p+f*x),z+3.65),.05,ST) for x in(-.6,.6)]
            for sg in(1,-1):
                for y in(3.13,3.28): q=[(*(p+f*x+u*sg*.106),z+h) for x,h in((-.75,y),(.4,y),(.4,y+.07),(-.75,y+.07))];M.quad('frame',*(q if (f[0]*-u[1]*sg+f[1]*u[0]*sg)*-1>0 else q[::-1]),(216,206,170))
        tube(M,'metal',c,z+.9,z+1.45,.18,.18,10,(30,70,120),False) if i in(0,1) else None
    for a,b in((0,1),(2,3)):
        p,q=np.array(POLES[a]),np.array(POLES[b]);zp=float(dtm(*p))+7.3;n_=6;T=np.linspace(0,1,n_+1);Q=[(*(p+(q-p)*t),zp-1.05*4*t*(1-t)) for t in T]
        for v,w in zip(Q,Q[1:]): wire(NR(p),v,w,.02)
        for t in(line(0),line(1)): x=t.intersection(LineString([p,q])).coords[0];r=np.linalg.norm(np.array(x)-p)/np.linalg.norm(q-p);wire(NR(x),(*x,zp-1.05*4*r*(1-r)),(*x,float(dtm(*x))+5.7),.02)
    # red ring sign of the light rail
    c=np.array((855.6,491.2));M=NR(c);z=float(dtm(*c))+.1;u,f=frame(.066,1);RD=(196,44,42);tube(M,'metal',c,z,z+3.5,.07,.07,10,ST);P.solid.append(Point(c).buffer(.15));R=[(math.cos(t),math.sin(t)) for t in np.arange(0,16)*math.pi/8]
    for (a0,b0),(a1,b1) in zip(R,R[1:]+R[:1]): beam(M,'metal',(*(c+f*a0*.27),z+4.15+b0*.36),(*(c+f*a1*.27),z+4.15+b1*.36),.13,RD)
    bx(M,'metal',c,f,u,.68,.13,z+3.5,z+3.62,RD,True)
def extra(P,near,far): tracks(P.osm);stop(P,near,far);forecourt(P,near,far)
CUSTOM={B.OBC:obc};SKIP={6220133644,6220133645,6220133646,6220133647,6220133648}
