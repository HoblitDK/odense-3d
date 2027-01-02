// Guided tours past the places in news.json, one unbroken ride without stops: the way is found along the map's own streets, then either the visitor steers
// (a line on the ground and an arrow show the way) or the vehicle and the camera move by themselves. Loaded when a tour starts.
import * as THREE from 'three';
const C=Math.cos,N=Math.sin,cl=(v,a,b)=>Math.max(a,Math.min(b,v)),wrap=a=>Math.atan2(N(a),C(a)),ss=(a,b,v)=>{v=cl((v-a)/(b-a),0,1);return v*v*(3-2*v)},ease=(dt,k)=>1-Math.exp(-dt*k);
const DR=/^(tertiary|secondary|residential|unclassified|living_street|tertiary_link|secondary_link)$/,calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
// v: top speed, r: free room to each side, al: side pull in bends, up/dn: speeding up and braking, lead: where "next stop" puts you, near: counts as arrived when steering yourself
// d,h: camera behind and above, see: how far before a stop the camera starts to turn
const K={bike:{v:4.9,r:.5,al:1.1,up:.9,dn:.9,lead:26,near:9,d:4.6,h:2.25,ah:7,see:22,hd:.6},walk:{v:1.6,r:.36,al:2,up:1,dn:.8,lead:9,near:6,d:3.2,h:1.95,ah:5,see:10,hd:.45},car:{v:10.5,r:1.05,al:1.7,up:1.5,dn:1.7,lead:45,near:15,d:7.2,h:2.9,ah:12,see:38,hd:1.35},heli:{v:19,up:2.6,dn:2,lead:110,near:75,d:18,h:6.5,see:120}};
const felt=(k,y,rv)=>{const h=y.h,d=DR.test(h),wrong=y.o==1&&rv||y.o==-1&&!rv; // metres felt per metre, 0: not allowed
  if(k=='car')return d&&!wrong?h=='living_street'?1.6:/^(sec|ter)/.test(h)?1:1.25:0;
  if(k=='bike')return h=='cycleway'?wrong?2.6:.85:d?wrong?4:/^(sec|ter)/.test(h)&&!(y.cl||y.cr)?1.5:1:{pedestrian:1.1,path:1.5,service:1.5,track:1.6,footway:3}[h]||0;
  return h=='pedestrian'?1:h=='footway'||h=='path'?1.05:d?1.4:h=='cycleway'?1.8:1.5};
