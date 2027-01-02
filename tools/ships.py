"""Ships and boats: real hull forms with painted names. Used by lm_harbour.py (moored) and `python tools/ships.py` (writes web/data/ships.glz, the ones that sail).
Shapes follow common types seen on free pictures; every vessel, name and colour is INVENTED.
Local axes: x forward, y to port, z above the water. F = mesh that is also in the distant copy, N = only near by."""
import math,random,numpy as np
from landmarks import bx,beam
WHITE=(236,236,232);OFF=(226,222,208);GLASS=(26,34,42);DARK=(44,46,50);STEEL=(196,198,200);RUBBER=(30,30,32);RED=(132,40,34);ORANGE=(232,104,36);ROPE=(190,182,158)
V=lambda *a:np.array(a,float)
FONT={'A':'00 31 60;14 44','B':'00 01 41 52 54 45 05;05 47 48 39 09;00 09','C':'61 50 10 01 08 19 59 68','D':'00 09 39 66 63 30 00','E':'60 00 09 69;05 45','F':'00 09 69;05 45','G':'68 59 19 08 01 10 50 61 64 34','H':'00 09;60 69;05 65','I':'30 39','J':'01 10 40 51 59','K':'00 09;69 04 60','L':'09 00 60','M':'00 09 34 69 60','N':'00 09 60 69','O':'10 01 08 19 59 68 61 50 10','P':'00 09 49 68 66 55 05','R':'00 09 49 68 66 55 05;35 60','S':'01 10 50 61 63 54 15 06 08 19 59 68','T':'30 39;09 69','U':'09 01 10 50 61 69','V':'09 30 69','W':'09 10 35 50 69','Y':'09 35 69;35 30','Z':'09 69 00 60','2':'08 19 59 68 65 00 60','4':'50 59 03 63','7':'09 69 20'}
FONT['A']='00 39 60;14 54'
FONT['Ø']=FONT['O']+';00 69'
class Kit:
    def __init__(s,F,N,c,a,z=0.): s.F,s.N,s.c,s.z=F,N,np.array(c,float),z;s.u=V(math.cos(a),math.sin(a));s.v=V(-s.u[1],s.u[0]);s.fl=0
    def xy(s,x,y): return s.c+s.u*x+s.v*y
    def P(s,p): p=np.asarray(p,float);return np.c_[s.c+np.outer(p[...,0].ravel(),s.u)+np.outer(p[...,1].ravel(),s.v),p[...,2].ravel()+s.z]
    def box(s,M,mat,x,y,sx,sy,z0,z1,col,bottom=False): bx(M,mat,s.xy(x,y),s.u,s.v,sx,sy,z0+s.z,z1+s.z,col,bottom)
    def bar(s,M,mat,p,q,w,col): a,b=s.P([p,q]);beam(M,mat,a,b,w,col)
    def line(s,M,mat,L,w,col):
        for p,q in zip(L,L[1:]): s.bar(M,mat,p,q,w,col)
    def face(s,M,mat,p,col,out):
        P=np.asarray(p,float);n=np.cross(P[1]-P[0],P[2]-P[0])
        if n@np.asarray(out,float)<0: P=P[::-1]
        a=P[1]-P[0];a=a/max(np.linalg.norm(a),1e-9);m=np.cross(a,P[2]-P[0]);b=np.cross(m/max(np.linalg.norm(m),1e-9),a);M.add(mat,s.P(P),[(0,i,i+1) for i in range(1,len(P)-1)],np.c_[(P-P[0])@a,(P-P[0])@b],col)
    def grid(s,M,mat,G,cols,out,smooth=True):
        """rows of points G[i][j]; cols one colour for each band between columns j; out: direction the sheet faces"""
        G=np.asarray(G,float);m,n=G.shape[:2];du=np.gradient(G,axis=0);dv=np.gradient(G,axis=1);N=np.cross(du,dv);N=N/np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9);sg=1 if (N@np.asarray(out,float)).sum()>0 else -1;N=N*sg
        W=N.reshape(-1,3);W=np.c_[np.outer(W[:,0],s.u)+np.outer(W[:,1],s.v),W[:,2]].reshape(m,n,3);Q=s.P(G).reshape(m,n,3);l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G[:,0],axis=0),axis=1))]
        for j in range(n-1):
            P=np.r_[Q[:,j],Q[:,j+1]];F=[f for i in range(m-1) for f in((i,i+1,m+i+1),(i,m+i+1,m+i))];F=F if sg>0 else [f[::-1] for f in F]
            M.add(mat,P,F,np.r_[np.c_[l,G[:,j,2]],np.c_[l,G[:,j+1,2]]],cols[j],np.r_[W[:,j],W[:,j+1]] if smooth else None)
    def cyl(s,M,mat,x,y,r,z0,z1,col,n=10,r1=None,cap=True):
        r1=r if r1 is None else r1;t=np.arange(n+1)/n*2*math.pi;s.tube(M,mat,[(x,y,z0),(x,y,z1)],[r,r1],col,n,cap)
    def tube(s,M,mat,L,R,col,n=8,cap=True,flat=1.):
        """round bar along the points L with radius R for each point"""
        L=np.asarray(L,float);R=np.broadcast_to(np.asarray(R,float),len(L));T=np.gradient(L,axis=0);t=np.arange(n+1)/n*2*math.pi;G=[];
        for p,d,r in zip(L,T,R):
            d=d/np.linalg.norm(d);a=np.cross(d,(0,0,1.)) if abs(d[2])<.9 else np.cross(d,(0,1.,0));a=a/np.linalg.norm(a);b=np.cross(d,a);G.append(p+np.outer(np.cos(t),a)*r+np.outer(np.sin(t),b)*r*flat)
        G=np.array(G);C=G-L[:,None];m=len(L);W=C/np.maximum(np.linalg.norm(C,axis=2,keepdims=True),1e-9);W=W.reshape(-1,3);W=np.c_[np.outer(W[:,0],s.u)+np.outer(W[:,1],s.v),W[:,2]]
        F=[f for i in range(m-1) for j in range(n) for f in((i*(n+1)+j,i*(n+1)+j+1,(i+1)*(n+1)+j+1),(i*(n+1)+j,(i+1)*(n+1)+j+1,(i+1)*(n+1)+j))]
        M.add(mat,s.P(G),F,np.zeros((m*(n+1),2)),col,W)
        if cap:
            for i,o in((0,-T[0]),(m-1,T[-1])): s.face(M,mat,G[i][:n],col,o)
    def prism(s,M,mat,A,z0,B,z1,col,cap=True,top=None):
        """house with outline A (x,y) at z0 and B at z1; walls may lean"""
        A,B=np.asarray(A,float),np.asarray(B,float);c=A.mean(0)
        for i in range(len(A)):
            j=(i+1)%len(A);m=(A[i]+A[j])/2;d=A[j]-A[i];o=V(d[1],-d[0]);o=o if o@(m-c)>0 else -o;s.face(M,mat,[(*A[i],z0),(*A[j],z0),(*B[j],z1),(*B[i],z1)],col,(*o,0))
        if cap: s.face(M,mat,[(*p,z1) for p in B],top or col,(0,0,1))
    def wins(s,A,z0,B,z1,walls,f0,f1,gap=.12,col=GLASS,M=None,rim=None):
        """panes on the walls of a prism. walls: {edge: number}; f0, f1 heights as share of the wall"""
        A,B=np.asarray(A,float),np.asarray(B,float);c=A.mean(0)
        for i,n in walls.items():
            i%=len(A);j=(i+1)%len(A);d=A[j]-A[i];L=np.linalg.norm(d);o=V(d[1],-d[0])/L;o=o if o@((A[i]+A[j])/2-c)>0 else -o;q=lambda a,f:(*((A[i]*(1-a)+A[j]*a)*(1-f)+(B[i]*(1-a)+B[j]*a)*f+o*.02),z0+(z1-z0)*f)
            for k in range(n): a,b=(k+gap/2+.02)/n,(k+1-gap/2-.02)/n;s.face(M or s.F,'glassroof',[q(a,f0),q(b,f0),q(b,f1),q(a,f1)],col,(*o,0))
    def rail(s,L,h=1.,step=1.5,rows=2,col=WHITE,w=.045):
        """railing along points that stand on the deck"""
        L=np.asarray(L,float);l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))];n=max(1,round(l[-1]/step));Q=np.array([[np.interp(t,l,L[:,i]) for i in range(3)] for t in np.linspace(0,l[-1],n+1)])
        for p in Q: s.bar(s.N,'metal',p,p+(0,0,h),w,col)
        for k in range(rows): s.line(s.N,'metal',Q[::2] if n%2==0 and n>3 else Q,w*.8,col) if 0 else s.line(s.N,'metal',L+(0,0,h*(k+1)/rows),w*.8,col)
    def text(s,M,t,at,h,col,w=.16,mid=False):
        """painted letters. at(a,z) gives the local point a metres along the line and z above its foot"""
        W=.92*h;x0=-len(t)*W/2 if mid else 0
        for k,ch in enumerate(t):
            for st in FONT.get(ch,'').split(';'):
                p=[V(int(c[0])/9,int(c[1])/9)*h for c in st.split()]
                for a,b in zip(p,p[1:]):
                    d=b-a;d=d/np.linalg.norm(d);n=V(-d[1],d[0])*h*w/2;e=d*h*w/2.4;q=[at(x0+k*W+c[0],c[1]) for c in(a-e-n,b+e-n,b+e+n,a-e+n)];o=np.cross(np.subtract(at(1,0),at(0,0)),(0,0,1.));s.face(M,'frame',q,col,o)
