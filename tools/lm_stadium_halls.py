"""Sports halls: Thorvald Ellegaard Arena, Odense Idraetshal, Odense Isstadion, Odense Bowlinghal, Bolbrohallen, Bolbro Boblen, OB Klubhus, Odense Badminton Klub.
Footprints from OpenStreetMap. The first three follow free photos on Wikimedia Commons; heights, and the look of the others, are ESTIMATED (no free photo found)."""
from lm_stadium_lib import *
BUFF=(214,182,132);RED=(176,104,80);PALE=(206,206,202);DK=(58,64,70);WHITE=(236,238,238);BLUE=(34,84,168);TEAL=(150,196,196)
def frame_of(p):
    from buildings import obb
    c,u,v,*_=obb(p);return Fr(c,u,v)
def sub(F,p,a0,a1,b0,b1):
    """part of the footprint inside a rectangle of the local frame"""
    return max(polys(p.intersection(F.rect(a0,a1,b0,b1)).buffer(-.02,join_style='mitre')),key=lambda q:q.area).simplify(.05)
def hall(s,M,hero,G,V,seed=1):
    """V: volumes dict(p,h,mat,col, base=(height,mat,col), strip=[(z,h,w,type,frame colour)], rib=(spacing,colour), cap, sky=n rooflights, vents=n). Walls appear only where no higher neighbour hides them."""
    R=np.random.default_rng(seed)
    for v in V:
        p=shapely.geometry.polygon.orient(v['p'],1);H=G+v['h'];mat,col=v['mat'],v['col'];cap=v.get('cap',DK);c=np.array(p.exterior.coords)
        M.flat('felt',p,H-.28,v.get('roof',(104,106,108)))
        for a,e in zip(c,c[1:]):
            L0=np.linalg.norm(e-a)
            if L0<.08: continue
            pcs=[(LineString([a,e]),None)]
            for o in V:
                if o is v: continue
                B=o['p'].buffer(.12,join_style='mitre');n_=[]
                for l,z in pcs:
                    for g,zz in((l.intersection(B),max(z or 0,o['h'])),(l.difference(B),z)): n_+=[(k,zz) for k in([g] if g.geom_type=='LineString' else getattr(g,'geoms',[])) if k.geom_type=='LineString' and k.length>.1]
                pcs=n_
            for l,z in pcs:
                if z is not None and z>=v['h']-.05: continue
                A,E=np.array(l.coords[0]),np.array(l.coords[-1]);L=np.linalg.norm(E-A);d=(e-a)/L0;n=np.array([d[1],-d[0]]);z0=min(float(dtm(*A)),float(dtm(*E)),G)-.5 if z is None else G+z-.3;zb=v.get('base');pt=lambda x,h,o=0:(*(A+d*x+n*o),h);m=(A+E)/2;gz=G if z is None else z0
                lo=z0
                if zb and z is None: M.quad(zb[1],pt(0,z0),pt(L,z0),pt(L,G+zb[0]),pt(0,G+zb[0]),zb[2],[(0,z0),(L,z0),(L,G+zb[0]),(0,G+zb[0])]);lo=G+zb[0]
                M.quad(mat,pt(0,lo),pt(L,lo),pt(L,H),pt(0,H),col,[(0,lo),(L,lo),(L,H),(0,H)])
                trim(M,'metal' if hero else 'cladding',m,d,n,L+.1,.07,H-.32,H+.03,cap);oq(M,'concrete',[pt(0,H-.3,-.25),pt(L,H-.3,-.25),pt(L,H,-.25),pt(0,H,-.25)],(*-n,0),PALE) if hero else None
                oq(M,'metal' if hero else 'cladding',[pt(0,H,0),pt(L,H,0),pt(L,H,-.25),pt(0,H,-.25)],(0,0,1),cap)
                for(zs,hs,ws,ty,fc) in v.get('strip',()):
                    if L<ws+1 or G+zs<z0+.2: continue
                    k=int((L-.8)/ws)
                    if not hero: M.quad('glassroof',pt(.4,G+zs,.03),pt(L-.4,G+zs,.03),pt(L-.4,G+zs+hs,.03),pt(.4,G+zs+hs,.03),(64,80,88));continue
                    for i in range(k): s.addwin(A+d*(L/2+(i-(k-1)/2)*ws),G+zs,n,ws-.06,hs,ty,fc,i)
                    trim(M,'granite',m,d,n,k*ws+.2,.1,G+zs-.12,G+zs-.02,(184,182,176))
                if hero and v.get('rib'):
                    st,rc=v['rib']
                    for x in np.arange(st/2 if L>st else L/2,L,st): 
                        for h0,h1 in gaps(lo,H-.3,[(G+q[0]-.15,G+q[0]+q[1]+.05) for q in v.get('strip',()) if G+q[0]>=z0+.2 and L>=q[2]+1]): trim(M,mat,A+d*x,d,n,.08,.05,h0,h1,rc,False)
        if not hero: continue
        x0,y0,x1,y1=p.bounds;F=frame_of(p);q=F.loc(p.exterior.coords);a0,b0,a1,b1=*q.min(0),*q.max(0);inn=p.buffer(-1.6)
        k=v.get('sky',0)
        for i in range(k):
            for bb in((b0+b1)/2-(b1-b0)*.22,(b0+b1)/2+(b1-b0)*.22):
                c_=F.p(a0+(a1-a0)*(i+.5)/k,bb)
                if inn.contains(Point(c_)): bx(M,'metal',c_,F.u,F.v,1.5,3.2,H-.3,H+.1,PALE);bx(M,'glassroof',c_,F.u,F.v,1.3,3.0,H+.1,H+.28,(196,210,214))
        for i in range(v.get('vents',0)):
            c_=F.p(R.uniform(a0+3,a1-3),(b0+b1)/2+R.uniform(-.12,.12)*(b1-b0));w=R.uniform(1.2,2.8)
            if inn.contains(Point(c_)): bx(M,'cladding',c_,F.u,F.v,w,w*.8,H-.3,H+R.uniform(.8,1.5),(150,154,156));tube(M,'metal',(*(c_+F.u*3),H-.3),(*(c_+F.u*3),H+.9),.2,.2,(170,174,176))
