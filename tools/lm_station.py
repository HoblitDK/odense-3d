"""Odense station quarter: railway bed, platforms, overhead line, Byens Bro and the station square. The buildings are in lm_station_b.py.
Sources: OpenStreetMap geometry, the Danish height model (bridge deck heights are measured in it), photos with a free licence on Wikimedia Commons for looks."""
import math,random,numpy as np,shapely
import common,surfaces,props
from common import *
from meshio import Mesh,tri
from surfaces import tkey,Ground
from landmarks import bx,trim,beam
from scipy.ndimage import gaussian_filter,gaussian_filter1d,grey_opening,grey_closing,distance_transform_edt
ZONE=box(440,440,1130,770)
RUST=(150,70,50);DARK=(70,76,80);PALE=(206,208,206);BUFF=(184,162,128);GREY=(150,156,158)
CYC=263719741;WALK=376969681;OUTL=591537479
BW={CYC,WALK,454679005}        # ways that run on the bridge
LINKS=(432556980,432556982,432556988)               # short links to the lift towers
INDOOR={777542218,919359048,319413155,319413158,319413159,319413161,319413162,321088918,432556985,*LINKS,963727732}   # upper floors, staff paths and two stubs at the bridge that end above lower paths: not ridden
NOSTEPS={451952652,454502888,401564356,432556981,432556989,963727696,963727697,963727698,129517469,129517470,129517471,319413157,319413160}
PLAT=(129517465,129517466,129517467)
TOP=.75                                             # platform surface 0.55 m above the rails (OSM height), rails lie 0.3 m above the bed; 0.1 m is paving
_o=None
def ob(i):
    global _o
    if _o is None: _o={e['id']:e for e in load_osm() if 'g' in e}
    return _o[i]
def ln(i): return LineString(ob(i)['g'])
_g={}
def geo():
    """shapes used by several steps, made once"""
    if _g: return _g
    out=poly_of(ob(OUTL));arms=unary_union([box(540,643.4,553.9,656),Polygon([(560,460),(580,466),(574.5,482.6),(563,482.6)])])
    deck=unary_union([out.difference(arms),ln(CYC).buffer(2.35,cap_style='flat'),ln(WALK).buffer(1.9,cap_style='flat'),ln(454679005).buffer(1.6),*[ln(i).buffer(1.25,cap_style='flat') for i in LINKS]]).buffer(.4).buffer(-.4)
    _g['deck']=max(polys(deck),key=lambda q:q.area);_g['deck']=Polygon(_g['deck'].exterior,[r for r in _g['deck'].interiors if Polygon(r).area>6])
    _g['arms']=[q for q in polys(out.intersection(arms))]
    # measured deck heights along the two lanes (top of the height model inside the outline), smoothed
    def prof(i,S,Z): L=ln(i);s=np.arange(0,L.length+.5,1.);return L,gaussian_filter1d(np.interp(s,S,Z),5,mode='nearest')
    _g['prof']=[prof(CYC,(0,12,102,126,150,174,186,198,210,222,240,258,276,300,316,322),(14.1,14.45,20.2,21.3,21.9,22.55,22.6,22.4,22.,21.3,20.1,19.,17.8,16.1,14.8,14.35)),prof(WALK,(0,12,102,126,150,174,192,210,222,234,248,263),(14.1,14.45,20.2,21.2,22.1,22.6,22.7,22.4,21.9,21.1,20.4,20.15))]
    E=[e for e in load_osm() if e['t'].get('railway')=='rail' and 'g' in e and 'tunnel' not in e['t'] and LineString(e['g']).intersects(ZONE)]
    _g['rail']=[(LineString(e['g']),e['t'],e['id']) for e in E]
    _g['plat']=[poly_of(ob(i)) for i in PLAT]
    R=unary_union([l.buffer(5) for l,t,i in _g['rail']]+[p.buffer(2.5) for p in _g['plat']]);_g['bed']=R.buffer(9).buffer(-9).intersection(ZONE)
    shapely.prepare(_g['deck']);return _g
def deckz(x,n):
    """deck height of Byens Bro; follows the nearer of the two lanes"""
    P=shapely.points(x,n);W=Z=0
    for L,z in geo()['prof']: s=L.project(P) if np.ndim(P)==0 else shapely.line_locate_point(L,P);d=shapely.distance(L,P);w=1/(d+.3)**3;Z=Z+w*np.interp(s,np.arange(len(z)),z);W=W+w
    z=Z/W
    for e in((651,693),(595.5,459)): w=np.clip((shapely.distance(P,Point(e))-2.5)/13,0,1);w=w*w*(3-2*w);z=z*w+(dtm(x,n)+.02)*(1-w)   # the ramps meet the ground without a step
    return z
# ---------- terrain ----------
def _fill(H,M,x0,n0):
    """replace masked cells by the smooth surface that joins their surroundings"""
    from scipy.sparse import coo_matrix;from scipy.sparse.linalg import spsolve
    j,i=np.nonzero(M);k=-np.ones(M.shape,int);k[j,i]=range(len(j));r=[range(len(j))];c=[range(len(j))];v=[np.full(len(j),4.)];b=np.zeros(len(j))
    for a,d in((1,0),(-1,0),(0,1),(0,-1)):
        q=k[j+a,i+d];m=q>=0;r.append(np.nonzero(m)[0]);c.append(q[m]);v.append(np.full(m.sum(),-1.));b+=np.where(m,0,H[j+a,i+d])
    H[j,i]=spsolve(coo_matrix((np.concatenate(v),(np.concatenate([np.asarray(a) for a in r]),np.concatenate([np.asarray(a) for a in c])))).tocsr(),b)
def terrain():
    g=geo();x0,n0,x1,n1=430,440,1140,780;i0,j0=x0-common.GX,n0-common.GN;S=common._H[j0:j0+n1-n0,i0:i0+x1-x0];H=S.astype(float).copy();X,N=np.meshgrid(np.arange(x0,x1),np.arange(n0,n1));C=lambda p:shapely.contains_xy(p,X,N)
    # the survey holds the bridge, its stairs and towers as solid ground: take them out
    br=C(unary_union([g['deck'],*g['arms']]).buffer(5))|C(box(541,546,556,597));low=C(unary_union([Point(651,693).buffer(13),Point(595.5,459).buffer(13)]));br&=~low;br[[0,-1]]=False;br[:,[0,-1]]=False;_fill(H,br,x0,n0)
    # railway ground: level out platforms, spoil heaps and pits; fades out over 7 m at the edge of the railway land
    import bridges;m=C(g['bed'])&~C(Point(753.6,668.6).buffer(30))&~C(unary_union([s.D0.buffer(14) for s in bridges.SITES])) # the survey is open where a road passes below the tracks
    e=np.clip((distance_transform_edt(m))/7,0,1);B=gaussian_filter(grey_opening(grey_closing(H,11),27),6);H=H*(1-e)+B*e
    S[:]=H
# ---------- decks: surfaces that lie above the terrain ----------
# The ground builder knows straight bridge planes only. These wrappers give it free-form decks (bridge and platforms); nothing else changes.
def _decks():
    g=geo();return [(g['deck'],2.7,deckz)]+[(p,0.,lambda x,n:dtm(x,n)+TOP) for p in plat_open()]
