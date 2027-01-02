"""Assistens Kirkegaard, parks, shores and allotment gardens. Paths, huts, water, mapped trees and benches come from the map.
ESTIMATED: every grave, hedge, avenue tree, flower bed, reed bank, boat, and everything inside an allotment plot. They are generated along the mapped paths and never on one. No stone carries a name."""
import math,zlib,random,numpy as np,shapely
from common import *
from meshio import Mesh,tri
from landmarks import bx,trim,beam,lancet
from shapely.ops import linemerge
CEM,WAR,NORSE,JEW,CHAPEL=38227500,791533420,987745256,1042526140,153272930
ALLOT={38230180,42747684,46670189,49130073,42747682}
PARKS={86127610:(0,5,7),24375668:(2,6,4),46669855:(26,6,3),110677491:(12,5,2),129543239:(18,4,0),681478283:(3,3,2),1066349909:(5,3,2),216964474:(10,0,0),216964476:(8,0,0)} # groups of trees, shrubberies, flower beds
BR=(178,122,102);TL=(166,104,82)
def unit(v): return np.asarray(v,float)/max(np.linalg.norm(v),1e-9)
def seed(*k): return zlib.crc32(repr(k).encode())
def way(s): return {o['id']:o for o in s if o['type']=='way'}
# ---------- chapel ----------
def chapel(s,b,M,hero):
    """1930s brick chapel: saddle-roof tower in the east, tall nave, low tiled aisles. Plan mapped, heights ESTIMATED from photos"""
    from lm_hospital import wq,edges,skelroof
    u=np.array([.989,.147]);v=np.array([-.147,.989]);G=b.zhi;z0=b.z-.6;o=np.array([-370.9,-952.7])
    def block(c,L,W,eave,rise,gables=True,mat='tile'):
        """saddle roof along u; c is the middle of the east end"""
        P=lambda x,y,z:(*(c-u*x+v*y),z);h=W/2;E=G+eave;t=.3
        for a,d,n,l in((P(0,-h,0),v,u,W),(P(L,h,0),-v,-u,W)):
            a=np.array(a[:2]);wq(M,'brick',a,d,n,0,l,z0,E,BR);M.add('brick',[(*a,E),(*(a+d*l),E),(*(a+d*l/2),E+rise)],[(0,1,2)],[(0,E),(l,E),(l/2,E+rise)],BR)
        for a,d,n in((P(L,-h,0),u,-v),(P(0,h,0),-u,v)): wq(M,'brick',np.array(a[:2]),d,n,0,L,z0,E,BR)
        k=rise/h;sl=math.hypot(h+t,(h+t)*k)
        for sg in(1,-1):
            q=[P(-.1,sg*(h+t),E-t*k+.05),P(L+.1,sg*(h+t),E-t*k+.05),P(L+.1,0,E+rise+.05),P(-.1,0,E+rise+.05)];uv=[(0,0),(L,0),(L,sl),(0,sl)];M.quad(mat,*(q if sg>0 else q[::-1]),TL,uv if sg>0 else uv[::-1]);M.quad('brick',*(q[::-1] if sg>0 else q),(120,80,64))
    block(o,9.5,12.4,18.6,6.6);block(o-u*9.5,31,13.6,10.4,6.8)
    ais=[Polygon([o-u*9.6+v*sg*6.7,o-u*40.6+v*sg*6.7,o-u*40.6+v*sg*10.2,o-u*9.6+v*sg*10.2]) for sg in(1,-1)]
    for sg,p in zip((1,-1),ais):
        for a,d,n,L in edges(p): wq(M,'brick',a,d,n,0,L,z0,G+3.1,BR)
        q=[(*(o-u*x+v*sg*y),z) for x,y,z in((9.5,10.5,G+3.),(40.8,10.5,G+3.),(40.8,6.7,G+5.),(9.5,6.7,G+5.))];uv=[(0,0),(31,0),(31,4.3),(0,4.3)];M.quad('tile',*(q if sg>0 else q[::-1]),TL,uv if sg>0 else uv[::-1])
    an=b.p.difference(unary_union(ais+[Polygon([o+u*2-v*9,o+u*2+v*6.9,o-u*45+v*10.3,o-u*45-v*12])]))
    for p in polys(an.buffer(-.4).buffer(.4,join_style='mitre')):
        if p.area<15: continue
        for a,d,n,L in edges(p): wq(M,'brick',a,d,n,0,L,z0,G+3.2,BR);hero and L>5 and [s.addwin(a+d*x+n*.02,G+1.1,n,.9,1.2,0,(240,238,230)) for x in np.arange(1.6,L-1,2.6)]
        skelroof(M,p,G+3.2,.7,'tile',TL,3.,hero)
    if not hero: return
    e=o+u*.02
    for i,(w,h) in enumerate([(3.6,4.9),(3.0,4.6),(2.4,4.3)]): lancet(M,e,v,u,0,G-.1,w,h,'brick',[(150,84,64),(190,110,84),(120,68,52)][i],.04+i*.05)
    s.addwin(e+u*.17,G,u,1.8,2.7,5,(110,76,52),3);bx(M,'granite',e+u*.9,v,u,4.4,1.8,G-.5,G+.06,(186,182,172))
    for x in(-1.3,0,1.3): lancet(M,e,v,u,x,G+16,.8,2.0,'metal',(38,34,32),.03)
    for sg in(1,-1):
        d,n=(u,-v) if sg<0 else (-u,v)
        for x in(-1.3,0,1.3): lancet(M,o-u*4.7+v*sg*6.2,d,n,x,G+16,.8,2.0,'metal',(38,34,32),.03)
        for i in range(9): s.addwin(o-u*(12.2+i*3.2)+v*sg*6.82,G+5.7,n,.75,3.8,8,(150,120,90),i);s.addwin(o-u*(12.2+i*3.2)+v*sg*10.23,G+1.5,n,.5,.7,0,(236,232,222),i)
    for i in range(12): a=i*math.pi/6;q=e+v*math.cos(a)*1.25;bx(M,'metal',q+u*.05,v,u,.12,.05,G+10.4+math.sin(a)*1.25-.14,G+10.4+math.sin(a)*1.25+.14,(206,176,96))
    beam(M,'metal',(*(e+u*.08),G+10.4),(*(e+u*.08+v*.3),G+11.3),.09,(206,176,96));beam(M,'metal',(*(e+u*.08),G+10.4),(*(e+u*.08+v*.6),G+10.2),.09,(206,176,96))
# ---------- allotment houses ----------
HUT=[(236,232,220),(226,222,206),(206,212,210),(176,192,176),(170,188,202),(172,76,60),(228,206,140),(240,240,236),(120,140,112),(214,196,166),(188,170,140),(238,236,228)];HROOF=[(96,94,94),(120,80,68),(76,78,82),(150,92,72),(112,110,104)]
def hut(s,b,M,hero):
    """painted timber house with a low roof and white windows; colours ESTIMATED"""
    r=random.Random(b.id);small=b.p.area<11;b.wm='wood';b.wc=r.choice(HUT);b.style='m70';b.rm='felt' if r.random()<.7 else 'tile';b.rc=r.choice(HROOF);b.L=1;b.fh=b.g=2.35 if not small else 2.;b.eave=2.45 if not small else 2.1;b.pitch=math.radians(r.choice([16,20,24,28]));b.rise=None
    b.rs='gabled' if not small and r.random()<.85 else 'flat' if small and r.random()<.5 else 'gabled';b.cfg=(2.5,1.0,1.1,.9,0,(246,246,242) if b.wc[0]<232 else r.choice([(92,112,120),(120,56,48),(246,246,242)]),.05);b.plain=True;b.minh=0
    if small: b.style='shed'
    s.one(b,M,hero)
