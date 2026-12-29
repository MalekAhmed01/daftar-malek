const KC=[["","من غير لون"],["coral","أحمر"],["peach","برتقالي"],["sand","أصفر"],["mint","أخضر"],["sage","أخضر مزرق"],["fog","لبني"],["storm","أزرق"],["dusk","بنفسجي"],["blossom","وردي"],["clay","بني"],["chalk","رمادي"]];
const KI={
  pin:'<svg viewBox="0 0 24 24"><path d="M9 3.5h6l-1 5.5 3.5 3.5v1.5h-11V12.5L10 9z"/><path d="M12 14v6.5"/></svg>',
  pinOn:'<svg viewBox="0 0 24 24"><path fill="currentColor" d="M9 3.5h6l-1 5.5 3.5 3.5v1.5h-11V12.5L10 9z"/><path d="M12 14v6.5"/></svg>',
  color:'<svg viewBox="0 0 24 24"><path d="M12 3.5a8.5 8.5 0 1 0 0 17c1.2 0 1.8-.8 1.8-1.7 0-1-.8-1.4-.8-2.4 0-1.1.9-1.9 2-1.9h1.8a3.7 3.7 0 0 0 3.7-3.7C20.5 6.8 16.7 3.5 12 3.5z"/><circle cx="7.5" cy="11" r="1.2" fill="currentColor"/><circle cx="10" cy="7.5" r="1.2" fill="currentColor"/><circle cx="14.5" cy="7.5" r="1.2" fill="currentColor"/></svg>',
  label:'<svg viewBox="0 0 24 24"><path d="M3.5 6.5v5l8.8 8.8a1.6 1.6 0 0 0 2.3 0l5.2-5.2a1.6 1.6 0 0 0 0-2.3L11 4h-5A2.5 2.5 0 0 0 3.5 6.5z"/><circle cx="8" cy="8.5" r="1.3"/></svg>',
  task:'<svg viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="3"/><path d="m8.5 12.2 2.4 2.4 4.6-5"/></svg>',
  list:'<svg viewBox="0 0 24 24"><rect x="3.5" y="3.5" width="17" height="17" rx="2.5"/><path d="m7.5 12 3 3 6-6.5"/></svg>',
  arch:'<svg viewBox="0 0 24 24"><rect x="3.5" y="4" width="17" height="4.5" rx="1"/><path d="M5 8.5v10a1.5 1.5 0 0 0 1.5 1.5h11a1.5 1.5 0 0 0 1.5-1.5v-10M12 11.5v5M9.5 14l2.5 2.5 2.5-2.5"/></svg>',
  unarch:'<svg viewBox="0 0 24 24"><rect x="3.5" y="4" width="17" height="4.5" rx="1"/><path d="M5 8.5v10a1.5 1.5 0 0 0 1.5 1.5h11a1.5 1.5 0 0 0 1.5-1.5v-10M12 17v-5M9.5 14.5 12 12l2.5 2.5"/></svg>',
  find:'<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>',
  more:'<svg viewBox="0 0 24 24"><circle cx="12" cy="5.5" r="1.6" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.6" fill="currentColor" stroke="none"/><circle cx="12" cy="18.5" r="1.6" fill="currentColor" stroke="none"/></svg>',
  bulb:'<svg viewBox="0 0 24 24"><path d="M9 18.5h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/></svg>',
  check:'<svg viewBox="0 0 24 24"><path d="m6 12.5 4 4 8-9"/></svg>'};
let kc={open:false,title:"",text:"",list:false,items:[],color:"",pinned:false,area:""},kmId="",kmD=null,kMenu=null;
let kmO=null,kmRead=false,kQ="",kFind=false;   // kmO: the stored note that kmD was made from, so only what was typed is written, and merged with what another device wrote; kmRead: shown formatted; kQ: the search box of the page; kFind: a phone shows that box
const kDocked=()=>view==="notes"&&matchMedia("(min-width:900px)").matches;   // beside the list only where the list is
const kHasMd=s=>!String(s||"").startsWith("---")&&/^\s*(#{1,6}\s|[-*+]\s|\d+[.)]\s|>\s|```)|\*\*[^*\n]+\*\*|https?:\/\/|\[[^\]\n]+\]\(/m.test(String(s||""));
/* words that will be stored, so unlike kPreview nothing is dropped but the pairs of marks around whole words: an address is written beside its words, and a sign
   inside a word (a password, «==» at the end of an address) stays */
const kBare=(s,noLinks)=>{
  s=String(s||"").replace(/(^|[^!])\[([^\]\n]+)\]\((https?:[^)\s]+)\)/g,(_,a,w,u)=>a+(noLinks||w===u?w:w+" "+u));
  return s.split(/(https?:\/\/\S+)/).map((x,i)=>i%2?x:x.replace(/(^|[\s(«"،؛:.!؟-]|و)(\*\*|==|~~|`)(?=\S)([^*=~`\n]*[^*=~`\s])\2(?=$|[\s)»"،؛:.!؟?,-])/g,"$1$3")).join("")};