class Hull:
    """t 0..1 from stern to bow, h 0..1 from the water to the top of the side"""
    def __init__(s,L,B,fb,rf=1.2,ra=.5,td=.62,tw=.45,pd=2.2,pw=1.7,sd=.8,sw=.45,ta=.3,flare=1.5,sheer=(.35,.1),bul=None,dk=None,bluff=.02):
        s.L,s.B,s.fb,s.rf,s.ra,s.td,s.tw,s.pd,s.pw,s.sd,s.sw,s.ta,s.flare,s.sh=L,B,fb,rf,ra,td,tw,pd,pw,sd,sw,ta,flare,sheer;s.bul=bul or(lambda t:0.);s.up=dk or(lambda t:0.);s.bluff=bluff
    def deck(s,t): return s.fb*(1+s.sh[0]*max(0,t*2-1)**2+s.sh[1]*max(0,1-t*2)**2)+s.up(t)
    def top(s,t): return s.deck(t)+s.bul(t)
    def half(s,t,h):
        f=lambda t0,p,st:(max(s.bluff,1-max(0,(t-t0)/(1-t0))**p))*(st+(1-st)*math.sin(min(1,t/s.ta)*math.pi/2));h=max(-.3,h);e=max(0,min(1,h))**s.flare;return s.B/2*(f(s.tw,s.pw,s.sw)*(1-e)+f(s.td,s.pd,s.sd)*e)*(1+min(0,h)*.25)
    def xf(s,h): return s.L/2-s.rf*(1-min(1,h)**.9 if h>0 else 1-h*.4)
    def xa(s,h): return -s.L/2+s.ra*(1-min(1,h) if h>0 else 1-h)
    def p(s,t,z,sg=1,off=0.):
        h=z/s.top(t);return (s.xa(h)+(s.xf(h)-s.xa(h))*t,sg*(s.half(t,h)+off),z)
    def t(s,x,z):
        t=.5
        for _ in range(3): h=z/s.top(t);t=min(1,max(0,(x-s.xa(h))/(s.xf(h)-s.xa(h))))
        return t
    def w(s,x,z): return s.half(s.t(x,z),z/s.top(s.t(x,z)))
    def on(s,x,z,sg,off=.03): return (x,sg*(s.w(x,z)+off),z)
    def zd(s,x): return s.deck(s.t(x,s.fb))
    def skin(s,k,T,cols,deckcol,bands=(-.5,.22,.34),mid=(.5,1.),mat='frame',dmat='metalroof',inner=None,cap=None,M=None):
        """cols: under water, stripe, hull..., one for each band"""
        M=M or k.F;rows=lambda t,sg:[s.p(t,z,sg) for z in bands]+[s.p(t,bands[-1]+(s.top(t)-bands[-1])*m,sg) for m in mid]
        for sg in(-1,1): k.grid(M,mat,[rows(t,sg) for t in T],cols,(0,sg,0))
        for t,o in((T[0],-1),(T[-1],1)): # stern plate and the narrow stem
            a,b=rows(t,-1),rows(t,1)
            if abs(a[-1][1])>.03:
                for j in range(len(a)-1): k.face(M,mat,[a[j],b[j],b[j+1],a[j+1]],cols[j],(o,0,-.2))
        for a,b in zip(T,T[1:]):
            A,B=[(s.p(t,s.deck(t))) for t in(a,b)];ia,ib=[max(.0,q[1]-.02) for q in(A,B)];k.face(M,dmat,[(A[0],-ia,A[2]),(B[0],-ib,B[2]),(B[0],ib,B[2]),(A[0],ia,A[2])],deckcol,(0,0,1) if abs(B[2]-A[2])<(b-a)*s.L*2 else (-1 if B[2]>A[2] else 1,0,0))
            if max(s.bul(a),s.bul(b))>.06 and abs(s.bul(a)-s.bul(b))<2:
                for sg in(-1,1):
                    q=[s.p(a,s.deck(a),sg,-.1),s.p(b,s.deck(b),sg,-.1),s.p(b,s.top(b),sg,-.1),s.p(a,s.top(a),sg,-.1)];q=[(x,y if y*sg>0 else 0,z) for x,y,z in q];k.face(M,mat,q,inner or cols[-1],(0,-sg,0));r=[s.p(a,s.top(a)+.03,sg,.03),s.p(b,s.top(b)+.03,sg,.03),(q[2][0],q[2][1],q[2][2]+.03),(q[3][0],q[3][1],q[3][2]+.03)];k.face(k.N,mat,r,cap or cols[-1],(0,0,1))
    def strake(s,k,x0,x1,z,w,col,n=8,mat='frame',M=None):
        """rubbing strake; z is a height or a function of x"""
        f=z if callable(z) else (lambda x:z);X=np.linspace(x0,x1,n+1)
        for sg in(-1,1): k.tube(M or k.N,mat,[s.on(x,f(x),sg,w*.2) for x in X],w/2,col,5)
    def name(s,k,t,x,z,h,col=WHITE):
        """on both sides, readable from outside"""
        W=.92*h*len(t)
        for sg in(-1,1): k.text(k.N,t,lambda a,b,sg=sg:s.on(x+(W/2-a if sg>0 else a-W/2),z+b,sg),h,col)
    def stern(s,k,t,z,h,col=WHITE): k.text(k.N,t,lambda a,b:(s.xa((z+b)/s.top(0))-.03,-a,z+b),h,col,mid=True)
    def marks(s,k,x,z0=.1,n=5,col=WHITE):
        for sg in(-1,1):
            for i in range(n): z=z0+i*.3;k.face(k.N,'frame',[s.on(x+a,z+b,sg,.025) for a,b in((0,0),(.3 if i%2 else .18,0),(.3 if i%2 else .18,.1),(0,.1))],col,(0,sg,0))
def rect(x0,x1,w,w1=None): w1=w if w1 is None else w1;return [(x0,-w/2),(x1,-w1/2),(x1,w1/2),(x0,w/2)]
def scaled(A,k,dx=0): A=np.asarray(A,float);c=A.mean(0);return c+(A-c)*k+(dx,0)
def tyre(k,x,y,z,r=.36,w=.2,side=1):
    t=np.arange(9)/8*2*math.pi;k.tube(k.N,'metal',[(x+math.cos(a)*r,y,z+math.sin(a)*r) for a in t],w/2,RUBBER,5,False)
def bitts(k,x,y,z):
    for d in(-.22,.22): k.cyl(k.N,'metal',x+d,y,.11,z,z+.42,DARK,7)
