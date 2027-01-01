import requests,time
S=requests.Session();S.headers['User-Agent']='odm-build/1.0';A='https://commons.wikimedia.org/w/api.php'
for n,c in [('kdom',"St. Canute's Cathedral, Odense"),('kdom',"Sankt Knuds Kirke"),('kdom','Odense Cathedral'),('kraad','Odense City Hall'),('kraad','Odense Rådhus'),('kstr','Hans Jensens Stræde'),('kstr','Hans Jensens Stræde (Odense)'),('kvej','Streets in Odense'),('kbld','Buildings in Odense')]:
    r=S.get(A,params=dict(action='query',format='json',generator='categorymembers',gcmtitle='Category:'+c,gcmtype='file',gcmlimit=6,prop='imageinfo',iiprop='url|extmetadata',iiurlwidth=500));P=(r.json().get('query') or {}).get('pages',{}) if r.ok else {};print(c,r.status_code,len(P))
    for k,p in enumerate(P.values()):
        i=p['imageinfo'][0]
        if not i['url'].lower().endswith(('jpg','jpeg')): continue
        q=S.get(i['thumburl']);time.sleep(.7)
        if q.ok: open(f'data/raw/photos/{n}_{k}.jpg','wb').write(q.content);print('  ',k,p['title'],i['extmetadata'].get('LicenseShortName',{}).get('value'))
    time.sleep(.5)
