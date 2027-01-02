"""Landmarks in the centre, modelled by hand: Odense Slot, Odense Teater, Brandts Klædefabrik, Gråbrødre Kloster, First Hotel Grand, Landsarkivet, Odense Adelige Jomfrukloster, Hovedpostbygningen.
Shapes: outlines from OpenStreetMap, heights from DHM Overflade, windows, doors and dormers counted and placed from Skråfoto 2025 and from photos with a free licence on Wikimedia Commons. No picture is copied.
All heights in this file are metres DVR90 unless a G (ground) is added."""
import math,numpy as np,shapely
from common import *
from meshio import tri
from landmarks import bx,trim,beam
PANED,DANNE,SASH,TALL,SHOP,DOOR,GDOOR,SQUARE,GOTHIC,GARAGE,W10,SINGLE,W12,GRID=range(14)
GL=(56,68,78);WH=(240,240,236);DK=(44,48,52)
A=lambda *p:np.array(p,float)
# ---------- helpers ----------
class Wl:
    """a wall from a to b, outside on the right hand (seen from outside: a left, b right)"""
    def __init__(s,a,b): s.a=A(*a);s.b=A(*b);s.L=float(np.linalg.norm(s.b-s.a));s.d=(s.b-s.a)/s.L;s.n=A(s.d[1],-s.d[0])
    def q(s,x,o=0): return s.a+s.d*x+s.n*o
    def pt(s,x,z,o=0): return (*(s.a+s.d*x+s.n*o),z)
    def face(s,M,mat,col,x0,x1,z0,z1,o=0):
        if x1-x0>.004 and z1-z0>.004: M.quad(mat,s.pt(x0,z0,o),s.pt(x1,z0,o),s.pt(x1,z1,o),s.pt(x0,z1,o),col,[(x0,z0),(x1,z0),(x1,z1),(x0,z1)])
    def poly(s,M,mat,col,p,o=0):
        """flat shape on the wall, p in (x,z)"""
        for g in polys(p):
            v,f=tri(g)
            if len(f): M.add(mat,[s.pt(*e,o) for e in v],f,v,col)
    def solid(s,M,mat,col,p,o0,o1):
        """shape standing out from the wall from o0 to o1, with its edges"""
        s.poly(M,mat,col,p,o1)
        for g in polys(p):
            g=ORI(g,1)
            for r in[g.exterior,*g.interiors]:
                c=np.array(r.coords)
                for u,v in zip(c,c[1:]): M.quad(mat,s.pt(*u,o0),s.pt(*v,o0),s.pt(*v,o1),s.pt(*u,o1),tuple(k*.94 for k in col))
    def bar(s,M,mat,col,x0,x1,z0,z1,o=.1,caps=True): trim(M,mat,s.q((x0+x1)/2,o/2),s.d,s.n,x1-x0,o,z0,z1,col,caps)
ORI=shapely.geometry.polygon.orient
def shp(o,m=0,far=False):
    """outline of an opening: r right-angled, a round arch, s flat arch, l pointed"""
    x0,x1,z0,z1=o['x']-o['w']/2-m,o['x']+o['w']/2+m,o['z']-(m if not o.get('dr') else 0),o['z']+o['h']+m;k=o.get('k','r');w=x1-x0;c=(x0+x1)/2
    if k=='r' or far and k=='s': return box(x0,z0,x1,z1)
    if k=='a': r=w/2;e=min(r,(z1-z0)*.8);N=10 if not far else 4;return Polygon([(x0,z0),(x1,z0)]+[(c+r*math.cos(t),z1-e+e*math.sin(t)) for t in np.linspace(0,math.pi,N+1)])
    if k=='s': f=w*.16;R=(w*w/4+f*f)/2/f;t0=math.asin(w/2/R);return Polygon([(x0,z0),(x1,z0)]+[(c+R*math.sin(t),z1-R+R*math.cos(t)) for t in np.linspace(t0,-t0,7)])
    h=w*.866;S=np.linspace(0,1,6 if not far else 3);r=[(c-w/2+math.sqrt(max(w*w-(h*t)**2,0)),z1-h+h*t) for t in S];return Polygon([(x0,z0),(x1,z0)]+r+[(2*c-p,y) for p,y in r[::-1][1:]])
def op(x,z,w,h,ty=PANED,fc=WH,k='r',rec=.14,**e): return dict(x=x,z=z,w=w,h=h,ty=ty,fc=fc,k=k,rec=rec,**e)
def row(xs,z,w,h,ty=PANED,fc=WH,k='r',rec=.14,**e): return [op(x,z,w,h,ty,fc,k,rec,**e) for x in xs]
def wall(s,M,hero,w,z0,top,mat,col,ops=(),far=True):
    """wall with openings. top: a height or a list of (x,z) for the upper edge from right to left"""
    P=box(0,z0,w.L,top) if not isinstance(top,(list,tuple)) else Polygon([(0,z0),(w.L,z0)]+list(top))
    ops=[o for o in ops if 0<o['x']<w.L]
    if not hero:
        thru=[shp(o,0,True) for o in ops if o.get('open')];P=P.difference(unary_union(thru)) if thru else P;w.poly(M,mat,col,P)
        for o in ops:
            if not o.get('open') and far and o['w']*o['h']>.5: w.poly(M,'glassroof' if o['ty'] not in(DOOR,'panel') else 'cladding',(GL if o['ty']!='panel' else o['fc']) if o['ty']!=DOOR else o['fc'],shp(o,0,o['k'] in'sr') if o['k'] in 'rs' else shp(o,0,True),.06)
        return
    w.poly(M,mat,col,P.difference(unary_union([shp(o) for o in ops]))) if ops else w.poly(M,mat,col,P)
    for o in ops:
        r=o['rec'];g=shp(o);c=np.array(ORI(g,1).exterior.coords);rc=o.get('rc') or tuple(v*.9 for v in col)
        for p,q in zip(c,c[1:]):
            if math.dist(p,q)>.01: M.quad(o.get('rm',mat),w.pt(*p),w.pt(*q),w.pt(*q,-r),w.pt(*p,-r),rc)
        if o.get('open'): continue
        if o['ty']=='panel': w.poly(M,o.get('pm','cladding'),o['fc'],g,-r)
        else:
            nx,ny=o.get('nx',1),o.get('ny',1);ww,hh=o['w']/nx,o['h']/ny
            for i in range(nx):
                for j in range(ny): s.addwin(w.q(o['x']-o['w']/2+ww*(i+.5),-r+.02),o['z']+hh*j,w.n,ww,hh,o['ty'],o['fc'],i*5+j,o.get('shop'))
        if o.get('sur'): # flat frame round the opening
            sc,sw=o['sur'];e=shp(o,sw);e=e.union(box(o['x']-o['w']/2-sw*1.5,o['z']+o['h']-.1,o['x']+o['w']/2+sw*1.5,o['z']+o['h']+sw)).union(box(o['x']-o['w']/2-sw*1.5,o['z']-sw*1.2,o['x']+o['w']/2+sw*1.5,o['z']+.12)) if o.get('ears') else e;w.solid(M,o.get('sm','plaster'),sc,e.difference(g),0,.035)
        if o.get('ring'): c2=shp(o,o['ring'][1]);w.solid(M,mat,o['ring'][0],c2.difference(shp(o)).intersection(box(-99,o['z']+(o['h']*.45 if o['k']!='r' else o['h']),999,999)),0,.05)
        if o.get('sill'): w.bar(M,'granite',o['sill'],o['x']-o['w']/2-.08,o['x']+o['w']/2+.08,o['z']-.1,o['z'],.12)
def roof(M,hero,Q,prof,e0=None,e1=None,mat='tile',col=(160,84,62),over=(0,0),ridge=None,soffit=(222,220,212),hips=None):
    """roof over four corners a,b,c,d (counter-clockwise, a->b and d->c are the long sides). prof: [(distance in from the long wall,height)], the last one is the ridge (half the width) or a flat top.
    e0,e1: None = open end (gable), else how far the end slope goes in for each metre of the side slope"""
    a,b,c,d=[A(*q) for q in Q];L=(np.linalg.norm(b-a)+np.linalg.norm(c-d))/2;W=(np.linalg.norm(d-a)+np.linalg.norm(c-b))/2
    def P(x,y,h): u,v=x/L,y/W;return (*((a*(1-u)+b*u)*(1-v)+(d*(1-u)+c*u)*v),h)
    def ins(t,e,o): return -o if e is None else t*e if t>0 else t
    R=[(t,ins(t,e0,over[0]),L-ins(t,e1,over[1]),h) for t,h in prof];s=0
    for (t,x0,x1,h),(T,X0,X1,H) in zip(R,R[1:]):
        k=math.hypot(T-t,H-h);U=[(x0,s),(x1,s),(X1,s+k),(X0,s+k)];half=abs(T-W/2)<.02
        [M.quad(mat,*q,col,[(float((A(*c[:2])-o)@v),s+(k if i>1 else 0)) for i,c in enumerate(q)]) for q,o,v in(([P(x0,t,h),P(x1,t,h),P(X1,T,H),P(X0,T,H)],a,(b-a)/np.linalg.norm(b-a)),([P(x1,W-t,h),P(x0,W-t,h),P(X0,W-T,H),P(X1,W-T,H)],c,(d-c)/np.linalg.norm(d-c)))]
        for e,xa,xb,sg in((e0,x0,X0,1),(e1,x1,X1,-1)):
            if e is None: continue
            q=[P(xa,W-t,h),P(xa,t,h),P(xb,T,H),P(xb,W-T,H)] if sg>0 else [P(xa,t,h),P(xa,W-t,h),P(xb,W-T,H),P(xb,T,H)];ke=math.hypot(abs(xb-xa),H-h);M.quad(mat,*q,col,[(0,s),(W-2*t,s),(W-t-T,s+ke),(T-t,s+ke)])
            if hero and hips: [beam(M,mat,P(xa,y0,h+.04),P(xb,y1,H+.04),.2,hips) for y0,y1 in((t,T),(W-t,W-T))]
        s+=k
    t,x0,x1,h=R[-1]
    if W/2-t>.05: M.quad('felt',P(x0,t,h),P(x1,t,h),P(x1,W-t,h),P(x0,W-t,h),(96,98,100))
    elif hero and ridge: beam(M,mat,P(x0,W/2,h+.03),P(x1,W/2,h+.03),.24,ridge)
    t,x0,x1,h=R[0]
    if hero and t<0 and soffit:
        for y0,y1,f in((t,.02,1),(W-.02,W-t,1)): M.quad('frame',P(x0,y1,h-.02),P(x1,y1,h-.02),P(x1,y0,h-.02),P(x0,y0,h-.02),soffit)
        if e0 is not None: M.quad('frame',P(.02,0,h-.02),P(.02,W,h-.02),P(t,W,h-.02),P(t,0,h-.02),soffit) if 0 else M.quad('frame',P(t,0,h-.02),P(t,W,h-.02),P(.02,W,h-.02),P(.02,0,h-.02),soffit)
        if e1 is not None: M.quad('frame',P(L-.02,0,h-.02),P(L-.02,W,h-.02),P(L-t,W,h-.02),P(L-t,0,h-.02),soffit)
        for y,sg in((t,-1),(W-t,1)): beam(M,'metal',P(x0,y+sg*.05,h-.04),P(x1,y+sg*.05,h-.04),.11,(112,118,116))
    return P
def dormer(s,M,hero,p,n,z,w,h,dp,kind='gable',mat='tile',col=(160,84,62),side=(232,232,228),fc=WH,ty=PANED,sm='plaster',ny=1,nx=1,oh=.12):
    """dormer; p front middle, n outward, z foot, dp how far its roof runs back"""
    W=Wl(A(*p)-A(-n[1],n[0])*w/2,A(*p)+A(-n[1],n[0])*w/2);L=W.L;m=L/2;r=w*.48
    for x,sg in((0,-1),(L,1)):
        q=[W.pt(x,z),W.pt(x,z,-dp),W.pt(x,z+h,-dp),W.pt(x,z+h)];M.quad(sm,*(q[::-1] if sg<0 else q),side) if 0 else M.quad(sm,*(q if sg>0 else q[::-1]),side)
    o=op(m,z+.1,w-.26,h-.18,ty,fc,rec=.05,nx=nx,ny=ny)
    if kind=='gable':
        wall(s,M,hero,W,z,[(L,z+h),(m,z+h+r),(0,z+h)],sm,side,[o]);B=dp+r*1.1
        for sg in(-1,1):
            e=m+sg*(m+oh);f=z+h-oh*.96;q=[W.pt(e,f,.14),W.pt(e,f,-dp),W.pt(m,z+h+r,-B),W.pt(m,z+h+r,.14)];M.quad(mat,*(q if sg>0 else q[::-1]),col,[(0,0),(dp,0),(dp,1),(0,1)] if 0 else None)
            if hero: beam(M,'frame',W.pt(e,f-.05,.12),W.pt(m,z+h+r-.05,.12),.09,(226,224,216))
    else:
        up=.22*dp if kind=='shed' else .05;wall(s,M,hero,W,z,z+h,sm,side,[o]);q=[W.pt(-oh,z+h,.16),W.pt(L+oh,z+h,.16),W.pt(L+oh,z+h+up,-dp-.8),W.pt(-oh,z+h+up,-dp-.8)];M.quad(mat,*q,col)
        if hero: W.bar(M,'metal',tuple(v*.8 for v in col),-oh,L+oh,z+h-.12,z+h+.01,.16)
def chim(M,hero,c,u,sx,sy,z0,z1,mat='plaster',col=(228,228,224),cap=(120,120,118)):
    u=A(*u)/np.linalg.norm(u);v=A(-u[1],u[0]);bx(M,mat,c,u,v,sx,sy,z0,z1,col)
    if hero: bx(M,mat,c,u,v,sx+.16,sy+.16,z1-.42,z1-.24,tuple(k*.93 for k in col),True);bx(M,'granite',c,u,v,sx+.2,sy+.2,z1,z1+.1,cap,True)
def quoins(M,w,x0,z0,z1,col,wd=.62,mat='plaster',side=1):
    """corner stones, long and short in turn; side 1: grows to the right of x0, -1 to the left"""
    k=0;z=z0
    while z+.3<z1: l=wd if k%2 else wd*.68;a,b=(x0,x0+l) if side>0 else (x0-l,x0);w.solid(M,mat,col,box(a,z,b,z+.36),0,.05);z+=.4;k+=1
def stepped(w,E,top,n,cw,tail=0):
    """upper edge of a crow-stepped gable, right to left: E eaves, top height of the middle step, n steps on each side, cw width of the middle step"""
    L=w.L+2*tail;sw=(L-cw)/2/n;sh=(top-E)/n;r=[]
    for i in range(n): x=w.L+tail-i*sw;r+=[(x,E+i*sh+(sh*.0)),(x,E+(i+1)*sh-(sh if 0 else 0))] if 0 else [(x,E+i*sh),(x-sw,E+i*sh)] if 0 else [(x,E+(i+.55)*sh),(x-sw,E+(i+.55)*sh)]
    r+=[((w.L+cw)/2,top),((w.L-cw)/2,top)];return r+[(w.L-x,z) for x,z in r[::-1][2:]]
def gabwall(s,M,hero,w,z0,E,top,n,cw,mat,col,ops=(),th=.55,cap=(150,78,60)):
    """crow-stepped gable with its back and the caps on the steps"""
    T=stepped(w,E,top,n,cw);wall(s,M,hero,w,z0,T,mat,col,ops);B=Wl(w.q(w.L,-th),w.q(0,-th));B.poly(M,mat,tuple(v*.95 for v in col),Polygon([(0,E-1),(w.L,E-1)]+[(w.L-x,z) for x,z in T[::-1]]))
    for (x0,y0),(x1,y1) in zip([(w.L,E-1)]+T,T+[(0,E-1)]):
        if abs(y0-y1)<.01:
            M.quad('granite' if 0 else mat,w.pt(x1,y0),w.pt(x0,y0),w.pt(x0,y0,-th),w.pt(x1,y0,-th),cap)
            if hero: bx(M,mat,w.q((x0+x1)/2,-th/2),w.d,w.n,abs(x0-x1)+.1,th+.12,y0,y0+.1,cap,True)
        else: q=[w.pt(x0,y0),w.pt(x0,y0,-th),w.pt(x1,y1,-th),w.pt(x1,y1)];M.quad(mat,*q,col) if y1>y0 else M.quad(mat,w.pt(x0,y1),w.pt(x0,y1,-th),w.pt(x0,y0,-th),w.pt(x0,y0),col) if 0 else M.quad(mat,w.pt(x0,y1,-th),w.pt(x0,y1),w.pt(x0,y0),w.pt(x0,y0,-th),col)
def flat(M,hero,Q,z0,z1,mat,col,rc=(96,98,100),par=.0,pc=(150,152,152)):
    """plain block with a flat roof (and a low edge)"""
    p=ORI(Polygon(Q),1);c=np.array(p.exterior.coords);[Wl(a,b).face(M,mat,col,0,math.dist(a,b),z0,z1+par) for a,b in zip(c,c[1:])];M.flat('felt',p,z1,rc)
    if par:
        q=p.buffer(-.3,join_style='mitre');M.flat('metal',p.difference(q),z1+par,pc)
        for r in polys(q): e=np.array(ORI(r,1).exterior.coords);[M.quad('felt',(*b,z1),(*a,z1),(*a,z1+par),(*b,z1+par),rc) for a,b in zip(e,e[1:])]
def glaz(M,hero,w,z0,z1,x0=0,x1=None,o=.0,sx=.9,sz=.9,col=(50,62,70),bar=(40,44,48),bw=.06):
    """curtain wall: glass with a grid of bars"""
    x1=w.L if x1 is None else x1;w.face(M,'glassroof',col,x0,x1,z0,z1,o)
    if not hero: return
    n=max(1,round((x1-x0)/sx));m=max(1,round((z1-z0)/sz))
    for i in range(n+1): x=x0+(x1-x0)*i/n;w.face(M,'metal',bar,max(x0,x-bw/2),min(x1,x+bw/2),z0,z1,o+.05)
    for j in range(m+1): z=z0+(z1-z0)*j/m;w.face(M,'metal',bar,x0,x1,max(z0,z-bw/2),min(z1,z+bw/2),o+.045)
