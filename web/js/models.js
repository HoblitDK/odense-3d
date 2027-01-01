// Small models built in code: street furniture, trees, cars, people, bicycle
import * as THREE from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
const C=new THREE.Color();
export function col(g,c){C.set(c);const n=g.attributes.position.count,a=new Float32Array(n*3);for(let i=0;i<n;i++)a.set([C.r,C.g,C.b],i*3);g.setAttribute('color',new THREE.BufferAttribute(a,3));return g}
const clean=g=>{for(const k of Object.keys(g.attributes))if(!['position','normal','uv','color'].includes(k))g.deleteAttribute(k);return g.index?g.toNonIndexed():g};
export const merge=l=>mergeGeometries(l.map(clean));
export const box=(w,h,d,x=0,y=0,z=0,c=0x888888)=>col(new THREE.BoxGeometry(w,h,d).translate(x,y,z),c);
export const cyl=(r0,r1,h,x=0,y=0,z=0,c=0x888888,s=10)=>col(new THREE.CylinderGeometry(r1,r0,h,s).translate(x,y,z),c);
export function tube(pts,r,c,s=6,seg){const cu=new THREE.CatmullRomCurve3(pts.map(p=>new THREE.Vector3(...p)),false,'centripetal');return col(new THREE.TubeGeometry(cu,seg||pts.length*4,r,s),c)}
export function rod(a,b,r,c,s=6){const A=new THREE.Vector3(...a),B=new THREE.Vector3(...b),L=A.distanceTo(B),g=new THREE.CylinderGeometry(r,r,L,s);g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,1,0),B.clone().sub(A).normalize()));const m=A.add(B).multiplyScalar(.5);g.translate(m.x,m.y,m.z);return col(g,c)}
export const ell=(rx,ry,rz,x,y,z,c,s=10)=>col(new THREE.SphereGeometry(1,s,Math.max(5,s*.7|0)).scale(rx,ry,rz).translate(x,y,z),c);
// loft of elliptical-ish sections along y or x: list of [pos, halfA, halfB, offA, offB]
export function loft(sec,axis,c,n=10,pow=1){const P=[],I=[],uv=[];sec.forEach(([p,a,b,oa=0,ob=0])=>{for(let i=0;i<n;i++){const t=i/n*Math.PI*2,cs=Math.cos(t),sn=Math.sin(t),u=Math.sign(cs)*Math.abs(cs)**pow*a+oa,v=Math.sign(sn)*Math.abs(sn)**pow*b+ob;P.push(...(axis=='y'?[u,p,v]:[p,u,v]));uv.push(i/n,p)}});
  const m=sec.length;for(let j=0;j<m-1;j++)for(let i=0;i<n;i++){const a=j*n+i,b=j*n+(i+1)%n,d=a+n,e=b+n;axis=='y'?I.push(a,d,b,b,d,e):I.push(a,b,d,b,e,d)}
  for(const[j,f]of[[0,0],[m-1,1]]){const k=P.length/3,s=sec[j],[p,,,oa=0,ob=0]=s;P.push(...(axis=='y'?[oa,p,ob]:[p,oa,ob]));uv.push(0,0);for(let i=0;i<n;i++){const a=j*n+i,b=j*n+(i+1)%n;(axis=='y')^f?I.push(k,a,b):I.push(k,b,a)}}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(I);g.computeVertexNormals();return col(g,c)}