def raft(k,x,y,z,along=True): d=V(.55,0) if along else V(0,.55);k.tube(k.N,'frame',[(x-d[0],y-d[1],z+.35),(x+d[0],y+d[1],z+.35)],.3,WHITE,8);k.box(k.N,'metal',x,y,.5,.5,z,z+.12,DARK)
def ring(k,x,y,z): t=np.arange(7)/6*2*math.pi;k.tube(k.N,'frame',[(x+math.cos(a)*.3,y,z+math.sin(a)*.3) for a in t],.06,ORANGE,4,False)
# ---------- sea going ----------
def coaster(k,L=62,col=(34,60,98),name='HAVGLIMT',port='ODENSE',fun=(34,60,98),hatch=(92,118,106),load=0.,R=None,gear=True):
    R=R or random.Random(len(name)*7+int(L));B=L*.165;fb=2.15-load*.5;tp,tf=.215,.875
    H=Hull(L,B,fb,rf=L*.045,ra=L*.02,td=.8,tw=.7,pd=2.6,pw=2.,sd=.86,sw=.3,ta=.16,flare=1.7,sheer=(.16,.0),dk=lambda t:2.1 if t<tp else 2.0 if t>tf else 0.,bul=lambda t:.95 if t>.9 else .0 if t>tf else .12)
    T=[0,.03,.07,.12,.17,tp-.001,tp,.3,.45,.6,.7,.78,.83,tf,tf+.001,.9,.901,.925,.95,.97,.985,1];bot=RED;hi=1.15+load*-.5
    H.skin(k,T,[bot,bot,col,col,col],(118,60,50),bands=(-.6,hi*.6,hi),mid=(.35,.7,1.),inner=WHITE,cap=WHITE)
    k.N and H.strake(k,-L*.47,L*.37,lambda x:fb-.25,.22,tuple(c*.7 for c in col),10)
    x=lambda t:-L/2+L*t;dk=fb;hx0,hx1,hw=x(.25),x(.86),B*.74;ch=dk+1.25
    k.box(k.F,'frame',(hx0+hx1)/2,0,hx1-hx0,hw,dk-.1,ch,tuple(c*.92 for c in hatch))
    for s in np.arange(hx0+.8,hx1-.3,1.9): # coaming stays
        for g in(-1,1): k.face(k.N,'frame',[(s,g*hw/2,ch-.05),(s,g*(hw/2+.5),dk),(s,g*hw/2,dk)],hatch,(1,0,0));k.face(k.N,'frame',[(s,g*hw/2,ch-.05),(s,g*(hw/2+.5),dk),(s,g*hw/2,dk)],hatch,(-1,0,0))
    for g in(-1,1): k.box(k.N,'frame',(hx0+hx1)/2,g*(hw/2+.16),hx1-hx0+.3,.3,ch-.14,ch-.03,tuple(c*.85 for c in hatch),True)
    n=max(7,round((hx1-hx0)/5.2));w=(hx1-hx0)/n
    for i in range(n): # folding covers, each with a raised frame and a slightly different weathering
        f=.94+.12*R.random();c=hx0+w*(i+.5);a=tuple(min(255,q*f) for q in hatch);z=ch+.34;k.prism(k.F,'metalroof',rect(c-w/2+.05,c+w/2-.05,hw+.5),ch,rect(c-w/2+.12,c+w/2-.12,hw+.3),z,a)
        for o in(-.25,.25): k.box(k.N,'metalroof',c+w*o,0,.12,hw+.2,z-.01,z+.07,tuple(q*.86 for q in a))
        for g in(-1,1): k.box(k.N,'metal',c,g*(hw/2+.22),.5,.1,ch+.05,ch+.3,DARK)
    if gear: # small travelling crane that lifts the covers
        c=hx0+w*(1.5 if R.random()<.5 else n-1.5);y=hw/2+.42;Y=(222,168,40)
        for g in(-1,1):
            for d in(-.9,.9): k.bar(k.F,'frame',(c+d,g*y,ch-.1),(c+d*.6,g*y,ch+2.5),.24,Y)
            k.box(k.F,'frame',c,g*y,2.3,.35,ch-.12,ch+.2,Y)
        for d in(-.55,.55): k.box(k.F,'frame',c+d,0,.3,2*y+.3,ch+2.4,ch+2.8,Y,True)
        k.box(k.N,'frame',c,y-.5,1.1,.9,ch+2.8,ch+3.4,Y)
    # accommodation aft: poop house, two floors, bridge with leaning windows and wings
    pz=H.deck(.1);ax0,ax1=x(.045),x(.195);la=ax1-ax0;h=2.45;z=pz
    for f,(a,b,wd) in enumerate([(ax0+la*.18,ax1,B*.8),(ax0+la*.34,ax1,B*.72)]):
        A=rect(a,b,wd);k.prism(k.F,'frame',A,z-.05,A,z+h,WHITE);k.box(k.N,'frame',(a+b)/2-.1,0,b-a+.9,wd+.9,z+h-.08,z+h+.02,OFF,True);ws=max(3,round((b-a)/2.1));k.wins(A,z,A,z+h,{0:ws,2:ws,1:5 if f else 4},.48,.78,.55)
        for g in(-1,1): k.box(k.N,'frame',a+1.0,g*wd/2,.8,.05,z+.1,z+2.05,(196,204,204));k.box(k.N,'metal',a+1.3,g*(wd/2+.03),.05,.06,z+1,z+1.15,DARK)
        zz=z+h+.02;q=a-.5;y=wd/2+.38;k.rail([(b-.6,-y,zz),(q,-y,zz),(q,y,zz),(b-.6,y,zz)],1.,1.7,2);z+=h
    a,b=ax1-la*.5,ax1+.15;A=[(a,-B*.3),(b-.6,-B*.3),(b,-B*.16),(b,B*.16),(b-.6,B*.3),(a,B*.3)];Bt=scaled(A,1.07,.1);k.prism(k.F,'frame',A,z,Bt,z+2.5,WHITE);k.wins(A,z,Bt,z+2.5,{0:4,1:1,2:4,3:1,4:4,5:3},.42,.84,.1);k.prism(k.F,'frame',scaled(Bt,1.1),z+2.5,scaled(Bt,1.08),z+2.66,OFF);k.face(k.N,'frame',[(*p,z+2.5) for p in scaled(Bt,1.1)],OFF,(0,0,-1))
    for g in(-1,1): # bridge wings
        k.box(k.N,'frame',b-1.3,g*B*.41,1.5,B*.2,z-.08,z+.04,OFF,True);k.box(k.N,'frame',b-.6,g*B*.41,.06,B*.2,z,z+1.1,WHITE);k.box(k.N,'frame',b-1.3,g*B*.51,1.5,.06,z,z+1.1,WHITE);k.box(k.N,'frame',b-1.3,g*(B*.51+.05),.5,.06,z+.3,z+.75,(30,140,70) if g<0 else (190,40,36))
    zt=z+2.66;mx=b-1.9;k.tube(k.F,'frame',[(mx,0,zt),(mx,0,zt+3.9)],[.16,.08],WHITE,7);k.bar(k.N,'frame',(mx-.1,-1.5,zt+2.5),(mx-.1,1.5,zt+2.5),.09,WHITE);k.box(k.N,'frame',mx+.5,0,.9,.5,zt+1.5,zt+1.58,WHITE,True);k.cyl(k.N,'frame',mx+.6,0,.16,zt+1.58,zt+1.85,WHITE,8);k.box(k.N,'frame',mx+.6,0,.16,1.9,zt+1.85,zt+2.,WHITE,True)
    for y,q in((-1.4,.9),(1.4,1.2),(-.7,.7)): k.bar(k.N,'metal',(mx-.1,y,zt+2.5),(mx-.1,y,zt+2.5+q),.03,STEEL)
    k.cyl(k.N,'frame',mx-.8,1.3,.32,zt,zt+.6,WHITE,8,.2);k.box(k.N,'frame',mx+1.2,0,.25,.25,zt,zt+.45,DARK)
    fx=ax0+la*.3;fz=pz+2*h;A=[(fx-.95,-.75),(fx+.75,-.85),(fx+1.05,0),(fx+.75,.85),(fx-.95,.75)];k.prism(k.F,'frame',A,pz+h,scaled(A,.9,-.2),fz+2.6,fun);b0,b1=[scaled(scaled(A,1-.1*t,-.2*t),1.03) for t in(.62,.82)];zz=lambda t:pz+h+(fz+2.6-pz-h)*t;k.prism(k.N,'frame',b0,zz(.62),b1,zz(.82),WHITE,False)
    for y in(-.3,.3): k.cyl(k.N,'metal',fx-.25,y,.14,fz+2.6,fz+3.2,DARK,7)
    # free fall lifeboat on its slide
    s=V(x(.012),0);q=[(s[0]-.3,-.1,pz+1.55),(s[0]+.5,-.1,pz+1.95),(s[0]+2.6,-.1,pz+3.),(s[0]+3.7,-.1,pz+3.45)];k.tube(k.F,'frame',q,[.25,.72,.78,.3],ORANGE,8);k.box(k.N,'glassroof',s[0]+2.5,-.1,.5,.7,pz+3.65,pz+3.85,GLASS)
    for g in(-.75,.55): k.bar(k.N,'frame',(s[0]-.6,g,pz+.75),(s[0]+3.9,g,pz+2.75),.14,WHITE);k.bar(k.N,'frame',(s[0]+.3,g,pz),(s[0]+.3,g,pz+1.2),.14,WHITE);k.bar(k.N,'frame',(s[0]+3.2,g,pz),(s[0]+3.2,g,pz+2.5),.14,WHITE)
    for g in(-1,1): raft(k,ax1-1.6,g*B*.43,pz);ring(k,ax0+la*.5,g*(B*.4+.05),pz+1.3)
    # forecastle: windlass, anchors in their pockets, mast
    fz=H.deck(.93);wx=x(.915);k.box(k.N,'metal',wx,0,1.1,2.6,fz,fz+.25,DARK)
    for g in(-1,1):
        k.tube(k.N,'metal',[(wx,g*.35,fz+.65),(wx,g*1.15,fz+.65)],.42,(66,84,80),9);k.tube(k.N,'metal',[(wx,g*1.15,fz+.65),(wx,g*1.7,fz+.65)],.2,DARK,7);bitts(k,x(.935),g*B*.2,fz);bitts(k,x(.895),g*B*.33,fz);bitts(k,x(.03),g*B*.34,pz);bitts(k,x(.2),g*B*.44,pz);bitts(k,x(.24),g*B*.43,dk)
        ax_=x(.945);az=fz-1.75;o=lambda dx,dz,f=.1:H.on(ax_+dx,az+dz,g,f);k.box(k.N,'metal',*o(0,0,.02)[:2],.9,.1,az-.45,az+.45,tuple(c*.55 for c in col),True);k.bar(k.N,'metal',o(0,.3),o(0,-.75),.17,DARK);k.bar(k.N,'metal',o(-.5,-.45),o(0,-.85),.19,DARK);k.bar(k.N,'metal',o(.5,-.45),o(0,-.85),.19,DARK)
        H_=[(*H.p(t,H.deck(t),g,-.12)[:2],H.deck(t)) for t in(tf+.002,.899)];k.rail(H_,1.,1.5,2);H_=[(*H.p(t,H.deck(t),g,-.12)[:2],H.deck(t)) for t in(0,.04,.1,tp-.002)];k.rail(H_,1.,1.5,3);H_=[(*H.p(t,H.deck(t),g,-.12)[:2],H.deck(t)) for t in(tp+.002,.5,.7,.8,tf-.002)];k.rail(H_,1.,1.9,3)
        for t,z0 in((tp+.01,dk),(tf-.012,dk)): # ladders between the decks
            for d in(-.25,.25): k.bar(k.N,'metal',(x(t)+.5*(1 if t<.5 else -1),g*(B*.44+d),z0),(x(t),g*(B*.44+d),z0+2.1),.06,STEEL)
            for i in range(6): f=(i+.5)/6;q=x(t)+.5*(1-f)*(1 if t<.5 else -1);k.bar(k.N,'metal',(q,g*B*.44-.25,z0+2.1*f),(q,g*B*.44+.25,z0+2.1*f),.05,STEEL)
        for t in(.3,.56,.8): k.cyl(k.N,'frame',x(t),g*(hw/2+.75),.13,dk,dk+.7,WHITE,7);k.cyl(k.N,'frame',x(t),g*(hw/2+.75),.22,dk+.7,dk+.85,WHITE,7)
    k.rail([(x(0)+.25,-H.half(0,1)+.2,pz),(x(0)+.25,-1.2,pz)],1.,1.4,3);k.rail([(x(0)+.25,1.,pz),(x(0)+.25,H.half(0,1)-.2,pz)],1.,1.4,3)
    m=x(.905);k.tube(k.F,'frame',[(m,0,fz),(m,0,fz+6.2)],[.2,.1],WHITE,7);k.bar(k.N,'frame',(m,-.7,fz+5),(m,.7,fz+5),.08,WHITE);k.box(k.N,'frame',m+.15,0,.3,.3,fz+4.2,fz+4.5,DARK);k.bar(k.N,'metal',(m,0,fz+6),(mx,0,zt+3.2),.025,DARK) if 0 else None
    k.bar(k.N,'metal',(m,0,fz+6),(H.xf(1)-.3,0,H.top(1)),.03,DARK)
    nh=min(.62,L*.068/(.92*len(name)));H.name(k,name,x(.9185),fb+1.05,nh);H.stern(k,name,fb+1.0,.5);H.stern(k,port,fb+.3,.34);H.marks(k,x(.955)-L*.02,.1);H.marks(k,x(.05),.1);H.marks(k,0,.1,3)
    for g in(-1,1): t=np.arange(9)/8*2*math.pi;k.line(k.N,'frame',[H.on(1.4+math.cos(a)*.3,hi+.45+math.sin(a)*.3,g,.02) for a in t],.05,WHITE);k.bar(k.N,'frame',H.on(1,hi+.45,g,.02),H.on(1.8,hi+.45,g,.02),.05,WHITE)
    return H
