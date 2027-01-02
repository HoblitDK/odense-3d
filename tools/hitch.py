"""Finds stutter: flies the camera's owner through town at car speed in real time and lists pictures that took too long. python tools/hitch.py URL [seconds]"""
import sys,json
from playwright.sync_api import sync_playwright
T=int(sys.argv[2]) if len(sys.argv)>2 else 60
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge',headless=True,args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist']);g=b.new_page(viewport={'width':1600,'height':900});g.set_default_timeout(120000+T*1000);g.goto(sys.argv[1]+'?at=a');g.wait_for_function('window.T_READY&&window.G',timeout=90000);g.wait_for_timeout(3000)
    g.evaluate("document.querySelector('#play,[data-go],#start')?.click?.()");g.wait_for_timeout(1500)
    r=g.evaluate("""async T=>{const R=G.routePts(),b=G.bike;let k=0,x=R[0][0],z=R[0][1],l=performance.now();const t0=l,L=[];G.go?.('a');await new Promise(q=>setTimeout(q,1500));l=performance.now();
     await new Promise(done=>{const f=()=>{const n=performance.now(),dt=n-l;l=n;L.push([dt,x,z]);let s=Math.min(dt,60)/1000*14;while(s>0&&k<R.length-1){const dx=R[k+1][0]-x,dz=R[k+1][1]-z,d=Math.hypot(dx,dz);if(d<=s){x=R[k+1][0];z=R[k+1][1];s-=d;k++}else{x+=dx/d*s;z+=dz/d*s;s=0}b.a=Math.atan2(-dz,dx)}b.x=x;b.z=z;if(n-t0<T*1000&&k<R.length-1)requestAnimationFrame(f);else done()};requestAnimationFrame(f)});return L}""",T)
    d=sorted(a[0] for a in r);n=len(d);bad=[(round(a[0]),round(a[1]),round(-a[2])) for a in r[5:] if a[0]>50]
    print(n,'pictures, median %.1f ms, 99 of 100 under %.1f ms, longest %.0f ms'%(d[n//2],d[int(n*.99)],d[-1]),'over 50 ms:',len(bad),sorted(bad,reverse=True)[:12]);b.close()
