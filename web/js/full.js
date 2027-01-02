// Full screen. A browser only allows it on a press, so it happens on the button that starts the map. Left once with the button, it stays off until the button is pressed again
const d=document,r=d.documentElement,KEY='odense-fuld',on=()=>!!(d.fullscreenElement||d.webkitFullscreenElement),can=!!(d.fullscreenEnabled||d.webkitFullscreenEnabled)&&!!(r.requestFullscreen||r.webkitRequestFullscreen);
const own=matchMedia('(display-mode:standalone),(display-mode:fullscreen)').matches||navigator.standalone===true;
const get=()=>{try{return localStorage.getItem(KEY)}catch{return null}},set=v=>{try{v?localStorage.setItem(KEY,v):localStorage.removeItem(KEY)}catch{}};
const enter=()=>{try{const p=r.requestFullscreen?r.requestFullscreen({navigationUI:'hide'}):r.webkitRequestFullscreen();p?.catch?.(()=>{})}catch{}},leave=()=>{try{const p=(d.exitFullscreen||d.webkitExitFullscreen).call(d);p?.catch?.(()=>{})}catch{}};
export function full(){if(!can)return;if(on()){set('nej');leave()}else{set('');enter()}}
export function setup(){const b=d.querySelector('#bfull');if(!can||own){b.hidden=true;return}const show=()=>{const t=on()?'Forlad fuld skærm (U)':'Fuld skærm (U)';b.title=t;b.setAttribute('aria-label',t)};for(const e of['fullscreenchange','webkitfullscreenchange'])d.addEventListener(e,show);
  if(!new URLSearchParams(location.search).has('shot'))addEventListener('click',e=>{if(e.target.closest?.('#begin,#strip button')&&!on()&&get()!='nej')enter()},true)}
