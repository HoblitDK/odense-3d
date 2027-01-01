"""Shared helpers for the sports landmarks (lm_stadium*.py): local frames, lettering as geometry, grids, fences, floodlights."""
import math,functools,numpy as np
from common import *
from meshio import Mesh,tri
from landmarks import bx,trim,beam
class Fr:
    """local frame: a along u, b along v, metres from the centre c"""
    def __init__(s,c,u,v): s.c,s.u,s.v=(np.asarray(k,float) for k in(c,u,v))
    def p(s,a,b): return s.c+s.u*a+s.v*b
    def poly(s,*q): return Polygon([s.p(*k) for k in q])
    def rect(s,a0,a1,b0,b1): return s.poly((a0,b0),(a1,b0),(a1,b1),(a0,b1))
    def loc(s,xy): return (np.asarray(xy,float)-s.c)@np.c_[s.u,s.v]
def oq(M,mat,P,hint,col,uv=None):
    """quad turned so that its face looks along hint (3d)"""
    P=np.array(P,float)
    if np.cross(P[1]-P[0],P[2]-P[0])@np.asarray(hint,float)<0: P=P[::-1]
    M.quad(mat,*P,col,uv)
def grid(M,mat,X,col,hint=(0,0,1)):
    """surface through an n x m array of 3d points, smooth normals. col: one colour or n x m colours"""
    X=np.asarray(X,float);n,m=X.shape[:2];i=np.arange(n*m).reshape(n,m);a,b,c,d=i[:-1,:-1].ravel(),i[1:,:-1].ravel(),i[1:,1:].ravel(),i[:-1,1:].ravel();F=np.r_[np.c_[a,b,c],np.c_[a,c,d]];P=X.reshape(-1,3)
    k=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]).sum(0)
    if k@np.asarray(hint,float)<0: F=F[:,::-1]
    M.add(mat,P,F,np.c_[P[:,0]+P[:,2],P[:,1]],np.asarray(col,float).reshape(-1,3) if np.ndim(col)==3 else col)
def quads(M,mat,Q,col):
    """many quads at once: Q k x 4 x 3"""
    Q=np.asarray(Q,float)
    if len(Q): k=np.arange(len(Q))[:,None]*4;M.add(mat,Q.reshape(-1,3),np.r_[k+[0,1,2],k+[0,2,3]],Q.reshape(-1,3)[:,:2],np.repeat(np.asarray(col,float),4,0) if np.ndim(col)==2 else col)
@functools.lru_cache(None)
def glyphs(t,bold=True):
    """text as polygons, height 1 (capitals), centred on x=0; returns (polygons, width)"""
    from PIL import Image,ImageDraw,ImageFont
    f=None
    for n in(('arialbd.ttf','DejaVuSans-Bold.ttf') if bold else('arial.ttf','DejaVuSans.ttf')):
        try: f=ImageFont.truetype(n,64);break
        except OSError: pass
    f=f or ImageFont.load_default();b=f.getbbox(t);w,h=b[2]+4,b[3]+8;im=Image.new('L',(w,h));ImageDraw.Draw(im).text((0,0),t,255,font=f);cap=f.getbbox('H');A=np.asarray(im)>127;R=[]
    for y in range(h):
        r=np.flatnonzero(np.diff(np.r_[0,A[y].astype(int),0]))
        R+=[box(x0,-y-1,x1,-y) for x0,x1 in zip(r[::2],r[1::2])]
    k=1/(cap[3]-cap[1]);return [Polygon(np.asarray(p.exterior.coords)@[[k,0],[0,k]]+[-b[2]*k/2,cap[3]*k],[np.asarray(r.coords)@[[k,0],[0,k]]+[-b[2]*k/2,cap[3]*k] for r in p.interiors]) for p in polys(unary_union(R).simplify(.9)) if p.area>3],b[2]*k
def text(M,t,m,d,z,h,col,o=.05,mat='frame',maxw=None,bold=True):
    """letters on a wall: m wall point below the middle of the text, d reading direction (the wall faces (dy,-dx)), h height of capitals"""
    G,w=glyphs(t,bold);h=min(h,maxw/w) if maxw else h;d=np.asarray(d,float);n=np.array([d[1],-d[0]]);m=np.asarray(m,float)+n*o
    for g in G: v,f=tri(g);M.add(mat,np.c_[m+d*v[:,:1]*h,z+v[:,1]*h],f,v,col)
