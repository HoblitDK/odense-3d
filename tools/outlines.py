"""Measured house outlines from GeoDanmark instead of the drawn ones from OpenStreetMap.

A merged town block becomes its real houses and back buildings, and sheds and garages that were missing are added. The names, uses
and floors from OpenStreetMap are kept. Landmarks, churches, Gartnerbyen and buildings drawn in parts keep their own outline.
"""
import os,numpy as np,shapely
from shapely.geometry import Polygon,LineString
from shapely.ops import unary_union
from shapely.strtree import STRtree
import opendata
from common import poly_of,inside,dtm,B_BOX,A_BOX,num,polys
LOG={}
ODD={'church','cathedral','chapel','roof','carport','construction','stadium','grandstand','greenhouse','train_station','parking','bridge','no'}
def height(p):
    """median height over the ground in the height model"""
    import roofs
    c=roofs.cells(p,.4);return float(np.median(c[:,2]-dtm(c[:,0],c[:,1]))) if c is not None and len(c) else 0.
def apply(osm):
    """new list of map objects with measured outlines. Each carries 'geo': 1 whole house, 2 one of several in a block, 3 not in the map before"""
    if not os.path.exists(opendata.O+'geo.pkl') or os.environ.get('ODM_OLD'): return osm
    import landmarks
    part=[poly_of(o) for o in osm if o['type']!='node' and 'building:part' in o['t'] and ('height' in o['t'] or 'building:levels' in o['t']) and o["id"] not in landmarks.OWNPARTS];part=[p.representative_point() for p in part if p is not None];pt=STRtree(part) if part else None
    G=[(shapely.force_2d(g),a) for g,a in opendata.geo()['Bygning']];G=[(g if g.is_valid else g.buffer(0),a) for g,a in G];G=[(g,a) for g,a in G if g.geom_type=='Polygon' and g.area>3.2];gt=STRtree([g for g,_ in G])
    fixed=set(landmarks.CUSTOM)|set(landmarks.SKIPB)|landmarks.KEEP|set(getattr(landmarks,'OWN',()));out=[];own=[None]*len(G);B=[]
    for o in osm:
        t=o['t']
        if o['type']=='node' or 'building' not in t or 'building:part' in t: out.append(o);continue
        p=poly_of(o)
        if p is None or not inside(p.centroid.x,p.centroid.y): out.append(o);continue
        fix=o['id'] not in landmarks.GEO and (o['id'] in fixed or t['building'] in ODD or B_BOX.contains(p.centroid) or pt is not None and len(pt.query(p,predicate='contains'))>0 or o['id'] in landmarks.NAMED or t.get('name')=='Odense Koncerthus')
        B.append([o,p,fix,[]])
    bt=STRtree([b[1] for b in B]);lone=[]
    for i,(g,a) in enumerate(G):
        k=[(B[j][1].intersection(g).area,j) for j in bt.query(g,predicate='intersects')];tot=sum(v for v,_ in k);v,j=max(k,default=(0,0))
        if v>.4*g.area: B[j][3].append(i)
        elif tot<.25*g.area and not B_BOX.buffer(6).contains(g.centroid): lone.append(i)
    n=dict(one=0,split=0,pieces=0,kept=0,gone=0,new=0)
    for o,p,fix,L in B:
        cov=sum(G[i][0].intersection(p).area for i in L)/p.area
        if fix: out.append(o);n['kept']+=1;continue
        if cov<.62:
            if p.area>8 and height(p)<1.5 and o['t']['building'] not in('construction',): n['gone']+=1;continue # nothing stands there in the height model of 2023-26
            out.append(o);n['kept']+=1;continue
        L=sorted(L,key=lambda i:-G[i][0].area)
        if o['id']==2080274: # drawn as one house in both maps
            import lm_hojhus
            for k,g,t in lm_hojhus.pieces(G[L[0]][0]): out.append(mk(o['id']+k*10**11,g,t,2))
            n['split']+=1;n['pieces']+=3;continue
        for k,i in enumerate(L):
            g=G[i][0].simplify(.05);t={q:v for q,v in o['t'].items() if q not in('height','roof:height')}
            if k and g.area<32 and t['building'] not in('garage','garages','shed'): t={'building':'shed'}
            elif len(L)>1 and g.area<.6*p.area: t.pop('name',None)
            out.append(mk(o['id']+k*10**11,g,t,1 if len(L)==1 else 2))
        n['one' if len(L)==1 else 'split']+=1;n['pieces']+=len(L)
    for i in lone:
        g,a=G[i];g=g.simplify(.05)
        if g.area<5 or not inside(g.centroid.x,g.centroid.y): continue
        h=height(g)
        if h<1.4: continue
        id=5*10**9+int(a['id_lokalid'])%(4*10**9) if str(a.get('id_lokalid','')).isdigit() else 5*10**9+i
        if g.area>60 and 12.566*g.area/g.length**2>.97 and 970<g.centroid.x<1120 and 150<g.centroid.y<270: landmarks.CUSTOM[id]=landmarks.round_
        out.append(mk(id,g,{'building':'shed' if g.area<34 or h<2.9 and g.area<60 else 'yes'},3));n['new']+=1
    W=[LineString(o['g']) for o in osm if o['type']=='way' and 'highway' in o['t'] and o['t']['highway'] not in('steps','corridor','elevator') and 'g' in o and len(o['g'])>1 and 'tunnel' not in o['t'] and num(o['t'].get('layer'),0)>=0];wt=STRtree(W)
    for k,o in enumerate(out): # a wall that reaches into a narrow lane is moved back so the lane stays open
        if not o.get('geo') or 'building' not in o['t']: continue
        p=poly_of(o);q=[W[i] for i in wt.query(p,predicate='dwithin',distance=1.2) if not W[i].intersects(p)]
        if not q: continue
        r=max(polys(p.difference(unary_union([l.buffer(1.2) for l in q]))),key=lambda v:v.area,default=None)
        if r is not None and r.area>.8*p.area: out[k]=mk(o['id'],r.simplify(.05),o['t'],o['geo']);n['shaved']=n.get('shaved',0)+1
    out=single(out,landmarks,n);LOG.update(n);return out
