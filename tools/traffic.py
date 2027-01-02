"""Traffic data for the moving people, cyclists and cars: where kerbs, cycle tracks and pavements are beside each street, a network of walking lines with
crossings, and the junctions with stop lines, signal groups and who gives way. Everything is measured in the finished map (world.glz, class.glz) and read from OpenStreetMap.
python tools/traffic.py [data folder] [out file]    run again after every build: the numbers of the streets must match world.glz"""
import json,gzip,sys,os,math,collections,numpy as np,shapely,time
from shapely.geometry import LineString,Point,MultiLineString
from shapely.ops import unary_union,linemerge,substring
from shapely.strtree import STRtree
from common import load_osm,ROOT
D=sys.argv[1] if len(sys.argv)>1 else os.path.join(ROOT,'web','data');OUT=sys.argv[2] if len(sys.argv)>2 else os.path.join(D,'traffic.json')
DRV={'tertiary':3,'secondary':4,'residential':2,'unclassified':2,'living_street':1,'tertiary_link':3,'secondary_link':4}
T0=time.time();w=json.loads(gzip.open(D+'/world.glz').read());c=np.frombuffer(gzip.open(D+'/class.glz').read(),np.uint8);ni,nj=w['ni'],w['nj'];I=np.full((nj*256,ni*256),9,np.uint8)
for q,k in enumerate(w['tiles']):
    i,j=map(int,k.split('_'));I[j*256:(j+1)*256,i*256:(i+1)*256]=c[q*65536:(q+1)*65536].reshape(256,256)[::-1]
x0,x1,n0,n1=w['extent'];P=np.array(w['pts'],float);P[:,1]*=-1 # from here on x east, n north
cl,li=I&15,I>>6;SOL=(cl==9)|(cl==12)|(cl==8);ROAD=(li==0)&(cl!=9)&(cl!=8);CYC=(cl==3);PAVE=~ROAD&~CYC&np.isin(cl,(1,2,4,5,6,7));K=np.where(ROAD,1,np.where(CYC,2,np.where(cl==8,5,np.where(SOL,4,np.where(PAVE,3,0))))).astype(np.uint8)
# 0 grass 1 carriageway 2 cycle track 3 pavement 4 wall, post 5 water (a walking line over it is a bridge)
def kd(x,n):
    i=((np.asarray(x)-x0)*2).astype(int);j=((np.asarray(n)-n0)*2).astype(int);ok=(i>=0)&(j>=0)&(i<K.shape[1])&(j<K.shape[0]);return np.where(ok,K[np.clip(j,0,K.shape[0]-1),np.clip(i,0,K.shape[1]-1)],4)
ways=w['ways'];drv=[i for i,y in enumerate(ways) if y['h'] in DRV and not y.get('u')]
OFF=np.arange(0,15,.25)
def scan(p,nr):
    """from the middle of the street outwards: kerb, middle of the cycle track, middle of the pavement and its half width"""
    k=kd(p[0]+nr[0]*OFF,p[1]+nr[1]*OFF);i=np.argmax((k!=1)&~((k==4)&(OFF<2)))
    if k[i]==1 or i==0: return None
    kb=OFF[i];cy=pv=hw=0;j=i;u=0
    while j<len(OFF) and OFF[j]<kb+7.5:
        if k[j]==2 and not cy:
            a=j
            while j<len(OFF) and k[j]==2: j+=1
            if (j-a)*.25>=.9 and OFF[a]<kb+3.2: cy=(OFF[a]+OFF[min(j-1,a+10)])/2;
            continue
        if k[j]==3:
            a=j
            while j<len(OFF) and k[j]==3: j+=1
            if (j-a)*.25>=.9: wd=min((j-a)*.25,3.4);pv=OFF[a]+wd/2;hw=wd/2;break
            continue
        if k[j]==1: break
        j+=1
    return kb,cy,pv,hw