def plat_open():
    """platforms without the strip below the bridge, which is drawn apart: one ground builder height for each spot"""
    c=geo()['deck'].buffer(2.9);return [q for p in geo()['plat'] for q in polys(p.difference(c))]
_D=None
_h,_build,_deckgeo=Ground.h,Ground.build,Ground.deckgeo
def h(g,x,n,deck=False):
    global _D
    z=_h(g,x,n,deck)
    if deck:
        x=np.atleast_1d(np.asarray(x,float));n=np.atleast_1d(np.asarray(n,float))
        if _D is None: _D=[(p.buffer(max(r,.05)),p.buffer(.05),f) for p,r,f in _decks()];[shapely.prepare(q) for d in _D for q in d[:2]]
        for big,p,f in _D[::-1]:
            a=big.bounds;m=(x>a[0])&(x<a[2])&(n>a[1])&(n<a[3]);m[m]=shapely.contains_xy(big,x[m],n[m])
            if m.any(): v=f(x[m],n[m]);z[m]=np.maximum(v,z[m]) if f is deckz else v
    return z
def high():
    """the part of the bridge that stands clear of the ground"""
    if 'high' not in _g:
        d=geo()['deck'];q=[c for _,c in surfaces.cells(d,2) for c in polys(c) if deckz(c.centroid.x,c.centroid.y)-dtm(c.centroid.x,c.centroid.y)>.8];_g['high']=unary_union(q).buffer(2.8)
    return _g['high']
def build(g):
    """ways on the bridge lose the bridge tag (the deck is made here); ground level ways are cut where they pass below it, because the map has one height for each spot"""
    osm=g.osm;o=[];H=high();cut=[]
    for e in osm:
        t=e['t']
        if e['id'] in INDOOR: continue
        if e['id'] in BW: e={**e,'t':{**{k:v for k,v in t.items() if k not in('bridge','layer')},'width':'3.4' if e['id']==CYC else '2.9' if e['id']==WALK else '2.4'}}
        elif t.get('highway')=='footway' and 'g' in e and len(e['g'])==2 and 5<LineString(e['g']).length<7 and math.dist(e['g'][-1],(845.1,509.1))<.3: e={**e,'g':np.array([e['g'][0],e['g'][0]*.6+e['g'][1]*.4])}   # the path to the main doors ends at the wall
        elif 'highway' in t and 'g' in e and t['highway'] in surfaces.W and LineString(e['g']).intersects(H):
            r=LineString(e['g']).difference(H);P=dict((tuple(np.round(c,3)),k) for c,k in zip(e['g'],e['nd']))
            for k,q in enumerate([r] if r.geom_type=='LineString' else r.geoms):
                if q.length>5: c=np.array(q.coords);o.append({**e,'t':{a:b for a,b in t.items() if a!='bridge'},'g':c,'nd':[P.get(tuple(np.round(v,3)),('cut',e['id'],k,j)) for j,v in enumerate(c)]})
            cut.append(e['id']);continue
        o.append(e)
    g.osm=o
    try: _build(g)
    finally: g.osm=osm
    D=_decks();g.deckU=unary_union([g.deckU,*[d[0] for d in D]]);print('station: cut below Byens Bro',cut)
Ground.h,Ground.build=h,build
_pi=props.Props.__init__
def _props(s,osm,g,b):
    o=[];D=geo()['deck'].buffer(1.5)
    for e in osm: # fences below the bridge would be lifted onto it
        if e['id'] in NOSTEPS: continue
        if 'barrier' in e['t'] and 'g' in e and len(e['g'])>1 and LineString(e['g']).intersects(D):
            q=LineString(e['g']).difference(D);o+=[{**e,'g':np.array(l.coords)} for l in ([q] if q.geom_type=='LineString' else q.geoms) if l.length>1]
        else: o.append(e)
    _pi(s,o,g,b)
props.Props.__init__=_props
# ---------- surfaces ----------
def surf(osm):
    g=geo();R=[];dk=g['deck']
    for p in g['plat']: c=dk.buffer(2.9);R+=[('asphalt',p.buffer(-.95).difference(c)),('concrete',p.difference(p.buffer(-.95)).difference(c))]
    R.append(('asphalt',unary_union([poly_of(ob(454507023)),poly_of(ob(564242137))])))
    green=unary_union([p for e in osm if e['t'].get('landuse') in('grass','forest','meadow','flowerbed') or e['t'].get('leisure') in('park','garden') or e['t'].get('natural') in('scrub','wood') for p in [poly_of(e)] if p is not None and p.intersects(ZONE)])
    ways=unary_union([LineString(e['g']).buffer(surfaces.width(e['t'])/2+.05) for e in osm if 'g' in e and e['t'].get('highway') in('cycleway','footway','path') and LineString(e['g']).intersects(ZONE)]);bed=g['bed']
    # the station square and the streets round it are paved (photos); the map leaves the ground between its paths open
    sq=Polygon([(552,425),(700,455),(800,466),(985,470),(985,512),(958,548),(770,545),(640,530),(590,512),(600,508),(545,505)]).difference(unary_union([green,ways,bed,dk]))
    R.append(('klinker',sq));R.append(('slab',ways.intersection(box(560,425,985,552)).difference(unary_union([ln(896747272).buffer(1.35),ln(CYC).buffer(3),ln(376969680).buffer(2)]))))
    north=Polygon([(632,606),(806,611),(806,640),(790,645),(734,641),(668,637),(640,628)]).difference(unary_union([*g['plat'],ways]));R.append(('asphalt',north))   # bus and taxi ground north of the tracks
    east=bed.intersection(box(862,540,1130,620)).difference(unary_union([l.buffer(3.4) for l,t,i in g['rail']]));R.append(('grass',east))
    R.append(('ballast',bed.difference(unary_union([*g['plat'],dk.buffer(0),east,north,sq]))))
    return [(m,p) for m,p in R if not p.is_empty]
# coloured block paving: the setts texture with a tint. klinker = yellow-buff clinker of the station quarter, tegl, teglgul, teglgraa = red-brown, yellow and grey-brown brick of the shopping streets (all from photos)
import ride,lod
KL={'klinker':(226,206,180),'tegl':(196,136,112),'teglgul':(222,202,172),'teglgraa':(176,158,142)};ride.CL.update({k:5 for k in KL});KL['setts']=(228,216,198);_drape,_tints=Ground.drape,lod.tints
def drape(g,tiles,mat,*a):
    if mat not in KL: return _drape(g,tiles,mat,*a)
    T={k:Mesh() for k in tiles};_drape(g,T,'setts',*a)
    for k,m in T.items():
        for c in m.m.get('setts',()): tiles[k].m.setdefault('setts',[]).append((*c[:4],np.broadcast_to(np.array(KL[mat],float),c[4].shape),c[5]))
def tints():
    o=_tints();o.update({k:o['setts']*(np.array(v)/255)**2.2 for k,v in KL.items()});return o
