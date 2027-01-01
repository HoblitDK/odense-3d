"""Camera model for the slanted aerial photos: world point -> picture point, and straightened walls.

World points are EPSG:25832 and height DVR90. Checked against the footprint that follows each picture.
"""
import numpy as np
_K=None
def cal():
    global _K
    if _K is None:
        import os,json;f=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','oblique_cal.json');_K=json.load(open(f)) if os.path.exists(f) else {}
    return _K
class Cam:
    def __init__(s,f):
        p=f['properties'];i=p['pers:interior_orientation'];s.id=f['id'];s.dir=p.get('direction');s.date=p.get('datetime','')[:10]
        s.C=np.array(p['pers:perspective_center'],float);s.R=np.array(p['pers:rotation_matrix'],float).reshape(3,3);s.f=i['focal_length'];s.px=np.array(i['pixel_spacing'],float)
        s.pp=np.array(i['principal_point_offset'],float);s.size=np.array(i['sensor_array_dimensions'],float);s.acc=p.get('estimated_accuracy');s.url=p.get('asset:data') or f['assets']['data']['href']
        k=cal().get(s.id)
        if k: # small turn of each picture, found against the straight-down photo (left over: about 0.1 m)
            from scipy.spatial.transform import Rotation;s.R=Rotation.from_rotvec(k[:3]).as_matrix()@s.R;s.f+=k[3];s.C=s.C+np.array(k[4:7])
    def project(s,P):
        """column, row (from the upper left corner) and distance along the view"""
        q=(np.asarray(P,float)-s.C)@s.R.T;z=-q[...,2];k=s.f/np.where(z>1,z,np.nan)
        return s.size[0]/2+(q[...,0]*k+s.pp[0])/s.px[0],s.size[1]/2-(q[...,1]*k+s.pp[1])/s.px[1],z
    def view(s,P):
        v=np.asarray(P,float)-s.C;return v/np.linalg.norm(v,axis=-1,keepdims=True)
    def sees(s,P,m=60):
        x,y,z=s.project(P);return (x>m)&(y>m)&(x<s.size[0]-m)&(y<s.size[1]-m)
def check(f,z=10):
    """Where do the corners of the footprint land in the picture? They should be the four picture corners."""
    from pyproj import Transformer
    T=Transformer.from_crs(4326,25832,always_xy=True);c=np.array(f['geometry']['coordinates'][0])[:4,:2];e,n=T.transform(c[:,0],c[:,1]);k=Cam(f)
    x,y,_=k.project(np.c_[e,n,np.full(len(e),z)]);return np.c_[x/k.size[0],y/k.size[1]]
def wall_grid(a,b,z0,z1,step):
    """points on a wall from a to b (seen from outside, left to right), row 0 on top"""
    a,b=np.asarray(a,float),np.asarray(b,float);L=np.linalg.norm(b-a);w=max(2,int(round(L/step)));h=max(2,int(round((z1-z0)/step)))
    t=(np.arange(w)+.5)/w;v=(np.arange(h)+.5)/h;P=np.empty((h,w,3));P[...,:2]=(a+(b-a)*t[:,None])[None];P[...,2]=(z1-(z1-z0)*v)[:,None];return P
def sample(img,x,y):
    """bilinear; img h,w,c"""
    h,w=img.shape[:2];x=np.clip(x-.5,0,w-1.001);y=np.clip(y-.5,0,h-1.001);i=x.astype(int);j=y.astype(int);u=(x-i)[...,None];v=(y-j)[...,None]
    return (img[j,i]*(1-u)+img[j,i+1]*u)*(1-v)+(img[j+1,i]*(1-u)+img[j+1,i+1]*u)*v
if __name__=='__main__':
    import re,html,json
    t=open('E:/OdenseMapV2/work/obl/doc.html',encoding='utf8').read();t=html.unescape(re.sub(r'<[^>]+>','',t));k=t.find('"id": "2021_83_36_1_0020');k=t.rfind('{',0,k);d,_=json.JSONDecoder().raw_decode(t[k:])
    for z in(0,10,30):print(z,check(d,z).round(3).tolist())
    d['properties']['pers:rotation_matrix']=np.array(d['properties']['pers:rotation_matrix']).reshape(3,3).T.ravel().tolist();print('turned',check(d,10).round(3).tolist())
