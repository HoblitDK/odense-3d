import * as THREE from 'three';
export const U={time:{value:0},night:{value:0},wet:{value:0},lit:{value:.5},snow:{value:0},lamp:{value:null}};
// street lamp light baked into a map of the whole area: R light, G ground height; lights walls, trees and ground at night
export function lampMap(L,ht){const s=2,w=1400,h=520,d=new Float32Array(w*h*2),R=17;for(const l of L){const x=l[0]/s+w/2,z=l[2]/s+h/2,g=ht(l[0],l[2]);for(let j=Math.max(0,Math.floor(z-R/s));j<Math.min(h,z+R/s);j++)for(let i=Math.max(0,Math.floor(x-R/s));i<Math.min(w,x+R/s);i++){const q=Math.hypot(i+.5-x,j+.5-z)*s;if(q>R)continue;const k=(j*w+i)*2,f=1-(q/R)**2,v=f*f/(1+(q/4.5)**2);if(v>.002){d[k+1]=Math.max(d[k+1],g+.01);d[k]+=v}}}
  const n=new Uint16Array(w*h*2);for(let i=0;i<n.length;i++)n[i]=THREE.DataUtils.toHalfFloat(d[i]);const t=new THREE.DataTexture(n,w,h,THREE.RGFormat,THREE.HalfFloatType);t.magFilter=t.minFilter=THREE.LinearFilter;t.needsUpdate=true;U.lamp.value=t}
