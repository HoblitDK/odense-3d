// Cars, vans, buses and trams. Every vehicle is one mesh with one shared material:
// the body is a skin built from a side outline, and all drawing on it (windows, door gaps, lamps, grille, lettering)
// comes from one picture sheet that is painted here with the canvas when the page starts. Nothing is downloaded.
import * as THREE from 'three';
import {U} from './materials.js';
const PI=Math.PI,cl=(v,a,b)=>Math.max(a,Math.min(b,v)),mix=(a,b,t)=>a+(b-a)*t,ss=(a,b,v)=>{v=cl((v-a)/(b-a),0,1);return v*v*(3-2*v)};
const ip=(k,x)=>{let n=k.length;if(x>=k[0][0])return k[0][1];for(let i=0;i<n-1;i++)if(x>=k[i+1][0]){const d=k[i][0]-k[i+1][0];return d<1e-6?Math.max(k[i][1],k[i+1][1]):mix(k[i+1][1],k[i][1],(x-k[i+1][0])/d)}return k[n-1][1]};
// ---------- the kinds ---------- length along +x, height y, half width W. top: nose to tail. fl, rl: under the nose, under the tail
const KIND={
 small:{name:'small hatch',W:.825,wr:.57,belt:[.93,1.0],wx:[1.17,-1.22],r:.29,
  top:[[1.80,.50],[1.785,.66],[1.70,.775],[1.45,.90],[1.08,.99],[.97,1.02],[.30,1.395],[.02,1.465],[-.5,1.485],[-1.15,1.45],[-1.42,1.36],[-1.60,1.04],[-1.70,.93],[-1.78,.66],[-1.79,.48]],fl:[[1.79,.42],[1.74,.27],[1.62,.19]],rl:[[-1.78,.38],[-1.73,.31],[-1.64,.28]],
  ws:[1,6],rw:[10,11],dlo:[.92,-1.36],pil:[[-.20,.05],[-.98,.16]],door:[.80,-.22,-1.0],lamp:[.66,.80,.47,.34],tail:[.76,1.0,.53,.16],grille:[.60,.66,.40],low:[.30,.44,.50],fs:.02,rs:-.78,rim:0,hr:1.5},
 hatch:{name:'compact hatch',W:.895,wr:.60,belt:[.92,1.0],wx:[1.33,-1.30],r:.32,
  top:[[2.13,.50],[2.115,.66],[2.02,.765],[1.72,.855],[1.06,.945],[.94,.975],[.22,1.37],[-.05,1.455],[-.55,1.47],[-1.25,1.425],[-1.62,1.33],[-1.84,1.04],[-1.98,.96],[-2.11,.68],[-2.12,.50]],fl:[[2.12,.40],[2.06,.25],[1.9,.18]],rl:[[-2.11,.38],[-2.06,.32],[-1.9,.28]],
  ws:[1,6],rw:[10,11],dlo:[.90,-1.60],pil:[[-.24,.05],[-1.10,.17]],door:[.80,-.26,-1.13],lamp:[.63,.745,.50,.46],tail:[.80,.94,.44,.34],grille:[.565,.65,.52],low:[.25,.43,.60],fs:0,rs:-.86,rim:1,hr:1.47},
 estate:{name:'estate',W:.915,wr:.62,belt:[.92,1.0],wx:[1.45,-1.36],r:.335,
  top:[[2.32,.50],[2.30,.66],[2.20,.77],[1.88,.86],[1.16,.95],[1.04,.98],[.32,1.37],[.1,1.455],[-.5,1.475],[-1.45,1.45],[-1.98,1.385],[-2.20,1.04],[-2.26,.96],[-2.315,.68],[-2.32,.50]],fl:[[2.31,.40],[2.25,.25],[2.05,.18]],rl:[[-2.31,.38],[-2.25,.32],[-2.0,.28]],
  ws:[1,6],rw:[10,11],dlo:[.99,-2.0],pil:[[-.16,.05],[-1.08,.06]],door:[.90,-.18,-1.12],lamp:[.63,.745,.52,.50],tail:[.76,.93,.42,.34],grille:[.50,.69,.44],low:[.25,.42,.66],fs:.08,rs:-.82,rim:2,rr:1,hr:1.48},
 suv:{name:'SUV',W:.93,wr:.66,belt:[1.05,1.13],wx:[1.38,-1.30],r:.36,clad:1,
  top:[[2.20,.60],[2.19,.80],[2.11,.92],[1.80,1.01],[1.12,1.075],[1.01,1.105],[.36,1.51],[.14,1.60],[-.5,1.625],[-1.3,1.59],[-1.76,1.52],[-2.0,1.16],[-2.08,1.07],[-2.18,.80],[-2.2,.60]],fl:[[2.19,.48],[2.12,.33],[1.95,.25]],rl:[[-2.19,.48],[-2.12,.38],[-1.9,.33]],
  ws:[1,6],rw:[10,11],dlo:[.96,-1.74],pil:[[-.16,.05],[-1.05,.10]],door:[.86,-.18,-1.08],lamp:[.79,.895,.52,.40],tail:[.90,1.05,.38,.36],grille:[.58,.84,.50],low:[.34,.50,.62],fs:.08,rs:-.80,rim:1,rr:1,hr:1.62},
 saloon:{name:'electric saloon',W:.92,wr:.59,belt:[.90,.99],wx:[1.44,-1.43],r:.345,ev:1,
  top:[[2.34,.52],[2.325,.64],[2.22,.735],[1.90,.825],[1.30,.915],[1.17,.945],[.32,1.355],[.05,1.44],[-.45,1.45],[-1.0,1.385],[-1.35,1.30],[-1.95,1.075],[-2.22,1.055],[-2.31,.78],[-2.33,.52]],fl:[[2.33,.40],[2.26,.24],[2.05,.17]],rl:[[-2.32,.38],[-2.26,.31],[-2.0,.27]],
  ws:[1,6],rw:[9,11],dlo:[1.10,-1.55],pil:[[-.18,.05],[-1.10,.05]],door:[.92,-.20,-1.20],lamp:[.645,.735,.50,.48],tail:[.86,.97,.20,.36],grille:[0,0,0],low:[.22,.36,.62],fs:.02,rs:-.85,rim:3,hr:1.45},
 van:{name:'small van',W:.925,wr:.80,belt:[1.06,1.10],wx:[1.43,-1.36],r:.32,van:1,
  top:[[2.22,.54],[2.20,.76],[2.10,.90],[1.84,1.03],[1.52,1.12],[1.42,1.15],[.82,1.66],[.52,1.79],[0,1.825],[-1.2,1.82],[-2.05,1.79],[-2.17,1.70],[-2.20,1.1],[-2.215,.8],[-2.22,.50]],fl:[[2.21,.42],[2.15,.27],[1.98,.19]],rl:[[-2.215,.40],[-2.17,.32],[-1.9,.28]],
  ws:[1,6],rw:[11,12],dlo:[1.34,.10],pil:[],door:[1.20,.02,-1.02],lamp:[.74,.90,.56,.34],tail:[.82,1.36,.80,.07],grille:[.56,.70,.50],low:[.28,.46,.62],fs:.38,rs:-.3,rim:0,hr:1.8},
 box:{name:'delivery van',W:1.0,wr:.90,belt:[1.28,1.30],wx:[1.90,-1.75],r:.35,van:1,
  top:[[2.95,.58],[2.94,.90],[2.86,1.06],[2.60,1.20],[2.26,1.31],[2.17,1.34],[1.52,2.14],[1.22,2.42],[.7,2.50],[-1.5,2.51],[-2.78,2.48],[-2.90,2.40],[-2.93,1.3],[-2.945,.8],[-2.95,.50]],fl:[[2.94,.44],[2.87,.29],[2.66,.22]],rl:[[-2.945,.42],[-2.88,.38],[-2.5,.34]],
  ws:[1,6],rw:[11,12],dlo:[2.06,.92],pil:[],door:[1.92,.80,-.42],lamp:[.86,1.06,.60,.34],tail:[.90,1.36,.87,.07],grille:[.64,.82,.56],low:[.30,.50,.70],fs:1.06,rs:.4,rim:0,hr:2.2}};
export const CARS=['small','hatch','estate','suv','saloon','van','box'],MIXN=[1,2,0,3,1,4,2,5,1,3,0,2,4,1,2,6];
// real colour mix on Danish streets: white, black and grey first
export const PAINT=[0xe6e8e8,0x16181a,0x53585c,0x9a9fa2,0xdfe1e0,0x1b2733,0x2b2e31,0x6c1418,0x24405f,0x7d8387,0x33463c,0x8c2a20];
const flat=(h,f,o={})=>({W:1.275,wr:1.225,belt:[1.2,1.2],er:.10,bow:o.bow||[0,0],cab:f,hx:h,...o});
Object.assign(KIND,{
 bus:flat(6,1,{wx:[3.3,-2.7],r:.48,bus:1,px:112,two:1,er:.12,bow:[.34,.12],top:[[6,1.05],[5.99,1.6],[5.93,2.4],[5.84,2.86],[5.62,3.0],[5.2,3.02],[-5.7,3.02],[-5.9,2.94],[-5.96,2.4],[-5.99,1.2],[-6,.8]],fl:[[5.99,.6],[5.95,.38],[5.75,.30]],rl:[[-5.99,.55],[-5.94,.36],[-5.6,.32]],fs:4.9,rs:-5.6}),
 busA:flat(5.2,1,{wx:[2.5,-2.9],r:.48,bus:1,px:112,two:1,er:.12,bow:[.34,0],top:[[5.2,1.05],[5.19,1.6],[5.13,2.4],[5.04,2.86],[4.82,3.0],[4.4,3.02],[-5.1,3.02],[-5.17,2.98],[-5.18,2.4],[-5.19,1.2],[-5.2,.8]],fl:[[5.19,.6],[5.15,.38],[4.95,.30]],rl:[[-5.19,.55],[-5.18,.36],[-5.1,.32]],fs:4.1,rs:-5.1}),
 busB:flat(3.3,0,{wx:[-.3],r:.48,bus:1,px:112,two:1,er:.12,bow:[0,.12],top:[[3.3,1.05],[3.29,1.6],[3.28,2.4],[3.27,2.98],[3.2,3.02],[2.8,3.02],[-3,3.02],[-3.2,2.94],[-3.26,2.4],[-3.29,1.2],[-3.3,.8]],fl:[[3.29,.55],[3.28,.36],[3.2,.32]],rl:[[-3.29,.55],[-3.24,.36],[-2.9,.32]],fs:9,rs:-2.9}),
 tramC:flat(3.75,1,{W:1.325,wr:1.25,belt:[1.9,1.9],wx:[],tram:1,px:112,er:.16,bow:[.62,0],bog:[-.6],top:[[3.75,.72],[3.72,1.05],[3.52,1.8],[3.2,2.6],[2.98,3.05],[2.72,3.26],[2.3,3.34],[-3.5,3.36],[-3.68,3.32],[-3.72,2.4],[-3.74,1.2],[-3.75,.7]],fl:[[3.73,.48],[3.64,.30],[3.4,.22]],rl:[[-3.74,.5],[-3.72,.3],[-3.6,.22]],fs:2.0,rs:-3.7}),
 tramM:flat(2.9,0,{W:1.325,wr:1.25,belt:[1.9,1.9],wx:[],tram:1,px:112,er:.16,top:[[2.9,.72],[2.89,1.2],[2.88,2.4],[2.84,3.32],[2.7,3.36],[-2.7,3.36],[-2.84,3.32],[-2.88,2.4],[-2.89,1.2],[-2.9,.7]],fl:[[2.89,.5],[2.88,.3],[2.8,.22]],rl:[[-2.89,.5],[-2.88,.3],[-2.8,.22]],fs:9,rs:-2.8}),
 railC:flat(8.8,1,{W:1.42,wr:1.3,belt:[2.1,2.1],wx:[],rail:1,px:56,er:.2,bow:[.5,0],bog:[5.6,-5.8],top:[[8.8,1.2],[8.77,1.7],[8.5,2.5],[8.15,3.3],[7.8,3.7],[7.2,3.85],[-8.5,3.85],[-8.74,3.8],[-8.77,2.4],[-8.79,1.4],[-8.8,1.1]],fl:[[8.77,.9],[8.66,.62],[8.3,.5]],rl:[[-8.79,.8],[-8.77,.6],[-8.6,.5]],fs:7,rs:-8.7}),
 railM:flat(8.7,0,{W:1.42,wr:1.3,belt:[2.1,2.1],wx:[],rail:1,px:56,er:.2,bog:[5.8,-5.8],top:[[8.7,1.2],[8.69,1.7],[8.68,2.5],[8.64,3.8],[8.4,3.85],[-8.4,3.85],[-8.64,3.8],[-8.67,2.4],[-8.69,1.4],[-8.7,1.1]],fl:[[8.69,.8],[8.67,.6],[8.5,.5]],rl:[[-8.69,.8],[-8.67,.6],[-8.5,.5]],fs:99,rs:-8.6})});
