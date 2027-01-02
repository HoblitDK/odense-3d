"""Trees, street furniture, markings, hedges, parked vehicles, road graph, route."""
import json,math,random,heapq,numpy as np,shapely
from common import *
import gartner,gardens,marks,opendata
from surfaces import tkey,CORE,DRIVE
from meshio import tri
R=random.Random(5)
def along(l,step,start=0):
    s=start
    while s<l.length: 
        p=np.array(l.interpolate(s).coords[0]);q=np.array(l.interpolate(min(s+.5,l.length)).coords[0]) if s+.5<=l.length else None
        if q is None: q=p;p0=np.array(l.interpolate(max(0,s-.5)).coords[0]);d=q-p0
        else: d=q-p
        n=np.linalg.norm(d)
        if n>1e-6: yield p,d/n,s
        s+=step
class Props:
    def __init__(s,osm,ground,bld):
        s.g=ground;s.I={};s.osm=osm;B=[b.p for b in bld.bs];s.bt=STRtree(B);s.B=B;s.bld=bld;s.road=unary_union([p for m,l,p in ground.out if l in(0,.07) or m=='asphalt2' and 0] );shapely.prepare(s.road)
        s.dr=unary_union([p for m,l,p in ground.out if l==0]);shapely.prepare(s.dr);s.water=ground.water.buffer(.5).difference(ground.deckU);shapely.prepare(s.water)
        s.rb=unary_union([l.buffer(2.1) for l,k,t in ground.rails if 'tunnel' not in t]);shapely.prepare(s.rb);s.solid=[];s.occ={};s.wl=[w['l'] for w in ground.ride];s.wt=STRtree(s.wl)
    def free(s,p,r=.4,road=True,water=True):
        P=Point(p)
        if not inside(p[0],p[1],2): return False
        if len(s.bt.query(P.buffer(r),predicate='intersects')): return False
        if road and s.road.intersects(P.buffer(r*.6)) or s.rb.intersects(P.buffer(.3)): return False
        if water and s.water.contains(P): return False
        return True
    def kerbspot(s,u,v,w):
        """first free place to the right of someone at u heading v: streets are often wider than the map says"""
        q=np.array([v[1],-v[0]])
        for o in np.arange(.5,8,.35):
            sp=u+q*(w+o)
            if s.free(sp,.15): return sp
    STREET=('car','cover','drain','signal','cyc','pbike','grassy','fountain') # these may stand on the carriageway
    def aside(s,k,p,r):
        """a thing in the carriageway or on a path moves to the nearest edge, or is left out (None). Traffic islands keep their trees: the ground there is not road.
        Measured trees are the tops of crowns, and a crown leans out over the street; lamps and signs are off by a metre or two in the sources"""
        if not hasattr(s,'cw'):
            ROADS={'residential','tertiary','secondary','primary','unclassified','secondary_link','tertiary_link','living_street','service'};A=[];s.ck=[];s.moved={}
            for w in s.g.ways:
                h=w['h']
                if w['l'].length<.5 or 'tunnel' in w['t'] and w['t']['tunnel']!='no': continue
                if h in ROADS: A.append(w['l'].buffer(max(1,w['w']/2+(0 if h=='service' else .4))));s.ck.append(1)
                elif h in('cycleway','footway','path','track'): A.append(w['l'].buffer(max(.6,min(w['w'],2.6)/2-.1)));s.ck.append(0)
            s.ca=A;s.cw=STRtree(A)
        P=Point(p);i=s.cw.query(P,predicate='intersects');hit=[j for j in i if not s.ck[j] or s.road.contains(P)]
        if not hit:
            if not s.road.contains(P): return p
            # on the asphalt but outside the assumed width of every street: the road is wider here than the map data say
            if not hasattr(s,'rl'): s.rl=[g.boundary for g in polys(s.road)];s.rlt=STRtree(s.rl)
            d=s.moved.setdefault(k,[0,0]);q=np.array(shapely.ops.nearest_points(s.rl[int(s.rlt.nearest(P))],P)[0].coords[0]);o=q-np.array(p,float);e=np.linalg.norm(o)
            if e<3.2 and k in('tree','lamp','statue','busstop','bench','bin','sign','cab','rack','bollard'):
                q=q+(o/e if e>1e-6 else np.zeros(2))*(r+.12);Q=Point(q)
                if not s.road.contains(Q) and not len(s.bt.query(Q.buffer(r),predicate='intersects')) and not any(not s.ck[j] for j in s.cw.query(Q,predicate='intersects')): d[0]+=1;return tuple(q)
            if k=='tree': return p # put() gives it a bed
            d[1]+=1;return None
        d=s.moved.setdefault(k,[0,0]);d[1]+=1
        if k not in('tree','lamp','statue','busstop','bench','bin','sign','cab','rack','bollard'): return None
        U=unary_union([s.ca[j].intersection(s.road.intersection(P.buffer(9))) if s.ck[j] else s.ca[j] for j in s.cw.query(P.buffer(6),predicate='intersects')]);U=unary_union([q for q in polys(U)]);B=U.boundary
        if U.is_empty or B is None or B.is_empty: return p
        q=np.array(shapely.ops.nearest_points(B,P)[0].coords[0]);o=q-np.array(p,float);e=np.linalg.norm(o)
        if e>4.6: return None
        q=q+(o/e if e>1e-6 else np.zeros(2))*(r+.12);Q=Point(q)
        if U.contains(Q) or len(s.bt.query(Q.buffer(r),predicate='intersects')): return None
        d[0]+=1;d[1]-=1;return tuple(q)
    def put(s,k,p,ang=0,sc=1,v=0,lift=.1,solid=0,sep=0,z=None,cr=None):
        """ang: heading of local +x axis, math angle in (x,n)"""
        if k=='tree' and s.real and not s.sure and not B_BOX.contains(Point(p)): return False # trees are measured: none are invented
        if k not in s.STREET:
            p=s.aside(k,p,max(solid,.25))
            if p is None: return False
        if solid or k=='rack':
            m=.85+(solid or .4)
            for _ in range(3): # never block a street or path: trees, lamps and statues move aside, other things are left out
                near=[(s.wl[i].distance(Point(p)),i) for i in s.wt.query(Point(p).buffer(m),predicate='intersects')]
                if not near: break
                if k not in('tree','lamp','statue','fountain'): return False
                l=s.wl[min(near)[1]];u=l.project(Point(p));q=np.array(l.interpolate(u).coords[0]);o=np.array(p,float)-q;e=np.linalg.norm(o)
                if e<.05: w=np.array(l.interpolate(min(u+.5,l.length)).coords[0])-np.array(l.interpolate(max(u-.5,0)).coords[0]);o=np.array([-w[1],w[0]]);e=np.linalg.norm(o) or 1
                p=tuple(q+o/e*(m+.03))
            else:
                if any(s.wl[i].distance(Point(p))<m for i in s.wt.query(Point(p).buffer(m))): return False
            if near==[] and len(s.bt.query(Point(p).buffer(max(solid*.5,.1)),predicate='intersects')): return False
        if k not in s.STREET and z is None and s.road.contains(Point(p)): # still on the asphalt after every move
            if k!='tree' or sc<.5: s.moved.setdefault(k,[0,0])[1]+=1;return False # a bush-sized tree in a carriageway is a wrong measurement
            s.newbed=p
        else: s.newbed=None
        if sep:
            c=(int(p[0]//sep),int(p[1]//sep))
            for i in(-1,0,1):
                for j in(-1,0,1):
                    for q in s.occ.get((k,c[0]+i,c[1]+j),[]):
                        if (q[0]-p[0])**2+(q[1]-p[1])**2<sep*sep: return False
            s.occ.setdefault((k,*c),[]).append(p)
        if s.newbed is not None: # a measured tree in a wide surface stands in its own bed
            s.beds=getattr(s,'beds',[])+[(round(float(p[0]),2),round(float(p[1]),2))];q=np.array(p,float);s.G.band('soil',q-np.array((.75,0)),q+np.array((.75,0)),1.5,(255,255,255),.03)
        own=z is not None;z=float(s.g.h(p[0],p[1],True)[0])+lift if z is None else z
        if k not in s.STREET and not own: s.laid=getattr(s,'laid',set());s.laid.add((k,round(float(p[0]),2),round(float(p[1]),2)))
        s.I.setdefault(k,[]).append([round(float(p[0]),2),round(z,2),round(-float(p[1]),2),round(ang,3),round(sc,2),v]+([round(cr,1)] if cr else []))
        if solid: s.solid.append((Point(p).buffer(solid)))
        return True
    def run(s,tiles):
        from scipy.spatial import cKDTree
        q=[o['p'] for o in s.osm if 'real' in o['t'] and o['t'].get('highway')=='street_lamp'];s.posts=cKDTree(np.array(q)) if q else None
        s.sure=False;s.real=any('real' in o['t'] for o in s.osm);s.G=gardens.Gardens(s,tiles);s.trees();s.furniture();s.roads(tiles);s.hedges(tiles);s.parking(tiles);s.roofcars();s.gartner(tiles);s.small();s.G.run();print('things in the road: moved, left out',getattr(s,'moved',{}),'trees given a bed',len(getattr(s,'beds',[])),'false trees left out',getattr(s,'ghost',0))
    # kinds drawn by web/js/plants.js: 0 maple 1 lime 2 birch 3 spruce 4 horse chestnut 5 beech 6 plane 7 oak 8 willow 9 small garden tree 10 pollarded lime
    GEN=[('ace',0),('til',1),('betul',2),('aesc',4),('fag',5),('carp',5),('plat',6),('quer',7),('sali',8),('pop',2),('frax',0),('ulm',1),('prun',9),('mal',9),('pyr',9),('sorb',9),('crat',9),('magn',9),('rob',0),('aln',2)]
    def kind(s,p,sc):
        """kind of a tree nobody has named, ESTIMATED: one kind along a street, willow by water, small garden trees when low, mixed elsewhere"""
        P=Point(p);q=random.Random(f'{p[0]:.1f},{p[1]:.1f}')
        if s.water.distance(P)<5 and q.random()<.5: return 8
        if not hasattr(s,'kt'): s.kw=[w for w in s.g.ways if (w['h'] in DRIVE or w['h']=='pedestrian') and w['h']!='service'];s.kt=STRtree([w['l'] for w in s.kw])
        i=s.kt.query_nearest(P,max_distance=11,all_matches=False)
        if len(i):
            w=s.kw[i[0]]
            if s.kt.geometries[i[0]].distance(P)<w['w']/2+3.2: return random.Random(w['t'].get('name') or str(w['nd'][0])).choice([1,1,1,0,0,6,4,10] if .5<sc<.95 else [1,1,0,0,6,4,7] if sc>=.95 else [9,9,0,10])
        if sc<.62: return q.choice([9,9,9,9,2,0,3])
        return q.choice([0,1,1,2,2,4,5,5,7,7,0,3 if sc>.9 else 2])
    def tree(s,p,t=None,sc=None,small=False):
        import bridges
        if bridges.no_tree(p[0],p[1],s.road): return
        t=t or {}
        if t.get('real')=='2' and 'pic' not in t: # seen only in the height model: on paving or against a wall it can be a parasol, a sign or the edge of a roof
            if not hasattr(s,'hard'): s.hard=unary_union([q for m,l,q in s.g.out if m in('slab','setts','cobble','tegl','teglgul','teglgraa','asphalt','asphalt2','concrete','cycle')]);shapely.prepare(s.hard);s.ghost=0
            P=Point(p);w=num(t.get('diameter_crown')) or 0
            if w<4.7 and s.hard.contains(P) or w<3.3 and len(s.bt.query(P.buffer(1.7),predicate='intersects')): s.ghost+=1;return
        g=(t.get('genus') or t.get('species') or '').lower();v=0
        if 'leaf_type' in t and t['leaf_type']=='needleleaved' or g[:4] in('pinu','pice','taxu','lari','abie'): v=3
        else: v=next((c for a,c in s.GEN if g.startswith(a)),None) if g else None
        s.sure='real' in t or 'pic' in t;h=num(t.get('height'));cr=num(t.get('diameter_crown'));sc=sc or ((h/10) if h else (cr/7 if cr else R.uniform(.75,1.15)))
        if v is None: v=s.kind(p,sc)
        s.put('tree',p,R.random()*6.28,min(max(sc,.3),2.6),v,lift=.05,solid=.28,sep=2.2,cr=cr if h else None);s.sure=False
    def trees(s):
        for o in s.osm:
            t=o['t']
            if t.get('natural')=='tree' and 'p' in o and s.free(o['p'],.2,False): s.tree(o['p'],t)
            elif t.get('natural')=='tree_row' and 'g' in o:
                for p,d,_ in along(LineString(o['g']),8,2):
                    if s.free(p,.3,False): s.tree(p,t)
            elif t.get('natural') in('wood','scrub') or t.get('landuse')=='forest' or t.get('natural')=='shrubbery':
                p=poly_of(o)
                if p is None or p.area<8: continue
                wood=t.get('natural')=='wood' or t.get('landuse')=='forest';st=6.5 if wood else 2.6;a,b,c,d=p.bounds;shapely.prepare(p)
                for x in np.arange(max(a,X0),min(c,X1),st):
                    for y in np.arange(max(b,N0),min(d,N1),st):
                        q=(x+R.uniform(-.4,.4)*st,y+R.uniform(-.4,.4)*st)
                        if inside(*q,2) and p.contains(Point(q)) and s.free(q,.8 if wood else .4): 
                            if wood: s.real or s.tree(q,sc=R.uniform(.7,1.3))
                            else: s.put('bush',q,R.random()*6.28,R.uniform(.7,1.3),R.randrange(3))
                if wood: # undergrowth, denser in patches: ESTIMATED
                    for x in np.arange(max(a,X0),min(c,X1),5.5):
                        for y in np.arange(max(b,N0),min(d,N1),5.5):
                            q=(x+R.uniform(-2.7,2.7),y+R.uniform(-2.7,2.7));dn=.5+.5*math.sin(x*.07+math.sin(y*.05)*2)*math.cos(y*.061)
                            if R.random()<.12+.5*dn and inside(*q,2) and p.contains(Point(q)) and s.free(q,.9): s.put('bush',q,R.random()*6.28,R.uniform(.45,1.25),R.randrange(3)) if R.random()<.45 else s.put('grassy',q,R.random()*6.28,R.uniform(.5,1.1),3)
        # planting along the foot of larger buildings where they stand in grass: ESTIMATED
        for b in s.bld.bs:
            if b.p.area<220 or b.core or A_BOX.contains(Point(b.c)) or B_BOX.contains(Point(b.c)) or not inside(*b.c,8): continue
            rr=random.Random(b.id)
            if rr.random()<.25: continue
            l=b.p.buffer(1.25,join_style='mitre').exterior if b.p.geom_type=='Polygon' else None
            if l is None: continue
            x=rr.uniform(0,6);low=rr.random()<.5;v=rr.randrange(3)
            while x<l.length-2:
                n=rr.uniform(4,13)
                for d in np.arange(x,min(x+n,l.length),.95 if low else 1.25):
                    q=np.array(l.interpolate(d).coords[0])
                    if not s.G.near_hard(q,.75) and s.free(q,.35): s.put('bush',q,rr.random()*6.28,rr.uniform(.35,.55) if low else rr.uniform(.6,.95),v if rr.random()<.8 else rr.randrange(3))
                x+=n+rr.uniform(3,12)
        # gardens: private trees and bushes around detached houses (estimated)
        for b in s.bld.bs:
            k=b.t.get('building')
            if inside(*b.c,20) and not b.core and not getattr(b,'ty',None) and (k in('detached','house','allotment_house','terrace','semidetached_house') or k in('yes','residential','apartments') and 55<b.p.area<1500):
                c=np.array(b.c)
                for _ in range(3 if b.p.area<250 else 6):
                    w_=8+.75*math.sqrt(b.p.area);q=c+np.array([R.uniform(-w_,w_),R.uniform(-w_,w_)])
                    if s.free(q,1.3): s.tree(q,sc=R.uniform(.3,.6)) if R.random()<.45 else s.put('bush',q,R.random()*6,R.uniform(.8,1.5),R.randrange(3))
    def near_ang(s,p,default=0):
        i=s.bld.wt.nearest(Point(p));l=s.bld.ways[i]['l'];a=l.project(Point(p));q=np.array(l.interpolate(a).coords[0]);r=np.array(l.interpolate(min(a+1,l.length)).coords[0])-np.array(l.interpolate(max(a-1,0)).coords[0]);v=q-np.array(p)
        return math.atan2(r[1],r[0]),math.atan2(v[1],v[0]),np.linalg.norm(v)
    def furniture(s):
        for f,m in getattr(s.g,'islands',[]): # low shrubs on the planted strips between the lanes
            if m!='soil' or 2*f.area/f.length<1: continue
            r=random.Random(f'{f.centroid.x:.0f}');x0,n0,x1,n1=f.bounds;q=f.buffer(-.45)
            for x in np.arange(x0,x1,1.15):
                for n in np.arange(n0,n1,1.15):
                    c=(float(x+r.uniform(-.25,.25)),float(n+r.uniform(-.25,.25)))
                    if q.contains(Point(c)): s.put('bush',c,r.random()*6,r.uniform(.45,.62),2)
        for o in s.osm:
            t=o['t'];p=o.get('p')
            if p is None: 
                if t.get('leisure')=='outdoor_seating' or t.get('amenity')=='bicycle_parking': p=tuple(o['g'].mean(0)) if 'g' in o else None
                if p is None: continue
            if not inside(p[0],p[1],3): continue
            am,hw=t.get('amenity'),t.get('highway');al,fa,_=s.near_ang(p);di=num(t.get('direction'))
            inb=not s.free(p,.05,False)
            if inb and hw not in('crossing','traffic_signals'): continue
            if am=='bench': s.put('bench',p,(math.radians(90-di) if di is not None else fa)-math.pi/2,solid=.5)
            elif am=='waste_basket': s.put('bin',p,fa,solid=.25)
            elif am=='bicycle_parking':
                n=int(min(max(num(t.get('capacity'),8),4),26))//2;n=max(2,n)
                for k in range(n):
                    q=(p[0]+math.cos(al)*(k-n/2)*.65,p[1]+math.sin(al)*(k-n/2)*.65)
                    if s.free(q,.3): 
                        s.put('rack',q,al+math.pi/2)
                        if R.random()<.72: s.put('pbike',q,al+math.pi/2+R.uniform(-.1,.1),v=R.randrange(6),solid=.3)
            elif hw=='street_lamp': s.put('lamp',p,fa,v=0 if not CORE.contains(Point(p)) else 1,solid=.12,sep=9)
            elif hw=='bus_stop' : s.put('busstop',p,fa+math.pi/2,v=1 if t.get('shelter')=='yes' else 0,solid=.15)
            elif am=='shelter': s.put('busstop',p,fa+math.pi/2,v=1)
            elif t.get('leisure')=='picnic_table': s.put('picnic',p,al,solid=.8)
            elif t.get('barrier')=='bollard': s.put('bollard',p,0,solid=.15)
            elif am=='waste_disposal' and B_BOX.contains(Point(p)): pass # drawn in gartner.py
            elif am in('recycling','waste_disposal'): s.put('bin',p,fa,1.3,solid=.4)
            elif am=='post_box': s.put('bin',p,fa,1,2,solid=.3)
            elif am=='fountain': s.put('fountain',p,0,solid=1.6)
            elif t.get('tourism')=='artwork' or t.get('historic') in('memorial','monument'): s.put('statue',p,fa,1 if t.get('artwork_type')=='statue' or 'statue' in str(t) else .7,v=1 if t.get('artwork_type')=='statue' or 'statue' in str(t) else 0,solid=.6)
            elif t.get('leisure')=='playground' : s.put('play',p,al,solid=1)
            elif t.get('leisure')=='outdoor_seating' or am in('cafe','restaurant','bar','pub') and CORE.contains(Point(p)) : 
                if am is None: s.cafe(p,al)
        for o in s.osm:
            if o['t'].get('leisure')=='playground' and 'g' in o:
                c=o['g'].mean(0)
                if s.free(c,1): s.put('play',c,R.random()*6,solid=1.2)
        # the pedestrian streets have their own list of shops: tables where that list has them, none in front of places that have closed
        fr=s.bld.fr;cf=[]
        for p_,q_,e_,k_,_ in fr.L:
            if k_ or e_.get('state')=='empty': continue
            m_=(p_+q_)/2;d_=(q_-p_)/max(np.linalg.norm(q_-p_),.1);n_=np.array([d_[1],-d_[0]]);o_=' '.join(e_.get('outside') or [])
            if 'table' in o_ and 'cloth' not in o_ and 'book' not in o_: s.cafe(m_+n_*2.4,math.atan2(d_[1],d_[0]))
            if e_.get('goods_kind') in('tables','bar','food'): cf.append(m_)
        for (x,n),t in s.bld.shops: # seating in front of cafes on pedestrian streets
            if t.get('amenity') in('cafe','restaurant','bar','pub') and CORE.contains(Point(x,n)) and (not fr.drop((x,n)) or any(math.hypot(x-c[0],n-c[1])<7 for c in cf)):
                i=s.bld.tree.nearest(Point(x,n));b=s.bld.bs[i];e=b.p.exterior;u=e.project(Point(x,n));q=np.array(e.interpolate(u).coords[0]);al,fa,ds=s.near_ang(q);q=q+2.4*np.array([math.cos(fa),math.sin(fa)])
                if ds>4: s.cafe(q,al)
    def cafe(s,p,al):
        d=np.array([math.cos(al),math.sin(al)])
        for k in(-1,0,1):
            q=np.array(p)+d*k*2.1
            if s.free(q,.9): s.put('table',q,al,solid=.7,sep=1.6);
            if k and s.free(q,1.2): s.put('parasol',q,al,v=R.randrange(3),sep=2.5)
    def roads(s,tiles):
        nm={};s.lights=[]
        nodepos={}
        drv=[w for w in s.g.ways if '_lo' not in w['t'] and (w['h'] in DRIVE or w['h'] in('cycleway','pedestrian','footway','path'))]
        nw={}
        for w in drv:
            for i,(nd,c) in enumerate(zip(w['nd'],w['l'].coords)): nw.setdefault(nd,[]).append((w,i))
        pnodes={o['id']:o for o in s.osm if o['type']=='node'}
        def paint(a,b,wd,col=(238,238,232)):
            a,b=np.array(a),np.array(b);L=np.linalg.norm(b-a)
            if L<.05: return
            d=(b-a)/L;n=np.array([-d[1],d[0]])*wd/2;k=max(1,int(L/2))
            for i in range(k):
                p,q=a+(b-a)*i/k,a+(b-a)*(i+1)/k;t=tkey(p)
                if t not in tiles: continue
                C=[p-n,q-n,q+n,p+n];z=s.g.h([c[0] for c in C],[c[1] for c in C],True)+.022
                tiles[t].quad('paint',*[(*c,zz) for c,zz in zip(C,z)],col)
        s.paint=paint
        real=s.marks(tiles)
        # junction nodes, keep dashes away
        J=[c for nd,l in nw.items() if sum((1 if i in(0,len(w['nd'])-1) else 2) for w,i in l if w['h'] in DRIVE and w['h']!='service')>2 for w,i in l[:1] for c in [w['l'].coords[i]]];jt=STRtree([Point(c) for c in J]) if J else None
        for w in (w for w in s.g.ways if '_lo' not in w['t']):
            h,l,t=w['h'],w.get('mid') or w['l'],w['t']
            if h in('secondary','tertiary') and w.get('mat')=='asphalt':
                lanes=int(num(t.get('lanes'),2));off=[0] if t.get('oneway')!='yes' and lanes<=2 else [(k-lanes/2)*w['w']/lanes for k in range(1,lanes)]
                for of in off:
                    for p,d,sd in along(l,10,2):
                        n=np.array([-d[1],d[0]]);a=p+n*of;b=a+d*5
                        if jt is not None and len(jt.query(Point(a+d*2.5).buffer(9),predicate='intersects')): continue
                        if s.dr.contains(Point(b)) and not real(a+d*2.5,16): paint(a,b,.12)
            if h in DRIVE and h!='service':
                for side,sg in(('left',1),('right',-1)):
                    if w.get('cy_'+side)=='lane':
                        for p,d,sd in along(l,2,0): n=np.array([-d[1],d[0]])*sg*(w['w']/2-1.5);paint(p+n,p+n+d*2,.3)
            # lamps
            if h in DRIVE|{'cycleway','pedestrian'} and (t.get('lit')=='yes' or h in('tertiary','secondary','residential','pedestrian','living_street')) and h!='service' or h=='footway' and t.get('lit')=='yes':
                core=CORE.contains(Point(l.interpolate(.5,True).coords[0]));st=27 if h in DRIVE else 24
                for k,(p,d,sd) in enumerate(along(l,st,8)):
                    if s.posts is not None and s.posts.query(p)[0]<38: continue # the real lamp posts are known here
                    sg=1 if k%2 else -1
                    for try_ in(sg,-sg):
                        n=np.array([-d[1],d[0]])*try_;q=p+n*(w['w']/2+(.55 if w.get('cy_'+('left' if try_>0 else 'right'))!='track' else 2.5))
                        if s.free(q,.25): s.put('lamp',q,math.atan2(-n[1],-n[0]),v=1 if core or h in('pedestrian','footway','cycleway') else 0,solid=.12,sep=15);break
        # the map of lamp posts has gaps: a street in town is never dark for more than about 45 m. These posts are ESTIMATED
        q=[(l_[0],-l_[2]) for l_ in s.I.get('lamp',[])]+[tuple(o['p']) for o in s.osm if 'p' in o and o['t'].get('highway')=='street_lamp'];n0=len(q)
        for w in s.g.ways:
            t,h=w['t'],w['h']
            if '_lo' in t or t.get('lit')=='no' or not(h in DRIVE-{'service'} or h in('pedestrian','cycleway') or h in('footway','service','path') and t.get('lit')=='yes'): continue
            for p,d,sd in along(w['l'],6,5):
                if min((math.hypot(p[0]-x,p[1]-n) for x,n in q),default=99)<24: continue
                for of in(.55,2.5,1.2,3.6):
                    ok=False
                    for sg in(1,-1):
                        n=np.array([-d[1],d[0]])*sg;k=p+n*(w['w']/2+of)
                        if s.free(k,.25) and s.put('lamp',k,math.atan2(-n[1],-n[0]),v=0 if h in DRIVE else 1,solid=.12,sep=15): q.append(tuple(k));ok=True;break
                    if ok: break
        s.nlamp=len(q)-n0
        for o in s.osm:
            if 'p' not in o: continue
            t,p=o['t'],np.array(o['p']);hw=t.get('highway')
            if not inside(p[0],p[1],5): continue
            if hw in('crossing','traffic_signals','give_way','stop') or 'crossing' in t:
                c=[(w,i) for w,i in nw.get(o['id'],[]) if w['h'] in DRIVE and w['h']!='service']
                if not c: continue
                w,i=c[0];q=np.array(w['l'].coords);d=q[min(i+1,len(q)-1)]-q[max(i-1,0)];d=d/max(np.linalg.norm(d),1e-6);n=np.array([-d[1],d[0]]);W2=w['w']/2
                if hw=='give_way' or hw=='stop':
                    bw=t.get('direction')=='backward';dd=-d if bw else d;nn=np.array([-dd[1],dd[0]]);lo,hi=(-W2+.2,-.1) if w['t'].get('oneway')!='yes' else(-W2+.2,W2-.2)
                    for x in np.arange(lo,hi-.4,.75):
                        a=p+nn*x;k=tkey(a)
                        if k in tiles: 
                            C=[a,a+nn*.5,a+nn*.25-dd*.65];z=s.g.h([c[0] for c in C],[c[1] for c in C],True)+.022;tiles[k].add('paint',[(*c,zz) for c,zz in zip(C,z)],[(0,2,1)] if (C[1]-C[0])[0]*(C[2]-C[0])[1]-(C[1]-C[0])[1]*(C[2]-C[0])[0]<0 else [(0,1,2)],np.zeros((3,2)),(238,238,232))
                    sp=p-nn*(W2+.7);s.put('sign',sp,math.atan2(-dd[1],-dd[0]),v=2 if hw=='stop' else 0,solid=.06) if s.free(sp,.2) else 0
                elif hw=='crossing':
                    cr=t.get('crossing','');mk=t.get('crossing:markings','');sig=cr=='traffic_signals'
                    if cr in('uncontrolled','zebra','marked') or 'zebra' in mk:
                        for x in np.arange(-W2+.3,W2-.2,1.0): paint(p+n*(x+.25)-d*1.5,p+n*(x+.25)+d*1.5,.5)
                        for sg in(1,-1):
                            sp=p-sg*n*(W2+.6)-sg*d*1.9
                            if not sig and s.free(sp,.2): s.put('sign',sp,math.atan2(-sg*d[1],-sg*d[0]),v=1,solid=.06)
                    if sig:
                        for e in(-1.6,1.6) if 'zebra' not in mk else ():
                            for x in np.arange(-W2,W2-.3,.9): paint(p+n*x+d*e,p+n*(x+.5)+d*e,.25)
                        for sg in(1,-1):
                            sp=s.kerbspot(p-sg*d*2,sg*d,W2)
                            if sp is not None: s.put('signal',sp,math.atan2(-sg*d[1],-sg*d[0]),v=0,solid=.1,sep=3)
                elif hw=='traffic_signals' and sum((0<i)+(i<len(w_['l'].coords)-1) for w_,i in c)>2: # in the middle of a junction: one pole for each street, where the kerb begins
                    for w_,i in c:
                        L=w_['l'];s0=L.project(Point(L.coords[i]))
                        for o in(1,-1):
                            if w_['t'].get('oneway')=='yes' and o>0 or (L.length-s0 if o>0 else s0)<4: continue
                            for k in np.arange(3,min(24,(L.length-s0 if o>0 else s0)-.5),.5):
                                u=np.array(L.interpolate(s0+o*k).coords[0]);v=np.array(L.interpolate(s0+o*(k-1)).coords[0])-u;l=np.linalg.norm(v)
                                if l<.5: continue
                                v=v/l;sp=s.kerbspot(u,v,w_['w']/2)
                                if sp is not None:
                                    s.put('signal',sp,math.atan2(-v[1],-v[0]),v=1,solid=.1,sep=3)
                                    if not real(u+np.array([v[1],-v[0]])*w_['w']/4,5,v): paint(u+np.array([v[1],-v[0]])*w_['w']/2,u+np.array([v[1],-v[0]])*.1,.35)
                                    break
                elif hw=='traffic_signals':
                    for sg in(1,-1):
                        if w['t'].get('oneway')=='yes' and sg<0: continue
                        if not real(p-sg*n*W2/2,5,d): paint(p-sg*n*W2,p-sg*n*.1,.35)
                        sp=s.kerbspot(p,sg*d,W2)
                        if sp is not None: s.put('signal',sp,math.atan2(-sg*d[1],-sg*d[0]),v=1,solid=.1,sep=3)
        # cycle symbols are instances
        for w in (w for w in s.g.ways if '_lo' not in w['t']):
            if w['h']=='cycleway' and w['l'].length>25:
                for p,d,sd in along(w['l'],55,10): s.put('cyc',p,math.atan2(d[1],d[0]),lift=.122)
        # cycle path and no entry signs where such a way begins. The ways are from OpenStreetMap, the exact places ESTIMATED
        for w in s.g.ways:
            t=w['t'];L=w['l'].length;cyc=w['h']=='cycleway' and L>40 and t.get('footway')!='crossing';one=w['h'] in DRIVE and w['h']!='service' and t.get('oneway')=='yes' and L>25 and t.get('junction')!='roundabout'
            if not(cyc or one): continue
            for e in((0,-1) if cyc and t.get('oneway')!='yes' else (0,) if cyc else (-1,)):
                if not any(x['h'] in DRIVE and x is not w and x['h']!='service' for x,_ in nw.get(w['nd'][e],[])): continue
                c=np.array(w['l'].coords[e]);q=np.array(w['l'].interpolate(5 if e==0 else L-5).coords[0]);d=(q-c)/max(np.linalg.norm(q-c),1e-6);r=np.array([d[1],-d[0]])
                for o in((w['w']/2+.6),(w['w']/2+1.1)):
                    sp=q+r*o
                    if s.free(sp,.2) and s.put('sign',sp,math.atan2(-d[1],-d[0]),v=3 if one else 5 if t.get('foot') in('yes','designated') else 4,solid=.06,sep=9): break
        # street names: signs at ends of named streets
        s.names=[];seen=set()
        for w in (w for w in s.g.ways if '_lo' not in w['t']):
            n=w['t'].get('name')
            if not n or w['h'] in('footway','path'): continue
            for e in(0,-1):
                c=np.array(w['l'].coords[e]);k=(n,int(c[0]//40),int(c[1]//40))
                if k in seen: continue
                oth=[v for v,_ in nw.get(w['nd'][e],[]) if v['t'].get('name') not in(None,n)]
                if not oth: continue
                q=np.array(w['l'].interpolate(6 if e==0 else max(0,w['l'].length-6)).coords[0]);d=(q-c)/max(np.linalg.norm(q-c),1e-6)
                for sg in(1,-1):
                    sp=q+np.array([-d[1],d[0]])*sg*(w['w']/2+.8)
                    if s.free(sp,.2) and all(s.wl[i].distance(Point(sp))>=1 for i in s.wt.query(Point(sp).buffer(1))): 
                        seen.add(k);z=float(s.g.h(*sp,True)[0]);s.names.append([round(sp[0],2),round(z+.1,2),round(-sp[1],2),round(math.atan2(d[1],d[0])+math.pi/2,3),n]);s.solid.append(Point(sp).buffer(.06));break
    def arrow(s,p,o):
        """the painted arrow that fits a blob in the photo; it points the way the traffic goes in that lane"""
        import arrows
        if not hasattr(s,'aw'): s.aw=[w for w in s.g.ride if w['h'] in('primary','secondary','tertiary','trunk','primary_link','secondary_link','tertiary_link','unclassified') and w['l'].length>3];s.at=STRtree([w['l'] for w in s.aw])
        w=s.aw[s.at.nearest(o)];l=w['l'];d=l.distance(o)
        if d>9: return None
        k=l.project(o);a=np.array(l.interpolate(max(0,k-1.5)).coords[0]);b=np.array(l.interpolate(min(l.length,k+1.5)).coords[0]);u=(b-a)/max(np.hypot(*(b-a)),1e-6);side=u[0]*(o.y-a[1])-u[1]*(o.x-a[0])
        one=w['t'].get('oneway')
        if one=='-1' or one not in('yes','1') and side>0: u=-u
        r=arrows.fit(p,math.atan2(u[1],u[0]));return r and r[0]
    def marks(s,tiles):
        """lines and arrows read in the aerial photo (marks.py); gives a test: is there a real line near p?"""
        M=marks.load();A=np.array(M['line']).reshape(-1,5);c=(A[:,:2]+A[:,2:4])/2;k=np.array([inside(*q,1) for q in c],bool) if len(A) else np.zeros(0,bool);A,c=A[k],c[k]
        if not len(A): return lambda *a:False
        from scipy.spatial import cKDTree
        T=cKDTree(c);D=A[:,2:4]-A[:,:2];L=np.linalg.norm(D,axis=1);D/=L[:,None];keep=s.dr.contains(Point(0,0))|shapely.contains(s.dr,shapely.points(c))
        Z=[o['p'] for o in s.osm if 'p' in o and o['t'].get('highway')=='crossing' and (o['t'].get('crossing') in('uncontrolled','zebra','marked') or 'zebra' in o['t'].get('crossing:markings',''))];zt=cKDTree(Z) if Z else None
        for i in np.nonzero(keep)[0]:
            if zt is not None and A[i,4]>.3 and zt.query(c[i])[0]<9: keep[i]=False;continue # bars of a zebra that is painted below
            if A[i,4]>.28 and L[i]<6: # a broad short line alone is the side of a car
                n=[j for j in T.query_ball_point(c[i],1.6) if j!=i and abs(D[j]@D[i])>.97 and A[j,4]>.28]
                if len(n)<2: keep[i]=False
        A,c,D=A[keep],c[keep],D[keep];T=cKDTree(c)
        for a in A: s.paint(a[:2],a[2:4],a[4] if a[4]>.24 else max(.11,a[4]*.9))
        for q in M['shape']:
            p=Polygon(np.array(q).reshape(-1,2));o=p.centroid
            if not inside(o.x,o.y,1) or not s.dr.contains(o) or p.area>6: continue
            p=s.arrow(p.buffer(0),o)
            if p is None: s.noarrow=getattr(s,'noarrow',0)+1;continue
            o=p.centroid;k=tkey((o.x,o.y))
            if k in tiles: v,f=tri(p);tiles[k].add('paint',np.c_[v[:,:2],s.g.h(v[:,0],v[:,1],True)+.022],f,v[:,:2],(238,238,232))
        s.nmark=len(A)
        def real(p,r,d=None): return any(d is None or abs(D[j]@d)<.3 for j in T.query_ball_point(p,r))
        return real
    def strip(s,tiles,l,w,h,mat,col,lift=0,step=2.5,uv=1):
        c=np.array(shapely.segmentize(l,step).coords);s.solid.append(LineString(c).buffer(w/2,cap_style='flat'))
        for a,b in zip(c,c[1:]):
            L=np.linalg.norm(b-a);k=tkey(a)
            if L<.05 or k not in tiles: continue
            d=(b-a)/L;n=np.array([-d[1],d[0]])*w/2;za,zb=s.g.h([a[0],b[0]],[a[1],b[1]],True)+lift;m=tiles[k]
            for p,q,zp,zq,o in((a-n,b-n,za,zb,0),(b+n,a+n,zb,za,0)): m.quad(mat,(*p,zp-.1),(*q,zq-.1),(*q,zq+h),(*p,zp+h),col)
            m.quad(mat,(*(a-n),za+h),(*(b-n),zb+h),(*(b+n),zb+h),(*(a+n),za+h),col)
            m.quad(mat,(*(a+n),za-.1),(*(a-n),za-.1),(*(a-n),za+h),(*(a+n),za+h),col);m.quad(mat,(*(b-n),zb-.1),(*(b+n),zb-.1),(*(b+n),zb+h),(*(b-n),zb+h),col)
    def hedges(s,tiles):
        big=[w['l'].buffer(max(w['w']/2+.3,1.5)) for w in s.g.ways if w['h']!='steps']+[w['l'].buffer(1.75) for w in s.g.ride];bt_=STRtree(big)
        for o in s.osm:
            b=o['t'].get('barrier')
            if b not in('hedge','fence','wall','retaining_wall') or 'g' not in o: continue
            l=LineString(o['g']).intersection(AREA_IN);q=[big[i] for i in bt_.query(l,predicate='intersects')]
            if q: l=l.difference(unary_union(q))
            for q in ([l] if l.geom_type=='LineString' else getattr(l,'geoms',[])):
                if q.geom_type!='LineString' or q.length<.6: continue
                h=num(o['t'].get('height'))
                old=A_BOX.intersects(q) or B_BOX.intersects(q) or CORE.contains(q.centroid);ft=o['t'].get('fence_type','')
                if b=='hedge': s.strip(tiles,q,.7,h or 1.5,'hedge',(255,255,255)) if old else s.G.hedge(q,.8,h or 1.6,[(206,230,180),(232,250,206),(250,255,214),(214,236,194),(208,232,206)][o['id']%5],R)
                elif b=='fence' and not old: # kind from the tag, otherwise ESTIMATED: boards by houses, steel panels elsewhere
                    nb=[s.bld.bs[i] for i in s.bt.query(q.buffer(12),predicate='intersects')]
                    if ft=='wood' or not ft and sum(getattr(k,'ty',None) in gardens.HOME|{'row'} for k in nb)>len(nb)/2: s.G.boards(q,h or 1.5,(128,100,74),0)
                    else: s.G.steel(q,h or (1.9 if ft in('chain_link','wire_mesh') else 1.25),(74,86,80) if ft!='metal' else (110,114,116),ft in('railing','bars') or not ft and q.length<40)
                elif b=='fence':
                    s.solid.append(q.buffer(.1));s.strip(tiles,q,.05,.06,'metal',(70,76,74),(h or 1.2));s.strip(tiles,q,.05,.06,'metal',(70,76,74),.3)
                    for p,d,_ in along(q,.16 if A_BOX.contains(q) or B_BOX.contains(q) else 1.2): 
                        k=tkey(p);z=float(s.g.h(*p,True)[0])
                        if k in tiles: tiles[k].box('metal',p,d,(-d[1],d[0]),.02,.02,z,z+(h or 1.2),(70,76,74))
                else: s.strip(tiles,q,.35,h or 1.4,'brick',(160,104,84));s.strip(tiles,q,.45,.08,'granite',(190,186,180),h or 1.4)
        rt_=STRtree([w['l'] for w in s.g.ride])
        for o in s.osm: # steps
            if o['t'].get('highway')=='steps' and 'g' in o:
                l=LineString(o['g']);w=num(o['t'].get('width'),2)
                if not AREA_IN.contains(l) or num(o['t'].get('layer'),0)<0: continue
                z0,z1=s.g.h([l.coords[0][0],l.coords[-1][0]],[l.coords[0][1],l.coords[-1][1]],True);n=max(2,int(l.length/.38))
                if abs(z1-z0)<.3: continue
                for p,d,sd in along(l,.38):
                    if any(s.g.ride[i]['l'].distance(Point(p))<s.g.ride[i]['w']/2+.15 for i in rt_.query(Point(p),predicate='dwithin',distance=6)): continue # never across a path
                    k=tkey(p);z=z0+(z1-z0)*(sd/l.length);t_=float(np.max(s.g.h([p[0]+d[1]*c for c in(-w*.4,0,w*.4)],[p[1]-d[0]*c for c in(-w*.4,0,w*.4)],True)));z=t_ if abs(t_-z)<1.3 else z
                    if k in tiles: tiles[k].box('granite',p,d,(-d[1],d[0]),.4,w,z-.5,z+.12,(196,192,184))
    def parking(s,tiles):
        ps=[poly_of(o) for o in s.osm if o['t'].get('amenity')=='parking' and o['t'].get('parking','surface') in('surface','street_side','lane') and o['type']!='node' and 'building' not in o['t']]
        aisle=unary_union([w['l'].buffer(w['w']/2-.3 if w['h']=='service' else 1.9 if w['h'] in DRIVE else 1.25) for w in s.g.ride]);shapely.prepare(aisle);done={}
        svc=[w for w in s.g.ride if w['h']=='service'];st_=STRtree([w['l'] for w in svc])
        def bay(m,u,v,q):
            st=Polygon([m+u*a*1.2+v*b*2.45 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]);c=(int(m[0]//6),int(m[1]//6))
            if not q.contains(st) or aisle.intersects(st.buffer(-.3)) or not s.free(m,1,False): return
            if any(st.buffer(-.2).intersects(o) for i in(-1,0,1) for j in(-1,0,1) for o in done.get((c[0]+i,c[1]+j),())): return
            done.setdefault(c,[]).append(st)
            for k in(-1.25,1.25): s.paintg(tiles,m+u*k-v*2.4,m+u*k+v*2.4)
            if R.random()<.55:
                a=math.atan2(v[1],v[0])+(math.pi if R.random()<.5 else 0);k_=R.randrange(64)
                if s.put('car',m,a,v=k_): s.solid.append(st.buffer(-.15))
        for p in ps:
            if p is None: continue
            for q in polys(p):
                if not AREA_IN.contains(q): continue
                from buildings import obb
                c,u,v,L,W,_=obb(q);shapely.prepare(q)
                rows=[-W/2+2.6] if W<9 else [-W/2+2.6,W/2-2.6]
                if W>=27:
                    r=-W/2+2.6+11.3
                    while r+5.1+11<W/2-2.6: rows+=[r,r+5.1];r+=16.4
                    if r+6.5<W/2-2.6-5: rows.append(r)
                big=q.buffer(.6);ways=[svc[i]for i in st_.query(q,predicate='intersects')] if W>=12 else [];near=[]
                for w in ways: # rows on both sides of the mapped aisles
                    for g_ in getattr(w['l'].intersection(q),'geoms',[w['l'].intersection(q)]):
                        if g_.geom_type!='LineString' or g_.length<5: continue
                        near.append(g_)
                        for a_,b_ in zip(np.array(g_.coords)[:-1],np.array(g_.coords)[1:]):
                            l=np.linalg.norm(b_-a_)
                            if l<5: continue
                            uu=(b_-a_)/l;vv=np.array([-uu[1],uu[0]])
                            for sg in(-1,1):
                                for k in np.arange(1.3,l-1.2,2.5): bay(a_+uu*k+vv*sg*(w['w']/2+2.5),uu,vv*sg,big)
                near=unary_union(near) if near else None
                if W<3.4: # parallel parking
                    for k in np.arange(-L/2+3,L/2-2.5,6): s.car(c+u*k,math.atan2(u[1],u[0]),q,aisle)
                    continue
                for r in rows:
                    for k in np.arange(-L/2+1.3,L/2-1.2,2.5):
                        m=c+u*k+v*r
                        if near is None or near.distance(Point(m))>13: bay(m,u,v,big)
    def roofcars(s):
        from buildings import roofbays
        for b in s.bld.bs:
            if b.t.get('building')!='parking' or b.rs!='flat' or not inside(*b.p.centroid.coords[0],1): continue
            r=random.Random(b.id)
            for m,u,v,_ in roofbays(b):
                if r.random()<.42: s.put('car',m,math.atan2(v[1],v[0])+(math.pi if r.random()<.5 else 0),v=r.randrange(64),z=b.z+b.eave+.02)
    def paintg(s,tiles,a,b):
        k=tkey(a)
        if k not in tiles: return
        d=(b-a)/np.linalg.norm(b-a);n=np.array([-d[1],d[0]])*.05
        for i in(0,1):
            p,q=a+(b-a)*i/2,a+(b-a)*(i+1)/2;C=[p-n,q-n,q+n,p+n];z=s.g.h([c[0] for c in C],[c[1] for c in C],True)+.125;tiles[k].quad('paint',*[(*c,zz) for c,zz in zip(C,z)],(225,225,220))
    def car(s,m,a,q,aisle):
        u=np.array([math.cos(a),math.sin(a)]);v=np.array([-u[1],u[0]]);b=Polygon([m+u*x*2.1+v*y*.85 for x,y in((-1,-1),(1,-1),(1,1),(-1,1))])
        if s.free(m,.9,False) and R.random()<.6 and not aisle.intersects(b.buffer(-.3)): s.put('car',m,a,v=R.randrange(64));s.solid.append(b)
    def gartner(s,tiles):
        """yards, beds, hedges, sheds and young trees of Gartnerbyen, see gartner.py"""
        gartner.props(s,tiles,tkey)
    def small(s):
        """flowers and pots by old houses, manhole covers. ESTIMATED"""
        for b in s.bld.bs:
            if b.style in('old','timber') and b.core and A_BOX.buffer(80).contains(Point(b.c)):
                for p,d,_ in along(b.p.buffer(.24,join_style='mitre').exterior,1.5,.7):
                    if R.random()<.34 and s.free(p,.16,False) and not s.dr.contains(Point(p)) and not any(abs((p[0]-(u[0]+v[0])/2))+abs(p[1]-(u[1]+v[1])/2)<np.linalg.norm(v-u)*.75+.6 for u,v,*_ in s.bld.fr.L): s.put('holly' if R.random()<.7 else 'pot',p,math.atan2(d[1],d[0]),R.uniform(.8,1.15),R.randrange(4),sep=.9)
        # manhole covers and drains where they really are: GeoDanmark Broenddaeksel and Nedloebsrist. A drain turns with the nearest road edge
        G=opendata.geo();E=[g for g,_ in G.get('Vejkant',[])];et=STRtree(E) if E else None;KB=[LineString(r.coords) for q in polys(s.dr) for r in [q.exterior]+list(q.interiors)];kt=STRtree(KB)
        for k,n in(('cover','Broenddaeksel'),('drain','Nedloebsrist')):
            for g,_ in G.get(n,[]):
                p=(g.x,g.y);P=Point(p)
                if not inside(*p,1) or len(s.bt.query(P,predicate='intersects')) or s.water.contains(P): continue
                a=R.random()*6.28;kb=None
                if k=='drain' and len(kt.query(P,predicate='dwithin',distance=1.3)): kb=KB[kt.query_nearest(P,all_matches=False)[0]]
                if k=='drain' and et is not None:
                    i=et.query_nearest(P,max_distance=6,all_matches=False)
                    if len(i): l=E[i[0]];u=l.project(P);q=np.subtract(l.interpolate(min(u+.5,l.length)).coords[0][:2],l.interpolate(max(u-.5,0)).coords[0][:2]);a=math.atan2(q[1],q[0])
                if k=='drain' and kb is not None and kb.distance(P)<1.3: # the drawn kerb may lie a little beside the real one: the drain stays in the gutter
                    u=kb.project(P);q=np.array(kb.interpolate(u).coords[0]);e=np.array(kb.interpolate(u+.3).coords[0])-np.array(kb.interpolate(max(u-.3,0)).coords[0]);e/=np.linalg.norm(e)+1e-9
                    for m in(np.array([-e[1],e[0]]),np.array([e[1],-e[0]])):
                        if s.dr.contains(Point(q+m*.27)): p=tuple(q+m*.27);P=Point(p);a=math.atan2(e[1],e[0]);break
                s.put(k,p,a,v=0,lift=.012 if s.dr.contains(P) else .082 if s.road.contains(P) else .112)
        # cable cabinets at the back of the pavement, ESTIMATED: about one each 130 m, they are on no free map
        pv=unary_union([p for m,l,p in s.g.out if m in('slab','setts','cobble')]);shapely.prepare(pv)
        hard=unary_union([p for m,l,p in s.g.out if m in('asphalt','asphalt2')]);shapely.prepare(hard)
        for w in s.g.ways:
            if w['h'] in('residential','tertiary','secondary') and not w['t'].get('bridge'):
                for p,d,_ in along(w['l'],170,37):
                    sg=R.choice((1,-1));n=np.array([-d[1],d[0]])*sg
                    O=[o for o in np.arange(.8,5,.2) if pv.contains(Point(p+n*(w['w']/2+o)))]
                    for o in((O[-1]+.1,O[-1]-.15) if O and O[-1]-O[0]>.9 else ()):
                        q=p+n*(w['w']/2+o)
                        if s.free(q,.35) and hard.distance(Point(q))>.45: s.put('cab',q,math.atan2(-n[1],-n[0])+math.pi/2,v=R.choice((0,1,1)),solid=.45,sep=40);break
    def ok_green(s,q):
        if not hasattr(s,'gr'): s.gr=unary_union([p for m,l,p in s.g.out if m in('grass','soil','litter')]).intersection(B_BOX.buffer(50));shapely.prepare(s.gr)
        return s.gr.contains(Point(q))
def graph(g):
    """ride network for robot, traffic and route"""
    ids={};pts=[];adj={};ways=[]
    for w in g.ride:
        idx=[]
        for nd,c in zip(w['nd'],w['l'].coords):
            if nd not in ids: ids[nd]=len(pts);pts.append(c)
            idx.append(ids[nd])
        t=w['t'];ways.append({'n':t.get('name',''),'h':w['h'],'w':round(w['w'],1),'p':idx,'o':1 if t.get('oneway')=='yes' else -1 if t.get('oneway')=='-1' else 0,'cl':1 if w.get('cy_left')=='track' else 0,'cr':1 if w.get('cy_right')=='track' else 0,'b':int(w['br']),**({'u':1} if '_lo' in t else {})})
        f={'cycleway':.8,'residential':1,'tertiary':1 if 'track' in(w.get('cy_left'),w.get('cy_right')) else 1.5,'living_street':1,'pedestrian':1.15,'service':1.6,'unclassified':1,'footway':2.2,'path':1.6,'secondary':1.5}.get(w['h'],1.5)
        for a,b in zip(idx,idx[1:]):
            d=math.dist(pts[a],pts[b])*f;adj.setdefault(a,[]).append((b,d));adj.setdefault(b,[]).append((a,d))
    def near(p): 
        main=comp(adj);return min(main,key=lambda i:math.dist(pts[i],p))
    def path(a,b,used=()):
        D={a:0};P={};h=[(0,a)]
        while h:
            d,u=heapq.heappop(h)
            if u==b: break
            if d>D[u]: continue
            for v,c in adj[u]:
                if used and frozenset((u,v)) in used: c*=5
                if d+c<D.get(v,1e18): D[v]=d+c;P[v]=u;heapq.heappush(h,(d+c,v))
        r=[b]
        while r[-1]!=a: r.append(P[r[-1]])
        return r[::-1]
    return pts,ways,near,path
_c=None
def comp(adj):
    global _c
    if _c is None:
        seen=set();best=set()
        for s in adj:
            if s in seen: continue
            q=[s];c={s}
            while q:
                u=q.pop()
                for v,_ in adj[u]:
                    if v not in c: c.add(v);q.append(v)
            seen|=c
            if len(c)>len(best): best=c
        _c=best
    return _c
