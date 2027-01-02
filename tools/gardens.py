"""Gardens, drives, hedges, yards, kerb parking and street trees outside the old town and Gartnerbyen. Nothing here is in the map data: everything is
ESTIMATED from the house outline, the nearest street and the free space. Nothing solid comes closer than CLEAR metres to a line people ride on."""
import math,random,numpy as np,shapely
from common import *
from homes import Q,rng,unit,plan,HOME,LIVE,WHITE
from surfaces import tkey,cells,CORE,DRIVE
CLEAR=1.75
SKIPLAND=('park','pitch','playground','track','sports_centre','garden','dog_park','golf_course','stadium','swimming_pool','bleachers')
class Gardens:
    def __init__(s,P,tiles):
        s.P=P;s.g=P.g;s.b=P.bld;s.t=tiles;s.m={k:Q() for k in tiles};g=s.g
        s.hard=[q for m,l,p in g.out if m not in('grass','litter') for _,q in cells(p,64)];s.hk=STRtree(s.hard)
        K=[]
        for o in s.P.osm:
            t=o['t']
            if o['type']!='node' and 'building' not in t and (t.get('leisure') in SKIPLAND or t.get('landuse') in('grass','forest','cemetery','recreation_ground','meadow','flowerbed','village_green') or t.get('natural') in('wood','water','scrub') or t.get('amenity') in('school','kindergarten','parking','grave_yard')):
                p=poly_of(o)
                if p is not None: K+=[p] if p.area<4000 else [q for _,q in cells(p.intersection(AREA),64)]
        s.keep=K+[g.water] if not g.water.is_empty else K;s.kt=STRtree(s.keep) if s.keep else None
        bar=[LineString(o['g']) for o in s.P.osm if o['t'].get('barrier') in('hedge','fence','wall') and 'g' in o];s.bar=bar;s.bart=STRtree(bar) if bar else None
        s.road=STRtree([w['l'] for w in g.ways]);s.taken=[]
    # ---------- small drawing helpers ----------
    def h(s,X): X=np.asarray(X,float).reshape(-1,2);return s.g.h(X[:,0],X[:,1],True)
    def q(s,p): return s.m.get(tkey(p))
    def box(s,mat,c,d,sx,sy,z0,z1,col,faces='lrfbt'):
        m=s.q(c)
        if m: m.box(mat,c,d,(-d[1],d[0]),sx,sy,z0,z1,col,faces)
    def band(s,mat,a,b,w,col,lift=.118):
        """flat paved strip from a to b, draped on the ground"""
        a,b=np.asarray(a,float),np.asarray(b,float);L=np.linalg.norm(b-a)
        if L<.2: return
        c=max(1,round(w/1.5));k=max(1,math.ceil(L/(2.5 if c==1 else 1.7)));d=(b-a)/L;n=np.array([-d[1],d[0]])*w/2;C=np.array([[a+(b-a)*i/k+n*(2*j/c-1) for j in range(c+1)] for i in range(k+1)]);z=s.h(C).reshape(k+1,c+1)+lift+(.035 if c>1 else .012);m=s.q(C.mean((0,1)))
        for i in range(k) if m else ():
            for j in range(c): P=[C[i,j],C[i+1,j],C[i+1,j+1],C[i,j+1]];m.q(mat,(*P[0],z[i,j]),(*P[1],z[i+1,j]),(*P[2],z[i+1,j+1]),(*P[3],z[i,j+1]),col,[tuple(p) for p in P])
    def solid(s,p): s.P.solid.append(p)
    def clear(s,geo,r=CLEAR): return not len(s.P.wt.query(geo,predicate='dwithin',distance=r))
    def nobld(s,geo,r=.1): return not len(s.P.bt.query(geo,predicate='dwithin',distance=r))
    def inroad(s,q,r=.35): return s.P.road.intersects(Point(q).buffer(r)) # on the real carriageway, which can be wider than the map data say
    def near_hard(s,p,r=.05): return len(s.hk.query(Point(p),predicate='dwithin',distance=r))>0
    def lines(s,g): return [q for q in([g] if g.geom_type=='LineString' else getattr(g,'geoms',[])) if q.geom_type=='LineString' and q.length>.7]
    def frame(s,l,step):
        c=np.array(shapely.segmentize(l.simplify(.05),step).coords);d=np.diff(c,axis=0);d/=np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-6);n=np.c_[-d[:,1],d[:,0]];v=np.r_[n[:1],n[:-1]+n[1:],n[-1:]];v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),.5);return c,d,v*(1/np.maximum((v*np.r_[n,n[-1:]]).sum(1,keepdims=True),.6)),s.h(c)
    def hedge(s,l,w,h,col,r):
        """clipped hedge: slightly narrower at the top, a little uneven"""
        if l.length<1.5: return
        c,d,v,z=s.frame(l,5);s.solid(l.buffer(w/2,cap_style='flat'));n=len(c);P=[]
        for i in range(n):
            e=r.uniform(-.05,.05);f=r.uniform(-.04,.04);P.append([(*(c[i]+v[i]*(o*w/2+(f if y>.1 else 0))),z[i]+(y*(h+e) if y else -.1)) for o,y in((-.92,0),(-1,.62),(-.78,1),(.78,1),(1,.62),(.92,0))])
        u=0;T=[tuple(x*k for x in col) for k in(1,1.1,1.16,1.1,1)];V=(0,h*.62,h,h+w*.8,h*1.4+w*.8,h*2+w*.8)
        for i in range(n-1):
            m=s.q(c[i]);L=float(np.linalg.norm(c[i+1]-c[i]))
            if m: [m.q('hedge',P[i+1][k],P[i][k],P[i][k+1],P[i+1][k+1],T[k],((u+L,V[k]),(u,V[k]),(u,V[k+1]),(u+L,V[k+1]))) for k in range(5)]
            u+=L
        for i,sg in((0,1),(n-1,-1)):
            m=s.q(c[i]);p=P[i] if sg>0 else P[i][::-1]
            if m: m.q('hedge',p[5],p[0],p[1],p[4],T[1]);m.q('hedge',p[4],p[1],p[2],p[3],T[1])
    def wallbar(s,l,h,mat,col,w=.24,cap=(196,190,182)):
        c,d,v,z=s.frame(l,4);s.solid(l.buffer(w/2+.05,cap_style='flat'))
        for i in range(len(c)-1):
            L=float(np.linalg.norm(c[i+1]-c[i]));m=s.q(c[i]);zz=float(z[i]+z[i+1])/2
            if m: m.box(mat,(c[i]+c[i+1])/2,d[i],(-d[i][1],d[i][0]),L+.02,w,min(z[i],z[i+1])-.2,zz+h,col,'lrfb');m.box('granite',(c[i]+c[i+1])/2,d[i],(-d[i][1],d[i][0]),L+.04,w+.1,zz+h,zz+h+.06,cap,'lrfbt')
    def boards(s,l,h,col,kind=0):
        """wooden fence. kind 0: lying boards, 1: pickets, 2: closed board fence"""
        s.solid(l.buffer(.1,cap_style='flat'));c,d,v,z=s.frame(l,2.4);dk=tuple(x*.82 for x in col)
        for i in range(len(c)):
            m=s.q(c[i]);e=d[min(i,len(d)-1)]
            if m: m.box('wood',c[i],e,(-e[1],e[0]),.09,.09,z[i]-.1,z[i]+h+.04,dk)
            if i==len(c)-1 or not m: continue
            a,b=c[i],c[i+1];L=float(np.linalg.norm(b-a));o=np.array([-e[1],e[0]])*.05
            def board(y0,y1,o=o): # both faces of a thin board
                m.q('wood',(*(a-o),z[i]+y0),(*(b-o),z[i+1]+y0),(*(b-o),z[i+1]+y1),(*(a-o),z[i]+y1),col);m.q('wood',(*(b-o*.5),z[i+1]+y0),(*(a-o*.5),z[i]+y0),(*(a-o*.5),z[i]+y1),(*(b-o*.5),z[i+1]+y1),dk)
            if kind==0:
                k=max(2,int(h/.3));[board(.12+(h-.12)*j/k,.12+(h-.12)*(j+.72)/k) for j in range(k)]
            elif kind==2: board(.06,h)
            else:
                board(.25,.33);board(h-.3,h-.22);k=max(1,int(L/.17))
                for j in range(k):
                    x=(j+.5)/k;p=a+(b-a)*x+o*1.15;zz=z[i]+(z[i+1]-z[i])*x;g=e*.045;m.q('wood',(*(p-g),zz+.08),(*(p+g),zz+.08),(*(p+g),zz+h),(*(p-g),zz+h),col);m.q('wood',(*(p+g),zz+.08),(*(p-g),zz+.08),(*(p-g),zz+h),(*(p+g),zz+h),col)
    def steel(s,l,h,col=(70,82,76),bars=False):
        """panel fence: posts every 2.5 m, lying wires, and uprights only on low fences. About 12 (24) triangles a metre"""
        s.solid(l.buffer(.1,cap_style='flat'));c,d,v,z=s.frame(l,2.5);ys=[.1,h-.03] if bars else [.08+(h-.1)*j/(6 if h<1.6 else 8) for j in range(7 if h<1.6 else 9)]
        for i in range(len(c)):
            m=s.q(c[i]);e=d[min(i,len(d)-1)]
            if not m: continue
            m.box('metal',c[i],e,(-e[1],e[0]),.05,.05,z[i]-.1,z[i]+h+.05,col)
            if i==len(c)-1: continue
            a,b=c[i],c[i+1];L=float(np.linalg.norm(b-a))
            def two(p,q,zp,zq,y0,y1): m.q('metal',(*p,zp+y0),(*q,zq+y0),(*q,zq+y1),(*p,zp+y1),col);m.q('metal',(*q,zq+y0),(*p,zp+y0),(*p,zp+y1),(*q,zq+y1),col)
            for y in ys: two(a,b,z[i],z[i+1],y-(.018 if bars else .007),y+(.018 if bars else .007))
            k=max(2,round(L/(.16 if bars else .42)))
            for j in range(1,k): x=j/k;p=a+(b-a)*x;zz=z[i]+(z[i+1]-z[i])*x;r=.011 if bars else .005;two(p-e*r,p+e*r,zz,zz,.08,h)
    # ---------- plots ----------
    def plots(s):
        from buildings import halfclip,obb
        H=[b for b in s.b.bs if getattr(b,'ty',None) in LIVE and inside(*b.c,4)];M=[b for b in s.b.bs if b.p.area>62 and getattr(b,'ty',None) not in('garage','shed','green')];mt=STRtree([b.p for b in M]);s.H=[]
        for b in H:
            plan(s.b,b)
            if b.fe is None: continue
            c,u,v,L,W,_=b.o;f=b.fe;e=12 if b.ty=='allot' else 10 if b.ty.startswith('block') else 15;p=Polygon([c+u*i*(L/2+e)+v*j*(W/2+e) for i,j in((-1,-1),(1,-1),(1,1),(-1,1))])
            for i in mt.query(b.p,predicate='dwithin',distance=2*e+1):
                k=M[i]
                if k is b: continue
                A,B=np.array(shapely.shortest_line(b.p,k.p).coords);w=B-A;l=np.linalg.norm(w)
                ax=(b if b.id<k.id else k);ob=getattr(ax,'o',None) or obb(ax.p) or b.o;n=unit(w) if l>.3 else unit(np.array(k.p.centroid.coords[0])-np.array(b.p.centroid.coords[0]))
                for t in(ob[1],ob[2],-ob[1],-ob[2]):
                    if t@n>(.9 if l>.3 else .7): n=np.array(t);break
                m=(A+B)/2;p=halfclip(p,n[0],n[1],-(n@m))
                if p.is_empty: break
            if p.is_empty: continue
            hd=[s.hard[i] for i in s.hk.query(p,predicate='intersects')];kp=[s.keep[i] for i in s.kt.query(p,predicate='intersects') if not s.keep[i].contains(b.p.centroid)] if s.kt else []
            q=p.difference(unary_union(hd+kp)) if hd or kp else p;q=max([k for k in polys(q) if k.distance(b.p)<2],key=lambda k:k.area,default=None)
            if q is None or q.area<12: continue
            b.plot=q.union(b.p.buffer(.01)) if q.intersects(b.p) else q;b.plot=max(polys(b.plot),key=lambda k:k.area);s.H.append(b)
        s.pt=STRtree([b.plot for b in s.H]) if s.H else None
        s.out_=[b for b in s.b.bs if getattr(b,'ty',None) in('garage','shed','green') or b.t.get('building')=='carport'];s.ot=STRtree([b.p.centroid for b in s.out_]) if s.out_ else None
    def reach(s,p,n,mx=26):
        """straight line from a door to the first paved ground. None if a house is in the way"""
        l=LineString([p+n*.6,p+n*mx]);ds=[l.intersection(s.hard[i]) for i in s.hk.query(l,predicate='intersects')];ds=[Point(l.coords[0]).distance(x)+.6 for x in ds if not x.is_empty]
        if ds:
            e=p+n*(min(ds)+.1);l=LineString([p+n*.6,e])
            if s.nobld(l,.25): return e
        i=s.hk.query_nearest(Point(p+n*1.5),max_distance=mx*.8)
        if len(i):
            q=p+n*1.5;e=np.array(shapely.shortest_line(Point(q),s.hard[i[0]]).coords[-1]);l=LineString([q,e]) if np.linalg.norm(e-q)>.3 else None
            if l is not None and s.nobld(l,.5) and (e-q)@n>-2: return e
    def house(s,b):
        r=rng(b.id+91);est=rng(b.seed+92);P=s.P;S=b.sp;era=S['era'];f=b.fe;d,n=f['d'],f['n'];plot=b.plot;ty=b.ty;gaps=[];pv=est.choice(['slab','slab','concrete','granite','gravel']) if ty!='allot' else 'gravel';pc={'slab':(228,224,216),'concrete':(206,200,190),'granite':(178,166,156),'gravel':(255,255,255)}[pv];pcar=r.choice(['slab','concrete','gravel','asphalt2','granite']);pcc={'slab':(206,202,196),'concrete':(196,190,182),'granite':(164,138,126),'gravel':(255,255,255),'asphalt2':(255,255,255)}[pcar]
        block=ty.startswith('block');row=ty=='row'
        # paths from the doors
        for p,m,_ in b.doors:
            e=s.reach(p,m);w=1.15 if not block else 1.7
            if e is None: continue
            rise=b.z+S['pl']-float(s.h(p+m*.6)[0]);o=min(1.0+max(0,rise-.18)*1.6,2.6) if rise>.12 else .1;q0=p+m*o
            if (e-q0)@m>.2 and np.linalg.norm(e-q0)>.3: t=unit(e-q0);s.band(pv,q0-t*.2,e,w,pc);gaps.append(LineString([p,q0,e+t*1.2]).buffer(w/2+.28,cap_style='flat'))
            if block:
                al=np.array([-m[1],m[0]])
                for k in range(est.choice([0,3,4,6])):
                    q=p+m*1.6+al*(2.3+k*.62)
                    if s.nobld(Point(q),.5) and plot.contains(Point(q)) and s.clear(Point(q),2.0): P.put('rack',q,math.atan2(m[1],m[0]));r.random()<.7 and P.put('pbike',q,math.atan2(m[1],m[0])+r.uniform(-.1,.1),v=r.randrange(6),solid=.3)
            elif r.random()<.45: P.put('pot',p+m*.45+d*.95,r.random()*6,r.uniform(.8,1.2))
        # drive, carport, car
        L=f['L'];drive=None;c0=(f['a']+f['b'])/2;mine=[s.out_[i] for i in s.ot.query(plot,predicate='intersects')] if s.ot is not None else [];gar=[k for k in mine if k.ty=='garage' or k.t.get('building')=='carport'] if not block else []
        ext=np.array(b.p.exterior.coords)@d;lo,hi=ext.min()-c0@d,ext.max()-c0@d
        if not block and ty!='allot' and not row:
            cand=[]
            for k in gar: cg=np.array(k.p.centroid.coords[0]);cand.append(((cg-c0)@d,2.9,(cg-c0)@n+math.sqrt(k.p.area)*.3,1))
            sd=[(hi+2.1,2.9,-4.5,0),(lo-2.1,2.9,-4.5,0)];cand+=sd if r.random()<.5 else sd[::-1]
            for x,w,y0,g_ in cand:
                a=c0+d*x+n*max(y0,-9 if g_ else -4.5);hit=s.reach(a+n*.2,n,34) if not g_ else s.reach(a+n*1.2,n,34)
                if hit is None or abs((hit-a)@d)>.6: continue
                e=a+n*((hit-a)@n);ln=float((e-a)@n);R=LineString([a,e]).buffer(w/2,cap_style='flat')
                if ln<5.4 or R.intersection(plot).area<.86*R.area or any(R.distance(q)<.1 for q in gaps) and not g_ or not s.nobld(LineString([a+n*(1.5 if g_ else 0),e]).buffer(w/2-.1,cap_style='flat'),.05): continue
                drive=(a,e,w,g_,ln);break
            if drive and (gar or r.random()<.86):
                a,e,w,g_,ln=drive;s.band(pcar,a,e+n*.1,w,pcc,.112);gaps.append(LineString([a,e+n*1.5]).buffer(w/2+.15,cap_style='flat'))
                if not g_ and r.random()<.42 and ln>9:
                    m=a+n*2.7;z=float(s.h(m)[0]);wd=S['dc'] if r.random()<.2 else r.choice([(112,90,74),(156,124,90),(226,224,216),(100,102,104)]);s.box('felt',m,n,5.6,3.0,z+2.42,z+2.5,(84,84,86),'t');s.box('wood',m,n,5.6,3.0,z+2.24,z+2.5,wd,'lrfbu')
                    for i in(-1,1):
                        for j in(-1,1): q=m+n*i*2.5+d*j*1.36;s.box('wood',q,n,.11,.11,z-.1,z+2.25,wd,'lrfb');s.solid(Point(q).buffer(.12))
                if r.random()<.68:
                    y=min(ln-3.1,r.uniform(2.6,6));m=a+n*max(y,2.5);al=math.atan2(n[1],n[0])+(math.pi if r.random()<.6 else 0);R=LineString([m-n*2.2,m+n*2.2]).buffer(.9,cap_style='flat')
                    if s.clear(R,1.25) and s.nobld(R,.1): P.put('car',m,al,v=r.randrange(64),lift=.11);s.solid(R)
            else: drive=None
        G=unary_union(gaps) if gaps else Polygon();B=b.p
        # hedges, walls and fences round the plot
        ring=plot.buffer(-.42,join_style='mitre');ring=max(polys(ring),key=lambda k:k.area,default=None)
        kind=r.choices(['hedge','wall','wood','bush','none'],[60,11,12,8,9])[0] if not row else est.choice(['hedge','hedge','hedge','wood','none']);hc=r.choice([(232,250,206),(250,255,214),(214,236,194),(255,250,206),(208,232,206)]);hh=r.choice([.95,1.2,1.5,1.75,1.8]) if not row else .95;wc=b.wc if b.wm=='brick' else (226,222,212);fcol=r.choice([WHITE,(126,98,76),(104,98,92),(158,130,100),(108,122,106)])
        if block: kind='hedge' if est.random()<.5 else 'none';hh=.8;hc=(196,222,170)
        if ty=='allot': kind=r.choice(['hedge','hedge','wood','none']);hh=r.choice([1.1,1.5,1.7])
        if ring is not None and ring.area>25 and not P.real: # where hedges and fences are measured none are invented
            # cut away what is at paths, houses and mapped fences
            E=ring.exterior.simplify(.35);E=LineString(E.coords);cut=[G.buffer(.05)] if gaps else [];cut+=[P.wl[i].buffer(CLEAR+.4) for i in P.wt.query(E.buffer(CLEAR+.5),predicate='intersects')]+[P.B[i].buffer(.75 if P.B[i] is not B else 1.3) for i in P.bt.query(E.buffer(1.4),predicate='intersects')]+([s.bar[i].buffer(1.3) for i in s.bart.query(E.buffer(1.3),predicate='intersects')] if s.bart else [])
            c=np.array(shapely.segmentize(E,4.5).coords);grp=[]
            for a,e in zip(c,c[1:]):
                l=np.linalg.norm(e-a)
                if l<.05: continue
                t=(e-a)/l;o=np.array([t[1],-t[0]])*(1 if ring.exterior.is_ccw else -1);m=(a+e)/2+o*.85
                if s.near_hard(m,.35): k='street'
                else:
                    j=[s.H[i] for i in s.pt.query(Point(m),predicate='intersects') if s.H[i] is not b];k='mine' if not j or min(x.id for x in j)>b.id else 'theirs'
                    if not j and block: k='open'
                if grp and grp[-1][0]==k: grp[-1][1].append(tuple(e))
                else: grp.append([k,[tuple(a),tuple(e)]])
            cu=unary_union(cut) if cut else Polygon()
            for k,pts in grp:
                if k in('theirs','open') or block and k!='street' : continue
                for l in s.lines(LineString(pts).difference(cu)):
                    if k=='street':
                        if kind=='hedge': s.hedge(l,.62,hh,hc,r)
                        elif kind=='wall': s.wallbar(l,.55 if r.random()<.7 else .95,'brick' if b.wm=='brick' else 'plaster',wc)
                        elif kind=='wood': s.boards(l,1.0,fcol,1 if l.length<16 and fcol is WHITE else 0)
                        elif kind=='bush': [P.put('bush',np.array(l.interpolate(x).coords[0]),r.random()*6,r.uniform(.7,1.15),r.randrange(3)) for x in np.arange(.6,l.length-.3,1.25)]
                    else:
                        x=r.random()
                        if ty=='allot' and x<.5 or row and x<.3: s.boards(l,1.1,fcol,0)
                        elif x<.62: s.hedge(l,.7,r.choice([1.5,1.7,1.8]),hc if kind=='hedge' else (196,222,170),r)
                        elif x<.8: s.boards(l,1.7,fcol if fcol is not WHITE else (126,98,76),2)
        if block:
            for _ in range(3):
                q=np.array(b.p.centroid.coords[0])+np.array([r.uniform(-1,1),r.uniform(-1,1)])*(b.o[3]/2+8)
                if plot.contains(Point(q)) and s.nobld(Point(q),4.5) and s.clear(Point(q),1.6) and not G.intersects(Point(q).buffer(1)): P.tree(q,sc=r.uniform(.45,.8)) if r.random()<.6 else P.put('bush',q,0,r.uniform(.9,1.5),r.randrange(3))
            return
        inner=plot.buffer(-1.1);ok=lambda g,k=.3:inner.contains(g) and s.nobld(g,k) and not G.intersects(g)
        # beds along the front with shrubs and flowers
        y=.62;xs=sorted([float((p-f['a'])@d) for p,_,_ in b.doors]);x=.35
        for x1 in xs+[f['L']+.75]:
            a,e=f['a']+d*x+n*y,f['a']+d*(x1-1.1)+n*y
            if x1-1.1-x>1.4 and r.random()<(.75 if not row else .6):
                bd=LineString([a,e]).buffer(.42,cap_style='flat')
                if plot.contains(bd.buffer(-.1)) and not G.intersects(bd.buffer(-.05)):
                    s.band('soil',a,e,.85,(255,255,255),.125);k=int((x1-1.1-x)/.95)
                    for i in range(k):
                        q=a+(e-a)*((i+.5)/k)+n*r.uniform(-.12,.12);u=r.random()
                        if u<.42: P.put('bush',q,r.random()*6,r.uniform(.38,.62),r.randrange(3))
                        elif u<.72: P.put('holly',q,r.random()*6,r.uniform(.55,.95),r.randrange(4))
            x=x1+1.1
        # terrace behind the house
        W=b.o[4] if abs(b.o[1]@d)>.7 else b.o[3];bk=-n;back=min(((np.array(q)-c0)@n for q in b.p.exterior.coords),default=0)
        N=[(0,min(4.6,L*.6))] if not row else [(-L/2+(L/len(b.doors))*(i+.5),L/len(b.doors)*.62) for i in range(len(b.doors))] if b.doors else []
        for x,w in N:
            a=c0+d*x+n*(back-.05);R=LineString([a,a+bk*3]).buffer(w/2,cap_style='flat')
            if R.intersection(plot).area<.9*R.area or s.near_hard(a+bk*2,1.5): continue
            s.band(pv if pv!='gravel' else 'slab',a,a+bk*3,w,pc,.12);q=a+bk*1.7
            if r.random()<(.4 if not row else .25) and s.nobld(Point(q),.9): P.put('table',q,r.random()*3);r.random()<.4 and P.put('parasol',q,0,v=r.randrange(3))
            if row and x>-L/2+w and r.random()<.9: g=a-d*(L/len(b.doors)/2);s.boards(LineString([g+bk*.1,g+bk*2.4]),1.75,fcol if fcol is not WHITE else (126,98,76),2)
            if r.random()<.4: P.put('bush',a+bk*2.6+d*(w/2+.6),0,r.uniform(.5,.9),r.randrange(3))
        # shed, flag pole, trees
        A=np.array(plot.exterior.coords);far=sorted(A,key=lambda q:(q-c0)@n)[:5]
        if ty not in('allot','row') and not getattr(b,'geo',0) and not any(k.ty in('shed','green') for k in mine) and r.random()<.5: # no measured outlines: an ESTIMATED shed
            for q in far:
                q=q+unit(np.array(plot.centroid.coords[0])-q)*3.1;R=Polygon([q+d*i*1.6+n*j*1.25 for i,j in((-1,-1),(1,-1),(1,1),(-1,1))])
                if inner.contains(R) and s.nobld(R,2.5) and s.clear(R):
                    z=float(s.h(q)[0]);wc2=r.choice([(140,62,52),(104,98,92),(158,130,100),(92,116,98),(222,220,210)]);s.box('wood',q,d,3.0,2.3,z-.2,z+2.0,wc2,'lrfb');m=s.q(q);s.solid(R)
                    if m:
                        for sg in(-1,1): e0,e1=q-d*1.65+n*sg*1.35,q+d*1.65+n*sg*1.35;r0,r1=q-d*1.65,q+d*1.65;Pq=[(*e0,z+1.92),(*e1,z+1.92),(*r1,z+2.55),(*r0,z+2.55)];cr=(e1-e0)[0]*(r1-e1)[1]-(e1-e0)[1]*(r1-e1)[0];m.q('felt',*(Pq if cr>0 else [Pq[1],Pq[0],Pq[3],Pq[2]]),(72,72,74))
                        for sg in(-1,1): t=q+d*sg*1.5;m.q('wood',*[(*(t+n*o*sg),h_) for o,h_ in((1.15,z+2.0),(-1.15,z+2.0),(-.02,z+2.52),(.02,z+2.52))][::1 if (d[0]*n[1]-d[1]*n[0])<0 else -1],wc2)
                        m.box('wood',q+n*1.17,d,n,.85,.05,z,z+1.8,tuple(v*.75 for v in wc2) if sum(wc2)>300 else (200,196,186),'lrft')
                    break
        if ty in HOME and r.random()<.09:
            q=c0+n*3.2+d*(lo*.7)
            if ok(Point(q),1.5): z=float(s.h(q)[0]);s.box('metal',q,d,.09,.09,z,z+8.2,(244,244,240),'lrfb');s.box('metal',q,d,.14,.14,z+8.2,z+8.34,(206,170,70));s.solid(Point(q).buffer(.1))
        for _ in range(4 if ty!='allot' else 2):
            a0,b0,a1,b1=plot.bounds;q=(r.uniform(a0,a1),r.uniform(b0,b1))
            if ok(Point(q),2.6) and s.clear(Point(q),1.4): P.tree(q,sc=r.uniform(.3,.62)) if r.random()<.55 else P.put('bush',q,r.random()*6,r.uniform(.8,1.5),r.randrange(3))
        if ty=='allot': # vegetable beds and berry bushes
            a0,b0,a1,b1=plot.bounds
            for _ in range(5):
                q=np.array([r.uniform(a0,a1),r.uniform(b0,b1)]);ln=r.uniform(2.5,4.5);B_=LineString([q-d*ln/2,q+d*ln/2+n*2.6]).envelope.buffer(.4)
                if not ok(B_,.8): continue
                for k in range(r.choice([2,3])):
                    a=q-d*ln/2+n*k*1.25;s.band('soil',a,a+d*ln,.85,(255,255,255),.12);u=r.random()
                    for j in range(int(ln/.8)) if u<.75 else (): P.put('bush' if u<.5 else 'holly',a+d*(.4+j*.8),r.random()*6,r.uniform(.25,.45) if u<.5 else r.uniform(.4,.7),r.randrange(3))
                break
        # letter box and bins
        if gaps:
            l=gaps[-1].intersection(plot);c=np.array(l.centroid.coords[0]) if not l.is_empty else c0;w=(1.75 if drive else .95);e=(drive[1] if drive else None)
            if e is None and b.doors: e=s.reach(b.doors[0][0],b.doors[0][1])
            if e is not None:
                q=e-n*.75+d*w*(1 if r.random()<.5 else -1)
                if s.clear(Point(q),1.3) and s.nobld(Point(q),.3) and not s.inroad(q,.2): z=float(s.h(q)[0]);s.box('metal',q,d,.06,.06,z,z+.95,(70,72,74),'lrfb');s.box('metal',q,d,.38,.24,z+.92,z+1.24,r.choice([(40,42,44),(226,224,216),(150,36,34),(46,72,58)]),'lrfbtu');s.solid(Point(q).buffer(.15))
            if r.random()<.7:
                q=c0+d*(hi+.45 if r.random()<.5 else lo-.45)-n*1.1
                if s.nobld(Point(q),.05) and plot.contains(Point(q)) and s.clear(Point(q),1.3):
                    [s.bin(q-n*.68*k,n,r) for k in range(r.choice([1,2,2])) if not s.inroad(q-n*.68*k)]
    def bin(s,q,n,r):
        """wheeled household bin"""
        z=float(s.h(q)[0])+.1;c=r.choice([(66,84,72),(70,74,76),(66,84,72),(58,62,66)]);d=np.array([-n[1],n[0]]);s.box('metal',q,d,.5,.55,z+.05,z+.95,c,'lrfb');s.box('metal',q,d,.56,.64,z+.95,z+1.03,tuple(v*.8 for v in c));s.solid(Point(q).buffer(.3))
    # ---------- works, streets ----------
    def yards(s):
        """containers, pallets, bins and vans beside industrial buildings and shops"""
        P=s.P;COLR=[(52,86,120),(140,58,44),(86,102,84),(168,168,164),(196,150,62)]
        for b in s.b.bs:
            if getattr(b,'ty',None) not in('industry','market') or not inside(*b.c,6): continue
            plan(s.b,b);r=rng(b.id+17);c=np.array(b.p.exterior.coords);n_=0
            for a,e in zip(c,c[1:]):
                L=np.linalg.norm(e-a)
                if L<11 or b.fe is not None and abs((a-b.fe['a'])@b.fe['n'])<.1 and b.ty=='market': continue
                d=(e-a)/L;n=np.array([d[1],-d[0]])
                for x in np.arange(5,L-4,9.5):
                    u=r.random();q=a+d*x+n*(1.9 if u<.3 else 2.6)
                    if n_>5 or u>.62: continue
                    ln,w=(6.1,2.44) if u<.3 else (2.4,1.2) if u<.5 else (4.6,1.9);R=Polygon([q+d*i*ln/2+n*j*w/2 for i,j in((-1,-1),(1,-1),(1,1),(-1,1))])
                    if not s.nobld(R,.3) or not s.clear(R,2.6) or not s.near_hard(q,0) or any(s.g.ways[i]['l'].distance(R)<s.g.ways[i]['w']/2+(2.9 if s.g.ways[i]['h'] in DRIVE else 1) for i in s.road.query(R.buffer(9),predicate='intersects')): continue
                    z=float(s.h(q)[0])+.1;n_+=1
                    if u<.3:
                        col=r.choice(COLR);s.box('cladding',q,d,ln,w,z,z+2.6,col);dk=tuple(v*.8 for v in col)
                        m=s.q(q)
                        if m:
                            for k in range(13):
                                for sg in(-1,1): m.box('cladding',q+d*(-2.8+k*.467)+n*sg*(w/2+.02),d,n,.16,.05,z+.15,z+2.45,dk,'lrfb')
                    elif u<.5: [s.box('wood',q+d*(k-.5)*1.3,d,1.2,.8,z+.15*i,z+.15*i+.12,(176,148,110)) for k in(0,1) for i in range(r.randint(2,7))]
                    else: P.put('car',q,math.atan2(d[1],d[0]),v=4+8*r.randrange(8))
                    s.solid(R)
    def streets(s):
        """street trees, cars along the kerb and grey cable cabinets, where the map has none"""
        from props import along
        P=s.P;T=[Point(p[0],-p[2]) for p in P.I.get('tree',[])];tt=STRtree(T) if T else None;CAR=[Point(p[0],-p[2]) for p in P.I.get('car',[])];J={}
        for w in s.g.ways:
            if w['h'] in DRIVE:
                for c in(w['l'].coords[0],w['l'].coords[-1]): J[(round(c[0]),round(c[1]))]=Point(c)
        J=STRtree(list(J.values()));occ=[]
        old=lambda p:CORE.buffer(20).contains(p) or A_BOX.contains(p) or B_BOX.buffer(10).contains(p)
        for w in s.g.ways:
            if w['h'] not in('residential','tertiary','unclassified','living_street') or w['br'] or w['l'].length<22 or old(w['l'].centroid) or w.get('gate'): continue
            r=rng(hash(w['t'].get('name') or w['id']) if isinstance(w['t'].get('name') or w['id'],int) else sum(ord(c)*(i+7) for i,c in enumerate(w['t']['name'])));r2=rng(w['id']);l=w['l'];hw=w['w']/2;res=w['h'] in('residential','living_street')
            trees=r.random()<.38;side=r.choice([(1,),(-1,),(1,-1)]);st=r.choice([13,16,19]);v=r.choice([0,1,1,2]);sc=r.uniform(.5,.85);park=res and r.random()<.75;ps=r.choice([1,-1])
            if trees:
                for p,d,sd in along(l,st,7):
                    for sg in side:
                        o=np.array([-d[1],d[0]])*sg;trk=w.get('cy_'+('left' if sg>0 else 'right'))=='track';q=p+o*(hw+(.75 if not trk else 2.85))
                        Pq=Point(q)
                        if len(J.query(Pq,predicate='dwithin',distance=11)) or tt is not None and len(tt.query(Pq,predicate='dwithin',distance=9)) or not s.nobld(Pq,2.6) or not s.clear(Pq,1.3) or not inside(*q,3): continue
                        if any(k.covers(Pq) for k in [s.hard[i] for i in s.hk.query(Pq,predicate='intersects')] ) and P.dr.distance(Pq)<.45: continue
                        if P.put('tree',q,r2.random()*6.28,sc*r2.uniform(.88,1.12),v,lift=.05,solid=.28,sep=6): occ.append(Pq);m=s.q(q);m and s.near_hard(q,0) and s.band('soil',q-d*.55,q+d*.55,1.1,(255,255,255),.118)
            if park:
                for p,d,sd in along(l,6.4,9):
                    if r2.random()>.3: continue
                    o=np.array([-d[1],d[0]])*ps;wk=w['t'].get('sidewalk') in('both','left' if ps>0 else 'right');c=p+o*(hw-.95 if w['w']>=7 or not wk else hw+.28);R=LineString([c-d*2.3,c+d*2.3]).buffer(.88,cap_style='flat')
                    if len(J.query(R,predicate='dwithin',distance=9)) or not s.clear(R,1.12) or not s.nobld(R,.8) or not inside(*c,6) or any(R.distance(k)<.5 for k in occ) or any(R.intersects(k) for k in s.near_solid(R)): continue
                    gp=[s.g.kerbroad.distance(Point(c+o*.9))]
                    if gp[0]>1.6: continue
                    P.put('car',c,math.atan2(d[1],d[0])+(math.pi if ps>0 else 0),v=r2.randrange(64),lift=.02 if w['w']>=7 or not wk else .07);s.solid(R);s.grid(R)
            for p,d,sd in along(l,95,r2.uniform(18,60)):
                sg=r2.choice([1,-1]);o=np.array([-d[1],d[0]])*sg;q=p+o*(hw+(2.05 if w['t'].get('sidewalk') in('both','left' if sg>0 else 'right') else 1.5))
                if len(J.query(Point(q),predicate='dwithin',distance=8)) or not s.clear(Point(q),1.35) or s.inroad(q) or not s.nobld(Point(q),.4) or not inside(*q,3) or any(Point(q).distance(k)<.7 for k in s.near_solid(Point(q).buffer(1))): continue
                z=float(s.h(q)[0])+.08;c=r2.choice([(150,158,150),(128,140,130),(168,170,166)]);s.box('metal',q,d,.75,.32,z,z+1.05,c);s.box('metal',q,d,.8,.37,z+1.05,z+1.1,tuple(v*.8 for v in c));s.solid(Point(q).buffer(.35))
    def grid(s,R):
        for i in range(int(R.bounds[0]//8),int(R.bounds[2]//8)+1):
            for j in range(int(R.bounds[1]//8),int(R.bounds[3]//8)+1): s.sg.setdefault((i,j),[]).append(R)
    def near_solid(s,R):
        if not hasattr(s,'sg'): s.sg={};[s.grid(p) for p in s.P.solid if not p.is_empty]
        return {id(k):k for i in range(int(R.bounds[0]//8),int(R.bounds[2]//8)+1) for j in range(int(R.bounds[1]//8),int(R.bounds[3]//8)+1) for k in s.sg.get((i,j),[])}.values()
    def lawns(s):
        """loose trees and shrubs on the open lawns between apartment blocks"""
        B=[b for b in s.b.bs if getattr(b,'ty',None) in('block30','block60','blocknew','school','office')];P=s.P
        if not B: return
        bt=STRtree([b.p for b in B]);X0,Y0,X1,Y1=AREA.bounds
        for i in range(int(X0//15),int(X1//15)+1):
            for j in range(int(Y0//15),int(Y1//15)+1):
                r=rng(i*4099+j);q=((i+r.random())*15,(j+r.random())*15);pt=Point(q)
                if r.random()>.5 or not inside(*q,4) or CORE.contains(pt) or A_BOX.contains(pt) or B_BOX.contains(pt) or not len(bt.query(pt,predicate='dwithin',distance=38)) or not s.nobld(pt,5.5) or s.near_hard(q,1.2) or not s.clear(pt,2.2) or s.kt and any(s.keep[k].area<30000 for k in s.kt.query(pt,predicate='intersects')): continue
                if r.random()<.62: P.tree(q,sc=r.uniform(.5,.95))
                else:
                    for k in range(r.randint(2,5)): w=(q[0]+r.uniform(-1.7,1.7),q[1]+r.uniform(-1.7,1.7));P.put('bush',w,r.random()*6,r.uniform(.8,1.5),r.randrange(3))
    def run(s):
        import time;t0=time.time();s.plots();t1=time.time()
        for b in s.H: s.house(b)
        t2=time.time();s.yards();s.streets();s.lawns();s.done();print(f'gardens {len(s.H)}: plots {t1-t0:.1f} s, gardens {t2-t1:.1f} s, yards and streets {time.time()-t2:.1f} s',flush=True)
    def done(s):
        for k,m in s.m.items(): m.flush(s.t[k])
