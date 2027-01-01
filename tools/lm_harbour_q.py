"""Things on the harbour quays: crane, painted wall, containers, play and sport, rails, lamps, planting. Called from lm_harbour.extra. Places without a map object are ESTIMATED."""
from lm_harbour import *
BLUE=(108,158,172);PALE=(206,214,214)
def crane(C):
    """the old slewing crane on Byens Oe (map node 232,1223), pale blue on a four-legged portal"""
    c=V(232.5,1223);F,N=C.F(c),C.N(c);a=.35;u,v=ax(a);z=C.z(c);B='frame'
    for s in(-1,1):
        for t in(-1,1):
            q=c+u*s*4.4+v*t*4.4;beam(F,B,(*q,z+.3),(*(c+u*s*1.5+v*t*1.5),z+10.4),.75,BLUE);bx(F,B,q,u,v,1.5,.8,z-.1,z+.75,(70,96,106));C.solid(Point(q).buffer(.75),.8)
        beam(F,B,(*(c+u*s*4.3-v*4.3),z+1.2),(*(c+u*s*4.3+v*4.3),z+1.2),.4,BLUE);beam(N,B,(*(c+u*s*3.2-v*3.2),z+4.5),(*(c+u*s*3.2+v*3.2),z+4.5),.28,BLUE);beam(N,B,(*(c-u*3.2+v*s*3.2),z+4.5),(*(c+u*3.2+v*s*3.2),z+4.5),.28,BLUE)
    cyl(F,B,c,2.2,z+10.2,z+11.2,BLUE,16);b=2.35;u,v=ax(b) # the upper part points north-west over the basin
    cyl(F,B,c,1.5,z+11.2,z+12,(150,160,160),14);bx(F,B,c-u*1.2,u,v,7.6,4.2,z+12,z+16.2,(150,196,206),True);bx(F,'glassroof',c+u*2.9+v*1.1,u,v,1.9,2.,z+12.9,z+15.2,(36,46,52));bx(F,B,c+u*2.9+v*1.1,u,v,2.1,2.2,z+15.2,z+15.4,PALE)
    for s in(-2.6,-.9,.8): bx(N,'glassroof',c-u*1.2+u*s,u,v,1.,4.26,z+13.6,z+14.8,(36,46,52))
    rl=[c-u*5+v*2.1,c-u*5-v*2.1,c+u*1.8-v*2.1,c+u*1.8+v*2.1,c-u*5+v*2.1]
    for p,q in zip(rl,rl[1:]): beam(N,B,(*p,z+17.2),(*q,z+17.2),.06,PALE);[bx(N,B,p+(q-p)*k/4,u,v,.06,.06,z+16.2,z+17.2,PALE) for k in range(4)]
    top=c-u*1.6;hh=z+24.5 # A-frame, jib, counterweight
    for t in(-1.3,1.3): beam(F,B,(*(c+u*1.2+v*t),z+16.2),(*(top+v*t*.4),hh),.42,PALE);beam(F,B,(*(c-u*4.2+v*t),z+16.2),(*(top+v*t*.4),hh),.36,PALE)
    tip=c+u*17.5;th=z+34;foot=c+u*2.4
    for t in(-1,1): beam(F,B,(*(foot+v*t),z+15),(*(tip+v*t*.3),th),.38,PALE);beam(F,B,(*(foot+v*t*.9),z+17.6),(*(tip+v*t*.3),th),.22,PALE)
    for k in range(9):
        f,g=k/9,(k+1)/9;P=lambda f,t,o:(*(foot+(tip-foot)*f+v*t*(1-.7*f)),z+15+(th-z-15)*f+o*(1-f))
        beam(N,B,P(f,-1,0),P(g,1,0),.13,PALE);beam(N,B,P(f,1,0),P(g,1,2.5),.12,PALE);beam(N,B,P(f,-1,2.5),P(g,-1,0),.12,PALE)
    e=tip+u*5.5;beam(F,B,(*(tip-u*2.5),th+1.5),(*e,th-3.2),.5,PALE);beam(F,B,(*(tip-u*2.5),th+1.5),(*top,hh),.16,PALE);bx(F,B,top-u*4.6,u,v,2.6,2.2,hh-1.6,hh+.6,(150,196,206),True);beam(F,B,(*(top-u*4),hh),(*(top+u*3),hh+1.2),.36,PALE)
    for o in(-.12,.12): beam(N,'metal',(*(e+v*o),th-3.2),(*(e+v*o),z+15),.05,(60,62,64))
    bx(N,'metal',e,u,v,.5,.35,z+13.9,z+15,(206,172,40))
    for k in range(16): f=k/16;p=c+ax(.35)[0]*(4.4-2.7*f)-ax(.35)[1]*(4.95-2.8*f);beam(N,'metal',(*(p-ax(.35)[0]*.3),z+.5+10*f),(*(p+ax(.35)[0]*.3),z+.5+10*f),.05,(200,200,196))
