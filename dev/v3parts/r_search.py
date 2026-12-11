# 25 Oct: three more of Malek's notebook subtasks.

# 1. The notebook's name (and its logo) at the top of the side list takes you to «النهارده».
rep('''<span class="logo" aria-hidden="true"></span><b id="app-name">دفتر مالك</b>''',
    '''<button type="button" class="app-home" data-nav="today" title="النهارده"><span class="logo" aria-hidden="true"></span><b id="app-name">دفتر مالك</b></button>''')
css(r"""body .app-home{all:unset;display:flex;align-items:center;gap:inherit;min-width:0;cursor:pointer;border-radius:8px}
body .app-home:focus-visible{box-shadow:0 0 0 2px var(--accent)}
body.side-rail .side-top .app-home{flex-direction:column}""")

# 2. «كلود كاتبلك نوت» → «نوتس»
rep('''data-goto="notes">كلود كاتبلك ${pr===1?"نوت":pr+" نوتس"}</button>''', '''data-goto="notes">نوتس (${pr})</button>''')

# 3. Search the whole notebook: tasks (open and done), notes, journal days, clients, meetings.
#    From the magnifier next to the page title (computer) or in the header (phone), or Ctrl/⌘+K and «/».
#    Arabic letters are matched loosely (أ إ آ ا، ة ه، ى ي، no tashkeel).
rep('''<div class="overlay" id="paper-ov" hidden>''', '''<div class="overlay" id="search-ov" hidden>
  <div class="editor s-box" role="dialog" aria-modal="true" aria-label="دوّر في الدفتر">
    <input id="s-q" type="search" maxlength="80" autocomplete="off" placeholder="دوّر في التسكات والنوتس واليوميات…" aria-label="دوّر في الدفتر" aria-controls="s-res">
    <div id="s-res" aria-live="polite"></div>
  </div>
</div>

<div class="overlay" id="paper-ov" hidden>''')
rep('''<button type="button" class="gear" id="open-settings"''', '''<button type="button" class="gear s-open" data-search="1" aria-label="دوّر" title="دوّر"><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m16 16 4.5 4.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></button><button type="button" class="gear" id="open-settings"''')
# on the computer it sits next to the page title (Malek: «جنب كلمة النهارده»); on the phone it is the magnifier in the header
rep('''<h1 id="view-title">النهارده</h1>''', '''<div class="h-row"><h1 id="view-title">النهارده</h1><button type="button" class="s-title" data-search="1" aria-label="دوّر (Ctrl+K)" title="دوّر (Ctrl+K)"><svg width="19" height="19" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m16 16 4.5 4.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></button></div>''')
before_section(r"""NI.search='<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>';
const sNorm=s=>String(s||"").toLowerCase().replace(/[ً-ْـ]/g,"").replace(/[أإآ]/g,"ا").replace(/ة/g,"ه").replace(/ى/g,"ي");
let sLast=null;
function openSearch(){sLast=document.activeElement;closeSide();$("#search-ov").hidden=false;const q=$("#s-q");q.value="";paintSearch();q.focus()}
function closeSearch(){$("#search-ov").hidden=true;if(sLast&&sLast.focus)sLast.focus()}
function sSnip(text,q){const t=String(text||"").replace(/\s+/g," ");const i=sNorm(t).indexOf(q);if(i<0)return esc(clip(t,90));
  const a=Math.max(0,i-30),b=Math.min(t.length,i+q.length+50);
  return (a?"…":"")+esc(t.slice(a,i))+"<mark>"+esc(t.slice(i,i+q.length))+"</mark>"+esc(t.slice(i+q.length,b))+(b<t.length?"…":"")}
function searchHits(raw){const q=sNorm(raw.trim());if(q.length<2)return null;const has=s=>sNorm(s).includes(q);const g=[];
  const ts=tasks.filter(t=>has(t.title)||has(t.notes)||has(t.client)).sort((a,b)=>(a.status==="done")-(b.status==="done")||(b.createdAt||0)-(a.createdAt||0));
  if(ts.length)g.push(["التسكات",ts.length,ts.slice(0,8).map(t=>{const p=parentOf(t);const sub=[t.status==="done"?"خلص"+(t.doneDate?" "+fmtDay(t.doneDate):""):"",p?"↳ "+p.title:"",t.client||AREA[t.area]||""].filter(Boolean).join(" · ");
    return {k:"task:"+t.id,title:has(t.title)?sSnip(t.title,q):esc(t.title),sub:has(t.notes)&&!has(t.title)?sSnip(t.notes,q):esc(sub),done:t.status==="done"}})]);
  const ns=notes.filter(n=>has(n.text));
  if(ns.length)g.push(["النوتس",ns.length,ns.slice(0,6).map(n=>({k:"note:"+n.id,title:sSnip(n.text,q),sub:n.resolved?"خلصت":"",done:!!n.resolved}))]);
  const js=Object.values(journal).filter(j=>j&&j.d&&has(j.text)).sort((a,b)=>a.d<b.d?1:-1);
  if(js.length)g.push(["اليوميات",js.length,js.slice(0,6).map(j=>({k:"journal:"+j.d,title:esc(dayName(j.d))+" "+esc(fmtShort(j.d)),sub:sSnip(jStrip(j.text),q)}))]);
  const cs=[...new Set(tasks.map(t=>t.client).filter(Boolean))].filter(has);
  if(cs.length)g.push(["العملاء",cs.length,cs.slice(0,6).map(c=>({k:"client:"+c,title:sSnip(c,q),sub:""}))]);
  const ms=meetings.filter(m=>has(m.title)).sort((a,b)=>a.date<b.date?1:-1);
  if(ms.length)g.push(["الميتنجات",ms.length,ms.slice(0,6).map(m=>({k:"meet",title:sSnip(m.title,q),sub:esc(dayName(m.date)+" "+fmtTime(m.time))}))]);
  return g}
function paintSearch(){const box=$("#s-res");const g=searchHits($("#s-q").value);
  if(!g){box.innerHTML=`<p class="s-hint">اكتب حرفين أو أكتر. <kbd>Ctrl</kbd>+<kbd>K</kbd> بيفتح البحث من أي حتة.</p>`;return}
  if(!g.length){box.innerHTML=`<p class="s-hint">مفيش حاجة فيها «${esc($("#s-q").value.trim())}».</p>`;return}
  box.innerHTML=g.map(([name,n,items])=>`<div class="s-grp"><div class="s-h">${name}<small>${n>items.length?`أول ${items.length} من ${n}`:n}</small></div>
    ${items.map(it=>`<button type="button" class="s-it ${it.done?"done":""}" data-sr="${esc(it.k)}"><span class="s-t">${it.title}</span>${it.sub?`<span class="s-s">${it.sub}</span>`:""}</button>`).join("")}</div>`).join("")}
function goSearch(k){closeSearch();const i=k.indexOf(":"),ty=i<0?k:k.slice(0,i),v=k.slice(i+1);
  if(ty==="task"){const t=tasks.find(x=>x.id===v);if(t)openEditor(t);return}
  if(ty==="note"){goView("notes");return}
  if(ty==="journal"){goView("journal");jDay=v;jState="";render();return}
  if(ty==="client"){goView("clients");return}
  if(ty==="meet"){goView("today");return}}
document.addEventListener("click",e=>{
  if(e.target.closest("[data-search]")){e.preventDefault();openSearch();return}
  const r=e.target.closest("[data-sr]");if(r){goSearch(r.dataset.sr);return}
  if(e.target.id==="search-ov")closeSearch()});
document.addEventListener("input",e=>{if(e.target.id==="s-q")paintSearch()});
document.addEventListener("keydown",e=>{const open=!$("#search-ov").hidden;
  if((e.ctrlKey||e.metaKey)&&!e.altKey&&(e.key==="k"||e.key==="K"||e.code==="KeyK")){e.preventDefault();open?closeSearch():openSearch();return}
  if(!open){if(e.key==="/"&&!e.ctrlKey&&!e.metaKey&&!/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)&&!document.activeElement.isContentEditable&&$("#overlay").hidden){e.preventDefault();openSearch()}return}
  if(e.key==="Escape"){e.preventDefault();e.stopPropagation();closeSearch();return}
  const items=[...document.querySelectorAll("#s-res [data-sr]")];if(!items.length)return;const at=items.indexOf(document.activeElement);
  if(e.key==="Enter"&&e.target.id==="s-q"){e.preventDefault();goSearch(items[0].dataset.sr);return}
  if(e.key==="ArrowDown"){e.preventDefault();items[Math.min(items.length-1,at+1)].focus();return}
  if(e.key==="ArrowUp"){e.preventDefault();if(at<=0)$("#s-q").focus();else items[at-1].focus()}},true);""")
