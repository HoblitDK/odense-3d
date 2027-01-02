"""Bridges and underpasses with two levels: what is on top and what runs below.
One model for all: two edge lines A and B (bridge sides, or the two portals of a tunnel), an open space between them, and what carries the top.
MEASURED: edge lines and portals (GeoDanmark Bygvaerk, 2D + DVR90), height of the top and of the ground outside the edges (terrain and surface model 0.4 m),
piers, abutments, beam depth, portal shape and colours where the slanted photos of 2025 show them (read as numbers; see the table).
ESTIMATED (marked E in the table): what cannot be seen from the air: room height of most tunnels, piers hidden by trees, number of columns in a row, lamps, walls inside."""
import os,sys,math,pickle,gzip,json,numpy as np,shapely
import common
from common import *
from meshio import Mesh,tri
GRY=(184,183,178);LGT=(214,212,205);DRK=(140,139,135);BRK=(150,92,74);WOD=(150,122,94);ZNK=(150,156,160);BLK=(56,61,65);BLU=(150,176,200)
def T(name,p,q,w,H,da=None,db=None,**k):
    """underpass from p to q (points on the portals), clear width w, room height H, portal directions da and db"""
    p,q=np.array(p,float),np.array(q,float);d=(q-p)/np.linalg.norm(q-p);o=np.array([d[1],-d[0]]);r=w/2+1.6;L=[]
    for c,u in((p,da),(q,db)):
        u=o if u is None else np.subtract(u[1],u[0]);u=u/np.linalg.norm(u);u=u*np.sign(u@o);h=r/(u@o);L.append([tuple(c-u*h),tuple(c+u*h)])
    return dict(name=name,A=L[0],B=L[1],dl=tuple(d),void=('c',w),H=H,tun=1,**k)