const DK=0x2b2f31,GR=0x6d7375,ST=0x9aa0a2,WD=0x7b5a3c,GN=0x1f3b30;
export const props={
 lamp:[merge([cyl(.07,.045,5.6,0,2.8,0,0x555b5c),cyl(.11,.1,.5,0,.25,0,0x474c4d),rod([0,5.5,0],[.95,5.85,0],.03,0x555b5c),box(.62,.09,.24,1.1,5.84,0,0x4a4f50)]),merge([cyl(.055,.04,3.9,0,1.95,0,GN),cyl(.1,.07,.6,0,.3,0,GN),cyl(.05,.19,.1,0,3.95,0,GN),cyl(.3,.05,.16,0,4.33,0,GN,14),rod([.13,3.98,0],[.17,4.27,0],.01,GN),rod([-.13,3.98,0],[-.17,4.27,0],.01,GN)])],
 lampGlow:[box(.5,.03,.18,1.1,5.785,0,0xffffff),cyl(.13,.17,.24,0,4.12,0,0xffffff,12)],
 bench:[merge([...[0,1,2,3].map(i=>box(1.8,.035,.095,0,.45,-.17+i*.115,WD)),...[0,1,2].map(i=>box(1.8,.1,.03,0,.6+i*.13,-.25-i*.03,WD)),...[-.75,.75].flatMap(x=>[box(.05,.45,.05,x,.22,.17,DK),box(.05,.95,.05,x,.47,-.25,DK),box(.05,.05,.46,x,.41,-.03,DK)])])],
 bin:[merge([cyl(.2,.23,.82,0,.46,0,0x39463f,14),cyl(.245,.245,.05,0,.9,0,0x22292b,14),cyl(.06,.06,.1,0,.05,0,DK)]),0,merge([box(.5,.95,.35,0,.95,0,0xc4262e),box(.56,.06,.41,0,1.45,0,0xa81e26),box(.07,.5,.07,0,.25,0,DK),box(.34,.03,.02,0,1.25,.18,0x222222)])],
 rack:[tube([[0,0,-.35],[0,.72,-.33],[0,.8,0],[0,.72,.33],[0,0,.35]],.022,ST)],
 picnic:[merge([box(1.8,.05,.75,0,.74,0,WD),box(1.8,.05,.27,0,.44,.68,WD),box(1.8,.05,.27,0,.44,-.68,WD),...[-.7,.7].flatMap(x=>[rod([x,0,.7],[x,.73,.22],.035,WD),rod([x,0,-.7],[x,.73,-.22],.035,WD),box(.05,.06,1.5,x,.4,0,WD)])])],
 bollard:[merge([cyl(.075,.065,.85,0,.43,0,0x3a4042,12),ell(.07,.05,.07,0,.86,0,0x3a4042),cyl(.078,.078,.07,0,.72,0,0xe8e6df,12)])],
 fountain:[merge([cyl(1.5,1.55,.5,0,.25,0,0xb9b4aa,28),cyl(1.35,1.35,.02,0,.5,0,0x5d7f86,28),cyl(.2,.13,1.3,0,.9,0,0x9b968c,14),cyl(.1,.62,.2,0,1.6,0,0xaaa59b,20),cyl(.56,.56,.02,0,1.69,0,0x6c8f96,20)])],
 statue:[merge([box(.75,1.1,.6,0,.55,0,0x9d978c),box(.9,.12,.75,0,.06,0,0x8b867c),loft([[1.1,.28,.22],[1.5,.24,.2]],'y',0x8b867c,7)]),0],
 table:[merge([cyl(.36,.36,.03,0,.73,0,0xd9d6cf,18),cyl(.025,.025,.72,0,.36,0,DK),cyl(.22,.2,.03,0,.02,0,DK,12),...[0,1,2].flatMap(i=>{const a=i*2.09+.4,x=Math.cos(a)*.72,z=Math.sin(a)*.72,o=[];const g=merge([box(.42,.035,.42,0,.45,0,0x6b4d33),box(.42,.38,.03,0,.7,.2,0x6b4d33),...[[-.18,-.18],[.18,-.18],[-.18,.18],[.18,.18]].map(p=>box(.025,.45,.025,p[0],.22,p[1],DK))]);g.rotateY(Math.PI/2-a);g.translate(x,0,z);return[g]})])],
 busstop:[merge([cyl(.04,.04,2.7,0,1.35,0,GR),box(.5,.62,.05,0,2.42,0,0xf2c500),box(.36,.5,.05,0,1.5,0,0xe9e9e4)]),merge([box(3.4,.08,1.5,0,2.4,0,0x3a4042),...[-1.6,1.6].map(x=>box(.08,2.4,.08,x,1.2,-.65,0x3a4042)),...[-1.6,1.6].map(x=>box(.08,2.4,.08,x,1.2,.6,0x3a4042)),box(3.2,1.9,.02,0,1.3,-.66,0x9fb6bb),box(.02,1.9,1.1,-1.6,1.3,-.1,0x9fb6bb),box(2,.05,.35,-.3,.48,-.42,WD),cyl(.04,.04,2.7,2.3,1.35,.6,GR),box(.5,.62,.05,2.3,2.42,.6,0xf2c500)])],
 play:[merge([...[[-.9,-.9],[.9,-.9],[-.9,.9],[.9,.9]].map(p=>cyl(.06,.06,2.6,p[0],1.3,p[1],0xb98a4e)),box(1.9,.08,1.9,0,1.3,0,0xa87d47),col(new THREE.ConeGeometry(1.6,.9,4).rotateY(.785).translate(0,3,0),0x2f6d8a),(g=>g)(box(.6,.05,2.7,0,.72,2.05,0xd6b02d).applyMatrix4(new THREE.Matrix4())),rod([-1.1,0,-2.4],[-.9,2.2,-3],.05,0xb98a4e),rod([-1.1,0,-3.6],[-.9,2.2,-3],.05,0xb98a4e),rod([1.9,0,-2.4],[1.7,2.2,-3],.05,0xb98a4e),rod([1.9,0,-3.6],[1.7,2.2,-3],.05,0xb98a4e),rod([-.9,2.2,-3],[1.7,2.2,-3],.05,0xb98a4e),box(.45,.04,.2,0,.5,-3,DK),box(.45,.04,.2,.9,.5,-3,DK),...[-.2,.2,.7,1.1].map(x=>rod([x,.5,-3],[x,2.2,-3],.008,ST))])],
 signal:[merge([cyl(.05,.05,3.1,0,1.55,0,GR),box(.24,.82,.2,.02,2.9,0,0x1c1f20)]),merge([cyl(.055,.055,3.6,0,1.8,0,GR),box(.28,.95,.22,.02,3.3,0,0x1c1f20),box(.2,.5,.16,.02,2.2,0,0x1c1f20)])],
};
for(let i=0;i<3;i++)(props.parasol??=[]).push(merge([cyl(.025,.025,2.5,0,1.25,0,0xddd8cc),col(new THREE.ConeGeometry(1.45,.5,8).translate(0,2.45,0),[0xe9e3d2,0x9c2f2c,0x2f4f45][i]),cyl(.25,.25,.08,0,.04,0,0x666666)]));
// ---------- trees ----------
export function tree(v,near=true,seed=1){
  let s=seed*9301+v*77+1;const R=()=>(s=(s*16807)%2147483647)/2147483647;
  const H=[9,10.5,11,11][v],cr=[3.3,3.9,2.6,2.4][v],cy=[6,6.6,7,6][v],ry=[3.1,3.9,4.2,5][v],T=[],L=[];
  const bark=v==2?0xd8d5cc:0x8a7a68,hs=near?8:5;
  T.push(tube([[0,-.2,0],[.05,1.5,.03],[-.04,cy*.7,.04],[.03,cy+ry*.45,0]],.15,bark,hs,near?7:3));
  const tp=T[0].attributes.position;for(let i=0;i<tp.count;i++){const y=tp.getY(i),k=(1.35-y/(cy+ry)*1.1)*(1+.5*Math.max(0,.5-y));tp.setX(i,tp.getX(i)*k);tp.setZ(i,tp.getZ(i)*k)}
  if(near&&v<3)for(let i=0;i<8;i++){const a=i*2.4+R(),y=cy*.45+i*.38,r=cr*(.45+R()*.3);T.push(tube([[0,y,0],[Math.cos(a)*r*.5,y+.8+R()*.5,Math.sin(a)*r*.5],[Math.cos(a)*r,y+1.9+R(),Math.sin(a)*r]],.045,bark,5,4))}
  const n=near?(v==3?210:330):34,q=new THREE.Quaternion(),e=new THREE.Euler();
  for(let i=0;i<n;i++){const u=R()*2-1,a=R()*6.283,rr=(.42+.58*R()**.45);let x,y,z,sz;
    if(v==3){const t=(i+R())/n;y=1.4+t*(H-1.2);const r=(1-t)*cr*1.05*rr+.1;x=Math.cos(a)*r;z=Math.sin(a)*r;sz=(1.5-.8*t)*(near?1:1.9)}
    else{const k=Math.sqrt(1-u*u);const lump=.86+.14*Math.sin(a*3+v+u*4);x=Math.cos(a)*k*cr*rr*lump;z=Math.sin(a)*k*cr*rr*lump;y=cy+u*ry*rr*(u<0?.72:1);sz=(1.0+R()*.55)*(near?1:2.3)*(cr/3.3)}
    const g=new THREE.PlaneGeometry(sz,sz);e.set(R()*6.28,R()*6.28,R()*6.28);g.applyQuaternion(q.setFromEuler(e));g.translate(x,y,z);
    const N=g.attributes.normal,p=g.attributes.position;for(let j=0;j<4;j++){const v3=new THREE.Vector3(p.getX(j)/cr,(p.getY(j)-cy)/ry+.35,p.getZ(j)/cr).normalize();N.setXYZ(j,v3.x,v3.y,v3.z)}
    const d=Math.min(1,Math.hypot(x/cr,(y-cy)/ry,z/cr)),b=.45+.55*d*(.75+.25*(y-cy)/ry);L.push(col(g,new THREE.Color(b,b,b)))}
  return{trunk:merge(T),leaf:merge(L)}}
