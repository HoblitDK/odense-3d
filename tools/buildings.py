"""Buildings: attributes (OSM+BBR+rules) -> roofs from planes, walls with real openings, facade details, window instances."""
import os
import json,math,re,random,numpy as np,shapely
from common import *
from meshio import Mesh,tri
from surfaces import tkey
import landmarks,gartner,homes,ride,facts
from landmarks import bx,trim,lancet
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
LIME=[(232,206,140),(236,226,204),(226,190,112),(214,150,104),(190,104,80),(240,236,226),(216,206,178),(226,178,140),(204,140,92),(238,222,172),(196,204,196),(222,196,160)] # limewash colours of the old houses, ESTIMATED
PLASTER2=[(228,214,184),(236,230,216),(214,190,150),(204,198,184),(222,196,146),(198,160,126),(216,206,196),(190,196,186),(232,220,196),(206,176,140),(180,120,96)]
BRICK1900=[(168,96,74),(156,88,70),(178,110,84),(204,176,128),(186,128,98),(146,84,68),(212,186,142)]
def roofbays(b):
    """places for cars on the roof of a car park: [(middle, along the row, across, number)]; rows along the long sides and a double row in the middle"""
    o=obb(b.p);c,u,v,L,W=o[:5];q=b.p.buffer(-.45);out=[];rows=[-W/2+3,W/2-3]+([-2.55,2.55] if W>28 else [])
    for r in rows:
        for j,k in enumerate(np.arange(-L/2+(2 if abs(r)>4 else 8),L/2-(1.5 if abs(r)>4 else 7),2.5)):
            m=c+u*k+v*r
            if r>4 and k>L/2-9: continue # the stair house
            if b.id==148139727 and math.dist(m,(597,82.5))<6: continue # where the ramp comes up
            if q.contains(Polygon([m+u*a*1.2+v*d*2.4 for a,d in((-1,-1),(1,-1),(1,1),(-1,1))])): out.append((m,u,v,len(out)))
    return out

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
    F=json.load(open(raw('big/fbb_view_polygon_alle.json'),encoding='utf8'))['features'];D=json.load(open(raw('fbb_details.json'),encoding='utf8'));fp=[];fd=[]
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
        if o['id'] in landmarks.SHAPE: p=Polygon(landmarks.SHAPE[o['id']])
        if p is None or not inside(p.centroid.x,p.centroid.y): continue
        for k,q in enumerate(polys(p)):
            q=q.simplify(.06)
            if q.area<5 or q.geom_type!='Polygon': continue
            b=B();b.id=o['id'];b.sid=o['id']%1000000;b.k=k;b.t=t;b.p=shapely.geometry.polygon.orient(q,1);b.f={}
            b.name=t.get('name');b.part='building:part' in t;b.geo=o.get('geo',0)
            (parts if b.part else out).append(b)
            if not b.part:
                best=0
                for i in tr.query(q):
                    a=fp[i].intersection(q).area
                    if a>best: best=a;b.f=fd[i] if a>.3*min(q.area,fp[i].area) and (q.area<3*fp[i].area or not CORE_P.contains(q.centroid)) else b.f # a shed's record says nothing about a whole block
    dt=STRtree([b.p for b in out]);gone=set();nm=[] # two outlines of the same house: the measured one stays
    for i,j in dt.query([b.p for b in out],predicate='intersects').T:
        a,b=out[i],out[j]
        if i==j or i in gone or j in gone or a.id in landmarks.CUSTOM or not b.geo or a.geo and b.p.area<a.p.area or a.t.get('min_height') or a.p.intersection(b.p).area<.8*a.p.area or a.p.area<.5*b.p.area: continue
        gone.add(i);nm.append(a.id)
        if a.t.get('building')=='parking': b.t={**b.t,'building':'parking','parking':'multi-storey'};b.t.pop('name',None);b.name=a.name
    if nm: print('double outlines dropped',nm)
    out=[b for i,b in enumerate(out) if i not in gone]
    if any(b.geo for b in out): # measured houses: a low annex and its high main house become two
        import roofs,copy;M=[b for b in out if b.geo and b.id not in landmarks.CUSTOM and b.id not in landmarks.SKIPB];roofs.pre([b.p for b in M]);ids={id(b) for b in M};new=[]
        for b in out:
            for k,q in enumerate(roofs.groups(b.p) if id(b) in ids else [b.p]):
                e=copy.copy(b) if k else b;e.p=q
                if k: e.id=b.id+k*10**13;e.geo=2;e.main=b;e.base=b.id
                new.append(e)
        out=new
    AD=[o['p'] for o in osm if o['type']=='node' and 'addr:housenumber' in o['t'] and 'p' in o];at=STRtree([Point(q) for q in AD]);new=[];reg=register(D);pc=[k.p.representative_point() for k in parts];ptree=STRtree(pc) if pc else None
    SW=[w for w in ground.ways if w['t'].get('name') and w['h'] in('pedestrian','residential','unclassified','living_street','secondary','tertiary','service','footway') and w['t'].get('indoor')!='yes'] if ground else [];st=STRtree([w['l'] for w in SW]) if SW else None
    ADR=[(o['t'].get('addr:street',''),o['t']['addr:housenumber']) for o in osm if o['type']=='node' and 'addr:housenumber' in o['t'] and 'p' in o];msz=main_streets(ground) if ground else Polygon()
    for b in out:
        y=num(b.f.get('Opførelsesår'));c=b.p.centroid;b.unit=None;b.rest=False
        if b.geo: # already one real house: only find its street front
            if st is not None and CORE_P.contains(c) and b.p.area>28 and b.t.get('building')!='shed' and (b.p.intersects(msz) or OLDQ.buffer(95).contains(c)):
                b.unit=front(b.p,SW,st,AD,ADR,at)
                if b.unit:
                    d=reg.get(b.unit['adr'])
                    if d: b.f=d
                elif b.geo==2: b.rest=True
            new.append(b);continue
        if st is not None and CORE_P.contains(c) and b.p.area>110 and b.t.get('building') in('yes','apartments','retail','commercial','house','residential','terrace','office') and not b.name and not(ptree is not None and len(ptree.query(b.p,predicate='contains'))) and (b.p.intersects(msz) or OLDQ.buffer(95).contains(c)) and b.id not in landmarks.KEEP:
            U,R=rowsplit(b.p,SW,st,AD,ADR,at,msz)
            if len(U)>1 or U and R:
                import copy
                for k,(g,u) in enumerate(U):
                    e=copy.copy(b);e.p=g;e.id=b.id+(k+1)*10**11;e.k=k;e.unit=u;d=reg.get(u['adr']);e.f=d or {};new.append(e)
                for k,g in enumerate(R):
                    e=copy.copy(b);e.p=g;e.id=b.id+(k+201)*10**11;e.k=k;e.rest=True;new.append(e)
                continue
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
        ks=[parts[i] for i in (tp.query(b.p) if tp else ()) if parts[i].id not in landmarks.CUSTOM and parts[i].id not in landmarks.SKIPB and parts[i].p.intersection(b.p).area>.6*parts[i].p.area]
        b.parts=[k for k in ks if 'height' in k.t or 'building:levels' in k.t];b.covered=unary_union([k.p for k in b.parts]).area/b.p.area if b.parts else 0
        for k in b.parts: k.parent=b
    free=[k for k in parts if not hasattr(k,'parent') and k.id not in landmarks.SKIPB and ('height' in k.t or 'building:levels' in k.t) and not num(k.t.get('min_height'),0)];ft=STRtree([k.p for k in free]) if free else None;nw=[] # a tower that is only drawn as a part is cut out of the small houses around it
    for b in out:
        h=[free[i] for i in (ft.query(b.p) if ft else ()) if free[i].p.intersection(b.p).area>3] if b.id not in landmarks.CUSTOM else []
        if h:
            q=[g for g in polys(b.p.difference(unary_union([k.p for k in h]).buffer(.5 if any(k.id in landmarks.CUSTOM for k in h) else .03,join_style='mitre')).buffer(-.3,join_style='mitre').buffer(.3,join_style='mitre')) if g.area>12]
            print('tower cut out of',b.id,round(b.p.area),'->',[round(g.area) for g in q])
            if not q: continue
            b.p=shapely.geometry.polygon.orient(max(q,key=lambda g:g.area).simplify(.05),1)
        nw.append(b)
    for k in free: k.parts=[];k.covered=0;k.unit=None;k.rest=False
    out=nw+[k for k in free if k.id in landmarks.CUSTOM]
    kn=[b for b in out if num(b.f.get('Opførelsesår'))];kt=STRtree([b.p.centroid for b in kn])
    for b in out:
        b.ny=None
        if b not in kn and kn:
            c=b.p.centroid;ii=sorted(kt.query(c.buffer(90)),key=lambda i:kn[i].p.centroid.distance(c))[:3]
            if len(ii): b.ny=float(np.median([num(kn[i].f['Opførelsesår']) for i in ii]))
    import roofs;facts.attach(out,osm)
    for b in out: b.mh=roofs.low(b) if b.geo else 0
    for b in out: # parts of one house share the picture facts
        m=getattr(b,'main',None)
        if m is not None and not b.fact and b.mh>2.6: b.fact=m.fact
    homes.sort(out,osm,CORE_P)
    M=lambda b:getattr(b,'geo',0) and not b.parts and b.id not in landmarks.CUSTOM and b.id not in landmarks.SKIPB
    if any(getattr(b,'geo',0) for b in out): roofs.pre([b.p for b in out if M(b)])
    import ortho;RC=ortho.colours([b.p for b in out if M(b)])
    for b in out:
        attrs(b,ground)
        if M(b) and not b.gart and not b.sacral: b.ok=roofs.apply(b,obb,split)
        if M(b) and not b.gart and not b.sacral and RC: ortho.dress(b,RC.get(roofs.key(b.p)))
    for b in out:
        for k in b.parts: k.f=b.f;attrs(k,ground,b)
    return out
def heights(bd):
    """houses whose roof could not be fitted with planes still get their real height from the height model"""
    import roofs
    if os.environ.get('ODM_OLD'): return
    d=roofs.dsm();n=0
    for b in bd.bs:
        if not getattr(b,'geo',0) or getattr(b,'meas',None) or b.parts or b.gart or b.sacral or b.part or b.minh>0 or b.id in landmarks.CUSTOM or b.p.area<12 or b.t.get('building') in('roof','carport'): continue
        q=b.p.buffer(-.7);x0,y0,x1,y1=b.p.bounds;st=max(.5,math.sqrt(b.p.area)/40)
        if q.is_empty: continue
        gx,gy=np.meshgrid(np.arange(x0,x1,st),np.arange(y0,y1,st));m=shapely.contains_xy(q,gx.ravel(),gy.ravel());x,y=gx.ravel()[m],gy.ravel()[m]
        if len(x)<8: continue
        h=np.asarray(d.at(x,y),float)-b.z;h=h[np.isfinite(h)&(h>1.6)]
        if len(h)<8: continue
        md=float(np.median(h));flat=float(np.percentile(h,70)-np.percentile(h,30))<.7
        if md>40 or md<1.8: continue
        e=md if flat or b.rs=='flat' else max(1.9 if b.style=='shed' else 2.45,float(np.percentile(h,12)))
        if getattr(b,'ty',None) and abs(e-b.eave)<1.2 or abs(e-b.eave)<.25: continue
        if b.p.area<45 and e-b.eave>3.5: continue # a tree over a small building
        if flat and b.p.area>60: b.rs='flat'
        b.eave=e;b.L=max(1,min(b.L+1,round(e/3.3))) if b.L==1 and b.p.area>600 or b.style=='shed' else max(1,round(e/min(3.6,max(2.7,b.fh))));b.g=e/b.L if b.L==1 else min(b.g,e-2.4*(b.L-1));b.fh=(e-b.g)/max(1,b.L-1) if b.L>1 else e;n+=1
    print('heights from the height model',n)
