# 25 Oct: the computer layout after TickTick (Malek: «بص تيك تيك عامل ازاي مع الشاشه الكبيره… الناس فعلا كان عندها حق»,
# «اعمل ريفيرس انجينر برضوا لـ ticktick وخد المناسب منهم… بالـ ai»).
# Taken from TickTick, on the computer only (960px and up); the phone stays as it is:
# - The app fills the screen: the side list is fixed to the edge from top to bottom, the page fills the rest
#   (lists up to 1100px, next to the side list), instead of an 800px strip in the middle.
# - Flat lists: no boxes around sections, small headers with the fold arrow and count, a hairline between tasks.
# - One line per task: the title, and its details (client, day, time) at the end of the same line in quiet text.
# - The quick add is a quiet filled bar.
# - The assistant: a floating card in the corner (not a dark full-height panel): a greeting, the ready suggestions as a list, the box at the bottom.
#   Its button floats in the corner like TickTick's.
# 25 Oct, later: after the design round on the canvas Malek approved TickTick's detail panel in his own identity; the layout moved to zzzzzz_design.py.
# The big-screen zoom from zzz_resp goes back to 2400px+ only: filling the screen is the answer, not making everything bigger.

rep('''@media (min-width:1600px){html{zoom:1.1}}
@media (min-width:1920px){html{zoom:1.2}}
@media (min-width:2400px){html{zoom:1.35}}''', '''@media (min-width:2400px){html{zoom:1.15}}''')

# the assistant: greeting + suggestions as a list when the chat is empty
rep('''${aiMsgs.length?"":`<div class="note" style="padding:8px 2px">قوله أي حاجة: «صحيت 2 الضهر وقدامي 8 ساعات رتّبلي اليوم»، أو «قسّملي فيديو هايدي»، أو «خلّصت الكابشنز».</div>`}''',
    '''${aiMsgs.length?"":`<div class="ai-hello"><span class="ai-spark" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 3c.6 4.6 2.4 6.4 7 7-4.6.6-6.4 2.4-7 7-.6-4.6-2.4-6.4-7-7 4.6-.6 6.4-2.4 7-7z"/></svg></span><b>${new Date().getHours()<12?"صباح الخير":"مساء الخير"}</b><span>أقدر أساعدك في إيه؟</span></div>`}''')
rep('''  <div class="ai-chips">${chips.map(([l,q])=>`<button type="button" class="chip" data-aiq="${esc(q)}">${l}</button>`).join("")}</div>''',
    '''  <div class="ai-chips ${aiMsgs.length?"":"big"}">${chips.map(([l,q])=>`<button type="button" class="chip" data-aiq="${esc(q)}">${l}</button>`).join("")}</div>''')
rep('''<textarea id="ai-text" rows="2" placeholder="اكتب للمساعد…" aria-label="اكتب للمساعد">''', '''<textarea id="ai-text" rows="2" placeholder="فضّي دماغك أو اكتب خطتك…" aria-label="اكتب للمساعد">''')

css(r"""/* the assistant, TickTick style */
html body .ai-ov{background:transparent!important;pointer-events:none;display:flex;align-items:flex-end;justify-content:flex-end;padding:0 0 calc(76px + env(safe-area-inset-bottom,0px));box-sizing:border-box}
html body .ai-ov .ai-panel{pointer-events:auto;width:min(380px,calc(100% - 24px));height:min(600px,calc(100vh - 110px));margin:0 12px;border:1px solid var(--line);border-radius:14px;box-shadow:0 12px 40px rgba(0,0,0,.28);overflow:hidden}
html body .ai-hello{display:flex;flex-direction:column;gap:6px;padding:14px 4px 10px}
html body .ai-hello b{font-size:20px;line-height:1.3}
html body .ai-hello span:last-child{color:var(--muted);font-size:14.5px}
html body .ai-spark svg{width:30px;height:30px;fill:var(--accent)}
html body .ai-chips.big{display:flex;flex-direction:column;align-items:stretch;gap:2px;padding:0 6px 8px}
html body .ai-chips.big .chip{all:unset;box-sizing:border-box;cursor:pointer;padding:9px 10px;border-radius:9px;font-size:14px;color:var(--ink)}
html body .ai-chips.big .chip:hover,html body .ai-chips.big .chip:focus-visible{background:color-mix(in srgb,var(--ink) 7%,transparent)}
html body .ai-chips.big .chip::before{content:"›";color:var(--accent);margin-inline-end:8px;font-weight:700}
html body .ai-in textarea{border-radius:12px}
@media (min-width:960px){
  /* the layout itself (rail, lists, page, detail panel) lives in zzzzzz_design.py */
  html body #view .task,html body #view .task.is-done{background:transparent}
  /* flat lists */
  html body #view .section{background:transparent!important;border:0!important;border-radius:0!important;box-shadow:none!important;margin:0 0 6px!important}
  html body #view .section>h2{font-size:14px;padding:10px 4px 6px;border:0}
  html body #view .section>h2 small{font-weight:500}
  html body #view .task{padding-top:7px;padding-bottom:7px;border-top:0;border-bottom:1px solid color-mix(in srgb,var(--line) 70%,transparent)}
  html body #view .task:hover{background:color-mix(in srgb,var(--ink) 4%,transparent)}
  html body #view .task .body{display:flex;align-items:baseline;gap:6px 14px;flex-wrap:wrap}
  html body #view .task .title{flex:1 1 220px;min-width:0;font-size:15px}
  html body #view .task .meta{margin:0;margin-inline-start:auto;font-size:12.5px;opacity:.9}
  html body #view .pj-blk,html body #view .pj-head{border-top-color:color-mix(in srgb,var(--line) 70%,transparent)}
  /* the quick add: a quiet filled bar */
  html body #view .qa2,html body #view .quick2{background:color-mix(in srgb,var(--ink) 4%,var(--paper))!important;border-color:transparent!important;box-shadow:none!important}
  /* the assistant button floats in the corner */
  html body header #ai-fab{position:fixed;inset-inline-end:22px;bottom:22px;width:48px!important;height:48px!important;z-index:45;box-shadow:0 6px 18px rgba(0,0,0,.25);background:var(--sheet);font-size:20px}
  html body .ai-ov{padding-bottom:84px}
  html body .ai-ov .ai-panel{margin-inline-end:22px}
}""")