export function bush(v){let s=v*31+5;const R=()=>(s=(s*16807)%2147483647)/2147483647,L=[];for(let i=0;i<26;i++){const u=R(),a=R()*6.28,k=Math.sqrt(1-u*u),x=Math.cos(a)*k*.62,z=Math.sin(a)*k*.62,y=.12+u*.78,g=new THREE.PlaneGeometry(.75,.75);g.rotateX(R()*6);g.rotateY(R()*6);g.translate(x,y,z);const N=g.attributes.normal,p=g.attributes.position;for(let j=0;j<4;j++){const w=new THREE.Vector3(p.getX(j),p.getY(j),p.getZ(j)).normalize();N.setXYZ(j,w.x,w.y,w.z)}const b=.5+.5*u;L.push(col(g,new THREE.Color(b,b,b)))}return merge(L)}
export function holly(c){const L=[];let s=c*77+9;const R=()=>(s=(s*16807)%2147483647)/2147483647;for(let k=0;k<3;k++){const x=(k-1)*.16+R()*.06,z=R()*.1,H=1.35+R()*.6,t=R()*.12;L.push(rod([x,0,z],[x+t,H,z+.03],.011,0x5f7a42,4));for(let i=0;i<7;i++){const a=R()*6.28,y=.12+i*.11;L.push(ell(.1-.006*i,.012,.085-.005*i,x+Math.cos(a)*.1,y,z+Math.sin(a)*.1,i%2?0x5b7d3c:0x6d8c48,6))}for(let i=0;i<9;i++){const y=H*.42+i*H*.062,a=R()*6.28,q=.052-.0035*i;L.push(ell(q,q*.75,q,x+t*y/H+Math.cos(a)*.035,y,z+Math.sin(a)*.035,i>7?0x7d9a55:c,6))}}return merge(L)}
export const pot=()=>{const L=[cyl(.15,.2,.34,0,.17,0,0xb0694a,12),cyl(.215,.215,.05,0,.34,0,0xa86044,12)];let s=5;const R=()=>(s=(s*16807)%2147483647)/2147483647;for(let i=0;i<46;i++){const a=R()*6.28,r=R()*.2,y=.4+R()*.3*(1-r*2);L.push(ell(.06,.035,.05,Math.cos(a)*r,y,Math.sin(a)*r,i%4==0?0xd86a8a:i%2?0x55763a:0x6b8c48,5))}return merge(L)};
export const bed=()=>{const L=[box(2,.42,1,0,.21,0,0x8a6a48),box(1.9,.02,.9,0,.43,0,0x3d2c20)];let s=11;const R=()=>(s=(s*16807)%2147483647)/2147483647;for(let i=0;i<46;i++){const x=(R()-.5)*1.75,z=(R()-.5)*.8,h=.14+R()*.3,c=[0x55763a,0x6f9146,0x84a055,0x466a38][i%4];for(let k=0;k<5;k++){const a=k*1.26+i,g=new THREE.PlaneGeometry(.05,h);g.translate(0,h/2,0);g.rotateX(.5);g.rotateY(a);g.translate(x,.43,z);L.push(col(g,c),col(g.clone().scale(1,1,1),c));const q=L.at(-1),I=q.index.array;for(let m=0;m<I.length;m+=3){const t=I[m];I[m]=I[m+1];I[m+1]=t}}if(i%3==0)L.push(ell(.035,.03,.035,x,.45+h,z,[0xc8503c,0xe0b23c,0xd9dcd0][i%9/3|0],6))}return merge(L)};
export function grassy(){const L=[];for(let i=0;i<3;i++){const g=new THREE.PlaneGeometry(.9,.75);g.translate(0,.36,0);g.rotateY(i*1.05);const n=g.attributes.normal;for(let j=0;j<4;j++)n.setXYZ(j,0,1,0);L.push(col(g,0xffffff))}return merge(L)}
// ---------- cars ---------- length along +x
export function car(t){ // 0 hatch, 1 estate, 2 van: one smooth skin over stations along x, glass split out by region
  const P=[{L:4.06,W:.885,wr:.63,belt:[.9,.99],roof:[.16,-1.28],wx:[1.24,-1.28],r:.315,B:-.42,C:-1.34,
     top:[[2.03,.56],[1.99,.68],[1.86,.77],[1.55,.85],[1.02,.96],[.9,1.0],[.16,1.405],[-.3,1.47],[-.8,1.465],[-1.28,1.40],[-1.7,1.06],[-1.86,.98],[-1.98,.84],[-2.03,.55]]},
   {L:4.7,W:.915,wr:.65,belt:[.93,1.02],roof:[.35,-1.95],wx:[1.42,-1.4],r:.335,B:-.38,C:-1.42,
     top:[[2.35,.58],[2.3,.72],[2.14,.82],[1.75,.91],[1.18,1.02],[1.06,1.06],[.35,1.44],[-.2,1.51],[-1.1,1.50],[-1.95,1.43],[-2.2,1.05],[-2.28,.94],[-2.33,.82],[-2.35,.55]]},
   {L:5.1,W:.98,wr:.83,belt:[1.14,1.16],roof:[1.15,-2.42],wx:[1.6,-1.5],r:.34,B:.42,C:.42,van:1,
     top:[[2.55,.62],[2.5,.82],[2.36,.98],[2.05,1.13],[1.9,1.2],[1.15,1.93],[.8,2.0],[-.8,2.02],[-2.3,2.0],[-2.42,1.95],[-2.5,1.5],[-2.53,1.0],[-2.55,.6]]}][t];
  const h=P.L/2,xs=[],ip=(k,x)=>{for(let i=0;i<k.length-1;i++)if(x<=k[i][0]&&x>=k[i+1][0]){const f=(k[i][0]-x)/(k[i][0]-k[i+1][0]||1);return k[i][1]+(k[i+1][1]-k[i][1])*f}return x>k[0][0]?k[0][1]:k.at(-1)[1]};
  const add=x=>{if(!xs.some(v=>Math.abs(v-x)<.012))xs.push(x)};for(const p of P.top)add(p[0]);for(const w of P.wx)for(let k=0;k<=12;k++)add(w+Math.cos(k/12*Math.PI)*(P.r+.055));for(let x=-h;x<h;x+=.17)if(!xs.some(v=>Math.abs(v-x)<.06))xs.push(x);add(P.B+.045);add(P.B-.045);if(!P.van){add(P.C+.05);add(P.C-.05)}xs.sort((a,b)=>b-a);
  const pos=[],M=10,cowl=P.top.findIndex(p=>p[0]==P.roof[0]),xc=P.top[cowl-1][0],xr=P.top.find(p=>p[0]<P.roof[1])[0];
  for(const x of xs){const e=Math.max(0,Math.abs(x)-(h-.55))/.55,wd=P.W*(1-.16*e**2.4),tp=ip(P.top,x),bl=Math.min(P.belt[0]+(P.belt[1]-P.belt[0])*(h-x)/P.L,tp-.02),cab=Math.max(0,Math.min(1,(tp-bl)/(P.van?.72:.42)));let lo=.2+.1*e*e;let ar=0;for(const w of P.wx){const d=Math.abs(x-w),R=P.r+.055;if(d<R){lo=Math.max(lo,P.r+Math.sqrt(R*R-d*d));ar=1}}
    const mid=Math.max(lo+.02,.52*bl+.06),sh=Math.max(mid+.01,bl-.13),wt=wd*(1-cab)*.9+P.wr*cab;
    pos.push([x,lo,wd*.965],[x,Math.max(lo+.008,Math.min(mid,lo+.09)),wd*.995],[x,mid,wd*1.0],[x,sh,wd*.985],[x,bl,wd*.945],[x,tp-.055*cab-.012,wt*1.0],[x,tp-.018*cab,wt*.9],[x,tp+.004,wt*.5],[x,tp+.012,0]);}
  const m=9,n=xs.length,V=[],add2=(a)=>V.push(a[0],a[1],a[2]);for(const p of pos)add2(p);for(const p of pos)add2([p[0],p[1],-p[2]]);const F=[],G=[];
  for(let i=0;i<n-1;i++){const x=(xs[i]+xs[i+1])/2;for(let k=0;k<m-1;k++){let gl=false;const side=k==4,up=k>=6;if(side&&x<xc-.16&&x>(P.van?.1:xr+.2)&&Math.abs(x-P.B)>.045&&(P.van||Math.abs(x-P.C)>.05))gl=true;if(up&&(x<xc&&x>P.roof[0]-.01||x<P.roof[1]-.02&&x>xr+(P.van?9:.03)))gl=true;if(k==5&&x<xc&&x>P.roof[0])gl=false;
      const a=i*m+k,b=a+m,c=a+1,d=b+1,o=n*m,A=gl?G:F;A.push(a,c,b,c,d,b,a+o,b+o,c+o,c+o,b+o,d+o)}}
  const cap=(i,f)=>{const o=n*m;for(let k=0;k<m-1;k++){const a=i*m+k,b=a+1;f?F.push(a,a+o,b,b,a+o,b+o):F.push(a,b,a+o,b,b+o,a+o)}};cap(0,true);cap(n-1,false);
  const full=new THREE.BufferGeometry();full.setAttribute('position',new THREE.Float32BufferAttribute(V,3));full.setAttribute('uv',new THREE.Float32BufferAttribute(new Float32Array(V.length/3*2),2));full.setIndex([...F,...G]);full.computeVertexNormals();
  const sub=(I,c)=>{const g=full.clone();g.setIndex(I);return col(g.toNonIndexed(),c)};const body=[sub(F,0xffffff)],det=[sub(G,0x0c1216)];
  const fx=h-.1,W=P.W;for(const z of[-1,1]){
    body.push(ell(.07,.075,.11,xc-.25,P.belt[0]+.09,z*(W+.09),0xffffff,10));det.push(rod([xc-.25,P.belt[0]+.03,z*(W-.03)],[xc-.25,P.belt[0]+.06,z*(W+.05)],.018,0x151719,5));
    det.push(ell(.15,.05,.17,fx-.13,P.van?.84:.665,z*W*.66,0x9fabb2,12),ell(.05,.03,.05,fx+.0,P.van?.84:.665,z*W*.62,0xf2f6f8,8),ell(.05,.03,.05,fx-.03,P.van?.84:.665,z*W*.78,0xf2f6f8,8));det.push(P.van?box(.05,.34,.1,-h+.04,1.12,z*W*.8,0xa01418):ell(.1,.07,.2,-h+.12,P.belt[1]-.12,z*W*.72,0xa01418,12));
    for(const x of[xc-.42,P.B,...(P.van?[]:[P.C+.06])])det.push(box(.009,P.belt[0]-.42,.006,x,(P.belt[0]+.34)/2,z*(W*.995),0x1a1c1e));for(const x of[P.B+.17,...(P.van?[]:[P.C+.24])])det.push(box(.17,.028,.03,x,P.belt[0]-.1,z*(W+.004),0x2a2d2f));det.push(box(P.wx[0]-P.wx[1]-2*P.r-.1,.07,.03,(P.wx[0]+P.wx[1])/2,.24,z*(W*.975),0x16181a))}
  det.push(box(.03,.15,W*1.1,h-.005,.4,0,0x101214),box(.03,.055,W*.8,h-.02,P.van?.72:.62,0,0x14171a),box(.02,.11,.52,h+.012,P.van?.55:.5,0,0xf4f4ee),box(.02,.11,.52,-h-.006,P.van?.5:.62,0,0xf4f4ee),box(.03,.16,W*1.5,-h+.0,.3,0,0x15181a),box(.25,.02,W*1.5,-h+.12,.2,0,0x111111));
  const wl=P.r;for(const x of P.wx)for(const z of[-1,1]){const zz=z*(W-.1);det.push(col(new THREE.TorusGeometry(wl-.055,.062,8,24).scale(1,1,1.7).translate(x,wl,zz),0x141516),cyl(wl*.8,wl*.8,.03,0,0,0,0x202325,18).rotateX(Math.PI/2).translate(x,wl,zz+z*.02),col(new THREE.TorusGeometry(wl*.66,.014,5,20).translate(x,wl,zz+z*.075),0xb4b8ba),ell(.035,.035,.02,x,wl,zz+z*.075,0xb4b8ba,8));for(let k=0;k<7;k++){const a=k/7*6.283+.3;det.push(rod([x+Math.cos(a)*.03,wl+Math.sin(a)*.03,zz+z*.07],[x+Math.cos(a)*wl*.66,wl+Math.sin(a)*wl*.66,zz+z*.066],.019,0xaab0b3,4))}
    det.push(cyl(wl+.05,wl+.05,.34,0,0,0,0x0a0b0c,16).rotateX(Math.PI/2).translate(x,wl+.01,z*(W-.27)))}
  return{body:merge(body),det:merge(det)}}
