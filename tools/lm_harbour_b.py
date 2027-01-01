"""Odense harbour: silos, warehouses, offices and flats. Shapes from the map; looks from photos on Wikimedia Commons where there are any,
else ESTIMATED (marked per building). f(s,b,M,hero) as described in landmarks.py."""
import copy,math,random,numpy as np,shapely
from common import *
from landmarks import bx,beam,trim
from meshio import tri
from lm_harbour import V,ax,face,cyl,CORTEN
TALL,SHOP,DOOR,GDOOR,SQUARE,GARAGE,DANNE,PANED=3,4,5,6,7,9,1,0
orient=lambda p:shapely.geometry.polygon.orient(p,1)
def edges(p):
    for i,r in enumerate([p.exterior,*p.interiors]):
        c=np.array(r.coords)[:,:2];c=c if r.is_ccw==(i==0) else c[::-1]
        for a,b in zip(c,c[1:]):
            L=np.linalg.norm(b-a)
            if L>.05: d=(b-a)/L;yield a,d,V(d[1],-d[0]),L
def frame_of(p):
    """centre, long axis, short axis, length, width"""
    q=np.array(p.minimum_rotated_rectangle.exterior.coords)[:4];a,b=q[1]-q[0],q[2]-q[1]
    if np.linalg.norm(a)<np.linalg.norm(b): a,b=b,a
    L,W=np.linalg.norm(a),np.linalg.norm(b);return q.mean(0),a/L,b/W,L,W
def part(p,c,u,v,s0,s1,t0=-999,t1=999):
    """piece of p between s0..s1 along u and t0..t1 along v"""
    g=p.intersection(Polygon([c+u*s+v*t for s,t in((s0,t0),(s1,t0),(s1,t1),(s0,t1))]));return [orient(q.simplify(.02)) for q in polys(g) if q.area>2]
def G0(p): z=dtm(*shapely.get_coordinates(p).T);return float(np.percentile(z,30))
def windows(s,M,a,d,n,L,G,hs,bay,cell,mat,col,hero,z0=None,top=None,skip=0):
    """wall a+d*x with floors at heights hs (list of (z,height)); cell(f,k,nb)->(w,h,sill,type,frame,recess,panel colour or None) or None"""
    top=hs[-1][0]+hs[-1][1] if top is None else top;z0=G-.5 if z0 is None else z0;P=lambda x,z,o=0:(*(a+d*x+n*o),z)
    q=lambda x0,x1,y0,y1:M.quad(mat,P(x0,y0),P(x1,y0),P(x1,y1),P(x0,y1),col,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]) if x1-x0>.01 and y1-y0>.01 else None
    nb=max(1,round(L/bay))
    if not hero or L<1.6:
        zb=hs[0][0];q(0,L,z0,zb)
        if L<1.6 or mat+'_w' not in W_: q(0,L,zb,top);return nb
        zt=hs[-1][0]+hs[-1][1];M.quad(mat+'_w',P(0,zb),P(L,zb),P(L,zt),P(0,zt),col,[(0,zb),(L,zb),(L,zt),(0,zt)],uv1=[(0,0),(nb,0),(nb,len(hs)),(0,len(hs))]);q(0,L,zt,top);return nb
    q(0,L,z0,hs[0][0]);q(0,L,hs[-1][0]+hs[-1][1],top)
    for f,(z,h) in enumerate(hs):
        x=0
        for k in range(nb):
            e=cell(f,k,nb)
            if not e: continue
            w,wh,sl,ty,fc,rc,pc=e;w=min(w,L/nb-.08);wh=min(wh,h-sl-.06);c=L*(k+.5)/nb;x0,x1,y0,y1=c-w/2,c+w/2,z+sl,z+sl+wh
            q(x,x0,z,z+h);q(x0,x1,z,y0);q(x0,x1,y1,z+h);x=x1;r=tuple(v*.82 for v in col)
            if rc>.03:
                M.quad(mat,P(x0,y0),P(x0,y0,-rc),P(x0,y1,-rc),P(x0,y1),r);M.quad(mat,P(x1,y0,-rc),P(x1,y0),P(x1,y1),P(x1,y1,-rc),r);M.quad(mat,P(x0,y1,-rc),P(x1,y1,-rc),P(x1,y1),P(x0,y1),r);M.quad(mat,P(x0,y0),P(x1,y0),P(x1,y0,-rc),P(x0,y0,-rc),col)
            if pc: # solid coloured panel beside the glass
                pw=w*.36;side=1 if (k*3+f)%2 else -1;xp=c+side*(w-pw)/2;M.quad('cladding',P(xp-pw/2,y0,-rc+.03),P(xp+pw/2,y0,-rc+.03),P(xp+pw/2,y1,-rc+.03),P(xp-pw/2,y1,-rc+.03),pc);s.addwin(a+d*(c-side*pw/2)-n*(rc-.02),y0,n,w-pw,wh,ty,fc,f*31+k)
            else: s.addwin(a+d*c-n*(rc-.02),y0,n,w,wh,ty,fc,f*31+k,(R_[(f*7+k*3)%8],((k*37+f*11)%50)/50) if ty==SHOP else None)
        q(x,L,z,z+h)
    return nb
W_={'brick_w','plaster_w','concrete_w','wood_w','cladding_w'};R_=(1,2,0,3,1,2,3,1)
def flat(M,p,z,par=.5,col=(96,96,98),edge=(150,152,152),hero=True,mat='felt',kit=0):
    """flat roof behind a parapet with a metal coping, plus some roof plant"""
    M.flat(mat,p,z,col)
    for a,d,n,L in edges(p):
        face(M,'concrete',[(*a,z),(*(a+d*L),z),(*(a+d*L),z+par),(*a,z+par)],(150,150,148),(*-n,0))
        if hero: bx(M,'metalroof',a+d*L/2-n*.12,d,n,L+.1,.34,z+par,z+par+.06,edge)
        else: face(M,'metalroof',[(*a,z+par),(*(a+d*L),z+par),(*(a+d*L-n*.3),z+par),(*(a-n*.3),z+par)],edge,(0,0,1))
    if kit:
        c,u,v,L,W=frame_of(p);R=random.Random(int(p.area))
        for i in range(kit):
            q=c+u*L*((i+.5)/kit-.5)*.8+v*R.uniform(-.2,.2)*W;w=R.uniform(1.6,3.6)
            if p.buffer(-2.2).contains(Point(q)): bx(M,'cladding',q,u,v,w,R.uniform(1.4,2.6),z,z+R.uniform(.9,2.2),(150,154,156))
def box_balcony(M,a,d,n,c,z,w,dp,ty,col=(236,236,232),hero=True):
    m=a+d*c+n*dp/2;bx(M,'plaster',m,d,n,w,dp,z-.22,z,col,True)
    if not hero: face(M,'plaster' if ty=='box' else 'cladding',[(*(a+d*(c-w/2)+n*dp),z),(*(a+d*(c+w/2)+n*dp),z),(*(a+d*(c+w/2)+n*dp),z+1),(*(a+d*(c-w/2)+n*dp),z+1)],col if ty=='box' else (150,166,170),(*n,0));return
    for p0,dr,l in((a+d*c+n*(dp-.06),d,w),(a+d*(c-w/2+.06)+n*dp/2,n,dp),(a+d*(c+w/2-.06)+n*dp/2,n,dp)):
        o=V(-dr[1],dr[0])
        if ty=='box': bx(M,'plaster',p0,dr,o,l,.12,z,z+1.02,col)
        else:
            bx(M,'metal',p0,dr,o,l,.05,z+1.03,z+1.08,(60,62,66),True);M.quad('railglass',(*(p0-dr*l/2),z+.05),(*(p0+dr*l/2),z+.05),(*(p0+dr*l/2),z+1.03),(*(p0-dr*l/2),z+1.03),(168,186,190))
