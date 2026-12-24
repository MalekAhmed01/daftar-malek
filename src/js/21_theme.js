/* the look («ميرمية» or «رمل»), light/dark and which dark («أسود» or «جرافيت») are kept on the device, not in the account */
function themeApply(){const m=themeGet(),r=document.documentElement;
  if(m==="auto")r.removeAttribute("data-theme");else r.setAttribute("data-theme",m);
  if(lookGet()==="sand")r.setAttribute("data-look","sand");else r.removeAttribute("data-look");
  if(darkGet()==="graphite")r.setAttribute("data-dark","graphite");else r.removeAttribute("data-dark");
  /* the browser's own bar takes the paper colour of what is on screen */
  const c=getComputedStyle(r).getPropertyValue("--paper").trim();
  document.querySelectorAll('meta[name="theme-color"]').forEach(x=>{x.removeAttribute("media");x.content=c});
}
themeApply();
matchMedia("(prefers-color-scheme: dark)").addEventListener("change",themeApply);
document.addEventListener("click",e=>{const b=e.target.closest&&e.target.closest("[data-theme-set],[data-look-set],[data-dark-set]");if(!b)return;
  try{if(b.dataset.darkSet)localStorage.setItem(DARK_KEY,b.dataset.darkSet);else if(b.dataset.lookSet)localStorage.setItem(LOOK_KEY,b.dataset.lookSet);else localStorage.setItem(THEME_KEY,b.dataset.themeSet)}catch(_){toast("ماتحفظش، جرّب تاني")}
  themeApply();render()});
const MN_OPT=[["clients", "العملاء"], ["proj", "المشاريع"], ["focus", "تركيز"], ["notes", "النوتس"], ["week", "الأسبوع"], ["journal", "يوميات"], ["files", "ملفات"]];
function mnTabs(){document.querySelectorAll('[role="tab"][data-view]').forEach(b=>{const v=b.dataset.view;b.hidden=!!(MN_OPT.some(o=>o[0]===v)&&mnHidden(v))})}
{const _mnR=render;render=function(){try{mnTabs()}catch(_){}return _mnR.apply(this,arguments)}}
{const _mnGo2=goView;goView=function(k){if(mnHidden(k)&&MN_OPT.some(o=>o[0]===k))k="today";return _mnGo2.call(this,k)}}
document.addEventListener("change",async e=>{
  const k=e.target&&e.target.dataset&&e.target.dataset.mn;if(!k)return;
  if(e.target.checked)menuHide.delete(k);else menuHide.add(k);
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
    else if(e.shiftKey&&a===first){e.preventDefault();last.focus()}
    else if(!e.shiftKey&&a===last){e.preventDefault();first.focus()}},true);
})();