def tug(k,L=19,col=(30,32,36),name='BAMSEN',top=ORANGE,house=WHITE,R=None,port='ODENSE'):
    B=L*.34;fb=1.15;H=Hull(L,B,fb,rf=L*.05,ra=L*.04,td=.55,tw=.5,pd=2.4,pw=2.1,sd=.72,sw=.4,ta=.3,flare=1.2,sheer=(.95,.12),bul=lambda t:.75);T=[0,.05,.12,.22,.35,.5,.6,.7,.8,.87,.93,.97,1]
    H.skin(k,T,[RED,(220,220,214),col,col],(96,64,54),bands=(-.6,.3,.42),mid=(.55,1.),inner=(198,120,60),cap=DARK);z=fb;X=lambda t:-L/2+L*t
    H.strake(k,-L*.47,L*.42,lambda x:H.deck(H.t(x,fb))-.05,.34,RUBBER,12,'metal',k.F)
    for zz,r_ in((-.2,.27),(-.72,.24)): k.tube(k.N,'metal',[H.p(t,H.top(t)+zz,g,.1) for t,g in((.9,-1),(.94,-1),(.97,-1),(.99,-1),(1,1),(.99,1),(.97,1),(.94,1),(.9,1))],r_,RUBBER,7) # thick rubber round the bow
    for t in(.1,.2,.3,.4,.5,.6,.7,.8):
        for g in(-1,1): q=H.p(t,H.deck(t)-.35,g,.18);tyre(k,*q,.42,.24)
    A=rect(X(.36),X(.76),B*.56,B*.44);zd=H.deck(.5);k.prism(k.F,'frame',A,z-.05,A,z+2.35,house);k.wins(A,z,A,z+2.35,{0:4,2:4,1:3},.52,.78,.6);k.box(k.N,'frame',X(.56),0,L*.43,B*.64,z+2.3,z+2.42,OFF,True);z2=z+2.42
    for g in(-1,1): k.box(k.N,'frame',X(.42),g*B*.28,.75,.05,z+.1,z+2.,(150,156,156));k.rail([(X(.36),g*B*.3,z2),(X(.7),g*B*.27,z2)],.95,1.4,2);ring(k,X(.5),g*(B*.27+.05),z+1.2);raft(k,X(.41),g*B*.2,z2)
    k.rail([(X(.355),-B*.3,z2),(X(.355),B*.3,z2)],.95,1.3,2)
    w=B*.21;a,b=X(.5),X(.72);A=[(a,-w),(b-.9,-w),(b,-w*.5),(b,w*.5),(b-.9,w),(a,w)];C=scaled(A,1.1);k.prism(k.F,'frame',A,z2,A,z2+1.,top);k.prism(k.F,'frame',A,z2+1.,C,z2+2.2,house);k.wins(A,z2+1,C,z2+2.2,{0:3,1:1,2:2,3:1,4:3,5:2},.08,.92,.1);k.prism(k.F,'frame',scaled(C,1.12),z2+2.2,scaled(C,1.08),z2+2.36,top);k.face(k.N,'frame',[(*p,z2+2.2) for p in scaled(C,1.12)],OFF,(0,0,-1))
    z3=z2+2.36;m=X(.58);k.tube(k.F,'frame',[(m,0,z3),(m-.3,0,z3+4.2)],[.12,.06],WHITE,7)
    for h_,y in((1.6,.9),(2.7,.6)): k.bar(k.N,'frame',(m-.1,-y,z3+h_),(m-.1,y,z3+h_),.07,WHITE);[k.box(k.N,'frame',m-.1,g*y,.16,.16,z3+h_,z3+h_+.25,DARK) for g in(-1,1)]
    k.cyl(k.N,'frame',m+.7,0,.14,z3,z3+.5,WHITE,7);k.box(k.N,'frame',m+.7,0,.14,1.5,z3+.5,z3+.64,WHITE,True);k.cyl(k.N,'frame',m-.3,.7,.24,z3,z3+.5,WHITE,8,.1);k.box(k.N,'metal',X(.7),-.7,.3,.3,z3,z3+.35,STEEL);k.box(k.N,'metal',X(.7),.7,.3,.3,z3,z3+.35,STEEL)
    for g in(-1,1): # two funnels
        A=rect(X(.38),X(.46),.0);A=np.array([(X(.375),-.35),(X(.455),-.35),(X(.455),.35),(X(.375),.35)])+(0,g*B*.17);k.prism(k.F,'frame',A,z2,scaled(A,.86,-.12),z2+2.3,top);k.prism(k.N,'frame',scaled(A,.97,-.06),z2+1.45,scaled(A,.92,-.09),z2+1.85,WHITE,False);k.cyl(k.N,'metal',X(.405),g*B*.17,.15,z2+2.3,z2+2.75,DARK,7)
    k.tube(k.N,'metal',[(X(.27),-.8,z+.7),(X(.27),.8,z+.7)],.48,(86,92,90),10);k.box(k.N,'metal',X(.27),0,1.5,2.1,z,z+.35,DARK);[k.box(k.N,'metal',X(.27),g*.9,1.2,.14,z,z+1.35,top) for g in(-1,1)] # towing winch
    k.tube(k.N,'metal',[(X(.1),-B*.3,z+.1),(X(.1),-B*.26,z+1.2),(X(.1),B*.26,z+1.2),(X(.1),B*.3,z+.1)],.1,top,6);k.box(k.N,'metal',X(.88),0,.9,1.4,H.deck(.88),H.deck(.88)+.7,(86,92,90));bitts(k,X(.93),0,H.deck(.93))
    for g in(-1,1): bitts(k,X(.16),g*B*.33,z);bitts(k,X(.8),g*B*.25,H.deck(.8))
    H.name(k,name,X(.66),H.deck(.66)+.2,.4);H.stern(k,name,fb+.3,.36);H.stern(k,port,fb-.15,.24);H.marks(k,X(.93),.1,4);return H
