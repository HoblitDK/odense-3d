"""What stands round Odense Havnebad: the two terraced white blocks of Promenadebyen with open gallery stairs and corten bays, the towers beside them,
the office west of the basin, Havnetoldkammeret, the stepped lawn, the concrete square with masts, play hills and courts, the corten parking hall, and the painted FAF silo.
Outlines from GeoDanmark; roof heights from the height model; windows, bays, stairs and steps read off the slanted and straight-down aerial photos 2025/2026
(all Klimadatastyrelsen, CC BY 4.0) and two pictures on Wikimedia Commons (Promenadebyen 2014, CC0; Havnetoldkammeret 2011, CC BY-SA 3.0). Only looked at, nothing copied.
ESTIMATED: depth of galleries, what is hidden in the shadow side, the lowest stair flight, glass and frame colours, height of the masts (from their shadow).
The painting on the silo is a plain pattern of our own (a winding line with ribs, rings and waves) in the same grey tones, not a copy of the artwork."""
import math,random,numpy as np,shapely,common
from common import *
from landmarks import bx,beam
from meshio import Mesh,tri
import lm_harbour,lm_harbour_b,lm_harbour_q
from lm_harbour import face,cyl
from lm_harbour_b import edges,flat,orient,G0,TALL,SHOP,DOOR,GDOOR,SQUARE,GARAGE,box_balcony,frame_of
V=lambda *a:np.array(a,float)
WH=(240,240,236);CONC=(206,204,198);CO=(168,110,74);SED=(112,86,74);FELT=(84,88,94);DK=(60,64,70);FR=(46,50,54);STEEL=(150,158,164);CORT=(128,82,60)
T1,T2,TOWER,DARKB,WHITEB,OFFICE,TOLL,HALL,FLATS,NEFL,FAFS=531785964,531785965,756480361,265910512,265910511,190246739,190246768,937409166,937409167,153182611,392298865
DECKS=(756480359,756480360)
GEO={T1,T2,TOWER,DARKB,WHITEB,OFFICE,TOLL,HALL,FLATS,NEFL,*DECKS}
# ---------- helpers ----------
def nrm(d): return V(d[1],-d[0])
def pane(M,mat,a,d,n,p,col,o=0.,uv1=None):
    """upright polygon p (x along d, z height) on a wall, o metres out"""
    for q in polys(p):
        v,f=tri(q)
        if len(f): M.add(mat,np.c_[a+np.outer(v[:,0],d)+n*o,v[:,1]],f,v,col)
