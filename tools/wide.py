"""Surroundings of the detailed map, for the view from the air: terrain, painted ground, 30,000 simple houses, trees.
Writes web/data/wide.glz (one binary file) and web/data/wide.webp. Heights DHM (CC BY 4.0), map OpenStreetMap (ODbL). House heights, colours and garden trees are ESTIMATED."""
import io,sys,gzip,json,struct,concurrent.futures as cf,requests
from common import *
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates,gaussian_filter,zoom
WX,WN0,WN1,G=3608,-2600,2504,16 # grid lines fall on the edges of the detailed squares
OUT=os.path.join(ROOT,"web","data");rng=np.random.default_rng
def terrain():
    f=raw('wide/h16.npy')
    if os.path.exists(f): return np.load(f)
    xs=np.arange(-WX,WX+1,G);ns=np.arange(WN0,WN1+1,G);gx,gn=np.meshgrid(xs,ns);lo,la=Transformer.from_crs(25832,4326,always_xy=True).transform(gx+OE,gn+ON);Z=14;n=2**Z
    tx=(lo+180)/360*n;ty=(1-np.arcsinh(np.tan(np.radians(la)))/np.pi)/2*n;a,b,c,d=int(tx.min()),int(tx.max()),int(ty.min()),int(ty.max());M=np.zeros(((d-c+1)*512,(b-a+1)*512),np.float32)
    def g(t):
        r=requests.get(f'https://tiles.mapterhorn.com/{Z}/{t[0]}/{t[1]}.webp',timeout=40,headers={'User-Agent':'odm-build/1.0'});r.raise_for_status();q=np.asarray(Image.open(io.BytesIO(r.content)).convert('RGB'),np.float32);return t,q[...,0]*256+q[...,1]+q[...,2]/256-32768
    with cf.ThreadPoolExecutor(8) as ex:
        for (x,y),q in ex.map(g,[(x,y) for x in range(a,b+1) for y in range(c,d+1)]): M[(y-c)*512:(y-c+1)*512,(x-a)*512:(x-a+1)*512]=q
    H=map_coordinates(gaussian_filter(M,1),[(ty-c)*512-.5,(tx-a)*512-.5],order=1).astype(np.float32);np.save(f,H);return H
def load():
    out=[]
    for e in json.load(open(raw('wide/osm_wide.json'),encoding='utf8'))['elements']:
        t=e.get('tags') or {};o={'id':e['id'],'t':t};c=lambda g:(lambda a:np.c_[a[0]-OE,a[1]-ON])(T.transform(*np.array([(q['lon'],q['lat']) for q in g if q]).T))
        if e['type']=='way':
            if not e.get('geometry') or len([q for q in e['geometry'] if q])<2: continue
            o['g']=c(e['geometry'])
        else: o['m']=[(m.get('role'),c(m['geometry'])) for m in e.get('members',[]) if m.get('geometry') and len([q for q in m['geometry'] if q])>1]
        out.append(o)
    return out
def rect(p):
    r=p.minimum_rotated_rectangle
    if r.geom_type!='Polygon': return None
    c=np.array(r.exterior.coords);u,v=c[1]-c[0],c[2]-c[1];l,w=np.hypot(*u),np.hypot(*v);a=math.atan2(u[1],u[0])
    if w>l: l,w,a=w,l,a+math.pi/2
    m=c[:4].mean(0);return m[0],m[1],l,w,a,p.area/max(l*w,1e-6)
def split(p,n=0):
    """cut an L, T or U shaped house into near rectangles, so each wing gets its own ridge"""
    r=rect(p)
    if r is None or p.area<14: return []
    if r[5]>.86 or n>4: return [r]
    c=np.array(shapely.geometry.polygon.orient(p).exterior.coords)[:-1];best=None
    for i in range(len(c)):
        a,b,d=c[i-1],c[i],c[(i+1)%len(c)];u,v=b-a,d-b
        if u[0]*v[1]-u[1]*v[0]<-.1*np.hypot(*u)*np.hypot(*v):
            for w in(u,-v):
                w=w/max(np.hypot(*w),1e-6);q=shapely.ops.split(p,LineString([b-w*.01-w*0,b+w*200]).union(LineString([b-w*.02,b])) if 0 else LineString([b-w*.05,b+w*200]))
                q=[g for g in q.geoms if g.area>1]
                if len(q)<2: continue
                s=sum(g.area*min(1,(rect(g) or (0,)*6)[5]) for g in q)/p.area
                if best is None or s>best[0]: best=(s,q)
    if best is None: return [r]
    return [z for g in best[1] for z in split(g,n+1)]
