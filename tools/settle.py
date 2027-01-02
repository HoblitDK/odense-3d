"""After a build: takes away loose parts that hang in the air and sets objects down on what is below them. python tools/settle.py [data_folder] [jobs]
Uses loose.py to find them. Large letters on a roof (frame) stay. Writes the tiles and world.glz again, only where something was wrong."""
import sys,os,json,gzip,struct,glob,collections,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from loose import tile,meshes,dots
from meshio import unpack,pack
KEEP=('frame',);HARD={'tree','holly','busstop','bin','statue','bench','fountain','lamp','picnic','table','parasol','signal','sign','rack','pbike','bed','pot','cab','bollard','cyc'}
def cut(path,parts):
    d=bytearray(gzip.open(path).read());n=struct.unpack('<I',d[12:16])[0];g=json.loads(bytes(d[20:20+n]));o=28+n;tail=struct.unpack('<I',d[8:12])[0];c=0;B=[]
    for q in parts: x,nn,y=q['at'];B.append(q)
    def inside(P): # whole triangle within the box of a loose part
        k=np.zeros(P.shape[0],bool)
        for q in B: k|=((P>=np.array(q['lo'])-.02)&(P<=np.array(q['hi'])+.02)).all((1,2)) if P.ndim==3 else ((P>=np.array(q['lo'])-.25)&(P<=np.array(q['hi'])+.25)).all(1)
        return k
    for nd in g['nodes']:
        if nd['name'].startswith('ground'): continue
        t=np.array(nd['translation']);s=nd['scale'][0]
        for p in g['meshes'][nd['mesh']]['primitives']:
            mt=g['materials'][p['material']]['name'];A=g['accessors'][p['attributes']['POSITION']];v=g['bufferViews'][A['bufferView']];a=o+v['byteOffset'];raw=bytes(d[a:a+v['n']]) if v.get('d') else bytes(d[a:a+v['byteLength']]);q=np.frombuffer(unpack(raw,3) if v.get('d') else raw,'<i2').reshape(-1,4)[:A['count'],:3]/32767*s+t
            I=g['accessors'][p['indices']];w=g['bufferViews'][I['bufferView']];b=o+w['byteOffset'];ty=('<u2','<u4')[w['d']-1];f=np.frombuffer(unpack(bytes(d[b:b+w['n']]),w['d']),ty)[:I['count']].reshape(-1,3).copy();k=inside(q[f])
            if k.any(): f[k]=f[k][:,:1];c+=int(k.sum());z=pack(f.reshape(-1),w['d']);d[b:b+len(z)]=z
    W=np.frombuffer(bytes(d[tail:]),'<f4').reshape(-1,12);k=inside(W[:,:3].astype(float));m=W[~k];open(path,'wb').write(gzip.compress(bytes(d[:tail])+m.astype('<f4').tobytes(),7,mtime=0));return c,int(k.sum())
