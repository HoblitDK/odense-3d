"""Ansgars Kirke (1902, architect Niels Jacobsen) and the bronze sea horse in the river at Munke Mose (1939), both modelled by hand.
Church: outline GeoDanmark/OSM; ridges, eaves, tower, spire and most openings measured in the height model (DHM) and in the slanted aerial photos of 2025
(Klimadatastyrelsen, CC BY 4.0), good to about 0.2-0.5 m. Colours and small parts follow free photos on Wikimedia Commons (looked at, never copied). The relief figures,
depths of niches, the steps at the back and the inside of the belfry are ESTIMATED.
Sea horse: place, heading, length and height measured in the same data. The shape is a simplified interpretation of our own, not a copy of the work (Hugo Liisberg, d. 1958)."""
import math,random,numpy as np
from common import *
from lm_centre_a import Kit,Wall,shape,dk,DARK,GOLD
ANSGAR=105806153;HORSE=1378760322
BR=(172,128,112);BR2=(146,104,90);TL=(58,62,72);ST=(222,214,198);GR=(128,120,114);CU=(128,160,146);Z=11.6
def gab(L,z0,eave,ridge,c=None,zl=None,zr=None):
    """outline of a gable with kneelers and a rounded stone on top; the roof behind has its eaves at the wall ends"""
    c=L/2 if c is None else c;y=ridge+.4;sl=(ridge-eave)/c;e=eave+.9;t=y-.55*sl;a=[(c+.45*math.cos(q),ridge+.95+.45*math.sin(q)) for q in np.linspace(0,math.pi,7)]
    return [(0,z0),(L,z0),(L,e),(L-.5,e),(c+.55,t),(c+.55,t+.25),(c+.45,t+.3)]+a+[(c-.45,t+.3),(c-.55,t+.25),(c-.55,t),(.5,e),(0,e)]
def teeth(W,z,x0=.3,x1=None,p=.62,w=.34,h=.42,col=ST,o=.07):
    """row of pale blocks below the eaves"""
    x1=W.L-.3 if x1 is None else x1;n=max(1,round((x1-x0)/p))
    if W.k.h:
        for i in range(n): W.trim('concrete',col,x0+(i+.5)*(x1-x0)/n,w,z,z+h,o)
    else: W.put('concrete',dk(col,.8),[(x0,z),(x1,z),(x1,z+h),(x0,z+h)],.04)
def arcs(L,z,n,w=.7,h=.62,x0=.25):
    """frieze of round arches, as shallow niches"""
    p=(L-2*x0)/n;return [('r',x0+(i+.5)*p,z,min(w,p*.82),h,'blind',{'d':.1,'c':BR2}) for i in range(n)]