// the lines of a text as the items of a list, without the sign a line starts with. A box that was ticked stays ticked
const kLines=(s,noLinks)=>String(s||"").split("\n").map(l=>{const m=/^\s*(?:>\s?)*(?:#{1,6}\s+|(?:[-*+]|\d+[.)])\s+(?:\[([ xX])\](?=\s|$)\s*)?)?(.*)$/.exec(l);return {id:"i"+sid(),t:kBare(m[2],noLinks).trim(),done:/x/i.test(m[1]||"")}}).filter(i=>i.t);
// a card shows the words, not the marks
const kPreview=s=>String(s||"").replace(/!\[[^\]]*\]\(file:[^)]*\)/g,"[صورة]").replace(/^#{1,6}\s+/gm,"").replace(/^(\s*)[-*+]\s+\[[xX]\]\s*/gm,"$1☑ ").replace(/^(\s*)[-*+]\s+\[ \]\s*/gm,"$1☐ ").replace(/^(\s*)[-*+]\s+/gm,"$1• ").replace(/^>\s?/gm,"").replace(/\[\[(?:[^\]|\n]+\|)?([^\]\n]+)\]\]/g,"$1").replace(/\[([^\]\n]+)\]\(https?:[^)\s]+\)/g,"$1").replace(/\*\*|~~|==|`/g,"");
function kDate(n){const t=n.editedAt||n.createdAt;if(!t)return "";const d=new Date(t),ds=ymd(d);return ds===today()?fmtTime(String(d.getHours()).padStart(2,"0")+":"+String(d.getMinutes()).padStart(2,"0")):fmtShort(ds)}
const kPlain=n=>[n.title||"",n.text||"",...(n.items||[]).map(i=>i.t)].filter(Boolean).join("\n");
const kIc=(name,attrs,raw,pressed,label=esc(raw))=>`<button type="button" class="k-ic" ${attrs} aria-label="${label}" title="${label}"${pressed===undefined?"":` aria-pressed="${pressed}"`}>${KI[name]}</button>`;
/* the client a note belongs to (one at most): chosen in the note, listed on the client's card (34_clients.js) */
function kClientSel(id,cur){const names=clientNames().sort((a,b)=>a.localeCompare(b,"ar"));cur=cname(cur);if(cur&&!names.includes(cur))names.unshift(cur);
  return names.length?`<label class="k-client">العميل <select data-kclient="${esc(id)}"><option value="">بدون عميل</option>${names.map(n=>`<option value="${esc(n)}" ${n===cur?"selected":""}>${esc(n)}</option>`).join("")}</select></label>`:""}
function kTools(n,scope){const id=n?n.id:"kc",arch=n&&n.resolved;
  return `<div class="k-tools">${kIc("color",`data-kmenu="color|${esc(id)}|${scope}"`,"لون النوت")}${kIc("label",`data-kmenu="label|${esc(id)}|${scope}"`,"تصنيف")}
    ${n?kIc("task",`data-ntask="${esc(id)}"`,"اعملها تاسك")+(arch?kIc("unarch",`data-nreopen="${esc(id)}"`,"رجّعها من الأرشيف"):kIc("arch",`data-nresolve="${esc(id)}"`,"أرشفها")):kIc("list",`data-kclist="1"`,kc.list?"شيل المربعات":"لستة بمربعات",kc.list)}
    ${kIc("more",`data-kmenu="more|${esc(id)}|${scope}"`,"أكتر")}</div>`}
function kPop(n,scope){if(!kMenu||kMenu.scope!==scope||kMenu.id!==(n?n.id:"kc"))return "";const id=kMenu.id,cur=n?(n.color||""):kc.color;
  if(kMenu.kind==="color")return `<div class="k-pop k-colors" role="group" aria-label="لون النوت">${KC.map(([c,nm])=>`<button type="button" class="k-sw" data-c="${c}" data-kcolor="${esc(id)}|${c}" aria-label="${nm}" title="${nm}" aria-pressed="${cur===c}">${cur===c?KI.check:""}</button>`).join("")}</div>`;
  if(kMenu.kind==="label")return `<div class="k-pop k-labs-pop"><div class="k-pop-h">صنّف النوت</div>${labPicker(n?n.id:"new",n?nLabelsOf(n):nNewLabels)}</div>`;
  const areaOpts=`<option value="">بدون قسم</option>`+AREAS.map(([k,nm])=>`<option value="${esc(k)}" ${(n?n.area:kc.area)===k?"selected":""}>${esc(nm)}</option>`).join("");
  return `<div class="k-pop k-menu" role="menu">${n?`<button type="button" class="k-mi danger" data-ndel="${esc(id)}">امسح</button><button type="button" class="k-mi" data-kcopy="${esc(id)}">اعمل نسخة</button>
      <button type="button" class="k-mi" data-ktoggle="${esc(id)}">${n.items?"شيل المربعات":"ورّي المربعات"}</button>`:""}
    <label class="k-mi k-area">القسم <select data-karea="${esc(id)}" aria-label="القسم">${areaOpts}</select></label></div>`}
function kListEd(scope,items){const open=items.map((it,i)=>[it,i]).filter(([it])=>!it.done),done=items.map((it,i)=>[it,i]).filter(([it])=>it.done);
  const row=([it,i])=>`<div class="kl-row ${it.done?"on":""}"><button type="button" class="k-cb" data-klcb="${scope}|${i}" aria-pressed="${!!it.done}" aria-label="${it.done?"شيل العلامة":"علّم"}">${it.done?KI.check:""}</button><input type="text" class="kl-in" dir="auto" data-kli="${scope}|${i}" data-kid="${esc(it.id||"")}" value="${esc(it.t)}" maxlength="300" aria-label="عنصر"><button type="button" class="kl-x" data-klx="${scope}|${i}" aria-label="امسح العنصر">×</button></div>`;
  return `<div class="k-list">${open.map(row).join("")}<div class="kl-row kl-add"><span class="kl-plus">+</span><input type="text" class="kl-in" dir="auto" data-klnew="${scope}" value="${esc(kOf(scope).add||"")}" maxlength="300" placeholder="عنصر جديد" aria-label="عنصر جديد"></div>
    ${done.length?`<div class="kl-done-h">${done.length} ${done.length===1?"عنصر متعلّم":"عناصر متعلّمة"}</div>${done.map(row).join("")}`:""}</div>`}
function kComposer(){if(!kc.open)return `<div class="kcomp" id="kc"><button type="button" class="kc-open" data-kcopen="text">اكتب نوت…</button>${kIc("list",`data-kcopen="list"`,"لستة جديدة")}</div>`;
  return `<div class="kcomp on" id="kc" data-c="${esc(kc.color)}">
    <div class="k-top"><input type="text" id="kc-title" class="k-title-in" maxlength="120" dir="auto" placeholder="العنوان" value="${esc(kc.title)}" aria-label="العنوان">${kIc(kc.pinned?"pinOn":"pin",`data-kcpin="1"`,kc.pinned?"شيل التثبيت":"ثبّت",kc.pinned)}</div>
    ${kc.list?kListEd("kc",kc.items):`<textarea id="n-text" class="k-body-in" dir="auto" maxlength="20000" placeholder="اكتب نوت…" aria-label="النوت">${esc(kc.text)}</textarea>`}
    ${kClientSel("kc",kc.client)}
    ${nNewLabels.length?`<div class="k-labs">${nNewLabels.map(l=>labChip(l,`data-labtog="new|${esc(l)}" title="شيل «${esc(l)}»"`)).join("")}</div>`:""}
    <div class="k-bar">${kTools(null,"kc")}<button type="button" class="k-close" data-kcclose="1">قفل</button></div>${kPop(null,"kc")}</div>`}
function noteCard3(n){const its=n.items||[],open=its.filter(i=>!i.done),done=its.length-open.length,ls=nLabelsOf(n),menu=kMenu&&kMenu.scope==="card"&&kMenu.id===n.id;
  return `<article class="kcard ${menu?"menu-on":""}" ${kmId===n.id?'aria-current="true"':""} data-nid="${esc(n.id)}" data-c="${esc(n.color||"")}" ${n.resolved?"":`data-kdrag="1"`} tabindex="0" aria-label="${esc(clip(kPlain(n)||"نوت فاضية",60))}">
    ${n.resolved?"":kIc(n.pinned?"pinOn":"pin",`data-npin="${esc(n.id)}"`,n.pinned?"شيل التثبيت":"ثبّت",!!n.pinned).replace('class="k-ic"','class="k-ic k-pin"')}
    ${n.title?`<div class="k-title" dir="auto">${esc(n.title)}</div>`:""}
    ${n.items?`<div class="k-cl">${open.slice(0,10).map(i=>`<div class="k-it"><button type="button" class="k-cb" data-kcheck="${esc(n.id)}|${esc(i.id)}" aria-pressed="false" aria-label="علّم: ${esc(i.t)}"></button><span dir="auto">${esc(i.t)}</span></div>`).join("")}${open.length>10?`<div class="k-more">+ ${open.length-10}</div>`:""}${done?`<div class="k-more">+ ${done} ${done===1?"عنصر متعلّم":"عناصر متعلّمة"}</div>`:""}</div>`
      :n.text?`<div class="k-text" dir="auto">${esc(kPreview(n.text.slice(0,400)))}</div>`:(n.title?"":`<div class="k-text k-empty">نوت فاضية</div>`)}
    ${(()=>{const tk=n.resolved&&(n.taskId||tasks.some(t=>t.noteId===n.id&&t.noteKind==="task"));const dt=kDate(n);return n.by==="claude"||n.client||ls.length||tk||dt?`<div class="k-labs">${dt?`<span class="k-date">${esc(dt)}</span>`:""}${n.client?`<span class="k-by">${esc(n.client)}</span>`:""}${tk?`<span class="k-by">اتعملت تاسك</span>`:""}${n.by==="claude"?`<span class="k-by">كلود</span>`:""}${ls.map(l=>labChip(l,`data-labfilter="${esc(l)}" title="اعرض «${esc(l)}» بس"`)).join("")}</div>`:""})()}
    ${kTools(n,"card")}${menu?kPop(n,"card"):""}</article>`}
function notesView3(){document.body.classList.add("v-keep");return `<div class="kwrap">${knav()}<div class="kmain">${notesView3in()}</div></div>`}
function kResults(){const arch=nFilter==="__arch",pass=n=>!nFilter||arch||(nFilter==="__none"?!nLabelsOf(n).length:nLabelsOf(n).includes(nFilter));
  const q=sNorm(kQ.trim()),hit=n=>!q||sNorm(kPlain(n)+"\n"+(n.client||"")+"\n"+nLabelsOf(n).join("\n")).includes(q);
  const list=notes.filter(n=>(arch?!!n.resolved:!n.resolved)&&pass(n)&&hit(n)).sort(arch?(a,b)=>(b.resolvedAt||b.createdAt||0)-(a.resolvedAt||a.createdAt||0):(a,b)=>kOrd(a)-kOrd(b));
  const pin=arch?[]:list.filter(n=>n.pinned),rest=arch?list:list.filter(n=>!n.pinned);
  const grid=(key,arr)=>`<div class="kgrid${kListView?" klist":""}" data-kgrid="${esc(key)}">${arr.map(noteCard3).join("")}</div>`;
  const empty=`<div class="k-emptyp">${KI[arch?"arch":"bulb"]}<p dir="auto">${q?`لا توجد ملاحظة فيها «${esc(kQ.trim())}»`:arch?"النوتس اللي بتأرشفها هتظهر هنا":nFilter?"مفيش نوتس في التصنيف ده":"النوتس اللي بتكتبها هتظهر هنا"}</p></div>`;
  return list.length?(pin.length?`<div class="k-h">مثبتة</div>${grid("pin",pin)}${rest.length?`<div class="k-h">التانية</div>`:""}`:"")+(rest.length?grid(arch?"arch":"rest",rest):""):empty}
function notesView3in(){if(kmId&&!notes.find(n=>n.id===kmId))setTimeout(()=>kClose(false));const labs=allLabels();if(nFilter&&!["__none","__arch","__trash"].includes(nFilter)&&!labs.includes(nFilter))nFilter="";
  const arch=nFilter==="__arch",nArch=notes.filter(n=>n.resolved).length;
  const chip=(v,ic,name,cnt)=>`<button type="button" class="kb-chip" data-labfilter="${esc(v)}" aria-pressed="${nFilter===v}">${KI[ic]}<span>${esc(name)}</span>${cnt?`<small>${cnt}</small>`:""}</button>`;
  const bar=`<div class="kbar" role="group" aria-label="النوتس والتصنيفات">${chip("","bulb","النوتس")}${labs.map(l=>chip(l,"label",l,notes.filter(n=>!n.resolved&&nLabelsOf(n).includes(l)).length)).join("")}${labs.length?chip("__none","label","من غير تصنيف"):""}${chip("__arch","arch","الأرشيف",nArch)}${chip("__trash","trash","المحذوفات")}<button type="button" class="kb-chip" data-klabels="1">${KI.edit}<span>عدّل التصنيفات</span></button></div>`;
  const lay=kIc(kListView?"grid":"rows",`data-klayout="1"`,kListView?"عرض الشبكة":"عرض القائمة");
  const find=kFind||!!kQ;
  const viewBtn=`<div class="k-viewrow">${nFilter==="__trash"?"":`${kIc("find",`data-kfind="1" aria-expanded="${find}" aria-controls="k-q"`,"بحث في الملاحظات").replace('class="k-ic"','class="k-ic k-find"')}<input type="search" id="k-q" dir="auto" value="${esc(kQ)}" placeholder="بحث في الملاحظات" aria-label="بحث في الملاحظات">`}${lay}</div>`;
  if(nFilter==="__trash")return bar+viewBtn+kTrashView();
  return `<div class="kpage">${bar}${viewBtn}${arch?"":kComposer()}
    <div id="k-res">${kResults()}</div></div>`}
function kRender(){const keep=(focusEl()||{}).id;render();if(keep){const el=document.getElementById(keep);if(el){el.focus();if(el.setSelectionRange&&el.value!=null)el.setSelectionRange(el.value.length,el.value.length)}}kGrow()}
function kGrow(){document.querySelectorAll(".k-body-in").forEach(t=>{if(t.md)return;t.style.height="auto";t.style.height=Math.min(t.scrollHeight,window.innerHeight*.55)+"px"})}
// composer
function kcOpen(list){if(movedOn()){movedSay();return}kc={open:true,title:"",text:"",list:!!list,items:[],color:"",pinned:false,area:""};nNewLabels=nFilter&&!nFilter.startsWith("__")?[nFilter]:[];kMenu=null;render();
  const f=list?document.querySelector('[data-klnew="kc"]'):$("#n-text");if(f)f.focus()}
async function kcClose(done){if(!kc.open)return;lwItem("kc");const d=kc;kc={...kc,open:false};kMenu=null;
  const items=d.list?d.items.filter(i=>i.t.trim()):null;const has=d.title.trim()||(d.list?items.length:d.text.trim());
  if(has){kQ="";const data={title:d.title.trim(),text:d.list?"":d.text.trim(),...(d.list?{items}:{}),color:d.color,pinned:d.pinned,area:d.area,...(d.client?{client:d.client}:{}),labels:[...nNewLabels],order:-Date.now(),review:false,resolved:false,by:"malek",d:today(),createdAt:Date.now()};
    nNewLabels=nFilter&&!nFilter.startsWith("__")?[nFilter]:[];if(await writeNote("n"+sid(),data,true))toast("النوت اتحفظت");else if(!kc.open){if(!movedOn()){kc=d;nNewLabels=data.labels}render()}}   // not saved: open it again as it was
  else render();
  // opened from a client's card and closed on purpose: back to it once saved. A press elsewhere stays where it pressed
  if(done===true&&d.back&&!kc.open&&!kmId&&view==="notes"&&notesMode==="notes")goView(d.back)}
// a new note from a client's card
/* a list has no place for headings and signs, and a text none for ticks: the way back is what was stored */
const kBackTo=n=>{const was=JSON.parse(JSON.stringify({text:n.text||"",items:n.items||null}));return()=>toast(was.items?"تحوّلت إلى نص":"تحوّلت إلى قائمة",async()=>{
  if(kmId===n.id){lwItem("km");await kSave()}
  const now=notes.find(x=>x.id===n.id);if(!now)return;
  /* what was written since, here or on another device, comes along: it is what differs from the list (or the text) that was made */
  const t=textMerge(kItemText(was),kAsText(was),kAsText(now)),to=was.items?{text:"",items:kToItems(t,was.items)}:{text:t,items:null};
  undone(await writeNote(n.id,to));if(kmId!==n.id)return;
  kmD={...kmD,...JSON.parse(JSON.stringify(to))};kmO={...kmO,...to};kmPaint()})};
/* an empty new note is closed, and what the device kept of it before its words were deleted is dropped (42_last_words.js) */
function kcShutEmpty(){if(!kc.open||!kcEmpty())return;lwKeep();kc={...kc,open:false}}
const kcEmpty=()=>!(kc.title.trim()||kc.text.trim()||kc.items.some(i=>i.t.trim()));
function kNewFor(name){kcShutEmpty();goView("notes");nFilter="";render();
  if(kc.open){toast("لديك ملاحظة لم تُحفظ بعد");return}
  kcOpen(false);if(!kc.open)return;kc.client=name;kc.back="clients";render();const f=$("#n-text");if(f)f.focus()}
// the note window: beside the list on a wide screen, the whole screen on a phone
// the three fields of an item in one order: the database gives them back in its own, and that is not a change
const kDraft=n=>({title:n.title||"",text:n.text||"",items:n.items?n.items.map(i=>({id:i.id,t:String(i.t||""),done:!!i.done})):null});
function kMark(){document.querySelectorAll(".kcard[data-nid]").forEach(c=>c.dataset.nid===kmId?c.setAttribute("aria-current","true"):c.removeAttribute("aria-current"))}
function kOpen(id){const n=notes.find(x=>x.id===id);if(!n)return;if(kmId&&kmId!==id)kClose();   // the open one is saved first
  else if(kmId===id){const f=$("#km-text")||$("#km-title");if(f)f.focus();return}   // already open: what was typed stays
  const wasShut=!kmId&&!document.body.classList.contains("k-docked");
  kmId=id;kmD=kDraft(n);kmO=kDraft(n);kmRead=!mdCm&&!n.items&&kHasMd(n.text);kMenu=null;kmPaint();
  $("#kmodal").hidden=false;kMark();kGrow();if(wasShut&&kDocked()&&!kListView)kAfter();   // the list just got narrower
  if(!n.items&&kHasMd(n.text)&&matchMedia("(pointer:coarse)").matches)return;   // a phone: formatted words are read first, the keyboard waits for a touch
  const f=kmRead?null:n.items?document.querySelector('[data-klnew="km"]'):$("#km-text");if(f){f.focus();if(f.setSelectionRange){
    const p=!n.items&&kHasMd(n.text)?0:f.value.length;f.setSelectionRange(p,p);if(p)mdShow(f)}}}   // a formatted note is read from its start
function kEdited(n){const t=n.editedAt||n.createdAt;if(!t)return "";const d=new Date(t),ds=ymd(d);
  return (n.editedAt?"اتعدلت ":"اتعملت ")+(ds===today()?"الساعة "+fmtTime(String(d.getHours()).padStart(2,"0")+":"+String(d.getMinutes()).padStart(2,"0")):fmtShort(ds))}
function kmPaint(){const n=notes.find(x=>x.id===kmId);if(!n||!kmD)return;const at=focusEl(),was=at&&at.closest&&at.closest("#kmodal")?at.dataset:null;
  /* the box in use, by its item and not by its place: another device may have put a row above it */
  const keep=!was?"":at.id?"#"+at.id:was.kid?`[data-kid="${CSS.escape(was.kid)}"]`:was.kli?`[data-kli="${was.kli}"]`:was.klnew?"[data-klnew]":was.labnew?"[data-labnew]":"";
  const lab=was&&was.labnew?at.value:"",list=$("#kmodal .k-list"),top=list?list.scrollTop:0,pos=keep&&!at.md&&typeof at.selectionStart==="number"?[at.selectionStart,at.selectionEnd]:null;kComposing=false;
  document.body.classList.toggle("k-docked",kDocked());const md=!mdCm&&!kmD.items&&kHasMd(kmD.text);
  $("#kmodal").innerHTML=`<div class="kmod" data-c="${esc(n.color||"")}" role="dialog" aria-modal="${!kDocked()}" aria-label="النوت">
    <div class="k-top"><button type="button" class="k-ic k-back" data-kmclose="1" aria-label="رجوع" title="رجوع">${KI.back}</button><input type="text" id="km-title" class="k-title-in" dir="auto" maxlength="120" placeholder="العنوان" value="${esc(kmD.title)}" aria-label="العنوان">${n.resolved?"":kIc(n.pinned?"pinOn":"pin",`data-npin="${esc(n.id)}"`,n.pinned?"شيل التثبيت":"ثبّت",!!n.pinned)}</div>
    ${kmD.items?kListEd("km",kmD.items):md&&kmRead?`<div class="md km-read" dir="auto">${mdToHtml(kmD.text)}</div>`:`<textarea id="km-text" class="k-body-in" dir="auto" maxlength="20000" placeholder="اكتب نوت…" aria-label="النوت">${esc(kmD.text)}</textarea>`}
    ${kClientSel(n.id,n.client)}
    ${n.by==="claude"||nLabelsOf(n).length?`<div class="k-labs">${n.by==="claude"?`<span class="k-by">كلود</span>`:""}${nLabelsOf(n).map(l=>labChip(l,`data-labtog="${esc(n.id)}|${esc(l)}" title="شيل «${esc(l)}»"`)).join("")}</div>`:""}
    <div class="km-meta">${esc(kEdited(n))}${n.area&&AREA[n.area]?` · ${esc(AREA[n.area])}`:""}</div>
    <div class="k-bar">${kTools(n,"km")}${md?`<button type="button" class="k-close" data-kmedit="1">${kmRead?"تعديل":"عرض"}</button>`:""}</div>${kPop(n,"km")}</div>`;
  mdMount();kLinks($("#kmodal .km-read"));kGrow();{const l=$("#kmodal .k-list");if(l)l.scrollTop=top}
  if(!keep)return;let el=document.querySelector("#kmodal "+keep);if(el&&lab)el.value=lab;
  /* its item is gone, or the text became a list: the next letters go in the box of a new item, not nowhere */
  if(!el){el=document.querySelector("#kmodal [data-klnew],#kmodal #km-text");if(el)el.focus();return}
  el.focus();if(pos&&!el.md)el.setSelectionRange(...pos)}
// bare addresses in the formatted view become links (built as elements, never as markup)
function kLinks(box){if(!box)return;const w=document.createTreeWalker(box,NodeFilter.SHOW_TEXT),list=[];while(w.nextNode())if(!w.currentNode.parentElement.closest("a,code"))list.push(w.currentNode);
  list.forEach(t=>{const parts=t.data.split(/(https?:\/\/[^\s<>"']*[^\s<>"'.,;:!?()\[\]{}،؛؟])/);if(parts.length<2)return;t.replaceWith(...parts.map((p,i)=>{if(i%2===0)return p;const a=document.createElement("a");a.href=a.textContent=p;a.target="_blank";a.rel="noopener";return a}))})}
// spaces and empty lines at the end of a text are not words: they are not saved, and what is stored keeps its own
const kTail=s=>s.slice(s.trimEnd().length);
// what was typed since the window opened (not what another device changed meanwhile)
function kChanges(d,o){const ch={};if(d.title.trim()!==o.title.trim())ch.title=d.title.trim();
  if(d.items){const it=d.items.filter(i=>i.t.trim());if(JSON.stringify(it)!==JSON.stringify((o.items||[]).filter(i=>i.t.trim())))ch.items=it}
  else if(d.text.trimEnd()!==o.text.trimEnd())ch.text=d.text.trim()?d.text.trimEnd()+kTail(o.text):"";
  if(Object.keys(ch).length)ch.editedAt=Date.now();return ch}
/* 26 Dec: a note was written whole, so the last of two devices to save erased the words of the other. Now the text goes with the text it was made from and is
   merged line by line, and a list goes as changes by item (38_doc_merge.js). The same item written on both keeps the last one. */
const kIds=l=>l.every(i=>i.id)&&new Set(l.map(i=>i.id)).size===l.length;
function kRowChanges(base,now){
  const old=new Map(base.map(x=>[x.id,x])),left=new Set(now.map(x=>x.id)),out=base.filter(x=>!left.has(x.id)).map(x=>({id:x.id,_del:true}));
  now.forEach((x,i)=>{
    const was=old.get(x.id),_after=i?now[i-1].id:"",o={id:x.id};
    if(!was){out.push({...x,_add:i,_after});return}
    if(!!x.done!==!!was.done)o.done=!!x.done;
    /* new words in an item that another device removed bring it back; a tick does not */
    if(x.t!==was.t)Object.assign(o,{t:x.t,_back:{done:!!x.done},_after});
    if(Object.keys(o).length>1)out.push(o)});
  return out}
// o: the note that the change was made from
function kWrite(id,ch,o){
  if(ch.text!==undefined)return writeNote(id,ch,false,{text:{was:o.text||""}});
  if(!ch.items)return writeNote(id,ch);
  /* a note stored as both (kOne): its lines go into the stored list as they are shown, then what was changed in them, and they leave the text */
  const two=kBoth.get(id),was=o.items||[],d=two?{...ch,text:""}:ch,lines=two?two.lines.map(i=>({...i,_add:1e9})):[];
  if(!kIds(was)||!kIds(ch.items))return writeNote(id,d);   // items without ids of their own cannot be told apart
  return writeNote(id,{...d,items:[...lines,...kRowChanges(was,ch.items)]},false,{items:"rows",...(two?{text:{was:two.text}}:{})})}
/* made a list on one device while another wrote in its text: what is stored has both, and only the list would show. The lines are shown as items, and the
   next save of the list makes them so */
const kBoth=new Map();   // by note: its text as it is stored, and its lines as items
function kOne(x){
  const l=Array.isArray(x.items)&&x.text?kLines(x.text).filter(l=>!x.items.some(i=>String(i.t||"").trim()===l.t)):[];
  if(!l.length){kBoth.delete(x.id);return x}
  /* the id comes from the words, so two devices give a line the same one, wherever it stands */
  const all=new Set(x.items.map(i=>i.id)),text=String(x.text),lines=l.map(({t,done})=>{
    let h=0;for(const c of t)h=(h*31+c.codePointAt(0))>>>0;
    let id="t"+h.toString(36);while(all.has(id))id+="x";
    all.add(id);return {id,t,done}});
  kBoth.set(x.id,{text,lines});x.items=x.items.concat(lines);x.text="";
  return x}
// save, and the window stays
async function kSave(){clearTimeout(kTimer);if(!kmId||!kmD)return;const id=kmId,o=kmO,ch=kChanges(kmD,o),n=notes.find(x=>x.id===id);if(!ch.editedAt||!n)return;
  /* before the store answers: it shows the merged note at once, and kSync then takes in only what is not from here */
  const {editedAt,...sent}=ch,now=kmO={...o,...JSON.parse(JSON.stringify(sent))};
  const before={};Object.keys(ch).forEach(k=>before[k]=n[k]);Object.assign(n,ch);   // whoever reads the note next (copy, task, trash) reads what was typed
  if(!await kWrite(id,ch,o)){Object.assign(n,before);if(kmO===now)kmO=o}}
let kTimer=0;const kLater=()=>{clearTimeout(kTimer);kTimer=setTimeout(kSave,5000)};
document.addEventListener("click",e=>{const b=e.target.closest("[data-nresolve],[data-ndel],[data-kcopy],[data-ntask]");if(b&&kmId&&[b.dataset.nresolve,b.dataset.ndel,b.dataset.kcopy,b.dataset.ntask].includes(kmId)){
    if(b.dataset.ndel===undefined||b.dataset.sure==="1")lwItem("km");   // the first press only asks, on a button that must stay
    kSave()}
  if(b&&kmId&&b.dataset.ntask!==undefined){lwItem("km");kSave();kClose(false)}},true);   // the task window opens over the page, not under the note
// the row changed the note (a tick, a label) or another device did: take it in beside what is typed here. Not into the middle of a word being composed
let kComposing=false;
document.addEventListener("compositionstart",e=>{if(kmId&&e.target.closest("#kmodal"))kComposing=true});
document.addEventListener("compositionend",e=>{if(!kComposing||e.target.closest(".cm-content"))return;   // the editor tells it again, when it has read the word
  kComposing=false;setTimeout(kSync)});   // Firefox gives the box its last letters after this event
const kAsText=d=>d.items?d.items.map(i=>i.t).filter(t=>t.trim()).join("\n"):d.text||"";
const kItemText=d=>d.items?kAsText(d):kLines(d.text).map(i=>i.t).join("\n");   // the same words when the text is made a list, without its signs
// the lines of a text as items; a line that is one of these items already stays that one, with its tick
function kToItems(t,known){
  const left=known.slice();
  return t.split("\n").filter(x=>x.trim()).map(x=>{const i=left.findIndex(y=>y.t.trim()===x.trim());return i<0?{id:"i"+sid(),t:x,done:false}:left.splice(i,1)[0]})}
function kSync(){
  const n=notes.find(x=>x.id===kmId);if(!n||!kmD||kComposing)return;
  const now=kDraft(n),same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);let hit=false;
  if(kmD.title.trim()===kmO.title.trim()&&now.title.trim()!==kmO.title.trim()){kmD.title=kmO.title=now.title;hit=true}
  if(!now.items!==!kmD.items){   // made a list, or a text, on another device: what is typed here goes along
    if(kmD.items)lwItem("km");
    const as=now.items?kItemText:kAsText,t=textMerge(as(kmO),as(kmD),as(now));
    kmD.items=now.items&&kToItems(t,now.items);
    kmD.text=now.items?now.text:t;Object.assign(kmO,{...kDraft(n),title:kmO.title});hit=true
  }else if(now.items&&!same(now.items,kmO.items)){
    const ids=[now,kmD,kmO].every(d=>kIds(d.items));
    if(ids||same(kmD.items,kmO.items)){
      const l=ids?rowsMerge(now.items,kRowChanges(kmO.items,kmD.items)):now.items;
      if(!same(l,kmD.items)){kmD.items=JSON.parse(JSON.stringify(l));hit=true}
      kmO.items=kDraft(n).items}
  }else if(!now.items&&now.text!==kmO.text){
    const v=textMerge(kmO.text,kmD.text,now.text),ta=$("#km-text");kmO.text=now.text;
    if(v!==kmD.text){kmD.text=v;if(ta){boxTake(ta,v);kGrow()}else hit=true}}
  const sel=$("#kmodal select[data-kclient]");if(sel&&sel.value!==cname(n.client))hit=true;
  if(hit)kmPaint()}
// over another page than the notes, every redraw looks: the note may have changed or gone on another device
function kFollow(){if(!kmId||view==="notes")return;if(notes.some(n=>n.id===kmId))kSync();else kClose(false)}
document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="hidden"){lwItem("km");kSave()}});
async function kClose(save=true){if(!kmId)return;if(save)lwItem("km");const id=kmId,d=kmD,o=kmO;kmId="";kmD=null;kMenu=null;$("#kmodal").hidden=true;$("#kmodal").innerHTML="";document.body.classList.remove("k-docked");kMark();
  const n=notes.find(x=>x.id===id);if(!save||!n){render();return}
  const ch=kChanges(d,o);
  if(ch.editedAt){if(!await kWrite(id,ch,o)&&!movedOn()&&kmId!==id&&(view==="clients"||view==="notes"&&notesMode==="notes")){kOpen(id);if(kmId===id){kmD=d;kmO=o;kmRead=false;kmPaint()}return}}else render();   // not saved: the window opens again with what was typed
  const c=document.querySelector(`.kcard[data-nid="${CSS.escape(id)}"],[data-clnote="${CSS.escape(id)}"]`);if(c&&!kmId)c.focus()}
addEventListener("resize",()=>{if(kmId)document.body.classList.toggle("k-docked",kDocked())});
// list editing (composer or window)
const kOf=s=>s==="kc"?kc:kmD;   // its «add» is what is typed in the box of a new item
const kItems=s=>(kOf(s)||{}).items;
const kRepaint=s=>s==="kc"?kRender():(kLater(),kmPaint());
function kItemFocus(s,i){const el=document.querySelector(`[data-kli="${s}|${i}"]`);if(el){el.focus();el.setSelectionRange(el.value.length,el.value.length)}}
document.addEventListener("input",e=>{const el=e.target;
  if(el.id==="k-q"){kQ=el.value;const box=$("#k-res");if(box){box.innerHTML=kResults();kAfter()}return}
  if(el.id==="kc-title")kc.title=el.value;else if(el.id==="n-text"&&kc.open){kc.text=el.value;kGrow()}
  else if(el.id==="km-title"&&kmD){kmD.title=el.value;kLater()}else if(el.id==="km-text"&&kmD){kmD.text=el.value;kLater();kGrow()}
  else if(el.dataset&&el.dataset.kli){const [s,i]=el.dataset.kli.split("|");const it=kItems(s);if(it&&it[+i]){it[+i].t=el.value;if(s==="km")kLater()}}
  else if(el.dataset&&el.dataset.klnew){const d=kOf(el.dataset.klnew);if(d)d.add=el.value}});
document.addEventListener("keydown",e=>{const el=e.target;if(!el.dataset)return;
  if(el.dataset.klnew&&e.key==="Enter"){e.preventDefault();const s=el.dataset.klnew,it=kItems(s);if(!it||!el.value.trim())return;it.push({id:"i"+sid(),t:el.value.trim(),done:false});kOf(s).add="";kRepaint(s);const n=document.querySelector(`[data-klnew="${s}"]`);if(n)n.focus();return}
  if(el.dataset.kli){const [s,i]=el.dataset.kli.split("|"),it=kItems(s);if(!it)return;
    if(e.key==="Enter"){e.preventDefault();it.splice(+i+1,0,{id:"i"+sid(),t:"",done:false});kRepaint(s);kItemFocus(s,+i+1);return}
    if(e.key==="Backspace"&&!el.value){e.preventDefault();it.splice(+i,1);kRepaint(s);if(+i>0)kItemFocus(s,+i-1);else{const n=document.querySelector(`[data-klnew="${s}"]`);if(n)n.focus()}return}}
  if((e.key==="Enter")&&(e.ctrlKey||e.metaKey)&&(el.closest&&(el.closest("#kc")||el.closest("#kmodal")))){e.preventDefault();el.closest("#kc")?kcClose(true):kClose()}});
document.addEventListener("keydown",e=>{if(e.key!=="Escape")return;
  if(kDocked()&&["#overlay","#search-ov","#klab","#paper-ov","#cap-back","#ct-ov"].some(s=>$(s)&&!$(s).hidden))return;   // a window over the page closes first
  if(e.target.id==="k-q"&&kQ){e.preventDefault();e.stopPropagation();kQ=e.target.value="";$("#k-res").innerHTML=kResults();kAfter();return}
  if(kMenu){e.preventDefault();e.stopPropagation();const s=kMenu.scope;kMenu=null;s==="km"?kmPaint():kRender();return}
  if(kmId){e.preventDefault();e.stopPropagation();kClose();return}
  if(kc.open&&document.activeElement&&document.activeElement.closest&&document.activeElement.closest("#kc")){e.preventDefault();e.stopPropagation();kcClose(true)}},true);
// clicks
document.addEventListener("pointerdown",e=>{if(kc.open&&!e.target.closest("#kmodal")&&!e.target.closest("#kc")&&!e.target.closest(".k-pop")&&!e.target.closest(".toast,#toast")&&$("#kc"))kcClose()},true);
document.addEventListener("click",async e=>{const t=e.target;
  if(t.id==="kmodal"){kClose();return}
  if(kmId&&kmD&&(t.closest("[data-kmedit]")||(t.closest(".km-read")&&!t.closest("a")&&!String(getSelection())))){e.preventDefault();kmRead=!$("#kmodal .km-read");kmPaint();if(!kmRead){const f=$("#km-text");if(f)f.focus()}return}
  if(t.closest(".km-read a.wl")){e.preventDefault();return}
  const ko=t.closest("[data-kcopen]");if(ko){kcOpen(ko.dataset.kcopen==="list");return}
  if(t.closest("[data-kcclose]")){kcClose(true);return}
  if(t.closest("[data-kmclose]")){kClose();return}
  if(t.closest("[data-kcpin]")){kc.pinned=!kc.pinned;kRender();return}
  if(t.closest("[data-kclist]")){lwItem("kc");kc.list=!kc.list;if(kc.list){kc.items=kLines(kc.text);kc.text=""}else{kc.text=kc.items.map(i=>i.t).join("\n");kc.items=[]}kRender();return}
  const m=t.closest("[data-kmenu]");if(m){const [kind,id,scope]=m.dataset.kmenu.split("|");kMenu=kMenu&&kMenu.kind===kind&&kMenu.id===id&&kMenu.scope===scope?null:{kind,id,scope};scope==="km"?kmPaint():kRender();
    const f=document.querySelector(`.k-pop [data-labnew]`);if(f&&kind==="label")f.focus();return}
  const sw=t.closest("[data-kcolor]");if(sw){const [id,c]=sw.dataset.kcolor.split("|");if(id==="kc"){kc.color=c;kRender();return}await writeNote(id,{color:c});kmId?kmPaint():null;return}
  const cp=t.closest("[data-kcopy]");if(cp){const n=notes.find(x=>x.id===cp.dataset.kcopy);if(!n)return;const {id,edits,...d}=n;kMenu=null;
    if(!await writeNote("n"+sid(),{...JSON.parse(JSON.stringify(d)),order:kOrd(n)-1,pinned:false,createdAt:Date.now(),editedAt:null,d:today()},true))return;if(kmId)kClose();toast("اتعملت نسخة");return}
  const tg=t.closest("[data-ktoggle]");if(tg){const id=tg.dataset.ktoggle,n=notes.find(x=>x.id===id);if(!n)return;kMenu=null;
    /* a text that becomes a list: words that another device added to it meanwhile stay (kOne) */
    if(kmId===id&&kmD){lwItem("km");const back=kBackTo({id,text:kmD.text,items:kmD.items}),how=kmD.items?undefined:{text:{was:kmO.text}};if(kmD.items){kmD.text=kmD.items.map(i=>i.t).join("\n");kmD.items=null}else{kmD.items=kLines(kmD.text);kmD.text=""}
      const ch={...kChanges(kmD,kmO),...(kmD.items?{items:kmD.items,text:""}:{items:null,text:kmD.text})};const o=kmO,now=kmO=JSON.parse(JSON.stringify(kmD));kmRead=false;if(await writeNote(id,ch,false,how))back();else if(kmO===now)kmO=o;kmPaint();return}
    const back=kBackTo(n);if(await writeNote(id,n.items?{items:null,text:n.items.map(i=>i.t).join("\n")}:{items:kLines(n.text),text:""},false,n.items?undefined:{text:{was:n.text||""}}))back();return}
  const ck=t.closest("[data-kcheck]");if(ck){const [id,iid]=ck.dataset.kcheck.split("|"),n=notes.find(x=>x.id===id);if(!n||!n.items)return;
    const done=!(n.items.find(i=>i.id===iid)||{}).done;
    if(kmId===id&&kmD&&kmD.items){[kmD.items,kmO.items].forEach(l=>(l||[]).forEach(i=>{if(i.id===iid)i.done=done}));kmPaint()}
    await kWrite(id,{items:n.items.map(i=>i.id===iid?{...i,done}:i)},n);return}
  const cb=t.closest("[data-klcb]");if(cb){const [s,i]=cb.dataset.klcb.split("|"),it=kItems(s);if(it&&it[+i]){it[+i].done=!it[+i].done;kRepaint(s)}return}
  const kx=t.closest("[data-klx]");if(kx){const [s,i]=kx.dataset.klx.split("|"),it=kItems(s);if(it){it.splice(+i,1);kRepaint(s)}return}
  const card=t.closest(".kcard");if(card&&!t.closest("button,a,input,select,label,.k-pop")){kOpen(card.dataset.nid);return}
  if(kMenu&&!t.closest(".k-pop")){const s=kMenu.scope;kMenu=null;s==="km"?kmPaint():kRender()}});
document.addEventListener("keydown",e=>{const c=e.target;if(c.classList&&c.classList.contains("kcard")&&(e.key==="Enter"||e.key===" ")){e.preventDefault();kOpen(c.dataset.nid)}});
document.addEventListener("change",async e=>{const el=e.target;if(!el.dataset||el.dataset.kclient===undefined)return;const id=el.dataset.kclient;
  if(id==="kc"){kc.client=el.value;return}
  const n=notes.find(x=>x.id===id);if(!n)return;const was=n.client||"";n.client=el.value;if(!await writeNote(id,{client:el.value})){n.client=was;if(kmId===id)kmPaint()}});
document.addEventListener("change",async e=>{const el=e.target;if(!el.dataset||el.dataset.karea===undefined)return;const id=el.dataset.karea;
  if(id==="kc"){kc.area=el.value;return}await writeNote(id,{area:el.value});if(kmId===id)kmPaint()});
// labels in the composer and the window repaint them in place
document.addEventListener("click",async e=>{const t=e.target.closest("[data-labtog]");if(!t||!t.closest("#kmodal"))return;e.stopPropagation();
  const s=t.dataset.labtog,i=s.indexOf("|"),id=s.slice(0,i),l=s.slice(i+1),n=notes.find(x=>x.id===id);if(!n)return;const cur=nLabelsOf(n);
  await writeNote(id,{labels:cur.includes(l)?cur.filter(x=>x!==l):[...cur,l]});kmPaint()},true);
document.addEventListener("keydown",async e=>{const el=e.target;if(!el.dataset||!el.dataset.labnew||e.key!=="Enter"||!el.closest("#kmodal"))return;e.preventDefault();e.stopPropagation();
  const l=el.value.trim().replace(/\s+/g," ").slice(0,24),n=notes.find(x=>x.id===el.dataset.labnew);if(!l||!n)return;const cur=nLabelsOf(n);el.value="";
  if(!cur.includes(l))await writeNote(n.id,{labels:[...cur,l]});kmPaint();const f=document.querySelector('#kmodal [data-labnew]');if(f)f.focus()},true);
let kLabStore=[],kListView=true;try{kListView=localStorage.getItem("keepList")!=="0"}catch(_){}
KI.back='<svg viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></svg>';
KI.trash='<svg viewBox="0 0 24 24"><path d="M5 7h14M10 4h4M7 7l1 13h8l1-13M10.5 11v6M13.5 11v6"/></svg>';
KI.edit='<svg viewBox="0 0 24 24"><path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13.5 6.5 4 4"/></svg>';
KI.grid='<svg viewBox="0 0 24 24"><rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/></svg>';
KI.rows='<svg viewBox="0 0 24 24"><rect x="4" y="4.5" width="16" height="6" rx="1.5"/><rect x="4" y="13.5" width="16" height="6" rx="1.5"/></svg>';
KI.restore='<svg viewBox="0 0 24 24"><path d="M4 12a8 8 0 1 0 2.5-5.8"/><path d="M4 4v4.5h4.5"/></svg>';
async function saveLabStore(list){kLabStore=list;try{await db.collection("config").doc("notelabels").set({list})}catch(_){toast("ماتحفظش، جرّب تاني")}}
function knav(){const labs=allLabels(),it=(v,ic,name)=>`<button type="button" class="kn-it" data-labfilter="${esc(v)}" ${nFilter===v?'aria-current="page"':""}>${KI[ic]}<span>${esc(name)}</span></button>`;
  return `<nav class="knav" aria-label="النوتس والتصنيفات">${it("","bulb","النوتس")}${labs.map(l=>it(l,"label",l)).join("")}
    <button type="button" class="kn-it" data-klabels="1">${KI.edit}<span>عدّل التصنيفات</span></button>${it("__arch","arch","الأرشيف")}${it("__trash","trash","المحذوفات")}</nav>`}
function kTrashView(){const list=trash.filter(x=>x.kind==="note").sort((a,b)=>(b.deletedAt||0)-(a.deletedAt||0));
  return `<div class="k-trash-h"><span>النوتس اللي في المحذوفات بتتمسح لوحدها بعد أسبوع.</span>${list.length?`<button type="button" class="k-close" data-ktrashall="1">فضّي المحذوفات</button>`:""}</div>`+
    (list.length?`<div class="kgrid${kListView?" klist":""}" data-kgrid="trash">${list.map(x=>{const n=x.data||{};return `<article class="kcard ktr" data-tid="${esc(x.id)}" data-c="${esc(n.color||"")}">
      ${n.title?`<div class="k-title" dir="auto">${esc(n.title)}</div>`:""}<div class="k-text">${esc(n.items?n.items.map(i=>(i.done?"☑ ":"☐ ")+i.t).join("\n"):kPreview(n.text))}</div>
      <div class="k-tools">${kIc("restore",`data-krestore="${esc(x.id)}"`,"رجّعها")}${kIc("trash",`data-ktrashdel="${esc(x.id)}"`,"امسحها خالص")}</div></article>`}).join("")}</div>`
      :`<div class="k-emptyp">${KI.trash}<p>مفيش نوتس في المحذوفات</p></div>`)}
function kLabelsWin(){const labs=allLabels();
  $("#klab").innerHTML=`<div class="kmod klab" role="dialog" aria-modal="true" aria-label="عدّل التصنيفات"><div class="k-pop-h klab-h">عدّل التصنيفات</div>
    <div class="klab-row">${KI.label}<input type="text" id="klab-new" maxlength="24" placeholder="اعمل تصنيف جديد" aria-label="تصنيف جديد"><button type="button" class="k-ic" data-klabadd="1" aria-label="اعمله" title="اعمله">${KI.check}</button></div>
    ${labs.map((l,i)=>`<div class="klab-row">${kIc("trash",`data-klabdel="${esc(l)}"`,"امسح «"+l+"»")}<input type="text" value="${esc(l)}" data-klabren="${esc(l)}" maxlength="24" aria-label="اسم التصنيف"><span class="klab-n">${notes.filter(n=>nLabelsOf(n).includes(l)).length||""}</span></div>`).join("")}
    <div class="k-bar"><span></span><button type="button" class="k-close" data-klabclose="1">تمام</button></div></div>`;
  $("#klab").hidden=false}
async function kRenameLabel(from,to){to=to.trim().replace(/\s+/g," ").slice(0,24);if(!to||to===from)return;
  for(const n of notes.filter(x=>nLabelsOf(x).includes(from))){const ls=nLabelsOf(n).map(l=>l===from?to:l);await writeNote(n.id,{labels:[...new Set(ls)]})}
  await saveLabStore([...new Set(kLabStore.map(l=>l===from?to:l).concat(kLabStore.includes(from)?[]:[to]))]);if(nFilter===from)nFilter=to}
async function kDeleteLabel(l){for(const n of notes.filter(x=>nLabelsOf(x).includes(l)))await writeNote(n.id,{labels:nLabelsOf(n).filter(x=>x!==l)});
  await saveLabStore(kLabStore.filter(x=>x!==l));if(nFilter===l)nFilter=""}
document.addEventListener("click",async e=>{const t=e.target;
  if(t.closest("[data-klabels]")){kLabelsWin();const f=$("#klab-new");if(f)f.focus();return}
  if(t.closest("[data-klabclose]")||t.id==="klab"){$("#klab").hidden=true;render();return}
  if(t.closest("[data-klabadd]")){const v=$("#klab-new").value.trim().replace(/\s+/g," ").slice(0,24);if(v&&!allLabels().includes(v))await saveLabStore([...kLabStore,v]);kLabelsWin();$("#klab-new").focus();return}
  const d=t.closest("[data-klabdel]");if(d){if(d.dataset.sure!=="1"){d.dataset.sure="1";d.classList.add("sure");d.title=d.ariaLabel="دوس تاني عشان تمسحه";setTimeout(()=>{d.dataset.sure="";d.classList.remove("sure")},2500);return}
    await kDeleteLabel(d.dataset.klabdel);kLabelsWin();toast("التصنيف اتمسح");return}
  const kr=t.closest("[data-krestore]");if(kr){await restoreTrash(kr.dataset.krestore);return}
  if(t.closest("[data-kfind]")){kFind=!(kFind||kQ);if(!kFind)kQ="";render();const f=kFind?$("#k-q"):document.querySelector("[data-kfind]");if(f)f.focus();return}
  if(t.closest("[data-klayout]")){kListView=!kListView;try{localStorage.setItem("keepList",kListView?"1":"0")}catch(_){}render();return}
  const td=t.closest("[data-ktrashdel]");if(td){if(td.dataset.sure!=="1"){td.dataset.sure="1";td.classList.add("sure");td.title="دوس تاني عشان تتمسح خالص";setTimeout(()=>{td.dataset.sure="";td.classList.remove("sure")},2500);return}
    try{await trashCol.doc(td.dataset.ktrashdel).delete();toast("اتمسحت خالص")}catch(_){toast("ماتمسحتش")}return}
  const ta=t.closest("[data-ktrashall]");if(ta){if(ta.dataset.sure!=="1"){ta.dataset.sure="1";ta.textContent="متأكد؟ هتتمسح كلها خالص";setTimeout(()=>{ta.dataset.sure="";ta.textContent="فضّي المحذوفات"},3000);return}
    for(const x of trash.filter(y=>y.kind==="note")){try{await trashCol.doc(x.id).delete()}catch(_){}}toast("المحذوفات اتفضّت");return}});
document.addEventListener("keydown",async e=>{const el=e.target;
  if(el.id==="klab-new"&&e.key==="Enter"){e.preventDefault();$("[data-klabadd]").click();return}
  if(e.key==="Escape"&&!$("#klab").hidden){e.preventDefault();e.stopPropagation();$("#klab").hidden=true;render()}},true);
document.addEventListener("change",async e=>{const el=e.target;if(!el.dataset||el.dataset.klabren===undefined)return;await kRenameLabel(el.dataset.klabren,el.value);kLabelsWin()});
