"""The speed limit. python tools/speed.py NEW_URL [OLD_URL]   Both versions are measured in turn, so that a busy computer hits them equally.
Fails when the new one loads in more than 20 s, runs below 30 pictures a second at any place, or needs over 10 % more time or memory than the old one."""
import sys,json,statistics as st
from playwright.sync_api import sync_playwright
AT=[(1130,-60),(600,-220),(-900,100),(500,1240),(-1494,-150),(560,980),(0,-1900),(580,-560),(-1046,-1147),(1078,560)]
RUN="""async([x,n])=>{await LOAD(x,-n);const b=G.bike;b.place(x,-n,.4);const gl=G.R.getContext(),p=new Uint8Array(4);for(let i=0;i<50;i++)G.tick(.016);gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,p);const L=[];for(let k=0;k<5;k++){const t=performance.now();for(let i=0;i<14;i++)G.tick(.016);gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,p);L.push((performance.now()-t)/14)}return Math.min(...L)}"""
# the same while moving: 12 m/s for 5 s, past lawns and hedges. Standing still hid that the grass of 1.8.1 cost 25 ms in every picture
MV=[(-863,-65,-1.57),(-795,-90,1.57),(560,-640,0),(1100,-200,2.4)]
MOVE="""async([x,n,a])=>{await LOAD(x,-n);const b=G.bike;b.place(x,-n,a);for(let i=0;i<50;i++)G.tick(.016);const L=[];for(let i=0;i<300;i++){b.x=x+Math.cos(a)*i*.2;b.z=-n-Math.sin(a)*i*.2;b.a=a;const t=performance.now();G.tick(.016);L.push(performance.now()-t)}L.sort((p,q)=>p-q);return[L.reduce((p,q)=>p+q)/300,L[294]]}"""
def one(p,u):
    b=p.chromium.launch(channel='msedge',headless=True,args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist','--enable-precise-memory-info']);g=b.new_page(viewport={'width':1600,'height':900});g.set_default_timeout(90000);g.goto(u+('&' if '?' in u else '?')+'shot=1');g.wait_for_function('window.T_ALL2',timeout=90000)
    r=dict(ready=g.evaluate('T_READY'),all=g.evaluate('T_ALL2/(T_ALL2>1000?1000:1)'),ms=[g.evaluate(RUN,list(a)) for a in AT]);r['mv']=[g.evaluate(MOVE,list(a)) for a in MV];r['mb']=g.evaluate('performance.memory.usedJSHeapSize/1e6');b.close();return r
def main(U):
    with sync_playwright() as p: R=[[one(p,u) for u in U] for _ in range(2)]
    o=[dict(ready=min(r[i]['ready'] for r in R),all=min(r[i]['all'] for r in R),mb=min(r[i]['mb'] for r in R),ms=[min(a) for a in zip(*[r[i]['ms'] for r in R])],mv=[[min(v) for v in zip(*q)] for q in zip(*[r[i]['mv'] for r in R])]) for i in range(len(U))];bad=[]
    for u,q in zip(U,o): print(u,'start %.1f s, whole town %.1f s, %.0f MB, mean %.1f ms, slowest %.1f ms'%(q['ready'],q['all'],q['mb'],st.mean(q['ms']),max(q['ms'])),[round(v,1) for v in q['ms']],'moving: mean and 98 of 100',[[round(v,1) for v in m] for m in q['mv']])
    a=o[0]
    if a['ready']>20: bad.append('start over 20 s')
    if max(a['ms'])>33: bad.append('below 30 pictures a second at '+str(AT[a['ms'].index(max(a['ms']))]))
    if max(m[1] for m in a['mv'])>33: bad.append('moving: pictures over 33 ms')
    if len(o)>1:
        if sum(m[0] for m in a['mv'])>1.1*sum(m[0] for m in o[1]['mv']): bad.append('moving '+format(sum(m[0] for m in a['mv'])/sum(m[0] for m in o[1]['mv'])-1,'+.0%'))
        for k,f in(('mb',1.1),('ready',1.1)):
            if a[k]>o[1][k]*f: bad.append(f'{k} {a[k]/o[1][k]-1:+.0%}')
        if st.mean(a['ms'])>1.1*st.mean(o[1]['ms']): bad.append(f"time {st.mean(a['ms'])/st.mean(o[1]['ms'])-1:+.0%}")
    print('SPEED LIMIT','FAILED: '+', '.join(bad) if bad else 'kept');return bool(bad)
if __name__=='__main__': sys.exit(main(sys.argv[1:]))
