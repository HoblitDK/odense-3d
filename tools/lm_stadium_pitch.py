"""Every sports pitch, running track and playground in the map: surface, mowing stripes, lines of the right size, goals, nets, hoops, fences, play equipment.
Outlines, sport and surface from OpenStreetMap; line sizes from the rules of each sport; where a pitch is smaller than the rules the marking shrinks. Equipment without a tag is ESTIMATED."""
from lm_stadium_lib import *
from lm_stadium import AT,ST
import common
TRACK=(128,56,45);SAND=(236,216,174);LW=(238,240,236);STAD=67254572;ATH={1366805746,1366805747,1366805748,8678069}
_plan=None
def obb_(p):
    from buildings import obb
    return obb(p)
def capsule(r,a0=-41.6,a1=42.8,b=-.8):
    """athletics shape in the local frame: two straights of 84.39 m and two half circles of radius r"""
    return LineString([AT.p(a0,b),AT.p(a1,b)]).buffer(r,quad_segs=24)
def plan(osm):
    """list of dict(k,mat,p,o,fr,L,W,tint): one entry per surface polygon"""
    global _plan
    if _plan is not None: return _plan
    P=[];ways=[(LineString(o['g']),num(o['t'].get('width')) or {'footway':2.2,'path':1.8,'cycleway':2.6}.get(o['t']['highway'],5)) for o in osm if 'g' in o and o['t'].get('highway') and o['t'].get('area')!='yes' and not num(o['t'].get('layer'),0)<0];wt=STRtree([l for l,_ in ways])
    def add(k,mat,p,o=None,**q):
        i=wt.query(p,predicate='intersects')
        if len(i) and k!='way': p=p.difference(unary_union([ways[j][0].buffer(ways[j][1]/2+.15) for j in i]))
        for g in polys(p):
            if g.area>4: P.append(dict(k=k,mat=mat,p=g,o=o,**q))
    for o in osm:
        t=o['t'];le=t.get('leisure')
        if le not in('pitch','track') or o['id'] in ATH: continue
        sp=t.get('sport') or 'soccer';sf=t.get('surface')
        if 'p' in o or sf=='water' or sp in('disc_golf',): continue
        if le=='track':
            p=poly_of(o);l=LineString(o['g']) if 'g' in o else None
            if l is None: continue
            mat={'asphalt':'asphalt','sand':'gravel','compacted':'gravel','stepping_stones':'slab'}.get(sf,'gravel')
            if p is not None and p.area/(l.length/2)<3.6: add('way',mat,p,o)
            else: add('way',mat,l.buffer(1.15),o)
            continue
        p=poly_of(o)
        if p is None or p.area<20 or not FULL.intersects(p): continue
        q=obb_(max(polys(p),key=lambda g:g.area))
        if not q: continue
        c,u,v,L,W,f=q;s0=sp.split(';')[0];mat='grass';tint=None
        if sf=='asphalt': mat='asphalt'
        elif sf=='concrete' or s0=='skateboard': mat='concrete'
        elif sf in('tartan','rubber') or s0=='tennis': mat='rubber'
        elif sf in('sand','fine_gravel','gravel') or s0 in('boules','beachvolleyball'): mat='gravel'
        elif s0=='padel': mat='rubber'
        elif s0=='basketball' and sf is None: mat='asphalt'
        add(s0,mat,p,o,fr=Fr(c,u,v),L=L,W=W,turf=sf=='artificial_turf',multi=';' in sp or sp=='multi')
    # athletics ground: runways and pits first, then the track, then the infield
    R=lambda a0,a1,b0,b1:AT.rect(a0,a1,b0,b1)
    for a0,a1 in((-33.4,-24.2),(35.6,45.4)): add('pit','gravel',R(a0,a1,-36.6,-33.0))
    add('run','rubber',R(-24.2,35.6,-35.5,-34.1));add('run','rubber',R(54.5,79.2,-3,1));add('run','rubber',AT.poly((-76.6,10.3),(-53.4,9.2),(-53.4,4.7),(-77.2,6.7)))
    for sg in(1,-1): add('run','rubber',LineString([AT.p(.6+sg*50,18 if sg>0 else -18),AT.p(.6+sg*50,17.9 if sg>0 else -17.9)]).buffer(11).intersection(capsule(36.2))) # high jump and pole vault areas, ESTIMATED
    add('atrack','rubber',unary_union([capsule(46.36),R(-61.6,71.9,-47.16,-37.2)]).difference(capsule(36.4)));add('infield','grass',capsule(36.4),fr=AT,L=170,W=73)
    add('apron','asphalt',unary_union([ST.rect(-59.6,59,-39.8,40.2),ST.rect(-80,-60,44,51.5),ST.rect(-80,-59,-51,-39),ST.rect(58,77,-51,-39),ST.rect(-60,-54,40,62),ST.rect(49.5,76,40,63)]).difference(ST.rect(-56.3,56.3,-37.4,37.2)));add('verge','grass',ST.rect(-56.3,56.3,-37.4,37.2).difference(unary_union([d['p'].buffer(.01) for d in P if d['o'] and d['o']['id']==STAD])),fr=ST,L=112.6,W=74.6)
    add('court','slab',unary_union([ST.rect(-48,36,-78,-73.5),ST.rect(50,80,-60,-44)]))
    P.sort(key=lambda d:{'pit':0,'run':1,'atrack':2,'infield':3,'apron':8,'verge':9}.get(d['k'],4 if d['k']!='way' else 7));_plan=P;return P
def surf(osm): return [(d['mat'],d['p']) for d in plan(osm)]
def terrain():
    """pitches are graded: put each one (or a group of touching ones) on a plane that fits the survey, with a soft edge"""
    P=[d for d in plan(load_osm()) if d['k'] not in('way','apron','pit','run')];H=common._H
    for g in polys(unary_union([d['p'].buffer(1.6,join_style='mitre') for d in P])):
        g=g.buffer(-1.2);a,b,c,e=g.bounds;i0,i1,j0,j1=int(a-GX)-7,int(c-GX)+8,int(b-GN)-7,int(e-GN)+8
        if i0<0 or j0<0 or i1>=H.shape[1] or j1>=H.shape[0]: continue
        I,J=np.meshgrid(np.arange(i0,i1),np.arange(j0,j1));x,n=I+GX-g.centroid.x,J+GN-g.centroid.y;D=shapely.distance(g,shapely.points(I+GX,J+GN));Z=H[j0:j1,i0:i1].astype(float);m=D<=0
        if m.sum()<9: continue
        K=np.linalg.lstsq(np.c_[x[m],n[m],np.ones(m.sum())],Z[m],rcond=None)[0];F=K[0]*x+K[1]*n+K[2]
        if np.abs(F-Z)[m].max()>1.6: continue   # a real slope or bank: leave it
        w=np.clip(1-(D-1.2)/5,0,1);w=w*w*(3-2*w);H[j0:j1,i0:i1]=(Z*(1-w)+F*w).astype(np.float32)
