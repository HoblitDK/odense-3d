// All sounds are synthesised, so there are no audio files and no licences
export class Audio{
  constructor(){this.on=true}
  start(){if(this.c)return;const c=this.c=new (window.AudioContext||window.webkitAudioContext)(),m=this.m=c.createGain();m.gain.value=2.2;const lim=c.createDynamicsCompressor();lim.threshold.value=-12;lim.ratio.value=8;m.connect(lim);lim.connect(c.destination);
    const nb=c.createBuffer(1,c.sampleRate*4,c.sampleRate),d=nb.getChannelData(0);let b=0;for(let i=0;i<d.length;i++){const w=Math.random()*2-1;b=.97*b+.03*w;d[i]=w*.35+b*3}this.nb=nb;
    const loop=(type,f,q,g)=>{const s=c.createBufferSource();s.buffer=nb;s.loop=true;s.playbackRate.value=.8+Math.random()*.4;const F=c.createBiquadFilter();F.type=type;F.frequency.value=f;F.Q.value=q;const G=c.createGain();G.gain.value=g;s.connect(F).connect(G).connect(m);s.start();return{F,G}};
    this.city=loop('lowpass',260,.3,.10);this.wind=loop('bandpass',500,.5,0);this.tyre=loop('bandpass',1500,.7,0);this.rain=loop('highpass',2600,.3,0);this.rain2=loop('bandpass',900,.4,0);this.tram=loop('bandpass',210,1.4,0);this.car=loop('lowpass',420,.6,0);this.t=0;this.bird=3;this.step=0}
  set(p,v,t=.15){p.setTargetAtTime(v,this.c.currentTime,t)}
  tone(f,t0,dur,g,type='sine',f2){const c=this.c,o=c.createOscillator(),G=c.createGain();o.type=type;o.frequency.setValueAtTime(f,t0);if(f2)o.frequency.exponentialRampToValueAtTime(f2,t0+dur);G.gain.setValueAtTime(0,t0);G.gain.linearRampToValueAtTime(g,t0+.006);G.gain.exponentialRampToValueAtTime(.0001,t0+dur);o.connect(G).connect(this.m);o.start(t0);o.stop(t0+dur+.02)}
  bell(){if(!this.c)return;const t=this.c.currentTime;for(const k of[0,.13]){this.tone(2350,t+k,.9,.13);this.tone(3920,t+k,.55,.06);this.tone(5610,t+k,.3,.03)}}
  horn(){if(!this.c||!this.on)return;const t=this.c.currentTime;this.tone(415,t,.42,.10,'sawtooth');this.tone(523,t,.42,.08,'sawtooth')}
  thud(){if(this.c)this.tone(130,this.c.currentTime,.18,.3,'triangle',50)}
  chime(){const t=this.c.currentTime;[659,523,587,392].forEach((f,i)=>{this.tone(f,t+i*.6,1.9,.05);this.tone(f*2.76,t+i*.6,1,.014)})}
  update(dt,b,env){if(!this.c)return;const v=Math.abs(b.v),s=(x,y,t)=>this.set(x.G.gain,this.on?y:0,t);s(this.wind,Math.min(.16,v*v*.0016));this.set(this.wind.F.frequency,380+v*45);const rough={5:1.9,6:2.2,7:2,4:1.15}[env.cls]||1;s(this.tyre,Math.min(.14,v*.0085*rough*(1+env.wet*.8)));this.set(this.tyre.F.frequency,(env.wet>.3?2300:1000)+v*70/rough);s(this.rain,env.rain*.13);s(this.rain2,env.rain*.07);s(this.city,env.under?.035:.10*(1-.45*env.night));s(this.tram,Math.max(0,1-env.tram/45)**2*.5*env.tv);s(this.car,Math.max(0,1-env.car/28)**2*.32);
    // engine and rotor
    if(!this.eng){const c=this.c,o=c.createOscillator(),o2=c.createOscillator(),F=c.createBiquadFilter(),G=c.createGain();o.type='sawtooth';o2.type='triangle';F.type='lowpass';F.frequency.value=300;G.gain.value=0;o.connect(F);o2.connect(F);F.connect(G).connect(this.m);o.start();o2.start();this.eng={o,o2,F,G};
      const s=c.createBufferSource(),f=c.createBiquadFilter(),g=c.createGain(),A=c.createGain(),l=c.createOscillator(),lg=c.createGain();s.buffer=this.nb;s.loop=true;f.type='lowpass';f.frequency.value=420;g.gain.value=0;A.gain.value=.55;l.type='sawtooth';l.frequency.value=13;lg.gain.value=.45;l.connect(lg).connect(A.gain);s.connect(f).connect(A).connect(g).connect(this.m);s.start();l.start();this.rotor={g,f,l}}
    {const e=this.eng,car=b.kind=='car',hel=b.kind=='heli',w=this.on?1:0,rp=hel?b.rpm:0;this.set(e.G.gain,w*(car?.018+Math.min(.03,v*.0016):hel?rp*.02:0),.2);const f=car?34+(v%9)*5.5+v*1.5:90+rp*130;this.set(e.o.frequency,f,.12);this.set(e.o2.frequency,hel?f*4.02:f*2,.12);this.set(e.F.frequency,car?220+v*28:900,.2);this.set(this.rotor.g.gain,w*(hel?rp*rp*.5:0),.3);this.set(this.rotor.l.frequency,4+rp*11,.3)}
    if(!this.on)return;const t=this.c.currentTime;if(!b.kind&&b.cad<.5&&v>1){this.step-=dt;if(this.step<=0){this.step=.42/v;this.tone(3100,t,.014,.018,'square')}}
    if(env.cls==5||env.cls==6)if((this.rat=(this.rat||0)-dt*v)<0){this.rat=.35+Math.random()*.3;this.tone(240+Math.random()*160,t,.03,.03,'triangle')}
    this.bird-=dt;if(this.bird<0){this.bird=1.5+Math.random()*6;if(env.night<.4&&env.rain<.3){const f=2600+Math.random()*1900,n=2+Math.random()*4|0;for(let i=0;i<n;i++)this.tone(f*(1+Math.random()*.2),t+i*.11,.08,.018,'sine',f*(.75+Math.random()*.6))}}}
}
