// The spectators in the stands (data/crowd.json, tools/crowd.py). One small body per taken seat, drawn in blocks; the graphics card makes them sit, stand up, jump and wave.
// They follow the match: half rise when a shot is on its way, all stand and cheer after a goal, and now and then a wave runs round the ground.
import * as THREE from 'three';
import {rod,ell,merge} from './models.js';
const H=Math.hypot,STAD=67254572;
const rng=s=>()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
// part colours carry the kind: red = shirt, green = trousers, blue = skin, white = hair, yellow = scarf
const SH=0xff0000,TR=0x00ff00,SK=0x0000ff,HR=0xffffff,SC=0xffff00;
// body in metres, seat pan at .43, facing +z. pose 0 sits, 1 stands, 2 stands with the arms up
function body(p,lo){const s=p==0,y=s?.5:.93,z=s?0:.3,n=lo?3:5,G=[],sh=y+.5,zt=z+(s?-.06:0);
  G.push(rod([0,y-.04,zt+(s?.04:0)],[0,sh-.06,zt],.165,SH,lo?4:7),rod([0,sh-.07,zt],[0,sh+.07,zt],.1,SH,lo?3:6));
  G.push(ell(.088,.115,.1,0,sh+.19,zt+.03,SK,lo?4:7),ell(.1,.1,.115,0,sh+.25,zt-.005,HR,lo?4:7));
  for(const e of[-1,1]){const k=s?[e*.1,.47,.42]:[e*.1,.48,z+.02],f=[e*.11,s?.06:.05,s?.45:z];G.push(rod([e*.09,y,zt+.03],k,.078,TR,n),rod(k,f,.058,TR,n));
    const a=[e*.19,sh-.04,zt],b=p==2?[e*.27,sh+.2,zt+.08]:s?[e*.24,sh-.3,zt+.1]:[e*.25,sh-.32,zt+.02],c=p==2?[e*.2,sh+.48,zt+.12]:s?[e*.1,sh-.38,zt+.36]:[e*.1,sh-.16,zt+.28];G.push(rod(a,b,.052,SH,n));if(!lo)G.push(rod(b,c,.042,SH,n));G.push(ell(.045,.05,.045,...c,SK,lo?3:5))}
  if(!lo)G.push(rod([0,sh+.02,zt+.03],[0,sh+.085,zt+.03],.115,SC,7));
  return merge(G)}