// ---------- long vehicles ----------
export function vehicle(len,H,W,cMain,cBand,tram){const b=[],g=[];const h=len/2;
  b.push(loft([[-h,H*.34,W*.38,H*.42],[-h+.35,H*.44,W*.47,H*.48],[-h+1.2,H*.47,W*.5,H*.5],[h-1.2,H*.47,W*.5,H*.5],[h-.35,H*.44,W*.47,H*.48],[h,H*.34,W*.38,H*.42]],'x',cMain,16,.28));
  for(const z of[-1,1]){b.push(box(len-2.2,.16,.02,0,.52,z*(W/2+.006),cBand));g.push(box(len-2.6,1.05,.03,0,H*.58,z*(W/2+.004),0x11181c));for(let x=-h+1.9;x<h-1.5;x+=1.55)b.push(box(.07,1.08,.035,x,H*.58,z*(W/2+.007),0x20262a));
    for(let x=-h+3;x<h-2;x+=tram?6.2:5.2){g.push(box(1.25,2.05,.04,x,1.38,z*(W/2+.008),0x18242a));b.push(box(.05,2.05,.05,x,1.38,z*(W/2+.01),cMain))}}
  for(const x of[-1,1]){g.push(box(.05,1.25,W*.74,x*(h-.07),H*.6,0,0x0d1418));b.push(box(.06,.14,.24,x*(h-.02),.75,W*.3,0xf6f4e6),box(.06,.14,.24,x*(h-.02),.75,-W*.3,0xf6f4e6));g.push(box(.05,.25,W*.6,x*(h-.14),H*.86,0,0x2a1e08))}
  b.push(box(len*.5,.3,W*.6,0,H+.02,0,0xb8bcbe));
  if(tram){for(let x=-h+6.4;x<h-4;x+=6.4)g.push(box(.45,H*.9,W*.96,x,H*.5,0,0x15181a));b.push(rod([-.5,H,0],[.6,H+1.1,0],.03,0x333333),rod([.6,H+1.1,0],[-.3,H+2,0],.03,0x333333),box(.08,.05,1.5,-.3,H+2.02,0,0x333333))}
  for(let x=-h+(tram?2:2.4);x<h-1;x+=tram?6.4:len*.52)for(const z of[-1,1])g.push(col(new THREE.CylinderGeometry(tram?.3:.48,tram?.3:.48,.25,16).rotateX(Math.PI/2).translate(x,tram?.32:.48,z*(W/2-.1)),0x101112));
  return merge([...b,...g])}
