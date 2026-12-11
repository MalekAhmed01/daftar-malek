# 9 Dec 2026: Light / Dark / System option in Settings > الدفتر (the CSS hooks :root[data-theme] already existed; nothing set them).
# Saved per device in localStorage "daftar-theme" = auto|light|dark (a screen's look is a device matter, and it applies before the first paint).
before_section(r"""const THEME_KEY="daftar-theme";
function themeGet(){try{const v=localStorage.getItem(THEME_KEY);return v==="light"||v==="dark"?v:"auto"}catch(_){return"auto"}}
function themeApply(){const m=themeGet(),r=document.documentElement;
  if(m==="auto")r.removeAttribute("data-theme");else r.setAttribute("data-theme",m);
  document.querySelectorAll('meta[name="theme-color"]').forEach(x=>{if(!x.dataset.orig)x.dataset.orig=x.content;
    x.content=m==="auto"?x.dataset.orig:(m==="dark"?"#15181E":"#F2F4F1");
    if(m==="auto")x.setAttribute("media",x.getAttribute("media")||"");else x.removeAttribute("media")});
}
themeApply();
document.addEventListener("click",e=>{const b=e.target.closest&&e.target.closest("[data-theme-set]");if(!b)return;
  try{localStorage.setItem(THEME_KEY,b.dataset.themeSet)}catch(_){}
  themeApply();render()});""")
rep('''  <div class="srow"><span>مش فاكر القوايم بتعمل إيه؟</span>''','''  <div class="srow" role="group" aria-label="المظهر"><span>المظهر</span>${[["auto","تلقائي"],["light","فاتح"],["dark","غامق"]].map(([k,t])=>`<button type="button" class="chip" data-theme-set="${k}" aria-pressed="${themeGet()===k}">${t}</button>`).join("")}</div>
  <div class="srow"><span>مش فاكر القوايم بتعمل إيه؟</span>''')
css('''html body .chip[data-theme-set][aria-pressed="true"]{background:var(--ink);color:var(--paper);border-color:var(--ink)}''')
