# 9 Dec 2026: accessibility pass (axe-core audit, WCAG 2.1 AA). Skip link, a labelled resizer value, and a few motion/size rules.
before_section(r"""(function(){
  const add=()=>{if(document.getElementById("skip-main"))return;const a=document.createElement("a");a.id="skip-main";a.className="skip-link";a.href="#view";a.textContent="تخطّي للمحتوى";
    a.addEventListener("click",e=>{const m=document.getElementById("view");if(m){e.preventDefault();m.setAttribute("tabindex","-1");m.focus()}});document.body.insertBefore(a,document.body.firstChild)};
  document.body?add():document.addEventListener("DOMContentLoaded",add);
  const _da=dockApply;dockApply=function(){const r=_da.apply(this,arguments);const g=document.getElementById("dk-grip");
    if(g){g.setAttribute("aria-valuemin","280");g.setAttribute("aria-valuemax","900");g.setAttribute("aria-valuenow",String(Math.round(parseFloat(getComputedStyle(document.body).getPropertyValue("--dockw"))||400)))}return r};
})();""")
css('''.skip-link{position:fixed;top:8px;inset-inline-start:8px;z-index:10000;padding:10px 16px;border-radius:10px;background:var(--ink);color:var(--paper);font:inherit;font-size:15px;text-decoration:none;transform:translateY(-200%)}
.skip-link:focus{transform:none;outline:3px solid var(--accent)}
#view:focus{outline:none}''')

# the task editor: named as a dialog, and when it covers the page (phone, or «نافذة» mode) keyboard focus stays inside it and goes back where it was on close
before_section(r"""(function(){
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
})();""")
# settings section chips: on a phone they wrapped off-screen with a fade; now they wrap onto rows so every part is visible without hidden scrolling
css('''@media(max-width:600px){html body .set-nav{position:static;flex-wrap:wrap;overflow:visible;-webkit-mask-image:none;mask-image:none;background:none}}''')