side=[0]*len(ways);lines=[]
for wi in drv:
    y=ways[wi];q=P[y['p']];L=LineString(q);acc=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))];S=np.arange(1,max(L.length,2),2.);R=[[],[]]
    for s in S:
        i=min(max(np.searchsorted(acc,s)-1,0),len(q)-2);d=(q[i+1]-q[i])/max(acc[i+1]-acc[i],1e-6);p=q[i]+d*(s-acc[i])
        for k,sg in enumerate((1,-1)): R[k].append(scan(p,(d[1]*sg,-d[0]*sg))) # right, left
    md=[[np.median([r[m] for r in R[k] if r and (m==0 or r[m]>0)] or [0]) for m in range(3)] for k in(0,1)];rows=[]
    for i in range(len(q)-1):
        o=[]
        for k in(0,1):
            v=[r for s,r in zip(S,R[k]) if r and acc[i]-3<=s<=acc[i+1]+3];kb=np.median([r[0] for r in v]) if v else md[k][0] or y['w']/2;kb=min(kb,(md[k][0] or kb)*1.5+.5);cs=[r[1] for r in v if r[1]];cy=np.median(cs) if len(cs)*2>=max(1,len(v)) and cs else (md[k][1] if not v else 0)
            o+=[round(float(kb)*10),round(float(cy)*10)]
        rows.append(o)
    side[wi]=[v for r in rows for v in r]
    for k,sg in enumerate((1,-1)): # the walking line on this side
        pv=np.array([r[2] if r else 0 for r in R[k]]);ok=pv>0
        if ok.sum()<2: continue
        for i in np.where(ok)[0]:
            n_=[pv[j] for j in range(max(0,i-3),min(len(pv),i+4)) if ok[j]]
            if abs(pv[i]-np.median(n_))>1.2: pv[i]=np.median(n_)
        idx=np.where(ok)[0];runs=[[idx[0]]]
        for a,b in zip(idx,idx[1:]):
            g=(b-a)*2
            if g>2 and (g>34 or abs(pv[a]-pv[b])>3): runs.append([])
            runs[-1].append(b)
        for r in runs:
            if len(r)<2: continue
            s=S[r];v=pv[r]
            if s[0]<15: s=np.r_[0,s];v=np.r_[v[0],v]
            if L.length-s[-1]<15: s=np.r_[s,L.length];v=np.r_[v,v[-1]]
            sm=np.arange(s[0],s[-1]+.1,3.);sm=np.r_[sm,s[-1]] if s[-1]-sm[-1]>.5 else sm;vv=np.interp(sm,s,v);vv=np.convolve(np.pad(vv,1,mode='edge'),[.25,.5,.25],'valid');pts=[]
            for a,b in zip(sm,vv):
                i=min(max(np.searchsorted(acc,a)-1,0),len(q)-2);d=(q[i+1]-q[i])/max(acc[i+1]-acc[i],1e-6);z=q[i]+d*(a-acc[i]);pts.append((z[0]+d[1]*sg*b,z[1]-d[0]*sg*b))
            g=LineString(pts).simplify(.12)
            if g.length>4: lines.append(g)
nside=len(lines);foot=[]
for y in ways:
    if y['h'] in('footway','path','pedestrian','steps') and not y.get('u'): foot.append(LineString(P[y['p']]))
# ---- streets as a graph
nb=collections.defaultdict(list) # node -> (other node, way, segment, direction)
for wi in drv:
    p=ways[wi]['p']
    for i,(a,b) in enumerate(zip(p,p[1:])):
        if a!=b: nb[a].append((b,wi,i,1));nb[b].append((a,wi,i,-1))
ok=lambda wi,dr:not(ways[wi]['o']==1 and dr<0 or ways[wi]['o']==-1 and dr>0)
jn={n for n,l in nb.items() if len(l)>2};osm=[o for o in load_osm() if 'p' in o]
segs=[];sid=[]
for wi in drv:
    for i,(a,b) in enumerate(zip(ways[wi]['p'],ways[wi]['p'][1:])):
        if a!=b: segs.append(LineString([P[a],P[b]]));sid.append((wi,i,a,b))
st=STRtree(segs)
def onway(p,r=.8):
    q=Point(p);i=st.nearest(q);return (i,segs[i].project(q)) if segs[i].distance(q)<r else None
SG=[];GW={};CR=[]
for o in osm:
    h=o['t'].get('highway')
    if h not in('traffic_signals','give_way','stop','crossing'): continue
    f=onway(o['p'])
    if not f: continue
    i,t=f
    if h=='crossing': CR.append((np.array(o['p']),i,t,2 if o['t'].get('crossing')=='traffic_signals' or o['t'].get('crossing:signals')=='yes' else 1 if o['t'].get('crossing') in('marked','zebra','uncontrolled') or o['t'].get('crossing:markings') in('zebra','yes') else 0))
    elif h=='traffic_signals': SG.append((np.array(o['p']),i,t))
    else: GW.setdefault(i,[]).append((t,-1 if o['t'].get('direction')=='backward' else 1,np.array(o['p'])))
