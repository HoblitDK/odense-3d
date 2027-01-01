"""Free pictures of Odense streets and buildings on Wikimedia Commons: list (data/raw/commons/index.json) and 1280 px copies to look at. Never stored in the public project.
One slow request at a time; waits as long as the service asks for."""
import requests,time,json,os,re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));O=ROOT+'/data/raw/commons/';os.makedirs(O+'img',exist_ok=True)
U='https://commons.wikimedia.org/w/api.php';s=requests.Session();s.headers['User-Agent']='open-data-map-builder/1.0'
say=lambda *a:print(time.strftime('%H:%M:%S'),*a,flush=True)
def get(u,gap,**k):
    for i in range(8):
        time.sleep(gap)
        try: r=s.get(u,timeout=40,**k)
        except Exception as e: say(repr(e)[:80]);time.sleep(5);continue
        if r.ok: return r
        w=int(r.headers.get('retry-after') or 20)+3;say(r.status_code,'waiting',w);time.sleep(w)
SKIP=re.compile('Interior|Museum collection|People|Exhibits|Events|Maps|Coats|Logos|demolished|Hospital|University|Arena|Rosengård|Campus',re.I)
def main():
    todo=[('Category:Streets in Odense',0),('Category:Buildings in Odense',0)];seen=set();F={}
    while todo:
        c,d=todo.pop(0)
        if c in seen or d and SKIP.search(c): continue
        seen.add(c);co={}
        while True: # files with their facts and subcategories in one request
            r=get(U,1.6,params={'format':'json','action':'query','generator':'categorymembers','gcmtitle':c,'gcmtype':'subcat|file','gcmlimit':50,'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size','iiurlwidth':1280,'iiextmetadatafilter':'LicenseShortName|Artist|DateTimeOriginal|ImageDescription',**co})
            if r is None: break
            j=r.json()
            for p in j.get('query',{}).get('pages',{}).values():
                t=p['title']
                if p['ns']==14:
                    if d<2: todo.append((t,d+1))
                elif re.search(r'\.(jpe?g|png|tiff?)$',t,re.I):
                    e=F.setdefault(t,{'cats':[]})
                    if c[9:] not in e['cats']: e['cats'].append(c[9:])
                    if 'imageinfo' in p:
                        a=p['imageinfo'][0];m=a.get('extmetadata',{});g=lambda k:re.sub('<[^>]*>','',str(m.get(k,{}).get('value','')))[:300].strip()
                        e.update(url=a['descriptionurl'],thumb=a.get('thumburl'),w=a['width'],h=a['height'],lic=g('LicenseShortName'),by=g('Artist'),date=g('DateTimeOriginal')[:20],desc=g('ImageDescription'))
                    if p.get('coordinates'): e['ll']=[p['coordinates'][0]['lat'],p['coordinates'][0]['lon']]
            co=j.get('continue')
            if not co: break
        say(c,len(F),'files',len(todo),'categories left')
    L=[{'n':i,'title':k[5:],**v} for i,(k,v) in enumerate((k,v) for k,v in F.items() if v.get('thumb'))]
    json.dump(L,open(O+'index.json','w',encoding='utf8'),ensure_ascii=False,indent=0);say(len(L),'with picture')
def copies():
    import sys;sys.path.insert(0,ROOT+'/tools')
    from common import AREA,Point
    from pyproj import Transformer
    L=json.load(open(O+'index.json',encoding='utf8'));T=Transformer.from_crs(4326,25832,always_xy=True)
    for e in L:
        if e.get('ll'): x,y=T.transform(e['ll'][1],e['ll'][0]);e['at']=[round(x-587000,1),round(y-6139800,1)];e['in']=bool(AREA.contains(Point(e['at'])))
        v=' '.join(e['cats']);yr=int((re.findall('(?:18|19|20)[0-9]{2}',e.get('date','')) or [0])[0]);a=e.get('at')
        e['pr']=(9 if not e.get('in',True) else 0)+(3 if re.search('^(Trains|Buses)|Letbane',v) else 0)+(2 if yr<2000 else 0)+(0 if a and 300<a[0]<1320 and -450<a[1]<450 else 1)
    json.dump(L,open(O+'index.json','w',encoding='utf8'),ensure_ascii=False,indent=0);W=sorted((e for e in L if e['pr']<8),key=lambda e:e['pr']);say(len(W),'to copy');n=0
    for e in W:
        f=f"{O}img/{e['n']:04d}.jpg"
        if not os.path.exists(f):
            r=get(e['thumb'],2.2)
            if r is None: continue
            open(f,'wb').write(r.content)
        n+=1
        if n%25==0: say(n,'copies')
    say('done',n,'copies')
import sys
if 'copies' not in sys.argv: main()
copies()