def Br(name,A,B,void,**k): return dict(name=name,A=A,B=B,void=void,**k)
# void: open from .. to, metres along A (or ('c',w): w metres round the lower way). piers: (metres along A, kind, thickness[, number]). th beam + slab depth, eb depth of the visible edge, cant how far the edge sticks out
S=[
Br('Jernbanen over Kløvermosevej (syd)',[(-469.6,-1642.6),(-441.6,-1680.5)],[(-456.5,-1644.2),(-429.9,-1680.7)],(8.6,40.2),piers=[(16.5,'wall',.9),(32,'wall',.9)],th=1.5,eb=1.2,col=GRY,rail='pipe',rc=ZNK,top='ballast'),
T('Stitunnel ved hospitalets stop',(-433,-1699.2),(-419.6,-1690),3.6,2.9,arch=1.3,col=ZNK,inside=ZNK,mat='concrete'), # room height E
Br('Jernbanen over Kløvervænget',[(-511.7,-1594.5),(-496.8,-1612)],[(-500.7,-1589.8),(-487.2,-1604.9)],('c',9.5),th=.9,col=DRK,rail='pipe',rc=ZNK,top='ballast'),
Br('Falen over Svendborgbanen',[(-1061.1,-1149.5),(-1041.7,-1124.9)],[(-1049.8,-1169),(-1029.9,-1143.3)],(2,29),piers=[(10.4,'col',.7,3),(21.8,'col',.7,3)],th=1.,eb=.6,cant=1.2,col=LGT,rail='pipe',rc=BLK,top='slab'), # 3 columns in a row: E
T('Stitunnel under Kløvermosevej',(-1249.8,-1141.7),(-1228.9,-1125),3.2,2.5,((-1250.8,-1140.5),(-1248.8,-1142.9)),((-1227.9,-1126.3),(-1229.8,-1123.8)),col=GRY,inside=LGT,wings=[[(-1254.1,-1143,11.9),(-1250.8,-1140.5,15)],[(-1248.8,-1142.9,14.9),(-1252.4,-1145.9,11.9)],[(-1223.9,-1123.3,11.8),(-1227.9,-1126.3,14.9)],[(-1229.8,-1123.8,14.9),(-1225.6,-1120.8,12)]]), # room E
Br('Jernbanen over Kløvermosevej (nord)',[(-1446.9,-901.9),(-1414.4,-879.7)],[(-1453,-894.3),(-1420.6,-872)],(8.9,32.3),piers=[(13.3,'col',.9,3),(25.5,'col',.9,3)],th=1.1,col=LGT,rail='pipe',rc=BLK,top='ballast'),
T('Hovedbanen over Svendborgbanen',(-1091.5,-629.5),(-1099.9,-656.4),8,5.4,((-1079.4,-619.5),(-1100.1,-637.6)),((-1095.7,-655.4),(-1104.3,-659.1)),col=LGT,inside=GRY,rail='pipe',rc=ZNK), # room height E
T('Stitunnel under Grønløkkevej',(-551.5,-504.8),(-531.9,-499),3.4,2.4,col=(126,112,100),inside=LGT,mat='cladding'), # upright slats seen; room E
Br('Middelfartvej og letbanen over hovedbanen',[(-888.8,-309.1),(-801.9,-300.9)],[(-857.7,-281.4),(-792.1,-275.5)],(27.9,61.8),piers=[(39,'wall',1),(51,'wall',1)],th=1.4,eb=.8,cant=1.3,col=LGT,rail='pipe',rc=ZNK,top='slab'),
Br('Rugårdsvej over hovedbanen og Langesøstien',[(-616.1,207.5),(-537.4,210.7)],[(-596.5,234.6),(-520.3,238.1)],(13.2,73.7),piers=[(25.2,'col',.8,5),(38.2,'col',.8,5),(50.9,'col',.8,5),(63.6,'col',.8,5)],th=1.,eb=.7,cant=1.4,col=LGT,rail='pipe',rc=BLK,top='slab'), # 5 columns in a row: E
Br('Stadionvej over stierne',[(-1207.5,235.2),(-1179.1,266.2)],[(-1220.7,244.3),(-1189.1,280.9)],(1,36),piers=[(21.6,'wall',5.2)],th=1.1,col=LGT,rail='pipe',rc=BLK,top='slab'),
Br('Cykelbro over Møllemarksvej',[(-1526.3,457.2),(-1496.8,444.6)],[(-1525,459.5),(-1495.1,447.1)],(4,27.5),th=.45,rise=.7,col=(112,104,94),rail='pipe',rc=BLK,top='asphalt2',prof=[(0,13.1),(8,13.4),(16,13.6),(24,13.4),(32,13.1)]),
Br('Zoobroen (syd)',[(-25.4,-2176.8),(22.4,-2165.4)],[(-29.2,-2174.8),(21.9,-2162.4)],(4,44),piers=[(19.5,'col',.5,2),(30,'col',.5,2)],th=.6,eb=.4,cant=.5,col=LGT,rail='pipe',rc=ZNK,top='wood',prof=[(0,8.9),(2,9.3),(8,10),(14,10.4),(22,10.6),(28,10.6),(36,10.2),(43,9.7),(49,9.3)]), # second pier row E
Br('Jernbanen over Gustav Johannsens Vej',[(-220.6,-2139.9),(-209.6,-2164.6)],[(-211.2,-2136.3),(-200.1,-2160.8)],('c',8.5),H=4.3,arch=1.9,col=DRK,top='ballast'),
T('Viadukt Jernbanen, 2,2 m',(-239.2,-2101.3),(-228.3,-2096.1),6.8,2.35,((-240.8,-2097.6),(-237.5,-2104.9)),((-230,-2092.4),(-226.6,-2099.8)),col=GRY,inside=GRY,rail='pipe',rc=ZNK,wings=[[(-244,-2098.9,13.1),(-240.8,-2097.6,14.9)],[(-237.5,-2104.9,14.9),(-239.7,-2106,13.6)],[(-227.8,-2091.3,13.6),(-230,-2092.4,15.1)],[(-226.6,-2099.8,15.2),(-224.3,-2099,13.8)]]), # room height from the sign 2.2 m
Br('Tietgens Allé over Odense Å',[(-73,-1686),(-39.7,-1685.2)],[(-68.1,-1644.2),(-32.3,-1650.4)],(2,31.5),th=1.,eb=.7,cant=.8,col=LGT,rail='pipe',rc=BLK,top='slab',below=0,lw=6.), # the two narrow light gaps between cycle deck and road deck are closed here
Br('Gangbro over Kløvermosevej',[(-388.5,-1684),(-385.3,-1643.4)],[(-385.3,-1685.1),(-382.7,-1644.4)],(8,34),piers=[(10.7,'col',.35,2),(31.4,'col',.35,2)],th=.45,col=BLU,rail='truss',rc=BLU,top='wood',prof=[(0,15.85),(8,16.2),(18,16.5),(28,16.2),(34,15.9),(41,15.6)]),
T('Stitunnel under Søndre Boulevard',(26.85,-1207.3),(-.7,-1188.5),4.2,2.7,((25.7,-1209.5),(28,-1205.2)),((4.8,-1179.1),(-6.1,-1197.9)),col=LGT,inside=LGT,wings=[[(30.7,-1214.2,9),(25.7,-1209.5,11.6)],[(28,-1205.2,12),(34.8,-1207.3,9)]],close=17), # room E; two light wells between the carriageways are measured but closed here
Br('Åløkke Allé over banen',[(-394.8,378.2),(-389.2,459.1)],[(-370.2,388.1),(-364,472.8)],(12,62),piers=[(22,'col',.8,4),(35,'col',.8,4),(48,'col',.8,4)],th=1.1,eb=.7,cant=1.2,col=GRY,rail='pipe',rc=BLK,top='slab'), # piers E
T('Langesøstien under Åløkke Allé',(-388.2,482.3),(-357.8,507.6),4,2.7,col=GRY,inside=LGT), # room E
Br('Stibro over Odense Å (Fruens Bøge)',[(121.6,-1424.6),(129.6,-1405)],[(125.1,-1425.5),(133.3,-1405.6)],(2,19.5),th=.5,rise=.4,col=DRK,rail='pipe',rc=BLK,top='asphalt2'),
Br('Cykelbro over Odense Å (Hunderup)',[(207.8,-1242),(238,-1252)],[(209.2,-1237.9),(239.3,-1247.5)],(2,29.5),th=.4,rib=2.3,col=LGT,rail='pipe',rc=ZNK,top='asphalt2'), # east half hidden by trees: E, mirrored
Br('Kastanievej over Odense Å',[(345.6,-894.7),(379,-904.5)],[(349.5,-882.1),(380.9,-891.8)],(5.8,26.8),piers=[(11.4,'cut',1.),(21.6,'cut',1.)],th=.7,col=LGT,rail='bars',rc=LGT,top='slab',under_=(882033024,),lift=(5.8,10.7,7.02)),
Br('Slusebroen i Munke Mose',[(492.2,-459.8),(515.6,-497.3)],[(497.3,-456.6),(520.3,-493.6)],(2.2,39),piers=[(5,'cut',.9),(9.6,'cut',.9),(14.2,'cut',.9),(18.8,'wall',1.4),(29.4,'wall',1.)],th=.5,eb=.5,col=LGT,col2=(20,(74,78,82)),rail='wire',rc=(104,110,114),top='wood',gaps=((19.6,28.6),(23.2,28.4)),prof=[(0,7.75),(5,7.95),(14,8.1),(24,8.05),(34,7.85),(44.2,7.6)]), # timber deck of about 2008; see lm_filosof.py
T('Jarlsberggade under banen',(279,489.3),(277,576.3),9,4.1,((271.7,489),(290.5,489.7)),((267.6,575.8),(286.6,576.7)),arch=2.7,col=BRK,mat='brick',inside=GRY,rail='pipe',rc=ZNK,ring=1),
T('Stitunnel under Næsbyvej',(128.3,802.5),(149,814.8),4.7,3.6,((131.8,799.8),(114.8,813.2)),((144.8,817),(154.1,809.9)),arch=2.2,col=LGT,inside=GRY,rail='pipe',rc=ZNK,wings=[[(131.2,793.8,8.8),(131.8,799.8,11.2)],[(124.9,805.2,11.2),(116.3,800.6,6.8)],[(144.8,817,11.2),(146.6,826.7,6.4)],[(151.9,811.5,11.2),(160.4,811.1,8.4)]]),
Br('Klaregade/Klosterbakken over Odense Å',[(841.8,-473.9),(836,-448.5)],[(857.5,-469),(850.6,-445.2)],(2,22),th=.5,rise=.5,col=GRY,rail='pipe',rc=BLK,top='slab'),
Br('Stibro ved Klosterhaven',[(968.2,-435.7),(961.1,-415)],[(970.8,-434.9),(964.1,-416)],(2,20),th=.4,rise=.5,col=DRK,rail='bars',rc=BLK,top='asphalt2',prof=[(0,6.1),(4,6.4),(8,6.85),(12,6.9),(18,6.4),(22,6.2)]),
Br('Parkbro 1, Odense Å',[(998.1,-271.5),(1012.3,-272)],[(998.9,-268.8),(1012.5,-269.3)],(1.5,12.7),th=.35,rise=.3,col=WOD,rail='wood',rc=WOD,top='wood',prof=[(0,5.5),(3,5.7),(6,5.9),(9,5.95),(14.2,5.5)]),
Br('Parkbro 2, Odense Å',[(1022.7,-292.1),(1026,-285.9)],[(1025.6,-293.5),(1028.9,-287.5)],(1,6),th=.3,col=WOD,rail='wood',rc=WOD,top='wood'),
Br('Træbro, Eventyrhaven syd',[(1094.8,-221.9),(1107.7,-234.7)],[(1097.4,-217.9),(1110.9,-231.2)],(1.5,16.5),piers=[(6,'col',.22,3),(12,'col',.22,3)],th=.45,col=(96,76,58),rail='wood',rc=WOD,top='wood',prof=[(0,5.7),(4,6.0),(8,6.25),(12,6.2),(18,5.7)]), # legs E
Br('Buet træbro, Eventyrhaven',[(1036.2,-165.7),(1047.7,-186.3)],[(1040.5,-163.2),(1051.6,-183.8)],(1.5,22),piers=[(6.5,'col',.25,3),(17,'col',.25,3)],th=.5,rise=.2,col=(96,76,58),rail='wood',rc=(186,140,88),top='wood'),
Br('Albanibroen',[(1146.8,-118.3),(1182.4,-153.3)],[(1158.5,-95.8),(1194.8,-131.6)],(3,46),piers=[(16.6,'col',.8,6),(31.7,'col',.8,6)],th=1.3,eb=1.,cant=1.,col=LGT,rail='bars',rc=ZNK,top='slab'),
Br('Stibro ved Åhaven',[(1309.7,-17.8),(1317.2,-36.9)],[(1313.3,-17.9),(1321.1,-36)],(1.5,19),th=.45,col=DRK,rail='pipe',rc=BLK,top='asphalt2',prof=[(0,6.05),(2,6.2),(5,6.5),(10,6.6),(15,6.5),(18,6.3),(20.5,6.0)]),
Br('Jernbanen over Thomas B. Thriges Gade',[(1057.4,588.8),(1098.7,594.9)],[(1058.6,608.1),(1099.6,614.1)],(2.8,41),piers=[(22.3,'wall',.9)],th=1.2,haunch=1.8,col=LGT,rail='pipe',rc=ZNK,top='ballast',wings=[[(1057.4,588.8,14.3),(1053.3,583.7,13.2)],[(1098.7,594.9,14.2),(1102.2,595.4,14.2),(1106.2,592.1,12.2)],[(1099.6,614.1,14.3),(1103.5,618.9,12.1),(1105.8,621.4,9.8)]]),
]
cross=lambda a,b:a[0]*b[1]-a[1]*b[0]
class Site:
    def __init__(s,k,d):
        s.k=k;s.__dict__.update(dict(piers=[],th=.6,eb=None,cant=0,rise=0,rib=0,haunch=0,H=None,arch=0,tun=0,col=GRY,inside=None,mat='concrete',rail=None,rc=BLK,top=None,wings=[],holes=[],ring=0,under_=(),lift=None,lw=3.,dl=None,prof=None,close=0,below=1,gaps=None,col2=None),**d)
        s.A=np.array(s.A,float);s.B=np.array(s.B,float);s.ea=s.A[1]-s.A[0];s.L=float(np.linalg.norm(s.ea));s.ea/=s.L;s.D0=Polygon([*s.A,*s.B[::-1]]).buffer(0);s.D=s.D0
        s.holes=[list(Polygon(h).buffer(-.5,join_style='mitre').exterior.coords)[:-1] for h in s.holes]
        for h in s.holes: s.D=s.D.difference(Polygon(h).buffer(0))
        s.inside=s.inside or s.col;s.eb=s.eb or s.th;s.low=[]
    def frame(s,dl):
        """dl: direction of the lower way. Point = A0 + ea*s + dl*t; t runs from 0 on A to tb(s) on B"""
        m=s.B.mean(0)-s.A.mean(0);dl=np.array(dl,float);dl/=np.linalg.norm(dl);s.dl=dl*np.sign(dl@m);s.cr=cross(s.ea,s.dl);eb=s.B[1]-s.B[0];w=s.B[0]-s.A[0]
        # s.A0+ea*x+dl*t = B0+eb*r  ->  linear in x
        f=lambda x:cross(w-s.ea*x,eb)/cross(s.dl,eb);s.t0=f(0.);s.t1=f(1.)-s.t0
    def tb(s,x): return s.t0+s.t1*np.asarray(x,float)
    def loc(s,x,n): a=np.asarray(x,float)-s.A[0,0];b=np.asarray(n,float)-s.A[0,1];return (a*s.dl[1]-b*s.dl[0])/s.cr,(s.ea[0]*b-s.ea[1]*a)/s.cr
    def pt(s,x,v): x=np.asarray(x,float);t=s.tb(x)*v;return s.A[0]+x[...,None]*s.ea+np.asarray(t)[...,None]*s.dl
    def z(s,x,n):
        """height of the top"""
        g,x0,n0=s.tg;u=np.clip((np.asarray(x,float)-x0)*2,0,g.shape[1]-1.001);v=np.clip((np.asarray(n,float)-n0)*2,0,g.shape[0]-1.001);i=u.astype(int);j=v.astype(int);a,b=u-i,v-j
        return (g[j,i]*(1-a)+g[j,i+1]*a)*(1-b)+(g[j+1,i]*(1-a)+g[j+1,i+1]*a)*b
    def top_(s,x,v): p=s.pt(x,v);return s.z(p[...,0],p[...,1])
    def floor(s,x,v): return s.low_z(x,v)
    def low_z(s,x,v):
        """ground in the open space: straight lines between the measured heights at both sides"""
        q,f,h=s.fl;return np.interp(x,q,f)*(1-np.asarray(v))+np.interp(x,q,h)*v
    def under(s,x,v):
        """underside at x metres along A, v from edge A (0) to edge B (1)"""
        x=np.asarray(x,float);v=np.broadcast_to(np.asarray(v,float),x.shape);a,b=s.v[0],s.v[1];c=(a+b)/2;w=b-a;z=s.top_(x,v);r=np.clip(np.abs(x-c)/(w/2),0,1)
        if s.H:
            f=s.floor(np.full_like(x,c),v);h=f+s.H if not s.arch else f+s.H-s.arch*(1-np.sqrt(np.maximum(0,1-r*r)));return np.minimum(h,z-.3)
        t=s.tb(x)*v;e=(t<s.cant)|(s.tb(x)-t<s.cant) if s.cant else np.zeros(x.shape,bool);d=np.where(e,s.eb,s.th)+s.rise*r*r
        if s.haunch:
            k=np.min([np.abs(x-q) for q in(a,b,*[p+j*t_/2 for p,_,t_,*_ in s.piers for j in(-1,1)])],0);h=s.haunch;q=np.clip(h-k,0,h);d=d+(h-np.sqrt(np.maximum(0,h*h-q*q)))
        return z-d
    def dark(s,x,v):
        """less light far from the open ends"""
        t=s.tb(x)*v;d=np.minimum(t,s.tb(x)-t);h=s.H or 4.;return .34+.66*np.exp(-np.maximum(d-.3,0)/(2.2*h))
