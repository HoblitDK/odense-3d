"""Buildings of the station quarter: Odense Banegård Center, the old station of 1914, the railway museum, Odeon, TBT Tower, Cabinn, Fyens Stiftstidende, Postområde Fyn.
Outlines and tagged heights from OpenStreetMap; looks from photos with a free licence on Wikimedia Commons. Heights and bays without a tag are ESTIMATED."""
import math,random,copy,numpy as np,shapely
from common import *
from meshio import tri
from landmarks import bx,trim,beam
from lm_station import ob,ln,tube,clock,zb,geo,strip3,wire
import surfaces
PANED,DANNE,SASH,TALL,SHOP,DOOR,GDOOR,SQUARE=range(8)
ORI=shapely.geometry.polygon.orient
GL=(56,68,78);DK=(44,48,52);WH=(240,240,236)
def R_(x0,x1,y0,y1,nx=1,ny=1,ty=TALL,fc=DK,rec=.2,**k): return dict(x0=x0,x1=x1,y0=y0,y1=y1,nx=nx,ny=ny,ty=ty,fc=fc,rec=rec,**k)
def grid(L,z,floors,fh,bay,w,h,sill,ty=SQUARE,fc=DK,m=.6,rec=.16,**k):
    """regular windows: list of openings for a wall of length L"""
    n=int((L-2*m)/bay)
    return [R_(L/2+(i-(n-1)/2)*bay-w/2,L/2+(i-(n-1)/2)*bay+w/2,z+f*fh+sill,z+f*fh+sill+h,1,1,ty,fc,rec,**k) for f in range(floors) for i in range(n)]
def fac(s,M,hero,a,b,z0,z1,mat,col,regs=(),fw=None,uv0=0):
    """wall from a to b (outside on the right) with real openings. fw=(bays,floors,y0,y1): far copy with drawn windows; otherwise openings become dark glass panels"""
    a,b=np.asarray(a,float),np.asarray(b,float);L=np.linalg.norm(b-a)
    if L<.05 or z1-z0<.02: return
    d=(b-a)/L;n=np.array([d[1],-d[0]]);pt=lambda x,z,o=0:(*(a+d*x+n*o),z)
    def q(x0,x1,y0,y1,m=mat,c=col,o=0): M.quad(m,pt(x0,y0,o),pt(x1,y0,o),pt(x1,y1,o),pt(x0,y1,o),c,[(x0+uv0,y0),(x1+uv0,y0),(x1+uv0,y1),(x0+uv0,y1)]) if x1-x0>.004 and y1-y0>.004 else None
    regs=[r for r in regs if r['x0']>=0 and r['x1']<=L+1e-6 and r['x1']-r['x0']>.2 and r['y1']-r['y0']>.2]
    if not hero:
        if fw and regs:
            nb,nf,y0,y1=fw;q(0,L,z0,y0);q(0,L,y1,z1);M.quad(mat+'_w',pt(0,y0),pt(L,y0),pt(L,y1),pt(0,y1),col,[(0,y0),(L,y0),(L,y1),(0,y1)],uv1=[(0,0),(nb,0),(nb,nf),(0,nf)]);return
        q(0,L,z0,z1)
        for r in regs: q(r['x0'],r['x1'],r['y0'],r['y1'],'glassroof' if r.get('kind')!='panel' else 'cladding',GL if r.get('kind')!='panel' else r['col'],.06)
        return
    ys=sorted({z0,z1,*[min(max(r[k],z0),z1) for r in regs for k in('y0','y1')]})
    for y0,y1 in zip(ys,ys[1:]):
        x=0
        for r in sorted([r for r in regs if r['y0']<y1-1e-4 and r['y1']>y0+1e-4],key=lambda r:r['x0']): q(x,r['x0'],y0,y1);x=max(x,r['x1'])
        q(x,L,y0,y1)
    for r in regs:
        x0,x1,y0,y1,rec=r['x0'],r['x1'],r['y0'],r['y1'],r['rec'];c=tuple(v*.88 for v in col)
        if rec>.03: s.reveal(M,pt,mat,c,x0,x1,y0,y1,rec)
        if r.get('arch'):
            w=x1-x0;cx=(x0+x1)/2;cy=y1-w/2;A=[math.pi*k/12 for k in range(13)]
            for sg in(1,-1):
                P=Polygon([(cx+sg*w/2,cy)]+[(cx+sg*math.cos(t)*w/2,cy+math.sin(t)*w/2) for t in A[:7]]+[(cx+sg*w/2,y1)]).buffer(0)
                for g in polys(P): v,f=tri(g);M.add(mat,[pt(*e,.0) for e in v],f,v,col)
            ring=[(math.cos(t),math.sin(t)) for t in A];M.add('granite' if r.get('stone') else mat,[pt(cx+e*(w/2+k),cy+g*(w/2+k),.05) for k in(0,.38) for e,g in ring],[f for i in range(12) for f in((i,13+i,14+i),(i,14+i,i+1))],[(e,g) for k in(0,.38) for e,g in ring],r.get('stone') or tuple(v*.8 for v in col))
        if r.get('kind')=='panel': q(x0,x1,y0,y1,r.get('mat','cladding'),r['col'],-rec);continue
        nx,ny=r['nx'],r['ny'];w,h=(x1-x0)/nx,(y1-y0)/ny
        for i in range(nx):
            for j in range(ny): s.addwin(a+d*(x0+w*(i+.5))-n*(rec-.02),y0+h*j,n,w,h,r['ty'] if not(j==0 and r.get('door') and abs(i-(nx-1)/2)<r['door']) else GDOOR,r['fc'],i*7+j,r.get('shop') if j==0 else None)
        if r.get('sill'): trim(M,'granite',a+d*(x0+x1)/2+n*.03,d,n,x1-x0+.12,.14,y0-.08,y0,r['sill'])
def edges(p):
    c=np.array(ORI(p,1).exterior.coords);return [(a,b) for a,b in zip(c,c[1:]) if np.linalg.norm(b-a)>.05]
def roof(M,p,z,col=(92,94,96),par=.5,pc=(120,122,122),mat='felt'):
    M.flat(mat,p,z,col)
    if par:
        for q in polys(p.difference(p.buffer(-.3,join_style='mitre'))): M.flat('metal',q,z+par,pc)
        for q in polys(p.buffer(-.3,join_style='mitre')):
            for a,b in edges(q): M.quad('felt',(*b,z),(*a,z),(*a,z+par),(*b,z+par),col)
def plant(M,p,z,n,seed,hmax=2.2):
    """machine boxes on a flat roof"""
    R=random.Random(seed);a,b,c,d=p.bounds
    for _ in range(n*6):
        q=(R.uniform(a,c),R.uniform(b,d));w,l=R.uniform(1.5,5),R.uniform(1.5,4)
        if n and p.buffer(-3.5).contains(Point(q)): bx(M,'cladding',q,(1,.06),(-.06,1),w,l,z,z+R.uniform(.7,hmax),(150,154,156));n-=1
def line(p,k=0): return edges(p)
# ---------- Odense Banegård Center ----------
OBC=27862489;OR=(214,182,142);ZN=(124,134,142)
def obc_parts():
    o=poly_of(ob(OBC));up=poly_of(ob(197567451));cut=Polygon([(800,529.6),(811,529.6-.9),(861.1,531.2),(861.1,604.6),(890,606),(890,660),(800,660)]);S=max(polys(o.difference(cut).difference(ln(274374670).buffer(1.2))),key=lambda q:q.area)
    N=o.intersection(Polygon([(800,602.6),(856.5,604.7),(890,606),(890,660),(800,660)]));rot=N.intersection(Polygon([(847.2,622.9),(879.3,625.15),(884,660),(840,660)]));N=max(polys(N.difference(rot)),key=lambda q:q.area)
    return S.simplify(.05),up,N.simplify(.05),max(polys(rot),key=lambda q:q.area)
