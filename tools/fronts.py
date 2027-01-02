"""Hand-made shop fronts along the pedestrian streets. data/facts/shops.json gives every shop its stretch of wall (two points, left to right seen
from the street), sign, colours, windows, door, awning and goods. Looks come from pictures or the chain's usual front; the rest is ESTIMATED.
Shops that the map data still places in these streets are left out: the list decides who is there."""
import os,json,math,numpy as np
from landmarks import bx,trim
from common import ROOT,dtm
from facts import lift
F=os.path.join(ROOT,'data','facts','shops.json')
SHOP,DOOR,GDOOR=4,5,6
# what the window shows: number of the drawing in web/js/materials.js
GOODS=dict(clothes=0,food=1,goods=2,clean=3,empty=5,tables=6,shoes=7,books=8,jewelry=9,bright=10,bar=11)
def hexc(c,d=None):
    if not c: return d
    c=c.lstrip('#');return tuple(int(c[i:i+2],16) for i in(0,2,4))
dk=lambda c,k: tuple(max(0,min(255,v*k)) for v in c)
class Fronts:
    def __init__(s):
        s.L=[];s.zone=None;s.used=set();s.out=[]
        if not os.path.exists(F): return
        D=json.load(open(F,encoding='utf8'));s.zone=D['zone']
        for i,e in enumerate(D['shops']):
            for k,(p,q) in enumerate(e['at']): s.L.append((np.array(p,float),np.array(q,float),e,k,i))
    def drop(s,p): # shop of the map data inside the streets that the list covers
        return bool(s.zone) and any(math.hypot(p[0]-q[0],p[1]-q[1])<q[2] for q in s.zone)
    def find(s,a,d,n,L):
        """stretches of this wall that belong to a shop: [(from,to,shop,part)]"""
        r=[]
        for p,q,e,k,i in s.L:
            m=(p+q)/2
            if abs((m-a)@n)>.7 or not(-.3<(m-a)@d<L+.3): continue
            u=q-p
            if abs(u@n)>.35*np.linalg.norm(u): continue
            x0,x1=sorted(((p-a)@d,(q-a)@d));x0=max(x0,0);x1=min(x1,L)
            if x1-x0>1.3: r.append((x0,x1,e,k));s.used.add(i)
        r.sort(key=lambda v:v[0])
        for i in range(1,len(r)):
            if r[i][0]<r[i-1][1]: r[i]=(r[i-1][1],*r[i][1:])
        return [v for v in r if v[1]-v[0]>1.2]
    def ground(s,B,b,M,R,segs,q,pt,a,d,n,L,G,f1,gz,mat,col,holes):
        """ground floor of a wall, from street level G to f1; every shop stands on the ground in front of itself"""
        x=0
        for (x0,x1,e,k),(g,lo) in zip(segs,s.levels(a,d,n,segs,G)):
            q(x,x0,G+.02,f1);g=min(g,f1-2.55) if f1-2.55>G else G;q(x0,x1,G+.02,g+.02);s.one(B,b,M,R,x0,x1,e,k,q,pt,a,d,n,L,g,f1,lo,mat,col,holes);x=x1
        q(x,L,G+.02,f1)
    def levels(s,a,d,n,segs,G):
        """(floor, lowest ground) for each shop: on a slope the floor lies a little above the middle, never more than .12 below the upper end"""
        o=[]
        for x0,x1,_,_ in segs:
            z=dtm(*np.array([a+d*x+n*v for x in np.linspace(x0+.2,x1-.2,5) for v in(.3,.8)]).T)+.1;o.append((max(G,float(z.max())-.12 if z.max()-z.min()>.3 else float(z.max())+.01),float(z.min())-.1))
        return o
    def one(s,B,b,M,R,x0,x1,e,part,q,pt,a,d,n,L,G,f1,gz,mat,col,holes):
        W=x1-x0;full=e.get('full',b.style in('m70','new','func'));empty=e.get('state')=='empty'
        fc=hexc(e.get('frame'),(40,42,44) if full else (232,229,220));gc=hexc(e.get('ground_col'));gc=gc and lift(gc,.78);gm=e.get('ground_mat') or ('plaster' if gc else mat);gcol=gc or col
        H=f1-G;bh=min(.72 if W>8 else .6,max(.3,H*.17));yt=G+min(H-bh-.16,e.get('top',3.05));sill=e.get('sill');sill=(.18 if full else .45) if sill is None else max(.08,min(sill,1.1));sill=min(sill,yt-G-1.6)
        side=min(.3 if full else .42,W*.12);gap=.1 if full else .5
        # slots from left to right: door and windows
        door=e.get('door') if not part else None
        if not part and not door: door='middle' if W>7 else 'right' if int(x0*7+x1)%2 else 'left'
        dw=0 if part else 1.9 if W>10 and full else 1.15 if W>3.6 else .98
        room=W-2*side-(dw+gap if dw else 0);nw=e.get('panes') or max(1,round(room/(2.5 if full else 2.1)));nw=int(max(1,min(nw,room//.75))) if room>.7 else 0
        ww=(room-gap*(nw-1))/nw if nw else 0
        while nw and ww>3.4: nw+=1;ww=(room-gap*(nw-1))/nw
        S=[('w',ww)]*nw
        if dw: S.insert({'left':0,'right':nw}.get(door,(nw+1)//2 if not door=='corner' else (0 if x0<1 else nw)),('d',dw))
        kind=GOODS.get(e.get('goods_kind'),2);kind=5 if empty else kind;sr=((e.get('seed') or abs(hash((round(x0*10),round(float(a[0])*10)))))*.6180339)%1;rc=.22 if full else .28
        wall=lambda u0,u1,v0,v1: q(u0,u1,v0,v1,gm,gcol)
        X=x0;xs=[];u=x0+side
        for t,w in S: xs.append((t,u,u+w));u+=w+gap
        wall(x0,x1,yt,f1)
        for i,(t,u0,u1) in enumerate(xs):
            y0=G+(.04 if t=='d' else sill);dtop=yt if full or yt-G<2.5 else min(yt,G+2.75)
            if u0-X>.02:
                if full and i: trim(M,'frame',a+d*(X+u0)/2-n*rc,d,n,u0-X+.02,rc*.55,G+.02,yt,fc,False)
                else: wall(X,u0,G+.02,yt)
            if y0>G+.021: (q(u0,u1,G+.02,y0,'frame',fc) if full and t=='w' else wall(u0,u1,G+.02,y0))
            y1=dtop if t=='d' else yt
            if y1<yt-.02: wall(u0,u1,y1,yt)
            if not full: B.reveal(M,pt,gm,dk(gcol,.9),u0,u1,y0,y1,rc)
            c=(u0+u1)/2;th=min(y1-y0,2.35) if t=='d' else y1-y0
            B.addwin(a+d*c-n*(rc-.02),y0,n,u1-u0,th,GDOOR if t=='d' else SHOP,hexc(e.get('door_col'),fc) if t=='d' else fc,b.id,(4 if t=='d' and not empty else kind,sr))
            if t=='d' and y1-y0-th>.25: B.addwin(a+d*c-n*(rc-.02),y0+th,n,u1-u0,y1-y0-th,SHOP,fc,b.id,(kind if kind in(5,6) else 3,sr))
            holes.append((u0,u1,y0,y1,0,GDOOR if t=='d' else SHOP));X=u1
            if t=='d': bx(M,'granite',a+d*c+n*.02,d,n,u1-u0+.1,.5,gz-.3,max(y0,gz+.05),(176,172,164))
            elif not full and sill>.3: trim(M,'granite',a+d*c+n*.03,d,n,u1-u0+.1,.12,y0-.06,y0,(196,192,184))
        if x1-X>.02: wall(X,x1,G+.02,yt)
        if full: # one wide opening: edge returns once
            B.reveal(M,pt,gm,dk(gcol,.9),x0+side,x1-side,G+.04,yt,rc)
        if gc and not full: # painted ground floor ends in a ledge
            trim(M,'plaster',a+d*(x0+x1)/2+n*.03,d,n,W,.08,f1-.07,f1,dk(gcol,1.04),False)
        # ---------- sign
        sg=e.get('sign') or {};on=sg.get('on') or 'wall';tx=sg.get('text') or '';zb=yt+.09;zh=min(bh,f1-.03-zb);bc=hexc(sg.get('board'));mid=(x0+x1)/2
        if zh<.24: zb=yt-.02;zh=max(.24,f1-.02-zb)
        if sg.get('where')=='over door' and dw: mid=next((u0+u1)/2 for t,u0,u1 in xs if t=='d')
        cap=zh*(.62 if on in('board','lightbox') else .74);fo=sg.get('font') or 'sans';tw=cap*(.62 if fo in('thin','script','hand') else .8 if fo=='bold' else .72)*max(3,len(tx))+.1;tw=min(tw,W-.35);mid=min(max(mid,x0+tw/2+.1),x1-tw/2-.1)
        o=.03
        if on in('board','lightbox') and bc:
            bw=min(W-.06,tw+.7) if sg.get('where') in('centre','over door') or on=='lightbox' and W>8 else W-.06;dp=.18 if on=='lightbox' else .09
            trim(M,'metal',a+d*(mid if bw<W-.1 else (x0+x1)/2),d,n,bw,dp,zb,zb+zh,bc);o=dp+.01
        elif full and not gc and mat!='plaster': trim(M,'metal',a+d*(x0+x1)/2,d,n,W-.06,.05,yt,yt+.08,dk(fc,.9))
        if tx and not empty:
            if on!='glass': # letters nobody can read on their own wall: the other shade
                lum=lambda c:.3*c[0]+.59*c[1]+.11*c[2];bg=bc if bc and on in('board','lightbox') else gc or col;lc=hexc(sg.get('col'),(244,242,234) if bc and sum(bc)<400 else (29,31,33));k=.62 if (gm if not bc else '')=='brick' else .85
                if abs(lum(lc)-lum(bg)*k)<48: sg={**sg,'col':'#f4f2ea' if lum(bg)*k<135 else '#1d1f21'}
            lit=1 if on=='lightbox' else .8 if sg.get('lit',full) else 0
            if on=='glass': w=[(u0,u1) for t,u0,u1 in xs if t=='w'];u0,u1=max(w,key=lambda v:v[1]-v[0]) if w else (x0,x1);mid=(u0+u1)/2;tw=min(tw,u1-u0-.3);B.signs.append([*(a+d*mid-n*(rc-.1)),yt-.3-cap,*n,tw,cap,tx,0,dict(f=fo,c=sg.get('col') or '#f4f2ea',r=0)])
            else: B.signs.append([*(a+d*mid+n*o),zb+(zh-cap)/2,*n,tw,cap,tx,lit,dict(f=fo,c=sg.get('col') or ('#f4f2ea' if bc and sum(bc)<400 else '#1d1f21'),r=0 if on=='lightbox' or sg.get('flat') else 1,**({'s':sg['sub']} if sg.get('sub') and cap>.26 else {}))])
        # ---------- sign that sticks out
        bl=e.get('blade')
        if bl and not empty and not part:
            sh=bl.get('shape') or 'square';bw,bhh={'tall':(.5,1.5),'wide':(1.0,.45),'round':(.72,.72)}.get(sh,(.7,.7));z=max(zb+zh+.12,gz+2.75);X=x0+.45 if e.get('blade_at','left')=='left' else x1-.45;q0=a+d*X;bc2=hexc(bl.get('col'),(34,36,38))
            for zz in(z+bhh*.2,z+bhh*.85): bx(M,'metal',q0+n*.09,n,d,.2,.03,zz-.015,zz+.015,(40,42,44))
            c=q0+n*(.18+bw/2)
            if sh=='round':
                for sgn in(1,-1):
                    P=[(*(c+d*.05*sgn),z+bhh/2)];k=18
                    for i in range(k): t=i*2*math.pi/k;P.append((*(c+d*.05*sgn+n*math.cos(t)*bw/2),z+bhh/2+math.sin(t)*bhh/2))
                    f=[(0,1+i,1+(i+1)%k) for i in range(k)];nn=np.cross(np.array(P[2])-P[1],np.array(P[0])-P[1]) if 0 else None
                    u=np.cross(np.array(P[1])-P[0],np.array(P[2])-P[0])[:2]@d*sgn
                    M.add('metal',P,f if u>0 else [t[::-1] for t in f],np.zeros((k+1,2)),bc2)
            else: bx(M,'metal',c,n,d,bw,.1,z,z+bhh,bc2,True)
            t=bl.get('text') or tx
            for sgn in(1,-1):
                vt=sh=='tall' and len(t)>3;B.signs.append([*(c+d*.058*sgn),z+bhh*(.05 if vt else .2 if len(t)>2 else .12),*(d*sgn),bw*.84,bhh*(.9 if vt else .6 if len(t)>2 else .76),t,.8,dict(f=fo,c=bl.get('tcol') or '#f4f2ea',r=0,**({'v':1} if vt else {}))])
        # ---------- awning
        aw=e.get('awning')
        if aw and not empty:
            ac=hexc(aw.get('col'),(60,62,64));z1=yt+.02;dz=min(.55,z1-.2-(gz+2.12));pj=1.25
            if dz>.12:
                for t,u0,u1 in (xs if not full else [('w',x0+side,x1-side)]):
                    if t=='d' and not full: continue
                    u0-=.1;u1+=.1;A=pt(u0,z1-dz,pj);C=pt(u1,z1-dz,pj);D=pt(u1,z1,.1);E=pt(u0,z1,.1)
                    M.quad('fabric',A,C,D,E,ac);M.quad('fabric',C,A,E,D,dk(ac,.6));A2=pt(u0,z1-dz-.18,pj+.005);C2=pt(u1,z1-dz-.18,pj+.005);M.quad('fabric',A2,C2,C,A,ac);M.quad('fabric',C2,A2,A,C,dk(ac,.6))
                    if aw.get('text'): w=min(u1-u0-.3,len(aw['text'])*.13);B.signs.append([*(a+d*(u0+u1)/2+n*(pj+.01)),z1-dz-.155,*n,w,.13,aw['text'],0,dict(f=fo,c=aw.get('tcol') or ('#f4f2ea' if sum(ac)<430 else '#22262a'),r=0)])
        # ---------- things in front, close to the wall
        if empty or part: return
        out=e.get('outside') or [];w=[(u0,u1) for t,u0,u1 in xs if t=='w' and u1-u0>1.2]
        gy=lambda p: float(B.g.h([p[0]],[p[1]],True)[0]) if hasattr(B.g,'h') else gz
        if any('rack' in v for v in out):
            for j,(u0,u1) in enumerate(w[::2][:3]):
                l=min(1.5,u1-u0-.2);c=a+d*(u0+u1)/2+n*.75;g=gy(c)
                for sgn in(-1,1): bx(M,'metal',c+d*sgn*l/2,d,n,.03,.03,g,g+1.4,(150,152,154));bx(M,'metal',c+d*sgn*l/2,n,d,.5,.03,g+.05,g+.08,(150,152,154))
                bx(M,'metal',c,d,n,l,.03,g+1.38,g+1.41,(150,152,154));m=int(l/.11)
                for i in range(m):
                    h=R.uniform(.62,.95);cc=R.choice([(60,66,80),(190,182,168),(120,70,62),(88,98,84),(40,42,46),(206,200,190),(150,130,104)]);bx(M,'fabric',c+d*(-l/2+(i+.5)*l/m),n,d,.42,.055,g+1.36-h,g+1.36,cc)
        if 'A-board' in out or 'a-board' in out:
            c=a+d*(x0+.5 if door!='left' else x1-.5)+n*.95;g=gy(c)
            for sgn in(1,-1):
                u=lambda p,o,z: (*(c+n*p+d*o*sgn),z);M.quad('wood',u(-.3*sgn,.24,g),u(.3*sgn,.24,g),u(.3*sgn,.04,g+1.05),u(-.3*sgn,.04,g+1.05),(52,42,36));M.quad('metal',u(-.25*sgn,.235,g+.12),u(.25*sgn,.235,g+.12),u(.25*sgn,.06,g+.99),u(-.25*sgn,.06,g+.99),(30,32,33))
                if tx: B.signs.append([*(c+d*.16*sgn),g+.62,*(d*sgn),.42,.16,tx[:14],0,dict(f='hand',c='#e9e6da',r=0)])
        if 'flag' in out:
            p=a+d*(x1-.3)+n*.05;z=min(f1+.3,gz+3.6);bx(M,'metal',p+n*.5,n,d,1.0,.03,z+.9,z+.93,(210,210,208));A=(*(p+n*.15),z);C=(*(p+n*.85),z);D_=(*(p+n*.85),z+.9);E=(*(p+n*.15),z+.9);cc=hexc(sg.get('board'),(200,40,40));M.quad('fabric',A,C,D_,E,cc);M.quad('fabric',C,A,E,D_,cc)
