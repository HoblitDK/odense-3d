// Find an address. The list is part of the map (data/addr.glz); what is typed stays in the page and is never sent or kept.
let D,P;
const nm=s=>s.toLowerCase().replace(/aa/g,'å').replace(/é|è/g,'e').replace(/[.,]/g,' ').replace(/\b(5\d{3}|odense)( [cmnsøv]{1,2})?\b/g,' ').replace(/\s+/g,' ').trim(),lo=s=>s.replace(/å/g,'a').replace(/ø/g,'o').replace(/æ/g,'ae');
export const load=()=>P??=fetch('data/addr.glz').then(r=>{if(!r.ok)throw Error(r.status);return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json()}).then(j=>D=j.map(r=>({s:r[0],pc:r[1],k:nm(r[0]),n:r.slice(2)}))).catch(e=>{P=null;throw e});
export const ready=()=>!!D;
/** up to n hits: {label, sub, x, z, a}. A street without a number gives the house in its middle. */
export function find(text,n=7){const q=nm(text);if(!D||q.length<2)return[];const m=q.match(/^(.*?)\s*(\d+\s*[a-zæøå]?)?$/),st=m[1]||q,no=(m[2]||'').replace(/\s/g,'').toUpperCase(),f=lo(st),H=[];
  for(const d of D){const k=lo(d.k),i=k.indexOf(f);let s=d.k==st?0:k==f?1:i==0?2:i>0&&k[i-1]==' '?3:i>0?4:near(k,f)?5:9;if(s<9)H.push([s,d])}
  H.sort((a,b)=>a[0]-b[0]||a[1].k.length-b[1].k.length||a[1].k.localeCompare(b[1].k,'da'));const R=[],N=[];
  for(const[,d]of H){if(R.length>=n)break;if(!no){const h=d.n[d.n.length>>1];R.push(hit(d,h,d.s,`${d.n.length} adresser`));continue}
    const e=d.n.filter(h=>h[0]==no),L=e.length?[...e,...d.n.filter(h=>h[0]!=no&&h[0].startsWith(no))]:d.n.filter(h=>h[0].startsWith(no));for(const h of L.slice(0,n-R.length))R.push(hit(d,h,`${d.s} ${h[0]}`))
    if(!L.length&&H[0][0]>=0){const v=parseInt(no),h=d.n.reduce((a,b)=>Math.abs(parseInt(b[0])-v)<Math.abs(parseInt(a[0])-v)?b:a);N.push([Math.abs(parseInt(h[0])-v),hit(d,h,`${d.s} ${h[0]}`,'nærmeste nummer')])}}
  if(!R.length)R.push(...N.sort((a,b)=>a[0]-b[0]).slice(0,2).map(h=>h[1]));
  return R}
const hit=(d,h,label,sub)=>({label,sub:[d.pc&&d.pc+' Odense',sub].filter(Boolean).join(', '),x:h[1],z:h[2],a:h[3]});
// one letter wrong, missing or too many
function near(k,f){if(f.length<5)return false;const a=k.slice(0,f.length+1);let i=0;while(i<f.length&&a[i]==f[i])i++;const r=f.slice(i);return a.slice(i+1).startsWith(r.slice(1))||a.slice(i).startsWith(r.slice(1))||a.slice(i+1).startsWith(r)}
