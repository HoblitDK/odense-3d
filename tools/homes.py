"""House types outside the old town and Gartnerbyen. sort() picks a type for every building from its tags, size, shape, addresses, land use, register
year and neighbours; dress() turns the type into measures and colours; wall() and roofbits() draw it. Types, colours and details are ESTIMATED unless a tag or the register gives them."""
import math,random,re,numpy as np,shapely
from common import *
from meshio import tri
PANED,DANNE,SASH,TALL,SHOP,DOOR,GDOOR,SQUARE,GOTHIC,GARAGE,TWO,ONE,THREE,BARS,GATE,TERR,STEEL,SDOOR=range(18)
HOME={'villa','murer','funkis','hus50','type70','new','allot','farm'}
LIVE=HOME|{'row','block30','block60','blocknew'}
BIG={'industry','hall','market','school','office'}
WHITE,CREAM,DGREEN,BROWN,BLACK,GREY,WINE,TEAK=(244,243,238),(238,232,214),(50,74,62),(84,62,48),(42,43,45),(120,124,126),(112,46,40),(132,90,58)
def clear(L,O,y0,y1):
    """the parts of a wall 0..L that have no opening between the heights y0 and y1"""
    x=0;r=[]
    for a,b in sorted((o[0]-.1,o[1]+.1) for o in O if o[2]<y1+.08 and o[3]>y0-.08)+[(L,L)]:
        if a-x>.12: r.append((x,a))
        x=max(x,b)
    return r
RED=[(198,146,120),(186,132,110),(208,156,126),(176,126,108),(190,140,122),(214,166,136)]
YEL=[(246,224,180),(240,214,168),(250,232,194),(232,204,158),(242,220,184)]
BRN=[(150,112,92),(138,104,88),(162,122,98),(128,98,86)]
WSH=[(238,236,230),(232,226,214),(244,242,236)]
GRYB=[(168,162,154),(190,184,174),(120,114,110)]
PLA=[(242,240,232),(240,234,216),(236,222,186),(232,206,150),(226,214,196),(222,188,150),(206,210,206),(238,230,206),(214,166,134),(196,206,196)]
WOOD=[(140,62,52),(80,102,90),(92,94,96),(160,124,88),(226,224,214),(122,98,78),(94,116,130),(176,152,112),(104,110,104)]
ALLOT=WOOD+[(196,160,72),(84,124,140),(120,140,100),(236,232,222),(170,80,58)]
DOORC=[(52,82,70),(112,42,38),(44,60,90),(96,66,44),(42,42,44),(236,234,226),(70,108,120),(150,96,52),(168,60,44)]
TILER=[(198,104,72),(184,90,62),(206,118,82),(170,84,62),(190,98,70)];TILED=[(92,84,80),(74,72,72),(112,92,82),(86,70,62)];ETER=[(126,128,128),(112,112,112),(96,98,100),(140,136,128)]
unit=lambda v:v/max(float(np.linalg.norm(v)),1e-9)
def obb(p):
    import buildings;return buildings.obb(p)
class Q:
    """collects flat four-corner faces and adds them to the mesh in one go per material (much faster than one call each)"""
    def __init__(s): s.m={}
    def q(s,mat,a,b,c,d,col,uv=None):
        L=s.m.setdefault(mat,[[],[],[]]);L[0].append((a,b,c,d));L[1].append(col)
        if uv is None: w=math.dist(a,b);h=math.dist(a,d);uv=((0,0),(w,0),(w,h),(0,h))
        L[2].append(uv)
    def box(s,mat,c,d,n,sx,sy,z0,z1,col,faces='lrfbt'):
        """box at c (centre), sx along d, sy along n; faces: l r ends, f outer (+n), b inner, t top, u under"""
        if d[0]*n[1]-d[1]*n[0]<0: d=(-d[0],-d[1]);faces=faces.translate(str.maketrans('lr','rl'))
        x,y=sx/2,sy/2;P=lambda i,j,z:(c[0]+d[0]*x*i+n[0]*y*j,c[1]+d[1]*x*i+n[1]*y*j,z)
        if 'b' in faces: s.q(mat,P(-1,-1,z0),P(1,-1,z0),P(1,-1,z1),P(-1,-1,z1),col)
        if 'r' in faces: s.q(mat,P(1,-1,z0),P(1,1,z0),P(1,1,z1),P(1,-1,z1),col)
        if 'f' in faces: s.q(mat,P(1,1,z0),P(-1,1,z0),P(-1,1,z1),P(1,1,z1),col)
        if 'l' in faces: s.q(mat,P(-1,1,z0),P(-1,-1,z0),P(-1,-1,z1),P(-1,1,z1),col)
        if 't' in faces: s.q(mat,P(-1,-1,z1),P(1,-1,z1),P(1,1,z1),P(-1,1,z1),col)
        if 'u' in faces: s.q(mat,P(-1,1,z0),P(1,1,z0),P(1,-1,z0),P(-1,-1,z0),col)
    def flush(s,M):
        for mat,(P,C,U) in s.m.items():
            P=np.array(P,float);k=len(P);N=np.cross(P[:,1]-P[:,0],P[:,3]-P[:,0]);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9);i=np.arange(k)[:,None]*4
            M.add(mat,P.reshape(-1,3),np.concatenate([i+(0,1,2),i+(0,2,3)],1).reshape(-1,3),(lambda k:np.round(np.array(U,float).reshape(-1,2)*k)/k)(0.001 if mat=='metal' else 4 if mat=='hedge' else 8 if mat in('granite','wood','concrete','asphalt2') else 4 if mat in('felt','gravel','soil','plaster') else 16 if mat=='slab' else 32),np.repeat(np.array(C,float),4,0),np.repeat(N,4,0))
        s.m={}
# ---------- which type ----------
def context(osm):
    """land use, schools and the like around every building, and address points"""
    L=[]
    for o in osm:
        t=o['t'];k=None
        if o['type']=='node' or 'building' in t or 'highway' in t: continue
        if t.get('amenity') in('school','kindergarten','college','university','hospital'): k='school' if t['amenity'] in('school','kindergarten','college') else 'office'
        elif t.get('landuse') in('industrial','retail','commercial','allotments','residential','railway','farmyard'): k=t['landuse']
        elif t.get('leisure') in('sports_centre','stadium'): k='sport'
        if k: p=poly_of(o);L.append((p,k)) if p is not None else None
    A=[o['p'] for o in osm if o['type']=='node' and 'addr:housenumber' in o['t'] and 'p' in o]
    S=[(Point(o['p']) if 'p' in o else Point(o['g'].mean(0))) for o in osm if o['t'].get('shop') in('supermarket','mall','car','car_repair','kitchen','doityourself','furniture') and ('p' in o or 'g' in o)]
    return L,A,S
