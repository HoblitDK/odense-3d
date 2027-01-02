// What is new in this version and the tours, from news.json; tour.js is loaded when a tour starts
const SP={bike:3.6,walk:1.3,car:7.5,heli:14},TUR={cykel:'bike',gang:'walk',bil:'car',helikopter:'heli',aften:'aften',pkaelder:'pkaelder',byen:'byen'};
export class News{
  constructor(tur,ld){this.ld=ld;this.kind=TUR[tur]||null;this.data=fetch('news.json').then(r=>r.ok?r.json():null).catch(()=>null).then(d=>{this.d=d;const s=d&&this.kind&&this.tour(this.kind)?.S[0];if(s&&ld.px===undefined)ld.plan(s.x,-s.n);return d});
    addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey||/^(INPUT|TEXTAREA)$/.test(e.target.tagName))return;if(this.t?.on&&!e.repeat&&this.t.key(e.key.toLowerCase())){e.stopImmediatePropagation();e.preventDefault()}},true)}
  tour(k){const t=this.d?.tours?.[k];return t&&{v:t.vehicle,n:t.name,S:t.stops}}
  min(k){const{S,v}=this.tour(k);let t=0;S.forEach((s,i)=>{if(i)t+=Math.hypot(s.x-S[i-1].x,s.n-S[i-1].n)*1.15/SP[v]});return Math.max(1,Math.round(t/60))}
  list(){return Object.keys(this.d?.tours||{}).map(k=>({k,...this.tour(k)})).filter(t=>t.S?.length>1).map(t=>({...t,m:this.min(t.k)}))}
  // with a tour chosen the map is loaded first where it starts
  async first(bike){const w=this.ld.go?.want,k=w?.startsWith?.('tur:')?w.slice(4):this.kind,s=k&&(await this.data,this.tour(k))?.S[0];if(s)bike.place(s.x,-s.n,0);else this.kind=null}
  ready(G){this.G=G;if(this.kind&&!this.ld.go)this.start(this.kind,true)}
  async start(k,auto){if(this.busy)return;this.busy=1;const G=this.G;try{const{Tour}=await import('./tour.js');this.stop();if(!G.ready)G.go();else G.enter();this.t=new Tour(G,this.tour(k).v,auto,this.tour(k).S,()=>G.say('Turen er slut. Fortsæt selv herfra.',4000))}catch(e){console.error(e);G.say('Turen kunne ikke starte.')}this.busy=0}
  stop(){if(this.t?.on)this.t.stop()}
}