def tube(M,mat,p,q,r0,r1,col,n=8):
    p,q=np.asarray(p,float),np.asarray(q,float);d=(q-p)/np.linalg.norm(q-p);a=np.cross(d,(0,0,1.) if abs(d[2])<.9 else (1.,0,0));a/=np.linalg.norm(a);b=np.cross(d,a);t=np.arange(n+1)*2*np.pi/n;c=np.cos(t)[:,None]*a+np.sin(t)[:,None]*b
    P=np.r_[p+c*r0,q+c*r1];i=np.arange(n);F=np.r_[np.c_[i,i+1,i+n+2],np.c_[i,i+n+2,i+n+1]];f=P[F[0]];
    if np.cross(f[1]-f[0],f[2]-f[0])@c[0]<0: F=F[:,::-1]
    M.add(mat,P,F,np.c_[np.tile(t*r0,2),np.repeat([0,np.linalg.norm(q-p)],n+1)],col,np.r_[c,c])
LIT=.1625  # a window number that always has its lamp on (see inst in materials.js)
def mast(M,p,z,h,dr,win=None,cols=5,rows=4,hero=True):
    """floodlight mast. dr: 2d direction of the light; win: Builder.win, the lamps then glow at night"""
    p=np.asarray(p,float);dr=np.asarray(dr,float);dr=dr/np.linalg.norm(dr);sd=np.array([-dr[1],dr[0]]);r=.012*h+.08;G=(196,200,202);tube(M,'concrete',(*p,z-.4),(*p,z+h),r,r*.5,G,8 if hero else 5);cw,ch=.92*h/43+.3,1.0*h/43+.25;W,Hh=cols*cw,rows*ch
    f=p+dr*(r+.25)
    if not hero: bx(M,'concrete',f,sd,dr,W,.3,z+h-Hh*.5,z+h+Hh*.5,(214,216,216),True);return
    bx(M,'metal',p,(1,0),(0,1),r*3.2,r*3.2,z-.4,z+.35,(150,152,150))
    for i in range(rows+1): bx(M,'metal',f-dr*.12,sd,dr,W+.3,.1,z+h-Hh/2+i*ch-.05,z+h-Hh/2+i*ch+.05,(120,126,130),True)
    for sg in(-1,0,1): bx(M,'metal',f-dr*.2+sd*sg*W*.42,sd,dr,.12,.12,z+h-Hh/2-.2,z+h+Hh/2+.2,(120,126,130),True)
    for i in range(rows):
        for j in range(cols):
            c=f+sd*(j-(cols-1)/2)*cw;y=z+h-Hh/2+i*ch+.1;bx(M,'frame',c,sd,dr,cw*.8,.28,y,y+ch*.82,(188,192,194),True)
            if win is not None: win.append((*(c+dr*.15),y+.04,*dr,cw*.74,ch*.74,3,206,210,212,LIT))
            else: oq(M,'frame',[(*(c+sd*k*cw*.34+dr*.145),y+ch*e) for k,e in((-1,.08),(1,.08),(1,.74),(-1,.74))],(*dr,0),(236,240,240))
    for k in range(int(h/1.2)): # ladder
        if k%2: bx(M,'metal',p-dr*(r+.12),sd,dr,.4,.03,z+2.5+k*1.2-1.2,z+2.54+k*1.2-1.2,(120,126,130),True)
def mesh_fence(M,a,b,za,zb,h,col=(60,92,70),step=.28,post=2.9,lo=0):
    """straight piece of wire-mesh fence, thin two-sided strips that read as netting"""
    a,b=np.asarray(a,float),np.asarray(b,float);L=np.linalg.norm(b-a)
    if L<.2: return
    d=(b-a)/L;Z=lambda x:za+(zb-za)*x/L;n=max(1,round(L/post));Q=[]
    for i in range(n+1): bx(M,'metal',a+d*L*i/n,d,(-d[1],d[0]),.07,.07,Z(L*i/n)-.2,Z(L*i/n)+h+.05,col)
    for x in np.arange(step/2,L,step): p=a+d*x;Q.append([(*(p-d*.011),Z(x)+lo),(*(p+d*.011),Z(x)+lo),(*(p+d*.011),Z(x)+h),(*(p-d*.011),Z(x)+h)])
    for y in np.arange(lo+.05,h+.02,.36): w=.03 if y+.36>h+.02 else .011;Q.append([(*a,za+y-w),(*b,zb+y-w),(*b,zb+y+w),(*a,za+y+w)])
    quads(M,'fabric',Q,col)
