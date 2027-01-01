"""Odense harbour: water level, quays, piers, bridges, boats, ground. Buildings are in lm_harbour_b.py.
Looks follow photos from Wikimedia Commons (Category:Odense Havn). Positions of boats, cranes' jibs, heaps and containers are ESTIMATED."""
import math,random,numpy as np,shapely,common
from common import *
from landmarks import bx,beam
from meshio import Mesh,tri
ZW=.05                                # water level, metres DVR90: the height survey shows 0.0 - 0.05 in the basins
CANAL=6478937;BYENS,SILO,DOM=220473686,220475961,436375472
CORTEN=(122,74,50);RUST=(104,64,46);CONC=(168,164,156);GRAN=(150,148,144);TIM=(132,112,92);DARK=(52,54,58);WHITE=(236,236,232)
ZONE=Polygon([(40,1060),(300,1060),(300,985),(640,1040),(700,1100),(706,1400),(700,1480),(640,1640),(590,1740),(440,1912),(360,1912),(345,1800),(322,1660),(240,1625),(150,1600),(40,1600)])
NAT=Polygon([(140,1462),(300,1630),(350,1700),(362,1800),(345,1860),(345,2100),(-300,2100),(-300,1462)])  # natural banks, no quay wall
_o={}
def obj(i):
    if not _o: _o.update({o['id']:o for o in load_osm() if o['id'] in IDS or o['t'].get('man_made')=='bridge'})
    return _o.get(i)
IDS={CANAL,BYENS,SILO,DOM,1067545815,1067546757,1067546758,1067546756,392298861,332388757,332388758,332388759,392310469,614864823,487162563,1126484700,1126484698,614873484,1133425985,1133425986,1133425987,1133425988,1133425989,392310463,851942548,851942550,851942549,392304761,392304762,392298852,392298870,1126952014,1126952015,1126952016,1126952017,1126952018,134019071,134019131,1131557817}
def poly(i): o=obj(i);return poly_of(o) if o else Polygon()
def line(i): o=obj(i);return LineString(o['g']) if o else LineString()
_w=None
def water():
    global _w
    if _w is None: _w=poly(CANAL).intersection(box(-120,1000,800,2250));shapely.prepare(_w)
    return _w
# ---------- terrain: level quays with a sharp edge instead of the survey's two metre slope ----------
def terrain():
    from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as gf
    x0,n0,x1,n1=30,1040,720,1990;i0,j0=x0-GX,n0-GN;H=common._H;S=H[j0:j0+n1-n0,i0:i0+x1-x0];gx,gn=np.meshgrid(np.arange(x0,x1),np.arange(n0,n1));W=shapely.contains_xy(water(),gx,gn);N=shapely.contains_xy(NAT,gx,gn)
    dl=edt(~W);dw=edt(W);good=(~W)&(dl>3.2)&(S>.9);ij=edt(~good,return_distances=False,return_indices=True);F=S[ij[0],ij[1]];F=gf(F,2.5);m=((W&(dw<4.5))|(~W&(dl<=3.2)))&~N;S[m]=F[m]
    # the survey reads the open water as 0; the fixed level replaces the percentile rule of surfaces.py for this basin
    import surfaces;G=surfaces.Ground
    if not hasattr(G,'_hb'):
        b=G._hb=G.build
        def build(g):
            for o in g.osm: # bright cast concrete in the map is drawn as concrete slabs
                if o['t'].get('surface')=='concrete' and 'g' in o and ZONE.contains(Point(o['g'][0])): o['t']={**o['t'],'surface':'paving_stones'}
            b(g);g.waterlv=[(p,ZW if p.area>2e4 and p.intersects(ZONE) else z) for p,z in g.waterlv]
        G.build=build