def gaps(a,b,C):
    o=[]
    for c,d in sorted(C):
        if c>a: o.append((a,min(c,b)))
        a=max(a,d)
    if b>a+.05: o.append((a,b))
    return [g for g in o if g[1]-g[0]>.05]
def doors(s,M,F,G,L,canopy=True):
    """L: (a,b,normal in the local frame,number of door leaves pairs)"""
    for a,b,nn,k in L:
        n=F.u*nn[0]+F.v*nn[1];d=np.array([-n[1],n[0]]);p=F.p(a,b)
        for i in range(k): s.addwin(p+d*(i-(k-1)/2)*1.85+n*.05,G+.02,n,1.8,2.5,6,(70,76,82),i)
        trim(M,'metal',p,d,n,k*1.85+.3,.14,G+2.5,G+2.75,DK)
        if canopy: bx(M,'metal',p+n*1.1,d,n,k*1.85+1.6,2.2,G+2.95,G+3.15,DK,True)
def idraetshal(s,b,M,hero):
    """glass band with the name over a buff brick ground floor to the square, two plain halls behind (photo Odense Idraetspark 2015)"""
    F=frame_of(b.p);G=b.z+.1;p=b.p;BR=(222,190,140)
    V=[dict(p=sub(F,p,-60,-43,-20,45),h=8.2,mat='brick',col=BR,rib=None),dict(p=sub(F,p,-43,16.5,-50,45),h=12.2,mat='brick',col=BR,strip=[(9.6,1.1,2.4,3,DK)],cap=(70,90,92),sky=7,vents=3),dict(p=sub(F,p,16.5,60,-20,45),h=9.6,mat='brick',col=BR,strip=[(7.2,1.1,2.4,3,DK)],cap=(70,90,92),sky=5,vents=2)]
    # the glass band: floor to roof of the upper storey, 1.2 m in front of the wall
    hall(s,M,hero,G,V,3);a=-56.15;b0,b1=-17.3,40.8;L=b1-b0;n=-F.u;d=-F.v;d=d if abs(d@np.array([-n[1],n[0]])-1)<.1 else -d;m=F.p(a,(b0+b1)/2);z0,z1=G+3.75,G+8.1
    bx(M,'concrete',m+n*.75,d,n,L+1.2,1.5,z0-.3,z0,(190,196,194),True);bx(M,'metal',m+n*.75,d,n,L+1.2,1.5,z1,z1+.16,(120,146,148),True)
    if not hero: bx(M,'glassroof',m+n*.7,d,n,L+1,1.4,z0,z1,(150,190,190));return
    k=round(L/2.42);w=L/k
    for i in range(k):
        q=m+d*(i-(k-1)/2)*w;s.addwin(q+n*.05,z0+.5,n,w-.25,3.0,3,(90,110,112),i)
        for j in(0,1): oq(M,'railglass',[(*(q+d*e*w*.485+n*1.45),y) for e,y in((-1,z0+.03+j*2.18),(1,z0+.03+j*2.18),(1,z0+2.15+j*2.18),(-1,z0+2.15+j*2.18))],(*n,0),TEAL)
        bx(M,'metal',m+d*(i-k/2)*w+n*1.38,d,n,.05,.1,z0,z1,(150,176,176))
    for sg in(-1,1): e=m+d*sg*(L/2+.5);oq(M,'railglass',[(*e,z0),(*(e+n*1.45),z0),(*(e+n*1.45),z1),(*e,z1)],(*(d*sg),0),TEAL)
    text(M,'ODENSE IDRÆTSPARK',m+n*1.45,d,z0+.55,3.1,(232,244,242),.03,maxw=L*.94)
    for x in np.arange(-L/2+2,L/2-2,2.9):
        if abs(x+6)>6: s.addwin(m+d*x,G+1.5,n,2.5,1.1,3,(200,204,204),int(x*3))
    for i in range(6): s.addwin(m+d*(-6+(i-2.5)*1.9),G+.02,n,1.85,2.7,6,(214,216,214),i)
    bx(M,'concrete',m+d*-6+n*1.4,d,n,12.5,2.8,G-.3,G+.03,(196,192,184))
    doors(s,M,F,G,[(-12,-42.6,(0,-1),2),(40,42.45,(0,1),1),(56.15,10,(1,0),2)])
