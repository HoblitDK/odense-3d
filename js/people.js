// People built in code: smooth bodies meshed from distance fields, one shader for cloth, skin, hair and faces, and a gait without foot sliding.
// x is forward, y up, z to the right. Standing height 1.80; arms are modelled 40 degrees out and lowered in the shader.
import * as THREE from 'three';
import {mergeGeometries,mergeVertices} from 'three/addons/utils/BufferGeometryUtils.js';
import {loft,tube,ell} from './models.js';
const H=Math.hypot,cl=(x,a=0,b=1)=>x<a?a:x>b?b:x,ss=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)},A0=.7,SY=1.425,SZ=.166,cA=Math.cos(A0),sA=Math.sin(A0);
export const HIP=.93,KNEE=.5,ANK=.085;
// ---- distance fields
const smin=(a,b,k)=>{const h=Math.max(k-Math.abs(a-b),0)/k;return Math.min(a,b)-h*h*k*.25},smax=(a,b,k)=>-smin(-a,-b,k);
const el=(x,y,z,cx,cy,cz,a,b,c)=>{x-=cx;y-=cy;z-=cz;const k=H(x/a,y/b,z/c),l=H(x/a/a,y/b/b,z/c/c);return l<1e-6?-Math.min(a,b,c):k*(k-1)/l};
const cap=(x,y,z,A,B,ra,rb)=>{const bx=B[0]-A[0],by=B[1]-A[1],bz=B[2]-A[2];x-=A[0];y-=A[1];z-=A[2];const t=cl((x*bx+y*by+z*bz)/(bx*bx+by*by+bz*bz));return H(x-bx*t,y-by*t,z-bz*t)-ra-(rb-ra)*t};
// smooth column of superelliptic sections [y, depth, width, x offset]
const curve=K=>{const n=K.length,S=K.map((k,i)=>{const a=K[Math.max(0,i-1)],b=K[Math.min(n-1,i+1)];return[1,2,3].map(j=>(b[j]-a[j])/(b[0]-a[0]))});return y=>{if(y<=K[0][0])return K[0].slice(1);if(y>=K[n-1][0])return K[n-1].slice(1);let i=0;while(K[i+1][0]<y)i++;const h=K[i+1][0]-K[i][0],t=(y-K[i][0])/h,u=t*t,v=u*t;return[1,2,3].map(j=>(2*v-3*u+1)*K[i][j]+(v-2*u+t)*h*S[i][j-1]+(3*u-2*v)*K[i+1][j]+(v-u)*h*S[i+1][j-1])}};
const col2=(K,e=2.3,z0=0)=>{const c=curve(K);return(x,y,z)=>{const[a,b,o]=c(y),X=(x-o)/a,Z=(z-z0)/b,k=(Math.abs(X)**e+Math.abs(Z)**e)**(1/e),l=H(X/a,Z/b);return l<1e-5?-Math.min(a,b):k*(k-1)/l}};
// ---- meshing: surface nets on a grid with a sample plane at z=0, vertices pulled onto the surface
const grad=(f,p,e=.0015)=>{const[x,y,z]=p,g=[f(x+e,y,z)-f(x-e,y,z),f(x,y+e,z)-f(x,y-e,z),f(x,y,z+e)-f(x,y,z-e)],l=H(...g)||1;return[g[0]/l,g[1]/l,g[2]/l,l/2/e]};
function net(f,lo,hi,d){const n=[0,1,2].map(i=>Math.ceil((hi[i]-lo[i])/d[i])+4),[X,Y,Z]=n,o=[lo[0]-d[0],lo[1]-d[1],lo[2]<0&&hi[2]>0?-Math.ceil(1-lo[2]/d[2])*d[2]:lo[2]-d[2]],V=new Float32Array(X*Y*Z),at=(i,j,k)=>(i*Y+j)*Z+k,P=[],id=new Int32Array(X*Y*Z).fill(-1),T=[];
  for(let i=0;i<X;i++)for(let j=0;j<Y;j++)for(let k=0;k<Z;k++)V[at(i,j,k)]=f(o[0]+i*d[0],o[1]+j*d[1],o[2]+k*d[2])||1e-9;
  for(let i=0;i<X-1;i++)for(let j=0;j<Y-1;j++)for(let k=0;k<Z-1;k++){let s=[0,0,0],c=0;const g=(a,b)=>{const u=V[at(i+a[0],j+a[1],k+a[2])],v=V[at(i+b[0],j+b[1],k+b[2])];if(u<0==v<0)return;const t=u/(u-v);c++;for(let q=0;q<3;q++)s[q]+=a[q]+(b[q]-a[q])*t};
    for(const a of[0,1])for(const b of[0,1]){g([0,a,b],[1,a,b]);g([a,0,b],[a,1,b]);g([a,b,0],[a,b,1])}if(!c)continue;const p=[o[0]+(i+s[0]/c)*d[0],o[1]+(j+s[1]/c)*d[1],o[2]+(k+s[2]/c)*d[2]];
    for(let q=0;q<3;q++){const v=f(...p),G=grad(f,p),m=cl(v/Math.max(.4,G[3]),-d[0]*.4,d[0]*.4);p[0]-=G[0]*m;p[1]-=G[1]*m;p[2]-=G[2]*m}id[at(i,j,k)]=P.length;P.push(p)}
  const D=(a,b)=>H(a[0]-b[0],a[1]-b[1],a[2]-b[2]),quad=(a,b,c,e,fl)=>{if(Math.min(a,b,c,e)<0)return;const q=fl?[e,c,b,a]:[a,b,c,e],[A,B,C,E]=q.map(i=>P[i]);D(A,C)<D(B,E)?T.push([A,B,C],[A,C,E]):T.push([A,B,E],[B,C,E])};
  for(let i=1;i<X-1;i++)for(let j=1;j<Y-1;j++)for(let k=1;k<Z-1;k++){const s=V[at(i,j,k)]<0,c=(a,b,e)=>id[at(i-a,j-b,k-e)];
    if(s!=V[at(i+1,j,k)]<0)quad(c(0,1,1),c(0,0,1),c(0,0,0),c(0,1,0),!s);if(s!=V[at(i,j+1,k)]<0)quad(c(1,0,1),c(1,0,0),c(0,0,0),c(0,0,1),!s);if(s!=V[at(i,j,k+1)]<0)quad(c(1,1,0),c(0,1,0),c(0,0,0),c(1,0,0),!s)}return T}