# ---------- ground ----------
def surf(osm):
    from surfaces import width,DRIVE
    K=[];Z=ZONE
    for o in osm: # what the map already describes keeps its own surface
        t=o['t'];h=t.get('highway')
        if 'g' not in o or not LineString(o['g']).intersects(Z): continue
        g=o['g'];cl=len(g)>3 and (g[0]==g[-1]).all()
        if h and not(cl and t.get('area')=='yes'):
            if num(t.get('layer'),0)>=0 and h not in('steps','corridor'): K.append(LineString(g).buffer(width(t)/2+(2.3 if h in DRIVE and ('sidewalk' in t or 'sidewalk:both' in t) else 0),cap_style='flat'))
        elif cl and o['id'] not in(392298852,1131557817,220473686) and (h or t.get('leisure') in('park','garden','playground','pitch','fitness_station') or t.get('landuse') in('grass','flowerbed') or t.get('amenity')=='parking'): K.append(Polygon(g).buffer(0))
    K=unary_union(K);W=water();O=[];put=lambda m,p:O.append((m,p))
    # sports and play areas on Byens Oe; sand for beach and volleyball
    for i in(851942548,851942550): put('gravel',poly(i))
    put('asphalt',poly(851942549));put('rubber',poly(392304762));put('rubber',poly(392304761).buffer(-1));put('rubber',unary_union([poly(134019071),poly(134019131)]))
    b=poly(487162563)
    if not b.is_empty: put('wood',b.union(poly(1126484700)).union(poly(1126484698)))
    put('wood',poly(1067545815).difference(W))
    # granite and concrete strip along the edge, then yards
    isl={k:poly(k) for k in(BYENS,SILO,DOM)};strip=W.buffer(6.5).difference(W)
    put('slab',isl[DOM].difference(K));put('slab',strip.intersection(isl[BYENS]).difference(K));put('slab',strip.intersection(isl[SILO]).difference(K));put('asphalt',isl[SILO].difference(K))
    by=isl[BYENS].difference(K);put('asphalt',by.intersection(Polygon([(222,1180),(300,1180),(430,1215),(300,1450),(215,1410)])))
    west=Polygon([(66,1240),(70,1205),(84,1175),(110,1149),(143,1152),(147,1460),(69,1456)]);put('slab',strip.intersection(west).difference(K));put('gravel',west.difference(K).difference(W))
    sq=Polygon([(556,1115),(596,1088),(632,1115),(655,1130),(620,1205),(583,1240),(560,1240),(508,1240),(540,1178)]);put('slab',sq.difference(W).difference(K))
    east=Polygon([(398,1795),(450,1738),(537,1480),(560,1440),(575,1452),(545,1525),(530,1600),(460,1850),(400,1900),(355,1905)]);put('slab',strip.intersection(east).difference(K));put('asphalt',east.difference(W).difference(K))
    yard=Polygon([(535,1530),(560,1528),(640,1560),(608,1660),(598,1690),(540,1780),(462,1860),(490,1763)]);put('asphalt',yard.difference(K))
    put('slab',strip.intersection(Polygon([(530,1480),(632,1305),(680,1330),(560,1500)])).difference(K))
    put('slab',Polygon([(565,1452),(600,1385),(692,1415),(648,1540),(548,1510)]).difference(K).difference(Polygon([(600,1440),(655,1460),(640,1420),(615,1412)])))
    return [(m,p) for m,p in O if not p.is_empty]
# ---------- helpers ----------
class Ctx:
    """near and far meshes with a safe lookup, ground heights, and the riding lines that must stay free"""
    def __init__(s,P,near,far): s.P,s.n,s.f=P,near,far;s.W=water();s.R=random.Random(11);s.void=Mesh()
    def N(s,p):
        from surfaces import tkey
        return s.n.get(tkey(p),s.void)
    def F(s,p):
        from surfaces import tkey
        return s.f.get(tkey(p),s.void)
    def z(s,p): return float(s.P.g.h(p[0],p[1],True)[0])+.1
    def clear(s,g,m=1.15): return not any(s.P.wl[i].distance(g)<m for i in s.P.wt.query(g.buffer(m))) and not len(s.P.bt.query(g,predicate='intersects'))
    def solid(s,g,m=1.0):
        if not s.clear(g,m) or s.W.intersects(g): return False
        s.P.solid.append(g);return True
def V(*a): return np.array(a,float)
def ax(a): u=V(math.cos(a),math.sin(a));return u,V(-u[1],u[0])
def face(M,mat,P,col,out,uv=None):
    """flat polygon fan, turned so that it faces `out`"""
    P=np.asarray(P,float);n=np.cross(P[1]-P[0],P[2]-P[0])
    if n@np.asarray(out,float)<0: P=P[::-1]
    u=P[1]-P[0];u=u/max(np.linalg.norm(u),1e-9);n=np.cross(u,P[2]-P[0]);v=np.cross(n/max(np.linalg.norm(n),1e-9),u);M.add(mat,P,[(0,i,i+1) for i in range(1,len(P)-1)],np.c_[(P-P[0])@u,(P-P[0])@v],col)
def cyl(M,mat,c,r,z0,z1,col,n=12,r1=None,cap=True):
    r1=r if r1 is None else r1;t=np.arange(n+1)/n*2*math.pi;d=np.c_[np.cos(t),np.sin(t)];a=np.c_[c+d*r,np.full(n+1,z0)];b=np.c_[c+d*r1,np.full(n+1,z1)];P=np.r_[a,b];k=(r-r1)/max(z1-z0,1e-6)
    M.add(mat,P,[f for i in range(n) for f in((i,i+1,n+2+i),(i,n+2+i,n+1+i))],np.r_[np.c_[t*r,t*0+z0],np.c_[t*r,t*0+z1]],col,np.tile(np.c_[d,np.full(n+1,k)]/math.hypot(1,k),(2,1)))
    if cap and r1>.01: M.add(mat,b[:n],[(0,i,i+1) for i in range(1,n-1)],b[:n,:2],col)
def rail(C,pts,h=1.05,z=None,col=DARK,step=1.7,wires=3):
    """railing with thin steel wires"""
    l=LineString(pts);n=max(1,round(l.length/step));Q=[V(*l.interpolate(i/n,True).coords[0]) for i in range(n+1)]
    for i,q in enumerate(Q):
        g=C.z(q) if z is None else z;bx(C.N(q),'metal',q,(1,0),(0,1),.07,.07,g-.1,g+h,col)
        if i<n:
            w=Q[i+1];g2=C.z(w) if z is None else z;beam(C.N(q),'metal',(*q,g+h),(*w,g2+h),.06,col)
            for k in range(wires): u=h*(k+.7)/(wires+.6);beam(C.N(q),'metal',(*q,g+u),(*w,g2+u),.014,(120,122,124))
