"""DHM terrain (0.4 m source, CC BY 4.0) via Mapterhorn z17 tiles -> float32 grid in EPSG:25832."""
import concurrent.futures as cf,io,math,numpy as np,requests
from PIL import Image
from pyproj import Transformer
from scipy.ndimage import map_coordinates
from tile import ll2t
X0,Y0,X1,Y1=585200,6138900,588700,6140800;Z=17;STEP=1.0
T=Transformer.from_crs(25832,4326,always_xy=True)
xs=np.arange(X0,X1+1,STEP);ys=np.arange(Y0,Y1+1,STEP);gx,gy=np.meshgrid(xs,ys)
lo,la=T.transform(gx,gy);n=2**Z;tx=(lo+180)/360*n;ty=(1-np.arcsinh(np.tan(np.radians(la)))/np.pi)/2*n
a,b,c,d=int(tx.min()),int(tx.max()),int(ty.min()),int(ty.max())
M=np.zeros(((d-c+1)*512,(b-a+1)*512),np.float32)
def g(t):
    r=requests.get(f'https://tiles.mapterhorn.com/{Z}/{t[0]}/{t[1]}.webp',timeout=40,headers={'User-Agent':'odm-build/1.0'});r.raise_for_status()
    q=np.asarray(Image.open(io.BytesIO(r.content)).convert('RGB'),np.float32);return t,q[...,0]*256+q[...,1]+q[...,2]/256-32768
with cf.ThreadPoolExecutor(8) as ex:
    for (x,y),q in ex.map(g,[(x,y) for x in range(a,b+1) for y in range(c,d+1)]): M[(y-c)*512:(y-c+1)*512,(x-a)*512:(x-a+1)*512]=q
H=map_coordinates(M,[(ty-c)*512-.5,(tx-a)*512-.5],order=1).astype(np.float32)
np.save('data/raw/dtm_1m.npy',H);print(H.shape,H.min(),H.max());im=(np.clip((H-H.min())/(H.max()-H.min()),0,1)*255).astype('uint8')[::-1];Image.fromarray(im).save('data/raw/dtm.png')
