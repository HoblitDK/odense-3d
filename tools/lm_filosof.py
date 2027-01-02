"""Filosofgangen, built by hand after two reports from the map: the timber bridge at Munke Mose with weir, island, steps and pedal boats, and the back street behind Teaterhuset.
Plan: OpenStreetMap (bridge, weir, island, concrete steps) and GeoDanmark. Heights: Danmarks Hoejdemodel (upper water 6.6, lower water 5.5, roofs). Looks: slanted and straight-down photos
2025/2026 (Klimadatastyrelsen, CC BY 4.0) and photos on Wikimedia Commons, only looked at. Facts with sources: data/facts/filosof.md
ESTIMATED: wire and post sizes, boulders, sluice gates, number plates on the boats, inner side of the courtyard, door places, the sign of the ice cream shop."""
import copy,math,random,numpy as np,shapely
from common import *
from landmarks import bx,beam
from meshio import Mesh,tri
from lm_harbour import V,face,cyl
from lm_harbour_b import edges,windows,part,orient,frame_of,flat,G0,sign,TALL,SHOP,DOOR,GDOOR,SQUARE,PANED,DANNE
ZONE=Polygon([(430,-600),(600,-600),(600,-330),(430,-330)])
UP,LOW=6.58,5.5
WEIR=[(486.9,-530.4),(486.0,-523.9),(486.2,-519.5),(486.8,-515.6),(488.4,-508.9),(491.4,-504.3),(494.3,-500.7),(498.9,-496.3),(505.9,-491.9),(509.4,-490.6),(515.9,-487.4),(520.2,-482.4),(522.1,-477.6),(523.0,-471.9)]
TERR=[(523.0,-471.9),(519.9,-471.8),(518.0,-471.0),(516.5,-472.1),(514.1,-473.2),(512.2,-473.7),(512.1,-475.6),(511.3,-476.6)]
GATE=[(511.3,-476.6),(500.9,-459.1)];POCK=[(500.9,-459.1),(501.7,-457.3),(502.8,-455.7),(503.5,-454.9),(505.1,-454.0),(507.0,-453.4),(507.6,-451.2)]
LINE=[(499.9,-585.9),(497.6,-569.0),*WEIR,*TERR[1:],*GATE[1:],*POCK[1:]]
UPPER=Polygon([*LINE,(506,-440),(430,-440),(430,-600),(499,-600)]).buffer(0)
ISLE=[(499.8,-485.7),(503.6,-482.6),(513.1,-476.8),(516.6,-475.5),(518.7,-474.9),(519.6,-475.4),(519.7,-477.0),(518.7,-479.6),(517.1,-481.3),(514.4,-483.9),(507.5,-487.8),(502.4,-488.9),(500.3,-488.7),(499.4,-487.5)]
SEATS=[Polygon([(499.4,-533.9),(499.1,-528.3),(499.1,-522.3),(500.2,-515.4),(502.6,-510.5),(505.8,-505.8),(511.8,-499.4),(507.9,-500.6),(502.9,-503.2),(500.8,-504.9),(498.5,-507.5),(495.7,-512.2),(494.3,-516.5),(493.5,-520.7),(493.1,-525.2),(495.4,-525.2),(496.2,-530.4),(497.4,-534.0)]).buffer(0),
 Polygon([(545.2,-466.6),(545.3,-467.4),(545.4,-470.0),(553.0,-474.7),(544.0,-476.9),(540.6,-478.6),(533.9,-484.1),(528.4,-489.4),(524.7,-491.5),(528.4,-486.9),(530.6,-481.0),(531.6,-476.2),(532.2,-472.3),(533.5,-470.1),(534.9,-469.1),(536.7,-468.5)]).buffer(0)]
CONC=(196,194,186);DARK=(92,94,92);RED=(206,34,38);STEEL=(112,118,122);YEL=(240,222,160);BRICK=(190,132,108);SLATE=(104,110,118);TILE=(210,142,116);FELT=(78,82,88);WH=(238,237,230)
PARK_N=Polygon([(506,-366),(533,-353.5),(545,-358),(545,-363.5),(518,-379.5),(512,-372)]);PARK_S=Polygon([(523,-389),(547.5,-375),(560,-371.5),(569,-389),(553,-397),(545.5,-397.5),(541,-396),(535,-400.5),(527,-397)])
def here(): return box(440,-545,600,-335).intersects(AREA)
# ---------- water in two levels ----------
class Two:
    """the river keeps its measured fall far away and is level on each side of the weir near the bridge"""
    def __init__(s,lv,z): s.l=lv;s.z0=z;s.z=z;s.t=1
    def __call__(s,x,n):
        x=np.asarray(x,float);n=np.asarray(n,float);d=np.hypot(x-505,n+485);w=np.clip((130-d)/70,0,1);w=w*w*(3-2*w);return s.l(x,n)*(1-w)+s.z0*w
def terrain():
    import surfaces;G=surfaces.Ground
    if hasattr(G,'_filo'): return
    G._filo=b=G.build
    def build(g):
        for o in g.osm:
            if o['t'].get('amenity')=='parking' and 'g' in o and ZONE.contains(Point(o['g'][0])) and (PARK_N.union(PARK_S)).intersects(poly_of(o) or Point(0,0)): o['t']={**o['t'],'surface':'paving_stones'}
        b(g)
        if not here(): return
        W=LineString(LINE);A,B=[],[]
        for (p,z),lv in zip(g.waterlv,g.wl):
            if p.area<4000 or not p.intersects(W): A.append((p,z));B.append(lv);continue
            cut=W.buffer(1.15)
            for q,zz in((p.intersection(UPPER).difference(cut),UP),(p.difference(UPPER),LOW)):
                for r in polys(q):
                    if r.area>.5: t=Two(lv,zz);t.z=z;A.append((r,z));B.append(t)
        g.waterlv=A;g.wl=B
    G.build=build
def surf(osm):
    import bridges;s=bridges.BY['Slusebroen i Munke Mose'];T=Polygon(ISLE)
    return [('wood',s.D0),('slab',Polygon([(477,-466),(497,-448.5),(503.5,-454.5),(493,-462),(482,-472)])),('teglgraa',PARK_N.buffer(2.6)),('teglgraa',PARK_S.buffer(2)),('setts',T.intersection(Polygon([(508.5,-486),(510,-478),(522,-470),(524,-480),(514,-490)])).difference(s.D0)),('concrete',SEATS[0]),('concrete',SEATS[1]),
        ('teglgul',Polygon([(470.5,-409),(481,-426),(485,-437),(498,-441),(530,-423),(520,-402),(526,-400),(536,-424),(500,-446),(480,-444),(464,-411)]))]