KIND.tramB={...KIND.tramM,bog:[0]};
const IDX=Object.keys(KIND);
// ---------- outlines ----------
function chaikin(L,n){for(let q=0;q<n;q++){const o=[L[0]];for(let i=0;i<L.length-1;i++){const[a,b]=[L[i],L[i+1]],d=Math.hypot(a[0]-b[0],a[1]-b[1]),c=Math.min(.25,.16/Math.max(d,.01));if(i)o.push([mix(a[0],b[0],c),mix(a[1],b[1],c)]);if(i<L.length-2)o.push([mix(a[0],b[0],1-c),mix(a[1],b[1],1-c)])}o.push(L.at(-1));L=o}return L}
// shape functions shared by the mesh and the painter
function shape(P,lod=0){const raw=[...[...P.fl].reverse(),...P.top,...P.rl],ch=chaikin(raw,lod?lod>1?0:1:2);let a=0,b=0;ch.forEach((p,i)=>{if(p[0]>ch[a][0])a=i;if(p[0]<ch[b][0])b=i});
  const h0=ch[a][0],h1=ch[b][0],bw=P.bow||[P.van?.30:.44,P.van?.07:.26],bow=x=>bw[0]*ss(h0-.95,h0,x)-bw[1]*ss(h1+.7,h1,x),er=x=>(P.er??.045)*cl((h0-x)/.25,0,1)*cl((x-h1)/.25,0,1);
  const E=ch.map(p=>[p[0]-bow(p[0]),p[1]]),TE=E.slice(a,b+1),top=X=>ip(TE,X),H=Math.max(...ch.map(p=>p[1]));
  const e0=E[a][0],e1=E[b][0],belt=X=>Math.min(mix(P.belt[0],P.belt[1],(h0-X)/(h0-h1)),top(X)-.02);
  const arch=X=>{let y=0;for(const w of P.wx){const d=Math.abs(X-w),R=P.r+(P.bus?.09:.05);if(d<R)y=Math.max(y,P.r+Math.sqrt(R*R-d*d))}for(const w of P.bog||[])if(Math.abs(X-w)<(P.rail?1.5:1.25))y=P.rail?.78:.46;return y};
  const big=P.cab!==undefined,w=(X,y)=>{const yb=mix(P.belt[0],P.belt[1],(h0-X)/(h0-h1)),v=cl((y-.18)/(yb-.18),0,1);let f;
    if(big)f=(y<yb?mix(.985,1,ss(0,.3,v)):mix(1,P.wr/P.W,cl((y-yb)/(H-yb),0,1)**2));
    else{f=ip([[1,.958],[.93,.982],[.87,1],[.80,.984],[.62,.985],[.40,1],[.16,.985],[0,.945]],v);if(y>yb)f=mix(.958,P.wr/P.W,cl((y-yb)/(H-.04-yb),0,1)**1.08);if(y<.8)for(const q of P.wx)f+=.014*Math.exp(-(((X-q)/.40)**2))*ss(.85,.6,y)}
    const t0=ss(e0-.75,e0+.05,X),t1=ss(e1+.55,e1-.05,X);return P.W*f*(1-(big?P.bow[0]?.13:0:.17)*t0*t0-(big?P.bow[1]?.05:0:P.van?.02:.09)*t1*t1)};
  return{ch,a,b,h0,h1,bow,er,E,top,belt,arch,w,H,e0,e1}}
// arc length along the outline from the front floor and from the rear floor: the two drawn strips (front with windscreen, rear with rear window)
function arcs(S){const f=[0],n=S.ch.length;for(let i=1;i<n;i++)f.push(f[i-1]+Math.hypot(S.ch[i][0]-S.ch[i-1][0],S.ch[i][1]-S.ch[i-1][1]));return f}
// ---------- the picture sheet ----------
const TW=2048,SW={};let A=null;
const PT='#f00',GL='#0f0',LP='#00f',NO='#000'; // second picture: red paint, green glass, blue lamp
class View{constructor(s,x0,y1,w,h,px){const W=Math.ceil(w*px)+6,Hh=Math.ceil(h*px)+6;if(s.x+W>TW){s.x=0;s.y+=s.h;s.h=0}this.ox=s.x+3-x0*px;this.oy=s.y+3+y1*px;this.px=px;this.r=[s.x,s.y,W,Hh];s.x+=W;s.h=Math.max(s.h,Hh);s.max=Math.max(s.max||0,s.y+s.h)}
  on(c1,c2){this.c=[c1,c2];for(const c of this.c){c.save();c.setTransform(1,0,0,1,0,0);c.beginPath();c.rect(...this.r);c.clip();c.fillStyle=c==c1?'#fff':PT;c.fillRect(...this.r);c.setTransform(this.px,0,0,-this.px,this.ox,this.oy);c.lineJoin=c.lineCap='round'}return this}
  off(){for(const c of this.c)c.restore()}
  path(c,p,r){c.beginPath();const n=p.length;if(r)for(let i=0;i<n;i++){const a=p[i],b=p[(i+1)%n],m=[(a[0]+b[0])/2,(a[1]+b[1])/2];if(!i)c.moveTo(...m);const d=p[(i+2)%n],m2=[(b[0]+d[0])/2,(b[1]+d[1])/2];c.arcTo(b[0],b[1],m2[0],m2[1],r)}else p.forEach((q,i)=>c[i?'lineTo':'moveTo'](...q));c.closePath()}
  poly(p,f,k,r=0){this.c.forEach((c,i)=>{if(i&&!k)return;this.path(c,p,r);c.fillStyle=i?k:f;c.fill()});return this}
  box(x0,y0,x1,y1,f,k,r=0){return this.poly([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],f,k,r)}
  ell(x,y,a,b,f,k){this.c.forEach((c,i)=>{if(i&&!k)return;c.beginPath();c.ellipse(x,y,a,b,0,0,7);c.fillStyle=i?k:f;c.fill()});return this}
  line(p,w,f,k){this.c.forEach((c,i)=>{if(i&&!k)return;c.beginPath();p.forEach((q,j)=>c[j?'lineTo':'moveTo'](...q));c.lineWidth=w;c.strokeStyle=i?k:f;c.stroke()});return this}
  // a gap between two panels: dark line with a thin light edge
  gap(p,w=.008){this.line(p.map(q=>[q[0]+.006,q[1]-.004]),.005,'rgba(255,255,255,.5)');return this.line(p,w,'rgba(8,9,10,.92)')}
  text(t,x,y,h,f,k,al='center',font='600'){this.c.forEach((c,i)=>{if(i&&!k)return;c.save();c.translate(x,y);c.scale(h/100,-h/100);c.font=font+' 100px Arial,sans-serif';c.textAlign=al;c.textBaseline='middle';c.fillStyle=i?k:f;c.fillText(t,0,4);c.restore()});return this}
  grad(y0,y1,f0,f1,x0=-20,x1=20){const c=this.c[0],g=c.createLinearGradient(0,y0,0,y1);g.addColorStop(0,f0);g.addColorStop(1,f1);c.fillStyle=g;c.fillRect(x0,y0,x1-x0,y1-y0);return this}
  uv(x,y){return[(this.ox+x*this.px)/TW,1-(this.oy-y*this.px)/A.h]}}
