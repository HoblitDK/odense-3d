import * as THREE from 'three';
import {make,M,U,tex} from './materials.js';
import {World} from './world.js';
import {Bike,Pilot,Riders} from './bike.js';
import {Life} from './life.js';
import {Audio} from './audio.js';
import {Post} from './post.js';
const $=s=>document.querySelector(s),Q=new URLSearchParams(location.search),T0=performance.now();
const R=new THREE.WebGLRenderer({canvas:$('#c'),antialias:false,powerPreference:'high-performance',preserveDrawingBuffer:Q.has('shot')});
R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFSoftShadowMap;R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=1;
R.info.autoReset=false;const post=new Post(R);post.on=!Q.has('nopost');
const S=new THREE.Scene(),cam=new THREE.PerspectiveCamera(66,1,.06,4200);S.fog=new THREE.FogExp2(0xbfd0dc,.00085);S.add(cam);
let pr=Math.min(devicePixelRatio||1,Q.get('pr')||1.75);const fit=()=>{R.setPixelRatio(pr);R.setSize(innerWidth,innerHeight,false);cam.aspect=innerWidth/innerHeight;cam.fov=cam.aspect<1?80:66;cam.updateProjectionMatrix()};addEventListener('resize',fit);fit();
// ---------- sky and light ----------
const skyU={tD:{value:tex('sky_day.jpg',false)},tO:{value:tex('sky_overcast.jpg',false)},over:{value:0},day:{value:1},dusk:{value:0},rot:{value:0},sun:{value:new THREE.Vector3(0,1,0)},time:U.time,gain:{value:1}};
for(const k of['tD','tO']){skyU[k].value.wrapT=THREE.ClampToEdgeWrapping;skyU[k].value.minFilter=THREE.LinearFilter;skyU[k].value.generateMipmaps=false}
const sky=new THREE.Mesh(new THREE.SphereGeometry(3800,48,32),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,uniforms:skyU,vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:`varying vec3 d;uniform sampler2D tD,tO;uniform float over,day,dusk,rot,time,gain;uniform vec3 sun;
 float h(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
 void main(){vec3 v=normalize(d);float y=max(v.y,.004);vec2 uv=vec2(atan(v.z,v.x)/6.28318+.5+rot,asin(y)/3.14159+.5);
 vec3 a=texture2D(tD,uv).rgb;a*=a;a*=3.08;vec3 o=texture2D(tO,uv).rgb;o*=o;o*=3.1;vec3 c=mix(a,o*.72,over);float l=dot(c,vec3(.3,.5,.2));
 float s=max(dot(v,sun),0.);vec3 dk=mix(vec3(.16,.2,.36),vec3(1.25,.55,.22),exp(-y*5.)*(.35+.65*pow(s,2.)));float cl=smoothstep(.25,.95,l);dk=mix(dk,dk*.55+vec3(.5,.22,.16)*pow(s,3.),cl*.6);
 vec3 nt=mix(vec3(.006,.010,.022),vec3(.030,.030,.040),exp(-y*6.));nt+=cl*vec3(.014,.014,.018);vec3 g=floor(v*190.);float st=step(.9972,h(g))*(1.-cl)*(1.-over)*smoothstep(.02,.3,v.y);nt+=st*vec3(.5,.55,.65)*(.5+.5*sin(time*2.+h(g+3.)*40.));
 c=mix(nt,c,day);c=mix(c,dk*(1.-.6*over),dusk*.82);c+=vec3(1.,.85,.6)*(pow(s,900.)*18.+pow(s,24.)*.16)*day*(1.-over);
 c=mix(c,mix(vec3(.62,.72,.80),vec3(.55,.58,.6),over)*(day*.9)+vec3(.02,.022,.03)+vec3(.5,.28,.18)*dusk*.5,exp(-max(v.y,0.)*13.)*.75);
 gl_FragColor=vec4(c*gain,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`}));sky.frustumCulled=false;sky.renderOrder=-10;S.add(sky);
