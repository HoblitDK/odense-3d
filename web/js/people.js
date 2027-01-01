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
// ---- parts for cyclists, in the joint frames used by Riders
export function riderParts(){const J=(l)=>join(l),K=top({hem:.9,g:.02,ga:.012}),sh=(T,dx,dy)=>T.map(t=>t.map(p=>[p[0]+dx,p[1]+dy,p[2]])),loc=(f,dy)=>(x,y,z)=>f(x,y+dy,z),O=.975;
  const body=(x,y,z)=>smin(smax(K.tr(x,y,z),y-1.53,.01),cap(x,y,Math.abs(z),[0,SY+.005,.1],[0,SY-.008,SZ+.002],.06,.061),.06),torso=part(sh(clip(net(body,[-.25,.8,-.3],[.25,1.62,.3],[.03,.04,.03]),(x,y)=>y-.9),0,-O),loc(body,O),1,{bd:(x,y,z)=>[x,y+O,z]});
  const collar=part(loft([[1.47,.076,.086,-.014],[1.51,.067,.07,-.012],[1.555,.064,.065,-.01],[1.557,.05,.05,-.01]].map(q=>[q[0]-O,...q.slice(1)]),'y',0,16),0,1,{bd:(x,y,z)=>[x,y+O,z]});
  const a2b=o=>(x,y,z)=>{const q=arm(o-y,1,x,z);return q},seg=(f,y0,y1,r,d,c,slot,bd)=>part(clip(net(f,[-r,y0,-r],[r,y1,r],d),c),f,slot,{bd});
  const ua=(x,y,z)=>smin(cap(x,y,z,[0,0,0],[0,-.3,0],.058,.05),el(x,y,z,.0,-.12,.0,.054,.09,.056),.03),fa=(x,y,z)=>smin(cap(x,y,z,[0,0,0],[0,-.11,0],.052,.048),cap(x,y,z,[0,-.11,0],[0,-.3,0],.048,.034),.03);
  const th=(x,y,z)=>smin(cap(x,y,z,[0,0,0],[0,-.43,0],.088,.06),el(x,y,z,-.005,-.15,0,.088,.16,.082),.03),sn=(x,y,z)=>smin(cap(x,y,z,[0,0,0],[0,-.42,0],.06,.044),el(x,y,z,-.016,-.13,0,.055,.11,.053),.03),L3=(z0)=>(x,y,z)=>[x,z0+y,.089+z];
  const hp=(x,y,z)=>smin(el(x,y,z,-.005,-.03,0,.122,.105,.158),el(x,y,z,.03,-.035,0,.115,.085,.145),.04);
  // hand closed round the grip: fingers run along +x, over and under it; the grip axis is diagonal in the palm
  const hnd=m=>{const F=[0,1,2,3].map(i=>{const z=(-.031+i*.0205),l=[.95,1.05,1,.84][i],x=.012-i*.004;return[[x+.012,.022,z],[x+.04*l,.014,z],[x+.047*l,-.01,z+.001],[x+.028*l,-.027,z+.002]]}),f=(x,y,z)=>{z*=m;let d=el(x,y,z,-.028,.02,.0,.05,.0165,.039);d=smin(d,el(x,y,z,-.05,.014,-.012,.035,.017,.022),.015);let e=1;for(const[a,b,c,g]of F)e=Math.min(e,smin(smin(cap(x,y,z,a,b,.0108,.0098),cap(x,y,z,b,c,.0098,.0092),.004),cap(x,y,z,c,g,.0092,.0085),.004));d=smin(d,e,.007);d=smin(d,smin(cap(x,y,z,[-.045,.008,-.03],[-.012,-.006,-.046],.0135,.0115),cap(x,y,z,[-.012,-.006,-.046],[.014,-.018,-.04],.0112,.0092),.005),.01);return smin(d,cap(x,y,z,[-.12,.02,.0],[-.062,.018,0],.0275,.0255),.02)};return J([part(net(f,[-.15,-.06,-.08],[.09,.06,.08],[.0085,.0075,.0068]),f,3,{bd:(x,y,z)=>[x+9,y,z]})])};
  const up=g=>g.translate(0,-1.53,0),hd=head(0,[['helmet'],['long',1.42]],.006,26,18).map(up);
  return{hips:J([part(net(hp,[-.2,-.2,-.24],[.2,.16,.24],[.04,.04,.04]),hp,2,{bd:(x,y,z)=>[x,y+.9,z]})]),torso:J([torso,collar]),head:J(hd),
    thigh:J([seg(th,-.52,.12,.14,[.032,.05,.032],(x,y)=>y+.45,2,L3(.93))]),shin:J([seg(sn,-.5,.09,.1,[.026,.045,.026],(x,y)=>y+.41,2,L3(.5))]),foot:J([part(shoe(0,0).translate(0,-.03,0),0,5,{bd:(x,y,z)=>[x,y+.03,z]})]),
    uarm:J([seg(ua,-.38,.1,.1,[.026,.036,.026],(x,y)=>y+.34,1,a2b(0))]),farm:J([seg(fa,-.36,.08,.08,[.02,.03,.02],(x,y)=>y+.262,1,a2b(.3))]),handR:hnd(1),handL:hnd(-1)}}