def rail(M,p,q,h=1.0,n=None,col=(40,42,44)):
    p,q=A(*p),A(*q);L=np.linalg.norm(q-p);n=n or max(1,round(L/.9));beam(M,'metal',p+A(0,0,h),q+A(0,0,h),.05,col);beam(M,'metal',p+A(0,0,h*.5),q+A(0,0,h*.5),.03,col)
    for i in range(n+1): c=p+(q-p)*i/n;beam(M,'metal',c,c+A(0,0,h),.035,col)
def steps(M,w,x0,x1,z0,z1,n,dp=.32,col=(176,172,164)):
    """straight flight in front of a wall, highest step next to the wall"""
    for i in range(n): d=dp*(n-i);bx(M,'granite',w.q((x0+x1)/2,d/2),w.d,w.n,x1-x0,d,z0-.4 if i==0 else z0+(z1-z0)*i/n-.02,z0+(z1-z0)*(i+1)/n,col)
def lamp(M,w,x,z,col=(38,40,42)):
    p=w.q(x,.55);beam(M,'metal',w.pt(x,z+.5,0),(*p,z+.62),.05,col);bx(M,'metal',p,w.d,w.n,.26,.26,z+.5,z+.58,col,True);bx(M,'frame',p,w.d,w.n,.2,.2,z+.1,z+.5,(250,240,214),True)
# ---------- Odense Slot: white royal palace of 1720, four wings round a court ----------
SW=(234,235,232);SG=(158,166,174);TR=(158,86,64);HIP=(176,110,88);RB=(150,88,68)
def slot(s,b,M,hero):
    b.minh=9. # its gateways are made here
    G=13.35;z0=G-1.9
    o1,o2,o3,o4=(777.65,294.6),(786.6,252.4),(830.9,260.9),(830.1,302.1);i1,i2,i3,i4=(787.1,295.3),(794.7,263.8),(821.5,268.4),(821.0,300.6);n1,n2=(775.3,305.7),(829.9,314.3)
    E,Em,R,Rm=G+6.3,G+9.0,24.5,29.25
    SUR=dict(sur=(SG,.24),ears=1,sm='plaster');SS=dict(sur=((206,208,206),.1))
    wn=lambda xs,z,w=1.08,h=1.55,**k:row(xs,G+z,w,h,PANED,WH,**{**SS,**k})
    up=lambda w,z:None
    # main wing, garden front (north): 6 + 3 + 6 bays, middle part a little forward with a copper-covered pediment
    N=Wl(n2,n1);X=[3.8,7.1,10.45,13.8,17.1,20.5];Y=[36.8,40.15,43.5,46.9,50.3,53.75];k=dict(w=1.2,h=2.0,ty=PANED,**SUR)
    wall(s,M,hero,N,z0,Em,'plaster',SW,row(X+Y,G+1.45,**k)+row(X+Y,G+5.95,**k))
    def risalit(w,x0,x1,apex,rm,rc,north):
        F=Wl(w.q(x0,.4),w.q(x1,.4));L=F.L;m=L/2;dz=G+.35;O=row([m-3.8,m+3.8],G+1.45,**k)+row([m-3.8,m,m+3.8],G+5.95,**k)+[op(m,dz,1.5,2.75,'panel',(150,160,170),sur=(SG,.3),rec=.25)]
        wall(s,M,hero,F,z0,[(L,Em),(0,Em)],'plaster',SW,O);wall(s,M,hero,F,Em,[(m,apex)],'plaster',SW,[])
        for a,c in((w.q(x0,0),F.a),(F.b,w.q(x1,0))): Wl(a,c).face(M,'plaster',SW,0,.4,z0,Em)
        sl=(apex-Em)/m;back=w.q((x0+x1)/2,-6.2)-F.q(m);f=lambda x,z,o=0:F.pt(x,z,o)
        for sg in(-1,1):
            e=m+sg*(m+.45);zz=Em-.45*sl;q=[f(e,zz,.4),f(e,zz,-5.6),f(m,apex+.02,-6.6),f(m,apex+.02,.4)];M.quad(rm,*(q if sg>0 else q[::-1]),rc,[(0,0),(6,0),(6,m),(0,m)] if sg>0 else [(0,m),(6,m),(6,0),(0,0)])
            if hero: P=Polygon([(e,zz-.34),(e,zz+.02),(m,apex+.02),(m,apex-.34)]).buffer(0);F.solid(M,'plaster',(226,227,224),P,0,.38)
        if not hero: return
        F.bar(M,'plaster',(226,227,224),-.3,L+.3,Em-.42,Em-.1,.3);F.bar(M,'plaster',(226,227,224),-.4,L+.4,Em-.1,Em+.06,.42);F.solid(M,'plaster',SG,Point(m,Em+(apex-Em)*.4).buffer(.72,quad_segs=4).difference(Point(m,Em+(apex-Em)*.4).buffer(.45,quad_segs=4)),0,.05);F.poly(M,'glass' if 0 else 'glassroof',GL,Point(m,Em+(apex-Em)*.4).buffer(.45,quad_segs=4),.02)
        quoins(M,F,0,G+.9,Em-.5,SG);quoins(M,F,L,G+.9,Em-.5,SG,side=-1);F.bar(M,'granite',(140,142,142),0,L,z0,G+.7,.08)
        F.bar(M,'plaster',SG,m-1.35,m+1.35,dz+2.95,dz+3.2,.45);[F.bar(M,'plaster',SG,m+x-.18,m+x+.18,dz,dz+2.95,.16) for x in(-.95,.95)];steps(M,F,m-1.6,m+1.6,G-.1,dz,2)
        c=G+4.75;F.solid(M,'plaster',(214,216,216),Polygon([(m+.5*math.cos(t),c+.62*math.sin(t)) for t in np.linspace(0,2*math.pi,13)[:-1]]),0,.1);F.solid(M,'metal',(196,160,72),Polygon([(m-.2,c-.25),(m+.2,c-.25),(m+.24,c+.1),(m+.1,c+.32),(m-.1,c+.32),(m-.24,c+.1)]),.1,.14)
        for sg in(-1,1): F.solid(M,'copper',(44,92,72),Polygon([(m+sg*(.62+.1*math.sin(t*2)),c-.7+t*.9) for t in np.linspace(0,1.5,6)]+[(m+sg*(.78+.1*math.sin(t*2)),c-.7+t*.9) for t in np.linspace(1.5,0,6)]).buffer(0),0,.07)
    risalit(N,22.1,35.3,27.7,'copper',(138,172,152),True)
    if hero:
        quoins(M,N,0,G+.9,Em-.5,SG);quoins(M,N,N.L,G+.9,Em-.5,SG,side=-1)
        for u,v in((0,22.1),(35.3,N.L)): N.bar(M,'granite',(140,142,142),u,v,z0,G+.7,.06);N.bar(M,'plaster',(226,227,224),u,v,Em-.38,Em-.06,.28)
    S=Wl(i1,i4);S_=Wl((777.7,293.9),(830.1,302.1)) # court side of the main wing
    k2=dict(w=1.15,h=1.9);xs=[1.2,5.0,8.35];xe=[28.2,31.2];j=9.4
    wall(s,M,hero,S_,z0,Em,'plaster',SW,[o for x in xs+[25.2,28.2,31.4] for o in(op(j+x,G+1.45,1.15,1.9,**SS),op(j+x,G+5.95,1.15,1.9,**SS))]);risalit(S_,j+12.3,j+25.6 if 0 else j+23.4,27.0,'tile',TR,False)
    Wm=Wl(n1,(777.7,293.9));wall(s,M,hero,Wm,z0,Em,'plaster',SW,[op(x,G+z,1.1,1.95,*(('panel',(184,190,194)) if z<3 and x<5 else (PANED,WH)),sur=(SG,.1)) for x in(1.7,3.85,7.3,10.0) for z in(1.45,5.95)])
    Em_=Wl((830.1,302.1),n2);wall(s,M,hero,Em_,z0,Em,'plaster',SW,[op(x,G+z,1.1,1.95,sur=(SG,.1)) for x in(3.9,9.0) for z in(1.45,5.95)]+[op(1.8,G+1.45,1.1,1.95,sur=(SG,.1)),op(1.2,G+6.3,.6,1.0,SINGLE)])
    P=roof(M,hero,[n2,n1,(777.7,293.9),(830.1,302.1)],[(-.5,Em-.1),(1.0,Em+1.15),(6.1,Rm)],.85,.85,col=TR,hips=HIP,ridge=HIP)
    for x in(6.5,10,25.2,33.2,44.5,48): chim(M,hero,P(x,6.1,0)[:2],N.d,1.25 if x not in(6.5,) else .8,.85,Rm-.9,Rm+1.0)
    for x in(8.0,17.5,40.5,49.5): dormer(s,M,hero,N.q(x,-1.5),N.n,Em+1.35,1.05,1.05,1.5,mat='copper' if 0 else 'tile',col=TR)
    for x in(j+5.2,j+28.6): dormer(s,M,hero,S_.q(x,-1.5),S_.n,Em+1.35,1.05,1.05,1.5,col=TR)
    c=P(28.6,6.1,0)[:2];bx(M,'metal',c,(1,0),(0,1),.16,.16,Rm-.5,Rm+9.5,(236,236,232));bx(M,'metal',c,(1,0),(0,1),.3,.3,Rm+9.5,Rm+9.75,(206,170,80))
    # west wing along the King's Garden
    w=Wl(o1,o2);o=10.9;U=[13.9,16.7,19.4,22.1,24.8,27.4,30.1,33,35.9,38.8,41.7,45,48.2,51.4]
    wall(s,M,hero,w,z0,E,'plaster',SW,wn([x-11.3 for x in U],4.35)+wn([x-11.3 for x in(19.4,30.1,41.7,48.2,51.4)],.95)+[op(2.6,G+.1,1.0,2.1,DOOR,(120,134,146),sur=(SG,.12))])
    if hero: w.bar(M,'granite',(146,148,148),0,w.L,z0,G+.45,.05);[w.bar(M,'metal',(190,194,194),x-.06,x+.06,G,E,.12) for x in(.2,21,42.5)]
    for x in np.linspace(3.4,31.4,11): dormer(s,M,hero,w.q(x,-.95),w.n,E+.85,1.35,1.5,2.1,'shed','metalroof',(186,196,204),(200,206,210))
    cw=Wl(i2,i1);V=[2.3,5.45,8.6,11.7,14.8,17.9,21,24.1,27.2,30.3];wall(s,M,hero,cw,z0,E,'plaster',SW,wn(V,4.35)+wn(V[:-1],.95)+[op(30.3,G+.1,1.3,2.5,'panel',(160,168,174),sur=(SG,.3))])
    for x in(3.3,9.6,15.8,22,28): dormer(s,M,hero,cw.q(x,-1.2),cw.n,E+1.2,.85,.85,1.3,col=TR)
    pw=[(-.4,E-.1),(.9,E+.75),(4.45,R)];ext=lambda p,q,m:tuple(A(*p)+(A(*p)-A(*q))/np.linalg.norm(A(*p)-A(*q))*m)
    P=roof(M,hero,[ext(o1,o2,3.2),o2,i2,ext(i1,i2,3.2)],pw,col=TR,ridge=HIP)
    for x in(6.5,14,23,32,40): chim(M,hero,P(x,P.__closure__ and 4.45,0)[:2],w.d,1.05,.75,R-.7,R+1.0)
    # south wing with the gate
    w=Wl(o2,o3);gx,gt=22.55,G+3.05;X=[6,10.6,14.4,17.4,20.7,24.1,27.5,30.5,34.3,36.9]
    gate=lambda x:op(x,z0,3.1,gt+.55-z0,k='s',rec=.3,open=1,sur=((222,222,218),.35),dr=1)
    wall(s,M,hero,w,z0,E+.1,'plaster',SW,wn(X,4.45)+wn([6,8.1,10.6,14.4,16.4,18.6,26.4,28.5,30.5,34.3,36.9],1.0)+wn([26.4,30.5,34.3],-.35,1.0,.6)+[gate(gx)])
    ci=Wl(i3,i2);gi=14.35;wall(s,M,hero,ci,z0,E,'plaster',SW,wn([3,6.2,9.5,12.8,16.1,19.3,22.5,25.6],4.35)+wn([3,6.2,9.5,22.5,25.6],.95)+[gate(gi)])
    g0,g1,g2,g3=w.q(gx-1.55,-.3),w.q(gx+1.55,-.3),ci.q(gi-1.55,-.3),ci.q(gi+1.55,-.3)
    for a,c in((g0,g3),(g2,g1)): Wl(a,c).face(M,'plaster',(206,206,200),0,math.dist(a,c),z0,gt+.5)
    M.flat('plaster',Polygon([g0,g1,g2,g3]),gt+.5,(190,190,184),True)
    if hero:
        bx(M,'granite',w.q(gx-2.1,.5),w.d,w.n,.5,.5,G-.5,G+1.1,(168,166,160));bx(M,'granite',w.q(gx+2.1,.5),w.d,w.n,.5,.5,G-.5,G+1.1,(168,166,160));w.bar(M,'granite',(146,148,148),0,gx-1.9,z0,G+.35,.05);w.bar(M,'granite',(146,148,148),gx+1.9,w.L,z0,G+.35,.05)
        for x in(27.5,29.5,31.5,33.5,35.5): pass
    P=roof(M,hero,[o2,o3,i3,i2],[(-.4,E-.1),(1.0,E+.7),(5.1,R)],col=TR,ridge=HIP);chim(M,hero,P(11.5,5.1,0)[:2],w.d,1.0,.75,R-.7,R+1.0);chim(M,hero,o2+(A(*i2)-A(*o2))*.5+A(-.6,.8),w.d,1.0,.75,R-.9,R+1.0)
    for x in(8,17): dormer(s,M,hero,ci.q(x,-1.4),ci.n,E+1.3,.85,.85,1.3,col=TR)
    # east wing: white to the court, red brick outside
    w=Wl(o3,(830.2,283.7));wall(s,M,hero,w,z0,E,'brick',RB,[op(x,G+z,1.05,1.5,rec=.1) for x,z in((1.0,4.6),(5.6,1.2),(10.7,1.2),(10.7,4.6))]+[op(20.3,G+4.3,.9,2.1,DOOR,(230,230,226))]);w=Wl((830.3,290.7),o4);wall(s,M,hero,w,z0,E,'brick',RB,[op(x,G+z,1.05,1.5,rec=.1) for x,z in((4.2,1.2),(4.2,4.4),(8.5,1.2),(10.5,1.2))])
    cw=Wl(i4,i3);V=[1.7,4.75,7.9,11,14.1,17.2,20.3,23.4,26.5,29.6];wall(s,M,hero,cw,z0,E,'plaster',SW,wn(V,4.35)+wn(V[1:],.95)+[op(1.7,G+.1,1.2,2.4,'panel',(160,168,174),sur=(SG,.3))])
    P=roof(M,hero,[o3,ext(o4,o3,3),ext(i4,i3,3),i3],[(-.4,E-.1),(1,E+.8),(4.7,R)],col=TR,ridge=HIP)
    for x in(3.3,9.5,15.7,21.9,28): dormer(s,M,hero,cw.q(x,-1.2),cw.n,E+1.2,.85,.85,1.3,col=TR)
    # the link to Sankt Hans Kirke, with an arched passage
    sx=(826.0,284.0);w=Wl((830.2,283.7),(844.6,282.7));e=Wl((844.9,289.8),(830.3,290.7));El=G+6.1;px=12.3;ar=lambda x:op(x,z0,3.0,G+3.3-z0,k='a',open=1,rec=.5,ring=((176,112,88),.35),dr=1)
    wall(s,M,hero,w,z0,El,'brick',RB,row([1.1,3.35,5.6,7.85,10.1,12.3],G+4.3,1.0,1.4,rec=.08)+[ar(px)]);wall(s,M,hero,e,z0,El,'brick',RB,row([1.9,4.2,6.5,8.8,11.1],G+4.3,1.0,1.4,rec=.08)+[ar(e.L-px)])
    for a,c in((w.q(px-1.5),e.q(e.L-px+1.5)),(e.q(e.L-px-1.5),w.q(px+1.5))): Wl(a,c).face(M,'brick',RB,0,math.dist(a,c),z0,G+3.3)
    M.flat('brick',Polygon([w.q(px-1.5),w.q(px+1.5),e.q(e.L-px-1.5),e.q(e.L-px+1.5)]),G+3.3,RB,True);roof(M,hero,[(825.8,284.0),(844.6,282.7),(844.9,289.8),(826,291.0)],[(-.35,El-.1),(3.55,24.0)],col=TR,ridge=HIP)
    # the later wing to the south with its stair tower
    q=[(825.5,259.9),(828.4,228.3),(840.0,227.2),(836.9,262.5)];Es=G+6.5;w=Wl(q[0],q[1]);V=[1.1,4.3,8.0,11.7,15.3,19,22.7,26.4];wall(s,M,hero,w,z0,Es,'plaster',SW,wn(V,4.6)+wn(V[1:],1.2))
    for x in(7.5,11.7,16,20.3,24.5): dormer(s,M,hero,w.q(x,-.95),w.n,Es+.85,2.0,1.35,2.0,'shed','metalroof',(176,186,192),(196,202,206),nx=2)
    w=Wl(q[1],q[2]);wall(s,M,hero,w,z0,Es,'plaster',SW,wn([2.5,5.8,9],4.6)+wn([2.5,9],1.2)+[op(5.8,G+.1,1.4,2.4,DOOR,(150,158,162),sur=(SG,.15))])
    w=Wl(q[2],q[3]);V=[4,7.5,11.2,14.9,22.2,25.9,29.7,32.6];wall(s,M,hero,w,z0,Es,'plaster',SW,wn(V,4.6)+wn(V,1.2));T0,T1=16.4,20.6;t=Wl(w.q(T0,.25),w.q(T1,.25));Zt=27.7
    wall(s,M,hero,t,z0,Zt,'plaster',SW,[op(2.1,G+z,1.65,1.6,PANED,nx=2,sur=(SG,.1)) for z in(4.7,8.0,11.2)]+[op(2.1,G+.1,1.5,2.7,'panel',(104,116,126),sur=(SG,.12))]);c=w.q(18.5,-1.55)
    for a,d in((w.q(T1,.25),w.q(T1,-3.4)),(w.q(T1,-3.4),w.q(T0,-3.4)),(w.q(T0,-3.4),w.q(T0,.25))): Wl(a,d).face(M,'plaster',SW,0,math.dist(a,d),G,Zt)
    bx(M,'metalroof',c,w.d,w.n,4.7,4.1,Zt,Zt+.25,(150,158,162),True);hero and bx(M,'plaster',c,w.d,w.n,4.4,3.85,Zt-.5,Zt-.25,(222,224,222),True)
    for x in(5.5,9.5,13.3,23.6,27.2,31): dormer(s,M,hero,w.q(x,-.95),w.n,Es+.85,1.9,1.35,2.0,'shed','metalroof',(176,186,192),(196,202,206),nx=2)
    w=Wl(q[3],q[0]);wall(s,M,hero,w,z0,Es,'plaster',SW,wn([2.5],4.6)+wn([2.5],1.2));roof(M,hero,q,[(-.45,Es-.1),(5.8,25.0)],.8,.8,col=TR,hips=HIP,ridge=HIP)
