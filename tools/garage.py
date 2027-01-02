"""Underground car park "Odense P": one small file with its shape, baked light, signs, parked cars and the maps used for collision.
Run: .venv/Scripts/python work/kaelder/tools/garage.py   ->  work/kaelder/web/garage/garage.glz
Layout: the official plan (read off by hand in plan.py), put on the map with the stairs, the OSM lines and the laser terrain at the ramps."""
import sys,os,gzip,random
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from plan import *
import shapely
from shapely.affinity import translate
from scipy.ndimage import gaussian_filter,distance_transform_edt
from scipy.signal import fftconvolve
RND=random.Random(7);BASE=os.path.join(HERE,'..')
H1N,H1S,DROP,CEIL,RIB,BEAM=7.2,8.2,3.1,2.85,2.42,2.3
def h1(n): return np.interp(n,[115,230],[H1S,H1N])
def gh(x,n): return float(dtm(np.array([x]),np.array([n]))[0])
# ---------- street classes, to keep entrances off buildings ----------
_w=json.loads(gzip.open(os.path.join(ROOT,'web/data/world.glz')).read());_c=np.frombuffer(gzip.open(os.path.join(ROOT,'web/data/class.glz')).read(),np.uint8);_t={k:i for i,k in enumerate(_w['tiles'])};_e=_w['extent']
def cls(x,n):
    i=int((x-_e[0])*2);j=int((n-_e[2])*2);t=_t.get(f'{i>>8}_{j>>8}');return 9 if t is None else int(_c[t*65536+(255-(j&255))*256+(i&255)])&15
def street_ok(p): # a piece of street without walls, water or fences
    a,b,c,d=p.bounds;return all(cls(x,y) not in(9,12,8) for x in np.arange(a,c+.1,.5) for y in np.arange(b,d+.1,.5) if p.contains(Point(x,y)))
# ---------- plan -> map ----------
def sim(A,B):
    A,B=np.array(A,float),np.array(B,float);a,b,n=A[:,0],-A[:,1],len(A);M=np.r_[np.c_[a,-b,np.ones(n),np.zeros(n)],np.c_[b,a,np.zeros(n),np.ones(n)]];s=np.linalg.lstsq(M,np.r_[B[:,0],B[:,1]],rcond=None)[0]
    return lambda p:np.c_[s[0]*np.atleast_2d(p)[:,0]+s[1]*np.atleast_2d(p)[:,1]+s[2],-s[0]*np.atleast_2d(p)[:,1]+s[1]*np.atleast_2d(p)[:,0]+s[3]]
ST=json.load(open(os.path.join(BASE,'out/stairs_px.json')))
LB={'01':(339,443),'02':(390,420),'04':(415,353),'05':(360,340),'06':(330,337),'07':(314,377),'08':(266,387),'09':(292,439),'10':(245,438),'11':(275,497),'12':(219,500),'13':(229,556)}
LBS={'16':(174,798),'18':(204,860),'20':(217,908)}
fN=sim([LB[k] for k in LB]+[(310,347)]*2+[(222,466)]*2+[(322,278),(408,414)],[ST[k] for k in LB]+[(1075,425)]*2+[(1018.6,323.4)]*2+[(1088,498.5),(1143,394)])
fS=sim([LBS[k] for k in LBS]+[(300,972)]*2+[(224,980),(325,1005)],[ST[k] for k in LBS]+[(1081,-35.5)]*2+[(1023.9,-44.1),(1097,-53)])
N1=(1075.3,425.4);S1=(1081,-35.5)
WEST=[(1073.5,449),(1071.5,436),(1069.5,430.3),(1056.3,424.4),(1048,417.3),(1043.8,408.9),(1039.9,398.1),(1036,385.7),(1028.9,365),(1023.1,346.8),(1019.3,334.4),(1016,325.3),(1010.8,309.6),(1005.4,297.1),(1001.7,282.3),(998.5,261.9),(996.5,245.8),(996.5,230),(997,205),(995.5,196),(988,191.5),(986.5,172),(992,160),(994,140),(993,124),(989.8,112),(986.5,103.3),(978.1,99.7),(965.6,92.8),(962.4,87.4),(965.3,79),(976.7,55.9),(993,26.8),(996.7,17.7),(1006.5,22.9),(1013.4,9.7),(1011.9,1.5),(1003.1,-5.8)]
SOUTH=[(1013.5,-7),(1028.7,-42.1),(1062.2,-25.4),(1070,-38)]
EAST=[(1090,-36),(1084,-26),(1073.9,-24.7),(1042.1,40.2),(1055.8,50.8),(1029.7,91.5),(1024.8,98.3),(1014,114.1),(1009.5,110),(1009.5,118),(1010,140),(1011,160),(1012,180),(1014,205),(1019,228),(1026,240),(1043.5,253.4),(1048,257.8),(1051.2,267.8),(1063.3,307.4),(1072.5,333.9),(1076.8,350.4),(1086,385.8),(1093.6,410.5),(1097,418.1),(1115.3,411.5),(1123.3,431.5),(1126.7,429.3),(1125.4,426),(1141.9,420.9),(1142,416),(1139,404),(1135,390),(1131.5,376.1),(1113.7,381.6),(1104.1,351),(1131.3,343.5),(1140.9,374.1),(1146.8,390.7),(1147.6,399.6),(1150,399.5),(1186,388.5),(1194.2,412.3),(1181.3,421.7),(1172.8,427.4),(1128,443.1),(1107.4,448.7),(1104.6,444.5),(1083.5,446),(1083,449)]
L1=Polygon(WEST+SOUTH+EAST).buffer(0).union(Point(N1).buffer(9.6)).union(Point(S1).buffer(9.2))
L2E=Polygon([(1094.9,455),(1147.7,439.1),(1170,432.1),(1195.8,411.6),(1183.6,373.5),(1132.4,389.5),(1101,399.1),(1104.1,410.6),(1083.4,417.8)])
L2S=Polygon([(998.7,113.1),(960.5,92.4),(958.1,86.3),(959.4,79.9),(1002,7.2),(1010.9,-3.6),(1006.6,-4.7),(1011.6,-19.6),(1017,-36),(1026.5,-43),(1062.2,-25.4),(1068.3,-11.8)])
L2E0,L2S0=L2E,L2S
ROAD1=[LineString([N1,(1058,415.5),(1050.5,406),(1047,396),(1043.5,383),(1036.5,362.5),(1030.7,344.5),(1023.6,322.8),(1018.3,306.7),(1013,294),(1009.6,280.5),(1006.5,261),(1004.5,245.8),(1004.5,230),(1005,205),(1005.3,180),(1003.5,160),(1001.3,140),(1000.5,122),(1002.3,105.5),(1067.5,-26.3),S1]),
    LineString([N1,(1088,429),(1100,434),(1112,436.5),(1141,427.5),(1150,419),(1144,404),(1141,395),(1137,380),(1128,362)]),LineString([(1150,419),(1172,411),(1180,408)])]
ROAD2=[LineString([(1092,443.5),(1146,427),(1166,420),(1181,410),(1182,398)]),LineString([(994,104),(1060,-14),(1050,-24)]),LineString([(1016,-18),(1020,-32),(1028,-38)])]
BAND=unary_union([LineString(WEST[1:20]).buffer(4.6,single_sided=True) if False else LineString(WEST[1:20]).buffer(4.6),Polygon([(985,192),(997,196),(1001.5,190),(1001.5,172),(998,160),(991,160),(985,172)]),Polygon([(991,160),(1012,163),(1011,142),(993,146)]),LineString([(1008,146),(1007.3,118),(1008.5,109.5),(1073.9,-24.7)]).buffer(4.4)]).intersection(L1)
CROSS=Polygon([(1031,57),(1037,60),(1044,44),(1038,41)]) # the cars' way to the strip by Torvegade
# ---------- ramps ----------
class Ramp:
    """line from the top (street or upper floor) to the bottom; prof: (distance, height); op: length of the open part"""
    def __init__(s,nm,pts,w,prof,op,top=0,walk=False): s.nm=nm;s.l=LineString(pts);s.w=w;s.p=prof;s.op=op;s.top=top;s.walk=walk;s.L=s.l.length
    def y(s,d): return np.interp(d,[a for a,_ in s.p],[b for _,b in s.p])
    def part(s,a,b,ex=0):
        from shapely.ops import substring
        return substring(s.l,max(0,a),min(s.L,b)).buffer(s.w/2+ex,cap_style='flat',join_style='mitre')
    def apron(s,ln=5.5,ex=0):
        a=np.array(s.l.coords[0]);b=np.array(s.l.coords[1]);u=(a-b)/np.hypot(*(a-b));return LineString([a,a+u*ln]).buffer(s.w/2+ex,cap_style='flat')
def street_ramp(nm,pts,w,op,h0,hp,hb,bot):
    r=Ramp(nm,pts,w,[],op);r.p=[(0,h0),(op,hp),(bot,hb),(max(r.L,bot+.1),hb)];return r
gN=gh(1087.4,507.5)+.03
R=[street_ramp('NORD',[(1087.4,507.5),(1086.9,499),(1077.5,442)],9.2,9,gN,8.0,7.2,58),
   street_ramp('VEST',[(945.5,344.3),(970.5,338.3),(1019,329)],5.6,25.5,gh(945.5,344.3)+.1,9.95,7.2,68),
   street_ramp('ØST',[(1177,384.8),(1151.3,393.6),(1142,397)],5.6,27,gh(1177,384.8)+.1,7.15,7.2,31),
   street_ramp('SYD UD',[(1106.5,-69.6),(1093.6,-55.9),(1083.4,-42.2)],4.2,18.6,gh(1106.5,-69.6)+.1,9.05,8.2,31),
   street_ramp('SYD IND',[(1114.6,-60.4),(1102,-48.8),(1088.2,-36.8)],4.0,16.8,gh(1114.6,-60.4)+.1,9.0,8.2,30),
   street_ramp('SYDVEST',[(1023.9,-46.8),(1009.2,-6.3)],4.4,1.6,gh(1023.9,-46.8)+.1,13.1,8.2,42.5)]
u=np.array([33.5,16.7])/np.hypot(33.5,16.7);v=np.array([-u[1],u[0]]);A=np.array([1028.7,-42.1])+v*3.3
RI=[Ramp('S-2',[A+u*34.5,A+u*4.5],5.6,[(0,H1S),(30,H1S-DROP)],99,1)]
u=np.array([36,-11])/np.hypot(36,11);v=np.array([-u[1],u[0]]);A=np.array([1150,399.5])+v*3.3
RI+=[Ramp('E-2',[A+u*3.2,A+u*30.2],5.6,[(0,H1N),(27,H1N-DROP)],99,1)]
TOPS=unary_union([r.apron(5.5,1).buffer(.3,join_style='mitre') for r in RI]);L2E=L2E.difference(TOPS);L2S=L2S.difference(TOPS)
SWCUT=Polygon([(998,-5.9),(998,-52),(1028,-52),(1028,-42.6),(1013.8,-7)])
ramps_cov=unary_union([r.part(0,r.L,.25) for r in R]);hole1=unary_union([r.part(0,r.L) for r in RI])
M1=L1.difference(SWCUT)
M1=M1.difference(R[5].part(0,R[5].L-.5,.25))
# ---------- walk-down stairs in the open: along the west wall, where the street above is free ----------
STEPS=[]
def flight(nm,near,band=14):
    best=None
    for k in range(len(WEST)-1):
        a,b=np.array(WEST[k]),np.array(WEST[k+1]);ln=np.hypot(*(b-a))
        for sg in(1,-1):
            d=(b-a)/ln*sg;nr=np.array([-(b-a)[1],(b-a)[0]])/ln
            for off in np.arange(1.35,6,.5):
                for t in np.arange(0,ln+.1,.5):
                    top=a+(b-a)/ln*t+nr*off;dist=np.hypot(*(top-near))
                    if dist>band or best and best[0]<=dist+off*.6: continue
                    h0=gh(*top)+.08;dy=h0-float(h1(top[1]));run=dy/.168*.285;e=top+d*(run+.2)
                    f=LineString([top,e]).buffer(1.15,cap_style='flat');ap=LineString([top-d*2.6,top]).buffer(1.1,cap_style='flat');la=LineString([e,e+d*2]).buffer(.85,cap_style='flat')
                    if not L1.buffer(-.15).contains(f.union(la)) or any(r.distance(f)<2.9 for r in ROAD1) or not street_ok(f.union(ap)): continue
                    best=(dist+off*.6,top,e,h0,run)
    if best is None: print('no place for',nm);return
    _,t,e,h0,run=best;r=Ramp(nm,[t,e],1.7,[(0,h0),(run,float(h1(e[1]))),(run+.2,float(h1(e[1])))],min(run*.62,(h0-float(h1(t[1]))-2.2)/ (.168/.285)),0,True);r.dy=h0-float(h1(e[1]));STEPS.append(r);print('stairs',nm,np.round(t,1),np.round(e,1),'rise',round(r.dy,2),'from marker',round(np.hypot(*(t-near)),1))
