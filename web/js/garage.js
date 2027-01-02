// The car park under the city: a second and a third floor below the street. Fetched near an entrance, thrown away again farther off (tools/garage.py makes the file)
import * as THREE from 'three';
import {M,U} from './materials.js';
import {gz} from './world.js';
import * as Vh from './vehicles.js';
const C=Math.cos,N=Math.sin,NEAR=120,FAR=170;
// entrances and stairs on the map (x, north): only to know when to fetch
const DOORS=[[1087,500],[970,338],[1151,394],[1094,-56],[1102,-49],[1024,-45],[1085,447],[1110,435],[1170,427],[1147,381],[1045,390],[1033,358],[1066,351],[1113,353],[1015,307],[1049,310],[1018,262],[1002,209],[991,180],[967,91],[1001,26],[1007,-7],[1080,-30],[1017,88],[1046,34]];
const LIT=`uniform sampler2D lm;uniform vec4 uE;uniform vec2 uHs;uniform vec3 uSky;uniform vec4 uPt[6];uniform float uK;uniform vec4 uB;uniform vec3 uBs,uH,uHd;uniform float uHk;
 float h1(float n){return mix(uHs.y,uHs.x,clamp((n-115.)/115.,0.,1.));}
 vec4 LM(vec2 p,float lv){vec2 q=clamp((vec2(p.x,-p.y)-uE.xy)*uE.zw,vec2(.002),vec2(.998));return texture2D(lm,vec2(q.x,(q.y+lv)*.5));}`;
// The open part of the ramps: worn road, bare concrete, black steel, lamps (kinds 5 to 9 in the file), set out along each ramp
function rampMat(d){const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.9}),n=d.gate.length,u={uA:{value:M.asphalt.map},uC:{value:M.concrete.map},uN:U.night,uWt:U.wet,uR:{value:d.gate.map(g=>new THREE.Vector4(g[0],-g[1],g[2],-g[3]))},uS:{value:d.gate.map(g=>new THREE.Vector4(g[6]-.45,g[5]/2,g[4],g[7]))},uT:{value:d.gate.map(g=>g[8]-.45)}};
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,u);s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nattribute float kd;varying float vKd;varying vec3 vP;').replace('#include <begin_vertex>','#include <begin_vertex>\nvKd=kd;vP=(modelMatrix*vec4(position,1.)).xyz;');
   s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
varying float vKd;varying vec3 vP;uniform sampler2D uA,uC;uniform float uN,uWt,uT[${n}];uniform vec4 uR[${n}],uS[${n}];float rRo,rMe;vec3 rE;
float rh(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.55);}float rn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(rh(i),rh(i+vec2(1,0)),f.x),mix(rh(i+vec2(0,1)),rh(i+vec2(1,1)),f.x),f.y);}`)
   .replace('#include <color_fragment>',`#include <color_fragment>
{int k=int(vKd+.5);vec3 wn=normalize(cross(dFdx(vP),dFdy(vP)));if(dot(wn,cameraPosition-vP)<0.)wn=-wn;rRo=.9;rMe=0.;rE=vec3(0.);float s=0.,t=0.,hw=3.,op=0.,y0=0.,ls=99.,in_=0.;
for(int i=0;i<${n};i++){vec2 q=vP.xz-uR[i].xy;float a=dot(q,uR[i].zw),b=dot(q,vec2(uR[i].w,-uR[i].z));if(a>-3.&&a<uS[i].x+3.&&abs(b)<uS[i].y+.9){s=a;t=b;hw=uS[i].y;op=uS[i].x;y0=mix(uS[i].z,uS[i].w,clamp(a/op,0.,1.));ls=uT[i];in_=1.;}}
float far=smoothstep(14.,55.,distance(vP,cameraPosition));
if(k==5||k==9){vec2 p=vP.xz;float g=dot(texture2D(uA,p/2.2).rgb,vec3(.333))/.30,c=dot(texture2D(uC,p/3.1).rgb,vec3(.333))/.45,w=rn(p*.33)*.6+rn(p*1.1)*.4,lane=abs(abs(t)-(hw>2.3?hw*.5:0.));
 float tr=exp(-pow((abs(lane)-.72)/.24,2.))*(.6+.4*rn(vec2(s*.35,t*2.))),oil=exp(-pow(lane/.3,2.))*smoothstep(.45,.8,rn(vec2(s*.7,t*1.7))),ed=smoothstep(hw-1.,hw-.25,abs(t))*(.45+.55*rn(vec2(s*.8,t*2.+9.)));
 float jx=abs(fract(s/5.2+.02)-.5)*5.2,jo=(1.-smoothstep(.012,.03+fwidth(s),2.6-jx))*.7;float cr=abs(rn(p*.55+rn(p*2.3)*.5)-.5),ck=(1.-smoothstep(.004,.016,cr))*smoothstep(.55,.7,rn(p*.13+4.))*(1.-far);
 float a=mix(c,g,.55)*(.80+.34*w);if(k==5){diffuseColor.rgb*=a*(1.-.20*tr-.34*oil-.26*ed)*(1.-.5*jo-.4*ck);diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.86,.9,.76),ed*.5);}
 else{float wr=smoothstep(.30,.62,rn(p*5.)*.45+rn(p*17.)*.25+w*.5-.10*tr);diffuseColor.rgb=mix(vec3(.22,.21,.19)*a,diffuseColor.rgb*(.75+.25*g),.35+.6*wr);}
 rRo=mix(.82-.14*tr,.30,uWt*.8);diffuseColor.rgb*=1.-.38*uWt;}
else if(k==6){vec2 h=normalize(wn.xz+1e-5);vec2 p=abs(wn.y)>.6?vP.xz:vec2(dot(vP.xz,vec2(-h.y,h.x)),vP.y);float c=dot(texture2D(uC,p/2.4).rgb,vec3(.333))/.45,w=rn(p*.6+3.)*.5+rn(p*2.1)*.5;float v=rn(vec2(p.x*5.,p.y*.5)),j=(abs(wn.y)<.6&&in_>.5)?1.-smoothstep(.01,.026,abs(fract(s/5.2+.25)-.5)*5.2):0.;
 float foot=in_*(1.-smoothstep(.0,.5,vP.y-y0));diffuseColor.rgb*=c*(.84+.26*w)*(1.-.20*smoothstep(.5,.85,v)*step(abs(wn.y),.6))*(1.-.45*j)*(1.-.22*foot);diffuseColor.rgb*=1.-.3*uWt*step(.6,abs(wn.y));}
