s=open('tools/buildings.py',encoding='utf8').read()
# unknown ages come from the nearest known neighbours; house-like shapes get pitched roofs
s=s.replace("    for b in out: attrs(b,ground)\n","""    kn=[b for b in out if num(b.f.get('Opførelsesår'))];kt=STRtree([b.p.centroid for b in kn])
    for b in out:
        b.ny=None
        if b not in kn and kn:
            c=b.p.centroid;ii=sorted(kt.query(c.buffer(90)),key=lambda i:kn[i].p.centroid.distance(c))[:3]
            if len(ii): b.ny=float(np.median([num(kn[i].f['Opførelsesår']) for i in ii]))
    for b in out: attrs(b,ground)
""",1)
s=s.replace("y=num(t.get('start_date')) or (1890","y=num(t.get('start_date')) or getattr(b,'ny',None) or (1890")
s=s.replace("or b.style=='shed' and kind!='allotment_house': rs='flat'","or b.style=='shed' and kind!='allotment_house' and a<30: rs='flat'")
s=s.replace("and kind not in('detached','house','terrace','allotment_house'): rs='flat'","and kind not in('detached','house','terrace','allotment_house') and not(a<260 and not core): rs='flat'")
# passages
s=s.replace("        s.hero_wall(b,M,e,z0,E,top,r,pt,nbtop)\n","""        ps=[]
        for l in s.passages:
            X=LineString([a,a+d*L]).intersection(l)
            if X.geom_type=='Point' and not X.is_empty: ps.append((np.array(X.coords[0])-a)@d)
        for x in sorted(ps):
            w=min(1.9,L/2-.1);x=min(max(x,w+.05),L-w-.05);hh=min(3.3,E-b.z-.5)
            if x-w<.2 and L-x-w<.2 or L>2*w+.3:
                k=dict(e);k.update(b=a+d*(x-w),L=x-w);k2=dict(e);k2.update(a=a+d*(x+w),L=L-x-w)
                for q in(k,k2):
                    if q['L']>.3: s.wall_sub(b,M,q,z0,E,top,r)
                M.quad(mat,pt(x-w,b.z+hh),pt(x+w,b.z+hh),pt(x+w,top),pt(x-w,top),col,[(x-w,b.z+hh),(x+w,b.z+hh),(x+w,top),(x-w,top)]);s.reveal(M,pt,mat,col,x-w,x+w,b.z-.3,b.z+hh,6);return
        s.hero_wall(b,M,e,z0,E,top,r,pt,nbtop)
    def wall_sub(s,b,M,e,z0,E,top,r):
        a,d,n=e['a'],e['d'],e['n'];s.hero_wall(b,M,e,z0,E,top,r,lambda x,z,o=0:(*(a+d*x+n*o),z),None)
""",1)
s=s.replace("        s.shops=[]\n","        s.shops=[];s.passages=[LineString(o['g']) for o in osm if o['t'].get('tunnel')=='building_passage' and 'g' in o and num(o['t'].get('layer'),0)>=0]\n",1)
open('tools/buildings.py','w',encoding='utf8').write(s)
