// Moving cars, buses, trams and trains: they follow the streets and the rails, keep apart, and show brake lamps and indicators
import * as THREE from 'three';
import * as Vh from './vehicles.js';
import {view} from './lod.js';
import {U} from './materials.js';
const R=Math.random,cl=(v,a,b)=>Math.max(a,Math.min(b,v)),wrap=a=>Math.atan2(Math.sin(a),Math.cos(a)),C=Math.cos,N=Math.sin,ease=(dt,k)=>1-Math.exp(-dt*k);
const pw2=p=>p.kind=='car'?1.05:.42;
const SLOW={residential:.75,living_street:.45};
export class Traffic{
  constructor(life,scene,w){this.L=life;this.w=w;this.NC=life.NC;const n=this.NC,cars=life.cars=[],c3=new THREE.Color();this.d=new THREE.Object3D();this.M=[];
    const mk=(name,k)=>{const m=Vh.fleet(name,k);scene.add(m);this.M.push(m);return m},base=(name,o)=>{const K=Vh.KIND[name],S=K.S;return{on:0,v:0,a:0,x:0,z:0,hl:S.h0,hw:K.W+.06,ra:K.wx.at(-1),wb:K.wx[0]-K.wx.at(-1),r:K.r,roll:0,st:0,acc:0,pi:0,ro:0,...o}};
    const MIX=['hatch','small','estate','suv','hatch','van','saloon','estate','small','suv','hatch','box'],cnt={};for(let i=0;i<n;i++)(cnt[MIX[i%12]]??=[]).push(i);
    for(const t in cnt){const m=mk(t,cnt[t].length);cnt[t].forEach((i,j)=>{cars[i]=base(t,{k:t=='box'||t=='van'?2:0,t,m,i,j});m.setColorAt(j,c3.setHex(t=='box'||t=='van'?[0xe6e8e8,0xe6e8e8,0x53585c,0x24405f][R()*4|0]:Vh.PAINT[R()*Vh.PAINT.length|0]))})}
    // four buses: two of 12 m, two of 18 m with a joint
    const b=mk('bus',2),a=mk('busA',2),t=mk('busB',2);this.bel=new THREE.InstancedMesh(Vh.bellows(2.98,1.2,.45),Vh.init(),2);this.bel.castShadow=this.bel.receiveShadow=true;this.bel.frustumCulled=false;scene.add(this.bel);this.bel.setColorAt(0,c3.setHex(0xffffff));this.bel.setColorAt(1,c3);
    for(let i=0;i<4;i++)cars.push(base(i%2?'busA':'bus',{k:3,t:i%2?'busA':'bus',m:i%2?a:b,i:n+i,j:i>>1,tail:i%2?{m:t,hl:3.3,x:0,z:0,a:0}:null}));
    this.parked=new Map();for(const p of w.w.props.car||[]){const k=Math.floor(p[0]/12)*4096+Math.floor(p[2]/12);(this.parked.get(k)||this.parked.set(k,[]).get(k)).push(p)}
    this.rails(scene,w)}
  // a vehicle as a row of circles
  *dots(c){const r=c.hw,n=Math.max(2,Math.ceil(c.hl/r)),f=C(c.a),s=N(c.a);for(let i=0;i<n;i++){const o=(c.hl-r)*(i/(n-1)*2-1);yield[c.x+f*o,c.z-s*o,r]}const t=c.tail;if(t){const f=C(t.a),s=N(t.a);for(const o of[-2,0,2])yield[t.x+f*o,t.z-s*o,r]}}
  // the same row of circles, kept until the vehicle moves
  dl(c){const t=c.tail;if(c.Dx!==c.x||c.Dz!==c.z||c.Da!==c.a||t&&c.Dt!==t.a){c.Dx=c.x;c.Dz=c.z;c.Da=c.a;c.Dt=t?t.a:0;c.D=[...this.dots(c)];const f=C(c.a),s=N(c.a),E=c.E=[...c.D],q=(u,v)=>E.push([c.x+f*u+s*v,c.z-s*u+f*v,.3]),u=c.hl-.3,v=c.hw-.3;q(u,v);q(u,-v);if(!t){q(-u,v);q(-u,-v)}{const m=Math.ceil(2*u/.75);for(let i=1;i<m;i++){q(-u+2*u*i/m,v);q(-u+2*u*i/m,-v)}if(t){const f=C(t.a),s=N(t.a);for(let u=-3;u<=3.1;u+=.75)for(const h of[v,-v])E.push([t.x+f*u+s*h,t.z-s*u+f*h,.3])}}}return c.D}
  body(c){this.dl(c);return c.E} // with the corners
  gap(c,q){if(Math.abs(c.y-q.y)>2.6)return 9; // on a bridge and under it
    const far=c.hl+q.hl+(c.tail||q.tail?9:0)+4;if(Math.abs(c.x-q.x)>far||Math.abs(c.z-q.z)>far)return 9;let m=9;const A=this.dl(c),B=this.dl(q);for(let i=0;i<A.length;i++)for(let j=0;j<B.length;j++){const a=A[i],b=B[j],x=a[0]-b[0],z=a[1]-b[1],d=Math.sqrt(x*x+z*z)-a[2]-b[2];if(d<m)m=d}return m}
  seen(c){const y=c.y>-50?c.y:this.w.ht(c.x,c.z),up=view.y-y>7;return Math.hypot(c.x-view.x,c.z-view.z)<(up?270:170)&&view.has(c.x,up?y+1:view.y-1,c.z,c.hl+3)}
  // in the picture and not behind a house
  vis(c){const p={x:c.x,z:c.z,y:c.y,hl:c.hl||1};if(!this.seen(p))return false;const w=this.w,dx=c.x-view.x,dz=c.z-view.z,D=Math.hypot(dx,dz);if(view.y-(c.y||0)>7||D<8)return true;let n=0;for(let s=2;s<D-2;s+=1){n=w.c(view.x+dx*s/D,view.z+dz*s/D)==9?n+1:0;if(n>2)return false}return true}
  off(e){return e.y.o?0:Math.min(2.1,e.y.w/4)}
  // how far to the left to move to keep clear of cars parked at the kerb
  parked_(px,pz,ux,uz,f,hw,mg){let k=0;const gi=Math.floor((px-uz*f)/12),gj=Math.floor((pz+ux*f)/12);for(let i=-1;i<2;i++)for(let j=-1;j<2;j++)for(const p of this.parked.get((gi+i)*4096+gj+j)||[]){const dx=p[0]-px,dz=p[2]-pz,u=dx*ux+dz*uz,l=-dx*uz+dz*ux;if(Math.abs(u)>4.2)continue;const al=Math.abs(C(p[3])*ux-N(p[3])*uz),need=hw+mg+(al>.7?.95:2.2);if((l>f-.2||l>0)&&l-f<need)k=Math.max(k,need-(l-f))}return k}
  lane(c,e,s,o){const L=this.L,A=L.P[e.a],B=L.P[e.b],ux=(B[0]-A[0])/e.L,uz=(B[1]-A[1])/e.L;let f=this.off(e);const px=A[0]+ux*s,pz=A[1]+uz*s;let k=0;
    // keep clear of cars parked at the kerb
    k=this.parked_(px,pz,ux,uz,f,c.hw,.35);
    c.squeeze=k;f-=Math.min(k,3.6);if(c.pass>0&&!e.y.o)f-=Math.min(c.pass,Math.max(0,f-c.hw*.55));if(c.dodge>.05)f-=c.dodge;if(!k&&f>.5){const W=this.w,sd=f+c.hw;if(W.solid(px-uz*sd,pz+ux*sd,c.y)){const f0=f;for(f-=.2;f>.1;f-=.2){const a=f+c.hw;if(!W.solid(px-uz*a,pz+ux*a,c.y))break}if(f<=.1)f=W.solid(px-uz*f0,pz+ux*f0,c.y)?0:f0*.45}}o.tx=px-uz*f;o.tz=pz+ux*f}
  spawn(c,p){const L=this.L,big=c.k==3,bl=big&&L.ru&&L.ru.bl&&R()<.9?L.ru.bl:null,F=big?e=>(!bl||bl.has(e.y.n))&&e.d&&(/tertiary|secondary/.test(e.y.h)||e.y.w>=6)&&e.L>12:e=>e.d&&e.L>7,q=L.pick(F,p.boot?25:95,300);if(!q)return;const[e,s]=q;if(!L.ok(e))return;const A=L.P[e.a],B=L.P[e.b];c.y=e.y.u?-99:undefined;this.lane(c,e,s,c);if(c.squeeze>1.2||e.st&&s>e.st.s-c.hl-9)return;c.x=c.tx;c.z=c.tz;c.a=Math.atan2(-(B[1]-A[1]),B[0]-A[0]);if(c.tail)this.trail(c,true);
    if(this.w.solid(c.x,c.z,c.y)||!p.boot&&this.seen(c)||Math.hypot(c.x-p.x,c.z-p.z)<c.hl+8)return;for(const o of L.cars)if(o!==c&&o.on&&this.gap(c,o)<5)return;if(!p.boot)for(const A of[L.ped,L.cyc])for(const o of A)if(o.on&&Math.abs(o.x-c.x)<c.hl+2&&Math.abs(o.z-c.z)<c.hl+2)return; // nor on top of somebody

    c.q=[e];c.e=e;c.s=s;c.on=1;c.v=5;c.vm=7.2+R()*4.3;c.st=c.acc=c.pi=c.ro=c.wait=0;c.sig=0;c.w0=R()*9;c.jn=null;c.bx=-1;c.bd=-1;c.dw=c.xw=c.pass=0;c.why=''}
  path(c,len){const L=this.L,f=c.k==3?e=>e.d&&e.y.h!='living_street':e=>e.d;let s=-c.s;for(const e of c.q)s+=e.L;while(s<len){const l=c.q.at(-1),on=q=>f(q)&&(L.adj.get(q.b)||[]).some(r=>r.b!=q.a&&f(r)&&L.ok(r)),bl=c.k==3&&L.ru&&L.ru.bl,n=bl&&L.next(l,q=>bl.has(q.y.n)&&on(q))||L.next(l,on)||L.next(l,f)||(c.k==3?null:(L.adj.get(l.b)||[]).find(q=>q.b==l.a&&L.ok(q)));if(!n)break;c.q.push(n);s+=n.L}return s}
  // does q go before c where their ways cross
  first(q,c){const b=(q.bx>=0)-(c.bx>=0);if(b)return b>0;if(q.v<.3&&q.wait>1.5)return false;if(c.wait>6+c.i%5&&!(q.v>1))return false;if(q.bx>=0&&q.bx==c.bx&&q.bt!=c.bt)return q.bt<c.bt;return q.i<c.i}
  trail(c,set){const t=c.tail,h=c.hl+.35,hx=c.x-C(c.a)*h,hz=c.z+N(c.a)*h,l=3.65,ax=-.3+0;if(set){t.a=c.a}else{ // the rear axle of the second part rolls towards the joint
      const d=l-ax;t.a=Math.atan2(-(hz-t.rz),hx-t.rx)}
    t.a=c.a+cl(wrap(t.a-c.a),-.95,.95);t.x=hx-C(t.a)*l;t.z=hz+N(t.a)*l;t.rx=t.x+C(t.a)*ax;t.rz=t.z-N(t.a)*ax;t.hx=hx;t.hz=hz}
  car(c,dt,p){const L=this.L,P=L.P,fx=C(c.a),fz=-N(c.a);let rx=c.x+fx*c.ra,rz=c.z+fz*c.ra;
    // where the rear axle is along the street
    for(;;){const e=c.q[0],A=P[e.a],B=P[e.b];c.s=((rx-A[0])*(B[0]-A[0])+(rz-A[1])*(B[1]-A[1]))/e.L;if(c.s>e.L&&c.q.length>1){c.q.shift();if(c.jn){c.ji=c.jn.hi;c.jo=c.jn.ho;c.jt=c.jn.tn}continue}break}
    c.e=c.q[0];const left=this.path(c,60);let tv=c.vm*(SLOW[c.e.y.h]||1);if(left<45)tv=Math.min(tv,Math.sqrt(2*1.6*Math.max(0,left-c.hl-3)));
    // bends ahead: slow down in time, and signal at real turns
    {let d=c.q[0].L-c.s-c.wb*.5,sum=0,sd=0,turn=0;for(let i=0;i<c.q.length-1&&d<45;i++){const a=c.q[i],b=c.q[i+1],h=e=>Math.atan2(-(P[e.b][1]-P[e.a][1]),P[e.b][0]-P[e.a][0]),t=wrap(h(b)-h(a));if(d-sd>9)sum=0;if(Math.abs(sum)<.02)sd=d;sum+=t;const q=Math.abs(sum);if(q>.14){const Rr=4.4/Math.tan(Math.min(1.5,q*.5)),vn=Math.max(2.3,Math.sqrt(1.8*Rr));tv=Math.min(tv,Math.sqrt(vn*vn+2*1.5*Math.max(0,sd-5)))}if(q>.6&&sd<26&&!turn)turn=Math.sign(sum);d+=b.L}
      if(turn)c.sig=turn;else if(Math.abs(c.st)<.1)c.sig=0;tv=Math.min(tv,Math.sqrt(2.5*c.wb/Math.max(.02,Math.abs(Math.tan(c.st)),Math.abs(Math.tan(c.sd||0)))))}
    if(c.squeeze>.8)tv=Math.min(tv,5);
    const ru=L.ru;if(ru)tv=Math.min(tv,ru.ahead(c,c.hl-c.ra,c.hl*2+(c.tail?8:0),c.k==3?1.5:2,0,dt));
    // what is in the way, measured along the bend the car is driving
    const kap=Math.tan(c.st)/(2*c.wb),lx=-N(c.a),lz=-C(c.a);let hard=99;const held=c.que?0:c.stuck||0,gh=held>6||c.gh>0,tight=c.wait>3+c.i%5||gh,keep=gh?.05:tight?.35:1.3;if(c.gh>0)c.gh-=dt;else if(held>9&&!(c.law))c.gh=3;const chk=(x,z,r,side)=>{const dx=x-c.x,dz=z-c.z;if(Math.abs(dx)>34||Math.abs(dz)>34)return;const f=dx*fx+dz*fz;if(f<c.hl*.4)return;const g=Math.max(0,f-c.ra),l=Math.abs(dx*lx+dz*lz-g*g*kap);if(l>side)return;const u=f-c.hl-r;hard=Math.min(hard,u);tv=Math.min(tv,u<keep?0:Math.sqrt(2*2.2*(u-keep)))};
    let pass=0,lead=null;const nb=this.nb??=[];nb.length=0;for(const q of L.cars)if(q!==c&&q.on){const ax=q.x-c.x,az=q.z-c.z;if(Math.abs(ax)>45||Math.abs(az)>45||ax*fx+az*fz<-q.hl-c.hl-4)continue;nb.push(q);if(Math.abs(q.y-c.y)>2.6)continue;if(Math.abs(kap)>.012||Math.abs(ax*lx+az*lz)<10+q.hl){const D=this.dl(q),h0=hard;for(let i=0;i<D.length;i++)chk(D[i][0],D[i][1],D[i][2],c.hw+D[i][2]+(gh?-.5:tight?-.25:.12));if(hard<h0)lead=q}
      // crossing traffic: who is inside the junction goes first, otherwise the one with the higher number waits
      const da=Math.abs(wrap(q.a-c.a));if(da>.5&&da<2.75&&Math.hypot(ax,az)<17+c.hl&&!(held>12)&&this.first(q,c)){const v=Math.max(c.v,3);for(let t=.3;t<2.4;t+=.35){const x=c.x+fx*v*t-q.x-C(q.a)*q.v*t,z=c.z+fz*v*t-q.z+N(q.a)*q.v*t;if(Math.hypot(x,z)<c.hl*.5+q.hl*.5+1.3){tv=0;c.why='crossing car';break}}}}
    {const dx=p.x-c.x,dz=p.z-c.z,f=dx*fx+dz*fz,l=dx*lx+dz*lz,pw=p.kind=='car'?1.15:.5;if(!p.up&&c.wait>2&&Math.abs(p.v||0)<1&&f>0&&f<c.hl+9&&Math.abs(l)<c.hw+pw+.9)c.dt_=7;else if(f<-c.hl-1&&c.dt_>1)c.dt_=1;c.dt_=Math.max(0,(c.dt_||0)-(c.v>.5?dt:0));if(c.dt_>0&&c.wait>2)c.dw_=Math.max(c.dw_||0,Math.min(3.2,c.hw+pw+.55+l));if(!(c.dt_>0))c.dw_=0;c.dodge=(c.dodge||0)+cl((c.dw_||0)-(c.dodge||0),-.9*dt,1.5*dt)}
    if(!p.up)chk(p.x,p.z,p.kind=='car'?2.3:c.dt_>0?.55:.9,c.hw+(c.dt_>0?pw2(p):p.kind=='car'?1.1:.75));const nearby=Math.hypot(c.x-p.x,c.z-p.z)<225;if(nearby)for(const q of L.ped)if(q.on&&Math.abs(q.x-c.x)<22&&Math.abs(q.z-c.z)<22&&!(q.st||Math.abs(q.y-c.y)>2.4)){chk(q.x,q.z,.5,c.hw+.3);if(q.vx||q.vz)chk(q.x+q.vx*.9,q.z+q.vz*.9,.5,c.hw+.1)}
    if(nearby)for(const q of L.cyc)if(q.on&&Math.abs(q.x-c.x)<30&&Math.abs(q.z-c.z)<30&&Math.abs(q.y-c.y)<2.4){const dx=q.x-c.x,dz=q.z-c.z,f=dx*fx+dz*fz,l=dx*lx+dz*lz,al=wrap(q.a-c.a);if(Math.abs(al)<.5&&f>-c.hl-2&&f<22&&l<.3&&l>-4)pass=Math.max(pass,c.hw+.95+l); // room for the one on the bicycle
      for(const o of[-.55,.55])chk(q.x+C(q.a)*o,q.z-N(q.a)*o,.55,c.hw+.5);if(Math.abs(al)>.5&&q.v>.6)for(const t of[.6,1.2])chk(q.x+C(q.a)*q.v*t,q.z-N(q.a)*q.v*t,.6,c.hw+.35)}
    c.pass+=cl(cl(pass,0,1.3)-c.pass,-.5*dt,.9*dt);
    for(const T of L.tr)if(Math.abs((T.u[2].x??1e6)-c.x)<80)for(const u of T.u)if(u.x!==undefined&&Math.abs(u.x-c.x)<40&&Math.abs(u.z-c.z)<40)for(const o of[-3,-1,1,3])if(Math.abs(o)<u.hl)chk(u.x+C(u.a)*o,u.z-N(u.a)*o,1.4,c.hw+1.5);
    const at=cl((tv-c.v)*1.7,hard<2.5||tv==0&&c.v>4?-7.5:-3.4,1.7*(c.k==3?.7:1));c.acc+=(at-c.acc)*ease(dt,at<-4?14:5);let v=c.v+c.acc*dt;if(v<0||tv==0&&v<.12)v=0;if(v==0)c.acc=Math.max(0,c.acc);c.wait=v<.25?(c.wait||0)+dt:0;{const law=c.why=='red'||c.why=='yellow'||c.why=='bus stop'||c.why=='tram'||hard<5&&lead&&lead.law&&lead.v<1;c.law=law&&v<1.5;c.que=lead&&hard<4&&lead.v<.5&&Math.abs(wrap(lead.a-c.a))<.6?1:0;c.stuck=law?0:c.wait?(c.stuck||0)+dt:0}if(c.stuck>(left<12?1:5)&&!this.vis(c)||c.stuck>40&&Math.hypot(c.x-view.x,c.z-view.z)>80||c.stuck>75){c.on=0;return}
    // steer towards a point ahead in the lane; the rear axle rolls, the front wheels turn
    let g=c.s+3.4+c.wb*.35+v*.38,i=0;while(i<c.q.length-1&&g>c.q[i].L){g-=c.q[i].L;i++}this.lane(c,c.q[i],Math.min(g,c.q[i].L+2),c);const dx=c.tx-rx,dz=c.tz-rz,D=Math.hypot(dx,dz)||1,al=wrap(Math.atan2(-dz,dx)-c.a),st=cl(Math.atan(2*c.wb*N(al)/D),-.66,.66);c.sd=st;if(v>.05){const m=Math.atan(4*c.wb/Math.max(1,v*v));c.st+=cl(cl(st,-m,m)-c.st,-1.5*dt,1.5*dt)}
    const ox=c.x,oz=c.z,oa=c.a,yr=v*Math.tan(c.st)/c.wb;c.a=wrap(c.a+yr*dt);rx+=C(c.a)*v*dt;rz-=N(c.a)*v*dt;c.x=rx-C(c.a)*c.ra;c.z=rz+N(c.a)*c.ra;let t0;if(c.tail){t0={...c.tail};this.trail(c)}
    // never into another vehicle or the visitor
    let bad=false;if(v>0){const P0={x:p.x,z:p.z,y:p.y,a:p.a||0,hl:p.kind=='car'?2.33:.95,hw:p.kind=='car'?.95:.4};if(!p.up)nb.push(P0);for(const q of nb){const g1=this.gap(c,q);if(g1<(gh?-.42:.12)){const n={...c,x:ox,z:oz,a:oa,tail:t0||null};if(g1<this.gap(n,q)){bad=true;break}}}}
    if(v>0&&!bad&&ru&&nearby){const G=ru.g;out:for(const[x,z,r]of this.body(c))for(const n of G.near(x,z,1.8)){const k=G.k[n];if(k==2||k==3)continue;const o=G.o[n],y=o.y;if(y!==undefined&&Math.abs(y-c.y)>2.4)continue;const X=(k==0||k==1)?G.x[n]:G.x[n],d=Math.hypot(X-x,G.z[n]-z),m=r+G.r[n]+.06;if(d<m&&d<Math.hypot(X-x+(c.x-ox),G.z[n]-z+(c.z-oz))-1e-4){bad=true;break out}}}
    if(bad){c.x=ox;c.z=oz;c.a=oa;if(t0)Object.assign(c.tail,t0);v=0;c.acc=0;c.wait+=dt}
    c.v=v;c.roll+=v*dt/c.r;c.pi+=(c.acc*.0065-c.pi)*ease(dt,6);c.ro+=(-v*yr*.0075-c.ro)*ease(dt,5);if(Math.hypot(c.x-p.x,c.z-p.z)>390)c.on=0}
  pose(m,j,x,z,a,h1,h2,up=.01,y){const d=this.d,f=C(a),s=N(a),y1=this.ht(x+f*h1,z-s*h1,y),y2=this.ht(x+f*h2,z-s*h2,y),t=(y1-y2)/(h1-h2);d.position.set(x,y1-t*h1+up,z);d.rotation.order='YZX';d.rotation.set(0,a,Math.atan(t));d.scale.setScalar(1);d.updateMatrix();m.setMatrixAt(j,d.matrix);return y1-t*h1}
  ht(x,z,y){const w=this.w;return w.edge&&!w.in(x,z)?w.edge.ht(x,z):w.ht(x,z,y)}
  hide(m,j){this.d.scale.setScalar(0);this.d.updateMatrix();m.setMatrixAt(j,this.d.matrix)}
  state(m,j,roll,st,bits,pi=0,ro=0){m.geometry.attributes.iv.setXYZW(j,roll%6.28318,st,bits,0);m.geometry.attributes.ib.setXY(j,pi,ro)}
  update(dt,p){const L=this.L,beam=L.beam;this.fr=(this.fr||0)+1;
    for(const c of L.cars){if(!c.on){if(R()<.15)this.spawn(c,p)}else if(dt>1e-3){if(Math.hypot(c.x-p.x,c.z-p.z)>120&&(this.fr+c.i&1)&&dt<.06)c.late=(c.late||0)+dt;else{this.car(c,dt+(c.late||0),p);c.late=0}} // far away every second picture is enough

      if(c.on){c.y=this.pose(c.m,c.j,c.x,c.z,c.a,c.ra+c.wb,c.ra,undefined,c.y);const b=1+(c.acc<-.45||c.v<.2?2:0)+(c.sig>0?4:c.sig<0?8:0);this.state(c.m,c.j,c.roll,c.st,b,c.pi,c.ro);const d=this.d;d.position.x+=C(c.a)*(c.hl-2);d.position.z-=N(c.a)*(c.hl-2);d.updateMatrix();beam.setMatrixAt(c.i,d.matrix);
        const t=c.tail;if(t){if(t.rx===undefined)this.trail(c,true);this.pose(t.m,c.j,t.x,t.z,t.a,2,-2,undefined,c.y);this.state(t.m,c.j,c.roll,0,b,0,c.ro*.8);this.pose(this.bel,c.j,t.hx,t.hz,c.a+wrap(t.a-c.a)/2,.5,-.5,undefined,c.y)}}
      else{this.hide(c.m,c.j);beam.setMatrixAt(c.i,this.d.matrix);if(c.tail){this.hide(c.tail.m,c.j);this.hide(this.bel,c.j)}}}
    beam.instanceMatrix.needsUpdate=true;this.bel.instanceMatrix.needsUpdate=true;this.trains(dt,p);for(const m of this.M){m.instanceMatrix.needsUpdate=true;for(const k of['iv','ib'])m.geometry.attributes[k].needsUpdate=true}}
  // ---- trams (five sections, about 33 m) and trains: every joint stays on the rail, so the sections bend with the curve
  rails(scene,w){const L=this.L,T=L.chain('tram').slice(0,2),Q=L.chain('rail').slice(0,2),tr=L.tr=[],mk=(n,k)=>{const m=Vh.fleet(n,Math.max(1,k));scene.add(m);this.M.push(m);return m},nT=T.length*2,M={tramC:mk('tramC',nT*2),tramM:mk('tramM',nT*2),tramB:mk('tramB',nT),railC:mk('railC',Q.length*2),railM:mk('railM',Q.length*2)},n={};
    this.jt=new THREE.InstancedMesh(Vh.bellows(3.3,1.24,.4).scale(.5,1,1),Vh.init(),Math.max(1,nT*4));this.jt.castShadow=this.jt.receiveShadow=true;this.jt.frustumCulled=false;scene.add(this.jt);for(let i=0;i<this.jt.count;i++)this.jt.setColorAt(i,new THREE.Color(1,1,1));let jn=0;
    const train=(c,s,v,kind,list,g)=>{let o=0;const u=list.map((k,i)=>{const hl=k=='tramC'?3.75:k=='railC'?8.8:k=='railM'?8.7:2.9,q={m:M[k],i:n[k]=(n[k]??-1)+1,o0:o,o1:o-hl*2,hl,fl:i==list.length-1,a:0,cab:i==0||i==list.length-1};o-=hl*2+g;return q});tr.push({c,s,v,u,w:0,kind,len:-o,roll:0,j0:kind=='tram'?(jn+=4)-4:-1,g})};
    T.forEach((c,i)=>{for(let k=0;k<2;k++)train(c,c.l*(k*.5+.1*i)+40,9,'tram',['tramC','tramM','tramB','tramM','tramC'],.34)});Q.forEach((c,i)=>train(c,c.l*.3*i+90,20,'rail',['railC','railM','railM','railC'],.5));
    for(const t of tr){if(t.c.a)continue;const a=[0];t.c.p.forEach((q,i,p)=>i&&a.push(a[i-1]+Math.hypot(q[0]-p[i-1][0],q[1]-p[i-1][1])));t.c.a=a}}
  trains(dt,p){const L=this.L,A={},B={},w=this.w;let jm=false;for(const T of L.tr){const tram=T.kind=='tram',at=(s,o)=>L.onchain(T.c,s,o);let tv=tram?10.5:22;
      if(tram){const h=at(T.s,A),hx=h.x,hz=h.z,g=at(T.s+12,B),dx=g.x-hx,dz=g.z-hz,l=Math.hypot(dx,dz)||1,ahead=(q,r,sd)=>{const X=q.x-hx,Z=q.z-hz;if(Math.abs(X)>32||Math.abs(Z)>32)return;const f=(X*dx+Z*dz)/l,s=Math.abs(-X*dz+Z*dx)/l;if(f>-1&&f<32&&s<sd)tv=Math.min(tv,Math.sqrt(2*1.6*Math.max(0,f-r-2)))};ahead(p,1,2.1);for(const q of L.cars)if(q.on)ahead(q,q.hl,2.2);for(const q of L.ped)if(q.on)ahead(q,.3,1.65);for(const q of L.cyc)if(q.on)ahead(q,.9,1.75);if(T.stop<1e8)tv=Math.min(tv,T.stop<.4?0:Math.sqrt(2*1.3*T.stop));
        // curves
        let a0=null;for(const d of[-14,-7,0,7,14,21]){const x=at(T.s+d,A),X=x.x,Z=x.z,y=at(T.s+d+5,B),a=Math.atan2(-(y.z-Z),y.x-X);if(a0!==null){const k=Math.abs(wrap(a-a0))/7;if(k<.2)tv=Math.min(tv,Math.max(3.5,Math.sqrt(1.1/Math.max(.002,k)+2*.9*Math.max(0,d-2))))}a0=a}
        T.w-=dt;if(T.w>0)tv=0;else if(T.w<-38)T.w=8}
      const acc=cl((tv-T.v)*1.2,-2.4,1.1);T.acc=(T.acc||0)+(acc-(T.acc||0))*ease(dt,3);T.v=Math.max(0,T.v+T.acc*dt);if(tv==0&&T.v<.1)T.v=0;T.s+=T.v*dt;T.roll+=T.v*dt/(tram?.3:.42);
      const base=tram?.02:.28,J=[];T.u.forEach((u,i)=>{const last=i==T.u.length-1;let f=at(T.s+u.o0-(i==0?1.6:-T.g/2*(i?1:0)),A),fx=f.x,fz=f.z,r=at(T.s+u.o1+(last?1.6:-T.g/2),B),bx=r.x,bz=r.z;const D=Math.hypot(fx-bx,fz-bz),bad=D>u.hl*2+2||D<1,a=Math.atan2(-(fz-bz),fx-bx);
          // the cab sections hang on their joint
          const c=C(a),s=N(a);if(i==0){const k=u.hl+T.g/2;u.x=bx+c*k;u.z=bz-s*k}else if(last){const k=u.hl+T.g/2;u.x=fx-c*k;u.z=fz+s*k}else{u.x=(fx+bx)/2;u.z=(fz+bz)/2}u.a=a;u.bad=bad;if(!last)J.push([bx,bz,a,bad]);if(i)J[i-1].push(a);
          if(bad)this.hide(u.m,u.i);else u.y=this.pose(u.m,u.i,u.x,u.z,a+(u.fl?Math.PI:0),u.hl*.8,-u.hl*.8,base,u.y);
          this.state(u.m,u.i,u.fl?-T.roll:T.roll,0,1+(u.fl&&u.cab?32:0)+(T.acc<-.4&&u.fl?2:0),0,0)});
      if(tram){jm=true;J.forEach((j,i)=>j[3]?this.hide(this.jt,T.j0+i):this.pose(this.jt,T.j0+i,j[0],j[1],j[2]+wrap(j[4]-j[2])/2,1,-1,base))}}
    if(jm)this.jt.instanceMatrix.needsUpdate=true}
  // the visitor's own car against the others and the trams: the way out, or null
  bump(p){const L=this.L,P=[-1.45,-.5,.5,1.45].map(o=>[p.x+C(p.a)*o,p.z-N(p.a)*o]);let m=-.02,b=null;const t=(x,z,r)=>{for(const q of P){const dx=q[0]-x,dz=q[1]-z,D=Math.hypot(dx,dz),g=D-r-.9;if(g<m){m=g;b=[dx/(D||1),dz/(D||1)]}}};for(const c of L.cars)if(c.on&&Math.abs(c.x-p.x)<16&&Math.abs(c.z-p.z)<16&&Math.abs(c.y-p.y)<2.6)for(const q of this.dl(c))t(q[0],q[1],q[2]);for(const T of L.tr)for(const u of T.u)if(!u.bad&&u.x!==undefined&&Math.abs(u.x-p.x)<14&&Math.abs(u.z-p.z)<14)for(let o=-u.hl+1;o<=u.hl;o+=1.5)t(u.x+C(u.a)*o,u.z-N(u.a)*o,1.33);return b}
  // does the visitor touch a vehicle: the way out, or null
  hit(p){const L=this.L,box=(x,z,a,hl,hw)=>{const dx=p.x-x,dz=p.z-z;if(Math.abs(dx)>14||Math.abs(dz)>14)return null;const f=dx*C(a)-dz*N(a),s=dx*N(a)+dz*C(a);return Math.abs(f)<hl+.35&&Math.abs(s)<hw+.35?[N(a)*Math.sign(s||1),C(a)*Math.sign(s||1)]:null};
    for(const c of L.cars)if(c.on){const h=box(c.x,c.z,c.a,c.hl,c.hw)||c.tail&&box(c.tail.x,c.tail.z,c.tail.a,3.5,c.hw);if(h)return h}for(const T of L.tr)for(const u of T.u)if(!u.bad&&u.x!==undefined){const h=box(u.x,u.z,u.a,u.hl,1.33);if(h)return h}return null}
}
