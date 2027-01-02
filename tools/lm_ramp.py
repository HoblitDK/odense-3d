"""The curved ramp from the street to the roof car park on Klostervej. Line and width measured on the aerial photo of 2026; the height climbs evenly from the ground
to the measured roof. Columns, parapets and materials are ESTIMATED."""
import math,numpy as np
from shapely.geometry import Point,LineString
from common import *
from meshio import Mesh
HOUSE=148139727;W=2.55;PALE=(186,184,178);DECK=(128,127,124)
LINE=[(622.6,49.2),(619.2,57.2),(615.9,64.0),(612.6,71.4),(610.6,77.0),(609.3,82.0),(607.6,86.6),(604.9,89.6),(601.9,89.6),(599.6,87.0),(597.3,83.2)]
def terrain():
    """the height model kept part of the ramp as a bank up to 3 m high: level it with the yard"""
    import common,shapely
    x0,n0=594,60;H=common._H[n0-common.GN:n0-common.GN+40,x0-common.GX:x0-common.GX+30];X,N=np.meshgrid(np.arange(x0,x0+30),np.arange(n0,n0+40))
    w=np.clip(1-(shapely.distance(LineString(LINE[2:-1]),shapely.points(X,N))-5)/2,0,1);H[:]=H*(1-w)+np.minimum(H,12.62+(N-65)*.011)*w
def smooth(p,n=3):
    p=np.array(p,float)
    for _ in range(n): p=np.r_[p[:1],np.stack([p[:-1]*.75+p[1:]*.25,p[:-1]*.25+p[1:]*.75],1).reshape(-1,2),p[-1:]]
    return p
def extra(P,near,far):
    from surfaces import tkey
    b=next((b for b in P.bld.bs if b.id==HOUSE),None)
    if b is None: return
    c=smooth(LINE);d=np.gradient(c,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);r=np.c_[d[:,1],-d[:,0]];s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]
    E=b.z+b.eave;g=P.g.h(c[:,0],c[:,1],True);over=E+.5;e=next(i for i,q in enumerate(c) if i>len(c)//2 and b.p.contains(Point(q)))-1 # where the ramp comes in over the edge of the roof
    z=np.where(s<=s[e],g[0]+.06+(over-g[0]-.06)*np.clip(s/s[e],0,1),0);z[e+1:]=np.maximum(E+.03,over-(s[e+1:]-s[e]-.9).clip(0)*.17)
    w=np.minimum(W,1.5+s*.12);A,B=c-r*w[:,None],c+r*w[:,None]
    def put(near_):
        M=Mesh()
        for i in range(len(c)-1):
            M.quad('asphalt',(*B[i],z[i]),(*B[i+1],z[i+1]),(*A[i+1],z[i+1]),(*A[i],z[i]),DECK,[(0,s[i]),(0,s[i+1]),(2*W,s[i+1]),(2*W,s[i])])
            hi=z[i]-g[i]>1.5 and i<=e
            if hi: a0,a1,b0,b1=A[i]-r[i]*.2,A[i+1]-r[i+1]*.2,B[i]+r[i]*.2,B[i+1]+r[i+1]*.2;M.quad('concrete',(*a0,z[i]-.4),(*a1,z[i+1]-.4),(*b1,z[i+1]-.4),(*b0,z[i]-.4),PALE)
            if i>e: continue # on the roof itself there are no sides
            for S,o,q in((A,-1,w),(B,1,w)):
                I,J=S[i],S[i+1];n0,n1=r[i]*o*.2,r[i+1]*o*.2;lo0,lo1=(z[i]-.4,z[i+1]-.4) if hi else (min(g[i],z[i])-.3,min(g[i+1],z[i+1])-.3);t0,t1=z[i]+.95,z[i+1]+.95
                f=[((*(I+n0),lo0),(*(J+n1),lo1),(*(J+n1),t1),(*(I+n0),t0)),((*J,z[i+1]-.02),(*I,z[i]-.02),(*I,t0),(*J,t1)),((*(I+n0),t0),(*(J+n1),t1),(*J,t1),(*I,t0))]
                for a in f: M.quad('concrete',*(a if o>0 else a[::-1]),PALE)
        for o,S in((-1,A),(1,B)): # ends of the two sides
            for k,y in((0,1),(e+1,-1)):
                I=S[k];q=[(*I,z[k]-.3),(*(I+r[k]*o*.2),z[k]-.3),(*(I+r[k]*o*.2),z[k]+.95),(*I,z[k]+.95)];M.quad('concrete',*q,PALE);M.quad('concrete',*q[::-1],PALE)
        return M
    i0=next(i for i in range(len(c)) if z[i]-g[i]>2.1);cols=[];k=s[i0]+3
    M=put(True)
    while k<s[e]-1.5:
        i=int(np.searchsorted(s,k));cols.append(c[i]);M.box('concrete',c[i],d[i],(-d[i][1],d[i][0]),.45,1.5,float(g[i])-.3,float(z[i])-.38,PALE);k+=6.5
    t=tkey(tuple(c[len(c)//2]))
    if t in near: near[t].extend(M)
    if t in far: far[t].extend(put(False))
    low=LineString(c[:i0+1]).buffer(W+.25,cap_style='flat');P.solid+=[low]+[Point(q).buffer(.85) for q in cols];way=LineString(c[:e+1]).buffer(W+1.6) # nothing grows through the deck
    for k in('tree','bush','lamp','bench','bin','bollard','rack','cab','sign'):
        L=P.I.get(k)
        if L: L[:]=[q for q in L if not way.contains(Point(q[0],-q[2]))]
    P.solid[:]=[q for q in P.solid if not(q.area<1.5 and way.contains(q.centroid)) or any(q.distance(Point(u))<.1 for u in cols)]
    print('roof ramp: length',round(s[e]),'m, climbs',round(over-float(g[0]),1),'m, columns',len(cols))
