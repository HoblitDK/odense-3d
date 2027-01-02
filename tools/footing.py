"""Do doors and ground-floor windows stand right on the ground? python tools/footing.py [data_folder]
Compares the lower edge of every opening in the finished tiles with the visible ground just outside it. Prints counts, writes work/footing.json."""
import sys,os,json,glob,gzip,struct,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import dtm,ROOT
DOORS={5,7,8,16,17,18,19}
def wins(D):
    o=[]
    for f in sorted(glob.glob(D+'/tiles/*.glz')):
        if f.endswith('.lod.glz'): continue
        b=open(f,'rb').read();b=gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b;n=struct.unpack('<I',b[8:12])[0]
        if len(b)>n: o.append(np.frombuffer(b[n:n+(len(b)-n)//48*48],'<f4').reshape(-1,12))
    return np.concatenate(o)
def run(D,out='work/footing.json'):
    pass
    w=wins(D);x,n,z=w[:,0],-w[:,2],w[:,1];nx,nn=w[:,3],-w[:,4];l=np.maximum(np.hypot(nx,nn),1e-6);nx,nn=nx/l,nn/l;W=w[:,5]
    # the highest ground along the foot of the opening, 0.35 to 0.8 m outside the wall
    G=np.max([dtm(px,pn) for o in(.35,.8) for t in(-.4,0,.4) for px,pn in [(x+nx*o-nn*t*W,n+nn*o+nx*t*W)]],0)+.1
    d=z-G;h=w[:,6];ty=w[:,7].astype(int);return w,x,n,d,h,ty,G
if __name__=='__main__':
    D=sys.argv[1] if len(sys.argv)>1 else os.path.join(ROOT,'web','data');w,x,n,d,h,ty,G=run(D)
    low=d<2.2;print(len(w),'openings,',low.sum(),'near the ground')
    for t in np.unique(ty[low]):
        m=low&(ty==t);e=d[m];print('type',t,m.sum(),'buried >5 cm',(e<-.05).sum(),'>15 cm',(e<-.15).sum(),'>30',(e<-.3).sum(),'>60',(e<-.6).sum(),'wholly',(e+h[m]<.1).sum(),'| high >30 cm',(e>.3).sum(),'>60',(e>.6).sum(),'median',round(float(np.median(e)),2))
