"""Ground that the map only calls 'industrial', 'commercial' or 'retail': adds green edges, parking fields with bays and tree strips, and unused grass plots.
Returned as extra map objects, so that the rest of the build treats them like mapped ones. Everything here is ESTIMATED."""
import pickle,collections,shapely
from common import *
import random
rng=random.Random
USE=('industrial','commercial','retail')
def obj(i,p,t,out):
    for q in polys(p):
        if q.area<10: continue
        i[0]-=1;f=lambda r:np.array(r.coords)[:,:2]
        if q.interiors: out.append({'id':i[0],'type':'relation','t':dict(t),'m':[('outer',f(q.exterior))]+[('inner',f(r)) for r in q.interiors]})
        else: g=f(q.exterior);out.append({'id':i[0],'type':'way','t':dict(t),'g':g,'nd':[(i[0],k) for k in range(len(g)-1)]+[(i[0],0)]})
def tree(i,p,out,r): i[0]-=1;out.append({'id':i[0],'type':'node','t':{'natural':'tree','est':'1'},'p':(float(p[0]),float(p[1]))})
def make(osm):
    import landmarks
    from surfaces import W,DRIVE,width
    U=lambda a:unary_union([p for p in a if p is not None and not p.is_empty]) if a else Polygon()
    land=[];bd=[];rd=[];no=[A_BOX.buffer(5)]+[poly_of(o).buffer(5) for o in osm if o['id']==564680096 and o['type']!='node'] # the old town and the real outline of Gartnerbyen
    for o in osm:
        t=o['t'];h=t.get('highway')
        if 'g' in o and h in W and 'tunnel' not in t: rd.append(LineString(o['g']).buffer(width(t)/2+(4.2 if h in DRIVE and h!='service' else 1.3),quad_segs=3))
        if 'g' in o and t.get('railway') in('rail','tram'): rd.append(LineString(o['g']).buffer(4.5,quad_segs=3))
        if o['type']=='node': continue
        k=t.get('landuse') in USE
        if 'building' in t: bd.append(poly_of(o))
        elif k:
            p=poly_of(o)
            if p is not None and p.intersects(AREA): land.append((o['id'],t['landuse'],p))
        elif t.get('landuse') in('grass','recreation_ground','cemetery','village_green','meadow','allotments','forest','railway','construction','flowerbed','brownfield') or 'leisure' in t or t.get('natural') in('water','wood','scrub','grassland','shrubbery') or t.get('amenity') in('parking','fuel','bicycle_parking') or h and t.get('area')=='yes': no.append(poly_of(o))
    for m in landmarks.load_mods():
        if hasattr(m,'surf'): no+=[p for _,p in m.surf(osm)]
    B,R,N=U(bd),U(rd),U(no);used=Polygon();out=[];i=[-10**6];cnt=collections.Counter()
    for id_,lu,p in sorted(land,key=lambda a:a[2].area):
        p=p.intersection(AREA.buffer(-3));r=rng(id_)
        if p.is_empty: continue
        bb=p.buffer(20);free=p.difference(unary_union([B.intersection(bb).buffer(2.2,quad_segs=2),R.intersection(bb),N.intersection(bb),used]));used=used.union(p)
        edge=free.intersection(p.difference(p.buffer(-4.2))).buffer(-.7,quad_segs=2).buffer(.7,quad_segs=2)
        for q in polys(edge.simplify(.1)):
            if q.area<14: continue
            obj(i,q,{'landuse':'grass','est':'1'},out);cnt['edge']+=1
            if r.random()<.7:
                c=q.buffer(-1.25)
                for l in polys(c):
                    st=r.choice([11,14,18])
                    for k in range(1,int(l.exterior.length/2//st)+1): tree(i,l.exterior.interpolate(k*st).coords[0],out,r);cnt['tree']+=1
        fr=p.intersection(B.intersection(bb).buffer(2.1,quad_segs=1)).difference(unary_union([B.intersection(bb).buffer(.05),R.intersection(bb),N.intersection(bb)])) if lu!='industrial' or r.random()<.4 else Polygon()
        for q in polys(fr): # cut the ring round each house into beds of 9-20 m
            x0,y0,x1,y1=q.bounds;st=r.choice([11,15,21])
            for gx in np.arange(x0,x1,st):
                for gy in np.arange(y0,y1,st):
                    if r.random()<.55:
                        for z in polys(q.intersection(box(gx,gy,gx+st-2.5,gy+st-2.5))):
                            if z.area>12: obj(i,z,{'landuse':'grass','est':'1'},out);cnt['bed']+=1
        op=free.difference(unary_union([p.boundary.buffer(4.6),B.intersection(bb).buffer(5,quad_segs=2)])).buffer(-5.6,quad_segs=3).buffer(5.6,quad_segs=3).intersection(free)
        for q in polys(op):
            if q.area<240: continue
            from buildings import obb
            c,u,v,L,w,_=obb(q);rr=rng(id_+int(c[0])*31+int(c[1]));c=np.asarray(c);rect=lambda a,b,s,e:Polygon([c+u*a+v*s,c+u*b+v*s,c+u*b+v*e,c+u*a+v*e])
            if min(L,w)>=14 and rr.random()<(.62 if lu=='industrial' else .85) and q.area<20000:
                n=max(1,int((w+2.6)//19.1));s0=-(n*19.1-2.6)/2
                for k in range(n):
                    s=s0+k*19.1;f=rect(-L/2,L/2,s,s+16.5).intersection(q)
                    for z in polys(f):
                        if z.area>150: obj(i,z,{'amenity':'parking','est':'1'},out);cnt['parking']+=1
                    if k:
                        for z in polys(rect(-L/2+5.5,L/2-5.5,s-2.6,s).intersection(q)):
                            if z.area<24: continue
                            obj(i,z,{'landuse':'grass','est':'1'},out);zc=np.array(z.centroid.coords[0]);h=z.area/2.6/2
                            for a in np.arange(-h+3,h-2,12.5): tree(i,zc+u*a,out,rr);cnt['tree']+=1
            else:
                z=q.buffer(-1.5,quad_segs=3).simplify(.15)
                if z.is_empty: continue
                obj(i,z,{'landuse':'grass','est':'1','yard':'1'},out);cnt['plot']+=1
                x0,y0,x1,y1=z.bounds
                for _ in range(min(60,int(z.area/260))):
                    a=(rr.uniform(x0,x1),rr.uniform(y0,y1))
                    if z.buffer(-2).contains(Point(a)): tree(i,a,out,rr);cnt['tree']+=1
        rest=free.difference(op.buffer(.3)).difference(p.boundary.buffer(4.6)) if lu!='industrial' else Polygon()
        for q in polys(rest.buffer(-2.6,quad_segs=2).buffer(2.4,quad_segs=2)): # left-over corners
            if q.area<70: continue
            rr=rng(int(q.centroid.x)*7+int(q.centroid.y));u=rr.random()
            if u<.45:
                obj(i,q.simplify(.15),{'landuse':'grass','est':'1','yard':'1'},out);cnt['corner']+=1;z=q.buffer(-1.6);x0,y0,x1,y1=q.bounds
                for _ in range(min(40,int(q.area/70))):
                    a=(rr.uniform(x0,x1),rr.uniform(y0,y1))
                    if z.contains(Point(a)): tree(i,a,out,rr);cnt['tree']+=1
            elif u<.85: obj(i,q,{'amenity':'parking','est':'1'},out);cnt['parking']+=1
    for o in list(out): # lamps along the edge of the added car parks
        if o['t'].get('amenity')=='parking' and 'g' in o:
            l=LineString(o['g'])
            for x in np.arange(6,l.length-10,38): q=l.interpolate(x).coords[0];i[0]-=1;out.append({'id':i[0],'type':'node','t':{'highway':'street_lamp','est':'1'},'p':(float(q[0]),float(q[1]))});cnt['lamp']+=1
    print('yards',dict(cnt));return out
def objects(osm):
    import glob
    A=os.environ.get('ODM_AREA','');c=raw('big/yards.pkl') if not A else os.path.join(ROOT,'tools','__pycache__','yards.pkl');k=[A]+[os.path.getmtime(f) for f in(__file__,raw('big/osm.pkl'),*sorted(glob.glob(os.path.join(ROOT,'tools','lm_*.py'))))]
    if os.path.exists(c):
        q,o=pickle.load(open(c,'rb'))
        if q==k: return o
    o=make(osm)
    os.makedirs(os.path.dirname(c),exist_ok=True);pickle.dump((k,o),open(c,'wb'))
    return o