def church(s,b,M,hero):
    k=Kit(s,M,(296,-586),(.60475545,.79641123),hero);cap=('concrete',(112,104,98))
    wn=lambda x,z,w,h,**q:('r',x,z,w,h,'win',{'d':.3,'ty':8 if h>2.2 else 1,'fc':(66,64,66),**q})
    bi=lambda x,z:[('r',x+t,z,.42,.95,'blind',{'d':.2,'c':DARK}) for t in(-.3,.3)]
    def wall(a,b_,prof,ops=(),base=True,**q):
        W=k.wall('brick',BR,a,b_,prof,list(ops) if hero else [o for o in ops if o[3]*o[4]>.9 and o[5]!='blind' or len(o)>6 and o[6].get('far')],**q)
        if base and hero:
            x=0
            for l,r in sorted((o[1]-o[3]/2,o[1]+o[3]/2) for o in ops if o[2]<12.6)+[(W.L,W.L)]:
                if l-x>.05: W.trim('granite',GR,(x+l)/2,l-x,Z,12.55,.09)
                x=r
        return W
    def bif(W,c,z,w): # two small openings in the gable above a pale band
        if not hero: return
        W.trim('concrete',ST,c,w,z-.3,z-.05,.05);W.trim('concrete',ST,c,1.3,z+.98,z+1.15,.04)
        for t in(-.62,0,.62): W.trim('concrete',ST,c+t,.1,z-.05,z+1.0,.04)
    def rays(W,c,z,r,A,w=.42,h=.75):
        if not hero: return
        for a in A:
            e=np.array([math.cos(a),math.sin(a)]);t=np.array([-e[1],e[0]]);p=np.array([c,z])+e*(r+.1);W.put('concrete',ST,[p-t*w/2,p+e*h-t*w*.62,p+e*h+t*w*.62,p+t*w/2],.07)
    PI=math.pi
    # ---- front (north-east) ----
    L=13.3;c=6.6;O=[('r',c,17.9,6.1,3.15,'win',{'d':.35,'ty':0,'fc':(120,104,92),'hood':(.28,.05,BR2),'far':1})]+bi(c,24.1)
    for t in(-2.5,2.5): O.append(wn(c+t,14.35,.5,1.25))
    W=wall((18.3,-6.7),(18.3,6.6),gab(L,Z,20.7,27.2),O,thick=.55,cap=cap,zb=20);bif(W,c,24.1,7.0);rays(W,c,17.95,3.25,(PI/4,PI/2,3*PI/4))
    for x in np.linspace(-3.05,3.05,7)[1:-1]: W.trim('concrete',(176,158,140),c+x,.16,17.95,17.95+math.sqrt(3.05**2-x*x),-.12,.14)
    for z in(18.75,19.55): W.trim('metal',(120,110,100),c,2*math.sqrt(3.0**2-(z-17.9)**2),z,z+.05,-.2,.05)
    for x in(.45,L-.45):
        for z in(17.35,18.75,20.15): W.trim('concrete',ST,x,.9,z,z+.32,.04)
    # the relief above the door: a pale band with a row of simple figures (own, ESTIMATED)
    W.trim('concrete',(182,171,153),c,6.5,16.15,17.85,.06,far=True);W.trim('concrete',ST,c,7.9,17.6,17.88,.1)
    if hero:
        R=random.Random(4)
        for i in range(18):
            x=c-3.05+i*6.1/17
            if abs(x-c)<1.0: continue
            h=R.uniform(.85,1.12);a=R.uniform(-.12,.12);col=dk((222,211,192),R.uniform(.9,1.))
            W.put('concrete',col,[(x-.13,16.25),(x+.13,16.25),(x+.1+a,16.25+h*.8),(x-.1+a,16.25+h*.8)],.13);W.disc('concrete',col,x+a*1.2,16.25+h*.92,.1,.14,7)
            W.put('concrete',dk(col,.9),[(x-.04,16.25+h*.62),(x+a,16.25+h*.5),(x+.27,16.25+h*R.uniform(.5,.85)),(x+.25,16.35+h*.6)],.11)
        for t in(-2.5,2.5): W.trim('granite',GR,c+t,1.1,14.05,14.25,.1)
    # porch with its own little gable
    D=.75;u=18.3+D;v0=-.1;P=[(0,Z),(3.5,Z),(3.5,15.7),(1.75,17.65),(0,15.7)]
    O=[('r',1.75,12.1,2.3,4.3,'blind',{'d':.3,'rc':(196,186,170),'rm':'granite','c':BR2,'far':1,'in':[('s',1.75,12.1,1.9,2.95,'door',{'d':.18,'c':(96,58,40)}),('r',1.75,15.2,1.95,1.02,'blind',{'d':.1,'m':'concrete','rm':'concrete','c':(184,173,155)})]})]
    if not hero: O=[('r',1.75,12.1,2.0,4.1,'door',{'fcol':(84,54,40),'far':1})]
    W=wall((u,v0-1.75),(u,v0+1.75),P,O)
    for sg in(-1,1):
        v=v0+sg*1.75;k.face('brick',BR,[(18.3,v,Z),(u,v,Z),(u,v,15.7),(18.3,v,15.7)],(0,sg,0));k.face('concrete',(118,110,104),[(18.3,v+sg*.14,15.62),(u+.15,v+sg*.14,15.62),(u+.15,v0,17.8),(18.3,v0,17.8)],(0,sg,1))
        if hero: k.bar('concrete',cap[1],(u+.05,v+sg*.1,15.6),(u+.05,v0,17.72),.2);k.box('granite',dk(GR,1.15),u-.1,u+.14,*sorted((v0+sg*1.22,v0+sg*1.74)),Z,14.9)
    if hero:
        W.put('concrete',(216,205,186),[(1.4,15.25),(2.1,15.25),(1.95,15.8),(1.55,15.8)],-.35);W.disc('concrete',(216,205,186),1.75,15.93,.13,-.34,8)
        k.box('granite',(150,144,138),u-.05,u+.75,v0-1.9,v0+1.9,Z,12.05);k.box('granite',(160,154,148),u-.05,u+.38,v0-1.6,v0+1.6,Z,12.2)
        for sg in(-1,1): k.ngon('granite',(120,112,106),(u+.45,v0+sg*1.55),.26,12.05,12.65,8,r1=.34,top=True);k.ngon('hedge',(120,140,80),(u+.45,v0+sg*1.55),.32,12.6,13.05,7,r1=.12,top=True)
    # low wings on both sides of the front
    for a,e in((6.6,9.2),(-8.6,-6.7)):
        l=e-a;W=wall((18.3,a),(18.3,e),(Z,17.35),[('o',l/2+(.1 if a>0 else -.1),14.9,.85,.85,'blind',{'d':.22,'c':DARK})]+arcs(l,16.55,4 if a>0 else 3,.5,.45));W.trim('concrete',ST,l/2,l,17.12,17.3,.05)
    W=wall((18.3,9.2),(13.7,9.2),(Z,17.35),[wn(2.3,13.6,.75,2.2)]+arcs(4.6,16.55,7,.5,.45));W.trim('concrete',ST,2.3,4.6,17.12,17.3,.05)
    if hero:
        for t in(-.6,.6): W.trim('concrete',ST,2.3+t,.35,15.1,15.35,.05)
    wall((13.7,9.2),(13.7,6.6),(Z,17.35));wall((13.7,-6.7),(13.7,-8.6),(Z,17.35),[('r',.95,12.1,.95,2.2,'door',{'d':.2,'c':(104,64,44)})])
    for a,e in(((18.0,6.6),(13.7,6.6)),((13.7,-6.7),(18.0,-6.7))): W=wall(a,e,(17,20.75),base=False);teeth(W,19.9,.2,3.9) # nave wall above the wings
    for sg,o in((1,9.5),(-1,-8.6)):
        i=sg*6.6;e=17.25 if sg>0 else 18.1;E0,E1=(18.6,13.4);z=20.05
        k.face('tile',TL,[(E0,o,e),(E1,o,e),(15.0,i,z),(17.0,i,z)],(0,sg,1));k.face('tile',dk(TL,1.06),[(E0,i,17.25),(E0,o,e),(17.0,i,z)],(1,0,.5));k.face('tile',dk(TL,.95),[(E1,i,17.25),(E1,o,e),(15.0,i,z)],(-1,0,.5))
        if hero: k.bar('tile',dk(TL,.85),(E0,o,e),(17.,i,z),.2);k.bar('tile',dk(TL,.85),(E1,o,e),(15.,i,z),.2)
    # ---- nave, chancel, arms ----
    k.gable('tile',TL,'u',-.1,6.6,2.5,17.85,20.7,27.2,ov=.3);k.gable('tile',TL,'u',-.25,6.3,-15.1,-10.0,20.7,27.1,ov=.3)
    k.gable('tile',TL,'v',-3.7,6.6,6.0,10.4,20.6,27.0,ov=.3);k.gable('tile',TL,'v',-3.7,6.6,-11.4,-6.0,20.6,27.0,ov=.3)
    W=wall((2.9,-6.7),(13.7,-6.7),(Z,20.75),[wn(x,14.5,1.15,4.1,sill=ST) for x in(5.35,8.9)]);teeth(W,19.9);w2=W
    W=wall((13.7,6.6),(2.9,6.6),(Z,20.75),[wn(x,14.5,1.15,4.1,sill=ST) for x in(1.9,5.45)]+[wn(8.6,14.5,1.15,4.1,sill=ST)]);teeth(W,19.9)
    if hero:
        for w,X in((w2,(5.35,8.9)),(W,(1.9,5.45,8.6))):
            for x in X: rays(w,x,18.0,.62,(0,PI/2,PI),.3,.3)
    for a,e,sg in(((-10.3,-11.8),(2.9,-11.8),-1),((2.9,10.8),(-10.3,10.8),1)): # the arms with their group of three windows
        q={'d':.45,'sill':(200,194,182)};O=[('r',6.6+t,14.2+.0,w,h,'win',{'d':.4,'ty':8,'fc':(66,64,66),'sill':(196,188,176)}) for t,w,h in((-1.95,1.15,4.4),(0,1.65,6.4),(1.95,1.15,4.4))]+bi(6.6,23.9)
        W=wall(a,e,gab(13.2,Z,20.6,27.0),O,thick=.5,cap=cap,zb=20);bif(W,6.6,23.9,6.9);rays(W,6.6,17.8,2.95,(0,PI/4,PI/2,3*PI/4,PI),.42,.7)
        if hero:
            r0,r1=2.95,3.3;A=np.linspace(0,PI,19);W.put('brick',BR2,[(6.6+r1*math.cos(t),17.8+r1*math.sin(t)) for t in A]+[(6.6+r0*math.cos(t),17.8+r0*math.sin(t)) for t in A[::-1]],.05)
    for a,e in(((2.9,-11.8),(2.9,-6.7)),((-10.3,-6.6),(-10.3,-11.8)),((-10.3,10.8),(-10.3,6.0)),((2.9,6.6),(2.9,10.8))): W=wall(a,e,(Z,20.65));teeth(W,19.8)
    # ---- the raised middle with its pyramid roof ----
    Q=[(-10.35,-6.7),(2.95,-6.7),(2.95,6.65),(-10.35,6.65)]
    for i in range(4):
        a,e=Q[i],Q[(i+1)%4];l=math.dist(a,e);X=[l/2+sg*(2.45+.84*j) for sg in(-1,1) for j in range(5)];W=wall(a,e,(20.3,27.4),[('r',x,25.75,.56,1.2,'win',{'d':.28,'ty':1,'fc':DARK}) for x in X],base=False)
        for sg in(-1,1):
            W.trim('concrete',ST,l/2+sg*4.13,4.6,25.35,25.5,.05,far=True)
            if hero:
                for j in range(5): W.trim('concrete',ST,l/2+sg*(2.45+.84*j),.5,25.5,25.72,.07)
                for j in range(6): W.trim('concrete',ST,l/2+sg*(2.03+.84*j),.2,26.45,26.62,.05)
        if hero:
            for j in range(22): W.trim('brick',BR2,.3+j*(l-.6)/21,.2,27.0,27.3,.12)
    T=(-3.7,0,37.75);E=[(-11.0,-7.3),(3.55,-7.3),(3.55,7.3),(-11.0,7.3)];zz=27.1
    for i in range(4):
        a,e=(*E[i],zz),(*E[(i+1)%4],zz);o=((e[1]-a[1]),-(e[0]-a[0]),9);k.face('tile',dk(TL,(1.,1.05,.95,1.05)[i]),[a,e,T],o)
        if hero:
            k.bar('tile',dk(TL,.8),a,T,.24);k.face('wood',(96,80,66),[a,e,(*Q[(i+1)%4],zz),(*Q[i],zz)],(0,0,-1))
            k.bar('copper',(96,100,98),a,e,.14)
    k.ngon('copper',(150,152,146),T[:2],.34,37.4,37.9,8,r1=.2);k.ngon('copper',(150,152,146),T[:2],.3,37.9,38.35,8,r1=.1,top=True)
    # ---- back: chancel gable, low sacristy with the rose ----
    L=12.6;W=k.wall('brick',BR,(-15.45,6.05),(-15.45,-6.55),gab(L,17.,20.7,27.1),bi(L/2,25.2) if hero else (),thick=.5,cap=cap,zb=20);bif(W,L/2,25.2,4.0)
    W.trim('brick',BR2,L/2,.9,23,28.3,.25)
    O=[('r',t,14.0,.62,1.9,'door',{'d':.2,'c':(70,56,48)}) for t in(4.35,8.6)]+[wn(t,14.6,.45,1.3) for t in(1.95,10.85)]
    y=[(0,Z),(L,Z),(L,17.2),(9.75,17.2),(9.75,21.2),(7.05,24.1),(7.05,24.5),(6.75,24.8),(6.15,24.8),(5.85,24.5),(5.85,24.1),(3.15,21.2),(3.15,17.2),(0,17.2)]
    W=wall((-18.5,6.0),(-18.5,-6.6),y,O,thick=.45,cap=cap,zb=17.3);W.disc('brick',BR2,6.45,18.8,1.12,.02,20 if hero else 8);X=6.45
    for a in range(8 if hero else 0): W.disc('concrete',(232,228,216),X+.72*math.cos(a*PI/4),18.8+.72*math.sin(a*PI/4),.25,.05,9)
    W.disc('concrete',(232,228,216),X,18.8,.3 if hero else .8,.05,9)
    if hero:
        for a in range(4): W.trim('concrete',ST,X+1.32*math.cos(a*PI/2),.3,18.65+1.32*math.sin(a*PI/2),18.95+1.32*math.sin(a*PI/2),.05)
        for t in(-.28,.28): W.put('wood',DARK,shape('r',X+t,21.7,.34,.8),.03)
        W.trim('concrete',ST,X,1.1,22.55,22.7,.05)
        for t in(1.95,10.85):
            for d in(-.36,.36): W.trim('concrete',ST,t+d,.22,15.2,15.5,.05)
            W.trim('concrete',ST,t,.8,14.35,14.58,.07)
    k.gable('tile',TL,'u',-.45,3.3,-18.05,-15.4,20.75,24.0,ov=.0)
    for sg,v in((1,6.25),(-1,-6.85)):
        i=2.85 if sg>0 else -3.75;k.face('tile',TL,[(-18.75,v,17.0),(-18.75,i,17.0),(-15.45,i,20.3),(-15.45,v,20.3)],(-1,0,1));k.face('brick',BR,[(-18.2,i,17.2),(-15.5,i,17.2),(-15.5,i,20.95),(-18.2,i,20.95)],(0,sg,0))
    W=wall((-18.5,-6.6),(-10.3,-6.6),[(0,Z),(8.2,Z),(8.2,20.75),(3.05,20.75),(3.05,20.6),(0,17.5)],[wn(2.15,14.5,.5,1.4),wn(6.55,14.4,1.15,4.1,sill=ST)]);teeth(W,19.9,3.3)
    W=wall((-10.3,6.05),(-18.5,6.05),[(0,Z),(8.2,Z),(8.2,17.5),(5.15,20.6),(5.15,20.75),(0,20.75)]);teeth(W,19.9,.3,4.9)
    # steps and landing at the two doors (ESTIMATED)
    k.box('granite',(168,162,154),-19.9,-18.5,-3.4,2.6,Z,13.95)
    if hero:
        for sg,v in((1,2.6),(-1,-3.4)):
            for i in range(6): a=v+sg*i*.32;k.box('granite',(162,156,148),-19.9,-18.5,*sorted((a,a+sg*.32)),Z,13.65-i*.3)
            k.bar('metal',(150,154,156),(-19.82,v,14.95),(-19.82,v+sg*1.9,13.1),.05);k.bar('metal',(150,154,156),(-19.82,v,13.95),(-19.82,v,14.95),.05);k.bar('metal',(150,154,156),(-19.82,v+sg*1.9,12.1),(-19.82,v+sg*1.9,13.1),.05)
        for z in(14.45,14.95): k.bar('metal',(150,154,156),(-19.82,-3.4,z),(-19.82,2.6,z),.05)
    # glass entrance of our time in the corner (seen from the air)
    FR=(206,208,204)
    for a,e in(((-10.25,9.6),(-17.6,9.6)),((-17.6,9.6),(-17.6,6.05))):
        l=math.dist(a,e);n=5 if l>5 else 3;p=(l-.2)/n
        if hero: W=k.wall('steel',FR,a,e,(Z,16.6),[('s',.1+(i+.5)*p,z,p-.1,h,'win',{'d':.08,'ty':3,'fc':FR}) for i in range(n) for z,h in((12.05,2.35),(14.5,1.65))])
        else: W=k.wall('glassroof',(96,110,118),a,e,(Z,16.2));W.put('cladding',FR,[(0,16.2),(l,16.2),(l,16.6),(0,16.6)],0)
    k.face('felt',(112,112,112),[(-17.75,6.05,16.6),(-10.3,6.05,16.6),(-10.3,9.75,16.6),(-17.75,9.75,16.6)])
    # ---- tower ----
    C=[(18.9,-14.1),(18.9,-8.6),(13.6,-8.6),(13.6,-14.1)];cu,cv=16.25,-11.35;ztop=41.75
    for i in range(4):
        a,e=C[i],C[(i+1)%4];l=math.dist(a,e);m=l/2;lo=Z+.01 if i==1 else Z;X=[m-.96,m,m+.96]
        O=[('r',x,37.1,.8,2.75,'hole',{'d':.5,'far':0}) for x in X]+[('r',m,32.3,1.25,2.95,'louvre',{'d':.3,'c':(70,62,58)})]+arcs(l,40.75,6,.72,.68)
        sl=(20.1,24.1,28.1) if i!=1 else (24.1,28.1);O+=[('s',m,z,.3,.8,'blind',{'d':.25,'c':DARK}) for z in sl]+([('s',m,16.8,.3,.8,'blind',{'d':.25,'c':DARK}),('r',m,14.75,.42,.95,'blind',{'d':.2,'c':DARK})] if lo==Z else [])
        if not hero: O=[('r',m,37.1,2.7,2.7,'louvre',{'fcol':DARK}),O[3]]
        W=wall(a,e,(lo,ztop),O)
        W.trim('concrete',ST,m,l+.1,18.0,18.3,.06,far=True);W.trim('granite',(112,104,100),m,l+.34,36.25,36.55,.17,far=True);W.trim('granite',(112,104,100),m,l+.2,36.0,36.25,.1);W.trim('granite',(112,104,100),m,l+.5,41.55,41.75,.25)
        if lo==Z: W.trim('brick',BR,m,l+.28,Z,14.1,.14);W.trim('granite',GR,m,l+.34,14.1,14.28,.17);W.trim('granite',GR,m,l+.4,Z,12.6,.2)
        W.clock(m,34.62,.52,o=-.02,rim=(70,66,62))
        if not hero: continue
        for t in(-.92,.92): W.trim('concrete',ST,m+t,.48,34.45,34.78,.06)
        if lo==Z: W.trim('concrete',ST,m,.66,14.5,14.72,.06);[W.trim('concrete',ST,m+t,.2,15.35,15.6,.06) for t in(-.33,.33)]
        for sg in(-1,1):
            for j in range(4): W.trim('brick',dk(BR,.96),m+sg*(l/2-.1-j*.27),.15,36.55,39.1,.09)
            W.trim('brick',BR2,m+sg*(l/2-.5),1.05,39.1,39.3,.12)
            q=W.pt(m+sg*.48,0,-.14)[:2];k.ngon('granite',(190,182,172),q,.1,37.45,39.15,8);k.ngon('granite',(206,198,184),q,.1,39.15,39.45,8,r1=.21,top=True);k.ngon('granite',(150,142,134),q,.19,37.1,37.45,8,r1=.12)
        for z in(37.55,37.95): W.trim('metal',(60,62,62),m,2.7,z,z+.05,-.3,.05)
        for j in range(13): W.trim('metal',(60,62,62),m-1.3+j*.217,.03,37.1,37.95,-.31,.03)
        o=W.o*.5;k.wall('brick',dk(BR2,.7),(e[0]-o[0],e[1]-o[1]),(a[0]-o[0],a[1]-o[1]),(36.6,41.6),[('r',l-x,37.1,.8,2.75,'hole',{'d':.01}) for x in X])
        W.trim('brick',BR2,m,2.9,36.95,37.1,.08)
    if hero:
        k.face('concrete',(120,112,104),[(*q,36.75) for q in C]);k.face('wood',(90,70,56),[(*q,41.4) for q in C],(0,0,-1))
        k.ngon('metal',(92,88,66),(cu,cv),.78,37.9,38.3,12,r1=.6);k.ngon('metal',(92,88,66),(cu,cv),.6,38.3,39.1,12,r1=.42);k.ngon('metal',(92,88,66),(cu,cv),.42,39.1,39.35,12,r1=.1);k.bar('wood',(96,74,56),(cu-2.3,cv,39.5),(cu+2.3,cv,39.5),.25)
    lv=[(3.1,41.7),(2.72,42.55),(2.33,43.9),(.12,54.7)]
    for i in range(4):
        e0=[(1,-1),(1,1),(-1,1),(-1,-1)];p,q=e0[i],e0[(i+1)%4];o=((p[0]+q[0])/2,(p[1]+q[1])/2,.3);g=lambda a,r,z:(cu+a[0]*r*.97,cv+a[1]*r,z)
        for (r0,z0),(r1,z1) in zip(lv,lv[1:]):
            k.face('copper',dk(CU,(1.,.97,1.03,1.)[i]),[g(p,r0,z0),g(q,r0,z0),g(q,r1,z1),g(p,r1,z1)],o)
            if hero:
                k.bar('copper',dk(CU,.86),g(p,r0,z0),g(p,r1,z1),.12)
                for j in range(1,8):
                    t=j/8;w=lambda r:tuple(p[n]+(q[n]-p[n])*t for n in(0,1));z2=z1 if r1>1 else z0+(z1-z0)*(1-.0)*(.55 if j%2 else .9);rr=r0+(r1-r0)*(z2-z0)/(z1-z0)
                    k.bar('copper',dk(CU,.9),g(w(0),r0,z0+.02),g(w(0),rr,z2+.02),.055)
        if hero: k.face('wood',(96,80,66),[g(p,3.1,41.7),g(q,3.1,41.7),g(q,2.5,41.7),g(p,2.5,41.7)],(0,0,-1))
    k.ngon('copper',dk(CU,.8),(cu,cv),.2,54.5,54.95,8,r1=.26);k.ngon('copper',dk(CU,.8),(cu,cv),.26,54.95,55.3,8,r1=.06,top=True)
    if hero:
        k.bar('metal',(50,52,50),(cu,cv,55.2),(cu,cv,56.6),.07);k.bar('metal',(50,52,50),(cu-.02,cv-.42,56.1),(cu-.02,cv+.42,56.1),.07)