def greenhouse(s,b,M,hero):
    from lm_hospital import edges,wq
    o=b.p.minimum_rotated_rectangle;E=sorted(edges(o),key=lambda e:-e[3]);a,d,n,L=E[0];W=E[-1][3];G=b.z;z=G+1.7;r=G+2.35;F=(216,220,220);m='railglass' if hero else 'glassroof';c=(196,220,214)
    for a1,d1,n1,l in edges(o): wq(M,m,a1,d1,n1,0,l,G+.1,z,c);wq(M,'concrete',a1,d1,n1,0,l,G-.3,G+.12,(170,168,160))
    for p0,dd,nn in((a,d,n),(a+d*L-n*W,-d,-n)): q=p0-nn*W/2;M.quad(m,(*p0,z),(*(p0+dd*L),z),(*(q+dd*L),r),(*q,r),c)
    if hero:
        for p0,nn in((a,n),(a-n*W,n)): bx(M,'metal',p0+d*L/2,d,n,L,.05,z-.03,z+.03,F)
        bx(M,'metal',a-n*W/2+d*L/2,d,n,L,.05,r-.02,r+.04,F)
        for i in range(max(2,int(L/.8))+1):
            x=i*L/max(2,int(L/.8));[bx(M,'metal',a+d*x-n*y,d,n,.04,.04,G,z,F) for y in(0,W)];[beam(M,'metal',(*(a+d*x-n*y),z),(*(a+d*x-n*W/2),r),.035,F) for y in(0,W)]
CUSTOM={CHAPEL:chapel}
def terrain():
    """called before anything is built: register the small houses inside the allotment gardens"""
    O=load_osm();W=way(O);A=unary_union([poly_of(W[i]) for i in ALLOT if i in W]);shapely.prepare(A)
    import landmarks
    for o in O:
        k=o['t'].get('building')
        if not k or o['type']!='way': continue
        if k in('greenhouse','allotment_house') or k in('yes','shed','house','cabin','hut'):
            p=poly_of(o)
            if p is not None and p.area<140 and A.contains(p.centroid): CUSTOM[o['id']]=greenhouse if k=='greenhouse' else hut
    landmarks.CUSTOM.update(CUSTOM)
def surf(osm):
    """gravel instead of asphalt on cemetery paths without a mapped surface, and round the chapel"""
    from surfaces import width
    W=way(osm);C=poly_of(W[CEM]) if CEM in W else None;R=[]
    if C is None: return R
    for o in osm:
        t=o['t']
        if 'g' in o and t.get('highway') in('footway','path') and not t.get('surface') and len(o['g'])>1 and LineString(o['g']).intersects(C): R.append(('gravel',LineString(o['g']).buffer(width(t)/2,cap_style='flat').intersection(C)))
    if CHAPEL in W: R.append(('slab',poly_of(W[CHAPEL]).buffer(2.2,join_style='mitre')))
    return R
# ---------- building blocks ----------
class Kit:
    def __init__(k,P,near,far):
        from surfaces import tkey
        k.P,k.near,k.far,k.tkey=P,near,far,tkey;k.wy=[w for w in P.g.ways if w['h'] not in('corridor','elevator')];k.wt=STRtree([w['l'] for w in k.wy]);k.n={}
    def paths(k,area,m=.35):
        """everything one can ride or walk on near area, with a margin of m"""
        L=[k.wy[i] for i in k.wt.query(area,predicate='intersects')];Q=[w['l'].buffer(w['w']/2+m) for w in L];Q+=[k.P.wl[i].buffer(1.35+m*.5) for i in k.P.wt.query(area,predicate='intersects')];return unary_union(Q) if Q else Polygon()
    def builds(k,area,m): return unary_union([k.P.B[i].buffer(m,join_style='mitre') for i in k.P.bt.query(area,predicate='intersects')])
    def z(k,p): return float(k.P.g.h(p[0],p[1])[0])+.1
    def M(k,p,far=False): return (k.far if far else k.near).get(k.tkey(p))
    def flat(k,mat,pts,col,lift=.03,far=False):
        """small surface following the ground"""
        M=k.M(pts[0],far)
        if M is None: return
        p=np.asarray(pts,float);h=k.P.g.h(p[:,0],p[:,1])+.1+lift;s=sum(p[i-1][0]*p[i][1]-p[i][0]*p[i-1][1] for i in range(len(p)));f=[(0,i,i+1) for i in range(1,len(p)-1)];M.add(mat,np.c_[p,h],f if s>0 else [q[::-1] for q in f],p,col)
    def hedge(k,l,w,h,col=(255,255,255),far=True,step=6.,mat='hedge',solid=True,lift=0.):
        """clipped hedge along a line, mitred corners, closed ends"""
        for l in([l] if l.geom_type=='LineString' else getattr(l,'geoms',[])):
            if l.geom_type!='LineString' or l.length<.35: continue
            c=np.array(shapely.segmentize(l,step).coords)[:,:2];c=c[np.r_[True,np.linalg.norm(np.diff(c,axis=0),axis=1)>.05]]
            if len(c)<2: continue
            d=np.diff(c,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);n=np.c_[-d[:,1],d[:,0]];v=np.r_[n[:1],n[:-1]+n[1:],n[-1:]];v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),.6);v=np.where((np.abs((v*np.r_[n,n[-1:]]).sum(1))>.3)[:,None],v/np.maximum(np.abs((v*np.r_[n,n[-1:]]).sum(1)),.5)[:,None],v);A,B=c-v*w/2,c+v*w/2;z=k.P.g.h(c[:,0],c[:,1],True)+.1+lift;closed=np.linalg.norm(c[0]-c[-1])<.01
            for i in range(len(c)-1):
                M=k.M((c[i]+c[i+1])/2,far)
                if M is None: continue
                a,b,e,f=A[i],A[i+1],B[i+1],B[i];y,q=z[i],z[i+1];M.quad(mat,(*a,y-.15),(*b,q-.15),(*b,q+h),(*a,y+h),col);M.quad(mat,(*e,q-.15),(*f,y-.15),(*f,y+h),(*e,q+h),col);M.quad(mat,(*a,y+h),(*b,q+h),(*e,q+h),(*f,y+h),tuple(min(255,x*1.08) for x in col))
                if i==0 and not closed: M.quad(mat,(*f,y-.15),(*a,y-.15),(*a,y+h),(*f,y+h),col)
                if i==len(c)-2 and not closed: M.quad(mat,(*b,q-.15),(*e,q-.15),(*e,q+h),(*b,q+h),col)
            if solid: k.P.solid.append(l.buffer(max(w/2,.1),cap_style='flat'))
    def tuft(k,M,c,r,h,z,col,mat='hedge',n=5,a=0.):
        """small clipped ball, cone or flower clump: a low pyramid with a waist"""
        t=np.linspace(0,2*math.pi,n+1)[:-1]+a;B=[(c[0]+math.cos(x)*r*.8,c[1]+math.sin(x)*r*.8,z-.05) for x in t];W=[(c[0]+math.cos(x)*r,c[1]+math.sin(x)*r,z+h*.55) for x in t];V=B+W+[(c[0],c[1],z+h)];F=[]
        for i in range(n): j=(i+1)%n;F+=[(i,j,n+j),(i,n+j,n+i),(n+i,n+j,2*n)]
        C=np.array([(74,104,52)]*n+[col if i%2 else (96,124,62) for i in range(n)]+[col],float) if mat=='fabric' else col
        M.add(mat,V,F,[(x*1.5,y*1.5+q) for x,y,q in V],C)
