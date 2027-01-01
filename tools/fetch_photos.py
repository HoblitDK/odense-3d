"""Free-licence reference photos from Wikimedia Commons (for modelling reference only, not shipped)."""
import requests,json,time,os,io
from PIL import Image,ImageDraw
H={'User-Agent':'odm-build/1.0 (local hobby tool)'};api='https://commons.wikimedia.org/w/api.php'
os.makedirs('data/raw/photos',exist_ok=True)
Q={'dom':'"Odense Domkirke" exterior','raadhus':'Odense Rådhus','hcahus':'H.C. Andersens Hus Odense 2021','kvarter':'Hans Jensens Stræde Odense','letbane':'Odense Letbane tram Albani','overgade':'Overgade Odense','vestergade':'Vestergade Odense','gartner':'Gartnerbyen Odense','albani':'Sankt Albani Kirke Odense','nedergade':'Nedergade Odense'}
R=[]
for k,q in Q.items():
    for a in range(3):
        r=requests.get(api,params=dict(action='query',generator='search',gsrsearch=q,gsrnamespace=6,gsrlimit=9,prop='imageinfo',iiprop='url|extmetadata',iiurlwidth=500,format='json'),headers=H,timeout=20)
        if r.ok: break
        time.sleep(20)
    else: print(k,r.status_code);continue
    P=list(r.json().get('query',{}).get('pages',{}).values());sheet=Image.new('RGB',(1500,1200))
    n=0
    for p in P:
        i=p['imageinfo'][0]
        if not i.get('thumburl'): continue
        t=requests.get(i['thumburl'],headers=H,timeout=20)
        if not t.ok: print(k,'img',t.status_code);time.sleep(1);continue
        im=Image.open(io.BytesIO(t.content)).convert('RGB');im.thumbnail((500,400));sheet.paste(im,(n%3*500,n//3*400));ImageDraw.Draw(sheet).text((n%3*500+4,n//3*400+4),p['title'][5:60].encode('latin1','replace').decode('latin1'),fill='yellow');n+=1
        R.append((k,p['title'],i['descriptionurl'],i['extmetadata'].get('LicenseShortName',{}).get('value')));time.sleep(1.5)
    time.sleep(4);sheet.save(f'data/raw/photos/{k}.jpg');print(k,n,flush=True)
json.dump(R,open('data/raw/photos/index.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
