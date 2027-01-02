"""Loose things in the air. python tools/loose.py [data_folder] [jobs]
Every tile is filled into 30 cm cubes. What hangs together in cubes but never reaches the ground is loose: it touches neither ground nor house.
Objects placed one by one (lamps, benches, cars ...) are compared with the ground below them. Writes work/loose.json."""
import sys,os,json,gzip,struct,glob,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from meshio import read_glz
V=.3
def meshes(f):
    d=read_glz(f);n=struct.unpack('<I',d[12:16])[0];g=json.loads(d[20:20+n]);o=28+n;T={5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
    for nd in g['nodes']:
        if nd['name'].startswith('far'): continue
        t=np.array(nd.get('translation',[0,0,0]));s=nd.get('scale',[1])[0]
        for p in g['meshes'][nd['mesh']]['primitives']:
            A=g['accessors'][p['attributes']['POSITION']];v=g['bufferViews'][A['bufferView']];st=v.get('byteStride',12);q=np.frombuffer(d,T[A['componentType']],A['count']*st//np.dtype(T[A['componentType']]).itemsize,o+v['byteOffset']).reshape(A['count'],-1)[:,:3].astype(float)
            if A['componentType']==5122: q=np.maximum(q/32767,-1)
            I=g['accessors'][p['indices']];w=g['bufferViews'][I['bufferView']];yield nd['name'],g['materials'][p['material']]['name'],q*s+t,np.frombuffer(d,T[I['componentType']],I['count'],o+w['byteOffset']).reshape(-1,3).astype(int)
def dots(P,F):
    F=F[(F[:,0]!=F[:,1])|(F[:,1]!=F[:,2])] # parts taken away by settle.py are left as single points
    if not len(F): return np.zeros((0,3)),np.zeros(0,int)
    a,b,c=P[F[:,0]],P[F[:,1]],P[F[:,2]];L=np.max([np.linalg.norm(a-b,axis=1),np.linalg.norm(c-b,axis=1),np.linalg.norm(a-c,axis=1)],0);n=np.minimum(np.ceil(L/(V*.8)).astype(int)+1,700);o=[];w=[]
    for k in np.unique(n):
        i=np.where(n==k)[0];u,v=np.meshgrid(np.arange(k+1)/k,np.arange(k+1)/k);m=u+v<=1+1e-9;u,v=u[m],v[m]
        for s in range(0,len(i),max(1,4000000//(k*k))): j=i[s:s+max(1,4000000//(k*k))];q=a[j][:,None]+u[None,:,None]*(b[j]-a[j])[:,None]+v[None,:,None]*(c[j]-a[j])[:,None];o.append(q.reshape(-1,3));w.append(np.repeat(j,len(u)))
    return np.concatenate(o),np.concatenate(w)
def tile(a):
    f,x0,z0=a
    from scipy import ndimage
    Q=[];M=[];names=[];G=[]
    for nm,mat,P,F in meshes(f):
        if not len(F): continue
        q,w=dots(P,F);Q.append(q);M.append(np.full(len(q),len(names)));names.append(mat);G.append(nm=='ground' or mat in('water',))
    if not Q: return []
    Q=np.concatenate(Q);M=np.concatenate(M);lo=Q.min(0)-V;I=((Q-lo)/V).astype(int);S=I.max(0)+2
    if S[1]>500: k=I[:,1]<500;Q,M,I=Q[k],M[k],I[k];S[1]=502
    g=np.zeros(S,bool);g[tuple(I.T)]=1;L,n=ndimage.label(g,np.ones((3,3,3)));l=L[tuple(I.T)];gr=np.array(G)[M];ok=np.zeros(n+1,bool);ok[np.unique(l[gr])]=1;ok[0]=1;r=[]
    bad=~ok[l]
    if not bad.any(): return r
    for k in np.unique(l[bad]):
        m=l==k;p=Q[m];a,b=p.min(0),p.max(0)
        if a[0]<x0+.5 or b[0]>x0+127.5 or a[2]<z0+.5 or b[2]>z0+127.5: continue # may hang on to something in the next tile
        c=p.mean(0);r.append(dict(tile=os.path.basename(f)[:-4],at=[round(float(v),1) for v in(c[0],-c[2],a[1])],size=[round(float(v),2) for v in b-a],mat=sorted({names[i] for i in np.unique(M[m])}),lo=a.tolist(),hi=b.tolist()))
    return r
if __name__=='__main__':
    from common import X0,N0,TILE,dtm
    D=sys.argv[1] if len(sys.argv)>1 else 'web/data';J=int(sys.argv[2]) if len(sys.argv)>2 else 3;A=[]
    for f in sorted(glob.glob(D+'/tiles/*.glz')):
        k=os.path.basename(f)[:-4]
        if k.endswith('.lod'): continue
        i,j=map(int,k.split('_'));A.append((f,X0+i*TILE,-(N0+(j+1)*TILE)))
    from multiprocessing import Pool
    with Pool(J) as p: R=[q for r in p.imap_unordered(tile,A,4) for q in r]
    for q in R: q['above']=round(q['at'][2]-float(dtm(q['at'][0],q['at'][1])),2)
    W=json.loads(gzip.open(D+'/world.glz').read());O=[]
    for k,L in W['props'].items():
        if not L: continue
        a=np.array([p[:3] for p in L],float);h=a[:,1]-dtm(a[:,0],-a[:,2]);O+=[dict(prop=k,at=[round(float(x),1),round(float(-z),1),round(float(y),2)],above=round(float(e),2)) for (x,y,z),e in zip(a,h) if e>.45 or e<-.45]
    json.dump(dict(parts=R,props=O),open('work/loose.json','w'),default=float);from collections import Counter
    print(len(R),'loose parts',Counter('+'.join(q['mat']) for q in R).most_common(20));print(len(O),'props off the ground',Counter((q['prop'],q['above']>0) for q in O).most_common(30))
