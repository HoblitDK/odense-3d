// Trees, shrubs, hedges and grass. Trees are grown here in code: trunk, limbs and twigs reach for points spread through the measured crown,
// twigs carry pictures of real leaf shapes (tools/leaves.py). Far away a tree is a picture of itself, taken from six sides when the page starts.
import * as THREE from 'three';
import {PHONE,STEP} from './phone.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {U,tex,patchMat} from './materials.js';
// kinds, by the number in world.glz. cb: lowest branches (share of height), cr: crown radius at 14 m, a,b: outline, up: how steep the limbs are, sz: twig in metres, n: number of twig groups, tr: trunk radius
export const KIND=[
 {n:'maple',cb:.2,cr:4.7,a:.8,b:.55,up:.55,sz:1.12,N:175,tr:.2,bark:[1.05,.98,.88],gap:.27},
 {n:'lime',cb:.17,cr:4.2,a:.62,b:.62,up:.7,sz:1.06,N:190,tr:.21,bark:[1,.95,.86],gap:.24},
 {n:'birch',cb:.2,cr:3.1,a:.7,b:.8,up:.9,sz:.98,N:155,tr:.13,bark:[2.5,2.4,2.25],gap:.34,lead:1,droop:1},
 {n:'spruce',cb:.06,cr:2.9,sz:1.25,tr:.17,bark:[1,.8,.66],fir:1},
 {n:'chest',cb:.17,cr:5,a:.72,b:.5,up:.5,sz:1.2,N:180,tr:.25,bark:[.95,.86,.78],gap:.26},
 {n:'beech',cb:.14,cr:5.1,a:.62,b:.55,up:.6,sz:1.06,N:185,tr:.24,bark:[1.35,1.33,1.28],gap:.24},
 {n:'plane',cb:.22,cr:5.1,a:.78,b:.55,up:.5,sz:1.2,N:175,tr:.24,bark:[1.6,1.5,1.25],gap:.3},
 {n:'oak',cb:.18,cr:5.4,a:.8,b:.5,up:.35,sz:1.05,N:195,tr:.27,bark:[.92,.86,.78],gap:.33},
 {n:'will',cb:.2,cr:5.2,a:.85,b:.5,up:.6,sz:1.35,N:130,tr:.26,bark:[1,.94,.8],gap:.35,hang:1},
 {n:'fruit',cb:.24,cr:5,a:.75,b:.5,up:.5,sz:.86,N:130,tr:.18,bark:[1,.84,.74],gap:.34,small:1},
 {n:'lime',cb:.42,cr:3.1,a:.9,b:.42,up:.9,sz:.8,N:120,tr:.2,bark:[1,.95,.86],gap:.12,small:1,poll:1}];
const rnd=s=>()=>(s=(s*16807)%2147483647)/2147483647,V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z);
const hs=(x,y,z)=>{const h=Math.sin(x*127.1+y*311.7+z*74.7)*43758.5453;return h-Math.floor(h)},ns=(x,y,z)=>{const i=Math.floor(x),j=Math.floor(y),k=Math.floor(z),f=t=>t*t*(3-2*t),a=f(x-i),b=f(y-j),c=f(z-k);let s=0;for(let q=0;q<8;q++){const u=q&1,v=q>>1&1,w=q>>2;s+=hs(i+u,j+v,k+w)*(u?a:1-a)*(v?b:1-b)*(w?c:1-c)}return s};
class Buf{constructor(){this.p=[];this.n=[];this.u=[];this.c=[];this.i=[]}
  v(p,n,u,v,c,c2=c,c3=c){this.p.push(p.x,p.y,p.z);this.n.push(n.x,n.y,n.z);this.u.push(u,v);this.c.push(c,c2,c3);return this.p.length/3-1}
  geo(){const g=new THREE.BufferGeometry(),f=(k,a,s)=>g.setAttribute(k,new THREE.Float32BufferAttribute(a,s));f('position',this.p,3);f('normal',this.n,3);f('uv',this.u,2);f('color',this.c,3);g.setIndex(this.i);return g}}
