"""Odense Universitetshospital. Heights of the main block (57 m), the white ward block (30 m), the patient hotel (38.4 m) and the three small towers are mapped.
Facades follow photos with a free licence on Wikimedia Commons (Odense Sygehus 2025 series, CC BY-SA 4.0); sides that no photo shows, storey counts of the old brick wings, the chimney and the roof plant are ESTIMATED."""
import math,zlib,numpy as np,shapely,shapely.affinity
from common import *
from meshio import Mesh,tri
from landmarks import bx,trim,beam,lancet
from scipy.spatial import Delaunay,Voronoi
SASH,TALL,SHOP,GDOOR,SQUARE=2,3,4,6,7
WHITE=(226,225,220);CONC=(192,186,172);PALE=(206,203,196);BLUE=(156,164,178);DARK=(54,57,62);BROWN=(132,106,94);FRAME=(232,234,234);ROOF=(92,92,94);RED=(188,134,112)
TOWER,WARD,MAIN,BLOCK=738980409,738980410,10220489,2065915
def rnd(*k): return zlib.crc32(repr(k).encode())/2**32
def orient(p): return shapely.geometry.polygon.orient(p,1)
def edges(p,m=.05):
    """(a,d,n,L) of every wall, n pointing out of the building, courtyards too"""
    p=orient(p)
    for r in[p.exterior,*p.interiors]:
        c=np.array(r.coords)[:,:2]
        for a,b in zip(c,c[1:]):
            L=np.linalg.norm(b-a)
            if L>m: d=(b-a)/L;yield a,d,np.array([d[1],-d[0]]),L
def wq(M,mat,a,d,n,x0,x1,z0,z1,col,o=0,uv1=None):
    if x1-x0<.01 or z1-z0<.01: return
    p=a+d*x0+n*o;q=a+d*x1+n*o;M.quad(mat,(*p,z0),(*q,z0),(*q,z1),(*p,z1),col,[(x0,z0),(x1,z0),(x1,z1),(x0,z1)],uv1=uv1)
def facade(s,M,a,d,n,L,z0,top,rows,c,hero):
    """wall with window bands. rows: (bottom, sill, top) of each band; c: mat,col,pier (plain ends),mod (window width),pan (colour below and between the windows),
    gap(k,row) -> this bay is a closed panel, rec depth, ty window type, fc frame colour"""
    mat,col,pier,mod=c['mat'],c['col'],c.get('pier',1.2),c['mod'];pan=c.get('pan',col);pm=c.get('pm','cladding');gap=c.get('gap');rec=c.get('rec',.14);n_=int((L-2*pier)/mod+.3)
    rows=[r for r in rows if r[2]<top-.15]
    if n_<1 or not rows: wq(M,mat,a,d,n,0,L,z0,top,col);return
    x0=pier if n_>1 or L>2*pier+mod*.8 else (L-mod)/2;x1=L-x0;w=(x1-x0)/n_
    if not hero:
        wq(M,mat,a,d,n,0,L,z0,top,col)
        if len(rows)>3: wq(M,mat+'_w',a,d,n,x0,x1,rows[0][0],rows[-1][2],pan if c.get('mixed') else col,.05,[(0,0),(n_,0),(n_,len(rows)),(0,len(rows))])
        else:
            for y0,ys,y1 in rows: wq(M,'concrete_w',a,d,n,x0,x1,y0,y1,pan,.05,[(0,0),(n_,0),(n_,1),(0,1)])
        return
    y=z0
    for r,(y0,ys,y1) in enumerate(rows):
        wq(M,mat,a,d,n,0,L,y,y0,col);wq(M,mat,a,d,n,0,x0,y0,y1,col);wq(M,mat,a,d,n,x1,L,y0,y1,col);y=y1
        P=lambda x,z,o:(*(a+d*x+n*o),z);M.quad(mat,P(x0,y1,-rec),P(x1,y1,-rec),P(x1,y1,0),P(x0,y1,0),tuple(v*.75 for v in col));M.quad(mat,P(x0,y0,0),P(x1,y0,0),P(x1,y0,-rec),P(x0,y0,-rec),col)
        M.quad(mat,P(x0,y0,0),P(x0,y0,-rec),P(x0,y1,-rec),P(x0,y1,0),col);M.quad(mat,P(x1,y0,-rec),P(x1,y0,0),P(x1,y1,0),P(x1,y1,-rec),col);run=None
        if ys>y0+.02: wq(M,pm,a,d,n,x0,x1,y0,ys,pan,-rec)
        for k in range(n_):
            if gap and gap(k,r): wq(M,pm,a,d,n,x0+k*w,x0+(k+1)*w,ys,y1,c.get('gc',pan),-rec+.03);continue
            s.addwin(a+d*(x0+(k+.5)*w)-n*(rec-.02),ys,n,w-.04,y1-ys,c.get('ty',SQUARE),c.get('fc',FRAME),k*7+r)
        if c.get('sill',1): trim(M,'metal',a+d*(x0+x1)/2+n*.03,d,n,x1-x0+.1,.07,y0-.05,y0,(150,152,152),False)
    wq(M,mat,a,d,n,0,L,y,top,col)
    if c.get('joints') and L>6:
        for z in c['joints']: wq(M,'metal',a,d,n,0,L,z,z+.035,tuple(v*.62 for v in col),.008)
def flatroof(M,p,E,ph,col=ROOF,edge=(168,168,164)):
    """felt roof with a parapet"""
    q=p.buffer(-.32,join_style='mitre')
    for g in polys(p): M.flat('felt',g,E,col)
    for g in polys(p.difference(q)): M.flat('metal',g,E+ph,edge)
    for g in polys(q):
        for a,d,n,L in edges(g): wq(M,'concrete',a+d*L,-d,-n,0,L,E,E+ph,edge)
def plant(M,c,d,sx,sy,z,h,col=(176,180,182),hero=True):
    """roof plant room with louvres"""
    e=np.array([-d[1],d[0]]);bx(M,'cladding',c,d,e,sx,sy,z,z+h,col)
    if hero and sx>4:
        for sg in(1,-1):
            for k in range(4): trim(M,'metal',np.asarray(c)+e*sg*(sy/2+.02),d*sg,e*sg,sx*.5,.06,z+h*.25+k*.3,z+h*.25+k*.3+.16,(96,100,104))
def sign(s,p,z,n,w,h,t,light=1):
    """plain lettering; the browser picks the typeface from the length of the text, one in four is the plain sans serif"""
    while len(t)%4!=1: t=' '+t if len(t)%2 else t+' '
    s.signs.append([float(p[0]),float(p[1]),float(z),float(n[0]),float(n[1]),w,h,t,light])
def portal(s,M,p,d,n,z,w=2.6,h=2.5,col=DARK,hero=True,dp=1.5,canopy=True):
    """glass doors in a frame with a small canopy"""
    if not hero: bx(M,'metal',p+n*dp/2,d,n,w+.6,dp,z,z+h+.3,col);return
    for x in(-w/2-.13,w/2+.13): bx(M,'metal',p+d*x+n*.2,d,n,.26,.5,z-.4,z+h,col)
    bx(M,'metal',p+n*(dp/2 if canopy else .2),d,n,w+.9 if canopy else w+.5,dp if canopy else .5,z+h,z+h+.3,col,True);s.addwin(p+n*.25,z+.03,n,w/2-.02,h-.03,GDOOR,(70,74,78),1) if 0 else None
    for k in(-.25,.25): s.addwin(p+d*w*k+n*.25,z+.03,n,w/2-.02,h-.03,GDOOR,(74,78,82),int(k*9))
def entrances(s,p,tol=.8):
    """mapped entrance nodes on the walls of p: point, along, outward"""
    E=[np.array(o['p']) for o in s.g.osm if 'p' in o and 'entrance' in o['t']];W=list(edges(p,1.5));R=[]
    for q in E:
        if p.exterior.distance(Point(q))>tol: continue
        a,d,n,L=min(W,key=lambda w:LineString([w[0],w[0]+w[1]*w[3]]).distance(Point(q)));x=min(max((q-a)@d,1.6),L-1.6) if L>3.2 else L/2;R.append((a+d*x,d,n))
    return R
def parts(p,*cuts):
    return [orient(q) for q in polys(p.intersection(cuts[0]) if len(cuts)==1 else p.intersection(cuts[0]).difference(cuts[1])) if q.area>4]