def main(D,J=3):
    from common import X0,N0,TILE
    from multiprocessing import Pool
    from scipy.spatial import cKDTree
    A=[]
    for f in sorted(glob.glob(D+'/tiles/*.glz')):
        k=os.path.basename(f)[:-4]
        if not k.endswith('.lod'): i,j=map(int,k.split('_'));A.append((f,X0+i*TILE,-(N0+(j+1)*TILE)))
    with Pool(J) as p: R=[q for r in p.imap_unordered(tile,A,4) for q in r]
    T=collections.defaultdict(list)
    for q in R:
        if not set(q['mat'])<=set(KEEP): T[q['tile']].append(q)
    n=[cut(f'{D}/tiles/{k}.glz',L) for k,L in T.items()];print('loose parts',len(R),'taken away',sum(map(len,T.values())),'triangles',sum(a for a,b in n),'windows',sum(b for a,b in n))
    W=json.loads(gzip.open(D+'/world.glz').read());P=collections.defaultdict(list)
    for k,L in W['props'].items():
        for p in L or []: P[(int((p[0]-X0)//TILE),int((-p[2]-N0)//TILE))].append((k,p))
    down=[];up=[];gone=[];solid_=[(k,p) for k,L in W['props'].items() for p in L or [] if k in HARD];ct=cKDTree(np.array([(p[0],p[2]) for _,p in solid_])) if solid_ else None;near_=lambda p:[solid_[i] for i in ct.query_ball_point((p[0],p[2]),2.4)] if ct else []
    for (i,j),L in P.items():
        f=f'{D}/tiles/{i}_{j}.glz'
        if not os.path.exists(f): continue
        M=[(P_,F) for nm,mat,P_,F in meshes(f) if mat not in('leaf','hedge')];V=np.concatenate([P_[F] for P_,F in M]);lo,hi=V.min(1),V.max(1)
        Gr=[P_[F] for nm,mat,P_,F in meshes(f) if nm.startswith('ground') and mat!='water'];Gr=np.concatenate(Gr) if Gr else np.zeros((0,3,3));gl,gh=Gr.min(1),Gr.max(1)
        x=np.array([p[:3] for _,p in L],float);t=cKDTree(x[:,[0,2]]) if len(x) else None
        # height of every triangle straight below each object
        order=np.argsort(lo[:,0]);
        # a parked car with a railing, a wall, a tree or a lamp through it is taken away
        So=[P_[F] for nm,mat,P_,F in meshes(f) if not nm.startswith('ground') and mat not in('leaf','hedge','paint','water')];So=np.concatenate(So) if So else np.zeros((0,3,3))
        for k,p in L:
            if k!='car': continue
            c_,s_=np.cos(p[3]),np.sin(p[3]);loc=lambda X:((X[...,0]-p[0])*c_-(X[...,2]-p[2])*s_,(X[...,0]-p[0])*s_+(X[...,2]-p[2])*c_)
            m=(So[...,0].min(1)<p[0]+2.3)&(So[...,0].max(1)>p[0]-2.3)&(So[...,2].min(1)<p[2]+2.3)&(So[...,2].max(1)>p[2]-2.3)&(So[...,1].max(1)>p[1]+.5)&(So[...,1].min(1)<p[1]+1.1);v=So[m];hit_=False
            if len(v): # points along the edges and in the middle of each triangle
                q=np.concatenate([v[:,i]*(1-t_)+v[:,(i+1)%3]*t_ for i in range(3) for t_ in(0,.25,.5,.75)]+[v.mean(1)]);u_,w_=loc(q);hit_=bool(((np.abs(u_)<1.95)&(np.abs(w_)<.7)&(q[:,1]>p[1]+.35)&(q[:,1]<p[1]+1.3)).any())
            if not hit_:
                for a_,r in near_(p):
                    u_,w_=loc(np.array(r[:3],float))
                    if abs(u_)<2. and abs(w_)<.75: hit_=True;break
            if hit_: gone.append(id(p))
        for (k,p),(a,y,c) in zip(L,x):
            m=(lo[:,0]<=a)&(hi[:,0]>=a)&(lo[:,2]<=c)&(hi[:,2]>=c)&(lo[:,1]<=y+.5);v=V[m]
            if len(v):
                e1,e2=v[:,1]-v[:,0],v[:,2]-v[:,0];dt=e1[:,0]*e2[:,2]-e1[:,2]*e2[:,0];ok=np.abs(dt)>1e-9;v,e1,e2,dt=v[ok],e1[ok],e2[ok],dt[ok];ra,rc=a-v[:,0,0],c-v[:,0,2];s=(ra*e2[:,2]-rc*e2[:,0])/dt;u=(e1[:,0]*rc-e1[:,2]*ra)/dt;z=v[:,0,1]+s*e1[:,1]+u*e2[:,1];z=z[(s>=-.001)&(u>=-.001)&(s+u<=1.001)&(z<y+.45)]
            else: z=v[:0,0,0]
            if not len(z): continue # beside everything: leave it to the rule list
            g=y-z.max()
            if g>.3: (down.append((k,round(float(g),2))),p.__setitem__(1,round(float(z.max()),2)))
        for (k,p),(a,y,c) in zip(L,x): # an object under the ground is lifted to the nearest surface above it
            y=p[1];m=(gl[:,0]<=a)&(gh[:,0]>=a)&(gl[:,2]<=c)&(gh[:,2]>=c)&(gh[:,1]>=y-.3)&(gl[:,1]<=y+2);v=Gr[m]
            if not len(v): continue
            e1,e2=v[:,1]-v[:,0],v[:,2]-v[:,0];dt=e1[:,0]*e2[:,2]-e1[:,2]*e2[:,0];ok=np.abs(dt)>1e-6;v,e1,e2,dt=v[ok],e1[ok],e2[ok],dt[ok];ra,rc=a-v[:,0,0],c-v[:,0,2];s=(ra*e2[:,2]-rc*e2[:,0])/dt;u=(e1[:,0]*rc-e1[:,2]*ra)/dt;k_=(s>=-1e-3)&(u>=-1e-3)&(s+u<=1.001);z=v[:,0,1]+s*e1[:,1]+u*e2[:,1];z=z[k_]
            if len(z) and not (np.abs(z-y)<.18).any() and ((z>y)&(z<y+2)).any(): q=z[(z>y)&(z<y+2)].min();up.append((k,round(float(q-y),2)));p[1]=round(float(q),2)
    if gone: g_=set(gone);W['props']['car']=[p for p in W['props']['car'] if id(p) not in g_]
    print('cars with something through them',len(gone));print('objects lifted',len(up),collections.Counter(k for k,_ in up),sorted(up,key=lambda q:-q[1])[:5]);print('objects set down',len(down),collections.Counter(k for k,_ in down));o=json.dumps(W,separators=(',',':')).encode()
    if down or up or gone: open(D+'/world.glz','wb').write(gzip.compress(o,9,mtime=0))
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'web/data',int(sys.argv[2]) if len(sys.argv)>2 else 3)