OWNTONE=('brick','plaster','concrete','cladding')
def toned(s,b,T):
    """hand-made buildings of the harbour: the colour of the main wall material is moved to the one in the slanted photos"""
    import walls
    if b.p.centroid.y<640 or b.p.area<150 or not walls.data(): return
    R=[walls.data().get(walls.key(p,q)) for p,q,_ in walls.edges(s,b)];R=[r for r in R if r and r['cover']>.6 and r['sun'] and r['L']>4]
    if not R or sum(r['L'] for r in R)<8: return
    t=np.average([walls.paint(r) for r in R],axis=0,weights=[r['L'] for r in R]);best=None
    for m in OWNTONE:
        A=C=0
        for P,F,N,uv,c,_ in T.m.get(m,[]):
            ar=np.linalg.norm(np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]),axis=1)*(abs(N[F[:,0],2])<.3);A=A+ar.sum();C=C+(c[F[:,0]]*ar[:,None]).sum(0)
        if A>30 and (best is None or A>best[0]): best=(A,m,C/A)
    if not best: return
    k=1+.85*(np.clip(t/np.maximum(best[2],8),.5,1.8)-1);T.m[best[1]]=[(P,F,N,uv,np.clip(c*k,0,250),q) for P,F,N,uv,c,q in T.m[best[1]]]
def photo_walls(bd):
    """real colours, floors, windows and doors where the slanted photos show them"""
    import walls
    heights(bd)
    if not walls.data(): return
    n=0
    for b in bd.bs:
        if getattr(b,'geo',0) and not b.parts and not b.gart and not b.sacral and b.id not in landmarks.CUSTOM:
            walls.dress(b,[walls.key(p,q) for p,q,_ in walls.edges(bd,b)]);n+=bool(getattr(b,'wrec',None))
    # a house of unknown age with a steep roof, standing among old houses, is an old house
    OLD=('old','timber','b1900');ch=[]
    def agefree(b): # no year, or a year that cannot be right: a picture from before it already shows the house
        d=str((getattr(b,'fact',None) or {}).get('date') or '')[:4];return b.year is None or d.isdigit() and int(d)<b.year or b.year>2010 and b.p.area<60
    for b in bd.bs:
        if b.style in('new','m70','func') and agefree(b) and not b.gart and getattr(b,'geo',0) and b.rs!='flat' and b.p.area<260 and not getattr(b,'ty',None) and not b.parts:
            q=[bd.bs[i] for i in bd.tree.query(b.p.buffer(14)) if bd.bs[i] is not b and bd.bs[i].style!='shed' and bd.bs[i].p.area>25]
            if len(q)>2 and sum(k.style in OLD for k in q)>.6*len(q): ch.append((b,'old' if sum(k.style!='b1900' for k in q if k.style in OLD)*2>=sum(k.style in OLD for k in q) else 'b1900'))
    for b,k in ch: b.style=k
    print('old among old',len(ch))
    print('houses with measured walls',n)
def register(D):
    """building register by address: only main buildings (number 1, no sheds)"""
    o={}
    for d in D.values():
        if d.get('Bygningsnummer')!='1' or any(w in (d.get('Anvendelse') or '') for w in('Udhus','Garage','Carport')) or (num(d.get('Opførelsesår')) or 0)<1500: continue
        o[re.sub(r'\s','',re.sub(r'\s*,.*','',d.get('Adresse','')).upper())]=d
    return o
def front(p,W,wt,AD,ADR,at):
    """street front of one house: direction, outward normal, street, width and address; None for a back building"""
    p=shapely.geometry.polygon.orient(p.simplify(.3),1);c=np.array(p.exterior.coords);best=None
    for a,b in zip(c,c[1:]):
        L=np.linalg.norm(b-a)
        if L<3: continue
        d=(b-a)/L;n=np.array([d[1],-d[0]]);m=(a+b)/2
        for i in wt.query(Point(m+n*6).buffer(9+L*.2)):
            l=W[i]['l'];ds=l.distance(Point(m))
            if ds>14: continue
            k=l.project(Point(m));q=np.array(l.interpolate(max(0,k-1)).coords[0]);q2=np.array(l.interpolate(min(l.length,k+1)).coords[0]);u=unit(q2-q);f=(q+q2)/2-m
            if abs(u@d)<.8 or f@n<.5 or LineString([m+n*.6,m+n*max(.8,f@n)]).intersection(p).length>.5: continue
            nm=W[i]['t']['name'];s=ds-(6 if nm in MAIN else 0)-min(L,20)*.4
            if best is None or s<best[0]: best=(s,nm,d,n,a,L)
    if not best: return None
    _,nm,d,n,a,L=best;x=(c-a)@d;w=float(np.ptp(x));t=[]
    for i in at.query(p.buffer(3),predicate='intersects'):
        if ADR[i][0]==nm: t.append((p.distance(Point(AD[i])),ADR[i]))
    return dict(d=d,n=n,main=nm in MAIN,street=nm,w=w,adr=re.sub(r'\s','',''.join(min(t)[1])).upper() if t else '')
def rowsplit(p,W,wt,AD,ADR,at,msz):
    """merged town blocks -> street houses. Fronts come from the block outline along named streets, house limits lie halfway
    between address points; where a front stays wider than a normal plot it is divided evenly (ESTIMATED). Returns (houses, back buildings)"""
    p=shapely.geometry.polygon.orient(p,1);c=np.array(shapely.geometry.polygon.orient(p.simplify(.55),1).exterior.coords);E=[]
    for a,b in zip(c,c[1:]):
        L=np.linalg.norm(b-a)
        if L<5.5: continue
        d=(b-a)/L;n=np.array([d[1],-d[0]]);m=(a+b)/2;best=None
        for i in wt.query(Point(m+n*6).buffer(9+L*.2)):
            l=W[i]['l'];ds=l.distance(Point(m))
            if ds>14: continue
            k=l.project(Point(m));q=np.array(l.interpolate(max(0,k-1)).coords[0]);q2=np.array(l.interpolate(min(l.length,k+1)).coords[0]);u=unit(q2-q);f=(q+q2)/2-m
            if abs(u@d)<.8 or f@n<.5 or LineString([m+n*.6,m+n*max(.8,f@n)]).intersection(p).length>.5: continue
            if best is None or ds<best[0]: best=(ds,W[i]['t']['name'])
        if best: E.append((best[1] in MAIN,L,a,b,d,n,best[1]))
    E.sort(key=lambda e:(-e[0],-e[1]));rest=p;U=[]
    for mn,L,a,b,d,n,nm in E:
        dep=11.5 if mn else 9.
        S=Polygon([a+n*1.2,b+n*1.2,b-n*dep,a-n*dep]).intersection(rest)
        S=max(polys(S),key=lambda g:g.area,default=None)
        if S is None or S.area<28: continue
        x=(np.array(S.exterior.coords)-a)@d;x0,x1=x.min(),x.max();L=x1-x0;t=[]
        for i in at.query(LineString([a,b]).buffer(7)):
            q=np.array(AD[i])-a
            if x0<q@d<x1 and ADR[i][0]==nm and p.buffer(4).contains(Point(AD[i])): t.append((round(float(q@d),2),ADR[i]))
        t.sort();v=[]
        for q in t:
            if not v or q[0]-v[-1][0]>5: v.append(q)
        cut=[(x0,v[0][1] if v else None)]+[((q[0]+r[0])/2,r[1]) for q,r in zip(v,v[1:])]
        if len(cut)>2 and cut[1][0]-x0<4.6: cut=[(x0,cut[0][1])]+cut[2:]
        if len(cut)>1 and x1-cut[-1][0]<4.6: cut=cut[:-1]
        e=[q[0] for q in cut[1:]]+[x1];C=[];wm=16.5 if mn else 12.5
        for (q,ad),r in zip(cut,e):
            k=max(1,round((r-q)/(11.5 if mn else 8.5))) if r-q>wm else 1;C+=[(q+(r-q)*i/k,q+(r-q)*(i+1)/k,ad) for i in range(k)]
        for q,r,ad in C:
            g=max(polys(S.intersection(Polygon([a+d*q+n*3,a+d*q-n*40,a+d*r-n*40,a+d*r+n*3]))),key=lambda g:g.area,default=None)
            if g is None or g.area<16: continue
            U.append([g,dict(d=d,n=n,main=mn,street=nm,w=r-q,adr=re.sub(r'\s','',''.join(ad)).upper() if ad else '')])
        rest=rest.difference(unary_union([u[0] for u in U])).buffer(-.02).buffer(.02,join_style='mitre')
        if rest.is_empty: break
    R=[]
    for g in polys(rest):
        o=obb(g)
        if U and (g.area<26 or o and o[4]<2.6): # slivers go to the house they touch most
            k=max(range(len(U)),key=lambda i:U[i][0].buffer(.1).intersection(g).area);u=unary_union([U[k][0].buffer(.03,join_style='mitre'),g.buffer(.03,join_style='mitre')]).buffer(-.03,join_style='mitre')
            if u.geom_type=='Polygon' and not u.interiors: U[k][0]=u
            elif g.area>6: R.append(g)
        elif g.area>6: R.append(g)
    fx=lambda g:shapely.geometry.polygon.orient(g.simplify(.04),1)
    return [(fx(g),u) for g,u in U],[fx(g) for g in R]
MAIN={'Vestergade','Nedergade','Overgade','Kongensgade','Overstræde','Klingenberg','Jernbanegade','Albani Torv','Albanigade','Skulkenborg','Claus Bergs Gade','Gråbrødre Plads','Pantheonsgade'}
def main_streets(g):
    """strip along the shopping streets where facades get real openings"""
    if not hasattr(g,'mainst'): g.mainst=unary_union([w['l'].buffer(13) for w in g.ways if w['t'].get('name') in MAIN]).intersection(box(445,-420,1330,420));shapely.prepare(g.mainst)
    return g.mainst