// one tree: {H, cr, leaf:[near,mid], wood:[near,mid]}
export function grow(k,big,seed){
  const K=KIND[k],R=rnd(seed*9301+k*77+(big?13:1)),H=big?14:6.5,f=H/14,cr=K.cr*(big?1:f*(K.small?1:1.06)),sz=K.sz*(big?.9:.7),cb=(big?K.cb:Math.max(K.cb,.3))*H,T=[];
  const P=[V(0,-.25,0)],par=[-1],len=[0],tip=[];const add=(p,a)=>{P.push(p);par.push(a);len.push(len[a]+p.distanceTo(P[a]));return P.length-1};
  const rim=y=>{const t=(y-cb)/(H-cb);return t<=0||t>=1?0:cr*Math.sin(Math.PI*Math.min(1,t**K.a*.93+.05))**K.b};
  if(K.fir){let a=0;for(let y=.5;y<H-.3;y+=.5)a=add(V(Math.sin(y)*.03,y,0),a);const st=P.length;for(let i=2;i<st;i++){const y=P[i].y,t=y/H;if(t<.08)continue;const n=Math.round(6.5-3*t),L=(1-t)**.85*cr+.15,o=R()*6;for(let j=0;j<n;j++){const A=o+j*6.283/n+R()*.5,l=L*(.8+.3*R()),m=add(V(Math.cos(A)*l*.5,y+l*.02,Math.sin(A)*l*.5),i);tip.push(add(V(Math.cos(A)*l,y-l*.16,Math.sin(A)*l),m))}}tip.push(st-1)}
  else{
    const wob=R()*6,top=K.lead?H*.9:cb+(H-cb)*(K.poll?.05:.42);let a=0;for(let y=.45;y<top;y+=.55)a=add(V(Math.sin(y*.5+wob)*.05*f*(1+y*.06),y,Math.cos(y*.4+wob)*.05*f*(1+y*.06)),a);
    const N=Math.round(K.N*(big?1:.48)),md=Math.cbrt(4.2*cr*cr*(H-cb)*.5/N)*.72;
    for(let q=0;q<N*40&&T.length<N;q++){const y=cb+R()*(H-cb),A=R()*6.283,rr=Math.sqrt(R()),m=rim(y)*(.84+.3*ns(Math.cos(A)*1.3+seed,y/cr*1.4,Math.sin(A)*1.3+4));const r=m*rr,t=(y-cb)/(H-cb),d=Math.max(rr,Math.abs(t-.35)*1.45);if(d<.26||R()>.25+d*.8)continue;const p=V(Math.cos(A)*r,y,Math.sin(A)*r);if(ns(p.x*2.1/cr+seed*3,p.y*2.1/cr,p.z*2.1/cr+9)<K.gap)continue;if(T.some(o=>o.distanceToSquared(p)<md*md))continue;T.push(p)}
    const o=V(0,cb*.9,0);T.sort((p,q)=>p.distanceToSquared(o)-q.distanceToSquared(o));
    for(const t of T){let b=1,m=1e9;for(let i=1;i<P.length;i++){const p=P[i];if(p.y<cb*.72)continue;const d=p.distanceTo(t),dy=t.y-p.y;let c=d+.22*len[i]+Math.max(0,K.up*Math.hypot(t.x-p.x,t.z-p.z)-dy)*.55;if(c<m){const g=P[par[i]],l=p.distanceTo(g)||1,cs=((p.x-g.x)*(t.x-p.x)+(p.y-g.y)*(t.y-p.y)+(p.z-g.z)*(t.z-p.z))/(l*d+1e-6);c+=(1-cs)*.35;if(c<m){m=c;b=i}}}
      const p=P[b],g=P[par[b]],d=p.distanceTo(t),n=Math.max(1,Math.round(d/(.75*f**.5)));const s=p.clone().sub(g).normalize().multiplyScalar(d*.3).add(p);s.y+=d*.06;let a=b;for(let i=1;i<=n;i++){const u=i/n,w=1-u,q=V().addScaledVector(p,w*w).addScaledVector(s,2*u*w).addScaledVector(t,u*u);if(i<n)q.add(V(R()-.5,R()-.5,R()-.5).multiplyScalar(.13*f**.5));a=add(q,a)}tip.push(a)}}
  // thickness: every branch carries what hangs on it
  const n=P.length,r=new Float32Array(n),E=2.02;for(const t of tip)r[t]+=.011**E;const kid=Array.from({length:n},()=>[]);for(let i=n-1;i>0;i--){if(!r[i])r[i]=.011**E;r[par[i]]+=r[i];kid[par[i]].push(i)}for(let i=0;i<n;i++)r[i]**=1/E;const ks=.82*K.tr*f**(big?1:1.1)/r[1];for(let i=0;i<n;i++)r[i]*=i&&r[i]*ks<.02?Math.min(1,ks*1.2):ks;
  const wood=lod=>{const B=new Buf,t=V(),x=V(),y=V(),q=V(),nn=V();const ring=(i,dir,s,v,w)=>{t.copy(dir);x.set(1,0,0);if(Math.abs(t.x)>.9)x.set(0,0,1);x.addScaledVector(t,-x.dot(t)).normalize();y.crossVectors(t,x);const fl=P[i].y<.7&&par[i]<1?1:0,b0=B.p.length/3,rr=r[i]*w;for(let j=0;j<=s;j++){const A=j/s*6.2832,c=Math.cos(A),e=Math.sin(A),fk=i==0?1.5+.3*Math.cos(A*4+seed):i==1?1.12:1;nn.set(0,0,0).addScaledVector(x,c).addScaledVector(y,e);q.copy(P[i]).addScaledVector(nn,rr*fk);let g=(.8+.2*hs(i,j%s,k))*(P[i].y<cb?1:.82);const C=K.bark;let d=1;if(k==2&&r[i]>.03)d=hs(i*3,j%s,7)>.72||P[i].y<.9*f?.2+.3*hs(j,i,1):1;if(k==2&&r[i]<.035)d=.3;if(k==6&&hs(i,j%s,3)>.6)d=.66;B.v(q,nn,j/s*Math.max(1,Math.round(rr*9)),v,C[0]*g*d,C[1]*g*d,C[2]*g*d)}return b0};
    const mn=lod?.05*f:.019;const run=(i0,i1)=>{let a=i0,b=i1,v=len[a];const s=lod?(r[b]>.1?5:3):r[b]>.11*f?9:r[b]>.05?6:r[b]>.028?4:3;let d=P[b].clone().sub(P[a]).normalize(),o=ring(a,d,s,v*1.1,a==0?1:Math.min(1,r[b]/r[a]*1.15));for(;;){let m=-1;for(const c of kid[b])if(m<0||r[c]>r[m])m=c;for(const c of kid[b])if(c!=m&&r[c]>mn)run(b,c);const on=m>=0&&r[m]>mn,e=on?P[m].clone().sub(P[a]).normalize():d;const w=ring(b,e,s,len[b]*1.1,on?1:.5);for(let j=0;j<s;j++)B.i.push(o+j,o+j+1,w+j,w+j,o+j+1,w+j+1);if(!on)break;o=w;a=b;b=m;d=P[b].clone().sub(P[a]).normalize()}};run(0,1);return B.geo()};
  // twigs
  const C0=V(0,cb+(H-cb)*.42,0),hy=(H-cb)*.56,card=[],dir=V(),out=V(),q=V(),per=K.fir?2:big?7:6;
  const put=(p,o,sp,kk,drop)=>{out.set(p.x/cr,(p.y-C0.y)/hy,p.z/cr);const dd=Math.min(1,out.length());out.normalize();dir.copy(o).multiplyScalar(1-sp*.5).addScaledVector(out,.45).add(q.set(R()-.5,R()-.5,R()-.5).multiplyScalar(2*sp));dir.y+=drop;dir.normalize();const nl=V().copy(out).add(q.set(R()-.5,R()-.5,R()-.5).multiplyScalar(1.5));nl.y+=.5;nl.addScaledVector(dir,-nl.dot(dir)).normalize();
    const l=sz*(.82+.4*R())*kk,y01=(p.y-cb)/(H-cb);card.push({b:p.clone().addScaledVector(dir,-.16*l),d:dir.clone(),n:nl,l,w:l*(R()<.5?-1:1),ao:(.6+.4*dd**1.6)*(.78+.22*Math.min(1,y01*1.25))*(.9+.2*R())})};
  for(const t of tip){const p=P[t],o=p.clone().sub(P[par[t]]).normalize();
    if(K.fir){const l=Math.hypot(p.x,p.z);if(l<.05){for(let i=0;i<4;i++)put(p,V(Math.cos(i*1.57)*.4,1,Math.sin(i*1.57)*.4).normalize(),.05,.5,.2);continue}const m=P[par[t]];for(const[g,s]of[[1,1],[.72,1.05],[.42,1]]){if(l<.9&&g<.5)continue;const b=V().lerpVectors(P[par[par[t]]],p,g*.62);for(const u of[1,0]){put(b,o,.12,s*Math.min(1.1,.5+l*.34)*(u?1:.8),-.12);const c=card.at(-1);c.n.set(u?(R()-.5)*.9:-o.z,u?1:.25,u?(R()-.5)*.9:o.x);c.n.addScaledVector(c.d,-c.n.dot(c.d)).normalize()}}continue}
    if(K.hang){for(let i=0;i<3;i++)put(p,o,.5,.9,.1);if(Math.hypot(p.x,p.z)>cr*.45)for(let i=0;i<5;i++){const A=R()*6.28,b=V(p.x+Math.cos(A)*.35,p.y-.1,p.z+Math.sin(A)*.35);for(let j=0,m=2+R()*3|0;j<m&&b.y>1.3;j++){put(b,V(0,-1,0),.06,.85,-1.2);b.y-=sz*.66;b.x+=(R()-.5)*.1}}continue}
    for(let i=0;i<per;i++)put(p,o,.62,1,K.droop?-.35:.05);const g=par[t];if(g>0&&Math.hypot(P[g].x,P[g].z)>.5)put(P[g],o,.9,.9,0),put(P[g],o,.9,.8,0)}
  const leaf=(st,kk,bend)=>{const B=new Buf,s=V(),p=V(),n=V(),h=V();for(let i=0;i<card.length;i+=st){const c=card[i],l=c.l*kk,w=c.w*kk*.5;s.crossVectors(c.d,c.n).multiplyScalar(w);const rows=bend?3:2,b0=B.p.length/3;for(let j=0;j<rows;j++){const t=j/(rows-1);p.copy(c.b).addScaledVector(c.d,l*t).addScaledVector(c.n,bend?-.2*l*t*t:0);if(!bend)p.addScaledVector(c.n,-.1*l*t);for(const e of[-1,1]){const x=p.clone().addScaledVector(s,e);if(bend)x.addScaledVector(c.n,-.07*l);h.set(x.x/cr,(x.y-C0.y)/hy+.12,x.z/cr).normalize();n.copy(c.n).multiplyScalar(.5).addScaledVector(h,.75).normalize();B.v(x,n,(e+1)/2,t*.992+.004,c.ao)}}for(let j=0;j<rows-1;j++){const a=b0+j*2;B.i.push(a,a+1,a+2,a+2,a+1,a+3)}}return B.geo()};
  const big3=K.fir?2:3,g0=leaf(1,1,true),a=g0.attributes.position.array,hr=[];let top=0;for(let i=0;i<a.length;i+=3){top=Math.max(top,a[i+1]);hr.push(Math.hypot(a[i],a[i+2]))}hr.sort((p,q)=>p-q);return{H:top,cr:hr[hr.length*.96|0],r:hr.at(-1),k,leaf:[g0,leaf(big3,K.fir?1.3:1.62,false)],wood:[wood(0),wood(1)]}}
