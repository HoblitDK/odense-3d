// Cycling physics (no rendering, also used by the robot test) and the instanced rider system
import * as THREE from 'three';
import * as Md from './models.js';
import * as Fk from './folk.js';
export class Bike{
  constructor(w){this.w=w;this.x=0;this.z=0;this.a=0;this.v=0;this.st=0;this.lean=0;this.y=0;this.pitch=0;this.roll=0;this.ped=0;this.hit=0;this.odo=0;this.cad=0}
  place(x,z,a,y){this.y=y;const f=this.free(x,z);this.x=f[0];this.z=f[1];this.a=a;this.v=0;this.st=0;this.y=this.w.gy(this.x,this.z,y)}
  free(x,z){for(let r=0;r<30;r+=.5)for(let i=0;i<12;i++){const a=i*.5236,X=x+Math.cos(a)*r,Z=z+Math.sin(a)*r;if(!this.bad(X,Z,.55))return[X,Z]}return[x,z]}
  bad(x,z,r=.28){const w=this.w,y=this.y;return w.solid(x,z,y)||w.solid(x+r,z,y)||w.solid(x-r,z,y)||w.solid(x,z+r,y)||w.solid(x,z-r,y)}
  step(dt,i){ // i: {f:-1..1 throttle, s:-1..1 steer, b:brake, sp:sprint}; heading a: +x axis, z=-sin
    const top=i.sp?10.8:6.9,acc=i.f>0?(i.sp?2.4:1.7)*i.f*Math.max(0,1-this.v/top):0;let v=this.v+acc*dt;
    let sl=Math.sin(this.pitch)*3.2;if(i.f>0&&v<1.3)sl=Math.min(sl,acc*.72);v-=sl*dt; // steep ramps: get off and push
    v-=(.10+.006*v*v)*Math.sign(v)*dt;if(i.b||i.f<0&&v>.1)v=Math.max(0,v-(i.b?6.5:4)*dt);else if(i.f<0)v=Math.max(-1.4,v-1.5*dt);if(!(i.f<0)&&!(i.f>0)&&!i.b&&Math.abs(v)<.06)v=0;if(v>13)v=13;
    const c=this.w.c(this.x,this.z,this.y);if(c==0||c==7){if(v>4.6)v-=3*dt}
    const ms=.62/(1+Math.abs(v)*.24),tgt=i.s*ms;this.st+=(tgt-this.st)*Math.min(1,dt*(6+2*Math.abs(tgt)<Math.abs(this.st)?9:6));
    const yr=v*Math.tan(this.st)/1.1,a0=this.a;this.a+=yr*dt;const dx=Math.cos(this.a)*v*dt,dz=-Math.sin(this.a)*v*dt;let nx=this.x+dx,nz=this.z+dz;this.hit=Math.max(0,this.hit-dt);
    const fr=(x,z)=>this.bad(x+Math.cos(this.a)*.62,z-Math.sin(this.a)*.62)||this.bad(x-Math.cos(this.a)*.5,z+Math.sin(this.a)*.5,.2);
    if(fr(nx,nz)){ // slide along the obstacle
      let ok=0;const h=Math.abs(v)*dt;for(const o of[.25,-.25,.55,-.55,.95,-.95,1.35,-1.35]){const a=this.a+o*Math.sign(v||1),X=this.x+Math.cos(a)*h*Math.cos(o)*Math.sign(v||1),Z=this.z-Math.sin(a)*h*Math.cos(o)*Math.sign(v||1);if(!fr(X,Z)){nx=X;nz=Z;const a1=this.a;this.a+=o*.16*Math.min(1,Math.abs(v));if(fr(X,Z))this.a=a1;v*=1-Math.abs(o)*.06;ok=1;break}}
      if(!ok)this.a=a0; // a turn that swings a wheel into something is undone
      if(!ok&&fr(this.x,this.z)&&!this.bad(this.x,this.z)){let b=null;for(let r=.08;r<1.3&&!b;r+=.08)for(let k=0;k<16;k++){const q=k*.3927,X=this.x+Math.cos(q)*r,Z=this.z+Math.sin(q)*r;if(!fr(X,Z)){b=[X,Z];break}}if(b){const k=Math.min(1,.05/Math.hypot(b[0]-this.x,b[1]-this.z));nx=this.x+(b[0]-this.x)*k;nz=this.z+(b[1]-this.z)*k;v*=.5;ok=1}} // a wheel already inside: eased out
      if(!ok){if(this.bad(this.x,this.z)){const f=this.free(this.x,this.z);nx=f[0];nz=f[1]}else{nx=this.x;nz=this.z}if(Math.abs(v)>1.5)this.hit=.35;v*=Math.abs(v)>1.5?-.15:0}}
    this.odo+=Math.abs(v)*dt;this.x=nx;this.z=nz;this.v=v;this.acc=acc;
    const ca=Math.cos(this.a),sa=Math.sin(this.a),yf=this.w.gy(nx+ca*.58,nz-sa*.58,this.y),yr2=this.w.gy(nx-ca*.52,nz+sa*.52,this.y),y=(yf*.52+yr2*.58)/1.1,k=Math.min(1,dt*16);this.y+=(y-this.y)*k;this.pitch+=(Math.atan2(yf-yr2,1.1)-this.pitch)*k;
    const L=Math.atan(v*yr/9.81)*.85;this.lean+=(L-this.lean)*Math.min(1,dt*7);this.roll+=v*dt/Md.WR;const pd=i.f>0&&v>=0?1:0;this.cad+=((pd?Math.min(7.6,2.2+v*.78):0)-this.cad)*Math.min(1,dt*5);this.ped+=this.cad*dt}
}
// steering helper: follow a polyline. Aims at a point further along the line, nearer when the straight way there is not clear, and slows down for bends
export class Pilot{constructor(b,pts){this.b=b;this.p=pts;const c=this.c=[0];for(let i=1;i<pts.length;i++)c.push(c[i-1]+Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]));this.L=c[c.length-1];this.i=0;this.s=0;this.done=false;this.w=0;this.back=0;this.backs=0}
  at(s){const c=this.c,P=this.p;s=Math.max(0,Math.min(this.L,s));let i=this.i;while(i>0&&c[i]>s)i--;while(i<P.length-2&&c[i+1]<s)i++;const a=P[i],b=P[i+1]||a,k=(s-c[i])/((c[i+1]??c[i])-c[i]||1);return[a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k]}
  project(s0,s1){const P=this.p,c=this.c,b=this.b;let m=1e9,r=s0;for(let i=s0==0?0:this.i;i<P.length-1;i++){if(c[i+1]<s0)continue;if(c[i]>s1)break;const A=P[i],B=P[i+1],dx=B[0]-A[0],dz=B[1]-A[1],L=c[i+1]-c[i]||1e-6;let t=Math.max(0,Math.min(1,((b.x-A[0])*dx+(b.z-A[1])*dz)/(L*L)));t=Math.max(s0,Math.min(s1,c[i]+t*L));const k=(t-c[i])/L,d=Math.hypot(A[0]+dx*k-b.x,A[1]+dz*k-b.z);if(d<m-1e-6){m=d;r=t}}return r}
  seek(s){this.s=s;while(this.i<this.p.length-2&&this.c[this.i+1]<s)this.i++}
  nearest(){this.i=0;this.s=0;this.seek(this.project(0,this.L))}
  clear(x,z){const b=this.b,dx=x-b.x,dz=z-b.z,D=Math.hypot(dx,dz)||1,ux=dx/D,uz=dz/D;for(let t=.5;t<D+.3;t+=.45)for(const o of[-.42,0,.42])if(b.w.solid(b.x+ux*t-uz*o,b.z+uz*t+ux*o,b.y))return false;return true}
  input(dt,ahead=2.6){const b=this.b,v=Math.abs(b.v),la=ahead+v*.62;this.seek(this.project(this.s,this.s+4+v));let q,l=la;for(;;l-=.7){q=this.at(this.s+l);if(l<1.5||this.clear(q[0],q[1]))break}
    const E=this.p[this.p.length-1];if(this.L-this.s<Math.max(1.6,v*.35)&&Math.hypot(E[0]-b.x,E[1]-b.z)<Math.max(2.2,la*.6))this.done=true;
    let d=Math.atan2(-(q[1]-b.z),q[0]-b.x)-b.a;d=Math.atan2(Math.sin(d),Math.cos(d));const sh=Math.abs(d);
    if(this.back>0){this.back-=dt;return{s:-Math.sign(d)*Math.min(1,sh*2),f:-1,b:false,sp:false}} // stopped by something: back up, turned the other way, and try again
    this.w=v<.3?this.w+dt:0;if(this.w>1.6){this.w=0;this.back=1.5;this.backs++}
    // bend ahead: compare the heading now with the heading a little further on
    const f=this.at(this.s+la+2.5),g=this.at(this.s+la+.5);let k=Math.atan2(-(f[1]-g[1]),f[0]-g[0])-b.a;k=Math.abs(Math.atan2(Math.sin(k),Math.cos(k)));let top=l<la-.3?Math.max(1.6,l*.75):9;if(this.s+la+1<this.L&&k>.6)top=Math.min(top,k>1.2?2.4:3.8);if(sh>.45)top=Math.min(top,sh>1?1.5:2.8);
    return{s:Math.max(-1,Math.min(1,d*2.1)),f:v>top+.3?0:1,b:v>top+1.2,sp:false}}}