def sub(b,p,**k):
    """copy of a building with another outline, for the general builder"""
    c=copy.copy(b);c.p=orient(p);c.parent=b;c.parts=[];c.minh=0;c.part=False;c.plain=True;c.rise=None
    for a,v in k.items(): setattr(c,a,v)
    if 'eave' not in k and ('L' in k or 'fh' in k): c.g=k.get('g',c.fh);c.eave=c.g+c.fh*(c.L-1)+.35
    return c
def ribs(M,p,z0,z1,col,step=.9,o=.035,w=.07):
    """standing seams on sheet walls"""
    for a,d,n,L in edges(p):
        for k in range(int(L/step)): x=(k+.5)*L/max(1,int(L/step));q=a+d*x+n*o;face(M,'cladding',[(*(q-d*w/2),z0),(*(q+d*w/2),z0),(*(q+d*w/2),z1),(*(q-d*w/2),z1)],col,(*n,0))
def sign(s,p,z,n,w,h,t,light=1): s.signs.append([*p,z,*n,w,h,t,light])
# ---------- flats of Promenadebyen and round the basins ----------
def flats(fl=5,fh=3.0,g=None,mat='plaster',col=(232,232,228),pan=(132,122,112),bal='glass',every=3,bc=(236,236,232),bay=3.1,end=None,frame=False,top=None,shopf=False,fc=(52,54,58),split=None):
    """apartment block: windows with coloured panels, balconies, set-back top floor or frame on the roof"""
    def f(s,b,M,hero):
        G=G0(b.p);P=[(b.p,fl)];c,u,v,L0,W0=frame_of(b.p)
        if split: P=[(q,n) for s0,s1,n in split for q in part(b.p,c,u,v,s0*L0,s1*L0)]
        for p,nf in P:
            g0=g or fh+.3;hs=[(G+.12,g0)]+[(G+.12+g0+fh*i,fh) for i in range(nf-1)];E=hs[-1][0]+hs[-1][1];per=.55
            for a,d,n,L in edges(p):
                gab=L<W0*1.15 and L0>W0*1.8;m,cl=(end if end and gab else (mat,col))
                def cell(f,k,nb):
                    r=(f*5+k*7+b.id)%6
                    if f==0 and (shopf or k%5==2): return (2.6,min(g0-.5,2.9),.05,SHOP if shopf else GDOOR,fc,.25,None) if shopf or not gab else (1.3,2.4,.05,GDOOR,fc,.2,None)
                    if (k%every==f%every if bal=='stag' else bal!='none' and k%every==1): return (2.5,2.35,.05,GDOOR,fc,.18,None)
                    return [(2.5,1.6,.75,SQUARE,fc,.14,pan),(1.3,1.6,.75,TALL,fc,.14,None),(2.7,1.6,.75,SQUARE,fc,.14,pan),(1.5,2.3,.05,TALL,fc,.14,None),(2.3,1.6,.75,SQUARE,fc,.14,None),(1.1,1.6,.75,TALL,fc,.14,None)][r]
                nb=windows(s,M,a,d,n,L,G,hs,bay,cell,m,cl,hero,top=E+per)
                if L>5:
                    for i in range(1,nf):
                        for k in range(nb):
                            if (k%every==i%every if bal=='stag' else bal!='none' and k%every==1): box_balcony(M,a,d,n,L*(k+.5)/nb,hs[i][0]+.03,min(3.1,L/nb*1.05),1.45,'box' if bal=='box' or bal=='stag' and (i+k)%3==0 else 'glass',bc,hero)
            flat(M,p,E,per,hero=hero,kit=3 if L0>30 else 1)
            if frame: # white frame round the long, dark facades, rising over the roof (the block beside Finlandkaj in the photos)
                for sg in(-1,1):
                    q=c+u*sg*(L0/2+.1)
                    for t in(-1,1): bx(M,'plaster',q+v*t*(W0/2+.95),u,v,1.3,.5,G-.3,E+2.6+t*1.2,(238,238,236))
                    beam(M,'plaster',(*(q-v*(W0/2+1.2)),E+1.3),(*(q+v*(W0/2+1.2)),E+3.9),.6,(238,238,236))
            if top=='pergola': # rounded steel frame above the roof
                for sg in(-1,1):
                    K=[(-.5,0),(-.5,2.2),(-.42,3.0),(-.3,3.3),(.3,3.3),(.42,3.0),(.5,2.2),(.5,0)];X=[(c+u*k*L0+v*sg*(W0/2-.3),E+z) for k,z in K]
                    for (p0,z0),(p1,z1) in zip(X,X[1:]): beam(M,'frame',(*p0,z0),(*p1,z1),.45,(74,80,80))
                for k in np.linspace(-.3,.3,7): beam(M,'frame',(*(c+u*k*L0-v*(W0/2-.3)),E+3.3),(*(c+u*k*L0+v*(W0/2-.3)),E+3.3),.16,(74,80,80))
            if top=='set': # penthouse floor set back from the edge
                q=polys(p.buffer(-2.2,join_style='mitre'))
                if q:
                    q=orient(q[0])
                    for a,d,n,L in edges(q): windows(s,M,a,d,n,L,E,[(E,2.9)],3.,lambda f,k,nb:(2.5,2.35,.05,GDOOR,fc,.1,None),'cladding',(92,94,98),hero,z0=E)
                    flat(M,q,E+2.9,.25,hero=hero)
    return f
# ---------- silos ----------
def silo_faf(s,b,M,hero):
    """FAF-silo: 40 m of ribbed concrete (height from the map), lift tower on top, window strip below the roof"""
    p=b.p;G=G0(p);c,u,v,L,W=frame_of(p);H=40.;col=(178,170,154);bx(M,'concrete',c,u,v,L-.5,W-.5,G-.5,G+H,col)
    for d,n,l,w in((u,v,L,W),(u,-v,L,W),(v,u,W,L),(v,-u,W,L)):
        for k in range(3): # slip-cast cells show as broad shallow pilasters
            x=(k-1)*l/3;bx(M,'concrete',c+d*x+n*(w/2-.15),d,n,l/3-.45,.5,G-.5,G+H-3.4,tuple(z*(1.+.03*((k+1)%2)) for z in col))
        bx(M,'concrete',c+n*(w/2-.1),d,n,l+.1,.45,G+H-3.4,G+H-2.9,(150,144,132));bx(M,'concrete',c+n*(w/2-.1),d,n,l+.1,.45,G+H-.5,G+H+.7,(160,154,142))
        for k in range(7): x=(k-3)*l/7.4;s.addwin(c+d*x+n*(w/2-.22),G+H-2.8,n,l/7.4-.25,2.2,TALL,(70,74,78),k) if hero else None
        if not hero: bx(M,'glassroof',c+n*(w/2-.2),d,n,l-.4,.1,G+H-2.8,G+H-.6,(44,54,60))
    q=c+u*(L/2-2.4)-v*(W/2-2.3);bx(M,'concrete',q,u,v,4.6,4.4,G+H,G+H+6,(164,158,146));M.flat('felt',p.buffer(-.3),G+H+.5,(110,108,104))
    for k in range(7): # small openings up the stair shaft
        z=G+5+k*5
        for g in(1,-1): M.quad('glassroof',*[(*(c+v*-1*(W/2+.11)+u*(1.+x)*g*(1)),z+y) for x,y in(((0,0),(.8,0),(.8,1.1),(0,1.1)) if g>0 else ((.8,0),(0,0),(0,1.1),(.8,1.1)))],(40,44,46)) if hero and g>0 else None
    if hero:
        for (x0,x1) in((-L/2,L/2),): beam(M,'metal',(*(c+u*x0+v*W/2),G+H+1.6),(*(c+u*x1+v*W/2),G+H+1.6),.06,(90,92,94));beam(M,'metal',(*(c+u*x0-v*W/2),G+H+1.6),(*(c+u*x1-v*W/2),G+H+1.6),.06,(90,92,94))
        for g in(-1,1): sign(s,c+v*g*(W/2+.2),G+H-7.4,v*g,6.2,1.7,'D Y N A M O',0)