def barge(k,L=34,col=(66,80,92),name='FLADEN 7',heap=(188,174,148),R=None):
    R=R or random.Random(int(L));B=L*.21;fb=1.3;H=Hull(L,B,fb,rf=L*.06,ra=L*.06,td=.97,tw=.9,pd=2,pw=2,sd=.98,sw=.95,ta=.05,flare=1,sheer=(.03,.03),bluff=.8);H.skin(k,[0,.03,.12,.5,.88,.97,1],[(70,48,42),col,col],(112,96,84),bands=(-.6,.2,.3),mid=(1.,));x0,x1,w=-L*.34,L*.34,B*.74;zc=fb+.95
    for g in(-1,1): k.box(k.F,'metalroof',0,g*w/2,x1-x0,.18,fb-.02,zc,(122,88,66));k.box(k.F,'metalroof',x0 if g<0 else x1,0,.18,w+.18,fb-.02,zc,(122,88,66))
    for s in np.arange(x0+.8,x1,1.8):
        for g in(-1,1): k.box(k.N,'metalroof',s,g*(w/2+.16),.1,.2,fb,zc-.1,(104,74,56))
    nx,ny=13,7;G=[[(x0+.1+(x1-x0-.2)*i/(nx-1),(-w/2+.1)+(w-.2)*j/(ny-1),0) for j in range(ny)] for i in range(nx)];G=np.array(G)
    for i in range(nx):
        for j in range(ny): e=min(1,min(i,nx-1-i)/2.5)*min(1,min(j,ny-1-j)/2.2);G[i,j,2]=fb+.35+1.35*e*(.72+.28*math.sin(i*1.7)+.1*R.random())
    k.grid(k.F,'gravel',G,[heap]*(ny-1),(0,0,1))
    k.prism(k.F,'frame',rect(-L*.455,-L*.385,B*.34),fb,rect(-L*.455,-L*.385,B*.34),fb+2.1,OFF);k.wins(rect(-L*.455,-L*.385,B*.34),fb,rect(-L*.455,-L*.385,B*.34),fb+2.1,{1:1,0:1,2:1},.5,.8,.5);k.box(k.N,'frame',-L*.42,0,L*.08,B*.4,fb+2.1,fb+2.2,DARK,True)
    for g in(-1,1):
        for s in(-.36,-.2,0,.2,.36): tyre(k,L*s,g*(B/2+.14),fb-.5,.4,.24)
        bitts(k,L*.42,g*B*.36,fb);bitts(k,-L*.37,g*B*.42,fb);k.rail([(-L*.47,g*B*.46,fb),(-L*.38,g*B*.46,fb)],1.,1.3,2,(214,170,50));k.rail([(L*.38,g*B*.46,fb),(L*.46,g*B*.45,fb)],1.,1.3,2,(214,170,50))
    k.cyl(k.F,'frame',L*.41,0,.3,fb-.3,fb+5.5,(150,110,70),9);k.box(k.N,'metal',L*.41,0,.9,.9,fb,fb+.8,(214,170,50));H.name(k,name,L*.28,.55,.5);H.marks(k,L*.42,.1,4);H.marks(k,-L*.42,.1,4);return H
