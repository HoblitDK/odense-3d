"""Slanted aerial photos (Skråfoto, Dataforsyningen). The key is read from outside the project and never printed.
oblique.py years            which years there are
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
def get(u,body=None,rng=None):
    global K
    K=K or key()
    host=urllib.parse.urlparse(u).hostname
    if host not in('api.dataforsyningen.dk','cdn.dataforsyningen.dk'):raise RuntimeError('unexpected host '+str(host))   # the key goes nowhere else
    h={'token':K,'User-Agent':'map-builder/1.0'}
    if body is not None:h['Content-Type']='application/json';body=json.dumps(body).encode()
    if rng:h['Range']='bytes=%d-%d'%rng
    try:return urllib.request.urlopen(urllib.request.Request(u,data=body,headers=h),timeout=90)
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
if __name__=='__main__':
    if sys.argv[1]=='years':
        for c in json.load(get(API+'collections'))['collections']:print(c['id'],json.dumps(c.get('extent',{}).get('temporal'))[:120],c.get('license'))
    else:
        F=find(sys.argv[2]);print(len(F),Counter(f['properties'].get('direction') for f in F))
        f=F[0];print(json.dumps({k:v for k,v in f.items() if k!='links'})[:2600])