else if(k==7){rRo=.42;rMe=.15;}
else if(k==8){rE=vec3(1.,.80,.50)*(.35+3.4*uN);}
// light of the lamps in the left wall, and out of the mouth
if(in_>.5&&uN>.01&&k!=8){float x=s-ls,on=smoothstep(-1.2,.6,x)*(1.-smoothstep(op-.2,op+1.,s)),ly=y0+.78,G=0.;
 float cd=fract(x/1.6+.5)-.5;cd*=1.6;
 if(abs(wn.y)>.6&&vP.y<y0+.4){float dl=max(hw-t,0.);G=.62*exp(-dl*.55)*(1.+.5*cos(x*3.927)*exp(-dl*1.3));}
 else if(t>hw-.5){float r=length(vec2(cd,(vP.y-ly)*1.1));G=.75*exp(-r*3.2)+.10;G*=1.-smoothstep(.2,1.1,vP.y-ly);}
 else if(t<-hw+.5)G=.13*exp(-abs(vP.y-ly)*.9);
 float mo=.8*exp(-max(op-s,0.)*.38)*(vP.y<y0+2.6?1.:0.);rE+=diffuseColor.rgb*vec3(1.,.80,.52)*(G*on+mo)*uN*1.25;}
}`).replace('#include <roughnessmap_fragment>','float roughnessFactor=rRo;').replace('#include <metalnessmap_fragment>','float metalnessFactor=rMe;').replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=rE;')};return m}
// road signs, drawn here after the Danish standard shapes
const RED='#c8141e',BLU='#0b4ea2',WH='#f6f5f0',INK='#121314';
function disc(x,bg,rim,f,bar){x.beginPath();x.arc(0,0,124,0,7);x.fillStyle=WH;x.fill();x.beginPath();x.arc(0,0,119,0,7);x.fillStyle=rim;x.fill();x.beginPath();x.arc(0,0,rim==bg?119:92,0,7);x.fillStyle=bg;x.fill();x.save();x.clip();f?.(x);if(bar){x.rotate(Math.PI/4);x.fillStyle=RED;x.fillRect(-124,-10,248,20)}x.restore()}
const wheel=(x,a,b,r,l=7)=>{x.lineWidth=l;x.beginPath();x.arc(a,b,r,0,7);x.stroke()},line=(x,l,...p)=>{x.lineWidth=l;x.beginPath();p.forEach((q,i)=>i?x.lineTo(...q):x.moveTo(...q));x.stroke()};
const SYM={
 ped:x=>disc(x,WH,RED,x=>{x.fillStyle=x.strokeStyle=INK;x.lineCap=x.lineJoin='round';x.beginPath();x.arc(4,-62,13,0,7);x.fill();line(x,26,[2,-34],[0,8]);line(x,13,[2,-36],[-24,-12],[-28,10]);line(x,13,[4,-36],[24,-10],[38,2]);line(x,15,[2,8],[18,34],[26,70]);line(x,15,[-2,8],[-10,38],[-34,66])},1),
 trailer:x=>disc(x,WH,RED,x=>{x.fillStyle=x.strokeStyle=INK;x.beginPath();x.roundRect(-48,-34,104,52,6);x.fill();x.fillRect(-78,10,40,8);x.beginPath();x.arc(8,22,19,0,7);x.fill();x.fillStyle=WH;x.beginPath();x.arc(8,22,8,0,7);x.fill();x.fillRect(-36,-24,34,20);x.fillRect(8,-24,34,20);x.fillStyle=INK;x.fillRect(-80,16,8,20)},1),
 h22:x=>disc(x,WH,RED,x=>{x.fillStyle=INK;x.font='700 62px Arial';x.textAlign='center';x.textBaseline='middle';x.fillText('2,2 m',0,4);for(const s of[1,-1]){x.beginPath();x.moveTo(-20,s*80);x.lineTo(20,s*80);x.lineTo(0,s*50);x.fill()}}),
 ind:x=>disc(x,RED,RED,x=>{x.fillStyle=WH;x.fillRect(-84,-20,168,40)}),
 stop:x=>disc(x,BLU,RED,null,1),
 bike:x=>disc(x,WH,RED,x=>{x.strokeStyle=INK;x.lineCap=x.lineJoin='round';wheel(x,-42,18,27);wheel(x,42,18,27);line(x,7,[-42,18],[-20,-22],[28,-22],[2,18],[-42,18]);line(x,7,[2,18],[-24,-34],[-36,-34]);line(x,7,[42,18],[24,-38],[40,-42])}),
 keep:x=>disc(x,BLU,BLU,x=>{x.fillStyle=WH;x.beginPath();for(const[a,b]of[[-78,-13],[18,-13],[18,-46],[80,0],[18,46],[18,13],[-78,13]])x.lineTo(a,b);x.fill()})};
SYM.nej=SYM.ind;
export class Garage{
  // ctx: what the page shares: S scene, R renderer, cam, W world, V vehicles, riders, crowds, say, lights
  constructor(ctx){Object.assign(this,ctx);this.g=null;this.deep=false;this.lay=0;this.t=0;this.px={};const W=this.W,me=this;
    for(const k in this.V)if(k!='heli')this.wrap(this.V[k])
    this.V.heli.w=W;const h=W.hard;W.hard=function(x,z){return me.g&&me.code(0,x,z)!=5?1:h.call(W,x,z)}}
  // ---------- which floor ----------
  code(l,x,z){const d=this.d,i=Math.floor((x-d.ext[0])/d.cell),j=Math.floor((-z-d.ext[1])/d.cell);return i<0||j<0||i>=d.w||j>=d.h?(l?0:5):this.cd[l][j*d.w+i]}
  // 0 wall, 1 floor, 2 steps, 3 way down, 4 way up, 5 the street as it is, 6 steps down
  solid(l,x,z,foot,n=0){const c=this.code(l,x,z);return c==1?false:c==0||n>3?true:c==2?!foot:c==3?this.solid(l+1,x,z,foot,n+1):c==6?!foot||this.solid(1,x,z,foot,n+1):c==4?this.solid(l-1,x,z,foot,n+1):this.W.solid(x,z,this.qy)}
  gy(l,x,z,n=0){const c=this.code(l,x,z),d=this.d;if(n>3)return this.W.gy(x,z,this.qy);if(c==3||c==6)return this.gy(l+1,x,z,n+1);if(c==4)return this.gy(l-1,x,z,n+1);if(!l)return this.W.gy(x,z,this.qy);
    const w=d.w>>1,h=d.h>>1,u=Math.max(0,Math.min(w-1.01,(x-d.ext[0])*2-.5)),v=Math.max(0,Math.min(h-1.01,(-z-d.ext[1])*2-.5)),i=u|0,j=v|0,a=u-i,b=v-j,H=this.hg[l-1],k=j*w+i;return((H[k]*(1-a)+H[k+1]*a)*(1-b)+(H[k+w]*(1-a)+H[k+w+1]*a)*b)/100}
  // every vehicle gets its own view of the world: the same one, seen from the floor it is on
  wrap(v){const me=this,W=this.W,P=Object.create(W),foot=v.kind=='walk';P.lay=0;v.w=P;
    P.solid=(x,z,y)=>(me.qy=y,me.g?me.solid(P.lay,x,z,foot):W.solid(x,z,y));P.gy=(x,z,y)=>(me.qy=y,me.g?me.gy(P.lay,x,z):W.gy(x,z,y));P.ht=(x,z,y)=>P.lay?P.gy(x,z,y):W.ht(x,z,y);P.c=(x,z,y)=>P.lay?(P.solid(x,z,y)?9:3):W.c(x,z,y);
    const step=v.step,place=v.place;
    v.step=function(dt,i){step.call(this,dt,i);if(me.g)me.move(this)};
    v.place=function(x,z,a){const o=me.prev;P.lay=me.g&&o&&o!==this&&o.w.lay&&Math.hypot(o.x-x,o.z-z)<9?o.w.lay:0;if(!P.lay)return place.call(this,x,z,a);
      let q=null;for(let r=0;r<40&&!q;r+=.5)for(let k=0;k<12;k++){const X=x+C(k*.5236)*r,Z=z+N(k*.5236)*r;for(const A of this.hitAt?[a,a+1.57,a+.5,a-.5]:[a])if(me.room(X,Z,P.lay)&&!(this.hitAt?this.hitAt(X,Z,A):this.bad(X,Z,.55))){q=[X,Z,A];break}if(q)break}
      if(!q)q=[x,z,a];[this.x,this.z,this.a]=q;this.v=this.st=0;this.pitch=0;this.y=P.gy(this.x,this.z)};}
  room(x,z,l){return this.code(l,x,z)==1}
  move(b){const P=b.w,c=this.code(P.lay,b.x,b.z),o=P.lay;if(c==3||c==6)P.lay++;else if(c==4)P.lay--;if(P.lay!=o){if(b.kind=='car')b.life=P.lay?null:this.life();if(b===this.ctxbike()&&P.lay&&!o)this.say('Odense P\nNiveau -1. Frihøjde 2,20 meter.',3200);else if(b===this.ctxbike()&&P.lay==2)this.say('Niveau -2')}
    if(b!==this.ctxbike()||b.kind!='walk')return;
    // stair houses and lifts: walk up to the door, or to the post in the street
    let near=0;for(const q of this.d.lifts){const X=P.lay?q.x:q.px,Z=P.lay?q.z:q.pz;if(P.lay?q.lev!=P.lay:q.lev!=1&&this.d.lifts.some(r=>r.k==q.k&&r.lev==1))continue;const D=Math.hypot(b.x-X,b.z-Z);if(D<1.7)near=1;if(D>(P.lay?.8:.95)||!this.arm)continue;this.arm=false;this.flash();
      if(P.lay){P.lay=0;let s=null;for(let r=1.9;r<6&&!s;r+=.4)for(let k=0;k<12;k++){const x=q.px+C(k*.5236)*r,z=q.pz+N(k*.5236)*r;if(!b.bad(x,z,.5)){s=[x,z,Math.atan2(-(z-q.pz),x-q.px)];break}}[b.x,b.z,b.a]=s||[q.px,q.pz,0];this.say('P-'+q.k+'  '+q.n)}
      else{P.lay=q.lev;b.x=q.x+C(q.a)*1.3;b.z=q.z-N(q.a)*1.3;b.a=q.a;this.say('Odense P\nNiveau -'+q.lev+', ved P-'+q.k,3200)}
      b.v=0;b.y=P.gy(b.x,b.z);this.jump?.();return}
    if(!near)this.arm=true}
  flash(){const e=this.fl??=(()=>{const e=document.createElement('div');e.style.cssText='position:fixed;inset:0;background:#0b0c0d;pointer-events:none;opacity:0;z-index:5';document.body.append(e);return e})();e.style.transition='none';e.style.opacity=1;requestAnimationFrame(()=>requestAnimationFrame(()=>{e.style.transition='opacity .7s';e.style.opacity=0}))}
  // ---------- file in and out ----------
  async load(){if(this.busy)return;this.busy=1;try{const b=await gz('garage/garage.glz');this.build(b);await this.warm();this.grp.visible=true;this.g=this.grp;this.W.moved=1}catch(e){console.error('garage',e);this.wait=600}this.busy=0}
  build(b){const n=new DataView(b).getUint32(0,true),d=this.d=JSON.parse(new TextDecoder().decode(new Uint8Array(b,4,n))),o=4+n,S=this.S,g=this.grp=new THREE.Group(),NN=d.w*d.h;
    const sum=(T,off,w,h)=>{const q=new T(b.slice(o+off,o+off+w*h*T.BYTES_PER_ELEMENT));for(let j=0;j<h;j++)for(let i=1,k=j*w+1;i<w;i++,k++)q[k]+=q[k-1];return q};
    this.cd=d.code.map(f=>new Uint8Array(b,o+f,NN));this.hg=d.hgt.map(f=>sum(Int16Array,f,d.w>>1,d.h>>1));
    {const w=d.lw,h=d.lh,a=new Uint8Array(w*h*8);d.lm.forEach((L,l)=>L.forEach((f,c)=>{const q=sum(Uint8Array,f,w,h);for(let i=0,k=l*w*h*4+c;i<w*h;i++,k+=4)a[k]=q[i]}));const t=this.lm=new THREE.DataTexture(a,w,h*2);t.minFilter=t.magFilter=THREE.LinearFilter;t.needsUpdate=true}
    const u=this.u={lm:{value:this.lm},uE:{value:new THREE.Vector4(d.ext[0],d.ext[1],1/(d.ext[2]-d.ext[0]),1/(d.ext[3]-d.ext[1]))},uHs:{value:new THREE.Vector2(...d.hs)},uSky:{value:new THREE.Color(1,1,1)},uPt:{value:d.port.map(p=>new THREE.Vector4(p.x,-p.n_,p.a,p.w))},uK:{value:1},uB:{value:new THREE.Vector4(0,-99,0,0)},uBs:{value:new THREE.Vector3(1,1,.3)},uH:{value:new THREE.Vector3},uHd:{value:new THREE.Vector3(1,0,0)},uHk:{value:0}};
    const mat=this.mat=new THREE.ShaderMaterial({uniforms:u,vertexShader:`attribute vec4 col;varying vec3 vW,vC,vE;varying float vK;void main(){vec4 p=modelMatrix*vec4(position,1.);vW=p.xyz;vE=(viewMatrix*p).xyz;vC=pow(col.rgb,vec3(2.2));vK=col.a*255.;gl_Position=projectionMatrix*viewMatrix*p;}`,
      fragmentShader:`varying vec3 vW,vC,vE;varying float vK;${LIT}
 float h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.55);}float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
 void main(){vec3 n=normalize((vec4(cross(dFdx(vE),dFdy(vE)),0.)*viewMatrix).xyz);vec3 V=normalize(cameraPosition-vW);if(dot(n,V)<0.)n=-n;int k=int(vK+.5);float f1=h1(-vW.z),lv=step(vW.y,f1-.42),fl=f1-lv*3.1,hh=vW.y-fl;vec3 alb=vC,c;float st=.6;
 if(k==2){gl_FragColor=vec4(alb*2.6*uK,1.);}
 else{vec2 p=vW.xz;vec4 a=LM(p+n.xz*.45,lv);float L=a.r*2.;vec3 lc=vec3(1.,.985,.95)*L;
  if(k==1||k==4||k==5){if(k==5){vec2 dd=-p.y>230.?vec2(.31,-.95):-p.y>115.?vec2(0.,1.):vec2(-.45,-.893);vec2 r=vec2(dot(p,dd),dot(p,vec2(-dd.y,dd.x)));st=ns(vec2(r.x*.16,r.y*1.5))*.55+ns(vec2(r.x*.5,r.y*6.)+7.)*.3+ns(p*.35)*.35;alb*=.62+.70*st;alb=mix(alb,alb*1.25,smoothstep(.62,.8,ns(p*.9+3.)));}float s=.9+.14*ns(p*.7)+.07*ns(p*5.);alb*=s;lc*=a.g;
   vec2 q=p-uB.xz;float cs=cos(uB.w),sn=sin(uB.w);vec2 r=vec2(q.x*cs-q.y*sn,q.x*sn+q.y*cs);vec2 e=max(abs(r)-uBs.xy*.5,0.);if(abs(vW.y-uB.y)<.8)lc*=1.-.62*exp(-dot(e,e)/(uBs.z*uBs.z));}
  else if(k==3){if(abs(n.y)<.3){vec2 dd=-p.y>230.?vec2(.31,-.95):-p.y>115.?vec2(0.,1.):vec2(.45,.893);if(abs(dot(n.xz,dd))>.7)dd=vec2(-dd.y,dd.x);vec2 q=vec2((fract(dot(p,dd)/2.6)-.5)*2.6,hh-2.62);alb*=1.-.8*(1.-smoothstep(.05,.062,length(q)));}alb*=.88+.22*ns(p*1.7)+.05*ns(p*9.);lc*=mix(vec3(1.,.97,.9),vec3(1.5,1.12,.34),a.a*.8)*(n.y<-.5?(hh>2.6?.62:1.05):.72+.55*abs(n.x));lc+=a.b*.35;}
  else{float y=clamp(hh/2.8,0.,1.);lc*=mix(.66,1.05,smoothstep(0.,.75,y))*(1.-.25*smoothstep(.86,1.,y));lc=mix(lc,lc*vec3(1.05,.95,.62),a.a*.35);lc*=.93+.07*abs(n.x);}
  // daylight that comes in at the ramps
  vec3 sk=vec3(0.);for(int i=0;i<6;i++){vec2 q=p-uPt[i].xy;float cs=cos(uPt[i].z),sn=-sin(uPt[i].z),f=-(q.x*cs+q.y*sn),s=abs(-q.x*sn+q.y*cs);sk+=uSky*exp(-max(f,0.)*.22)*step(-30.,f)*(1.-smoothstep(uPt[i].w*.5,uPt[i].w*.5+1.+max(f,0.)*.3,s))*step(f,40.);}
  sk*=step(lv,.5)*(k==3?.35:k==1||k==4?1.:.7);
  // own headlights
  if(uHk>0.){vec3 d=vW-uH;float l=length(d);d/=l;float s=smoothstep(.80,.97,dot(d,uHd));lc+=vec3(1.,.95,.86)*uHk*s/(1.+l*l*.03)*(.25+.75*max(dot(n,-d),0.));}
  c=alb*(lc*.52+sk*.55);
  if(k==1||k==5){float gl=k==5?.25+.95*st*st:1.3;vec3 r=reflect(-V,n);float t=(fl+2.36-vW.y)/max(r.y,.03);float fr=.05+.75*pow(1.-max(V.y,0.),4.);if(t<60.){vec2 b=p+r.xz*t,d=normalize(r.xz+1e-4)*(.12+t*.11),e=vec2(-d.y,d.x)*.35;vec4 z=LM(b,lv)*.3+LM(b+d,lv)*.2+LM(b-d,lv)*.2+LM(b+e,lv)*.15+LM(b-e,lv)*.15;c+=gl*fr*(z.b*1.5+z.r*.24)*mix(vec3(1.),vec3(1.3,1.0,.3),LM(b,lv).a*.55)*a.g*(.8+.4*ns(p*2.3));}else c+=gl*fr*.12*a.g;}
  gl_FragColor=vec4(c*uK,1.);}
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`});
    const om=this.om=rampMat(d);g.position.set(d.org[0],0,-d.org[1]);g.scale.setScalar(.01);this.geo=[];
    for(const q of d.grp){const P=new Int16Array(b.slice(o+q.p,o+q.p+q.v*6)),pa=new Int16Array(q.v*3),c=new Uint8Array(b,o+q.c,q.v*4),ca=new Uint8Array(q.v*4),I=new Int32Array(b.slice(o+q.i,o+q.i+q.t*12)),T=q.k=='O';for(let k=0;k<3;k++){let s=0;for(let i=0;i<q.v;i++){s+=P[k*q.v+i];pa[i*3+k]=s}}for(let k=0;k<4;k++)for(let i=0;i<q.v;i++)ca[i*4+k]=c[k*q.v+i]/(k==3?1:1);for(let i=1;i<I.length;i++)I[i]+=I[i-1];
      let G=new THREE.BufferGeometry();G.setAttribute('position',new THREE.BufferAttribute(pa,3));G.setIndex(new THREE.BufferAttribute(new Uint32Array(I),1));
      if(T){const cc=new Float32Array(q.v*3);for(let i=0;i<q.v;i++)for(let k=0;k<3;k++)cc[i*3+k]=(ca[i*4+k]/255)**2.2;G.setAttribute('color',new THREE.BufferAttribute(cc,3));const kd=new Float32Array(q.v);for(let i=0;i<q.v;i++)kd[i]=ca[i*4+3];G.setAttribute('kd',new THREE.BufferAttribute(kd,1));G=G.toNonIndexed();{const p=G.attributes.position,f=new Float32Array(p.count*3);for(let i=0;i<f.length;i++)f[i]=p.array[i];G.setAttribute('position',new THREE.BufferAttribute(f,3))}G.computeVertexNormals()}else G.setAttribute('col',new THREE.BufferAttribute(ca,4,true));
      const m=new THREE.Mesh(G,T?om:mat);m.receiveShadow=T;m.castShadow=T;m.layers.enable(1);g.add(m);this.geo.push(G)}
    this.signs(d,g);this.fit(d,g);S.add(g);g.updateMatrixWorld(true);
    // roof over the ramps and the car park: keeps the sun off whoever is below; itself not drawn
    {const p=[],I=[];for(const c of d.cast){const y0=c.at(-1),y1=c.at(-2),Q=c.slice(0,-2),pt=d.port[d.cast.indexOf(c)],k=p.length/3,sh=THREE.ShapeUtils.triangulateShape(Q.map(q=>new THREE.Vector2(...q)),[]);for(const q of Q){const f=Math.hypot(q[0]-pt.x,q[1]-pt.n_)/26;p.push(q[0],y0+(y1-y0)*Math.min(1,f),-q[1])}for(const t of sh)I.push(...t.map(i=>i+k))}
      for(const Q0 of d.poly[0]){const Q=[];for(let i=0;i<Q0.length-2;i+=2)Q.push(new THREE.Vector2(Math.min(Q0[i],1132),Q0[i+1]));const k=p.length/3,sh=THREE.ShapeUtils.triangulateShape(Q,[]);for(const q of Q){const e=d.port.some(t=>Math.hypot(t.x-q.x,t.n_-q.y)<60&&t.n!='SYD UD'&&t.n!='SYD IND'&&q.x<1000);p.push(q.x,11.08,-q.y)}for(const t of sh)I.push(...t.map(i=>i+k))}
      const G=new THREE.BufferGeometry();G.setAttribute('position',new THREE.Float32BufferAttribute(p,3));G.setIndex(I);const m=this.roof=new THREE.Mesh(G,new THREE.MeshBasicMaterial({colorWrite:false,depthWrite:false,side:2}));m.castShadow=true;S.add(m);this.geo.push(G)}
    // bright plates in the openings, for when the city itself is not drawn
    {const p=[];for(const q of d.port){const s=[N(q.a)*q.w/2,C(q.a)*q.w/2],P=(i,y)=>p.push(q.x+s[0]*i,y,-q.n_+s[1]*i);P(-1,q.y);P(1,q.y);P(1,q.y+q.h);P(-1,q.y);P(1,q.y+q.h);P(-1,q.y+q.h)}for(const s of d.stair){const[x,n,x2,n2]=s.slice(2),l=Math.hypot(x2-x,n2-n),c=(x2-x)/l,e=(n2-n)/l,y=this.W.ht(x,-n)+.9,P=(i,j)=>p.push(x+c*i-e*j,y,-(n+e*i+c*j));P(0,-.9);P(5,-.9);P(5,.9);P(0,-.9);P(5,.9);P(0,.9)}
      const G=new THREE.BufferGeometry();G.setAttribute('position',new THREE.Float32BufferAttribute(p,3));const m=this.plate=new THREE.Mesh(G,new THREE.MeshBasicMaterial({side:2}));m.layers.set(1);S.add(m);this.geo.push(G)}
    // parked cars: the city's own models
    const W=this.W,vm=Vh.init(),pc=(p,q)=>q.setHex(p[5]%16==15||p[5]%8==7?0xe6e8e8:Vh.PAINT[(p[5]*7+(p[5]>>4)*5)%12]);this.cars=Vh.CARS.map((n,i)=>[n,d.cars.filter(p=>Vh.MIXN[p[5]%16]==i)]).filter(q=>q[1].length).map(([n,L])=>{const g=[0,1,2].map(l=>Vh.geo(n,l));return W.inst(L,[[g[2],vm,pc]],110,{cast:false,keep:12,mid:[[16,[[g[0],vm,pc]]],[50,[[g[1],vm,pc]]]]})});
    for(const f of this.cars){f.off=true;for(const l of f.L)for(const m of l.ms)m.layers.enable(1)}
    this.prune();this.done=new Map();g.visible=false;this.arm=false;this.mapc=null}
  // programs and pictures are made ready in small steps before anything is shown: otherwise the first look down the ramp stops everything for a second
  async warm(){const S=this.S,R=this.R,nx=()=>new Promise(r=>setTimeout(r,30));this.room0();const P=this.post?.(),z=async o=>{const t=R.getRenderTarget(),m=R.toneMapping;if(P?.on){R.setRenderTarget(P.rt);R.toneMapping=THREE.NoToneMapping}const c=R.compileAsync(o,this.cam,S);R.setRenderTarget(t);R.toneMapping=m;await c};
    const grp=new THREE.Group,ob=[this.grp,this.roof,this.plate];for(const f of this.cars)for(const l of f.L)ob.push(...l.ms);
    try{for(const o of ob)await z(o);const e=S.environment;if(this.env.image?.height!==e?.image?.height){S.environment=this.env;try{for(const o of ob)await z(o)}finally{S.environment=e}}for(const t of[this.lm,this.sm.map,this.bm.map]){await nx();R.initTexture(t)}await nx()}catch(e){console.error('garage warm',e)}}
  drop(){const S=this.S,W=this.W;this.leave();this.heal();for(const f of this.cars){W.fields.splice(W.fields.indexOf(f),1);for(const l of f.L)for(const m of l.ms){S.remove(m);m.dispose()}}for(const o of[this.grp,this.roof,this.plate]){S.remove(o);o.material?.dispose()}for(const g of this.geo)g.dispose();this.mat.dispose();this.om.dispose();this.lm.dispose();this.sm.dispose();this.sm.map.dispose();this.bm.dispose();this.bm.map.dispose();this.im.dispose();this.g=this.grp=this.d=this.cd=this.hg=this.cars=this.mapc=this.geo=null;W.moved=1}
  // ---------- signs: own lettering, black and yellow ----------
  signs(d,g){const key=new Map(),L=[...d.signs];
    const post=new Map();for(const q of d.lifts)post.set(q.k,q);this.posts=[];for(const[k,q]of post){const t=q.lift?'yb':'bw';for(const s of[1,-1])L.push(['P-'+k,t,q.px+.13*s,q.py+2.0,q.pz,s,0,.62,.3,''],[q.n,'street2',q.px+.13*s,q.py+1.62,q.pz,s,0,.62,.14,''])}
    for(const s of d.stair){const[x,n,x2,n2]=s.slice(2),l=Math.hypot(x2-x,n2-n),c=(x2-x)/l,e=(n2-n)/l,y=this.W.ht(x,-n)+1.2;for(const j of[1.25])L.push([s[0],'bw',x+c*5.6-e*j*0,y,-(n+e*5.6),-c,e,1.6,.42,''],[s[0]+' '+s[1],'wall2',x+c*1-e*1.09,y-.62,-(n+e*1+c*1.09),-e,-c,1.7,.26,''])}
    for(const s of L)key.set(s[0]+'|'+s[1],0);let i=0;for(const k of key.keys())key.set(k,i++);const CW=384,CH=96,nc=5,nr=Math.ceil(key.size/nc),cv=document.createElement('canvas');cv.width=CW*nc;cv.height=CH*nr;const x=cv.getContext('2d');x.textAlign='center';x.textBaseline='middle';
    const st={hang:['#d9d9d3','#151617'],wall:[null,'#f1f0ea'],wall2:['#f0b90a','#151617'],wallbig:[null,'#f4f3ee'],yb:['#f2bb0c','#151617'],bw:['#151617','#f4f3ee'],street:['#151617','#f2bb0c'],street2:['#e8e7e1','#151617'],exit:['#0b7a46','#eafff2']};
    const as={};for(const s of L)as[s[0]+'|'+s[1]]=s[7]/s[8];
    for(const[k,i]of key){const[t,y]=k.split('|'),X=i%nc*CW,Y=(i/nc|0)*CH,[bg,fg]=st[y];if(bg){x.fillStyle=bg;x.fillRect(X,Y,CW,CH)}x.fillStyle=fg;x.save();x.beginPath();x.rect(X,Y,CW,CH);x.clip();x.translate(X+CW/2,Y+CH/2+3);if(y=='exit'){x.beginPath();x.moveTo(-90,0);x.lineTo(-40,-30);x.lineTo(-40,-11);x.lineTo(20,-11);x.lineTo(20,11);x.lineTo(-40,11);x.lineTo(-40,30);x.fill();x.fillRect(50,-34,46,68);x.fillStyle='#0b7a46';x.fillRect(58,-26,30,60)}
      else{x.font='700 76px "Arial Narrow","Roboto Condensed","Segoe UI",Arial';const sx=CW/CH/as[k],w=x.measureText(t).width*sx*.86;x.scale(sx*.86*Math.min(1,(CW-30)/w),Math.min(1,Math.max(.6,(CW-30)/w*1.3)));x.fillText(t,0,0)}x.restore()}
    const pos=[],uv=[],I=[];for(const s of L){const i=key.get(s[0]+'|'+s[1]),u0=(i%nc)/nc,u1=u0+1/nc,v1=1-(i/nc|0)/nr,v0=v1-1/nr,[,,X,Y,Z,nx,nz,w,h]=s,a=nz*w/2,b=-nx*w/2,k=pos.length/3;pos.push(X-a,Y-h/2,Z-b,X+a,Y-h/2,Z+b,X+a,Y+h/2,Z+b,X-a,Y+h/2,Z-b);uv.push(u0,v0,u1,v0,u1,v1,u0,v1);I.push(k,k+1,k+2,k,k+2,k+3)}
    const tx=new THREE.CanvasTexture(cv);tx.colorSpace=THREE.SRGBColorSpace;tx.anisotropy=8;const G=new THREE.BufferGeometry();G.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));G.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));G.setIndex(I);this.sm=new THREE.MeshBasicMaterial({map:tx,alphaTest:.45,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-4});
    const m=new THREE.Mesh(G,this.sm);m.layers.enable(1);m.position.set(-d.org[0]*100,0,d.org[1]*100);m.scale.setScalar(100);g.add(m);this.geo.push(G);
    // posts in the street
    const P=[...post.values()],B=new THREE.BoxGeometry(.24,2.3,.66).translate(0,1.15,0),im=new THREE.InstancedMesh(B,new THREE.MeshStandardMaterial({color:0x1b1c1d,roughness:.6}),P.length),o=new THREE.Object3D;P.forEach((q,i)=>{o.position.set((q.px-d.org[0])*100,q.py*100,(q.pz+d.org[1])*100);o.scale.setScalar(100);o.updateMatrix();im.setMatrixAt(i,o.matrix)});im.castShadow=true;im.frustumCulled=false;g.add(im);this.geo.push(B)}
  // ---------- the ramps: boards on the gantries and over the mouths, blades of the railings ----------
  fit(d,g){const S=2048,T=4096,cv=document.createElement('canvas');cv.width=S;cv.height=T;const x=cv.getContext('2d'),at={};let X=0,Y=0,H=0;
    const room=(k,w0,h0,f,z=1)=>{const w=Math.ceil(w0*z),h=Math.ceil(h0*z);if(X+w>S){X=0;Y+=H+6;H=0}at[k]=[X,Y,w,h];x.save();x.beginPath();x.rect(X,Y,w,h);x.clip();x.translate(X,Y);x.scale(z,z);f(x,w0,h0);x.restore();X+=w+6;H=Math.max(H,h);if(Y+H>T)console.error('garage: sign sheet full')};
    const F=(w,z)=>w+' '+z+'px "Segoe UI",Arial,sans-serif';
    for(const k of new Set(d.bd.map(b=>b[0])))if(SYM[k])room(k,256,256,x=>{x.translate(128,128);SYM[k](x)});
      else if(k=='zone')room(k,256,367,(x,w,h)=>{x.fillStyle='#55595c';x.fillRect(0,0,w,h);x.fillStyle=WH;x.fillRect(5,5,w-10,h-10);x.save();x.translate(128,132);x.scale(.84,.84);SYM.stop(x);x.restore();x.fillStyle=INK;x.textAlign='center';x.font=F(700,74);x.fillText('ZONE',128,332)});
      else if(k=='auto')room(k,1000,295,(x,w,h)=>{x.fillStyle='#141516';x.fillRect(0,0,w,h);x.fillStyle=x.strokeStyle=WH;x.font=F(400,66);x.textBaseline='alphabetic';['Automatisk','nummerpladeaflæsning','og videoovervågning'].forEach((t,i)=>x.fillText(t,14,80+i*88,960));
        x.translate(560,24);x.beginPath();x.roundRect(150,12,104,62,8);x.fill();x.fillRect(178,0,42,16);x.fillStyle='#141516';x.beginPath();x.arc(202,44,23,0,7);x.fill();x.fillStyle=WH;x.beginPath();x.arc(202,44,14,0,7);x.fill();x.fillRect(0,26,20,48);x.fillRect(20,32,96,11);x.beginPath();x.roundRect(38,52,66,22,6);x.fill()});
      else if(k=='blk')room(k,32,32,x=>{x.fillStyle='#141516';x.fillRect(0,0,32,32)});
      else if(k=='bet')room(k,1100,156,(x,w,h)=>{x.fillStyle='#141516';x.fillRect(0,0,w,h);x.fillStyle=WH;x.font=F(700,104);x.textAlign='center';x.textBaseline='middle';x.fillText('BETALINGSPARKERING',w/2,h/2+4,w-30)});
    this.more?.(d,room,F);
    const pos=[],uv=[],I=[];for(const[k,X,Y,Z,nx,nz,w,h]of d.bd){const r=at[k];if(!r)continue;const a=nz*w/2,b=-nx*w/2,q=pos.length/3;pos.push(X-a,Y-h/2,Z-b,X+a,Y-h/2,Z+b,X+a,Y+h/2,Z+b,X-a,Y+h/2,Z-b);const u0=r[0]/S,u1=(r[0]+r[2])/S,v1=1-r[1]/T,v0=1-(r[1]+r[3])/T;uv.push(u0,v0,u1,v0,u1,v1,u0,v1);I.push(q,q+1,q+2,q,q+2,q+3)}
    const tx=new THREE.CanvasTexture(cv);tx.colorSpace=THREE.SRGBColorSpace;tx.anisotropy=8;const G=new THREE.BufferGeometry();G.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));G.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));G.setIndex(I);this.bm=new THREE.MeshBasicMaterial({map:tx,alphaTest:.5,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-4});
    const m=new THREE.Mesh(G,this.bm);m.layers.enable(1);m.position.set(-d.org[0]*100,0,d.org[1]*100);m.scale.setScalar(100);g.add(m);this.geo.push(G);
    // blades on edge: almost closed seen along the ramp, open seen straight on
    const L=[];for(const[a,n,y,a2,n2,y2]of d.rail){const l=Math.hypot(a2-a,n2-n),c=Math.max(1,Math.round(l/.105));for(let i=0;i<c;i++){const t=(i+.5)/c;L.push([a+(a2-a)*t,y+(y2-y)*t,-(n+(n2-n)*t),Math.atan2(n2-n,a2-a)])}}
    const B=new THREE.BoxGeometry(.012,.9,.06).translate(0,.45,0),im=this.im=new THREE.InstancedMesh(B,new THREE.MeshStandardMaterial({color:0x1b1c1f,roughness:.45,metalness:.15}),L.length),o=new THREE.Object3D;L.forEach((q,i)=>{o.position.set((q[0]-d.org[0])*100,q[1]*100,(q[2]+d.org[1])*100);o.rotation.y=q[3];o.scale.setScalar(100);o.updateMatrix();im.setMatrixAt(i,o.matrix)});im.castShadow=im.receiveShadow=true;im.frustumCulled=false;im.layers.enable(1);g.add(im);this.geo.push(B)}
  // inside: black wall panels, green signs for walkers, red for cars, exit signs, notices, bay numbers
  more(d,room,F){const arrow=(x,X,Y,r,a)=>{x.save();x.translate(X,Y);x.rotate({R:0,U:-Math.PI/2,L:Math.PI}[a]);x.lineWidth=r*.34;x.lineCap='butt';x.lineJoin='miter';x.beginPath();x.moveTo(-r,0);x.lineTo(r*.8,0);x.stroke();x.beginPath();x.moveTo(r*.1,-r*.82);x.lineTo(r*.92,0);x.lineTo(r*.1,r*.82);x.stroke();x.restore()};
    const man=(x,X,Y,s)=>{x.save();x.translate(X,Y);x.scale(s,s);x.lineCap=x.lineJoin='round';x.beginPath();x.arc(3,-40,8,0,7);x.fill();line(x,14,[1,-22],[0,4]);line(x,8,[1,-24],[-14,-10],[-16,4]);line(x,8,[2,-24],[14,-8],[22,0]);line(x,9,[1,4],[10,20],[14,42]);line(x,9,[-1,4],[-6,22],[-20,40]);x.restore()};
    for(const k of new Set(d.bd.map(b=>b[0]))){const q=k.split('|');
      if(q[0]=='h')room(k,620,131,(x,w,h)=>{x.fillStyle=q[1]=='g'?'#2f9e2f':'#c1272d';x.fillRect(0,0,w,h);x.fillStyle=x.strokeStyle='#fff';const a=q.at(-1),L=a=='L'||a=='U',o=L?142:0;x.fillRect(L?136:w-140,0,4,h);arrow(x,L?68:w-68,h/2,40,a);x.textBaseline='alphabetic';x.font=F(700,q[3]?58:64);x.fillText(q[2],o+18,q[3]?60:h/2+22,q[1]=='g'?350:440);if(q[3]){x.font=F(600,40);x.fillText(q[3],o+18,112,q[1]=='g'?375:445)}if(q[1]=='g')man(x,o+432,h/2,1.0)},.8);
      else if(q[0]=='p')room(k,1000,352,(x,w,h)=>{const a=q.at(-1),R=a=='R',ls=q.slice(2,-1);x.fillStyle='#17181a';x.fillRect(0,0,w,h);x.fillStyle=x.strokeStyle='#f4f3ee';x.textBaseline='middle';x.textAlign='center';x.font=F(700,58);x.fillText(q[1],w/2,40,w-320);x.fillRect(40,76,w-80,4);const e=(h-84)/Math.max(4,ls.length);
        ls.forEach((l,i)=>{const[t,p,s]=l.split(';'),y=80+e*(i+.5);x.font=F(600,48);x.textAlign='right';x.fillText(t,(R?560:640),y,(R?430:470));x.textAlign='left';x.fillText(p,(R?580:660),y,178);let X=R?772:852;for(const c of s){x.lineWidth=3;x.strokeRect(X,y-20,40,40);if(c=='t')line(x,4,[X+6,y+13],[X+14,y+13],[X+14,y+4],[X+22,y+4],[X+22,y-5],[X+31,y-5],[X+31,y-13]);else{x.beginPath();x.moveTo(X+13,y-3);x.lineTo(X+27,y-3);x.lineTo(X+20,y-14);x.fill();x.beginPath();x.moveTo(X+13,y+3);x.lineTo(X+27,y+3);x.lineTo(X+20,y+14);x.fill()}X+=48}arrow(x,R?w-52:52,y,20,a)})},.9);
      else if(q[0]=='n')room(k,62,40,(x,w,h)=>{x.fillStyle='#131415';x.fillRect(0,0,w,h);x.fillStyle='#fff';x.font=F(700,28);x.textAlign='center';x.textBaseline='middle';x.fillText(q[1],w/2,h/2+2)});
      else if(k=='exit')room(k,256,128,(x,w,h)=>{x.fillStyle='#08924c';x.fillRect(0,0,w,h);x.fillStyle=x.strokeStyle='#f2fff6';x.fillRect(20,18,54,92);x.fillStyle='#08924c';x.fillRect(28,26,38,84);x.fillStyle='#f2fff6';man(x,112,66,1);arrow(x,196,66,32,'R')});
      else if(k=='note')room(k,186,264,(x,w,h)=>{x.fillStyle='#eeeeea';x.fillRect(0,0,w,h);x.fillStyle='#17181a';x.fillRect(14,14,w-28,34);x.fillStyle='#8d8f90';for(let i=0;i<9;i++)x.fillRect(16,64+i*20,[150,132,146,90,150,120,140,104,60][i],6)})}}
  // the camera bows under the height bar and the sign
  duck(ct){const p=this.cam.position;for(const g of this.d.gate){const a=p.x-g[0],b=-p.z-g[1],s=Math.abs(a*g[2]+b*g[3]);if(s>5||Math.abs(a*g[3]-b*g[2])>g[5]/2+.3)continue;const k=Math.min(1,(5-s)/3.6),y=g[4]+2.0;if(p.y>y&&p.y<y+2.6){p.y+=(y-p.y)*k*k*(3-2*k);this.cam.lookAt(ct)}return}}
  // ---------- opening the street ----------
  // takes out everything inside the boxes of one map square; the old shape is kept and put back later
  cut(t){const old=[];this.done.set(t,{full:t.ground,old});for(const c of this.d.cuts){const r=Math.hypot(...c.h)+(c.b?60:1);if(c.c[0]+r<t.box[0]||c.c[0]-r>t.box[2]||-c.c[1]+r<t.box[1]||-c.c[1]-r>t.box[3])continue;
      for(const k of c.b?['hero','far','base']:['ground'])t[k]?.traverse(m=>{if(!m.isMesh)return;const g=this.clip(m,c);if(g){if(!old.some(o=>o[0]===m))old.push([m,m.geometry]);else m.geometry.dispose();m.geometry=g}});
      if(c.b){const q=this.W.wins.tiles.get(t);if(q)for(let i=0;i<q.n;i++){const b=i*12,l=this.loc(c,q.w[b],q.w[b+2]),s=q.w[b+5]/2;if(Math.abs(l[0])<c.h[0]+s&&Math.abs(l[1])<c.h[1]+s*.7&&q.w[b+1]<c.y[1]&&q.w[b+1]+q.w[b+6]>c.y[0]){old.push([q.w,b+5,q.w[b+5]]);q.w[b+5]=0}}}}this.W.moved=1}
  loc(c,x,z){const a=x-c.c[0],b=-z-c.c[1];return[a*c.u[0]+b*c.u[1],-a*c.u[1]+b*c.u[0]]}
  clip(m,c){m.updateWorldMatrix(true,false);const g=m.geometry,A=g.attributes,P=A.position,I=g.index,n=I?I.count:P.count,e=m.matrixWorld.elements,nv=P.count,L=new Float32Array(nv*3);let any=0;
    for(let i=0;i<nv;i++){const x=P.getX(i),y=P.getY(i),z=P.getZ(i),X=e[0]*x+e[4]*y+e[8]*z+e[12],Y=e[1]*x+e[5]*y+e[9]*z+e[13],Z=e[2]*x+e[6]*y+e[10]*z+e[14],a=X-c.c[0],b=-Z-c.c[1];L[i*3]=a*c.u[0]+b*c.u[1];L[i*3+1]=-a*c.u[1]+b*c.u[0];L[i*3+2]=Y}
    const lim=[[0,c.h[0]],[1,c.h[1]],[2,c.y[1]]],lo=[-c.h[0],-c.h[1],c.y[0]],out=[],add=[]; // add: new corners as [weights of old corners]
    const PL=[[0,1,c.h[0]],[0,-1,c.h[0]],[1,1,c.h[1]],[1,-1,c.h[1]],[2,1,c.y[1]],[2,-1,-c.y[0]]];
    for(let i=0;i<n;i+=3){const a=I?I.getX(i):i,b=I?I.getX(i+1):i+1,d=I?I.getX(i+2):i+2;let miss=false;for(const[k,s,h]of PL)if(L[a*3+k]*s>=h&&L[b*3+k]*s>=h&&L[d*3+k]*s>=h){miss=true;break}if(miss){out.push(a,b,d);continue}any=1;
      let poly=[[1,0,0],[0,1,0],[0,0,1]];const T=[a,b,d],val=(w,k)=>w[0]*L[a*3+k]+w[1]*L[b*3+k]+w[2]*L[d*3+k];
      for(const[k,s,h]of PL){if(poly.length<3)break;const In=[],Out=[];for(let j=0;j<poly.length;j++){const p=poly[j],q=poly[(j+1)%poly.length],f=val(p,k)*s-h,F=val(q,k)*s-h;(f<=0?In:Out).push(p);if(f<=0!=F<=0){const t=f/(f-F),r=p.map((v,o)=>v+(q[o]-v)*t);In.push(r);Out.push(r)}}for(let j=1;j<Out.length-1;j++)for(const w of[Out[0],Out[j],Out[j+1]]){out.push(nv+add.length);add.push([T,w])}poly=In}}
    if(!any)return null;const G=new THREE.BufferGeometry();for(const k in A){const q=A[k],s=q.itemSize,T=(q.isInterleavedBufferAttribute?q.data.array:q.array).constructor,B=new T((nv+add.length)*s),o=new THREE.BufferAttribute(B,s,q.normalized);for(let i=0;i<nv;i++)for(let j=0;j<s;j++)o.setComponent(i,j,q.getComponent(i,j));add.forEach(([t,w],i)=>{for(let j=0;j<s;j++)o.setComponent(nv+i,j,w[0]*q.getComponent(t[0],j)+w[1]*q.getComponent(t[1],j)+w[2]*q.getComponent(t[2],j))});G.setAttribute(k,o)}
    G.setIndex(new THREE.BufferAttribute(new Uint32Array(out),1));G.boundingBox=g.boundingBox;G.boundingSphere=g.boundingSphere;return G}
  // things that stand where the street is now open
  prune(){this.pr=[];const e=this.d.ext;for(const f of this.W.fields){if(this.cars?.includes(f))continue;for(const g of f.G){if(g.x1<e[0]||g.x0>e[2]||-g.z0<e[1]||-g.z1>e[3])continue;for(let i=g.a;i<g.b;i++)if(this.code(0,f.P[i*4],f.P[i*4+2])!=5){this.pr.push([f,i,f.M.slice(i*16,i*16+12)]);f.M.fill(0,i*16,i*16+12)}}}this.W.moved=1}
  heal(){for(const[f,i,m]of this.pr)f.M.set(m,i*16);for(const[t,q]of this.done)if(t.ground===q.full)for(const o of q.old)if(o.length==2){o[0].geometry.dispose();o[0].geometry=o[1]}else o[0][o[1]]=o[2];this.done.clear()}
  // a tour moves the car itself, so the floor is looked up here too; also when the car park arrived after the car had gone down
  sink(b){if(b.kind=='heli')return;const P=b.w;if(!P.lay&&this.code(0,b.x,b.z)==5&&this.code(1,b.x,b.z)==1&&b.y<this.W.gy(b.x,b.z,b.y+9)-1.5)P.lay=1;this.move(b);this.lay=P.lay}
  // ---------- every frame ----------
  update(dt){this.cd_=dt;const b=this.ctxbike(),x=b.x,n=-b.z;this.prev=b;this.lay=b.w?.lay||0;this.wait=Math.max(0,(this.wait||0)-1);
    if(this.t++%10==0){let m=1e9;for(const q of DOORS)m=Math.min(m,Math.hypot(q[0]-x,q[1]-n));const left=this.g&&Object.values(this.V).some(v=>v.w.lay>0);if(!this.g&&m<NEAR&&!this.wait&&this.riders)this.load();else if(this.g&&m>FAR&&!this.lay&&!left)this.drop()
      if(this.g)for(const c of this.d.cuts)for(const t of this.W.tiles.values())if(t.full&&t.ground&&(!this.done.has(t)||this.done.get(t).full!==t.ground)&&Math.abs(c.c[0]-(t.box[0]+t.box[2])/2)<90&&Math.abs(-c.c[1]-(t.box[1]+t.box[3])/2)<90){this.cut(t);break}}
    if(!this.g)return;this.sink(b);const d=this.d,u=this.u,cam=this.cam.position;let pm=1e9;for(const p of d.port)pm=Math.min(pm,Math.hypot(p.x-cam.x,p.n_+cam.z));let sm=1e9;for(const s of d.stair)sm=Math.min(sm,Math.hypot((s[2]+s[4])/2-cam.x,(s[3]+s[5])/2+cam.z));
    const deep=this.lay>0&&pm>(this.deep?40:44)&&sm>(this.deep?10:12);for(const f of this.cars)if(f.off!=!(this.lay||pm<18)){f.off=!f.off;this.W.moved=1}
    if(deep!=this.deep){deep?this.enter():this.leave()}
    if(this.deep)this.hold();const day=this.skyc();u.uSky.value.copy(day);u.uK.value=.86/this.R.toneMappingExposure;this.sm.color.setScalar(this.lay?.62*u.uK.value:Math.min(1,.28+.6*day.g)*u.uK.value);this.bm.color.copy(this.sm.color);this.plate.visible=this.deep;this.plate.material.color.copy(day).multiplyScalar(1.1);
    const car=b.kind=='car',wk=b.kind=='walk';u.uB.value.set(b.x+(car||wk?0:-.1*C(b.a)),this.lay?b.y:-99,b.z,b.a);u.uBs.value.set(car?3.9:wk?.25:1.2,car?1.5:wk?.3:.2,car?.34:.3);
    u.uHk.value=this.lay&&!wk?(car?1.5:.35):0;u.uH.value.set(b.x+C(b.a)*(car?1.6:.5),b.y+.7,b.z-N(b.a)*(car?1.6:.5));u.uHd.value.set(C(b.a),-.05,-N(b.a)).normalize()}
  skyc(){const h=this.saved?.hc||this.hemi.color,i=this.saved?this.saved.hi:this.hemi.intensity,e=U.sunE.value,s=this.saved?.se||e;return(this.sc??=new THREE.Color).setRGB(h.r*i*.9+s.x*.32,h.g*i*.9+s.y*.32,h.b*i*.9+s.z*.32)}
  // the city above is switched off: neither drawn nor lit
  enter(){this.deep=true;this.saved={};this.keep();this.cam.layers.set(1);for(const l of[this.hemi,...this.sun.L,...this.pts,this.head])l.layers.enable(1);for(const v of Object.values(this.V))v.g?.traverse?.(o=>o.layers.enable(1));for(const c of this.crowds)for(const l of c.L)l.m.layers.enable(1);this.riders&&0;this.W.moved=1;
    this.room0();this.hold()}
  room0(){if(!this.env){const s=new THREE.Scene(),bx=new THREE.Mesh(new THREE.BoxGeometry(30,6,30),new THREE.MeshBasicMaterial({color:0x8d8c88,side:THREE.BackSide})),fl=new THREE.Mesh(new THREE.PlaneGeometry(30,30).rotateX(-Math.PI/2).translate(0,-1.2,0),new THREE.MeshBasicMaterial({color:0x6c6b67}));s.add(bx,fl);for(let i=-2;i<3;i++)for(let j=-2;j<3;j++){const l=new THREE.Mesh(new THREE.BoxGeometry(2,.1,.3),new THREE.MeshBasicMaterial({color:new THREE.Color(9,9,8.6)}));l.position.set(i*5,1.5,j*4.5);s.add(l)}this.env=this.pm.fromScene(s,.01,.1,60,{size:(this.S.environment?.image?.height||1024)/4}).texture}}
  keep(){const s=this.saved,R=this.R;s.ex=R.toneMappingExposure;s.hi=this.hemi.intensity;s.hc=this.hemi.color.clone();s.si=this.sun.L[0].intensity;s.n=U.night.value;s.se=U.sunE.value.clone();if(this.S.environment!==this.env||!s.env)s.env=this.S.environment;s.ei=this.S.environmentIntensity;s.gi??=U.gi.value;s.gc??=U.gc.value;s.pi??=this.pts.map(p=>p.intensity)}
  hold(){const S=this.S;if(this.sun.L[0].intensity!==0||this.hemi.intensity!==.62)if(!(this.saved.on)||this.sun.L[0].intensity||this.hemi.intensity!==.62)this.saved.on?this.keep():0;this.saved.on=1;
    this.R.toneMappingExposure=.86;this.hemi.intensity=.62;this.hemi.color.setHex(0xfffaf0);for(const l of this.sun.L)l.intensity=0;for(const p of this.pts)p.intensity=0;this.head.intensity=0;U.night.value=0;U.sunE.value.set(0,0,0);this.w1??=(()=>{const t=new THREE.DataTexture(new Uint8Array([255,255,255,255]),1,1);t.needsUpdate=true;return t})();U.gi.value=this.w1;if(this.env)S.environment=this.env;S.environmentIntensity=.95}
  leave(){if(!this.deep)return;this.deep=false;const s=this.saved,S=this.S;this.saved=null;this.cam.layers.set(0);this.R.toneMappingExposure=s.ex;this.hemi.intensity=s.hi;this.hemi.color.copy(s.hc);for(const l of this.sun.L)l.intensity=s.si;this.sun.all();this.pts.forEach((p,i)=>p.intensity=s.pi[i]);U.night.value=s.n;U.sunE.value.copy(s.se);U.gi.value=s.gi;S.environment=s.env;S.environmentIntensity=s.ei;this.W.moved=1}
  // the camera stays under the ceiling and inside the walls
  camera(ct){const b=this.ctxbike();let near=false;if(this.g&&b.kind!='heli')this.duck(ct);if(!this.g||!b.w?.lay)return;const P=b.w,c=this.cam,p=c.position,dx=p.x-b.x,dz=p.z-b.z,D=Math.hypot(dx,dz),st=this.code(P.lay,b.x,b.z);near=b.kind=='walk'&&(st==2||st==6||this.code(1,b.x,b.z)==2);if(D>.7){let k=near?Math.min(1,1.25/D):1;if(near){p.x=b.x+dx*k;p.z=b.z+dz*k;p.y=b.y+1.35+(p.y-b.y-1.35)*k}k=this.free(P,b,dx/D,dz/D,D,k);this.ck=near||!(this.cd_>0)?k:(this.ck??k)+(k-(this.ck??k))*Math.min(1,this.cd_*(k<(this.ck??k)?11:2.6));k=Math.min(1,this.ck);if(k<1){p.x=b.x+dx*k;p.z=b.z+dz*k;p.y=b.y+1.35+(p.y-b.y-1.35)*k}}
    if(this.under(p.x,p.z)){const f=P.gy(p.x,p.z);p.y=Math.min(p.y,near?Math.min(f+2.35,b.y+1.62):f+2.12)}p.y=Math.max(p.y,P.gy(p.x,p.z)+.35);if(D>.7)c.lookAt(ct)}
  // how far back the camera may stand: walls stop it, a slim pillar does not, and the exact spot is found so the picture glides instead of hopping 20 cm at a time
  free(P,b,u,v,D,k){const hit=t=>P.solid(b.x+u*t,b.z+v*t)&&!this.carAt(b.x+u*t,b.z+v*t,P.lay),e=D*k+.35;for(let t=.5;t<e;t+=.2){if(!hit(t))continue;let s=t;while(s<t+1.3&&hit(s))s+=.15;if(s<t+1.3&&s<e-.1){t=s;continue}let a=t-.2,c=t;for(let i=0;i<6;i++){const m=(a+c)/2;hit(m)?c=m:a=m}return Math.max(.5,a-.3)/D}return k}
  under(x,z){return this.code(0,x,z)==5}
  carAt(x,z,l){for(const q of(this.cg??=(()=>{const m=new Map;for(const c of this.d.cars){const k=Math.round(c[0]/5)+'_'+Math.round(c[2]/5)+'_'+c[6];(m.get(k)||m.set(k,[]).get(k)).push(c)}return m})()).entries?[0]:[]){const i=Math.round(x/5),j=Math.round(z/5);for(let a=-1;a<2;a++)for(let e=-1;e<2;e++)for(const c of this.cg.get((i+a)+'_'+(j+e)+'_'+l)||[])if(Math.hypot(c[0]-x,c[2]-z)<2.3)return true}return false}
  // ---------- small map and names ----------
  name(){if(!this.lay)return null;const b=this.ctxbike(),n=-b.z;return['Odense P','Niveau -'+this.lay+(n>225?b.x>1100?', øst':', nord':n>118?', forbindelsen':', syd')]}
  map(x){const d=this.d,b=this.ctxbike(),l=this.lay,K=2;this.mapc??={};const c=this.mapc[l]??=(()=>{const c=document.createElement('canvas');c.width=(d.ext[2]-d.ext[0])*K;c.height=(d.ext[3]-d.ext[1])*K;const q=c.getContext('2d'),path=(P)=>{q.beginPath();for(let i=0;i<P.length;i+=2)q[i?'lineTo':'moveTo']((P[i]-d.ext[0])*K,(d.ext[3]-P[i+1])*K);q.closePath()};q.fillStyle='#f1efe9';q.strokeStyle='#2b2d2f';q.lineWidth=3;for(const P of d.poly[l-1]){path(P);q.fill();q.stroke()}if(l==1){q.fillStyle='#f2bb0c';for(const P of d.band){path(P);q.fill()}}q.lineWidth=.8;q.strokeStyle='#8a8a86';q.fillStyle='#d3d1ca';for(const P of d.bays[l-1]){path(P);q.fill();q.stroke()}
      q.textAlign='center';q.textBaseline='middle';const tag=(k,X,Y)=>{const y=d.yel.includes(k);q.fillStyle=y?'#f2bb0c':'#17181a';q.fillRect(X-15,Y-7,30,14);q.fillStyle=y?'#17181a':'#fff';q.font='700 11px Arial';q.fillText('P-'+k,X,Y+1)};for(const s of d.lifts)if(s.lev==l)tag(s.k,(s.x-d.ext[0])*K,(d.ext[3]+s.z)*K);if(l==1)for(const s of d.stair)tag(s[0].slice(2),(s[2]-d.ext[0])*K,(d.ext[3]-s[3])*K);return c})();
    x.setTransform(1,0,0,1,0,0);x.fillStyle='#55595c';x.fillRect(0,0,400,400);x.translate(200,230);x.scale(2.6,2.6);x.rotate(b.a-Math.PI/2);x.drawImage(c,d.ext[0]-b.x,-d.ext[3]-b.z,d.ext[2]-d.ext[0],d.ext[3]-d.ext[1])}
  env2(e){return this.lay?{...e,cls:3,wet:0,rain:0,night:1,tram:99,car:99,tv:0,under:1}:e}}
