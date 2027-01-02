"""File sizes for the loading screen: how much is needed before the start. Run after every build, before publishing.
python sizes.py [page_folder [data_folder]]   writes page_folder/sizes.json (text files at their gzip size, as the web server sends them)"""
import gzip,json,os,re,sys
web=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else 'web');data=os.path.abspath(sys.argv[2] if len(sys.argv)>2 else os.path.join(web,'data'))
def size(p):
    b=open(p,'rb').read();return len(gzip.compress(b,6)) if p.endswith(('.js','.css','.html','.json')) else len(b)
need={'index.html','css/ui.css','css/overpass.woff2','start/map.webp','news.json'}|({'signs.json'} if os.path.exists(os.path.join(web,'signs.json')) else set());todo=['js/main.js'];V={'three':'vendor/three.module.min.js'}
while todo: # everything main.js imports at once (not what it loads later)
    p=todo.pop()
    if p in need or not os.path.exists(os.path.join(web,p)):continue
    need.add(p);s=open(os.path.join(web,p),encoding='utf-8').read()
    for m in re.findall(r'''(?:^|[;}\n\s])(?:import|export)\s*(?:[\w*{][^'"();]*?from\s*)?["']([^"']+)["']''',s):
        todo.append(V.get(m) or ('vendor/addons/'+m[13:] if m.startswith('three/addons/') else os.path.normpath(os.path.join(os.path.dirname(p),m)).replace('\\','/')))
for d in('tex','folk'):need|={f'{d}/{f}' for f in os.listdir(os.path.join(web,d)) if not f.endswith('.txt')}
fixed={p:size(os.path.join(web,p)) for p in sorted(need)}
fixed.update({'data/'+f:os.path.getsize(os.path.join(data,f)) for f in('world.glz','height.glz','class.glz','windows.glb','low.glz') if os.path.exists(os.path.join(data,f))})
w=json.loads(gzip.open(os.path.join(data,'world.glz')).read());T=os.path.join(data,'tiles');g=lambda f:os.path.getsize(f) if os.path.exists(f) else 0
o={'x0':w['extent'][0],'n0':w['extent'][2],'tile':w['tile'],'fixed':fixed,'tiles':{k:[g(f'{T}/{k}.glz'),g(f'{T}/{k}.lod.glz')] for k in w['tiles']}}
json.dump(o,open(os.path.join(web,'sizes.json'),'w',encoding='utf-8',newline=''),separators=(',',':'));print(len(fixed),'files',round(sum(fixed.values())/1e6,1),'MB and',len(o['tiles']),'squares')
