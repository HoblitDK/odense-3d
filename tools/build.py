"""Full build: python tools/build.py  ->  web/data"""
import sys,os,gzip,time,json,collections,pickle,concurrent.futures as cf,traceback
import numpy as np
from common import *
import surfaces,buildings,props,ride,lod,bridges
from surfaces import Ground,tkey,cells
from buildings import Builder,protos
from meshio import Mesh,write_glb
OUT=os.path.join(ROOT,'web','data')
COL={'glass':(.25,.32,.36),'frame':(1,1,1)}
def setup():
    import yards,street,outlines,landmarks;osm=outlines.apply(load_osm());osm=osm+yards.objects(osm);osm=osm+street.objects(osm);import realthings;osm=realthings.objects(osm);g=Ground(osm);bl=buildings.load(osm,g);tr=STRtree([b.p for b in bl]);new,glog=ride.gateways(osm,g,lambda l:len(tr.query(l,predicate='intersects'))>0);bd=Builder(osm,g);have=unary_union(bd.passages);bd.passages+=ride.openings([l for l in new if not have.buffer(.5).contains(l)]);bd.glog=glog
    for l in bd.passages: # a gateway is only open in the detailed model
        for i in bd.tree.query(l,predicate='intersects'): bd.bs[i].gate=True
    buildings.photo_walls(bd)
    for b in bd.bs: # a wall read as nearly black was in the shade: dark, but with its material still to be seen
        if b.id not in landmarks.CUSTOM and getattr(b,'wc',None) is not None and np.mean(b.wc)<62: k=62-float(np.mean(b.wc));b.wc=tuple(float(v)+k*f for v,f in zip(b.wc,(1.06,1,.94)))
    o=[]
    for b in bd.bs: # the map says too few floors for the measured height: fill up, or all windows above would end in one row
        if b.L>1 and b.id not in landmarks.CUSTOM and b.style not in('shed','gartner') and not b.sacral and b.minh==0 and 2.3<b.fh<4.2:
            top=b.eave-b.g-b.fh*(b.L-2);k=round((top-b.fh)/b.fh)
            if top>max(5.2,1.7*b.fh) and k>0 and (b.L>2 or b.t.get('building') in('apartments','residential','office','hotel','dormitory')): b.L+=k;o.append((b.id,b.L,round(b.eave,1)))
    if o: print('floors added',len(o),o[:40],flush=True)
    return osm,g,bd
_s=None
def work(args):
    import landmarks
    """build all buildings in some tiles; returns merged meshes"""
    global _s
    keys,route,rides=args
    if _s is None: _s=setup()
    osm,g,bd=_s;rt=LineString(route).buffer(26);out={};rides=[LineString(c) for c in rides];rt_=STRtree(rides)
    bak=os.path.join(ROOT,'web','data','tiles')
    for k in keys:
        H,F,G=Mesh(),Mesh(),Mesh();WL=[];bd.win=[];bd.signs=[];errs=[]
        for b in bd.bs:
            if tkey(b.c)!=k: continue
            hero=b.hero or getattr(b,'gate',False) or b.p.intersects(rt)
            try:
                if hero:
                    w0=bd.win;bd.win=[];Q=Mesh();bd.build(b,Q,True);gp=[l for l in bd.passages if l.distance(b.p)<1.5];bd.win=w0+(ride.gate(b,Q,bd.win,gp) if gp else bd.win);ride.terraces(b,Q,[rides[i] for i in rt_.query(b.p.buffer(2.5),predicate='intersects')]);H.extend(Q)
                w,s=bd.win,bd.signs;bd.win,bd.signs=[],[];T=Mesh();bd.build(b,T,False);(F if hero else G).extend(T);bd.win,bd.signs=w,s
                if b.id in landmarks.CUSTOM and b.id not in landmarks.OPEN and b.id not in landmarks.SKIPB:
                    U=ride.drawn(g,b,T)
                    if U is not None: WL.append((b.id,U,U.area-b.p.area))
            except Exception: errs.append((b.id,traceback.format_exc()))
        # far copies: split into buildings that have a hero twin and those that do not
        out[k]=(H.merged(),F.merged(),G.merged(),bd.win,bd.signs,errs,WL)
    return out