// ---------- people (shader-animated) ---------- faces +x ; attribute 'part': x=limb id, y=pivot height, z=colour slot
export function person(female){const G=[],add=(g,limb,piv,slot,piv2=0)=>{g=clean(g);const n=g.attributes.position.count,a=new Float32Array(n*4);for(let i=0;i<n;i++)a.set([limb,piv,slot,piv2],i*4);g.setAttribute('part',new THREE.BufferAttribute(a,4));G.push(g)};
  const sh=female?.17:.205,hp=female?.165:.155,wa=female?.118:.142;const sk=0xffffff;
  add(loft([[.86,.1,hp,0],[.97,.115,hp*1.02,-.005],[1.1,.095,wa,0],[1.27,.118,sh*.88,.008],[1.4,.105,sh,0],[1.455,.075,sh*.72,-.005],[1.48,.05,.06,-.005]],'y',sk,14),0,0,1);
  if(female||true)add(loft([[female?.72:.8,.13,hp*1.1,0],[.9,.125,hp*1.1,0],[1.1,.105,wa*1.12,0]],'y',0xf4f4f4,14),0,0,1);
  add(cyl(.05,.047,.12,0,1.5,0,sk,8),0,0,3);
  add(loft([[1.53,.03,.03,.01],[1.545,.07,.055,.02],[1.6,.09,.07,.01],[1.67,.1,.078,0],[1.73,.09,.07,-.005],[1.765,.045,.035,-.005]],'y',sk,12),0,0,3);add(ell(.018,.022,.014,.1,1.625,0,sk,6),0,0,3);for(const s of[-1,1]){add(ell(.012,.011,.016,.088,1.655,s*.032,0xf4f4f4,6),0,0,1.0);add(ell(.008,.009,.009,.098,1.655,s*.031,0x443322,6),0,0,5);add(box(.01,.007,.034,.092,1.677,s*.033,0xffffff),0,0,4);add(ell(.018,.03,.012,0,1.64,s*.083,sk,6),0,0,3)}add(box(.008,.008,.045,.088,1.585,0,0x9a5a50),0,0,3);add(tube([[.06,1.47,-.05],[.085,1.43,0],[.06,1.47,.05]],.018,0xd8d8d8,5,6),0,0,1);
  add(loft(female?[[1.44,.04,.07,-.085],[1.56,.06,.09,-.06],[1.68,.085,.094,-.028],[1.75,.095,.082,-.014],[1.79,.05,.04,-.012]]:[[1.62,.05,.07,-.055],[1.69,.085,.088,-.022],[1.75,.096,.08,-.01],[1.79,.05,.04,-.01]],'y',sk,12),0,0,4);
  for(const s of[-1,1]){const z=s*.085,l=s>0?1:2;
    add(loft([[.48,.056,.053,.005,z],[.66,.07,.066,0,z],[.88,.084,.08,-.005,z]],'y',sk,10),l,.9,2);add(loft([[.07,.04,.038,-.01,z],[.3,.056,.05,-.012,z],[.5,.055,.052,.004,z]],'y',sk,10),l+2,.9,2,.49);
    add(loft([[-.085,.03,.032,.045,z],[-.02,.045,.042,.045,z],[.1,.03,.044,.032,z],[.175,.018,.034,.022,z]],'x',sk,8),l+2,.9,5,.49);
    const az=s*(sh+.035);add(loft([[1.12,.038,.036,0,az],[1.3,.047,.044,0,az-.004*s],[1.43,.05,.046,0,az-.02*s]],'y',sk,8),l+4,1.41,1);add(loft([[.88,.027,.025,.015,az],[1.0,.034,.032,.008,az],[1.14,.038,.036,0,az]],'y',sk,8),l+6,1.41,1,1.13);add(ell(.034,.055,.024,.02,.83,az,sk,7),l+6,1.41,3,1.13)}
  const g=mergeGeometries(G);return g}
