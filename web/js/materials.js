import * as THREE from 'three';
import {PHONE,STEP,small} from './phone.js';
export const U={time:{value:0},night:{value:0},wet:{value:0},lit:{value:.5},snow:{value:0},lampE:{value:new THREE.Vector4(0,0,1,1)},lamp:{value:null},gi:{value:one([255,255,255,255])},gc:{value:one([90,90,80,0])},ge:{value:new THREE.Vector4(0,0,1,1)},sunE:{value:new THREE.Vector3()},giK:{value:1},sunD:{value:new THREE.Vector3(0,1,0)},prev:{value:null},pv:{value:new THREE.Matrix4()},ssr:{value:0}};U.prev.value=U.gc.value;
function one(c){const t=new THREE.DataTexture(new Uint8Array(c),1,1);t.needsUpdate=true;return t}
// bounce light (tools/bounce.py): share of open sky at four heights and the colour of the surroundings, every 4 m
export function bounce(b,x0,n0){const[w,h]=new Uint32Array(b,0,2),q=new Uint8Array(b,8),N=w*h,mk=(c)=>{const d=new Uint8Array(N*4);for(let k=0;k<4;k++){const o=(c+k)*N;for(let j=0;j<h;j++){let p=0;for(let i=0;i<w;i++){const a=j*w+i;p=p+q[o+a]&255;d[a*4+k]=p}}}const t=new THREE.DataTexture(d,w,h);t.magFilter=t.minFilter=THREE.LinearFilter;t.needsUpdate=true;return t};
  U.gi.value=mk(0);U.gc.value=mk(4);U.ge.value.set(-x0,-n0,1/(w*4),1/(h*4))}
const giU=s=>Object.assign(s.uniforms,{uGI:U.gi,uGC:U.gc,uGE:U.ge,uSunE:U.sunE,uGK:U.giK}),giD='uniform sampler2D uGI,uGC;uniform vec4 uGE;uniform vec3 uSunE;uniform float uGK;',
// reflections from the picture itself: the last frame (half size, distance in alpha) is searched along the mirrored view line
ssrD=`uniform sampler2D uPrev;uniform mat4 uPV;uniform float uSSR;
vec4 ssr(vec3 P,vec3 D,float j){float d=.18*(1.+j*.5),pd=0.;for(int i=0;i<22;i++){vec3 q=P+D*d;vec4 c=uPV*vec4(q,1.);if(c.w<.1)break;vec2 u=c.xy/c.w*.5+.5;if(u.x<0.||u.y<0.||u.x>1.||u.y>1.)break;float z=textureLod(uPrev,u,0.).a,e=c.w-z;
  if(e>.03+.002*c.w&&e<(d-pd)*1.3+.25){float a=pd,b=d;for(int k=0;k<4;k++){float m=.5*(a+b);c=uPV*vec4(P+D*m,1.);u=c.xy/c.w*.5+.5;if(c.w>textureLod(uPrev,u,0.).a)b=m;else a=m;}vec2 f=smoothstep(vec2(0.),vec2(.12),u)*smoothstep(vec2(0.),vec2(.12),1.-u);return vec4(min(textureLod(uPrev,u,0.).rgb,vec3(6.)),f.x*f.y*smoothstep(260.,120.,d));}
  pd=d;d*=1.38;}return vec4(0.);}`,ssrC=w=>`
#if defined( RE_IndirectSpecular )
 {float sk=uSSR*${w?'1.':'smoothstep(.42,.12,material.roughness)*step(.05,uWet)'};if(sk>.01){vec3 D=inverseTransformDirection(reflect(-geometryViewDir,geometryNormal),viewMatrix);D.y=abs(D.y);vec4 h=ssr(vW,normalize(D),fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584)))));radiance=mix(radiance,h.rgb,h.a*sk);}}
#endif`,
giC=P=>`#include <lights_fragment_maps>
#if defined( RE_IndirectDiffuse )
{vec3 nW=inverseTransformDirection(normalize(vNormal)*faceDirection,viewMatrix);vec2 gp=vec2(${P}.x+nW.x*2.6,-${P}.z-nW.z*2.6)*1.;gp=(gp+uGE.xy)*uGE.zw;
 if(gp.x>0.&&gp.y>0.&&gp.x<1.&&gp.y<1.){vec4 sv=texture2D(uGI,gp);vec4 g4=texture2D(uGC,gp);vec3 cb=g4.rgb;cb*=cb;float tc=min(1.,g4.a*1.7)*smoothstep(14.,6.,${P}.y-texture2D(uLamp,(${P}.xz+uLampE.xy)*uLampE.zw).g);float gh=${P}.y-texture2D(uLamp,(${P}.xz+nW.xz*1.2+uLampE.xy)*uLampE.zw).g;
  float s=gh<5.?mix(sv.r,sv.g,clamp((gh-1.5)/3.5,0.,1.)):gh<11.?mix(sv.g,sv.b,(gh-5.)/6.):mix(sv.b,sv.a,clamp((gh-11.)/11.,0.,1.));s=mix(s,1.,max(smoothstep(.3,.7,nW.y)*smoothstep(2.8,4.5,gh),smoothstep(22.,34.,gh)));
  vec3 amb=iblIrradiance+irradiance;float so=mix(s*(.35+.65*s)*.88+.12,max(.62,s),tc);vec3 be=cb*(amb*(1.-s)*.8+uSunE*(1.-.35*max(nW.y,0.))*(.12+.55*s*(1.-s)*2.))+uSunE*tc*vec3(.085,.1,.055)*(1.+8.*max(nW.y,0.));
  iblIrradiance*=mix(1.,so,uGK);irradiance=irradiance*mix(1.,so,uGK)+be*uGK;
  #if defined( RE_IndirectSpecular )
  {vec3 rW=inverseTransformDirection(reflect(-geometryViewDir,geometryNormal),viewMatrix);float op=smoothstep(-.1,.35,rW.y-(1.-s)*.75+.12);radiance=mix(radiance,radiance*mix(.22,1.,op)+be*.32*(1.-op),uGK);}
  #endif
 }}
#endif`;
// street lamp light baked into a map of the whole area: R light, G ground height; lights walls, trees and ground at night
const FLOOD=[[-1494,-86,98,1.5]]; // floodlights on match evenings: x, z, radius, strength
export function lampMap(L,ht,ex){const s=2,w=(ex[1]-ex[0])/s,h=(ex[3]-ex[2])/s,d=new Float32Array(w*h*2),R=21;U.lampE.value.set(-ex[0],ex[3],1/(w*s),1/(h*s));for(const l of L){const x=(l[0]-ex[0])/s,z=(l[2]+ex[3])/s,g=ht(l[0],l[2]);for(let j=Math.max(0,Math.floor(z-R/s));j<Math.min(h,z+R/s);j++)for(let i=Math.max(0,Math.floor(x-R/s));i<Math.min(w,x+R/s);i++){const q=Math.hypot(i+.5-x,j+.5-z)*s;if(q>R)continue;const k=(j*w+i)*2,f=1-(q/R)**2,v=f*f/(1+(q/5.2)**2);if(v>.002){d[k+1]=Math.max(d[k+1],g+.01);d[k]+=v}}}
  for(const[x,z,r,v]of FLOOD)for(let j=Math.max(0,Math.floor((z-r+ex[3])/s));j<Math.min(h,(z+r+ex[3])/s);j++)for(let i=Math.max(0,Math.floor((x-r-ex[0])/s));i<Math.min(w,(x+r-ex[0])/s);i++){const X=ex[0]+(i+.5)*s,Z=(j+.5)*s-ex[3],q=Math.hypot(X-x,Z-z)/r;if(q<1){const k=(j*w+i)*2;d[k+1]=Math.max(d[k+1],ht(X,Z)+5);d[k]+=v*Math.min(1,(1-q)*3)}}
  for(let j=0;j<h;j++)for(let i=0;i<w;i++){const k=(j*w+i)*2+1;if(!d[k])d[k]=ht((i+.5)*s+ex[0],(j+.5)*s-ex[3])}
  const n=new Uint16Array(w*h*2);for(let i=0;i<n.length;i++)n[i]=THREE.DataUtils.toHalfFloat(d[i]);const t=new THREE.DataTexture(n,w,h,THREE.RGFormat,THREE.HalfFloatType);t.magFilter=t.minFilter=THREE.LinearFilter;t.needsUpdate=true;U.lamp.value=t}
