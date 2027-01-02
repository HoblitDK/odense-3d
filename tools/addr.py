"""Addresses for the search box: every house number from the official register (Danmarks Adresseregister, by way of OpenStreetMap) inside the map, and the spot on its own street to stand at.
python tools/addr.py [data_folder]   writes addr.glz: [[street, postcode, [number, x, z, heading], ...], ...]   heading looks at the door"""
import sys,os,gzip,json,math,re,collections,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import read_osm
from shapely.geometry import LineString,Point
from shapely import STRtree
def main(D):
    W=json.loads(gzip.open(D+'/world.glz').read());Q=np.array([p[:2] for p in W['pts']],float);ty=W['tiles'];x0,x1,n0,n1=W['extent'];T=W['tile'];by=collections.defaultdict(list);every=[]
    for w in W['ways']:
        l=LineString(Q[w['p']])
        if w['h'] in('steps','corridor'): continue
        every.append((l,w));by[w.get('n','')].append((l,w))
    tr=STRtree([l for l,_ in every]);O=collections.defaultdict(dict);far=miss=0
    for o in read_osm():
        t=o['t'];s,h=t.get('addr:street'),t.get('addr:housenumber')
        if not s or not h or 'p' not in o: continue
        x,z=o['p'][0],-o['p'][1];p=Point(x,z)
        if f'{int((x-x0)//T)}_{int((-z-n0)//T)}' not in ty: continue
        c=sorted(((l.distance(p),i) for i,(l,w) in enumerate(by.get(s,[]))))
        if c and c[0][0]<70: l,w=by[s][c[0][1]]
        else:
            i=tr.nearest(p);l,w=every[i];miss+=1
            if l.distance(p)>60: far+=1;continue
        q=l.interpolate(l.project(p));d=np.array([x-q.x,z-q.y]);L=np.hypot(*d);u=d/L if L>.1 else np.array([1,0.]);s_=max(0,min(w['w']/2-.9,L-4));a=q.x+u[0]*s_,q.y+u[1]*s_
        O[(s,t.get('addr:postcode','')[:4])][h.upper().replace(' ','')]=[round(a[0],1),round(a[1],1),round(math.atan2(-(z-a[1]),x-a[0]),2)]
    key=lambda h:(int(re.match(r'\d+',h)[0]) if re.match(r'\d+',h) else 0,h)
    R=[[s,pc,*[[h,*v] for h,v in sorted(H.items(),key=lambda q:key(q[0]))]] for (s,pc),H in sorted(O.items())]
    b=gzip.compress(json.dumps(R,separators=(',',':'),ensure_ascii=False).encode(),9,mtime=0);open(D+'/addr.glz','wb').write(b);print('addresses',sum(len(r)-2 for r in R),'streets',len(R),len(b)//1000,'kB; on a neighbouring way',miss,'left out',far)
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'web/data')
