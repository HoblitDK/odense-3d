"""The fixed pictures: about 50 places by day and by night, the same every version.
python tools/places.py make PORT OUT        pictures and numbers in OUT (work/places/1.8)
python tools/places.py compare OLD NEW      lists what changed, makes OUT/changed.jpg, and says whether the speed limit is kept"""
import sys,os,json,time,statistics as st
# name: x n h  ->  x n h   (camera, what it looks at; heights above the ground)
P={k:[float(v) for v in s.split()] for k,s in(l.split(':') for l in '''domkirken:990 -70 1.7 955 -125 12
radhuset:915 -75 1.7 947 -58 8
flakhaven:985 -1 1.7 940 -24 4
vestergade ost:905 -44 1.7 870 -60 3
vestergade magasin:842 -58 1.7 824 -75 3
vestergade vivaldi:801 -73 1.7 776 -90 3
vestergade midt:742 -118 1.7 752 -108 3
vestergade vest:668 -176 1.7 630 -203 3
vestergade ende:575 -228 1.7 545 -236 3
kongensgade syd:568 -112 1.7 548 -80 3
kongensgade midt:505 -20 1.7 478 28 3
kongensgade nord:452 75 1.7 436 105 3
vintapperstraede:642 -130 1.7 625 -104 3
klaregade:735 -140 1.7 748 -170 3
graabrodre plads:838 34 1.7 805 8 3
overgade:1175 107 1.7 1233 131 4
nedergade:1245 65 1.7 1183 67 4
hc andersens hus:1068 254 1.7 1079 243 2
hans jensens straede:1052 233 1.7 1030 222 2
ramsherred:1146 282 1.7 1115 262 2.5
museet:1062 172 1.7 1076 200 3
byen fra luften:960 20 70 900 -120 10
norregade:948 138 1.7 957 170 3
filosofgangen bro:489 -462 1.7 507 -485 1
filosofgangen bagside:513 -376 1.7 505 -392 4
munke mose:470 -520 1.7 440 -560 2
banegaarden:900 542 1.7 960 556 6
letbanen:640 455 1.7 700 466 2.5
p-hus klostervej:545 15 38 584 64 14
boligtaarne:270 290 50 150 370 35
havnebadet luft:530 1235 30 528 1150 0
havnebadet:560 1110 1.7 535 1140 2
havnen:600 1060 30 480 1180 2
ansgars kirke:313 -531 1.7 300 -585 9
vestre stationsvej:-189 -96 1.7 -165 -88 3
albani:1030 -47 1.7 1071 -29 6
sortebrodre torv:1204 205 1.7 1157 185 5
hans mules gade:1300 152 1.7 1289 186 3
stadion:-1470 60 2 -1530 120 8
stadion luft:-1400 180 30 -1495 87 9
bolbro:-585 400 1.7 -598 416 2
gartnerbyen torv:-930 -25 1.7 -990 -32 3
gartnerbyen vest:-1010 -33 1.7 -1080 -41 3
gartnerbyen luft:-640 250 60 -760 60 5
vesterbro:80 -293 1.7 -24 -274 4
falen:-934 -1011 1.7 -1033 -1133 3
sygehuset luft:-650 -1040 45 -560 -1180 8
skibhusvej:1269 1497 1.7 1254 1429 3
store glasvej:-283 -46 1.7 -325 17 3
kanten:-1911 253 1.7 -1812 192 2'''.splitlines())}
def make(port,out):
    from playwright.sync_api import sync_playwright
    os.makedirs(out,exist_ok=True);N={};lg=[]
    with sync_playwright() as p:
        b=p.chromium.launch(channel='msedge',headless=True,args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist']);g=b.new_page(viewport={'width':1280,'height':720});g.set_default_timeout(60000)
        g.on('pageerror',lambda e:lg.append(str(e)[:300]));g.on('console',lambda m:m.type=='error' and lg.append(m.text[:300]))
        g.goto(f'http://localhost:{port}/?shot=1&at=a');g.wait_for_function('window.T_ALL2',timeout=90000);N['load']=g.evaluate('[window.T_READY,window.T_ALL2]')
        g.evaluate("document.querySelector('#hud').hidden=true");g.wait_for_timeout(4000)
        for night in(0,1):
            g.evaluate(f"()=>{{G.E.h={22.3 if night else 13.4};G.light(true)}}")
            for i,(k,(x,n,h,X,M,H)) in enumerate(P.items()):
                r=g.evaluate(f"""async()=>{{await LOAD({x},{-n});G.bike.x={x};G.bike.z={-n};G.W.update({x},{-n});for(let i=0;i<14;i++){{G.life.update(.05,G.bike,1);G.sport?.update?.(.05);G.fans?.update?.(.05)}}const q=(x,n)=>G.W.in(x,-n)?G.W.ht(x,-n):G.W.edge.ht(x,-n),v=()=>G.view({x},q({x},{n})+{h},{-n},{X},q({X},{M})+{H},{-M});v();
                  const gl=G.R.getContext(),px=new Uint8Array(4),T=[];for(let i=0;i<8;i++){{const t=performance.now();v();gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px);T.push(performance.now()-t)}}T.sort((a,b)=>a-b);const o=G.info();return{{ms:+T[3].toFixed(2),tris:o.tris,calls:o.calls,mem:Math.round((performance.memory?.usedJSHeapSize||0)/1e6)}}}}""")
                g.wait_for_timeout(60);g.screenshot(path=f'{out}/{i:02d}_{"nat" if night else "dag"}.jpg',type='jpeg',quality=82);N[k+(' nat' if night else ' dag')]=r
        b.close()
    N['errors']=lg;json.dump(N,open(out+'/numbers.json','w',encoding='utf8'),ensure_ascii=False,indent=1);A=[v for k,v in N.items() if isinstance(v,dict)]
    w=sorted(((v['ms'],k) for k,v in N.items() if isinstance(v,dict)),reverse=True)[:5];print(len(A),'pictures, load',N['load'],'median ms',st.median(v['ms'] for v in A),'slowest',w,'memory',max(v['mem'] for v in A),'errors',lg[:3])
def compare(a,b):
    import numpy as np;from PIL import Image,ImageDraw
    A,B=(json.load(open(d+'/numbers.json',encoding='utf8')) for d in(a,b));R=[]
    for i,k in enumerate(P):
        for s in('dag','nat'):
            f=f'/{i:02d}_{s}.jpg';p,q=(np.asarray(Image.open(d+f).convert('RGB').resize((320,180),Image.BOX),float) for d in(a,b));d=np.abs(p-q).mean(2).reshape(18,10,32,10).mean((1,3));R.append((float((d>14).mean()),k+' '+s,f))
    R.sort(reverse=True);C=[r for r in R if r[0]>.05]
    print(len(C),'of',len(R),'pictures changed:',*[f'{k} {v:.0%}' for v,k,_ in C],sep='\n  ')
    if C:
        o=Image.new('RGB',(1280,360*len(C)))
        for j,(v,k,f) in enumerate(C):
            for c,d in enumerate((a,b)): o.paste(Image.open(d+f).resize((640,360)),(c*640,j*360))
            ImageDraw.Draw(o).text((8,j*360+6),k,fill=(255,230,0))
        o.crop((0,0,1280,min(o.height,360*40))).save(b+'/changed.jpg',quality=80)
    bad=[];K=[k for k in A if isinstance(A[k],dict) and k in B]
    for n,f in(('ms',st.median),('mem',max)):
        x,y=f(A[k][n] for k in K),f(B[k][n] for k in K);print(n,x,'->',y);y>x*1.1 and bad.append(n)
    if B['load'][0]>20: bad.append('load over 20 s')
    bad+=[k for k in K if B[k]['ms']>33]
    print('SPEED LIMIT','BROKEN: '+', '.join(bad) if bad else 'kept');return 1 if bad else 0
if __name__=='__main__': sys.exit(make(*sys.argv[2:4]) or 0 if sys.argv[1]=='make' else compare(*sys.argv[2:4]))
