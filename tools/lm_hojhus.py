"""Byens Hoejhus by Fisketorvet, the tallest house in the middle of town. Outline and height (42.8 m) from the height model, walls after the slanted air photos of 2025:
ten bands of windows 3.58 m apart, patchwork of grey-green stone panels 1.2 m wide, brown closed fields by the stairs, dark band with lettering at the top.
The ground floor is hidden in the air photos: its glass and dark frieze are ESTIMATED. The changing advertisements on the screen are left out."""
import numpy as np
from common import *
from landmarks import bx,beam
from lm_hospital import wq,flatroof,plant,sign,edges,rnd,SQUARE
TOWER=383044598;P=np.array([(974.08,29.17),(985.41,35.73),(972.12,58.68),(960.79,52.12)])
GREEN=[(126,142,135),(117,134,129),(138,153,142),(148,161,145),(109,126,124),(131,147,145),(122,138,128)];BROWN=[(112,100,96),(122,108,102),(104,94,92)];DARK=(66,64,68);FR=(40,44,46)
def tower(s,b,M,hero):
    G=float(np.median(dtm(P[:,0],P[:,1])));z0=G-.6;T=G+42.8;F=T-3.3;B=[G+6.75+3.58*i for i in range(10)] # lower edge of each window band
    for w in range(4):
        a,e=P[w],P[(w+1)%4];L=float(np.linalg.norm(e-a));d=(e-a)/L;n=np.array([d[1],-d[0]]);long=L>20;N=22 if long else 11;m=L/N
        win=lambda k:(k<18 if w==1 else k<13 or k>=17) if long else k>=6
        brown=lambda k:long and w==3 and 13<=k<17 or not long and 3<=k<6
        wq(M,'metal',a,d,n,0,L,F,T,DARK)
        if not hero: # far copy: one wall with painted-on windows
            wq(M,'cladding',a,d,n,0,L,z0,F,(128,144,138))
            for z in B: wq(M,'metal',a,d,n,*([0,18*m] if w==1 else [0,13*m] if long else [6*m,L]),z,z+1.05,(54,62,68),.05)
            continue
        wq(M,'metal',a,d,n,0,L,z0,G+.15,(70,72,74));wq(M,'metal',a,d,n,0,L,G+3.3,G+4.5,(44,46,52))
        # ground floor: glass between slim posts
        q=int(L//2.6);u=L/q
        for k in range(q): s.addwin(a+d*((k+.5)*u)-n*.02,G+.15,n,u-.08,3.15,4,FR,k,shop=(3,.37))
        wq(M,'metal',a,d,n,0,L,G+.15,G+3.3,(38,42,46),-.06)
        zs=[G+4.5]+[v for z in B for v in(z,z+1.05)]+[F]
        for i in range(0,len(zs),2): # stone between the bands, four courses
            y0,y1=zs[i],zs[i+1];c=max(1,round((y1-y0)/.64));h=(y1-y0)/c
            for r in range(c):
                run=None
                for k in range(N+1):
                    col=None if k==N else GREEN[int(rnd(w,i,r,k//(1+int(rnd(w,i,r,k)*2)),'g')*len(GREEN))]
                    if run is None: run=(0,col)
                    elif col!=run[1]: wq(M,'granite',a,d,n,run[0]*m,k*m,y0+r*h,y0+(r+1)*h,run[1]);run=(k,col)
        for j,z in enumerate(B):
            wq(M,'metal',a,d,n,0,L,z,z+1.05,(44,48,50),-.12)
            for k in range(N):
                x=k*m
                if win(k): s.addwin(a+d*(x+m/2)-n*.1,z+.04,n,m-.1,.97,SQUARE,FR,k*7+j);bx(M,'metal',a+d*x-n*.05,d,n,.09,.1,z,z+1.05,FR)
                else: wq(M,'granite',a,d,n,x,x+m,z,z+1.05,(BROWN if brown(k) or w==1 else GREEN)[int(rnd(w,j,k)*3)])
            pz=lambda x,y,o:(*(a+d*x+n*o),y)
            M.quad('metal',pz(0,z,0),pz(L,z,0),pz(L,z,-.12),pz(0,z,-.12),(96,104,102));M.quad('metal',pz(0,z+1.05,-.12),pz(L,z+1.05,-.12),pz(L,z+1.05,0),pz(0,z+1.05,0),(60,66,66))
        for k in range(1,N): wq(M,'metal',a,d,n,k*m-.018,k*m+.018,G+4.5,F,(74,86,84),.012) # joints
        wq(M,'metal',a,d,n,0,L,F-.06,F,(52,54,58),.03)
        if w==3: wq(M,'metal',a,d,n,L*.55,L,F+.1,T-.15,(52,132,132),.05);sign(s,a+d*L*.79+n*.16,F+1.05,n,5.4,1.35,'AZETS')
        if w==0: sign(s,a+d*L*.62+n*.06,G+3.55,n,4.2,.7,"McDonald's")
        if w==1: sign(s,a+d*L*.3+n*.06,G+3.55,n,4.2,.7,"McDonald's")
    for i in range(4): beam(M,'metal',(*P[i],G+.1),(*P[i],T),.12,(150,156,154))
    from shapely.geometry import Polygon
    flatroof(M,Polygon(P),T-1.,1.,(74,76,80),(150,154,156));c=P.mean(0);d=(P[2]-P[1])/np.linalg.norm(P[2]-P[1]);e=np.array([-d[1],d[0]]);z=T-1.
    plant(M,c-d*7.2,d,4.6,5.2,z,2.5,(92,96,102),hero);plant(M,c+d*9,d,3.,4.,z,1.9,(84,88,94),hero)
    if hero: # open steel frame with pipes, and masts
        for x in(-3.6,0,3.6,7.2):
            for y in(-3.6,3.6): beam(M,'steel',(*(c+d*x+e*y),z),(*(c+d*x+e*y),z+2.9),.12,(120,124,128))
            beam(M,'steel',(*(c+d*x-e*3.6),z+2.9),(*(c+d*x+e*3.6),z+2.9),.12,(120,124,128))
        for y in(-3.6,3.6):
            for h in(1.5,2.9): beam(M,'steel',(*(c-d*3.6+e*y),z+h),(*(c+d*7.2+e*y),z+h),.1,(120,124,128))
        beam(M,'steel',(*(c-d*2+e),z+1.),(*(c+d*4+e),z+1.),.5,(196,198,198));beam(M,'steel',(*(c+d*4+e),z+1.),(*(c+d*4-e*2),z+1.),.5,(196,198,198))
        for x,y,h in((-11.5,4.8,4.5),(11.5,-4.8,5.2),(-3,5,3.6)): beam(M,'steel',(*(c+d*x+e*y),z),(*(c+d*x+e*y),z+h+1),.07,(150,154,156))
CUSTOM={TOWER:tower};SHAPE={TOWER:P}
SKIP={383044599} # the drawn plant room on the roof
# ---- the block behind the tower: low green wings round roof gardens, and two white houses with slate roofs. Corners and heights from the height model
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
BLOCKID=2080274
WHITE_=[[(925,98),(922,84),(936.4,75.4),(943,69.5),(947.5,65),(952,63),(957,60),(962,58.4),(972,58.6),(969,68),(946,88),(931,98)],[(934.5,53.2),(943,50),(952,63),(947.5,65),(943,69.5),(934,58.5)]]
WINGS=[('w',11.2,[(904,42),(917,30),(921.5,36.5),(926,43.5),(934.5,53.2),(934,58.5),(928,66),(924,68),(918,62)]),('s',10.3,[(915,35),(922,27),(932,25),(937.5,31.3),(934.5,37.5),(926,43.5),(921.5,36.5)]),
 ('m',8.3,[(934.5,37.5),(937.5,31.3),(940,24),(953,31.5),(950,40.5),(943,50),(934.5,53.2),(938.5,46.5),(943.5,40)]),('e',10.4,[(950,40.5),(953,31.5),(961,27),(970,33),(971.4,37.3),(964.5,48.8),(956.5,47.5)]),
 ('yard',5.5,None),('roof',6.2,[(943,50),(950,40.5),(956.5,47.5),(964.5,48.8),(962,58.4),(957,60),(952,63)])]
def pieces(g):
    """the measured outline of the block -> [(number, polygon, tags)]; number 0 is built by block()"""
    g=g.difference(Polygon(P).buffer(.04,join_style='mitre'));W=[max(polys(g.intersection(Polygon(q))),key=lambda v:v.area) for q in WHITE_]
    r=max(polys(g.difference(unary_union(W).buffer(.03,join_style='mitre')).buffer(-.05,join_style='mitre').buffer(.05,join_style='mitre')),key=lambda v:v.area)
    return [(0,r,{'building':'retail'})]+[(k+1,q,{'building':'yes','building:levels':'3','building:colour':'#ecebe4'}) for k,q in enumerate(W)]
def block(s,b,M,hero):
    G=float(np.median(dtm(P[:,0],P[:,1])));z0=b.z-.6;Q=[];left=b.p
    for nm,h,q in sorted(WINGS,key=lambda v:v[2] is None):
        q=left if q is None else left.intersection(Polygon(q))
        for v in polys(q.buffer(-.02,join_style='mitre').buffer(.02,join_style='mitre')):
            if v.area>4: Q.append((nm,h,v))
        left=left.difference(q.buffer(.001))
    def over(p): return max([h for nm,h,v in Q if v.contains(Point(p))],default=0)
    for nm,h,v in Q:
        flatroof(M,v,G+h-(.5 if h>7 else .9),.5 if h>7 else .9,(78,80,82) if h>7 else (150,146,136),(120,134,128))
        for a,d,n,L in edges(v):
            # stretches with the same neighbour
            m=max(1,int(round(L/.8)));R=[]
            for k in range(m):
                o=over(a+d*((k+.5)*L/m)+n*.25)
                if R and R[-1][2]==o: R[-1][1]=(k+1)*L/m
                else: R.append([k*L/m,(k+1)*L/m,o])
            for x0,x1,o in R:
                if o>=h: continue
                out=o==0;lo=z0 if out else G+o-.9;w=x1-x0;top=G+h;big=out and hero and w>5
                if not big: wq(M,'granite',a,d,n,x0,x1,lo,top,(124,140,134));continue
                gr=float(dtm(*(a+d*(x0+x1)/2+n*.6)));f0=gr+.2;f1=f0+3.1;N=max(1,int(w/2.5));u=w/N;band=nm in('m','s','e');b0,b1=G+5.3,G+6.9
                wq(M,'metal',a,d,n,x0,x1,z0,f0,(70,72,74));wq(M,'metal',a,d,n,x0,x1,f0,f1,(38,42,46),-.06);wq(M,'metal',a,d,n,x0,x1,f1,f1+.7,(50,54,58))
                for k in range(N): s.addwin(a+d*(x0+(k+.5)*u)-n*.02,f0,n,u-.1,3.05,4,FR,k,shop=(3 if nm=='e' else 0,.2+.6*rnd(nm,round(float(a[0])))))
                C=max(1,round(w/1.2));c=w/C
                for y0,y1 in([(f1+.7,b0),(b1,top)] if band else [(f1+.7,top)]):
                    t=max(1,round((y1-y0)/.64));hh=(y1-y0)/t
                    for r in range(t):
                        for k in range(0,C,2): wq(M,'granite',a,d,n,x0+k*c,min(x1,x0+(k+2)*c),y0+r*hh,y0+(r+1)*hh,GREEN[int(rnd(nm,round(a[0]),r,k,y0>b0)*len(GREEN))])
                    for k in range(1,C): wq(M,'metal',a,d,n,x0+k*c-.018,x0+k*c+.018,y0,y1,(74,86,84),.012)
                if band:
                    wq(M,'metal',a,d,n,x0,x1,b0,b1,(44,48,50),-.12)
                    for k in range(C): s.addwin(a+d*(x0+(k+.5)*c)-n*.1,b0+.03,n,c-.08,b1-b0-.06,SQUARE,FR,k)
                    pz=lambda x,y,o_:(*(a+d*x+n*o_),y);M.quad('metal',pz(x0,b0,0),pz(x1,b0,0),pz(x1,b0,-.12),pz(x0,b0,-.12),(96,104,102));M.quad('metal',pz(x0,b1,-.12),pz(x1,b1,-.12),pz(x1,b1,0),pz(x0,b1,0),(60,66,66))
    if hero:
        for x,y,w,h in((955,40,3.2,1.5),(962,40,2.4,1.2),(920,45,2.2,1.),(928,52,1.8,.9),(925,35,2.,1.1)): # fans and roof lights
            z=G+over((x,y))-.5;bx(M,'cladding',np.array([x,y],float),np.array([.79,-.61]),np.array([.61,.79]),w,w*.55,z,z+h,(176,180,182),True)
CUSTOM[BLOCKID]=block
# ---- the new brick block between the tower and the tramway (12383197): glass shops, 3 to 5 storeys of brick, grey set-back storeys above, white balconies to the yard.
# Roof heights from the height model, brick heights, bays and colours after the straightened air photos; window rhythm is ESTIMATED within what they show
NEWB=12383197;FL=2.98;GR=4.5
def stack(Q,draw):
    """stepped house. Q: [(name, height above ground, polygon)]; draw(name,h,a,d,n,x0,x1,low) for each stretch of wall that shows; low 0 = stands on the street"""
    import shapely as sh
    T=sh.STRtree([v for _,_,v in Q])
    over=lambda p:max([Q[i][1] for i in T.query(Point(p),predicate='within')],default=0)
    for nm,h,v in Q:
        for a,d,n,L in edges(v):
            m=max(1,int(round(L/.5)));R=[]
            for k in range(m):
                o=over(a+d*((k+.5)*L/m)+n*.12)
                if R and R[-1][2]==o: R[-1][1]=(k+1)*L/m
                else: R.append([k*L/m,(k+1)*L/m,o])
            for x0,x1,o in R:
                if o<h-.05 and x1-x0>.02: draw(nm,h,a,d,n,x0,x1,o)
def storey(s,M,mat,col,a,d,n,x0,x1,y0,y1,W,sill,hh,fc,hero,key=0,rec=.16):
    """one floor of wall with real openings. W: [(middle, width)]"""
    g0,g1=y0+sill,min(y0+sill+hh,y1-.12)
    if not W or g1-g0<.5: wq(M,mat,a,d,n,x0,x1,y0,y1,col);return
    if not hero: # far copy: dark fields on the wall
        wq(M,mat,a,d,n,x0,x1,y0,y1,col)
        for c,w in W: wq(M,'metal',a,d,n,c-w/2,c+w/2,g0,g1,(58,64,70),.04)
        return
    wq(M,mat,a,d,n,x0,x1,y0,g0,col);wq(M,mat,a,d,n,x0,x1,g1,y1,col);x=x0;q=lambda u,z,o:(*(a+d*u+n*o),z);dk_=tuple(v*.8 for v in col)
    for c,w in W:
        l,r=c-w/2,c+w/2;wq(M,mat,a,d,n,x,l,g0,g1,col);x=r
        M.quad(mat,q(l,g0,0),q(l,g0,-rec),q(l,g1,-rec),q(l,g1,0),dk_);M.quad(mat,q(r,g0,-rec),q(r,g0,0),q(r,g1,0),q(r,g1,-rec),dk_);M.quad('metal',q(l,g0,0),q(r,g0,0),q(r,g0,-rec),q(l,g0,-rec),(70,74,78));M.quad(mat,q(l,g1,-rec),q(r,g1,-rec),q(r,g1,0),q(l,g1,0),dk_)
        s.addwin(a+d*c-n*(rec-.02),g0,n,w,g1-g0,7,fc,key)
    wq(M,mat,a,d,n,x,x1,g0,g1,col)
def bays(a,d,x0,x1,k):
    """windows of one floor: about 2.7 m apart, narrow and wide ones mixed, set a little differently from floor to floor as on the real house"""
    w=x1-x0;N=int((w-.5)/2.7)
    if N<1: return [((x0+x1)/2,min(1.,w-.6))] if w>1.7 else []
    u=w/N;o=[]
    for i in range(N):
        r=rnd(round(float(a[0]),1),round(x0,1),i,k);b=1.5 if r<.42 else .9;o.append((x0+(i+.5)*u+(r*10%1-.5)*.35,b))
    return o
BR=[(206,172,156),(164,136,128),(186,152,140)];GREY=(176,180,184)
def newblock(s,b,M,hero):
    G=float(np.median(dtm(*np.array(b.p.exterior.coords).T[:2])));O=np.array([1037.6,47.6]);e=np.array([-.4180,.9085]);f=np.array([-e[1],e[0]]) # along the tramway from the south-east corner, and inwards
    R=lambda t0,t1,v0,v1:Polygon([O+e*t+f*v for t,v in((t0,v0),(t1,v0),(t1,v1),(t0,v1))])
    p=b.p;ex=Polygon(p.exterior);rim=p.difference(ex.buffer(-1.7,join_style='mitre'));inn=p.difference(rim);Q=[]
    def take(src,cut,nm,h):
        q=src if cut is None else src.intersection(cut)
        for v in polys(q.buffer(-.01,join_style='mitre').buffer(.01,join_style='mitre')):
            if v.area>1.5: Q.append((nm,h,v))
        return src.difference(q.buffer(.0005))
    for t0,t1,v0,v1,h in((-9,10.5,-9,13,20.2),(10.5,18,-9,5,17.2),(18,43,-9,5,20.2),(43,50.7,-9,5,14.2),(50.7,90,-9,14,17.2)): rim=take(rim,R(t0,t1,v0,v1),'b%d'%int(t0),h)
    rim=take(rim,Polygon([(1018,30),(1045,30),(1045,55),(1018,55)]),'bs',20.2);take(rim,None,'bw',14.2)
    for t0,t1,v0,v1,h in((-9,4,-9,12.6,23.2),(4,43,-9,12.6,26.2),(43,47.5,-9,12.6,23.2),(47.5,60,-9,11,20.2)): inn=take(inn,R(t0,t1,v0,v1),'g',h)
    inn=take(inn,Polygon([(1007.6,30),(1040,30),(1040,56),(1007.6,56)]),'g',23.2);inn=take(inn,Polygon([(980,30),(1010,30),(1010,70),(980,70)]),'g',20.2);inn=take(inn,Polygon([(970,83.5),(992.5,83.5),(992.5,92),(986,99),(970,99)]),'g',14.3);take(inn,None,'g',17.2)
    for nm,h,v in Q: flatroof(M,v,G+h-.35,.35,(112,72,66) if nm=='g' and h in(17.2,23.2) else (88,90,94) if nm=='g' else (118,116,112),(196,200,202) if nm=='g' else (96,92,90))
    court=[Polygon(i) for i in p.interiors]
    def draw(nm,h,a,d,n,x0,x1,o):
        mid=a+d*(x0+x1)/2+n*.3;yard=o==0 and any(c.contains(Point(mid)) for c in court);br=nm[0]=='b' and not yard;mat,col=('brick',BR[int(rnd(nm,round(float(n[0]),1))*3)]) if br else ('cladding',GREY)
        lo=o-.3 if o else 0;y=lo
        if o==0:
            gr=float(dtm(*(a+d*(x0+x1)/2+n*.8)))-G if not yard else 0;wq(M,'concrete',a,d,n,x0,x1,G-.8,G+gr+.15,(110,108,106))
            if yard or x1-x0<2.4: wq(M,mat,a,d,n,x0,x1,G+gr+.15,G+GR,col)
            else:
                N=max(1,int((x1-x0)/3.1));u=(x1-x0)/N;f0=G+gr+.15;f1=G+3.65;wq(M,'metal',a,d,n,x0,x1,f1,G+GR,(56,52,52))
                if hero:
                    wq(M,'metal',a,d,n,x0,x1,f0,f1,(40,44,48),-.2)
                    for k in range(N):
                        bx(M,mat,a+d*(x0+k*u)-n*.1,d,n,.5,.2,f0,f1,col);s.addwin(a+d*(x0+(k+.5)*u)-n*.16,f0,n,u-.52,f1-f0-.02,4,(44,46,48),k,shop=(2 if rnd(nm,round(float(a[0])))<.6 else 0,rnd(nm,round(float(a[1])))))
                else: wq(M,'metal',a,d,n,x0,x1,f0,f1,(62,68,74))
            y=GR
        k=max(0,int(round((y-GR)/FL)));
        if o: # first grey storey stands on the terrace
            z=GR+k*FL
            if z>y+.02: wq(M,mat,a,d,n,x0,x1,G+y,G+z,col);y=z
        while y<h-.05:
            t=min(h,y+FL)
            if h-t<1.2: t=h
            if t-y<2.3: wq(M,mat,a,d,n,x0,x1,G+y,G+t,col)
            else:
                W=bays(a,d,x0,x1,k%2 if not yard else 0);storey(s,M,mat,col,a,d,n,x0,x1,G+y,G+t,W,.32,2.1,(52,54,58) if not yard else (70,74,78),hero,k)
                if yard and hero:
                    for i,(c,w) in enumerate(W):
                        if i%2==0: q=a+d*c+n*.75;bx(M,'metal',q,d,n,2.3,1.5,G+y+.1,G+y+.24,(226,226,222));bx(M,'metal',a+d*c+n*1.47,d,n,2.3,.05,G+y+.24,G+y+1.25,(236,236,232));[bx(M,'metal',a+d*(c+j*1.13)+n*.75,d,n,.05,1.5,G+y+.24,G+y+1.25,(236,236,232)) for j in(-1,1)]
            y=t;k+=1
        if hero and nm=='g' and x1-x0>2: wq(M,'metal',a,d,n,x0,x1,G+h-.5,G+h-.42,(206,210,212),.03)
    stack(Q,draw)
    for c in court: M.flat('slab',c,G+.12,(150,148,142))
    for c,t,w in(((1000.5,36.5),'Bolia',5.5),((991.3,55),'JYSK',5.)):
        E=min(edges(p),key=lambda v:abs((np.array(c)-v[0])@v[2])+max(0,-(np.array(c)-v[0])@v[1])+max(0,(np.array(c)-v[0])@v[1]-v[3]));x=min(max((np.array(c)-E[0])@E[1],2),max(2,E[3]-2));sign(s,E[0]+E[1]*x+E[2]*.06,G+3.72,E[2],w,.68,t)
CUSTOM[NEWB]=newblock
