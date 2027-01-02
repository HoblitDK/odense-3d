// A place in the map as a link, and the visitor's own list of faults. Nothing is sent anywhere: the list lives in this browser only.
// ?sted=x,n,heading,vehicle[,level]  x and n in metres, heading in degrees, vehicle c g b h, level: p1 p2 car park floor, y12.3 height under a bridge, h60 metres above ground
const K={bike:'c',walk:'g',car:'b',heli:'h'},R={c:'bike',g:'walk',b:'car',h:'heli'},KEY='odense.fejl',num=/^-?\d{1,5}(\.\d{1,2})?$/;
export function read(s,q){const p=(s||'').split(',');if(p.length<4||!num.test(p[0])||!num.test(p[1])||!num.test(p[2])||!R[p[3]])return null;const o={x:+p[0],z:-p[1],a:p[2]*Math.PI/180,v:R[p[3]]},l=/^(p[12]|y-?\d{1,3}(\.\d)?|h\d{1,3})$/.exec(p[4]||'')?.[0];if(l)o[l[0]]=+l.slice(1);const t=+q.get('tid');if(q.has('tid')&&t>=0&&t<24)o.t=t;if(q.get('regn')=='1')o.r=1;return o}
export function link(G){const b=G.bike,v=b.kind||'bike',d=((b.a*180/Math.PI)%360+360)%360,l=b.w.lay||0;let s=`${b.x.toFixed(1)},${(-b.z).toFixed(1)},${d.toFixed(0)},${K[v]}`;
  if(v=='heli'){if(b.air&&b.alt>1)s+=',h'+Math.min(400,Math.round(b.alt))}else if(l)s+=',p'+l;else if(Math.abs(b.y-G.W.top(b.x,b.z))>1.5)s+=',y'+b.y.toFixed(1);
  return location.origin+location.pathname+'?sted='+s+'&tid='+G.E.h.toFixed(1)+(G.E.rt?'&regn=1':'')}
// puts the rider where the link says; a spot inside a wall falls back to the nearest free one
export async function put(G,s){if(s.p){await G.ga?.load();}const b=G.bike,W=G.W;if(b.kind=='heli'){b.place(s.x,s.z,s.a);if(s.h){b.alt=s.h;b.y+=s.h;b.air=true;b.rpm=1}}
  else if(s.p&&G.ga?.g){b.w.lay=s.p;if(G.ga.room(s.x,s.z,s.p)){b.x=s.x;b.z=s.z;b.a=s.a;b.v=0;if(b.kind=='car')b.life=null}else b.w.lay=0;b.y=b.w.gy(b.x,b.z)}
  else{const o=[b.x,b.z,b.a,b.y];b.v=b.st=0;if(b.kind=='car'){b.x=s.x;b.z=s.z;b.a=s.a;b.y=b.w.gy(s.x,s.z,s.y);if(b.hitAt(s.x,s.z,s.a))[b.x,b.z,b.a,b.y]=o}else{b.place(s.x,s.z,s.a,s.y);if(s.y!==undefined)b.y=b.w.gy(b.x,b.z,s.y)}}
  G.snap();W.update(b.x,b.z,b.y)}
export async function copy(t){try{await navigator.clipboard.writeText(t);return true}catch(e){const a=document.createElement('textarea');a.value=t;a.style.cssText='position:fixed;opacity:0';document.body.append(a);a.select();let ok=false;try{ok=document.execCommand('copy')}catch(e){}a.remove();return ok}}
export const faults=()=>{try{const L=JSON.parse(localStorage.getItem(KEY)||'[]');return Array.isArray(L)?L.filter(q=>typeof q.u=='string'&&q.u.startsWith(location.origin+location.pathname)):[]}catch(e){return[]}},save=L=>{try{localStorage.setItem(KEY,JSON.stringify(L));return true}catch(e){return false}};