def cutter(k,L=12,col=(36,76,124),name='SØLVPIL',R=None,mastc=(190,142,84),port='KERTEMINDE'):
    R=R or random.Random(len(name));B=L*.32;fb=.85;H=Hull(L,B,fb,rf=L*.05,ra=L*.03,td=.5,tw=.42,pd=2.1,pw=1.8,sd=.55,sw=.15,ta=.42,flare=1.1,sheer=(.95,.35),bul=lambda t:.5);T=[0,.05,.12,.22,.35,.5,.62,.74,.84,.92,.97,1];trim_=WHITE if sum(col)<420 else (40,70,110)
    H.skin(k,T,[(116,44,36),WHITE,col,col],(150,126,98),bands=(-.5,.16,.24),mid=(.6,1.),dmat='wood',inner=(206,200,184),cap=trim_);H.strake(k,-L*.48,L*.47,lambda x:H.top(H.t(x,fb))-.5,.12,trim_,10);X=lambda t:-L/2+L*t;z=fb
    A=rect(X(.13),X(.34),B*.5,B*.44);C=scaled(A,.97);k.prism(k.F,'frame',A,z-.05,C,z+2.15,OFF);k.wins(A,z,C,z+2.15,{0:2,2:2,1:3,3:1},.58,.86,.3);k.prism(k.F,'frame',scaled(C,1.16),z+2.15,scaled(C,1.1),z+2.25,(188,84,42));k.face(k.N,'frame',[(*p,z+2.15) for p in scaled(C,1.16)],OFF,(0,0,-1));k.box(k.N,'wood',X(.235),0,L*.215,B*.49,z+.0,z+.9,(140,92,56))
    k.cyl(k.N,'metal',X(.17),.3,.1,z+2.25,z+3.,DARK,7);k.cyl(k.N,'frame',X(.3),0,.1,z+2.25,z+2.6,WHITE,7);k.box(k.N,'frame',X(.3),0,.12,1.,z+2.6,z+2.72,WHITE,True)
    m=X(.64);zm=H.deck(.64);e=zm+L*.52;a=X(.07);za=H.deck(.07)
    k.tube(k.F,'wood',[(m,0,zm),(m-.1,0,e)],[.11,.06],mastc,7);k.tube(k.F,'wood',[(a,0,za),(a,0,za+L*.36)],[.08,.05],mastc,7);k.tube(k.F,'wood',[(m-.1,0,zm+1.5),(X(.38),0,zm+L*.3)],[.07,.05],mastc,6);k.bar(k.N,'metal',(X(.38),0,zm+L*.3),(m-.1,0,e-.3),.03,DARK)
    for q in((X(1)-.15,0,H.top(1)),(m-.5,B*.47,H.top(.6)),(m-.5,-B*.47,H.top(.6)),(m+.4,B*.42,H.top(.68)),(m+.4,-B*.42,H.top(.68)),(a,0,za+L*.36)): k.bar(k.N,'metal',q,(m-.1,0,e-.1),.025,DARK)
    for g in(-1,1): k.bar(k.N,'metal',(a-.3,g*B*.3,H.top(.05)),(a,0,za+L*.35),.025,DARK)
    k.tube(k.N,'metal',[(X(.44),-B*.24,z+.55),(X(.44),B*.24,z+.55)],.34,(40,96,92),9);[k.box(k.N,'metal',X(.44),g*B*.26,.8,.07,z,z+1.,(86,90,90)) for g in(-1,1)] # net drum
    k.box(k.N,'wood',X(.56),0,1.3,1.1,z,z+.5,(150,106,66));k.box(k.N,'wood',X(.56),0,1.4,1.2,z+.5,z+.57,(122,84,54))
    for i in range(6): k.box(k.N,'frame',X(.5)+.0+(i%2)*.0,B*(.3 if i<3 else -.3),.7,.42,z+.02+(i%3)*.24,z+.24+(i%3)*.24,[(56,110,170),(214,190,60),(206,70,50)][(i*2+len(name))%3])
    for i in range(3): k.cyl(k.N,'frame',X(.72)+i*.35,(-1)**i*.35,.2,H.deck(.74),H.deck(.74)+.38,[ORANGE,(236,206,60),WHITE][i],7,.12)
    k.tube(k.N,'metal',[(X(.84),-.35,H.deck(.84)+.4),(X(.84),.35,H.deck(.84)+.4)],.17,DARK,8);bitts(k,X(.9),0,H.deck(.9))
    for g in(-1,1):
        ring(k,X(.24),g*(B*.245+.05),z+1.0)
        for t in(.3,.5,.68): q=H.p(t,H.top(t)-.55,g,.16);tyre(k,*q,.26,.15)
    H.name(k,name,X(.84),H.deck(.84)+.1,.27,trim_);H.stern(k,name,fb+.3,.2,trim_);H.stern(k,port,fb-.02,.14,trim_);return H
# ---------- pleasure boats ----------
def fenders(k,H,ts,col=WHITE,sides=(-1,1)):
    for t in ts:
        for g in sides: q=H.p(t,H.top(t)*.55,g,.12);z=H.top(t);k.tube(k.N,'frame',[(q[0],q[1],.12),(q[0],q[1],.2),(q[0],q[1],.52),(q[0],q[1],.6)],[.04,.1,.1,.04],col,6,False);k.bar(k.N,'metal',(q[0],q[1],.6),H.p(t,z,g,0),.02,ROPE)
def sail(k,L=9,col=WHITE,name='',cover=(34,54,96),R=None,sides=(-1,1)):
    R=R or random.Random(int(L*10));B=L*.32;fb=L*.095+.06;H=Hull(L,B,fb,rf=L*.11,ra=-L*.03,td=.38,tw=.36,pd=2.1,pw=1.6,sd=.62,sw=.3,ta=.5,flare=.8,sheer=(.24,.02));T=[0,.1,.25,.4,.52,.64,.76,.86,.93,.975,1];st=(36,58,104) if sum(col)>500 else WHITE;X=lambda t:-L/2+L*t;z=fb;DK=(222,216,202)
    H.skin(k,T,[R.choice([(120,40,36),(34,48,86),(40,42,46)]),st,col,col],DK,bands=(-.45,.1,.17),mid=(.82,1.),dmat='frame');H.strake(k,-L*.48,L*.47,lambda x:H.top(H.t(x,fb))-.0,.07,(150,106,70),9,'wood')
    for g in(-1,1): X_=np.linspace(-L*.46,L*.42,9);k.grid(k.N,'frame',[[H.on(x,H.zd(x)-.22,g,.012),H.on(x,H.zd(x)-.16,g,.012)] for x in X_],[st],(0,g,0)) # stripe below the deck
    # coach roof with leaning sides and three long windows a side, sprayhood, cockpit
    a,b,w=X(.37),X(.76),B*.6;ch=L*.045+.05;A=[(a,-w/2),(X(.55),-w/2),(b,-w*.22),(b+L*.03,0),(b,w*.22),(X(.55),w/2),(a,w/2)];C=[(a,-w*.42),(X(.55),-w*.41),(b-L*.05,-w*.16),(b-L*.04,0),(b-L*.05,w*.16),(X(.55),w*.41),(a,w*.42)];zc=z+.02
    k.prism(k.F,'frame',A,zc-.05,C,zc+ch,WHITE,top=(232,230,222));k.wins(A,zc-.05,C,zc+ch,{0:2,1:1,4:1,5:2},.35,.78,.25)
    k.box(k.N,'glassroof',X(.6),0,.5,.5,zc+ch,zc+ch+.05,(60,72,80));k.box(k.N,'frame',X(.84),0,.5,.5,H.zd(X(.84))-.02,H.zd(X(.84))+.06,(90,100,106));k.box(k.N,'wood',X(.45),0,L*.13,.55,zc+ch,zc+ch+.05,(168,126,86));[k.bar(k.N,'wood',(X(.42),g*w*.33,zc+ch+.05),(X(.66),g*w*.22,zc+ch+.05),.04,(150,106,70)) for g in(-1,1)]
    cw=B*.44;c0,c1=X(.07),X(.355);k.box(k.F,'frame',(c0+c1)/2,0,c1-c0,cw*.4,z+.0,z+.02,(70,62,54))
    for g in(-1,1): k.box(k.F,'frame',(c0+c1)/2,g*B*.33,c1-c0,.1,z-.02,z+.26,WHITE);k.box(k.N,'wood',(c0+c1)/2,g*B*.22,c1-c0,B*.16,z,z+.13,(172,130,90));k.cyl(k.N,'metal',X(.27),g*B*.33,.08,z+.26,z+.42,STEEL,7)
    if L>9.5: t=np.arange(11)/10*2*math.pi;k.line(k.N,'metal',[(X(.14),math.cos(q)*.42,z+.62+math.sin(q)*.42) for q in t],.03,STEEL);k.box(k.N,'frame',X(.15),0,.16,.2,z,z+.65,WHITE)
    else: k.bar(k.N,'wood',(X(.03),0,z+.3),(X(.17),.12,z+.42),.05,(150,100,62))
    hood=[(X(.33),.98,.0),(X(.36),.95,.42),(X(.41),.86,.5),(X(.46),.78,.16)];k.grid(k.F,'fabric',[[(x,-w*.48*f,zc+ch*.7),(x,-w*.4*f,zc+ch*.7+h_*.9),(x,0,zc+ch*.7+h_*1.15+.04),(x,w*.4*f,zc+ch*.7+h_*.9),(x,w*.48*f,zc+ch*.7)] for x,f,h_ in hood],[cover]*4,(0,0,1))
    # rig
    m=X(.57);zm=zc+ch;H_=L*1.18;e=zm+H_;ST=(150,154,158);k.tube(k.F,'frame',[(m,0,zm),(m-.06,0,e)],[.065,.045],(206,208,210),6);bz=zm+.72;bb=X(.17);k.tube(k.F,'frame',[(m-.05,0,bz),(bb,0,bz+.03)],.05,(206,208,210),6)
    k.tube(k.F,'fabric',[(m-.02,0,bz+.55),(m-.16,0,bz+.28),(m-L*.14,0,bz+.17),(bb+.1,0,bz+.12)],[.07,.17,.15,.07],cover,6) # sail under its cover
    bow=(X(1)-.12,0,H.top(1)+.03);k.tube(k.F,'fabric',[bow,(m+.12,0,e-L*.1)],[.075,.04],(232,230,222),5);k.bar(k.N,'metal',(X(0)+.1,0,z),(m-.06,0,e),.018,ST)
    for g in(-1,1):
        s1=(m-.1,g*B*.3,zm+H_*.52);k.bar(k.N,'frame',(m,0,zm+H_*.52),s1,.045,(206,208,210));k.line(k.N,'metal',[(m-.1,g*B*.46,z),s1,(m,0,e-.15)],.018,ST);k.bar(k.N,'metal',(m-.35,g*B*.45,z),(m,0,zm+H_*.52),.018,ST)
        Q=[(*H.p(t,H.deck(t),g,-.1)[:2],H.deck(t)) for t in(.14,.3,.46,.62,.77)]
        for q in Q: k.bar(k.N,'metal',q,np.add(q,(0,0,.58)),.025,STEEL)
        bp=(*H.p(.9,H.deck(.9),g,-.06)[:2],H.deck(.9));sp=(*H.p(.02,H.deck(.02),g,-.08)[:2],z)
        for f in(.3,.57): k.line(k.N,'metal',[np.add(q,(0,0,f)) for q in [sp,*Q,bp]],.012,ST)
        k.line(k.N,'metal',[bp,np.add(bp,(0,0,.6)),(X(1)-.1,g*.1,H.top(1)+.62)],.03,STEEL);k.line(k.N,'metal',[sp,np.add(sp,(0,0,.6)),(X(0)+.05,g*.25,z+.6),(X(0)+.05,g*.25,z)],.03,STEEL)
    k.bar(k.N,'metal',(X(1)-.1,-.1,H.top(1)+.62),(X(1)-.1,.1,H.top(1)+.62),.03,STEEL);k.bar(k.N,'metal',(m-.06,0,e),(m-.06,0,e+.35),.015,DARK);k.box(k.N,'metal',X(1)-.25,0,.4,.16,H.top(1),H.top(1)+.07,STEEL)
    k.bar(k.N,'wood',(X(0)+.05,B*.2,z+.3),(X(0)-.45,B*.24,z+1.35),.03,(170,130,90));k.face(k.N,'fabric',[(X(0)-.15,B*.21,z+.7),(X(0)-.42,B*.24,z+1.28),(X(0)-.72,B*.26,z+.95),(X(0)-.5,B*.24,z+.5)],(190,36,44),(0,1,0));k.face(k.N,'fabric',[(X(0)-.15,B*.21,z+.7),(X(0)-.42,B*.24,z+1.28),(X(0)-.72,B*.26,z+.95),(X(0)-.5,B*.24,z+.5)],(190,36,44),(0,-1,0))
    fenders(k,H,(.3,.52),R.choice([WHITE,(40,70,130)]),sides)
    if name: H.stern(k,name,fb*.45,.16,st)
    return H