const T=new THREE.TextureLoader();export const tex=(n,srgb=true,rep=true)=>{const t=PHONE?small(new THREE.Texture(),'tex/'+n,(/^sky/.test(n)?1024:/^twig|^tuft/.test(n)?256:512)>>STEP):T.load('tex/'+n);t.colorSpace=srgb?THREE.SRGBColorSpace:THREE.NoColorSpace;if(rep)t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=PHONE?2:8;return t};
const cache={};const tx=(n,s)=>cache[n]||(cache[n]=tex(n+'.jpg',s));
const NOISE=`
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return texture2D(uNz,(mod(i,256.)+f+.5)*.00390625).r;}`;
// random numbers for vn(): one look-up in place of four hashes
const NZ=(()=>{const a=new Uint16Array(65536);let s=12345;for(let i=0;i<65536;i++){s=(s*16807)%2147483647;a[i]=THREE.DataUtils.toHalfFloat(s/2147483647)}const t=new THREE.DataTexture(a,256,256,THREE.RedFormat,THREE.HalfFloatType);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.minFilter=t.magFilter=THREE.LinearFilter;t.needsUpdate=true;return{value:t}})();
// Shop interiors: a display plinth with goods or mannequins close to the glass, shelves on a warm back wall, ceiling spots.
// kd: 0 clothes, 1 food and drink, 2 goods, 3 clean (pharmacy, bank, hair), 4 door glass. r: one random number per shop.
const SHOP=`
vec3 spal(float h){vec3 c=.44+.26*cos(6.2832*(h+vec3(.0,.10,.22)));return mix(vec3(dot(c,vec3(.33))),c,.5)*(.55+.75*fract(h*7.7));}
vec3 shop(vec2 p,vec2 o,vec2 S,float kd,float r,out vec3 em){
  float K=kd;bool emp=K>4.5&&K<5.5,tab=K>5.5&&K<6.5||K>10.5,sho=K>6.5&&K<7.5,boo=K>7.5&&K<8.5,jew=K>8.5&&K<9.5,bri=K>9.5&&K<10.5;kd=emp?4.:tab?1.:sho||boo||bri?2.:jew?3.:K; // 5 empty, 6 tables, 7 shoes, 8 books, 9 jewels and glasses, 10 bright and full, 11 bar
  r=floor(r*500.+.5)/500.; // the value arrives interpolated: without this the hashes below flicker
  float px=length(fwidth(p))*.7+1e-4,far=smoothstep(.03,.10,px),D=kd>3.5?4.2:3.1;em=vec3(0.);
  vec3 wall=mix(mix(vec3(.60,.53,.43),vec3(.50,.49,.47),step(.5,fract(r*7.))),vec3(.66,.66,.63),bri?1.:step(2.5,kd)*step(kd,3.5)),wood=mix(vec3(.42,.29,.18),vec3(.24,.17,.12),fract(r*5.));
  float H=S.y+.3,tc=o.y>1e-4?(H-p.y)/o.y:1e3,tf=o.y<-1e-4?(-.2-p.y)/o.y:1e3;vec3 c;float lit=1.;
  if(tc<D){vec2 q=vec2(p.x+o.x*tc,tc);c=vec3(.52,.50,.47);vec2 g=vec2(fract(q.x/1.1+r)-.5,fract(q.y/1.05)-.5);float s=smoothstep(.13,.07,length(g*vec2(1.1,1.05)));em+=vec3(1.,.86,.64)*s*2.2;}
  else if(tf<D){vec2 q=vec2(p.x+o.x*tf,tf);c=wood*1.25*(.85+.15*step(.06,fract(q.y*4.5)))*(.75+.25*vn(q*3.));lit=.75;}
  else{vec2 q=p+o*D;c=wall;lit=.72+.45*smoothstep(.55,.0,abs(fract(q.x/1.3+r)-.5))*smoothstep(-.2,2.3,q.y);
    if(kd<.5){ // clothes rails: soft vertical folds in a few muted colours
      float row=step(1.35,q.y),y=q.y-row*1.3;float id=floor(q.x*9.+r*40.),f=fract(q.x*9.+r*40.);float bay=step(.16,fract(q.x/1.7+r));float in1=step(.35+.25*h21(vec2(id,row)),y)*step(y,1.08)*bay;
      vec3 g=spal(fract(r*3.+floor(h21(vec2(floor(id/5.),row+2.))*4.)*.17))*(.55+.5*sin(f*3.14));c=mix(c,mix(g,spal(r)*.8,far),in1);c=mix(c,vec3(.12),step(abs(y-1.11),.014)*bay*(1.-far));}
    else if(kd<3.5){float cw=1.35,bx=q.x/cw+r,sh=.42;float fy=fract(q.y/sh),iy=floor(q.y/sh);float on=step(.2,q.y)*step(q.y,2.3);
      float ux=q.x*(kd<1.5?8.5:5.2)+iy*3.7+r*50.,id=floor(ux),f=fract(ux),k=h21(vec2(id,iy)),hh=(.34+.42*h21(vec2(id,iy+9.)))*(kd>2.5?.7:1.);
      float it=step(.10,f)*step(f,.62+.3*k)*step(fy,hh)*step(.10,fy)*step(kd>2.5?.3:.12,k);
      if(kd<1.5)it*=step(abs(f-.45),mix(.3,.11,step(hh*.62,fy)));
      vec3 g=spal(fract(r*3.+floor(k*5.)*.13+iy*.05))*(.75+.35*(1.-abs(f-.4)));c=mix(c,wood*.8,on*.55);c=mix(c,g,it*on*(1.-far*.5)*.92);
      c*=1.-.45*step(fy,.09)*on;c*=1.-.35*step(fract(bx),.035)*on;
      if(kd<1.5&&q.y<1.02){c=wood*(.8+.2*step(.05,fract(q.x*2.2)));if(q.y>.96)c=vec3(.5,.47,.43);}}
  }
  if(boo||sho||bri){vec2 q=p+o*D;if(tc>=D&&tf>=D&&q.y>.15&&q.y<2.35){float sh=boo?.34:sho?.36:.3,fy=fract(q.y/sh),iy=floor(q.y/sh),uw=boo?.13:sho?.3:.11,u=q.x/uw+iy*3.3+r*40.,id=floor(u),f=fract(u),k=h21(vec2(id,iy));
      vec3 g=.45+.4*cos(6.2832*(k+vec3(0.,.33,.67)));g=mix(vec3(dot(g,vec3(.33))),g,bri?.5:boo?.34:.15)*(.5+.5*fract(k*9.));float it=step(.06,f)*step(f,.94)*step(.08,fy)*step(fy,boo?.72+.2*k:bri?.7+.2*k:.2+.25*smoothstep(.75,.1,f));
      c=mix(bri?vec3(.78,.78,.76):wood*.7,g,it*(1.-far*.6));if(fy<.07)c=bri?vec3(.9):wood;lit=1.05;}}
  if(emp){em*=0.;lit*=.55;c=mix(c,vec3(.5,.49,.46),.6);}
  c*=lit;
  if(tab){ // guests' tables: top, leg, chair backs, a small light
    if(K>10.5){c*=.62;em*=.4;}
    for(int i=1;i>=0;i--){float z=.75+float(i)*1.15;vec2 q=p+o*z;float u=q.x/1.7+r*7.+float(i)*.45,x=(fract(u)-.5)*1.7,y=q.y+.1,id=floor(u);vec3 w2=wood*(i==1?.8:1.1);
      if(abs(abs(x)-.56)<.19&&y<.88&&y>.44||abs(abs(x)-.56)<.19&&y>.38&&y<.44)c=w2*.62*(.8+.2*step(.3,fract((y-.44)*7.)));
      if(abs(abs(x)-.56)>.15&&abs(abs(x)-.56)<.19&&y<.4)c=vec3(.1);
      if(abs(x)<.42&&abs(y-.74)<.022)c=w2*1.5;if(abs(x)<.03&&y<.72)c=vec3(.12);
      if(abs(x)<.035&&y>.76&&y<.86){c=vec3(.7,.5,.3);em+=vec3(1.,.6,.25)*.8;}if(abs(abs(x)-.2)<.022&&y>.76&&y<.93)c=vec3(.62,.66,.66);}}
  if(kd>.5&&kd<1.5){vec2 q=p+o*1.5;float x=(fract(q.x/1.25+r)-.5)*1.25,y=q.y-1.95; // pendant lamps
    float s=step(abs(x),.17*sqrt(clamp((.14-y)/.24,0.,1.)))*step(-.1,y)*step(y,.14);if(s>.5){c=vec3(.16,.15,.14);if(y<-.07)em+=vec3(1.,.74,.42)*2.;}else if(abs(x)<.008&&y>0.)c*=.4;}
  if(kd<3.5&&!tab){float ph=kd<.5?.22:jew?.85:.5,fr=.14,tp=o.y<-1e-4?(ph-p.y)/o.y:1e3;vec2 f=p+o*fr;vec3 pc=mix(vec3(.55,.53,.49),wood,step(.55,fract(r*9.)));
    if(f.y<ph)c=pc*.62;else if(tp<1.05)c=pc*1.05*(.7+.3*tp);
    if(kd<.5){ // mannequins
      vec2 q=p+o*.6;q.y-=ph;float u=q.x/1.12+r*9.,id=floor(u),x=(fract(u)-.5)*1.12+.12*(h21(vec2(id,3.))-.5),y=q.y,k=h21(vec2(id,r*9.));
      if(k>.16&&y>0.&&y<1.74){float sk=step(.5,fract(k*7.)),w;
        if(y<.78)w=mix(.145,.15+.10*smoothstep(.78,.35,y),sk);else if(y<1.02)w=mix(.15,.115,(y-.78)/.24);else if(y<1.36)w=mix(.115,.2,smoothstep(1.02,1.33,y));else if(y<1.44)w=.2*sqrt(max(1.-(y-1.36)/.085,0.))+.04;else w=.042;
        float hd=length(vec2(x/.085,(y-1.6)/.12)),m=step(abs(x),w);if(sk<.5&&y<.7)m*=step(.014,abs(x));if(sk>.5&&y<.38)m=step(abs(abs(x)-.07),.034);if(y>1.48)m=max(step(hd,1.),step(abs(x),.042)*step(y,1.55));
        float arm=step(abs(abs(x)-.215+.05*smoothstep(1.3,.8,y)),.036)*step(.78,y)*step(y,1.34);
        vec3 a=spal(fract(r*3.+k*.45)),b2=spal(fract(r*5.+k*.3+.3))*.75;vec3 g=(sk>.5&&y<.38)||y>1.44?vec3(.60,.55,.49):(y<.86&&sk<.5?b2:a);
        g*=.55+.6*sqrt(max(1.-pow(min(abs(x)/max(w,.03),1.),2.),0.));if(arm>.5&&m<.5)g=a*.72;c=mix(c,g,max(m,arm));}}
    else for(int i=1;i>=0;i--){ // two rows of goods on the plinth
      if(sho||boo||jew){float g1=float(i),z=.34+g1*.36;vec2 q=p+o*z;q.y-=ph+g1*(jew?.16:.26);if(q.y<0.&&q.y>-.28&&i==1){c=pc*.85;continue;}float cw=sho?.3:boo?.27:.17,u=q.x/cw+r*13.+g1*.5,id=floor(u),x=fract(u)-.5,k=h21(vec2(id,g1+r*5.)),y=q.y;if(y<0.||k<.12)continue;
        if(sho){float h=x<-.1?.15+.06*step(.6,k):.045+.06*smoothstep(.45,-.1,x);if(abs(x)<.44&&y<h)c=spal(fract(k*3.))*(y<.02?.25:.5+.5*fract(k*11.));}
        else if(boo){float h=.2+.12*fract(k*7.);if(abs(x)<.4&&y<h){vec3 g=.48+.4*cos(6.2832*(k+vec3(0.,.33,.67)));c=mix(vec3(dot(g,vec3(.33))),g,.34)*(y>h*.55&&y<h*.75&&abs(x)<.28?1.5:.9);}}
        else{float h=.1+.1*step(.6,k);if(abs(x)<.3&&y<h)c=mix(vec3(.82,.8,.76),vec3(.1,.1,.12),step(.5,fract(k*5.)))*(1.-.3*abs(x));if(length(vec2(x*.17,y-h*.7))<.016){c=vec3(.95,.82,.5);em+=vec3(1.,.85,.55)*.5;}}continue;}
      float fi=float(i),z=.42+fi*.42;vec2 q=p+o*z;q.y-=ph+fi*.24;if(q.y<0.&&q.y>-.24&&i==1){c=pc*.8;continue;}
      float cw=mix(.30,.44,fi),u=q.x/cw+r*17.+fi*.5,id=floor(u),x=(fract(u)-.5)*cw,k=h21(vec2(id,fi+r*7.)),k2=fract(k*17.),hh=(.13+.24*k2)*(1.+fi*.4),y=q.y/hh;
      if(k<(kd>2.5?.55:.2)||y<0.||y>1.)continue;float w,t=floor(fract(k*5.3)*4.);
      if(t<1.)w=cw*.34;else if(t<2.)w=cw*mix(.2,.07,smoothstep(.55,.7,y));else if(t<3.)w=cw*(.16+.22*sin(y*2.6+.3));else w=cw*mix(.06,.34,step(.55,y))*(1.-.35*step(.55,y)*(y-.55)/.45);
      if(kd<1.5&&t<1.)w*=sqrt(max(1.-y*y*.9,0.));
      if(abs(x)<w){vec3 g=kd<1.5?mix(vec3(.52,.34,.18),vec3(.62,.50,.36),k2):spal(fract(r*3.+k*.6));if(t>=3.&&y>.55)g=vec3(.66,.60,.50);c=g*(.6+.5*sqrt(max(1.-x*x/(w*w),0.)))*(1.-.25*step(.93,y));}}
  }
  em+=c*vec3(1.,.9,.74)*.55;return c*.62;}`;
