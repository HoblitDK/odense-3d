"""A few free Commons photos as visual references (slow, small thumbnails, polite)"""
import requests,time,json,os,sys
S=requests.Session();S.headers['User-Agent']='odm-build/1.0';out='data/raw/photos';A='https://commons.wikimedia.org/w/api.php'
for name,cat in [('dom','Odense Domkirke'),('raad','Odense Rådhus'),('kuma','Kengo Kuma Odense'),('str','Hans Jensens Stræde'),('over','Overgade Odense'),('gart','Gartnerbyen Odense'),('tram','Odense Letbane')]:
    r=S.get(A,params=dict(action='query',format='json',generator='search',gsrnamespace=6,gsrsearch=cat,gsrlimit=6,prop='imageinfo',iiprop='url|extmetadata',iiurlwidth=500));print(name,r.status_code,r.headers.get('retry-after'))
    if r.status_code!=200: break
    for k,p in enumerate((r.json().get('query') or {}).get('pages',{}).values()):
        i=p['imageinfo'][0]
        if not i['url'].lower().endswith(('jpg','jpeg')): continue
        m=i.get('extmetadata',{});print(k,p['title'],m.get('LicenseShortName',{}).get('value'))
        time.sleep(.8);q=S.get(i['thumburl'])
        if q.status_code!=200: print('stop',q.status_code);break
        open(f'{out}/{name}_{k}.jpg','wb').write(q.content)
    time.sleep(2)