# 25 Oct: Malek: «كل حاجة بتعملها جوا النوت بيعمل انيميشن في كل حاجة في الصفحة… الشاشة بتعمل فلاش او بتريفريش».
# Any change redraws the page, and `#view>*{animation:viewin}` made everything fade in again on every redraw.
# Now the page fades in only when you go to another page (or open the notebook); ticks, edits, drags and saves change in place.
before_section(r"""{const _g=goView;let t=0;goView=function(k){document.body.classList.add("v-enter");clearTimeout(t);t=setTimeout(()=>document.body.classList.remove("v-enter"),450);_g(k)}}
document.body.classList.add("v-enter");setTimeout(()=>document.body.classList.remove("v-enter"),900);""")
css(r"""body:not(.v-enter) #view>*{animation:none!important}
/* the last small targets the audit found */
@media (pointer:coarse){html body header .h-sub .ts-act button{min-height:40px!important}html body #view .ar-btns .x{width:40px!important;height:40px!important}
  html body #view summary{display:flex;align-items:center}html body .k-ic{width:42px;height:42px}}
@media (min-width:960px){html body #view .fold{min-height:26px}}""")

# 25 Oct, after trying it on his wide screen: the 1100px cap left half the screen empty.
# The content now fills the width next to the side list, and on wide screens the projects page puts projects side by side.
# Then on a laptop window the details sat at the far end of a wide row, away from the title. So: one comfortable column (960px)
# in the middle of the space next to the side list, the task details right after the title, the section count next to its name.
css(r"""@media (min-width:1300px){
  html body #view .pj-sec .pj-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));column-gap:32px;align-items:start}
  html body #view .pj-sec .pj-list>.empty{grid-column:1/-1}
}""")

# Malek: «خلي الزر اللي بيقفل القايمة الجانبية يكون زي تيك تيك». In TickTick it is a ☰ right next to the page title.
# Now: ☰ next to the title (computer only) switches the side list between names and icons; the old button at the top of the list goes.
rep('''<div class="h-row"><h1 id="view-title">''', '''<div class="h-row"><button type="button" class="s-menu" data-sidewide="1" aria-label="القايمة الجانبية" title="القايمة الجانبية"><svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6.5h16M4 12h16M4 17.5h16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></button><h1 id="view-title">''')
before_section(r"""document.addEventListener("click",e=>{const b=e.target.closest("[data-sidewide]");if(!b)return;setWide(!sideWide);const n=document.querySelector("[data-sidewide]");if(n){n.setAttribute("aria-expanded",String(sideWide));n.focus()}});""")
css(r"""html body .s-menu{all:unset;cursor:pointer;display:none;width:34px;height:34px;place-items:center;border-radius:8px;color:var(--muted);flex:none}
html body .s-menu:hover{background:color-mix(in srgb,var(--ink) 7%,transparent);color:var(--ink)}
html body .s-menu:focus-visible{box-shadow:0 0 0 2px var(--accent)}
@media (min-width:960px){html body .s-menu{display:grid}html body #side .side-tg{display:none!important}}""")

# The phone, same idea as TickTick's app: flat lists (no box around each section, no side margins inside), a hairline between tasks,
# and a 16px task title, so the title gets the width and the screen feels less crammed (the friend's «كل حاجة محشورة»).
css(r"""@media (max-width:959px){
  html body #view .section{background:transparent!important;border:0!important;border-radius:0!important;box-shadow:none!important;margin:0 0 4px!important}
  html body #view .section>h2{padding:12px 2px 6px}
  html body #view .task{padding-inline:2px;border-top:0;border-bottom:1px solid color-mix(in srgb,var(--line) 75%,transparent);background:transparent}
  html body #view .task .body .title{font-size:16px;line-height:1.45}
  /* on the phone a row shows only «⋯» (its menu has the timer, «النهارده» and «بكره»); a running timer stays visible */
  html body #view .task>.tools>.mini:not(.row-more):not(.pomo-go.live){display:none!important}
  html body #view .pj-blk .pj-bh,html body #view .pj-blk>.pj-bar,html body #view .pj-les,html body #view .pj-blk .pj-add{padding-inline:2px;margin-inline:0}
}""")
