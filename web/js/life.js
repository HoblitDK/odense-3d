// Traffic, trams, trains, pedestrians and other cyclists, kept around the player
import * as THREE from 'three';
import {Traffic} from './traffic.js';
import * as Pp from './people.js';
import {U} from './materials.js';
const R=Math.random;
export class Life{
  constructor(scene,w,riders){this.w=w;this.r=riders;this.s=scene;const W=w.w,P=W.pts;this.P=P;this.adj=new Map();this.E=[];
    const DR={tertiary:1,secondary:1,residential:1,unclassified:1,living_street:1,tertiary_link:1,secondary_link:1};
    for(const y of W.ways)for(let i=0;i<y.p.length-1;i++){const a=y.p[i],b=y.p[i+1],L=Math.hypot(P[a][0]-P[b][0],P[a][1]-P[b][1]);if(L<.2)continue;const e={a,b,y,L,d:DR[y.h]?1:0},f={a:b,b:a,y,L,d:e.d,rv:1};for(const q of[e,f]){(this.adj.get(q.a)||this.adj.set(q.a,[]).get(q.a)).push(q);this.E.push(q)}}
    const mk=(g,m,n,t)=>{const o=new THREE.InstancedMesh(g,m,n);o.frustumCulled=false;scene.add(o);return o};
    this.NC=64;
    this.lightM=new THREE.MeshBasicMaterial({color:0xfff2d0,transparent:true,opacity:0,blending:THREE.AdditiveBlending,depthWrite:false});this.beam=mk(new THREE.PlaneGeometry(15,7).rotateX(-Math.PI/2).translate(9.3,.1,0),this.lightM,this.NC+4);
    {const cv=document.createElement('canvas');cv.width=128;cv.height=64;const x=cv.getContext('2d'),I=x.createImageData(128,64);for(let j=0;j<64;j++)for(let i=0;i<128;i++){let v=0;const u=(i+.5)/128,y=(j+.5)/64*7-3.5;for(const s of[-.62,.62]){const w=.34+u*1.9,d=(y-s*(1+u*.5))/w;v+=Math.exp(-d*d)*Math.min(1,u*9)*Math.pow(1-u,1.7)}v=Math.min(1,v*.42)*Math.min(1,(3.5-Math.abs(y))*1.4)*255;const o=(j*128+i)*4;I.data[o]=I.data[o+1]=I.data[o+2]=v;I.data[o+3]=255}x.putImageData(I,0,0);this.lightM.map=new THREE.CanvasTexture(cv)}
    this.people(scene);this.traf=new Traffic(this,scene,w);this.nb=riders.N-1;this.cyc=[...Array(this.nb)].map(()=>({on:0}));this.px=0;this.pz=0}
  // ---- edges near the player
  // streets are kept in squares of 200 m, so that the search stays near the player
  pick(f,r0,r1){const Q=200;if(!this.eg){this.eg=new Map();for(const e of this.E){const a=this.P[e.a],b=this.P[e.b],s=new Set();for(let k=0;k<=1;k+=.25)s.add(Math.floor((a[0]+(b[0]-a[0])*k)/Q)*1000+Math.floor((a[1]+(b[1]-a[1])*k)/Q));for(const k of s)(this.eg.get(k)||this.eg.set(k,[]).get(k)).push(e)}}
    const gi=Math.floor(this.px/Q),gj=Math.floor(this.pz/Q),n=Math.ceil(r1/Q),L=[];let T=0;for(let i=-n;i<=n;i++)for(let j=-n;j<=n;j++){const l=this.eg.get((gi+i)*1000+gj+j);if(l){L.push(l);T+=l.length}}if(!T)return null;
    for(let t=0;t<60;t++){let q=R()*T|0,g=0;while(q>=L[g].length)q-=L[g++].length;const e=L[g][q];if(!f(e))continue;const a=this.P[e.a],b=this.P[e.b],k=R(),x=a[0]+(b[0]-a[0])*k,z=a[1]+(b[1]-a[1])*k,d=Math.hypot(x-this.px,z-this.pz);if(d>r0&&d<r1)return[e,k*e.L]}return null}
  ok(e){return!(e.y.o==1&&e.rv||e.y.o==-1&&!e.rv)}
  next(e,f){const L=(this.adj.get(e.b)||[]).filter(q=>q.b!=e.a&&f(q)&&this.ok(q));if(!L.length)return null;const A=this.P[e.a],B=this.P[e.b],h=Math.atan2(B[1]-A[1],B[0]-A[0]);return L.map(q=>{const C=this.P[q.b];let d=Math.atan2(C[1]-B[1],C[0]-B[0])-h;d=Math.abs(Math.atan2(Math.sin(d),Math.cos(d)));return[R()*1.6+d*.75+(q.y.n==e.y.n?0:.25),q]}).sort((a,b)=>a[0]-b[0])[0][1]}
  at(e,s,off,o){const A=this.P[e.a],B=this.P[e.b],ux=(B[0]-A[0])/e.L,uz=(B[1]-A[1])/e.L;o.tx=A[0]+ux*s-uz*off;o.tz=A[1]+uz*s+ux*off}
  drive(o,dt,f,off,kill){o.s+=o.v*dt;while(o.s>o.e.L){const n=this.next(o.e,f);if(!n){o.on=0;return}o.s-=o.e.L;o.e=n}const la=o.la||3;let e=o.e,s=o.s+la;if(s>e.L){o.n=o.n&&o.ne==o.e?o.n:(o.ne=o.e,this.next(o.e,f));if(o.n){s-=e.L;e=o.n}else s=e.L}
    this.at(e,Math.min(s,e.L),off(e),o);const d=Math.atan2(-(o.tz-o.z),o.tx-o.x),D=Math.hypot(o.tx-o.x,o.tz-o.z);let q=d-o.a;q=Math.atan2(Math.sin(q),Math.cos(q));o.dq=q;o.a+=Math.max(-1.6*dt,Math.min(1.6*dt,q*Math.min(1,dt*4)))*(.4+Math.min(1.6,o.v*.4));if(D>la*3){o.on=0;return}const k=D/la;o.x+=Math.cos(o.a)*o.v*dt*Math.min(1.3,k);o.z-=Math.sin(o.a)*o.v*dt*Math.min(1.3,k);if(Math.hypot(o.x-this.px,o.z-this.pz)>kill)o.on=0}
  spawn(o,f,off,r0,r1){const p=this.pick(f,r0,r1);if(!p)return;let[e,s]=p;if(!this.ok(e))return;o.e=e;o.s=s;o.n=null;this.at(e,s,off(e),o);o.x=o.tx;o.z=o.tz;const A=this.P[e.a],B=this.P[e.b];o.a=Math.atan2(-(B[1]-A[1]),B[0]-A[0]);if(this.w.solid(o.x,o.z))return;o.on=1;o.y=this.w.ht(o.x,o.z)}
  // ---- pedestrians
  people(scene){const N=this.NP=210,K=Pp.KIND.length,pk=l=>l[R()*l.length|0];this.pm=Pp.KIND.map((k,i)=>{const n=Math.ceil((N-i)/K),m=Pp.instanced(Pp.person(i),n,scene);
      const J=[[0x23282e,0x2b3648,0x4e5343,0x5d2f2c,0x6f6858,0x1d1e20,0x3c4a50,0x8a6a42],[0xbfbcb3,0x2f3c4e,0x6e7f86,0x7c4238,0x55604c,0x8d8a84,0x26282b,0xa98d5a],[0x2a2c30,0x6e5c46,0x3a3f46,0x8b7c66,0x1f2226,0x4b5046],[0x394a5e,0x6a3b40,0x5c6650,0xa39a88,0x26282c,0xa67f3e,0x74808a],[0x8f7757,0x2b2d31,0x5b6068,0x6c3a3a,0xb3a793,0x3d4a42],[0x35425a,0x6b3038,0x3f5548,0x8a8f98,0x232428,0x94705a]][i],
        T=k.bare?[0x1e1e22,0x1e1e22,0x2a2730,0,0]:[0x2a3341,0x36465c,0x212327,0x5e5646,0x46494e,0x53657a],S=[0xdcae90,0xd29c7c,0xe6c0a6,0x8a5b40,0xb98262,0xdcae90,0xe2b79c],H=[0x3a291d,0x17110e,0xa8854f,0x6b432b,0x8f8a84,0x503926,0xc0a06a],A=[0xb9b3a6,0x6e2c2e,0x39495a,0x8c7a4c,0x4d5648,0x7f8488],B=[0x23262b,0x4a3424,0x3a4a44,0x6c5238,0x7c7f82],F=[0x1f1d1c,0xbab7b0,0x4a3323,0x26282b,0x8f8b84];
      for(let j=0;j<n;j++){const s=pk(S),l=pk(T)||s,bag=R()<(k.bag=='tote'?.3:k.bag=='cross'?.65:.5),hat=R()<(i==4?.4:.45),boot=k.fem?R()<.45:R()<.12;m.ca.setXYZW(j,pk(J),l,s,s==0x8a5b40||s==0xb98262?pk([0x17110e,0x1f1713,0x3a291d]):pk(H));m.cb.setXYZW(j,pk(A),boot?pk([0x1c1a19,0x3d2a1e,0x26231f]):pk(F),k.bag=='tote'?pk([0xd6d0c2,0x8a6e4a,0x2c3e50,0xa8a59c]):pk(B),k.top+8*(!k.fem&&R()<.55?1+(R()*2.4|0):0)+32*(bag?{back:1,cross:2,tote:0}[k.bag]:0)+128*boot+256*(R()*3|0)+1024*(k.fem?1:0));m.jH.setXYZW(j,0,0,k.fem||hat?(hat?2:1):R()<.6?1:0,bag?3:0)}return m});
    this.ped=[...Array(N)].map((_,i)=>{const f=i%K,h=Pp.KIND[f].fem?.9+R()*.075:.955+R()*.085,bag=this.pm[f].jH.getW((i-f)/K)>0;return{on:0,f,i:(i-f)/K,ph:R(),h,off:0,sw:.85+R()*.35,bg:bag&&Pp.KIND[f].bag=='tote'?.35:1,t0:R()*60,st:0}})}
  // joint angles of one person: rolling steps when walking, small shifts of weight when standing
  gait(q,m){const A=this.fa??=[0,0,0],B=this.fb??=[0,0,0],a=this.ja??=[0,0,0],b=this.jb??=[0,0,0],t=U.time.value+q.t0,w=Math.min(1,q.v/.7),L=q.L||1.2,i=q.i;Pp.step(q.ph,L,A);Pp.step(q.ph+.5,L,B);
    if(w<1){const s=1-w,l=.5+.5*Math.sin(t*.35);A[0]=A[0]*w+s*.03;B[0]=B[0]*w-s*.025;A[1]=A[1]*w+s*.085;B[1]=B[1]*w+s*.085;A[2]*=w;B[2]*=w;q.bend=s*(.001+.004*l)}else q.bend=0;
    const h=Math.min(.926-.003*w+.006*Math.cos(q.ph*12.566-1.2)*w,Pp.reach(A),Pp.reach(B))-q.bend;Pp.bend(A,h,a);Pp.bend(B,h,b);const c=Math.cos(q.ph*6.2832-.35),sw=.34*q.sw*w*L/1.2,g=q.st?Math.max(0,Math.sin(t*.23))*Math.max(0,Math.sin(t*1.9+Math.sin(t))*.5+.5):0,e=.2+.12*w;
    m.jA.setXYZW(i,a[0],a[1],a[2],-c*sw*q.bg-.02+g*.35);m.jB.setXYZW(i,b[0],b[1],b[2],c*sw-.02);m.jC.setXYZW(i,(q.bg<1?.1:e)+Math.max(0,-c)*.22*w*q.bg+g*1.2,(q.st?e+.1:e)+Math.max(0,c)*.22*w,c*.07*w,h-Pp.HIP);
    m.jH.setX(i,-.03-g*.05+(q.st?.05*Math.sin(t*.8):0));m.jH.setY(i,(q.st?.16:.12)*Math.sin(t*.31)-c*.05*w)}
  // ---- trams and trains
  chain(kind){const W=this.w.w.rails;{const L=W.filter(r=>r.k==kind&&r.p.length>1).map(r=>r.p),out=[],used=new Set;const len=p=>p.reduce((s,q,i)=>i?s+Math.hypot(q[0]-p[i-1][0],q[1]-p[i-1][1]):0,0);
      const ord=L.map((p,i)=>[len(p),i]).sort((a,b)=>b[0]-a[0]);for(const[,i]of ord){if(used.has(i))continue;used.add(i);let c=[...L[i]];for(let side=0;side<2;side++){for(;;){const e=c[c.length-1],b=c[c.length-2],h=Math.atan2(e[1]-b[1],e[0]-b[0]);let best=null;L.forEach((p,j)=>{if(used.has(j))return;for(const q of[p,[...p].reverse()]){if(Math.hypot(q[0][0]-e[0],q[0][1]-e[1])>1)continue;let d=Math.atan2(q[1][1]-q[0][1],q[1][0]-q[0][0])-h;d=Math.abs(Math.atan2(Math.sin(d),Math.cos(d)));if(d<.5&&(!best||d<best[0]))best=[d,j,q]}});if(!best)break;used.add(best[1]);c.push(...best[2].slice(1))}c.reverse()}const l=len(c);if(l>600)out.push({p:c,l})}return out}}
  onchain(c,s,o){s=((s%c.l)+c.l)%c.l;const a=c.a;let i=0,j=a.length-1;while(j-i>1){const m=i+j>>1;a[m]<=s?i=m:j=m}const k=(s-a[i])/(a[j]-a[i]||1);o.x=c.p[i][0]+(c.p[j][0]-c.p[i][0])*k;o.z=c.p[i][1]+(c.p[j][1]-c.p[i][1])*k;return o}
  // ---- per frame
  update(dt,p,dens){this.px=p.x;this.pz=p.z;if(p.kind=='heli'&&p.alt>3.5)p={...p,x:1e5,z:1e5,v:0};const d=this.D??=new THREE.Object3D(),w=this.w,t=U.time.value;
    const pf=[Math.cos(p.a),-Math.sin(p.a)];
    this.traf.update(dt,p);
    // pedestrians
    const PF=e=>({pedestrian:1,footway:1,path:1}[e.y.h])||e.d&&e.y.h!='secondary',po=q=>e=>e.d?q.sd*(e.y.w/2+1.25+(e.y.cl||e.y.cr?2:0)):q.off*Math.min(1,e.y.w/5),n=this.NP*dens,sb=this.ped.filter(q=>q.on&&q.st);
    for(let i=0;i<this.NP;i++){const q=this.ped[i],m=this.pm[q.f];if(!q.on&&i<n&&R()<.2){q.off=(R()-.5)*3.4;q.sd=R()<.5?1:-1;q.st=0;this.spawn(q,e=>PF(e)&&(e.y.h=='pedestrian'||R()<.35),po(q),p.boot?4:38,150);q.v=q.v0=.95+R()*.42;q.la=1.6;
        const o=this.ped[i+1];if(q.on&&i+1<n&&!o.on&&q.e.y.h=='pedestrian'&&q.e.y.w>4&&R()<.3){ // two people stopping to talk, at the side of the street
          this.at(q.e,q.s,q.sd*q.e.y.w*.3,q);const a=R()*6.28,r=.42+R()*.08,X=q.tx,Z=q.tz,ok=[1,-1].every(k=>!w.solid(X+Math.cos(a)*r*k*1.6,Z-Math.sin(a)*r*k*1.6));if(ok){for(const[u,k]of[[q,1],[o,-1]]){u.on=u.st=1;u.v=u.v0=0;u.x=X-Math.cos(a)*r*k;u.z=Z+Math.sin(a)*r*k;u.a=a+(k<0?Math.PI:0)+(R()-.5)*.5}}}}
      if(q.on&&q.st){if(Math.hypot(q.x-this.px,q.z-this.pz)>165)q.on=0}
      else if(q.on){const dx=q.x-p.x,dz=q.z-p.z,D=Math.hypot(dx,dz);let tv=q.v0;if(D<5&&Math.abs(p.v)>.5){const s=dx*pf[1]-dz*pf[0];if(dx*pf[0]+dz*pf[1]>-.5&&Math.abs(s)<1.5){const k=dt*1.9*Math.sign(s||1),X=q.x+pf[1]*k,Z=q.z-pf[0]*k;if(!w.solid(X,Z)){q.x=X;q.z=Z}}}for(const o of sb){const X=q.x-o.x,Z=q.z-o.z,D=Math.hypot(X,Z);if(D<1&&D>.01){const k=dt*1.4*(1.1-D)/D,sx=-Z,sz=X,g=sx*Math.cos(q.a)-sz*Math.sin(q.a)>0?1:-1,nx=q.x+(X+sx*g*.6)*k,nz=q.z+(Z+sz*g*.6)*k;if(!w.solid(nx,nz)){q.x=nx;q.z=nz}}}q.v+=(tv-q.v)*dt*3;
        const ox=q.x,oz=q.z;this.drive(q,dt,PF,po(q),165);if(w.solid(q.x,q.z)){if(w.solid(ox,oz)){q.bad=(q.bad||0)+dt;if(q.bad>.8)q.on=q.bad=0}else{q.x=ox;q.z=oz;q.off*=.9;q.bad=(q.bad||0)+dt;if(q.bad>2)q.on=q.bad=0}}
        // the phase follows the distance really covered, so feet do not slide
        const mv=(q.x-ox)*Math.cos(q.a)-(q.z-oz)*Math.sin(q.a);q.L=.52+.48*q.v;q.ph+=mv/(q.L*q.h)}
      if(q.on){d.position.set(q.x,w.gy(q.x,q.z),q.z);d.rotation.set(0,q.a,0);d.scale.setScalar(q.h);this.gait(q,m)}else d.scale.setScalar(0);d.updateMatrix();m.setMatrixAt(q.i,d.matrix)}
    for(const m of this.pm){m.instanceMatrix.needsUpdate=true;for(const k of['jA','jB','jC','jH'])m[k].needsUpdate=true}
    // cyclists
    const CF=e=>e.y.h=='cycleway'||e.d||e.y.h=='pedestrian'&&R()<.3,co=e=>e.d?(e.y.cl||e.y.cr?e.y.w/2+1:Math.max(.9,e.y.w/2-.8)):Math.min(.7,e.y.w/4);
    this.cyc.forEach((q,i)=>{if(!q.on&&R()<.08){this.spawn(q,e=>CF(e)&&(e.y.h=='cycleway'||e.y.cl||e.y.cr||R()<.3),co,p.boot?14:60,190);q.v=q.v0=4+R()*2.4;q.la=2.6;q.lean=q.pitch=q.roll=0;q.ped=R()*6;q.st=0}
      if(q.on){let tv=q.v0*(1-Math.min(.5,Math.abs(q.dq||0)));const fx=Math.cos(q.a),fz=-Math.sin(q.a);for(const o of[p,...this.cyc])if(o!==q&&(o===p||o.on)){const dx=o.x-q.x,dz=o.z-q.z,f=dx*fx+dz*fz;if(f>0&&f<5&&Math.abs(-dx*fz+dz*fx)<.9)tv=Math.min(tv,Math.max(0,f-2))}q.v+=(tv-q.v)*dt*2;const a0=q.a;this.drive(q,dt,CF,co,210);const yr=Math.atan2(Math.sin(q.a-a0),Math.cos(q.a-a0))/Math.max(dt,1e-3);q.st+=(Math.max(-.4,Math.min(.4,Math.atan(yr*1.1/Math.max(q.v,1))))-q.st)*dt*6;q.lean+=(Math.atan(q.v*yr/9.8)*.7-q.lean)*dt*5;q.roll+=q.v*dt/.34;q.ped+=q.v*dt*1.15;q.y=w.gy(q.x,q.z);if(w.solid(q.x,q.z)){q.bad=(q.bad||0)+dt;if(q.bad>.5)q.on=q.bad=0}else q.bad=0;q.wait=q.v<.4?(q.wait||0)+dt:0;if(q.wait>12)q.on=0}
      if(q.on)this.r.pose(i+1,q,false);else this.r.hide(i+1)});
    this.r.flush()}
  hitPlayer(p){if(p.kind=='heli')return null; // soft collisions with people and vehicles
    {const h=this.traf.hit(p);if(h)return h}
    for(const q of this.ped)if(q.on){const dx=p.x-q.x,dz=p.z-q.z,D=Math.hypot(dx,dz);if(D<.5)return[dx/D||1,dz/D||0]}
    return null}
}
