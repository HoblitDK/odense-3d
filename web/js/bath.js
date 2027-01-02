// Swimmers and guests at the harbour bath (tools/lm_bath.py has the place). On dry days from 9 to 21, nobody in rain, at night or from far away.
// The bodies are those of folk.js. Who stands, sits or walks uses the ready movements there; only who swims, holds the edge, climbs or lies on a towel is posed here.
// Places in the frame of the bath: s along the huts from the north end, t from the quay side across the deck, h above the deck. Body frame: x forward, y up, z right. ESTIMATED: how many, where they are, what they wear.
import * as THREE from 'three';
import * as Fk from './folk.js';
import * as Md from './models.js';
import {U} from './materials.js';
import {view} from './lod.js';
const V=THREE.Vector3,M4=THREE.Matrix4,C=Math.cos,S=Math.sin,H=Math.hypot,PI=Math.PI,R=Math.random,cl=(x,a,b)=>x<a?a:x>b?b:x,sm=(a,b,x)=>{x=cl((x-a)/(b-a),0,1);return x*x*(3-2*x)},wrap=a=>Math.atan2(S(a),C(a));
const{NECK,HEAD,CLAV,UARM,FARM,HAND,THIGH,FOOT,SIDE,CL,W1}=Fk;
const K=H(.501,.8655),DX=.501/K,DN=-.8655/K,DECK=2.1,WATER=DECK-.08,AD=Math.atan2(DN,DX),AE=AD+PI/2; // headings along the huts and across the deck
const X=(s,t)=>513+DX*s-DN*t,Z=(s,t)=>-(1166.4+DN*s+DX*t),T0=6.5,T1=18.9; // the two long sides of the pool
const floor=s=>s<23?-.95-.15*(s-17.1)/5.9:-1.9;
// laps: a long loop in each half, clear of the walls, the rope between them and the shallow end
const LAP=[{a:26,b:48.6,t:8.9,r:1.15},{a:26,b:48.6,t:14.2,r:1.2}];
const lap=(L,u,o)=>{const l=L.b-L.a,c=PI*L.r,T=2*(l+c);u=(u%T+T)%T;let s,t,a;if(u<l){s=L.a+u;t=L.t;a=0}else if(u<l+c){const q=(u-l)/L.r;s=L.b+S(q)*L.r;t=L.t+L.r-C(q)*L.r;a=q}else if(u<2*l+c){s=L.b-(u-l-c);t=L.t+2*L.r;a=PI}else{const q=(u-2*l-c)/L.r;s=L.a-S(q)*L.r;t=L.t+L.r+C(q)*L.r;a=PI+q}o.s=s;o.t=t;o.a=AD+a;return T};
// the walk beside the huts, from the south deck to the north deck and back
const WALK=[[52.35,16.4],[52.35,6.6],[51.6,5.4],[50.2,5.2],[16.2,5.2],[14.7,6.6],[14.7,15.6]];
const LAD=38.3; // the ladder in use, on the east side
// who is there, the first ones also on quiet hours: what they do, which figure, top, trousers. 3 bare chest or swim shorts, 4 swimsuit, 1 short sleeves, 2 long sleeves
const WHO=[
  {k:'guard',n:'male_adult_14',top:[0xe3b92e,1.96],lg:[0xb3262b,3.97],s:23.22,t:19.9,h:1.06,a:AE+PI,c:'sit'},
  {k:'crawl',n:'male_adult_04',top:[0,3.97],lg:[0x1d2c4c,3.97],L:1,u:3},
  {k:'breast',n:'female_adult_14',top:[0x1c3f5e,4.97],lg:[0,4.97],L:0,u:10},
  {k:'talk',n:'female_adult_09',top:[0x243b4a,4.97],lg:[0x243b4a,4.97],s:53.75,t:7.7,a:AD+.95,c:'talk',wrap:1},
  {k:'talk',n:'male_adult_20',top:[0x8fa9b8,1.96],lg:[0x28503f,3.97],s:54.4,t:8.55,a:AD+.95+PI,c:'listen'},
  {k:'walk',n:'female_adult_04',top:[0x6b2338,4.97],lg:[0x1b1d22,3.97]},
  {k:'wade',n:'male_adult_14',top:[0,3.97],lg:[0x2d5a78,3.97],s:19.5,t:10.1,a:AD-.5,c:'listen'},
  {k:'wade',n:'female_adult_09',top:[0x17262f,4.97],lg:[0,4.97],s:20.5,t:9.55,a:AD-.5+PI,c:'talk'},
  {k:'lie',n:'male_adult_20',top:[0,3.97],lg:[0x1f5a58,3.97],s:55.6,t:15.6,a:AD,tw:0x2f6a94},
  {k:'edge',n:'business_female_02',top:[0x22304a,4.97],lg:[0,4.97],s:43.4,t:T0,a:AE+PI},
  {k:'crawl',n:'male_adult_07',top:[0,3.97],lg:[0x7a2333,3.97],L:1,u:28.3},
  {k:'bench',n:'female_adult_14',top:[0xc9d2d4,1.96],lg:[0x2a3546,3.97],s:46.2,t:22.13,h:0,a:AE+PI,c:'sit'},
  {k:'climb',n:'male_adult_02',top:[0,3.97],lg:[0x27406b,3.97]},
  {k:'rest',n:'male_adult_02',top:[0,3.97],lg:[0x39414a,3.97],s:55.5,t:17.5,a:AD+PI,tw:0xa8553a}];
