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
        L=[e for fn in sorted(glob.glob(os.path.join(ROOT,'data','facades','*.json'))) if not os.path.basename(fn).startswith('street_') for e in json.load(open(fn,encoding='utf8'))]
        L.sort(key=lambda e:e.get('conf')!='high') # surest source first
        for e in L:
                q=e.get('adr') or []
                for a in [q] if isinstance(q,str) else q: _F.setdefault(norm(a),e)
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
        if not getattr(b,'rest',False): K+=[norm(b.t.get('addr:street','')+b.t.get('addr:housenumber',''))]+[A[i][1] for i in t.query(b.p.buffer(1.2),predicate='intersects')]+([b.id] if b.id<10**11 or b.id in F else [])
        if b.p.area>900 and not u and not b.t.get('name') and K: # a whole block with many fronts: one picture must not repaint all of it
            V=[k for k in K if isinstance(k,str) and re.search('[0-9]',k)];c=[F[k] for k in V if k in F];e=max(c,key=lambda q:sum(q is w for w in c),default=None)
            if e is None or sum(e is w for w in c)<.3*len(V):
                K=[b.id] if len([1 for w in {id(w):w for w in F.values()}.values() if w.get('osm')==b.id])==1 else []
        for k in K:
            if k in F: b.fact=F[k];USED[k]=b.id;break
    # an address point just outside its house: the nearest house without an entry, at most 14 m away
    L=[b for b in bs if b.fact is None and b.p.area>40 and not getattr(b,'rest',False) and b.t.get('building') not in('shed','garage','carport')]
    if F and L:
        q=STRtree([b.p for b in L])
        for p,k in A:
            if k in F and k not in USED:
                i=q.query_nearest(Point(p),max_distance=14)
                if len(i) and L[i[0]].fact is None: L[i[0]].fact=F[k];USED[k]=L[i[0]].id
RGB=lambda v:tuple(int(min(255,max(0,c))) for c in v)
# a colour read from a daylight picture -> the tint that gives that colour in the map's light (the wall textures darken and saturate)
LIFT={'brick':.6,'timber':.62,'plaster':.78,'concrete':.8,'cladding':.62,'wood':.75}
def lift(v,g):
    c=[255*(max(0,c)/255)**g for c in v];m=sum(c)/3;s=(max(c)-min(c))/max(max(c),1);k=1-.5*max(0,s-.4)/.55 # strong paint: the map's light makes it stronger still
    return RGB([m+(q-m)*k for q in c])
def finish(b):
    """colours, materials and details, after the rules have guessed theirs"""
    e=getattr(b,'fact',None)
    import landmarks
    if not e or b.id in landmarks.CUSTOM or getattr(b,'sacral',False): return # landmarks have their own, closer description
    if e.get('wall') in('plaster','brick','concrete','cladding','wood'): b.wm=e['wall']
    if e.get('wc'): b.wc=lift(e['wc'],LIFT.get(e.get('wall') or b.wm,.75))
    if e.get('rm') in('tile','slate','felt','copper','metalroof') and (b.rs!='flat' or e['rm'] in('felt','copper','metalroof')):
        if e['rm']!=b.rm and not e.get('rc'): b.rc={'tile':(188,100,70),'slate':(110,112,116),'felt':(96,95,95),'copper':(130,170,150),'metalroof':(120,126,130)}[e['rm']]
        b.rm=e['rm']
    if e.get('rc'): b.rc=lift(e['rc'],.72)
    if e.get('win'): b.fac['win']=RGB(e['win']);b.fac['seen']=True
    if e.get('beam'): b.beam=RGB(e['beam'])
    if getattr(b,'ty',None): # suburban house types set their own height and roof
        if e.get('floors') and int(e['floors'])!=b.L: b.L=int(e['floors']);b.eave=b.g+b.fh*(b.L-1)+.35
        if e.get('roof'): b.rs=e['roof']
    if e.get('light'): b.fac['light']=RGB(e['light'])
    for k in('rust','quoin','dent','ped','kvist'):
        if k in e: b.fac[k]=bool(e[k])