function geo(lo){const g=body(0,lo);for(const[n,p]of[['ps',1],['pu',2]]){const b=body(p,lo);g.setAttribute(n,b.attributes.position)}return g}
export class Crowd{
  constructor(G){this.G=G;this.B=[];this.g=new THREE.Group();this.g.name='crowd';G.S.add(this.g);this.lv=0;this.t=0;this.wv=-9;this.next=40;this.U={uT:{value:0},uL:{value:0},uW:{value:-9},uN:{value:0}}}
  async load(){const r=await fetch('data/crowd.json');if(!r.ok)throw Error('crowd '+r.status);const D=await r.json(),hi=geo(0),lo=geo(1),U=this.U,
    m=new THREE.MeshStandardMaterial({roughness:.85,vertexColors:true});m.onBeforeCompile=s=>{Object.assign(s.uniforms,U);
      s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>
attribute vec3 ps,pu;attribute vec4 who,wear;uniform float uT,uL,uW,uN;varying float vKeep;`)
      .replace('#include <begin_vertex>',`float q_=who.x,rise=smoothstep(0.,.14,uL*1.16-q_);float wv=1.-smoothstep(.05,.32,abs(mod(who.w-uW+3.14159,6.28318)-3.14159));if(uW<-8.)wv=0.;rise=max(rise,wv*step(.12,fract(q_*9.7)));
float arm=max(step(.3,fract(q_*13.))*smoothstep(.55,.9,uL)*rise,wv);vec3 transformed=mix(mix(position,ps,rise),pu,arm*(.85+.15*sin(uT*9.+q_*50.)));
transformed.y+=abs(sin(uT*7.5+q_*40.))*.1*rise*smoothstep(.7,1.,uL);transformed.x+=sin(uT*(.5+q_)+q_*30.)*.02*transformed.y;transformed.z+=(1.-rise)*max(0.,sin(uT*.21+q_*60.)-.6)*.22*max(0.,transformed.y-.45);transformed*=who.y;`)
      .replace('#include <color_vertex>',`#include <color_vertex>
{vec3 k=color;float r_=fract(who.z*7.13);vec3 skin=mix(vec3(.74,.5,.38),vec3(.3,.17,.1),smoothstep(.86,1.,r_)),hair=mix(vec3(.05,.035,.025),vec3(.42,.28,.13),fract(who.z*3.7)),tr=mix(vec3(.03,.04,.075),vec3(.12,.12,.13),fract(who.z*5.3)),sc=fract(who.z*11.)<.3?vec3(.03,.1,.42):wear.rgb;
if(fract(who.z*17.)<.06)hair=vec3(.5,.48,.45);if(fract(who.z*19.)<.22)hair=vec3(.02,.07,.3);vColor.rgb=k.r>.5&&k.g>.5&&k.b>.5?hair:k.r>.5&&k.g>.5?sc:k.r>.5?wear.rgb:k.g>.5?tr:skin;}`)};
    m.customProgramCacheKey=()=>'crowd';this.m=m;
    const M=new THREE.Matrix4,X=new THREE.Vector3,Y=new THREE.Vector3(0,1,0),Z=new THREE.Vector3,C=new THREE.Color;
    D.forEach((s,si)=>{const r=rng(si*71+5),bw=s.L/s.nb,fx=-s.q[0],fz=s.q[1];Z.set(fx,0,fz);X.crossVectors(Y,Z);// facing the pitch
      const full=s.g==STAD?(s.R.length<13?.78:.7):.16;
      for(let b=0;b<s.nb;b++){const P=[],W=[],K=[];let sx=0,sy=0,sz=0;const home=s.g!=STAD||!(si==1&&b>s.nb-3),grp=r()*9;// one corner for the guests
        s.R.forEach(([t,h],j)=>{let run=0;for(let i=0;i<s.ns;i++){if(run<=0)run=(r()<full?1:-1)*(1+r()*4|0),run=run>0?run:-(1+r()*2|0);if(run<0){run++;if(run<0||r()<.5)continue;}run--;if(r()>full+.22)continue;
          const x=-s.L/2+bw*b+bw/2+(i-(s.ns-1)/2)*.5,ex=s.o[0]+s.d[0]*x+s.q[0]*t,n=s.o[1]+s.d[1]*x+s.q[1]*t;P.push([ex,h,-n]);sx+=ex;sy+=h;sz-=n;
          const q=r(),a=Math.atan2(-n- -87.01,ex+1495.78);W.push(q,.9+r()*.13,r(),a);
          const u=r();C.set(s.g!=STAD?[0x2f6fb0,0xc43c34,0xe8e6e0,0x3c4046,0x4f8a5b,0xe0b03a][u*6|0]:!home?[0xb02a2e,0xf0efec,0x8f2024,0x2a2c30][u*4|0]:u<.42?0x1f4f9e:u<.6?0xf1f1ee:u<.74?0x1c2434:[0x4a4f56,0x7a1f26,0x8d8a80,0x2f4a3a,0xc9c4b6,0x202226][(u-.74)/.26*6|0]);C.multiplyScalar(.6+r()*.5);K.push(C.r,C.g,C.b,1)}});
        const N=P.length;if(!N)continue;const c=new THREE.Vector3(sx/N,sy/N,sz/N),A=new Float32Array(N*16);P.forEach((p,i)=>{M.makeBasis(X,Y,Z).setPosition(p[0]-c.x,p[1]-c.y,p[2]-c.z).toArray(A,i*16)});
        const iw=new THREE.InstancedBufferAttribute(new Float32Array(W),4),ik=new THREE.InstancedBufferAttribute(new Float32Array(K),4),im=new THREE.InstancedBufferAttribute(A,16),R=Math.max(...P.map(p=>H(p[0]-c.x,p[1]-c.y,p[2]-c.z)))+2;
        const mk=g0=>{const g=g0.clone();g.setAttribute('who',iw);g.setAttribute('wear',ik);const o=new THREE.InstancedMesh(g,m,N);o.instanceMatrix=im;o.position.copy(c);o.boundingSphere=new THREE.Sphere(new THREE.Vector3,R);o.receiveShadow=true;o.visible=false;this.g.add(o);return o};
        this.B.push({c,R,hi:mk(hi),lo:mk(lo),g:s.g,n:N})}});
    this.n=this.B.reduce((a,b)=>a+b.n,0);return this}
  // noise of many voices: a murmur, and a roar when something happens
  sound(d){const s=this.G.snd;if(!s?.c)return;if(!this.au){const mk=(f,q)=>{const a=s.c.createBufferSource(),F=s.c.createBiquadFilter(),g=s.c.createGain();a.buffer=s.nb;a.loop=true;a.playbackRate.value=.7+Math.random()*.3;F.type='bandpass';F.frequency.value=f;F.Q.value=q;g.gain.value=0;a.connect(F).connect(g).connect(s.m);a.start();return g};this.au=[mk(480,.9),mk(820,.8),mk(1500,1.2)]}
    const k=s.on&&this.show?Math.max(0,1-d/420)**2*(this.G.ga?.deep?0:1):0,l=this.lv,w=.85+.15*Math.sin(this.t*1.7)*Math.sin(this.t*.63);[.075+.16*l,.03+.2*l,.006+.09*l].forEach((v,i)=>s.set(this.au[i].gain,k*v*w,.25))}
  update(dt){if(!this.B.length)return;const p=this.G.cam.position,d=H(p.x+1495.78,p.z+87.01),sp=this.G.sport,U=this.U;
    if(d>1500){if(this.g.visible)this.g.visible=false,this.show=0,this.sound(d);return}this.g.visible=true;this.t+=dt;U.uT.value=this.t%600;
    const f=sp?.on.find(o=>o.g.id==STAD),on=sp?.want&&sp.D?.some(g=>g.id==STAD&&sp.want(g));this.show=!!(f||on);
    const goal=f?.party&&f.rest>0,sh=f?.shot,to=goal?1:sh?.46:.03+.03*Math.sin(this.t*.3);this.lv+=(to-this.lv)*Math.min(1,dt*(to>this.lv?4.5:.7));U.uL.value=this.lv;
    if(this.show&&!goal&&!sh&&(this.next-=dt)<0){this.next=70+Math.random()*60;this.wv=-Math.PI-.4;this.turns=2}if(this.wv>-8){this.wv+=dt*.95;if(this.wv>Math.PI+.4){if(--this.turns>0)this.wv-=2*Math.PI;else this.wv=-9}}U.uW.value=this.wv;
    for(const b of this.B){const v=b.g?this.show:!!sp,D=b.c.distanceTo(p)-b.R;b.hi.visible=v&&D<34;b.lo.visible=v&&D>=34&&D<(b.g?900:350)}
    this.sound(d)}
}
