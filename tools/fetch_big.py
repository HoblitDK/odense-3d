"""Full OpenStreetMap data and 1 m terrain for the larger area (same form as osm.json and dtm_1m.npy)."""
import requests,sys,time
from common import *
bx=(-2560,-2200,1500,1960);t=Transformer.from_crs(25832,4326,always_xy=True);c=[t.transform(x+OE,n+ON) for x in bx[::2] for n in bx[1::2]];w,e=min(p[0] for p in c),max(p[0] for p in c);s,n=min(p[1] for p in c),max(p[1] for p in c);print(s,w,n,e)
os.makedirs(raw('big'),exist_ok=True);U=('https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter','https://maps.mail.ru/osm/tools/overpass/api/interpreter')
K=3
for i in range(K):
    f=raw(f'big/osm{i}.json')
    if os.path.exists(f): continue
    a,b=s+(n-s)*i/K,s+(n-s)*(i+1)/K;q=f'[out:json][timeout:170];(nwr({a},{w},{b},{e}););out geom qt;'
    for u in U:
        try:
            r=requests.post(u,data={'data':q},timeout=175,headers={'User-Agent':'odm-build/1.0'});r.raise_for_status();j=r.json();assert len(j['elements'])>1000;open(f,'wb').write(r.content);print(i,u,len(j['elements']),len(r.content)/1e6,flush=True);break
        except Exception as x: print(i,u,repr(x)[:160],flush=True)
# terrain, in the same way as fetch_terrain.py
if not os.path.exists(raw('big/dtm_1m.npy')):
    src=open(os.path.join(ROOT,'tools','fetch_terrain.py'),encoding='utf8').read().replace('585200,6138900,588700,6140800','584300,6137450,588700,6141900').replace('data/raw/dtm','data/raw/big/dtm');exec(src)
# outlines and ids from the national register of buildings
if not os.path.exists(raw('big/fbb_view_polygon_alle.json')):
    F={'features':[]};got=set()
    for k in range(4): # the service returns at most 10,000 outlines at a time
        y0,y1=6137450+k*1112.5,6137450+(k+1)*1112.5
        r=requests.get('https://www.kulturarv.dk/geoserver/wfs',params={'service':'WFS','version':'1.0.0','request':'GetFeature','typeName':'fbb:view_polygon_alle','outputFormat':'application/json','srsName':'EPSG:25832','bbox':f'584300,{y0},588700,{y1}'},timeout=120,headers={'User-Agent':'odm-build/1.0'});r.raise_for_status();q=r.json()['features'];print(k,len(q),flush=True);assert len(q)<10000
        F['features']+=[f for f in q if f['id'] not in got and not got.add(f['id'])]
    json.dump(F,open(raw('big/fbb_view_polygon_alle.json'),'w',encoding='utf8'));print(len(F['features']),'outlines')