SITES=[Site(k,d) for k,d in enumerate(S)];BY={s.name:s for s in SITES}
U_=unary_union([s.D for s in SITES]);shapely.prepare(U_)
def _way(e): return 'g' in e and len(e['g'])>1 and ('highway' in e['t'] or e['t'].get('railway') in('rail','tram')) and e['t'].get('area')!='yes' and e['t'].get('highway') not in('corridor','elevator','proposed','construction')
def _frames(osm):
    """direction of the lower way, and which ways are below. Done once"""
    if SITES[0].dl is not None and hasattr(SITES[0],'v'): return
    for s in SITES:
        W=[];I=s.D.buffer(.5)
        for e in osm:
            if not _way(e): continue
            g=e['g']
            if g[:,0].max()<s.A[:,0].min()-60 or g[:,0].min()>s.A[:,0].max()+60 or g[:,1].max()<s.A[:,1].min()-70 or g[:,1].min()>s.A[:,1].max()+70: continue
            l=LineString(g);q=l.intersection(I)
            if q.length<1.5: continue
            q=max(getattr(q,'geoms',[q]),key=lambda a:a.length);c=np.array(q.coords);W.append((e,l,c,q.length))
        tun=lambda e:e['t'].get('tunnel') in('yes','building_passage','covered') or num(e['t'].get('layer'),0)<0
        n=np.array([-s.ea[1],s.ea[0]]);cand=[]
        for e,l,c,L in W:
            d=(c[-1]-c[0])/max(np.linalg.norm(c[-1]-c[0]),1e-6);low=tun(e) if s.tun else ('bridge' not in e['t'] or e['id'] in s.under_) and abs(d@n)>.45
            if low: cand.append((e,l,c,L,d))
        if s.dl is None:
            if cand: b=max(cand,key=lambda q:q[3]*({'rail':9}.get(q[0]['t'].get('railway'),5 if q[0]['t'].get('highway') in DRIVE_ else 1)));s.frame(b[4])
            else: s.frame(s.B.mean(0)-s.A.mean(0))
        else: s.frame(s.dl)
        if s.void[0]=='c':
            c=s.L/2
            if not s.tun and cand: m=max(cand,key=lambda q:q[3]);c=float(s.loc(*np.array(m[1].intersection(s.D).centroid.coords[0]))[0])
            w=s.void[1]/abs(s.cr);s.v=(max(c-w/2,.8),min(c+w/2,s.L-.8))
        else: s.v=s.void
        s.low=[]
        for e,l,c,L,d in cand:
            x,t=s.loc(c[:,0],c[:,1]);m=float(x.mean())
            if s.below and s.v[0]-.5<m<s.v[1]+.5: s.low.append(e['id'])
        s.lowU=[c for i in s.low for e in osm if e['id']==i for c in [np.asarray(e['g'],float)]] if s.tun else None
DRIVE_={'motorway','secondary','tertiary','residential','unclassified','living_street','service'}
def gz(x,n,z=None):
    """ground height, in the open space below a bridge without the smear of the 1 m grid at its walls"""
    x=np.asarray(x,float);n=np.asarray(n,float);sh=x.shape;z=np.array(dtm(x,n) if z is None else z,float).reshape(-1);x=x.reshape(-1);n=n.reshape(-1)
    if not len(x): return z.reshape(sh)
    for s in SITES:
        b=s.D0.bounds
        if b[0]>x.max() or b[2]<x.min() or b[1]>n.max() or b[3]<n.min(): continue
        u,t=s.loc(x,n);v=t/s.tb(u);m=(u>=s.v[0]-.02)&(u<=s.v[1]+.02)&(v>=0)&(v<=1)
        m[m]=shapely.contains_xy(s.D0,x[m],n[m])|(shapely.distance(s.D0,shapely.points(x[m],n[m]))<.01) # a skewed end closes the space earlier
        if m.any(): z[m]=s.low_z(u[m],v[m])
    return z.reshape(sh)