def brickblock(fl,fh=3.6,col=(150,88,68),roof='flat',bay=3.2,w=(1.3,1.4,1.1),band=None):
    """plain brick factory block with small dark windows (the red building at the foot of the FAF silo)"""
    def f(s,b,M,hero):
        G=G0(b.p);hs=[(G+fh*i,fh) for i in range(fl)];E=G+fh*fl
        for a,d,n,L in edges(b.p): windows(s,M,a,d,n,L,G,hs,bay,lambda f,k,nb:(w[0],w[1],w[2],SQUARE,(62,64,66),.16,None) if (f*3+k)%4 else None,'brick',col,hero,top=E+.6);band and hero and bx(M,'concrete',a+d*L/2+n*.05,d,n,L,.12,E+.1,E+.6,band)
        flat(M,b.p,E,.6,hero=hero,kit=2)
    return f
def silos(rows,cols,h,base=0,bcol=(70,120,78),col=(206,204,194),head=3.,hcol=(70,112,74),vit=0):
    """row of round concrete silos with a gallery on top. Number of cells ESTIMATED"""
    def f(s,b,M,hero):
        p=b.p;G=G0(p);c,u,v,L,W=frame_of(p);n=12 if hero else 8;r=min(L/cols,W/rows)/2
        if base: bx(M,'cladding',c,u,v,L,W,G-.4,G+base,bcol);hero and ribs(M,orient(Polygon([c+u*x*L/2+v*y*W/2 for x,y in((-1,-1),(1,-1),(1,1),(-1,1))])),G,G+base,tuple(x*.8 for x in bcol),.8)
        for i in range(cols):
            for j in range(rows):
                q=c+u*((i+.5)/cols-.5)*L+v*((j+.5)/rows-.5)*W;cyl(M,'concrete',q,r*.99,G-.3,G+h,tuple(x*(.97+.05*((i+j)%2)) for x in col),n+4,cap=head==0)
        if head:
            bx(M,'cladding',c,u,v,L*.98,W*.8,G+h-.3,G+h+head,hcol,True);bx(M,'metalroof',c,u,v,L+.3,W*.86,G+h+head,G+h+head+.25,(92,96,96))
            for k in range(cols*2):
                for g in(-1,1): hero and s.addwin(c+u*((k+.5)/(cols*2)-.5)*L*.94+v*g*(W*.4+.02),G+h+.7,v*g,1.1,1.1,SQUARE,(230,230,224),k)
    return f
def silo_main(s,b,M,hero):
    """the tall white silo building on Siloeen. 48 m measured on a photo; the map's 60 m is itself an estimate"""
    p=b.p;G=G0(p);c,u,v,L,W=frame_of(p);H=48.;col=(226,226,220);bx(M,'concrete',c,u,v,L-.3,W-.3,G-.4,G+H-7,col);bx(M,'cladding',c-u*L*.12,u,v,L*.74,W-1.5,G+H-7,G+H,(232,232,228));flat(M,Polygon([c+u*x*(L/2-.15)+v*y*(W/2-.15) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))]),G+H-7,.0+.4,hero=hero);bx(M,'felt',c-u*L*.12,u,v,L*.75,W-1.4,G+H,G+H+.12,(110,110,108))
    for d,n,l,w in((u,v,L,W),(u,-v,L,W),(v,u,W,L),(v,-u,W,L)):
        k=round(l/5)
        for i in range(k): bx(M,'concrete',c+d*((i+.5)/k-.5)*l+n*(w/2-.1),d,n,l/k-.5,.35,G+4,G+H-8,tuple(x*(.95+.04*(i%2)) for x in col))
        if hero:
            for i in range(k): s.addwin(c+d*((i+.5)/k-.5)*l+n*(w/2-.13),G+.1,n,3.,3.4,GARAGE if i%2 else SQUARE,(150,156,158),i)
    for g in(-1,1): hero and sign(s,c-u*L*.12+v*g*((W-1.5)/2+.03),G+H-5.2,v*g,9,3.4,'F A F',0)
    if hero:
        for k in range(14): z=G+2+k*3;q=c+u*(L/2+.5);beam(M,'metal',(*(q-v*(3 if k%2 else -3)),z),(*(q-v*(-3 if k%2 else 3)),z+3),.14,(120,124,126))
def mill(s,b,M,hero):
    """dark concrete feed mill on Siloeen with a square tower and three cowls (2014 photo)"""
    c,u,v,L,W=frame_of(b.p);G=G0(b.p);col=(124,118,108)
    for s0,s1,h,fl in((-.5,-.1,15.5,4),(-.1,.16,24,6),(.16,.5,11,3)):
        for p in part(b.p,c,u,v,s0*L,s1*L):
            hs=[(G+h/fl*i,h/fl) for i in range(fl)]
            for a,d,n,l in edges(p): windows(s,M,a,d,n,l,G,hs,3.4,lambda f,k,nb:(1.5,1.3,1.5,SQUARE,(190,190,182),.12,None) if (k+f*2)%3 else None,'concrete',col,hero,top=G+h+.5)
            flat(M,p,G+h,.5,hero=hero,kit=1)
            if fl==6: q=V(*p.centroid.coords[0]);[(cyl(M,'metalroof',q+u*k*2.6,.55,G+h,G+h+1.7,(150,154,154),10),cyl(M,'metalroof',q+u*k*2.6,1.,G+h+1.7,G+h+2.4,(150,154,154),10,.2)) for k in(-1,0,1)]
def tank(s,b,M,hero):
    """low round store with a cone roof"""
    c,u,v,L,W=frame_of(b.p);G=G0(b.p);n=24 if hero else 12;r=min(L,W)/2;cyl(M,'concrete',c,r,G-.4,G+11,(190,186,174),n);cyl(M,'metalroof',c,r+.3,G+11,G+15,(120,124,124),n,.8)
    if hero:
        for k in range(12): a=k/12*6.283;d=V(math.cos(a),math.sin(a));bx(M,'concrete',c+d*(r+.12),V(-d[1],d[0]),d,.5,.35,G-.3,G+11,(172,168,156))
