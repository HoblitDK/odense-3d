"""Odense Stadion (Nature Energy Park), Odense Atletikstadion: stands with seats, roofs, floodlights, gates.
Plan and mast heights from OpenStreetMap; look from free photos on Wikimedia Commons (Category:Odense Stadion). Heights of stands and roofs are ESTIMATED from those photos."""
from lm_stadium_lib import *
BLUE=(34,84,168);WHITE=(232,234,238);CONC=(186,186,182);DARK=(66,72,80);CLAD=(222,224,222);GREY=(150,156,160)
SU=np.array([-.67061989,.74180116]);SV=np.array([.74180116,.67061989]);ST=Fr((-1495.782,87.011),SU,SV)   # a: along the pitch to the north-west, b: to the north-east
PZ=8.5
FONT={'O':'01110 10001 10001 10001 10001 10001 01110','D':'11110 10001 10001 10001 10001 10001 11110','E':'11111 10000 10000 11110 10000 10000 11111','N':'10001 11001 11001 10101 10011 10011 10001','S':'01111 10000 10000 01110 00001 00001 11110','B':'11110 10001 10001 11110 10001 10001 11110'}
def letters(t,rows,cols,kx=3):
    """seat pattern: True where a seat belongs to a letter; row 0 is the lowest"""
    A=np.zeros((rows,cols),bool);ky=max(1,rows//7);w=len(t)*7*kx-2*kx;x=(cols-w)//2;y=(rows-7*ky)//2
    for i,c in enumerate(t):
        g=np.array([[int(q) for q in r] for r in FONT[c].split()],bool)[::-1];g=np.repeat(np.repeat(g,ky,0),kx,1);x0=x+i*7*kx
        if x0>=0 and x0+g.shape[1]<=cols: A[y:y+g.shape[0],x0:x0+g.shape[1]]=g
    return A
class Stand:
    """straight stand. o: point on the pitch side below the middle of the front, q: direction away from the pitch, L length"""
    def __init__(s,o,q,L,z,tiers,front=1.15):
        s.o=np.asarray(o,float);s.q=np.asarray(q,float);s.d=np.array([s.q[1],-s.q[0]]);s.L=L;s.z=z;s.R=[];t=.25;h=z+front
        for k,(n,dp,r0,r1,kind) in enumerate(tiers): # rows, depth, rise of the first and last row, seat colour
            for i in range(n): s.R.append((t,dp,h,kind,i,n));t+=dp;h+=r0+(r1-r0)*i/max(n-1,1)
        s.depth=t;s.top=h
    def p(s,x,t,z=None): v=s.o+s.d*x+s.q*t;return v if z is None else (*v,z)
    def build(s,M,hero,aisle=13.5,word=None,sides=True):
        L=s.L/2;up=(0,0,1);fr=(*-s.q,0)
        if not hero: # a slope a little below the seats, so that its shadow does not stripe the near copy
            k=0
            while k<len(s.R):
                e=k
                while e+1<len(s.R) and s.R[e+1][3]==s.R[k][3]: e+=1
                a,b=s.R[k],s.R[e];c={'w':WHITE,'b':BLUE}.get(a[3],CONC);oq(M,'plaster',[s.p(-L,a[0],a[2]-.25),s.p(L,a[0],a[2]-.25),s.p(L,b[0]+b[1],b[2]),s.p(-L,b[0]+b[1],b[2])],up,c);k=e+1
            oq(M,'concrete',[s.p(-L,.2,s.z-.5),s.p(L,.2,s.z-.5),s.p(L,.2,s.R[0][2]),s.p(-L,.2,s.R[0][2])],fr,DARK)
        else:
            oq(M,'concrete',[s.p(-L,0,s.z-.5),s.p(L,0,s.z-.5),s.p(L,0,s.R[0][2]+.25),s.p(-L,0,s.R[0][2]+.25)],fr,(92,98,104));oq(M,'concrete',[s.p(-L,0,s.R[0][2]+.25),s.p(L,0,s.R[0][2]+.25),s.p(L,.25,s.R[0][2]+.25),s.p(-L,.25,s.R[0][2]+.25)],up,CONC);oq(M,'concrete',[s.p(-L,.25,s.R[0][2]+.25),s.p(L,.25,s.R[0][2]+.25),s.p(L,.25,s.R[0][2]),s.p(-L,.25,s.R[0][2])],(*s.q,0),CONC)
            nb=max(1,round(s.L/aisle));bw=s.L/nb;ns=int((bw-1.25)/.5);X=np.concatenate([-L+bw*i+bw/2+(np.arange(ns)-(ns-1)/2)*.5 for i in range(nb)]);S={}
            for j,(t,dp,h,kind,i,n) in enumerate(s.R):
                oq(M,'concrete',[s.p(-L,t,h),s.p(L,t,h),s.p(L,t+dp,h),s.p(-L,t+dp,h)],up,CONC)
                h1=s.R[j+1][2] if j+1<len(s.R) else None
                if h1 and h1>h: oq(M,'concrete',[s.p(-L,t+dp,h),s.p(L,t+dp,h),s.p(L,t+dp,h1),s.p(-L,t+dp,h1)],fr,(164,164,160))
                for k in range(nb+1): # aisles: a half step and a yellow nosing
                    x=min(max(-L+bw*k,-L+.35),L-.35);w=.62 if 0<k<nb else .35
                    if h1 and h1-h>.2: Q=[s.p(x-w*.8,t+dp-.34,0),s.p(x+w*.8,t+dp-.34,0)];oq(M,'concrete',[(*Q[0][:2],h),(*Q[1][:2],h),(*Q[1][:2],(h+h1)/2),(*Q[0][:2],(h+h1)/2)],fr,(210,186,70));oq(M,'concrete',[(*Q[0][:2],(h+h1)/2),(*Q[1][:2],(h+h1)/2),s.p(x+w*.8,t+dp,(h+h1)/2),s.p(x-w*.8,t+dp,(h+h1)/2)],up,CONC)
                if kind not in 'wb': # gangway: rail towards the lower tier
                    for z in(.55,1.05): beam(M,'metal',s.p(-L,t+.1,h+z),s.p(L,t+.1,h+z),.05,GREY)
                    for x in np.linspace(-L+.1,L-.1,nb*4+1): bx(M,'metal',s.p(x,t+.1),s.d,s.q,.05,.05,h,h+1.05,GREY)
                    continue
                c=np.tile(np.array(WHITE if kind=='w' else BLUE,float),(len(X),1))
                if word and kind=='b': A=S.setdefault(kind,letters(word,n,len(X)));c[A[i]]=WHITE
                c*=np.random.default_rng(j).uniform(.93,1.03,(len(X),1));c=np.minimum(c,255)
                b0=s.o+s.q*(t+dp-.3);b1=s.o+s.q*(t+dp-.16);f0=s.o+s.q*(t+dp-.68);x0,x1=(X-.21)[:,None],(X+.21)[:,None];z=lambda v:np.full((len(X),1),h+v)
                quads(M,'fabric',np.stack([np.c_[b0+s.d*x0,z(.4)],np.c_[b0+s.d*x1,z(.4)],np.c_[b1+s.d*x1,z(.82)],np.c_[b1+s.d*x0,z(.82)]],1),c)
                for k in range(nb): # the seat pans run on as one strip per block: saves half the triangles
                    m=k*ns;oq(M,'fabric',[(*(f0+s.d*(X[m]-.21)),h+.43),(*(f0+s.d*(X[m+ns-1]+.21)),h+.43),(*(b0+s.d*(X[m+ns-1]+.21)),h+.39),(*(b0+s.d*(X[m]-.21)),h+.39)],up,tuple(c[m:m+ns].mean(0)*.9))
        if sides: s.sides(M,hero)
    def sides(s,M,hero,col=(206,206,202)):
        for sg in(-1,1):
            x=sg*s.L/2;n=(*(s.d*sg),0)
            for j,(t,dp,h,*_) in enumerate(s.R if hero else s.R[::4]):
                dp=dp if hero else sum(r[1] for r in s.R[j*4:j*4+4]);g=min(float(dtm(*s.p(x,t))),float(dtm(*s.p(x,t+dp))))-.4
                if h+.9>g: oq(M,'concrete',[s.p(x,t,g),s.p(x,t+dp,g),s.p(x,t+dp,h+(.9 if hero else .1)),s.p(x,t,h+(.9 if hero else .1))],n,col);hero and oq(M,'concrete',[s.p(x-sg*.02,t,h),s.p(x-sg*.02,t+dp,h),s.p(x-sg*.02,t+dp,h+.9),s.p(x-sg*.02,t,h+.9)],(*(-s.d*sg),0),col)
            if hero: a,b=s.R[0],s.R[-1];beam(M,'metal',s.p(x,a[0],a[2]+1),s.p(x,b[0]+b[1],b[2]+1),.07,GREY)
    def rear(s,M,hero,top,sgn=None,doors=(),ins=0):
        """back wall: concrete base, ribbed cladding, an open band below the roof"""
        L=s.L/2;t=s.depth+ins;n=(*s.q,0);z0=min(float(dtm(*s.p(x,t))) for x in np.linspace(-L,L,9))-.4;zb=max(float(dtm(*s.p(x,t))) for x in np.linspace(-L,L,9))+2.9
        oq(M,'concrete',[s.p(-L,t,z0),s.p(L,t,z0),s.p(L,t,zb),s.p(-L,t,zb)],n,(176,176,172));oq(M,'cladding',[s.p(-L,t,zb),s.p(L,t,zb),s.p(L,t,top),s.p(-L,t,top)],n,(112,122,134));oq(M,'cladding',[s.p(-L,t-.15,s.R[-1][2]),s.p(L,t-.15,s.R[-1][2]),s.p(L,t-.15,top),s.p(-L,t-.15,top)],(*-s.q,0),(150,158,166));oq(M,'metal',[s.p(-L,t-.2,top),s.p(L,t-.2,top),s.p(L,t+.05,top),s.p(-L,t+.05,top)],(0,0,1),DARK)
        if ins>.05: # floor and sides between the last row and the wall
            h=s.R[-1][2];oq(M,'concrete',[s.p(-L,s.depth,h),s.p(L,s.depth,h),s.p(L,t,h),s.p(-L,t,h)],(0,0,1),CONC)
            for sg in(-1,1): oq(M,'concrete',[s.p(sg*L,s.depth-.02,z0),s.p(sg*L,t,z0),s.p(sg*L,t,h+.9),s.p(sg*L,s.depth-.02,h+.9)],(*(s.d*sg),0),(206,206,202))
        if not hero: return
        d=-s.d;m=lambda x:s.p(-x,t) # reading direction from outside
        for x in np.arange(-L+.3,L,.6): bx(M,'metal',m(x)+s.q*.03,d,s.q,.07,.06,zb,top,(98,108,120))
        bx(M,'metal',m(0)+s.q*.06,d,s.q,s.L,.14,zb-.08,zb+.1,DARK)
        for x in np.linspace(-L+.25,L-.25,max(3,round(s.L/7.5)+1)): bx(M,'concrete',m(x)+s.q*.2,d,s.q,.42,.42,z0,top-.1,(190,190,186))
        for x in doors:
            g=float(dtm(*m(x)))+.1;bx(M,'metal',m(x)+s.q*.04,d,s.q,2.6,.08,g,g+2.45,(46,52,60));bx(M,'metal',m(x)+s.q*.7,d,s.q,3.4,1.5,g+2.6,g+2.72,DARK,True)
            for k in(-.62,.62): bx(M,'metal',m(x)+d*k+s.q*.09,d,s.q,1.1,.04,g+.06,g+2.3,(96,106,118))
            if sgn: text(M,sgn,m(x),d,g+2.86,.42,WHITE,.12)
    def roof(s,M,hero,t0,t1,z0,z1,col=BLUE,word=None,fas=1.5,over=.5):
        """cantilever roof: t0 front edge at height z0 (underside), t1 back edge at z1"""
        L=s.L/2+over;P=[(-L,t0,z0),(L,t0,z0),(L,t1,z1),(-L,t1,z1)];oq(M,'cladding',[s.p(x,t,z) for x,t,z in P],(0,0,-1),(176,182,186));oq(M,'metalroof',[s.p(x,t,z+.5) for x,t,z in P],(0,0,1),(128,134,140))
        F=lambda a,b,lo,hi,n:oq(M,'plaster',[s.p(a[0],a[1],a[2]+lo),s.p(b[0],b[1],b[2]+lo),s.p(b[0],b[1],b[2]+hi),s.p(a[0],a[1],a[2]+hi)],n,col)
        F(P[0],P[1],-.5,fas-.5,(*-s.q,0));oq(M,'plaster',[s.p(-L,t0+.03,z0-.5),s.p(L,t0+.03,z0-.5),s.p(L,t0+.03,z0+fas-.5),s.p(-L,t0+.03,z0+fas-.5)],(*s.q,0),GREY);F(P[1],P[2],0,.6,(*s.d,0));F(P[3],P[0],0,.6,(*-s.d,0));F(P[2],P[3],0,.6,(*s.q,0))
        n=max(3,round(s.L/8)+1)
        for x in np.linspace(-s.L/2+.3,s.L/2-.3,n):
            tc=min(s.depth-.3,t1-.4);zc=z0+(z1-z0)*(tc-t0)/(t1-t0);zt=s.R[-1][2];bx(M,'metal',s.p(x,tc),s.d,s.q,.3,.3,zt-.1 if hero else zt,zc,(208,210,210))
            if hero:
                beam(M,'metal',s.p(x,tc,zc-.2),s.p(x,t0+.4,z0-.18),.24,(208,210,210));tm=(tc+t0)/2;beam(M,'metal',s.p(x,tc,zc-1.7),s.p(x,tm,z0+(z1-z0)*(tm-t0)/(t1-t0)-.3),.15,(208,210,210))
        if hero:
            for t in np.linspace(t0+1,t1-1,6): z=z0+(z1-z0)*(t-t0)/(t1-t0);beam(M,'metal',s.p(-L+.1,t,z-.07),s.p(L-.1,t,z-.07),.12,(150,156,160))
            if word: text(M,word,s.p(0,t0),s.d,z0-.5+fas*.26,fas*.5,WHITE,.04,maxw=s.L*.8)
def gatehouse(M,p,q,t,hero,z=None):
    """turnstile building: dark canopy with barred gates (photo Odense 042)"""
    p,q=np.asarray(p,float),np.asarray(q,float);L=np.linalg.norm(q-p);d=(q-p)/L;n=np.array([d[1],-d[0]]);c=(p+q)/2;g=float(dtm(*c))+.1 if z is None else z
    bx(M,'metal',c,d,n,L+1.2,3.4,g+2.7,g+3.7,(70,76,84),True)
    if not hero: bx(M,'concrete',c,d,n,L,.3,g-.4,g+2.7,(110,116,122));return
    k=max(2,round(L/1.5))
    for i in range(k+1): bx(M,'metal',p+d*L*i/k+n*1.2,d,n,.09,.09,g-.3,g+2.7,(128,134,140))
    for i in range(k):
        a=p+d*L*(i+.5)/k;w=L/k-.2
        for z in(.12,1.1,2.1): bx(M,'metal',a+n*1.2,d,n,w,.05,g+z,g+z+.05,(150,156,160),True)
        for x in np.arange(-w/2+.06,w/2,.14): bx(M,'metal',a+d*x+n*1.2,d,n,.022,.022,g+.12,g+2.1,(150,156,160))
        bx(M,'steel',a+n*.1+d*.5,d,n,.22,1.0,g,g+1.05,(150,154,158)) # turnstile
    bx(M,'concrete',c-n*1.5,d,n,L,.15,g-.3,g+2.7,(58,80,128));text(M,t,c+n*1.7,d,g+3.0,.36,WHITE,.03,maxw=L)
def dugout(M,p,d,n,L,z):
    bx(M,'concrete',p-n*.75,d,n,L,.1,z,z+1.0,(70,76,84));Q=[];
    for a0,a1 in zip(np.linspace(0,1.5,5)[:-1],np.linspace(0,1.5,5)[1:]):
        f=lambda a:(-.75+1.5*math.sin(a*1.05),1.0+1.1*math.sin(a));u,v=f(a0),f(a1);oq(M,'railglass',[(*(p-d*L/2+n*u[0]),z+u[1]),(*(p+d*L/2+n*u[0]),z+u[1]),(*(p+d*L/2+n*v[0]),z+v[1]),(*(p-d*L/2+n*v[0]),z+v[1])],(0,0,1),(190,205,215))
    for x in np.linspace(-L/2,L/2,4): bx(M,'metal',p+d*x-n*.7,d,n,.06,.06,z,z+2.0,WHITE);beam(M,'metal',(*(p+d*x-n*.7),z+2),(*(p+d*x+n*.75),z+2.1),.06,WHITE)
    for x in np.arange(-L/2+.4,L/2-.2,.55): bx(M,'fabric',p+d*x-n*.3,d,n,.46,.45,z+.38,z+.46,BLUE);bx(M,'fabric',p+d*x-n*.55,d,n,.46,.06,z+.46,z+1.05,BLUE)
def stadium_main(s,b,M,hero):
    """both end stands and the main stand with its lounge building"""
    # B stand behind the north-west goal, D stand behind the south-east goal
    for a,q,bm,L,name,roofw in((60.1,SU,1.9,83.6,'RICHARD MØLLER NIELSEN','INDGANG B'),(-60.6,-SU,.2,86.8,'ODENSE','INDGANG D')):
        k=Stand(ST.p(a,bm),q,L,PZ,[(8,.76,.3,.36,'w' if a<0 else 'b'),(1,1.25,.2,.2,'g'),(10 if a>0 else 13,.74,.4,.46,'b')]);k.build(M,hero,word=None if a>0 else 'OB')
        D=16. if a>0 else 20.;t1=D+.1;zr=k.top+2.9;k.rear(M,hero,k.top+1.5,roofw,(-L*.34,0,L*.34),ins=D-k.depth);k.roof(M,hero,t1-11.3,t1,zr+.9,zr,word=name)
        if hero and a>0: # score board
            c=k.p(0,t1-11.1);bx(M,'metal',c,k.d,k.q,5.4,.4,zr-1.35,zr+.35,(30,32,36),True);text(M,'OB 0 - 0',c-k.q*.2,k.d,zr-.95,.62,(226,64,48),.03)
    # A stand: seats along the whole pitch, blue tier and glass lounges in the middle
    for a0,a1,T in((-42,30.4,[(11,.8,.3,.36,'w'),(1,1.2,.2,.2,'g'),(8,.78,.42,.46,'b')]),(30.4,59,[(12,.8,.3,.36,'w')]),(-60,-42,[(12,.8,.3,.36,'w')])):
        k=Stand(ST.p((a0+a1)/2,-40.1),-SV,a1-a0,PZ,T);k.build(M,hero,aisle=12)
        if a0==-42: mid=k
        else: k.rear(M,hero,k.top+1.1,None,(),ins=.2)
    q=-SV;d=SU;n=q;bi,bo=-40.1-mid.depth-.1,-73.7;c=ST.p(-5.8,(bi+bo)/2);G=min(float(dtm(*ST.p(a,bo))) for a in(-42,-20,0,30))+.1;zb=mid.R[-1][2];zt=G+13.4;zf=zt+1.9;W=72.4;h3=zf-.4-zb
    R=lambda a0,a1,z0,z1,bb,hint,mat='cladding',col=CLAD:oq(M,mat,[(*ST.p(a0,bb),z0),(*ST.p(a1,bb),z0),(*ST.p(a1,bb),z1),(*ST.p(a0,bb),z1)],hint,col)
    out,inn=(*-SV,0),(*SV,0);A0,A1=-42,30.4;g0,g1=A0+17,A1-20 # glass in the middle of the street side
    R(A0,g0,G-1,zt,bo,out);R(g1,A1,G-1,zt,bo,out)
    for a,sg in((A0,-1),(A1,1)): oq(M,'cladding',[(*ST.p(a,bi),PZ),(*ST.p(a,bo),G-1),(*ST.p(a,bo),zt),(*ST.p(a,bi),zf-.3)],(*(SU*sg),0),CLAD)
    # roof: rises towards the pitch and reaches over the seats
    Lr=W/2+1.6;ca=-5.8;P=[(ca-Lr,bo-1.2,zt),(ca+Lr,bo-1.2,zt),(ca+Lr,-45.5,zf+1.3),(ca-Lr,-45.5,zf+1.3)];oq(M,'cladding',[(*ST.p(a,v),z) for a,v,z in P],(0,0,-1),(150,156,160));oq(M,'metalroof',[(*ST.p(a,v),z+.55) for a,v,z in P],(0,0,1),(104,110,116))
    for (i,j),hn in(((0,1),out),((2,3),inn),((1,2),(*SU,0)),((3,0),(*-SU,0))): oq(M,'metal' if hero else 'cladding',[(*ST.p(*P[i][:2]),P[i][2]-.1),(*ST.p(*P[j][:2]),P[j][2]-.1),(*ST.p(*P[j][:2]),P[j][2]+.6),(*ST.p(*P[i][:2]),P[i][2]+.6)],hn,(58,64,70))
    if not hero:
        R(g0,g1,G-1,zt,bo,out,'glassroof',(70,92,100));R(A0,A1,zb,zf-.3,bi,inn,'glassroof',(70,92,100));return
    for a in np.linspace(A0+1,A1-1,10): # steel beams below the roof
        beam(M,'metal',(*ST.p(a,bi+.3),zf-.35),(*ST.p(a,-46),zf+1.05),.34,(70,76,82));beam(M,'metal',(*ST.p(a,bi+.2),zf-2.6),(*ST.p(a,-50.5),zf+.55),.18,(70,76,82))
    cw=(g1-g0)/15;fh=(zt-.4-G)/5
    for i in range(15):
        for j in range(5): s.addwin(ST.p(g0+cw*(i+.5),bo+.12),G+.1+fh*j,n,cw-.05,fh-.05,6 if j==0 and i in(6,7,8) else 3,(44,48,54),i*7+j)
        bx(M,'metal',ST.p(g0+cw*i,bo-.03),d,n,.09,.16,G-.2,zt,(54,58,64))
    R(g0,g1,G-1,G+.1,bo+.1,out,'concrete',CONC)
    for j in range(1,6): bx(M,'metal',ST.p((g0+g1)/2,bo-.02),d,n,g1-g0,.14,G+.1+fh*j-.1,G+.1+fh*j+.06,(54,58,64))
    bx(M,'metal',ST.p((g0+g1)/2,bo-1.2),d,n,cw*5,2.5,G+3.0,G+3.2,(70,76,84),True);text(M,'NATURE ENERGY PARK',ST.p((g0+g1)/2,bo-2.45),-d,G+3.35,.7,WHITE)
    for k in(-1,1): bx(M,'metal',ST.p((g0+g1)/2+k*cw*2.3,bo-2.2),d,n,.16,.16,G-.3,G+3,(70,76,84))
    for x0,x1 in((A0,g0),(g1,A1)): # the white blocks: joints, a few dark windows, doors
        for a in np.arange(x0,x1-.5,3.0): bx(M,'cladding',ST.p(a+.02,bo-.01),d,n,.05,.04,G-.5,zt,(186,188,188))
        for j in range(1,5): bx(M,'cladding',ST.p((x0+x1)/2,bo-.01),d,n,x1-x0,.04,G+fh*j,G+fh*j+.05,(186,188,188))
        m=(x0+x1)/2
        for j in(1,2,3,4):
            for o in(-4,-1.9): s.addwin(ST.p(m+o,bo),G+fh*j+.8,n,2.0,1.15,3,(40,44,48),j)
        for o in(-1.5,0): s.addwin(ST.p(m+o,bo),G,n,1.45,2.5,6,(44,48,54),3)
        bx(M,'metal',ST.p(m-.75,bo-.7),d,n,4,1.4,G+2.7,G+2.85,(70,76,84),True)
    for a,sg in((A0,-1),(A1,1)):
        nn=SU*sg
        for j in range(4): s.addwin(ST.p(a,-69.5),G+fh*j+.3,nn,1.3,fh-.5,3,(40,44,48),j)
        for j in(2,3): s.addwin(ST.p(a,-61),G+fh*j+.7,nn,2.4,1.2,3,(40,44,48),j)
        text(M,'ODENSE BOLDKLUB',ST.p(a,-65.6),(-nn[1],nn[0]),zt-2.2,.75,BLUE,.06,maxw=11)
    nc=30;cw=W/nc;nf=3;f2=h3/nf # lounges with glass towards the pitch
    for i in range(nc):
        for j in range(nf): s.addwin(ST.p(A0+cw*(i+.5),bi-.15),zb+.1+f2*j,SV,cw-.06,f2-.1,3,(46,50,56),i*5+j)
    for j in range(nf+1): bx(M,'metal',ST.p(-5.8,bi-.05),d,SV,W,.22,zb+f2*j-.06,zb+f2*j+.12,(62,68,74))
    bx(M,'concrete',ST.p(-5.8,bi+.55),d,SV,W,1.3,zb+f2-.1,zb+f2+.08,(150,152,152),True);M.quad('railglass',*[(*ST.p(a,bi+1.2),zb+f2+z) for a,z in((A1,.08),(A0,.08),(A0,1.1),(A1,1.1))],(170,190,200))
    for a,v,w in((-30,-64,7),(-12,-66,5),(12,-65,8)): z=zt+.5+(v-bo)*.11;bx(M,'cladding',ST.p(a,v),d,n,w,4,z,z+1.7,(96,102,108)) # plant on the roof
    # gates in the corners, floodlights, technical areas, boards
    gatehouse(M,ST.p(76.6,-44.4),ST.p(67,-51.0),'INDGANG TRIBUNE A-B-C',True)
    gatehouse(M,ST.p(-62,-50.6),ST.p(-77,-50.6),'INDGANG TRIBUNE A-D',True)
    for a in(-14,14): dugout(M,ST.p(a,-37.6),SU,SV,8.5,PZ+.1)
    boards(M)
def boards(M):
    """advertising boards round the pitch: plain colours and plain words"""
    T=['ODENSE','HC ANDERSEN','FYN','ODENSE BOLDKLUB','CYKELBYEN'];C=[(30,60,128),(236,238,240),(30,60,128),(24,28,34),(236,238,240)];k=0
    for p,q in(((-52,37.4),(52,37.4)),((56.8,34),(56.8,-34)),((-57,-34),(-57,34)),((52,-38.9),(20,-38.9)),((-20,-38.9),(-52,-38.9))):
        p,q=ST.p(*p),ST.p(*q);L=np.linalg.norm(q-p);d=(q-p)/L;n=np.array([d[1],-d[0]])
        if n@(ST.c-(p+q)/2)<0: d=-d;n=-n;p,q=q,p
        N=round(L/6)
        for i in range(N):
            c=p+d*L*(i+.5)/N;e=k%5;k+=1;bx(M,'frame',c-n*.05,d,n,L/N-.03,.08,PZ+.08,PZ+.98,C[e],True);k%2 or text(M,T[e],c,d,PZ+.34,.42,WHITE if sum(C[e])<400 else (26,44,92),.02,maxw=L/N*.84)
def stadium_east(s,b,M,hero):
    """C stand along the north-east side: white lower tier, blue upper tier with the town's name in white seats (photo Odense 086)"""
    k=Stand(ST.p(-2.8,40.5),SV,104.6,PZ,[(11,.78,.28,.36,'w'),(1,1.3,.2,.2,'g'),(14,.76,.42,.48,'b')]);k.build(M,hero,word='ODENSE',aisle=13);D=22.6
    k.rear(M,hero,k.top+1.6,'INDGANG C',(-40,-20,0,20,40),ins=D-k.depth);zr=k.top+3.2;k.roof(M,hero,D-13,D+.3,zr+1.1,zr,word='NATURE ENERGY PARK')
    for p,a in(((-1582,105),90),((-1503,175),180),((-1407,68),270),((-1485,-2),0)): mast(M,p,float(dtm(*p)),43,(math.sin(math.radians(a)),math.cos(math.radians(a))),s.win if hero else None,6,5,hero)
# ---------- athletics ----------
AT=Fr((-1421.1266,219.9425),(-.67085388,.74158956),(.74158956,.67085388))
def athletics(s,b,M,hero):
    """main stand of the athletics ground: 1,200 seats with club rooms below (Wikipedia); roof ESTIMATED"""
    k=Stand(AT.p(-2.8,-51.5),-AT.v,55.6,7.75,[(12,.78,.38,.42,'b')],1.5);k.build(M,hero,aisle=11);k.rear(M,hero,k.top+.6,None,(-18,0,18),ins=.4);zr=k.top+2.7;k.roof(M,hero,1.2,10.6,zr+.8,zr,(236,238,238),'ODENSE ATLETIKSTADION',1.0)
    for p,a in(((-1343,200),280),((-1504,234),100),((-1433,299),170),((-1414,136),5)): mast(M,p,float(dtm(*p)),30,(math.sin(math.radians(a)),math.cos(math.radians(a))),s.win if hero else None,4,4,hero)
CUSTOM={655158268:stadium_main,655158270:stadium_east,260589762:athletics}
