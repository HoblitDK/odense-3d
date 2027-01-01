"""Join a job's copy into the main files: merge3.py COPYDIR file... ; the base is the commit that gives the fewest conflicts"""
import sys,subprocess as sp,os,tempfile
d=sys.argv[1];C=sp.run(['git','log','-14','--format=%h'],capture_output=True,text=True).stdout.split();T=tempfile.mkdtemp()
def w(n,b): p=os.path.join(T,n);open(p,'wb').write(b.replace(b'\r',b''));return p
for f in sys.argv[2:]:
    if not os.path.exists(f): print(f,'new');open(f,'wb').write(open(f'{d}/{f}','rb').read());continue
    a=w('a',open(f,'rb').read());t=w('t',open(f'{d}/{f}','rb').read());best=None
    for c in C:
        r=sp.run(['git','show',f'{c}:{f}'],capture_output=True)
        if r.returncode: continue
        b=w('b',r.stdout);df=len([l for l in sp.run(['git','diff','--no-index','--numstat',b,t],capture_output=True,text=True).stdout.split()[:2]]) and sum(int(x) for x in sp.run(['git','diff','--no-index','--numstat',b,t],capture_output=True,text=True).stdout.split()[:2] or [0]);m=sp.run(['git','merge-file','-p','-L','main','-L','base','-L','job',a,b,t],capture_output=True)
        if best is None or (df,m.returncode)<best[:2]: best=(df,m.returncode,c,m.stdout)
    open(f,'wb').write(best[3]);print(f,'base',best[2],'job changed',best[0],'lines, conflicts',best[1])