Ground.drape,lod.tints=drape,tints
# ---------- drawing helpers ----------
def tube(M,mat,c,z0,z1,r0,r1,k,col,top=True):
    a=np.arange(k+1)*2*math.pi/k;A=[(c[0]+math.cos(t)*r0,c[1]+math.sin(t)*r0,z0) for t in a];B=[(c[0]+math.cos(t)*r1,c[1]+math.sin(t)*r1,z1) for t in a]
    N=[(math.cos(t),math.sin(t),0) for t in a];M.add(mat,A+B,[f for i in range(k) for f in((i,i+1,k+2+i),(i,k+2+i,k+1+i))],[(t*r0,0) for t in a]+[(t*r0,z1-z0) for t in a],col,N+N)
    if top: M.add(mat,B[:k],[(0,i,i+1) for i in range(1,k-1)],[(0,0)]*k,col)
def strip3(M,mat,A,B,col,flip=False,both=False):
    """quads between two equally long 3d lines"""
    s=0
    for a,b,c,d in zip(A,A[1:],B[1:],B):
        L=float(np.linalg.norm(np.subtract(b,a)));w=float(np.linalg.norm(np.subtract(d,a)));uv=[(s,0),(s+L,0),(s+L,w),(s,w)];s+=L
        if not flip or both: M.quad(mat,a,b,c,d,col,uv)
        if flip or both: M.quad(mat,b,a,d,c,col,uv)
def wire(M,p,q,w=.025,col=(60,58,56)):
    """thin wire: two crossed strips"""
    p,q=np.array(p,float),np.array(q,float);d=q-p;s=np.array([-d[1],d[0],0]);s*=w/2/max(np.linalg.norm(s),1e-6);u=np.array([0,0,w/2])
    for e in(s,u): M.quad('metal',p-e,q-e,q+e,p+e,col);M.quad('metal',q-e,p-e,p+e,q+e,col)
def zb(p): return float(dtm(*p))
def pathd(P,p,r=4.): return min([P.wl[i].distance(Point(p)) for i in P.wt.query(Point(p).buffer(r))],default=r)
def clear(P,p,r,kinds=('lamp','tree','busstop','bush')):
    """take away general street furniture where it would block an entrance"""
    c=Point(p).buffer(r)
    for k in kinds: P.I.get(k,[])[:]=[q for q in P.I.get(k,[]) if not c.contains(Point(q[0],-q[2]))]
    P.solid[:]=[q for q in P.solid if q.area>7 or not c.contains(q.centroid)]
# ---------- Byens Bro ----------
def openends(c):
    """places where the railing leaves room: ramp ends, heads of the two stairs, lift doors"""
    return [Point(651,693).buffer(3.6),Point(595.5,458.8).buffer(3.6),Point(568.2,482.4).buffer(2.6),Point(554.6,641.1).buffer(2.3),*[Point(ln(i).coords[0]).buffer(1.5) for i in LINKS]]
