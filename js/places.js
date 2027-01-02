// What the menus hold: places, vehicles, the flat map and the way through the streets. x east, z south, metres.
export const MAP=new Image,MX=-2552,MZ=-1912,MW=3968,MH=4096;MAP.src='start/map.webp'+(window.STAMP?'?v='+STAMP:'');
// a: heading the visitor gets there; without it the place is put on the nearest street. img: picture on the start page
export const PLACES=[
 {id:'bro',t:'Byens Bro',s:'Ved banegården',p:[576.8,-500.8],a:6.004,img:'bro'},
 {id:'dom',t:'Domkirken',s:'Indre by',p:[948,112],img:'dom'},
 {id:'hca',t:'H.C. Andersens Hus',kort:'H.C. Andersen',s:'Indre by',p:[1012,-170],img:'hca'},
 {id:'rt',t:'Rådhuset',s:'Flakhaven',p:[930,55],img:'rt'},
 {id:'gb',t:'Gartnerbyen',s:'Bolbro',p:[-880,62],img:'gb'},
 {id:'hv',t:'Havnen',s:'Havnebadet',p:[560,-1130],a:2.3,img:'hv'},
 {id:'sd',t:'Stadion',s:'Højstrup',p:[-1395,-130],a:3.3,img:'sd'},
 {id:'st',t:'Banegården',s:'Østre Stationsvej',p:[770,-452],a:1.9},
 {id:'mm',t:'Munke Mose',s:'Ved åen',p:[540,455]},
 {id:'kg',t:'Assistens Kirkegård',s:'Kirkegårds Allé',p:[-250,800],a:-1.2},
 {id:'ou',t:'Hospitalet, OUH',s:'J.B. Winsløws Vej',p:[-330,1190],a:-1.7}];
export const SYN={tog:'Banegården',station:'Banegården',bane:'Banegården',sygehus:'Hospitalet, OUH',hospital:'Hospitalet, OUH',ouh:'Hospitalet, OUH',kirke:'Domkirken',museum:'H.C. Andersens Hus',havnebad:'Havnen',fodbold:'Stadion',flakhaven:'Rådhuset'};
// v: usual speed in m/s, acts: buttons by the thumb on a phone [icon, text, key it holds or action], k: the help, hint: the first help on a phone
export const VEH=[
 {id:'bike',med:'på cykel',t:'Cykel',i:'bike',v:5,acts:[['bell','Klokke','b']],k:[['W A S D','kør og styr'],['Shift','spurt'],['Mellemrum','brems'],['B','klokke']]},
 {id:'walk',med:'til fods',t:'Gå',i:'footprints',v:1.5,acts:[['arrow-up','Hop',' ']],k:[['W A S D','gå og drej'],['Shift','løb'],['Mellemrum','hop']]},
 {id:'car',med:'i bil',t:'Bil',i:'car',v:9,acts:[['volume-2','Horn','b']],k:[['W A S D','kør og styr'],['Shift','hurtigere'],['Mellemrum','brems'],['B','horn']],note:'Bilen bremser selv for mennesker og trafik.'},
 {id:'heli',med:'i helikopter',hint:'Hold Op for at lette',t:'Helikopter',i:'helicopter',v:28,acts:[['arrow-up','Op','uup'],['arrow-down','Ned','udown']],k:[['E','op'],['Q','ned'],['W S','frem og tilbage'],['A D','drej']],note:'Land ved at gå helt ned, før du skifter.'}];
// ---------- the way from one place to another along the map's own streets ----------
// metres felt per metre, 0: not allowed. o: one way along (1) or against (-1) the drawn direction
const CAR=/^(secondary|tertiary|residential|unclassified|living_street)/;
export function felt(k,y,rv){const h=y.h,wrong=y.o==1&&rv||y.o==-1&&!rv;
  if(k=='car')return wrong?0:CAR.test(h)?h=='living_street'?1.5:1:h=='service'?2.2:0;
  if(k=='bike')return h=='cycleway'?wrong?2.2:.9:h=='footway'?2.6:CAR.test(h)?wrong?3:1:{pedestrian:1.1,path:1.3,service:1.4,track:1.5}[h]||2;
  return CAR.test(h)?1.15:1}