ISCON=(188,190,188)
def isstadion(s,b,M,hero):
    """pale concrete front with a dark steel canopy and the name; two rinks (photos Bryggeriet Vestfyen Arena)"""
    F=frame_of(b.p);p=b.p;G=float(np.median(dtm(*np.array(p.exterior.coords).T)))+.1
    V=[dict(p=sub(F,p,-70,-13.6,-50,50),h=10.6,mat='cladding',col=(150,156,162),base=(3.4,'brick',(150,116,92)),rib=(1.2,(134,140,146)),sky=6,vents=3),dict(p=sub(F,p,-13.2,70,-17.5,20),h=9.2,mat='cladding',col=(150,156,162),base=(3.4,'brick',(150,116,92)),rib=(1.2,(134,140,146)),sky=6,vents=3),dict(p=sub(F,p,-13.2,70,-30,-17.5),h=6.4,mat='concrete',col=ISCON,rib=(6,(160,162,160)),strip=[(4.3,.9,3.0,3,DK)])]
    q=[g for g in polys(p.difference(unary_union([v['p'].buffer(.1,join_style='mitre') for v in V])).buffer(-.3).buffer(.3,join_style='mitre')) if g.area>25]
    V+=[dict(p=g.simplify(.1),h=5.2,mat='brick',col=(150,116,92),strip=[(2.2,1.3,2.4,3,DK)]) for g in q]
    hall(s,M,hero,G,V,5);n=-F.v;d=np.array([-n[1],n[0]]);b0=-25.05;ax=max(-8,min(50,float(F.loc((-1532,341))[0])));m=F.p(ax,b0)
    bx(M,'metal',m+n*2.6,d,n,26,5.2,G+4.1,G+4.5,(84,92,98),True);bx(M,'concrete',m+n*.25,d,n,22,.5,G-.4,G+7.6,ISCON)
    if not hero: return
    for x in np.linspace(-11,11,5): tube(M,'metal',(*(m+d*x+n*4.6),G-.3),(*(m+d*x+n*4.6),G+4.1),.11,.11,(96,104,110))
    for x in np.arange(-10,11,3.3): bx(M,'concrete',m+d*x+n*.51,d,n,.03,.02,G,G+7.6,(150,152,150))
    text(M,'Odense Isstadion',m+n*.5,d,G+6.0,1.15,(56,62,68),.05,bold=False);bx(M,'metal',m-d*5+n*.55,d,n,7,.08,G+2.9,G+3.9,(46,50,54));text(M,'ODENSE ISSTADION',m-d*5+n*.6,d,G+3.2,.42,WHITE,.02)
    for i in range(4): s.addwin(m+d*(5+(i-1.5)*1.9)+n*.53,G+.02,n,1.85,2.6,6,(58,64,70),i)
    bx(M,'concrete',m+n*2.6,d,n,26,5.2,G-.4,G+.02,(178,176,170));doors(s,M,F,G,[(-66.25,0,(-1,0),2),(-40,42.5,(0,1),1)])
