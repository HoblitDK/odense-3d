// Sun shadows in four distance steps: sharp at the wheel, still there on the far side of the city.
// Four lights with the same direction share one sun in the shader; each has its own shadow map and its own pace of renewal.
import * as THREE from 'three';
const SIZE=[12,45,180,1000],BIAS=[.014,.035,.11,.7],TXT=i=>`{vec3 p=vDirectionalShadowCoord[${i}].xyz/vDirectionalShadowCoord[${i}].w;float e=max(abs(p.x-.5),abs(p.y-.5)),k=sw*(1.-smoothstep(${i==3?'.47,.499':'.40,.48'},e))*step(p.z,1.);if(k>.002){DirectionalLightShadow d=directionalLightShadows[${i}];ss+=k*getShadow(directionalShadowMap[${i}],d.shadowMapSize,d.shadowIntensity,d.shadowBias,d.shadowRadius,vDirectionalShadowCoord[${i}]);sw-=k;}}`;
{const C=THREE.ShaderChunk,s=C.lights_fragment_begin,a=s.indexOf('#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )'),b=s.indexOf('#if ( NUM_RECT_AREA_LIGHTS > 0 )');
 if(a<0||b<a)console.error('shadow: light code of the library has changed');
 else C.lights_fragment_begin=s.slice(0,a)+`#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
 DirectionalLight directionalLight=directionalLights[0];getDirectionalLightInfo(directionalLight,directLight);
 #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS == 4
 if(receiveShadow){float sw=1.,ss=0.;${[0,1,2,3].map(TXT).join('')}directLight.color*=ss+sw;}
 #endif
 RE_Direct(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);
#endif
`+s.slice(b)}
export class Sun{
  constructor(S,R,W,crowds){this.R=R;this.W=W;this.crowds=crowds;this.k=1;this.px=2048;this.fr=0;this.every=[1,1,5];this.L=SIZE.map((s,i)=>{const l=new THREE.DirectionalLight(0xffffff,1);l.castShadow=true;l.shadow.mapSize.set(2048,2048);l.shadow.bias=-.00018;l.shadow.normalBias=BIAS[i];l.due=true;l.c=[1e9,0,0];l.d=new THREE.Vector3();S.add(l,l.target);return l});this.size();
    const f=R.shadowMap.render,me=this;R.shadowMap.render=function(l,s,c){if(!l.length||s!==S||!this.autoUpdate&&!this.needsUpdate)return f.call(this,l,s,c);
      me.L.forEach((q,i)=>{if(!q.due)return;q.due=false;me.pass(i,true);f.call(this,[q],s,c);me.pass(i,false)});for(const q of l)if(!me.L.includes(q))f.call(this,[q],s,c)}}
  set(color,intensity){for(const l of this.L){l.color.copy(color);l.intensity=intensity}}
  all(){for(const l of this.L)l.due=true}
  size(){this.L.forEach((l,i)=>{const s=this.r(i);Object.assign(l.shadow.camera,{left:-s,right:s,top:s,bottom:-s,near:5,far:i==3?4200:900});l.shadow.camera.updateProjectionMatrix();l.shadow.normalBias=BIAS[i]*(s/SIZE[i])*2048/this.px;l.due=true})}
  r(i){return SIZE[i]*(i==3?1:i==2?Math.min(this.k,3):this.k)}
  quality(px,every){this.every=every;if(px!=this.px){this.px=px;for(const l of this.L){l.shadow.mapSize.set(px,px);l.shadow.map?.dispose();l.shadow.map=null}this.size()}}
  // x,y,z: rider; (c,s): direction of view on the ground; alt: height of the helicopter
  update(x,y,z,c,s,alt,L,now){const k=alt<12?1:alt<45?2.4:alt<120?5:9;if(k!=this.k){this.k=k;this.size()}this.fr++;
    const r=new THREE.Vector3(0,1,0).cross(L).normalize(),u=L.clone().cross(r),p=new THREE.Vector3;
    this.L.forEach((l,i)=>{const R=this.r(i),f=R*(i==0?.62:i==3?.2:.55),X=x+c*f,Z=z-s*f,turned=l.d.dot(L)<.99999;
      if(!now&&!l.due){if(i<3){if(this.fr%this.every[i]!=(i==2?3:0)%this.every[i])return}else if(Math.hypot(X-l.c[0],Z-l.c[2])<130&&!(turned&&this.fr%20==0)&&!(this.W.rev!=this.rev&&this.fr%30==0))return}
      if(i==3)this.rev=this.W.rev;l.due=true;l.c=[X,y,Z];l.d.copy(L);p.set(X,alt?this.W.ht(X,Z):y,Z);const t=2*R/this.px,a=p.dot(r),b=p.dot(u);p.addScaledVector(r,Math.round(a/t)*t-a).addScaledVector(u,Math.round(b/t)*t-b);l.target.position.copy(p);l.position.copy(p).addScaledVector(L,i==3?2100:420);l.updateMatrixWorld();l.target.updateMatrixWorld();
      if(i<3)this.W.shadowFill(i,p.x,p.z,R*1.42+12)})}
  // what casts a shadow in each step
  pass(i,on){const W=this.W;if(i<3)for(const f of W.fields)f.shadow(i,on);if(W.trees)W.trees.visible=on&&i==3;
    for(const c of this.crowds)c.L.forEach((l,j)=>{const hide=i==3||i==0&&j>0&&c.L.length>1;if(hide)l.m.visible=!on&&l.c>0});
    for(const t of W.tiles.values()){if(i==3){if(on){t.sv=[t.ground,t.base,t.hero,t.far,t.lo].map(m=>m&&m.visible);for(const m of[t.ground,t.base,t.hero,t.far])if(m)m.visible=false;if(t.lo)t.lo.visible=true}else if(t.sv){[t.ground,t.base,t.hero,t.far,t.lo].forEach((m,j)=>{if(m)m.visible=t.sv[j]});t.sv=null}}
      else if((i==2||W.lowCast)&&t.near&&t.hero&&t.far){t.hero.visible=!on;t.far.visible=on}}}}