def skelroof(M,p,E,k,mat,col,cap=5.,hero=True,ov=.3,clean=1.8):
    """hipped roof over any plan: height grows with the distance from the wall (corner points from the walls, ridge points from their Voronoi diagram)"""
    for q in polys(p.buffer(-clean,join_style='mitre').buffer(clean+ov,join_style='mitre').buffer(.9,join_style='mitre').buffer(-.9,join_style='mitre')):
        if q.area<20: continue
        q=q.simplify(.35);st=2.2 if hero else 4.5;B=[]
        for r in[q.exterior,*q.interiors]: c=shapely.get_coordinates(shapely.segmentize(r,st))[:-1];B.append(c)
        B=np.concatenate(B);ln=q.boundary;f=B+np.random.default_rng(1).uniform(-.01,.01,B.shape);v=Voronoi(f).vertices;v=v[shapely.contains_xy(q,v[:,0],v[:,1])];h=shapely.distance(shapely.points(v),ln);v=v[h>1.2];h=h[h>1.2]
        if len(v)>3: # thin out the ridge points
            keep=[];g=set()
            for i in np.argsort(-h):
                c=(int(v[i][0]//(st*.8)),int(v[i][1]//(st*.8)))
                if c not in g: g.add(c);keep.append(i)
            v,h=v[keep],h[keep]
        V=np.r_[B,v];H=np.r_[np.zeros(len(B)),np.minimum(h*k,cap)];T=Delaunay(V).simplices;ct=V[T].mean(1);T=T[shapely.contains_xy(q,ct[:,0],ct[:,1])];P=np.c_[V,E+H][T]
        u,w=P[:,1]-P[:,0],P[:,2]-P[:,0];N=np.cross(u,w);fl=N[:,2]<0;P[fl]=P[fl][:,::-1];N[fl]*=-1;ok=N[:,2]>1e-4;P,N=P[ok],N[ok];N/=np.linalg.norm(N,axis=1,keepdims=True);g=N[:,:2];l=np.linalg.norm(g,axis=1,keepdims=True);g=np.where(l>.05,g/np.maximum(l,1e-6),[0,1.]);t=np.c_[g[:,1],-g[:,0]]
        uv=np.stack([(P[:,:,:2]*t[:,None]).sum(2),-(P[:,:,:2]*g[:,None]).sum(2)*math.hypot(1,k)],2).reshape(-1,2);M.add(mat,P.reshape(-1,3),np.arange(len(P)*3).reshape(-1,3),uv,col,np.repeat(N,3,0))
        if hero:
            for a,d,n,L in edges(q): wq(M,'frame',a,d,n,0,L,E-.16,E+.02,(214,208,196))
# ---------- main building: flat podium and the 57 m slab ----------
BAND=dict(mat='cladding',col=WHITE,pier=1.6,mod=1.9,pan=BLUE,rec=.16,gap=lambda k,r:(k*5+r*3)%7==2)
def floors(G,n,fh,lo=.35,sill=1.15,hi=3.0): return [(G+i*fh+lo,G+i*fh+sill,G+i*fh+hi) for i in range(n)]
WESTWING=Polygon([(-505.2,-1260),(-455,-1260),(-455,-1365),(-505.2,-1365)]);DROP=Polygon([(-535,-1315),(-503.6,-1315),(-504.3,-1327),(-505,-1345),(-535,-1345)])
def main_house(s,b,M,hero):
    G=b.zhi-.15;z0=b.p and float(dtm(*shapely.get_coordinates(b.p).T).min())-.5;tw=next(k for k in b.parts if k.id==TOWER);p=b.p.difference(DROP);w=parts(p,WESTWING);e=parts(p,box(-900,-1700,0,-1000),WESTWING)
    for q,nf in[(k,3) for k in w]+[(k,2) for k in e]:
        E=G+nf*3.7+.35;top=E+.6
        for a,d,n,L in edges(q):
            m=a+d*L/2+n*.3
            if p.contains(Point(m)): # inner line between the high and the low part
                if nf==3: wq(M,'cladding',a,d,n,0,L,G+2*3.7,top,WHITE)
                continue
            if tw.p.buffer(.6).contains(Point(m)) : continue
            c=BAND if nf==3 or n[1]<-.5 else {**BAND,'mat':'concrete','col':PALE,'gap':lambda k,r:(k+r)%5==0}
            facade(s,M,a,d,n,L,z0,top,floors(G,nf,3.7),c,hero)
        flatroof(M,q.difference(tw.p.buffer(-.1)),E,.6)
        # plant rooms and rows of skylights
        o=q.minimum_rotated_rectangle;u=np.array([.9976,-.066]);v=np.array([.066,.9976])
        if nf==3: plant(M,(-478,-1293),u,15,9,E,3.2,hero=hero);plant(M,(-487,-1318),u,9,24,E,2.4,hero=hero)
        else:
            for x in(-445,-410,-374,-336,-296): plant(M,(x,-1301-(x+445)*.066),u,9,6,E,2.3,(150,154,158),hero)
            for i in range(int(hero)*18):
                c=np.array([-444+i*10.2,-1326.])+np.array([0,-.66*i])
                if q.contains(Point(c).buffer(1.6)): bx(M,'glassroof',c,u,v,1.5,1.5,E,E+.45,(190,204,210))
    # brown brick stair tower and the white space frame over the drop-off at Hovedindgang Vest
    u=np.array([-.9976,.066]);v=np.array([-.066,-.9976]);c=np.array([-506.6,-1326.]);bx(M,'brick',c,u,v,4.4,8,z0,G+10.2,BROWN)
    zc=G+4.3;A=np.array([-526.5,-1340.5]);B=np.array([-504.6,-1321.]);W=abs(B[0]-A[0]);D=18.;F=(236,236,232);o=np.array([-504.4,-1341.3]);P=lambda x,y,z:(*(o+u*x+v*-y),z)
    M.quad('glassroof',P(0,0,zc+.75),P(W,0,zc+.75),P(W,D,zc+.75),P(0,D,zc+.75),(206,214,216));M.quad('metal',P(0,D,zc+.7),P(W,D,zc+.7),P(W,0,zc+.7),P(0,0,zc+.7),(222,224,222))
    if hero:
        for i in range(8):
            x=i*W/7;beam(M,'metal',P(x,0,zc+.7),P(x,D,zc+.7),.09,F);beam(M,'metal',P(x,0,zc),P(x,D,zc),.07,F)
            if i%2==0:
                for j in range(6): y=j*D/6;beam(M,'metal',P(x,y,zc),P(x,y+D/12,zc+.7),.05,F);beam(M,'metal',P(x,y+D/12,zc+.7),P(x,y+D/6,zc),.05,F)
        for y in np.linspace(0,D,7): beam(M,'metal',P(0,y,zc),P(W,y,zc),.07,F)
        for x in(1.2,W-.8):
            for y in(.7,D*.5,D-.7): q=P(x,y,0);beam(M,'metal',(q[0],q[1],float(dtm(q[0],q[1]))),(q[0],q[1],zc),.16,F)
        m=np.array([-505.2,-1334.4]);portal(s,M,m,np.array([-v[0],-v[1]])*-1,u,G,3.2,2.6,(84,70,62));bx(M,'brick',np.array([-509.2,-1339.6]),u,v,.5,4.2,z0,G+3.3,(104,78,66));sign(s,np.array([-509.5,-1339.6]),G+2.1,u,3.3,.55,'Hovedindgang');sign(s,np.array([-509.5,-1339.6]),G+1.5,u,1.8,.5,'VEST')
    for q,d,n in entrances(s,b.p):
        if q[0]>-500: portal(s,M,q,d,n,max(G-.5,float(dtm(*(q+n))))+.1,hero=hero)
    slab(s,tw.p,G,M,hero)
def slab(s,p,G,M,hero):
    """Hoejhuset: light concrete tiles, white windows between brown brick panels, balconies on the south side and the ends, glazed top floor"""
    top=G+56.2;f0=G+11.4;fh=3.2;nf=13;pent=f0+nf*fh;L0=121.;Ez=pent+4.1
    q=p.minimum_rotated_rectangle;C={'mat':'concrete','col':CONC,'pan':BROWN,'pm':'brick','rec':.1,'pier':.4,'sill':1}
    rows=[(f0+i*fh+.95,f0+i*fh+.95,f0+i*fh+2.85) for i in range(nf)];J=[f0+i*fh+.2 for i in range(nf+1)]
    for a,d,n,L in edges(q):
        wq(M,'concrete',a,d,n,0,L,G-.5,f0,CONC)
        if L<30: # end walls: balconies on the northern half
            north=d[1]>0 if n[0]>0 else d[1]<0;wq(M,'concrete',a,d,n,0,L,f0,Ez+.9,CONC)
            xb=L*.74 if north else L*.26
            if hero:
                for x in np.arange(1.25,L,1.25): wq(M,'metal',a,d,n,x-.012,x+.012,f0,Ez+.9,(128,124,116),.008)
                for z in np.arange(f0,Ez,1.6): wq(M,'metal',a,d,n,0,L,z,z+.03,(128,124,116),.008)
            for i in range(nf+1):
                z=f0+i*fh
                if hero: s.addwin(a+d*xb+n*.03,z+.1,n,3.,2.5,SQUARE,(214,216,214),i)
                balc(M,a+d*xb,d,n,z,5.2,1.7,hero)
            if not hero: wq(M,'concrete_w',a,d,n,xb-2.4,xb+2.4,f0,pent,(150,146,138),.05,[(0,0),(2,0),(2,nf),(0,nf)])
            continue
        south=n[1]<0
        B=[(3.4,L-.6)] if not south else [(3.4,54.),(74.,L-.6)]  # glazed stretches; between them the lift core with two columns of balconies
        x=0
        for u0,u1 in B+[(L,L)]:
            wq(M,'concrete',a,d,n,x,u0,f0,Ez+.9,CONC)
            if u1>u0:
                aa=a+d*u0;l=u1-u0;m=max(1,round(l/6.55))
                if hero:
                    y=f0
                    for r,(y0,ys,y1) in enumerate(rows):
                        wq(M,'concrete',aa,d,n,0,l,y,y0,CONC);y=y1;w=l/m;wq(M,'brick',aa,d,n,0,l,y0,y1,BROWN,-.1)
                        for z,nz in((y0,1),(y1,-1)):
                            e=[(*aa,z),(*(aa+d*l),z),(*(aa+d*l-n*.1),z),(*(aa-n*.1),z)];M.quad('concrete',*(e if nz>0 else e[::-1]),CONC)
                        for k in range(m):
                            for h in(-1.02,1.02): s.addwin(aa+d*((k+.5)*w+h)-n*.06,y0+.02,n,2.0,y1-y0-.04,SQUARE,(240,240,236),k*3+r+int(h))
                    wq(M,'concrete',aa,d,n,0,l,y,pent+.5,CONC)
                else:
                    wq(M,'concrete',aa,d,n,0,l,f0,pent+.5,CONC)
                    for r,(y0,ys,y1) in enumerate(rows): wq(M,'brick_w',aa,d,n,0,l,y0-.35,y1+.35,BROWN,.05,[(.2,.1),(m+.2,.1),(m+.2,.96),(.2,.96)])
                    if 0: pass
                # top floor: glass set back behind posts under a thin roof edge
                wq(M,'concrete',aa-n*1.1,d,n,0,l,pent+.5,Ez,(150,152,150));k=max(1,round(l/2.6))
                M.quad('concrete',(*aa,pent+.5),(*(aa+d*l),pent+.5),(*(aa+d*l-n*1.1),pent+.5),(*(aa-n*1.1),pent+.5),CONC)
                M.quad('concrete',(*(aa-n*1.1),Ez),(*(aa+d*l-n*1.1),Ez),(*(aa+d*l),Ez),(*aa,Ez),(120,116,108));wq(M,'concrete',aa,d,n,0,l,Ez,Ez+.9,CONC)
                for i in range(k):
                    if hero: s.addwin(aa+d*(i+.5)*l/k-n*1.06,pent+.55,n,l/k-.1,Ez-pent-.7,TALL,(150,152,150),i);i%2 or bx(M,'metal',aa+d*i*l/k-n*.15,d,n,.12,.12,pent+.5,Ez,(120,122,122))
            x=u1
        if south:
            for xb in(57.,71.):
                for i in range(nf+1):
                    z=f0+i*fh;balc(M,a+d*xb,d,n,z,4.6,1.8,hero)
                    if hero: s.addwin(a+d*xb+n*.03,z+.1,n,3.4,2.5,SQUARE,(214,216,214),i)
            for i in range(nf):
                for xb in(61.2,66.8): wq(M,'metal',a,d,n,xb-.6,xb+.6,f0+i*fh+1.5,f0+i*fh+2.1,(60,62,64),.03)
    E=Ez+.35;flatroof(M,q,E,.55,(110,108,104),CONC);c=np.array(q.centroid.coords[0]);a,d,n,L=max(edges(q),key=lambda e:e[3])
    bx(M,'metal',c+d*4,d,n,26,10,E,E+4.6,(74,82,94));plant(M,c+d*-32,d,24,7,E,1.9,(150,146,138),hero);plant(M,c+d*36,d,20,7,E,1.9,(150,146,138),hero)
    if hero:
        for x,h in((-44,6),(-30,8),(-3,11),(12,7),(27,9),(31,5),(44,8)): bx(M,'metal',c+d*x+n*1.5,d,n,.08,.08,E,E+h,(150,152,154))
def balc(M,c,d,n,z,w,dp,hero):
    """dark slab with a glass front"""
    bx(M,'concrete',c+n*dp/2,d,n,w,dp,z-.45,z+.1,(92,91,88),True)
    if hero:
        o=c+n*(dp-.05);M.quad('railglass',(*(o-d*w/2),z+.12),(*(o+d*w/2),z+.12),(*(o+d*w/2),z+1.15),(*(o-d*w/2),z+1.15),(170,186,186));trim(M,'metal',o,d,n,w,.05,z+1.12,z+1.17,(176,180,180),False)
        for x in(-w/2,0,w/2): bx(M,'metal',o+d*x,d,n,.05,.05,z,z+1.15,(150,154,154))
# ---------- block with the white wards, old wings round three yards, low hall with barrel vaults ----------
LOW=Polygon([(-445,-1365),(-384.5,-1365),(-384.5,-1390),(-379.5,-1407.6),(-384,-1440),(-445,-1440)]);SOUTHW=Polygon([(-420,-1479.2),(-362,-1482.6),(-363.2,-1525),(-420,-1525)])
def wards(s,b,M,hero):
    G=b.zhi;z0=b.z-.6;w=next(k for k in b.parts if k.id==WARD).p;p=b.p.difference(w.buffer(.3));lo=parts(p,LOW);sw=parts(p,SOUTHW);old=parts(p,box(-384.4,-1545,-280,-1360),unary_union([LOW,SOUTHW]))
    for q in lo:
        for a,d,n,L in edges(q): facade(s,M,a,d,n,L,z0,G+4.9,floors(G,1,4),{**BAND,'mat':'concrete','col':PALE,'pan':(120,140,176)},hero)
        flatroof(M,q,G+4.3,.6)
        for g in[g for g in polys(q.buffer(-2)) if g.area>200]: # dark ribbed vaults
            u=np.array([.9976,-.066]);v=np.array([.066,.9976])
            for y in(-1386,-1397,-1420):
                for x0,x1 in(((-427,-414),(-402,-390)) if y>-1410 else((-434,-402),)):
                    vault(M,np.array([(x0+x1)/2,y+.5]),u,v,x1-x0,8.4,G+4.3,hero)
    for q in sw:
        for a,d,n,L in edges(q): facade(s,M,a,d,n,L,z0,G+7.9,floors(G,2,3.6),{**BAND,'mat':'concrete','col':CONC,'pan':(118,134,130)},hero)
        flatroof(M,q,G+7.4,.5)
    for q in old: brickwing(s,M,q,G,z0,3,hero)
    for q,d,n in entrances(s,b.p):
        if not w.buffer(1).contains(Point(q)) and q[1]<-1375: portal(s,M,q,d,n,max(G,float(dtm(*(q+n))))+.05,hero=hero,col=(48,78,108))
    # the white block: black ground floor, six storeys of white panels with window strips, balconies in the west end, plant floor set back
    C=dict(mat='cladding',col=(232,232,229),pier=1.5,mod=1.72,pan=(74,76,80),rec=.3,gap=lambda k,r:k%4==3,gc=(66,68,74),fc=(214,216,216));f0=G+4.1;fh=3.62;rows=[(f0+i*fh+1.0,f0+i*fh+1.0,f0+i*fh+2.55) for i in range(6)];E=f0+6*fh+.5;J=[f0+i*fh for i in range(7)];wi=orient(w)
    for a,d,n,L in edges(wi):
        rw=n[0]<-.7 and a[0]<-450.2;bx_=a-n*.5;facade(s,M,bx_,d,n,L,z0,f0,[(G+.9,G+.9,G+3.2)],dict(mat='cladding',col=(52,52,56),pier=.8,mod=2.4,pan=(60,62,66),fc=(90,92,96)),hero)
        if rw and L>7: # west end
            wq(M,'cladding',a,d,n,0,L,f0,E+1,C['col'])
            for i in range(6):
                z=f0+i*fh+.1;balc(M,a+d*L*.5,d,n,z+.3,L*.86,1.7,hero)
                if hero: s.addwin(a+d*L*.3+n*.02,z+.4,n,2.9,2.4,SQUARE,(226,228,226),i);s.addwin(a+d*L*.7+n*.02,z+.4,n,2.9,2.4,SQUARE,(226,228,226),i+9)
                else: wq(M,'concrete_w',a,d,n,L*.1,L*.9,z,z+3,(120,120,120),.05,[(0,0),(2,0),(2,1),(0,1)])
        else: facade(s,M,a,d,n,L,f0,E+1,rows,{**C,'joints':J if hero else None},hero)
    M.flat('cladding',wi,f0,(150,150,150),True);flatroof(M,wi,E,1.0,ROOF,(206,206,202));o=np.array(wi.centroid.coords[0]);u=np.array([.9976,-.062]);plant(M,o+u*4,u,58,11,E,3.4,(140,144,148),hero);plant(M,o-u*33,u,8,9,E,4.6,(112,114,116),hero)
    if hero:
        for x in(-34,-31): bx(M,'metal',o+u*x,u,(-u[1],u[0]),.08,.08,E+4,E+9,(150,152,154))
def vault(M,c,u,v,L,W,z,hero,col=(78,76,74)):
    """barrel roof, glazed half circles in the ends"""
    k=12 if hero else 6;R=W/2;P=[(v*R*math.cos(t),R*math.sin(t)*.82) for t in np.linspace(0,math.pi,k+1)]
    for (a,h),(b,g) in zip(P,P[1:]):
        m=(a+b)/2;M.quad('metalroof',(*(c-u*L/2+a),z+h),(*(c-u*L/2+b),z+g),(*(c+u*L/2+b),z+g),(*(c+u*L/2+a),z+h),col)if u[0]*v[1]-u[1]*v[0]<0 else M.quad('metalroof',(*(c+u*L/2+a),z+h),(*(c+u*L/2+b),z+g),(*(c-u*L/2+b),z+g),(*(c-u*L/2+a),z+h),col)
    for sg in(1,-1):
        e=c+u*sg*L/2;Q=[(*(e+a),z+h) for a,h in P];F=[(0,i,i+1) for i in range(1,k)];N=np.cross(np.subtract(Q[1],Q[0]),np.subtract(Q[2],Q[0]));F=F if N[:2]@u*sg>0 else [f[::-1] for f in F];M.add('glassroof',Q,F,[(0,0)]*len(Q),(70,92,120))
        if hero:
            for t in np.linspace(0,math.pi,8): beam(M,'metal',(*(e+u*sg*.04),z+.02),(*(e+u*sg*.04+v*R*math.cos(t)*.98),z+R*math.sin(t)*.8+.02),.07,(190,194,196)) if .05<t<3.1 else None
    if hero:
        for x in np.arange(-L/2+.6,L/2,1.2):
            for (a,h),(b,g) in zip(P,P[1:]): beam(M,'metal',(*(c+u*x+a*1.005),z+h*1.01),(*(c+u*x+b*1.005),z+g*1.01),.06,(60,58,57))
def brickwing(s,M,q,G,z0,nf,hero,col=RED,fh=3.45,pitch=.82,roof=(158,104,84),cap=5.2):
    """old hospital wings: red brick, white casements, tiled roof. Storeys ESTIMATED from a view south from the tower"""
    E=G+.9+nf*fh;S=[(G+.9+i*fh+.85,G+.9+i*fh+.85,G+.9+i*fh+2.65) for i in range(nf)]
    for a,d,n,L in edges(q):
        if not hero:
            k=max(1,round(L/2.7))
            if L>3: wq(M,'brick',a,d,n,0,L,z0,S[0][0]-.9,col);wq(M,'brick_w',a,d,n,0,L,S[0][0]-.9,E,col,0,[(0,0),(k,0),(k,nf),(0,nf)])
            else: wq(M,'brick',a,d,n,0,L,z0,E,col)
            continue
        k=int((L-.8)/2.7+.2);w=L/max(k,1);y=z0
        for i,(y0,_,y1) in enumerate(S if k else []):
            wq(M,'brick',a,d,n,0,L,y,y0,col);y=y1;x=0
            for j in range(k):
                c=(j+.5)*w;r=.13;wq(M,'brick',a,d,n,x,c-.6,y0,y1,col);x=c+.6;P=lambda u,z,o:(*(a+d*u+n*o),z)
                M.quad('brick',P(c-.6,y0,0),P(c-.6,y0,-r),P(c-.6,y1,-r),P(c-.6,y1,0),col);M.quad('brick',P(c+.6,y0,-r),P(c+.6,y0,0),P(c+.6,y1,0),P(c+.6,y1,-r),col);M.quad('brick',P(c-.6,y1,-r),P(c+.6,y1,-r),P(c+.6,y1,0),P(c-.6,y1,0),tuple(v*.8 for v in col))
                s.addwin(a+d*c-n*(r-.02),y0,n,1.2,y1-y0,0 if i<2 else 2,(244,243,238),j+i);trim(M,'granite',a+d*c+n*.03,d,n,1.34,.16,y0-.08,y0,(206,202,194))
            wq(M,'brick',a,d,n,x,L,y0,y1,col)
        wq(M,'brick',a,d,n,0,L,y,E,col);trim(M,'plaster',a+d*L/2+n*.09,d,n,L,.18,E-.3,E-.02,(238,236,228));trim(M,'granite',a+d*L/2+n*.03,d,n,L,.06,z0,G+.55,(150,146,138))
    skelroof(M,q,E,pitch,'tile',roof,cap,hero)
# ---------- patient hotel ----------
def hotel(s,b,M,hero):
    """lens-shaped house with mirror glass on all sides. 34.4 and 38.4 m are mapped"""
    K={k.id%100:k for k in b.parts};G=b.z;body=orient(K[68].p);top=G+34.4;R=np.random.default_rng(4);nz=18;dz=(top-G-.3)/nz;BL=[(132,170,208),(124,162,202),(140,178,212),(118,154,196),(146,182,214)]
    ring_=LineString(body.exterior.coords);T=ring_.length
    east=[]
    for a,d,n,L in edges(body):
        if not hero: wq(M,'glassroof',a,d,n,0,L,G-.5,top+.5,(130,168,206));continue
        k=max(1,round(L/1.5));w=L/k;wq(M,'granite',a,d,n,0,L,G-.6,G+.3,(120,122,126))
        for i in range(k):
            for j in range(nz):
                z=G+.3+j*dz;p0=a+d*i*w;p1=a+d*(i+1)*w;r=R.random()
                if r<.05 and j>1: s.addwin((p0+p1)/2+n*.0,z,n,w,dz,2,(70,96,130),j);continue
                N=np.r_[n+d*R.normal(0,.012),R.normal(0,.01)];M.add('glassroof',[(*p0,z),(*p1,z),(*p1,z+dz),(*p0,z+dz)],[(0,1,2),(0,2,3)],[(0,0),(1,0),(1,1),(0,1)],BL[int(r*49)%5],N/np.linalg.norm(N))
            wq(M,'metal',a,d,n,i*w-.02,i*w+.02,G+.3,top,(50,74,108),.02)
        for j in range(nz+1): wq(M,'metal',a,d,n,0,L,G+.3+j*dz-.02,G+.3+j*dz+.02,(50,74,108),.02)
        wq(M,'metal',a,d,n,0,L,top,top+.5,(80,98,122))
    flatroof(M,body,top,.5,(105,105,105),(90,106,130))
    for a,d,n,L in edges(K[72].p): wq(M,'cladding',a,d,n,0,L,top,G+38.4,(206,208,210))
    M.flat('felt',K[72].p,G+38.4,(105,105,105))
    for i in(69,71,73): # low glass wings with the entrance
        k=K.get(i)
        if not k: continue
        for a,d,n,L in edges(k.p):
            wq(M,'glassroof' if not hero else 'metal',a,d,n,0,L,G-.5,G+.2,(110,112,116));m=max(1,round(L/2.2))
            if hero:
                for j in range(m): s.addwin(a+d*(j+.5)*L/m,G+.2,n,L/m-.05,4.1,TALL,(196,198,200),j)
                wq(M,'cladding',a,d,n,0,L,G+4.3,G+k.eave+.3,(210,212,214))
            else: wq(M,'concrete_w',a,d,n,0,L,G+.2,G+k.eave+.3,(150,160,170),0,[(0,0),(m,0),(m,1),(0,1)])
        M.flat('felt',k.p,G+k.eave+.25,(105,105,105))
    k=K.get(70)
    if k: M.flat('metalroof',k.p,G+4.5,(150,154,158));M.flat('metal',k.p,G+4.2,(214,216,216),True);[wq(M,'metal',a,d,n,0,L,G+4.2,G+4.5,(190,194,198)) for a,d,n,L in edges(k.p)];c=np.array(k.p.centroid.coords[0]);[bx(M,'metal',c+np.array(o),(1,0),(0,1),.18,.18,G-.3,G+4.2,(200,202,204)) for o in((2.2,3.2),(2.2,-3.4))]
    if hero:
        # letters on the east side, a little in front of the curve
        a=np.array([-222.9,-1312.2]);e=np.array([-222.,-1304.]);d=np.array([.10,.995]);n=np.array([.995,-.10]);c=np.array([-222.9,-1308.]);sign(s,c+n*.9,top-9.2,n,11.5,5.2,'OUH');sign(s,c+n*.9,top-10.9,n,13.5,1.3,'ODENSE UNIVERSITETSHOSPITAL')
        q,d,n=next(((q,d,n) for q,d,n in entrances(s,b.p,1.5)),(np.array([-226.,-1343.]),np.array([1.,0]),np.array([0,-1.])));portal(s,M,np.asarray(q),d,n,G+.05,3.4,2.6,(150,154,158));sign(s,np.asarray(q)+n*1.6,G+2.66,n,2.8,.3,'Patienthotel')
# ---------- emergency department ----------
def fam(s,b,M,hero):
    G=b.zhi;z0=b.z-.5;p=b.p;top=G+8.9;C=dict(mat='concrete',col=CONC,pier=1.5,mod=1.55,pan=BLUE,rec=.18,gap=lambda k,r:(k*3+r)%8 in(3,4));rows=[(G+.9,G+1.5,G+3.1),(G+4.9,G+5.5,G+7.0)]
    for a,d,n,L in edges(p):
        hall=n[0]<-.5 and L<12 and a[0]<-507.5
        facade(s,M,a,d,n,L,z0,top,rows,{**C,'joints':[G+4.1]},hero)
        if n[0]<-.9 and L>17 and hero and a[1]<-1430: sign(s,a+d*L*.3+n*.06,top-1.35,n,13,1.0,'Fælles Akutmodtagelse',0)
        if n[1]>.9 and L>15 and hero: sign(s,a+d*L*.72+n*.06,top-1.4,n,10.5,.95,'Fælles Akutmodtagelse',0)
    flatroof(M,p,G+8.3,.6);u=np.array([.9976,-.066]);v=np.array([.066,.9976]);c=np.array([-468.,-1428.])
    # saw-tooth roof light over the middle
    for k in range(4):
        o=c+u*(k*6.4-9.6);h=3.6;P=lambda x,y,z:(*(o+u*x+v*y),G+8.3+z);A=[P(-3.2,-9,0),P(3.2,-9,0),P(1.2,-9,h),P(-3.2,9,0),P(3.2,9,0),P(1.2,9,h)];K=(70,72,76)
        M.quad('metalroof',A[0],A[2],A[5],A[3],K) if 0 else M.quad('metalroof',A[3],A[0],A[2],A[5],K);M.quad('glassroof',A[1],A[4],A[5],A[2],(120,140,156));M.add('metalroof',[A[0],A[1],A[2]],[(0,1,2)],[(0,0),(6,0),(4,4)],K);M.add('metalroof',[A[4],A[3],A[5]],[(0,1,2)],[(0,0),(6,0),(4,4)],K)
    plant(M,c+v*14,u,26,5,G+8.3,2.2,(170,174,176),hero);plant(M,np.array([-462,-1446]),u,8,5,G+8.3,2.4,(170,174,176),hero)
    # two black canopies: walk-in entrance and ambulance hall
    for (x0,x1,n0,n1),t in(((-519,-508.9,-1424.5,-1412.),'Skadestue + Lægevagt'),((-522.5,-509.4,-1397.,-1377.),'Ambulancer')):
        cx=np.array([(x0+x1)/2,(n0+n1)/2]);W,D=x1-x0,n1-n0;K=(46,50,58);g=float(dtm(x0,(n0+n1)/2));bx(M,'metal',cx,u,v,W,D,G+3.7,G+4.9,K,True)
        for a,b_ in((-1,-1),(-1,1),(-1,0)):
            q=cx+u*(W/2-.35)*a+v*(D/2-.35)*b_;bx(M,'metal',q,u,v,.45,.45,g-.4,G+3.7,K)
        if hero: sign(s,cx-v*(D/2+.02),G+4.0,-v,min(W*.85,6.5),.6,t);sign(s,cx-u*(W/2+.02),G+4.0,-u,7.4,.66,t);[bx(M,'frame',cx+u*i*W*.25+v*j*D*.28,u,v,1.2,.25,G+3.66,G+3.7,(252,250,240),True) for i in(-1,0,1) for j in(-1,0,1)]
    for q,d,n in entrances(s,p): portal(s,M,q,d,n,max(G-.2,float(dtm(*(q+n))))+.05,3.4,2.7,hero=hero,canopy=False)
    if hero: # name post by the road, silver tanks at the south-east corner
        q=np.array([-533.,-1426.]);g=float(dtm(*q));bx(M,'cladding',q,v,u,1.9,.28,g-.2,g+4.2,(214,216,218));[sign(s,q-u*.15+v*0,g+3.3-k*.42,-u,1.6,.34,t,0) for k,t in enumerate(('OUH','Odense','Universitetshospital','Indgang 63-65'))];[sign(s,q+u*.15,g+3.3-k*.42,u,1.6,.34,t,0) for k,t in enumerate(('OUH','Odense','Universitetshospital','Indgang 63-65'))]
        for k in range(3): post(M,np.array([-456.+k*2.1,-1457.4]),.85,G-.3,G+6.2,(196,200,202))
def post(M,c,r,z0,z1,col,r1=None,k=14,mat='cladding',cap=True):
    """round column or chimney"""
    r1=r if r1 is None else r1;t=np.linspace(0,2*math.pi,k+1);P=[];N=[];U=[]
    for x in t: o=np.array([math.cos(x),math.sin(x)]);P+=[(*(c+o*r),z0),(*(c+o*r1),z1)];N+=[(*o,0)]*2;U+=[(x*r,z0),(x*r,z1)]
    M.add(mat,P,[f for i in range(k) for f in((2*i,2*i+2,2*i+3),(2*i,2*i+3,2*i+1))],U,col,np.array(N))
    if cap: M.add(mat,[(*c,z1)]+[(*(c+np.array([math.cos(x),math.sin(x)])*r1),z1) for x in t],[(0,i+1,i+2) for i in range(k)],[(0,0)]*(k+2),col)
# ---------- skywalk ----------
def skywalk(s,b,M,hero):
    """glass bridge on first-floor level; the path runs below it"""
    A,B=np.array([-484.6,-1378.6]),np.array([-455.,-1364.2]);C=np.array([-454.2,-1358.9]);z=14.1+4.35;h=3.1
    for a,e in((A,B),(B,C)):
        L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]]);m=(a+e)/2;w=3.3;bx(M,'metal',m,d,n,L+.4,w,z-.45,z,(92,112,150),True);bx(M,'metal',m,d,n,L+.4,w+.2,z+h,z+h+.28,(120,138,168),True)
        for sg in(1,-1):
            o=a+n*sg*w/2;dd,nn,oo=(d,n,o) if sg>0 else (-d,-n,o+d*L);wq(M,'railglass' if hero else 'glassroof',oo,dd,nn,0,L,z,z+h,(150,196,206))
            if hero:
                k=max(1,round(L/2))
                for i in range(k+1): bx(M,'metal',oo+dd*i*L/k,dd,nn,.09,.1,z,z+h,(110,132,168))
                for y in(.95,2.2): trim(M,'metal',oo+dd*L/2,dd,nn,L,.08,z+y,z+y+.07,(110,132,168),False)
                for i in range(k): u0,u1=(i,i+1) if i%2 else (i+1,i);beam(M,'metal',(*(oo+dd*u0*L/k-nn*.3),z+.1),(*(oo+dd*u1*L/k-nn*.3),z+h-.1),.07,(214,218,218))
    for q in SKYPOSTS:
        q=np.array(q);g=float(dtm(*q))
        for o in((-1,-1),(1,-1),(1,1),(-1,1)): bx(M,'metal',q+np.array(o)*.55,(1,0),(0,1),.16,.16,g-.3,z-.4,(206,208,206))
        for i in range(3): y=g+.3+i*1.2;[beam(M,'metal',(*(q+np.array(p)*.55),y),(*(q+np.array(r)*.55),min(y+1.2,z-.5)),.07,(206,208,206)) for p,r in(((-1,-1),(1,-1)),((1,1),(-1,1)),((1,-1),(1,1)),((-1,1),(-1,-1)))]
