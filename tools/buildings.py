"""Buildings: attributes (OSM+BBR+rules) -> roofs from planes, walls with real openings, facade details, window instances."""
import json,math,random,numpy as np,shapely
from common import *
from meshio import Mesh,tri
from surfaces import tkey
import landmarks,gartner
OLDQ=Polygon([(1018,214),(1030,208),(1066,226),(1088,232),(1120,246),(1128,292),(1018,292)])
BERG=box(1094,185,1165,320)
# ---------- window types ----------
PANED,DANNE,SASH,TALL,SHOP,DOOR,GDOOR,SQUARE,GOTHIC,GARAGE=range(10)
GARTNER={ # id suffix: (floors, tint, balcony density, roof) ESTIMATED from local plans 8-811, 8-890, 8-903
 116964:(5,'redbrown',.8,'flat'),349630:(5,'buff',.9,'flat'),116969:(5,'grey',.9,'flat'),349640:(4,'redbrown',.8,'flat'),349641:(4,'buff',.8,'flat'),
 349633:(4,'buff',.7,'flat'),625328:(3,'dark',.7,'flat'),625329:(3,'redbrown',.7,'flat'),349636:(2,'redbrown',0,'gable'),349635:(2,'buff',0,'gable'),349634:(2,'redbrown',0,'gable'),
 349637:(2,'buff',0,'flat'),349638:(2,'grey',0,'flat'),349639:(2,'redbrown',0,'flat'),116968:(2,'buff',0,'flat'),116967:(2,'dark',0,'flat'),116965:(3,'redbrown',0,'flat'),116966:(3,'grey',0,'flat'),
 526526:(3,'buff',0,'flat'),349623:(3,'redbrown',0,'flat'),256080:(3,'redbrown',.5,'flat'),925801:(3,'buff',.5,'gable'),925802:(3,'grey',.5,'gable'),925803:(3,'buff',.5,'gable'),
 925790:(3,'redbrown',.7,'flat'),925791:(3,'buff',.7,'flat'),925792:(3,'grey',.7,'flat'),925793:(3,'redbrown',.7,'flat'),871439:(3,'yellow',.3,'flat'),
 855299:(4,'redbrown',.8,'flat'),855300:(4,'dark',.8,'flat'),855301:(4,'buff',.8,'flat'),855302:(3,'grey',.8,'flat'),855303:(4,'redbrown',.8,'flat'),855304:(5,'buff',.8,'flat'),
 925804:(5,'grey',.8,'flat'),925805:(4,'redbrown',.8,'flat'),925806:(4,'buff',.8,'flat'),925794:(4,'buff',.8,'flat'),925795:(4,'redbrown',.8,'flat'),925796:(4,'grey',.8,'flat'),925797:(3,'buff',.8,'flat'),
 925798:(4,'dark',.8,'flat'),925799:(3,'redbrown',.8,'flat'),925800:(4,'buff',.8,'flat'),855296:(6,'buff',1,'flat'),855297:(6,'redbrown',1,'flat'),855298:(6,'grey',1,'flat')}
TREK={855296,855297,855298}
GT={'redbrown':(150,98,80),'buff':(205,180,146),'grey':(158,152,146),'dark':(92,84,80),'yellow':(200,166,110)}
PLASTER=[(232,214,170),(236,226,204),(214,150,110),(226,190,120),(200,120,96),(240,236,226),(188,200,190),(226,180,150),(222,170,90),(206,212,214),(178,92,76)]
BRICK=[(164,100,80),(150,92,76),(176,116,92),(198,168,124),(206,182,140),(142,86,72),(158,108,90),(180,130,104)]
class B: pass
def rng(i): return random.Random(i*7919+13)
def unit(v): return v/max(np.linalg.norm(v),1e-9)
def obb(p):
    r=p.minimum_rotated_rectangle
    if r.geom_type!='Polygon': return None
    q=np.array(r.exterior.coords)[:4];a,b=q[1]-q[0],q[2]-q[1]
    if np.linalg.norm(a)<np.linalg.norm(b): a,b=b,a
    return q.mean(0),unit(a),unit(b),np.linalg.norm(a),np.linalg.norm(b),p.area/max(r.area,.01)
# ---------- attributes ----------
def load(osm,ground):
    F=json.load(open(raw('fbb_view_polygon_alle.json'),encoding='utf8'))['features'];D=json.load(open(raw('fbb_details.json'),encoding='utf8'));fp=[];fd=[]
    for f in F:
        d=D.get(str(f['properties']['bygningsid']))
        if not d: continue
        for c in f['geometry']['coordinates']:
            p=Polygon([(x-OE,y-ON) for x,y in c[0]])
            if p.is_valid and p.area>4: fp.append(p);fd.append(d)
    tr=STRtree(fp);out=[];parts=[]
    for o in osm:
        t=o['t']
        if o['type']=='node' or not('building' in t or 'building:part' in t) or t.get('building') in('no',): continue
        p=poly_of(o)
        if p is None or not(X0+4<p.centroid.x<X1-4 and N0+4<p.centroid.y<N1-4): continue
        for k,q in enumerate(polys(p)):
            q=q.simplify(.06)
            if q.area<5 or q.geom_type!='Polygon': continue
            b=B();b.id=o['id'];b.sid=o['id']%1000000;b.k=k;b.t=t;b.p=shapely.geometry.polygon.orient(q,1);b.f={}
            b.name=t.get('name');b.part='building:part' in t
            (parts if b.part else out).append(b)
            if not b.part:
                best=0
                for i in tr.query(q):
                    a=fp[i].intersection(q).area
                    if a>best: best=a;b.f=fd[i] if a>.3*min(q.area,fp[i].area) else b.f
    AD=[o['p'] for o in osm if o['type']=='node' and 'addr:housenumber' in o['t'] and 'p' in o];at=STRtree([Point(q) for q in AD]);new=[]
    for b in out:
        y=num(b.f.get('Opførelsesår'));c=b.p.centroid
        if not(A_BOX.buffer(60).contains(c) and CORE_P.contains(c)) or b.p.area>1100 or b.p.area<120 or b.t.get('building') in('church','civic') or b.name or (y or 1800)>1932 or num(b.t.get('building:levels'),0)>3 or b.p.interiors: new.append(b);continue
        o=obb(b.p)
        if not o or o[5]<.6 or o[3]/o[4]<1.25: new.append(b);continue
        u=sorted({round(float((np.array(AD[i])-o[0])@o[1]),1) for i in at.query(b.p.buffer(2.5),predicate='intersects')});v=[]
        for x in u:
            if not v or x-v[-1]>4.5: v.append(x)
        if len(v)<2: new.append(b);continue
        cut=[-200]+[(p+q)/2 for p,q in zip(v,v[1:])]+[200];n=0
        for k,(p0,p1) in enumerate(zip(cut,cut[1:])):
            g=halfclip(halfclip(b.p,o[1][0],o[1][1],-(o[1]@o[0])-p1),-o[1][0],-o[1][1],(o[1]@o[0])+p0)
            for g in polys(g):
                if g.area>12:
                    import copy;e=copy.copy(b);e.p=shapely.geometry.polygon.orient(g,1);e.id=b.id+(k+1)*10**11;e.k=k;new.append(e);n+=1
    out=new
    # outlines fully described by parts are replaced
    tp=STRtree([b.p for b in parts]) if parts else None
    for b in out:
        ks=[parts[i] for i in tp.query(b.p) if parts[i].p.intersection(b.p).area>.6*parts[i].p.area]
        b.parts=[k for k in ks if 'height' in k.t or 'building:levels' in k.t];b.covered=unary_union([k.p for k in b.parts]).area/b.p.area if b.parts else 0
        for k in b.parts: k.parent=b
    kn=[b for b in out if num(b.f.get('Opførelsesår'))];kt=STRtree([b.p.centroid for b in kn])
    for b in out:
        b.ny=None
        if b not in kn and kn:
            c=b.p.centroid;ii=sorted(kt.query(c.buffer(90)),key=lambda i:kn[i].p.centroid.distance(c))[:3]
            if len(ii): b.ny=float(np.median([num(kn[i].f['Opførelsesår']) for i in ii]))
    for b in out: attrs(b,ground)
    for b in out:
        for k in b.parts: k.f=b.f;attrs(k,ground,b)
    return out