def bridge(P,near,far):
    g=geo();d=g['deck'];H=high()
    for (i,j),c in surfaces.cells(d,TILE): # buff coating on both lanes, grey strip between them
        if (i,j) not in far: continue
        A=ln(CYC);B=ln(WALK);mid=[]
        for s in np.arange(88,222,2.): p=np.array(A.interpolate(s).coords[0]);q=np.array(B.interpolate(B.project(Point(p))).coords[0]);mid.append(p+(q-p)*(.5 if np.linalg.norm(p-q)<9 else .4))
        mid=gaussian_filter1d(np.array(mid),4,axis=0,mode='nearest');st=LineString(mid).buffer(.42,cap_style='flat')
        for mat,q,col,l in(('felt',c.difference(st),BUFF,.125),('felt',c.intersection(st),(92,92,92),.125)):
            for _,e in surfaces.cells(q,4):
                for e in polys(e):
                    if e.area>.01: far[i,j].flat(mat,e,0,col,hf=lambda x,n:deckz(x,n)+l)
    # edge line of the cycle lane and dashes between the directions
    for off,dash in((1.65,0),(-1.65,0),(0,1)):
        L=ln(CYC)
        for s in np.arange(3,L.length-3,3. if dash else 2.):
            p,q=[np.array(L.interpolate(s+k).coords[0]) for k in(0,1.3 if dash else 2)];e=(q-p)/np.linalg.norm(q-p);n=np.array([-e[1],e[0]]);p,q=p+n*off,q+n*off;k=tkey(p)
            if k in near and d.buffer(-.3).contains(LineString([p,q])): w=n*.06;near[k].quad('paint',*[(*c,deckz(*c)+.14) for c in(p-w,q-w,q+w,p+w)],(236,234,226))
    op=unary_union(openends(0));rings=[(d.exterior,1)]+[(r,1) for r in d.interiors]
    for r,_ in rings:
        c=np.array(shapely.segmentize(LineString(r.coords),2.).coords);c=c[np.r_[True,np.linalg.norm(np.diff(c,axis=0),axis=1)>.05]]
        ccw=r.is_ccw;hole=r is not d.exterior
        if ccw==hole: c=c[::-1]                                  # deck on the left, so the outside is on the right
        z=deckz(c[:,0],c[:,1])
        for a,b,za,zb_ in zip(c,c[1:],z,z[1:]):
            k=tkey(a)
            if k not in far: continue
            M,F=near[k],far[k];L=np.linalg.norm(b-a);e=(b-a)/L;n=np.array([e[1],-e[0]]);m=(a+b)/2;gd=zb(m);hi=(za+zb_)/2-gd;dp=min(.34,max(hi+.2,.1))
            F.quad('cladding',(*a,za-dp),(*b,zb_-dp),(*b,zb_+.14),(*a,za+.14),PALE)                                    # edge beam
            if hi>1.3: ia,ib=a-n*1.5,b-n*1.5;F.quad('cladding',(*ib,zb_-.95),(*b,zb_-dp),(*a,za-dp),(*ia,za-.95),(168,172,172)) # slanting side of the steel box
            if op.contains(Point(m)): continue
            P.solid.append(LineString([a-n*.18,b-n*.18]).buffer(.16))
            o=n*.34;A,B=(a+o*.1,b+o*.1);h_=1.26                                                                       # railing leans outwards
            for x in np.arange(.07,L,.14): p=A+e*x;q=p+o;y=za+(zb_-za)*x/L;w=e*.035;M.quad('metal',(*(p-w),y+.1),(*(p+w),y+.1),(*(q+w),y+h_),(*(q-w),y+h_),DARK);M.quad('metal',(*(p+w),y+.1),(*(p-w),y+.1),(*(q-w),y+h_),(*(q+w),y+h_),(56,62,66))
            beam(F,'cladding',(*(A+o-e*.02),za+h_+.03),(*(B+o+e*.02),zb_+h_+.03),.13,(150,156,160));beam(M,'metal',(*A,za+.16),(*B,zb_+.16),.05,DARK)
    in_=d.buffer(-1.5)
    for (i,j),q in surfaces.cells(in_,TILE):
        if (i,j) in far:
            for _,e in surfaces.cells(q,8):
                for e in polys(e):
                    if e.area>.05 and deckz(e.centroid.x,e.centroid.y)-zb(e.centroid.coords[0])>1.2: far[i,j].flat('cladding',e,0,(150,154,154),True,hf=lambda x,n:deckz(x,n)-.95)
    rl=unary_union([l.buffer(2.2) for l,t,i in g['rail']]);road=unary_union([w['l'].buffer(1.5) for w in P.g.ride if w['l'].distance(d)<12 and w['id'] not in BW])
    for L,S in((ln(CYC),(40,58,76,94,258,276,292)),(ln(WALK),(118,134,152,171,190,211,228,246))): # columns, moved along the deck until they stand between the tracks
        for s0 in S:
            for s in sorted(np.arange(s0-7,s0+7.1,.5),key=lambda v:abs(v-s0)):
                p=np.array(L.interpolate(s).coords[0]);k=tkey(p)
                if not rl.intersects(Point(p).buffer(.5)) and not road.intersects(Point(p).buffer(.5)) and k in far: tube(far[k],'concrete',p,zb(p)-.4,float(deckz(*p))-.9,.42,.5,10,(176,176,172),False);P.solid.append(Point(p).buffer(.5)) if deckz(*p)-zb(p)>9 else None;break
    # mast and stays. Place from OSM outline and photos; height and stay points ESTIMATED
    m=np.array([569.3,499.5]);k=tkey(m);z0=zb(m);top=z0+46
    if k in far:
        F=far[k];tube(F,'cladding',m,z0-.3,z0+14,.5,.62,12,(226,228,226),False);tube(F,'cladding',m,z0+14,top,.62,.07,12,(232,234,232));tube(F,'concrete',m,z0-.3,z0+.5,1.1,1.0,12,(150,150,146));P.solid.append(Point(m).buffer(1.))
        for q in((556.6,530),(566.2,530),(554.9,549),(564.4,547)): wire(F,(*m,z0+39),(*q,float(deckz(*q))+.2),.11,(190,194,194))
        for q in((588,483.5),(590.5,486)): wire(F,(*m,z0+39),(*q,zb(q)+.2),.11,(190,194,194));tube(F,'concrete',q,zb(q)-.3,zb(q)+.5,.5,.45,8,(160,160,156));P.solid.append(Point(q).buffer(.5))
    # the two open stairs
    for a,b,w in(((573.2,468.8),(568.2,482.8),4.6),((543.3,648.8),(554.6,641.0),4.)):
        a,b=np.array(a),np.array(b);k=tkey(b)
        if k not in far: continue
        za,zt=zb(a)+.1,float(deckz(*b))+.1;L=np.linalg.norm(b-a);e=(b-a)/L;n=np.array([-e[1],e[0]]);N=int(round((zt-za)/.165))
        for i in range(N): z=za+(zt-za)*(i+1)/N;bx(near[k],'concrete',a+e*L*(i+.5)/N,e,n,L/N+.04,w,z-.2,z,(196,194,188))
        for sg in(-1,1):
            p,q=a+n*sg*(w/2+.1),b+n*sg*(w/2+.1)
            for s,f in((1,0),(-1,1)): far[k].quad('cladding',*([(*(p+n*sg*.05*s),za-.3),(*(q+n*sg*.05*s),zt-.3),(*(q+n*sg*.25),zt+1.15),(*(p+n*sg*.25),za+1.15)][::1 if (s*sg<0) else -1]),(92,98,102))
            beam(far[k],'cladding',(*(p+n*sg*.25),za+1.17),(*(q+n*sg*.25),zt+1.17),.12,(150,156,160));beam(near[k],'metal',(*(p-n*sg*.25),za+.9),(*(q-n*sg*.25),zt+.9),.05,(190,192,192));P.solid.append(LineString([p,q]).buffer(.2))
        beam(near[k],'metal',(*a,za+.95),(*b,zt+.95),.05,(190,192,192));far[k].quad('cladding',(*(b-n*w/2),zt-.5),(*(a-n*w/2),za-.3),(*(a+n*w/2),za-.3),(*(b+n*w/2),zt-.5),(130,132,132))
    # light in the handrail (photo): the baked lamp light without a post
    for L in(ln(CYC),ln(WALK)):
        for s in np.arange(6,L.length-4,15.): p=L.interpolate(s).coords[0];P.I.setdefault('lamp',[]).append([round(p[0],2),round(float(deckz(*p))+.1,2),round(-p[1],2),0,.01,1]) if inside(*p) else None
def tower(s,b,M,hero):
    """lift and stair tower between platform and bridge: dark ribbed steel with rounded ends, stair wound round it"""
    o=np.array(b.p.centroid.coords[0]);zt=float(deckz(560,o[1]))+.1;z0=zb(o);z1=zt+4.6;p=b.p.buffer(.55);c=np.array(shapely.geometry.polygon.orient(p,1).exterior.coords)
    from landmarks import ring
    q=ring(p,.55 if hero else 1.6);k=len(q)
    for i in range(k):
        a,d=q[i],q[(i+1)%k];M.quad('cladding',(*a,z0),(*d,z0),(*d,z1),(*a,z1),(58,62,68) if i%4 else (40,43,48))
        if hero and i%2==0: e=(d-a)/np.linalg.norm(d-a);bx(M,'metal',a+np.array([e[1],-e[0]])*.02,e,(e[1],-e[0]),.05,.06,z0+.3,z1,(36,39,44))
    M.flat('felt',p,z1,(60,62,66))
    bx(M,'cladding',o+np.array([2.6,0]),(1,0),(0,1),.5,1.7,zt,zt+2.5,(26,28,30));bx(M,'glassroof',o+np.array([2.9,0]),(1,0),(0,1),.06,1.3,zt,zt+2.3,(90,104,112))
    w={592641356:401564356,592641357:432556981,592641358:432556989}[b.id];L=LineString(np.array(shapely.geometry.polygon.orient(p.buffer(.85),-1).exterior.coords));st=L.project(Point(o[0]+4,o[1]-1.2));z=z0+TOP+.1;N=42;run=L.length-2.6
    for i in range(N if hero else 0):
        t=np.array(L.interpolate((st+run*(i+.5)/N)%L.length).coords[0]);u=np.array(L.interpolate((st+run*(i+.5)/N+.2)%L.length).coords[0])-t;u/=np.linalg.norm(u);v=np.array([-u[1],u[0]]);y=z+(zt-z)*(i+1)/N
        bx(M,'concrete',t,u,v,run/N+.1,1.5,y-.17,y,(176,174,168),True);out=v if (t-o)@v>0 else -v;bx(M,'metal',t+out*.74,u,v,run/N+.06,.03,y,y+1.05,(74,80,84))