# ---------- warehouses and sheds ----------
def shed(mat='cladding',col=(150,156,160),h=6.5,roof=None,rc=(120,124,126),gates=3,win=True,gc=(206,208,206),rm='metalroof',pitch=14,gate_every=16,name=None,light=0,base=None):
    """industrial building: sheet or brick walls, gates, a band of high windows. Colours ESTIMATED where no photo shows them"""
    def f(s,b,M,hero):
        c,u,v,L0,W0=frame_of(b.p);rf=roof or ('gabled' if W0<36 and b.p.area/max(L0*W0,1)>.82 else 'flat')
        k=sub(b,b.p,style='shed',wm=mat,wc=col,rs=rf,rm=rm if rf!='flat' else 'felt',rc=rc if rf!='flat' else (104,104,104),L=1,fh=h,g=h,eave=h,pitch=math.radians(pitch),z=G0(b.p),cfg=None);w=s.win;s.win=[];s.one(k,M,hero);s.win=w
        if rf=='flat':
            for a,d,n,L in edges(b.p): bx(M,'metalroof',a+d*L/2,d,n,L+.1,.3,k.z+h-.25,k.z+h+.35,tuple(x*.7 for x in col))
        if not hero: return
        if mat=='cladding': ribs(M,b.p,k.z-.2,k.z+h-.3,tuple(x*.84 for x in col),1.05)
        i=0
        for a,d,n,L in edges(b.p):
            m=a+d*L/2
            if L<5 or s.neighbour(b,m+n*.6): continue
            if base: bx(M,'brick',m+n*.04,d,n,L,.1,k.z-.3,k.z+1.1,base)
            N=max(1,round(L/gate_every))
            for j in range(N):
                x=L*(j+.5)/N;q=a+d*x;g=float(dtm(*(q+n)));i+=1
                if i%4!=3 and gates: w=min(4.2,L*.6);s.addwin(q+n*.05,g+.05,n,w,min(4.4,h-1.4),GARAGE,gc,j);bx(M,'metal',q+n*.5,d,n,w+.5,1.,g+min(4.4,h-1.4)+.15,g+min(4.4,h-1.4)+.27,(70,74,78),True)
                else: s.addwin(q+n*.05,g+.06,n,1.1,2.2,GDOOR,(60,64,68),j);s.addwin(q+d*min(2.6,L/2-1)+n*.05,g+1,n,2.,1.3,SQUARE,(226,226,220),j)
            if win and h>5.5:
                for j in range(int(L/3.2)): s.addwin(a+d*(L*(j+.5)/int(L/3.2))+n*.04,k.z+h-1.75,n,2.3,1.0,SQUARE,(90,94,96),j)
        if name:
            a,d,n,L=max(edges(b.p),key=lambda e:e[3]*(1 if not s.neighbour(b,e[0]+e[1]*e[3]/2+e[2]*.6) else .1));sign(s,a+d*L*.5+n*.1,k.z+h-2.9,n,min(L*.5,len(name)*.75),1.,name,light)
    return f
def brick(L=3,fh=3.6,col=(168,98,76),rs='gabled',rm='tile',rc=(160,84,62),pitch=38,ty=DANNE,cfg=None,style='b1900',fc=(240,238,230),wm='brick',eave=None):
    """older brick house, through the general builder with fixed values"""
    def f(s,b,M,hero):
        k=sub(b,b.p,style=style,wm=wm,wc=col,rs=rs,rm=rm if rs!='flat' else 'felt',rc=rc,L=L,fh=fh,g=fh+.3,pitch=math.radians(pitch),cfg=cfg or (2.9,1.3,1.9,.9,ty,fc,.14),fac={**b.fac,'win':fc,'quoin':False,'rust':False,'dent':False,'sur':0,'light':(214,206,190)},z=G0(b.p))
        if eave: k.eave=eave
        s.one(k,M,hero)
    return f
def silopakhus(s,b,M,hero):
    """Odense Nye Silopakhus / DOK5000: hall with a green sheet front, a row of round silos above it and a gallery with two small pointed hats
    (photo from Sverigesgade, 2015). Which side the silos stand on is ESTIMATED"""
    c=V(560,1640);u=V(.949,.315);v=V(-.315,.949);p=b.p;G=G0(p);n=14 if hero else 8
    pts=np.array(p.exterior.coords);a=pts[0];L=np.linalg.norm(pts[-2]-pts[0]);d=(pts[-2]-pts[0])/L;o=V(d[1],-d[0]);N=p.intersection(Polygon([a-d*9,a+d*(L+9),a+d*(L+9)+o*60,a-d*9+o*60]))
    fr=p.intersection(Polygon([a-d*2-V(*-o)*-3,a+d*(L+2)-o*3,a+d*(L+2)+o*15,a-d*2+o*15]));hall=p.difference(fr.buffer(.01))
    bx(M,'cladding',a+d*L/2+o*7.5,d,o,L,15,G-.4,G+9,(64,124,66))
    if hero: ribs(M,orient(Polygon([a,a+o*15,a+o*15+d*L,a+d*L])),G,G+9,(50,98,54),.75)
    R=L/11/2
    for i in range(11):
        for j in(0,1,2): cyl(M,'concrete',a+d*(i+.5)*2*R+o*(R+.4+j*2*R*.9),R*.99,G+8.9,G+19.5,(206,202,190) if i%2 else (214,210,200),n,cap=False)
    m=a+d*L/2+o*(R*2.9);bx(M,'cladding',m,d,o,L-3,12.5,G+19.4,G+22.6,(64,112,66),True);bx(M,'metalroof',m,d,o,L-2.4,13.1,G+22.6,G+22.85,(84,90,90))
    for sg in(-1,1):
        q=m+d*sg*(L/2-5);bx(M,'plaster',q,d,o,3.2,3.2,G+22.8,G+24.4,(198,178,140));cyl(M,'tile',q,2.5,G+24.4,G+27,(150,80,60),4,.05,False)
    if hero:
        for k in range(22):
            for g in(-1,1): s.addwin(m+d*((k+.5)/22-.5)*(L-5)+o*g*6.28,G+20.4,o*g,1.3,1.2,SQUARE,(226,226,214),k)
        for k in range(5): s.addwin(a+d*L*(k+.5)/5-o*.06,G+.1,-o,3.6,4.2,GARAGE if k%2 else SQUARE,(214,216,210),k)
    for q in polys(hall):
        q=orient(q.simplify(.05))
        if q.area>20: k=sub(b,q,style='new',wm='brick',wc=(160,98,78),rs='gabled',rm='slate',rc=(104,104,108),L=2,fh=4,g=4,pitch=math.radians(24),cfg=(4.2,2.3,2.4,1.,SQUARE,(64,68,70),.16),z=G);s.one(k,M,hero)