function carSide(D,P,S){const{top,belt}=S,bk='#0b0d0f';D.grad(.15,.62,'rgba(20,20,22,.62)','rgba(255,255,255,0)');
  const sh=[];for(let x=S.e0-.5;x>S.e1+.3;x-=.1)sh.push([x,.18+.868*(belt(x)-.18)-.012]);D.line(sh,.012,'rgba(30,32,36,.28)');
  if(P.clad){D.box(-9,0,9,.40,'#1b1d1f',NO);for(const w of P.wx)D.ell(w,P.r,P.r+.115,P.r+.115,'#1b1d1f',NO)}else{D.box(-9,0,9,.255,'#17191b',NO);for(const w of P.wx)D.ell(w,P.r,P.r+.072,P.r+.072,'rgba(0,0,0,.28)')}
  // windows: one dark band, then the panes
  const[xa,xb]=P.dlo,edge=(o,u)=>{const t=[],b=[];for(let x=xa;x>=xb-.001;x-=.04){const T=top(x)-.075-o,B=belt(x)+u;if(T-B<.03)continue;t.push([x,T]);b.push([x,B])}return[t,b]};
  const[t,b]=edge(0,.012);D.poly([...t,...b.reverse()],bk,NO,.03);D.line(b,.012,P.van?'#15171a':'#a9aeb1',NO);
  const[t2,b2]=edge(.022,.03),cut=[xa,...P.pil.map(p=>p[0]),xb];for(let i=0;i<cut.length-1;i++){const hi=cut[i]-(i?P.pil[i-1][1]/2:0),lo=cut[i+1]+(i<P.pil.length?P.pil[i][1]/2:0),q=a=>a.filter(p=>p[0]<=hi&&p[0]>=lo);const T=q(t2),B=q(b2);if(T.length<2)continue;T[0]=[Math.min(hi,T[0][0]+.02),T[0][1]];D.poly([...T,...B.reverse()],'#0a0d0f',GL,.025);if(i==P.pil.length-1&&P.pil.length>1&&P.pil[i][1]>.1&&0)D}
  for(const[x,w]of P.pil)if(w>.12){const k=.5*w,T=top(x)-.08,B=belt(x)+.02;D.poly([[x+k-.02,B],[x+k*.5,T+.1],[x-k*1.1,T+.1],[x-k+.02,B]],'#fff',PT)}
  // doors
  const[d0,d1,d2]=P.door,bot=.30+(P.clad?.06:0),wr=P.wx.at(-1),R=P.r+.1;D.gap([[d0,belt(d0)-.01],[d0+.03,.7],[d0-.02,bot+.05],[d0-.06,bot],[d1+.02,bot]]);D.gap([[d1,belt(d1)+.0],[d1-.01,bot]]);
  if(P.van){D.gap([[d1,bot],[d2+.02,bot],[d2,bot+.05],[d2,S.H-.22],[d1,S.H-.22]]);D.line([[d2-.02,belt(0)-.06],[S.e1+.25,belt(0)-.06]],.022,'rgba(10,10,10,.8)');D.gap([[d1+.02,belt(d1)+.02],[d1+.02,S.H-.2]])}
  else{const y=Math.sqrt(Math.max(0,R*R-(d2-.1-wr)**2))+P.r;D.gap([[d1,bot],[d2+.28>wr+R?d2+.05:wr+R+.02,bot],[wr+R*.93,P.r+R*.37],[wr+R*.6,P.r+R*.8],[d2-.03,Math.max(y,.72)],[d2,belt(d2)]])}
  for(const x of P.van?[d1+.16,d1-.2]:[d1+.13,d2+.17]){const y=.18+.868*(belt(x)-.18)-.075;D.ell(x,y,.10,.032,'rgba(0,0,0,.42)');D.box(x-.088,y-.006,x+.088,y+.02,P.van?'#17191b':'#f4f4f4',P.van?NO:PT,.012)}
  if(!P.ev){D.line([[wr-.0,.80],[wr+.0,.80]],.001,'#000');const fx=wr-.02,fy=belt(fx)-.2;D.c[0].beginPath();D.c[0].arc(fx,fy,.078,0,7);D.c[0].lineWidth=.007;D.c[0].strokeStyle='rgba(10,10,10,.8)';D.c[0].stroke()}
  D.gap([[d0+.01,belt(d0)-.02],[mix(d0,S.e0,.55),belt(mix(d0,S.e0,.55))-.005]],.006);D.gap([[S.e0-.36,P.lamp[0]-.02],[P.wx[0]+R*.8,P.lamp[0]-.06]],.006);D.gap([[S.e1+.38,P.tail[0]-.02],[wr-R*.8,P.tail[0]-.06]],.006);
  // lamps going round the corners
  {const[y0,y1,,w]=P.lamp,x=S.e0;D.poly([[x+.1,y0],[x+.1,y1],[x-w,y1+.035],[x-w*.72,y0+.03]],'#15181b',NO,.02);D.line([[x,y0+.03],[x-w*.6,y0+.052]],.018,'#eef4f8',LP);D.ell(x-w*.85,y1+.008,.035,.012,'#ff9a10',LP)}
  {const[y0,y1,,w]=P.tail,x=S.e1;if(P.van)D.box(x-.1,y0,x+w,y1,'#8c0d10',LP,.01);else{D.poly([[x-.1,y0],[x-.1,y1],[x+w*.9,y1-.004],[x+w*.6,y0+.02]],'#5a0709',NO,.02);D.line([[x-.1,y1-.035],[x+w*.68,y1-.035]],.03,'#d01418',LP);D.line([[x-.1,y0+.035],[x+w*.45,y0+.04]],.018,'#ff8a10',LP)}}
}
// strips: along = metres along the outline, across = distance from the middle line
function carFront(D,P,S,F){const Y=F.y,z=F.z,[y0,y1,zi,]=P.lamp,bk='#0c0e10';D.grad(0,1.1,'rgba(255,255,255,0)','rgba(255,255,255,0)');
  const ye=Y(y1+.02);D.box(-.1,-.1,Y(P.low[0]),2,'#15171a',NO);D.box(Y(P.low[0]),0,Y(P.low[1]),P.low[2],bk,NO,.03);for(let u=Y(P.low[0])+.03;u<Y(P.low[1])-.01;u+=.035)D.line([[u,0],[u,P.low[2]-.03]],.008,'#2a2d30',NO);
  D.box(Y(P.low[0]+.02),P.low[2]+.06,Y(P.low[1]-.02),P.W*.9,'#101214',NO,.03);D.ell(Y((P.low[0]+P.low[1])/2),P.low[2]+.14,.03,.035,'#cfd6da',NO);
  if(P.grille[1]){const[g0,g1,gz]=P.grille;D.poly([[Y(g0),-.1],[Y(g0),gz*.86],[Y(g1),gz],[Y(g1),-.1]],bk,NO,.02);for(let u=Y(g0)+.02;u<Y(g1)-.01;u+=.03)D.line([[u,0],[u,gz*.9]],.006,'#34383b',NO);D.line([[Y(g1)-.004,0],[Y(g1)-.004,gz]],.012,'#b9bec1',NO);D.ell((Y(g0)+Y(g1))/2+.01,0,.042,.042,'#c6cacd',NO);D.ell((Y(g0)+Y(g1))/2+.01,0,.03,.03,'#1c1f22',NO)}
  else{D.line([[Y(y0)-.01,0],[Y(y0)-.01,zi]],.01,'rgba(10,10,10,.8)')}
  {const a=Y(y0),b=Y(y1);D.poly([[a+.015,zi],[a,2],[b,2],[b,zi+.03]],'#121518',NO,.02);for(const q of[.13,.27]){D.ell((a+b)/2+.008,zi+q,(b-a)*.34,.052,'#31373c',NO);D.ell((a+b)/2+.008,zi+q,(b-a)*.25,.036,'#f4f8fb',LP)}D.line([[a+.022,zi+.05],[a+.022,2]],.016,'#e8f0f6',LP);D.ell(b-.02,zi+.38,.012,.05,'#ff9a10',LP)}
  // bonnet
  const c=F.c;D.gap([[ye+.02,0],[ye+.02,zi+.05],[ye+.12,z(ye+.12)-.10],[c-.03,z(c)-.09]],.008);D.line([[ye+.15,zi*.75],[c-.08,zi*1.15]],.03,'rgba(40,44,48,.12)');
  // windscreen and wipers
  const r=F.r;D.box(c-.05,0,c+.035,z(c)-.045,'#0e1012',NO);const g=[];for(let i=0;i<=8;i++){const t=mix(c+.02,r-.03,i/8);g.push([t,z(t)-.055])}D.poly([[c+.02,-.1],...g,[r-.03,-.1]],'#06080a',NO,.03);const g2=g.map(([t,q])=>[cl(t,c+.05,r-.07),q-.03]);D.poly([[c+.05,-.1],...g2,[r-.07,-.1]],'#0a0d0f',GL,.03);D.box(r-.16,-.1,r-.05,.07,'#08090a',NO,.02);
  D.line([[c+.03,.1],[c+.075,.62]],.016,'#101214',NO);if(P.van||1)D.line([[c+.02,z(c)-.2],[c+.06,.02]],.012,'#101214',NO)}
function carRear(D,P,S,F){const Y=F.y,z=F.z,[y0,y1,zi]=P.tail,r=F.r,c=F.c;D.box(-.1,-.1,Y(P.clad?.5:.36),2,'#16181a',NO);D.ell(Y(.44),P.W*.68,.02,.07,'#7a1014',NO);
  D.gap([[Y(P.van?.56:.60)-.02,0],[Y(P.van?.56:.60)-.02,P.W*.74],[Y(y0),P.W*.77]],.007);
  if(P.van){const g=[[Y(belt2(P)+.10),.07],[Y(belt2(P)+.10),z(r)-.14],[Y(S.H-.25),z(r)-.16],[Y(S.H-.25),.07]];D.poly(g,'#0a0d0f',GL,.03);D.gap([[Y(.54),0],[Y(S.H-.1),0]],.014);D.box(Y(.9),.05,Y(1.08),.09,'#15171a',NO,.01);D.gap([[Y(.56),P.W*.8],[Y(S.H-.1),P.W*.8]],.008)}
  else{const g=[];for(let i=0;i<=8;i++){const t=mix(c+.03,r-.02,i/8);g.push([t,z(t)-.07])}D.poly([[c+.03,-.1],...g,[r-.02,-.1]],'#07090b',NO,.03);D.poly([[c+.055,-.1],...g.map(([t,q])=>[cl(t,c+.055,r-.06),q-.03]),[r-.06,-.1]],'#0a0d0f',GL,.03);D.line([[c+.05,0],[c+.09,.34]],.014,'#101214',NO);D.box(r+.01,-.1,r+.035,.13,'#a01013',LP)}
  if(P.van)D.box(Y(y0),zi,Y(y1),2,'#a51114',LP,.01).box(Y(y0)+.02,zi,Y(y0)+.10,2,'#aeb4b6',NO).box(Y(y0)+.11,zi,Y(y0)+.2,2,'#ff8a10',LP);
  else{const a=Y(y0),b=Y(y1);D.poly([[a+.02,zi+.03],[a,2],[b,2],[b,zi]],'#4a0608',NO,.02);D.line([[b-.035,zi+.03],[b-.035,2]],.032,'#d81418',LP);D.line([[a+.04,zi+.05],[a+.035,zi+.17]],.024,'#9fa5a8',NO);D.line([[a+.035,zi+.2],[a+.035,2]],.02,'#ff8a10',LP);if(P.ev)D.line([[b-.03,0],[b-.03,zi+.1]],.02,'#d81418',LP);D.ell((a+b)/2+.01,0,.04,.04,'#c6cacd',NO)}
  D.poly([[Y(.60),-.1],[Y(.60),.31],[Y(.74),.33],[Y(.74),-.1]],'rgba(0,0,0,.3)')}