# ---------- helpers ----------
class Ctx:
    def __init__(s,P,near,far): s.P,s.n,s.f=P,near,far;s.void=Mesh()
    def N(s,p):
        from surfaces import tkey
        return s.n.get(tkey(p),s.void)
    def F(s,p):
        from surfaces import tkey
        return s.f.get(tkey(p),s.void)
    def z(s,p): return float(s.P.g.h(p[0],p[1],True)[0])+.1
def seg(pts,step): l=LineString(pts);n=max(1,round(l.length/step));return [V(*l.interpolate(i/n,True).coords[0]) for i in range(n+1)]
def slab(C,pts,w,z0,z1,mat,col,step=2.,near=False):
    """wall of even thickness along a line"""
    Q=seg(pts,step);m=len(Q);T=[Q[min(i+1,m-1)]-Q[max(i-1,0)] for i in range(m)];O=[V(-t[1],t[0])/max(np.linalg.norm(t),1e-6)*w/2 for t in T]
    for i in range(m-1):
        M=(C.N if near else C.F)((Q[i]+Q[i+1])/2);a,b=Q[i],Q[i+1];o,p=O[i],O[i+1];M.quad(mat,(*(b+p),z0),(*(a+o),z0),(*(a+o),z1),(*(b+p),z1),col);M.quad(mat,(*(a-o),z0),(*(b-p),z0),(*(b-p),z1),(*(a-o),z1),col);M.quad(mat,(*(a-o),z1),(*(b-p),z1),(*(b+p),z1),(*(a+o),z1),col)
def bars(C,pts,z,h=1.05,col=STEEL,step=1.8,gap=.13):
    """railing with plain upright bars"""
    Q=seg(pts,step);zf=(lambda q:z) if z is not None else C.z
    for i,q in enumerate(Q):
        g=zf(q);bx(C.N(q),'metal',q,(1,0),(0,1),.06,.06,g-.1,g+h,col)
        if i<len(Q)-1:
            w=Q[i+1];k=zf(w);M=C.N(q);beam(M,'metal',(*q,g+h),(*w,k+h),.055,col);beam(M,'metal',(*q,g+.12),(*w,k+.12),.035,col);n=int(np.linalg.norm(w-q)/gap)
            for j in range(1,n): t=j/n;p=q+(w-q)*t;zz=g+(k-g)*t;beam(M,'metal',(*p,zz+.12),(*p,zz+h),.016,col)