TIMBER={'BANGSBODER6','BANGSBODER15','RAMSHERRED10','OVERSTRÆDE11','NEDERGADE5','VESTERGADE59'}
def small_(a,kind): return a<30 or kind in('shed','garage','carport','greenhouse','roof')
def attrs(b,ground,parent=None):
    t,f,r=b.t,b.f,rng(getattr(b,'base',b.id));a=b.p.area;tall=getattr(b,'mh',0)>3.7;c=b.p.centroid;b.c=(c.x,c.y);fa=getattr(b,'fact',None) or {}
    if getattr(b,'ty',None) and (any(fa.get(k) for k in('dent','ped','quoin','rust')) or (fa.get('floors') or 0)>(1 if b.ty in('industry','hall','market') else 3)): b.ty=None # the picture shows a town house, not one of the suburban types
    b.hero=A_BOX.contains(c) or B_BOX.contains(c) or a>25 and t.get('building') not in('shed','garage','garages','carport','greenhouse','roof') or b.p.intersects(main_streets(ground)) and a>25
    b.gart=b.sid in GARTNER and B_BOX.contains(c) and b.t.get('building') not in('shed',)
    xy=np.array(b.p.exterior.coords);z=dtm(xy[:,0],xy[:,1]);b.z=float(z.min());b.zhi=float(z.max())
    if b.zhi-b.z>1.5: b.z=float(np.percentile(z,25))
    if b.gart: b.z=float(np.median(z) if b.zhi-b.z<1.5 else 14.15)+.1 # floor level with the paving outside; the two blocks by the raised square have their first floor level with it
    u=getattr(b,'unit',None);rest=getattr(b,'rest',False);y=num(f.get('Opførelsesår'));y=None if y and y<1500 else y;rq=rng(getattr(b,'base',b.id)+77);wall=f.get('Ydervæg','') or '';roof=f.get('Tagdækning','') or '';kind=t.get('building','yes')
    if parent is not None and kind=='yes': kind=parent.t.get('building','yes')
    core=CORE_P.contains(c);b.year=y
    if b.gart: y=2021
    b.beam=rq.choice([(54,42,36),(42,38,36),(38,36,36),(84,54,38),(92,44,36)])
    if y is None and parent is None and not b.gart: # ESTIMATED ages: the register leaves out most old street houses, so a missing year in the old town points to an old house
        q=rq.random()
        if rest: y=num(t.get('start_date')) or 1950
        elif u and u['main']: y=1972 if u['w']>15.5 and q<.3 else 1845 if q<.2 else 1897 if q<.78 else 1924 if q<.9 else 1952
        elif u: y=1790 if q<.55 else 1868 if q<.9 else 1905
        elif core and a<420 and kind in('yes','house','apartments','residential') and not (b.ny and b.ny<1940) and not t.get('start_date') and not BERG.contains(c): y=1850 if q<.3 else 1897
        if y: b.est=True
    if y is None: y=num(t.get('start_date')) or getattr(b,'ny',None) or (1890 if core and a<500 else 1955 if kind in('detached','house') else 1975);b.est=True
    lv=num(t.get('building:levels')) or num(f.get('Antal etager'));oldq=OLDQ.contains(c) and b.year is None and kind in('yes','house') and parent is None and a>25 and not rest
    if oldq: y=1795
    berg=BERG.contains(c) and b.year is None and kind=='yes' and a>60 and not lv and not oldq and not u and not rest
    if berg: y=1984
    if t.get('building:material')=='timber_framing': wall='Bindingsværk'
    fa=getattr(b,'fact',None) or {} # what a picture shows wins over the rules
    if fa.get('year') and not b.gart: y=b.year=fa['year'];b.est=False
    oldrow=(oldq or u and not u['main']) and b.year is None and not small_(a,kind)
    if oldrow and y<1850 and (rq.random()<.45 or u and u['adr'] in TIMBER) or u and u['adr'] in TIMBER: wall='Bindingsværk' # ESTIMATED which houses show their timber frame; a few have timber outbuildings in the register
    if tall and kind in('shed','garage','hut'): kind='yes'
    small=a<45 and not u and not tall or kind in('shed','garage','carport','greenhouse','allotment_house','roof')
    if y>=1932 and not fa.get('year') and any(fa.get(k) for k in('dent','ped','quoin','rust')): y=1900 # ornament seen in the picture
    if fa.get('wall')=='timber': wall='Bindingsværk'
    elif fa.get('wall'): wall=''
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
    if u and not L: L=rq.choice([2,2,3] if y<1860 else [3,3,2,4] if u['street'] in('Vestergade','Kongensgade','Jernbanegade','Albani Torv') else [2,3,3]) if u['main'] else 1 if y<1860 and rq.random()<.72 else 2 # ESTIMATED
    if rest: L=max(1,min(L or 2,3)-1)
    if kind=='parking': L=L or 3
    if not L:
        if small: L=1
        elif kind in('detached','allotment_house','bungalow'): L=1 if a>110 or y>1955 else 2 if r.random()<.5 else 1
        elif 'detail' in use or 'lager' in use or 'industri' in use or 'værksted' in use or kind in('industrial','retail','warehouse','commercial'): L=1 if not core else 2
        elif 'etage' in use or kind in('apartments','residential'): L=3 if y<1960 else 4
        elif core: L=2 if y<1870 or a<120 else 3
        else: L=1 if a<160 else 2
    if fa.get('floors') and not b.gart: L=fa['floors']
    b.L=max(1,int(round(L)));FH={'timber':2.55,'old':2.85,'b1900':3.25,'func':2.85,'m70':3.1,'new':3.15,'gartner':3.0,'shed':2.4}[b.style]
    if u: FH*=rq.uniform(.95,1.08)
    b.fh=FH;b.g=FH+(.5 if core and b.style in('b1900','new','m70') else 0);eave=b.g+FH*(b.L-1)+.35
    big=a>650 and not b.part;rs=t.get('roof:shape')
    if b.style=='shed': eave=2.5
    if ('industri' in use or 'lager' in use or kind in('industrial','retail')) and b.L==1: eave=5.2
    if kind in('church','cathedral'): eave=max(eave,9)
    if not rs:
        if b.gart: rs={'gable':'gabled'}.get(GARTNER[b.sid][3],'flat')
        elif 'lille' in roof or 'Glas' in roof or b.style=='shed' and kind!='allotment_house' and a<30: rs='flat'
        elif kind=='parking': rs='flat'
        elif u: rs='gabled' if y<1960 or rq.random()<.4 else 'flat'
        elif rest: rs='gabled' if a<110 and (obb(b.p) or [0]*6)[5]>.85 else 'flat'
        elif berg: rs='gabled'
        elif b.style in('new','m70') and 'Tegl' not in roof and 'stor' not in roof and kind not in('detached','house','terrace','allotment_house') and not(a<260 and not core): rs='flat'
        else: rs='gabled'
        o=obb(b.p)
        if rs=='gabled' and not u and o and o[4]>19 and o[5]>.5 and b.p.area>500 : rs='mansard'
    if fa.get('roof') and not b.gart: rs={'gable':'gabled','hip':'hipped'}.get(fa['roof'],fa['roof'])
    b.rs=rs;b.pitch=math.radians({'timber':47,'old':46,'b1900':44,'func':38,'m70':27,'new':30,'gartner':36,'shed':18}[b.style])
    if b.p.area>1200 and rs in('gabled','hipped','half-hipped') and not b.gart: # a wide block: keep the gable from growing into a blank wall
        o=obb(b.p)
        if b.p.area>1800 and o and o[5]<.75 and min(obb(q)[5] for q in split(b.p.simplify(.25)))<.8: b.rs=rs='flat' # wings that do not follow one ridge: flat is closer than half a gable
        if o and o[4]>24: b.pitch=min(b.pitch,max(math.atan(14/o[4]),math.radians(14)))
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
    if not rc and b.rm=='tile' and core and b.style in('timber','old','b1900','func'): b.rc=rq.choice([(188,100,70),(170,84,60),(196,114,80),(150,86,68),(140,92,76),(178,98,66),(160,78,58),(128,84,70),(84,80,80)]) # old roofs: many ages of clay, some black glazed
    if core and b.style=='b1900' and not wc and not brick: b.wm='plaster' if rq.random()<.55 else 'brick';b.wc=rq.choice(PLASTER2) if b.wm=='plaster' else rq.choice(BRICK1900)
    if core and b.style in('old','timber') and not wc: b.wc=rq.choice(LIME)
    b.fac=dict(sur=rq.choice([0,1,2]),rust=rq.random()<.5,quoin=rq.random()<.25,dent=rq.random()<.55,ped=rq.random()<.4,kvist=rq.random()<.3,light=rq.choice([(236,230,216),(226,216,196),(214,206,190)]),win=rq.choice([(244,242,236)]*5+[(58,78,66),(92,44,38),(70,58,48)]))
    b.core=core;b.sacral=(parent or b).t.get('building') in('church','cathedral');landmarks.override(b,parent)
    if b.wm=='brick' and not b.gart: b.wc=tuple(int(.68*v+.32*w) for v,w in zip(b.wc,(226,182,150))) # fired clay is lighter and less red than the map colours
    if parent is None and getattr(b,'ty',None): homes.dress(b,hexc)
    if fa: facts.finish(b)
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
def bend(P,a,d):
    """points between a and d where the lowest roof plane changes"""
    L=float(np.linalg.norm(d-a));t=set()
    for i in range(len(P)):
        for j in range(i):
            f=[(P[i][0]-P[j][0])*q[0]+(P[i][1]-P[j][1])*q[1]+P[i][2]-P[j][2] for q in(a,d)]
            if f[0]*f[1]<0: k=f[0]/(f[0]-f[1]);t.add(round(k,4)) if .02<k*L<L-.02 else None
    return [a+(d-a)*k for k in sorted(t) if abs(sorted(p[0]*(a+(d-a)*k)[0]+p[1]*(a+(d-a)*k)[1]+p[2] for p in P)[0]-sorted(p[0]*(a+(d-a)*k)[0]+p[1]*(a+(d-a)*k)[1]+p[2] for p in P)[1])<.01]
def roof_pieces(b,street):
    p=b.p
    if getattr(b,'meas',None): return b.meas
    if getattr(b,'unit',None) and b.rs=='gabled': return [(p,planes_for(p,'gabled',min(b.rise,7.5) if b.rise else None,b.pitch,b.unit['d']))]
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
    if b.rs=='multi': # old factory halls: several ridges side by side
        c,u,v,L,W,_=obb(p);n=max(2,round(W/b.span));w=W/n;o=[]
        for k in range(n):
            m=c+v*((k+.5)*w-W/2)
            for g in polys(p.intersection(Polygon([m+u*i*(L/2+1)+v*j*w/2 for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]))):
                if g.area>1: o.append((g,[(-v[0]*t*math.tan(b.pitch),-v[1]*t*math.tan(b.pitch),math.tan(b.pitch)*(w/2+t*(v@m))) for t in(1,-1)]))
        return o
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
def steps(M,b,pcs,E):
    """wall faces between roof parts of different height"""
    for i,(q,P) in enumerate(pcs):
        c=np.array(shapely.geometry.polygon.orient(q,1).exterior.coords)
        for j,(r,Q) in enumerate(pcs):
            if j==i or q.distance(r)>.05: continue
            for a,d in zip(c,c[1:]):
                L=float(np.linalg.norm(d-a))
                if L<.2: continue
                u=(d-a)/L;l=LineString([a,d]).intersection(r.buffer(.06))
                for g in (getattr(l,'geoms',[l]) if not l.is_empty else []):
                    if g.geom_type!='LineString' or g.length<.3: continue
                    x=sorted(float((np.array(v)-a)@u) for v in g.coords);X=[x[0]]+[float((v-a)@u) for v in bend(P,a+u*x[0],a+u*x[-1])+bend(Q,a+u*x[0],a+u*x[-1])]+[x[-1]];X=sorted(X)
                    for s,t in zip(X,X[1:]):
                        e,f=a+u*s,a+u*t;h0,h1=hp(P,e),hp(P,f);k0,k1=hp(Q,e),hp(Q,f)
                        if max(h0-k0,h1-k1)<.12: continue
                        k0,k1=min(k0,h0),min(k1,h1);M.quad(b.wm,(*e,E+k0),(*f,E+k1),(*f,E+h1),(*e,E+h0),b.wc,[(s,E+k0),(t,E+k1),(t,E+h1),(s,E+h0)])
