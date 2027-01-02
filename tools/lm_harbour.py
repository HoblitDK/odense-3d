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
    if _w is None: import lm_bath;_w=poly(CANAL).union(lm_bath.gang(lm_bath.GE).buffer(.03,join_style='mitre')).intersection(box(-120,1000,800,2250));shapely.prepare(_w)
    return _w
# ---------- terrain: level quays with a sharp edge instead of the survey's two metre slope ----------
def terrain():
    from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as gf
    x0,n0,x1,n1=30,1040,720,1990;i0,j0=x0-GX,n0-GN;H=common._H;S=H[j0:j0+n1-n0,i0:i0+x1-x0];gx,gn=np.meshgrid(np.arange(x0,x1),np.arange(n0,n1));W=shapely.contains_xy(water(),gx,gn);N=shapely.contains_xy(NAT,gx,gn)
    dl=edt(~W);dw=edt(W);good=(~W)&(dl>3.2)&(S>.9);ij=edt(~good,return_distances=False,return_indices=True);F=S[ij[0],ij[1]];F=gf(F,2.5);m=((W&(dw<4.5))|(~W&(dl<=3.2)))&~N;S[m]=F[m];import lm_bath;lm_bath.level()
    # the survey reads the open water as 0; the fixed level replaces the percentile rule of surfaces.py for this basin
    import surfaces;G=surfaces.Ground
    if not hasattr(G,'_hb'):
        b=G._hb=G.build
        def build(g):
            for o in g.osm: # bright cast concrete in the map is drawn as concrete slabs
                if o['t'].get('surface')=='concrete' and 'g' in o and ZONE.contains(Point(o['g'][0])): o['t']={**o['t'],'surface':'paving_stones'}
            b(g);g.waterlv=[(p,ZW if p.area>2e4 and p.intersects(ZONE) else z) for p,z in g.waterlv]
            for i,(p,z) in enumerate(g.waterlv): # the drawn surface follows the same level
                if z==ZW: g.wl[i].z=ZW;g.wl[i].t=None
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
    def __init__(s,P,near,far): s.P,s.n,s.f=P,near,far;s.W=water();s.R=random.Random(11);s.void=Mesh();s.bol=[]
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
    if poly(487162563).buffer(.5).contains(Point(m)): return None   # the bath: lm_bath.py
    if n<1245: return 'prom'   # the inner basin round the bath: rusty sheet piling with a brown steel edge, as in the slanted aerial photos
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
            col={'pile':RUST,'prom':RUST,'conc':(150,146,138),'gran':(136,134,130)}[k];ns=max(1,round(L/3))
            for i in range(ns):
                p,q=a+(b-a)*i/ns,a+(b-a)*(i+1)/ns;zp,zq=C.z(p),C.z(q);face(C.F(p),'concrete' if k!='gran' else 'granite',[(*(p+n*.03),ZW-.5),(*(q+n*.03),ZW-.5),(*(q+n*.03),zq),(*(p+n*.03),zp)],col,(*n,0))
                M=C.N(p);mm=(p+q)/2;e=np.linalg.norm(q-p);zt=(zp+zq)/2;up=.34 if k=='prom' else .1
                w,cm,cc={'pile':(.5,'steel',(96,62,48)),'prom':(.34,'concrete',CORTEN),'conc':(.6,'granite',(178,174,166)),'gran':(.7,'granite',(186,182,174))}[k]
                bx(M,cm,mm+n*(.14-w/2),d,n,e+.02,w,zt-.3,zt+(up if not C.P.g.deckU.intersects(Point(mm-n*.3).buffer(.6)) else -.35),cc,True) # no edge across a bridge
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
            if L>5: # fittings
                cnt+=1
                for s in np.arange(4,L-1,13):
                    q=a+d*s-n*.75;g=Point(q).buffer(.25)
                    if C.clear(g,.9): C.P.solid.append(g);z=C.z(q);C.bol.append(V(*q,z));M=C.N(q);cyl(M,'metal',q,.2,z,z+.42,(44,46,48),10,.16);cyl(M,'metal',q,.27,z+.42,z+.54,(44,46,48),10)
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
def polys_l(g): return [g] if g.geom_type=='LineString' else [q for q in getattr(g,'geoms',[]) if q.geom_type=='LineString']
# ---------- boats ----------
def cabin(M,c,u,v,l,w,z0,z1,col,glass=(28,36,42),band=(.45,.82),top=(226,226,220)):
    """deck house with a dark window band"""
    bx(M,'frame',c,u,v,l,w,z0,z1,col);h=z1-z0;bx(M,'glassroof',c,u,v,l*.9,w+.03,z0+h*band[0],z0+h*band[1],glass);bx(M,'glassroof',c,u,v,l+.03,w*.84,z0+h*band[0],z0+h*band[1],glass);bx(M,'frame',c,u,v,l+.25,w+.2,z1,z1+.07,top,True)