def stripe(C,a,b,w,col=(232,232,226),lift=.125):
    """painted line on paving"""
    a,b=V(*a),V(*b);L=np.linalg.norm(b-a)
    if L<.1: return
    d=(b-a)/L;n=V(-d[1],d[0])*w/2;k=max(1,int(L/2.5))
    for i in range(k):
        p,q=a+(b-a)*i/k,a+(b-a)*(i+1)/k;c=[p-n,q-n,q+n,p+n];C.N(p).quad('paint',*[(*e,float(C.P.g.h(*e,True)[0])+lift) for e in c],col)
# ---------- quay walls ----------
def kind(m):
    x,n=m
    if n<1105 or NAT.contains(Point(m)): return None
    if x<148: return 'conc'
    if n<1193 and x<425: return 'prom'
    if poly(DOM).buffer(1).contains(Point(m)): return 'gran'
    if poly(BYENS).buffer(1).contains(Point(m)): return 'pile'
    if poly(SILO).buffer(1).contains(Point(m)): return 'conc' if x>395+(1632-n)*.28 else 'pile'
    if poly(487162563).buffer(.5).contains(Point(m)): return 'hull'
    if n<1245: return 'gran'
    return 'pile' if n<1490 else 'conc'
def quays(C):
    W=C.W;cnt=0
    for r in[W.exterior,*W.interiors]:
        c=np.array(r.coords)
        for a,b in zip(c,c[1:]):
            L=np.linalg.norm(b-a)
            if L<.3 or max(a[1],b[1])>1995 or min(a[1],b[1])<1040: continue
            d=(b-a)/L;n=V(d[1],-d[0]);m=(a+b)/2
            if not W.contains(Point(m+n*.2)): n=-n
            k=kind(m)
            if not k: continue
            col={'pile':RUST,'prom':RUST,'conc':(150,146,138),'gran':(136,134,130),'hull':(58,60,64)}[k];ns=max(1,round(L/3))
            for i in range(ns):
                p,q=a+(b-a)*i/ns,a+(b-a)*(i+1)/ns;zp,zq=C.z(p),C.z(q);face(C.F(p),'concrete' if k!='gran' else 'granite',[(*(p+n*.03),ZW-.5),(*(q+n*.03),ZW-.5),(*(q+n*.03),zq),(*(p+n*.03),zp)],col,(*n,0))
                M=C.N(p);mm=(p+q)/2;e=np.linalg.norm(q-p);zt=(zp+zq)/2;up=.34 if k=='prom' else .1
                w,cm,cc={'pile':(.5,'steel',(96,62,48)),'prom':(.34,'concrete',CORTEN),'conc':(.6,'granite',(178,174,166)),'gran':(.7,'granite',(186,182,174)),'hull':(.3,'wood',(120,96,74))}[k]
                bx(M,cm,mm+n*(.14-w/2),d,n,e+.02,w,zt-.3,zt+up,cc,True)
                if k in('pile','prom'): # sheet piling
                    t=0;P=[]
                    while t<e-.01: P+=[(t,.06),(t+.4,.06),(t+.55,.3),(t+.95,.3)];t+=1.1
                    P=[(min(x,e),o) for x,o in P]+[(e,.06)];xs=[p+d*x+n*(o-(.2 if k=='pile' else 0)*0) for x,o in P]
                    for u,v in zip(xs,xs[1:]):
                        if np.linalg.norm(v-u)>.02: face(M,'concrete',[(*u,ZW-.3),(*v,ZW-.3),(*v,zt-.28),(*u,zt-.28)],RUST if (u@d)%2.2<1.1 else (114,70,50),(*n,0))
                elif k=='conc':
                    bx(M,'wood',p+d*.3+n*.14,d,n,.28,.24,ZW-.3,zt-.25,(92,76,60))
                elif k=='gran':
                    for z in np.arange(ZW+.35,zt-.3,.45): face(M,'granite',[(*(p+n*.045),z),(*(q+n*.045),z),(*(q+n*.045),z+.03),(*(p+n*.045),z+.03)],(70,68,64),(*n,0))
                # weed line at the water
                face(M,'concrete',[(*(p+n*(.33 if k in('pile','prom') else .06)),ZW-.1),(*(q+n*(.33 if k in('pile','prom') else .06)),ZW-.1),(*(q+n*(.33 if k in('pile','prom') else .06)),ZW+.16),(*(p+n*(.33 if k in('pile','prom') else .06)),ZW+.16)],(52,58,40),(*n,0))
            if L>5 and k!='hull': # fittings
                cnt+=1
                for s in np.arange(4,L-1,13):
                    q=a+d*s-n*.75;g=Point(q).buffer(.25)
                    if C.clear(g,.9): C.P.solid.append(g);z=C.z(q);M=C.N(q);cyl(M,'metal',q,.2,z,z+.42,(44,46,48),10,.16);cyl(M,'metal',q,.27,z+.42,z+.54,(44,46,48),10)
                for s in np.arange(9,L-1,27): # ladder, yellow grips at the top
                    q=a+d*s+n*.36;z=C.z(q-n*1.)
                    for o in(-.22,.22): beam(C.N(q),'metal',(*(q+d*o),ZW-.3),(*(q+d*o),z+.1),.05,(206,172,40));beam(C.N(q),'metal',(*(q+d*o),z+.1),(*(q+d*o-n*.55),z+.22),.05,(206,172,40))
                    for u in np.arange(ZW,z,.3): beam(C.N(q),'metal',(*(q-d*.22),u),(*(q+d*.22),u),.035,(160,150,110))
                for s in np.arange(6.5,L-1,6.5 if k in('gran','conc') else 13): # mooring rings
                    q=a+d*s+n*.1;z=C.z(q-n)-.55
                    for i in range(6): t,u=i/6*6.283,(i+1)/6*6.283;beam(C.N(q),'metal',(*(q+d*math.cos(t)*.13),z+math.sin(t)*.13),(*(q+d*math.cos(u)*.13),z+math.sin(u)*.13),.03,(60,58,56))
                if k=='conc':
                    for s in np.arange(5,L-2,15): # lorry tyres as fenders
                        q=a+d*s+n*.33;z=C.z(q-n)-.85;M=C.N(q)
                        for i in range(8): t,u=i/8*6.283,(i+1)/8*6.283;beam(M,'metal',(*(q+d*math.cos(t)*.38),z+math.sin(t)*.38),(*(q+d*math.cos(u)*.38),z+math.sin(u)*.38),.2,(34,34,36))
                for s in np.arange(18,L-3,55): # lifebuoy on a post
                    q=a+d*s-n*1.5;g=Point(q).buffer(.2)
                    if C.clear(g,.9): C.P.solid.append(g);z=C.z(q);M=C.N(q);bx(M,'metal',q,d,n,.09,.09,z,z+1.5,DARK);bx(M,'frame',q+n*.08,d,n,.62,.1,z+.75,z+1.45,(196,44,36));bx(M,'frame',q+n*.14,d,n,.26,.03,z+.97,z+1.23,(240,240,236))
