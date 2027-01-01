"""Makes the web textures from CC0 sources (ambientCG, Poly Haven) plus a few drawn ones."""
import io,os,zipfile,numpy as np
from PIL import Image,ImageFilter
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));RAW=ROOT+'/data/raw/tex/';OUT=ROOT+'/web/tex/'
rs=np.random.default_rng(3)
def get(a,k,n):
    z=zipfile.ZipFile(RAW+a+'.zip');f=[x for x in z.namelist() if k in x];return np.asarray(Image.open(io.BytesIO(z.read(f[0]))).convert('RGB').resize((n,n),Image.LANCZOS),np.float32)/255
def save(a,name,q=86): Image.fromarray((np.clip(a,0,1)*255).round().astype('uint8')).save(OUT+name+'.jpg',quality=q)
def neutral(c,keep=.35,mean=.82):
    """remove the overall colour so a vertex tint can set it"""
    l=c.mean(2,keepdims=True);m=c.reshape(-1,3).mean(0);r=c/m*keep+l/l.mean()*(1-keep);return np.clip(r*mean,0,1)
def nrm(h,s):
    gx=np.roll(h,-1,1)-np.roll(h,1,1);gy=np.roll(h,-1,0)-np.roll(h,1,0);n=np.dstack([-gx*s,gy*s,np.ones_like(h)]);n/=np.linalg.norm(n,axis=2,keepdims=True);return n*.5+.5
def noise(n,f,seed=0):
    r=np.random.default_rng(seed);o=np.zeros((n,n));a=1
    while f<=n//2:
        g=r.random((f,f));g=np.pad(g,(0,1),mode='wrap');im=Image.fromarray((g*255).astype('uint8')).resize((n+n//f,n+n//f),Image.BICUBIC);o+=a*np.asarray(im,np.float64)[:n,:n]/255;a*=.55;f*=2
    o-=o.min();return o/o.max()
def pair(name,src,n=1024,keep=.35,mean=.82,raw=False):
    c=get(src,'Color',n);save(c if raw else neutral(c,keep,mean),name);save(get(src,'NormalGL',n),name+'_n',88)
pair('brick','Bricks059',keep=.12,mean=.92);pair('plaster','Plaster001',512,.5,.95);pair('asphalt','Asphalt031',keep=.3,mean=.40);pair('cobble','PavingStones070',raw=True);pair('setts','PavingStones046',raw=True)
pair('grass','Grass004',raw=True);pair('gravel','Gravel022',raw=True);pair('concrete','Concrete034',512,.5,.9);pair('wood','Wood051',512,.2,.8);pair('bark','Bark012',512,.6,.45)
# pantiles (vingetegl): 0.2 m wide waves, 0.33 m courses; texture covers 1.6 x 1.98 m
n=1024;y,x=np.mgrid[0:n,0:n]/n;cx,cy=8,6;u=(x*cx)%1;v=(y*cy)%1;wave=np.where(u<.68,np.sin(u/.68*np.pi)*-.5,np.sin((u-.68)/.32*np.pi)*.9);h=wave*.5+(1-v)*-.35
idx=(np.floor(x*cx)+np.floor(y*cy)*31).astype(int)%199;t=rs.uniform(.84,1.08,199)[idx];lap=np.clip((v-.0)/.07,0,1);c=t*(.72+.22*(wave*.6+.4))*(.55+.45*lap)*(.9+.16*noise(n,8));save(np.dstack([c*1.0,c*.97,c*.95]),'tile');save(nrm(h,26),'tile_n')
# slate / fibre-cement sheets
u=(x*5+((np.floor(y*7)%2)*.5))%1;v=(y*7)%1;e=np.minimum(np.minimum(u,1-u)*6,v*8);idx=(np.floor(x*5+((np.floor(y*7)%2)*.5))%5+np.floor(y*7)*13).astype(int)%97
c=rs.uniform(.78,.95,97)[idx]*(.6+.4*np.clip(e*3,0,1))*(.88+.2*noise(n,16,2));save(np.dstack([c]*3),'slate');save(nrm(np.clip(e*3,0,1)*.4+(1-v)*.5,14),'slate_n')
# Danish pavement: concrete slabs 0.625 x 0.8 with rows of small granite setts; 2.5 x 3.2 m
n=1024;y,x=np.mgrid[0:n,0:n]/n;row=np.floor(y*4);u=(x*4+(row%2)*.5)%1;v=(y*4)%1;e=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v));idx=(np.floor(x*4+(row%2)*.5)%4+row*7).astype(int)%61
sp=noise(n,256,5);c=rs.uniform(.90,1.04,61)[idx]*(.60+.05*(sp-.5)+.08*noise(n,4,6));j=np.clip(e/.012,0,1);c=c*(.45+.55*j);save(np.dstack([c*1.0,c*.985,c*.955]),'slab');save(nrm(np.clip(e/.02,0,1)*.6+.06*sp,10),'slab_n')
# hedge / foliage
n=512
def leaves(n,cnt,size,base,var,bg=None,seed=1,shape=.5):
    from PIL import ImageDraw
    r=np.random.default_rng(seed);im=Image.new('RGBA',(n*2,n*2),bg or (0,0,0,0));d=ImageDraw.Draw(im)
    for k in range(cnt):
        a=r.random()*6.28
        if bg: px,py=r.random(2)*n*2
        else:
            q=r.random()**.55*n*.93;b=r.random()*6.28;px,py=n+math_c(b)*q,n+math_s(b)*q
        s=size*r.uniform(.6,1.3)*2;l=.45+.75*(k/cnt)*r.uniform(.75,1.1);col=tuple(int(np.clip(v*l+r.normal()*var,0,255)) for v in base)+(255,)
        pts=[]
        for t in np.linspace(0,2*np.pi,9)[:-1]:
            X,Y=np.cos(t)*s,np.sin(t)*s*shape*(1-.25*np.cos(t));pts.append((px+X*math_c(a)-Y*math_s(a),py+X*math_s(a)+Y*math_c(a)))
        for ox in((0,) if not bg else(-2*n,0,2*n)):
            for oy in((0,) if not bg else(-2*n,0,2*n)): d.polygon([(p+ox,w+oy) for p,w in pts],fill=col)
    return im.resize((n,n),Image.LANCZOS)