MAIN={'Vestergade','Nedergade','Overgade','Kongensgade','Overstræde','Klingenberg','Jernbanegade','Albani Torv','Albanigade','Skulkenborg','Claus Bergs Gade','Gråbrødre Plads','Pantheonsgade'}
def main_streets(g):
    """strip along the shopping streets where facades get real openings"""
    if not hasattr(g,'mainst'): g.mainst=unary_union([w['l'].buffer(13) for w in g.ways if w['t'].get('name') in MAIN]).intersection(box(500,-420,1330,420));shapely.prepare(g.mainst)
    return g.mainst
def attrs(b,ground,parent=None):
    t,f,r=b.t,b.f,rng(b.id);a=b.p.area;c=b.p.centroid;b.c=(c.x,c.y)
    b.hero=A_BOX.contains(c) or B_BOX.contains(c) or a>25 and b.p.intersects(main_streets(ground))
    b.gart=b.sid in GARTNER and B_BOX.contains(c) and b.t.get('building') not in('shed',)
    xy=np.array(b.p.exterior.coords);z=dtm(xy[:,0],xy[:,1]);b.z=float(z.min());b.zhi=float(z.max())
    if b.zhi-b.z>1.5: b.z=float(np.percentile(z,25))
    if b.gart: b.z=float(np.median(z) if b.zhi-b.z<1.5 else 14.15)+.1 # floor level with the paving outside; the two blocks by the raised square have their first floor level with it
    y=num(f.get('Opførelsesår'));wall=f.get('Ydervæg','') or '';roof=f.get('Tagdækning','') or '';kind=t.get('building','yes')
    if parent is not None and kind=='yes': kind=parent.t.get('building','yes')
    core=CORE_P.contains(c);b.year=y
    if b.gart: y=2021
    if y is None: y=num(t.get('start_date')) or getattr(b,'ny',None) or (1890 if core and a<500 else 1955 if kind in('detached','house') else 1975);b.est=True
    lv=num(t.get('building:levels')) or num(f.get('Antal etager'));oldq=OLDQ.contains(c) and b.year is None and kind in('yes','house') and parent is None and a>25
    if oldq: y=1795
    berg=BERG.contains(c) and b.year is None and kind=='yes' and a>60 and not lv and not oldq
    if berg: y=1984
    if t.get('building:material')=='timber_framing': wall='Bindingsværk'
    small=a<45 or kind in('shed','garage','carport','greenhouse','allotment_house','roof')
    if 'Binding' in wall: b.style='timber'
    elif b.gart: b.style='gartner'
    elif small: b.style='shed'
    elif y<1860: b.style='old'
    elif y<1932: b.style='b1900'
    elif y<1962: b.style='func'
    elif y<2000: b.style='m70'
    else: b.style='new'
    L=num(t.get('building:levels')) or num(f.get('Antal etager'))
    use=(f.get('Anvendelse') or '').lower()
    if b.gart: L=GARTNER[b.sid][0]
    if oldq and not lv: L=2 if r.random()<.3 else 1
    if berg: L=2
    if not L:
        if small: L=1
        elif kind in('detached','allotment_house','bungalow'): L=1 if a>110 or y>1955 else 2 if r.random()<.5 else 1
        elif 'detail' in use or 'lager' in use or 'industri' in use or 'værksted' in use or kind in('industrial','retail','warehouse','commercial'): L=1 if not core else 2
        elif 'etage' in use or kind in('apartments','residential'): L=3 if y<1960 else 4
        elif core: L=2 if y<1870 or a<120 else 3
        else: L=1 if a<160 else 2
    b.L=max(1,int(round(L)));FH={'timber':2.55,'old':2.85,'b1900':3.25,'func':2.85,'m70':3.1,'new':3.15,'gartner':3.0,'shed':2.4}[b.style]
    b.fh=FH;b.g=FH+(.5 if core and b.style in('b1900','new','m70') else 0);eave=b.g+FH*(b.L-1)+.35
    big=a>650 and not b.part;rs=t.get('roof:shape')
    if b.style=='shed': eave=2.5
    if ('industri' in use or 'lager' in use or kind in('industrial','retail')) and b.L==1: eave=5.2
    if kind in('church','cathedral'): eave=max(eave,9)
    if not rs:
        if b.gart: rs={'gable':'gabled'}.get(GARTNER[b.sid][3],'flat')
        elif 'lille' in roof or 'Glas' in roof or b.style=='shed' and kind!='allotment_house' and a<30: rs='flat'
        elif berg: rs='gabled'
        elif b.style in('new','m70') and 'Tegl' not in roof and 'stor' not in roof and kind not in('detached','house','terrace','allotment_house') and not(a<260 and not core): rs='flat'
        else: rs='gabled'
        o=obb(b.p)
        if rs=='gabled' and o and o[4]>19 and o[5]>.5 and b.p.area>500 : rs='mansard'
    b.rs=rs;b.pitch=math.radians({'timber':47,'old':46,'b1900':44,'func':38,'m70':27,'new':30,'gartner':36,'shed':18}[b.style])
    if 'Fibercement' in roof and b.style in('func','m70'): b.pitch=math.radians(26)
    b.rise=num(t.get('roof:height'))
    if num(t.get('height')): 
        h=num(t['height']);o=obb(b.p);ri=b.rise if b.rise is not None else (0 if rs=='flat' else min(h*.4,math.tan(b.pitch)*(o[4] if o else 8)/2));b.rise=ri
        eave=max(h-ri,num(t.get('min_height'),0)+.05);b.L=max(1,int(round(eave/3.3)));b.fh=b.g=(eave-.35)/b.L if eave>3 else eave
    b.minh=num(t.get('min_height'),0);b.eave=eave
    wc,rc=hexc(t.get('building:colour')),hexc(t.get('roof:colour'))
    if parent is not None: wc=wc or hexc(parent.t.get('building:colour'));rc=rc or hexc(parent.t.get('roof:colour'))
    brick='Mursten' in wall or t.get('building:material')=='brick'
    b.wm='brick'
    if b.style in('timber','old'): b.wm='plaster'; 
    elif b.style=='b1900' and r.random()<(.45 if core else .2): b.wm='plaster'
    elif 'Træ' in wall: b.wm='wood'
    elif 'Beton' in wall or 'beton' in wall: b.wm='concrete'
    elif 'Metal' in wall: b.wm='cladding'
    elif b.style=='shed' and not brick: b.wm='wood'
    b.wc=wc or (r.choice(PLASTER) if b.wm=='plaster' else r.choice(BRICK if b.style!='func' else BRICK[2:5]) if b.wm=='brick' else r.choice([(118,92,70),(84,78,72),(140,60,50),(70,90,84)]) if b.wm=='wood' else (196,192,186) if b.wm=='concrete' else (130,136,140))
    if b.gart: b.wc=gartner.TREK_TINT.get(b.sid) or GT[GARTNER[b.sid][1]];b.wm='brick'
    b.rm='tile' if 'egl' in roof or b.style in('timber','old') or not roof and b.style in('b1900','func') else 'slate' if 'Fiber' in roof else 'copper' if t.get('roof:material')=='copper' else 'metalroof' if 'Metal' in roof else 'felt'
    if t.get('roof:material')=='roof_tiles': b.rm='tile'
    if t.get('roof:material')=='glass': b.rm='glassroof'
    if rs=='flat' or b.rm=='felt' and False: b.rm='felt' if b.rm!='copper' else 'copper'
    if b.gart and rs=='gabled': b.rm='tile';rc=rc or (88,78,76)
    b.rc=rc or {'tile':r.choice([(190,98,66),(178,86,58),(200,110,74),(150,84,66)]),'slate':r.choice([(110,112,116),(128,126,124),(92,90,92)]),'copper':(130,170,150),'metalroof':(120,126,130),'felt':r.choice([(88,88,90),(104,102,100)]),'glassroof':(170,190,196)}[b.rm]
    if berg: b.rm='tile';b.pitch=math.radians(38);b.rc=(170,92,68)
    b.core=core;b.sacral=(parent or b).t.get('building') in('church','cathedral');landmarks.override(b,parent)
    if b.wm=='brick' and not b.gart: b.wc=tuple(int(.68*v+.32*w) for v,w in zip(b.wc,(226,182,150))) # fired clay is lighter and less red than the map colours