# ---------- drawing ----------
class Draw:
    def __init__(s,P,near,far): s.P,s.near,s.far=P,near,far;s.void=Mesh();from surfaces import tkey;s.tk=tkey;s.nl=s.ns=0
    def T(s,p): return s.near.get(s.tk(p),s.void)
    def h(s,p,o=.1): return float(s.P.g.h(p[0],p[1],True)[0])+o
    def clear(s,g,r=1.15):
        """nothing solid on a path, in a house or outside the map"""
        P=s.P;return inside(g.centroid.x,g.centroid.y,3) and not any(P.wl[i].distance(g)<r for i in P.wt.query(g.buffer(r))) and not len(P.bt.query(g,predicate='intersects'))
    def solid(s,g): s.P.solid.append(g);s.ns+=1
    def line(s,pts,w=.12,col=LW,clip=None,close=False):
        pts=np.asarray(pts,float)
        if close: pts=np.r_[pts,pts[:1]]
        Q={};
        for a,b in zip(pts,pts[1:]):
            L=np.linalg.norm(b-a)
            if L<.01: continue
            d=(b-a)/L;n=np.array([-d[1],d[0]])*w/2;k=max(1,math.ceil(L/4))
            for i in range(k):
                p,q=a+(b-a)*i/k,a+(b-a)*(i+1)/k
                if clip is not None and not clip.contains(Point((p+q)/2)): continue
                Q.setdefault(s.tk((p+q)/2),[]).append([p-n,q-n,q+n,p+n])
        for k,q in Q.items():
            if k in s.near: q=np.array(q);z=s.P.g.h(q[...,0].ravel(),q[...,1].ravel(),True)+.117;quads(s.near[k],'paint',np.c_[q.reshape(-1,2),z].reshape(-1,4,3),col);s.nl+=len(q)
    def fill(s,mat,p,lift,col,cs=8):
        """polygon draped on the ground. col: one colour or function(x,n) -> colours"""
        from surfaces import cells
        for k,c in cells(p,TILE):
            if k not in s.near: continue
            for _,r in cells(c,cs):
                for q in polys(r):
                    if q.area<.01: continue
                    v,f=tri(q);s.near[k].add(mat,np.c_[v,s.P.g.h(v[:,0],v[:,1],True)+lift],f,v,col,(0,0,1))
    def repaint(s,d,cols,width,F,to=None):
        """replace the plain ground of a pitch by mowing stripes across its length"""
        p=d['p'];B=p.buffer(.06);shapely.prepare(B);mt={'asphalt':'asphalt2'}.get(d['mat'],d['mat']);a,b,c,e=B.bounds;hit=0
        for k in {(i,j) for i in range(s.tk((a,b))[0],s.tk((c,e))[0]+1) for j in range(s.tk((a,b))[1],s.tk((c,e))[1]+1)}&set(s.near):
            M=s.near[k].m;o=[]
            for ch in M.get(mt,[]):
                V=ch[0]
                if V[:,0].min()>=a and V[:,0].max()<=c and V[:,1].min()>=b and V[:,1].max()<=e and shapely.contains_xy(B,V[:,0],V[:,1]).all(): hit+=1;continue
                o.append(ch)
            if o: M[mt]=o
            else: M.pop(mt,None)
        if not hit: return
        q=F.loc(shapely.get_coordinates(p));l0,l1=q[:,0].min(),q[:,0].max();w=max(1,round((l1-l0)/width))
        vis=unary_union([x[2] for x in s.P.g.out if x[0]==mt and x[2].intersects(p.buffer(-.05)) and x[2].difference(p.buffer(.05)).area<.5])
        for i in range(w):
            r=F.rect(l0+(l1-l0)*i/w-.001,l0+(l1-l0)*(i+1)/w,-200,200);s.fill(to or mt,vis.intersection(r),.1,cols[i%len(cols)])
    def bar(s,a,b,w=.06,col=(236,238,238),mat='metal'): beam(s.T(a),mat,a,b,w,col)
def arc(F,a,b,r,t0,t1,n=None):
    n=n or max(6,int(abs(t1-t0)*r/.55)+1);return [F.p(a+r*math.cos(t),b+r*math.sin(t)) for t in np.linspace(t0,t1,n)]
def goal(D,F,a,sg,w,h,dp=1.9,net=(232,236,236),b=0,col=(244,245,244)):
    """goal with its line on a, opening towards the middle; sg: side of the pitch"""
    foot=F.poly((a-sg*.1,b-w/2-.1),(a+sg*dp,b-w/2-.1),(a+sg*dp,b+w/2+.1),(a-sg*.1,b+w/2+.1))
    if not D.clear(foot): return False
    M=D.T(F.p(a,b));z=D.h(F.p(a,b));X=lambda x,y,u:(*F.p(a+sg*x,b+y),z+u);r=.06 if w>4 else .04;top=dp*.42
    for y in(-w/2-r,w/2+r):
        tube(M,'metal',X(0,y,-.1),X(0,y,h+r),r,r,col);tube(M,'metal',X(0,y,h),X(top,y,h),.025,.025,col,5);tube(M,'metal',X(top,y,h),X(dp,y,.03),.025,.025,col,5);tube(M,'metal',X(0,y,.03),X(dp,y,.03),.025,.025,col,5)
    tube(M,'metal',X(0,-w/2-r,h+r),X(0,w/2+r,h+r),r,r,col);tube(M,'metal',X(dp,-w/2,.03),X(dp,w/2,.03),.025,.025,col,5)
    Q=[];st=.3 if w>4 else .22;e=.009
    for y in np.arange(-w/2+st/2,w/2,st): Q+=[[X(0,y-e,h),X(0,y+e,h),X(top,y+e,h),X(top,y-e,h)],[X(top,y-e,h),X(top,y+e,h),X(dp,y+e,.03),X(dp,y-e,.03)]]
    for k in np.arange(.15,1,.3/h): x=dp+(top-dp)*k;Q.append([X(x,-w/2,h*k-e),X(x,w/2,h*k-e),X(x,w/2,h*k+e),X(x,-w/2,h*k+e)])
    for x in np.arange(.2,top,st): Q.append([X(x-e,-w/2,h),X(x+e,-w/2,h),X(x+e,w/2,h),X(x-e,w/2,h)])
    for y in(-w/2,w/2):
        for k in np.arange(.15,1,.3/h): Q.append([X(0,y,h*k-e),X(dp+(top-dp)*k,y,h*k-e),X(dp+(top-dp)*k,y,h*k+e),X(0,y,h*k+e)])
        for x in np.arange(st,dp,st): zt=h if x<top else h*(dp-x)/(dp-top);Q.append([X(x-e,y,0),X(x+e,y,0),X(x+e,y,zt),X(x-e,y,zt)])
    quads(M,'fabric',Q,net);D.solid(foot);return True
