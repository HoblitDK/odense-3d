"""Single things in parks and streets that pictures show (data/facades/street_*.json): butterflies and lily playground in Munke Mose, the round island of Eventyrhaven,
steel domes in Kongens Have, the red hill and walkway of Pulsparken, flower beds, signs at the car park entrances. Places from the notes; sizes and counts judged by eye."""
import math,random,numpy as np,shapely
from common import *
from landmarks import bx,beam
from lm_parks import Kit,tri,unit
GREY=(132,138,142)
def two(M,mat,V,F,col):
    """thin sheet seen from both sides; every face has its own corners so that the light is right"""
    for f in F:
        for g in(f,f[::-1]): M.add(mat,[V[i] for i in g],[(0,1,2)],[(0,0),(1,0),(0,1)],col)
def disc(M,mat,c,r,z,col,n=12,t=.05,tilt=(0,0)):
    """round plate, c centre, tilt as slope in x and n"""
    a=np.linspace(0,2*math.pi,n+1)[:-1];P=[(c[0]+r*math.cos(x),c[1]+r*math.sin(x),z+r*(math.cos(x)*tilt[0]+math.sin(x)*tilt[1])) for x in a]
    F=[(0,i,i+1) for i in range(1,n-1)];uv=[(p[0],p[1]) for p in P];M.add(mat,P,F,uv,col);B=[(p[0],p[1],p[2]-t) for p in P];M.add(mat,B,[f[::-1] for f in F],uv,tuple(.7*v for v in col))
    for i in range(n): j=(i+1)%n;M.quad(mat,B[i],B[j],P[j],P[i],col)
def dome(M,mat,c,A,B,t,h,z,col,n=18,m=5,zf=None):
    """half ellipsoid standing on the ground"""
    u=np.array([math.cos(t),math.sin(t)]);v=np.array([-u[1],u[0]]);V=[];UV=[]
    for j in range(m+1):
        e=j/m*math.pi/2
        for i in range(n): x=2*math.pi*i/n;q=np.asarray(c)+u*A*math.cos(e)*math.cos(x)+v*B*math.cos(e)*math.sin(x);V.append((*q,(zf(q) if zf else z)+h*math.sin(e)-(.15 if j==0 else 0)));UV.append((q[0],q[1]))
    F=[]
    for j in range(m):
        for i in range(n): a,b=j*n+i,j*n+(i+1)%n;F+=[(a,b,b+n),(a,b+n,a+n)]
    M.add(mat,V,F,UV,col)
def band(k,mat,c,r0,r1,col,lift=.03,n=48,skip=()):
    """ring on the ground"""
    for i in range(n):
        if any(a<=i/n<b for a,b in skip): continue
        a,b=2*math.pi*i/n,2*math.pi*(i+1)/n;k.flat(mat,[(c[0]+r*math.cos(x),c[1]+r*math.sin(x)) for r,x in((r0,a),(r1,a),(r1,b),(r0,b))],col,lift)
def butterflies(k,R):
    c=np.array([613,-639.]);M=k.M(c);lv=[z for p,z in k.P.g.waterlv if p.contains(Point(c))]
    if M is None or not lv: return
    C=[(225,205,50),(225,120,190),(70,160,225),(240,240,235),(230,150,40)]
    for i in range(12):
        q=c+np.array([R.uniform(-15,15),R.uniform(-9,9)])
        if not any(p.buffer(-1).contains(Point(q)) for p,z in k.P.g.waterlv): continue
        h=lv[0]+R.uniform(2,5);bx(M,'metal',q,np.array([1.,0]),np.array([0,1.]),.05,.05,lv[0]-.6,h,GREY);a=R.random()*6.28;d=np.array([math.cos(a),math.sin(a)]);n=np.array([-d[1],d[0]]);col=C[i%5]
        for sg in(1,-1):
            P=[(*q,h),(*(q+d*.55+n*sg*.75),h+.55),(*(q+d*.1+n*sg*1.0),h+.45),(*(q-d*.1+n*sg*.55),h+.25),(*(q-d*.5+n*sg*.6),h+.3),(*(q-d*.35+n*sg*.15),h+.05)];F=[(0,1,2),(0,2,3),(0,3,4),(0,4,5)];two(M,'plaster',P,F,col)
        bx(M,'metal',q,d,n,.7,.08,h-.03,h+.06,(50,46,44))