# ---------- Nordatlantisk Hus ----------
def nordatlantisk(s,b,M,hero):
    """black sheet-clad house: a low folded part with a glass ground floor to the quay and a tower with sloping top. From photos of 2014-2020"""
    p=b.p;G=G0(p);blk=(54,51,54);tw=orient(Polygon([(345.3,1245.8),(353,1233.8),(366.6,1241.3),(359.2,1254.1)]));low=orient(max(polys(p.difference(tw.buffer(.02)).buffer(0)),key=lambda q:q.area))
    def skin(q,zf,lv,bay,pick):
        """walls up to zf, roof as triangles of zf; real openings near"""
        for a,d,n,L in edges(q):
            if L<.3: continue
            m=max(1,int(L/6));
            for i in range(m): # upper wall in strips, so the eaves line can slope
                x0,x1=a+d*L*i/m,a+d*L*(i+1)/m;face(M,'cladding',[(*x0,G+lv),(*x1,G+lv),(*x1,zf(x1)),(*x0,zf(x0))],blk,(*n,0))
            hero and [face(M,'cladding',[(*(a+d*x+n*.03-d*.03),G+lv),(*(a+d*x+n*.03+d*.03),G+lv),(*(a+d*x+n*.03+d*.03),zf(a+d*x)),(*(a+d*x+n*.03-d*.03),zf(a+d*x))],(30,29,32),(*n,0)) for x in np.arange(.3,L,.55)]
            pick(a,d,n,L)
    # low part: ridge along the quay side, two folds
    c=V(379,1246);u=V(.5,-.866);w=V(.866,.5)
    def zl(x):
        t=(V(*x)-c)@u;r=(V(*x)-c)@w;return G+10.6-abs(r-2)*.3-abs(abs(t)-9)*.2-(1.6 if t>9 else 0)
    def pl(a,d,n,L):
        if not hero: face(M,'glassroof',[(*(a+n*.02),G),(*(a+d*L+n*.02),G),(*(a+d*L+n*.02),G+3.4),(*(a+n*.02),G+3.4)],(40,48,52),(*n,0));return
        face(M,'cladding',[(*a,G),(*(a+d*L),G),(*(a+d*L),G+3.45),(*a,G+3.45)],(40,39,42),(*n,0));nb=max(1,round(L/2.3))
        for k in range(nb): s.addwin(a+d*L*(k+.5)/nb+n*.02,G+.08,n,L/nb-.1,3.25,TALL if k%4 else GDOOR,(38,38,40),k)
        for x,y,ww,hh in((.3,4.8,3.6,2.2),(.72,4.4,1.2,2.6),(.52,6.0,1.1,1.5)):
            if L>8 and zl(a+d*L*x)>G+y+hh+.3: s.addwin(a+d*L*x+n*.05,G+y,n,ww,hh,SQUARE if ww>2 else TALL,(34,34,36),int(x*9))
    for a,d,n,L in edges(low): face(M,'granite',[(*a,G-.5),(*(a+d*L),G-.5),(*(a+d*L),G+.1),(*a,G+.1)],(90,90,90),(*n,0))
    skin(low,zl,3.4,2.3,pl)
    for s0 in(-60,-9,0,9): # roof cut along the folds
        s1={-60:-9,-9:0,0:9,9:60}[s0]
        for t0,t1 in((-60,2),(2,60)):
            for q in part(low,c,u,w,s0,s1,t0,t1): f0=(s0+s1)/2;M.flat('metalroof',q.buffer(.05,join_style='mitre'),0,(62,60,64),hf=lambda X,Y:np.array([G+10.6-abs((V(x,y)-c)@w-2)*.3-abs(abs((V(x,y)-c)@u)-9)*.2-(1.6 if f0>9 else 0) for x,y in zip(X,Y)]))
    # tower
    ct,ut,vt,Lt,Wt=frame_of(tw);zt=lambda x:G+22.5-max(0,(V(*x)-ct)@ut+2)*.28-max(0,-((V(*x)-ct)@ut)-4)*.9
    def pt(a,d,n,L):
        for f in range(7):
            for k in range(max(1,round(L/1.9))):
                x=(k+.5)*1.9
                if (f*5+k*3)%4<2 and .9<x<L-.9 and zt(a+d*x)>G+1+f*3.05+2.5: s.addwin(a+d*x+n*.04,G+.9+f*3.05,n,.75,1.95,TALL,(226,226,220),f*9+k) if hero else face(M,'frame',[(*(a+d*(x-.35)+n*.04),G+.9+f*3.05),(*(a+d*(x+.35)+n*.04),G+.9+f*3.05),(*(a+d*(x+.35)+n*.04),G+2.8+f*3.05),(*(a+d*(x-.35)+n*.04),G+2.8+f*3.05)],(120,130,134),(*n,0))
    skin(tw,zt,-.4,1.9,pt)
    for t0,t1 in((-60,-4),(-4,-2),(-2,60)):
        for q in part(tw,ct,ut,vt,t0,t1): M.flat('metalroof',q,0,(62,60,64),hf=lambda X,Y:np.array([zt((x,y)) for x,y in zip(X,Y)]))
    a,d,n,L=max(edges(low),key=lambda e:e[2]@V(.3,-.95)*min(e[3],14));sign(s,a+d*L*.5+n*.12,G+7.6,n,8.2,.95,'NORDATLANTISK HUS',1)
    a,d,n,L=max(edges(low),key=lambda e:e[2]@V(.866,.5)*e[3]);sign(s,a+d*L*.35+n*.12,G+6.9,n,7.,.8,'NORDATLANTISK HUS',1)
def faf(s,b,M,hero):
    """FAF-pakhus: long red brick hall with a concrete frame round the entrance bay (height 5 m in the map, eaves at the quay a little higher on the photo)"""
    G=G0(b.p);c,u,v,L0,W0=frame_of(b.p);col=(166,88,66);fr=(176,168,154);p=b.p;E=6.6
    for a,d,n,L in edges(p):
        windows(s,M,a,d,n,L,G,[(G,E)],4.6,lambda f,k,nb:[(3.,2.2,1.5,SQUARE,(52,54,56),.18,None),(2.6,3.2,.05,GDOOR,(44,46,48),.18,None),(3.,2.2,1.5,SQUARE,(52,54,56),.18,None),(1.4,1.2,2.6,SQUARE,(52,54,56),.14,None)][(k*3+1)%4],'brick',col,hero,top=G+E+.5)
        if hero:
            bx(M,'concrete',a+d*L/2+n*.06,d,n,L,.16,G+E+.1,G+E+.55,fr)
            for k in range(round(L/9.2)+1): bx(M,'concrete',a+d*min(max(k*9.2,.25),L-.25)+n*.06,d,n,.5,.16,G-.3,G+E+.1,fr)
    flat(M,p,G+E,.5,hero=hero,kit=5)
    for k in range(5): bx(M,'glassroof',c+u*(k-2)*9.5,u,v,5,3.2,G+E,G+E+.8,(120,140,146))
    q=c+u*(L0/2-5)+v*0;bx(M,'brick',q,u,v,9.8,W0-.3,G+E,G+E+3.9,col);bx(M,'concrete',q,u,v,10.1,W0,G+E+3.9,G+E+4.4,fr)
    for g in(-1,1):
        for k in(-1,0,1): hero and s.addwin(q+u*k*2.8+v*g*(W0/2-.1),G+E+1.2,v*g,1.3,1.5,SQUARE,(70,72,74),k)
    for k in(-2,-1,0,1,2): hero and s.addwin(q+v*k*3+u*4.93,G+E+1.2,u,1.3,1.5,SQUARE,(70,72,74),k)
def houseboat(s,b,M,hero):
    """black timber houseboat with round windows and a roof terrace (2015 photo)"""
    c,u,v,L,W=frame_of(b.p);z=.05;bx(M,'concrete',c,u,v,L,W,z-.4,z+.75,(120,118,112));bx(M,'wood',c-u*1.3,u,v,L-3.4,W-.9,z+.75,z+4.,(52,50,50));bx(M,'wood',c,u,v,L-.4,W-.3,z+4,z+4.2,(190,186,176),True);bx(M,'wood',c-u*3,u,v,L*.42,W*.7,z+4.2,z+6.7,(228,226,220));bx(M,'felt',c-u*3,u,v,L*.44,W*.76,z+6.7,z+6.85,(90,90,92))
    for g in(-1,1):
        for k in range(6):
            q=c-u*1.3+u*((k+.5)/6-.5)*(L-5)+v*g*(W/2-.45)
            for r,o,cc in((.62,.03,(224,222,214)),(.48,.05,(40,50,56))): face(M,'frame' if r>.5 else 'glassroof',[(*(q+v*g*o+u*math.cos(t)*r),z+2.5+math.sin(t)*r) for t in np.arange(12)/12*6.283],cc,(*(v*g),0))
        hero and [s.addwin(c-u*(3+k*2)+v*g*(W*.35+.02),z+4.5,v*g,1.7,1.6,SQUARE,(60,62,64),k+2) for k in(-1,0,1)]
        beam(M,'frame',(*(c-u*L*.46+v*g*(W/2-.25)),z+5.25),(*(c+u*L*.46+v*g*(W/2-.25)),z+5.25),.07,(60,62,64))
        for k in range(9): beam(M,'frame',(*(c+u*(k-4)*L*.115+v*g*(W/2-.25)),z+4.2),(*(c+u*(k-4)*L*.115+v*g*(W/2-.25)),z+5.25),.05,(60,62,64))
