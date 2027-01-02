// Ships that sail: a coaster up and down the canal, a tug, a motor boat and a sailing boat. Models: tools/ships.py -> data/ships.glz.
// Routes, times, names and berths are ESTIMATED. Every route was checked against the mapped water, piers, bridges and moored boats.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {M,U} from './materials.js';
import {glz} from './world.js';
// L length, B beam, k: stretch of water that only one of them may use at a time, q: direction to the quay (x, north).
// legs: g points of a path (r astern, v top speed m/s, a acceleration), s slide sideways to a point in t seconds (h: angle at the berth), p turn on the spot to an angle, w wait (moor: with ropes, off: out of sight)
const D={
coaster:{L:56,B:9.24,k:["N"],q:[0.947,0.321],legs:[{g:[[286,2700],[270,2500],[252,2350],[240,2240],[252,2150],[276,2060],[316,1930],[344,1850],[366,1790],[397,1722],[430,1684],[455,1658],[470,1636.5],[478.9,1611.9]],v:2.05,a:0.014},{s:[485.5,1614.1],h:-71.3,t:55},{w:240,moor:1},{s:[474.2,1610.3],t:90},{g:[[474.2,1610.3],[464,1640],[444,1664],[418,1684],[392,1703]],r:1,v:0.9,a:0.012},{p:111,t:170},{g:[[392,1703],[383,1731],[372,1765],[358,1812],[336,1890],[302,2000],[272,2100],[252,2200],[264,2340],[280,2500],[296,2700]],v:2.05,a:0.014},{w:150,off:1}]},
tug:{L:17,B:5.78,k:["C"],q:[-0.869,-0.494],legs:[{w:70,moor:1},{s:[391.5,1293.5],t:14},{g:[[391.5,1293.5],[380,1314],[362,1348],[340,1392],[322,1426],[304,1462],[280,1500],[264,1535],[264,1575],[284,1598],[308,1588],[312,1560],[314,1520],[330,1478],[356,1440],[378,1400],[398,1362],[418,1318],[427,1290],[426,1268],[415,1256],[403,1262],[396,1278],[389.8,1292.6]],v:2.6,a:0.04},{s:[385.6,1290.2],h:119.6,t:16}]},
sail:{L:9.6,B:3.07,k:["N"],q:[0.335,-0.943],legs:[{w:60,moor:1},{s:[371,1632.4],t:8},{g:[[371,1632.4],[384,1637.5],[396,1650],[400,1675],[391,1710],[380,1750],[370,1790],[357,1850],[340,1910],[320,1985],[309,2016],[297,2026],[286,2018],[290,1985],[313,1910],[335,1840],[349,1785],[350,1735],[342,1690],[342,1660],[349,1637],[360,1629.7],[371.2,1632]],v:2.3,a:0.06},{s:[372.2,1629.0],h:19.5,t:10}]},
motor:{L:9.2,B:3.13,k:["W"],q:[0,1],legs:[{w:45,moor:1},{s:[112,1523.4],t:6},{g:[[112,1523.4],[124,1523.4],[138,1525],[150,1531]],r:1,v:0.8,a:0.06},{g:[[150,1531],[142,1525],[140,1513],[150,1498],[165,1470],[172,1430],[176,1380],[178,1320],[184,1280],[196,1272],[206,1284],[205,1330],[203,1390],[204,1440],[214,1480],[224,1520],[222,1555],[206,1574],[182,1572],[160,1556],[146,1538],[132,1525.5],[112,1523.6]],v:2.6,a:0.06},{s:[112,1525.9],h:180,t:7}]}};
const LV=.05,NEAR=700,SEE=1500,FINE=260,wrap=a=>a-2*Math.PI*Math.round(a/2/Math.PI),clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
// lamps: x, y (port +), height, colour, visible from (centre, half width) in degrees from ahead
const mast=[0xfff0d0,0,112.5],port=[0xff2018,56,56.5],star=[0x18ff58,-56,56.5],aft=[0xfff0d0,180,67.5];
const LAMP={coaster:[[-18.4,0,14.9,...mast],[-16.6,4.9,8.9,...port],[-16.6,-4.9,8.9,...star],[-27.6,0,5.6,...aft]],tug:[[.9,0,8.3,...mast],[2.6,1.5,4.9,...port],[2.6,-1.5,4.9,...star],[-8,0,2.6,...aft]],
 motor:[[-2.3,0,3.3,...mast],[.6,1.1,2.1,...port],[.6,-1.1,2.1,...star],[-4.4,0,1.2,...aft]],sail:[[.6,0,7.,...mast],[4.4,.15,1.9,...port],[4.4,-.15,1.9,...star],[-4.6,0,1.7,...aft]]};