const belt2=P=>P.belt[1];
// buses: white with a green lower part; right = doors
function busSide(D,P,S,right){const h=S.h0,e=S.h1,G='#74b72b',bk='#0a0c0e',y0=1.02,y1=2.52;D.box(-9,-.1,9,4,'#f1f2ef',PT);D.c[0].fillStyle=G;D.c[0].beginPath();D.c[0].moveTo(-9,-.1);D.c[0].lineTo(-9,1.0);D.c[0].lineTo(P.cab?h-2.6:9,1.0);D.c[0].quadraticCurveTo(P.cab?h-1.2:9,.95,P.cab?h-.9:9,.2);D.c[0].lineTo(9,-.1);D.c[0].fill();D.grad(.2,.75,'rgba(30,30,28,.5)','rgba(255,255,255,0)');D.box(-9,0,9,.36,'#22251f',NO);
  for(const w of P.wx)D.ell(w,P.r,P.r+.12,P.r+.12,'#15171a',NO);D.box(e+.1,y0,h-(P.cab?.2:.1),y1,bk,NO,.06);
  const ds=right?P.hx>5.5?[4.85,.75,-4.1]:P.hx>5?[4.05,.2,-4.2]:[1.9]:[];const cut=x=>ds.some(d=>Math.abs(x-d)<.75);
  for(let x=h-(P.cab?1.35:.25),i=0;x>e+.5;i++){const w=i==0&&P.cab?1.0:1.42;let a=x,b=x-w;const d=ds.find(d=>a>d-.72&&b<d+.72);if(d!==undefined){if(a-(d+.72)>.3)D.box(d+.74,y0+.06,a,y1-.06,'#0a0d0f',GL,.05);x=d-.76;continue}b=Math.max(b,e+.25);D.box(b,y0+.06,a,y1-.06,'#0a0d0f',GL,.05);D.line([[b+.04,y1-.42],[a-.04,y1-.42]],.014,'#14171a',NO);x=b-.05}
  for(const d of ds){D.box(d-.68,.36,d+.68,2.62,'#14171a',NO,.03);for(const s of[-1,1])D.box(d+s*.345-.29,.47,d+s*.345+.29,2.52,'#0a0d0f',GL,.05);D.line([[d,.37],[d,2.6]],.02,'#000',NO);D.line([[d-.1,1.0],[d-.1,1.7]],.02,'#e0b020',NO).line([[d+.1,1.0],[d+.1,1.7]],.02,'#e0b020',NO)}
  for(let x=h-1.3;x>e+.6;x-=1.5)if(!cut(x)&&!P.wx.some(w=>Math.abs(w-x)<.8))D.gap([[x,.38],[x,y0-.01]],.01);D.line([[e+.1,2.66],[h-.5,2.66]],.008,'rgba(0,0,0,.25)');
  if(right&&P.cab)D.box(h-3.3,2.56,h-2.1,2.80,'#08090a',NO,.02).text('10  Centrum',h-2.7,2.68,.15,'#ffa51e',LP);if(!right)D.c[0].globalAlpha=1,D.box(e+.4,.42,e+1.6,.9,'rgba(20,24,20,.35)');
  for(let x=h-1.1;x>e;x-=2.9)D.ell(x,.62,.04,.022,'#ff8a10',NO)}
function busFront(D,P,S,F){const Y=F.y,G='#74b72b';D.box(-1,-.1,9,2,'#f1f2ef',PT);if(!P.cab){D.box(-1,-.1,9,2,'#0c0e10',NO);return}D.box(-1,-.1,Y(.36),2,'#22251f',NO);D.box(Y(.44),0,Y(.56),.5,'#16181a',NO,.02);D.poly([[Y(1.06),-.1],[Y(1.06),.9],[Y(1.25),2],[Y(2.80),2],[Y(2.80),-.1]],'#090b0d',NO);D.poly([[Y(1.12),-.1],[Y(1.12),.92],[Y(1.3),1.08],[Y(2.40),1.12],[Y(2.40),-.1]],'#0a0d0f',GL,.05);
  D.box(Y(2.46),-.1,Y(2.76),.92,'#050607',NO,.02);D.poly([[Y(.64),.62],[Y(.60),1.12],[Y(.86),1.18],[Y(.88),.66]],'#14171a',NO,.04);for(const q of[.74,.92])D.ell(Y(.74),q,.062,.062,'#eef4f8',LP);D.line([[Y(.64),.66],[Y(.64),1.1]],.02,'#e8f0f6',LP);D.ell(Y(.74),1.07,.05,.035,'#ff9a10',LP);D.ell(Y(.95),0,.06,.06,'#b9bec1',NO);D.line([[Y(1.1),.05],[Y(1.2),.95]],.018,'#15171a',NO)}
function busRear(D,P,S,F){const Y=F.y;D.box(-1,-.1,9,2,'#f1f2ef',PT);if(P.bow[1]==0){D.box(-1,-.1,9,2,'#0c0e10',NO);return}D.box(-1,-.1,Y(1.0),2,'#74b72b',PT);D.box(-1,-.1,Y(.42),2,'#22251f',NO);D.box(Y(1.7),-.1,Y(2.5),.95,'#0a0d0f',GL,.06);D.box(Y(.62),-.1,Y(1.35),.8,'rgba(0,0,0,.16)');for(let y=.68;y<1.3;y+=.07)D.line([[Y(y),0],[Y(y),.74]],.012,'rgba(0,0,0,.5)');D.gap([[Y(.55),0],[Y(.55),.86],[Y(1.5),.86],[Y(1.5),0]],.01);
  D.ell(Y(.92),1.03,.075,.06,'#d01418',LP).ell(Y(1.10),1.03,.075,.06,'#ff8a10',LP).ell(Y(1.28),1.03,.075,.06,'#d01418',LP).ell(Y(2.75),.8,.03,.06,'#d01418',LP)}
// trams: cream body, black window side, black face with a cream frame
const CR='#efeadb',RD='#c8242c';
function tramSide(D,P,S){const h=S.h0,e=S.h1,bk='#0a0c0e';D.box(-9,-.1,9,4,CR,PT);D.grad(.2,.7,'rgba(40,36,30,.4)','rgba(255,255,255,0)');D.box(-9,0,9,.30,'#1b1d1f',NO);const y0=.98,y1=2.92;D.box(-9,y0,P.cab?h-1.5:9,y1,bk,NO);if(P.cab)D.poly([[h-1.6,y0],[h-1.28,y0],[h-1.72,y1],[h-2.2,y1]],bk,NO,.02);D.line([[-9,3.06],[9,3.06]],.01,'rgba(0,0,0,.3)');
  const ds=P.cab?[.95]:P.bog?[]:[0];const win=(a,b)=>{D.box(a,y0+.08,b,y1-.1,'#0a0d0f',GL,.05);D.line([[a+.03,2.35],[b-.03,2.35]],.012,'#14171a',NO)};
  if(P.cab){D.poly([[h-1.78,y0+.08],[h-1.42,y0+.08],[h-1.72,2.5],[h-1.98,2.72],[h-2.08,2.72],[h-2.08,y0+.08]],'#0a0d0f',GL,.03);win(-1.35,.16);win(-2.95,-1.42);win(e+.18,-3.02)}else if(P.bog){win(.05,2.6);win(-2.6,-.05)}else{win(.78,2.55);win(-2.55,-.78)}
  for(const d of ds){D.box(d-.72,.34,d+.72,2.84,'#101315',NO,.02);for(const s of[-1,1])D.box(d+s*.355-.30,.48,d+s*.355+.30,2.74,'#0a0d0f',GL,.05);D.line([[d,.35],[d,2.82]],.022,'#000',NO);D.box(d+.74,y0,d+.84,2.84,RD,PT);D.ell(d+.79,1.25,.03,.03,'#e9e9e2',NO)}
  for(let x=-2.4;x<3;x+=1.6)if(!ds.some(d=>Math.abs(x-d)<.85))D.gap([[x,.3],[x,y0]],.01);D.box(e-.1,-.1,e+.07,4,'#0c0e10',NO);if(!P.cab)D.box(h-.07,-.1,h+.1,4,'#0c0e10',NO)}
function tramFront(D,P,S,F){const Y=F.y;D.box(-1,-.1,9,2,CR,PT);if(!P.cab){D.box(-1,-.1,9,2,'#0c0e10',NO);return}D.box(-1,-.1,Y(.34),2,'#1b1d1f',NO);D.poly([[Y(.98),-.1],[Y(.98),.72],[Y(1.25),.93],[Y(2.9),1.02],[Y(3.14),.9],[Y(3.14),-.1]],'#080a0c',NO,.1);D.poly([[Y(1.08),-.1],[Y(1.08),.68],[Y(1.3),.86],[Y(2.52),.95],[Y(2.52),-.1]],'#0a0d0f',GL,.08);D.box(Y(2.62),-.1,Y(2.92),.66,'#050607',NO,.02);
  D.poly([[Y(.68),.74],[Y(.66),1.2],[Y(.86),1.25],[Y(.90),.8]],'#14171a',NO,.03);D.ell(Y(.77),.88,.05,.07,'#f2f6f8',LP).ell(Y(.77),1.03,.045,.05,'#f2f6f8',LP).ell(Y(.77),1.15,.045,.03,'#ff9a10',LP);D.gap([[Y(.58),0],[Y(.58),1.25]],.01);D.ell(Y(.84),0,.03,.09,RD,NO)}