// cut the mesh along g=0 for crisp hems and cuffs, keep g>0
const clip=(T,g)=>{const o=[];for(const t of T){const v=t.map(p=>g(...p));if(v.every(x=>x>=0)){o.push(t);continue}if(v.every(x=>x<0))continue;const q=[];for(let i=0;i<3;i++){const a=t[i],b=t[(i+1)%3],u=v[i],w=v[(i+1)%3];if(u>=0)q.push(a);if(u>=0!=w>=0){const k=u/(u-w);q.push([0,1,2].map(j=>a[j]+(b[j]-a[j])*k))}}for(let i=2;i<q.length;i++)o.push([q[0],q[i-1],q[i]])}return o};
// ---- parts. info = [slot, option, shade, head weight], skin = [joint1, joint2, joint3, side]
// slots: 1 top, 2 legs, 3 skin, 4 hair, 5 shoe, 6 hat, 7 bag, 8 head, 9 accent, 10 helmet
const NO=()=>[0,0,0,0];
function part(src,f,slot,{opt=0,sk=NO,hd=0,ao,bd}={}){const P=[],N=[],I=[],S=[],B=[],M=new Map(),put=(q,m)=>{let s=1;if(ao)s=.5+.5*cl(ao(q[0]+m[0]*.05,q[1]+m[1]*.05,q[2]+m[2]*.05)/.045);return[q,m,[slot,opt,s,hd],sk(...q),bd?bd(...q):q]},add=v=>{P.push(...v[0]);N.push(...v[1]);I.push(...v[2]);S.push(...v[3]);B.push(...v[4])};
  if(Array.isArray(src))for(const t of src)for(const q of t){let v=M.get(q);if(!v)M.set(q,v=put(q,grad(f,q,.004).slice(0,3)));add(v)}else{const g=src.index?src.toNonIndexed():src,p=g.attributes.position.array,n=g.attributes.normal.array;for(let i=0;i<p.length;i+=3)add(put([...p.slice(i,i+3)],[...n.slice(i,i+3)]))}
  const g=new THREE.BufferGeometry(),F=(k,a,z)=>g.setAttribute(k,new THREE.Float32BufferAttribute(a,z));F('position',P,3);F('normal',N,3);F('info',I,4);F('skn',S,4);F('bnd',B,3);return g}