def main():
    t0=time.time();os.makedirs(OUT+'/tiles',exist_ok=True);osm,g,bd=setup();log=lambda m:print(f'{time.time()-t0:5.1f}s {m}',flush=True)
    g.ride,rl=ride.lines(g,bd,np.array(ride.classmap(g,bd)));pts,ways,near,path=props.graph(g)
    for m in bd.glog+rl: log(m)
    STOPS=[(-880,-60),(-705,-60),(960,100),(1040,180),(975,-95)]
    rt=[]
    for a,b in zip(STOPS,STOPS[1:]): rt+=path(near(a),near(b),{frozenset(e) for e in zip(rt,rt[1:])})[(1 if rt else 0):]   # leave a stop by another street than the one that led there
    k=1
    while 0<k<len(rt)-1: # a stop at the end of a side street gives a U-turn on the spot: skip that spur
        if rt[k-1]==rt[k+1]: del rt[k:k+2];k=max(1,k-1)
        else: k+=1
    route=[pts[i] for i in rt] if len(rt)>1 else [pts[rt[0]]]*2;log(f'route {LineString(route).length:.0f} m')
    keys=list(KEYS);cnt=collections.Counter(tkey(b.c) for b in bd.bs if b.hero);keys.sort(key=lambda k:-cnt[k]);n=int(os.environ.get("ODM_JOBS",7))
    ex=cf.ProcessPoolExecutor(n);RL=[(w['l'],list(w['l'].coords)) for w in g.ride];tb=lambda k:box(X0+k[0]*TILE-60,N0+k[1]*TILE-60,X0+(k[0]+1)*TILE+60,N0+(k[1]+1)*TILE+60);fut=[ex.submit(work,([k],route,[c for l,c in RL if l.intersects(tb(k))])) for k in keys]
    gt={k:Mesh() for k in keys};hero=unary_union([A_BOX,B_BOX,LineString(route).buffer(40)]);g.mesh(gt,hero);log('ground');gl=lod.ground(g,keys);log('coarse ground')
    P=props.Props(osm,g,bd);P.run(gt);far={k:Mesh() for k in keys}
    import landmarks
    for m in landmarks.load_mods():
        if hasattr(m,'extra'): m.extra(P,gt,far)
    log('props '+str({k:len(v) for k,v in P.I.items()}))
    bad=[];WALLS=[];wins={};signs=[];tiles={};errs=0;size=0;ls=[0,0];trs=[0,0,0,0]
    for f in fut: # same order as keys
        for k,(H,F,G,w,s,e,wl) in f.result().items():
            for i,tb in e[:2]: print('ERR',i,tb[-400:])
            bad+=[i for i,_ in e];WALLS+=wl
            if far[k].m: q=Mesh();[q.add(a,c[0],c[1],c[3],c[4],c[2],c[5]) for a,c in G.items()];q.extend(far[k]);G=q.merged()
            errs+=len(e);grp={'ground':gt[k].merged(),'hero':H,'far':F,'base':G};fn=f'{k[0]}_{k[1]}.glz';write_glb(f'{OUT}/tiles/{fn}',grp,tail=np.array([(q[0],q[2],-q[1],q[3],-q[4],q[5],q[6],q[7],q[8]/255,q[9]/255,q[10]/255,q[11]) for q in w],np.float32).tobytes());size+=os.path.getsize(f'{OUT}/tiles/{fn}')
            a,b=lod.write(f'{OUT}/tiles/{k[0]}_{k[1]}.lod.glz',[gl[k].merged(),F,G]);ls[0]+=a;ls[1]+=b
            for q,m in enumerate(grp.values()): trs[q]+=sum(len(v[1]) for v in m.values())
            wins[k]=w;signs+=s;tiles[f'{k[0]}_{k[1]}']=int(bool(H))
    log(f'tiles {size/1e6:.1f} MB, errors {errs}, tris ground/hero/far/base {trs}; distant copies {ls[0]/1e6:.1f} MB, {ls[1]} tris')
    log(f'windows {sum(len(w) for w in wins.values())}')
    write_glb(OUT+'/windows.glb',{k:m.merged() for k,m in protos().items()},quant=False)
    # height grid, 2 m, cm
    xs=np.arange(X0,X1+1,2);ns=np.arange(N0,N1+1,2);gx,gn=np.meshgrid(xs,ns);hz=g.h(gx.ravel(),gn.ravel(),True);bridges.nodes(gx.ravel(),gn.ravel(),hz);hz[shapely.distance(AREA,shapely.points(gx.ravel(),gn.ravel()))>12]=0;hq=np.diff(np.round(hz*100).astype(np.int16).reshape(gx.shape),axis=1,prepend=0).astype(np.int16).tobytes();open(OUT+'/height.glz','wb').write(gzip.compress(hq,8,mtime=0))
    import bounce;bounce.run(g,bd,P.I.get('tree',[]),OUT+'/light.glz');log('bounce light')
    # class map 0.5 m
    log('walls outside the outline: '+str(len(WALLS))+' houses '+str([(i,round(a)) for i,_,a in sorted(WALLS,key=lambda q:-q[2])[:30]]));im=ride.classmap(g,bd,P.solid,[w['l'] for w in g.ride],[u for _,u,_ in WALLS])
    import lm_ramp;bridges.write(g,im,OUT+'/low.glz',lm_ramp.patch(g,bd,P.I));a=np.array(im);P_=TILE*2;open(OUT+'/class.glz','wb').write(gzip.compress(np.stack([a[(NJ-1-j)*P_:(NJ-j)*P_,i*P_:(i+1)*P_] for i,j in keys]).tobytes(),8,mtime=0))
    W_=json.dumps({'extent':[X0,X1,N0,N1],'tile':TILE,'ni':NI,'nj':NJ,'tiles':tiles,'signs':[[round(v,2) if isinstance(v,float) else v for v in map(lambda q:float(q) if isinstance(q,np.floating) else q,s)] for s in signs],'names':P.names,'props':P.I,'pts':[[round(x,1),round(-n,1)] for x,n in pts],'ways':ways,'route':rt,
        'rails':[{'k':k,'o':t.get('oneway'),'p':[[round(x,1),round(-n,1)] for x,n in l.coords]} for l,k,t in g.rails if 'tunnel' not in t]},ensure_ascii=False,separators=(',',':'));open(OUT+'/world.glz','wb').write(gzip.compress(W_.encode('utf8'),8,mtime=0))
    ex.shutdown()
    if not os.environ.get('ODM_AREA'): import coverage;coverage.run()
    import rules;rules.run(bd,json.loads(W_),bad,road=P.road,beds=set(getattr(P,'beds',[])),laid=getattr(P,'laid',None))
    log('done')
if __name__=='__main__': main()