def stone(M,c,d,z,kind,w,h,t,col,R):
    """gravestone standing at c, d along its face. 0 slab, 1 arched, 2 lying, 3 boulder, 4 cross, 5 pillar"""
    n=np.array([d[1],-d[0]]);P=lambda x,y,q:(*(c+d*x+n*y),z+q)
    if kind==2: h0,h1=.1,.28;V=[P(-w/2,.25,0),P(w/2,.25,0),P(w/2,.25,h0),P(-w/2,.25,h0),P(-w/2,-.25,0),P(w/2,-.25,0),P(w/2,-.25,h1),P(-w/2,-.25,h1)];M.add('concrete',V,[(0,1,2),(0,2,3),(3,2,6),(3,6,7),(1,5,6),(1,6,2),(4,0,3),(4,3,7),(5,4,7),(5,7,6)],[(v[0]+v[1],v[2]) for v in V],col);return
    if kind==3: # five-sided rough stone
        a=R.uniform(0,6);T=[a+i*1.2566+R.uniform(-.25,.25) for i in range(5)];B=[P(math.cos(q)*w*.5,math.sin(q)*w*.36,-.1) for q in T];U=[P(math.cos(q)*w*R.uniform(.26,.4),math.sin(q)*w*.24,h*R.uniform(.72,.95)) for q in T];V=B+U+[P(0,0,h)];F=[]
        for i in range(5): j=(i+1)%5;F+=[(i,5+j,j),(i,5+i,5+j),(5+i,10,5+j)]
        M.add('concrete',V,F,[(v[0]+v[1],v[2]) for v in V],col);return
    if kind==4: bx(M,'concrete',c,d,n,w*.34,t,z-.1,z+h,col);bx(M,'concrete',c,d,n,w,t*.98,z+h*.55,z+h*.82,col,True);return
    if kind==5: bx(M,'concrete',c,d,n,w*.9,w*.9,z-.1,z+.25,col);bx(M,'concrete',c,d,n,w*.6,w*.6,z+.25,z+h*1.35,col);return
    if kind==1:
        X=[(-w/2,-.1),(w/2,-.1),(w/2,h*.78),(w*.24,h),(-w*.24,h),(-w/2,h*.78)];F=[(0,1,2),(0,2,5),(5,2,3),(5,3,4)];k=len(X);V=[P(x,t/2,y) for x,y in X]+[P(x,-t/2,y) for x,y in X];M.add('concrete',V[:k],F,X,col);M.add('concrete',V[k:],[f[::-1] for f in F],X,col)
        for i in range(1,k): j=(i+1)%k;M.quad('concrete',V[i+k],V[j+k],V[j],V[i],col) if 0 else M.quad('concrete',V[i],V[i+k],V[j+k],V[j],col)
        return
    bx(M,'concrete',c,d,n,w,t,z-.1,z+h,col)
