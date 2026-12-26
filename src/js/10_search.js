const sNorm=s=>String(s||"").toLowerCase().replace(/[ً-ْـ]/g,"").replace(/[أإآ]/g,"ا").replace(/ة/g,"ه").replace(/ى/g,"ي");
let sLast=null;
function openSearch(){if(ghScreen)return;try{ctEnsureScripts()}catch(_){}sLast=document.activeElement;closeSide();$("#search-ov").hidden=false;const q=$("#s-q");q.value="";paintSearch();q.focus()}
function closeSearch(){$("#search-ov").hidden=true;if(sLast&&sLast.focus)sLast.focus()}
function sSnip(text,q){const t=String(text||"").replace(/\s+/g," ");const i=sNorm(t).indexOf(q);if(i<0)return esc(clip(t,90));
  const a=Math.max(0,i-30),b=Math.min(t.length,i+q.length+50);
  return (a?"…":"")+esc(t.slice(a,i))+"<mark>"+esc(t.slice(i,i+q.length))+"</mark>"+esc(t.slice(i+q.length,b))+(b<t.length?"…":"")}
function searchHits(raw){const q=sNorm(raw.trim());if(q.length<2)return null;const has=s=>sNorm(s).includes(q);const g=[];
  const ts=tasks.filter(t=>has(t.title)||has(t.notes)||has(t.client)).sort((a,b)=>(a.status==="done")-(b.status==="done")||(b.createdAt||0)-(a.createdAt||0));
  if(ts.length)g.push(["التسكات",ts.length,ts.slice(0,8).map(t=>{const p=parentOf(t);const sub=[t.status==="done"?"خلص"+(t.doneDate?" "+fmtDay(t.doneDate):""):"",p?"↳ "+p.title:"",t.client||AREA[t.area]||""].filter(Boolean).join(" · ");
    return {k:"task:"+t.id,title:has(t.title)?sSnip(t.title,q):esc(t.title),sub:has(t.notes)&&!has(t.title)?sSnip(t.notes,q):esc(sub),done:t.status==="done"}})]);
  const cfg=ctCfg(),scr=v=>vscripts[v.id]?ctBlocksOf(vscripts[v.id],cfg).map(b=>b.x).filter(Boolean).join(" "):"";
  const vs=videos.map(v=>{const t=has(v.title);return {v,t,x:t?"":scr(v)}}).filter(o=>o.t||has(o.x)).sort((a,b)=>!!a.v.arch-!!b.v.arch||b.t-a.t);   // the archive last, titles first
  if(vs.length)g.push(["المحتوى",vs.length,vs.slice(0,8).map(({v,t,x})=>({k:"video:"+v.id,title:t?sSnip(v.title,q):esc(v.title||"بدون عنوان"),sub:(v.arch?"في الأرشيف · ":"")+(t?esc(ctStObj(v.status,cfg).name):sSnip(x,q)),done:!!v.arch}))]);
  const ns=notes.filter(n=>has(kPlain(n))||has(n.client||"")||nLabelsOf(n).some(has));
  if(ns.length)g.push(["النوتس",ns.length,ns.slice(0,6).map(n=>({k:"note:"+n.id,title:sSnip(kPreview(kPlain(n)),q),sub:n.resolved?"في الأرشيف":"",done:!!n.resolved}))]);
  const js=Object.values(journal).filter(j=>j&&j.d&&has(j.text)).sort((a,b)=>a.d<b.d?1:-1);
  if(js.length)g.push(["اليوميات",js.length,js.slice(0,6).map(j=>({k:"journal:"+j.d,title:esc(dayName(j.d))+" "+esc(fmtShort(j.d)),sub:sSnip(kPreview(jStrip(j.text)),q)}))]);
  const cs=[...new Set(tasks.map(t=>t.client).filter(Boolean))].filter(has);
  if(cs.length)g.push(["العملاء",cs.length,cs.slice(0,6).map(c=>({k:"client:"+c,title:sSnip(c,q),sub:""}))]);
  const ms=meetings.filter(m=>has(m.title)).sort((a,b)=>a.date<b.date?1:-1);
  if(ms.length)g.push(["الميتنجات",ms.length,ms.slice(0,6).map(m=>({k:"meet",title:sSnip(m.title,q),sub:esc(dayName(m.date)+" "+fmtTime(m.time))}))]);
  return g}
function paintSearch(){const box=$("#s-res");const g=searchHits($("#s-q").value);
  if(!g){box.innerHTML=`<p class="s-hint">اكتب حرفين أو أكتر.<span class="kbd-hint"> <kbd>Ctrl</kbd>+<kbd>K</kbd> بيفتح البحث من أي حتة.</span></p>`;return}
  /* scripts that did not load are not searched: say so, not «nothing» */
  const miss=videos.length&&!vscriptsLoaded?`<p class="s-hint" role="status">${vscriptsErr?"تعذّر تحميل نصوص الفيديوهات، والبحث لا يشملها.":"جارٍ تحميل نصوص الفيديوهات…"}</p>`:"";
  if(!g.length){box.innerHTML=miss||`<p class="s-hint">مفيش حاجة فيها «${esc($("#s-q").value.trim())}».</p>`;return}
  box.innerHTML=miss+g.map(([name,n,items])=>`<div class="s-grp"><div class="s-h">${name}<small>${n>items.length?`أول ${items.length} من ${n}`:n}</small></div>
    ${items.map(it=>`<button type="button" class="s-it ${it.done?"done":""}" data-sr="${esc(it.k)}"><span class="s-t">${it.title}</span>${it.sub?`<span class="s-s">${it.sub}</span>`:""}</button>`).join("")}</div>`).join("")}
function goSearch(k){closeSearch();const i=k.indexOf(":"),ty=i<0?k:k.slice(0,i),v=k.slice(i+1);
  if(ty==="task"){const t=tasks.find(x=>x.id===v);if(t)openEditor(t);return}
  if(ty==="video"){goView("content");ctOpen(v);return}
  if(ty==="note"){goView("notes");kOpen(v);return}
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
  if(!open){if((e.key==="/"||e.code==="Slash"&&!e.shiftKey)&&!e.ctrlKey&&!e.metaKey&&!/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)&&!document.activeElement.isContentEditable&&$("#overlay").hidden){e.preventDefault();openSearch()}return}
  if(e.key==="Escape"){e.preventDefault();e.stopPropagation();closeSearch();return}
  const items=[...document.querySelectorAll("#s-res [data-sr]")];if(!items.length)return;const at=items.indexOf(document.activeElement);
  if(e.key==="Enter"&&e.target.id==="s-q"){e.preventDefault();goSearch(items[0].dataset.sr);return}
  if(e.key==="ArrowDown"){e.preventDefault();items[Math.min(items.length-1,at+1)].focus();return}
  if(e.key==="ArrowUp"){e.preventDefault();if(at<=0)$("#s-q").focus();else items[at-1].focus()}},true);