const sun=new THREE.DirectionalLight(0xfff1dd,4);sun.castShadow=true;const SM=Q.get('q')=='low'?2048:4096;sun.shadow.mapSize.set(SM,SM);sun.shadow.bias=-.00025;sun.shadow.normalBias=.035;const SE=70;Object.assign(sun.shadow.camera,{left:-SE,right:SE,top:SE,bottom:-SE,near:10,far:420});S.add(sun,sun.target);
const hemi=new THREE.HemisphereLight(0xbcd2ea,0x6b6152,.25);S.add(hemi);
const pts=[...Array(5)].map(()=>{const p=new THREE.PointLight(0xffb870,0,26,1.6);S.add(p);return p});const head=new THREE.SpotLight(0xfff0d6,0,30,.42,.7,1.5);S.add(head,head.target);
const pm=new THREE.PMREMGenerator(R),envS=new THREE.Scene(),skyE=new THREE.Mesh(sky.geometry,sky.material);skyE.frustumCulled=false;envS.add(skyE);const gr=new THREE.Mesh(new THREE.CircleGeometry(3000,24).rotateX(-Math.PI/2).translate(0,-12,0),new THREE.MeshBasicMaterial({color:0x55544e}));envS.add(gr);let envT=null;
const E={h:13.4,rain:0,rt:0};let sunDir=new THREE.Vector3();
function light(full){const h=E.h,el=Math.sin((h-5.2)/15.6*Math.PI)*52*Math.PI/180,az=(h-13.2)*15*Math.PI/180+Math.PI; // clockwise from north; summer
  const day=THREE.MathUtils.smoothstep(el,-.06,.22),dusk=Math.max(0,1-Math.abs(el-.035)/.16)*(1-E.rain*.7),night=1-THREE.MathUtils.smoothstep(el,-.03,.16);
  sunDir.set(Math.sin(az)*Math.cos(el),Math.sin(el),-Math.cos(az)*Math.cos(el)).normalize();const ov=Math.min(1,E.rain*1.4);skyU.over.value=ov;skyU.day.value=day;skyU.dusk.value=dusk;skyU.sun.value.copy(sunDir);skyU.rot.value=.5949-(Math.atan2(sunDir.z,sunDir.x)/6.28318+.5);
  const mo=el<-.02;const L=mo?sunDir.clone().multiplyScalar(-1):sunDir;if(mo)L.set(-.45,.72,.4).normalize();else L.y=Math.max(L.y,.09);E.L=L.clone().normalize();sun.color.set(mo?0x8fa9d6:0xfff0da).lerp(new THREE.Color(0xff9a52),mo?0:dusk*.75);sun.intensity=(mo?.16:3.9*THREE.MathUtils.smoothstep(el,-.02,.2)+.35*dusk)*(1-ov*.86);
  hemi.intensity=.14+.75*day;hemi.color.set(day>.3?0xbcd2ea:0x33415e);U.night.value=night;U.lit.value=h>23.2||h<6?.16:h>21?.62:.45;
  const f=new THREE.Color(.55,.66,.74).lerp(new THREE.Color(.5,.53,.55),ov).multiplyScalar(day*.92).add(new THREE.Color(.014,.016,.022)).add(new THREE.Color(.34,.19,.12).multiplyScalar(dusk*.6));S.fog.color.copy(f);S.fog.density=.00075+.0014*E.rain+.0003*night;
  W.glow&&(W.glow.emissiveIntensity=night*5,W.pool.opacity=night*.30);life&&(life.lightM.opacity=night*.35);for(const m of W.sm||[])m.emissiveIntensity=night*.55;head.intensity=night*16;const on=night>.05;for(const p of pts)p.visible=on;head.visible=on;gr.material.color.setRGB(.10*day+.004,.098*day+.004,.088*day+.004);
  R.toneMappingExposure=.86+.35*night+.1*ov;if(full){const g=skyU.gain.value;const t=pm.fromScene(envS,0,1,5000);if(envT)envT.dispose();envT=t;S.environment=t.texture;S.environmentIntensity=1.15+.1*night;skyU.gain.value=g}}
