"""Road markings where they really are, read in the free 2026 aerial photo (GeoDanmark orthophoto 12.5 cm, CC BY 4.0): lines, arrows, zebra bars.
Blue cycle fields were searched for too: every blue patch on a road in the 2026 photo is a car, a cover or shadow, so none are drawn.
python tools/marks.py -> data/marks.json {line:[[x0,n0,x1,n1,width]], shape:[[x,n,x,n,...]]}   No picture is copied into the map. Props.marks() in props.py draws them."""
import os,json,math,sys,numpy as np,shapely
from affine import Affine
from rasterio.features import rasterize,shapes
from scipy import ndimage as nd
import ortho,opendata
from common import *
OUT=os.path.join(ROOT,'data','marks.json')
def load(): return json.load(open(OUT)) if os.path.exists(OUT) else {'line':[],'shape':[]}
def run():
    import surfaces
    G=opendata.geo();E0,N0_=587000,6139800;osm=load_osm();W=[(LineString(o['g']),surfaces.width(o['t'])/2+(4.5 if o['t']['highway'] in surfaces.DRIVE-{'service'} else .8)) for o in osm if 'g' in o and o['t'].get('highway') in(surfaces.DRIVE|{'cycleway'}) and not o['t'].get('tunnel') and not(o['t']['highway']=='service' and o['t'].get('service')=='parking_aisle')]
    wl=[l for l,_ in W];wt=STRtree(wl);B=[g for g,_ in G['Bygning']];bt=STRtree(B);ke=[g for g,_ in G['Vejkant']];kt=STRtree(ke);par=[g for g,_ in G['Parkering'] if g.geom_type in('Polygon','MultiPolygon')];out={'line':[],'shape':[]};cnt=dict(off=0,kerb=0,dir=0)
    for r,f in ortho.files():
        q=r.bounds;bx=box(q.left-E0,q.bottom-N0_,q.right-E0,q.top-N0_)
        if not bx.intersects(AREA): continue
        a=np.moveaxis(r.read([1,2,3]),0,2).astype(np.float32);t=Affine.translation(-E0,-N0_)*r.transform;sh=a.shape[:2]
        road=rasterize([(wl[i].buffer(W[i][1]),1) for i in wt.query(bx)],out_shape=sh,transform=t,fill=0,dtype=np.uint8).astype(bool)
        bl=[(B[i].buffer(.8),1) for i in bt.query(bx)]
        if bl: road&=~rasterize(bl,out_shape=sh,transform=t,fill=0,dtype=np.uint8).astype(bool)
        g=a.min(2);med=nd.zoom(nd.median_filter(nd.zoom(g,.25,order=1),size=9),(sh[0]/round(sh[0]*.25),sh[1]/round(sh[1]*.25)),order=1)[:sh[0],:sh[1]]
        if med.shape!=sh: med=np.pad(med,((0,sh[0]-med.shape[0]),(0,sh[1]-med.shape[1])),'edge')
        sat=a.max(2)-g;m=road&(g>med*1.2+10)&(g>95)&(sat<48);l,n=nd.label(m,np.ones((3,3)));k=nd.sum(m,l,np.arange(1,n+1));S=nd.find_objects(l)
        xy=lambda y,x:(t.c+(x+.5)*.125,t.f-(y+.5)*.125)
        def near_dir(p,far=9):
            i=wt.query_nearest(Point(p),max_distance=far,all_matches=False)
            if not len(i): return None
            L=wl[i[0]];u=L.project(Point(p));c=np.array(L.interpolate(min(u+1,L.length)).coords[0])-np.array(L.interpolate(max(u-1,0)).coords[0]);return c/(np.linalg.norm(c)+1e-9)
        def rect(P):
            c=P.mean(0);d=P-c;w,v=np.linalg.eigh(np.cov(d.T)+np.eye(2)*1e-6);e=v[:,1];h=v[:,0];s,o=d@e,d@h;L=np.percentile(s,99)-np.percentile(s,1)+.12;Wd=len(P)*.0156/max(L,.1);sp=np.percentile(o,95)-np.percentile(o,5)+.12;return c+e*(np.percentile(s,99)+np.percentile(s,1))/2,e,L,Wd,sp
        for i in np.nonzero((k>=14)&(k<5000))[0]:
            s=S[i];y,x=np.nonzero(l[s]==i+1);P=np.c_[xy(y+s[0].start,x+s[1].start)];c,e,L,Wd,sp=rect(P)
            d=near_dir(c)
            if d is None: cnt['off']+=1;continue
            al=abs(e@d)
            parts=[(c,e,L,Wd,sp)]
            if L>7: # long lines may bend: take them in pieces
                u=(P-c)@e;parts=[rect(P[(u>=b)&(u<b+5.01)]) for b in np.arange(u.min(),u.max(),5) if ((u>=b)&(u<b+5.01)).sum()>8]
            for c,e,L,Wd,sp in parts:
                if .07<Wd<.8 and sp<Wd*1.55+.14 and L>max(.9,1.9*Wd):
                    al=abs(e@d)
                    if not(al>.96 or al<.26): cnt['dir']+=1;continue
                    if al>.96 and Wd<.36 and kt.query_nearest(Point(c),max_distance=.55,all_matches=False).size: cnt['kerb']+=1;continue
                    out['line'].append([round(float(v),2) for v in(*(c-e*L/2),*(c+e*L/2),min(max(Wd,.1),.6))])
                elif len(parts)==1 and 1.8<L<7.6 and .3<sp<1.7 and k[i]*.0156>.35 and k[i]*.0156/(L*sp)<.72 and al>.97:
                    z=(l[s]==i+1);z=nd.binary_closing(np.pad(z,2));tt=Affine.translation(t.c+(s[1].start-2)*.125,t.f-(s[0].start-2)*.125)*Affine.scale(.125,-.125)
                    for gj,_ in shapes(z.astype(np.uint8),mask=z,transform=tt):
                        p=Polygon(gj['coordinates'][0]).simplify(.1)
                        if p.area>.3 and p.is_valid: out['shape'].append([round(v,2) for q_ in list(p.exterior.coords)[:-1] for v in q_])
        print(os.path.basename(f),{k:len(v) for k,v in out.items()},cnt,flush=True)
    json.dump(out,open(OUT,'w'),separators=(',',':'));print(os.path.getsize(OUT)//1000,'kB')
if __name__=='__main__': run()
