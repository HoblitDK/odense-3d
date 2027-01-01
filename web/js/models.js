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
  const n=near?(v==3?110:165):26,q=new THREE.Quaternion(),e=new THREE.Euler();
  for(let i=0;i<n;i++){const u=R()*2-1,a=R()*6.283,rr=(.5+.5*R()**.6);let x,y,z,sz;
    if(v==3){const t=(i+R())/n;y=1.4+t*(H-1.2);const r=(1-t)*cr*1.05*rr+.1;x=Math.cos(a)*r;z=Math.sin(a)*r;sz=(1.5-.8*t)*(near?1:1.9)}
    else{const k=Math.sqrt(1-u*u);const lump=.86+.14*Math.sin(a*3+v+u*4);x=Math.cos(a)*k*cr*rr*lump;z=Math.sin(a)*k*cr*rr*lump;y=cy+u*ry*rr*(u<0?.72:1);sz=(1.15+R()*.6)*(near?1.05:2.4)*(cr/3.3)}
    const g=new THREE.PlaneGeometry(sz,sz);e.set(R()*6.28,R()*6.28,R()*6.28);g.applyQuaternion(q.setFromEuler(e));g.translate(x,y,z);
    const N=g.attributes.normal,p=g.attributes.position;for(let j=0;j<4;j++){const v3=new THREE.Vector3(p.getX(j)/cr,(p.getY(j)-cy)/ry+.35,p.getZ(j)/cr).normalize();N.setXYZ(j,v3.x,v3.y,v3.z)}
    const d=Math.min(1,Math.hypot(x/cr,(y-cy)/ry,z/cr)),b=.45+.55*d*(.75+.25*(y-cy)/ry);L.push(col(g,new THREE.Color(b,b,b)))}
  return{trunk:merge(T),leaf:merge(L)}}
