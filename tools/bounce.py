"""Bounce light: how much sky each spot sees and which colour its surroundings throw back. One value every 4 m, at four heights.
web/data/light.glz: per cell sky share at 1.5, 5, 11 and 22 m above ground, then colour r,g,b and tree shade. Sun and sky strength are added in the browser."""
import sys,os,gzip,json;sys.path.insert(0,os.path.dirname(__file__))
import numpy as np
from common import *
from PIL import Image,ImageDraw
S=4;Z=(1.5,5.,11.,22.)
ALB={'asphalt':(88,88,92),'asphalt2':(100,99,97),'cycle':(92,92,95),'slab':(150,146,138),'setts':(128,122,112),'cobble':(120,112,100),'gravel':(150,138,116),'grass':(74,92,38),'litter':(70,58,38),'soil':(74,58,42),'tegl':(132,88,70),'teglgul':(150,130,100),'teglgraa':(118,106,94),'klinker':(150,136,112),'concrete':(150,148,142),'wood':(120,92,64),'rubber':(140,80,62),'water':(40,52,52)}
def run(g,bd,trees,out):
    w,h=int((X1-X0)//S),int((N1-N0)//S);k=2  # raster at 2 m, stored at 4 m
    px=lambda c:[((x-X0)*k/S-.5,(y-N0)*k/S-.5) for x,y in np.asarray(c)[:,:2]];lin=lambda c:tuple(int(255*(v/255)**2.2+.5) for v in c)
    col=Image.new('RGB',(w*k,h*k),lin((78,90,48)));d=ImageDraw.Draw(col)
    for m,l,p in g.out:
        if m in ALB:
            for q in polys(p):
                d.polygon(px(q.exterior.coords),fill=lin(ALB[m]))
    hi=Image.new('F',(w*k,h*k),0);e=ImageDraw.Draw(hi)
    for b in sorted((b for b in bd.bs if not getattr(b,'minh',0)>2),key=lambda b:b.eave):
        for q in polys(b.p):
            c=px(q.exterior.coords);top=b.eave+(0 if b.rs=='flat' else min(3.,.14*math.sqrt(b.p.area)))
            e.polygon(c,fill=float(top));d.polygon(c,fill=lin(b.wc))
            for r in q.interiors: e.polygon(px(r.coords),fill=0.);d.polygon(px(r.coords),fill=lin((110,108,98)))
    H=np.array(hi,np.float32);C=np.array(col,np.float32)/255
    T=np.zeros((h*k,w*k),np.float32);TH=np.zeros_like(T);yy,xx=np.mgrid[-3:4,-3:4]
    for t in trees:
        x,n,s=t[0],-t[2],t[4];hh=s*8.;r=hh*.3;i=(x-X0)*k/S-.5;j=(n-N0)*k/S-.5;a,b=int(round(i)),int(round(j))
        if 3<a<w*k-4 and 3<b<h*k-4: M=((xx+a-i)**2+(yy+b-j)**2)*(S/k)**2<r*r;T[b-3:b+4,a-3:a+4]=np.maximum(T[b-3:b+4,a-3:a+4],M*.6);TH[b-3:b+4,a-3:a+4]=np.maximum(TH[b-3:b+4,a-3:a+4],M*hh)
    g0=dtm(*[v.ravel() for v in np.meshgrid(X0+(np.arange(w*k)+.5)*S/k,N0+(np.arange(h*k)+.5)*S/k)]).reshape(h*k,w*k).astype(np.float32);g0=np.nan_to_num(g0)
    top=g0+H;ttop=g0+TH;sl=slice(k//2,None,k);G=g0[sl,sl];own=H[sl,sl];yi,xi=np.mgrid[0:h,0:w]*k+k//2
    sky=np.zeros((4,h,w),np.float32);bc=np.zeros((h,w,3),np.float32);bw=np.zeros((h,w),np.float32);N=12;D=(2,4,6,8.5,11.5,15,20,27,37,52,75,110)
    for az in range(N):
        a=(az+.5)*2*math.pi/N;dx,dy=math.cos(a),math.sin(a);mt=np.zeros((4,h,w),np.float32);tr=np.ones((4,h,w),np.float32);cc=C[yi,xi].copy();best=np.zeros((h,w),np.float32)
        for ds in D:
            I=np.clip(xi+int(round(dx*ds*k/S)),0,w*k-1);J=np.clip(yi+int(round(dy*ds*k/S)),0,h*k-1);tp=top[J,I];tt=ttop[J,I];td=T[J,I];isb=H[J,I]>0
            for q,z in enumerate(Z):
                t=(tp-G-z)/ds;mt[q]=np.maximum(mt[q],np.where(isb,t,np.minimum(t,.6)));tr[q]*=1-td*np.clip(((tt-G-z)/ds-mt[q])*1.2,0,.7)
                if q==0: n=(t>best)&isb;best=np.where(n,t,best);cc[n]=C[J,I][n]
        f=1/np.sqrt(1+np.maximum(mt,0)**2) # share of a cosine-weighted slice that is open: 1-sin(h)^2 softened to 1-sin(h)
        sky+=(1-np.maximum(mt,0)*f)*(.5+.5*tr)/N;v=best/np.sqrt(1+best**2);bc+=cc*(v[...,None]+.15);bw+=v+.15
    bc=.6*bc/bw[...,None]+.4*C[yi,xi]
    # cells inside a house take the light of their open neighbours
    from numpy import roll
    for q,z in enumerate(Z):
        ok=(own<z+.3).astype(np.float32);v=sky[q]*ok;c=bc*ok[...,None]
        for _ in range(3):
            s=sum(roll(v,o,(0,1)) for o in((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)));m=sum(roll(ok,o,(0,1)) for o in((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)))
            if q==0: A8=((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1));sc=sum(roll(c,o,(0,1)) for o in A8);mc=m;fc=(ok==0)&(mc>0);c[fc]=(sc[fc]/mc[fc][:,None])
            n=(ok==0)&(m>0);v[n]=s[n]/m[n];ok[n]=1
        sky[q]=np.where(ok>0,v,1);
        if q==0: bc=np.where(ok[...,None]>0,c,bc)
    from scipy.ndimage import gaussian_filter;Tb=np.clip(gaussian_filter(T,3.2)[sl,sl]*1.5,0,.6) # the light between the trunks changes slowly
    L=np.concatenate([np.moveaxis(sky,0,-1),np.sqrt(np.clip(bc,0,1)),Tb[...,None]],-1);L=(np.clip(L*255,0,255)/6+.5).astype(np.uint8)*6;L=np.minimum(L.astype(int),252).astype(np.uint8)
    o=np.moveaxis(L,-1,0);o=np.diff(o.astype(np.int16),axis=2,prepend=0).astype(np.uint8)
    b=gzip.compress(np.array([w,h],np.uint32).tobytes()+o.tobytes(),8,mtime=0);open(out,'wb').write(b);print('bounce light',w,h,len(b)//1000,'kB; mean sky at the ground',round(float(sky[0].mean()),2));return sky,bc
if __name__=='__main__':
    import time;from build import setup;osm,g,bd=setup();W=json.loads(gzip.open(os.path.join(ROOT,'web/data/world.glz')).read());t=time.time();s,c=run(g,bd,W['props'].get('tree',[]),sys.argv[1]);print(round(time.time()-t,1),'s')
    Image.fromarray((np.concatenate([np.repeat(s[0][::-1,:,None],3,2),c[::-1]**.45],1)*255).clip(0,255).astype(np.uint8)).save(sys.argv[2])
