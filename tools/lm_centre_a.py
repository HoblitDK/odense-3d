"""Four landmarks in the centre modelled by hand: Sankt Albani Kirke, Vor Frue Kirke, Sct. Hans Kirke and Odense Raadhus.
Outlines: GeoDanmark. Heights of ridges, eaves, tower and spire, and the place and size of most openings: measured in the height model (DHM) and in the
slanted aerial photos of 2025 (Klimadatastyrelsen, CC BY 4.0), good to about 0.2-0.5 m. Ornament, colours and small parts follow free photos on
Wikimedia Commons (looked at, never copied). Sides that no photo shows and the depth of niches and mouldings are ESTIMATED."""
import math,numpy as np
from common import *
from meshio import tri
from landmarks import beam
ALBANI,FRUE,HANS,RAAD=117633625,117634382,144375816,87551335
GEO={ALBANI,FRUE,HANS,RAAD}   # these take the measured outline for paving and collision (see outlines.py)
DARK=(46,50,56);GOLD=(206,166,70);BRONZE=(64,68,68);COPPER=(126,166,150);STONE=(214,206,184);GRANITE=(172,164,154)
def dk(c,f=.8): return tuple(min(255,v*f) for v in c)
def shape(k,x,z,w,h,n=4):
    """outline of an opening, counter-clockwise: s square, g pointed, r round arch, o circle (z = bottom)"""
    if k=='s': return [(x-w/2,z),(x+w/2,z),(x+w/2,z+h),(x-w/2,z+h)]
    if k=='o': m=3*n if n>2 else 8;return [(x+w/2*math.cos(2*math.pi*i/m),z+w/2+w/2*math.sin(2*math.pi*i/m)) for i in range(m)]
    if k=='r': y=z+h-w/2;return [(x-w/2,z),(x+w/2,z)]+[(x+w/2*math.cos(math.pi*i/(2*n)),y+w/2*math.sin(math.pi*i/(2*n))) for i in range(2*n+1)]
    R=w*.95;c=R-w/2;H=math.sqrt(R*R-c*c)
    if H>h*.8: H=h*.8
    y=z+h-H;A=math.acos(c/R);q=[(x-c+R*math.cos(A*i/n),y+R*math.sin(A*i/n)*H/math.sqrt(R*R-c*c)) for i in range(n)]
    return [(x-w/2,z),(x+w/2,z)]+q+[(x,z+h)]+[(2*x-a,b) for a,b in q[::-1]]
class Kit:
    """builds in a local frame: u along the building, v to the left of it, z absolute height"""
    def __init__(k,s,M,c,u,hero): k.s=s;k.M=M;k.C=np.array(c,float);k.U=np.array(u)/np.linalg.norm(u);k.V=np.array([-k.U[1],k.U[0]]);k.h=hero;k.r=0
    def w(k,q): q=np.atleast_2d(np.asarray(q,float));return np.c_[k.C+q[:,:1]*k.U+q[:,1:2]*k.V,q[:,2]]
    def face(k,mat,col,pts,out=None):
        """flat polygon from local 3d points. out: a direction it must face (default up)"""
        P=np.asarray(pts,float);n=np.zeros(3)
        for a,b in zip(P,np.roll(P,-1,0)): n+=np.cross(a-P[0],b-P[0])
        if np.linalg.norm(n)<1e-6: return
        if n@np.asarray((0,0,1.) if out is None else out,float)<0: P=P[::-1].copy();n=-n
        n/=np.linalg.norm(n);e=np.cross((0,0,1.),n);e=e/np.linalg.norm(e) if np.linalg.norm(e)>.02 else np.array([1.,0,0]);f=np.cross(n,e);o=P.min(0);uv=np.c_[(P-o)@e,(P-o)@f]
        k.M.add(mat,k.w(P),[(0,i,i+1) for i in range(1,len(P)-1)],uv,col)
    def box(k,mat,col,u0,u1,v0,v1,z0,z1,top=True,bottom=False):
        c=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
        for (a,b),(c_,d) in zip(c,c[1:]+c[:1]): k.face(mat,col,[(a,b,z0),(c_,d,z0),(c_,d,z1),(a,b,z1)],(d-b,a-c_,0))
        if top: k.face(mat,col,[(*q,z1) for q in c])
        if bottom: k.face(mat,col,[(*q,z0) for q in c],(0,0,-1))
    def wall(k,mat,col,a,b,prof,ops=(),bands=None,thick=0,cap=None,zb=None,capz=None):
        return Wall(k,mat,col,a,b,prof,ops,bands,thick,cap,zb)
    def gable(k,mat,col,ax,c,half,e0,e1,eave,ridge,ov=.3,ovend=0,seam=0,half2=None,eave2=None):
        """saddle roof. ax 'u'/'v': direction of the ridge, c its place across; from e0 to e1"""
        L=lambda s,t,z:(s,t,z) if ax=='u' else (t,s,z);sl=(ridge-eave)/half
        for sg,hf,ev in((1,half,eave),(-1,half2 or half,eave2 if eave2 is not None else eave)):
            sl=(ridge-ev)/hf;o=c+sg*(hf+ov);zo=ev-sl*ov;a,b=e0-ovend,e1+ovend
            k.face(mat,col,[L(a,o,zo),L(b,o,zo),L(b,c,ridge),L(a,c,ridge)])
            if k.h:
                k.face('wood',(120,96,78),[L(a,o,zo-.16),L(b,o,zo-.16),L(b,o,zo),L(a,o,zo)],L(0,sg,0));k.face('wood',(150,126,104),[L(a,o,zo-.16),L(b,o,zo-.16),L(b,c+sg*(hf-.05),zo-.16),L(a,c+sg*(hf-.05),zo-.16)],(0,0,-1))
                if seam: # standing seams of lead or copper
                    n=int((b-a)/seam)
                    for i in range(1,n): s=a+(b-a)*i/n;k.bar(mat,dk(col,.86),L(s,o,zo+.02),L(s,c,ridge+.02),.05)
        if k.h: k.bar(mat,dk(col,.9 if mat!='tile' else .8),L(e0,c,ridge+.04),L(e1,c,ridge+.04),.26 if mat=='tile' else .14)
    def bar(k,mat,col,p,q,w): a,b=k.w([p,q]);beam(k.M,mat,a,b,w,col)
    def butt(k,mat,col,p,o,w,d,z0,z1,cap=None,rise=1.,slab=None):
        """buttress at wall point p, outward o (unit, local), width w, depth d; sloping top"""
        o=np.array(o,float);t=np.array([-o[1],o[0]]);p=np.array(p,float);a,b=p-t*w/2,p+t*w/2;A,B=a+o*d,b+o*d;q=lambda x,z:(x[0],x[1],z)
        k.face(mat,col,[q(A,z0),q(B,z0),q(B,z1-rise),q(A,z1-rise)],(*o,0));k.face(mat,col,[q(a,z0),q(A,z0),q(A,z1-rise),q(a,z1)],(*-t,0));k.face(mat,col,[q(b,z0),q(B,z0),q(B,z1-rise),q(b,z1)],(*t,0))
        e=o*.1;k.face(cap[0] if cap else mat,cap[1] if cap else dk(col,.9),[q(A-t*.06+e,z1-rise+.02),q(B+t*.06+e,z1-rise+.02),q(b+t*.06,z1+.06),q(a-t*.06,z1+.06)])
    def ngon(k,mat,col,c,r,z0,z1,n=8,ph=None,r1=None,top=False,skip=None):
        """prism, cone stump or (r1=0) spire"""
        ph=math.pi/n if ph is None else ph;r1=r if r1 is None else r1;P=[(c[0]+math.cos(ph+2*math.pi*i/n),c[1]+math.sin(ph+2*math.pi*i/n)) for i in range(n)]
        A=[(math.cos(ph+2*math.pi*i/n),math.sin(ph+2*math.pi*i/n)) for i in range(n+1)]
        for p,q in zip(A,A[1:]):
            o=((p[0]+q[0])/2,(p[1]+q[1])/2,0);f=lambda a,R,z:(c[0]+a[0]*R,c[1]+a[1]*R,z)
            if skip and skip(f(o,r,0)): continue
            k.face(mat,col,[f(p,r,z0),f(q,r,z0)]+([f(q,r1,z1),f(p,r1,z1)] if r1>.001 else [(c[0],c[1],z1)]),o)
        if top: k.face(mat,col,[(c[0]+a[0]*r1,c[1]+a[1]*r1,z1) for a in A[:-1]])
    def statue(k,c,z,h,o,col=BRONZE,arms=0):
        """simple standing figure"""
        r=h*.16;n=8 if k.h else 4
        for a,b,ra,rb in((0,.3,1.25,.95),(.3,.56,.95,.66),(.56,.76,.66,.98),(.76,.82,.98,.36),(.82,.85,.3,.3)): k.ngon('metal',col,c,r*ra,z+h*a,z+h*b,n,r1=r*rb)
        k.ngon('metal',col,c,r*.3,z+h*.85,z+h*.9,n,r1=r*.46);k.ngon('metal',col,c,r*.46,z+h*.9,z+h,n,r1=r*.18)
        if arms and k.h:
            t=(-o[1],o[0])
            for sg in(1,-1): e=(c[0]+t[0]*sg*h*.34,c[1]+t[1]*sg*h*.34,z+h*.98);k.bar('metal',col,(c[0]+t[0]*sg*r,c[1]+t[1]*sg*r,z+h*.76),e,.13);k.bar('metal',col,e,(e[0],e[1],e[2]+(h*.3 if sg>0 else -h*.2)),.05)
