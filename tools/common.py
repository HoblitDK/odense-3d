import json,math,os,re,numpy as np,shapely,shapely.ops
from shapely.geometry import Polygon,MultiPolygon,LineString,Point,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from pyproj import Transformer
from scipy.ndimage import gaussian_filter
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OE,ON=587000,6139800
# model extent, local metres (x east, n north); only the squares in area.py are built
from area import TILE,X0,X1,N0,N1,NI,NJ,KEYS,AREA,AREA_IN,FULL,inside
A_BOX=box(800,-240,1200,310)
B_BOX=box(-1180,-360,-590,200)
T=Transformer.from_crs(4326,25832,always_xy=True)
def raw(p): return os.path.join(ROOT,'data','raw',p)
OSM_SRC=['osm.json','big/osm0.json','big/osm1.json','big/osm2.json']
def load_osm():
    """all tagged map objects near the full area, from a prepared copy"""
    import pickle;c=raw('big/osm.pkl');m=[os.path.getmtime(raw(f)) for f in OSM_SRC]
    if os.path.exists(c):
        k,o=pickle.load(open(c,'rb'))
        if k==m: return o
    o=read_osm();pickle.dump((m,o),open(c,'wb'));return o
def read_osm():
    E=[];seen=set();out=[];a,b,c,d=FULL.buffer(150).bounds
    for f in OSM_SRC: # the first file wins, so the first version of the map keeps its shapes
        for e in json.load(open(raw(f),encoding='utf8'))['elements']:
            k=(e['type'],e['id'])
            if k not in seen: seen.add(k);E.append(e)
    def far(o):
        g=[np.array([o['p']])] if 'p' in o else [o['g']] if 'g' in o else [m for _,m in o['m']]
        return not any(q[:,0].max()>a and q[:,0].min()<c and q[:,1].max()>b and q[:,1].min()<d for q in g)
    for e in E:
        t=e.get('tags') or {}
        if not t: continue
        o={'id':e['id'],'type':e['type'],'t':t}
        def conv(g):
            a=np.array([(q['lon'],q['lat']) for q in g if q]);x,y=T.transform(a[:,0],a[:,1]);return np.c_[x-OE,y-ON]
        if e['type']=='node': x,y=T.transform(e['lon'],e['lat']);o['p']=(x-OE,y-ON)
        elif e['type']=='way':
            if not e.get('geometry') or len(e['geometry'])<2: continue
            o['g']=conv(e['geometry']);o['nd']=e['nodes']
        else:
            o['m']=[(m.get('role'),conv(m['geometry'])) for m in e.get('members',[]) if m.get('geometry') and len([q for q in m['geometry'] if q])>1]
        if not far(o): out.append(o)
    return out
def poly_of(o):
    if 'g' in o:
        if len(o['g'])<4: return None
        p=Polygon(o['g'])
    elif 'm' in o:
        from shapely.ops import linemerge,polygonize
        def rings(r): return list(polygonize(unary_union([LineString(g) for a,g in o['m'] if (a or 'outer')==r]))) if any((a or 'outer')==r for a,_ in o['m']) else []
        ou,inn=rings('outer'),rings('inner')
        if not ou: return None
        p=unary_union(ou)
        if inn: p=p.difference(unary_union(inn))
    else: return None
    if not p.is_valid: p=p.buffer(0)
    return None if p.is_empty or p.area<.5 else p
def polys(g):
    if g is None or g.is_empty: return []
    if g.geom_type=='Polygon': return [g]
    return [q for q in getattr(g,'geoms',[]) for q in polys(q)]
# terrain: grid starts at E584300,N6137450, 1 m
GX,GN=584300-OE,6137450-ON
def _terrain():
    c=raw('big/dtm_smooth.npy')
    if not os.path.exists(c): np.save(c,gaussian_filter(np.load(raw('big/dtm_1m.npy')).astype(np.float64),1.3).astype(np.float32))
    return np.load(c)
_H=_terrain()
# The 2018-19 terrain survey caught the H.C. Andersen museum as a building site: smooth that plot over from its surroundings
def _patch(H,x0,x1,n0,n1):
    i0,i1,j0,j1=x0-GX,x1-GX,n0-GN,n1-GN;S=H[j0:j1,i0:i1].copy()
    for _ in range(6000): S[1:-1,1:-1]=(S[:-2,1:-1]+S[2:,1:-1]+S[1:-1,:-2]+S[1:-1,2:])/4
    H[j0:j1,i0:i1]=S
_patch(_H,985,1115,160,262)
def dtm(x,n):
    u=np.clip(np.asarray(x,float)-GX,0,_H.shape[1]-1.001);v=np.clip(np.asarray(n,float)-GN,0,_H.shape[0]-1.001)
    i,j=u.astype(int),v.astype(int);a,b=u-i,v-j
    return (_H[j,i]*(1-a)+_H[j,i+1]*a)*(1-b)+(_H[j+1,i]*(1-a)+_H[j+1,i+1]*a)*b
def num(s,d=None):
    m=re.search(r'-?\d+(\.\d+)?',str(s).replace(',','.')) if s is not None else None
    return float(m.group()) if m else d
def hexc(s,d=None):
    N={'white':'#eeeeea','grey':'#8a8a88','gray':'#8a8a88','red':'#9c4a3a','brown':'#6e5040','yellow':'#d9b65e','black':'#2c2c2e','beige':'#d8c8a8','gold':'#6f9484','orange':'#c8743e','green':'#6f8f78'}
    if not s: return d
    s=N.get(s,s)
    return tuple(int(s[i:i+2],16) for i in(1,3,5)) if re.fullmatch('#[0-9a-fA-F]{6}',s) else d