# ---------- piers and bridges ----------
def deck(C,p,z,piles=True,col=TIM,th=.3):
    for q in polys(p):
        c=np.array(shapely.geometry.polygon.orient(q,1).exterior.coords);m=q.representative_point().coords[0];F=C.F(m);F.flat('wood',q,z,col);F.flat('wood',q,z-th,(80,70,60),True)
        for a,b in zip(c,c[1:]):
            L=np.linalg.norm(b-a)
            if L<.05: continue
            d=(b-a)/L;n=V(d[1],-d[0]);face(F,'wood',[(*a,z-th),(*b,z-th),(*b,z),(*a,z)],(104,88,72),(*n,0))
            if piles:
                for s in np.arange(1.2,L,4.2): cyl(C.N(a),'wood',a+d*s-n*.25,.14,ZW-.6,z-th+.02,(86,74,60),7,cap=False)
                bx(C.N(a),'wood',(a+b)/2-n*.1,d,n,L,.2,z,z+.14,(112,94,76))
def piers(C):
    W=C.W;ln=332388757
    p=poly(1067545815).intersection(W.buffer(-.05)).buffer(-.05);deck(C,p,1.35)
    for q in np.arange(235,390,11.): # cleats on the low walkway
        s=p.intersection(LineString([(q,1150),(q,1195)]))
        if not s.is_empty and s.length>.6: c=V(*s.interpolate(.8,True).coords[0]);bx(C.N(c),'metal',c,(1,0),(0,1),.4,.1,1.35,1.48,(120,60,44))
    for i,z in((1067546757,1.3),(1067546758,1.15),(1067546756,.75),(392298861,.6)):
        p=poly(i);deck(C,p.difference(poly(DOM).buffer(-.02)).intersection(W.buffer(.3)),z)
    # Gamle Havnekaj pier: mooring posts in a row in front of it
    c=V(439.2,1344.2);e=V(488.9,1257.3);d=(e-c)/np.linalg.norm(e-c);n=V(d[1],-d[0]);n=n if W.contains(Point(c+n*6)) else -n
    for s in np.arange(2,np.linalg.norm(e-c),7.5): q=c+d*s+n*9.5;cyl(C.N(q),'wood',q,.16,ZW-.5,2.3,(128,108,84),8);cyl(C.N(q),'frame',q,.17,2.1,2.32,(226,222,208),8)
    for i in(332388757,332388758,332388759,392310469):
        l=line(i);deck(C,l.buffer(.95,cap_style='flat',join_style='mitre'),.75)
    # bridge parts: steel beams and piles below the decks, light strips on the rail posts
    for i in(1126952014,1126952015,1126952016,1126952017,1126952018):
        b=poly(i)
        if b.is_empty: continue
        w=b.intersection(W);r=np.array(b.minimum_rotated_rectangle.exterior.coords);a=min((r[1]-r[0],r[2]-r[1]),key=lambda v:-abs(v@DIR(i)));L=np.linalg.norm(a);d=a/L;n=V(-d[1],d[0]);c=V(*b.centroid.coords[0]);B=b.area/L;zt=C.z(c)
        big=i==1126952016
        for s in(np.arange(-L/2+5,L/2-3,6.2) if L>20 else [0]):
            q=c+d*s
            bx(C.F(q),'wood',q,d,n,.5,B-1.4,zt-1.25,zt-.8,(74,62,52))
            for o in np.arange(-B/2+1.2,B/2-.6,2.6): cyl(C.N(q),'wood',q+n*o,.2,ZW-.6,zt-1.2,(70,60,50),8,cap=False)
        for o in(-B/2+1.5,0,B/2-1.5): bx(C.F(c),'concrete',c+n*o,d,n,L,.3,zt-1.15,zt-.8,(64,66,70),True)
        if i in(1126952017,1126952018): # the two foot bridges: steel hinge plates and winch boxes at one end. ESTIMATED
            for sg in(-1,1):
                q=c+d*(L/2-.6)+n*sg*(B/2+.1);bx(C.N(q),'metal',q,d,n,.9,.5,zt-.2,zt+1.25,(70,96,110));cyl(C.N(q),'metal',q+d*.1,.22,zt+1.25,zt+1.4,(200,170,40),10)
            for s in(-L/2+.3,L/2-.3): bx(C.N(c),'steel',c+d*s,d,n,.35,B-2.,zt-.02,zt+.02,(150,150,150))
