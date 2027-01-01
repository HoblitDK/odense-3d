"""Buildings as ordinary GLB files with textures and windows: export/buildings_*.glb (metres, y up, origin E587000 N6139800)."""
import os,sys,json,gzip,struct,glob,numpy as np
from meshio import read_glz
sys.path.insert(0,os.path.dirname(__file__))
from common import *
W=ROOT+'/web/';SZ={'brick':(.95,.95),'plaster':(2.4,2.4),'wood':(1.2,1.2),'concrete':(2.4,2.4),'cladding':(3,3),'tile':(1.6,1.98),'slate':(2.4,2.1),'felt':(1.8,1.8),'copper':(2,2),'metalroof':(2,2),'granite':(.8,.8),'hedge':(1.1,1.1),'grass':(2.6,2.6)}
IMG={'cladding':'concrete','felt':'concrete','copper':'concrete','metalroof':'concrete','granite':'concrete'}
MR={'metal':(.35,.5),'steel':(.85,.32),'glassroof':(.1,.1),'glass':(.1,.06),'railglass':(0,.05)}
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32};NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def read(p):
    d=read_glz(p) if p.endswith('.glz') else open(p,'rb').read();n=struct.unpack('<I',d[12:16])[0];g=json.loads(d[20:20+n]);B=memoryview(d)[28+n:]
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];t=np.dtype(CT[a['componentType']]);c=NC[a['type']];st=v.get('byteStride',t.itemsize*c)
        x=np.ndarray((a['count'],c),t,B,v['byteOffset']+a.get('byteOffset',0),(st,t.itemsize)).astype(np.float64 if a.get('normalized') else t);return x/np.iinfo(t).max if a.get('normalized') else x
    o={}
    for nd in g['nodes']:
        L=o.setdefault(nd['name'],[])
        for pr in g['meshes'][nd['mesh']]['primitives']:
            at={k:acc(i) for k,i in pr['attributes'].items()};P=at['POSITION'][:,:3].astype(float)*np.array(nd.get('scale',[1,1,1]))+np.array(nd.get('translation',[0,0,0]))
            L.append((g['materials'][pr['material']]['name'],P,at['NORMAL'][:,:3],at['TEXCOORD_0'],at['COLOR_0'][:,:3],acc(pr['indices']).reshape(-1,3).astype(np.int64)))
    return o
