// A place in the map as a link, and the visitor's own list of faults. Nothing is sent anywhere: the list lives in this browser only.
// ?sted=x,n,heading,vehicle[,level]  x and n in metres, heading in degrees, vehicle c g b h, level: p1 p2 car park floor, y12.3 height under a bridge, h60 metres above ground
const K={bike:'c',walk:'g',car:'b',heli:'h'},R={c:'bike',g:'walk',b:'car',h:'heli'},KEY='odense.fejl',$=s=>document.querySelector(s),num=/^-?\d{1,5}(\.\d{1,2})?$/;
export function read(s,q){const p=(s||'').split(',');if(p.length<4||!num.test(p[0])||!num.test(p[1])||!num.test(p[2])||!R[p[3]])return null;const o={x:+p[0],z:-p[1],a:p[2]*Math.PI/180,v:R[p[3]]},l=/^(p[12]|y-?\d{1,3}(\.\d)?|h\d{1,3})$/.exec(p[4]||'')?.[0];if(l)o[l[0]]=+l.slice(1);const t=+q.get('tid');if(q.has('tid')&&t>=0&&t<24)o.t=t;if(q.get('regn')=='1')o.r=1;return o}
export function link(G){const b=G.bike,v=b.kind||'bike',d=((b.a*180/Math.PI)%360+360)%360,l=b.w.lay||0;let s=`${b.x.toFixed(1)},${(-b.z).toFixed(1)},${d.toFixed(0)},${K[v]}`;
  if(v=='heli'){if(b.air&&b.alt>1)s+=',h'+Math.min(400,Math.round(b.alt))}else if(l)s+=',p'+l;else if(Math.abs(b.y-G.W.top(b.x,b.z))>1.5)s+=',y'+b.y.toFixed(1);
  return location.origin+location.pathname+'?sted='+s+'&tid='+G.E.h.toFixed(1)+(G.E.rt?'&regn=1':'')}
// puts the rider where the link says; a spot inside a wall falls back to the nearest free one
export async function put(G,s){if(s.p){await G.ga?.load();}const b=G.bike,W=G.W;if(b.kind=='heli'){b.place(s.x,s.z,s.a);if(s.h){b.alt=s.h;b.y+=s.h;b.air=true;b.rpm=1}}
  else if(s.p&&G.ga?.g){b.w.lay=s.p;if(G.ga.room(s.x,s.z,s.p)){b.x=s.x;b.z=s.z;b.a=s.a;b.v=0;if(b.kind=='car')b.life=null}else b.w.lay=0;b.y=b.w.gy(b.x,b.z)}
  else{const o=[b.x,b.z,b.a,b.y];b.v=b.st=0;if(b.kind=='car'){b.x=s.x;b.z=s.z;b.a=s.a;b.y=b.w.gy(s.x,s.z,s.y);if(b.hitAt(s.x,s.z,s.a))[b.x,b.z,b.a,b.y]=o}else{b.place(s.x,s.z,s.a,s.y);if(s.y!==undefined)b.y=b.w.gy(b.x,b.z,s.y)}}
  G.snap();W.update(b.x,b.z,b.y)}