def soccer(D,d,F,L,W,lines=True):
    cl=d['p'].buffer(.25);ln=lambda p,**k:D.line([F.p(*q) for q in p],clip=cl,**k);a,b=L/2-.06,W/2-.06
    if L>=80: gw,gh,pa,pb,ga,gb,r,sp=7.32,2.44,16.5,20.16,5.5,9.16,9.15,11
    elif L>=46: k=W/52;gw,gh,pa,pb,ga,gb,r,sp=5,2,10*min(1,k),13*min(1,k),4.5,6.5,6,8
    elif L>=24: gw,gh,pa,pb,ga,gb,r,sp=3 if L<36 else 5,2,6,min(7,W*.4),0,0,min(3,W*.2),0
    else: gw,gh,pa,pb,ga,gb,r,sp=min(3,W*.4),1.6 if L<15 else 2,0,0,0,0,0,0
    if lines and L>=14:
        ln([(-a,-b),(a,-b),(a,b),(-a,b)],close=True);ln([(0,-b),(0,b)])
        if r: D.line(arc(F,0,0,r,0,2*math.pi),clip=cl);D.fill('paint',Point(F.p(0,0)).buffer(.16),.118,LW)
        for sg in(-1,1):
            if pa: ln([(sg*a,-pb),(sg*(a-pa),-pb),(sg*(a-pa),pb),(sg*a,pb)])
            if ga: ln([(sg*a,-gb),(sg*(a-ga),-gb),(sg*(a-ga),gb),(sg*a,gb)])
            if sp: D.fill('paint',Point(F.p(sg*(a-sp),0)).buffer(.14),.118,LW)
            if L>=80: t=math.acos(5.5/9.15);m=math.pi if sg>0 else 0;D.line(arc(F,sg*(a-11),0,9.15,m-t,m+t),clip=cl)
            if L>=46:
                for sb in(-1,1):
                    c=math.atan2(-sb,-sg);D.line(arc(F,sg*a,sb*b,1,c-math.pi/4,c+math.pi/4,6),clip=cl)
                    if L>=100: # corner flags, thin enough to ride past
                        p=F.p(sg*a,sb*b);z=D.h(p);M=D.T(p);tube(M,'metal',(*p,z),(*p,z+1.5),.016,.016,(240,220,70),5);M.quad('fabric',(*p,z+1.15),(*(p-F.u*sg*.38),z+1.15),(*(p-F.u*sg*.38),z+1.48),(*p,z+1.48),(196,40,44))
    dp=2. if gw>6 else 1.5 if gw>4 else 1.0;o=a if L>=24 else a-dp-.3
    for sg in(-1,1): goal(D,F,sg*o,sg,gw,gh,dp)
def basketball(D,d,F,L,W):
    cl=d['p'].buffer(.25);a,b=min(14,L/2-.35),min(7.5,W/2-.3);ln=lambda p,**k:D.line([F.p(*q) for q in p],w=.08,clip=cl,**k);ln([(-a,-b),(a,-b),(a,b),(-a,b)],close=True);ln([(0,-b),(0,b)]);r=min(1.8,b*.3);D.line(arc(F,0,0,r,0,2*math.pi),.08,clip=cl)
    for sg in(-1,1):
        m=math.pi if sg>0 else 0;y=min(2.45,b*.4);k=min(5.8,a*.6);ln([(sg*a,-y),(sg*(a-k),-y),(sg*(a-k),y),(sg*a,y)]);D.line(arc(F,sg*(a-k),0,min(1.8,y*.74),m-math.pi/2,m+math.pi/2),.08,clip=cl);R_=min(6.75,b-.5,a-1.8)
        x0=a-1.575;q=arc(F,sg*x0,0,R_,m-math.pi/2,m+math.pi/2);y=R_*sg;D.line([F.p(sg*a,y)]+q+[F.p(sg*a,-y)],.08,clip=cl)
        hoop(D,F,sg*(a+.25),sg)
def hoop(D,F,a,sg,b=0):
    p=F.p(a,b);foot=Point(p).buffer(.22)
    if not D.clear(foot): return
    M=D.T(p);z=D.h(p);X=lambda x,y,u:(*F.p(a-sg*x,b+y),z+u);C=(84,90,96);tube(M,'metal',X(0,0,-.1),X(0,0,3.3),.09,.08,C);beam(M,'metal',X(0,0,3.2),X(1.0,0,3.35),.1,C);beam(M,'metal',X(0,0,2.4),X(1.0,0,3.05),.07,C)
    bx(M,'frame',F.p(a-sg*1.05,b),F.v,F.u,1.8,.05,z+2.9,z+3.95,(236,238,238),True)
    for w,h0,h1 in((1.8,0,1.05),(.6,.15,.6)):
        for y0,y1,u0,u1 in((-w/2,w/2,h0,h0+.05),(-w/2,w/2,h1-.05,h1),(-w/2,-w/2+.05,h0,h1),(w/2-.05,w/2,h0,h1)): oq(M,'frame',[X(1.08,y0,2.9+u0),X(1.08,y1,2.9+u0),X(1.08,y1,2.9+u1),X(1.08,y0,2.9+u1)],(*(-F.u*sg),0),(200,60,44))
    c=1.08+.37;R=[X(c+.225*math.cos(t),.225*math.sin(t),3.05) for t in np.linspace(0,2*math.pi,13)];[beam(M,'metal',q,r,.02,(214,92,40)) for q,r in zip(R,R[1:])];Q=[]
    for t in np.linspace(0,2*math.pi,13)[:-1]:
        for s_ in(.35,-.35): q=lambda r,k,u,e:X(c+r*math.cos(t+k+e),r*math.sin(t+k+e),u);Q.append([q(.225,0,3.05,-.03),q(.225,0,3.05,.03),q(.13,s_*1.5,2.62,.04),q(.13,s_*1.5,2.62,-.04)])
    quads(M,'fabric',Q,(238,238,236));D.solid(foot)