def lilies(k,R):
    c=np.array([605,-677.]);M=k.M(c)
    if M is None: return
    for i in range(25):
        q=c+np.array([R.gauss(0,5),R.gauss(0,3.6)])
        if k.tkey(q)==k.tkey(c) and k.P.free(q,.8): disc(M,'plaster',q,R.uniform(.2,.8),k.z(q)+R.uniform(.12,.4),R.choice([(75,140,90),(70,150,110),(110,170,90)]),10,.12)
    for x,y in((-3,2.5),(2.6,3.2),(.4,-3.4)):
        q=c+np.array([x,y])
        if k.tkey(q)!=k.tkey(c): continue
        z=k.z(q);beam(M,'metal',(*q,z-.2),(*(q+np.array([.5,.2])),z+4),.16,(60,120,70));disc(M,'metal',q+np.array([.5,.2]),1.7,z+4.05,(84,160,84),14,.06,(.25,.12));k.P.solid.append(Point(q).buffer(.3))
def island(k,R):
    """Eventyrhaven: gravel rings with sett edges, clipped hedge ring, flower arcs"""
    c=np.array([1060,-204.])
    if k.M(c) is None: return
    for r in(4.6,10.2,15.4): band(k,'gravel',c,r-.75,r+.75,(228,212,190));band(k,'setts',c,r+.75,r+.9,(190,188,184),.045);band(k,'setts',c,r-.9,r-.75,(190,188,184),.045)
    for a in range(4): # hedge with four openings
        t=np.linspace(a*math.pi/2+.16,(a+1)*math.pi/2-.16,9);k.hedge(LineString([(c[0]+7.2*math.cos(x),c[1]+7.2*math.sin(x)) for x in t]),.9,1.3)
    FL=[(244,238,200),(120,24,50),(228,112,54),(120,66,150),(228,150,172),(196,34,44)]
    for a in range(4):
        t0,t1=a*math.pi/2+.2,(a+1)*math.pi/2-.2;T=np.linspace(t0,t1,15)
        for x,y in zip(T,T[1:]): k.flat('soil',[(c[0]+r*math.cos(w),c[1]+r*math.sin(w)) for r,w in((11.7,x),(14,x),(14,y),(11.7,y))],(150,140,130),.05)
        for i in range(150):
            r=R.uniform(11.9,13.8);x=R.uniform(t0+.02,t1-.02);q=(c[0]+r*math.cos(x),c[1]+r*math.sin(x));M=k.M(q)
            if M is not None: k.tuft(M,q,.2,R.uniform(.35,.7),k.z(q)+.03,FL[(int((x-t0)*9)+a)%6] if R.random()<.8 else (110,150,80),'fabric',4,i)
def paperboat(k):
    c=np.array([1059,-168.]);b=min(((p.distance(Point(c)),i) for i,(p,z) in enumerate(k.P.g.waterlv)),default=(99,0));M=k.M(c)
    if M is None or b[0]>6: return
    p,z=k.P.g.waterlv[b[1]];q=c if p.buffer(-1.5).contains(Point(c)) else np.array(shapely.ops.nearest_points(p.buffer(-2),Point(c))[0].coords[0]) if not p.buffer(-2).is_empty else None
    if q is None: return
    d=np.array([.8,-.6]);n=np.array([.6,.8]);P=lambda x,y,h:(*(q+d*x+n*y),z+h);W=(240,240,236)
    V=[P(-1.6,0,.75),P(1.6,0,.75),P(-.7,.55,.35),P(.7,.55,.35),P(-.7,-.55,.35),P(.7,-.55,.35),P(-.8,0,-.1),P(.8,0,-.1),P(0,0,1.35),P(-.75,0,.3),P(.75,0,.3)]
    F=[(0,6,2),(2,6,7),(2,7,3),(3,7,1),(0,4,6),(4,7,6),(4,5,7),(5,1,7),(9,10,8)];two(M,'plaster',V,F,W)
