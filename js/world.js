import * as THREE from 'three';
import {PHONE,lean} from './phone.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {M,U,tex,patchMat,lampMap} from './materials.js';
import * as Md from './models.js';
import * as Vh from './vehicles.js';
import * as Pl from './plants.js';
import * as St from './street.js';
import {Field,Windows,simplify,low,view} from './lod.js';
export const gz=async(u,n=3)=>{let r;try{r=await fetch(u)}catch(e){if(n){await new Promise(a=>setTimeout(a,400));return gz(u,n-1)}throw e}if(!r.ok)throw Error(u+' '+r.status);return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()};
const plant=m=>patchMat(m,{plant:1,frag:f=>f.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')});
// tile files hold steps between numbers (see pack() in tools/meshio.py): add them up again
export async function glz(u){const b=await gz(u),n=new DataView(b).getUint32(12,true),g=JSON.parse(new TextDecoder().decode(new Uint8Array(b,20,n))),o=28+n;
  for(const v of g.bufferViews){if(!v.d)continue;const a=o+v.byteOffset;if(v.d<3){const q=v.d==1?new Uint16Array(b,a,v.n/2):new Uint32Array(b,a,v.n/4);for(let i=1;i<q.length;i++)q[i]+=q[i-1]}
    else if(v.d==3){const q=new Int16Array(b,a,v.n/2),s=q.slice(),c=s.length/4;for(let k=0;k<4;k++){let p=0;for(let i=0;i<c;i++){p+=s[k*c+i];q[i*4+k]=p}}}
    else{const q=new Uint32Array(b,a,v.n/4),s=q.slice(),c=s.length/2;for(let i=0;i<c;i++){q[i*2]=s[i];q[i*2+1]=s[c+i]}}}return b}
// shop signs with their own lettering: colour, kind of letters and a second line, drawn in their own field without being stretched
const LET={sans:['700','Arial,"Helvetica Neue",sans-serif'],bold:['900','"Arial Black",Arial,sans-serif'],thin:['400','"Segoe UI","Helvetica Neue",Arial,sans-serif'],serif:['700','Georgia,"Times New Roman",serif'],slab:['700','Rockwell,"Roboto Slab",Georgia,serif'],script:['italic 600','"Segoe Script","Brush Script MT",cursive'],round:['700','"Arial Rounded MT Bold","Nunito","Trebuchet MS",sans-serif'],hand:['600','"Segoe Print","Comic Sans MS",cursive']};
function lettering(x,s,cx,cy){const[w,f]=LET[s.q.f]||LET.sans,asp=s.w/s.h*72/512,put=(t,y,h)=>{x.font=`${w} 50px ${f}`;x.textBaseline='alphabetic';const m=x.measureText(t),up=m.actualBoundingBoxAscent,dn=Math.min(m.actualBoundingBoxDescent,16),k=Math.min(h/(up+dn),500*asp/m.width);x.save();x.textBaseline='alphabetic';x.translate(cx+256,cy+y+(h+(up-dn)*k)/2);x.scale(k/asp,k);x.fillText(t,0,0);x.restore()};
  x.save();x.beginPath();x.rect(cx,cy,512,71);x.clip();x.fillStyle=s.q.c;
  if(s.q.v){const t=[...s.t],n=t.length,h=512/n;x.translate(cx,cy);x.transform(0,1,1,0,0,0);/* turned field: letters one under the other */x.setTransform(1,0,0,1,0,0);const H=70/n,as=s.w/s.h*72/512;t.forEach((q,i)=>{x.font=`${w} 50px ${f}`;const m=x.measureText(q),k=Math.min(H*.86/38,490*as/Math.max(m.width,20));x.save();x.textBaseline='middle';x.translate(cx+256,cy+1+H*(i+.55));x.scale(k/as,k);x.fillText(q,0,0);x.restore()})}
  else if(s.q.s){put(s.t,2,44);put(s.q.s,50,20)}else put(s.t,3,66);x.restore()}
export class World{
  constructor(scene){this.s=scene;this.tiles=new Map();this.fields=[];this.rev=0;this.lamps=[];this.tmp=new THREE.Object3D()}
  async meta(){const g=async(u,t)=>{const r=await fetch('data/'+u);if(!r.ok)throw Error(u+' '+r.status);return r[t]()};
    const [w,h,cl]=await Promise.all([gz('data/world.glz').then(b=>JSON.parse(new TextDecoder().decode(b))),gz('data/height.glz'),gz('data/class.glz')]);
    this.w=w;[this.x0,this.x1,this.n0,this.n1]=w.extent;this.hm=new Int16Array(h);this.hw=(this.x1-this.x0)/2+1;this.hh=(this.n1-this.n0)/2+1;{const m=this.hm,n=this.hw;for(let j=0;j<this.hh;j++)for(let i=1,k=j*n+1;i<n;i++,k++)m[k]+=m[k-1]}
    // class map: 256 x 256 half-metre cells per map square; lower four bits class, upper two height of the paving above the terrain
    await this.levels();this.cls=new Uint8Array(cl);this.ti=new Int16Array(w.ni*w.nj).fill(-1);Object.keys(w.tiles).forEach((k,q)=>{const[i,j]=k.split('_').map(Number);this.ti[j*w.ni+i]=q});
    this.pg=await new GLTFLoader().loadAsync('data/windows.glb').then(g=>{const o={};g.scene.traverse(m=>{if(m.isMesh){let n=m.name.replace(/_\d+$/,'');if(!/^w\d/.test(n))n=m.parent.name;(o[n]??={})[m.material.name]=m.geometry}});return o})}
  // two levels at bridges and underpasses. y = height of who asks: the nearer level counts. Without y: the top on the bridge itself, the ground beside it
  async levels(){this.lv=new Map();const b=await gz('data/low.glz').catch(()=>null);if(!b)return;const n=new DataView(b).getInt32(0,true);let o=4+n;for(const[i,j,w,h,name]of JSON.parse(new TextDecoder().decode(new Uint8Array(b,4,n)))){const k=w*h,z=new Int16Array(b.slice(o,o+k*2)),c=new Uint8Array(b,o+k*2,k),s=new Uint8Array(b,o+k*3,k);o+=k*4;for(let r=0;r<h;r++)for(let q=1;q<w;q++)z[r*w+q]+=z[r*w+q-1];const P={i,j,w,h,z,c,s,name};for(let a=i>>6;a<=i+w>>6;a++)for(let d=j>>6;d<=j+h>>6;d++){const e=d*4096+a;(this.lv.get(e)||this.lv.set(e,[]).get(e)).push(P)}}}
  low(x,z,y){const i=Math.floor((x-this.x0)*2),j=Math.floor((-z-this.n0)*2),L=this.lv?.get((j>>6)*4096+(i>>6));if(!L)return null;for(const p of L){const a=i-p.i,b=j-p.j;if(a<0||b<0||a>=p.w||b>=p.h)continue;const k=b*p.w+a,v=p.z[k];if(v==-32768)continue;if(p.s[k]<2&&(y===undefined?p.s[k]:Math.abs(y-this.top(x,z))<Math.abs(y-v/100)&&(p.s[k]||y-v/100>1.2)))return null;this.lk=k;return p}return null}
  ht(x,z,y){const p=this.low(x,z,y);if(!p)return this.top(x,z);const u=(x-this.x0)*2-p.i-.5,v=(-z-this.n0)*2-p.j-.5,i=Math.max(0,Math.min(p.w-2,Math.floor(u))),j=Math.max(0,Math.min(p.h-2,Math.floor(v))),a=Math.max(0,Math.min(1,u-i)),b=Math.max(0,Math.min(1,v-j)),k=j*p.w+i,f=p.z[this.lk],g=q=>p.z[q]==-32768?f:p.z[q];return((g(k)*(1-a)+g(k+1)*a)*(1-b)+(g(k+p.w)*(1-a)+g(k+p.w+1)*a)*b)/100}
  top(x,z){const u=Math.min(Math.max((x-this.x0)/2,0),this.hw-1.001),v=Math.min(Math.max((-z-this.n0)/2,0),this.hh-1.001),i=u|0,j=v|0,a=u-i,b=v-j,h=this.hm,w=this.hw,k=j*w+i;return((h[k]*(1-a)+h[k+1]*a)*(1-b)+(h[k+w]*(1-a)+h[k+w+1]*a)*b)/100}
  at(x,z){const i=Math.floor((x-this.x0)*2),j=Math.floor((-z-this.n0)*2);if(i<0||j<0)return-1;const a=i>>8,b=j>>8;if(a>=this.w.ni||b>=this.w.nj)return-1;const t=this.ti[b*this.w.ni+a];return t<0?-1:t*65536+(255-(j&255))*256+(i&255)}
  // is the spot on the detailed map, at least m metres from its edge
  in(x,z,m=0){return m?this.at(x-m,z-m)>=0&&this.at(x+m,z-m)>=0&&this.at(x-m,z+m)>=0&&this.at(x+m,z+m)>=0:this.at(x,z)>=0}
  c(x,z,y){const p=this.low(x,z,y);if(p)return p.c[this.lk]&15;const k=this.at(x,z);return k<0?9:this.cls[k]&15}
  solid(x,z,y){const c=this.c(x,z,y);return c==9||c==12||c==8}
  hard(x,z){return this.c(x,z)}
  earth(x,z){const k=this.at(x,z);return k<0?0:this.cls[k]&48} // 16 flower bed, 32 forest floor // anything but bare ground
  lift(x,z,y){const p=this.low(x,z,y);if(p)return[0,.07,.1,.1][p.c[this.lk]>>6];const k=this.at(x,z);return k<0?.1:[0,.07,.1,.1][this.cls[k]>>6]}
  gy(x,z,y){let l=0;for(const[a,b]of[[.2,0],[-.2,0],[0,.2],[0,-.2]])l+=this.lift(x+a,z+b,y);return this.ht(x,z,y)+l/4}
  tile(k){let t=this.tiles.get(k);if(t)return t;t={k,g:new THREE.Group()};const[i,j]=k.split('_').map(Number),T=this.w.tile;t.box=[this.x0+i*T,-(this.n0+(j+1)*T),this.x0+(i+1)*T,-(this.n0+j*T)];this.tiles.set(k,t);this.s.add(t.g);return t}
  // the distant copy: one flat-coloured mesh (and water)
  async loadLow(k){const t=this.tile(k);if(t.lo||t.lw)return;t.lw=1;const g=await new GLTFLoader().parseAsync(await glz(`data/tiles/${k}.lod.glz`),'');M.lod??=patchMat(new THREE.MeshStandardMaterial({vertexColors:true,roughness:.92}),{win:1,macro:.14,frag:f=>f.replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\n diffuseColor.rgb*=1.-.3*uWet*step(.6,vWN.y);')});
    t.lo=g.scene.children[0];lean(t.lo);t.lo.traverse(m=>{if(m.isMesh){m.material=M[m.material.name]||M.lod;m.receiveShadow=true;m.castShadow=m.material!==M.water;m.matrixAutoUpdate=false;m.updateMatrix()}});t.g.add(t.lo);t.g.updateMatrixWorld(true);this.rev++;this.lod(t)}
  // the full tile
  async loadTile(k){const t=this.tile(k);if(t.full||t.fw)return t;t.fw=1;let g,b;try{b=await glz(`data/tiles/${k}.glz`);g=await new GLTFLoader().parseAsync(b,'')}catch(e){t.fw=0;throw e}t.kinds=[];const nodes=[...g.scene.children];
    for(const n of nodes){const kind=n.name.split('_')[0];n.traverse(m=>{if(m.isMesh){const mn=m.material.name;m.material=mn=='granite'&&kind=='ground'?M.kerb??=St.kerbMat():M[mn]||M.concrete;if(!M[mn])console.warn('material',mn);const gr=kind=='ground';m.receiveShadow=true;m.castShadow=!gr||mn=='hedge'||mn=='metal'||mn=='brick'||mn=='concrete';if(mn=='water'||mn=='paint'||mn=='railglass')m.castShadow=false;m.matrixAutoUpdate=false;m.updateMatrix()}});t[kind]=n;t.kinds.push(kind);t.g.add(n)}
    {const e=new DataView(b).getUint32(8,true);if(b.byteLength>e)this.wins.add(t,new Float32Array(b.slice(e)))}t.full=1;this.rev++;t.g.updateMatrixWorld(true);St.gutter(this,t);if(PHONE)for(const k of t.kinds)lean(t[k]);this.lod(t);this.moved=1;return t}
  // the distant copy as well: only on phones, for what is far away
  dropLow(t){if(!t.lo)return;t.lo.traverse(m=>{if(m.isMesh)m.geometry.dispose()});t.g.remove(t.lo);t.lo=null;t.lw=0;this.rev++;this.moved=1}
  // give the memory of a full tile back; the distant copy stays
  drop(t){if(!t.full)return;for(const k of t.kinds){const n=t[k];n.traverse(m=>{if(m.isMesh)m.geometry.dispose()});t.g.remove(n);t[k]=null}this.wins.tiles.delete(t);t.full=t.fw=0;t.det=t.near=false;this.rev++;this.moved=1;this.lod(t)}
  lod(t,cx=this.cx||0,cz=this.cz||0,cy=this.cy||0){const b=t.box,d=Math.hypot(Math.max(b[0]-cx,0,cx-b[2]),Math.max(b[1]-cz,0,cz-b[3]),cy);t.d=d;const det=t.full&&(d<(t.det?this.dd+20:this.dd)||!t.lo),near=det&&d<(t.near?this.hd+15:this.hd);if(det!==t.det||near!==t.near)this.moved=1;t.det=det;t.near=near;const has=!!t.hero;if(t.lo)t.lo.visible=!det;if(t.ground)t.ground.visible=det;if(t.base)t.base.visible=det;if(t.hero)t.hero.visible=near;if(t.far)t.far.visible=det&&(!near||!has);t.g.visible=d<this.vd}
  hd=150;dd=260;vd=1500;k=1;fine=32;lowCast=false;
  update(cx,cz,cy=0){this.cx=cx;this.cz=cz;this.cy=Math.max(0,cy-this.ht(cx,cz)-6);for(const t of this.tiles.values())this.lod(t,cx,cz,this.cy);if(this.cy<250)this.turn(cx,cz,!this.warm||this.warm<3);this.warm=(this.warm||0)+1}
  // choose what to draw for this camera; cheap enough to run several times a second
  refresh(cam){const d=cam.position,e=cam.matrixWorld.elements,l=this.last??=[1e9,0,0,0,0,0],h=this.cy||0;if(!this.moved&&Math.hypot(d.x-l[0],d.y-l[1],d.z-l[2])<1.2+h*.02&&e[8]*l[3]+e[9]*l[4]+e[10]*l[5]>.9975)return;this.moved=0;this.last=[d.x,d.y,d.z,e[8],e[9],e[10]];view.set(cam);this.grove?.setK(this.k);for(const f of this.fields)f.refresh(this.k);this.wins.refresh(this.fine)}
  // lists of what casts a shadow near (x,z), for one of the three near shadow steps
  shadowFill(c,x,z,r){for(const f of this.fields)f.fill(c,x,z,r)}
  // ---- instanced props ----
  inst(list,geos,far,o={}){ // list of [x,y,z,ang,scale,v]; geos: [[geo,mat,tint?]]; o.mid: nearer levels [[until, geos, shadow geos]]
    if(!list.length)return;const f=new Field(this.s,list,[...(o.mid||[]),[far,geos,o.sh]],{scale:far<1000&&!o.exact,...o});this.fields.push(f);return f}
  props(){this.hedgeM=M.hedge;this.wins=new Windows(this.s,M.frame,M.glass,this.pg);const P=this.w.props;St.furnish(Md.props);for(const k in P)if(k!='cover'&&k!='drain')for(const p of P[k]){const y=this.gy(p[0],p[2],p[1]);if(Math.abs(y-p[1])<.25)p[1]=y}const v=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.6,metalness:.15}),g=k=>k&&k;this.vm=v;
    const by=(k,far,o)=>{const L=P[k]||[];const V=Md.props[k];V.forEach((geo,i)=>{if(geo){const q=L.filter(p=>p[5]%V.length==i);if(q.length)this.inst(q,[[geo,v]],far,o)}})};
    by('bench',170,{rot:Math.PI/2});for(const k of['bin','rack','picnic','bollard','table','play','fountain','cab'])by(k,k=='rack'||k=='bollard'||k=='table'?130:210);by('parasol',230);by('lamp',330,{keep:60});
    // statues: bronze figure on a plinth
    const br=Md.person(false);for(const n of['part'])br.deleteAttribute(n);br.scale(1.25,1.25,1.25).translate(0,1.1,0);Md.col(br,0x4d5a4a);const big=Md.merge([Md.props.statue[0],br]);const st=P.statue||[];this.inst(st.filter(p=>p[5]==1),[[big,v]],260);this.inst(st.filter(p=>p[5]!=1),[[Md.props.statue[0],v]],200);
    // lamp heads and light pools
    const gm=this.glow=new THREE.MeshStandardMaterial({color:0xdedad0,emissive:0xffc27a,emissiveIntensity:0,roughness:.4});[0,1].forEach(i=>{const L=(P.lamp||[]).filter(p=>p[5]%2==i);this.inst(L,[[Md.props.lampGlow[i],gm]],700,{cast:false})});
    for(const p of P.lamp||[]){const o=p[5]?0:1.1;this.lamps.push([p[0]+Math.cos(p[3])*o,p[1]+(p[5]?4.1:5.7),p[2]-Math.sin(p[3])*o,p[5]])}
    const cv=document.createElement('canvas');cv.width=cv.height=128;const x=cv.getContext('2d'),gr=x.createRadialGradient(64,64,2,64,64,64);gr.addColorStop(0,'rgba(255,255,255,1)');gr.addColorStop(.35,'rgba(255,255,255,.42)');gr.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=gr;x.fillRect(0,0,128,128);
    this.pool=new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(cv),color:0xffb566,transparent:true,opacity:0,blending:THREE.AdditiveBlending,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-8});
    lampMap(this.lamps,(x,z)=>this.gy(x,z),this.w.extent);
    this.poolF=this.inst(this.lamps.map(l=>[l[0],this.gy(l[0],l[2])+.06,l[2],0,l[3]?10:14,0]),[[new THREE.PlaneGeometry(1,1).rotateX(-Math.PI/2),this.pool]],500,{cast:false});
    // trees and shrubs: see plants.js
    {const L=P.tree||[];if(!L.some(p=>p[5]>3))for(const p of L)if(p[5]<3){const q=Math.sin(p[0]*.021)+Math.sin(p[2]*.017+p[0]*.006)+((p[0]*13.7+p[2]*7.1)%1)*.5;p[5]=p[4]<.6?[9,9,1,2,0][Math.floor((Math.abs(p[0]*3.3+p[2]))%5)]:p[5]==2?2:[1,0,5,7,1,4,6,0][Math.floor((q+2.5)*1.6)]??1}
    const G=this.grove=new Pl.Grove(this,L);
    // every tree as a small ball: only for the farthest shadow step
    const g=new THREE.IcosahedronGeometry(1,0),m=this.trees=new THREE.InstancedMesh(g,new THREE.MeshBasicMaterial,L.length),d=new THREE.Object3D;L.forEach((p,i)=>{const r=p.sz[0]*G.v[p.vi].g.cr*.86;d.position.set(p[0],p[1]+p.h*.58,p[2]);d.scale.set(r,p.h*.38,r);d.updateMatrix();m.setMatrixAt(i,d.matrix)});m.castShadow=true;m.frustumCulled=false;m.visible=false;m.proxy=true;this.s.add(m)}
    Pl.shrubs(this,P);
    [0xd9607e,0xf0d9dc,0x8a1f3c,0xe8b04a].forEach((c,i)=>this.inst((P.holly||[]).filter(p=>p[5]==i),[[simplify(Md.holly(c),.09),v]],60,{mid:[[15,[[Md.holly(c),v]],[simplify(Md.holly(c),.14)]]]}));this.inst(P.pot||[],[[simplify(Md.pot(),.08),v]],70,{mid:[[18,[[Md.pot(),v]],[simplify(Md.pot(),.12)]]]});this.inst(P.bed||[],[[Md.bed(),v]],120);
    St.iron(this,P);
    this.grassInit();
    // parked cars
    const vm=Vh.init(),pc=(p,q)=>q.setHex(p[5]%16==15||p[5]%8==7?0xe6e8e8:Vh.PAINT[(p[5]*7+(p[5]>>4)*5)%12]);this.carDet=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.14,metalness:.2});
    Vh.CARS.forEach((n,i)=>{const L=(P.car||[]).filter(p=>Vh.MIXN[p[5]%16]==i);if(L.length){const g=[0,1,2].map(l=>Vh.geo(n,l));this.inst(L,[[g[2],vm,pc]],420,{mid:[[26,[[g[0],vm,pc]],[g[1]]],[85,[[g[1],vm,pc]],[g[2]]]]})}});
    // parked bicycles
    const lk=Md.fork();lk.translate(.4,0,0);const w1=Md.wheel().translate(-.52,Md.WR,0),w2=Md.wheel().translate(.58,Md.WR,0);this.bm=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.35,metalness:.45});
    const bt=(p,c)=>c.setHex([0x1b1d1f,0x2c5a7a,0x7a2420,0x3f5b46,0xc9c9c4,0x8a6a2e][p[5]]),lb=[Md.merge([low.det(),low.fork().translate(.4,0,0),low.wheel().translate(-.52,Md.WR,0),low.wheel().translate(.58,Md.WR,0)]),low.frame()];
    this.inst(P.pbike||[],[[lb[0],this.bm],[lb[1],this.bm,bt]],130,{mid:[[16,[[Md.merge([Md.bikeDet(),lk,w1,w2]),this.bm],[Md.frame(),this.bm,bt]],lb]]});
    this.signs()}
  grassInit(){this.gp=[1e9,0];this.lawn=new Pl.Lawn(this);this.gr=this.lawn.m}
  grass(x,z,fx,fz){this.lawn?.update(x,z,fx,fz)}
  signs(){const P=this.w.props,g2=(fn,w=256,h=256)=>{const c=document.createElement('canvas');c.width=w;c.height=h;fn(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return t};
    St.signs(this,P);
    const cyc=g2((x)=>{x.strokeStyle=x.fillStyle='#fff';x.lineWidth=12;x.beginPath();x.arc(60,160,38,0,7);x.stroke();x.beginPath();x.arc(196,160,38,0,7);x.stroke();x.beginPath();x.moveTo(60,160);x.lineTo(96,92);x.lineTo(170,92);x.lineTo(124,160);x.lineTo(60,160);x.moveTo(124,160);x.lineTo(88,78);x.moveTo(72,76);x.lineTo(108,76);x.moveTo(196,160);x.lineTo(164,70);x.lineTo(190,62);x.stroke()});
    this.inst(P.cyc||[],[[new THREE.PlaneGeometry(1.1,1.5).rotateX(-Math.PI/2).rotateY(-Math.PI/2),new THREE.MeshStandardMaterial({map:cyc,alphaTest:.4,roughness:.8,polygonOffset:true,polygonOffsetFactor:-3,polygonOffsetUnits:-6})]],160,{cast:false});
    // text atlases: shop signs and street names
    const items=[...this.w.signs.map(s=>({x:s[0],z:-s[1],y:s[2],nx:s[3],nz:-s[4],w:s[5],h:s[6],t:s[7],l:s[8],q:s[9]})),...this.w.names.map(n=>({x:n[0],y:n[1]+2.35,z:n[2],nx:Math.cos(n[3]),nz:-Math.sin(n[3]),w:Math.min(1.5,.3+n[4].length*.075),h:.24,t:n[4],st:1}))];
    this.inst(this.w.names.map(n=>[n[0],n[1],n[2],n[3],1,0]),[[Md.cyl(.03,.03,2.62,0,1.31,0,0x8d9395),this.vm]],200);
    // one picture for the signs of each neighbourhood, made when somebody comes near and given back when they leave
    const R=28,C=2,N=R*C,by=new Map;for(const s of items){const k=Math.floor(s.x/220)+'_'+Math.floor(s.z/220);(by.get(k)||by.set(k,[]).get(k)).push(s)}this.pages=[];this.sm=[];
    for(const L of by.values())for(let a=0;a<L.length;a+=N){const S=L.slice(a,a+N),x=S.reduce((q,s)=>q+s.x,0)/S.length,z=S.reduce((q,s)=>q+s.z,0)/S.length;this.pages.push({S,x,z,r:Math.max(...S.map(s=>Math.hypot(s.x-x,s.z-z))),m:null})}
    this.page=S=>{const n=Math.ceil(S.length/C)*72,c=document.createElement('canvas'),q=PHONE?.5:1;c.width=1024*q;c.height=n*q;const x=c.getContext('2d'),pos=[],uv=[],nr=[],cl=[];x.scale(q,q);x.textAlign='center';x.textBaseline='middle';
      S.forEach((s,i)=>{const cx=(i%C)*512,cy=(i/C|0)*72;if(s.st){x.fillStyle='#fff';x.fillRect(cx,cy,512,72);x.fillStyle='#17498a';x.fillRect(cx+5,cy+5,502,62);x.fillStyle='#fff'}else if(s.q){lettering(x,s,cx,cy)}else x.fillStyle=s.l?'#f4efe2':'#1d1f21';
        if(!s.q){const F=s.st?'600 44px "Segoe UI",Arial':['700 50px Georgia','600 50px "Segoe UI",Arial','700 46px "Trebuchet MS",Arial','italic 600 50px Georgia'][s.t.length%4];x.font=F;x.save();x.translate(cx+256,cy+38);const as=s.w/s.h*72/512;const tw=x.measureText(s.t).width/as;x.scale(Math.min(1,470/tw)/as,Math.min(1,470/tw*1.15));x.fillText(s.t,0,0);x.restore()}
        const X=[s.nz,-s.nx],o=s.q?.008:.035,y0=s.y,y1=s.y+s.h,A=[s.x-X[0]*s.w/2+s.nx*o,s.z-X[1]*s.w/2+s.nz*o],B=[s.x+X[0]*s.w/2+s.nx*o,s.z+X[1]*s.w/2+s.nz*o],u0=cx/1024,u1=(cx+512)/1024,v1=1-cy/n,v0=1-(cy+72)/n;
        const add=(A,B,f)=>{pos.push(A[0],y0,A[1],B[0],y0,B[1],B[0],y1,B[1],A[0],y0,A[1],B[0],y1,B[1],A[0],y1,A[1]);uv.push(u0,v0,u1,v0,u1,v1,u0,v0,u1,v1,u0,v1);for(let k=0;k<6;k++)nr.push(s.nx*f,0,s.nz*f)};const k=s.q&&s.q.r?[.015,.03,.045,.06]:[0];k.forEach((u,j)=>{const p=q=>[q[0]+u*s.nx,q[1]+u*s.nz],m=j==k.length-1?1:.42;for(let i=0;i<6;i++)cl.push(m,m,m);add(p(A),p(B),1)});if(s.st)for(let i=0;i<6;i++)cl.push(1,1,1);if(s.st){const q=p=>[p[0]-2*o*s.nx,p[1]-2*o*s.nz];add(q(B),q(A),-1)}});
      const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setAttribute('normal',new THREE.Float32BufferAttribute(nr,3));g.setAttribute('color',new THREE.Float32BufferAttribute(cl,3));
      const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({vertexColors:true,map:t,emissiveMap:t,emissive:0xffffff,emissiveIntensity:this.signE||0,alphaTest:.3,roughness:.5}));this.sm.push(m.material);m.receiveShadow=true;this.s.add(m);return m}}
  turn(x,z,all){if(!this.pages)return;let n=all?99:1;for(const p of this.pages){const d=Math.hypot(p.x-x,p.z-z)-p.r;if(!p.m&&d<240&&n>0){n--;p.m=this.page(p.S)}else if(p.m&&d>340){const m=p.m;p.m=null;this.s.remove(m);m.geometry.dispose();m.material.map.dispose();m.material.dispose();this.sm.splice(this.sm.indexOf(m.material),1)}}}
}