PAL=[(214,68,52),(238,186,54),(58,130,168),(72,150,92),(228,226,216),(122,74,148),(226,128,58),(44,46,52),(112,186,190),(206,108,142)]
def wall(C):
    """the long concrete wall along Gammelsoe, painted all over; the pictures here are free colour shapes, not copies"""
    R=random.Random(21);big=unary_union([w['l'].buffer(max(w['w']/2+.3,1.5)) for w in C.P.g.ways if w['h']!='steps' and w['l'].distance(Point(90,1270))<220])
    for s in polys_l(line(392310463).difference(big)):
        n=max(1,round(s.length/2.4));Q=[V(*s.interpolate(i/n,True).coords[0]) for i in range(n+1)];bg=R.choice(PAL);left=0
        for i,(a,b) in enumerate(zip(Q,Q[1:])):
            L=np.linalg.norm(b-a);d=(b-a)/L;o=V(d[1],-d[0]);m=(a+b)/2;z=C.z(m)-.1;F,N=C.F(m),C.N(m);H=3.3;bx(F,'concrete',m,d,o,L-.015,.42,z-.3,z+H,(176,170,160));bx(F,'concrete',m,d,o,L,.95,z-.3,z+.34,(166,160,150))
            if left<=0: left=R.randint(2,4);bg=R.choice(PAL);fg=[c for c in R.sample(PAL,5) if c!=bg][:4]
            left-=1
            for g in(-1,1):
                W_=o*g;q=m+W_*.215;X=d
                face(F,'frame',[(*(q-X*(L/2-.02)),z+.45),(*(q+X*(L/2-.02)),z+.45),(*(q+X*(L/2-.02)),z+H-.12),(*(q-X*(L/2-.02)),z+H-.12)],tuple(.86*c+16 for c in bg),(*W_,0))
                e=.012
                for k in range(3): # bold letter-like slabs with a dark outline
                    w,h=R.uniform(.45,.85),R.uniform(1.,1.9);x=-L/2+L*(k+.5)/3+R.uniform(-.15,.15);y=z+.75+R.uniform(0,.5);t=R.uniform(-.35,.35);c=fg[k%4];S=[(-w/2,0),(w/2,R.uniform(-.1,.2)),(w/2+t*.4,h),(-w/2+t*.4,h-R.uniform(0,.4))]
                    for gr,cc in((1.2,(30,30,34)),(1,c)):
                        e+=.004;y0=h/2;face(F if gr>1.1 else N,'frame',[(*(q+W_*e+X*(x+sx*gr)),y+y0+(sy-y0)*(1+(gr-1)*.5)) for sx,sy in S],cc,(*W_,0))
                    e+=.004;face(N,'frame',[(*(q+W_*e+X*(x+sx*.35-.06)),y+h*.55+sy*.2) for sx,sy in S],tuple(min(255,v*1.25+30) for v in c),(*W_,0))
