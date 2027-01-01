"""Slanted aerial photos (Skråfoto, Dataforsyningen). The key is read from outside the project and never printed.
oblique.py years            which years there are
oblique.py get YEAR         fetch them
oblique.py find YEAR        list of pictures over the map area -> data/raw/oblique/items_YEAR.json
"""
import json,os,sys,urllib.request,urllib.error,urllib.parse
from collections import Counter
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,ROOT+'/tools')
OUT=ROOT+'/data/raw/oblique';API='https://api.dataforsyningen.dk/rest/skraafoto_api/v2/'
def key():
    try:k=open(os.environ.get('ODM_OBLIQUE','E:/OdenseKeys/dataforsyningen.txt'),encoding='utf-8-sig').read().strip()
    except OSError:sys.exit('no key file')
    if not k or any(c.isspace() for c in k):sys.exit(f'the key file should hold only the key on one line (it has {len(k.split())} parts)')
    return k
K=None
import ssl,certifi;CTX=ssl.create_default_context(cafile=certifi.where())   # full checking, with the current list of roots: the Windows list has an old link for the picture server
def get(u,body=None,rng=None):
    global K
    K=K or key()
    host=urllib.parse.urlparse(u).hostname
    if host not in('api.dataforsyningen.dk','cdn.dataforsyningen.dk','skraafoto-cdn.dataforsyningen.dk'):raise RuntimeError('unexpected host '+str(host))   # the key goes nowhere else
    h={'token':K,'User-Agent':'map-builder/1.0'}
    if body is not None:h['Content-Type']='application/json';body=json.dumps(body).encode()
    if rng:h['Range']='bytes=%d-%d'%rng
    try:return urllib.request.urlopen(urllib.request.Request(u,data=body,headers=h),timeout=90,context=CTX)
    except urllib.error.HTTPError as e:raise RuntimeError(f'{e.code} '+e.read(300).decode('utf8','replace').replace(K,'***')) from None
def find(year):
    import area
    b=area.AREA.bounds;bb=[b[0]+587000,b[1]+6139800,b[2]+587000,b[3]+6139800];crs='http://www.opengis.net/def/crs/EPSG/0/25832'
    body={'collections':['skraafotos'+year],'bbox':bb,'bbox-crs':crs,'crs':crs,'limit':500};F=[];u=API+'search'
    while u:
        d=json.load(get(u,body));F+=d['features'];n=[l for l in d.get('links',[]) if l['rel']=='next'];u=None
        if n and d['features']:
            u=n[0]['href'];body=n[0].get('body') if n[0].get('method','GET').upper()=='POST' else None
        if len(F)>6000:break
    F=list({f['id']:f for f in F}.values());os.makedirs(OUT,exist_ok=True);json.dump(F,open(f'{OUT}/items_{year}.json','w'));return F
def fetch(year,jobs=4,keep=40e9):
    """all slanted pictures of the map area, the cathedral first; stops when the disk would get too full"""
    import shutil,rectify,numpy as np,concurrent.futures as cf
    F=[f for f in json.load(open(f'{OUT}/items_{year}.json')) if f['properties']['direction']!='nadir'];P=np.array([[587900.,6139950.,12.]]);os.makedirs(f'{OUT}/{year}',exist_ok=True)
    def d(f):
        k=rectify.Cam(f);x,y,z=k.project(P);return float(np.hypot(x-k.size[0]/2,y-k.size[1]/2)[0])
    F.sort(key=d);n=[0,0]
    def one(f):
        u=rectify.Cam(f).url;o=f'{OUT}/{year}/'+f['id']+'.tif'
        if os.path.exists(o):n[0]+=1;return
        if shutil.disk_usage(ROOT).free<keep:return
        for t in range(4):
            try:
                with get(u) as r,open(o+'.part','wb') as w:shutil.copyfileobj(r,w,1<<20)
                if os.path.getsize(o+'.part')!=int(r.headers.get('Content-Length',-1)):raise OSError('short')
                os.replace(o+'.part',o);n[0]+=1;n[1]+=os.path.getsize(o);print(n[0],len(F),round(n[1]/1e9,2),'GB',flush=True);return
            except Exception as e:print('again',f['id'],str(e)[:120],flush=True);import time;time.sleep(5*(t+1))
    with cf.ThreadPoolExecutor(jobs) as ex:list(ex.map(one,F))
    print('done',n[0],'of',len(F))
if __name__=='__main__':
    if sys.argv[1]=='get':fetch(sys.argv[2]);sys.exit()
    if sys.argv[1]=='years':
        for c in json.load(get(API+'collections'))['collections']:print(c['id'],json.dumps(c.get('extent',{}).get('temporal'))[:120],c.get('license'))
    else:
        F=find(sys.argv[2]);print(len(F),Counter(f['properties'].get('direction') for f in F))
        f=F[0];print(json.dumps({k:v for k,v in f.items() if k!='links'})[:2600])
