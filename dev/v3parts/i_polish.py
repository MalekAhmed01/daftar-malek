# ROUND 4 — phases 5+6: a clear type scale (nothing under 13px, body 15–16), placeholders in the right direction,
# a shorter trial badge, and settings with an index you can jump around in.
import re as _re

if '<div class="test-flag">نسخة تجربة فيها' in src: rep('''<div class="test-flag">نسخة تجربة فيها نسخة من تسكاتك الحقيقية. أي تعديل هنا مش بيوصل للدفتر الأصلي.</div>''',
    '''<div class="test-flag" title="فيها نسخة من تسكاتك الحقيقية. أي تعديل هنا مش بيوصل للدفتر الأصلي.">نسخة التجربة: التعديلات هنا مش بتوصل للأصلي</div>''')

# settings index
rep('''    v.innerHTML=settingsView();''', '''    v.innerHTML=settingsIndex(settingsView());''')
before_section(r"""function settingsIndex(html){const names=[];let i=0;
  html=html.replace(/<section class="section"( id="[^"]*")?( hidden)?>(\s*(?:<details[^>]*>\s*<summary>([^<]+)<\/summary>|<h2>([^<]+)))/g,(m,id,hid,rest,sum,h2)=>{const n=(h2||sum||"").trim();if(hid)return m;const k="set-"+(i++);names.push([k,n]);
    return `<section class="section" id="${id?id.slice(5,-1):k}" data-setsec="${k}">${rest}`});
  html=html.replace(/data-setsec="(set-\d+)"/g,(m,k)=>m);
  const nav=`<nav class="set-nav" aria-label="أجزاء الإعدادات">${names.map(([k,n])=>`<button type="button" class="chip" data-setgo="${k}">${esc(n)}</button>`).join("")}</nav>`;
  return nav+html}
document.addEventListener("click",e=>{const b=e.target.closest("[data-setgo]");if(!b)return;const s=document.querySelector(`[data-setsec="${b.dataset.setgo}"]`);if(s){s.scrollIntoView({behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth",block:"start"});const f=s.querySelector("input,button,select,summary");if(f)f.focus({preventScroll:true})}});
""")

css(r"""/* type scale: 13 minimum, 15 body, 16 task titles, 17 section heads, 26 page title */
body{font-size:15px}
.task .title,.sub .title{font-size:16px;line-height:1.5}
.section>h2,.section h2{font-size:17px}
.section h2 small,.section h2>small{font-size:13px}
.empty{font-size:15px}
.note,.sets .note{font-size:13.5px}
.chip{font-size:14px;padding:5px 12px}
.mini{font-size:13.5px}
.tag,.meta{font-size:13px}
.sync{font-size:13px}
.test-flag{font-size:13px!important}
.date{font-size:14px}
textarea::placeholder,input::placeholder{opacity:1}
#j-text:placeholder-shown,#fv-text:placeholder-shown,#qa-title:placeholder-shown{direction:rtl}
/* settings index */
.set-nav{position:sticky;top:0;z-index:5;display:flex;gap:6px;overflow-x:auto;padding:8px 2px 10px;margin:-4px 0 4px;background:linear-gradient(var(--paper) 80%,transparent);scrollbar-width:none}
.set-nav::-webkit-scrollbar{display:none}
[data-setsec]{scroll-margin-top:64px}
@media (max-width:640px){
  body .rt-strip{flex-wrap:nowrap!important;overflow-x:auto;scrollbar-width:none;flex:1 1 auto;min-width:0;padding-bottom:2px}body .rt-strip::-webkit-scrollbar{display:none}
  body .rt-strip .rt{flex:none}
  body .today-strip{flex-direction:column;align-items:stretch!important;flex-wrap:nowrap!important;gap:8px}body .rt-l{white-space:nowrap;flex:none}body .today-strip .hint-chip{align-self:flex-start}body .ts-act{margin-inline-start:0;justify-content:space-between}body .today-strip .hint-chip{flex:none;white-space:nowrap}
  body .h-note{display:none}
  body #tabs.tabs button,body #tabs.tabs button span{font-size:13px!important}
}
body #counts span{background:none!important;border:0!important;padding:0!important;border-radius:0!important;display:inline}
body #counts .dp-bar{display:inline-block;width:120px;height:6px;border-radius:99px!important;background:var(--line)!important;overflow:hidden;vertical-align:middle}
body #counts .dprog{display:flex;align-items:center;gap:10px}
.overlay{z-index:65!important}.ai-ov{z-index:66!important}.toast,#toast{z-index:90}""")