def container(C,c,a,col,lv=0,L=6.06,solid=True):
    c=V(*c);u,v=ax(a);fp=Polygon([c+u*s*L/2+v*t*1.22 for s,t in((-1,-1),(1,-1),(1,1),(-1,1))])
    if lv==0 and solid and not C.solid(fp,1.2): return False
    z=C.z(c)+lv*2.6;F,N=C.F(c),C.N(c);bx(F,'cladding',c,u,v,L,2.44,z,z+2.59,col,lv>0)
    for g in(-1,1):
        for k in range(int(L/.3)): s=-L/2+.2+k*.3;q=c+v*g*1.225+u*s;face(N,'cladding',[(*(q),z+.18),(*(q+u*.13),z+.18),(*(q+u*.13),z+2.42),(*(q),z+2.42)],tuple(x*.74 for x in col),(*(v*g),0))
        for zz in(z+.07,z+2.5): bx(N,'metal',c+v*g*1.23,u,v,L,.05,zz-.08,zz+.08,tuple(x*.85 for x in col))
        for o in(-.9,-.3,.3,.9): beam(N,'metal',(*(c+u*(L/2+.04)+v*o),z+.1),(*(c+u*(L/2+.04)+v*o),z+2.5),.05,(170,172,172))
    return True
def heap(C,c,r,h,col,mat='gravel'):
    c=V(*c)
    if not C.solid(Point(c).buffer(r),1.3): return
    R=random.Random(int(c[0]));z=C.z(c);n=18;K=[(1,0),(.8,.18),(.5,.58),(.22,.9)];P=[];k=[R.uniform(.88,1.1) for _ in range(n)]
    for f,g in K:
        for i in range(n): t=i/n*6.283;P.append((c[0]+math.cos(t)*r*f*k[i],c[1]+math.sin(t)*r*f*k[i],z-.1+h*g*R.uniform(.96,1.04)))
    P.append((*c,z+h));I=[]
    for j in range(len(K)-1):
        for i in range(n): a,b=j*n+i,j*n+(i+1)%n;I+=[(a,b,b+n),(a,b+n,a+n)]
    I+=[(3*n+i,3*n+(i+1)%n,4*n) for i in range(n)];P=np.array(P);C.F(c).add(mat,P,I,P[:,:2]*.8,col)
def lorry(C,c,a,col,box_=(226,226,222)):
    c=V(*c);u,v=ax(a);fp=Polygon([c+u*s*4.3+v*t*1.3 for s,t in((-1,-1),(1,-1),(1,1),(-1,1))])
    if not C.solid(fp,1.2): return
    z=C.z(c);F,N=C.F(c),C.N(c);bx(F,'frame',c-u*1.,u,v,6.2,2.5,z+1.05,z+3.7,box_,True);q=c+u*3.3;bx(F,'frame',q,u,v,1.9,2.4,z+.55,z+2.9,col,True);bx(F,'glassroof',q+u*.1,u,v,1.78,2.42,z+1.75,z+2.55,(26,32,38));bx(N,'metal',c,u,v,8.3,.9,z+.6,z+1.05,(50,52,54))
    for s in(-2.9,-1.8,3.2):
        for g in(-1,1):
            p=c+u*s+v*g*1.;w=[(*(p+u*math.cos(t)*.5+v*g*.2),z+.5+math.sin(t)*.5) for t in np.arange(12)/12*6.283];face(F,'frame',w,(30,30,32),(*(v*g),0))
def rails(C):
    """harbour railway tracks left in the paving of Sverigesgade, Finlandkaj and Englandskaj"""
    for ids,of in(({67378105,614848701},1.6),({839415474,930424313},1.5),({129526672},-1.4)):
        for w in C.P.g.ways:
            if w['id'] not in ids or w['l'].length<8: continue
            for g in(-.7175,.7175):
                l=w['l'].parallel_offset(abs(of+g),'left' if of+g>0 else 'right',join_style=2)
                for s in polys_l(l):
                    q=np.array(shapely.segmentize(s,3).coords)
                    for a,b in zip(q,q[1:]):
                        L=np.linalg.norm(b-a)
                        if L<.1: continue
                        n=V(-(b-a)[1],(b-a)[0])/L;h=lambda p:float(C.P.g.h(*p,True)[0])+.024
                        for o,hw,cc in((0,.035,(168,166,162)),(.07,.03,(46,44,42))): C.N(a).quad('steel' if not o else 'paint',(*(a+n*(o-hw)),h(a)),(*(b+n*(o-hw)),h(b)),(*(b+n*(o+hw)),h(b)),(*(a+n*(o+hw)),h(a)),cc)
