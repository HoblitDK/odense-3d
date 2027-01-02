// Post-processing in one pass chain: contact shadows from depth (half size), glow, tone mapping, colour grade
import * as THREE from 'three';
const VS='varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}';
const HALF=THREE.HalfFloatType;
export class Post{
  constructor(R){this.R=R;this.on=true;const g=new THREE.PlaneGeometry(2,2);this.cam=new THREE.OrthographicCamera(-1,1,1,-1,0,1);this.sc=new THREE.Scene();this.q=new THREE.Mesh(g,null);this.q.frustumCulled=false;this.sc.add(this.q);
    const m=(f,u)=>new THREE.ShaderMaterial({vertexShader:VS,fragmentShader:f,uniforms:u,depthTest:false,depthWrite:false,toneMapped:false});const t=()=>({value:null});
    this.ao=m(`varying vec2 v;uniform highp sampler2D tZ;uniform mat4 P,I;uniform vec2 px;uniform float fr;
      vec3 pos(vec2 u){float z=textureLod(tZ,u,0.).r;vec4 p=I*vec4(vec3(u,z)*2.-1.,1.);return p.xyz/p.w;}
      void main(){float z0=texture2D(tZ,v).r;vec3 p=pos(v);if(z0>.999999||-p.z>140.){gl_FragColor=vec4(1.,-p.z,0.,1.);return;}
        vec2 e=px;vec3 r=pos(v+vec2(e.x,0.))-p,l=p-pos(v-vec2(e.x,0.)),u=pos(v+vec2(0.,e.y))-p,d=p-pos(v-vec2(0.,e.y));vec3 dx=abs(r.z)<abs(l.z)?r:l,dy=abs(u.z)<abs(d.z)?u:d;vec3 n=normalize(cross(dx,dy));
        float a=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))*6.2832;float oc=0.;const int N=12;
        for(int s=0;s<2;s++){float R=s==0?.45:1.9;float sr=clamp(R*P[1][1]*.5/-p.z,2.*px.y,.22);float o=0.;
          for(int i=0;i<N;i++){float f=(float(i)+.5)/float(N),t=a+float(i)*2.39996+float(s);vec2 uv=v+vec2(cos(t),sin(t))*vec2(px.x/px.y,1.)*sr*sqrt(f);vec3 q=pos(uv)-p;float L=length(q);o+=max(dot(q/max(L,1e-3),n)-.09,0.)*smoothstep(R*1.6,R*.3,L);}
          oc+=o/float(N)*(s==0?1.5:1.35);}
        gl_FragColor=vec4(clamp(1.-oc,0.,1.),-p.z,0.,1.);}`,{tZ:t(),P:{value:new THREE.Matrix4},I:{value:new THREE.Matrix4},px:{value:new THREE.Vector2},fr:{value:0}});
    this.bl=m(`varying vec2 v;uniform sampler2D t;uniform vec2 d;void main(){vec2 c=texture2D(t,v).rg;float s=c.r,w=1.;for(int i=1;i<6;i++)for(int k=-1;k<2;k+=2){vec2 q=textureLod(t,v+d*float(i*k),0.).rg;float g=exp(-abs(q.g-c.g)*1.6/(1.+c.g*.12));s+=q.r*g;w+=g;}gl_FragColor=vec4(s/w,c.g,0.,1.);}`,{t:t(),d:{value:new THREE.Vector2}});
    this.dn=m(`varying vec2 v;uniform sampler2D t;uniform vec2 px;uniform float th;void main(){vec3 c=vec3(0.);for(int i=-1;i<2;i+=2)for(int j=-1;j<2;j+=2)c+=min(texture2D(t,v+px*vec2(i,j)).rgb,vec3(12.));c*=.25;float l=max(c.r,max(c.g,c.b));gl_FragColor=vec4(c*smoothstep(th,th*2.+.01,l+step(th,-.5)),1.);}`,{t:t(),px:{value:new THREE.Vector2},th:{value:1}});
    this.up=m(`varying vec2 v;uniform sampler2D t,b;uniform vec2 px;void main(){vec3 c=vec3(0.);for(int i=-1;i<2;i++)for(int j=-1;j<2;j++)c+=texture2D(t,v+px*vec2(i,j)*1.3).rgb*(i==0?2.:1.)*(j==0?2.:1.);gl_FragColor=vec4(c/16.*.72+texture2D(b,v).rgb*.5,1.);}`,{t:t(),b:t(),px:{value:new THREE.Vector2}});
    this.cp=m(`varying vec2 v;uniform sampler2D t;uniform highp sampler2D tZ;uniform vec2 nf;void main(){float z=texture2D(tZ,v).r*2.-1.;gl_FragColor=vec4(min(texture2D(t,v).rgb,vec3(20.)),2.*nf.x*nf.y/(nf.y+nf.x-z*(nf.y-nf.x)));}`,{t:t(),tZ:t(),nf:{value:new THREE.Vector2}});
    this.out=m(`varying vec2 v;uniform sampler2D t,tA,tB;uniform float ao,bloom,ex,night,time,wet;
      vec3 rrt(vec3 c){vec3 a=c*(c+.0245786)-.000090537,b=c*(.983729*c+.4329510)+.238081;return a/b;}
      vec3 aces(vec3 c){const mat3 A=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777),B=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);return clamp(B*rrt(A*c),0.,1.);}
      float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
      void main(){vec3 c=texture2D(t,v).rgb;float a=texture2D(tA,v).r;a=mix(1.,a,ao);float l=dot(c,vec3(.2126,.7152,.0722));c*=mix(vec3(a),vec3(1.),clamp(l*.35,0.,.45));c+=texture2D(tB,v).rgb*bloom;c*=ex/.6;c=aces(c);
        c=mix(vec3(.0031308)*0.+c*12.92,1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,c));
        float g=dot(c,vec3(.3,.59,.11));c=mix(vec3(g),c,1.05);c=mix(c,c*c*(3.-2.*c),.18);c=mix(c*vec3(.985,.995,1.025),c*vec3(1.018,1.005,.975),smoothstep(.15,.75,g));
        vec2 q=v-.5;c*=1.-dot(q,q)*.34;c+=(h(gl_FragCoord.xy+fract(time)*71.)-.5)*.012;gl_FragColor=vec4(c,1.);}`,{t:t(),tA:t(),tB:t(),ao:{value:1},bloom:{value:.05},ex:{value:1},night:{value:0},time:{value:0},wet:{value:0}});
    this.w=0;this.useAO=this.useBloom=true;this.white=new THREE.DataTexture(new Uint8Array([255,255,255,255]),1,1);this.white.needsUpdate=true;this.black=new THREE.DataTexture(new Uint8Array([0,0,0,255]),1,1);this.black.needsUpdate=true}
  size(w,h){if(w==this.w&&h==this.h)return;this.w=w;this.h=h;for(const k of['rt','a','b','pv',...(this.m||[]).map((_,i)=>'')])this[k]?.dispose?.();this.m?.forEach(x=>x.dispose());
    const o={type:HALF,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter};const d=new THREE.DepthTexture(w,h);d.type=THREE.UnsignedIntType;this.rt=new THREE.WebGLRenderTarget(w,h,{...o,samples:this.samples??4,depthTexture:d});const W=w>>1,H=h>>1;this.a=new THREE.WebGLRenderTarget(W,H,{...o,depthBuffer:false});this.b=this.a.clone();this.pv=new THREE.WebGLRenderTarget(W,H,{type:HALF,minFilter:THREE.NearestFilter,magFilter:THREE.LinearFilter,depthBuffer:false});this.m=[];for(let i=1,x=W,y=H;i<=5;i++){x=Math.max(2,x>>1);y=Math.max(2,y>>1);this.m.push(new THREE.WebGLRenderTarget(x,y,{...o,depthBuffer:false}),new THREE.WebGLRenderTarget(x,y,{...o,depthBuffer:false}))}}
  pass(mat,rt){this.q.material=mat;this.R.setRenderTarget(rt);this.R.render(this.sc,this.cam)}
  render(S,cam,env){const R=this.R,v=this.v??=new THREE.Vector2;if(!this.on){R.setRenderTarget(null);R.render(S,cam);return}
    R.getDrawingBufferSize(v);this.size(v.x,v.y);const tm=R.toneMapping;R.toneMapping=THREE.NoToneMapping;R.setRenderTarget(this.rt);R.clear();R.render(S,cam);this.calls=R.info.render.calls;this.tris=R.info.render.triangles;const sh=R.shadowMap.autoUpdate;R.shadowMap.autoUpdate=false;
    if(this.useAO){const W=this.a.width,H=this.a.height,A=this.ao.uniforms;A.tZ.value=this.rt.depthTexture;A.P.value.copy(cam.projectionMatrix);A.I.value.copy(cam.projectionMatrixInverse);A.px.value.set(1/W,1/H);this.pass(this.ao,this.a);
    const B=this.bl.uniforms;B.t.value=this.a.texture;B.d.value.set(1/W,0);this.pass(this.bl,this.b);B.t.value=this.b.texture;B.d.value.set(0,1/H);this.pass(this.bl,this.a)}
    let src=this.rt;if(this.useBloom){const D=this.dn.uniforms;for(let i=0;i<5;i++){D.t.value=src.texture;D.px.value.set(1/src.width,1/src.height);D.th.value=i?-1:(env.night>.3?.55:1.6);const t=this.m[i*2];this.pass(this.dn,t);src=t}
    const Uu=this.up.uniforms;for(let i=3;i>=0;i--){Uu.t.value=src.texture;Uu.b.value=this.m[i*2].texture;Uu.px.value.set(1/src.width,1/src.height);const t=this.m[i*2+1];this.pass(this.up,t);src=t}}
    const O=this.out.uniforms;O.t.value=this.rt.texture;O.tA.value=this.useAO?this.a.texture:this.white;O.tB.value=this.useBloom?src.texture:this.black;O.ex.value=R.toneMappingExposure;O.bloom.value=.05+.11*env.night;O.night.value=env.night;O.time.value=env.time;this.pass(this.out,null);if(env.ssr){const C=this.cp.uniforms,u=env.ssr;C.t.value=this.rt.texture;C.tZ.value=this.rt.depthTexture;C.nf.value.set(cam.near,cam.far);this.pass(this.cp,this.pv);R.setRenderTarget(null);u.prev.value=this.pv.texture;u.pv.value.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);u.ssr.value=1}R.shadowMap.autoUpdate=sh;R.toneMapping=tm}
}