const v1=new V,v2=new V,v3=new V,ax=new V,ay=new V,az=new V,q1=new THREE.Quaternion,E=new THREE.Euler,o_={},I4=new M4;
// up the ladder: time, height of the body, place across, feet and hands (place across, height), all from the edge and the deck
const UPK=[[0,-1.58,-.56,-.5,-1.5,-.42,-1.42,-.18,.45],[1.2,-.98,-.5,-.18,-.69,-.42,-1.2,-.18,.45],[2.3,-.68,-.47,-.18,-.69,-.18,-.42,-.18,.5],[3.3,-.42,-.45,-.18,-.15,-.18,-.42,-.06,.7],[4.3,-.15,-.36,-.18,-.15,.0,.05,.05,.8],[5.2,.02,.02,.36,0,.0,.05,.4,.7],[6.2,0,.6,.66,0,.6,0,.62,.5]],KV=[];
const key=t=>{let i=0;while(i<UPK.length-2&&UPK[i+1][0]<t)i++;const a=UPK[i],b=UPK[i+1],u=sm(a[0],b[0],t);for(let j=1;j<9;j++)KV[j]=a[j]+(b[j]-a[j])*u;KV[0]=S(u*PI);KV[9]=Math.abs(a[3]-b[3])+Math.abs(a[4]-b[4])>.05?1:0;KV[10]=Math.abs(a[5]-b[5])+Math.abs(a[6]-b[6])>.05?1:0};
// breaststroke: time, hand forward-down, along, out; ankle the same
const BR=[[0,.1,.55,-.1,.03,-.97,.02],[.28,.1,.56,-.1,.03,-.97,.02],[.48,.16,.4,.36,.03,-.96,.02],[.62,.24,.02,-.08,-.1,-.72,.08],[.78,.14,.36,-.12,-.16,-.5,.17],[.88,.1,.52,-.12,-.03,-.76,.34],[1,.1,.55,-.1,.03,-.97,.02]];
class Guest{constructor(o,A,i){Object.assign(this,o);this.A=A;this.i=i;this.M=new M4;this.sz=A.fem?.96+R()*.05:.97+R()*.05;this.t0=R()*40;this.ph=R();this.on=0;this.P=null;this.y=DECK+(o.h||0);this.st=0;this.ct=2+R()*3;this.w=0;this.dr=1;this.wt=R()}
  // stand, sit or walk with a movement of folk.js
  clip(c,u){const S=this.A.cs[c];u=(u-Math.floor(u))*S.k;const a=Math.floor(u)%S.k,m=this.A.m,i=this.i*4;m.jA.array[i]=S.row+a;m.jA.array[i+1]=S.row+(a+1)%S.k;m.jA.array[i+2]=u-Math.floor(u);m.jA.array[i+3]=this.hd||0;m.jB.array[i]=this.A.k*W1;this.row=S.row+a}
  own(){const m=this.A.m,i=this.i*4,r=this.P.row;m.jA.array[i]=m.jA.array[i+1]=r;m.jA.array[i+2]=m.jA.array[i+3]=0;m.jB.array[i]=-1}
  stand(s,t,y,a){this.x=X(s,t);this.z=Z(s,t);const h=this.sz,c=C(a)*h,d=S(a)*h;this.M.set(c,0,d,this.x,0,h,0,y,-d,0,c,this.z,0,0,0,1)}
  // a body along `a` in the water or on the ground: front down or up, rolled, tilted; the point `up` metres from the soles lies at s,t,y
  flat(s,t,y,a,front,tilt,roll,up){this.x=X(s,t);this.z=Z(s,t);ay.set(C(a)*C(tilt),S(tilt),-S(a)*C(tilt));ax.set(0,front,0).addScaledVector(ay,-front*ay.y).normalize();ax.applyAxisAngle(ay,roll);az.crossVectors(ax,ay);const h=this.sz;this.M.makeBasis(ax,ay,az).scale(v1.setScalar(h)).setPosition(this.x-ay.x*up*h,y-ay.y*up*h,this.z-ay.z*up*h)}
  // the model's own stance, turned parts come after
  base(){const P=this.P;for(let i=0;i<22;i++)P.d[i].identity();P.p[0].copy(this.A.rp[0]);return P}
  joints(){for(let i=1;i<22;i++)this.P.joint(i)}
  trunk(z,y=0,nz=0,ny=0){const P=this.P;q1.setFromEuler(E.set(0,y,z,'YZX'));for(let i=1;i<22;i++)if(i<10||i>13&&i<18)P.d[i].copy(q1);P.d[NECK].setFromEuler(E.set(0,y+ny*.4,z+nz*.45,'YZX'));P.d[HEAD].setFromEuler(E.set(0,y+ny,z+nz,'YZX'))}
  shrug(k,u){const q=this.P.d[CLAV+k*SIDE];q.premultiply(q1.setFromAxisAngle(v1.set(1,0,0),(k?-1:1)*u))}
  arm(k,x,y,z,hx,hy,hz){const i=UARM+k*SIDE,P=this.P;P.two(i,v1.set(x,y,z),v2.set(hx,hy,hz));P.d[i+2].copy(P.d[i+1])}
  leg(k,x,y,z,hx,hy,hz,fz){const i=THIGH+k*SIDE,P=this.P;P.two(i,v1.set(x,y,z),v2.set(hx,hy,hz));P.d[i+2].setFromEuler(E.set(0,(k?-1:1)*.08,fz));P.joint(i+3);P.d[i+3].copy(P.d[i+2])}
  crawl(dt){const P=this.base(),v=.92;this.u+=v*dt;lap(LAP[this.L],this.u,o_);this.ph+=dt/2.1;const f=this.ph%1,br=sm(.55,.68,f)*(1-sm(.84,.98,f))*(Math.floor(this.ph)%2?0:1);this.flat(o_.s,o_.t,WATER-.085+.01*S(f*4*PI),o_.a,-1,.035,-.42*C((f-.02)*2*PI),1.32);
    this.trunk(0,0,.3,-1.15*br);const th=[];for(const k of[0,1]){const u=(f+(k?0:.5))%1,q=u<.56?PI*sm(-.12,.56,u)**1.1:PI+PI*(u-.56)/.44;th[k]=q;this.shrug(k,.5*Math.max(0,C(q)))}this.joints();
    for(const k of[0,1]){const z=k?1:-1,q=th[k],p=P.p[UARM+k*SIDE],a=S(q),b=C(q),pull=q<PI,r=pull?.56-.15*a:.54+.16*a;this.arm(k,p.x+r*a,p.y+r*b,p.z+z*(pull?-.1*a:-.16*a),pull?-.2:-1,pull?.5:.1,z*(pull?.9:.55))}
    for(const k of[0,1]){const p=P.p[THIGH+k*SIDE],w=S(f*6*PI+(k?0:PI));this.leg(k,p.x+.03+.1*w,p.y-this.A.leg*.975,p.z*.75,1,0,0,-1.15-.2*w)}
    P.done();this.sp(dt,.34,-.75,.5);this.y=WATER}
  breast(dt){const P=this.base();this.ph+=dt/2.5;const f=this.ph%1,up=sm(.4,.6,f)*(1-sm(.66,.86,f));this.u+=dt*(.5+.35*sm(.8,.95,f)+.35*(1-sm(0,.35,f)));lap(LAP[this.L],this.u,o_);let i=0;while(i<BR.length-2&&BR[i+1][0]<f)i++;const a=BR[i],b=BR[i+1],m=sm(a[0],b[0],f),g=j=>a[j]+(b[j]-a[j])*m;
    this.flat(o_.s,o_.t,WATER-.1+.07*up,o_.a,-1,.1+.24*up,0,1.34);this.trunk(-.06+.1*up,0,.75-.1*up);for(const k of[0,1])this.shrug(k,.4*cl(g(2)*2,0,1));this.joints();for(const k of[0,1]){const z=k?1:-1,p=P.p[UARM+k*SIDE],q=P.p[THIGH+k*SIDE];this.arm(k,p.x+g(1),p.y+g(2),p.z+z*g(3),.1,-.1,z);this.leg(k,q.x+g(4),q.y+g(5)*this.A.leg,q.z*.8+z*g(6),.7,-.2,z*.7,-1.15+.9*sm(.6,.78,f)*(1-sm(.86,.98,f)))}
    P.done();this.sp(dt,.6,.55,.55);this.y=WATER}
  // in the water with both arms on the white edge, legs treading slowly
  edge(dt){const P=this.base(),t=this.t,h=this.sz,y=WATER+.07-1.43*h+.012*S(t*1.3),b=.33;this.stand(this.s,this.t_+b,y,this.a);this.trunk(-.05,.12*S(t*.3),.05,.5*S(t*.21)+.25*S(t*.57));this.joints();const e=(DECK+.085-y)/h;for(const k of[0,1]){const z=k?1:-1,q=P.p[THIGH+k*SIDE],w=S(t*2.1+(k?0:PI));this.arm(k,(b+.17)/h,e,z*.07+.02,-.1,-.25,z);this.leg(k,-.12+.13*w,q.y-.84+.05*C(t*2.1+(k?0:PI)),q.z*1.1,1,0,z*.2,-.8)}P.done();this.sp(dt,1.3,0,.3);this.y=y}
  // on the back on a towel, one knee up
  lie(){const P=this.base();this.flat(this.s,this.t_,DECK+.03-this.A.back*.92*this.sz,this.a,1,0,0,.95);this.trunk(0,0,.06,.25);this.joints();for(const k of[0,1]){const z=k?1:-1,p=P.p[THIGH+k*SIDE];this.arm(k,-.02,.86,z*.34,-.2,0,z);if(k)this.leg(k,-.03,.42,p.z*1.15,1,0,.1,-.95);else this.leg(k,-.03,p.y-this.A.leg*.985,p.z*1.3,1,0,-.2,-.35)}P.done();this.y=DECK}
  // sitting on a towel, leaning back on both hands
  rest(){const P=this.base(),A=this.A;P.p[0].set(0,.105-Math.min(0,A.back)*.1,0);this.stand(this.s,this.t_,DECK+.025,this.a);this.trunk(.3,0,-.22,.3);this.joints();for(const k of[0,1]){const z=k?1:-1,p=P.p[THIGH+k*SIDE];this.arm(k,-.42,.07,z*.3,-1,.1,z*.5);if(k)this.leg(k,.52,.08,p.z*1.3,.3,1,.1,-.1);else this.leg(k,.84,.09,p.z*1.4,.1,1,-.15,.15)}P.done();this.y=DECK}
  // rings on the water now and then, `at` metres along the body
  sp(dt,every,at,size){this.wt-=dt;if(this.wt<0){this.wt=every*(.8+R()*.4);const a=at*this.sz;this.B.ring(this.x+(at?ay.x*a:0),this.z+(at?ay.z*a:0),size)}}
  // one step along the deck to a place; true when there
  go(dt,s,t,v){const e=this.e,ds=s-e.s,dt_=t-e.t,d=H(ds,dt_);if(d<.06)return true;if(this.v<.05)this.bl=(this.bl||0)+dt;else this.bl=0;const want=AD+Math.atan2(dt_,ds),da=wrap(want-e.a);e.a+=cl(da,-dt*3,dt*3);const sp=this.B.free(this,e.s+ds/d*.9,e.t+dt_/d*.9)?v*cl(1.2-Math.abs(da),0,1)*Math.min(1,d*3+.15):0;this.v+=(sp-this.v)*Math.min(1,dt*5);const m=Math.min(d,this.v*dt);e.s+=ds/d*m;e.t+=dt_/d*m;this.ph+=m/(this.A.cs[CL.walk].str*this.sz);return false}
  face(dt,a){const d=wrap(a-this.e.a);this.e.a+=cl(d,-dt*2.2,dt*2.2);return Math.abs(d)<.03}
  deck(){const e=this.e,idle=this.A.cs[CL.idle];if(this.v>.12)this.clip(CL.walk,this.ph);else this.clip(this.lk?CL.look:CL.idle,(this.t+this.t0)/idle.dur);this.stand(e.s,e.t,DECK,e.a);this.y=DECK}
  walk(dt){if(!this.e){const i=1+R()*5|0;this.e={s:WALK[i][0],t:WALK[i][1],a:AD};this.w=i;this.v=0}
    if(this.w<0||this.w>=WALK.length){this.ct-=dt;this.v=0;this.lk=1;this.face(dt,this.w<0?AD+2.4:AD+.2);if(this.ct<=0){this.dr=this.w<0?1:-1;this.w+=this.dr*2;this.lk=0}}else if(this.bl>3.5&&this.w>0&&this.w<WALK.length-1&&!this.B.free(this,this.e.s+.9*Math.sign(WALK[this.w][0]-this.e.s),this.e.t)){this.bl=0;this.dr=-this.dr;this.w+=this.dr}else if(this.go(dt,...WALK[this.w],.95)){this.w+=this.dr;this.ct=5+R()*7}this.deck()}
  // out of the water by the ladder, a look from the deck, and back in again
  climb(dt){this.ct-=dt;const s=this.st,TE=UPK.at(-1)[0];if(s==0||s==1||s==6){let t=0;if(s==0){if(this.ct<0){this.st=1;this.ct=TE}}else if(s==1){t=TE-this.ct;if(this.ct<=0){this.st=2;this.w=0;this.v=0;this.e={s:LAD,t:T1+.6,a:AE}}}else{t=this.ct;if(this.ct<=0){this.st=0;this.ct=7+R()*9}}
      t=cl(t,0,TE);key(t);const P=this.base(),h=this.sz,hang=1-sm(.1,1.1,t),q=this.t*2,y=DECK+KV[1]+hang*.012*S(this.t*1.4);this.stand(LAD,T1+KV[2],y,AE);this.own();this.trunk(-.12*(1-sm(5,6.2,t)),0,.1,.5*hang*S(this.t*.4));this.joints();const fy=this.A.rp[FOOT].y,rel=sm(5.3,6.1,t),off=KV[2];
      for(const k of[0,1]){const z=k?1:-1,p=P.p[THIGH+k*SIDE],j=k?5:3,lift=KV[0]*(k?KV[10]:KV[9])*(1-hang),w=S(q+(k?0:PI))*hang;this.arm(k,(KV[7]-off)/h*(1-rel)+.08*rel,(KV[8]-KV[1])/h*(1-rel)+.83*rel,z*(.3/h*(1-rel)+.27*rel),-.6,-.5,z);this.leg(k,(KV[j]-off)/h-.1-.1*lift+.1*w,(KV[j+1]-KV[1])/h+fy+.05*lift,p.z*1.15,1,.1,z*.25,-.7*hang)}
      P.done();this.y=y;if(t<4)this.sp(dt,t>.1?.5:1.4,0,.35);return}
    if(s==2){if(this.w==0?this.go(dt,LAD+.5,20.7,.85):this.go(dt,LAD+2.9,20.9,.85)){if(this.w==0)this.w=1;else{this.st=3;this.ct=9+R()*9;this.lk=1}}}
    else if(s==3){this.v=0;this.face(dt,AE+PI-.3);if(this.ct<0){this.st=4;this.w=0;this.lk=0}}
    else if(s==4){if(this.w==0?this.go(dt,LAD+.5,20.7,.85):this.go(dt,LAD,T1+.6,.7)){if(this.w==0)this.w=1;else this.st=5}}
    else if(s==5){this.v=0;if(this.face(dt,AE)){this.st=6;this.ct=TE;this.w=0}}
    this.deck()}
  sit(){const c=CL[this.c];this.clip(c,(this.t+this.t0)/this.A.cs[c].dur);this.stand(this.s,this.t_,this.y,this.a)}
  tick(dt,t){this.t=t;switch(this.k){case'crawl':this.crawl(dt);this.own();break;case'breast':this.breast(dt);this.own();break;case'edge':this.edge(dt);this.own();break;case'climb':this.climb(dt);break;case'walk':this.walk(dt);break;case'lie':case'rest':if(!this.done){this[this.k]();this.own();this.done=1}break;
      case'wade':this.hd=.25*S(t*.3+this.t0);this.y=DECK+floor(this.s)+.01;this.sit();this.sp(dt,1.5,0,.4);break;case'guard':this.hd=.75*S(t*.23)+.15*S(t*.9);this.sit();break;default:this.hd=.3*S(t*.27+this.t0)*(this.k=='bench'?2:1);this.sit()}
    this.A.m.setMatrixAt(this.i,this.M)}
  hide(){this.A.m.instanceMatrix.array.fill(0,this.i*16,this.i*16+16);this.on=0;this.done=0;this.seen=0}}
