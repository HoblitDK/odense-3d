"""Turns what pictures show in the streets (data/facades/street_*.json) into map objects, so that the rest of the build treats them like mapped ones.
Lamps, benches, bike racks, bins, bollards, trees, seating, fences and paving; other kinds stay as notes."""
import json,glob,shapely
from common import *
SURF={'setts':'sett','cobble':'cobblestone','slab':'paving_stones','asphalt':'asphalt','brick':'bricks','gravel':'gravel'}
def items():
    o=[]
    for fn in sorted(glob.glob(os.path.join(ROOT,'data','facades','street_*.json'))): o+=json.load(open(fn,encoding='utf8'))
    return o
def objects(osm):
    out=[];n=0;have={}
    for o in osm: # what the map already knows, to avoid doubles
        t=o['t']
        if o['type']=='node' and 'p' in o:
            k='lamp' if t.get('highway')=='street_lamp' else 'bench' if t.get('amenity')=='bench' else 'bin' if t.get('amenity')=='waste_basket' else 'rack' if t.get('amenity')=='bicycle_parking' else 'bollard' if t.get('barrier')=='bollard' else 'tree' if t.get('natural')=='tree' else 'seating' if t.get('leisure')=='outdoor_seating' else 'art' if t.get('tourism')=='artwork' or t.get('historic') in('memorial','monument') else None
            if k: have.setdefault(k,[]).append(Point(o['p']))
    idx={k:STRtree(v) for k,v in have.items()};near={'lamp':9,'bench':4,'bin':4,'rack':6,'bollard':1.2,'tree':4,'seating':7,'art':12,'playground':16};used={}
    T={'lamp':{'highway':'street_lamp'},'bench':{'amenity':'bench'},'bin':{'amenity':'waste_basket'},'bollard':{'barrier':'bollard'},'tree':{'natural':'tree'},'seating':{'leisure':'outdoor_seating'},'rack':{'amenity':'bicycle_parking'},'art':{'tourism':'artwork','artwork_type':'statue'},'playground':{'leisure':'playground'}}
    all_=[LineString(o['g']) for o in osm if 'g' in o and o['t'].get('highway') and len(o['g'])>1];at_=STRtree(all_)
    squares=[(o,p) for o in osm if 'g' in o and o['type']!='node' and (o['t'].get('highway') in('pedestrian','footway') and o['t'].get('area')=='yes' or o['t'].get('place')=='square' or o['t'].get('area:highway') in('pedestrian','footway')) for p in[poly_of(o)] if p is not None and 30<p.area<12000]
    ways=[o for o in osm if 'g' in o and o['t'].get('highway') and o['t'].get('name')];cnt={}
    def node(k,p,t):
        nonlocal n
        p=Point(p)
        if not AREA.contains(p) or k in idx and len(idx[k].query(p,predicate='dwithin',distance=near[k])) or any(p.distance(q)<near[k] for q in used.get(k,())): return
        used.setdefault(k,[]).append(p);n+=1;out.append({'id':-2*10**6-n,'type':'node','t':t,'p':(p.x,p.y)});cnt[k]=cnt.get(k,0)+1
    for e in items():
        k=e.get('what');v=str(e.get('value','')).lower();a=e.get('from');b=e.get('to');at=e.get('at');c=int(e.get('n') or 1)
        if k=='other' and 'playground' in v: k='playground'
        if k=='seating' and ('step' in v or 'stage' in v) or k=='art' and any(w in v for w in('boat','butterfl','bird bath')) or k in('tree','bench','rack') and not at and not(a and b): continue
        if k in T:
            t={**T[k],'seen':e.get('source','1')}
            if k=='tree' and e.get('h'): t['height']=str(e['h'])
            if k=='tree' and 'weep' in v: t['genus']='salix'
            if k=='rack': t['capacity']=str(max(4,c*2 if c<4 else c));c=1
            if a and b:
                l=LineString([a,b]);m=max(c,1) if c>1 else max(1,int(l.length/{'lamp':28,'tree':10,'bollard':1.8}.get(k,15)))
                for i in range(m): node(k,l.interpolate((i+.5)/m,normalized=True).coords[0],t)
            elif at:
                node(k,at,t)
        elif k in('fence',) and a and b:
            l=LineString([a,b]);l=l.difference(unary_union([all_[i].buffer(2.1) for i in at_.query(l.buffer(3),predicate='intersects')])) # open where a path passes
            for l in getattr(l,'geoms',[l]):
                if l.is_empty or l.length<1.5: continue
                n+=1;out.append({'id':-2*10**6-n,'type':'way','t':{'barrier':'hedge' if 'hedge' in v else 'wall' if 'wall' in v else 'fence'},'g':np.array(l.coords),'nd':[(-n,0),(-n,1)]});cnt[k]=cnt.get(k,0)+1
        elif k=='paving' and (a and b or at):
            s=next((SURF[q] for q in SURF if q in v),None);l=LineString([a,b]) if a and b else Point(at).buffer(1.5).exterior;c=e.get('col')
            if s=='bricks' and c and not isinstance(c[0],list): s=min((((c[0]-r)**2+(c[1]-g)**2+(c[2]-q)**2,n_) for n_,(r,g,q) in {'bricks':(164,104,82),'bricks_y':(200,164,110),'bricks_g':(146,134,122)}.items()))[1]
            for w,p in squares if s else (): # a square drawn as an area
                if p.contains(l.centroid) or p.intersection(l).length>.5*l.length and p.area<9000: w['t']['surface']=s;w['t']['pic']='1';cnt['square']=cnt.get('square',0)+1
            if not(a and b): continue
            for w in ways if s else ():
                if w['t']['name']==e.get('street') and w['t'].get('highway') in('pedestrian','living_street','residential','footway','unclassified') and LineString(w['g']).intersection(l.buffer(14)).length>.5*min(l.length,LineString(w['g']).length): w['t']['surface']=s;cnt[k]=cnt.get(k,0)+1
    print('seen in pictures',cnt);return out
