// The loading screen: real steps, real bytes, and a small map where the squares light up as they arrive.
// The map page calls step/part/meta/ready; everything else is read from the browser's own list of finished downloads and from the world's tiles.
import {PHONE,STEP} from './phone.js';
import {MAP,MX,MZ,MW,MH} from './places.js';
const $=s=>document.querySelector(s),STEPS=['Bykort og terræn','Træer og gadeudstyr','Gader og huse omkring dig','Mennesker og trafik','Lys og farver'],base=new URL('.',location.href).href,MB=b=>(b/1e6).toLocaleString('da-DK',{maximumFractionDigits:0});
const live=new Map,BIG=/data\/(world|height|class)\.glz|data\/windows\.glb|people\.glz/;
// the few large files are counted while they arrive; all others when they are finished
{const f=window.fetch.bind(window);window.fetch=async(u,o)=>{const r=await f(u,o);if(!BIG.test(u)||!r.ok||!r.body)return r;const q={n:0};live.set(new URL(u,location.href).href.slice(base.length),q);return new Response(r.body.pipeThrough(new TransformStream({transform(c,k){q.n+=c.byteLength;k.enqueue(c)}})),{status:r.status,headers:r.headers})}}
export class Load{
  constructor(){this.i=-1;this.k=0;this.got=new Map;this.done=false;this.t0=performance.now();this.seen=this.t0;this.last=0;this.go=null;this.veh='bike';this.H=[];
    try{new PerformanceObserver(l=>{for(const e of l.getEntries())if(e.name.startsWith(base)&&e.encodedBodySize)this.got.set(e.name.slice(base.length).split('?')[0],e.encodedBodySize)}).observe({type:'resource',buffered:true})}catch(e){}
    fetch('sizes.json').then(r=>r.ok?r.json():null).then(z=>{this.z=z;this.plan()}).catch(()=>{});
    $('#again').onclick=()=>this.retry?this.retry():location.reload();this.iv=setInterval(()=>this.tick(),160)}
  say(t){const s=$('#stat');if(s.textContent!=t)s.textContent=t}
  // what is needed before the start: fixed files, the full squares close by and the simple ones a little further out
  plan(x=this.px,z=this.pz){if(x===undefined)return;this.px=x;this.pz=z;const Z=this.z;if(!Z)return;const N=this.need=new Map(Object.entries(Z.fixed));for(const k in Z.tiles){const[i,j]=k.split('_').map(Number),d=Math.hypot(Z.x0+(i+.5)*Z.tile-x,-(Z.n0+(j+.5)*Z.tile)-z);if(d<270)N.set(`data/tiles/${k}.glz`,Z.tiles[k][0]);if(d<620)N.set(`data/tiles/${k}.lod.glz`,Z.tiles[k][1])}}
  // bytes fetched and bytes needed; a finished file counts with the size it really had on the wire
  bytes(){let n=0,all=0;if(!this.need){for(const v of this.got.values())n+=v;for(const[u,q]of live)if(!this.got.has(u))n+=q.n;return[n,0]}for(const[u,v]of this.need){const g=this.got.get(u);if(g){n+=g;all+=g}else{const q=live.get(u)?.n||0;n+=Math.min(q,v);all+=v}}return[n,all]}
  step(i){this.i=i;this.k=0;if(i==2)this.pics();if(i<STEPS.length&&!this.bad)this.line();this.draw()}
  part(k){this.k=k}
  line(){if(!this.bad)this.say(this.done?'':STEPS[this.i]?STEPS[this.i]+(this.i==2?' hentes':' gøres klar'):'');this.on?.()}
  // share of the work: four fifths for what is fetched, one fifth for building it up
  get pct(){if(this.done)return 100;const[n,a]=this.bytes(),W=[2,2,8,5,3];let p=0;for(let j=0;j<this.i&&j<5;j++)p+=W[j];p+=(W[this.i]||0)*Math.min(1,this.k);return Math.min(99,(a?n/a*80:0)+p)}
  draw(){const p=this.pct,[n,a]=this.bytes(),P=Math.floor(p),now=performance.now(),s=Math.floor(((this.done?this.t1:now)-this.t0+this.t0)/1000);{const r=$('#ring');r.setAttribute('aria-valuenow',P);r.querySelector('circle+circle').style.strokeDashoffset=100-p;$('#begin i').style.width=p+'%';$('#mb').textContent=this.done?'':a?`${MB(n)} af ${MB(a)} MB`:`${MB(n)} MB hentet`}this.on?.();
    if(this.done){$('#time').textContent='';return}
    // time left from the speed of the last seconds; the shown number runs down by itself and is only pulled gently towards a new estimate
    const H=this.H;H.push([now,p]);while(H.length>2&&now-H[0][0]>5000)H.shift();const dt=(now-(this.lt||now))/1000;this.lt=now;const sp=(p-H[0][1])/((now-H[0][0])/1000||1);let t='';if(now-this.t0>2200&&p>5&&a&&sp>.15&&now-this.seen<5000){const e=(100-p)/sp;this.eta=this.eta===undefined?e:Math.max(0,this.eta-dt);this.eta+=(e-this.eta)*Math.min(1,dt*.35);const q=this.eta,r=q<12?Math.ceil(q):q<60?Math.round(q/5)*5:0;if(this.er===undefined||r<this.er||r>this.er+(q<12?2:6))this.er=r;t=q<1.5?', næsten klar':q<60?`, ca. ${this.er} sek. tilbage`:`, ca. ${Math.round(q/60)} min. tilbage`}else if(now-this.seen>5000)this.eta=this.er=undefined;$('#time').textContent=s+' sek.'+t}
  tick(){const n=performance.now(),[b,a]=this.bytes();if(b!=this.last||this.k!=this.lk||this.i!=this.li){this.last=b;this.lk=this.k;this.li=this.i;this.seen=n}if(!this.done){this.draw();if(!this.bad){const w=n-this.seen,net=!a||b<a*.995;if(!navigator.onLine)this.note('Der er ingen forbindelse til nettet.',1);else if(net&&w>20000)this.note('Nettet svarer ikke. Prøv igen, eller vent lidt endnu.',1);else if(net&&(w>7000||n-this.t0>9000&&b/(n-this.t0)<700))this.note('Nettet er langsomt lige nu, så det tager lidt længere.',0);else if(w<1000&&this.noted==1)this.note('',0)}}this.map();this.rest()}
  note(t,btn){if(t==this.nt)return;this.nt=t;this.noted=btn;$('#slow').textContent=t;$('#again').hidden=!btn}
  // ---- pictures from the map behind the text: the first is in the page, the others come when the heavy files are through
  pics(){if(this.pc||matchMedia('(prefers-reduced-motion:reduce)').matches)return;this.pc=1;const B=$('#pics picture').parentNode,m=matchMedia('(max-aspect-ratio:1/1)').matches?'m':'p';for(const k of[2,3]){const i=new Image;i.alt='';i.fetchPriority='low';i.decoding='async';i.src=`start/${m}${k}.webp`;i.onload=()=>B.append(i)}let n=0;this.pi=setInterval(()=>{const L=[...B.querySelectorAll('img')];if(L.length<2||document.hidden)return;n=(n+1)%L.length;L.forEach((e,j)=>e.classList.toggle('on',j==n))},6000)}
  // ---- what goes wrong
  // waits for the button; also tries again by itself every ten seconds
  ask(t,self){this.bad=true;this.say(t);$('#again').hidden=false;return new Promise(r=>{let w;this.retry=()=>{clearTimeout(w);this.retry=null;this.bad=false;this.seen=performance.now();$('#again').hidden=true;this.line();r()};if(self)w=setTimeout(()=>this.retry?.(),10000)})}
  async try(f){for(;;)try{return await f()}catch(e){console.error(e);await this.ask('Kortet kunne ikke hentes. Se efter, om du har forbindelse til nettet.',1)}}
  async again(L,f){for(let t=0;L.length;t++){if(t>2)await this.ask(`${L.length} ${L.length==1?'stykke':'stykker'} af byen kunne ikke hentes.`,1);else await new Promise(r=>setTimeout(r,[500,1500,3000][t]));const q=L.splice(0);await Promise.all(q.map(k=>f(k).catch(e=>{console.error(k,e);L.push(k)})))}}
  fatal(e){clearInterval(this.iv);this.ask('Siden kunne ikke starte. '+(/fetch|\d{3}$/i.test(e.message)?STEPS[this.i]+' kunne ikke hentes.':'Fejl: '+e.message)).then(()=>location.reload())}
  // ---- the small map: the picture of the town, dark at first, and every square lights up when it is here
  meta(W){this.W=W;const w=W.w;this.K=Object.keys(w.tiles).map(k=>{const[a,b]=k.split('_').map(Number);return[k,a,w.nj-1-b]});this.st=new Map;this.mc=document.createElement('canvas');this.mc.width=MW/8;this.mc.height=MH/8;this.mx=this.mc.getContext('2d');this.wipe()}
  wipe(){const x=this.mx;if(!x||!MAP.complete)return;this.st.clear();this.ink=1;x.globalAlpha=1;x.clearRect(0,0,MW,MH);x.globalAlpha=.3;x.drawImage(MAP,0,0,MW/8,MH/8)}
  at(x,z){this.me=[x,z];this.plan(x,z);this.wipe();this.dot=1}
  map(){const W=this.W,x=this.mx;if(!x)return;if(!this.ink)this.wipe();let ch=this.dot;const q=16,s=MAP.naturalWidth/MW*128;if(this.ink)for(const[k,a,b]of this.K){const t=W.tiles.get(k),v=t?.full?2:t?.lo?1:0;if(v<=(this.st.get(k)||0))continue;this.st.set(k,v);ch=1;x.clearRect(a*q,b*q,q,q);x.globalAlpha=v>1?1:.7;x.drawImage(MAP,a*s,b*s,s,s,a*q,b*q,q,q)}
    const p=Math.floor(this.pct);if(ch||p!=this.rp){this.dot=0;this.rp=p;this.round()}}
  round(){const o=$('#ring canvas'),x=o.getContext('2d'),N=o.width,k=N/Math.hypot(MW,MH)*1.26,c=N/2;x.fillStyle='#31443f';x.fillRect(0,0,N,N);x.imageSmoothingQuality='high';x.drawImage(this.mc,c-MW*k/2,c-MH*k/2,MW*k,MH*k);
    if(this.me){x.fillStyle='#c4202c';x.strokeStyle='#fff';x.lineWidth=4;x.beginPath();x.arc(c+(this.me[0]-MX-MW/2)*k,c+(this.me[1]-MZ-MH/2)*k,9,0,7);x.fill();x.stroke()}}
  // ---- choosing while it loads
  choose(label,run,want){this.go={label,run,want};if(this.done)this.run();else this.line()}
  run(){const g=this.go;this.go=null;g.run()}
  ready(){this.done=true;this.t1=performance.now();this.step(5);this.note('',0);this.draw();this.map();clearInterval(this.pi);$('#start').classList.add('live');this.on?.();if(this.go)this.run();else this.line()}
  // full squares around a place, before the start screen goes away
  async near(W,b,name,r=PHONE?[110,80,50][STEP]:170){const t0=performance.now();for(;;){let n=0,f=0;for(const q of W.tiles.values())if(!(q.box[0]>b.x+r||q.box[2]<b.x-r||q.box[1]>b.z+r||q.box[3]<b.z-r)){n++;if(q.full)f++}if(f>=n||performance.now()-t0>15000)return;this.say(`Henter gaderne ved ${name}: ${f} af ${n} felter`);await new Promise(a=>setTimeout(a,120))}}
  // ---- the quiet line afterwards
  rest(){if(!this.done||!this.K)return;const e=$('#rest'),W=this.W;if(window.T_ALL2||this.fin){if(!this.fin){this.fin=1;e.textContent='Hele byen er hentet';setTimeout(()=>e.remove(),2500)}clearInterval(this.iv);return}let n=0;for(const[k]of this.K)if(W.tiles.get(k)?.lo)n++;const t=n<this.K.length?`Resten af byen hentes: ${Math.floor(n/this.K.length*100)} %`:'Omegnen hentes';if(e.textContent!=t)e.textContent=t}
}