def single(out,landmarks,n):
    """no two houses in the same place: the same house from both maps is kept once, a house inside another one is cut out of it"""
    I=[];P=[];own=lambda o:o['id'] in landmarks.CUSTOM
    for i,o in enumerate(out):
        t=o['t']
        if o['type']=='node' or 'building' not in t or 'building:part' in t or t['building'] in('roof','carport','bridge','grandstand','no','stadium') or num(t.get('min_height'),0) or num(t.get('building:min_level'),0) or num(t.get('layer'),0): continue
        p=poly_of(o)
        if p is not None and p.area>6 and inside(p.centroid.x,p.centroid.y): I.append(i);P.append(p if p.is_valid else p.buffer(0))
    gone=set();new={};t=STRtree(P);R=sorted({(min(a,b),max(a,b)) for a,b in t.query(P,predicate='intersects').T.tolist() if a!=b})
    for a,b in R:
        if a in gone or b in gone: continue
        if P[a].area<P[b].area: a,b=b,a
        v=P[a].intersection(P[b]).area
        if v<.3*P[b].area: continue
        A,B=out[I[a]],out[I[b]]
        if own(A) and own(B): continue
        if v>.7*P[a].area: # the same house twice
            k=lambda o,p:(own(o),bool(o['t'].get('name')),bool(o.get('geo')),p.area);gone.add(b if k(A,P[a])>=k(B,P[b]) else a);n['twice']=n.get('twice',0)+1;continue
        if own(A): gone.add(b);n['inside']=n.get('inside',0)+1;continue
        r=max(polys(P[a].difference(P[b].buffer(.02)).buffer(-.4,join_style='mitre').buffer(.4,join_style='mitre')),key=lambda v:v.area,default=None)
        if r is None or r.area<.3*P[a].area: gone.add(b);n['inside']=n.get('inside',0)+1;continue
        P[a]=r.simplify(.05);new[a]=1;n['cut']=n.get('cut',0)+1
    for a in new:
        if a not in gone: o=out[I[a]];out[I[a]]=mk(o['id'],P[a],o['t'],o.get('geo') or 1)
    g={I[a] for a in gone};return [o for i,o in enumerate(out) if i not in g]
def mk(id,g,t,k):
    r=[np.array(g.exterior.coords)]
    if not g.interiors: return {'id':id,'type':'way','t':t,'g':r[0],'geo':k}
    return {'id':id,'type':'relation','t':t,'m':[('outer',r[0])]+[('inner',np.array(q.coords)) for q in g.interiors if Polygon(q).area>1.5],'geo':k}