def obc(s,b,M,hero):
    b.minh=9.                                                   # tells the passage cutter to leave this model alone: its openings are made here
    S,up,N,rot=obc_parts();G=zb((845,500));T=G+15.6;zs=22.6;bed=zb((835,578))
    sg=lambda a,d,n,x,z,w,h,t,l:s.signs.append([*(a+d*x+n*.16),z,*n,w,h,t,l])
    # --- south building: yellow-orange brick, large glazed bays, grey metal top floor set back
    for a,e in edges(S):
        L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]]);rg=[];fw=None;z0=min(zb(a),zb(e))-.5
        if n[1]<-.8 and L>40: # main front towards the square
            rg=[R_(2.6,7.9,G+.15,G+3.9,3,1,SHOP,DK,.5,shop=(1,.3)),R_(2.6,7.9,G+4.2,G+10.6,3,3,TALL,DK,.5),R_(9.7,15,G+.15,G+3.9,3,1,SHOP,DK,.5,shop=(1,.7)),R_(9.7,15,G+4.2,G+10.6,3,3,TALL,DK,.5),
                R_(20.5,L-.8,G+.1,G+3.9,14,1,SHOP,DK,.9,shop=(2,.5)),R_(20.5,L-.8,G+4.1,G+11,14,3,TALL,DK,.9)]
            sg(a,d,n,39,G+12.1,26,1.55,'ODENSE BANEGÅRD CENTER',0);clock(M,a+d*8.8+n*.05,n,G+13,1.5,OR,(52,54,56),(2,42))
            for i in range(12): t=i*math.pi/6;c=a+d*(8.8+math.sin(t)*1.75)+n*.08;bx(M,'metal',c,d,n,.14,.12,G+13+math.cos(t)*1.75-.22,G+13+math.cos(t)*1.75+.22,(52,54,56))
            bx(M,'brick',a+d*17.6+n*.02,d,n,.5,.3,z0,T,tuple(v*.7 for v in OR))
            if hero:
                bx(M,'metal',a+d*38+n*1.1,d,n,35,2.2,G+3.95,G+4.15,(60,64,68),True)
                for x in np.arange(21,56,4.4): tube(M,'metal',a+d*x+n*.25,G,G+11,.13,.13,8,(170,176,178),False)
        elif n[1]<-.8 and L>8: # eastern part: shops below, ribbon windows above
            k=max(1,round(L/6.2));w=L/k
            rg=[R_(w*i+.7,w*(i+1)-.7,G+.15,G+3.7,3,1,SHOP,DK,.35,shop=((i*2+int(L))%4,(i*.37)%1)) for i in range(k)]+[R_(w*i+.7,w*(i+1)-.7,G+4.9+f*3.5,G+6.7+f*3.5,3,1,SQUARE,DK,.25) for f in range(3) for i in range(k)]
        elif L>6:
            k=max(1,round(L/6));w=L/k;y=zb((a+e)/2);back=n[1]>.8
            rg=[R_(w*i+.9,w*(i+1)-.9,y+.5,y+3.0,2,1,SQUARE,DK,.25) for i in range(k) if (i+1)%4]+[R_(w*i+.9,w*(i+1)-.9,G+4.9+f*3.5,G+6.6+f*3.5,3,1,SQUARE,DK,.25) for f in range(3) for i in range(k) if not(back and f==2 and np.array((a+e)/2)[0]<861)]
            if back and a[0]<862: rg=[r for r in rg if r['y1']<zs-1.2]
        fac(s,M,hero,a,e,z0,T,'brick',OR,rg)
        if hero and L>3: trim(M,'metal',(a+e)/2+n*.04,d,n,L,.12,T-.12,T+.02,(90,94,98));trim(M,'granite',(a+e)/2+n*.03,d,n,L,.06,z0,min(zb(a),zb(e))+.35,(120,112,104)) if not rg else None
    roof(M,S,T,(104,106,108),.0);top=max(polys(S.buffer(-3.4,join_style='mitre')),key=lambda q:q.area).simplify(.6);Z=T+4.3
    for a,e in edges(top):
        L=np.linalg.norm(e-a);k=max(1,int(L/5.2));w=L/k;fac(s,M,hero,a,e,T,Z,'cladding',ZN,[R_(w*i+.5,w*(i+1)-.5,T+1.5,T+2.9,3,1,SQUARE,DK,.1) for i in range(k)] if L>8 else [])
        d=(e-a)/L;n=np.array([d[1],-d[0]])
        if hero:
            for x in np.arange(.3,L,.9): bx(M,'metal',a+d*x+n*.02,d,n,.05,.06,T+3,Z,(104,114,122))
        bx(M,'metal',(a+e)/2+n*.3,d,n,L+.6,.7,Z-.05,Z+.25,(96,104,110),True)
    M.flat('metalroof',top,Z+.2,(128,136,142));plant(M,top,Z+.2,9,4)
    c=np.array([843.,512.5]);bx(M,'cladding',c,(1,.07),(-.07,1),3.6,3.6,T,Z+3.6,(126,150,166));hero and [s.addwin(c+np.array([0,-1.84]),T+.6+i*2.3,np.array([0,-1.]),3.2,2.2,TALL,DK,i) for i in range(3)]
    for x in(823,): tube(M,'metal',(x,506.5),T,T+8,.05,.04,6,(230,230,230))
    obc_hall(s,b,M,hero)