def motor(k,L=9,col=WHITE,name='',kind=0,cover=(34,54,96),R=None,sides=(-1,1)):
    """0 cabin cruiser, 1 wheelhouse boat, 2 wooden launch with a canopy, 3 open day boat"""
    R=R or random.Random(int(L*10));B=L*(.34 if kind!=2 else .3);fb=L*.1+(.12 if kind==0 else .0);H=Hull(L,B,fb,rf=L*(.13 if kind in(0,3) else .05),ra=-L*.01 if kind!=2 else L*.03,td=.48,tw=.5,pd=2.3,pw=1.7,sd=.9 if kind!=2 else .5,sw=.84 if kind!=2 else .2,ta=.25 if kind!=2 else .4,flare=.9,sheer=(.28,.0) if kind!=2 else (.55,.2),bul=lambda t:.0);X=lambda t:-L/2+L*t;z=fb;wood=(126,76,44)
    hc=wood if kind==2 and R.random()<.5 else col;st=(30,60,112) if sum(hc)>500 else WHITE;H.skin(k,[0,.1,.25,.4,.52,.64,.76,.86,.93,.975,1],[R.choice([(34,48,86),(40,42,46),(122,42,36)]),st,hc,hc],(218,212,198) if kind!=2 else (172,132,92),bands=(-.45,.1,.17),mid=(.6,1.),dmat='frame' if kind!=2 else 'wood')
    H.strake(k,-L*.48,L*.47,lambda x:H.top(H.t(x,fb))-.06,.09,STEEL if kind!=2 else (176,134,88),9,'frame')
    if kind in(0,3):
        for g in(-1,1): X_=np.linspace(-L*.42,L*.33,8);k.grid(k.N,'frame',[[H.on(x,fb*.52+.02*i,g,.012),H.on(x,fb*.52+.16+.02*i,g,.012)] for i,x in enumerate(X_)],[st],(0,g,0))
    def house(a,b,w,w1,h,lf,lb,walls,f=(.38,.84),top=WHITE,z=z,body=WHITE):
        A=rect(X(a),X(b),w,w1);C=rect(X(a)+lb,X(b)-lf,w*.88,w1*.84);k.prism(k.F,'frame',A,z-.05,C,z+h,body);k.wins(A,z-.05,C,z+h,walls,*f,.12);E=rect(X(a)+lb-.25,X(b)-lf+.15,w*.94,w1*.92);k.prism(k.F,'frame',E,z+h,scaled(E,.97),z+h+.07,top);k.face(k.N,'frame',[(*p,z+h) for p in E],OFF,(0,0,-1));return z+h+.07
    if kind==0:
        A=[(X(.58),-B*.34),(X(.84),-B*.15),(X(.84),B*.15),(X(.58),B*.34)];z1=H.deck(.62);k.prism(k.F,'frame',A,z-.05,[(X(.58),-B*.3),(X(.79),-B*.12),(X(.79),B*.12),(X(.58),B*.3)],z1+.38,WHITE);k.wins(A,z,[(X(.58),-B*.3),(X(.79),-B*.12),(X(.79),B*.12),(X(.58),B*.3)],z1+.38,{0:2,2:2},.5,.85,.3)
        t=house(.3,.62,B*.76,B*.68,1.3,L*.09,.1,{0:3,2:3,1:3});k.box(k.N,'frame',X(.7),0,.45,.45,z1+.36,z1+.43,(90,100,106))
        if L>8.8: k.box(k.F,'frame',X(.42),0,L*.2,B*.56,t,t+.42,WHITE);k.face(k.F,'glassroof',[(X(.52),-B*.26,t+.42),(X(.52),B*.26,t+.42),(X(.5),B*.24,t+.75),(X(.5),-B*.24,t+.75)],GLASS,(1,0,0));k.face(k.N,'glassroof',[(X(.52),-B*.26,t+.42),(X(.52),B*.26,t+.42),(X(.5),B*.24,t+.75),(X(.5),-B*.24,t+.75)],GLASS,(-1,0,0));k.box(k.N,'fabric',X(.37),0,.5,B*.4,t+.42,t+.75,cover)
        k.tube(k.F,'frame',[(X(.27),-B*.36,z),(X(.25),-B*.33,t+.6),(X(.25),B*.33,t+.6),(X(.27),B*.36,z)],.08,WHITE,6);k.cyl(k.N,'frame',X(.25),0,.22,t+.64,t+.84,WHITE,8);k.grid(k.F,'fabric',[[(x,-B*.38,z+.05),(x,-B*.37,zz),(x,0,zz+.12),(x,B*.37,zz),(x,B*.38,z+.05)] for x,zz in((X(.05),z+1.),(X(.29),z+1.38))],[cover,cover,cover,cover],(0,0,1));k.face(k.N,'fabric',[(X(.05),-B*.38,z),(X(.05),-B*.37,z+1.),(X(.05),0,z+1.12),(X(.05),B*.37,z+1.),(X(.05),B*.38,z)],cover,(-1,0,0));k.box(k.N,'wood',X(0)-.28,0,.6,B*.75,.28,.36,(160,120,80),True)
    elif kind==1:
        t=house(.34,.6,B*.62,B*.56,1.75,-.12,.0,{0:2,1:3,2:2,3:2},(.5,.88),top=(40,70,120));A=rect(X(.6),X(.8),B*.5,B*.26);k.prism(k.F,'frame',A,z-.05,scaled(A,.9),z+.55,WHITE);k.wins(A,z,scaled(A,.9),z+.55,{0:2,2:2},.35,.75,.4);k.tube(k.F,'frame',[(X(.42),0,t),(X(.4),0,t+1.5)],[.05,.03],WHITE,6);k.bar(k.N,'frame',(X(.41),-.4,t+1),(X(.41),.4,t+1),.04,WHITE);k.box(k.N,'frame',X(.5),0,.1,.8,t+.2,t+.3,WHITE,True);k.cyl(k.N,'metal',X(.37),B*.2,.05,t,t+.5,DARK,6)
        for g in(-1,1): k.box(k.N,'wood',X(.2),g*B*.32,L*.24,.35,z,z+.35,(170,128,88));k.rail([(*H.p(q,H.deck(q),g,-.08)[:2],H.deck(q)) for q in(.03,.16,.32)],.6,.9,2,STEEL,.03)
    elif kind==2:
        k.box(k.N,'wood',X(.35),0,L*.5,B*.62,z-.02,z+.02,(110,78,52));A=rect(X(.52),X(.78),B*.6,B*.34);k.prism(k.F,'wood',A,z-.05,scaled(A,.93),z+.55,(150,96,56),top=(226,220,204));k.wins(A,z,scaled(A,.93),z+.55,{0:3,2:3},.35,.78,.4);k.face(k.N,'glassroof',[(X(.53),-B*.28,z+.55),(X(.53),B*.28,z+.55),(X(.51),B*.26,z+1.05),(X(.51),-B*.26,z+1.05)],(70,86,92),(1,0,.2));k.face(k.N,'glassroof',[(X(.53),-B*.28,z+.55),(X(.53),B*.28,z+.55),(X(.51),B*.26,z+1.05),(X(.51),-B*.26,z+1.05)],(70,86,92),(-1,0,-.2))
        for g in(-1,1): k.box(k.N,'wood',X(.28),g*B*.33,L*.36,.3,z,z+.32,(176,130,84))
        k.box(k.N,'wood',X(.36),0,.9,.6,z,z+.42,(160,112,70));k.tube(k.N,'metal',[(X(.68),0,z+.5),(X(.68),0,z+1.5)],[.03,.02],(190,150,90),5)
        if R.random()<.6: k.grid(k.F,'fabric',[[(x,-B*.4,z+.1),(x,-B*.34,zz),(x,0,zz+.14),(x,B*.34,zz),(x,B*.4,z+.1)] for x,zz in((X(.1),z+.75),(X(.3),z+1.05),(X(.51),z+1.05))],[cover]*4,(0,0,1));k.face(k.N,'fabric',[(X(.1),-B*.4,z),(X(.1),-B*.34,z+.75),(X(.1),0,z+.89),(X(.1),B*.34,z+.75),(X(.1),B*.4,z)],cover,(-1,0,0))
    else:
        k.box(k.F,'frame',X(.3),0,L*.42,B*.66,z-.01,z+.02,(120,112,100));k.prism(k.F,'glassroof',rect(X(.5),X(.62),B*.7,B*.5),z+.02,rect(X(.48),X(.55),B*.62,B*.44),z+.5,(40,54,64),False);k.box(k.N,'fabric',X(.14),0,.5,B*.66,z,z+.42,(206,190,164));[k.box(k.N,'fabric',X(.4),g*B*.18,.5,.5,z,z+.7,(206,190,164)) for g in(-1,1)]
    if kind in(0,3,1) and(kind==3 or R.random()<.35): k.box(k.N,'metal',X(0)-.28,0,.45,.36,fb*.45,fb+.42,R.choice([DARK,WHITE,(40,60,110)]));k.box(k.N,'metal',X(0)-.24,0,.2,.14,-.4,fb*.45,DARK)
    if kind<2: P=[[(*H.p(t,H.deck(t),g,-.08)[:2],H.deck(t)) for t in(.56,.7,.82,.92)]+[(X(1)-.15,0,H.top(1))] for g in(-1,1)];[k.rail(q,.55,1.2,2,STEEL,.028) for q in P]
    for g in(-1,1): k.box(k.N,'metal',*H.p(.9,z,g,-.18)[:2],.22,.05,H.deck(.9),H.deck(.9)+.07,STEEL);k.box(k.N,'metal',*H.p(.05,z,g,-.15)[:2],.22,.05,z,z+.07,STEEL)
    fenders(k,H,(.25,.5),R.choice([WHITE,(40,70,130),(30,30,34)]),sides)
    if name: H.stern(k,name,fb*.5,.15,st)
    return H