function railSide(D,P,S){const h=S.h0,e=S.h1;D.box(-19,-.1,19,5,'#c9cdd0',PT);D.box(-19,0,19,.75,'#23262a',NO);D.box(-19,.95,19,1.2,'#23384f',PT);D.box(-19,1.75,P.cab?h-1.9:19,2.85,'#0b0e11',NO);for(let x=e+.9;x<h-(P.cab?2.6:1);x+=1.7)D.box(x-.7,1.85,x+.7,2.75,'#0a0d0f',GL,.06);for(const d of P.cab?[-4.6,4.2]:[-4.6,4.6]){D.box(d-.75,.8,d+.75,3.1,'#8f2430',PT,.03);for(const s of[-1,1])D.box(d+s*.37-.27,1.6,d+s*.37+.27,2.8,'#0a0d0f',GL,.06);D.gap([[d,.8],[d,3.1]],.02)}if(P.cab)D.poly([[h-1.7,1.9],[h-1.0,1.9],[h-1.35,2.8],[h-1.7,2.8]],'#0a0d0f',GL,.05)}
function railFront(D,P,S,F){const Y=F.y;D.box(-1,-.1,9,2,P.cab?'#8f2430':'#0c0e10',P.cab?PT:NO);if(!P.cab)return;D.box(-1,-.1,Y(.8),2,'#23262a',NO);D.box(Y(1.75),-.1,Y(3.1),1.02,'#0a0d0f',GL,.1);D.ell(Y(1.35),.95,.09,.13,'#f2f6f8',LP)}
const WHL={};
function rims(s,c1,c2){for(let k=0;k<5;k++){const D=new View(s,-1,1,2,2,80).on(c1,c2),c=D.c[0];D.box(-1.1,-1.1,1.1,1.1,'#0b0c0d',NO);const M=k==4?'#8d9294':['#9da2a5','#b4b8bb','#c0c4c6','#3b3f43'][k];
    if(k==4){D.ell(0,0,1,1,'#c4c8c9',NO);D.ell(0,0,.86,.86,'#85898b',NO);for(let i=0;i<8;i++){const a=i*PI/4;D.ell(Math.cos(a)*.6,Math.sin(a)*.6,.13,.13,'#131516',NO)}for(let i=0;i<10;i++){const a=i*PI/5;D.ell(Math.cos(a)*.34,Math.sin(a)*.34,.04,.04,'#dfe2e3',NO)}D.ell(0,0,.24,.24,'#a3a7a9',NO)}
    else{D.ell(0,0,1,1,M,NO);D.ell(0,0,.92,.92,'#17191b',NO);D.ell(0,0,.62,.62,'#4c5053',NO);D.ell(0,0,.56,.56,'#25282a',NO);const n=[7,5,10,5][k];for(let i=0;i<n;i++){const a=i/n*2*PI,pt=(r,o)=>[Math.cos(a+o)*r,Math.sin(a+o)*r];if(k==1){for(const q of[-1,1])D.poly([pt(.16,q*.5),pt(.95,q*.27),pt(.95,q*.13),pt(.16,q*.05)],M,NO)}else if(k==3){D.poly([pt(.15,-.7),pt(.95,-.34),pt(.95,.2),pt(.5,.08),pt(.15,.7)],M,NO);D.line([pt(.3,-.2),pt(.9,-.25)],.03,'#9a9fa2',NO)}else{const w=k==2?.075:.13;D.poly([pt(.15,-w*3),pt(.95,-w),pt(.95,w),pt(.15,w*3)],M,NO);D.line([pt(.25,w*.9),pt(.93,w*.95)],.02,'rgba(0,0,0,.45)')}}D.ell(0,0,.20,.20,M,NO);for(let i=0;i<5;i++){const a=i*1.2566+.3;D.ell(Math.cos(a)*.13,Math.sin(a)*.13,.025,.025,'#1b1d1f',NO)}D.ell(0,0,.07,.07,'#44484b',NO);c.beginPath();c.arc(0,0,.95,0,7);c.lineWidth=.03;c.strokeStyle='rgba(255,255,255,.35)';c.stroke()}D.off();WHL[k]=D}}
function paintAll(){const k=matchMedia('(pointer:coarse)').matches?.5:1,s={x:0,y:0,h:0},job=[];
  // first the layout (to know the height), then the drawing
  for(const n of IDX){const P=KIND[n];if(P.same)continue;const S=P.S=shape(P),t=arcs(S),px=P.px||196,f={};P.px_=px;
    const roofI=(q)=>{const X=P.top[q][0];let b=0,m=1e9;S.ch.forEach((p,i)=>{const d=Math.hypot(p[0]-X,p[1]-P.top[q][1]);if(d<m){m=d;b=i}});return b};const L=t.at(-1),n0=S.ch.length;
    const at=(tab,y)=>{for(let i=0;i<tab.length-1;i++)if(tab[i][1]<=y&&tab[i+1][1]>y)return mix(tab[i][0],tab[i+1][0],(y-tab[i][1])/(tab[i+1][1]-tab[i][1]));return tab.at(-1)[0]};
    const mk=(dir)=>{const q=S.ch.map((p,i)=>[dir?L-t[i]:t[i],p[1],p[0]]);if(dir)q.reverse();const big=P.cab!==undefined;let m=q.findIndex(p=>p[1]>S.H-.02);const i1=big?m:dir?q.findIndex(p=>p[2]>P.top[P.rw[0]][0]+.02):q.findIndex(p=>p[2]<P.top[P.ws[1]+1][0]-.02);const end=q[Math.max(1,i1)][0]+.02;
      const z=T=>{let i=0;while(i<q.length-2&&q[i+1][0]<T)i++;const u=(T-q[i][0])/(q[i+1][0]-q[i][0]),x=mix(q[i][2],q[i+1][2],u),y=mix(q[i][1],q[i+1][1],u);return S.w(x-S.bow(x),y)};
      const o={end,y:y=>at(q,y),z};if(!big){const a=dir?P.rw[1]:P.ws[1]-1,b=dir?P.rw[0]:P.ws[1]+0;const I=i=>{const j=roofI(i);return dir?L-t[j]:t[j]};o.c=I(a);o.r=dir?I(b):I(P.ws[1])+.0;}return o};
    const F=P.F=mk(0),R_=P.R=mk(1);if(P.cab===undefined){F.c=t[roofI(5)];F.r=t[roofI(6)]}
    const sd=[S.h1-.02,S.H+.04,S.h0-S.h1+.04,S.H-.06,px],V=P.v={};job.push([V,'s',sd]);if(P.two)job.push([V,'s2',sd]);job.push([V,'f',[-.01,P.W+.04,F.end+.03,P.W+.07,px]],[V,'r',[-.01,P.W+.04,R_.end+.03,P.W+.07,px]])}
  job.sort((a,b)=>b[2][3]*b[2][4]-a[2][3]*a[2][4]);{const L=[];for(const[V,k,a]of job){const w=Math.ceil(a[2]*a[4])+6,h=Math.ceil(a[3]*a[4])+6;let r=L.find(q=>q.x+w<=TW&&q.h>=h);if(!r)L.push(r={x:0,y:s.y,h}),s.y+=h;V[k]=new View({x:r.x,y:r.y,h:0},...a);r.x+=w}s.max=s.y}
  const rs={...s},probe={...s};for(let i=0;i<5;i++)new View(probe,-1,1,2,2,80);const sw=new View(probe,0,1,4,1,80),pl=new View(probe,-.27,.07,.54,.14,400),ds=new View(probe,-.95,.16,1.9,.32,110);
  const H=Math.ceil(probe.max/64)*64;A={h:H};const cv=[0,1].map(()=>{const c=document.createElement('canvas');c.width=TW;c.height=H;return c}),[c1,c2]=cv.map(c=>c.getContext('2d'));c2.fillStyle=PT;c2.fillRect(0,0,TW,H);c1.fillStyle='#fff';c1.fillRect(0,0,TW,H);
  for(const n of IDX){const P=KIND[n];if(P.same)continue;const S=P.S,V=P.v,d=(v,f,...a)=>{v.on(c1,c2);f(v,P,S,...a);v.off()};if(P.bus){d(V.s,busSide,false);d(V.s2,busSide,true);d(V.f,busFront,P.F);d(V.r,busRear,P.R)}else if(P.tram){d(V.s,tramSide);d(V.f,tramFront,P.F);d(V.r,(D)=>D.box(-1,-.1,9,2,'#0c0e10',NO),P.R)}else if(P.rail){d(V.s,railSide);d(V.f,railFront,P.F);d(V.r,(D)=>D.box(-1,-.1,9,2,'#0c0e10',NO),P.R)}else{d(V.s,carSide);d(V.f,carFront,P.F);d(V.r,carRear,P.R)}}
  {const q={...rs};rims(q,c1,c2)}
  sw.on(c1,c2);[['#fff',PT],['#141618',NO],['#111213',NO],['#a8adb0',NO],['#050607',NO],['#0a0d0f',GL],['#54595c',NO],['#3a3d40',NO]].forEach(([f,k],i)=>{sw.box(i*.5,0,i*.5+.5,1,f,k)});sw.off();const nm=['paint','plastic','tyre','alu','dark','glass','grey','roof'];nm.forEach((n,i)=>SW[n]=sw.uv(i*.5+.25,.5));
  pl.on(c1,c2);pl.box(-.3,-.1,.3,.1,'#c9202a',NO);pl.box(-.25,-.05,.25,.05,'#f4f4ef',NO);pl.text('XX 00 000',0,0,.085,'#17181a');pl.off();A.plate=pl;ds.on(c1,c2);ds.box(-1,-.2,1,.2,'#050607',NO);ds.text('10  Centrum',0,0,.25,'#ffa51e',LP,'center','700');ds.off();A.disp=ds;
  const fin=cv.map((c,i)=>{let q=c;if(k<1){q=document.createElement('canvas');q.width=TW*k;q.height=H*k;q.getContext('2d').drawImage(c,0,0,q.width,q.height)}const t=new THREE.CanvasTexture(q);t.colorSpace=i?THREE.NoColorSpace:THREE.SRGBColorSpace;t.anisotropy=8;return t});A.t=fin;if(k<1)for(const c of cv)c.width=c.height=1;return A}
// ---------- mesh ----------
class Mesh_{constructor(){this.p=[];this.u=[];this.w=[];this.n=[]}
  tri(a,b,c,ua,ub,uc,W=[0,0,0,0]){this.p.push(...a,...b,...c);this.u.push(...ua,...ub,...uc);this.w.push(...W,...W,...W)}
  quad(a,b,c,d,ua,ub,uc,ud,W){this.tri(a,b,c,ua,ub,uc,W);this.tri(a,c,d,ua,uc,ud,W)}
  geo(g,uv,m,W=[0,0,0,0]){g=g.index?g.toNonIndexed():g;if(m)g.applyMatrix4(m);const P=g.attributes.position.array,V=g.attributes.uv.array;for(let i=0;i<P.length/3;i++){this.p.push(P[i*3],P[i*3+1],P[i*3+2]);const q=typeof uv=='function'?uv(V[i*2],V[i*2+1]):uv;this.u.push(...q);this.w.push(...W)}return this}
  box(w,h,d,x,y,z,uv,r){const g=new THREE.BoxGeometry(w,h,d);if(r)g.rotateZ(r);return this.geo(g.translate(x,y,z),uv)}
  // soft normals, but hard edges where faces meet at more than about 40 degrees
  done(id,crease=.74){const P=this.p,n=P.length/9,N=new Float32Array(n*9),F=new Float32Array(n*3),FL=new Float32Array(n),M=new Map,key=i=>Math.round(P[i*3]*2e3)*67867967+Math.round(P[i*3+1]*2e3)*86028121e-3*1e3+Math.round(P[i*3+2]*2e3)*15485863;
    for(let t=0;t<n;t++){const o=t*9,ax=P[o+3]-P[o],ay=P[o+4]-P[o+1],az=P[o+5]-P[o+2],bx=P[o+6]-P[o],by=P[o+7]-P[o+1],bz=P[o+8]-P[o+2];F[t*3]=ay*bz-az*by;F[t*3+1]=az*bx-ax*bz;F[t*3+2]=ax*by-ay*bx;FL[t]=Math.hypot(F[t*3],F[t*3+1],F[t*3+2]);for(let k=0;k<3;k++){const q=key(t*3+k);(M.get(q)||M.set(q,[]).get(q)).push(t)}}
    const p=[],u=[],w=[],nn=[],I=[],S=new Map;for(let t=0;t<n;t++){const fx=F[t*3],fy=F[t*3+1],fz=F[t*3+2],fl=FL[t];if(fl<1e-9)continue;for(let k=0;k<3;k++){const i=t*3+k,q=key(i);let x=0,y=0,z=0;for(const s of M.get(q)){const a=F[s*3],b=F[s*3+1],c=F[s*3+2],l=FL[s];if(l>1e-9&&(a*fx+b*fy+c*fz)/(l*fl)>crease){x+=a;y+=b;z+=c}}const l=Math.hypot(x,y,z)||1;x/=l;y/=l;z/=l;
      let E=S.get(q);if(!E)S.set(q,E=[]);const U0=this.u[i*2],V0=this.u[i*2+1];let v=-1;for(const e of E)if(Math.abs(u[e*2]-U0)+Math.abs(u[e*2+1]-V0)<1e-4&&nn[e*3]*x+nn[e*3+1]*y+nn[e*3+2]*z>.9995){v=e;break}if(v<0){E.push(v=p.length/3);p.push(P[i*3],P[i*3+1],P[i*3+2]);nn.push(x,y,z);u.push(U0,V0);w.push(this.w[i*4],this.w[i*4+1],this.w[i*4+2],this.w[i*4+3])}I.push(v)}}
    const g=new THREE.BufferGeometry(),f=(a,s)=>new THREE.Float32BufferAttribute(a,s);g.setAttribute('position',f(p,3));g.setAttribute('normal',f(nn,3));g.setAttribute('uv',f(u,2));g.setAttribute('wh',f(w,4));g.setAttribute('vt',f(new Float32Array(p.length/3).fill(id),1));g.setIndex(I);return g}}