def rock(M,c,z,r,R,col):
    """boulder: a squashed, uneven ball"""
    P=[];n=7;K=[(.0,-.5),(.8,-.3),(1.,.1),(.72,.5),(.0,.68)]
    f=[R.uniform(.72,1.2) for _ in range(n)];a0=R.random()*6.28;e=R.uniform(.65,1.)
    for k,(w,h) in enumerate(K):
        for i in range(n): a=a0+i*6.283/n;u=r*w*f[(i+k//2)%n];P.append((c[0]+math.cos(a)*u,c[1]+math.sin(a)*u*e,z+h*r*.8))
    F=[t for k in range(4) for i in range(n) for t in((k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n),(k*n+i,(k+1)*n+(i+1)%n,(k+1)*n+i))];P=np.array(P);M.add('concrete',P,F,P[:,:2],np.array([[v*(.62 if p[2]<z+.06 else 1.) for v in col] for p in P]))
def roof(M,p,z0,slope,inset,mat,col,top=None,over=.35):
    """hipped roof over any outline: every side rises with the same slope up to `inset` metres in"""
    p=orient(p.buffer(over,join_style='mitre')) if over else p;z0-=over*slope;q=p.buffer(-inset,join_style='mitre');e=p.exterior
    for g in polys(p.difference(q)):
        v,f=tri(g);d=shapely.distance(shapely.points(v),e);z=z0+np.minimum(d,inset)*slope
        for t in f:
            P=np.c_[v[t],z[t]];n=np.cross(P[1]-P[0],P[2]-P[0]);l=np.linalg.norm(n)
            if l<1e-4: continue
            n=n/l;h=V(-n[1],n[0],0);k=np.linalg.norm(h);h=h/k if k>1e-3 else V(1,0,0);M.add(mat,P,[(0,1,2)],np.c_[P@h,P@np.cross(n,h)],col)
    for g in polys(q): M.flat(top or mat,g,z0+inset*slope,FELT if top else col)
def block(s,b,M,hero,p,G,top,cell,hs,mat,col,bay=3.,inner=None,sk=.02,base=None):
    """walls of one part of a house; sides towards another part stay plain"""
    ex=b.p.exterior
    for a,d,n,L in edges(p):
        m=a+d*L/2
        if L<.3: continue
        if ex.distance(Point(m))>.35: M.quad(mat,(*a,inner or G-.3),(*(a+d*L),inner or G-.3),(*(a+d*L),top),(*a,top),col);continue
        windows(s,M,a,d,n,L,G,hs,bay,lambda f,k,nb,n=n,L=L:cell(f,k,nb,n,L),mat,col,hero,top=top)
        if base and L>.6: bx(M,'plaster',m+n*.02,d,n,L+.06,.1,G-.5,G+base[0],base[1])
def dormer(M,c,n,d,z,w=1.5,h=1.5,dp=2.2,col=WH,roofc=TILE):
    q=c-n*dp/2;bx(M,'frame',q,d,n,w,dp,z,z+h,col)
    for g in(-1,1): face(M,'metalroof',[(*(c+n*.12+d*g*(w/2+.1)),z+h),(*(c-n*dp+d*g*(w/2+.1)),z+h),(*(c-n*dp),z+h+w*.5),(*(c+n*.12),z+h+w*.5)],roofc,(*(d*g),1))
    face(M,'frame',[(*(c+n*.01-d*w/2),z+h),(*(c+n*.01+d*w/2),z+h),(*(c+n*.01),z+h+w*.48)],col,(*n,0))
def sky(M,c,n,d,z,sl,w=.8,h=1.15):
    """skylight lying in a roof face; n: outward, sl: slope"""
    k=1/math.hypot(1,sl);u=V(-n[0]*k,-n[1]*k,sl*k);o=V(n[0]*sl*k,n[1]*sl*k,k)*.06;p=V(*c,z)+o;D=V(*d,0);M.quad('glassroof',p-D*w/2-u*h/2,p+D*w/2-u*h/2,p+D*w/2+u*h/2,p-D*w/2+u*h/2,(58,72,84))
# ---------- houses ----------
O=V(481.2,-425.6);U=V(.857,.515);U/=np.linalg.norm(U);T=V(-U[1],U[0]);pt=lambda s,t:O+U*s+T*t
R4=lambda s0,s1,t0,t1:Polygon([pt(s0,t0),pt(s1,t0),pt(s1,t1),pt(s0,t1)])
def theatre(s,b,M,hero):
    """Teaterhuset: yellow front and hall, low curved foyer, slate roof with two small towers, brick wing behind with a mural"""
    p=max(polys(shapely.set_precision(b.p.buffer(0).union(Polygon([(481.2,-425.6),(483.6,-428.9),(494.2,-422.3),(492.2,-419.0)]).buffer(.05,join_style='mitre')),.01)),key=lambda q:q.area);b=copy.copy(b);b.p=p;G=8.0;hall=p.intersection(Polygon([(494.2,-422.3),tuple(pt(60,-3.9)),(540,-440),(501,-450),(500.7,-434.3)]).buffer(0));foy=p.intersection(Polygon([(494.2,-422.3),(500.7,-434.3),(501,-450),(470,-450),(478,-425.5),tuple(pt(12.9,-3.9))]).buffer(0)).difference(R4(-5,60,-3.9,40))
    wing=p.intersection(Polygon([(494,-383),(503,-370),(513,-388.2),(501.1,-393.9)]));ann=p.intersection(Polygon([(480.2,-403.1),(484,-395),(493.1,-390),(497.5,-397)]));rest=p.difference(unary_union([hall,foy,wing,ann]).buffer(.01));belt=rest.intersection(R4(-5,42,-3.95,3.2));rear=rest.difference(belt).intersection(Polygon([(498,-385),(500.5,-397.2),(510.5,-402.6),(516,-406),(525,-400),(512,-385)]));main=rest.difference(unary_union([belt,rear]))
    big=lambda g:orient(max(polys(g.buffer(.02,join_style='mitre')),key=lambda q:q.area));none=lambda *a:None
    hall,foy,wing,ann,belt,rear,main=map(big,(hall,foy,wing,ann,belt,rear,main))
    # big hall: nearly no windows, two white bands, poster fields, two closed gates
    block(s,b,M,hero,hall,G,16.4,none,[(G,8.2)],'plaster',YEL,inner=10,base=(.55,(150,158,164)));M.flat('felt',hall,16.1,FELT)
    for a,d,n,L in edges(hall):
        m=a+d*L/2
        if p.exterior.distance(Point(m))>.35: continue
        for z,h,o in((12.6,.22,.07),(13.5,.16,.06),(16.1,.4,.16)): bx(M,'plaster',m+n*o/2,d,n,L+o,o,z,z+h,WH)
        if hero and L>15 and n[1]<0:
            for x in np.arange(.4,L,.55): bx(M,'plaster',a+d*x+n*.1,d,n,.2,.12,15.9,16.1,WH)
            for x,w,c in((L*.1,5.2,(96,116,142)),(L*.34,4.6,(44,46,50)),(L*.5,4.6,(226,224,214))): bx(M,'cladding',a+d*x+n*.05,d,n,w,.06,9.2,11.3,c);bx(M,'metal',a+d*x+n*.04,d,n,w+.16,.05,9.12,11.38,(70,74,78))
            for x in(L*.74,L*.9): bx(M,'wood',a+d*x+n*.03,d,n,3.,.08,G-.1,11.2,(222,208,160));bx(M,'plaster',a+d*x+n*.05,d,n,3.3,.12,11.2,11.4,WH)
            sign(s,a+d*L*.1+n*.1,9.9,n,4.2,.5,'TEATERHUSET')
    # foyer: one low storey along the curve of the pavement
    block(s,b,M,hero,foy,G,11.6,lambda f,k,nb,n,L:(min(.9,L*.6),.9,1.6,SQUARE,WH,.16,None),[(G,3.3)],'plaster',YEL,bay=2.4,inner=10,base=(.5,(150,158,164)));M.flat('felt',foy,11.35,FELT)
    for a,d,n,L in edges(foy):
        if p.exterior.distance(Point(a+d*L/2))<.35: bx(M,'plaster',a+d*L/2+n*.06,d,n,L+.1,.14,11.45,11.66,WH)
    # front block with tall narrow bands of glass over the foyer
    hs=[(G,4.2),(12.2,7.2)]
    def cb(f,k,nb,n,L):
        if n@U<-.7: return ((1.,2.2,.9,TALL,WH,.16,None) if f else (1.1,1.5,1.3,TALL,WH,.16,None)) if f==0 else (1.,3.,2.,TALL,WH,.18,None)
        if L<16: return (.75,5.8,.7,TALL,WH,.28,None) if f else (1.,1.5,1.4,TALL,WH,.16,None)
        return (.9,1.1,4.6,SQUARE,WH,.14,None) if f else None
    block(s,b,M,hero,belt,G,19.6,cb,hs,'plaster',YEL,bay=2.1,inner=11);M.flat('felt',belt,19.3,FELT)
    for a,d,n,L in edges(belt):
        if L>2: bx(M,'plaster',a+d*L/2+n*.09,d,n,L+.2,.2,19.2,19.62,WH)
    # main house to Ny Vestergade: poster cases below, three tall arched windows in the middle, slate hip
    OCH=(226,188,116);hs=[(G,4.3),(12.3,4.7),(17.,3.3)]
    def cm(f,k,nb,n,L):
        if n@U<-.7: # front
            mid=abs(k-(nb-1)/2)<1.6
            if f==0: return (1.7,2.7,.05,GDOOR,(70,62,54),.3,None) if k in(1,nb//2) else (1.5,1.7,1.2,SHOP,(60,62,64),.15,None)
            if f==1: return (1.5,3.3,.7,TALL,WH,.2,None) if mid else (1.1,2.2,1.,PANED,WH,.16,None)
            return (1.,1.6,.8,PANED,WH,.14,None)
        return (1.,1.5,1.,PANED,WH,.12,None)
    block(s,b,M,hero,main,G,20.4,cm,hs,'plaster',OCH,bay=2.35,inner=14,base=(1.,(168,166,156)))
    for a,d,n,L in edges(main):
        if L>8 and n@U<-.7:
            m=a+d*L/2
            for z,h,o in((12.05,.3,.14),(16.75,.22,.1),(20.05,.45,.34)): bx(M,'plaster',m+n*o/2,d,n,L+o,o,z,z+h,WH)
            bx(M,'plaster',m+n*.015,d,n,L,.04,G,12.05,(186,180,164)) if not hero else None
            nb=max(1,round(L/2.35))
            if hero:
                for k in range(nb):
                    if abs(k-(nb-1)/2)<1.6: # round heads over the tall windows
                        c=a+d*L*(k+.5)/nb+n*.05
                        for j in range(8): t0,t1=j*math.pi/8,(j+1)*math.pi/8;beam(M,'plaster',(*(c+d*math.cos(t0)*.86),16.-.02+math.sin(t0)*.5),(*(c+d*math.cos(t1)*.86),16.-.02+math.sin(t1)*.5),.16,WH)
                sign(s,m+n*.16,11.35,n,5.6,.55,'MOMENTUM',0)
    roof(M,main,20.4,.48,7.6,'slate',SLATE)
    c,u,v,L0,W0=frame_of(main)
    if u@U<0: u=-u
    for x in(-L0*.18,L0*.2): # ridge turrets with louvres
        q=c+u*x;bx(M,'wood',q,u,v,1.5,1.5,23.,25.3,(226,226,220));P=[q+u*i*.95+v*j*.95 for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]
        for i in range(4): face(M,'slate',[(*P[i],25.3),(*P[(i+1)%4],25.3),(*q,28.2)],(84,90,98),(*((P[i]+P[(i+1)%4])/2-q),.5))
        if hero:
            for z in np.arange(23.5,25.1,.22): bx(M,'wood',q,u,v,1.56,1.56,z,z+.05,(150,152,152))
        beam(M,'metal',(*q,28.1),(*q,29.2),.05,(60,62,64))
    # behind: grey-brown gabled part with a red ground floor at the corner, and the brick wing with the mural
    block(s,b,M,hero,rear,G,18.6,lambda f,k,nb,n,L:(1.1,1.5,1.,PANED,WH,.14,None) if k%2==0 or L<7 else None,[(G,3.5),(11.5,3.5),(15.,3.4)],'brick',(150,122,104),bay=2.6,inner=12);roof(M,rear,18.6,.55,5.6,'slate',SLATE)
    def cw(f,k,nb,n,L):
        if n[1]>.3 and n[0]<.75 or L<9 and n[0]<0: return None
        if f==0 and k==nb-1: return (1.,2.2,.05,DOOR,WH,.16,None)
        return (1.25,1.6,.95,PANED,WH,.14,None) if k!=nb//2 else (2.3,1.7,.9,SQUARE,WH,.14,None)
    block(s,b,M,hero,wing,G,18.4,cw,[(G,3.4),(11.4,3.4),(14.8,3.3)],'brick',BRICK,bay=2.5,inner=11);M.flat('felt',wing,18.15,FELT)
    for a,d,n,L in edges(wing):
        if p.exterior.distance(Point(a+d*L/2))>.35: continue
        bx(M,'metalroof',a+d*L/2+n*.05,d,n,L+.1,.16,18.35,18.5,(70,72,76))
        if n[1]>.3 and L>6: # grey gable with pale painted shapes
            bx(M,'plaster',a+d*L/2+n*.02,d,n,L,.05,G-.4,18.3,(170,170,166))
            if hero:
                Rn=random.Random(4);Qd=lambda x,z:(*(a+d*x+n*.055),z)
                for cx,cz,r,c in((L*.28,G+6.6,2.,(196,186,190)),(L*.55,G+4.2,2.3,(150,168,188)),(L*.72,G+7.4,1.6,(208,176,178)),(L*.42,G+2.3,1.3,(214,210,200)),(L*.8,G+2.9,1.2,(132,146,160))):
                    K=[(cx+math.cos(t)*r*(1+.25*math.sin(3*t+cz)),cz+math.sin(t)*r*(1+.2*math.cos(2*t+cx))) for t in np.linspace(0,6.283,15)[:-1]];g=Polygon(K).intersection(box(.3,G+.2,L-.3,G+10));vv,ff=tri(orient(g)) if g.geom_type=='Polygon' else tri(orient(max(polys(g),key=lambda q:q.area)));X=np.array([Qd(*q) for q in vv]);n3=np.cross(X[ff[0][1]]-X[ff[0][0]],X[ff[0][2]]-X[ff[0][0]]);M.add('cladding',X,ff if n3[:2]@n>0 else ff[:,::-1],vv,c,(*n,0))
    block(s,b,M,hero,ann,G,16.4,lambda f,k,nb,n,L:(1.1,1.4,1.,PANED,WH,.12,None),[(G,3.2),(11.2,3.2)],'brick',(150,132,118),bay=2.8,inner=12);M.flat('felt',ann,16.2,FELT)
def red21(s,b,M,hero):
    """Ny Vestergade 21 (1893): red brick on a pale basement, arched windows below, slate roof with skylights. The ice cream shop is in the basement"""
    G=7.9;p=orient(b.p.simplify(.25));E=22.9;hs=[(G+1.3,3.7),(G+5.,3.6),(G+8.6,3.4),(G+12.,3.)];W3=(232,230,222);B3=(196,134,110)
    def cell(f,k,nb,n,L): return None if L<1.2 else (1.08,2.25,.62,DANNE,W3,.16,None) if f<2 else (1.08,1.95,.65,DANNE,W3,.16,None)
    block(s,b,M,hero,p,G,E,cell,hs,'brick',B3,bay=2.35,base=(1.3,(178,180,176)))
    for a,d,n,L in edges(p):
        m=a+d*L/2
        for z,h,o in((hs[1][0]-.12,.24,.07),(hs[2][0]-.1,.18,.06),(hs[3][0]-.1,.16,.05),(E-.55,.55,.2)): bx(M,'brick',m+n*o/2,d,n,L+o,o,z,z+h,(176,116,94))
        if not hero or L<2: continue
        nb=max(1,round(L/2.35))
        for k in range(nb):
            c=a+d*L*(k+.5)/nb+n*.03
            for f in(0,1):
                z=hs[f][0]+.62+2.25;r=.34 if f==0 else .2;K=[(math.cos(t)*.62,math.sin(t)*r) for t in np.linspace(0,math.pi,7)]
                for (x0,y0),(x1,y1) in zip(K,K[1:]): beam(M,'brick',(*(c+d*x0),z+y0),(*(c+d*x1),z+y1),.2,(212,150,118) if f==0 else (150,76,58))
            if k%2==0 or L<6: bx(M,'glassroof',c+n*.03,d,n,.8,.04,G+.35,G+.95,(40,48,54));bx(M,'frame',c+n*.045,d,n,.92,.03,G+.29,G+.35,W3)
            bx(M,'plaster',c+n*.05,d,n,1.3,.14,hs[0][0]+.5,hs[0][0]+.6,(206,202,190))
        if L>12 and n[1]<-.5: # basement shop towards the crossing: sign and door ESTIMATED
            q=a+d*(L-2.6)+n*.06;bx(M,'frame',q,d,n,1.1,.06,G-.2,G+1.85,(70,74,78));sign(s,a+d*(L-4.9)+n*.1,G+.98,n,2.6,.3,'Mosens Isbar',0)
    roof(M,p,E,1.05,3.3,'slate',(92,98,108),top='felt',over=.25);c=V(*p.centroid.coords[0])
    for a,d,n,L in edges(p):
        if L>9:
            for x in np.arange(2.2,L-1.5,3.1): sky(M,a+d*x-n*1.4,n,d,E+1.5,1.05)
    c_,u,v,L0,W0=frame_of(p)
    for x in(-.3,.05,.33): bx(M,'brick',c_+u*L0*x,u,v,.9,.7,E+2.6,E+5.2,(150,84,66))
SP=[V(520.3,-383.9),V(545.45,-369.2),V(558.5,-365.8)]
def flats(s,b,M,hero):
    """Filosofhaven 12-24 (1986): red brick, red tile roof, white balconies to the south, galleries to the north"""
    p=orient(b.p.simplify(.3));G=8.2;E=16.9;hs=[(G,2.9),(G+2.9,2.8),(G+5.7,2.7)]
    def cell(f,k,nb,n,L):
        if L<12: return (1.2,1.3,.9,PANED,WH,.14,None) if k%2==0 else None
        if n[1]<0: return (2.2,2.15,.05,GDOOR,WH,.16,None) if k%2 else (1.3,1.3,.9,PANED,WH,.14,None)
        return (.95,2.05,.05,DOOR,(74,84,92),.14,None) if k%3==0 else (1.1,1.2,1.,PANED,WH,.14,None)
    block(s,b,M,hero,p,G,E,cell,hs,'brick',(208,138,110),bay=2.9);roof(M,p,E,.95,5.1,'tile',(214,146,120))
    for a,d,n,L in edges(p):
        if L<12: continue
        nb=max(1,round(L/2.9))
        for k in range(nb):
            x=L*(k+.5)/nb
            if n[1]<0 and k%2:
                for f in range(3): # white fronts between grey frames
                    z=hs[f][0]
                    if f: bx(M,'concrete',a+d*x+n*.8,d,n,2.9,1.6,z-.18,z+.02,(190,190,186),True)
                    bx(M,'frame',a+d*x+n*1.58,d,n,2.9,.07,z+.08,z+.98,WH)
                    if hero: [bx(M,'metal',a+d*(x+g*1.42)+n*.8,d,n,.05,1.5,z+.9,z+.98,(150,154,156)) for g in(-1,1)]
                for g in(-1,1): bx(M,'concrete',a+d*(x+g*1.5)+n*.8,d,n,.16,1.66,G-.3,E-.6,(186,186,182))
                dormer(M,a+d*x-n*.5,n,d,E+.3)
            elif n[1]<0 and k%4==2 and hero: sky(M,a+d*x-n*2.2,n,d,E+2.1,.95)
            elif n[1]>0 and k%4==1 and hero: sky(M,a+d*x-n*2.2,n,d,E+2.1,.95)
        if n[1]>0:
            for f in(1,2):
                z=hs[f][0];bx(M,'concrete',a+d*L/2+n*.75,d,n,L-1,1.5,z-.18,z,(190,190,186),True);bx(M,'metal',a+d*L/2+n*1.46,d,n,L-1,.05,z+1.,z+1.06,(120,126,130),True)
                if hero: [bx(M,'metal',a+d*x+n*1.46,d,n,.03,.03,z,z+1.,(120,126,130)) for x in np.arange(.6,L-.5,.3)]
            for x in np.linspace(.8,L-.8,max(2,int(L/5))): bx(M,'concrete',a+d*x+n*1.42,d,n,.18,.18,G-.3,hs[2][0],(186,186,182))
def villa(s,b,M,hero):
    """Filosofgangen 17 (1920): white render, steep red hip, round bay to the street, blue parking sign on the west gable"""
    p=orient(b.p.minimum_rotated_rectangle.buffer(-.15,join_style='mitre'));G=7.6;E=14.;W2=(240,237,226);hs=[(G+.9,3.),(G+3.9,2.5)]
    for a,d,n,L in edges(p):
        sg=n@V(-.8,-.6)>.8 and L>5
        def cell(f,k,nb): return None if sg and f==0 and k<nb-1 else (1.,1.5,.75,PANED,WH,.14,None)
        windows(s,M,a,d,n,L,G,hs,2.5,cell,'plaster',W2,hero,top=E);bx(M,'plaster',a+d*L/2+n*.03,d,n,L+.1,.12,G-.5,G+.75,(198,194,182));bx(M,'frame',a+d*L/2+n*.2,d,n,L+.5,.42,E-.22,E-.02,WH,True)
        if sg: # the sign
            m=a+d*(L*.38)+n*.08;bx(M,'frame',m,d,n,3.6,.08,G+1.,G+4.6,(24,62,150));sign(s,m+n*.06,G+1.5,n,1.9,2.4,'P')
        if n@V(.6,-.8)>.8 and L>5: # bay with a small balcony
            c=a+d*L*.55+n*.35;cyl(M,'plaster',c,1.75,G-.4,G+3.9,W2,14);[bx(M,'metal',c+V(math.cos(t),math.sin(t))*1.68,(1,0),(0,1),.03,.03,G+3.9,G+4.8,(34,36,38)) for t in np.linspace(math.atan2(n[1],n[0])-1.5,math.atan2(n[1],n[0])+1.5,15)]
            T_=np.linspace(math.atan2(n[1],n[0])-1.5,math.atan2(n[1],n[0])+1.5,9)
            for t0,t1 in zip(T_,T_[1:]): beam(M,'metal',(*(c+V(math.cos(t0),math.sin(t0))*1.68),G+4.8),(*(c+V(math.cos(t1),math.sin(t1))*1.68),G+4.8),.05,(34,36,38))
            if hero:
                for t in(-.7,0,.7): q=math.atan2(n[1],n[0])+t;w=V(math.cos(q),math.sin(q));s.addwin(c+w*1.76,G+1.7,w,.85,1.5,PANED,WH,int(t*9))
    roof(M,p,E,1.12,5.,'tile',(200,136,112),over=.45);c,u,v,L0,W0=frame_of(p)
    for g in(-1,1): bx(M,'plaster',c+u*g*1.5,u,v,.75,.6,E+3.6,E+6.9,W2)
def phouse(s,b,M,hero):
    """Q-Park Filosoffen (1986): brick panels between steel grid openings, sloping tile band, open roof deck in two half levels"""
    p=orient(b.p.simplify(.3));G=8.2;D1,D2,TOP=15.9,18.,19.9;BR3=(206,134,106);c,u,v,L0,W0=frame_of(p)
    for a,d,n,L in edges(p):
        nb=max(1,round(L/5.2));w=L/nb
        for k in range(nb):
            m=a+d*w*(k+.5);ent=ENT.distance(Point(m))<3.2
            if k%2==0 and not ent: bx(M,'brick',m-n*.15,d,n,w,.3,G-.5,18.4,BR3)
            else: # open bay with a steel grid in front of the dark decks
                bx(M,'concrete',m-n*1.2,d,n,w,.1,G-.5,18.,(44,46,48))
                for z in((11.3,),(14.4,))if ent else ((G-.5,),(11.3,),(14.4,)): bx(M,'concrete',m-n*.3,d,n,w,.5,z[0],z[0]+.9,(168,168,162))
                if hero:
                    for x in np.arange(-w/2,w/2+.01,.65): bx(M,'metal',m+d*x-n*.03,d,n,.06,.06,(11.3 if ent else G),18.4,(146,152,156))
                    for z in np.arange(12. if ent else G+.6,18.4,.65): bx(M,'metal',m-n*.03,d,n,w,.04,z,z+.05,(146,152,156),True)
                else: bx(M,'metal',m-n*.03,d,n,w,.04,12. if ent else G,18.4,(104,108,112))
                if ent:
                    bx(M,'metal',m+n*.12,d,n,4.6,.1,11.2,12.3,(24,62,150));sign(s,m+n*.2,11.4,n,3.6,.7,'P  Filosoffen');bx(M,'metal',m+n*.4,d,n,3.4,.12,10.2,10.4,(226,196,40),True);sign(s,m+n*.48,10.42,n,.9,.3,'2,1 m',0)
        q0,q1=a,a+d*L;face(M,'tile',[(*(q0+n*.25),18.3),(*(q1+n*.25),18.3),(*(q1-n*.55),TOP),(*(q0-n*.55),TOP)],(214,146,120),(*n,.5));face(M,'concrete',[(*(q0-n*.55),D1),(*(q1-n*.55),D1),(*(q1-n*.55),TOP),(*(q0-n*.55),TOP)],(186,186,182),(*-n,0));bx(M,'metalroof',a+d*L/2-n*.5,d,n,L,.3,TOP-.05,TOP+.05,(150,154,156))
        if L>24 and hero or L>24: # saw-tooth stair and vent towers on the long sides
            for x in(L*.28,L*.4,L*.52): q=a+d*x+n*.9
            if L>24 and ENT.distance(Point(q))>12 and n[0]<.3: bx(M,'cladding',q,d,n,2.2,1.9,G-.4,20.6,(220,222,220));face(M,'metalroof',[(*(q-d*1.1-n*.95),22.4),(*(q+d*1.1-n*.95),22.4),(*(q+d*1.1+n*.95),20.6),(*(q-d*1.1+n*.95),20.6)],(206,210,212),(*n,.7));[face(M,'cladding',[(*(q+d*g*1.1-n*.95),20.6),(*(q+d*g*1.1+n*.95),20.6),(*(q+d*g*1.1-n*.95),22.4)],(220,222,220),(*(d*g),0)) for g in(-1,1)]
    inn=p.buffer(-.5,join_style='mitre');gap=Polygon([c+u*x+v*y for x,y in((-L0*.3,-1.6),(L0*.3,-1.6),(L0*.3,1.6),(-L0*.3,1.6))]);sg=1 if v[1]>0 else -1
    N_=Polygon([c+u*x+v*sg*y for x,y in((-60,1.6),(60,1.6),(60,60),(-60,60))]);hi=inn.difference(N_).difference(gap);lo=inn.intersection(N_)
    for q,z in((hi,D2),(lo,D1)):
        for g in polys(q):
            M.flat('asphalt2',g,z,(214,214,210))
            for a,d,n,L in edges(orient(g)):
                if inn.exterior.distance(Point(a+d*L/2))>.4: M.quad('concrete',(*a,D1-3),(*(a+d*L),D1-3),(*(a+d*L),z+.95),(*a,z+.95),(176,176,170));M.quad('concrete',(*(a+d*L),z),(*a,z),(*a,z+.95),(*(a+d*L),z+.95),(190,190,184))
    M.flat('asphalt2',gap,D1-2.8,(120,120,118))
    Rn=random.Random(5)
    for y,z in((-W0*.28,D2),(-W0*.43,D2),(W0*.2,D1),(W0*.4,D1)): # white bays
        for x in np.arange(-L0/2+5,L0/2-4,2.5):
            q=c+u*x+v*sg*y
            if inn.buffer(-1).contains(Point(q)) and inn.buffer(-1).contains(Point(q+v*2.3)): bx(M,'paint',q,v,u,4.6,.1,z+.005,z+.02,(236,236,230))
ENT=Point(503.9,-367.1)
CUSTOM={263323873:theatre,283980029:red21,148316509:flats,148316488:villa,160542663:phouse}
SKIP={200263323873,100263323873,10100263323873} # cut out of the same block by the general builder
GEO={263323873,283980029,148316509,148316488}
# ---------- river ----------
def rapids(C):
    R=random.Random(3);f=lambda L:shapely.LineString(L)
    for L,fall in((WEIR,1),(POCK,1)):
        slab(C,L,.55,4.6,UP+.03,'concrete',(104,106,100),1.2);Q=seg(L,.7);m=len(Q);w=.8
        for i in range(m-1):
            a,b=Q[i],Q[i+1];d=(b-a)/np.linalg.norm(b-a);n=V(d[1],-d[0]);n=n if not UPPER.contains(Point((a+b)/2+n*.9)) else -n;M=C.N(a)
            K=[(-.5,UP+.05),(.28,UP+.045),(.42,UP-.12),(.55,LOW+.35),(.62,LOW+.02)];cc=[(96,116,112),(128,146,142),(178,192,190),(160,176,176),(206,216,216)]
            for (o0,z0),(o1,z1),c0,c1 in zip(K,K[1:],cc,cc[1:]):
                k=R.uniform(.82,1.08);P=[(*(a+n*o0),z0),(*(b+n*o0),z0),(*(b+n*o1),z1),(*(a+n*o1),z1)];k=1.;v=np.cross(np.subtract(P[1],P[0]),np.subtract(P[3],P[0]));F=[(0,1,2),(0,2,3)];F=F if v@V(*n,.6)>0 else [t[::-1] for t in F];M.add('fabric',P,F,[(0,0)]*4,np.clip(np.array([c0,c0,c1,c1])*k,0,255))
            w0,w=w,R.uniform(.5,1.3);P=[(*(a+n*.6),LOW+.03),(*(b+n*.6),LOW+.03),(*(b+n*(.6+w)),LOW+.015),(*(a+n*(.6+w0)),LOW+.015)];v=np.cross(np.subtract(P[1],P[0]),np.subtract(P[3],P[0]));M.add('fabric',P,[(0,1,2),(0,2,3)] if v[2]>0 else [(2,1,0),(3,2,0)],[(0,0)]*4,np.array([(198,210,210)]*2+[(84,104,102)]*2,float))
    # boulders in the shallow water below the weir
    w=[p for p,z in C.P.g.waterlv];low=unary_union([p for p in w if p.area>50 and not UPPER.contains(p.representative_point())]);z=low.intersection(f(WEIR).buffer(13)).difference(f(WEIR).buffer(.9));n=0
    for _ in range(900):
        a,b,c,d=z.bounds;q=V(R.uniform(a,c),R.uniform(b,d))
        if not z.contains(Point(q)) or n>230: continue
        r=R.choice([.22,.28,.35,.45,.6,.85]);g=R.uniform(.8,1.1);rock(C.N(q),q,LOW-.05,r,R,tuple(v*g for v in R.choice([(150,146,138),(128,128,126),(164,156,144)])));n+=1
        if r>.4 and R.random()<.4: # white water behind the stone
            e=V(1,.3)*r;C.N(q).add('fabric',[(*(q+e*1.1),LOW+.02),(*(q+e*2.6+V(-.3,1)*r*.7),LOW+.015),(*(q+e*2.9),LOW+.015),(*(q+e*2.6-V(-.3,1)*r*.7),LOW+.015)],[(0,2,1),(0,3,2)],[(0,0)]*4,(140,158,158),(0,0,1))
def island(C):
    slab(C,[*ISLE,ISLE[0]],.45,4.8,7.05,'concrete',CONC,1.5);slab(C,TERR,.4,4.8,7.5,'concrete',CONC,1.)
    z0=7.05
    import bridges;s=bridges.BY['Slusebroen i Munke Mose'];a,b=V(510.4,-478.2),V(513.1,-482.3);d=(b-a)/np.linalg.norm(b-a);n=V(-d[1],d[0]);n=n if n[0]>0 else -n;m=(a+b)/2;zt=float(s.z(*(m-n*.6)))+.1;h=(zt-6.75)/7
    for i in range(7): bx(C.N(m),'granite',m+n*(.2+i*.36),d,n,4.6,.38,6.2,zt-h*(i+1),(190,186,176))
    for q in((511.9,-477.6),(502.6,-481.6),(491.3,-459.9)): cyl(C.N(V(*q)),'granite',V(*q),.3,6.6,C.z(V(*q))+.75,(168,160,148),9,.24);C.P.solid.append(Point(q).buffer(.35))
def sluice(C):
    """old sluice beside the bridge: upright slabs with round heads, low walkway, dark gates"""
    L=[V(500.8,-459.6),V(503.4,-464.3),V(506.6,-469.4),V(509.9,-473.3)];a,b=V(*GATE[1]),V(*GATE[0]);d=(b-a)/np.linalg.norm(b-a);n=V(-d[1],d[0]);n=n if n[0]>0 else -n
    slab(C,GATE,.3,4.6,UP+.25,'wood',(70,62,54),1.6)
    def pillar(q):
        M=C.N(q);bx(M,'concrete',q,d,n,.55,.34,4.8,9.9,(206,204,196))
        for i in range(6):
            t0,t1=i*math.pi/6,(i+1)*math.pi/6;w=.275;P=[q+d*w*math.cos(t) for t in(t0,t1)];z=[9.9+w*math.sin(t) for t in(t0,t1)]
            M.quad('concrete',*[(*(P[j]+n*.17*g),z[j]) for j,g in((0,1),(1,1),(1,-1),(0,-1))],(206,204,196))
            for g in(-1,1): face(M,'concrete',[(*(q+n*.17*g),9.9),(*(P[0]+n*.17*g),z[0]),(*(P[1]+n*.17*g),z[1])],(206,204,196),(*(n*g),0))
        C.P.solid.append(Point(q).buffer(.3))
    for q in(L[0],L[1]-d*.45,L[1]+d*.45,L[2]-d*.45,L[2]+d*.45,L[3]): pillar(q+n*.35)
    for p,q in zip(L,L[1:]):
        m=(p+q)/2+n*1.15;l=np.linalg.norm(q-p);e=(q-p)/l;k=V(-e[1],e[0]);k=k if k@n>0 else -k;bx(C.N(m),'wood',m,e,k,l,.9,7.05,7.13,(82,76,70),True);bx(C.N(m),'metal',m+k*.43,e,k,l,.04,8.05,8.1,(60,64,68),True)
        for x in np.linspace(-l/2,l/2,4): bx(C.N(m),'metal',m+e*x+k*.43,e,k,.05,.05,7.1,8.05,(60,64,68))
        for x in(-.3,.3): bx(C.N(m),'metal',m+e*x*l-k*.5,e,k,.14,.1,6.,8.6,(54,58,62))
def seats(C):
    """concrete steps to sit on, from the lawn down to the water"""
    for S,side in zip(SEATS,(LineString(WEIR),LineString(WEIR))):
        land=[];e=np.array(S.exterior.coords);l=S.exterior;wa=unary_union([p for p,z in C.P.g.waterlv if p.area>50]);edge=l.intersection(wa.buffer(.6))
        if edge.is_empty: continue
        for k in range(5):
            g=S.difference(edge.buffer(.5+k*1.35)) if k else S;z=5.85+k*.38
            for q in polys(g):
                if q.area<1: continue
                q=orient(q.simplify(.05));M=C.F(V(*q.centroid.coords[0]));M.flat('concrete',q,z+.0,(214,212,204) if k%2==0 else (202,200,192));c=np.array(shapely.segmentize(q.exterior,3).coords)
                for a,b in zip(c,c[1:]): M.quad('concrete',(*a,z-.6),(*b,z-.6),(*b,z),(*a,z),(176,174,166))
def banks(C):
    w=max((p for p,z in C.P.g.waterlv if p.area>50 and p.distance(Point(486,-468))<3),key=lambda p:p.area,default=None)
    if w is None: return
    slab(C,[(492.4,-460.3),(487.6,-463.9),(481.8,-469.2)],.45,4.8,7.85,'concrete',(186,186,180),1.5);bars(C,[(492.4,-460.2),(487.5,-463.8),(481.6,-469.0)],7.85)
    L=[(481.6,-469.3),(479.2,-477),(476.2,-487),(473.6,-497),(471.2,-505.5)];slab(C,L,.6,4.8,7.0,'wood',(112,100,88),2.)
    return L
def pedal(M,c,d,z,num):
    """red pedal boat: two floats, seats, a round hump over the pedals"""
    n=V(-d[1],d[0]);P=lambda x,y,h:(*(c+d*x+n*y),z+h)
    for g in(-1,1):
        K=[(-1.55,.3,.34),(-1.3,.36,.42),(.6,.36,.42),(1.25,.28,.46),(1.65,.08,.5)]
        for (x0,w0,h0),(x1,w1,h1) in zip(K,K[1:]):
            y=g*.42;a,b=[P(x0,y-w0,h0),P(x0,y+w0,h0)],[P(x1,y-w1,h1),P(x1,y+w1,h1)];face(M,'frame',[a[0],b[0],b[1],a[1]],RED,(0,0,1))
            for i,o in((0,-1),(1,1)): q=[P(x0,y+(w0*.8)*o,-.1),P(x1,y+(w1*.8)*o,-.05),b[i],a[i]];face(M,'frame',q,(176,26,32),(*(n*o),0))
        face(M,'frame',[P(-1.55,g*.42-.3,.34),P(-1.55,g*.42+.3,.34),P(-1.5,g*.42+.24,-.1),P(-1.5,g*.42-.24,-.1)],(176,26,32),(*-d,0))
    bx(M,'frame',c-d*.2,d,n,2.2,1.35,z+.12,z+.3,(170,24,30));T_=np.linspace(0,math.pi,7)
    for t0,t1 in zip(T_,T_[1:]): face(M,'frame',[P(.35+.42*math.cos(t0)*-1,-.5,.32+.4*math.sin(t0)),P(.35-.42*math.cos(t0),.5,.32+.4*math.sin(t0)),P(.35-.42*math.cos(t1),.5,.32+.4*math.sin(t1)),P(.35-.42*math.cos(t1),-.5,.32+.4*math.sin(t1))],RED,(*(d*-math.cos((t0+t1)/2)),math.sin((t0+t1)/2)))
    for g in(-.5,.5): face(M,'frame',[P(.35-.42*math.cos(t),g,.32+.4*math.sin(t)) for t in T_],(186,28,34),(*(n*g),0))
    for y in(-.34,.34): bx(M,'frame',c-d*.75+n*y,d,n,.5,.52,z+.3,z+.5,(214,44,46));bx(M,'frame',c-d*1.03+n*y,d,n,.1,.52,z+.3,z+.92,(214,44,46))
    bx(M,'frame',c+d*.28,d,n,.3,.02,z+.66,z+.68,(30,30,32))
def boats(C,L):
    l=LineString(L);R=random.Random(6);n=int((l.length-2)/1.52)
    for i in range(n):
        q=V(*l.interpolate(1.2+i*1.52).coords[0]);e=V(*l.interpolate(1.7+i*1.52).coords[0])-q;e/=np.linalg.norm(e);o=V(e[1],-e[0]);o=o if UPPER.contains(Point(q+o*6)) and q[0]+o[0]*6>q[0] else -o;c=q+o*(2.05+R.uniform(-.1,.1));pedal(C.N(c),c,-o,UP,i+1)
        if i%3==0: bx(C.N(q),'wood',q-o*.5,e,o,.14,.14,6.6,7.75,(64,56,50))
def trees(C):
    P=C.P;T_=P.I.get('tree',[]);isle=Polygon(ISLE).buffer(1.5)
    for q in T_:
        x,n=q[0],-q[2]
        if isle.contains(Point(x,n)): q[5]=8;q[4]=min(q[4],1.05)
        elif q[5]==3 and math.hypot(x-491,n+436)<5: q[5]=1;q[4]=min(q[4],.85)
        elif q[5]==3 and box(465,-500,500,-440).contains(Point(x,n)): q[5]=2
    import lm_bath # nothing grows in the basin of the harbour bath
    o=lm_bath.outline()
    for k in('bush','grassy','holly','pot','tree','table','parasol','statue'):
        if k in P.I: P.I[k][:]=[q for q in P.I[k] if not o.contains(Point(q[0],-q[2]))]
def deck(C):
    """pale strip along the middle of the planks and the joints across"""
    import bridges;s=bridges.BY['Slusebroen i Munke Mose'];X=np.arange(0,s.L+.01,1.);Z=lambda x,v:(*s.pt(np.array(x),v),float(s.z(*s.pt(np.array(x),v)))+.112)
    for a,b in zip(X,X[1:]): M=C.N(s.pt(np.array(a),.5));face(M,'wood',[Z(a,.49),Z(b,.49),Z(b,.51),Z(a,.51)],(226,214,194),(0,0,1))
    for x in np.arange(.15,s.L,.3): M=C.N(s.pt(np.array(x),.5));face(M,'metal',[Z(x,.01),Z(x+.018,.01),Z(x+.018,.99),Z(x,.99)],(52,46,40),(0,0,1))
def extra(P,near,far):
    C=Ctx(P,near,far);trees(C)
    if not here(): return
    deck(C);rapids(C);island(C);sluice(C);seats(C);L=banks(C)
    if L: boats(C,L)
    # fieldstones along the street side below the bridge
    R=random.Random(9);w=unary_union([p for p,z in P.g.waterlv if p.area>50]);b=w.boundary;F=LineString([(507.5,-450.5),(521,-443),(545,-430),(570,-418)]).buffer(6)
    if b is None: return # test area without this block
    g=b.intersection(F)
    for l in getattr(g,'geoms',[g]):
        if l.geom_type!='LineString': continue
        for x in np.arange(0,l.length,.42):
            q=V(*l.interpolate(x).coords[0])
            for h in(0,.34,.66): c=q+V(R.uniform(-.12,.12),R.uniform(-.12,.12));v=R.uniform(.78,1.1);rock(C.N(q),c,LOW+.1+h,R.uniform(.24,.34),R,(158*v,150*v,140*v))
    print('filosof: triangles near',sum(m.tris() for m in near.values()))