// ---------- finding the way ----------
class Way{constructor(G,k){this.G=G;this.W=G.W;this.k=k;this.r=K[k].r;this.P=G.W.w.pts;this.adj=G.life.adj;this.ok=new Map;
    const o=this.ob=new Map,add=(x,z,r)=>{const q=Math.floor(x/8)*4096+Math.floor(z/8);(o.get(q)||o.set(q,[]).get(q)).push([x,z,r])},R={tree:.3,lamp:.15,bollard:.15,signal:.2,sign:.1,bin:.35,statue:.9,fountain:2.4,table:.75,picnic:1,bench:.8,pbike:.6,rack:.6,pot:.35,play:1.5,parasol:.1,busstop:1.2,bed:1},pr=G.W.w.props;
    for(const n in R)for(const p of pr[n]||[])add(p[0],p[2],R[n]);for(const p of pr.car||[])for(const s of[-1.3,0,1.3])add(p[0]+C(p[3])*s,p[2]-N(p[3])*s,.95)}
  free(x,z,r=this.r){const W=this.W;if(W.solid(x,z))return false;for(let q=r;q>.2;q-=.45){const n=q>.7?14:8;for(let i=0;i<n;i++){const a=i*6.2832/n;if(W.solid(x+C(a)*q,z+N(a)*q))return false}}return true}
  things(x,z,r=this.r){let m=0;const i=Math.floor(x/8),j=Math.floor(z/8);for(let a=-1;a<2;a++)for(let b=-1;b<2;b++)for(const o of this.ob.get((i+a)*4096+j+b)||[])m=Math.max(m,o[2]+r+.12-Math.hypot(o[0]-x,o[1]-z));return m}
  cost(e){let c=this.ok.get(e);if(c!==undefined)return c;c=felt(this.k,e.y,e.rv);if(c){const A=this.P[e.a],B=this.P[e.b],ux=(B[0]-A[0])/e.L,uz=(B[1]-A[1])/e.L;for(let s=0;s<=e.L&&c;s+=1.2){let g=0;for(let o=0;o<2.6&&!g;o+=.4)for(const q of[o,-o])if(this.free(A[0]+ux*s-uz*q,A[1]+uz*s+ux*q,this.r*.9)){g=1;break}if(!g)c=0}}this.ok.set(e,c);return c}
  snap(x,z){let m=1e9,L=[];for(const e of this.G.life.E){const A=this.P[e.a],B=this.P[e.b];if(Math.min(A[0],B[0])>x+90||Math.max(A[0],B[0])<x-90||Math.min(A[1],B[1])>z+90||Math.max(A[1],B[1])<z-90)continue;const t=cl(((x-A[0])*(B[0]-A[0])+(z-A[1])*(B[1]-A[1]))/e.L/e.L,0,1),d=Math.hypot(A[0]+(B[0]-A[0])*t-x,A[1]+(B[1]-A[1])*t-z);if(d>m+.01)continue;if(!this.cost(e))continue;if(d<m-.01)L=[];m=Math.min(m,d);L.push({e,t})}return L}
  turn(e,f){const P=this.P,h=q=>Math.atan2(P[q.b][1]-P[q.a][1],P[q.b][0]-P[q.a][0]),d=Math.abs(wrap(h(f)-h(e)));return d>2.5?{car:900,bike:40,walk:4}[this.k]:d*(this.k=='walk'?.5:3)}
  // shortest way from one of `from` to one of `to`; each is a place on a directed piece of street
  leg(from,to){let best=null;const T=new Map(to.map(q=>[q.e,q.t])),D=new Map,prev=new Map,H=[],push=(g,e)=>{let i=H.length;H.push([g,e]);while(i){const p=i-1>>1;if(H[p][0]<=g)break;H[i]=H[p];H[p]=[g,e];i=p}},pop=()=>{const r=H[0],l=H.pop();if(H.length){let i=0;for(;;){let c=i*2+1;if(c>=H.length)break;if(c+1<H.length&&H[c+1][0]<H[c][0])c++;if(H[c][0]>=l[0])break;H[i]=H[c];i=c}H[i]=l}return r};
    for(const q of from){const c=this.cost(q.e),t=T.get(q.e);if(t!==undefined&&t>=q.t){const g=(t-q.t)*q.e.L*c+(q.g||0);if(!best||g<best.g)best={g,l:[q.e],s:q,t}}const g=(1-q.t)*q.e.L*c+(q.g||0);if(g<(D.get(q.e)??1e9)){D.set(q.e,g);prev.set(q.e,q);push(g,q.e)}}
    while(H.length){const[g,e]=pop();if(g>D.get(e))continue;if(best&&g>best.g)break;for(const f of this.adj.get(e.b)||[]){const c=this.cost(f);if(!c)continue;const u=g+this.turn(e,f),t=T.get(f);if(t!==undefined&&u+t*f.L*c<(best?.g??1e9)){const l=[f];let p=e;for(;;){l.unshift(p);const q=prev.get(p);if(q.e){best={g:u+t*f.L*c,l,s:q,t};break}p=q}}const v=u+f.L*c;if(v<(D.get(f)??1e9)){D.set(f,v);prev.set(f,e);push(v,f)}}}
    return best}
  // through all stops: points a metre apart with the side to keep to, and where each stop is
  route(S){const P=this.P,pts=[],mark=[];let from=this.snap(S[0].x,-S[0].n);const add=(e,t0,t1)=>{const A=P[e.a],B=P[e.b],n=Math.max(1,Math.round((t1-t0)*e.L)),y=e.y,d=DR.test(y.h),o=this.k=='car'?y.o?0:Math.min(1.9,y.w/4):this.k=='walk'?d?y.w/2+1.3:.5:d?(y.o?0:cl(y.w/2-1,.8,(y.cl||y.cr)?y.w/2+1:3.4)):y.h=='cycleway'?.45:.7;for(let i=pts.length?1:0;i<=n;i++){const t=t0+(t1-t0)*i/n;pts.push({x:A[0]+(B[0]-A[0])*t,z:A[1]+(B[1]-A[1])*t,o,d})}};
    const stops=[S[0]],end=new Set;for(let i=1;i<S.length;i++){for(const v of S[i].via||[])stops.push({x:v[0],n:v[1],y:v[2],title:S[i].title});stops.push(S[i]);end.add(stops.length-1)}
    let pv=S[0];S=stops;for(let i=1;i<S.length;i++){const Z=S[i];if(Z.y!=null||pv.y!=null){ // below ground or on a deck: straight from point to point at the given heights
        if(i==1&&!mark.length)mark.push(0);const g=q=>q.y??this.W.gy(q.x,-q.n),l=Math.hypot(Z.x-pv.x,Z.n-pv.n),n=Math.max(1,Math.round(l)),y0=g(pv),y1=g(Z);for(let j=pts.length?1:0;j<=n;j++){const t=j/n;pts.push({x:pv.x+(Z.x-pv.x)*t,z:-(pv.n+(Z.n-pv.n)*t),o:0,fix:1,y:y0+(y1-y0)*t})}if(end.has(i))mark.push(pts.length-1);pv=Z;if(Z.y==null)from=this.snap(Z.x,-Z.n);continue}
      pv=Z;const q=this.leg(from,this.snap(Z.x,-Z.n));if(!q)throw Error('ingen vej til '+S[i].title);if(!mark.length){ // a little of the street behind the first stop, for the camera
        let e=q.l[0],t=q.s.t,m=K[this.k].d+3;const b=[[e,Math.max(0,t-m/e.L),t]];m-=t*e.L;while(m>0){let f=null,w=1.1;for(const g of this.adj.get(e.a)||[]){const r=g.b==e.b?null:(this.adj.get(g.b)||[]).find(r=>r.b==g.a&&r.y==g.y);if(!r||!this.cost(r))continue;const d=this.turn(r,e)/(this.k=='walk'?.5:3);if(d<w){w=d;f=r}}if(!f)break;b.push([f,Math.max(0,1-m/f.L),1]);m-=f.L;e=f}for(const s of b.reverse())add(...s);mark.push(Math.max(0,pts.length-1))}q.l.forEach((e,j)=>add(e,j?0:q.s.t,j==q.l.length-1?q.t:1));if(end.has(i))mark.push(pts.length-1);const e=q.l.at(-1);from=[{e,t:q.t}];const b=(this.adj.get(e.b)||[]).find(f=>f.b==e.a&&f.y==e.y);if(b&&this.cost(b))from.push({e:b,t:1-q.t,g:{car:900,bike:40,walk:4}[this.k]})}
    return this.line(pts,mark)}
  line(p,mark,keep){let L;const big=new Float32Array(p.length);for(let t=0;t<(this.k=="car"?7:1);t++){L=this.lay([...p],mark,keep,big);if(!L||this.k!='car')break;let hit=0;const c=this.G.V.car;for(let i=0;i<p.length;i++){const s=L.c[i],q=L.at(s);if(c.hitAt(q[0],q[1],L.dir(s,1.35))){hit=1;for(let j=Math.max(0,i-9-t*2);j<Math.min(p.length,i+10+t*2);j++)big[j]=Math.max(big[j],(t+1)*.25)}}if(!hit)break}return L} // a car needs more room in tight bends
  lay(p,mark,keep,big){const n=p.length,k=this.k,W=this.W;if(n<2)return null;const sm=(m)=>{for(let j=0;j<m;j++){let a=p[0];for(let i=1;i<n-1;i++){const b=p[i],c=p[i+1],q={...b,x:b.x+((a.x+c.x)/2-b.x)*.6,z:b.z+((a.z+c.z)/2-b.z)*.6,o:b.o+((a.o+c.o)/2-b.o)*.6};a=b;p[i]=q}}};sm(k=='car'?10:k=='bike'?5:3);
    // choose the free strip beside the middle line, changing side as little as possible
    const H=.25,M=18,w=M*2+1,nr=p.map((q,i)=>{const a=p[Math.max(0,i-2)],b=p[Math.min(n-1,i+2)],l=Math.hypot(b.x-a.x,b.z-a.z)||1;return[-(b.z-a.z)/l,(b.x-a.x)/l]}),Q=new Float32Array(n*w),B=new Int8Array(n*w),st=k=='car'?1:2;
    for(let i=0;i<n;i++)for(let j=0;j<w;j++){const o=(j-M)*H,x=p[i].x+nr[i][0]*o,z=p[i].z+nr[i][1]*o;let c=(o-p[i].o)**2*.12;if(i==0&&keep)c+=o*o*50;if(p[i].fix)c=o?1e5:0;else if(!this.free(x,z))c+=4000;else if(big[i]&&!this.free(x,z,this.r+big[i]))c+=900;else if(!this.free(x,z,this.r+.35))c+=1.5;const t=p[i].fix?0:this.things(x,z);if(t>0)c+=120+t*60;const g=W.c(x,z);if(k=='car'&&g!=1)c+=g==4||g==5?1:14;if(k=='bike'&&g==2&&p[i].d)c+=3;if(k=='walk'&&g==1)c+=1.5;if(g==0)c+=3;let m=i?1e9:0;if(i)for(let d=-st;d<=st;d++){const q=j+d;if(q<0||q>=w)continue;const u=Q[(i-1)*w+q]+d*d*(k=='car'?.9:.4);if(u<m){m=u;B[i*w+j]=d}}Q[i*w+j]=m+c}
    let j=0;for(let q=1;q<w;q++)if(Q[(n-1)*w+q]<Q[(n-1)*w+j])j=q;for(let i=n-1;i>=0;i--){const o=(j-M)*H;p[i]={x:p[i].x+nr[i][0]*o,z:p[i].z+nr[i][1]*o,o:0,fix:p[i].fix,y:p[i].y};j+=B[i*w+j]}
    const good=(x,z,i)=>this.free(x,z,this.r+big[i])&&this.things(x,z)<=0;for(let m=0;m<(k=='car'?90:k=='bike'?26:12);m++)for(let i=1;i<n-1;i++){if(p[i].fix)continue;const a=p[i-1],b=p[i],c=p[i+1],x=b.x+((a.x+c.x)/2-b.x)*.6,z=b.z+((a.z+c.z)/2-b.z)*.6;const h=q=>this.free((x+q.x)/2,(z+q.z)/2);if(good(x,z,i)&&(h(a)&&h(c)||!this.free((b.x+a.x)/2,(b.z+a.z)/2)||!this.free((b.x+c.x)/2,(b.z+c.z)/2))||!good(b.x,b.z,i)&&(this.free(x,z)||!this.free(b.x,b.z)))p[i]={x,z}}
    return new Line(p,mark,K[k])}}
