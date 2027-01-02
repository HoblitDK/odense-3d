// What is new in this version, and the door to the tours: fills the start screen from news.json and loads tour.js when a tour starts
import {PHONE,STEP} from './phone.js';
const V={bike:['Cykel','Kør selv'],walk:['Gå','Gå selv'],car:['Bil','Kør selv'],heli:['Helikopter','Flyv selv']},SP={bike:3.6,walk:1.3,car:7.5,heli:14},TUR={cykel:'bike',gang:'walk',bil:'car',helikopter:'heli',aften:'aften',pkaelder:'pkaelder'};
const esc=s=>String(s).replace(/[&<>"]/g,c=>`&#${c.charCodeAt(0)};`),$=s=>document.querySelector(s);
const date=d=>`<time datetime="${esc(d.date)}">${new Date(d.date+'T12:00').toLocaleDateString('da-DK',{day:'numeric',month:'long',year:'numeric'})}</time>`,ver=d=>`<b>Version ${esc(d.version)}${PHONE?', telefon '+(STEP+1):''}</b> ${date(d)}`,list=d=>`<ul>${d.news.slice(0,6).map(t=>`<li>${esc(t)}</li>`).join('')}</ul>`;
export class News{
  constructor(tur,ld){this.ld=ld;this.kind=TUR[tur]||null;this.ok=false;this.data=fetch('news.json').then(r=>r.ok?r.json():null).catch(()=>null).then(d=>{this.d=d;if(d){this.show();const s=this.tour(this.kind||d.featured||'bike')?.S[0];if(s&&ld.px===undefined)ld.plan(s.x,-s.n);this.place(ld.veh)}return d});
    addEventListener('click',e=>{const b=e.target.closest?.('[data-tur]');if(!b)return;b.blur();const k=b.dataset.tur,a=b.dataset.auto=='1';if(this.ok)this.start(k,a);else{this.kind=null;ld.choose(()=>`${a?'automatisk tur':'rundtur, hvor du selv styrer'}, ${this.tour(k).n.toLowerCase()}`,()=>this.start(k,a),'tur:'+k);b.setAttribute('aria-pressed',true)}});
    addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey)return;const k=e.key.toLowerCase();if(k=='escape'&&!$('#tend').hidden){this.close();e.stopImmediatePropagation();return}if(this.t?.on&&!e.repeat&&this.t.key(k)){e.stopImmediatePropagation();e.preventDefault()}},true)}
  // a tour is a list of stops, or {vehicle, name, stops}
  tour(k){const t=this.d?.tours?.[k];return t&&(Array.isArray(t)?{v:k,n:V[k]?.[0]||k,S:t}:{v:t.vehicle,n:t.name,S:t.stops})}
  // where the map opens: the first stop of the featured tour. A car starts where its own tour does, since it may not drive in a walking street
  place(v){const d=this.d,s=d&&v=='car'&&d.tours.car&&this.tour('car').S[0];if(!s){$('#here').textContent='Start her: Domkirken';return{t:'Domkirken',p:[948,112],a:0}}$('#here').textContent='Start her: '+s.title;return{t:s.title,p:[s.x,-s.n],h:Math.atan2(s.look[1]-s.n,s.look[0]-s.x),snap:false}}
  async spot(v){await this.data;return this.place(v)}
  min(k){const{S,v}=this.tour(k);let t=0;S.forEach((s,i)=>{if(i)t+=Math.hypot(s.x-S[i-1].x,s.n-S[i-1].n)*1.15/SP[v]});return Math.max(1,Math.round(t/60))}
  list(){return Object.keys(this.d?.tours||{}).map(k=>[k,this.tour(k)]).filter(q=>q[1].S?.length>1&&V[q[1].v]).map(([k,t])=>`<li><div><b>${esc(t.n)}</b><span>${t.S.length} steder, ca. ${this.min(k)} min.</span></div><button data-tur="${k}" data-auto="1" class="pri">Automatisk tur</button><button data-tur="${k}" data-auto="0">${V[t.v][1]}</button></li>`).join('')}
  show(){const d=this.d,n=$('#news');n.innerHTML=`<details class="nw"${matchMedia('(max-width:700px)').matches?'':' open'}><summary><h2>Nyt i denne version</h2></summary>${list(d)}</details>${d.history?.length?`<details><summary>Tidligere versioner</summary>${d.history.map(h=>`<p>${ver(h)}</p>`+list(h)).join('')}</details>`:''}`;n.hidden=false;$('#ver').innerHTML=ver(d);$('#tours').innerHTML=this.list();document.querySelectorAll('#tours button').forEach(b=>b.setAttribute('aria-pressed',false));$('#tbtn').hidden=false}
  // with ?tur= the map is loaded first where the tour starts
  async first(bike){const w=this.ld.go?.want;if(w?.startsWith?.('tur:')){const s=this.tour(w.slice(4)).S[0];bike.place(s.x,-s.n,0);return}const d=this.kind&&await this.data,s=d&&this.tour(this.kind)?.S[0];if(s)bike.place(s.x,-s.n,0);else this.kind=null}
  ready(G){this.G=G;this.ok=true;if(this.kind&&!this.ld.go)this.start(this.kind,true)}
  async start(k,auto){if(this.busy)return;this.busy=1;const G=this.G;try{const{Tour}=await import('./tour.js');this.stop();this.close();if(!G.ready)G.go();this.t=new Tour(G,this.tour(k).v,auto,this.tour(k).S,()=>this.panel('Turen er slut'))}catch(e){console.error(e);G.say('Turen kunne ikke starte.')}this.busy=0}
  stop(){if(this.t?.on)this.t.stop()}
  panel(t='Rundture'){const p=$('#tend');if(!p.hidden){this.close();return}if(!this.d)return;this.stop();p.innerHTML=`<h2>${t}</h2><p>Vælg en rundtur, eller fortsæt frit herfra.</p><ol class="tours">${this.list()}</ol><button class="pri free">Fortsæt frit herfra</button>`;p.hidden=false;$('#hud').classList.add('ask');p.querySelector('.free').onclick=()=>this.close()}
  close(){$('#tend').hidden=true;$('#hud').classList.remove('ask')}
}