LAND=5.
def land(x,n,z):
    """ground right outside a deck: runs smoothly into the top of the bridge where the two are nearly level (the 1 m grid smears the drop at the sides into the roadway)"""
    for s in SITES:
        b=s.D0.bounds
        if b[0]-LAND>x.max() or b[2]+LAND<x.min() or b[1]-LAND>n.max() or b[3]+LAND<n.min(): continue
        k=np.where((x>b[0]-LAND)&(x<b[2]+LAND)&(n>b[1]-LAND)&(n<b[3]+LAND))[0]
        if not len(k): continue
        d=shapely.distance(s.D0,shapely.points(x[k],n[k]));u,t=s.loc(x[k],n[k]);tb=s.tb(u);v=t/tb;o=~((u>s.v[0]-.02)&(u<s.v[1]+.02)&((v<=0)|(v>=1)|(d==0))) # never beside or below the open space
        top=s.z(x[k],n[k]);w=np.clip(1-d/LAND,0,1);w=w*w*(3-2*w)*np.clip((1.-np.abs(top-z[k]))/.4,0,1)*(o&(d>0)|(d==0)&o);z[k]=z[k]*(1-w)+top*w
    return z
def up(x,n):
    """top of a bridge, or the ground beside it"""
    for s in SITES:
        if s.D.contains(Point(x,n)): return float(s.z(x,n))
    return float(dtm(x,n))
def no_tree(x,n,road):
    """a mapped tree point on a bridge deck, or on the carriageway right at its ends, is a wrong point"""
    p=Point(x,n);return any(not s.tun and (s.D.contains(p) or s.D.distance(p)<12 and road.contains(p)) for s in SITES)
CACHE=os.path.join(ROOT,'tools','__pycache__','bridges.pkl')
def _tops():
    """height of every top from the measured models, and the ground below joined between what is measured on both sides"""
    from opendata import H
    from scipy.ndimage import gaussian_filter,distance_transform_edt
    for s in SITES:
        x0,n0,x1,n1=[int(v) for v in(*np.floor(np.array(s.D0.bounds[:2])-16),*np.ceil(np.array(s.D0.bounds[2:])+16))];X,N=np.meshgrid(np.arange(x0,x1+.01,.5),np.arange(n0,n1+.01,.5));bx=(x0-1,n0-1,x1+1,n1+1)
        te=np.asarray(H('Terraen',bx).at(X.ravel(),N.ravel()),float).reshape(X.shape)
        x,t=s.loc(X,N);tb=s.tb(x);e=(.7 if tb.mean()<12 and not s.tun else 1.5)/abs(s.cr);inn=(t>e)&(tb-t>e);w=1.5 if s.tun else 9.;M=inn&(x>-w)&(x<s.L+w);core=inn&(x>s.v[0])&(x<s.v[1])
        src='terrain model'
        if s.prof: te=np.where(inn&(x>0)&(x<s.L),np.interp(x,*np.array(s.prof,float).T),te);src='surface model and bridge edges' # read from the models where no crown of a tree hangs over
        if s.close: from scipy.ndimage import grey_closing;te=np.where(M,grey_closing(te,s.close),te)
        # near the sides the models mix deck and ground: keep only what agrees with the middle of the same cross-section
        if s.tun: M&=te>np.median(te[core])-1.9
        elif not s.prof:
            xr=np.arange(-9,s.L+9.1,1.);r=[]
            R=H('Terraen',bx)
            for q in xr: u=s.pt(np.full(11,q),np.linspace(.3,.7,11));r.append(np.median(R.at(*u.T)))
            r=np.array(r);r=np.array([np.median(r[max(0,j-2):j+3]) for j in range(len(r))]);M&=np.abs(te-np.interp(x,xr,r))<(.9 if tb.mean()>30 else .3)
        W=gaussian_filter(M.astype(float),2.4);Z=gaussian_filter(np.where(M,te,0.),2.4)/np.maximum(W,1e-9);ok=W>.02;i=distance_transform_edt(~ok,return_distances=False,return_indices=True);Z=Z[tuple(i)];
        if not s.tun and not s.prof: # a deck has the same cross-section all along: middle line + median of the cross-section; the measured surface at both ends
            v=t/tb;R=te-np.interp(x,xr,r);vb=np.linspace(0,1,max(5,int(tb.mean()*abs(s.cr)))+1);vc=(vb[1:]+vb[:-1])/2;cr=M&(x>0)&(x<s.L);q=np.array([np.median(R[cr&(v>=i)&(v<j)]) if (cr&(v>=i)&(v<j)).sum()>25 else np.nan for i,j in zip(vb,vb[1:])]);q=np.zeros(len(q)) if np.isnan(q).all() else q;k=~np.isnan(q);rs=np.convolve(np.pad(r,4,'edge'),np.hanning(11)[1:-1]/np.hanning(11).sum(),'valid')
            w=np.clip(np.minimum(x,s.L-x)/5,0,1);w=w*w*(3-2*w);Z=Z*(1-w)+w*(np.interp(x,xr,rs)+np.interp(v,vc[k],q[k]))
        s.tg=(Z.astype(np.float32),x0,n0);s.src=src
        # ground below: lines along the lower way between the heights just outside the two sides
        raw=H('Terraen',bx);a,b=s.v;m=.35/abs(s.cr) if s.tun else 0.
        def out(x,v,sg):
            p=s.pt(x,v);o=[np.asarray(raw.at(*(p+s.dl*sg*k/abs(s.cr)).T),float) for k in((.9,1.3,1.8,2.4) if s.tun else (1.3,1.8,2.4,4.,5.))];return np.sort(o,0)[1]
        xs=np.arange(a,b+.5,.5);f=[out(xs,0.,-1),out(xs,1.,1)]
        from scipy.ndimage import median_filter;f=[median_filter(q,9 if len(q)>18 else 3,mode='nearest') for q in f] # no single point that still saw the deck
        if s.tun: f=[np.full(len(q),np.median(q[np.abs(xs-(a+b)/2)<(b-a)*.28])) for q in f] # level from wall to wall
        if s.lift: q=(xs>=s.lift[0])&(xs<=s.lift[1]);f=[np.where(q,np.maximum(g_,s.lift[2]),g_) for g_ in f] # a path on planks along the bank
        s.fl=(xs,f[0],f[1])
        I=np.arange(x0-common.GX,x1-common.GX+1);J=np.arange(n0-common.GN,n1-common.GN+1);gx,gn=np.meshgrid(I+common.GX,J+common.GN);x,t=s.loc(gx,gn);tb=s.tb(x);P=shapely.points(gx,gn);dd=shapely.distance(s.D0,P)
        V=(x>a-.01)&(x<b+.01)&(t>=-1.0/abs(s.cr))&(t<=tb+1.0/abs(s.cr))&(dd<1.1)&((t<0)|(t>tb)|(dd<=.01));v=np.clip(t/tb,0,1);xc=np.clip(x,a+m,b-m);fl=np.interp(xc,xs,f[0])*(1-v)+np.interp(xc,xs,f[1])*v
        near=(dd<(13 if s.tun else 7))&~V;one=np.zeros(gx.shape);cn=np.zeros(gx.shape);B=s.D0.buffer(.35);inD=dd<=0
        for ox in(-.6,0,.6):
            for on in(-.6,0,.6):
                q=shapely.contains_xy(B,(gx+ox).ravel(),(gn+on).ravel()).reshape(gx.shape);k=near&(q==inD);one[k]+=np.asarray(raw.at((gx+ox)[k],(gn+on)[k]),float);cn[k]+=1
        k=near&(cn>0);new=np.full(gx.shape,np.nan);new[k]=one[k]/cn[k];new[V]=fl[V]
        if not s.tun: # in front of the open space: pier heads and the deck edge stick out a little and are not ground
            q=k&~inD&(x>a)&(x<b)&(dd<3.5);new[q]=np.minimum(new[q],fl[q]+.15)
        q=inD&~V
        if s.tun: new[q]=s.z(gx,gn)[q] # the ground beside the open space belongs to the top
        xa=np.arange(-1,s.L+1.1,.5);fa=[out(xa,0.,-1),out(xa,1.,1)];fa=[np.where((xa>s.v[0])&(xa<s.v[1]),np.minimum(median_filter(q,7,mode='nearest'),np.interp(xa,xs,g_)+.25),q) for q,g_ in zip(fa,f)];e=1.3/abs(s.cr) # but right at the face the ground outside goes on
        for m,g_ in((q&(t<e)&(x>.5)&(x<s.L-.5),fa[0]),(q&(tb-t<e)&(x>.5)&(x<s.L-.5),fa[1])): new[m]=np.interp(x[m],xa,g_)
        if s.tun: # no bank across the roadway in front of a portal
            P_=[];w0=(b-a)/2
            for c in s.lowU:
                l=LineString(c);l=l.intersection(s.D0.buffer(13)).difference(s.D0.buffer(.8))
                for q in getattr(l,'geoms',[l]):
                    if q.length>1: P_+=[q.interpolate(d).coords[0] for d in np.arange(0,q.length+.1,.5)]
            if P_:
                from scipy.spatial import cKDTree
                P_=np.array(P_)[:,:2];zc=np.median([np.asarray(raw.at(*(P_+o).T),float) for o in((0,0),(.5,0),(-.5,0),(0,.5),(0,-.5))],0);d,i_=cKDTree(P_).query(np.c_[gx.ravel(),gn.ravel()]);d=d.reshape(gx.shape);h=(zc[i_]).reshape(gx.shape);m=(d<w0+.45)&~inD&~np.isnan(new);new[m]=np.minimum(new[m],h[m]+.06)
        s.pat=(int(I[0]),int(J[0]),new.astype(np.float32))