def rn(*a): return random.Random(hash(tuple(int(round(float(v)*8)) for v in a)))
def sort(bs,osm,core):
    """sets b.ty (or None), b.yy (year), b.seed (shared by houses of one estate) and b.na (number of addresses)"""
    import landmarks
    L,A,S=context(osm);lt=STRtree([p for p,_ in L]) if L else None;at=STRtree([Point(p) for p in A]) if A else None;st=STRtree(S) if S else None;C=[]
    for b in bs:
        b.ty=None;c=b.p.centroid;b.na=0;b.seed=b.id
        if core.buffer(25).contains(c) or A_BOX.contains(c) or B_BOX.buffer(4).contains(c) or b.id in landmarks.CUSTOM or b.id in landmarks.SKIPB or b.parts: continue
        t,f=b.t,b.f;k=t.get('building','yes');use=(f.get('Anvendelse') or '').lower();a=b.p.area;o=obb(b.p)
        if not o or k in('church','cathedral','chapel','stadium','grandstand','parking','train_station','roof','carport','bunker','construction','civic') or 'kirke' in use or b.name and k=='yes' and a>900 and 'historic' in t: continue
        ins=at.query(b.p.buffer(1),predicate='intersects') if at is not None else [];b.na=len(ins)
        lu=min(((L[i][0].area,L[i][1]) for i in lt.query(c,predicate='within')),default=(0,''))[1] if lt is not None else '';b.o=o;b.lu=lu
        Ln,W=o[3],o[4];y=num(f.get('Opførelsesår'));y=None if y and y<1500 else y;lv=num(t.get('building:levels')) or num(f.get('Antal etager'));b.yy=y or num(t.get('start_date'));w1='udhus' in use or 'garage' in use or 'carport' in use
        dwell=k in('detached','house','semidetached_house','bungalow','residential','terrace','apartments','dormitory') or 'hus' in use and not w1 or 'bolig' in use
        tall=getattr(b,'mh',0)>3.7
        if k=='greenhouse': ty='green'
        elif k=='allotment_house' or lu=='allotments': ty='allot' if a>16 else 'shed'
        elif (k in('garage','garages') or 'garage' in use and a<70) and not tall: ty='garage'
        elif (k in('shed','hut') or a<46 and b.na==0 or a<24 or w1 and a<60) and not tall: ty='garage' if 15<a<46 and Ln<9 and W>2.7 and (b.id%3 or 'garage' in use) else 'shed'
        elif k in('stable','barn','farm','farm_auxiliary','cowshed'): ty='farm'
        elif k in('retail','supermarket') or 'detailhandel' in use or st is not None and a>350 and len(st.query(b.p,predicate='intersects')): ty='market' if a>260 else 'town'
        elif k in('industrial','warehouse','hangar','transportation') or any(w in use for w in('lager','værksted','industri','forsyning')): ty='industry'
        elif k in('sports_centre','sports_hall') or 'hal' in use and 'idræt' in use or lu=='sport' and a>300: ty='hall'
        elif k in('school','kindergarten','college') or 'skole' in use or 'institution' in use and 'døgn' not in use or lu=='school': ty='school' if a>110 else 'shed'
        elif k in('hospital','university','office','commercial','public','fire_station','hotel','service','civic') or any(w in use for w in('kontor','hospital','universitet','undervisning','sundhed')): ty='office'
        elif lu in('industrial','railway') and not dwell: ty='industry'
        elif lu in('commercial','retail') and not dwell: ty='office' if W<19 or a<700 else 'market' if lu=='retail' else 'industry'
        elif 'række' in use or k=='terrace': ty='row'
        elif k=='apartments' or 'etagebolig' in use or k=='dormitory': ty='block' if a>150 or b.na>3 or (lv or 0)>2 else 'home'
        elif a<330 and k in('detached','house','semidetached_house','bungalow') or a<270 and b.na<=2 and W<15: ty='home' if b.na or a>62 or dwell or tall else 'shed'
        elif W>20 and b.na<=4: ty='office' if (lv or 2)>1 and a<2500 else 'industry'
        elif b.na>=3 and W<9.6 and Ln/W>2 and (lv or 1)<3: ty='row'
        elif b.na>=4 or lu=='residential' or dwell: ty='block' if W<19 else 'office'
        elif W<14 and Ln/W>1.8 and a<1500: ty='block' if a>300 else 'home'
        else: ty='office' if a>300 else 'home'
        b.ty=ty;C.append(b)
    # estates: equal houses close together share their look and their year
    R=[b for b in C if b.ty in('row','block','home')];T=STRtree([b.p for b in R]) if R else None;up={id(b):b for b in R}
    def find(b):
        while up[id(b)] is not b: b=up[id(b)]
        return b
    for b in R:
        big=b.ty!='home'
        for i in T.query(b.p.buffer(55 if big else 22),predicate='intersects'):
            k=R[i]
            if k is b or k.ty!=b.ty: continue
            da=abs(k.p.area-b.p.area)/max(k.p.area,b.p.area);dw=abs(k.o[4]-b.o[4])
            if (dw<1.1 if big else da<.06 and dw<.35) and not(b.yy and k.yy and abs(b.yy-k.yy)>12): x,y=find(b),find(k);up[id(max(x,y,key=lambda q:q.id))]=min(x,y,key=lambda q:q.id)
    G={}
    for b in R: G.setdefault(find(b).id,[]).append(b)
    for i,g in G.items():
        lv=sorted(x for x in(num(b.t.get('building:levels')) or num(b.f.get('Antal etager')) for b in g) if x)
        for b in g: b.glv=lv[len(lv)//2] if lv else None
        ys=sorted(b.yy for b in g if b.yy);y=ys[len(ys)//2] if ys else None
        for b in g: b.seed=i;b.grp=len(g);b.yy=b.yy or y
    K=[b for b in C if b.yy];kt=STRtree([b.p.centroid for b in K]) if K else None
    def guess(b):
        """year from the shape: small and square is old, long and low is from the sixties or later. ESTIMATED"""
        Ln,W,a=b.o[3],b.o[4],b.p.area;r=rng(b.seed)
        if b.ty=='home': return r.choice([1905,1926,1932,1937,1938]) if a<108 and Ln/W<1.5 else r.choice([1912,1928,1936,1951]) if Ln/W<1.3 and a<160 else r.choice([1938,1954,1958,1965]) if a<140 else r.choice([1963,1968,1972,1976])
        if b.ty=='row': return 1950 if W<9 else 1978
        if b.ty=='block': return 1948 if 8<W<11.3 else 1966 if W<14 else 1985
        return r.choice([1958,1968,1976,1988,2002])
    ng={}
    for b in C:
        if b.yy or b.seed in ng: b.yy=b.yy or ng[b.seed];continue
        g=guess(b);y=None
        if kt is not None:
            c=b.p.centroid;n=[K[i] for i in kt.query(c.buffer(170),predicate='intersects') if K[i].ty==b.ty]
            if n: n.sort(key=lambda k:k.p.centroid.distance(c));y=float(np.median([k.yy for k in n[:3]]))
        b.yy=(y if rng(b.seed+3).random()<.75 else g) if y else g;ng[b.seed]=b.yy
    # detached houses without a known year lean towards the houses around them
    Hm=[b for b in C if b.ty=='home'];ht=STRtree([b.p.centroid for b in Hm]) if Hm else None
    for b,y in [(b,float(np.median([Hm[i].yy for i in ht.query(b.p.centroid.buffer(48),predicate='intersects')]))) for b in Hm if not b.f.get('Opførelsesår')]:
        if rng(b.seed+9).random()<.55: b.yy=y
    for b in C:
        y=b.yy;r=rng(b.seed+1)
        if b.ty=='home': b.ty='villa' if y<1919 else ('funkis' if y>1930 and r.random()<.3 else 'murer') if y<1943 else 'hus50' if y<1962 else 'type70' if y<1990 else 'new'
        elif b.ty=='block': b.ty='town' if y<1926 else 'block30' if y<1959 else 'block60' if y<1984 else 'blocknew'
        if b.ty in('town',): b.ty=None
def rng(i): return random.Random(int(i)*7919+13)
# ---------- measures and colours ----------
#          plinth floor pitch bay
BASE={'villa':(.75,3.0,47,2.7),'murer':(.6,2.75,48,2.9),'funkis':(.5,2.7,24,3.1),'hus50':(.35,2.6,30,3.1),'type70':(.14,2.5,23,2.9),'new':(.1,2.7,28,2.8),'allot':(.18,2.2,20,2.3),'farm':(.2,2.6,45,3.2),
 'block30':(.95,2.78,41,0),'block60':(.55,2.8,14,0),'blocknew':(.2,3.0,20,0),'industry':(.3,5.2,7,7),'hall':(.3,6.4,8,6.5),'market':(.05,4.6,8,5.2),'school':(.15,3.3,16,3.3),'office':(.3,3.3,12,2.9)}
def dress(b,hexof):
    """called at the end of attrs(): overwrites the general values"""
    ty=b.ty;t=b.t;h=rng(b.seed);r=rng(b.id+5);a=b.p.area;_,u,v,Ln,W,_f=b.o;y=b.yy;b.year=b.year or y;roof=b.f.get('Tagdækning') or '';wall=b.f.get('Ydervæg') or '';lv=num(t.get('building:levels')) or num(b.f.get('Antal etager')) or getattr(b,'glv',None);S=b.sp={}
    xy=np.array(b.p.exterior.coords);z=dtm(xy[:,0],xy[:,1]);b.zlo=float(z.min());wc,rc=hexof(t.get('building:colour')),hexof(t.get('roof:colour'));rs=t.get('roof:shape');rs=rs if rs in('gabled','hipped','half-hipped','flat','pyramidal','skillion') else None
    b.g=b.fh=2.4;b.minh=0
    if ty in('garage','shed','green'):
        b.style='shed';b.L=1;b.z=float(np.percentile(z,70));b.eave=2.35 if a<60 else 2.7;b.hero=a>11 and ty!='green';big=a>70
        b.rs=rs or('flat' if ty=='garage' and h.random()<.6 or ty=='shed' and h.random()<.4 and a<40 else 'gabled');b.pitch=math.radians(18);b.rise=None;b.rm='felt' if b.rs=='flat' or h.random()<.6 else 'slate';b.rc=rc or h.choice([(70,70,72),(92,92,92),(110,108,104)])
        if W>12: b.rs='flat'
        b.wm='wood' if ty=='shed' and 'Mursten' not in wall or h.random()<.35 else 'brick' if h.random()<.7 else 'plaster';b.wc=wc or h.choice(WOOD if b.wm=='wood' else PLA if b.wm=='plaster' else RED+YEL);S['door']=h.choice([WHITE,(214,216,214),BROWN,(70,74,78),DGREEN])
        if ty=='green': b.wm=b.rm='glassroof';b.wc=b.rc=(176,196,200);b.rs='gabled' if W<9 else 'multi';b.span=6.5;b.eave=2.0;b.pitch=math.radians(26)
        return
    era=ty
    if ty=='row': era='villa' if y<1915 else 'murer' if y<1943 else 'hus50' if y<1963 else 'type70' if y<1992 else 'new'
    S['era']=era;pl,fh,pitch,S['bay']=BASE[era];b.style={'villa':'b1900','murer':'func','funkis':'func','hus50':'func','block30':'func','farm':'func','new':'new','blocknew':'new'}.get(era,'m70')
    if ty in HOME or ty=='row': L=lv or (2 if h.random()<(.35 if era in('villa','murer','funkis') and a<115 else .3 if ty=='row' and W<9 else .04) else 1)
    elif ty=='block30': L=lv or (2 if W<11.2 and y<1950 and a<520 else 3)
    elif ty=='block60': L=lv or h.choice([3,3,4])
    elif ty=='blocknew': L=lv or h.choice([3,4])
    elif ty in('industry','hall','market'): L=1
    elif ty=='school': L=lv or (1 if a<700 or h.random()<.6 else 2)
    else: L=lv or (1 if a<220 else 2 if a<900 else 3)
    L=max(1,int(round(min(L,12))))
    if ty=='allot' or era in('hus50','type70') and ty in HOME and not lv: L=1
    if ty in('industry','market','hall'): fh=(3.6 if a<220 else 4.4 if a<700 else 5.6 if a<3000 else 7.0)*(1.1 if ty=='hall' else .9 if ty=='market' else 1)
    b.L=L;b.fh=fh;b.g=pl+fh;b.eave=pl+fh*L+(.12 if L>1 or ty not in LIVE else .05);S['pl']=pl
    zq=float(np.percentile(z,88 if z.max()-z.min()<1.4 else 62));b.z=zq+.03
    # roof
    if 'lille' in roof: q='flat'
    elif ty=='villa': q=h.choice(['gabled','gabled','gabled','half-hipped','hipped'])
    elif era=='murer': q=h.choice(['gabled','gabled','half-hipped','half-hipped','hipped'] if Ln/W>1.15 else ['hipped','hipped','half-hipped','gabled'])
    elif era=='funkis': q=h.choice(['hipped','hipped','hipped','flat'])
    elif era=='hus50': q='gabled' if h.random()<.85 else 'hipped'
    elif era=='type70': q='flat' if h.random()<(.16 if 'stor' not in roof else 0) else 'gabled'
    elif era=='new': q=h.choice(['gabled','gabled','hipped','flat','flat'])
    elif ty in('allot','farm'): q='gabled'
    elif ty=='block30': q='gabled' if h.random()<.75 else 'hipped'
    elif ty=='block60': q='flat' if W>15 or h.random()<.55 else 'gabled'
    elif ty=='blocknew': q='flat'
    elif ty=='school': q='gabled' if W<15 and h.random()<.55 else 'flat'
    elif ty=='office': q='flat' if W>14.5 or h.random()<.6 or y>1965 else 'gabled'
    elif ty=='market': q='flat' if h.random()<.7 or W>30 else 'gabled'
    else: q='multi' if W>24 and y<1972 and h.random()<.75 else 'gabled' if W<34 and h.random()<.7 else 'flat'
    if rs and not(W>17 and rs!='flat'): q=rs
    if q in('hipped','gabled','half-hipped') and W>17 and ty in LIVE|{'office','school'}: q='flat' if W>21 else q;pitch=min(pitch,12)
    b.rs=q;b.span=h.choice([9,11,13]);pit=math.radians(pitch+h.uniform(-2.5,2.5) if pitch>12 else pitch);mx={'villa':5.6,'murer':5.0,'block30':4.9}.get(era,4.2 if ty not in BIG else 3.4);b.pitch=min(pit,math.atan(mx/max(W/2,1)));b.rise=None
    if q=='multi': b.pitch=math.radians(h.choice([18,24,30]))
    lo=b.pitch<math.radians(13)
    if era in('villa','murer','block30','farm'): b.rm='slate' if 'iber' in roof or h.random()<.14 and 'egl' not in roof else 'tile';b.rc=h.choice(ETER) if b.rm=='slate' else h.choice(TILER*3+TILED)
    elif era in('funkis','hus50'): b.rm='slate' if 'iber' in roof or h.random()<.4 and 'egl' not in roof else 'tile';b.rc=h.choice(ETER) if b.rm=='slate' else h.choice(TILER*2+TILED)
    elif era in('type70','new','block60','school','office'): b.rm='tile' if ('egl' in roof or 'eton' in roof or h.random()<.45 and era in('type70','new')) and not lo else 'felt' if 'pap' in roof or lo or era=='office' else 'slate';b.rc=h.choice(TILED+TILED+TILER[:2]) if b.rm=='tile' else h.choice([(84,84,86),(98,98,98)]) if b.rm=='felt' else h.choice(ETER)
    elif ty=='allot': b.rm=h.choice(['felt','felt','slate','tile']);b.rc=h.choice([(66,66,68),(96,94,90),(116,70,56),(70,84,74)]) if b.rm!='tile' else h.choice(TILER+TILED)
    else: b.rm='metalroof' if h.random()<.35 else 'slate' if y<1985 and h.random()<.55 and not lo else 'felt';b.rc=h.choice([(128,132,134),(104,108,112),(150,152,150)]) if b.rm!='felt' else (92,92,92)
    if q=='flat': b.rm='felt';b.rc=h.choice([(88,88,90),(104,102,100),(76,77,80)])
    b.rc=rc or b.rc
    # walls
    br='Mursten' in wall;con='eton' in wall;x=h.random();pick=lambda *k:h.choices([q[1:] for q in k],[q[0] for q in k])[0]
    if era=='villa': m=pick((5,'brick',RED),(2,'brick',YEL),(0 if br else 4,'plaster',PLA))
    elif era=='murer': m=pick((6,'brick',RED),(2.5,'brick',YEL),(0 if br else 3,'plaster',PLA),(.7,'brick',WSH))
    elif era=='funkis': m=pick((6 if not br else .5,'plaster',PLA[:5]),(2,'brick',YEL),(1,'brick',RED))
    elif era=='hus50': m=pick((4,'brick',YEL),(4,'brick',RED),(1 if not br else 0,'plaster',PLA),(1,'brick',WSH))
    elif era=='type70': m=pick((4,'brick',YEL),(2,'brick',BRN),(2,'brick',RED),(2,'brick',WSH),(.8 if not br else 0,'wood',[(70,52,40),(46,46,46)]))
    elif era=='new': m=pick((3,'plaster',WSH),(2,'brick',GRYB),(2,'brick',YEL+RED[:2]),(1,'wood',[(40,41,42),(150,112,76)]))
    elif era=='allot': m=pick((9,'wood',ALLOT),(1,'plaster',PLA))
    elif era=='farm': m=pick((3,'plaster',WSH),(3,'brick',RED))
    elif era=='block30': m=pick((5,'brick',RED),(4,'brick',YEL),(1 if not br else 0,'plaster',PLA[:7]))
    elif era=='block60': m=('concrete',[(214,210,202),(200,198,192),(224,220,210)]) if con else pick((4,'brick',YEL),(2,'brick',RED),(0 if br else 3,'concrete',[(214,210,202),(200,198,192),(224,220,210)]),(0 if br else 1.5,'plaster',WSH+[(206,210,206)]))
    elif era=='blocknew': m=pick((3,'brick',GRYB+RED[:3]),(2,'plaster',WSH),(2,'brick',YEL))
    elif era in('industry','hall'): m=('brick',h.choice([RED,YEL])) if br or y<1958 and not con or h.random()<.2 else pick((6,'cladding',[(196,200,202),(150,156,160),(132,138,144),(122,142,156),(214,210,198),(168,172,170),(190,96,80),(122,144,130)]),(1,'concrete',[(204,202,196)]),(2,'brick',YEL+RED[:2]))
    elif era=='market': m=pick((4,'brick',YEL+RED[:3]),(3,'cladding',[(214,214,210),(150,154,158),(184,186,184)]),(1,'brick',WSH))
    elif era=='school': m=('concrete',[(208,206,200)]) if con else pick((5,'brick',YEL),(3,'brick',RED),(1,'brick',WSH))
    else: m=('concrete',[(206,204,198),(188,188,184)]) if con else pick((3,'brick',YEL),(3,'brick',RED),(1,'brick',BRN),(0 if br else 2,'concrete',[(212,208,200),(190,190,186)]),(0 if br else 1.5,'plaster',WSH))
    if 'Træ' in wall and ty in HOME: m=('wood',WOOD)
    if 'Metal' in wall: m=('cladding',[(150,156,160)])
    b.wm,cs=m;i=h.randrange(len(cs));c=np.array(cs[i],float)
    if ty in HOME and ty!='allot': c=c*r.uniform(.95,1.04)+np.array([r.uniform(-5,5)]*3)
    b.wc=wc or tuple(float(np.clip(q,20,250)) for q in c)
    F={'villa':[WHITE]*5+[DGREEN,WINE,BROWN],'murer':[WHITE]*6+[DGREEN,(70,104,112)],'funkis':[WHITE]*3+[DGREEN,BLACK,WINE],'hus50':[WHITE]*4+[TEAK,BROWN,GREY],'type70':[BROWN,BROWN,TEAK,WHITE,WHITE,BLACK],'new':[BLACK,BLACK,(66,70,74),WHITE],'allot':[WHITE]*5+[DGREEN,BROWN],'farm':[WHITE,DGREEN,WINE],
     'block30':[WHITE]*5+[BROWN,DGREEN,(206,206,198)],'block60':[WHITE,WHITE,BROWN,GREY,(70,72,74)],'blocknew':[BLACK,(66,70,74)],'industry':[GREY,WHITE,(70,76,82)],'hall':[GREY,(70,76,82)],'market':[(54,58,62),WHITE],'school':[WHITE,BROWN,(64,92,120),WINE,GREY],'office':[WHITE,BROWN,(60,64,68),GREY]}[era]
    S['fc']=h.choice(F);S['dc']=h.choice(DOORC) if ty in('row','block30','block60') else r.choice(DOORC);S['v']=h.random();S['r']=r.random()
    S['plc']=h.choice([(128,124,120),(112,110,108),(150,146,140)]) if b.wm!='wood' else (130,128,124);S['acc']=h.choice([(64,96,128),(168,70,52),(84,124,96),(206,166,72),(88,92,96),(236,234,226),(150,110,80)])
    S['dark']=tuple(v*.8 for v in b.wc);S['band']=h.random()<(.5 if era in('villa','block30') else .25)
    if num(t.get('height')) and ty not in HOME:
        H=num(t['height']);ri=math.tan(b.pitch)*W/2 if q not in('flat','multi') else 0;b.eave=max(H-ri,2.6)
        if ty in LIVE or ty in('office','school'): b.L=max(1,int(round((b.eave-pl)/fh)));b.fh=(b.eave-pl-.12)/b.L;b.g=pl+b.fh
# ---------- front side and doors, used for both the house and its garden ----------
def plan(s,b):
    """front wall and doors: b.fe (wall), b.doors [(point, outward, kind)]. Same result in every process"""
    if hasattr(b,'doors'): return b
    c=np.array(b.p.exterior.coords);E=[];b.doors=[];b.fe=None;near=[i for i in s.wt.query(b.p.buffer(60),predicate='intersects')];P2={'residential':0,'living_street':0,'tertiary':1,'unclassified':0,'secondary':3,'service':7,'pedestrian':4,'footway':9,'path':12,'cycleway':14}
    for a,e in zip(c,c[1:]):
        L=float(np.linalg.norm(e-a))
        if L<2.4: continue
        d=(e-a)/L;n=np.array([d[1],-d[0]]);m=(a+e)/2
        if s.neighbour(b,m+n*.35): continue
        best=70.
        for i in near:
            w=s.ways[i]
            if w['h'] not in P2 or num(w['t'].get('layer'),0)<0: continue
            l=w['l'];q=np.array(l.interpolate(l.project(Point(m))).coords[0])-m;ds=float(np.linalg.norm(q))
            if ds<best and q@n>.35*ds: best=min(best,ds+P2[w['h']]+(10 if w['h']=='service' and w['t'].get('service')=='parking_aisle' else 0))
        E.append((best-min(L,24)*(.5 if b.ty in HOME else .9),dict(a=a,b=e,d=d,n=n,L=L,st=best)))
    if not E: return b
    f=b.fe=min(E,key=lambda e:e[0])[1];L=f['L'];r=rng(b.seed+2);ty=b.ty;at=lambda x:f['a']+f['d']*x
    if ty in HOME: k=[L/2] if ty in('murer','allot') and L<12.5 and L>6.5 or L<4.5 else [L*(.34 if b.id%2 else .66)]
    elif ty=='row':
        n=max(1,round(L/min(max(L/b.na,5.6),12.5))) if b.na>=2 else max(1,round(L/7.6));w=L/n;k=[w*(i+(.3 if i%2 else .7)) for i in range(n)];b.unit_w=w
    elif ty in('block30','block60','blocknew'):
        n=max(1,round(L/(17.5 if ty!='block60' else 19))) if L>11 else 1;w=L/n;k=[w*(i+.5) for i in range(n)];b.unit_w=w
    elif ty in('garage',): k=[]
    elif ty=='market': k=[L*(.35 if r.random()<.5 else .62)]
    elif ty in('industry','hall'): k=[min(L*.5,3.2+r.random()*3)]
    elif ty in('school','office'): k=[L/2] if L<34 else [L*.22,L*.72]
    else: k=[]
    b.doors=[(at(x),f['n'],ty) for x in k];return b
# ---------- walls ----------
def doors_on(b,e):
    a,d,n,L=e['a'],e['d'],e['n'],e['L'];return [float((p-a)@d) for p,m,_ in b.doors if abs((p-a)@n)<.06 and m@n>.9 and .6<(p-a)@d<L-.6]
def wall(s,b,M,e,z0,E,top):
    """one outer wall with openings, plinth, sills, entrances, balconies"""
    a,d,n,L=e['a'],e['d'],e['n'],e['L'];mat,col,S,ty,era=b.wm,b.wc,b.sp,b.ty,b.sp.get('era',b.ty);q=Q();pt=lambda x,z,o=0.:(a[0]+d[0]*x+n[0]*o,a[1]+d[1]*x+n[1]*o,z)
    def rect(m,x0,x1,y0,y1,o,c,u=None): q.q(m,pt(x0,y0,o),pt(x1,y0,o),pt(x1,y1,o),pt(x0,y1,o),c,u or ((x0,y0),(x1,y0),(x1,y1),(x0,y1)))
    full=lambda:rect(mat,0,L,z0,top,0,col)
    if e['nb'] or L<1.3 or ty in('shed','garage','green'):
        full()
        if ty=='garage' and not e['nb'] and b.fe is not None and abs((a-b.fe['a'])@n)<.05 and n@b.fe['n']>.9:
            k=max(1,round(L/3.1));w=min(2.5,L/k-.3)
            for i in range(k) if w>1.6 else (): s.addwin(a+d*(L*(i+.5)/k)+n*.02,(zg:=max(b.z-.02,float(np.max(dtm(*np.array([a+d*(L*(i+.5)/k+v*w)+n*.4 for v in(-.4,0,.4)]).T)))+.11)),n,w,min(2.08,max(1.75,E-zg-.05)),GARAGE,S['door'])
        elif ty=='shed' and not e['nb'] and b.fe is not None and n@b.fe['n']>.9 and L>1.7: s.addwin(a+d*L*.5+n*.02,(zg:=max(b.z,float(dtm(*(a+d*L*.5+n*.4)))+.12)),n,.85,min(1.95,max(1.6,E-zg-.05)),SDOOR,S['door'])
        elif ty!='green' and mat=='wood' and L>1: [rect(mat,x,x+.07,b.z-.1,E,.02,(226,224,214)) for x in(0,L-.07)]
        q.flush(M);return
    F0=b.z+(min(S['pl'],max(.06,b.eave-2.2)) if b.L==1 else S['pl']);fh=b.fh;xd=doors_on(b,e);f=b.fe;side='front' if f is not None and n@f['n']>.8 else 'back' if f is not None and (n@f['n']<-.8 or L>12.5 and ty in LIVE and ty not in HOME) else 'end';R=rn(*a,*d,b.id%9973);est=rng(b.seed+{'front':1,'back':2,'end':3}[side]);O=[];bal=[];fc=S['fc'];gx=np.linspace(.1,L-.1,max(3,int(L/1.5)));ground=[float(v) for v in dtm(a[0]+d[0]*gx+n[0]*.35,a[1]+d[1]*gx+n[1]*.35)];gz=lambda x:float(np.interp(x,gx,ground))
    def op(x,z,w,h,t,c=None,rec=.11,sh=None,sill=1):
        x0,x1=x-w/2,x+w/2
        if t in(SHOP,GDOOR,DOOR,SDOOR,GATE,TERR) and z<F0+1.2: # a door stands on the ground where it is, not on the ground of the whole house
            lo=max(gz(x0),gz(x),gz(x1))+(.22 if t==SHOP else .12)
            if lo>z: h=max(h-(lo-z),min(h,1.98));z=lo
        if z+h>E-.06 and E-.06-z>=(1.9 if t in(DOOR,SDOOR,GDOOR,TERR) else .6) and t not in(SHOP,GATE): h=E-.07-z # a low wall: the opening is made to fit
        if x0<.22 or x1>L-.22 or z+h>E-.06 or t not in(SHOP,GDOOR,DOOR,SDOOR,GATE,TERR) and z<gz(x)+.22: return False
        if any(x0<o[1]+.16 and x1>o[0]-.16 and z<o[3]+.12 and z+h>o[2]-.12 for o in O): return False
        O.append((x0,x1,z,z+h,t,c or fc,rec,sh,sill));return True
    def door(x,w=1.0,h=2.1,t=DOOR,c=None,lift=0): op(x,F0+lift,w,h,t,c or S['dc'],.16,None,0) and entrance(s,b,q,a,d,n,x,O[-1][2],w,O[-1][3]-O[-1][2],gz(x))
    def lit(x): return any(abs(x-k)<1.2 for k in xd)
    if ty in HOME and ty!='farm' or ty=='row':
        sets={'villa':[(DANNE,1.15,1.65,.75),(DANNE,1.15,1.65,.75),(DANNE,1.0,1.55,.85)],'murer':[(THREE,1.7,1.28,.82),(PANED,1.05,1.28,.82),(THREE,1.55,1.28,.82)],'funkis':[(BARS,2.0,1.35,.8),(BARS,1.3,1.35,.8),(ONE,.7,1.0,1.1)],'hus50':[(SQUARE,2.2,1.4,.75),(TWO,1.25,1.25,.9),(ONE,.75,1.0,1.15)],
          'type70':[(TWO,1.9,1.35,.8),(ONE,1.1,1.2,.95),(ONE,.6,1.15,1.0)],'new':[(ONE,1.3,1.5,.6),(TALL,1.2,2.05,.08),(ONE,.7,1.2,1.0)],'allot':[(TWO,1.05,1.0,.85),(PANED,.9,1.0,.85),(ONE,.6,.6,1.2)]}[era]
        big={'villa':(SASH,2.0,1.65,.75),'murer':(THREE,2.0,1.3,.8),'funkis':(BARS,2.5,1.4,.75),'hus50':(SQUARE,2.6,1.5,.65),'type70':(TERR,2.7,2.12,.04),'new':(TERR,2.8,2.15,.04),'allot':(TWO,1.4,1.05,.8)}[era]
        for x in xd: door(x,1.0 if era!='villa' else 1.1,2.1 if era!='villa' else 2.35,DOOR if era in('villa','murer') or S['v']<.35 else SDOOR)
        if ty=='row':
            w=getattr(b,'unit_w',7.5);m=max(1,round(L/w)) if side!='end' else 0;w=L/m if m else L
            for i in range(m):
                mir=(lambda x:x) if i%2 else (lambda x:w-x)
                for fl in range(b.L):
                    z=F0+fh*fl
                    if side=='front': t=big if fl==0 and era not in('type70','new') else sets[0];op(w*i+mir(w*.7),z+t[3],min(t[1],w*.4),t[2],t[0]);fl and op(w*i+mir(w*.3),z+sets[1][3],min(sets[1][1],w*.3),sets[1][2],sets[1][0]);fl==0 and w>6.4 and op(w*i+mir(w*.1),z+1.15,.55,.8,ONE)
                    else:
                        if fl==0: op(w*i+mir(w*.3),z+.05,min(1.9,w*.34),2.1,TERR,None,.1,None,0)
                        else: op(w*i+mir(w*.3),z+sets[1][3],min(sets[1][1],w*.3),sets[1][2],sets[1][0])
                        op(w*i+mir(w*.72),z+sets[0][3],min(sets[0][1],w*.38),sets[0][2],sets[0][0])
            if not m and L>5 and est.random()<.7: [op(L*.5,F0+fh*fl+sets[2][3],*sets[2][1:3],sets[2][0]) for fl in range(b.L)]
        else:
            m=max(1,round(L/S['bay']));pat=[]
            for k in range(m):
                x=L*(k+.5)/m;u=R.random();pat.append((x,None if lit(x) or side=='end' and u<.3 or u<.07 else big if side=='back' and k==m//2 or side!='back' and era in('hus50','funkis') and k==(0 if b.id%2 else m-1) and L>6 else sets[0] if u<.55 or L<6 else sets[1] if u<.85 else sets[2]))
            if era in('villa','murer') and mat!='wood' and side=='front' and L>7.4 and S['r']<.45: # bay window (karnap)
                kx=[i for i,(x,_) in enumerate(pat) if all(abs(x-k)>2.5 for k in xd) and 1.6<x<L-1.6]
                if kx and roomy(s,a+d*pat[kx[0]][0]+n*.5,2.2):
                    x=pat[kx[0]][0];pat[kx[0]]=(x,None);c=a+d*x;zt=F0+2.45;q.box(mat,c+n*.4,d,n,2.5,.8,z0,zt,col,'lrf');q.box('granite',c+n*.42,d,n,2.56,.84,z0,F0-.06,S['plc'],'lrf');q.box('metal',c+n*.43,d,n,2.7,.9,zt,zt+.12,(96,104,98),'lrftu')
                    s.addwin(c+n*.82,F0+.78,n,1.9,1.45,THREE,fc,b.id);[s.addwin(c+d*sg*1.27+n*.42,F0+.78,d*sg,.5,1.45,ONE,fc,b.id) for sg in(-1,1)];b.L>1 and op(x,F0+fh+.82,1.4,1.3,THREE)
            for fl in range(b.L):
                for x,t in pat:
                    if t is None and fl and lit(x): t=sets[1]
                    if t: op(x,F0+fh*fl+(t[3] if t[0]!=TERR or not fl else .8),min(t[1],L/m-.3),t[2] if t[0]!=TERR or not fl else 1.3,t[0] if t[0]!=TERR or not fl else TWO,None,.11,None,t[0]!=TERR)
    elif ty=='farm':
        for x in xd: door(x)
        for k in range(max(1,int(L/3.4))): x=L*(k+.5)/max(1,int(L/3.4));op(x,F0+.05,2.6,2.3,GARAGE,S['dc'],.1,None,0) if R.random()<.18 and side!='end' else op(x,F0+.95,1.1,1.0,PANED if S['v']<.5 else STEEL)
    elif ty in('block30','block60','blocknew'):
        b30=ty=='block30';w=getattr(b,'unit_w',16);m=max(1,round(L/w)) if side!='end' and L>7 else 0;w=L/m if m else L;wide=(SQUARE,1.95,1.38,.82) if b30 else (SQUARE,2.45,1.45,.8) if ty=='block60' else (TALL,1.5,2.1,.1);mid=(TWO,1.3,1.38,.82) if b30 else (TWO,1.6,1.45,.8) if ty=='block60' else (ONE,1.2,1.5,.7);sm=(ONE,.72,1.0,1.2);bside=side=='back' or side=='front' and S['v']>.8 and not b30
        for i in range(m):
            c=w*(i+.5);st=side=='front' and (any(abs(x-c)<2.5 for x in xd) or not xd)
            if st:
                for x in xd:
                    if abs(x-c)<2.5: door(x,1.5 if not b30 else 1.25,2.25,GDOOR if not b30 or S['v']<.4 else DOOR,S['dc'] if b30 else fc);c=x
                for fl in range(1,b.L): op(c,F0+fh*(fl-.5)+1.05,1.15 if b30 else 1.7,1.25 if b30 else 1.5,PANED if b30 and S['v']<.5 else TWO)
            cols=([(.11,wide),(.27,mid),(.395,sm),(.605,sm),(.73,mid),(.89,wide)] if w>14.5 else [(.15,wide),(.34,sm),(.66,sm),(.85,wide)]) if st else ([(.1,mid),(.25,wide),(.405,'b'),(.595,'b'),(.75,wide),(.9,mid)] if w>14.5 else [(.14,wide),(.37,'b'),(.63,'b'),(.86,wide)])
            for fl in range(b.L):
                z=F0+fh*fl
                for u,t in cols:
                    x=w*(i+u)
                    if t=='b':
                        if (fl or S['pl']>.8) and bside and op(x,z+.06,min(1.75,w*.15),2.15,TERR,None,.11,None,0): bal.append((x,z));continue
                        t=mid
                    op(x,z+t[3],min(t[1],w*.17),t[2],t[0],None,.12)
        if not m and L>4: # gable end: small windows, or only brick detail
            k=[.5] if L<8 or S['v']<.35 else [.3,.7];g=S['r']<.8 or L<9 or mat!='brick'
            for fl in range(b.L if g else 0): [op(L*u,F0+fh*fl+mid[3],mid[1]*.85,mid[2],mid[0]) for u in k]
            if not g and mat=='brick': [rect(mat,.5,L-.5,F0+fh*fl-.12,F0+fh*fl+.12,.012,S['dark'],((F0,0),(F0,L),(F0+.24,L),(F0+.24,0))) for fl in range(1,b.L)]
    elif ty in('industry','hall'):
        m=max(1,round(L/S['bay']));bay=L/m;hi=b.eave>5
        for x in xd: door(x,1.05,2.15,SDOOR if S['v']<.5 else GDOOR,S['acc'],min(0,gz(x)+.17-F0))
        for k in range(m):
            x=L*(k+.5)/m;u=R.random()
            if ty=='industry' and side!='end' and u<.34 and not lit(x): w=min(4.2,bay-1);op(x,gz(x)+.03,w,min(4.0 if hi else 3.0,b.eave-.8),GATE,S['acc'] if S['v']<.5 else (206,208,206),.16,None,0)
            elif u<.72 or side=='front' and u<.9: w=min(bay-.9,4.6);op(x,b.z+(b.eave-1.75 if hi else 1.15),w,1.15 if hi else 1.3,STEEL,None,.1);hi and u<.5 and side=='front' and op(x,b.z+1.1,w*.8,1.3,SQUARE)
    elif ty=='market':
        m=max(1,round(L/S['bay']));bay=L/m;sh=[t for pp,t in s.shopof.get(id(b),[])];import buildings;kd=buildings.shopkind(sh[0]) if sh else 1
        gl=side=='front'
        for x in xd: op(x,b.z+.03,2.6,2.5,GDOOR,fc,.15,(4,S['r']),0)
        for k in range(m):
            x=L*(k+.5)/m
            if gl: op(x,b.z+.35,bay-.7,2.35,SHOP,fc,.18,(kd,S['r']),0) or op(x+(1.2 if x>(xd or [x])[0] else -1.2),b.z+.35,bay-3.0,2.35,SHOP,fc,.18,(kd,S['r']),0) if bay>4.2 else None
            elif R.random()<.62: op(x,b.z+b.eave-1.7,bay*.62,.9,STEEL)
            elif R.random()<.08 and side=='back': op(x,gz(x)+.03,3.2,3.0,GATE,(206,208,206),.15,None,0)
    elif ty in('school','office'):
        sc=ty=='school';m=max(1,round(L/S['bay']));bay=L/m;nar=S['v']<.4 and not sc;ww=min(bay-.5,2.65) if not nar else 1.35
        for x in xd: door(x,2.0,2.35,GDOOR,fc,min(0,gz(x)+.72-F0))
        for fl in range(b.L):
            for k in range(m):
                x=L*(k+.5)/m;z=F0+fh*fl
                if side=='end' and L<16 and k not in(0,m-1): continue
                if op(x,z+.85,ww,1.65 if not nar else 1.75,SQUARE if sc or S['v']>.7 else TWO,None,.13) and sc and S['band']: rect('wood',x-ww/2,x+ww/2,z+.1,z+.8,.015,S['acc'])
    # ---- the wall itself: full-height strips between the columns of openings
    O.sort();G=[]
    for o in O:
        if G and o[0]<G[-1][1]+.001: G[-1][1]=max(G[-1][1],o[1]);G[-1][2].append(o)
        else: G.append([o[0],o[1],[o]])
    x=0;rv=tuple(v*.9 for v in col) if mat!='plaster' else tuple(min(255,v*1.02) for v in col)
    for x0,x1,os in G:
        rect(mat,x,x0,z0,top,0,col);y=z0;os.sort(key=lambda o:o[2])
        rows=[]
        for o in os:
            if rows and o[2]<rows[-1][1]-.001: rows[-1][1]=max(rows[-1][1],o[3]);rows[-1][2].append(o)
            else: rows.append([o[2],o[3],[o]])
        for y0,y1,rs in rows:
            if y0>y+.001: rect(mat,x0,x1,y,y0,0,col)
            rs.sort();xx=x0
            for o in rs:
                if o[0]>xx+.001: rect(mat,xx,o[0],y0,y1,0,col)
                if o[2]>y0+.001: rect(mat,o[0],o[1],y0,o[2],0,col)
                if o[3]<y1-.001: rect(mat,o[0],o[1],o[3],y1,0,col)
                xx=o[1]
            if xx<x1-.001: rect(mat,xx,x1,y0,y1,0,col)
            y=y1
        rect(mat,x0,x1,y,top,0,col);x=x1
    rect(mat,x,L,z0,top,0,col)
    if ty in('industry','hall','market') and mat in('brick','concrete') and L>9: # piers
        m=max(2,round(L/S['bay']));[q.box(mat,a+d*(L*k/m)+n*.07,d,n,.42,.14,z0,E-.05,tuple(v*.94 for v in col),'lrf') for k in range(1,m) if not any(o[0]-.25<L*k/m<o[1]+.25 for o in O)]
    lint=mat=='brick' and era in('villa','murer','hus50','block30','school') ;sillc={'villa':(206,202,194),'murer':(150,92,72) if S['v']<.5 else (96,94,92),'type70':(70,70,72),'new':(70,72,74),'blocknew':(70,72,74),'block60':(176,174,170)}.get(era,(190,186,178))
    for x0,x1,y0,y1,t,c,rec,sh,sill in O:
        w=x1-x0;q.q(mat,pt(x0,y0),pt(x0,y0,-rec),pt(x0,y1,-rec),pt(x0,y1),rv);q.q(mat,pt(x1,y0,-rec),pt(x1,y0),pt(x1,y1),pt(x1,y1,-rec),rv);q.q(mat,pt(x0,y1,-rec),pt(x1,y1,-rec),pt(x1,y1),pt(x0,y1),tuple(v*.8 for v in col))
        if not sill: q.q('granite',pt(x0,y0),pt(x1,y0),pt(x1,y0,-rec),pt(x0,y0,-rec),(150,148,142))
        s.addwin(a+d*((x0+x1)/2)-n*(rec-.02),y0,n,w,y1-y0,t,c,b.id,sh)
        if sill: o=.06;q.q('granite',pt(x0-.04,y0-.07,o),pt(x1+.04,y0-.07,o),pt(x1+.04,y0,o),pt(x0-.04,y0,o),sillc);q.q('granite',pt(x0-.04,y0,o),pt(x1+.04,y0,o),pt(x1+.04,y0,-rec),pt(x0-.04,y0,-rec),sillc)
        if lint and t not in(GARAGE,SHOP): rect('brick',x0-.08,x1+.08,y1,y1+.23,.01,S['dark'] if era!='villa' or not S['band'] else (222,208,180),((y1,x0),(y1,x1),(y1+.23,x1),(y1+.23,x0)))
        if era=='villa' and mat=='plaster' and sill: [rect('plaster',u0,u1,v0,v1,.02,(246,244,238)) for u0,u1,v0,v1 in((x0-.12,x0,y0,y1+.13),(x1,x1+.12,y0,y1+.13),(x0,x1,y1,y1+.13))]
    # ---- plinth, cellar windows, bands
    pc=S['plc'];cut=sorted((o[0]-.02,o[1]+.02) for o in O if o[2]<F0+.3);x=0;ph=F0-.06 if S['pl']>.3 or ty in('industry','hall') else b.z+.12;cel=ty=='block30' and S['pl']>.8
    for x0,x1 in cut+[(L,L)]:
        if x0-x>.06: rect('granite',x,x0,z0,ph,.035,pc);S['pl']>.5 and q.q('granite',pt(x,ph,.035),pt(x0,ph,.035),pt(x0,ph,0),pt(x,ph,0),pc)
        x=max(x,x1)
    if cel: [s.addwin(a+d*((o[0]+o[1])/2)+n*.04,b.z+.28,n,.8,.42,TWO,fc,b.id) for o in O if F0<o[2]<F0+1 and gz((o[0]+o[1])/2)<b.z+.12 and o[1]-o[0]<2.6]
    if S['band'] and mat in('brick','plaster') and b.L>1 and ty not in BIG: [rect(mat if mat=='brick' else 'plaster',u0,u1,F0+fh*fl-.1,F0+fh*fl+.05,.018,(226,214,190) if era=='villa' else tuple(v*.8 for v in col)) for fl in range(1,b.L) for u0,u1 in clear(L,O,F0+fh*fl-.1,F0+fh*fl+.05) if u0==0 and u1==L]
    if mat=='brick' and era in('villa','murer','block30') and e.get('eav',True): y=E-.34;q.q(mat,pt(0,y,.05),pt(L,y,.05),pt(L,y+.16,.05),pt(0,y+.16,.05),S['dark']);q.q(mat,pt(0,y,0),pt(L,y,0),pt(L,y,.05),pt(0,y,.05),S['dark'])
    if mat=='concrete' and ty in LIVE|{'office'}: # joints between the wall elements
        m=max(1,round(L/4.8));[rect('metal',L*k/m-.012,L*k/m+.012,F0,E,.006,(128,126,122)) for k in range(1,m) if not any(o[0]-.05<L*k/m<o[1]+.05 for o in O)];[rect('metal',0,L,F0+fh*fl-.012,F0+fh*fl+.012,.006,(128,126,122)) for fl in range(1,b.L)]
    if mat=='cladding':
        k=max(2,round(L/1.15));dk=tuple(v*.84 for v in col);y0=F0-.06
        for i in range(1,k):
            x=L*i/k;ys=sorted((o[2]-.05,o[3]+.05) for o in O if o[0]-.05<x<o[1]+.05);y=y0
            for p0,p1 in ys+[(top,top)]:
                if p0-y>.15: rect('cladding',x-.045,x+.045,y,p0,.012,dk)
                y=max(y,p1)
        rect('metal',0,L,top-.28,top,.02,S['acc'] if S['v']<.6 else dk)
    if mat=='wood': [rect('wood',x,x+.12,ph,E,.02,(240,238,230) if era=='allot' else tuple(v*.85 for v in col)) for x in(0,L-.12)]
    if ty=='market' and side=='front':
        y=b.z+2.95;h=min(1.15,top-y-.1);acc=S['acc'];q.box('metal',a+d*L/2+n*.55,d,n,L,1.1,y,y+.16,(150,152,152),'lrftu');rect('cladding',0,L,y+.16,y+.16+h,.06,acc)
        for t in [t for pp,t in s.shopof.get(id(b),[]) if not t.get('_used')][:2 if L>22 else 1]: w=min(6.5,L-.6,1+len(t['name'])*.36);i=sum(1 for q_,t2 in s.shopof.get(id(b),[]) if t2.get('_used')==2+round(L*7));x=(xd or [L/2])[0] if not i else L*.85 if (xd or [L/2])[0]<L*.6 else L*.15;s.signs.append([*(a+d*min(max(x,w/2+.2),L-w/2-.2)+n*.1),y+.3,*n,w,min(.75,h-.2),t['name'],1 if sum(acc)<400 else 0]);t['_used']=2+round(L*7)
    # ---- balconies
    bk=int(S['v']*40)%4;bc=[S['acc'],(214,210,202),b.wc if mat=='brick' else (226,224,216),(150,175,180)][bk]
    for x,z in bal:
        w,dp=(3.1,1.25) if ty=='block30' else (3.6,1.45);w=min(w,getattr(b,'unit_w',16)*.19);p=a+d*x+n*dp/2;q.box('concrete',p,d,n,w,dp,z-.16,z+.02,(190,188,182),'lrftu')
        for u,v,g in((a+d*x+n*dp,d,w),(a+d*(x-w/2)+n*dp/2,-n,dp),(a+d*(x+w/2)+n*dp/2,n,dp)):
            A,B=u-v*g/2,u+v*g/2;mt=['metal','concrete','brick' if mat=='brick' else 'plaster','railglass'][bk]
            q.q(mt,(*A,z+.1),(*B,z+.1),(*B,z+.98),(*A,z+.98),bc)
            if mt!='railglass': q.q(mt,(*B,z+.1),(*A,z+.1),(*A,z+.98),(*B,z+.98),tuple(v*.8 for v in bc))
            q.box('metal',u,v,(v[1],-v[0]),g,.05,z+.98,z+1.04,(90,92,94),'fbtu')
    # ---- gutter and downpipes
    if b.rs!='flat' and ty not in('allot',) and e.get('eav'):
        ov=b.sp.get('ov',.28);y=E-ov*e.get('sl',0)-.08;q.box('metal',a+d*L/2+n*(ov+.06),d,n,L,.11,y,y+.11,(118,122,118),'ftu')
        if L>4: q.box('metal',a+d*.22+n*.08,d,n,.08,.08,gz(.2),y,(118,122,118),'lrf')
    elif b.rs=='flat' and L>6: q.box('metal',a+d*.3+n*.06,d,n,.09,.09,gz(.3),top-.1,(110,112,112),'lrf')
    q.flush(M)
def roomy(s,p,r):
    P=Point(p);return not any(s.ways[i]['l'].distance(P)<r for i in s.wt.query(P.buffer(r))) and not len(s.tree.query(P.buffer(.4),predicate='intersects'))
def entrance(s,b,q,a,d,n,x,F0,w,h,g):
    """steps, landing and the small roof over a door"""
    era,S,ty=b.sp.get('era',b.ty),b.sp,b.ty;p=a+d*x;big=ty in('block30','block60','blocknew','office','school');rise=F0-g;ok=roomy(s,p+n*1.7,1.5);wd=w+(.7 if not big else 1.3);k=max(1,int(math.ceil(rise/.18-.15)));dp=.95 if ok else .5;st=(186,182,174)
    if rise>.05:
        q.box('granite',p+n*dp/2,d,n,wd,dp,g-.3,F0-.01,st,'lrft')
        for i in range(1,k if ok else min(k,2)): o=dp+.29*(i-.5);q.box('granite',p+n*o,d,n,wd,.3,g-.3,F0-.01-rise*i/k,st,'lrft')
        if k>3 and ok:
            for sg in(-1,1):
                e=p+d*sg*(wd/2-.05);q.box('metal',e+n*(dp-.05),d,n,.04,.04,F0,F0+.92,(50,52,54),'lrfb');q.box('metal',e+n*dp/2,d,n,.04,dp,F0+.88,F0+.93,(50,52,54),'lrtu')
    y=F0+h
    if not ok: return
    v=S['v']
    if big or era in('funkis','hus50','type70','new'):
        sx,sy=(w+1.4,1.35) if big else (w+.8,.95);c=(206,204,198) if era!='type70' else (74,58,46)
        if not big and v>.75: return
        q.box('concrete' if big else 'metal',p+n*sy/2,d,n,sx,sy,y+.12,y+.26,c,'lrftu')
        if big and v<.5: [q.box('metal',p+d*sg*(sx/2-.12)+n*(sy-.12),d,n,.07,.07,g,y+.12,(90,92,94),'lrfb') for sg in(-1,1)]
    elif era in('murer','villa','allot') and v<.72: # little tiled roof on brackets or posts
        sx,sy,rg=w+.9,1.05,.55;A,B=p-d*sx/2,p+d*sx/2;z=y+.16;mt=b.rm if b.rm in('tile','slate') else 'felt';o=n*sy
        for e0,sg in((A,1),(B,-1)):
            P=[(*e0,z),(*(e0+o),z),(*(p+o),z+rg),(*p,z+rg)];q.q(mt,*(P if sg>0 else [P[1],P[0],P[3],P[2]]),b.rc,((0,0),(sy,0),(sy,.8),(0,.8)));q.q('wood',*([P[1],P[0],P[3],P[2]] if sg>0 else P),(226,224,216))
        q.q('wood',(*(A+o),z),(*(B+o),z),(*(p+o+d*.01),z+rg-.02),(*(p+o-d*.01),z+rg-.02),(238,236,228))
        if era=='villa' or v<.3: [q.box('wood',p+d*sg*(sx/2-.1)+n*(sy-.12),d,n,.1,.1,g,z,(238,236,228),'lrfb') for sg in(-1,1)]
def gable(s,b,M,e,E,ts,hs):
    """windows, boarding or brick pattern in the triangle above the eave"""
    a,d,n,L=e['a'],e['d'],e['n'],e['L'];S,era,ty=b.sp,b.sp.get('era',b.ty),b.ty;gh=max(hs);tm=ts[hs.index(gh)];H=lambda x:float(np.interp(x,ts,hs));q=Q()
    pt=lambda x,z,o:(*(a+d*x+n*o),z)
    def win(x,z,w,h,t):
        if x-w/2<.3 or x+w/2>L-.3 or min(H(x-w/2),H(x+w/2))<z+h+.18: return False
        s.addwin(a+d*x+n*.02,E+z,n,w,h,t,S['fc'],b.id);q.q('granite',pt(x-w/2-.05,E+z-.07,.07),pt(x+w/2+.05,E+z-.07,.07),pt(x+w/2+.05,E+z,.07),pt(x-w/2-.05,E+z,.07),(190,186,178));q.q('granite',pt(x-w/2-.05,E+z,.07),pt(x+w/2+.05,E+z,.07),pt(x+w/2+.05,E+z,0),pt(x-w/2-.05,E+z,0),(190,186,178));return True
    t={'villa':DANNE,'murer':PANED,'funkis':BARS,'hus50':TWO,'farm':PANED,'block30':TWO,'block60':TWO,'type70':ONE,'new':ONE}.get(era,TWO)
    if ty in BIG:
        if gh>1.6: win(tm,.3,min(3.2,L*.2),.9,STEEL)
    elif gh>2.5:
        wd=[x for x in(tm-2.9,tm-1.0,tm+1.0,tm+2.9)] if gh>4.2 and L>9 else [tm-.85,tm+.85] if gh>3.1 else [tm]
        for x in wd: win(x,.55 if era!='villa' else .6,1.15 if len(wd)>1 else 1.35,1.25,t)
        if gh>4.3: win(tm,2.7,.7,.75,ONE)
    elif gh>1.3 and era in('hus50','type70') and S['v']<.5: win(tm,.35,.9,.5,ONE)
    if era=='villa' and gh>3: # light verge boards
        for x0,x1,h0,h1 in zip(ts,ts[1:],hs,hs[1:]):
            if x1-x0>.3: q.q('wood',pt(x0,E+h0-.2,.05),pt(x1,E+h1-.2,.05),pt(x1,E+h1,.05),pt(x0,E+h0,.05),(236,232,220))
    q.flush(M)
# ---------- things on the roof ----------
def roofbits(s,b,M,q,P,E,main,r):
    """chimneys, dormers, roof windows, solar panels, vents. q: footprint of this roof part"""
    from buildings import hp
    if b.rs not in('gabled','half-hipped','hipped') or len(P)<2 or b.style=='shed' or math.hypot(*P[0][:2])<.05: return
    S,ty,era=b.sp,b.ty,b.sp.get('era',b.ty);K=Q();v2=unit(np.array([-P[0][0],-P[0][1]]));ax=np.array([-v2[1],v2[0]]);qq=np.array(q.exterior.coords);lo,hi=(qq@ax).min(),(qq@ax).max();sl=math.hypot(P[0][0],P[0][1]);rv=(P[0][2]-P[1][2])/(2*sl);rh=P[0][2]-sl*rv;mk=lambda u:ax*u+v2*rv;Ln=hi-lo
    if rh<.7 or Ln<4 or ty in BIG: return
    if ty in('hus50','villa','murer','funkis','farm','block30','row') or era=='type70' and S['v']<.6:
        n=1 if ty in HOME else max(1,round(Ln/17)) if ty=='block30' else max(1,round(Ln/(2*getattr(b,'unit_w',7.5))))
        cb=(tuple(v*.96 for v in b.wc) if b.wm=='brick' and S['v']<.6 else (186,112,88));w=.62 if ty in HOME else .9
        for k in range(n):
            u=lo+Ln*((k+.5)/n if n>1 else (.34 if b.id%2 else .6));c=mk(u)+v2*(.0 if n>1 else r.choice([-.4,.4]));h=hp(P,c)
            if h<rh-1.2 or not q.contains(Point(c).buffer(.4)): continue
            K.box('brick',c,ax,v2,w,.52,E+h-.5,E+rh+.75,cb);K.box('brick',c,ax,v2,w+.1,.62,E+rh+.55,E+rh+.66,tuple(v*.85 for v in cb));K.box('metal',c,ax,v2,w*.6,.28,E+rh+.75,E+rh+.9,(60,58,56))
    top=rh;W=np.ptp(qq@v2);pl=[(1,P[0]),(-1,P[1])];f=b.fe
    fs=(1 if f is not None and v2@f['n']>.5 else -1 if f is not None and v2@f['n']<-.5 else 0)
    x=S['r'] if ty in HOME else S['v']
    if main and top>2.7 and era in('villa','murer','block30') and Ln>5.5 and ty!='row':
        n=1 if ty in HOME else max(1,round(Ln/8.5));kv=ty in('villa','murer') and x<.38 and fs and Ln>8
        for sg,p in pl:
            if kv and sg==fs: # wide dormer flush with the wall
                e0=max((qq@v2)*sg)*sg;w0=ax*(lo+hi)/2+v2*(e0-sg*.1)
                if q.buffer(.05).contains(Point(w0)) and q.contains(Point(w0-v2*sg*3)): s.dormer(b,M,ax*sg,v2*sg,w0,E,p,False,3.0,min(2.3,top-1.7),1.0);continue
            sky=ty=='block30' and S['r']<.6 or x>.72
            for k in range(n):
                if n>1 and r.random()<.25 or ty in HOME and sg!=fs and x<.5: continue
                w0=ax*(lo+Ln*(k+.5)/n)+v2*(rv+sg*top*(.66 if not sky else .5)/sl)
                if q.contains(Point(w0).buffer(.9)) and hp(P,w0)+1.95<top+.3: s.dormer(b,M,ax*sg,v2*sg,w0,E,p,sky,1.3 if b.id%2 or ty=='block30' else 1.9,1.35,.5 if b.id%2 else .3)
    elif main and ty in LIVE and x>.66 and top>1.6:
        for sg,p in pl[:1 if b.id%2 else 2]:
            for k in range(1,3): w0=ax*(lo+Ln*(k+r.uniform(-.2,.2))/3)+v2*(rv+sg*top*.72/sl);q.contains(Point(w0).buffer(.9)) and abs(hp(P,w0)-(p[0]*w0[0]+p[1]*w0[1]+p[2]))<.03 and s.dormer(b,M,ax*sg,v2*sg,w0,E,p,True)
    # solar panels on the slope that faces south most. ESTIMATED
    if main and ty in LIVE and rng(b.id+41).random()<(.07 if era in('villa','murer') else .15):
        sg,p=max(pl,key=lambda k:-(v2*k[0])[1]);o=v2*sg;L_=math.sqrt(1+sl*sl);dw=1.66/L_;rows=min(3,int((top/sl-.9)/dw));cols=min(8,int((Ln-3)/1.06));u0=lo+Ln*(.56 if Ln>12 else .5)-cols*.53;z=lambda c:E+p[0]*c[0]+p[1]*c[1]+p[2]+.09
        for i in range(cols) if rows>0 and b.rs=='gabled' else ():
            for j in range(rows):
                c=[ax*(u0+(i+x_)*1.04)+v2*rv+o*(.45+(j+y_)*dw) for x_,y_ in((.02,.98),(.98,.98),(.98,.02),(.02,.02))]
                if not all(q.contains(Point(k)) for k in c): continue
                if (c[1]-c[0])[0]*(c[2]-c[1])[1]-(c[1]-c[0])[1]*(c[2]-c[1])[0]<0: c=c[::-1]
                K.q('glassroof',*[(*k,z(k)) for k in c],(30,36,52))
    K.flush(M)
def protos(mk):
    """window kinds added to the general ones in buildings.protos()"""
    o={};o['w10']=mk(1.3,1.3,[('V',0,1,0)],.07);o['w11']=mk(1.0,1.2,[],.07);o['w12']=mk(1.7,1.28,[('V',0,1,-.17),('V',0,1,.17),('h',-.5,.5,.52)],.065,True,None,.03)
    o['w13']=mk(2.0,1.35,[('V',0,1,.2),('V',0,1,-.2),('h',-.5,.5,.33),('h',-.5,.5,.66)],.05,True,None,.028)
    o['w14']=mk(4.0,3.8,[],.1,True,[(-.5,.5,y/7+.004,(y+1)/7-.004) for y in(0,1,2,4,5,6)]+[(x/4-.03,x/4+.03,3/7,4/7) for x in(-1,0,1)]);o['w15']=mk(2.4,2.1,[('V',0,1,0)],.08)
    o['w16']=mk(4.0,1.2,[('v',0,1,x/4) for x in(-1,0,1)]+[('h',-.5,.5,.5)],.05,True,None,.04)
    o['w17']=mk(1.0,2.1,[],.08,True,[(-.44,.14,.03,.97),(.3,.44,.03,.97),(.14,.3,.03,.16),(.14,.3,.88,.97)]);return o
