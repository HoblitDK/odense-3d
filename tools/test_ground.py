import time;t=time.time()
from common import *;from surfaces import *
import collections
osm=load_osm();g=Ground(osm)

tiles=collections.defaultdict(Mesh)
for i in range(22):
    for j in range(9): tiles[i,j]
g.mesh(tiles,unary_union([A_BOX,B_BOX]));print(sum(m.tris() for m in tiles.values()),'tris',round(time.time()-t),'s')