def net(D,F,a,w,h,col=(40,44,48),band=LW,lo=0.,post=True,sag=0.):
    """net across the court at a, from -w/2 to w/2"""
    foot=LineString([F.p(a,-w/2),F.p(a,w/2)]).buffer(.1)
    if not D.clear(foot): return
    M=D.T(F.p(a,0));z=D.h(F.p(a,0));X=lambda y,u:(*F.p(a,y),z+u);Q=[];e=.008;H=lambda y:h-sag*(1-abs(2*y/w))
    for y in np.arange(-w/2+.1,w/2,.2): Q.append([X(y-e,lo),X(y+e,lo),X(y+e,H(y)),X(y-e,H(y))])
    for u in np.arange(lo+.05,h-.05,.16): Q+=[[X(-w/2,u-e),X(0,u-e),X(0,u+e),X(-w/2,u+e)],[X(0,u-e),X(w/2,u-e),X(w/2,u+e),X(0,u+e)]]
    quads(M,'fabric',Q,col);quads(M,'fabric',[[X(-w/2,h-.07),X(0,H(0)-.07),X(0,H(0)),X(-w/2,h)],[X(0,H(0)-.07),X(w/2,h-.07),X(w/2,h),X(0,H(0))]],band)
    if post: [tube(M,'metal',X(y,-.1),X(y,h+.05),.05,.05,(70,84,78)) for y in(-w/2,w/2)]
    D.solid(foot)
def tennis(D,d,F,L,W):
    cl=d['p'].buffer(.25);n=max(1,round(W/17.5))
    for i in range(n):
        G=Fr(F.p(0,(i-(n-1)/2)*W/n),F.u,F.v);ln=lambda p,w=.06,**k:D.line([G.p(*q) for q in p],w=w,clip=cl,**k);a,b=11.885,5.485;ln([(-a,-b),(a,-b),(a,b),(-a,b)],.1,close=True)
        for y in(-4.115,4.115): ln([(-a,y),(a,y)])
        for x in(-6.4,6.4): ln([(x,-4.115),(x,4.115)])
        ln([(-6.4,0),(6.4,0)]);ln([(-a,0),(-a+.15,0)]);ln([(a,0),(a-.15,0)]);net(D,G,0,12.8,1.07,sag=.155)
    for sg in(-1,1): fence(D,LineString([F.p(sg*(L/2-.1),-W/2),F.p(sg*(L/2-.1),W/2)]),3.0) # back stops behind the base lines, ESTIMATED
def padel(D,d,F,L,W):
    a,b=min(10,L/2-.2),min(5,W/2-.2);rect=F.rect(-a,a,-b,b);D.fill('granite',rect,.108,(44,98,168));ln=lambda p:D.line([F.p(*q) for q in p],w=.05);ln([(-6.95,-b),(-6.95,b)]);ln([(6.95,-b),(6.95,b)]);ln([(-6.95,0),(6.95,0)]);net(D,F,0,2*b,.92,sag=.04)
    for sg in(-1,1): wall_glass(D,F,(sg*a,-b),(sg*a,b),3,4);[wall_glass(D,F,(sg*a,y),(sg*(a-4),y),3,3) for y in(-b,b)]
    for y in(-b,b):
        for x in((-a+4,-1),(1,a-4)): fence(D,LineString([F.p(x[0],y),F.p(x[1],y)]),3.0,(40,46,52))
def wall_glass(D,F,p,q,h,hh):
    p,q=F.p(*p),F.p(*q);g=LineString([p,q])
    if not D.clear(g.buffer(.1)): return
    L=np.linalg.norm(q-p);d=(q-p)/L;n=np.array([-d[1],d[0]]);M=D.T((p+q)/2);z=D.h((p+q)/2);k=max(1,round(L/2));M.quad('railglass',(*p,z),(*q,z),(*q,z+h),(*p,z+h),(190,214,220))
    for i in range(k+1): bx(M,'metal',p+d*L*i/k,d,n,.07,.07,z-.1,z+hh,(40,46,52))
    for u in(h,hh): beam(M,'metal',(*p,z+u),(*q,z+u),.06,(40,46,52))
    D.solid(g.buffer(.12))
