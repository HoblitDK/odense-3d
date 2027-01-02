"""Looks for faults that only show while moving: python tools/motion.py PORT OUT [points] [day|night|rain] [part/parts]
At points along the streets the same view is drawn three ways. flicker: moved 1 mm, yet whole patches change (two surfaces in one place).
pop: moved 1.5 m with and without changing the detail (things that appear or jump). hole: the sky is made pink, and pink shows below the horizon."""
import sys,os,json,random
JS=r"""async([x,n,X,N])=>{const g=MO,gl=G.R.getContext(),w=gl.drawingBufferWidth,h=gl.drawingBufferHeight,rd=()=>{const b=new Uint8Array(w*h*4);gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,b);return b};
 await LOAD(x,-n);G.bike.x=x;G.bike.z=-n;const W=G.W,l=Math.hypot(X-x,N-n),fx=(X-x)/l,fn=(N-n)/l,y=W.ht(x,-n)+1.6,v=d=>{G.U.time.value=5;const a=x+fx*d,b=n+fn*d;G.view(a,y,-b,a+fx*30,y-1,-(b+fn*30))};
 for(let i=0;i<3;i++)W.update(x,-n,y);v(0);v(0);const A=rd();v(.001);const B=rd();
 const F={};for(const[o,k]of[[W,'update'],[W,'refresh'],[W,'grass'],[W.edge||{},'update']]){F[k+(o==W)]=[o,k,o[k]];o[k]=()=>{}}v(1.5);const C=rd();for(const[o,k]of Object.values(F))delete o[k];v(1.5);const D=rd();
 const bw=16,bh=12,nx=w/bw|0,ny=h/bh|0,cmp=(P,Q,T,share)=>{const L=[];for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){let c=0;for(let b=0;b<bh;b++)for(let a=0;a<bw;a++){const k=((j*bh+b)*w+i*bw+a)*4;if(Math.abs(P[k]-Q[k])+Math.abs(P[k+1]-Q[k+1])+Math.abs(P[k+2]-Q[k+2])>T)c++}if(c>bw*bh*share)L.push([i,ny-1-j])}return L};
 const sky=g.sky,bg=G.S.background,fog=G.S.fog;sky.visible=false;G.S.background=new G.THREE.Color(1,0,1);G.S.fog=null;v(0);const H=rd();sky.visible=true;G.S.background=bg;G.S.fog=fog;
 const hole=[];for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){if(j>ny*.44)continue;let c=0;for(let b=0;b<bh;b+=2)for(let a=0;a<bw;a+=2){const k=((j*bh+b)*w+i*bw+a)*4;if(H[k]>150&&H[k+2]>150&&H[k+1]<70)c++}if(c>8)hole.push([i,ny-1-j])}
 return{flicker:cmp(A,B,75,.22),pop:cmp(C,D,90,.4),hole,W:[nx,ny]}}"""
def main(port,out,count=240,cond='day',part='1/1'):
    from playwright.sync_api import sync_playwright
    os.makedirs(out,exist_ok=True);a,b=map(int,part.split('/'));R=[]
    with sync_playwright() as p:
        br=p.chromium.launch(channel='msedge',headless=True,args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist']);g=br.new_page(viewport={'width':960,'height':540});g.set_default_timeout(60000)
        g.on('pageerror',lambda e:print('ERR',str(e)[:200],flush=True));g.goto(f'http://localhost:{port}/?shot=1&at=a');g.wait_for_function('window.T_ALL2',timeout=120000)
        g.evaluate("""c=>{document.querySelector('#hud').hidden=true;document.querySelector('#start')?.remove();window.MO={sky:G.S.children.find(o=>o.isMesh&&o.renderOrder==-10)};G.E.h=c=='night'?22.3:13.4;G.light(true);if(c=='rain'){G.U.wet&&(G.U.wet.value=1)}}""",cond)
        S=g.evaluate("()=>{const w=G.W.w,o=[];for(const y of w.ways)for(let j=0;j<y.p.length-1;j++){const a=w.pts[y.p[j]],b=w.pts[y.p[j+1]],l=Math.hypot(a[0]-b[0],a[1]-b[1]);if(l>12&&G.W.in(a[0],a[1])&&G.W.in(b[0],b[1])&&!y.tunnel)o.push([l,a[0],-a[1],b[0],-b[1],y.n||y.h])}return o}")
        rn=random.Random(7);P=[]
        for s in rn.choices(S,[min(60,s[0]) for s in S],k=int(count)):
            t=rn.uniform(.05,.6);q=[s[1]+(s[3]-s[1])*t,s[2]+(s[4]-s[2])*t,s[3],s[4]];P.append((q if rn.random()<.5 or t<.4 else [q[0],q[1],s[1],s[2]],s[5]))
        for i,(q,nm) in enumerate(P):
            if i%b!=a-1: continue
            r=g.evaluate(JS,q);bad=[k for k in('flicker','pop','hole') if len(r[k])>(2 if k!='pop' else 5)]
            R.append(dict(i=i,at=[round(v,1) for v in q],street=nm,**{k:r[k] for k in('flicker','pop','hole')}))
            if bad:
                g.evaluate("([q,B,w])=>{const[x,n,X,N]=q,l=Math.hypot(X-x,N-n),y=G.W.ht(x,-n)+1.6;G.view(x,y,-n,x+(X-x)/l*30,y-1,-(n+(N-n)/l*30));document.querySelector('#mo')?.remove();const d=document.createElement('div');d.id='mo';d.style.cssText='position:fixed;inset:0;z-index:99';d.innerHTML=B.map(([c,L])=>L.map(([i,j])=>`<i style=\"position:absolute;left:${i*100/w[0]}%;top:${j*100/w[1]}%;width:${100/w[0]}%;height:${100/w[1]}%;outline:1px solid ${c}\"></i>`).join('')).join('');document.body.append(d)}",[q,[['red',r['flicker']],['cyan',r['pop']],['yellow',r['hole']]],r['W']])
                g.screenshot(path=f'{out}/{i:03d}.jpg',type='jpeg',quality=80);g.evaluate("document.querySelector('#mo')?.remove()")
        br.close()
    json.dump(R,open(f'{out}/r{a}.json','w',encoding='utf8'),ensure_ascii=False)
    for k in('flicker','pop','hole'): print(cond,k,sum(len(r[k])>(2 if k!='pop' else 5) for r in R),'of',len(R),'worst',[(r['i'],r['street'],len(r[k])) for r in sorted(R,key=lambda r:-len(r[k]))[:8] if r[k]],flush=True)
main(*sys.argv[1:])
