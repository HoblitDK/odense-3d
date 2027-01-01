"""Full build: python tools/build.py  ->  web/data"""
import sys,os,gzip,time,json,collections,pickle,concurrent.futures as cf,traceback
import numpy as np
from common import *
import surfaces,buildings,props
from surfaces import Ground,tkey,cells
from buildings import Builder,protos
from meshio import Mesh,write_glb
OUT=os.path.join(ROOT,'web','data');NI,NJ=int(-(-(X1-X0)//TILE)),int(-(-(N1-N0)//TILE))
COL={'glass':(.25,.32,.36),'frame':(1,1,1)}
def setup():
    osm=load_osm();g=Ground(osm);return osm,g,Builder(osm,g)
_s=None
def work(args):
    """build all buildings in some tiles; returns merged meshes"""
    global _s
    keys,route=args
    if _s is None: _s=setup()
    osm,g,bd=_s;rt=LineString(route).buffer(26);out={}
    bak=os.path.join(ROOT,'web','data','tiles')
    for k in keys:
        H,F,G=Mesh(),Mesh(),Mesh();bd.win=[];bd.signs=[];errs=[]
        for b in bd.bs:
            if tkey(b.c)!=k: continue
            hero=b.hero or b.p.intersects(rt)
            try:
                if hero: bd.build(b,H,True)
                w,s=bd.win,bd.signs;bd.win,bd.signs=[],[];bd.build(b,F if hero else G,False);bd.win,bd.signs=w,s
            except Exception: errs.append((b.id,traceback.format_exc()))
        # far copies: split into buildings that have a hero twin and those that do not
        out[k]=(H.merged(),F.merged(),G.merged(),bd.win,bd.signs,errs)
    return out
def main():
    t0=time.time();os.makedirs(OUT+'/tiles',exist_ok=True);osm,g,bd=setup();pts,ways,near,path=props.graph(g);log=lambda m:print(f'{time.time()-t0:5.1f}s {m}',flush=True)
    STOPS=[(-880,-60),(-705,-60),(960,100),(1040,180),(975,-95)]
    rt=[]
    for a,b in zip(STOPS,STOPS[1:]): rt+=path(near(a),near(b))[(1 if rt else 0):]
    route=[pts[i] for i in rt];log(f'route {LineString(route).length:.0f} m')
    keys=[(i,j) for i in range(NI) for j in range(NJ)];cnt=collections.Counter(tkey(b.c) for b in bd.bs if b.hero);keys.sort(key=lambda k:-cnt[k]);n=int(os.environ.get("ODM_JOBS",7))
    ex=cf.ProcessPoolExecutor(n);fut=[ex.submit(work,([k],route)) for k in keys]
    gt={k:Mesh() for k in keys};hero=unary_union([A_BOX,B_BOX,LineString(route).buffer(40)]);g.mesh(gt,hero);log('ground')
    P=props.Props(osm,g,bd);P.run(gt);log('props '+str({k:len(v) for k,v in P.I.items()}))
    wins={};signs=[];tiles={};errs=0;size=0;trs=[0,0,0,0]
    for f in fut:
        for k,(H,F,G,w,s,e) in f.result().items():
            for i,tb in e[:2]: print('ERR',i,tb[-400:])
            errs+=len(e);grp={'ground':gt[k].merged(),'hero':H,'far':F,'base':G};fn=f'{k[0]}_{k[1]}.glz';write_glb(f'{OUT}/tiles/{fn}',grp);size+=os.path.getsize(f'{OUT}/tiles/{fn}')
            for q,m in enumerate(grp.values()): trs[q]+=sum(len(v[1]) for v in m.values())
            wins[k]=w;signs+=s;tiles[f'{k[0]}_{k[1]}']={'hero':bool(H)}
    log(f'tiles {size/1e6:.1f} MB, errors {errs}, tris ground/hero/far/base {trs}')
    off=0;A=[]
    for k in tiles:
        i,j=map(int,k.split('_'));w=wins[i,j];tiles[k]['w']=[off,len(w)];off+=len(w)
        for q in w: A.append((q[0],q[2],-q[1],q[3],-q[4],q[5],q[6],q[7],q[8]/255,q[9]/255,q[10]/255,q[11]))
    open(OUT+'/windows.glz','wb').write(gzip.compress(np.array(A,np.float32).tobytes(),7,mtime=0));log(f'windows {len(A)}')
    write_glb(OUT+'/windows.glb',{k:m.merged() for k,m in protos().items()},quant=False)
    # height grid, 2 m, cm
    xs=np.arange(X0,X1+1,2);ns=np.arange(N0,N1+1,2);gx,gn=np.meshgrid(xs,ns);hz=g.h(gx.ravel(),gn.ravel(),True);hq=np.round(hz*100).astype(np.int16).tobytes();open(OUT+'/height.glz','wb').write(gzip.compress(hq,8,mtime=0))
    # class map 0.5 m
    from PIL import Image,ImageDraw
    S=2;W_,H_=(X1-X0)*S,(N1-N0)*S;im=Image.new('L',(W_,H_),0);d=ImageDraw.Draw(im);CL={'asphalt':1,'asphalt2':2,'cycle':3,'slab':4,'setts':5,'cobble':6,'gravel':7,'ballast':10,'concrete':4,'wood':4,'rubber':7,'soil':0,'grass':0}
    def draw(p,v):
        for q in polys(p):
            f=lambda r:[((x-X0)*S,(N1-n)*S) for x,n in np.asarray(r.coords)[:,:2]]
            if q.interiors: # mask for holes
                a,b,c,e=q.bounds;bx=(max(0,int((a-X0)*S)-1),max(0,int((N1-e)*S)-1),min(W_,int((c-X0)*S)+2),min(H_,int((N1-b)*S)+2))
                if bx[2]<=bx[0] or bx[3]<=bx[1]: continue
                m=Image.new('L',(bx[2]-bx[0],bx[3]-bx[1]),0);md=ImageDraw.Draw(m);sh=lambda r:[(x-bx[0],y-bx[1]) for x,y in f(r)];md.polygon(sh(q.exterior),fill=255)
                for r in q.interiors: md.polygon(sh(r),fill=0)
                im.paste(v,bx,m)
            else: d.polygon(f(q.exterior),fill=v)
    for m,l,p in g.out[::-1]: draw(p,CL.get(m,0))
    draw(g.water.difference(g.deckU),8)
    for b in bd.bs:
        if b.t.get('building') not in('roof','carport') and num(b.t.get('layer'),0)<1 or b.hero and b.t.get('building')!='roof': draw(b.p,9)
    for l in bd.passages: draw(l.buffer(1.7),4)
    for p in P.solid: draw(p,12)
    im.save(OUT+'/class.png',optimize=True)
    used=[t for _,t in bd.shops]
    json.dump({'extent':[X0,X1,N0,N1],'tile':TILE,'ni':NI,'nj':NJ,'tiles':tiles,'signs':[[round(v,2) if isinstance(v,float) else v for v in map(lambda q:float(q) if isinstance(q,np.floating) else q,s)] for s in signs],'names':P.names,'props':P.I,'pts':[[round(x,1),round(-n,1)] for x,n in pts],'ways':ways,'route':rt,
        'rails':[{'k':k,'o':t.get('oneway'),'p':[[round(x,1),round(-n,1)] for x,n in l.coords]} for l,k,t in g.rails if 'tunnel' not in t],
        'water':[[round(z,2),[[round(x,1),round(-n,1)] for x,n in p.simplify(1).exterior.coords]] for p,z in g.waterlv]},open(OUT+'/world.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
    log('done');ex.shutdown()
if __name__=='__main__': main()