def obc_hall(s,b,M,hero):
    """the hall across the tracks and what stands north of it; the south building is made in lm_obc.py"""
    S,up,N,rot=obc_parts();G=zb((845,500));T=G+15.6;zs=22.6;bed=zb((835,578))
    sg=lambda a,d,n,x,z,w,h,t,l:s.signs.append([*(a+d*x+n*.16),z,*n,w,h,t,l])
    # --- the hall across the tracks: white wall with a window band, dark underside, low curved roof
    E=edges(up);H1=zs+5.9
    for a,e in E:
        L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]])
        if abs(n[0])<.6: fac(s,M,hero,a,e,zs,H1,'cladding',(222,222,216));continue
        k=max(1,round(L/4.4));w=L/k;fac(s,M,hero,a,e,zs,H1,'cladding',(232,232,226),[R_(w*i+.35,w*(i+1)-.35,zs+1.5,zs+3.7,2,1,SQUARE,DK,.12) for i in range(k)] if L>3.5 else [])
        bx(M,'metal',(a+e)/2+n*.5,d,n,L,1.0,zs-.15,zs+.5,(70,74,78),True);bx(M,'metal',(a+e)/2+n*.12,d,n,L,.24,H1-.1,H1+.3,(150,156,160),True)
    M.flat('cladding',up,zs,(58,60,62),True)
    q=np.array(up.minimum_rotated_rectangle.exterior.coords)[:4];A=q[1]-q[0],q[2]-q[1];i=0 if np.linalg.norm(A[0])>np.linalg.norm(A[1]) else 1;U,V=A[i],A[1-i];o=q[0] if i==0 else q[1];u=U/np.linalg.norm(U);LU,LV=np.linalg.norm(U),np.linalg.norm(V);v=V/LV;K=10
    pr=[(LV*j/K,H1+.2+2.7*math.sin(math.pi*j/K)**.8) for j in range(K+1)]
    for (x0,y0),(x1,y1) in zip(pr,pr[1:]):
        P=[(*(o+v*x0),y0),(*(o+u*LU+v*x0),y0),(*(o+u*LU+v*x1),y1),(*(o+v*x1),y1)];nz=np.cross(np.subtract(P[1],P[0]),np.subtract(P[3],P[0]))[2];M.quad('metalroof',*(P if nz>0 else P[::-1]),(196,200,200))
    for e0,sgn in((o,-1),(o+u*LU,1)):
        V3=[(*(e0+v*x),y) for x,y in pr];M.add('cladding',V3,[(0,j,j+1) for j in range(1,K)]+[(0,j+1,j) for j in range(1,K)],[(0,0)]*len(V3),(214,214,208),(*(u*sgn),0))
    for x in np.arange(9,LU-6,12): bx(M,'cladding',o+u*x+v*LV*.5,u,v,5,9,H1+2.4,H1+3.5,(168,176,180))
    W=[w['l'].buffer(w['w']/2-1.6) for w in s.ways if w['l'].distance(up)<6 and w['id'] not in(25111483,)];rl=[l for l,t,i in geo()['rail'] if l.distance(up)<5]
    for y in np.arange(4,LU-1,1.) : # columns stand where neither track nor path runs
        for x in(3.5,LV*.34,LV*.66,LV-3.5):
            p=Point(o+u*y+v*x)
            if all(l.distance(p)>2.3 for l in rl) and all(l.distance(p)>2.6 for l in W) and all(p.distance(c)>7.5 for c in COLS(b)): COLS(b).append(p);z=zb(p.coords[0]);tube(M,'concrete',p.coords[0],z-.3,zs,.38,.38,10 if hero else 6,(190,188,182),False)
    b.cols=[]
    if hero: # strip lights under the hall, seen from road and platforms
        for y in np.arange(5,LU-3,8.):
            for x in(6,LV/2,LV-6): c=o+u*y+v*x;[s.addwin(c+w*.12,zs-.3,w,2.4,.22,TALL,(235,235,230),3) for w in(u,-u)];bx(M,'cladding',c,u,v,.2,2.5,zs-.3,zs,(220,220,214),True)
    # escalator tunnels from the platforms up into the hall (OSM steps)
    for i in(129517469,129517470,129517471):
        g=ob(i)['g'];a,e=(g[0],g[-1]) if g[0][0]<g[-1][0] else (g[-1],g[0]);L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([-d[1],d[0]])
        if L<12: a=e-d*19;L=19
        z0,z1=zb(a)+.85,zs+.4
        for w in(-1.7,1.7):
            P=[(*(a+n*w),z0-.1),(*(e+n*w),z1-.5),(*(e+n*w),z1+3.0),(*(a+n*w),z0+2.9)]
            for f in(P,P[::-1]): M.quad('railglass',*f,(150,170,178))
            beam(M,'metal',(*(a+n*w),z0),(*(e+n*w),z1-.4),.3,(84,90,94));beam(M,'metal',(*(a+n*w),z0+2.9),(*(e+n*w),z1+3.0),.18,(84,90,94))
        P=[(*(a-n*1.8),z0+3),(*(e-n*1.8),z1+3.1),(*(e+n*1.8),z1+3.1),(*(a+n*1.8),z0+3)];M.quad('metalroof',*P,(150,156,160));M.quad('metalroof',*P[::-1],(120,124,128))
        N_=int((z1-z0)/.19)
        for k in range(N_ if hero else 0): bx(M,'metal',a+d*L*(k+.5)/N_,d,n,L/N_+.03,2.9,z0+(z1-z0)*k/N_-.25,z0+(z1-z0)*(k+1)/N_-.3,(92,96,98),True)
        if not hero: M.quad('cladding',(*(a-n*1.5),z0),(*(e-n*1.5),z1),(*(e+n*1.5),z1),(*(a+n*1.5),z0),(92,96,98))
    return # the north wing and the round car park are made in lm_obc.py; the lines below to the end of this function are no longer used and can go
    # --- north building: brick below, parking decks behind dark louvres, brick tower with glazed stair
    GN=zb((825,630));TN=GN+15.4;RB=(162,104,82)
    for a,e in edges(N):
        L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]]);z0=min(zb(a),zb(e))-.5
        if n[0]<-.8 and L>8: fac(s,M,hero,a,e,z0,TN,'brick',OR,[R_(L/2-1.7,L/2+1.7,TN-9,TN-2.6,1,1,rec=.35,kind='panel',mat='brick',col=(150,92,62))]);[bx(M,'brick',a+d*(L/2+x)+n*.05,d,n,.25,.3,TN-9.4+abs(x),TN-2.2,(176,112,72)) for x in(-1.9,1.9)];continue
        if L<7: fac(s,M,hero,a,e,z0,TN,'brick',RB);continue
        k=max(1,round(L/5.5));w=L/k;rg=[R_(w*i+.5,w*(i+1)-.5,GN+.9,GN+3.0,3,1,SQUARE,DK,.25) for i in range(k)]+[R_(1.2,L-1.2,GN+4.4,TN-.5,1,1,rec=.3,kind='panel',col=(74,82,92))];fac(s,M,hero,a,e,z0,TN,'brick',RB,rg)
        if hero:
            for y in np.arange(GN+4.6,TN-.6,.42): bx(M,'metal',(a+e)/2-n*.12,d,n,L-2.5,.14,y,y+.07,(104,112,122))
            for x in np.arange(1.3,L-1,2.7): bx(M,'metal',a+d*x-n*.05,d,n,.09,.12,GN+4.4,TN-.5,(60,66,74))
        if n[1]>.5 and L>20: sg(a,d,n,L*.5,TN-2.3,15,1.3,'ODENSE BANEGÅRD CENTER',1);sg(a,d,n,L*.28,GN+3.35,5,.7,'BUSTERMINAL',0)
    roof(M,N,TN,(116,116,114),.0)
    for a,e in edges(N):
        L=np.linalg.norm(e-a)
        if L>3: beam(M,'metal',(*a,TN+1.1),(*e,TN+1.1),.06,(120,126,130));hero and [bx(M,'metal',a+(e-a)*t,(1,0),(0,1),.05,.05,TN,TN+1.1,(120,126,130)) for t in np.arange(0,1,2/L)]
    for i in range(5): M.flat('paint',Polygon([(812+i*14,608.5+i*.7),(812.12+i*14,608.5+i*.7),(811.8+i*14,614+i*.7),(811.68+i*14,614+i*.7)]),TN+.03,(230,230,224)) if hero else None
    c=np.array([839.,622.]);d=np.array([.998,.055]);n=np.array([-d[1],d[0]]) # stair tower by the north entrance
    bx(M,'brick',c,d,n,7.6,5,GN-.4,TN+3.6,RB);a=c-d*-2.3+n*2.55
    if hero: [s.addwin(c-d*(-1.15+1.15*2*i)+n*2.56,GN+.1+j*3.3,n,2.2,3.2,TALL if j else GDOOR,DK,i+j) for i in(0,1) for j in range(5)]
    else: M.quad('glassroof',*[(*(c+d*x+n*2.56),z) for x,z in((2.3,GN),(-2.3,GN),(-2.3,TN),(2.3,TN))],GL)
    # round car ramp, open at street level: the service road runs below it
    zr=GN+4.7;C=[(a,e) for a,e in edges(rot) if not(abs((e-a)[1]/np.linalg.norm(e-a))<.1 and a[0]>e[0]-99 and ((a+e)/2)[1]<626)]
    for a,e in C:
        L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]])
        for f in range(4): y=zr+f*2.9;M.quad('concrete',(*a,y-.3),(*e,y-.3),(*e,y+1.05),(*a,y+1.05),(186,180,170))
        if hero or L>3:
            for f in range(3): y=zr+f*2.9;bx(M,'metal',(a+e)/2-n*.1,d,n,L,.05,y+1.6,y+1.66,(110,116,120))
    for f in range(4): M.flat('concrete',rot,zr+f*2.9-.25,(150,146,140),True);M.flat('felt',rot,zr+f*2.9+.05,(120,120,118))
    rd=ln(330470305)
    for x,y in((852,633.5),(858,637.5),(868,637.5),(874.5,633.5),(863,638.5)):
        if rd.distance(Point(x,y))>2.6: tube(M,'concrete',(x,y),GN-.3,zr-.25,.35,.35,8,(182,178,170),False)
def COLS(b):
    if not hasattr(b,'cols'): b.cols=[]
    return b.cols
# ---------- Odense Gamle Banegård, 1914 ----------
BR=(168,104,84);CU=(122,168,146);SL=(70,70,78);LT=(214,200,178)
def mansard(M,c,u,v,L,W,z,h1,i1,h2,ov=.45):
    """steep lower slope and flat hipped top; returns the lower slope for dormers"""
    P=lambda x,y,h:(*(c+u*x+v*y),h);a,b=L/2+ov,W/2+ov;k,l=L/2-i1,W/2-i1;r=max(k-l*.95,.6)
    for A,B,C,D in(((-a,-b),(a,-b),(k,-l),(-k,-l)),((a,-b),(a,b),(k,l),(k,-l)),((a,b),(-a,b),(-k,l),(k,l)),((-a,b),(-a,-b),(-k,-l),(-k,l))):
        w=math.dist(A,B);e=(w-math.dist(C,D))/2;t=math.hypot(h1,i1+ov);M.quad('tile',P(*A,z),P(*B,z),P(*C,z+h1),P(*D,z+h1),SL,[(0,0),(w,0),(w-e,t),(e,t)])
    k+=.18;l+=.18;t=math.hypot(h2,l)
    for A,B,C,D in(((-k,-l),(k,-l),(r,0),(-r,0)),((k,l),(-k,l),(-r,0),(r,0))): w=math.dist(A,B);M.quad('tile',P(*A,z+h1),P(*B,z+h1),P(*C,z+h1+h2),P(*D,z+h1+h2),SL,[(0,0),(w,0),(w-(k-r),t),(k-r,t)])
    for sg in(1,-1): M.add('tile',[P(sg*k,-sg*l,z+h1),P(sg*k,sg*l,z+h1),P(sg*r,0,z+h1+h2)],[(0,1,2)],[(0,0),(2*l,0),(l,math.hypot(k-r,h2))],SL)
    bx(M,'copper',c,u,v,2*r+.5,.5,z+h1+h2-.12,z+h1+h2+.1,CU)
    for sg in(1,-1): bx(M,'copper',c+u*sg*r,u,v,1.5,1.5,z+h1+h2-.5,z+h1+h2+.7,CU);bx(M,'copper',c+u*sg*r,u,v,1.9,1.9,z+h1+h2+.7,z+h1+h2+.85,(108,150,130))