async function copy(t){try{await navigator.clipboard.writeText(t);return true}catch(e){const a=document.createElement('textarea');a.value=t;a.style.cssText='position:fixed;opacity:0';document.body.append(a);a.select();let ok=false;try{ok=document.execCommand('copy')}catch(e){}a.remove();return ok}}
const load=()=>{try{const L=JSON.parse(localStorage.getItem(KEY)||'[]');return Array.isArray(L)?L.filter(q=>typeof q.u=='string'&&q.u.startsWith(location.origin+location.pathname)):[]}catch(e){return[]}},save=L=>{try{localStorage.setItem(KEY,JSON.stringify(L));return true}catch(e){return false}};
const el=(t,o,...k)=>{const e=Object.assign(document.createElement(t),o);e.append(...k);return e},nr=u=>new URL(u).searchParams.get('sted')?.split(',').slice(0,2).join(', ');
export class Spot{
  constructor(G){this.G=G;this.box=document.body.appendChild(el('section',{id:'rep',hidden:true}));this.box.setAttribute('role','dialog');this.box.setAttribute('aria-label','Meld en fejl');
    for(const t of['keydown','keyup'])this.box.addEventListener(t,e=>{if(e.key=='Escape')this.close();e.stopPropagation()})}
  async share(){const u=link(this.G);if(matchMedia('(pointer:coarse)').matches&&navigator.share){try{await navigator.share({title:'Odense',url:u});return}catch(e){if(e.name=='AbortError')return}}
    if(await copy(u))this.G.say('Linket er kopieret.\nDet åbner kortet, hvor du er nu.',3600);else this.panel(u)}
  // one press saves the place at once; the note is written afterwards, if wanted
  report(){if(!this.box.hidden){this.close();return}const L=load(),n={u:link(this.G),s:$('#sname').textContent||$('#sarea').textContent||'Odense',v:this.G.news.d?.version||'',t:''};L.unshift(n);this.ok=save(L);this.L=L;this.panel()}
  close(){this.box.hidden=true;$('#hud').classList.remove('ask')}
  text(){return`Fejl på Odense-kortet\n\n`+this.L.map((q,i)=>`${i+1}. ${q.s} (${nr(q.u)}), version ${q.v}${q.t?'\n   '+q.t.trim():''}\n   ${q.u}`).join('\n\n')}
  panel(u){const B=this.box,L=this.L;for(const k in this.G.key)this.G.key[k]=0;B.replaceChildren();B.hidden=false;$('#hud').classList.add('ask');const close=el('button',{textContent:'Luk',onclick:()=>this.close()});
    if(u){const f=el('input',{value:u,readOnly:true});B.append(el('h2',{textContent:'Del et sted'}),el('p',{textContent:'Kopiér linket herfra.'}),f,el('div',{className:'row'},close));f.focus();f.select();return}
    const q=L[0],msg=el('p',{className:'st',role:'status'}),ta=el('textarea',{rows:3,maxLength:400,value:q?.t||'',placeholder:'Hvad er galt? For eksempel: Huset har forkert farve.',oninput:()=>{q.t=ta.value;this.ok=save(L);rows()}});ta.setAttribute('aria-label','Hvad er galt?');
    const all=el('button',{className:'pri',textContent:'Kopiér listen',onclick:async()=>{msg.textContent=await copy(this.text())?'Listen er kopieret. Sæt den ind i en besked for at sende den.':'Listen kunne ikke kopieres. Markér teksten herunder.';if(msg.textContent.includes('ikke'))B.append(el('textarea',{rows:6,readOnly:true,value:this.text()}))}}),ol=el('ol');
    const rows=()=>{ol.replaceChildren(...L.map((r,i)=>el('li',{},el('div',{},el('b',{textContent:r.s}),el('span',{textContent:r.t||'Ingen note'})),el('a',{href:r.u,target:'_blank',rel:'noopener',textContent:'Åbn'}),el('button',{textContent:'Slet',ariaLabel:'Slet '+r.s,onclick:()=>{L.splice(i,1);save(L);if(!i||!L.length)this.close();else rows()}}))));all.textContent=`Kopiér listen (${L.length})`};rows();
    B.append(el('h2',{textContent:this.ok?'Stedet er gemt':'Meld en fejl'}),el('p',{textContent:this.ok?'Skriv kort, hvad der er galt. Du kan også bare lukke.':'Din browser vil ikke gemme listen. Kopiér den, før du lukker siden.'}),ta,el('div',{className:'row'},all,close),msg,ol,el('p',{className:'sm',textContent:'Listen ligger kun i din egen browser, og intet bliver sendt. Skriv ikke navne eller andre personlige oplysninger.'}));if(!matchMedia('(pointer:coarse)').matches)setTimeout(()=>ta.focus(),30)}
}