// ---------- materials ----------
export const TD={value:new THREE.Vector4(30,34,92,104)}; // near copy fades out between x and y, middle copy between z and w
const WIND=(fl)=>`#include <begin_vertex>
 {vec3 ip=vec3(0.);
 #ifdef USE_INSTANCING
 ip=instanceMatrix[3].xyz;
 #endif
 float ph=dot(ip.xz,vec2(.11,.17)),w=sin(uTime*.8+ph)*.6+sin(uTime*1.9+ph*2.3)*.3+.25;transformed.xz+=vec2(.9,.45)*w*min(transformed.y*transformed.y*.0008,.22);${fl?`transformed+=normal*(sin(uTime*2.6+position.x*2.1+position.y*1.3+ph)*.028+sin(uTime*5.1+position.z*4.)*.012)*uv.y*${fl.toFixed(2)};`:''}}`;
const FVS=`#include <project_vertex>
 {vec3 io=vec3(0.);
 #ifdef USE_INSTANCING
 io=instanceMatrix[3].xyz;
 #endif
 vFd=distance(io,cameraPosition);}`,IGN='fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715))))';
const FADE=l=>l==0?`if(${IGN}<smoothstep(uTD.x,uTD.y,vFd))discard;`:l==1?`{float q=${IGN};if(q>=smoothstep(uTD.x,uTD.y,vFd)||q<smoothstep(uTD.z,uTD.w,vFd))discard;}`:'';
// light that comes through the leaf: the sun behind it, already dimmed by the shadow map
export const THRU=`#include <lights_fragment_begin>
 #if NUM_DIR_LIGHTS>0
 {float bk=max(-dot(geometryNormal,directLight.direction),0.),vw=pow(max(dot(geometryViewDir,-directLight.direction),0.),5.);reflectedLight.directDiffuse+=directLight.color*diffuseColor.rgb*vec3(1.35,1.3,.42)*(bk*.2+vw*.38+.035);}
 #endif`;