export function bush(v){let s=v*31+5;const R=()=>(s=(s*16807)%2147483647)/2147483647,L=[];for(let i=0;i<26;i++){const u=R(),a=R()*6.28,k=Math.sqrt(1-u*u),x=Math.cos(a)*k*.62,z=Math.sin(a)*k*.62,y=.12+u*.78,g=new THREE.PlaneGeometry(.75,.75);g.rotateX(R()*6);g.rotateY(R()*6);g.translate(x,y,z);const N=g.attributes.normal,p=g.attributes.position;for(let j=0;j<4;j++){const w=new THREE.Vector3(p.getX(j),p.getY(j),p.getZ(j)).normalize();N.setXYZ(j,w.x,w.y,w.z)}const b=.5+.5*u;L.push(col(g,new THREE.Color(b,b,b)))}return merge(L)}
export function grassy(){const L=[];for(let i=0;i<3;i++){const g=new THREE.PlaneGeometry(.9,.75);g.translate(0,.36,0);g.rotateY(i*1.05);const n=g.attributes.normal;for(let j=0;j<4;j++)n.setXYZ(j,0,1,0);L.push(col(g,0xffffff))}return merge(L)}
// ---------- cars ---------- length along +x
export function car(t){ // 0 hatch,1 estate/suv,2 van
  const P=[{L:4.05,W:.88,H:1.48,b:.84,ws:[.62,.05],re:[-1.62,-1.3]},{L:4.6,W:.92,H:1.62,b:.92,ws:[.72,.12],re:[-2.05,-1.75]},{L:5.1,W:.97,H:2.15,b:1.1,ws:[1.35,.95],re:[-2.45,-2.4]}][t],h=P.L/2,body=[],det=[];
  const s=(x,hw,y0,y1)=>[x,(y1-y0)/2,hw,(y1+y0)/2,0];
  const sec=[s(-h,P.W*.8,.34,P.b*.86),s(-h+.07,P.W*.93,.26,P.b*.98),s(-h+.35,P.W*.99,.2,P.b*1.02),s(-.6,P.W,.18,P.b*1.02),s(P.ws[0]+.1,P.W,.18,P.b*1.0),s(h-.55,P.W*.97,.18,P.b*.93),s(h-.13,P.W*.88,.24,P.b*.8),s(h,P.W*.7,.32,P.b*.62)];
  body.push(loft(sec,'x',0xffffff,20,.42));
  const ro=P.H,a=P.ws,b=P.re,g=P.b*.94;// greenhouse: dark glass loft plus roof
  const cab=(k,c,e)=>{const V=[[b[0]-e,g,P.W*.93],[b[1]-e*.4,ro-.05,P.W*.76],[a[1]+e*.4,ro-.05,P.W*.76],[a[0]+e+.32,g,P.W*.93]];const pos=[],add=(...q)=>{const[A,B,CC,D]=q;pos.push(...A,...B,...CC,...A,...CC,...D)};const p=(v,z)=>[v[0],v[1]+k,z*v[2]];
    add(p(V[0],1),p(V[3],1),p(V[2],1),p(V[1],1));add(p(V[3],-1),p(V[0],-1),p(V[1],-1),p(V[2],-1));add(p(V[3],1),p(V[3],-1),p(V[2],-1),p(V[2],1));add(p(V[0],-1),p(V[0],1),p(V[1],1),p(V[1],-1));add(p(V[1],1),p(V[2],1),p(V[2],-1),p(V[1],-1));
    const G=new THREE.BufferGeometry();G.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));G.setAttribute('uv',new THREE.Float32BufferAttribute(new Float32Array(pos.length/3*2),2));G.computeVertexNormals();return col(G,c)};
  det.push(cab(0,0x10161a,0));
  body.push(loft([[b[1]-.1,.05,P.W*.7,ro-.03],[b[1]+.15,.06,P.W*.78,ro-.01],[a[1]-.15,.06,P.W*.78,ro-.01],[a[1]+.05,.045,P.W*.72,ro-.035]],'x',0xffffff,12,.5));
  for(const z of[-1,1]){const zz=z*P.W*.855;body.push(rod([a[0]+.3,g,z*P.W*.92],[a[1],ro-.04,z*P.W*.77],.035,0xffffff,5),rod([b[0],g,z*P.W*.92],[b[1],ro-.04,z*P.W*.77],.05,0xffffff,5));const mx=(a[1]+b[1])/2;body.push(rod([mx+.05,g,z*P.W*.935],[mx,ro-.05,z*P.W*.775],.035,t==2?0xffffff:0x15181a,5));body.push(box(.14,.11,.2,a[0]+.02,g+.1,z*(P.W+.12),0xffffff));
    if(t==2)body.push(box(h+1,.62,.03,-1.1,g+.36,z*P.W*.86,0xffffff));
    det.push(box(.3,.13,.16,h-.16,P.b*.68,z*P.W*.62,0xeef2f4),box(.1,.2,.13,-h+.06,P.b*.78,z*P.W*.74,0xa01515),box(.16,.025,.03,-.3,P.b*.82,z*(P.W+.0),0x222222))}
  det.push(box(.05,.12,.52,h-.01,.42,0,0xf4f4ee),box(.05,.12,.52,-h+.0,.5,0,0xf4f4ee),box(.06,.16,1.1,h-.02,.3,0,0x14171a));
  const wr=t==2?.34:.315;for(const x of[h-.83,-h+.8])for(const z of[-1,1]){det.push(col(new THREE.CylinderGeometry(wr,wr,.22,18).rotateX(Math.PI/2).translate(x,wr,z*(P.W-.1)),0x131415),col(new THREE.CylinderGeometry(wr*.64,wr*.6,.23,10).rotateX(Math.PI/2).translate(x,wr,z*(P.W-.095)),0xa9adb0),col(new THREE.CylinderGeometry(wr*1.18,wr*1.18,.05,18).rotateX(Math.PI/2).translate(x,wr+.01,z*(P.W-.02)),0x0c0d0e))}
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
  add(loft([[1.53,.03,.03,.01],[1.545,.07,.055,.02],[1.6,.09,.07,.01],[1.67,.1,.078,0],[1.73,.09,.07,-.005],[1.765,.045,.035,-.005]],'y',sk,12),0,0,3);add(ell(.018,.022,.014,.1,1.625,0,sk,6),0,0,3);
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
