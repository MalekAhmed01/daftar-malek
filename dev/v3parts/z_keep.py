# 25 Oct: the notes page as a copy of Google Keep (Malek: «عايز النوتس تكون طبق الاصل من جوجل كيب، انا بستخدم كيب في اوقات كتير»).
# - «اكتب نوت…»: one line that opens into a card with a title, the text (or a checklist), colour, labels and pin; it saves when you close it
#   («قفل», Esc, Ctrl/⌘+Enter, or a click outside), like Keep.
# - Cards in columns (2 on the phone). On hover: the pin, and a bar: colour, label, «اعملها تاسك», archive, more (⋮).
#   The ⋮ menu: delete, make a copy, checkboxes on/off, and the note's section (القسم). Nothing from before is dropped.
# - A tap on a card opens it in a window in the middle to edit (title, text or checklist, colour, labels, pin), «اتعدلت …» at the bottom.
# - Keep's 12 colours (light and dark), `color` on the note. Checklists: `items:[{id,t,done}]` on the note; ticked ones go under «متعلّمة».
# - The top bar: «النوتس», each label, «من غير تصنيف», and «الأرشيف» (the notes that were «خلصت»: `resolved`).
# The font stays Readex Pro (a fixed rule of the notebook). Drag to reorder and pin stay from s_keep.

rep('''notesMode==="files"?filesView():notesView2());''', '''notesMode==="files"?filesView():notesView3());''')
rep('''  const ns=notes.filter(n=>has(n.text)||nLabelsOf(n).some(has));''', '''  const ns=notes.filter(n=>has(kPlain(n))||nLabelsOf(n).some(has));''')
rep('''title:sSnip(n.text,q),sub:n.resolved?"خلصت":""''', '''title:sSnip(kPlain(n),q),sub:n.resolved?"في الأرشيف":""''')
rep('''  if(ty==="note"){goView("notes");return}''', '''  if(ty==="note"){goView("notes");kOpen(v);return}''')
rep('''  $("#f-title").value=n.text.replace(/\\s+/g," ").slice(0,160);''', '''  const nt=kPlain(n);$("#f-title").value=nt.replace(/\\s+/g," ").slice(0,160);''')
rep('''  $("#f-notes").value=n.text.length>160?n.text:"";$("#notes-wrap").open=n.text.length>160;''', '''  $("#f-notes").value=nt.length>160?nt:"";$("#notes-wrap").open=nt.length>160;''')
rep('''if(nr){await writeNote(nr.dataset.nresolve,{resolved:true,resolvedAt:Date.now()});toast("اتنقلت لـ«خلصت»");return}''',
    '''if(nr){const id=nr.dataset.nresolve;await writeNote(id,{resolved:true,resolvedAt:Date.now()});if(kmId===id)kClose(false);toast("اتأرشفت",()=>writeNote(id,{resolved:false,resolvedAt:null}));return}''')
rep('''<div class="overlay" id="search-ov" hidden>''', '''<div class="overlay" id="kmodal" hidden></div>

<div class="overlay" id="search-ov" hidden>''')