const FLAT='vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;';
// leaves right in front of the camera give way, so a crown never hides the rider
export const NR={value:new THREE.Vector2(3.6,6)};const NEAR='{float nd=length(vViewPosition);if(nd<uNR.y&&fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))>smoothstep(uNR.x,uNR.y,nd))discard;}\n';
export function leafMat(map,lv,fl=1,px=512){const m=new THREE.MeshStandardMaterial({map,vertexColors:true,alphaTest:.4,side:2,roughness:.68,envMapIntensity:.8,alphaToCoverage:true});m.color.setRGB(1.3,1.3,1.3);
  return patchMat(m,{leaf:lv,vert:s=>s.replace('#include <common>','#include <common>\nuniform float uTime;varying float vFd;').replace('#include <begin_vertex>',WIND(fl)).replace('#include <project_vertex>',FVS),
    frag:f=>f.replace('#include <common>','#include <common>\nvarying float vFd;uniform vec4 uTD;uniform vec2 uNR;').replace('#include <clipping_planes_fragment>','#include <clipping_planes_fragment>\n'+FADE(lv)+(lv<2?NEAR:'')).replace('#include <alphatest_fragment>',`{vec2 a=dFdx(vMapUv)*${px}.,b=dFdy(vMapUv)*${px}.;diffuseColor.a*=1.+max(0.,.5*log2(max(dot(a,a),dot(b,b))))*.3;}\n#include <alphatest_fragment>`).replace('#include <normal_fragment_begin>',FLAT).replace('#include <lights_fragment_begin>',THRU),uni:{uTD:TD,uNR:NR}})}
function woodMat(lv){const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.95,map:tex('bark.jpg'),normalMap:tex('bark_n.jpg',false)});m.color.setRGB(1.5,1.5,1.5);m.normalScale.set(1.3,1.3);
  return patchMat(m,{wood:lv,uni:{uTD:TD,uNR:NR},vert:s=>s.replace('#include <common>','#include <common>\nuniform float uTime;varying float vFd;').replace('#include <begin_vertex>',WIND(0)).replace('#include <project_vertex>',FVS),frag:f=>f.replace('#include <common>','#include <common>\nvarying float vFd;uniform vec4 uTD;uniform vec2 uNR;').replace('#include <clipping_planes_fragment>','#include <clipping_planes_fragment>\n'+FADE(lv)+(lv<2?NEAR:''))})}