// ---------- world ----------
const W=new World(S);let bike,life,riders,pilot=null,mode=0,auto=false,ready=false,stat=(t,p)=>{$('#stat').textContent=t;$('#prog i').style.width=p*100+'%'};const snd=new Audio;
const PL={a:{t:'Domkirken',p:[948,112],a:0},b:{t:'Gartnerbyen',p:[-880,62],a:0},hca:{t:'H.C. Andersens Hus',p:[1012,-170],a:0},rt:{t:'Rådhuset, Flakhaven',p:[930,55],a:0},tr:{t:'Trekløveren',p:[-1090,30],a:0},br:{t:'Broen over banen',p:[-900,285],a:0}};
const key={},inp={f:0,s:0,b:false,sp:false};let look=[0,0],lookT=0,drag=null;
const say=(t,ms=2600)=>{const m=$('#msg');m.textContent=t;m.classList.add('show');clearTimeout(say.t);say.t=setTimeout(()=>m.classList.remove('show'),ms)};
function routePts(){const w=W.w;return w.route.map(i=>w.pts[i])}
function toStart(k){const q=PL[k];const P=routePts();let bi=0,m=1e9;P.forEach((p,i)=>{const d=Math.hypot(p[0]-q.p[0],p[1]-q.p[1]);if(d<m){m=d;bi=i}});const[x,z]=q.snap===false?q.p:P[bi],n=P[Math.min(bi+2,P.length-1)],o=P[Math.max(0,Math.min(bi,P.length-3))];bike.place(x,z,q.h??Math.atan2(-(n[1]-o[1]),n[0]-o[0]));cs=null;if(pilot){pilot=null;auto=false}W.update(bike.x,bike.z)}
const TI=[['Formiddag',10.2],['Middag',13.4],['Aftensol',19.9],['Skumring',20.75],['Nat',23]];let ti=1;
const act={c(){mode=(mode+1)%3;cs=null;say(['Bag cyklisten','Førsteperson','Fri højde'][mode])},n(){ti=(ti+1)%TI.length;E.h=TI[ti][1];light(true);say(TI[ti][0])},r(){E.rt=E.rt?0:1;say(E.rt?'Regn':'Tørvejr')},
 g(){auto=!auto;if(auto){pilot=new Pilot(bike,routePts());pilot.nearest();say('Autotur mod H.C. Andersens Hus.\nTryk G eller styr selv for at stoppe.')}else pilot=null;$('[data-k=g]').classList.toggle('on',auto)},
 j(){const k=Object.keys(PL);act.i=((act.i??-1)+1)%k.length;toStart(k[act.i]);say(PL[k[act.i]].t)},m(){snd.on=!snd.on;say(snd.on?'Lyd til':'Lyd fra')},b(){snd.bell()},h(){say('W A S D eller pile: cykl og styr\nShift: spurt, mellemrum: brems\nC kamera, N tid, R regn, G autotur, J sted, B klokke, M lyd\nTræk med musen for at se dig omkring',8000)}};
addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey)return;const k=e.key.toLowerCase();if(!e.repeat&&act[k]&&ready)act[k]();key[k]=1;if([' ','arrowup','arrowdown','arrowleft','arrowright'].includes(k))e.preventDefault()});addEventListener('keyup',e=>key[e.key.toLowerCase()]=0);addEventListener('blur',()=>{for(const k in key)key[k]=0});
document.querySelectorAll('[data-k]').forEach(b=>b.onclick=()=>{act[b.dataset.k]();b.blur()});
$('#c').addEventListener('pointerdown',e=>{drag=[e.clientX,e.clientY,...look]});addEventListener('pointermove',e=>{if(drag){look=[drag[2]-(e.clientX-drag[0])*.005,Math.max(-.9,Math.min(.9,drag[3]-(e.clientY-drag[1])*.004))];lookT=3}});addEventListener('pointerup',()=>drag=null);
let touch=null;{const s=$('#stick'),mv=e=>{const r=s.getBoundingClientRect(),x=(e.clientX-r.left)/r.width*2-1,y=(e.clientY-r.top)/r.height*2-1;touch=[Math.max(-1,Math.min(1,x)),Math.max(-1,Math.min(1,y))];s.firstElementChild.style.transform=`translate(${touch[0]*38}px,${touch[1]*38}px)`};s.onpointerdown=e=>{s.setPointerCapture(e.pointerId);mv(e)};s.onpointermove=e=>touch&&mv(e);s.onpointerup=s.onpointercancel=()=>{touch=null;s.firstElementChild.style.transform=''}}
// ---------- rain ----------
const RN=2600,rg=new THREE.BufferGeometry(),rp=new Float32Array(RN*6);for(let i=0;i<RN;i++){const x=Math.random()*36,y=Math.random()*18,z=Math.random()*36;rp.set([x,y,z,x,y+.42,z],i*6)}rg.setAttribute('position',new THREE.BufferAttribute(rp,3));
const rainM=new THREE.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{t:U.time,c:{value:new THREE.Vector3},o:{value:0}},vertexShader:'uniform float t;uniform vec3 c;varying float a;void main(){vec3 p=position;float e=fract(float(gl_VertexID)*.5)>.25?1.:0.;p.y-=e*.42;p.y=mod(p.y-t*11.-c.y,18.)-7.+e*.42;p.x=mod(p.x-c.x+t*1.1,36.)-18.+e*.04;p.z=mod(p.z-c.z,36.)-18.;a=1.-length(p.xz)/18.;gl_Position=projectionMatrix*viewMatrix*vec4(p+c,1.);}',fragmentShader:'uniform float o;varying float a;void main(){gl_FragColor=vec4(.75,.8,.86,a*o*.34);}'});const rain=new THREE.LineSegments(rg,rainM);rain.frustumCulled=false;rain.visible=false;S.add(rain);
// ---------- minimap ----------
let mapC;function minimap(){const w=W.cw>>1,h=W.ch>>1,c=mapC=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d'),I=x.createImageData(w,h),P={0:[166,190,140],1:[250,250,247],2:[226,224,218],3:[150,182,222],4:[232,226,212],5:[222,214,198],6:[222,214,198],7:[214,200,170],8:[120,170,205],9:[176,140,120],10:[170,165,160],12:[120,140,100]};for(let j=0;j<h;j++)for(let i=0;i<w;i++){const k=P[W.cls[j*2*W.cw+i*2]]||P[0],o=(j*w+i)*4;I.data[o]=k[0];I.data[o+1]=k[1];I.data[o+2]=k[2];I.data[o+3]=255}x.putImageData(I,0,0);
  x.strokeStyle='#e0592a';x.lineWidth=3.5;x.lineJoin='round';x.globalAlpha=.85;x.beginPath();routePts().forEach((p,i)=>x[i?'lineTo':'moveTo'](p[0]-W.x0,p[1]+W.n1));x.stroke()}
function drawMap(){const c=$('#map'),x=c.getContext('2d');x.setTransform(1,0,0,1,0,0);x.fillStyle='#9fb08c';x.fillRect(0,0,400,400);x.translate(200,230);x.scale(1.9,1.9);x.rotate(bike.a-Math.PI/2);x.drawImage(mapC,-(bike.x-W.x0),-(bike.z+W.n1));x.setTransform(1,0,0,1,200,230);x.fillStyle='#16262e';x.strokeStyle='#fff';x.lineWidth=4;x.beginPath();x.moveTo(0,-17);x.lineTo(12,13);x.lineTo(0,7);x.lineTo(-12,13);x.closePath();x.stroke();x.fill()}
let SG;function street(){if(!SG){SG=new Map();for(const y of W.w.ways)if(y.n)for(let i=0;i<y.p.length-1;i++){const a=W.w.pts[y.p[i]],b=W.w.pts[y.p[i+1]],n=Math.ceil(Math.hypot(a[0]-b[0],a[1]-b[1])/20);for(let k=0;k<=n;k++){const q=(Math.floor((a[0]+(b[0]-a[0])*k/n)/30))+'_'+Math.floor((a[1]+(b[1]-a[1])*k/n)/30);(SG.get(q)||SG.set(q,new Set).get(q)).add([a,b,y].join?y:0);(y.s??=new Set).add(q)}}}
  let m=16,s='';const gx=Math.floor(bike.x/30),gz=Math.floor(bike.z/30);for(let i=-1;i<2;i++)for(let j=-1;j<2;j++)for(const y of SG.get((gx+i)+'_'+(gz+j))||[])for(let k=0;k<y.p.length-1;k++){const a=W.w.pts[y.p[k]],b=W.w.pts[y.p[k+1]],dx=b[0]-a[0],dz=b[1]-a[1],t=Math.max(0,Math.min(1,((bike.x-a[0])*dx+(bike.z-a[1])*dz)/(dx*dx+dz*dz||1))),d=Math.hypot(a[0]+dx*t-bike.x,a[1]+dz*t-bike.z);if(d<m){m=d;s=y.n}}$('#sname').textContent=s;$('#sarea').textContent=bike.x<-590&&bike.x>-1180&&bike.z>-200&&bike.z<360?'Gartnerbyen':bike.x>700?'Indre by':'Ruten mellem Bolbro og centrum'}