before_section(r"""const KC=[["","من غير لون"],["coral","أحمر"],["peach","برتقالي"],["sand","أصفر"],["mint","أخضر"],["sage","أخضر مزرق"],["fog","لبني"],["storm","أزرق"],["dusk","بنفسجي"],["blossom","وردي"],["clay","بني"],["chalk","رمادي"]];
const KI={
  pin:'<svg viewBox="0 0 24 24"><path d="M9 3.5h6l-1 5.5 3.5 3.5v1.5h-11V12.5L10 9z"/><path d="M12 14v6.5"/></svg>',
  pinOn:'<svg viewBox="0 0 24 24"><path fill="currentColor" d="M9 3.5h6l-1 5.5 3.5 3.5v1.5h-11V12.5L10 9z"/><path d="M12 14v6.5"/></svg>',
  color:'<svg viewBox="0 0 24 24"><path d="M12 3.5a8.5 8.5 0 1 0 0 17c1.2 0 1.8-.8 1.8-1.7 0-1-.8-1.4-.8-2.4 0-1.1.9-1.9 2-1.9h1.8a3.7 3.7 0 0 0 3.7-3.7C20.5 6.8 16.7 3.5 12 3.5z"/><circle cx="7.5" cy="11" r="1.2" fill="currentColor"/><circle cx="10" cy="7.5" r="1.2" fill="currentColor"/><circle cx="14.5" cy="7.5" r="1.2" fill="currentColor"/></svg>',
  label:'<svg viewBox="0 0 24 24"><path d="M3.5 6.5v5l8.8 8.8a1.6 1.6 0 0 0 2.3 0l5.2-5.2a1.6 1.6 0 0 0 0-2.3L11 4h-5A2.5 2.5 0 0 0 3.5 6.5z"/><circle cx="8" cy="8.5" r="1.3"/></svg>',
  task:'<svg viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="3"/><path d="m8.5 12.2 2.4 2.4 4.6-5"/></svg>',
  list:'<svg viewBox="0 0 24 24"><rect x="3.5" y="3.5" width="17" height="17" rx="2.5"/><path d="m7.5 12 3 3 6-6.5"/></svg>',
  arch:'<svg viewBox="0 0 24 24"><rect x="3.5" y="4" width="17" height="4.5" rx="1"/><path d="M5 8.5v10a1.5 1.5 0 0 0 1.5 1.5h11a1.5 1.5 0 0 0 1.5-1.5v-10M12 11.5v5M9.5 14l2.5 2.5 2.5-2.5"/></svg>',
  unarch:'<svg viewBox="0 0 24 24"><rect x="3.5" y="4" width="17" height="4.5" rx="1"/><path d="M5 8.5v10a1.5 1.5 0 0 0 1.5 1.5h11a1.5 1.5 0 0 0 1.5-1.5v-10M12 17v-5M9.5 14.5 12 12l2.5 2.5"/></svg>',
  more:'<svg viewBox="0 0 24 24"><circle cx="12" cy="5.5" r="1.6" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.6" fill="currentColor" stroke="none"/><circle cx="12" cy="18.5" r="1.6" fill="currentColor" stroke="none"/></svg>',
  bulb:'<svg viewBox="0 0 24 24"><path d="M9 18.5h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/></svg>',
  check:'<svg viewBox="0 0 24 24"><path d="m6 12.5 4 4 8-9"/></svg>'};
let kc={open:false,title:"",text:"",list:false,items:[],color:"",pinned:false,area:""},kmId="",kmD=null,kMenu=null;
const kPlain=n=>[n.title||"",n.text||"",...(n.items||[]).map(i=>i.t)].filter(Boolean).join("\n");
const kIc=(name,attrs,label,pressed)=>`<button type="button" class="k-ic" ${attrs} aria-label="${label}" title="${label}"${pressed===undefined?"":` aria-pressed="${pressed}"`}>${KI[name]}</button>`;
function kTools(n,scope){const id=n?n.id:"kc",arch=n&&n.resolved;
  return `<div class="k-tools">${kIc("color",`data-kmenu="color|${id}|${scope}"`,"لون النوت")}${kIc("label",`data-kmenu="label|${id}|${scope}"`,"تصنيف")}
    ${n?kIc("task",`data-ntask="${id}"`,"اعملها تاسك")+(arch?kIc("unarch",`data-nreopen="${id}"`,"رجّعها من الأرشيف"):kIc("arch",`data-nresolve="${id}"`,"أرشفها")):kIc("list",`data-kclist="1"`,kc.list?"شيل المربعات":"لستة بمربعات",kc.list)}
    ${kIc("more",`data-kmenu="more|${id}|${scope}"`,"أكتر")}</div>`}
function kPop(n,scope){if(!kMenu||kMenu.scope!==scope||kMenu.id!==(n?n.id:"kc"))return "";const id=kMenu.id,cur=n?(n.color||""):kc.color;
  if(kMenu.kind==="color")return `<div class="k-pop k-colors" role="group" aria-label="لون النوت">${KC.map(([c,nm])=>`<button type="button" class="k-sw" data-c="${c}" data-kcolor="${id}|${c}" aria-label="${nm}" title="${nm}" aria-pressed="${cur===c}">${cur===c?KI.check:""}</button>`).join("")}</div>`;
  if(kMenu.kind==="label")return `<div class="k-pop k-labs-pop"><div class="k-pop-h">صنّف النوت</div>${labPicker(n?n.id:"new",n?nLabelsOf(n):nNewLabels)}</div>`;
  const areaOpts=`<option value="">بدون قسم</option>`+AREAS.map(([k,nm])=>`<option value="${k}" ${(n?n.area:kc.area)===k?"selected":""}>${nm}</option>`).join("");
  return `<div class="k-pop k-menu" role="menu">${n?`<button type="button" class="k-mi danger" data-ndel="${id}">امسح</button><button type="button" class="k-mi" data-kcopy="${id}">اعمل نسخة</button>
      <button type="button" class="k-mi" data-ktoggle="${id}">${n.items?"شيل المربعات":"ورّي المربعات"}</button>`:""}
    <label class="k-mi k-area">القسم <select data-karea="${id}" aria-label="القسم">${areaOpts}</select></label></div>`}
function kListEd(scope,items){const open=items.map((it,i)=>[it,i]).filter(([it])=>!it.done),done=items.map((it,i)=>[it,i]).filter(([it])=>it.done);
  const row=([it,i])=>`<div class="kl-row ${it.done?"on":""}"><button type="button" class="k-cb" data-klcb="${scope}|${i}" aria-pressed="${!!it.done}" aria-label="${it.done?"شيل العلامة":"علّم"}">${it.done?KI.check:""}</button><input type="text" class="kl-in" data-kli="${scope}|${i}" value="${esc(it.t)}" maxlength="300" aria-label="عنصر"><button type="button" class="kl-x" data-klx="${scope}|${i}" aria-label="امسح العنصر">×</button></div>`;
  return `<div class="k-list">${open.map(row).join("")}<div class="kl-row kl-add"><span class="kl-plus">+</span><input type="text" class="kl-in" data-klnew="${scope}" maxlength="300" placeholder="عنصر جديد" aria-label="عنصر جديد"></div>
    ${done.length?`<div class="kl-done-h">${done.length} ${done.length===1?"عنصر متعلّم":"عناصر متعلّمة"}</div>${done.map(row).join("")}`:""}</div>`}
function kComposer(){if(!kc.open)return `<div class="kcomp" id="kc"><button type="button" class="kc-open" data-kcopen="text">اكتب نوت…</button>${kIc("list",`data-kcopen="list"`,"لستة جديدة")}</div>`;
  return `<div class="kcomp on" id="kc" data-c="${kc.color}">
    <div class="k-top"><input type="text" id="kc-title" class="k-title-in" maxlength="120" placeholder="العنوان" value="${esc(kc.title)}" aria-label="العنوان">${kIc(kc.pinned?"pinOn":"pin",`data-kcpin="1"`,kc.pinned?"شيل التثبيت":"ثبّت",kc.pinned)}</div>
    ${kc.list?kListEd("kc",kc.items):`<textarea id="n-text" class="k-body-in" maxlength="2000" placeholder="اكتب نوت…" aria-label="النوت">${esc(kc.text)}</textarea>`}
    ${nNewLabels.length?`<div class="k-labs">${nNewLabels.map(l=>labChip(l,`data-labtog="new|${esc(l)}" title="شيل «${esc(l)}»"`)).join("")}</div>`:""}
    <div class="k-bar">${kTools(null,"kc")}<button type="button" class="k-close" data-kcclose="1">قفل</button></div>${kPop(null,"kc")}</div>`}
function noteCard3(n){const its=n.items||[],open=its.filter(i=>!i.done),done=its.length-open.length,ls=nLabelsOf(n),menu=kMenu&&kMenu.scope==="card"&&kMenu.id===n.id;
  return `<article class="kcard ${menu?"menu-on":""}" data-nid="${n.id}" data-c="${n.color||""}" ${n.resolved?"":`data-kdrag="1"`} tabindex="0" aria-label="${esc(clip(kPlain(n)||"نوت فاضية",60))}">
    ${n.resolved?"":kIc(n.pinned?"pinOn":"pin",`data-npin="${n.id}"`,n.pinned?"شيل التثبيت":"ثبّت",!!n.pinned).replace('class="k-ic"','class="k-ic k-pin"')}
    ${n.title?`<div class="k-title">${esc(n.title)}</div>`:""}
    ${n.items?`<div class="k-cl">${open.slice(0,10).map(i=>`<div class="k-it"><button type="button" class="k-cb" data-kcheck="${n.id}|${i.id}" aria-pressed="false" aria-label="علّم: ${esc(i.t)}"></button><span>${esc(i.t)}</span></div>`).join("")}${open.length>10?`<div class="k-more">+ ${open.length-10}</div>`:""}${done?`<div class="k-more">+ ${done} ${done===1?"عنصر متعلّم":"عناصر متعلّمة"}</div>`:""}</div>`
      :n.text?`<div class="k-text">${esc(n.text)}</div>`:(n.title?"":`<div class="k-text k-empty">نوت فاضية</div>`)}
    ${(()=>{const tk=n.resolved&&(n.taskId||tasks.some(t=>t.noteId===n.id&&t.noteKind==="task"));return n.by==="claude"||ls.length||tk?`<div class="k-labs">${tk?`<span class="k-by">اتعملت تاسك</span>`:""}${n.by==="claude"?`<span class="k-by">كلود</span>`:""}${ls.map(l=>labChip(l,`data-labfilter="${esc(l)}" title="اعرض «${esc(l)}» بس"`)).join("")}</div>`:""})()}
    ${kTools(n,"card")}${menu?kPop(n,"card"):""}</article>`}
function notesView3(){if(kmId&&!notes.find(n=>n.id===kmId))setTimeout(()=>kClose(false));const labs=allLabels();if(nFilter&&!["__none","__arch"].includes(nFilter)&&!labs.includes(nFilter))nFilter="";
  const arch=nFilter==="__arch",pass=n=>!nFilter||arch||(nFilter==="__none"?!nLabelsOf(n).length:nLabelsOf(n).includes(nFilter));
  const list=notes.filter(n=>(arch?!!n.resolved:!n.resolved)&&pass(n)).sort(arch?(a,b)=>(b.resolvedAt||b.createdAt||0)-(a.resolvedAt||a.createdAt||0):(a,b)=>kOrd(a)-kOrd(b));
  const pin=arch?[]:list.filter(n=>n.pinned),rest=arch?list:list.filter(n=>!n.pinned),nArch=notes.filter(n=>n.resolved).length;
  const chip=(v,ic,name,cnt)=>`<button type="button" class="kb-chip" data-labfilter="${esc(v)}" aria-pressed="${nFilter===v}">${KI[ic]}<span>${esc(name)}</span>${cnt?`<small>${cnt}</small>`:""}</button>`;
  const bar=`<div class="kbar" role="group" aria-label="النوتس والتصنيفات">${chip("","bulb","النوتس")}${labs.map(l=>chip(l,"label",l,notes.filter(n=>!n.resolved&&nLabelsOf(n).includes(l)).length)).join("")}${labs.length?chip("__none","label","من غير تصنيف"):""}${chip("__arch","arch","الأرشيف",nArch)}</div>`;
  const grid=(key,arr)=>`<div class="kgrid" data-kgrid="${key}">${arr.map(noteCard3).join("")}</div>`;
  const empty=`<div class="k-emptyp">${KI[arch?"arch":"bulb"]}<p>${arch?"النوتس اللي بتأرشفها هتظهر هنا":nFilter?"مفيش نوتس في التصنيف ده":"النوتس اللي بتكتبها هتظهر هنا"}</p></div>`;
  return `<div class="kpage">${bar}${arch?"":kComposer()}
    ${list.length?(pin.length?`<div class="k-h">مثبتة</div>${grid("pin",pin)}${rest.length?`<div class="k-h">التانية</div>`:""}`:"")+(rest.length?grid(arch?"arch":"rest",rest):""):empty}</div>`}
function kRender(){const keep=document.activeElement&&document.activeElement.id;render();if(keep){const el=document.getElementById(keep);if(el){el.focus();if(el.setSelectionRange&&el.value!=null)el.setSelectionRange(el.value.length,el.value.length)}}kGrow()}
function kGrow(){document.querySelectorAll(".k-body-in").forEach(t=>{t.style.height="auto";t.style.height=Math.min(t.scrollHeight,window.innerHeight*.55)+"px"})}
// composer
function kcOpen(list){kc={open:true,title:"",text:"",list:!!list,items:[],color:"",pinned:false,area:""};nNewLabels=nFilter&&!nFilter.startsWith("__")?[nFilter]:[];kMenu=null;render();
  const f=list?document.querySelector('[data-klnew="kc"]'):$("#n-text");if(f)f.focus()}
async function kcClose(){if(!kc.open)return;const d=kc;kc={...kc,open:false};kMenu=null;
  const items=d.list?d.items.filter(i=>i.t.trim()):null;const has=d.title.trim()||(d.list?items.length:d.text.trim());
  if(has){const data={title:d.title.trim(),text:d.list?"":d.text.trim(),...(d.list?{items}:{}),color:d.color,pinned:d.pinned,area:d.area,labels:[...nNewLabels],order:-Date.now(),review:false,resolved:false,by:"malek",d:today(),createdAt:Date.now()};
    nNewLabels=nFilter&&!nFilter.startsWith("__")?[nFilter]:[];await writeNote("n"+sid(),data,true);toast("النوت اتحفظت")}
  else render()}
// the note window
function kOpen(id){const n=notes.find(x=>x.id===id);if(!n)return;kmId=id;kmD={title:n.title||"",text:n.text||"",items:n.items?JSON.parse(JSON.stringify(n.items)):null};kMenu=null;kmPaint();
  $("#kmodal").hidden=false;const f=n.items?document.querySelector('[data-klnew="km"]'):$("#km-text");if(f){f.focus();if(f.setSelectionRange)f.setSelectionRange(f.value.length,f.value.length)}}
function kEdited(n){const t=n.editedAt||n.createdAt;if(!t)return "";const d=new Date(t),ds=ymd(d);
  return (n.editedAt?"اتعدلت ":"اتعملت ")+(ds===today()?"الساعة "+fmtTime(String(d.getHours()).padStart(2,"0")+":"+String(d.getMinutes()).padStart(2,"0")):fmtShort(ds))}
function kmPaint(){const n=notes.find(x=>x.id===kmId);if(!n||!kmD)return;const keep=document.activeElement&&document.activeElement.closest&&document.activeElement.closest("#kmodal")?(document.activeElement.id||document.activeElement.dataset.kli||document.activeElement.dataset.klnew):"";
  $("#kmodal").innerHTML=`<div class="kmod" data-c="${n.color||""}" role="dialog" aria-modal="true" aria-label="النوت">
    <div class="k-top"><input type="text" id="km-title" class="k-title-in" maxlength="120" placeholder="العنوان" value="${esc(kmD.title)}" aria-label="العنوان">${n.resolved?"":kIc(n.pinned?"pinOn":"pin",`data-npin="${n.id}"`,n.pinned?"شيل التثبيت":"ثبّت",!!n.pinned)}</div>
    ${kmD.items?kListEd("km",kmD.items):`<textarea id="km-text" class="k-body-in" maxlength="2000" placeholder="اكتب نوت…" aria-label="النوت">${esc(kmD.text)}</textarea>`}
    ${n.by==="claude"||nLabelsOf(n).length?`<div class="k-labs">${n.by==="claude"?`<span class="k-by">كلود</span>`:""}${nLabelsOf(n).map(l=>labChip(l,`data-labtog="${n.id}|${esc(l)}" title="شيل «${esc(l)}»"`)).join("")}</div>`:""}
    <div class="km-meta">${esc(kEdited(n))}${n.area&&AREA[n.area]?` · ${esc(AREA[n.area])}`:""}</div>
    <div class="k-bar">${kTools(n,"km")}<button type="button" class="k-close" data-kmclose="1">قفل</button></div>${kPop(n,"km")}</div>`;
  kGrow();if(keep){const el=document.getElementById(keep)||document.querySelector(`#kmodal [data-kli="${keep}"],#kmodal [data-klnew="${keep}"]`);if(el)el.focus()}}
async function kClose(save=true){if(!kmId)return;const id=kmId,d=kmD;kmId="";kmD=null;kMenu=null;$("#kmodal").hidden=true;$("#kmodal").innerHTML="";
  const n=notes.find(x=>x.id===id);if(!save||!n){render();return}
  const ch={};if(d.title.trim()!==(n.title||""))ch.title=d.title.trim();
  if(d.items){const it=d.items.filter(i=>i.t.trim());if(JSON.stringify(it)!==JSON.stringify(n.items||[]))ch.items=it}
  else if(d.text.trim()!==(n.text||""))ch.text=d.text.trim();
  if(Object.keys(ch).length){ch.editedAt=Date.now();await writeNote(id,ch)}else render();
  const c=document.querySelector(`.kcard[data-nid="${id}"]`);if(c)c.focus()}
// list editing (composer or window)
const kItems=s=>s==="kc"?kc.items:kmD&&kmD.items;
const kRepaint=s=>s==="kc"?kRender():kmPaint();
function kItemFocus(s,i){const el=document.querySelector(`[data-kli="${s}|${i}"]`);if(el){el.focus();el.setSelectionRange(el.value.length,el.value.length)}}
document.addEventListener("input",e=>{const el=e.target;
  if(el.id==="kc-title")kc.title=el.value;else if(el.id==="n-text"&&kc.open){kc.text=el.value;kGrow()}
  else if(el.id==="km-title"&&kmD)kmD.title=el.value;else if(el.id==="km-text"&&kmD){kmD.text=el.value;kGrow()}
  else if(el.dataset&&el.dataset.kli){const [s,i]=el.dataset.kli.split("|");const it=kItems(s);if(it&&it[+i])it[+i].t=el.value}});
document.addEventListener("keydown",e=>{const el=e.target;if(!el.dataset)return;
  if(el.dataset.klnew&&e.key==="Enter"){e.preventDefault();const s=el.dataset.klnew,it=kItems(s);if(!it||!el.value.trim())return;it.push({id:"i"+sid(),t:el.value.trim(),done:false});kRepaint(s);const n=document.querySelector(`[data-klnew="${s}"]`);if(n)n.focus();return}
  if(el.dataset.kli){const [s,i]=el.dataset.kli.split("|"),it=kItems(s);if(!it)return;
    if(e.key==="Enter"){e.preventDefault();it.splice(+i+1,0,{id:"i"+sid(),t:"",done:false});kRepaint(s);kItemFocus(s,+i+1);return}
    if(e.key==="Backspace"&&!el.value){e.preventDefault();it.splice(+i,1);kRepaint(s);if(+i>0)kItemFocus(s,+i-1);else{const n=document.querySelector(`[data-klnew="${s}"]`);if(n)n.focus()}return}}
  if((e.key==="Enter")&&(e.ctrlKey||e.metaKey)&&(el.closest&&(el.closest("#kc")||el.closest("#kmodal")))){e.preventDefault();el.closest("#kc")?kcClose():kClose()}});
document.addEventListener("keydown",e=>{if(e.key!=="Escape")return;
  if(kMenu){e.preventDefault();e.stopPropagation();kMenu=null;kmId?kmPaint():kRender();return}
  if(kmId){e.preventDefault();e.stopPropagation();kClose();return}
  if(kc.open&&document.activeElement&&document.activeElement.closest&&document.activeElement.closest("#kc")){e.preventDefault();e.stopPropagation();kcClose()}},true);
// clicks
document.addEventListener("pointerdown",e=>{if(kc.open&&$("#kmodal").hidden&&!e.target.closest("#kc")&&!e.target.closest(".k-pop")&&!e.target.closest(".toast,#toast")&&$("#kc"))kcClose()},true);
document.addEventListener("click",async e=>{const t=e.target;
  if(t.id==="kmodal"){kClose();return}
  const ko=t.closest("[data-kcopen]");if(ko){kcOpen(ko.dataset.kcopen==="list");return}
  if(t.closest("[data-kcclose]")){kcClose();return}
  if(t.closest("[data-kmclose]")){kClose();return}
  if(t.closest("[data-kcpin]")){kc.pinned=!kc.pinned;kRender();return}
  if(t.closest("[data-kclist]")){kc.list=!kc.list;if(kc.list){kc.items=kc.text.split("\n").map(x=>x.trim()).filter(Boolean).map(x=>({id:"i"+sid(),t:x,done:false}));kc.text=""}else{kc.text=kc.items.map(i=>i.t).join("\n");kc.items=[]}kRender();return}
  const m=t.closest("[data-kmenu]");if(m){const [kind,id,scope]=m.dataset.kmenu.split("|");kMenu=kMenu&&kMenu.kind===kind&&kMenu.id===id&&kMenu.scope===scope?null:{kind,id,scope};scope==="km"?kmPaint():kRender();
    const f=document.querySelector(`.k-pop [data-labnew]`);if(f&&kind==="label")f.focus();return}
  const sw=t.closest("[data-kcolor]");if(sw){const [id,c]=sw.dataset.kcolor.split("|");if(id==="kc"){kc.color=c;kRender();return}await writeNote(id,{color:c});kmId?kmPaint():null;return}
  const cp=t.closest("[data-kcopy]");if(cp){const n=notes.find(x=>x.id===cp.dataset.kcopy);if(!n)return;const {id,...d}=n;kMenu=null;
    await writeNote("n"+sid(),{...JSON.parse(JSON.stringify(d)),order:kOrd(n)-1,pinned:false,createdAt:Date.now(),editedAt:null,d:today()},true);if(kmId)kClose(false);toast("اتعملت نسخة");return}
  const tg=t.closest("[data-ktoggle]");if(tg){const id=tg.dataset.ktoggle,n=notes.find(x=>x.id===id);if(!n)return;kMenu=null;
    if(kmId===id&&kmD){if(kmD.items){kmD.text=kmD.items.map(i=>i.t).join("\n");kmD.items=null}else{kmD.items=kmD.text.split("\n").map(x=>x.trim()).filter(Boolean).map(x=>({id:"i"+sid(),t:x,done:false}));kmD.text=""}
      await writeNote(id,kmD.items?{items:kmD.items,text:""}:{items:null,text:kmD.text});kmPaint();return}
    await writeNote(id,n.items?{items:null,text:n.items.map(i=>i.t).join("\n")}:{items:(n.text||"").split("\n").map(x=>x.trim()).filter(Boolean).map(x=>({id:"i"+sid(),t:x,done:false})),text:""});return}
  const ck=t.closest("[data-kcheck]");if(ck){const [id,iid]=ck.dataset.kcheck.split("|"),n=notes.find(x=>x.id===id);if(!n||!n.items)return;
    await writeNote(id,{items:n.items.map(i=>i.id===iid?{...i,done:!i.done}:i)});return}
  const cb=t.closest("[data-klcb]");if(cb){const [s,i]=cb.dataset.klcb.split("|"),it=kItems(s);if(it&&it[+i]){it[+i].done=!it[+i].done;kRepaint(s)}return}
  const kx=t.closest("[data-klx]");if(kx){const [s,i]=kx.dataset.klx.split("|"),it=kItems(s);if(it){it.splice(+i,1);kRepaint(s)}return}
  const card=t.closest(".kcard");if(card&&!t.closest("button,a,input,select,label,.k-pop")){kOpen(card.dataset.nid);return}
  if(kMenu&&!t.closest(".k-pop")){kMenu=null;kmId?kmPaint():kRender()}});
document.addEventListener("keydown",e=>{const c=e.target;if(c.classList&&c.classList.contains("kcard")&&(e.key==="Enter"||e.key===" ")){e.preventDefault();kOpen(c.dataset.nid)}});
document.addEventListener("change",async e=>{const el=e.target;if(!el.dataset||el.dataset.karea===undefined)return;const id=el.dataset.karea;
  if(id==="kc"){kc.area=el.value;return}await writeNote(id,{area:el.value});if(kmId===id)kmPaint()});
// labels in the composer and the window repaint them in place
document.addEventListener("click",async e=>{const t=e.target.closest("[data-labtog]");if(!t||!t.closest("#kmodal"))return;e.stopPropagation();
  const s=t.dataset.labtog,i=s.indexOf("|"),id=s.slice(0,i),l=s.slice(i+1),n=notes.find(x=>x.id===id);if(!n)return;const cur=nLabelsOf(n);
  await writeNote(id,{labels:cur.includes(l)?cur.filter(x=>x!==l):[...cur,l]});kmPaint()},true);
document.addEventListener("keydown",async e=>{const el=e.target;if(!el.dataset||!el.dataset.labnew||e.key!=="Enter"||!el.closest("#kmodal"))return;e.preventDefault();e.stopPropagation();
  const l=el.value.trim().replace(/\s+/g," ").slice(0,24),n=notes.find(x=>x.id===el.dataset.labnew);if(!l||!n)return;const cur=nLabelsOf(n);
  if(!cur.includes(l))await writeNote(n.id,{labels:[...cur,l]});kmPaint();const f=document.querySelector('#kmodal [data-labnew]');if(f)f.focus()},true);""")