def sgn(x): return 1 if x>=0 else -1
def bowling(s,b,M,hero):
    F=frame_of(b.p);G=b.z+.1;hall(s,M,hero,G,[dict(p=b.p,h=6.2,mat='cladding',col=(206,208,206),base=(3.3,'brick',(196,160,118)),rib=(1.5,(184,188,188)),sky=5,vents=4,cap=(46,72,120))],9)
    if not hero: return
    a,bb=F.loc((-1606,326));e=[(23.8-a if a>0 else a+23.8,(sgn(a),0),sgn(a)*23.8,bb),(21.8-abs(bb),(0,sgn(bb)),a,sgn(bb)*21.8)];e=min(e,key=lambda k:abs(k[0]));nn,a,bb=e[1:];n=F.u*nn[0]+F.v*nn[1];d=np.array([-n[1],n[0]]);doors(s,M,F,G,[(a,bb,nn,3)]);p=F.p(a,bb)
    mid=F.p(nn[0]*23.8,nn[1]*21.8);text(M,'ODENSE BOWLINGHAL',mid,d,G+4.4,1.0,(46,72,120),.06)
    for x in np.arange(-19,19.5,3.2):
        q=mid+d*x
        if np.linalg.norm(q-p)>5: s.addwin(q,G+1.0,n,2.6,1.6,3,(60,66,72),int(x))
def bolbrohallen(s,b,M,hero):
    F=frame_of(b.p);G=b.z+.1;p=b.p;BR=(184,116,90);big=sub(F,p,-30,11.0,-25,25);rest=[g for g in polys(p.difference(big.buffer(.1,join_style='mitre')).buffer(-.2).buffer(.2,join_style='mitre')) if g.area>12]
    hall(s,M,hero,G,[dict(p=big,h=8.4,mat='cladding',col=(222,222,216),base=(4.2,'brick',BR),rib=(1.2,(204,206,202)),strip=[(6.3,1.0,2.6,3,DK)],sky=5,vents=3)]+[dict(p=g.simplify(.08),h=3.5,mat='brick',col=BR,strip=[(1.0,1.5,2.2,7,WHITE)]) for g in rest],11)
    if hero: n=-F.u;d=np.array([-n[1],n[0]]);text(M,'BOLBROHALLEN',F.p(-27.3,0),d,G+4.9,1.1,(150,48,44),.07);doors(s,M,F,G,[(-27.3,10,(-1,0),2),(27.3,6,(1,0),1)])
def badminton(s,b,M,hero):
    F=frame_of(b.p);G=b.z+.1;p=b.p;BR=(198,150,112);big=sub(F,p,-31,20.3,-13,4.5);rest=[g for g in polys(p.difference(big.buffer(.1,join_style='mitre')).buffer(-.2).buffer(.2,join_style='mitre')) if g.area>6]
    hall(s,M,hero,G,[dict(p=big,h=8.0,mat='brick',col=BR,rib=(5,(176,130,96)),sky=6,vents=2)]+[dict(p=g.simplify(.08),h=4.2,mat='brick',col=BR,strip=[(1.1,1.5,2.0,7,WHITE)]) for g in rest],13)
    if hero:
        for nn,bb in(((0,-1),-12.75),):
            n=F.v*nn[1];d=np.array([-n[1],n[0]]);text(M,'ODENSE BADMINTON KLUB',F.p(-5,bb),d,G+6.1,.9,(40,62,110),.07)
        doors(s,M,F,G,[(22,-13.55,(0,-1),2)])
def klubhus(s,b,M,hero):
    F=frame_of(b.p);G=b.z+.1;p=b.p;BR=(212,178,136);A=sub(F,p,-21.7,4.3,-23,23);rest=[g for g in polys(p.difference(A.buffer(.1,join_style='mitre')).buffer(-.2).buffer(.2,join_style='mitre')) if g.area>12]
    hall(s,M,hero,G,[dict(p=A,h=7.6,mat='plaster',col=(232,234,234),base=(3.4,'brick',BR),strip=[(1.0,1.6,2.4,3,DK),(4.5,1.6,2.4,3,DK)],cap=BLUE,vents=3)]+[dict(p=g.simplify(.08),h=3.9,mat='brick',col=BR,strip=[(1.0,1.6,2.4,7,WHITE)],cap=BLUE,vents=1) for g in rest],17)
    if hero:
        for sg in(-1,1): n=F.v*sg;d=np.array([-n[1],n[0]]);text(M,'ODENSE BOLDKLUB',F.p(-8.7,sg*22.25),d,G+6.45,.75,BLUE,.07)
        doors(s,M,F,G,[(-8.7,-22.3,(0,-1),2),(-8.7,22.3,(0,1),2)])