const join=l=>{const g=mergeVertices(mergeGeometries(l),1e-5);g.tris=g.index.count/3;return g};
const armN=(y,z)=>(Math.abs(z)-SZ)*cA+(y-SY)*sA,armT=(y,z)=>(SY-y)*cA+(Math.abs(z)-SZ)*sA,arm=(t,s,x=0,o=0)=>[x,SY-t*cA+o*sA,s*(SZ+t*sA+o*cA)];
// hairline height by angle from the nose, also in the shader
const line=a=>1.757-.03*ss(.6,1.05,a)-.062*ss(1.05,1.3,a)+.035*ss(1.42,1.52,a)-.07*ss(1.85,2.15,a)-.03*ss(2.2,3,a);
function face(fem){const j=fem?.9:1;return(x,y,z)=>{const q=Math.abs(z);let d=smin(el(x,y,z,-.012,1.703,0,.098,.093,.0765),el(x,y,z,.02,1.645,0,.07,.088,.061*(fem?.96:1)),.03);d=smin(d,el(x,y,z,.06,1.585,0,.03,.021,.027*j),.035);d=smin(d,cap(x,y,q,[-.005,1.607,.046*j],[.055,1.58,.014],.017,.016),.03);
  d=smin(d,cap(x,y,q,[.083,1.702,.012],[.066,1.701,.048],.009*j,.009*j),.02);d=smin(d,el(x,y,q,.058,1.652,.036,.027,.024,.024),.025);d=smax(d,-el(x,y,q,.104,1.682,.032,.019,.0125,.02),.016);d=smin(d,el(x,y,q,.072,1.682,.032,.0125,.0125,.0135),.006);
  d=smin(d,cap(x,y,z,[.086,1.692,0],[.106*(fem?.985:1),1.649,0],.0065,.0095*j),.012);d=smin(d,el(x,y,q,.096,1.645,.009*j,.01,.0075,.0075),.008);d=smin(d,el(x,y,z,.083,1.622,0,.0125,.007,.022),.009);return smin(d,el(x,y,z,.081,1.611,0,.0125,.0065,.019),.007)}}
// head: rays from the centre, denser on the face
function headMesh(fem,short,C=22,R=14){const f0=face(fem),cy=1.672,th=(x,y,z)=>(short??.011)*ss(-.004,.03,y-line(Math.atan2(Math.abs(z),x))),f=(x,y,z)=>f0(x,y,z)-th(x,y,z),P=[];
  for(let j=0;j<=R;j++){const t=j/R*2-1,v=(t*.55+t*t*t*.45)*Math.PI/2*-1,ro=[];for(let i=0;i<C;i++){const u=i/C*2-1,a=Math.sign(u)*Math.abs(u)**1.45*Math.PI,d=[Math.cos(v)*Math.cos(a),Math.sin(v),Math.cos(v)*Math.sin(a)];let r=.16;for(let k=0;k<40;k++)r-=f(d[0]*r,cy+d[1]*r,d[2]*r)*.75;ro.push([d[0]*r,cy+d[1]*r,d[2]*r])}P.push(ro)}
  const T=[];for(let j=0;j<R;j++)for(let i=0;i<C;i++){const k=(i+1)%C,a=P[j][i],b=P[j][k],c=P[j+1][k],d=P[j+1][i];if(j)T.push([a,b,d]);if(j)T.push([b,c,d]);else T.push([a,c,d])}return[T.map(t=>{const[a,b,c]=t,n=new THREE.Vector3().subVectors(new THREE.Vector3(...b),new THREE.Vector3(...a)).cross(new THREE.Vector3(...c).sub(new THREE.Vector3(...a)));return n.x*a[0]+n.y*(a[1]-cy)+n.z*a[2]<0?[a,c,b]:t}),f]}