function path(P){const Q=[[2*P[0][0]-P[1][0],2*P[0][1]-P[1][1]],...P,[2*P.at(-1)[0]-P.at(-2)[0],2*P.at(-1)[1]-P.at(-2)[1]]],o=[];
  for(let i=1;i<Q.length-2;i++){const[a,b,c,e]=[Q[i-1],Q[i],Q[i+1],Q[i+2]],n=Math.max(2,Math.round(Math.hypot(c[0]-b[0],c[1]-b[1])/3));for(let k=0;k<n;k++){const t=k/n;o.push([0,1].map(j=>.5*(2*b[j]+(c[j]-a[j])*t+(2*a[j]-5*b[j]+4*c[j]-e[j])*t*t+(3*b[j]-a[j]-3*c[j]+e[j])*t*t*t)))}}
  o.push(P.at(-1));const l=[0];for(let i=1;i<o.length;i++)l.push(l[i-1]+Math.hypot(o[i][0]-o[i-1][0],o[i][1]-o[i-1][1]));
  // k: the sharpest bend within about 12 m (1/radius); ships slow down for it
  const h=o.map((q,i)=>{const a=o[Math.max(0,i-1)],b=o[Math.min(o.length-1,i+1)];return Math.atan2(b[1]-a[1],b[0]-a[0])}),b=h.map((q,i)=>{const a=Math.max(0,i-1),e=Math.min(h.length-1,i+1);return Math.abs(wrap(h[e]-h[a]))/Math.max(.1,l[e]-l[a])}),k=b.map((q,i)=>Math.max(...b.slice(Math.max(0,i-4),i+5)));
  return{p:o,l,k,L:l.at(-1),i:0}}