# ---- crossings across the street where the map has one and no footway runs over it
ft=STRtree(foot);extra=[]
def across(p,i,r=9):
    a,b=np.array(segs[i].coords);d=(b-a)/segs[i].length;v=[scan(p,(d[1]*s,-d[0]*s)) for s in(1,-1)]
    if not all(v) or not v[0][2] or not v[1][2]: return None
    return LineString([p+np.array([d[1],-d[0]])*(v[0][2]+.25),p-np.array([d[1],-d[0]])*(v[1][2]+.25)])
for p,i,t,k in CR:
    if any(foot[j].distance(Point(p))<2.5 and abs(foot[j].intersection(Point(p).buffer(6)).length)>7 for j in ft.query(Point(p).buffer(3))): continue
    l=across(p,i)
    if l is not None and l.length<32: extra.append(l)
# small streets may also be crossed near the corner
for n in jn:
    for b,wi,i,dr in nb[n]:
        if DRV[ways[wi]['h']]>2: continue
        d=P[b]-P[n];L=np.hypot(*d);d/=max(L,1e-6);k=next(j for j,s in enumerate(sid) if s[0]==wi and s[1]==i) if 0 else None
        for s in np.arange(5,min(L-1,20),1.):
            p=P[n]+d*s;v=[scan(p,(d[1]*g,-d[0]*g)) for g in(1,-1)]
            if all(v) and v[0][2] and v[1][2] and v[0][0]+v[1][0]<ways[wi]['w']*1.35+.5:
                p=p+d*1.5;extra.append(LineString([p+np.array([d[1],-d[0]])*(v[0][2]+.25),p-np.array([d[1],-d[0]])*(v[1][2]+.25)]));break
# ---- one network of walking lines
L0=lines+foot+extra;tr=STRtree(L0);ln=[]
for i,l in enumerate(L0[:nside+len(foot)]): # loose ends to the nearest line
    for e in(0,-1):
        p=Point(l.coords[e]);best=None
        for j in tr.query(p.buffer(4.5)):
            if j==i: continue
            dd=L0[j].distance(p)
            if dd<.02: best=None;break
            if dd<4.5 and (best is None or dd<best[0]): best=(dd,j)
        if best: q=L0[best[1]].interpolate(L0[best[1]].project(p));ln.append(LineString([p,q]))
U_=unary_union([shapely.set_precision(g,.05) for g in L0+ln if g.length>.1]);M=linemerge(U_);M=list(M.geoms) if hasattr(M,'geoms') else [M];print('lines',nside,len(foot),len(extra),'merged',len(M),round(time.time()-T0),'s')
key=lambda p:(round(p[0],2),round(p[1],2));E=[]
way_dir=lambda p:(lambda i:(np.diff(np.array(segs[i].coords),axis=0)[0]/segs[i].length,i,segs[i].distance(Point(p))))(st.nearest(Point(p)))
for l in M:
    n=max(2,int(l.length/.4)+1);s=np.linspace(0,l.length,n);xy=shapely.get_coordinates(shapely.line_interpolate_point(l,s));k=kd(xy[:,0],xy[:,1]);f=(k==1)|(k==2)
    # post or tree on the line: small gaps are fine
    cuts=[];i=0
    while i<n:
        if f[i]:
            a=i
            while i+1<n and f[i+1:i+4].any(): i+=1+int(np.argmax(f[i+1:i+4]))
            cuts.append([max(0,s[a]-.55),min(l.length,s[i]+.55)])
        i+=1
    c2=[]
    for c_ in cuts:
        if c2 and c_[0]-c2[-1][1]<1.2: c2[-1][1]=c_[1]
        else: c2.append(c_)
    pos=0
    for a,b in c2:
        if a>pos+.05: E.append([substring(l,pos,a),0])
        else: a=pos
        if l.length-b<.1: b=l.length
        E.append([substring(l,a,b),1]);pos=b
    if l.length-pos>.05: E.append([substring(l,pos,l.length),0])
