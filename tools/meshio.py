"""Mesh accumulator and GLB writer (quantised for web, plain for delivery)."""
import json,struct,numpy as np
import mapbox_earcut as earcut
class Mesh:
    """Collects triangles per material. Input points are (x,n,h); output is three.js (x,h,-n)."""
    def __init__(s): s.m={}
    def add(s,mat,P,F,uv,col,N=None,uv1=None):
        P=np.asarray(P,np.float64).reshape(-1,3);F=np.asarray(F,np.int64).reshape(-1,3)
        if not len(F): return
        if N is None:
            a,b,c=P[F[:,0]],P[F[:,1]],P[F[:,2]];fn=np.cross(b-a,c-a);N=np.zeros_like(P)
            for k in range(3): np.add.at(N,F[:,k],fn)
            l=np.linalg.norm(N,axis=1,keepdims=True);N=N/np.where(l<1e-9,1,l)
        N=np.broadcast_to(np.asarray(N,float),P.shape)
        uv=np.asarray(uv,np.float32).reshape(-1,2);col=np.asarray(col,float)
        col=np.broadcast_to(col,(len(P),3)) if col.ndim==1 else col
        s.m.setdefault(mat,[]).append((P,F,N,uv,col,np.zeros((len(P),2),np.float32) if uv1 is None else np.asarray(uv1,np.float32).reshape(-1,2)))
    def quad(s,mat,a,b,c,d,col,uv=None,uv1=None):
        P=np.array([a,b,c,d],float)
        if mat=='fabric': # cloth is drawn from both sides: a second sheet in the same place would flicker
            k=tuple(sorted(tuple(np.round(p,3)) for p in P))
            if k==getattr(s,'cloth',None): return
            s.cloth=k
        if uv is None:
            e=P[1]-P[0];f=P[3]-P[0];w,h=np.linalg.norm(e),np.linalg.norm(f);uv=[(0,0),(w,0),(w,h),(0,h)]
        s.add(mat,P,[(0,1,2),(0,2,3)],uv,col,uv1=uv1)
    def box(s,mat,c,ax,ay,sx,sy,z0,z1,col,bottom=False):
        """c=(x,n) centre, ax unit dir (2d), sx,sy full sizes"""
        ax=np.asarray(ax,float);ay=np.asarray(ay,float);c=np.asarray(c,float)
        if ax[0]*ay[1]-ax[1]*ay[0]<0: ay=-ay # keep the faces pointing outwards
        q=[c-ax*sx/2-ay*sy/2,c+ax*sx/2-ay*sy/2,c+ax*sx/2+ay*sy/2,c-ax*sx/2+ay*sy/2]
        for i in range(4):
            a,b=q[i],q[(i+1)%4];s.quad(mat,(*a,z0),(*b,z0),(*b,z1),(*a,z1),col)
        s.quad(mat,*[(*p,z1) for p in q],col)
        if bottom: s.quad(mat,*[(*p,z0) for p in q[::-1]],col)
    def flat(s,mat,poly,h,col,down=False,uvs=1.0,hf=None):
        v,f=tri(poly)
        if not len(f): return
        z=np.full(len(v),h,float) if hf is None else hf(v[:,0],v[:,1])
        s.add(mat,np.c_[v,z],f[:,::-1] if down else f,v*uvs,col)
    def merged(s):
        o={}
        for k,L in s.m.items():
            n=0;Fs=[]
            for P,F,*_ in L: Fs.append(F+n);n+=len(P)
            o[k]=[np.concatenate([l[0] for l in L]),np.concatenate(Fs)]+[np.concatenate([l[i] for l in L]) for i in(2,3,4,5)]
        return o
    def extend(s,o):
        for k,L in o.m.items(): s.m.setdefault(k,[]).extend(L)
    def tris(s): return sum(len(l[1]) for L in s.m.values() for l in L)
def tri(p):
    """earcut a shapely polygon, CCW"""
    rings=[np.asarray(p.exterior.coords)[:-1,:2]]+[np.asarray(r.coords)[:-1,:2] for r in p.interiors]
    v=np.concatenate(rings);e=np.cumsum([len(r) for r in rings]).astype(np.uint32)
    f=earcut.triangulate_float64(v,e).reshape(-1,3).astype(np.int64)
    if len(f):
        a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]];k=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])<0
        f[k]=f[k][:,::-1]
    return v,f
# .glz tiles: numbers are stored as steps from the previous one, which gzip packs far better. Nothing is rounded. A bufferView says how with 'd':
# 1 and 2 indices of 16 and 32 bits, 3 positions (all x steps, all y steps, all z steps, then padding), 4 texture coordinates (all u, then all v)
def pack(a,d):
    if d<3: return np.diff(a,prepend=a[:1]*0).tobytes()
    if d==3: return np.r_[np.diff(a,axis=0,prepend=a[:1]*0)[:,:3].T.ravel(),np.zeros(len(a),a.dtype)].tobytes()
    return a.T.tobytes()
