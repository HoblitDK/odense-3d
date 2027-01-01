"""Gartnerbyen (Bolbro, 5200 Odense V): one layout shared by ground, buildings and props, so doors, paths, terraces and beds line up.
MAPPED (OpenStreetMap, read 2027-01-01): footprints, house numbers, paths, parking, grass yards, rain basin, playgrounds, bike sheds, conservatory and park pavilion.
ESTIMATED: floors (local plans 8-811 of 2017-11-01, 8-890 of 2019-03-06, 8-903 of 2019-10-30), brick colours, window rhythm, balconies, roofs,
terraces, beds, yard furniture, extra bike sheds, waste stations and new trees. Rules quoted as "lp 8-890 9.6" are paragraphs of those plans."""
import json,math,random,numpy as np,shapely
from common import *
# the three point blocks Trekloeveren, Gartnerbyen 2, 4 and 6: 89 flats, finished 2023. Six storeys follow from 5th-floor addresses in no. 2 and 4
TREK={855296:'6',855297:'2',855298:'4'}
TREK_TINT={855296:(204,184,154),855297:(182,150,124),855298:(178,170,160)} # ESTIMATED: related pale bricks, one tone for each "leaf"
ROWS={349634,349635,349636,349637,349638,349639,116965,116966,116967,116968,526526,349623,925801,925802,925803,256080}
OLD={871439}                # existing warehouse wing that lp 8-903 allows to be kept (college / flats)
SQUARE=(-982,-240)          # Gartnertorvet, shops face it (lp 8-811 7.8)
KIND={938335:'shed',938336:'shed',938337:'shed',15510:'shed',48546:'shed',7165:'glass',280606:'pavilion',855322:'hut',522527:'hut'}
SH7,TALL,SHOP,GDOOR=7,3,4,6
STEEL=(58,61,64);BRONZE=(92,76,60);LIGHT=(206,206,202);OAK=(168,128,90);GRAN=(190,186,178)
def rot(v): return np.array([-v[1],v[0]])
def rect(p,d,n,x0,x1,y0,y1): return Polygon([p+d*x0+n*y0,p+d*x1+n*y0,p+d*x1+n*y1,p+d*x0+n*y1])
class Busy(list):
    """taken areas with a 12 m hash so that lookups stay quick"""
    def __init__(s): s.h={}
    def cells(s,p):
        a,b,c,d=p.bounds
        return [(i,j) for i in range(int(a//12),int(c//12)+1) for j in range(int(b//12),int(d//12)+1)]
    def append(s,p):
        if p.is_empty: return
        list.append(s,p)
        for k in s.cells(p): s.h.setdefault(k,[]).append(p)
    def hit(s,p): return any(q.intersects(p) for k in s.cells(p) for q in s.h.get(k,()))
FX={} # what pictures show, by the last six digits of the building number (data/facades/gartner.json)
def seen(osm,table):
    """floors and roof shape from pictures go into the table; colours and balconies are kept in FX"""
    from facts import load_facts,norm
    F=load_facts();B=[(o['id']%1000000,poly_of(o)) for o in osm if o['type']!='node' and 'building' in o['t'] and o['id']%1000000 in table]
    B=[(i,p) for i,p in B if p is not None and B_BOX.contains(p.centroid)];T=STRtree([p for _,p in B]);V={}
    for o in osm:
        if o['type']=='node' and 'p' in o and 'addr:housenumber' in o['t'] and B_BOX.contains(Point(o['p'])):
            e=F.get(norm(o['t'].get('addr:street','')+o['t']['addr:housenumber']));j=T.query_nearest(Point(o['p']),max_distance=3) if e else ()
            if len(j): V.setdefault(B[j[0]][0],[]).append(e)
    for i,L in V.items():
        e=max(L,key=lambda q:sum(q is w for w in L));FX[i]=e;f,t,d,r=table[i];table[i]=(int(e.get('floors') or f),t,d,{'flat':'flat','gabled':'gable'}.get(e.get('roof'),r))
    return V
class House:
    """footprint, edges, entrances and style of one building"""
def houses(osm,ways,table):
    """all district buildings keyed by full OSM id; entrances from the mapped house numbers"""
    H={};allb=[]
    for o in osm:
        if o['type']=='node' or 'building' not in o['t']: continue
        p=poly_of(o)
        if p is None or not p.intersects(B_BOX.buffer(40)): continue
        p=shapely.geometry.polygon.orient(max(polys(p),key=lambda q:q.area).simplify(.06),1);allb.append((o['id'],p));sid=o['id']%1000000
        if sid not in table or not B_BOX.contains(p.centroid) or o['t'].get('building')=='shed': continue
        h=House();h.id=o['id'];h.sid=sid;h.p=p;h.L=table[sid][0];h.row=sid in ROWS;h.trek=sid in TREK;h.old=sid in OLD;h.ents=[];h.terr=[]
        r=random.Random(sid*7+1);h.bay=3.35 if h.trek else 4.05 if h.old else r.choice([3.1,3.3,3.55]);h.pat=r.choice(['LBNB','LNBL','BLNB','LBBN','BLB']);h.shift=r.choice([0,0,.34]);h.win=r.randrange(3);h.rail=r.randrange(3);h.relief=r.randrange(4);h.dark=r.random()<.4;h.bal=table[sid][2]
        h.fx=FX.get(sid,{})
        if 'rail' in h.fx: h.rail=h.fx['rail'];h.bal=max(h.bal,.5) if not h.row else h.bal
        if h.trek: h.pat='BLNL';h.shift=.0;h.win=0;h.rail=1;h.relief=3;h.dark=True;h.bal=1
        if h.old: h.pat='BB';h.win=1;h.relief=0;h.dark=False;h.bal=0
        q=np.array(p.minimum_rotated_rectangle.exterior.coords)[:4];u,v=q[1]-q[0],q[2]-q[1];h.ax=(u if np.linalg.norm(u)>np.linalg.norm(v) else v)/max(np.linalg.norm(u),np.linalg.norm(v));h.W=min(np.linalg.norm(u),np.linalg.norm(v));h.Len=max(np.linalg.norm(u),np.linalg.norm(v))
        H[o['id']]=h
    T=STRtree([p for _,p in allb]);WL=[w['l'] for w in ways if w['h'] not in('steps',)];WT=STRtree(WL)
    for h in H.values():
        xy=np.array(h.p.exterior.coords);h.E=[]
        for a,c in zip(xy,xy[1:]):
            L=float(np.linalg.norm(c-a))
            if L<.05: continue
            d=(c-a)/L;n=np.array([d[1],-d[0]]);e=dict(a=a,d=d,n=n,L=L,long=abs(d@h.ax)>.7)
            probe=rect(a,d,n,min(.3,L/3),L-min(.3,L/3),.12,1.3);e['blocked']=any(allb[i][0]!=h.id and allb[i][1].intersects(probe) for i in T.query(probe))
            e['way']=min((WL[i].distance(Point(a+d*L/2+n)) for i in WT.query(Point(a+d*L/2+n).buffer(18))),default=18);h.E.append(e)
        m=len(h.E)
        for i,e in enumerate(h.E): # shallow projections (bays) have convex corners at both ends and short returns
            q,r=h.E[i-1],h.E[(i+1)%m];cv=lambda s,t:s['d'][0]*t['d'][1]-s['d'][1]*t['d'][0]>.5
            e['kar']=not h.trek and 1.9<e['L']<4.2 and cv(q,e) and cv(e,r) and .8<q['L']<2.6 and .8<r['L']<2.6
    nodes=[(np.array(o['p']),str(o['t']['addr:housenumber'])) for o in osm if o['type']=='node' and 'addr:housenumber' in o['t'] and B_BOX.contains(Point(o['p']))]
    for p,num_ in nodes:
        c=[h for h in H.values() if h.p.distance(Point(p))<2.5]
        if not c: continue
        h=min(c,key=lambda h:h.p.distance(Point(p)));best=None
        for e in h.E:
            if e['L']<2.4 or e['blocked'] or h.row and not e['long']: continue
            x=(p-e['a'])@e['d']
            if h.trek: x=e['L']/2
            if not -.5<x<e['L']+.5: continue
            x=min(max(x,1.3),e['L']-1.3);sc=abs((p-e['a'])@e['n'])*(0 if h.trek else 1)+.35*e['way']-(.4*min(e['L'],9) if h.trek else 0)
            if best is None or sc<best[0]: best=(sc,e,x)
        if best: h.ents.append((best[1],float(best[2]),num_))
    for h in H.values():
        for e in h.E: e['ents']=sorted((x,t) for f,x,t in h.ents if f is e)
        f=sum((e['n']*len(e['ents']) for e in h.E),np.zeros(2));h.fn=f/max(np.linalg.norm(f),1e-6)
        h.U=[e['a']+e['d']*x for e,x,_ in h.ents]
    return H
def units(h,a,d,L):
    """borders of the single houses along one wall of a terrace"""
    x=sorted(float((p-a)@d) for p in h.U);x=[v for v in x if 1<v<L-1];c=[]
    for v in x:
        if not c or v-c[-1]>3.2: c.append(v)
    if len(c)<1: k=max(1,round(L/5.6));return [L*i/k for i in range(k+1)]
    b=[0]+[(p+q)/2 for p,q in zip(c,c[1:])]+[L]
    if len(c)>1 and b[1]>9: b.insert(1,b[1]/2)
    if len(c)>1 and L-b[-2]>9: b.insert(-1,(L+b[-2])/2)
    return b
def openings(h,a,d,n,L,long,kar,ents,fh):
    """openings of one wall for every floor: dicts x0,x1,sill,h,t (window type), k (role)"""
    F=[[] for _ in range(h.L)];R=random.Random(h.sid*31+int(a[0]*7)+int(a[1]*13))
    def add(fl,c,w,s,hh,t,k='win',**o):
        if w>.3 and c-w/2>.18 and c+w/2<L-.18 and all(c-w/2>q['x1']+.2 or c+w/2<q['x0']-.2 for q in F[fl]): F[fl].append(dict(x0=c-w/2,x1=c+w/2,s=s,h=hh,t=t,k=k,c=c,**o))
    if L<1.5: return F,[]
    if kar:
        for fl in range(h.L): add(fl,L/2,L-.5,.12,2.5,TALL,'kar')
        return F,[]
    if h.row:
        if not long:
            if L>6:
                for fl in range(h.L):
                    for c in(.27,.73):
                        if R.random()<.62: add(fl,L*c,.85,.9 if fl==0 else .3,1.35 if fl==0 else 2.0,TALL)
            return F,[]
        b=units(h,a,d,L);front=n@h.fn>.4
        for i,(u0,u1) in enumerate(zip(b,b[1:])):
            U=u1-u0;v=(int(abs(a[0]*3+a[1]))+i*5+h.sid)%3;m=(i%2);X=lambda t:u0+U*((1-t) if m else t)
            if U<2.6: continue
            if front:
                e=min(ents,key=lambda q:abs(q[0]-(u0+u1)/2),default=None);e=e if e and u0-.3<e[0]<u1+.3 else None
                if U>3.6: add(0,X(.26),1.5,.0,2.35,GDOOR,'door',num=e[1] if e else '',dep=.75)
                add(0,X(.7),min(1.7,U*.34),.85,1.4,SH7) if v else add(0,X(.7),min(1.5,U*.3),.2,2.1,TALL)
                for fl in range(1,h.L):
                    if v==0: add(fl,X(.26),.95,.3,2.0,TALL);add(fl,X(.7),1.45,.3,2.0,TALL)
                    elif v==1: add(fl,X(.5),min(2.4,U*.5),.75,1.55,SH7)
                    else: add(fl,X(.24),.8,.3,2.0,TALL);add(fl,X(.5),.8,.3,2.0,TALL);add(fl,X(.76),.8,.3,2.0,TALL)
            else:
                add(0,X(.4),min(2.7,U*.52),.06,2.3,TALL,'terr',u=(u0,u1));add(0,X(.84),.8,.9,1.45,TALL)
                for fl in range(1,h.L):
                    if (fl+v)%2: add(fl,X(.36),1.7,.1,2.3,TALL,'fr');add(fl,X(.78),.95,.5,1.8,TALL)
                    else: add(fl,X(.27),1.05,.5,1.8,TALL);add(fl,X(.7),1.45,.5,1.8,TALL)
        return F,b
    nb=max(1,round(L/h.bay));w=L/nb;E={}
    if nb==1 and not ents:
        for fl in range(h.L): add(fl,L/2,min(1.9,L-1.0) if h.trek else min(1.0,L-.8),.12 if h.trek else .3,2.35 if h.trek else 2.05,TALL,'corner' if h.trek else 'win')
        return F,[]
    for x,t in ents: E.setdefault(min(nb-1,max(0,int(x/w))),t)
    shop=n@unit(np.array(SQUARE)-(a+d*L/2))>.55 and np.linalg.norm(np.array(SQUARE)-(a+d*L/2))<48 and L>9 and h.sid in(116964,349630);north=n[1]>.55
    for k in range(nb):
        c=w*(k+.5);j=min((abs(k-q) for q in E),default=min(k,nb-1-k));ty='E' if k in E else h.pat[(j-(1 if E else 0))%len(h.pat)]
        if h.trek and not E: ty='BLNB'[k%4]
        for fl in range(h.L):
            s=h.shift*(1 if (fl+k)%2 else -1);up=fl*fh
            if ty=='E':
                if fl==0: add(0,c,2.2,0,2.5,GDOOR,'door',num=E[k],dep=1.15)
                else: add(fl,c,1.15,.25,fh-.55,TALL,'stair')
            elif shop and fl<2: add(fl,c,w-.55,.3,2.35,SHOP,'shop')
            elif h.old: add(fl,c,min(2.7,w-.7),.95,1.45,SH7)
            elif ty=='L':
                big=min(2.35,w-.7);bal=h.bal and not north and (h.trek or (k+(fl if h.rail==2 else 0)+h.sid)%2==0 or h.bal>=.9)
                add(fl,c,big,.08 if fl else .1,2.3,TALL,('bal' if fl else 'terr') if bal else 'fr' if fl and not north and k%2 else 'win')
            elif ty=='B':
                if h.win==1: add(fl,c+s,1.45,.85,1.45,SH7)
                else: add(fl,c+s,1.3,.3,2.05,TALL)
            else:
                if h.win==2: add(fl,c-.55,.72,.3,2.05,TALL);add(fl,c+.55,.72,.3,2.05,TALL)
                else: add(fl,c-s,.8,.3,2.05,TALL)
    return F,[]
SEEN=[0,0]
def measured(b,h,a,d,L,F):
    """windows read from the slanted photos take the place of the ones from the rules; doors, balconies and terraces stay (they hide the wall behind them in the photos)"""
    import walls
    r=walls.data().get(walls.key(a,a+d*L));SEEN[0]+=1
    if not r or r['cover']<.45: return
    O=[o for o in r['open'] if .5<o[2]<3.2 and .9<o[3]<2.75 and o[0]-o[2]/2>.2 and o[0]+o[2]/2<L-.2];by={}
    for o in O:
        fl=int((o[1]+o[3]/2)//b.fh)
        if 0<=fl<h.L: by.setdefault(fl,[]).append(o)
    if sum(len(v) for v in by.values())<max(2,.35*sum(o['k']=='win' for f in F for o in f)): return
    w=float(np.median([o[2] for o in O]));hh=float(np.median([o[3] for o in O]));SEEN[1]+=1
    for fl,v in by.items():
        if fl==0 and len(v)<2: continue
        keep=[o for o in F[fl] if o['k']!='win']
        for o in v:
            W=w if abs(o[2]-w)<.35*w else o[2];H=hh if abs(o[3]-hh)<.3*hh else o[3];x0,x1=o[0]-W/2,o[0]+W/2
            if all(x0>q['x1']+.2 or x1<q['x0']-.2 for q in keep): keep.append(dict(x0=x0,x1=x1,s=min(max(.08,o[1]-fl*b.fh),b.fh-H-.25) if b.fh-H>.35 else .1,h=min(H,b.fh-.4),t=TALL if H>1.65 else SH7,k='win',c=o[0]))
        F[fl][:]=keep
def unit(v): return v/max(np.linalg.norm(v),1e-9)
# ---------- ground layout ----------
def site(osm,ways,L,table):
    """paved and planted surfaces plus a list of objects. Everything here that is not in OSM is ESTIMATED"""
    U=lambda a:unary_union([p for p in a if not p.is_empty]) if a else Polygon()
    if not AREA.intersects(B_BOX): return {'surf':[],'obj':[],'H':{}}
    H=houses(osm,ways,table);S=[];O=[];busy=Busy();R=random.Random(11)
    lp=U([shapely.geometry.shape(f['geometry']).buffer(0) for f in json.load(open(raw('lp_gartnerbyen.json'),encoding='utf8'))['features']]);lp=shapely.affinity.translate(lp,-OE,-ON).buffer(1.5)
    near=[w for w in ways if w['l'].intersects(B_BOX)];way=U([w['l'].buffer(w['w']/2+.12,cap_style='flat') for w in near if w['h']!='steps'])
    bl=[];
    for o in osm:
        if o['type']!='node' and 'building' in o['t']:
            p=poly_of(o)
            if p is not None and p.intersects(B_BOX): bl.append(p)
    hard=U([way,U([p for p in L['walk']+L['cycle']+L['parking']+L['service']+L['road']+L['ballast'] if p.intersects(B_BOX)]),U(L['water']).intersection(B_BOX).buffer(1)]+[p for k,v in L['mat'].items() if k!='grass' for p in v if p.intersects(B_BOX)])
    free=lp.intersection(B_BOX).difference(U([p.buffer(.02) for p in bl])).difference(hard);shapely.prepare(free);goal=U([hard.intersection(lp.buffer(20))])
    def can(p,pad=0):
        q=p.buffer(pad) if pad else p
        return not busy.hit(q) and free.contains(q)
    def obj(k,p,ang=0,**o): O.append(dict(k=k,p=(float(p[0]),float(p[1])),a=float(ang),**o))
    plant=U([poly_of(o) for o in osm if o['type']!='node' and o['t'].get('natural')=='shrubbery' and B_BOX.contains(poly_of(o))]) # mapped shrub beds win over the parking area around them
    if not plant.is_empty:
        L['parking'][:]=[p.difference(plant) if p.intersects(plant) else p for p in L['parking']];S.append(('soil',plant))
    for h in H.values(): # paved corners below the corner balconies
        for e,f in zip(h.E,h.E[1:]+h.E[:1]) if h.trek else ():
            if e['d'][0]*f['d'][1]-e['d'][1]*f['d'][0]<-.5: c=f['a'];g=Polygon([c,c-e['d']*3.3,c-e['d']*3.3+f['d']*3.4,c+f['d']*3.4]).intersection(free);S.append(('slab',g));busy.append(g)
    for h in H.values(): # entrance paths to the nearest mapped path
        for e,x,t in h.ents:
            w=.75 if h.row else 1.15;c=e['a']+e['d']*x
            F,_=openings(h,e['a'],e['d'],e['n'],e['L'],e['long'],e['kar'],e['ents'],3);q=min((o for o in F[0] if o['k']=='door'),key=lambda o:abs(o['c']-x),default=None)
            if q: c=e['a']+e['d']*q['c']
            g=LineString([c+e['n']*.05,c+e['n']*15]).intersection(goal);r=g.distance(Point(c)) if not g.is_empty else None
            if r is None:
                near_=shapely.ops.nearest_points(goal,Point(c+e['n']*2.5))[0];y=np.array(near_.coords[0]);r=2.5
                if np.linalg.norm(y-c)<16: l=LineString([c+e['n']*2.2,y+unit(y-c)*.4]).buffer(w*.9,cap_style='square').intersection(free);S.append(('slab',l));busy.append(l)
            p=rect(c,e['d'],e['n'],-w,w,-.02,r+.15).intersection(free)
            if p.area>.3: S.append(('slab',p));busy.append(p)
    ALL=U([h.p for h in H.values()])
    for h in H.values(): # terraces
        for e in h.E:
            if e['L']<2.4 or e['blocked']: continue
            a,d,n=e['a'],e['d'],e['n'];F,_=openings(h,a,d,n,e['L'],e['long'],e['kar'],e['ents'],3)
            for o in F[0]:
                if o['k']!='terr': continue
                if h.row:
                    u0,u1=o['u']
                    for dp in(5.2,4.2,3.2,2.4):
                        g=rect(a,d,n,u0+.05,u1-.05,.05,dp)
                        if can(g): break
                    else: continue
                    t=rect(a,d,n,u0+.45,u1-.45,.0,min(dp-.5,2.6));S.append(('slab',t));busy.append(g);h.terr.append((a+d*o['c'],n))
                    for x in(u0,)+((u1,) if u1>e['L']-.1 else ()): obj('hedge',a+d*(x if x>0 else .2)+n*.3,pts=[tuple(a+d*min(max(x,.3),e['L']-.3)+n*.35),tuple(a+d*min(max(x,.3),e['L']-.3)+n*(dp-.1))],h=1.45,w=.38)
                    if dp>3: obj('hedge',a,pts=[tuple(a+d*(u0+.3)+n*(dp-.3)),tuple(a+d*(u1-1.35)+n*(dp-.3))],h=.95,w=.38)
                    if R.random()<.75: obj('set',a+d*o['c']+n*1.5,math.atan2(d[1],d[0])+R.uniform(-.1,.1),v=R.randrange(3))
                else:
                    g=rect(a,d,n,o['x0']-.45,o['x1']+.45,.05,2.7)
                    if not can(g): continue
                    S.append(('wood' if h.sid%3==0 else 'slab',g));busy.append(g);h.terr.append((a+d*o['c'],n))
                    for x in(o['x0']-.35,o['x1']+.35): obj('hedge',a,pts=[tuple(a+d*x+n*.25),tuple(a+d*x+n*2.69)],h=.95,w=.32)
                    obj('hedge',a,pts=[tuple(a+d*(o['x0']-.19)+n*2.53),tuple(a+d*(o['x1']+.19)+n*2.53)],h=.9,w=.32)
                    if R.random()<.7: obj('set',a+d*o['c']+n*1.25,math.atan2(d[1],d[0]),v=R.randrange(3))
    for h in H.values(): # planted edge zone along the facades (lp 8-890 9.14, 8-903 9.9)
        st=h.p.buffer(1.0 if h.row else 1.45,join_style='mitre').difference(h.p).intersection(free).difference(U(busy).buffer(.08))
        for p in polys(st.buffer(-.18).buffer(.18,join_style='mitre')):
            if p.area<1: continue
            S.append(('soil',p));obj('bedarea',p.centroid.coords[0],poly=np.array(p.exterior.coords).round(2).tolist(),s=h.sid)
        busy.append(st)
    # yards: the mapped grass areas between the blocks plus two that the map leaves blank
    yards=[]
    for o in osm:
        if o['type']!='node' and o['t'].get('landuse')=='grass' and 'building' not in o['t']:
            p=poly_of(o)
            if p is not None and p.area>170 and lp.buffer(-3).contains(p.representative_point()) and p.centroid.y<62: yards.append(p)
    parkU=U([poly_of(o) for o in osm if o['type']!='node' and o['t'].get('leisure')=='park' and poly_of(o) is not None]+yards).buffer(1)
    yards+=[q for q in polys(free.difference(U(list(busy))).difference(parkU).buffer(-3.2).buffer(3)) if q.area>170]
    def spot(p,r,tries=80,pad=0):
        q=p.buffer(-r)
        if q.is_empty: return None
        a,b,c,d=q.bounds
        for _ in range(tries):
            x=(R.uniform(a,c),R.uniform(b,d))
            if q.contains(Point(x)) and can(Point(x).buffer(r+pad)): return np.array(x)
    for y in yards:
        y=max(polys(y),key=lambda q:q.area);A=y.area;q=np.array(y.minimum_rotated_rectangle.exterior.coords);al=math.atan2(*(q[1]-q[0])[::-1])
        if A>420:
            c=spot(y,3.9)
            if c is not None: g=Point(c).buffer(3.7);S.append(('gravel',g));busy.append(g);obj('play',c+np.array([-.7,0]),al);obj('spring',c+np.array([2.5,1.2]),al);obj('spring',c+np.array([2.6,-1.2]),al+1)
            c=spot(y,2.3)
            if c is not None: g=rect(c,np.array([math.cos(al),math.sin(al)]),np.array([-math.sin(al),math.cos(al)]),-1.7,1.7,-1.7,1.7);busy.append(g);S.append(('gravel',g));obj('sand',c,al)
        for _ in range(1 if A<600 else 2 if A<2500 else 4):
            c=spot(y,2.7)
            if c is not None: g=Point(c).buffer(2.5);S.append(('slab',g));busy.append(g);obj('picnic',c,al);obj('bench',c+np.array([math.cos(al+1.57),math.sin(al+1.57)])*2.0,al+math.pi);obj('ytree',c+np.array([math.cos(al),math.sin(al)])*3.3,0,sc=.5)
        c=spot(y,2.6)
        if c is not None and A>300:
            for k in(-1,0,1): obj('bed',c+np.array([-math.sin(al),math.cos(al)])*k*1.75,al)
            g=Point(c).buffer(2.7);busy.append(g);S.append(('gravel',g))
        for _ in range(min(9,int(A/170))): # islands of perennials with a tree
            r=R.uniform(1.2,2.1);c=spot(y,r,30)
            if c is None: continue
            g=shapely.affinity.rotate(shapely.affinity.scale(Point(c).buffer(r),1,.68),math.degrees(al)+R.uniform(-20,20));S.append(('soil',g));busy.append(g);obj('bedarea',c,poly=np.array(g.exterior.coords).round(2).tolist()[::2],s=R.randrange(99),full=1);obj('ytree',c,0,sc=R.uniform(.45,.6),v=R.choice([0,2,2]))
        for _ in range(min(16,int(A/110))):
            c=spot(y,1.1,20)
            if c is not None: busy.append(Point(c).buffer(2.2));obj('ytree',c,0,sc=R.uniform(.42,.62),v=R.choice([0,1,2]))
    # bike sheds and waste stations next to the blocks that have none on the map (ESTIMATED, lp 8-890 9.12)
    have=[p.centroid for o in osm if o['type']!='node' and o['t'].get('bicycle_parking')=='shed' for p in [poly_of(o)] if p is not None]
    for kind,lx,ly in(('bshed',6.4,2.3),):
        for h in H.values():
            if kind=='bshed' and (h.row or h.old or any(h.p.distance(c)<14 for c in have)): continue
            if kind=='waste' and h.row and h.Len<60 and h.sid%2: continue
            best=None
            for e in h.E:
                if e['L']<2.4: continue
                for of in np.arange(3.1,10,.9):
                    for x in np.arange(-3,e['L']+3,1.5):
                        for ro in(0,1):
                            c=e['a']+e['d']*x+e['n']*(of+(lx/2-ly/2 if ro else 0));dd,nn=(e['n'],e['d']) if ro else(e['d'],e['n']);g=rect(c,dd,nn,-lx/2,lx/2,-ly/2,ly/2)
                            if ALL.distance(g)<1.9 or not can(g,.25): continue
                            s=goal.distance(g)*(1.5 if kind=='waste' else 1)+abs(x-e['L']/2)*-.05+of*.3
                            if best is None or s<best[0]: best=(s,c,dd,g)
            if best: _,c,dd,g=best;busy.append(g.buffer(.3));S.append(('slab',g.buffer(.25,join_style='mitre').intersection(free)));obj(kind,c,math.atan2(dd[1],dd[0]),lx=lx,ly=ly)
    for o in osm: # paving under the open sheds and the pavilion
        if o['type']!='node' and KIND.get(o['id']%1000000) in('shed','pavilion','glass') and 'building' in o['t'] and B_BOX.contains(poly_of(o)): S.append(('slab',poly_of(o).buffer(.35,join_style='mitre')))
    for o in osm: # mapped underground waste containers: only the steel inlets show. Their look is ESTIMATED
        if o['type']=='node' and o['t'].get('amenity')=='waste_disposal' and o['t'].get('location')=='underground' and B_BOX.contains(Point(o['p'])):
            g=Point(o['p']).buffer(1.35,cap_style='square');S.append(('slab',g.intersection(free)));busy.append(g);w=min(near,key=lambda w:w['l'].distance(Point(o['p'])));q=np.array(w['l'].interpolate(w['l'].project(Point(o['p']))).coords[0])-np.array(o['p']);obj('inlet',o['p'],math.atan2(q[1],q[0])+math.pi/2)
    # park "Gartnerparken": lp 8-890 9.6 asks for at least 50 tall trees and 100 shrubs along the axis
    for o in osm:
        if o['t'].get('name')=='Gartnerparken' or o['id']==936678060:
            pass
    park=[poly_of(o) for o in osm if o['t'].get('name')=='Gartnerparken']
    parks=[(p,52,24) for p in park if p is not None]+[(poly_of(o),14,8) for o in osm if o['type']!='node' and o['t'].get('leisure') in('park','garden') and o['t'].get('name')!='Gartnerparken' and poly_of(o) is not None and lp.contains(poly_of(o).representative_point()) and poly_of(o).area>300]
    for p,nt,nb in parks:
        p=max(polys(p),key=lambda q:q.area)
        for _ in range(3 if nt>30 else 1):
            c=spot(p,2.2)
            if c is not None: g=Point(c).buffer(2.1);S.append(('slab',g));busy.append(g);obj('bench',c+np.array([0,1.2]),math.pi);obj('bench',c-np.array([0,1.2]),0)
        for _ in range(nb):
            r=R.uniform(1.3,2.6);c=spot(p,r,20)
            if c is None: continue
            g=shapely.affinity.rotate(shapely.affinity.scale(Point(c).buffer(r),1,.6),R.uniform(0,180));S.append(('soil',g));busy.append(g);obj('bedarea',c,poly=np.array(g.exterior.coords).round(2).tolist()[::2],s=R.randrange(99),full=1)
        for _ in range(nt):
            c=spot(p,.9,25)
            if c is not None: busy.append(Point(c).buffer(2.4));obj('ytree',c,0,sc=R.uniform(.5,.78),v=R.choice([1,0,2]))
    # street trees between the parking bays: one for each eight bays (lp 8-890 9.15)
    for w in near:
        if w['t'].get('name') not in('Gartnerbyen','Duftrankevej','Hibiscusvej','Guldrankevej') or w['l'].length<40: continue
        s=5
        while s<w['l'].length-2:
            c=np.array(w['l'].interpolate(s).coords[0]);e=np.array(w['l'].interpolate(s+.5).coords[0])-c;e=unit(e);s+=4.5
            for sg in(1,-1):
                for of in np.arange(w['w']/2+.9,w['w']/2+9,.8):
                    q=c+rot(e)*sg*of
                    if can(Point(q).buffer(.75)) and ALL.distance(Point(q))>2.6: busy.append(Point(q).buffer(5.2));obj('ytree',q,0,sc=R.uniform(.5,.68),v=2 if w['h']=='residential' else 0,pit=1);break
    # basin (mapped, retention basin; lp 8-890 9.18: wet basin, varied edges, no fence): reeds at the water line, shrubs on the slopes
    for o in osm:
        if o['type']!='node' and o['t'].get('basin')=='retention' and B_BOX.contains(poly_of(o)):
            p=poly_of(o)
            for off,st,k in((-.5,.55,'reed'),(-1.1,.9,'reed'),(.35,.7,'reed'),(1.4,1.1,'marsh'),(2.8,1.9,'marsh')):
                for q in polys(p.buffer(off)):
                    l=q.exterior;s=0
                    while s<l.length:
                        x=np.array(l.interpolate(s).coords[0])+np.array([R.uniform(-.3,.3),R.uniform(-.3,.3)]);s+=st*R.uniform(.7,1.4)
                        g=math.sin(s*.21+off)+.5*math.sin(s*.083)
                        if g>-.35: obj(k,x,R.random()*6,sc=R.uniform(.8,1.5))
            l=p.buffer(3.4).exterior
            for s in np.arange(0,l.length,6.5):
                x=np.array(l.interpolate(s+R.uniform(-1.5,1.5)).coords[0])
                if can(Point(x).buffer(.9)): obj('wtree' if R.random()<.4 else 'shrub',x,0,sc=R.uniform(.45,.75))
                for _ in range(2):
                    y=x+np.array([R.uniform(-3,3),R.uniform(-3,3)])
                    if R.random()<.5 and can(Point(y).buffer(.4)): obj('rock',y,R.random()*6,sc=R.uniform(.35,.9))
            for s in(.18,.62):
                x=np.array(p.buffer(7.5).exterior.interpolate(s,True).coords[0]);c=np.array(p.centroid.coords[0]);v=c-x
                if can(Point(x).buffer(1.1)): S.append(('slab',Point(x).buffer(1.5).intersection(free)));busy.append(Point(x).buffer(1.5));obj('bench',x,math.atan2(v[1],v[0])-math.pi/2)
    # evergreen screen between flats and parking at Trekloeveren, 1.3 m high (lp 8-903 9.11)
    for h in H.values():
        if h.trek:
            c=np.array(h.p.centroid.coords[0]);r=h.p.buffer(4.2,join_style='mitre').exterior;g=r.intersection(free).intersection(U([p for p in L['parking'] if p.intersects(h.p.buffer(25))]).buffer(5)).difference(U(busy).buffer(.5))
            for l in([g] if g.geom_type=='LineString' else getattr(g,'geoms',[])):
                if l.geom_type=='LineString' and l.length>2: obj('hedge',c,pts=[tuple(map(float,q)) for q in l.coords],h=1.3,w=.6)
    return {'surf':S,'obj':O,'H':H}
# ---------- buildings ----------
DIG={'1':[(.3,1.2),(.6,1.6),(.6,0)],'2':[(0,1.25),(.2,1.6),(.75,1.6),(.95,1.3),(.95,1.05),(0,0),(1,0)],'3':[(0,1.6),(1,1.6),(.45,.95),(.85,.85),(1,.5),(.8,.05),(.2,0),(0,.3)],'4':[(.75,0),(.75,1.6),(0,.5),(1,.5)],
 '5':[(.95,1.6),(.1,1.6),(.05,.9),(.7,.95),(1,.5),(.75,.05),(0,.1)],'6':[(.85,1.6),(.3,1.1),(0,.5),(.25,0),(.75,0),(1,.45),(.75,.9),(.2,.85)],'7':[(0,1.6),(1,1.6),(.4,0)],'8':[(.5,.85),(.1,1.2),(.3,1.6),(.7,1.6),(.9,1.2),(.5,.85),(0,.4),(.25,0),(.75,0),(1,.4),(.5,.85)],
 '9':[(.15,0),(.7,.5),(1,1.1),(.75,1.6),(.25,1.6),(0,1.15),(.25,.7),(.8,.75)],'0':[(.3,0),(0,.4),(0,1.2),(.3,1.6),(.7,1.6),(1,1.2),(1,.4),(.7,0),(.3,0)],'A':[(0,0),(.5,1.6),(1,0),(.8,.55),(.2,.55)],'B':[(0,0),(0,1.6),(.7,1.5),(.8,1.1),(.1,.85),(.9,.6),(.9,.15),(0,0)],'C':[(1,1.4),(.6,1.6),(.1,1.3),(0,.8),(.1,.3),(.6,0),(1,.2)],'D':[(0,0),(0,1.6),(.6,1.5),(1,.9),(.7,.15),(0,0)],'E':[(1,1.6),(0,1.6),(0,.85),(.8,.85),(0,.85),(0,0),(1,0)]}
def number(M,p,z,d,n,t,h,col):
    """house number as flat strokes; p = centre on the wall, z = lower edge"""
    s=h/1.6;w=s*1.45;x=-w*len(t)/2+s*.22;o=n*.02
    for ch in t:
        q=DIG.get(ch.upper(),[])
        for a,b in zip(q,q[1:]):
            a,b=np.array(a)*s,np.array(b)*s;e=unit(b-a);f=rot(e)*s*.12;a=a-e*s*.08;b=b+e*s*.08
            M.quad('metal',*[(*(p+d*(x+u[0])+o),z+u[1]) for u in(a-f,b-f,b+f,a+f)],col)
        x+=w
def build(s,b,M,hero):
    """small mapped structures; returns False for everything else"""
    k=KIND.get(b.sid)
    if not k or not B_BOX.contains(Point(b.c)): return False
    c=np.array(b.p.minimum_rotated_rectangle.exterior.coords)[:4];u,v=c[1]-c[0],c[2]-c[1]
    if np.linalg.norm(u)<np.linalg.norm(v): u,v=v,u
    L,W=np.linalg.norm(u),np.linalg.norm(v);u=unit(u);v=unit(v);m=c.mean(0);z=float(dtm(*m))+.1
    if k=='shed': shed(M,m,u,L,max(W,2.0),z,hero)
    elif k=='glass': glasshouse(M,m,u,L,W,z)
    elif k=='hut': # small common building by the playground: use and look ESTIMATED, timber with a planted roof
        M.box('wood',m,u,v,L,W,z-.4,z+2.9,(150,112,80));M.box('metal',m,u,v,L+.5,W+.5,z+2.9,z+3.1,STEEL,True);M.box('grass',m,u,v,L+.3,W+.3,z+3.1,z+3.16,(205,196,150))
        for k_ in range(int(L/.3)): 
            for y in(-1,1): M.box('wood',m+u*(-L/2+.15+k_*.3)+v*y*(W/2+.02),u,v,.05,.04,z,z+2.9,(122,88,60))
        if hero and L>5:
            for y in(-1,1): s.addwin(m+u*L*.2+v*y*(W/2+.06),z+.1,v*y,2.4,2.3,TALL,(44,46,50),b.id)
            s.addwin(m-u*L*.25-v*(W/2+.06),z+.05,-v,1.1,2.2,GDOOR,(48,50,54),b.id)
    else: # park pavilion: open timber roof on posts with a bench
        for x in np.linspace(-L/2+.3,L/2-.3,4):
            for y in(-1,1): M.box('wood',m+u*x+v*y*(W/2-.3),u,v,.16,.16,z-.3,z+2.6,OAK)
        for y in(-1,1): M.box('wood',m+v*y*(W/2-.3),u,v,L,.12,z+2.5,z+2.72,OAK,True)
        for x in np.arange(-L/2,L/2,.7): M.box('wood',m+u*(x+.3),u,v,.08,W+.5,z+2.72,z+2.88,OAK,True)
        M.box('felt',m,u,v,L+.7,W+.8,z+2.88,z+3.02,(84,86,84),True);M.box('wood',m-v*(W/2-.6),u,v,L-1.4,.45,z+.4,z+.47,OAK,True);M.box('wood',m-v*(W/2-.34),u,v,L-.8,.05,z+.2,z+2.3,(150,112,78))
        for x in(-L/3,0,L/3): M.box('metal',m+u*x-v*(W/2-.6),u,v,.08,.4,z,z+.4,STEEL)
    return True
def shed(M,m,u,L,W,z,hero=True):
    """roofed bike rack: steel posts, slatted back, planted roof"""
    v=rot(u);n=max(2,round(L/2.6)+1)
    for x in np.linspace(-L/2+.1,L/2-.1,n):
        for y,h in((-1,2.25),(1,2.45)): M.box('metal',m+u*x+v*y*(W/2-.08),u,v,.08,.08,z-.2,z+h,STEEL)
    M.box('metal',m,u,v,L+.3,W+.3,z+2.3,z+2.46,STEEL,True);M.box('grass',m,u,v,L+.16,W+.16,z+2.46,z+2.53,(205,196,150))
    if hero:
        for k in range(int(2.0/.17)): M.box('wood',m-v*(W/2-.05),u,v,L-.05,.03,z+.2+k*.17,z+.32+k*.17,OAK)
        for e in(-1,1):
            for k in range(int(2.0/.17)): M.box('wood',m+u*e*(L/2-.05),v,u,W-.2,.03,z+.2+k*.17,z+.32+k*.17,OAK)
    else: M.box('wood',m-v*(W/2-.05),u,v,L,.05,z+.2,z+2.2,OAK)
def glasshouse(M,m,u,L,W,z):
    v=rot(u);h=2.5;r=W*.34;fr=(44,52,50)
    M.box('brick',m,u,v,L,W,z-.3,z+.45,(150,100,82))
    def pane(a,b,c,d):
        M.quad('railglass',a,b,c,d,(190,214,214))
    for y in(-1,1):
        o=m+v*y*W/2;pane((*(o-u*L/2),z+.45),(*(o+u*L/2),z+.45),(*(o+u*L/2),z+h),(*(o-u*L/2),z+h));M.box('metal',o,u,v,L,.07,z+h-.04,z+h+.05,fr,True);pane((*(o-u*L/2),z+h),(*(o+u*L/2),z+h),(*(m+u*L/2),z+h+r),(*(m-u*L/2),z+h+r))
        for x in np.linspace(-L/2,L/2,max(3,round(L/1.1)+1)):
            M.box('metal',o+u*x,u,v,.05,.05,z+.45,z+h,fr);beam(M,(*(o+u*x),z+h),(*(m+u*x),z+h+r),.05,fr)
    for x in(-1,1):
        o=m+u*x*L/2;pane((*(o-v*W/2),z+.45),(*(o+v*W/2),z+.45),(*(o+v*W/2),z+h),(*(o-v*W/2),z+h));M.add('railglass',[(*(o-v*W/2),z+h),(*(o+v*W/2),z+h),(*o,z+h+r)],[(0,1,2)],[(0,0),(1,0),(.5,1)],(190,214,214))
        for y in np.linspace(-W/2,W/2,max(3,round(W/1.1)+1)): M.box('metal',o+v*y,u,v,.05,.05,z+.45,z+h+r*(1-abs(y)/(W/2)),fr)
    M.box('metal',m,u,v,L+.1,.09,z+h+r-.03,z+h+r+.07,fr)
    for x in(-L*.28,0,L*.28): M.box('wood',m+u*x+v*W*.28,u,v,L*.22,.5,z+.45,z+.9,OAK);M.box('hedge',m+u*x+v*W*.28,u,v,L*.2,.44,z+.9,z+1.5,(210,225,170))
def beam(M,p,q,w,col,mat='metal'):
    from landmarks import beam as f
    f(M,mat,p,q,w,col)
def house(s,b): 
    g=s.g.gsite['H'];return g.get(b.id)
def roof(s,b,M,E,hero):
    """flat roofs: coping, lift heads over the stairs, solar rows set 3 m back from the edge (lp 8-890 6.4)"""
    h=house(s,b);ph=.5;b.par=ph;r=random.Random(b.sid);p=b.p;M.flat('felt',p,E,(112,112,110) if b.sid%2 else (96,97,98));inner=p.buffer(-.32,join_style='mitre')
    cc=STEEL if not h.trek else BRONZE
    for q in polys(p.buffer(.05,join_style='mitre').difference(inner)): M.flat('metal',q,E+ph+.06,cc)
    for g,out in((p.buffer(.05,join_style='mitre'),1),(inner,0)):
        for q in polys(g):
            c=np.array(shapely.geometry.polygon.orient(q,1).exterior.coords)
            for a,d in zip(c,c[1:]):
                if out: M.quad('metal',(*a,E+ph-.1),(*d,E+ph-.1),(*d,E+ph+.06),(*a,E+ph+.06),cc)
                else: M.quad('felt',(*d,E),(*a,E),(*a,E+ph+.06),(*d,E+ph+.06),(120,120,118))
    u=h.ax;v=rot(u);m=np.array(p.centroid.coords[0]);put=[];core=p.buffer(-2.9,join_style='mitre')
    def box_(mat,c,sx,sy,z0,z1,col,poly=core):
        g=rect(c,u,v,-sx/2,sx/2,-sy/2,sy/2)
        if not poly.contains(g) or any(g.intersects(q) for q in put): return False
        put.append(g.buffer(.5));M.box(mat,c,u,v,sx,sy,E+z0,E+z1,col);return True
    if h.trek:
        box_('cladding',m-v*1.2,5.6,3.6,0,2.5,(104,92,78),p);M.box('metal',m-v*1.2,u,v,5.8,3.8,E+2.5,E+2.62,cc)
        if hero:
            for k in range(28): M.box('metal',m-v*1.2+u*(-2.75+k*.204)+v*1.83,u,v,.05,.05,E+.1,E+2.5,BRONZE)
        if b.sid==855298: # roof terrace on the northern block only: the one where lp 8-903 6.17 counts a terrace level. ESTIMATED
            t=rect(m,u,v,-4.6,4.6,1.1,5.0).intersection(p.buffer(-1.2))
            for g in polys(t):
                M.flat('wood',g,E+.12,(186,150,112));c=np.array(shapely.geometry.polygon.orient(g,1).exterior.coords)
                for a,d in zip(c,c[1:]): l=np.linalg.norm(d-a);rail(M,(a+d)/2,unit(d-a),l,E+.12,1,hero)
                for x in(-3.6,-1.2,1.2): M.box('wood',m+u*x+v*1.5,u,v,1.5,.5,E+.12,E+.6,OAK);M.box('hedge',m+u*x+v*1.5,u,v,1.4,.42,E+.6,E+1.15,(200,215,150))
                for x in(-1.6,1.6):
                    for y in(2.2,4.2): M.box('wood',m+u*x+v*y,u,v,.12,.12,E+.1,E+2.5,OAK)
                for x in np.linspace(-1.9,1.9,9): M.box('wood',m+u*x+v*3.2,u,v,.06,2.7,E+2.5,E+2.64,OAK,True)
            put.append(t.buffer(.4))
    elif not h.row:
        for e,x,_ in h.ents[:: 1 if len(h.ents)<9 else 5]:
            c=e['a']+e['d']*x-e['n']*min(5,h.W/2)
            if box_('cladding',c,2.6,3.0,0,1.5,(132,136,138),p.buffer(-1.5)): M.box('metal',c,u,v,2.75,3.15,E+1.5,E+1.58,STEEL)
    q=p.minimum_rotated_rectangle;rows=int((h.W-5.6)/1.75) if not h.row else 1;nx=int((h.Len-6)/1.12)
    if h.sid%3!=1 and not h.row or h.trek or h.row and h.sid%2:
        cm=np.array(q.centroid.coords[0]);tilt=.3;sv=v if v[1]<0 else -v
        for i in range(max(rows,1)):
            for k in range(nx):
                if k%9==8: continue
                c=cm+u*((k-(nx-1)/2)*1.12)+v*((i-(max(rows,1)-1)/2)*1.75);g=rect(c,u,v,-.56,.56,-.55,.55)
                if not(core if not h.row else p.buffer(-1.6)).contains(g) or any(g.intersects(t) for t in put): continue
                a,e=c+sv*.5,c-sv*.5;f=u if (u[0]*sv[1]-u[1]*sv[0])<0 else -u
                M.quad('glassroof',(*(a-f*.54),E+.14),(*(a+f*.54),E+.14),(*(e+f*.54),E+.14+tilt),(*(e-f*.54),E+.14+tilt),(20,28,48))
                M.quad('metal',(*(e+f*.54),E),(*(e-f*.54),E),(*(e-f*.54),E+.14+tilt),(*(e+f*.54),E+.14+tilt),(120,124,126))
    for _ in range(int(p.area/70)):
        c=m+u*(r.random()-.5)*h.Len*.9+v*(r.random()-.5)*h.W*.8;a=r.choice([(.5,.5,.9),(.35,.35,.7),(1.3,.9,.9)])
        box_('metal',c,a[0],a[1],0,a[2],(150,154,156),p.buffer(-1.1))
def rail(M,m,d,l,z,kind,hero=True,c=None):
    """railing centred on m along d: 0 glass, 1 upright bars, 2 folded sheet"""
    o=rot(d);col=c or((52,55,58) if kind!=2 else (122,110,96));M.box('metal',m,d,o,l,.05,z+1.04,z+1.09,col,True)
    if kind==0: M.quad('railglass',(*(m-d*l/2),z+.03),(*(m+d*l/2),z+.03),(*(m+d*l/2),z+1.04),(*(m-d*l/2),z+1.04),(170,192,196))
    elif kind==1:
        M.box('metal',m,d,o,l,.03,z+.06,z+.1,col)
        for k in range(1,int(l/.115)):
            q=m+d*(-l/2+k*.115);e=d*.0075
            M.quad('metal',(*(q-e),z+.1),(*(q+e),z+.1),(*(q+e),z+1.04),(*(q-e),z+1.04),col);M.quad('metal',(*(q+e),z+.1),(*(q-e),z+.1),(*(q-e),z+1.04),(*(q+e),z+1.04),col)
    else: M.box('metal',m,d,o,l,.025,z-.1,z+1.0,col,True)
def under(s,g):
    """(way, road) lie below polygon g"""
    w=r=False
    for i in s.wt.query(g.buffer(6)):
        k=s.ways[i]
        if k['l'].distance(g)<k['w']/2+.25:
            w=True;r|=k['h'] in('residential','service','living_street','unclassified','tertiary')
    return w,r
def slab(M,g,z,hero,kind):
    M.flat('concrete',g,z-.2,(226,226,222),True);M.flat('wood',g,z,(176,150,122));c=np.array(shapely.geometry.polygon.orient(g,1).exterior.coords)
    for a,b in zip(c,c[1:]): M.quad('metal' if kind==2 else 'concrete',(*a,z-.2),(*b,z-.2),(*b,z),(*a,z),(122,110,96) if kind==2 else (200,200,196))
def wall(s,b,M,e,z0,E,top):
    """street-level wall of a district building"""
    h=house(s,b);a,d,n,L=e['a'],e['d'],e['n'],e['L'];G=b.z;mat=b.wm if b.wm in('concrete','cladding') else 'brick';base=np.array(b.wc if h.fx else TREK_TINT[h.sid] if h.trek else b.wc,float);tc=lambda f:tuple(np.clip(base*f,0,255))
    R=random.Random(h.sid+int(a[0]*9)+int(a[1]*5));pt=lambda x,z,o=0:(*(a+d*x+n*o),z)
    if e is None: return
    if not hasattr(b,'gb'): b.gb=[]
    me=min(h.E,key=lambda q:np.linalg.norm(q['a']+q['d']*q['L']/2-(a+d*L/2))+(0 if q['n']@n>.9 else 50));x0e=float((a-me['a'])@me['d'])
    en=[(x-x0e,t) for x,t in me['ents'] if .9<x-x0e<L-.9];bl=bool(e['nb']) or me['blocked']
    gs=np.linspace(.3,max(L-.3,.31),max(2,int(L/3)+1));gz=[float(v)+.1 for v in dtm(*(a[:,None]+d[:,None]*gs+n[:,None]*.5))];zb=min(z0,min(gz)-.4)
    q=lambda x0,x1,y0,y1,c,m=mat,o=0:M.quad(m,pt(x0,y0,o),pt(x1,y0,o),pt(x1,y1,o),pt(x0,y1,o),c,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]) if x1-x0>.005 and y1-y0>.005 else None
    if bl: q(0,L,zb,top,tc(1));return
    F,bd=openings(h,a,d,n,L,me['long'],me['kar'],en,b.fh);kar=me['kar'];M_w=mat
    if not kar: measured(b,h,a,d,L,F)
    TN=h.fx.get('tones')
    if TN and not bd and L>20: bd=[L*i/round(L/15) for i in range(round(L/15)+1)] if round(L/15)>1 else bd # one brick per stair
    def tint(x,fl):
        f=1
        if TN:
            from facts import lift
            i=max(0,min(len(bd)-2,int(np.searchsorted(bd,x))-1)) if len(bd)>1 else 0;return lift(TN[(i*5//2+int(abs((a+d*min(x,L))@h.ax)/6) if len(bd)<2 else i*5//2)%len(TN)],.6)
        if h.row and bd:
            i=max(0,min(len(bd)-2,int(np.searchsorted(bd,x))-1));f=(1.0,.9,1.1,.96)[(i*3+h.sid)%4]
        if h.dark and fl==0: f*=.78 if not h.trek else .62
        return tc(f)
    if kar: M_w='cladding';tint=lambda x,fl:(104,100,94) if h.sid%2 else (128,112,92)
    near=lambda x:float(np.interp(x,gs,gz))
    for o in [o for o in F[0] if o['k']=='door']:
        k=int(round((near(o['c'])-G)/b.fh))
        if 0<k<h.L: F[0].remove(o);F[k]=[v for v in F[k] if v['x1']<o['x0']-.15 or v['x0']>o['x1']+.15]+[o]
    y=G;cuts=sorted({0.,L}|{float(v) for v in bd})
    BAND=(168,149,136) if h.trek else None # brown brick between the windows of the tower blocks
    def fill(x0,x1,y0,y1,fl,cc=None): # brick, split at party walls
        c=[x0]+[v for v in cuts if x0+.01<v<x1-.01]+[x1]
        for p0,p1 in zip(c,c[1:]): q(p0,p1,y0,y1,cc or tint((p0+p1)/2,fl),M_w)
    fill(0,L,zb,G,0)
    for fl in range(h.L):
        f0,f1=G+fl*b.fh,G+(fl+1)*b.fh if fl<h.L-1 else E;x=0
        for o in sorted(F[fl],key=lambda o:o['x0']):
            g=near(o['c']);y0,y1=f0+o['s'],min(f0+o['s']+o['h'],f1-.18);k=o['k']
            if k=='door': y0=max(f0+.03,g+.03) if g-f0>.2 else f0+.03;y1=min(y0+o['h'],f1-.1)
            if y1<g+(1.9 if k=='door' else 1.1): continue        # below the ground outside
            if k!='door': y0=max(y0,g+.06)
            u0,u1=o['x0'],o['x1'];w=u1-u0;c=o['c'];cen=a+d*c
            fill(x,u0,f0,f1,fl);fill(u0,u1,f0,y0,fl,BAND);fill(u0,u1,y1,f1,fl,BAND);x=u1;col=tint(c,fl);rc=.24;fc=BRONZE if h.trek else tuple(h.fx['win']) if h.fx.get('win') else (44,46,50) if h.sid%4 else (96,84,72)
            if k=='door':
                dp=o['dep'];wood=OAK if h.sid%2 else (104,84,66)
                for sx,sg in((u0,1),(u1,-1)):
                    P=[pt(sx,y0),pt(sx,y0,-dp),pt(sx,y1,-dp),pt(sx,y1)];M.quad('wood',*(P if sg>0 else P[::-1]),wood)
                M.quad('wood',pt(u0,y1,-dp),pt(u1,y1,-dp),pt(u1,y1),pt(u0,y1),(226,222,212));M.quad('granite',pt(u0,y0),pt(u1,y0),pt(u1,y0,-dp),pt(u0,y0,-dp),GRAN)
                dw=1.05 if h.row else 1.3;dc=u0+dw/2+.1;dh=2.15 if h.row else 2.35;q(u0,dc-dw/2,y0,y1,wood,'wood',-dp);q(dc+dw/2,u1,y0,y1,wood,'wood',-dp);q(dc-dw/2,dc+dw/2,y0+dh,y1,wood,'wood',-dp)
                s.addwin(a+d*dc-n*(dp+.03),y0,n,dw,dh,5 if h.row and h.sid%2 else GDOOR,(58,74,66) if h.row and h.sid%3==0 else (48,50,54),b.id)
                M.box('metal',cen+n*.5,d,n,w+.5,1.0,y1+.02,y1+.14,STEEL if not h.trek else BRONZE,True);M.box('granite',cen+n*.35,d,n,w+.3,.8,min(g,y0)-.35,y0,GRAN)
                M.box('steel',cen+d*(w/2-.3)-n*(dp-.08),d,n,.34,.1,y0+.85,y0+.85+(.34 if h.row else 1.05),(176,178,178))
                if not h.row:
                    for j in range(1,6): M.box('metal',cen+d*(w/2-.3)-n*(dp-.135),d,n,.34,.01,y0+.85+j*.17,y0+.862+j*.17,(60,62,64))
                if o.get('num'):
                    nh=.2 if h.row else .34;nx=u1+.3+.09*len(o['num']) if h.row else c
                    if h.row: 
                        if nx<L-.25: number(M,a+d*nx,y0+1.55,d,n,o['num'],nh,(238,236,228))
                    else: number(M,a+d*c+n*1.0,y1+.16,d,n,o['num'],nh,(236,234,226));M.box('metal',cen+n*.985,d,n,.3*len(o['num'])+.15,.03,y1+.14,y1+.18+nh,(60,62,64))
                continue
            s.reveal(M,pt,mat if not kar else 'metal',tuple(.9*v for v in col) if not kar else STEEL,u0,u1,y0,y1,rc);s.addwin(a+d*c-n*(rc-.02),y0,n,w,y1-y0,o['t'],fc,b.id)
            M.box('metal',cen+n*.01,d,n,w+.02,.09,y0-.035,y0,STEEL if not h.trek else BRONZE)
            if k=='shop': M.box('metal',cen+n*.06,d,n,w+.5,.14,y1+.03,y1+.42,(40,42,44))
            if k=='bal':
                bw=min(3.3,2*c-.3,2*(L-c)-.3);dd=1.6;g_=rect(a,d,n,c-bw/2,c+bw/2,.0,dd);wy,rd=under(s,g_);ok=bw>2 and y0-.25-g>(4.6 if rd else 3.15 if wy else 2.3)
                ok=ok and not any(abs(t-y0)<1 and g_.buffer(.35).intersects(k_) for t,k_ in b.gb) and not rect(a,d,n,c-bw/2,c+bw/2,.06,dd+.9).intersects(b.p) and all(s.bs[i] is b or not s.bs[i].p.intersects(g_.buffer(.9)) for i in s.tree.query(g_.buffer(.9)))
                if ok:
                    b.gb.append((y0,g_));z=y0-.03;slab(M,g_,z,True,h.rail);mm=cen+n*(dd-.03);rail(M,mm,d,bw,z,h.rail,c=h.fx.get('railc'))
                    for sg in(-1,1): rail(M,cen+d*sg*(bw/2-.03)+n*dd/2,n,dd-.04,z,h.rail,c=h.fx.get('railc'))
                    if R.random()<.45: pc=cen+d*R.choice([-1,1])*(bw/2-.45)+n*(dd-.4);M.box('wood',pc,d,n,.6,.3,z,z+.35,(120,90,66));M.box('hedge',pc,d,n,.56,.28,z+.35,z+.35+R.uniform(.25,.6),(200,220,150))
                    if R.random()<.5: pc=cen+d*.2+n*(dd-.75);M.box('wood',pc,d,n,.55,.55,z+.68,z+.72,(196,170,140),True);M.box('metal',pc,d,n,.05,.05,z,z+.68,STEEL);[M.box('wood',pc+d*t*.62,d,n,.4,.4,z+.42,z+.46,(70,66,62),True) or M.box('wood',pc+d*t*.8,d,n,.04,.4,z+.42,z+.85,(70,66,62)) for t in(-1,1)]
                else: k='fr'
            if k=='fr' and fl>0: rail(M,cen+n*.05,d,w+.1,y0,1 if h.rail==1 else 0)
            if k=='corner' and fl>0: pass
            # relief brickwork beside or between the windows
            if k in('win','stair') and h.relief in(1,3) and not h.old and not kar and not h.row:
                px0,px1=u1+.06,min(u1+(.62 if h.relief==1 else .95),L-.2);nxt=min((t['x0'] for t in F[fl] if t['x0']>u1),default=99)
                if px1<nxt-.1 and px1-px0>.3 and k=='win':
                    for j in range(int((y1-y0)/.2)):
                        z=y0+.06+j*.2;M.quad(mat,pt(px0,z,.028),pt(px1,z,.028),pt(px1,z+.085,.028),pt(px0,z+.085,.028),tuple(1.06*v for v in col),[(px0,z),(px1,z),(px1,z+.085),(px0,z+.085)]);M.quad(mat,pt(px0,z+.085,.028),pt(px1,z+.085,.028),pt(px1,z+.085),pt(px0,z+.085),col);M.quad(mat,pt(px0,z),pt(px1,z),pt(px1,z,.028),pt(px0,z,.028),tuple(.55*v for v in col))
            if h.relief==2 and not kar: M.quad(mat,pt(u0-.11,y1,.012),pt(u1+.11,y1,.012),pt(u1+.11,y1+.22,.012),pt(u0-.11,y1+.22,.012),tuple(.86*v for v in col),[(y1,u0),(y1,u1),(y1+.22,u1),(y1+.22,u0)])
        fill(x,L,f0,f1,fl)
        if fl<h.L-1 and not kar and not h.row and h.relief in(0,3) and L>2 and not any(o['k'] in('door','shop') and o['s']+o['h']>b.fh-.35 for o in F[fl]): # soldier course at the floor line
            z=f1-.12;M.quad(mat,pt(0,z,.022),pt(L,z,.022),pt(L,z+.22,.022),pt(0,z+.22,.022),tc(.84 if h.relief==0 else 1.1),[(z,0),(z,L),(z+.22,L),(z+.22,0)]);M.quad(mat,pt(0,z),pt(L,z),pt(L,z,.022),pt(0,z,.022),tc(.5))
    if top>E: fill(0,L,E,top,1)
    if h.trek: # corbelled rim and ribbed ground floor
        for j in range(3): q(0,L,top-.75+j*.22,top-.64+j*.22,tc(1.08),mat,.03)
    # downpipes: at party walls of the houses, near the ends of the blocks; never across an opening
    xs=([v for v in bd[1:-1:2]] if h.row else [.28,L-.28] if L>14 else [])
    for x in xs:
        if any(o['x0']-.12<x<o['x1']+.12 for f in F for o in f) or any(k_.distance(Point(a+d*x))<.25 for _,k_ in b.gb): continue
        t=E-.15;M.box('metal',a+d*x+n*.07,d,n,.085,.085,near(x)-.1,t,(128,130,130));M.box('metal',a+d*x+n*.09,d,n,.26,.18,t-.02,t+.2,(128,130,130))
def corners(s,b,M):
    """Trekloeveren: balconies that fill the four re-entrant corners, one for each corner flat and floor; a terrace on the ground"""
    h=house(s,b);m=len(h.E)
    for i,e in enumerate(h.E):
        f=h.E[(i+1)%m]
        if e['d'][0]*f['d'][1]-e['d'][1]*f['d'][0]>-.5: continue   # convex
        c=f['a'];l1,l2=min(e['L'],3.4)-.12,min(f['L'],3.6)-.12;u,v=-e['d'],f['d']
        g=Polygon([c+u*.0+v*.0,c+u*l1,c+u*l1+v*l2,c+v*l2])
        if g.area<2: continue
        wy,rd=under(s,g);G=float(dtm(*(c+u*l1/2+v*l2/2)))+.1
        for fl in range(h.L):
            z=b.z+fl*b.fh+.06
            if fl==0: M.flat('slab',g,G+.02,(240,238,232));continue
            if z-.2-G<(4.6 if rd else 3.15 if wy else 2.3): continue
            slab(M,g,z,True,1);rail(M,c+u*(l1-.04)+v*l2/2,v,l2,z,1);rail(M,c+v*(l2-.04)+u*l1/2,u,l1,z,1);b.gb.append((z,g))
            if (fl*3+i)%4<2: p=c+u*(l1-.5)+v*(l2-.5);M.box('wood',p,u,v,.5,.5,z,z+.4,(120,90,66));M.box('hedge',p,u,v,.46,.46,z+.4,z+.95,(200,220,150))
# ---------- objects on the ground ----------
def props(s,tiles,tkey):
    R=random.Random(3);ytab={};h_=lambda p:float(s.g.h(p[0],p[1],True)[0])
    for o in s.g.gsite['obj']:
        k,p,a=o['k'],np.array(o['p']),o['a'];t=tkey(p)
        if t not in tiles: continue
        M=tiles[t];z=h_(p)+.1;d=np.array([math.cos(a),math.sin(a)]);n=rot(d)
        if k=='hedge':
            l=LineString(o['pts'])
            if l.length>.5: s.strip(tiles,l,o['w'],o['h'],'hedge',(255,255,255))
        elif k=='ytree':
            if not s.free(p,.3,False): continue
            sc=o['sc'];s.put('tree',p,R.random()*6,sc,o.get('v',0),lift=.05,solid=.2,sep=2)
            if o.get('pit'): M.flat('soil',Point(p).buffer(.62),0,(255,255,255),hf=lambda x,y:s.g.h(x,y,True)+.13)
            if sc<.64: # young: two stakes with a cross bar and ties
                for e in(-1,1): M.box('wood',p+d*e*.45,d,n,.07,.07,z-.2,z+1.45,(150,116,80))
                M.box('wood',p,d,n,.95,.035,z+1.22,z+1.32,(150,116,80),True)
        elif k=='bedarea':
            g=Polygon(o['poly']).buffer(0);sid=o['s'];x0,y0,x1,y1=g.bounds;st=.52;gi=g.buffer(-.2);shapely.prepare(gi)
            if gi.is_empty: continue
            for x in np.arange(x0,x1,st):
                for y in np.arange(y0,y1,st):
                    q=(x+R.uniform(-.2,.2),y+R.uniform(-.2,.2))
                    if not gi.contains(Point(q)) or R.random()<.18: continue
                    c=math.sin(q[0]*.45+sid)+math.sin(q[1]*.5+sid*2)
                    if c>.95: s.put('bush',q,R.random()*6,R.uniform(.34,.62),R.randrange(3),sep=.75)
                    elif c>-.7: s.put('grassy',q,R.random()*6,R.uniform(.45,.95),(sid+int(c>.2))%3)
                    elif R.random()<.3: s.put('holly',q,R.random()*6,R.uniform(.38,.6),(sid+int(q[0]))%4,sep=.7)
                    else: s.put('grassy',q,R.random()*6,R.uniform(.35,.6),2)
        elif k in('play','picnic','bench','bed'): s.put(k,p,a,solid={'play':1.2,'picnic':.8,'bench':.5,'bed':.9}[k])
        elif k=='set':
            if s.free(p,.4,False): s.put('table',p,a,solid=.5)
            if o['v']==0: s.put('parasol',p,a,v=R.randrange(3))
        elif k=='sand':
            M.box('gravel',p,d,n,2.8,2.8,z-.2,z+.12,(255,238,196))
            for q,e in((p+d*1.45,n),(p-d*1.45,n),(p+n*1.45,d),(p-n*1.45,d)): M.box('wood',q,e,rot(e),3.0,.16,z-.2,z+.32,OAK)
            s.solid.append(Point(p).buffer(1.5))
        elif k=='spring': M.box('metal',p,d,n,.12,.12,z,z+.42,(190,60,44));M.box('wood',p,d,n,.8,.07,z+.42,z+.78,(214,164,52));M.box('wood',p+d*.28,d,n,.2,.08,z+.78,z+1.05,(60,120,150));M.box('metal',p+d*.12,d,n,.03,.42,z+.86,z+.89,STEEL);s.solid.append(Point(p).buffer(.45))
        elif k=='bshed':
            shed(M,p,d,o['lx'],o['ly'],z);s.solid.append(rect(p,d,n,-o['lx']/2,o['lx']/2,-o['ly']/2,o['ly']/2))
            for i in range(int(o['lx']/.62)):
                q=p+d*(-o['lx']/2+.45+i*.6);s.I.setdefault('rack',[]).append([round(float(q[0]),2),round(z,2),round(-float(q[1]),2),round(a+math.pi/2,3),1,0])
                if R.random()<.65: s.put('pbike',q,a+math.pi/2,v=R.randrange(6))
        elif k=='inlet':
            M.box('steel',p,d,n,.62,.72,z-.1,z+1.12,(176,180,182));M.box('metal',p+n*.06,d,n,.66,.64,z+1.12,z+1.2,(56,60,62));M.box('metal',p-n*.37,d,n,.46,.03,z+.72,z+1.02,(44,48,50));M.box('metal',p,d,n,1.5,1.5,z-.1,z+.02,(112,116,118));s.solid.append(Point(p).buffer(.6))
        elif k=='waste':
            for i,c in enumerate([(52,60,54),(58,84,62),(48,70,98),(104,82,60)]):
                q=p+d*(-1.95+i*1.3);M.box('metal',q,d,n,.95,.95,z-.1,z+1.05,(74,76,76));M.box('metal',q,d,n,1.02,1.02,z+1.05,z+1.13,c);M.box('metal',q-n*.05,d,n,.5,.5,z+1.13,z+1.27,c);M.box('wood',q,d,n,.99,.99,z+.06,z+.9,OAK)
            s.solid.append(rect(p,d,n,-2.6,2.6,-.6,.6))
        elif k=='reed':
            w=[lv for g,lv in s.g.waterlv if g.distance(Point(p))<4]
            if w: s.put('grassy',p,a,o['sc']*1.25,1 if R.random()<.5 else 0,z=max(w[0]-.05,z-.1))
        elif k=='marsh':
            if s.free(p,.2): s.put('grassy',p,a,o['sc'],R.randrange(3)) if R.random()<.8 else s.put('bush',p,a,R.uniform(.4,.7),R.randrange(3))
        elif k=='shrub': s.put('bush',p,a,o['sc']*1.7,R.randrange(3))
        elif k=='wtree': s.put('tree',p,a,o['sc'],2,lift=.05,solid=.2)
        elif k=='rock':
            c=o['sc'];g=[R.uniform(140,175)]*3;M.box('granite',p,d,n,c,c*.7,z-.25,z+c*.28,g);M.box('granite',p+d*c*.08,d,n,c*.7,c*.45,z+c*.28,z+c*.42,g)
    for p,lv in s.g.waterlv: # earth edge between the lawn and the water of the basin
        if B_BOX.contains(p):
            c=np.array(shapely.segmentize(shapely.geometry.polygon.orient(p,1).exterior,1.5).coords)
            for a,b in zip(c,c[1:]):
                t=tkey(a)
                if t in tiles:
                    za,zb=max(h_(a),lv)+.11,max(h_(b),lv)+.11
                    tiles[t].quad('soil',(*b,lv-.5),(*a,lv-.5),(*a,za),(*b,zb),(215,210,200));tiles[t].quad('soil',(*a,lv-.5),(*b,lv-.5),(*b,zb),(*a,za),(215,210,200))
    # bicycles in the mapped sheds
    for b in s.bld.bs:
        if KIND.get(b.sid)=='shed' and B_BOX.contains(Point(b.c)):
            c=np.array(b.p.minimum_rotated_rectangle.exterior.coords)[:4];u,v=c[1]-c[0],c[2]-c[1]
            if np.linalg.norm(u)<np.linalg.norm(v): u,v=v,u
            L=np.linalg.norm(u);u=unit(u);al=math.atan2(u[1],u[0])
            for i in range(int(L/.62)):
                q=c.mean(0)+u*(-L/2+.45+i*.6)
                if R.random()<.6: s.put('pbike',q,al+math.pi/2,v=R.randrange(6))
