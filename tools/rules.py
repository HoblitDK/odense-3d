"""Fixed rules, checked at the end of every build, so that a fault that is corrected once cannot come back unseen.
Each rule counts the places that break it and compares with the limit in LIMIT (what is known and accepted; of things in the road about 55 are lamps on bridge decks above a road). Writes work/rules.json; prints RULE BROKEN for the ones over the limit."""
import json,math,os,numpy as np,shapely
from collections import Counter
from shapely.geometry import Point,LineString
LIMIT={'build faults':0,'tall sheds':0,'nearly black':15,'low walls':60,'too steep':12,'higher than measured':25,'things in the road':70,'overlapping houses':60}
ROAD={'residential','tertiary','secondary','unclassified','secondary_link','tertiary_link','living_street','service'}
def xy(p): return round(float(p[0])),round(float(p[1]))
def things(W,road=None,beds=(),laid=None):
    """objects whose foot is on a carriageway, a drive, a cycle track or the middle of a path. road: the real road surface; without it the width is only assumed and verges count as road"""
    P=np.array(W['pts'])[:,:2]*[1,-1];A=[];R=[]
    if road is not None: shapely.prepare(road)
    for y in W['ways']:
        if len(y['p'])<2 or y.get('u'): continue
        l=LineString(P[y['p']]);h=y['h']
        if h in ROAD: A.append(l.buffer(max(.8,y['w']/2-.35),cap_style='flat'));R.append(1)
        elif h in('cycleway','footway','path'): A.append(l.buffer(max(.5,min(y['w'],2.4)/2-.15),cap_style='flat'));R.append(0)
    t=shapely.STRtree(A);o=[]
    for k,L in W['props'].items():
        if k in('car','cover','drain','signal','cyc','pbike','grassy','fountain') or not L: continue
        q=[Point(p[0],-p[2]) for p in L]
        if road is not None: # the whole asphalt surface; a measured tree may stand there in its own bed
            o+=[(k,*xy((p[0],-p[2]))) for p,h in zip(L,shapely.contains_xy(road,[p[0] for p in L],[-p[2] for p in L])) if h and (p[0],round(-p[2],2)) not in beds and (laid is None or (k,p[0],round(-p[2],2)) in laid)] # things of hand-made places stand on their own paving, which covers the road below
        for i in sorted({int(i) for i,j in t.query(q,predicate='within').T if not R[j] or road is None}): o.append((k,*xy((L[i][0],-L[i][2]))))
    return o
def run(bd,W,faults,out='work/rules.json',road=None,beds=(),laid=None):
    import roofs,landmarks
    R={k:[] for k in LIMIT};R['build faults']=list(faults);d=roofs.dsm()
    for b in bd.bs:
        if b.id in landmarks.CUSTOM: continue
        c=b.p.representative_point();q=(b.id,*xy((c.x,c.y)));m=getattr(b,'meas',None)
        if b.style=='shed' and b.eave>9: R['tall sheds'].append(q+(round(float(b.eave),1),))
        if b.p.area<50: continue
        if getattr(b,'wc',None) is not None and np.mean(b.wc)<42: R['nearly black'].append(q)
        if b.style!='shed' and b.eave<2.05 and not b.minh: R['low walls'].append(q)
        if b.style!='shed' and math.degrees(b.pitch)>63: R['too steep'].append(q)
        if m:
            top=max(float(np.min([a*x+w*n+k for a,w,k in P],0).max()) for p,P in m for x,n in [np.array(p.exterior.coords).T])+b.eave
            if top>60: R['higher than measured'].append(q+(round(top,1),))
    B=[b for b in bd.bs if b.p.area>30 and not b.minh and (not b.part or not hasattr(b,'parent'))];t=shapely.STRtree([b.p for b in B])
    for i,j in t.query([b.p for b in B],predicate='intersects').T:
        if i<j and B[i].p.intersection(B[j].p).area>.35*min(B[i].p.area,B[j].p.area): c=B[i].p.centroid;R['overlapping houses'].append((B[i].id,*xy((c.x,c.y)),B[j].id))
    R['things in the road']=things(W,road,beds,laid);bad=[k for k in LIMIT if len(R[k])>LIMIT[k]]
    json.dump({'limit':LIMIT,'count':{k:len(v) for k,v in R.items()},'broken':bad,'places':{k:v[:400] for k,v in R.items()}},open(out,'w',encoding='utf8'),default=str)
    print('rules',{k:f'{len(v)}/{LIMIT[k]}' for k,v in R.items()})
    for k in bad: print('RULE BROKEN',k,len(R[k]),'over',LIMIT[k],R[k][:6])
    return not bad