// a line with its length along the way and the speed each place allows
class Line{constructor(p,mark,q){this.p=p;const c=this.c=[0],n=p.length;for(let i=1;i<n;i++)c.push(c[i-1]+Math.hypot(p[i].x-p[i-1].x,p[i].z-p[i-1].z));this.L=c[n-1];this.stops=mark.map(i=>c[i]);const v=this.v=new Float32Array(n).fill(q.v);
    for(let i=0;i<n;i++){const k=Math.abs(wrap(this.dir(c[i]+1.5,.9)-this.dir(c[i]-1.5,.9)))/3;v[i]=Math.max(q.v*.22,Math.min(q.v,Math.sqrt(q.al/Math.max(k,1e-3))))}
    for(let i=n-2;i>=0;i--)v[i]=Math.min(v[i],Math.sqrt(v[i+1]**2+2*q.dn*.8*(c[i+1]-c[i])));for(let i=1;i<n;i++)v[i]=Math.min(v[i],Math.sqrt(v[i-1]**2+2*q.up*(c[i]-c[i-1])))}
  i(s){const c=this.c;let a=0,b=c.length-1;while(b-a>1){const m=a+b>>1;c[m]<=s?a=m:b=m}return a}
  at(s){const i=this.i(s),a=this.p[i],b=this.p[i+1]||a,k=(s-this.c[i])/(this.c[i+1]-this.c[i]||1);return[a.x+(b.x-a.x)*k,a.z+(b.z-a.z)*k]} // runs straight on past both ends
  y(s){const i=this.i(s),a=this.p[i].y,b=this.p[i+1]?.y;return a==null?undefined:a+((b??a)-a)*cl((s-this.c[i])/(this.c[i+1]-this.c[i]||1),0,1)}
  dir(s,h){const a=this.at(s-h),b=this.at(s+h);return Math.atan2(-(b[1]-a[1]),b[0]-a[0])}
  top(s){const i=this.i(s),k=cl((s-this.c[i])/(this.c[i+1]-this.c[i]||1),0,1);return this.v[i]+((this.v[i+1]??this.v[i])-this.v[i])*k}
  near(x,z,a=0,b=1e9){let m=1e9,r=a;for(let i=this.i(a);i<this.p.length-1&&this.c[i]<=b;i++){const A=this.p[i],B=this.p[i+1],dx=B.x-A.x,dz=B.z-A.z,l=dx*dx+dz*dz||1e-6,t=cl(((x-A.x)*dx+(z-A.z)*dz)/l,0,1),d=Math.hypot(A.x+dx*t-x,A.z+dz*t-z);if(d<m){m=d;r=this.c[i]+t*Math.sqrt(l)}}return[r,m]}}
// the helicopter flies a smooth curve over the roofs
class Arc{constructor(S,g){const c=this.q=new THREE.CatmullRomCurve3(S.map(s=>new THREE.Vector3(s.x,g(s.x,-s.n)+(s.h||65),-s.n)),false,'centripetal');c.arcLengthDivisions=(S.length-1)*80;const l=c.getLengths();this.L=c.getLength();this.stops=S.map((_,i)=>l[i*80]);this.c=l}
  pt(s){return this.q.getPointAt(cl(s/this.L,0,1))}at(s){const p=this.pt(s);return[p.x,p.z]}dir(s,h){const a=this.at(Math.max(0,Math.min(this.L-2*h,s-h))),b=this.at(Math.min(this.L,Math.max(2*h,s+h)));return Math.atan2(-(b[1]-a[1]),b[0]-a[0])}top(){return K.heli.v}
  near(x,z,a=0){let m=1e9,r=a;for(let s=a;s<=this.L;s+=8){const p=this.at(s),d=Math.hypot(p[0]-x,p[1]-z);if(d<m){m=d;r=s}}return[r,m]}}