def sport(C):
    # minigolf lanes with a low brick-red frame
    p=poly(392304761);R=random.Random(3)
    for i in range(3):
        for j in range(6):
            c=V(292.5+i*8.8,1214.5+j*7.6)
            if p.buffer(-1.6).contains(Point(c)): z=C.z(c);L=R.uniform(5,6);N=C.N(c);bx(N,'wood',c,(1,0),(0,1),L,1.25,z,z+.1,(150,70,52));bx(N,'rubber',c,(1,0),(0,1),L-.2,1.05,z,z+.105,(120,190,120));x=c+V(R.uniform(-1,1),0);R.random()<.7 and bx(N,'frame',x,(1,0),(0,1),.5,.8,z,z+.5,R.choice(PAL));beam(N,'metal',(*(c+V(L/2-.5,0)),z+.1),(*(c+V(L/2-.5,0)),z+1.2),.03,(230,230,226))
    # beach volleyball: two nets
    o=ax(math.radians(30));c=V(300,1288)
    for k in(-5.5,5.5):
        q=c+o[0]*k
        for g in(-4.7,4.7): p=q+o[1]*g;z=C.z(p);beam(C.N(p),'metal',(*p,z),(*p,z+2.5),.1,(70,90,110));C.solid(Point(p).buffer(.15),.9)
        a,b=q-o[1]*4.7,q+o[1]*4.7;z=C.z(q);[beam(C.N(q),'fabric',(*a,z+h),(*b,z+h),.04,(240,240,236)) for h in(1.5,1.75,2.,2.25,2.43)]
    # skate park on the asphalt: quarter pipes, a box and rails
    for c,a,w in(((241,1213),0,7),((250,1252),math.pi,9),((258,1228),math.pi/2,7)):
        u,v=ax(a);c=V(*c);fp=Polygon([c-u*w/2-v*1.1,c+u*w/2-v*1.1,c+u*w/2+v*1.1,c-u*w/2+v*1.1])
        if not C.solid(fp,1.): continue
        z=C.z(c);M=C.F(c);P=[(-1.1+2.2*t/6,1.3*(1-math.cos(min(t/6*1.25,1.25)))/(1-math.cos(1.25))) for t in range(7)]
        for (y0,h0),(y1,h1) in zip(P,P[1:]): face(M,'wood',[(*(c-u*w/2+v*y0),z+h0),(*(c+u*w/2+v*y0),z+h0),(*(c+u*w/2+v*y1),z+h1),(*(c-u*w/2+v*y1),z+h1)],(176,150,116),(0,0,1))
        face(M,'cladding',[(*(c-u*w/2+v*1.1),z),(*(c+u*w/2+v*1.1),z),(*(c+u*w/2+v*1.1),z+1.3),(*(c-u*w/2+v*1.1),z+1.3)],(92,98,104),(*v,0))
        for s in(-1,1): face(M,'cladding',[(*(c+u*s*w/2+v*1.1),z)]+[(*(c+u*s*w/2+v*y),z+h) for y,h in P[::-1]],(92,98,104),(*(u*s),0))
    c=V(247,1233);C.solid(box(244.5,1232.2,249.5,1233.8),1.) and bx(C.F(c),'wood',c,(1,0),(0,1),5,1.6,C.z(c),C.z(c)+.5,(176,150,116))
    # padel court: glass and mesh walls
    p=poly(392304762)
    if not p.is_empty:
        r=np.array(p.minimum_rotated_rectangle.exterior.coords);m=V(*p.centroid.coords[0])
        for a,b in zip(r,r[1:]):
            a,b=m+(a-m)*.93,m+(b-m)*.93;L=np.linalg.norm(b-a);n=max(1,round(L/2.2));z=C.z(a);g=LineString([a,b]).buffer(.12)
            if not C.clear(g,.8): continue
            C.P.solid.append(g);face(C.N(a),'railglass',[(*a,z),(*b,z),(*b,z+3),(*a,z+3)],(170,196,200),(*(a-m),0))
            for i in range(n+1): q=a+(b-a)*i/n;beam(C.N(q),'metal',(*q,z),(*q,z+(4 if L<14 else 3)),.08,(36,72,110))
            beam(C.N(a),'metal',(*a,z+3),(*b,z+3),.06,(36,72,110))
    # football cages and basketball hoops
    for i in(134019071,134019131):
        p=poly(i)
        if p.is_empty: continue
        r=np.array(p.minimum_rotated_rectangle.exterior.coords);a,b=r[1]-r[0],r[2]-r[1];a=a if np.linalg.norm(a)>np.linalg.norm(b) else b;L=np.linalg.norm(a);d=a/L;n=V(-d[1],d[0]);c=V(*p.centroid.coords[0])
        for s in(-1,1):
            q=c+d*s*(L/2-.5);z=C.z(q);g=Point(q).buffer(.2)
            if C.solid(g,.9): beam(C.N(q),'metal',(*q,z),(*q,z+3.1),.14,DARK);beam(C.N(q),'metal',(*q,z+3.1),(*(q-d*s*1.1),z+3.1),.1,DARK);bx(C.N(q),'frame',q-d*s*1.15,n,d,1.8,.05,z+2.9,z+3.95,(238,238,234));[beam(C.N(q),'metal',(*(q-d*s*1.45+V(math.cos(t),math.sin(t))*.23),z+3.05),(*(q-d*s*1.45+V(math.cos(t+.8),math.sin(t+.8))*.23),z+3.05),.03,(224,104,40)) for t in np.arange(8)*.785]
        w=p.minimum_rotated_rectangle;e=np.array(w.buffer(-.4).exterior.coords);[stripe(C,a,b,.08) for a,b in zip(e,e[1:])];stripe(C,c-n*6,c+n*6,.08)