def DIR(i):
    return {1126952014:V(-.5,.87),1126952015:V(-.5,.87),1126952016:V(.52,-.85),1126952017:V(.5,-.87),1126952018:V(.5,-.87)}[i]
def bath(C):
    """Odense Havnebad: timber deck shaped like a hull, pools with light blue lining, a long changing house (that is building 1126484701)"""
    p=poly(614864823);b=poly(487162563)
    if p.is_empty: return
    c=V(*p.centroid.coords[0]);M=C.F(c);r=np.array(p.minimum_rotated_rectangle.exterior.coords);a,e=r[1]-r[0],r[2]-r[1]
    if np.linalg.norm(a)<np.linalg.norm(e): a,e=e,a
    L,B=np.linalg.norm(a),np.linalg.norm(e);d,n=a/L,e/B;z=C.z(c)
    C.P.solid.append(p.buffer(-.2))
    for q in polys(b.union(poly(1126484700)).union(poly(1126484698)).buffer(-.05)): # weathered planks on top of the plain ground surface
        for g in polys(q.intersection(b).buffer(-.05)): M.flat('wood',g,z+.025,(150,128,104))
    for q,l,w in((c+d*3.6,L-9.2,B-2.2),(c-d*(L/2-2.9),4.2,B-2.2)): # swimming pool and children's pool. ESTIMATED split
        bx(M,'frame',q,d,n,l+.7,w+.7,z-.1,z+.22,(222,226,224));bx(M,'glassroof',q,d,n,l,w,z,z+.225,(96,176,196))
        for o in(-w/4,0,w/4) if l>8 else []: bx(C.N(q),'paint',q+n*o,d,n,l-1.5,.16,z+.2,z+.229,(40,84,120))
    q=b.buffer(-.45).exterior;l=LineString(q.coords);gap=unary_union([poly(1126484700).buffer(.9),poly(1126484698).buffer(.9)]+[w.buffer(1.3) for w in C.P.wl if w.intersects(b)])
    for s in polys_l(l.difference(gap)):
        if s.length>1.5: rail(C,s.coords,1.15)
    for s,o in((-9,-7.6),(0,-7.8),(8,-7.6)): # sun loungers
        q=c+d*s+n*o
        if b.buffer(-1).contains(Point(q)) and C.solid(Point(q).buffer(.6)): bx(C.N(q),'wood',q,d,n,1.9,.7,z+.3,z+.37,(168,136,100));bx(C.N(q),'wood',q-d*.8,d,n,.1,.7,z+.3,z+.9,(168,136,100))
    q=c+d*(L/2+1.4);bx(M,'frame',q,d,n,1.2,1.2,z+1.9,z+2.0,WHITE);[beam(C.N(q),'metal',(*(q+d*x+n*y),z),(*(q+d*x*.8+n*y*.8),z+1.9),.07,(190,190,186)) for x in(-.5,.5) for y in(-.5,.5)];C.solid(Point(q).buffer(.6)) # lifeguard seat
