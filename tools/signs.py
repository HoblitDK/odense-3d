"""Illuminated signs: python tools/signs.py [data_folder]  ->  web/signs.json
Reads the researched facts (signs.json, data/facts or work copy) and the finished tiles (walls and windows as they are on the map),
finds a free piece of wall for every sign, lowers or shrinks it where the map's wall is too low, and writes places and looks. web/js/signs.js draws them."""
import sys,os,json,gzip,math,re,struct,numpy as np
from meshio import read_glz
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA=os.path.abspath(sys.argv[1]) if len(sys.argv)>1 else os.path.join(ROOT,'web','data')
SRC=next(p for p in(os.path.join(ROOT,'data','facts','signs.json'),os.path.join(ROOT,'signs.json')) if os.path.exists(p))
WARM,WHITE,COOL=(1,.74,.42),(1,.93,.82),(.8,.93,1.15)
K='#17181a'
# what each sign looks like. k: L raised letters, N neon tubes, B light box, P box on brackets, R roof sign, S screen, T board on posts
# t text lines (a line can be [[text,colour],..]), f fonts, c letter colour, b box colour, bd plain board behind, e strength at night (0 = not lit), g colour of its light, hl only the light behind the letters
# at: other spots along the wall; x extra drawing; v letters one under the other; sp spread out; day: how dark the letters are by day; add: more signs beside it (du,dz from the first)
LOOK={
0:dict(k='R',t=['Coca-Cola'],f='pen',c='#fbf6ee',b='#a3202c',w=6.2,h=1.7,g=(1,.25,.2),x='panel'),
1:dict(k='P',t=['H.J.HANSEN'],v=1,f='sans',c='#d6efdb',b='#0e4327',lc=COOL,g=(.6,.85,1)),
2:dict(k='L',t=['H. J. HANSEN'],f='thin',sp=1,c='#cda94a',bd='#12382a',e=0),
3:dict(k='N',t=['Café Vivaldi'],f='script',c='#f6e7b4',lc=(1,.42,.07)),
4:dict(k='N',t=['Café    Vivaldi'],f='script',c='#f6e7b4',lc=(1,.42,.07),at=(.84,)),
5:dict(k='N',t=['Café    Vivaldi'],f='script',c='#f6e7b4',lc=(1,.42,.07),at=(.64,),fl=1),
6:dict(k='L',t=['WINDSOR'],f='deco',c='#c9a24a',e=0),
7:dict(k='B',t=['HOTEL WINDSOR'],f='serif',c='#f8f1e4',b='#a3222a'),
8:dict(k='B',t=['MILLING HOTELS'],f='serif',c='#f8f1e4',b='#a3222a'),
9:dict(k='L',t=['FIRST HOTEL GRAND'],f='sans',c='#f5f5f0'),
10:dict(k='L',t=['GRAND HOTEL'],f='sans',c='#f5f5f0'),
11:dict(k='L',t=['GRAND-HOTEL'],f='sans',c='#e9c46a',x2='canopy',e=.5),
12:dict(k='L',t=['ODENSE PLAZA HOTEL'],f='serif',c='#ecd9a0',bd='#18181a'),
14:dict(ru=5.,w=.55,k='B',t=['SVØMMEHALLEN'],v=1,f='sans',c='#eaf5ff',b='#1d4d98',lc=COOL,g=(.4,.65,1)),
15:dict(k='L',t=['ALBANI BRYGGERIERNE'],f='serif',c='#c3c8cb',x='ring',e=.25,hl=1,g=WHITE),
16:dict(k='L',t=['ANARKIST','BEER AND FOOD LAB'],f='rough',c='#e9e6dd',e=0,d=.012,hs=(.68,.22)),
17:dict(k='L',t=['ODEON'],f='thin',sp=1,c='#f2f3f2',day=.34,d=.16),
18:dict(w=25.5,h=.95,k='L',t=['ODENSE BANEGÅRD CENTER'],f='sans',sp=1,c='#ffe6c0',day=.04,d=.12),
19:dict(k='L',t=[],x='bear',c='#f3f4f2',e=.8),
20:dict(k='L',t=[[['M ','#ffc72c'],["McDonald's",'#f6f6f2']]],f='round',c='#f6f6f2',bd=K),
21:dict(k='L',t=['DANHOSTEL','ODENSE CITY'],f='serif',x='tri',c='#f6f6f2'),
22:dict(w=1.1,k='L',t=['HOTEL'],v=1,f='sans',c='#f6f6f2'),
23:dict(ru=4.,k='L',t=['HOTEL'],f='sans',x='shield',c='#f6f6f2'),
24:dict(glass=1,lo=3.4,k='S',t=[],x='news',c='#ffffff',e=.9,g=(.35,.5,1)),
25:dict(k='L',t=['Comwell','CASINO ODENSE'],f='round',c='#f6f6f2',hs=(.66,.24)),
26:dict(k='P',t=['HOTEL'],v=1,f='serif',c='#f6f3ea',b=K),
27:dict(ru=6.,k='L',t=['CITY HOTEL'],v=1,f='sans',c='#3a2c26',e=0,hl=1,g=WARM),
28:dict(k='L',t=['CITY','HOTEL'],f='sans',c='#3a2c26',e=0,hl=1,g=WARM),
29:dict(k='N',t=['Boogie Dance Café'],f='script',c='#f4f4f6',bd='#7f8385',lc=(1,.86,.95),g=(1,.7,.85),fl=1),
30:dict(k='L',t=["RYAN'S"],f='serif',c='#e0b04a',bd=K,e=.55,lamps=1,bw=9.6,add=[dict(t=['WHISKEY BAR'],w=2.1,h=.3,du=-3.5,dz=.15,f='serif',c='#e0b04a',e=.5),dict(t=['CRAFT BEERS'],w=2.1,h=.3,du=3.6,dz=.15,f='serif',c='#e0b04a',e=.5)]),
31:dict(k='B',t=['CASINO ROYSTER'],f='sans',c='#f7f7f2',b='#5a6a63'),
32:dict(k='L',t=['Café biografen'],f='round',x='fly',c='#ffd37a',day=.5,g=WARM),
33:dict(k='P',t=['Dexter'],f='script',c='#f3eff8',b='#6f6787'),
34:dict(k='L',t=['ONLY'],f='black',c='#f8f8f6',d=.16,add=[dict(k='P',t=['ONLY'],w=.6,h=.45,du=-1.5,dz=1,f='black',c='#f8f8f6',b=K)]),
35:dict(k='L',t=['CHANGE'],f='sans',c=K,e=0,hl=1,g=WHITE),
36:dict(k='L',t=['Bog & idé'],f='serif',x='sq',c=K,bd='#f1f0ec',e=0,hl=1,g=WHITE),
37:dict(k='L',t=['name it'],f='round',c='#ff6a35',bd='#3a3c3f'),
38:dict(k='L',t=['RITUALS...'],f='thin',sp=1,c='#8f6b42',bd='#efece4',e=0,hl=1,g=WARM),
39:dict(k='L',t=['Hunkemöller'],f='sans',x='bow',c='#f6f6f2',bd=K),
40:dict(k='L',t=['SKECHERS'],f='black',c='#f6f6f2',bd=K),
41:dict(k='L',t=['foot:loose'],f='round',c='#f6f6f2',bd='#2a2b2e'),
42:dict(k='B',t=['matas'],f='serif',c='#f8f8f8',b='#1c4f9c',at=(.16,.22,.38)),
43:dict(k='L',t=['PINOC'],f='sans',c='#efe6d4'),
44:dict(k='L',t=['IMERCO'],f='sans',c='#f6f6f2'),
45:dict(k='L',t=['apotek'],f='round',sp=1,c='#eec04a',bd='#85898b'),
46:dict(k='P',t=['apotek'],f='round',c='#eec04a',b='#4b4f52'),
47:dict(k='P',t=['CeriX'],f='sans',c='#f6f6f2',b=K),
48:dict(k='L',t=[[['M ','#ffc72c'],["McDonald's",'#f6f6f2']]],f='round',c='#f6f6f2',bd='#2a2b2c',add=[dict(k='P',t=['M'],w=.8,h=.8,du=3.2,dz=.3,f='round',c='#ffc72c',b='#232425')]),
50:dict(k='L',t=['TRYDE ANDRÉS'],f='sans',c=K,bd='#f0efea',e=0,hl=1,g=WHITE),
51:dict(k='L',t=['Zizzi'],f='round',c='#e9eaea'),
52:dict(k='L',t=['3Butikken'],f='serif',c='#f6f6f2',bd=K),
53:dict(k='B',t=['rieker'],f='sans',x='dot',c='#fbf7f2',b='#b3202a'),
54:dict(k='L',t=[[['Mobil','#f08a1e'],['Syn','#4f9a3a']]],f='round',c='#f08a1e',bd='#f3f2ee'),
55:dict(k='B',t=['Restaurant','HAMA SUSHI'],f='serif',f1='slant',c='#f7f7f7',b='#1f4b97',hs=(.28,.5)),
56:dict(k='L',t=['GreenMind'],f='round',c='#f6f6f2',bd='#86625a'),
57:dict(k='B',t=[],x='slik',c='#2a2420',b='#efe3c4'),
58:dict(k='L',t=['apotek'],f='round',c='#eec04a'),
60:dict(glass=1,ru=3.,k='L',t=["Bone's"],f='pen',c='#d2222e',add=[dict(t=[],x='emblem',w=1.5,h=1.5,du=2.1,dz=-.3,c='#b81f2a',e=.8)]),
61:dict(k='L',t=['bahne'],f='round',c='#dfe3e6'),
62:dict(k='L',t=['bahne'],f='round',c='#dfe3e6'),
63:dict(k='B',t=["NELLE'S"],f='serif',c='#f6f6f2',b=K,rd=1),
64:dict(k='B',t=['Dania'],f='pen',c='#e3b64e',b=K,add=[dict(k='B',t=['ODENSE','PILSNER'],w=.8,h=.55,du=-1.9,dz=.1,f='serif',c='#f2e6bc',b='#1c5a34',rd=1)]),
65:dict(k='L',t=['Blikkenslager'],f='black',c='#f6f6f2',bd='#473225'),
66:dict(k='B',t=['FOLKEKIRKENS','NØDHJÆLP'],f='sans',x='fish',c='#26282b',b='#f1f0eb'),
67:dict(k='B',t=['BILLARDEN'],f='sans',x='beer',c='#f4f6f2',b='#15181a'),
68:dict(k='T',t=['føtex'],f='round',c='#f8f8f8',b='#16264f',r=1),
69:dict(k='B',t=['føtex'],f='round',c='#f8f8f8',b='#16264f',r=1),
70:dict(k='L',t=['AO'],f='round',c='#e0222b',d=.18,add=[dict(t=['HÅNDVÆRKERBUTIK'],w=3.4,h=.3,du=0,dz=-.75,f='sans',c='#f6f6f2',bd=K),dict(t=[],x='clock',w=1.2,h=1.2,du=0,dz=2.7,c='#f8f8f4',e=.8)]),
71:dict(ru=4.,k='L',t=['FOA'],f='black',c='#d9222c'),
72:dict(k='B',t=['365','discount'],f='round',c='#f8f8f6',b='#1f8a3c',hs=(.5,.24),post=1),
73:dict(k='L',t=['FARAOS CIGARER'],f='rough',x='target',c='#20305e',d=.02,e=.3,lc=WARM,g=WARM,lamps=1,at=(.6,.7,.9),add=[dict(k='P',t=['FARAOS','CIGARER'],w=.8,h=.6,du=2,dz=.6,f='rough',c='#20305e',b='#e8bf2a')]),
74:dict(k='L',t=['Q-PARK ODENSE CITY'],f='sans',c='#f6f6f2',bd=K),
75:dict(ru=5.,k='L',t=[[['nature ','#57b947'],['energy','#f6f6f2']],'Park'],f='round',c='#f6f6f2',bd='#1e2b27',hs=(.5,.36))}
SKIP={13:'gone: cinema closed',49:'gone: shop chain closed',59:'look unknown',**dict.fromkeys([34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 47, 48, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 61],'its shop front is built by hand, or the shop has moved (tools/fronts.py)')}
# walls worked out here for signs whose wall was not settled
OWN={18:dict(along=.618,height_m=13.55),19:dict(wall=[[813.,514.8],[817.2,504.]],out=[-.93,-.37],along=.87,height_m=9.9),20:dict(along=.225,height_m=3.35),27:dict(wall=[[1301.2,285.],[1316.,292.2]],out=[.437,-.9],along=.35,height_m=5),14:dict(wall=[[928.5,-290.6],[928.9,-272.7]],out=[1,-.02],along=.12,height_m=3.2),75:dict(wall=[[-1570.9,60.2],[-1522.3,6.4]],out=[-.74,-.67],along=.12,height_m=9),22:dict(wall=[[969.7,508.3],[974.8,508.7]],out=[.06,-1],along=.5,height_m=3.5)}
# ---------- the map as it is ----------
W=json.loads(gzip.open(DATA+'/world.glz').read());X0,X1,N0,N1=W['extent'];TILE=W['tile']
_hw=int((X1-X0)//2+1);_H=np.cumsum(np.frombuffer(gzip.open(DATA+'/height.glz').read(),'<i2').reshape(-1,_hw),axis=1,dtype='<i2')/100
def ht(x,n):
    u=min(max((x-X0)/2,0),_H.shape[1]-1.001);v=min(max((n-N0)/2,0),_H.shape[0]-1.001);i,j=int(u),int(v);a,b=u-i,v-j
    return float((_H[j,i]*(1-a)+_H[j,i+1]*a)*(1-b)+(_H[j+1,i]*(1-a)+_H[j+1,i+1]*a)*b)
_c={}
def tile(k):
    """triangles (x,n,h) and windows of one tile"""
    if k in _c: return _c[k]
    p=f'{DATA}/tiles/{k[0]}_{k[1]}.glz'
    if not os.path.exists(p): _c[k]=(np.zeros((0,3,3)),np.zeros((0,12)));return _c[k]
    d=read_glz(p);n=struct.unpack('<I',d[12:16])[0];g=json.loads(d[20:20+n]);o=28+n;tot=struct.unpack('<I',d[8:12])[0];T=[]
    for nd in g['nodes']:
        if nd['name'].split('_')[0] not in('hero','base'): continue
        for pr in g['meshes'][nd['mesh']]['primitives']:
            A=g['accessors'][pr['attributes']['POSITION']];I=g['accessors'][pr['indices']];va,vi=g['bufferViews'][A['bufferView']],g['bufferViews'][I['bufferView']]
            P=np.frombuffer(d,'<i2',A['count']*4,o+va['byteOffset']).reshape(-1,4)[:,:3]/32767*nd['scale'][0]+nd['translation'];F=np.frombuffer(d,'<u2' if I['componentType']==5123 else '<u4',I['count'],o+vi['byteOffset']).reshape(-1,3);T.append(np.c_[P[:,0],-P[:,2],P[:,1]][F])
    w=np.frombuffer(d[tot:],'<f4').reshape(-1,12);_c[k]=(np.concatenate(T) if T else np.zeros((0,3,3)),w);return _c[k]
def around(x,n,r):
    ks={(int((x+a-X0)//TILE),int((n+b-N0)//TILE)) for a in(-r-60,0,r+60) for b in(-r-60,0,r+60)};T=[];V=[]
    for k in ks:
        t,w=tile(k)
        if len(t): p=t[:,:,:2]-(x,n);q=((p.min(1)<r)&(p.max(1)>-r)).all(1);T.append(t[q])
        if len(w): V.append(w[np.hypot(w[:,0]-x,-w[:,2]-n)<r])
    return (np.concatenate(T) if T else np.zeros((0,3,3))),(np.concatenate(V) if V else np.zeros((0,12)))
S=.1;PAD=4.;HI=34.
class Wall:
    """how far the wall stands out at every 10 cm, and where its windows are"""
    def __init__(s,a,b,n):
        a,b,n=(np.array(v,float) for v in(a,b,n));s.L=float(np.linalg.norm(b-a));s.a=a;s.d=(b-a)/s.L;n=n-s.d*(n@s.d);s.n=n/np.linalg.norm(n);m=(a+b)/2;s.g=min(ht(*(a+s.n*.8)),ht(*(b+s.n*.8)),ht(*(m+s.n*.8)));T,V=around(*m,s.L/2+PAD+2)
        s.T=T;nu,nv=int((s.L+2*PAD)/S),int(HI/S);s.D=np.full((nv,nu),-9.);s.Wn=np.zeros((nv,nu),bool)
        q=T[:,:,:2]-a;U=(q@s.d+PAD)/S;O=q@s.n;Z=(T[:,:,2]-s.g)/S
        ok=(O.max(1)>-1.6)&(O.min(1)<1.5)&(U.max(1)>0)&(U.min(1)<nu)&(Z.max(1)>0)&(Z.min(1)<nv)
        for u,o,z in zip(U[ok],O[ok],Z[ok]):
            i0,i1=max(0,math.ceil(u.min()-.5)),min(nu-1,math.floor(u.max()-.5));j0,j1=max(0,math.ceil(z.min()-.5)),min(nv-1,math.floor(z.max()-.5))
            ar=(u[1]-u[0])*(z[2]-z[0])-(u[2]-u[0])*(z[1]-z[0])
            if min(u.max()-u.min(),z.max()-z.min())<1.5: # thin arms and posts fall between the points: mark their edges
                for e0,e1 in((0,1),(1,2),(2,0)):
                    t=np.linspace(0,1,2+int(2*max(abs(u[e1]-u[e0]),abs(z[e1]-z[e0]))));e=o[e0]+t*(o[e1]-o[e0]);a_=(u[e0]+t*(u[e1]-u[e0])).astype(int);b_=(z[e0]+t*(z[e1]-z[e0])).astype(int);q_=(a_>=0)&(b_>=0)&(a_<nu)&(b_<nv)&(e>-1.6)&(e<1.5);np.maximum.at(s.D,(b_[q_],a_[q_]),e[q_])
            if abs(ar)<1e-6 or i1<i0 or j1<j0: continue
            X,Y=np.meshgrid(np.arange(i0,i1+1)+.5,np.arange(j0,j1+1)+.5);b1=((X-u[0])*(z[2]-z[0])-(u[2]-u[0])*(Y-z[0]))/ar;b2=((u[1]-u[0])*(Y-z[0])-(X-u[0])*(z[1]-z[0]))/ar
            d=o[0]+b1*(o[1]-o[0])+b2*(o[2]-o[0]);d=np.where((b1>=-1e-3)&(b2>=-1e-3)&(b1+b2<=1.001)&(d>-1.6)&(d<1.5),d,-9);D=s.D[j0:j1+1,i0:i1+1];np.maximum(D,d,out=D)
        for w in V:
            p=np.array([w[0],-w[2]])-a
            if w[3]*s.n[0]-w[4]*s.n[1]<.8 or abs(p@s.n)>1.5: continue
            u=p@s.d+PAD;s.Wn[max(0,int((w[1]-s.g)/S)):int((w[1]-s.g+w[6])/S)+1,max(0,int((u-w[5]/2)/S)):int((u+w[5]/2)/S)+1]=True
    def hidden(s,u,z,w,h):
        """share of the sign that stands behind something within 5 m, such as a lower house in front"""
        P=np.array([[*(s.a+s.d*(u+w*q)+s.n*1.6),s.g+z+h*t] for q in(-.4,0,.4) for t in(.1,.5,.9)]);T=s.T;e1,e2=T[:,1]-T[:,0],T[:,2]-T[:,0];D=np.array([*s.n,0.]);pv=np.cross(D,e2);dt=(e1*pv).sum(1);ok=np.abs(dt)>1e-6;n=0
        for p in P:
            tv=p-T[:,0];a=(tv*pv).sum(1)/np.where(ok,dt,1);qv=np.cross(tv,e1);b=(qv@D)/np.where(ok,dt,1);t=(e2*qv).sum(1)/np.where(ok,dt,1);n+=bool((ok&(a>0)&(b>0)&(a+b<1)&(t>0)&(t<5)).any())
        return n/len(P)
    def rect(s,u,z,w,h):
        i,j=int(round((u-w/2+PAD)/S)),int(round(z/S));i1,j1=i+max(1,int(round(w/S))),j+max(1,int(round(h/S)))
        return None if i<0 or j<0 or i1>s.D.shape[1] or j1>s.D.shape[0] else (s.D[j:j1,i:i1],s.Wn[j:j1,i:i1])
    def top(s,u):
        """top of the wall here, above ground"""
        i=int((u+PAD)/S);c=s.D[:,max(0,min(i,s.D.shape[1]-1))]>-.8;return float((np.nonzero(c)[0].max()+1)*S) if c.any() else 0.
    def fit(s,u,z,w,h,ru=2.,lo=2.6,taken=(),strip=None,flat=True,glass=False):
        """best free place near (u,z) for a w x h sign; shrinks when nothing fits. gives u,z,scale,front,mid"""
        for k,kh in((1,1),(1,.8),(.9,.9),(1,.65),(.85,.85),(.9,.65),(.8,.65),(.75,.75),(.7,.6),(.65,.65),(.6,.5),(.55,.55),(.5,.5),(.42,.42),(.35,.35)) if flat else [(q,q) for q in(1,.9,.8,.7,.6,.5,.42,.35)]:
            W_,H_=w*k,h*kh;best=None;sw=strip or W_
            for dz in np.arange(lo,z+1.01,.1):
                for du in np.arange(-ru,ru+.01,.2):
                    uu=u+du
                    if uu-sw/2<-.05 or uu+sw/2>s.L+.05 and sw<s.L: continue
                    if any(abs(uu-t[0])<(W_+t[2])/2+.15 and dz<t[1]+t[3]+.1 and t[1]<dz+H_+.1 for t in taken): continue
                    r=s.rect(uu,dz,sw,H_)
                    if r is None: continue
                    D,V=r;ok=(D>-.7)|(V if glass else False)
                    if ok.mean()<.97: continue
                    k_=D>-.7;f=float(D[k_].max()) if k_.any() else 0.;m=float(np.median(D[k_])) if k_.any() else 0.;q=s.rect(uu,dz+H_,sw,.15);edge=0 if q is not None and (q[0]>-.7).mean()>.8 else .3
                    c=(0 if glass else V.mean()*3)+min(f-m,1)*4+abs(dz-z)*(.35 if dz<z else 1.5 if z<4.6 else .6)+abs(du)*.25+edge
                    if best is None or c<best[0]: best=(c,float(uu),float(dz),k,kh,f,m)
            if best and (best[0]<2. or k<.52 and best[5]-best[6]<.6): return best[1:]
        return None
def roof(T,x,n):
    if len(T)==0: return None
    """height of whatever is highest at a spot"""
    a,b,c=T[:,0],T[:,1],T[:,2];ar=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1]);ar=np.where(np.abs(ar)<1e-4,np.nan,ar)
    p=((x-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(n-a[:,1]))/ar;q=((b[:,0]-a[:,0])*(n-a[:,1])-(x-a[:,0])*(b[:,1]-a[:,1]))/ar;k=(p>=-1e-3)&(q>=-1e-3)&(p+q<=1.001)
    return float((a[:,2]+p*(b[:,2]-a[:,2])+q*(c[:,2]-a[:,2]))[k].max()) if k.any() else None
R3=lambda v:[round(float(q),3) for q in v]
def main():
    F=json.load(open(SRC,encoding='utf8'));out=[];walls={};taken={};notes=[]
    for i,s in enumerate(F):
        if i in SKIP: notes.append((i,'SKIP',SKIP[i]));continue
        L_=dict(LOOK[i]);p={**s['place'],**OWN.get(i,{})}
        if not p.get('wall'): notes.append((i,'SKIP','no wall'));continue
        key=json.dumps(p['wall']);wl=walls.get(key) or walls.setdefault(key,Wall(*p['wall'],p['out']));tk=taken.setdefault(key,[])
        k0=L_.pop('k');at=L_.pop('at',());add=L_.pop('add',[]);post=L_.pop('post',0);glass=L_.pop('glass',0);ru=L_.pop('ru',2.);lo=L_.pop('lo',0);w0=L_.pop('w',s['width_m']);h0=L_.pop('h',s['height_m']);z0=p['height_m'];nm=re.sub(r'[^a-zæøåö0-9]','',((s['name'] if i in(36,57) else ''.join(c if isinstance(c,str) else ''.join(q[0] for q in c) for c in L_['t']))).lower().replace('é','e'))
        def emit(k,look,u,z,w,h,f,m,n=wl.n,extra=None,**kw):
            r={'i':i,'k':k,**look,'p':R3([*(wl.a+wl.d*u+wl.n*f),wl.g+z]),'n':R3(n),'w':round(w,2),'h':round(h,2)}
            if f-m>.02: r['q']=round(f-m,2)
            r.update(kw);out.append(r);return r
        if k0=='R': # stands on the roof: behind the eave, on the ridge or flat part
            u0=p['along']*wl.L;best=None
            for o,u in((o_,u0+d_) for o_ in np.arange(-.9,-3,-.3) for d_ in np.arange(-2.4,2.5,.3)):
                hs=[roof(wl.T,*(wl.a+wl.d*(u-w0/2+w0*q/7)+wl.n*(o+e))) for e in(-.1,-1.2) for q in range(8)]
                if None in hs: continue
                c=-max(hs)+(max(hs)-min(hs))+abs(o)*.05+abs(u-u0)*.1
                if best is None or c<best[0]: best=(c,o,hs,u)
            c,o,hs,u=best;b0=max(hs);emit('R',L_,u,b0-wl.g,w0,h0,o,o,fh=1.,lg=[round(h_-b0-.1,2) for h_ in hs]);notes.append((i,'roof',f'{b0-wl.g:.1f} m up, {-o:.1f} m behind the front, legs {min(hs)-b0:.1f}'));continue
        if k0=='T':
            u=p['along']*wl.L;q=wl.a+wl.d*u+wl.n*2.2;emit('T',L_,u,ht(*q)-wl.g,w0,h0,2.2,2.2,fh=z0);notes.append((i,'posts',''));continue
        al=[p.get('along') if p.get('along') is not None else .5,*at]
        for j,a in enumerate(al):
            pr=k0=='P';pad=.24 if L_.get('bd') else 0
            r=wl.fit(a*wl.L,z0,w0+pad,h0+pad,ru=1.2 if j or at else ru,flat=bool(L_['t']) and not L_.get('v') and not pr,glass=glass,taken=tk,strip=.3 if pr else None,lo=lo or min(2.7 if pr else 2.5,z0))
            if r is None: notes.append((i,'NO ROOM',f'top {wl.top(a*wl.L):.1f} want {z0}+{h0}'));continue
            u,z,k,kh,f,m=r;w,h=w0*k,h0*kh;z+=pad*kh/2;tk.append((u,z,w,h));kw={}
            if pr: kw['d']=.16
            if post and not j: kw['post']=1
            e=emit(k0,L_,u,z,w,h,f,m,**kw)
            if j==0: e['o']=nm
            d=[]
            if min(k,kh)<1: d.append(f'size {k:.0%} x {kh:.0%}')
            if abs(z-z0)>.15: d.append(f'height {z0}->{z:.1f} (wall top {wl.top(u):.1f})')
            if abs(u-a*wl.L)>.5: d.append(f'moved {u-a*wl.L:+.1f} along')
            if f-m>.15: d.append(f'stands {f-m:.2f} off')
            rr=wl.rect(u,z,.3 if pr else w,h);wi=rr[1].mean() if rr else 0
            if wi>.1: d.append(f'over windows {wi:.0%}')
            hi=wl.hidden(u,z,w,h)
            if hi>.3: d.append(f'HIDDEN {hi:.0%}')
            notes.append((i,k0,'; '.join(d)))
            if j==0:
                for A in add:
                    A=dict(A);k2=A.pop('k','L');aw,ah,du,dz=(A.pop(q)*k for q in('w','h','du','dz'));r=None
                    for d2,z2 in((a_,b_) for b_ in(0,.4,.8,-.4,-.8) for a_ in(0,.4,-.4,.8,-.8,1.2,-1.2,1.6,-1.6,-2*du)):
                        U_,Z_=u+du+d2,z+dz+z2;q=wl.rect(U_,max(0,Z_),.3 if k2=='P' else aw,ah)
                        if q is None or Z_<2.4 or U_-aw/2<-.05 and k2!='P' or U_+aw/2>wl.L+.05 and k2!='P' or not 0<U_<wl.L or not glass and ((q[0]>-.7).mean()<.97 or q[1].mean()>.06) or i!=30 and q[0].max()-np.median(q[0])>.25 or i!=30 and any(abs(U_-t[0])<(aw+t[2])/2+.05 and Z_<t[1]+t[3]+.05 and t[1]<Z_+ah+.05 for t in tk): continue
                        r=q;du+=d2;dz+=z2;break
                    if r is None: notes.append((i,'+','no room for '+str(A.get('t') or A.get('x'))));continue
                    f2=max(float(r[0].max()),f if glass else -9);f2=f if k2!='P' and i==30 else f2;emit(k2,A,u+du,z+dz,aw,ah,f2,m,**({'d':.14} if k2=='P' else {}));tk.append((u+du,z+dz,aw,ah))
    js=json.dumps(out,ensure_ascii=False,separators=(',',':')).replace('.0,',',').replace('.0]',']');open(os.path.join(ROOT,'web','signs.json'),'w',encoding='utf8').write(js)
    for n in notes: print(*n[:2],F[n[0]]['name'],'|',n[2])
    print(len({r['i'] for r in out}),'signs,',len(out),'pieces,',len(js.encode()),'bytes')
if __name__=='__main__': main()