flight('P-15',np.array([994.5,180.]));flight('P-16',np.array(ST['16']),26);flight('P-18',np.array(ST['18']),22)
# ---------- rows of bays (plan coordinates of the middle line; d double, s single) ----------
RN=[('d',(296,368),(317,372)),('d',(279,382),(322,397)),('d',(270,402),(312,418)),('d',(262,421),(305,436)),('d',(254,441),(298,457)),('d',(246,462),(291,478)),('d',(238,483),(283,499)),('d',(229,504),(276,521)),('d',(222,524),(267,541)),('d',(216,544),(256,559)),('s',(214,567),(235,575)),('s',(212,588),(224,591)),
    ('s',(376,341),(401,350)),('s',(373,360),(392,367)),('s',(339,350),(360,357)),('s',(341,365),(356,372)),('d',(412,366),(402,392)),('d',(435,373),(422,410)),('s',(452,385),(441,418)),('s',(356,416),(380,425)),('d',(349,433),(377,443)),('s',(341,449),(369,459))]
RS=[('s',(160,785),(192,774)),('d',(160,803),(207,787)),('d',(167,823),(215,805)),('d',(176,843),(224,825)),('d',(184,864),(233,846)),('d',(193,884),(241,866)),('d',(212,901),(250,887)),('d',(212,933),(258,915)),('d',(221,953),(268,935)),('s',(222,761),(236,781)),('s',(243,793),(270,846))]
R2E=[('s',(345,327),(402,348)),('d',(328,347),(392,372)),('s',(322,361),(385,386)),('d',(412,366),(402,390)),('d',(432,377),(420,412)),('s',(452,385),(441,420))]
R2S=[('s',(152,781),(203,762)),('d',(154,805),(209,784)),('d',(162,823),(217,802)),('d',(171,843),(226,822)),('d',(180,863),(235,842)),('d',(189,884),(244,863)),('d',(198,903),(252,882)),('d',(209,932),(262,912)),('d',(216,951),(269,931))]
def row(ty,a,L,u,v,ok,bad,old):
    out=[];z=LineString([a,a+u*L]).buffer(9);old=[o for o in old if z.intersects(o[0])]
    for k in range(-2,int(L/2.5)+2):
        q=a+u*(1.25+k*2.5+(k//3)*.5)
        for sg in((0,) if ty=='s' else (1,-1)):
            c=q+v*2.5*sg;p=Polygon([c+u*i*1.25+v*j*2.5 for i,j in((-1,-1),(1,-1),(1,1),(-1,1))])
            if not ok.contains(p.buffer(-.15)) or bad.intersects(p.buffer(-.1)) or any(o[0].intersection(p).area>.4 for o in old): continue
            sgd=sg or (1 if LineString([c,c+v*9]).intersection(ok).length>=LineString([c,c-v*9]).intersection(ok).length else -1);out.append((p,c,u,v*sgd,k))
    return out
def bays(rows,f,ok,bad,off=None):
    out=[];T=shapely.prepare;T(ok)
    for ty,a,b in rows:
        a,b=f([a])[0],f([b])[0];L=np.hypot(*(b-a));u=(b-a)/L;v=np.array([-u[1],u[0]]);best=[]
        # the picture is a few pixels coarse: take the place close by where most bays fit
        for dv in(0,.5,-.5,1,-1,1.5,-1.5,2,-2):
            for du in(0,.9,1.8):
                r=row(ty,a+v*dv+u*du,L,u,v,ok,bad,out)
                if len(r)>len(best): best=r
        out+=best
    return out
# ---------- stair and lift houses inside ----------
NAMES={'01':'ODEON','02':'CLAUS BERGS GADE','03':'FLUGTVEJ','04':'HANS MULES GADE','05':'MUSIKKONSERVATORIET','06':'THOMAS B. THRIGES GADE','07':'ODEON VEST','08':'ODEONS KVARTER','09':'HOTEL LOBBY','10':'SKULKENBORG','11':'ODEONS KVARTER','12':'SKULKENBORG','13':'CARL NIELSENS KVARTER','14':'HANS JENSENS STRÆDE','15':'HANS JENSENS STRÆDE','16':'FISKETORVET','17':'TORVEGADE','18':'FISKETORVET','19':'TORVEGADE / OVERGADE','20':'VESTERGADE / RÅDHUSET','21':'ALBANI TORV','22':'SKT. KNUDS KIRKE'}
YEL={'01','04','05','08','09','10','12','14','19','20','21'}
IN={k:fN([p])[0] for k,p in LB.items()};IN['03']=fN([(404,396)])[0];IN['14']=np.array([999.5,209.]);IN.update({k:fS([p])[0] for k,p in {'17':(222,793),'19':(243,843),'20':(217,905),'22':(222,945)}.items()});IN['21']=np.array([1066.,-18.]);IN['19']=IN['19']+[3,0];IN['17']=IN['17']+[3,0]
UP={**ST};UP.update({'03':(1150,390),'17':tuple(IN['17']+[3,0]),'19':(1046,34),'22':(1028,-62)})
WALKED={r.nm[2:] for r in STEPS};CORE={}
road1=unary_union([l.buffer(3.3) for l in ROAD1]+[Point(N1).buffer(8.6),Point(S1).buffer(8.4)]);road2=unary_union([l.buffer(3.2) for l in ROAD2])
free1=unary_union([road1]+[r.part(0,r.L,.5) for r in R+RI+STEPS]+[r.apron(7) for r in RI]+[LineString([r.l.coords[-2],r.l.coords[-1]]).buffer(.1) for r in R]+[Point(r.l.coords[-1]).buffer(2.4) for r in STEPS]+[CROSS])
def end_apron(r,ln):
    a=np.array(r.l.coords[-1]);b=np.array(r.l.coords[-2]);q=(a-b)/np.hypot(*(a-b));return LineString([a,a+q*ln]).buffer(r.w/2,cap_style='flat')
free2=unary_union([road2]+[r.part(0,r.L,.5) for r in RI]+[end_apron(r,7.5) for r in RI])
def turn(r,side=1): # room to turn round at the low end
    a=np.array(r.l.coords[-1]);b=np.array(r.l.coords[-2]);q=(a-b)/np.hypot(*(a-b));n=np.array([-q[1],q[0]])*side;return unary_union([Point(a+q*4.6+n*k).buffer(6.4 if side>0 else 5.2) for k in(1,4,7)]+[LineString([a+q*3+n*8,a-q*12+n*8]).buffer(3.1)])
free2=free2.union(turn(RI[0],-1)).union(turn(RI[1],1));free1=free1.union(RI[1].part(0,RI[1].L,2.2)).union(Point(1144.5,402).buffer(5)).union(Point(1146,411).buffer(4))
def core(k,lev,poly,bad,at,taken):
    best=None;ang0=math.atan2(*(np.array([.95,-.31])[::-1])) if at[1]>225 else math.atan2(.44,.9) if at[1]<130 else 0
    for r in np.arange(0,22,.6):
        for t in np.arange(0,2*math.pi,.5 if r else 9):
            c=at+np.array([math.cos(t),math.sin(t)])*r;sq=rot(box(-1.6,-1.6,1.6,1.6),ang0,c)
            if not poly.buffer(-.05).contains(sq) or bad.intersects(sq) or any(o.distance(sq)<4 for o in taken): continue
            for q in range(4):
                a=ang0+q*math.pi/2;d=np.array([math.cos(a),math.sin(a)]);fr=LineString([c+d*1.6,c+d*4.4]).buffer(1.2,cap_style='flat')
                if poly.contains(fr) and not any(fr.intersects(r.part(0,r.L,.4)) for r in(RI if lev==1 else R+RI)):
                    s=r+.15*LineString([c+d*3,c+d*3.01]).distance(bad)
                    if best is None or s<best[0]: best=(s,c,a,sq,fr)
        if best: break
    return best and best[1:]
def rot(p,a,c): return shapely.affinity.translate(shapely.affinity.rotate(p,a,origin=(0,0),use_radians=True),*c)
CORES=[];T1=[];T2=[]
for k in NAMES:
    if k in WALKED: continue
    for lev in(1,2):
        if lev==2 and k not in('03','04','05','16','17','18','19','20','21','22'): continue
        at=IN[k] if k in IN else np.array(ST[k]);po=M1 if lev==1 else L2E if at[1]>200 else L2S
        b=core(k,lev,po,free1 if lev==1 else free2,np.array(at),T1 if lev==1 else T2)
        if b is None: print('no place for core',k,lev);continue
        (T1 if lev==1 else T2).append(b[2]);CORES.append({'k':k,'lev':lev,'c':b[0],'a':b[1],'sq':b[2],'fr':b[3]})
for k in WALKED: # those stairs go on to level -2 in a closed house there
    if k=='15': continue
    b=core(k,2,L2S,free2,np.array(ST[k])+[6,0],T2)
    if b: T2.append(b[2]);CORES.append({'k':k,'lev':2,'c':b[0],'a':b[1],'sq':b[2],'fr':b[3]})
# street side: a post with the number, on free street
post={}
for k in sorted({c['k'] for c in CORES}):
    x,y=UP[k] if k in UP else IN[k];best=None
    for r in np.arange(0,30,.7):
        for t in np.arange(0,2*math.pi,.4):
            q=(x+math.cos(t)*r,y+math.sin(t)*r);d=Point(q).buffer(2.7)
            if street_ok(d) and not any(p.part(-1,p.L,1).intersects(d) for p in R+STEPS) and all(np.hypot(q[0]-o[0],q[1]-o[1])>6 for o in post.values()): best=q;break
        if best: break
    post[k]=best;best or print('no street place',k)
# ---------- bays, columns, cars ----------
b1=unary_union([free1,BAND]+[c['sq'].buffer(.1) for c in CORES if c['lev']==1]+[c['fr'] for c in CORES if c['lev']==1])
b2=unary_union([free2]+[c['sq'].buffer(.1) for c in CORES if c['lev']==2]+[c['fr'] for c in CORES if c['lev']==2])
hole2=hole1
B1=bays(RN,fN,M1,b1)+bays(RS,lambda p:fS(p)+[1.5,0],M1,b1);B2=bays(R2E,fN,L2E,b2)+bays(R2S,fS,L2S,b2)
print('bays',len(B1),len(B2),len(B1)+len(B2))
COL={1:[],2:[]}
for lev,B,P in((1,B1,M1),(2,B2,unary_union([L2E,L2S]))):
    bad=(unary_union([l.buffer(2.9) for l in ROAD1]+[Point(N1).buffer(8.2),Point(S1).buffer(8)]) if lev==1 else unary_union([l.buffer(2.9) for l in ROAD2])).union(unary_union([r.part(0,r.L,.5) for r in RI+(R+STEPS if lev==1 else [])])).union(unary_union([c['sq'].union(c['fr']) for c in CORES if c['lev']==lev]))
    def put(q,y=0):
        p=Point(q).buffer(.34)
        if P.contains(p) and not bad.intersects(p) and all(np.hypot(q[0]-o[0],q[1]-o[1])>2.6 for o in COL[lev]): COL[lev].append((*q,y))
    for p,c,uu,vv,k in B:
        if k%3==0: q=c-uu*1.5+vv*1.7;put(q)   # between every third pair of cars
    if lev==1:
        for ln in(LineString(WEST[1:20]).parallel_offset(5.1,'left'),LineString([(1007.3,118),(1008.5,109.5),(1073.9,-24.7)]).parallel_offset(4.8,'right')):
            for g in polys(ln) if hasattr(ln,'geoms') and 0 else ([ln] if ln.geom_type=='LineString' else list(ln.geoms)):
                for s in np.arange(4,g.length,8): put(g.interpolate(s).coords[0],1)
print('columns',len(COL[1]),len(COL[2]))
cars=[]
for lev,B in((1,B1),(2,B2)):
    for p,c,uu,vv,k in B:
        if RND.random()<(.62 if lev==1 else .45):
            a=math.atan2(vv[1],vv[0])+(math.pi if RND.random()<.35 else 0)+RND.uniform(-.02,.02);q=c+vv*RND.uniform(-.15,.25)+uu*RND.uniform(-.1,.1)
            y=(float(h1(q[1]))-(DROP if lev==2 else 0));cars.append([round(float(q[0]),2),round(y+.005,2),round(float(-q[1]),2),round(a,3),1,RND.randrange(96),lev])
print('cars',len(cars))
# ---------- three floors: worn dark lanes, pale bays in the middle, yellow bays along the outer wall. West hall after the photos; elsewhere ESTIMATED ----------
def outer(B,po): # bays with their short end against the outer wall, with the strip behind them
    ex=unary_union([p.exterior for p in polys(po)]);o=[]
    for p,c,uu,vv,k in B:
        if Point(c-vv*2.5).distance(ex)<1.6: o.append(Polygon([c+uu*i*1.3+vv*j for i,j in((-1,-4.2),(1,-4.2),(1,2.5),(-1,2.5))]))
    z=unary_union(o).intersection(po) if o else Polygon();return z.buffer(.9,join_style='mitre').buffer(-.9,join_style='mitre').intersection(po)
LANE1=road1.union(unary_union([r.part(0,r.L) for r in R]));LANE2=road2
YB1=outer(B1,M1).difference(LANE1).buffer(0);YB2=unary_union([outer(B2,q) for q in(L2E,L2S)]).difference(LANE2).buffer(0)
print('yellow bays m2',round(YB1.area),round(YB2.area))
# ---------- collision maps: one code per quarter metre ----------
X0_,N0_,X1_,N1_=940,-90,1204,520;S=.25;W_,H_=int((X1_-X0_)/S),int((N1_-N0_)/S)
gx,gn=np.meshgrid(X0_+(np.arange(W_)+.5)*S,N0_+(np.arange(H_)+.5)*S)
def mask(p): 
    a,b,c,d=p.bounds;i0,i1=max(0,int((a-X0_)/S)-1),min(W_,int((c-X0_)/S)+2);j0,j1=max(0,int((b-N0_)/S)-1),min(H_,int((d-N0_)/S)+2);m=np.zeros((H_,W_),bool);shapely.prepare(p)
    if i1>i0 and j1>j0: m[j0:j1,i0:i1]=shapely.contains_xy(p,gx[j0:j1,i0:i1],gn[j0:j1,i0:i1])
    return m
C0=np.full((H_,W_),5,np.uint8);C1=np.zeros((H_,W_),np.uint8);C2=np.zeros((H_,W_),np.uint8)
def solids(C,lev):
    for c in CORES:
        if c['lev']==lev: C[mask(c['sq'])]=0
    for x,y,_ in COL[lev]: C[mask(Point(x,y).buffer(.8 if lev==1 and min(np.hypot(x-c[0],y-c[1]) for c in(N1,S1))<17 else .3))]=0
    for x,y,z,a,_,_,l in cars:
        if l==lev: C[mask(rot(box(-2.1,-.85,2.1,.85),a,(x,-z)))]=0
INNER=[LineString([(1009.3,107),(1040.3,42.2)])] # wall between the yellow path and the strip by Torvegade
WALLS1=unary_union([l.buffer(.15) for l in INNER]).difference(CROSS.buffer(.1))
C1[mask(M1)]=1;C1[mask(WALLS1)]=0;solids(C1,1);C1[mask(Point(N1).buffer(3.4))]=0;C1[mask(Point(S1).buffer(3.4))]=0
for r in R: C1[mask(r.part(0,r.L))]=1;C1[mask(r.apron(6,1.5))]=4
for r in STEPS: C1[mask(r.part(0,r.L,.2))]=0;C1[mask(r.part(0,r.L+.3))]=2;C1[mask(r.apron(2.2))]=4
M2=unary_union([L2E,L2S]);C2[mask(M2)]=1;solids(C2,2)
for r in RI: C1[mask(r.part(0,r.L,.25))]=0;C1[mask(r.part(0,r.L))]=3;C2[mask(r.part(0,r.L,.25))]=0;C2[mask(r.part(0,r.L))]=1;C2[mask(r.apron(5.5,1))]=4
for r in R+STEPS: C0[mask(LineString([r.l.interpolate(r.op),r.l.interpolate(min(r.L,r.op+.6))]).buffer(r.w/2+.3,cap_style='flat'))]=0
for r in R: C0[mask(r.part(0,r.op,.35))]=0;C0[mask(r.part(0,r.op))]=3
for r in STEPS: C0[mask(r.part(0,r.L if r.op>r.L else r.op,.25))]=0;C0[mask(r.part(0,r.op))]=6
C0[mask(R[5].part(0,5))]=3 # the door in the house: a car is longer than the doorway is deep
# heights, half-metre steps
Y1=h1(gn[::2,::2]+S/2);Y2=Y1-DROP;gx2,gn2=gx[::2,::2]+S/2,gn[::2,::2]+S/2;P_=shapely.points(gx2,gn2)
for r in R+STEPS+RI:
    Y=Y2 if r.top else Y1;q=r.l.buffer(r.w/2+1.2,cap_style='square');m=shapely.contains_xy(q,gx2,gn2);Y[m]=r.y(shapely.line_locate_point(r.l,P_[m]))
# ---------- light: lamps in rows, brighter over the driving lanes; 4000 K ----------
LS=.5;LW,LH=int((X1_-X0_)/LS),int((N1_-N0_)/LS);lamps={1:[],2:[]}
def lamp(lev,x,n,a,p,poly):
    if poly.contains(Point(x,n).buffer(.5)) and all(np.hypot(x-o[0],n-o[1])>3.4 for o in lamps[lev]): lamps[lev].append((x,n,a,p))
for lev,rd,B,po in((1,ROAD1+[LineString(r.l.coords) for r in R],B1,unary_union([M1]+[r.part(r.op+1,r.L) for r in R])),(2,ROAD2+[r.l for r in RI],B2,M2)):
    for l in rd:
        for s in np.arange(2,l.length,4.6): a=l.interpolate(s);b=l.interpolate(s+.1);lamp(lev,a.x,a.y,math.atan2(b.y-a.y,b.x-a.x),1.25,po)
    for p,c,uu,vv,k in B:
        if k%2==0: q=c+vv*5.6;lamp(lev,*q,math.atan2(uu[1],uu[0]),.8,po)
    if lev==1:
        for ln in(LineString(WEST[1:20]).parallel_offset(2.4,'left'),LineString([(1007.3,118),(1008.5,109.5),(1073.9,-24.7)]).parallel_offset(1.8,'right')):
            for s in np.arange(2,ln.length,5): a=ln.interpolate(s);b=ln.interpolate(s+.1);lamp(1,a.x,a.y,math.atan2(b.y-a.y,b.x-a.x),.95,po)
for lev,po in((1,M1),(2,M2)): # dark corners get a lamp too
    for n in np.arange(N0_,N1_,2.5):
        for x in np.arange(X0_,X1_,2.5):
            if po.contains(Point(x,n)) and po.exterior.distance(Point(x,n))>1.2 if hasattr(po,'exterior') else po.contains(Point(x,n).buffer(1.2)):
                if all(np.hypot(x-o[0],n-o[1])>5.6 for o in lamps[lev]): lamp(lev,x,n,0,.9,po)
print('lamps',len(lamps[1]),len(lamps[2]))
yy,xx=np.mgrid[-40:41,-40:41]*LS;rr=xx**2+yy**2;ker=1/(1+rr/5.3)**2+.05/(1+rr/60);ker/=ker.sum()*LS*LS
LM=[]
for lev,C in((1,C1),(2,C2)):
    I=np.zeros((LH,LW));E=np.zeros((LH*4,LW*4))
    for x,n,a,p in lamps[lev]:
        I[int((n-N0_)/LS),int((x-X0_)/LS)]+=p
        for t in np.arange(-.75,.76,.1): E[int((n+math.sin(a)*t-N0_)/LS*4),int((x+math.cos(a)*t-X0_)/LS*4)]=1
    L=fftconvolve(I,ker,'same')*17;L*=.92/L[(C.reshape(LH,2,LW,2).max((1,3))==1)].mean();E=gaussian_filter(E,1.1)*2.2;E=E.reshape(LH,4,LW,4).mean((1,3))*3
    sol=np.zeros((LH,LW));m=np.zeros((H_,W_),bool)
    for x,y,z,a,_,_,l in cars:
        if l==lev: m|=mask(rot(box(-2.0,-.78,2.0,.78),a,(x,-z))) if 0 else m
    ao=np.zeros((H_,W_),np.float32)
    for x,y,z,a,_,_,l in cars:
        if l==lev:
            p=rot(box(-2.05,-.8,2.05,.8),a,(x,-z));i,j=int((x-X0_)/S),int((-z-N0_)/S);k=12;j0,i0=max(0,j-k),max(0,i-k);sl=(slice(j0,j+k),slice(i0,i+k));ao[sl]=np.maximum(ao[sl],shapely.contains_xy(p,gx[sl],gn[sl]))
    walls=(C==0)&~(ao>0);AO=np.clip(gaussian_filter(ao,1.3)*.95+gaussian_filter(walls.astype(np.float32),2.2)*.55,0,.92);AO=AO.reshape(LH,2,LW,2).mean((1,3))
    yb=mask(unary_union([BAND,YB1]) if lev==1 else YB2).reshape(LH,2,LW,2).mean((1,3));yb=gaussian_filter(yb.astype(float),3)
    if lev==1:
        for r in R[:5]: q=mask(r.part(r.op-1,r.op+16,.6)).reshape(LH,2,LW,2).max((1,3))>0;yb=np.maximum(yb,gaussian_filter(q*1.,2))
    if lev==1: # the stair shafts have their own lamps
        for r in STEPS: q=mask(LineString(r.l.coords).buffer(r.w/2+.8,cap_style='square')).reshape(LH,2,LW,2).max((1,3))>0;L[q]=np.maximum(L[q],.95);AO[q]=np.minimum(AO[q],.15)
    print('light',lev,'mean on floor',round(float(L[(C.reshape(LH,2,LW,2).max((1,3))==1)].mean()),2))
    LM.append([np.clip(q*255,0,255).astype(np.uint8) for q in(L/2,1-AO,E,yb)])
# ---------- shape ----------
STEPU=unary_union([r.part(0,r.L,.4) for r in STEPS]);DARKL=(104,104,102)
OX,ON_=1075,210
WHITE,YELLOW,DARK,CONC,FLOOR,LINE,BLACK=(206,207,203),(244,190,8),(40,42,44),(112,109,103),(168,170,168),(232,232,228),(26,27,28)
FLOORY,FLOORP,RAMPF=(240,182,10),(196,195,188),(120,121,120)
class G:
    def __init__(s): s.v=[];s.c=[];s.k=[];s.f=[];s.n=0
    def up(s,P,c,k,d=1):
        a,b,e=(np.array(P[i]) for i in(0,1,2));y=-np.cross(b-a,e-a)[1];s.quad(P if y*d>0 else P[::-1],c,k)
    def quad(s,P,c,k,tri=((0,1,2),(0,2,3))): s.v+=P;s.c+=[c]*len(P);s.k+=[k]*len(P);s.f+=[(a+s.n,b+s.n,d+s.n) for a,b,d in tri];s.n+=len(P)
g={}
def grp(x,n,o=''): return g.setdefault(o or('N' if n>335 and x<1100 else 'E' if n>335 else 'M' if n>118 else 'S'),G())
# kinds: 0 wall, 1 shiny floor, 2 light, 3 ceiling, 4 dull
def wall(a,b,y0,y1,c,k=0,o='',t0=None,t1=None): # visible from the left of a->b
    m=(np.array(a)+b)/2;y0,y0b=y0 if isinstance(y0,tuple) else(y0,y0);y1,y1b=y1 if isinstance(y1,tuple) else(y1,y1)
    grp(*m,o).quad([(a[0],y0,a[1]),(b[0],y0b,b[1]),(b[0],y1b,b[1]),(a[0],y1,a[1])][::-1],c,k)
def flat(p,yf,c,k,up=True,o=''):
    for q in polys(p):
        for t in shapely.constrained_delaunay_triangles(q).geoms:
            e=list(t.exterior.coords)[:3]
            if (Polygon(e).exterior.is_ccw)!=up: e=e[::-1]
            m=t.centroid;grp(m.x,m.y,o).quad([(x,yf(x,n),n) for x,n in e],c,k,((0,1,2),))
def strips(p): return [q for a,b in((-200,115),(115,230),(230,335),(335,600)) for q in polys(p.intersection(box(900,a,1250,b))) if q.area>.02]
def rings(p): 
    for q in polys(p):
        q=shapely.geometry.polygon.orient(q,1)
        for r in[q.exterior,*q.interiors]:
            c=list(r.coords)
            for a,b in zip(c,c[1:]): yield a,b
def level(lev,F,OPEN,B):
    f=(lambda x,n:float(h1(n))) if lev==1 else (lambda x,n:float(h1(n))-DROP);band=BAND if lev==1 else Polygon();hl=unary_union([r.part(0,r.L) for r in RI])
    st=unary_union([r.part(0,r.L) for r in STEPS]) if lev==1 else Polygon()
    fl=F.difference(hl) if lev==1 else F.difference(hl)
    yb=band;pb=band.difference(yb)
    yo,la=(YB1,LANE1) if lev==1 else (YB2,LANE2);la=la.difference(band)
    for q in strips(fl.difference(unary_union([band,yo,la]))): flat(q,f,(190,191,189),1)
    for q in strips(fl.intersection(la).difference(yo)): flat(q,f,DARKL,5)
    for q in strips(fl.intersection(unary_union([yb,yo]))): flat(q,f,FLOORY,1)
    for q in strips(fl.intersection(pb)): flat(q,f,FLOORP,1)
    ce=F.difference(unary_union([r.part(0,r.op+1) for r in STEPS])) if lev==1 else F.difference(hl)
    for q in strips(ce): flat(q,lambda x,n:f(x,n)+CEIL,CONC,3,False)
    # walls, with gaps where ramps and stairs come in; yellow beside the pedestrian path
    for a,b in rings(F):
        s=LineString([a,b]);s2=s.difference(OPEN)
        for z in([s2] if s2.geom_type=='LineString' else list(s2.geoms)):
            if z.length<.05: continue
            n=max(1,int(z.length/12));pt=[z.interpolate(i/n,normalized=True).coords[0] for i in range(n+1)]
            for p,q in zip(pt,pt[1:]):
                m=((p[0]+q[0])/2,(p[1]+q[1])/2);yel=band.union(yo).distance(Point(m))<.5
                wall(p,q,(f(*p),f(*q)),(f(*p)+CEIL,f(*q)+CEIL),YELLOW if yel else WHITE)
                if not yel: wall(*[(np.array(w)+np.array([-(q[1]-p[1]),q[0]-p[0]])/np.hypot(q[0]-p[0],q[1]-p[1])*.012) for w in(p,q)],(f(*p),f(*q)),(f(*p)+.12,f(*q)+.12),DARK)
    # ribs across, beams along the rows
    for zone,d in((box(900,225,1250,600),np.array([-.31,-.95])),(box(900,118,1250,225),np.array([1,.02])),(box(900,-200,1250,118),np.array([.45,-.893]))):
        z=ce.intersection(zone)
        if z.is_empty: continue
        nn=np.array([-d[1],d[0]]);c0=np.array(z.centroid.coords[0])
        for o in np.arange(-130,130,1.5):
            ln=LineString([c0+nn*o-d*320,c0+nn*o+d*320]).intersection(z)
            for q in([ln] if ln.geom_type=='LineString' else getattr(ln,'geoms',[])):
                if q.geom_type!='LineString' or q.length<1: continue
                n=max(1,int(q.length/40));pt=[q.interpolate(i/n,normalized=True).coords[0] for i in range(n+1)]
                for p,e in zip(pt,pt[1:]): beam(p,e,f,RIB,CEIL,.13,CONC)
        for ty,a,b in[]: pass
    rows=(RN and [(fN,RN),(lambda p:fS(p)+[1.5,0],RS)]) if lev==1 else [(fN,R2E),(fS,R2S)]
    for fn,rw in rows:
        for ty,a,b in rw:
            if ty!='d': continue
            a,b=fn([a])[0],fn([b])[0];uu=(b-a)/np.hypot(*(b-a));vv=np.array([-uu[1],uu[0]])
            for sg in(1,-1):
                ln=LineString([a-uu*8+vv*sg*4.2,b+uu*9+vv*sg*4.2]).intersection(ce)
                for q in([ln] if ln.geom_type=='LineString' else getattr(ln,'geoms',[])):
                    if q.geom_type=='LineString' and q.length>2: beam(*[x for x in(q.coords[0],q.coords[-1])],f,BEAM,CEIL,.42,CONC)
    for x,n,yel in COL[lev]: column(x,n,f(x,n),YELLOW if yel else WHITE)
    for x,n,a,p in lamps[lev]:
        if ce.contains(Point(x,n)): tube(x,n,f(x,n)+RIB-.06,a)
    # painted lines: bay sides and the white edge of the path
    for p,c,uu,vv,k in B:
        for s in(-1,1):
            a=c+uu*1.25*s-vv*2.5;b=c+uu*1.25*s+vv*2.5;flat(LineString([a,b]).buffer(.05,cap_style='flat'),lambda x,n:f(x,n)+.008,LINE,1)
    if lev==1:
        e=band.boundary.difference(L1.boundary.buffer(.4)).difference(free1.intersection(CROSS)).buffer(.045,cap_style='flat')
        for q in strips(e): flat(q,lambda x,n:f(x,n)+.009,LINE,1)
def beam(a,b,f,lo,hi,w,c):
    a,b=np.array(a),np.array(b);d=(b-a)/np.hypot(*(b-a));v=np.array([-d[1],d[0]])*w/2;ya,yb=f(*a),f(*b);G_=grp(*((a+b)/2))
    P=lambda p,y:(p[0],y,p[1])
    G_.quad([P(a+v,ya+lo),P(b+v,yb+lo),P(b-v,yb+lo),P(a-v,ya+lo)][::-1],c,3)
    for s in(1,-1):
        q=[P(a+v*s,ya+lo),P(b+v*s,yb+lo),P(b+v*s,yb+hi),P(a+v*s,ya+hi)];G_.quad(q if s>0 else q[::-1],c,3)
def column(x,n,y,c,N=14):
    G_=grp(x,n);pr=[(.28,0),(.28,1.72),(.5,2.06),(.5,BEAM)]
    for (r0,a),(r1,b) in zip(pr,pr[1:]):
        b0=G_.n
        for i in range(N): t=i/N*2*math.pi;C,S_=math.cos(t),math.sin(t);G_.v+=[(x+C*r0,y+a,n+S_*r0),(x+C*r1,y+b,n+S_*r1)];G_.c+=[c]*2;G_.k+=[0]*2
        G_.f+=[q for i in range(N) for j in[(i+1)%N] for q in((b0+2*i,b0+2*i+1,b0+2*j+1),(b0+2*i,b0+2*j+1,b0+2*j))];G_.n+=2*N
def tube(x,n,y,a):
    d=np.array([math.cos(a),math.sin(a)]);v=np.array([-d[1],d[0]]);G_=grp(x,n);P=lambda i,j,h:(x+d[0]*i*.75+v[0]*j*.07,y+h,n+d[1]*i*.75+v[1]*j*.07)
    b=[P(-1,-1,0),P(1,-1,0),P(1,1,0),P(-1,1,0)];t=[P(-1,-1,.09),P(1,-1,.09),P(1,1,.09),P(-1,1,.09)];G_.quad(b,(255,252,244),2)
    for i in range(4): j=(i+1)%4;G_.quad([b[i],t[i],t[j],b[j]],(235,233,226),2)
def solid_box(p,y0,y1,c,k=0,o='',top=True):
    for a,b in rings(p): wall(b,a,y0,y1,c,k,o)
    if top: flat(p,lambda x,n:y1,c,k if k else 4,True,o)
OPEN1=unary_union([r.part(r.op+.5,r.L+3) for r in R[:5]]+[R[5].apron(0.01,.01) if 0 else LineString(list(R[5].l.coords)).interpolate(R[5].L).buffer(2.45)]+[])
level(1,M1,OPEN1,B1);level(2,M2,Polygon(),B2)
# inner wall beside the path
for l in polys(WALLS1):
    for a,b in rings(l): m=((a[0]+b[0])/2,(a[1]+b[1])/2);wall(b,a,(float(h1(b[1])),float(h1(a[1]))),(float(h1(b[1]))+CEIL,float(h1(a[1]))+CEIL),YELLOW if Point(m).distance(INNER[0])>.1 and ((a[0]-b[0])*.9+(a[1]-b[1])*-.43)>0 or 1 else WHITE)
# roundabout islands
for x,n in(N1,S1): p=Point(x,n).buffer(3.4,quad_segs=8);y=float(h1(n));solid_box(p,y,y+.14,(150,147,140),0);flat(p.buffer(-.2),lambda a,b:y+.144,(184,181,174),0)
def sample(r,a,b,st=2.0):
    s=sorted({a,b,*[d for d,_ in r.p if a<d<b],*[r.l.project(Point(c)) for c in r.l.coords if a<r.l.project(Point(c))<b],*np.arange(a+st,b-.3,st)});o=[]
    for d in s:
        p=np.array(r.l.interpolate(d).coords[0]);q0=np.array(r.l.interpolate(max(0,d-.4)).coords[0]);q1=np.array(r.l.interpolate(min(r.L,d+.4)).coords[0]);u=(q1-q0)/np.hypot(*(q1-q0));o.append((d,p,np.array([-u[1],u[0]])*r.w/2,float(r.y(d))))
    return o
CAST=[];cuts=[];PORT=[]
# ---------- what stands at the ramps: gantry, railings, kerbs, lamps, lines. From a photo of the west ramp; the other ramps ESTIMATED after it ----------
# kinds in the daylight part 'O': 5 worn road, 6 bare concrete, 7 black steel, 8 lamp, 9 worn paint
STEEL,PALE,KERB=(30,31,33),(214,207,188),(118,115,109)
EDGE={};LT={};BD=[];RAIL=[];GATE=[];LAMPH,LAMPS=.78,1.6;LAMP0={}
ONEWAY={'SYD UD':-1,'SYD IND':1}
def oq(P,m,c,k,o): # a flat piece that looks away from the point m
    a,b,e=(np.array(P[i],float) for i in(0,1,2));n=-np.cross(b-a,e-a);f=(np.array(P,float).mean(0)-np.array(m))@n;grp(P[0][0],P[0][2],o).quad(P if f>0 else P[::-1],c,k)
def bar(a,ya,b,yb,w,h,c,k=7,o='O',ends=True): # a beam from a to b, its underside at ya and yb
    a,b=np.array(a,float),np.array(b,float);d=(b-a)/np.hypot(*(b-a));v=np.array([-d[1],d[0]])*w/2;P=lambda q,y:(q[0],y,q[1]);m=((a[0]+b[0])/2,(ya+yb+h)/2,(a[1]+b[1])/2)
    A=[P(a-v,ya),P(a+v,ya),P(a+v,ya+h),P(a-v,ya+h)];B=[P(b-v,yb),P(b+v,yb),P(b+v,yb+h),P(b-v,yb+h)]
    for i in range(4): j=(i+1)%4;oq([A[i],A[j],B[j],B[i]],m,c,k,o)
    if ends: oq(A,m,c,k,o);oq(B,m,c,k,o)
def pole(x,n,y0,y1,w,c=STEEL,k=7,o='O',d=(1,0)): d=np.array(d)*w/2;bar(np.array([x,n])-d,y0,np.array([x,n])+d,y0,w,y1-y0,c,k,o)
def board(key,c,y,a,w,h): BD.append([key,round(float(c[0]),3),round(float(y),3),round(float(-c[1]),3),round(math.cos(a),4),round(-math.sin(a),4),round(w,3),round(h,3)])
def furnish(r,sg,d0,d1,p0,p1,v0,v1,y0,y1,open_):
    """kerb at the foot of the wall, painted lines and lamps, one length of the ramp"""
    if open_ and r.nm=='SYDVEST': return
    o='O' if open_ else '';k=6 if open_ else 4;kw=.2 if r.w<5 else .3;f=lambda v,t:v*sg*(1-t/(r.w/2));P=lambda p,y:(p[0],y,p[1]);e=.012
    a,b=p0+f(v0,kw),p1+f(v1,kw);G_=grp(*((p0+p1)/2),o)
    G_.up([P(a,y0+.1),P(b,y1+.1),P(p1+f(v1,0),y1+.1),P(p0+f(v0,0),y0+.1)],KERB,k)
    if sg>0: wall(b,a,(y1,y0),(y1+.1,y0+.1),KERB,k,o)
    else: wall(a,b,(y0,y1),(y0+.1,y1+.1),KERB,k,o)
    off=(r.w/2-.07,r.w/2-.17) if r.nm not in ONEWAY else (kw+.16,kw+.06) # double line in the middle; one-way ramps have a line along each side
    G_.up([P(p0+f(v0,off[0]),y0+e),P(p0+f(v0,off[1]),y0+e),P(p1+f(v1,off[1]),y1+e),P(p1+f(v1,off[0]),y1+e)],PALE,9 if open_ else 4)
    if open_ and sg>0: # small square lamps in the left wall, seen on the way down
        for j in range(200):
            d=1.2+LAMPS*j
            if d>=d1: break
            if d<d0 or d>r.op-.3: continue
            t=(d-d0)/(d1-d0);T=EDGE[r.nm,sg][-1];top=T[2]+(T[3]-T[2])*t;y=y0+(y1-y0)*t+LAMPH
            if top<y+.12: continue
            LAMP0.setdefault(r.nm,d);u=(p1-p0)/np.hypot(*(p1-p0))
            for z,l,c,q in((.02,.065,(255,238,205),8),(.01,.095,(70,70,68),7)): p=p0+(p1-p0)*t+f(v0,z);wall(p+u*l,p-u*l,y-l,y+l,c,q,o)
def ramp(r,inner=False):
    ins=M1 if not inner else M2;op=r.op if not inner else 0;sec=[(0,op,True),(op,r.L,False)] if not inner else [(0,r.L,False)]
    for a,b,open_ in sec:
        Q=sample(r,a,b);o='O' if open_ else ''
        for (d0,p0,v0,y0),(d1,p1,v1,y1) in zip(Q,Q[1:]):
            m=(p0+p1)/2;
            if not inner and not open_ and M1.buffer(-.3).contains(Point(m)): 
                if y0<=float(h1(m[1]))+.02: break
            G_=grp(*m,o);P=lambda p,y:(p[0],y,p[1]);e=.004 if not open_ else 0
            G_.up([P(p0-v0,y0+e),P(p0+v0,y0+e),P(p1+v1,y1+e),P(p1-v1,y1+e)],(112,108,101) if open_ else DARKL,5)
            for sg in(1,-1):
                A_,B_=p0+v0*sg,p1+v1*sg;ce=CEIL-.35
                if open_: t0,t1=[max(y+.1,gh(*(p+v*sg*(1+2.6/r.w)))+.28) for p,v,y in((p0,v0,y0),(p1,v1,y1))]
                elif inner: t0,t1=H_L(r)+1.0,H_L(r)+1.0
                else: t0,t1=y0+ce,y1+ce
                if not open_ and not inner and M1.buffer(-.2).contains(Point((A_+B_)/2)): continue
                col=(124,120,112) if open_ else (216,203,172) if not inner and d0<op+14 and r.nm!='SYDVEST' else WHITE;kk=6 if open_ else 0
                if sg>0: wall(B_,A_,(y1,y0),(t1,t0),col,kk,o)
                else: wall(A_,B_,(y0,y1),(t0,t1),col,kk,o)
                if open_: EDGE.setdefault((r.nm,sg),[]).append((d0,d1,t0,t1))
                if not inner: furnish(r,sg,d0,d1,p0,p1,v0,v1,y0,y1,open_)
                if open_ or inner: # top and back of the wall
                    w=.3 if open_ else .18;A2,B2=A_+v0*sg/(r.w/2)*w,B_+v1*sg/(r.w/2)*w;q=[P(A_,t0),P(B_,t1),P(B2,t1),P(A2,t0)];grp(*m,o).up(q,(118,115,107) if open_ else YELLOW,6 if open_ else 4)
                    lo=(min(y0,gh(*A2)-.3),min(y1,gh(*B2)-.3)) if open_ else (H_L(r)-.3,)*2
                    if sg>0: wall(A2,B2,lo,(t0,t1),col,kk,o)
                    else: wall(B2,A2,lo[::-1],(t1,t0),col,kk,o)
            if not open_ and not inner and not M1.buffer(-.2).contains(Point(m)): G_.up([P(p0-v0,y0+CEIL-.35),P(p0+v0,y0+CEIL-.35),P(p1+v1,y1+CEIL-.35),P(p1-v1,y1+CEIL-.35)],CONC,3,-1)
    if inner: # closed parapet at the low end, seen from the upper floor
        d,p,v,y=sample(r,r.L-.5,r.L)[-1];t=H_L(r)+1.0;wall(p-v,p+v,H_L(r)-.35,t,WHITE);q=np.array(r.l.coords[-1])-np.array(r.l.coords[0]);q=q/np.hypot(*q)*.18;wall(p+v+q,p-v+q,H_L(r)-.35,t,WHITE);grp(*p).up([(a[0],t,a[1]) for a in(p-v,p+v,p+v+q,p-v+q)],YELLOW,4)
def H_L(r): return H1S if r.l.coords[0][1]<200 else H1N
for r in R:
    ramp(r);d,p,v,y=sample(r,r.op-.5,r.op)[-1];q0=np.array(r.l.interpolate(r.op-1).coords[0]);u=(p-q0)/np.hypot(*(p-q0));y=float(r.y(r.op));top=y+CEIL-.35
    ins=max(gh(*(p+u*k)) for k in(2,4,6))+.1;t=max(ins+.12,top+.35);w=v/(r.w/2)*.35
    PORT.append({'n':r.nm,'x':round(float(p[0]),2),'n_':round(float(p[1]),2),'y':round(y,2),'a':round(math.atan2(-u[1],-u[0]),3),'w':r.w,'h':CEIL-.35,'s':[round(float(c),1) for c in r.l.coords[0]]})
    if r.nm!='SYDVEST':
        LT[r.nm]=t;wall(p-v-w,p+v+w,top,t,(124,120,112),6,'O') # lintel, seen from outside
        bl=1.5 # the lid: as far in as the real ground is too low to hide the tunnel roof
        for k in np.arange(0,26,.5):
            q=np.array(r.l.interpolate(r.op+k).coords[0])
            if min(gh(*(q+v*f)) for f in(-1.1,-.5,0,.5,1.1))<float(r.y(r.op+k))+CEIL-.35+.12: bl=k+1.5
        q=np.array(r.l.interpolate(r.op+.6).coords[0])-p;u2=q/np.hypot(*q);print('lid',r.nm,bl,round(t-top,2))
        cuts.append({'c':[round(float(c),2) for c in p+u2*bl/2],'u':[round(float(c),4) for c in u2],'h':[round(bl/2+.05,2),round(r.w/2+.3,2)],'y':[0,round(top+6,2)],'b':0})
        b=u2*(bl+.3);P=lambda q,yy:(q[0],yy,q[1]);grp(*p,'O').up([P(p-v-w,t),P(p+v+w,t),P(p+v+w+b,gh(*(p+v+w+b))+.1),P(p-v-w+b,gh(*(p-v-w+b))+.1)],(96,94,89),6)
        wall(p-v-w,p+v+w,t,t+1.0,BLACK,2,'R')if 0 else None
    CAST.append([[round(float(c),2) for c in q] for q in np.array(r.part(r.op,r.op+26,.6).exterior.coords)[:-1]]+[round(float(r.y(r.op+26)+CEIL+.1),2),round(top+.3,2)])
    # what is taken out of the street and the houses: box along the open part
    pc=[np.array(c) for c in r.l.coords[:2]];uo=(pc[1]-pc[0])/np.hypot(*(pc[1]-pc[0]));cuts.append({'c':[round(float(c),2) for c in (pc[0]+pc[1])/2],'u':[round(float(c),4) for c in uo],'h':[round(float(np.hypot(*(pc[1]-pc[0]))/2),2),round(r.w/2+.02,2)],'y':[0,round(float(r.y(0)+12),2)],'b':0} if r.nm!='SYDVEST' else {'c':[1023.3,-45.3],'u':[round(float(c),4) for c in uo],'h':[2.2,2.2],'y':[13.0,15.65],'b':1})
for r in RI: ramp(r,True)
def dirs(r,d=0): a=np.array(r.l.interpolate(d).coords[0]);b=np.array(r.l.interpolate(d+.5).coords[0]);u=(b-a)/np.hypot(*(b-a));return a,u,np.array([-u[1],u[0]])
def rail(a,ya,b,yb,H=1.02): # top and bottom bar; the upright blades are set out by the page
    bar(a,ya+.09,b,yb+.09,.05,.035,STEEL);bar(a,ya+H-.05,b,yb+H-.05,.07,.05,STEEL);RAIL.append([round(float(c),2) for c in(*a,ya+.1,*b,yb+.1)])
for r in R[:5]:
    a,u,v=dirs(r,.0);W2=r.w/2;dn=math.atan2(-u[1],-u[0]);road=lambda d:float(r.y(d));g0=.45
    for sg in(1,-1):
        off=v*sg*(W2+.15);last=None
        for d0,d1,t0,t1 in EDGE[r.nm,sg]:
            e0=max(d0,g0+.12)
            if d1-e0<.2: continue
            A=np.array(r.l.interpolate(e0).coords[0])+off;B=np.array(r.l.interpolate(d1).coords[0])+off;ta=t0+(t1-t0)*(e0-d0)/(d1-d0)
            rail(A,ta,B,t1);pole(*A,ta-.05,ta+1.0,.06,d=u);last=(B,t1)
        pole(*last[0],last[1]-.05,max(last[1],LT[r.nm])+1.0,.06,d=u)
        q=a+u*g0+off;pole(*q,min(road(g0),gh(*q))-.3,road(g0)+3.62,.2,d=u) # gantry post, on the wall
    e=np.array(r.l.interpolate(r.op).coords[0]);w=dirs(r,r.op-.35);e=e+w[1]*.1;w=w[2]*(W2+.15);rail(e-w,LT[r.nm]-.03,e+w,LT[r.nm]-.03)
    # a lip down to the street, and the ends of the side walls
    P=lambda p,y:(p[0],y,p[1]);E_=np.linspace(-W2,W2,9);y0=road(0);I3=(*(a+u*3),y0-1);I3=(I3[0],I3[2],I3[1])
    for s0,s1 in zip(E_,E_[1:]): A,B=a+v*s0,a+v*s1;C_,D_=A-u*.9,B-u*.9;grp(*a,'O').up([P(A,y0),P(B,y0),P(D_,min(y0,gh(*D_)+.012)),P(C_,min(y0,gh(*C_)+.012))],(112,108,101),5)
    for sg in(1,-1): A,B=a+v*sg*W2,a+v*sg*(W2+.3);t=EDGE[r.nm,sg][0][2];oq([P(A,y0-.6),P(B,y0-.6),P(B,t),P(A,t)],I3,(124,120,112),6,'O')
    q=a+u*g0;y=road(g0);bar(q-v*(W2+.25),y+3.42,q+v*(W2+.25),y+3.42,.2,.2,STEEL) # gantry beam, sign panel, height bar
    pf=q-u*.06;bar(pf-v*(W2+.05),y+2.6,pf+v*(W2+.05),y+2.6,.07,.82,(20,21,22));GATE.append([round(float(c),3) for c in(*q,*u,y,r.w,r.op,float(r.y(r.op)),LAMP0.get(r.nm,99))])
    n=int(round(r.w/.42))|1;L=r.w-.16;hb=q-u*.16
    for i in range(n): bar(hb+v*(-L/2+L*i/n),y+2.27,hb+v*(-L/2+L*(i+1)/n),y+2.25,.11,.14,(196,26,30) if i%2==0 else (236,235,230),4,ends=i in(0,n-1))
    for s0 in(-L*.36,L*.36): pole(*(hb+v*s0),y+2.38,y+2.62,.02,d=u)
    board('blk',pf-u*.04,y+3.01,dn,r.w+.1,.815);f=pf-u*.052;X=lambda t:f+v*(W2-r.w*t);nar=r.w<5 # from the left, as the driver sees it
    board('auto',X(.03)-v*.95,y+2.98,dn,1.9,.56)
    for key,t in(('ped',.58 if nar else .47),('ind' if r.nm=='SYD UD' else 'trailer',.75 if nar else .7),('h22',.92 if nar else .88)): board(key,X(t),y+2.98,dn,.62,.62)
    # black band over the mouth
    p=np.array(r.l.interpolate(r.op).coords[0]);_,u,v=dirs(r,r.op-.35);y=float(r.y(r.op))+CEIL-.35;o_=1.5 if r.nm=='ØST' else .1;bar(p-u*o_/2-v*(W2+.3),y-.06,p-u*o_/2+v*(W2+.3),y-.06,o_,.5,(20,21,22));board('blk',p-u*(o_+.006),y+.19,dn,r.w+.6,.495);board('bet',p-u*(o_+.016)-v*(W2+.3-1.36),y+.19,dn,2.4,.34)
    for d in np.arange(r.op+1,min(r.op+16,r.L-.8),2.4): # warm lamps under the tunnel roof
        if M1.contains(r.l.interpolate(d)): break
        for sg in(1,-1):
            c,w,q=dirs(r,d);yy=float(r.y(d))+CEIL-.35-.05;c=c+q*sg*(W2-.55);P=lambda i,j:(c[0]+w[0]*i+q[0]*j,yy,c[1]+w[1]*i+q[1]*j);grp(*c).up([P(-.5,-.06),P(.5,-.06),P(.5,.06),P(-.5,.06)],(255,214,140),2,-1)
    if r.nm in ONEWAY: # which way it runs
        for d in(4,r.op-5):
            c,w,q=dirs(r,d);w=w*ONEWAY[r.nm]
            def F(i,j): z=c+w*i+q*j;return(z[0],float(r.y(r.l.project(Point(z))))+.014,z[1])
            G_=grp(*c,'O');G_.up([F(-1.3,-.08),F(.3,-.08),F(.3,.08),F(-1.3,.08)],PALE,9);z=[F(.3,-.3),F(1.2,0),F(.3,.3)];z=z if -np.cross(np.array(z[1])-z[0],np.array(z[2])-z[0])[1]>0 else z[::-1];G_.quad(z,PALE,9,((0,1,2),))
# sign post at the left of the ramp: no stopping zone, no bicycles. West after the photo, the others ESTIMATED
for r in(R[0],R[1],R[2],R[4]):
    a,u,v=dirs(r);b=None
    for s0 in np.arange(1.1,4,.3):
        for d in(-.4,-1.2,.6):
            q=a+u*d+v*(r.w/2+s0)
            if b is None and street_ok(Point(q).buffer(.5)): b=q
    if b is None: print('no place for sign post',r.nm);continue
    y=gh(*b);pole(*b,y-.2,y+3.0,.07,(120,124,126),7,d=u);dn=math.atan2(-u[1],-u[0]);f=b-u*.06;board('zone',f,y+2.5,dn,.6,.86);board('bike',f,y+1.76,dn,.56,.56)
    bar(b-u*.045-v*.3,y+2.07,b-u*.045+v*.3,y+2.07,.012,.86,(150,153,155),7)
_p=R[2].l.interpolate(R[2].op);_q=R[2].l.interpolate(R[2].op-1);cuts.append({'c':[round(_p.x-.8,2),round(_p.y+.3,2)],'u':[round(_p.x-_q.x,4),round(_p.y-_q.y,4)],'h':[2.6,2.8],'y':[6.0,round(float(R[2].y(R[2].op))+CEIL-.35,2)],'b':1})
# the piece of street in front of the north portal is a slope in the terrain: take it away as far as the deck
# steps
for r in STEPS:
    a,b=np.array(r.l.coords[0]),np.array(r.l.coords[1]);d=(b-a)/np.hypot(*(b-a));v=np.array([-d[1],d[0]])*r.w/2;n=int(round(r.dy/.168));h0=r.p[0][1];P=lambda p,y:(p[0],y,p[1]);rz=r.dy/n
    for i in range(n):
        p,q=a+d*.285*i,a+d*.285*(i+1);y=h0-rz*(i+1);o='O' if .285*i<r.op else '';G_=grp(*a,o);c=(150,149,144)
        G_.up([P(p-v,y),P(p+v,y),P(q+v,y),P(q-v,y)],c,4);wall(p+v,p-v,y,y+rz,(188,160,40) if i in(0,n-1) else (128,127,123),0,o)
        for s in(1,-1):
            A_,B_=p+v*s,q+v*s;g0=gh(*a)+1.05;t=g0 if .285*i<r.op+.3 else y+2.8;lo=y-.35
            if s>0: wall(B_,A_,lo,t,WHITE,0,o)
            else: wall(A_,B_,lo,t,WHITE,0,o)
            A3,B3=A_+v*s*.2,B_+v*s*.2;f1=float(h1(a[1])) # outer side, seen from the car park and the street
            if s>0: wall(A3,B3,f1,t,YELLOW if t==g0 else WHITE,0,o)
            else: wall(B3,A3,f1,t,YELLOW if t==g0 else WHITE,0,o)
            if t==g0: qd=[P(A_,t),P(B_,t),P(B3,t),P(A3,t)];G_.up(qd,(70,72,72),4)
        if .285*i>=r.op: G_.up([P(p-v,y+2.8),P(p+v,y+2.8),P(q+v,y+2.8-rz),P(q-v,y+2.8-rz)],CONC,3,-1)
    e=a+d*(r.op+.15);t=gh(*a)+1.05;lo=h0-rz*(r.op/.285)+2.55;wall(e-v*1.2,e+v*1.2,lo,t,WHITE,0,'O');e2=e+d*.16;wall(e2+v*1.2,e2-v*1.2,max(lo,float(h1(a[1]))+CEIL),t,YELLOW,0,'O');grp(*e,'O').up([P(e-v*1.2,t),P(e+v*1.2,t),P(e2+v*1.2,t),P(e2-v*1.2,t)],(70,72,72),4)
    cuts.append({'c':[round(float(c),2) for c in a+d*r.op/2],'u':[round(float(c),4) for c in d],'h':[round(r.op/2+.1,2),round(r.w/2+.02,2)],'y':[0,round(h0+6,2)],'b':0})
# stair houses: yellow box with a dark door in a shallow niche
lifts=[];SG=[]
def sign(t,st,x,y,n,a,w,h,sub=''): SG.append([t,st,round(float(x),2),round(float(y),2),round(float(-n),2),round(math.cos(a),3),round(-math.sin(a),3),w,h,sub])
for c in CORES:
    y=float(h1(c['c'][1]))-(DROP if c['lev']==2 else 0);yel=c['k'] in YEL;solid_box(c['sq'],y,y+CEIL,(82,84,88),0,'',False);d=np.array([math.cos(c['a']),math.sin(c['a'])]);v=np.array([-d[1],d[0]]);f=c['c']+d*1.62
    for o,w,h in((0,1.1,2.1),) if not yel else ((-.72,.95,2.1),(.72,.95,2.1)): q=f+v*o;wall(q+v*w/2,q-v*w/2,y,y+h,(92,94,98) if o<=0 else (150,154,156),0) if 0 else wall(q-v*w/2,q+v*w/2,y,y+h,(92,94,98) if o<=0 else (150,154,156),0);wall(q-v*w/2,q+v*w/2,y,y+h,DARK if o<=0 else(150,154,156),0) if 0 else None
    sign('P-'+c['k'],'yb' if yel else 'bw',*(lambda q:(q[0],y+2.36,q[1]))(c['c']+d*1.66),c['a'],1.9,.44)
    sign(NAMES[c['k']],'wall',*(lambda q:(q[0],y+1.5,q[1]))(c['c']+v*1.64-d*.45),c['a']+math.pi/2,1.95,.25);sign('P-'+c['k'],'wallbig',*(lambda q:(q[0],y+1.35,q[1]))(c['c']-v*1.64-d*.45),c['a']-math.pi/2,1.9,.8);pass
    po=post[c['k']]
    if po: lifts.append({'k':c['k'],'lev':c['lev'],'n':NAMES[c['k']],'lift':int(yel),'x':round(float(c['c'][0]+d[0]*2.1),2),'z':round(float(-(c['c'][1]+d[1]*2.1)),2),'a':round(c['a'],3),'px':round(po[0],2),'pz':round(-po[1],2),'py':round(gh(*po)+.08,2)})
def hang(txt,x,n,a,w=3.0,lev=1):
    y=float(h1(n))-(DROP if lev==2 else 0)+RIB-.14
    if (M1 if lev==1 else M2).contains(Point(x,n)): sign(txt,'hang',x,y,n,a,w,.36);sign(txt,'hang',x-math.cos(a)*.04,y,n-math.sin(a)*.04,a+math.pi,w,.36)
def along(l,s): a=l.interpolate(s);b=l.interpolate(s+.5);return a.x,a.y,math.atan2(b.y-a.y,b.x-a.x)
RS_=[];l=ROAD1[0]
for s,ta,tb in((22,'UDKØRSEL NORD','VEST  SYD'),(75,'NORD','UDKØRSEL VEST'),(128,'VEST  NORD','SYD'),(190,'NORD','SYD'),(262,'NORD','SYD'),(330,'NORD  VEST','SYD'),(392,'NORD','UDKØRSEL SYD'),(446,'NORD','UDKØRSEL SYD')):
    x,n,a=along(l,s);y=float(h1(n))+RIB-.14;RS_.append((x,y,n,a,ta,tb))
for i,s,ta,tb in((1,20,'NORD','UDKØRSEL ØST'),(1,62,'NORD','UDKØRSEL ØST'),(1,97,'NORD','ØST')):
    x,n,a=along(ROAD1[i],s);y=float(h1(n))+RIB-.14;RS_.append((x,y,n,a,ta,tb))
for r in RI: a0=np.array(r.l.coords[0]);d=np.array(r.l.coords[1])-a0;a=math.atan2(d[1],d[0]);hang('P  NIVEAU -2' ,*(a0+d*.02),a+math.pi,2.8)
for p,r in zip(PORT,R):
    t={'NORD':'NORD','VEST':'VEST','ØST':'ØST','SYD UD':'UDKØRSEL SYD','SYD IND':'SYD','SYDVEST':'SYDVEST'}[r.nm];a=p['a'];c=np.array([p['x'],p['n_']]);f=np.array([math.cos(a),math.sin(a)]) if r.nm=='SYDVEST' else -dirs(r,r.op-.35)[1];q=np.array([-f[1],f[0]])
    if r.nm=='SYDVEST': z=c+f*.06;sign('P  '+t,'street',z[0],p['y']+p['h']+.42,z[1],a,min(4.6,r.w*.8),.62);z=c+f*.07;sign('MAX 2,2 m','bw',z[0],p['y']+p['h']-.03,z[1],a,1.5,.22)
    else: w=min(.34*(len(t)+2)*.52,r.w+.6-2.75);z=c+f*(1.52 if r.nm=='ØST' else .12)-q*(r.w/2+.3-.12-w/2);sign('P  '+t,'street',z[0],p['y']+p['h']+.19,z[1],a,w,.34)
# ---------- inside: islands, signs, pipes, fans. North roundabout after a photo, places and texts elsewhere ESTIMATED from the official plan ----------
F1=lambda n:float(h1(n))
def fy(lev,n): return float(h1(n))-(DROP if lev==2 else 0)
ANTH=(58,59,62)
def island(x,n,rad,h=.14):
    p=Point(x,n).buffer(rad,quad_segs=10);y=F1(n);solid_box(p,y,y+h,(150,147,140),0);flat(p.buffer(-.16),lambda a,b:y+h+.004,(184,181,174),0)
def cyl(a,b,ya,yb,r,c,k=3,N=10): # a pipe or duct
    a,b=np.array(a,float),np.array(b,float);d=(b-a)/np.hypot(*(b-a));v=np.array([-d[1],d[0]]);m=(*((a+b)/2),0);Q=lambda q,y,t:(q[0]+v[0]*r*math.cos(t),y+r*math.sin(t),q[1]+v[1]*r*math.cos(t))
    for i in range(N): t,s=2*math.pi*i/N,2*math.pi*(i+1)/N;oq([Q(a,ya,t),Q(b,yb,t),Q(b,yb,s),Q(a,ya,s)],((a[0]+b[0])/2,(ya+yb)/2,(a[1]+b[1])/2),c,k,'')
    if r>.1:
        for q,y,z in((a,ya,-1),(b,yb,1)):
            for i in range(N): t,s=2*math.pi*i/N,2*math.pi*(i+1)/N;P=[(q[0],y,q[1]),Q(q,y,t),Q(q,y,s)];nn=-np.cross(np.array(P[1])-P[0],np.array(P[2])-P[0]);grp(*q).quad(P if (nn[0]*d[0]+nn[2]*d[1])*z>0 else P[::-1],(64,64,62),3,((0,1,2),))
def spole(x,n,y,h,key,a,s=.5): # a low post with a round sign, both sides
    pole(x,n,y,y+h+.2,.06,(70,72,74),4,'');f=np.array([math.cos(a),math.sin(a)]);board(key,np.array([x,n])+f*.04,y+h,a,s,s)
for (x,n),rs in((N1,[R[0]]),(S1,R[3:5])):
    y=F1(n);column(x,n,y+.1,WHITE);tg=np.array(rs[0].l.coords[-2 if rs[0].nm!='NORD' else -1])-(x,n);a=math.atan2(tg[1],tg[0]) # the axis towards the ramp
    for s in(1,-1):
        d=np.array([math.cos(a),math.sin(a)])*s;q=np.array([x,n])+d*2.75;spole(*q,y+.14,.75,'keep',a+(0 if s>0 else math.pi),.52)
        for t in(.7,-.7): b=a+(0 if s>0 else math.pi)+t;pole(x+math.cos(b)*2.9,n+math.sin(b)*2.9,y+.14,y+.95,.08,(52,53,55),4,'')
for x,n,_ in COL[1]: # columns beside the roundabouts stand on a round kerb
    if any(np.hypot(x-c[0],n-c[1])<17 for c in(N1,S1)): island(x,n,.85)
# hatched floor that is left over round the roundabouts
for c in(N1,S1):
    z=M1.intersection(Point(c).buffer(16)).difference(unary_union([LANE1.buffer(.25),BAND.buffer(.2),STEPU]+[p.buffer(.3) for p,*_ in B1]+[q['sq'].union(q['fr']).buffer(.2) for q in CORES if q['lev']==1])).buffer(-.5).buffer(.45)
    for q in polys(z):
        if q.area<5: continue
        flat(q,lambda a,b:F1(b)+.006,(200,197,188),4);flat(q.boundary.buffer(.06).intersection(q.buffer(.06)),lambda a,b:F1(b)+.014,LINE,4)
        for o in np.arange(-24,24,1.1):
            l=LineString([(c[0]-20,c[1]+o*1.4-20),(c[0]+20,c[1]+o*1.4+20)]).intersection(q)
            if not l.is_empty: flat(l.buffer(.09,cap_style='flat').intersection(q),lambda a,b:F1(b)+.016,LINE,4)
# the wall by the foot of each ramp: where a look from p along d meets it
def wallsign(key,p,d,w,h,y0=1.35,lev=1,off=.03,mn=1.2):
    d=np.array(d,float);d/=np.hypot(*d);best=None
    for a,b in rings(M1 if lev==1 else M2):
        a,b=np.array(a),np.array(b);L=np.hypot(*(b-a))
        if L<mn: continue
        u=(b-a)/L;nn=np.array([-u[1],u[0]]);den=d@nn
        if den>-.2: continue
        t=((a-p)@nn)/den;s=(np.array(p)+d*t-a)@u
        if t>0 and -.1<=s<=L+.1 and(best is None or t<best[0]): best=(t,a,u,nn,s,L)
    if best is None: return wallsign(key,p,d,w,h,y0,lev,.24,.05) if mn>.1 else print('no wall for',key)
    t,a,u,nn,s,L=best
    if mn<.1: s=L/2;L=3.7 if L<3.7 else L;a=a+u*(s-L/2);s=L/2 # round wall: the panel is a chord
    f=min(1,(L-.3)/w);w*=f;h*=f;s=min(max(s,w/2+.15),L-w/2-.15);q=a+u*s+nn*off;y=fy(lev,q[1]);print('panel',key[:26],np.round(q,1),'scale',round(f,2),'facing',round(math.degrees(math.atan2(nn[1],nn[0]))));board(key,q,y+y0,math.atan2(nn[1],nn[0]),w,h);return q,u,nn,w
PANEL=[ # (ramp, seen from, looking, title, lines, arrow); right of the north ramp after the photo
 ('NORD',(1081,430),(4.5,10.5),'ØST','ODEON;P-01;lt|KONCERTHUSET;P-02;t|NIVEAU 2;;|HOTEL ODEON;P-05;lt','R'),
 ('NORD',(1075,429),(-1,.02),'VEST & SYD','ODEONS KVARTER;P-07;t|SKULKENBORG;P-10;lt|CITY;P-14 - P-22;lt','L'),
 ('VEST',(1026,337),(-1,.3),'NORD & ØST','ODEONS KVARTER;P-08;lt|HOTEL LOBBY;P-09;lt|ODEON;P-01;lt','R'),
 ('VEST',(1022,322),(-1,.3),'SYD','CARL NIELSENS KVARTER;P-12;lt|FISKETORVET;P-16;t|ALBANI TORV;P-21;lt','L'),
 ('ØST',(1137,391),(1,-.3),'ODEON','ODEON;P-01;lt|CLAUS BERGS GADE;P-02;t','R'),
 ('ØST',(1142,397),(-1,.3),'NORD, VEST & SYD','HANS MULES GADE;P-04;lt|MUSIKKONSERVATORIET;P-05;lt|NIVEAU 2;;','R'),
 ('SYD',(1066,-24),(-.5,-1),'NORD & VEST','ALBANI TORV;P-21;lt|RÅDHUSET;P-20;lt|TORVEGADE;P-19;lt|FISKETORVET;P-18;t','R'),
 ('SYDVEST',(1012,-1),(-1,.4),'NORD & VEST','RÅDHUSET;P-20;lt|FISKETORVET;P-18;t|ALBANI TORV;P-21;lt','R')]
for nm_,p,d,ti,li,ar in PANEL:
    q=wallsign('p|'+ti+'|'+li+'|'+ar,np.array(p,float),d,3.9 if nm_!='NORD' else 4.4,1.55)
    if q and ar=='R' and nm_!='SYDVEST': board('ped',q[0]+q[1]*(q[3]/2-.27)+q[2]*.03,F1(q[0][1])+1.75,math.atan2(q[2][1],q[2][0]),.46,.46)
# no entry: for the lane that comes down in the north (photo), and for the way in only in the south
for r,s0 in((R[0],-3.9),(R[4],-1.72)): a,u,v=dirs(r,r.L-2.5);q=a-v*s0;spole(*q,float(r.y(r.L-2.5))+.1,1.5,'ind',math.atan2(u[1],u[0]),.6)
# notice boards and exit signs on the stair houses
for c in CORES:
    d=np.array([math.cos(c['a']),math.sin(c['a'])]);v=np.array([-d[1],d[0]]);y=fy(c['lev'],c['c'][1]);board('exit',c['c']+d*1.67,y+2.68,c['a'],.5,.25)
    for s in(1,-1): board('note',c['c']+v*1.645*s+d*1.1,y+1.45,c['a']+s*math.pi/2,.62,.88)
# hanging signs: green on foot, red for cars
def hung(c,a,y,ks,w,h): # back to back, with two rods
    f=np.array([math.cos(a),math.sin(a)]);v=np.array([-f[1],f[0]]);c=np.array(c,float)
    for k,s in zip(ks,(1,-1)): board(k,c+f*.02*s,y,a if s>0 else a+math.pi,w,h)
    bar(c-v*(w/2-.005),y-h/2+.005,c+v*(w/2-.005),y-h/2+.005,.03,h-.01,(60,62,64),3,'')
    for s in(1,-1): pole(*(c+v*s*w*.38),y+h/2,y+.55,.015,(90,90,90),3,'')
CITY={'14','15','16','17','18','19','20','21','22'};TT=lambda s:' '.join(w.capitalize() if w not in('B.','/') else w for w in s.split()).replace('Skt.','Skt.')
taken=[]
for q in CORES+[{'k':r.nm[2:],'lev':1,'c':np.array(r.l.coords[-1]),'a':0} for r in STEPS]:
    lev=q['lev'];best=None
    for l in(ROAD1 if lev==1 else ROAD2):
        s=l.project(Point(q['c']))
        for ds in(0,3,-3,6,-6,9,-9):
            if not 2<s+ds<l.length-2: continue
            x,n,a=along(l,s+ds);p=np.array([x,n]);D=np.hypot(*(p-q['c']))
            if D<22 and all(np.hypot(*(p-t))>5 for t in taken) and(M1 if lev==1 else M2).buffer(-1).contains(Point(p)) and not any(r.part(0,r.L,1.5).contains(Point(p)) for r in R+RI) and min(np.hypot(x-c[0],n-c[1]) for c in(N1,S1))>4.5 and(best is None or D<best[0]): best=(D,p,a)
    if best is None: continue
    D,p,a=best;taken.append(p);f=np.array([math.cos(a),math.sin(a)]);z=q['c']-p;side=f[0]*z[1]-f[1]*z[0];nmz=TT(NAMES[q['k']]);t2=('City / '+nmz) if q['k'] in CITY else 'P-'+q['k']+'  '+nmz
    hung(p,a,fy(lev,p[1])+2.285,['h|g|Udgang|'+t2+'|'+('R' if side>0 else 'L'),'h|g|Udgang|'+t2+'|'+('L' if side>0 else 'R')],1.75,.37)
# pipes, a cable tray and fans along the lanes
for lev,rd,po in((1,ROAD1,M1),(2,ROAD2,M2)):
    ok=po.buffer(-.7).difference(unary_union([q['sq'].buffer(.3) for q in CORES if q['lev']==lev]+[r.part(0,r.L,1) for r in(STEPS+R if lev==1 else RI)]))
    for l in rd:
        for off,kind in((2.7,0),(2.95,1),(-2.8,2)):
            g_=l.parallel_offset(abs(off),'left' if off>0 else 'right').simplify(.05)
            for q in(list(g_.geoms) if hasattr(g_,'geoms') else [g_]):
                q=q.intersection(ok)
                for e in(list(q.geoms) if hasattr(q,'geoms') else [q]):
                    if e.geom_type!='LineString' or e.length<4: continue
                    cc=list(e.coords)
                    for a,b in zip(cc,cc[1:]):
                        if np.hypot(b[0]-a[0],b[1]-a[1])<.15: continue
                        if kind==2: bar(a,fy(lev,a[1])+2.335,b,fy(lev,b[1])+2.335,.22,.05,(120,120,116),3,'',False)
                        else: cyl(a,b,fy(lev,a[1])+2.36,fy(lev,b[1])+2.36,.045 if kind==0 else .03,(150,149,144) if kind==0 else (112,110,106),3,6)
        for s in np.arange(18,l.length-8,46):
            x,n,a=along(l,s);f=np.array([math.cos(a),math.sin(a)]);v=np.array([-f[1],f[0]]);c=np.array([x,n])-v*3.75
            if ok.contains(LineString([c-f*1.3,c+f*1.3]).buffer(.3)): y=fy(lev,n)+2.44;cyl(c-f*1.15,c+f*1.15,y,y,.235,(186,186,180),3,16);[cyl(c+f*t,c+f*(t+.07),y,y,.25,(120,121,120),3,16) for t in(-1.0,-.03,.93)]
        for s in np.arange(9,l.length-5,31): # covers in the floor and flat strips across
            x,n,a=along(l,s);v=np.array([-math.sin(a),math.cos(a)]);f=np.array([math.cos(a),math.sin(a)]);p=np.array([x,n])+v*1.2
            if po.buffer(-1).contains(Point(p)): flat(Point(p).buffer(.34,quad_segs=5),lambda u_,w_:fy(lev,w_)+.007,(70,70,68),4)
            q=np.array([x,n])+f*9
            if ok.contains(Point(q).buffer(3)) and min(np.hypot(q[0]-c[0],q[1]-c[1]) for c in(N1,S1))>12: flat(LineString([q-v*2.9,q+v*2.9]).buffer(.11,cap_style='flat').intersection(po),lambda u_,w_:fy(lev,w_)+.012,(66,62,58),4)
# a small black plate with the number of the bay on the columns (numbers ESTIMATED: counted through)
for lev,B in((1,B1),(2,B2)):
    for i,(p,c,uu,vv,k) in enumerate(B):
        if k%3: continue
        q=c-uu*1.5+vv*1.7
        if any(abs(q[0]-o[0])+abs(q[1]-o[1])<.01 for o in COL[lev]): board('n|'+str((1 if lev==1 else 601)+i),q+vv*.3,fy(lev,q[1])+1.58,math.atan2(vv[1],vv[0]),.17,.11)
RK=lambda t:'h|r|'+(t.replace('UDKØRSEL','Udkørsel').replace('NORD','Nord').replace('VEST','Vest').replace('SYD','Syd').replace('ØST','Øst') if 'UDK' in t else 'Parkering|'+t.title().replace('  ',' / '))+('|' if 'UDK' in t else '')+'|U'
for x,y,n,a,ta,tb in RS_: hung((x,n),a,y+.005,[RK(ta),RK(tb)],1.9,.37)
# ---------- file ----------
head={'org':[OX,ON_],'ext':[X0_,N0_,X1_,N1_],'cell':S,'w':W_,'h':H_,'lw':LW,'lh':LH,'drop':DROP,'ceil':BEAM,'hs':[H1N,H1S],'cuts':cuts,'cast':CAST,'port':PORT,'lifts':lifts,'signs':SG,'cars':cars,'names':NAMES,'yel':sorted(YEL),
  'bays':[[[round(float(c),1) for q in list(p.exterior.coords)[:4] for c in q] for p,*_ in B] for B in(B1,B2)],'poly':[[[round(float(c),1) for q in p.exterior.coords for c in q] for p in polys(unary_union([M1]+[r.part(0,r.L) for r in R]) if l==0 else M2)] for l in(0,1)],'bd':BD,'rail':RAIL,'gate':GATE,'band':[[round(float(c),1) for q in p.exterior.coords for c in q] for p in polys(BAND)],
  'stair':[[r.nm,NAMES[r.nm[2:]],*[round(float(c),2) for q in r.l.coords for c in q]] for r in STEPS],'rampl':[[r.nm,r.w,r.op,*[round(float(c),2) for q in r.l.coords for c in q]] for r in R+RI],'road':[[round(float(c),1) for q in l.coords for c in q] for l in ROAD1+ROAD2],'grp':[],'n':len(B1)+len(B2)}
blob=bytearray()
def add(b):
    while len(blob)%4: blob.append(0)
    o=len(blob);blob.extend(b);return o
def dl(a): a=a.astype(np.int32);d=np.diff(a,axis=0,prepend=0*a[:1]);return d
for k,G_ in g.items():
    V=np.array(G_.v,float);q=np.c_[(V[:,0]-OX)*100,V[:,1]*100,-(V[:,2]-ON_)*100].round().astype(np.int32);C=np.c_[np.array(G_.c),np.array(G_.k)].astype(np.uint8);F=np.array(G_.f,np.int32)
    K=np.c_[q,C];U,inv=np.unique(K,axis=0,return_inverse=True);F=inv.reshape(-1)[F];F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]
    od=np.full(len(U),-1);c=0
    idx=F.reshape(-1);first=np.unique(idx,return_index=True);order=first[0][np.argsort(first[1])];od[order]=np.arange(len(order));U=U[order];F=od[F]
    head['grp'].append({'k':k,'v':len(U),'t':len(F),'p':add(dl(U[:,:3]).astype(np.int16).T.tobytes()),'c':add(U[:,3:].astype(np.uint8).T.tobytes()),'i':add(dl(F.reshape(-1)).astype(np.int32).tobytes())});print('group',k,len(U),'points',len(F),'triangles')
head['code']=[add(C.tobytes()) for C in(C0,C1,C2)]
head['hgt']=[add(np.diff((Y*100).round().astype(np.int32),axis=1,prepend=0).astype(np.int16).tobytes()) for Y in(Y1,Y2)]
head['lm']=[[add(np.diff(c.astype(np.int16),axis=1,prepend=0).astype(np.uint8).tobytes()) for c in L] for L in LM]
j=json.dumps(head,ensure_ascii=False,separators=(',',':'),default=float).encode();j+=b' '*(-len(j)%4);os.makedirs(os.path.join(BASE,'web/garage'),exist_ok=True);os.makedirs(os.path.join(BASE,'out'),exist_ok=True)
z=gzip.compress(np.array([len(j)],np.uint32).tobytes()+j+bytes(blob),9);open(os.path.join(BASE,'web/garage/garage.glz'),'wb').write(z);print('file',round(len(z)/1024),'kB')
# a picture of the plan for checking
from PIL import Image
pal=np.array([[40,40,44],[225,225,225],[90,160,255],[255,140,60],[150,255,150],[250,250,240],[255,60,200]],np.uint8);Image.fromarray(np.concatenate([pal[C1][::-2,::2],pal[C2][::-2,::2],pal[C0][::-2,::2]],1)).save(os.path.join(BASE,'pic/codes.png'))

import heapq
def plan(C,a,b,walk=False):
    f=(C==1)|(C==4)|(C==3);d=distance_transform_edt(f)[::2,::2]*S;h,w=d.shape;I=lambda p:(int((p[1]-N0_)/S/2),int((p[0]-X0_)/S/2));A_,B_=I(a),I(b);Q=[(0,A_)];D={A_:0};K={};lim=1.2
    while Q:
        c,q=heapq.heappop(Q)
        if q==B_: break
        if c>D[q]: continue
        for i in(-1,0,1):
            for j in(-1,0,1):
                r=(q[0]+i,q[1]+j)
                if(i or j) and 0<=r[0]<h and 0<=r[1]<w and (d[r]>lim or abs(r[0]-B_[0])+abs(r[1]-B_[1])<5 or abs(r[0]-A_[0])+abs(r[1]-A_[1])<5):
                    e=c+math.hypot(i,j)*(1+6*max(0,2.6-d[r])**2)
                    if e<D.get(r,1e9): D[r]=e;K[r]=q;heapq.heappush(Q,(e,r))
    if B_ not in K: print('no way',a,b);return [a,b]
    o=[B_]
    while o[-1]!=A_: o.append(K[o[-1]])
    o=np.array(o[::-1],float)*S*2+[N0_+.25,X0_+.25];o=np.c_[o[:,1],o[:,0]];k=np.ones(9)/9
    if len(o)>12: o[4:-4]=np.c_[np.convolve(o[:,0],k,'valid'),np.convolve(o[:,1],k,'valid')]
    return [tuple(q) for q in o[::3]]+[tuple(b)]
def ext(r,ln=7): a,b=np.array(r.l.coords[0]),np.array(r.l.coords[1]);return tuple(a+(a-b)/np.hypot(*(a-b))*ln)
def wide(r,sd,far):
    a=np.array(r.l.coords[-1]);b=np.array(r.l.coords[-2]);q=(a-b)/np.hypot(*(a-b));n=np.array([-q[1],q[0]])*sd;o=[tuple(a+q*3.2+q*4.4*math.sin(t)+n*4.4*(1-math.cos(t))) for t in np.arange(0,2.4 if sd<0 else 1.5,.25)];return o+plan(C2,o[-1],far)
def smooth(p):
    l=LineString(p);d=np.arange(0,l.length,.5);o=np.array([l.interpolate(t).coords[0] for t in d]);e=np.pad(o,((8,8),(0,0)),'edge');k=np.exp(-(np.arange(-8,9)/2.6)**2);k/=k.sum();o=np.c_[np.convolve(e[:,0],k,'valid'),np.convolve(e[:,1],k,'valid')];return [p[0]]+[tuple(q) for q in o[3:-3]]+[p[-1]]
RT=[];nm={r.nm:r for r in R+RI}
def inn(r): return [ext(r)]+[r.l.interpolate(t).coords[0] for t in np.arange(0,r.L,2)]+[r.l.coords[-1]]
def out(r): return inn(r)[::-1]
for a,b in(('NORD','VEST'),('VEST','ØST'),('ØST','SYD UD'),('SYD IND','SYDVEST'),('SYDVEST','NORD')): RT.append([a+' > '+b,0,inn(nm[a])+plan(C1,nm[a].l.coords[-1],nm[b].l.coords[-1])+out(nm[b])])
for k,far,a in(('S-2',(994,98),(1040,30)),('E-2',(1100,432),(1140,428))):
    _d=distance_transform_edt(C2==1)*S;_m=_d*(np.hypot(gx-far[0],gn-far[1])<12);_i=np.unravel_index(_m.argmax(),_m.shape);far=(float(gx[_i]),float(gn[_i])) # the most open spot near by
    r=nm[k];RT.append([k,1,plan(C1,a,ext(r,2 if k=='S-2' else 5.5))+[r.l.coords[0]]+inn(r)[1:]+wide(r,-1 if k=='S-2' else 1,far)])
for r in STEPS: RT.append([r.nm,0,[ext(r,2.3),*r.l.coords,ext(Ramp('',r.l.coords[::-1],1,[],0),1.4)]])
RT=[[a,b,smooth(p)] if not a.startswith('P-') else [a,b,p] for a,b,p in RT]
json.dump([[a,b,[[round(float(x),2),round(float(-n),2)] for x,n in p]] for a,b,p in RT],open(os.path.join(BASE,'out/routes.json'),'w'))