def polys_l(g): return [g] if g.geom_type=='LineString' else [q for q in getattr(g,'geoms',[]) if q.geom_type=='LineString']
# ---------- boats ----------
def hull(M,c,a,L,B,fb,col,deck_='wood',dc=(176,150,118),sheer=.35,bot=(96,42,38),blunt=False):
    """boat hull, bow along angle a. Returns (point function(s,t), deck height function)"""
    u,v=ax(a);c=V(*c);T=[-1,-.8,-.35,.15,.5,.74,.9,1];f=[.95,1,1,1,1,.95,.72,.3] if blunt else [.74,.86,1,1,.84,.57,.29,.02];pt=lambda s,t:c+u*s+v*t;dz=lambda s:ZW+fb*(1+sheer*max(0,s/(L/2)+.1)**2)
    X=[(t*L/2,w*B/2) for t,w in zip(T,f)]
    for (s0,w0),(s1,w1) in zip(X,X[1:]):
        for g in(-1,1):
            A=lambda s,w,k,z,e=0:(*pt(s*(1-e*(s>0)),g*w*k),z);o=(*(v*g+u*.15),0)
            face(M,'frame',[A(s0,w0,.8,ZW-.4,.06),A(s1,w1,.8,ZW-.4,.06),A(s1,w1,.9,ZW+.1,.03),A(s0,w0,.9,ZW+.1,.03)],bot,o)
            face(M,'frame',[A(s0,w0,.9,ZW+.1,.03),A(s1,w1,.9,ZW+.1,.03),A(s1,w1,1,dz(s1)),A(s0,w0,1,dz(s0))],col,o)
        face(M,deck_,[(*pt(s0,-w0*.97),dz(s0)-.05),(*pt(s1,-w1*.97),dz(s1)-.05),(*pt(s1,w1*.97),dz(s1)-.05),(*pt(s0,w0*.97),dz(s0)-.05)],dc,(0,0,1))
    s,w=X[0];face(M,'frame',[(*pt(s,-w*.85),ZW-.4),(*pt(s,w*.85),ZW-.4),(*pt(s,w),dz(s)),(*pt(s,-w),dz(s))],col,(*-u,0))
    if blunt: s,w=X[-1];face(M,'frame',[(*pt(s,-w*.85),ZW-.4),(*pt(s,w*.85),ZW-.4),(*pt(s,w),dz(s)),(*pt(s,-w),dz(s))],col,(*u,0))
    return pt,dz,u,v
def cabin(M,c,u,v,l,w,z0,z1,col,glass=(28,36,42),band=(.45,.82),top=(226,226,220)):
    """deck house with a dark window band"""
    bx(M,'frame',c,u,v,l,w,z0,z1,col);h=z1-z0;bx(M,'glassroof',c,u,v,l*.9,w+.03,z0+h*band[0],z0+h*band[1],glass);bx(M,'glassroof',c,u,v,l+.03,w*.84,z0+h*band[0],z0+h*band[1],glass);bx(M,'frame',c,u,v,l+.25,w+.2,z1,z1+.07,top,True)