// ---------- all trees of the map ----------
const AZ=6,EL=[0,.72],PX=PHONE?STEP?32:64:128;
export class Grove{
  constructor(W,list){this.W=W;const var_=[],S=W.s,maps={},mp=n=>maps[n]??=tex(`twig_${n}.webp`,true,false);this.maps=maps;
    const need=(k,b,s)=>{const key=k*10+b*4+s;return(this.ix??={})[key]??=(var_.push({k,b,s,L:[]}),var_.length-1)};
    for(const p of list){const h=p[4]*10,K=KIND[p[5]]||KIND[0],big=!K.small&&h>9.2?1:0,r=hs(p[0],p[2],1),vi=need(p[5],big,(p[5]<2||p[5]==5)&&big&&r>.5?1:0);p.h=h*(.97+.06*hs(p[2],p[0],5));p.vi=vi;var_[vi].L.push(p)}
    this.v=var_;this.wm=[woodMat(0),woodMat(1)];const lm={},t0=performance.now();
    for(const v of var_){const g=v.g=grow(v.k,v.b,3+v.s*5),nm=KIND[v.k].n,M=lm[nm]??=[leafMat(mp(nm),0),leafMat(mp(nm),1)];v.map=mp(nm);
      const sz=p=>{const sy=p.h/g.H,c=p[6]?p[6]/2/g.cr:sy*(.92+.2*hs(p[0],p[2],3));return p.sz=[Math.min(Math.max(c,sy*.62),sy*1.45),sy]};v.L.forEach(sz);v.M=M;v.sz=sz;
      this.models(v,v.L)}
    this.ms=performance.now()-t0;this.far(list,S);
    this.bk=tex('bark.jpg');Promise.all([this.bk,...Object.values(maps)].map(t=>new Promise(a=>{const f=()=>t.image?.width||t.source.data?.width?a():setTimeout(f,30);f()}))).then(()=>this.bake(W.R))}
  size(p){this.v[p.vi].sz(p)}
  models(v,L){const g=v.g;const tint=(p,c)=>{const r=hs(p[0],p[2],2),q=hs(p[2],p[0],8);return c.setRGB(.84+.34*r,.9+.2*r-.04*q,.82+.3*q)};this.W.inst(L,[[g.leaf[1],v.M[1],tint],[g.wood[1],this.wm[1]]],TD0[3],{mid:[[TD0[1],[[g.leaf[0],v.M[0],tint],[g.wood[0],this.wm[0]]]]],band:1,sz:p=>p.sz,keep:45,scale:0})}
  setK(k){TD.value.set(TD0[0]*k,TD0[1]*k,TD0[2]*k,TD0[3]*k)}
  far(list,S,edge){const n=list.length,A=new Float32Array(n*4),B=new Float32Array(n*4),C=new Float32Array(n*3);list.forEach((p,i)=>{const r=hs(p[0],p[2],2),q=hs(p[2],p[0],8),a=Math.cos(p[3]),b=Math.sin(p[3]);A.set([p[0],p[1],p[2],p[3]],i*4);B.set([p.sz[0],p.sz[1],p.vi,hs(p[0],p[2],9)],i*4);C.set([.84+.34*r,.9+.2*r-.04*q,.82+.3*q],i*3)});
    const g=new THREE.InstancedBufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute([-1,-1,0,1,-1,0,1,1,0,-1,1,0],3));g.setAttribute('normal',new THREE.Float32BufferAttribute([0,1,0,0,1,0,0,1,0,0,1,0],3));g.setAttribute('uv',new THREE.Float32BufferAttribute([0,0,1,0,1,1,0,1],2));g.setIndex([0,1,2,0,2,3]);g.setAttribute('iA',new THREE.InstancedBufferAttribute(A,4));g.setAttribute('iB',new THREE.InstancedBufferAttribute(B,4));g.setAttribute('iC',new THREE.InstancedBufferAttribute(C,3));g.instanceCount=n;
    const cols=Math.ceil(Math.sqrt(this.v.length*AZ*EL.length)),rows=Math.ceil(this.v.length*AZ*EL.length/cols);if(!edge)this.grid=[cols,rows];const sz=this.v.map(v=>this.half(v.g));while(sz.length<40)sz.push(new THREE.Vector2(1,1));
    const mk=()=>new THREE.WebGLRenderTarget(cols*PX,rows*PX,{samples:PHONE?0:4,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter,magFilter:THREE.LinearFilter,anisotropy:4});if(!edge)this.rt=[mk(),mk()];
    const m=new THREE.MeshStandardMaterial({roughness:.9,envMapIntensity:.8,alphaTest:.38,alphaToCoverage:true,side:2});m.defines={USE_UV:''};
    patchMat(m,{far:1,uni:{uTD:edge?{value:new THREE.Vector4(0,0,-6,-5)}:TD,tC:{value:this.rt[0].texture},tN:{value:this.rt[1].texture},uGrid:{value:new THREE.Vector2(cols,rows)},uHs:{value:sz},uSunD:U.sunD},
      vert:s=>s.replace('#include <common>',`#include <common>
attribute vec4 iA,iB;attribute vec3 iC;uniform vec2 uGrid;uniform vec2 uHs[40];uniform vec3 uSunD;uniform vec4 uTD;varying vec3 vC;varying vec2 vT0,vT1,vRt;varying float vK,vFd;
vec2 cell(float f){return vec2(mod(f,uGrid.x),floor(f/uGrid.x));}`).replace('#include <begin_vertex>',`
 vec2 hf=uHs[int(iB.z+.5)];vec3 ce=iA.xyz+vec3(0.,hf.y*iB.y,0.),dv=cameraPosition-ce;float dh=length(dv.xz),el=atan(dv.y,dh);vFd=distance(iA.xyz,cameraPosition);
 vec3 rt=vec3(dv.z,0.,-dv.x)/max(dh,.01),up=vec3(0.,1.,0.);float hi=step(.38,el);if(hi>.5){vec3 w=normalize(dv);up=normalize(cross(w,rt));}
 float s=hf.x;vec3 transformed=ce+rt*position.x*s*iB.x+up*position.y*s*iB.y;if(vFd<uTD.z-1.||dh<.5)transformed=vec3(0.,-9999.,0.);
 float az=(atan(dv.x,dv.z)-iA.w)/6.2831853*${AZ}.;az=mod(az+${AZ*4}.,${AZ}.);float a0=floor(az),b=iB.z*${AZ*EL.length}.+hi*${AZ}.;vK=fract(az);vT0=(cell(b+a0)+uv)/uGrid;vT1=(cell(b+mod(a0+1.,${AZ}.))+uv)/uGrid;vRt=vec2(cos(iA.w),sin(iA.w));vC=iC;`)
       .replace('#include <shadowmap_vertex>','\n#if defined( USE_SHADOWMAP )\n worldPosition.xyz+=uSunD*hf.x*iB.y*1.05;\n#endif\n#include <shadowmap_vertex>'),
      frag:f=>f.replace('#include <common>',`#include <common>
uniform sampler2D tC,tN;uniform vec4 uTD;varying vec3 vC;varying vec2 vT0,vT1,vRt;varying float vK,vFd;`).replace('#include <map_fragment>',`float ig=${IGN};if(ig>=smoothstep(uTD.z,uTD.w,vFd))discard;vec2 tq=fract(ig*7.13+.37)<smoothstep(.2,.8,vK)?vT1:vT0;vec2 gx=dFdx(vT0),gy=dFdy(vT0);vec4 tc=textureGrad(tC,tq,gx,gy),tn=textureGrad(tN,tq,gx,gy);diffuseColor=vec4(tc.rgb*tc.rgb*vC*1.3,min(1.,tc.a*1.25));`)
       .replace('#include <normal_fragment_begin>',`vec3 nl=tn.rgb*2.-1.;nl=vec3(nl.x*vRt.x+nl.z*vRt.y,nl.y,-nl.x*vRt.y+nl.z*vRt.x);vec3 normal=normalize((viewMatrix*vec4(nl,0.)).xyz);vec3 nonPerturbedNormal=normal;float faceDirection=1.;`).replace('#include <lights_fragment_begin>',THRU)});
    const o=new THREE.Mesh(g,m);o.frustumCulled=false;o.receiveShadow=!edge;o.castShadow=false;o.visible=!!this.baked;S.add(o);(this.pics??=[]).push(o);if(!edge&&!this.m)this.m=o;return o}
  // trees beyond the detailed map: the same kinds, close ones as real models, the others only as pictures. t: [x,y,z,turn,height in metres]
  beyond(near,far,S){const big=this.v.map((v,i)=>i).filter(i=>!KIND[this.v[i].k].small&&this.v[i].b),low=this.v.map((v,i)=>i).filter(i=>!this.v[i].b),all=this.v.map((v,i)=>i),pick=p=>{const L=p.h>9.2&&big.length?big:low.length?low:all;return L[Math.floor(hs(p[0],p[2],6)*L.length*.999)]};
    for(const L of[near,far])for(const p of L){p.h=p[4];p.vi=pick(p);this.size(p)}if(far.length)this.far(far,S,1);if(!near.length)return;const by=this.v.map(()=>[]);for(const p of near)by[p.vi].push(p);this.far(near,S);
    this.v.forEach((v,i)=>by[i].length&&this.models(v,by[i]))}
  half(g){return new THREE.Vector2(Math.max(g.H/2,g.r)*1.05+.15,g.H/2)}
  // take the pictures
  bake(R){if(!R)return;const t0=performance.now(),S=new THREE.Scene(),cam=new THREE.OrthographicCamera(-1,1,1,-1,.1,100),VS='varying vec2 u;varying vec3 c,n;void main(){u=uv;c=color;n=normal;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',mat=(l,o)=>new THREE.ShaderMaterial({vertexColors:true,side:2,alphaToCoverage:true,uniforms:{t:{value:null}},vertexShader:VS,fragmentShader:`varying vec2 u;varying vec3 c,n;uniform sampler2D t;void main(){vec4 q=texture2D(t,u);float a=${l?'smoothstep(.3,.5,q.a*1.3)':'1.'};if(a<.02)discard;gl_FragColor=vec4(${o?'normalize(n)*.5+.5':'sqrt(q.rgb*c'+(l?')':'*1.5)')},a);}`}),M=[[mat(1,0),mat(0,0)],[mat(1,1),mat(0,1)]],bark=M[0][1].uniforms.t,bt=this.bk;const keep=R.getRenderTarget(),ac=R.autoClear,cc=new THREE.Color,ca=R.getClearAlpha(),tm=R.toneMapping,sm=R.shadowMap.autoUpdate,sn=R.shadowMap.needsUpdate;R.getClearColor(cc);R.autoClear=false;R.toneMapping=THREE.NoToneMapping;R.shadowMap.autoUpdate=R.shadowMap.needsUpdate=false;bark.value=bt;
    const[co]=this.grid;[0,1].forEach(o=>{const rt=this.rt[o];R.setClearColor(o?0x80ff80:0x5a6a38,0);if(!o)R.setClearColor(new THREE.Color(.3,.36,.2),0);rt.viewport.set(0,0,rt.width,rt.height);rt.scissorTest=false;rt.texture.generateMipmaps=false;R.setRenderTarget(rt);R.clear();const A=new THREE.Mesh(undefined,M[o][0]),B=new THREE.Mesh(undefined,M[o][1]);A.frustumCulled=B.frustumCulled=false;S.clear();S.add(A,B);let f=0;
      this.v.forEach((v,vi)=>{const h=this.half(v.g);A.geometry=v.g.leaf[1];B.geometry=v.g.wood[1];M[o][0].uniforms.t.value=v.map;cam.left=cam.bottom=-h.x;cam.right=cam.top=h.x;cam.updateProjectionMatrix();for(const e of EL)for(let a=0;a<AZ;a++,f++){const w=a/AZ*6.2831853,x=f%co,y=f/co|0;cam.position.set(Math.sin(w)*Math.cos(e)*50,h.y+Math.sin(e)*50,Math.cos(w)*Math.cos(e)*50);cam.up.set(0,1,0);cam.lookAt(0,h.y,0);rt.viewport.set(x*PX+2,y*PX+2,PX-4,PX-4);rt.texture.generateMipmaps=vi==this.v.length-1&&e==EL.at(-1)&&a==AZ-1;R.setRenderTarget(rt);R.render(S,cam)}})});
    R.setRenderTarget(keep);R.autoClear=ac;R.setClearColor(cc,ca);R.toneMapping=tm;R.shadowMap.autoUpdate=sm;R.shadowMap.needsUpdate=sn;for(const a of M)for(const m of a)m.dispose();for(const o of this.pics)o.visible=true;this.W.moved=1;this.baked=performance.now()-t0}}