# The shapes are in ships.py. Places, types, names and colours are ESTIMATED / invented; web/js/ships.js has the ships that sail; their berths stay empty (BERTH: middle, length, width, angle)
BERTH=[((485.5,1614.1),58,12,-1.244),((385.6,1290.2),19,8,2.088),((372.2,1629.),11,4,.341),((112,1525.9),11,4,0)]
def piles_(C):
    if not hasattr(C,'pr'): C.pr=unary_union([poly(i).buffer(.15) for i in(1067545815,1067546757,1067546758,1067546756,392298861,614864823,487162563,1126952014,1126952015,1126952016,1126952017,1126952018)]+[line(i).buffer(1.1,cap_style='flat') for i in(332388757,332388758,332388759,392310469)]);C.fp=[Polygon([V(*c)+ax(a)[0]*x+ax(a)[1]*y for x,y in((-l/2,-w/2),(l/2,-w/2),(l/2,w/2),(-l/2,w/2))]) for c,l,w,a in BERTH]
    return C.pr
def room(C,c,a,ty,L,m=.15):
    """True when the hull lies in open water, clear of piers, bridges and other boats"""
    import ships
    u,v=ax(a);B=L*ships.BEAM[ty];g=Polygon([V(*c)+u*x+v*y for x,y in((-L/2,-B*.46),(L*.2,-B/2),(L*.5,0),(L*.2,B/2),(-L/2,B*.46))]).buffer(m)
    return g if C.W.contains(g) and not piles_(C).intersects(g) and not any(f.intersects(g) for f in C.fp) else None
def boat(C,c,a,ty,L,col=WHITE,name='',sides=(-1,1),**k):
    import ships
    g=room(C,c,a,ty,L)
    if g is None: print('harbour: no water for',ty,np.round(c));return None
    C.fp.append(g);K=ships.Kit(C.F(c),C.N(c),c,a,ZW);R=random.Random(int(c[0]*7+c[1]*13))
    if ty in('sail','motor','skiff'): k.update(R=R,sides=sides)
    f=ships.KIND[ty];H=f(K,L,col,**({'name':name} if name else {}),**k);C.nb=getattr(C,'nb',0)+1;return K,H
def rope(C,p,q,sag=.25,w=.05,col=(206,196,170)):
    p,q=np.array(p,float),np.array(q,float);P=[p+(q-p)*t-(0,0,4*sag*t*(1-t)) for t in(0,.25,.5,.75,1)]
    for a,b in zip(P,P[1:]): beam(C.N(p),'fabric',a,b,w,col)