const shell=(a,b,c)=>(x,y,z)=>el(x,y,z,-.012,1.702,0,a,b,c);
const hairs={
  long:bot=>{const s=shell(.117,.112,.095),K=col2([[bot-.03,.02,.055,-.085],[bot+.05,.042,.085,-.075],[1.56,.05,.09,-.055],[1.66,.06,.09,-.04],[1.72,.05,.08,-.03]],2.2);const f=(x,y,z)=>{const q=Math.abs(z);let d=smin(s(x,y,z),smax(smax(K(x,y,z),bot-y,.03),y-1.72,.02),.03);d=smin(d,cap(x,y,q,[.018,1.72,.078],[-.012,bot+.05,.082],.02,.013),.025);d=smax(d,-el(x,y,z,.115,1.655,0,.108,.1,.073),.014);return smax(d,-el(x,y,z,-.005,1.5,0,.055,.1,.055),.01)};return[net(f,[-.17,bot-.06,-.14],[.15,1.86,.14],[.036,.045,.036]),f]},
  vol:()=>{const f=(x,y,z)=>{let d=smin(el(x,y,z,-.012,1.73,0,.112,.081,.0885),el(x,y,z,.045,1.779,.01,.052,.024,.055),.03);d=smax(d,-el(x,y,z,.125,1.685,0,.1,.075,.1),.012);return smax(d,1.705-y-.25*x,.02)};return[net(f,[-.16,1.64,-.13],[.14,1.86,.13],[.037,.033,.037]),f]},
  bun:()=>{const f=(x,y,z)=>smin(el(x,y,z,-.128,1.765,0,.043,.04,.045),el(x,y,z,-.085,1.745,0,.04,.04,.04),.02);return[net(f,[-.2,1.68,-.08],[-.03,1.84,.08],[.028,.028,.028]),f]},
  beanie:()=>{const f0=(x,y,z)=>smin(shell(.114,.12,.092)(x,y,z),el(x,y,z,-.05,1.785,0,.07,.045,.06),.03),f=(x,y,z)=>f0(x,y,z)-.006*ss(.055,.04,y-1.712-.22*x)*ss(-.03,.012,y-1.712-.22*x);return[clip(net(f,[-.16,1.62,-.14],[.16,1.88,.14],[.037,.036,.037]),(x,y)=>y-1.712-.22*x),f]},
  cap:()=>{const f=(x,y,z)=>el(x,y,z,-.012,1.712,0,.115,.103,.0925);return[clip(net(f,[-.16,1.62,-.14],[.16,1.88,.14],[.04,.036,.04]),(x,y)=>y-1.728-.08*x),f]},
  helmet:()=>{const f=(x,y,z)=>smin(el(x,y,z,-.012,1.722,0,.14,.112,.112),el(x,y,z,-.06,1.715,0,.1,.085,.095),.04);return[clip(net(f,[-.2,1.6,-.15],[.18,1.88,.15],[.024,.024,.024]),(x,y)=>y-1.722-.16*x+.9*Math.max(0,-x-.05)*.3),f]}};
function head(fem,opts,short,C,R){const L=[],[T,f]=headMesh(fem,short,C,R);L.push(part(T,f,8,{hd:1}));for(const s of[-1,1])L.push(part(ell(.017,.029,.0075,0,0,0,0,7).rotateY(s*.28).rotateZ(-.15).translate(-.008,1.668,s*.0775),0,3,{hd:1}));
  L.push(part(loft([[1.455,.06,.064,-.022],[1.52,.052,.053,-.012],[1.6,.05,.049,0]].map(k=>[k[0],k[1]*(fem?.86:1),k[2]*(fem?.84:1),k[3]]),'y',0,12),0,3,{hd:0,ao:(x,y)=>y>1.53?.015:.04}));
  opts.forEach(([k,...a],i)=>{const[t,g]=hairs[k](...a),opt=i+1;L.push(part(t,g,k=='beanie'||k=='cap'?6:k=='helmet'?10:4,{opt,hd:1}));if(k=='cap')L.push(part(ell(.08,.006,.07,0,0,0,0,12).rotateZ(-.16).translate(.098,1.736,0),0,6,{opt,hd:1}));
    if(k=='helmet')for(const s of[-1,1])L.push(part(tube([[.03,1.74,s*.083],[.022,1.66,s*.0775],[.03,1.59,s*.055],[.035,1.56,0]],.004,0,4,8),0,7,{opt,hd:1}))});return L}