# ---------- platforms ----------
ANG=math.atan2(15.3-.0,261.)                                     # direction of platforms and tracks here
def canopy(s,b,M,hero):
    """platform roof: flat grey deck on a row of steel posts (photos)"""
    from buildings import obb
    p=b.p;c,u,v,L,W,_=obb(p);u=u*np.sign(u[0]);v=np.array([-u[1],u[0]]);z=zb(c)+TOP+.1;h=3.7;R=lambda x,y:c+u*x+v*y
    M.flat('felt',p,z+h+.42,(150,154,152));M.flat('cladding',p,z+h,(214,212,204),True);q=np.array(shapely.geometry.polygon.orient(p,1).exterior.coords)
    for a,d in zip(q,q[1:]):
        if np.linalg.norm(d-a)>.1: M.quad('cladding',(*a,z+h-.04),(*d,z+h-.04),(*d,z+h+.5),(*a,z+h+.5),(96,102,106))
    for x in np.arange(-L/2+14,L/2,14): bx(M,'cladding',R(x,0),u,v,.2,W-.6,z+h+.42,z+h+.5,(120,124,124)) # joints in the roof
    n=max(2,round(L/9.5))
    for i in range(n):
        x=((i+.5)/n-.5)*(L-3);a=R(x,0);bx(M,'metal',a,u,v,.24,.24,z-.6,z+h,(86,92,96))
        if hero:
            bx(M,'metal',a,u,v,.2,W*.72,z+h-.3,z+h,(86,92,96))
            if L>40 and i%2: # strip lights below the roof
                s.addwin(a+v*1.6,z+h-.16,v,1.5,.12,3,(230,230,226),7)
    if not hero or L<40: return
    i=(432556991,432556983,432556987).index(b.id);tr=((1,2),(3,4),(5,6))[i]
    for x in(-L*.33,0,L*.33):
        a=R(x,0)+u*2.6
        for sg in(-1,1): # name boards across the platform, track numbers, hanging clocks
            f=u*sg;bx(M,'metal',a+f*.06,u,v,.05,2.9,z+2.55,z+3.0,(28,36,60));s.signs.append([*(a+f*.1),z+2.6,*f,2.4,.34,'Odense',1])
        k=R(x,0)+u*6;tube(M,'metal',k,z+3.0,z+h,.03,.03,6,(50,52,54),False)
        for sg in(-1,1): bx(M,'metal',k+u*sg*.05,u,v,.08,.62,z+2.45,z+3.07,(34,36,40));clock(M,k+u*sg*.1,u*sg,z+2.76,.26)
        for sg in(-1,1):
            k=R(x+9,sg*(W/2-2.2));bx(M,'metal',k,u,v,.16,1.5,z+2.5,z+3.1,(24,26,30));[s.signs.append([*(k+u*q*.1),z+2.62,*(u*q),1.3,.34,f'Spor {tr[sg>0]+2}',1]) for q in(-1,1)]
def clock(M,c,f,z,r,face=(244,243,236),hand=(28,28,30),hm=(10,9)):
    """round clock face on a wall; f outward"""
    d=np.array([-f[1],f[0]]);P=lambda a,q,o:(*(np.asarray(c)+d*math.sin(a)*q+f*o),z+math.cos(a)*q);N=18
    M.add('frame',[P(-2*math.pi*i/N,r,.01) for i in range(N)][::-1],[(0,i,i+1) for i in range(1,N-1)][:],[(0,0)]*N,face,(*f,0))
    for a,q,w in((math.pi*2*((hm[0]+hm[1]/60)/12),r*.55,r*.06),(math.pi*2*hm[1]/60,r*.85,r*.04)):
        e=(math.cos(a),-math.sin(a));A,B=P(a+math.pi,r*.12,.02),P(a,q,.02);o=np.array([*(d*e[0]),e[1]])*w;M.add('frame',[np.array(A)-o,np.array(B)-o,np.array(B)+o,np.array(A)+o],[(0,1,2),(0,2,3),(0,2,1),(0,3,2)],[(0,0)]*4,hand,(*f,0))
def platforms(P,near,far):
    g=geo();R=random.Random(4);roof=unary_union([poly_of(ob(i)) for i in(432556991,432556983,432556987)])
    for p in g['plat']: # the part below the bridge
        for (i,j),q in surfaces.cells(p.intersection(g['deck'].buffer(2.95)),TILE):
            if (i,j) in near: [near[i,j].flat(m,e,0,c,hf=lambda x,n:dtm(x,n)+TOP+.1) for m,r_,c in(('asphalt2',q.intersection(p.buffer(-.95)),(255,255,255)),('concrete',q.difference(p.buffer(-.95)),(255,255,255))) for e in polys(r_)]
    for n_,(p,w) in enumerate(zip(g['plat'],(1463166709,432556979,432556990))):
        c=np.array(shapely.segmentize(LineString(shapely.geometry.polygon.orient(p,1).exterior.coords),6).coords)
        for a,b in zip(c,c[1:]):
            k=tkey(a);L=np.linalg.norm(b-a)
            if k not in far or L<.05: continue
            e=(b-a)/L;n=np.array([e[1],-e[0]]);za,zc=zb(a),zb(b);far[k].quad('concrete',(*a,za-.1),(*b,zc-.1),(*b,zc+TOP+.1),(*a,za+TOP+.1),(150,148,142))
            i=-n;q=[a+i*1.02,b+i*1.02,b+i*1.14,a+i*1.14];near[k].quad('paint',*[(*v,zb(v)+TOP+.125) for v in q],(240,240,234))
        c=p.intersection(box(436,540,870,610)).minimum_rotated_rectangle;q=np.array(c.exterior.coords)[:4];e=[q[1]-q[0],q[2]-q[1]];u=max(e,key=np.linalg.norm);L=np.linalg.norm(u);u=u/L*np.sign(u[0]);v=np.array([-u[1],u[0]]);o=q.mean(0);a=math.atan2(u[1],u[0])
        for x in np.arange(-L/2+10,L/2-6,12.):
            m=o+u*x;ln_=LineString([m-v*15,m+v*15]).intersection(p)
            if ln_.is_empty or ln_.length<4.5: continue
            m=np.array(ln_.centroid.coords[0]);k=tkey(m)
            if k not in near or high().contains(Point(m)): continue
            z=zb(m)+TOP+.1;cov=roof.contains(Point(m));i=int(round(x/12));side=v*(ln_.length/2-2.6)
            if i%2==0: P.put('bench',m+side*.55+u*2,a+(0 if i%4 else math.pi),z=z,solid=.5)
            if i%3==0: P.put('bin',m-side*.5+u*3,a,z=z,solid=.25)
            if not cov and i%4==1: P.put('busstop',m+side*.35,a,v=1,z=z,solid=.9)
            if not cov: # lamp posts and name boards in the open part
                e=next((m+v*w for w in(0,1.2,-1.2,1.8,-1.8,2.4,-2.4) if pathd(P,m+v*w)>1.1 and p.buffer(-.9).contains(Point(m+v*w))),None)
                if i%2 and e is not None: m=e;P.I['lamp'].append([round(m[0],2),round(z,2),round(-m[1],2),round(a+math.pi/2,2),1,1]);P.solid.append(Point(m).buffer(.15))
                if i%4==0: P.names.append([round(m[0],2),round(z,2),round(-m[1],2),round(a,3),'Odense'])
            elif i%2: P.I['lamp'].append([round(m[0],2),round(z,2),round(-m[1],2),0,.01,1])