# ---------- Odense Teater, 1914: red brick, round copper-covered gable with the relief by Niels Hansen Jacobsen ----------
TB=(172,100,76);TS=(206,196,178);SLT=(58,62,70);PAT=(126,148,140);CAP=(128,174,152);OFF=(206,196,180)
def teater(s,b,M,hero):
    G=13.3;z0=G-1.4;E=25.6;cu=(128,140,134)
    bw=lambda xs,z,w=1.2,h=1.7,ty=DANNE,**k:row(xs,G+z,w,h,ty,WH,**k)
    f0,f1=A(721.9,219.9),A(723.4,193.9);W=Wl(f0,f1) # west front line; the middle part stands 1.6 m forward
    w0,w1=5.3,20.9;F=Wl(W.q(w0,1.5),W.q(w1,1.5));m=F.L/2;P=F
    # side parts of the front with posters
    for a,c,px in((0,w0,2.7),(w1,W.L,2.6)):
        q=Wl(W.q(a),W.q(c));wall(s,M,hero,q,z0,E,'brick',TB,[op(q.L/2,G+.7,3.4 if q.L>4.6 else 2.8,1.5,SHOP,(40,38,38),rec=.12)])
        w=px;q.solid(M,'cladding',(62,104,150) if a else (186,150,140),box(w-1.4,G+6.4,w+1.4,G+10),0,.07)
        if hero: q.solid(M,'cladding',(236,232,222),box(w-1.2,G+6.6,w+1.2,G+7.1),.07,.08);q.solid(M,'cladding',(214,160,120),Point(w,G+8.6).buffer(.85,quad_segs=3),.07,.08);q.bar(M,'granite',TS,0,q.L,E-.55,E-.1,.3);q.bar(M,'granite',TS,0,q.L,E-1.5,E-1.25,.1);q.bar(M,'brick',tuple(v*.9 for v in TB),0,q.L,G+5.0,G+5.3,.1);q.bar(M,'granite',(150,140,130),0,q.L,z0,G+.5,.08)
    # middle: three doors, three tall arched windows between pilasters, frieze, segment gable
    doors=row([m-3,m,m+3],G+.5,2.0,3.5,DOOR,(70,46,36),'a',.8,ring=(tuple(v*.86 for v in TB),.45),dr=1);tall=row([m-3,m,m+3],G+6.5,1.8,4.3,TALL,WH,'a',.3,nx=2,ny=3,sill=TS) if 0 else [op(m+x,G+6.5,1.8,4.3,GRID,WH,'a',.3,ny=3,sill=TS) for x in(-3,0,3)]
    wall(s,M,hero,F,z0,E,'brick',TB,doors+tall)
    for a,c in((W.q(w0),F.a),(F.b,W.q(w1))): Wl(a,c).face(M,'brick',TB,0,1.5,z0,E)
    top=30.0;hw=F.L/2+.35 # gable: flat ends swung up into a round arch
    def arc(k,dz=0,sh=0): # k from -1 to 1
        y=abs(k);r=(1-(y/.74)**2)**.5 if y<.6 else None;h0=(1-(.6/.74)**2)**.5
        return (m+k*(hw-sh),E+.25+dz+(top-E-.25)*(r if y<.6 else h0*((1-y)/.4)**1.35))
    K=np.linspace(1,-1,25 if hero else 13);C=[arc(k) for k in K];inn=[arc(k*.9,-.95) for k in K];F.poly(M,'brick',TB,Polygon([(m-hw+.4,E),(m+hw-.4,E)]+[(x,max(z-.2,E)) for x,z in C[1:-1]]).buffer(0),0)
    Z=[(x,max(z,E+.3)) for x,z in inn];F.solid(M,'granite',TS,Polygon(C+Z[::-1]).buffer(0),-.3,.5)
    if hero: Z2=[(m+(x-m)*.955,max(z-.3,E+.3)) for x,z in C];F.solid(M,'granite',tuple(v*1.04 for v in TS),Polygon(C+Z2[::-1]).buffer(0),.5,.75)
    L_=Wl((730.1,206.9-7.7),(730.1,206.9+7.7));back=A(729.9,206.9)
    for (x0,y0),(x1,y1) in zip(C,C[1:]): # copper barrel running back into the slate roof
        q0,q1=(*(back-F.d*0+F.d*(x0-m)),y0),(*(back+F.d*(x1-m)),y1);M.quad('copper',F.pt(x0,y0,.75),q0,q1,F.pt(x1,y1,.75),cu)
    if hero:
        F.bar(M,'granite',TS,-.35,F.L+.35,E-.1,E+.32,.75);F.bar(M,'granite',TS,-.1,F.L+.1,E-.42,E-.1,.45);F.bar(M,'granite',TS,0,3.2,E-1.55,E-1.2,.2);F.bar(M,'granite',TS,F.L-3.2,F.L,E-1.55,E-1.2,.2);F.bar(M,'granite',TS,3.0,F.L-3.0,E-1.62,E-1.42,.3);F.bar(M,'brick',tuple(v*.9 for v in TB),0,F.L,G+5.1,G+5.45,.18);F.bar(M,'granite',(150,140,130),0,m-4.4,z0,G+.6,.1);F.bar(M,'granite',(150,140,130),m+4.4,F.L,z0,G+.6,.1)
        for x in(-4.5,-1.5,1.5,4.5): F.bar(M,'brick',TB,m+x-.36,m+x+.36,G+5.9,E-1.9,.22);F.bar(M,'granite',TS,m+x-.48,m+x+.48,E-1.9,E-1.5,.3);F.bar(M,'granite',TS,m+x-.45,m+x+.45,G+5.5,G+5.95,.3)
        for x in(-3,0,3): F.solid(M,'granite',TS,Polygon([(m+x-.5,G+11.05),(m+x,G+10.7),(m+x+.5,G+11.05),(m+x+.35,G+11.6),(m+x-.35,G+11.6)]),0,.3)
        for z in np.arange(G+1.0,G+5,.55): # rusticated ground floor
            for u,v in((0,m-4.5),(m+4.5,F.L)): F.face(M,'brick',tuple(c*.6 for c in TB),u,v,z,z+.05,.008)
        relief(M,F,m,E+.35);steps(M,F,m-4.6,m+4.6,G-.15,G+.5,4,.36)
        [lamp(M,F,m+x,G+2.6) for x in(-5.6,5.6)];s.signs.append([*F.q(m,.34),E-1.27,*F.n,5.4,.66,'ODENSE TEATER',0])
    def tower(c,u,wd,zb,zt,caps=True): chim(M,False,c,u,wd,wd,zb,zt,'brick',TB);bx(M,'copper',c,u,A(-u[1],u[0]),wd+.3,wd+.3,zt,zt+.18,CAP,True);prism(M,c,u,wd*.5,wd*.44,zt+.18,zt+1.0);prism(M,c,u,wd*.44,wd*.15,zt+1.0,zt+1.5)
    def prism(M,c,u,r0,r1,za,zb,n=8):
        t0=math.atan2(u[1],u[0])+math.pi/8;q=[(math.cos(t0+2*math.pi*i/n),math.sin(t0+2*math.pi*i/n)) for i in range(n+1)]
        for a,d in zip(q,q[1:]): M.quad('copper',(c[0]+a[0]*r0*1.08,c[1]+a[1]*r0*1.08,za),(c[0]+d[0]*r0*1.08,c[1]+d[1]*r0*1.08,za),(c[0]+d[0]*r1*1.08,c[1]+d[1]*r1*1.08,zb),(c[0]+a[0]*r1*1.08,c[1]+a[1]*r1*1.08,zb),CAP)
    u=W.d
    # front wing roof and the auditorium behind it
    q=[f0,f1,A(735.6,194.9),A(734.2,220.7)];roof(M,hero,q,[(-.5,E-.1),(6.15,30.0)],.9,.9,'slate',SLT,ridge=(90,94,100),hips=(84,88,94))
    Wl(f1,q[2]).face(M,'brick',TB,0,12.3,z0,E);Wl(q[3],f0).face(M,'brick',TB,0,12.3,z0,E);Wl(q[2],q[3]).face(M,'brick',TB,0,25.8,20,E)
    if hero: sd=Wl(f1,q[2]);[s.addwin(sd.q(x,.02),E-2.1,sd.n,.62,1.1,SINGLE,WH,int(x*9)) for c in(3.2,8.6) for x in(c-.75,c,c+.75)];sd.bar(M,'granite',TS,0,sd.L,E-.5,E-.1,.3)
    c=A(730.0,206.9);prism(M,c,u,.9,.95,29.6,30.3);prism(M,c,u,1.15,1.2,30.3,31.1);prism(M,c,u,1.2,.75,31.1,31.7);prism(M,c,u,.75,.1,31.7,32.3)
    roof(M,hero,[(729.9,200.0),(750.6,200.6),(750.0,214.9),(729.3,214.2)],[(0,26.2),(7.15,29.9)],None,None,'slate',SLT,ridge=(90,94,100))
    # stage tower with four copper-capped turrets
    q=[A(749.9,200.3),A(762.6,201.1),A(761.5,218.6),A(748.9,217.8)];Et=32.4;r=[A(*x) for x in q]
    for i,(a,d) in enumerate(zip(r,r[1:]+r[:1])):
        t=Wl(a,d);n=3 if i%2==0 else 5;xs=[t.L*(k+1)/(n+1) for k in range(n)];wall(s,M,hero,t,20,Et,'brick',TB,row(xs,Et-3.4,1.1,1.8,GRID,WH,rec=.2,sill=TS))
        if hero: t.bar(M,'granite',TS,-.2,t.L+.2,Et-.5,Et-.05,.3);[t.bar(M,'brick',TB,x-.25,x+.25,Et-4.6,Et-.5,.12) for x in[t.L*(k+.5)/(n+1) for k in range(n+1)]]
    roof(M,hero,[q[1],q[2],q[3],q[0]],[(-.45,Et-.1),(6.35,37.6)],.75,.75,'slate',SLT,ridge=(90,94,100),hips=(84,88,94))
    for p,d in zip(q,q[2:]+q[:2]): v=(d-p)/np.linalg.norm(d-p);tower(p+v*1.5,u,1.45,Et,Et+2.0)
    # lower roofs round the stage
    zl=20.6;el=A(767.2,198.4),A(766.1,222.3)
    roof(M,hero,[(767.0,196.6),(766.0,222.5),(748.5,221.6),(749.8,195.6)],[(-.35,zl-.1),(4.6,24.9)],1,1,'slate',SLT,hips=(84,88,94))
    a=Wl((767.0,196.9),(766.0,222.5));wall(s,M,hero,a,z0,zl,'brick',TB,bw([2.0,4.6,7.2],4.6)+bw([2.0,4.6,7.2],1.2)+bw([21.4,24],4.6)+bw([21.4,24],1.2),True)
    a=Wl((768.5,205.2),(767.7,216.9));wall(s,M,hero,a,z0,[(a.L,zl),(a.L/2,24.9-.5),(0,zl)],'brick',TB,bw([2.3,9.2],1.3)+[op(a.L/2,G+.1,1.9,2.6,GDOOR,(70,90,86)),op(a.L/2-.6,G+4.5,1.1,1.1,W10),op(a.L/2+.6,G+4.5,1.1,1.1,W10),op(a.L/2,G+7.4,3.2,1.6,TALL,DK,nx=2)]);[Wl(x,y).face(M,'brick',TB,0,math.dist(x,y),z0,zl) for x,y in(((766.7,205.1),(768.5,205.2)),((767.7,216.9),(766.2,216.8)))]
    roof(M,hero,[(762,204.8),(768.5,205.2),(767.7,216.9),(761.5,216.5)],[(-.4,zl-.15),(5.9,24.95)],None,None,'slate',SLT,(0,.4),ridge=(90,94,100))
    hero and [beam(M,'granite',a.pt(x,z,.35),a.pt(a.L/2,24.75,.35),.28,TS) for x,z in((-.4,zl-.3),(a.L+.4,zl-.3))]
    # street side (south): glass corner, pale stone office wall, glass joint, old brick gable, pale end block
    S=Wl((717.1,187.6),(769.6,191.1));zs=21.2;x0=9.9
    o=Wl(S.q(x0),S.q(31.1));V=[1.1+2.72*i for i in range(8)];k=dict(rec=.22,ty=SINGLE,fc=(70,74,76))
    wall(s,M,hero,o,z0,zs,'concrete',OFF,[op(x,G+z,.8,1.25,**k) for x in V for z in(2.35,5.35)]+[op(x+.0,G+.25,1.0,.55,**k) for x in V]);o.bar(M,'cladding',(236,234,228),0,24,zs-.1,zs+.55,.25)
    if hero: o.bar(M,'granite',(112,116,118),0,o.L,z0,G+.15,.1);[o.face(M,'concrete',tuple(v*.8 for v in OFF),0,o.L,z,z+.03,.006) for z in np.arange(G+1.6,zs-.3,.95)]
    M.flat('felt',Polygon([S.q(x0),S.q(34.1),S.q(34.1,-9),S.q(x0,-7)]),zs-.1,(104,104,102));glaz(M,hero,Wl(S.q(31.1,-.3),S.q(34.2,-.3)),G-.5,zs-.2,sx=.5,sz=.5)
    o=Wl(S.q(34.3,.15),S.q(46.5,.15));h=o.L/2;Eg=20.6;gt=24.7;wall(s,M,hero,o,z0,[(o.L,Eg),(h,gt),(0,Eg)],'brick',(182,112,86),bw([h-4.8,h-2.45,h,h+2.45,h+4.8],2.3,1.25,1.5,sill=TS)+bw([h-2.45,h,h+2.45],5.0,1.25,1.5,sill=TS)+bw([h-3.6,h-1.2,h+1.2,h+3.6],.3,1.0,.7)+[op(h,G+8.1,2.4,1.1,GRID,WH,'a',.15)])
    if hero: [o.solid(M,'granite',TS,Point(h+x,G+5.8).buffer(.38,quad_segs=3),0,.1) for x in(-4.8,4.8)];[beam(M,'granite',o.pt(x,Eg-.05,.22),o.pt(h,gt-.02,.22),.34,TS) for x in(-.3,o.L+.3)];[o.bar(M,'granite',TS,u_,v_,Eg-.35,Eg-.05,.3) for u_,v_ in((-.2,1.3),(o.L-1.3,o.L+.2))];o.bar(M,'granite',(112,108,104),0,o.L,z0,G+.2,.1)
    for p_,q_ in((o.b,o.q(o.L,-12)),(o.q(0,-12),o.a)): Wl(p_,q_).face(M,'brick',(172,104,80),0,12,z0,Eg)
    roof(M,hero,[o.q(o.L,0),o.q(o.L,-13),o.q(0,-13),o.q(0,0)],[(-.35,Eg-.12),(h,gt)],None,None,'slate',SLT,(.35,0),ridge=(90,94,100))
    glaz(M,hero,Wl(S.q(46.5,-.4),S.q(47.1,-.4)),G-.5,20.9,sx=.5,sz=.5);p=[S.q(47.1),S.q(52.6),A(769.1,197.6),A(763.6,197.2)];flat(M,hero,p,z0,20.9,'concrete',OFF,par=.35);o=Wl(p[0],p[1]);hero and [s.addwin(o.q(x,.03),G+z,o.n,.85,1.25,SINGLE,(70,74,76),int(x*5+z)) for x in(1.1,3.7) for z in(2.35,5.35)]
    if not hero: [o.face(M,'glassroof',GL,x-.42,x+.42,G+z,G+z+1.25,.05) for x in(1.1,3.7) for z in(2.35,5.35)]
    # glass corner to the south-west: curved front
    g=[A(727.2,188.3)]+[A(*p) for p in((717.1,187.6),(717.3,189.8),(718.3,191.3),(719.4,192.3),(719.8,193.9),(723.3,194.2))];zc=22.1
    curt(M,hero,[g[1],g[0]],G,zc);curt(M,hero,g[1:][::-1],G,zc);M.flat('felt',ORI(Polygon(g+[A(727,194.4)]).buffer(.25,join_style='mitre'),1),zc+.12,(116,120,116));M.flat('metal',ORI(Polygon(g+[A(727,194.4)]).buffer(.25,join_style='mitre'),1),zc,(60,62,62),True)
    Wl((727,194.4),(723.3,194.2)).face(M,'metal',(70,72,74),0,3.7,G,zc);Wl(g[0],(727,194.4)).face(M,'metal',(70,72,74),0,6,zs-.5,zc)
    # glass foyer to the north-west with the S-shaped front
    bz=[A(*p) for p in((714.1,230.8),(714.7,228.4),(715.2,226.3),(716.0,224.5),(717.0,223.3),(717.8,222.3),(718.0,220.2),(721.6,220.4))];curt(M,hero,bz[::-1][:0] or bz,G,zc)
    nb=[A(724.1,231.45),A(714.1,230.8)];curt(M,hero,nb,G,zc,(54,58,62));q=ORI(Polygon(bz+[A(723.5,220.5),A(724.1,231.45)]).buffer(.3,join_style='mitre'),1);M.flat('felt',q,zc+.12,(116,120,116));M.flat('metal',q,zc,(60,62,62),True)
    for a_,d_ in zip(np.array(q.exterior.coords),np.array(q.exterior.coords)[1:]): Wl(a_,d_).face(M,'metal',(66,70,72),0,math.dist(a_,d_),zc,zc+.12)
    # north part: brick below, leaning metal edge above, flat roofs with plant
    n0,n1=A(746.5,232.9),A(724.1,231.45);o=Wl(n0,n1);Zb=23.3;V=[2.6,5.5,7.5,9.5,12.3]
    wall(s,M,hero,o,z0,Zb,'brick',TB,bw(V,7.0,1.35,1.7)+bw([2.6,5.5,9.5,12.3],3.2,1.4,1.5)+[op(7.5,G+.3,1.3,4.4,GDOOR,WH)]);Wl((746.9,222),n0).face(M,'brick',TB,0,11,z0,Zb);Wl((724.1,231.4),(724.4,220.6)).face(M,'brick',TB,0,10.8,zc-1,Zb)
    roof(M,hero,[n0,n1,(724.7,221.0),(747.1,222.3)],[(-.7,Zb),(-.72,Zb+.35),(1.15,26.1)],1,1,'metalroof',(92,96,98));flat(M,hero,[(734.0,214.6),(747.5,215.4),(747.0,222.8),(733.6,222.0)],20,26.0,'brick',TB)
    for x,y,a_,d_,h_ in((739.5,224.6,4.5,1.6,1.5),(740.2,222.2,3.2,1.5,1.5),(738.6,219.6,3.6,2.0,1.7),(734,228.4,14,.6,.7),(742.2,226.5,.7,3.5,.7)): bx(M,'cladding',(x,y),W.n*-1,W.d,a_,d_,26.0,26.0+h_,(178,178,170))
    # south part over the offices
    roof(M,hero,[S.q(20.5,-1.0),S.q(33.3,-1.0),(749.6,202.0),(736.7,201.1)],[(-.6,23.3),(-.62,23.6),(1.3,26.15)],1,1,'metalroof',(112,106,100));o=Wl(S.q(20.3,-1.2),S.q(33.5,-1.2));glaz(M,hero,o,zs-.1,23.4,sx=1.6,sz=2);Wl((736.9,201),S.q(20.3,-1.2)).face(M,'metal',(84,86,88),0,11.5,zs-.1,23.4);bx(M,'cladding',(743,195),W.n*-1,W.d,5,2.2,26,27.1,(168,168,162))
    flat(M,hero,[(749.0,201.5),(749.9,190.2),(751,190.3),(750.5,201.5)],20,24.9,'metal',(84,86,88))
    # service building to the north-east
    q=[A(766.3,234.2),A(746.9,232.9),A(747.3,223.5),A(766.9,224.4)];zn=20.4;o=Wl(q[0],q[1]);wall(s,M,hero,o,z0,zn,'brick',(120,92,82),[op(8.4+1.22*i,G+z,.75,1.45,SINGLE,(214,216,214),rec=.1) for i in range(9) for z in(2.0,4.3,6.6) if 8.4+1.22*i<19])
    for a_,d_ in((q[3],q[0]),(q[1],q[2])): Wl(a_,d_).face(M,'concrete',(176,178,174),0,math.dist(a_,d_),z0,zn)
    M.flat('felt',ORI(Polygon(q),1),zn,(110,110,108));o.face(M,'metal',(196,204,206),0,19.4,zn,zn+1.3,-.9);o.face(M,'metal',(110,116,118),0,19.4,zn+.2,zn+1.2,-.85) if 0 else None;s.signs.append([*o.q(3.6,-.84),zn+.25,*o.n,5.4,.8,'ODENSE TEATER',0]) if hero else None
    for x,y,a_,d_,h_ in((752,229,5,4,2.0),(757.5,227,6,2,1.2),(762.8,226.8,1.8,1.8,1.6),(760.4,226.7,1.8,1.8,1.6)): bx(M,'cladding',(x,y),W.n*-1,W.d,a_,d_,zn,zn+h_,(150,160,166))