// ---- shader
const VS=`attribute vec4 info;attribute vec4 skn;attribute vec3 bnd;attribute vec4 jA;attribute vec4 jB;attribute vec4 jC;attribute vec4 jH;attribute vec4 ca;attribute vec4 cb;varying vec3 vB;varying vec3 vI;flat varying vec4 vA;flat varying vec4 vC;
  void R2(inout vec2 p,inout vec2 n,vec2 o,float a){float c=cos(a),s=sin(a);mat2 m=mat2(c,s,-s,c);p=m*(p-o)+o;n=m*n;}
  void pose(inout vec3 p,inout vec3 n){float s=skn.w,y0=p.y;vB=bnd;vI=info.xyz;vA=ca;vC=cb;if(info.y>.5&&abs(info.y-jH.z)>.1&&abs(info.y-jH.w)>.1){p=vec3(0.);return;}
    if(abs(s)>1.5){float g=sign(s),e=g>0.?jC.x:jC.y;vec4 J=g>0.?jA:jB;R2(p.yz,n.yz,vec2(${SY},g*${SZ}),g*.6*skn.x);R2(p.xy,n.xy,vec2(0.,${SY}-.2966),e*skn.y);R2(p.xy,n.xy,vec2(0.,${SY}),J.w*skn.x);y0=1.45;}
    else if(skn.x>0.){vec3 J=mix(jB.xyz,jA.xyz,.5+.5*s);R2(p.xy,n.xy,vec2(0.,${ANK}),J.z*skn.z);R2(p.xy,n.xy,vec2(0.,${KNEE}),-J.y*skn.y);R2(p.xy,n.xy,vec2(0.,${HIP}),J.x*skn.x);}
    if(info.w>0.){R2(p.xy,n.xy,vec2(-.01,1.56),jH.x*info.w);R2(p.xz,n.xz,vec2(-.01,0.),jH.y*info.w);}
    R2(p.xz,n.xz,vec2(0.),jC.z*smoothstep(1.,1.4,y0));p.y+=jC.w;}`;
