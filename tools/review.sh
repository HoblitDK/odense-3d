#!/bin/bash
# Street-level review pictures from points spread over an area: bash tools/review.sh outdir A|B|C count [hour steps]
O=$1;A=$2;N=${3:-12};H=${4:-0};rm -f "$O/v$A"[0-9]*.jpg
case $A in A) B='[800,1200,-310,240]';; B) B='[-1180,-590,-200,360]';; *) B='[-590,800,-420,420]';; esac
P="if(!window.VP){const s=document.querySelector('#start');if(s)s.remove();document.querySelector('#hud').hidden=true;for(let i=0;i<$H;i++)G.act.n();const B=$B,P=G.W.w.pts,c=[];for(const y of G.W.w.ways)if(!/steps|corridor/.test(y.h))for(let i=1;i<y.p.length;i++){const a=P[y.p[i-1]],b=P[y.p[i]],L=Math.hypot(a[0]-b[0],a[1]-b[1]);if(L<6)continue;const x=(a[0]+b[0])/2,z=(a[1]+b[1])/2;if(x>B[0]&&x<B[1]&&z>B[2]&&z<B[3]&&!G.W.solid(x,z))c.push([x,z,(b[0]-a[0])/L,(b[1]-a[1])/L])}const o=[c[Math.floor(c.length/3)]];while(o.length<$N){let m=-1,q;for(const k of c){let d=1e9;for(const r of o)d=Math.min(d,Math.hypot(k[0]-r[0],k[1]-r[1]));if(d>m){m=d;q=k}}o.push(q)}window.VP=o}"
J="";for ((i=0;i<N;i++));do [ $i -gt 0 ] && J="$J;;";J="$J$P{const[x,z,c,s]=VP[$i],k=$i%2?-1:1;G.bike.x=x+c*k*8;G.bike.z=z+s*k*8;G.W.update(x,z);for(let i=0;i<14;i++)G.life.update(.05,G.bike,1);G.view(x,G.W.ht(x,z)+1.7,z,x+c*k*22,G.W.ht(x+c*k*22,z+s*k*22)+3.2,z+s*k*22);return [Math.round(x),Math.round(-z)].join(',')}";done
.venv/Scripts/python tools/shot.py "$O/v$A" "$J" && .venv/Scripts/python tools/sheet.py "$O/v$A" $N 3
