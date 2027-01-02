"""Bridges: every road, path and track is followed over (and under) each bridge, 50 cm at a time, on the surfaces that are really drawn.
python tools/spans.py [data_folder]  ->  steps, holes, slopes, rails off the deck, bridges on the map that are not built. Writes work/spans.json."""
import sys,os,json,numpy as np,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import X0,N0,TILE,read_osm
import bridges as B
from loose import meshes
from shapely.geometry import LineString,Point
def tris(D,x0,n0,x1,n1,cache={}):
    o=[];m=[];nm=[]
    for i in range(int((x0-X0)//TILE),int((x1-X0)//TILE)+1):
        for j in range(int((n0-N0)//TILE),int((n1-N0)//TILE)+1):
            f=f'{D}/tiles/{i}_{j}.glz'
            if f not in cache: cache[f]=[(mat,P[F]) for _,mat,P,F in meshes(f) if mat not in('leaf','hedge')] if os.path.exists(f) else []
            for mat,T in cache[f]:
                lo,hi=T.min(1),T.max(1);k=(hi[:,0]>x0)&(lo[:,0]<x1)&(-lo[:,2]>n0)&(-hi[:,2]<n1)
                if k.any(): o.append(T[k]);m+=[len(nm)]*int(k.sum());nm.append(mat)
    return (np.concatenate(o),np.array(m),nm) if o else (np.zeros((0,3,3)),np.zeros(0,int),[])
def hit(T,x,n):
    """(heights, triangle numbers) straight above and below a point"""
    a,b,c=T[:,0],T[:,1],T[:,2];e1,e2=b-a,c-a;dt=e1[:,0]*e2[:,2]-e1[:,2]*e2[:,0];ok=np.abs(dt)>1e-9;dt=np.where(ok,dt,1);ra,rc=x-a[:,0],-n-a[:,2];s=(ra*e2[:,2]-rc*e2[:,0])/dt;u=(e1[:,0]*rc-e1[:,2]*ra)/dt;k=ok&(s>=-1e-4)&(u>=-1e-4)&(s+u<=1.0002);return (a[:,1]+s*e1[:,1]+u*e2[:,1])[k],np.where(k)[0]
def main(D):
    B.terrain();osm=read_osm();W=[e for e in osm if B._way(e)];U=B.U_;out=[];miss=[]
    for e in W:
        L=LineString(e['g'])
        if e['t'].get('bridge') not in(None,'no') and not L.intersects(U): miss.append((e['t'].get('name') or e['t'].get('highway') or e['t'].get('railway'),round(L.centroid.x,1),round(L.centroid.y,1),round(L.length,1),e['id']))
    for s in B.SITES:
        Z=s.D.buffer(14);x0,n0,x1,n1=Z.bounds;T,M,nm=tris(D,x0,n0,x1,n1);r=dict(name=s.name,k=s.k,at=[round(float(v),1) for v in(s.D.centroid.x,s.D.centroid.y)],ways=[])
        for e in W:
            t=e['t'];L=LineString(e['g']);up=e['id'] not in s.low;rail='railway' in t
            if not L.intersects(s.D.buffer(-.3)): continue
            G=L.intersection(Z)
            for l in getattr(G,'geoms',[G]):
                if l.length<3 or not l.intersects(s.D): continue
                zz=None;P=[];
                for q in np.arange(.25,l.length,.5):
                    p=l.interpolate(q);h,k=hit(T,p.x,p.y)
                    on=s.D.contains(p)
                    if len(h): k=k[h>-50];
                    P.append((q,p.x,p.y,on,h,k))
                # start outside the bridge at the surface nearest the terrain, and follow the surface nearest the last one
                a=[i for i,p in enumerate(P) if len(p[4])]
                if not a: r['ways'].append(dict(way=t.get('name') or t.get('highway') or t.get('railway'),up=up,hole=len(P)*.5));continue
                mid=[i for i in a if P[i][3]];q=P[(mid or a)[len(mid or a)//2]];x_,v_=s.loc(q[1],q[2]);ref=float(s.z(q[1],q[2])) if up else float(s.low_z(x_,np.clip(v_/s.tb(x_),0,1)));h=q[4];z=float(h[np.argmin(np.abs(h-ref))])
                if abs(z-ref)>1: r['ways'].append(dict(way=t.get('name') or t.get('highway') or t.get('railway'),up=up,hole=f'nothing at {ref:.1f}, nearest {z:.1f}'));continue
                st=(mid or a)[len(mid or a)//2];H=np.full(len(P),np.nan);N=['']*len(P)
                for rg in(range(st,len(P)),range(st-1,-1,-1)):
                    c=z
                    for i in rg:
                        h,k=P[i][4],P[i][5];ok=(h<c+.45)&(h>c-.6)
                        if ok.any(): j=np.argmax(np.where(ok,h,-99));H[i]=c=float(h[j]);N[i]=nm[M[k[j]]]
                d=np.abs(np.diff(H));bad=[(round(P[i][1],1),round(P[i][2],1),round(float(H[i+1]-H[i]),2),N[i]+'>'+N[i+1]) for i in np.where(d>(.12 if not rail else .25))[0]];ho=[(round(P[i][1],1),round(P[i][2],1)) for i in np.where(np.isnan(H))[0]]
                r['ways'].append(dict(way=t.get('name') or t.get('highway') or t.get('railway'),rail=rail,up=up,steps=bad,hole=ho,mats=dict(collections.Counter(n for n,p in zip(N,P) if p[3]).most_common(4)),slope=round(float(np.nanmax(np.abs(H[6:]-H[:-6])/3)),2) if len(H)>7 and np.isfinite(H[6:]-H[:-6]).any() else 0))
        out.append(r)
    json.dump(dict(sites=out,missing=miss),open('work/spans.json','w'));S=[(len(w['steps']) if 'steps' in w else 0,w) for r in out for w in r['ways']]
    print(len(out),'bridges',len(S),'ways; with steps',sum(a>0 for a,_ in S),'with holes',sum(bool(w['hole']) for _,w in S));print('on the map but not built',len(miss),miss[:40])
    for r in out:
        for w in r['ways']:
            if w.get('steps') or w['hole']: print(r['k'],r['name'],r['at'],'|',w['way'],'over' if w['up'] else 'under','rail' if w.get('rail') else '',w.get('mats'),'steps',w.get('steps',[])[:3],len(w.get('steps',[])),'holes',(w['hole'][:2],len(w['hole'])) if isinstance(w['hole'],list) else w['hole'],'slope',w.get('slope'))
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'web/data')