const FS=`varying vec3 vB;varying vec3 vI;flat varying vec4 vA;flat varying vec4 vC;
  float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
  float ns(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
  vec3 un(float c){vec3 k=vec3(floor(c/65536.),mod(floor(c/256.),256.),mod(c,256.))/255.;return pow(k,vec3(2.2));}
  float E(float d){return clamp(.5-d/max(fwidth(d),1e-5),0.,1.);} // 1 inside
  float pR=.9,pH=0.;
  vec3 hairC(vec3 p,vec3 h){float a=atan(p.z,p.x+.02);float b=p.y*5.+p.x*4.;return h*(.5+.45*ns(vec3(a*17.,b,1.))+.4*ns(vec3(a*55.,b*1.7,4.))+.35*ns(vec3(a*130.,b*2.5,7.)));}
  vec3 paint(){vec3 p=vB,T=un(vA.x),L=un(vA.y),S=un(vA.z),H=un(vA.w),A=un(vC.x),F=un(vC.y),G=un(vC.z),c=T;float sl=floor(vI.x+.5),q=abs(p.z),st=vC.w,k=mod(st,8.),beard=mod(floor(st/8.),4.),strap=mod(floor(st/32.),4.),boot=mod(floor(st/128.),2.),pat=mod(floor(st/256.),4.);
    float t=(${SY}-p.y)*${cA.toFixed(4)}+(q-${SZ})*${sA.toFixed(4)};float tn=(q-${SZ})*${cA.toFixed(4)}+(p.y-${SY})*${sA.toFixed(4)};bool ar=tn>-.085&&t>.07;
    if(sl==1.){pR=.88;pH=.011*ns(p*vec3(8.,11.,8.))+.004*ns(p*vec3(21.,30.,21.));if(ar)pH+=.006*smoothstep(.12,.0,abs(t-.3))*ns(vec3(p.x*12.,t*55.,2.));else pH+=.006*smoothstep(.12,0.,abs(p.y-1.02))*ns(vec3(p.x*7.,p.y*42.,p.z*7.));
      bool fr=p.x>0.&&!ar;
      if(k<.5){if(fr){float z=E(q-.0035);c=mix(c,T*.35+.02,z);pH-=.003*smoothstep(.016,.004,q);c*=1.-.45*E(abs(q-.1-(p.y-.97)*.3)-.002)*E(abs(p.y-.97)-.06);}c*=1.-.35*E(abs(p.y-.895)-.0015)*float(!ar);c*=1.-.35*E(abs(t-.53)-.0015)*float(ar);}
      else if(k<1.5){if(pat>.5&&pat<1.5)c=mix(c,A,E(abs(fract(p.y*(ar?0.:16.))-.5)-.17)*float(!ar));if(pat>1.5)c=mix(c,A,E(abs(p.y-1.26)-.05)*float(!ar));float nk=length(vec2(p.x+.012-.03*smoothstep(1.52,1.44,p.y),p.z))-.083;if(!ar&&p.y>1.4){c=mix(c,S*.86,E(nk));c*=1.-.22*E(abs(nk-.007)-.0065);}}
      else if(k<2.5){if(fr){float v=E(q-(p.y-1.27)*.25);c=mix(c,A*.8+.1,v);c*=1.-.5*E(abs(q-(p.y-1.27)*.25)-.0025)*float(p.y>1.27);float b=length(vec2(p.z-.035,mod(p.y,.13)-.065));c=mix(c,T*.3,E(b-.009)*float(p.y<1.27));c*=1.-.4*E(abs(p.z+.03)-.0015)*float(p.y<1.27);c*=1.-.4*E(abs(p.y-.93)-.002)*E(abs(q-.12)-.045);}}
      else{if(pat>.5){vec3 g=vec3(p.y*19.,atan(p.z,p.x)*3.5+floor(p.y*19.)*.5,t*9.);vec2 f=fract(g.xy)-.5;c=mix(c,A,E(length(f*vec2(1.,.9))-(pat>1.5?.2:.12)));}float nk=length(vec2(p.x+.012-.05*smoothstep(1.52,1.42,p.y),p.z*.95))-.092;if(!ar&&p.y>1.34){c=mix(c,S*.86,E(nk));c*=1.-.2*E(abs(nk-.005)-.004);}pH+=.012*smoothstep(1.,.7,p.y)*(.5+.5*sin(atan(p.z,p.x)*17.+ns(p*5.)*3.));if(ar)c=mix(c,S,0.);c*=1.-.35*E(abs(p.y-1.06)-.012);}
      if(strap==1.&&!ar){float u=abs(q-.098);if(p.y>1.12&&(p.x>-.05||p.y>1.36)){c=mix(c,G*.8,E(u-.019));pH+=.005*smoothstep(.026,.014,u);}}
      if(strap==2.&&!ar){float u=abs(p.z+.055-(p.y-1.17)*.62*1.);if(p.y>.93&&p.y<1.55){c=mix(c,G*.8,E(u-.012));pH+=.004*smoothstep(.019,.009,u);}}}
    else if(sl==2.){pR=.9;pH=.007*ns(p*vec3(12.,9.,12.))+.006*smoothstep(.13,0.,abs(p.y-.5))*ns(vec3(p.x*9.,p.y*48.,p.z*9.))+.007*smoothstep(.22,.05,p.y)*ns(vec3(p.x*8.,p.y*40.,p.z*8.));if(k>2.5){pH*=.1;pR=.65;}else{c=L*(.9+.25*smoothstep(.35,.7,p.y)*ns(p*6.));c*=1.-.25*E(abs(p.x)-.0018)*float(q>.1);}if(k>2.5)c=L;if(boot>.5){float b=E(p.y-.3);c=mix(c,F,b);pR=mix(pR,.5,b);}}
    else if(sl==3.||sl==8.){c=S;pR=.58;c*=mix(vec3(1.),vec3(1.04,.95,.93),ns(p*40.));
      if(sl==3.&&p.x<5.){float n=(p.x-.008)/.0165;if(p.y<1.1&&t>.645)c*=1.-.4*E(abs(fract(n+.5)-.5)*.0165-.0016);}
      if(sl==8.){float a=atan(q,p.x),z=q-.032,y=p.y-1.683;
        c*=mix(vec3(1.),vec3(1.1,.82,.78),.55*smoothstep(.03,.0,length(vec2(q-.043,p.y-1.65)))+.5*smoothstep(.018,.004,length(vec2(q,p.y-1.648))));
        if(p.x>.03){c*=1.-.22*smoothstep(.02,.006,length(vec2(z*.8,y*1.2)));float w=clamp(1.-z*z/.00020,0.,1.),ey=max(y-.0058*w,-y-.0046*w);float e=E(ey)*step(.001,w);vec3 ic=beard>1.5||H.r<.03?vec3(.06,.03,.015):vec3(.09,.14,.17),w3=vec3(.5,.46,.43);float r=length(vec2(z,y-.0005));w3=mix(w3,ic,E(r-.0056));w3=mix(w3,vec3(.008),E(r-.0026));w3*=.55+.45*smoothstep(.006,-.001,y);c=mix(c,w3,e);pR=mix(pR,.25,e);
          c=mix(c,S*.16,E(abs(y-.0062*w)-.0011)*step(.01,w));c*=1.-.25*E(abs(y-.0095*w-.001)-.0008)*step(.1,w);
          float b=p.y-1.7015-.0035*(1.-pow((z-.004)/.02,2.));c=mix(c,mix(H*.7,S*.35,.25),.85*E(abs(b)-.0026*(1.-.5*smoothstep(0.,.018,z)))*E(abs(z-.001)-.0185));
          float m=q/.0235,my=p.y-1.6168+.0015*m*m,up=.0062*(1.-m*m)*(1.-.25*smoothstep(.25,0.,m)),lo=.0078*(1.-m*m);vec3 lip=S*vec3(.86,.56,.54);if(k>1.5||st>1023.)lip=S*vec3(.8,.4,.42);c=mix(c,lip,.85*E(max(my-up,-my-lo))*step(m,1.));c=mix(c,S*vec3(.28,.14,.13),E(abs(my)-.0008)*E(m-1.)*.9);
          c*=1.-.6*E(length(vec2(q-.0075,(p.y-1.6415)*1.5))-.0028);}
        if(beard>.5){float d=smoothstep(.0,.012,1.642-.35*(.07-p.x)-p.y+.02*smoothstep(1.,1.3,a))*(1.-E(length(vec2(q*.55,(p.y-1.615)*1.25))-.0125))*smoothstep(1.5,1.3,a);d=max(d,E(length(vec2(q*.33,p.y-1.631))-.0065)*float(p.x>.05));c=mix(c,hairC(p,H),d*(beard>1.5?.88:.3));}
        float hl=1.757-.03*smoothstep(.6,1.05,a)-.062*smoothstep(1.05,1.3,a)+.035*smoothstep(1.42,1.52,a)-.07*smoothstep(1.85,2.15,a)-.03*smoothstep(2.2,3.,a);float hm=smoothstep(-.004,.005,p.y-hl+.007*(ns(vec3(a*45.,p.y*60.,p.z*60.))-.5));c=mix(c,hairC(p,H),hm);pR=mix(pR,.62,hm);pH=.002*hm*ns(vec3(a*55.,p.y*9.,1.));}}
    else if(sl==4.){c=hairC(p,H);pR=.55;float a=atan(p.z,p.x+.02),b=p.y*5.+p.x*4.;pH=.0035*ns(vec3(a*17.,b,1.))+.0018*ns(vec3(a*55.,b*1.7,4.));}
    else if(sl==5.){c=F;pR=.5;float so=E(p.y-.017);c=mix(c,k<1.5&&F.r+F.g>.06||pat==1.?vec3(.55,.54,.5):F*.35,so);if(p.x>.02&&p.x<.1&&p.y>.045)c*=1.-.4*E(abs(fract(p.x*55.)-.5)/55.-.002);}
    else if(sl==6.){c=A;pR=.95;if(k!=1.){float r=p.y-1.712-.22*p.x;pH=.0022*abs(sin(atan(p.z,p.x+.012)*40.));c*=1.-.35*E(abs(r-.048)-.002);}else{float s=abs(fract(atan(p.z,p.x+.012)*.955+.5)-.5);c*=1.-.3*E(s-.012)*float(p.y>1.745);c=mix(c,c*.6,E(p.y-1.7385)*float(p.x<.07));}}
    else if(sl==7.){c=G;pR=.7;pH=.005*ns(p*16.);c*=1.-.35*E(abs(p.y-1.3)-.002)-.3*E(abs(p.y-.915)-.002);}
    else if(sl==9.){c=A*(.8+.4*ns(p*vec3(30.,90.,30.)));pR=.95;pH=.009*ns(vec3(atan(p.z,p.x)*3.,p.y*50.,length(p.xz)*50.));}
    else{c=A;pR=.32;float u=abs(fract(p.z*19.+.5)-.5)/19.,y=(p.y-1.735)*9.;float v=E(u-.009+.006*smoothstep(.3,.9,abs(p.x+.01)*9.))*E(.03-abs(fract(p.x*9.+.2)-.5)*.2+.0)*float(p.y>1.768);c=mix(c,vec3(.012),v);pH=-.006*v;c=mix(c,vec3(.02),E(p.y-1.733-.16*p.x));}
    return c*vI.z;}`;