def park(C):
    """Havneparken: grass steps with rusty steel edges and timber seats"""
    for i in range(1133425985,1133425990):
        p=poly(i)
        if p.is_empty: continue
        r=np.array(p.minimum_rotated_rectangle.exterior.coords)
        for a,b in zip(r,r[1:]):
            L=np.linalg.norm(b-a)
            if L<10: continue
            for k in range(int(L/3)):
                q0,q1=a+(b-a)*k/int(L/3),a+(b-a)*(k+1)/int(L/3);g=LineString([q0,q1]).buffer(.15)
                if not C.clear(g,.75): continue
                C.P.solid.append(g);z=C.z(q0);m=(q0+q1)/2;d=(b-a)/L;n=V(-d[1],d[0]);bx(C.N(m),'concrete',m,d,n,L/int(L/3),.1,z-.3,z+.3,CORTEN);bx(C.N(m),'wood',m+n*.2,d,n,L/int(L/3)-.06,.42,z+.26,z+.34,(150,136,118)) if k%4<2 else None
    # H.C. Andersen standing in the harbour up to his chest (map node 7697604823, a sculpture at the water's edge). Shape and pose ESTIMATED, a plain outline
    c=V(563,1121.5);W=C.W
    c=c if W.contains(Point(c)) else V(*shapely.ops.nearest_points(W.buffer(-2.2),Point(c))[0].coords[0]);F=C.N(c);G=(70,118,108);cyl(F,'frame',c,.34,ZW-.2,ZW+.55,G,12,.3);cyl(F,'frame',c,.3,ZW+.55,ZW+.72,G,12,.12);cyl(F,'frame',c,.11,ZW+.7,ZW+.82,G,8)
    for (r0,z0),(r1,z1) in zip([(.1,.8),(.17,.9),(.18,1.05),(.12,1.17)],[(.17,.9),(.18,1.05),(.12,1.17),(.02,1.2)]): cyl(F,'frame',c,r0,ZW+z0,ZW+z1,G,10,r1,False)