def terrain():
    key=(os.path.getmtime(__file__),os.path.getmtime(raw('big/osm0.json')))
    if os.path.exists(CACHE):
        k,o=pickle.load(open(CACHE,'rb'))
        if k==key: [s.__dict__.update(d) for s,d in zip(SITES,o)]
        else: k=None
    else: k=None
    if k is None: _frames(load_osm());_tops();pickle.dump((key,[{q:s.__dict__[q] for q in('dl','cr','t0','t1','v','low','tg','pat','fl','src','lowU')} for s in SITES]),open(CACHE,'wb'))
    for s in SITES:
        i,j,n=s.pat;h=common._H[j:j+n.shape[0],i:i+n.shape[1]];m=~np.isnan(n[:h.shape[0],:h.shape[1]]);h[m]=n[:h.shape[0],:h.shape[1]][m]
def split(osm):
    """ways below a bridge become three pieces; the middle one carries _lo (number of the bridge + 1). Rails on top get _hi"""
    low={i:[] for s in SITES for i in s.low};[low[i].append(s) for s in SITES for i in s.low];o=[]
    for e in osm:
        t=e['t'];rl=t.get('railway')=='rail';ss=low.get(e['id'],[])
        if not ss and not(rl and 'g' in e and len(e['g'])>1 and U_.intersects(LineString(e['g']))): o.append(e);continue
        P=[(LineString(e['g']),{k:v for k,v in t.items() if k not in(('tunnel','layer','covered')+(() if any(e['id'] in s.under_ for s in ss) else ('bridge',)) if ss else ())})]
        for s in SITES:
            lo=s in ss
            if not lo and not rl: continue
            Q=[];bw=e['id'] in s.under_;D=s.D0.buffer(.3 if bw else 3) if lo else s.D0
            for l,u in P:
                a,b=l.intersection(D),l.difference(D)
                if a.is_empty or '_lo' in u: Q.append((l,u));continue
                f=lambda g:[q for q in getattr(g,'geoms',[g]) if q.geom_type=='LineString' and q.length>.05];Q+=[(q,{**({k:v for k,v in u.items() if k!='bridge'} if bw else u),('_lo' if lo else '_hi'):s.k+1}) for q in f(shapely.line_merge(a) if a.geom_type!='LineString' else a)]+[(q,u) for q in f(b)]
            P=Q
        N={tuple(np.round(c,3)):n for c,n in zip(e['g'],e['nd'])} if 'nd' in e else {}
        for l,u in P: c=np.array(l.coords);o.append({**e,'t':u,'g':c,'nd':[N.get(tuple(np.round(q,3)),('br',*np.round(q,2))) for q in c]})
    return o
# ---------- surfaces ----------
class Low:
    """keeps what belongs to a lower way apart: hook in the loop of Ground.build"""
    def __init__(s,L): s.L=L;s.s=None;s.out=[]
    def lists(s): return [(k,v) for k,v in s.L.items() if k not in('rail','mat')]+[('m:'+k,v) for k,v in s.L['mat'].items()]
    def __call__(s,e=None):
        if s.s is not None:
            D=s.s.D0
            for k,v in s.lists():
                for i in range(s.n.get(k,0),len(v)):
                    a=v[i].intersection(D)
                    if not a.is_empty: s.out.append((s.s.k,k,a));v[i]=v[i].difference(D)
        q=e and e['t'].get('_lo');s.s=SITES[q-1] if q else None
        if q: s.n={k:len(v) for k,v in s.lists()}
ORD=['road','m','service','cycle','walk','ballast']
def finish(g,low):
    """g.low: surfaces below [material, lift, polygon, site]; each spot once"""
    g.low=[];T_={};g.lowroad=[]
    LM={'road':('asphalt',0),'service':('asphalt2',.1),'cycle':('cycle',.1),'walk':('slab',.1),'ballast':('ballast',.1),'parking':('asphalt2',.1)}
    for s in SITES:
        x=np.array([s.v[0],s.v[1]]);V=Polygon([*s.pt(x,0.),*s.pt(x,1.)[::-1]]).buffer(0).intersection(EXT_());done=Polygon();R=[p for k,m,p in low.out if k==s.k and m=='road']
        if V.is_empty: continue
        by={}
        for k,m,p in low.out:
            if k!=s.k: continue
            a=LM.get(m) or ({'asphalt':'asphalt2'}.get(m[2:].replace('_road',''),m[2:].replace('_road','')),0 if m.endswith('_road') else .1);by.setdefault(a,[]).append(p)
        for a in sorted(by,key=lambda a:(a[1],a[0]!='asphalt')):
            q=unary_union(by[a]).intersection(V).difference(done)
            if s.tun and a[0]!='ballast': # the floor of an underpass is paved from wall to wall
                if a==min(by,key=lambda a:(a[1],a[0]!='asphalt')) and len(by)==1: q=V
            if not q.is_empty: g.low.append([a[0],a[1],q,s.k]);done=done.union(q)
        q=V.difference(unary_union([done,g.water]))
        if q.area>.1: g.low.append(['slab' if s.tun else 'gravel',.1 if s.tun else 0.,q,s.k])
        if R: g.lowroad.append((unary_union(R).intersection(V),s.k))
EXT_=lambda:AREA
def landing(s):
    """the strip right outside both ends of a deck. It belongs to the deck, so that no corner of the roadway is taken down to the street below"""
    if not hasattr(s,'la'):
        ea,eb=s.A[1]-s.A[0],s.B[1]-s.B[0];ea,eb=ea/np.linalg.norm(ea)*s.lw,eb/np.linalg.norm(eb)*s.lw
        s.la=unary_union([Polygon([s.A[0],s.B[0],s.B[0]-eb,s.A[0]-ea]).buffer(0),Polygon([s.A[1],s.B[1],s.B[1]+eb,s.A[1]+ea]).buffer(0)]).difference(unary_union([q.D0 for q in SITES if q is not s]))
    return s.la
LANDW=3.
def topz(s,x,n):
    """top of the deck; on the landing it runs into the ground"""
    z=s.z(x,n);d=shapely.distance(s.D0,shapely.points(x,n));m=d>1e-3
    if np.any(m): # aims at the ground at the far edge of the landing: close to the deck the 1 m grid still holds the drop at the river or the street
        w=np.clip(1-d[m]/s.lw,0,1);w=w*w*(3-2*w);z=np.array(z,float);u=s.loc(x[m],n[m])[0];k=np.where(u<s.L/2,-1,1)*np.maximum(s.lw+.3-d[m],0);z[m]=z[m]*w+gz(x[m]+s.ea[0]*k,n[m]+s.ea[1]*k)*(1-w)
    return z