const vsh=(s,n)=>{s=s.replace('#include <common>','#include <common>\n'+VS);return n?s.replace('#include <beginnormal_vertex>','vec3 objectNormal=normal,pq=position;pose(pq,objectNormal);').replace('#include <begin_vertex>','vec3 transformed=pq;'):s.replace('#include <begin_vertex>','vec3 transformed=position,pn=vec3(0.,1.,0.);pose(transformed,pn);')};
let mats;export function material(){if(mats)return mats;const m=new THREE.MeshStandardMaterial({roughness:.9}),d=new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking});
  m.onBeforeCompile=s=>{s.vertexShader=vsh(s.vertexShader,1);s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\n'+FS).replace('#include <color_fragment>','diffuseColor.rgb=paint();').replace('#include <roughnessmap_fragment>','float roughnessFactor=pR;')
    .replace('#include <normal_fragment_maps>',`{vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition);float px=length(sx)+length(sy);vec2 dh=vec2(dFdx(pH),dFdy(pH))*(1.-smoothstep(.008,.03,px));vec3 r1=cross(sy,normal),r2=cross(normal,sx);float dt=dot(sx,r1);vec3 g=sign(dt)*(dh.x*r1+dh.y*r2);normal=normalize(abs(dt)*normal-g);}`)};
  d.onBeforeCompile=s=>{s.vertexShader=vsh(s.vertexShader,0)};return mats=[m,d]}