# ---------- offices ----------
def glasshouse(s,b,M,hero):
    """the glass office on Englandsgade: seven floors at both ends, lower in the middle; bands of green glass and white edges. Step heights ESTIMATED from a 2014 photo"""
    p=b.p;G=G0(p);c,u,v,L,W=frame_of(p);fh=3.55
    for s0,s1,fl in((-.5,-.2,7),(-.2,.17,5),(.17,.5,6)):
        for q in part(p,c,u,v,s0*L,s1*L) if u[1]<0 else part(p,c,-u,-v,s0*L,s1*L):
            E=G+fh*fl+.3
            for a,d,n,l in edges(q):
                if not hero: windows(s,M,a,d,n,l,G,[(G+fh*i,fh) for i in range(fl)],2.6,None,'cladding',(150,184,180),False,top=E+.5);continue
                face(M,'glassroof',[(*a,G-.4),(*(a+d*l),G-.4),(*(a+d*l),E+.5),(*a,E+.5)],(104,142,138),(*n,0));nb=max(1,round(l/2.7))
                for f in range(fl):
                    z=G+.3+f*fh;bx(M,'metalroof',a+d*l/2+n*.1,d,n,l+.2,.24,z+fh-.34,z+fh-.16,(222,228,226),True)
                    for k in range(nb): s.addwin(a+d*l*(k+.5)/nb+n*.02,z+.5,n,l/nb-.06,fh-1.0,SQUARE if k%3 else TALL,(196,206,204),f*17+k)
            flat(M,q,E,.5,hero=hero,kit=3,edge=(206,214,212))
def office3(s,b,M,hero):
    """red brick office with dark posts below and dark-green arched windows (photo 2014)"""
    G=G0(b.p);p=b.p;col=(172,92,68);hs=[(G,4.2),(G+4.2,3.7),(G+7.9,3.9)]
    for a,d,n,L in edges(p):
        nb=windows(s,M,a,d,n,L,G,hs,3.1,lambda f,k,nb:(2.5,3.6,.05,TALL,(40,46,44),.5,None) if f==0 else (1.5,2.1,.8,DANNE,(44,58,54),.15,None) if (k+1)%4 else (2.6,2.6,.4,SQUARE,(40,46,44),.15,None),'brick',col,hero,top=G+12.5)
        if hero:
            bx(M,'concrete',a+d*L/2+n*.05,d,n,L,.14,G+4.0,G+4.25,(196,184,164));bx(M,'concrete',a+d*L/2+n*.08,d,n,L,.2,G+11.9,G+12.1,(196,184,164))
            for k in range(nb): x=L*(k+.5)/nb;[bx(M,'brick',a+d*(x+math.cos(t)*.86)+n*.05,d,n,.34,.1,G+10.75+math.sin(t)*.42,G+11.05+math.sin(t)*.42,(140,70,54)) for t in(.5,1.05,1.57,2.1,2.64)] if (k+1)%4 and L>4 else None
    flat(M,p,G+11.9,.6,hero=hero,kit=4);q=V(*p.centroid.coords[0]);bx(M,'glassroof',q,(1,0),(0,1),7,5,G+11.9,G+14.6,(110,140,146))
def blackhouse(s,b,M,hero):
    """black timber warehouse with white windows (photo 2014)"""
    k=sub(b,b.p,style='new',wm='wood',wc=(50,47,46),rs='gabled',rm='slate',rc=(70,72,76),L=2,fh=3.1,g=3.3,pitch=math.radians(36),cfg=(2.3,1.25,1.5,.85,DANNE,(240,240,236),.06),z=G0(b.p),id=b.id+2);s.one(k,M,hero)
    if hero:
        for a,d,n,L in edges(b.p): bx(M,'wood',a+d*L/2+n*.06,d,n,L,.12,k.z+3.2,k.z+3.45,(238,238,232))
def woodhub(s,b,M,hero):
    """WoodHub (C.F. Moeller, 2025): two C-shaped wings stepping from three to six floors round a seven-storey middle, red-brown aluminium (press text of the architect). Exact steps ESTIMATED"""
    p=orient(b.p);G=G0(p);c,u,v,L,W=frame_of(p);col=(150,84,64)
    cuts=[(-.5,-.37,3),(-.37,-.24,4),(-.24,-.09,6),(-.09,.09,7),(.09,.24,6),(.24,.37,5),(.37,.5,3)];fh=3.75
    for i,(s0,s1,fl) in enumerate(cuts):
        for q in part(p,c,u,v,s0*L,s1*L):
            E=G+4.3+fh*(fl-1);hs=[(G+.1,4.2)]+[(G+4.3+fh*k,fh) for k in range(fl-1)];tone=tuple(x*(1+.05*((i%3)-1)) for x in col)
            for a,d,n,l in edges(q):
                m=a+d*l/2+n*.5;ins=p.contains(Point(m));low=max([0]+[f2 for t0,t1,f2 in cuts if t0*L<(m-c)@u<t1*L]) if ins else 0
                if ins and low>=fl: continue # shared wall, hidden
                H=hs[low:] if ins else hs;zb=H[0][0]
                nb=windows(s,M,a,d,n,l,zb,H,2.9,lambda f,k,nb:(2.6,3.6,.05,TALL if k%4 else GDOOR,(52,40,36),.4,None) if f==0 and not ins else (2.35,2.35,.7,SQUARE,(64,46,40),.22,None) if (k+f)%5 else (1.2,2.35,.7,TALL,(64,46,40),.22,None),'cladding',tone,hero,z0=zb-.1 if ins else None,top=E+.5)
                if hero and l>3:
                    for (z,h) in H: bx(M,'cladding',a+d*l/2+n*.07,d,n,l,.16,z+h-.14,z+h+.1,tuple(x*.8 for x in tone),True)
                    for k in range(nb+1): bx(M,'cladding',a+d*min(max(l*k/nb,.06),l-.06)+n*.1,d,n,.11,.22,H[1 if not ins and len(H)>1 else 0][0],E+.4,tuple(x*.9 for x in tone))
            flat(M,q,E,.5,hero=hero,kit=3,edge=(120,70,54))
            fl<6 and M.flat('grass',q.buffer(-2.5) if q.buffer(-2.5).geom_type=='Polygon' and not q.buffer(-2.5).is_empty else q.centroid.buffer(.5),E+.12,(220,226,200)) # green terraces on the steps
def stjerneskibet(s,b,M,hero):
    """Stjerneskibet: five-storey concrete office (map: contemporary, concrete). Facade ESTIMATED: white concrete bands between ribbon windows"""
    G=G0(b.p);p=b.p;hs=[(G+.1,3.7)]+[(G+3.8+3.4*i,3.4) for i in range(4)];E=G+17.4
    for a,d,n,L in edges(p):
        nb=windows(s,M,a,d,n,L,G,hs,2.6,lambda f,k,nb:(2.52,2.9,.1,TALL if k%3 else GDOOR,(46,50,54),.3,None) if f==0 else (2.54,1.75,.85,SQUARE,(50,54,58),.3,None),'concrete',(222,220,212),hero,top=E+.6)
        if hero and L>3: [bx(M,'concrete',a+d*L/2+n*.14,d,n,L+.28,.3,z+.05,z+.72,(232,230,224),True) for z,h in hs[1:]]
    flat(M,p,E,.6,hero=hero,kit=2);q=V(*p.centroid.coords[0]);bx(M,'glassroof',q,(.67,-.74),(.74,.67),8,6,E,E+2.9,(120,140,148));beam(M,'frame',(*q,E+2.9),(*q,E+8),.16,(220,220,216))
    a,d,n,L=max(edges(p),key=lambda e:e[2]@V(-.7,-.7)*e[3]);sign(s,a+d*L/2+n*.35,G+3.95,n,6.5,.62,'STJERNESKIBET',0)
