import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {M,U,tex,patchMat,lampMap} from './materials.js';
import * as Md from './models.js';
import {Field,Windows,simplify,low,view} from './lod.js';
export const gz=async(u,n=3)=>{let r;try{r=await fetch(u)}catch(e){if(n){await new Promise(a=>setTimeout(a,400));return gz(u,n-1)}throw e}if(!r.ok)throw Error(u+' '+r.status);return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()};
const plant=m=>patchMat(m,{plant:1,frag:f=>f.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')});
// tile files hold steps between numbers (see pack() in tools/meshio.py): add them up again
async function glz(u){const b=await gz(u),n=new DataView(b).getUint32(12,true),g=JSON.parse(new TextDecoder().decode(new Uint8Array(b,20,n))),o=28+n;
  for(const v of g.bufferViews){if(!v.d)continue;const a=o+v.byteOffset;if(v.d<3){const q=v.d==1?new Uint16Array(b,a,v.n/2):new Uint32Array(b,a,v.n/4);for(let i=1;i<q.length;i++)q[i]+=q[i-1]}
    else if(v.d==3){const q=new Int16Array(b,a,v.n/2),s=q.slice(),c=s.length/4;for(let k=0;k<4;k++){let p=0;for(let i=0;i<c;i++){p+=s[k*c+i];q[i*4+k]=p}}}
    else{const q=new Uint32Array(b,a,v.n/4),s=q.slice(),c=s.length/2;for(let i=0;i<c;i++){q[i*2]=s[i];q[i*2+1]=s[c+i]}}}return b}
export class World{
  constructor(scene){this.s=scene;this.tiles=new Map();this.fields=[];this.rev=0;this.lamps=[];this.tmp=new THREE.Object3D()}
  async meta(){const g=async(u,t)=>{const r=await fetch('data/'+u);if(!r.ok)throw Error(u+' '+r.status);return r[t]()};
    const [w,h,cl]=await Promise.all([gz('data/world.glz').then(b=>JSON.parse(new TextDecoder().decode(b))),gz('data/height.glz'),gz('data/class.glz')]);
    this.w=w;[this.x0,this.x1,this.n0,this.n1]=w.extent;this.hm=new Int16Array(h);this.hw=(this.x1-this.x0)/2+1;this.hh=(this.n1-this.n0)/2+1;{const m=this.hm,n=this.hw;for(let j=0;j<this.hh;j++)for(let i=1,k=j*n+1;i<n;i++,k++)m[k]+=m[k-1]}
    // class map: 256 x 256 half-metre cells per map square; lower four bits class, upper two height of the paving above the terrain
    this.cls=new Uint8Array(cl);this.ti=new Int16Array(w.ni*w.nj).fill(-1);Object.keys(w.tiles).forEach((k,q)=>{const[i,j]=k.split('_').map(Number);this.ti[j*w.ni+i]=q});
    this.pg=await new GLTFLoader().loadAsync('data/windows.glb').then(g=>{const o={};g.scene.traverse(m=>{if(m.isMesh){let n=m.name.replace(/_\d+$/,'');if(!/^w\d/.test(n))n=m.parent.name;(o[n]??={})[m.material.name]=m.geometry}});return o})}
  ht(x,z){const u=Math.min(Math.max((x-this.x0)/2,0),this.hw-1.001),v=Math.min(Math.max((-z-this.n0)/2,0),this.hh-1.001),i=u|0,j=v|0,a=u-i,b=v-j,h=this.hm,w=this.hw,k=j*w+i;return((h[k]*(1-a)+h[k+1]*a)*(1-b)+(h[k+w]*(1-a)+h[k+w+1]*a)*b)/100}
  at(x,z){const i=Math.floor((x-this.x0)*2),j=Math.floor((-z-this.n0)*2);if(i<0||j<0)return-1;const a=i>>8,b=j>>8;if(a>=this.w.ni||b>=this.w.nj)return-1;const t=this.ti[b*this.w.ni+a];return t<0?-1:t*65536+(255-(j&255))*256+(i&255)}
  // is the spot on the detailed map, at least m metres from its edge
  in(x,z,m=0){return m?this.at(x-m,z-m)>=0&&this.at(x+m,z-m)>=0&&this.at(x-m,z+m)>=0&&this.at(x+m,z+m)>=0:this.at(x,z)>=0}
  c(x,z){const k=this.at(x,z);return k<0?9:this.cls[k]&15}
  solid(x,z){const c=this.c(x,z);return c==9||c==12||c==8}
  hard(x,z){return this.c(x,z)||this.lift(x,z)} // anything but bare ground
  lift(x,z){const k=this.at(x,z);return k<0?.1:[0,.07,.1,.1][this.cls[k]>>6]}
  gy(x,z){let l=0;for(const[a,b]of[[.2,0],[-.2,0],[0,.2],[0,-.2]])l+=this.lift(x+a,z+b);return this.ht(x,z)+l/4}
  tile(k){let t=this.tiles.get(k);if(t)return t;t={k,g:new THREE.Group()};const[i,j]=k.split('_').map(Number),T=this.w.tile;t.box=[this.x0+i*T,-(this.n0+(j+1)*T),this.x0+(i+1)*T,-(this.n0+j*T)];this.tiles.set(k,t);this.s.add(t.g);return t}
  // the distant copy: one flat-coloured mesh (and water)
  async loadLow(k){const t=this.tile(k);if(t.lo||t.lw)return;t.lw=1;const g=await new GLTFLoader().parseAsync(await glz(`data/tiles/${k}.lod.glz`),'');M.lod??=patchMat(new THREE.MeshStandardMaterial({vertexColors:true,roughness:.92}),{win:1,macro:.14,frag:f=>f.replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\n diffuseColor.rgb*=1.-.3*uWet*step(.6,vWN.y);')});
    t.lo=g.scene.children[0];t.lo.traverse(m=>{if(m.isMesh){m.material=M[m.material.name]||M.lod;m.receiveShadow=true;m.castShadow=m.material!==M.water;m.matrixAutoUpdate=false;m.updateMatrix()}});t.g.add(t.lo);t.g.updateMatrixWorld(true);this.rev++;this.lod(t)}
  // the full tile
  async loadTile(k){const t=this.tile(k);if(t.full||t.fw)return t;t.fw=1;let g,b;try{b=await glz(`data/tiles/${k}.glz`);g=await new GLTFLoader().parseAsync(b,'')}catch(e){t.fw=0;throw e}t.kinds=[];const nodes=[...g.scene.children];
    for(const n of nodes){const kind=n.name.split('_')[0];n.traverse(m=>{if(m.isMesh){const mn=m.material.name;m.material=M[mn]||M.concrete;if(!M[mn])console.warn('material',mn);const gr=kind=='ground';m.receiveShadow=true;m.castShadow=!gr||mn=='hedge'||mn=='metal'||mn=='brick'||mn=='concrete';if(mn=='water'||mn=='paint'||mn=='railglass')m.castShadow=false;m.matrixAutoUpdate=false;m.updateMatrix()}});t[kind]=n;t.kinds.push(kind);t.g.add(n)}
    {const e=new DataView(b).getUint32(8,true);if(b.byteLength>e)this.wins.add(t,new Float32Array(b.slice(e)))}t.full=1;this.rev++;t.g.updateMatrixWorld(true);this.lod(t);this.moved=1;return t}
  // give the memory of a full tile back; the distant copy stays
  drop(t){if(!t.full)return;for(const k of t.kinds){const n=t[k];n.traverse(m=>{if(m.isMesh)m.geometry.dispose()});t.g.remove(n);t[k]=null}this.wins.tiles.delete(t);t.full=t.fw=0;t.det=t.near=false;this.rev++;this.moved=1;this.lod(t)}
  lod(t,cx=this.cx||0,cz=this.cz||0,cy=this.cy||0){const b=t.box,d=Math.hypot(Math.max(b[0]-cx,0,cx-b[2]),Math.max(b[1]-cz,0,cz-b[3]),cy);t.d=d;const det=t.full&&(d<(t.det?this.dd+20:this.dd)||!t.lo),near=det&&d<(t.near?this.hd+15:this.hd);if(det!==t.det||near!==t.near)this.moved=1;t.det=det;t.near=near;const has=!!t.hero;if(t.lo)t.lo.visible=!det;if(t.ground)t.ground.visible=det;if(t.base)t.base.visible=det;if(t.hero)t.hero.visible=near;if(t.far)t.far.visible=det&&(!near||!has);t.g.visible=d<this.vd}
  hd=150;dd=260;vd=1500;k=1;fine=32;lowCast=false;
  update(cx,cz,cy=0){this.cx=cx;this.cz=cz;this.cy=Math.max(0,cy-this.ht(cx,cz)-6);for(const t of this.tiles.values())this.lod(t,cx,cz,this.cy)}
  // choose what to draw for this camera; cheap enough to run several times a second
  refresh(cam){const d=cam.position,e=cam.matrixWorld.elements,l=this.last??=[1e9,0,0,0,0,0],h=this.cy||0;if(!this.moved&&Math.hypot(d.x-l[0],d.y-l[1],d.z-l[2])<1.2+h*.02&&e[8]*l[3]+e[9]*l[4]+e[10]*l[5]>.9975)return;this.moved=0;this.last=[d.x,d.y,d.z,e[8],e[9],e[10]];view.set(cam);for(const f of this.fields)f.refresh(this.k);this.wins.refresh(this.fine)}
  // lists of what casts a shadow near (x,z), for one of the three near shadow steps
  shadowFill(c,x,z,r){for(const f of this.fields)f.fill(c,x,z,r)}
  // ---- instanced props ----
  inst(list,geos,far,o={}){ // list of [x,y,z,ang,scale,v]; geos: [[geo,mat,tint?]]; o.mid: nearer levels [[until, geos, shadow geos]]
    if(!list.length)return;const f=new Field(this.s,list,[...(o.mid||[]),[far,geos,o.sh]],{scale:far<1000&&!o.exact,...o});this.fields.push(f);return f}
  props(){this.wins=new Windows(this.s,M.frame,M.glass,this.pg);const P=this.w.props;for(const k in P)if(k!='cover')for(const p of P[k]){const y=this.gy(p[0],p[2]);if(Math.abs(y-p[1])<.25)p[1]=y}const v=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.6,metalness:.15}),g=k=>k&&k;this.vm=v;
    const by=(k,far,o)=>{const L=P[k]||[];const V=Md.props[k];V.forEach((geo,i)=>{if(geo){const q=L.filter(p=>p[5]%V.length==i);if(q.length)this.inst(q,[[geo,v]],far,o)}})};
    by('bench',170,{rot:Math.PI/2});for(const k of['bin','rack','picnic','bollard','table','busstop','play','signal','fountain'])by(k,k=='rack'||k=='bollard'||k=='table'?130:210);by('parasol',230);by('lamp',330,{keep:60});
    // statues: bronze figure on a plinth
    const br=Md.person(false);for(const n of['part'])br.deleteAttribute(n);br.scale(1.25,1.25,1.25).translate(0,1.1,0);Md.col(br,0x4d5a4a);const big=Md.merge([Md.props.statue[0],br]);const st=P.statue||[];this.inst(st.filter(p=>p[5]==1),[[big,v]],260);this.inst(st.filter(p=>p[5]!=1),[[Md.props.statue[0],v]],200);
    // lamp heads and light pools
    const gm=this.glow=new THREE.MeshStandardMaterial({color:0xdedad0,emissive:0xffc27a,emissiveIntensity:0,roughness:.4});[0,1].forEach(i=>{const L=(P.lamp||[]).filter(p=>p[5]%2==i);this.inst(L,[[Md.props.lampGlow[i],gm]],700,{cast:false})});
    for(const p of P.lamp||[]){const o=p[5]?0:1.1;this.lamps.push([p[0]+Math.cos(p[3])*o,p[1]+(p[5]?4.1:5.7),p[2]-Math.sin(p[3])*o,p[5]])}
    const cv=document.createElement('canvas');cv.width=cv.height=128;const x=cv.getContext('2d'),gr=x.createRadialGradient(64,64,2,64,64,64);gr.addColorStop(0,'rgba(255,255,255,1)');gr.addColorStop(.35,'rgba(255,255,255,.42)');gr.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=gr;x.fillRect(0,0,128,128);
    this.pool=new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(cv),color:0xffb566,transparent:true,opacity:0,blending:THREE.AdditiveBlending,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-8});
    lampMap(this.lamps,(x,z)=>this.gy(x,z),this.w.extent);
    this.poolF=this.inst(this.lamps.map(l=>[l[0],this.gy(l[0],l[2])+.06,l[2],0,l[3]?10:14,0]),[[new THREE.PlaneGeometry(1,1).rotateX(-Math.PI/2),this.pool]],500,{cast:false});
    // trees
    const near=72;for(let k=0;k<4;k++){const L=(P.tree||[]).filter(p=>p[5]==k),t=tex(`leaf${k}.png`,true,false);const lm=(near)=>patchMat(new THREE.MeshStandardMaterial({map:t,vertexColors:true,alphaTest:.42,side:2,roughness:.95,envMapIntensity:.75}),{leaf:1,near,vert:s=>s.replace('#include <begin_vertex>',`#include <begin_vertex>\n float sw=sin(uTime*1.3+position.x*1.7+position.y)*.035+sin(uTime*2.7+position.z*3.)*.018;transformed.x+=sw;transformed.z+=sw*.7;`).replace('#include <common>','#include <common>\nuniform float uTime;'),
        frag:f=>f.replace('#include <lights_fragment_begin>',`#include <lights_fragment_begin>\n #if NUM_DIR_LIGHTS>0\n {vec3 L=directionalLights[0].direction;float b=pow(max(dot(normalize(vViewPosition),-L),0.),3.)*.55+.12;reflectedLight.directDiffuse+=directionalLights[0].color*diffuseColor.rgb*vec3(1.05,1.15,.45)*b*.3;}\n #endif`).replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')});
      const A=Md.tree(k,true,3),A2=Md.tree(k,true,8),B=Md.tree(k,false,5),bm=M.bark??=(()=>{const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:1,map:tex('bark.jpg'),normalMap:tex('bark_n.jpg',false)});m.map.repeat.set(2,6);m.normalMap.repeat.set(2,6);return m})(),n=lm(1);
      const tint=(p,c,i)=>{const r=((p[0]*13.7+p[2]*7.1)%1+1)%1;return c.setRGB(.86+.3*r,.92+.16*r,.8+.2*r)};
      L.forEach((p,i)=>p.i=i);const a=L.filter(p=>p.i%2),b=L.filter(p=>!(p.i%2)),vy=p=>.9+(((p[0]*3.1)%1+1)%1)*.25;
      const tr={vy,keep:70,exact:1};this.inst(a,[[A.leaf,n,tint],[A.trunk,bm]],near,tr);this.inst(b,[[A2.leaf,n,tint],[A2.trunk,bm]],near,tr);this.inst(L,[[B.leaf,n,tint],[B.trunk,bm]],1400,{near,...tr});(this.far??=[])[k]={parts:[[B.leaf,n,tint],[B.trunk,bm]],tr:{vy},h:(B.leaf.computeBoundingBox(),B.leaf.boundingBox.max.y)}}
    // every tree as a small ball: only for the farthest shadow step
    {const L=P.tree||[],g=new THREE.IcosahedronGeometry(1,0),m=this.trees=new THREE.InstancedMesh(g,new THREE.MeshBasicMaterial,L.length),d=new THREE.Object3D;L.forEach((p,i)=>{const h=this.far[p[5]].h*p[4];d.position.set(p[0],p[1]+h*.6,p[2]);d.scale.set(h*.27,h*.36,h*.27);d.updateMatrix();m.setMatrixAt(i,d.matrix)});m.castShadow=true;m.frustumCulled=false;m.visible=false;m.proxy=true;this.s.add(m)}
    for(let k=0;k<3;k++){const t=tex(`leaf${k}.png`,true,false),m=plant(new THREE.MeshStandardMaterial({map:t,vertexColors:true,alphaTest:.4,side:2,roughness:1}));this.inst((P.bush||[]).filter(p=>p[5]==k),[[Md.bush(k),m]],260)}
    this.inst(P.grassy||[],[[Md.grassy(),plant(new THREE.MeshStandardMaterial({map:tex('grassy.png',true,false),vertexColors:true,alphaTest:.35,side:2,roughness:1})),(p,c)=>c.setHex([0xffffff,0xe8dca8,0xc9b2d0,0x6c8752][p[5]])]],75,{cast:false});
    [0xd9607e,0xf0d9dc,0x8a1f3c,0xe8b04a].forEach((c,i)=>this.inst((P.holly||[]).filter(p=>p[5]==i),[[simplify(Md.holly(c),.09),v]],60,{mid:[[15,[[Md.holly(c),v]],[simplify(Md.holly(c),.14)]]]}));this.inst(P.pot||[],[[simplify(Md.pot(),.08),v]],70,{mid:[[18,[[Md.pot(),v]],[simplify(Md.pot(),.12)]]]});this.inst(P.bed||[],[[Md.bed(),v]],120);
    {const c=document.createElement('canvas');c.width=c.height=128;const x=c.getContext('2d');x.fillStyle='#4b4d4f';x.beginPath();x.arc(64,64,63,0,7);x.fill();x.fillStyle='#2c2e30';for(let i=0;i<9;i++)for(let j=0;j<9;j++)if(Math.hypot(i-4,j-4)<4.3)x.fillRect(12+i*12,12+j*12,7,7);x.strokeStyle='#2a2b2d';x.lineWidth=4;x.beginPath();x.arc(64,64,57,0,7);x.stroke();const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;this.inst(P.cover||[],[[new THREE.CircleGeometry(.32,24).rotateX(-Math.PI/2),new THREE.MeshStandardMaterial({map:t,roughness:.5,metalness:.5,polygonOffset:true,polygonOffsetFactor:-3,polygonOffsetUnits:-6})]],90,{cast:false})}
    this.grassInit();
    // parked cars
    const cm=this.carPaint=new THREE.MeshPhysicalMaterial({vertexColors:true,roughness:.38,metalness:.35,clearcoat:.8,clearcoatRoughness:.06}),dm=this.carDet=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.14,metalness:.2});this.cars=[0,1,2].map(Md.car);
    this.cc=[0xe9ebec,0xe9ebec,0x17191b,0x17191b,0x6d7378,0x8d9499,0xb9bec1,0x23395c,0x7c1a1e,0x2e4a3d,0x3e4449,0x51718f];
    const pc=(p,q)=>q.setHex(this.cc[p[5]*7%12]);this.carMid=this.cars.map(c=>[simplify(c.body,.07),simplify(c.det,.055)]);this.carLow=this.cars.map(c=>[simplify(c.body,.28),simplify(c.det,.3)]);
    this.cars.forEach((c,i)=>{const m=this.carMid[i],l=this.carLow[i];this.inst((P.car||[]).filter(p=>[0,1,0,1,2,0,1,0][p[5]%8]==i),[[l[0],cm,pc],[l[1],dm]],420,{mid:[[28,[[c.body,cm,pc],[c.det,dm]],m],[85,[[m[0],cm,pc],[m[1],dm]],l]]})});
    // parked bicycles
    const lk=Md.fork();lk.translate(.4,0,0);const w1=Md.wheel().translate(-.52,Md.WR,0),w2=Md.wheel().translate(.58,Md.WR,0);this.bm=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.35,metalness:.45});
    const bt=(p,c)=>c.setHex([0x1b1d1f,0x2c5a7a,0x7a2420,0x3f5b46,0xc9c9c4,0x8a6a2e][p[5]]),lb=[Md.merge([low.det(),low.fork().translate(.4,0,0),low.wheel().translate(-.52,Md.WR,0),low.wheel().translate(.58,Md.WR,0)]),low.frame()];
    this.inst(P.pbike||[],[[lb[0],this.bm],[lb[1],this.bm,bt]],130,{mid:[[16,[[Md.merge([Md.bikeDet(),lk,w1,w2]),this.bm],[Md.frame(),this.bm,bt]],lb]]});
    this.signs()}
  grassInit(){const g=[];for(let i=0;i<3;i++){const q=new THREE.PlaneGeometry(.42,.085).translate(0,.03,0).rotateY(i*1.05);q.deleteAttribute('uv');q.setAttribute('uv',new THREE.Float32BufferAttribute([0,1,1,1,0,.3,1,.3],2));const n=q.attributes.normal;for(let k=0;k<4;k++)n.setXYZ(k,0,1,0);g.push(Md.col(q,0xffffff))}
    const t=tex('grassy.png',true,false),m=plant(new THREE.MeshStandardMaterial({map:t,vertexColors:true,alphaTest:.3,side:2,roughness:1}));m.color.setRGB(.62,.66,.36);this.gN=9000;const I=this.gr=new THREE.InstancedMesh(Md.merge(g),m,this.gN);I.frustumCulled=false;I.receiveShadow=true;I.count=0;this.gp=[1e9,0];for(let i=0;i<this.gN;i++)I.setColorAt(i,new THREE.Color(1,1,1));this.s.add(I)}
  grass(x,z,fx,fz){const I=this.gr;if(!I||!I.visible)return;const X=x+fx*7,Z=z+fz*7;if(Math.hypot(X-this.gp[0],Z-this.gp[1])<1.5)return;this.gp=[X,Z];const S=.25,R=12.5,a=I.instanceMatrix.array,q=I.instanceColor.array;let n=0;const i0=Math.ceil((X-R)/S),i1=Math.floor((X+R)/S),j0=Math.ceil((Z-R)/S),j1=Math.floor((Z+R)/S);
    if((this.cy||0)<14)for(let i=i0;i<=i1&&n<this.gN;i++)for(let j=j0;j<=j1&&n<this.gN;j++){let h=Math.sin(i*127.1+j*311.7)*43758.5453;h-=Math.floor(h);let k=Math.sin(i*269.5+j*183.3)*28001.83;k-=Math.floor(k);const px=(i+h-.5)*S,pz=(j+k-.5)*S,D=Math.hypot(px-X,pz-Z);if(D>R||this.hard(px,pz)||this.hard(px+.2,pz)||this.hard(px-.2,pz)||this.hard(px,pz+.2)||this.hard(px,pz-.2))continue;const s=(.55+.7*k)*Math.min(1,(R-D)/3.5),c=Math.cos(h*6.28)*s,t=Math.sin(h*6.28)*s,o=n*16;
      a[o]=c;a[o+1]=0;a[o+2]=-t;a[o+3]=0;a[o+4]=0;a[o+5]=s;a[o+6]=0;a[o+7]=0;a[o+8]=t;a[o+9]=0;a[o+10]=c;a[o+11]=0;a[o+12]=px;a[o+13]=this.ht(px,pz)+.085;a[o+14]=pz;a[o+15]=1;q[n*3]=.8+.4*h;q[n*3+1]=.85+.25*k;q[n*3+2]=.7+.3*h;n++}
    I.count=n;for(const[b,w]of[[I.instanceMatrix,16],[I.instanceColor,3]]){b.clearUpdateRanges();b.addUpdateRange(0,n*w);b.needsUpdate=true}}
  signs(){const P=this.w.props,g2=(fn,w=256,h=256)=>{const c=document.createElement('canvas');c.width=w;c.height=h;fn(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return t};
    const yieldT=g2(x=>{x.fillStyle='#c8202c';x.beginPath();x.moveTo(6,20);x.lineTo(250,20);x.lineTo(128,236);x.fill();x.fillStyle='#f6d51f';x.beginPath();x.moveTo(50,46);x.lineTo(206,46);x.lineTo(128,184);x.fill()}),crossT=g2(x=>{x.fillStyle='#fff';x.fillRect(4,4,248,248);x.fillStyle='#1660a8';x.fillRect(12,12,232,232);x.fillStyle='#fff';x.beginPath();x.moveTo(128,34);x.lineTo(220,210);x.lineTo(36,210);x.fill();x.fillStyle='#111';x.beginPath();x.arc(130,84,11,0,7);x.fill();x.lineWidth=13;x.strokeStyle='#111';x.beginPath();x.moveTo(130,98);x.lineTo(126,140);x.lineTo(104,184);x.moveTo(126,140);x.lineTo(150,184);x.moveTo(130,108);x.lineTo(106,128);x.moveTo(130,108);x.lineTo(154,126);x.stroke();for(let i=0;i<5;i++)x.fillRect(56+i*32,190,18,12)});
    const pole=Md.merge([Md.cyl(.03,.03,2.9,0,1.45,0,0x8d9395),Md.box(.02,.62,.62,-.005,2.55,0,0x7b8183)]),pole2=Md.cyl(.03,.03,2.9,0,1.45,0,0x8d9395);
    [[0,yieldT,pole2],[1,crossT,pole]].forEach(([v,t,p])=>{const L=(P.sign||[]).filter(q=>q[5]==v);this.inst(L,[[p,this.vm],[new THREE.PlaneGeometry(.7,.7).rotateY(Math.PI/2).translate(.04,2.55,0),new THREE.MeshStandardMaterial({map:t,alphaTest:.5,roughness:.4,side:2})]],230)});
    const cyc=g2((x)=>{x.strokeStyle=x.fillStyle='#fff';x.lineWidth=12;x.beginPath();x.arc(60,160,38,0,7);x.stroke();x.beginPath();x.arc(196,160,38,0,7);x.stroke();x.beginPath();x.moveTo(60,160);x.lineTo(96,92);x.lineTo(170,92);x.lineTo(124,160);x.lineTo(60,160);x.moveTo(124,160);x.lineTo(88,78);x.moveTo(72,76);x.lineTo(108,76);x.moveTo(196,160);x.lineTo(164,70);x.lineTo(190,62);x.stroke()});
    this.inst(P.cyc||[],[[new THREE.PlaneGeometry(1.1,1.5).rotateX(-Math.PI/2).rotateY(-Math.PI/2),new THREE.MeshStandardMaterial({map:cyc,alphaTest:.4,roughness:.8,polygonOffset:true,polygonOffsetFactor:-3,polygonOffsetUnits:-6})]],160,{cast:false});
    // text atlases: shop signs and street names
    const items=[...this.w.signs.map(s=>({x:s[0],z:-s[1],y:s[2],nx:s[3],nz:-s[4],w:s[5],h:s[6],t:s[7],l:s[8]})),...this.w.names.map(n=>({x:n[0],y:n[1]+2.35,z:n[2],nx:Math.cos(n[3]),nz:-Math.sin(n[3]),w:Math.min(1.5,.3+n[4].length*.075),h:.24,t:n[4],st:1}))];
    this.inst(this.w.names.map(n=>[n[0],n[1],n[2],n[3],1,0]),[[Md.cyl(.03,.03,2.62,0,1.31,0,0x8d9395),this.vm]],200);
    const R=28,C=2,N=R*C;for(let a=0;a<items.length;a+=N){const S=items.slice(a,a+N),c=document.createElement('canvas');c.width=1024;c.height=2016;const x=c.getContext('2d'),pos=[],uv=[],nr=[];x.textAlign='center';x.textBaseline='middle';
      S.forEach((s,i)=>{const cx=(i%C)*512,cy=(i/C|0)*72;if(s.st){x.fillStyle='#fff';x.fillRect(cx,cy,512,72);x.fillStyle='#17498a';x.fillRect(cx+5,cy+5,502,62);x.fillStyle='#fff'}else x.fillStyle=s.l?'#f4efe2':'#1d1f21';
        const F=s.st?'600 44px "Segoe UI",Arial':['700 50px Georgia','600 50px "Segoe UI",Arial','700 46px "Trebuchet MS",Arial','italic 600 50px Georgia'][s.t.length%4];x.font=F;x.save();x.translate(cx+256,cy+38);const as=s.w/s.h*72/512;const tw=x.measureText(s.t).width/as;x.scale(Math.min(1,470/tw)/as,Math.min(1,470/tw*1.15));x.fillText(s.t,0,0);x.restore();
        const X=[s.nz,-s.nx],o=.035,y0=s.y,y1=s.y+s.h,A=[s.x-X[0]*s.w/2+s.nx*o,s.z-X[1]*s.w/2+s.nz*o],B=[s.x+X[0]*s.w/2+s.nx*o,s.z+X[1]*s.w/2+s.nz*o],u0=cx/1024,u1=(cx+512)/1024,v1=1-cy/2016,v0=1-(cy+72)/2016;
        const add=(A,B,f)=>{pos.push(A[0],y0,A[1],B[0],y0,B[1],B[0],y1,B[1],A[0],y0,A[1],B[0],y1,B[1],A[0],y1,A[1]);uv.push(u0,v0,u1,v0,u1,v1,u0,v0,u1,v1,u0,v1);for(let k=0;k<6;k++)nr.push(s.nx*f,0,s.nz*f)};add(A,B,1);if(s.st){const q=p=>[p[0]-2*o*s.nx,p[1]-2*o*s.nz];add(q(B),q(A),-1)}});
      const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setAttribute('normal',new THREE.Float32BufferAttribute(nr,3));
      const m=new THREE.Mesh(g,this.signM=new THREE.MeshStandardMaterial({map:t,emissiveMap:t,emissive:0xffffff,emissiveIntensity:0,alphaTest:.3,roughness:.5}));(this.sm??=[]).push(m.material);m.receiveShadow=true;this.s.add(m)}}
}