STONE=[(92,92,94),(60,60,64),(150,146,140),(196,190,180),(170,132,118),(120,112,104),(214,210,202),(140,140,144),(104,84,78)];FLOWER=[(178,62,70),(204,172,82),(216,214,204),(146,84,138),(196,116,66),(104,88,160),(206,142,156)]
BUDGET=21000
# ---------- cemetery ----------
def cemetery(k,C,W):
    P=k.P;R=random.Random(11);wb=k.paths(C,.45);bl=k.builds(C,2.4);sub=[poly_of(W[i]) for i in(WAR,NORSE) if i in W];drive=unary_union([w['l'].buffer(w['w']/2+3) for w in k.wy if w['h'] in('service','unclassified') and w['l'].intersects(C)]);C_=C.buffer(-3.2).intersection(AREA_IN)
    # avenues along the long straight paths
    main=[];tr=[]
    L=[w for w in k.wy if w['h'] in('footway','service','unclassified','path') and w['l'].intersects(C)]
    for l in polys_lines(linemerge([w['l'].intersection(C) for w in L if w['l'].intersection(C).geom_type=='LineString'])):
        if l.length<70 or np.linalg.norm(np.array(l.coords[0])-np.array(l.coords[-1]))<l.length*.8: continue
        main.append(l)
    for w in L:
        g=w['l'].intersection(C)
        if g.length>25 and w['h']=='unclassified': main.append(g if g.geom_type=='LineString' else w['l'])
    near=[w for w in L]
    for i,l in enumerate(main):
        ws=[w['w'] for w in near if w['l'].distance(l.interpolate(.5,True))<.3];hw=max(ws+[2.2])/2;kind=seed('av',round(l.length))%5
        if kind==4: continue
        t={0:{'genus':'Tilia'},1:{'genus':'Betula'},2:{'genus':'Tilia'},3:{}}[kind];st=9.5 if kind!=3 else 12
        for sg in(1,-1):
            o=l.parallel_offset(hw+1.9,'left' if sg>0 else 'right')
            for q in polys_lines(o):
                x=st*.5
                while x<q.length:
                    p=q.interpolate(x).coords[0];x+=st*R.uniform(.92,1.08)
                    if C.contains(Point(p)) and not wb.contains(Point(p).buffer(.3)) and not bl.contains(Point(p)) and P.free(p,.6): P.tree(p,t,R.uniform(.8,1.2));tr.append(Point(p).buffer(1.0))
    # single trees and conifers on the lawns
    a,b,c,d=C.bounds;n=0
    for _ in range(5200):
        p=(R.uniform(a,c),R.uniform(b,d));q=Point(p)
        if n>520: break
        if C_.contains(q) and not wb.intersects(q.buffer(1)) and not bl.contains(q) and P.free(p,1.2) and not any(s.buffer(1).contains(q) for s in sub) and not P.occ.get(('ct',int(p[0]//15),int(p[1]//15))): P.occ[('ct',int(p[0]//15),int(p[1]//15))]=1;n+=1;P.tree(p,{'leaf_type':'needleleaved'} if R.random()<.28 else {},R.uniform(.55,1.25));tr.append(q.buffer(1.1))
    T=STRtree(tr) if tr else None
    free=C_.difference(unary_union([wb,bl,drive,*[s.buffer(1.5) for s in sub]]));used={}
    def ok(q): return T is None or not len(T.query(q,predicate='intersects'))
    for cell in polys(free.buffer(-.15)):
        if cell.area<45: continue
        o=cell.minimum_rotated_rectangle;e=np.array(o.exterior.coords);u=e[1]-e[0];w=e[2]-e[1]
        if np.linalg.norm(w)>np.linalg.norm(u): u,w=w,u
        L_,W_=np.linalg.norm(u),np.linalg.norm(w);u,w=unit(u),unit(w);o=np.array(o.centroid.coords[0]);s=seed(round(o[0]),round(o[1]));r=random.Random(s);typ=r.choices(['hedged','lawn','mixed','empty'],[.44,.26,.2,.1])[0]
        if cell.area<160: typ='hedged'
        shapely.prepare(cell);pitch={'hedged':6.9,'lawn':6.,'mixed':7.8,'empty':16.}[typ];m=int(W_/pitch)+1
        # low hedge round the section, open at the corners
        if typ!='empty' and cell.area>300 and r.random()<.6:
            g=cell.buffer(-.55,join_style='mitre')
            for q in polys(g):
                c=np.array(q.simplify(.4).exterior.coords)
                for p0,p1 in zip(c,c[1:]):
                    l=np.linalg.norm(p1-p0)
                    if l>7:
                        dd=(p1-p0)/l;mm=max(1,round(l/22))
                        for i in range(mm): k.hedge(LineString([p0+dd*(l*i/mm+1.3),p0+dd*(l*(i+1)/mm-1.3)]),.45,.75+.2*(s%2),(236,246,216))
        rows=[(i-(m-1)/2)*pitch for i in range(m)]
        for y in rows:
            sides=(1,-1) if typ in('hedged','mixed') else (1,)
            if typ=='hedged':
                g=LineString([o-u*L_/2+w*y,o+u*L_/2+w*y]).intersection(cell.buffer(-1.6))
                for q in polys_lines(g):
                    if q.length>3: k.hedge(q,.36,.95,(226,240,206),far=False,step=9)
            for sg in sides:
                x=-L_/2+1.6
                while x<L_/2-1.6:
                    big=r.random()<.16;pw=r.choice([1.25,1.4,1.6]) if not big else r.uniform(2.4,3.1)
                    if typ in('lawn','mixed'): pw*=1.25
                    c=o+u*(x+pw/2)+w*(y+sg*1.5);x+=pw+(0 if typ=='hedged' else r.uniform(.3,1.6))
                    if r.random()<{'hedged':.16,'lawn':.34,'mixed':.45,'empty':.72}[typ]: continue
                    v=w*sg;dp=2.4;pl=Polygon([c-u*pw/2-v*dp/2,c+u*pw/2-v*dp/2,c+u*pw/2+v*dp/2,c-u*pw/2+v*dp/2])
                    if not cell.contains(pl.buffer(.25)) or not ok(pl): continue
                    key=k.tkey(c);M=k.near.get(key)
                    if M is None or used.get(key,0)>BUDGET: continue
                    t0=M.tris();z=k.z(c);face=u if (u[1]*v[0]-u[0]*v[1])>0 else -u;b0=c-v*(dp/2-.42)
                    if typ=='hedged' or r.random()<.35: # framed plot with gravel, small hedges between neighbours
                        k.flat('gravel' if r.random()<.7 else 'soil',list(pl.buffer(-.1,join_style='mitre').exterior.coords)[:4],r.choice([(236,232,224),(206,200,190),(255,250,240)]))
                        if typ=='hedged': k.hedge(LineString([c+u*pw/2-v*dp/2,c+u*pw/2+v*dp/2*.95]),.2,.42,(222,238,200),far=False,step=9,solid=False)
                        elif r.random()<.5: [k.flat('granite',[c+p0,c+p1,c+p1*.9,c+p0*.9],(190,186,180),.07) for p0,p1 in((-u*pw/2+v*dp/2,u*pw/2+v*dp/2),(u*pw/2-v*dp/2,u*pw/2+v*dp/2),(-u*pw/2+v*dp/2,-u*pw/2-v*dp/2))]
                    kd=r.choices([0,1,2,3,4,5],[32,24,16,20,3,5])[0];sw=r.uniform(.5,.8) if not big else r.uniform(.9,1.5);col=tuple(q*r.uniform(.9,1.1) for q in r.choice(STONE))
                    stone(M,b0,face,z,kd,sw,r.uniform(.55,1.05)*(1.15 if big else 1),r.uniform(.12,.2),col,r);P.solid.append(Point(b0).buffer(.42))
                    for _ in range(r.choice([0,1,1,2]) if not big else 3):
                        q=c+u*r.uniform(-.38,.38)*pw+v*r.uniform(-.3,1.);f=r.random()
                        if f<.5: k.tuft(M,q,r.uniform(.12,.2),r.uniform(.16,.28),z,r.choice(FLOWER),'fabric',6,r.random())
                        elif f<.85: k.tuft(M,q,r.uniform(.2,.34),r.uniform(.35,.6),z,(190,214,160),n=5,a=r.random())
                        else: k.tuft(M,q,.24,r.uniform(1.1,1.9),z,(150,186,140),n=5)
                    used[key]=used.get(key,0)+M.tris()-t0;k.n['graves']=k.n.get('graves',0)+1
    # outer hedge, gate pillars where a road comes in
    e=C.buffer(-1.5);gap=k.paths(C.boundary.buffer(6),.9);g=e.boundary.intersection(AREA_IN).difference(unary_union([gap,k.builds(C.boundary.buffer(4),.5)]))
    for l in polys_lines(linemerge(g) if g.geom_type=='MultiLineString' else g):
        if l.length>2.5: k.hedge(l.simplify(.3),.9,1.65,(214,230,196),step=9)
    for w0 in L:
        g=w0['l'].intersection(C.boundary)
        for q in getattr(g,'geoms',[g]):
            if q.is_empty or q.geom_type!='Point' or w0['h'] not in('service','unclassified') and w0['w']<2: continue
            x=w0['l'].project(q);p0,p1=[np.array(w0['l'].interpolate(t).coords[0]) for t in(max(0,x-.6),min(w0['l'].length,x+.6))]
            if np.linalg.norm(p1-p0)<.1: continue
            d=unit(p1-p0);n=np.array([-d[1],d[0]]);hw=max(w0['w']/2+.75,1.95)
            for sg in(1,-1):
                c=np.array(q.coords[0])+n*sg*hw;M=k.M(c,True)
                if M is None or gap.contains(Point(c)) and k.paths(Point(c).buffer(.3),.0).intersects(Point(c).buffer(.3)) or not P.free(c,.4): continue
                z=k.z(c);bx(M,'brick',c,d,n,.62,.62,z-.3,z+2.1,BR);bx(M,'granite',c,d,n,.8,.8,z+2.1,z+2.26,(206,202,194));P.solid.append(Point(c).buffer(.42))
    # benches beside the main paths where none is mapped; water posts with cans
    for i,l in enumerate(main):
        for j,x in enumerate(np.arange(24,l.length-10,52)):
            p,q=[np.array(l.interpolate(t).coords[0]) for t in(x,x+1)];d=unit(q-p);n=np.array([-d[1],d[0]])*(1 if (i+j)%2 else -1);c=p+n*2.7
            if P.free(c,.9) and C.contains(Point(c)): P.put('bench',c,math.atan2(-n[1],-n[0])-math.pi/2,solid=.5,sep=18)
            if j%3==1:
                c=p-n*2.6+d*2
                if P.free(c,.5) and not wb.intersects(Point(c).buffer(.4)): waterpost(k,c,d,-n)
def waterpost(k,c,d,n):
    M=k.M(c)
    if M is None: return
    z=k.z(c);bx(M,'granite',c,d,n,.34,.3,z-.2,z+.95,(150,148,142));bx(M,'granite',c-n*.42,d,n,.55,.5,z-.1,z+.32,(170,166,158));bx(M,'metal',c-n*.2,d,n,.04,.24,z+.72,z+.78,(190,160,80));r=c+d*.95
    bx(M,'metal',r,d,n,1.0,.05,z+1.0,z+1.05,(70,84,76));[bx(M,'metal',r+d*x,d,n,.05,.05,z-.1,z+1.05,(70,84,76)) for x in(-.48,.48)]
    for i,x in enumerate((-.3,.02,.33)): k.tuft(M,r+d*x-n*.05,.11,.34,z+.62,[(60,120,70),(50,90,150),(60,120,70)][i],'metal',5)
    k.P.solid.append(LineString([c,r+d*.5]).buffer(.3));k.n['water posts']=k.n.get('water posts',0)+1
def polys_lines(g):
    if g.is_empty: return []
    if g.geom_type=='LineString': return [g]
    return [l for q in getattr(g,'geoms',[]) for l in polys_lines(q)]
def special(k,W):
    """war graves: rows of short stone crosses on the lawn; Forn Sidr: boulders in the outline of a ship and a low wall with round shields"""
    P=k.P;R=random.Random(3)
    if WAR in W:
        p=poly_of(W[WAR]);o=p.minimum_rotated_rectangle;e=np.array(o.exterior.coords);u,w=e[1]-e[0],e[2]-e[1]
        if np.linalg.norm(w)>np.linalg.norm(u): u,w=w,u
        L,B=np.linalg.norm(u),np.linalg.norm(w);u,w=unit(u),unit(w);c=np.array(o.centroid.coords[0]);q=p.buffer(-1.3).difference(k.paths(p,.5))
        for i in range(int(L/3.4)):
            for j in range(int(B/2.9)):
                x=c+u*((i+.5)*3.4-L/2)+w*((j+.5+(i%2)*.25)*2.9-B/2)
                if q.contains(Point(x)) and P.free(x,.5) and k.M(x) is not None: stone(k.M(x),x,w,k.z(x),4,.52,.72+.1*((i+j)%2),.2,(176,172,160),R);P.solid.append(Point(x).buffer(.32));k.n['war crosses']=k.n.get('war crosses',0)+1
        x=c+u*(L/2-3);M=k.M(x)
        if M is not None and P.free(x,.6): z=k.z(x);bx(M,'wood',x,w,u,.28,.28,z-.2,z+4.2,(96,72,54));bx(M,'wood',x,w,u,1.9,.26,z+2.9,z+3.2,(96,72,54),True);P.solid.append(Point(x).buffer(.4))
    if NORSE in W:
        p=poly_of(W[NORSE]);c=np.array(p.centroid.coords[0]);u=unit([39.2,5.]);w=np.array([-u[1],u[0]]);M=k.M(c);wb=k.paths(p,.5)
        for i in range(26):
            t=2*math.pi*i/26;x=c+u*math.cos(t)*13.5+w*math.copysign(abs(math.sin(t))**1.35,math.sin(t))*5.6;M=k.M(x);end=abs(math.cos(t))>.98
            if M is not None and not wb.contains(Point(x)) and P.free(x,.4): stone(M,x,u,k.z(x),3,.85 if not end else 1.2,.95 if not end else 1.9,.5,R.choice([(170,140,124),(150,146,140),(128,124,120),(186,170,156)]),R);P.solid.append(Point(x).buffer(.45))
        for i in range(12):
            x=c+u*(i*2.-11)+w*8.2;M=k.M(x)
            if M is None or not P.free(x,.3): continue
            z=k.z(x);bx(M,'concrete',x,u,w,2.02,.3,z-.3,z+.95,(150,148,142));col=[(178,50,44),(226,190,70),(40,70,120),(60,110,70),(232,230,222)][i%5]
            for r,q,a in((.4,.17,(60,46,38)),(.35,.18,col),(.1,.2,(150,152,154))): T=[2*math.pi*j/12 for j in range(12)];V=[(*(x-w*q+u*math.cos(y)*r),z+.5+math.sin(y)*r) for y in T];M.add('fabric',V,[(0,j,j+1) for j in range(1,11)],[(0,0)]*12,a,np.array([*-w,0]))
            P.solid.append(Point(x).buffer(1.0))
# ---------- parks ----------
def park(k,p,spec,sd):
    """groups of trees and shrubs, oval flower beds near the paths"""
    P=k.P;R=random.Random(sd);g=p.intersection(AREA_IN)
    if g.is_empty: return
    wb=k.paths(g,1.);f=g.buffer(-2).difference(unary_union([wb,k.builds(g,3),P.water.intersection(g.envelope).buffer(2)]));shapely.prepare(f);a,b,c,d=g.bounds;trees,shr,beds=spec
    def spot(m,pol=f):
        for _ in range(300):
            q=(R.uniform(a,c),R.uniform(b,d))
            if pol.contains(Point(q).buffer(m)): return np.array(q)
    for _ in range(trees):
        q=spot(1.5);t=R.choice([{'genus':'Fagus'},{'genus':'Quercus'},{'genus':'Betula'},{'leaf_type':'needleleaved'},{}])
        for _ in range(R.randint(4,9) if q is not None else 0):
            x=q+np.array([R.gauss(0,6.5),R.gauss(0,6.5)])
            if f.contains(Point(x)) and P.free(x,1.): P.tree(x,t,R.uniform(.75,1.45))
    for _ in range(shr):
        q=spot(1.);l=R.uniform(3,9);t=R.uniform(0,3.14)
        for _ in range(R.randint(9,18) if q is not None else 0):
            x=q+np.array([math.cos(t),math.sin(t)])*R.uniform(-l,l)+np.array([R.gauss(0,1),R.gauss(0,1)])
            if f.contains(Point(x)): P.put('bush',x,R.random()*6,R.uniform(.9,1.7),R.randrange(3),lift=.05)
    ring=f.intersection(wb.buffer(3.2))
    for _ in range(beds):
        q=spot(1.5,ring.buffer(.01))
        if q is None: continue
        bed(k,q,R.uniform(2.2,3.4),R.uniform(1.2,1.6),P.near_ang(q)[0],R)
def bed(k,c,A,B,t,R):
    u=np.array([math.cos(t),math.sin(t)]);v=np.array([-u[1],u[0]]);M=k.M(c)
    if M is None or not k.P.free(c,1.): return
    E=[c+u*A*math.cos(x)+v*B*math.sin(x) for x in np.linspace(0,2*math.pi,19)[:-1]]
    if len({k.tkey(e) for e in E})>1: return
    k.flat('soil',E,(150,140,130),.05);cols=R.sample(FLOWER,3)
    for r,m,cc in((.86,26,cols[0]),(.58,16,cols[1]),(.28,8,cols[2])):
        for i in range(m): x=2*math.pi*i/m;q=c+u*A*r*math.cos(x)+v*B*r*math.sin(x);k.tuft(M,q,.17,.26+.14*(1-r),k.z(q)+.03,tuple(z*R.uniform(.85,1.05) for z in cc) if R.random()<.8 else (110,150,80),'fabric',4,i)
    k.tuft(M,c,.34,1.0,k.z(c),(190,214,160));k.P.solid.append(Polygon(E).buffer(-.2));k.n['flower beds']=k.n.get('flower beds',0)+1
# ---------- shores ----------
def noise(x,f): return .5+.25*math.sin(x[0]*f*1.3+1.7*math.sin(x[1]*f*.7))+.25*math.sin(x[1]*f*1.1+2.1*math.sin(x[0]*f*.6)+1)
def shores(k):
    """reeds in the water's edge and tall grass on the bank where the shore is plain grass"""
    from surfaces import CORE
    P=k.P;R=random.Random(21);gr=unary_union([p for m,l,p in P.g.out if m in('grass','litter')]);shapely.prepare(gr);hb=box(-400,900,1400,1950)
    sl={}
    for p,z in P.g.waterlv: # grass slope in front of the bare bank wall
        pb=p.buffer(.05);shapely.prepare(pb)
        for ri,r in enumerate([p.exterior,*p.interiors]):
            c=np.array(shapely.segmentize(LineString(r.coords),3).coords)[:,:2];sg=(1 if r.is_ccw else -1)*(1 if ri==0 else -1)
            if len(c)<4: continue
            d=np.diff(c,axis=0);d/=np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-6);n=np.c_[-d[:,1],d[:,0]]*sg;v=n+np.roll(n,1,0);v=np.r_[v,v[:1]];v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),.7);zt=P.g.h(c[:,0],c[:,1],True)+.1;wd=np.clip((zt-z)*1.15,.5,2.4);f=c+v*wd[:,None]
            for i in range(len(c)-1):
                m=(c[i]+c[i+1])/2
                if not inside(*m,1) or hb.contains(Point(m)) or not gr.contains(Point(m-n[i]*.5)) or P.g.deckU.distance(Point(m))<1.5: continue
                q=Polygon([c[i],c[i+1],f[i+1],f[i]])
                if not q.is_valid or not pb.contains(q): continue
                M=k.M(m,True)
                if M is None: continue
                V=[(*c[i],zt[i]+.03),(*c[i+1],zt[i+1]+.03),(*f[i+1],z-.12),(*f[i],z-.12)];C=np.array([(255,255,255)]*2+[(150,140,112)]*2,float);F=[(0,1,2),(0,2,3)];M.add('grass',V,F if sg>0 else [t[::-1] for t in F],[x[:2] for x in V],C);sl[ri,i,id(p)]=1
    k.n['bank slopes']=len(sl)
    for p,z in P.g.waterlv:
        for r in[p.exterior,*p.interiors]:
            s=0.;Lr=r.length;inw=1 if r is p.exterior else -1;cc=1 if r.is_ccw else -1
            while s<Lr-.5:
                a=np.array(r.interpolate(s).coords[0]);b=np.array(r.interpolate(s+.4).coords[0]);s+=R.uniform(.65,1.05);d=b-a
                if not inside(a[0],a[1],2) or CORE.contains(Point(a)) or hb.contains(Point(a)): s+=3;continue
                v=noise(a,.06)
                if v<.3: continue
                n=np.array([-d[1],d[0]])/max(np.linalg.norm(d),1e-6)*cc*inw   # into the water
                q=a-n*.7
                if not gr.contains(Point(q)) or len(P.wt.query(Point(a).buffer(2.2),predicate='intersects')) or len(k.wt.query(Point(a).buffer(2.4),predicate='intersects')) or P.g.deckU.distance(Point(a))<2.5: continue
                if v>.44 and R.random()<.9: P.put('grassy',a-n*R.uniform(.1,.9),R.random()*6,R.uniform(1.,1.7),1 if R.random()<.35 else 0,lift=.02)
                zb=float(P.g.h(a[0],a[1])[0])+.1;so=min(max((zb-z)*1.15,.5),2.4)*.8
                for o in((.3,) if v<.52 else (.25,.8) if v<.68 else (.2,.7,1.25)):
                    c=a+n*(so+o+R.uniform(-.15,.2))+unit(d)*R.uniform(-.3,.3);M=k.M(c)
                    if M is None or not p.contains(Point(c)): continue
                    V=[];F=[];C=[]
                    for j in range(5):
                        t=R.uniform(0,6.28);e=np.array([math.cos(t),math.sin(t)]);x=c+np.array([R.uniform(-.3,.3),R.uniform(-.3,.3)]);h=R.uniform(.9,1.9);w=R.uniform(.035,.08);l=R.uniform(-.25,.25);i=len(V);V+=[(*(x-e*w),z-.1),(*(x+e*w),z-.1),(*(x+e*l),z+h)];F.append((i,i+1,i+2));g=R.random();C+=[(74+40*g,98+22*g,44+18*g)]*2+[(132+36*g,138+16*g,78)]
                    M.add('fabric',V,F,np.zeros((len(V),2)),np.array(C),(0,0,1));k.n['reeds']=k.n.get('reeds',0)+1
