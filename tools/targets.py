"""Houses per street with what the model shows now, for the picture check: tools/targets.py out.json"""
import sys,json
from common import *
from build import setup
osm,g,bd=setup();import facts
A=[(o['p'],o['t'].get('addr:street',''),o['t']['addr:housenumber']) for o in osm if o['type']=='node' and 'p' in o and 'addr:housenumber' in o['t']];t=STRtree([Point(a[0]) for a in A]);out={}
for b in bd.bs:
    if b.p.area<25 or b.t.get('building') in('shed','garage','carport','roof') or getattr(b,'rest',False): continue
    u=getattr(b,'unit',None);ad=[A[i][1:] for i in t.query(b.p.buffer(1.2),predicate='intersects')]
    for s in {a[0] for a in ad}|({u['street']} if u else set()):
        out.setdefault(s,[]).append({'id':b.id,'no':sorted({a[1] for a in ad if a[0]==s},key=lambda q:(num(q,0),q)) or ([u['adr']] if u else []),'at':[round(v) for v in b.c],'area':round(b.p.area),'name':b.name or b.t.get('shop') or '','style':b.style,'floors':b.L,'wall':b.wm,'wc':list(map(int,b.wc)),'roof':b.rs,'rm':b.rm,'year':b.year,'fact':bool(b.fact)})
json.dump(out,open(sys.argv[1],'w',encoding='utf8'),ensure_ascii=False,indent=0)
print(len(out),'streets',sum(map(len,out.values())));print({k:len(v) for k,v in sorted(out.items(),key=lambda q:-len(q[1])) if any(300<h['at'][0]<1320 and -450<h['at'][1]<450 for h in v)})
