"""Ground: classifies all land into surface polygons, drapes them on the terrain, adds kerbs, markings, rails, bridges, water."""
import sys,time,math,numpy as np,shapely,kerbs,bridges,islands,opendata
KON=kerbs.on()
from common import *
from meshio import Mesh
EXT=AREA;EXT_B=AREA.boundary;shapely.prepare(EXT_B)
# Gartnerbyen: the height survey is from the last building phase. Steep cones of 1-2.4 m (about 45 degrees, some right on finished paths) are
# heaps of soil, and the trench in front of the shops at Gartnertorvet is an open excavation: both are smoothed over. ESTIMATED
def _gfix():
    import common;H=common._H
    for a,b,c,d in((-1052,-1038,11,28),(-1036,-1022,16,31),(-1142,-1116,-121,-101),(-1130,-1118,-102,-90),(-1138,-1124,-164,-149),(-1039,-1024,-171,-149),(-934,-922,-158,-145),(-1083,-1073,-145,-131),(-1076,-1060,34,54),(-960,-946,71,79)): common._patch(H,a,b,c,d)
    j0,j1=-262-common.GN,-199-common.GN;i0=-969-common.GX;jm=-241-common.GN
    for k in range(1,28): # up to the wall of the block, which steps back 10 m at n -241
        H[j0:jm,i0+k]=H[j0:jm,i0]
        if k<20: H[jm:j1,i0+k]=H[jm:j1,i0]
_gfix()
def _mods():
    import landmarks
    for m in landmarks.load_mods():
        if hasattr(m,'terrain'): m.terrain()
    bridges.terrain()
CORE=Polygon([(330,-330),(330,120),(560,330),(900,420),(1260,420),(1260,-60),(1215,-190),(1060,-330),(640,-360)]) # paved old town
W={'motorway':11,'secondary':8.5,'tertiary':7,'residential':6.2,'unclassified':6.2,'living_street':5.2,'service':4,'secondary_link':4.5,'tertiary_link':4.5,'pedestrian':5,'cycleway':2.6,'footway':2.2,'path':1.8,'track':3,'bridleway':2}
DRIVE={'motorway','secondary','tertiary','residential','unclassified','living_street','service','secondary_link','tertiary_link'}
SURF={'asphalt':'asphalt','bricks':'tegl','bricks_y':'teglgul','bricks_g':'teglgraa','brick':'tegl','clay':'gravel','paving_stones':'slab','sett':'setts','cobblestone':'cobble','unhewn_cobblestone':'cobble','concrete':'concrete','concrete:plates':'concrete','fine_gravel':'gravel','gravel':'gravel','compacted':'gravel','pebblestone':'gravel','unpaved':'gravel','dirt':'gravel','ground':'gravel','grass':'grass','wood':'wood','metal':'concrete'}
def width(t):
    h=t['highway'];w=num(t.get('width'))
    if w and 1<w<20: return w
    l=num(t.get('lanes'))
    if h in DRIVE and l and h!='service': return l*3.1+.6
    if t.get('oneway')=='yes' and h in('tertiary','secondary'): return 4.6
    if t.get('service')=='parking_aisle': return 5.5
    return W.get(h,2)
class Level:
    """water level: flat for lakes and harbour, falling with the terrain model along a river"""
    def __init__(s,p):
        xy=shapely.get_coordinates(p);s.z=float(np.percentile(dtm(*xy.T),12))-.25;s.t=None;a,b,c,d=p.bounds;st=5 if p.area<2e5 else 12
        X,Y=np.meshgrid(np.arange(a,c,st),np.arange(b,d,st));q=np.c_[X.ravel(),Y.ravel()];q=q[shapely.contains_xy(p,q[:,0],q[:,1])];h=dtm(*q.T) if len(q) else np.zeros(0)
        if len(q)<30 or np.percentile(h,90)-np.percentile(h,10)<.5 or p.area/max(p.length,1)>25: return
        from scipy.spatial import cKDTree
        k=cKDTree(q);lo=np.array([np.percentile(h[i],15) for i in k.query_ball_point(q,22)]);s.v=np.array([lo[i].mean() for i in k.query_ball_point(q,45)])-.12;s.t=k
    def __call__(s,x,n):
        x=np.asarray(x,float);n=np.asarray(n,float)
        if s.t is None: return np.full(x.shape,s.z)
        d,i=s.t.query(np.c_[x.ravel(),n.ravel()],k=4);w=1/(d+.5)**2;return ((s.v[i]*w).sum(1)/w.sum(1)).reshape(x.shape)