// ---------- bicycle parts (wheelbase 1.1, rear hub at x=-.52, front at .58, wheel r .34) ----------
export const WR=.34;
export function wheel(){const a=[col(new THREE.TorusGeometry(WR-.018,.019,8,40),0x17181a),col(new THREE.TorusGeometry(WR-.045,.011,6,40),0xc4c8ca),cyl(.022,.022,.09,0,0,0,0x999999,8).rotateX(Math.PI/2)];for(let i=0;i<18;i++){const t=i/18*6.283,z=i%2?.03:-.03;a.push(rod([Math.cos(t+.5)*.02,Math.sin(t+.5)*.02,z],[Math.cos(t)*(WR-.05),Math.sin(t)*(WR-.05),0],.0013,0xbfc3c5,3))}return merge(a)}
export function frame(){const F=0xffffff,f=[rod([-.06,.3,0],[-.19,.86,0],.017,F,10),rod([-.06,.3,0],[.4,.72,0],.019,F,10),tube([[.39,.84,0],[.18,.6,0],[-.1,.46,0]],.016,F,10,14),rod([.375,.9,0],[.415,.69,0],.021,F,10)];
  for(const z of[-.055,.055])f.push(rod([-.06,.3,z*.7],[-.52,WR,z],.01,F,8),rod([-.185,.82,z*.3],[-.52,WR,z],.009,F,8));return merge(f)}