def bubble(s,b,M,hero):
    """air-supported dome: white fabric with seams, held down by a concrete kerb, air lock at one end"""
    F=frame_of(b.p);G=b.z+.05;A,Bb=25.3,10.4;H=8.6;na,nb=(37,19) if hero else (13,9);t=np.linspace(-1,1,na);u=np.linspace(-1,1,nb);t=np.sin(t*np.pi/2)*.35+t*.65;X=np.zeros((na,nb,3));C=np.zeros((na,nb,3))
    for i,x in enumerate(t):
        for j in range(nb):
            th=(j/(nb-1)-.5)*np.pi*1.0;e=max(1-abs(x)**5,0)**.5;y=math.sin(th);h=max(math.cos(th),0)**.72;X[i,j]=(*F.p(x*A,np.sign(y)*abs(y)**.8*Bb*(e*.45+.55)),G+H*h*e);C[i,j]=(238,240,240) if i%2 else (226,230,232)
    grid(M,'plaster',X,C)
    for c,sx,sy in(((0,Bb),2*A+.5,.4),((0,-Bb),2*A+.5,.4),((A,0),.4,2*Bb),((-A,0),.4,2*Bb)): bx(M,'concrete',F.p(*c),F.u,F.v,sx,sy,G-.5,G+.25,(176,176,172))
    if not hero: return
    for i in range(0,na,2):
        for j in range(nb-1): beam(M,'metal',X[i,j]+[0,0,.02],X[i,j+1]+[0,0,.02],.04,(196,202,206)) if np.linalg.norm(X[i,j]-X[i,j+1])>.05 else None
    c=F.p(-A-1.2,0);bx(M,'cladding',c,F.u,F.v,3.0,3.0,G-.3,G+2.8,(204,208,210));n=-F.u;s.addwin(F.p(-A-2.72,0),G+.05,n,1.5,2.3,6,(70,76,84));bx(M,'cladding',F.p(-A+2,-Bb-1.1),F.u,F.v,2.6,1.4,G-.3,G+1.7,(120,128,120));tube(M,'metal',(*F.p(-A+2,-Bb-.5),G+1),(*F.p(-A+2,-Bb+1),G+1.3),.35,.35,(200,204,206))