// ---------- camera ----------
let cs=null;const cp=new THREE.Vector3,ct=new THREE.Vector3;
function camera(dt){const b=bike;if(!drag){lookT-=dt;if(lookT<0){look[0]*=1-Math.min(1,dt*3);look[1]*=1-Math.min(1,dt*3)}}const fp=mode==1,a=b.a+look[0];if(!cs)cs={a:b.a,y:b.y,d:4.3};const da=Math.atan2(Math.sin(b.a-cs.a),Math.cos(b.a-cs.a));cs.a+=da*Math.min(1,dt*(fp?14:3.6));cs.y+=(b.y-cs.y)*Math.min(1,dt*(fp?22:7));
  if(fp){const bob=Math.sin(b.ped*2)*.006*Math.min(1,b.cad/3),A=b.a,c=Math.cos(A),s=Math.sin(A),L=b.lean,hx=-.44,hy=1.63+bob;cp.set(b.x+c*hx-s*Math.sin(L)*hy*.6*-1,cs.y+hy*Math.cos(L),b.z-s*hx-c*Math.sin(L)*hy*.6*-1);cam.position.copy(cp);const aa=b.a+look[0]+b.st*.22,pi=-.25+look[1]+b.pitch*.8;ct.set(cp.x+Math.cos(aa)*Math.cos(pi),cp.y+Math.sin(pi),cp.z-Math.sin(aa)*Math.cos(pi));cam.up.set(0,1,0);cam.lookAt(ct);cam.rotateZ(-L*.45*-1)}
  else{const A=cs.a+look[0],want=mode==2?11:4.3,hi=(mode==2?6.5:2.15)-look[1]*3;let d=want;for(let k=.8;k<want;k+=.25){const c=W.c(b.x-Math.cos(A)*k,b.z+Math.sin(A)*k);if(c==9&&mode!=2){d=Math.max(.9,k-.35);break}}cs.d+=(d-cs.d)*Math.min(1,dt*(d<cs.d?12:2.5));const x=b.x-Math.cos(A)*cs.d,z=b.z+Math.sin(A)*cs.d;cam.position.set(x,Math.max(cs.y+.3+hi*(.45+.55*cs.d/want),W.ht(x,z)+.4),z);ct.set(b.x+Math.cos(A)*2.2,cs.y+1.25+look[1]*.6,b.z-Math.sin(A)*2.2);cam.up.set(0,1,0);cam.lookAt(ct)}
  sky.position.copy(cam.position)}
