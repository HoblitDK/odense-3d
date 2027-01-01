import time,collections;t=time.time()
from common import *;from surfaces import *;from buildings import *;import traceback
osm=load_osm();g=Ground(osm);bd=Builder(osm,g);print(len(bd.bs),'bld',round(time.time()-t,1));print(collections.Counter(b.style for b in bd.bs),collections.Counter(b.rs for b in bd.bs),sum(b.hero for b in bd.bs))
H=Mesh();F=Mesh();err=collections.Counter();t=time.time()
for b in bd.bs:
    try: bd.build(b,H if b.hero else F,b.hero)
    except Exception as e:
        err[repr(e)[:80]]+=1
        if err[repr(e)[:80]]==1: traceback.print_exc()
print(err,'hero tris',H.tris(),'far',F.tris(),'wins',len(bd.win),'signs',len(bd.signs),round(time.time()-t,1),'s')