def storms(C):
    """yard of Storms Pakhus: gate made of a green container, benches, parasols, strings of bulbs"""
    u,v=ax(math.radians(-65.5));P=C.P;s=poly_of(next(o for o in P.osm if o['id']==1086260109)) if any(o['id']==1086260109 for o in P.osm) else None
    if s is None: return
    q=V(*s.centroid.coords[0]);R=random.Random(8);e=V(.905,.425);n=V(-e[1],e[0])
    for i in range(-5,6):
        for j in range(-5,6):
            p=q+e*i*4.6+n*j*3.4
            if s.buffer(-1.5).contains(Point(p)) and abs(i)>0 and inside(*p,3) and C.clear(Point(p).buffer(1.1),1.3): P.put('picnic',p,math.atan2(e[1],e[0]),solid=.9,sep=3) and R.random()<.5 and P.put('parasol',p,0,1.25,2,sep=5)
    for k in range(-2,3):
        a,b=q+e*-16+n*k*8,q+e*16+n*k*8
        if not(s.buffer(4).contains(Point(a)) and s.buffer(4).contains(Point(b))) or not inside(*a,3) or not inside(*b,3): continue
        for p in(a,b): beam(C.N(p),'wood',(*p,C.z(p)-.2),(*p,C.z(p)+4.4),.14,(90,74,60));C.solid(Point(p).buffer(.15),.9)
        pr=None
        for t in np.linspace(0,1,15): x=a+(b-a)*t;y=(*x,C.z(q)+4.3-1.2*4*t*(1-t));pr and beam(C.N(x),'metal',pr,y,.02,(30,30,30));bx(C.N(x),'frame',x,(1,0),(0,1),.1,.1,y[2]-.14,y[2],(255,226,160));pr=y
    g=V(601,812) # entrance from Lerchesgade. ESTIMATED place
    if inside(*g,4):
        z=C.z(g);a=math.radians(25)
        for s_ in(-1,1): container(C,g+ax(a)[0]*s_*3.9,a+math.pi/2,[(52,54,56),(54,92,132)][s_>0],0,3.)
        C0=C.z;C.z=lambda p:z+2.62;container(C,g,a,(58,116,76),0,9.,False);C.z=C0
def flags(C):
    """Denmark, Iceland, the Faroe Islands and Greenland in front of Nordatlantisk Hus"""
    W_,Rd=(240,240,236),(204,34,50);FL=[(Rd,W_,None),((24,62,130),W_,Rd),(W_,(24,90,160),Rd),(W_,None,None)]
    for c,(bg,c1,c2) in zip([(399.5,1236),(402,1231.5),(397,1240.5),(394.5,1245)],FL):
        c=V(*c);g=Point(c).buffer(.15)
        if not C.solid(g,.9): continue
        z=C.z(c);beam(C.F(c),'frame',(*c,z),(*c,z+9.5),.12,(238,238,234));d=V(.8,.6);N=C.N(c)
        def patch(x0,x1,y0,y1,col,e): # both sides; x along the cloth, y up, with a little sag
            for sg in(-1,1):
                m=V(-d[1],d[0])*sg;f=lambda x,y:(*(c+d*(.08+x)+m*e),z+8+y-x*.12);face(N,'fabric',[f(x0,y0),f(x1,y0),f(x1,y1),f(x0,y1)],col,(*m,0))
        patch(0,1.8,0,1.3,bg,.006)
        for k,(w,cc) in enumerate(((.24 if c2 else .18,c1),(.12,c2))):
            if cc: patch(.6-w/2,.6+w/2,0,1.3,cc,.014+k*.008);patch(0,1.8,.65-w/2,.65+w/2,cc,.014+k*.008)
        if not c1: # Greenland: halves and a counterchanged disc
            patch(0,1.8,0,.65,Rd,.012)
            for up in(0,1):
                for sg in(-1,1): m=V(-d[1],d[0])*sg;face(N,'fabric',[(*(c+d*(.08+.72+math.cos(t)*.42)+m*.02),z+8.65+math.sin(t)*.42-(.72+math.cos(t)*.42)*.12) for t in np.linspace(0,math.pi,9)+(0 if up else math.pi)],Rd if up else W_,(*m,0))