function shadow(){const L=E.L,f=SE*.55,A=mode==1?bike.a+look[0]:(cs?cs.a:bike.a)+look[0];let x=bike.x+Math.cos(A)*f,z=bike.z-Math.sin(A)*f,y=bike.y;const t=2*SE/SM,r=new THREE.Vector3(0,1,0).cross(L).normalize(),u=L.clone().cross(r),p=new THREE.Vector3(x,y,z),a=p.dot(r),b=p.dot(u);p.addScaledVector(r,Math.round(a/t)*t-a).addScaledVector(u,Math.round(b/t)*t-b);sun.target.position.copy(p);sun.position.copy(p).addScaledVector(L,200)}
// ---------- main loop ----------
let last=0,fr=0,acc=0,fps=60,ft=0,slow=0;
function sim(dt){if(auto&&pilot){const k=pilot.input(dt);Object.assign(inp,k);if(key.w||key.s||key.a||key.d||key.arrowup||key.arrowdown||key.arrowleft||key.arrowright||touch)act.g();else if(pilot.done){act.g();say('Fremme ved H.C. Andersens Hus')}}
  if(!auto){const f=(key.w||key.arrowup?1:0)-(key.s||key.arrowdown?1:0),s=(key.a||key.arrowleft?1:0)-(key.d||key.arrowright?1:0);inp.f=touch?-touch[1]:f;inp.s=touch?-touch[0]:s;inp.b=!!key[' '];inp.sp=!!key.shift}
  if(frz){bike.v=0;return}const hv=Math.abs(bike.v),h0=bike.hit;const n=Math.max(1,Math.ceil(dt/.0167));for(let i=0;i<n;i++)bike.step(dt/n,inp);if(bike.hit>h0&&hv>2)snd.thud();const c=life&&life.hitPlayer(bike);if(c){const X=bike.x+c[0]*.12,Z=bike.z+c[1]*.12;if(!bike.bad(X,Z)){bike.x=X;bike.z=Z}bike.v*=.86}}
let frz=false;function frame(t){requestAnimationFrame(frame);const dt=Math.min(.05,(t-last)/1000||.016);last=t;if(!ready&&!bike)return;if(ready&&Q.has('shot')&&!Q.has('live'))return;tick(dt);fps+=((1000/Math.max(1,t-ft))-fps)*.04;ft=t;
  if(ready&&fr>240&&!Q.has('shot')){if(fps<38)slow+=dt;else slow=Math.max(0,slow-dt*.5);if(slow>3&&pr>.75){pr=Math.max(.75,pr*.85);slow=0;fit();W.hd=Math.max(90,W.hd-20)}}}
function tick(dt){U.time.value+=dt;fr++;sim(dt);life?.update(dt,bike,dens);riders?.pose(0,bike,mode==1);riders?.flush();camera(dt);if(fr%12==1){W.update(cam.position.x,cam.position.z);street()}shadow();
  if(Math.abs(E.rt-E.rain)>.002){const o=Math.round(E.rain*5);E.rain+=Math.sign(E.rt-E.rain)*Math.min(dt*.35,Math.abs(E.rt-E.rain));light(Math.round(E.rain*5)!=o||Math.abs(E.rt-E.rain)<.01)}U.wet.value+=((E.rain>.2?1:0)-U.wet.value)*Math.min(1,dt*(E.rain>.2?.3:.06));rain.visible=E.rain>.05;rainM.uniforms.o.value=E.rain;rainM.uniforms.c.value.copy(cam.position);
  if(U.night.value>.05&&fr%15==2){const L=W.lamps.map(l=>[Math.hypot(l[0]-bike.x-Math.cos(bike.a)*9,l[2]-bike.z+Math.sin(bike.a)*9),l]).filter(a=>a[0]<70).sort((a,b)=>a[0]-b[0]);pts.forEach((p,i)=>{const l=L[i];if(l){p.position.set(l[1][0],l[1][1]-.25,l[1][2]);p.intensity=U.night.value*15}else p.intensity=0})}
  W.grass(cam.position.x,cam.position.z,Math.cos(bike.a+look[0]),-Math.sin(bike.a+look[0]));
  {const c=Math.cos(bike.a+bike.st),s=Math.sin(bike.a+bike.st);head.position.set(bike.x+c*.7,bike.y+.9,bike.z-s*.7);head.target.position.set(bike.x+c*9,bike.y-.3,bike.z-s*9)}
  if(fr%3==0){drawMap();$('#kmh').textContent=Math.round(Math.abs(bike.v)*3.6)}
  if(fr%6==0&&life&&snd.c){let T=99,C=99,tv=0;for(const r of life.tr)for(const u of r.u){const d=Math.hypot(u.x-bike.x,u.z-bike.z);if(d<T){T=d;tv=Math.min(1,r.v/8)}}for(const c of life.cars)if(c.on)C=Math.min(C,Math.hypot(c.x-bike.x,c.z-bike.z));snd.update(dt*6,bike,{cls:W.c(bike.x,bike.z),wet:U.wet.value,rain:E.rain,night:U.night.value,tram:T,car:C,tv})}
  draw()}