// instanced mesh with its joint and colour attributes
export function instanced(g,n,scene){const[m,d]=material(),o=new THREE.InstancedMesh(g,m,n);o.frustumCulled=false;o.castShadow=o.receiveShadow=true;o.customDepthMaterial=d;for(const k of['jA','jB','jC','jH','ca','cb'])g.setAttribute(k,o[k]=new THREE.InstancedBufferAttribute(new Float32Array(n*4),4));scene.add(o);return o}
// ---- gait: cycle u 0..1 per two steps, stride L; the foot rolls from heel to toe and stands still on the ground. Returns [hip, knee, ankle] and the ankle position
const L1=HIP-KNEE,L2=KNEE-ANK,ST=.62,foot=(u,L,o)=>{const X=.265*L-L*u;let a=0,px=0;if(u<.12){a=.3*(1-u/.12);px=-.05}else if(u>.34){a=-.95*((u-.34)/.28)**1.7;px=.125}const c=Math.cos(a),s=Math.sin(a);o[0]=X+px-(c*px+s*ANK);o[1]=px?-s*px+c*ANK:ANK;o[2]=a;return o},F0=[0,0,0],F1=[0,0,0];
export function step(u,L,o){u-=Math.floor(u);if(u<ST)return foot(u,L,o);const s=(u-ST)/(1-ST),e=s*s*(3-2*s),a=foot(ST,L,F0),b=foot(0,L,F1);o[0]=a[0]+(b[0]-a[0])*e;o[1]=a[1]+(b[1]-a[1])*e+.035*Math.sin(Math.PI*s)*(1-.3*s);o[2]=a[2]+(b[2]-a[2])*Math.min(1,s*1.25)**.8;return o}
export const reach=f=>f[1]+Math.sqrt(Math.max(.1,(L1+L2-.004)**2-f[0]**2));
export function bend(f,h,o){const D=Math.min(L1+L2-.001,Math.hypot(f[0],h-f[1])),a=Math.atan2(f[0],h-f[1])+Math.acos(cl((L1*L1+D*D-L2*L2)/(2*L1*D),-1,1)),k=Math.PI-Math.acos(cl((L1*L1+L2*L2-D*D)/(2*L1*L2),-1,1));o[0]=a;o[1]=k;o[2]=f[2]-a+k;return o}
