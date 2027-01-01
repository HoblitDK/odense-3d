"""Leaf textures, drawn here (no pictures used): one twig with real leaf shapes per kind of tree, a hedge surface and grass tufts.
python tools/leaves.py  ->  web/tex/twig_*.webp, hedge.jpg, hedge_n.jpg, tuft.webp, twigs.json is not needed: sizes are in web/js/plants.js"""
import os,math,random,sys,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import gaussian_filter,distance_transform_edt
W=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/web/tex/';N=512;S=3
def serr(p,k,a):
    """saw-toothed edge"""
    o=[]
    for i in range(len(p)-1):
        (x0,y0),(x1,y1)=p[i],p[i+1];n=max(1,int(math.hypot(x1-x0,y1-y0)*k))
        for j in range(n):
            t=j/n;u=(j+.75)/n;nx,ny=y1-y0,x0-x1;l=math.hypot(nx,ny) or 1;o+=[(x0+(x1-x0)*t,y0+(y1-y0)*t),(x0+(x1-x0)*u+nx/l*a,y0+(y1-y0)*u+ny/l*a)]
    return o+[p[-1]]
def sym(h): return h+[(-x,y) for x,y in h[::-1]]
def curve(f,n=14): return [(f(i/n),i/n) for i in range(n+1)]
# right halves from the stalk (y=0) to the tip (y=1)
LIME=sym(serr([(0,.06),(.12,-.03),(.28,-.02),(.42,.12),(.47,.3),(.42,.5),(.28,.72),(.1,.88),(0,1.04)],14,.016))
BIRCH=sym(serr([(0,0),(.2,.06),(.38,.25),(.36,.38),(.2,.68),(.07,.88),(0,1)],12,.03))
BEECH=sym([(0,0),(.16,.07),(.3,.24),(.345,.3),(.335,.36),(.36,.44),(.33,.5),(.335,.58),(.28,.66),(.27,.74),(.16,.86),(.06,.96),(0,1)])
FRUIT=sym(serr([(0,0),(.14,.08),(.26,.3),(.29,.5),(.24,.72),(.1,.92),(0,1.02)],12,.014))
OAK=sym([(0,0),(.05,.08),(.15,.16),(.1,.24),(.24,.34),(.26,.4),(.15,.45),(.33,.56),(.36,.64),(.21,.68),(.32,.8),(.27,.88),(.15,.88),(.1,.98),(0,1)])
WILL=sym(curve(lambda t:.085*math.sin(math.pi*min(1,t**.75))**.8))
MAPLE=sym([(0,0),(.12,-.06),(.3,-.1),(.26,.02),(.44,.08),(.56,.18),(.43,.24),(.62,.5),(.47,.5),(.5,.62),(.36,.56),(.22,.5),(.27,.68),(.2,.72),(.16,.84),(.07,.86),(0,1.05)])
PLANE=sym([(0,.02),(.14,-.06),(.34,-.02),(.3,.1),(.5,.22),(.64,.42),(.46,.44),(.4,.52),(.26,.52),(.3,.68),(.17,.78),(0,1.02)])
CHL=sym(serr([(0,0),(.05,.2),(.13,.5),(.17,.7),(.12,.86),(0,1)],10,.01)) # one leaflet of the horse chestnut
PRIV=sym(curve(lambda t:.2*math.sin(math.pi*t**.85)**.75))
class Cv:
    def __init__(s,n=N,wrap=False): s.n=n;s.im=Image.new('RGBA',(n*S,n*S),(70,84,40,0));s.d=ImageDraw.Draw(s.im);s.hz=Image.new('F',(n*S,n*S),0.);s.hd=ImageDraw.Draw(s.hz);s.wrap=wrap;s.r=random.Random(7)
    def poly(s,P,c,h=None):
        for ox in((0,) if not s.wrap else(-1,0,1)):
            for oy in((0,) if not s.wrap else(-1,0,1)):
                Q=[((x+ox*s.n)*S,(y+oy*s.n)*S) for x,y in P]
                if max(q[0] for q in Q)<0 or min(q[0] for q in Q)>s.n*S or max(q[1] for q in Q)<0 or min(q[1] for q in Q)>s.n*S: continue
                s.d.polygon(Q,fill=c)
                if h is not None: s.hd.polygon(Q,fill=float(h))
    def line(s,a,b,w,c):
        for ox in((0,) if not s.wrap else(-1,0,1)):
            for oy in((0,) if not s.wrap else(-1,0,1)): s.d.line([((a[0]+ox*s.n)*S,(a[1]+oy*s.n)*S),((b[0]+ox*s.n)*S,(b[1]+oy*s.n)*S)],fill=c,width=max(1,round(w*S)))
    def leaf(s,shape,x,y,a,L,col,fore=1.,z=0,veins=6,sh=True):
        """leaf with its stalk at x,y, pointing along the angle a (0 is up), fore: foreshortened width"""
        r=s.r;c,t=math.cos(a),math.sin(a);f=lambda p:(x+(p[0]*fore*c+p[1]*t)*L,y+(p[0]*fore*t-p[1]*c)*L);k=r.uniform(.8,1.2);hue=r.gauss(0,.75)
        q=[max(0,min(255,v*k+hue*e)) for v,e in zip(col,(9,4,-3))]
        if r.random()<.02: q=[q[0]*1.32+8,q[1]*1.1,q[2]*.8] # a yellowing leaf
        P=[f(p) for p in shape];n=len(shape)//2
        if sh: s.poly([(u+1.3,v+2.2) for u,v in P],(int(col[0]*.25),int(col[1]*.27),int(col[2]*.3),255))
        I=lambda m:tuple(int(min(255,v*m)) for v in q)+(255,);lit=.16*math.cos(a-.8);s.poly(P,I(1+lit),z+lit);s.poly([f(p) for p in shape[:n+1]],I(1-lit-.05),z-lit)
        if L*S>40:
            v=tuple(int(min(255,w*1.22+10)) for w in q)+(255,);s.line(f((0,0)),f((0,.93)),max(.5,L*.014),v)
            for i in range(veins):
                u=.12+.72*i/veins
                for g in(-1,1): s.line(f((0,u)),f((g*.24*(1-u*.45),u+.16)),max(.34,L*.006),I(1.1))
    def save(s,name,q=82):
        a=np.asarray(s.im.resize((s.n,s.n),Image.LANCZOS)).astype(np.float32);al=np.asarray(s.im.getchannel('A').resize((s.n,s.n),Image.BOX)).astype(np.float32);pm=np.asarray(s.im).astype(np.float32);w=pm[...,3:]/255;b=lambda v:v.reshape(s.n,S,s.n,S,-1).mean((1,3))
        rgb=b(pm[...,:3]*w)/np.maximum(b(w),1e-4);i=distance_transform_edt(al<100,return_distances=False,return_indices=True);rgb=rgb[i[0],i[1]];far=gaussian_filter(rgb,(6,6,0));rgb=np.where(al[...,None]<8,far,rgb)
        Image.fromarray(np.dstack([rgb,al]).clip(0,255).astype(np.uint8),'RGBA').save(W+name+'.webp',quality=q,alpha_quality=80,exact=True,method=6);print(name,os.path.getsize(W+name+'.webp')//1000,'kB','cover',round(float((al>110).mean()),2))
def twig(name,shape,L,col,n1=7,spread=.95,step=.5,droop=0,opp=False,stalk=.25,fore=(.5,1),veins=6,kind=None,seed=3,len2=.5):
    c=Cv();r=c.r=random.Random(seed);P=L*N;items=[];wood=(86,70,50,255)
    def run(x,y,a,l,w,o):
        k=int(l/5);pts=[(x,y)];A=a
        for i in range(k): A+=r.gauss(0,.05)+(droop*.03*math.sin(math.pi-A) if droop else 0);x+=math.sin(A)*5;y-=math.cos(A)*5;pts.append((x,y))
        for p,q in zip(pts,pts[1:]): c.line(p,q,w,wood)
        st=max(4,P*step);n=int(l/st)
        for i in range(1,n+1):
            t=i/n;j=min(len(pts)-1,int(t*(len(pts)-1)));p=pts[j]
            for g in((-1,1) if opp else((-1)**i,)): items.append((r.random()+o*.5+t*.4,p,a+g*r.uniform(.55,1.25)+r.gauss(0,.15),r.uniform(.72,1.08)))
        items.append((1.9+o,pts[-1],a+r.gauss(0,.2),1.))
        return pts
    m=run(N/2,N-4,r.gauss(0,.05),N*.8,3.2,0)
    for i in range(n1):
        t=.1+.78*i/n1;p=m[int(t*(len(m)-1))];g=(-1)**i;l=N*len2*(1-.55*t)*r.uniform(.85,1.1);b=run(*p,g*r.uniform(.8,1.1)*spread,l,1.9,.4)
        for k in range(2):
            q=b[int((.3+.35*k)*(len(b)-1))];run(*q,g*spread*.9-((-1)**k)*.75,l*.42,1.2,.7)
    lo=P*1.05
    for z,p,a,k in sorted(items,key=lambda q:q[0]):
        e=(p[0]+math.sin(a)*P*stalk,p[1]-math.cos(a)*P*stalk);T=(e[0]+math.sin(a)*P*k,e[1]-math.cos(a)*P*k)
        if not(4<T[0]<N-4 and 4<T[1]<N-3 and 4<e[0]<N-4): continue
        d=.62+.2*min(z,2.2);cc=[v*d for v in col];c.line(p,e,.9,(96,104,52,255))
        if kind=='fan':
            for j in sorted(range(7),key=lambda j:-abs(j-3)): c.leaf(shape,*e,a+(j-3)*.52,P*k*(1-.1*abs(j-3)),cc,r.uniform(.8,1),z)
        else: c.leaf(shape,*e,a,P*k,cc,r.uniform(*fore),z,veins)
    c.save(name)
def needles(name,col,seed=5,ln=.034,sp=.95,n1=12):
    c=Cv();r=c.r=random.Random(seed)
    def run(x,y,a,l,w,d):
        k=int(l/1.9)
        for i in range(k):
            t=i/k;x+=math.sin(a)*1.9;y-=math.cos(a)*1.9;a+=r.gauss(0,.012)
            if i%3==0: c.line((x,y),(x+math.sin(a)*6,y-math.cos(a)*6),w*(1.2-t),(92,72,50,255))
            for g in(-1,1):
                L=ln*N*r.uniform(.7,1.1)*(1-.45*t**4);b=a+g*r.uniform(.5,1.05);q=r.uniform(.7,1.3)*d;e=(x+math.sin(b)*L,y-math.cos(b)*L)
                if 3<e[0]<N-3 and 3<e[1]<N-3: c.line((x,y),e,1.15,tuple(int(v*q) for v in col)+(255,))
    m=[];run(N/2,N-4,0,N*.9,3,.8)
    for i in range(n1):
        t=.06+.84*i/n1;g=(-1)**i;l=N*.5*(1-.8*t);y=N-4-t*N*.9;run(N/2,y,g*sp,l,2,.85+.2*r.random())
        for k in(0,1,2): f=.25+.25*k;run(N/2+math.sin(g*sp)*l*f,y-math.cos(sp)*l*f,g*sp+(-1)**k*.75,l*.4,1.3,1+.2*r.random())
    c.save(name)
def hedge():
    n=768;c=Cv(n,True);r=c.r=random.Random(4);c.im.paste((26,35,16,255),(0,0,n*S,n*S));K=5200
    for i in range(K): # from the dark inside to the lit outside
        t=i/K;d=.42+.78*t**1.2;col=(86*d,110*d,46*d);c.leaf(PRIV if i%5 else BEECH,r.uniform(0,n),r.uniform(0,n),r.uniform(0,6.28),r.uniform(21,31),col,r.uniform(.45,1),t*3,5,t>.3)
    a=c.im.convert('RGB').resize((n,n),Image.LANCZOS);a.save(W+'hedge.jpg',quality=80);h=np.asarray(c.hz.resize((n,n),Image.BOX)).astype(np.float32);h=gaussian_filter(h,.8,mode='wrap')
    gx=(np.roll(h,1,1)-np.roll(h,-1,1))*1.1;gy=(np.roll(h,-1,0)-np.roll(h,1,0))*1.1;q=np.dstack([gx,gy,np.ones_like(h)]);q/=np.linalg.norm(q,axis=2,keepdims=True);Image.fromarray(((q*.5+.5)*255).astype(np.uint8)).save(W+'hedge_n.jpg',quality=78);print('hedge',os.path.getsize(W+'hedge.jpg')//1000,os.path.getsize(W+'hedge_n.jpg')//1000)
def tuft():
    """four grass tufts side by side: mown lawn, long grass, with seed heads, with clover and small flowers"""
    n=512;c=Cv(n);r=c.r=random.Random(9)
    for k in range(4):
        cx=64+128*k;m=(90,70,46,60)[k]
        for i in range(m):
            x=cx+r.gauss(0,20 if k!=1 else 16);x=max(128*k+10,min(128*k+118,x));h=n*(r.uniform(.3,.8) if k!=1 else r.uniform(.4,.95));be=r.gauss(0,.16)+(x-cx)*.004;w=r.uniform(2.,3.8);d=.5+.6*i/m;g=r.random();col=[v*d for v in((104,124,50),(122,138,62),(134,132,74),(88,118,46))[int(g*4)]];P=[]
            for j in range(9): t=j/8;P.append((max(128*k+4,min(128*k+124,x+be*h*t*t*.6)),n-t*h,w*(1-t)**.7))
            for j in range(8): q=.62+.5*j/8;(x0,y0,w0),(x1,y1,w1)=P[j],P[j+1];c.poly([(x0-w0/2,y0),(x0+w0/2,y0),(x1+w1/2,y1),(x1-w1/2,y1)],tuple(int(min(255,v*q)) for v in col)+(255,))
            if k==2 and i%4==0:
                for j in range(9): a=P[-1];c.poly([(a[0]-2.5+j%2*2,a[1]+j*5),(a[0]+2.5+j%2*2,a[1]+j*5),(a[0]+j%2*2,a[1]+j*5-7)],(150,136,84,255))
        if k==3:
            for i in range(26): x=max(390,min(506,cx+r.gauss(0,26)));y=n-r.uniform(20,230);[c.poly([(x+math.cos(a+j*2.09)*9+math.cos(b)*7.5,y+math.sin(a+j*2.09)*7+math.sin(b)*6) for b in np.arange(0,6.28,.5)],(70+i,108+i,44,255)) for a in[r.random()*6] for j in range(3)]
            for i in range(5): x=cx+r.gauss(0,30);y=n-r.uniform(230,330);c.line((x,y),(x+r.gauss(0,5),n),1.4,(104,122,60,255));[c.poly([(x+math.cos(a)*9-1.5*math.sin(a),y+math.sin(a)*6),(x,y),(x+math.cos(a)*9+1.5*math.sin(a),y+math.sin(a)*6+2)],(226,224,214,255)) for a in np.arange(0,6.28,.45)];c.poly([(x+math.cos(a)*3,y+math.sin(a)*2.4) for a in np.arange(0,6.28,.7)],(206,164,40,255))
    c.save('tuft',84)
if __name__=='__main__':
    twig('twig_lime',LIME,.088,(98,126,50),8,.95,.62,droop=.3,fore=(.55,1));twig('twig_maple',MAPLE,.125,(86,116,48),6,.9,.72,opp=True,stalk=.5,fore=(.6,1));twig('twig_birch',BIRCH,.06,(112,136,58),9,.8,.72,droop=.9,stalk=.4,len2=.46)
    twig('twig_chest',CHL,.15,(80,108,42),5,.95,.9,opp=True,stalk=.55,kind='fan');twig('twig_beech',BEECH,.086,(88,112,42),9,1.,.5,stalk=.08);twig('twig_plane',PLANE,.15,(110,132,62),6,.9,.62,stalk=.4,fore=(.6,1))
    twig('twig_oak',OAK,.108,(84,104,42),7,.95,.46,stalk=.05);twig('twig_will',WILL,.115,(122,140,82),8,.55,.2,droop=.5,stalk=.03,fore=(.7,1),veins=0);twig('twig_fruit',FRUIT,.085,(98,124,52),8,.95,.6,stalk=.2)
    needles('twig_spruce',(56,82,48));hedge();tuft()
    A=[f for f in sorted(os.listdir(W)) if f.startswith('twig') or f.startswith('tuft')];o=Image.new('RGB',(512*4,512*3),(150,170,190))
    for i,f in enumerate(A+['hedge.jpg']): a=Image.open(W+f).convert('RGBA').resize((512,512));o.paste(a,(i%4*512,i//4*512),a)
    o.save(sys.argv[1] if len(sys.argv)>1 else W+'../../shots/twigs.jpg')