const V=THREE.Vector3,up=new V(0,1,0);
export class Riders{ // all cyclists share instanced parts; legs and arms are solved each frame
  constructor(scene,N,w){this.N=N;const bm=w.bm,F=Fk.F,lm=new THREE.MeshBasicMaterial({vertexColors:true}),G={wheel:[Md.wheel(),bm,3],frame:[Md.frame(),bm,1,1],det:[Md.bikeDet(),bm,1],fork:[Md.fork(),bm,1],fork2:[Md.fork(1),bm,1],cargo:[Md.cargo(),bm,1],crank:[Md.crank(),bm,1],lights:[Md.lights(),lm,1]};lm.color.setScalar(1.6);
    this.m={};const c=new THREE.Color(),P=[0x3f79ad,0x1c1f21,0x7a2420,0xcfcfca,0x35553f,0xb07a2a,0x14161a,0x5b7f86];
    for(const k in G){const[g,mat,n,t]=G[k],m=new THREE.InstancedMesh(g,mat,n*N);m.castShadow=m.receiveShadow=k!='lights';m.frustumCulled=false;if(t)for(let i=0;i<N;i++)m.setColorAt(i,c.setHex(P[i*3%8]));m.n=n;m.instanceMatrix.array.fill(0);this.m[k]=m;scene.add(m)}
    // who rides: body, kind of bicycle (0 basket, 1 bare, 2 child seat, 3 cargo), helmet, upright or leaning
    const W='male_adult_02 female_adult_09 male_adult_07 female_adult_04 male_adult_20 female_adult_14 male_adult_14 female_adult_05 male_adult_04 business_female_02 male_adult_03 female_adult_07 male_adult_07 female_adult_09'.split(' '),KD=[0,0,1,2,1,0,0,3,1,0,0,0,3,2],HE=[0x2b3640,0xd8d8d4,0x23262a,0x3c5566,0x8c8f90,0x7c4a3c,0x6d7a5a];
    this.b=[...Array(N)].map((_,i)=>{const A=F.by[W[i%14]],s=Fk.slot(A),kd=KD[i%14],q={A,s,kd,P:new Fk.Pose(A),ln:kd==1?.3+(i%3)*.06:.14+(i%4)*.03,t0:i*7.3};Fk.dress(A,A.m,s,i?{bag:kd==1&&i%4==0?1:0}:{top:0x2f4a5e,hair:0x3a291d,bag:0});A.m.jB.setX(s,-1);A.m.jB.setY(s,1);if(i%5!=1&&i%5!=4)q.he=Fk.item('helmet',HE[i%7]);if(kd==1&&i%4==0)q.back=Fk.item('back',0x2a2f38);
      if(kd==2){q.seat=Fk.item('kidseat',0x3a3f46);const B=q.kid=F.by[i%2?'male_child_01':'female_child_01'];q.ks=Fk.slot(B);Fk.dress(B,B.m,q.ks);B.m.jB.setX(q.ks,-1);const P=q.kp=new Fk.Pose(B);this.sitKid(P,B);B.m.jA.setXYZW(q.ks,P.row,P.row,0,0);q.kh=Fk.item('helmet',[0xd46a7e,0x4b8aa8][i%2])}return q});
    this.O=new THREE.Object3D();this.O.rotation.order='YZX';this.M=new THREE.Matrix4();this.L=new THREE.Matrix4();this.q=new THREE.Quaternion();this.zero=new THREE.Matrix4().makeScale(0,0,0)}
  set(k,i,j,pos,q,s=1){this.L.compose(pos,q,this.sv??=new V(1,1,1));this.L.premultiply(this.M);this.m[k].setMatrixAt(i*this.m[k].n+j,this.L)}
  park(i,s){this.pose(i,s,false);this.bare(i)} // the bicycle alone
  bare(i){const q=this.b[i],z=(m,k)=>m.instanceMatrix.array.fill(0,k*16,k*16+16);z(q.A.m,q.s);Fk.hide(q.he);Fk.hide(q.back);Fk.hide(q.seat);Fk.hide(q.kh);if(q.kid)z(q.kid.m,q.ks)}
  hide(i){for(const k in this.m){const m=this.m[k];for(let j=0;j<m.n;j++)m.setMatrixAt(i*m.n+j,this.zero)}this.bare(i)}
  // a child strapped in behind the saddle
  sitKid(P,B){for(let i=0;i<22;i++)Fk.turn(P.d[i],0,0,0);P.p[0].copy(B.rp[0]);Fk.turn(P.d[0],0,0,.12);for(let i=1;i<22;i++){const s=i>13?1:0,j=i<6?i:(i-6)%8+6,z=s?1:-1;if(j<6)Fk.turn(P.d[i],0,0,.1);P.joint(i);if(j==6)P.d[i].copy(P.d[3]);if(j==10){const h=P.p[i],a=new V(h.x+.34,h.y-.33,h.z+z*.05);P.two(i,a,new V(.7,1,z*.2));P.joint(i+1);P.joint(i+2);Fk.turn(P.d[i+2],0,0,-.1)}if(j==13)P.d[i].copy(P.d[i-1]);if(j==7){const h=P.p[i];P.two(i,new V(h.x+.26,h.y-.28,h.z-z*.02),new V(-.6,-.7,z*.6));P.d[i+2].copy(P.d[i+1])}}for(const i of[7,15]){P.joint(i+1);P.joint(i+2)}P.done()}
  pose(i,s,fpv){const O=this.O,I=this.I??=new THREE.Quaternion(),q=this.qa??=new THREE.Quaternion(),q2=this.qb??=new THREE.Quaternion(),p=this.pa??=new V,E=this.ea??=new THREE.Euler(),b=this.b[i],cg=b.kd==3;O.position.set(s.x,s.y,s.z);O.rotation.set(cg?0:-s.lean,s.a,s.pitch);O.updateMatrix();this.M.copy(O.matrix);
    // wheels, frame, fork
    const st=s.st,sq=(this.sq??=new THREE.Quaternion()).setFromEuler(E.set(0,st,0)),hub=this.hb??=new V,Z=this.zero;this.set('wheel',i,0,p.set(-.52,Md.WR,0),q.setFromEuler(E.set(0,0,-s.roll)));q2.copy(q);q.copy(sq).multiply(q2);
    if(cg)for(const j of[1,2]){hub.set(.6,0,j==1?-.37:.37).applyQuaternion(sq);this.set('wheel',i,j,p.set(.4+hub.x-.02,Md.WR,hub.z),q)}else{hub.set(.18,0,0).applyQuaternion(sq);this.set('wheel',i,1,p.set(.4+hub.x,Md.WR,hub.z),q);this.m.wheel.setMatrixAt(i*3+2,Z)}
    I.identity();this.set('frame',i,0,p.set(0,0,0),I);this.set('det',i,0,p,I);p.set(.4,0,0);for(const[k,on]of[['fork',b.kd==0],['fork2',b.kd==1||b.kd==2],['cargo',cg]])if(on)this.set(k,i,0,p,sq);else this.m[k].setMatrixAt(i,Z);
    this.set('lights',i,0,p.set(0,0,0),I);this.set('crank',i,0,p.set(-.06,.3,0),q.setFromEuler(E.set(0,0,-s.ped)));
    this.body(i,b,s,fpv,sq)}
  // the rider: hips on the saddle, feet on the pedals with working ankles, hands round the grips
  body(i,b,s,fpv,sq){const P=b.P,A=b.A,r=A.rp,T=Fk.turn,ln=fpv?.12:b.ln,a=s.ped,sw=Math.sin(a),U=b.t0+(s.odo||0)*.1+s.x*.05,f=A.leg/.8,t1=this.t1??=new V,t2=this.t2??=new V,t3=this.t3??=new V,ql=this.ql??=new THREE.Quaternion;
    P.p[0].set(-.2,Math.min(1.075,.3+.755*f),sw*.012);T(P.d[0],sw*.035,0,-.1-ln*.35);for(let k=1;k<6;k++){P.joint(k);if(k<4)T(P.d[k],-sw*.03*k/3*1.3,-s.st*.12*k/3,-.1-ln*(.35+.25*k));else T(P.d[k],0,s.st*.35,k==4?-.16-ln*.55:-.03-ln*.1)}
    for(const h of[0,1]){const z=h?1:-1,c=6+h*8,th=10+h*8,A1=a+(h?0:Math.PI),ca=Math.cos(A1),sa=Math.sin(A1);P.joint(c);P.d[c].copy(P.d[3]);P.joint(c+1);if(fpv)P.p[c+1].set(-.34,1.37,z*.2);
      // arms
      t1.set(-.235,1.066,z*.285).applyQuaternion(sq);t1.x+=.4;t2.set(.47,.02,-z*.88).applyQuaternion(sq);P.hold(h,t1,t2,t3.set(-.45,-.8,z*.55));
      // legs: the ball of the foot stays on the pedal, the heel drops in the push and lifts on the way up
      P.joint(th);const ft=-.2+.2*Math.cos(A1-.35)-.1*(sa>0?sa:0);T(ql,0,-z*.06,ft);t1.copy(r[th+2]).sub(r[th+3]);t1.y+=.006;t1.applyQuaternion(ql);t1.x+=-.06+ca*.17;t1.y+=.3-sa*.17+.022;t1.z+=z*.125;P.two(th,t1,t2.set(1,.15,z*(A.fem?.02:.1)));P.d[th+2].copy(ql);P.joint(th+3);P.d[th+3].setFromAxisAngle(this.az??=new V(0,0,1),Math.max(-.1,ft*.35)*.9)}
    P.done();A.m.jB.setY(b.s,fpv?2:1); // in first person only arms, legs and hips are drawn
    const m=A.m;m.setMatrixAt(b.s,this.M);const yw=i?.45*Math.sin(U*1.3)*Math.max(0,Math.sin(U*.7)):0;m.jA.setXYZW(b.s,P.row,P.row,0,fpv?0:yw+s.st*.3);
    const L=this.hl??=new THREE.Matrix4;if(b.he)if(fpv)Fk.hide(b.he);else this.cap(b.he,this.M,A,P,L,yw+s.st*.3);
    if(b.back)Fk.onBone(b.back,this.M,A,P.row,3,L.makeTranslation(A.back+.012,r[3].y-.035,0),1);
    if(b.seat){L.makeTranslation(-.5,.83,0);b.seat.o.setMatrixAt(b.seat.i,(this.ks??=new THREE.Matrix4).multiplyMatrices(this.M,L));const B=b.kid;L.makeTranslation(-.5,.83+.1*.78-b.kp.p[0].y*.78,0).scale(t1.setScalar(.78));this.ks.multiplyMatrices(this.M,L);B.m.setMatrixAt(b.ks,this.ks);this.cap(b.kh,this.ks,B,b.kp,L,0)}}
  cap(it,M,A,P,L,yw){const h=A.hd;L.makeTranslation(h[0]+.004,h[1]-.088,0).multiply((this.cs??=new THREE.Matrix4).makeScale(h[2]+.022,.108,h[3]+.02));if(yw){const n=P.A.rp[4],c=this.cy??=new THREE.Matrix4;c.makeTranslation(n.x,0,0).multiply(this.cz??=new THREE.Matrix4);this.cz.makeRotationY(yw);c.makeTranslation(n.x,0,0).multiply(this.cz).multiply(this.cw??=new THREE.Matrix4);this.cw.makeTranslation(-n.x,0,0);c.makeTranslation(n.x,0,0).multiply(this.cz).multiply(this.cw);L.premultiply(c)}Fk.onBone(it,M,A,P.row,5,L,1)}
  flush(){for(const k in this.m)this.m[k].instanceMatrix.needsUpdate=true}}
