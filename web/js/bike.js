// Cycling physics (no rendering, also used by the robot test) and the instanced rider system
import * as THREE from 'three';
import * as Md from './models.js';
import * as Pp from './people.js';
export class Bike{
  constructor(w){this.w=w;this.x=0;this.z=0;this.a=0;this.v=0;this.st=0;this.lean=0;this.y=0;this.pitch=0;this.roll=0;this.ped=0;this.hit=0;this.odo=0;this.cad=0}
  place(x,z,a){const f=this.free(x,z);this.x=f[0];this.z=f[1];this.a=a;this.v=0;this.st=0;this.y=this.w.gy(this.x,this.z)}
  free(x,z){for(let r=0;r<30;r+=.5)for(let i=0;i<12;i++){const a=i*.5236,X=x+Math.cos(a)*r,Z=z+Math.sin(a)*r;if(!this.bad(X,Z,.55))return[X,Z]}return[x,z]}
  bad(x,z,r=.28){const w=this.w;return w.solid(x,z)||w.solid(x+r,z)||w.solid(x-r,z)||w.solid(x,z+r)||w.solid(x,z-r)}
  step(dt,i){ // i: {f:-1..1 throttle, s:-1..1 steer, b:brake, sp:sprint}; heading a: +x axis, z=-sin
    const top=i.sp?10.8:6.9,acc=i.f>0?(i.sp?2.4:1.7)*i.f*Math.max(0,1-this.v/top):0;let v=this.v+acc*dt;
    let sl=Math.sin(this.pitch)*3.2;if(i.f>0&&v<1.3)sl=Math.min(sl,acc*.72);v-=sl*dt; // steep ramps: get off and push
    v-=(.10+.006*v*v)*Math.sign(v)*dt;if(i.b||i.f<0&&v>.1)v=Math.max(0,v-(i.b?6.5:4)*dt);else if(i.f<0)v=Math.max(-1.4,v-1.5*dt);if(i.f<=0&&!i.b&&Math.abs(v)<.06)v=0;if(v>13)v=13;
    const c=this.w.c(this.x,this.z);if(c==0||c==7){if(v>4.6)v-=3*dt}
    const ms=.62/(1+Math.abs(v)*.24),tgt=i.s*ms;this.st+=(tgt-this.st)*Math.min(1,dt*(6+2*Math.abs(tgt)<Math.abs(this.st)?9:6));
    const yr=v*Math.tan(this.st)/1.1;this.a+=yr*dt;const dx=Math.cos(this.a)*v*dt,dz=-Math.sin(this.a)*v*dt;let nx=this.x+dx,nz=this.z+dz;this.hit=Math.max(0,this.hit-dt);
    const fr=(x,z)=>this.bad(x+Math.cos(this.a)*.62,z-Math.sin(this.a)*.62)||this.bad(x-Math.cos(this.a)*.5,z+Math.sin(this.a)*.5,.2);
    if(fr(nx,nz)){ // slide along the obstacle
      let ok=0;const h=Math.abs(v)*dt;for(const o of[.25,-.25,.55,-.55,.95,-.95,1.35,-1.35]){const a=this.a+o*Math.sign(v||1),X=this.x+Math.cos(a)*h*Math.cos(o)*Math.sign(v||1),Z=this.z-Math.sin(a)*h*Math.cos(o)*Math.sign(v||1);if(!fr(X,Z)){nx=X;nz=Z;this.a+=o*.16*Math.min(1,Math.abs(v));v*=1-Math.abs(o)*.06;ok=1;break}}
      if(!ok){if(this.bad(this.x,this.z)){const f=this.free(this.x,this.z);nx=f[0];nz=f[1]}else{nx=this.x;nz=this.z}if(Math.abs(v)>1.5)this.hit=.35;v*=Math.abs(v)>1.5?-.15:0}}
    this.odo+=Math.abs(v)*dt;this.x=nx;this.z=nz;this.v=v;this.acc=acc;
    const ca=Math.cos(this.a),sa=Math.sin(this.a),yf=this.w.gy(nx+ca*.58,nz-sa*.58),yr2=this.w.gy(nx-ca*.52,nz+sa*.52),y=(yf*.52+yr2*.58)/1.1,k=Math.min(1,dt*16);this.y+=(y-this.y)*k;this.pitch+=(Math.atan2(yf-yr2,1.1)-this.pitch)*k;
    const L=Math.atan(v*yr/9.81)*.85;this.lean+=(L-this.lean)*Math.min(1,dt*7);this.roll+=v*dt/Md.WR;const pd=i.f>0&&v>=0?1:0;this.cad+=((pd?Math.min(7.6,2.2+v*.78):0)-this.cad)*Math.min(1,dt*5);this.ped+=this.cad*dt}
}
// steering helper: follow a polyline. Aims at a point further along the line, nearer when the straight way there is not clear, and slows down for bends
export class Pilot{constructor(b,pts){this.b=b;this.p=pts;const c=this.c=[0];for(let i=1;i<pts.length;i++)c.push(c[i-1]+Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]));this.L=c[c.length-1];this.i=0;this.s=0;this.done=false;this.w=0;this.back=0;this.backs=0}
  at(s){const c=this.c,P=this.p;s=Math.max(0,Math.min(this.L,s));let i=this.i;while(i>0&&c[i]>s)i--;while(i<P.length-2&&c[i+1]<s)i++;const a=P[i],b=P[i+1]||a,k=(s-c[i])/((c[i+1]??c[i])-c[i]||1);return[a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k]}
  project(s0,s1){const P=this.p,c=this.c,b=this.b;let m=1e9,r=s0;for(let i=s0==0?0:this.i;i<P.length-1;i++){if(c[i+1]<s0)continue;if(c[i]>s1)break;const A=P[i],B=P[i+1],dx=B[0]-A[0],dz=B[1]-A[1],L=c[i+1]-c[i]||1e-6;let t=Math.max(0,Math.min(1,((b.x-A[0])*dx+(b.z-A[1])*dz)/(L*L)));t=Math.max(s0,Math.min(s1,c[i]+t*L));const k=(t-c[i])/L,d=Math.hypot(A[0]+dx*k-b.x,A[1]+dz*k-b.z);if(d<m-1e-6){m=d;r=t}}return r}
  seek(s){this.s=s;while(this.i<this.p.length-2&&this.c[this.i+1]<s)this.i++}
  nearest(){this.i=0;this.s=0;this.seek(this.project(0,this.L))}
  clear(x,z){const b=this.b,dx=x-b.x,dz=z-b.z,D=Math.hypot(dx,dz)||1,ux=dx/D,uz=dz/D;for(let t=.5;t<D+.3;t+=.45)for(const o of[-.42,0,.42])if(b.w.solid(b.x+ux*t-uz*o,b.z+uz*t+ux*o))return false;return true}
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
  constructor(scene,N,w){this.N=N;const bm=w.bm,K=Pp.riderParts(),G={wheel:[Md.wheel(),bm,2],frame:[Md.frame(),bm,1,1],det:[Md.bikeDet(),bm,1],fork:[Md.fork(),bm,1],crank:[Md.crank(),bm,1]};
    this.m={};const c=new THREE.Color(),F=[0x3f79ad,0x1c1f21,0x7a2420,0xcfcfca,0x35553f,0xb07a2a];
    for(const k in G){const[g,mat,n,t]=G[k],m=new THREE.InstancedMesh(g,mat,n*N);m.castShadow=m.receiveShadow=true;m.frustumCulled=false;if(t)for(let i=0;i<N;i++)m.setColorAt(i,c.setHex(F[i%6]));m.n=n;this.m[k]=m;scene.add(m)}
    // body parts: [top, legs, skin, hair], [helmet, shoes, straps, style]
    const J=[0x46503c,0x2c4058,0x7c3431,0xa79f8e,0x2a2d31,0x9a7c42,0x56707c,0x5f4358],T=[0x2b313b,0x3b4859,0x24262a,0x5f5748],S=[0xd9a98a,0xe0b698,0xc99474,0x8a5b40],H=[0x3d2a1e,0x1b1512,0x9c7a4c,0x66402a,0x85807a],HE=[0xd8d8d4,0x23262a,0x3c5566,0x8c8f90,0x6d7a5a];
    for(const k in K){const n=/thigh|shin|foot|arm/.test(k)?2:1,m=Pp.instanced(K[k],n*N,scene);m.n=n;this.m[k]=m;for(let i=0;i<N;i++)for(let j=0;j<n;j++){const q=i*n+j;m.ca.setXYZW(q,J[i*3%8],T[i%4],S[i*5%7%4],i*5%7%4==3?H[1]:H[i*3%5]);m.cb.setXYZW(q,HE[i%5],[0x2a2724,0xb9b6ae,0x4b3526][i%3],0x1a1b1d,i%3==2?8:0);m.jH.setXYZW(q,0,0,i%3==1&&i?2:1,0)}}
    this.O=new THREE.Object3D();this.O.rotation.order='YZX';this.M=new THREE.Matrix4();this.L=new THREE.Matrix4();this.q=new THREE.Quaternion();this.zero=new THREE.Matrix4().makeScale(0,0,0)}
  set(k,i,j,pos,q,s=1){this.L.compose(pos,q,this.sv??=new V(1,1,1));this.L.premultiply(this.M);this.m[k].setMatrixAt(i*this.m[k].n+j,this.L)}
  limb(k,i,j,a,b,fx){ // orient -y axis from a to b, keep +x towards fx
    const y=this.t1??=new V,x=this.t2??=new V,z=this.t3??=new V,m=this.t4??=new THREE.Matrix4();y.subVectors(a,b).normalize();x.copy(fx).addScaledVector(y,-fx.dot(y)).normalize();z.crossVectors(x,y);m.makeBasis(x,y,z);this.set(k,i,j,a,this.q.setFromRotationMatrix(m))}
  ik(a,b,l1,l2,hint,out){const d=Math.min(a.distanceTo(b),l1+l2-.002),c=(l1*l1-l2*l2+d*d)/(2*d),h=Math.sqrt(Math.max(0,l1*l1-c*c)),u=this.u??=new V,v=this.v2??=new V;u.subVectors(b,a).normalize();v.copy(hint).addScaledVector(u,-hint.dot(u)).normalize();return out.copy(a).addScaledVector(u,c).addScaledVector(v,h)}
  park(i,s){this.pose(i,s,false);for(const k in this.m)if(!/^(wheel|frame|det|fork|crank)$/.test(k)){const m=this.m[k];for(let j=0;j<m.n;j++)m.setMatrixAt(i*m.n+j,this.zero)}} // the bicycle alone
  hide(i){for(const k in this.m){const m=this.m[k];for(let j=0;j<m.n;j++)m.setMatrixAt(i*m.n+j,this.zero)}}
  pose(i,s,fpv){const O=this.O,I=this.I??=new THREE.Quaternion(),q=new THREE.Quaternion(),p=new V,E=new THREE.Euler();O.position.set(s.x,s.y,s.z);O.rotation.set(-s.lean,s.a,s.pitch);O.updateMatrix();this.M.copy(O.matrix);
    // wheels, frame, fork
    this.set('wheel',i,0,p.set(-.52,Md.WR,0),q.setFromEuler(E.set(0,0,-s.roll)));const st=s.st*1.0,sq=new THREE.Quaternion().setFromEuler(E.set(0,st,0)),hub=new V(.18,0,0).applyQuaternion(sq);this.set('wheel',i,1,p.set(.4+hub.x,Md.WR,hub.z),q.copy(sq).multiply(new THREE.Quaternion().setFromEuler(E.set(0,0,-s.roll))));
    this.set('frame',i,0,p.set(0,0,0),I.identity());this.set('det',i,0,p,I);this.set('fork',i,0,p.set(.4,0,0),sq);this.set('crank',i,0,p.set(-.06,.3,0),q.setFromEuler(E.set(0,0,-s.ped)));
    const hip=new V(-.2,1.06,0),ln=fpv?.1:.16,sway=Math.sin(s.ped)*.012;this.set('hips',i,0,p.set(-.2,1.06,sway),q.setFromEuler(E.set(0,0,-.1)));
    const tq=new THREE.Quaternion().setFromEuler(E.set(sway*2,0,-ln)),sh=new V(0,.458,0).applyQuaternion(tq).add(new V(-.19,1.1,0));this.set('torso',i,0,p.set(-.19,1.1,0),tq);const hp=new V(-.004,.555,0).applyQuaternion(tq).add(p);const hq=q.setFromEuler(E.set(0,st*.5,-.03));
    if(fpv)for(const k of['head','torso'])this.m[k].setMatrixAt(i,this.zero);else this.set('head',i,0,hp,hq);
    const fx=new V(1,0,0),kn=new V,el=new V;for(let j=0;j<2;j++){const z=j?-1:1,a=s.ped+(j?Math.PI:0),pd=new V(-.06+Math.cos(a)*.17,.3-Math.sin(a)*.17,z*.13),an=new V(pd.x-.075,pd.y+.115+Math.sin(a)*.012,pd.z),h=new V(-.19,1.03,z*.095);
      this.ik(h,an,.43,.415,fx,kn);this.limb('thigh',i,j,h,kn,fx);this.limb('shin',i,j,kn,an,fx);this.set('foot',i,j,p.set(an.x+.02,an.y-.055,an.z),q.setFromEuler(E.set(0,0,-.12-Math.cos(a)*.12)));
      // hands lie diagonally on the swept-back grips, wrists behind them, elbows low and a little out
      const g=new V(-.245,1.066,z*.287).applyQuaternion(sq).add(new V(.4,0,0)),yw=st-z*.62,hd=q.setFromEuler(E.set(0,yw,.1)),wr=new V(-.098,.02,0).applyQuaternion(hd).add(g),S=fpv?new V(-.33,1.38,z*.2):new V(sh.x,sh.y,z*.172);this.set(j?'handL':'handR',i,0,g,hd);
      this.ik(S,wr,.3,.27,new V(-.35,-.8,z*.5),el);this.limb('uarm',i,j,S,el,fx);this.limb('farm',i,j,el,wr,fx)}}
  flush(){for(const k in this.m)this.m[k].instanceMatrix.needsUpdate=true}}