// ---- clothes
const MAN=[[.7,.118,.168,0],[.88,.124,.174,-.004],[1,.114,.158,.002],[1.12,.112,.153,.006],[1.26,.124,.171,.008],[1.37,.12,.168,.002],[1.44,.095,.128,-.008],[1.5,.068,.078,-.014],[1.54,.057,.06,-.012]],
  WOM=[[.7,.12,.172,0],[.88,.124,.174,-.006],[1,.1,.145,0],[1.1,.092,.128,.004],[1.2,.106,.143,.012],[1.29,.122,.155,.02],[1.38,.105,.143,.004],[1.44,.082,.11,-.008],[1.5,.056,.064,-.014],[1.54,.048,.05,-.012]];
const arms=(x,y,z,fem,g,to=.62)=>{const q=Math.abs(z),k=fem?.84:1;return smin(cap(x,y,q,arm(0,1),arm(.3,1),.05*k+g,.042*k+g),cap(x,y,q,arm(.3,1),arm(to,1,.006),.042*k+g,.031*k+g*.9),.02)};
function top({fem,hem,g,ga=g,flare=0,cuff=.565}){const K=(fem?WOM:MAN).map(([y,a,b,o])=>[y,a+g,b+g,o]);if(flare)K.splice(0,2,[hem-.05,.135+flare,.185+flare,0],[(hem+.95)/2,.13+flare*.5,.18+flare*.5,0],[.95,.116+g,.166+g,0]);const t=col2(K),sz=fem?.93:1;
  const tr=(x,y,z)=>smin(t(x,y,z),cap(x,y,Math.abs(z),[-.016,1.525,.035],[-.006,1.437,.15],.034+g*.5,.037+g*.5),.05),f=(x,y,z)=>smin(smax(tr(x,y,z),y-1.53,.01),arms(x,y,z/sz,fem,ga),.045);
  return{f,tr,T:clip(net(f,[-.3,hem-.12,-.68],[.3,1.62,.68],[.054,.08,.053]),(x,y,z)=>Math.min(y-hem,armN(y,z/sz)<-.085?1:cuff-armT(y,z/sz))),
    sk:(x,y,z)=>{const w=ss(-.035,.045,tr(x,y,z)-arms(x,y,z/sz,fem,ga))*ss(.09,.15,Math.abs(z));if(w>0&&y>.96)return[w,ss(.24,.36,armT(y,z/sz)),0,Math.sign(z)*2];return[ss(.96,.8,y),0,0,ss(-.13,.13,z)*2-1]}}}
const legK=(fem,g,bare)=>{const k=fem?.95:1;return bare?[[.03,.034,.032,-.004],[.1,.034,.032,-.004],[.2,.044,.041,-.01],[.34,.056,.05,-.014],[.44,.05,.047,-.004],[.5,.054,.05,.004],[.62,.066,.062,.002],[.8,.084,.08,0],[.9,.09,.085,0]]:[[.03,.05*k+g,.045*k+g,.006],[.12,.049*k+g,.045*k+g,-.002],[.34,.058*k+g,.053*k+g,-.01],[.5,.059*k+g,.055*k+g,.004],[.64,.072*k+g,.067*k+g,.002],[.8,.087*k+g*.6,.083*k+g*.4,0],[.9,.093*k,.086,0]]};
function legs({fem,g=0,bare,hi=1.02,lo=.055}){const l=col2(legK(fem,g,bare),2.1,0),p=col2([[.76,.1,.13,0],[.86,.117,.168,-.006],[.95,.108,.155,-.002],[1.05,.095,.14,0]]),leg=(x,y,z)=>{const q=Math.abs(z)-.089+(.9-y)*.008;return smax(l(x,y,q),y-.93,.03)},f=(x,y,z)=>smax(smin(leg(x,y,z),smax(p(x,y,z),.8-y,.04),.03),y-hi,.01);
  return{f,T:clip(net(f,[-.2,-.06,-.28],[.2,1.1,.28],[.047,.085,.045]),(x,y,z)=>Math.min(y-lo-.1*Math.max(0,x-.02),hi-.01-y)),sk:(x,y,z)=>[ss(.98,.85,y),ss(.57,.43,y),0,cl(z/.045,-1,1)]}}