def dorm(s,M,hero,p,n,z,w=1.25,h=1.45,dp=2.2):
    """copper clad dormer with a rounded top"""
    d=np.array([-n[1],n[0]]);A=[math.pi*k/6 for k in range(7)];pr=[(w/2+.18,0),(w/2+.18,h)]+[(math.cos(t)*(w/2+.18),h+math.sin(t)*.45) for t in A[1:-1]]+[(-w/2-.18,h),(-w/2-.18,0)]
    F=lambda x,y,o:(*(p+d*x+n*o),z+y)
    for (x0,y0),(x1,y1) in zip(pr,pr[1:]): M.quad('copper',F(x0,y0,0),F(x0,y0,-dp),F(x1,y1,-dp),F(x1,y1,0),CU)
    v,f=tri(Polygon(pr));M.add('copper',[F(x,y,0) for x,y in v],f if np.cross(np.subtract(F(*v[f[0][1]],0),F(*v[f[0][0]],0)),np.subtract(F(*v[f[0][2]],0),F(*v[f[0][0]],0)))@np.array([*n,0])>0 else f[:,::-1],v,CU)
    if hero: s.addwin(p+n*.03,z+.12,n,w-.1,h-.1,PANED,WH,5)
    else: M.quad('glassroof',F(-w/2+.1,.15,.04),F(w/2-.1,.15,.04),F(w/2-.1,h,.04),F(-w/2+.1,h,.04),GL)
def gamle(s,b,M,hero):
    from buildings import obb
    def fr(i): c,u,v,L,W,_=obb(poly_of(ob(i)));u=u*np.sign(u[0]) if abs(u[0])>.7 else v*np.sign(v[0]) if abs(v[0])>.7 else u;q=np.array(poly_of(ob(i)).exterior.coords);v=np.array([-u[1],u[0]]);return (u*((q@u).max()+(q@u).min())/2+v*((q@v).max()+(q@v).min())/2,u,v,np.ptp(q@u),np.ptp(q@v))
    G=float(np.median(dtm(*shapely.get_coordinates(b.p).T)))+.25;z0=G-.9;_,u,v,_,_=fr(383066940);o=np.array(b.p.centroid.coords[0])
    def rec(c,L,W): return [c-u*L/2-v*W/2,c+u*L/2-v*W/2,c+u*L/2+v*W/2,c-u*L/2+v*W/2]
    def rust(a,e,z1,n=1): # brick corner pilasters with joints
        if not hero: return
        L=np.linalg.norm(e-a);d=(e-a)/L;m=np.array([d[1],-d[0]])
        for x in(.75,L-.75)[:2]:
            for k,y in enumerate(np.arange(G+.6,z1-1.0,.5)): trim(M,'brick',a+d*x+m*.06,d,m,1.4-(k%2)*.12,.12,y,y+.42,tuple(c*(.96 if k%2 else 1.03) for c in BR),False)
    def band(a,e,z,h,w,col,mat='brick'): L=np.linalg.norm(e-a);d=(e-a)/L;m=np.array([d[1],-d[0]]);trim(M,mat,(a+e)/2+m*w/2,d,m,L+2*w,w,z,z+h,col)
    # wings: one tall storey, white many-paned windows, mansard with copper dormers
    cw,_,_,LW,_=fr(383066940);cc,_,_,LC,WC=fr(383066942);WW=17.6;E=6.9
    for sg in(-1,1):
        x0=(LC/2)*sg+(cc-cw)@u;x1=sg*LW/2;L=abs(x1-x0);c=cw+u*(x0+x1)/2;q=rec(c,L,WW)
        for i,(a,e) in enumerate(zip(q,q[1:]+q[:1])):
            if (i==1 and sg<0) or (i==3 and sg>0): continue
            l=np.linalg.norm(e-a);nb=max(2,round((l-3)/3.3));w=(l-3.4)/nb;rg=[R_(1.7+w*(k+.5)-.8,1.7+w*(k+.5)+.8,G+1.1,G+4.6,1,2,PANED,WH,.14,sill=LT) for k in range(nb)];fac(s,M,hero,a,e,z0,G+E,'brick',BR,rg);rust(a,e,G+E)
            d=(e-a)/l;n=np.array([d[1],-d[0]]);band(a,e,z0,1.45,.1,(132,122,112),'granite');band(a,e,G+E-1.15,.22,.1,LT,'plaster');band(a,e,G+E-.45,.45,.38,(196,104,78))
            if hero:
                for r in rg: trim(M,'brick',a+d*(r['x0']+r['x1'])/2+n*.04,d,n,2.1,.08,r['y1']+.02,r['y1']+.34,(160,76,56))
            for k in range(nb): dorm(s,M,hero,a+d*(1.7+w*(k+.5))-n*.15,n,G+E+.75)
        mansard(M,c+u*(-sg)*1.5,u,v,L+3-.0,WW,G+E,3.9,2.1,3.4)
        for dx in(-L*.2,L*.18): p=c+u*dx-v*1.2;bx(M,'brick',p,u,v,1.1,.8,G+E+5,G+E+8.6,BR);bx(M,'copper',p,u,v,1.3,1.0,G+E+8.6,G+E+8.9,CU)
        if hero: # roof windows in the upper slope
            for k in range(4):
                for sd in(-1,1): p=c+u*((k-1.5)*L/5)+v*sd*(WW/2-2.1-2.6);h=G+E+3.9+3.4*2.6/(WW/2-1.9);P=[(*(p+u*x+v*sd*y),h-y*3.4/(WW/2-1.9)+.12) for x,y in((-.5,.9),(.5,.9),(.5,-.9),(-.5,-.9))];M.quad('glassroof',*(P if sd<0 else P[::-1]),(70,80,90))
    # centre: higher, big mansard; the middle bay steps forward with three arched doors and a pediment
    WC=min(WC,26.5);q=rec(cc,LC,WC);E2=11.9;cf,_,_,LF,WF=fr(383066953)
    LF=min(LF,23.2)
    for i,(a,e) in enumerate(zip(q,q[1:]+q[:1])):
        l=np.linalg.norm(e-a);d=(e-a)/l;n=np.array([d[1],-d[0]]);nb=max(3,round((l-3)/3.6));w=(l-3.2)/nb;rg=[R_(1.6+w*(k+.5)-.8,1.6+w*(k+.5)+.8,y,y+h,1,t,PANED,WH,.14,sill=LT) for k in range(nb) for y,h,t in((G+1.1,3.5,2),(G+7.4,1.7,1))]
        if i in(1,3): rg=[r for r in rg if r['y0']>G+7]
        fac(s,M,hero,a,e,z0,G+E2,'brick',BR,rg);rust(a,e,G+E2);band(a,e,z0,1.45,.1,(132,122,112),'granite');band(a,e,G+6.6,.3,.12,LT,'plaster');band(a,e,G+E2-.5,.5,.45,(196,104,78))
        for k in range(nb): dorm(s,M,hero,a+d*(1.6+w*(k+.5))-n*.1,n,G+E2+.8) if i!=0 or not 2<k<nb-3 and abs(1.6+w*(k+.5)-l/2)>LF/2+.5 else None
    mansard(M,cc,u,v,LC,WC,G+E2,4.9,2.6,4.4)
    for dx,dy in((-9,0),(9,0)): p=cc+u*dx+v*dy;bx(M,'brick',p,u,v,1.5,1.0,G+E2+7.5,G+E2+10.3,BR);bx(M,'copper',p,u,v,1.8,1.3,G+E2+10.3,G+E2+10.7,CU)
    yf=((cc-v*WC/2)-np.array(cf))@v;f0=cc-v*(WC/2+1.3);a,e=f0-u*LF/2,f0+u*LF/2;cx=LF/2
    dr=[R_(cx+x-1.55,cx+x+1.55,G+.05,G+5.9,2,2,TALL,(52,46,42),.7,arch=1,stone=LT,door=1) for x in(-5.2,0,5.2)];wn=[R_(cx+x-.8,cx+x+.8,G+7.5,G+9.2,1,1,PANED,WH,.15,sill=LT) for x in(-8.6,-5.2,-1.1+1.1,5.2,8.6)]
    fac(s,M,hero,a,e,z0,G+E2+.1,'brick',BR,dr+wn);d,n=u,-v
    for p,r in((a+v*1.5,a),(e,e+v*1.5)): fac(s,M,hero,p,r,z0,G+E2+.1,'brick',BR)
    for x in(-10.6,-7.3,-2.6,2.6,7.3,10.6): # paired pilasters with stone bases and capitals
        for k in((-.45,.45) if abs(x)<9 and hero else (0,)): p=f0+u*(x+k)+n*.14;bx(M,'brick',p,d,n,.7,.3,G+.9,G+9.8,(190,98,74));bx(M,'granite',p,d,n,.9,.42,G-.3,G+.9,LT);bx(M,'granite',p,d,n,.9,.42,G+9.8,G+10.3,LT)
    bx(M,'granite',f0+n*.1,d,n,LF+.3,.3,G+6.5,G+6.95,LT);bx(M,'brick',f0+n*.2,d,n,LF+.5,.5,G+10.3,G+11.1,(186,94,70));bx(M,'granite',f0+n*.35,d,n,LF+1.0,.8,G+11.1,G+11.6,LT)
    zt=G+11.6;hp=4.2;P=lambda x,y,o:(*(f0+u*x+n*o),zt+y);M.add('brick',[P(-LF/2,0,.05),P(LF/2,0,.05),P(0,hp,.05)],[(0,1,2)],[(0,0),(LF,0),(LF/2,hp)],BR)
    for sg in(-1,1):
        A,B=(sg*(LF/2+.5),0),(0,hp+.25);beam(M,'granite',P(*A,.35),P(*B,.35),.5,LT);r=[P(*A,.7),P(*B,.7),P(*B,-9),P(*A,-9)];M.quad('copper',*(r if sg>0 else r[::-1]),CU)
    tube_=f0+n*.1;clock(M,tube_,n,zt+1.75,.85,(232,226,208),DK,(10,10));M.add('granite',[P(math.sin(t)*r,1.75+math.cos(t)*r,.09) for r in(.85,1.15) for t in np.arange(0,6.3,math.pi/8)],[f for i in range(16) for f in((i,i+1,18+i),(i,18+i,17+i))],[(0,0)]*34,LT,(*n,0))
    bx(M,'granite',f0+n*1.0,d,n,LF-3,2.0,z0,G+.02,(178,172,162));bx(M,'granite',f0+n*1.3,d,n,LF-2,2.9,z0,G-.14,(168,162,152))
    if hero:
        for x in(-7.6,-2.6,2.6,7.6): p=f0+u*x+n*.42;bx(M,'metal',p,d,n,.3,.3,G+3.4,G+4.1,(50,58,54));s.addwin(p+n*.16,G+3.45,n,.24,.6,TALL,(50,58,54),2)
        s.signs.append([*(f0+n*.47),G+10.42,*n,9.5,.55,'ODENSE',1])
    # balustrade walls beside the middle bay (OSM: 8 m high front strip)
    for sg in(-1,1):
        w=max((LC-LF)/2+1.6,2.5);p=f0+u*sg*(LF/2+w/2)+v*.0;a=p-u*w/2;e=p+u*w/2
        fac(s,M,hero,a,e,z0,G+6.8,'brick',BR,[R_(w/2-.8,w/2+.8,G+1.1,G+4.6,1,2,PANED,WH,.14,sill=LT)]);bx(M,'granite',p+v*.6,u,v,w+.3,1.6,G+6.6,G+6.9,LT)
        for y in([-1] if sg<0 else [1]): r,t=(p+u*y*w/2+v*1.5,p+u*y*w/2) if y<0 else (p+u*y*w/2,p+u*y*w/2+v*1.5);fac(s,M,hero,r,t,z0,G+6.8,'brick',BR)
        for x in np.arange(-w/2+.2,w/2,.4) if hero else []: tube(M,'granite',p+u*x+n*-.05,G+6.9,G+7.7,.11,.08,6,LT,False)
        bx(M,'granite',p,u,v,w+.2,.35,G+7.7,G+7.95,LT)