class Wall:
    """flat wall from a to b (outside on the right hand), any outline, real openings.
    an opening: (kind, x, z, w, h, what, {..}) what: 'win' glass, 'blind' niche, 'door', 'louvre', 'hole'; options d depth, c colour, ty window type, fc frame, m material, in [(openings in its back)]"""
    def __init__(W,k,mat,col,a,b,prof,ops,bands,thick,cap,zb):
        W.k=k;W.a=np.array(a,float);d=np.array(b,float)-W.a;W.L=float(np.linalg.norm(d));W.d=d/W.L;W.o=np.array([W.d[1],-W.d[0]]);W.mat=mat;W.col=col
        if len(prof)==2 and np.ndim(prof[0])==0: prof=[(0,prof[0]),(W.L,prof[0]),(W.L,prof[1]),(0,prof[1])]
        W.P=Polygon(prof);W.P=W.P if W.P.is_valid else W.P.buffer(0)
        W.pane(W.P,ops,0,mat,col)
        if bands and k.h:
            H=unary_union([Polygon(shape(*o[:5])).buffer(.12) for o in ops]) if ops else Polygon();z,z1,st,bw,bc=bands
            while z<z1:
                for q in polys(W.P.intersection(box(-1,z,W.L+1,z+bw)).difference(H)): W.put(mat,bc,q,.012)
                z+=st
        if thick: # free-standing top of a gable: its thickness, its back and coping stones
            c=np.array(shapely.geometry.polygon.orient(W.P,1).exterior.coords);zm=zb if zb is not None else c[:,1].min()
            if k.h or len(c)<12:
                for p,q in zip(c,c[1:]):
                    if max(p[1],q[1])<=zm+.01: continue
                    n=(q[1]-p[1],-(q[0]-p[0]));top=n[1]>.05;k.face(cap[0] if cap and top else mat,cap[1] if cap and top else col,[W.pt(*p),W.pt(*q),W.pt(*q,-thick),W.pt(*p,-thick)],(*(W.d*n[0]),n[1]))
                    if cap and top and k.h and abs(q[1]-p[1])<.05 and abs(q[0]-p[0])>.3: W.trim(cap[0],cap[1],(p[0]+q[0])/2,abs(q[0]-p[0])+.14,p[1]-.02,p[1]+.12,.09,thick+.09)
            for q in polys(W.P.intersection(box(-9,zm,W.L+9,999))):
                v,f=tri(q);k.M.add(mat,k.w([W.pt(*t,-thick) for t in v]),f[:,::-1],v,dk(col,.95))
    def pt(W,x,z,o=0): q=W.a+W.d*x+W.o*o;return (q[0],q[1],z)
    def put(W,mat,col,poly,o):
        v,f=tri(poly if hasattr(poly,'exterior') else Polygon(poly))
        if len(f): W.k.M.add(mat,W.k.w([W.pt(*t,o) for t in v]),f,v,col)
    def pane(W,P,ops,dep,mat,col):
        k=W.k
        if not k.h:
            W.put(mat,col,P,-dep)
            for o in ops:
                kd,x,z,w,h,t=o[:6];q=o[6] if len(o)>6 else {}
                if t in('win','louvre','door'): W.put(q.get('fm','wood'),q.get('fcol',q.get('c',DARK) if t!='win' else DARK),shape(kd,x,z,w,h,1),.05)
                if q.get('in'): [W.put('wood',DARK,shape(i[0],*i[1:5],1),.06) for i in q['in'] if i[5]=='win']
            return
        S=[Polygon(shape(*o[:5])) for o in ops];R=P.difference(unary_union([s.buffer(0) for s in S])) if S else P
        for q in polys(R):
            if q.area>.002: W.put(mat,col,q,-dep)
        for o,s in zip(ops,S):
            kd,x,z,w,h,t=o[:6];q=o[6] if len(o)>6 else {};D=q.get('d',.28 if t!='blind' else .12);c=np.array(shapely.geometry.polygon.orient(s,1).exterior.coords);rc=q.get('rc',col)
            for p,r in zip(c,c[1:]): n=(p[1]-r[1],r[0]-p[0]);k.face(q.get('rm',mat),rc if abs(n[1])<.9*math.hypot(*n) else dk(rc,.85),[W.pt(*p,-dep),W.pt(*r,-dep),W.pt(*r,-dep-D),W.pt(*p,-dep-D)],(*(W.d*n[0]),n[1]))
            if t=='hole': continue
            if t=='win' and not q.get('in'):
                k.r+=1;e=k.w([W.pt(x,z,-dep-D+.02)])[0];n=k.U*W.o[0]+k.V*W.o[1];k.s.addwin(e[:2],z,n,w+.02,h+.01,q.get('ty',8),q.get('fc',(70,72,74)),k.r)
            elif q.get('in'): W.pane(s,q['in'],dep+D,q.get('m',mat),q.get('c',dk(col,.9)))
            else: W.put(q.get('m','wood' if t in('door','louvre') else mat),q.get('c',(132,88,54) if t=='door' else dk(col,.94)),s,-dep-D)
            if t=='louvre':
                for i in range(1,int(h/.3)):
                    y=z+i*.3;g=s.intersection(LineString([(x-w,y),(x+w,y)])).length
                    if g>.2: W.trim('wood',dk(q.get('c',DARK),.7),x,g,y,y+.05,-dep-D+.08,.08)
            if t=='door':
                W.trim('metal',(50,46,42),x,.05,z,z+h*.72,-dep-D+.05,.05)
                for y in(.16,.42,.66): W.trim('metal',(44,42,40),x,w*.94,z+h*y,z+h*y+.07,-dep-D+.03,.03)
            if q.get('sill'): W.face_sill(x,z,w,D+dep,q['sill'])
            if q.get('hood'): W.hood(s,q['hood'])
    def face_sill(W,x,z,w,D,col): W.k.face('granite',col,[W.pt(x-w/2-.05,z-.25,.1),W.pt(x+w/2+.05,z-.25,.1),W.pt(x+w/2,z+.12,-D+.03),W.pt(x-w/2,z+.12,-D+.03)])
    def hood(W,s,o):
        """moulding around the top of an opening: (width, out, colour)"""
        w,d,col=o;zm=s.bounds[3]-(s.bounds[3]-s.bounds[1])*.42
        for q in polys(s.buffer(w,join_style='mitre').difference(s).intersection(box(-9,zm,999,999))):
            W.put(W.mat,col,q,d);c=np.array(shapely.geometry.polygon.orient(q,1).exterior.coords)
            for a,b in zip(c,c[1:]): n=(b[1]-a[1],a[0]-b[0]);W.k.face(W.mat,col,[W.pt(*a,d),W.pt(*b,d),W.pt(*b,0),W.pt(*a,0)],(*(W.d*n[0]),n[1]))
    def trim(W,mat,col,x,w,z0,z1,o=.08,dp=None,far=False):
        """bar on the wall, front at o, depth dp"""
        k=W.k
        if not(k.h or far): return
        dp=o if dp is None else dp;q=[W.pt(x-w/2,0,o),W.pt(x+w/2,0,o),W.pt(x+w/2,0,o-dp),W.pt(x-w/2,0,o-dp)];g=lambda p,z:(p[0],p[1],z);f=(*W.o,0);d=(*W.d,0);nd=(*-W.d,0)
        k.face(mat,col,[g(q[0],z0),g(q[1],z0),g(q[1],z1),g(q[0],z1)],f);k.face(mat,col,[g(q[1],z0),g(q[2],z0),g(q[2],z1),g(q[1],z1)],d);k.face(mat,col,[g(q[3],z0),g(q[0],z0),g(q[0],z1),g(q[3],z1)],nd)
        k.face(mat,col,[g(p,z1) for p in q]);k.face(mat,dk(col,.8),[g(p,z0) for p in q],(0,0,-1))
    def disc(W,mat,col,x,z,r,o,n=20): W.put(mat,col,[(x+r*math.cos(2*math.pi*i/n),z+r*math.sin(2*math.pi*i/n)) for i in range(n)],o)
    def clock(W,x,z,r,face=(232,230,220),rim=(70,104,92),o=.06,inner=None):
        W.disc('metal',rim,x,z,r,o,20 if W.k.h else 8);W.disc('metal',face,x,z,r*.9,o+.02,20 if W.k.h else 8)
        if not W.k.h: return
        if inner: W.disc('metal',inner,x,z,r*.46,o+.04)
        for i in range(12):
            a=math.pi*i/6;c,s=math.cos(a),math.sin(a);p=lambda q,t:(x+c*q*r-s*t,z+s*q*r+c*t);W.put('metal',DARK,[p(.62,-.03*r),p(.84,-.03*r),p(.84,.03*r),p(.62,.03*r)],o+.05)
        for a,l in((2.1,.5),(-1.2,.78)): c,s=math.cos(a),math.sin(a);p=lambda q,t:(x+c*q*r-s*t,z+s*q*r+c*t);W.put('metal',GOLD,[p(-.12,-.035*r),p(l,-.03*r),p(l,.03*r),p(-.12,.035*r)],o+.07)
def steps(L,c,z0,tops,half,w0,lo=None):
    """outline of a stepped gable: tops from the middle outwards (heights), w0 half width of the top step; the last step ends at the wall ends"""
    n=len(tops);R=[];X=lambda end,i:c+(w0+(abs(end-c)-w0)*i/(n-1))*(1 if end>c else -1) if n>1 else end
    P=[(0,z0),(L,z0)]
    for i in range(n-1,-1,-1): P+=[(X(L,i),tops[i])]+([(X(L,i-1),tops[i])] if i else [])
    Q=[]
    for i in range(n-1,-1,-1): Q+=[(X(0,i),tops[i])]+([(X(0,i-1),tops[i])] if i else [])
    return P+Q[::-1]