def good(g,x):
    n=max(2,int(g.length/.4)+1);xy=shapely.get_coordinates(shapely.line_interpolate_point(g,np.linspace(0,g.length,n)));k=kd(xy[:,0],xy[:,1]);so=k==4;r=m=0
    for v in so: r=r+1 if v else 0;m=max(m,r)
    if m*.4>2.2: return False
    if x:
        if g.length>30: return False
        a,b=np.array(g.coords[0]),np.array(g.coords[-1]);d=b-a;Ld=np.hypot(*d)
        if g.length>1.2 and Ld<g.length*.8: return False
        u,i,ds=way_dir((a+b)/2)
        if ds<12 and Ld>2.5 and abs(u[0]*d[1]-u[1]*d[0])/Ld<.6: return False
    return True
E=[e for e in E if e[1] or good(*e)]
# a wall, hedge or post on the line: is there room beside it? If not, the line is cut there
NEED=[] # places where people must step aside: point, how far to the right (or left, negative)
def passable(g,x):
    n=max(2,int(g.length/.25)+1);s_=np.linspace(0,g.length,n);xy=shapely.get_coordinates(shapely.line_interpolate_point(g,s_));k=kd(xy[:,0],xy[:,1])
    if not (k==4).any(): return [g]
    d=np.gradient(xy,axis=0);d/=np.maximum(np.hypot(*d.T)[:,None],1e-6);cut=[]
    for i in np.where(k==4)[0]:
        for o in(.5,-.5,.8,-.8,1.1,-1.1,1.4,-1.4,1.7,-1.7):
            q=xy[i]+np.array([d[i][1],-d[i][0]])*o;t=np.array([q+d[i]*a for a in(-.4,0,.4)]+[q+np.array([d[i][1],-d[i][0]])*.15*np.sign(o)]);kk=kd(t[:,0],t[:,1])
            if not np.isin(kk,(4,5) if x else (1,2,4,5)).any(): NEED.append((*xy[i],o));break
        else: cut.append(s_[i])
    if not cut: return [g]
    if x: return []
    out=[];a=0
    for c_ in cut:
        if c_-.5>a+.3: out.append(substring(g,a,c_-.5))
        a=max(a,c_+.5)
    if g.length-a>.3: out.append(substring(g,a,g.length))
    return out
n0_=len(E);E=[[g,x] for g0,x in E for g in passable(g0,x)];print('pieces',n0_,'after cutting at walls',len(E))
# pieces of one crossing that meet out in the street belong together
def joinx():
    global E
    wk={key(p) for g,x in E if not x for p in(g.coords[0],g.coords[-1])};X_=[g for g,x in E if x];d=collections.defaultdict(list)
    for i,g in enumerate(X_):
        for p in(g.coords[0],g.coords[-1]): d[key(p)].append(i)
    for k,l in list(d.items()):
        l=list(set(l))
        if k in wk or len(l)!=2: continue
        i,j=l;a,b=X_[i],X_[j]
        if a is None or b is None or i==j: continue
        m=linemerge([a,b])
        if m.geom_type!='LineString': continue
        X_[i]=m;X_[j]=None
        for v in d.values():
            for q,t in enumerate(v):
                if t==j: v[q]=i
    E=[e for e in E if not e[1]]+[[g,1] for g in X_ if g is not None]
joinx()
def deg():
    d=collections.Counter()
    for g,_ in E: d[key(g.coords[0])]+=1;d[key(g.coords[-1])]+=1
    return d
for _ in range(6): # stubs out in the street and short loose ends
    d=deg();m=len(E);E=[e for e in E if not((e[1] or e[0].length<5) and (d[key(e[0].coords[0])]==1 or d[key(e[0].coords[-1])]==1))]
    if len(E)==m: break
joinx();E=[e for e in E if good(*e)]
for _ in range(4):
    d=deg();E=[e for e in E if not(e[1] and (d[key(e[0].coords[0])]==1 or d[key(e[0].coords[-1])]==1))]
for _ in range(12):
    d=deg();m=len(E);E=[e for e in E if not(e[0].length<16 and (d[key(e[0].coords[0])]==1 or d[key(e[0].coords[-1])]==1))]
    if len(E)==m: break