class Ground:
    def __init__(g,osm):
        import pickle,glob;_mods()
        import gartner;from buildings import GARTNER;gartner.seen(osm,GARTNER) # also needed when the ground comes from the cache
        g.osm=osm;t0=time.time();c=os.path.join(ROOT,'tools','__pycache__','ground_cache.pkl');src=[os.path.getmtime(p) for p in(__file__,*sorted(glob.glob(os.path.join(ROOT,'data','facades','*.json'))),os.path.join(ROOT,'tools','street.py'),os.path.join(ROOT,'tools','kerbs.py'),islands.__file__,bridges.__file__,os.path.join(ROOT,'tools','gartner.py'),os.path.join(ROOT,'tools','yards.py'),raw('big/osm0.json'),raw('big/dtm_1m.npy'),os.path.join(ROOT,'tools','area.py'),*sorted(glob.glob(os.path.join(ROOT,'tools','lm_*.py'))))]+[os.environ.get('ODM_AREA','')]
        if os.path.exists(c):
            d=pickle.load(open(c,'rb'))
            if d.pop('src')==src: g.__dict__.update(d);return
        g.build();os.makedirs(os.path.dirname(c),exist_ok=True);pickle.dump({**{k:v for k,v in g.__dict__.items() if k!='osm'},'src':src},open(c,'wb'));print('ground classes',round(time.time()-t0,1),'s')
    def build(g):
        L={k:[] for k in('water','rail','ballast','road','service','parking','cycle','walk')};mats={}
        L['mat']={};g.ways=[];brs=[];small=[];MB=[]
        def put(mat,p):
            p=p.intersection(EXT)
            if not p.is_empty: L['mat'].setdefault(mat,[]).append(p)
        land=[];low=bridges.Low(L)
        for o in bridges.split(g.osm):
            t=o['t'];low(o)
            if 'building' in t or 'building:part' in t or t.get('tunnel') in('yes','culvert') or (num(t.get('layer'),0)<0 and 'highway' in t and '_lo' not in t): continue
            if o['type']=='relation' or ('g' in o and len(o['g'])>3 and (o['g'][0]==o['g'][-1]).all()):
                isarea=t.get('area')=='yes' or 'highway' not in t or o['type']=='relation'
                p=poly_of(o) if isarea else None
                if p is not None:
                    if t.get('natural')=='water' or t.get('water') or t.get('waterway')=='riverbank': L['water'].append(p);continue
                    if t.get('amenity') in('parking',) and t.get('parking','surface') in('surface','street_side','lane'): L['parking'].append(p);t.get('surface') in('paving_stones','bricks','bricks_g') and L.setdefault('pk',[]).append(p);continue
                    if t.get('highway') in('pedestrian','footway','service') or t.get('area:highway') or t.get('pic'): put(SURF.get(t.get('surface'),'slab'),p);continue
                    m=None
                    lu,le,na=t.get('landuse'),t.get('leisure'),t.get('natural')
                    if lu in('grass','recreation_ground','cemetery','village_green','meadow','allotments','forest') or le in('park','garden','pitch','dog_park') or na in('wood','scrub','grassland','heath','shrubbery'): m='grass'
                    if lu=='forest' or na=='wood': m='litter'
                    if le=='playground': m='rubber' if t.get('surface') in('rubber','tartan') else 'gravel'
                    if t.get('surface') in('artificial_turf',): m='grass'
                    if lu=='flowerbed': m='soil'
                    if t.get('public_transport')=='platform' or t.get('railway')=='platform': m='slab'
                    if lu in('industrial','retail','commercial','railway','construction') : m='asphalt' if lu in('industrial','retail','commercial') else 'gravel'
                    if m: land.append((p.area,m,p))
                    if 'highway' not in t or t.get('area')=='yes': continue
            if t.get('man_made')=='bridge' and 'g' in o and len(o['g'])>3: MB.append((Polygon(o['g']).buffer(0),SURF.get(t.get('surface'))))
            if 'g' not in o: continue
            l=LineString(o['g'])
            if not l.intersects(EXT): continue
            if 'highway' in t and t['highway'] in W:
                h=t['highway'];w=width(t);br='bridge' in t;wl=w;mid=None;b=None
                if KON and not br and '_lo' not in t and h not in('steps','corridor','elevator') and not B_BOX.buffer(10).intersects(l): # the real edges where they are measured
                    ct=[2.1 if t.get('cycleway:'+sd,t.get('cycleway:both',t.get('cycleway','no')))=='track' else 0 for sd in('left','right')]
                    r=kerbs.strip(l,w,'road' if h in DRIVE else 'path',cut=ct)
                    if r:
                        b,wr,mid=r;g.measured=getattr(g,'measured',0)+l.length
                        if t.get('oneway')=='yes' and wr>1.5*w: mid=None # both carriageways in one
                        else: wl=w=wr
                g.ways.append({'id':o['id'],'h':h,'w':w,'l':l,'t':t,'br':br,'nd':o['nd']})
                if mid is not None: g.ways[-1]['mid']=mid
                b0=l.buffer(w/2,cap_style='round' if h in DRIVE else 'flat',join_style='round',quad_segs=6)
                b=b0 if b is None else b if b.is_valid else b.buffer(0)
                if h in('steps','corridor','elevator'): continue
                if br:
                    foot=h not in DRIVE;mt=SURF.get(t.get('surface'),'wood' if h=='path' else 'asphalt') if foot else None
                    brs.append(l.buffer(w/2+(.15 if foot else 3.2),cap_style='flat'));small.append((brs[-1],mt,t.get('bridge')=='boardwalk')) if foot else None
                if h in DRIVE:
                    (L['service'] if h=='service' else L['road']).append(b)
                    g.ways[-1]['mat']=SURF.get(t.get('surface'),'asphalt')
                    if h!='service' and g.ways[-1]['mat']!='asphalt': put(g.ways[-1]['mat']+'_road',b)
                    for side,sg in(('left',1),('right',-1)):
                        cy=t.get('cycleway:'+side,t.get('cycleway:both',t.get('cycleway','no')));sw=t.get('sidewalk:'+side,t.get('sidewalk:both'))
                        s=t.get('sidewalk');sw=(s in('both',side)) if sw is None else sw in('yes','separate') and sw!='separate'
                        c=0
                        if cy=='track': L['cycle'].append(shapely.buffer(l,sg*(w/2+2.1),single_sided=True,join_style='round'));c=2.1
                        if sw or cy=='track': L['walk'].append(shapely.buffer(l,sg*(w/2+c+2.3),single_sided=True,join_style='round'))
                        g.ways[-1]['cy_'+side]=cy
                elif h=='cycleway' and t.get('surface')=='compacted' and B_BOX.intersects(l): put('gravel',b)
                elif h=='cycleway' or t.get('bicycle')=='designated' and SURF.get(t.get('surface'),'asphalt')=='asphalt': L['cycle'].append(b)
                elif h=='pedestrian': put(SURF.get(t.get('surface'),'slab'),l.buffer(max(w/2,3.2),join_style='round'))
                else: put(SURF.get(t.get('surface'),('slab' if h=='footway' and B_BOX.intersects(l) else 'asphalt') if h!='path' else 'gravel'),b)
            elif t.get('railway')=='rail': L['ballast'].append(l.buffer(2.3));L['rail'].append((l,'rail',t))
            elif t.get('railway')=='tram':
                L['rail'].append((l,'tram',t))
                if 'bridge' in t: brs.append(l.buffer(2.8,cap_style='flat'))
        low()
        import gartner;from buildings import GARTNER;g.gsite=gartner.site(g.osm,g.ways,L,GARTNER)
        for m,p in g.gsite['surf']: put(m,p)
        import landmarks
        g.top=[(m,p) for q in landmarks.MODS if hasattr(q,'surf') for m,p in q.surf(g.osm)]
        U=lambda a: unary_union([p for p in a if not p.is_empty]).intersection(EXT) if a else Polygon()
        g.rails=L['rail'];water=U(L['water']);road=U(L['road']);road=road.buffer(3.2,quad_segs=5).buffer(-3.2,quad_segs=5).intersection(EXT) if KON else road;road=bridges.closed(road,low);g.islands=islands.load(EXT,road,[w['l'] for w in g.ways if w['h'] in DRIVE and '_lo' not in w['t'] and not w['br']],[w['l'] for w in g.ways if w['h']=='cycleway' and not w['br']]) if KON else [];isl=unary_union([p for p,_ in g.islands]).difference(unary_union([bridges.U_,*brs])) if g.islands else Polygon();road=road.difference(isl);serv=U(L['service']);park=U(L['parking']);cyc=U(L['cycle']);walk=U(L['walk']);bal=U(L['ballast'])
        # bridges: cluster, take a plane between the two ends
        g.decks=[]
        # a foot bridge is as wide as its path. Boardwalks on dry land lie on the ground; the outline of the real bridge is used where the map has it
        g.small=small;F_=unary_union([b for b,_,_ in small]);big=[b for b in brs if not any(b is q for q,_,_ in small)];wet=water.buffer(.3);CL=[(c.buffer(-2.5),0) for c in polys(unary_union([b.buffer(2.5) for b in big if b.intersects(EXT)]))]+[(c.buffer(-.3,join_style='mitre'),1) for c in polys(unary_union([b.buffer(.3,join_style='mitre') for b,_,bw_ in small if b.intersects(EXT) and (not bw_ or b.intersection(wet).area>.25*b.area)]))]
        for c,sm in CL:
            kind='';real=[q for q,_ in MB if q.intersection(c).area>.35*min(q.area,c.area)]
            if real: c=unary_union(real)
            if sm and any(d['p'].intersection(c).area>.5*c.area for d in g.decks): continue
            a0=c.area;c=c.difference(bridges.U_.buffer(.08))
            if c.is_empty or c.area<.5*a0: continue
            if c.geom_type!='Polygon': c=max(polys(c),key=lambda q:q.area)
            r=c.minimum_rotated_rectangle;q=np.array(r.exterior.coords)[:4]
            # direction along ways, not along longest side
            dv=np.zeros(2)
            for w in g.ways:
                if w['br'] and w['l'].intersects(c):
                    d=np.array(w['l'].coords[-1])-np.array(w['l'].coords[0]);dv+=d*np.sign(d@dv or 1)
            d=dv/np.linalg.norm(dv) if np.linalg.norm(dv)>0 else (q[1]-q[0])/np.linalg.norm(q[1]-q[0])
            pts=np.concatenate([np.array(x.exterior.coords) for x in polys(c)]);s=pts@d;cen=np.array(c.centroid.coords[0]);nn=np.array([-d[1],d[0]])
            def end(s0,sg): return float(np.median([dtm(*(cen+d*(s0-cen@d+sg*k)+nn*o)) for k in(1,2.5,4) for o in(-2,0,2)]))
            s0,s1=s.min(),s.max();g.decks.append({'p':c,'d':d,'s0':s0,'s1':s1,'h0':end(s0,-1),'h1':end(s1,1),'sm':sm,'m':next((m for b,m,_ in small if b.intersects(c)),None) if sm else 'slab'})
        g.decks+=bridges.decks();deckU=unary_union([d['p'] for d in g.decks]) if g.decks else Polygon();g.deckU=deckU
        g.water=water;g.wl=[Level(p) for p in polys(water)];g.waterlv=[(p,l.z) for p,l in zip(polys(water),g.wl)]
        road_all=unary_union([road,serv,park])
        g.kerbroad=road
        out=[];taken=Polygon();bw=water.difference(deckU)
        def take(mat,p,lift):
            nonlocal taken
            import cover
            q=cover.ov(shapely.difference,p,taken)
            if not q.is_empty: out.append([mat,lift,q]);taken=unary_union([taken,p])
        M={k:U(v) for k,v in L['mat'].items()}
        taken=bw
        for m,p in g.top: take('asphalt2' if m=='asphalt' else m,p.intersection(EXT).difference(road_all),.1)
        for m in('grass','soil','slab','cycle'): take(m,U([p for p,k in g.islands if k==m]).intersection(isl).difference(serv if m=='cycle' else Polygon()),.1 if m=='cycle' else .12)
        for k in [k for k in M if k.endswith('_road')]: take(k[:-5],M[k].intersection(road),0)
        take('asphalt',road,0);take('asphalt2',serv.difference(CORE) if 0 else serv,.1)
        take('cycle',cyc,.1);take('slab',walk,.1);take('teglgraa',U(L.get('pk',[])).intersection(park),.1);take('asphalt2',park,.1)
        for k in('tegl','teglgul','teglgraa','setts','cobble','concrete','slab','wood','asphalt','gravel','soil'): 
            if k in M: take('asphalt2' if k=='asphalt' else k,M[k],.1)
        take('ballast',bal,.1)
        for d in g.decks:
            if 'm' in d and d['m']: take('asphalt2' if d['m']=='asphalt' else d['m'],d['p'],.1) # no lawn on a bridge
        for m,p in bridges.fill(): take(m,p,.1)
        land=[(a,m,p.intersection(EXT)) for a,m,p in sorted(land,key=lambda q:q[0]) if p.intersects(EXT)];tr=STRtree([p for _,_,p in land]);by={}
        for i,(a,m,p) in enumerate(land):
            sm=[land[j][2] for j in tr.query(p,predicate='intersects') if j<i]
            q=p.difference(unary_union(sm)) if sm else p
            by.setdefault({'asphalt':'asphalt2'}.get(m,m),[]).append(q)
        for m in by: take(m,U(by[m]),.1)
        if KON: # where no map says it, the infrared band of the photo does
            import cover
            H=[shapely.force_2d(q) for q,_ in opendata.geo()['Bygning'] if q.intersects(EXT)];ped=unary_union([w['l'].buffer(13) for w in g.ways if w['h']=='pedestrian']+[B_BOX.buffer(4)]);free=EXT.difference(taken)
            old=free.intersection(CORE);yd=cover.fill(old,H,ped,{3:'grass',2:'slab'},60);rest=old.difference(unary_union([ped,*H,*[p for _,p in yd]])).buffer(-2.6).buffer(2.9,join_style='mitre').intersection(old) # a yard in the old town is asphalt with clear beds and paving; narrow strips by the street stay pavement
            for m,p in yd+[('asphalt2',unary_union([p for p in polys(rest) if p.area>60]))]+cover.fill(free.difference(CORE),H,B_BOX.buffer(4),{1:'asphalt2',2:'slab'}): g.cover=getattr(g,'cover',0)+p.area;take(m,p,.1)
            print('ground read from the photo',round(getattr(g,'cover',0)),'m2')
        take('slab',CORE.intersection(EXT),.1);take('grass',EXT,.1)
        g.out=out;bridges.finish(g,low)
        # small water in the middle of paving is a fountain: water in a raised stone basin, not a hole in the square
        pave=unary_union([p for m,l,p in out if m in('slab','setts','cobble','tegl','teglgul','teglgraa','asphalt','asphalt2')]);shapely.prepare(pave);g.basin={}
        for i,(p,z) in enumerate(g.waterlv):
            if 3<p.area<220 and p.area/p.length**2>.045:
                ring=p.buffer(1.1).difference(p.buffer(.25))
                if ring.intersection(pave).area>.6*ring.area:
                    xy=np.array(shapely.segmentize(p.exterior,1).coords);h=dtm(*xy.T);g.wl[i].t=None;g.wl[i].z=z=float(h.max()+.1+.3);g.waterlv[i]=(p,z);g.basin[i]=(float(h.min()),z)
    def h(g,x,n,deck=False):
        """visible ground height (without surface lift)"""
        x=np.atleast_1d(np.asarray(x,float));n=np.atleast_1d(np.asarray(n,float));z=dtm(x,n)
        z=bridges.land(x,n,z)
        if not deck: z=bridges.gz(x,n,z)
        if deck:
            for d in g.decks:
                if 'b' not in d: d['b']=d['p'].buffer(.05);shapely.prepare(d['b'])
                a=d['b'].bounds;m=(x>a[0])&(x<a[2])&(n>a[1])&(n<a[3]);m[m]=shapely.contains_xy(d['b'],x[m],n[m])
                if m.any() and 'st' in d: z[m]=bridges.topz(bridges.SITES[d['st']],x[m],n[m])
                elif m.any(): s=np.clip((x[m]*d['d'][0]+n[m]*d['d'][1]-d['s0'])/(d['s1']-d['s0']),0,1);L=d['s1']-d['s0'];z[m]=d['h0']*(1-s)+d['h1']*s+np.sin(s*np.pi)*min(.35,L*.01)
        return z
    def mesh(g,tiles,detail):
        """adds ground to tiles: dict (i,j)->Mesh"""
        t0=time.time()
        for mat,lift,poly in g.out:
            for dk in(False,True):
                P=poly.intersection(g.deckU) if dk else poly.difference(g.deckU)
                g.drape(tiles,mat,P,lift,dk,detail)
        # a strip just below the seam between fine and coarse ground, so that no light shows through the hairline
        for p in polys(detail.boundary.buffer(2.5).intersection(EXT).difference(unary_union([g.water,g.deckU]))): g.drape(tiles,'asphalt2',p,-.07,False,Polygon())
        # ground under decks
        for p in polys(g.deckU.difference(unary_union([g.water,bridges.U_,*[bridges.landing(s).buffer(.01) for s in bridges.SITES]]))): g.drape(tiles,'gravel',p,-.05,False,detail)
        for wi,((p,z),lv) in enumerate(zip(g.waterlv,g.wl)):
            bs=g.basin.get(wi)
            for (i,j),c in cells((p.buffer(-.1) if bs else p.buffer(1.2)).intersection(EXT),TILE):
                if (i,j) not in tiles: continue
                for q in polys(c) if lv.t is None else [q for _,cc in cells(c,12) for q in polys(cc)]: tiles[i,j].flat('water',q,z,(255,255,255),hf=lv)
            if bs:
                rim=p.difference(p.buffer(-.38,join_style='mitre'));top=z+.1;k=tkey(p.representative_point().coords[0])
                if k in tiles:
                    tiles[k].flat('granite',rim,top,(176,172,164))
                    for w in polys(rim):
                        for R_,lo,ex in[(w.exterior,bs[0]-.1,True)]+[(q,z-.05,False) for q in w.interiors]:
                            c=np.array(R_.coords)[:,:2]
                            if R_.is_ccw!=ex: c=c[::-1]
                            for a,b in zip(c,c[1:]): tiles[k].quad('granite',(*a,lo),(*b,lo),(*b,top),(*a,top),(168,164,156))
                continue
            for outer,ring in [(True,p.exterior)]+[(False,r) for r in p.interiors]:
                r=np.array(shapely.segmentize(LineString(ring.coords),3).coords)
                if ring.is_ccw==outer: r=r[::-1]   # wall faces water
                zt=dtm(r[:,0],r[:,1])+.1;zw=lv(r[:,0],r[:,1])
                for a,b,za,zb,ya,yb in zip(r,r[1:],zt,zt[1:],zw,zw[1:]):
                    k=tkey(a);
                    if k in tiles: tiles[k].quad('soil',(*a,ya-.6),(*b,yb-.6),(*b,max(zb,yb-.5)),(*a,max(za,ya-.5)),(255,246,214))
        g.kerbs(tiles);[g.kerbs(tiles,r,k) for r,k in g.lowroad];bridges.ground(g,tiles);g.deckgeo(tiles);g.railgeo(tiles);print('ground mesh',round(time.time()-t0,1),'s')
    def drape(g,tiles,mat,P,lift,deck,detail):
        if P.is_empty: return
        for p in polys(P):
            p=p.intersection(EXT)
            fine=p.intersection(detail);rest=p.difference(detail)
            for geom,cs in((fine,4),(rest,8)):
                for (i,j),c in cells(geom,TILE):
                    if (i,j) not in tiles: continue
                    V=[];F=[];n=0
                    for _,cc in cells(c,cs):
                        for q in polys(cc):
                            if q.area<1e-3: continue
                            v,f=tri(q)
                            V.append(v);F.append(f+n);n+=len(v)
                    if not V: continue
                    V=np.concatenate(V);F=np.concatenate(F);z=g.h(V[:,0],V[:,1],deck)+lift
                    if lift==-.05: z=np.minimum(z,g.h(V[:,0],V[:,1],True)-.7) # the bank below a bridge stays below its deck
                    # analytic-ish smooth normals from the height field
                    e=.8;nx=(g.h(V[:,0]-e,V[:,1],deck)-g.h(V[:,0]+e,V[:,1],deck))/(2*e);ny=(g.h(V[:,0],V[:,1]-e,deck)-g.h(V[:,0],V[:,1]+e,deck))/(2*e)
                    if deck: nx,ny=bridges.slope(V[:,0],V[:,1])
                    N=np.c_[nx,ny,np.ones(len(V))];N/=np.linalg.norm(N,axis=1,keepdims=True)
                    tiles[i,j].add(mat,np.c_[V,z],F,V,{'concrete':(196,194,188),'wood':(176,152,124)}.get(mat,(255,255,255)),N)
    def kerbs(g,tiles,low=None,site=0):
        """granite kerb along carriageways"""
        col=(205,203,198);road=g.kerbroad.difference(g.water.difference(g.deckU)) if low is None else low;cut=EXT_B if low is None else bridges.SITES[site].D0.boundary
        rs=[r for p in polys(road) for r in [p.exterior]+list(p.interiors)]
        for r in rs:
            c=np.array(shapely.segmentize(LineString(r.coords),4).coords);c=c[np.r_[True,np.linalg.norm(np.diff(c,axis=0),axis=1)>.02]]
            if len(c)<4: continue
            # exterior ccw: road on the left; outward normal to the right
            d=np.diff(c,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);nr=np.c_[d[:,1],-d[:,0]]
            vn=nr+np.roll(nr,1,0);vn=np.r_[vn,vn[:1]];vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),.5)
            o=c+vn*.14;z=g.h(c[:,0],c[:,1],low is None);edge=shapely.distance(cut,shapely.points(c))<.1
            s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]
            for i in range(len(c)-1):
                if edge[i] and edge[i+1]: continue
                k=tkey(c[i])
                if k not in tiles: continue
                m=tiles[k];a,b,oa,ob=c[i],c[i+1],o[i],o[i+1];za,zb=z[i],z[i+1];u0,u1=s[i],s[i+1]
                m.quad('granite',(*a,za-.05),(*b,zb-.05),(*b,zb+.125),(*a,za+.125),col,[(u0,0),(u1,0),(u1,.17),(u0,.17)])
                m.quad('granite',(*a,za+.125),(*b,zb+.125),(*ob,zb+.115),(*oa,za+.115),col,[(u0,.17),(u1,.17),(u1,.31),(u0,.31)])
    def deckgeo(g,tiles,far=False):
        bridges.geometry(g,tiles,far)
        for d in g.decks:
            if 'st' in d: continue
            L=d['s1']-d['s0']
            for p in polys(d['p']):
                c=np.array(shapely.segmentize(LineString(p.exterior.coords),3).coords)
                if not p.exterior.is_ccw: c=c[::-1]
                z=g.h(c[:,0],c[:,1],True)+.1
                for i in range(len(c)-1):
                    a,b=c[i],c[i+1];e=(b-a)/max(np.linalg.norm(b-a),1e-6)
                    if abs(e@d['d'])<.6 or tkey(a) not in tiles: continue
                    m=tiles[tkey(a)];nr=np.array([e[1],-e[0]])
                    if d.get('sm') and d['m']=='wood': # timber: side beam, posts, hand rail and one rail below it. ESTIMATED
                        l=np.linalg.norm(b-a);TI=(128,100,74);m.quad('wood',(*a,z[i]-.35),(*b,z[i+1]-.35),(*b,z[i+1]+.06),(*a,z[i]+.06),TI);m.quad('wood',(*a,z[i]+.06),(*b,z[i+1]+.06),(*(b-nr*.1),z[i+1]+.06),(*(a-nr*.1),z[i]+.06),TI)
                        for u in((0,1) if i==len(c)-2 else (0,)): q=(a if not u else b)-nr*.06;zz=z[i+u];m.box('wood',q,e,(-e[1],e[0]),.09,.09,zz-.3,zz+1.02,TI,True)
                        q=(a+b)/2-nr*.06;zz=(z[i]+z[i+1])/2;m.box('wood',q,e,(-e[1],e[0]),l,.12,zz+1.,zz+1.05,TI,True);m.box('wood',q,e,(-e[1],e[0]),l,.04,zz+.5,zz+.6,TI,True);continue
                    if d.get('sm'): z=z.copy();lo=.35
                    else: lo=.9
                    m.quad('concrete',(*a,z[i]-lo),(*b,z[i+1]-lo),(*b,z[i+1]+.15),(*a,z[i]+.15),(190,188,182))
                    m.quad('concrete',(*a,z[i]+.15),(*b,z[i+1]+.15),(*(b-nr*.25),z[i+1]+.15),(*(a-nr*.25),z[i]+.15),(200,198,192))
                    q=(a+b)/2-nr*.12;zz=(z[i]+z[i+1])/2;l=np.linalg.norm(b-a)
                    m.box('metal',q,e,(-e[1],e[0]),l,.06,zz+1.08,zz+1.14,(60,66,70),True);m.box('metal',q,e,(-e[1],e[0]),l,.04,zz+.25,zz+.28,(60,66,70),True)
                    for k in range(int(l/.14)): m.box('metal',a+e*(k+.5)*.14-nr*.12,e,(-e[1],e[0]),.018,.018,zz+.27,zz+1.09,(60,66,70))
                v,f=tri(p);vz=g.h(v[:,0],v[:,1],True)-(.25 if d.get('sm') else .8)
                if tkey(c[0]) in tiles: tiles[tkey(c[0])].add('concrete',np.c_[v,vz],f[:,::-1],v,(120,118,115))
    def railgeo(g,tiles):
        for l,kind,t in g.rails:
            if 'tunnel' in t: continue
            l=l.intersection(EXT)
            for s in ([l] if l.geom_type=='LineString' else getattr(l,'geoms',[])):
                if s.length<1: continue
                c=np.array(shapely.segmentize(s,1.5 if kind=='tram' or bridges.U_.distance(s)<30 else 5).coords);d=np.gradient(c,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);nr=np.c_[-d[:,1],d[:,0]]
                if kind=='tram': top,w=.108,.055
                else: top,w=.3,.07
                z=g.h(c[:,0],c[:,1],(kind=='tram' or '_hi' in t) and '_lo' not in t)
                if kind=='tram' : # level with road where in road
                    inr=shapely.contains_xy(g.kerbroad,c[:,0],c[:,1]);z=z-np.where(inr,.088,0)
                for off in(-.7175,.7175):
                    A,B=c+nr*(off-w/2),c+nr*(off+w/2)
                    for i in range(len(c)-1):
                        k=tkey(c[i])
                        if k not in tiles: continue
                        m=tiles[k];m.quad('steel',(*B[i],z[i]+top),(*A[i],z[i]+top),(*A[i+1],z[i+1]+top),(*B[i+1],z[i+1]+top),(150,148,145))
                        if kind=='rail':
                            m.quad('steel',(*A[i],z[i]+.1),(*A[i+1],z[i+1]+.1),(*A[i+1],z[i+1]+top),(*A[i],z[i]+top),(105,75,58));m.quad('steel',(*B[i+1],z[i+1]+.1),(*B[i],z[i]+.1),(*B[i],z[i]+top),(*B[i+1],z[i+1]+top),(105,75,58))