from surfaces import CORE as CORE_P
# ---------- roofs as minimum of planes ----------
def planes_for(p,rs,rise,pitch,axis=None):
    """planes (a,b,c): h=a*x+b*y+c above eave"""
    o=obb(p)
    if not o or rs in('flat',): return [(0,0,0)]
    c,u,v,L,W,_=o
    if axis is not None:
        u=axis;v=np.array([-u[1],u[0]]);q=np.array(p.exterior.coords);a,bb=q@u,q@v;L,W=np.ptp(a),np.ptp(bb);c=u*(a.max()+a.min())/2+v*(bb.max()+bb.min())/2
    k=math.tan(pitch) if rise is None else rise/(W/2)
    def pl(d,half,kk): return(-d[0]*kk,-d[1]*kk,kk*(half+d@c))
    side=[pl(v,W/2,k),pl(-v,W/2,k)]
    cap=[(0,0,7.0)] if k*W/2>8 and rise is None else []
    if rs in('gabled','gambrel','round','saltbox'): return side+cap
    if rs=='hipped': return side+[pl(u,L/2,k),pl(-u,L/2,k)]+cap
    if rs=='half-hipped': s=1.6;return side+[pl(u,L/2+k*W*.28/s,s),pl(-u,L/2+k*W*.28/s,s)]
    if rs=='mansard':
        top=min(rise or 99,4.2);s=1.3;return [pl(d,h,s) for d,h in((v,W/2),(-v,W/2),(u,L/2),(-u,L/2))]+[(0,0,top)]
    if rs=='skillion': h=rise if rise is not None else math.tan(.12)*W;kk=h/W;return[(v[0]*kk,v[1]*kk,kk*(W/2-v@c))]
    if rs in('pyramidal','dome','onion'):
        q=np.array(p.exterior.coords)[:-1];cc=np.array(p.centroid.coords[0]);h=rise or 4;R=[]
        for a,b in zip(q,np.roll(q,-1,0)):
            d=unit(b-a);n=np.array([d[1],-d[0]]);ds=(a-cc)@n
            if ds>.2: R.append((-n[0]*h/ds,-n[1]*h/ds,h*(1+(cc@n)/ds)))
        return R
    return side
def hp(P,x): return min(a*x[0]+b*x[1]+c for a,b,c in P)
def halfclip(p,a,b,c):
    """keep a*x+b*y+c<=0"""
    n=math.hypot(a,b)
    if n<1e-9: return p if c<=1e-9 else Polygon()
    a,b,c=a/n,b/n,c/n;cx,cy=p.centroid.x,p.centroid.y;d=a*cx+b*cy+c;o=np.array([cx-a*d,cy-b*d]);t=np.array([-b,a]);R=500;n=np.array([a,b])
    return p.intersection(Polygon([o-t*R,o+t*R,o+t*R-n*R,o-t*R-n*R]))
def regions(p,P):
    for i,(a,b,c) in enumerate(P):
        q=p
        for j,(d,e,f) in enumerate(P):
            if j!=i:
                if abs(a-d)<1e-9 and abs(b-e)<1e-9 and abs(c-f)<1e-9:
                    if j<i: q=Polygon()
                else: q=halfclip(q,a-d,b-e,c-f)
            if q.is_empty: break
        for k in polys(q):
            if k.area>.01: yield k,(a,b,c)
def split(p,depth=0):
    """cut a rectilinear-ish polygon into near rectangles at reflex corners"""
    o=obb(p)
    if not o or o[5]>.86 or p.area<30 or depth>6: return [p]
    c=np.array(shapely.geometry.polygon.orient(p,1).exterior.coords)[:-1];best=None
    for i in range(len(c)):
        a,b,d=c[i-1],c[i],c[(i+1)%len(c)];e,f=b-a,d-b
        if e[0]*f[1]-e[1]*f[0]>-.15*np.linalg.norm(e)*np.linalg.norm(f): continue
        for dr in(unit(e),-unit(f)):
            l=LineString([b+dr*.02,b+dr*200]).intersection(p)
            l=l if l.geom_type=='LineString' else min(getattr(l,'geoms',[l]),key=lambda g:g.distance(Point(b)))
            if l.is_empty or l.length<.5: continue
            if best is None or l.length<best[0]: best=(l.length,b-dr*.05,b+dr*(l.length+.1))
    if not best: return [p]
    r=[q for q in polys(shapely.ops.split(p,LineString(best[1:]))) if q.area>1]
    return [s for q in r for s in split(q,depth+1)] if len(r)>1 else [p]
def roof_pieces(b,street):
    p=b.p
    if b.rs in('flat','skillion','pyramidal','dome','onion') or b.part: 
        ax=None;o=obb(p)
        if b.t.get('roof:orientation')=='across' and o: ax=o[2]
        d=num(b.t.get('roof:direction'))
        P=planes_for(p,b.rs,b.rise,b.pitch,ax)
        if b.rs=='skillion' and d is not None and b.rise:
            v=np.array([math.sin(math.radians(d)),math.cos(math.radians(d))]);s=np.array(p.exterior.coords)@v;k=b.rise/max(np.ptp(s),.1);P=[(-v[0]*k,-v[1]*k,k*s.max())]
        return [(p,P)]
    if b.rs=='mansard':
        return [(q,planes_for(q,'mansard',None,b.pitch)) for q in (split(p) if obb(p)[5]<.8 else [p])]
    ps=split(p.simplify(.25));out=[]
    for q in ps:
        o=obb(q);ax=o[1]
        if len(ps)==1 and b.core and street is not None and o[3]/o[4]<1.9 and o[5]>.7: # old town house: ridge along the street
            s=street if abs(street@o[1])>.7 else np.array([-street[1],street[0]]);ax=o[1] if abs(o[1]@street)>.7 else o[2]
        rs=b.rs
        if rs=='gabled' and o[3]/max(o[4],.1)<1.15 and len(ps)>1: rs='hipped'
        P=planes_for(q,rs,min(b.rise or 99,7.5) if b.rise else None,b.pitch,ax)
        ext=q
        if len(ps)>1 and rs=='gabled':
            for r in ps:
                if r is q or r.distance(q)>.1: continue
                sh=q.buffer(.05).intersection(r.buffer(.05)).minimum_rotated_rectangle;so=obb(sh) if sh.geom_type=='Polygon' else None
                if so and abs(so[1]@ax)<.5: # wing end meets neighbour
                    w=obb(r)[4]/2;s=1 if (np.array(r.centroid.coords[0])-np.array(q.centroid.coords[0]))@ax>0 else -1;qq=np.array(q.exterior.coords);v=np.array([-ax[1],ax[0]])
                    e=(qq@ax).max() if s>0 else (qq@ax).min();lo,hi=(qq@v).min(),(qq@v).max()
                    ext=unary_union([ext,Polygon([ax*(e-s*.1)+v*lo,ax*(e-s*.1)+v*hi,ax*(e+s*w)+v*hi,ax*(e+s*w)+v*lo]).intersection(p)]).buffer(0)
        ext=max(polys(ext),key=lambda g:g.area);out.append((ext,P))
    return out