function patch(m,o={}){
  m.onBeforeCompile=s=>{
    Object.assign(s.uniforms,{uTime:U.time,uNight:U.night,uWet:U.wet,uLit:U.lit,uLamp:U.lamp,uLampE:U.lampE,uNz:NZ});giU(s);if(o.uni)Object.assign(s.uniforms,o.uni);if(o.water||o.rain)Object.assign(s.uniforms,{uPrev:U.prev,uPV:U.pv,uSSR:U.ssr});
    s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>\nvarying vec3 vW;varying vec3 vWN;${o.inst?'attribute vec4 iw;attribute vec2 is2;varying vec4 vI;varying vec2 vQ;varying vec2 vS;':''}${o.win?'varying vec2 vB;':''}`)
      .replace('#include <project_vertex>',`#include <project_vertex>\n vec4 wq=vec4(transformed,1.);\n#ifdef USE_INSTANCING\n wq=instanceMatrix*wq;\n#endif\n vW=(modelMatrix*wq).xyz;vWN=normalize(mat3(modelMatrix)*objectNormal);${o.inst?'vI=iw;vQ=uv;vS=is2;':''}${o.win?'vB=uv1;':''}`);
    if(o.win)s.vertexShader=s.vertexShader.replace('#include <uv_pars_vertex>','#include <uv_pars_vertex>\n#ifndef USE_UV1\nattribute vec2 uv1;\n#endif');
    s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>\nvarying vec3 vW;varying vec3 vWN;uniform float uTime,uNight,uWet,uLit;uniform vec4 uLampE;uniform sampler2D uLamp,uNz;float gPud=0.;${giD}${o.water||o.rain?ssrD:''}${o.inst?'varying vec4 vI;varying vec2 vQ;varying vec2 vS;':''}${o.win?'varying vec2 vB;':''}${NOISE}${o.inst?SHOP:''}`);
    s.fragmentShader=s.fragmentShader.replace('#include <lights_fragment_maps>',giC('vW')+(o.water||o.rain?ssrC(o.water):''));
    if(!o.water)s.fragmentShader=s.fragmentShader.replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
      if(uNight>.01){vec2 l=texture2D(uLamp,(vW.xz+vWN.xz*1.1+uLampE.xy)*uLampE.zw).rg;totalEmissiveRadiance+=diffuseColor.rgb*vec3(1.,.70,.40)*l.r*uNight*.62*exp(-max(0.,vW.y-l.g-4.2)*.32);}`);
    if(o.macro)s.fragmentShader=s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
      {float a=vn(vW.xz*.13),b=vn(vW.xz*.9+7.);diffuseColor.rgb*=mix(1.-${o.macro},1.+${o.macro}*.6,a*.65+b*.35);${o.ground||''}}`);
    if(o.wall)s.fragmentShader=s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
      {float a=vn(vec2(vW.x+vW.z,vW.y*.35)*.55),b=vn(vec2((vW.x-vW.z)*2.3,vW.y*.5));diffuseColor.rgb*=mix(.86,1.06,a*.6+b*.4);
      float gh=vW.y-texture2D(uLamp,(vW.xz+vWN.xz*1.2+uLampE.xy)*uLampE.zw).g;float dz=vn(vec2((vW.x+vW.z)*1.6,1.)),dr=1.-smoothstep(.05,.55+.9*dz,gh);diffuseColor.rgb*=1.-.34*dr*step(-1.,gh);diffuseColor.rgb*=1.-.10*smoothstep(.55,.9,vn(vec2((vW.x-vW.z)*4.1,vW.y*.22)));}`);
    if(o.win)s.fragmentShader=s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
      float wg=0.;vec3 wem=vec3(0.);{vec2 c=fract(vB),id=floor(vB);vec2 w=vec2(.27,.27);vec2 q=(c-vec2(.5,.52))/w;
      float aa=fwidth(vB.x)*2.;float inx=1.-smoothstep(1.-aa/w.x,1.,abs(q.x)),iny=1.-smoothstep(1.-aa/w.y,1.,abs(q.y));float inn=inx*iny;
      float fr=max(step(.86,abs(q.x)),max(step(.9,abs(q.y)),max(step(abs(q.x),.05),step(abs(q.y-.35),.04))))*smoothstep(.12,.05,aa);
      float sh=smoothstep(.55,1.,q.y)*.5+smoothstep(.7,1.,-q.x)*.25;
      vec3 gl=mix(vec3(.035,.045,.055),vec3(.16,.2,.24),h21(id+floor(vW.xz*.05)));gl=mix(gl,vec3(.72,.72,.69),fr);gl*=1.-sh;
      diffuseColor.rgb=mix(diffuseColor.rgb,gl,inn);wg=inn*(1.-fr);
      float r=h21(id*1.7+floor(vW.xz*.037));wem=step(r,uLit*.55)*vec3(1.,.72,.4)*(.35+.9*h21(id+3.))*uNight*wg*.5;}`)
      .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.12,wg);').replace('#include <normal_fragment_maps>','#include <normal_fragment_maps>\nnormal=normalize(mix(normal,normalize(vNormal)*(gl_FrontFacing?1.:-1.),wg));').replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=wem;');
    if(o.inst)s.fragmentShader=s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
      // glass with a cheap room behind it
      vec3 wem=vec3(0.);{vec3 V=normalize(vW-cameraPosition);vec3 N=normalize(vI.xyz);vec3 X=vec3(N.z,0.,-N.x);float vz=max(-dot(V,N),.12);vec2 o=vec2(dot(V,X),V.y)/vz;vec2 p=(vQ-vec2(.0,.0))*vS;p.x*=1.;
      if(vI.w>=1.){vec3 day;diffuseColor.rgb=shop(p,o,vS,floor(vI.w+.001)-1.,fract(vI.w),day);wem=day*mix(vec3(1.),vec3(1.,.84,.62),uNight)*(.42+.55*uNight*step(.12,fract(vI.w*7.1)));}
      else{float dep=1.9;vec2 b=p+o*dep;float r=vI.w;float cur=smoothstep(.34,.3,min(vQ.x,1.-vQ.x)*(1.3+r));
      vec3 room=mix(vec3(.20,.17,.14),vec3(.30,.29,.27),fract(r*7.3));float fl=step(b.y,-.35),ce=step(vS.y+.45,b.y);room*=mix(1.,.45,fl)*mix(1.,1.5,ce);room*=.55+.45*vn(b*1.6+r*40.);
      vec3 ct=mix(vec3(.62,.6,.56),vec3(.5,.45,.38),fract(r*13.));float cv=fract(r*3.7)<.35?0.:cur;
      float on=step(fract(r*5.13+.17),uLit);
      // lamp light: orange to warm white, each room with its own strength and a soft pool around one lamp
      vec3 lc=mix(vec3(1.,.50,.18),vec3(1.,.72,.42),fract(r*11.));float pw=mix(.22,.85,pow(fract(r*23.7),1.6));vec2 lp=vec2(vS.x*(.25+.5*fract(r*31.)),vS.y*.75);float pool=.35+.9*exp(-dot(b-lp,b-lp)*.9);
      diffuseColor.rgb=mix(room*.5+vec3(.03,.038,.045),ct*.78*(.8+.2*sin(vQ.x*90.)),cv*.9);
      wem=on*uNight*lc*pw*mix(room*2.*pool,ct*.38*(.7+.3*sin(vQ.x*90.)),cv);}}`).replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=wem;');
    if(o.rain)s.fragmentShader=s.fragmentShader.replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>
      {float pud=smoothstep(.52,.66,vn(vW.xz*.35)*.7+vn(vW.xz*1.7)*.3)*step(.9,vWN.y);float w=uWet*(.55+.45*pud);roughnessFactor=mix(roughnessFactor,mix(.38,.04,pud),w*${o.rain.toFixed(2)});diffuseColor.rgb*=1.-.42*w;gPud=pud*uWet*${o.rain.toFixed(2)};}`)
      // standing water is flat, with rings from the drops
      .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
      if(gPud>.01){vec2 g=vec2(0.);float rf=1.-smoothstep(5.,13.,length(vW-cameraPosition));if(rf>0.)for(int k=0;k<2;k++){vec2 q=vW.xz*(3.1+float(k)*1.7)+float(k)*5.3,i=floor(q);float h=h21(i),t=fract(uTime*(.8+.5*h)+h*9.);vec2 d=fract(q)-.5-.35*(vec2(fract(h*91.),fract(h*37.))-.5);float r=length(d);g+=d/max(r,.01)*sin((r-t*.45)*48.)*smoothstep(.09,.0,abs(r-t*.45))*(1.-t)*.2*rf;}
      vec3 nw=normalize(vec3(g.x*uWet,1.,g.y*uWet));normal=normalize(mix(normal,(viewMatrix*vec4(nw,0.)).xyz,min(1.,gPud*1.2)));}`);
    if(o.frag)s.fragmentShader=o.frag(s.fragmentShader);if(o.vert)s.vertexShader=o.vert(s.vertexShader);
  };
  m.customProgramCacheKey=()=>JSON.stringify({...o,uni:0})+(o.frag||'')+(o.vert||'');return m}