const TD0=[30,35,92,104];
// ---------- shrubs ---------- three looks: dark broad leaves, light small leaves, upright
export function shrub(v,lod){let R=rnd(v*313+5);const B=new Buf,n=lod==0?78:lod==1?24:9,kk=lod==0?1:lod==1?1.6:2.5,sz=[.46,.4,.44][v],o=V(),d=V(),N=V(),s=V(),p=V(),h=V(),H=[.95,1.05,1.3][v],rr=[.72,.66,.52][v];
  for(let i=0;i<n;i++){const u=R(),a=R()*6.283,k=Math.sqrt(1-u*u),e=.45+.5*Math.sqrt(R()),q=.8+.35*ns(Math.cos(a)*1.4+v,u*2,Math.sin(a)*1.4);o.set(Math.cos(a)*k*rr*e*q,(.1+u*.72*e*q)*H,Math.sin(a)*k*rr*e*q);d.set(Math.cos(a)*k,u*.9+.35,Math.sin(a)*k).add(V(R()-.5,R()-.5,R()-.5)).normalize();N.set(Math.cos(a)*k,u+.3,Math.sin(a)*k).add(V(R()-.5,R()-.5,R()-.5).multiplyScalar(1.3));N.addScaledVector(d,-N.dot(d)).normalize();const l=sz*(.8+.4*R())*kk;s.crossVectors(d,N).multiplyScalar(l*.5);const b0=B.p.length/3,ao=(.42+.6*e*e)*(.6+.4*Math.min(1,o.y/H*1.6));for(let j=0;j<2;j++)for(const g of[-1,1]){p.copy(o).addScaledVector(d,l*(j-.3)).addScaledVector(s,g);if(p.y<.02)p.y=.02;h.set(p.x/rr,p.y/H+.1,p.z/rr).normalize().addScaledVector(N,.6).normalize();B.v(p,h,(g+1)/2,j*.992+.004,ao)}B.i.push(b0,b0+1,b0+2,b0+2,b0+1,b0+3)}return B.geo()}
export function shrubs(W,P){
  {const g=[];for(let i=0;i<4;i++){const q=new THREE.PlaneGeometry(.62,.95).translate(0,.45,.07).rotateY(i*1.57+.3),u=q.attributes.uv;for(let k=0;k<4;k++){u.setX(k,(u.getX(k)*.94+.03+1+i%2)*.25);q.attributes.normal.setXYZ(k,0,1,0)}q.setAttribute('color',new THREE.Float32BufferAttribute([1.1,1.1,1.1,1.1,1.1,1.1,.6,.6,.6,.6,.6,.6],3));g.push(q)}
  W.inst(P.grassy||[],[[mergeGeometries(g),leafMat(tex('tuft.webp',true,false),7,.6),(p,c)=>c.setHex([0xffffff,0xf0e2b4,0xd6c2d8,0x8fa878][p[5]]).multiplyScalar(.85+.3*hs(p[0],p[2],3))]],75,{cast:false})}['beech','fruit','lime'].forEach((t,k)=>{const L=(P.bush||[]).filter(p=>p[5]==k);if(!L.length)return;const m=leafMat(W.grove.maps[t]??tex(`twig_${t}.webp`,true,false),9,.5),tn=(p,c)=>{const r=hs(p[0],p[2],2),q=hs(p[2],p[0],4);return c.setRGB((k==1?1.05:.8)+.35*r,.88+.25*r,.75+.35*q)};
  W.inst(L,[[shrub(k,2),m,tn]],260,{mid:[[20,[[shrub(k,0),m,tn]],[shrub(k,1)]],[75,[[shrub(k,1),m,tn]],[shrub(k,2)]]]})})}