def decks(): return [{'p':unary_union([s.D,landing(s)]).intersection(AREA),'st':s.k,'d':s.ea,'s0':0,'s1':s.L} for s in SITES if s.D.intersects(AREA)]
def fill(): return [(s.top,s.D) for s in SITES if s.top and s.D.intersects(AREA)]
def closed(road,low):
    """closing small gaps in the road surface must not pave the bridge that crosses it"""
    a=[SITES[k].D0 for k,m,p in low.out if m=='road' and SITES[k].top in('wood','asphalt2','ballast')];return road.difference(unary_union(a)) if a else road
def slope(x,n,e=.8):
    """slope of the top for the light"""
    a=np.zeros(len(x));b=np.zeros(len(x))
    for s in SITES:
        q=s.D0.bounds
        if q[0]>x.max() or q[2]<x.min() or q[1]>n.max() or q[3]<n.min(): continue
        m=shapely.contains_xy(s.D0.buffer(.05),x,n)
        if m.any(): X,N=x[m],n[m];a[m]=(s.z(X-e,N)-s.z(X+e,N))/(2*e);b[m]=(s.z(X,N-e)-s.z(X,N+e))/(2*e)
    return a,b
def nodes(X,N,Z):
    """2 m height grid of the page: points just outside a side carry on the top, so that nobody dips at the edge; the ground there is in the lower level"""
    for s in SITES:
        x,t=s.loc(X,N);c=abs(s.cr);q=(x>=-.5)&(x<=s.L+.5)&(((t<0)&(t>-2.9/c))|((t>s.tb(x))&(t<s.tb(x)+2.9/c)));Z[q]=s.z(X[q],N[q])
# ---------- geometry ----------
def rod(m,mat,p,q,w,col,h=None):
    p,q=np.array(p,float),np.array(q,float);d=q-p;L=np.linalg.norm(d)
    if L<1e-3: return
    d/=L;u=np.cross(d,(0,0,1.));l=np.linalg.norm(u);u=u/l if l>.05 else np.array([1.,0,0]);v=np.cross(u,d);u=u*w/2;v=v*(h or w)/2;c=[-u-v,u-v,u+v,-u+v]
    for i in range(4): a,b=c[i],c[(i+1)%4];m.quad(mat,p+b,p+a,q+a,q+b,col)
def _key(p): return int((p[0]-X0)//TILE),int((p[1]-N0)//TILE)
def railing(tiles,s,P,Z,out):
    """railing along points P (k,2) with top heights Z; out: unit normal away from the deck for each point"""
    from scipy.interpolate import interp1d
    c=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];L=c[-1]
    if L<1: return
    f=interp1d(c,np.c_[P-out*.14,Z],axis=0);k=s.rail;col=s.rc;st={'pipe':2.,'bars':2.,'wood':1.25,'truss':2.05,'wire':2.}[k];n=max(1,round(L/st));q=f(np.linspace(0,L,n+1));h=1.1;mt='wood' if k=='wood' else 'metal'
    for i in range(n+1):
        m=tiles.get(_key(q[i]))
        if m is None: continue
        a=q[i]
        if k=='wire': # flat plates that lean in over the deck, thick round hand rail on brackets, thin wires
            o=-(f(min(c[-1],.01))*0+np.r_[out[min(i,len(out)-1)],0])[:2];d=(q[min(i+1,n)]-q[max(i-1,0)])[:2];d/=np.linalg.norm(d);O3=np.r_[o,0];rod(m,'metal',a-[0,0,.3],a+O3*.05+[0,0,1.02],.03,col,.11);rod(m,'metal',a+O3*.05+[0,0,1.0],a+O3*.2+[0,0,1.13],.03,col,.05)
        elif k=='wood': d=(q[min(i+1,n)]-q[max(i-1,0)])[:2];d/=np.linalg.norm(d);m.box('wood',a[:2],d,(-d[1],d[0]),.11,.11,a[2]-.25,a[2]+1.12,col)
        else: d=(q[min(i+1,n)]-q[max(i-1,0)])[:2];d/=np.linalg.norm(d);w=.09 if k=='truss' else .05;m.box('metal',a[:2],d,(-d[1],d[0]),w,w,a[2]-(.35 if k=='truss' else 0),a[2]+(1.3 if k=='truss' else h),col)
        if i==n: continue
        b=q[i+1];up=lambda p,z:(p[0],p[1],p[2]+z)
        if k=='wood': rod(m,'wood',up(a,1.12),up(b,1.12),.12,col,.05);[rod(m,'metal',up(a,z),up(b,z),.03,ZNK) for z in(.4,.75)]
        elif k=='wire':
            for z,w,e,cc in((1.17,.085,.2,(176,172,164)),(.94,.04,.05,(178,184,188)),*[(.12+j*.12,.012,.01+.005*j,(150,156,160)) for j in range(7)]): rod(m,'metal',a+O3*e+[0,0,z],b+O3*e+[0,0,z],w,cc)
        elif k=='truss': [rod(m,'metal',up(a,z),up(b,z),.12,col) for z in(-.3,1.3)];rod(m,'metal',up(a,-.3) if i%2 else up(a,1.3),up(b,1.3) if i%2 else up(b,-.3),.06,col);[rod(m,'metal',up(a,z),up(b,z),.03,ZNK) for z in(.35,.7,1.)]
        elif k=='pipe': [rod(m,'metal',up(a,z),up(b,z),w,col) for z,w in((h,.06),(.78,.03),(.45,.03),(.14,.03))]
        else:
            [rod(m,'metal',up(a,z),up(b,z),w,col) for z,w in((h,.06),(.12,.035))];e=(b-a);r=int(np.linalg.norm(e[:2])/.14);d=e[:2]/np.linalg.norm(e[:2])
            for j in range(1,r): p=a+e*j/r;m.box('metal',p[:2],d,(-d[1],d[0]),.018,.018,p[2]+.12,p[2]+h,col)
def wall(tiles,line,mat,col,far=False):
    """thin free wall along points (x, n, top); down into the lower ground"""
    for p,q in zip(line,line[1:]):
        p,q=np.array(p,float),np.array(q,float);L=np.linalg.norm((q-p)[:2]);d=(q-p)[:2]/L;o=np.array([d[1],-d[0]]);n=max(1,int(L/2));c=(p+q)[:2]/2;k=.35*np.sign(float(dtm(*(c-o*1.5)))-float(dtm(*(c+o*1.5))));p[:2]+=o*k;q[:2]+=o*k # a little towards the low side: the 1 m grid smears the bank
        for i in range(n):
            a=p+(q-p)*i/n;b=p+(q-p)*(i+1)/n;m=tiles.get(_key(a))
            if m is None: continue
            lo=lambda c:float(min(dtm(*(c[:2]+o*k)) for k in(-1.2,-.3,.3,1.2)))-.3
            za,zb=min(lo(a),a[2]-.1),min(lo(b),b[2]-.1);r=[a[:2]+o*.15,b[:2]+o*.15,b[:2]-o*.15,a[:2]-o*.15]
            m.quad(mat,(*r[0],za),(*r[1],zb),(*r[1],b[2]+.12),(*r[0],a[2]+.12),col);m.quad(mat,(*r[2],zb),(*r[3],za),(*r[3],a[2]+.12),(*r[2],b[2]+.12),col);m.quad('concrete',(*r[0],a[2]+.12),(*r[1],b[2]+.12),(*r[2],b[2]+.12),(*r[3],a[2]+.12),col)
def sheet(tiles,mat,G,col,flip=False):
    """grid of points G (a,b,3) with colours (a,b,3): one quad per cell, facing by the order of the points"""
    a,b=G.shape[:2]
    for i in range(a-1):
        for j in range(b-1):
            q=[G[i,j],G[i+1,j],G[i+1,j+1],G[i,j+1]];c=[col[i,j],col[i+1,j],col[i+1,j+1],col[i,j+1]]
            if flip: q=q[::-1];c=c[::-1]
            m=tiles.get(_key((q[0]+q[2])[:2]/2))
            if m is None: continue
            q=np.array(q);e=np.linalg.norm(q[1]-q[0]);f=np.linalg.norm(q[3]-q[0])
            if e*f>1e-4: m.add(mat,q,[(0,1,2),(0,2,3)],[(0,0),(e,0),(e,f),(0,f)],np.array(c))