def curt(M,hero,pts,G,zt,col=(44,56,64)):
    """glass front on a dark base, points left to right seen from outside"""
    for a,b in zip(pts,pts[1:]):
        w=Wl(a,b)
        if w.L<.1: continue
        w.face(M,'metal',(76,80,84),0,w.L,G-1,G+1.5);glaz(M,hero,w,G+1.5,zt,sx=.75,sz=.75,col=col)
        if hero: w.bar(M,'metal',(66,70,72),0,w.L,G+3.0,G+3.5,.12);w.bar(M,'metal',(60,64,66),0,w.L,G+1.4,G+1.55,.1)
def relief(M,w,m,z):
    """the group in the gable: woman with lyre between two centaurs, clouds below (silhouettes, ESTIMATED from photos)"""
    C=(212,206,194);el=lambda x,y,a,b,r=0:shapely.affinity.rotate(shapely.affinity.scale(Point(0,0).buffer(1,quad_segs=3),a,b),r);at=lambda g,x,y:shapely.affinity.translate(g,m+x,z+y);ln_=lambda p,t:LineString([(m+x,z+y) for x,y in p]).buffer(t,quad_segs=2)
    cloud=[at(el(0,0,.42,.3),x,.28+.1*math.sin(x*3)) for x in np.arange(-3.2,3.3,.62)];w.solid(M,'granite',tuple(v*.96 for v in C),unary_union(cloud),0,.3)
    for sg in(-1,1):
        body=at(el(0,0,.85,.4,sg*-12),sg*1.45,1.35);torso=ln_([(sg*.85,1.6),(sg*.72,2.25)],.27);head=at(el(0,0,.2,.25),sg*.74,2.72);arm=ln_([(sg*.72,2.35),(sg*.42,2.75),(sg*.2,3.1)],.11);legs=[ln_([(sg*.95,1.2),(sg*.6,.9),(sg*.75,.45)],.12),ln_([(sg*1.1,1.1),(sg*1.0,.45)],.12),ln_([(sg*2.05,1.2),(sg*2.2,.8),(sg*1.95,.4)],.13),ln_([(sg*1.85,1.1),(sg*1.7,.4)],.13)];tail=ln_([(sg*2.2,1.5),(sg*2.5,1.1),(sg*2.45,.75)],.11);cape=ln_([(sg*.95,2.45),(sg*1.3,2.75),(sg*1.45,2.3)],.16)
        w.solid(M,'granite',C,unary_union([*legs,tail,cape]),0,.28);w.solid(M,'granite',C,unary_union([body,torso,head,arm]),0,.48)
        w.solid(M,'granite',C,unary_union([ln_([(sg*4.35,.15),(sg*4.3,.75)],.3),at(el(0,0,.18,.22),sg*4.2,1.2),ln_([(sg*4.3,.3),(sg*3.85,.5),(sg*3.8,.1)],.14)]),0,.45)
    w.solid(M,'granite',C,unary_union([ln_([(0,.6),(0,1.9)],.24),at(el(0,0,.17,.22),0,2.4),ln_([(0,2.0),(-.38,1.9),(-.42,2.35)],.09)]),0,.55);ly=ln_([(-.2,3.45),(-.26,3.05),(0,2.85),(.26,3.05),(.2,3.45)],.07);w.solid(M,'granite',C,ly.union(ln_([(-.28,3.4),(.28,3.4)],.05)),0,.4)
# ---- part two: shared pieces for houses of several wings ----
def wing(s,M,hero,Q,z0,E,R,mat,col,rm,rc,ops=(None,)*4,ends=(None,None),n=7,cw=1.3,up=.9,over=.35,ridge=None,hips=None,prof=None,cap=(150,78,60),ext=(0,0)):
    """a wing over corners a,b,c,d (counter-clockwise, a->b and d->c long). ops: openings for the walls a->b, b->c, c->d, d->a (None: no wall). ends (d->a, b->c): None open, 'g' plain gable, 's' crow-stepped gable, number hip"""
    Q=[A(*q) for q in Q];W=(np.linalg.norm(Q[3]-Q[0])+np.linalg.norm(Q[2]-Q[1]))/2;e=[None if x in(None,'g','s') else x for x in ends];w=[Wl(Q[i],Q[(i+1)%4]) for i in range(4)]
    d=(Q[1]-Q[0])/np.linalg.norm(Q[1]-Q[0]);Qr=[Q[0]-d*ext[0],Q[1]+d*ext[1],Q[2]+d*ext[1],Q[3]-d*ext[0]] # ext: the roof runs on into the neighbour roof
    P=roof(M,hero,Qr,prof or [(-over,E+.1-over*(R-E)/(W/2)),(W/2,R)],e[0],e[1],rm,rc,tuple(.25 if x=='g' else -.08 if x=='s' else 0 for x in ends),ridge=ridge or tuple(v*.9 for v in rc),hips=hips or tuple(v*.9 for v in rc))
    for i in range(4):
        o=ops[i];k=ends[0] if i==3 else ends[1] if i==1 else None
        if o is None: continue
        if k=='s': gabwall(s,M,hero,w[i],z0,E,R+up,n,cw,mat,col,o,cap=cap)
        elif k=='g': wall(s,M,hero,w[i],z0,[(w[i].L,E),(w[i].L/2,R-.05),(0,E)],mat,col,o)
        else: wall(s,M,hero,w[i],z0,E,mat,col,o)
    return w,P
def xroof(M,mat,col,w,x0,x1,E,top,dp,o=.3,lap=.2):
    """small roof across: ridge in the middle of x0..x1, running dp back from the wall"""
    m=(x0+x1)/2;h=(x1-x0)/2;sl=(top-E)/h
    for sg in(-1,1):
        e=m+sg*(h+lap);z=E-lap*sl;q=[w.pt(e,z,o),w.pt(e,z,-dp*.35),w.pt(m,top,-dp),w.pt(m,top,o)];M.quad(mat,*(q if sg>0 else q[::-1]),col,[(0,0),(dp*.35,0),(dp,h),(0,h)] if sg>0 else [(0,h),(dp,h),(dp*.35,0),(0,0)])