# ---------- Danmarks Jernbanemuseum ----------
MB=(164,100,80)
def museum(s,b,M,hero):
    c0=np.array([753.6,668.6]);p=b.p;gab=Polygon([(803.3,654.1),(805.1,654.1),(804.9,651.5),(817.2,650.9),(818.1,669.5),(805.1,669.9),(804.3,669.9),(802.6,656)]);main=max(polys(p.difference(gab.buffer(.05))),key=lambda q:q.area).simplify(.15);G=float(np.median(dtm(*shapely.get_coordinates(p).T)));H=G+7.0
    for a,e in edges(main):
        L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]]);m=(a+e)/2;r=np.linalg.norm(m-c0);z0=min(zb(a),zb(e))-.4;inn=r<28.5 and n@(c0-m)>0
        if inn: # engine doors towards the turntable: glazed above, dark timber frame
            k=max(1,round(L/4.2));w=L/k;fac(s,M,hero,a,e,z0,H,'wood',(58,66,62),[R_(w*i+.22,w*(i+1)-.22,G+.1,G+5.4,4,2,TALL,(46,58,54),.12) for i in range(k)])
        elif (n[1]<-.5 and m[1]<662) and L>15: k=round(L/1.9);fac(s,M,hero,a,e,z0,H,'cladding',(86,92,94),[R_(.3,L-.3,G+.5,H-.7,k,3,TALL,(70,76,80),.12)]) # the glazed exhibition hall facing the road
        else:
            k=max(1,round(L/4));w=L/k;fac(s,M,hero,a,e,z0,H,'brick',MB,[R_(w*(i+.5)-.95,w*(i+.5)+.95,G+2.3,G+4.9,1,1,SASH,(232,232,226),.15,sill=(190,180,168)) for i in range(k)] if L>3 else [],(k,1,G+1,G+6))
            if hero and L>2: trim(M,'brick',m+n*.07,d,n,L,.14,H-.5,H-.12,(190,104,78))
        bx(M,'metal',m+n*.18,d,n,L+.1,.5,H-.05,H+.28,(74,78,82),True)
    M.flat('felt',main,H+.25,(74,78,84))
    R=[q for q in np.arange(-2.95,3.3,.19)] # glass roof lights along the ring
    for t in R:
        for r in(31.,39.5):
            q=c0+np.array([math.cos(t),math.sin(t)])*r
            if main.buffer(-3).contains(Point(q)):
                u=np.array([math.cos(t),math.sin(t)]);v=np.array([-u[1],u[0]]);P=lambda x,y,z:(*(q+u*x+v*y),H+.25+z);bx(M,'cladding',q,u,v,5.4,2.3,H+.2,H+.55,(170,174,176));M.quad('glassroof',P(-2.6,-1.05,.3),P(2.6,-1.05,.3),P(2.6,0,1.15),P(-2.6,0,1.15),(150,178,190));M.quad('glassroof',P(2.6,1.05,.3),P(-2.6,1.05,.3),P(-2.6,0,1.15),P(2.6,0,1.15),(150,178,190))
                for x,o in((-2.6,(0,2,1)),(2.6,(0,1,2))): M.add('cladding',[P(x,-1.05,.3),P(x,1.05,.3),P(x,0,1.15)],[o],[(0,0)]*3,(170,174,176))
    duct=[(788,664),(795,674),(796,684),(789,690)];[beam(M,'metalroof',(*a,H+1.2),(*e,H+1.2),.95,(184,188,190)) for a,e in zip(duct,duct[1:]) if main.contains(LineString([a,e]))]
    # entrance building: red brick, slate roof, red shutters
    q=np.array([(804.9,651.5),(817.2,650.9),(818.1,669.5),(805.1,669.9)]);E=G+4.3;rg=7.9;d_=np.array([.9,18.6]);d_/=np.linalg.norm(d_);mid=[(q[0]+q[1])/2,(q[2]+q[3])/2]
    for i,(a,e) in enumerate(zip(q,np.roll(q,-1,0))):
        L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]]);rr=[]
        if i==1: rr=[R_(x-1,x+1,G+.05,G+2.75,2,1,GDOOR,DK,.2) for x in(5,8.6)]+[R_(x-.75,x+.75,G+.9,G+2.7,1,1,DANNE,WH,.15,sill=(190,180,168)) for x in(12.2,15.4,2)]
        elif i!=3: rr=[R_(x-.6,x+.6,G+1,G+2.7,1,1,DANNE,WH,.15,sill=(190,180,168)) for x in(L*.3,L*.7)]
        fac(s,M,hero,a,e,G-.5,E,'brick',MB,rr)
        if i==1:
            for x in(3.55,6.45,7.2,10.1): bx(M,'wood',a+d*x+n*.07,d,n,.75,.08,G+.1,G+2.75,(186,34,40))
            s.signs.append([*(a+d*7.6+n*.1),G+3.05,*n,7.5,.6,'Danmarks Jernbanemuseum',1])
        if i in(0,2): M.add('brick',[(*a,E),(*e,E),(*((a+e)/2),G+rg)],[(0,1,2)],[(0,0),(L,0),(L/2,rg-4.3)],MB)
    for a,e,A,B in((q[1],q[2],mid[1],mid[0]),(q[3],q[0],mid[0],mid[1])):
        d=(e-a)/np.linalg.norm(e-a);n=np.array([d[1],-d[0]]);L=np.linalg.norm(e-a);sl=(rg-4.3)/(np.linalg.norm((q[1]-q[0]))/2);P=[(*(a+n*.45-d*.25),E-.45*sl+.1),(*(e+n*.45+d*.25),E-.45*sl+.1),(*(A+d*.25),G+rg+.1),(*(B-d*.25),G+rg+.1)];M.quad('slate',*P,(88,92,100));M.quad('wood',*P[::-1],(90,70,56))
    c=(mid[0]+mid[1])/2;tube(M,'metalroof',c+d_*3,G+rg-.3,G+rg+1.2,.55,.55,10,(60,62,64));tube(M,'metalroof',c+d_*5.4,G+rg-.3,G+rg+1.5,.5,.5,10,(176,180,182),False);tube(M,'metalroof',c+d_*5.4,G+rg+1.5,G+rg+2.4,.5,.85,10,(176,180,182),False);tube(M,'metalroof',c+d_*5.4,G+rg+2.4,G+rg+3.1,.85,.6,10,(176,180,182))