def moor(C,A,B,specs,gap=.55,rev=False):
    """boats one behind the other alongside the quay A->B; specs: (distance from A to the middle, type, length, colour, name, more)"""
    import ships
    A,B=V(*A),V(*B);d=(B-A)/np.linalg.norm(B-A);n=V(d[1],-d[0]);n=n if C.W.contains(Point(A+(B-A)*.5+n*4)) else -n;a=math.atan2(d[1],d[0])+(math.pi if rev else 0);u,v=ax(a);side=1 if v@n<0 else -1
    for s,ty,L,col,*r in specs:
        bw=L*ships.BEAM[ty];big=ty in('ship','barge','tug');g=gap+(.45 if big else .1);q=None
        for e in(0,.5,1,1.5,2,2.5,3,3.5): # further out when a pier is in the way
            if room(C,A+d*s+n*(bw/2+g+e),a,ty,L) is not None: q=A+d*s+n*(bw/2+g+e);break
        if q is None: print('harbour: no water for',ty,np.round(A+d*s));continue
        K,H=boat(C,q,a,ty,L,col,r[0] if r else '',(side,),**(r[1] if len(r)>1 else {}))
        for t,o in((.04,-.13),(.1,.16),(.9,-.16),(.95,.13)): # stern and bow lines and two springs, to the nearest bollard
            x,y,z=H.p(t,H.top(t),side);f=K.xy(x,y);w=f+u*o*L*(1 if big else .8);k=w-n*((w-A)@n)-n*.75;zz=C.z(k)+.1
            if big and C.bol:
                b=min(C.bol,key=lambda b:np.hypot(*(b[:2]-k)))
                if np.hypot(*(b[:2]-k))<7.5 and abs(b[:2]-f).sum()>1: k,zz=b[:2],b[2]+.38
            rope(C,(*f,ZW+z+.1),(*k,zz),.3 if big else .15,.07 if big else .03,(70,104,150) if ty=='tug' else (206,196,170))
