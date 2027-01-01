// Traffic, trams, trains, pedestrians and other cyclists, kept around the player
import * as THREE from 'three';
import {Traffic} from './traffic.js';
import * as Fk from './folk.js';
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
  spawn(o,f,off,r0,r1){const p=this.pick(f,r0,r1);if(!p)return;let[e,s]=p;if(!this.ok(e))return;o.e=e;o.s=s;o.n=null;this.at(e,s,off(e),o);o.x=o.tx;o.z=o.tz;const A=this.P[e.a],B=this.P[e.b];o.a=Math.atan2(-(B[1]-A[1]),B[0]-A[0]);const y=e.y.u?-99:undefined;if(this.w.solid(o.x,o.z,y))return;o.on=1;o.y=this.w.ht(o.x,o.z,y)}
  // ---- pedestrians
  people(scene){const N=this.NP=210,F=Fk.F,K=F.order.length;this.T3=new THREE.Matrix4;
    this.ped=[...Array(N)].map((_,i)=>{const A=F.order[i%K],q={on:0,A,f:A.k,i:Fk.slot(A),ph:R(),off:0,t0:R()*60,st:0,yw:0,cf:9,c:-1,h:A.kid?.82+R()*.24:A.fem?.93+R()*.07:.955+R()*.065},r=R();q.old=A.n=='male_adult_03'||A.n=='male_adult_14'&&R()<.5||A.n=='business_female_02'&&R()<.5;
      q.wc=q.old?2+(r<.4):r<.38?0:r<.76?1:r<.88?2:3;q.sp=.93+R()*.18;const kb=A.n=='female_adult_06'?0:A.kid?.4:.3,bag=i%K>25?0:R()<kb?1:0;if(bag)q.back=Fk.item('back',[0x23262b,0x2f3d52,0x4a3a2c,0x5b2f2f,0x3f4a3c,0x7c7f82][R()*6|0]);else if(!A.kid&&R()<.2)q.tote=Fk.item('tote',[0xd6d0c2,0x8a6e4a,0x2c3e50,0xa8a59c][R()*4|0]);Fk.dress(A,A.m,q.i,{bag:q.back?1:!q.tote&&R()<.25?2:0});return q});
    for(let i=0;i<N;i+=29){const q=this.ped[i];if(q.A.kid||q.tote||q.back)continue;const it=Fk.item('pram',[0x23272e,0x394a5e,0x5c5a52][R()*3|0]);if(it){q.pram=it;q.P=new Fk.Pose(q.A)}}
    this.dogs=[...Array(6)].map((_,k)=>{const A=F.by.dog,i=Fk.slot(A);A.m.jB.setXYZW(i,A.k*Fk.W1,0,0,-1);return{A,i,ph:R(),l:Fk.item('leash',[0x7c2b2b,0x22252b,0x2f5a7a][k%3])}});let k=0;for(let i=7;i<N&&k<6;i+=31){const q=this.ped[i];if(!q.A.kid&&!q.pram&&!q.tote)q.dog=this.dogs[k++]}}
  // pose of one person: a row of the ready poses for the step or the moment, a soft change between two kinds, and the head turned to what goes by
  gait(q,m,p){const A=q.A,F=Fk.F,CL=Fk.CL,t=U.time.value+q.t0;let c,u;
    if(q.st==1)c=(Math.floor((t-q.t0+q.pt)/9)^q.ro)&1?CL.talk:CL.listen;else if(q.st)c=q.st==2?CL.phone:q.st==4?CL.sit:Math.floor(t/11)%3?CL.idle:CL.look;else c=q.wc||0;
    if(c!=q.c){q.cp=q.c;q.c=c;q.cf=q.c<0||q.cp<0||q.cp===undefined?9:0;if(!q.on0)q.cf=9}q.on0=1;const S=A.cs[c],at=S=>{const w=S.str>.05?q.ph:t/S.dur;return(w-Math.floor(w))*S.k};u=at(S);let a=Math.floor(u)%S.k,r0=S.row+a,r1=S.row+(a+1)%S.k,mx=u-Math.floor(u);
    if(q.cf<.5){q.cf+=this.dt||.016;const O=A.cs[q.cp];r1=O.row+Math.floor(at(O))%O.k;mx=Math.max(0,1-q.cf/.5);mx=mx*mx*(3-2*mx)}
    if(q.mixW!==undefined){const O=A.cs[q.mixC];r1=O.row+Math.floor(at(O))%O.k;mx=1-q.mixW}
    let y=q.st==2?0:.28*Math.sin(t*.37)*Math.max(0,Math.sin(t*.91));if(p&&q.st!=2&&q.sp>.97){const dx=p.x-q.x,dz=p.z-q.z,D=Math.hypot(dx,dz);if(D<11&&D>.3){let e=Math.atan2(-dz,dx)-q.a;e=Math.atan2(Math.sin(e),Math.cos(e));if(Math.abs(e)<1.5)y=Math.max(-.95,Math.min(.95,e))*(q.st==1?.6:.85)}}q.yw+=(y-q.yw)*Math.min(1,(this.dt||.016)*3.5);
    m.jA.setXYZW(q.i,r0,r1,mx,q.yw);q.r0=r0}
  // bags, phone, pram, dog and lead: they hang on the bones of the person
  wear(q,M){const A=q.A,F=Fk.F,L=this.L4??=new THREE.Matrix4,near=q.on&&Math.hypot(q.x-this.px,q.z-this.pz)<120,rp=A.rp;
    if(q.back)if(near)Fk.onBone(q.back,M,A,q.r0,3,L.makeTranslation(A.back+.012,rp[3].y-.035,0).scale(this.v3.setScalar(A.h/1.8)));else Fk.hide(q.back);
    if(q.tote)if(near&&!q.st){const b=Fk.HAND+Fk.SIDE,G=A.grip[1];this.hang(q.tote,M,A,q.r0,b,G)}else Fk.hide(q.tote);
    const ph=q.on&&q.st==2;if(ph&&!q.fone&&near)q.fone=this.fones?.pop()||Fk.item('phone',0xffffff);if(q.fone){if(ph&&near){const G=A.grip[1];Fk.onBone(q.fone,M,A,q.r0,Fk.HAND+Fk.SIDE,L.makeRotationFromQuaternion(q.fq??=new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(G[3],G[4],G[5]),1.2)).setPosition(G[0],G[1],G[2]))}else{Fk.hide(q.fone);(this.fones??=[]).push(q.fone);q.fone=null}}
    if(q.pram){if(near&&!q.st){q.pram.o.setMatrixAt(q.pram.i,this.T3.copy(M).multiply(L.makeTranslation(.98,0,0).scale(this.v3.setScalar(1))));const P=q.P,V=THREE.Vector3;P.from(q.r0);for(const s of[0,1]){const z=s?.14:-.14;P.hold(s,(this.va??=new V).set(.36/q.h,.985/q.h,z/q.h),(this.vb??=new V).set(0,0,s?-1:1),(this.vc??=new V).set(-.6,-.7,z*3))}P.done();A.m.jB.setX(q.i,-1);A.m.jA.setX(q.i,P.row)}else{Fk.hide(q.pram);A.m.jB.setX(q.i,A.k*Fk.W1)}}
    if(q.dog){const d=q.dog,D=d.A,on=near&&!(q.st==4);if(on){const s=.55,x=q.x+Math.cos(q.a)*.55+Math.sin(q.a)*s,z=q.z-Math.sin(q.a)*.55+Math.cos(q.a)*s,y=this.w.gy(x,z,q.y),S=D.cs[q.st?1:0];if(q.st)d.ph=U.time.value/4;const u=(d.ph-Math.floor(d.ph))*S.k,a=Math.floor(u)%S.k;D.m.jA.setXYZW(d.i,S.row+a,S.row+(a+1)%S.k,u%1,.5*Math.sin(U.time.value*.5+q.t0)*(q.st?1:.5));const k=this.T3.makeRotationY(q.a).setPosition(x,y,z);D.m.setMatrixAt(d.i,k);
        const b=this.vd??=new THREE.Vector3,h=this.ve??=new THREE.Vector3,G=A.grip[1];this.point(A,q.r0,Fk.HAND+Fk.SIDE,G,h).applyMatrix4(M);b.set(D.rp[4].x+.02,D.rp[4].y+.09,0).applyMatrix4(k);const len=b.distanceTo(h);b.sub(h);const qq=new THREE.Quaternion().setFromUnitVectors(this.up0,b.clone().normalize());d.l.o.setMatrixAt(d.l.i,this.T3.compose(h.addScaledVector(b,.5),qq,this.v3.set(1,len,1)))}
      else{D.m.instanceMatrix.array.fill(0,d.i*16,d.i*16+16);Fk.hide(d.l)}}}
  point(A,r,b,G,o){const F=Fk.F,D=F.D,k=(r*F.w+A.k*Fk.W1)*4+b*12;return o.set(D[k]*G[0]+D[k+1]*G[1]+D[k+2]*G[2]+D[k+3],D[k+4]*G[0]+D[k+5]*G[1]+D[k+6]*G[2]+D[k+7],D[k+8]*G[0]+D[k+9]*G[1]+D[k+10]*G[2]+D[k+11])}
  hang(it,M,A,r,b,G){const h=this.point(A,r,b,G,this.ve??=new THREE.Vector3);it.o.setMatrixAt(it.i,this.T3.copy(M).multiply((this.L4??=new THREE.Matrix4).makeTranslation(h.x,h.y,h.z+.02)))}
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
    this.dt=dt;this.v3??=new THREE.Vector3;this.up0??=new THREE.Vector3(0,1,0);const near=(q,i,r)=>{for(let j=i%27;j<this.NP;j++){const o=this.ped[j];if(o!==q&&o.on&&o.f==q.f&&Math.abs(o.x-q.x)+Math.abs(o.z-q.z)<r)return 1}return 0},bn=this.bn??=[];if(!((this.bt=(this.bt||0)+1)%90))this.bn=(w.w.props.bench||[]).filter(b=>!b.q&&Math.hypot(b[0]-p.x,b[2]-p.z)<140);
    for(let i=0;i<this.NP;i++){const q=this.ped[i],m=q.A.m;if(!q.on&&i<n&&R()<.2&&!(q.A.kid&&R()<.9)){q.off=(R()-.5)*3.4;q.sd=R()<.5?1:-1;q.st=0;q.ld=null;this.spawn(q,e=>PF(e)&&(e.y.h=='pedestrian'||R()<.35),po(q),p.boot?4:38,150);if(q.on&&near(q,i,16))q.on=0;const S=q.A.cs[q.wc];q.v=q.v0=S.str/S.dur*q.h*q.sp;q.la=1.6;
        const o=this.ped[i+1],ps=q.on&&q.e.y.h=='pedestrian'&&q.e.y.w>4,r=R();if(q.on&&i+1<n&&!o.on&&ps&&r<.26&&!q.pram){ // two people stopping to talk, at the side of the street
          this.at(q.e,q.s,q.sd*q.e.y.w*.3,q);const a=R()*6.28,r=.5+R()*.1,X=q.tx,Z=q.tz,ok=[1,-1].every(k=>!w.solid(X+Math.cos(a)*r*k*1.6,Z-Math.sin(a)*r*k*1.6,q.y));if(ok){const pt=R()*9;for(const[u,k]of[[q,1],[o,-1]]){u.on=u.st=1;u.y=q.y;u.v=u.v0=0;u.ld=null;u.pt=pt;u.ro=k>0?1:0;u.x=X-Math.cos(a)*r*k;u.z=Z+Math.sin(a)*r*k;u.a=a+(k<0?Math.PI:0)+(R()-.5)*.4}}}
        else if(q.on&&ps&&r<.38&&!q.pram){this.at(q.e,q.s,q.sd*q.e.y.w*.34,q);if(!w.solid(q.tx,q.tz,q.y)){q.x=q.tx;q.z=q.tz;q.st=!q.A.kid&&R()<.55?2:3;q.v=q.v0=0;q.a+=q.sd*Math.PI/2*(R()<.7?1:-1)+(R()-.5)}}
        else if(q.on&&i+1<n&&!o.on&&!q.pram&&(o.A.kid?R()<.9:R()<.3)){Object.assign(o,{on:1,y:q.y,st:0,ld:q,e:q.e,s:q.s,n:null,la:1.6,v:q.v,v0:q.v0,off:q.off,sd:q.sd,x:q.x,z:q.z,a:q.a,sl:(R()<.5?-1:1)*(.62+R()*.1)*(q.dog?-1:1),wc:o.wc});if(q.dog)o.sl=-Math.abs(o.sl)}
        else if(!p.boot&&bn.length&&!q.A.kid&&!q.pram&&R()<.12){const b=bn[R()*bn.length|0];this.sitAt(q,b,n)}}
      if(!q.on0&&q.on)q.yw=0;if(!q.on)q.on0=0;
      if(q.on&&q.ld){const l=q.ld;if(!l.on||l.ld||l.st)q.ld=null;else{let k=q.sl,X,Z,t=0;for(;t<3;t++){X=l.x+Math.sin(l.a)*k-Math.cos(l.a)*.12*(t+1)*(t+1);Z=l.z+Math.cos(l.a)*k+Math.sin(l.a)*.12*(t+1)*(t+1);if(!w.solid(X,Z,q.y))break;k=t?0:-k*.6}const g=Math.min(1,dt*3.5),ox=q.x,oz=q.z;q.x+=(X-q.x)*g+(l.mx||0)*(1-g);q.z+=(Z-q.z)*g+(l.mz||0)*(1-g);q.a=l.a;q.e=l.e;q.s=l.s;q.n=null;q.off=l.off;q.sd=l.sd;q.v=q.v0=l.v;const S=q.A.cs[q.wc];q.ph+=((q.x-ox)*Math.cos(q.a)-(q.z-oz)*Math.sin(q.a))/(S.str*q.h)}}
      else if(q.on&&q.st){if(Math.hypot(q.x-this.px,q.z-this.pz)>165){q.on=0;if(q.bn)q.bn=q.bn.q=null}}
      else if(q.on){const dx=q.x-p.x,dz=q.z-p.z,D=Math.hypot(dx,dz);let tv=q.v0;if(D<5&&Math.abs(p.v)>.5){const s=dx*pf[1]-dz*pf[0];if(dx*pf[0]+dz*pf[1]>-.5&&Math.abs(s)<1.5){const k=dt*1.9*Math.sign(s||1),X=q.x+pf[1]*k,Z=q.z-pf[0]*k;if(!w.solid(X,Z,q.y)){q.x=X;q.z=Z}}}for(const o of sb){const X=q.x-o.x,Z=q.z-o.z,D=Math.hypot(X,Z);if(D<1&&D>.01){const k=dt*1.4*(1.1-D)/D,sx=-Z,sz=X,g=sx*Math.cos(q.a)-sz*Math.sin(q.a)>0?1:-1,nx=q.x+(X+sx*g*.6)*k,nz=q.z+(Z+sz*g*.6)*k;if(!w.solid(nx,nz,q.y)){q.x=nx;q.z=nz}}}q.v+=(tv-q.v)*dt*3;
        const ox=q.x,oz=q.z;this.drive(q,dt,PF,po(q),165);if(w.solid(q.x,q.z,q.y)){if(w.solid(ox,oz,q.y)){q.bad=(q.bad||0)+dt;if(q.bad>.8)q.on=q.bad=0}else{q.x=ox;q.z=oz;q.off*=.9;q.bad=(q.bad||0)+dt;if(q.bad>2)q.on=q.bad=0}}q.mx=q.x-ox;q.mz=q.z-oz;
        // the phase follows the distance really covered, so feet do not slide
        const mv=q.mx*Math.cos(q.a)-q.mz*Math.sin(q.a);q.ph+=mv/(q.A.cs[q.wc].str*q.h);if(q.dog)q.dog.ph+=mv/.62}
      if(q.on){d.position.set(q.x,q.y=w.gy(q.x,q.z,q.y),q.z);d.rotation.set(0,q.a,0);d.scale.setScalar(q.h);this.gait(q,m,p)}else d.scale.setScalar(0);d.updateMatrix();m.setMatrixAt(q.i,d.matrix);if(q.back||q.tote||q.fone||q.pram||q.dog||q.on&&q.st==2)this.wear(q,d.matrix)}
    // cyclists
    const CF=e=>e.y.h=='cycleway'||e.d||e.y.h=='pedestrian'&&R()<.3,co=e=>e.d?(e.y.cl||e.y.cr?e.y.w/2+1:Math.max(.9,e.y.w/2-.8)):Math.min(.7,e.y.w/4);
    this.cyc.forEach((q,i)=>{if(!q.on&&R()<.08){this.spawn(q,e=>CF(e)&&(e.y.h=='cycleway'||e.y.cl||e.y.cr||R()<.3),co,p.boot?14:60,190);q.v=q.v0=4+R()*2.4;q.la=2.6;q.lean=q.pitch=q.roll=0;q.ped=R()*6;q.st=0}
      if(q.on){let tv=q.v0*(1-Math.min(.5,Math.abs(q.dq||0)));const fx=Math.cos(q.a),fz=-Math.sin(q.a);for(const o of[p,...this.cyc])if(o!==q&&(o===p||o.on)){const dx=o.x-q.x,dz=o.z-q.z,f=dx*fx+dz*fz;if(f>0&&f<5&&Math.abs(-dx*fz+dz*fx)<.9)tv=Math.min(tv,Math.max(0,f-2))}q.v+=(tv-q.v)*dt*2;const a0=q.a;this.drive(q,dt,CF,co,210);const yr=Math.atan2(Math.sin(q.a-a0),Math.cos(q.a-a0))/Math.max(dt,1e-3);q.st+=(Math.max(-.4,Math.min(.4,Math.atan(yr*1.1/Math.max(q.v,1))))-q.st)*dt*6;q.lean+=(Math.atan(q.v*yr/9.8)*.7-q.lean)*dt*5;q.roll+=q.v*dt/.34;q.ped+=q.v*dt*1.15;q.y=w.gy(q.x,q.z,q.y);if(w.solid(q.x,q.z,q.y)){q.bad=(q.bad||0)+dt;if(q.bad>.5)q.on=q.bad=0}else q.bad=0;q.wait=q.v<.4?(q.wait||0)+dt:0;if(q.wait>12)q.on=0}
      if(q.on)this.r.pose(i+1,q,false);else this.r.hide(i+1)});
    this.r.flush()}
  // someone sitting on a free bench
  sitAt(q,b,n){if(b.q)return;const D=Math.hypot(b[0]-this.px,b[2]-this.pz);if(D>150||D<25)return;b.q=q;q.bn=b;const a=b[3],k=(R()<.5?-1:1)*.42;q.on=1;q.st=4;q.y=b[1];q.c=-1;q.v=q.v0=0;q.ld=null;q.a=a;q.x=b[0]+Math.sin(a)*k;q.z=b[2]+Math.cos(a)*k}
  hitPlayer(p){if(p.kind=='heli')return null; // soft collisions with people and vehicles
    {const h=this.traf.hit(p);if(h)return h}
    for(const q of this.ped)if(q.on){const dx=p.x-q.x,dz=p.z-q.z,D=Math.hypot(dx,dz);if(D<.5)return[dx/D||1,dz/D||0]}
    return null}
}