def tkey(p): return int((p[0]-X0)//TILE),int((p[1]-N0)//TILE)
def cells(p,s):
    """split polygon p into grid cells of size s (grid anchored at X0,N0)"""
    if p.is_empty: return
    a,b,c,d=p.bounds
    i0,i1,j0,j1=int((a-X0)//s),int((c-X0)//s),int((b-N0)//s),int((d-N0)//s)
    if i0==i1 and j0==j1: yield(i0,j0),p;return
    for q in polys(p):
        a,b,c,d=q.bounds;I=np.arange(int((a-X0)//s),int((c-X0)//s)+1);J=np.arange(int((b-N0)//s),int((d-N0)//s)+1)
        if len(I)*len(J)>400 : # coarse split first
            m=s*max(2,int(max(len(I),len(J))//8))
            for _,r in cells(q,m) if m>s else []: yield from cells(r,s)
            continue
        ii,jj=np.meshgrid(I,J);ii,jj=ii.ravel(),jj.ravel();bx=shapely.box(X0+ii*s,N0+jj*s,X0+(ii+1)*s,N0+(jj+1)*s)
        shapely.prepare(q);hit=shapely.intersects(q,bx);ins=shapely.contains_properly(q,bx)
        for i,j,bb,h,n in zip(ii,jj,bx,hit,ins):
            if n: yield(int(i),int(j)),bb
            elif h:
                r=q.intersection(bb)
                if not r.is_empty and r.area>1e-4: yield(int(i),int(j)),r
from meshio import tri