def ducks(k):
    P=k.P;R=random.Random(8)
    for (p,_z),lv in zip(P.g.waterlv,P.g.wl):
        g=p.buffer(-3.5)
        if p.area<500 or g.is_empty: continue
        a,b,c,d=g.bounds;n=min(7,1+int(p.area/3000));m=0
        for _ in range(200):
            q=np.array([R.uniform(a,c),R.uniform(b,d)])
            if m>=n: break
            if not g.contains(Point(q)) or not inside(*q,3) or P.g.deckU.distance(Point(q))<4: continue
            m+=1
            for _ in range(R.randint(2,5)):
                x=q+np.array([R.uniform(-2.5,2.5),R.uniform(-2.5,2.5)]);M=k.M(x)
                if M is not None and p.buffer(-1).contains(Point(x)): bird(M,x,R.uniform(0,6.28),float(lv(*x)),m==1 and p.area>2500,R)
def bird(M,c,t,z,swan,R):
    if swan: # rounded body with raised wing tips, neck in an S
        import ships
        K=ships.Kit(M,M,c,t,z);W=(244,244,240);K.tube(M,'fabric',[(-.72,0,.3),(-.5,0,.2),(-.1,0,.12),(.3,0,.14),(.5,0,.24)],[.03,.17,.27,.22,.08],W,8,flat=.8);K.tube(M,'fabric',[(.42,0,.2),(.56,0,.42),(.5,0,.66),(.5,0,.84),(.6,0,.93),(.7,0,.9)],[.1,.06,.045,.045,.06,.04],W,6);K.tube(M,'fabric',[(.7,0,.9),(.84,0,.84)],[.035,.012],(226,126,44),5);return
    d=np.array([math.cos(t),math.sin(t)]);n=np.array([-d[1],d[0]]);f=2.3 if swan else 1.;W=(244,244,240) if swan else R.choice([(120,104,86),(150,146,138)]);H=W if swan else R.choice([(30,92,62),(118,96,74)]);P=lambda x,y,h:(*(c+d*x*f+n*y*f),z+h*f)
    V=[P(.2,0,-.02),P(.05,.11,.04),P(-.16,.08,.07),P(-.3,0,.12),P(-.16,-.08,.07),P(.05,-.11,.04),P(.02,0,.15),P(.05,.1,-.03),P(-.16,.07,-.03),P(-.16,-.07,-.03),P(.05,-.1,-.03)];M.add('fabric',V,[(0,1,6),(1,2,6),(2,3,6),(3,4,6),(4,5,6),(5,0,6),(0,7,1),(7,8,2),(7,2,1),(8,3,2),(9,10,5),(9,5,4),(10,0,5),(3,9,4)],np.zeros((11,2)),W)
    h=.55 if swan else .22;beam(M,'fabric',P(.16,0,.05),P(.2,0,h),.07*f*.8,H);beam(M,'fabric',P(.17,0,h),P(.31,0,h-.03),.075*f*.8,H);beam(M,'fabric',P(.31,0,h-.04),P(.38,0,h-.05),.035*f,(226,140,50))