def planting(C):
    P=C.P;R=random.Random(6);W=C.W
    # lamps along the quays, pines and low beds on the promenade
    def quay(pts,step,off,f):
        l=LineString(pts);s=step/2
        while s<l.length:
            p=V(*l.interpolate(s).coords[0]);q=V(*l.interpolate(min(s+1,l.length)).coords[0])-V(*l.interpolate(max(s-1,0)).coords[0]);d=q/np.linalg.norm(q);n=V(-d[1],d[0]);n=-n if W.contains(Point(p+n*3)) else n;f(p+n*off,d,n,s);s+=step
    pr=[(231.7,1158.2),(248.1,1158.5),(284.2,1161.4),(305.2,1164.4),(347.9,1172.8),(388.3,1184.1),(425.9,1198.4),(464.6,1218.7)]
    lamp=lambda v:(lambda p,d,n,s:C.P.free(p,.3) and P.put('lamp',p,math.atan2(-n[1],-n[0]),v=v,solid=.12,sep=14))
    quay(pr,22,5.6,lamp(1));quay([(514.4,1153.5),(473.8,1223.8)],22,4.6,lamp(1))
    def pine(p,d,n,s):
        for o in(0,2.6):
            q=p+n*o+d*R.uniform(-2,2)
            if C.clear(Point(q).buffer(.5),1.3) and P.free(q,.6):
                P.put('tree',q,R.random()*6,R.uniform(.45,.68),3,lift=.05,solid=.28,sep=3)
                for k in range(3): b=q+V(R.uniform(-1.3,1.3),R.uniform(-1.3,1.3));C.clear(Point(b).buffer(.4),1.1) and P.put('bush',b,R.random()*6,R.uniform(.5,.8),R.randrange(3))
    quay(pr,13,8.6,pine);quay([(223,1158),(150,1158.7)],14,7,pine)
    for pts,v in(([(399.5,1257.9),(293.6,1444.1)],0),([(222.8,1403),(222.2,1188)],0),([(404.4,1630.2),(479.6,1410)],0),([(322.6,1546),(341.4,1496.6),(386.8,1448.6),(428,1372.6)],0),([(433.4,1362.7),(492.8,1259.2)],1),([(590.1,1299.9),(523.4,1415.1)],1),([(632.1,1313.4),(536.9,1479.9)],1),([(536.9,1479.9),(449.8,1737.1),(397.7,1791)],0),([(142.5,1158.7),(145.8,1459)],0),([(571.4,1122.1),(509,1230)],1),([(553,1267.6),(632,1313)],1)): quay(pts,26,2.2 if v else 3,lamp(v))
    for c,a in(((395,1262),2.1),((380,1288),2.1),((588,1384),2.1),((571,1414),2.1),((556,1440),2.1),((497,1256),-1),((470,1320),-1),((535,1385),2.1)): # seats on the quay
        C.clear(Point(c).buffer(.6),1.2) and not W.contains(Point(c)) and P.put('bench',c,a,solid=.5)