def write(path,M):
    bufs=[];off=0;views=[];acc=[];mats=[];imgs=[];tex=[];pr=[];ii={}
    def view(b,t=None):
        nonlocal off
        b+=b'\0'*(-len(b)%4);views.append({'buffer':0,'byteOffset':off,'byteLength':len(b),**({'target':t} if t else {})});bufs.append(b);off+=len(b);return len(views)-1
    def put(a,ct,ty,t=34962,mm=False,norm=False):
        d={'bufferView':view(a.tobytes(),t),'componentType':ct,'count':len(a),'type':ty}
        if mm: d['min'],d['max']=a.min(0).tolist(),a.max(0).tolist()
        if norm: d['normalized']=True
        acc.append(d);return len(acc)-1
    def timg(n):
        if n not in ii: imgs.append({'name':n,'mimeType':'image/jpeg','bufferView':view(open(f'{W}tex/{n}.jpg','rb').read())});tex.append({'source':len(imgs)-1,'sampler':0});ii[n]=len(tex)-1
        return ii[n]
    for m,(P,N,uv,C,F) in sorted(M.items()):
        b=m[:-2] if m.endswith('_w') else m;me,ro=MR.get(b,(0,.85));d={'name':m,'pbrMetallicRoughness':{'metallicFactor':me,'roughnessFactor':ro},'doubleSided':b in('railglass','fabric')}
        if b=='railglass': d['alphaMode']='BLEND';d['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,.3]
        if b in SZ:
            n=IMG.get(b,b);d['pbrMetallicRoughness']['baseColorTexture']={'index':timg(n)};d['normalTexture']={'index':timg(n+'_n')};uv=uv/np.array(SZ[b]);uv=np.c_[uv[:,0],uv[:,1]*-1]
        mats.append(d);c=np.full((len(P),4),255,np.uint8);c[:,:3]=np.clip(C*255,0,255).round()
        pr.append({'attributes':{'POSITION':put(P.astype('<f4'),5126,'VEC3',mm=True),'NORMAL':put(N.astype('<f4'),5126,'VEC3'),'TEXCOORD_0':put(uv.astype('<f4'),5126,'VEC2'),'COLOR_0':put(c,5121,'VEC4',norm=True)},'indices':put(F.reshape(-1,1).astype('<u4'),5125,'SCALAR',34963),'material':len(mats)-1})
    name=os.path.basename(path)[:-4];g={'asset':{'version':'2.0','generator':'odense-3d','copyright':'Map data (c) OpenStreetMap contributors (ODbL); heights Klimadatastyrelsen (CC BY 4.0); textures ambientCG and Poly Haven (CC0)'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':name,'mesh':0}],'meshes':[{'name':name,'primitives':pr}],'materials':mats,'textures':tex,'images':imgs,'samplers':[{'wrapS':10497,'wrapT':10497}],'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':off}]}
    j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    with open(path,'wb') as f: f.write(struct.pack('<III',0x46546C67,2,28+len(j)+off)+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',off,0x004E4942));[f.write(b) for b in bufs]
    return sum(len(v[4]) for v in M.values())
_T=None
NAMES=('A_old_town','B_gartnerbyen','C_route','centre_south','station','harbour','west','middle','south_west')
SEC=((3,30,-860,1300,-420),(4,30,420,1300,860),(5,30,860,1300,1900),(6,-1910,-780,-590,890),(7,-590,420,30,890),(7,-590,-780,30,-420),(8,-2460,-2100,440,-780))
def sec(x,n):
    q=np.full(len(x),2)
    for i,a,b,c,d in SEC: q[(x>=a)&(x<=c)&(n>=b)&(n<=d)]=i
    return q
def area(x,n):
    """number in NAMES: 0 A, 1 B, then the sections of the larger area; whole buildings stay together"""
    global _T
    if _T is None:
        from build import setup
        bs=[b for b in setup()[2].bs];_T=STRtree([b.p for b in bs]),np.array([0 if A_BOX.contains(Point(b.c)) else 1 if B_BOX.contains(Point(b.c)) else sec(np.array([b.c[0]]),np.array([b.c[1]]))[0] for b in bs])
    q=sec(x,n)
    for i,b in enumerate((A_BOX,B_BOX)): a=b.bounds;q[(x>=a[0])&(x<=a[2])&(n>=a[1])&(n<=a[3])]=i
    i,j=_T[0].query_nearest(shapely.points(x,n),max_distance=2.5,all_matches=False);q[i]=_T[1][j];return q
def main():
    os.makedirs(ROOT+'/export',exist_ok=True);R=[{} for _ in NAMES];wl=[]
    def add(k,m,P,N,uv,C,F):
        if len(F): R[k].setdefault(m,[]).append((P,N,uv,C,F))
    for fn in sorted(f for f in glob.glob(W+'data/tiles/*.glz') if not f.endswith('.lod.glz')): # not the distant copies
        t=read(fn);d=read_glz(fn);wl.append(np.frombuffer(d[struct.unpack('<I',d[8:12])[0]:],np.float32).reshape(-1,12))
        for g in('hero','base'):
            for m,P,N,uv,C,F in t.get(g,[]):
                c=P[F].mean(1);q=area(c[:,0],-c[:,2])
                for k in np.unique(q):
                    f=F[q==k]
                    if len(f): u,i=np.unique(f,return_inverse=True);add(k,m,P[u],N[u],uv[u],C[u],i.reshape(-1,3))
    pr=read(W+'data/windows.glb');w=np.concatenate(wl).astype(float);q=area(w[:,0],-w[:,2])
    lin=lambda c:np.clip(c,0,1)**2.2;gp=np.array([[-.5,0,.012],[.5,0,.012],[.5,1,.012],[-.5,1,.012]]);gf=np.array([[0,1,2],[0,2,3]])
    for ty in np.unique(w[:,7]).astype(int):
        for m,P,N,uv,C,F in pr.get(f'w{ty}',[]) or pr.get(str(ty),[]):
            if m=='glass': continue
            for k in range(len(NAMES)):
                a=w[(w[:,7]==ty)&(q==k)]
                if len(a): inst(add,k,'frame',P,N,uv,F,a,a[:,5:7],a[:,1],C[None]*lin(a[:,8:11])[:,None])
        for k in range(len(NAMES)):
            a=w[(w[:,7]==ty)&(q==k)]
            if ty==9 or not len(a): continue
            s=a[:,5:7].copy();y=a[:,1].copy()
            if ty==5: y+=s[:,1]*.72;s[:,1]*=.28
            inst(add,k,'glass',gp,np.tile([0,0,1.],(4,1)),gp[:,:2],gf,a,s,y,np.broadcast_to(np.array([.03,.04,.05]),(len(a),4,3)))
    for k,nm in enumerate(NAMES):
        if not R[k]: continue
        M={}
        for m,L in R[k].items():
            o=np.cumsum([0]+[len(l[0]) for l in L]);M[m]=[np.concatenate([l[i] for l in L]) for i in range(4)]+[np.concatenate([l[4]+b for l,b in zip(L,o)])]
        p=f'{ROOT}/export/buildings_{nm}.glb';t=write(p,M);R[k]=None;print(nm,t,'triangles',round(os.path.getsize(p)/1e6,1),'MB',len(M),'materials')
def inst(add,k,m,P,N,uv,F,a,s,y,C):
    nx,nz=a[:,3],a[:,4];l=np.hypot(nx,nz);nx,nz=nx/l,nz/l;X=P[None]*np.c_[s,np.ones(len(a))][:,None]
    rot=lambda V:np.stack([V[...,0]*nz[:,None]+V[...,2]*nx[:,None],V[...,1],-V[...,0]*nx[:,None]+V[...,2]*nz[:,None]],-1)
    Q=rot(X)+np.c_[a[:,0],y,a[:,2]][:,None];n=len(P);add(k,m,Q.reshape(-1,3),rot(np.broadcast_to(N[None],X.shape)).reshape(-1,3),np.tile(uv,(len(a),1)),np.asarray(C).reshape(-1,3),(F[None]+np.arange(len(a))[:,None,None]*n).reshape(-1,3))
if __name__=='__main__': main()