def boats(k,W):
    """jetty with pedal boats on the lake of Munke Mose and a landing stage on the river. ESTIMATED places"""
    P=k.P
    for near,m,kind in(((652,-640),13430666,1),((560,-650),None,0)):
        best=None
        for p,z in zip([w[0] for w in P.g.waterlv],P.g.wl): # wl gives the drawn surface, which falls along the river
            if kind and not 5000<p.area<20000 or not kind and p.area<30000: continue
            for r in[p.exterior]:
                c=np.array(shapely.segmentize(LineString(r.coords),3).coords)
                for a,b in zip(c,c[1:]):
                    q=(a+b)/2;ds=np.linalg.norm(q-np.array((598,-748) if kind else (478,-585)))
                    if (best is None or ds<best[0]) and inside(*q,3): best=(ds,q,unit(b-a)*(1 if r.is_ccw else -1),p,z)
        if best is None or best[0]>60: continue
        _,q,d,p,z=best;n=np.array([-d[1],d[0]]);z=float(z(*(q+n*4)));M=k.M(q+n*3);L=9. if kind else 3.
        if M is None: continue
        WD=(150,128,102);bx(M,'wood',q+n*(L/2-.6),n,d,L+1.2,1.8 if kind else 9,z+.42,z+.54,WD,True)
        for x in np.arange(.6,L,2.4):
            for y in((-.8,.8) if kind else (-4.3,0,4.3)): bx(M,'wood',q+n*x+d*y,n,d,.16,.16,z-.8,z+(1.0 if y<0 else .5),(110,92,74))
        if kind:
            for i in range(5):
                c=q+n*(2.2+(i//2)*2.7)+d*(2.4 if i%2 else -2.4)
                if p.buffer(-.8).contains(Point(c)): swanboat(M,c,d if i%2 else -d,z,i)
        else:
            c=q+n*5.4;import ships;K=ships.Kit(M,M,c,math.atan2(d[1],d[0]),z);H=ships.Hull(12.5,2.9,.72,rf=1.3,ra=.1,td=.62,tw=.55,pd=2.2,pw=1.8,sd=.86,sw=.7,ta=.25,flare=.9,sheer=(.35,.05),bul=lambda t:.22);W=(238,238,234);BL=(36,70,120)
            H.skin(K,[0,.1,.3,.5,.65,.76,.86,.94,.98,1],[(60,40,38),W,BL,BL],(150,118,84),bands=(-.4,.08,.2),mid=(.5,1.),dmat='wood',inner=W,cap=W);H.strake(K,-6,6,lambda x:H.top(H.t(x,.7))-.16,.1,W,9) # river boat with benches below a canopy; the name is INVENTED
            K.grid(M,'fabric',[[(x,y,2.72+.16*(1-(y/1.35)**2)) for y in(-1.35,-.7,0,.7,1.35)] for x in(-5.2,-1,3.4)],[W]*4,(0,0,1));K.grid(M,'fabric',[[(x,y,2.7+.16*(1-(y/1.35)**2)) for y in(-1.35,-.7,0,.7,1.35)] for x in(-5.2,-1,3.4)],[(206,206,200)]*4,(0,0,-1))
            for g in(-1,1):
                K.grid(M,'fabric',[[(x,g*1.36,2.5),(x,g*1.36,2.74)] for x in(-5.2,3.4)],[BL],(0,g,0));[K.bar(M,'metal',(x,g*1.28,.8),(x,g*1.3,2.74),.05,W) for x in(-5,-2.2,.6,3.2)];K.face(M,'glassroof',[(3.5,g*.1,1.0),(3.3,g*1.2,1.0),(3.3,g*1.2,1.7),(3.5,g*.1,1.7)],(90,110,118),(1,0,0))
            for x in(-4.4,-3.4,-2.4,-1.4,-.4,.6,1.6): K.box(M,'wood',x,0,.42,2.1,.7,1.12,(164,116,78));K.box(M,'wood',x-.22,0,.06,2.1,1.12,1.5,(164,116,78))
            H.name(K,'AASEN',4.1,.5,.24);H.stern(K,'AASEN',.45,.2)
            for t,e in((.05,-1.),(.93,1.)): p_=H.p(t,H.top(t),-1 if K.v@n>0 else 1);b=K.xy(p_[0]+e,0)-n*(5.4-.9);K.line(M,'fabric',[(p_[0],p_[1],p_[2]),(*[(b-c)@K.u,(b-c)@K.v],.6)],.04,(206,196,170))
        k.n['jetties']=k.n.get('jetties',0)+1
def swanboat(M,c,d,z,i):
    """pedal boat shaped like a swan: one rounded body, tail, wings folded along the sides, neck in an S and two seats"""
    import ships
    K=ships.Kit(M,M,c,math.atan2(d[1],d[0]),z);W=(246,246,242);S=[(60,120,190),(210,70,60),(236,190,60)][i%3]
    K.tube(M,'frame',[(-1.62,0,.62),(-1.3,0,.42),(-.8,0,.26),(0,0,.2),(.75,0,.26),(1.2,0,.38),(1.42,0,.5)],[.05,.34,.56,.66,.56,.34,.1],W,12,flat=.72)
    K.tube(M,'frame',[(1.12,0,.42),(1.36,0,.72),(1.34,0,1.05),(1.16,0,1.34),(1.14,0,1.6),(1.28,0,1.78),(1.46,0,1.76)],[.24,.17,.12,.1,.1,.13,.1],W,8)
    K.tube(M,'frame',[(1.5,0,1.76),(1.6,0,1.73),(1.78,0,1.67)],[.07,.06,.02],(232,126,36),6);[K.box(M,'metal',1.38,g*.12,.05,.02,1.79,1.84,(24,24,26)) for g in(-1,1)];K.box(M,'metal',1.49,0,.06,.15,1.76,1.83,(24,24,26))
    for g in(-1,1): K.tube(M,'frame',[(.62,g*.56,.5),(.3,g*.64,.62),(-.4,g*.64,.7),(-1.1,g*.5,.86),(-1.5,g*.36,1.02)],[.06,.2,.24,.16,.03],W,7,flat=1.25)
    K.box(M,'frame',-.05,0,1.5,.96,.5,.7,(226,226,220))
    for g in(-1,1): K.box(M,'fabric',-.3,g*.25,.44,.42,.7,.8,S);K.prism(M,'fabric',[(-.62,g*.25-.21),(-.5,g*.25-.21),(-.5,g*.25+.21),(-.62,g*.25+.21)],.74,[(-.72,g*.25-.19),(-.64,g*.25-.19),(-.64,g*.25+.19),(-.72,g*.25+.19)],1.22,S)
    K.bar(M,'metal',(.42,0,.7),(.3,0,1.02),.04,(70,72,74));K.bar(M,'metal',(.3,-.14,1.02),(.3,.14,1.02),.04,(70,72,74))
# ---------- allotments ----------
VEG=[(150,196,90),(110,160,80),(190,214,120),(96,140,96),(170,120,130),(128,176,104)]
def allotment(k,A,i):
    P=k.P;A=A.intersection(AREA_IN)
    if A.area<300: return
    H=[j for j in P.bt.query(A,predicate='intersects') if A.contains(P.B[j].centroid) and P.B[j].area>=12 and P.bld.bs[j].t.get('building') not in('greenhouse','shed')]
    if len(H)<2: return
    wb=k.paths(A,.55);X=A.buffer(-.6).difference(wb);pts=[];hs=[]
    for j in H: # two huts closer than 7 m share a garden
        c=np.array(P.B[j].centroid.coords[0])
        if all(np.linalg.norm(c-q)>7 for q in pts): pts.append(c);hs.append(j)
    V=polys(shapely.voronoi_polygons(shapely.MultiPoint(pts),extend_to=A));tr=STRtree(V);plots=[]
    for c,j in zip(pts,hs):
        q=[V[t] for t in tr.query(Point(c),predicate='within')]
        if not q: continue
        g=q[0].intersection(X).intersection(Point(c).buffer(19));g=next((x for x in polys(g) if x.distance(Point(c))<.5),None)
        if g is not None and g.area>60: plots.append((g.simplify(.25),c,j))
    gaps=[];lines=[]
    for g,c,j in plots:
        r=random.Random(seed(i,j));d=LineString(g.exterior.coords);w=np.array(shapely.ops.nearest_points(wb,Point(c))[0].coords[0]) if not wb.is_empty else c+np.array([10.,0]);e=d.interpolate(d.project(Point(w)));e=np.array(e.coords[0]);gaps.append(Point(e).buffer(.75));lines.append(d)
        plot(k,g,c,j,e,w,r)
    N=unary_union(lines).difference(unary_union(gaps+[k.builds(A,.35)]));done=[]
    for l in polys_lines(linemerge(N) if N.geom_type=='MultiLineString' else N):
        l=l.simplify(.35)
        if l.length<1.2: continue
        m=np.array(l.interpolate(.5,True).coords[0]);s=seed(round(m[0]),round(m[1]))%10
        if done and any(t.distance(Point(m))<.45 for t in done[-40:]): continue
        done.append(l)
        if s<7: k.hedge(l,.55,[1.0,1.25,1.5,1.7][s%4],[(232,240,206),(206,226,190),(244,244,214)][s%3],step=12)
        elif s<9: k.hedge(l,.05,.75,[(226,224,214),(150,120,92)][s%2],mat='wood',step=12,lift=.12)
        else: k.hedge(l,.05,.9,(96,104,98),mat='metal',step=12,far=False,lift=.1) if 0 else k.hedge(l,.4,.8,(214,232,196),step=12)
    k.n['garden plots']=k.n.get('garden plots',0)+len(plots)
def plot(k,g,c,j,e,w,r):
    P=k.P;b=P.B[j];M=k.M(c)
    if M is None: return
    o=b.minimum_rotated_rectangle;q=np.array(o.exterior.coords);u=unit(q[1]-q[0]);v=np.array([-u[1],u[0]]);t=unit(c-e);n=np.array([-t[1],t[0]]);hp=np.array(shapely.ops.nearest_points(b,Point(e))[0].coords[0]);l=LineString([e-t*.5,hp]);path=l.buffer(.5,cap_style='flat')
    if l.length>.8: m=max(1,int(l.length/5));[k.flat('gravel' if r.random()<2 else 'slab',list(LineString([l.interpolate(a/m,True),l.interpolate((a+1)/m,True)]).buffer(.5,cap_style='flat').exterior.coords)[:4],(244,238,226),.02,True) for a in range(m)]
    room=g.buffer(-1.).difference(unary_union([path.buffer(.5),k.builds(g,1.1)]));shapely.prepare(room);taken=[]
    terr=b.buffer(2.2,join_style='mitre').difference(k.builds(g,.0)).intersection(g.buffer(-.7)) # paved corner by the house
    f=c+unit(e-c)*3
    a,b_,c_,d_=g.bounds
    def place(L,W,tries=14,z=room):
        for _ in range(tries):
            x=np.array([r.uniform(a,c_),r.uniform(b_,d_)]);uu=u if r.random()<.7 else v;vv=np.array([-uu[1],uu[0]]);R_=Polygon([x+uu*i*L/2+vv*h*W/2 for i,h in((-1,-1),(1,-1),(1,1),(-1,1))])
            if z.contains(R_) and not any(R_.distance(s)<.45 for s in taken): taken.append(R_);return x,uu,vv,R_
    pl=place(3.,2.6)
    if pl: x,uu,vv,R_=pl;k.flat('slab',list(R_.exterior.coords)[:4],(226,222,214),.03);P.put(r.choice(['table','picnic','table']),x,math.atan2(uu[1],uu[0]),solid=.7);r.random()<.45 and P.put('parasol',x,0,v=r.randrange(3))
    for _ in range(r.randint(2,5)):
        L,W=r.uniform(2.4,5.5),r.choice([1.1,1.25,2.2]);pl=place(L,W)
        if not pl: continue
        x,uu,vv,R_=pl;k.flat('soil',list(R_.exterior.coords)[:4],(190,180,170),.05,True);z=k.z(x);m=round(W/.55);P.solid.append(R_);M=k.M(x)
        if M is None: continue
        if r.random()<.4: [bx(M,'wood',x+vv*h*W/2,uu,vv,L,.06,z-.1,z+.28,(150,122,94)) for h in(-1,1)];[bx(M,'wood',x+uu*h*L/2,vv,uu,W,.06,z-.1,z+.28,(150,122,94)) for h in(-1,1)]
        for i in range(m):
            y=(i+.5)/m*W-W/2;s=r.random();col=r.choice(VEG)
            if s<.45: k.hedge(LineString([x+vv*y-uu*L*.45,x+vv*y+uu*L*.45]),.3,r.uniform(.18,.5),col,far=False,step=9,solid=False)
            elif s<.8:
                for p in np.arange(-L/2+.35,L/2-.2,.62): k.tuft(M,x+uu*p+vv*y,.2,.26,z+.03,col if r.random()<.75 else r.choice(FLOWER),'hedge' if s<.62 else 'fabric',4,p)
            elif L>3: # beans on poles
                for p in np.arange(-L/2+.3,L/2-.2,.55): beam(M,'wood',(*(x+uu*p+vv*(y-.2)),z),(*(x+uu*p+vv*(y+.1)),z+1.8),.035,(170,140,100));k.tuft(M,x+uu*p+vv*y,.13,r.uniform(1.1,1.6),z,(190,226,130),n=5)
                break
    for _ in range(r.randint(1,3)):
        x=np.array([r.uniform(a,c_),r.uniform(b_,d_)])
        if room.contains(Point(x)) and not any(s.distance(Point(x))<.8 for s in taken) and P.free(x,1.1): P.tree(x,{},r.uniform(.28,.5));taken.append(Point(x).buffer(.6))
    for _ in range(r.randint(1,4)):
        x=np.array([r.uniform(a,c_),r.uniform(b_,d_)])
        if room.contains(Point(x)) and not any(s.distance(Point(x))<.6 for s in taken): P.put('bush',x,r.random()*6,r.uniform(.6,1.1),r.randrange(3),lift=.05)
    if r.random()<.42:
        for _ in range(8):
            x=np.array([r.uniform(a,c_),r.uniform(b_,d_)])
            if room.contains(Point(x).buffer(.5)) and not any(s.distance(Point(x))<.5 for s in taken):
                M=k.M(x,True)
                if M is None: break
                z=k.z(x);h=r.uniform(5.,6.5);bx(M,'metal',x,(1,0),(0,1),.08,.08,z-.2,z+h,(240,240,238));P.solid.append(Point(x).buffer(.15));m=np.array([.94,.34]);y=z+h-.1
                M.add('fabric',[(*x,y),(*x,y-.13),(*(x+m*2.1),y-.5),(*x,y-.13),(*x,y-.26),(*(x+m*2.1),y-.5)],[(0,1,2),(3,4,5)],np.zeros((6,2)),np.array([(200,40,46)]*3+[(200,40,46)]*3),np.array([-m[1],m[0],0]))
                M.add('fabric',[(*(x+np.array([.01,-.02])),y-.105),(*(x+np.array([.01,-.02])),y-.155),(*(x+m*1.9),y-.47)],[(0,1,2)],np.zeros((3,2)),(246,246,244),np.array([-m[1],m[0],0]));k.n['flagpoles']=k.n.get('flagpoles',0)+1;break
def extra(P,near,far):
    import time
    t=time.time();k=Kit(P,near,far);W=way(P.osm)
    def area(i):
        p=poly_of(W[i]) if i in W else None;return p if p is not None and p.intersects(AREA_IN) else None
    C=area(CEM)
    if C is not None: special(k,W);cemetery(k,C,W)
    for i,s in PARKS.items():
        p=area(i)
        if p is not None: park(k,p,s,i)
    for i in sorted(ALLOT):
        p=area(i)
        if p is not None: allotment(k,p,i)
    shores(k);ducks(k);boats(k,W);print('parks',{**k.n},round(time.time()-t,1),'s')