const hand=(x,y,z,fem)=>{const s=fem?.9:1,q=Math.abs(z),t=armT(y,q),n=(q-SZ)*cA+(y-SY)*sA;let d=el(x,t,n,.006,.612,0,.037*s,.05*s,.0155*s);d=smin(d,el(x,t,n+.008,.008,.68,0,.033*s,.05*s,.0125*s),.016);d=smin(d,cap(x,t,n,[.028,.6,-.004],[.05,.662,-.016],.0125*s,.009*s),.01);return smin(d,cap(x,t,n,[.006,.5,0],[.006,.58,0],.03*s,.025*s),.02)};
const shoe=(fem,s)=>{const k=fem?.9:1;return loft([[-.072,.026,.026,.036],[-.055,.045,.036,.047],[-.01,.052*1,.038,.053],[.045,.041,.041,.043],[.1,.03,.046,.032],[.15,.024,.041,.026],[.18,.012,.022,.019]].map(([x,a,b,o])=>[x*k,a,b*k,o,0]),'x',0,10,.78).rotateY(-s*.1).translate(0,0,s*.084)};
const rbox=(c,h,r)=>(x,y,z)=>{const a=Math.abs(x-c[0])-h[0]+r,b=Math.abs(y-c[1])-h[1]+r,d=Math.abs(z-c[2])-h[2]+r;return H(Math.max(a,0),Math.max(b,0),Math.max(d,0))+Math.min(Math.max(a,b,d),0)-r};
const bags={back:()=>{const b=rbox([-.19,1.24,0],[.07,.2,.135],.05),b2=rbox([-.245,1.16,0],[.045,.1,.105],.035),f=(x,y,z)=>smin(b(x,y,z),b2(x,y,z),.015);return[part(net(f,[-.36,.98,-.2],[-.06,1.5,.2],[.06,.075,.06]),f,7,{opt:3})]},
  tote:()=>{const s=1,f=(x,y,z)=>{const t=armT(y,z),n=(Math.abs(z)-SZ)*cA+(y-SY)*sA;return z*s<0?1:rbox([.01,1.0,0],[.15,.17,.045],.03)(x,t,n)},sk=()=>[1,1,0,2];return[part(net(f,[-.2,.4,.55],[.22,.95,1.15],[.085,.08,.08]),f,7,{opt:3,sk}),...[-1,1].map(e=>part(tube([arm(.85,1,-.06,e*.02),arm(.74,1,-.03,e*.012),arm(.69,1,.01,0),arm(.74,1,.05,e*.012),arm(.85,1,.08,e*.02)],.005,0,3,6),0,7,{opt:3,sk}))]},
  cross:()=>{const f=rbox([.05,.9,-.205],[.115,.08,.04],.03);return[part(net(f,[-.12,.77,-.3],[.22,1.03,-.1],[.06,.05,.045]),f,7,{opt:3})]}};
