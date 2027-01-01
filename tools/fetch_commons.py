"""Free pictures of Odense streets and buildings on Wikimedia Commons: list (data/raw/commons/index.json) and 1280 px copies to look at. Never stored in the public project."""
import requests,time,json,os,re,sys
from concurrent.futures import ThreadPoolExecutor
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));O=ROOT+'/data/raw/commons/';os.makedirs(O+'img',exist_ok=True)
U='https://commons.wikimedia.org/w/api.php';s=requests.Session();s.headers['User-Agent']='open-data-map-builder/1.0'
def q(**k):
    for i in range(5):
        try:
            r=s.get(U,params={'format':'json','action':'query',**k},timeout=25);d=r.json() if r.ok else {'error':r.status_code}
        except Exception as e: d={'error':repr(e)[:80]}
        if 'error' not in d: return d
        time.sleep(3+3*i)
    print('gave up',k);return {}
SKIP=re.compile('Interior|Museum collection|People|Exhibits|Events|Maps|Coats|Logos|demolished',re.I)
def walk():
    todo=[('Category:Streets in Odense',0,''),('Category:Buildings in Odense',0,'')];seen=set();F={}
    while todo:
        c,d,top=todo.pop(0)
        if c in seen or SKIP.search(c): continue
        seen.add(c);co={}
        while True:
            r=q(list='categorymembers',cmtitle=c,cmlimit=500,cmtype='subcat|file',**co)
            for x in r.get('query',{}).get('categorymembers',[]):
                if x['ns']==14:
                    if d<3: todo.append((x['title'],d+1,c))
                elif re.search(r'\.(jpe?g|png|tiff?)$',x['title'],re.I): F.setdefault(x['title'],{'cats':[]})['cats'].append(c[9:])
            co=r.get('continue')
            if not co: break
        time.sleep(.15)
    return F,seen
if __name__=='__main__':
    F,c=walk();print(len(c),'categories',len(F),'files');T=list(F)
    for i in range(0,len(T),40):
        r=q(titles='|'.join(T[i:i+40]),prop='imageinfo|coordinates',iiprop='url|extmetadata|size|timestamp',iiurlwidth=1280,colimit=500)
        nm={a['to']:a['from'] for a in r.get('query',{}).get('normalized',[])}
        for p in r.get('query',{}).get('pages',{}).values():
            e=F.get(nm.get(p['title'],p['title']))
            if e is None or 'imageinfo' not in p: continue
            a=p['imageinfo'][0];m=a['extmetadata'];g=lambda k:re.sub('<[^>]*>','',str(m.get(k,{}).get('value','')))[:300].strip()
            e.update(url=a['descriptionurl'],thumb=a.get('thumburl'),w=a['width'],h=a['height'],lic=g('LicenseShortName'),by=g('Artist'),date=g('DateTimeOriginal')[:20],desc=g('ImageDescription'))
            if p.get('coordinates'): e['ll']=[p['coordinates'][0]['lat'],p['coordinates'][0]['lon']]
        time.sleep(.2)
    L=[{'title':k[5:],**v} for k,v in F.items() if v.get('thumb')]
    for i,e in enumerate(L): e['n']=i
    json.dump(L,open(O+'index.json','w',encoding='utf8'),ensure_ascii=False,indent=0);print(len(L),'with picture')
    def dl(e):
        f=f"{O}img/{e['n']:04d}.jpg"
        if os.path.exists(f): return 1
        for i in range(5):
            try:
                r=s.get(e['thumb'],timeout=40)
                if r.ok: open(f,'wb').write(r.content);time.sleep(.3);return 1
                if r.status_code==429: time.sleep(8+8*i)
            except Exception: time.sleep(3)
        return 0
    with ThreadPoolExecutor(2) as ex: print('copies',sum(ex.map(dl,L)))
