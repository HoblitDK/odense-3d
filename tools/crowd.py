"""Seats of the stadium stands for the spectators: python tools/crowd.py -> web/data/crowd.json
Rows and seats come from the stand models themselves (lm_stadium.py), so people sit exactly where the seats are. How many come is ESTIMATED."""
import json,os,sys,numpy as np
import lm_stadium as L
from meshio import Mesh
from common import ROOT
out=[]
class Done(Exception): pass
B=L.Stand.build
def build(s,M,hero,aisle=13.5,word=None,sides=True):
    nb=max(1,round(s.L/aisle));bw=s.L/nb;ns=int((bw-1.25)/.5);o=s.p(0,0)
    out.append(dict(o=[round(float(v),3) for v in o],d=[round(float(v),5) for v in s.d],q=[round(float(v),5) for v in s.q],L=round(s.L,2),nb=nb,ns=ns,R=[[round(t+dp-.5,2),round(h,3)] for t,dp,h,k,i,n in s.R if k in 'wb']))
L.Stand.build=build
for f in('rear','roof','sides'): setattr(L.Stand,f,lambda *a,**k:None)
class Win:
    def addwin(s,*a,**k): pass
    win=None
    def __getattr__(s,k): return lambda *a,**q:None
for g,f in((67254572,L.stadium_main),(67254572,L.stadium_east),(0,L.athletics)):
    n=len(out)
    try: f(Win(),None,Mesh(),True)
    except Exception as e: print('stopped after the stands:',f.__name__,type(e).__name__,e)
    for s in out[n:]: s['g']=g
p=os.path.join(ROOT,'web','data','crowd.json');json.dump(out,open(p,'w'),separators=(',',':'));print(len(out),'stands',sum(s['nb']*s['ns']*len(s['R']) for s in out),'seats',os.path.getsize(p),'bytes')