def pitch(L,p,m=1.3): n=max(1,int((L-2*m)/p)+1);return [L/2+(i-(n-1)/2)*p for i in range(n)]
# ---------- Brandts Klaedefabrik: cloth mill with five floors, now museum ----------
def brandts(s,b,M,hero):
    G=12.5;z0=G-1.5;o=A(411.5,-110.8);U=A(.7732,.6342);V=A(-.6342,.7732);q=lambda u,v:o+U*u+V*v;w=lambda u0,v0,u1,v1:Wl(q(u0,v0),q(u1,v1))
    SA=(184,172,154);YB=(206,184,146);RD=(152,88,64);ST=(166,155,138);FR=(152,158,158);WT=(236,236,230);RF=(84,87,90);AW=(24,92,72);GB=(206,210,208)
    def gr(xs,z,ww,h,**k): return row(xs,G+z,ww,h,GRID,FR,**{**dict(rec=.18),**k})
    # west block: sand-coloured render between tall pilasters
    def west(W,xs,low=True,lows=()):
        L=W.L;wall(s,M,hero,W,z0,35.3,'plaster',SA,gr(xs,5.9,2.0,2.8)+gr(xs,10.3,2.0,2.8)+gr(xs,14.7,2.0,2.7)+gr(xs,19,2.0,2.5,sur=None)+list(lows))
        if not hero: return
        W.bar(M,'plaster',(200,190,172),0,L,G+18.0,G+18.5,.32);W.bar(M,'plaster',(200,190,172),0,L,G+4.7,G+5.2,.28);W.bar(M,'metal',(70,74,76),-.05,L+.05,35.1,35.35,.14)
        mid=[(a+c)/2 for a,c in zip(xs,xs[1:])];[W.bar(M,'plaster',SA,x-.42,x+.42,G+5.2,G+18.0,.16) for x in[xs[0]-(xs[1]-xs[0])/2]*(xs[0]>1.9)+mid+[xs[-1]+(xs[1]-xs[0])/2] if .42<x<L-.42]
        for x in xs: [W.bar(M,'plaster',tuple(v*.93 for v in SA),x-1.0,x+1.0,G+z,G+z+.16,.06) for z in(5.74,10.14,14.54,18.84)]
    S=w(0,0,27,0);X=[2.2+3.25*i for i in range(8)];west(S,X,lows=row(X,G+.5,2.5,3.6,GRID,(70,78,76),rec=.2))
    N=w(27,22.6,3.8,22.6);west(N,pitch(N.L,3.25),lows=gr(pitch(N.L,3.25),1.0,2.0,2.8));West=w(0,18,0,0);west(West,pitch(18,3.3))
    M.flat('felt',Polygon([q(0,0),q(27,0),q(27,22.6),q(0,22.6)]),34.75,RF)
    if hero:
        for a,c in((S.b,S.a),(West.b,West.a),(N.b,N.a)): i=Wl(a,c);i.face(M,'plaster',(176,160,134),0,i.L,34.75,35.3,.3);M.flat('metal',Polygon([i.q(0),i.q(i.L),i.q(i.L,.3),i.q(0,.3)]),35.32,(96,98,98))
        for u,v,a,d,h in((6,14,1.3,2.3,.6),(9,14,1.3,2.3,.6),(12,14,1.3,2.3,.6),(15,14,1.3,2.3,.6),(18,14,1.3,2.3,.6)): bx(M,'glassroof',q(u,v),U,V,a,d,34.7,34.75+h,(214,218,214))
        for u,v,a,d,h,c in((22.5,17,3.4,3.6,3.0,(92,94,94)),(25.2,7,2.2,2.2,2.6,(96,92,86)),(17.5,19,5,1.6,1.3,(190,192,190)),(10,20,3,1.2,1.1,(190,192,190))): bx(M,'cladding',q(u,v),U,V,a,d,34.7,34.75+h,c,False)
        bx(M,'metal',q(15,9),U,V,.14,.14,34.7,39.5,(150,152,150))
    else: bx(M,'cladding',q(22.5,17),U,V,3.4,3.6,34.7,37.7,(92,94,94))
    T=[q(-2.5,18),q(3.8,18),q(3.8,25),q(-2.5,25)]
    for i in range(4): t=Wl(T[i],T[(i+1)%4]);wall(s,M,hero,t,z0 if i else 30,38.3,'plaster',SA,gr([t.L/2],6.4,1.0,1.7)+gr([t.L/2],10.8,1.0,1.7)+gr([t.L/2],15.2,1.0,1.7)+gr([t.L/2],20.4,1.0,1.6) if i in(2,3) else []);hero and t.bar(M,'metal',(70,74,76),-.05,t.L+.05,38.1,38.35,.12)
    M.flat('felt',Polygon(T),38.3,(104,104,84));bx(M,'metal',q(.6,21.5),U,V,.1,.1,38.3,46,(230,230,228))
    # low front building to the west with its rounded end
    an=[q(0,0),q(0,18),q(-2.5,18),A(395.4,-96.0),A(394.8,-98.0),A(395.1,-100.2),A(396.2,-101.8),A(408.3,-116.5),A(413.0,-112.7)];M.flat('felt',ORI(Polygon(an),1),17.4,(88,90,92))
    for a,c in zip(an[2:],an[3:]+an[:1]):
        t=Wl(a,c);wall(s,M,hero,t,z0,17.6,'plaster',SA,gr(pitch(t.L,2.6,1.2),1.0,1.9,2.5) if t.L>5 else []);hero and t.bar(M,'plaster',(200,190,172),-.05,t.L+.05,17.2,17.65,.16)
    # middle block: yellow brick with thin red courses
    F=dict(k='s',rec=.16,ring=(RD,.16))
    def mid(W,xs,rows,E,ty=GRID,bands=True):
        wall(s,M,hero,W,z0,E,'brick',YB,[op(x,G+z,1.35,h,ty,FR,**F) for x in xs for z,h in rows])
        if hero and bands:
            for z,h in rows:
                for d in(-.12,h*.5,h+.35,h+.9): W.bar(M,'brick',RD,0,W.L,G+z+d,G+z+d+.09,.018,False) if d not in(h*.5,) else [W.face(M,'brick',RD,a,c,G+z+d,G+z+d+.08,.012) for a,c in zip([0]+[x+.7 for x in xs],[x-.7 for x in xs]+[W.L])]
            W.bar(M,'brick',tuple(v*.92 for v in YB),0,W.L,E-.5,E-.12,.16);W.bar(M,'metal',(84,88,90),0,W.L,E-.12,E,.28)
    R4=((1.0,2.5),(5.3,2.5),(9.6,2.5),(13.8,2.4),(17.1,1.6));es,en,rv=34.3,31.8,10.5
    mid(w(57.7,22.6,27,22.6),pitch(30.7,3.05),R4,en);mid(w(27,.6,39.5,.6),pitch(12.5,2.9),((1,2.5),(5.3,2.5),(9.6,2.5),(13.8,2.4),(18.3,1.7)),es);mid(w(45.5,.8,53.2,.8),[1.4,3.9,6.3],((1,2.5),(5.3,2.5),(9.6,2.5),(13.8,2.4),(18.3,1.7)),es)
    pt=lambda u,v,z:(*q(u,v),z)
    M.quad('felt',pt(27,.3,es+.02),pt(57.7,.3,es+.02),pt(57.7,rv,38.0),pt(27,rv,38.0),(92,95,98));M.quad('felt',pt(57.7,22.9,en),pt(27,22.9,en),pt(27,18.5,34.6),pt(57.7,18.5,34.6),(84,84,70));M.quad('felt',pt(57.7,18.5,34.6),pt(27,18.5,34.6),pt(27,rv,38.0),pt(57.7,rv,38.0),(84,84,70))
    for u,f in((27,1),(57.7,0)):
        t=w(u,22.6,u,.6) if f else w(u,.6,u,22.6);pr=[(0,en),(4.1,34.6),(12.1,37.95),(22,es)];pr=pr if f else [(22-x,z) for x,z in pr[::-1]];t.poly(M,'brick',(150,118,92),Polygon([(0,31),(22,31)]+pr[::-1]))
    for u0,u1 in((31,44.5),(47.5,51.5)): # rooflight on the ridge, white frames
        for v0,v1,z_0,z_1 in((rv-1.2,rv+.9,38.3,39.3),(rv+.9,rv+3.1,39.3,38.0)):
            g=[pt(u0,v0,z_0),pt(u1,v0,z_0),pt(u1,v1,z_1),pt(u0,v1,z_1)];M.quad('glassroof',*g,(120,140,150))
            if hero:
                n=round((u1-u0)/1.1);[beam(M,'frame',A(*g[0])+(A(*g[1])-A(*g[0]))*i/n+A(0,0,.05),A(*g[3])+(A(*g[2])-A(*g[3]))*i/n+A(0,0,.05),.13,WT) for i in range(n+1)];[beam(M,'frame',A(*a)+A(0,0,.05),A(*c)+A(0,0,.05),.2,WT) for a,c in((g[0],g[1]),(g[3],g[2]))]
        t=w(u0,rv-1.2,u1,rv-1.2);t.face(M,'frame',WT,0,t.L,37.4,38.3);t=w(u1,rv+3.1,u0,rv+3.1);t.face(M,'frame',WT,0,t.L,36.4,38.0)
        for u,f in((u0,1),(u1,0)): t=w(u,rv+3.1,u,rv-1.2) if f else w(u,rv-1.2,u,rv+3.1);t.poly(M,'frame',WT,Polygon([(0,36.4),(4.3,37.4),(4.3,38.3),(2.2,39.3),(0,38)] if f else [(0,37.4),(4.3,36.4),(4.3,38),(2.1,39.3),(0,38.3)]))
    # stair tower in front
    T=[q(39.2,-2.9),q(45.6,-2.9),q(45.6,3.5),q(39.2,3.5)];r5=((1,2.1),(5.3,2.1),(9.6,2.1),(13.8,2.1),(18.1,1.6))
    for i in(0,1,3): mid(Wl(T[i],T[(i+1)%4]),[3.2] if i==0 else [1.5] if i==1 else [4.9],r5,34.6)
    roof(M,hero,T,[(-.3,34.5),(3.15,36.3)],1,1,'felt',(92,95,98),ridge=None);bx(M,'plaster',q(42.4,2.2),U,V,3.0,2.6,34.8,37.1,(176,150,112));bx(M,'felt',q(42.4,2.2),U,V,3.3,2.9,37.1,37.25,(92,95,98),True)
    if hero: [bx(M,'metal',q(42.0+i*.7,2.2),U,V,.4,.4,37.2,38.0,(80,84,86)) for i in(0,1)]
    # east wing: grey-brown render
    def east(W,xs,gnd=None,pil=True):
        wall(s,M,hero,W,z0,34.4,'plaster',ST,gr(xs,7.2,1.5,2.8)+gr(xs,11.5,1.5,2.7)+gr(xs,15.8,1.5,2.5)+gr(xs,20.1,1.3,1.0)+(gnd or []))
        if hero: W.bar(M,'plaster',(188,172,144),0,W.L,G+19.1,G+19.5,.2);W.bar(M,'metal',(84,88,90),0,W.L,34.2,34.45,.2);W.bar(M,'plaster',(188,172,144),0,W.L,G+5.0,G+5.4,.22);pil and [W.bar(M,'plaster',ST,x+1.52-.25,x+1.52+.25,G,G+19.1,.14) for x in xs[:-1]]
    a=w(69.4,-24.5,69.4,11);xs=pitch(a.L,3.05);east(a,xs,row(xs,G+.3,2.3,4.0,GRID,(70,78,76),rec=.25));a=w(53.2,1,53.2,-24.5);xs=pitch(a.L,3.05);east(a,xs,row(xs[1:6],G+.2,2.6,3.9,GRID,(60,66,64),rec=.4)+[op(xs[6],G+.1,1.6,2.6,DOOR,(30,62,46))],False);a=w(53.2,-24.5,69.4,-24.5);east(a,[2.4,8.1,13.8],[op(2.6,G+.2,2.6,3.2,GRID,(28,60,46)),op(8.1,G+.9,1.4,2.2,GRID,FR),op(13.8,G+.9,1.4,2.2,GRID,FR)],False)
    M.flat('felt',Polygon([q(53.2,-24.5),q(69.4,-24.5),q(69.4,11),q(53.2,11)]),34.4,(92,95,98));hero and [bx(M,'metal',q(*c),U,V,.8,.8,34.4,35.3,(190,192,190)) for c in((62,-12),(66,4),(57,-20))]
    # white museum building of the 1930s
    Gt=G+4.7;zt=34.2;f0,f1=A(454.5,-44.7),A(439.3,-53.9);Fr=Wl(f0,f1);L=Fr.L-2.0;sd=Wl(f1,A(441.8,-56.7));c0=Fr.q(L);c3=sd.q(2.0);cu=[c0+(Fr.b-c0)*(1-(1-t)**2)+(c3-Fr.b)*t*t for t in np.linspace(0,1,6)];Fm=Wl(f0,c0);rows=((Gt+2.0,2.7),(Gt+6.4,2.7),(Gt+10.8,2.6),(Gt+14.9,1.7));pw=3.35;bxs=[.55+pw/2+i*(pw+.42) for i in range(4)]
    DF=(54,58,60)
    wall(s,M,hero,Fm,Gt,zt,'plaster',WT,[op(x,z,pw,h,GRID,DF,rec=.3,nx=2) for x in bxs for z,h in rows if not(z<Gt+12 and x in bxs[1:3])]);
    Fm.solid(M,'cladding',(150,120,104),box(bxs[1]-pw/2-.1,Gt+.9,bxs[2]+pw/2+.1,Gt+14.2),0,.12)
    if hero: Fm.solid(M,'cladding',(196,160,138),Point((bxs[1]+bxs[2])/2,Gt+8).buffer(2.9,quad_segs=5),.12,.13);s.signs.append([*Fm.q((bxs[1]+bxs[2])/2,.16),Gt+1.6,*Fm.n,5.2,1.1,'BRANDTS',0])
    for a,c in list(zip(cu,cu[1:]))+[(c3,sd.b)]:
        t=Wl(a,c);z=Gt
        for zz,h in rows: t.face(M,'plaster',WT,0,t.L,z,zz);glaz(M,hero,t,zz,zz+h,o=-.12,sx=1,sz=.9,bar=DF);z=zz+h
        t.face(M,'plaster',WT,0,t.L,z,zt)
    for a,c in((A(458.2,-58.5),A(460.6,-56.9)),(A(460.6,-56.9),A(457.5,-52.2)),(A(457.5,-52.2),f0)):
        t=Wl(a,c);wall(s,M,hero,t,z0,zt,'plaster',(226,226,218))
        if hero: [t.face(M,'plaster',(204,204,198),0,t.L,z,z+.05,.012) for z in(Gt,Gt+4.2,Gt+8.6,Gt+13)]
    ring=[f0]+cu+[sd.b,A(458.2,-58.5),A(460.6,-56.9),A(457.5,-52.2)];po=ORI(Polygon(ring),1);M.flat('felt',po,zt,(104,104,98));M.flat('plaster',po,Gt,(214,214,208),True)
    if hero:
        for a,c in zip([f0]+cu,cu): Wl(a,c).bar(M,'plaster',(226,226,220),0,math.dist(a,c),zt-.3,zt+.05,.2) if math.dist(a,c)>.1 else 0
    gl=Wl(Fm.q(0,-1.9),Fm.q(L+.6,-1.9));glaz(M,hero,gl,G-.2,Gt,sx=1.55,sz=2.4,col=(44,54,60),bar=(70,72,72));t=Wl(gl.b,sd.b);glaz(M,hero,t,G-.2,Gt,sx=1.3,sz=2.4,col=(44,54,60),bar=(70,72,72))
    for x in(.35,4.35,8.0,11.7,15.3): bx(M,'plaster',Fm.q(x,-.35),Fm.d,Fm.n,.7,.7,z0,Gt+.02,WT)
    if hero: [Wl(gl.q(x),gl.q(x+2.0)).solid(M,'frame',(240,240,236),box(.2,G+.8,.6,G+2.8).union(Point(.8,G+2.25).buffer(.58,quad_segs=3)).union(Point(.9,G+1.4).buffer(.66,quad_segs=3)).difference(Point(.85,G+2.25).buffer(.25,quad_segs=3)).difference(Point(.9,G+1.4).buffer(.3,quad_segs=3)),.06,.09) for x in(1.2,5.0)];s.signs.append([*gl.q(10.2,.1),Gt-.9,*gl.n,2.6,.55,'BRANDTS',0])
    bx(M,'plaster',q(53.5,14.5),U,V,3.2,7,34.2,37.3,(150,146,130),True);bx(M,'felt',q(53.5,14.5),U,V,3.3,7.1,37.3,37.4,(100,100,92),True);hero and [bx(M,'glassroof',q(*c),U,V,1.4,3.4,34.2,35.3,(170,182,184)) for c in((60,16),(64,15))]
    # glass bays climbing the front to the square
    def bay(u0,u1,zb,zt,d,v=0,foot=False):
        t=w(u0,v-d,u1,v-d);zm=zt-min(2.0,(zt-zb)*.4);glaz(M,hero,t,G+zb,G+zm,sx=.95,sz=1.1,col=(104,126,136),bar=GB,bw=.08);r=[pt(u0,v-d,G+zm),pt(u1,v-d,G+zm),pt(u1,v,G+zt),pt(u0,v,G+zt)];M.quad('glassroof',*r,(128,148,156));M.flat('cladding',Polygon([q(u0,v-d),q(u1,v-d),q(u1,v),q(u0,v)]),G+zb,(196,198,194),True)
        for a_,f in((u0,1),(u1,0)):
            t2=w(a_,v,a_,v-d) if f else w(a_,v-d,a_,v);t2.poly(M,'glassroof',(104,126,136),Polygon([(0,G+zb),(d,G+zb),(d,G+zm),(0,G+zt)] if f else [(0,G+zb),(d,G+zb),(d,G+zt),(0,G+zm)]))
        if not hero: return
        n=round((u1-u0)/.95);[beam(M,'metal',A(*r[0])+(A(*r[1])-A(*r[0]))*i/n+A(0,0,.04),A(*r[3])+(A(*r[2])-A(*r[3]))*i/n+A(0,0,.04),.08,GB) for i in range(n+1)];[beam(M,'metal',A(*r[0])*(1-k)+A(*r[3])*k+A(0,0,.04),A(*r[1])*(1-k)+A(*r[2])*k+A(0,0,.04),.07,GB) for k in(0,.5,1)]
        for a_ in(u0,u1): [beam(M,'metal',pt(a_,v-d,G+z),pt(a_,v,G+z+(zt-zm if i else 0)),.08,GB) for i,z in((0,zb),(1,zm))]
    bay(13.3,26.6,6.2,11.2,2.2);bay(27,38.4,13.2,19.6,2.0,.6);bay(27,39.1,5.0,11.8,2.6,.6);glaz(M,hero,w(27,-1.2,39.1,-1.2),G-.2,G+5.0,sx=1.5,sz=2.4,col=(48,56,60),bar=(70,74,74));Wl(q(39.1,-1.2),q(39.1,.6)).face(M,'plaster',SA,0,1.8,G-1,G+5)
    for u0,u1 in((-1.8,2.3),(10.2,13.0),(20.2,26.5)): bay(u0,u1,0,4.7,2.5)
    for u0,u1 in((2.3,10.2),(13.0,20.2)): # green awnings
        r=[pt(u0,-2.2,G+2.9),pt(u1,-2.2,G+2.9),pt(u1,-.1,G+4.3),pt(u0,-.1,G+4.3)];M.quad('fabric',*r,AW);M.quad('fabric',*r[::-1],tuple(v*.7 for v in AW));hero and w(u0,-2.2,u1,-2.2).face(M,'fabric',AW,0,u1-u0,G+2.6,G+2.9)
    # the open steel lattice over the stage (silhouette from photos, spacing ESTIMATED)
    zz=lambda u:G+5.7+(u-31.5)*.17;nu,nv=5,7;du,dv=18.4/nu,24.5/nv;top=lambda i,j:pt(31.5+du*i,-1.4-dv*j,zz(31.5+du*i)+2.1);bot=lambda i,j:pt(31.5+du*(i+.5),-1.4-dv*(j+.5),zz(31.5+du*(i+.5)));c=(226,228,226)
    if hero:
        for i in range(nu+1):
            for j in range(nv+1):
                if i<nu: beam(M,'metal',top(i,j),top(i+1,j),.09,c)
                if j<nv: beam(M,'metal',top(i,j),top(i,j+1),.16,c)
                if i<nu and j<nv:
                    for a_,b_ in((0,0),(1,0),(0,1),(1,1)): beam(M,'metal',bot(i,j),top(i+a_,j+b_),.06,c)
                    if i<nu-1: beam(M,'metal',bot(i,j),bot(i+1,j),.08,c)
                    if j<nv-1: beam(M,'metal',bot(i,j),bot(i,j+1),.08,c)
        for i,j in((0,1),(3,1),(0,5),(3,5)):
            f=q(31.5+du*(i+1),-1.4-dv*(j+1));beam(M,'metal',(*f,G-.5),(*f,G+3.4),.2,c);[beam(M,'metal',(*f,G+3.3),bot(i+a_,j+b_),.11,c) for a_ in(0,1) for b_ in(0,1)]
    else:
        for i in range(nu+1): beam(M,'metal',top(i,0),top(i,nv),.3,c)
        for j in range(0,nv+1,2): beam(M,'metal',top(0,j),top(nu,j),.25,c)
    # glass bridges to the neighbours
    for a,c,wd,z_0,z_1,cl in((A(459.3,-53.9),A(467.6,-50.4),2.7,18.3,23.5,(96,150,142)),(A(474.8,-92.2),A(477.6,-99.5),2.3,22.9,26,(96,150,142))):
        d=(c-a)/np.linalg.norm(c-a);n=A(d[1],-d[0])*wd/2;r=[a+n,c+n,c-n,a-n]
        for i in(0,2): glaz(M,hero,Wl(r[i],r[i+1]),z_0,z_1,sx=1.2,sz=1.5,col=cl,bar=(70,92,90))
        M.flat('felt',ORI(Polygon(r),1),z_1,(110,112,108));M.flat('metal',ORI(Polygon(r),1),z_0,(110,116,114),True)