// ---------- the tour ----------
const el=(h)=>{const d=document.createElement('div');d.innerHTML=h;return d.firstElementChild};
let fadeEl;const fadeTo=(v,t)=>{fadeEl??=document.body.appendChild(el('<div id="tfade"><p></p></div>'));fadeEl.style.opacity=v;fadeEl.style.visibility=v>.01?'visible':'hidden';if(t!==undefined)fadeEl.firstChild.textContent=t};
export class Tour{
  constructor(G,kind,auto,stops,done){Object.assign(this,{G,kind,auto,S:stops,done,k:0,s:0,v:0,lat:0,hold:0,wait:0,w:0,pause:false,fade:1,on:true,t:0,log:[]});this.q=K[kind];
    const h=G.V.heli;if(G.bike===h&&kind!='heli'){h.place(h.x,h.z,h.a);h.alt=0;h.out=false}G.ride(kind);if(auto)G.say('',0);this.b=G.bike;if(this.b.w.lay){this.b.w.lay=0;if(kind=='car')this.b.life=G.life}
    if(kind=='heli')this.L=new Arc(stops,(x,z)=>this.gr(x,z));else{this.way=new Way(G,kind);this.L=this.way.route(stops)}
    this.put(this.L.stops[0]);fadeTo(1,'Henter '+stops[0].title);this.f={to:0,wait:1,t0:performance.now()};this.env(stops[0],true);this.ui();this.arrive(0);if(auto)this.hold=0}
  gr(x,z){const W=this.G.W;return W.in(x,z)||!W.edge?W.ht(x,z):W.edge.ht(x,z)}
  // ---- what the visitor sees
  ui(){this.full=true;this.guide();this.mode()}
  mode(){this.pause=false;this.show(this.full);this.G.ui.tour(this)}
  text(){this.show(true)}
  // full: with the text about the place, otherwise only the name and the buttons
  show(v){if(v===this.full&&this.i===this.shown&&this.auto===this.wasauto)return;this.full=v;this.shown=this.i;this.wasauto=this.auto;this.G.ui.tour(this)}
  // hour and weather of a stop; the visitor's own come back when the tour ends
  env(s,now){const E=this.G.E;this.own??={h:E.h,rt:E.rt};if(s.time!=null){this.hr=s.time;this.hs=Math.max(.035,Math.abs(s.time-E.h)/60);if(now){E.h=this.hr;this.G.light(true)}}if(s.rain!=null){E.rt=s.rain;if(now)E.rain=E.rt}if(s.time!=null||s.rain!=null||s.wet!=null)this.wet=s.wet?1:0;if(now&&(this.wet||E.rt))this.G.U.wet.value=1;
    if(now&&s.time!=null){const G=this.G;this.cold=G.hold=true;Promise.race([G.warm(),new Promise(a=>setTimeout(a,12000))]).finally(()=>{this.cold=G.hold=false})}} // night needs other graphics programs: built behind the dark screen
  sky(dt){const E=this.G.E;if(this.wet)this.G.U.wet.value=1;if(this.hr==null||E.h==this.hr)return;const d=this.hr-E.h;if(this.eh!=null&&this.eh!=E.h){this.hr=null;this.own.h=E.h;return}this.ht=(this.ht||0)+dt;if(this.ht<.1)return;E.h=Math.abs(d)<.04?this.hr:E.h+Math.sign(d)*Math.min(Math.abs(d),this.hs);this.ht=0;this.eh=E.h;this.G.light(E.h==this.hr)}
  arrive(i){this.i=i;this.k=i+1;if(i)this.env(this.S[i]);this.ct=this.hold=this.S[i].seconds||8;if(this.auto)this.hold=this.k<this.S.length?0:3;this.h0=this.hold||1;this.text();this.log.push({i,t:this.t});this.S[i].sent=0;this.L2=null}
  steer(){if(this.f)return;if(this.auto){this.auto=false;this.mode();this.release();this.G.say(this.kind=='heli'?'Du styrer nu. Flyv mod den gule søjle.':'Du styrer nu. Følg den gule linje.',3500)}else{this.auto=true;this.cy=undefined;this.mode();const[s,d]=this.L.near(this.b.x,this.b.z,Math.max(0,this.L.stops[this.i]-this.q.see-3)),e=Math.abs(wrap(this.L.dir(s,1)-this.b.a));this.hold=0;if(this.kind=='heli'&&d<60||d<2&&e<.5&&s>this.s-60){this.s=s;this.v=Math.max(0,this.b.v);this.lat=0;this.off=[this.b.x-this.L.at(s)[0],this.b.z-this.L.at(s)[1]];if(this.kind=='heli')this.y=this.b.y}else this.jump(Math.min(s,this.L.stops[this.k]??this.L.L))}}
  // hand the vehicle over with the speed it has
  release(){const b=this.b;b.v=this.v;if(this.kind=='heli'){b.v=Math.max(0,this.v*C(wrap(this.L.dir(this.s,4)-b.a)));b.vy=0;b.air=true}this.L2=null}
  pauseSet(v){this.pause=v;this.G.ui.tour(this)}
  next(){if(this.f)return;if(this.pause)this.pauseSet(false);if(this.k>=this.S.length){this.finish();return}const t=this.L.stops[this.k],a=this.L.stops[this.k-1];this.jump(Math.max((a+t)/2,t-this.q.lead,this.auto&&this.hold<=0&&t-this.s<this.q.lead*1.5?t-.5:0))}
  jump(s){this.f={to:1,run:()=>{this.hold=0;this.show(false);this.put(s);this.f={to:0,wait:1,t0:performance.now()}}}}
  end(){this.stop();this.G.say('Turen er slut. Du styrer selv.',3000)}
  finish(){if(!this.on)return;this.stop();this.done?.(this)}
  stop(){if(!this.on)return;if(this.auto&&this.G.bike===this.b)this.release();this.on=false;this.auto=false;{const o=this.own,E=this.G.E;if(o&&(o.h!=E.h||o.rt!=E.rt)){E.h=o.h;E.rt=o.rt;this.G.light(true)}}fadeTo(0,'');this.f=null;this.G.ui.tour(null);for(const m of this.gd||[]){m.removeFromParent();m.geometry.dispose()}this.gd=null}
  key(k){ // true: the key was for the tour
    if(k=='p'&&this.auto){this.pauseSet(!this.pause);return true}if(k=='enter'&&document.activeElement?.tagName!='BUTTON'){this.next();return true}
    if(this.auto&&!this.f&&(/^(w|a|s|d|arrow(up|down|left|right))$/.test(k)&&!this.G.ui.busy()||this.kind=='heli'&&/^[eq]$/.test(k)))this.steer();return false}
  // ---- moving by itself
  put(s){const L=this.L,b=this.b;this.s=cl(s,0,L.L);this.v=0;this.lat=this.lt=0;this.off=null;this.cy=undefined;this.wait=0;this.L2=null;const p=L.at(this.s);b.x=p[0];b.z=p[1];b.v=b.st=0;b.a=L.dir(this.s,this.q.hd||6);b.pitch=b.roll2=0;if(b.lean!==undefined)b.lean=0;
    if(this.kind=='heli'){b.y=this.y=L.pt(this.s).y;b.air=true;b.rpm=1;b.vy=b.side=0;b.alt=b.y-this.gr(b.x,b.z);this.ya=b.a;this.yr=0}else b.y=L.y(this.s)??this.G.W.gy(b.x,b.z);this.G.W.update(b.x,b.z,b.y)}
  // full speed of this moment: bends, the next stop, and whoever is in the way
  free(dt){const L=this.L,q=this.q,G=this.G,b=this.b,e=L.L;let v=Math.min(L.top(this.s),L.top(this.s+this.v*.25),Math.sqrt(2*q.dn*Math.max(0,e-this.s))+.06);if(this.kind=='heli')return v;
    const car=this.kind=='car',hl=car?2.35:this.kind=='bike'?.95:.3,hw=car?.95:.35,far=hl+5+this.v*this.v/q.dn*.6+(car?5:0),ob=this.near??=[];ob.length=0;const add=(x,z,r,o,mv)=>{if(Math.abs(x-b.x)<far+4&&Math.abs(z-b.z)<far+4)ob.push([x,z,r,o,mv])},life=G.life;
    if(this.ghost>0)this.ghost-=dt;else{for(const p of life.ped)if(p.on)add(p.x,p.z,.32,p,!p.st);for(const p of life.cyc)if(p.on)for(const o of[-.5,.5])add(p.x+C(p.a)*o,p.z-N(p.a)*o,.42,p,1);for(const p of life.cars)if(p.on)for(const[x,z,r]of life.traf.dots(p))add(x,z,r,p,2);for(const T of life.tr)for(const u of T.u)if(u.x!==undefined&&!u.bad)for(let o=-u.hl;o<=u.hl;o+=1.2)add(u.x+C(u.a)*o,u.z-N(u.a)*o,1.35,T,3)}
    // sideways room: on foot and by bicycle people are passed, a car keeps its lane
    const pts=[];for(let s=.4;s<far;s+=.8){const p=L.at(this.s+s),a=L.dir(this.s+s,1);pts.push([p[0],p[1],N(a),C(a),s])}const gap=(l,hard)=>{let m=99;for(const[x,z,rx,rz,s]of pts){const X=x+rx*l,Z=z+rz*l;if(hard&&s<6&&l&&!this.way.free(X,Z))return Math.min(m,s);if(s>=m)break;for(const o of ob){const d=Math.hypot(o[0]-X,o[1]-Z);if(d<o[2]+hw+.1&&s>hl*.3){m=Math.min(m,s-hl);this.bl=o[3];break}}}return m};
    let g;if(car)g=gap(0);else{let bc=1e9;g=0;for(let i=-6;i<=6;i++){const l=i*.3,m=gap(l,1),c=Math.abs(l)*.7+Math.abs(l-this.lt)*.8+Math.max(0,7-m)*1.5;if(c<bc-.01){bc=c;this.nl=l;g=m}}this.lt=this.nl}
    if(g<98)v=Math.min(v,Math.sqrt(2*q.dn*Math.max(0,g-(car?1.4:.25))));
    return v}
  move(dt){const L=this.L,q=this.q,b=this.b,G=this.G;const nx=this.S[this.k];if(nx?.tram&&!nx.sent&&L.stops[this.k]-this.s<75){nx.sent=1;this.tram(nx)}if(this.kind=='car'&&(this.ck=(this.ck||0)-dt)<0){this.ck=.5;this.clear()}if(this.hold>0||this.pause)this.v=Math.max(0,this.v-q.dn*2*dt);
    if(this.pause){this.pose(dt,0);return}
    if(this.hold>0){this.hold-=dt;if(this.hold<=0){if(this.k>=this.S.length){this.finish();return}this.show(false)}this.pose(dt,0);return}
    const e=L.L,v=this.free(dt),v0=this.v;this.v+=cl(v-this.v,-q.dn*2.6*dt,q.up*dt);if(this.v<0)this.v=0;const ds=Math.min(this.v*dt,Math.max(0,e-this.s));this.s+=ds;this.pose(dt,ds,(this.v-v0)/dt);
    if(this.ct>0&&(this.ct-=dt)<=0)this.show(false);if(this.k<this.S.length&&L.stops[this.k]-this.s<(this.k==this.S.length-1?.12:this.q.see*.55)){this.arrive(this.k);return}
    // held up for a few seconds: a short dark moment, and the road is clear
    this.wait=this.v<.12?this.wait+dt:Math.max(0,this.wait-dt*3);if(this.wait>2.5){this.wait=0;this.moved=(this.moved||0)+1;this.why=this.bl;const o=this.bl;this.f={to:1,run:()=>{if(this.kind=='car')this.clear(1);if(o&&!o.u)o.on=0;else if(o){let s=this.s;for(let k=0;k<30&&s<e-2;k++){s+=1.5;const p=L.at(s);if(!o.u.some(u=>u.x!==undefined&&Math.hypot(u.x-p[0],u.z-p[1])<u.hl+3))break}this.put(s)}this.ghost=2.5;this.f={to:0,t0:performance.now()}}}}}
  pose(dt,ds,acc=0){const L=this.L,b=this.b,q=this.q,W=this.G.W;let[x,z]=L.at(this.s);
    if(this.off){const k=Math.exp(-dt*1.2);this.off[0]*=k;this.off[1]*=k;x+=this.off[0];z+=this.off[1];if(Math.hypot(...this.off)<.01)this.off=null}
    if(this.kind=='heli'){const S=this.S,i=this.k,w=this.look(),h=L.dir(this.s,8);let want=h;if(w[1]>.01){const l=S[w[0]].look,a=Math.atan2(l[1]+z,l[0]-x);want=h+wrap(a-h)*w[1]}const yr=cl(wrap(want-b.a)*.9,-.45,.45)*(calm?.6:1);this.yr+=(yr-this.yr)*ease(dt,1.6);b.a+=this.yr*dt;
      // never lower than ten metres above the roofs ahead
      let y=L.pt(this.s).y;const R=b.roofs;if(R)for(let s=-10;s<=70;s+=8){const p=L.at(this.s+s);for(const o of[-5,0,5])y=Math.max(y,R(p[0]+o,p[1]+o)+10)}this.vy=(this.vy||0)+(cl((y-this.y)*.7,-4,7)-(this.vy||0))*ease(dt,2);this.y+=this.vy*dt;b.t+=dt;b.x=x;b.z=z;b.y=this.y+N(b.t*.8)*.12;b.v=this.v;b.vy=0;b.rpm=1;b.air=true;b.odo+=ds;
      b.pitch+=((-cl(acc,-3,3)*.03-this.v*.0035+N(b.t*.9)*.005)-b.pitch)*ease(dt,1.8);b.roll2+=((this.yr*(.12+this.v*.011)+N(b.t*.7)*.008)-b.roll2)*ease(dt,2);b.out=!W.in(x,z,12);b.alt=b.y-this.gr(x,z);b.st=0;return}
    const l0=this.lat;this.lat+=cl((this.lt-this.lat)*2,-1,1)*Math.min(1,this.v*.35)*dt;let h=L.dir(this.s,q.hd);x+=N(h)*this.lat;z+=C(h)*this.lat;h-=Math.atan((this.lat-l0)/Math.max(ds,.004))*(ds>.001?1:0);
    const k=(L.dir(this.s+.6,q.hd)-L.dir(this.s-.6,q.hd)),kap=wrap(k)/1.2;b.x=x;b.z=z;if(ds>1e-5)b.a+=wrap(h-b.a)*ease(dt,this.kind=='walk'?5:9);b.v=this.v;b.hit=0;b.acc=acc;b.odo+=ds;
    const c=C(b.a),s=N(b.a),kn=this.kind,dk=L.y(this.s),g=(f,l=0)=>dk==null?W.gy(x+c*f-s*l,z-s*f-c*l):L.y(this.s+f)??dk;
    if(kn=='bike'){const y1=g(.58),y2=g(-.52),e=ease(dt,16);b.y+=((y1*.52+y2*.58)/1.1-b.y)*e;b.pitch+=(Math.atan2(y1-y2,1.1)-b.pitch)*e;b.st+=(Math.atan(kap*1.1)-b.st)*ease(dt,6);b.lean+=(Math.atan(this.v*this.v*kap/9.81)*.85-b.lean)*ease(dt,7);b.roll+=ds/.34;b.cad+=((this.v>.4&&acc>-.35?Math.min(7.6,2.2+this.v*.78):0)-b.cad)*ease(dt,5);b.ped+=b.cad*dt}
    else if(kn=='walk'){const q=b.q,S=q.A.cs;b.y+=(g(0)-b.y)*ease(dt,14);b.up=b.vy=0;q.v=this.v;q.wc=0;q.mixC=4;q.mixW=Math.min(1,this.v/.8);q.ph+=ds/S[0].str;b.st=0}
    else{const y1=g(1.4),y2=g(-1.4),l=g(0,.8),r=g(0,-.8),e=ease(dt,11),f=ease(dt,7);b.y+=((y1+y2)/2-b.y)*e;b.pitch+=(Math.atan2(y1-y2,2.8)-b.pitch)*e;b.roll2=(b.roll2||0)+(-Math.atan2(r-l,1.6)-(b.roll2||0))*e;b.st+=(Math.atan(kap*2.7)-b.st)*ease(dt,6);b.lp+=(cl(acc,-9,5)*.006-b.lp)*f;b.lr+=(cl(-this.v*this.v*kap,-8,8)*.007-b.lr)*f;b.wr+=ds/.335;b.br=acc<-.5||this.v<.1}}
  // a stop with "tram": the nearest light rail set that nobody can see is moved up the line, so that it passes while you are there
  tram(s,d=135){const F=this.G.life,V=F.traf;let m=40,S,Tb=null;const c=F.tr.find(t=>t.kind=='tram')?.c;if(!c)return;for(let u=0;u<c.l;u+=8){const o=F.onchain(c,u,{}),d=Math.hypot(o.x-s.look[0],o.z+s.look[1]);if(d<m){m=d;S=u}}if(S===undefined)return;const near=u=>u.x!==undefined&&Math.hypot(u.x-s.x,u.z+s.n);for(const t of F.tr)if(t.c===c){if(t.u.some(u=>near(u)<170))return;if(!t.u.some(u=>V.seen(u)))Tb=t}if(Tb){Tb.s=S-d;Tb.v=9;Tb.w=-5}}
  // queues in the traffic ahead are taken away: out of sight while driving, all of them in a dark moment
  clear(all){const L=this.L,V=this.G.life.traf,P=[];for(let s=this.s+4;s<this.s+(all?50:220)&&s<L.L;s+=5)P.push(L.at(s));const C=this.G.cam.position,e=this.G.cam.matrixWorld.elements,auto=this.auto;for(const c of this.G.life.cars)if(!c.on)continue;else if(auto&&(c.x-C.x)*-e[8]+(c.z-C.z)*-e[10]<2&&Math.hypot(c.x-C.x,c.z-C.z)<14)c.on=0; /* a follower would stand in the camera */ else if(c.wait>(all?.5:4)&&(all||!V.seen(c)||c.wait>12&&Math.hypot(c.x-C.x,c.z-C.z)>65)&&P.some(p=>Math.hypot(p[0]-c.x,p[1]-c.z)<(all?7:12)))c.on=0}
  // which stop to look at, and how much
  look(){const T=this.L.stops,q=this.q;let b=[this.i,0];for(const i of[this.i,this.k])if(i<T.length){const d=T[i]-this.s,w=d>=0?1-ss(q.see*.15,q.see,d):1-ss(q.see*.05,q.see*.5,-d);if(w>b[1])b=[i,w]}return b}
  // ---- hooks called from the main loop
  sim(dt){if(!this.on)return false;this.t+=dt;this.sky(dt);if(this.G.bike!==this.b){this.stop();return false}
    const f=this.f;if(f){if(f.to)this.fade=Math.min(1,this.fade+dt*3.5);else if(!f.wait||this.ready(f)){if(f.wait&&this.i==0&&this.S[0].tram){this.S[0].sent=1;this.tram(this.S[0],58)}f.wait=0;fadeTo(this.fade,'');this.fade=Math.max(0,this.fade-dt*2.2)}fadeTo(this.fade);if(f.to?this.fade>=1:this.fade<=0){this.f=null;f.run?.()}if(this.auto||this.fade>.5){this.v=0;this.pose(dt,0);this.b.v=0;return true}return false}
    if(!this.auto)return false;this.move(dt);return this.on&&this.auto}
  ready(f){if(this.cold)return false;const b=this.b,r=this.kind=='heli'?260:190,t=performance.now()-f.t0;if(t>15000)return true;for(const q of this.G.W.tiles.values())if(!q.full&&!(q.box[0]>b.x+r||q.box[2]<b.x-r||q.box[1]>b.z+r||q.box[3]<b.z-r))return false;if(this.kind=='heli'&&!b.roofs)this.G.needRoofs();return true}
  // camera: follows on the way already travelled, so it never stands inside a house, and turns towards the thing to see
  cam(dt){if(!this.on){if(!(this.w>0))return}const G=this.G,b=this.b,q=this.q,L=this.L,cam=G.cam,fp=G.mode==1,want=this.auto&&!fp?1:0;this.w=this.f&&this.fade>.9?want:cl(this.w+(want?1:-1)*dt*1.4,0,1);
    const V=THREE.Vector3,p=this.cp??=new V,d=this.cd??=new V,far=G.mode==2?1.9:1;
    if(this.auto||fp&&this.on){const[i,w]=this.look(),lk=this.S[i].look,hel=this.kind=='heli',y=this.by===undefined||this.cy===undefined?b.y:this.by+(b.y-this.by)*ease(dt,7);this.by=y;let yaw,pit;
      if(hel){const a=this.cy??b.a,D=q.d*far,sd=(cam.aspect<1?2.2:5)*far;p.set(b.x-C(a)*D+N(a)*sd,b.y+q.h*far,b.z+N(a)*D+C(a)*sd);yaw=b.a;pit=-.3}
      else{let D=q.d*far*(1-.18*w);const s=this.s-D;let P=L.at(s);if(s<0){const e=this.b0??=(()=>{let r=0;while(r<14&&this.way.free(...L.at(-r-.8),.3))r+=.4;return r})();P=L.at(Math.max(s,-e))}const h=L.dir(Math.max(0,s),1);p.set(P[0]+N(h)*this.lat,0,P[1]+C(h)*this.lat);p.y=y+q.h*(far>1?1.7:1);if(L.y(Math.max(0,s))==null)p.y=Math.max(p.y,G.W.ht(p.x,p.z)+.8);else p.y=Math.min(p.y,y+1.9);const F=L.at(Math.min(this.s+q.ah,L.L+4));yaw=Math.atan2(-(F[1]-p.z),F[0]-p.x);pit=Math.atan2(y+1.25-p.y,Math.hypot(F[0]-p.x,F[1]-p.z))}
      if(w>0&&lk){const ya=Math.atan2(lk[1]+p.z,lk[0]-p.x),D=Math.hypot(lk[0]-p.x,lk[1]+p.z),pa=Math.atan2(this.gr(lk[0],-lk[1])+(lk[2]||2)-p.y,D);yaw+=wrap(ya-yaw)*w;pit+=(pa-pit)*w}
      if(this.cy===undefined){this.cy=yaw;this.ci=pit;this.cr=0}const mx=(hel?.4:.75)*(calm?.5:1),r=cl(wrap(yaw-this.cy)*1.9,-mx,mx);this.cr+=(r-this.cr)*ease(dt,3.5);this.cy=wrap(this.cy+this.cr*dt);this.ci+=cl((pit-this.ci)*1.8,-mx*.6,mx*.6)*dt;
      const a=this.cy+G.look[0],e=cl(this.ci+G.look[1],-1.3,1.2);d.set(C(a)*C(e),N(e),-N(a)*C(e));if(fp&&this.auto&&!G.drag)G.look=[G.look[0]+(wrap(this.cy-b.a)*w-G.look[0])*ease(dt,4),G.look[1]]}
    if(this.w>0){const w=this.w*this.w*(3-2*this.w),m=this.m??=new THREE.Matrix4,Q=this.Q??=new THREE.Quaternion;Q.setFromRotationMatrix(m.lookAt(p,d.clone().add(p),new V(0,1,0)));if(w>=1){cam.up.set(0,1,0);cam.position.copy(p);cam.quaternion.copy(Q)}else{cam.position.lerp(p,w);cam.quaternion.slerp(Q,w)}}}
  get yaw(){return this.w>.5?this.cy+this.G.look[0]:undefined}
  // ---- showing the way
  guide(){const c=document.createElement('canvas');c.width=64;c.height=64;const x=c.getContext('2d');x.fillStyle='#ffffff60';x.fillRect(0,0,64,64);x.fillStyle='#fff';x.beginPath();x.moveTo(0,44);x.lineTo(32,12);x.lineTo(64,44);x.lineTo(64,62);x.lineTo(32,30);x.lineTo(0,62);x.fill();const t=this.tx=new THREE.CanvasTexture(c);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=8;
    const n=90,g=new THREE.BufferGeometry,I=[];for(let i=0;i<n-1;i++)I.push(i*2,i*2+2,i*2+1,i*2+1,i*2+2,i*2+3);g.setIndex(I);g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(n*6),3));g.setAttribute('uv',new THREE.BufferAttribute(new Float32Array(n*4),2));const M=o=>new THREE.MeshBasicMaterial({color:0xffa722,transparent:true,depthWrite:false,side:2,fog:false,toneMapped:false,...o}),r=new THREE.Mesh(g,M({map:t,opacity:.85,polygonOffset:true,polygonOffsetFactor:-6,polygonOffsetUnits:-12}));
    const hel=this.kind=='heli',R=hel?8:.7,H=hel?170:16,a=document.createElement('canvas');a.width=4;a.height=64;const y=a.getContext('2d'),gr=y.createLinearGradient(0,0,0,64);gr.addColorStop(0,'#fff0');gr.addColorStop(1,'#ffff');y.fillStyle=gr;y.fillRect(0,0,4,64);const b=new THREE.Mesh(new THREE.CylinderGeometry(R,R,H,36,1,true).translate(0,H/2,0),M({map:new THREE.CanvasTexture(a),opacity:.5}));this.gd=[r,b];for(const m of this.gd){m.frustumCulled=false;m.visible=false;m.renderOrder=5;this.G.S.add(m)}}
  ribbon(L,s0,s1){const g=this.gd[0].geometry,p=g.attributes.position,u=g.attributes.uv,W=this.G.W,n=90,e=Math.min(s1,s0+80),w=this.kind=='car'?.5:.28;for(let i=0;i<n;i++){const s=s0+(e-s0)*i/(n-1),q=L.at(s),h=L.dir(s,1);for(const k of[0,1]){const o=k?w:-w,x=q[0]+N(h)*o,z=q[1]+C(h)*o;p.setXYZ(i*2+k,x,(L.y(s)??W.gy(x,z))+.07,z);u.setXY(i*2+k,k,s/(w*3.4))}}p.needsUpdate=u.needsUpdate=true}
  // the line to the next stop when the visitor steers; a new way is found when they leave it
  tick(dt){if(!this.on)return;const b=this.b,bar=this.pb??=document.querySelector('#tour .bar i');
    if(this.auto){const q=(this.s/this.L.L*100).toFixed(1);if(q!=this.pq)bar.style.width=(this.pq=q)+'%';for(const m of this.gd)m.visible=false;return}
    if(this.hold>0){this.hold-=dt;if(this.hold<=0){if(this.k>=this.S.length){this.finish();return}this.show(false)}}
    const S=this.S[this.k];for(const m of this.gd)m.visible=!!S;if(!S)return;const hel=this.kind=='heli';let to,m;
    if(hel){to=[S.x,-S.n];m=Math.hypot(to[0]-b.x,to[1]-b.z)}
    else{this.tl=(this.tl||0)-dt;if(!this.L2||this.tl<=0&&this.d2>(this.kind=='car'?12:8)&&this.hold<=this.h0-2){this.tl=2;this.L2=this.from(S);this.s2=0;this.sr=-99}const L=this.L2;if(!L)return;const[s,d]=L.near(b.x,b.z,Math.max(0,this.s2-12),this.s2+30);this.s2=s;this.d2=d;m=L.L-s;to=L.at(Math.min(L.L,s+(this.kind=='car'?22:10)));if(Math.abs(s-this.sr)>1.5){this.sr=s;this.ribbon(L,s+(this.kind=='car'?3:1.2),L.L)}if(!calm)this.tx.offset.y-=dt*.9}
    const B=this.gd[1],e=hel?[S.x,-S.n]:this.L2.at(this.L2.L);B.position.set(e[0],this.gr(e[0],e[1]),e[1]);B.material.opacity=.4*ss(hel?40:5,hel?140:22,m);
    {const g=wrap(Math.atan2(-(to[1]-b.z),to[0]-b.x)-b.a-this.G.look[0])*57.3;this.G.ui.arrow(`${m<20?Math.round(m):Math.round(m/10)*10} m`,'Til '+S.title,Math.round(-g/5)*5)}
    if(m<this.q.near)this.arrive(this.k)}
  from(S){const b=this.b,w=this.way,a=w.snap(b.x,b.z);for(const q of a){const A=w.P[q.e.a],B=w.P[q.e.b];q.g=C(wrap(Math.atan2(-(B[1]-A[1]),B[0]-A[0])-b.a))<-.3?this.kind=='car'?60:12:0}const q=w.leg(a,w.snap(S.x,-S.n));if(!q)return null;const P=w.P,p=[{x:b.x,z:b.z,o:0}];
    const seg=(x0,z0,x1,z1,o)=>{const l=Math.hypot(x1-x0,z1-z0),n=Math.ceil(l);for(let i=1;i<=n;i++)p.push({x:x0+(x1-x0)*i/n,z:z0+(z1-z0)*i/n,o})};q.l.forEach((e,j)=>{const A=P[e.a],B=P[e.b],t0=j?0:q.s.t,t1=j==q.l.length-1?q.t:1,f=t=>[A[0]+(B[0]-A[0])*t,A[1]+(B[1]-A[1])*t],o=this.kind=='car'&&!e.y.o?Math.min(1.9,e.y.w/4):.5,s=f(t0),d=f(t1);if(!j){const l=Math.hypot(s[0]-b.x,s[1]-b.z);if(l>4)seg(b.x,b.z,...s,0)}seg(...s,...d,o)});
    return p.length<3?null:w.line(p,[0,p.length-1],true)}
}