function build(name,lod){const P=KIND[name],S=shape(P,lod),B=new Mesh_,K=P.same?KIND[P.same]:P,V=K.v,S0=K.S,F=K.F,Rr=K.R,t0=arcs(S0),L0=t0.at(-1),big=P.cab!==undefined;
  // columns: outline points, wheel arches, and a few in between
  const inv=X=>{let a=S.h1,b=S.h0;for(let i=0;i<24;i++){const m=(a+b)/2;m-S.bow(m)<X?a=m:b=m}return(a+b)/2},xs=[];const nA=[11,6,4][lod];for(const w of P.wx){const R=P.r+(P.bus?.09:.05);for(let k=0;k<=nA;k++)xs.push(inv(w+Math.cos(k/nA*PI)*R*(k==0||k==nA?1.0005:1)))}
  for(const w of P.bog||[]){const q=P.rail?1.5:1.25;for(const d of[-q-.01,-q,q,q+.01])xs.push(w+d)}for(let x=S.h1+.3,st=(big?[.9,2,9]:[.16,.34,9])[lod];x<S.h0-.3;x+=st)xs.push(x);
  const full=[];for(let i=0;i<S.ch.length;i++){full.push([...S.ch[i],i]);if(i==S.ch.length-1)break;const p=S.ch[i],q=S.ch[i+1],lo=Math.min(p[0],q[0]),hi=Math.max(p[0],q[0]);xs.filter(x=>x>lo+.004&&x<hi-.004).sort((a,b)=>q[0]>p[0]?a-b:b-a).forEach((x,j,a)=>{if(j&&Math.abs(x-a[j-1])<.004)return;full.push([x,mix(p[1],q[1],(x-p[0])/(q[0]-p[0])),i+.5])})}
  const fa=full.findIndex(p=>p[2]==S.a),fb=full.findIndex(p=>p[2]==S.b);
  // where a point of the outline lies along the full-detail outline
  const arc=p=>{let m=1e9,r=0;for(let i=0;i<S0.ch.length-1;i++){const a=S0.ch[i],b=S0.ch[i+1],dx=b[0]-a[0],dy=b[1]-a[1],l=dx*dx+dy*dy,u=cl(((p[0]-a[0])*dx+(p[1]-a[1])*dy)/l,0,1),d=Math.hypot(a[0]+dx*u-p[0],a[1]+dy*u-p[1]);if(d<m){m=d;r=t0[i]+u*Math.sqrt(l)}}return r};
  const Q=[[0,.3,.55,.74,.86,.94,1],[0,.5,.84,1],[0,1]][lod],row=full.map((p,i)=>{const bot=i<fa||i>fb,Xe=p[0]-S.bow(p[0]),e=S.er(p[0])*(bot?-.5:1),ye=p[1]-e,Z=S.w(Xe,ye),fr=p[0]>S.h0-.95?S.bow(p[0]):S.bow(p[0]);return{t:arc(p),Xe,ye,Z,q:Q.map(s=>[p[0]-fr*s**2.4,p[1]-e*s**7+(bot||big&&(i<fa+6||i>fb-6)?0:(big?.05:.022)*(1-s*s)*ss(0,.4,Math.min(S.h0-p[0],p[0]-S.h1))),Z*s])}});
  const pa=SW.paint,uvA=(r,z,zone)=>zone==1?V.f.uv(cl(r.t,0,F.end),z):zone==2?V.r.uv(cl(L0-r.t,0,Rr.end),z):big&&!P.rail?SW.grey:pa;
  for(let i=0;i<row.length-1;i++){const a=row[i],b=row[i+1],zone=(a.t+b.t)/2<F.end?1:L0-(a.t+b.t)/2<Rr.end?2:0;for(let k=0;k<Q.length-1;k++)for(const s of[1,-1]){const m=p=>[p[0],p[1],p[2]*s],A_=m(a.q[k]),B_=m(a.q[k+1]),C_=m(b.q[k+1]),D_=m(b.q[k]),u=[uvA(a,a.q[k][2],zone),uvA(a,a.q[k+1][2],zone),uvA(b,b.q[k+1][2],zone),uvA(b,b.q[k][2],zone)];s<0?B.quad(A_,B_,C_,D_,...u):B.quad(A_,D_,C_,B_,u[0],u[3],u[2],u[1])}}
  // sides
  const T=row.slice(fa,fb+1),bf=row.slice(0,fa+1).map(r=>[r.Xe,r.ye]).reverse(),br=row.slice(fb).map(r=>[r.Xe,r.ye]),fx=bf.at(-1)[0],rx=br.at(-1)[0],fl=bf.at(-1)[1],low=X=>{let y=X>fx?ip(bf,X):X<rx?ip([...br].reverse(),X):!big&&X>P.wx.at(-1)?bf.at(-1)[1]:mix(br.at(-1)[1],bf.at(-1)[1],big?(X-rx)/(fx-rx):0);return Math.max(y,S.arch(X))};
  const C0=T.map(r=>r.Xe);for(const r of[...row.slice(0,fa),...row.slice(fb+1)])C0.push(r.Xe);const TE=T.map(r=>[r.Xe,r.ye]),cols=[...new Set(C0)].sort((a,b)=>b-a);
  const vb=big?[[0,.25,1],[0,1],[0,1]][lod]:[[0,.08,.16,.28,.42,.62,.76,.82,.87,.905,.94,.97,1],[0,.16,.5,.87,1],[0,.5,1]][lod],vt=big?[[.3,.65,.85,1],[.6,1],[1]][lod]:[[.3,.62,.85,1],[.6,1],[1]][lod];
  const col=cols.map(X=>{const yt=ip(TE,X),yl=Math.min(low(X),yt),yb=Math.max(yl,Math.min(mix(P.belt[0],P.belt[1],(S.h0-X)/(S.h0-S.h1)),yt-.02)),o=[];vb.forEach((v,i)=>{o.push(Math.min(Math.max(yl,mix(.18,yb,v)),yt))});for(const k of vt)o.push(Math.max(yb,mix(yb,yt,k)));o[0]=yl;o[o.length-1]=yt;return o.map(y=>[X,y,S.w(X,y)])});
  for(let i=0;i<col.length-1;i++)for(let k=0;k<col[i].length-1;k++)for(const s of[1,-1]){const v=s>0&&V.s2?V.s2:V.s,m=p=>[p[0],p[1],p[2]*s],a=m(col[i][k]),b=m(col[i][k+1]),c=m(col[i+1][k+1]),d=m(col[i+1][k]),u=[a,b,c,d].map(p=>v.uv(p[0],p[1]));if(Math.abs(a[1]-b[1])+Math.abs(c[1]-d[1])<1e-5)continue;s>0?B.quad(a,b,c,d,...u):B.quad(a,d,c,b,u[0],u[3],u[2],u[1])}
  // floor (for the shadow) and wheel wells
  {const y=Math.max(.16,fl),z=P.W*.9;B.quad([S.h1+.3,y,-z],[S.h0-.3,y,-z],[S.h0-.3,y,z],[S.h1+.3,y,z],SW.dark,SW.dark,SW.dark,SW.dark)}
  const fl2=fl,tyreU=SW.tyre,N=[22,12,8][lod];
  const wheel=(x,z,r,w,rim,fl)=>{const s=Math.sign(z),W=[x,r,fl,z],prof=lod==0?[[.67,.5],[.70,.56],[.86,.58],[.97,.47],[1,.3],[1,-.5]]:lod==1?[[.70,.5],[.97,.5],[1,-.5]]:[[.72,.5],[1,.45]],c=i=>Math.cos(i/N*2*PI),n=i=>Math.sin(i/N*2*PI),Rv=WHL[rim];
      const pt=(i,[q,d])=>[x+c(i)*r*q,r+n(i)*r*q,z+s*d*w];for(let i=0;i<N;i++){for(let k=0;k<prof.length-1;k++){const a=pt(i,prof[k]),b=pt(i,prof[k+1]),e=pt(i+1,prof[k+1]),d=pt(i+1,prof[k]);s>0?B.quad(a,b,e,d,tyreU,tyreU,tyreU,tyreU,W):B.quad(a,d,e,b,tyreU,tyreU,tyreU,tyreU,W)}
        const rr=lod==0?[[.67,.5,.97],[.60,.40,.9],[.2,rim==4?.62:.47,.3],[0,rim==4?.62:.5,0]]:[[prof[0][0],.45,.98],[0,.45,0]];for(let k=0;k<rr.length-1;k++){const f=(i,q)=>[pt(i,q),Rv.uv(c(i)*q[2],n(i)*q[2])],a=f(i,rr[k]),b=f(i+1,rr[k]),e=f(i+1,rr[k+1]),d=f(i,rr[k+1]);s>0?B.quad(a[0],b[0],e[0],d[0],a[1],b[1],e[1],d[1],W):B.quad(a[0],d[0],e[0],b[0],a[1],d[1],e[1],b[1],W)}}};
  const wd=P.bus?.28:.205;P.wx.forEach((x,i)=>{for(const s of[1,-1]){const zo=S.w(x,P.r)-.012;wheel(x,s*(zo-wd*.58),P.r,wd,P.bus?4:P.rim,i==0&&P.fs<9?2:1);
      const R=P.r+(P.bus?.09:.05),n=[14,7,4][lod],z1=S.w(x,P.r+R)+.002,z0=z1-.34,pt=(k,z,q=R)=>{const a=k/n*PI;return[x+Math.cos(a)*q,P.r+Math.sin(a)*q,z*s]};const u=SW.dark;
      if(lod<2)for(let k=0;k<n;k++){const a=pt(k,z1),b=pt(k+1,z1),c=pt(k+1,z0),d=pt(k,z0);s>0?B.quad(a,b,c,d,u,u,u,u):B.quad(a,d,c,b,u,u,u,u);const m=[x,P.r,z0*s];s>0?B.tri(d,c,m,u,u,u):B.tri(c,d,m,u,u,u)}
      if(lod<2){const lo=Math.max(.2,fl2+.02),y=[x-R,lo,z0*s],q=[x+R,lo,z0*s],a=[x+R,P.r,z0*s],b=[x-R,P.r,z0*s];s>0?B.quad(y,q,a,b,u,u,u,u):B.quad(y,b,a,q,u,u,u,u)}
      // rim of the arch: a narrow raised lip
      if(lod==0){const lu=P.clad||P.bus?SW.plastic:pa,o=P.clad?.05:.022,h=.012;for(let k=0;k<n;k++){const zz=(kk,q)=>{const p=pt(kk,1,q);return S.w(p[0],p[1])},a=pt(k,zz(k,R)+h),b=pt(k+1,zz(k+1,R)+h),c=pt(k+1,zz(k+1,R+o)+.001,R+o),d=pt(k,zz(k,R+o)+.001,R+o);s>0?B.quad(a,d,c,b,lu,lu,lu,lu):B.quad(a,b,c,d,lu,lu,lu,lu)}}}});
  const sph=(rx,ry,rz,x,y,z,u,s=10)=>B.geo(new THREE.SphereGeometry(1,s,s>>1).scale(rx,ry,rz).translate(x,y,z),u),rod=(a,b,r,u)=>{const A_=new THREE.Vector3(...a),d=new THREE.Vector3(...b).sub(A_),g=new THREE.CylinderGeometry(r,r,d.length(),6,1).applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,1,0),d.clone().normalize()));B.geo(g.translate(A_.x+d.x/2,A_.y+d.y/2,A_.z+d.z/2),u)};
  if(!big){ // mirrors, plates, rails, aerial
    const mx=P.dlo[0]-.20,my=S.belt(mx)+.085,mz=S.w(mx,my)+.115;if(lod<2)for(const s of[-1,1]){const k=P.van?1.35:1;sph(.065,.068*k*k,.105,mx,my,s*mz,pa,lod?6:12);if(!lod)sph(.012,.056*k*k,.086,mx-.058,my,s*mz,SW.glass,12);rod([mx+.02,my-.06,s*(mz-.17)],[mx,my-.035,s*(mz-.04)],.02,SW.plastic)}
    if(lod<2)for(const[x,y,d]of[[S.h0+.012,.50,1],[S.h1-.014,P.van?.60:P.clad?.74:.67,-1]]){const q=(z,v)=>A.plate.uv(z*d*-1,v),z=.25,h=.055,u=[q(z,-h),q(-z,-h),q(-z,h),q(z,h)];const tl=d>0?0:ip([[1.2,-.02],[.6,0],[0,0]],y);const a=[x,y-h,z],b=[x,y-h,-z],c=[x+.0,y+h,-z],e=[x+.0,y+h,z];d>0?B.quad(a,b,c,e,...u):B.quad(b,a,e,c,u[1],u[0],u[3],u[2]);if(!lod)B.box(.02,.13,.53,x-d*.012,y,0,SW.plastic)}
    if(P.rr&&lod<2)for(const s of[-1,1]){const x0=P.top[6][0]-.2,x1=P.top[10][0]+.15,z=s*(P.wr-.06);let pr=null;for(let i=0;i<=6;i++){const x=mix(x0,x1,i/6),y=S.top(x)-.005+(i%6?.035:-.01);if(pr)rod(pr,[x,y,z],.014,P.clad?SW.plastic:SW.alu);pr=[x,y,z]}}
    if(lod==0&&!P.van)B.geo(new THREE.ConeGeometry(.035,.075,4).scale(2,1,.5).translate(P.top[9][0]+.05,S.top(P.top[9][0])+.05,0),pa)}
  else if(P.bus){if(lod<2){if(P.cab)for(const s of[-1,1]){const h=S.h0;rod([h-.5,2.80,s*1.12],[h+.1,2.60,s*1.34],.022,SW.plastic);B.geo(new THREE.BoxGeometry(.10,.42,.24).translate(h+.08,2.36,s*1.36),SW.plastic);B.box(.01,.36,.19,h+.025,2.36,s*1.36,SW.glass)}
      const x0=S.h0-1.4,x1=S.h1+.5;B.box((x0-x1)*.42,.24,1.5,mix(x0,x1,.25),3.14,0,SW.paint);B.box((x0-x1)*.34,.2,1.6,mix(x0,x1,.74),3.12,0,SW.grey);
      if(P.cab){const q=(z,v)=>A.disp.uv(-z*1.02,v),f=(z,y)=>[mix(S.h0-.065,S.h0-.13,(y-2.46)/.3)-P.bow[0]*(Math.abs(z)/P.W)**2.4+.012,y,z],n=lod?2:8;for(let i=0;i<n;i++){const z=mix(.9,-.9,i/n),y=mix(.9,-.9,(i+1)/n);B.quad(f(z,2.46),f(y,2.46),f(y,2.76),f(z,2.76),q(z,-.15),q(y,-.15),q(y,.15),q(z,.15))}}}}
  else{ // trams and trains: bogies, roof boxes, pantograph
    for(const w of P.bog||[]){const r=P.rail?.42:.30,q=P.rail?1.1:.9,zz=P.W-.17;for(const s of[-1,1]){if(lod<2){B.box(q*2+.5,.16,.07,w,r+.06,s*zz,SW.plastic);B.box(.34,.2,.1,w,r+.02,s*zz,SW.grey);for(const d of[-q,q])B.box(.2,.2,.1,w+d,r,s*(zz+.01),SW.grey)}for(const d of[-q,q])wheel(w+d,s*(zz-.10),r,.12,4,1)}}
    if(P.tram&&lod<2){const l=P.hx*2;B.box(l*.62,.26,1.7,P.cab?-.7:0,3.47,0,SW.paint);B.box(l*.5,.1,1.5,P.cab?-.7:0,3.63,0,SW.grey);if(P.cab)for(const s of[-1,1])B.box(.05,.16,.1,1.95,2.5,s*1.42,SW.plastic)}
    if(name=='tramB'&&lod<2){const g=SW.plastic;for(const s of[-1,1]){rod([.9,3.68,s*.5],[-.5,4.35,s*.35],.03,g);rod([-.5,4.35,s*.35],[.5,5.1,s*.3],.022,g)}rod([-.5,4.35,-.35],[-.5,4.35,.35],.025,g);for(const d of[-.12,.12])rod([.5+d,5.12,-.8],[.5+d,5.12,.8],.018,SW.alu);B.box(1.4,.1,1.1,.3,3.66,0,SW.plastic)}
    if(P.rail&&lod<2){B.box(3,.3,1.6,-2,3.95,0,SW.grey);B.box(3,.3,1.6,3,3.95,0,SW.grey)}}
  return B.done(IDX.indexOf(name))}