SKYPOSTS=[(-480.5,-1376.6),(-460.5,-1366.9)]
# ---------- parking house ----------
def phus(s,b,M,hero):
    """five decks behind white and grey louvre panels with dark openings, climbers, glass stair tower with coloured panes on the north side"""
    G=b.zhi;z0=b.z-.5;p=orient(b.p.simplify(.4));fh=2.95;nf=5;top=G+nf*fh+1.6;W1,G1=(232,234,234),(138,134,130)
    for e,(a,d,n,L) in enumerate(edges(p)):
        north=n[1]>.9 and L>30;tw=(L*.36,L*.36+11.5) if north else None;m=max(1,round(L/2.7));w=L/m;cw=0
        for k in range(m):
            x0,x1=k*w,(k+1)*w
            if tw and x1>tw[0] and x0<tw[1]: continue
            g=rnd(e,(k+1)//3)<.5;lo=rnd(e,(k+2)//4,'l')<.4
            hole=int(rnd(e,k,'h')*7) if k%2 else 9
            for f in range(nf):
                z=G+f*fh;c=G1 if g and f>0 or lo and f<2 else W1;yy=(z if f else z0),z+fh
                if f==hole or f==hole-3 and k%4==1:
                    wq(M,'cladding',a,d,n,x0,x1,yy[0],z+.95,c);wq(M,'cladding',a,d,n,x0,x1,z+2.45,yy[1],c);wq(M,'metal',a,d,n,x0,x1,z+.95,z+2.45,(26,27,29),-.35)
                    if hero:
                        P=lambda x,y,o:(*(a+d*x+n*o),y);M.quad('cladding',P(x0,z+.95,0),P(x1,z+.95,0),P(x1,z+.95,-.35),P(x0,z+.95,-.35),(120,120,120));M.quad('cladding',P(x0,z+.95,0),P(x0,z+.95,-.35),P(x0,z+2.45,-.35),P(x0,z+2.45,0),(90,90,90));M.quad('cladding',P(x1,z+.95,-.35),P(x1,z+.95,0),P(x1,z+2.45,0),P(x1,z+2.45,-.35),(90,90,90))
                        trim(M,'metal',a+d*(x0+x1)/2+n*.0,d,n,w,.05,z+1.35,z+1.4,(60,60,62),False)
                else: wq(M,'cladding',a,d,n,x0,x1,*yy,c)
            wq(M,'railglass' if hero else 'cladding',a,d,n,x0,x1,G+nf*fh,top,(236,238,238))
            if hero: wq(M,'metal',a,d,n,x0,x0+.05,G+nf*fh,top,(200,202,204),.02)
        if hero:
            for z in np.arange(G+.5,G+nf*fh,.5):
                for u0,u1 in([(0,L)] if not tw else [(0,tw[0]),(tw[1],L)]): wq(M,'metal',a,d,n,u0,u1,z,z+.03,(150,151,152),.012)
        R=np.random.default_rng(e+3)
        for _ in range(int(L/5)): # climbing plants
            x=R.uniform(1,L-2.5);h=R.uniform(3,10.5)
            if tw and tw[0]-2.5<x<tw[1]+.5 or h<4: continue
            y=G-.1;w0=R.uniform(1.2,2.6)
            while y<G+h: 
                q=1-((y-G)/h)**2;l=x+R.uniform(-.35,.35);ww=max(.4,w0*(.45+.55*q)*R.uniform(.7,1.2));wq(M,'hedge',a,d,n,max(.05,l-ww/2),min(L-.05,l+ww/2),y,y+(.85 if hero else 2.6),(255,255,225),.1+.05*R.random());y+=.8 if hero else 2.5
        if tw:
            x0,x1=tw;o=.9;aa=a+n*o;cols=[(70,118,140),(112,164,178),(152,142,102),(96,128,120),(58,100,128),(176,190,178),(84,140,160)];zt=top+1.3;k=12;wq(M,'metal',aa,d,n,x0,x1,zt-.25,zt,(190,194,196),.02)
            for i in range(k):
                y=G
                while y<zt-.3: h=R.uniform(1.6,4.5);h=min(h,zt-.3-y);u=R.random();wq(M,'glassroof',aa,d,n,x0+(x1-x0)*i/k,x0+(x1-x0)*(i+1)/k,y,y+h,cols[int(u*7)] if u<.97 else (222,160,84));y+=h
            for x,nn in((x0,-d),(x1,d)): q=a+d*x;r0,r1=(q,n) if nn@d<0 else (q+n*o,-n);wq(M,'glassroof',r0 if nn@d>0 else q,n if nn@d>0 else n,nn,0,o,G-.4,zt,(90,140,160)) if nn@d<0 else wq(M,'glassroof',q+n*o,-n,nn,0,o,G-.4,zt,(90,140,160))
            M.quad('felt',*[(*(a+d*x+n*y),zt) for x,y in((x0,o),(x1,o),(x1,-5),(x0,-5))][::1 if (d[0]*-n[1]+d[1]*n[0])>0 else -1],ROOF)
            if hero:
                for i in range(k+1): wq(M,'metal',aa,d,n,x0+(x1-x0)*i/k-.03,x0+(x1-x0)*i/k+.03,G,zt,(170,176,178),.03)
                portal(s,M,aa+d*(x1-2.2),d,n,G,2.2,2.3,canopy=False);sign(s,a+d*(L-2.4)+n*.08,G+8.6,n,1.9,2.4,'P',0);sign(s,a+d*(L-2.4)+n*.08,G+7.7,n,1.8,.7,'HUS',0);sign(s,a+d*2.6+n*.08,G+8.6,n,1.9,2.4,'P',0);sign(s,a+d*2.6+n*.08,G+7.7,n,1.8,.7,'HUS',0)
    M.flat('asphalt2',p,G+nf*fh,(255,255,255))
# ---------- smaller houses ----------
def laby(nf,fh=3.6,col=(222,221,216),pan=(122,136,164),mat='concrete',mod=1.75,lo=.9,sill=1.1,hi=2.75,every=5,rooms=True):
    """white concrete houses with long window strips (as entrance 216, 2023)"""
    def f(s,b,M,hero):
        G=b.zhi;z0=b.z-.6;E=G+nf*fh+.45
        for a,d,n,L in edges(b.p): facade(s,M,a,d,n,L,z0,E+.5,floors(G,nf,fh,lo,sill,hi),dict(mat=mat,col=col,pier=1.1,mod=mod,pan=pan,rec=.24,gap=lambda k,r:k%every==every-1,gc=pan),hero)
        flatroof(M,b.p,E,.5)
        for q,d,n in entrances(s,b.p): portal(s,M,q,d,n,max(G-.4,float(dtm(*(q+n))))+.05,hero=hero)
        if rooms and b.p.area>900:
            o=b.p.minimum_rotated_rectangle;e=max(edges(o),key=lambda e:e[3]);c=np.array(b.p.representative_point().coords[0]);r=b.p.buffer(-5);k=0
            for x in range(-3,4):
                q=np.array(o.centroid.coords[0])+e[1]*x*e[3]/8
                if r.contains(Point(q)) and k<4 and x%2: plant(M,q,e[1],8,4.5,E,2.,hero=hero);k+=1
    return f
def highrise(nf,h,skew=0.):
    """staff flats: slim light towers with a dark cap and window strips on the long sides"""
    def f(s,b,M,hero):
        G=b.zhi;z0=b.z-.5;E=G+h;fh=(h-.6)/nf;c=np.array(b.p.centroid.coords[0]);q=b.p
        for a,d,n,L in edges(q):
            side=abs(n[0])>.8 and L>9;wq(M,'cladding',a,d,n,0,L,z0,G+.05,(150,150,148))
            if not side: wq(M,'cladding',a,d,n,0,L,G+.05,E+.5,(214,214,212));hero and [wq(M,'metal',a,d,n,0,L,G+i*fh,G+i*fh+.03,(150,150,150),.01) for i in range(nf+1)];continue
            facade(s,M,a,d,n,L,G+.05,E+.5,[(G+i*fh+.75,G+i*fh+.75,G+i*fh+2.3) for i in range(nf)],dict(mat='cladding',col=(206,206,204),pier=1.,mod=2.1,pan=(84,88,94),rec=.12,gap=lambda k,r:k%3==2,gc=(92,96,102)),hero)
        flatroof(M,q,E,.5);a,d,n,L=max(edges(q.minimum_rotated_rectangle),key=lambda e:e[3]);bx(M,'metal',c,d,n,L*.45,4.5,E,E+2.9,(78,80,84))
    return f
def hoejhus(s,b,M,hero):
    """OUH Hoejhus beside the parking house; photos are taken from its stairs. Nine storeys ESTIMATED"""
    import copy
    hi=box(-468.5,-1560,-440,-1521.5)
    for q,f in[(k,highrise(9,26.5)) for k in parts(b.p,hi)]+[(k,laby(2,3.,rooms=False)) for k in parts(b.p,box(-500,-1600,-440,-1500),hi)]: c=copy.copy(b);c.p=q;f(s,c,M,hero)
def power(s,b,M,hero):
    """emergency power and boiler house; the white chimney with a dark top is in many photos, its height (74 m) is ESTIMATED"""
    G=b.zhi;z0=b.z-.5
    for a,d,n,L in edges(b.p): wq(M,'cladding',a,d,n,0,L,z0,G+9,(196,200,202));hero and [wq(M,'metal',a,d,n,0,L,z,z+.04,(150,154,156),.01) for z in np.arange(G+1,G+9,1)];hero and L>12 and [wq(M,'metal',a,d,n,x,x+2.6,G+.05,G+3.4,(110,122,136),.03) for x in np.arange(2,L-3,5.5)]
    flatroof(M,b.p,G+8.4,.6);c=np.array([-404.,-1138.]);post(M,c,1.9,G+8,G+46,(226,226,222),1.6,20 if hero else 10,'concrete',False);post(M,c,1.6,G+46,G+74,(84,82,82),1.4,20 if hero else 10,'concrete')
    if hero: [post(M,c,1.9-.3*(z-8)/38+.12 if z<46 else 1.62,G+z,G+z+.25,(150,150,150),None,20,'metal') for z in(20,33,46,60)]
    plant(M,c+np.array([-10,1]),np.array([.9976,-.066]),8,6,G+8.4,3,hero=hero)
def oldhospital(s,b,M,hero):
    """Sygehus for Odense Amt og By (1912): two storeys of red brick, tiled roofs and a tall white-edged gable with a clock over the west door"""
    G=b.zhi+.3;z0=b.z-.5;brickwing(s,M,orient(b.p),G,z0,2,hero,RED,3.9,.95,(170,110,88),6.4);E=G+.9+7.8
    W=[e for e in edges(b.p) if e[2][0]<-.9 and e[3]>20]
    if not W: return
    en=[q for q,d,n in entrances(s,b.p) if n[0]<-.9];a,d,n,L=min(W,key=lambda e:abs((np.array([-281,-1457])-e[0])@e[2]));c=np.array(en[0]) if en else a+d*min(max((np.array([-281,-1457])-a)@d,8),L-8);w=13.6;o=.55;ap=E+8.6;P=lambda x,z,y=0:(*(c+d*x+n*(o+y)),z)
    M.add('brick',[P(-w/2,z0),P(w/2,z0),P(w/2,E),P(0,ap),P(-w/2,E)],[(0,1,2),(0,2,4),(4,2,3)],[(-w/2,z0),(w/2,z0),(w/2,E),(0,ap),(-w/2,E)],RED)
    for sg in(-1,1):
        q=c+d*sg*w/2;r=(q,n) if sg<0 else (q+n*o,-n)
        wq(M,'brick',q if sg<0 else q+n*o,n if sg<0 else -n,d*sg,0,o,z0,E,RED) if sg>0 else wq(M,'brick',q,n,-d,0,o,z0,E,RED)
        T=[P(0,ap+.15,.25),P(sg*(w/2+.35),E-.2,.25),(*(c+d*sg*(w/2+.35)-n*9),E-.2),(*(c-n*9),ap+.15)];M.quad('tile',*(T if sg<0 else T[::-1]),(170,110,88));M.quad('tile',*(T[::-1] if sg<0 else T),(150,84,62))
        beam(M,'plaster',P(0,ap,.1),P(sg*w/2,E-.1,.1),.55,(240,239,234));bx(M,'plaster',c+d*sg*(w/2-.75)+n*(o+.1),d,n,1.3,.3,z0,E,(240,239,234));bx(M,'plaster',c+d*sg*(w/2-.75)+n*(o+.15),d,n,1.7,.5,E-.1,E+.55,(240,239,234))
    if hero:
        for i,zz in enumerate((G+1.75,G+5.65)):
            for x in(-3.9,0,3.9):
                if x or i: s.addwin(c+d*x+n*(o+.03),zz,n,1.5,2.3,0,(246,245,240),i)
        for x,z in((-2.9,E+1.),(2.9,E+1.),(0,E+4.3)): s.addwin(c+d*x+n*(o+.03),z,n,.95,1.,2,(246,245,240),3)
        g=float(dtm(*(c+n*2)));bx(M,'granite',c+n*(o+.15),d,n,3.1,.4,g,G+4.2,(176,172,162));s.addwin(c+n*(o+.37),G+.9,n,1.7,2.6,5,(96,58,42),1);bx(M,'granite',c+n*(o+1.6),d,n,4.2,2.8,g-.3,G+.85,(186,182,172));[bx(M,'granite',c+n*(o+3.2+i*.32),d,n,4.2,.36,g-.3,G+.6-i*.2,(186,182,172)) for i in range(4)]
        k=[(*(c+d*math.cos(t)*.95+n*(o+.1)),E+2.3+math.sin(t)*.95) for t in np.linspace(0,2*math.pi,17)[:-1]];m=(*(c+n*(o+.1)),E+2.3);M.add('metal',[m]+k,[(0,i+1,(i+1)%16+1) if d[0]*n[1]-d[1]*n[0]<0 else (0,i+1,(i+1)%16+1) for i in range(16)],[(0,0)]*17,(52,70,66))
        beam(M,'metal',(*(c+n*(o+.14)),E+2.3),(*(c+n*(o+.14)),E+3.05),.07,(226,196,110));beam(M,'metal',(*(c+n*(o+.14)),E+2.3),(*(c+n*(o+.14)+d*.5),E+2.1),.07,(226,196,110));sign(s,c+n*(o+.03),E+.1,n,7.6,.62,'SYGEHUS FOR ODENSE AMT OG BY',0)
def oldwing(nf,**k): return lambda s,b,M,hero:brickwing(s,M,orient(b.p),b.zhi+.2,b.z-.5,nf,hero,**k)
def front(s,b,M,hero):
    """low glass front beside the hotel; the register match (16 storeys) belongs to the tower"""
    G=b.zhi;z0=b.z-.5
    for a,d,n,L in edges(b.p): facade(s,M,a,d,n,L,z0,G+4.8,[(G+.3,G+.3,G+3.2)],dict(mat='cladding',col=WHITE,pier=.6,mod=2.2,pan=BLUE,rec=.12,ty=TALL),hero)
    flatroof(M,b.p,G+4.3,.5)
def garages(s,b,M,hero):
    """flat concrete garages with blue doors"""
    G=b.zhi
    for a,d,n,L in edges(b.p):
        wq(M,'concrete',a,d,n,0,L,b.z-.5,G+2.9,(186,182,172))
        if L>15 and n[1]<0: [(wq(M,'metal',a,d,n,x,x+2.5,G+.05,G+2.35,(112,140,176),.03)) for x in np.arange(.5,L-2.6,2.95)]
    flatroof(M,b.p,G+2.7,.2,(112,118,96))
SHEDS=(528105437,528105438) # mapped .6 m from the house wall, across the path between them
def shorter(p):
    """clear of the path: the long one is cut, the short one stands 2.6 m further north than mapped"""
    a,b,c,d=p.bounds;return p.intersection(box(a,b+2.6,c,d)) if d-b>4 else shapely.affinity.translate(p.intersection(box(a+1.5,b,c,d)),0,2.6)
def shed(s,b,M,hero): b.p=shorter(b.p);s.one(b,M,hero)
CUSTOM={**{i:shed for i in SHEDS},451948230:garages,MAIN:main_house,BLOCK:wards,38230004:hotel,237232106:fam,568674610:skywalk,254791428:phus,324292320:hoejhus,1390481563:power,293281409:front,105807788:oldhospital,
 126660711:laby(3,3.7),126660713:laby(2,3.8,(210,206,196)),125361636:laby(2,3.5),125361956:laby(2,3.6,pan=(104,112,120)),694637175:laby(2,3.6),126660709:laby(1,5.2,(200,200,196),lo=2.6,sill=2.8,hi=4.2),153974798:laby(1,3.6),435992482:laby(2,3.4),
 125361622:highrise(7,21.4),125361631:highrise(7,21.4),125361635:highrise(8,24.4),105807787:oldwing(2),105807870:oldwing(2,fh=3.6),125361630:oldwing(3),125361632:oldwing(3),125361633:oldwing(3),125361634:oldwing(3),239570892:oldwing(2,cap=3.6)}
OPEN={568674610,MAIN,*SHEDS}   # the bridge and the canopy over the drop-off are ridden under; the closed rest of the main building is added as solid in extra()
# ---------- outside ----------
def ambulance(M,c,a,z):
    """yellow van with a high box, chequers and blue lights"""
    d=np.array([math.cos(a),math.sin(a)]);n=np.array([d[1],-d[0]]);c=np.asarray(c,float);Y=(238,214,40);B=lambda x,y,sx,sy,z0,z1,col,m='metal':bx(M,m,c+d*x+n*y,d,n,sx,sy,z+z0,z+z1,col,z0<.6)
    B(-.6,0,4.1,2.05,.45,2.75,Y);B(1.9,0,1.0,1.95,.45,1.25,Y);P=lambda x,y,h:(*(c+d*x+n*y),z+h)
    M.quad('glassroof',P(2.15,.92,1.25),P(2.15,-.92,1.25),P(1.45,-.9,2.15),P(1.45,.9,2.15),(44,52,60)) if 0 else M.quad('glassroof',P(2.15,-.92,1.25),P(2.15,.92,1.25),P(1.45,.9,2.15),P(1.45,-.9,2.15),(44,52,60))
    for sg in(1,-1):
        T=[P(1.45,.93*sg,1.25),P(2.15,.93*sg,1.25),P(1.45,.91*sg,2.15)];M.add('glassroof',T,[(0,1,2)] if sg<0 else [(0,2,1)],[(0,0)]*3,(40,48,56));M.add('glassroof',T,[(0,2,1)] if sg<0 else [(0,1,2)],[(0,0)]*3,(40,48,56))
        dd,nn=(d,n) if sg>0 else (-d,-n);o=c+n*sg*1.035-dd*1.9-d*.6
        for i in range(8):
            for j in(0,1):
                if (i+j)%2: wq(M,'metal',o,dd,nn,i*.48,(i+1)*.48,z+.95+j*.3,z+1.25+j*.3,(36,84,160))
        for x in(-1.75,1.55): post_(M,c+d*x+n*sg*.88,d,n*sg,.36,.24,z+.36)
        B(-2.3,.75*sg,.35,.3,2.75,2.9,(50,110,230),'glassroof');B(-2.66,.85*sg,.05,.2,1.1,1.6,(190,36,30))
    B(1.2,0,.35,1.5,2.5 if 0 else 2.3,2.45,(50,110,230),'glassroof');B(2.42,0,.08,1.7,.55,.95,(40,42,44))
def post_(M,c,d,n,r,w,z):
    """wheel"""
    k=12;t=np.linspace(0,2*math.pi,k+1)[:-1];P=[(*(c+d*math.cos(x)*r+n*w/2),z+math.sin(x)*r) for x in t];F=[(0,i,i+1) for i in range(1,k-1)];N=np.cross(np.subtract(P[1],P[0]),np.subtract(P[2],P[0]));M.add('metal',P,F if N[:2]@n>0 else [f[::-1] for f in F],[(0,0)]*k,(28,29,31));M.add('metal',[(*(c+d*math.cos(x)*r*.55+n*(w/2+.01)),z+math.sin(x)*r*.55) for x in t],F if N[:2]@n>0 else [f[::-1] for f in F],[(0,0)]*k,(170,174,178))
def surf(osm):
    for o in osm: # indoor footway that leads from the street into the main building: an open entrance instead of a wall
        if o['id']==693406622 and o['type']=='way': o['t']['tunnel']='building_passage'
    R=[]
    for o in osm:
        if o['id']==987370666 and o['type']=='way': p=poly_of(o);R.append(('asphalt2',p.centroid.buffer(13)))
    return R
def rect(c,a,l,w):
    d=np.array([math.cos(a),math.sin(a)]);n=np.array([-d[1],d[0]]);return Polygon([np.asarray(c)+d*x*l/2+n*y*w/2 for x,y in((-1,-1),(1,-1),(1,1),(-1,1))])
def painted(P,M,pts,z=None):
    """flat marking that follows the ground"""
    pts=np.asarray(pts,float);h=P.g.h(pts[:,0],pts[:,1],True)+.13;u,v=pts[1]-pts[0],pts[2]-pts[0];e=u[0]*v[1]-u[1]*v[0];f=[(0,i,i+1) for i in range(1,len(pts)-1)];M.add('paint',np.c_[pts,h],f if e>0 else [q[::-1] for q in f],np.zeros((len(pts),2)),(240,240,236))
def extra(P,near,far):
    from surfaces import tkey
    B={b.id:b for b in P.bld.bs};m=B.get(MAIN)
    if m: P.solid.append(m.p.difference(DROP).difference(unary_union([l for l in P.bld.passages if l.distance(m.p)<1.5]).buffer(1.7)));P.solid+=[Point(-506.6,-1326).buffer(3.4)]+[Point(-504.4-.9976*x+.066*y,-1341.3+.066*x+.9976*y).buffer(.2) for x in(1.2,21.1) for y in(.7,9.,17.3)]
    for i in SHEDS:
        if i in B: P.solid.append(shorter(B[i].p))
    if 568674610 in B: P.solid+=[Point(q).buffer(.75) for q in SKYPOSTS]
    L=lambda p:near.get(tkey(p))
    # helipad west of the road: rings and H
    c=np.array([-590.1,-1373.1]);M=L(c)
    if M:
        for r0,r1,a0,k in((7.5,7.95,0,48),(11.6,11.85,0,64)):
            for i in range(k): t0,t1=2*math.pi*i/k,2*math.pi*(i+1)/k;painted(P,M,[c+np.array([math.cos(t),math.sin(t)])*r for r,t in((r0,t0),(r1,t0),(r1,t1),(r0,t1))])
        for x,y,w,h in((-1.5,0,.7,5),(1.5,0,.7,5),(0,0,2.4,.7)): painted(P,M,[c+np.array([x+i*w/2,y+j*h/2]) for i,j in((-1,-1),(1,-1),(1,1),(-1,1))])
        for i in range(16): t=i*math.pi/8;q=c+np.array([math.cos(t),math.sin(t)])*12.4;z=float(P.g.h(*q,True)[0]);post(M,q,.12,z,z+.28,(226,196,60),k=6,mat='metal')
        q=c+np.array([-14.5,9]);z=float(P.g.h(*q,True)[0]);bx(M,'metal',q,(1,0),(0,1),.1,.1,z,z+6.5,(200,202,204));beam(M,'fabric',(*q,z+6.3),(q[0]+2.1,q[1]+.5,z+6.0),.42,(236,110,40));P.solid.append(Point(q).buffer(.2))
    # ambulances: two in the hall, two waiting
    for (x,n),a in(((-514.6,-1381.5),3.08),((-514.9,-1386.6),3.08),((-515.3,-1392.2),3.08),((-528.5,-1379.8),1.5)):
        r=rect((x,n),a,5.6,2.5);M=L((x,n))
        if M and all(P.wl[i].distance(r)>1.25 for i in P.wt.query(r.buffer(1.3))): ambulance(M,(x,n),a,float(P.g.h(x,n,True)[0])+.1);P.solid.append(r)
    # arched shelters for bicycles south of the white block (photo), the name posts at the other main entrances
    # photo; exact places ESTIMATED
    d=np.array([-.998,.059]);n=np.array([-d[1],d[0]])
    for i in range(6):
        c=np.array([-372.,-1485.])+d*i*11;M=L(c);r=rect(c,math.atan2(d[1],d[0]),9.4,3.)
        if M is None or any(P.wl[j].distance(r)<1.3 for j in P.wt.query(r.buffer(1.4))) or not all(P.free(c+d*x+n*y,.3) for x in(-4.5,0,4.5) for y in(-1.3,1.3)): continue
        z=float(P.g.h(*c,True)[0])+.1;T=[math.pi*k/8 for k in range(9)];A=[(math.cos(t)*1.45,1.0+math.sin(t)*1.35) for t in T]
        for (y0,h0),(y1,h1) in zip(A,A[1:]):
            q=[(*(c+d*x+n*y),z+h) for x,y,h in((-4.5,y0,h0),(4.5,y0,h0),(4.5,y1,h1),(-4.5,y1,h1))];M.quad('railglass',*q,(206,222,224));M.quad('railglass',*q[::-1],(206,222,224))
            for x in(-4.5,-1.5,1.5,4.5): beam(M,'metal',(*(c+d*x+n*y0),z+h0),(*(c+d*x+n*y1),z+h1),.06,(226,228,228))
        for x in(-4.5,-1.5,1.5,4.5):
            for y in(-1.45,1.45): bx(M,'metal',c+d*x+n*y,d,n,.07,.07,z-.1,z+1.02,(226,228,228))
        for x in np.arange(-3.8,4,.95): P.put('pbike',c+d*x,math.atan2(n[1],n[0]))
        P.solid.append(r)
