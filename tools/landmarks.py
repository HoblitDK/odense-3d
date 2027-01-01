"""Landmarks that the general building rules cannot describe. Called from Builder.build (hero and far copies)."""
import math,numpy as np
from common import *
from meshio import tri
GREEN=(112,128,74);OAK=(176,124,84);STEEL=(120,126,128)
MUSEUM=912530995;BIRTH=822368659;CHILD=161173752
RAAD_OLD={380725476,381204087,380725472,380725474}   # the 1883 wing of City Hall, facing Flakhaven
def beam(M,mat,p,q,w,col):
    """square bar between two 3d points (x,n,h)"""
    p,q=np.asarray(p,float),np.asarray(q,float);d=(q-p)/np.linalg.norm(q-p);a=np.cross(d,(0,0,1.));a=a/np.linalg.norm(a) if np.linalg.norm(a)>1e-3 else np.array([1.,0,0]);b=np.cross(d,a);c=[p+a*i*w/2+b*j*w/2 for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]
    for i in range(4):
        u,v=c[i],c[(i+1)%4];M.quad(mat,u,u+q-p,v+q-p,v,col)
def ring(p,step):
    l=LineString(np.array(shapely.geometry.polygon.orient(p,1).exterior.coords));n=max(6,round(l.length/step));return [np.array(l.interpolate(i*l.length/n).coords[0]) for i in range(n)]