// ---------- lawn and hedges round the rider: thousands of tufts and twigs, placed again every step ----------
const upd=(a,n)=>{a.clearUpdateRanges();a.addUpdateRange(0,n*a.itemSize);a.needsUpdate=true};
const SG=.215;
// a hole of up to about 2 m in a hard surface (a bridge deck, a square) is no lawn
const RING=Array.from({length:8},(_,i)=>[Math.cos(i*.7854)*1.3,Math.sin(i*.7854)*1.3]);function hole(W,x,z){let n=0;for(let i=0;i<8;i++)if(!W.hard(x+RING[i][0],z+RING[i][1])&&++n>2)return false;return true}
export class Lawn{constructor(W){this.W=W;this.C=new Map;this.wait=0;const g=[];for(let i=0;i<3;i++){const q=new THREE.PlaneGeometry(.34,.2).translate(0,.085,.05*(i-1)).rotateY(i*1.05+.2);q.attributes.normal.array.fill(0);for(let k=0;k<4;k++)q.attributes.normal.setY(k,1);g.push(q)}
    const geo=mergeGeometries(g);geo.setAttribute('color',new THREE.Float32BufferAttribute(new Float32Array(geo.attributes.position.count*3).map((_,i)=>geo.attributes.position.getY(i/3|0)<.05?.72:1.12),3));
    const t=tex('tuft.webp',true,false),m=new THREE.MeshStandardMaterial({map:t,vertexColors:true,alphaTest:.34,side:2,roughness:.9,alphaToCoverage:true});m.color.setRGB(1.06,1.1,.9);
    patchMat(m,{lawn:1,vert:s=>s.replace('#include <common>','#include <common>\nuniform float uTime;').replace('#include <uv_vertex>','#include <uv_vertex>\n{float q=fract(sin(dot(instanceMatrix[3].xz,vec2(12.9898,78.233)))*43758.5453),l=step(1.55,instanceMatrix[1].y);vMapUv.x=(uv.x*.94+.03+(l>.5?(q<.7?1.:2.):(q<.035?3.:0.)))*.25;}').replace('#include <begin_vertex>','#include <begin_vertex>\n{vec3 o=instanceMatrix[3].xyz;transformed.xz+=vec2(.8,.5)*(sin(uTime*1.7+o.x*.6+o.z*.4)*.012+.006)*uv.y;}'),
      frag:f=>f.replace('#include <alphatest_fragment>','{vec2 a=dFdx(vMapUv)*512.,b=dFdy(vMapUv)*512.;diffuseColor.a*=1.+max(0.,.5*log2(max(dot(a,a),dot(b,b))))*.35;}\n#include <alphatest_fragment>').replace('#include <normal_fragment_begin>',FLAT).replace('#include <lights_fragment_begin>',THRU)});
    this.N=13000;const I=this.m=new THREE.InstancedMesh(geo,m,this.N);I.frustumCulled=false;I.receiveShadow=true;I.count=0;for(let i=0;i<this.N;i++)I.setColorAt(i,new THREE.Color(1,1,1));W.s.add(I);
    // hedge twigs
    const h=new THREE.PlaneGeometry(.42,.42,1,1).translate(0,.1,0);h.attributes.normal.array.fill(0);for(let k=0;k<4;k++)h.attributes.normal.setZ(k,1);h.setAttribute('color',new THREE.Float32BufferAttribute([1.1,1.1,1.1,1.1,1.1,1.1,.7,.7,.7,.7,.7,.7],3));h.rotateX(.5);
    const hm=leafMat(W.grove.maps.beech,8,.35);this.H=new THREE.InstancedMesh(h,hm,12000);this.H.frustumCulled=false;this.H.receiveShadow=true;this.H.count=0;for(let i=0;i<12000;i++)this.H.setColorAt(i,new THREE.Color(1,1,1));W.s.add(this.H);this.hp=[1e9,0]}
  update(x,z,fx,fz){const W=this.W,I=this.m;if(!I.visible){this.H.visible=false;return}this.H.visible=true;if((W.cy||0)>14){I.count=this.H.count=0;W.gp=[1e9,0];return}
    // where every tuft stands is worked out once for each patch of 3.4 m, a few patches in each picture, so that riding along a lawn never costs more than about 3 ms
    const X=x+fx*7,Z=z+fz*7,R=13,w0=16*SG,C=this.C;let fresh=0;const mv=Math.hypot(X-W.gp[0],Z-W.gp[1]),far=mv>=1.5,ms=mv>20?1e9:2.5; // after a jump everything at once
    if(this.gen){const t0=performance.now();let e;while(!(e=this.gen.next().done)&&performance.now()-t0<ms);if(e){this.gen=null;this.hp[0]=1e9}}
    if(far||this.hp[0]==1e9){this.hp[0]=0;this.twigs(x+fx*6,z+fz*6,ms)}
    if(far||this.todo){const a0=Math.floor((X-R)/w0),a1=Math.floor((X+R)/w0),b0=Math.floor((Z-R)/w0),b1=Math.floor((Z+R)/w0),L=[];for(let a=a0;a<=a1;a++)for(let b=b0;b<=b1;b++)if(!C.has(a+'_'+b)){const d=Math.hypot((a+.5)*w0-X,(b+.5)*w0-Z);if(d<R+w0*.71)L.push([d,a,b])}
      L.sort((p,q)=>p[0]-q[0]);const t0=performance.now();for(const[,a,b]of L){C.set(a+'_'+b,this.patch(a,b));fresh++;if(performance.now()-t0>ms)break}this.todo=L.length>fresh;if(C.size>500)for(const k of C.keys()){if(C.size<=350)break;const[a,b]=k.split('_');if(Math.hypot((a*1+.5)*w0-X,(b*1+.5)*w0-Z)>R+w0)C.delete(k)}}
    if(!far&&!(fresh&&(!this.todo||++this.wait>5)))return;this.wait=0;if(far){W.gp=[X,Z]}
    const a=I.instanceMatrix.array,q=I.instanceColor.array,N=this.N;let n=0;
    for(let u=Math.floor((X-R)/w0);u<=(X+R)/w0;u++)for(let v=Math.floor((Z-R)/w0);v<=(Z+R)/w0;v++){const c=C.get(u+'_'+v);if(!c)continue;
      for(let m=0;m<c.length&&n<N;m+=10){const px=c[m],pz=c[m+1],h=c[m+3],k=c[m+4],ed=c[m+5],D=Math.hypot(px-X,pz-Z);if(D>R||D>6&&k<(D-6)/R*.9)continue;
        const fa=Math.min(1,(R-D)/5),w=(.6+.55*k)*Math.min(1,.35+fa)*(D>6?1.25:1),co=c[m+6]*w,t=c[m+7]*w,o=n*16;
        a[o]=co;a[o+2]=-t;a[o+5]=(ed||w*(.42+.4*h))*fa;a[o+8]=t;a[o+10]=co;a[o+12]=px;a[o+13]=c[m+2];a[o+14]=pz;a[o+15]=1;const d=c[m+8];q[n*3]=.6+.2*h+.2*d;q[n*3+1]=.72+.16*k+.1*d;q[n*3+2]=.55+.24*h;n++}}
    I.count=n;upd(I.instanceMatrix,n);upd(I.instanceColor,n)}
  patch(A,B){const W=this.W,L=[];for(let i=A*16;i<A*16+16;i++)for(let j=B*16;j<B*16+16;j++){const h=hs(i,j,1),k=hs(j,i,2),px=(i+h-.5)*SG,pz=(j+k-.5)*SG;if(W.hard(px,pz)||hole(W,px,pz))continue;const eb=W.earth(px,pz);if(eb&&(eb==16||h*7%1>.1))continue;
      let e=0;if(hs(i,j,5)>.35)for(const[u,v]of[[.3,0],[-.3,0],[0,.3],[0,-.3]])if(W.hard(px+u,pz+v)){e=1.5+hs(j,i,7)*.8;break}L.push(px,pz,W.ht(px,pz)+.1,h,k,e,Math.cos(h*40),Math.sin(h*40),ns(px*.35,1,pz*.35),0)}return new Float32Array(L)}
  // points on the hedges of a map square, found when the rider first comes near
  *sample(t){const L=[];t.fur=L;const m=t.ground;if(!m)return;const M4=new THREE.Matrix4,d=new THREE.Object3D,A=V(),B=V(),C=V(),N=V(),p=V(),e=V(),f=V();let s=0;const O=[];m.traverse(o=>{if(o.isMesh&&o.material===this.W.hedgeM)O.push(o)});for(const o of O){const P=o.geometry.attributes.position,I=o.geometry.index,c=o.geometry.attributes.color;for(let i=0;i<I.count;i+=3){if(++s%60==0)yield;const a=I.getX(i),b=I.getX(i+1),g=I.getX(i+2);A.fromBufferAttribute(P,a).applyMatrix4(o.matrixWorld);B.fromBufferAttribute(P,b).applyMatrix4(o.matrixWorld);C.fromBufferAttribute(P,g).applyMatrix4(o.matrixWorld);N.crossVectors(e.subVectors(B,A),f.subVectors(C,A));const ar=N.length()/2;if(ar<1e-4)continue;N.normalize();const k=ar*15,n=Math.floor(k+hs(i,A.x,A.z));for(let q=0;q<n;q++){let u=hs(q,i,1+A.x),v=hs(i,q,2+A.z);if(u+v>1){u=1-u;v=1-v}p.copy(A).addScaledVector(e,u).addScaledVector(f,v).addScaledVector(N,-.03);const r=hs(q,i,5),w=hs(i,q,6);d.position.copy(p);d.up.set(r-.5,1.1,w-.5);d.lookAt(p.x+N.x+(r-.5)*.7,p.y+N.y+.15,p.z+N.z+(w-.5)*.7);d.scale.setScalar(.7+.7*hs(q,i,7));d.updateMatrix();const h=new Float32Array(20);h.set(d.matrix.elements);h[16]=c.getX(a)*(.72+.5*r);h[17]=c.getY(a)*(.78+.35*w);h[18]=c.getZ(a)*(.7+.4*r);h[19]=hs(i,q,9);L.push(h)}}}}
  twigs(x,z,ms=2.5){const W=this.W,I=this.H,a=I.instanceMatrix.array,q=I.instanceColor.array,R=15;let n=0;for(const t of W.tiles.values()){if(!t.full){t.fur=null;continue}const b=t.box;if(x<b[0]-R||x>b[2]+R||z<b[1]-R||z>b[3]+R)continue;if(!t.fur){if(ms>1e6)for(const _ of this.sample(t));else if(!this.gen){this.gen=this.sample(t);this.gen.next()}else continue}for(const h of t.fur){const dx=h[12]-x,dz=h[14]-z,D=dx*dx+dz*dz;if(D>R*R)continue;const k=Math.sqrt(D)/R;if(h[19]>1.35-k*1.1||n>=12000)continue;const o=n*16;for(let j=0;j<16;j++)a[o+j]=h[j];if(k>.8){const f=(1-k)*5;for(let j=0;j<11;j++)a[o+j]*=f}q[n*3]=h[16];q[n*3+1]=h[17];q[n*3+2]=h[18];n++}}I.count=n;if(n){upd(I.instanceMatrix,n);upd(I.instanceColor,n)}}}