def boat(C,c,a,ty,L,col=WHITE,k=0):
    F,N,R=C.F(c),C.N(c),random.Random(int(c[0]*7+c[1]*13))
    if ty=='sail':
        B=L*.31;pt,dz,u,v=hull(F,c,a,L,B,L*.1,col,'frame',(214,206,190),.25,R.choice([(40,60,110),(110,40,36),(50,54,58)]));z=dz(0);q=pt(L*.05,0);bx(F,'frame',q,u,v,L*.36,B*.5,z-.05,z+.42,(238,236,230));bx(N,'glassroof',q,u,v,L*.3,B*.5+.02,z+.16,z+.3,(30,38,46));bx(N,'wood',pt(-L*.3,0),u,v,L*.22,B*.5,z-.04,z+.05,(168,128,88))
        m=pt(L*.1,0);H=L*1.25;beam(F,'frame',(*m,z),(*m,z+H),.13,(206,208,208));b=pt(-L*.34,0);beam(F,'frame',(*m,z+1.25),(*b,z+1.3),.1,(200,202,202));beam(F,'fabric',(*(m-u*.3),z+1.42),(*b,z+1.42),.26,R.choice([(34,54,96),(36,70,58),(120,40,40),(214,210,198)]))
        for e in(pt(L*.49,0),pt(-L*.48,0),pt(L*.06,B*.45),pt(L*.06,-B*.45)): beam(N,'metal',(*e,dz(0)+.1),(*m,z+H*.97),.018,(150,152,154))
        beam(N,'frame',(*pt(L*.1,-B*.34),z+H*.55),(*pt(L*.1,B*.34),z+H*.55),.05,(200,202,202));beam(F,'fabric',(*pt(L*.48,0),dz(L/2)+.2),(*m,z+H*.8),.1,(220,216,206))
        for s in(.44,.2,-.1,-.4):
            for g in(-1,1): w=B*(.45 if s<.3 else .22);beam(N,'metal',(*pt(L*s,g*w),dz(L*s)),(*pt(L*s,g*w),dz(L*s)+.6),.025,(190,192,194))
    elif ty=='motor':
        B=L*.34;pt,dz,u,v=hull(F,c,a,L,B,L*.105,col,'frame',(206,200,186),.3,R.choice([(40,60,110),(50,54,58)]));z=dz(0);cabin(F,pt(-L*.02,0),u,v,L*.42,B*.68,z-.05,z+1.35,(238,238,234));bx(F,'frame',pt(L*.27,0),u,v,L*.18,B*.5,z,z+.4,(234,234,230));beam(N,'metal',(*pt(-L*.1,0),z+1.4),(*pt(-L*.1,0),z+2.6),.04,(200,200,200))
        rl=[pt(L*.47,0),pt(L*.36,B*.28),pt(L*.15,B*.42)];
        for p,q in zip(rl,rl[1:]): beam(N,'metal',(*p,dz(L*.4)+.55),(*q,z+.6),.03,(196,198,200))
        rl=[pt(L*.47,0),pt(L*.36,-B*.28),pt(L*.15,-B*.42)]
        for p,q in zip(rl,rl[1:]): beam(N,'metal',(*p,dz(L*.4)+.55),(*q,z+.6),.03,(196,198,200))
    elif ty=='skiff':
        B=L*.34;pt,dz,u,v=hull(F,c,a,L,B,.42,col,'wood',(120,92,66),.3);[bx(N,'wood',pt(L*s,0),u,v,.24,B*.82,ZW+.38,ZW+.45,(176,140,98)) for s in(-.25,.05,.28)];bx(N,'metal',pt(-L*.5-.12,0),u,v,.3,.3,ZW+.1,ZW+.95,(40,42,46))
    elif ty=='cutter': # fishing boat with wheelhouse aft
        B=L*.3;pt,dz,u,v=hull(F,c,a,L,B,1.15,col,'wood',(150,124,96),.5,(60,36,34));z=dz(0);w=pt(-L*.24,0);cabin(F,w,u,v,2.8,B*.52,z-.05,z+2.3,(238,236,228),band=(.55,.85),top=(190,84,40));m=pt(L*.14,0)
        beam(F,'frame',(*m,z),(*m,z+6.4),.17,(186,140,84));beam(F,'frame',(*m,z+1.6),(*pt(-L*.14,0),z+4.6),.12,(186,140,84));beam(F,'frame',(*pt(-L*.36,0),z),(*pt(-L*.36,0),z+4.4),.13,(186,140,84))
        for e in(pt(L*.48,0),pt(L*.1,B*.45),pt(L*.1,-B*.45),pt(-L*.36,0)): beam(N,'metal',(*e,z+.4),(*m,z+6.3),.025,(70,70,70))
        for g in(-1,1): bx(N,'frame',pt(-L*.05,g*B*.485),u,v,L*.7,.1,z-.1,z+.42,col)
        bx(N,'wood',pt(L*.02,0),u,v,1.5,1.3,z-.05,z+.4,(150,110,72));cyl(N,'metal',pt(L*.3,0),.35,z,z+.5,(70,80,86),10);cyl(N,'metal',pt(-L*.24,0),.1,z+2.3,z+3.3,(50,50,52),8)
    elif ty=='tug':
        B=L*.34;pt,dz,u,v=hull(F,c,a,L,B,1.3,(40,42,46),'metalroof',(112,74,60),.6,(110,44,38));z=dz(0);cabin(F,pt(L*.02,0),u,v,L*.4,B*.56,z-.05,z+2.4,WHITE,band=(.5,.75));cabin(F,pt(L*.08,0),u,v,L*.2,B*.46,z+2.45,z+4.7,(232,120,48),band=(.35,.85));cyl(F,'frame',pt(-L*.13,0),.5,z+2.4,z+5,(232,120,48),12);m=pt(L*.04,0);beam(F,'frame',(*m,z+4.7),(*m,z+8.6),.14,(220,220,214))
        for s in np.linspace(-.45,.42,10):
            for g in(-1,1): w=B*.5*(1 if s<.1 else 1-(s-.1)*1.1);cyl(N,'metal',pt(L*s,g*(w+.1)),.3,z-.75,z-.25,(32,32,34),8)
    elif ty=='ship': # small coaster, accommodation aft
        B=L*.165;pt,dz,u,v=hull(F,c,a,L,B,2.3,col,'metalroof',(120,64,52),.55,(128,44,38),True);z=dz(0)
        bx(F,'metalroof',pt(L*.07,0),u,v,L*.56,B*.72,z-.1,z+1.15,(92,112,104));n=7
        for i in range(n): bx(N,'metalroof',pt(L*(.07-.28+.56*(i+.5)/n),0),u,v,L*.56/n-.25,B*.78,z+1.15,z+1.38,(104,126,116))
        for f,(l,w) in enumerate([(L*.15,B*.86),(L*.13,B*.8),(L*.1,B*.74)]): cabin(F,pt(-L*.37,0),u,v,l,w,z+f*2.5,z+f*2.5+2.45,WHITE,band=(.45,.75) if f<2 else (.35,.85))
        cyl(F,'frame',pt(-L*.43,0),.85,z+5,z+10.2,(40,70,110),14);m=pt(-L*.35,0);beam(F,'frame',(*m,z+7.6),(*m,z+12.5),.22,WHITE);beam(F,'frame',(*(m-v*1.4),z+10.6),(*(m+v*1.4),z+10.6),.12,WHITE);m=pt(L*.42,0);beam(F,'frame',(*m,z+.5),(*m,z+7),.2,WHITE)
        for g in(-1,1):
            for s in np.arange(-.47,.36,.045): beam(N,'metal',(*pt(L*s,g*B*.48),z-.05),(*pt(L*s,g*B*.48),z+1),.05,(220,220,214))
            for zz in(.5,1.): beam(N,'metal',(*pt(-L*.47,g*B*.48),z+zz),(*pt(L*.36,g*B*.48),z+zz),.045,(220,220,214))
    elif ty=='barge':
        B=L*.2;pt,dz,u,v=hull(F,c,a,L,B,1.25,(70,82,92),'metalroof',(110,92,78),.05,(70,46,40),True);z=dz(0);bx(F,'metalroof',pt(0,0),u,v,L*.72,B*.74,z,z+.8,(92,76,62));bx(F,'gravel',pt(0,0),u,v,L*.69,B*.66,z+.5,z+.82,(190,176,150))
        for s in(-.44,.44):
            for g in(-1,1): cyl(N,'metal',pt(L*s,g*B*.36),.14,z,z+.5,DARK,8)
