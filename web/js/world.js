import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {M,U,tex,patchMat} from './materials.js';
import * as Md from './models.js';
export const gz=async u=>{const r=await fetch(u);if(!r.ok)throw Error(u+' '+r.status);return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()};
export class World{
  constructor(scene){this.s=scene;this.tiles=new Map();this.chunks=[];this.lamps=[];this.tmp=new THREE.Object3D()}
  async meta(){const g=async(u,t)=>{const r=await fetch('data/'+u);if(!r.ok)throw Error(u+' '+r.status);return r[t]()};
    const [w,h,win,cl]=await Promise.all([g('world.json','json'),gz('data/height.glz'),gz('data/windows.glz'),new Promise((a,b)=>{const i=new Image;i.onload=()=>a(i);i.onerror=b;i.src='data/class.png'})]);
    this.w=w;[this.x0,this.x1,this.n0,this.n1]=w.extent;this.hm=new Int16Array(h);this.hw=(this.x1-this.x0)/2+1;this.hh=(this.n1-this.n0)/2+1;this.win=new Float32Array(win);
    const c=document.createElement('canvas');c.width=cl.width;c.height=cl.height;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(cl,0,0);const d=x.getImageData(0,0,c.width,c.height).data;this.cw=c.width;this.ch=c.height;this.cls=new Uint8Array(c.width*c.height);for(let i=0;i<this.cls.length;i++)this.cls[i]=d[i*4];
    this.pg=await new GLTFLoader().loadAsync('data/windows.glb').then(g=>{const o={};g.scene.traverse(m=>{if(m.isMesh){let n=m.name.replace(/_\d+$/,'');if(!/^w\d/.test(n))n=m.parent.name;(o[n]??={})[m.material.name]=m.geometry}});return o})}
  ht(x,z){const u=Math.min(Math.max((x-this.x0)/2,0),this.hw-1.001),v=Math.min(Math.max((-z-this.n0)/2,0),this.hh-1.001),i=u|0,j=v|0,a=u-i,b=v-j,h=this.hm,w=this.hw,k=j*w+i;return((h[k]*(1-a)+h[k+1]*a)*(1-b)+(h[k+w]*(1-a)+h[k+w+1]*a)*b)/100}
  c(x,z){const i=((x-this.x0)*2)|0,j=((this.n1+z)*2)|0;return i<0||j<0||i>=this.cw||j>=this.ch?9:this.cls[j*this.cw+i]}
  solid(x,z){const c=this.c(x,z);return c==9||c==12||c==8}
  lift(c){return c==1?0:c==3?.07:.1}
  gy(x,z){let l=0;for(const[a,b]of[[.2,0],[-.2,0],[0,.2],[0,-.2]])l+=this.lift(this.c(x+a,z+b));return this.ht(x,z)+l/4}
  async loadTile(k){if(this.tiles.has(k))return;const t={k,g:new THREE.Group()};this.tiles.set(k,t);const[i,j]=k.split('_').map(Number),T=this.w.tile;t.box=[this.x0+i*T,-(this.n0+(j+1)*T),this.x0+(i+1)*T,-(this.n0+j*T)];
    const g=await new GLTFLoader().parseAsync(await gz(`data/tiles/${k}.glz`),'');const nodes=[...g.scene.children];
    for(const n of nodes){const kind=n.name.split('_')[0];n.traverse(m=>{if(m.isMesh){const mn=m.material.name;m.material=M[mn]||M.concrete;if(!M[mn])console.warn('material',mn);const gr=kind=='ground';m.receiveShadow=true;m.castShadow=!gr||mn=='hedge'||mn=='metal'||mn=='brick'||mn=='concrete';if(mn=='water'||mn=='paint'||mn=='railglass')m.castShadow=false;m.matrixAutoUpdate=false;m.updateMatrix()}});t[kind]=n;t.g.add(n)}
    const[o,n]=this.w.tiles[k].w;if(n)this.windows(t,o,n);this.s.add(t.g);t.g.updateMatrixWorld(true);this.lod(t);return t}
  windows(t,o,n){const S=12,w=this.win,by={},q=new THREE.Quaternion(),Y=new THREE.Vector3(0,1,0),p=new THREE.Vector3(),sc=new THREE.Vector3(),m=new THREE.Matrix4(),G=new THREE.Group();let ng=0;for(let i=o;i<o+n;i++){const ty=w[i*S+7];(by[ty]??=[]).push(i);if(ty!=9)ng++}
    const gg=new THREE.PlaneGeometry(1,1).translate(0,.5,.012),A=new Float32Array(ng*4),B=new Float32Array(ng*2),gl=new THREE.InstancedMesh(gg,M.glass,ng);const wc=new Float32Array(12).fill(1);gg.setAttribute('color',new THREE.BufferAttribute(wc,3));let k=0;const c=new THREE.Color();
    for(const ty in by){const L=by[ty],f=new THREE.InstancedMesh(this.pg['w'+ty].frame,M.frame,L.length);L.forEach((i,a)=>{const b=i*S,nx=w[b+3],nz=w[b+4];q.setFromAxisAngle(Y,Math.atan2(nx,nz));p.set(w[b],w[b+1],w[b+2]);sc.set(w[b+5],w[b+6],1);f.setMatrixAt(a,m.compose(p,q,sc));f.setColorAt(a,c.setRGB(w[b+8],w[b+9],w[b+10],THREE.SRGBColorSpace));
        if(ty!=9){const d=ty==5;if(d){p.y+=w[b+6]*.72;sc.y*=.28}gl.setMatrixAt(k,m.compose(p,q,sc));A.set([nx,0,nz,w[b+11]],k*4);B.set([w[b+5],sc.y],k*2);k++}});f.receiveShadow=true;f.computeBoundingSphere();G.add(f)}
    gg.setAttribute('iw',new THREE.InstancedBufferAttribute(A,4));gg.setAttribute('is2',new THREE.InstancedBufferAttribute(B,2));if(ng){gl.computeBoundingSphere();gl.receiveShadow=true;G.add(gl)}t.win=G;t.g.add(G)}
  lod(t,cx=this.cx||0,cz=this.cz||0){const b=t.box,d=Math.hypot(Math.max(b[0]-cx,0,cx-b[2]),Math.max(b[1]-cz,0,cz-b[3]));t.d=d;const near=d<(t.near?this.hd+20:this.hd);t.near=near;const has=!!t.hero;if(t.hero)t.hero.visible=near;if(t.win)t.win.visible=near;if(t.far)t.far.visible=!near||!has;t.g.visible=d<this.vd}
  hd=150;vd=1500;
  update(cx,cz){this.cx=cx;this.cz=cz;for(const t of this.tiles.values())if(t.box)this.lod(t,cx,cz);for(const c of this.chunks){const d=Math.hypot(c.x-cx,c.z-cz)-90;c.o.visible=d<c.far&&d>=c.near}}
  // ---- instanced props ----
  inst(list,geos,far,o={}){ // list of [x,y,z,ang,scale,v]; geos: [[geo,mat,tint?]]
    const ch={};for(const p of list){const k=(p[0]/128|0)+'_'+(p[2]/128|0)+(p[0]<0?'a':'')+(p[2]<0?'b':'');(ch[k]??=[]).push(p)}
    const d=this.tmp,c=new THREE.Color();for(const k in ch){const L=ch[k];let x=0,z=0;for(const p of L){x+=p[0]/L.length;z+=p[2]/L.length}
      const G=new THREE.Group();for(const[geo,mat,tint]of geos){const m=new THREE.InstancedMesh(geo,mat,L.length);L.forEach((p,i)=>{d.position.set(p[0],p[1],p[2]);d.rotation.set(0,p[3]+(o.rot||0),0);const s=o.ns?1:p[4];d.scale.set(s,s*(o.vy?o.vy(p):1),s);d.updateMatrix();m.setMatrixAt(i,d.matrix);if(tint)m.setColorAt(i,tint(p,c,i))});m.castShadow=o.cast!==false;m.receiveShadow=true;m.computeBoundingSphere();G.add(m)}
      this.s.add(G);this.chunks.push({o:G,x,z,far,near:o.near??-1e9})}}
  props(){const P=this.w.props,v=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.6,metalness:.15}),g=k=>k&&k;this.vm=v;
    const by=(k,far,o)=>{const L=P[k]||[];const V=Md.props[k];V.forEach((geo,i)=>{if(geo){const q=L.filter(p=>p[5]%V.length==i);if(q.length)this.inst(q,[[geo,v]],far,o)}})};
    by('bench',170,{rot:Math.PI/2});for(const k of['bin','rack','picnic','bollard','table','busstop','play','signal','fountain'])by(k,k=='rack'||k=='bollard'||k=='table'?130:210);by('parasol',230);by('lamp',330);
    // statues: bronze figure on a plinth
    const br=Md.person(false);for(const n of['part'])br.deleteAttribute(n);br.scale(1.25,1.25,1.25).translate(0,1.1,0);Md.col(br,0x4d5a4a);const big=Md.merge([Md.props.statue[0],br]);const st=P.statue||[];this.inst(st.filter(p=>p[5]==1),[[big,v]],260);this.inst(st.filter(p=>p[5]!=1),[[Md.props.statue[0],v]],200);
    // lamp heads and light pools
    const gm=this.glow=new THREE.MeshStandardMaterial({color:0xdedad0,emissive:0xffc27a,emissiveIntensity:0,roughness:.4});[0,1].forEach(i=>{const L=(P.lamp||[]).filter(p=>p[5]%2==i);this.inst(L,[[Md.props.lampGlow[i],gm]],700,{cast:false})});
    for(const p of P.lamp||[]){const o=p[5]?0:1.1;this.lamps.push([p[0]+Math.cos(p[3])*o,p[1]+(p[5]?4.1:5.7),p[2]-Math.sin(p[3])*o,p[5]])}
    const cv=document.createElement('canvas');cv.width=cv.height=128;const x=cv.getContext('2d'),gr=x.createRadialGradient(64,64,2,64,64,64);gr.addColorStop(0,'rgba(255,255,255,1)');gr.addColorStop(.35,'rgba(255,255,255,.42)');gr.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=gr;x.fillRect(0,0,128,128);
    this.pool=new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(cv),color:0xffb566,transparent:true,opacity:0,blending:THREE.AdditiveBlending,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-8});
    this.inst(this.lamps.map(l=>[l[0],this.gy(l[0],l[2])+.06,l[2],0,l[3]?10:14,0]),[[new THREE.PlaneGeometry(1,1).rotateX(-Math.PI/2),this.pool]],500,{cast:false});
    // trees
    const near=72;for(let k=0;k<4;k++){const L=(P.tree||[]).filter(p=>p[5]==k),t=tex(`leaf${k}.png`,true,false);const lm=(near)=>patchMat(new THREE.MeshStandardMaterial({map:t,vertexColors:true,alphaTest:.42,side:2,roughness:.95,envMapIntensity:.75}),{leaf:1,near,vert:s=>s.replace('#include <begin_vertex>',`#include <begin_vertex>\n float sw=sin(uTime*1.3+position.x*1.7+position.y)*.035+sin(uTime*2.7+position.z*3.)*.018;transformed.x+=sw;transformed.z+=sw*.7;`).replace('#include <common>','#include <common>\nuniform float uTime;'),
        frag:f=>f.replace('#include <lights_fragment_begin>',`#include <lights_fragment_begin>\n #if NUM_DIR_LIGHTS>0\n {vec3 L=directionalLights[0].direction;float b=pow(max(dot(normalize(vViewPosition),-L),0.),3.)*.55+.12;reflectedLight.directDiffuse+=directionalLights[0].color*diffuseColor.rgb*vec3(1.05,1.15,.45)*b*.3;}\n #endif`).replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')});
      const A=Md.tree(k,true,3),A2=Md.tree(k,true,8),B=Md.tree(k,false,5),bm=M.bark??=(()=>{const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:1,map:tex('bark.jpg'),normalMap:tex('bark_n.jpg',false)});m.map.repeat.set(2,6);m.normalMap.repeat.set(2,6);return m})(),n=lm(1);
      const tint=(p,c,i)=>{const r=((p[0]*13.7+p[2]*7.1)%1+1)%1;return c.setRGB(.86+.3*r,.92+.16*r,.8+.2*r)};
      L.forEach((p,i)=>p.i=i);const a=L.filter(p=>p.i%2),b=L.filter(p=>!(p.i%2)),vy=p=>.9+(((p[0]*3.1)%1+1)%1)*.25;
      this.inst(a,[[A.leaf,n,tint],[A.trunk,bm]],near,{vy});this.inst(b,[[A2.leaf,n,tint],[A2.trunk,bm]],near,{vy});this.inst(L,[[B.leaf,n,tint],[B.trunk,bm]],1400,{near,vy})}
    for(let k=0;k<3;k++){const t=tex(`leaf${k}.png`,true,false),m=new THREE.MeshStandardMaterial({map:t,vertexColors:true,alphaTest:.4,side:2,roughness:1});this.inst((P.bush||[]).filter(p=>p[5]==k),[[Md.bush(k),m]],260)}
    this.inst(P.grassy||[],[[Md.grassy(),new THREE.MeshStandardMaterial({map:tex('grassy.png',true,false),vertexColors:true,alphaTest:.35,side:2,roughness:1}),(p,c)=>c.setHex([0xffffff,0xe8dca8,0xc9b2d0][p[5]])]],75,{cast:false});
    // parked cars
    const cm=this.carPaint=new THREE.MeshPhysicalMaterial({vertexColors:true,roughness:.38,metalness:.35,clearcoat:.8,clearcoatRoughness:.06}),dm=this.carDet=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.14,metalness:.2});this.cars=[0,1,2].map(Md.car);
    this.cc=[0xe9ebec,0xe9ebec,0x17191b,0x17191b,0x6d7378,0x8d9499,0xb9bec1,0x23395c,0x7c1a1e,0x2e4a3d,0x3e4449,0x51718f];
    this.cars.forEach((c,i)=>this.inst((P.car||[]).filter(p=>[0,1,0,1,2,0,1,0][p[5]%8]==i),[[c.body,cm,(p,q)=>q.setHex(this.cc[p[5]*7%12])],[c.det,dm]],380));
    // parked bicycles
    const lk=Md.fork();lk.translate(.4,0,0);const w1=Md.wheel().translate(-.52,Md.WR,0),w2=Md.wheel().translate(.58,Md.WR,0);this.bm=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.35,metalness:.45});
    this.inst(P.pbike||[],[[Md.merge([Md.bikeDet(),lk,w1,w2]),this.bm],[Md.frame(),this.bm,(p,c)=>c.setHex([0x1b1d1f,0x2c5a7a,0x7a2420,0x3f5b46,0xc9c9c4,0x8a6a2e][p[5]])]],85);
    this.signs()}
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