def main():
    H=terrain();hn,hw=H.shape;hf=lambda x,n:map_coordinates(H,[(np.asarray(n)-WN0)/G,(np.asarray(x)+WX)/G],order=1,mode='nearest')
    # the detailed terrain decides the heights along the seam
    D=np.load(raw('big/dtm_1m.npy'))
    E1=AREA.buffer(1);shapely.prepare(E1)
    for i in range(hw):
        for j in range(hn):
            x,n=-WX+i*G,WN0+j*G
            if E1.contains(Point(x,n)): H[j,i]=D[int(n-GN),int(x-GX)]
    E=load();S=2.5;SS=2;W_,H_=int(2*WX/S)*SS,int((WN1-WN0)/S)*SS;k=SS/S;im=Image.new('RGB',(W_,H_),(104,124,72));d=ImageDraw.Draw(im);R=np.random.default_rng(5)
    px=lambda c:[((x+WX)*k,(WN1-n)*k) for x,n in np.asarray(c)[:,:2]]
    def fill(p,col):
        for q in getattr(p,'geoms',[p]):
            if q.geom_type=='Polygon' and q.area>1: d.polygon(px(q.exterior.coords),fill=col)
            # islands stay covered: small from the air
    LU={'residential':(98,118,66),'industrial':(150,147,140),'commercial':(150,147,140),'retail':(152,149,143),'forest':(52,78,36),'grass':(98,128,58),'meadow':(122,138,76),'recreation_ground':(96,130,60),'allotments':(92,112,58),'construction':(158,140,112),'railway':(128,120,110),'cemetery':(88,118,58),'farmyard':(140,134,118),'religious':(120,128,90),'greenfield':(120,134,80),'flowerbed':(110,110,80)}
    NA={'wood':(52,78,36),'scrub':(74,98,48),'water':(44,66,72),'wetland':(86,104,62),'grassland':(112,134,70),'sand':(190,178,145),'shrubbery':(74,98,48)}
    LE={'park':(96,128,58),'pitch':(88,140,62),'garden':(92,122,58),'playground':(150,142,118),'sports_centre':(108,128,80),'track':(170,92,70),'swimming_pool':(90,160,180)}
    P=[];water=[];woods=[]
    for o in E:
        t=o['t']
        if 'building' in t or 'highway' in t or 'railway' in t: continue
        L=t.get('landuse');c=None
        if L in('farmland','farm','orchard'): c=[(150,148,88),(118,138,70),(168,156,104),(128,118,84),(106,134,62)][int(R.integers(5))]
        c=c or LU.get(L) or NA.get(t.get('natural')) or LE.get(t.get('leisure')) or ((126,126,124) if t.get('amenity')=='parking' else None)
        if c is None: continue
        try: p=poly_of(o)
        except Exception: p=None
        if p is None or p.is_empty: continue
        P.append((p.area,c,p));
        if L=='forest' or t.get('natural') in('wood','scrub'): woods.append((p,t.get('natural')=='scrub'))
    low={LU[q] for q in('residential','industrial','commercial','retail')};P.sort(key=lambda q:-q[0])
    for a,c,p in P:
        if c in low: fill(p,c)
    # paved yards where houses stand close, gardens elsewhere
    fm=Image.new('L',(W_//8,H_//8),0);fd=ImageDraw.Draw(fm)
    for o in E:
        if 'building' in o['t'] and 'g' in o: fd.polygon([(a/8,b/8) for a,b in px(o['g'])],fill=255)
    den=np.clip((gaussian_filter(np.asarray(fm,np.float32)/255,4)-.2)/.16,0,1);im.paste(Image.new('RGB',im.size,(112,112,98)),mask=Image.fromarray((den*200).astype('uint8')).resize(im.size,Image.BILINEAR));d=ImageDraw.Draw(im)
    for a,c,p in P:
        if c not in low: fill(p,c)
    B=[];roads=[]
    for o in E:
        t=o['t']
        if t.get('waterway') and 'g' in o: d.line(px(o['g']),fill=NA['water'],width=max(2,int((12 if t['waterway']=='river' else 4)*k)),joint='curve')
    for o in E:
        t=o['t']
        if 'g' not in o or t.get('tunnel')=='yes': continue
        if 'railway' in t: d.line(px(o['g']),fill=(134,124,112),width=max(2,int(4*k)));continue
        h=t.get('highway')
        if h: w={'motorway':11,'trunk':10,'primary':10,'secondary':9,'tertiary':7.5,'residential':6,'unclassified':6,'service':3.6,'cycleway':2.6,'pedestrian':5,'living_street':5}.get(h,6);roads.append((w,o['g'],(168,164,156) if h in('pedestrian','living_street') else (118,118,118)))
    for w,g,c in sorted(roads,key=lambda q:q[0]): d.line(px(g),fill=c,width=max(1,int(w*k)),joint='curve')
    hb=Image.new('L',(WX*2//4,(WN1-WN0)//4),0);db=ImageDraw.Draw(hb)
    foot=[]
    for o in E:
        t=o['t'];b=t.get('building')
        if not b or b in('roof','construction','bridge'): continue
        try: p=poly_of(o)
        except Exception: p=None
        if p is None or p.is_empty: continue
        for p in getattr(p,'geoms',[p]):
            if p.geom_type!='Polygon' or p.area<9: continue
            c=p.centroid
            if inside(c.x,c.y) or abs(c.x)>WX-20 or not WN0+20<c.y<WN1-20: continue
            q=Polygon(p.exterior).simplify(.35)
            if q.geom_type!='Polygon' or not q.is_valid or q.area<8: continue
            r=rng(o['id']);A=q.area;dc=math.hypot(c.x-900,c.y-60);lv=num(t.get('building:levels'));flat=b in('industrial','commercial','retail','warehouse','office','school','hospital','university','garages','garage','carport','greenhouse','sports_centre','supermarket') or A>900
            small=b in('shed','garage','carport','allotment_house','hut','greenhouse','garages') or A<38
            if lv: h=lv*2.9
            elif small: h=2.3
            elif b in('church',): h=9;flat=False
            elif b in('apartments','dormitory','hotel'): h=[8.8,11.6,11.6,14.5][int(r.integers(4))]
            elif flat and A>900: h=[4.5,6,7.5,9][int(r.integers(4))]
            elif dc<1150 and A>70: h=[5.8,8.7,8.7,11.6][int(r.integers(4))];flat=flat and A>900
            else: h=2.9+(2.3 if r.random()<.3 else 0)
            if b=='allotment_house': flat=False
            h=min(float(num(t.get('height')) or h),60)
            w=[(150,86,66),(158,98,76),(196,172,128),(206,196,176),(222,218,208),(172,120,92),(184,160,120)][int(r.integers(7))];f=[(168,74,50),(156,70,50),(178,86,58),(76,78,82),(64,64,68),(112,84,70)][int(r.choice(6,p=[.26,.18,.16,.2,.12,.08]))]
            if flat: f=[(92,94,96),(108,108,106),(78,80,84)][int(r.integers(3))];w=w if A<900 else [(150,86,66),(188,188,184),(160,160,158),(196,178,142),(210,208,202)][int(r.integers(5))]
            if b=='greenhouse': w=f=(190,206,204)
            z=float(hf([c.x],[c.y])[0]);zb=min(float(hf([v[0]],[v[1]])[0]) for v in q.exterior.coords[:-1][:12])
            B.append((q,z,zb,h,w,f,[] if flat or small and b!='allotment_house' else split(q)));foot.append(q);rh=0 if flat else 3;db.polygon([((x+WX)/4,(WN1-n)/4) for x,n in q.exterior.coords],fill=int(min(255,(h+rh)*2.5)))
            d.polygon(px(q.exterior.coords),fill=(110,108,100))
    # trees: dense in woods, scattered in gardens
    bt=STRtree([q.buffer(1.5) for q in foot]);rt=STRtree([LineString(g).buffer(w/2+1) for w,g,c in roads]);tr=[]
    for p,sc in woods:
        n=int(min(700,p.area/(90 if sc else 62)));a,b,c,e=p.bounds;m=int(n*p.envelope.area/max(p.area,1))+4;x=R.uniform(a,c,min(m,20000));y=R.uniform(b,e,len(x));pts=shapely.points(x,y);ok=shapely.contains(p,pts)
        for q,X,Y in zip(pts[ok],x[ok],y[ok]): tr.append((X,Y,R.uniform(2.5,4.5) if sc else R.uniform(8,15)))
    for q in foot:
        if R.random()<.55:
            a=R.uniform(0,6.28);c=q.centroid;D_=math.sqrt(q.area)*.6+R.uniform(4,12);tr.append((c.x+D_*math.cos(a),c.y+D_*math.sin(a),R.uniform(4,10)))
    TR=np.array(tr);pts=shapely.points(TR[:,0],TR[:,1]);bad=np.zeros(len(TR),bool)
    for st in(bt,rt): bad[st.query(pts,predicate='within')[0]]=True
    bad|=(abs(TR[:,0])>WX-30)|(TR[:,1]<WN0+30)|(TR[:,1]>WN1-30)|shapely.contains_xy(AREA.buffer(3),TR[:,0],TR[:,1]);TR=TR[~bad]
    im=im.resize((W_//SS,H_//SS),Image.LANCZOS);a=np.asarray(im,np.float32).copy();sh=np.asarray(fm.resize(im.size,Image.BILINEAR),np.float32)/255;a*=(1-.42*np.clip(gaussian_filter(sh,2.2)*1.5,0,1))[...,None];nz=sum(zoom(R.normal(size=(H_//SS//s+2,W_//SS//s+2)),s,order=1)[:H_//SS,:W_//SS]*w for s,w in((2,4),(9,5),(40,6)));a=np.clip(a+nz[...,None]*np.array([1,1,.7]),0,255).astype('uint8');Image.fromarray(a).save(OUT+'/wide.webp',quality=82,method=6)
    o=bytearray();h16=lambda v:int(round(v*100))
    o+=struct.pack('<8i',hw,hn,G,-WX,WN0,len(B),len(TR),hb.size[0]);o+=np.round(H*100).astype('<i2').tobytes();o+=np.asarray(hb).tobytes()
    u=[]
    for q,z,zb,h,w,f,rr in B:
        c=np.array(shapely.geometry.polygon.orient(q).exterior.coords)[:-1];ox,on=c[0];u+=[len(c),len(rr),int(round(ox*5)),int(round(on*5)),h16(z),h16(zb-.4),h16(h),w[0]<<8|w[1],w[2]<<8|f[0],f[1]<<8|f[2]]
        for x,n in c: u+=[int(round(x*5-ox*5)),int(round(n*5-on*5))]
        for r in rr: u+=[int(round(r[0]*5-ox*5)),int(round(r[1]*5-on*5)),int(round(r[2]*5)),int(round(r[3]*5)),int(round(math.atan2(math.sin(r[4]),math.cos(r[4]))*5000))]
    u=np.array(u)&0xffff;o+=struct.pack('<i',len(u));o+=u.astype('<u2').tobytes();t=np.round(np.c_[TR[:,0]*5,TR[:,1]*5,hf(TR[:,0],TR[:,1])*100,TR[:,2]*100]).astype('<i2');o+=t[np.lexsort((t[:,1]//3000,t[:,0]//3000))].tobytes()
    # roads as strips with sharp edges
    rs=[];nr=0
    for w,g,c in roads:
        L=LineString(g).simplify(.3).intersection(box(-WX+5,WN0+5,WX-5,WN1-5)).difference(AREA)
        for l in getattr(L,'geoms',[L]):
            if l.geom_type!='LineString' or l.length<2: continue
            q=np.array(shapely.segmentize(l,18).coords)[:,:2];rs+=[len(q),int(w*10),int(c[0]>140)]+[int(v)&0xffff for v in np.round(q*5).ravel()];nr+=1
    o+=struct.pack('<2i',nr,len(rs));o+=np.array(rs,'<u2').tobytes()
    b=gzip.compress(bytes(o),8,mtime=0);open(OUT+'/wide.glz','wb').write(b);print('houses',len(B),'trees',len(TR),'wide.glz MB',round(len(b)/1e6,2),'webp',round(os.path.getsize(OUT+'/wide.webp')/1e6,2))
if __name__=='__main__': main()