# ---------- the sea horse ----------
BZ=(98,106,92);BL=(108,112,92)
class Sculpt:
    """soft shapes in a local frame: a forward, l to its left, z above the water"""
    def __init__(k,M,c,head,z,mat,n,fat=1.): k.M=M;k.c=np.array(c,float);k.A=np.array([math.cos(head),math.sin(head)]);k.L=np.array([-k.A[1],k.A[0]]);k.z=z;k.mat=mat;k.n=n;k.fat=fat
    def w(k,P): P=np.asarray(P,float).reshape(-1,3);return np.c_[k.c+P[:,:1]*k.A+P[:,1:2]*k.L,k.z+P[:,2]]
    def mesh(k,P,F,col): k.M.add(k.mat,k.w(P),F,np.asarray(P,float)[:,:2],col)
    def limb(k,S,col=BZ,n=None,sub=3,up=(0,1,0),wave=None):
        """tube through stations (a,l,z, half thickness in the plane, half width across), smoothed"""
        n=n or k.n;S=np.array(S,float);m=len(S)
        if sub>1 and m>2: # Catmull-Rom between the stations
            E=np.vstack([2*S[0]-S[1],S,2*S[-1]-S[-2]]);R=[]
            for i in range(1,m):
                for t in np.arange(sub)/sub: a,b,c,d=E[i-1:i+3];R.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
            S=np.array(R+[S[-1]])
        C=S[:,:3];T=np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);V=np.array(up,float);P=[];m=len(S)
        for i in range(m):
            e=V-T[i]*(V@T[i]);e/=np.linalg.norm(e);f=np.cross(T[i],e);r=S[i,3:5]*k.fat
            for j in range(n): a=2*math.pi*j/n;q=1 if wave is None else wave(i/(m-1),a);P.append(C[i]+(f*math.cos(a)*max(r[0],.004)+e*math.sin(a)*max(r[1],.004))*q)
        F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n) for i in range(m-1) for j in range(n)]+[(i*n+j,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(m-1) for j in range(n)]
        P+=[C[0],C[-1]];F+=[(m*n,(j+1)%n,j) for j in range(n)]+[(m*n+1,(m-1)*n+j,(m-1)*n+(j+1)%n) for j in range(n)]
        P=np.array(P);F=np.array(F);a,b,c=P[F[:,0]],P[F[:,1]],P[F[:,2]]
        if (np.cross(b-a,c-a)*((a+b+c)/3-P.mean(0))).sum()<0: F=F[:,::-1]
        k.mesh(P,F,col)
    def fan(k,o,tips,th=.05,col=BZ,rib=.045,dip=.1,out=(0,1,0)):
        """fin: ribs from the root o to the tips with webs between them, both sides"""
        o=np.array(o,float);T=np.array(tips,float);N=np.array(out,float)*th;R=[]
        for i,t in enumerate(T):
            R.append((t,1))
            if i<len(T)-1: q=(t+T[i+1])/2;R.append((q+(o-q)*dip,0))
        for sg in(1,-1):
            P=[o+N*sg]+[q+N*sg*(.55 if r else -.1) for q,r in R]+[o+(q-o)*.5+N*sg*(1.15 if r else .25) for q,r in R];m=len(R);F=[]
            for i in range(m-1): F+=[(0,m+1+i,m+2+i),(m+1+i,1+i,2+i),(m+1+i,2+i,m+2+i)]
            P=np.array(P);F=np.array(F);a,b,c=P[F[:,0]],P[F[:,1]],P[F[:,2]]
            if (np.cross(b-a,c-a)@N).sum()*sg<0: F=F[:,::-1]
            k.mesh(P,F,col)
        q=[a for a,_ in R]
        for a,b in zip(q,q[1:]): # thin edge
            P=np.array([a+N*.5,b+N*.5,b-N*.5,a-N*.5]);f=[(0,1,2),(0,2,3)];nn=np.cross(P[1]-P[0],P[2]-P[0]);k.mesh(P,f if nn@((a+b)/2-o)>0 else [t[::-1] for t in f],col)
def seahorse(k,near=True):
    s=-1 # the rider sits on its right side
    fin=[(-1.95,0,1.5),(-2.22,.02,1.24),(-2.44,.03,.95),(-2.56,.03,.64),(-2.6,.03,.33),(-2.58,.02,0),(-2.5,0,-.3)]
    k.limb([(-2.0,0,-.02,.12,.07),(-1.5,0,.12,.26,.17),(-.95,0,.2,.34,.33),(-.35,0,.42,.47,.44),(.12,0,.85,.58,.5),(.28,0,1.32,.58,.5),(.1,0,1.78,.47,.37),(-.1,0,2.2,.38,.27),(-.2,0,2.52,.34,.24),(-.2,0,2.8,.22,.19)],sub=3 if near else 1,n=k.n+4 if near else k.n)
    k.limb([(-.44,0,2.78,.16,.16),(-.16,0,2.7,.36,.25),(.14,0,2.62,.32,.2),(.4,0,2.64,.19,.145),(.62,0,2.63,.15,.14),(.78,0,2.6,.165,.165),(.9,0,2.54,.1,.12)],sub=2 if near else 1) # head and upper jaw
    k.fan((-1.3,0,.22),fin if near else fin[::3],.09 if near else .02)
    for l,K,H in((.3,(1.22,1.62),(1.78,.86)),(-.3,(1.02,1.42),(1.22,.62))): # raised forelegs
        k.limb([(.2,l*.8,1.12,.36,.2),(.58,l*1.02,1.3,.27,.17),(K[0]*.55+.3,l*1.08,K[1]*.55+.64,.17,.135),(K[0],l*1.1,K[1],.15,.13),(K[0]*.68+H[0]*.32+.02,l*1.1,K[1]*.68+H[1]*.32+.01,.105,.095),(K[0]*.35+H[0]*.65,l*1.1,K[1]*.35+H[1]*.65+.03,.075,.075),(H[0]-.06,l*1.1,H[1]+.14,.1,.105)],sub=3 if near else 1,col=BL)
        if not near: continue
        d=np.array([H[0]-K[0],0,H[1]-K[1]]);d/=np.linalg.norm(d);p=np.array([H[0]-.08,l*1.1,H[1]+.17]);k.limb([(*p,.1,.1),(*(p+d*.12),.13,.135),(*(p+d*.27),.17,.17),(*(p+d*.3),.16,.16)],sub=1,col=BL)
        q=np.array([K[0]-.02,l*1.1,K[1]-.05]);b=np.array([-d[2],0,d[0]])*(-1 if -d[2]>0 else 1) # webbed fin behind the shin
        o=q+d*.28;k.fan(o,[o+d*t+b*r+np.array([0,l*.25*u,0]) for t,r,u in((-.3,.3,.3),(-.12,.42,.6),(.1,.46,.8),(.3,.4,.6),(.44,.24,.3))],.03,BL,dip=.14)
    if not near:
        k.limb([(-.25,s*.5,.9,.17,.17),(-.48,s*.5,1.3,.15,.18),(-.62,s*.5,1.66,.12,.12)],sub=1);return
    # lower jaw, cheeks, eyes, nostrils, ears, crest along the neck
    k.limb([(-.12,0,2.46,.2,.2),(.16,0,2.33,.15,.13),(.42,0,2.2,.085,.1),(.58,0,2.13,.085,.1),(.66,0,2.14,.05,.07)],sub=2)
    for l in(1,-1):
        k.limb([(-.16,l*.15,2.5,.05,.03),(-.1,l*.19,2.53,.17,.06),(.02,l*.17,2.56,.05,.03)],sub=2,n=8);k.limb([(.06,l*.17,2.76,.03,.02),(.11,l*.185,2.76,.055,.045),(.17,l*.165,2.75,.03,.02)],sub=1,n=7,col=dk(BZ,.7))
        k.limb([(.7,l*.1,2.66,.03,.02),(.77,l*.12,2.66,.055,.04),(.83,l*.09,2.63,.03,.02)],sub=1,n=7,col=dk(BZ,.75));k.limb([(-.3,l*.13,2.84,.07,.05),(-.36,l*.18,3.0,.055,.035),(-.38,l*.2,3.14,.01,.01)],sub=1,n=6)
    cr=[(.02,2.9,3.06),(-.2,2.92,3.2),(-.42,2.86,3.12),(-.52,2.66,2.9),(-.5,2.42,2.58),(-.47,2.16,2.28),(-.44,1.9,2.0)]
    for i,(a,z0,z1) in enumerate(cr): d=np.array([(a+.05)*.5-.12,0,z1-z0]);k.limb([(a+.06,0,z0-.1,.1,.05),(a+d[0]*.5,0,z0+(z1-z0)*.6,.06,.03),(a+d[0],0,z1,.01,.01)],sub=1,n=6)
    # fins on the flanks and scales along the back
    for l in(1,-1): o=np.array([-.05,l*.42,.72]);k.fan(o,[o+np.array(q)*(1,l,1) for q in((-.3,.16,.5),(-.52,.22,.36),(-.66,.24,.14),(-.66,.2,-.08),(-.52,.12,-.24))],.03,BZ,out=(0,1,0),dip=.16)
    for i in range(9):
        a=-1.75+i*.17
        for l in(1,-1): z=.26+.02*i+max(0,i-5)*.05;k.limb([(a-.07,l*(.13+.032*i),z,.02,.02),(a,l*(.16+.032*i),z+.03,.055,.05),(a+.07,l*(.14+.033*i),z,.02,.02)],sub=1,n=6,col=dk(BZ,.9))
    # the mermaid: a plain robed figure with long hair and a fish tail laid along the horse's side
    y=s*.56
    k.limb([(-.16,y,.78,.2,.2),(-.3,y,1.02,.185,.2),(-.42,y*.98,1.24,.15,.185),(-.5,y*.96,1.44,.14,.2),(-.55,y*.95,1.56,.09,.13),(-.58,y*.94,1.66,.055,.06)],col=BL,wave=lambda t,a:1+.05*math.sin(6*a)*(1-t))
    k.limb([(-.6,y*.94,1.64,.05,.05),(-.58,y*.94,1.73,.105,.095),(-.58,y*.94,1.83,.115,.105),(-.6,y*.94,1.93,.07,.07),(-.61,y*.94,1.96,.01,.01)],sub=2,col=BL,n=10)
    k.limb([(-.56,y*.94,1.99,.05,.06),(-.68,y*.94,1.93,.1,.12),(-.74,y*.94,1.74,.1,.135),(-.74,y*.95,1.5,.07,.12),(-.68,y*.97,1.26,.03,.06)],col=dk(BZ,.82),wave=lambda t,a:1+.07*math.sin(5*a+9*t))
    k.limb([(-.5,y*.72,1.5,.07,.07),(-.3,y*.62,1.52,.055,.055),(-.05,y*.68,1.66,.045,.045),(.06,y*.72,1.74,.04,.05)],col=BL,n=8);k.limb([(-.52,y*1.25,1.5,.07,.07),(-.46,y*1.42,1.24,.055,.055),(-.28,y*1.42,1.02,.045,.045),(-.14,y*1.34,.96,.04,.05)],col=BL,n=8)
    k.limb([(-.2,y,.86,.2,.21),(.06,y*1.08,.98,.19,.18),(.34,y*1.12,1.0,.16,.15),(.54,y*1.14,.82,.12,.115),(.56,y*1.2,.56,.085,.08),(.46,y*1.3,.34,.06,.05)],col=BZ,wave=lambda t,a:1+.04*math.sin(26*t)*math.cos(4*a))
    o=np.array([.47,y*1.28,.38]);k.fan(o,[o+np.array(q) for q in((.3,-.06,.06),(.36,-.06,-.1),(.24,-.05,-.26),(.02,-.04,-.2),(-.16,-.04,-.34),(-.34,-.05,-.24),(-.34,-.04,-.06))],.03,BZ,dip=.12)
LOC=lambda P:[(296+a*.60475545-b*.79641123,-586+a*.79641123+b*.60475545) for a,b in P]
def surf(osm):
    """paving round the church, seen from the air: asphalt at the front and in the corner by the tower, gravel at the back"""
    if not any(o['id']==ANSGAR for o in osm): return []
    return [('asphalt2',Polygon(LOC([(2.5,-6),(2.5,-13.6),(13,-16.6),(25,-14.8),(28.6,-7.5),(27.8,-2),(28,5),(26.5,11),(22,15),(13,10.5),(13,-6)]))),('gravel',Polygon(LOC([(-10,-6),(-10.2,-13.4),(-21.5,-12.6),(-21.5,21.5),(-5,21.5),(-3.4,10.6),(-10,10.6)])))]
def extra(P,near,far):
    # the height model smears the tower into a "tree" between tower and nave; the aerial photos show two parked cars there
    T=Polygon(LOC([(8,-7),(14,-7),(14,-15),(20,-15),(20,-17),(8,-17)]))
    if T.intersects(AREA):
        L=P.I.get('tree',[]);bad=[q for q in L if T.contains(Point(q[0],-q[2]))]
        if bad: L[:]=[q for q in L if q not in bad];P.solid[:]=[g for g in P.solid if not(g.area<1 and T.contains(g.centroid))];print('ansgar: false trees taken away',len(bad))
    from surfaces import tkey
    o=[q for q in P.osm if q['id']==HORSE]
    if not o: return
    c=(533.55,-454.75);h=math.atan2(-.96,-3.77);t=tkey(c) # middle and heading measured between tail fin and hooves
    if t not in near: return
    d=lambda x,n:math.hypot(x-o[0]['p'][0],n-o[0]['p'][1]);S=P.I.get('statue',[]);n=len(S);S[:]=[q for q in S if d(q[0],-q[2])>9];P.solid[:]=[g for g in P.solid if not(g.area<3 and d(*g.centroid.coords[0])<9 and g.distance(Point(c))<2.5)]
    z=next((float(l.z) for (p,_),l in zip(P.g.waterlv,P.g.wl) if p.buffer(1).contains(Point(c)) and l.t is None),None)
    if z is None:
        z=next((float(np.ravel(l(np.array([c[0]]),np.array([c[1]])))[0]) for (p,_),l in zip(P.g.waterlv,P.g.wl) if p.buffer(1).contains(Point(c))),5.47)
    M=near[t];a=M.tris();seahorse(Sculpt(M,c,h,z,'metal',12));b=M.tris();F=far[t];e=F.tris();seahorse(Sculpt(F,c,h,z,'copper',5,.72),False);P.solid.append(LineString([(c[0]+math.cos(h)*r,c[1]+math.sin(h)*r) for r in(-2.2,1.2)]).buffer(.5))
    print('sea horse: triangles',b-a,'far',F.tris()-e,'water',round(z,2),'statues taken away',n-len(S))
CUSTOM={ANSGAR:church}