# merge plain pieces that meet two and two, then keep only networks of some size
W0=[g for g,x in E if not x];X0=[g for g,x in E if x];xe={key(p) for g in X0 for p in(g.coords[0],g.coords[-1])}
mg=linemerge(unary_union(W0));mg=list(mg.geoms) if hasattr(mg,'geoms') else [mg];E=[]
for g in mg: # a crossing may begin in the middle of a merged line
    co=list(g.coords);a=0
    for i in range(1,len(co)):
        if i==len(co)-1 or key(co[i]) in xe: E.append([LineString(co[a:i+1]),0]);a=i
E+=[[g,1] for g in X0];par={}
def find(a):
    while par.setdefault(a,a)!=a: par[a]=par[par[a]];a=par[a]
    return a
for g,_ in E: par[find(key(g.coords[0]))]=find(key(g.coords[-1]))
tot=collections.Counter()
for g,_ in E: tot[find(key(g.coords[0]))]+=g.length
E=[e for e in E if tot[find(key(e[0].coords[0]))]>70];print('walking lines',len(E),'km',round(sum(g.length for g,_ in E)/1000,1),'crossings',sum(x for _,x in E))
# ---- signals: nodes where streets meet with signals near, in groups
def down(i,t,dr): # first junction along the street, and how far
    wi,si,a,b=sid[i];n,pv=(b,a) if dr>0 else (a,b);L=segs[i].length;s=L-t if dr>0 else t
    for _ in range(40):
        if n in jn: return n,s
        nx=[q for q in nb[n] if q[0]!=pv]
        if not nx or s>60: return None,s
        s+=np.hypot(*(P[nx[0][0]]-P[n]));pv,n=n,nx[0][0]
    return None,s
sn={};mid=[]
for p,i,t in SG:
    wi,si,a,b=sid[i];hit=False
    for dr in(1,-1):
        if not ok(wi,dr): continue
        nd=b if dr>0 else a
        if np.hypot(*(P[nd]-p))<.5 and nd in jn: sn.setdefault(nd,1);hit=True;continue
        n,s=down(i,t,dr)
        if n is not None and s<42: sn.setdefault(n,1);hit=True
    if not hit: mid.append((p,i,t))
S0=list(sn)
for n in jn:
    if n not in sn and any(np.hypot(*(P[n]-P[m]))<24 for m in S0): sn[n]=1
S_=list(sn);par={}
for a in range(len(S_)):
    for b in range(a): 
        if np.hypot(*(P[S_[a]]-P[S_[b]]))<34: par[find(S_[a])]=find(S_[b])
cl_=collections.defaultdict(list)
for n in S_: cl_[find(n)].append(n)
J=[];arms=[] # arm: way, segment, direction, metres along the street piece in that direction, junction, group / rank
mouth={}
def mouthd(n,wi,i,dr,b): # from the junction back along the arm: where the street has its normal width again
    d=P[b]-P[n];L=np.hypot(*d);d/=L
    for s in np.arange(2.5,min(L-.5,22),.5):
        v=[scan(P[n]+d*s,(d[1]*g,-d[0]*g)) for g in(1,-1)]
        if all(v) and v[0][0]+v[1][0]<ways[wi]['w']*1.3+.6: return s+.8
    return min(L*.6,9)
def upstream(n,b,wi,i,dr0): # pieces of the arm from the junction outwards: (way,seg,direction of travel towards n,length)
    out=[];pv,cu=n,b;q=(wi,i,-dr0);tot=0
    while 1:
        L=np.hypot(*(P[cu]-P[pv]));out.append((*q,L,tot));tot+=L
        if cu in jn or tot>45: return out,cu
        nx=[r for r in nb[cu] if r[0]!=pv]
        if not nx: return out,cu
        b2,w2,i2,d2=nx[0];q=(w2,i2,-d2);pv,cu=cu,b2
sgat=collections.defaultdict(list)
for p,i,t in SG: sgat[sid[i][:2]].append(t)
crat=collections.defaultdict(list)
for p,i,t,k in CR: crat[sid[i][:2]].append((t,k))
def arm(n,b,wi,i,dr0,own,sig):
    pcs,end=upstream(n,b,wi,i,dr0)
    if end in own or not ok(wi,-dr0): return None
    for(w_,i_,dd,L,t0) in pcs:
        T=sgat[(w_,i_)] if sig else [g[0] for j_ in [next((k for k in st.query(Point(P[ways[w_]['p'][i_]])) if sid[k][:2]==(w_,i_)),None)] if j_ is not None for g in GW.get(j_,[]) if g[1]==dd]
        for t in T:
            s=t if dd>0 else L-t;back=t0+L-s
            if 2<back<42: return w_,i_,dd,max(.3,s-(0 if sig else .4)),1
    D=mouthd(n,wi,i,dr0,b)
    for(w_,i_,dd,L,t0) in pcs: # before the pedestrian crossing on the arm
        for t,k in crat[(w_,i_)]:
            s=t if dd>0 else L-t;back=t0+L-s
            if k and 2<back<22: D=max(D,back+2.6)
    for(w_,i_,dd,L,t0) in pcs:
        if t0+L>=D: return w_,i_,dd,max(.3,L-(D-t0)),0
    w_,i_,dd,L,t0=pcs[-1];return w_,i_,dd,.3,0
