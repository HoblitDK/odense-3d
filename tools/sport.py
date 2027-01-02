"""Where people do sport: web/data/sport.json for web/js/sport.js.
Same source and same frames as lm_stadium_pitch.py (OpenStreetMap leisure=pitch/track/playground/fitness_station), so players, lines, nets and goals fit together.
Each ground: k sport, id, x z centre (z = south), u direction of the long axis (x,z), v across (x,z), L W size in metres, y ground height, lit 1/0.
Extra: n number of courts side by side, gw goal width, ga goal line from the centre, ring hoops, pts a running route, poly an outline."""
import sys,json,math,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from lm_stadium_pitch import *
from common import _H as H
from shapely.ops import polygonize
r1=lambda v:round(float(v),1)
def hgt(x,n):
    i,j=int(x-GX),int(n-GN);return round(float(H[min(max(j,0),H.shape[0]-1),min(max(i,0),H.shape[1]-1)]),2)
def main():
    osm=load_osm();P=plan(osm);out=[];seen=set();A=AREA.buffer(-4)
    mast=[Point(o['p']) for o in osm if 'p' in o and o['t'].get('man_made')=='mast' and o['t'].get('tower:type')=='lighting'];mt=STRtree(mast)
    def put(k,o,c,u=(1,0),v=(0,1),L=0,W=0,lit=0,**q):
        out.append(dict(k=k,id=o['id'] if o else 0,x=round(float(c[0]),2),z=round(-float(c[1]),2),u=[round(float(u[0]),4),round(-float(u[1]),4)],v=[round(float(v[0]),4),round(-float(v[1]),4)],L=r1(L),W=r1(W),y=hgt(*c),lit=int(lit),**q))
    for d in P:
        o=d['o'];k=d['k']
        if not o or k in('way','apron','pit','court','run') or 'fr' not in d or o['id'] in seen: continue
        F,L,W=d['fr'],d['L'],d['W'];c=F.c
        if not A.contains(Point(c)): continue
        seen.add(o['id']);t=o['t'];lit=t.get('lit') in('yes','automatic') or len(mt.query(d['p'].buffer(14),predicate='intersects'))>0;q={}
        if k in('soccer','multi'):
            if L<12: continue
            a=L/2-.06 # as in soccer()
            if L>=80: gw,dp=7.32,2.
            elif L>=46: gw,dp=5,1.5
            elif L>=24: gw=3 if L<36 else 5;dp=1.5 if gw>4 else 1.
            else: gw,dp=min(3,W*.4),1.
            q=dict(gw=gw,ga=round(a if L>=24 else a-dp-.3,2));k='football'
        elif k=='basketball': q=dict(ga=round(min(14,L/2-.35)+.25-1.45,2))
        elif k=='tennis': q=dict(n=max(1,round(W/17.5)))
        elif k=='beachvolleyball': q=dict(n=max(1,int(W//11)));k='volley'
        elif k=='skateboard': k='skate';q=dict(rw=round(min(W-1.2,7),2),rh=1.5 if L>18 else .9,ra=round(L/2-3.2 if L>12 else L/2-2.3,2),rl=1.9 if L>18 else 1.1)
        put(k,o,c,F.u,F.v,L,W,lit,**q)
    F=AT
    put('track',None,F.c,F.u,F.v,170,93,0,a0=-41.6,a1=42.8,b=-.8,r=36.5)
    # the table stands along the nearest house wall, as in props.near_ang
    import buildings
    houses=[LineString(o['g']) for o in osm if 'g' in o and o['t'].get('building') and len(o['g'])>3];ht=STRtree(houses)
    for o in osm:
        t=o['t'];p=np.array(o['p']) if 'p' in o else None;g=poly_of(o) if 'g' in o else None
        if t.get('sport')=='table_tennis' and p is not None and A.contains(Point(p)):
            l=houses[ht.nearest(Point(p))];a=l.project(Point(p));r=np.array(l.interpolate(min(a+1,l.length)).coords[0])-np.array(l.interpolate(max(a-1,0)).coords[0]);r/=np.linalg.norm(r) or 1;put('ttable',o,p,r,(-r[1],r[0]),2.74,1.52)
        if t.get('leisure')=='fitness_station':
            c=p if p is not None else np.array(g.centroid.coords[0]) if g is not None else None
            if c is not None and A.contains(Point(c)) and not any(q['k']=='fitness' and math.hypot(q['x']-c[0],q['z']+c[1])<9 for q in out): put('fitness',o,c,L=6 if g is None else min(14,max(3,math.sqrt(g.area))),W=6 if g is None else min(14,max(3,math.sqrt(g.area))),lit=t.get('lit')=='yes')
        if t.get('leisure')=='playground' and t.get('covered')!='yes':
            q=g if g is not None else Point(p).buffer(7) if p is not None else None
            if q is not None and q.area>60 and A.contains(q.centroid): R=q.simplify(.5);R=max(polys(R),key=lambda s:s.area);put('play',o,np.array(R.representative_point().coords[0]),L=math.sqrt(q.area),W=math.sqrt(q.area),poly=[[r1(x),r1(-n)] for x,n in R.exterior.coords[:-1]])
    # running routes: a closed walk on paths round each lake, and the mapped running trail
    ways=[LineString(o['g']) for o in osm if 'g' in o and o['t'].get('highway') in('footway','path','cycleway','pedestrian','track','service','living_street','residential','unclassified') and not num(o['t'].get('layer'),0)<0];wt=STRtree(ways)
    for o in osm:
        if o['t'].get('natural')!='water' or 'g' not in o or o['t'].get('water')=='river': continue
        w=poly_of(o)
        if w is None or w.area<2500 or not A.contains(w.centroid): continue
        near=[ways[i].intersection(w.buffer(90)) for i in wt.query(w.buffer(90),predicate='intersects')];F_=[f for f in polygonize(unary_union(near)) if f.intersection(w).area>30]
        if not F_: continue
        R=max(polys(unary_union(F_)),key=lambda s:s.area);cover=R.intersection(w).area/w.area;l=R.exterior
        print('lake',o['id'],round(w.area),'route',round(l.length),'covers',round(cover,2))
        if cover>.9 and 120<l.length<2200: c=w.centroid.coords[0];put('run',o,c,L=l.length,pts=[[r1(x),r1(-n)] for x,n in l.simplify(.3).coords])
    tr=[LineString(o['g']) for o in osm if 'g' in o and o['t'].get('leisure')=='track' and o['t'].get('sport')=='running' and o['id'] not in ATH and o['t'].get('surface')!='stepping_stones'];m=shapely.line_merge(unary_union(tr)) if tr else None
    for l in getattr(m,'geoms',[m] if m is not None else []):
        if l.length>60 and A.contains(l.centroid): put('run',None,l.interpolate(.5,True).coords[0],L=l.length,lit=1,pts=[[r1(x),r1(-n)] for x,n in l.simplify(.3).coords])
    from collections import Counter
    f=os.path.join('..','web','data','sport.json');json.dump(out,open(f,'w'),separators=(',',':'));print(Counter(q['k'] for q in out),len(out),os.path.getsize(f),'bytes')
if __name__=='__main__': main()
