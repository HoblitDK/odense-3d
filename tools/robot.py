import sys,json,collections;sys.stdout.reconfigure(encoding='utf8');B=[];n=km=0
for k in range(6):
    t=open(f'{sys.argv[1]}/rob{k}.txt',encoding='utf8',errors='replace').read();l=[x for x in t.splitlines() if x.startswith('0 {')]
    if not l: print(k,t[:400]);continue
    d=json.loads(l[0][2:]);n+=d['n'];km+=d['km'];B+=d['bad'];print('part',k,d['n'],'ways',d['km'],'km',d['sec'],'s',len(d['bad']),'faults')
print(n,'ways',round(km,1),'km; faults',len(B),collections.Counter(b[0] for b in B),collections.Counter(b[4] for b in B))
A=[b for b in B if 800<b[1]<1200 and -240<b[2]<310];C=[b for b in B if -1180<b[1]<-590 and -360<b[2]<200];print('A',len(A),A[:25]);print('B',len(C),C[:25]);json.dump(B,open(sys.argv[1]+'/robot.json','w'))