function std(name,size,o={}){const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:o.r??.9,metalness:o.m||0,color:o.c??0xffffff});
  if(name){const a=tx(name,true),b=tx(name+'_n',false);m.map=a.clone();m.normalMap=b.clone();for(const t of[m.map,m.normalMap])t.repeat.set(1/size[0],1/size[1]);m.normalScale.set(o.n??1,o.n??1)}
  m.envMapIntensity=o.env??1;if(o.po){m.polygonOffset=true;m.polygonOffsetFactor=-2;m.polygonOffsetUnits=-4}return patch(m,o)}
// Ground: worn asphalt with repairs, seams, cracks and stains; paving where every slab has its own shade. ESTIMATED
const AS=`{float dC=length(vW-cameraPosition),fw=exp(-dC*.03),n1=vn(vW.xz*.045+3.),n2_=vn(vW.xz*.31+11.),age=smoothstep(.3,.7,vn(vW.xz*.011+40.));
 {vec2 q=mat2(.8,-.6,.6,.8)*vMapUv*.731;vec3 t2=texture2D(map,q).rgb*diffuse;diffuseColor.rgb=mix(diffuseColor.rgb,t2,smoothstep(.35,.65,vn(vW.xz*.5+2.)));}
 diffuseColor.rgb*=mix(.86,1.24,age);
 vec2 w1=vW.xz+1.3*(vec2(vn(vW.xz*.6),vn(vW.xz*.6+9.))-.5);
 for(int k=0;k<2;k++){vec2 sz=k==0?vec2(9.3,6.1):vec2(5.7,13.),pc=(vW.xz+float(k)*37.+.05*vec2(vn(vW.xz*3.),vn(vW.xz*3.+7.)))/sz,pi_=floor(pc),pf=(fract(pc)-.5)*sz;float ph=h21(pi_+float(k)*5.);if(ph>.70){vec2 hs=sz*(.1+.3*vec2(fract(ph*37.),fract(ph*91.)));pf+=(vec2(fract(ph*53.),fract(ph*71.))-.5)*(sz-hs*2.)*.9;float d=max(abs(pf.x)-hs.x,abs(pf.y)-hs.y),aa=fwidth(d)+.004;
  float in_=1.-smoothstep(-aa,aa,d),sm=1.-smoothstep(.02,.03+aa,abs(d+.01));diffuseColor.rgb*=mix(1.,fract(ph*19.)<.6?.74:1.13,in_);diffuseColor.rgb*=1.-.5*sm*(.35+.65*fw);}}
 if(fw>.14){float ck=abs(vn(w1*.45)+.4*vn(w1*1.9+5.)-.68),zone=smoothstep(.48,.62,vn(vW.xz*.06+20.));float cr=(1.-smoothstep(.0,.008+.0016*dC*.3,ck))*zone*fw*smoothstep(.38,.56,vn(vW.xz*.8+50.))*.8;
 vec2 gc=(vW.xz+.16*vec2(vn(vW.xz*2.7),vn(vW.xz*2.7+5.)))*7.,gi=floor(gc);float al=smoothstep(.62,.8,vn(vW.xz*.16+60.))*smoothstep(.35,.6,vn(vW.xz*.9+7.))*exp(-dC*.07);if(al>.01){float m1=9.,m2=9.;for(int i=-1;i<2;i++)for(int j=-1;j<2;j++){vec2 g=vec2(i,j),o=vec2(h21(gi+g),h21(gi+g+31.));float d=length(g+o-fract(gc));if(d<m1){m2=m1;m1=d;}else if(d<m2)m2=d;}cr=max(cr,(1.-smoothstep(.02,.09+.004*dC,m2-m1))*al*.62);}
 diffuseColor.rgb*=1.-.6*cr;}
 float st=smoothstep(.66,.86,vn(vW.xz*.62+31.))*.2+smoothstep(.72,.8,vn(vW.xz*2.1+9.))*.13*fw;diffuseColor.rgb*=(.92+.18*n1)*(1.-st);diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.1,1.04,.93),smoothstep(.45,.8,n2_));
 {vec2 q=vW.xz*.9,i=floor(q);float h=h21(i+77.);if(h>.965){float d=length(fract(q)-.5-.3*(vec2(fract(h*131.),fract(h*57.))-.5));diffuseColor.rgb*=1.-.35*smoothstep(.34,.05,d+.12*vn(vW.xz*6.))*fw;}}}`,