// bellows between two sections: a soft black ring that follows the bend
function bellows(H,W,y0){const B=new Mesh_,n=6,u=SW.plastic;for(let i=0;i<n;i++)for(const s of[1,-1]){const x=i/n-.5,x2=(i+1)/n-.5,d=i%2?0:.05,d2=i%2?.05:0,a=[x,y0,s*(W-d)],b=[x,H-d,s*(W-d)],c=[x2,H-d2,s*(W-d2)],e=[x2,y0,s*(W-d2)];s>0?B.quad(a,e,c,b,u,u,u,u):B.quad(a,b,c,e,u,u,u,u);const m=[x,H-d,0],m2=[x2,H-d2,0];s>0?B.quad(m,b,c,m2,u,u,u,u):B.quad(m,m2,c,b,u,u,u,u)}return B.done(0)}
// ---------- material ----------
let MAT=null;
function material(){const m=new THREE.MeshPhysicalMaterial({roughness:.4,metalness:.0,clearcoat:1,clearcoatRoughness:.035});const n=IDX.length,uA=[],uB=[],uS=[];for(const k of IDX){const P=KIND[k],K=P.same?KIND[P.same]:P,v=K.v.s,mode=P.rail?3:P.tram?3:P.bus?2:P.van?1:0,y=P.cab!==undefined?.9:(P.hr-1.46)+.36;uA.push(new THREE.Vector4(P.fs,P.rs,y,mode));uB.push(new THREE.Vector4(P.W*.86,K.S.H-.06,mix(...P.belt,.5),K.S.h1+(P.cab!==undefined?.1:.35)));uS.push(new THREE.Vector4(v.ox/TW,1-v.oy/A.h,v.px/TW,v.px/A.h))}
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,{vA:{value:A.t[0]},vB:{value:A.t[1]},uA:{value:uA},uB:{value:uB},uS:{value:uS},vNight:U.night,vTime:U.time});
    s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>
attribute vec4 wh,iv;attribute float vt;attribute vec2 ib;varying vec2 vUvV;varying vec4 vPo,vDo;varying vec3 vRw;
vec3 vTurn(vec3 p){float c=cos(iv.x),s=sin(iv.x);p.xy=vec2(c*p.x+s*p.y,c*p.y-s*p.x);if(wh.z>1.5){c=cos(iv.y);s=sin(iv.y);p.xz=vec2(c*p.x+s*p.z,c*p.z-s*p.x);}return p;}`)
     .replace('#include <beginnormal_vertex>','#include <beginnormal_vertex>\nif(wh.z>.5)objectNormal=vTurn(objectNormal);')
     .replace('#include <begin_vertex>',`#include <begin_vertex>