function at(g,s){let i=g.i;while(i<g.l.length-2&&g.l[i+1]<s)i++;while(i>0&&g.l[i]>s)i--;g.i=i;const a=g.p[i],b=g.p[i+1],t=(s-g.l[i])/Math.max(1e-6,g.l[i+1]-g.l[i]);return[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t]}
const TR=26; // points in a wake
export class Ships{
  constructor(S,W){this.S=S;this.W=W;this.lock={};this.L=[];this.t=0;this.on=false}
  async load(){const g=await new GLTFLoader().parseAsync(await glz('data/ships.glz'),''),N={};for(const n of[...g.scene.children])N[n.name]=n;
    this.foam();let k=0;const nl=Object.keys(D).length*4;
    for(const n in D){const d=D[n],s={n,d,i:0,s:0,v:0,u:0,a:0,x:0,z:0,dh:0,off:false,ph:k*1.7,g:new THREE.Group,lamp:LAMP[n]};s.legs=d.legs.map(l=>l.g?{...l,c:path(l.g)}:l);
      for(const[o,fine]of[[N[n],0],[N[n+'_n'],1]]){if(!o)continue;o.traverse(m=>{if(m.isMesh){m.material=M[m.material.name]||M.frame;m.castShadow=!fine;m.receiveShadow=true}});s.g.add(o);if(fine)s.fine=o}
      s.g.rotation.order='YXZ';this.S.add(s.g);s.wake=this.wake(d);this.L.push(s);k++}
    const q=new THREE.BufferGeometry;q.setAttribute('position',this.lp=new THREE.BufferAttribute(new Float32Array(nl*3),3).setUsage(THREE.DynamicDrawUsage));q.setAttribute('color',this.lc=new THREE.BufferAttribute(new Float32Array(nl*3),3).setUsage(THREE.DynamicDrawUsage));
    const c=document.createElement('canvas');c.width=c.height=32;const x=c.getContext('2d'),r=x.createRadialGradient(16,16,0,16,16,16);r.addColorStop(0,'#fff');r.addColorStop(.25,'rgba(255,255,255,.7)');r.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=r;x.fillRect(0,0,32,32);
    this.lights=new THREE.Points(q,new THREE.PointsMaterial({size:1.1,map:new THREE.CanvasTexture(c),vertexColors:true,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,fog:false}));this.lights.frustumCulled=false;this.S.add(this.lights);
    this.start();return this}
  // the day begins with the coaster on its way in and the others about to leave
  start(){for(const s of this.L){const l=s.legs[0];if(l.c){s.s=l.c.L*.52;s.v=l.v;this.take(s);this.pose(s,at(l.c,s.s),0)}else{const e=s.legs.at(-1).s;s.x=e[0];s.z=e[1];s.a=s.legs.at(-1).h*Math.PI/180;s.u=l.w*({tug:.6,motor:.75}[s.n]||.1);this.tie(s,true)}s.hist=[]}this.place(0)}
  take(s){if(s.d.k.some(k=>this.lock[k]&&this.lock[k]!==s))return false;for(const k of s.d.k)this.lock[k]=s;return true}
  free(s){for(const k of s.d.k)if(this.lock[k]===s)this.lock[k]=null}
  pose(s,p,dt,rev){const q=at(s.legs[s.i].c,Math.min(s.legs[s.i].c.L,s.s+2)),q0=at(s.legs[s.i].c,Math.max(0,s.s-2)),h=Math.atan2(q[1]-q0[1],q[0]-q0[0])+(rev?Math.PI:0),d=wrap(h-s.a);s.x=p[0];s.z=p[1];const o=s.a;s.a+=dt?d*Math.min(1,dt*1.5):d;s.dh=dt?wrap(s.a-o)/dt:0}
  next(s){s.i=(s.i+1)%s.legs.length;s.s=0;s.u=0;s.v=0;s.fx=s.x;s.fz=s.z;s.fa=s.a;const l=s.legs[s.i];if(l.w){this.free(s);s.off=!!l.off;if(l.moor)this.tie(s,true)}if(l.c&&s.off){s.off=false;s.hist.length=0;this.pose(s,l.c.p[0],0,l.r);s.v=l.v}}
  step(s,dt){const l=s.legs[s.i];s.dh=0;
    if(l.w){s.u+=dt;if(s.u<l.w)return;if(!this.take(s))return;this.tie(s,false);this.next(s);return}
    if(l.c){const r=l.c.L-s.s,out=s.legs[(s.i+1)%s.legs.length].off,vm=Math.min(l.v,out?9:Math.sqrt(2*l.a*Math.max(0,r))+.06,(s.d.L>30?.022:.11)/Math.max(1e-4,l.c.k[l.c.i]));s.v+=clamp(vm-s.v,-l.a*3*dt,l.a*dt);s.s+=s.v*dt;this.pose(s,at(l.c,Math.min(s.s,l.c.L)),dt,l.r);if(s.s>=l.c.L-.02)this.next(s);return}
    s.u+=dt;const f=Math.min(1,s.u/l.t),e=f*f*(3-2*f);if(l.s){s.x=s.fx+(l.s[0]-s.fx)*e;s.z=s.fz+(l.s[1]-s.fz)*e;if(l.h!==undefined)s.a=s.fa+wrap(l.h*Math.PI/180-s.fa)*e}else{const d=wrap(l.p*Math.PI/180-s.fa);s.dh=d*6*f*(1-f)/l.t;s.a=s.fa+d*e}if(f>=1)this.next(s)}
  // ropes, only while the ship lies at its berth. Made once: the berth never moves
  tie(s,on){if(on&&!s.rope){const c=Math.cos(s.a),n=Math.sin(s.a),q=s.d.q,L=s.d.L,B=s.d.B,big=L>30?1:0,sd=-n*q[0]+c*q[1]>0?1:-1,G=[],P=(x,y)=>[s.x+c*x-n*y,s.z+n*x+c*y],h={coaster:[4.1,4.6],tug:[2,2.9],motor:[1.05,1.25],sail:[.95,1.15]}[s.n],V=new THREE.Vector3,R=(a,b)=>{const g=new THREE.CylinderGeometry(1,1,1,5,1,true),A=new THREE.Vector3(...a),E=new THREE.Vector3(...b),r=big?.045:L>12?.04:.018;V.subVectors(E,A);const l=V.length();g.scale(r,l,r);g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,1,0),V.normalize()));g.translate((A.x+E.x)/2,(A.y+E.y)/2,(A.z+E.z)/2);G.push(g)};
      for(const[x,w,o]of[[-.46,.3,-.14],[-.4,.44,.16],[.38,.3,-.17],[.45,.13,.13]]){const a=P(x*L,sd*w*B),gap=B*(.5-w)+(big?1.0:L>12?1.0:.7)+.9,b=[a[0]+q[0]*gap+c*o*L,a[1]+q[1]*gap+n*o*L],y0=LV+(x<0?h[0]:h[1]),y1=Math.max(.9,this.W.in(b[0],-b[1])?this.W.top?.(b[0],-b[1])??1.9:1.9)+.35;let p=null;for(let k=0;k<=5;k++){const t=k/5,z=[a[0]+(b[0]-a[0])*t,y0+(y1-y0)*t-(big?.5:.15)*4*t*(1-t),-(a[1]+(b[1]-a[1])*t)];if(p)R(p,z);p=z}}
      const N=G.reduce((m,g)=>m+g.attributes.position.count,0),p=new Float32Array(N*3),nn=new Float32Array(N*3),I=[];let k=0;for(const g of G){p.set(g.attributes.position.array,k*3);nn.set(g.attributes.normal.array,k*3);for(const i of g.index.array)I.push(i+k);k+=g.attributes.position.count;g.dispose()}const g=new THREE.BufferGeometry;g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('normal',new THREE.BufferAttribute(nn,3));g.setIndex(I);
      this.rm??=new THREE.MeshStandardMaterial({color:0xb9ae90,roughness:.95});s.rope=new THREE.Mesh(g,this.rm);this.S.add(s.rope)}
    if(s.rope)s.rope.visible=on;s.tied=on}
  // ---------- wake: a ribbon along the way the stern has come, and two bow waves ----------
  foam(){const c=document.createElement('canvas');c.width=128;c.height=256;const x=c.getContext('2d'),I=x.createImageData(128,256),R=(a,b)=>{const s=Math.sin(a*127.1+b*311.7)*43758.5453;return s-Math.floor(s)},N=(u,v,p)=>{const i=Math.floor(u),j=Math.floor(v),f=u-i,g=v-j,S=t=>t*t*(3-2*t),m=(a,b)=>R(a,(b%p+p)%p);return(m(i,j)*(1-S(f))+m(i+1,j)*S(f))*(1-S(g))+(m(i,j+1)*(1-S(f))+m(i+1,j+1)*S(f))*S(g)};
    for(let j=0;j<256;j++)for(let i=0;i<128;i++){const u=Math.abs(i/63.5-1),n=.55*N(i/9,j/16,16)+.45*N(i/4,j/8,32),edge=Math.exp(-(((u-.8)/.11)**2)),mid=Math.exp(-((u/.36)**2)),k=(j*128+i)*4;I.data[k]=I.data[k+1]=I.data[k+2]=255;I.data[k+3]=255*clamp((edge*1.0+mid*.95)*clamp((n-.36)*2.6,0,1),0,1)}
    x.putImageData(I,0,0);const t=new THREE.CanvasTexture(c);t.wrapT=THREE.RepeatWrapping;t.anisotropy=4;this.wm=new THREE.MeshBasicMaterial({map:t,vertexColors:true,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2})}
  wake(d){const n=TR+2,g=new THREE.BufferGeometry,p=new THREE.BufferAttribute(new Float32Array(n*6),3).setUsage(THREE.DynamicDrawUsage),c=new THREE.BufferAttribute(new Float32Array(n*8).fill(1),4).setUsage(THREE.DynamicDrawUsage),u=new THREE.BufferAttribute(new Float32Array(n*4),2).setUsage(THREE.DynamicDrawUsage),I=[];for(let i=0;i<n-1;i++)I.push(2*i,2*i+2,2*i+1,2*i+1,2*i+2,2*i+3);g.setAttribute('position',p);g.setAttribute('color',c);g.setAttribute('uv',u);g.setIndex(I);this.wm.side=2;const m=new THREE.Mesh(g,this.wm);m.frustumCulled=false;m.visible=false;m.renderOrder=3;this.S.add(m);return m}
  trail(s){const{L,B}=s.d,l=s.legs[s.i],rev=!!l?.r,c=Math.cos(s.a),n=Math.sin(s.a),H=s.hist,gap=L*.09+.35,fw=l?.c&&!rev&&!s.off;
    // the bow point starts the ribbon; it follows the hull sides and goes on behind the stern
    const bx=s.x+c*L*.47,bz=s.z+n*L*.47;if(fw&&(!H.length||Math.hypot(bx-H[0].x,bz-H[0].z)>gap)){H.unshift({x:bx,z:bz,t:this.t,d:(H[0]?.d||0)+gap,c,n,v:s.v});if(H.length>TR)H.pop()}
    const life=14+L*.9;while(H.length&&this.t-H.at(-1).t>life)H.pop();const w=s.wake;if(H.length<2){w.visible=false;return}w.visible=true;
    const p=w.geometry.attributes.position.array,C=w.geometry.attributes.color.array,uv=w.geometry.attributes.uv.array,P0=fw?{x:bx,z:bz,t:this.t,d:H[0].d+Math.hypot(bx-H[0].x,bz-H[0].z),c,n,v:s.v}:H[0];let j=0;const vt=s.d.legs.find(q=>q.g&&!q.r).v;
    for(let i=-1;i<=TR;i++,j++){const h=i<0?P0:H[Math.min(i,H.length-1)],age=this.t-h.t,far=P0.d-h.d,hw=Math.min(B*.56,.15+far*B*.5/(L*.3))+Math.max(0,far-L*.3)*.13,a=i>=H.length-1?0:Math.min(1,far/(L*.08)+.15)*Math.pow(Math.max(0,1-age/life),1.4)*clamp(h.v/vt,0,1)**1.5*.62;
      for(const sg of[0,1]){const k=j*2+sg,y=sg?hw:-hw;p[k*3]=h.x-h.n*y;p[k*3+1]=LV+.035;p[k*3+2]=-(h.z+h.c*y);C[k*4+3]=a;uv[k*2]=sg;uv[k*2+1]=h.d/(B*2.2)}}
    w.geometry.attributes.position.needsUpdate=w.geometry.attributes.color.needsUpdate=w.geometry.attributes.uv.needsUpdate=true}
  // dt seconds, cam: camera
  update(dt,cam){if(!this.L.length)return;const X=this.cx=cam.position.x,Z=this.cz=-cam.position.z;let m=1e9;for(const s of this.L){s.r=Math.hypot(s.x-X,s.z-Z);if(!s.off)m=Math.min(m,s.r)}m=Math.min(m,Math.hypot(X-380,Z-1560)-180);
    const on=m<NEAR;if(!on&&!this.on&&m>SEE){if(this.shown){this.shown=false;for(const s of this.L){s.g.visible=s.wake.visible=false;if(s.rope)s.rope.visible=false}this.lights.visible=false}return}this.shown=true;this.on=on;
    if(on){dt=Math.min(dt,.1);this.t+=dt;for(const s of this.L)this.step(s,dt)}this.place(on)}
  place(on){const t=this.t,nt=U.night.value,c=this.wm.color;c.setScalar(.10+.72*(1-nt));let k=0;
    for(const s of this.L){const g=s.g,far=(s.r??0)>SEE;g.visible=!s.off&&!far;if(s.rope)s.rope.visible=!!s.tied&&(s.r??0)<FINE*1.5;if(s.fine)s.fine.visible=(s.r??0)<FINE;const w=9.6/Math.max(9.6,s.d.L),e=s.tied?.4:1;
      if(g.visible){g.position.set(s.x,LV+Math.sin(t*.9+s.ph)*.05*e*(.3+.7*w),-s.z);g.rotation.set(0,0,0);g.rotation.y=s.a;g.rotation.x=(Math.sin(t*1.1+s.ph*2)*.014*e*(.25+w)+clamp(s.dh*s.v*(s.n=='sail'?.28:-.12),-.07,.07));g.rotation.z=Math.sin(t*.8+s.ph)*.005*e*(.2+w)+(s.n=='motor'?s.v*.006:0)}
      if(on)this.trail(s);
      const ca=Math.cos(s.a),sa=Math.sin(s.a),X=this.cx,Z=this.cz;for(const q of s.lamp){const x=s.x+ca*q[0]-sa*q[1],z=s.z+sa*q[0]+ca*q[1];this.lp.setXYZ(k,x,LV+q[2],-z);let b=0;if(nt>.05&&!s.off&&!far){const r=wrap(Math.atan2(Z-z,X-x)-s.a-q[4]*Math.PI/180);b=Math.abs(r)<q[5]*Math.PI/180?nt*2.2:0;if(s.tied)b=q[4]==180||q===s.lamp[0]?nt*1.1:0}this.lc.setXYZ(k,(q[3]>>16)/255*b,(q[3]>>8&255)/255*b,(q[3]&255)/255*b);k++}}
    this.lights.visible=nt>.05;if(this.lights.visible)this.lp.needsUpdate=this.lc.needsUpdate=true}
}
