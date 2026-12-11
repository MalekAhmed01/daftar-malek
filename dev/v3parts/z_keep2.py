# 25 Oct, round two of the Keep copy (Malek: «عايزك تعمل reverse engineer لجوجل كيب… بنفس الديزاين بنفس كل حاجة»).
# - On the computer the notes page is wider and has Keep's list on the side: النوتس، each label، «عدّل التصنيفات»، الأرشيف، المحذوفات,
#   the chosen one in Keep's yellow pill. On the phone the same items stay as the chip row on top.
# - «عدّل التصنيفات»: a window like Keep's: make a label (it stays even with no notes, in config/notelabels), rename one
#   (every note with it follows), delete one (it comes off every note).
# - «المحذوفات»: the deleted notes (from the notebook's trash, kept a week) with «رجّعها» and «امسحها خالص», and «فضّي المحذوفات».
# - Grid or list, like Keep's switch (remembered in this browser). Cards with no colour sit on the page colour, like Keep.

before_section(r"""let kLabStore=[],kListView=false;try{kListView=localStorage.getItem("keepList")==="1"}catch(_){}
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
    (list.length?`<div class="kgrid${kListView?" klist":""}" data-kgrid="trash">${list.map(x=>{const n=x.data||{};return `<article class="kcard ktr" data-tid="${x.id}" data-c="${esc(n.color||"")}">
      ${n.title?`<div class="k-title">${esc(n.title)}</div>`:""}<div class="k-text">${esc(n.items?n.items.map(i=>(i.done?"☑ ":"☐ ")+i.t).join("\n"):(n.text||""))}</div>
      <div class="k-tools">${kIc("restore",`data-krestore="${x.id}"`,"رجّعها")}${kIc("trash",`data-ktrashdel="${x.id}"`,"امسحها خالص")}</div></article>`}).join("")}</div>`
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
  if(t.closest("[data-klayout]")){kListView=!kListView;try{localStorage.setItem("keepList",kListView?"1":"0")}catch(_){}render();return}
  const td=t.closest("[data-ktrashdel]");if(td){if(td.dataset.sure!=="1"){td.dataset.sure="1";td.classList.add("sure");td.title="دوس تاني عشان تتمسح خالص";setTimeout(()=>{td.dataset.sure="";td.classList.remove("sure")},2500);return}
    try{await trashCol.doc(td.dataset.ktrashdel).delete();toast("اتمسحت خالص")}catch(_){toast("ماتمسحتش")}return}
  const ta=t.closest("[data-ktrashall]");if(ta){if(ta.dataset.sure!=="1"){ta.dataset.sure="1";ta.textContent="متأكد؟ هتتمسح كلها خالص";setTimeout(()=>{ta.dataset.sure="";ta.textContent="فضّي المحذوفات"},3000);return}
    for(const x of trash.filter(y=>y.kind==="note")){try{await trashCol.doc(x.id).delete()}catch(_){}}toast("المحذوفات اتفضّت");return}});
document.addEventListener("keydown",async e=>{const el=e.target;
  if(el.id==="klab-new"&&e.key==="Enter"){e.preventDefault();$("[data-klabadd]").click();return}
  if(e.key==="Escape"&&!$("#klab").hidden){e.preventDefault();e.stopPropagation();$("#klab").hidden=true;render()}},true);
document.addEventListener("change",async e=>{const el=e.target;if(!el.dataset||el.dataset.klabren===undefined)return;await kRenameLabel(el.dataset.klabren,el.value);kLabelsWin()});""")

# labels made in «عدّل التصنيفات» exist even before a note has them
rep('''function allLabels(){const c={};notes.forEach(n=>nLabelsOf(n).forEach(l=>c[l]=(c[l]||0)+1));''',
    '''function allLabels(){const c={};notes.forEach(n=>nLabelsOf(n).forEach(l=>c[l]=(c[l]||0)+1));kLabStore.forEach(l=>{if(!(l in c))c[l]=0});''')
rep('''  db.doc("config/team").onSnapshot(''', '''  db.doc("config/notelabels").onSnapshot(d=>{const l=d.exists&&d.data().list;kLabStore=Array.isArray(l)?l.filter(x=>typeof x==="string"&&x):[];if(view==="notes"&&$("#klab").hidden)render()},()=>{});
  db.doc("config/team").onSnapshot(''')
rep('''<div class="overlay" id="kmodal" hidden></div>''', '''<div class="overlay" id="kmodal" hidden></div>
<div class="overlay" id="klab" hidden></div>''')

# the page: Keep's side list + the trash + grid/list
rep('''function notesView3(){if(kmId&&!notes.find(n=>n.id===kmId))setTimeout(()=>kClose(false));const labs=allLabels();if(nFilter&&!["__none","__arch"].includes(nFilter)&&!labs.includes(nFilter))nFilter="";''',
    '''function notesView3(){document.body.classList.add("v-keep");return `<div class="kwrap">${knav()}<div class="kmain">${notesView3in()}</div></div>`}
function notesView3in(){if(kmId&&!notes.find(n=>n.id===kmId))setTimeout(()=>kClose(false));const labs=allLabels();if(nFilter&&!["__none","__arch","__trash"].includes(nFilter)&&!labs.includes(nFilter))nFilter="";''')
rep('''  const grid=(key,arr)=>`<div class="kgrid" data-kgrid="${key}">${arr.map(noteCard3).join("")}</div>`;''',
    '''  const grid=(key,arr)=>`<div class="kgrid${kListView?" klist":""}" data-kgrid="${key}">${arr.map(noteCard3).join("")}</div>`;''')