def kraftcentral(s,b,M,hero):
    """Thriges Kraftcentral: brick gable with yellow bands, tall iron windows, slate roof and a rusty chimney pipe (photo)"""
    G=G0(b.p);c,u,v,L,W=frame_of(b.p);pts=b.p;col=(176,96,70);Y=(222,188,116);main=orient(Polygon([(905.6,1104.9),(921.8,1102.4),(916.7,1070.1),(900.1,1072.7)]));ann=[orient(q) for q in polys(b.p.difference(main.buffer(.02))) if q.area>5]
    k=sub(b,main,style='new',wm='brick',wc=col,rs='gabled',rm='slate',rc=(74,80,90),L=1,fh=7.6,g=7.6,eave=7.6,pitch=math.radians(31),cfg=(3.6,2.5,3.1,3.3,SQUARE,(48,62,56),.25),z=G,id=b.id*5+3);w=s.win;s.win=[];k.style='shed';s.one(k,M,hero);s.win=w
    for q in ann: s.one(sub(b,q,style='shed',wm='brick',wc=col,rs='flat',rm='felt',rc=(90,90,92),L=1,fh=3.6,g=3.6,eave=3.6,z=G),M,hero)
    for a,d,n,l in edges(main):
        gab=l<20;m=a+d*l/2;nb=4 if gab else 7
        for z,h,o in((G+3.15,.3,.1),(G+7.1,.55,.16)): bx(M,'plaster',m+n*o/2,d,n,l+.1,o,z,z+h,Y)
        if gab:
            hh=7.6+math.tan(math.radians(31))*l/2
            for g in(-1,1): beam(M,'plaster',(*(m+d*g*(l/2+.25)+n*.12),G+7.5),(*(m+n*.12),G+hh-.02),.42,Y)
        if hero:
            for i in range(nb):
                x=l*(i+.5)/nb;s.addwin(a+d*x+n*.02,G+3.75,n,2.6 if gab else 1.5,2.9,SQUARE,(48,62,56),i);(i%2==0 or not gab) and s.addwin(a+d*x+n*.02,G+.15,n,1.8 if gab else 1.3,2.6,GDOOR if gab else DANNE,(44,58,52),i)
            if gab: [s.addwin(m+d*g*2.1+n*.03,G+9.1,n,1.,1.8,TALL,(44,58,52),3) for g in(-1,1)]
    cyl(M,'frame',V(922.9,1104),.78,G-.2,G+9.4,(122,80,60),14);hero and [cyl(M,'frame',V(922.9,1104),.84,G+z,G+z+.16,(100,64,50),14) for z in(3,6,9.2)]
def storms(s,b,M,hero):
    """Storms Pakhus: long brick hall, low wings and a round vault in the middle (photo of the gable)"""
    p=b.p;G=G0(p);c,u,v,L,W=frame_of(p);Yb=(196,156,104);Rb=(168,84,62);hw=W/2;K=[(-hw,4.9),(-5.6,7.9),(-5.6,8.3)]+[(-5.6*math.cos(t),8.3+4.1*math.sin(t)) for t in np.linspace(.2,math.pi-.2,8 if hero else 5)]+[(5.6,8.3),(5.6,7.9),(hw,4.9)]
    for (y0,h0),(y1,h1) in zip(K,K[1:]):
        if abs(y1-y0)+abs(h1-h0)<.05: continue
        mt='felt' if abs(y0)<5.7 and abs(y1)<5.7 else 'slate';N=8
        for i in range(N): s0,s1=-L/2-.3+(L+.6)*i/N,-L/2-.3+(L+.6)*(i+1)/N;face(M,mt,[(*(c+u*s0+v*y0),G+h0),(*(c+u*s1+v*y0),G+h0),(*(c+u*s1+v*y1),G+h1),(*(c+u*s0+v*y1),G+h1)],(96,98,100) if mt=='slate' else (120,118,114),(*(v*((y0+y1)*.1)),1))
    for i in range(12): # roof lights along the vault
        for g in(-1,1): q=c+u*(i-5.5)*L/12.4;face(M,'glassroof',[(*(q+u*x+v*g*5.6*math.cos(t)*1.015),G+8.3+4.1*math.sin(t)*1.02) for x,t in((-1.6,.75),(1.6,.75),(1.6,1.15),(-1.6,1.15))],(150,170,176),(*(v*g),1))
    for sg in(-1,1):
        o=u*sg;q=c+o*(L/2-.05);prof=[(y,h) for y,h in K]
        face(M,'brick',[(*(q+v*-hw),G-.5),(*(q+v*hw),G-.5),(*(q+v*hw),G+4.9),(*(q+v*5.6),G+7.9),(*(q-v*5.6),G+7.9),(*(q-v*hw),G+4.9)],Yb,(*o,0));face(M,'brick',[(*(q+v*y),G+h) for y,h in K if abs(y)<=5.61],Yb,(*o,0))
        for g in(-1,1): bx(M,'brick',q+v*g*4.7+o*.12,v,o,2.,.3,G-.4,G+8.6,Rb)
        for (y0,h0),(y1,h1) in zip(K[2:-2],K[3:-1]): beam(M,'wood',(*(q+v*y0+o*.25),G+h0),(*(q+v*y1+o*.25),G+h1),.36,(112,74,52))
        for g in(-1,1): beam(M,'wood',(*(q+v*g*hw+o*.2),G+4.9),(*(q+v*g*5.6+o*.2),G+7.9),.32,(112,74,52))
        bx(M,'cladding',q+o*.1,v,o,7.2,.1,G+6.2,G+8.6,(150,168,186));sign(s,q+o*.17,G+6.9,o,6.6,1.15,'STORMS PAKHUS' if sg<0 else 'ERIC STORM A/S',1)
        if hero:
            s.addwin(q+o*.03,G+.1,o,3.6,4.4,SQUARE,(70,48,40),1)
            for y in(-13,-9.6,9.6,13): s.addwin(q+v*y+o*.03,G+1.2,o,2.2,2.,SQUARE,(60,70,64),int(y))
    for g in(-1,1):
        o=v*g;q=c+o*(hw-.05);face(M,'brick',[(*(q-u*L/2),G-.6),(*(q+u*L/2),G-.6),(*(q+u*L/2),G+4.9),(*(q-u*L/2),G+4.9)],Yb,(*o,0))
        for k in range(18): x=(k-8.5)*L/18.;hero and (s.addwin(q+u*x+o*.03,G+(1.5 if k%5!=2 else .1),o,2.6 if k%5!=2 else 3,2.2 if k%5!=2 else 3.4,SQUARE if k%5!=2 else GARAGE,(60,70,64),k),bx(M,'brick',q+u*(x+L/36)+o*.1,u,o,.5,.25,G-.4,G+4.8,Rb))
def tietgen(s,b,M,hero):
    """new Tietgen school: curved fronts of upright timber slats with glass bands between them (photo of the entrance)"""
    G=G0(b.p);OAK=(184,138,92);hs=[(G+.1,3.9)]+[(G+4+3.7*i,3.7) for i in range(3)];E=G+15.1
    for a,d,n,L in edges(b.p):
        windows(s,M,a,d,n,L,G,hs,2.4,lambda f,k,nb:(2.3,3.3,.05,GDOOR,(56,52,48),.2,None) if f==0 else (2.25,1.9,.95,SQUARE,(70,62,54),.2,None) if (k*2+f)%7<5 else None,'wood',OAK,hero,top=E+.7)
        if hero:
            for i in range(3): z=G+4+3.7*i;[bx(M,'wood',a+d*(x+.15)+n*.1,d,n,.09,.16,z-.35,z+.95,tuple(c*(.9+.14*((j*7+i)%5)/5) for c in OAK)) for j,x in enumerate(np.arange(0,L-.1,.42))]
    flat(M,b.p,E,.7,hero=hero,kit=4,edge=(150,112,76))