from math import cos as math_c,sin as math_s
hd=leaves(512,9000,9,(74,104,44),8,(22,34,14,255),2);hd.convert('RGB').save(OUT+'hedge.jpg',quality=85);g=np.asarray(hd.convert('L'),np.float64)/255;save(nrm(np.asarray(Image.fromarray((g*255).astype('uint8')).filter(ImageFilter.GaussianBlur(1)),float)/255,6),'hedge_n')
def sprig(k,base,ln,wd,n=512):
    """a loose spray of twigs with single leaves and gaps between them"""
    from PIL import ImageDraw
    r=np.random.default_rng(40+k);N=n*2;im=Image.new('RGBA',(N,N),(*[int(v*.8) for v in base],0));d=ImageDraw.Draw(im);L=[]
    for t in range(15):
        a=r.uniform(0,6.283);R=N*r.uniform(.30,.47);p=np.array([N/2,N/2])+r.normal(size=2)*N*.05;st=14;bend=r.normal()*.05
        for q in range(st):
            a+=bend+r.normal()*.06;p2=p+np.array([math_c(a),math_s(a)])*R/st;d.line([*p,*p2],fill=(88,74,54,255),width=5 if q<6 else 3);p=p2
            for sd in(-1,1):
                if r.random()<.86: L.append((p.copy(),a+sd*r.uniform(.5,1.2),ln*r.uniform(.7,1.2),q/st))
    r.shuffle(L)
    for p,a,l,q in L:
        u=np.array([math_c(a),math_s(a)]);v=np.array([-u[1],u[0]]);b=.62+.5*r.random();c=tuple(int(min(255,x*b*(1+.12*r.normal()))) for x in base);w=l*wd
        P=[p,p+u*l*.3+v*w*.5,p+u*l*.62+v*w*.42,p+u*l,p+u*l*.62-v*w*.42,p+u*l*.3-v*w*.5]
        d.polygon([tuple(x) for x in P],fill=(*c,255));d.polygon([tuple(x) for x in(P[0],P[1],P[2],P[3])],fill=(*[int(x*.84) for x in c],255))
    im=im.resize((n,n),Image.LANCZOS);a=np.asarray(im).astype(np.float32);al=a[...,3:]/255;bg=np.array(base)*.75;a[...,:3]=np.where(al>.02,a[...,:3],bg);return Image.fromarray(a.clip(0,255).astype('uint8'),'RGBA')
for k,(b,ln,wd) in enumerate([((108,130,62),74,.62),((92,116,58),88,.72),((132,146,84),58,.55),((66,92,60),66,.16)]): sprig(k,b,ln,wd).save(OUT+f'leaf{k}.png')
g=Image.new('RGBA',(256,256),(0,0,0,0));from PIL import ImageDraw
d=ImageDraw.Draw(g)
for k in range(260):
    x0=rs.uniform(10,246);hgt=rs.uniform(80,240);dx=rs.normal()*36;c=(int(rs.uniform(90,160)),int(rs.uniform(120,170)),int(rs.uniform(50,90)),255);d.polygon([(x0-3,256),(x0+3,256),(x0+dx,256-hgt)],fill=c)
g.save(OUT+'grassy.png')
# skies: 2k Radiance -> ldr backdrop (sqrt-encoded) and a small float env
def rgbe(p):
    f=open(p,'rb').read();i=f.index(b'\n\n')+2;e=f.index(b'\n',i);h,w=[int(v) for v in(f[i:e].split()[1],f[i:e].split()[3])];b=np.frombuffer(f[e+1:],np.uint8);o=np.zeros((h,w,4),np.uint8);k=0;b=f[e+1:]
    for r in range(h):
        k+=4
        for ch in range(4):
            x=0;row=bytearray()
            while x<w:
                c=b[k];k+=1
                if c>128: row+=bytes([b[k]])*(c-128);x+=c-128;k+=1
                else: row+=b[k:k+c];x+=c;k+=c
            o[r,:,ch]=np.frombuffer(bytes(row),np.uint8)
    return o[...,:3].astype(np.float32)*np.exp2(o[...,3:].astype(np.float32)-136)
for nme,s in(('day','kloofendal_48d_partly_cloudy_puresky'),('overcast','kloofendal_overcast_puresky')):
    a=rgbe(f'{ROOT}/data/raw/hdri/{s}.hdr');l=a.mean(2);p=np.unravel_index(l.argmax(),l.shape);m=np.median(l[:l.shape[0]//2]);print(nme,a.shape,'sun az/el',p[1]/a.shape[1]*360,90-p[0]/a.shape[0]*180,'median',m,'max',l.max())
    e=np.clip(a/(m*8),0,1)**.5;save(e,'sky_'+nme,90)
