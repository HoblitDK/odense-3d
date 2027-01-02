// Traffic rules: signals, who gives way, crossings, bus stops, and how people and cyclists move without walking into each other.
// The numbers come from data/traffic.json (tools/traffic.py): kerbs, walking lines, stop lines and junctions.
const C=Math.cos,N=Math.sin,R=Math.random,H=Math.hypot,cl=(v,a,b)=>Math.max(a,Math.min(b,v)),wrap=a=>Math.atan2(N(a),C(a)),ease=(dt,k)=>1-Math.exp(-dt*k);
export const ready=fetch('data/traffic.json').then(r=>r.ok?r.json():null).catch(()=>null);
// what each signal pole shows: 0 red, 1 red and yellow, 2 green, 3 yellow, and 4 more when people may walk
export const lamps={value:new Float32Array(256)};
const RY=2,GREEN=18,YEL=4,ALL=3,WALK=6; // seconds; WALK: people get red this long before the cars beside them
// ---------- signals: one cycle for each junction, two groups of streets that take turns ----------
export class Signals{
  constructor(T){this.J=T.J.slice(0,T.nsig).map((j,i)=>{const t=i*17.3%30;return{x:j[0],z:j[1],mid:j[2]==2,r:j[3],ph:i&1,st:1,t:t%GREEN,req:-1,rt:0}});this.pole=T.pole;this.t=0}
  len(j){return j.mid?j.ph?11:26:GREEN}
  step(dt){this.t+=dt;for(const j of this.J){j.t+=dt;if(j.rt>0)j.rt-=dt;else j.req=-1;
      // a tram on its way keeps its green, or gets it early
      const g=j.req<0?this.len(j):j.req==j.ph?Math.max(this.len(j),Math.min(24,j.t+1)):Math.min(this.len(j),j.mid&&j.ph?9:10),e=j.st==0?RY:j.st==1?g:j.st==2?(j.mid&&j.ph?3:YEL):ALL+(j.mid?1:0);if(j.t>=e){j.t=0;if(++j.st>3){j.st=0;j.ph^=1}}}
    const P=this.pole,L=lamps.value;for(let i=0;i<P.length&&i<256;i++)L[i]=this.car(P[i][0],P[i][1])+(this.ped(P[i][0],P[i][1])>0?4:0)}
  car(k,g){const j=this.J[k];if(j.ph!=g||j.st==3)return 0;return j.st==0?1:j.st==1?2:3}
  // may people cross the streets of group g: seconds left before cars get green there, or 0
  ped(k,g){const j=this.J[k];if(j.ph==g||j.st!=1)return 0;const n=this.len(j)-(j.mid?0:WALK);if(j.t>=n||j.req==g&&j.t>4)return 0;return this.len(j)-j.t+(j.mid?3+ALL+1:YEL+ALL)+RY}
  ask(k,g){const j=this.J[k];j.req=g;j.rt=1}
}
// ---------- who is near: a grid of 4 m squares ----------
const HN=4096,hk=(i,j)=>(i*7349+j*9151)&(HN-1);
export class Grid{
  constructor(){this.h=new Int32Array(HN);this.n=0;this.x=new Float32Array(4096);this.z=new Float32Array(4096);this.r=new Float32Array(4096);this.i=new Int16Array(4096);this.j=new Int16Array(4096);this.k=new Uint8Array(4096);this.nx=new Int32Array(4096);this.o=[];this.out=[]}
  clear(){this.h.fill(-1);this.n=0}
  add(x,z,r,k,o){const n=this.n;if(n>=4096)return;this.n++;const i=Math.floor(x/4),j=Math.floor(z/4),h=hk(i,j);this.x[n]=x;this.z[n]=z;this.r[n]=r;this.i[n]=i;this.j[n]=j;this.k[n]=k;this.o[n]=o;this.nx[n]=this.h[h];this.h[h]=n}
  near(x,z,d){const O=this.out;O.length=0;const a=Math.floor((x-d)/4),b=Math.floor((x+d)/4),c=Math.floor((z-d)/4),e=Math.floor((z+d)/4);for(let i=a;i<=b;i++)for(let j=c;j<=e;j++)for(let n=this.h[hk(i,j)];n>=0;n=this.nx[n])if(this.i[n]==i&&this.j[n]==j)O.push(n);return O}
}
const SIDE=[.6,1.15,1.6,-.6,-1.15,-1.6],PED=0,CYC=1,CAR=2,ME=3,TRAM=4;
// ---------- the rules, joined to the streets in life.js ----------
export class Rules{
  constructor(L,T,w){this.L=L;this.w=w;this.g=new Grid;this.fr=1;const W=w.w,ok=T.n[0]==W.pts.length&&T.n[1]==W.ways.length;if(!ok)console.warn('traffic.json does not belong to this map: run tools/traffic.py');
    this.sig=new Signals(T);if(!ok||T.n[2]!=(W.props.signal||[]).length)this.sig.pole=[];this.J=T.J;this.ns=T.nsig;
    const P=W.pts,by=new Map;for(const e of L.E){let q=by.get(e.y);if(!q)by.set(e.y,q=[]);q[e.i*2+(e.rv?1:0)]=e}const E=(w_,i,d)=>by.get(W.ways[w_])?.[i*2+(d<0?1:0)];
    if(ok)for(const[y,q]of by){const s=T.side[y.k];if(s)for(const e of q)if(e){const o=e.i*4,f=e.rv?[s[o+2],s[o+3],s[o],s[o+1]]:s.slice(o,o+4);e.kb=f[0]/10;e.cy=f[1]/10;e.kl=f[2]/10;e.cl=f[3]/10}}
    if(ok)for(const[a,i,d,s,j,g]of T.arm){const e=E(a,i,d);if(e&&e.L)e.st={s,j,g,sig:j<T.nsig}}
    this.X=T.X.map(([k,j,g,h])=>({k,j,g,on:[],ow:0,w:0,eta:99,ef:0,hit:ok?h:[]}));
    for(const X of this.X)for(let i=0;i<X.hit.length;i+=3)for(const d of[1,-1]){const e=E(X.hit[i],X.hit[i+1],d);if(e&&L.ok(e))(e.xs??=[]).push({s:d>0?X.hit[i+2]/10:e.L-X.hit[i+2]/10,X})}
    if(ok)for(const[a,i,d,s,x,l]of T.cx||[]){const e=E(a,i,d);if(e)(e.cx??=[]).push({s,l,X:this.X[x]})}
    if(ok)T.bus.forEach(([a,i,d,s],k)=>{const e=E(a,i,d);if(e&&L.ok(e)){e.y.bl=1;this.bl=(this.bl||new Set).add(e.y.n)}if(e&&L.ok(e))(e.bs??=[]).push({s:Math.min(s,e.L),k})});
    // walking lines
    const V=T.N,G=this.G=T.E.map(([a,b,r,l,p,x])=>{const q=[V[a*2],V[a*2+1],...p,V[b*2],V[b*2+1]].map(v=>v/10),c=[0];for(let i=2;i<q.length;i+=2)c.push(c.at(-1)+H(q[i]-q[i-2],q[i+1]-q[i-1]));return{a,b,r:r/10,l:l/10,p:q,c,L:c.at(-1),X:x===undefined?null:this.X[x]}});
    const A=this.adj=new Map;G.forEach(e=>{if(e.L<.02)return;for(const n of[e.a,e.b])(A.get(n)||A.set(n,[]).get(n)).push(e);if(e.X){e.X.L=e.L;e.X.x=(e.p[0]+e.p.at(-2))/2;e.X.z=(e.p[1]+e.p.at(-1))/2}});for(const i of T.busy)G[i].busy=1;
    const Q=this.cells=new Map;for(const e of G){if(e.X||e.L<3)continue;const n=Math.ceil(e.L/12);for(let i=0;i<n;i++){const s=(i+.5)*e.L/n,o=this.pt(e,1,s,{}),k=Math.floor(o.x/50)*4096+Math.floor(o.z/50);(Q.get(k)||Q.set(k,[]).get(k)).push([e,s,e.L/n,o.x,o.z])}}
    this.kind=new Map}
  // where the trams cross streets and junctions; called once the tram lines are known
  rails(){const L=this.L,P=L.P,cell=new Map,tr=new Set(L.tr.filter(t=>t.kind=='tram').map(t=>t.c));this.ax=this.J.map(j=>j[4]);
    for(const e of L.E){if(!e.d&&e.y.h!='cycleway'||e.y.u)continue;const A=P[e.a],B=P[e.b],x0=Math.floor(Math.min(A[0],B[0])/40),x1=Math.floor(Math.max(A[0],B[0])/40),z0=Math.floor(Math.min(A[1],B[1])/40),z1=Math.floor(Math.max(A[1],B[1])/40);for(let i=x0;i<=x1;i++)for(let j=z0;j<=z1;j++){const k=i*4096+j;(cell.get(k)||cell.set(k,[]).get(k)).push(e)}}
    for(const c of tr){const seen=new Set;for(let i=1;i<c.p.length;i++){const a=c.p[i-1],b=c.p[i],l=c.a[i]-c.a[i-1];if(l<.05||l>300)continue;for(let t=0;t<=l+20;t+=20){const k=Math.min(t,l)/l,q=cell.get(Math.floor((a[0]+(b[0]-a[0])*k)/40)*4096+Math.floor((a[1]+(b[1]-a[1])*k)/40));for(const e of q||[]){const A=P[e.a],B=P[e.b],dx=B[0]-A[0],dz=B[1]-A[1],ux=b[0]-a[0],uz=b[1]-a[1],D=dx*uz-dz*ux;if(Math.abs(D)<.3*e.L*l)continue;const s=((a[0]-A[0])*uz-(a[1]-A[1])*ux)/D,u=((a[0]-A[0])*dz-(a[1]-A[1])*dx)/D;if(s<0||s>1||u<0||u>1)continue;const id=e.y.k+'_'+e.i+'_'+(e.rv||0)+'_'+Math.round(s*e.L);if(seen.has(id))continue;seen.add(id);(e.rx??=[]).push({s:s*e.L,c,sc:c.a[i-1]+u*l})}}}
      c.jx=[];for(let j=0;j<this.ns;j++){const q=this.J[j];if(q[2]!=1)continue;let s0=-1,s1=-1,h=0;for(let s=0;s<c.l;s+=3){const o=L.onchain(c,s,{});if(H(o.x-q[0],o.z-q[1])<q[3]+1){if(s0<0){s0=s;const p=L.onchain(c,s+4,{});h=Math.atan2(p.z-o.z,p.x-o.x)}s1=s}else if(s0>=0&&s-s1>30)break}if(s0>=0)c.jx.push({s0,s1,j,g:Math.abs(C(h-q[4]))>.707?0:1})}}}
  pt(e,d,s,o){const c=e.c,p=e.p;s=cl(d>0?s:e.L-s,0,e.L);let i=0;while(i<c.length-2&&s>c[i+1])i++;const l=c[i+1]-c[i]||1e-6,k=(s-c[i])/l,x=p[i*2+2]-p[i*2],z=p[i*2+3]-p[i*2+1];o.x=p[i*2]+x*k;o.z=p[i*2+1]+z*k;o.ux=x/l*d;o.uz=z/l*d;return o}
  // 1 carriageway, 2 cycle track, 0 anywhere else
  way(x,z,y){const w=this.w;const c=w.c(x,z,y);return c==3?2:w.lift(x,z,y)==0&&c!=9&&c!=8?1:0}
  fill(p){const g=this.g,L=this.L;g.clear();for(const q of L.ped)if(q.on)g.add(q.x,q.z,.27,PED,q);for(const q of L.cyc)if(q.on){const c=C(q.a)*.55,s=N(q.a)*.55;g.add(q.x+c,q.z-s,.34,CYC,q);g.add(q.x-c,q.z+s,.34,CYC,q)}
    for(const q of L.cars)if(q.on){const D=H(q.x-p.x,q.z-p.z)<190?L.traf.body(q):L.traf.dl(q);for(let i=0;i<D.length;i++)g.add(D[i][0],D[i][1],D[i][2],CAR,q)}for(const T of L.tr)for(const u of T.u)if(u.x!==undefined&&!u.bad&&H(u.x-p.x,u.z-p.z)<400)for(let o=-u.hl+1;o<=u.hl;o+=2)g.add(u.x+C(u.a)*o,u.z-N(u.a)*o,1.4,TRAM,T);
    if(!p.up){if(p.kind=='car')for(const o of[-1.4,0,1.4])g.add(p.x+C(p.a)*o,p.z-N(p.a)*o,1,ME,p);else if(p.kind=='walk')g.add(p.x,p.z,.3,ME,p);else if(p.kind!='heli')for(const o of[-.5,.55])g.add(p.x+C(p.a)*o,p.z-N(p.a)*o,.34,ME,p);else g.add(p.x,p.z,2.4,ME,p)}}
  begin(dt,p){this.fr++;this.sig.step(dt);for(const X of this.X)if(X.of!=this.fr-1&&X.on.length)X.on.length=0;
    // trams ask for green in time
    for(const T of this.L.tr){T.stop=1e9;if(T.kind!='tram'||!T.c.jx)continue;const l=T.c.l,S=((T.s%l)+l)%l;for(const q of T.c.jx){const a=q.s0-S-3,b=q.s1-S+T.len+2;if(b<0||a>125||T.w>4)continue;this.sig.ask(q.j,q.g);if(a>-1&&this.sig.car(q.j,q.g)!=2)T.stop=Math.min(T.stop,Math.max(0,a-1))}}
    this.fill(p)}
  // ---------- cars and cyclists: what the rules say about the way ahead ----------
  // q.q streets ahead, q.s place on the first one; off: from there to the front. Returns the highest speed allowed
  ahead(q,off,len,dec,cyc,dt){let tv=99,b=-q.s-off,D=0;const fr=this.fr,lim=Math.max(28,q.v*q.v/2.4+14),near=(d,v=0)=>{const t=d<.75?0:Math.max(.25,Math.sqrt(2*dec*(d-.7))-(cyc?.2:.45));if(t<tv){tv=t;return 1}return 0};q.why='';let turned=0,h0=null,sd=99;if(q.jn)q.jn.ok=0;
    for(let i=0;i<q.q.length;i++){const e=q.q[i];if(b>lim)break;const h=this.hd(e);if(h0!==null&&Math.abs(wrap(h-h0))>.12)turned+=wrap(h-h0);h0=h;
      const s=e.st;if(s){const d=b+s.s;if(d<=-.6&&d>-3.4&&q.bx!=s.j&&i==0){q.bx=s.j;q.bt=this.L.t0||0}if(d>-.6&&d<lim){if(!q.jn||q.jn.st!=s)q.jn={st:s,j:s.j,w:0,hi:h};const J=q.jn;J.d=d;J.ok=1;J.fr=fr;if(!J.ho||J.qn!=q.q.length){J.qn=q.q.length;const r=this.J[s.j][3]*2+5;let a=-s.s,k=i;while(k<q.q.length-1&&a+q.q[k].L<r){a+=q.q[k].L;k++}const t=wrap(this.hd(q.q[k])-h);J.ho=this.hd(q.q[k]);J.xe=q.q[k];J.xs=cl(r-a,0,q.q[k].L);J.tn=t>.6?1:t<-.6?-1:0}
          if(s.sig)sd=d;const stop=this.hold(q,J,d,len,dec,cyc);if(stop){if(near(d))q.why=stop;if(q.v<.3)J.w+=dt}
          if(d>0&&!stop&&s.g==1&&!s.sig&&d<14)tv=Math.min(tv,Math.sqrt(2.8*2.8+2*1.8*d))}} // look before a street with right of way
      if(cyc&&e.cx)for(const x of e.cx){const d=b+x.s,X=x.X;if(d<-.5||d>14)continue;if(X.j>=0?this.sig.car(X.j,X.g)<2||this.sig.car(X.j,X.g)==3&&d>2:X.ef>=fr-1&&X.eta<x.l/3.6+1.3&&(q.xw||0)<15){if(near(d))q.why=X.j>=0?'red':'crossing'}}
      if(e.xs)for(const x of e.xs){if(cyc&&x.X.k==3)continue;const X=x.X,d=b+x.s-(cyc?1.3:1.7);if(d<-1.2||d>lim)continue;const et=(d+1.7)/Math.max(q.v,.8);if(X.ef!=fr&&X.ef!=fr-1||et<X.eta||X.eq==q){X.eta=et;X.eq=q}X.ef=fr;if(d<-.6)continue;if(X.k==3)continue;const zeb=X.k==1||Math.abs(turned)>.6,br=q.v*q.v/(2*4.2);if(d+.3<br)continue;let st=0;
          if(zeb&&X.wf>=fr-2&&(X.k!=2||this.sig.ped(X.j,X.g)>0)&&(q.xw||0)<14)st=1;if(!st&&X.on.length){const P=this.L.P,A=P[e.a],B=P[e.b],ux=(B[0]-A[0])/e.L,uz=(B[1]-A[1])/e.L,o=this.lat(q,e,cyc),px=A[0]+ux*x.s-uz*o,pz=A[1]+uz*x.s+ux*o,w=(cyc?.5:q.hw)+.75;for(const p of X.on){if(!p.on||(q.xw||0)>4&&(p.fz||0)>=2)continue;const l=-(p.x-px)*uz+(p.z-pz)*ux,vl=-(p.vx||0)*uz+(p.vz||0)*ux;if(Math.abs((p.x-px)*ux+(p.z-pz)*uz)>4)continue;if(Math.abs(l)<w||l*vl<-.02&&Math.abs(l)-w<Math.abs(vl)*(et+2.5)){st=1;break}}}
          if(st&&near(sd>-.3&&sd<d&&d-sd<12&&Math.abs(turned)<.3?sd:d)){q.why='crossing'}}
      if(e.rx)for(const x of e.rx){const d=b+x.s-3.2;if(d<-1||d>lim||d+.5<q.v*q.v/9)continue;for(const T of this.L.tr)if(T.c==x.c){const l=T.c.l,S=((T.s%l)+l)%l,g=x.sc-S;if(g>-T.len-3&&g<12+T.v*5.5&&!(T.v<.1&&g>3)){if(near(d))q.why='tram';break}}}
      if(e.bs&&q.k==3)for(const x of e.bs){const d=b+x.s+1;if(d<-2||d>lim||q.bd==x.k)continue;if(near(Math.max(d,.1)))q.why='bus stop';if(d<1.2&&q.v<.15){q.dw=(q.dw||0)+dt;if(q.dw>9){q.bd=x.k;q.dw=0}}}
      b+=e.L}
    q.xw=q.why=='crossing'&&q.v<.3?(q.xw||0)+dt:q.v>1?0:q.xw;if(q.bx!==undefined&&q.bx>=0){const j=this.J[q.bx];if(H(q.x-j[0],q.z-j[1])>j[3]+len*.6+3)q.bx=-1}return tv}
  hd(e){return e.h??=Math.atan2(-(this.L.P[e.b][1]-this.L.P[e.a][1]),this.L.P[e.b][0]-this.L.P[e.a][0])}
  lat(q,e,cyc){return cyc?this.cyo(e):this.L.traf.off(e)}
  hold(q,J,d,len,dec,cyc){const s=J.st,S=this.sig,v=q.v,stopd=v*v/(2*3.4);
    if(s.sig){const c=S.car(s.j,s.g);if(c<2)return d<stopd-1.5&&v>4&&d<6?0:'red';if(c==3&&d>stopd&&d>0)return'yellow';if(this.J[s.j][2]==2)return 0}
    if(d<-.3&&v>1||d>Math.max(9,stopd+5))return 0;
    if(!cyc&&this.full(q,J,len))return'exit full';if(!s.sig&&s.g==0&&J.tn==0)return 0;
    // the others on their way into the same junction
    const r=this.J[s.j][3],big=q.k==3,mine=(d+r*1.5+len)/(cyc?4:4.6)+(v<1?1:0),pat=J.w>12+((q.i||0)%5)?.45:1,L=this.L;
    for(const o of[...this.list(s.j)]){if(o===q)continue;const K=o.jn,box=o.bx==s.j;if(!box&&!(K&&K.ok&&K.j==s.j))continue;const hi=box&&!(K&&K.j==s.j&&K.ok)?(o.ji??o.a):K.hi,ho=box&&!(K&&K.j==s.j&&K.ok)?(o.jo??o.a):K.ho,tn=box&&!(K&&K.j==s.j&&K.ok)?(o.jt||0):K.tn,rel=wrap(hi-J.hi),oc=o.cyc;
      if(Math.abs(rel)<.7){ // beside me: a cyclist going straight on goes before a car that turns right
        if(!cyc&&oc&&J.tn==-1&&tn!=-1){const dx=o.x-q.x,dz=o.z-q.z,f=dx*C(q.a)-dz*N(q.a),l=-(dx*N(q.a)+dz*C(q.a));if(l<.3&&f>-4-o.v*2.6&&f<q.hl+12&&(o.v>.6||Math.abs(f)<q.hl+1)&&!(o.v<.3&&o.jn&&o.jn.ok&&o.jn.w>1))return'cyclist'}continue}
      let hit;if(Math.abs(rel)>2.4)hit=J.tn==1&&tn!=1||tn==1&&J.tn!=1&&box||Math.abs(wrap(ho-J.ho))<.5;else hit=Math.abs(wrap(ho-J.ho))<.5||J.tn!=-1&&tn!=-1;if(!hit)continue;
      if(box){const c=this.J[s.j],h=o.jo??o.a;if((o.x-c[0])*C(h)-(o.z-c[1])*N(h)>1.5+(o.v<.5?0:o.hl||1)&&C(o.a-h)>.8)continue;if(H(o.x-q.x,o.z-q.z)<r*2+12&&!(o.v<.3&&o.wait>1.5))return'junction';continue}
      const od=K.d,ov=Math.max(o.v,1.5),eta=od/ov;let first;
      if(s.sig){if(S.car(K.st.j,K.st.g)<2||S.car(K.st.j,K.st.g)==3&&od>6)continue;first=Math.abs(rel)>2.4?J.tn==1&&tn!=1:true}
      else if(K.st.g==2&&s.g==2||K.st.g==s.g)first=Math.abs(rel)>2.4?J.tn==1&&tn!=1:rel>0; // from the right, or oncoming when I turn left
      else first=s.g==1;
      if(!first)continue;if(o.v<.4&&o.wait>1.2&&(od>1.5||J.w>o.wait+.5||(o.i||0)>(q.i||0)&&J.w>3))continue;if(eta<mine*pat+(big?1:.3))return Math.abs(rel)>2.4?'oncoming':s.g==2?'from the right':'gives way'}
    return 0}
  // cars and cyclists on their way into a junction, or inside it
  list(j){if(this.lf!=this.fr){this.lf=this.fr;this.ls=new Map;for(const A of[this.L.cars,this.L.cyc])for(const o of A)if(o.on){const k=o.jn&&o.jn.ok?o.jn.j:-1,b=o.bx??-1;if(k>=0)(this.ls.get(k)||this.ls.set(k,[]).get(k)).push(o);if(b>=0&&b!=k)(this.ls.get(b)||this.ls.set(b,[]).get(b)).push(o)}}return this.ls.get(j)||[]}
  // is there room on the other side: nobody stops in the middle of a junction
  full(q,J,len){const e=J.xe,P=this.L.P,A=P[e.a],B=P[e.b],o=this.L.traf.off(e),ux=(B[0]-A[0])/e.L,uz=(B[1]-A[1])/e.L,x=A[0]+ux*J.xs-uz*o,z=A[1]+uz*J.xs+ux*o,G=this.g;for(const n of G.near(x,z,len*.5+2))if(G.k[n]==CAR&&G.o[n]!==q&&G.o[n].v<1&&C(G.o[n].a-J.ho)>.7&&H(G.x[n]-x,G.z[n]-z)<len*.5+1.5)return true;return false}
  // ---------- cyclists ----------
  cyo(e){const y=e.y;if(!e.d)return y.h=='cycleway'?Math.min(.75,y.w/4):Math.min(.6,y.w/4);if(e.cy)return e.cy;const k=Math.min(e.kb||99,y.w*.58+.5);return Math.max(.7,k-.75)}
  cycle(q,dt,p){const L=this.L,P=L.P,w=this.w,G=this.g;q.cyc=1;
    const F=e=>(e.y.h=='cycleway'||e.d)&&L.ok(e);
    for(;;){const e=q.q[0],A=P[e.a],B=P[e.b];q.s=((q.x-A[0])*(B[0]-A[0])+(q.z-A[1])*(B[1]-A[1]))/e.L;if(q.s>e.L&&q.q.length>1){q.ji=this.hd(e);q.q.shift();q.ji=q.jn&&q.jn.hi;q.jo=q.jn&&q.jn.ho;q.jt=q.jn&&q.jn.tn;continue}break}
    q.e=q.q[0];let left=-q.s;for(const e of q.q)left+=e.L;while(left<34){const n=this.nextc(q.q.at(-1),F);if(!n)break;q.q.push(n);left+=n.L}
    if(left<1){q.on=0;return}let tv=Math.min(q.v0,this.ahead(q,.95,1.9,1.9,1,dt));if(left<12)tv=Math.min(tv,1.5+left*.4);
    // bends
    {let d=q.q[0].L-q.s;for(let i=0;i<q.q.length-1&&d<14;i++){const t=Math.abs(wrap(this.hd(q.q[i+1])-this.hd(q.q[i])));if(t>.35)tv=Math.min(tv,Math.sqrt((t>1?2.3:3.4)**2+2*1.3*Math.max(0,d-1.5)));d+=q.q[i+1].L}}
    // the point to ride towards, and room for parked cars
    let g=q.s+2+q.v*.28,i=0;while(i<q.q.length-1&&g>q.q[i].L){g-=q.q[i].L;i++}const e=q.q[i],A=P[e.a],B=P[e.b],ux=(B[0]-A[0])/e.L,uz=(B[1]-A[1])/e.L;g=Math.min(g,e.L+1);let o=this.cyo(e);if(e.d&&!e.cy)o-=Math.min(o-.3,L.traf.parked_(A[0]+ux*g,A[1]+uz*g,ux,uz,o,.42,.35));
    if(e.d)for(let k=0;k<7;k++){const f=o-k*.4,x=A[0]+ux*g-uz*f,z=A[1]+uz*g+ux*f;if(f<.5)break;if(this.way(x,z,q.y)){o=f;break}} // never up on the pavement
    q.of=q.of===undefined?o:q.of+cl(o-q.of,-.8*dt,.8*dt);if(Math.abs(q.of-o)>2.2)q.of=o;let dg=q.dg||0,want=0;
    const fx=C(q.a),fz=-N(q.a),rx=-fz,rz=fx;let fo=null,fk=-1,wide=0;const gh=q.gh>0;if(gh)q.gh-=dt;
    if(q.wd)q.wd=Math.max(0,q.wd-dt);
    for(const n of G.near(q.x+fx*4.5,q.z+fz*4.5,5.5)){const k=G.k[n],O=G.o[n];if(O===q||gh&&(k==PED||k==CYC)&&Math.abs(O.v||0)<2)continue;const dx=G.x[n]-q.x,dz=G.z[n]-q.z,f=dx*fx+dz*fz;if(f<.2||f>9.5)continue;const l=dx*rx+dz*rz,r=G.r[n],ov=(k==PED?(O.vx||0)*fx+(O.vz||0)*fz:(O.v||0)*C((O.a||0)-q.a)),os=k==PED?(O.vx||0)*rx+(O.vz||0)*rz:-(O.v||0)*N((O.a||0)-q.a),tc=cl((f-.9-r)/Math.max(.6,q.v-ov),0,2.5),lc=l+os*tc*.8,need=.36+r;
      if(Math.min(Math.abs(l),Math.abs(lc))>need+.12)continue;if(k==CAR&&ov>q.v&&f>1.5)continue;
      const gap=f-.95-r,s=Math.max(0,ov);
      // somebody stands still in the way: swing out to the side that is free all the way past
      if((k==ME||k==CYC)&&Math.abs(O.v||0)<.4&&!(O.law||O.why=='red'||O.why=='yellow'||O.why=='tram')){const free=sd=>{for(let u=-.5;u<f+1.8;u+=.7){const a=sd*(need+.3)+Math.min(Math.max(l,-.6),.6),x=q.x+fx*(f>u?Math.max(u,0):u)+rx*a,z=q.z+fz*(f>u?Math.max(u,0):u)+rz*a;if(u>f*.4&&w.solid(x,z,q.y))return false}for(const m of G.near(q.x+fx*f+rx*(l+sd*(need+.3)),q.z+fz*f+rz*(l+sd*(need+.3)),1.2))if(G.o[m]!==O&&G.o[m]!==q)return false;return true};const s0=q.ws||(lc>=0?-1:1),sd=q.wd>0?q.ws:free(s0)?s0:free(-s0)?-s0:0;if(sd){q.ws=sd;q.wd=1.2;wide=1;want=dg+(l+sd*(need+.35));if(gap>-.3)tv=Math.min(tv,Math.max(1.5,Math.min(tv,2.6)));continue}}
      if(Math.abs(l)<need+.05||Math.abs(lc)<need){const vs=gap<.35?0:Math.sqrt(s*s+2*2.2*(gap-.35));if(vs<tv){tv=vs;q.why='behind '+k;fo=O;fk=k}}
      if(gap<6&&(k==PED||k==ME||k==CYC&&ov<q.v*.6))want+=(lc>=0?-1:1)*Math.max(0,need+.3-Math.abs(lc))}
    q.dg=dg+=(cl(want,wide||q.wd>0?-2.2:-.75,wide||q.wd>0?2.2:.75)-dg)*ease(dt,want?3:q.wd>0?.25:1.2);const f=q.of+dg,tx=A[0]+ux*g-uz*f,tz=A[1]+uz*g+ux*f,D=H(tx-q.x,tz-q.z),t=wrap(Math.atan2(-(tz-q.z),tx-q.x)-q.a);if(D>12){q.on=0;return}
    if(Math.abs(t)>.5)tv=Math.min(tv,Math.max(1.4,3.4-Math.abs(t)*1.6));q.v+=cl(tv-q.v,-(tv<.4?4.5:3)*dt,1.1*dt);if(q.v<.05&&tv<.2)q.v=0;
    const a0=q.a,mr=wide?Math.max(.5,Math.min(2.4,q.v*1.5)):q.v<.3?q.v*1.5:Math.min(1.9,q.v*1.1),ka=2*N(t)/Math.max(1,D)*q.v;q.a=wrap(q.a+cl(ka*1.25,-mr,mr)*dt);let nx=q.x+C(q.a)*q.v*dt,nz=q.z-N(q.a)*q.v*dt;
    if(q.v>0&&this.touch(q,CYC,nx,nz,.34,q.a,.03,gh?2:0)){q.a=a0;nx=q.x;nz=q.z;q.v*=.3;q.tc=(q.tc||0)+dt}else q.tc=0;q.x=nx;q.z=nz;
    const yr=wrap(q.a-a0)/Math.max(dt,1e-3);q.st+=(cl(Math.atan(yr*1.1/Math.max(q.v,1)),-.4,.4)-q.st)*ease(dt,6);q.lean+=(Math.atan(q.v*yr/9.8)*.7-q.lean)*ease(dt,5);q.roll+=q.v*dt/.34;q.ped+=q.v*dt*1.15;q.y=w.gy(q.x,q.z,q.y);
    q.bad=w.solid(q.x,q.z,q.y)?(q.bad||0)+dt:0;if(q.bad>.5){q.on=q.bad=0;return}q.wait=q.v<.25?(q.wait||0)+dt:0;q.law=q.v<1.5&&(q.why=='red'||q.why=='yellow'||q.why=='tram'||fo&&fo.law&&(fo.v||0)<1)?1:0;q.hu=q.v<.3&&!q.law?(q.hu||0)+dt:Math.max(0,(q.hu||0)-dt*2);if(q.hu>2.5&&!(q.gh>0)){q.gh=2.2;q.v=Math.max(q.v,.6)}if(q.hu>5&&!this.L.traf.vis(q)){q.on=0;return}const V=!this.L.traf.seen({x:q.x,z:q.z,y:q.y,hl:1});if(q.wait>(V?16:q.why=='red'||q.why=='yellow'?80:35)||q.tc>6)q.on=0;if(H(q.x-p.x,q.z-p.z)>215)q.on=0}
  // straight on or right where there is a choice: turning left is done in two steps by cyclists, so they seldom do it here
  nextc(e,F){const L=this.L,h=this.hd(e);let m=1e9,b=null;for(const n of L.adj.get(e.b)||[]){if(n.b==e.a||!F(n))continue;const t=wrap(this.hd(n)-h);let c=R()*1.5+Math.abs(t)*.8+(t>.6?2.2:0)+(n.y.h=='cycleway'||n.cy?0:.5)+(Math.abs(t)>2.3?4:0);if(c<m){m=c;b=n}}return b}
  // would a step to (x,z) touch somebody, closer than now
  touch(q,k0,x,z,r,a,slack=.03,skip=0){const G=this.g,c=C(a)*.55,s=N(a)*.55,two=k0==CYC,ly=q.y;for(const n of G.near(x,z,3.2)){const O=G.o[n];if(O===q)continue;const k=G.k[n];if(skip&&(k==PED||k==CYC&&skip>1||k==CAR&&skip>2&&Math.abs(O.v||0)<.2))continue;if(k!=PED&&O.y!==undefined&&Math.abs(O.y-ly)>2.4)continue;const R_=r+G.r[n]-slack;for(let i=two?0:1;i<2;i++){const ox=two?(i?-c:c):0,oz=two?(i?s:-s):0,dx=G.x[n]-x-ox,dz=G.z[n]-z-oz,d=dx*dx+dz*dz;if(d<R_*R_){const ex=G.x[n]-q.x-ox,ez=G.z[n]-q.z-oz;if(d<ex*ex+ez*ez-1e-7)return true}}}return false}
  // ---------- people on foot ----------
  place(q,r0,r1){const L=this.L,Q=this.cells,gi=Math.floor(L.px/50),gj=Math.floor(L.pz/50),n=Math.ceil(r1/50);if(this.pf!=gi*4096+gj){this.pf=gi*4096+gj;let T=0;const A=[];for(let i=-n;i<=n;i++)for(let j=-n;j<=n;j++)for(const c of Q.get((gi+i)*4096+gj+j)||[]){const k=c[2]*(c[0].busy?3.2:1);T+=k;A.push(c);A[A.length-1].t=T}this.pa=A;this.pT=T}
    if(!this.pa.length)return false;for(let t=0;t<12;t++){const v=R()*this.pT;let a=0,b=this.pa.length-1;while(a<b){const m=a+b>>1;this.pa[m].t<v?a=m+1:b=m}const[e,s,l,x,z]=this.pa[a],d=H(x-L.px,z-L.pz);if(d<r0||d>r1||e.bad>2)continue;q.g=e;q.dr=R()<.5?1:-1;q.s=cl((q.dr>0?s:e.L-s)+(R()-.5)*l,.1,e.L-.1);q.nx=null;q.pr=null;q.wt=0;q.hold=0;q.vx=q.vz=0;q.ls=R();return true}return false}
  // sideways place on a line: to the right of the middle, each one a little different
  side(q,e,d){const r=Math.min(1.9,d>0?e.r:e.l),l=Math.min(1.9,d>0?e.l:e.r),wd=r+l;return cl(wd>1.1?-l+wd*(.52+q.ls*.48):(r-l)/2+q.ls*.1,-l,r)}
  pos(q,o){this.pt(q.g,q.dr,q.s,o);const f=q.lt===undefined?this.side(q,q.g,q.dr):q.lt;o.tx=o.x-o.uz*f;o.tz=o.z+o.ux*f;return o}
  choose(q){const e=q.g,n=q.dr>0?e.b:e.a,o=this.pt(e,q.dr,e.L,this.o1??={}),hx=o.ux,hz=o.uz;let m=1e9,b=null;for(const g of this.adj.get(n)||[]){const d=g.a==n?1:-1;if(g===e&&g.a!=g.b)continue;if(g===q.no)continue;const t=this.pt(g,d,0,this.o2??={}),c=hx*t.ux+hz*t.uz,k=R()*1.3+(1-c)*.55+(g.X?g.X.k==0?.5:.12:0)+(g===q.pr?3:0)+(g.bad>2?7:0)+(g.L<1.5&&this.adj.get(d>0?g.b:g.a).length<2?6:0);if(k<m){m=k;b=[g,d]}}return b||[e,-q.dr]}
  // may the crossing be started now
  clear(q,X,v){if(X.k==2)return this.sig.ped(X.j,X.g)>X.L/v*.92;const t=X.ef>=this.fr-1?X.eta:99;return X.k==1?t>1.1||X.wf>=this.fr-1&&X.eq&&X.eq.v<.6&&t>.2:t>X.L/v+.8+(X.L>7?.6:0)}
  onx(X,q){if(X.of!=this.fr){X.of=this.fr;X.on.length=0}X.on.push(q)}
  walk(q,dt,p,lead){const w=this.w,G=this.g,fr=this.fr,o=this.o3??={},ox=q.x,oz=q.z,v0=q.v0*1.0;let e=q.g,tx,tz,v=v0,gate=0;
    if(lead){ // beside the one they walk with, or behind where it is narrow
      q.g=lead.g;q.dr=lead.dr;q.s=lead.s;q.nx=lead.nx;e=q.g;const na=e.r+e.l<1.1||e.X&&e.r+e.l<1,k=na?0:q.sl,bk=na?.85:.05;tx=lead.x+N(lead.a)*k-C(lead.a)*bk;tz=lead.z+C(lead.a)*k+N(lead.a)*bk;const D=H(tx-q.x,tz-q.z);v=Math.min(v0*1.5,D*2+((lead.v||0)>.1?lead.v:0));if(D<.12&&lead.v<.15)v=0;const fwx=C(lead.a),fwz=-N(lead.a);tx+=fwx*.9;tz+=fwz*.9;if(D>.05&&lead.v<.15){tx-=fwx*.9;tz-=fwz*.9}}
    else{ // along the line
      this.pt(e,q.dr,q.s,o);{const g=(q.x-o.x)*o.ux+(q.z-o.z)*o.uz;q.s+=g;if(q.mid>0&&(q.x-o.x)**2+(q.z-o.z)**2<9)q.s+=Math.max(0,v0*.55*dt-g);q.jam=cl((q.jam||0)+(g<.4*v0*dt?dt:-2*dt),0,3)}if(q.s<0)q.s=0;if(!q.nx)q.nx=this.choose(q);
      let rest=e.L-q.s;const X=q.nx[0].X;
      if(X&&!e.X){if(rest<2.2){X.wf=rest<1.1?fr:X.wf;const ok=this.clear(q,X,v0);if(ok)q.go=1;else if(rest>.25||!q.go){q.go=0;gate=1}if(gate){v=rest<.35?0:Math.min(v0,rest*1.3);q.wt+=dt;if(q.wt>(X.k==2?75:22)){q.no=q.nx[0];q.nx=this.choose(q);q.no=null;q.wt=0;gate=0;v=v0}}}else q.go=0}
      let turn=0;if(!gate&&rest<1.5&&(!X||q.go&&rest<.7)){const t=this.pt(q.nx[0],q.nx[1],0,this.o2??={});turn=(q.x-t.x)*t.ux+(q.z-t.z)*t.uz} // already on the next line after cutting the corner
      if(rest<.12||e.L<.5&&rest<.3||turn>.12){const t=q.nx;q.pr=e;q.g=t[0];q.dr=t[1];q.s=cl(Math.max(turn,-rest),0,q.g.L);q.wt=0;e=q.g;q.nx=q.nf===e&&q.n2?q.n2:this.choose(q);q.nf=q.n2=null;rest=e.L-q.s}
      const la=q.mid>0?.8:1.25;let s=q.s+la,g=e,d=q.dr;if(s>e.L){if(gate)s=e.L;else{s-=e.L;g=q.nx[0];d=q.nx[1];if(s>g.L){if(q.nf!==g){q.nf=g;const a=q.g,b=q.dr,c=q.pr;q.pr=a;q.g=g;q.dr=d;q.n2=this.choose(q);q.g=a;q.dr=b;q.pr=c}if(!q.n2[0].X&&q.n2[0]!==g){s-=g.L;g=q.n2[0];d=q.n2[1]}if(s>g.L)s=g.L}}}this.pt(g,d,s,o);let f0=q.mid>0?cl(0,-(d>0?g.l:g.r)+.3,(d>0?g.r:g.l)-.3):this.side(q,g,d);
      if(((fr+(q.i||0))&3)==0||q.lt===undefined){const r=d>0?g.r:g.l,l=d>0?g.l:g.r,y=q.y,bad=f=>{for(let b=-.75;b<.4;b+=.5){const x=o.x+o.ux*b-o.uz*f,z=o.z+o.uz*b+o.ux*f;if(w.solid(x,z,y)||!g.X&&b<0&&this.way(x,z,y))return true}return false};q.dv=0;if(bad(f0)){const g0=q.dl||1;for(const k of[.4,-.4,.8,-.8,1.2,-1.2,1.6,-1.6]){const f=f0+k*g0;if(f<=r+.35&&f>=-l-.35&&!bad(f)){q.dv=k*g0;q.dl=Math.sign(q.dv);break}}}}
      f0+=q.dv||0;q.lt=q.lt===undefined?f0:q.lt+cl(f0-q.lt,-.9*dt,.9*dt);const f=gate?cl(q.lt*1.25,-(d>0?g.l:g.r),d>0?g.r:g.l):q.lt;tx=o.x-o.uz*f;tz=o.z+o.ux*f}
    const X=e.X;if(X){this.onx(X,q);if(!lead)v=Math.max(v,v0*1.08)}
    let dx=tx-q.x,dz=tz-q.z,D=H(dx,dz)||1e-3;if(D<.5&&!lead&&!gate){dx+=o.ux*.5;dz+=o.uz*.5;D=H(dx,dz)||1e-3}let wx=dx/D*v,wz=dz/D*v;const hx=dx/D,hz=dz/D;let fx=0,fz=0,slow=1;const gh=q.gh>0,gw=q.fz>=4&&q.mid>0;if(gh)q.gh-=dt;if(q.mid>0)q.mid-=dt;const sq=!gate&&((lead?lead.jam:q.jam)>.7||q.stk>.7),pr=sq?.2:.26; // shoulders turned where it is narrow
    
    for(const n of G.near(q.x,q.z,2.7)){const O=G.o[n];if(O===q)continue;const k=G.k[n],rx=G.x[n]-q.x,rz=G.z[n]-q.z,d2=rx*rx+rz*rz,r=G.r[n],R0=.3+r+(k==PED?sq?-.1:.08:.16);if(d2>(R0+2.4)**2||d2<1e-6)continue;if(O===lead||O.ld===q){const d=Math.sqrt(d2);if(d<.5){fx-=rx/d*(.5-d)*3;fz-=rz/d*(.5-d)*3}continue}if(k!=PED&&O.y!==undefined&&Math.abs(O.y-q.y)>2.4)continue;if(gh&&(k==PED||k==CYC&&(O.v||0)<.3)){const d=Math.sqrt(d2);if(d<.42){fx-=rx/d*(.42-d)*.9;fz-=rz/d*(.42-d)*.9}continue}
      let ux,uz;if(k==PED){ux=O.vx||0;uz=O.vz||0}else{const ov=O.v||0;ux=C(O.a||0)*ov;uz=-N(O.a||0)*ov}
      const d=Math.sqrt(d2),vx=ux-(q.vx*.5+wx*.5),vz=uz-(q.vz*.5+wz*.5),vv=vx*vx+vz*vz,tc=vv>.01?cl(-(rx*vx+rz*vz)/vv,0,2.4):0,cx=rx+vx*tc,cz=rz+vz*tc,c=H(cx,cz),fw=rx*hx+rz*hz;
      if(c<R0&&tc>0){const m=(R0-c)/R0*(1-tc/2.6)*2.1;let sx,sz;const lt=-cx*hz+cz*hx;if(c>.06){const sg=Math.abs(lt)<.07?1:lt>0?-1:1;sx=-hz*sg;sz=hx*sg}else{sx=-hz;sz=hx}fx+=sx*m;fz+=sz*m;if(fw>0&&d-r<1)slow=Math.min(slow,cl((d-r-.3)/.7+(ux*hx+uz*hz)*.35,.12,1))}
      if(d<R0){const m=(R0-d)*3.2;fx-=rx/d*m;fz-=rz/d*m}}
    if(v<.05&&!gate&&!lead){fx*=.5;fz*=.5}const fl=H(fx,fz);if(fl>1.1){fx*=1.1/fl;fz*=1.1/fl}if(v<.05&&fl<.12)fx=fz=0;wx=wx*slow+fx;wz=wz*slow+fz;const sp=H(wx,wz),mx=v0*1.3+.15;if(sp>mx){wx*=mx/sp;wz*=mx/sp}
    const k=ease(dt,5.5);q.vx+=(wx-q.vx)*k;q.vz+=(wz-q.vz)*k;if(v==0&&!fx&&!fz&&H(q.vx,q.vz)<.06)q.vx=q.vz=0;
    // never into a wall, into the street beside a crossing, or into somebody
    const y=q.y,free=(x,z)=>{if(!gw&&w.solid(x,z,y)&&!w.solid(q.x,q.z,y))return 0;if(!gw&&!X&&!(q.go&&q.nx&&q.nx[0].X)&&!(q.pr&&q.pr.X&&q.s<1.2)){const a=this.way(x,z,y);if(a&&!this.way(q.x,q.z,y))return 0}return!this.touch(q,PED,x,z,pr,0,.03,gh?q.fz>=5?3:2:0)};let nx=q.x+q.vx*dt,nz=q.z+q.vz*dt,st=0;
    if(q.vx||q.vz){if(!free(nx,nz)){const V=H(q.vx,q.vz);let ok=0;const g0=q.sg||1;for(let a of SIDE){a*=g0;const c=C(a),s=N(a),x=q.x+(q.vx*c-q.vz*s)*dt*c,z=q.z+(q.vx*s+q.vz*c)*dt*c;const b=Math.abs(a)>1.5;const X2=b?q.x+(-q.vz*Math.sign(a))*dt*.5:x,Z2=b?q.z+q.vx*Math.sign(a)*dt*.5:z;if(free(X2,Z2)){nx=X2;nz=Z2;ok=1;q.sg=Math.sign(a);break}}if(!ok){nx=q.x;nz=q.z;q.bl=w.solid(q.x+q.vx*dt*2,q.z+q.vz*dt*2,y)||!X&&this.way(q.x+q.vx*dt*2,q.z+q.vz*dt*2,y)?1:0;q.vx*=.8;q.vz*=.8;st=1}}}
    q.x=nx;q.z=nz;const mxx=q.x-ox,mzz=q.z-oz,sv=H(mxx,mzz)/Math.max(dt,1e-3);q.sv=(q.sv||0)+(sv-(q.sv||0))*ease(dt,6);q.v=q.sv;
    // turn towards where they go; standing still they face the crossing
    const kh=ease(dt,3.5);q.hx=(q.hx||0)+(mxx/Math.max(dt,1e-3)-(q.hx||0))*kh;q.hz=(q.hz||0)+(mzz/Math.max(dt,1e-3)-(q.hz||0))*kh;const hv=H(q.hx,q.hz);let ta=null;if(lead&&(lead.sv||0)>.4&&H(lead.x-q.x,lead.z-q.z)<1.1)ta=lead.a;else if(hv>.3)ta=Math.atan2(-q.hz,q.hx);else if(lead&&lead.v<.2)ta=lead.a;else if(gate&&q.nx){this.pt(q.nx[0],q.nx[1],Math.min(1,q.nx[0].L),o);ta=Math.atan2(-o.uz,o.ux)}if(ta!==null){const t=wrap(ta-q.a);if(Math.abs(t)>(q.tn?.02:hv<.7?.3:.1)){q.tn=1;q.w=(q.w||0)+(cl(t*16,-14,14)-(q.w||0)*7.5)*Math.min(dt,.05)}else{q.tn=0;q.w=(q.w||0)*(1-ease(dt,9))}}else q.w=(q.w||0)*(1-ease(dt,9));q.a=wrap(q.a+cl(q.w,-3.4,3.4)*dt);
    q.hold=q.sv<.14?(q.hold||0)+dt:q.sv>.24?0:q.hold;q.stk=!gate&&!(lead&&lead.hold>0)&&q.hold>0?(q.stk||0)+dt:0;
    if(q.stk>2.5&&!lead){q.ls=R();if(q.stk>12){q.stk=.01;if(q.bl)e.bad=(e.bad||0)+1;if(X){q.s=cl(q.s,0,e.L)}else{q.dr=-q.dr;q.s=e.L-q.s;q.nx=null;q.pr=null}q.tu=(q.tu||0)+1;if(q.tu>2){q.tu=0;if(H(q.x-p.x,q.z-p.z)>32||!this.L.traf.seen({x:q.x,z:q.z,y:q.y,hl:1}))q.on=0}}}else if(q.sv>.6)q.tu=0;
    // held up: squeeze past each other, then keep to the middle of the path, then turn round
    if(q.ck===undefined||q.cg!==!!gate){q.ck=0;q.cx=q.x;q.cz=q.z;q.cg=!!gate;if(gate)q.fz=0}q.ck+=dt;if(q.ck>=1){const d=H(q.x-q.cx,q.z-q.cz)/q.ck;q.cx=q.x;q.cz=q.z;const idle=gate||lead&&((lead.v||0)<.15&&!(lead.fz>0)||H(lead.x-q.x,lead.z-q.z)<1.2&&d>.2);q.fz=idle||d>.4*v0?Math.max(0,(q.fz||0)-(idle?9:1)):(q.fz||0)+q.ck;q.ck=0;if(q.fz>=1){q.gh=1.6;if(q.fz>=2)q.mid=2.5;if(q.fz>=3&&!this.L.traf.vis(q)||q.fz>14&&H(q.x-p.x,q.z-p.z)>60)q.on=0;else if(q.fz>9&&!lead){q.fz=2;if(!X){e.bad=(e.bad||0)+1;q.dr=-q.dr;q.s=e.L-q.s;q.nx=null;q.pr=null}}}}
    if(w.solid(q.x,q.z,q.y)){q.bad=(q.bad||0)+dt;if(q.bad>(q.fz>=4?4:1.2))q.on=q.bad=0}else q.bad=0;
    return mxx*C(q.a)-mzz*N(q.a)}
}
