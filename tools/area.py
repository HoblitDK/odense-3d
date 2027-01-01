"""The part of the city in full detail. The tile grid keeps the squares of the first version (X0 = -1400 - 9*128, N0 = -520 - 13*128)."""
from shapely.geometry import box,Polygon
from shapely.ops import unary_union
import shapely
TILE=128;X0,N0=-2552,-2184;NI,NJ=31,32;X1,N1=X0+NI*TILE,N0+NJ*TILE
FIRST=box(-1400,-520,1400,520)                      # the first version
CENTRE=box(30,-780,1300,1860)                       # centre, station, harbour
WEST=box(-1910,-780,30,890)                         # stadium, Bolbro, Gartnerbyen
SOUTH=box(-2460,-2100,440,-780)                     # south-west: hospital, cemetery
FULL=unary_union([FIRST,CENTRE,WEST,SOUTH])
DONE=[FULL]                                         # everything is built; list fewer sections for a quick test
import os
if os.environ.get("ODM_AREA"): DONE=[box(*map(float,q.split(","))) for q in os.environ["ODM_AREA"].split(";")]   # quick test build: ODM_AREA="x0,n0,x1,n1", several boxes with ; between
def tiles():
    """every square a built section touches, so the sections meet edge to edge with no gap between them (the owner asked for this)"""
    a=unary_union(DONE);o=[]
    for i in range(NI):
        for j in range(NJ):
            if box(X0+i*TILE,N0+j*TILE,X0+(i+1)*TILE,N0+(j+1)*TILE).intersection(a).area>1: o.append((i,j))
    return o
KEYS=tiles();KEYSET=set(KEYS)
AREA=unary_union([box(X0+i*TILE,N0+j*TILE,X0+(i+1)*TILE,N0+(j+1)*TILE) for i,j in KEYS]).simplify(.01);AREA_IN=AREA.buffer(-5,join_style='mitre')
shapely.prepare(AREA);shapely.prepare(AREA_IN)
def inside(x,n,m=0):
    """is the point in the built area, m metres from its edge"""
    f=lambda a,b:(int((a-X0)//TILE),int((b-N0)//TILE)) in KEYSET
    return f(x,n) if not m else f(x-m,n-m) and f(x+m,n-m) and f(x-m,n+m) and f(x+m,n+m)