SL=`{float fw=exp(-length(vW-cameraPosition)*.045),n1=vn(vW.xz*.06+3.);float st=smoothstep(.6,.85,vn(vW.xz*.55+41.))*.2+smoothstep(.66,.8,vn(vW.xz*1.9+9.))*.12;
 vec2 gc=vW.xz*2.6,gi=floor(gc);float gh=h21(gi),gum=gh<.84?0.:(1.-smoothstep(.035,.06,length(fract(gc)-.3-.4*vec2(fract(gh*13.),fract(gh*29.)))))*fw;
 diffuseColor.rgb*=(.84+.2*n1)*(1.-st)*(1.-.35*gum);diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.97,1.,.94),smoothstep(.5,.8,vn(vW.xz*.21)));}`,
SLAB=SL+`{vec2 q=vMapUv*4.;float row=floor(q.y);q.x+=mod(row,2.)<.5?.5:0.;vec2 id=vec2(floor(q.x),row),f=fract(q);float h=h21(id+.5),k=h21(id+7.5),far=exp(-length(vW-cameraPosition)*.02);
 diffuseColor.rgb*=.86+.26*h;if(k>.94)diffuseColor.rgb*=vec3(.74,.73,.72);else if(k<.07)diffuseColor.rgb*=vec3(1.16,1.13,1.06);
 if(far>.3){if(fract(h*17.)>.95){vec2 c=f-.5;float a=h*40.,d=abs(dot(c,vec2(cos(a),sin(a)))+.1*(vn(f*6.+h*50.)-.5));diffuseColor.rgb*=1.-.6*(1.-smoothstep(.004,.014+.0012*length(vW-cameraPosition),d))*far;}
 vec2 e=min(f,1.-f)*vec2(.625,.8);float j=min(e.x,e.y),gr=smoothstep(.5,.75,vn(vW.xz*.4+13.));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.055,.085,.022),gr*(1.-smoothstep(.006,.022+.03*vn(vW.xz*9.),j))*.75*far);}}`,
