// Overlay for the helicopter: how much of every house is real data, how detailed it is modelled and what is still to be researched.
import * as THREE from 'three';
import {gz} from './world.js';
const MODES=[['r','Rigtige data'],['d','Detaljegrad'],['p','Mangler at undersøge']];
const ramp=v=>{const s=[[20,0xc8412f],[40,0xe0802c],[60,0xe6c235],[80,0x7fb544],[100,0x2f8f57]];let i=0;while(i<3&&v>s[i+1][0])i++;const a=new THREE.Color(s[i][1]),b=new THREE.Color(s[i+1][1]);return a.lerp(b,Math.max(0,Math.min(1,(v-s[i][0])/(s[i+1][0]-s[i][0]))))};
const PIC=[0xc8412f,0x2f8f57,0xe6c235],NAMES={outline:'Omrids',floors:'Etager og højde',roof:'Tag',wall:'Vægge',year:'Byggeår',colour:'Farver',front:'Vinduer og døre'};
export class Cover{
  constructor(scene,say){this.s=scene;this.say=say;this.on=false;this.mode=0;this.el=document.querySelector('#cover');this.lb=document.querySelector('#clabels');this.pool=[];this.v=new THREE.Vector3()}
  async load(){if(this.D||this.w)return;this.w=1;try{this.D=JSON.parse(new TextDecoder().decode(await gz('data/coverage.glz')))}catch(e){this.w=0;this.on=false;this.say('Datakortet kunne ikke hentes.');return}
    const P=[],I=[],O=[];for(const b of this.D.b){const q=b[4],n=q.length/2,o=P.length/3,c=[];for(let i=0;i<n;i++){c.push(new THREE.Vector2(q[i*2],q[i*2+1]));P.push(q[i*2],b[3],q[i*2+1])}for(const f of THREE.ShapeUtils.triangulateShape(c,[]))I.push(o+f[0],o+f[1],o+f[2]);O.push(n)}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setAttribute('color',new THREE.BufferAttribute(new Float32Array(P.length),3));g.setIndex(I);this.O=O;
    this.m=new THREE.Mesh(g,new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide,transparent:true,opacity:.86,toneMapped:false,fog:false}));this.m.visible=false;this.m.frustumCulled=false;this.s.add(this.m);this.paint();this.panel()}
  paint(){const k=this.mode,a=this.m.geometry.attributes.color;let o=0;this.D.b.forEach((b,i)=>{const c=k==2?new THREE.Color(PIC[b[2]]):ramp(b[k]);for(let j=0;j<this.O[i];j++)a.setXYZ(o++,c.r,c.g,c.b)});a.needsUpdate=true}
  val(s){return this.mode==0?s.r:this.mode==1?s.d:Math.round(100*(s.n-(s.q?s.n:s.p))/s.n)}
  panel(s){const T=this.D.total,q=s||{s:'Hele kortet',n:T.n,r:T.r,d:T.d,p:T.p,left:T.n-T.q},left=q.left??(q.q?0:q.n-q.p),bar=(t,v)=>`<div class=cb><span>${t}</span><b>${v} %</b><i><u style="width:${v}%;background:#${ramp(v).getHexString()}"></u></i></div>`;
    const h=`<div class=ct>${MODES.map((m,i)=>`<button data-c=${i} class="${i==this.mode?'on':''}">${m[1]}</button>`).join('')}</div><h3>${q.s}</h3>${bar('Rigtige data',q.r)}${bar('Detaljegrad',q.d)}<p>${q.n} huse. ${q.p} passer til et billede. ${left} mangler at blive undersøgt.</p>${s?`<p class=cf>${this.D.facts.map((f,i)=>`${NAMES[f]} ${s.k[i]} %`).join(' · ')}</p>`:'<p class=cf>Peg kameraet mod en vej for at se dens tal.</p>'}<p class=cl>${this.mode==2?'<i style="background:#c8412f"></i>ikke undersøgt <i style="background:#e6c235"></i>undersøgt, intet billede <i style="background:#2f8f57"></i>passer til billede':'<i style="background:#c8412f"></i>lidt <i style="background:#e6c235"></i>noget <i style="background:#2f8f57"></i>meget'}</p>`;
    if(h!=this.h){this.h=h;this.el.innerHTML=h;this.el.querySelectorAll('[data-c]').forEach(b=>b.onclick=()=>{this.mode=+b.dataset.c;this.paint();this.panel(this.cur);b.blur()})}}
  toggle(){this.on=!this.on;if(this.on)this.load();return this.on}
  update(cam,heli,alt){const d=cam.getWorldDirection(this.v),ok=this.on&&heli&&alt>20&&d.y<-.12&&!!this.m;if(this.m)this.m.visible=ok;this.el.hidden=this.lb.hidden=!ok;this.show=ok;if(!ok)return;
    if((this.f=(this.f|0)+1)%2)return;const L=[],w=innerWidth,h=innerHeight,p=new THREE.Vector3();let best=null,bd=1e9;
    for(const s of this.D.streets)for(const a of s.at){const r=Math.hypot(a[0]-cam.position.x,a[2]-cam.position.z);if(r>1500)continue;p.set(a[0],a[1]+14,a[2]).project(cam);if(p.z>1||Math.abs(p.x)>.97||Math.abs(p.y)>.93)continue;const c=Math.hypot(p.x,p.y*.8),sx=(p.x+1)/2*w,sy=(1-p.y)/2*h;if(w>700&&(sx<400&&sy>130&&sy<520||sx<250&&sy>h-240||sy<70||sy>h-95&&Math.abs(sx-w/2)<230))continue;if(c<bd){bd=c;best=s}L.push([c*600+r*.5-Math.min(s.n,60)*3,s,sx,sy])}
    L.sort((a,b)=>a[0]-b[0]);const K=[];for(const l of L){if(K.length>=26)break;if(K.every(k=>Math.abs(k[2]-l[2])>60+4.2*(k[1].s.length+l[1].s.length)||Math.abs(k[3]-l[3])>36))K.push(l)}
    while(this.pool.length<K.length){const e=document.createElement('div');this.lb.append(e);this.pool.push(e)}
    this.pool.forEach((e,i)=>{const k=K[i];e.hidden=!k;if(!k)return;const v=this.val(k[1]),t=k[1].s+'|'+v+'|'+this.mode;if(e.t!=t){e.t=t;e.innerHTML=`${k[1].s}<b style="color:#${(this.mode==2?ramp(100-v*.8):ramp(v)).getHexString()}">${v} %</b>`}e.style.transform=`translate(${k[2].toFixed(1)}px,${k[3].toFixed(1)}px) translate(-50%,-50%)`;e.className=k[1]==best?'on':''});
    if(best!=this.cur){this.cur=best;this.panel(best)}}
}