def shed(s,b,M,hero):
    """Dronning Louises Station: train shed with a low gabled roof on timber posts"""
    from buildings import obb
    c,u,v,L,W,_=obb(b.p);G=zb(c);E=G+5.0;rg=G+7.6;q=lambda x,y,z:(*(c+u*x+v*y),z);lh=u[0]*v[1]-u[1]*v[0]>0;f=lambda P:P if lh else P[::-1]
    for sg in(1,-1):
        P=[q(-L/2-.6,-sg*(W/2+.8),E-.3),q(L/2+.6,-sg*(W/2+.8),E-.3),q(L/2+.6,0,rg),q(-L/2-.6,0,rg)];P=P if sg>0 else P[::-1];M.quad('slate',*f(P),(78,82,88));M.quad('wood',*f(P)[::-1],(150,128,104))
        for x in np.linspace(-L/2+.6,L/2-.6,13): bx(M,'wood',c+u*x+v*sg*(W/2-.5),u,v,.28,.28,G-.3,E,(226,220,204));hero and beam(M,'wood',q(x,sg*(W/2-.5),E-1.1),q(x,sg*(W/2-1.8),E+.3),.14,(226,220,204))
        bx(M,'wood',c+v*sg*(W/2-.5),u,v,L,.25,E-.35,E,(226,220,204))
        e=c+u*sg*(L/2-.1);V=[(*(e-v*(W/2)),E),(*(e+v*(W/2)),E),(*e,rg-.1)];M.add('wood',V,[(0,1,2),(0,2,1)],[(0,0),(W,0),(W/2,2.5)],(232,228,214))
        if hero: bx(M,'wood',c+u*sg*(L/2+.02),v,u,7.5,.1,E+.35,E+1.1,(40,60,52));s.signs.append([*(c+u*sg*(L/2+.1)),E+.42,*(u*sg),6.8,.55,'Dronning Louises Station',1])
    if hero:
        for x in np.linspace(-L/2+4,L/2-4,8): beam(M,'wood',q(x,-W/2+.5,E),q(x,W/2-.5,E),.16,(200,190,170))
# ---------- Odeon ----------
def odeon(s,b,M,hero):
    p=ORI(b.p.simplify(.3),1);G=zb((1120,350));H=G+13.5;WM=(236,236,230)
    for a,e in edges(p):
        L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]]);m=(a+e)/2;z0=min(zb(a),zb(e))-.5
        if n[1]<-.5 and L>60: # entrance front (OSM: main entrance here): glass ground floor, slats, letters, white metal on grey brick
            x0=L*.27;x1=x0+30;x2=x1+15;y=G+4.4
            fac(s,M,hero,a,a+d*x0,z0,y,'brick',(150,142,136),[R_(x0-k*4-2.6,x0-k*4,G+1,G+3.4,1,1,kind='panel',rec=.1,col=(70,60,52)) for k in range(1,5)]);fac(s,M,hero,a,a+d*x0,y,H,'cladding',WM)
            fac(s,M,hero,a+d*x0,a+d*x2,z0,H,'metal',(40,42,46),[R_(.3,8.2,G+.1,y-.5,4,1,TALL,DK,.2),R_(8.6,28,G+.1,G+3.3,10,1,GDOOR,(96,70,44),.9,door=9),R_(28.4,44.7,G+.1,y-.5,8,1,TALL,DK,.2),R_(.3,44.7,y+.9,H-1,22,3,TALL,DK,.35)])
            fac(s,M,hero,a+d*x2,e,z0,y,'brick',(150,142,136));fac(s,M,hero,a+d*x2,e,y,H,'cladding',WM)
            bx(M,'cladding',a+d*(x0+x2)/2+n*.1,d,n,x2-x0,.3,H-1.1,H,WM)
            for k in range(25 if hero else 13): w=a+d*(x0+.6+k*(1.2 if hero else 2.4))+n*.42;bx(M,'cladding',w,d,n,.34,.85,y+.5,H-.9,WM,True)
            s.signs.append([*(a+d*(x0+17)+n*1.0),y-.4,*n,17,3.4,'ODEON',1]);bx(M,'metal',a+d*(x0+18.3)+n*.9,d,n,20.5,1.5,G+3.35,G+3.95,(104,78,50),True)
            for r,y_ in((1.9,0),(1.5,.5),(1.05,1.0)): tube(M,'metal',a+d*(x0+38)+n*.3,y+.7+y_,y+1.2+y_,r,r,16,(206,160,74))
        else:
            fac(s,M,hero,a,e,z0,G+4.2,'brick',(150,142,136),[R_(k,k+3.2,G+.6,G+3.4,2,1,TALL,DK,.2) for k in np.arange(4,L-5,7.5)] if L>25 else []);rg=[R_(k,k+w,G+h,G+h+1.6,2,1,TALL,DK,.15) for k,w,h in((L*.14,3,6),(L*.33,4.5,9.2),(L*.55,3,6.4),(L*.72,5,9.4))] if L>25 else [];fac(s,M,hero,a,e,G+4.2,H,'cladding',WM,rg)
        if hero:
            for x in np.arange(.4,L,1.24): bx(M,'cladding',a+d*x+n*.02,d,n,.05,.06,G+4.5,H,(214,214,208)) if not(n[1]<-.5 and L>60 and L*.27<x<L*.27+45) else None
    roof(M,p,H,(196,198,196),.35,(226,226,220))
    # stage tower with a slanting top and the higher foyer volume. Place and height ESTIMATED from photos
    for c,L,W,h0,h1,wn in(((1110,392),30,34,26,21,0),((1140,410),30,26,19,17,0),((1103,362),24,15,19,17.5,1)):
        c=np.array(c,float);u=np.array([.946,-.326]);v=np.array([.326,.946]);q=[c-u*L/2-v*W/2,c+u*L/2-v*W/2,c+u*L/2+v*W/2,c-u*L/2+v*W/2];Z=[G+h0,G+h1,G+h1,G+h0]
        if not p.buffer(.3).contains(Polygon(q)): q=list(np.array(ORI(max(polys(Polygon(q).intersection(p.buffer(-1))),key=lambda g:g.area),1).exterior.coords)[:-1]);Z=[G+h0+(h1-h0)*np.clip(((w-c)@u)/L+.5,0,1) for w in q]
        for i in range(len(q)):
            j=(i+1)%len(q);a,e=q[i],q[j];l=np.linalg.norm(e-a);M.quad('cladding',(*a,H-.2),(*e,H-.2),(*e,Z[j]),(*a,Z[i]),(240,240,234))
            d=(e-a)/l;n=np.array([d[1],-d[0]])
            if wn and n[1]<-.5: fac(s,M,hero,a+n*.1,e+n*.1,H+.2,G+h1-.8,'metal',(60,66,72),[R_(.2,l-.2,H+.4,G+h1-1,max(2,int(l/2)),1,TALL,DK,.05)])
            elif hero:
                for x in np.arange(.5,l,1.24): bx(M,'cladding',a+d*x+n*.02,d,n,.05,.06,H,Z[i]+(Z[j]-Z[i])*x/l,(216,216,210))
        v_,f=tri(Polygon(q));zz=[Z[min(range(len(q)),key=lambda i:math.dist(q[i],w))] for w in v_];M.add('metalroof',np.c_[v_,zz],f,v_,(200,202,200))
    plant(M,p,H,8,11)