export class Way{
  constructor(w){const P=this.P=w.pts,A=this.A=[];this.S=[];for(const y of w.ways)for(let i=1;i<y.p.length;i++){const a=y.p[i-1],b=y.p[i],l=Math.hypot(P[a][0]-P[b][0],P[a][1]-P[b][1]);if(!l)continue;const s=[a,b,l,y];this.S.push(s);(A[a]??=[]).push([b,l,y,false]);(A[b]??=[]).push([a,l,y,true])}}
  // nearest piece of street this vehicle may use; ok: one more test
  near(x,z,k,max=1e9,ok){let m=max,r=null;const P=this.P;for(const s of this.S){const[a,b,l,y]=s,A=P[a],B=P[b];if(Math.abs(A[0]-x)-l>m||Math.abs(A[1]-z)-l>m)continue;if(!felt(k,y,false)&&!felt(k,y,true)||ok&&!ok(s))continue;const t=Math.max(0,Math.min(1,((x-A[0])*(B[0]-A[0])+(z-A[1])*(B[1]-A[1]))/(l*l))),X=A[0]+(B[0]-A[0])*t,Z=A[1]+(B[1]-A[1])*t,d=Math.hypot(X-x,Z-z);if(d<m){m=d;r={a,b,l,y,t,x:X,z:Z,d}}}return r}
  // a list of points, empty when there is no way
  route(x,z,X,Z,k){const P=this.P,A=this.A,s=this.near(x,z,k);if(!s)return[];const D=[],V=[],H=[],put=(n,i)=>{let k=H.length;H.push([n,i]);while(k){const q=k-1>>1;if(H[q][0]<=n)break;H[k]=H[q];k=q}H[k]=[n,i]};
    const c0=felt(k,s.y,false),c1=felt(k,s.y,true);if(c0){D[s.b]=(1-s.t)*s.l*c0;put(D[s.b],s.b)}if(c1){D[s.a]=s.t*s.l*c1;put(D[s.a],s.a)}
    while(H.length){const[d,i]=H[0],l=H.pop();if(H.length){let k=0;for(;;){let c=k*2+1;if(c>=H.length)break;if(c+1<H.length&&H[c+1][0]<H[c][0])c++;if(H[c][0]>=l[0])break;H[k]=H[c];k=c}H[k]=l}if(d>D[i])continue;for(const[j,w,y,r]of A[i]||[]){const c=felt(k,y,r);if(!c)continue;const n=d+w*c;if(!(D[j]<=n)){D[j]=n;V[j]=i;put(n,j)}}}
    const e=this.near(X,Z,k,1e9,q=>D[q[0]]!==undefined||D[q[1]]!==undefined);if(!e)return[];if(e.a==s.a&&e.b==s.b&&(e.t>=s.t?c0:c1))return[[s.x,s.z],[e.x,e.z]];
    const f0=felt(k,e.y,false),f1=felt(k,e.y,true),a=f0&&D[e.a]!==undefined?D[e.a]+e.t*e.l*f0:1e9,b=f1&&D[e.b]!==undefined?D[e.b]+(1-e.t)*e.l*f1:1e9,L=[[e.x,e.z]];for(let i=Math.min(a,b)>=1e9?D[e.a]!==undefined?e.a:e.b:a<=b?e.a:e.b;i!==undefined;i=V[i])L.push(P[i]);L.push([s.x,s.z]);return L.reverse()}
}
export const len=P=>P.reduce((s,p,i)=>i?s+Math.hypot(p[0]-P[i-1][0],p[1]-P[i-1][1]):0,0);
// point and heading s metres along a list of points
export function along(P,s){for(let i=1;i<P.length;i++){const l=Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1]);if(s<=l&&l)return[P[i-1][0]+(P[i][0]-P[i-1][0])*s/l,P[i-1][1]+(P[i][1]-P[i-1][1])*s/l,Math.atan2(-(P[i][1]-P[i-1][1]),P[i][0]-P[i-1][0])];s-=l}const e=P.at(-1),f=P.at(-2)||e;return[...e,Math.atan2(-(e[1]-f[1]),e[0]-f[0])]}
// how far along the nearest point lies, looked for between from and to; and the distance to it
export function nearest(P,x,z,from=0,to=1e9){let s=0,m=1e9,r=from;for(let i=1;i<P.length;i++){const a=P[i-1],b=P[i],l=Math.hypot(b[0]-a[0],b[1]-a[1]);if(l&&s+l>=from&&s<=to){const t=Math.max(0,Math.min(1,((x-a[0])*(b[0]-a[0])+(z-a[1])*(b[1]-a[1]))/(l*l))),d=Math.hypot(a[0]+(b[0]-a[0])*t-x,a[1]+(b[1]-a[1])*t-z);if(d<m){m=d;r=s+t*l}}s+=l}return[r,m]}
// every street name once: [name, x, z, angle in degrees, length], placed on its longest straight piece
export function names(w){const N=new Map;for(const y of w.ways)if(y.n)for(let i=1;i<y.p.length;i++){const a=w.pts[y.p[i-1]],b=w.pts[y.p[i]],l=Math.hypot(a[0]-b[0],a[1]-b[1]),q=N.get(y.n)||N.set(y.n,[y.n,0,0,0,0,0]).get(y.n);q[4]+=l;if(l>q[5]){q[5]=l;q[1]=(a[0]+b[0])/2;q[2]=(a[1]+b[1])/2;q[3]=Math.atan2(b[1]-a[1],b[0]-a[0])*57.2958}}return[...N.values()].sort((a,b)=>b[4]-a[4])}