rep('''${labs.length?chip("__none","label","من غير تصنيف"):""}${chip("__arch","arch","الأرشيف",nArch)}</div>`;''',
    '''${labs.length?chip("__none","label","من غير تصنيف"):""}${chip("__arch","arch","الأرشيف",nArch)}${chip("__trash","trash","المحذوفات")}<button type="button" class="kb-chip" data-klabels="1">${KI.edit}<span>عدّل التصنيفات</span></button></div>`;
  const viewBtn=`<div class="k-viewrow">${kIc(kListView?"grid":"rows",`data-klayout="1"`,kListView?"عرض الشبكة":"عرض اللستة")}</div>`;
  if(nFilter==="__trash")return bar+viewBtn+kTrashView();''')
rep('''  return `<div class="kpage">${bar}${arch?"":kComposer()}''', '''  return `<div class="kpage">${bar}${viewBtn}${arch?"":kComposer()}''')
rep('''  const w=g.clientWidth,n=w<600?2:Math.max(1,Math.floor((w+16)/256));''', '''  const w=g.clientWidth,n=kListView?1:w<600?2:Math.max(1,Math.floor((w+16)/256));''')
rep('''function goView(k){if(k==="more"){openSide();return}closeSide();expanded.clear();''', '''function goView(k){if(k==="more"){openSide();return}closeSide();expanded.clear();document.body.classList.remove("v-keep");''')

css(r"""/* Keep round two */
body .kcard:not([data-c]),body .kcard[data-c=""]{background:var(--paper)}
body .kwrap{display:block}
body .knav{display:none}
body .k-viewrow{display:flex;justify-content:flex-end;margin:-6px 0 -18px}
body .kgrid.klist{max-width:600px;margin:0 auto;width:100%}
body .k-trash-h{display:flex;align-items:center;justify-content:center;gap:16px;flex-wrap:wrap;font-style:italic;color:var(--muted);font-size:14.5px;padding:10px 0 18px}
body .k-trash-h .k-close{font-style:normal;color:var(--accent)}
body .k-ic.sure{color:var(--red,#c5221f);background:color-mix(in srgb,var(--red,#c5221f) 12%,transparent)}
body .ktr .k-tools{opacity:1}
body #klab{align-items:flex-start;padding-top:16vh}
body .kmod.klab{width:min(300px,92vw);gap:2px;padding:14px 12px 6px}
body .klab-h{font-size:16px;padding:2px 4px 8px}
body .klab-row{display:flex;align-items:center;gap:6px;padding:2px 0}
body .klab-row>svg{width:18px;height:18px;flex:none;margin:0 8px;fill:none;stroke:currentColor;stroke-width:1.7;color:var(--muted)}
body .klab-row input{all:unset;flex:1;min-width:0;font:inherit;font-size:14.5px;padding:6px 2px;border-bottom:1px solid transparent}
body .klab-row input:focus{border-bottom-color:var(--line)}
body .klab-n{font-size:12px;color:var(--muted);min-width:1.5em;text-align:center}
@media (min-width:960px){
  body.v-keep .maincol{max-width:1180px}
  body.v-keep .wrap{grid-template-columns:minmax(284px,.55fr) minmax(0,1180px) minmax(0,.45fr)!important}
  body.v-keep.side-rail .wrap{grid-template-columns:minmax(100px,.55fr) minmax(0,1180px) minmax(0,.45fr)!important}
  body .kwrap{display:grid;grid-template-columns:230px minmax(0,1fr);gap:20px;align-items:start}
  body .knav{display:flex;flex-direction:column;position:sticky;top:12px;padding:4px 0}
  body .kpage>.kbar{display:none}
  body .kn-it{all:unset;box-sizing:border-box;cursor:pointer;display:flex;align-items:center;gap:20px;height:48px;padding:0 22px 0 12px;border-radius:25px 0 0 25px;font-size:14.5px;font-weight:600;color:var(--ink);margin-inline-start:-8px}
  body .kn-it svg{width:22px;height:22px;flex:none;fill:none;stroke:currentColor;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round;color:color-mix(in srgb,var(--ink) 70%,transparent)}
  body .kn-it span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  body .kn-it:hover{background:color-mix(in srgb,var(--ink) 6%,transparent)}
  body .kn-it[aria-current="page"]{background:#feefc3}
  body .kn-it:focus-visible{box-shadow:inset 0 0 0 2px var(--accent)}
}
@media (min-width:960px) and (prefers-color-scheme:dark){:root:not([data-theme="light"]) body .kn-it[aria-current="page"]{background:#41331c}}
@media (min-width:960px){:root[data-theme="dark"] body .kn-it[aria-current="page"]{background:#41331c}}""")