def toldkammer(s,b,M,hero): brick(2,3.5,(176,92,70),'hipped','slate',(92,94,100),35)(s,b,M,hero)
def warehouse_flats(col,fl=4,fh=3.0,pitch=36,rc=(96,90,88)):
    """Pakhuskajen: brick homes with warehouse gables. Number of floors and colours ESTIMATED"""
    def f(s,b,M,hero):
        from buildings import split
        for i,q in enumerate(split(orient(b.p.simplify(1.2)))):
            if q.area<14: continue
            c,u,v,L,W=frame_of(q);m=max(1,round(L/19)) if W>6 else 1
            for j in range(m):
                for r in part(q,c,u,v,-L/2-1+(L+2)*j/m,-L/2-1+(L+2)*(j+1)/m):
                    k=(i*2+j)%3;n=fl+(1 if k==1 else 0)-(1 if r.area<70 else 0);cc=col[k]
                    s.one(sub(b,r,style='new',wm='brick',wc=cc,rs='gabled' if r.area>70 else 'flat',rm='tile' if k!=2 else 'slate',rc=rc if k else (150,82,62),L=max(1,n),fh=fh,g=fh+.2,pitch=math.radians(pitch),cfg=(2.7,1.5,2.1,.3,TALL,(46,48,52),.2),z=G0(b.p),t={**b.t,'building':'apartments'},id=b.id+i*13+j),M,hero)
    return f
BR=[(170,104,82),(198,160,128),(126,84,74)]
CUSTOM={
 392298865:silo_faf,392298866:brickblock(4,3.9,(156,86,64)),392298849:faf,326215795:nordatlantisk,392298851:houseboat,
 326215797:shed('cladding',(86,122,92),6.5,'gabled',(96,104,100),name='ODENSE HAVN',light=1),392298859:shed('brick',(160,92,70),6,'gabled',(120,118,116),rm='slate'),851942536:shed('wood',(92,60,46),3.2,'gabled',gates=1,win=False),851942547:shed('wood',(70,90,98),3.,'flat',gates=1,win=False),
 # Siloeen
 392315925:silo_main,392316239:silos(2,2,26,0,head=2.6,hcol=(150,152,150)),392316238:brickblock(4,4.,(150,120,100),band=(170,164,150)),392316858:shed('concrete',(176,170,158),9,'gabled',(92,94,98),rm='slate',pitch=30),392316856:tank,392316854:mill,392316855:shed('brick',(150,86,68),7,'gabled',(80,80,84),rm='slate',pitch=30),392316857:shed('cladding',(196,200,198),6,'gabled'),1161632320:shed('wood',(150,120,90),3.,'flat',gates=0,win=False),
 # Domicilioeen
 148133797:glasshouse,190246521:office3,452493457:blackhouse,148133801:flats(4,3.1,mat='concrete',col=(196,196,190),pan=(96,98,100),bal='glass',every=2,top='set'),452493456:flats(6,3.0,col=(236,236,232),pan=(150,140,128),bal='stag'),
 # Promenadebyen: three from photos, two ESTIMATED
 265910512:flats(8,3.05,mat='cladding',col=(64,68,78),pan=(100,104,112),bal='glass',every=3,end=('plaster',(236,236,234)),frame=True),265910511:flats(8,3.05,col=(234,234,230),pan=(140,128,116),bal='stag',every=2),265910513:flats(8,3.05,mat='concrete',col=(190,192,188),pan=(84,90,92),bal='glass',every=2,top='pergola'),452493461:flats(8,3.0,mat='brick',col=(206,186,158),pan=(120,96,76),bal='glass'),542451219:flats(8,3.0,mat='brick',col=(122,90,80),pan=(74,70,70),bal='glass'),
 756480361:flats(8,3.0,col=(236,236,232),pan=(70,74,80),bal='stag',every=2),531785965:flats(5,3.0,col=(232,232,228),pan=(128,120,110),bal='glass',every=2,top='set'),531785964:flats(5,3.0,mat='brick',col=(168,120,96),pan=(90,84,80),bal='glass',every=2),
 153182611:flats(5,3.0,mat='brick',col=(162,104,84),pan=(84,82,82),bal='glass',every=3,shopf=True),756480090:flats(5,3.0,col=(234,234,230),pan=(130,122,112),bal='stag'),756480091:flats(6,3.0,mat='brick',col=(176,132,104),bal='glass'),756480092:flats(5,3.0,col=(226,226,222),bal='stag'),12645201:flats(6,3.0,mat='brick',col=(190,150,120),pan=(92,86,80),bal='glass',shopf=True),
 190246415:flats(4,3.5,mat='brick',col=(150,92,76),pan=(70,72,76),bal='none',every=99,bay=3.4),937409167:flats(4,3.1,mat='brick',col=(190,152,122),bal='glass',shopf=True),937409165:flats(5,3.1,mat='brick',col=(150,98,82),bal='glass',shopf=True),
 937409166:flats(3,3.9,g=5.,mat='brick',col=(176,128,102),pan=(80,78,78),bal='glass',every=4,bay=4.2,shopf=True,top='set'),
 1126484701:shed('wood',(150,118,86),2.9,'flat',gates=0,win=False),1126484702:shed('wood',(120,92,68),2.7,'flat',gates=0,win=False),190246768:toldkammer,
 # Pakhuskajen
 1175868319:warehouse_flats(BR,4),1175868320:warehouse_flats(BR[::-1],4),1175868321:warehouse_flats(BR[1:]+BR[:1],3),1175868322:warehouse_flats(BR,2,pitch=34),
 # Sverigesgade and the east quay
 335733193:silopakhus,1593362977:shed('brick',(178,122,96),8,'flat',gates=2,win=True),392318806:silos(1,2,16,0,head=3,hcol=(226,226,222)),335733192:shed('cladding',(206,206,200),8.5,'flat',gates=3),392315403:brick(3,3.3,(164,92,70),'gabled','tile',(150,82,60),34),527492907:shed('brick',(188,160,128),7.5,'gabled',(120,118,114),rm='slate',pitch=22),
 392318804:shed('plaster',(226,226,220),8,'gabled',(96,98,102),rm='slate',pitch=26),527492905:shed('concrete',(186,182,172),8.5,'flat'),614848702:shed('brick',(150,78,58),5.,'gabled',(120,112,106),rm='felt',pitch=20),527481182:flats(3,3.9,g=4.6,mat='plaster',col=(228,232,232),pan=(120,140,150),bal='none',every=99,bay=4.4,fc=(40,44,48)),
 527481183:brick(3,3.7,(140,182,206),'hipped','slate',(84,88,94),24,wm='plaster'),527481184:shed('plaster',(196,212,216),7,'gabled',(96,98,102),rm='slate'),344879582:shed('cladding',(170,90,70),5.5,'gabled'),654134356:shed('cladding',(190,194,194),7,'flat'),392315402:shed('brick',(168,104,80),10,'gabled',(100,98,98),rm='slate',pitch=26),335733195:shed('brick',(172,110,86),8,'flat'),
 527437599:shed('cladding',(212,212,206),7,'flat'),344879579:shed('cladding',(176,182,186),8,'flat'),385244560:shed('cladding',(96,118,136),7,'gabled'),527437598:shed('brick',(184,140,110),6.5,'flat'),344879576:shed('concrete',(196,190,178),7,'gabled'),
 340022860:stjerneskibet,
 # south of the harbour
 17649397:woodhub,290967091:storms,361706180:kraftcentral,1289117125:tietgen,117502315:flats(3,3.6,mat='brick',col=(190,112,76),pan=(226,222,212),bal='none',every=99,bay=3.2,fc=(238,238,232)),
}