if(wh.z>.5){vec3 c=vec3(wh.x,wh.y,wh.w);transformed=c+vTurn(transformed-c);}else transformed.y+=(transformed.x*ib.x+transformed.z*ib.y)*smoothstep(.1,.5,transformed.y);`)
     .replace('#include <project_vertex>',`#include <project_vertex>
{mat4 M=modelMatrix;
#ifdef USE_INSTANCING
M=modelMatrix*instanceMatrix;
#endif
vec3 w=(M*vec4(transformed,1.)).xyz-cameraPosition;vUvV=uv;vPo=vec4(transformed,vt);vDo=vec4(w*mat3(M),iv.z);vRw=w;}`);
    s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
varying vec2 vUvV;varying vec4 vPo,vDo;varying vec3 vRw;uniform sampler2D vA,vB;uniform vec4 uA[${n}],uB[${n}],uS[${n}];uniform float vNight,vTime;
float vh(float n){return fract(sin(n*12.9898)*43758.5453);}
float vbox(vec3 p,vec3 d,vec3 c,vec3 h){vec3 m=1./d,n=m*(p-c),k=abs(m)*h,a=-n-k,b=-n+k;float t=max(max(a.x,a.y),a.z),u=min(min(b.x,b.y),b.z);return t>u||u<0.?1e3:t;}
// what one sees through a window: seats, far windows, people
vec3 vIn(vec3 P,vec3 D,int k,float st){vec4 A=uA[k],B=uB[k];vec3 c=vec3(0.);vec3 sky=vec3(.50,.58,.66)*(1.-vNight)+vec3(.012,.011,.01);float amb=(1.-vNight)*.9+.03;
 float tz=(sign(D.z)*B.x-P.z)/D.z,tx=((D.x>0.?A.x+(A.w>1.5?60.:1.3):B.w)-P.x)/D.x,ty=((D.y>0.?B.y:A.z-.3)-P.y)/D.y;if(tz<0.)tz=1e3;if(tx<0.)tx=1e3;if(ty<0.)ty=1e3;float t=min(tx,min(ty,tz));vec3 e=P+D*t;
 if(A.w<1.5){ // cars and vans
  if(t==ty)c=D.y>0.?vec3(.17,.165,.155)*amb:vec3(.016);
  else if(t==tz){float g=texture2D(vB,uS[k].xy+e.xy*uS[k].zw).g;c=mix(vec3(.045)*amb,sky*.62,g);}
  else c=A.w>.5&&D.x<0.?vec3(.05)*amb:e.y>B.z+.05?sky*.5:vec3(.03)*amb;
  if(A.w>.5&&P.x>A.y&&e.x<A.y){t=(A.y-P.x)/D.x;c=vec3(.10,.10,.105)*amb;}
  vec3 sc=vec3(.075,.075,.08)*amb;float q=1e3;for(int i=0;i<2;i++){float z=i==0?-.37:.37;q=min(q,vbox(P,D,vec3(A.x-.20,A.z+.32,z),vec3(.07,.32,.24)));q=min(q,vbox(P,D,vec3(A.x-.25,A.z+.73,z),vec3(.045,.075,.13)));if(A.w<.5){q=min(q,vbox(P,D,vec3(A.y-.22,A.z+.68,z),vec3(.045,.07,.12)));}}
  if(A.w<.5)q=min(q,vbox(P,D,vec3(A.y-.2,A.z+.32,0.),vec3(.08,.30,B.x*.84)));
  if(q<t){t=q;vec3 h=P+D*q;c=sc*(.55+.9*smoothstep(A.z+.1,A.z+.8,h.y));}
  q=vbox(P,D,vec3(A.x+.86,A.z+.32,0.),vec3(.22,.15,B.x));if(q<t){t=q;c=vec3(.03)*amb;}
  if(st>.5){vec3 h=vec3(A.x-.06,A.z+.74,-.37),o=P-h;float b=dot(o,D),s=b*b-dot(o,o)+.0125;if(s>0.&&-b-sqrt(s)<t&&-b>0.){vec3 n=o+D*(-b-sqrt(s));c=mix(vec3(.34,.22,.16),vec3(.05,.035,.025),step(.02,n.y-n.x*.6))*amb;t=0.;}q=vbox(P,D,vec3(A.x-.07,A.z+.33,-.37),vec3(.10,.26,.20));if(q<t)c=vec3(.10,.12,.17)*amb;}
 }else{
 // buses and trams: rows of seats, poles, some passengers, light ceiling
 float lit=mix(1.,1.,vNight);vec3 L=mix(vec3(.55),vec3(1.05,.98,.84),vNight);
 if(t==ty)c=D.y>0.?vec3(.42)*L+vec3(1.)*L*step(abs(abs(e.z)-.45),.09)*(.5+vNight):vec3(.05)*L;
 else if(t==tz)c=e.y>1.06&&e.y<B.y-.5?mix(sky*.62,sky*1.,.0):vec3(.20,.20,.19)*L;else c=vec3(.10)*L;
 for(int i=0;i<2;i++){float z=(i==0?-sign(D.z):sign(D.z))*.72*-1.;float q=(z-P.z)/D.z;if(q<0.||q>t)continue;vec3 h=P+D*q;if(h.x>A.x-.5&&A.x<50.){continue;}float id=floor(h.x/.82),x=fract(h.x/.82)*.82,y=h.y-A.z;
   float s=step(x,.10+.05*smoothstep(.9,.3,y))*step(y,.62);float r=vh(id*3.1+float(k)*7.+float(i)*17.+floor(P.z*0.));if(r>.58){vec2 f=vec2(x-.24,y-.78);if(length(f/vec2(.095,.125))<1.){c=mix(vec3(.30,.19,.13),vec3(.05,.035,.03),step(.0,f.y*1.-f.x*.8))*L*.8;t=q;continue;}if(abs(x-.24+(.1)*(.6-y)*.3)<.15*(1.-.4*smoothstep(.45,.66,y))&&y<.66){c=.22*(.35+.5*vec3(vh(id),vh(id+2.),vh(id+5.)))*L;t=q;continue;}}
   if(s>.5){c=vec3(.05,.09,.13)*L*(1.+step(.55,y)*2.);t=q;}}
 {float q=-P.z/D.z;if(q>0.&&q<t){vec3 h=P+D*q;if(abs(fract(h.x/1.64)-.5)<.012)c=vec3(.75,.52,.08)*L*.8;}}
 }return c;}
vec3 vT1,vT2;vec3 vEm=vec3(0.);float vGl=0.,vPa=0.;`)
     .replace('#include <color_fragment>',`vT1=texture2D(vA,vUvV).rgb;vT2=texture2D(vB,vUvV).rgb;vGl=smoothstep(.35,.65,vT2.g);vPa=vT2.r;
{vec3 pc=vec3(1.);
#ifdef USE_COLOR
pc=vColor.rgb;
#endif
float D=length(vRw);diffuseColor.rgb=vT1*mix(vec3(1.),pc,vPa);
float dn=fract(sin(dot(floor(vPo.xy*90.),vec2(12.9898,78.233)))*43758.5453);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.20,.18,.15),(1.-vGl)*.22*smoothstep(.62,.2,vPo.y)*(.8+.3*dn));
float st=floor(vDo.w+.5),tl=step(31.5,st),on=step(.5,mod(st,2.)),br=step(1.5,mod(st,4.)),li=step(3.5,mod(st,8.)),ri=step(7.5,mod(st,16.)),bl=step(.5,fract(vTime*1.45));int k=int(vPo.w+.5);
if(vGl>.01){vec3 I=D<55.?vIn(vPo.xyz,normalize(vDo.xyz)+vec3(1e-4),k,on):mix(vec3(.05),vec3(.4,.37,.3),vNight*step(1.5,uA[k].w));vEm+=I*vGl*(uA[k].w>1.5?mix(vec3(.34,.37,.36),vec3(.75),vNight):vec3(.30,.335,.325));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.006,.008,.008),vGl);}
if(vT2.b>.02){float l=vT2.b,w=step(vT1.r*.75,vT1.b),am=(1.-w)*step(vT1.r*.3,vT1.g),rd=(1.-w)*(1.-am),sd=vPo.z>0.?ri:li,ab=step(1.5,uA[k].w)*step(2.3,vPo.y);
 vEm+=l*on*w*mix(mix(vec3(1.1),vec3(9.,8.2,6.9),vNight),vec3(1.,.045,.03)*(mix(.25,1.5,vNight)+br*2.5),tl);vEm+=l*rd*vec3(1.,.045,.03)*(on*mix(.12,1.3,vNight)+br*mix(2.2,3.4,vNight));vEm+=l*am*vec3(1.,.42,.03)*mix(sd*bl*4.,mix(1.6,1.3,vNight),ab);}}`)
     .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nfloat vLu=dot(vT1,vec3(.33)),vNo=(1.-vPa)*(1.-vGl);roughnessFactor=mix(mix(.42,.72-.35*smoothstep(.1,.5,vLu),vNo),.05,vGl);')
     .replace('#include <metalnessmap_fragment>','#include <metalnessmap_fragment>\nmetalnessFactor=vPa*.22+vNo*.55*smoothstep(.16,.4,vLu)*(1.-step(.75,vLu));')
     .replace('#include <lights_physical_fragment>','#include <lights_physical_fragment>\nmaterial.clearcoat*=mix(1.,max(vT2.b,.12),vNo);')
     .replace('#include <lights_fragment_maps>',`#include <lights_fragment_maps>
{vec3 r=inverseTransformDirection(reflect(-geometryViewDir,normal),viewMatrix);float a=atan(r.z,r.x),h=.13+.07*sin(a*5.+cameraPosition.x*.03)+.05*sin(a*11.+2.)+.05*sin(a*23.);float f=mix(.30,1.,smoothstep(h-.05,h+.05,r.y));
#ifdef USE_CLEARCOAT
clearcoatRadiance*=f;
#endif
radiance*=f;}`)
     .replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=vEm;')};
  m.customProgramCacheKey=()=>'vehicle';return m}
// ---------- what the rest of the page uses ----------
const G_={};
export function geo(name,lod=0){return G_[name+lod]??=build(name,lod)}
export function init(){if(!MAT){paintAll();MAT=material()}return MAT}
const share=(g,n)=>{const q=new THREE.BufferGeometry();q.index=g.index;for(const k in g.attributes)q.setAttribute(k,g.attributes[k]);q.setAttribute('iv',new THREE.InstancedBufferAttribute(new Float32Array(n*4),4));q.setAttribute('ib',new THREE.InstancedBufferAttribute(new Float32Array(n*2),2));return q};
// an instanced mesh with n places; iv = wheel angle, steering, lamps (1 on, 2 brake, 4 left, 8 right); ib = nose and side lean
export function fleet(name,n){const g=share(geo(name),n),m=new THREE.InstancedMesh(g,init(),n);g.userData.veh={r:KIND[name].hx?KIND[name].hx+1.5:3.4,to:30,to2:85,mid:geo(name,1),low:geo(name,2)};if(KIND[name].cab!==undefined)Object.assign(g.userData.veh,{to:60,to2:160,far:900});m.frustumCulled=false;m.castShadow=m.receiveShadow=true;const c=new THREE.Color(1,1,1);for(let i=0;i<n;i++)m.setColorAt(i,c);return m}
export {bellows,KIND,A as sheet};