def steps(a,b,d): return np.linspace(a,b,max(2,int(math.ceil((b-a)/d))+1))
def geometry(g,tiles,far=False):
    for s in SITES:
        if s.D.intersects(AREA): _geo(g,tiles,s,far)
def _geo(g,tiles,s,far):
    a,b=s.v;C=np.array(s.col,float);I=np.array(s.inside,float);curved=s.arch or s.rise or s.haunch;tm=float(s.tb((a+b)/2));E=-1 if s.cr<0 else 1  # E: turn of (A, lower way)
    xs=steps(a,b,(1.5 if far else .45) if curved else 4);xs=np.unique(np.r_[xs,[p+j*w/2 for p,_,w,*_ in s.piers for j in(-1,1)]]) if s.haunch else xs
    vs=steps(0,1,(8 if far else 3)/tm)
    if s.cant and not far: c=s.cant/tm;vs=np.unique(np.round(np.r_[0,c-1e-3,c,vs[(vs>c)&(vs<1-c)],1-c,1-c+1e-3,1],6))
    X,V=np.meshgrid(xs,vs,indexing='ij');P=s.pt(X,V);u=s.under(X,V);dk=s.dark(X,V)[...,None]*.86
    hole=unary_union([Polygon(h) for h in s.holes]) if s.holes else None
    G=np.dstack([P,u])
    sheet(tiles,s.mat if s.tun and s.mat=='brick' else 'concrete',G,I*dk,flip=E>0)
    # the two sides: from the underside (or from the ground beside the opening) to a little above the top
    fx=np.unique(np.r_[steps(0,a,3),xs,steps(b,s.L,3)]);up=.18
    for v,sg in((0.,-1),(1.,1)):
        p=s.pt(fx,v);zt=s.z(p[:,0],p[:,1])+up;q=(fx>=a-1e-6)&(fx<=b+1e-6);ou=gz(*(p+s.dl*sg*.6).T);zb=np.where(q,s.under(fx,v),np.minimum(ou,zt-.4)-.3)
        for i in range(len(fx)-1):
            k=[i,i+1];bt=zb[k].copy()
            m_=(fx[i]+fx[i+1])/2
            if not(a<m_<b): bt=np.minimum(ou[k],zt[k]-.4)-.3
            else: bt=s.under(fx[k],v)
            r=np.array([[*p[i],bt[0]],[*p[i+1],bt[1]],[*p[i+1],zt[i+1]],[*p[i],zt[i]]]);m=tiles.get(_key(p[k].mean(0)))
            if m is None: continue
            r=r if sg*E<0 else r[[1,0,3,2]];m.quad(s.mat,*r,C if not s.col2 or m_<s.col2[0] else np.array(s.col2[1],float));ins=-s.dl*sg*.3;t=[r[3],r[2],r[2]+[*ins,0],r[3]+[*ins,0]];m.quad('concrete',*t,C*1.02)
            if s.ring and a<m_<b: # ring of light stones round the arch
                o=s.dl*sg*.06;w=.5;z=lambda c:np.array([*(c[:2]+o),c[2]]);lo0,lo1=r[0],r[1];m.quad('concrete',z(lo0),z(lo1),z(lo1)+[0,0,w],z(lo0)+[0,0,w],(196,192,182))
            if s.rail and i==0: pass
        if s.rail and not far:
            n=np.array([s.ea[1],-s.ea[0]]);n=n*np.sign(n@s.dl)*sg;
            for l in rails_of(s,v): l=steps(*l,2);p=s.pt(l,v);railing(tiles,s,p,s.z(p[:,0],p[:,1])+up,np.broadcast_to(n,p.shape))
    for h in s.holes: # light gap between two decks
        h=np.array(Polygon(h).exterior.coords);h=h if Polygon(h).exterior.is_ccw else h[::-1]
        for p,q in zip(h,h[1:]):
            m=tiles.get(_key(p))
            if m is None: continue
            zp,zq=s.z(*p),s.z(*q);m.quad('concrete',(*q,zq-s.th),(*p,zp-s.th),(*p,zp+up),(*q,zq+up),C)
            if s.rail and not far and math.dist(p,q)>6: d=(q-p)/math.dist(p,q);l=steps(0,math.dist(p,q),2);w=p+l[:,None]*d;railing(tiles,s,w,s.z(w[:,0],w[:,1])+.12,np.broadcast_to(np.array([-d[1],d[0]]),w.shape))
    # walls at both ends of the open space
    vv=steps(0,1,(8 if far else 2.5)/tm)
    for x,fl in((a,0),(b,1)):
        X=np.full_like(vv,x);p=s.pt(X,vv);z1=s.under(X,vv);z0=np.minimum(s.low_z(X,vv)-.4,z1);o=np.stack([np.c_[p,z0],np.c_[p,z1]]);sheet(tiles,s.mat if s.mat=='brick' else 'concrete',o,np.broadcast_to((I*s.dark(X,vv)[:,None]*.95)[None],o.shape),flip=(E>0)==(fl==0))
    for x,kind,t,*n in s.piers:
        if kind=='col':
            for v in np.linspace(.09,.91,n[0]):
                p=s.pt(np.array(x),v);m=tiles.get(_key(p))
                if m is None: continue
                z0,z1=float(s.low_z(x,v))-.8,float(s.under(np.array(x),v));
                if z1-z0<1: continue
                r=6 if far else 12;an=np.arange(r)*2*np.pi/r;q=p+np.c_[np.cos(an),np.sin(an)]*t/2;c=C*float(s.dark(x,v))
                for i in range(r): A_,B_=q[i],q[(i+1)%r];m.quad('concrete',(*A_,z0),(*B_,z0),(*B_,z1),(*A_,z1),c)
            if n[0]>2 and not s.haunch and not s.cant==0: # cross beam on the columns
                p,q=s.pt(np.array(x),.06),s.pt(np.array(x),.94);zp,zq=float(s.under(np.array(x),.3)),float(s.under(np.array(x),.7));m=tiles.get(_key((p+q)/2))
                if m is not None: rod(m,'concrete',(*p,zp-.2),(*q,zq-.2),t*1.1,C*.7,.5)
        else:
            e=[0.,1.] if kind=='cut' else [.01,.99];W=steps(*e,(8 if far else 3)/tm);p=s.pt(np.full_like(W,x),W);z0=s.low_z(x,W)-1;cc=(C*s.dark(x,W)[:,None])[None]
            for sg in(-1,1):
                X=np.full_like(W,x+sg*t/2/abs(s.cr));q=s.pt(X,W);z1=s.under(X,W);o=np.stack([np.c_[q,np.minimum(z0,z1-.1)],np.c_[q,z1]]);sheet(tiles,'concrete',o,np.broadcast_to(cc,o.shape),flip=(E>0)==(sg>0))
            for v,sg in((W[0],-1),(W[-1],1)): # faces, pointed where the pier stands in running water
                X=np.array([x-t/2/abs(s.cr),x+t/2/abs(s.cr)]);q=s.pt(X,np.full(2,v));m=tiles.get(_key(q[0]));L=[q[0],q[1]]
                if m is None: continue
                if kind=='cut': L=[q[0],q.mean(0)+s.dl*sg*.7,q[1]]
                if sg*E>0: L=L[::-1]
                zb=float(s.low_z(x,v))-1;zt=float(s.under(np.array(x),v))
                for i,j in zip(L,L[1:]): m.quad('concrete',(*i,zb),(*j,zb),(*j,zt),(*i,zt),C)
                if kind=='cut': m.add('concrete',[(*i,zt) for i in L],[(0,1,2)],[(0,0),(1,0),(1,1)],C)
    if s.rib: # flat arch below the deck with posts
        n=10 if far else 20;x=np.linspace(a,b,n+1);r=2*np.abs(x-(a+b)/2)/(b-a)
        for v in(.06,.94):
            p=s.pt(x,np.full(n+1,v));z=s.top_(x,np.full(n+1,v))-s.th-.15-s.rib*r*r;q=np.c_[p,z]
            for i in range(n):
                m=tiles.get(_key(q[i]))
                if m is None: continue
                rod(m,'concrete',q[i],q[i+1],.45,C,.35)
                if i%3==0 and r[i]>.4: rod(m,'concrete',q[i],(*q[i,:2],q[i,2]+s.rib*r[i]**2),.2,C)
    for w in s.wings: wall(tiles,w,s.mat if s.mat!='brick' else 'concrete',C)
    if s.tun and not far: # lamps under the ceiling: E
        n=max(1,int(tm/6));c=(a+b)/2
        for i in range(n): v=(i+.5)/n;p=s.pt(np.array(c),v);z=float(s.under(np.array(c),v));m=tiles.get(_key(p));m is not None and m.box('frame',p,s.dl,(-s.dl[1],s.dl[0]),1.2,.16,z-.1,z+.02,(255,252,240),True)