def even(top,low,n): return [top+(low-top)*i/(n-1) for i in range(n)]
def merlons(k,mat,col,a,b,z,pitch=1.35,w=.82,h=1.25,t=.45,ends=True):
    """battlement with the forked copper caps, from a to b (outside to the right)"""
    a=np.array(a,float);d=np.array(b,float)-a;L=np.linalg.norm(d);d/=L;o=np.array([d[1],-d[0]]);n=max(2,int(round(L/pitch)));p=(L-w)/(n-1)
    if not k.h: n=max(2,n//2);p=(L-w*1.6)/(n-1);w*=1.6
    for i in range(n):
        x=w/2+i*p;q=lambda s,f,z_:(*(a+d*(x+s)-o*f),z_)
        for c,dz0,dz1,m,e in((col,0,h*.66,mat,0),(COPPER,h*.66,h*.72,'copper',.05)):
            s=w/2+e;F=[(-s,-e),(s,-e),(s,t+e),(-s,t+e)]
            for (x0,f0),(x1,f1) in zip(F,F[1:]+F[:1]): k.face(m,c,[q(x0,f0,z+dz0),q(x1,f1,z+dz0),q(x1,f1,z+dz1),q(x0,f0,z+dz1)],(*(d*(f1-f0)+o*(x1-x0)),0))
        z0,z1=z+h*.72,z+h*1.12;s=w/2+.05
        for sg in(1,-1):
            T=[(sg*s,z0),(sg*s,z1),(0,z0+.08),(0,z0)]
            for f,n_ in((-.05,o),(t+.05,-o)): k.face('copper',COPPER,[q(x_,f,y) for x_,y in T],(*n_,0))
            k.face('copper',COPPER,[q(sg*s,-.05,z0),q(sg*s,-.05,z1),q(sg*s,t+.05,z1),q(sg*s,t+.05,z0)],(*(d*sg),0));k.face('copper',dk(COPPER,1.1),[q(sg*s,-.05,z1),q(0,-.05,z0+.08),q(0,t+.05,z0+.08),q(sg*s,t+.05,z1)])
# ---------- Sankt Albani Kirke, 1906-08 ----------
def albani(s,b,M,hero):
    k=Kit(s,M,(1100,-18),(.89014,.45568),hero);BR=(164,108,88);LB=(190,136,112);TL=(206,118,80);CU=(122,92,84);Z=10.8;CR=(206,192,160);GR=(104,132,104);cap=('tile',(190,104,74))
    lan=lambda x,z,w,h,**q:('g',x,z,w,h,'win',{'d':.3,'ty':1 if h<2.2 else 8,'fc':(62,66,72),'sill':None,**q});bl=lambda x,z,w,h,**q:('g',x,z,w,h,'blind',{'d':.1,'c':LB,**q})
    # west front: wall with the five-part gable
    f=5.3;g0=8-f;bw=(f+3.8)/5;X=[g0+bw*i for i in range(6)];body=[28.5,31.3,33.9,31.3,28.5];P=[(0,Z),(11.8,Z)]
    for i in range(4,-1,-1): m=(X[i]+X[i+1])/2;P+=[(X[i+1],body[i]),(m,body[i]+1.35),(X[i],body[i])]
    P+=[(g0,21.2),(0,18.5)];O=[];hw=.46
    for i in range(5):
        m=(X[i]+X[i+1])/2;top=body[i]-.35;O.append(('o',m,body[i]-.42,.72,.72,'blind',{'d':.16,'c':(150,140,138)}))
        tiers=[(24.9,top-24.9-.25)] if i in(0,4) else [(24.9,2.6),(27.8,top-27.8-.3)] if i in(1,3) else [(24.9,2.6),(27.9,2.5),(30.8,2.4)]
        for j,(z,h) in enumerate(tiers):
            for sg in(-1,1): w_=i==2 and j==1 or i in(1,3) and j==0;O.append(('g',m+sg*.36,z,.5,h,'blind',{'d':.12,'c':LB,'in':[('g',m+sg*.36,z+.1,.24,h*.7,'win',{'d':.1,'ty':1,'fc':DARK})]} if w_ else {'d':.12,'c':LB}))
    O+=[('o',8-.1,22.6,1.3,1.3,'win',{'d':.3,'ty':1,'fc':(70,74,78)}),lan(4.15,16.6,.75,2.4),lan(1.5,15.2,.7,2.2)]
    W=k.wall('brick',BR,(-12,8),(-12,-3.8),P,O,thick=.5,cap=('tile',(146,86,66)),zb=21.5)
    W.trim('brick',CR,g0+4.55,9.1,24.15,24.55,.03)
    for i in range(6): # round shafts with pinnacles between the bays
        z1=[28.9,31.4,34.6,34.6,31.4,28.9][i];c=W.pt(X[i],0,.05)
        if hero or i in(1,2,3,4): k.ngon('brick',dk(BR,.9),c[:2],.17,24.2,z1+.5,6 if hero else 4);k.ngon('brick',dk(BR,.75),c[:2],.27,z1+.5,z1+1.6,6 if hero else 4,r1=0)
    if hero:
        for i in range(5):
            m=(X[i]+X[i+1])/2
            for sg in(-1,1):
                for t in(.25,.6,.95): W.trim('brick',dk(BR,.7),m+sg*bw/2*(1-t),.16,body[i]+1.35*t,body[i]+1.35*t+.22,.06,.5)
            c=W.pt(m,0,-.1);W.disc('metal',(70,76,96),m,body[i]-.06,.2,-.1,8)
            for a in range(6): W.trim('brick',LB,m+.24*math.cos(a*1.047),.05,body[i]-.06+.24*math.sin(a*1.047)-.04,body[i]-.06+.24*math.sin(a*1.047)+.04,-.1,.05)
    for v,z in((5.1,23.9),(-3.45,24.0),(7.7,18.4)): k.butt('brick',BR,(-12,v),(-1,0),.8,.75,Z,z,cap,1.0);k.butt('brick',BR,(-12.7,v),(-1,0),.8,.65,Z,19.3 if v!=7.7 else 16,cap,.9)
    for v0,v1 in((8,2.8),(-2.3,-3.9)):
        w=Wall(k,'granite',GRANITE,(-12.06,v0),(-12.06,v1),(Z,13.9),(),None,0,None,None)
    # porch
    hp=2.55;c=.25;L=2*hp;pr=[(0,Z),(L,Z),(L,19.0),(L-.3,19.3),(L-.3,20.7),(L-.8,20.7),(L-.8,21.7),(L-1.35,21.7),(L-1.35,22.7),(L-1.85,22.7),(L-1.85,23.9),(1.85,23.9),(1.85,22.7),(1.35,22.7),(1.35,21.7),(.8,21.7),(.8,20.7),(.3,20.7),(.3,19.3),(0,19.0)]
    O=[('r',hp,12.95,3.1,5.0,'blind',{'d':.35,'rc':(198,176,150),'m':'brick','c':BR,'in':[('r',hp,12.95,2.5,4.6,'blind',{'d':.4,'rc':(196,190,178),'rm':'granite','c':LB,'in':[('s',hp,12.95,2.1,3.0,'door',{'d':.12,'c':(172,112,66)})]+[('r',hp+t*.68,16.25,.5,.8 if t else 1.05,'win',{'d':.1,'ty':1,'fc':DARK}) for t in(-1,0,1)]})]}),
       ('r',hp,19.75,.8,1.9,'blind',{'d':.35,'c':(150,84,66)}),('o',hp-1.25,20.35,.62,.62,'blind',{'d':.08,'c':CR}),('o',hp+1.25,20.35,.62,.62,'blind',{'d':.08,'c':CR})]+[('g',hp+t*.27,22.0,.38,1.35,'blind',{'d':.15,'c':CR}) for t in(-1,1)]
    O+=[('g',hp+sg*(.85+i*.48),19.55,.3,.75,'blind',{'d':.07,'c':CR}) for sg in(-1,1) for i in range(3)]
    if not hero: O=[('r',hp,12.95,2.5,4.6,'door',{'fcol':(120,82,54)})]
    W=k.wall('brick',BR,(-14.15,c+hp),(-14.15,c-hp),pr,O,thick=.45,cap=('tile',(160,92,70)),zb=19)
    for sg in(1,-1):
        v=c+sg*(hp-.45);k.box('granite',GRANITE,-14.35,-12,min(v-.45,v+.45),max(v-.45,v+.45),Z,16.9);k.box('granite',dk(GRANITE,.75),-14.5,-12,min(v-.55,v+.55),max(v-.55,v+.55),Z,13.5)
        k.wall('brick',BR,*(((-12,c+hp),(-14.15,c+hp)) if sg>0 else ((-14.15,c-hp),(-12,c-hp))),(Z,19.3))
        if hero:
            for d in(.0,.28): k.ngon('granite',(206,202,192),(-14.3+d,c+sg*(1.42-d*.5)),.09,13.4,16.1,8);k.ngon('granite',(206,202,192),(-14.3+d,c+sg*(1.42-d*.5)),.16,16.1,16.4,8,r1=.2,top=True)
            k.box('concrete',(222,216,200),-14.39,-14.3,v-.2,v+.2,14.3,15.9)
    if hero:
        a=[(hp+1.72*math.cos(t),16.4+1.72*math.sin(t)) for t in np.linspace(0,math.pi,15)];a2=[(hp+1.56*math.cos(t),16.4+1.56*math.sin(t)) for t in np.linspace(0,math.pi,15)]
        W.put('brick',(150,160,124),Polygon([(hp-2.0,16.9),(hp-1.72,16.6)]+a[::-1][1:-1]+[(hp+1.72,16.6),(hp+2.0,16.9),(hp+2.0,18.5),(hp-2.0,18.5)]),.015);W.put('concrete',(208,198,176),Polygon(a+a2[::-1]),.03)
        for t in np.linspace(.3,math.pi-.3,5): W.disc('concrete',(224,218,202),hp+1.66*math.cos(t),16.4+1.66*math.sin(t),.24,.09,6)
        W.trim('concrete',(226,220,204),hp,4.4,18.75,19.05,.03)
        for z,wd in((19.15,4.3),(20.05,1.9),(20.45,4.0),(21.8,2.6)): [W.trim('brick',GR,hp+sg*(wd/4+.25),wd/2-.5,z,z+.17,.025) for sg in((-1,1) if wd!=2.6 else (0,))] if wd!=2.6 else W.trim('brick',GR,hp,2.6,z,z+.15,.025)
        q=W.pt(hp,0,-.1);k.statue(q[:2],19.95,1.5,(-1,0),(168,112,62));q=W.pt(hp,0,.06);k.bar('wood',(150,92,50),(*q[:2],22.05),(*q[:2],23.35),.12);k.bar('wood',(150,92,50),(q[0],q[1]-.35,23.0),(q[0],q[1]+.35,23.0),.12)
        for i in range(3): k.box('granite',(196,188,176),-15.6+i*.4,-14.2,c-2.3+i*.2,c+2.3-i*.2,Z,12.45+i*.17)
    k.gable('tile',TL,'u',c,hp,-13.75,-12,19.3,23.1,ov=.25)
    # tower: shaft, belfry, four gables and the spire that grows out of them
    T=(-12.25,-6.4,-9.25,-3.8);cu,cv=-9.33,-6.53;C=[(T[0],T[3]),(T[0],T[2]),(T[1],T[2]),(T[1],T[3])]
    for i in range(4):
        p,q=C[i],C[(i+1)%4];L=math.dist(p,q);m=L/2;lo=20 if i==3 else Z;O=[]
        for sg in(-1,1):
            x=m+sg*1.12;O.append(('g',x,34.0,1.45,4.1,'blind',{'d':.18,'c':BR,'in':[('g',x,34.1,.95,2.5,'louvre',{'d':.3,'c':(150,52,46)}),('g',x-.24,36.75,.3,.75,'blind',{'d':.15,'c':DARK}),('g',x+.24,36.75,.3,.75,'blind',{'d':.15,'c':DARK})]}))
            if not hero: O[-1]=('g',x,34.1,1.1,3.6,'louvre',{'c':(120,50,44)})
            if i<3: O+=[('g',x,29.0,.95,3.3,'blind',{'d':.12,'c':BR,'in':[lan(x,29.5,.68,2.3)]}) if hero else lan(x,29.5,.7,2.3),('g',x,25.1,.95,3.3,'blind',{'d':.12,'c':BR,'in':[lan(x,25.5,.68,2.3)]}) if hero else lan(x,25.5,.7,2.3)]
        O+=[('o',m+t,z,d,d,'blind',{'d':.08,'c':(222,212,194)}) for t,z,d in((-1.9,40.9,.42),(1.9,40.9,.42),(-.95,42.6,.42),(.95,42.6,.42),(0,44.3,.4))]
        O+=[('s',m+t*.55,40.75,.36,.8,'blind',{'d':.2,'c':DARK if t else (150,52,46)}) for t in(-1,0,1)]
        if i<2: O.append(('o',m,22.7,.9,.9,'win',{'d':.25,'ty':1,'fc':DARK}))
        if i==1: O.append(lan(m,17.5,.7,1.8))
        W=k.wall('brick',BR,p,q,[(0,lo),(L,lo),(L,41),(m,46.3),(0,41)],O if hero else [o for o in O if o[5] in('louvre','win')])
        W.trim('brick',(196,120,92),m,L+.16,33.35,33.6,.09);W.trim('granite',(150,140,130),m,L+.12,39.0,39.15,.07)
        for z in(38.3,): W.trim('brick',CR,m,L-.3,z,z+.18,.02)
        if lo==Z: k.face('granite',dk(GRANITE,.9),[W.pt(-.06,Z,.06),W.pt(L+.06,Z,.06),W.pt(L+.06,13.4,.06),W.pt(-.06,13.4,.06)],(*W.o,0))
        a=W.pt(m,46.38,.14);tp=(cu,cv,61.6);p3,q3=W.pt(-.1,40.95,.1),W.pt(L+.1,40.95,.1)
        k.face('copper',CU,[p3,a,tp],(*W.o,1.));k.face('copper',dk(CU,1.08),[a,q3,tp],(*W.o,1.))
        if hero:
            for e in(p3,a): k.bar('copper',dk(CU,.85),e,tp,.1)
            for e,g in((p3,a),(q3,a)): k.bar('copper',dk(CU,.8),e,g,.14)
            for t in(.25,.5,.75):
                for e in(p3,q3): r=[a[j]+(e[j]-a[j])*t for j in range(3)];k.bar('copper',dk(CU,.9),r,[r[j]+(tp[j]-r[j])*(1-t*.55) for j in range(3)],.045)
    k.ngon('metal',CU,(cu,cv),.12,61.2,62.3,6);k.ngon('metal',GOLD,(cu,cv),.34,62.2,62.5,8,r1=.34);k.ngon('metal',GOLD,(cu,cv),.34,62.5,62.75,8,r1=.1)
    if hero: k.bar('metal',GOLD,(cu,cv,62.7),(cu,cv,64.3),.07);k.bar('metal',GOLD,(cu,cv-.4,63.8),(cu,cv+.4,63.8),.07)
    # stair turret and the little west entrance beside it
    t=(-12.55,-8.1);k.ngon('brick',BR,t,1.62,Z,21.6,8);k.ngon('brick',dk(BR,.9),t,1.72,21.3,21.65,8);k.ngon('copper',(98,86,82),t,1.95,21.6,25.9,8,r1=0);k.ngon('granite',dk(GRANITE,.9),t,1.68,Z,13.3,8)
    if hero:
        for a in range(8):
            an=2*math.pi*a/8;o=np.array([math.cos(an),math.sin(an)]);d=np.array([-o[1],o[0]])
            if o[0]>.3: continue
            p=np.array(t)+o*1.52
            for z in(18.0,14.6): Wall(k,'brick',LB,p-d*.38,p+d*.38,(z-.15,z+2.0),[lan(.38,z,.5,1.75,d=.03)],None,0,None,None)
    k.wall('brick',BR,(-13.75,-3.9),(-13.75,-7.0),(Z,16.6),[('g',1.45,13.0,1.15,2.9,'door',{'d':.25,'c':(190,140,84)})]);k.wall('brick',BR,(-12,-3.9),(-13.75,-3.9),[(0,Z),(1.75,Z),(1.75,16.6),(0,18.4)]);k.face('tile',TL,[(-13.95,-3.8,16.5),(-13.95,-7.2,16.5),(-12.1,-7.2,18.5),(-12.1,-3.8,18.5)])
    # nave and chancel
    k.gable('tile',TL,'u',0,4.55,-11.5,8.6,26.0,33.4,ov=.4);k.gable('tile',TL,'u',-.05,3.75,8.6,14.3,25.7,31.9,ov=.35)
    bays=[(-4.6,-3.0),(-.2,1.6),(4.8,6.4)]
    for sg in(-1,1):
        a,e=((-6.4,-4.5),(8.6,-4.5)) if sg<0 else ((8.6,4.6),(-12,4.6));X0=(lambda u:u+6.4) if sg<0 else (lambda u:8.6-u);ws=[u for q in bays for u in q]+([-9.6,-8] if sg>0 else [])
        W=k.wall('brick',BR,a,e,(18,26.2),[lan(X0(u),20.9,.95,3.1,d=.35) for u in ws]);W.trim('brick',(190,116,92),W.L/2,W.L,25.3,25.5,.06)
        for u in(-2.3,3.2,8.3): k.butt('brick',BR,(u,sg*4.5),(0,sg),.55,.9,18.2,24.6,cap,1.5)
        a,e=((8.6,-3.8),(14.6,-3.8)) if sg<0 else ((14.6,3.7),(8.6,3.7));k.wall('brick',BR,a,e,(18,25.9),[('g',3.0,21.2,1.7,3.3,'win',{'d':.35,'fc':(190,178,156)})])
    k.wall('brick',BR,(8.55,-4.6),(8.55,4.6),[(0,25),(9.2,25),(9.2,26),(4.6,33.3),(0,26)])
    nl=lambda v,z,h:('g',v,z,.6,h,'blind',{'d':.1,'c':LB})
    k.wall('brick',BR,(14.6,-4.3),(14.6,4.3),steps(8.6,4.3,Z,[33.3,32.0,30.6,29.1,27.5,26.1],4.3,.5),[nl(4.3+i*.95,24.2,h) for i,h in((-3,2.0),(-2,3.7),(-1,5.2),(0,6.8),(1,5.2),(2,3.7),(3,2.0))],thick=.5,cap=('tile',(176,98,72)),zb=20)
    # aisles with their lower roofs
    k.face('tile',TL,[(-6.4,-8.05,17.9),(14.4,-8.05,17.9),(14.4,-4.4,20.5),(-6.4,-4.4,20.5)]);k.face('tile',TL,[(14.6,8.35,17.9),(-12,8.35,17.9),(-12,4.5,20.9),(14.6,4.5,20.9)])
    ws=[-5.4,-4.0,-.6,.7,9.6,10.9,12.4];W=k.wall('brick',BR,(-6.4,-7.7),(14.5,-7.7),(Z,18.15),[lan(u+6.4,14.5,.65,2.2) for u in ws]);W.trim('granite',dk(GRANITE,.9),W.L/2,W.L,Z,13.3,.06);W.trim('brick',(190,116,92),W.L/2,W.L,17.6,17.8,.06)
    W=k.wall('brick',BR,(14.8,8),(-12,8),(Z,18.15),[lan(14.8-u+t,14.3,.7,2.6) for u in(-9.2,-3.7,11.5) for t in(-.55,.55)]);W.trim('granite',dk(GRANITE,.9),W.L/2,W.L,Z,13.3,.06)
    for c_ in(.9,5.8): # cross gables of the north aisle
        k.gable('tile',TL,'v',c_,2.2,4.4,7.8,18.4,21.5,ov=.1);W=k.wall('brick',BR,(c_+2.3,8.04),(c_-2.3,8.04),[(0,14),(4.6,14),(4.6,18.6),(2.3,22.0),(0,18.6)],[lan(2.3+t,14.5,.75,2.9) for t in(-.6,.6)]+[('o',2.3,18.2,1.0,1.0,'win',{'d':.2,'ty':1,'fc':DARK})],thick=.35,cap=('tile',(176,98,72)),zb=18.3)
    for u in(-11.6,-6.65,-.95,3.35,8.2,14.3): k.butt('brick',BR,(u,8),(0,1),.7,.85,Z,17.4,cap,1.2)
    for u in(-6.6,-1.8): k.butt('brick',BR,(u,-7.7),(0,-1),.7,.8 if u>-3 else 2.4,Z,17.4 if u>-3 else 22,cap,1.2)
    for sg,v0,v1,z0_,z1_ in((-1,-8.0,-4.3,18.6,21.6),(1,4.3,8.3,21.6,18.6)):
        n=4;q=[(0,Z),(v1-v0,Z)];st=[(v0+(v1-v0)*i/n,v0+(v1-v0)*(i+1)/n,(z0_+(z1_-z0_)*(i+.5)/n)+.5) for i in range(n)]
        for a,e,z in st[::-1]: q+=[(e-v0,z),(a-v0,z)]
        k.wall('brick',BR,(14.62,v0),(14.62,v1),q,thick=.45,cap=('tile',(176,98,72)),zb=17.5)
    # chapel of St. Knud and the two small spires
    c=(5.35,-7.95);k.ngon('brick',BR,c,3.15,Z,18.5,8,skip=lambda o:o[1]>-6);k.ngon('granite',dk(GRANITE,.9),c,3.21,Z,13.3,8,skip=lambda o:o[1]>-6);k.ngon('tile',TL,c,3.5,18.35,22.4,8,r1=0)
    if hero:
        for a in range(8):
            o=np.array([math.cos(a*math.pi/4),math.sin(a*math.pi/4)])
            if o[1]>.1: continue
            d=np.array([-o[1],o[0]]);p=np.array(c)+o*2.93;Wall(k,'brick',LB,p-d*.8,p+d*.8,(14.1,17.7),[lan(.8,14.4,.9,2.6,d=.02)],None,0,None,None)
    c=(3.0,-.05);k.ngon('copper',(112,92,86),c,.62,32.4,35.6,8);k.ngon('copper',(118,90,82),c,.8,35.5,41.7,8,r1=0);k.bar('metal',GOLD,(*c,41.5),(*c,42.9),.06) if hero else None
    if hero:
        for a in range(8): o=(math.cos(a*math.pi/4),math.sin(a*math.pi/4));k.face('wood',DARK,[(c[0]+o[0]*.585-o[1]*t,c[1]+o[1]*.585+o[0]*t,z) for t,z in((-.15,33.9),(.15,33.9),(.15,35.1),(-.15,35.1))],(*o,0))
    c=(14.0,4.5);k.ngon('brick',BR,c,1.05,Z,27.3,8);k.ngon('concrete',(190,184,172),c,1.12,26.0,28.4,8);k.ngon('copper',(150,126,104),c,1.3,28.3,32.9,8,r1=0)
# ---------- Vor Frue Kirke, 13th century ----------
def frue(s,b,M,hero):
    k=Kit(s,M,(1379,135),(.95391,.30009),hero);BR=(156,118,96);LB=(176,136,112);PB=(138,138,134);TC=(80,86,82);Z=8.6;gcap=('granite',(150,142,134));cp=('tile',(150,90,72))
    win=lambda x,z,w,h,kd='g',**q:(kd,x,z,w,h,'blind',{'d':.18,'c':LB,'in':[(kd,x,z+.25,w-.5,h-.45,'win',{'d':.28,'ty':8,'fc':(54,58,64),'sill':(120,118,116)})]}) if hero else (kd,x,z+.25,w-.4,h-.4,'win')
    def base(W,z=12.1): W.trim('granite',(112,108,106),W.L/2,W.L+.1,Z,z,.07);W.trim('granite',(96,94,94),W.L/2,W.L+.16,Z,z-.75,.14)
    # tower with the ridge across the church
    T=(-28,-18.85,-4,6.0);tc=-23.42;k.gable('metalroof',TC,'v',tc,4.55,T[2]+.4,T[3]-.4,30.1,35.1,ov=.2,seam=.75)
    for i,(p,q) in enumerate([((T[0],T[2]),(T[1],T[2])),((T[1],T[3]),(T[0],T[3])),((T[0],T[3]),(T[0],T[2])),((T[1],T[2]),(T[1],T[3]))]):
        L=math.dist(p,q);m=L/2;O=[]
        for sg in(-1,1):
            x=m+sg*1.28
            if hero: O+=[('r',x,25.9,1.9,2.9,'blind',{'d':.18,'c':BR,'in':[('r',x+t*.42,26.0,.55,1.9,'louvre',{'d':.35,'c':(52,48,46)}) for t in(-1,1)]}),('s',x,21.7,1.9,2.0,'blind',{'d':.18,'c':BR,'in':[('s',x,21.9,.8,1.25,'louvre',{'d':.3,'c':(52,48,46)})]})]
            else: O+=[('r',x,26,1.3,1.9,'louvre',{'c':(70,56,50)}),('s',x,21.9,.8,1.25,'louvre',{'c':(70,56,50)})]
        if i<2:
            if i==0: O.append(win(4.55,13.0,2.1,4.2))
            G=[('g',m+t*1.15,z,.72,h,'blind',{'d':.14,'c':LB if abs(t)>1 else dk(BR,.9)}) for t,z,h in((-3,29.9,1.3),(-2,29.9,2.0),(-1,29.9,2.9),(1,29.9,2.9),(2,29.9,2.0),(3,29.9,1.3))]+[('g',m,32.6,.9,2.3,'blind',{'d':.14,'c':LB})]
            if hero: O+=G
            W=k.wall('brick',BR,p,q,steps(L,m,Z,even(36.0,30.7,7),m,.55),O,thick=.5,cap=cp,zb=29.5);W.clock(m,31.6,.62)
        else:
            if i==2: O.append(('g',4.95,11.0,2.9,5.5,'blind',{'d':.3,'c':LB,'in':[('g',4.95,11.0,2.2,5.0,'blind',{'d':.3,'c':dk(BR,.9),'in':[('g',4.95,11.0,1.6,3.6,'door',{'d':.2,'c':(104,72,50)})]})]}) if hero else ('g',4.95,11,2,4.5,'door',{'c':(90,64,46)}))
            W=k.wall('brick',BR,p,q,(Z if i==2 else 17,30.3),O)
        W.trim('brick',dk(BR,.85),m,L+.1,20.8,20.98,.06);W.trim('brick',dk(BR,.85),m,L+.08,29.3,29.5,.05)
        if i<3: base(W,11.6)
    # roofs of lead
    k.gable('metalroof',PB,'u',.5,5.9,-18.85,3,18.2,23.9,ov=.25,seam=.85);k.gable('metalroof',PB,'u',.1,5.35,10.2,25.6,17.6,23.9,ov=.25,seam=.85);k.gable('metalroof',PB,'v',3.35,6.65,-14.5,14.2,18.7,24.5,ov=.2,seam=.85)
    k.gable('metalroof',PB,'v',19.75,3.85,-11.4,-4.5,14.6,18.5,ov=.2,seam=.85)
    WA=[((-18.85,-5.45),(-3.35,-5.7),18.2,[win(5.1,13.0,2.1,3.9),win(13.2,13.0,2.1,3.8)]),((-3.35,6.4),(-18.85,6.5),18.2,[win(1.6,13.2,2.1,3.9),win(9.3,13.2,2.1,3.9)]),
        ((10,-5.2),(25.7,-5.4),17.6,[win(2.9,13.4,1.9,3.6)]),((25.8,5.35),(10.1,5.6),17.6,[win(4.3,13.3,2.1,3.9),win(11.9,13.3,1.9,3.6)]),
        ((9.9,-14.9),(10.0,-5.2),18.7,[win(4.9,13.4,1.9,4.1)]),((-3.35,-5.7),(-3.35,-14.9),18.7,[win(4.6,13.4,1.9,4.1)]),((10.2,5.6),(10.1,14.4),18.7,[win(4.4,13.4,1.9,4.1)]),((-3.3,14.6),(-3.35,6.4),18.7,[('r',5.9,10.7,1.5,2.9,'blind',{'d':.15,'c':LB,'in':[('s',5.9,10.7,1.0,2.0,'door',{'d':.1,'c':(226,224,218)})]})])]
    for p,q,e,O in WA:
        W=k.wall('brick',BR,p,q,(Z,e+.15),O);base(W);W.trim('brick',LB,W.L/2,W.L,e-.35,e-.15,.07)
        if hero: [W.trim('brick',dk(BR,.85),.25+i*.5,.22,e-.55,e-.35,.06) for i in range(int(W.L/.5))]
    # transept gables
    for p,q,xs,bt in(((-3.35,-14.9),(9.9,-15.0),(3.7,9.4),[(6.55,.75,19.6)]),((10.1,14.5),(-3.3,14.6),(3.35,8.6),[(5.9,1.1,19.0),(11.3,1.1,18.0)])):
        L=math.dist(p,q);W=k.wall('brick',BR,p,q,steps(L,L/2,Z,even(25.8,20.0,8),L/2,.5),[win(x,12.8,2.1,3.9) for x in xs]+[('r',L/2+t*1.5,19.9,.7,h,'blind',{'d':.1,'c':LB}) for t,h in((-2,1.1),(-1,2.4),(0,3.6),(1,2.4),(2,1.1))]*hero,thick=.5,cap=('granite',(186,180,170)) if p[1]>0 else cp,zb=18.3);base(W)
        for z in(19.0,19.45): W.trim('brick',LB,L/2,L-.6,z,z+.13,.04)
        for x,d,z in bt: c=W.pt(x,0);k.butt('brick',BR,c[:2],W.o,.95,d,Z,z,('metalroof',PB),1.0)
        for x,o in((0,W.o-W.d),(L,W.o+W.d)): c=W.pt(x,0);k.butt('brick',BR,c[:2],o/np.linalg.norm(o),.9,.9,Z,17.6,('metalroof',PB),1.0)
    L=10.9;k.wall('brick',BR,(10.25,-5.4),(10.25,5.5),steps(L,L/2,17.5,even(25.0,18.9,8),L/2,.4),thick=.45,cap=cp,zb=17.5)
    # east end: three round lancets, niches and a raked gable
    L=10.75;O=[('r',5.25+t*1.75,13.9,.95,h+.45,'blind',{'d':.18,'c':LB,'in':[('r',5.25+t*1.75,14.1,.55,h,'win',{'d':.22,'ty':1,'fc':(196,204,200)})]}) if hero else ('r',5.25+t*1.75,14.1,.55,h,'win') for t,h in((-1,2.7),(0,3.3),(1,2.7))]
    O+=[('r',L/2+t*1.25,18.2,.7,h,'blind',{'d':.12,'c':LB}) for t,h in((-2,1.5),(-1,3.0),(0,4.3),(1,3.0),(2,1.5))]*hero
    W=k.wall('brick',BR,(25.7,-5.4),(25.85,5.35),[(0,Z),(L,Z),(L,17.9),(L/2,24.4),(0,17.9)],O,thick=.4,cap=('granite',(140,130,122)),zb=17.4);base(W);W.trim('brick',LB,L/2,L,17.5,17.7,.08)
    if hero: [W.trim('brick',dk(BR,.85),.25+i*.5,.24,17.2,17.5,.07) for i in range(21)]
    # sacristy and stair turret
    for p,q,pr,O in(((15.9,-11.6),(23.55,-11.7),[(0,Z),(7.65,Z),(7.65,14.9),(3.83,19.0),(0,14.9)],[('r',2.9,12.5,.75,1.4,'win',{'ty':1,'fc':DARK}),('r',4.8,12.5,.75,1.4,'win',{'ty':1,'fc':DARK}),('r',2.6,15.3,.6,1.2,'blind',{}),('r',3.83,15.3,.75,2.0,'blind',{}),('r',5.1,15.3,.6,1.2,'blind',{})]),((23.6,-11.7),(23.6,-5.3),(Z,14.7),[('r',2.2,12.3,.75,1.5,'win',{'ty':1,'fc':DARK}),('r',4.2,12.3,.75,1.5,'win',{'ty':1,'fc':DARK})]),((15.9,-5.2),(15.9,-11.6),(Z,14.7),[('r',3.2,11.0,1.2,2.4,'door',{})])):
        W=k.wall('brick',BR,p,q,pr,O,thick=.3 if len(pr)>2 else 0,cap=cp,zb=14.6);base(W,11.3)
    k.ngon('brick',BR,(-18.75,6.2),1.75,Z,14.9,12 if hero else 8);k.ngon('brick',LB,(-18.75,6.2),1.83,14.7,15.0,12 if hero else 8);k.ngon('metalroof',PB,(-18.75,6.2),1.98,14.95,16.7,12 if hero else 8,r1=0)
    k.butt('brick',BR,(-19,-4.6),(-.6,-.8),1.0,1.3,Z,17.8,('metalroof',PB),1.1);k.butt('brick',BR,(25.7,-5.4),(.7,-.7),.7,.7,Z,16,gcap,1.)
    if hero:
        for v in(T[2],T[3]): k.bar('metal',(90,92,94),(tc,v*.95,35.9),(tc,v*.95,37.8),.05);k.ngon('metal',GOLD,(tc,v*.95),.16,37.1,37.4,6)
# ---------- Sct. Hans Kirke, 13th-15th century ----------
def hans(s,b,M,hero):
    k=Kit(s,M,(872,283),(.99855,-.05378),hero);BR=(178,134,108);LB=(198,154,126);TL=(200,112,76);ST=(214,188,152);Z=11.3;cp=('tile',(176,104,78));tc=('tile',(202,116,82))
    win=lambda x,z,w,h,kd='g',ty=8,hood=None,st=.5,**q:(kd,x,z,w+st,h+st*.6,'blind',{'d':.2,'c':LB,'hood':hood,'in':[(kd,x,z+.15,w,h-.1,'win',{'d':.32,'ty':ty,'fc':(58,60,66),'sill':(176,172,166)})]}) if hero else (kd,x,z+.15,w,h,'win')
    k.gable('tile',TL,'u',.15,5.0,-19,27.4,26.0,31.6,ov=.3);k.face('tile',TL,[(27.4,-5.15,25.66),(27.5,-5.15,25.66),(28.7,.15,31.6),(27.4,.15,31.6)]);k.face('tile',TL,[(27.4,5.45,25.66),(30.0,5.45,25.66),(28.7,.15,31.6),(27.4,.15,31.6)])
    # nave walls; the east half is striped
    for sg in(-1,1):
        p,q=((10.3,-4.9),(27.6,-5.1)) if sg<0 else ((30.1,5.3),(10.3,5.5));xs=(2.2,8.1,13.9) if sg<0 else (4.5,)
        W=k.wall('brick',BR,p,q,(Z,26.2),[win(x,18.0,2.0,5.7) for x in xs]+([('g',6.3,13.2,1.5,2.8,'blind',{})] if sg>0 else []),bands=(15.2,25.6,.62,.2,ST));W.trim('brick',dk(BR,.85),W.L/2,W.L,25.75,26.0,.1)
        if sg<0: W.trim('brick',LB,W.L/2,W.L,16.9,17.1,.06)
        k.wall('brick',BR,*(((-19,-4.8),(-16.9,-4.8)) if sg<0 else ((-15.9,5.3),(-19,5.3))),(Z,26.1))
    # east gable
    L=10.9;c=5.35;lv=[33.6,32.3,31.0,29.7,28.4,27.2]
    O=[('s',1.45,15.6,.85,1.5,'blind',{'d':.3,'c':dk(BR,.6)}),('g',9.2,14.9,1.1,2.2,'blind',{'d':.15,'c':(206,202,190)}),('o',9.2,19.0,1.7,1.7,'blind',{'d':.1,'c':dk(BR,.75)}),('o',1.5,19.4,1.2,1.2,'blind',{'d':.05,'c':(186,164,120)})]
    O+=[('r',c+t*2.05,26.4,1.05,2.4,'blind',{'d':.14,'c':LB}) for t in(-1,1)]
    O.append(('g',c,26.3,1.35,4.6,'blind',{'d':.15,'c':BR,'in':[('g',c,28.5,.6,1.5,'louvre',{'d':.2,'c':(70,58,50)}),('s',c,26.8,.55,.8,'louvre',{'d':.2,'c':(70,58,50)})]}))
    W=k.wall('brick',BR,(27.6,-5.2),(30.2,5.45),steps(L,c,Z,lv,c,.62),O+[('s',c,16.5,4.7,9.2,'hole',{'d':.01})] if hero else [],bands=(17.2,26.0,.62,.2,ST),thick=.6,cap=cp,zb=25.9)
    o=.3;F=Wall(k,'brick',LB,W.pt(c-2.75,0,o)[:2],W.pt(c+2.75,0,o)[:2],(Z,26.0),[('g',2.75,16.6,4.3,8.5,'blind',{'d':.3,'c':dk(LB,.95),'in':[('g',2.75,16.6,3.7,8.1,'blind',{'d':.25,'c':LB,'in':[('g',2.75,16.9,3.1,7.5,'win',{'d':.3,'ty':8,'fc':(60,62,68),'sill':(180,178,172)})]})]})] if hero else [('g',2.75,16.8,3.4,7.8,'win')],(Z,26,9,.01,LB),0,None,None)
    for x,w_ in((c-2.75,1),(c+2.75,-1)): k.face('brick',BR,[W.pt(x,Z,0),W.pt(x,Z,o),W.pt(x,26,o),W.pt(x,26,0)],(*(-W.d*w_),0))
    k.face('granite',(150,128,110),[W.pt(c-2.85,26.25,0),W.pt(c+2.85,26.25,0),W.pt(c+2.85,25.98,o+.1),W.pt(c-2.85,25.98,o+.1)])
    F.trim('granite',(184,182,176),2.75,5.0,16.15,16.4,.22)
    if hero:
        for i in range(12): F.put('brick',dk(BR,.55),shape('r',.75+i*.34+(.5 if i>5 else 0)*.5,15.1,.18,.5,1),.01)
        W.disc('granite',(120,104,92),9.2,19.85,.5,-.05,12);W.disc('brick',LB,9.2,19.85,.22,-.03,8)
        for a in range(12): W.disc('brick',LB,9.2+.62*math.cos(a*.5236),19.85+.62*math.sin(a*.5236),.1,-.04,6)
        for x in(8.3,9.0,9.7,10.3): W.put('brick',ST,shape('g',x,21.8,.2,.8,1),.02)
    # six cross gables
    G=[(-11.5,5.2,-12.6,-1,28.7,23.3,30.7,7,(17.3,4.7),None),(-2.6,3.75,-12.5,-1,28.0,24.0,30.0,6,(17.0,4.9),None),(5.8,4.5,-15.2,-1,28.6,23.3,30.0,7,(18.3,3.6),1),
       (-11.5,4.6,12.05,1,27.4,22.9,29.8,6,(17.0,4.4),None),(-2.6,4.2,12.1,1,27.1,22.9,29.6,6,(17.0,4.4),None),(5.9,4.5,16.85,1,27.7,22.6,29.2,7,(17.5,4.2),None)]
    for u,hf,v,sg,rz,ez,top,n,(wz,wh),door in G:
        k.gable('tile',TL,'v',u,hf,min(v-sg*.4,0),max(v-sg*.4,0),ez,rz,ov=.05);p,q=((u-hf,v),(u+hf,v)) if sg<0 else ((u+hf,v),(u-hf,v));L=2*hf;c=hf;HD=(.16,.09,LB)
        O=[win(c+.15,wz,1.9,wh,st=.35,hood=HD),('o',c,25.0 if top>29.9 else 24.4,1.2,1.2,'blind',{'d':.12,'c':dk(BR,.75)}),('s',c,26.45 if top>29.9 else 25.8,.3,1.6,'blind',{'d':.1,'c':dk(BR,.85)})]
        if not hero: O=O[:1]
        if door: O.append(('r',c,14.1,1.6,2.4,'door',{'d':.25,'c':(190,118,66)}))
        W=k.wall('brick',BR,p,q,steps(L,c,Z,even(top,top-(n-1)*1.02,n),c,.65),O,thick=.5,cap=cp,zb=ez-.5)
        for x0,x1,z in((.5,c-1.9,20.8),(c+2.2,L-.5,20.8),(.4,1.6,22.1),(L-1.6,L-.4,22.1)):
            if x1-x0>.3: W.trim('brick',LB,(x0+x1)/2,x1-x0,z,z+.16,.07)
        for x in(.95,L-.95): W.put('metal',(58,48,42),[(x-.07,23.0),(x+.07,23.0),(x+.07,24.0),(x-.07,24.0)],.03) if hero else None
        W.trim('granite',(150,142,134),c,L+.06,Z,13.55,.05)
        if door and hero: k.box('granite',(190,184,176),*sorted((u-1.3,u+1.3)),v-1.2,v,Z,13.9)
    for a,e,o,ez in(((-16.7,-4.8),(-16.7,-12.6),0,23.5),((10.3,-15.2),(10.3,-4.9),1,23.5),((1.3,-12.4),(1.3,-15.2),0,23.5),((-16.1,12.05),(-16.1,5.3),0,23.1),((10.4,5.5),(10.4,16.85),1,22.8),((1.4,16.85),(1.4,12.1),0,22.8)):
        L=math.dist(a,e);O=[('g',L*.32,14.6,1.5,6.2,'blind',{'d':.2}),('g',L*.7,14.2,2.5,7.2,'blind',{'d':.2})] if L>9 else [win(L/2,17.0,1.4,4.0)] if L>6 and a[0]<0 else []
        k.wall('brick',BR,a,e,(Z,ez+.05),O)
    for p,o,z in(((-16.7,-12.6),(-.7,-.7),19.6),((-6.25,-12.55),(0,-1),20.0),((1.3,-15.2),(-.7,-.7),18.8),((10.3,-15.2),(.7,-.7),18.8),((1.4,16.8),(-.7,.7),18.8),((10.4,16.8),(.7,.7),18.8),((-16.1,12),(-.7,.7),18.8),((-6.9,12.05),(0,1),19)): k.butt('brick',BR,p,np.array(o)/np.linalg.norm(o),1.05 if abs(o[0])>.1 else .8,1.0,Z,z,tc,1.3)
    # sacristy
    k.gable('tile',TL,'v',17.9,3.85,4.9,11.7,18.6,23.3,ov=.15);W=k.wall('brick',BR,(21.75,12),(14.05,12),steps(7.7,3.85,Z,even(25.0,19.8,5),3.85,.5),[win(3.85,14.6,1.1,2.4,ty=1,st=.3)],thick=.45,cap=cp,zb=18.3)
    k.wall('brick',BR,(21.75,5.5),(21.75,12),(Z,18.8),[('g',2.0,14.5,.75,1.9,'win',{'ty':1,'fc':DARK,'sill':(190,188,180)}),('g',3.3,14.5,.75,1.9,'win',{'ty':1,'fc':DARK,'sill':(190,188,180)}),('r',5.2,13.3,1.1,2.3,'door',{'c':(190,150,84)})]);k.wall('brick',BR,(14.05,12),(14.05,5.5),(Z,18.8),[('g',3.2,14.5,.8,1.9,'win',{'ty':1,'fc':DARK})])
    # west tower
    T=(-26.7,-18.9,-4.85,5.4);m=-22.8;k.gable('tile',(186,104,74),'v',m,3.9,T[2]+.45,T[3]-.45,31.0,34.8,ov=.15)
    for i,(p,q) in enumerate([((T[0],T[2]),(T[1],T[2])),((T[1],T[3]),(T[0],T[3])),((T[0],T[3]),(T[0],T[2])),((T[1],T[2]),(T[1],T[3]))]):
        L=math.dist(p,q);c=L/2
        if i<2:
            O=[('g',c,31.8,2.1,3.1,'blind',{'d':.15,'c':BR,'in':[('g',c+t*.48,32.0,.7,2.1,'louvre',{'d':.35,'c':(70,60,54)}) for t in(-1,1)]}) if hero else ('g',c,32,1.6,2.1,'louvre',{'c':(70,60,54)}),win(c+(.7 if i==0 else 0),17.0,1.7,4.5,st=.35)]
            if hero: O.append(('r',c,27.2,1.0,1.3,'blind',{'d':.15,'c':LB,'in':[('r',c,27.3,.6,1.0,'louvre',{'d':.2,'c':(80,64,52)})]}))
            W=k.wall('brick',BR,p,q,steps(L,c,Z,even(37.6,33.7,5),c,.55),O,thick=.5,cap=cp,zb=30.6)
            W.trim('metal',(96,112,124),c,1.3,29.25,30.55,.05,None,True);W.clock(c,29.9,.5,(206,216,226),(120,140,156),.07)
            W.trim('brick',LB,c,L-1.8,31.15,31.35,.08)
            if hero: [W.trim('brick',LB,1.1+j*.36,.18,30.9,31.15,.07) for j in range(int((L-2)/.36))];[W.put('metal',(58,48,42),[(x-.08,30.3),(x+.08,30.3),(x+.08,31.3),(x-.08,31.3)],.03) for x in(.8,L-.8)]
            for x in(0,L): a=W.pt(x+(.5 if x==0 else -.5),0);k.butt('brick',BR,a[:2],W.o,1.1,.75,Z,25.6,tc,1.2);k.butt('brick',BR,a[:2],W.o,1.15,1.3,Z,21.4,tc,1.2)
        else: k.wall('brick',BR,p,q,(Z if i==2 else 24,31.1),[('r',L/2,27.4,.7,1.4,'louvre',{'c':(80,64,52)})])
    for v in(-4.0,4.5): k.butt('brick',BR,(-26.7,v),(-1,0),1.1,1.1,Z,24.6,tc,1.3)
# ---------- Odense Raadhus: the front of 1881-83 and the building of 1955 behind it ----------
def raad(s,b,M,hero):
    k=Kit(s,M,(967,-44),(.87726,.48001),hero);BR=(184,114,88);DB=(150,92,72);NB=(168,108,86);WH=(226,223,214);WF=(238,238,234);RF=(84,86,88);Z=9.6;F=-30.15;BK=-16.45
    sq=lambda x,z=15.0,w=1.35,h=2.0:('s',x,z,w,h,'win',{'d':.22,'ty':0,'fc':WF,'rc':dk(WH,.95)})
    def twin(x,z,n=False):
        """pointed window in two lights with a white column"""
        if not hero: return ('g',x,z,1.5,3.0,'win')
        return ('g',x,z,1.75,3.3,'blind',{'d':.22,'c':DB,'in':[('r',x+t*.42,z+.1,.68,2.15,'win',{'d':.14,'ty':0,'fc':WF}) for t in(-1,1)]+[('o',x,z+2.35,.42,.42,'blind',{'d':.1,'c':dk(DB,.6)})]})
    single=lambda x,z:('g',x,z,1.75,3.3,'blind',{'d':.16,'c':BR,'in':[('g',x,z+.15,1.5,3.0,'win',{'d':.14,'ty':8,'fc':WF})]}) if hero else ('g',x,z,1.5,3.0,'win')
    def extras(W,ops):
        for x,z in ops: c=W.pt(x,0,-.12);k.ngon('concrete',(236,234,226),c[:2],.07,z+.25,z+1.75,6) if hero else None;W.trim('concrete',(236,234,226),x,.22,z+.05,z+.25,-.05,.16);W.trim('concrete',(236,234,226),x,.24,z+1.7,z+1.9,-.05,.16)
        for x,z in ops: W.trim('granite',(150,146,142),x,1.85,z-.08,z+.05,.09,.25)
    def bands(W,L): W.trim('concrete',(232,228,216),L/2,L+.2,18.15,18.4,.14);W.trim('concrete',(226,222,208),L/2,L+.12,17.55,17.63,.04);W.trim('concrete',(150,128,112),L/2,L+.12,22.9,23.1,.1);W.trim('granite',(190,172,160),L/2,L+.1,Z,13.75,.07)
    # west front on Flakhaven
    v0=25.7;L=57.3;a,e=(F,v0),(F,v0-L);A,B=13.1,44.3;cx=28.5
    X=[3.8,7.7,11.6,15.35,19.3,23.25,33.65,37.6,41.5,45.45,49.35,53.25]
    W=k.wall('concrete',WH,a,e,(Z,18.2),[sq(x) for x in X[1:]]+[('s',3.9,13.6,1.1,3.4,'win',{'d':.2,'ty':0,'fc':WF}),('s',2.0,15.0,.95,2.0,'win',{'d':.2,'ty':0,'fc':WF})])
    if hero:
        for x in X[1:]: W.trim('concrete',dk(WH,1.04),x,1.9,17.05,17.25,.06);W.trim('concrete',dk(WH,1.04),x,1.9,14.72,14.95,.08);[W.trim('concrete',dk(WH,1.04),x+t*.82,.2,14.95,17.05,.05) for t in(-1,1)]
    tw=[(x,18.55) for x in X]+[(x,23.35) for x in X if x<13 or x>44]
    O=[twin(x,z) for x,z in tw]+[single(x,23.35) for x in X if 13<x<44]+[('g',cx,18.9,1.6,3.0,'blind',{'d':.22,'c':DB,'in':[('r',cx+t*.4,18.95,.64,2.1,'win',{'d':.14,'ty':0,'fc':WF}) for t in(-1,1)]})]
    O+=[('o',x,28.55,1.0,1.0,'blind',{'d':.12,'c':(216,210,198)}) for x in(16.7,21.7,35.2,40.0)]
    W=k.wall('brick',BR,a,e,[(0,18.2),(L,18.2),(L,28.1),(B,28.1),(B,33.1),(A,33.1),(A,28.1),(0,28.1)],O);extras(W,tw);bands(W,L)
    for x in(16.7,21.7,35.2,40.0):
        if hero: [W.disc('metal',(80,80,84),x+.21*math.cos(t),29.05+.21*math.sin(t),.16,-.09,8) for t in(0,1.571,3.142,4.712)]
    for x0,x1 in((0,A),(B,L)): W.trim('brick',DB,(x0+x1)/2,x1-x0,27.55,27.8,.12);W.trim('brick',BR,(x0+x1)/2,x1-x0,27.8,28.1,.22);[W.trim('brick',DB,x0+.2+i*.4,.2,27.3,27.55,.1) for i in range(int((x1-x0)/.4)*hero)]
    W.trim('concrete',(160,150,132),(A+B)/2,B-A+.5,33.0,33.15,.34,None,True)
    def corbels(W,x0,x1,skip=None):
        W.trim('brick',BR,(x0+x1)/2,x1-x0,32.0,33.0,.25,None,True);W.trim('brick',DB,(x0+x1)/2,x1-x0,32.55,32.7,.3)
        n=int(round((x1-x0)/.76))
        for i in range(n*hero):
            x=x0+(i+.5)*(x1-x0)/n
            if skip and skip(x): continue
            W.trim('concrete',(206,200,186),x,.2,31.25,31.8,.2);W.trim('brick',DB,x,.26,31.8,32.0,.24)
    corbels(W,A-.1,B+.1,lambda x:abs(x-cx)<2.3)
    P=lambda x:(F-.25,v0-x)
    merlons(k,'brick',BR,P(A+2.75),P(cx-2.15),33.1,h=1.55);merlons(k,'brick',BR,P(cx+2.15),P(B-2.75),33.1,h=1.55)
    for x0,x1 in((A-.15,A+2.6),(B-2.6,B+.15)): # corner turrets
        q0,q1=v0-x0,v0-x1;c=[(F-.25,q0),(F-.25,q1),(F+2.4,q1),(F+2.4,q0)]
        for p,q in zip(c,c[1:]+c[:1]): l=math.dist(p,q);w=k.wall('brick',BR,p,q,(33.0,35.35),[('r',l/2,33.5,.6,1.3,'blind',{'d':.4,'c':DARK})]);w.trim('concrete',(170,160,142),l/2,l+.12,35.15,35.3,.08);merlons(k,'brick',BR,p,q,35.35,pitch=.95,w=.55,h=1.15,t=.35)
        k.face('felt',RF,[(*p,35.35) for p in c]);k.bar('metal',(236,236,232),(F+1.1,(q0+q1)/2,35.3),(F+1.1,(q0+q1)/2,42.5),.1) if hero else None
    for x,sg in((A,1),(B,-1)): # sides of the raised middle
        v=v0-x;p,q=((BK,v),(F,v)) if sg>0 else ((F,v),(BK,v));l=math.dist(p,q);w=k.wall('brick',BR,p,q,[(0,27),(l,27),(l,33.1),(l-7.7,33.1),(l-7.7,31),(0,31)] if sg>0 else [(0,27),(l,27),(l,31),(7.7,31),(7.7,33.1),(0,33.1)]);x0,x1=(l-7.7,l-.1) if sg>0 else (.1,7.7);corbels(w,x0,x1);y=v+sg*.25
        merlons(k,'brick',BR,*(((F+7.6,y),(F+2.6,y)) if sg>0 else ((F+2.6,y),(F+7.6,y))),33.1,h=1.55)
    k.face('felt',RF,[(F,v0-A,32.7),(F,v0-B,32.7),(F+6,v0-B,31.4),(F+6,v0-A,31.4)]);k.face('felt',RF,[(F+6,v0-A,31.4),(F+6,v0-B,31.4),(BK,v0-B,30.9),(BK,v0-A,30.9)]);k.wall('brick',BR,(BK,v0-B),(BK,v0-A),(27,31))
    k.gable('slate',(92,94,100),'u',v0-cx,2.3,F+.3,F+12,31.5,34.3,ov=.1)
    # wings: roof, end gables, back
    for v_a,v_b in((v0-A,v0),(v0-L,v0-B)): k.gable('felt',(96,98,100),'v',-23.3,6.85,v_a,v_b,28.1,31.35,ov=.25)
    Lg=F-BK;Lg=-Lg
    for p,q in(((F,v0-L),(BK,v0-L)),((BK,v0),(F,v0))):
        S=[3.1,6.9,10.7];g=[(0,18.2),(Lg,18.2),(Lg,31.0),(9.95,31.0),(9.95,34.1),(3.85,34.1),(3.85,31.0),(0,31.0)];k.wall('concrete',WH,p,q,(Z,18.2),[sq(x) for x in(3.0,5.6,8.2,10.8)])
        t2=[(x,z) for x in S for z in(18.55,23.35)];w=k.wall('brick',BR,p,q,g,[twin(*t) for t in t2]+[('o',6.9,28.5,2.1,2.1,'blind',{'d':.15,'c':(214,210,200)})],thick=.5,zb=27.8);extras(w,t2);bands(w,Lg);w.trim('brick',DB,1.95,3.8,30.4,30.6,.08);w.trim('brick',DB,11.85,3.8,30.4,30.6,.08);w.trim('brick',DB,6.9,6.1,33.4,33.6,.08)
        if hero: [w.disc('metal',(76,80,88),6.9+.62*math.cos(i*1.047),29.55+.62*math.sin(i*1.047),.24,-.12,8) for i in range(6)];w.disc('metal',(76,80,88),6.9,29.55,.2,-.12,8)
        for x0,x1,z in((0,3.6,31.0),(3.85,9.95,34.1),(10.2,Lg,31.0)): merlons(k,'brick',BR,w.pt(x0,0)[:2],w.pt(x1,0)[:2],z,pitch=1.2,w=.75,h=1.15)
    k.wall('brick',BR,(BK,v0-L),(BK,-18.6),(Z,28.1),[('s',x,z,1.4,2.0,'win',{'ty':0,'fc':WF}) for x in(2.5,6.3,10.2) for z in(15.0,19.3,23.9)])
    # stone bay: portal, balcony window, clock, gable with figures
    c=v0-cx;q=F-.45;w=Wall(k,'concrete',STONE,(q,c+2.05),(q,c-2.05),(22.45,32.75),[('g',2.05,23.5,2.5,3.6,'blind',{'d':.2,'c':dk(STONE,.92),'in':[('g',2.05,23.6,1.95,3.1,'win',{'d':.2,'ty':8,'fc':WF})]}),('s',2.05,27.95,2.95,3.45,'blind',{'d':.1,'c':dk(STONE,.97)})],None,0,None,None)
    for sg in(1,-1): k.face('concrete',STONE,[(q,c+sg*2.05,22.45),(F,c+sg*2.05,22.45),(F,c+sg*2.05,32.75),(q,c+sg*2.05,32.75)],(0,sg,0))
    k.face('concrete',dk(STONE,.8),[(q,c-2.05,22.45),(q,c+2.05,22.45),(F,c+2.05,22.45),(F,c-2.05,22.45)],(0,0,-1))
    for z,o,h in((22.45,.16,.3),(25.3,.1,.18),(27.35,.2,.3),(31.55,.08,.12),(32.45,.28,.35)): w.trim('concrete',STONE,2.05,4.1+o,z,z+h,o,None,z>32)
    w.clock(2.05,29.68,1.36,(226,228,232),(84,120,100),-.06,(74,86,84))
    if hero:
        for a_ in range(12): w.disc('metal',GOLD,2.05+1.27*math.cos(a_*.5236),29.68+1.27*math.sin(a_*.5236),.07,.0,6)
        for x in(.5,3.6): w.trim('concrete',dk(STONE,1.04),x,.62,23.0,25.3,.14);[w.disc('concrete',dk(STONE,.85),x,y,.18,.15,8) for y in(23.5,24.1,24.7)];w.disc('concrete',dk(STONE,.86),x+(.35 if x<2 else -.35),26.3,.42,.06,8)
        for x in(.95,3.15):
            for y in(28.35,31.0): w.disc('concrete',dk(STONE,.84),x,y,.2,-.07,8)
        for i in range(14): w.trim('concrete',STONE,.15+i*.292,.14,32.25,32.45,.22)
        k.ngon('concrete',STONE,(q-.1,c),.62,22.5,23.6,10,r1=.7,top=True);k.ngon('concrete',dk(STONE,.9),(q-.1,c),.35,21.9,22.5,10,r1=.62)
        w.put('metal',(196,206,214),[(1.45,22.2),(1.6,21.2),(2.05,20.75),(2.5,21.2),(2.65,22.2)],-.1);w.put('metal',(70,116,160),[(1.85,22.1),(1.85,21.3),(2.05,21.05),(2.25,21.3),(2.25,22.1)],-.08)
    G=[(q-.25,c+2.25,32.8),(q-.25,c-2.25,32.8),(q-.25,c,35.05)];k.face('concrete',dk(STONE,.88),G,(-1,0,0))
    for g_ in(G[0],G[1]): k.face('concrete',STONE,[g_,G[2],(F+.4,c,35.05),(F+.4,g_[1],32.8)]);k.bar('concrete',STONE,g_,G[2],.24) if hero else None
    k.face('concrete',dk(STONE,.9),[(F+.4,y,z) for _,y,z in G],(1,0,0))
    if hero: k.ngon('concrete',dk(STONE,.8),(q-.2,c),.35,33.1,34.1,6)
    k.box('concrete',STONE,q-.35,q+.45,c-.5,c+.5,34.6,35.55);k.statue((q+.05,c),35.55,2.3,(-1,0),arms=1)
    for sg in(1,-1): k.box('concrete',STONE,q-.3,q+.4,c+sg*1.85-.38,c+sg*1.85+.38,32.8,34.0);k.statue((q+.05,c+sg*1.85),34.0,1.85,(-1,0))
    p=F-.62;w=Wall(k,'concrete',STONE,(p,c+2.0),(p,c-2.0),(Z,18.2),[('g',2.0,12.95,2.7,4.75,'blind',{'d':.16,'c':dk(STONE,.94),'in':[('g',2.0,12.95,2.2,4.45,'blind',{'d':.16,'c':dk(STONE,.9),'in':[('s',2.0,12.95,1.75,2.5,'door',{'d':.08,'c':(176,118,64)}),('g',2.0,15.5,1.75,1.75,'win',{'d':.08,'ty':0,'fc':(140,92,54)})]})]})] if hero else [('g',2,12.95,2.2,4.4,'door',{'fcol':(110,76,48)})],None,0,None,None)
    k.face('concrete',STONE,[(p,c-2.0,18.2),(p,c+2.0,18.2),(F,c+2.0,18.5),(F,c-2.0,18.5)])
    for sg in(1,-1):
        y=c+sg*2.0;k.box('concrete',dk(STONE,1.03),p-.3,F,y-.34,y+.34,Z,17.6);k.box('concrete',STONE,p-.42,F,y-.45,y+.45,17.6,18.3);k.box('concrete',STONE,p-.25,F,y-.3,y+.3,18.3,19.1);k.ngon('concrete',dk(STONE,.94),(p+.05,y),.46,19.0,21.1,4,r1=.05)
        if hero: k.box('concrete',STONE,p-.4,F,y-.42,y+.42,Z,13.6);y=c+sg*2.95;k.ngon('metal',(62,92,78),(F-1.6,y),.16,12.6,13.6,8,r1=.09);k.ngon('metal',(62,92,78),(F-1.6,y),.07,13.6,15.9,6);k.ngon('glassroof',(226,222,200),(F-1.6,y),.16,15.95,16.6,6,r1=.24);k.ngon('metal',(62,92,78),(F-1.6,y),.3,16.6,17.0,6,r1=0)
    if hero: [k.box('granite',(190,182,172),p-.9+i*.35,p+.3,c-1.9+i*.15,c+1.9-i*.15,Z,13.0+i*.0-.12*(1-i)) for i in range(2)]
    # 1955: four ranges round a glazed hall
    def rng(p,q,z1,cols,rows,w_=2.1,h_=1.4,lo=Z,col=NB):
        l=math.dist(p,q);W=k.wall('brick',col,p,q,(lo,z1),[('s',x,z-h_/2,w_,h_,'win',{'d':.18,'ty':7 if w_>1.6 else 2,'fc':(222,224,222)}) for x in cols for z in rows] if hero else []);
        if not hero and cols:
            for z in rows: n=len(cols);x0=cols[0]-1.45;x1=cols[-1]+1.45;P_=[W.pt(x0,z-1.1,.05),W.pt(x1,z-1.1,.05),W.pt(x1,z+1.1,.05),W.pt(x0,z+1.1,.05)];g=k.w(P_);M.quad('brick_w',*g,col,[(x0,z-1.1),(x1,z-1.1),(x1,z+1.1),(x0,z+1.1)],uv1=[(0,0),(n,0),(n,1),(0,1)])
        for x in cols:
            for z in rows: W.trim('granite',(196,190,182),x,w_+.1,z-h_/2-.08,z-h_/2,.05)
        W.trim('brick',dk(col,.8),l/2,l,Z,13.6,.04);return W
    R5=(16.1,19.6,23.2,26.8,30.2);n=rng((35.4,23.3),(BK,22.9),32.2,[1.9,4.9]+[13.9+i*2.99 for i in range(12)],R5);e_=rng((35.5,-6.1),(35.4,23.3),32.2,[1.5+i*2.74 for i in range(9)],R5)
    for w,l in((n,51.9),(e_,29.4)): w.trim('metal',(224,226,224),l/2,l+.2,31.85,32.3,.35,None,True)
    n.trim('glassroof',(150,172,170),9.2,5.2,13.6,31.8,.06,None,True)
    if hero:
        for z in(17.6,21.2,24.9,28.4): n.trim('metal',(196,206,204),9.2,5.2,z,z+.9,.1)
        for x in(6.7,8.3,10.1,11.7): n.trim('metal',(206,212,210),x,.09,13.6,31.8,.13)
    rng((32.35,-28.75),(32.3,-6.1),30.6,[11.2,13.9,16.6],(16.1,19.5,22.9,26.3),1.9);rng((23.75,-28.8),(32.35,-28.75),30.6,[1.2,4.2,7.2],(15.5,18.8,22.2,25.5),1.35,1.25);rng((23.7,-18.3),(23.75,-28.8),30.6,[1.4],(18.8,22.2,25.5),1.3,1.1);k.wall('brick',NB,(32.3,-6.1),(35.5,-6.1),(Z,32.2))
    W=rng((BK,-18.45),(23.7,-18.3),30.9,[7.9+i*2.98 for i in range(11)],(19.7,),2.0,2.6,17.3 if hero else Z);rng((BK,-18.47),(23.7,-18.32),17.3,[7.9+i*2.98 for i in range(11)],(15.3,),2.0,2.0) if hero else None
    for (p0,p1,o,l) in(((BK+1,-18.4),(23.7,-18.3),(0,-1),W.L),((23.75,-28.75),(32.3,-28.75),(0,-1),8.6)): # broad timber eaves
        a_,b_=np.array(p0),np.array(p1);o=np.array(o);k.face('wood',(226,186,132),[(*a_,29.0),(*b_,29.0),(*(b_+o*1.1),30.55),(*(a_+o*1.1),30.55)],(0,-1,-1));k.face('metal',(70,72,74),[(*(a_+o*1.1),30.5),(*(b_+o*1.1),30.5),(*(b_+o*1.1),31.0),(*(a_+o*1.1),31.0)],(0,-1,0));k.face('felt',RF,[(*(a_+o*1.1),31.0),(*(b_+o*1.1),31.0),(*b_,31.1),(*a_,31.1)])
        if hero:
            for i in range(int(np.linalg.norm(b_-a_)/3)+1): c_=a_+(b_-a_)/np.linalg.norm(b_-a_)*min(3*i+.1,np.linalg.norm(b_-a_)-.1);k.bar('metal',(232,232,228),(*c_,28.9),(*(c_+o*1.1),30.45),.12)
    q=lambda *p:k.face('felt',RF,p)
    q((BK,22.9,32.2),(35.4,23.3,32.2),(35.4,18,33.1),(BK,18,33.1));q((BK,18,33.1),(35.4,18,33.1),(35.4,12.7,32.5),(BK,12.7,32.5));q((BK,-18.45,31.1),(23.7,-18.3,31.1),(23.7,-4.6,32.4),(BK,-4.6,32.4));q((BK,-4.6,33.1),(-6,-4.6,32.4),(-6,12.7,32.4),(BK,12.7,33.1))
    q((23,-6,32.4),(29,-6,33.1),(29,12.7,33.1),(23,12.7,32.4));q((29,-6,33.1),(35.5,-6,32.2),(35.4,12.7,32.2),(29,12.7,33.1));V=[(23.6,30.8),(25.6,31.9),(28,32.3),(30.2,31.7),(32.4,30.6)]
    for (u0,z0),(u1,z1) in zip(V,V[1:]): q((u0,-29.2,z0),(u1,-29.2,z1),(u1,-5.9,z1),(u0,-5.9,z0))
    k.face('brick',NB,[(u,-28.8,z) for u,z in V],(0,-1,0));k.wall('brick',NB,(BK,22.9),(BK,-18.45),[(0,27),(41.35,27),(41.35,31.1),(27.5,32.4),(27.5,33.1),(4.9,33.1),(0,32.2)]);k.wall('brick',NB,(-16,22.9),(-16,22.8),(27,32))
    for u0,u1,y0,y1,z in((-15.8,-6.2,-6.4,.5,34.1),(23.6,29,13.2,19.2,34.6)): k.box('cladding',(104,106,106),u0,u1,y0,y1,31,z)
    for p_,q_ in(((23,-4.6),(-6,-4.6)),((-6,12.7),(23,12.7)),((-6,-4.6),(-6,12.7)),((23,12.7),(23,-4.6))):
        p_,q_=q_,p_;l=math.dist(p_,q_);w=Wall(k,'plaster',(226,226,220),p_,q_,(27.5,32.5),[('s',1.9+i*(l-3.8)/8,30.3,2.3,1.1,'win',{'d':.12,'ty':7,'fc':(214,216,214)}) for i in range(9)] if l>20 and hero else [],None,0,None,None)
    for sg,y,z in((-1,-4.6,28.6),(1,12.7,28.1)):
        k.face('glassroof',(176,194,194),[(-6,y,z),(23,y,z),(23,3.8,32.4),(-6,3.8,32.4)])
        if hero:
            for i in range(20): u=-6+29*i/19;k.bar('metal',(206,212,212),(u,y,z+.04),(u,3.8,32.44),.07)
            for t in(.33,.66): k.bar('metal',(206,212,212),(-6,y+(3.8-y)*t,z+(32.4-z)*t+.04),(23,y+(3.8-y)*t,z+(32.4-z)*t+.04),.07)
    if hero:
        k.bar('metal',(190,194,196),(26.5,16.5,34.6),(26.5,16.5,39.5),.12)
        for u,y in((-10,20),(6,20),(20,-9),(-4,-12),(10,-14),(14,20)): k.box('metal',(216,220,222),u-.5,u+.5,y-.5,y+.5,31.2,33.3)
    k.box('concrete',(168,166,160),BK,23.7,-25.6,-18.4,Z,14.0)
    if hero:
        for i in range(21): u=BK+.2+i*1.97;k.bar('metal',(150,176,170),(u,-25.45,14),(u,-25.45,15.0),.05)
        for z in(14.35,14.7,15.0): k.bar('metal',(150,176,170),(BK+.2,-25.45,z),(23.6,-25.45,z),.045)
CUSTOM={ALBANI:albani,FRUE:frue,HANS:hans,RAAD:raad}