def moor(C,A,B,specs,gap=.7,rev=False):
    """boats one behind the other alongside the quay A->B; specs: (distance from A to the middle, type, length, colour)"""
    A,B=V(*A),V(*B);d=(B-A)/np.linalg.norm(B-A);n=V(d[1],-d[0]);n=n if C.W.contains(Point(A+(B-A)*.5+n*4)) else -n;a=math.atan2(d[1],d[0])+(math.pi if rev else 0)
    for s,ty,L,col in specs:
        bw=L*{'ship':.165,'barge':.2}.get(ty,.34);q=A+d*s+n*(bw/2+gap);fp=LineString([q-d*L/2,q+d*L/2]).buffer(bw/2,cap_style='flat')
        if not C.W.contains(fp): print('harbour: no water for',ty,np.round(q));continue
        boat(C,q,a,ty,L,col)
        for k in(-.42,.42): e=q+d*L*k-n*bw*.3;f=q+d*(L*k*1.25)-n*(bw/2+gap+.7);beam(C.N(e),'fabric',(*e,ZW+1.2),(*f,C.z(f-n*.3)+.4),.05,(206,196,170)) # mooring lines
def boats(C):
    R=random.Random(4);HC=[WHITE,(238,236,228),(34,52,92),(226,222,210),(120,34,34),(38,66,58)]
    # Gamle Havnekaj, along the timber pier (as in the 2014 photo: small yachts, cutters further north)
    moor(C,(439.2,1344.2),(447.9,1327.9),[(8,'cutter',11,(176,40,36))]);e=V(448.5,1325);f=V(488.9,1257.3);L=np.linalg.norm(f-e);s=5
    while s<L-7: k=R.choice([8.2,9.4,10.5,7.4]);moor(C,e,f,[(s+k/2,R.choice(['sail','sail','motor']),k,R.choice(HC))],1.1);s+=k+2.2
    # Byens Oe, east quay
    moor(C,(399.5,1257.9),(293.6,1444.1),[(68,'cutter',14,(40,76,120)),(86,'cutter',12,(192,52,40)),(104,'motor',11,WHITE),(139,'tug',20,DARK),(178,'barge',34,DARK)])
    # Siloeen and the east quay: freight
    moor(C,(404.4,1630.2),(479.6,1410),[(70,'ship',62,(36,62,96))]);moor(C,(449.8,1737.1),(536.9,1479.9),[(60,'tug',18,DARK),(122,'ship',54,(112,40,38))],rev=True);moor(C,(397.7,1791.1),(449.8,1737.1),[(36,'barge',30,DARK)])
    # inner basin
    moor(C,(590.1,1299.9),(523.4,1415.1),[(20,'sail',9,WHITE),(33,'motor',8.4,WHITE),(60,'sail',10.4,(34,52,92)),(75,'motor',9.4,(238,236,228)),(98,'sail',8.6,WHITE)]);moor(C,(632.1,1313.4),(536.9,1479.9),[(30,'sail',11,WHITE),(46,'cutter',12,(38,66,58)),(70,'motor',9,WHITE),(118,'sail',12,(120,34,34))])
    moor(C,(571.4,1122.1),(541.2,1174.6),[(18,'skiff',4.6,(190,150,60)),(25,'skiff',4.8,(60,110,140))]);moor(C,(514.4,1153.5),(473.8,1223.8),[(36,'skiff',5,WHITE)])
    moor(C,(142.5,1158.7),(145.8,1459),[(150,'barge',38,DARK)])
    # marina of the club Frem: boats on both sides of the pier, bow to the pier
    l=line(332388757)
    if l.length>50:
        for g in(-1,1):
            s=8
            while s<l.length-6:
                p=V(*l.interpolate(s).coords[0]);q=V(*l.interpolate(s+.5).coords[0])-p;d=q/np.linalg.norm(q);n=V(-d[1],d[0])*g;k=R.choice([6.2,7.4,8.4,9.2]);c=p+n*(1.5+k/2)
                if C.W.contains(LineString([c-n*k/2,c+n*k/2]).buffer(k*.19)): boat(C,c,math.atan2(-n[1],-n[0]),R.choice(['sail','sail','motor','motor','skiff']),k,R.choice(HC));e=p+n*(k+3)+d*2.1;cyl(C.N(e),'wood',e,.1,ZW-.5,1.5,(120,104,84),6)
                s+=4.3
    # kayaks on the low pontoon of the canoe club
    for i in range(6): c=(232+i*3.1,1182.9);bx(C.N(c),'frame',V(*c),(1,0),(0,1),2.8,.5,.62,.85,[(212,60,44),(236,186,50),(60,120,170)][i%3])
    for c in((250,1175),(300,1182),(350,1190),(470,1290),(390,1390),(200,1300),(560,1390)): # buoys
        if C.W.contains(Point(c).buffer(1)): cyl(C.N(c),'frame',V(*c),.28,ZW-.2,ZW+.35,(206,60,40),10,.1)
def extra(P,near,far):
    C=Ctx(P,near,far);quays(C);piers(C);bath(C);boats(C)
    import lm_harbour_q;lm_harbour_q.things(C)