# ---------- TBT Tower ----------
def tbt(s,b,M,hero):
    G=b.z+.1;tw,sd,lk=[ORI(poly_of(ob(i)),1) for i in(814008193,772950644,814008195)]
    def body(p,h,floors,mat,col,bay,w,hh,ty,skip,seed,base):
        fh=(h-5.2)/(floors-1);R=random.Random(seed)
        for a,e in edges(p):
            L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]]);z0=min(zb(a),zb(e))-.4;nb=L/bay;rg=[]
            if L>3:
                k=int((L-.8)/bay)
                for f in range(floors-1):
                    for i in range(k):
                        x=L/2+(i-(k-1)/2)*bay+R.choice([-.28,0,.28])*skip;ww=w*R.choice([1,1,.62]) if skip else w;rg.append(R_(x-ww/2,x+ww/2,G+5.2+f*fh+.6,G+5.2+f*fh+.6+hh,1,1,ty,(34,34,36),.14))
            bs=[R_(.4,L-.4,G+.1,G+4.4,max(1,round(L/2.4)),1,SHOP,DK,.5,shop=(3,.4))] if L>3 else []
            fac(s,M,hero,a,e,z0,G+4.9,'metal',base,bs);fac(s,M,hero,a,e,G+4.9,G+h,mat,col,rg,(max(1,round(nb)),floors-1,G+5.2,G+h-.3))
            if hero:
                for f in range(floors-1): trim(M,'metal',(a+e)/2+n*.03,d,n,L,.06,G+5.1+f*fh,G+5.22+f*fh,tuple(v*.72 for v in col))
        roof(M,p,G+h,(60,60,62),.9,(64,58,56));plant(M,p,G+h,2,seed,2.6)
    body(sd,27.5,8,'cladding',(196,196,192),2.5,1.35,1.75,TALL,1,3,(60,62,64));body(lk,21,6,'cladding',(84,88,92),2.6,2.1,2.2,TALL,0,4,(50,52,54));body(tw,60,17,'cladding',(138,92,74),2.35,1.5,2.05,TALL,0,5,(58,48,44))
# ---------- other buildings ----------
def cabinn(s,b,M,hero):
    """cream hotel with a grey top floor set back (photo from the station, 2012-16)"""
    G=b.z+.1;fh=3.05;H=G+3.6+4*fh;p=ORI(b.p,1)
    for a,e in edges(p):
        L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]]);front=n[1]<-.8 and L>10;nb=s.neighbour(b,(a+e)/2+n*.35)
        k=int((L-1)/2.7);rg=[R_(L/2+(i-(k-1)/2)*2.7-.75,L/2+(i-(k-1)/2)*2.7+.75,G+3.6+f*fh+.85,G+3.6+f*fh+2.25,1,1,SQUARE,DK,.14) for f in range(4) for i in range(k)] if L>4 and not nb else []
        g=[R_(.6,L-.6,G+.15,G+3.1,max(1,round(L/2.6)),1,SHOP if front else TALL,DK,.3,door=.6 if front else 0,shop=(3,.6) if front else None)] if L>5 and not nb else []
        fac(s,M,hero,a,e,min(zb(a),zb(e))-.4,G+3.5,'brick',(120,92,78),g);fac(s,M,hero,a,e,G+3.5,H,'plaster',(232,208,150),rg,(max(1,k),4,G+3.6,H-.2));trim(M,'metal',(a+e)/2+n*.04,d,n,L,.1,G+3.4,G+3.56,(90,94,98))
        if front: s.signs.append([*(a+d*L*.5+n*.14),G+3.62,*n,5.5,.8,'CABINN',0])
    roof(M,p,H,(110,112,112),.35,(110,114,116));t=max(polys(p.buffer(-1.9,join_style='mitre')),key=lambda q:q.area)
    for a,e in edges(t): L=np.linalg.norm(e-a);fac(s,M,hero,a,e,H,H+3,'cladding',(132,138,142),grid(L,H,1,3,2.7,1.5,1.5,.8) if L>4 else [],(max(1,round(L/2.7)),1,H,H+3))
    M.flat('metalroof',t.buffer(.3,join_style='mitre'),H+3.05,(120,126,130));M.flat('cladding',t.buffer(.3,join_style='mitre'),H+2.98,(150,152,152),True)
def stift(s,b,M,hero):
    """newspaper house: red-brown brick with long window bands, set-back top floor. No free photo found: facade ESTIMATED"""
    G=b.z+.1;fh=3.5;H=G+4.1+3*fh;p=ORI(b.p,1);C=(168,98,74)
    for a,e in edges(p):
        L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]]);k=max(1,round(L/5.4));w=L/k;on=L>6
        rg=[R_(w*i+.3,w*(i+1)-.3,G+4.1+f*fh+.95,G+4.1+f*fh+2.55,3,1,SQUARE,(60,56,52),.18) for f in range(3) for i in range(k)]+[R_(w*i+.45,w*(i+1)-.45,G+.35,G+3.4,2,1,SHOP,(60,56,52),.35,shop=(2,(i*.31)%1)) for i in range(k)] if on else []
        fac(s,M,hero,a,e,min(zb(a),zb(e))-.4,H,'brick',C,rg,(k*3,4,G+.3,H-.3))
        if hero: [trim(M,'concrete',(a+e)/2+n*.05,d,n,L,.1,G+y,G+y+.28,(196,188,176)) for y in(3.75,4.1+3*fh-.3)]
        if n[1]>.8 and L>20: s.signs.append([*(a+d*L*.5+n*.14),G+3.62,*n,9,.62,'Fyens Stiftstidende',0])
    roof(M,p,H,(98,98,98),.5);t=[q for q in polys(p.buffer(-4.2,join_style='mitre')) if q.area>60]
    for q in t:
        for a,e in edges(q): L=np.linalg.norm(e-a);fac(s,M,hero,a,e,H,H+3.1,'cladding',(112,116,118),grid(L,H,1,3.1,3.0,2.5,1.5,.9) if L>4 else [],(max(1,round(L/3)),1,H,H+3.1))
        M.flat('felt',q.buffer(.5,join_style='mitre'),H+3.2,(92,94,96));M.flat('cladding',q.buffer(.5,join_style='mitre'),H+3.1,(130,132,132),True);plant(M,q,H+3.2,2,5,1.6)