const draw=()=>{R.info.reset();post.render(S,cam,{night:U.night.value,time:U.time.value})};
let dens=+(Q.get('people')||1);
async function boot(){try{make();stat('Henter kortet',.05);await W.meta();stat('Bygger byen',.2);bike=new Bike(W);const st=Q.get('at')||'b';toStart(PL[st]?st:'b');
  const ks=Object.keys(W.w.tiles),dist=(k,p)=>{const[i,j]=k.split('_').map(Number);return Math.hypot(W.x0+(i+.5)*128-p[0],-(W.n0+(j+.5)*128)-p[1])};const s1=[bike.x,bike.z],s2=st=='b'?PL.a.p:PL.b.p,near=ks.filter(k=>dist(k,s1)<330).sort((a,b)=>dist(a,s1)-dist(b,s1)),rest=ks.filter(k=>!near.includes(k)).sort((a,b)=>Math.min(dist(a,s2),dist(a,s1)*1.2)-Math.min(dist(b,s2),dist(b,s1)*1.2));
  let n=0;const pool=async(L,c,cb)=>{let i=0;await Promise.all([...Array(c)].map(async()=>{while(i<L.length){const k=L[i++];await W.loadTile(k).catch(e=>console.error(k,e));cb?.()}}))};
  W.props();stat('Planter træer',.3);await pool(near,6,()=>stat('Bygger gader og huse',.3+.55*(++n/near.length)));
  riders=new Riders(S,14,W);bike.boot=true;life=new Life(S,W,riders);minimap();light(true);W.update(bike.x,bike.z);for(let i=0;i<40;i++)life.update(.05,bike,dens);bike.boot=false;stat('Klar',.95);tick(.016);stat('Klar. '+((performance.now()-T0)/1000).toFixed(1)+' sekunder',1);window.T_READY=(performance.now()-T0)/1000;$('#go').hidden=false;requestAnimationFrame(frame);
  await pool(rest,3);window.T_ALL=(performance.now()-T0)/1000;if(Q.has('shot'))go()}catch(e){console.error(e);stat('Kunne ikke starte: '+e.message,0)}}
function go(k){if(k)toStart(k);$('#start').classList.add('off');$('#hud').hidden=false;ready=true;if(!Q.has('shot')){snd.start();setTimeout(()=>$('#start').remove(),700)}}
document.querySelectorAll('[data-go]').forEach(b=>b.onclick=()=>go(b.dataset.go));
// draw calls and triangles of the main view and of the shadow pass apart
function count(){const g=R.getContext(),I=R.info.render,n=s=>{sun.castShadow=s;post.reset=1;R.info.reset();R.setRenderTarget(post.rt||null);R.render(S,cam);const r=[I.calls,I.triangles];R.setRenderTarget(null);return r};n(true);const a=n(true),b=n(false);sun.castShadow=true;n(true);return{main:b,shadow:[a[0]-b[0],a[1]-b[1]],all:a}}
window.G={count,M,post,S,Bike,Pilot,routePts,cam,R,W,E,U,get bike(){return bike},get life(){return life},act,light,tick,toStart,go,THREE,set mode(v){mode=v;cs=null},set freeze(v){frz=v},info:()=>({fps:Math.round(fps),calls:post.calls,tris:post.tris,geo:R.info.memory.geometries,pr}),
 view(x,y,z,tx,ty,tz){ // fixed camera for screenshots
  U.time.value+=.1;sky.position.set(x,y,z);cam.position.set(x,y,z);cam.up.set(0,1,0);cam.lookAt(tx,ty,tz);W.update(x,z);{const l=Math.hypot(tx-x,tz-z)||1;W.grass(x,z,(tx-x)/l,(tz-z)/l)}const b={...bike};bike.x=x;bike.z=z;bike.a=Math.atan2(-(tz-z),tx-x);bike.y=W.ht(x,z);const m=mode;mode=1;const l=look;look=[0,0];shadow();look=l;mode=m;Object.assign(bike,b);draw()}};
boot();
