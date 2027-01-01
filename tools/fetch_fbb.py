"""Year, walls, roof, floors per building from the public FBB/BBR pages (kulturarv.dk). Polite: 6 parallel, cached, resumable."""
import json,re,html,time,concurrent.futures as cf,requests,os
OUT='data/raw/fbb_details.json'
done=json.load(open(OUT,encoding='utf8')) if os.path.exists(OUT) else {}
import sys;sys.path.insert(0,'tools')
from area import FULL
from shapely.geometry import shape,Point
ids={}
for f in json.load(open('data/raw/big/fbb_view_polygon_alle.json',encoding='utf8'))['features']:
    b=f['properties']['bygningsid'];p=shape(f['geometry']);c=p.centroid;q=Point(c.x-587000,c.y-6139800)
    if p.area>38 and FULL.distance(q)<20: ids[b]=(q.x<0)*3000+(q.y<-780)*6000+q.distance(Point(600,400)) # sheds are left out
todo=sorted((i for i in ids if str(i) not in done),key=ids.get)
print(len(ids),'buildings,',len(todo),'to fetch',flush=True)
s=requests.Session();s.headers['User-Agent']='odm-build/1.0'
def get(i):
    for k in range(3):
        try:
            r=s.get(f'https://www.kulturarv.dk/fbb/bygningvis.pub?bygning={i}',timeout=20);r.encoding='latin-1'
            t=[html.unescape(x).replace('\xa0',' ').strip() for x in re.sub(r'<[^>]*>','\n',re.sub(r'(?s)<script.*?</script>|<!--.*?-->','',r.text)).split('\n')]
            t=[x for x in t if x];d={}
            for a,b in zip(t,t[1:]):
                if a.endswith(':') and len(a)<40 and not b.endswith(':'): d[a[:-1]]=b
            return i,d
        except requests.RequestException: time.sleep(2)
    return i,None
t0=time.time()
with cf.ThreadPoolExecutor(6) as ex:
    for n,(i,d) in enumerate(ex.map(get,todo)):
        if d: done[str(i)]=d
        if n%100==99: json.dump(done,open(OUT,'w',encoding='utf8'),ensure_ascii=False);print(n+1,round(time.time()-t0),'s',flush=True)
json.dump(done,open(OUT,'w',encoding='utf8'),ensure_ascii=False);print('done',len(done))