def domes(k,R):
    for i in range(9):
        q=np.array([785+(i%3)*2.1-2+R.uniform(-.4,.4),385+(i//3)*2.1+R.uniform(-.4,.4)]);M=k.M(q)
        if M is not None and k.P.free(q,.7): dome(M,'steel',q,.42,.42,0,.42,k.z(q),(196,196,192),12,4);k.P.solid.append(Point(q).buffer(.4))
def puls(k,R):
    c=np.array([-1424,-812.]);M=k.M(c);RED=(236,176,184)
    if M is None: return
    if k.P.free(c,1): dome(M,'rubber',c,17,10.5,.5,2.5,0,RED,30,7,lambda q:k.z(q));k.P.solid.append(shapely.affinity.rotate(shapely.affinity.scale(Point(c).buffer(1),15,9),math.degrees(.5)))
    L=[(-1425,-808),(-1411,-792),(-1402,-796),(-1392,-779),(-1382,-781),(-1372,-764),(-1360,-760)]
    for a,b in zip(L,L[1:]):
        a,b=np.array(a,float),np.array(b,float);d=unit(b-a);n=np.array([-d[1],d[0]]);m=(a+b)/2;Q=k.M(m)
        if Q is not None: z=max(k.z(a),k.z(b),k.z(m));bx(Q,'metal',m,d,n,np.linalg.norm(b-a)+1.2,2.,z+.12,z+.22,(158,88,84),True)
    q=next((np.array(v,float) for v in((-1289,-709),(-1300,-700),(-1278,-709),(-1289,-685)) if k.P.free(np.array(v,float),3.2)),np.array([-1289,-709.]));Q=k.M(q)
    if Q is not None:
        z=k.z(q);X=np.array([1.,0]);Y=np.array([0,1.]);H=(3.5,5.,4.2)
        for i,h in enumerate(H): bx(Q,'metal',q+X*(i*3-3),X,Y,.22,.22,z-.3,z+h,(206,40,44));k.P.solid.append(Point(q+X*(i*3-3)).buffer(.25))
        bx(Q,'steel',q,X,Y,6.2,.09,z+2.9,z+2.99,(190,192,192),True)
        for x in(-1.9,1.3):
            for w in(0,.5): bx(Q,'metal',q+X*(x+w),X,Y,.02,.02,z+.55,z+2.9,(90,92,94))
            bx(Q,'wood',q+X*(x+.25),X,Y,.55,.22,z+.5,z+.55,(50,50,52),True)
def carparks(k):
    """blue P signs at the entrances of the covered car parks"""
    for x,n in((1085,498),(1153,393),(971,339),(1101,-49),(504,-367),(389,19),(972,-286),(669,183),(863,640)):
        c=np.array([x,n],float);M=k.M(c);best=None
        if M is None: continue
        for r in(3,5,7,9):
            for a in range(8):
                q=c+r*np.array([math.cos(a*.785),math.sin(a*.785)])
                if k.P.free(q,.5) and not k.P.road.intersects(Point(q).buffer(.5)): best=q;break
            if best is not None: break
        if best is None: continue
        q=best;M=k.M(q);_,f,_=k.P.near_ang(q);n_=np.array([math.cos(f),math.sin(f)]);d=np.array([-n_[1],n_[0]]);z=k.z(q)
        bx(M,'metal',q,d,n_,.1,.1,z-.2,z+3.4,(70,74,78));bx(M,'metal',q,d,n_,.9,.12,z+2.4,z+3.4,(24,84,170),True);k.P.solid.append(Point(q).buffer(.12))
        for s in(1,-1):
            o=n_*s*.075;e=d*s;[bx(M,'metal',q+o+e*a,d,n_,w,.02,z+h0,z+h1,(244,244,244),True) for a,w,h0,h1 in((-.17,.1,2.55,3.25),(0,.3,3.15,3.25),(0,.3,2.83,2.93),(.17,.1,2.88,3.2))]
        k.n['car park signs']=k.n.get('car park signs',0)+1
def posts(k):
    for i in range(16):
        q=np.array([500+(i%2)*.5,-583+i*1.05]);M=k.M(q);w=[z for p,z in k.P.g.waterlv if p.contains(Point(q))]
        if M is not None and w: bx(M,'wood',q,np.array([1.,0]),np.array([0,1.]),.3,.3,w[0]-.8,w[0]+.9+(i%3)*.12,(112,98,84))
def beds(k,R):
    from street import items
    from lm_parks import bed
    for e in items():
        if e['what']=='plant' and 'bed' in str(e.get('value')) and e.get('at') and 'Eventyr' not in e.get('street',''):
            q=np.array(e['at'],float)
            if inside(*q,4) and k.P.free(q,1.8) and not k.paths(Point(q).buffer(3.5),.4).intersects(Point(q).buffer(2.9)): bed(k,q,2.8,1.4,k.P.near_ang(q)[0],R)
def hanging(k):
    """white bell lamps on a wire over the street, from wall to wall"""
    from street import items
    done=[];P=k.P
    for e in items():
        if e['what']!='lamp' or 'hanging' not in str(e.get('value')): continue
        L=[LineString([e['from'],e['to']])] if e.get('from') else [LineString([np.array(e['at'])-.5,np.array(e['at'])+.5])]
        for l in L:
            m=max(1,round(l.length/26))
            for i in range(m):
                p=np.array(l.interpolate((i+.5)/m,normalized=True).coords[0]);w=min((w for w in k.wy if w['t'].get('name')==e['street']),key=lambda w:w['l'].distance(Point(p)),default=None)
                if w is None or w['l'].distance(Point(p))>12 or any(np.linalg.norm(p-q)<16 for q in done) or not inside(*p,4): continue
                s=w['l'].project(Point(p));p=np.array(w['l'].interpolate(s).coords[0])[:2];q=np.array(w['l'].interpolate(min(s+1,w['l'].length)).coords[0])[:2]-np.array(w['l'].interpolate(max(s-1,0)).coords[0])[:2];n=unit([-q[1],q[0]]);H=[]
                for sg in(1,-1):
                    r=LineString([p,p+n*sg*17]);c=[r.project(Point(c_)) for j in P.bt.query(r,predicate='intersects') for g_ in[P.B[j].intersection(r)] if not g_.is_empty for c_ in[g_.coords[0] if g_.geom_type=='LineString' else g_.centroid.coords[0]]];H.append(min(c) if c else None)
                M=k.M(p)
                if None in H or sum(H)<3.5 or sum(H)>26 or M is None: continue
                done.append(p);a,b=p+n*H[0],p-n*H[1];z=k.z(p)+6.1;lp=(a+b)/2
                beam(M,'metal',(*a,z+.5),(*lp,z+.1),.022,(40,42,44));beam(M,'metal',(*b,z+.5),(*lp,z+.1),.022,(40,42,44))
                N=12;A=np.linspace(0,2*math.pi,N+1);R_=[(.07,.12),(.10,-.12),(.2,-.24),(.34,-.5)]
                for (r0,h0),(r1,h1) in zip(R_,R_[1:]):
                    for x,y in zip(A,A[1:]): M.quad('plaster',(lp[0]+r1*math.cos(x),lp[1]+r1*math.sin(x),z+h1),(lp[0]+r1*math.cos(y),lp[1]+r1*math.sin(y),z+h1),(lp[0]+r0*math.cos(y),lp[1]+r0*math.sin(y),z+h0),(lp[0]+r0*math.cos(x),lp[1]+r0*math.sin(x),z+h0),(244,244,240))
                disc(M,'plaster',lp,.33,z-.47,(255,250,232),12,.02)
                P.I.setdefault('lamp',[]).append([round(float(lp[0]),2),round(z-6.1,2),round(-float(lp[1]),2),0,.01,1]);k.n['hanging lamps']=k.n.get('hanging lamps',0)+1
def pots(k,R):
    from street import items
    for e in items():
        if e['what']!='pot': continue
        a,b=e.get('from'),e.get('to');n=int(e.get('n') or (3 if a and b else 1));Q=[np.array(a)+(np.array(b)-np.array(a))*(i+.5)/n for i in range(n)] if a and b else [np.array(e['at'],float)] if e.get('at') else []
        for q in Q:
            if k.P.free(q,.4): k.P.put('pot',q,R.random()*6,1.5,R.randrange(4),solid=.35,sep=1.2)
def extra(P,near,far):
    k=Kit(P,near,far);R=random.Random(5)
    butterflies(k,R);lilies(k,R);island(k,R);paperboat(k);domes(k,R);puls(k,R);carparks(k);posts(k);beds(k,R);hanging(k);pots(k,R);print('seen in parks',k.n)