def velodrome(s,b,M,hero):
    """Thorvald Ellegaard Arena: white membrane over steel arches that stand on splayed legs, translucent wall behind (photos Thorvald Ellegaard Arena)"""
    F=frame_of(b.p);G=b.z+.1;hu=Polygon(F.loc(b.p.convex_hull.exterior.coords));H=13.6;zf=3.0;N=8;A0=45.;WT=(240,241,238)
    w=lambda a:(lambda g:(g.bounds[3]-g.bounds[1])/2)(hu.intersection(LineString([(a,-60),(a,60)])))+.9
    top=lambda a:H*(1-.42*(a/58)**2);prof=lambda x:1-abs(x)**2.1;ns,nf=(21,7) if hero else (9,3);S=np.linspace(-1,1,ns);ar=np.linspace(-A0,A0,N)
    arch=lambda a:np.array([(*F.p(a,x*w(a)),G+zf+(top(a)-zf)*prof(x)) for x in S])
    for i in range(N-1):
        X=np.zeros((nf,ns,3))
        for k,f in enumerate(np.linspace(0,1,nf)):
            a=ar[i]+(ar[i+1]-ar[i])*f;sn=math.sin(math.pi*f);W=w(a)*(1-.05*sn)
            for j,x in enumerate(S): z=zf+1.9*sn;X[k,j]=(*F.p(a,x*W),G+z+(top(a)-z)*prof(x)-1.0*sn*(1-x**4)*(1-.3*abs(a)/58))
        grid(M,'plaster',X,WT)
    for sg in(-1,1): # closed ends
        a0=sg*A0;R0=arch(a0);T=np.linspace(-1,1,ns);X=np.zeros((nf,ns,3));W=w(a0);f=np.linspace(0,1,nf)
        ext=np.array([q for q in shapely.segmentize(hu.exterior,.5).coords if q[0]*sg>=A0-.01]);ext=ext[np.argsort(np.arctan2(ext[:,1],(ext[:,0]-sg*(A0-14))*sg))];l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ext,axis=0),axis=1))];l/=l[-1]
        for j,x in enumerate(T):
            e=np.array([np.interp((x+1)/2,l,ext[:,k]) for k in(0,1)]);r=abs(math.sin(1.5*math.pi*(x+1)));e=e*(1.02-.035*r);a=np.array([a0,x*W])
            for k,q in enumerate(f): c=a+(e-a)*q;zz=G+zf+1.7*r;X[k,j]=(*F.p(*c),R0[j,2]+(zz-R0[j,2])*q**1.5-.5*r*math.sin(math.pi*q))
        grid(M,'plaster',X,WT)
    # wall behind the fabric edge
    r=hu.buffer(-1.5).simplify(.5);c=np.array(shapely.segmentize(shapely.geometry.polygon.orient(r,1).exterior,4.5).coords)
    for a,e in zip(c,c[1:]):
        A,E=F.p(*a),F.p(*e);L=np.linalg.norm(E-A)
        if L<.1: continue
        d=(E-A)/L;n=np.array([d[1],-d[0]]);n=n if n@((A+E)/2-F.c)>0 else -n;z0=min(float(dtm(*A)),float(dtm(*E)),G)-.5;oq(M,'cladding',[(*A,z0),(*E,z0),(*E,G+5.1),(*A,G+5.1)],(*n,0),(186,192,180))
        if hero:
            for x in np.arange(.5,L,1.0): bx(M,'metal',A+d*x+n*.02,d,n,.05,.04,z0,G+5.1,(160,168,158))
            bx(M,'gravel',(A+E)/2+n*.6,d,n,L+.2,1.2,z0,float(dtm(*((A+E)/2+n*.6)))+.14,(230,226,216))
    if not hero: return
    def leg(f,o): # foot f (3d) and outward direction o
        sd=np.array([-o[1],o[0]])
        for k in(-1.7,1.7): q=np.array(f[:2])+sd*k+o*.5;tube(M,'metal',f,(*q,float(dtm(*q))-.1),.19,.17,(226,228,226));bx(M,'concrete',q,sd,o,.8,.8,float(dtm(*q))-.3,float(dtm(*q))+.22,(190,188,182))
        tube(M,'metal',(f[0],f[1],f[2]-.25),(f[0],f[1],f[2]+.35),.42,.42,(220,222,220))
    for a in ar:
        R=arch(a)+[0,0,.1]
        for p,q in zip(R,R[1:]): beam(M,'plaster',p,q,.34,(246,246,244))
        for sg in(0,-1): leg(R[sg]-[0,0,.2],F.v*(-1 if sg==0 else 1))
        for k in range(3,ns-3,3): tube(M,'metal',R[k],R[k]+[0,0,.55],.05,.05,(150,154,156),5)
    for sg in(-1,1):
        for x in(-1/3,1/3):
            a=hu.exterior;t=Point(sg*70,x*26);e=np.array(shapely.ops.nearest_points(a,t)[0].coords[0])*1.01;leg((*F.p(*e),G+zf),F.u*sg)
    # arched entrance with the name, towards the road
    t=F.loc((-1676,270));n_=F.v*sgn(t[1]);d=np.array([-n_[1],n_[0]]);ab=float(np.clip(t[0],-30,30));ab=(ar[:-1]+ar[1:])[np.argmin(abs((ar[:-1]+ar[1:])/2-ab))]/2;p=F.p(ab,sgn(t[1])*(w(ab)-2.4));g=float(dtm(*(p+n_*1.5)))+.1
    bx(M,'metal',p+n_*.9,d,n_,6.2,1.8,g-.3,g+3.1,(66,72,78));[bx(M,'metal',p+n_*.9,d,n_,6.2*math.cos(k),1.9,g+3.1+math.sin(k)*.9-.16,g+3.1+math.sin(k)*.9,(66,72,78)) for k in np.linspace(.15,1.2,6)]
    for i in(-1,0,1): s.addwin(p+d*i*1.85+n_*1.82,g+.02,n_,1.8,2.6,6,(214,216,216),i+5)
    text(M,'THORVALD ELLEGAARD ARENA',p+n_*1.8,d,g+2.74,.42,WHITE,.03,maxw=8)
CUSTOM={49012961:velodrome,49015262:idraetshal,49015263:isstadion,129543243:bowling,166468137:bolbrohallen,1413196525:bubble,190243336:klubhus,421059080:badminton}