css(r"""body .s-box{max-width:620px;gap:10px;max-height:min(80vh,640px)}
body #s-q{font-size:17px}
body .s-hint{margin:6px 2px;color:var(--muted);font-size:14px}
body .s-hint kbd{font:inherit;font-size:12px;border:1px solid var(--line);border-radius:5px;padding:0 5px}
body .s-grp{display:flex;flex-direction:column;gap:2px}
body .s-h{display:flex;align-items:baseline;gap:8px;font-size:13px;font-weight:600;color:var(--muted);padding:8px 4px 4px}
body .s-h small{font-weight:400}
body .s-it{all:unset;box-sizing:border-box;display:flex;flex-direction:column;gap:2px;padding:9px 10px;border-radius:10px;cursor:pointer}
body .s-it:hover,body .s-it:focus-visible{background:color-mix(in srgb,var(--accent) 9%,transparent)}
body .s-it:focus-visible{box-shadow:inset 0 0 0 2px var(--accent)}
body .s-it.done .s-t{color:var(--muted)}
body .s-t{font-size:15px;line-height:1.45}
body .s-s{font-size:12.5px;color:var(--muted);line-height:1.4}
body .s-it mark{background:color-mix(in srgb,var(--accent) 22%,transparent);color:inherit;border-radius:3px;padding:0 1px}
@media (min-width:960px){body header .s-open{display:none!important}}
body .h-row{display:flex;align-items:center;gap:10px;min-width:0}
body .s-title{all:unset;cursor:pointer;flex:none;width:34px;height:34px;display:grid;place-items:center;border-radius:9px;color:var(--muted);border:1px solid var(--line)}
body .s-title:hover{color:var(--ink);background:color-mix(in srgb,var(--ink) 6%,transparent)}
body .s-title:focus-visible{box-shadow:0 0 0 2px var(--accent)}
@media (max-width:959px){body .s-title{display:none}}
@media (max-width:640px){body header .h-row{display:contents}}
@media (max-width:640px){body header{grid-template-columns:1fr auto auto auto auto!important}body header .s-open{grid-row:1}}
@media (min-width:600px){body #search-ov{align-items:flex-start;padding-top:12vh}}""")