def lift(b,pcs,a,c):
    """how much higher than the lowest eave the roof meets this wall, all along it"""
    if not getattr(b,'meas',None): return 0
    d=c-a;v=[]
    for t in np.linspace(.04,.96,7):
        x=a+d*t;v.append(max([max(0,hp(P,x)) for q,P in pcs if q.distance(Point(x))<.15] or [0]))
    return float(min(v))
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
        import fronts;s.fr=fronts.Fronts();s.shopof={}
        for q,t in s.shops:
            if s.fr.drop(q): continue
            i=s.tree.nearest(Point(q))
            if s.bs[i].p.distance(Point(q))<8: s.shopof.setdefault(id(s.bs[i]),[]).append((q,t))
    def neighbour(s,b,p):
        return [s.bs[i] for i in s.tree.query(Point(p),predicate='within') if s.bs[i] is not b and s.bs[i] is not getattr(b,'parent',None)]
    def runs(s,b,a,c):
        """wall a-c cut where neighbours begin and end"""
        L=float(np.linalg.norm(c-a))
        if L<3.2: return [(a,c)]
        d=(c-a)/L;n=np.array([d[1],-d[0]]);k=max(4,round(L/.6));f=[bool(s.neighbour(b,a+d*L*(i+.5)/k+n*.35)) for i in range(k)];o=[];i=0
        while i<k:
            j=i
            while j<k and f[j]==f[i]: j+=1
            o.append([i,j,f[i]]);i=j
        r=[] # very short stretches join the one before
        for q in o:
            if r and ((q[1]-q[0])*L/k<1.1 or q[2]==r[-1][2]): r[-1][1]=q[1]
            else: r.append(q)
        if len(r)>1 and (r[0][1]-r[0][0])*L/k<1.1: r[1][0]=0;r=r[1:]
        return [(a+d*L*i/k,a+d*L*j/k if j<k else c) for i,j,_ in r]
    def plan(s,b):
        if getattr(b,'ty',None): homes.plan(s,b)
    def street(s,p,n,maxd=16):
        """distance to the way in front of a wall point"""
        q=LineString([p+n*.3,p+n*maxd]);r=maxd
        for i in s.wt.query(q,predicate='intersects'): r=min(r,s.ways[i]['l'].distance(Point(p)))
        return r
    def build(s,b,M,hero):
        """M: Mesh of the tile; hero: real openings, otherwise shader windows"""
        if b.id in landmarks.SKIPB: return
        if b.id in landmarks.CUSTOM:
            T=Mesh();landmarks.CUSTOM[b.id](s,b,T,hero);toned(s,b,T);M.extend(T);return
        if gartner.build(s,b,M,hero): return
        if b.gart and hero: b.gb=[]
        if b.t.get('building') in('roof','carport') and not b.parts: s.canopy(b,M,hero);return
        if b.parts and b.covered>.55:
            lo=b.p.difference(unary_union([k.p for k in b.parts]).buffer(.05))
            for k in b.parts: s.one(k,M,hero)
            for q in polys(lo.buffer(-.3).buffer(.3,join_style='mitre')):
                if q.area>12:
                    import copy;c=copy.copy(b);c.parent=b;c.p=shapely.geometry.polygon.orient(q.simplify(.1),1);c.parts=[];s.one(c,M,hero)
            return
        for k in b.parts:
            if k.p.area<b.p.area: s.one(k,M,hero)
        s.one(b,M,hero)
        if b.gart and hero and b.sid in TREK: gartner.corners(s,b,M)
    def canopy(s,b,M,hero):
        """open roof on posts (platforms, petrol stations, covered yards)"""
        p=b.p;o=obb(p);h=num(b.t.get('height')) or (4.1 if p.area>120 else 2.5);z=float(np.median(dtm(*shapely.get_coordinates(p).T)))+h;pale,dark=(206,206,200),(92,96,98)
        M.flat('felt',p,z+.34,(88,90,92));M.flat('concrete',p,z,pale,True);c=np.array(shapely.geometry.polygon.orient(p,1).exterior.coords)
        for a,d in zip(c,c[1:]):
            L=np.linalg.norm(d-a)
            if L>.05: M.quad('metal',(*a,z-.05),(*d,z-.05),(*d,z+.42),(*a,z+.42),dark,[(0,0),(L,0),(L,.47),(0,.47)])
        if not o: return
        rows=[0] if o[4]<11 else [-o[4]/2+2,o[4]/2-2];k=max(2,round(o[3]/9))
        for i in range(k):
            for r in rows:
                q=o[0]+o[1]*((i+.5)/k-.5)*o[3]+o[2]*r
                if p.buffer(.3).contains(Point(q)): g=float(dtm(*q));bx(M,'metal',q,o[1],o[2],.26,.26,g,z,dark);hero and bx(M,'metal',q,o[1],o[2],.3,min(o[4]*.7,5),z-.28,z,dark)
    def one(s,b,M,hero):
        r=rng(b.id+b.p.area.__int__());p=b.p;z0=min(b.z,getattr(b,'zlo',b.z))-.4 if b.minh==0 else b.z+b.minh;E=b.z+b.eave;s.plan(b)
        xy=np.array(p.exterior.coords);edges=[]
        C=list(zip(xy,xy[1:]))
        if getattr(b,'geo',0): C=[k for a,c in C for k in s.runs(b,a,c)] # a wall is blank only where a neighbour really stands
        for a,c in C:
            L=np.linalg.norm(c-a)
            if L<.05: continue
            d=(c-a)/L;n=np.array([d[1],-d[0]]);m=(a+c)/2;nb=[k for o in((.2,.5,.8) if L>6 else (.5,)) for k in s.neighbour(b,a+d*L*o+n*.35)];e=dict(a=a,b=c,d=d,n=n,L=L,nb=nb,st=99)
            if hero and not nb and L>1.5: e['st']=s.street(m,n)
            edges.append(e)
        fr=min((e for e in edges if e['L']>3),key=lambda e:(e['st'],-e['L']),default=None);b.front=fr
        street=fr['d'] if fr and fr['st']<16 else None
        pcs=roof_pieces(b,street)
        oth=[s.bs[i].p for i in s.tree.query(p.buffer(1)) if s.bs[i] is not b and s.bs[i] is not getattr(b,'parent',None)]
        flat=b.rs=='flat' ;ov=0 if flat or b.part and b.minh>0 else .07 if getattr(b,'meas',None) else .28 if b.rs!='multi' else .1 # measured outlines are the edge of the roof
        s.roof(b,M,pcs,E,ov,oth,flat,hero,r)
        H=lambda x:max([max(0,hp(P,x)) for q,P in pcs if q.distance(Point(x))<.12] or [0])
        import walls
        for i,e in enumerate(edges):
            up=lift(b,pcs,e['a'],e['b']) if hero and not flat and not e['nb'] and not getattr(b,'ty',None) and not b.sacral and not b.gart and b.style not in('shed','gartner') and b.minh==0 and e['L']>2.2 else 0
            if up<1.3: s.wall(b,M,e,i,z0,E,H,pcs,hero,r,flat);continue
            keep=b.L,b.g,b.fh;T=b.eave+up;w=walls.rows(b,e['a'],e['b']);m=[z+h/2 for z,h,_ in w or []] # this side of the house is taller than its lowest eave
            b.L=len(m) if len(m)>1 or m and T<4 else max(1,round(T/max(2.5,min(3.3,b.fh))));b.g=(m[0]+m[1])/2+.1 if len(m)>1 else T/b.L;b.fh=(T-b.g)/max(1,b.L-1) if b.L>1 else T
            s.wall(b,M,e,i,z0,E+up,lambda x:max(0,H(x)-up),pcs,hero,r,flat);b.L,b.g,b.fh=keep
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
            if b.t.get('building')=='parking': # cars stand on the roof: bays instead of skylights, one stair house
                for m,u,v,_ in roofbays(b):
                    for k in(-1.25,1.25): a_,c_=m+u*k-v*2.4,m+u*k+v*2.4;M.quad('paint',(*(a_-u*.05),E+.03),(*(a_+u*.05),E+.03),(*(c_+u*.05),E+.03),(*(c_-u*.05),E+.03),(225,225,220))
                o=obb(b.p);q=o[0]+o[1]*(o[3]/2-3.2)+o[2]*(o[4]/2-2.6)
                if b.p.contains(Point(q).buffer(2)): bx(M,'cladding',q,o[1],o[2],4.6,3.2,E,E+2.6,(176,180,182))
                return
            if (hero or b.p.area>300) and getattr(b,'ty',None) not in homes.HOME:
                o=obb(b.p)
                for k in range(min(6,int(b.p.area/160)+(1 if b.p.area>80 else 0))):
                    for _ in range(6):
                        q=o[0]+o[1]*(r.random()-.5)*o[3]*.8+o[2]*(r.random()-.5)*o[4]*.6
                        sx,sy,h=(4,2.6,2.3) if k==0 and b.L>2 else (r.uniform(.8,2.4),r.uniform(.7,1.6),r.uniform(.5,1.2))
                        if b.p.contains(Point(q).buffer(max(sx,sy)/2+.6)): bx(M,'cladding',q,o[1],o[2],sx,sy,E,E+h,(150,154,156));break
            return
        if getattr(b,'meas',None) and len(pcs)>1: steps(M,b,pcs,E)
        for q,P in pcs:
            R=q
            if ov:
                R=q.buffer(ov,join_style='mitre');
                if len(pcs)>1: R=R.difference(b.p.difference(q)) if R.area<1e5 else q
                R=R.difference(oth.difference(b.p.buffer(.02))) if not oth.is_empty else R # never cut inside the own footprint
                if b.rs in('gabled','multi') and len(P)>1: # no deep overhang at gable ends
                    v=unit(np.array(P[0][:2]));ax=np.array([-v[1],v[0]]);l=np.array(q.exterior.coords)@ax;lo,hi=l.min()-.06,l.max()+.06;R=halfclip(halfclip(R,ax[0],ax[1],-hi),-ax[0],-ax[1],lo)
            if len(pcs)>1 and getattr(b,'ty',None): # no eaves of a low wing in front of a higher gable
                for q2,P2 in pcs:
                    if q2 is q: continue
                    for g in polys(R.intersection(q2.buffer(ov+.02,join_style='mitre')).difference(b.p)):
                        m=g.representative_point().coords[0]
                        if hp(P2,m)>hp(P,m)+.1: R=R.difference(g.buffer(.005))
            for g in polys(R):
                for k,(a,bb,c) in regions(g,P):
                    v,f=tri(k);h=a*v[:,0]+bb*v[:,1]+c;sl=math.hypot(a,bb)
                    d=np.array([-a,-bb])/sl if sl>1e-6 else np.array([0,1.]);t=np.array([d[1],-d[0]]);uv=np.c_[v@t,-(v@d)*math.sqrt(1+sl*sl)]
                    mat=b.rm if sl<3 else b.wm
                    if sl<.1 and getattr(b,'meas',None) and mat in('tile','slate'): M.add('felt',np.c_[v,E+h],f,np.round(v*4)/4,(98,98,100));continue
                    M.add(mat,np.c_[v,E+h],f,uv if not getattr(b,'ty',None) else np.round(uv*(4 if mat=='felt' else 32))/(4 if mat=='felt' else 32),b.rc)
                    if hero and mat=='tile' and sl>.3 and k.area>12: s.patches(M,k,a,bb,c,E,d,t,b,r)
                    if ov and hero: M.add('frame',np.c_[v,E+h-.14],f[:,::-1],v if not getattr(b,'ty',None) else v*0,(225,220,210))
                if ov and (hero or not getattr(b,'ty',None)):
                    c=np.array(g.exterior.coords);c=np.array(shapely.segmentize(LineString(c),1.5 if not getattr(b,'ty',None) else 9 if b.rs=='flat' else 60).coords) if hero else c
                    if getattr(b,'ty',None) and len(P)>1: # only split where the roof bends
                        c=np.array([q_ for a,d in zip(c,c[1:]) for q_ in [a]+bend(P,a,d)]+[c[-1]])
                    for a,d in zip(c,c[1:]):
                        ha,hd=E+hp(P,a),E+hp(P,d)
                        if b.p.buffer(-.02).contains(Point((a+d)/2)): continue
                        if len(pcs)>1 and getattr(b,'ty',None) and any(q2 is not q and hp(P2,(a+d)/2)>hp(P,(a+d)/2)+.12 and q2.distance(Point((a+d)/2))<ov+.02 for q2,P2 in pcs): continue # hidden behind a higher gable
                        M.quad('frame' if hero else 'wood',(*a,ha-.15),(*d,hd-.15),(*d,hd),(*a,ha),(215,210,200) if b.style!='func' else (90,84,78),[(0,0)]*4 if getattr(b,'ty',None) else None)
            if getattr(b,'stack',False): cc=np.array(q.centroid.coords[0]);h=hp(P,cc);bx(M,'brick',cc,(1,0),(0,1),.8,.6,E+h-.8,E+h+.9,(165,92,70));bx(M,'brick',cc,(1,0),(0,1),.92,.72,E+h+.65,E+h+.78,(150,84,66))
            if getattr(b,'ty',None):
                if hero: homes.roofbits(s,b,M,q,P,E,q.area>=max(k.area for k,_ in pcs)-.01,r)
                continue
            # ridge tiles, chimneys, dormers
            if len(P)>=2 and math.hypot(*P[0][:2])>.05 and b.rs in('gabled','half-hipped','hipped') and not (b.part and b.minh>0) and b.style!='shed':
                o=obb(q);v2=np.array([-P[0][0],-P[0][1]]);v2=unit(v2);ax=np.array([-v2[1],v2[0]]);c=np.array(q.centroid.coords[0]);qq=np.array(q.exterior.coords);lo,hi=(qq@ax).min(),(qq@ax).max();sl=math.hypot(P[0][0],P[0][1])
                # ridge position on v2
                rv=(P[0][2]-P[1][2])/(2*sl) ;rh=P[0][2]-sl*rv
                mk=lambda u:ax*u+v2*rv
                if hero and b.rs=='gabled' and b.rm=='tile': # ridge tiles only where the two slopes really meet
                    l=LineString([mk(lo-.06),mk(hi+.06)]).intersection(R)
                    for l in ([l] if l.geom_type=='LineString' else getattr(l,'geoms',[])):
                        if l.geom_type!='LineString' or l.length<.5: continue
                        m=np.array(l.interpolate(.5,True).coords[0])
                        if hp(P,m)>rh-.05: bx(M,b.rm,m,ax,v2,l.length,.24,E+rh-.06,E+rh+.08,tuple(x*.86 for x in b.rc))
                unit_=getattr(b,'unit',None);old=b.style in('old','timber','b1900','func') and not b.sacral and not getattr(b,'rest',False)
                if old and hi-lo>4.5:
                    m=1 if hi-lo<12 else 2 if hi-lo<26 else 3
                    for k in range(m):
                        u=(lo+.75 if (b.id//10**11)%2 or m>1 and k==0 else hi-.75) if unit_ and k<2 else lo+(hi-lo)*((k+.5)/m+r.uniform(-.08,.08));cc=mk(u)+v2*r.choice([-.45,.45,0])
                        h=hp(P,cc)
                        if q.contains(Point(cc).buffer(.45)) and h>.8:
                            w=r.choice([.62,.75,.9]);ct=E+min(rh,h+.5)+r.uniform(.75,1.15);cb=r.choice([(165,92,70),(150,84,66),(176,112,84),(196,186,170)])
                            bx(M,'brick',cc,ax,v2,w,.55,E+h-.7,ct,cb);bx(M,'brick',cc,ax,v2,w+.1,.65,ct-.22,ct-.1,tuple(v*.9 for v in cb))
                            if hero:
                                for dd in((-.17,.17) if w<.8 else (-.26,0,.26)): bx(M,'tile',cc+ax*dd,ax,v2,.18,.18,ct,ct+.28,(170,95,70))
                W=np.ptp(qq@v2);top=min(sl*W/2,hp(P,np.array(q.centroid.coords[0]))+.3)
                if hero and old and top>2.9 and hi-lo>4.5:
                    n=max(1,int((hi-lo)/3.3));sk=r.random()<.22 and b.style!='timber';few=b.L==1 or b.style in('old','timber')
                    if few: n=max(1,min(n,int((hi-lo)/4.6)))
                    for sg,pl in((1,P[0]),(-1,P[1])):
                        kv=unit_ and b.fac['kvist'] and not few and hi-lo>8 and v2@unit_['n']*sg>.9
                        if kv:
                            e0=max((qq@v2)*sg)*sg;w0=ax*(lo+hi)/2+v2*(e0-sg*.1)
                            if q.buffer(.05).contains(Point(w0)) and q.contains(Point(w0-v2*sg*3)): s.dormer(b,M,ax*sg,v2*sg,w0,E,pl,False,3.1,2.35,1.15)
                            else: kv=False
                        for k in range(n):
                            if n>4 and (k+b.id)%2 or r.random()<(.25 if few else .1): continue
                            u=lo+(hi-lo)*(k+.5)/n;vv=rv+sg*(top*(.7 if few else .74))/sl;w0=ax*u+v2*vv
                            if kv and abs(u-(lo+hi)/2)<2.6: continue
                            if not q.contains(Point(w0).buffer(.85)) or abs(hp(P,w0)-(pl[0]*w0[0]+pl[1]*w0[1]+pl[2]))>.03 or hp(P,w0)+1.9>top+.25: continue
                            s.dormer(b,M,ax*sg,v2*sg,w0,E,pl,sk)
    def patches(s,M,k,a,bb,c,E,d,t,b,r):
        """groups of replaced or weathered tiles, a little lighter or darker than the rest"""
        q=np.array(k.exterior.coords);x,y=q@t,q@d;L=math.sqrt(1+a*a+bb*bb)
        for _ in range(min(6,int(k.area/12)+1)):
            w,h=r.randint(2,9)*.2,r.randint(1,5)*.33/L;u=round(r.uniform(x.min(),x.max())/.2)*.2;v=-round(r.uniform(-y.max(),-y.min())*L/.33)*.33/L
            P=[t*(u+i*w)+d*(v+j*h) for i,j in((0,1),(1,1),(1,0),(0,0))]
            if k.buffer(-.1).contains(Polygon(P)): f=r.choice([.8,.86,.9,1.1,1.16]);M.add(b.rm,[(*p,E+a*p[0]+bb*p[1]+c+.018) for p in P],[(0,1,2),(0,2,3)] if t[0]*d[1]-t[1]*d[0]<0 else [(0,2,1),(0,3,2)],[(p@t,-(p@d)*L) for p in P],tuple(min(255,z*f) for z in b.rc))
    def dormer(s,b,M,ax,n,c,E,P,sky,w=1.3,h=1.45,rg=.5):
        """c: point on roof where the dormer face stands; n: outward (down slope)"""
        sl=math.hypot(P[0],P[1]);h0=E+P[0]*c[0]+P[1]*c[1]+P[2];t=np.array([-n[1],n[0]])
        if sky: # roof window flush with slope
            up=-n;L=math.sqrt(1+sl*sl);a,bb=c-t*.4,c+t*.4;dz=1.1*sl/L;dd=up*1.1/L;o=.07
            M.quad('glassroof',(*(a),h0+o),(*(bb),h0+o),(*(bb+dd),h0+dz+o),(*(a+dd),h0+dz+o),(70,84,96))
            for e0,e1 in((a,a+dd),(bb,bb+dd)): M.quad('metal',(*(e0-t*.05),h0+o+.02),(*(e0+t*.05),h0+o+.02),(*(e1+t*.05),h0+dz+o+.02),(*(e1-t*.05),h0+dz+o+.02),(60,62,64))
            return
        big=w>2;dep=(h+rg-.05)/sl;a,bb=c-t*w/2,c+t*w/2;z1=h0+h
        fm,fcol=(b.wm,b.wc) if big else ('plaster' if b.wm=='plaster' else 'wood',(235,232,224));M.quad(fm,(*a,h0-.35),(*bb,h0-.35),(*bb,z1),(*a,z1),fcol)
        for q,f in((a,False),(bb,True)):
            k=q-n*(h/sl);tr=[(*q,h0),(*q,z1),(*k,z1)];M.add('slate',tr,[(0,1,2)] if not f else [(0,2,1)],[(0,0),(0,h),(h/sl,h)],(120,120,122))
        q0,q1=c+n*.15,c-n*dep
        for sg in(-1,1):
            e0,e1=q0+t*sg*(w/2+.12),q1+t*sg*(w/2+.12);P4=[(*e0,z1-.08),(*e1,z1-.08),(*q1,z1+rg),(*q0,z1+rg)]
            M.quad(b.rm,*(P4 if sg<0 else P4[::-1]),b.rc) if False else M.add(b.rm,P4,[(0,2,1),(0,3,2)] if sg<0 else [(0,1,2),(0,2,3)],[(0,0),(dep,0),(dep,.8),(0,.8)],b.rc)
        M.add(fm,[(*(a+n*.01),z1),(*(bb+n*.01),z1),(*(c+n*.01),z1+rg-.05)],[(0,1,2)],[(0,0),(1,0),(.5,1)],fcol)
        for x in((-.72,.72) if big else (0,)): s.addwin(c+t*x+n*.03,h0+.2 if not big else h0+.55,n,.95,1.1 if not big else 1.5,PANED if b.style in('old','timber') or not big else DANNE,(245,243,236),r=b.id)
    def addwin(s,p,z,n,w,h,ty,col,r=0,shop=None):
        """shop=(kind,number 0..1): the browser draws a shop interior behind the glass, see SHOP in materials.js"""
        s.win.append((p[0],p[1],z,n[0],n[1],w,h,ty,*col,(hash((round(p[0]*3),round(p[1]*3),round(z*3),r))%1000)/1000 if shop is None else 1+shop[0]+.03+.93*shop[1]))
    # ---------- walls ----------
    def wall(s,b,M,e,idx,z0,E,H,pcs,hero,r,flat):
        a,d,n,L=e['a'],e['d'],e['n'],e['L'];top=E+(getattr(b,'par',0) if flat else 0);mat,col=b.wm,b.wc
        if b.style=='gartner' and b.L<=3 and L>12: pass
        pt=lambda x,z,o=0:(*(a+d*x+n*o),z)
        nbtop=min([k.z+k.eave for k in e['nb']],default=None) if e['nb'] else None
        e['eav']=True;e['sl']=0 if flat or not pcs or len(pcs[0][1])<2 else math.hypot(*pcs[0][1][0][:2])
        # gable/profile part above eave
        if not flat:
            ts={0,L}
            for q,P in pcs:
                for i in range(len(P)):
                    for j in range(i):
                        A,Bq,C=[P[i][k]-P[j][k] for k in range(3)];f0=A*a[0]+Bq*a[1]+C;f1=A*d[0]+Bq*d[1]
                        if abs(f1)>1e-9 and .02<-f0/f1<L-.02: ts.add(-f0/f1)
            if getattr(b,'meas',None) and len(pcs)>1: # pieces of different height: upright steps in the wall
                for q,_ in pcs:
                    for v in np.array(q.exterior.coords):
                        x=float((v-a)@d)
                        if abs((v-a)@n)<.15: ts|={k for k in(x-.03,x+.03) if .02<k<L-.02}
            elif b.rs=='multi' or getattr(b,'ty',None) and len(pcs)>1: ts|={float(x) for q,_ in pcs for v in np.array(q.exterior.coords) for x in [(v-a)@d] if abs((v-a)@n)<.1 and .02<x<L-.02}
            ts=sorted(ts);hs=[H(a+d*min(max(t,.03),L-.03)) for t in ts];hs=[h if h>.05 else 0 for h in hs]
            e['eav']=max(hs)<=.15
            if max(hs)>.15:
                poly=Polygon([(0,0),(L,0)]+[(t,h) for t,h in zip(ts[::-1],hs[::-1]) ]).buffer(0);gm,gc=(mat,col)
                if b.style=='func' and False: gm='wood'
                for g in polys(poly):
                    v,f=tri(g);P3=np.array([pt(x,E+y) for x,y in v]);M.add(gm,P3,f,np.c_[v[:,0],v[:,1]+E],gc)
                gh=max(hs)
                if getattr(b,'ty',None):
                    if hero and not e['nb'] and b.style!='shed': homes.gable(s,b,M,e,E,ts,hs)
                elif hero and getattr(b,'meas',None) and not e['nb'] and gh>2.6 and L>2.4 and not b.sacral and b.style!='shed': # upper floors in the high part of the wall
                    nx=max(1,round(L/2.7));fh=max(2.5,min(3.4,b.fh));z=.75
                    while z+1.5<gh and z<40:
                        for i in range(nx):
                            x=L*(i+.5)/nx
                            if min(np.interp(x-.62,ts,hs),np.interp(x+.62,ts,hs))>z+1.5: s.addwin(a+d*x+n*.02,E+z,n,1.0,1.35,PANED if b.style in('old','timber') else DANNE if b.style=='b1900' else SQUARE,(244,242,236));bx(M,'granite',a+d*x+n*.04,d,n,1.2,.14,E+z-.08,E+z-.01,(200,196,188))
                        z+=fh
                elif hero and not e['nb'] and gh>3 and b.minh==0 and not b.sacral and not getattr(b,'raad',False) and b.style not in('shed',):
                    tm=ts[hs.index(gh)];k=1 if gh<4.5 else 2
                    for x in([tm] if k==1 else [tm-1.1,tm+1.1]):
                        if .8<x<L-.8: s.addwin(a+d*x+n*.02,E+.7,n,.95,1.3,PANED if b.style in('old','timber') else DANNE if b.style=='b1900' else SQUARE,(244,242,236));bx(M,'granite',a+d*x+n*.04,d,n,1.15,.14,E+.62,E+.69,(200,196,188))
                if hero and (b.sacral or getattr(b,'raad',False)) and not e['nb'] and gh>2.2 and L>3: # blind pointed niches as on Gothic brick gables (ESTIMATED number and size)
                    k=5 if L>9 else 3;w=min(1.15,L*.5/k);dk=tuple(v*.74 for v in col)
                    for i in range(k):
                        x=ts[hs.index(gh)]+(i-(k-1)/2)*w*1.45;hh=min(np.interp(x-w/2,ts,hs),np.interp(x+w/2,ts,hs))-.55-.35
                        if hh>w*1.3 and w/2<x<L-w/2: lancet(M,a,d,n,x,E+.35,w,hh,mat,dk,.02);lancet(M,a,d,n,x,E+.35,w*.62,hh*.86,'plaster',(206,196,178),.035) if i%2==(k//2)%2 else None
                if hero and b.style=='timber' and gh>1.5 and not e['nb']:
                    for t in np.arange(1,L,1.25): 
                        hh=np.interp(t,ts,hs)
                        if hh>.3: trim(M,'wood',a+d*t+n*.02,d,n,.16,.05,E,E+hh-.05,b.beam,False)
                    for z in(1.25,2.5):
                        k=[t for t in np.arange(.05,L,.05) if np.interp(t,ts,hs)>z+.1]
                        if k: trim(M,'wood',a+d*(k[0]+k[-1])/2+n*.018,d,n,k[-1]-k[0],.045,E+z-.08,E+z+.08,b.beam)
                    bx(M,'wood',(a+a+d*L)/2+n*.02,d,n,L,.06,E-.1,E+.1,b.beam)
        if e['nb'] and nbtop>=E-.6 or L<.35 : 
            if not e['nb'] or nbtop<E+3: M.quad(mat,pt(0,z0),pt(L,z0),pt(L,top),pt(0,top),col,[(0,z0),(L,z0),(L,top),(0,top)])
            return
        if not hero:
            plain=b.style=='shed' or getattr(b,'ty',None) in('industry','hall','market') or L<2.2 or e['nb'] or b.minh>0
            if plain: M.quad(mat,pt(0,z0),pt(L,z0),pt(L,top),pt(0,top),col,[(0,z0),(L,z0),(L,top),(0,top)]);return
            nb=max(1,round(L/{'timber':1.9,'old':2.2,'b1900':2.3,'func':3.0,'m70':3.2,'new':2.9,'gartner':3}[b.style]));zb=b.z;h=E-zb
            M.quad(mat,pt(0,z0),pt(L,z0),pt(L,zb),pt(0,zb),tuple(c*.8 for c in col))
            M.quad(mat+'_w',pt(0,zb),pt(L,zb),pt(L,E),pt(0,E),col,[(0,zb),(L,zb),(L,E),(0,E)],uv1=[(0,0),(nb,0),(nb,b.L),(0,b.L)])
            if top>E: M.quad(mat,pt(0,E),pt(L,E),pt(L,top),pt(0,top),col)
            return
        ps=[]
        for l in s.passages:
            if l.distance(LineString([a,a+d*L]))<2: # the stretch of wall that the passage, 3.24 m wide and often oblique, takes away
                X=LineString([a,a+d*L]).intersection(ride.openings([l])[0].buffer(1.64,cap_style='flat',join_style='mitre'))
                if not X.is_empty and X.length>.05: t=(shapely.get_coordinates(X)-a)@d;ps.append((t.min()-.28,t.max()+.28))
        cut=[] # blank wall where a gateway comes: ride.gate cuts the opening and lines it. Overlapping gateways share one blank
        for x0,x1 in sorted(ps):
            if cut and x0<cut[-1][1]+.3: cut[-1][1]=max(cut[-1][1],min(L,x1))
            else: cut.append([max(0,x0),min(L,x1)])
        if cut:
            x=0
            for x0,x1 in cut+[[L,L]]:
                if x0-x>.3: k=dict(e);k.update(a=a+d*x,b=a+d*x0,L=x0-x);s.wall_sub(b,M,k,z0,E,top,r)
                elif x0>x: x1=max(x0,x1);M.quad(mat,pt(x,z0),pt(x0,z0),pt(x0,top),pt(x,top),col,[(x,z0),(x0,z0),(x0,top),(x,top)])
                if x1>x0:
                    y=z0 if b.minh<=2.4 else b.z+min(3.3,E-b.z-.5)
                    M.quad(mat,pt(x0,y),pt(x1,y),pt(x1,top),pt(x0,top),col,[(x0,y),(x1,y),(x1,top),(x0,top)])
                x=x1
            return
        s.hero_wall(b,M,e,z0,E,top,r,pt,nbtop)
    def wall_sub(s,b,M,e,z0,E,top,r):
        a,d,n=e['a'],e['d'],e['n'];s.hero_wall(b,M,e,z0,E,top,r,lambda x,z,o=0:(*(a+d*x+n*o),z),None)
    def hero_wall(s,b,M,e,z0,E,top,r,pt,nbtop):
        a,d,n,L,st=e['a'],e['d'],e['n'],e['L'],b.style;segs=s.fr.find(a,d,n,L) if not e['nb'] else []
        if getattr(b,'ty',None) and not segs: homes.wall(s,b,M,e,z0,E,top);return
        if segs and st in('shed','gartner'): st='m70'
        mat,col=b.wm,b.wc;front=e is b.front or e['st']<9;G=b.z
        if st=='gartner': gartner.wall(s,b,M,e,z0,E,top);return
        R=rng(b.id*31+int(a[0]*10)+int(a[1]*10));church=b.t.get('building') in('church','cathedral') or b.part and getattr(b,'parent',None) is not None and b.parent.t.get('building') in('church','cathedral')
        q=lambda x0,x1,y0,y1,m=mat,c=col:M.quad(m,pt(x0,y0),pt(x1,y0),pt(x1,y1),pt(x0,y1),c,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]) if x1-x0>.005 and y1-y0>.005 else None
        gz=float(dtm(*(a+d*L/2+n*.5)))
        if b.minh>0 and not segs or st=='shed' or e['nb']: 
            q(0,L,z0,top)
            if e['nb'] and nbtop is not None and st in('old','timber','b1900','func') and not b.sacral and b.minh==0 and L>3: # rear windows that look out over a lower neighbour
                m=max(1,round(L/3))
                for fl in range(b.L):
                    zz=G+(b.g+b.fh*(fl-1) if fl else 0)+.85
                    if zz>nbtop+.35 and zz+1.35<E-.1:
                        for k in range(m): s.addwin(a+d*(L*(k+.5)/m)+n*.02,zz,n,1.05,1.35,PANED if st in('old','timber') else DANNE,(240,238,230),b.id)
            if st=='shed' and L>2.2 and front: s.addwin(a+d*L*.5+n*.02,(zg:=max(G+.1,gz+.11)),n,min(2.4,L-.6),min(2.05,max(1.7,E-zg-.1)),GARAGE,(225,222,214))
            return
        cfg={ # bay, win w, win h, sill, type, frame, recess
         'timber':(1.9,.95,1.15,.75,PANED,(240,238,230),.05),'old':(2.15,1.0,1.45,.8,PANED,(244,242,236),.1),'b1900':(2.25,1.1,1.85,.8,DANNE,(244,243,238),.14),
         'func':(3.1,1.75,1.4,.85,SQUARE,(236,234,228),.12),'m70':(3.0,2.1,1.5,.85,SQUARE,(70,64,60),.12),'new':(2.7,1.5,2.05,.35,TALL,(44,46,50),.2),'gartner':(2.9,1.45,2.15,.25,TALL,(40,42,46),.2)}[st]
        cfg=getattr(b,'cfg',None) or cfg;raad=getattr(b,'raad',False);plain=getattr(b,'plain',False)
        bay,ww,wh,sill,ty,fc,rec=cfg
        fac=b.fac;un=getattr(b,'unit',None);holes=[];WC=tuple(min(255,v*1.06+6) for v in col)
        if (st=='b1900' or fac.get('seen')) and not raad: fc=fac['win']
        if st in('old','timber') and not plain: fc=fac['win'] if fac.get('seen') else rng(b.id+5).choice([(244,242,236),(244,242,236),(52,84,70),(120,48,42),(70,96,112)])
        if church:
            nb=max(1,int(L/4.2));gy=G+min(3.2,b.eave*.3);gh=min((E-gy)*.72,9)
            q(0,L,z0,G+.9,'granite',(176,170,160))
            x=0
            for k in range(nb if L>2.6 and b.eave>4 else 0):
                c=L*(k+.5)/nb;w=min(1.7,L/nb*.45);q(x,c-w/2,G+.9,top);q(c-w/2,c+w/2,G+.9,gy);q(c-w/2,c+w/2,gy+gh,top);s.reveal(M,pt,mat,tuple(v*.92 for v in col),c-w/2,c+w/2,gy,gy+gh,.35);s.addwin(a+d*c-n*.33,gy,n,w,gh,GOTHIC,(210,205,196));x=c+w/2
                s.arch(M,pt,mat,col,c,w,gy+gh)
                if k<nb and nb>1: bx(M,'brick',a+d*(L*k/nb)+n*.35,d,n,.75,.9,z0,G+b.eave*.72,tuple(v*.97 for v in col));
            q(x,L,G+.9,top)
            bx(M,mat,a+d*L/2+n*.08,d,n,L,.3,E-.5,E-.05,tuple(v*.95 for v in col));return
        nb=max(1,round(L/bay)) if L>1.5 else 0
        if L<1.5: q(0,L,z0,top);return
        shops=[(t,x) for pp,t in s.shopof.get(id(getattr(b,'parent',b)),[]) for x in [(np.array(pp)-a)@d] if -2<x<L+2 and abs((np.array(pp)-a)@n)<10]
        if plain or raad: shops=[]
        # which shops belong to this wall: nearest front edge
        shop=front and bool(shops) and e['st']<12 and st!='gartner' or front and b.core and b.L>=2 and e['st']<8 and st in('b1900','m70','new','func') and not plain and not raad and R.random()<.55 and L>4 and st!='timber' and not getattr(b,'rest',False)
        if un and un['main'] and e['st']<10 and L>4 and st!='timber' and not plain and d@un['d']>.9 and R.random()<.8: shop=True
        if un and not un['main'] and not shops: shop=False
        if segs: shop=True
        kind=shopkind(shops[0][0]) if shops else R.choice([0,0,2,2,1,3]);sr=R.random()
        if st=='gartner': shop=b.sid in(116964,349630) and front and L>20 and bool(shops or b.sid==116964)
        cs=[L*(k+.5)/nb for k in range(nb)];doorbay=nb//2 if nb<8 else None
        doors=set() if not front and not(st=='gartner') else {nb//2} if nb<9 else {k for k in range(nb) if k%6==3}
        row=st=='gartner' and b.sid in ROWS
        if row: unitn=max(1,round(L/5.6));doors={int((k+.3)*nb/unitn) for k in range(unitn)} if L>12 else set()
        y=G;x_wins=[];cs0=cs;doors0=doors;nb0=nb
        import walls;mw=walls.rows(b,a,e['c'] if 'c' in e else a+d*L) if not(row or raad or plain or st=='gartner') else None
        q(0,L,z0,G+.02)
        def seen(fl,f0,f1):
            """openings of this floor as they were measured in the slanted photos"""
            o=[]
            for z,h,w in mw:
                if f0-G<=z+h/2<f1-G: o+=[(c,w_,(.12 if dr else max(.12,G+z-f0)),(min(2.15,f1-f0-.35) if dr else h),dr) for c,w_,dr in w]
            o.sort();r=[]
            for c,w_,sy,h,dr in o: # never over each other or over the corner
                lo=(r[-1][0]+r[-1][1]/2+.18) if r else .15;x0=max(c-w_/2,lo);x1=min(c+w_/2,L-.15)
                if x1-x0>.38: r.append(((x0+x1)/2,x1-x0,sy,h,dr))
            if fl==0 and front and L>4.2 and not any(v[4] for v in r): # a front needs its door: in the widest gap, else in place of a window
                ed=[0]+[v for q_ in r for v in(q_[0]-q_[1]/2,q_[0]+q_[1]/2)]+[L];gp=max(range(0,len(ed),2),key=lambda i:ed[i+1]-ed[i])
                if ed[gp+1]-ed[gp]>1.7: r.append(((ed[gp]+ed[gp+1])/2,1.05,.12,2.1,1));r.sort()
                elif len(r)>2: i=len(r)//2;v=r[i];r[i]=(v[0],max(.95,min(v[1],1.15)),.12,2.1,1)
            return r
        plh=.45 if st in('old','b1900','func') else .25;F1=min(G+b.g,E);rise=0
        for fl in range(b.L):
            f0=y;f1=min(y+(b.g if fl==0 else b.fh),E) if fl<b.L-1 else E;x=0;cs,doors,nb=cs0,doors0,nb0;sw=None
            if fl==0 and segs: f1=min(max(f1,max(g for g,_ in s.fr.levels(a,d,n,segs,G))+3.05),E-.25 if b.L>1 else E);s.fr.ground(s,b,M,R,segs,q,pt,a,d,n,L,G,f1,gz,mat,col,holes);cs1,doors1=[],set();y=f1;continue
            if mw is not None and not(fl==0 and shop): sw=seen(fl,f0,f1);cs=[v[0] for v in sw];doors={i for i,v in enumerate(sw) if v[4]} if fl==0 else set();nb=max(1,len(cs))
            if fl==0: cs1,doors1=cs,doors
            if fl==0 and L>1.5: # the street may climb along the wall: what opens at ground level follows the ground outside, and the floor above makes a little room
                gx=np.linspace(.1,L-.1,max(3,int(L/1.5)));gv=np.max([dtm(a[0]+d[0]*gx+n[0]*v,a[1]+d[1]*gx+n[1]*v) for v in(.3,.8)],0)+.1;gl=lambda x0,x1:float(np.max(np.interp([x0,(x0+x1)/2,x1],gx,gv)))
                up=max([gl(max(0,c-.5),min(L,c+.5)) for c in cs],default=G)-G
                if up>.2 and fl<b.L-1: # never into the windows above: their measured place stays
                    hi=(E if b.L==2 else f1+b.fh)-1.95 if mw is None else min([G+z-.14 for z,h_,w_ in mw if z+h_/2>=f1-G and w_],default=E-1.95)
                    f1=max(f1,min(f1+min(up-.1,1.0),hi))
                rise=f1-F1;F1=f1
            for k,c in enumerate(cs):
                w,h,sy,t,rc=ww,wh,sill if fl!=1 else max(min(sill,.3),sill-rise),ty,rec;maxw=L/nb-.25;fcol=fc
                if sw: maxw=sw[k][1]
                if fl==0 and k in doors: 
                    w,h,sy,t=(1.05,2.15,.12,DOOR) if st in('old','timber','b1900','func') else (1.3,2.3,.05,GDOOR);rc=.18
                    if st in('b1900',) and b.core and not shop: w,h=1.3,2.7
                    if t==DOOR and st in('old','timber') and b.L<3: h=1.98
                    if shop and not(st=='b1900' and len(doors)==1 and nb>4 and R.random()<.5): t=GDOOR;w=max(w,1.15)
                    fcol=R.choice([(60,84,72),(110,44,38),(46,58,84),(92,70,50),(40,40,42)]) if t==DOOR else fc
                elif fl==0 and shop: w,h,sy,t,rc=min(L/nb-.35,3.2),min(b.g-.75,2.7),.35,SHOP,.25;fcol=(38,40,42) if sr<.5 else (70,52,40) if sr<.75 else (58,74,66)
                elif st=='m70' and (b.id%3)==0: w=maxw
                elif st in('new','gartner') and (k*7+fl*3+b.id)%4==0 and not row: w=.85
                elif st=='gartner' and row: w=1.3 if (k+fl)%2 else .9
                elif st=='new' and (k+b.id)%5==0: w=2.0
                if sw: w,h,sy=(sw[k][1],sw[k][3],sw[k][2]) if not sw[k][4] else (min(sw[k][1],1.9),h,sy)
                w=min(w,maxw,L-.3);h=min(h,f1-f0-sy-.2)
                if h<.5: continue
                if fl==0:
                    dr=t in(DOOR,GDOOR);lo=gl(c-w/2,c+w/2)+(.02 if dr else .12 if t in(SHOP,TALL) else .3)
                    if lo>f0+sy:
                        h0=h;sy=lo-f0;h=min(h0,f1-f0-sy-(.12 if not shop else .3 if dr else .56))
                        if h<(1.85 if dr else .5): continue # no room left above the ground here: closed wall
                x0,x1,y0,y1=c-w/2,c+w/2,f0+sy,f0+sy+h
                if raad and t==GOTHIC: s.arch(M,pt,mat,col,c,w,y1)
                if st=='old' and mat=='plaster' and t in(PANED,DOOR) and not plain:
                    sc=(238,235,226) if sum(col)<600 else (212,206,192)
                    for u0,u1,v0,v1 in((x0-.11,x0,y0,y1+.11),(x1,x1+.11,y0,y1+.11),(x0,x1,y1,y1+.11)): trim(M,'plaster',a+d*(u0+u1)/2+n*.012,d,n,u1-u0,.03,v0,v1,sc,False)
                q(x,x0,f0,f1);q(x0,x1,f0,y0);q(x0,x1,y1,f1);s.reveal(M,pt,mat,tuple(v*.9 for v in col) if mat!='plaster' else tuple(min(255,v*1.03) for v in col),x0,x1,y0,y1,rc)
                s.addwin(a+d*c-n*(rc-.02),y0,n,w,h,t,fcol,b.id,(kind,sr) if t==SHOP else (4,sr) if t==GDOOR and shop else None);x=x1;holes.append((x0,x1,y0,y1,fl,t))
                if t not in(DOOR,GDOOR,SHOP):
                    if st in('old','b1900','func','timber'): trim(M,'granite' if st!='timber' else 'wood',a+d*c+n*.03,d,n,w+.14,.16,y0-.07,y0,(206,202,194) if st!='timber' else b.beam)
                    elif st in('new','gartner','m70'): bx(M,'metal',a+d*c+n*.01,d,n,w+.02,.1,y0-.03,y0,(70,72,74))
                    if st=='b1900' and not raad:
                        lc=WC if mat=='plaster' else fac['light']
                        if mat=='plaster' or fac['sur']==2: # flat architrave
                            for u0,u1,v0,v1 in((x0-.13,x0,y0,y1+.13),(x1,x1+.13,y0,y1+.13),(x0,x1,y1,y1+.13)): M.quad('plaster',pt(u0,v0,.015),pt(u1,v0,.015),pt(u1,v1,.015),pt(u0,v1,.015),lc)
                        else:
                            M.quad('brick',pt(x0-.1,y1,.012),pt(x1+.1,y1,.012),pt(x1+.1,y1+.24,.012),pt(x0-.1,y1+.24,.012),tuple(v*.8 for v in col),[(y1,x0),(y1,x1),(y1+.24,x1),(y1+.24,x0)])
                            if fac['sur']==1: trim(M,'plaster',a+d*c+n*.03,d,n,.2,.08,y1,y1+.27,fac['light'],False)
                        if fl==1 and mat=='plaster' and f1-y1>.5: # the first floor carries the richest frames
                            trim(M,'plaster',a+d*c+n*.06,d,n,w+.42,.16,y1+.16,y1+.25,lc)
                            if fac['ped'] and k%2==0: M.add('plaster',[pt(x0-.18,y1+.25,.06),pt(x1+.18,y1+.25,.06),pt(c,y1+.25+w*.24,.06)],[(0,1,2)],[(0,0),(1,0),(.5,.3)],lc)
                        elif fl==0 or mat=='plaster' and fac['sur']: trim(M,'plaster' if mat=='plaster' else 'granite',a+d*c+n*.04,d,n,w+.3,.12,y1+.13,y1+.2,lc)
                    elif st=='func' and mat=='brick': M.quad('brick',pt(x0-.1,y1,.012),pt(x1+.1,y1,.012),pt(x1+.1,y1+.24,.012),pt(x0-.1,y1+.24,.012),tuple(v*.82 for v in col),[(y1,x0),(y1,x1),(y1+.24,x1),(y1+.24,x0)])
                if t in(DOOR,GDOOR):
                    bx(M,'granite',a+d*c+n*.25,d,n,w+.5,.55,gz-.3,max(y0,gz+.1),(190,186,178))
                    gd=float(dtm(*(a+d*c+n*.8)))
                    if y0-gd>.27 and not shop: bx(M,'granite',a+d*c+n*.42,d,n,w+.7,.85,gd-.3,gd+(y0-gd)*.5,(184,180,172))
                    if st=='gartner': bx(M,'metal',a+d*c+n*.6,d,n,w+1,1.2,y1+.15,y1+.25,(52,54,56),True)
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
            for k in range(int(L/.62)): bx(M,'brick',a+d*(.31+k*.62)+n*.09,d,n,.26,.2,E-.62,E-.22,tuple(v*.92 for v in col))
            bx(M,'granite',a+d*L/2+n*.1,d,n,L,.24,E-.22,E-.04,(222,206,172))
            for k in range(int(L/1.5)): bx(M,'brick',a+d*(.75+k*1.5)-n*.14,d,n,.8,.3,top,top+.8,col);bx(M,'granite',a+d*(.75+k*1.5)-n*.14,d,n,.9,.4,top+.8,top+.9,(222,206,172))
        cs,doors=cs1,doors1
        # plinth, cornice, bands, downpipes
        if st in('old','b1900','func','timber') and not shop: 
            x=0
            for k in sorted(doors)+[None]:
                x1=L if k is None else cs[k]-.6
                if x1-x>.05: bx(M,'granite' if st!='timber' else 'plaster',a+d*(x+x1)/2+n*.025,d,n,x1-x,.05,z0,G+plh,(122,118,114) if st!='old' else (96,92,90))
                x=cs[k]+.6 if k is not None else L
        if st in('b1900','old') and not raad:
            cm='plaster' if mat=='plaster' or fac['light'] and fac['sur']==2 else mat;cc=tuple(min(255,v*1.1+10) for v in col) if mat=='plaster' else fac['light'] if cm=='plaster' else tuple(v*.9 for v in col)
            if e['eav']:
                E0=E;E=E-(.23*e.get('sl',0)+.13 if e.get('sl') else 0) # stay below the roof, which comes down over the wall
                trim(M,cm,a+d*L/2+n*.07,d,n,L,.16,E-.36,E-.2,cc);trim(M,cm,a+d*L/2+n*.11,d,n,L,.24,E-.2,E-.02,cc)
                if fac['dent'] and front and st=='b1900':
                    m=int(L/.46)
                    for k in range(m): trim(M,cm,a+d*(L*(k+.5)/m)+n*.06,d,n,.15,.12,E-.49,E-.36,cc,False)
                E=E0
            if b.L>1 and st=='b1900': # string courses
                for fl in range(1,b.L):
                    z=F1 if fl==1 else G+b.g+b.fh*(fl-1)
                    if fl==1 or front and fac['sur']: [trim(M,cm,a+d*(u0+u1)/2+n*.04,d,n,u1-u0,.1,z-.1,z+.06,cc) for u0,u1 in homes.clear(L,holes,z-.1,z+.06) if u1-u0>L*.6]
            if front and st=='b1900':
                if mat=='plaster' and fac['rust'] and not shop: # rusticated ground floor
                    for z in np.arange(G+plh+.35,F1-.25,.42):
                        x=0
                        for x0,x1,y0,y1,fl,_ in [h for h in holes if h[4]==0 and h[2]-.02<z<h[3]+.2]+[(L,L,0,0,0,0)]:
                            if x0-.14-x>.12: M.quad('plaster',pt(x,z,.007),pt(x0-(.14 if x0<L else 0),z,.007),pt(x0-(.14 if x0<L else 0),z+.035,.007),pt(x,z+.035,.007),tuple(v*.62 for v in col))
                            x=x1+.14
                if fac['quoin'] and L>5:
                    z=G+(b.g if shop else plh)+.1;k=0
                    while z+.34<E-.55:
                        w=.5 if k%2 else .34
                        for x0 in(0,L-w): M.quad('plaster',pt(x0,z,.02),pt(x0+w,z,.02),pt(x0+w,z+.32,.02),pt(x0,z+.32,.02),WC if mat=='plaster' else fac['light'])
                        z+=.38;k+=1
        if st=='new' and b.L>2: bx(M,'concrete',a+d*L/2+n*.01,d,n,L,.05,F1-.08,F1+.1,(190,186,178))
        if st=='timber':
            bm=b.beam;zs=[G+plh]+[F1 if k==0 else G+b.g+b.fh*k for k in range(b.L-1)]+[E]
            def rail(z,h,o=.02,y=.055): # horizontal timber, broken by the openings
                x=0
                for x0,x1,y0,y1,fl,_ in sorted(k for k in holes if k[2]<z+h/2-.01 and k[3]>z-h/2+.01)+[(L,L,0,0,0,0)]:
                    if x0-x>.05: trim(M,'wood',a+d*(x+x0)/2+n*o,d,n,x0-x,y,z-h/2,z+h/2,bm)
                    x=x1
            rail(zs[0]+.06,.16);rail(E-.1,.2)
            for z in zs[1:-1]:
                rail(z,.2,.04,.1)
                for k in range(int(L/.95)): trim(M,'wood',a+d*(.47+k*.95)+n*.09,d,n,.14,.2,z-.24,z-.1,bm) if front else None # joist ends carry the upper floor
            for fl in range(b.L):
                z0_,z1_=zs[fl],zs[fl+1];H=sorted(k for k in holes if k[4]==fl);xs=[.08,L-.08]+[q for k in H for q in(k[0]-.08,k[1]+.08)];xs.sort()
                for p0,p1 in zip(list(xs),xs[1:]): # fill wide panels with more posts
                    if p1-p0>1.35 and not any(k[0]<(p0+p1)/2<k[1] for k in H): m=int((p1-p0)/1.05)+1;xs+=[p0+(p1-p0)*i/m for i in range(1,m)]
                last=-1
                for x in sorted(xs):
                    if x-last<.13 or x<.05 or x>L-.05: continue
                    last=x;trim(M,'wood',a+d*x+n*.02,d,n,.15,.05,z0_,z1_,bm,False)
                if H:
                    w=next((k for k in H if k[5]!=DOOR),None)
                    if w: rail(w[2]-.07,.14,.018,.05);rail(w[3]+.07,.14,.018,.05)
                for sg,x in((1,.16),(-1,L-.16)): # corner braces
                    far=min([abs((k[0] if sg>0 else k[1])-x) for k in H]+[1.6])-.16
                    if far>.45: x1=x+sg*min(far,1.1);o=.032;P4=[pt(x,z1_-.5,o),pt(x+sg*.17,z1_-.5,o),pt(x1,z0_+.12,o),pt(x1-sg*.17,z0_+.12,o)];M.quad('wood',*(P4[::-1] if sg>0 else P4),bm)
        if b.rs!='flat' and st!='timber':
            bx(M,'metal',a+d*L/2+n*.34,d,n,L,.12,E-.28*e.get('sl',0)-.1,E-.28*e.get('sl',0)+.02,(112,116,112),True) if e['eav'] else None
            if L>4 and e['eav'] and not(un and not front): bx(M,'metal',a+d*.25+n*.1,d,n,.09,.09,gz,E-.28*e.get('sl',0)-.1,(112,116,112))
        if shop and not segs:
            bc=R.choice([(36,38,40),(52,44,38),(30,50,58),(96,34,30),(228,224,214),(40,62,50)]);yb=G+min(max(b.g-.52,min(2.05,b.eave-.55)),3.1);yb=max(yb,min(max([k[3] for k in holes if k[4]==0],default=yb)+.03,E-.55))
            trim(M,'metal',a+d*L/2+n*.05,d,n,L-.3,.12,yb,yb+.44,bc);trim(M,'metal',a+d*L/2+n*.08,d,n,L-.24,.2,yb+.44,yb+.5,bc)
            if st in('old','b1900'): # timber shopfront: posts between the panes, panel below
                xs=[0.2]+[L*k/nb for k in range(1,nb)]+[L-.2]
                for x in xs: trim(M,'frame',a+d*x+n*.05,d,n,.22,.1,gz-.2,yb,bc,False)
            used=[]
            for t,x in shops[:6]:
                x=min(max(x,1.6),L-1.6) if L>3.4 else L/2
                if any(abs(x-u)<3 for u in used): continue
                used.append(x);
                if st in('old','timber','b1900') and b.core: q0=a+d*min(x+1.9,L-.3);bx(M,'metal',q0+n*.45,n,d,.9,.03,yb+1.0,yb+1.03,(30,30,32));bx(M,'metal',q0+n*.6,n,d,.58,.05,yb+.42,yb+.97,bc)
                w=min(4.2,L-.5,.6+len(t['name'])*.26);s.signs.append([*(a+d*x+n*.13),yb+.02,*n,w,.4,t['name'],1 if sum(bc)<400 else 0]);t['_used']=1
            if R.random()<.3 and st!='new' and yb-.68-gz>2.05: # room to walk under it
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
def shopkind(t):
    """what the window shows: 0 clothes, 1 food and drink, 2 goods, 3 clean"""
    s=t.get('shop','');a=t.get('amenity','')
    if s in('clothes','shoes','boutique','fashion','fabric','bag','fashion_accessories','sports','outdoor','tailor','lingerie','second_hand','charity','department_store'): return 0
    if a in('restaurant','cafe','fast_food','bar','pub','ice_cream','nightclub') or s in('bakery','confectionery','chocolate','deli','wine','alcohol','tea','coffee','butcher','cheese','supermarket','convenience','greengrocer','pastry'): return 1
    if a in('bank','pharmacy') or t.get('tourism') or s in('hairdresser','beauty','optician','chemist','cosmetics','perfumery','massage','tattoo','mobile_phone','hearing_aids','travel_agency','estate_agent','dry_cleaning'): return 3
    return 2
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
    out.update(homes.protos(mk));return out