angd=lambda wi,i,dr:math.atan2(*((P[ways[wi]['p'][i+1]]-P[ways[wi]['p'][i]])*dr)[::-1])
ax=[]
for ns in cl_.values():
    own=set(ns);A=[]
    for n in ns:
        for b,wi,i,dr in nb[n]:
            r=arm(n,b,wi,i,dr,own,True)
            if r: A.append((r,DRV[ways[wi]['h']]*10+ways[wi]['w'],angd(r[0],r[1],r[2])))
    if not A: continue
    a0=max(A,key=lambda a:a[1])[2];cen=P[ns].mean(0);j=len(J);J.append([round(cen[0],1),round(-cen[1],1),1,round(max(np.hypot(*(P[n]-cen)) for n in ns)+9,1)]);ax.append(a0)
    J[-1].append(round(-a0,3))
    for r,_,a in A: arms.append([r[0],r[1],r[2],round(r[3],1),j,0 if abs(math.cos(a-a0))>.707 else 1])
# signals away from junctions, only for people crossing
mm=[(p,i,t) for p,i,t,k in CR if k==2]+mid;M2=[]
for p,i,t in mm:
    if any(np.hypot(p[0]-q[0],-p[1]-q[1])<q[3]+26 for q in J if q[2]==1): continue
    g=next((m for m in M2 if np.hypot(*(m[0][0]-p))<24),None)
    g.append((p,i,t)) if g else M2.append([(p,i,t)])
for g in M2:
    j=len(J);cen=np.mean([p for p,_,_ in g],0);J.append([round(cen[0],1),round(-cen[1],1),2,10]);wi,si,_,_=sid[g[0][1]];ax.append(angd(wi,si,1));J[-1].append(round(-ax[-1],3));seen=set()
    for p,i,t in g:
        wi,si,a,b=sid[i]
        for dr in(1,-1):
            if ok(wi,dr) and (wi,si,dr) not in seen: seen.add((wi,si,dr));s=t if dr>0 else segs[i].length-t;arms.append([wi,si,dr,round(max(.3,s-3.2),1),j,0])
nsig=len(J)
# ---- junctions without signals: who gives way. rank 0 main street, 1 gives way, 2 equal streets (from the right first)
taken={n for l in cl_.values() for n in l}
for n in jn-taken:
    A=[];
    for b,wi,i,dr in nb[n]:
        r=arm(n,b,wi,i,dr,(),False)
        if r: A.append((r,DRV[ways[wi]['h']]))
    if len(nb[n])<3 or not A: continue
    gw=any(r[4] for r,_ in A);top=max([DRV[ways[q[1]]['h']] for q in nb[n]]);j=len(J);eq=not gw and all((3 if DRV[ways[q[1]]['h']]>2 else DRV[ways[q[1]]['h']])==(3 if top>2 else top) for q in nb[n]) and top<3
    J.append([round(P[n][0],1),round(-P[n][1],1),0,8])
    for r,c_ in A: arms.append([r[0],r[1],r[2],round(r[3],1),j,1 if r[4] else 2 if eq else 0 if gw or min(c_,3)>=min(top,3) else 1])
# ---- write the walking network
SX=STRtree([Point(a[0],-a[1]) for a in J[:nsig]]);nid={};N=[];EO=[];XX=[]
allw=[(i,k,LineString([P[a],P[b]])) for i,y in enumerate(ways) if (y['h'] in DRV or y['h']=='cycleway') and not y.get('u') for k,(a,b) in enumerate(zip(y['p'],y['p'][1:])) if a!=b];at=STRtree([a[2] for a in allw])
def node(p):
    k=key(p)
    if k not in nid: nid[k]=len(N);N.append((round(p[0]*10),round(-p[1]*10)))
    return nid[k]
