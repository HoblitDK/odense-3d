// Full screen. A browser only allows it on a press, so it happens on the button that starts the map. Left once with the button, it stays off until the button is pressed again
const d=document,r=d.documentElement,KEY='odense-fuld',on=()=>!!(d.fullscreenElement||d.webkitFullscreenElement),can=!!(d.fullscreenEnabled||d.webkitFullscreenEnabled)&&!!(r.requestFullscreen||r.webkitRequestFullscreen);
const own=matchMedia('(display-mode:standalone),(display-mode:fullscreen)').matches||navigator.standalone===true,ios=/iPhone|iPod/.test(navigator.userAgent);
const get=()=>{try{return localStorage.getItem(KEY)}catch{return null}},set=v=>{try{v?localStorage.setItem(KEY,v):localStorage.removeItem(KEY)}catch{}};
const enter=()=>{try{const p=r.requestFullscreen?r.requestFullscreen({navigationUI:'hide'}):r.webkitRequestFullscreen();p?.catch?.(()=>{})}catch{}},leave=()=>{try{const p=(d.exitFullscreen||d.webkitExitFullscreen).call(d);p?.catch?.(()=>{})}catch{}};
export function full(){if(!can)return;if(on()){set('nej');leave()}else{set('');enter()}}
export function setup(){const b=d.querySelector('#fbtn'),show=()=>{b.textContent=on()?'Forlad fuld skærm':'Fuld skærm';b.classList.toggle('on',on())};
  if(can&&!own){b.hidden=false;b.addEventListener('click',()=>{full();b.blur()});for(const e of['fullscreenchange','webkitfullscreenchange'])d.addEventListener(e,show);
    if(!new URLSearchParams(location.search).has('shot'))addEventListener('click',e=>{if(e.target.closest?.('#start [data-go],#start [data-tur]')&&!on()&&get()!='nej')enter()},true)}
  else if(ios&&!own){const p=d.querySelector('#hjem');if(p)p.hidden=false}}
