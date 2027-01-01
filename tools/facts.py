"""Facts about real facades, read from pictures street by street: data/facades/*.json. One entry per house number, each with its source.
Only facts are taken (colour, material, floors, roof, windows); no picture is copied into the map. Houses without an entry stay ESTIMATED."""
import re,json,glob,os,shapely
from common import *
norm=lambda s:re.sub(r'[\s.]','',s).upper()
_F=None;USED={}
def load_facts():
    global _F
    if _F is None:
        _F={}
        for fn in sorted(glob.glob(os.path.join(ROOT,'data','facades','*.json'))):
            for e in json.load(open(fn,encoding='utf8')):
                for a in [e['adr']] if isinstance(e['adr'],str) else e['adr']: _F.setdefault(norm(a),e)
                if e.get('osm'): _F.setdefault(int(e['osm']),e)
    return _F
def attach(bs,osm):
    """b.fact for every building whose address point (or OSM number) has an entry"""
    F=load_facts();A=[(o['p'],norm(o['t'].get('addr:street','')+o['t']['addr:housenumber'])) for o in osm if o['type']=='node' and 'p' in o and 'addr:housenumber' in o['t']]
    t=STRtree([Point(p) for p,_ in A])
    for b in bs:
        b.fact=None
        if not F or b.p.area<25 or b.t.get('building') in('shed','garage','carport'): continue
        u=getattr(b,'unit',None);K=[u['adr']] if u and u['adr'] else []
        if not getattr(b,'rest',False): K+=[norm(b.t.get('addr:street','')+b.t.get('addr:housenumber',''))]+[A[i][1] for i in t.query(b.p.buffer(1.2),predicate='intersects')]+([b.id] if b.id<10**11 else [])
        for k in K:
            if k in F: b.fact=F[k];USED[k]=b.id;break
RGB=lambda v:tuple(int(min(255,max(0,c))) for c in v)
def finish(b):
    """colours, materials and details, after the rules have guessed theirs"""
    e=getattr(b,'fact',None)
    if not e: return
    if e.get('wall') in('plaster','brick','concrete','cladding','wood'): b.wm=e['wall']
    if e.get('wc'): b.wc=RGB(e['wc'])
    if e.get('rm') in('tile','slate','felt','copper','metalroof') and (b.rs!='flat' or e['rm'] in('felt','copper','metalroof')):
        if e['rm']!=b.rm and not e.get('rc'): b.rc={'tile':(188,100,70),'slate':(110,112,116),'felt':(96,95,95),'copper':(130,170,150),'metalroof':(120,126,130)}[e['rm']]
        b.rm=e['rm']
    if e.get('rc'): b.rc=RGB(e['rc'])
    if e.get('win'): b.fac['win']=RGB(e['win'])
    if e.get('light'): b.fac['light']=RGB(e['light'])
    for k in('rust','quoin','dent','ped','kvist'):
        if k in e: b.fac[k]=bool(e[k])