export function bikeDet(){const D=[rod([-.19,.86,0],[-.215,.97,0],.013,0xb5b9bb,8),loft([[-.36,.028,.085,1.0],[-.3,.04,.1,1.005],[-.2,.032,.07,1.0],[-.08,.02,.025,.995]],'x',0x3c2a20,10),
  ...[-1,1].map(z=>rod([-.52,WR,z*.07],[-.5,.74,z*.06],.006,0x25282a,5)),box(.4,.015,.13,-.5,.745,0,0x25282a),box(.03,.05,.07,-.71,.72,0,0xb01414)];
  const a=[];for(let i=0;i<=12;i++){const t=.2+i/12*2.6;a.push([-.52+Math.cos(t)*.385,WR+Math.sin(t)*.385,0])}const m=tube(a,.02,0x25282a,5,20);m.scale(1,1,1.3);D.push(m,box(.5,.05,.03,-.28,.33,.05,0x202325));return merge(D)}
export function fork(){ // steering group, origin on the head tube at ground x=.4
  const F=0xffffff,S=0xc7cbcd,o=[rod([-.02,.88,0],[.03,.66,0],.018,S,10)];for(const z of[-.05,.05])o.push(tube([[.03,.66,z*.8],[.09,.5,z],[.18,WR,z]],.011,F,8,8));
  o.push(rod([-.025,.9,0],[-.045,1.03,0],.014,S,10),tube([[-.27,1.06,-.3],[-.2,1.075,-.27],[-.06,1.06,-.17],[-.03,1.035,0],[-.06,1.06,.17],[-.2,1.075,.27],[-.27,1.06,.3]],.0125,S,10,40),
   ...[-1,1].map(z=>tube([[-.29,1.057,z*.305],[-.19,1.075,z*.267]],.018,0x54382a,10,4)),...[-1,1].map(z=>tube([[-.17,1.06,z*.26],[-.22,1.035,z*.3],[-.27,1.02,z*.33]],.006,S,5,6)),
   ell(.027,.022,.027,-.13,1.09,.2,0xc9a545,12),cyl(.01,.01,.03,-.13,1.07,.2,0x555555),tube([[-.17,1.06,-.25],[.02,1.16,-.16],[.07,.98,-.04],[.03,.7,0]],.004,0x1c1e20,5,16),box(.05,.06,.05,.12,.86,0,0x222222),ell(.02,.032,.032,.15,.86,0,0xfdf8e6,8));
  // wire basket
  const bx=.25,by=.77,W=.19,L=.14,hh=.25,k=0x1d2022;for(let j=0;j<5;j++){const y=by+j*hh/4,s=.86+.14*j/4,r=j==4?.006:.0025,c=[[bx-L*s,y,-W*s],[bx+L*s,y,-W*s],[bx+L*s,y,W*s],[bx-L*s,y,W*s]];for(let i=0;i<4;i++)o.push(rod(c[i],c[(i+1)%4],r,k,4))}
  for(let i=0;i<9;i++){const z=-W+i*W/4;for(const e of[-1,1])o.push(rod([bx+e*L*.86,by,z*.86],[bx+e*L,by+hh,z],.002,k,3));o.push(rod([bx-L*.86,by,z*.86],[bx+L*.86,by,z*.86],.002,k,3))}for(let i=1;i<7;i++){const x=-L+i*L/3.5;for(const e of[-1,1])o.push(rod([bx+x*.86,by,e*W*.86],[bx+x,by+hh,e*W],.002,k,3));o.push(rod([bx+x*.86,by,-W*.86],[bx+x*.86,by,W*.86],.002,k,3))}
  // mudguard
  const a=[];for(let i=0;i<=10;i++){const t=.5+i/10*2.1;a.push([.18+Math.cos(t)*.38,WR+Math.sin(t)*.38,0])}o.push(tube(a,.018,0x25282a,5,16));return merge(o)}
export const crank=()=>merge([col(new THREE.TorusGeometry(.085,.008,6,24),0x9a9ea0),...[0,1].map(i=>{const s=i?-1:1;return rod([0,0,s*.075],[s*.17,0,s*.085],.011,0xaeb2b4,6)}),...[0,1].map(i=>{const s=i?-1:1;return box(.09,.022,.09,s*.17,0,s*.13,0x1b1d1f)})]);