pw=[LineString(P[y['p']]) for y in ways if y['h']=='pedestrian'];pst=STRtree(pw) if pw else None;BU=[]
ntp=[Point(a[0],a[1]) for a in NEED];nt=STRtree(ntp) if NEED else None;crp=STRtree([Point(c_[0]) for c_ in CR]);kinds=collections.Counter()
for g,x in E:
    if g.length<.05: continue
    n=max(3,int(g.length/1.5));s=np.linspace(0,g.length,n);xy=shapely.get_coordinates(shapely.line_interpolate_point(g,s));d=np.gradient(xy,axis=0);d/=np.maximum(np.hypot(*d.T)[:,None],1e-6);h=[]
    for sg in(1,-1): # free width to the right and to the left
        v=[]
        for p,u in zip(xy,d):
            o=np.arange(0,4.6,.25);k=kd(p[0]+u[1]*sg*o,p[1]-u[0]*sg*o);k=np.where(k==5,4,k);k[0]=3 if k[0]==4 else k[0];bad=(k==4) if x else (k==4)|(k==1)|(k==2)|((k==0)&(k[0]!=0));bad[0]=False;v.append(o[np.argmax(bad)] if bad.any() else 4.5)
        h.append(round(float(np.clip(np.percentile(v,25)-.35,0,4 if not x else 1.3))*10))
    for i in nt.query(g.buffer(.1),predicate='intersects') if NEED else ():
        o_=NEED[i][2];a_=g.project(ntp[i]);p_=np.array(g.interpolate(max(0,a_-.2)).coords[0]);q_=np.array(g.interpolate(min(g.length,a_+.2)).coords[0]);h[0 if o_>0 else 1]=max(h[0 if o_>0 else 1],round(abs(o_)*10)) # step aside
    gs=g.simplify(.1);co=[v for p in gs.coords for v in(round(p[0]*10),round(-p[1]*10))];a,b=node(g.coords[0]),node(g.coords[-1]);e=[a,b,h[0],h[1],co[2:-2]]
    if x:
        m=g.interpolate(.5,normalized=True);hit=[];k=0;jx=-1;gr=0
        for q in at.query(g,predicate='intersects'):
            wi,si,l=allw[q];z=g.intersection(l);z=z if z.geom_type=='Point' else z.centroid;hit+=[wi,si,round(l.project(z)*10)]
        ci=[i for i in crp.query(g.buffer(5),predicate='intersects')];k=max([CR[i][3] for i in ci],default=0)
        if not hit and g.length>2 and (kd(*[np.array([v]) for v in(m.x,m.y)])[0] in(1,2)): # half a crossing, which ends before the middle of the street: the lane it crosses still has to know
            c_=np.array(g.coords);u0=c_[0]-c_[-1];u0/=max(np.hypot(*u0),1e-6);gx=LineString([c_[0]+u0*4,*c_,c_[-1]-u0*4]);seen=set()
            for q in at.query(gx,predicate='intersects'):
                wi,si,l=allw[q];z=gx.intersection(l);z=z if z.geom_type=='Point' else z.centroid;t_=np.array(l.coords[-1])-np.array(l.coords[0]);t_/=max(np.hypot(*t_),1e-6)
                if abs(t_@u0)<.5 and ways[wi]['h']!='cycleway' and wi not in seen: seen.add(wi);hit+=[wi,si,round(l.project(z)*10)]
        if hit: # a zebra right at a signal junction follows its lights, one farther off is a zebra of its own
            near=[j for j in range(nsig) if np.hypot(m.x-J[j][0],-m.y-J[j][1])<J[j][3]+(24 if k==2 else 3 if k==1 else 14)]
            if near:
                jx=min(near,key=lambda j:np.hypot(m.x-J[j][0],-m.y-J[j][1]));wa=ways[hit[0]];a_=angd(hit[0],hit[1],1)
                if all(ways[hit[q]]['h']=='cycleway' for q in range(0,len(hit),3)): jx=-1
                gr=0 if J[jx][2]==2 or abs(math.cos(a_-ax[jx]))>.707 else 1
        k=2 if jx>=0 else min(k,1);kinds[k]+=1;e.append(len(XX));XX.append([k,jx,gr,hit])
    if not x and pst is not None and pw[pst.nearest(g.interpolate(.5,normalized=True))].distance(g.interpolate(.5,normalized=True))<1: BU.append(len(EO))
    EO.append(e)