const T=new THREE.TextureLoader();export const tex=(n,srgb=true,rep=true)=>{const t=T.load('tex/'+n);t.colorSpace=srgb?THREE.SRGBColorSpace:THREE.NoColorSpace;if(rep)t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=8;return t};
const cache={};const tx=(n,s)=>cache[n]||(cache[n]=tex(n+'.jpg',s));
const NOISE=`
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}`;
function patch(m,o={}){
  m.onBeforeCompile=s=>{
    Object.assign(s.uniforms,{uTime:U.time,uNight:U.night,uWet:U.wet,uLit:U.lit,uLamp:U.lamp});
    s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>\nvarying vec3 vW;varying vec3 vWN;${o.inst?'attribute vec4 iw;attribute vec2 is2;varying vec4 vI;varying vec2 vQ;varying vec2 vS;':''}${o.win?'varying vec2 vB;':''}`)
      .replace('#include <project_vertex>',`#include <project_vertex>\n vec4 wq=vec4(transformed,1.);\n#ifdef USE_INSTANCING\n wq=instanceMatrix*wq;\n#endif\n vW=(modelMatrix*wq).xyz;vWN=normalize(mat3(modelMatrix)*objectNormal);${o.inst?'vI=iw;vQ=uv;vS=is2;':''}${o.win?'vB=uv1;':''}`);
    if(o.win)s.vertexShader=s.vertexShader.replace('#include <uv_pars_vertex>','#include <uv_pars_vertex>\n#ifndef USE_UV1\nattribute vec2 uv1;\n#endif');
    s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>\nvarying vec3 vW;varying vec3 vWN;uniform float uTime,uNight,uWet,uLit;uniform sampler2D uLamp;${o.inst?'varying vec4 vI;varying vec2 vQ;varying vec2 vS;':''}${o.win?'varying vec2 vB;':''}${NOISE}`);
    if(!o.water)s.fragmentShader=s.fragmentShader.replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
      if(uNight>.01){vec2 l=texture2D(uLamp,(vW.xz+vWN.xz*1.1+vec2(1400.,520.))/vec2(2800.,1040.)).rg;totalEmissiveRadiance+=diffuseColor.rgb*vec3(1.,.70,.40)*l.r*uNight*.62*exp(-max(0.,vW.y-l.g-4.2)*.32);}`);
    if(o.macro)s.fragmentShader=s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
      {float a=vn(vW.xz*.13),b=vn(vW.xz*.9+7.);diffuseColor.rgb*=mix(1.-${o.macro},1.+${o.macro}*.6,a*.65+b*.35);${o.ground||''}}`);
    if(o.wall)s.fragmentShader=s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
      {float a=vn(vec2(vW.x+vW.z,vW.y*.35)*.55),b=vn(vec2((vW.x-vW.z)*2.3,vW.y*.5));diffuseColor.rgb*=mix(.86,1.06,a*.6+b*.4);}`);
    if(o.win)s.fragmentShader=s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
      float wg=0.;vec3 wem=vec3(0.);{vec2 c=fract(vB),id=floor(vB);vec2 w=vec2(.27,.27);vec2 q=(c-vec2(.5,.52))/w;
      float aa=fwidth(vB.x)*2.;float inx=1.-smoothstep(1.-aa/w.x,1.,abs(q.x)),iny=1.-smoothstep(1.-aa/w.y,1.,abs(q.y));float inn=inx*iny;
      float fr=max(step(.86,abs(q.x)),max(step(.9,abs(q.y)),max(step(abs(q.x),.05),step(abs(q.y-.35),.04))))*smoothstep(.12,.05,aa);
      float sh=smoothstep(.55,1.,q.y)*.5+smoothstep(.7,1.,-q.x)*.25;
      vec3 gl=mix(vec3(.035,.045,.055),vec3(.16,.2,.24),h21(id+floor(vW.xz*.05)));gl=mix(gl,vec3(.72,.72,.69),fr);gl*=1.-sh;
      diffuseColor.rgb=mix(diffuseColor.rgb,gl,inn);wg=inn*(1.-fr);
      float r=h21(id*1.7+floor(vW.xz*.037));wem=step(r,uLit*.55)*vec3(1.,.72,.4)*(.35+.9*h21(id+3.))*uNight*wg*1.1;}`)
      .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.12,wg);').replace('#include <normal_fragment_maps>','#include <normal_fragment_maps>\nnormal=normalize(mix(normal,normalize(vNormal)*(gl_FrontFacing?1.:-1.),wg));').replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=wem;');
    if(o.inst)s.fragmentShader=s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
      // glass with a cheap room behind it
      vec3 wem=vec3(0.);{vec3 V=normalize(vW-cameraPosition);vec3 N=normalize(vI.xyz);vec3 X=vec3(N.z,0.,-N.x);float vz=max(-dot(V,N),.12);vec2 o=vec2(dot(V,X),V.y)/vz;vec2 p=(vQ-vec2(.0,.0))*vS;p.x*=1.;
      float dep=1.9;vec2 b=p+o*dep;float r=vI.w;float cur=smoothstep(.34,.3,min(vQ.x,1.-vQ.x)*(1.3+r));bool shop=vS.x>1.9&&vS.y>2.1;
      vec3 room=mix(vec3(.20,.17,.14),vec3(.30,.29,.27),fract(r*7.3));float fl=step(b.y,-.35),ce=step(vS.y+.45,b.y);room*=mix(1.,.45,fl)*mix(1.,1.5,ce);room*=.55+.45*vn(b*1.6+r*40.);
      if(shop){vec2 g=b*vec2(2.6,2.1)+r*30.;vec2 gi=floor(g),gf=fract(g);float k=h21(gi);float bx=step(.12,gf.x)*step(gf.x,.5+.4*k)*step(gf.y,.35+.5*h21(gi+5.))*step(.3,k)*step(b.y,1.9)*step(.15,b.y);
       room=mix(vec3(.46,.44,.40),vec3(.30,.27,.23),fract(r*3.1));room=mix(room,.12+.55*vec3(h21(gi+1.),h21(gi+2.)*.9,h21(gi+3.)*.8),bx);room*=1.-.5*step(gf.y,.06)*step(b.y,1.9);room*=.6+.4*smoothstep(-.4,2.4,b.y);}
      vec3 ct=mix(vec3(.62,.6,.56),vec3(.5,.45,.38),fract(r*13.));float cv=(shop||fract(r*3.7)<.35)?0.:cur;
      float on=step(fract(r*5.13+.17),shop?.85:uLit);vec3 lc=mix(vec3(1.,.66,.34),vec3(1.,.86,.66),fract(r*11.));
      diffuseColor.rgb=mix(room*.42,ct*.7*(.8+.2*sin(vQ.x*90.)),cv*.9);
      wem=on*uNight*lc*(mix(room*(shop?1.5:2.1),ct*.75,cv));}`).replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=wem;');
    if(o.rain)s.fragmentShader=s.fragmentShader.replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>
      {float pud=smoothstep(.52,.66,vn(vW.xz*.35)*.7+vn(vW.xz*1.7)*.3)*step(.9,vWN.y);float w=uWet*(.55+.45*pud);roughnessFactor=mix(roughnessFactor,mix(.38,.05,pud),w*${o.rain.toFixed(2)});diffuseColor.rgb*=1.-.42*w;}`);
    if(o.frag)s.fragmentShader=o.frag(s.fragmentShader);if(o.vert)s.vertexShader=o.vert(s.vertexShader);
  };
  m.customProgramCacheKey=()=>JSON.stringify(o)+(o.frag||'')+(o.vert||'');return m}
function std(name,size,o={}){const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:o.r??.9,metalness:o.m||0,color:o.c??0xffffff});
  if(name){const a=tx(name,true),b=tx(name+'_n',false);m.map=a.clone();m.normalMap=b.clone();for(const t of[m.map,m.normalMap])t.repeat.set(1/size[0],1/size[1]);m.normalScale.set(o.n??1,o.n??1)}
  m.envMapIntensity=o.env??1;if(o.po){m.polygonOffset=true;m.polygonOffsetFactor=-2;m.polygonOffsetUnits=-4}return patch(m,o)}
export const M={};
export function make(){
  const g={rain:1};
  Object.assign(M,{
   brick:std('brick',[.95,.95],{wall:1,n:.9}),plaster:std('plaster',[2.4,2.4],{wall:1,n:.5}),wood:std('wood',[1.2,1.2],{n:.6,r:.8}),concrete:std('concrete',[2.4,2.4],{wall:1,r:.85,n:.6}),cladding:std('concrete',[3,3],{r:.55,m:.25,n:.15}),
   tile:std('tile',[1.6,1.98],{n:1.1,r:.82,macro:.22,rain:.5}),slate:std('slate',[2.4,2.1],{n:.7,r:.75,macro:.15,rain:.6}),felt:std('concrete',[1.8,1.8],{macro:.25,r:.95,rain:.6}),copper:std('concrete',[2,2],{r:.6,m:.15,macro:.2}),metalroof:std('concrete',[2,2],{r:.45,m:.4}),
   glassroof:std(null,0,{r:.08,m:.1,env:1.4}),metal:std(null,0,{r:.5,m:.35}),granite:std('concrete',[.8,.8],{r:.8,n:.8,macro:.18,rain:.8}),fabric:std(null,0,{r:.95}),steel:std(null,0,{r:.32,m:.85}),
   asphalt:std('asphalt',[2.2,2.2],{macro:.2,rain:1,r:.94,n:.7,c:0xc9cbd0}),asphalt2:std('asphalt',[2.2,2.2],{macro:.28,rain:1,r:.95,n:.8,c:0xe2e0dc}),cycle:std('asphalt',[1.6,1.6],{macro:.16,rain:1,r:.93,n:.6,c:0xd6d6da}),
   slab:std('slab',[2.5,3.2],{macro:.2,rain:1,r:.88}),setts:std('setts',[1.55,1.55],{macro:.18,rain:1,r:.85,n:1.2}),cobble:std('cobble',[1.7,1.7],{macro:.2,rain:1,r:.85,n:1.3}),gravel:std('gravel',[1.2,1.2],{macro:.2,rain:.5,c:0xe8dcc4}),ballast:std('gravel',[1.5,1.5],{macro:.25,c:0xb8aaa0}),
   grass:std('grass',[2.6,2.6],{macro:.38,rain:.25,r:1,c:0xd8e0c0,ground:'diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.25,1.12,.8),smoothstep(.5,.85,a));'}),soil:std('gravel',[1.6,1.6],{macro:.3,c:0x8a7258}),rubber:std('asphalt',[2,2],{c:0xc8795a,macro:.1,rain:.7}),
   hedge:std('hedge',[1.1,1.1],{n:1.2,r:.95,macro:.25}),paint:std(null,0,{r:.7,po:1,macro:.22,rain:.9}),
   frame:std(null,0,{r:.55})});
  M.railglass=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.06,metalness:.1,transparent:true,opacity:.34,side:2});
  for(const k of['brick','plaster','concrete','wood','cladding']){const b=M[k],m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:b.roughness,map:b.map,normalMap:b.normalMap});M[k+'_w']=patch(m,{wall:1,win:1})}
  M.glass=patch(new THREE.MeshStandardMaterial({vertexColors:true,roughness:.06,metalness:.12,envMapIntensity:1.5}),{inst:1});
  M.fabric.side=2;
  // water
  const w=new THREE.MeshStandardMaterial({color:0x2c3a30,roughness:.09,metalness:0,envMapIntensity:1.2});
  M.water=patch(w,{water:1,frag:f=>f.replace('#include <normal_fragment_maps>',`{vec2 p=vW.xz;float t=uTime;float e=.06;
     #define WH(q) (vn(q*.9+vec2(t*.25,t*.12))+.55*vn(q*2.3-vec2(t*.3,-t*.2))+.25*vn(q*6.+t*.5)+uWet*.5*vn(q*11.+t*3.))
     float a=WH(p),b=WH(p+vec2(e,0.)),c=WH(p+vec2(0.,e));vec3 nw=normalize(vec3((a-b)*.55,1.,(a-c)*.55)*vec3(1.,e*6.,1.));normal=normalize((viewMatrix*vec4(nw,0.)).xyz);}`)});
  return M}
export const patchMat=patch;
// gives every other lit material in the scene (people, cars, bikes, benches) the same street lamp light
export function lampAll(S){const done=new Set();S.traverse(o=>{for(const m of o.isMesh?[].concat(o.material):[]){if(!m.isMeshStandardMaterial||m.userData.lamp||done.has(m))continue;done.add(m);m.userData.lamp=1;const f=m.onBeforeCompile,k=m.customProgramCacheKey.bind(m);
  m.onBeforeCompile=(s,r)=>{f&&f.call(m,s,r);if(s.fragmentShader.includes('uLamp'))return;s.uniforms.uLamp=U.lamp;s.uniforms.uNightL=U.night;
    s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vLw;').replace('#include <project_vertex>','#include <project_vertex>\n{vec4 lq=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nlq=instanceMatrix*lq;\n#endif\nvLw=(modelMatrix*lq).xyz;}');
    s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vLw;uniform sampler2D uLamp;uniform float uNightL;').replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\nif(uNightL>.01){vec2 l=texture2D(uLamp,(vLw.xz+vec2(1400.,520.))/vec2(2800.,1040.)).rg;float up=.55+.45*dot(normalize(vNormal),normalize((viewMatrix*vec4(0.,1.,0.,0.)).xyz));totalEmissiveRadiance+=diffuseColor.rgb*vec3(1.,.70,.40)*l.r*uNightL*.62*up*exp(-max(0.,vLw.y-l.g-4.2)*.32);}')};
  const src=f?String(f).length:0;m.customProgramCacheKey=()=>k()+'|lamp'+src;m.needsUpdate=true}})}