// the six pedestrian models: clothes, two head options each, one bag each
export const KIND=[{hem:.84,g:.016,ga:.012,hair:[['vol'],['beanie']],bag:'back',col:1,top:0,leg:.006},{hem:.88,g:.012,cuff:.2,tee:1,hair:[['vol'],['cap']],bag:'tote',top:1,leg:.006},{hem:.56,g:.02,ga:.014,flare:.02,hair:[['vol'],['beanie']],bag:'tote',scarf:1,top:2},
  {fem:1,hem:.86,g:.016,ga:.011,hair:[['long',1.4],['bun']],bag:'back',hood:1,top:0,leg:-.006},{fem:1,hem:.5,g:.016,ga:.012,flare:.02,hair:[['long',1.43],['beanie']],bag:'cross',scarf:1,top:2,leg:-.008},{fem:1,hem:.5,g:.006,ga:.006,flare:.055,hair:[['bun'],['long',1.56]],bag:'cross',top:3,bare:1}];
const done=[];export const person=i=>done[i]??=build(i);
function build(i){const k=KIND[i],fem=k.fem,t=top(k),l=legs({fem,g:k.leg||0,bare:k.bare,lo:k.bare?.05:.05}),all=(x,y,z)=>Math.min(t.f(x,y,z),y<k.hem-.01||y<.8?l.f(x,y,z):1),L=[];
  L.push(part(t.T,t.f,1,{sk:t.sk,ao:all}),part(l.T,l.f,2,{sk:l.sk,ao:(x,y,z)=>Math.min(l.f(x,y,z),y>k.hem-.09?.012+(k.hem-y)*.35:1)}));
  const hs=(x,y,z)=>{const w=k.tee?smin(arms(x,y,z,fem,-.006,.58),hand(x,y,z,fem),.02):hand(x,y,z,fem);return w},sz=fem?.93:1,hf=(x,y,z)=>hs(x,y,z/sz),hk=k.tee?.15:.535;
  L.push(part(clip(net(hf,[-.09,.7,-.76],[.12,k.tee?1.46:1.12,.76],k.tee?[.035,.055,.035]:[.03,.033,.03]),(x,y,z)=>armT(y,z/sz)-hk),hf,3,{sk:(x,y,z)=>[1,ss(.24,.36,armT(y,z/sz)),0,Math.sign(z)*2]}));
  for(const s of[-1,1])L.push(part(shoe(fem,s),0,5,{sk:()=>[1,1,1,s]}));
  if(k.scarf)L.push(part(new THREE.TorusGeometry(.066,.027,5,12).rotateX(Math.PI/2).scale(1,1.25,1).rotateZ(-.2).translate(-.006,1.515,0),0,9));else if(!k.tee&&!k.bare)L.push(part(loft([[1.47,.076,.086,-.014],[1.51,.067,.07,-.012],[1.55,.064,.065,-.01],[1.552,.05,.05,-.01]].map(q=>[q[0],q[1]*(fem?.88:1),q[2]*(fem?.86:1),q[3]]),'y',0,14),0,1));
  if(k.hood){const f=(x,y,z)=>el(x,y,z,-.088,1.475,0,.05,.055,.095);L.push(part(net(f,[-.18,1.38,-.14],[0,1.58,.14],[.035,.035,.035]),f,1))}
  L.push(...head(fem,k.hair),...bags[k.bag]());return join(L)}
// a figure in a long coat for the bronze statues: arms lowered here, no joints
export function figure(){const g=mergeGeometries([person(2)]).toNonIndexed(),{position:p,normal:n,skn:k,info:f}=g.attributes,P=[],N=[];for(let i=0;i<p.count;i++){if(f.getY(i-i%3)>1)continue;const v=[p,n].map((a,j)=>{let y=a.getY(i),z=a.getZ(i);const w=k.getW(i);if(Math.abs(w)>1.5){const s=Math.sign(w),t=s*.6*k.getX(i),c=Math.cos(t),q=Math.sin(t),Y=j?0:SY,Z=j?0:s*SZ;y-=Y;z-=Z;[y,z]=[y*c-z*q+Y,y*q+z*c+Z]}return[a.getX(i),y,z]});P.push(...v[0]);N.push(...v[1])}
  const o=new THREE.BufferGeometry();o.setAttribute('position',new THREE.Float32BufferAttribute(P,3));o.setAttribute('normal',new THREE.Float32BufferAttribute(N,3));o.setAttribute('uv',new THREE.Float32BufferAttribute(new Float32Array(P.length/3*2),2));return o}
