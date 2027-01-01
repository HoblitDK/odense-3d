// Moving cars, buses, trams and trains: they follow the streets and the rails, keep apart, and show brake lamps and indicators
import * as THREE from 'three';
import * as Vh from './vehicles.js';
import {view} from './lod.js';
import {U} from './materials.js';
const R=Math.random,cl=(v,a,b)=>Math.max(a,Math.min(b,v)),wrap=a=>Math.atan2(Math.sin(a),Math.cos(a)),C=Math.cos,N=Math.sin,ease=(dt,k)=>1-Math.exp(-dt*k);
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
  gap(c,q){if(Math.abs(c.y-q.y)>2.6)return 9; // on a bridge and under it
    const far=c.hl+q.hl+(c.tail||q.tail?9:0)+4;if(Math.abs(c.x-q.x)>far||Math.abs(c.z-q.z)>far)return 9;let m=9;const B=[...this.dots(q)];for(const[x,z,r]of this.dots(c))for(const b of B)m=Math.min(m,Math.hypot(x-b[0],z-b[1])-r-b[2]);return m}
  seen(c){return Math.hypot(c.x-view.x,c.z-view.z)<170&&view.has(c.x,view.y-1,c.z,c.hl+3)}
  off(e){return e.y.o?0:Math.min(2.1,e.y.w/4)}
  lane(c,e,s,o){const L=this.L,A=L.P[e.a],B=L.P[e.b],ux=(B[0]-A[0])/e.L,uz=(B[1]-A[1])/e.L;let f=this.off(e);const px=A[0]+ux*s,pz=A[1]+uz*s;let k=0;
    // keep clear of cars parked at the kerb
    const gi=Math.floor((px-uz*f)/12),gj=Math.floor((pz+ux*f)/12);for(let i=-1;i<2;i++)for(let j=-1;j<2;j++)for(const p of this.parked.get((gi+i)*4096+gj+j)||[]){const dx=p[0]-px,dz=p[2]-pz,u=dx*ux+dz*uz,l=-dx*uz+dz*ux;if(Math.abs(u)>4.2)continue;const al=Math.abs(C(p[3])*ux-N(p[3])*uz),need=c.hw+.35+(al>.7?.95:2.2);if(l>f-.2||l>0){if(l-f<need)k=Math.max(k,need-(l-f))}}
    c.squeeze=k;f-=Math.min(k,3.6);if(!k&&f>.5){const W=this.w,sd=f+c.hw;if(W.solid(px-uz*sd,pz+ux*sd,c.y))f*=W.solid(px-uz*f,pz+ux*f,c.y)?0:.45}o.tx=px-uz*f;o.tz=pz+ux*f}
  spawn(c,p){const L=this.L,big=c.k==3,F=big?e=>e.d&&(/tertiary|secondary/.test(e.y.h)||e.y.w>=6)&&e.L>12:e=>e.d&&e.L>7,q=L.pick(F,p.boot?25:95,300);if(!q)return;const[e,s]=q;if(!L.ok(e))return;const A=L.P[e.a],B=L.P[e.b];c.y=e.y.u?-99:undefined;this.lane(c,e,s,c);if(c.squeeze>1.2)return;c.x=c.tx;c.z=c.tz;c.a=Math.atan2(-(B[1]-A[1]),B[0]-A[0]);if(c.tail)this.trail(c,true);
    if(this.w.solid(c.x,c.z,c.y)||!p.boot&&this.seen(c)||Math.hypot(c.x-p.x,c.z-p.z)<c.hl+8)return;for(const o of L.cars)if(o!==c&&o.on&&this.gap(c,o)<5)return;
    c.q=[e];c.e=e;c.s=s;c.on=1;c.v=5;c.vm=7.2+R()*4.3;c.st=c.acc=c.pi=c.ro=c.wait=0;c.sig=0;c.w0=R()*9}
  path(c,len){const L=this.L,f=c.k==3?e=>e.d&&e.y.h!='living_street':e=>e.d;let s=-c.s;for(const e of c.q)s+=e.L;while(s<len){const l=c.q.at(-1),on=q=>f(q)&&(L.adj.get(q.b)||[]).some(r=>r.b!=q.a&&f(r)&&L.ok(r)),n=L.next(l,on)||L.next(l,f)||(c.k==3?null:(L.adj.get(l.b)||[]).find(q=>q.b==l.a&&L.ok(q)));if(!n)break;c.q.push(n);s+=n.L}return s}
  trail(c,set){const t=c.tail,h=c.hl+.35,hx=c.x-C(c.a)*h,hz=c.z+N(c.a)*h,l=3.65,ax=-.3+0;if(set){t.a=c.a}else{ // the rear axle of the second part rolls towards the joint
      const d=l-ax;t.a=Math.atan2(-(hz-t.rz),hx-t.rx)}
    t.a=c.a+cl(wrap(t.a-c.a),-.95,.95);t.x=hx-C(t.a)*l;t.z=hz+N(t.a)*l;t.rx=t.x+C(t.a)*ax;t.rz=t.z-N(t.a)*ax;t.hx=hx;t.hz=hz}
  car(c,dt,p){const L=this.L,P=L.P,fx=C(c.a),fz=-N(c.a);let rx=c.x+fx*c.ra,rz=c.z+fz*c.ra;
    // where the rear axle is along the street
    for(;;){const e=c.q[0],A=P[e.a],B=P[e.b];c.s=((rx-A[0])*(B[0]-A[0])+(rz-A[1])*(B[1]-A[1]))/e.L;if(c.s>e.L&&c.q.length>1){c.q.shift();continue}break}
    c.e=c.q[0];const left=this.path(c,60);let tv=c.vm*(SLOW[c.e.y.h]||1);if(left<45)tv=Math.min(tv,Math.sqrt(2*1.6*Math.max(0,left-c.hl-3)));
    // bends ahead: slow down in time, and signal at real turns
    {let d=c.q[0].L-c.s-c.wb*.5,sum=0,sd=0,turn=0;for(let i=0;i<c.q.length-1&&d<45;i++){const a=c.q[i],b=c.q[i+1],h=e=>Math.atan2(-(P[e.b][1]-P[e.a][1]),P[e.b][0]-P[e.a][0]),t=wrap(h(b)-h(a));if(d-sd>9)sum=0;if(Math.abs(sum)<.02)sd=d;sum+=t;const q=Math.abs(sum);if(q>.14){const Rr=4.4/Math.tan(Math.min(1.5,q*.5)),vn=Math.max(2.3,Math.sqrt(1.8*Rr));tv=Math.min(tv,Math.sqrt(vn*vn+2*1.5*Math.max(0,sd-5)))}if(q>.6&&sd<26&&!turn)turn=Math.sign(sum);d+=b.L}
      if(turn)c.sig=turn;else if(Math.abs(c.st)<.1)c.sig=0;tv=Math.min(tv,Math.sqrt(2.5*c.wb/Math.max(.02,Math.abs(Math.tan(c.st)),Math.abs(Math.tan(c.sd||0)))))}
    if(c.squeeze>.8)tv=Math.min(tv,5);
    // what is in the way, measured along the bend the car is driving
    const kap=Math.tan(c.st)/(2*c.wb),lx=-N(c.a),lz=-C(c.a);let hard=99;const tight=c.wait>3+c.i%5,keep=tight?.35:1.3;const chk=(x,z,r,side)=>{const dx=x-c.x,dz=z-c.z;if(Math.abs(dx)>34||Math.abs(dz)>34)return;const f=dx*fx+dz*fz;if(f<c.hl*.4)return;const g=Math.max(0,f-c.ra),l=Math.abs(dx*lx+dz*lz-g*g*kap);if(l>side)return;const u=f-c.hl-r;hard=Math.min(hard,u);tv=Math.min(tv,u<keep?0:Math.sqrt(2*2.2*(u-keep)))};
    for(const q of L.cars)if(q!==c&&q.on){if(Math.abs(q.x-c.x)>45||Math.abs(q.z-c.z)>45)continue;for(const[x,z,r]of this.dots(q))chk(x,z,r,c.hw+r+(tight?-.25:.12));
      // crossing traffic: the one with the higher number waits
      const da=Math.abs(wrap(q.a-c.a));if(da>.5&&da<2.75&&Math.hypot(q.x-c.x,q.z-c.z)<17+c.hl&&(q.i>=this.NC?q.i+99:0)+(q.v<.3&&q.wait>1?-50:0)+(99-q.i)>(c.i>=this.NC?c.i+99:0)+(99-c.i)){const v=Math.max(c.v,3);for(let t=.3;t<2.4;t+=.35){const x=c.x+fx*v*t-q.x-C(q.a)*q.v*t,z=c.z+fz*v*t-q.z+N(q.a)*q.v*t;if(Math.hypot(x,z)<c.hl*.5+q.hl*.5+1.3){tv=0;break}}}}
    chk(p.x,p.z,p.kind=='car'?2.3:.9,c.hw+(p.kind=='car'?1.1:.75));for(const q of L.ped)if(q.on&&Math.abs(q.x-c.x)<16&&Math.abs(q.z-c.z)<16)chk(q.x,q.z,.5,c.hw+.35);for(const q of L.cyc)if(q.on)chk(q.x,q.z,1,c.hw+.5);
    for(const T of L.tr)for(const u of T.u)if(u.x!==undefined)for(const o of[-2,0,2])chk(u.x+C(u.a)*o,u.z-N(u.a)*o,1.4,c.hw+1.6);
    const at=cl((tv-c.v)*1.7,hard<2.5||tv==0&&c.v>4?-7.5:-3.4,1.7*(c.k==3?.7:1));c.acc+=(at-c.acc)*ease(dt,at<-4?14:5);let v=c.v+c.acc*dt;if(v<0||tv==0&&v<.12)v=0;if(v==0)c.acc=Math.max(0,c.acc);c.wait=v<.25?(c.wait||0)+dt:0;if(c.wait>(left<12?1:14)&&!this.seen(c)||c.wait>30&&Math.hypot(c.x-view.x,c.z-view.z)>70||c.wait>75){c.on=0;return}
    // steer towards a point ahead in the lane; the rear axle rolls, the front wheels turn
    let g=c.s+3.4+c.wb*.35+v*.38,i=0;while(i<c.q.length-1&&g>c.q[i].L){g-=c.q[i].L;i++}this.lane(c,c.q[i],Math.min(g,c.q[i].L+2),c);const dx=c.tx-rx,dz=c.tz-rz,D=Math.hypot(dx,dz)||1,al=wrap(Math.atan2(-dz,dx)-c.a),st=cl(Math.atan(2*c.wb*N(al)/D),-.66,.66);c.sd=st;if(v>.05){const m=Math.atan(4*c.wb/Math.max(1,v*v));c.st+=cl(cl(st,-m,m)-c.st,-1.5*dt,1.5*dt)}
    const ox=c.x,oz=c.z,oa=c.a,yr=v*Math.tan(c.st)/c.wb;c.a=wrap(c.a+yr*dt);rx+=C(c.a)*v*dt;rz-=N(c.a)*v*dt;c.x=rx-C(c.a)*c.ra;c.z=rz+N(c.a)*c.ra;let t0;if(c.tail){t0={...c.tail};this.trail(c)}
    // never into another vehicle or the visitor
    let bad=false;if(v>0){const P0={x:p.x,z:p.z,y:p.y,a:p.a||0,hl:p.kind=='car'?2.33:.95,hw:p.kind=='car'?.95:.4};for(const q of[...L.cars,P0]){if(q===c||q!==P0&&!q.on)continue;const g1=this.gap(c,q);if(g1<.12){const n={...c,x:ox,z:oz,a:oa,tail:t0||null};if(g1<this.gap(n,q)){bad=true;break}}}}
    if(bad){c.x=ox;c.z=oz;c.a=oa;if(t0)Object.assign(c.tail,t0);v=0;c.acc=0;c.wait+=dt}
    c.v=v;c.roll+=v*dt/c.r;c.pi+=(c.acc*.0065-c.pi)*ease(dt,6);c.ro+=(-v*yr*.0075-c.ro)*ease(dt,5);if(Math.hypot(c.x-p.x,c.z-p.z)>390)c.on=0}
  pose(m,j,x,z,a,h1,h2,up=.01,y){const d=this.d,f=C(a),s=N(a),y1=this.ht(x+f*h1,z-s*h1,y),y2=this.ht(x+f*h2,z-s*h2,y),t=(y1-y2)/(h1-h2);d.position.set(x,y1-t*h1+up,z);d.rotation.order='YZX';d.rotation.set(0,a,Math.atan(t));d.scale.setScalar(1);d.updateMatrix();m.setMatrixAt(j,d.matrix);return y1-t*h1}
  ht(x,z,y){const w=this.w;return w.edge&&!w.in(x,z)?w.edge.ht(x,z):w.ht(x,z,y)}
  hide(m,j){this.d.scale.setScalar(0);this.d.updateMatrix();m.setMatrixAt(j,this.d.matrix)}
  state(m,j,roll,st,bits,pi=0,ro=0){m.geometry.attributes.iv.setXYZW(j,roll%6.28318,st,bits,0);m.geometry.attributes.ib.setXY(j,pi,ro)}
  update(dt,p){const L=this.L,beam=L.beam;
    for(const c of L.cars){if(!c.on){if(R()<.15)this.spawn(c,p)}else if(dt>1e-3)this.car(c,dt,p);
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
      if(tram){const h=at(T.s,A),hx=h.x,hz=h.z,g=at(T.s+12,B),dx=g.x-hx,dz=g.z-hz,l=Math.hypot(dx,dz)||1,ahead=(q,r,sd)=>{const X=q.x-hx,Z=q.z-hz;if(Math.abs(X)>32||Math.abs(Z)>32)return;const f=(X*dx+Z*dz)/l,s=Math.abs(-X*dz+Z*dx)/l;if(f>-1&&f<32&&s<sd)tv=Math.min(tv,Math.sqrt(2*1.6*Math.max(0,f-r-2)))};ahead(p,1,2.1);for(const q of L.cars)if(q.on)ahead(q,q.hl,2.2);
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
  // does the visitor touch a vehicle: the way out, or null
  hit(p){const L=this.L,box=(x,z,a,hl,hw)=>{const dx=p.x-x,dz=p.z-z;if(Math.abs(dx)>14||Math.abs(dz)>14)return null;const f=dx*C(a)-dz*N(a),s=dx*N(a)+dz*C(a);return Math.abs(f)<hl+.35&&Math.abs(s)<hw+.35?[N(a)*Math.sign(s||1),C(a)*Math.sign(s||1)]:null};
    for(const c of L.cars)if(c.on){const h=box(c.x,c.z,c.a,c.hl,c.hw)||c.tail&&box(c.tail.x,c.tail.z,c.tail.a,3.5,c.hw);if(h)return h}for(const T of L.tr)for(const u of T.u)if(!u.bad&&u.x!==undefined){const h=box(u.x,u.z,u.a,u.hl,1.33);if(h)return h}return null}
}