def beach(D,d,F,L,W):
    n=max(1,int(W//11));bc=(40,84,170)
    for i in range(n):
        G=Fr(F.p(0,(i-(n-1)/2)*W/n),F.u,F.v);D.line([G.p(*q) for q in((-8,-4),(8,-4),(8,4),(-8,4))],.07,bc,close=True);net(D,G,0,9.4,2.43,(50,54,58),(236,214,70),1.43)
def amfoot(D,d,F,L,W):
    yd=.9144;k=min(1,(L-.4)/(120*yd),(W-.4)/48.8);cl=d['p'].buffer(.3);Y=yd*k;b=24.4*k;e=60*Y;ln=lambda p,w=.1,**q:D.line([F.p(*c) for c in p],w=w,clip=cl,**q);ln([(-e,-b),(e,-b),(e,b),(-e,b)],.2,close=True)
    for y in range(-50,51,5): ln([(y*Y,-b),(y*Y,b)],.2 if abs(y)==50 else .1)
    for y in range(-49,50):
        if y%5: [ln([(y*Y,c-.3),(y*Y,c+.3)]) for c in(-b+.5,-6.1*k,6.1*k,b-.5)]
    for y in range(-40,41,10):
        for sg in(-1,1): ground_text(D,str(50-abs(y)),F,y*Y,sg*(b-7),1.8,F.u*-sg,F.v*-sg)
    for sg in(-1,1):
        ground_text(D,'ODENSE',F,sg*55*Y,0,3.4,F.v*sg,F.u*-sg);p=F.p(sg*(e+.9),0);foot=Point(p).buffer(.25)
        if D.clear(foot):
            M=D.T(p);z=D.h(p);X=lambda x,y,u:(*F.p(sg*(e+.9-x),y),z+u);C=(238,206,60);tube(M,'metal',X(0,0,-.1),X(0,0,2.2),.13,.13,C);tube(M,'metal',X(0,0,2.1),X(.9,0,3.05),.1,.1,C);tube(M,'metal',X(.9,-2.82,3.05),X(.9,2.82,3.05),.07,.07,C)
            for y in(-2.82,2.82): tube(M,'metal',X(.9,y,3.05),X(.9,y,9.1),.05,.05,C)
            D.solid(foot)
def ground_text(D,t,F,a,b,h,x,y):
    """letters painted on the ground; x reading direction, y up direction of the letters"""
    G,w=glyphs(t);c=F.p(a,b);x,y=(x,y) if x[0]*y[1]-x[1]*y[0]>0 else (-x,y)
    for g in G: v,f=tri(g);q=c+v[:,:1]*h*x+(v[:,1:]-.5)*h*y;D.T(c).add('paint',np.c_[q,D.P.g.h(q[:,0],q[:,1],True)+.117],f,v,LW)
def skate(D,d,F,L,W):
    """quarter pipes at the ends, boxes, a rail and a flat-topped ramp between them"""
    R=np.random.default_rng(d['o']['id']%9973);C=(178,178,174);ins=d['p'].buffer(-.4)
    def ramp(a,b,sg,w,h,l):
        g=F.poly((a,b-w/2),(a+sg*(l+.9),b-w/2),(a+sg*(l+.9),b+w/2),(a,b+w/2))
        if not ins.buffer(.5).contains(g) or not D.clear(g): return
        M=D.T(F.p(a,b));z=D.h(F.p(a,b))-.02;t=np.linspace(0,1,8);pr=[(l*math.sin(k*math.pi/2*.92)/math.sin(math.pi/2*.92),h*(1-math.cos(k*math.pi/2*.92))/(1-math.cos(math.pi/2*.92))) for k in t]+[(l+.9,h)];X=np.array([[(*F.p(a+sg*x,b+y),z+u) for y in(-w/2,w/2)] for x,u in pr]);grid(M,'concrete',X,C)
        for y in(-w/2,w/2): v,f=tri(Polygon([(x,u) for x,u in pr]+[(l+.9,-.1),(0,-.1)]));oqf(M,'concrete',np.array([(*F.p(a+sg*q[0],b+y),z+q[1]) for q in v]),f,(*(F.v*y),0),(160,160,156))
        oq(M,'concrete',[(*F.p(a+sg*(l+.9),b+y),z+u) for y,u in((-w/2,-.1),(w/2,-.1),(w/2,h),(-w/2,h))],(*(F.u*sg),0),(160,160,156));p,q=F.p(a+sg*l,b-w/2),F.p(a+sg*l,b+w/2);beam(M,'steel',(*p,z+h),(*q,z+h),.07,(190,192,194));D.solid(g)
    w=min(W-1.2,7);h=1.5 if L>18 else .9
    for sg in(-1,1): ramp(sg*(L/2-3.2 if L>12 else L/2-2.3),0,sg,w,h,1.9 if h>1 else 1.1)
    for a in np.arange(-L/2+8,L/2-7.5,6.5):
        k=R.integers(0,3);b=R.uniform(-.2,.2)*W;l=R.uniform(2.2,3.4);g=F.rect(a-l/2,a+l/2,b-.6,b+.6)
        if not ins.contains(g) or not D.clear(g): continue
        M=D.T(F.p(a,b));z=D.h(F.p(a,b))
        if k==0: bx(M,'concrete',F.p(a,b),F.u,F.v,l,1.0,z-.1,z+.45,C);bx(M,'steel',F.p(a,b),F.u,F.v,l+.02,1.02,z+.4,z+.455,(176,178,180))
        elif k==1:
            beam(M,'steel',(*F.p(a-l/2,b),z+.45),(*F.p(a+l/2,b),z+.45),.06,(190,60,50));[bx(M,'steel',F.p(a+x,b),F.u,F.v,.06,.06,z-.1,z+.45,(190,60,50)) for x in(-l/2+.3,l/2-.3)]
        else:
            X=np.array([[(*F.p(a+x,b+y),z+u) for y in(-1,1)] for x,u in((-2.2,0),(-.7,.7),(.7,.7),(2.2,0))]);grid(M,'concrete',X,C)
            for y in(-1,1): v,f=tri(Polygon([(-2.2,0),(2.2,0),(.7,.7),(-.7,.7)]));oqf(M,'concrete',np.array([(*F.p(a+q[0],b+y),z+q[1]) for q in v]),f,(*(F.v*y),0),(160,160,156))
            g=F.rect(a-2.2,a+2.2,b-1,b+1)
        D.solid(g)
def oqf(M,mat,P,f,hint,col):
    n=np.cross(P[f[0][1]]-P[f[0][0]],P[f[0][2]]-P[f[0][0]]);M.add(mat,P,f if n@np.asarray(hint)>0 else f[:,::-1],P[:,:2],col)
def boules(D,d,F,L,W):
    c=np.array(shapely.geometry.polygon.orient(d['p'],1).exterior.coords) # timber edge, too low to stop anybody
    for a,b in zip(c,c[1:]):
        l=np.linalg.norm(b-a)
        for i in range(int(l/3)+1):
            p,q=a+(b-a)*i/(int(l/3)+1),a+(b-a)*(i+1)/(int(l/3)+1);z=D.h((p+q)/2);bx(D.T(p),'wood',(p+q)/2,(q-p)/np.linalg.norm(q-p),(-(q-p)[1],(q-p)[0])/np.linalg.norm(q-p),np.linalg.norm(q-p),.1,z-.1,z+.07,(150,118,84))
    for k in range(1,max(2,round(W/4))): y=-W/2+W*k/max(2,round(W/4));D.line([F.p(-L/2+.6,y),F.p(L/2-.6,y)],.04,(214,206,188),clip=d['p'])
def archery(D,d,F,L,W):
    for i in range(6):
        p=F.p(L/2-4,(i-2.5)*min(9,W/7));foot=Point(p).buffer(.7)
        if not D.clear(foot): continue
        M=D.T(p);z=D.h(p);n=-F.u;sd=np.array([-n[1],n[0]])
        for x in(-.55,.55): beam(M,'wood',(*(p+sd*x-n*.1),z),(*(p+sd*x*.5),z+1.9),.07,(150,112,74))
        beam(M,'wood',(*(p-n*.9),z),(*p,z+1.8),.07,(150,112,74));bx(M,'wood',p+n*.1,sd,n,1.25,.16,z+.65,z+1.9,(206,180,120),True)
        for k,(r,c) in enumerate(((.55,(240,240,238)),(.44,(36,38,42)),(.33,(60,130,200)),(.22,(204,54,48)),(.11,(240,204,60)))):
            t=np.linspace(0,2*math.pi,15)[:-1];P=np.array([(*(p+n*(.19+k*.004)+sd*r*math.cos(q)),z+1.28+r*math.sin(q)) for q in t]);oqf(M,'frame',P,np.array([(0,j,j+1) for j in range(1,13)]),(*n,0),c)
        D.solid(foot)
def ttable(D,p,al):
    u=np.array([math.cos(al),math.sin(al)]);F=Fr(p,u,(-u[1],u[0]));g=F.rect(-1.37,1.37,-.76,.76)
    if not D.clear(g): return
    M=D.T(p);z=D.h(p);bx(M,'concrete',p,F.u,F.v,2.74,1.52,z+.68,z+.76,(70,112,104),True)
    for a in(-.8,.8): bx(M,'concrete',F.p(a,0),F.u,F.v,.14,1.1,z-.1,z+.68,(170,170,166))
    for b in(-.75,0,.75): bx(M,'frame',F.p(0,b),F.u,F.v,2.74,.02,z+.76,z+.763,LW)
    bx(M,'steel',p,F.u,F.v,.02,1.6,z+.76,z+.915,(170,174,176));D.solid(g)
def fence(D,l,h,col=(60,92,70)):
    """wire-mesh fence with openings where a path comes through"""
    P=D.P;B=[P.wl[i].buffer(1.7) for i in P.wt.query(l.buffer(2))]
    if B: l=l.difference(unary_union(B))
    for g in([l] if l.geom_type=='LineString' else getattr(l,'geoms',[])):
        if g.length<1 or len(P.bt.query(g,predicate='intersects')): continue
        c=np.array(g.coords)
        for a,b in zip(c,c[1:]):
            n=max(1,math.ceil(np.linalg.norm(b-a)/12))
            for i in range(n):
                p,q=a+(b-a)*i/n,a+(b-a)*(i+1)/n
                if inside(*((p+q)/2),2): mesh_fence(D.T((p+q)/2),p,q,D.h(p,.05),D.h(q,.05),h,col)
        D.solid(g.buffer(.12))
def athletics_marks(D):
    F=AT
    for k in range(9): # eight lanes of 1.22 m
        r=36.5+1.22*k;D.line([F.p(x+r*math.cos(t),-.8+r*math.sin(t)) for x,t in [(42.8,q) for q in np.linspace(-math.pi/2,math.pi/2,36)]+[(-41.6,q) for q in np.linspace(math.pi/2,1.5*math.pi,36)]],.05,close=True);y=-.8-r;D.line([F.p(-61.5,y),F.p(-41.6,y)],.05);D.line([F.p(42.8,y),F.p(71.8,y)],.05)
    y0,y1=-.8-36.5,-.8-46.26
    for x,w in((-41.6,.1),(58.4,.07),(68.4,.07)): D.line([F.p(x,y0),F.p(x,y1)],w) # finish, 100 m and 110 m hurdles start
    for k in range(8): ground_text(D,str(k+1),F,-39.4,-.8-36.5-1.22*(k+.5),.62,F.v,-F.u) ;ground_text(D,str(k+1),F,57.2,-.8-36.5-1.22*(k+.5),.55,F.v,-F.u)
    for sg,o in((1,57.0),(-1,-55)): # sector lines of the javelin grounds
        a0=54 if sg>0 else -53;c=F.p(a0+sg*8,-1 if sg>0 else 6.9);e=-sg
        for w in(-1,1): t=(0 if e>0 else math.pi)+w*math.radians(14.5);D.line([c+(F.u*math.cos(t)+F.v*math.sin(t))*r for r in(8,34)],.05,clip=capsule(36))
    # landing mats, hammer cage, hurdles beside the track. ESTIMATED
    for a,b,sx,sy in((52,17,4,6),(-51,-17,5,6.5)):
        p=F.p(a,b);z=D.h(p);M=D.T(p);bx(M,'fabric',p,F.u,F.v,sx,sy,z,z+.75,(36,84,160));D.solid(F.rect(a-sx/2,a+sx/2,b-sy/2,b+sy/2))
        for y in(-2.1,2.1): q=F.p(a-math.copysign(sx/2+.35,a),b+y);tube(D.T(q),'metal',(*q,z),(*q,z+2.2),.03,.03,(236,238,238),5)
        q=[F.p(a-math.copysign(sx/2+.35,a),b+y) for y in(-2.1,2.1)];beam(M,'metal',(*q[0],z+1.7),(*q[1],z+1.7),.03,(236,90,50))
    c=(36,24);pts=[F.p(c[0]+4*math.cos(t),c[1]+4*math.sin(t)) for t in np.radians(np.arange(-130,131,37)) ]
    for p,q in zip(pts,pts[1:]): fence(D,LineString([p,q]),4.5,(90,96,100))
    D.fill('concrete',Point(F.p(*c)).buffer(1.07),.115,(200,198,192))
    for k in range(12):
        p=F.p(20+k*.55,-.8-36.5+2.6+.9);z=D.h(p);M=D.T(p)
        for y in(-.55,.55): q=p+F.v*y;bx(M,'metal',q,F.u,F.v,.04,.04,z,z+.95,(210,212,214));bx(M,'metal',q+F.u*.25,F.u,F.v,.6,.04,z,z+.04,(210,212,214))
        bx(M,'frame',p,F.v,F.u,1.2,.03,z+.88,z+.98,LW,True)
    D.solid(F.rect(19.5,27,-35.4,-33.1))
# ---------- playgrounds ----------
COLS=[(206,60,48),(44,104,178),(236,186,48),(64,140,76),(226,116,44)]
def swings(D,F,c):
    M=D.T(F.c);z=D.h(F.c);X=lambda a,b,u:(*F.p(a,b),z+u);W=(176,134,84)
    for a in(-2.1,2.1):
        for b in(-1.1,1.1): tube(M,'wood',X(a+math.copysign(.15,a),b,-.1),X(a,0,2.4),.06,.055,W,6)
    tube(M,'wood',X(-2.25,0,2.4),X(2.25,0,2.4),.06,.06,W,6)
    for a in(-.95,.95):
        for o in(-.22,.22): beam(M,'metal',X(a+o,0,2.36),X(a+o,.12*a,.5),.014,(120,124,128))
        bx(M,'metal',F.p(a,.12*a),F.u,F.v,.48,.2,z+.46,z+.5,(40,42,46),True)
def tower(D,F,c):
    """climbing tower with roof, slide, ladder and net"""
    M=D.T(F.c);z=D.h(F.c);X=lambda a,b,u:(*F.p(a,b),z+u);W=(184,142,92);Cc=COLS[c%5];C2=COLS[(c+2)%5]
    for a in(-.75,.75):
        for b in(-.75,.75): bx(M,'wood',F.p(a,b),F.u,F.v,.11,.11,z-.1,z+2.9,W)
    bx(M,'wood',F.c,F.u,F.v,1.6,1.6,z+1.35,z+1.43,(160,120,78),True)
    for b in(-.75,.75): bx(M,'frame',F.p(0,b),F.u,F.v,1.4,.04,z+1.5,z+2.1,C2,True)
    for sg in(-1,1): M.quad('fabric',X(-1,sg*1.0,2.75),X(1,sg*1.0,2.75),X(1,0,3.6),X(-1,0,3.6),Cc)
    P=[(.8,1.42),(1.2,1.25),(2.9,.42),(3.5,.3)]
    for (a0,u0),(a1,u1) in zip(P,P[1:]):
        oq(M,'steel',[X(a0,-.24,u0),X(a1,-.24,u1),X(a1,.24,u1),X(a0,.24,u0)],(0,0,1),(200,204,206))
        for b in(-.26,.26): M.quad('fabric',X(a0,b,u0-.05),X(a1,b,u1-.05),X(a1,b,u1+.2),X(a0,b,u0+.2),Cc)
    for b in(-.2,.2): bx(M,'metal',F.p(3.3,b),F.u,F.v,.05,.05,z-.1,z+.3,(150,154,156))
    for b in(-.3,.3): beam(M,'wood',X(-1.5,b,-.05),X(-.78,b,1.45),.07,W)
    for k in range(1,5): beam(M,'wood',X(-1.5+.72*k/5,-.3,1.5*k/5-.02),X(-1.5+.72*k/5,.3,1.5*k/5-.02),.05,W)
def pyramid(D,F,c):
    M=D.T(F.c);z=D.h(F.c);H=3.6;R=2.5;X=lambda t,k:(*F.p(R*(1-k)*math.cos(t),R*(1-k)*math.sin(t)),z+.25+(H-.25)*k);tube(M,'metal',(*F.c,z-.1),(*F.c,z+H+.1),.07,.06,(130,136,140));T=[math.pi/2*i+.4 for i in range(4)];C=COLS[c%5]
    for i in range(4):
        beam(M,'metal',X(T[i],0),X(T[i],1),.03,C)
        for k in np.arange(0,.95,.13): beam(M,'fabric',X(T[i],k),X(T[i]+math.pi/2,k),.022,C)
        for q in(.33,.66): a,b=np.array(X(T[i],0)),np.array(X(T[i]+math.pi/2,0));beam(M,'fabric',a+(b-a)*q,X(0,1),.018,C)
        bx(M,'concrete',np.array(X(T[i],0))[:2],F.u,F.v,.3,.3,z-.1,z+.2,(170,170,166))
def sandpit(D,F,c):
    M=D.T(F.c);z=D.h(F.c);W=(176,134,84);M.flat('gravel',F.rect(-1.6,1.6,-1.6,1.6),z+.1,(255,246,222))
    for a,b,sx,sy in((0,1.65,3.5,.22),(0,-1.65,3.5,.22),(1.65,0,.22,3.1),(-1.65,0,.22,3.1)): bx(M,'wood',F.p(a,b),F.u,F.v,sx,sy,z-.1,z+.3,W)
    for a,b in((.5,.3),(-.6,-.5)): bx(M,'frame',F.p(a,b),F.u,F.v,.22,.22,z+.1,z+.3,COLS[(c+int(a>0))%5])
HORSE=Polygon([(-.42,.42),(-.2,.4),(.2,.4),(.36,.44),(.34,.7),(.52,.86),(.5,.98),(.34,1.1),(.2,1.04),(.1,.74),(-.25,.74),(-.4,.92),(-.5,.84)])
def rockers(D,F,c):
    M=D.T(F.c)
    for k,a in enumerate((-1.1,1.1)):
        p=F.p(a,0);z=D.h(p);C=COLS[(c+k)%5];tube(M,'metal',(*p,z-.05),(*p,z+.42),.11,.11,(60,64,68));v,f=tri(HORSE);[oqf(M,'frame',np.array([(*(p+F.v*q[0]+F.u*e),z+q[1]) for q in v]),f,(*(F.u*e),0),C) for e in(-.035,.035)];h=np.array(HORSE.exterior.coords);quads(M,'fabric',[[(*(p+F.v*a_[0]-F.u*.035),z+a_[1]),(*(p+F.v*b_[0]-F.u*.035),z+b_[1]),(*(p+F.v*b_[0]+F.u*.035),z+b_[1]),(*(p+F.v*a_[0]+F.u*.035),z+a_[1])] for a_,b_ in zip(h,h[1:])],C);bx(M,'frame',p-F.v*.1,F.v,F.u,.32,.26,z+.72,z+.76,(60,64,68),True);beam(M,'metal',(*(p+F.v*.3-F.u*.22),z+.86),(*(p+F.v*.3+F.u*.22),z+.86),.03,(60,64,68))
def seesaw(D,F,c):
    M=D.T(F.c);z=D.h(F.c);X=lambda a,b,u:(*F.p(a,b),z+u);bx(M,'metal',F.c,F.u,F.v,.3,.3,z-.1,z+.5,(90,96,100));beam(M,'wood',X(-1.6,0,.3),X(1.6,0,.82),.12,COLS[c%5])
    for a,u in((-1.4,.33),(1.4,.79)): bx(M,'frame',F.p(a,0),F.u,F.v,.34,.3,z+u+.05,z+u+.1,(40,44,48),True);q=a-math.copysign(.35,a);beam(M,'metal',X(q,-.2,u+.35),X(q,.2,u+.35),.03,(180,184,186));beam(M,'metal',X(q,0,u),X(q,0,u+.35),.03,(180,184,186))
def logs(D,F,c):
    """balance beams between stumps"""
    M=D.T(F.c);P=[(-2,-.5),(-.6,.6),(.9,-.3),(2.1,.6)];z=D.h(F.c)
    for a,b in P: tube(M,'wood',(*F.p(a,b),z-.1),(*F.p(a,b),z+.42),.14,.14,(150,112,74));v=[(*(F.p(a,b)+.14*np.array([math.cos(t),math.sin(t)])),z+.42) for t in np.linspace(0,2*math.pi,9)[:-1]];M.add('wood',v,[(0,i,i+1) for i in range(1,7)],np.array(v)[:,:2],(206,170,120))
    for p,q in zip(P,P[1:]): beam(M,'wood',(*F.p(*p),z+.36),(*F.p(*q),z+.36),.14,(184,142,92))
KIT=[(tower,2.9,(-1.6,3.6,-1.1,1.1)),(swings,2.7,(-2.4,2.4,-1.3,1.3)),(sandpit,2.4,(-1.8,1.8,-1.8,1.8)),(pyramid,2.7,(-2.5,2.5,-2.5,2.5)),(rockers,1.6,(-1.4,1.4,-.5,.5)),(seesaw,1.9,(-1.7,1.7,-.4,.4)),(logs,2.4,(-2.3,2.3,-.8,.8))]
def playground(D,o,p):
    """as many different pieces as fit, kept clear of paths, trees, houses and each other. Selection ESTIMATED"""
    P=D.P;R=np.random.default_rng(o['id']%99991);c=p.centroid;used=[g for g in P.solid[D.s0:] if g.distance(p)<4];near=[D.pool[i] for i in D.st.query(p.buffer(4))];n=min(7,1+int(p.area/42));order=[0,1]+[int(k)+2 for k in R.permutation(5)];x0,y0,x1,y1=p.bounds;k=0
    for w in order:
        if k>=n: break
        f,r,(a0,a1,b0,b1)=KIT[w]
        for _ in range(26):
            q=(R.uniform(x0,x1),R.uniform(y0,y1));t=R.uniform(0,6.28);F=Fr(q,(math.cos(t),math.sin(t)),(-math.sin(t),math.cos(t)));g=F.rect(a0,a1,b0,b1)
            if not p.buffer(.5).contains(g) or not D.clear(g,1.3) or not P.free(q,.4) or any(g.distance(h)<1.1 for h in used+near): continue
            f(D,F,int(R.integers(0,5)));used.append(g);D.solid(g.buffer(-.1));k+=1;break
def extra(P,near,far):
    import time;t0=time.time();D=Draw(P,near,far);PL=plan(P.osm);eq=0;lamps=[];D.pp=[d['p'] for d in PL if d['k']!='way'];D.pt=STRtree(D.pp);gone=set()
    for k in('tree','bush'): # the general rules scatter garden trees and bushes: none on a pitch
        keep=[]
        for q in P.I.get(k,[]):
            if len(D.pt.query(Point(q[0],-q[2]),predicate='within')): gone.add((q[0],-q[2]))
            else: keep.append(q)
        if k in P.I: P.I[k]=keep
    if gone: P.solid[:]=[g for g in P.solid if g.area>1 or (round(g.centroid.x,2),round(g.centroid.y,2)) not in gone]
    light=STRtree([Point(o['p']) for o in P.osm if 'p' in o and o['t'].get('man_made')=='mast' and o['t'].get('tower:type')=='lighting'])
    for d in PL:
        p=d['p'];c=p.centroid
        if not AREA.intersects(p): continue
        k=d['k']
        if k in('infield','verge'): D.repaint(d,[(226,244,190),(194,222,158)] if k=='infield' else [(214,234,178)],6 if k=='infield' else 300,d['fr']);continue
        if k in('run','atrack'): D.repaint(d,[TRACK],900,AT,'granite');continue
        if k=='pit' or k=='beachvolleyball': D.repaint(d,[SAND],900,d.get('fr',AT),'granite')
        if k in('way','apron','pit','court'): continue
        F,L,W=d['fr'],d['L'],d['W'];o=d['o']
        if d['mat']=='grass': D.repaint(d,[(168,204,142),(160,196,136)] if d['turf'] else [(244,255,206),(176,208,142)] if L>46 else [(226,240,196),(212,230,182)],L/19 if L>90 else 5.5,F)
        if d['mat']=='rubber': D.repaint(d,[(150,76,58) if k=='tennis' else (62,104,92)],300,F,'granite')
        {'soccer':soccer,'basketball':basketball,'tennis':tennis,'padel':padel,'beachvolleyball':beach,'american_football':amfoot,'skateboard':skate,'boules':boules,'archery':archery}.get(k,lambda *a:None)(D,d,F,L,W)
        if d['multi']:
            if k=='multi': soccer(D,d,F,L,W)
            if k=='soccer': [hoop(D,F,sg*(L/2+.1),sg,2.4) for sg in(-1,1)]
        if o['t'].get('barrier')=='fence' or o['t'].get('fence_type'): fence(D,LineString(p.exterior.coords),num(o['t'].get('height')) or 4.0)
        if o['t'].get('lit') in('yes','automatic') and k in('soccer','tennis','basketball','padel') and o['id']!=STAD and L>26 and not len(light.query(p.buffer(26),predicate='intersects')): # lit, but no mast mapped: ESTIMATED
            for a in((-L*.3,L*.3) if L>60 else (0,)):
                for sg in(-1,1):
                    q=F.p(a,sg*(W/2+(2.2 if L>60 else .9)));Q_=Point(q)
                    if not any(Q_.distance(m)<7 for m in lamps) and not any(D.pp[i] is not p for i in D.pt.query(Q_.buffer(.4),predicate='intersects')): lamps.append(Q_);post(D,q,-F.v*sg,16 if L>60 else 9)
    for o in P.osm:
        t=o['t']
        if 'p' in o and inside(*o['p'],3):
            if t.get('sport')=='table_tennis': ttable(D,np.array(o['p']),P.near_ang(o['p'])[0])
            if t.get('man_made')=='mast' and t.get('tower:type')=='lighting' and num(t.get('height'),0)<25:
                q=Point(o['p']);f=min((d for d in PL if d['k'] not in('way','apron')),key=lambda d:d['p'].distance(q));v=np.array(f['p'].centroid.coords[0])-o['p'];F=f.get('fr');post(D,np.array(o['p']),F.v*np.sign(F.v@v) if F is not None else v,num(t.get('height')) or 16)
            if t.get('man_made')=='mast' and t.get('tower:type')=='lighting' and num(t.get('height'),0)>25: D.solid(Point(o['p']).buffer(.5))
        if t.get('sport')=='kajakpolo' and 'g' in o: # goals hang over the water
            c,u,v,L,W,_=obb_(poly_of(o));z=min((z for q,z in P.g.waterlv if q.intersects(Point(c))),default=None)
            for sg in(-1,1):
                if z is not None and inside(*c,3): q=c+u*sg*(L/2-1);M=D.T(q);[bx(M,'metal',q+v*y,u,v,.06,.06,z-.5,z+3.1,(238,206,60)) for y in(-.8,.8)];bx(M,'metal',q,v,u,1.6,.06,z+2,z+2.06,(238,206,60),True);bx(M,'metal',q,v,u,1.6,.06,z+3.0,z+3.06,(238,206,60),True);M.quad('fabric',(*(q-v*.75),z+2),(*(q+v*.75),z+2),(*(q+v*.75),z+3),(*(q-v*.75),z+3),(210,214,214))
    if AREA.intersects(capsule(40)): athletics_marks(D)
    D.s0=len(P.solid);tr=[Point(q[0],-q[2]).buffer(.5*q[4]) for q in P.I.get('tree',[])+P.I.get('bush',[])+P.I.get('bench',[])];D.pool=list(P.solid)+tr;D.st=STRtree(D.pool)
    for o in P.osm:
        if o['t'].get('leisure')!='playground': continue
        p=poly_of(o) if 'g' in o else Point(o['p']).buffer(7) if 'p' in o else None
        if p is None or p.area<25 or not AREA.intersects(p) or o['t'].get('covered')=='yes': continue
        playground(D,o,p);eq+=1
    print(f'sports: {len(PL)} surfaces, {D.nl} line pieces, {D.ns} solid things, {eq} playgrounds, {time.time()-t0:.1f} s')
def post(D,p,dr,h):
    foot=Point(p).buffer(.2)
    if not D.clear(foot,1.2): return
    dr=np.asarray(dr,float);dr=dr/np.linalg.norm(dr);sd=np.array([-dr[1],dr[0]]);M=D.T(p);z=D.h(p,0);tube(M,'metal',(*p,z-.3),(*p,z+h),.13,.07,(176,182,184),6);bx(M,'metal',p,sd,dr,2.2,.1,z+h-.1,z+h,(150,156,160),True)
    for x in(-.8,0,.8): bx(M,'metal',p+sd*x+dr*.25,sd,dr,.55,.5,z+h-.02,z+h+.14,(70,76,80),True);bx(M,'frame',p+sd*x+dr*.27,sd,dr,.47,.42,z+h-.05,z+h-.02,(244,244,236),True)
    D.solid(foot)