ST=SL+`{vec2 q=floor(vMapUv*17.);diffuseColor.rgb*=.9+.2*h21(q+.5);float gr=smoothstep(.55,.8,vn(vW.xz*.33+13.));diffuseColor.rgb*=mix(vec3(1.),vec3(.985,.99,1.03),.8);diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.72,.86,.5),gr*.6*(1.-smoothstep(.05,.16,diffuseColor.g)));/* moss only in the joints */}`;
// long clinker bricks in mixed shades, drawn here: l,w brick size in metres, j joint, then shades [share,r,g,b] (sRGB). Sizes and shades ESTIMATED from free photos
const KB=(l,w,j,...c)=>{let t=0;const v=a=>`vec3(${a.slice(1).map(x=>((x/255)**2.2).toFixed(4)).join()})`,m=[1,2,3].map(i=>c.reduce((s,a)=>s+a[0]*(a[i]/255)**2.2,0)),pick=c.slice(1).map((a,i)=>`t_=mix(t_,${v(a)},step(${(t+=c[i][0]).toFixed(3)},k));`).join('');
 return `{vec2 p=vec2(vW.x*.99765-vW.z*.0685,-vW.x*.0685-vW.z*.99765),q=p/vec2(${l},${w});float fy=fwidth(q.y),fx=fwidth(q.x),fq=max(fy,fx),ro=floor(q.y);q.x+=fract(ro*.5)+.34*h21(vec2(mod(ro,251.),3.5));vec2 id=mod(vec2(floor(q.x),ro),251.),f=fract(q);float k=h21(id+.5),near=1.-smoothstep(.45,1.3,fq);
 vec3 t_=${v(c[0])},mn=vec3(${m.map(x=>x.toFixed(4)).join()});${pick}t_*=.88+.24*h21(id+9.5);vec2 e=min(f,1.-f)*vec2(${l},${w});float g=min(e.x,e.y),jt=1.-smoothstep(${j}*.5,${j}*.5+.002+fy*${w}*.6,g);t_*=1.-.5*jt*(1.-smoothstep(.25,.9,fy));
 vec2 q2=p/vec2(${l}*3.,${w}*4.),i2=mod(floor(q2),251.);float n2=1.-smoothstep(.4,1.2,max(fwidth(q2.x),fwidth(q2.y)));vec3 far=mn*(1.+.2*(h21(i2+4.5)-.5)*n2);
 diffuseColor.rgb=mix(far,t_,near)*vColor.rgb*(.9+.16*a)*(1.-.16*smoothstep(.55,.85,vn(vW.xz*.55+41.)));}`};