# ---------- Graabroedre Kloster: red brick wings round two courts, crow-stepped gables everywhere ----------
def graabrodre(s,b,M,hero):
    G=12.7;z0=G-1.6;BR=(165,97,76);DB=(140,80,62);TL=(166,88,62);SL=(86,86,88);SC=(190,120,94);RG=dict(ring=(DB,.18));fw=dict(ty=PANED,fc=(226,224,214))
    def ns(xs,z,w=1.15,h=1.7,k='s',**e): return row(xs,G+z,w,h,k=k,rec=.16,**{**fw,**RG,**e})
    def nic(x,z,w,h,k='l'): return op(x,G+z,w,h,'panel',(176,112,90),k=k,rec=.14,pm='brick',dr=1)
    def frieze(w,E,x0=0,x1=None):
        if not hero: return
        x1=w.L if x1 is None else x1;w.bar(M,'brick',BR,x0,x1,E-.5,E-.12,.18)
        for x in np.arange(x0+.3,x1-.2,.55): w.bar(M,'brick',DB,x-.1,x+.1,E-.75,E-.5,.15,False)
    def ties(w,z,xs):
        if hero: [w.bar(M,'metal',(44,44,44),x-.04,x+.04,z-.35,z+.35,.05,False) for x in xs]
    # the front building of 1872 to the south
    Q=[(757.0,-3.4),(798.1,15.1),(792.6,27.6),(751.4,9.0)];E=G+9.7;X=[2.9,8.0,13.2,18.4,26.7,31.9,37.1,42.2]
    f=ns(X,3.0,1.55,2.1)+ns(X,6.5,1.55,2.25)+[op(x+d,G+.25,.8,1.0,PANED,(226,224,214),'s',.14) for x in X for d in(-.5,.5)];side=ns([4.7,6.9,9.1],3.1,1.0,1.9)+ns([4.7,6.9,9.1],6.5,1.0,2.0)+ns([6.9],10.4,1.0,1.7,'a')+[nic(x,10.2,.6,2.0) for x in(4.6,9.2)]
    w,P=wing(s,M,hero,Q,z0,E,28.3,'brick',BR,'slate',SL,(f,[op(13.7-o['x'],o['z'],o['w'],o['h'],o['ty'],o['fc'],o['k'],o['rec'],ring=o.get('ring')) if 'pm' not in o else o for o in side],ns(pitch(45,5.1,3),3.0,1.4,2.0)+ns(pitch(45,5.1,3),6.5,1.4,2.1),side),('s','s'),n=8,cw=1.5,up=1.0)
    S=w[0];C=Wl(S.q(17.3,.35),S.q(27.8,.35));m=C.L/2;gabwall(s,M,hero,C,z0,E+.1,29.2,7,1.5,'brick',BR,ns([1.2+.0,9.3],6.5,1.2,2.2)+ns([m],6.4,1.9,2.4,'a')+ns([m-1.1,m+1.1],10.3,.75,1.5,'a')+[nic(x,10.2,.55,h,'a') for x,h in((m-2.6,1.3),(m+2.6,1.3))]+[nic(m,12.6,.7,2.2,'a')]+[op(m,G+1.25,2.0,2.9,DOOR,(92,60,40),'a',.55,ring=(DB,.3),dr=1)]+ns([1.3,9.2],3.0,1.1,2.1),.6)
    xroof(M,'slate',SL,C,0,C.L,E,28.35,7.2,0,.1);[Wl(a,c).face(M,'brick',BR,0,.35,z0,E+.3) for a,c in((S.q(17.3),C.a),(C.b,S.q(27.8)))]
    for x in(3.4,10.3,16.4,28.7,34.6,41.6): chim(M,hero,P(x,6.85,0)[:2],S.d,1.1,.75,27.4,30.2,'brick',(150,88,70),(96,92,88))
    if hero:
        frieze(S,E,0,17.3);frieze(S,E,27.8,45);S.bar(M,'brick',DB,0,17.2,G+2.3,G+2.55,.1);S.bar(M,'brick',DB,27.9,45,G+2.3,G+2.55,.1);S.bar(M,'granite',(146,142,134),0,17.2,z0,G+.15,.08);S.bar(M,'granite',(146,142,134),27.9,45,z0,G+.15,.08)
        for x in[(a+c)/2 for a,c in zip(X,X[1:]) if abs((a+c)/2-22.5)>2]: S.solid(M,'brick',DB,Point(x,G+5.8).buffer(.42,quad_segs=3).difference(Point(x,G+5.8).buffer(.26,quad_segs=3)),0,.06)
        C.solid(M,'brick',BR,Polygon([(m-1.7,G),(m-1.05,G),(m-1.05,G+4.3),(m+1.05,G+4.3),(m+1.05,G),(m+1.7,G),(m+1.7,G+4.7),(m,G+5.9),(m-1.7,G+4.7)]),0,.5);steps(M,C,m-1.9,m+1.9,G-.1,G+1.25,7,.3);[rail(M,C.pt(m+x,G+1.25,.4),C.pt(m+x,G,2.1),.95) for x in(-1.9,1.9)];s.signs.append([*C.q(m,.06),G+9.1,*C.n,1.9,.55,'1872',0])
    # the church wing, south gable with bell
    Q=[(803.6,26.4),(790.9,54.3),(782.1,50.3),(794.8,22.4)];wn=lambda xs:ns(xs,2.6,1.25,3.6,'l',ty=GOTHIC)
    w,P=wing(s,M,hero,Q,z0,19.6,25.0,'brick',BR,'tile',TL,(wn([3.6,7.9,12.2,16.5]),None,wn([27,22.5]),[op(4.85,G+2.4,1.5,4.2,GOTHIC,(226,224,214),'l',.3,ring=(DB,.25))]+[nic(x,z,.55,h) for x,z,h in((1.9,5.6,2.6),(3.2,7.6,3.0),(6.5,7.6,3.0),(7.8,5.6,2.6),(4.85,8.0,3.9))]),('s',None),n=6,cw=1.7,up=.8)
    c=w[3].q(w[3].L/2,-.3);d,n_=w[3].d,w[3].n
    for x in(-.62,.62): bx(M,'brick',c+d*x,d,n_,.38,.6,25.6,27.9,BR)
    bx(M,'brick',c,d,n_,1.65,.64,27.9,28.3,BR,True);bx(M,'brick',c,d,n_,1.0,.64,28.3,28.8,BR)
    if hero: bx(M,'metal',c,d,n_,.5,.5,26.6,27.2,(92,104,84),True);bx(M,'metal',c,d,n_,.3,.3,27.2,27.6,(92,104,84));beam(M,'metal',(*c,28.8),(*c,30.3),.07,(40,42,44));beam(M,'metal',(*(c-d*.4),29.8),(*(c+d*.4),29.8),.07,(40,42,44));[t.bar(M,'brick',BR,x-.3,x+.3,z0,G+4.6,.45) for t in(w[0],) for x in(1.5,5.8,10.1,14.4)];frieze(w[0],19.6,0,20.5)
    # middle wing between the courts
    Wn=lambda xs,z=2.3,h=1.7:ns(xs,z,1.15,h)
    w,_=wing(s,M,hero,[(766.7,30.1),(785.9,38.8),(780.6,50.4),(761.4,41.7)],z0,19.4,25.3,'brick',BR,'tile',TL,(Wn([3.2,6.2,9.2,12.2,15.5,18.9],4.75,1.4)+ns([3.4,7.4,11.4,15.4],1.0,2.2,2.8,'l',ty=GOTHIC),None,Wn(pitch(20.5,3.1),4.75,1.4)+Wn(pitch(20.5,3.1),1.6),[nic(6.4,7.5,.8,3)]+Wn([3.5],5.0)),('s',None),n=8,cw=1.3,ext=(0,4.2));frieze(w[0],19.4)
    w,_=wing(s,M,hero,[(742.7,24.8),(765.2,35.0),(761.4,43.4),(738.8,33.3)],z0,20.2,25.0,'brick',BR,'tile',TL,(Wn([2.6,5.8,9.2,12.5,15.1,21.8])+Wn([2.6,5.8,9.2,12.5,15.1,18.4,21.8],6.0,1.7)+[op(18.2,G+.2,1.6,2.9,DOOR,(92,60,40),'a',.35,ring=(DB,.25),dr=1)],None,Wn([3,6.5],5.5)+Wn([3,6.5],2.0),[nic(x,6.9,.6,h) for x,h in((1.9,2.6),(3.3,3.6),(6.0,3.6),(7.4,2.6))]+[nic(4.65,9.8,.9,.9,'r')]+Wn([2.9,6.4],2.4)),('s',None),n=6,cw=1.3);frieze(w[0],20.2);ties(w[0],G+5.1,(4.2,10.8,17))
    # west wing
    w,_=wing(s,M,hero,[(753.4,40.2),(748.3,51.3),(739.8,47.4),(744.9,36.0)],z0,18.4,23.9,'brick',BR,'tile',TL,(Wn(pitch(12,3.2,2),3.55,1.45)+Wn(pitch(12,3.2,2),1.0,1.6),None,Wn(pitch(12,3.1,1.6),3.55,1.45)+Wn(pitch(12,3.1,1.6),1.2,1.7),None),(None,None),ext=(4.4,2));frieze(w[2],18.4)
    w,_=wing(s,M,hero,[(752.7,51.7),(746.1,66.3),(733.8,60.8),(740.4,46.1)],z0,17.9,24.4,'brick',BR,'tile',TL,([],[nic(x,z,.6,h) for x,z,h in((2.6,5.0,2.2),(4.4,5.6,3.2),(9.1,5.6,3.2),(10.9,5.0,2.2))]+[op(6.75,G+9.1,1.3,1.3,'panel',(176,112,90),'a',.16,pm='brick',dr=1)]+Wn([2.9,10.6],1.3),Wn(pitch(16.1,3.1,1.6),3.35,1.4)+Wn(pitch(16.1,3.1,1.6),1.2,1.7),[]),('s','s'),n=9,cw=1.3,up=.8);frieze(w[2],17.9)
    B=Wl(w[1].q(5.2,1.2),w[1].q(8.3,1.2));[wall(s,M,hero,t,z0,G+5.6,'brick',BR,ns([t.L/2],1.6,1.1 if t.L>2 else .6,2.6,ty=W10 if t.L>2 else SINGLE)) for t in(B,Wl(w[1].q(4.3),B.a),Wl(B.b,w[1].q(9.2)))];t=[w[1].q(4.2,.05),B.a,B.b,w[1].q(9.3,.05)];M.flat('metalroof',ORI(Polygon(t),1),G+5.65,(140,146,146))
    # north wing with the clock gable to the court
    Q=[(748.0,49.6),(776.2,62.2),(772.3,71.0),(744.2,58.4)];w,_=wing(s,M,hero,Q,z0,18.6,23.8,'brick',BR,'tile',TL,(Wn(pitch(28,3.1,2),3.75,1.5)+Wn(pitch(28,3.1,2),1.1,1.9),None,Wn(pitch(28,3.1,2),3.75,1.5)+Wn(pitch(28,3.1,2),1.1,1.9),None),(None,None),ext=(1,4.6));frieze(w[0],18.6)
    for t,x,wd,ck in((w[0],14.8,6.0,1),(w[2],15.9,4.2,0)):
        C=Wl(t.q(x-wd/2,.3),t.q(x+wd/2,.3));tp=23.9 if ck else 21.9;gabwall(s,M,hero,C,z0,18.7,tp,5,1.1,'brick',BR,ns([wd/2-1.3,wd/2+1.3] if ck else [wd/2],3.75,1.1,1.5)+ns([wd/2-1.3,wd/2+1.3] if ck else [wd/2],1.1,1.1,1.9));xroof(M,'tile',TL,C,0,wd,18.6,tp-.8,4.5,0,.05);[Wl(a,c).face(M,'brick',BR,0,.3,z0,18.8) for a,c in((t.q(x-wd/2),C.a),(C.b,t.q(x+wd/2)))]
        if ck:
            g=Point(wd/2,20.4);C.solid(M,'frame',(238,236,226),g.buffer(.95,quad_segs=4),0,.08);hero and [C.solid(M,'metal',(30,32,34),LineString([(wd/2,20.4),(wd/2+x_,20.4+y_)]).buffer(.04),.08,.1) for x_,y_ in((.1,.72),(-.42,.25))]
    # wing north of the church, and the east wing with pale render
    w,_=wing(s,M,hero,[(791.3,53.3),(782.0,73.8),(772.4,69.5),(781.7,49.0)],z0,18.2,23.9,'brick',BR,'tile',TL,(Wn([6.5,9.7,12.9,16.1],3.55,1.45)+Wn([6.5,9.7,12.9,16.1],1.2),[nic(x,z,.6,h) for x,z,h in((2.2,5.6,2.3),(3.7,6.4,3.2),(6.8,6.4,3.2),(8.3,5.6,2.3))]+Wn([3,7.5],1.4)+Wn([5.25],7.6,2),[*Wn([10.5,13.7,17],3.55,1.45),*Wn([10.5,13.7,17],1.2)],None),(None,'s'),n=7,cw=1.3);frieze(w[0],18.2)
    YP=(214,190,140);w,_=wing(s,M,hero,[(793.5,44.6),(814.6,54.1),(809.5,65.2),(788.4,55.7)],z0,18.4,23.6,'plaster',YP,'tile',TL,(row(pitch(23,3.0,2.4),G+3.7,1.15,1.5,**fw,rec=.12,sill=(170,160,144))+row(pitch(23,3.0,2.4),G+1.1,1.15,1.7,**fw,rec=.12,sill=(170,160,144)),None,row(pitch(23,3.0,2),G+3.7,1.15,1.5,**fw,rec=.12)+row(pitch(23,3.0,2),G+1.1,1.15,1.7,**fw,rec=.12),None),(None,None),ext=(3.5,0))
    g=Wl((814.6,54.1),(809.5,65.2));gabwall(s,M,hero,g,z0,18.4,24.4,8,1.3,'brick',BR,Wn([3.2,6.1,9.0],3.9)+Wn([3.2,9.0],1.1)+Wn([6.1],7.0,1.5)+[nic(x,6.6,.6,2.4) for x in(3.8,8.4)]);hero and w[0].bar(M,'frame',(232,226,210),0,23,18.0,18.3,.2)