def pavilion(s,M,p,G,h,hero,seed,planted=True):
    """H.C. Andersens Hus: curved glass and timber slat walls below a planted roof with a steel edge"""
    p=p.simplify(.1);q=ring(p,1.45);n=len(q);R=np.random.default_rng(seed);ht=h-.55
    for i in range(n):
        a,b=q[i],q[(i+1)%n];L=np.linalg.norm(b-a)
        if L<.2: continue
        d=(b-a)/L;o=np.array([d[1],-d[0]]);solid=(i//5)%4==3
        if hero:
            if solid: M.quad('wood',(*(a-o*.2),G-.5),(*(b-o*.2),G-.5),(*(b-o*.2),G+ht),(*(a-o*.2),G+ht),OAK)
            else:
                lv=[(0,ht)] if ht<4.6 else [(0,3.3),(3.3,ht)]
                for z0,z1 in lv: s.addwin((a+b)/2-o*.22,G+z0+.04,o,L-.04,z1-z0-.06,3 if i%3 else 6,(70,62,54),seed+i)
                M.quad('granite',(*a,G-.5),(*b,G-.5),(*b,G+.05),(*a,G+.05),(120,118,114))
            M.box('wood',a+o*.3,d,o,.11,.34,G-.3,G+ht+.1,OAK)
            if solid or i%2:
                for k in(.33,.66): M.box('wood',a+(b-a)*k+o*.3,d,o,.07,.26,G-.3,G+ht+.1,tuple(c*R.uniform(.86,1.08) for c in OAK))
            if i%4==1 and not solid: 
                z=ht*.5;beam(M,'wood',(*(a+o*.3),G+.2),(*(b+o*.3),G+ht),.09,OAK);beam(M,'wood',(*(b+o*.3),G+.2),(*(a+o*.3),G+ht),.09,OAK)
        else: M.quad('wood_w',(*a,G-.5),(*b,G-.5),(*b,G+h),(*a,G+h),OAK,[(0,0),(L,0),(L,h),(0,h)],uv1=[(0,0),(1,0),(1,1),(0,1)])
    ov=p.buffer(.95);ov=max(polys(ov),key=lambda g:g.area);e=ring(ov,1.45 if hero else 3);m=len(e)
    for i in range(m):
        a,b=e[i],e[(i+1)%m];M.quad('steel',(*a,G+h-.45),(*b,G+h-.45),(*b,G+h+.12),(*a,G+h+.12),STEEL);M.quad('steel',(*b,G+h),(*a,G+h),(*a,G+h+.12),(*b,G+h+.12),STEEL)
        if hero and planted:
            c=a+(np.array(p.centroid.coords[0])-a)*.06;M.box('metal',c,(1,0),(0,1),.04,.04,G+h,G+h+1.05,(150,154,156));b2=b+(np.array(p.centroid.coords[0])-b)*.06;beam(M,'metal',(*c,G+h+1.03),(*b2,G+h+1.03),.035,(150,154,156));beam(M,'metal',(*c,G+h+.55),(*b2,G+h+.55),.015,(150,154,156))
    M.flat('wood',ov,G+h-.45,(206,160,116),True);M.flat('grass',ov,G+h+.05,(235,240,215))
    if hero and planted:
        for w in(.55,.3): # hedge rings on the roof
            k=p.buffer(-math.sqrt(p.area/math.pi)*w)
            for g in polys(k.buffer(.35).difference(k.buffer(-.35))):
                M.flat('hedge',g,G+h+1.0,(118,140,86))
                for r in[g.exterior,*g.interiors]:
                    c=np.array(r.coords)
                    for a,b in zip(c,c[1:]): M.quad('hedge',(*a,G+h),(*b,G+h),(*b,G+h+1),(*a,G+h+1),(100,124,74));
def museum(s,b,M,hero):
    G=b.z+.1;U=unary_union([k.p for k in b.parts]);H=[6.9,7.6,6.3,6.6]
    for k,h in zip(sorted(b.parts,key=lambda k:-k.p.area),H): pavilion(s,M,k.p,G,h,hero,k.id%997)
    for q in polys(b.p.difference(U.buffer(.2)).buffer(-.4).buffer(.4)):
        if q.area>15: pavilion(s,M,Polygon(q.exterior),G,4.1,hero,7,False)
CATH=124203862
def cathedral(s,b,M,hero):
    """the map's measured parts plus west portal, lancets, string courses and clock (details estimated)"""
    del CUSTOM[CATH]
    try: s.build(b,M,hero)
    finally: CUSTOM[CATH]=cathedral
    if not hero: return
    tw=[k for k in b.parts if k.id==379841217]
    if not tw: return
    c=np.array(shapely.minimum_rotated_rectangle(tw[0].p).exterior.coords);G=b.z;BR=(206,140,110);LT=(214,204,186)
    for a,e in zip(c,c[1:]):
        L=np.linalg.norm(e-a);d=(e-a)/L;n=np.array([d[1],-d[0]]);m=(a+e)/2
        if (m+n-np.array(tw[0].p.centroid.coords[0]))@n<0: n=-n
        west=n[0]<-.8
        for z in(G+13,G+19.5,G+27,G+34.5): M.box('brick',m+n*.06,d,n,L+.3,.3,z,z+.35,BR)
        def lancet(x,z,w,h,mat,col,o):
            pts=[(-w/2,z),(w/2,z),(w/2,z+h-w*.866)]+[(-w/2+math.sqrt(max(w*w-(w*.866*t)**2,0)),z+h-w*.866*(1-t)) for t in(.25,.5,.75)]+[(0,z+h)]+[(w/2-math.sqrt(max(w*w-(w*.866*t)**2,0)),z+h-w*.866*(1-t)) for t in(.75,.5,.25)]+[(-w/2,z+h-w*.866)]
            v,f=tri(Polygon(pts));P=np.array([(*(m+d*(x+q[0])+n*o),q[1]) for q in v]);M.add(mat,P,f,v,col);M.add(mat,P,np.asarray(f)[:,::-1],v,col)
        for x in(-L*.27,0,L*.27): lancet(x,G+28.2,1.25,5.2,'brick',(150,88,66),.05);lancet(x,G+28.4,.85,4.6,'wood',(70,62,54),.09)
        for x in(-L*.2,L*.2): lancet(x,G+20.6,1.5,5.2,'brick',(178,112,86),.05)
        if west:
            for i,(w,h) in enumerate([(4.4,6.6),(3.8,6.1),(3.2,5.6)]): lancet(0,G-.1,w,h,'brick',[(150,86,64),(198,130,100),(140,80,60)][i],.1+i*.05)
            lancet(0,G-.1,2.6,5.0,'wood',(84,58,40),.3);M.box('granite',m+n*.9,d,n,4.6,1.8,G-.5,G+.14,(190,186,178))
            for x in(-.62,0,.62): M.box('metal',m+d*x+n*.33,d,n,.05,.04,G+.1,G+4,(40,36,32))
CUSTOM={MUSEUM:museum,CATH:cathedral}
def override(b,parent):
    """fixed facts about single buildings, from photos with a free licence and general references"""
    pid=parent.id if parent else b.id
    if b.id==BIRTH or pid==BIRTH: b.parts=[];b.style='old';b.wm='plaster';b.wc=(232,188,98);b.L=1;b.fh=b.g=2.35;b.eave=2.6;b.rs='hipped';b.rm='tile';b.rc=(168,84,62);b.pitch=math.radians(50);b.rise=None;b.cfg=(2.3,1.25,1.0,.92,0,(186,190,184),.07);b.plain=True
    if b.id==CHILD: b.style='timber';b.L=1;b.fh=b.g=2.3;b.eave=2.5;b.rs='gabled';b.rise=None;b.wm='plaster';b.wc=(226,196,120);b.rm='tile';b.rc=(168,84,62);b.plain=True
    if pid==87551335:
        b.wc=(168,92,72);b.rc=b.rc if b.id!=pid else (90,94,104)
        if b.id in RAAD_OLD: b.raad=True;b.cfg=(3.4,1.7,2.9,1.1,8,(88,64,50),.32);b.L=max(2,round(b.eave/4.6));b.fh=b.g=(b.eave-.35)/b.L
    t=(parent or b).t
    if t.get('building') in('church','cathedral') and 'Domkirke' in str(t.get('name'))+str(t.get('alt_name'))+str(t.get('official_name')) or pid==CATH:
        if parent is None or t.get('building:material')!='copper' and b.t.get('building:material')!='copper': b.wm='brick';b.wc=(168,96,70)
        b.style='b1900'