# ---- cycle paths of their own that cross a street: stop line before the kerb, with a signal or giving way
CX=[];drl=[a for a in allw if ways[a[0]]['h'] in DRV];dt_=STRtree([a[2] for a in drl])
for wi,y in enumerate(ways):
    if y['h']!='cycleway' or y.get('u'): continue
    q=P[y['p']];l=LineString(q);acc=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]
    if l.length<3: continue
    s=np.arange(0,l.length,.5);xy=shapely.get_coordinates(shapely.line_interpolate_point(l,s));f=kd(xy[:,0],xy[:,1])==1;i=0
    while i<len(s):
        if not f[i]: i+=1;continue
        a=i
        while i+1<len(s) and f[i+1:i+4].any(): i+=1+int(np.argmax(f[i+1:i+4]))
        b=i;i+=1;Ln=s[b]-s[a]
        if Ln<1.5 or Ln>34: continue
        g=substring(l,max(0,s[a]-1),min(l.length,s[b]+1));hit=[]
        for k in dt_.query(g,predicate='intersects'):
            z=g.intersection(drl[k][2]);hit+=[drl[k][0],drl[k][1],round(drl[k][2].project(z if z.geom_type=='Point' else z.centroid)*10)]
        if not hit: continue
        m=xy[(a+b)//2];near=[j for j in range(nsig) if np.hypot(m[0]-J[j][0],-m[1]-J[j][1])<J[j][3]+13];jx=-1;gr=0
        if near: jx=min(near,key=lambda j:np.hypot(m[0]-J[j][0],-m[1]-J[j][1]));d=xy[b]-xy[a];gr=1 if J[jx][2]==2 or abs(math.cos(math.atan2(d[1],d[0])-ax[jx]))<=.707 else 0
        xi=len(XX);XX.append([3,jx,gr,hit])
        for dr,at_ in((1,s[a]-.7),(-1,s[b]+.7)):
            if not(0<at_<l.length) or not ok(wi,dr): continue
            k=min(max(np.searchsorted(acc,at_)-1,0),len(q)-2);CX.append([wi,int(k),dr,round(float(at_-acc[k] if dr>0 else acc[k+1]-at_),1),xi,round(float(Ln),1)])
print('cycle paths across streets',len(CX))
# ---- poles: which signal and which group they show
PO=[]
for p in w['props'].get('signal',[]):
    j=min(range(nsig),key=lambda j:np.hypot(p[0]-J[j][0],p[2]-J[j][1]));PO.append([j,0 if J[j][2]==2 or abs(math.cos(p[3]-ax[j]))>.707 else 1])
# ---- bus stops: the street piece in the direction that has the stop on its right
BS=[]
for p in w['props'].get('busstop',[]):
    q=np.array([p[0],-p[2]]);best=None
    for i in st.query(Point(q).buffer(14)):
        wi,si,a,b=sid[i];t=segs[i].project(Point(q));z=np.array(segs[i].interpolate(t).coords[0]);ds=np.hypot(*(z-q));u=(P[b]-P[a])/segs[i].length;r=u[1]*(q-z)[0]-u[0]*(q-z)[1];dr=1 if r>0 else -1
        if ways[wi]['o'] and not ok(wi,dr): dr=-dr
        if best is None or ds<best[0]: best=(ds,wi,si,dr,t if dr>0 else segs[i].length-t)
    if best and best[0]<14: BS.append([best[1],best[2],best[3],round(best[4],1)])
o={'n':[len(w['pts']),len(ways),len(w['props'].get('signal',[]))],'side':side,'J':J,'nsig':nsig,'arm':arms,'N':[v for p in N for v in p],'E':EO,'X':XX,'busy':BU,'cx':CX,'pole':PO,'bus':BS}
json.dump(o,open(OUT,'w'),separators=(',',':'));print('junctions',len(J),'with signals',nsig,'arms',len(arms),'crossings plain/zebra/signal',dict(kinds),'poles',len(PO),'bus stops',len(BS),'KB',os.path.getsize(OUT)//1024,'gz',len(gzip.compress(open(OUT,'rb').read()))//1024,round(time.time()-T0),'s')