def freight(C):
    R=random.Random(15);K=[(150,62,44),(46,84,128),(60,112,82),(196,140,52),(150,152,150),(96,46,42)]
    def stack(c,a,n,rows=1,top=.5):
        u,v=ax(a)
        for j in range(rows):
            for i in range(n):
                q=V(*c)+u*i*6.4+v*j*2.75
                if container(C,q,a,R.choice(K)) and R.random()<top: container(C,q,a,R.choice(K),1)
    sl=math.atan2(1410-1630.2,479.6-404.4)
    stack((420,1566),sl,3,1,.6);stack((452,1470),sl,2);stack((347,1560),1.95,2,1,.4);stack((136,1400),math.pi/2,4,2,.5);stack((126,1445),0,1)
    e=math.atan2(1737.1-1479.9,449.8-536.9);stack((476,1722),e,2,1,.5);stack((500,1596),e,3,1,.4);stack((445,1763),e+.35,2,1,.5)
    for i,(c,r,h,col) in enumerate([((120,1210),7.5,4.2,(214,200,170)),((106,1232),9,5,(176,170,160)),((116,1262),8,4.4,(206,186,150)),((104,1290),9,5.2,(150,146,140)),((118,1318),6.5,3.6,(224,212,184)),((98,1338),7,4,(186,170,146)),((92,1425),6,3.2,(150,120,90)),((112,1420),7,3.6,(196,182,156)),((350,1506),4,2.2,(190,176,150))]): heap(C,c,r,h,col)
    for c,a,k in(((126,1244),1.5,(226,120,40)),((130,1302),1.6,(54,90,140)),((462,1500),sl,(180,44,40)),((436,1590),sl,(54,90,140)),((524,1640),-1.2,(236,236,232)),((506,1700),-1.2,(190,46,42)),((472,1745),2,(60,110,80)),((560,1540),.3,(236,236,232)),((622,1615),1.9,(54,90,140))): lorry(C,c,a,k)
    for c in((118,1275),(446,1540),(484,1690)): # wheel loaders and fork trucks: plain shapes
        c=V(*c)
        if C.solid(Point(c).buffer(2),1.2):
            u,v=ax(R.random()*6);z=C.z(c);F=C.F(c);bx(F,'frame',c-u*.6,u,v,2.6,1.7,z+.7,z+1.9,(232,176,40),True);cabin(F,c+u*.3,u,v,1.3,1.4,z+1.9,z+3.1,(232,176,40),band=(.1,.85));bx(F,'frame',c+u*3.1,u,v,1.,2.5,z+.15,z+1.1,(90,90,88));[beam(F,'frame',(*(c+u*.8+v*o),z+1.3),(*(c+u*2.8+v*o),z+.7),.25,(232,176,40)) for o in(-.6,.6)]
            for s in(-1.3,1.):
                for g in(-1,1): p=c+u*s+v*g*.95;w=[(*(p+u*math.cos(t)*.75+v*g*.25),z+.75+math.sin(t)*.75) for t in np.arange(12)/12*6.283];face(F,'frame',w,(30,30,32),(*(v*g),0))
    for c in((424,1552),(442,1496),(130,1230),(505,1660),(470,1700)): # pallets
        c=V(*c)
        if C.solid(Point(c).buffer(1.),1.2): z=C.z(c);[bx(C.N(c),'wood',c+V(0,k%2*.05),(1,0),(0,1),1.2,.8,z+k*.15,z+k*.15+.12,(184,150,104)) for k in range(7)]
def marks(C):
    """painted bays and edge lines on the quay yards. ESTIMATED"""
    for a,b in(((392,1262.5),(296,1431)),((455,1732),(537,1488)),((406,1620),(474,1420)),((138.5,1170),(141.5,1368))):
        a,b=V(*a),V(*b);L=np.linalg.norm(b-a);n=V((b-a)[1],-(b-a)[0])/L;n=-n if C.W.contains(Point((a+b)/2+n*9)) else n;s=0
        while s<L: p,q=a+(b-a)*s/L,a+(b-a)*min(1,(s+6)/L);C.P.free(p,.5,False) and stripe(C,p,q,.15,(226,186,60));s+=9
def things(C):
    crane(C);wall(C);rails(C);sport(C);park(C);storms(C);flags(C);freight(C);marks(C);planting(C)