export class Bath{constructor(G){this.G=G;this.ms=this.mx=0;this.fr=0;this.t=0;this.L=[];this.rings=[];this.near=0;const F=Fk.F,c=this.c=[X(30,11),Z(30,11)];if(!G.W.in(c[0],c[1]))return;
    // the bath must be the modelled one: pool closed for walkers, deck open at the south end
    if(!G.W.solid(c[0],c[1])||G.W.solid(X(52.4,12),Z(52.4,12))){console.warn('bath: the harbour bath is not in this map data');return}
    for(const w of WHO){const A=F.by[w.n],own=/crawl|breast|edge|lie|rest|climb/.test(w.k);if(own&&F.rows>=F.RN)continue;const i=Fk.slot(A);if(i<0)continue;const{t,...o}=w,g=new Guest({...o,t_:t},A,i);g.B=this;if(own)g.P=new Fk.Pose(A);Fk.dress(A,A.m,i,{top:w.top[0]});A.m.ca.setXYZW(i,w.top[0],w.top[1],w.lg[0],w.lg[1]);A.m.jB.setY(i,0);g.hide();this.L.push(g)}
    const mk=(g,m,n,cs)=>{const o=new THREE.InstancedMesh(g,m,n);o.frustumCulled=false;o.castShadow=o.receiveShadow=cs;o.visible=false;o.count=0;G.S.add(o);return o},std=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.95,side:2});
    // towels with a stripe at both ends, a towel round the hips, rings on the water
    const tw=[Md.box(1.86,.014,.86,0,.007,0,0xffffff)];for(const s of[-1,1])for(const[x,w]of[[.8,.05],[.7,.02]])tw.push(Md.box(w,.016,.862,s*x,.0075,0,0xd8cfae));this.tw=mk(Md.merge(tw),std,4,true);this.tw.instanceColor=new THREE.InstancedBufferAttribute(new Float32Array(12),3);let n=0;const col=new THREE.Color();for(const g of this.L)if(g.tw!==undefined){this.tw.setColorAt(n,col.set(g.tw));g.ti=n++}this.nt=n;this.tw.castShadow=false;
    const sk=[];for(let i=0;i<=26;i++){const u=i/26;const e=Math.min(1,u*3.5),b=e*(2-e);sk.push([1.07-.54*u,.146+.042*b-.006*u,.18+.034*b,0,0])}const wg=Md.loft(sk,'y',0x3f7288,28),wp=wg.attributes.position,wc=wg.attributes.color;col.set(0xe2ddcf);for(let i=0;i<wp.count;i++){const q=(1.07-wp.getY(i))/.54;if(Math.abs(q-.16)<.05||Math.abs(q-.84)<.05||Math.abs(q-.74)<.02)wc.setXYZ(i,col.r,col.g,col.b)}this.rb=mk(wg,std,1,true);this.rs=new M4;
    const cv=document.createElement('canvas');cv.width=cv.height=64;const x=cv.getContext('2d'),gr=x.createRadialGradient(32,32,0,32,32,32);for(const[p,a]of[[0,.10],[.35,.05],[.6,.1],[.74,.75],[.82,.15],[.9,.4],[1,0]])gr.addColorStop(p,`rgba(255,255,255,${a})`);x.fillStyle=gr;x.fillRect(0,0,64,64);
    this.rg=mk(new THREE.PlaneGeometry(2,2).rotateX(-PI/2),new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(cv),transparent:true,depthWrite:false,blending:THREE.AdditiveBlending}),32,false);this.rg.renderOrder=3;this.rg.instanceColor=new THREE.InstancedBufferAttribute(new Float32Array(96),3);this.rg.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    const L=G.life,h=L.hitPlayer.bind(L);L.hitPlayer=p=>h(p)||this.hit(p)}
  ring(x,z,r){if(this.near<90){if(this.rings.length>31)this.rings.shift();this.rings.push({x,z,r,a:0})}}
  // is the way clear of the other guests and of the player
  free(g,s,t){const x=X(s,t),z=Z(s,t),b=this.G.bike;for(const o of this.L)if(o!==g&&o.on&&o.y>DECK-.1&&H(o.x-x,o.z-z)<.55)return false;return b.kind=='heli'||H(b.x-x,b.z-z)>.9}
  hit(p){if(p.kind=='heli'||this.near>60)return null;for(const m of this.L)if(m.on&&m.y>DECK-.1&&m.k!='guard'){const dx=p.x-m.x,dz=p.z-m.z,D=H(dx,dz);if(D<.45)return[dx/D||1,dz/D||0]}return null}
  // how many: dry weather and daytime only, fewer early and late and on weak machines
  want(){const E=this.G.E;if(E.rt||E.rain>.12||E.h<9||E.h>=21)return 0;return Math.min(E.h<11||E.h>=19.5?9:14,this.G.lev>=5?8:this.G.lev>=3?10:14)}
  clear(){for(const g of this.L)g.hide();this.n=0;this.up=0;this.tw.visible=this.rb.visible=this.rg.visible=false;this.rings.length=0}
  update(dt){if(!this.L.length)return;const c=this.G.cam.position,d=this.near=Math.max(0,H(c.x-this.c[0],c.z-this.c[1],c.y-DECK)-25);if(d>225){if(this.up)this.clear();return}
    const t0=performance.now();this.fr++;this.t+=dt;this.ck=(this.ck||0)-dt;const N=this.want();
    // they come and go one by one; at the first look everybody is in place
    if(!this.up){this.up=1;this.L.forEach((g,i)=>g.on=i<N?1:0)}else if(this.ck<0){this.ck=.35;let g=null;for(let i=this.L.length-1;i>=N;i--)if(this.L[i].on){g=this.L[i];g.hide();break}if(!g)for(let i=0;i<N;i++)if(!this.L[i].on){this.L[i].on=1;break}}
    let n=0,rb=0,tw=0;this.L.forEach((g,i)=>{if(!g.on)return;n++;g.ac=(g.ac||0)+dt;const k=d>120?4:d>60?2:1;if(!g.seen||(this.fr+i)%k==0){if(g.seen&&d>20&&(this.fr+i)%8&&!view.has(g.x,g.y+1,g.z,3))return;g.tick(Math.min(.2,g.ac),this.t);g.ac=0;g.seen=1}
      if(g.wrap&&d<110){const s=g.A.h/1.8;Fk.onBone({o:this.rb,i:0},g.M,g.A,g.row,0,this.rs.makeScale(s,s,s));rb=1}
      if(g.ti!==undefined){tw|=1<<g.ti;const s=g.s+(g.k=='rest'?-.4:0);this.tw.setMatrixAt(g.ti,I4.makeRotationY(g.a).setPosition(X(s,g.t_),DECK+.003,Z(s,g.t_)))}});
    this.n=n;if(tw!=this.tb){this.tb=tw;for(let i=0;i<this.nt;i++)if(!(tw>>i&1))this.tw.instanceMatrix.array.fill(0,i*16,i*16+16);this.tw.instanceMatrix.needsUpdate=true}this.tw.visible=!!tw&&d<160;this.tw.count=this.nt;this.rb.visible=!!rb;this.rb.count=1;if(rb)this.rb.instanceMatrix.needsUpdate=true;
    let j=0;const q=this.rings,da=.5*(1-U.night.value);for(const r of q)r.a+=dt/1.9;while(q.length&&q[0].a>=1)q.shift();const m=this.rg.instanceMatrix.array,cc=this.rg.instanceColor.array;for(const r of q){if(r.a>=1||j>31)continue;const s=r.r*(.35+1.5*r.a),o=j*16,f=da*(1-r.a)**2*sm(0,.12,r.a);m.fill(0,o,o+16);m[o]=m[o+10]=s;m[o+5]=m[o+15]=1;m[o+12]=r.x;m[o+13]=WATER+.012;m[o+14]=r.z;cc[j*3]=cc[j*3+1]=cc[j*3+2]=f;j++}this.rg.count=j;this.rg.visible=j>0;if(j){this.rg.instanceMatrix.needsUpdate=true;this.rg.instanceColor.needsUpdate=true}
    const e=performance.now()-t0;this.ms+=(e-this.ms)*.03;this.mx=Math.max(this.mx*.995,e)}}
