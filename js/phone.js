// Phones and tablets get a lighter copy of the same map: smaller pictures, fewer people and only the part of the city that is near.
// A phone closes a page that keeps too much in memory, so what has gone to the graphics chip is let go here. ?q=phone and ?q=pc choose by hand.
const q=new URLSearchParams(location.search).get('q'),n=navigator,touch=matchMedia('(pointer:coarse)').matches&&!matchMedia('(any-pointer:fine)').matches;
export const PHONE=q=='phone'||q!='pc'&&q!='high'&&(/iPhone|iPad|iPod|Android/i.test(n.userAgent)||/Mac/.test(n.platform)&&n.maxTouchPoints>1||touch&&Math.min(screen.width,screen.height)<900);
// A page the phone closed never got to say goodbye: the next time it starts one step lighter (0 to 2). Only this browser knows; nothing is sent.
const KEY='odense-let',store=(k,v)=>{try{return v===undefined?localStorage.getItem(k):localStorage.setItem(k,v)}catch(e){return null}};
let step=0;const m=new URLSearchParams(location.search).get('let');
if(PHONE){const[s,open]=(store(KEY)||'0 0').split(' ').map(Number);step=m!=null?Math.max(0,Math.min(2,+m||0)):Math.min(2,(s||0)+(open?1:0));
  const mark=o=>store(KEY,step+' '+o);mark(1);addEventListener('pagehide',()=>mark(0));document.addEventListener('visibilitychange',()=>mark(document.hidden?0:1))}
export const STEP=step;
const gone=function(){this.array=null};
// drop the copy of a shape once the graphics chip has it
export function lean(o){o.traverse(m=>{const g=m.geometry;if(!m.isMesh||!g||g.lean)return;g.lean=1;if(!g.boundingSphere)g.computeBoundingSphere();for(const a of[...Object.values(g.attributes),g.index])if(a)(a.isInterleavedBufferAttribute?a.data:a).onUpload(gone)})}
// a picture, made smaller before it reaches the graphics chip
export function small(t,src,max){fetch(src).then(r=>r.blob()).then(b=>createImageBitmap(b)).then(async i=>{const k=Math.min(1,max/Math.max(i.width,i.height));if(k<1){const w=Math.round(i.width*k),h=Math.round(i.height*k),c=document.createElement('canvas');c.width=w;c.height=h;c.getContext('2d').drawImage(i,0,0,w,h);i.close();t.image=c}else{const c=document.createElement('canvas');c.width=i.width;c.height=i.height;c.getContext('2d').drawImage(i,0,0);i.close();t.image=c}t.needsUpdate=true}).catch(e=>console.error(src,e));return t}
