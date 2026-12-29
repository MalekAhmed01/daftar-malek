/* The look is kept on the device, not in the account. Its keys, and putting it on the page, are in the small script at the top of index.html */
const devDark=matchMedia("(prefers-color-scheme: dark)");
function themeApply(){lookPut();
  /* the browser's own bar takes the paper colour of what is on screen */
  const c=getComputedStyle(document.documentElement).getPropertyValue("--paper").trim();
  document.querySelectorAll('meta[name="theme-color"]').forEach(x=>{x.removeAttribute("media");x.content=c});
  themePaint();
}
const themeShows=m=>m==="auto"?devDark.matches:m==="dark";   // is it dark on screen with this setting
/* The switch in the header, and «المظهر» in Settings when it is open: both show the one setting. The icon is where a press
   goes, like the name. No redraw of the page: what is being typed in it stays */
const TH_IC={dark:'<path d="M20 14.2A8.2 8.2 0 0 1 9.8 4a8.2 8.2 0 1 0 10.2 10.2z"/>',
  light:'<circle cx="12" cy="12" r="4"/><path d="M12 2.8v2M12 19.2v2M2.8 12h2M19.2 12h2M5.5 5.5l1.4 1.4M17.1 17.1l1.4 1.4M18.5 5.5l-1.4 1.4M6.9 17.1l-1.4 1.4"/>'};
function themePaint(){const to=themeShows(themeGet())?"light":"dark",t="تغيير المظهر إلى "+(to==="dark"?"الغامق":"الفاتح");
  document.querySelectorAll("[data-theme-flip]").forEach(b=>{b.title=t;b.setAttribute("aria-label",t);
    b.innerHTML=`<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${TH_IC[to]}</svg>`});
  document.querySelectorAll("[data-theme-set]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.themeSet===themeGet()))}
themeApply();
devDark.addEventListener("change",themeApply);
/* changed in another tab */
addEventListener("storage",e=>{if(e.key===null||e.key.endsWith(THEME_KEY))themeApply()});
/* A press goes to the opposite of what is on screen, and a second one brings back the setting from before the first. Since the page opened there was
   none before: then it is «تلقائي», if the device shows that look. So trying the switch does not stop the page from following the device. */
const onFlip=e=>e.target.closest&&e.target.closest("[data-theme-flip]");
let themeWas="auto";
document.addEventListener("click",e=>{if(!onFlip(e))return;const now=themeGet(),to=!themeShows(now);
  try{localStorage.setItem(THEME_KEY,themeShows(themeWas)===to?themeWas:to?"dark":"light");themeWas=now}
  catch(_){toast("ماتحفظش، جرّب تاني")}
  themeApply()});
/* The press is not «outside» what is open (a new note closes on that, 13_keep.js), and the cursor stays in the box being written in, or the next
   redraw would empty that box */
addEventListener("pointerdown",e=>{if(onFlip(e))e.stopPropagation()},true);
addEventListener("mousedown",e=>{if(onFlip(e))e.preventDefault()});
document.addEventListener("click",e=>{const b=e.target.closest&&e.target.closest("[data-theme-set],[data-look-set],[data-dark-set]");if(!b)return;
  try{if(b.dataset.darkSet)localStorage.setItem(DARK_KEY,b.dataset.darkSet);else if(b.dataset.lookSet)localStorage.setItem(LOOK_KEY,b.dataset.lookSet);else localStorage.setItem(THEME_KEY,b.dataset.themeSet)}catch(_){toast("ماتحفظش، جرّب تاني")}
  themeApply();render()});
const MN_OPT=[["clients", "العملاء"], ["proj", "المشاريع"], ["focus", "التركيز"], ["notes", "الملاحظات"], ["analytics", "التحليلات"], ["watch", "المشاهدة"], ["journal", "اليوميات"], ["files", "الملفات"]];
{const _mnGo2=goView;goView=function(k){if(k==="week"){anTab="week";k="analytics"}if(mnHidden(k)&&MN_OPT.some(o=>o[0]===k))k="today";return _mnGo2.call(this,k)}}
document.addEventListener("change",async e=>{
  const k=e.target&&e.target.dataset&&e.target.dataset.mn;if(!k)return;
  for(const x of k==="analytics"?["analytics","week"]:[k])if(e.target.checked)menuHide.delete(x);else menuHide.add(x);
  if(mnHidden(view))goView("today");else render();
  try{await db.collection("config").doc("menu").set({hidden:[...menuHide]})}catch(_){toast("ماتحفظش، جرّب تاني")}
});
(function(){
  const add=()=>{if(document.getElementById("skip-main"))return;const a=document.createElement("a");a.id="skip-main";a.className="skip-link";a.href="#view";a.textContent="تخطّي للمحتوى";
    a.addEventListener("click",e=>{const m=document.getElementById("view");if(m){e.preventDefault();m.setAttribute("tabindex","-1");m.focus()}});document.body.insertBefore(a,document.body.firstChild)};
  document.body?add():document.addEventListener("DOMContentLoaded",add);
  const _da=dockApply;dockApply=function(){const r=_da.apply(this,arguments);const g=document.getElementById("dk-grip");
    if(g){g.setAttribute("aria-valuemin","280");g.setAttribute("aria-valuemax","900");g.setAttribute("aria-valuenow",String(Math.round(parseFloat(getComputedStyle(document.body).getPropertyValue("--dockw"))||400)))}return r};
})();
(function(){
  let opener=null;const modal=()=>{const o=document.getElementById("overlay");return o&&!o.hidden&&!document.body.classList.contains("dock-on")};
  const _oe=openEditor;openEditor=function(){opener=document.activeElement;const r=_oe.apply(this,arguments);
    const e=document.getElementById("editor");if(e){e.setAttribute("role","dialog");e.setAttribute("aria-labelledby","ed-title");e.setAttribute("aria-modal",document.body.classList.contains("dock-on")?"false":"true")}return r};
  const _ce=closeEditor;closeEditor=function(){const r=_ce.apply(this,arguments);const o=opener;opener=null;
    if(o&&o.isConnected&&!document.body.classList.contains("dock-on"))setTimeout(()=>{try{o.focus()}catch(_){}},0);return r};
  document.addEventListener("keydown",e=>{if(e.key!=="Tab"||!modal())return;const ed=document.getElementById("editor");if(!ed)return;
    const f=[...ed.querySelectorAll('button,[href],input,select,textarea,[tabindex]:not([tabindex="-1"]),[contenteditable="true"]')].filter(x=>!x.disabled&&x.offsetParent!==null);
    if(!f.length)return;const a=document.activeElement,first=f[0],last=f[f.length-1];
    if(!ed.contains(a)){e.preventDefault();first.focus()}
    else if(e.shiftKey&&(a===first||a===ed)){e.preventDefault();last.focus()}
    else if(!e.shiftKey&&a===last){e.preventDefault();first.focus()}},true);
})();