def boats(C):
    R=random.Random(4);HC=[WHITE,(238,236,228),WHITE,(34,52,92),(226,222,210),(120,34,34),(38,66,58),(150,190,206)];NM=['BRISE','MAAGEN','VILDAND','SOLVEJ','TITTE','HAVKAT','LYKKE','FREJA','STINE','REJEN','PUST','KAPTAJN','LILLEMOR','VIGGO','DUEN','FLORA'];nm=lambda:R.choice(NM)
    ty=lambda:R.choice([('sail',{}),('sail',{}),('motor',{'kind':0}),('motor',{'kind':1}),('motor',{'kind':2}),('motor',{'kind':3})])
    # Gamle Havnekaj, along the timber pier (as in the 2014 photo: small yachts, cutters further north)
    moor(C,(439.2,1344.2),(447.9,1327.9),[(8,'cutter',11,(176,40,36),'ELLEN')]);e=V(448.5,1325);f=V(488.9,1257.3);L=np.linalg.norm(f-e);s=5
    while s<L-7: k=R.choice([8.2,9.4,10.5,7.4,6.2]);t,o=ty();moor(C,e,f,[(s+k/2,t,k,R.choice(HC),nm(),{**o,'cover':R.choice([(34,54,96),(36,70,58),(120,40,40),(206,200,186)])})],.9);s+=k+2.2
    # Byens Oe, east quay
    moor(C,(399.5,1257.9),(293.6,1444.1),[(68,'cutter',14,(40,76,120),'SØLVPIL'),(86,'cutter',12,(196,56,40),'STINE'),(104,'motor',11,WHITE,'HAVKAT',{'kind':1}),(139,'tug',20,(30,32,36),'BAMSEN'),(178,'barge',34,(70,82,92),'FLADEN 7')])
    # Siloeen and the east quay: freight
    moor(C,(404.4,1630.2),(479.6,1410),[(70,'ship',62,(36,62,96),'HAVGLIMT')]);moor(C,(449.8,1737.1),(536.9,1479.9),[(60,'tug',17,(24,92,84),'TRINE',{'top':(224,178,48)}),(214,'ship',50,(44,92,74),'NORDKROG',{'fun':(44,92,74),'hatch':(140,92,70),'load':.9,'gear':False})],rev=True);moor(C,(397.7,1791.1),(449.8,1737.1),[(36,'barge',30,(122,60,44),'FLADEN 2',{'heap':(120,112,104)})])
    # inner basin
    moor(C,(590.1,1299.9),(523.4,1415.1),[(20,'sail',9,WHITE,'FREJA'),(33,'motor',8.4,WHITE,'TITTE'),(60,'sail',10.4,(34,52,92),'PUST'),(75,'motor',9.4,(238,236,228),'VILDAND',{'kind':2}),(98,'sail',8.6,WHITE,'LYKKE',{'cover':(120,40,40)})]);moor(C,(632.1,1313.4),(536.9,1479.9),[(30,'sail',11,WHITE,'FLORA'),(46,'cutter',12,(38,66,58),'REJEN'),(70,'motor',9,WHITE,'DUEN',{'kind':1}),(96,'sail',12,(120,34,34),'SOLVEJ')])
    moor(C,(514.4,1153.5),(473.8,1223.8),[(36,'skiff',5,WHITE)])
    moor(C,(142.5,1158.7),(145.8,1459),[(150,'barge',38,(60,72,70),'FLADEN 4')])
    # marina of the club Frem: boats on both sides of the pier, bow to the pier
    l=line(332388757)
    if l.length>50:
        for g in(-1,1):
            s=8
            while s<l.length-6:
                p=V(*l.interpolate(s).coords[0]);q=V(*l.interpolate(s+.5).coords[0])-p;d=q/np.linalg.norm(q);n=V(-d[1],d[0])*g;k=R.choice([6.2,7.4,8.4,9.2]);t,o=ty() if R.random()<.88 else('skiff',{});k=4.8 if t=='skiff' else k;c=p+n*(1.7+k/2);a=math.atan2(-n[1],-n[0])
                if R.random()<.93 and room(C,c,a,t,k) is not None:
                    K,H=boat(C,c,a,t,k,R.choice(HC),'' if t=='skiff' else nm(),(-1,1),**({} if t=='skiff' else {**o,'cover':R.choice([(34,54,96),(36,70,58),(120,40,40),(206,200,186)])}))
                    for w in(-1,1): b=H.p(.9,H.top(.9),w);rope(C,(*K.xy(b[0],b[1]),ZW+b[2]+.05),(*(p+n*1.+d*w*.9*(1 if d@K.v>0 else -1)),.82),.05,.03);b=H.p(.05,H.top(.05),w);e=p+n*(k+2.6)+d*w*2.1*(1 if d@K.v>0 else -1);rope(C,(*K.xy(b[0],b[1]),ZW+b[2]+.05),(*e,1.25),.1,.03)
                e=p+n*(k+2.6)+d*2.1
                if C.W.contains(Point(e).buffer(.3)): cyl(C.N(e),'wood',e,.1,ZW-.5,1.6,(120,104,84),7)
                s+=4.3
    # kayaks on the low pontoon of the canoe club
    for i in range(6): c=(232+i*3.1,1182.9);M=C.N(c);col=[(212,60,44),(236,186,50),(60,120,170)][i%3];import ships;K=ships.Kit(M,M,c,math.pi/2,1.35);K.tube(M,'frame',[(-2.3,0,.28),(-1.3,0,.24),(0,0,.22),(1.3,0,.24),(2.3,0,.3)],[.03,.2,.28,.2,.03],col,8);K.box(M,'metal',-.15,0,.8,.34,.44,.5,(34,36,38))
    for c in((250,1175),(300,1182),(350,1190),(470,1290),(390,1390),(200,1300),(560,1390)): # buoys
        if C.W.contains(Point(c).buffer(1)): cyl(C.N(c),'frame',V(*c),.28,ZW-.2,ZW+.35,(206,60,40),10,.1)
    import lm_bath;B=lm_bath.full();d=sorted((round(f.distance(B),1),np.round(f.centroid.coords[0]).tolist()) for f in C.fp);print('harbour: boats',C.nb,'nearest to the bath',d[:3])
def extra(P,near,far):
    C=Ctx(P,near,far);quays(C);piers(C);boats(C)
    import lm_harbour_q;lm_harbour_q.things(C)