# the cards are laid out in 2 columns on the phone, like Keep
rep('''  const n=Math.max(1,Math.floor((g.clientWidth+12)/252));''', '''  const w=g.clientWidth,n=w<600?2:Math.max(1,Math.floor((w+16)/256));''')

css(r"""/* notes: Google Keep */
:root{--kc-coral:#faafa8;--kc-peach:#f39f76;--kc-sand:#fff8b8;--kc-mint:#e2f6d3;--kc-sage:#b4ddd3;--kc-fog:#d4e4ed;--kc-storm:#aeccdc;--kc-dusk:#d3bfdb;--kc-blossom:#f6e2dd;--kc-clay:#e9e3d4;--kc-chalk:#efeff1;
  --k-shadow:0 1px 2px 0 rgba(60,64,67,.3),0 2px 6px 2px rgba(60,64,67,.15);--k-ink:#202124}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--kc-coral:#77172e;--kc-peach:#692b17;--kc-sand:#7c4a03;--kc-mint:#264d3b;--kc-sage:#0c625d;--kc-fog:#256377;--kc-storm:#284255;--kc-dusk:#472e5b;--kc-blossom:#6c394f;--kc-clay:#4b443a;--kc-chalk:#232427;--k-shadow:0 1px 2px 0 rgba(0,0,0,.6),0 2px 6px 2px rgba(0,0,0,.3);--k-ink:var(--ink)}}
:root[data-theme="dark"]{--kc-coral:#77172e;--kc-peach:#692b17;--kc-sand:#7c4a03;--kc-mint:#264d3b;--kc-sage:#0c625d;--kc-fog:#256377;--kc-storm:#284255;--kc-dusk:#472e5b;--kc-blossom:#6c394f;--kc-clay:#4b443a;--kc-chalk:#232427;--k-shadow:0 1px 2px 0 rgba(0,0,0,.6),0 2px 6px 2px rgba(0,0,0,.3);--k-ink:var(--ink)}
body .kpage{display:flex;flex-direction:column;gap:14px}
body .kbar{display:flex;flex-wrap:wrap;gap:6px}
body .kb-chip{all:unset;box-sizing:border-box;cursor:pointer;display:inline-flex;align-items:center;gap:8px;height:34px;padding:0 14px 0 12px;border-radius:99px;font-size:14px;color:var(--ink);border:1px solid var(--line)}
body .kb-chip svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;flex:none}
body .kb-chip small{font-size:12px;color:var(--muted)}
body .kb-chip:hover{background:color-mix(in srgb,var(--ink) 6%,transparent)}
body .kb-chip[aria-pressed="true"]{background:color-mix(in srgb,#feefc3 70%,var(--sheet));border-color:transparent;font-weight:600}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) body .kb-chip[aria-pressed="true"]{background:#41331c}}
:root[data-theme="dark"] body .kb-chip[aria-pressed="true"]{background:#41331c}
body .kb-chip:focus-visible{box-shadow:0 0 0 2px var(--accent)}
/* «اكتب نوت…» */
body .kcomp{width:100%;max-width:600px;margin:6px auto 10px;box-sizing:border-box;background:var(--sheet);border-radius:8px;box-shadow:var(--k-shadow);display:flex;align-items:center;padding:4px 8px 4px 16px;border:1px solid transparent}
body .kc-open{all:unset;flex:1;cursor:text;padding:10px 0;font-size:15.5px;font-weight:500;color:var(--muted)}
body .kcomp.on{flex-direction:column;align-items:stretch;padding:10px 16px 6px;gap:6px}
body .kcomp[data-c]:not([data-c=""]),body .kcard[data-c]:not([data-c=""]),body .kmod[data-c]:not([data-c=""]){border-color:transparent}
body .k-top{display:flex;align-items:center;gap:6px}
body .k-title-in{all:unset;flex:1;min-width:0;font:inherit;font-size:16.5px;font-weight:600;color:var(--k-ink);padding:6px 0}
body .k-title-in::placeholder,body .k-body-in::placeholder,body .kl-in::placeholder{color:var(--muted);font-weight:500}
body .k-body-in{all:unset;display:block;width:100%;box-sizing:border-box;font:inherit;font-size:15px;line-height:1.6;color:var(--k-ink);min-height:44px;white-space:pre-wrap;overflow-y:auto;resize:none}
body .k-bar{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:2px -8px 0}
body .k-close{all:unset;cursor:pointer;font-size:14px;font-weight:600;padding:8px 22px;border-radius:6px;color:var(--k-ink)}
body .k-close:hover{background:color-mix(in srgb,var(--ink) 8%,transparent)}
body .k-close:focus-visible{box-shadow:0 0 0 2px var(--accent)}
/* icon buttons */
body .k-ic{all:unset;box-sizing:border-box;cursor:pointer;width:34px;height:34px;border-radius:50%;display:inline-grid;place-items:center;color:color-mix(in srgb,var(--k-ink) 72%,transparent);flex:none}
body .k-ic svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
body .k-ic:hover{background:color-mix(in srgb,var(--k-ink) 9%,transparent);color:var(--k-ink)}
body .k-ic:focus-visible{box-shadow:0 0 0 2px var(--accent)}
body .k-ic[aria-pressed="true"]{color:var(--k-ink)}
body .k-tools{display:flex;align-items:center;gap:2px}
/* cards */
body .kgrid{display:flex;gap:16px;padding:0;align-items:flex-start}
body .kcol{flex:1 1 0;min-width:0;display:flex;flex-direction:column;gap:16px}
body .kcard{position:relative;display:flex;flex-direction:column;gap:6px;margin:0;padding:12px 16px 4px;border:1px solid var(--line);border-radius:8px;background:var(--sheet);color:var(--k-ink);cursor:default;transition:box-shadow .15s}
body .kcard:hover,body .kcard:focus-within,body .kcard.menu-on{box-shadow:var(--k-shadow)}
body .kcard:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
body .kcard[data-kdrag]{cursor:default}
body .k-title{font-size:16px;font-weight:600;line-height:1.45;padding-inline-end:26px;word-break:break-word}
body .k-text{font-size:14.5px;line-height:1.6;white-space:pre-wrap;word-break:break-word;display:-webkit-box;-webkit-line-clamp:16;-webkit-box-orient:vertical;overflow:hidden}
body .kcard:not(:has(.k-title)) .k-text{padding-inline-end:22px}
body .k-empty{color:var(--muted)}
body .k-pin{position:absolute;top:6px;inset-inline-end:6px;opacity:0;transition:opacity .15s}
body .kcard:hover .k-pin,body .kcard:focus-within .k-pin,body .k-pin[aria-pressed="true"]{opacity:1}
body .kcard .k-tools{margin:0 -10px;opacity:0;transition:opacity .15s}
body .kcard:hover .k-tools,body .kcard:focus-within .k-tools,body .kcard.menu-on .k-tools{opacity:1}
@media (hover:none){body .kcard .k-tools{display:none}body .kcard .k-pin:not([aria-pressed="true"]){display:none}body .kcard{padding-bottom:12px}}
body .k-labs{display:flex;flex-wrap:wrap;gap:6px;padding:2px 0}
body .k-by{font-size:12px;padding:3px 9px;border-radius:99px;background:color-mix(in srgb,var(--accent) 14%,transparent);color:var(--accent);font-weight:600}
body .kcomp[data-c="coral"],body .kcard[data-c="coral"],body .kmod[data-c="coral"],body .k-sw[data-c="coral"]{background:var(--kc-coral)}
body .kcomp[data-c="peach"],body .kcard[data-c="peach"],body .kmod[data-c="peach"],body .k-sw[data-c="peach"]{background:var(--kc-peach)}
body .kcomp[data-c="sand"],body .kcard[data-c="sand"],body .kmod[data-c="sand"],body .k-sw[data-c="sand"]{background:var(--kc-sand)}
body .kcomp[data-c="mint"],body .kcard[data-c="mint"],body .kmod[data-c="mint"],body .k-sw[data-c="mint"]{background:var(--kc-mint)}
body .kcomp[data-c="sage"],body .kcard[data-c="sage"],body .kmod[data-c="sage"],body .k-sw[data-c="sage"]{background:var(--kc-sage)}
body .kcomp[data-c="fog"],body .kcard[data-c="fog"],body .kmod[data-c="fog"],body .k-sw[data-c="fog"]{background:var(--kc-fog)}
body .kcomp[data-c="storm"],body .kcard[data-c="storm"],body .kmod[data-c="storm"],body .k-sw[data-c="storm"]{background:var(--kc-storm)}
body .kcomp[data-c="dusk"],body .kcard[data-c="dusk"],body .kmod[data-c="dusk"],body .k-sw[data-c="dusk"]{background:var(--kc-dusk)}
body .kcomp[data-c="blossom"],body .kcard[data-c="blossom"],body .kmod[data-c="blossom"],body .k-sw[data-c="blossom"]{background:var(--kc-blossom)}
body .kcomp[data-c="clay"],body .kcard[data-c="clay"],body .kmod[data-c="clay"],body .k-sw[data-c="clay"]{background:var(--kc-clay)}
body .kcomp[data-c="chalk"],body .kcard[data-c="chalk"],body .kmod[data-c="chalk"],body .k-sw[data-c="chalk"]{background:var(--kc-chalk)}
/* checklists */
body .k-cl{display:flex;flex-direction:column;gap:2px}
body .k-it{display:flex;align-items:flex-start;gap:8px;font-size:14.5px;line-height:1.5}
body .k-cb{all:unset;box-sizing:border-box;cursor:pointer;flex:none;width:17px;height:17px;margin-top:3px;border:2px solid color-mix(in srgb,var(--k-ink) 55%,transparent);border-radius:3px;display:grid;place-items:center}
body .k-cb svg{width:13px;height:13px;fill:none;stroke:currentColor;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}
body .k-cb:focus-visible{box-shadow:0 0 0 2px var(--accent)}
body .k-more{font-size:13px;color:var(--muted);padding:2px 25px 0 0}
body .k-list{display:flex;flex-direction:column}
body .kl-row{display:flex;align-items:center;gap:8px;min-height:34px;border-top:1px solid transparent;border-bottom:1px solid transparent}
body .kl-row:focus-within{border-color:color-mix(in srgb,var(--k-ink) 18%,transparent)}
body .kl-row .k-cb{margin-top:0}
body .kl-in{all:unset;flex:1;min-width:0;font:inherit;font-size:15px;color:var(--k-ink);padding:5px 0}
body .kl-row.on .kl-in{text-decoration:line-through;color:var(--muted)}
body .kl-x{all:unset;cursor:pointer;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;color:var(--muted);opacity:0}
body .kl-row:hover .kl-x,body .kl-row:focus-within .kl-x{opacity:1}
body .kl-x:hover{background:color-mix(in srgb,var(--k-ink) 9%,transparent)}
body .kl-plus{width:17px;text-align:center;color:var(--muted);font-size:20px;line-height:1}
body .kl-done-h{font-size:13px;color:var(--muted);padding:10px 0 4px;border-top:1px solid color-mix(in srgb,var(--k-ink) 14%,transparent);margin-top:6px}
/* popovers */
body .k-pop{position:absolute;z-index:60;bottom:auto;margin-top:2px;inset-inline-start:8px;background:var(--sheet);color:var(--ink);border-radius:8px;box-shadow:0 1px 3px 0 rgba(60,64,67,.3),0 4px 8px 3px rgba(60,64,67,.15);padding:8px}
body .kcard .k-pop{top:100%}
body .kcomp,body .kmod{position:relative}
body .kcomp .k-pop,body .kmod .k-pop{top:auto;bottom:52px}
body .k-colors{display:grid;grid-template-columns:repeat(6,32px);gap:6px;padding:10px}
body .k-sw{all:unset;cursor:pointer;width:32px;height:32px;border-radius:50%;box-sizing:border-box;border:2px solid transparent;display:grid;place-items:center;color:var(--k-ink)}
body .k-sw[data-c=""]{border-color:var(--line);background:var(--sheet)}
body .k-sw:hover{border-color:color-mix(in srgb,var(--k-ink) 60%,transparent)}
body .k-sw[aria-pressed="true"]{border-color:#a142f4}
body .k-sw svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round}
body .k-sw:focus-visible{box-shadow:0 0 0 2px var(--accent)}
body .k-labs-pop{width:250px}
body .k-pop-h{font-size:13.5px;font-weight:600;padding:2px 4px 8px}
body .k-menu{display:flex;flex-direction:column;min-width:190px;padding:6px 0}
body .k-mi{all:unset;box-sizing:border-box;cursor:pointer;padding:9px 16px;font-size:14px;display:flex;align-items:center;gap:10px;justify-content:space-between}
body .k-mi:hover,body .k-mi:focus-visible{background:color-mix(in srgb,var(--ink) 7%,transparent)}
body .k-mi.danger{color:var(--red,#c5221f)}
body .k-area select{font:inherit;font-size:13px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:6px;padding:3px 6px}
/* the note window */
body #kmodal{align-items:flex-start;padding-top:14vh}
body .kmod{width:min(600px,94vw);box-sizing:border-box;max-height:76vh;overflow:visible;display:flex;flex-direction:column;gap:6px;background:var(--sheet);color:var(--k-ink);border:1px solid var(--line);border-radius:8px;box-shadow:0 4px 16px rgba(0,0,0,.28);padding:12px 16px 6px}
body .kmod .k-body-in{min-height:120px;max-height:55vh}
body .kmod .k-list{max-height:55vh;overflow-y:auto}
body .km-meta{font-size:12px;color:color-mix(in srgb,var(--k-ink) 62%,transparent);text-align:end;padding-top:4px}
/* sections and empty page */
body .k-h{font-size:11.5px;font-weight:600;letter-spacing:.06em;color:var(--muted);padding:6px 4px 0}
body .k-emptyp{display:flex;flex-direction:column;align-items:center;gap:14px;padding:70px 16px;color:var(--muted);font-size:17px}
body .k-emptyp svg{width:96px;height:96px;fill:none;stroke:currentColor;stroke-width:1;opacity:.35}
body .k-emptyp p{margin:0}
@media (max-width:600px){body .kgrid,body .kcol{gap:10px}body .kcard{padding:10px 12px}body .kmod{padding-top:10px}body #kmodal{padding-top:6vh}body .kb-chip{height:32px;font-size:13.5px}}""")