# ---------- First Hotel Grand, 1897: dark red brick with pale bands, two corner towers ----------
def grand(s,b,M,hero):
    G=12.2;z0=G-1;E=G+13.1;B1=(158,90,72);B2=(128,68,56);ST=(226,220,206);SL=(88,88,88);LD=(176,184,186);PL=(124,120,114);R=31.1
    g1=lambda xs,w=1.5:row(xs,G+1.75,w,2.4,DANNE,WH,'a' if 0 else 's',.2,ring=(ST,.14),sill=ST);g2=lambda xs,w=1.55:row(xs,G+5.9,w,2.6,DANNE,WH,'a',.22,ring=(ST,.15));g3=lambda xs,n=2:[op(x+(i-(n-1)/2)*.82,G+10.0,.68,1.9,SINGLE,WH,'a',.2,ring=(ST,.12)) for x in xs for i in range(n)]
    def trimw(w,x0=0,x1=None,keys=(),e=E):
        if not hero: return
        x1=w.L if x1 is None else x1;w.bar(M,'granite',PL,x0,x1,z0,G+.75,.1);w.bar(M,'plaster',ST,x0,x1,G+.75,G+1.0,.13);w.bar(M,'brick',B2,x0,x1,G+5.0,G+5.3,.1);w.bar(M,'plaster',ST,x0,x1,G+5.3,G+5.42,.12)
        if e>G+10: w.bar(M,'plaster',ST,x0,x1,G+9.55,G+9.75,.12)
        w.bar(M,'plaster',ST,x0,x1,e-.28,e,.4)
        for x in np.arange(x0+.25,x1-.1,.55): w.bar(M,'plaster',ST,x-.11,x+.11,e-.62,e-.28,.3,False)
        for x,z,ww in keys: # pale key stones and short bands beside the windows
            for sg in(-1,1): w.bar(M,'plaster',ST,x+sg*(ww/2+.28)-.2,x+sg*(ww/2+.28)+.2,z,z+.22,.06,False)
            w.bar(M,'plaster',ST,x-.14,x+.14,z+.75,z+1.25,.16,False)
    def front(w,xs,dbl,x1=None):
        al=xs+dbl;wall(s,M,hero,w,z0,E,'brick',B1,g1(al)+g2(al)+g3(xs)+g3(dbl,3));trimw(w,0,w.L,[(x,G+7.6,1.55) for x in al]+[(x,G+11.3,1.5 if x in xs else 2.4) for x in al])
        for x in al: hero and [w.bar(M,'plaster',ST,x+(i-1.5)*.38-.1,x+(i-1.5)*.38+.1,G+5.45,G+5.85,.1,False) for i in range(4)]
    def pdorm(w,x,wd=1.7,h=1.5,ty=DANNE): # dormer with a pale metal tent roof
        z=E+.55;f=Wl(w.q(x-wd/2,-.55),w.q(x+wd/2,-.55));wall(s,M,hero,f,z-.5,z+h,'metalroof',(112,122,128),[op(wd/2,z+.2,wd-.35,h-.35,ty,WH,rec=.06)])
        for a,c in((w.q(x-wd/2,-3.6),f.a),(f.b,w.q(x+wd/2,-3.6))): Wl(a,c).face(M,'metalroof',(112,122,128),0,3.05,z-.5,z+h)
        o=.22;q=[f.pt(-o,z+h,o),f.pt(wd+o,z+h,o),f.pt(wd+o,z+h,-3.2),f.pt(-o,z+h,-3.2)];t,t2=f.pt(wd/2,z+h+.95,-.75),f.pt(wd/2,z+h+.95,-3.2)
        M.quad('metalroof',q[0],q[1],t,t,LD);M.quad('metalroof',q[1],q[2],t2,t,LD);M.quad('metalroof',q[3],q[0],t,t2,LD)
    # east front to Jernbanegade
    e0,e1=A(725.0,37.4),A(720.8,65.9);w=Wl(e0,e1);front(w,[8.0,11.2,14.5,17.8,21.1],[3.5,25.8]);inn=w.n*-13;roof(M,hero,[e0,e1+w.d*.5,e1+w.d*.5+inn,e0+inn],[(-.3,E),(6.5,R)],None,None,'slate',SL,hips=(150,158,164),ridge=(150,158,164));[pdorm(w,x) for x in(3.7,8.0,12.4,16.8,21.2,25.5)]
    Wl(e0+inn,e0).face(M,'brick',B1,0,13,z0,E);Wl(e0+inn,e0).poly(M,'brick',B2,Polygon([(0,E),(13,E),(6.5,R-.05)]));c=Wl((708.9,47.3),(707.0,60.1));cw=lambda L:[op(x,G+z,1.2,1.8,DANNE,WH,'s',.15) for x in pitch(L,2.9) for z in(1.5,5.3,9.1,12.9)]
    i1,i2=e0+inn,e1+inn;wall(s,M,hero,Wl(i2,i1),z0,E,'brick',B1,cw(28)[::1] if 0 else [o for o in cw(28) if o['z']<G+12])
    # north front to Slotsgade
    w=Wl((700.9,74.5),(677.8,62.8));front(w,[2.1,6.1,10.1,13.9,17.8],[22.7]);n=w.n*-12;roof(M,hero,[w.a-w.d*1,w.b,w.b+n,w.a-w.d*1+n],[(-.3,E),(6,R)],None,None,'slate',SL,hips=(150,158,164),ridge=(150,158,164));[pdorm(w,x) for x in(2.0,6.2,10.2,14.2,18.2,23.2)];t=Wl(w.b,w.b+n);t.poly(M,'brick',B1,Polygon([(0,z0),(12,z0),(12,E),(6,R-.05),(0,E)]))
    t=Wl(w.q(w.L-6,-12),w.q(2,-12));wall(s,M,hero,t,z0,E,'brick',B1,[o for o in cw(t.L) if o['z']<G+12])
    # west and south wings round the inner court, plain
    Z=28.7;w1=Wl((679.0,56.0),(691.9,30.5));V=[3.2+3.05*i for i in range(9)];wall(s,M,hero,w1,z0,Z,'brick',B1,[op(x,G+z,1.5,1.9,DANNE,WH,'s',.15) for x in V if x<w1.L-1 for z in(1.6,4.9,8.3,11.6,14.0) if z<12 or 1][:99] if 0 else [op(x,G+z,1.5,1.9,DANNE,WH,'s',.15) for x in V for z in(1.6,5.2,8.9,12.6) if x<w1.L-1])
    roof(M,hero,[w1.a,w1.b,w1.q(w1.L,-13),w1.q(0,-13)],[(-.3,Z-.1),(6.5,29.5)],None,None,'felt',(98,102,106),ridge=(180,184,186));t=Wl(w1.q(w1.L,-13),w1.q(3,-13));wall(s,M,hero,t,z0,Z,'brick',B1,cw(t.L))
    w2=Wl(w1.b,(712.9,40.7));wall(s,M,hero,w2,z0,28,'brick',B1,[op(x,G+z,1.6,1.9,DANNE,WH,'s',.15) for x in pitch(w2.L,3.3) for z in(1.6,5.2,8.9,12.6)]);roof(M,hero,[w2.a,w2.b+w2.d*2,w2.b+w2.d*2-w2.n*12,w2.a-w2.n*12],[(-.3,27.9),(6,29.4)],None,None,'felt',(98,102,106),ridge=(180,184,186));t=Wl(w2.q(w2.L,-12),w2.q(10,-12));wall(s,M,hero,t,z0,28,'brick',B1,cw(t.L));Wl(w1.b,w1.b+w1.n*.01).face if 0 else None
    for c in((701.2,41.0),(694.5,33),(710.5,42)): bx(M,'brick',c,w2.d,w2.n,1.0,1.0,26,32.3,(128,66,52));hero and bx(M,'brick',c,w2.d,w2.n,1.2,1.2,31.8,32.0,(108,54,44),True)
    # the corner: tower, entrance front, tower
    T1=Wl((721.0,66.6),(715.1,71.7));T2=Wl((707.8,75.8),(700.6,76.3));F=Wl((714.6,70.7),(707.6,74.2));Et=E+2.2
    top=[(716.2,64.6),(708.2,65.6)]
    M.quad('slate',F.pt(-.6,E,.3),F.pt(F.L+.6,E,.3),(*top[1],R),(*top[0],R),SL);M.flat('felt',ORI(Polygon([top[0],top[1],(709.5,60),(713,60)]),1),R-.02,SL)
    for t,sg in((T1,1),(T2,-1)):
        m=t.L/2;wall(s,M,hero,t,z0,Et,'brick',B1,g1([m],1.7)+g3([m],2)+[op(m+.3,E+.55,1.1,1.0,DANNE,WH,'r',.12),op(m-1.1,E+.5,.55,1.0,SINGLE,WH,'a',.12)]);dp=5.5
        for a,c in((t.q(0,-dp),t.a),(t.b,t.q(t.L,-dp))): l=Wl(a,c);l.face(M,'brick',B1,0,dp,z0,Et);hero and l.bar(M,'plaster',ST,0,dp,Et-.28,Et,.35)
        if hero: trimw(t,0,t.L,[(m,G+11.3,1.5)],E+.01);t.bar(M,'plaster',ST,-.3,t.L+.3,Et-.25,Et+.02,.5);[t.bar(M,'plaster',ST,x-.1,x+.1,Et-.55,Et-.25,.35,False) for x in np.arange(.2,t.L,.5)]
        tp=Et+4.0;hw=m+.45;q=[t.pt(m-hw,Et,.5),t.pt(m+hw,Et,.5),t.pt(m+hw*.62,Et+1.1,-.35),t.pt(m-hw*.62,Et+1.1,-.35)];M.quad('slate',*q,SL);t.poly(M,'slate',(60,66,72),Polygon([(m-hw*.62,Et+1.1),(m+hw*.62,Et+1.1),(m,tp)]),-.35)
        for k in(-1,1): q=[t.pt(m+k*hw,Et,.5),t.pt(m+k*hw,Et,-dp),t.pt(m,tp,-dp-1.5),t.pt(m,tp,-.1)];M.quad('slate',*(q if k>0 else q[::-1]),SL);hero and beam(M,'metalroof',t.pt(m+k*hw*.66,Et+1.05,-.2),t.pt(m,tp+.03,-.2),.16,(104,132,132))
        if hero: [t.poly(M,'frame',WH,Polygon([(m+k*.12,Et+1.35),(m+k*1.1,Et+1.35),(m+k*.95,Et+1.95),(m+k*.12,Et+2.5)]).buffer(0),-.3) for k in(-1,1)];[t.poly(M,'glassroof',GL,Polygon([(m+k*.2,Et+1.43),(m+k*1.0,Et+1.43),(m+k*.86,Et+1.9),(m+k*.2,Et+2.35)]).buffer(0),-.28) for k in(-1,1)]
        bx(M,'metal',t.q(m,-.3),t.d,t.n,.1,.1,tp-.3,tp+6,(226,228,226))
        # white bay window on the first floor
        o=[t.q(m-1.5),t.q(m-1.15,.95),t.q(m+1.15,.95),t.q(m+1.5)]
        for a,c in zip(o,o[1:]): l=Wl(a,c);wall(s,M,hero,l,G+4.9,G+8.9,'wood',WH,[op(l.L*(i+.5)/(3 if l.L>2 else 1),G+6.0,.64,2.1,SINGLE,WH,'a',.06) for i in range(3 if l.L>2 else 1)]);hero and l.bar(M,'wood',(226,226,220),-.03,l.L+.03,G+5.75,G+5.95,.08)
        M.flat('wood',ORI(Polygon(o),1),G+4.9,WH,True);c=t.pt(m,G+9.9,0);e=[(*(A(*p)+t.n*.2+t.d*(.2 if i>1 else -.2)),G+8.9) for i,p in enumerate(o)];[M.quad('copper',e[i],e[i+1],c,c,(98,112,92)) for i in range(3)]
    for a,c in((w.a*0+e1,T1.a),(T2.b,A(700.9,74.5)),(T1.b,F.a),(F.b,T2.a)): math.dist(a,c)>.05 and Wl(a,c).face(M,'brick',B1,0,math.dist(a,c),z0,E)
    m=F.L/2;door=op(m,G+.15,2.5,3.9,GDOOR,(86,48,32),'a',.7,ring=(ST,.5),dr=1,nx=1)
    wall(s,M,hero,F,z0,E,'brick',B1,g1([1.15,F.L-1.15],1.2)+row([1.35,m,F.L-1.35],G+5.95,1.5,2.5,DANNE,WH,'a',.22,ring=(ST,.15))+[op(m+(i-1.5)*.98,G+9.65,.82,1.95,SINGLE,WH,'r',.2) for i in range(4)]+[door,op(F.L-.75,G+10.6,.6,.6,SINGLE,WH,'r',.1)])
    if hero:
        trimw(F,0,F.L,[(x,G+7.5,1.5) for x in(1.35,m,F.L-1.35)]);[F.solid(M,'plaster',ST,Point(m+(i-1.5)*.98,G+11.65).buffer(.46,quad_segs=3).intersection(box(-9,G+11.65,99,99)),0,.1) for i in range(4)];s.signs.append([*F.q(m,.12),G+12.0,*F.n,4.6,.42,'FIRST HOTEL GRAND',0])
        for z,a in((G+9.55,2.3),(G+5.75,1.3)): F.bar(M,'granite',(150,144,134),m-a,m+a,z-.18,z,.95);rail(M,F.pt(m-a,z,.9),F.pt(m+a,z,.9),.95,14);[rail(M,F.pt(m+k*a,z,0),F.pt(m+k*a,z,.9),.95,2) for k in(-1,1)]
        for x in(-1.75,1.75): F.bar(M,'plaster',ST,m+x-.3,m+x+.3,G-.2,G+4.5,.5);F.bar(M,'plaster',ST,m+x-.4,m+x+.4,G+4.3,G+4.6,.8)
        F.bar(M,'plaster',ST,m-2.1,m+2.1,G+4.3,G+4.8,.55);s.signs.append([*F.q(m,.6),G+4.38,*F.n,2.7,.34,'GRAND HOTEL',0])
    r=[F.pt(m-3.0,G+4.75,2.0),F.pt(m+3.0,G+4.75,2.0),F.pt(m+2.2,G+5.6,.05),F.pt(m-2.2,G+5.6,.05)];M.quad('slate',*r,SL);M.quad('slate',F.pt(m-3,G+4.75,.05),r[0],r[3],r[3],SL);M.quad('slate',r[1],F.pt(m+3,G+4.75,.05),r[2],r[2],SL);M.quad('wood',r[1],r[0],F.pt(m-3,G+4.75,0),F.pt(m+3,G+4.75,0),(196,190,178))
    f=Wl(F.q(m-2.7,-.6),F.q(m+2.7,-.6));wall(s,M,hero,f,E,E+2.0,'metalroof',(112,122,128),[op(.65+i*1.03,E+.35,.85,1.25 if i!=2 else 1.5,DANNE,WH,'r' if i!=2 else 'a',.06) for i in range(5)]);M.quad('metalroof',f.pt(-.1,E+2,.15),f.pt(f.L+.1,E+2,.15),f.pt(f.L+.1,E+2.3,-3.2),f.pt(-.1,E+2.3,-3.2),LD);[Wl(a,c).face(M,'metalroof',(112,122,128),0,3,E,E+2) for a,c in((f.q(0,-3),f.a),(f.b,f.q(f.L,-3)))]
    if hero:
        w=Wl(e0,e1);s.signs.append([*w.q(14.6,.14),G+8.95,*w.n,5.4,.5,'GRAND HOTEL',0]);w=Wl((700.9,74.5),(677.8,62.8));s.signs.append([*w.q(10,.14),G+8.95,*w.n,5.4,.5,'GRAND HOTEL',0]);w=Wl(e0,e1);steps(M,w,20.2,22.0,G-.1,G+1.0,5,.3,(150,40,36));[w.solid(M,'fabric',(96,48,50),box(x-.36,G+3.9,x+.36,G+9.2),.35,.42) for x in(5.8,23.4)]
    # the lower house to the west with the rounded copper-roofed corner
    w=Wl((677.8,62.8),(662.0,54.8));El=G+9.1;k2=dict(ring=(ST,.14));lo=lambda xs:row(xs,G+1.7,1.8,2.4,DANNE,WH,'a',.2,sill=ST,**k2)+row(xs,G+5.7,1.5,2.1,DANNE,WH,'s',.18,**k2)
    w_,_=wing(s,M,hero,[(677.8,62.8),(662.0,54.8),(666.4,46.0),(682.2,54.0)],z0,El,25.2,'brick',B1,'slate',SL,([o for o in lo([6.0,10.8])]+[op(1.6,G+.2,1.4,2.7,DOOR,(60,36,28),'r',.4,dr=1,ring=(ST,.14)),op(1.6,G+5.7,1.2,2.1,DANNE,WH,'s',.18)],None,None,None),(None,1.0));trimw(w_[0],0,None,[(x,G+3.6,1.8) for x in(6,10.8)],El);hero and w_[0].solid(M,'plaster',ST,Polygon([(.5,G+3.1),(2.7,G+3.1),(1.6,G+4.4)]),0,.15)
    w_,_=wing(s,M,hero,[(660.0,50.2),(669.2,31.0),(679.2,35.8),(670.0,55.0)],z0,El,25.9,'brick',B1,'slate',SL,(lo([3.0,6.8,10.6,14.0,18.0]),[],lo(pitch(21,3.4,3)),None),(.9,.9));trimw(w_[0],0,None,[(x,G+3.6,1.8) for x in(3,6.8,10.6,14,18)],El)
    wing(s,M,hero,[(676,31.8),(681.0,34.3),(683.5,35.9),(679.7,43.6)],z0,El,22.5,'brick',B1,'slate',SL,([],[],[],None),(None,None)) if 0 else flat(M,hero,[(677.5,35.0),(681.2,34.6),(683.5,35.9),(679.7,43.6),(675.6,41.6)],z0,El,'brick',B1,(90,94,98))
    d=Wl(w_[0].q(6.0,-1.0),w_[0].q(15.5,-1.0));wall(s,M,hero,d,El-.2,El+1.5,'brick',B1,row([1.5,4.75,8.0],El+.1,1.5,1.2,DANNE,WH,rec=.1));M.quad('metalroof',d.pt(-.2,El+1.5,.3),d.pt(d.L+.2,El+1.5,.3),d.pt(d.L+.2,El+3.3,-3.6),d.pt(-.2,El+3.3,-3.6),LD);[Wl(a,c).face(M,'metalroof',(112,122,128),0,2.4,El-.2,El+1.5) for a,c in((d.q(0,-2.4),d.a),(d.b,d.q(d.L,-2.4)))]
    c=A(663.2,52.6);r0=3.0;pts=[c+A(math.cos(t),math.sin(t))*r0 for t in np.linspace(math.radians(95),math.radians(225),8)];zt=G+6.6
    for a,d in zip(pts,pts[1:]): l=Wl(a,d);wall(s,M,hero,l,z0,zt,'brick',B1,[op(l.L/2,G+2.1,.55,1.9,SINGLE,WH,'r',.1)]);M.quad('copper',(*a,zt),(*d,zt),(*c,zt+2.7),(*c,zt+2.7),(98,150,128));hero and l.bar(M,'plaster',ST,0,l.L,zt-.25,zt,.15)
# ---------- Landsarkivet, 1893: pale glazed brick, rows of round arches ----------
def landsarkiv(s,b,M,hero):
    G=13.0;z0=G-1;CR=(200,193,166);RD=(168,92,68);SL=(88,88,88);IR=(50,52,54);E=G+8.7;Q=[(636.5,321.2),(614.2,361.2),(600.6,353.7),(622.9,313.7)]
    def bays(xs,small=()): return [op(x,G+4.55,2.75,2.95,GRID,IR,'a',.5,rc=RD,rm='brick',ring=((214,208,184),.38)) for x in xs]+[op(x+d,G+2.0,1.05,1.75,DANNE,IR,'a',.4,rc=RD,rm='brick') for x in xs for d in(-.66,.66)]+[op(x,G+z,1.0,1.7,DANNE,IR,'a',.35,rc=RD,rm='brick') for x in small for z in(2.0,5.2)]
    X=[3.85+0+4.08*i for i in range(1,9)];w,P=wing(s,M,hero,Q,z0,E,26.1,'brick',CR,'slate',SL,(bays(X,(1.6,4.3,41.6,44.2)),bays([3.6,7.75],(11.9,))+[],bays(X,(1.6,4.3,41.6,44.2)),bays([6.0,10.6],())+[op(2.2,G+.2,1.2,2.3,DOOR,(92,56,40),rec=.35,dr=1)]),(1.15,1.15),over=1.1,ridge=(150,156,160),hips=(104,112,120))
    for i,t in enumerate(w):
        if not hero: t.face(M,'brick',RD,0,t.L,z0,G+1.3,.04);continue
        t.bar(M,'brick',RD,0,t.L,z0,G+1.3,.14);t.bar(M,'brick',(186,112,84),0,t.L,G+1.3,G+1.5,.2);t.bar(M,'brick',RD,0,t.L,E-.75,E-.2,.06);t.bar(M,'brick',(212,206,182),0,t.L,G+4.1,G+4.28,.07)
        for x in(X if i%2==0 else [5.7] if i==1 else [8.3]): # dark iron ornaments between the arches
            y=x+2.04 if i%2==0 else x
            if y<t.L-3: t.solid(M,'metal',IR,unary_union([box(y-.05,G+6.9,y+.05,G+7.9),LineString([(y-.5,G+7.9),(y-.28,G+7.5),(y,G+7.3),(y+.28,G+7.5),(y+.5,G+7.9)]).buffer(.05,quad_segs=1)]),0,.06);t.bar(M,'metal',IR,y-.12,y+.12,G+4.3,G+4.55,.06)
        for x in([6.0,t.L-5.8] if i%2==0 else []): t.bar(M,'metal',(96,104,106),x-.06,x+.06,G,E,.16)
        if i==3: t.solid(M,'brick',RD,Polygon([(1.3,G+2.6),(3.1,G+2.6),(2.2,G+3.5)]),0,.3)
    for i in(0,2):
        for k in range(7): t=w[i];p=t.q(6.5+k*5.4,-2.4);zb=E+.2+2.4*.53;f=Wl(p-t.d*.55,p+t.d*.55);f.poly(M,'metal',(60,66,70),Polygon([(0,zb-.1),(1.1,zb-.1),(.55,zb+.85)]));[M.quad('slate',*(q if sg>0 else q[::-1]),SL) for sg in(-1,1) for q in[[f.pt(.55+sg*.65,zb-.15,.05),f.pt(.55+sg*.65,zb-.1,-.2),f.pt(.55,zb+.9,-1.9),f.pt(.55,zb+.9,.05)]]]
    if hero:
        a,c=A(*P(9.5,7.75,26.2)),A(*P(36.3,7.75,26.2));[beam(M,'metal',a+(c-a)*k/30,a+(c-a)*k/30+A(0,0,.35),.07,IR) for k in range(31)];[beam(M,'metal',p,p+A(0,0,1.3),.1,IR) for p in(a,c)]
    # the new store: curved metal roof, pale slabs
    Q=[A(*q) for q in((607.3,306.9),(585.7,345.9),(573.7,339.1),(595.7,300.3))];W=13.5;PC=(206,204,196);CW=(150,164,176);ed=21.9;rise=2.4;ws=[Wl(Q[i],Q[(i+1)%4]) for i in range(4)];k=6 if hero else 3
    roof(M,False,Q,[(-.7,ed-.35)]+[(W/2*t,ed+rise*math.sin(math.pi/2*t)) for t in np.linspace(.06,1,k)],None,None,'metalroof',CW,(.5,.9),soffit=None)
    wall(s,M,hero,ws[2],z0,ed,'concrete',PC,[op(x,G+5.0,2.6,.75,SQUARE if 0 else SINGLE,(70,74,76),rec=.25,nx=3) for x in(5.6,11,16.4,21.8)]+[op(31.5,G+4.9,7,.75,SINGLE,(70,74,76),rec=.25,nx=7),op(29.2,G+.1,1.8,2.6,DOOR,(64,68,72),rec=.3)])
    wall(s,M,hero,ws[0],z0,ed,'concrete',PC,[op(4.2,G+3.9,5,1.2,SINGLE,(70,74,76),rec=.25,nx=5),op(25,G+6.0,21,1.3,SINGLE,(70,74,76),rec=.3,nx=16)])
    for i,(a,c) in((1,(Q[1],Q[2])),(3,(Q[3],Q[0]))):
        t=ws[i];arc=[(t.L*(1-u),ed+rise*math.sin(math.pi*u)*1.0-.05) for u in np.linspace(0,1,9)];wall(s,M,hero,t,z0,arc,'concrete',PC)
        if i==3: glaz(M,hero,t,G,ed+.9,5.6,8.2,.06,1.3,1.2)
    if hero:
        for t in ws:
            for x in np.arange(2.4,t.L-.5,2.4): t.face(M,'concrete',(170,168,162),x,x+.03,G+.3,ed-.1,.008)
            for z in(G+2.9,G+5.8): t.face(M,'concrete',(170,168,162),0,t.L,z,z+.03,.008)
        t=ws[2];M.quad('metalroof',t.pt(32,G+2.6,2.2),t.pt(41,G+2.6,2.2),t.pt(41,G+3.4,.05),t.pt(32,G+3.4,.05),CW)
    a,c=(Q[1]+Q[2])/2*.83+(Q[0]+Q[3])/2*.17,(Q[1]+Q[2])/2*.2+(Q[0]+Q[3])/2*.8;d=(c-a)/np.linalg.norm(c-a);bx(M,'glassroof',(a+c)/2,d,A(-d[1],d[0]),np.linalg.norm(c-a),.7,ed+rise-.2,ed+rise+.35,(170,176,170))
    # lean-to and glass passage
    p=[A(*q) for q in((604.4,317.9),(598.2,328.5),(591.7,335.2))];M.quad('metalroof',(*p[0],G+3.3),(*p[1],G+3.3),(*p[2],G+4.4),(*ws[0].q(12),G+4.6),CW);[glaz(M,hero,Wl(x,y),G-.4,G+3.3,sx=2.4,sz=3.6) for x,y in((p[0],p[1]),(p[1],p[2]))]
    t=Wl((602.7,314.8),(620.1,318.1));u=Wl((619.0,320.3),(604.4,317.9));glaz(M,hero,t,G-.4,G+3.0,sx=1.5,sz=3.3,col=(120,150,146));glaz(M,hero,u,G-.4,G+3.0,sx=3.6,sz=3.3);hero and t.bar(M,'concrete',PC,0,t.L,z0,G+.6,.06);o=ORI(Polygon([t.q(-.2,.5),t.q(t.L,.5),u.q(0,.5),u.q(u.L,.5)]),1);M.flat('metalroof',o,G+3.35,CW);M.flat('frame',o,G+3.0,(200,202,200),True);e=np.array(o.exterior.coords);[Wl(x,y).face(M,'metal',(150,160,168),0,math.dist(x,y),G+3,G+3.35) for x,y in zip(e,e[1:])]
    # the old dwelling in red brick
    wd=lambda L,zs,p=2.6:[op(x,G+z,1.2,1.6,DANNE,(70,58,50),'s',.15,ring=((204,190,160),.12)) for x in pitch(L,p,1.5) for z in zs]
    w,_=wing(s,M,hero,[(596.0,357.3),(590.2,367.6),(579.3,361.4),(585.1,351.2)],z0,G+6.3,22.6,'brick',(166,94,70),'slate',(82,84,88),(wd(11.8,(1.3,4.1)),wd(12.5,(1.3,4.1)),wd(11.8,(1.3,4.1)),wd(12.5,(4.1,))),(.85,.85),over=.5,hips=(150,158,164));v,_=wing(s,M,hero,[(602.1,345.3),(595.6,357.0),(586.6,352.0),(593.1,340.7)],z0,G+4.5,20.0,'brick',(166,94,70),'slate',(82,84,88),(wd(13,(1.5,)),None,wd(13,(1.5,)),[op(x,G+1.5,2.0,1.6,W12,(226,224,214),'s',.15,ring=((204,190,160),.12)) for x in(3.1,7.2)]),(1.0,None),over=.45,hips=(150,158,164))
    if hero:
        for t,z in((w,(3.4,G+5.9)),(v,(3.4,))):
            for q_ in t: [q_.bar(M,'brick',(200,190,172),0,q_.L,(G+y if y<9 else y),(G+y if y<9 else y)+.16,.05) for y in z]
    for c,h in(((587.5,360.5),24),((591.5,356),23.4),((594.3,349.5),21.9)): chim(M,hero,c,w[0].d,.7,.7,19.5,h,'brick',(160,94,72))
    flat(M,hero,[(598.9,350.6),(602.1,345.6),(603.8,347.4),(601.0,352.2)],z0,G+4.1,'brick',(166,94,70),(90,92,94));flat(M,hero,[(588.4,346.6),(585.9,345.5),(588.6,340.3),(592.2,342.2)],z0,G+3.6,'brick',(166,94,70),(150,160,168));flat(M,hero,[(580.6,353.6),(582.9,354.9),(580.5,359.5),(577.9,358.3)],z0,G+3.6,'brick',(166,94,70),(150,160,168))
