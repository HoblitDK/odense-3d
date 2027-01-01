"""Screenshots through Edge. python tools/shot.py out_prefix "js;;js;;js" [query]   each js runs, then a picture is taken"""
import os
import sys,time
from playwright.sync_api import sync_playwright
out,js=sys.argv[1],sys.argv[2].split(';;');q=sys.argv[3] if len(sys.argv)>3 else 'at=b'
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge',headless=True,args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist']);pg=b.new_page(viewport={'width':1280,'height':720});lg=[];pg.set_default_timeout(25000)
    pg.on('console',lambda m:lg.append(m.type+': '+m.text[:600]) if m.type in('error','warning') else None);pg.on('pageerror',lambda e:lg.append('PAGEERR '+str(e)[:600]))
    pg.goto(f'http://localhost:{os.environ.get("ODM_PORT","8378")}/?shot=1&{q}')
    try: pg.wait_for_function('window.T_ALL2',timeout=30000)
    except Exception as e: lg.append('TIMEOUT '+pg.inner_text('#stat'))
    print('ready',pg.evaluate('window.T_READY'),'all',pg.evaluate('window.T_ALL2'))
    for i,j in enumerate(js):
        try:
            r=pg.evaluate('async()=>{const T=n=>{for(let i=0;i<n;i++)G.tick(.03)};'+j+'}');pg.wait_for_timeout(150)
            if r is not None: print(i,r)
            if out!='-': pg.screenshot(path=f'{out}{i}.jpg',type='jpeg',quality=85)
        except Exception as e: lg.append(f'{i} '+str(e)[:400])
    print('\n'.join(dict.fromkeys(lg)));b.close()