def unpack(b,d):
    if d<3: return np.cumsum(np.frombuffer(b,('<u2','<u4')[d-1]),dtype=('<u2','<u4')[d-1]).tobytes()
    if d==3: return np.cumsum(np.frombuffer(b,'<i2').reshape(4,-1),axis=1,dtype='<i2').T.tobytes()
    return np.frombuffer(b,'<u4').reshape(2,-1).T.tobytes()
def read_glz(path):
    """tile file -> plain GLB bytes"""
    import gzip
    d=bytearray(gzip.open(path).read());n=struct.unpack('<I',d[12:16])[0];g=json.loads(bytes(d[20:20+n]));o=28+n
    for v in g['bufferViews']:
        if v.get('d'): a=o+v['byteOffset'];e=a+v['n'];d[a:e]=unpack(bytes(d[a:e]),v['d'])
    return bytes(d)
def write_glb(path,groups,colors=None,quant=True,tail=b''):
    """groups: {nodename: merged dict}"""
    bufs=[];views=[];acc=[];mats=[];mi={};nodes=[];meshes=[];off=0
    z=path.endswith('.glz')
    def put(a,comp,typ,norm=False,target=34962,mm=None,stride=None,d_=0):
        nonlocal off
        b=pack(a,d_) if z and d_ else a.tobytes();n=len(b);b+=b'\0'*(-n%4);v={'buffer':0,'byteOffset':off,'byteLength':len(b),'target':target}
        if stride: v['byteStride']=stride
        if z and d_: v['d']=d_;v['n']=n
        views.append(v);bufs.append(b);off+=len(b);d={'bufferView':len(views)-1,'componentType':comp,'count':len(a),'type':typ}
        if norm: d['normalized']=True
        if mm is not None: d['min'],d['max']=mm
        acc.append(d);return len(acc)-1
    for name,M in groups.items():
        if not M: continue
        allP=np.concatenate([m[0] for m in M.values()]);P3=np.c_[allP[:,0],allP[:,2],-allP[:,1]];lo,hi=P3.min(0),P3.max(0);ctr=(lo+hi)/2;sc=max((hi-lo).max()/2,1e-3);prims=[]
        for mat,(P,F,N,uv,col,uv1) in M.items():
            if mat not in mi:
                mi[mat]=len(mats);c=(colors or {}).get(mat,(1,1,1));mats.append({'name':mat,'pbrMetallicRoughness':{'baseColorFactor':[*c,1],'metallicFactor':0,'roughnessFactor':.85}})
            p=np.c_[P[:,0],P[:,2],-P[:,1]];n=np.c_[N[:,0],N[:,2],-N[:,1]];at={}
            if quant:
                q=np.zeros((len(p),4),np.int16);q[:,:3]=np.round((p-ctr)/sc*32767);at['POSITION']=put(q,5122,'VEC3',True,mm=((q[:,:3].min(0)).tolist(),(q[:,:3].max(0)).tolist()),stride=8,d_=3)
                q=np.zeros((len(p),4),np.int8);q[:,:3]=np.round(n*127);at['NORMAL']=put(q,5120,'VEC3',True,stride=4)
            else:
                p=p.astype(np.float32);at['POSITION']=put(p,5126,'VEC3',mm=(p.min(0).tolist(),p.max(0).tolist()));at['NORMAL']=put(n.astype(np.float32),5126,'VEC3')
            at['TEXCOORD_0']=put(uv.astype(np.float32),5126,'VEC2',d_=4)
            if uv1.any(): at['TEXCOORD_1']=put(uv1.astype(np.float32),5126,'VEC2',d_=4)
            c=np.full((len(p),4),255,np.uint8);c[:,:3]=np.clip(((np.clip(col,0,255)/255)**2.2)*255,0,255).round();at['COLOR_0']=put(c,5121,'VEC4',True)
            idx=F.reshape(-1);idx=idx.astype(np.uint16) if len(p)<65536 else idx.astype(np.uint32)
            prims.append({'attributes':at,'indices':put(idx,5123 if idx.dtype==np.uint16 else 5125,'SCALAR',target=34963,d_=1 if idx.dtype==np.uint16 else 2),'material':mi[mat]})
        meshes.append({'name':name,'primitives':prims});nd={'name':name,'mesh':len(meshes)-1}
        if quant: nd['translation']=ctr.tolist();nd['scale']=[float(sc)]*3
        nodes.append(nd)
    g={'asset':{'version':'2.0','generator':'odense-3d'},'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':meshes,'materials':mats,'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':off}]}
    if quant: g['extensionsUsed']=g['extensionsRequired']=['KHR_mesh_quantization']
    j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4);b=b''.join(bufs)
    import gzip,io
    f=io.BytesIO()
    if 1: f.write(struct.pack('<III',0x46546C67,2,28+len(j)+len(b)));f.write(struct.pack('<II',len(j),0x4E4F534A)+j);f.write(struct.pack('<II',len(b),0x004E4942)+b)
    d=f.getvalue()+tail;open(path,'wb').write(gzip.compress(d,7,mtime=0) if path.endswith('.glz') else d)