def skiff(k,L=4.8,col=(190,150,60),name='',R=None,sides=(1,)):
    """open dinghy: one sees the inside"""
    R=R or random.Random(int(L*10+col[0]));B=L*.35;fb=.24;H=Hull(L,B,fb,rf=L*.07,ra=0,td=.35,tw=.35,pd=2.1,pw=1.7,sd=.78,sw=.6,ta=.4,flare=.7,sheer=(.0,.0),bul=lambda t:.3+.16*max(0,t*2-1)**2);H.skin(k,[0,.12,.3,.5,.65,.8,.9,.96,1],[(60,62,66),col,col,col],(150,114,78),bands=(-.3,.03,.08),mid=(.5,1.),dmat='wood',inner=(176,138,96),cap=(140,100,64))
    H.strake(k,-L*.47,L*.47,lambda x:H.top(H.t(x,.4))-.04,.06,(140,100,64),7,'wood')
    for s in(-.3,.02,.26): k.box(k.F,'wood',L*s,0,.25,H.w(L*s,.45)*2-.16,fb+.14,fb+.18,(178,138,94),True)
    k.face(k.F,'wood',[(-L/2+.05,-H.half(0,1)+.05,fb),(-L/2+.05,H.half(0,1)-.05,fb),(-L/2+.05,H.half(0,1)-.05,fb+.3),(-L/2+.05,-H.half(0,1)+.05,fb+.3)],(150,114,78),(1,0,0))
    if R.random()<.6: k.box(k.N,'metal',-L/2-.16,0,.34,.3,.3,.86,DARK);k.box(k.N,'metal',-L/2-.14,0,.14,.1,-.4,.3,DARK)
    else: [k.bar(k.N,'wood',(-L*.32,g*.18,fb+.22),(L*.28,g*.3,fb+.24),.05,(200,168,120)) for g in(-1,1)]
    return H
KIND={'sail':sail,'motor':motor,'skiff':skiff,'cutter':cutter,'tug':tug,'ship':coaster,'barge':barge}
BEAM={'ship':.165,'barge':.21,'sail':.32,'motor':.34,'skiff':.35,'cutter':.32,'tug':.34}
def movable():
    """the vessels that sail, for web/js/ships.js. Flat colours, materials by name"""
    import os;from common import ROOT;from meshio import Mesh,write_glb
    o={}
    for n,f in(('coaster',lambda k:coaster(k,56,(150,42,38),'TERNESUND','ODENSE',(150,42,38),(96,112,118))),('tug',lambda k:tug(k,17,(24,52,84),'STORMY',(222,176,44))),('motor',lambda k:motor(k,9.2,WHITE,'VILDAND',0)),('sail',lambda k:sail(k,9.6,(34,52,92),'BRISE',(120,40,40)))):
        F,N=Mesh(),Mesh();k=Kit(F,N,(0,0),0);f(k);
        for M,s in((F,''),(N,'_n')): o[n+s]=M.merged()
        print('SHIP',n,F.tris(),F.tris()+N.tris())
    p=os.path.join(ROOT,'web','data','ships.glz');write_glb(p,o);print('SHIP file',round(os.path.getsize(p)/1e3),'kB')
if __name__=='__main__': movable()
