"""How much of each house is real data and how detailed its model is: web/data/coverage.glz, shown from the helicopter.
real: weighted share of facts that come from a source (map, register, local plan, picture) instead of a rule. detail: how finely it is modelled. The two are kept apart."""
import json,gzip,glob,collections
from common import *
WT=dict(outline=20,floors=15,roof=15,wall=15,year=10,colour=10,front=15) # front: windows, doors, shop front seen in a picture
def rate(b):
    t,f=b.t,b.f;e=getattr(b,'fact',None) or {};g=b.gart;k={'outline'};parts=bool(b.parts)
    if g: k|={'floors','year'}
    if 'building:levels' in t or 'height' in t or f.get('Antal etager') or parts or e.get('floors'): k.add('floors')
    if 'roof:shape' in t or f.get('Tagdækning') or parts or e.get('roof') or e.get('rm'): k.add('roof')
    if 'building:material' in t or f.get('Ydervæg') or e.get('wall'): k.add('wall')
    if num(f.get('Opførelsesår')) or t.get('start_date') or e.get('year'): k.add('year')
    if 'building:colour' in t or e.get('wc'): k.add('colour')
    if e.get('win') or e.get('front'): k.add('front')
    return sum(WT[i] for i in k),k
def detail(b,own):
    if own: return 100
    if b.gart: return 90
    if getattr(b,'ty',None) or getattr(b,'unit',None): return 80
    return 70 if b.hero else 45
def run():
    from build import setup
    import landmarks,re
    osm,g,bd=setup();A=[(o['p'],o['t'].get('addr:street','')) for o in osm if o['type']=='node' and 'p' in o and 'addr:housenumber' in o['t'] and o['t'].get('addr:street')];at=STRtree([Point(a[0]) for a in A])
    W=[w for w in g.ways if w['t'].get('name') and w['h'] not in('steps','corridor')];wt=STRtree([w['l'] for w in W])
    own=set(landmarks.CUSTOM)|set(landmarks.SKIPB);ST={};B_=[]
    done=set()
    for fn in glob.glob(ROOT+'/data/facades/searched*.txt'): done|={l.strip() for l in open(fn,encoding='utf8') if l.strip()}
    for b in bd.bs:
        if b.p.area<25 or b.t.get('building') in('shed','garage','garages','carport','roof','greenhouse'): continue
        u=getattr(b,'unit',None);c=Point(b.c);i=at.query_nearest(b.p,max_distance=3,all_matches=False)
        s=u['street'] if u else A[i[0]][1] if len(i) else W[wt.nearest(c)]['t']['name']
        r,k=rate(b);o=(b.id in own or b.id%10**11 in own) and (b.p.area>150 or bool(b.name));d=detail(b,o);pic=bool(getattr(b,'fact',None));h=b.z+b.eave+(0 if b.rs=='flat' else b.rise if b.rise is not None else math.tan(b.pitch)*(obb_(b.p))/2)+.6
        q=np.array(b.p.simplify(.5).exterior.coords)[:-1];B_.append([r,d,1 if pic else 2 if s in done else 0,round(h,1),[round(float(v),1) for x,n in q for v in(x,-n)]])
        e=ST.setdefault(s,{'n':0,'r':0,'d':0,'p':0,'own':0,'c':collections.Counter()});e['n']+=1;e['r']+=r;e['d']+=d;e['p']+=pic;e['own']+=o;e['c'].update(k)
    S=[]
    for s,e in ST.items():
        L=[w['l'] for w in W if w['t']['name']==s and AREA.intersects(w['l'])]
        if not L: continue
        L=sorted(L,key=lambda l:-l.length);tot=sum(l.length for l in L);pts=[]
        for l in L: # one label per 350 m of street
            for x in np.arange(min(175,l.length/2),l.length,350) if l.length>120 or not pts else []:
                p=l.interpolate(x)
                if AREA.contains(p) and all(p.distance(Point(q))>240 for q in pts): pts.append((p.x,p.y))
        if not pts: continue
        z=g.h([p[0] for p in pts],[p[1] for p in pts],True);n=e['n'];S.append({'s':s,'n':n,'r':round(e['r']/n),'d':round(e['d']/n),'p':e['p'],'own':e['own'],'q':int(s in done),'k':[round(100*e['c'][k]/n) for k in WT],'at':[[round(x,1),round(float(a),1),round(-y,1)] for (x,y),a in zip(pts,z)]})
    n=len(B_);T={'n':n,'r':round(sum(b[0] for b in B_)/n),'d':round(sum(b[1] for b in B_)/n),'p':sum(b[2]==1 for b in B_),'q':sum(b[2]!=0 for b in B_)}
    open(ROOT+'/web/data/coverage.glz','wb').write(gzip.compress(json.dumps({'total':T,'facts':list(WT),'streets':S,'b':B_},ensure_ascii=False,separators=(',',':')).encode('utf8'),8,mtime=0))
    print('coverage',T,len(S),'streets');return S
def obb_(p):
    from buildings import obb
    o=obb(p);return min(o[4],22) if o else 8
if __name__=='__main__':
    S=run();print([(s['s'],s['n'],s['r'],s['d'],s['p']) for s in sorted(S,key=lambda s:-s['n'])[:12]])