# ---------- main builder ----------
class Builder:
    def __init__(s,osm,ground):
        s.bs=load(osm,ground);s.tree=STRtree([b.p for b in s.bs]);s.win=[];s.signs=[];s.g=ground
        W=[w for w in ground.ways if w['h'] not in('steps','corridor')];s.ways=W;s.wt=STRtree([w['l'] for w in W])
        s.shops=[];s.passages=[LineString(o['g']) for o in osm if o['t'].get('tunnel')=='building_passage' and 'g' in o and num(o['t'].get('layer'),0)>=0]
        for w in W: # any other path drawn through a building becomes a gateway
            if 'tunnel' in w['t'] or num(w['t'].get('layer'),0)<0 or w['t'].get('indoor')=='yes': continue
            for i in s.tree.query(w['l'],predicate='intersects'):
                g=w['l'].intersection(s.bs[i].p)
                for l in ([g] if g.geom_type=='LineString' else list(getattr(g,'geoms',[]))):
                    if l.geom_type=='LineString' and .5<l.length<32:
                        c=np.array(l.coords);c[0]-=unit(c[1]-c[0])*.9;c[-1]+=unit(c[-1]-c[-2])*.9;s.passages.append(LineString(c))
        for o in osm:
            t=o['t']
            if t.get('name') and ('shop' in t or t.get('amenity') in('restaurant','cafe','fast_food','bar','pub','bank','pharmacy','ice_cream','nightclub') or t.get('tourism') in('hotel',)):
                if 'p' in o: s.shops.append((o['p'],t))
                elif 'g' in o: s.shops.append((tuple(o['g'].mean(0)),t))
        s.shopof={}
        for q,t in s.shops:
            i=s.tree.nearest(Point(q))
            if s.bs[i].p.distance(Point(q))<8: s.shopof.setdefault(id(s.bs[i]),[]).append((q,t))
    def neighbour(s,b,p):
        return [s.bs[i] for i in s.tree.query(Point(p),predicate='within') if s.bs[i] is not b and s.bs[i] is not getattr(b,'parent',None)]
    def street(s,p,n,maxd=16):
        """distance to the way in front of a wall point"""
        q=LineString([p+n*.3,p+n*maxd]);r=maxd
        for i in s.wt.query(q,predicate='intersects'): r=min(r,s.ways[i]['l'].distance(Point(p)))
        return r
    def build(s,b,M,hero):
        """M: Mesh of the tile; hero: real openings, otherwise shader windows"""
        if b.id in landmarks.CUSTOM: landmarks.CUSTOM[b.id](s,b,M,hero);return
        if gartner.build(s,b,M,hero): return
        if b.gart and hero: b.gb=[]
        if b.parts and b.covered>.55:
            lo=b.p.difference(unary_union([k.p for k in b.parts]).buffer(.05))
            for k in b.parts: s.one(k,M,hero)
            for q in polys(lo.buffer(-.3).buffer(.3,join_style='mitre')):
                if q.area>12:
                    import copy;c=copy.copy(b);c.p=shapely.geometry.polygon.orient(q.simplify(.1),1);c.parts=[];s.one(c,M,hero)
            return
        for k in b.parts:
            if k.p.area<b.p.area: s.one(k,M,hero)
        s.one(b,M,hero)
        if b.gart and hero and b.sid in TREK: gartner.corners(s,b,M)
    def one(s,b,M,hero):
        r=rng(b.id+b.p.area.__int__());p=b.p;z0=b.z-.4 if b.minh==0 else b.z+b.minh;E=b.z+b.eave
        xy=np.array(p.exterior.coords);edges=[]
        for a,c in zip(xy,xy[1:]):
            L=np.linalg.norm(c-a)
            if L<.05: continue
            d=(c-a)/L;n=np.array([d[1],-d[0]]);m=(a+c)/2;nb=[k for o in((.2,.5,.8) if L>6 else (.5,)) for k in s.neighbour(b,a+d*L*o+n*.35)];e=dict(a=a,b=c,d=d,n=n,L=L,nb=nb,st=99)
            if hero and not nb and L>1.5: e['st']=s.street(m,n)
            edges.append(e)
        fr=min((e for e in edges if e['L']>3),key=lambda e:(e['st'],-e['L']),default=None);b.front=fr
        street=fr['d'] if fr and fr['st']<16 else None
        pcs=roof_pieces(b,street)
        oth=[s.bs[i].p for i in s.tree.query(p.buffer(1)) if s.bs[i] is not b and s.bs[i] is not getattr(b,'parent',None)]
        flat=b.rs=='flat' ;ov=0 if flat or b.part and b.minh>0 else .28
        s.roof(b,M,pcs,E,ov,oth,flat,hero,r)
        H=lambda x:max([max(0,hp(P,x)) for q,P in pcs if q.distance(Point(x))<.12] or [0])
        for i,e in enumerate(edges): s.wall(b,M,e,i,z0,E,H,pcs,hero,r,flat)
        for ring in p.interiors:
            q=np.array(ring.coords)
            if ring.is_ccw: q=q[::-1]
            for a,c in zip(q,q[1:]):
                L=np.linalg.norm(c-a)
                if L>.05: d=(c-a)/L;s.wall(b,M,dict(a=a,b=c,d=d,n=np.array([d[1],-d[0]]),L=L,nb=[],st=99,court=True),99,z0,E,H,pcs,hero,r,flat)
        if b.minh>0:
            v,f=tri(p);M.add(b.wm,np.c_[v,np.full(len(v),z0)],f[:,::-1],v,b.wc)
    def roof(s,b,M,pcs,E,ov,oth,flat,hero,r):
        oth=unary_union(oth) if oth else Polygon()
        if flat and b.style=='gartner': gartner.roof(s,b,M,E,hero);return
        if flat:
            M.flat('felt' if b.rm!='copper' else 'copper',b.p,E,b.rc)
            if b.style=='shed' or b.minh>0: return
            # parapet
            inner=b.p.buffer(-.3,join_style='mitre');ring=b.p.difference(inner);ph=.45 if b.style!='gartner' else .3;b.par=ph
            for q in polys(ring): M.flat('metal',q,E+ph,(70,72,74) if b.style in('new','gartner') else (150,148,144))
            for q in polys(inner):
                c=np.array(q.exterior.coords)
                for a,d in zip(c,c[1:]): M.quad('felt',(*d,E),(*a,E),(*a,E+ph),(*d,E+ph),b.rc)
            if hero or b.p.area>300:
                o=obb(b.p)
                for k in range(min(6,int(b.p.area/160)+(1 if b.p.area>80 else 0))):
                    for _ in range(6):
                        q=o[0]+o[1]*(r.random()-.5)*o[3]*.8+o[2]*(r.random()-.5)*o[4]*.6
                        sx,sy,h=(4,2.6,2.3) if k==0 and b.L>2 else (r.uniform(.8,2.4),r.uniform(.7,1.6),r.uniform(.5,1.2))
                        if b.p.contains(Point(q).buffer(max(sx,sy)/2+.6)): M.box('cladding',q,o[1],o[2],sx,sy,E,E+h,(150,154,156));break
            return
        for q,P in pcs:
            R=q
            if ov:
                R=q.buffer(ov,join_style='mitre');
                if len(pcs)>1: R=R.difference(b.p.difference(q)) if R.area<1e5 else q
                R=R.difference(oth) if not oth.is_empty else R
            for g in polys(R):
                for k,(a,bb,c) in regions(g,P):
                    v,f=tri(k);h=a*v[:,0]+bb*v[:,1]+c;sl=math.hypot(a,bb)
                    d=np.array([-a,-bb])/sl if sl>1e-6 else np.array([0,1.]);t=np.array([d[1],-d[0]]);uv=np.c_[v@t,-(v@d)*math.sqrt(1+sl*sl)]
                    mat=b.rm if sl<3 else b.wm
                    M.add(mat,np.c_[v,E+h],f,uv,b.rc)
                    if ov and hero: M.add('wood',np.c_[v,E+h-.14],f[:,::-1],v,(225,220,210))
                if ov:
                    c=np.array(g.exterior.coords);c=np.array(shapely.segmentize(LineString(c),1.5).coords) if hero else c
                    for a,d in zip(c,c[1:]):
                        ha,hd=E+hp(P,a),E+hp(P,d)
                        if b.p.buffer(-.02).contains(Point((a+d)/2)): continue
                        M.quad('wood',(*a,ha-.15),(*d,hd-.15),(*d,hd),(*a,ha),(215,210,200) if b.style!='func' else (90,84,78))
            # ridge tiles, chimneys, dormers
            if len(P)>=2 and b.rs in('gabled','half-hipped','hipped') and not (b.part and b.minh>0) and b.style!='shed':
                o=obb(q);v2=np.array([-P[0][0],-P[0][1]]);v2=unit(v2);ax=np.array([-v2[1],v2[0]]);c=np.array(q.centroid.coords[0]);qq=np.array(q.exterior.coords);lo,hi=(qq@ax).min(),(qq@ax).max();sl=math.hypot(P[0][0],P[0][1])
                # ridge position on v2
                rv=(P[0][2]-P[1][2])/(2*sl) ;rh=P[0][2]-sl*rv
                mk=lambda u:ax*u+v2*rv
                if hero and b.rs=='gabled' and b.rm=='tile': M.box(b.rm,(mk(lo)+mk(hi))/2,ax,v2,hi-lo,.22,E+rh-.05,E+rh+.09,tuple(x*.9 for x in b.rc))
                if b.style in('old','timber','b1900','func') and hi-lo>5:
                    for k in range(1 if hi-lo<14 else 2 if hi-lo<26 else 3):
                        u=lo+(hi-lo)*((k+.5)/(1 if hi-lo<14 else 2 if hi-lo<26 else 3)+r.uniform(-.08,.08));cc=mk(u)+v2*r.choice([-.5,.5,0])
                        if q.contains(Point(cc)):
                            M.box('brick',cc,ax,v2,.75,.55,E+rh-1.2,E+rh+1.05,(165,92,70));M.box('brick',cc,ax,v2,.87,.67,E+rh+.85,E+rh+1.0,(150,84,66))
                            if hero:
                                for dd in(-.17,.17): M.box('tile',cc+ax*dd,ax,v2,.2,.2,E+rh+1.05,E+rh+1.35,(170,95,70))
                W=np.ptp(qq@v2);top=sl*W/2
                if hero and top>3.1 and b.style in('old','timber','b1900','func') and hi-lo>6 and b.t.get('building') not in('church','cathedral'):
                    n=int((hi-lo)/3.4);sk=r.random()<.35
                    for sg,pl in((1,P[0]),(-1,P[1])):
                        for k in range(n):
                            if (k+(b.id%2))%2 and n>3: continue
                            u=lo+(hi-lo)*(k+.5)/n;vv=rv+sg*(top*.72)/sl;w0=ax*u+v2*(rv*0+vv)
                            if not q.contains(Point(w0).buffer(.7)): continue
                            s.dormer(b,M,ax*sg,v2*sg,w0,E,pl,sk)
    def dormer(s,b,M,ax,n,c,E,P,sky):
        """c: point on roof where the dormer face stands; n: outward (down slope)"""
        sl=math.hypot(P[0],P[1]);h0=E+P[0]*c[0]+P[1]*c[1]+P[2];t=np.array([-n[1],n[0]])
        if sky: # roof window flush with slope
            up=-n;L=math.sqrt(1+sl*sl);a,bb=c-t*.4,c+t*.4;dz=1.1*sl/L;dd=up*1.1/L;o=.07
            M.quad('glassroof',(*(a),h0+o),(*(bb),h0+o),(*(bb+dd),h0+dz+o),(*(a+dd),h0+dz+o),(70,84,96))
            for e0,e1 in((a,a+dd),(bb,bb+dd)): M.quad('metal',(*(e0-t*.05),h0+o+.02),(*(e0+t*.05),h0+o+.02),(*(e1+t*.05),h0+dz+o+.02),(*(e1-t*.05),h0+dz+o+.02),(60,62,64))
            return
        w,h=1.3,1.45;dep=(h+.45)/sl;a,bb=c-t*w/2,c+t*w/2;z1=h0+h
        M.quad('plaster' if b.wm=='plaster' else 'wood',(*a,h0-.05),(*bb,h0-.05),(*bb,z1),(*a,z1),(235,232,224))
        for q,f in((a,False),(bb,True)):
            k=q-n*(h/sl);tr=[(*q,h0),(*q,z1),(*k,z1)];M.add('slate',tr,[(0,1,2)] if not f else [(0,2,1)],[(0,0),(0,h),(h/sl,h)],(120,120,122))
        rg=.5;q0,q1=c+n*.15,c-n*dep
        for sg in(-1,1):
            e0,e1=q0+t*sg*(w/2+.12),q1+t*sg*(w/2+.12);P4=[(*e0,z1-.08),(*e1,z1-.08),(*q1,z1+rg),(*q0,z1+rg)]
            M.quad(b.rm,*(P4 if sg<0 else P4[::-1]),b.rc) if False else M.add(b.rm,P4,[(0,2,1),(0,3,2)] if sg<0 else [(0,1,2),(0,2,3)],[(0,0),(dep,0),(dep,.8),(0,.8)],b.rc)
        M.add('plaster',[(*(a+n*.01),z1),(*(bb+n*.01),z1),(*(c+n*.01),z1+rg-.05)],[(0,1,2)],[(0,0),(1,0),(.5,1)],(235,232,224))
        s.addwin(c+n*.03,h0+.2,n,.95,1.1,PANED,(245,243,236),r=b.id)
    def addwin(s,p,z,n,w,h,ty,col,r=0):
        s.win.append((p[0],p[1],z,n[0],n[1],w,h,ty,*col,(hash((round(p[0]*3),round(p[1]*3),round(z*3),r))%1000)/1000))
    # ---------- walls ----------
    def wall(s,b,M,e,idx,z0,E,H,pcs,hero,r,flat):
        a,d,n,L=e['a'],e['d'],e['n'],e['L'];top=E+(getattr(b,'par',0) if flat else 0);mat,col=b.wm,b.wc
        if b.style=='gartner' and b.L<=3 and L>12: pass
        pt=lambda x,z,o=0:(*(a+d*x+n*o),z)
        nbtop=min([k.z+k.eave for k in e['nb']],default=None) if e['nb'] else None
        # gable/profile part above eave
        if not flat:
            ts={0,L}
            for q,P in pcs:
                for i in range(len(P)):
                    for j in range(i):
                        A,Bq,C=[P[i][k]-P[j][k] for k in range(3)];f0=A*a[0]+Bq*a[1]+C;f1=A*d[0]+Bq*d[1]
                        if abs(f1)>1e-9 and .02<-f0/f1<L-.02: ts.add(-f0/f1)
            ts=sorted(ts);hs=[H(a+d*min(max(t,.03),L-.03)) for t in ts];hs=[h if h>.05 else 0 for h in hs]
            if max(hs)>.15:
                poly=Polygon([(0,0),(L,0)]+[(t,h) for t,h in zip(ts[::-1],hs[::-1]) ]).buffer(0);gm,gc=(mat,col)
                if b.style=='func' and False: gm='wood'
                for g in polys(poly):
                    v,f=tri(g);P3=np.array([pt(x,E+y) for x,y in v]);M.add(gm,P3,f,np.c_[v[:,0],v[:,1]+E],gc)
                gh=max(hs)
                if hero and not e['nb'] and gh>3 and b.minh==0 and b.t.get('building') not in('church','cathedral') and b.style not in('shed',):
                    tm=ts[hs.index(gh)];k=1 if gh<4.5 else 2
                    for x in([tm] if k==1 else [tm-1.1,tm+1.1]):
                        if .8<x<L-.8: s.addwin(a+d*x+n*.02,E+.7,n,.95,1.3,PANED if b.style in('old','timber') else DANNE if b.style=='b1900' else SQUARE,(244,242,236));M.box('granite',a+d*x+n*.04,d,n,1.15,.14,E+.62,E+.69,(200,196,188))
                if hero and b.style=='timber' and gh>1.5 and not e['nb']:
                    for t in np.arange(1,L,1.25): 
                        hh=np.interp(t,ts,hs)
                        if hh>.3: M.box('wood',a+d*t+n*.02,d,n,.16,.05,E,E+hh-.05,b.beam)
                    M.box('wood',(a+a+d*L)/2+n*.02,d,n,L,.06,E-.1,E+.1,b.beam)
        if e['nb'] and nbtop>=E-.6 or L<.35 : 
            if not e['nb'] or nbtop<E+3: M.quad(mat,pt(0,z0),pt(L,z0),pt(L,top),pt(0,top),col,[(0,z0),(L,z0),(L,top),(0,top)])
            return
        if not hero:
            plain=b.style=='shed' or L<2.2 or e['nb'] or b.minh>0
            if plain: M.quad(mat,pt(0,z0),pt(L,z0),pt(L,top),pt(0,top),col,[(0,z0),(L,z0),(L,top),(0,top)]);return
            nb=max(1,round(L/{'timber':1.9,'old':2.2,'b1900':2.3,'func':3.0,'m70':3.2,'new':2.9,'gartner':3}[b.style]));zb=b.z;h=E-zb
            M.quad(mat,pt(0,z0),pt(L,z0),pt(L,zb),pt(0,zb),tuple(c*.8 for c in col))
            M.quad(mat+'_w',pt(0,zb),pt(L,zb),pt(L,E),pt(0,E),col,[(0,zb),(L,zb),(L,E),(0,E)],uv1=[(0,0),(nb,0),(nb,b.L),(0,b.L)])
            if top>E: M.quad(mat,pt(0,E),pt(L,E),pt(L,top),pt(0,top),col)
            return
        ps=[]
        for l in s.passages:
            X=LineString([a,a+d*L]).intersection(l)
            if X.geom_type=='Point' and not X.is_empty: ps.append((np.array(X.coords[0])-a)@d)
        for x in sorted(ps):
            w=min(1.9,L/2-.1);x=min(max(x,w+.05),L-w-.05);hh=min(3.3,E-b.z-.5)
            if x-w<.2 and L-x-w<.2 or L>2*w+.3:
                k=dict(e);k.update(b=a+d*(x-w),L=x-w);k2=dict(e);k2.update(a=a+d*(x+w),L=L-x-w)
                for q in(k,k2):
                    if q['L']>.3: s.wall_sub(b,M,q,z0,E,top,r)
                M.quad(mat,pt(x-w,b.z+hh),pt(x+w,b.z+hh),pt(x+w,top),pt(x-w,top),col,[(x-w,b.z+hh),(x+w,b.z+hh),(x+w,top),(x-w,top)]);s.reveal(M,pt,mat,col,x-w,x+w,b.z-.3,b.z+hh,6);return
        s.hero_wall(b,M,e,z0,E,top,r,pt,nbtop)
    def wall_sub(s,b,M,e,z0,E,top,r):
        a,d,n=e['a'],e['d'],e['n'];s.hero_wall(b,M,e,z0,E,top,r,lambda x,z,o=0:(*(a+d*x+n*o),z),None)
    def hero_wall(s,b,M,e,z0,E,top,r,pt,nbtop):
        a,d,n,L,st=e['a'],e['d'],e['n'],e['L'],b.style;mat,col=b.wm,b.wc;front=e is b.front or e['st']<9;G=b.z
        if st=='gartner': gartner.wall(s,b,M,e,z0,E,top);return
        R=rng(b.id*31+int(a[0]*10)+int(a[1]*10));church=b.t.get('building') in('church','cathedral') or b.part and getattr(b,'parent',None) is not None and b.parent.t.get('building') in('church','cathedral')
        q=lambda x0,x1,y0,y1,m=mat,c=col:M.quad(m,pt(x0,y0),pt(x1,y0),pt(x1,y1),pt(x0,y1),c,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]) if x1-x0>.005 and y1-y0>.005 else None
        gz=float(dtm(*(a+d*L/2+n*.5)))
        if b.minh>0 or st=='shed' or e['nb']: 
            q(0,L,z0,top)
            if st=='shed' and L>2.2 and front: s.addwin(a+d*L*.5+n*.02,G+.1,n,min(2.4,L-.6),2.05,GARAGE,(225,222,214))
            return
        cfg={ # bay, win w, win h, sill, type, frame, recess
         'timber':(1.9,.95,1.15,.75,PANED,(240,238,230),.05),'old':(2.15,1.0,1.45,.8,PANED,(244,242,236),.1),'b1900':(2.25,1.1,1.85,.8,DANNE,(244,243,238),.14),
         'func':(3.1,1.75,1.4,.85,SQUARE,(236,234,228),.12),'m70':(3.0,2.1,1.5,.85,SQUARE,(70,64,60),.12),'new':(2.7,1.5,2.05,.35,TALL,(44,46,50),.2),'gartner':(2.9,1.45,2.15,.25,TALL,(40,42,46),.2)}[st]
        cfg=getattr(b,'cfg',None) or cfg;raad=getattr(b,'raad',False);plain=getattr(b,'plain',False)
        bay,ww,wh,sill,ty,fc,rec=cfg
        if st in('old','timber') and not plain: fc=rng(b.id+5).choice([(244,242,236),(244,242,236),(52,84,70),(120,48,42),(70,96,112)])
        if church:
            nb=max(1,int(L/4.2));gy=G+min(3.2,b.eave*.3);gh=min((E-gy)*.72,9)
            q(0,L,z0,G+.9,'granite',(176,170,160))
            x=0
            for k in range(nb if L>2.6 and b.eave>4 else 0):
                c=L*(k+.5)/nb;w=min(1.7,L/nb*.45);q(x,c-w/2,G+.9,top);q(c-w/2,c+w/2,G+.9,gy);q(c-w/2,c+w/2,gy+gh,top);s.reveal(M,pt,mat,tuple(v*.92 for v in col),c-w/2,c+w/2,gy,gy+gh,.35);s.addwin(a+d*c-n*.33,gy,n,w,gh,GOTHIC,(210,205,196));x=c+w/2
                s.arch(M,pt,mat,col,c,w,gy+gh)
                if k<nb and nb>1: M.box('brick',a+d*(L*k/nb)+n*.35,d,n,.75,.9,z0,G+b.eave*.72,tuple(v*.97 for v in col));
            q(x,L,G+.9,top)
            M.box(mat,a+d*L/2+n*.08,d,n,L,.3,E-.5,E-.05,tuple(v*.95 for v in col));return
        nb=max(1,round(L/bay)) if L>1.5 else 0
        if L<1.5: q(0,L,z0,top);return
        shops=[(t,x) for pp,t in s.shopof.get(id(getattr(b,'parent',b)),[]) for x in [(np.array(pp)-a)@d] if -2<x<L+2]
        if plain or raad: shops=[]
        # which shops belong to this wall: nearest front edge
        shop=front and bool(shops) and e['st']<12 and st!='gartner' or front and b.core and b.L>=2 and e['st']<8 and st in('b1900','m70','new','func') and not plain and not raad and R.random()<.55 and L>4 and st!='timber'
        if st=='gartner': shop=b.sid in(116964,349630) and front and L>20 and bool(shops or b.sid==116964)
        cs=[L*(k+.5)/nb for k in range(nb)];doorbay=nb//2 if nb<8 else None
        doors=set() if not front and not(st=='gartner') else {nb//2} if nb<9 else {k for k in range(nb) if k%6==3}
        row=st=='gartner' and b.sid in ROWS
        if row: unitn=max(1,round(L/5.6));doors={int((k+.3)*nb/unitn) for k in range(unitn)} if L>12 else set()
        y=G;x_wins=[]
        q(0,L,z0,G+.02)
        plh=.45 if st in('old','b1900','func') else .25
        for fl in range(b.L):
            f0=y;f1=min(y+(b.g if fl==0 else b.fh),E) if fl<b.L-1 else E;x=0
            for k,c in enumerate(cs):
                w,h,sy,t,rc=ww,wh,sill,ty,rec;maxw=L/nb-.25;fcol=fc
                if fl==0 and k in doors: 
                    w,h,sy,t=(1.05,2.15,.12,DOOR) if st in('old','timber','b1900','func') else (1.3,2.3,.05,GDOOR);rc=.18
                    if st in('b1900',) and b.core and not shop: w,h=1.3,2.7
                    fcol=R.choice([(60,84,72),(110,44,38),(46,58,84),(92,70,50),(40,40,42)]) if t==DOOR else fc
                elif fl==0 and shop: w,h,sy,t,rc=min(L/nb-.35,3.2),min(b.g-.75,2.7),.35,SHOP,.25;fcol=(38,40,42) if R.random()<.7 else (70,52,40)
                elif st=='m70' and (b.id%3)==0: w=maxw
                elif st in('new','gartner') and (k*7+fl*3+b.id)%4==0 and not row: w=.85
                elif st=='gartner' and row: w=1.3 if (k+fl)%2 else .9
                elif st=='new' and (k+b.id)%5==0: w=2.0
                w=min(w,maxw,L-.3);h=min(h,f1-f0-sy-.2)
                if h<.5: continue
                x0,x1,y0,y1=c-w/2,c+w/2,f0+sy,f0+sy+h
                if raad and t==GOTHIC: s.arch(M,pt,mat,col,c,w,y1)
                if st=='old' and mat=='plaster' and t in(PANED,DOOR) and not plain:
                    sc=(238,235,226) if sum(col)<600 else (212,206,192)
                    for u0,u1,v0,v1 in((x0-.11,x0,y0,y1+.11),(x1,x1+.11,y0,y1+.11),(x0,x1,y1,y1+.11)): M.box('plaster',a+d*(u0+u1)/2+n*.012,d,n,u1-u0,.03,v0,v1,sc)
                q(x,x0,f0,f1);q(x0,x1,f0,y0);q(x0,x1,y1,f1);s.reveal(M,pt,mat,tuple(v*.9 for v in col) if mat!='plaster' else tuple(min(255,v*1.03) for v in col),x0,x1,y0,y1,rc)
                s.addwin(a+d*c-n*(rc-.02),y0,n,w,h,t,fcol,b.id);x=x1
                if t not in(DOOR,GDOOR,SHOP):
                    if st in('old','b1900','func','timber'): M.box('granite' if st!='timber' else 'wood',a+d*c+n*.03,d,n,w+.14,.16,y0-.07,y0,(206,202,194) if st!='timber' else b.beam)
                    elif st in('new','gartner','m70'): M.box('metal',a+d*c+n*.01,d,n,w+.02,.1,y0-.03,y0,(70,72,74))
                    if st=='b1900' and mat=='plaster' : M.box('plaster',a+d*c+n*.04,d,n,w+.3,.14,y1+.1,y1+.22,tuple(min(255,v*1.08+8) for v in col))
                    elif st in('b1900','func') and mat=='brick': M.quad('brick',pt(x0-.1,y1,.012),pt(x1+.1,y1,.012),pt(x1+.1,y1+.24,.012),pt(x0-.1,y1+.24,.012),tuple(v*.82 for v in col),[(y1,x0),(y1,x1),(y1+.24,x1),(y1+.24,x0)])
                if t in(DOOR,GDOOR):
                    M.box('granite',a+d*c+n*.25,d,n,w+.5,.55,gz-.3,max(y0,gz+.1),(190,186,178))
                    if st=='gartner': M.box('metal',a+d*c+n*.6,d,n,w+1,1.2,y1+.15,y1+.25,(52,54,56),True)
                # balconies
                if st=='gartner' and fl>0 and not row and GARTNER[b.sid][2] and L>8 and w>1.2:
                    col_k=(k//2)%2==0 if b.sid not in TREK else k in(0,nb-1) or nb<4
                    if (k%2==b.id%2) and col_k or b.sid in TREK and k%2==0:
                        s.balcony(M,a,d,n,c,y0-.02,min(3.2,L/nb*1.15),1.55,b)
                if st in('new','m70') and fl>0 and b.t.get('building') in('apartments','residential') and not shop and L>10 and k%3==1 and not front: s.balcony(M,a,d,n,c,f0+.05,2.6,1.3,b)
            q(x,L,f0,f1);y=f1
        if top>E: q(0,L,E,top)
        if raad: # light stone bands, corbel frieze and battlements
            for z in np.arange(G+1.0,E-.8,1.15):
                x=0
                for c in cs+[None]:
                    x1=L if c is None else c-ww/2-.06
                    if x1-x>.1: M.quad('granite',pt(x,z,.012),pt(x1,z,.012),pt(x1,z+.13,.012),pt(x,z+.13,.012),(222,206,172))
                    x=0 if c is None else c+ww/2+.06
            for k in range(int(L/.62)): M.box('brick',a+d*(.31+k*.62)+n*.09,d,n,.26,.2,E-.62,E-.22,tuple(v*.92 for v in col))
            M.box('granite',a+d*L/2+n*.1,d,n,L,.24,E-.22,E-.04,(222,206,172))
            for k in range(int(L/1.5)): M.box('brick',a+d*(.75+k*1.5)-n*.14,d,n,.8,.3,top,top+.8,col);M.box('granite',a+d*(.75+k*1.5)-n*.14,d,n,.9,.4,top+.8,top+.9,(222,206,172))
        # plinth, cornice, bands, downpipes
        if st in('old','b1900','func','timber') and not shop: 
            x=0
            for k in sorted(doors)+[None]:
                x1=L if k is None else cs[k]-.6
                if x1-x>.05: M.box('granite' if st!='timber' else 'plaster',a+d*(x+x1)/2+n*.025,d,n,x1-x,.05,z0,G+plh,(122,118,114) if st!='old' else (96,92,90))
                x=cs[k]+.6 if k is not None else L
        if st in('b1900','old') : 
            cc=tuple(min(255,v*1.1+10) for v in col) if mat=='plaster' else tuple(v*.9 for v in col)
            M.box(mat,a+d*L/2+n*.07,d,n,L,.16,E-.32,E-.18,cc);M.box(mat,a+d*L/2+n*.11,d,n,L,.24,E-.18,E-.02,cc)
            if b.L>1 and st=='b1900': M.box(mat,a+d*L/2+n*.04,d,n,L,.1,G+b.g-.1,G+b.g+.08,cc)
        if st=='new' and b.L>2: M.box('concrete',a+d*L/2+n*.01,d,n,L,.05,G+b.g-.08,G+b.g+.1,(190,186,178))
        if st=='timber':
            bm=b.beam
            for zz in [G+.35]+[G+b.g+b.fh*k for k in range(b.L-1)]+[E-.12]: M.box('wood',a+d*L/2+n*.02,d,n,L,.06,zz-.09,zz+.09,bm)
            xs=sorted({0.09,L-.09}|{L*k/nb for k in range(1,nb)}|{c-ww/2-.09 for c in cs}|{c+ww/2+.09 for c in cs})
            for x in xs: M.box('wood',a+d*x+n*.02,d,n,.15,.055,G+.35,E-.1,bm)
            for zz in(G+.7,G+.75+wh+.1): M.box('wood',a+d*L/2+n*.015,d,n,L,.05,zz-.06,zz+.06,bm) if not doors else None
        if b.rs!='flat' and st!='timber':
            M.box('metal',a+d*L/2+n*.36,d,n,L,.13,E-.3,E-.2,(112,116,112),True) if not (b.front is not None and abs(d@b.front['d'])<.5) else None
            if L>4: M.box('metal',a+d*.25+n*.1,d,n,.09,.09,gz,E-.25,(112,116,112))
        if shop:
            bc=R.choice([(36,38,40),(52,44,38),(30,50,58),(96,34,30),(228,224,214),(40,62,50)]);yb=G+min(b.g-.38,3.15)
            M.box('metal',a+d*L/2+n*.05,d,n,L-.3,.12,yb,yb+.5,bc)
            used=[]
            for t,x in shops[:6]:
                x=min(max(x,1.6),L-1.6) if L>3.4 else L/2
                if any(abs(x-u)<3 for u in used): continue
                used.append(x);
                if st in('old','timber','b1900') and b.core: q0=a+d*min(x+1.9,L-.3);M.box('metal',q0+n*.45,n,d,.9,.03,yb+1.0,yb+1.03,(30,30,32));M.box('metal',q0+n*.6,n,d,.58,.05,yb+.42,yb+.97,bc)
                w=min(4.2,L-.5,.6+len(t['name'])*.26);s.signs.append([*(a+d*x+n*.13),yb+.03,*n,w,.44,t['name'],1 if sum(bc)<400 else 0]);t['_used']=1
            if R.random()<.45 and st!='new':
                ac=R.choice([(170,40,40),(40,80,60),(230,226,214),(36,60,100),(70,70,72)])
                for c in cs[::1]:
                    w=L/nb*.94
                    if cs.index(c) in doors: continue
                    M.quad('fabric',pt(c-w/2,yb-.45,1.15),pt(c+w/2,yb-.45,1.15),pt(c+w/2,yb,.12),pt(c-w/2,yb,.12),ac);M.quad('fabric',pt(c+w/2,yb-.45,1.15),pt(c-w/2,yb-.45,1.15),pt(c-w/2,yb,.12),pt(c+w/2,yb,.12),tuple(v*.6 for v in ac));M.quad('fabric',pt(c-w/2,yb-.68,1.16),pt(c+w/2,yb-.68,1.16),pt(c+w/2,yb-.45,1.15),pt(c-w/2,yb-.45,1.15),ac)
    def arch(s,M,pt,mat,col,c,w,y1):
        for sg in(-1,1):
            k=w*.866;P=Polygon([(c+sg*w/2,y1-k)]+[(c+sg*(-w/2+math.sqrt(max(w*w-(k*t)**2,0))),y1-k+k*t) for t in(.2,.4,.6,.8,1)]+[(c+sg*w/2,y1)])
            if P.is_valid: v,f=tri(P);M.add(mat,np.array([pt(*q) for q in v]),f,v,col)
    def reveal(s,M,pt,mat,col,x0,x1,y0,y1,r):
        M.quad(mat,pt(x0,y0),pt(x0,y0,-r),pt(x0,y1,-r),pt(x0,y1),col);M.quad(mat,pt(x1,y0,-r),pt(x1,y0),pt(x1,y1),pt(x1,y1,-r),col)
        M.quad(mat,pt(x0,y1,-r),pt(x1,y1,-r),pt(x1,y1),pt(x0,y1),tuple(v*.8 for v in col));M.quad(mat,pt(x0,y0),pt(x1,y0),pt(x1,y0,-r),pt(x0,y0,-r),col)
    def balcony(s,M,a,d,n,c,z,w,dp,b):
        m=a+d*c+n*dp/2;glass=b.id%2==0;M.box('concrete',m,d,n,w,dp,z-.2,z,(186,184,180),True);rc=(50,52,55)
        for p0,dr,l in((a+d*c+n*(dp-.04),d,w),(a+d*(c-w/2+.04)+n*dp/2,n,dp),(a+d*(c+w/2-.04)+n*dp/2,n,dp)):
            o=np.array([-dr[1],dr[0]]);M.box('metal',p0,dr,o,l,.05,z+1.05,z+1.1,rc,True)
            if glass: M.quad('railglass',(*(p0-dr*l/2),z+.05),(*(p0+dr*l/2),z+.05),(*(p0+dr*l/2),z+1.04),(*(p0-dr*l/2),z+1.04),(150,175,180))
            else:
                M.box('metal',p0,dr,o,l,.03,z+.08,z+.11,rc)
                for k in range(int(l/.13)+1): 
                    q=p0+dr*(-l/2+k*.13);M.quad('metal',(*(q-dr*.008),z+.05),(*(q+dr*.008),z+.05),(*(q+dr*.008),z+1.06),(*(q-dr*.008),z+1.06),rc);M.quad('metal',(*(q+dr*.008),z+.05),(*(q-dr*.008),z+.05),(*(q-dr*.008),z+1.06),(*(q+dr*.008),z+1.06),rc)
def idx0(b): return b.style in('old','timber')
ROWS={349634,349635,349636,349637,349638,349639,116965,116966,116967,116968,526526,349623,925801,925802,925803}
B.beam=(74,52,42)
# ---------- window prototypes (unit size, x right, y up, z outward) ----------
def protos():
    out={}
    def mk(w0,h0,bars,frame=.07,glass=True,panel=None,bar=.035):
        M=Mesh();c=(255,255,255);fx,fy=frame/w0,frame/h0
        def bx(x0,x1,y0,y1,z0,z1,mat='frame',col=c): # note: n axis = -z in three => use P=(x,-z,y)
            P=lambda x,y,z:(x,-z,y)
            M.quad(mat,P(x0,y0,z1),P(x1,y0,z1),P(x1,y1,z1),P(x0,y1,z1),col)
            M.quad(mat,P(x0,y0,z0),P(x0,y0,z1),P(x0,y1,z1),P(x0,y1,z0),col);M.quad(mat,P(x1,y0,z1),P(x1,y0,z0),P(x1,y1,z0),P(x1,y1,z1),col)
            M.quad(mat,P(x0,y1,z1),P(x1,y1,z1),P(x1,y1,z0),P(x0,y1,z0),col);M.quad(mat,P(x0,y0,z0),P(x1,y0,z0),P(x1,y0,z1),P(x0,y0,z1),col)
        bx(-.5,-.5+fx,0,1,0,.07);bx(.5-fx,.5,0,1,0,.07);bx(-.5+fx,.5-fx,0,fy,0,.07);bx(-.5+fx,.5-fx,1-fy,1,0,.07)
        for k,x0,x1,y in bars:
            if k=='h': bx(x0,x1,y-bar/h0/2,y+bar/h0/2,0,.045)
            if k=='v': bx(y-bar/w0/2,y+bar/w0/2,x0,x1,0,.045)
            if k=='H': bx(x0,x1,y-frame/h0/2,y+frame/h0/2,0,.06)
            if k=='V': bx(y-frame/w0/2,y+frame/w0/2,x0,x1,0,.06)
        for p in panel or []: bx(*p,0,.03)
        if glass is not False:
            g0=0 if glass is True else glass;M.add('glass',[(-.5,0,g0),(.5,0,g0),(.5,0,1),(-.5,0,1)],[(0,1,2),(0,2,3)],[(0,g0),(1,g0),(1,1),(0,1)],c)
        return M
    out['w0']=mk(1.0,1.4,[('V',0,1,0)]+[('h',-.5,.5,y) for y in(.33,.66)])
    out['w1']=mk(1.1,1.8,[('V',0,1,0),('H',-.5,.5,.68)])
    out['w2']=mk(1.1,1.7,[('H',-.5,.5,.5),('v',0,1,0)])
    out['w3']=mk(1.5,2.1,[('V',0,1,.16)],.06)
    out['w4']=mk(2.6,2.6,[('h',-.5,.5,.78)],.08)
    out['w5']=mk(1.1,2.2,[],.1,.72,[(-.4,.4,.06,.34),(-.4,.4,.38,.68),(-.5,.5,.69,.73)])
    M=out['w5'];M.quad('frame',(-.5,0.001,0),(.5,0.001,0),(.5,0.001,.72),(-.5,0.001,.72),(205,205,205))
    out['w6']=mk(1.3,2.3,[('V',0,1,.22),('H',-.5,.5,.86)],.08)
    out['w7']=mk(1.75,1.4,[('V',0,1,-.16),('V',0,1,.5-.34)],.07)
    out['w8']=mk(1.6,7,[('v',0,1,-.17),('v',0,1,.17)]+[('h',-.5,.5,y/10) for y in range(1,10)],.09,True,None,.05)
    G=mk(2.4,2.05,[],.06,False,[(-.5,.5,y/6+.01,(y+1)/6-.01) for y in range(6)]);G.quad('frame',(-.5,0,0),(.5,0,0),(.5,0,1),(-.5,0,1),(190,190,190));out['w9']=G
    return out