// worn road paint: holes and grey where wheels have been
const PA=`{float w=vn(vW.xz*5.)*.42+vn(vW.xz*19.)*.3+vn(vW.xz*1.1+4.)*.5,f=exp(-length(vW-cameraPosition)*.03),k=1.-smoothstep(.36,.5,w);diffuseColor.rgb=mix(diffuseColor.rgb*(.74+.24*smoothstep(.4,.9,w)),vec3(.13,.13,.128),k*(.35+.45*f));}`;
export const M={};
export function make(){
  const g={rain:1};
  Object.assign(M,{
   brick:std('brick',[.95,.95],{wall:1,n:.9}),plaster:std('plaster',[2.4,2.4],{wall:1,n:.5}),wood:std('wood',[1.2,1.2],{n:.6,r:.8}),concrete:std('concrete',[2.4,2.4],{wall:1,r:.85,n:.6}),cladding:std('concrete',[3,3],{r:.55,m:.25,n:.15}),
   tile:std('tile',[1.6,1.98],{n:1.1,r:.82,macro:.22,rain:.5}),slate:std('slate',[2.4,2.1],{n:.7,r:.75,macro:.15,rain:.6}),felt:std('concrete',[1.8,1.8],{macro:.25,r:.95,rain:.6}),copper:std('concrete',[2,2],{r:.6,m:.15,macro:.2}),metalroof:std('concrete',[2,2],{r:.45,m:.4}),
   glassroof:std(null,0,{r:.08,m:.1,env:1.4}),metal:std(null,0,{r:.5,m:.35}),granite:std('concrete',[.8,.8],{r:.8,n:.8,macro:.18,rain:.8}),fabric:std(null,0,{r:.95}),steel:std(null,0,{r:.32,m:.85}),
   asphalt:std('asphalt',[2.2,2.2],{ground:AS,macro:.12,rain:1,r:.94,n:.8,c:0xd4d3d2}),asphalt2:std('asphalt',[2.2,2.2],{ground:AS,macro:.18,rain:1,r:.95,n:.8,c:0xe2e0dc}),cycle:std('asphalt',[1.6,1.6],{ground:AS,macro:.16,rain:1,r:.93,n:.6,c:0xd6d6da}),
   klgul:std(null,0,{c:0xb1987a,ground:KB('.29','.068','.006',[.36,186,160,126],[.28,174,146,114],[.2,196,172,140],[.11,152,116,90],[.05,128,98,80]),macro:.1,rain:1,r:.86}),
   klbland:std(null,0,{c:0xa07a5d,ground:KB('.29','.068','.006',[.3,172,124,92],[.24,146,94,74],[.22,194,156,113],[.12,116,76,64],[.12,204,176,136]),macro:.1,rain:1,r:.86}),
   klroed:std(null,0,{c:0x80605a,ground:KB('.24','.07','.006',[.34,126,86,79],[.26,108,74,70],[.2,142,98,86],[.12,118,92,86],[.08,154,116,100]),macro:.1,rain:1,r:.86}),
   klgraa:std(null,0,{c:0x7c7f82,ground:KB('.28','.14','.008',[.3,126,128,131],[.25,108,111,115],[.22,142,143,144],[.13,96,99,104],[.1,156,156,155]),macro:.12,rain:1,r:.88}),
   slab:std('slab',[2.5,3.2],{c:0xdedad2,ground:SLAB,macro:.2,rain:1,r:.88}),setts:std('setts',[1.55,1.55],{ground:ST,macro:.18,rain:1,r:.85,n:1.2}),cobble:std('cobble',[1.7,1.7],{macro:.2,rain:1,r:.85,n:1.3}),gravel:std('gravel',[1.2,1.2],{macro:.2,rain:.5,c:0xe8dcc4}),ballast:std('gravel',[1.5,1.5],{macro:.25,c:0xb8aaa0}),
   grass:std('grass',[2.6,2.6],{macro:.38,rain:.25,r:1,c:0xd6d8c6,ground:'diffuseColor.rgb=mix(diffuseColor.rgb,vec3(dot(diffuseColor.rgb,vec3(.3,.6,.1)))*vec3(.98,1.04,.7),.3);float s=vn(vW.xz*.021+3.),dq=length(vW-cameraPosition);diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.25,1.12,.8),smoothstep(.5,.85,a));diffuseColor.rgb*=mix(vec3(.8,.9,.82),vec3(1.16,1.07,.84),smoothstep(.28,.74,s*.7+b*.3));if(dq<26.){vec2 q=vW.xz*3.1,i=floor(q),f=fract(q)-.5;float h=h21(i),pa=smoothstep(.56,.74,vn(vW.xz*.09+11.));f+=(vec2(h21(i+3.),h21(i+7.))-.5)*.6;if(h<.2*pa){float w=smoothstep(.1,.055,length(f))*(1.-smoothstep(14.,26.,dq));diffuseColor.rgb=mix(diffuseColor.rgb,h21(i+1.)<.7?vec3(.72,.72,.66):vec3(.72,.55,.06),w);}}'}),
   litter:std('grass',[2.1,2.1],{macro:.45,rain:.3,r:1,c:0xb9a582,ground:'float s=vn(vW.xz*.16+5.),l=mix(vn(vW.xz*7.),.5,smoothstep(8.,40.,length(vW-cameraPosition))),g=mix(vn(vW.xz*1.3+2.),.5,smoothstep(50.,120.,length(vW-cameraPosition)));l=l*.7+g*.3;diffuseColor.rgb=mix(diffuseColor.rgb*vec3(.62,.72,.5),mix(vec3(.085,.062,.038),vec3(.19,.135,.08),l)*(.35+6.5*dot(diffuseColor.rgb,vec3(.33))),smoothstep(.4,.72,s*.75+b*.25));'}),soil:std('gravel',[1.6,1.6],{macro:.3,c:0x8a7258}),rubber:std('asphalt',[2,2],{c:0xc8795a,macro:.1,rain:.7}),
   hedge:std('hedge',[1.35,1.35],{n:1.3,r:.8,macro:.2,vert:s=>s.replace('#include <begin_vertex>',`#include <begin_vertex>
{vec3 q=(modelMatrix*vec4(position,1.)).xyz*2.1;transformed+=vec3(sin(q.x*1.7+q.z*2.3+q.y),sin(q.x*2.9+q.z*1.9)*.8,sin(q.z*2.1-q.x*1.3+q.y*1.7))*.045/length(modelMatrix[0].xyz);}`)}),paint:std(null,0,{r:.7,po:1,macro:.22,rain:.9,ground:PA}),
   frame:std(null,0,{r:.55}),
   // painted things that shine at night: warm lamps behind pale walls and along edges, and a pool lit from below
   lit:std(null,0,{r:.6,frag:f=>f.replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=diffuseColor.rgb*vec3(1.,.6,.1)*uNight*.62;')}),
   poollit:std(null,0,{r:.4,frag:f=>f.replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=diffuseColor.rgb*vec3(.12,1.,.72)*uNight*.85;')})});
  M.railglass=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.06,metalness:.1,transparent:true,opacity:.34,side:2});
  for(const k of['brick','plaster','concrete','wood','cladding']){const b=M[k],m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:b.roughness,map:b.map,normalMap:b.normalMap});M[k+'_w']=patch(m,{wall:1,win:1})}
  M.glass=patch(new THREE.MeshStandardMaterial({vertexColors:true,roughness:.06,metalness:.12,envMapIntensity:1.5}),{inst:1});
  M.fabric.side=2;
  // water
  const w=new THREE.MeshStandardMaterial({color:0x2c3a30,roughness:.09,metalness:0,envMapIntensity:1.2});
  M.water=patch(w,{water:1,frag:f=>f.replace('#include <normal_fragment_maps>',`{vec2 p=vW.xz;float t=uTime;float e=.06;
     #define WH(q) (vn(q*.9+vec2(t*.25,t*.12))+.55*vn(q*2.3-vec2(t*.3,-t*.2))+.25*vn(q*6.+t*.5)+uWet*.5*vn(q*11.+t*3.))
     float a=WH(p),b=WH(p+vec2(e,0.)),c=WH(p+vec2(0.,e));float am=.13/(1.+length(vW-cameraPosition)*.07);vec3 nw=normalize(vec3((a-b)*am,1.,(a-c)*am)*vec3(1.,e*6.,1.));normal=normalize((viewMatrix*vec4(nw,0.)).xyz);}`)});
  return M}
export const patchMat=patch;
// gives every other lit material in the scene (people, cars, bikes, benches) the same street lamp light
export function lampAll(S){const done=new Set();S.traverse(o=>{for(const m of o.isMesh?[].concat(o.material):[]){if(!m.isMeshStandardMaterial||m.userData.lamp||done.has(m))continue;done.add(m);m.userData.lamp=1;const f=m.onBeforeCompile,k=m.customProgramCacheKey.bind(m);
  m.onBeforeCompile=(s,r)=>{f&&f.call(m,s,r);if(s.fragmentShader.includes('uLamp'))return;s.uniforms.uLamp=U.lamp;s.uniforms.uLampE=U.lampE;s.uniforms.uNightL=U.night;giU(s);
    s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vLw;').replace('#include <project_vertex>','#include <project_vertex>\n{vec4 lq=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nlq=instanceMatrix*lq;\n#endif\nvLw=(modelMatrix*lq).xyz;}');
    s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vLw;uniform vec4 uLampE;uniform sampler2D uLamp;uniform float uNightL;'+giD).replace('#include <lights_fragment_maps>',giC('vLw')).replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\nif(uNightL>.01){vec2 l=texture2D(uLamp,(vLw.xz+uLampE.xy)*uLampE.zw).rg;float up=.55+.45*dot(normalize(vNormal),normalize((viewMatrix*vec4(0.,1.,0.,0.)).xyz));totalEmissiveRadiance+=diffuseColor.rgb*vec3(1.,.70,.40)*l.r*uNightL*.62*up*exp(-max(0.,vLw.y-l.g-4.2)*.32);}')};
  const src=f?String(f).length:0;m.customProgramCacheKey=()=>k()+'|lamp'+src;m.needsUpdate=true}})}