# ---------- tracks: overhead line, yard ----------
def overhead(P,near,far):
    """rust-red portal frames over the electrified tracks with contact and carrier wire. Spacing ESTIMATED 52 m"""
    import bridges;zb=lambda p:bridges.up(p[0],p[1])   # on the railway bridge the frames stand on the deck
    g=geo();R=g['rail'];el=[l for l,t,i in R if t.get('electrified')=='contact_line' and l.length>25];allr=[l for l,t,i in R];u=np.array([math.cos(.064),math.sin(.064)]);v=np.array([-u[1],u[0]]);o=np.array([700.,565.]);wl=P.wl
    obc=poly_of(ob(27862489)).buffer(1.5);dk=g['deck'].buffer(2);rows=[]
    for x in np.arange(-252,420,52.):
        for dx in(0,6,-6,12,-12):
            c=o+u*(x+dx);S=LineString([c-v*75,c+v*75])
            if not S.intersection(unary_union([obc,dk])).is_empty and (x<160 and S.intersects(dk) or S.intersects(obc.intersection(box(790,532,870,606)))): continue
            break
        else: continue
        f=lambda L:sorted({round(float((np.array(q.coords[0])-c)@v),2) for l in L for q in [S.intersection(l)] if q.geom_type=='Point' and not q.is_empty})
        T,A=f(el),f(allr)
        if T: rows.append((c,T,A))
    for c,T,A in rows:
        k=tkey(c);z=zb(c+v*T[len(T)//2]);grp=[[T[0]]]
        for t in T[1:]: grp[-1].append(t) if t-grp[-1][-1]<16 else grp.append([t])
        for G in grp:
            gaps=[(a+b)/2 for a,b in zip(A,A[1:]) if b-a>4.3 and G[0]<(a+b)/2<G[-1]];legs=[max([G[0]-2.6]+[a+1.9 for a in A if a<G[0]-.5 and G[0]-a<4.4]),min([G[-1]+2.6]+[a-1.9 for a in A if a>G[-1]+.5 and a-G[-1]<4.4])];ins=[]
            for q in gaps:
                if q-(ins or legs[:1])[-1]>15 and legs[1]-q>10: ins.append(q+.6)
            H=8.1
            for q in legs+ins:
                p=c+v*min([w for w in np.arange(q-5,q+5.1,.25) if pathd(P,c+v*w)>1.3 and all(abs(w-a)>1.75 for a in A)] or [q],key=lambda w:abs(w-q))
                if tkey(p) not in near: continue
                M=near[tkey(p)];bx(M,'metal',p,u,v,.26,.26,zb(p)-.3,z+H,RUST);bx(M,'concrete',p,u,v,.8,.8,zb(p)-.3,zb(p)+.35,(150,146,138));P.solid.append(Point(p).buffer(.3))
            a,b=c+v*(legs[0]-.3),c+v*(legs[1]+.3);M=near.get(tkey((a+b)/2))
            if M is not None:
                beam(M,'metal',(*a,z+H),(*b,z+H),.3,RUST)
                for q in G: p=c+v*q;bx(M,'metal',p+v*.9,u,v,.1,.1,z+6.5,z+H,(120,62,46));beam(M,'metal',(*(p+v*.9),z+6.6),(*p,z+5.95),.05,(120,120,116));beam(M,'metal',(*(p+v*.9),z+7.7),(*p,z+7.2),.05,(120,120,116))
    # wires follow each electrified track
    for l in el:
        x=[(l.project(Point(c+v*t)),c) for c,T,A in rows for t in T if l.distance(Point(c+v*t))<.3];s=sorted({0.,l.length,*[round(q[0],1) for q in x]})
        for a,b in zip(s,s[1:]):
            n=max(2,int((b-a)/9));t=np.linspace(0,1,n+1);p=[np.array(l.interpolate(a+(b-a)*q).coords[0]) for q in t];k=tkey((p[0]+p[-1])/2)
            if k not in near or b-a<3: continue
            hc=[zb(q)+5.9 for q in p];hm=[h_+1.3-1.0*min(1,(b-a)/50)*4*q*(1-q) for h_,q in zip(hc,t)]
            for i in range(n):
                wire(near[k],(*p[i],hc[i]),(*p[i+1],hc[i+1]));wire(near[k],(*p[i],hm[i]),(*p[i+1],hm[i+1]))
                if i: wire(near[k],(*p[i],hc[i]),(*(p[i]+.001),hm[i]),.015)
def lattice(M,p,h_,col=(150,154,156)):
    """yard light mast"""
    z=zb(p);w=.55
    for i,j in((-1,-1),(1,-1),(1,1),(-1,1)): beam(M,'metal',(p[0]+i*w,p[1]+j*w,z),(p[0]+i*w*.5,p[1]+j*w*.5,z+h_),.07,col)
    N=int(h_/1.6)
    for k in range(N):
        a,b=[w*(1-.5*q/N) for q in(k,k+1)];y,y2=z+h_*k/N,z+h_*(k+1)/N;C=((-1,-1),(1,-1),(1,1),(-1,1))
        for q in range(4): i,j=C[(q+k)%4],C[(q+k+1)%4];beam(M,'metal',(p[0]+i[0]*a,p[1]+i[1]*a,y),(p[0]+j[0]*b,p[1]+j[1]*b,y2),.04,col)
    bx(M,'metal',p,(1,0),(0,1),2.2,2.2,z+h_,z+h_+.1,col,True)
    for i,j in((-1,-1),(1,-1),(1,1),(-1,1)): bx(M,'metal',(p[0]+i*.9,p[1]+j*.9),(1,0),(0,1),.5,.5,z+h_+.1,z+h_+.6,(60,62,64))
def train(M,N,l,s0,cars,kind):
    """parked train on a yard track: white diesel set with dark window band, or dark blue coaches"""
    for k in range(cars):
        L=19.5;a,b=[np.array(l.interpolate(s0+k*(L+.7)+q).coords[0]) for q in(0,L)]
        if s0+k*(L+.7)+L>l.length: return
        d=(b-a)/np.linalg.norm(b-a);n=np.array([-d[1],d[0]]);c=(a+b)/2;z=zb(c)+.3;W=2.9;body,band=((226,228,228),(34,38,46)) if kind==0 else ((38,52,84),(22,26,34))
        sec=[(-W/2,1.0),(-W/2,2.0),(-W/2,2.95),(-W*.47,3.5),(-W*.36,3.85),(0,4.0),(W*.36,3.85),(W*.47,3.5),(W/2,2.95),(W/2,2.0),(W/2,1.0)];T=M
        for i,((x0,y0),(x1,y1)) in enumerate(zip(sec,sec[1:])): T.quad('glassroof' if i in(1,8) else 'cladding',(*(a+n*x0),z+y0),(*(b+n*x0),z+y0),(*(b+n*x1),z+y1),(*(a+n*x1),z+y1),band if i in(1,8) else body if i not in(4,5) else (120,124,126))
        for e,sg in((a,-1),(b,1)):
            V=[(*(e+n*x),z+y) for x,y in sec];T.add('fabric',V,[(0,i,i+1) for i in range(1,len(V)-1)],[(0,0)]*len(V),(40,42,46),(*(d*sg),0))
        T.box('metal',c,d,n,L-1,2.4,z+.35,z+1.0,(52,52,54))
        for q in(-L/2+3,L/2-3):
            for w in(-1.1,1.1): N.box('metal',c+d*(q+w),d,n,.86,1.6,z,z+.8,(44,42,42))
        for q in np.arange(-L/2+2.2,L/2-1,2.3): [N.box('cladding',c+d*q+n*sg*(W/2+.005),d,n,.22,.03,z+2.0,z+2.95,body) for sg in(-1,1)]
def yard(P,near,far):
    R={i:l for l,t,i in geo()['rail']}
    for p,h_ in(((652,651),32),((607,541),32),((902,571.5),28)):
        p=np.array(p,float)
        for d in np.arange(0,9,.5): # keep clear of the tracks
            q=[p+np.array([math.cos(a),math.sin(a)])*d for a in np.arange(0,6.3,.7)];q=[w for w in q if min(l.distance(Point(w)) for l in R.values())>2.4 and P.free(w,.8)]
            if q: p=q[0];break
        if tkey(p) in near: lattice(near[tkey(p)],p,h_);P.solid.append(Point(p).buffer(.9))
    for i,s,n,k in((99884024,18,3,0),(99884010,22,4,0),(99884015,10,2,0),(99884028,30,3,1),(99884042,262,3,0)):
        if i in R:
            c=R[i].interpolate(min(s+30,R[i].length/2)).coords[0]
            if tkey(c) in far and inside(*c,60): train(far[tkey(c)],near[tkey(c)],R[i],s,n,k)
    for l,t,i in geo()['rail']: # sleepers
        e=t.get('electrified')=='contact_line'
        for s in np.arange(.3,l.length,.65 if e else .75):
            p=np.array(l.interpolate(s).coords[0])
            if not SL.contains(Point(p)) or tkey(p) not in near: continue
            q=np.array(l.interpolate(min(s+.3,l.length)).coords[0])-np.array(l.interpolate(max(s-.3,0)).coords[0]);d=q/max(np.linalg.norm(q),1e-6);n=np.array([-d[1],d[0]]);z=zb(p)+.17;col=(138,134,126) if e else (92,76,62);C=[p-d*.12-n*1.25,p+d*.12-n*1.25,p+d*.12+n*1.25,p-d*.12+n*1.25];near[tkey(p)].quad('felt',*[(*c,z) for c in C],col)
SL=box(560,530,1000,700);shapely.prepare(SL)
# ---------- tram line and square ----------
def square(P,near,far):
    R=random.Random(9);tr=[LineString(e['g']) for e in P.osm if e['t'].get('railway')=='tram' and 'g' in e and 'tunnel' not in e['t'] and LineString(e['g']).intersects(box(600,440,1060,500))]
    ok=lambda p,r=.5:P.free(p,r) and not P.water.contains(Point(p))
    # overhead line of the light rail: dark posts beside the tracks, arms, contact wire. Spacing ESTIMATED
    U=unary_union(tr)
    for l in tr:
        for a,b in zip(*(lambda c:(c,c[1:]))(np.array(shapely.segmentize(l,12).coords))):
            m=(a+b)/2
            if box(590,420,1060,505).contains(Point(m)) and tkey(m) in near: wire(near[tkey(m)],(*a,zb(a)+5.7),(*b,zb(b)+5.7),.022)
    L=max(tr,key=lambda l:l.intersection(box(600,440,1060,500)).length) if tr else None
    for s in np.arange(10,L.length,33.) if L is not None else []:
        p=np.array(L.interpolate(s).coords[0]);q=np.array(L.interpolate(min(s+1,L.length)).coords[0])-p
        if not box(600,440,1060,500).contains(Point(p)) or 800<p[0]<862: continue # poles at the stop: lm_obc.py
        d=q/max(np.linalg.norm(q),1e-6);n=np.array([-d[1],d[0]])
        for w in(6.8,-3.,-6.8,3.,8.5,-8.5):
            c=p+n*w
            if U.distance(Point(c))>1.9 and ok(c,.3) and min([P.wl[i].distance(Point(c)) for i in P.wt.query(Point(c).buffer(1.2))],default=9)>1. and tkey(c) in near: break
        else: continue
        M=near[tkey(c)];z=zb(c);tube(M,'metal',c,z,z+8.2,.17,.13,10,(44,47,50));P.solid.append(Point(c).buffer(.25));e=p-c;r=e/np.linalg.norm(e);f=c+r*(np.linalg.norm(e)+3.4 if abs(w)>4 else np.linalg.norm(e)+.3);beam(M,'metal',(*c,z+6.9),(*f,z+6.5),.07,(44,47,50));beam(M,'metal',(*c,z+7.9),(*(c+r*3),z+6.75),.03,(44,47,50))
    # stops: shelter, signs, benches, kerb
    for i,sg in(): # the stop at the station is made in lm_obc.py
        p=poly_of(ob(i));q=p.minimum_rotated_rectangle;c=np.array(q.centroid.coords[0]);a=math.atan2(2.9,42.2);u=np.array([math.cos(a),math.sin(a)]);v=np.array([-u[1],u[0]])*sg;k=tkey(c);M=near.get(k)
        if M is None: continue
        for x in(-12,10):
            m=c+u*x+v*.9;z=zb(m)+.1;f=-v
            [bx(M,'metal',m+v*.35+u*q,u,v,.09,.09,z,z+2.5,(50,54,57)) for q in(-1.7,-.57,.57,1.7)];[M.quad('railglass',*[(*(m+v*.35+u*q),z+y) for q,y in C],(150,166,172)) for C in(((-1.7,.15),(1.7,.15),(1.7,2.3),(-1.7,2.3)),((1.7,.15),(-1.7,.15),(-1.7,2.3),(1.7,2.3)))];beam(M,'metal',(*(m+v*.3-u*1.7),z+2.55),(*(m+v*.3+u*1.7),z+2.55),.16,(50,54,57))
            A=[m+u*e*2.1 for e in(-1,1)];M.quad('metal',(*(A[0]+v*.6),z+2.5),(*(A[1]+v*.6),z+2.5),(*(A[1]-v*1.9),z+2.95),(*(A[0]-v*1.9),z+2.95),(70,75,78)) if sg<0 else M.quad('metal',(*(A[1]+v*.6),z+2.5),(*(A[0]+v*.6),z+2.5),(*(A[0]-v*1.9),z+2.95),(*(A[1]-v*1.9),z+2.95),(70,75,78))
            (M.quad)('metal',*[(*w_,y) for w_,y in ((A[1]+v*.6,z+2.43),(A[0]+v*.6,z+2.43),(A[0]-v*1.9,z+2.88),(A[1]-v*1.9,z+2.88))][::1 if sg<0 else -1],(196,186,160));P.solid.append(Polygon([m+u*-1.8+v*.1,m+u*1.8+v*.1,m+u*1.8+v*.65,m-u*1.8+v*.65]))
            P.I['lamp'].append([round(m[0],2),round(z,2),round(-m[1],2),0,.01,1])
        for x in(-4,3,17): P.put('bench',c+u*x+v*.7,a+(math.pi if sg>0 else 0),solid=.5)
        for x in(-18,18): m=c+u*x+v*.6;z=zb(m)+.1;tube(M,'metal',m,z,z+3.1,.05,.05,8,(50,54,57));bx(M,'metal',m,u,v,.5,.07,z+3.0,z+3.55,(190,36,40));P.solid.append(Point(m).buffer(.1))
        for x in np.arange(-20,20,1.8): # fence on the street side
            m=c+u*x+v*1.62;z=zb(m)+.1
            if min([P.wl[i].distance(Point(m)) for i in P.wt.query(Point(m).buffer(1.5))],default=9)<1.4: continue
            bx(M,'metal',m,u,v,1.75,.05,z+1.0,z+1.06,(44,47,50),True);P.solid.append(LineString([m-u*.9,m+u*.9]).buffer(.08));[bx(M,'metal',m+u*y,u,v,.03,.03,z,z+1.0,(44,47,50)) for y in np.arange(-.8,.9,.2)]
    # bicycle stands (places and sizes from OSM bicycle_parking), filled as on the photos
    def rack(a,b,ang,full=.85):
        a,b=np.array(a,float),np.array(b,float);L=np.linalg.norm(b-a)
        for s in np.arange(0,L,.62):
            p=a+(b-a)*s/L
            if ok(p,.35) and P.rb.distance(Point(p))>.8:
                if P.put('rack',p,ang) is not False and R.random()<full: P.put('pbike',p,ang+R.uniform(-.1,.1),v=R.randrange(6),solid=.3)
    for i in(432558019,454497922,117492171,112818583,454511522,860734869,1205453300):
        p=poly_of(ob(i));from buildings import obb
        if p is None: continue
        c,u,v,L,W,_=obb(p);a=math.atan2(v[1],v[0]);n=max(1,int(W/3.4))
        for r in range(n):
            y=((r+.5)/n-.5)*W;w=LineString([c-u*L/2+v*y,c+u*L/2+v*y]).intersection(p.buffer(-.3))
            for w in ([w] if w.geom_type=='LineString' else getattr(w,'geoms',[])):
                if w.length>1.5: rack(w.coords[0],w.coords[-1],a)
    rack((818,500.3),(842,501.8),math.pi/2+.06,.7);rack((849,502.2),(868,503.4),math.pi/2+.06,.7);rack((880,504.3),(926,505.2),math.pi/2+.03,.7);rack((702,471.5),(736,473.5),math.pi/2+.06);rack((752,475.2),(786,477.3),math.pi/2+.06)
    # benches, planters, trees on the paved square; kiosk. ESTIMATED places
    for x,n in((824,497.5),(840,498.4),(858,499.4),(885,500.2),(905,500.6)): P.put('tree',(x,n),R.random()*6,.62,1,lift=.05,solid=.28,sep=5) if ok((x,n),.6) else None
    def kiosk(c,a,t):
        c=np.array(c,float);u=np.array([math.cos(a),math.sin(a)]);v=np.array([-u[1],u[0]])
        if tkey(c) not in near or not ok(c,2.6) or min([P.wl[i].distance(Point(c)) for i in P.wt.query(Point(c).buffer(5))],default=9)<3.3: print('kiosk left out',c);return
        M=far[tkey(c)];z=zb(c);bx(M,'wood',c,u,v,4.2,2.6,z-.2,z+2.5,(74,66,60));bx(M,'cladding',c,u,v,5.0,3.6,z+2.5,z+2.72,(52,56,60),True);bx(M,'glassroof',c-v*1.32,u,v,3.2,.06,z+1.0,z+2.15,(150,140,116));bx(M,'wood',c-v*1.5,u,v,3.4,.5,z+.95,z+1.02,(150,112,78),True);P.solid.append(Polygon([c+u*x*2.1+v*y*1.3 for x,y in((-1,-1),(1,-1),(1,1),(-1,1))]))
    for a,b,c,d,w in((700,480,800,503,.064),(700,628,806,650,.05)): # nearest free spot in each square
        m=np.array([(a+c)/2,(b+d)/2]);q=sorted([(x,n) for x in np.arange(a,c,2.) for n in np.arange(b,d,1.5)],key=lambda v:math.dist(v,m))
        for v in q:
            if ok(v,3.) and P.rb.distance(Point(v))>4 and min([P.wl[i].distance(Point(v)) for i in P.wt.query(Point(v).buffer(5))],default=9)>3.5: kiosk(v,w,'Kiosk');print('kiosk',v);break
    # taxis north of the tracks, marked bays
    p=poly_of(ob(435954043));from buildings import obb
    c,u,v,L,W,_=obb(p)
    for x in np.arange(-L/2+2,L/2-1,2.9):
        m=c+u*x
        if not ok(m,1.,) : continue
        P.paintg(near,m-u*1.45-v*2.5,m-u*1.45+v*2.5)
        if R.random()<.45 and min([P.wl[i].distance(Point(m)) for i in P.wt.query(Point(m).buffer(4))],default=9)>3.2:
            a=math.atan2(v[1],v[0]);P.put('car',m,a,v=R.choice([0,12,24,36,48,8]));P.solid.append(Polygon([m+v*i*2.1+u*j*.85 for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]));z=zb(m)+.1
            if tkey(m) in near: bx(near[tkey(m)],'frame',m,v,u,.16,.5,z+1.46,z+1.62,(240,200,60))
def extra(P,near,far):
    # lamps and other things the general rules set below the bridge or on the tracks
    hb=geo()['deck'].buffer(1.2);bed=geo()['bed'].difference(unary_union([p.buffer(.3) for p in geo()['plat']]))
    for k,L in P.I.items():
        if k!='cyc': L[:]=[q for q in L if not(ZONE.contains(Point(q[0],-q[2])) and (hb.contains(Point(q[0],-q[2])) or k in('tree','bush','bench','lamp') and bed.buffer(-1).contains(Point(q[0],-q[2])) and P.rb.distance(Point(q[0],-q[2]))<1.2))]
    clear(P,(844,505.5),5.5,('lamp','busstop'));clear(P,(903.6,556.5),2.2)
    bridge(P,near,far);platforms(P,near,far);overhead(P,near,far);yard(P,near,far);square(P,near,far)
    for q in P.solid:
        c=q.centroid
        if q.area<9 and ZONE.contains(c):
            for i in P.wt.query(q.buffer(1.2)):
                if P.wl[i].distance(q)<.75: print('near',round(c.x,1),round(c.y,1),round(q.area,2),round(P.wl[i].distance(q),2))
    # trains of the traffic take their height from the same one-level map: end their line on each side of the bridge, so that none climbs over it
    H=geo()['deck'].buffer(3.2);o=[]
    for l,k,t in P.g.rails:
        d=l.difference(H) if k=='rail' and l.intersects(H) else l
        o+=[(q,k,t) for q in ([d] if d.geom_type=='LineString' else d.geoms) if q.length>1]
    P.g.rails=o
CUSTOM={432556983:canopy,432556987:canopy,432556991:canopy,1346969859:canopy,592641356:tower,592641357:tower,592641358:tower}
OPEN={432556983,432556987,432556991,1346969859}