# ---------- Odense Adelige Jomfrukloster: bishop's palace of 1504 with a low timber-framed wing ----------
def jomfrukloster(s,b,M,hero):
    G=9.3;z0=7.6;BR=(172,102,82);DB=(146,84,64);TL=(176,98,70);FR=(52,62,56);E=19.6;Q=[(1124.1,-44.0),(1162.7,-21.3),(1156.6,-11.3),(1118.1,-35.0)]
    big=lambda xs,w=1.3:row(xs,14.0,w,2.05,DANNE,FR,'s',.16,ring=(DB,.22));sm=lambda xs:row(xs,17.3,.9,1.25,DANNE,FR,'s',.14,ring=(DB,.15));dx=13.7
    S=big([3.8,7.1,10.5,17.2,21.7,24.6,27.8,30.9,34.6,41.2])+sm([6.5,10.4,13.7,17.1,21.7,24.6,30.7,34.3,37.6,41.2])+[op(dx,12.25,1.3,2.5,DOOR,(38,50,44),'a',.3,sur=((232,228,218),.28),dr=1),op(dx,15.05,.8,1.15,DANNE,FR,'r',.14)]+[op(x,11.0,1.0,.75,DANNE,FR,'s',.15) for x in(5.5,19,22.8,27.3,31.4)]
    N=big([2.3,7.1,10.2,13.2,15.2,22.6,26.1,29.2,32.3,34.4,39.5],1.2)+sm([2.5,7.6,11.2,15,19.5,22.7,25,29,32.2,36.4,41])+[op(x,11.4,1.0,1.1,DANNE,FR,'s',.15) for x in(2.4,7.4,20,30)]
    gb=lambda v:[op(x,14.0,1.35,2.1,'panel',(112,120,124),'s',.1,ring=(DB,.24),sur=None) for x in v]+[op(x,17.4,.85,1.3,DANNE,FR,'s',.15,ring=(DB,.16)) for x in v]+[op(x+(.5 if x<5 else -.5),20.3,.7,1.1,SINGLE,FR,'a',.15) for x in v]+[op(5.4,23.0,.6,.8,SINGLE,FR,'a',.15),op(5.6,11.2,.6,.8,SINGLE,FR,'a',.15)]
    w,P=wing(s,M,hero,Q,z0,E,25.5,'brick',BR,'tile',TL,(S,gb([3.2,8.3]),N,gb([3.3,8.4])),('s','s'),n=8,cw=1.5,up=.9,over=.3,ridge=(186,110,82))
    for x,y in((11.5,1),(22.3,1),(32.5,1)): chim(M,hero,P(x,5.5,0)[:2],w[0].d,.85,.7,24.6,27.3,'brick',(164,102,80),(140,90,72))
    for i,t in((3,w[3]),(1,w[1])): chim(M,hero,t.q(t.L/2,-.75),t.d,1.5,1.2,25.0,28.5,'brick',(164,102,80),(140,90,72));bx(M,'brick',t.q(t.L/2,-.75),t.d,t.n,1.1,.9,28.5,28.9,(164,102,80))
    if hero:
        for i in(0,2): w[i].bar(M,'plaster',(222,218,206),0,w[i].L,E-.42,E-.05,.24);w[i].bar(M,'plaster',(206,202,190),0,w[i].L,E-.62,E-.42,.12);w[i].bar(M,'granite',(150,146,138),0,w[i].L,z0,G+.5,.12);[w[i].bar(M,'metal',(150,92,70),x-.06,x+.06,G,E-.3,.14) for x in(8.6,20.5,32.4)]
        for i in(1,3): w[i].bar(M,'brick',DB,0,w[i].L,E-.2,E+.05,.1);[w[i].bar(M,'metal',(44,44,44),x-.05,x+.05,16.6,17.3,.05,False) for x in(1.3,5.8,10.2)]
        for x in[o['x'] for o in S if o['z']==14.0]: w[0].solid(M,'brick',DB,LineString([(x-.95,16.25),(x-.5,16.6),(x,16.72),(x+.5,16.6),(x+.95,16.25)]).buffer(.09),0,.05)
        # double stair with iron rails, arched cellar door below
        F=w[0];g=9.35;h=12.2;F.solid(M,'brick',(168,104,82),box(dx-1.2,g-.6,dx+1.2,h-.12).difference(Polygon([(dx-.75,g-.7),(dx+.75,g-.7)]+[(dx+.75*math.cos(t),g+1.35+.55*math.sin(t)) for t in np.linspace(0,math.pi,8)])),0,1.9);F.poly(M,'wood',(48,54,46),box(dx-.75,g-.3,dx+.75,g+2.0),1.7);F.bar(M,'granite',(176,172,162),dx-1.35,dx+1.35,h-.14,h,2.05);n=10
        for sg in(-1,1):
            for i in range(n): x=dx+sg*(1.2+.3*(i+.5));z=h-(h-g)*(i+1)/(n+1);F.bar(M,'granite',(170,166,156),min(x-.16,x+.16),max(x-.16,x+.16),z-.3,z,1.35);F.face(M,'brick',(160,98,76),x-.15,x+.15,g-.5,z-.3,1.3)
            rail(M,F.pt(dx+sg*1.25,h,1.3),F.pt(dx+sg*4.2,g+.2,1.3),.95,6);rail(M,F.pt(dx+sg*1.25,h,1.3),F.pt(dx+sg*1.25,h,1.95),.95,1)
        rail(M,F.pt(dx-1.25,h,1.95),F.pt(dx+1.25,h,1.95),.95,4)
        for i,v in((1,(3.2,8.3)),(3,(3.3,8.4))):
            for x in v: w[i].solid(M,'brick',(196,138,112),LineString([(x-.95,16.35),(x,17.0),(x+.95,16.35)]).buffer(.09,quad_segs=1),0,.07);[w[i].bar(M,'cladding',(92,100,104),x+k-.03,x+k+.03,14.05,16.0,-.03,False) for k in(0,)]
    # low wing: red timber framing on a stone foot, hipped tile roof
    Q=[(1174.7,-40.5),(1163.2,-21.9),(1155.1,-27.2),(1166.8,-45.3)];g=8.1;e=11.7;PN=(160,72,58);PO=(92,38,34);wn=lambda xs:row(xs,g+1.75,1.1,1.1,DANNE,(66,74,68),rec=.06)
    w,P=wing(s,M,hero,Q,z0-1.2,e,15.9,'plaster',PN,'tile',(150,84,64),(wn([4,8,12,16]),None,wn([2.6,8.3,13.3,17.4,20.0])+[op(4.9,g+.1,1.1,2.1,DOOR,(40,48,44),rec=.1),op(10.9,g+.1,1.2,2.1,DOOR,(40,48,44),rec=.1)],wn([2.4,6.6])),(.95,None),over=.4)
    if hero:
        for i in(0,2,3):
            t=w[i];t.bar(M,'granite',(176,170,158),0,t.L,z0-1.2,g+.35,.1)
            for z in(g+.35,g+1.5,e-.45): t.bar(M,'wood',PO,0,t.L,z,z+.17,.035,False) if z!=g+1.5 else [t.bar(M,'wood',PO,a,c,z,z+.15,.035,False) for a,c in(((0,4.2),(5.5,10.2),(11.6,t.L)) if i==2 else ((0,t.L),))]
            n=round(t.L/1.45);[t.bar(M,'wood',PO,x-.09,x+.09,g+.35,e-.1,.04,False) for x in[min(t.L-.1,max(.1,t.L*k/n)) for k in range(n+1)] if not any(abs(x-d)<.6 for d in((4.9,10.9) if i==2 else ()))]
    chim(M,hero,P(15,4.7,0)[:2],w[0].d,.9,.75,14.5,18.0,'brick',(160,98,76),(140,90,72));t=w[2];dormer(s,M,hero,t.q(10.9,-1.0),t.n,e+.3,1.3,1.2,1.8,col=(150,84,64),side=PN,fc=(60,68,64),sm='wood')
# ---------- Hovedpostbygningen: pale rose render, long hipped slate roof ----------
def post(s,b,M,hero):
    G=12.9;z0=G-1.2;PK=(222,188,164);PW=(236,226,212);SL=(88,90,96);SG=(118,122,122);FR=(226,226,220);PB=(168,116,92);SR=dict(sur=(PW,.14))
    up=lambda xs,z=6.75,h=2.3,**k:row(xs,G+z,1.3,h,DANNE,FR,rec=.15,**{**SR,**k});lo=lambda xs,z=3.0,h=1.9,**k:row(xs,G+z,1.2,h,DANNE,FR,rec=.15,**{**SR,**k});ce=lambda xs:row(xs,G+.7,.95,.6,DANNE,(90,92,92),'s',.15)
    a,c=A(806.2,.2),A(832.9,-29.6);d=(c-a)/np.linalg.norm(c-a);Q=[a,c,c+A(-d[1],d[0])*15.5,a+A(-d[1],d[0])*15.5];X=[1.75+2.59*i for i in range(15)];D=7;E=G+10.0
    w,P=wing(s,M,hero,Q,z0,E,29.2,'plaster',PK,'slate',SL,(up(X)+lo([x for i,x in enumerate(X) if i!=D])+[op(X[D],G+.1,1.7,4.6,GDOOR,(72,60,50),rec=.5,dr=1,sur=(PW,.35))]+ce([x for i,x in enumerate(X) if i!=D]),None,up(pitch(40,2.75,2)[:10],6.7)+lo(pitch(40,2.75,2)[:10])+ce(pitch(40,2.75,2)[:10]),up(pitch(15.5,2.75,1.4))+lo(pitch(15.5,2.75,1.4))+ce(pitch(15.5,2.75,1.4))),(1.25,.95),over=.55,hips=(112,116,120))
    w[1].face(M,'plaster',PK,0,15.5,G+7.8,E) 
    for k in range(4): chim(M,hero,P(10.2+6.8*k,7.75,0)[:2],A(-d[1],d[0]),1.9,.8,28.0,30.6,'brick',(150,108,92),(90,92,92))
    if hero:
        for i in(0,2,3): t=w[i];t.bar(M,'brick',PB,0,t.L,z0,G+1.55,.1);t.bar(M,'plaster',PW,0,t.L,G+1.55,G+1.75,.16);t.bar(M,'plaster',PW,0,t.L,G+5.85,G+6.2,.14);t.bar(M,'plaster',PW,0,t.L,G+9.4,G+9.65,.18);t.bar(M,'plaster',PW,0,t.L,E-.35,E-.05,.45)
        t=w[0];[t.bar(M,'plaster',PW,x-.95,x+.95,G+9.2,G+9.34,.26) for x in X];t.bar(M,'plaster',PW,X[D]-1.4,X[D]+1.4,G+4.9,G+5.3,.5);steps(M,t,X[D]-1.2,X[D]+1.2,G-.15,G+.1,2);[quoins(M,t,x,G+1.8,G+5.8,PW,side=sg) for x,sg in((0,1),(t.L,-1))]
        for k in range(9): p=t.q(4+4.0*k,-3.2);bx(M,'glassroof',p,t.d,t.n,.75,.05,E+.0,E+.0,(150,170,180)) if 0 else M.quad('glassroof',t.pt(3.6+4*k,E+2.07,-2.5),t.pt(4.4+4*k,E+2.07,-2.5),t.pt(4.4+4*k,E+2.95,-3.55),t.pt(3.6+4*k,E+2.95,-3.55),(120,136,146))
    bx(M,'metal',w[0].q(X[D],-.6),d,w[0].n,.12,.12,E-.3,E+6.5,(232,232,228))
    # wing to the north-east, south link, and the two small heads
    def low(Q,E,R,ops,ends,**k):
        v,_=wing(s,M,hero,Q,z0,E,R,'plaster',PK,'felt',SG,ops,ends,over=.45,hips=(150,154,154),**k)
        if hero: [(t.bar(M,'brick',PB,0,t.L,z0,G+.7,.08),t.bar(M,'plaster',PW,0,t.L,E-.35,E-.1,.3),t.bar(M,'plaster',PW,0,t.L,G+4.9,G+5.05,.05)) for t,o in zip(v,ops) if o is not None]
        return v
    u2=lambda xs:row(xs,G+5.6,1.25,1.95,DANNE,FR,rec=.13,sur=(PW,.1))+row(xs,G+2.0,1.25,1.9,DANNE,FR,rec=.13,sur=(PW,.1))
    low([(853.6,-16.9),(844.0,24.3),(834.3,22.1),(843.9,-19.1)],22.0,25.6,(u2([8.4+3.85*i for i in range(9)]),u2([2.4,6.8]),u2(pitch(42,3.9,8)),None),(.9,.9))
    low([(843.0,-22.9),(852.5,-14.5),(845.2,-6.2),(835.7,-14.6)],22.0,25.4,(u2([2.9,5.9,8.9]),None,None,None),(None,None),ext=(3,4))
    low([(837.2,23.7),(829.1,18.2),(833.9,11.0),(842.0,16.5)],21.7,24.0,(u2([2.6,6.2]),[],u2([6.5,8.9]),None),(None,.9),ext=(1.5,0))
    low([(824.3,15.0),(817.0,10.0),(820.9,4.2),(828.2,9.1)],21.9,24.1,(u2([3.6]),None,u2([4.6]),row([3.3],G+2.4,1.2,2.0,DANNE,FR,rec=.13)),(.9,None),ext=(0,2))
    low([(832.9,-29.6),(836.4,-33.5),(842.8,-27.9),(839.3,-24.0)],21.6,23.8,([op(2.6,G+.1,2.3,3.3,GDOOR,(70,76,76),'r',.5,dr=1),op(2.6,G+5.9,1.5,1.7,DANNE,FR,rec=.13,sur=(PW,.12))],[],[],None),(None,.6))
    t=Wl((838.2,7.3),(840.9,-4.5));M.quad('metalroof',t.pt(0,G+3.3,3),t.pt(9,G+3.3,3),t.pt(9,G+4.7,0),t.pt(0,G+4.7,0),(150,146,138));hero and [beam(M,'wood',t.pt(x,G-.3,2.8),t.pt(x,G+3.3,2.8),.14,(120,104,88)) for x in(.3,3.2,6,8.8)]
CUSTOM={2068313:slot,25667917:teater,117476023:brandts,1962955:graabrodre,6025084:grand,1820880:landsarkiv,148202521:jomfrukloster,153974860:post}
class Soft:
    """passes everything on to the mesh, but makes brick and tile a little less red: the shared textures deepen the colour"""
    def __init__(s,M): s.M=M;s.m=M.m
    def c(s,mat,col):
        if mat not in('brick','tile') or col is None: return col
        c=np.asarray(col,float);x=c.max(-1,keepdims=True);r=np.clip((c+(x-c)*A(0,.31,.27))*1.03,0,255);return tuple(r) if r.ndim==1 else r
    def quad(s,mat,a,b,c,d,col,*r,**k): return s.M.quad(mat,a,b,c,d,s.c(mat,col),*r,**k)
    def add(s,mat,P,F,uv,col,*r,**k): return s.M.add(mat,P,F,uv,s.c(mat,col),*r,**k)
    def flat(s,mat,p,h,col,*r,**k): return s.M.flat(mat,p,h,s.c(mat,col),*r,**k)
    def __getattr__(s,k): return getattr(s.M,k)
CUSTOM={i:(lambda f:lambda s,b,M,hero:f(s,b,Soft(M),hero))(f) for i,f in CUSTOM.items()}