def post(s,b,M,hero):
    """Postområde Fyn: brown brick towers, upper floors behind close dark fins, low sorting hall towards the tracks (photos)"""
    G=float(np.median(dtm(*shapely.get_coordinates(b.p).T)));p=ORI(b.p.simplify(.2),1);C=(132,98,80);u=np.array([.985,.172]);v=np.array([-.172,.985])
    hi=p.intersection(Polygon([(893,655),(1010,675),(1010,730),(890,720)]));hi=max(polys(hi),key=lambda q:q.area);lo=[q for q in polys(p.difference(hi)) if q.area>20];HL,HH=G+6.4,G+17.5
    for q in lo:
        for a,e in edges(q):
            L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]]);m=(a+e)/2
            if hi.buffer(.1).contains(Point(m+n*.3)): continue
            k=max(1,round(L/6));w=L/k;fac(s,M,hero,a,e,min(zb(a),zb(e))-.5,HL,'brick',C,[R_(w*i+.8,w*(i+1)-.8,G+.15,G+3.7,1,1,kind='panel',rec=.35,col=(150,150,146) if (i+int(L))%3 else (196,160,60)) if n[0]**2>.6 and L>20 else R_(w*i+.9,w*(i+1)-.9,G+3.6,G+5.1,3,1,SQUARE,DK,.2) for i in range(k)] if L>5 else [])
            bx(M,'concrete',m+n*.02,d,n,L+.1,.2,HL-.1,HL+.35,(140,130,120))
        M.flat('felt',q,HL+.2,(112,110,106));c=np.array(q.centroid.coords[0])
        for t in np.arange(-90,90,9.): # roof lights in rows across the hall
            l=LineString([c+u*t-v*40,c+u*t+v*40]).intersection(q.buffer(-4))
            for l in ([l] if l.geom_type=='LineString' else getattr(l,'geoms',[])):
                if l.length>6: m=np.array(l.centroid.coords[0]);bx(M,'cladding',m,v,u,l.length,2.0,HL+.2,HL+.65,(170,172,170));bx(M,'glassroof',m,v,u,l.length-.4,1.6,HL+.65,HL+.95,(170,186,192))
    for a,e in edges(hi):
        L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]]);m=(a+e)/2;k=max(1,round(L/7.5));w=L/k;z0=min(zb(a),zb(e))-.5;fac(s,M,hero,a,e,z0,G+4.4,'brick',C,[R_(w*i+.8,w*(i+1)-.8,G+.6,G+3.3,3,1,SQUARE,DK,.3) for i in range(k)] if L>6 else [])
        fac(s,M,hero,a,e,G+4.4,HH,'cladding',(66,60,58),[R_(.4,L-.4,G+5.3+f*3.4,G+7.2+f*3.4,max(1,round(L/2.5)),1,SQUARE,(36,34,34),.15) for f in range(3)] if L>6 else [],(max(1,round(L/2.5)),3,G+4.6,HH-1))
        for x in np.arange(.3,L,.8 if hero else 4.): bx(M,'metal',a+d*x+n*.35,d,n,.1,.6,G+4.5,HH+.2,(46,42,42),True)
        if L>24: # stair towers
            for x in(L*.2,L*.66): bx(M,'brick',a+d*x+n*.4,d,n,6.5,3.4,z0,HH+3.4,C);hero and [s.addwin(a+d*x+n*2.12,G+1+f*3.4,n,.7,2.2,TALL,DK,f) for f in range(5)]
    roof(M,hi,HH,(96,94,92),.5,(90,84,80));plant(M,hi,HH,10,8,3)
def brickhouse(s,b,M,hero):
    """four storeys in red brick with white windows and a tiled mansard, between the old station and the centre (photos)"""
    b.style='b1900';b.wm='brick';b.wc=(168,104,82);b.cfg=(2.9,1.25,1.9,.9,PANED,WH,.14);b.L=4;b.fh=b.g=3.35;b.eave=13.8;b.rs='mansard';b.rm='tile';b.rc=(140,76,58);b.rise=None;b.fac.update(win=WH,sur=0,quoin=False,light=(212,200,180));del CUSTOM_ALL()[b.id]
    try: s.build(b,M,hero)
    finally: CUSTOM_ALL()[b.id]=brickhouse
def CUSTOM_ALL():
    import landmarks;return landmarks.CUSTOM
def post_signal(s,b,M,hero):
    """Banedanmark signal box: brick block with a glazed watch room under a wide roof (photo)"""
    p=b.p;G=zb(p.centroid.coords[0])+.1;q=ORI(p.simplify(.2),1);W=Polygon([(596,584.9),(606.5,585.5),(606,593.6),(595.5,593)])
    for a,e in edges(q): L=np.linalg.norm(e-a);fac(s,M,hero,a,e,G-.6,G+5,'brick',(150,82,62),grid(L,G,2,2.5,3,1.3,1.1,.9,fc=WH) if L>4 else [],(max(1,round(L/3)),2,G,G+5))
    roof(M,q,G+5,(90,90,92),.3);o=np.array(W.centroid.coords[0])
    for a,e in edges(W): L=np.linalg.norm(e-a);fac(s,M,hero,a,e,G+4.8,G+7.6,'brick',(150,82,62));fac(s,M,hero,a,e,G+7.6,G+10,'wood',(216,212,200),[R_(.2,L-.2,G+8.1,G+9.8,max(2,round(L/1.6)),1,SQUARE,(70,74,76),.08)])
    r=ORI(W.buffer(1.1,join_style='mitre'),1);M.flat('wood',r,G+9.98,(210,206,194),True);c=np.array(r.exterior.coords)[:-1]
    for a,e in zip(c,np.roll(c,-1,0)): M.quad('metal',(*a,G+9.98),(*e,G+9.98),(*e,G+10.25),(*a,G+10.25),(96,100,104));M.add('slate',[(*a,G+10.25),(*e,G+10.25),(*o,G+12)],[(0,1,2)],[(0,0),(5,0),(2.5,4)],(84,86,92))
def extra(P,near,far):
    S,up,N,rot=obc_parts();P.solid+=[S.buffer(-.05),N.buffer(-.05)]
    from surfaces import tkey
    # turntable of the museum: pit ring, bridge girder, rails. And the brick chimney
    c=np.array([753.6,668.6]);k=tkey(c)
    if k in near:
        M=near[k];z=zb(c+np.array([12,0]));a=np.arange(33)*math.pi/16;f=lambda r,y:[(*(c+np.array([math.cos(t),math.sin(t)])*r),y) for t in a]
        strip3(M,'concrete',f(10.1,z+.16),f(9.6,z+.16),(170,166,158));strip3(M,'concrete',f(10.1,z-.4),f(10.1,z+.16),(150,146,140));M.flat('ballast',Point(c).buffer(9.7),z+.1,(150,140,130));u=np.array([.94,.34]);v=np.array([-.34,.94]);far[k].box('cladding',c,u,v,19,3.4,z+.05,z+.28,(92,70,58))
        for w in(-.72,.72): M.box('steel',c+v*w,u,v,19,.08,z+.28,z+.4,(150,148,145))
        M.box('wood',c+v*2.3+u*6,u,v,2.2,1.6,z+.2,z+2.6,(120,50,44))
    q=(693.,731.);k=tkey(q);rl=min(l.distance(Point(q)) for l,t,i in geo()['rail'])
    if k in far and rl>2.5: z=zb(q);bx(far[k],'brick',q,(1,0),(0,1),3.2,3.2,z-.3,z+3,(170,92,66));tube(far[k],'brick',q,z+3,z+30,1.35,.85,12,(182,98,70));tube(far[k],'brick',q,z+29.4,z+30.2,1.05,1.05,12,(150,80,58));P.solid.append(Point(q).buffer(1.8))
CUSTOM={119578000:gamle,37135323:museum,99884016:shed,456446324:odeon,882493168:tbt,454494122:cabinn,24477577:stift,117479680:post,129517476:brickhouse,398018001:post_signal}
OPEN={OBC,99884016}