def rect(x0,x1,y0,y1): return Polygon([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
def facade(s,M,a,b,p,O,mat,col,hero,blocks=(),farcol=(58,66,74)):
    """wall a->b (outside on the right hand). p: outline (x,z) or (z0,z1). O: openings (x0,x1,z0,z1,type,frame,recess). far copy: blocks [(x0,x1,z0,z1,windows,floors)]"""
    a,b=V(*a),V(*b);L=np.linalg.norm(b-a);d=(b-a)/L;n=nrm(d);p=rect(0,L,*p) if isinstance(p,tuple) else p;P=lambda x,z,o=0:(*(a+d*x+n*o),z)
    if not hero:
        R=[]
        for x0,x1,y0,y1,nb,nf in blocks:
            R.append(rect(x0,x1,y0,y1));M.quad(mat+'_w',P(x0,y0),P(x1,y0),P(x1,y1),P(x0,y1),col,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],uv1=[(0,0),(nb,0),(nb,nf),(0,nf)])
        q=p.difference(unary_union(R)) if R else p;pane(M,mat,a,d,n,q,col);return
    O=[o for o in O if o[1]-o[0]>.1]
    pane(M,mat,a,d,n,p.difference(unary_union([rect(*o[:4]) for o in O])) if O else p,col);r=tuple(c*.84 for c in col)
    for i,(x0,x1,y0,y1,ty,fc,rc) in enumerate(O):
        M.quad(mat,P(x0,y0),P(x0,y0,-rc),P(x0,y1,-rc),P(x0,y1),r);M.quad(mat,P(x1,y0,-rc),P(x1,y0),P(x1,y1),P(x1,y1,-rc),r);M.quad(mat,P(x0,y1,-rc),P(x1,y1,-rc),P(x1,y1),P(x0,y1),r);M.quad(mat,P(x0,y0),P(x1,y0),P(x1,y0,-rc),P(x0,y0,-rc),col)
        s.addwin(a+d*(x0+x1)/2-n*(rc-.02),y0,n,x1-x0,y1-y0,ty,fc,i)
def slab(M,mat,p,z0,z1,col,top=None,tm=None):
    """flat plate"""
    for q in polys(p):
        q=orient(q);M.flat(tm or mat,q,z1,top or col);M.flat(mat,q,z0,tuple(c*.8 for c in col),True)
        for a,d,n,L in edges(q): face(M,mat,[(*a,z0),(*(a+d*L),z0),(*(a+d*L),z1),(*a,z1)],col,(*n,0))
def roof(M,p,z,par,col,hero,edge=WH,mat='felt',w=.28):
    """flat roof with a pale edge"""
    for q in polys(p):
        q=orient(q);M.flat(mat,q,z,col)
        for a,d,n,L in edges(q):
            if hero: bx(M,'plaster',a+d*L/2-n*w/2,d,n,L,w,z-.05,z+par,edge)
            else: face(M,'plaster',[(*(a-n*w),z),(*(a+d*L-n*w),z),(*(a+d*L-n*w),z+par),(*(a-n*w),z+par)],edge,(*-n,0));face(M,'plaster',[(*a,z+par),(*(a+d*L),z+par),(*(a+d*L-n*w),z+par),(*(a-n*w),z+par)],edge,(0,0,1))
def pv(M,c,u,v,L,rows,z,hero):
    """rows of solar panels lying at a low angle"""
    for t in rows:
        q=c+v*t;face(M,'glassroof',[(*(q-u*L/2-v*.5),z+.12),(*(q+u*L/2-v*.5),z+.12),(*(q+u*L/2+v*.5),z+.42),(*(q-u*L/2+v*.5),z+.42)],(34,42,58),(0,0,1))
        if hero: bx(M,'metal',q+v*.5,u,v,L,.05,z,z+.42,(120,126,130))
Z0,FH=2.65,2.95   # floors of the white blocks: top of the ground floor slab and storey height, metres DVR90
fl=lambda k:Z0+FH*k
# ---------- the two terraced blocks ----------
STEPS=((22.2,26.75,8),(26.1,23.75,7),(31.4,20.8,6),(35.4,17.85,5),(39.2,14.9,4),(99,11.95,3))   # up to s, roof height, floors
def terrace(SW,SE,NE,NW):
    SW,SE,NE,NW=V(*SW),V(*SE),V(*NE),V(*NW);u=(SE-SW)/np.linalg.norm(SE-SW);v=V(-u[1],u[0]);P=lambda s_,t:SW+u*s_+v*t;S=lambda p:((p-SW)@u,(p-SW)@v)
    LS=np.linalg.norm(SE-SW);LN=np.linalg.norm(NE-NW);sn=S(NE)[0];D=S(NE)[1];foot=Polygon([SW,SE,NE,NW]);GAL=1.9
    def f(s,b,M,hero):
        pl,co='plaster','cladding'
        # north wall: a flight of steps, windows and pointed steel balconies in a chequered pattern
        Q=[(0,1.9),(LN,1.9),(LN,26.9)];lo=-1;Q=[];x=0;prev=None
        for (e,z,nf) in STEPS[::-1]:
            i=STEPS.index((e,z,nf));s0=STEPS[i-1][0] if i else -9;x1=min(LN,sn-s0);Q+=[(x,z+.15),(x1,z+.15)];x=x1
        p=Polygon([(0,1.9)]+Q+[(LN,1.9)]);O=[];B=[]
        top=lambda x:next(nf for e,z,nf in STEPS if sn-x<e)
        for c,par in((2.8,0),(6.65,1),(12.95,0),(15.85,1),(22.2,0),(25.2,1),(31.4,0),(36.75,1),(39.95,0),(43.5,1)):
            for k in range(min(top(c-.7),top(c+.7))):
                if k%2==par: O.append((c-1.1,c+1.1,fl(k)+.08,fl(k)+2.5,GDOOR,FR,.22));B.append((c,k))
                else: O.append((c-.55,c+.55,fl(k)+.55,fl(k)+2.45,SQUARE,FR,.16))
        for c,w,par in((.55,.4,None),(4.4,.5,1),(8.3,.5,0),(10.4,.95,None),(17.5,.5,0),(19.65,.95,None),(26.75,.5,0),(28.95,.95,None),(34.35,.95,None)):
            for k in range(min(top(c-.5),top(c+.5))):
                if par is None or k%2==par: O.append((c-w/2,c+w/2,fl(k)+.55,fl(k)+2.45,TALL,FR,.16))
        bl=[];x=0
        for (e,z,nf) in STEPS[::-1]:
            i=STEPS.index((e,z,nf));x1=min(LN,sn-(STEPS[i-1][0] if i else -9));bl.append((x,x1,fl(0),fl(nf),max(1,round((x1-x)/2.9)),nf));x=x1
        facade(s,M,NE,NW,p,O,pl,WH,hero,bl);d=(NW-NE)/LN;n=nrm(d)
        for c,k in B:
            z=fl(k);K=[NE+d*(c-1.18)+n*.0,NE+d*(c-.62)+n*1.25,NE+d*(c+.62)+n*1.25,NE+d*(c+1.18)+n*.0];q=Polygon(K)
            if hero:
                slab(M,co,q,z-.16,z+.04,(74,80,84))
                for a,e in zip(K[:3],K[1:]): face(M,co,[(*a,z),(*e,z),(*e,z+1.05),(*a,z+1.05)],(86,94,98),(*nrm((e-a)/np.linalg.norm(e-a))*-1,0));face(M,co,[(*a,z),(*e,z),(*e,z+1.05),(*a,z+1.05)],(70,76,80),(*nrm((e-a)/np.linalg.norm(e-a)),0));beam(M,'metal',(*a,z+1.07),(*e,z+1.07),.05,(60,66,70))
            else: face(M,co,[(*K[1],z-.1),(*K[2],z-.1),(*K[2],z+1.05),(*K[1],z+1.05)],(80,88,92),(*n,0))
        # west end: narrow slits that wander, and a column of recessed balconies
        O=[(8.75,10.2,fl(k)+.05,fl(k)+2.35,GDOOR,FR,.9) for k in range(8)]+[(x-.27,x+.27,fl(k)+.1,fl(k)+2.75,TALL,FR,.14) for k,X in enumerate(((4.,),(2.7,),(2.1,4.),(3.6,),(2.7,4.),(3.6,),(4.,),(3.6,))) for x in X]
        L=np.linalg.norm(SW-NW);facade(s,M,NW,SW,(1.9,26.9),O,pl,WH,hero,[(8.3,10.6,fl(0),fl(8),1,8)])
        L=np.linalg.norm(NE-SE);facade(s,M,SE,NE,(1.9,12.1),[(x0,x1,fl(k)+.5,fl(k)+2.4,TALL if x1-x0<1 else SQUARE,FR,.16) for k in range(3) for x0,x1 in((4.7,5.5),(7.2,8.4),(9.3,10.1))],pl,WH,hero,[(4,11,fl(0),fl(3),3,3)])
        # roofs and the risers between them
        s0=-9
        for i,(e,z,nf) in enumerate(STEPS):
            q=foot.intersection(Polygon([P(s0,-1),P(e,-1),P(e,D+1),P(s0,D+1)]));roof(M,q,z-.12,.27,FELT if i==0 else SED,hero)
            if i<5:
                z1=STEPS[i+1][1]-.2;face(M,pl,[(*P(e,0),z1),(*P(e,D),z1),(*P(e,D),z+.15),(*P(e,0),z+.15)],WH,(*u,0))
                if hero: bx(M,'metalroof',P(e+.9,5.),u,v,.35,.35,z1,z1+1.1,(140,146,150));cyl(M,'metalroof',P(e+2.2,7.2),.16,z1,z1+.5,(226,228,226),8)
            s0=e
        pv(M,P(9.5,5.6),u,v,21,(1.2,2.6) if not hero else (1.2,2.5,-.6),26.65,hero)
        if hero:
            for x in(-1.5,3,8,13,17.5): cyl(M,'metalroof',P(x,4.2),.2,26.6,27.3,(150,154,156),8)
        # stair and lift tower on the south side
        R=Polygon([P(1.5,1.3),P(1.5,-3.4),P(10.4,-3.4),P(10.4,1.3)]);roof(M,R,27.35,.16,FELT,hero)
        c=[P(1.5,1.3),P(1.5,-3.4),P(10.4,-3.4),P(10.4,1.3)]
        facade(s,M,c[1],c[2],(1.9,27.5),[(7.1,8.,fl(k)+(.1 if k else -.3),fl(k)+2.85,TALL,(120,124,126),.1) for k in range(7)],pl,WH,hero,[(6.9,8.2,fl(0),fl(7),1,7)]);facade(s,M,c[0],c[1],(1.9,27.5),[],pl,WH,hero);facade(s,M,c[2],c[3],(1.9,27.5),[(.6,1.7,fl(0)+.05,fl(0)+2.3,DOOR,(150,96,60),.15)] if hero else [],pl,WH,hero)
        if hero:
            for x in(3.3,5.7): bx(M,'plaster',P(x,-1.9),u,v,1.3,1.2,27.3,27.75,WH);bx(M,'glassroof',P(x,-1.9),u,v,1.05,.95,27.7,27.85,(150,176,190))
        facade(s,M,P(0,0),P(1.5,0),(1.9,26.9),[(.45,1.4,fl(k)+.05,fl(k)+2.4,GDOOR,(150,110,80),.5) for k in range(8)],pl,WH,hero)
        # open galleries
        s0=10.4;BW=(226,224,216);y=GAL if hero else .1
        W=Polygon([(0,1.9),(38.7-10.4,1.9)]+[q for i in range(4,-1,-1) for q in((min(STEPS[i][0],38.7)-10.4,STEPS[i][1]-.3),((STEPS[i-1][0] if i else 10.4)-10.4,STEPS[i][1]-.3))])
        DO=(15.0,18.9,24.,28.1,33.2,37.3);O=[];bl=[];s1=10.4
        for (e,z,nf) in STEPS[:5]:
            e=min(e,38.7);bl.append((s1-10.4,e-10.4,fl(0),fl(nf),max(1,round((e-s1)/3.6)),nf));s1=e
        nfl=lambda x:next(nf for e,z,nf in STEPS if x<e)
        if hero:
            for x in DO:
                for k in range(nfl(x)): O+=[(x-10.4+.05,x-10.4+1.,fl(k)+.05,fl(k)+2.15,DOOR,(186,108,62),.1),(x-10.4-1.1,x-10.4-.1,fl(k)+.9,fl(k)+2.15,SQUARE,(120,92,70),.1)]
        facade(s,M,P(10.4,y),P(38.7,y),W,O,pl,BW,hero,bl)
        s1=10.4
        for i,(e,z,nf) in enumerate(STEPS[:5]):
            e=min(e,38.7);m,w=P((s1+e)/2,0),e-s1;bx(M,pl,P((s1+e)/2,.15),u,v,w,.3,z-.75,z+.16,WH,True)
            if hero:
                M.flat(pl,Polygon([P(s1,.2),P(e,.2),P(e,GAL),P(s1,GAL)]),z-.3,(216,214,206),True)
                for k in range(nf):
                    if k: bx(M,'concrete',P((s1+e)/2,GAL/2),u,v,w,GAL,fl(k)-.24,fl(k),(198,195,186),True)
                    if k: bx(M,co,P((s1+e)/2,.06),u,v,w-.1,.05,fl(k)+.02,fl(k)+1.05,(212,210,200),True)
            s1=e
        for x in(12.7,16.6,21.95,25.8,31.25,35.1):
            z=STEPS[[nfl(x)==q[2] for q in STEPS].index(True)][1]
            if hero: bx(M,pl,P(x,-.02),u,v,.34,.34,1.9,z,WH)
        # closed end towards the water
        w=LS-38.7;q=rect(0,w,1.9,12.1).union(rect(0,.5,12.0,15.05));facade(s,M,P(38.7,0),SE,q,[],pl,WH,hero)
        hero and face(M,pl,[(*P(38.7,0),1.9),(*P(38.7,GAL),1.9),(*P(38.7,GAL),14.8),(*P(38.7,0),14.8)],(222,220,212),(*-u,0))
        # corten bays hanging from the galleries
        for x0,x1,z0,z1 in((12.4,16.6,17.55,21.1),(12.4,16.6,8.75,12.3),(21.6,25.9,11.7,15.25)):
            c=[P(x0,.05),P(x0,-2.5),P(x1,-2.5),P(x1,.05)];K='cladding';slab(M,K,orient(Polygon(c)),z1-.02,z1,CO);M.flat(K,orient(Polygon(c)),z0,tuple(q*.6 for q in CO),True)
            for a,e in zip(c[:3],c[1:]):
                front=a is c[1];facade(s,M,a,e,(z0,z1),[(.38,4.2-.38+(x1-x0-4.2),z0+.45,z1-.45,SQUARE,(70,46,32),.32)] if front else [],K,CO,hero)
            if not hero: face(M,'glassroof',[(*P(x0+.4,-2.53),z0+.45),(*P(x1-.4,-2.53),z0+.45),(*P(x1-.4,-2.53),z1-.45),(*P(x0+.4,-2.53),z1-.45)],(40,48,56),(*-v,0))
        # straight steel flights cascading down the front
        F=[(15.,19.,7),(20.2,24.3,6),(25.7,29.8,5),(31.,35.,4),(27.8,31.8,3),(33.,37.,2),(38.4,34.4,1)]
        for x0,x1,k in F:
            za,zb=fl(k),fl(k-1);g=1 if x1>x0 else -1
            for t in((-1.2,-.12) if hero else (-.7,)):
                h=.28 if hero else .9;face(M,co,[(*P(x0,t),za-h),(*P(x1,t),zb-h),(*P(x1,t),zb+.1+(0 if hero else .5)),(*P(x0,t),za+.1+(0 if hero else .5))],STEEL,(*-v,0));face(M,co,[(*P(x0,t),za-h),(*P(x1,t),zb-h),(*P(x1,t),zb+.1),(*P(x0,t),za+.1)],STEEL,(*v,0))
                if hero:
                    beam(M,'metal',(*P(x0,t),za+1.05),(*P(x1,t),zb+1.05),.06,STEEL);beam(M,'metal',(*P(x0,t),za+.55),(*P(x1,t),zb+.55),.03,STEEL)
                    for j in range(0,9,2): r=j/8;q=P(x0+(x1-x0)*r,t);z=za+(zb-za)*r;beam(M,'metal',(*q,z),(*q,z+1.05),.045,STEEL)
            if hero:
                for j in range(15): r=(j+.5)/15;q=P(x0+(x1-x0)*r,-.66);bx(M,'metal',q,u,v,abs(x1-x0)/15+.03,1.06,za+(zb-za)*(j+1)/16-.04,za+(zb-za)*(j+1)/16,(168,174,178),True)
                for x,z in((x0-g*.65,za),(x1+g*.6,zb)):
                    if z>fl(0)+.5: bx(M,'metal',P(x,-.6),u,v,1.3,1.2,z-.14,z,(170,174,176),True);beam(M,'metal',(*P(x-.65,-1.2),z+1.05),(*P(x+.65,-1.2),z+1.05),.06,STEEL);[beam(M,'metal',(*P(x+o,-1.2),z),(*P(x+o,-1.2),z+1.05),.045,STEEL) for o in(-.6,0,.6)]
    return f
# ---------- tower at the quay ----------
def tower(s,b,M,hero):
    """eight storeys, square windows that shift a little from floor to floor, a deep slot north and south with corten bays"""
    SW,SE,NE,NW=V(460.65,1185.84),V(478.09,1195.46),V(470.15,1209.86),V(452.98,1199.77);z1=26.75;u=(SE-SW)/np.linalg.norm(SE-SW);v=V(-u[1],u[0]);L=np.linalg.norm(SE-SW);W=(NW-SW)@v
    def win(mir):
        O=[]
        for k in range(8):
            for i,(c,w) in enumerate(((1.9,.75),(4.2,1.1),(7.15,1.1),(9.1,.75),(12.,1.1),(14.25,.75))):
                c+=(.16 if (k+i//2)%2 else -.1);O.append((c-w/2,c+w/2,fl(k)+.5,fl(k)+2.5,TALL if w<1 else SQUARE,FR,.16))
        return O
    facade(s,M,SE,NE,(1.9,z1),win(0),'plaster',WH,hero,[(.8,15.4,fl(0),fl(8),6,8)]);facade(s,M,NW,SW,(1.9,z1),win(1),'plaster',WH,hero,[(.8,15.,fl(0),fl(8),6,8)])
    a0,a1,dp=7.5,12.85,3.
    for A,B,bays in((SW,SE,((6,4.6),(3,4.6))),(NE,NW,((5,4.2),))):
        d=(B-A)/np.linalg.norm(B-A);n=nrm(d);l=np.linalg.norm(B-A);P=lambda x,o:A+d*x+n*o;e0,e1=(a0,a1) if A is SW else (l-a1,l-a0)
        st=lambda x:[(x-.25,x+.25,fl(k)+(.05 if k else -.3),fl(k)+2.9,TALL,(150,92,60),.08) for k in range(8)]
        facade(s,M,A,P(e0,0),(1.9,z1),st(1.9 if A is SW else 2.),'plaster',WH,hero);facade(s,M,P(e1,0),B,(1.9,z1),st(l-e1-2.),'plaster',WH,hero)
        facade(s,M,P(e0,-dp),P(e1,-dp),(1.9,z1-1.),[(.5,e1-e0-.5,fl(k)+.1,fl(k)+2.5,SQUARE,FR,.12) for k in range(8)],'cladding',(112,118,122),hero,[(.1,e1-e0-.1,fl(0),fl(7)+2,2,8)])
        face(M,'plaster',[(*P(e0,0),1.9),(*P(e0,-dp),1.9),(*P(e0,-dp),z1),(*P(e0,0),z1)],(226,226,220),(*d,0));face(M,'plaster',[(*P(e1,0),1.9),(*P(e1,-dp),1.9),(*P(e1,-dp),z1),(*P(e1,0),z1)],(226,226,220),(*-d,0))
        for k,w in bays:
            z=fl(k)-.1;x0=(e0+e1)/2-w/2;c=[P(x0,-dp),P(x0,1.6),P(x0+w,1.6),P(x0+w,-dp)];q=orient(Polygon(c));M.flat('cladding',q,z+3.3,(96,98,100));M.flat('cladding',q,z,tuple(i*.6 for i in CO),True)
            for a,e in zip(c[:3],c[1:]): facade(s,M,a,e,(z,z+3.3),[(.3,w-.3,z+.4,z+2.9,SQUARE,(70,46,32),.5)] if a is c[1] else [],'cladding',CO,hero)
            hero or face(M,'glassroof',[(*P(x0+.3,1.63),z+.4),(*P(x0+w-.3,1.63),z+.4),(*P(x0+w-.3,1.63),z+2.9),(*P(x0+.3,1.63),z+2.9)],(40,48,56),(*n,0))
    dS,dN=(SE-SW)/L,(NW-NE)/np.linalg.norm(NW-NE);nl=np.linalg.norm(NW-NE);nS,nN=nrm(dS),nrm(dN)
    p=Polygon([SW,SW+dS*a0,SW+dS*a0-nS*dp,SW+dS*a1-nS*dp,SW+dS*a1,SE,NE,NE+dN*(nl-a1),NE+dN*(nl-a1)-nN*dp,NE+dN*(nl-a0)-nN*dp,NE+dN*(nl-a0),NW]);roof(M,p,z1-.2,.2,FELT,hero)
    for c in(SW+u*3.9+v*7.5,SW+u*16.3+v*9):
        for j in range(4): q=c+v*(j*2.-3);face(M,'glassroof',[(*(q-u*2.6-v*.5),z1),(*(q+u*2.6-v*.5),z1),(*(q+u*2.6+v*.5),z1+.3),(*(q-u*2.6+v*.5),z1+.3)],(34,42,58),(0,0,1))
    hero and [bx(M,'metalroof',SW+u*x+v*y,u,v,1.2,1.2,z1-.2,z1+.6,(190,194,194)) for x,y in((8,11.5),(11.5,6.))]
# ---------- tall block with white ends, dark middle and a roof that dips ----------
def darkblock(s,b,M,hero):
    """ten storeys. East and west walls of pale concrete with long window strips and a dark steel part, deep balconies framed in white at both ends"""
    SW,SE,NE,NW=V(423.21,1132.99),V(435.21,1137.46),V(419.95,1178.35),V(407.96,1173.88);g=lambda k:8.1+3.01*(k-1)-.9 if k else 3.4;Lg=np.linalg.norm(NE-SE)
    tp=lambda f:35.7-1.05*min(f/.45,(1-f)/.55);col=(228,229,226);grey=(84,92,104);z0=1.9
    def long(A,B,strips,dark,loggia,white):
        L=np.linalg.norm(B-A);ff=(lambda x:1-x/L) if A is NW else (lambda x:x/L);top=[(x,tp(ff(x))) for x in(L,L*.55 if A is not NW else L*(.45 if ff(0)==0 else .55),0)];top=[(L,tp(ff(L))),(L*(.45 if ff(0)==0 else .55),34.65),(0,tp(ff(0)))]
        p=Polygon([(0,z0),(L,z0)]+top);O=[];x0,x1=dark
        for k in range(1,10):
            for a,e in strips: O.append((a,e,g(k)+.9,g(k)+1.95,SQUARE,FR,.16))
        for a,e in loggia: O+=[(a,e,g(k)+.05,g(k)+2.7,GDOOR,FR,.8) for k in range(3,10)]
        for x in np.arange(5,x0-1,3.4): O.append((x,x+.75,g(0)+.8,g(0)+2.9,TALL,FR,.16))
        for a,e in white: O+=[(a,e,g(k)+.9,g(k)+1.95,SQUARE,FR,.16) for k in range(1,4)]
        facade(s,M,A,B,p,O,'concrete',col,hero,[(strips[0][0]-1,strips[-1][1]+.5,g(1),g(9)+3,3,9),*[(a,e,g(3),g(9)+3,1,7) for a,e in loggia]])
        # dark steel bay that stands out one metre, half windows and half balconies
        d=(B-A)/L;n=nrm(d);P=lambda x,o:A+d*x+n*o;xm=x0+(x1-x0)*(.52 if A is SE else .5);zt=g(9)+.3;wl,wr=((x0,xm),(xm,x1)) if A is SE else ((xm,x1),(x0,xm))
        a,e=wl;facade(s,M,P(a,1.),P(e,1.),(g(1)-.3,zt),[(a_-a,a_-a+1.5,g(k)+.4,g(k)+2.5,SQUARE,(190,194,196),.12) for k in range(1,9) for a_ in(a+(e-a)*.15,a+(e-a)*.62)],'cladding',grey,hero,[(0,e-a,g(1),g(9),2,8)])
        a,e=wr;facade(s,M,P(a,.05),P(e,.05),(g(1)-.3,zt),[(.3,e-a-1.9,g(k)+.05,g(k)+2.5,GDOOR,FR,.1) for k in range(1,9)],'cladding',(64,68,76),hero,[(0,e-a,g(1),g(9),2,8)])
        for k in range(1,9):
            bx(M,'concrete',P((a+e)/2,.55),d,n,e-a,1.,g(k)-.2,g(k),(176,180,182),True)
            if hero: x=e-.95 if A is SE else a+.95;face(M,'railglass',[(*P(a,1.04),g(k)),(*P(e,1.04),g(k)),(*P(e,1.04),g(k)+1.05),(*P(a,1.04),g(k)+1.05)],(150,166,176),(*n,0));beam(M,'metal',(*P(a,1.04),g(k)+1.07),(*P(e,1.04),g(k)+1.07),.05,DK);bx(M,'wood',P(e-1. if A is NW else a+.9,.1),d,n,1.6,.1,g(k),g(k)+2.6,(132,70,52))
        slab(M,'cladding',Polygon([P(x0,0),P(x0,1.05),P(x1,1.05),P(x1,0)]),zt,zt+.3,(150,152,152))
        for x in(x0,x1): face(M,'cladding',[(*P(x,0),g(1)-.3),(*P(x,1.),g(1)-.3),(*P(x,1.),zt),(*P(x,0),zt)],grey,(*(d*(1 if x==x1 else -1)),0))
        face(M,'cladding',[(*P(wl[0],0),g(1)-.3),(*P(wl[1],0),g(1)-.3),(*P(wl[1],1),g(1)-.3),(*P(wl[0],1),g(1)-.3)],(60,64,70),(0,0,-1))
    long(SE,NE,((8.9,13.3),(15.1,19.9),(21.8,23.)),(23.2,38.5),((1.1,2.9),(3.7,6.9)),())
    long(NW,SW,((11.,16.),(16.6,19.4)),(22.,37.6),((2.,4.9),),((38.,40.),))
    for A,B,g_ in((SW,SE,1),(NE,NW,1)): # open ends
        L=np.linalg.norm(B-A);d=(B-A)/L;n=nrm(d);P=lambda x,o:A+d*x+n*o;q=.62
        facade(s,M,P(0,-1.9),P(L,-1.9),(z0,33.5),[(x0,x1,g(k)+.05,g(k)+2.55,GDOOR,FR,.1) for k in range(1,10) for x0,x1 in((.6,4.2),(6.9,11.6))]+[(4.9,5.7,g(k)+.3,g(k)+2.4,TALL,FR,.1) for k in range(1,10)],'cladding',(214,216,214) if A is SW else (74,80,88),hero,[(0,L,g(1),g(9)+2.6,4,9)])
        for x in(.28,L-.28): bx(M,'concrete',P(x,-1.),d,n,.56,2.02,z0,35.7,col)
        bx(M,'concrete',P(L/2,-1.),d,n,L,2.02,35.2,35.75,col,True)
        for k in range(1,11):
            z=g(k);bx(M,'concrete',P(L/2,-.95),d,n,L-1.,1.9,z-.25,z,(206,208,206),True)
            if k<10:
                for a,e in((.56,4.5),(5.9,L-.56)): face(M,'railglass',[(*P(a,-.05),z),(*P(e,-.05),z),(*P(e,-.05),z+1.05),(*P(a,-.05),z+1.05)],(160,176,184),(*n,0)) if hero else face(M,'cladding',[(*P(a,-.05),z),(*P(e,-.05),z),(*P(e,-.05),z+1.),(*P(a,-.05),z+1.)],(128,140,148),(*n,0));hero and beam(M,'metal',(*P(a,-.05),z+1.07),(*P(e,-.05),z+1.07),.05,DK)
                hero and bx(M,'concrete',P(5.2,-.9),d,n,1.3,1.7,z,z+2.76,(214,216,214))
    u=(SE-SW)/np.linalg.norm(SE-SW);w=(NW-SW)/np.linalg.norm(NW-SW);R=lambda f,o:SW+(NW-SW)*f+u*o;WD=np.linalg.norm(SE-SW)
    for f0,f1 in((.045,.45),(.45,.955)):
        z=lambda f:tp(f)-.35;M.quad('felt',(*R(f0,0),z(f0)),(*R(f0,WD),z(f0)),(*R(f1,WD),z(f1)),(*R(f1,0),z(f1)),FELT)
    for o in(.01,WD-.01):
        for f0,f1 in((0,.45),(.45,1)): face(M,'concrete',[(*R(f0,o),tp(f0)-.5),(*R(f1,o),tp(f1)-.5),(*R(f1,o),tp(f1)),(*R(f0,o),tp(f0))],(190,190,186),(*(u if o<1 else -u),0))
    hero and [bx(M,'metalroof',R(f,o),u,w,1.5,1.9,34.2,35.3,(80,84,88)) for f,o in((.3,6),(.5,7.5),(.75,5))]
# ---------- white block with box balconies ----------
def whiteblock(s,b,M,hero):
    """nine storeys with white balcony boxes set off from floor to floor; top floor partly open behind a frame"""
    SW,SE,NE,NW=V(387.38,1121.8),V(399.82,1125.54),V(387.1,1167.61),V(374.66,1163.87);g=lambda k:4.25+2.99*k;zt=31.75;WO=(150,122,92)
    def side(A,B,even,odd,bw,vis):
        L=np.linalg.norm(B-A);d=(B-A)/L;n=nrm(d);O=[];B_=[]
        for k in range(9):
            C=even if k%2==0 else odd
            if k==8: O+=[(x,x+4.2,g(8)+.3,g(8)+2.7,SQUARE,FR,.5) for x in np.arange(.6,L-4,5.3)];continue
            for x in C:
                O.append((x-bw*.42,x+bw*.42,g(k)+.05,g(k)+2.45,GDOOR,FR,.18));k and B_.append((x,k))
            E=[0]+[x+bw*.42 for x in C],[x-bw*.42 for x in C]+[L]
            for a,e in zip(*E):
                if e-a>3.2: m=(a+e)/2;O.append((m-1.7,m-.1,g(k)+.85,g(k)+2.3,SQUARE,FR,.16));O.append((m+.15,m+1.6,g(k)+.85,g(k)+2.3,SQUARE,(112,92,72),.16))
                elif e-a>1.6: m=(a+e)/2;O.append((m-.6,m+.6,g(k)+.85,g(k)+2.3,SQUARE,FR,.16))
        facade(s,M,A,B,(2.4,zt),O,'plaster',WH,hero,[(0,L,g(0),g(9),max(2,round(L/3.1)),9)])
        for x,k in B_: box_balcony(M,A,d,n,x,g(k)+.02,bw,1.5,'box' ,WH,hero)
    side(SE,NE,(6.9,17.,27.,36.9),(4.9,15.,24.7,34.8),3.4,1);side(NW,SW,(8.4,18.2,28.,37.8),(6.4,16.4,26.2,36.),4.9,1);side(SW,SE,(7.,),(2.6,),6.6,1);side(NE,NW,(5.5,),(5.5,),7.4,1)
    p=Polygon([SW,SE,NE,NW]);roof(M,p,zt-.2,.2,FELT,hero);hero and [bx(M,'metalroof',SW+(NW-SW)*f+(SE-SW)*.5,(1,0),(0,1),1.6,1.6,zt-.2,zt+.7,(96,100,104)) for f in(.25,.5,.72)]
# ---------- office on the west quay ----------
def office(s,b,M,hero):
    """four storeys, two wings with pale panels in bands, dark ends with upright timber slats, a rusty glazed link (two wings from the slanted photos)"""
    p=b.p;z1=17.1;u=V(.875,.484);u/=np.linalg.norm(u);v=V(-u[1],u[0]);G=2.3;fh=3.55;CR=(226,218,198);DG=(74,80,86);SL=(196,188,172)
    for a,d,n,L in edges(orient(p.simplify(.25))):
        e=a+d*L;lng=abs(d@u)>.7;link=L<12 and max(abs((a-e)@v),0)>0 and p.buffer(-3.2).distance(Point((a+e)/2))>3.6
        if lng and L>9: # bands
            O=[]
            for k in range(4):
                N=max(2,round((L-1.2)/2.1))
                for i in range(N): O.append((.6+(L-1.2)*i/N+.04,.6+(L-1.2)*(i+1)/N-.04,G+.25+fh*k+(0.1 if k==0 else .95),G+.25+fh*k+2.45,SQUARE,(52,58,62),.14))
            facade(s,M,a,e,(1.6,z1),O,'cladding',CR,hero,[(.3,L-.3,G+.4,G+.4+fh*4,round(L/2.2),4)])
        elif L>9: # dark ends with slats
            q=[(.5,L*.28)];O=[(x0,x1,G+.3+fh*k,G+2.9+fh*k,SQUARE,(52,58,62),.14) for k in range(4) for x0,x1 in((L*.4,L*.4+1.2),(L*.4+1.25,L*.4+2.4))];facade(s,M,a,e,(1.6,z1),O,'cladding',DG,hero)
            x0,x1=L*.64,L-.25;pane(M,'cladding',a,d,n,rect(x0,x1,G+3.2,z1-.1),SL,.06)
            if hero:
                for x in np.arange(x0,x1,.42): bx(M,'wood',a+d*(x+.1)+n*.1,d,n,.12,.1,G+3.2,z1-.1,(214,206,190))
        elif L>3.5: facade(s,M,a,e,(1.6,z1-1.2),[(.4+(L-.8)*i/3+.05,.4+(L-.8)*(i+1)/3-.05,G+.2+fh*k,G+3.2+fh*k,SQUARE,(60,40,32),.1) for k in range(4) for i in range(3)],'cladding',(138,64,44),hero)
        else: facade(s,M,a,e,(1.6,z1),[],'cladding',DG,hero)
    roof(M,p,z1-.15,.2,FELT,hero,DG);c=V(*p.centroid.coords[0])
    bx(M,'cladding',c,u,v,5.6,6.2,z1-.2,20.4,(74,82,92));M.flat('felt',orient(Polygon([c+u*x*2.8+v*y*3.1 for x,y in((-1,-1),(1,-1),(1,1),(-1,1))])),20.42,FELT)
    q=c-u*3.+v*8.6
    if p.contains(Point(q)):
        bx(M,'cladding',q,u,v,4.,5.,z1-.2,z1+1.9,(70,78,88))
        for i in range(9 if hero else 0): bx(M,'metal',q+v*(i-4)*.55,u,v,4.,.12,z1+1.9,z1+2.1,(206,208,208))
# ---------- old customs house ----------
def toll(s,b,M,hero):
    """Havnetoldkammeret: cream render, two floors with arched windows, low wings, slate hip roofs, railed platform and flagpole on top"""
    O=V(570.02,1064.51);u=V(.875,.484);u/=np.linalg.norm(u);v=V(-u[1],u[0]);P=lambda s_,t:O+u*s_+v*t;CR=(238,222,190);SL=(84,90,98);TR=(246,238,218);DG=(44,50,50)
    def house(s0,s1,t0,t1,ze,zr,fl_,cut=None,cols=(3,4),skip=()):
        C=[P(s0,t0),P(s1,t0),P(s1,t1),P(s0,t1)];ht=(ze-2.5)/fl_
        for i in range(4):
            a,e=C[i],C[(i+1)%4];L=np.linalg.norm(e-a);d=(e-a)/L;n=nrm(d);nb=cols[i%2];OP=[];AR=[]
            if i in skip: nb=0
            for k in range(fl_):
                for j in range(nb):
                    x=L*(j+.5)/nb if nb<4 else .9+(L-1.8)*(j+.5)/nb;dr=k==0 and fl_==2 and i==2 and j==1;w=1.3 if dr else 1.05;z=2.6+ht*k+(0 if dr else .9);h=2.3 if dr else 1.35 if k==0 else 1.25;OP.append((x-w/2,x+w/2,z,z+h,DOOR if dr else SQUARE,DG,.16));AR.append((x,w,z+h))
            facade(s,M,a,e,(2.,ze),OP,'plaster',CR,hero,[(.3,L-.3,2.6,ze-.2,nb,fl_)] if nb else [])
            if hero:
                for x,w,z in AR:
                    t=np.linspace(0,math.pi,9);pane(M,'plaster',a,d,n,Polygon([(x-w/2-.12,z)]+[(x-math.cos(q)*(w/2+.12),z+math.sin(q)*(w/2+.1)) for q in t]+[(x+w/2+.12,z)]),TR,.02);pane(M,'glassroof',a,d,n,Polygon([(x-math.cos(q)*w/2,z+math.sin(q)*w/2) for q in t]),(52,62,66),.035);bx(M,'plaster',a+d*x+n*.06,d,n,.07,.05,z,z+w/2-.03,DG)
                for z,h in((2.,.55),)+(((2.5+ht+.0,.22),) if fl_==2 else ()): bx(M,'plaster',a+d*L/2+n*.03,d,n,L+.06,.1,z,z+h,TR)
                bx(M,'plaster',a+d*L/2+n*.14,d,n,L+.5,.34,ze-.3,ze,TR,True)
        e=.42;E=[P(s0-e,t0-e),P(s1+e,t0-e),P(s1+e,t1+e),P(s0-e,t1+e)];w=(s1-s0)/2+e;l=(t1-t0)/2+e;sm,tm=(s0+s1)/2,(t0+t1)/2
        if cut: # truncated hip
            k=cut;I=[P(s0-e+k,t0-e+k),P(s1+e-k,t0-e+k),P(s1+e-k,t1+e-k),P(s0-e+k,t1+e-k)]
            for i in range(4): j=(i+1)%4;face(M,'slate',[(*E[i],ze),(*E[j],ze),(*I[j],zr),(*I[i],zr)],SL,(*nrm((E[j]-E[i])/np.linalg.norm(E[j]-E[i])),1.))
            face(M,'felt',[(*q,zr) for q in I],(110,116,120),(0,0,1));return
        k=min(w,l);R=[P(sm-(w-k),tm-(l-k)),P(sm+(w-k),tm+(l-k))]
        if w>l: R0,R1=P(sm-(w-k),tm),P(sm+(w-k),tm);F=[(E[0],E[1],R1,R0),(E[1],E[2],R1),(E[2],E[3],R0,R1),(E[3],E[0],R0)]
        else: R0,R1=P(sm,tm-(l-k)),P(sm,tm+(l-k));F=[(E[0],E[1],R0),(E[1],E[2],R1,R0),(E[2],E[3],R1),(E[3],E[0],R0,R1)]
        for f in F: face(M,'slate',[(*q,ze if any(q is z for z in E) else zr) for q in f],SL,(*(np.mean(f[:2],0)-P(sm,tm))*.1,1.))
        face(M,'plaster',[(*q,ze-.02) for q in E],TR,(0,0,-1))
    house(7.9,18.3,-19.4,1.9,9.9,12.5,2,cut=4.1,cols=(3,6));house(0,8.6,-12.2,-.1,6.35,9.1,1,cols=(3,3),skip=(1,));house(17.6,26,-12.2,-.1,6.35,9.1,1,cols=(3,3),skip=(3,))
    if hero:
        q=P(13.1,-8.7);beam(M,'metal',(*q,12.5),(*q,20.3),.11,(240,240,238))
        c=[P(12.,-16),P(14.2,-16),P(14.2,-3),P(12.,-3)]
        for a,e in zip(c,c[1:]+c[:1]):
            for z in(12.95,13.4): beam(M,'metal',(*a,z),(*e,z),.04,DK)
            for f in np.linspace(0,1,6)[:-1]: r=a+(e-a)*f;beam(M,'metal',(*r,12.5),(*r,13.4),.04,DK)
    for x,t in((11.1,-5.9),(11.1,-15.2)): bx(M,'plaster',P(x,t),u,v,.75,.75,11.,13.8,(226,220,206));bx(M,'plaster',P(x,t),u,v,.9,.9,13.6,13.8,TR)
# ---------- corten parking hall ----------
def hall(s,b,M,hero):
    """supermarket below, cars on the roof; all round a screen of corten plates with a rounded ramp at the far end. Lower part glass and concrete"""
    p=orient(b.p.simplify(.12));G=3.1;zd=13.8;zb=6.6;zt=14.9
    for a,d,n,L in edges(p):
        e=a+d*L;notch=L<7.5 and p.buffer(-1).distance(Point((a+e)/2))>1.2 and False
        west=n@V(-.85,-.53)>.8;O=[]
        if L>14:
            k=int(L/4.2)
            for i in range(k):
                x=L*(i+.5)/k
                if west and i>k*.45 or not west and i%4<2: O.append((x-1.9,x+1.9,G+.15,G+3.,SQUARE,(54,58,60),.2))
        facade(s,M,a+(-n)*.5,e+(-n)*.5,(G-1.4,zb+.2),O,'concrete',(196,192,184),hero);face(M,'cladding',[(*a,zb),(*e,zb),(*(e-n*.6),zb),(*(a-n*.6),zb)],(96,60,42),(0,0,-1))
        pane(M,'cladding',a,d,n,rect(0,L,zb,zt),CORT);face(M,'cladding',[(*(a-n*.12),zd-.1),(*(e-n*.12),zd-.1),(*(e-n*.12),zt),(*(a-n*.12),zt)],(126,78,54),(*-n,0));face(M,'cladding',[(*a,zt),(*e,zt),(*(e-n*.12),zt),(*(a-n*.12),zt)],CORT,(0,0,1))
        if hero and L>1:
            k=max(1,round(L/1.25))
            for i in range(k+1): bx(M,'cladding',a+d*L*i/k+n*.05,d,n,.07,.12,zb,zt,(112,70,50) if i%2 else (140,92,66))
            for z in(9.3,12.1): bx(M,'cladding',a+d*L/2+n*.03,d,n,L,.05,z,z+.06,(104,66,48))
    M.flat('concrete',p,zd,(206,206,200));A,B=V(606.06,1183.59),V(667.35,1222.04);d=(B-A)/np.linalg.norm(B-A);n=V(-d[1],d[0]);P=lambda x,y:A+d*x+n*y
    if hero:
        for y in(.9,13.,20.5,34.):
            for i in range(21):
                x=6+i*2.5
                if 26<x<33: continue
                face(M,'paint',[(*P(x,y),zd+.015),(*P(x+.1,y),zd+.015),(*P(x+.1,y+5),zd+.015),(*P(x,y+5),zd+.015)],(240,240,236),(0,0,1))
        for x in(12,24,38,50): q=P(x,19);beam(M,'metal',(*q,zd),(*q,zd+4),.12,(120,126,130));bx(M,'metal',q,d,n,.5,1.6,zd+3.95,zd+4.05,(190,194,196))
    c=P(29.5,19.5);face(M,'glassroof',[(*(c-d*3-n*12.5),16.35),(*(c+d*3-n*12.5),16.35),(*(c+d*3+n*12.5),16.35),(*(c-d*3+n*12.5),16.35)],(36,44,60),(0,0,1));face(M,'metal',[(*(c-d*3-n*12.5),16.25),(*(c+d*3-n*12.5),16.25),(*(c+d*3+n*12.5),16.25),(*(c-d*3+n*12.5),16.25)],(110,114,118),(0,0,-1))
    for y in(-12.5,12.5): bx(M,'concrete',c+n*(y*1.2),d,n,4.5,3.6,zd,16.5,(150,154,154))
    if hero:
        for y in(-12,-6,0,6,12): [beam(M,'metal',(*(c+d*x+n*y),zd),(*(c+d*x+n*y),16.25),.14,(120,126,130)) for x in(-2.7,2.7)]
# ---------- homes round the square ----------
def sqflats(s,b,M,hero):
    """row of houses in beige and dark brick, each with its own height, glass balconies to the square and roof terraces"""
    A,B,C,D=V(609.39,1176.52),V(640.89,1125.29),V(651.25,1131.66),V(619.75,1182.89);BE=(206,192,164);BR=(122,110,100)
    L=np.linalg.norm(B-A);d=(B-A)/L;n=nrm(d);W=12.2;P=lambda x,y:A+d*x-n*y;X=(0,13.2,22.3,34.5,41.,49.8,L);K=((BR,19.8,5),(BE,22.7,6),(BE,25.7,7),(BR,19.8,5),(BE,22.8,6),(BE,19.9,5));K=K[:6]
    for i,(c,z1,nf) in enumerate(K):
        x0,x1=X[i],X[i+1];w=x1-x0;g=lambda k:3.3+.25+(z1-3.9)/nf*k;h=(z1-3.9)/nf
        def wins(w,bal):
            m=max(2,round(w/3.));O=[]
            for k in range(nf):
                for j in range(m):
                    x=w*(j+.5)/m;t=bal and j%2==0 and k;O.append((x-1.1,x+1.1,g(k)+.05,g(k)+2.35,GDOOR,FR,.2) if t or k==0 else (x-.8,x+.8,g(k)+.7,g(k)+2.3,SQUARE,FR,.16))
            return O
        bl=lambda w:[(0,w,g(0),g(nf),max(2,round(w/3.)),nf)]
        facade(s,M,P(x0,0),P(x1,0),(2.3,z1+.5),wins(w,1),'brick',c,hero,bl(w));facade(s,M,P(x1,W),P(x0,W),(2.3,z1+.5),wins(w,0),'brick',c,hero,bl(w))
        m=max(2,round(w/3.))
        for k in range(1,nf):
            for j in range(0,m,2): box_balcony(M,A+d*x0,d,n,w*(j+.5)/m,g(k),2.6,1.35,'glass',(70,74,78),hero)
        zl=K[i-1][1] if i else 2.3;zr=K[i+1][1] if i<5 else 2.3
        zl<z1 and facade(s,M,P(x0,W),P(x0,0),(zl,z1+.5),[] if i else [(y,y+1.3,g(k)+.7,g(k)+2.3,SQUARE,FR,.16) for k in range(nf) for y in(2.6,5.6,8.6)],'brick',c,hero);zr<z1 and facade(s,M,P(x1,0),P(x1,W),(zr,z1+.5),[] if i<5 else [(y,y+1.3,g(k)+.7,g(k)+2.3,SQUARE,FR,.16) for k in range(nf) for y in(2.6,5.6,8.6)],'brick',c,hero)
        q=orient(Polygon([P(x0,0),P(x1,0),P(x1,W),P(x0,W)]));flat(M,q,z1,.5,hero=hero,col=(92,92,94) if i%2 else (110,84,70));bx(M,'brick',P((x0+x1)/2+w*.12,6.8),d,n,w*.5,5.,z1,z1+2.4,c);M.flat('felt',orient(Polygon([P((x0+x1)/2+w*.12+w*.25*a,6.8+2.5*e) for a,e in((-1,-1),(1,-1),(1,1),(-1,1))])),z1+2.42,FELT)
def neflats(s,b,M,hero):
    """white homes on the north side of the square: one tall house and lower wings along the water, brown panels and balconies"""
    import lm_harbour_b as H
    for q,z1,nf in((Polygon([(550.26,1201.),(556.02,1192.32),(576.79,1202.61),(569.6,1217.7),(565.02,1215.26),(561.6,1221.3),(548.9,1215.9),(556.19,1210.14),(547.6,1205.2)]),22.2,7),(Polygon([(561.57,1221.26),(543.24,1253.78),(515.59,1237.91),(520.21,1229.87),(524.38,1226.98),(538.48,1237.02),(549.,1216.)]),14.9,4)):
        q=orient(q.buffer(0));g=lambda k:3.2+(z1-3.3)/nf*k
        for a,d,n,L in edges(q):
            m=max(1,round(L/3.1));O=[]
            sun=n[1]<-.3 or n[0]<-.6
            for k in range(nf):
                for j in range(m):
                    x=L*(j+.5)/m
                    if L<1.8: continue
                    O.append((x-1.05,x+1.05,g(k)+.05,g(k)+2.35,GDOOR,(112,84,62),.18) if sun and j%2==0 else (x-.7,x+.7,g(k)+.75,g(k)+2.3,SQUARE,FR,.16))
            facade(s,M,a,a+d*L,(1.9,z1+.35),O,'plaster',WH,hero,[(0,L,g(0),g(nf),m,nf)] if L>1.8 else [])
            if sun and L>4:
                for k in range(1,nf):
                    for j in range(0,m,2): box_balcony(M,a,d,n,L*(j+.5)/m,g(k),2.7,1.4,'glass',(206,206,202),hero)
        flat(M,q,z1,.35,hero=hero,kit=2,edge=(226,226,222))
    c=V(562.5,1207);bx(M,'plaster',c,(.866,.5),(-.5,.866),4.,3.4,22.,25.4,WH);bx(M,'metal',c+V(.9,.5)*4.5,(.866,.5),(-.5,.866),4.,2.6,22.2,23.8,(160,166,168))
# ---------- low decks between the blocks ----------
def deckhouse(s,b,M,hero):
    """bicycle and store rooms round a sunken yard, timber terrace and planting on the roof"""
    p=orient(b.p);zt=3.7
    for a,d,n,L in edges(p): facade(s,M,a,a+d*L,(.4,zt+.1),[(x,x+1.7,1.25,3.2,SQUARE,(90,96,98),.14) for x in np.arange(.6,L-1.8,2.4)],'concrete',(170,168,160),hero)
    M.flat('wood',p,zt,(176,122,84));roof(M,p,zt+.02,.16,(150,108,78),hero,(186,184,176),'wood')
    if hero:
        for a,d,n,L in edges(p):
            k=max(1,round(L/1.6))
            for i in range(k): q=a+d*L*(i+.5)/k-n*.2;beam(M,'metal',(*q,zt),(*q,zt+1.1),.04,STEEL)
            beam(M,'metal',(*(a-n*.2),zt+1.1),(*(a+d*L-n*.2),zt+1.1),.05,STEEL)
# ---------- painted silo ----------
def silo(s,b,M,hero):
    """the FAF silo with a painting: own plain pattern of a winding line with ribs, rings and waves, grey on pale concrete"""
    lm_harbour_b.silo_faf(s,b,M,hero);p=b.p;G=G0(p);c,u,v,L,W=frame_of(p);g1,g2,g3=(62,66,72),(112,116,120),(232,231,226)
    N=sorted([(u,L,W),(-u,L,W),(v,W,L),(-v,W,L)],key=lambda q:q[0]@V(.45,-.9))[::-1]
    for i,(n,half,w) in enumerate(N):
        if i==1 or n@V(.87,.5)>.8: continue
        d=V(-n[1],n[0]);a=c+n*(half/2+.12);z0,z1=(G+5,G+30.5) if i==0 else (G+9,G+28);H=z1-z0;wd=w*(.34 if i==0 else .24)
        sp=lambda f:.16*w*math.sin(f*5.2+i*1.7)                                     # a backbone that winds upwards
        band=lambda f0,f1,o0,o1,k=14:Polygon([(sp(f)+o0,z0+H*f) for f in np.linspace(f0,f1,k)]+[(sp(f)+o1,z0+H*f) for f in np.linspace(f1,f0,k)]).buffer(0)
        pane(M,'concrete',a,d,n,band(0,1,-.2,.2),g1,.03)
        for j in range(11 if hero else 6): # bent ribs, long in the middle
            f=.08+.84*j/(10 if hero else 5);l=wd*math.sin(math.pi*(.12+.8*f));x=sp(f);z=z0+H*f
            for sg in(-1,1): q=[(x+sg*l*e,z-1.25*e*e*(1 if sg>0 else .6)) for e in(0,.35,.7,1)];pane(M,'concrete',a,d,n,LineString(q).buffer(.17-.005*j,cap_style='round',quad_segs=2).simplify(.03),g1 if j%2 else g2,.0)
        for f,r_ in((.0,1.),(1.,.6)): # rings at both ends
            pane(M,'concrete',a,d,n,Point(sp(f),z0+H*f).buffer(r_,quad_segs=5).difference(Point(sp(f),z0+H*f).buffer(r_*.55,quad_segs=5)),g1,.05)
        for j in range(3): # waves at the foot
            z=z0-1.9-.75*j;q=[(x,z+.22*math.sin(x*1.9+j*1.3)) for x in np.linspace(-w*.4,w*.4,15 if hero else 7)];pane(M,'concrete',a,d,n,LineString(q).buffer(.1,quad_segs=1),(g2,g1,g3)[j],.0)
CUSTOM={T1:terrace((470.35,1128.68),(516.53,1129.03),(510.39,1139.4),(464.41,1138.63)),T2:terrace((450.71,1162.73),(496.69,1163.46),(490.81,1173.71),(444.72,1173.12)),TOWER:tower,DARKB:darkblock,WHITEB:whiteblock,OFFICE:office,TOLL:toll,HALL:hall,FLATS:sqflats,NEFL:neflats,FAFS:silo,**{i:deckhouse for i in DECKS}}
# ---------- lawn in steps ----------
LU=V(.871,.491);LU/=np.linalg.norm(LU);LV=V(-LU[1],LU[0])
RIS=[((560.5,1081.2),(584.5,1094.7)),((558.,1085.6),(581.2,1098.8)),((555.8,1090.3),(579.1,1103.5)),((553.2,1094.9),(575.9,1107.9)),((550.4,1099.6),(573.9,1113.)),((547.2,1104.1),(571.,1117.8)),((542.5,1105.7),(569.9,1121.))]
LZ=(2.47,2.3,2.0,1.6,1.2,.78,.42)        # level of each step, metres DVR90
LAWN=Polygon([(562.4,1077.),(587.2,1090.8),(571.,1120.8),(569.9,1121.2),(542.3,1105.6)])
def step_poly(i):
    """step i: between riser i-1 and riser i"""
    a=RIS[i-1] if i else ((562.4,1077.),(587.2,1090.8));b=RIS[i];return Polygon([a[0],a[1],b[1],b[0]])
def terrain():
    """ground under the lawn follows the steps, a little below the grass that is drawn here"""
    a,b,c,d=540,1074,590,1124;X,N=np.meshgrid(np.arange(a,c),np.arange(b,d));S=common._H[b-GN:d-GN,a-GX:c-GX]
    if S.shape!=X.shape: return
    for i,z in enumerate(LZ):
        m=shapely.contains_xy(step_poly(i).buffer(.2),X,N);S[m]=np.minimum(S[m],z-.02) if i else S[m]
# ---------- square ----------
SQ=Polygon([(566.9,1152.2),(590.5,1105.2),(597.,1094.9),(607.4,1101.7),(635.6,1118.3),(641.2,1124.9),(609.2,1176.8),(603.,1187.),(584.,1218.),(578.,1203.),(584.5,1202.3),(600.,1177.),(596.3,1166.3),(592.,1163.3),(587.6,1168.),(583.2,1169.6),(574.2,1163.2),(576.6,1157.)])
PROM=Polygon([(545.6,1186.1),(548.,1184.),(578.4,1202.),(576.6,1204.4)])
DARKSQ=Polygon([(547.8,1183.8),(556.,1176.),(566.9,1152.2),(576.6,1157.),(574.2,1163.2),(583.2,1169.6),(587.6,1168.),(592.,1163.3),(596.3,1166.3),(600.,1177.),(584.5,1202.3),(578.4,1202.)])
PLAY=Polygon([(523.6,1222.),(527.4,1216.),(532.3,1206.5),(537.4,1197.),(543.6,1185.9),(545.2,1186.),(552.8,1190.4),(546.5,1198.6),(539.6,1205.4),(533.,1210.2),(527.9,1215.6)])
HOOP=(134019071,134019131)
_s=lm_harbour.surf
lm_harbour.surf=lambda osm:[('concrete',SQ.union(PROM)),('setts',DARKSQ),('concrete',PLAY)]+_s(osm)   # before the harbour's own paving: the first one wins
_p=lm_harbour.poly
def _poly(i): return Polygon() if i in HOOP else _p(i)
lm_harbour.poly=lm_harbour_q.poly=_poly;_park=lm_harbour_q.park   # the red courts and the old steps are replaced here
def park(C): # only the sculpture at the water's edge is kept from the old park
    lm_harbour_q.poly=lambda i:Polygon() if 1133425985<=i<1133425990 else _poly(i)
    try: _park(C)
    finally: lm_harbour_q.poly=_poly
lm_harbour_q.park=park
DOME=[(528.7,1213.9,.6,0),(529.9,1212.6,1.,0),(530.8,1211.,1.05,0),(531.8,1209.2,1.,0),(534.3,1208.5,.9,0),(532.7,1207.4,.55,0),(533.7,1205.8,1.,1),(536.4,1205.,.45,0),(539.2,1204.2,1.,0),(537.3,1203.2,1.,0),(540.1,1202.6,1.,0),(541.2,1200.8,1.05,0),(536.6,1200.6,1.,0),(539.2,1199.8,.95,0),(542.2,1198.9,1.05,0),(537.6,1198.8,1.,1),(540.4,1198.2,1.,1),(544.6,1198.5,1.,1),(541.4,1196.3,1.,0),(545.9,1196.6,1.05,0),(539.3,1195.4,.85,1),(542.3,1194.7,.95,2),(544.1,1195.5,.45,0),(546.9,1194.8,1.,0),(545.1,1193.9,1.,0),(540.7,1193.6,.5,0),(546.,1192.2,1.,1),(541.5,1191.8,.45,1),(548.8,1191.3,1.,0),(544.4,1191.2,.5,0),(542.4,1190.3,.85,1),(547.,1190.5,.85,1),(551.4,1190.7,.95,1),(545.4,1189.3,1.,0),(548.1,1188.7,1.,0),(543.6,1188.4,1.,0),(546.5,1187.7,.9,0),(544.8,1186.5,.7,0),(525.7,1219.4,.95,0),(527.1,1217.9,.9,2),(524.8,1221.,.6,0)]
DC=((206,66,52),(226,178,112),(58,150,146))
def dome(M,c,r,z,col,h=.42,n=12):
    P=[];K=((1,0),(.86,.42),(.55,.8),(.22,.98))
    for f,g in K: P+=[(c[0]+math.cos(t)*r*f,c[1]+math.sin(t)*r*f,z+h*r*g) for t in np.arange(n)/n*2*math.pi]
    P.append((*c,z+h*r));I=[q for j in range(3) for i in range(n) for q in((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n),(j*n+i,(j+1)*n+(i+1)%n,(j+1)*n+i))]+[(3*n+i,3*n+(i+1)%n,4*n) for i in range(n)];P=np.array(P);M.add('frame',P,I,P[:,:2],col)
def _n(t): return sum(m.tris() for m in t.values())
def extra(P,near,far):
    n0=_n(near),_n(far)
    C=lm_harbour.Ctx(P,near,far);R=random.Random(4)
    if not LAWN.intersects(AREA): return
    zone=unary_union([SQ,PROM,DARKSQ,PLAY,LAWN.buffer(1)]);out=lambda k,keep:P.I.__setitem__(k,[q for q in P.I.get(k,[]) if keep(Point(q[0],-q[2]))])
    for k in('bench','bush','grassy','hedge','bin','rack','lamp','picnic'): out(k,lambda p:not zone.contains(p))
    def ln(a,b,w,z,col): # line on the paving
        a,b=V(*a),V(*b);L=np.linalg.norm(b-a);n=V(-(b-a)[1],(b-a)[0])/L*w/2;k=max(1,int(L/3))
        for i in range(k): p,q=a+(b-a)*i/k,a+(b-a)*(i+1)/k;C.N(p).quad('paint',*[(*e,C.z(e)+.02) for e in(p-n,q-n,q+n,p+n)],col)
    # --- lawn ---
    out('tree',lambda p:not LAWN.buffer(1.5).contains(p))
    for a,b in(((562.4,1080.),(549.6,1102.6)),((585.,1092.),(573.4,1113.2))): # two close rows, seven each (number ESTIMATED)
        for j in range(7):
            q=V(*a)+(V(*b)-V(*a))*j/6+V(R.uniform(-.25,.25),R.uniform(-.25,.25));z=C.z(q);P.I.setdefault('tree',[]).append([round(q[0],2),round(z-.05,2),round(-q[1],2),round(R.random()*6.28,3),round(R.uniform(.98,1.2),2),1]);P.solid.append(Point(q).buffer(.28))
    for i in range(7):
        q=step_poly(i);z=LZ[i]+.1;m=q.representative_point().coords[0];F=C.F(m)
        if i<5:
            # a gravel path at the foot of the wall above, grass out to the next edge
            a=RIS[i-1] if i else None
            if a: s_=LineString(a).buffer(1.3,cap_style='flat').intersection(q);[F.flat('gravel',g,z+.01,(214,206,190)) for g in polys(s_)]
            [F.flat('grass',g,z,(232,238,214)) for g in polys(q.difference(s_) if a else q)]
        elif i==5: F.flat('slab',orient(q),z,(226,224,216))
        else:
            F.flat('wood',orient(q),z,(168,150,128))
            for j in range(1,7): a,b=[V(*RIS[5][k])+(V(*RIS[6][k])-V(*RIS[5][k]))*j/7 for k in(0,1)];ln_=(b-a)/np.linalg.norm(b-a);N=C.N(m);beam(N,'wood',(*a,z+.004),(*b,z+.004),.02,(84,72,60))
        a,b=V(*RIS[i][0]),V(*RIS[i][1]);L=np.linalg.norm(b-a);d=(b-a)/L;n=V(-d[1],d[0]);lo=(LZ[i+1] if i<6 else -.6)+.0;k=round(L/3)
        for j in range(k): # rusty steel edge, a hand above the grass
            c=a+d*L*(j+.5)/k;g=LineString([a+d*L*j/k,a+d*L*(j+1)/k]).buffer(.08);bx(C.F(c),'concrete',c,d,n,L/k+.01,.14,lo,z+(.07 if i<5 else .02),(104,70,52));i<5 and C.clear(g,.6) and P.solid.append(g)
    for c,a_,k in(((574.,1092.),.5,0),((571.6,1086.6),.5,1),((569.4,1089.3),.5,2),((559.6,1105.8),.5,3),((561.8,1104.3),.5,4)): # memorial stones, a flat stone and two benches
        z=C.z(c);N=C.N(c)
        if k<2: cyl(N,'granite',V(*c),.75,z-.1,z+.7,(138,134,128),7,.62);cyl(N,'granite',V(*c),.62,z+.7,z+1.35,(146,142,136),7,.2)
        elif k==2: bx(N,'granite',c,LU,LV,3.,1.9,z-.1,z+.16,(214,206,200))
        else: bx(N,'wood',c,LU,LV,1.9,.45,z+.4,z+.47,(140,112,84));[bx(N,'metal',V(*c)+LU*o,LU,LV,.07,.42,z,z+.4,DK) for o in(-.75,.75)]
    for i,(x,n) in enumerate(((566.6,1087.9),(577.4,1088.2),(563.6,1100.4),(576.3,1102.3))): cyl(C.N((x,n)),'metal',V(x,n),.07,C.z((x,n)),C.z((x,n))+4.2,DK,8);cyl(C.N((x,n)),'frame',V(x,n),.2,C.z((x,n))+4.2,C.z((x,n))+4.5,(246,238,214),8)
    # --- square: slabs and painted circles (courts, lines and hoops: lm_stadium_pitch.py) ---
    w0=V(.5225,-.8526);w1=V(.8526,.5225);J=(128,128,124)
    for o,a,b in [(V(566.9,1152.2),w0,w1)]:
        for i in range(-12,13):
            for l in(LineString([o+b*i*5.-a*60,o+b*i*5.+a*90]),LineString([o+a*i*5.-b*30,o+a*i*5.+b*90])):
                for g in lm_harbour.polys_l(l.intersection(SQ)): q=np.array(g.coords);len(q)>1 and ln(q[0],q[-1],.05,0,J)
    for x,n in((588,1160),(601,1163),(604.5,1173.8),(602.5,1168.5),(586.5,1155),(581,1156),(584.5,1149.5),(588.5,1143),(581,1139),(586.5,1138),(592,1136.5),(584.7,1132.5)):
        T=np.arange(17)/16*2*math.pi;[ln((x+1.15*math.cos(a),n+1.15*math.sin(a)),(x+1.15*math.cos(b),n+1.15*math.sin(b)),.26,0,(246,244,236)) for a,b in zip(T,T[1:])]
    # --- tall dark masts with spotlights ---
    for x,n,g in((551.,1181.6,1),(566.2,1155.6,1),(581.,1130.4,1),(595.6,1104.7,1),(604.,1177.4,-1),(619.8,1152.6,-1),(635.,1127.,-1)):
        q=V(x,n);z=C.z(q)
        if not C.clear(Point(q).buffer(.25),.6): q=q-w1*g*.9
        P.solid.append(Point(q).buffer(.3));bx(C.F(q),'metal',q,w0,w1,.34,.34,z-.1,z+12.6,(48,50,54));N=C.N(q)
        for h in(9.6,10.6,11.6): bx(N,'metal',q+w1*g*.34,w0,w1,.34,.34,z+h,z+h+.4,(64,66,70));bx(N,'lit',q+w1*g*.53,w0,w1,.28,.04,z+h+.05,z+h+.35,(255,246,220))
        P.I.setdefault('lamp',[]).append([round(float(q[0]+w1[0]*g*2),2),round(z+5.5,2),round(-float(q[1]+w1[1]*g*2),2),0,.01,1])   # light only, the mast is above
    # --- pines in fenced beds ---
    for c in(((566.6,1183.4),(569.2,1184.6),(576.1,1172.2),(573.2,1170.2)),((578.2,1180.2),(582.2,1182.3),(588.8,1169.9),(584.9,1167.7)),((580.8,1191.4),(583.6,1192.9),(590.4,1180.4),(587.5,1178.6)),((587.3,1177.),(590.9,1179.1),(594.2,1173.2),(590.6,1171.2)),((590.9,1170.8),(594.1,1172.6),(597.,1166.6),(593.2,1164.6))):
        c=[V(*q) for q in c];p=orient(Polygon(c))
        if not C.clear(p.buffer(.1),.5): p=max(polys(p.difference(unary_union([P.wl[i].buffer(.9) for i in P.wt.query(p.buffer(1))]))),key=lambda g:g.area,default=None)
        if p is None or p.area<4: continue
        P.solid.append(p);m=V(*p.representative_point().coords[0]);zz=C.z(m);C.F(m).flat('gravel',p,zz+.05,(104,98,88))
        for a,d,n,L in edges(p):
            k=max(1,round(L/1.5))
            for i in range(k):
                q,e=a+d*L*i/k,a+d*L*(i+1)/k;N=C.N(q);bx(N,'metal',q,d,n,.06,.06,zz-.1,zz+1.1,(176,182,186));[beam(N,'metal',(*q,zz+h),(*e,zz+h),.035,(176,182,186)) for h in(.15,1.08)];[beam(N,'metal',(*(q+(e-q)*f),zz+.15),(*(q+(e-q)*f),zz+1.08),.014,(170,176,180)) for f in np.arange(1,8)/8]
        for _ in range(7): q=V(*p.centroid.coords[0])+V(R.uniform(-4,4),R.uniform(-4,4));p.buffer(-.4).contains(Point(q)) and P.I.setdefault('grassy',[]).append([round(q[0],2),round(zz,2),round(-q[1],2),R.random()*6,R.uniform(.6,1.),3])
    # --- seats: timber tables, logs, stone blocks ---
    def table(c,a):
        u_,v_=lm_harbour.ax(a);c=V(*c);fp=Polygon([c+u_*x+v_*y for x,y in((-1,-.8),(1,-.8),(1,.8),(-1,.8))])
        if not C.solid(fp,.7): return
        z=C.z(c);N=C.N(c);bx(N,'wood',c,u_,v_,1.9,.8,z+.7,z+.76,(150,118,88),True);[bx(N,'wood',c+v_*o,u_,v_,1.9,.3,z+.42,z+.47,(150,118,88),True) for o in(-.72,.72)]
        for x in(-.65,.65): bx(N,'metal',c+u_*x,u_,v_,.08,1.6,z+.36,z+.42,DK);[beam(N,'metal',(*(c+u_*x+v_*o),z),(*(c+u_*x+v_*o*.3),z+.7),.08,DK) for o in(-.6,.6)]
    for c in((560.,1188.6),(563.5,1191.),(567.6,1193.4),(571.8,1195.6),(571.6,1186.),(576.4,1184.8),(575.,1177.6)): table(c,.53)
    for c,l in(((562.4,1167.6),3.),((563.9,1163.1),3.2),((568.,1158.),3.),((575.6,1168.2),3.6)):
        z=C.z(c)
        if C.solid(LineString([V(*c)-w0*l/2,V(*c)+w0*l/2]).buffer(.3),.7): bx(C.N(c),'wood',c,w0,w1,l,.5,z,z+.45,(118,98,78))
    for c in((588.,1189.6),(591.3,1183.2),(590.8,1186.)): z=C.z(c);C.solid(Point(c).buffer(.9),.7) and (bx(C.N(c),'concrete',c,w0,w1,1.9,1.3,z,z+.45,(196,194,188)),bx(C.N(c),'concrete',V(*c)+w0*.6,w0,w1,.8,1.3,z+.45,z+.85,(190,188,182)))
    # --- edge of the square to the street: parapet wall ---
    for a,b in(((590.6,1105.2),(596.7,1094.6)),((596.7,1094.6),(607.2,1101.7)),((607.2,1101.7),(619.5,1109.))):
        a,b=V(*a),V(*b);L=np.linalg.norm(b-a);d=(b-a)/L;n=V(d[1],-d[0]);k=max(1,round(L/3))
        for i in range(k):
            q0,q1=a+d*L*i/k,a+d*L*(i+1)/k;g=LineString([q0,q1]).buffer(.14)
            if C.clear(g,.7): C.P.solid.append(g);c=(q0+q1)/2;zi=C.z(c-n*1.6);bx(C.F(c),'concrete',c,d,n,L/k,.28,min(C.z(c+n*1.6),zi)-.3,zi+.75,(208,206,198))
    # --- steps down to the quay between the yellow boxes ---
    for a,b in(((556.3,1165.8),(565.3,1150.6)),((572.6,1138.),(581.6,1122.8))):
        a,b=V(*a),V(*b);L=np.linalg.norm(b-a);d=(b-a)/L;n=V(d[1],-d[0]);n=n if n@V(-1,-.5)>0 else -n;zu,zl=C.z((a+b)/2-n*1.6),C.z((a+b)/2+n*3.2);k=6
        if zu-zl<.3: continue
        for j in range(k): c=(a+b)/2+n*(j*.42+.2);bx(C.F(c),'concrete',c,d,n,L,.44,zl-.3,zu-(zu-zl)*(j+.0)/k+.03,(202,200,192) if j%2 else (190,188,180))
    # --- play hills ---
    for x,n,r,k in DOME: C.P.solid.append(Point(x,n).buffer(r*.8)) if C.clear(Point(x,n).buffer(r*.8),.6) else None;dome(C.F((x,n)) if r>.8 else C.N((x,n)),(x,n),r,C.z((x,n))-.02,DC[k])
    for q in polys(PLAY):
        for c_ in __import__('surfaces').cells(q,4):
            for g in polys(c_[1]):
                if len(tri(g)[1])<1: continue
                m=g.representative_point().coords[0];C.F(m).flat('concrete',g,0,(236,190,136),hf=lambda x,y:C.P.g.h(x,y,True)+.14)
    print('promenade done: squares, lawn, masts near/far',_n(near)-n0[0],_n(far)-n0[1])