def ground(g,tiles,far=False):
    """surfaces of the lower level"""
    for mat,lift,poly,k in g.low:
        s=SITES[k]
        for (i,j),c in _cells(poly,TILE):
            if (i,j) not in tiles: continue
            for _,cc in _cells(c,8 if far else 3):
                for q in polys(cc):
                    if q.area<2e-3: continue
                    v,f=tri(q);x,t=s.loc(v[:,0],v[:,1]);d=s.dark(x,np.clip(t/s.tb(x),0,1))[:,None];tiles[i,j].add(mat if mat in KNOWN else 'setts',np.c_[v,gz(v[:,0],v[:,1])+lift],f,v,np.full((len(v),3),255.)*d*({'wood':(.69,.6,.49)}.get(mat,(1,1,1))),(0,0,1))
    if far: return
    for w in g.ways: # centre line of the lower street
        k=w['t'].get('_lo')
        if not k or w['h'] not in('secondary','tertiary','residential','unclassified') or w['w']<5 or w['t'].get('oneway')=='yes': continue
        l=w['l']
        for d in np.arange(1,l.length-3,7.5):
            p,q=(np.array(l.interpolate(e).coords[0]) for e in(d,d+3));u=(q-p)/3;n=np.array([-u[1],u[0]])*.06;m=tiles.get(_key(p))
            if m is not None: r=[p-n,q-n,q+n,p+n];m.quad('paint',*[(*c,float(gz(*c))+.02) for c in r],(238,238,232))
KNOWN={'asphalt','asphalt2','cycle','slab','setts','cobble','concrete','gravel','ballast','grass','soil','wood','rubber','litter'}
def _cells(p,s):
    from surfaces import cells
    return cells(p,s)
# ---------- riding: the lower level for the page ----------
def rails_of(s,v):
    """pieces of railing on one side: open where steps or a lawn meet the deck"""
    g=s.gaps and s.gaps[1 if v>.5 else 0];return [(0,g[0]),(g[1],s.L)] if g else [(0,s.L)]
def rails_solid():
    """railings on top"""
    o=[]
    for s in SITES:
        if s.D.intersects(AREA) and (s.rail or s.tun): o+=[LineString(s.pt(np.array(x),np.full(2,v))).buffer(.22) for v in(0.,1.) for x in rails_of(s,v)]+[Polygon(h).buffer(.1) for h in s.holes]
    return o
def wings_solid(): return [LineString([p[:2] for p in w]).buffer(.3) for s in SITES for w in s.wings if s.D.intersects(AREA)]
CLS={'asphalt':1,'asphalt2':2,'cycle':3,'slab':4,'setts':5,'cobble':6,'gravel':7,'ballast':10,'concrete':4,'wood':4,'rubber':7}
def patches(g,cm):
    """for every bridge with ground below: (i0, j0, height cm, class, inside) on the half metre grid of the class map (row 0 = south)"""
    cm=np.asarray(cm)[::-1];O=[]
    for s in SITES:
        if not s.D.intersects(AREA) or not s.low: continue # nobody can get below
        a,b,c,d=s.D0.buffer(7).bounds;i0,j0=max(0,int((a-X0)*2)),max(0,int((b-N0)*2));i1,j1=min(cm.shape[1],int((c-X0)*2)+1),min(cm.shape[0],int((d-N0)*2)+1)
        if i1<=i0 or j1<=j0: continue
        X,N=np.meshgrid(X0+(np.arange(i0,i1)+.5)/2,N0+(np.arange(j0,j1)+.5)/2);C=cm[j0:j1,i0:i1].copy();x,t=s.loc(X,N);tb=s.tb(x);k=abs(s.cr);ins=shapely.contains_xy(s.D0,X,N)
        near=(~ins)&(x>-3)&(x<s.L+3)&(t>-5.6/k)&(t<tb+5.6/k);Z=gz(X,N);deep=s.z(X,N)-Z>1.;use=ins&deep|near  # 5.6 m: as far as the 2 m height grid feels the top
        rl=near&((t>-1./k)&(t<=0)|(t<tb+1./k)&(t>=tb))&((C&15)==12)&(x>s.v[0])&(x<s.v[1]);C[rl]=4
        V=ins&(x>=s.v[0])&(x<=s.v[1]);C[ins]=12;C[V]=7;w=shapely.contains_xy(g.water,X,N);C[V&w]=8
        for mat,lift,p,q in g.low[::-1]:
            if q==s.k: m=V&shapely.contains_xy(p,X,N);C[m]=CLS.get(mat,5)+(0 if lift<.03 else 64 if lift<.085 else 128);h=m;
        v=np.clip(t/tb,0,1);room=np.where(V,s.under(np.clip(x,*s.v),v)-Z,9);C[V&(room<1.85)&(C!=8)]=12;C[V&((x-s.v[0])*k<.3)]=12;C[V&((s.v[1]-x)*k<.3)]=12
        for p,kind,th,*n in s.piers:
            if kind=='col':
                for q in np.linspace(.09,.91,n[0]): e=s.pt(np.array(p),q);C[np.hypot(X-e[0],N-e[1])<th/2+.15]=12
            else: C[V&(np.abs(x-p)*k<th/2+.1)]=12
        wl=near&((t>-.45/k)&(t<=0)|(t<tb+.45/k)&(t>=tb))&((x<s.v[0])|(x>s.v[1]))&deep&(x>0)&(x<s.L);C[wl]=12 # the face beside the opening
        O.append((i0,j0,np.where(use,np.round(Z*100),-32768).astype(np.int16),C.astype(np.uint8),ins,s.k))
    return O
def write(g,cm,path,more=()):
    b=[];h=[]
    for i,j,Z,C,I,k in [*patches(g,cm),*more]: h.append([i,j,Z.shape[1],Z.shape[0],k if isinstance(k,str) else SITES[k].name]);b+=[np.diff(Z,axis=1,prepend=0).astype(np.int16).tobytes(),C.tobytes(),I.astype(np.uint8).tobytes()]
    j=json.dumps(h,ensure_ascii=False).encode();j+=b' '*(-len(j)%4);open(path,'wb').write(gzip.compress(np.array([len(j)],np.int32).tobytes()+j+b''.join(b),8,mtime=0))
def clear(K,g,cm):
    """distance map for the lower ways: the map of the ground with the lower level pasted in"""
    import copy
    from scipy.ndimage import distance_transform_edt
    K2=copy.copy(K);K2.d=K.d.copy();c=np.asarray(cm);H_=c.shape[0]
    for i,j,Z,C,I,k in patches(g,cm):
        h,w=Z.shape;m=30;r0,r1,c0,c1=max(0,H_-j-h-m),min(H_,H_-j+m),max(0,i-m),min(c.shape[1],i+w+m);q=c[r0:r1,c0:c1].copy();u=(Z>-32768)[::-1];a=q[H_-j-h-r0:H_-j-r0,i-c0:i-c0+w];a[u]=C[::-1][u]
        e=distance_transform_edt(~np.isin(q&15,(8,9,12)))/2;K2.d[H_-j-h:H_-j,i:i+w]=e[H_-j-h-r0:H_-j-r0,i-c0:i-c0+w]
    return K2
