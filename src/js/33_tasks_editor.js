
async function writeProj(id,data,isNew){
  if(!projCol){toast("الحفظ مش متاح هنا");return}
  try{ isNew?await projCol.doc(id).set(data):await projCol.doc(id).update(data) }
  catch(e){toast("ماتحفظش، جرّب تاني")}
}
async function setStep(pid,stepId,doneVal){
  const p=projects.find(x=>x.id===pid);if(!p)return;
  const steps=(p.steps||[]).map(s=>s.id===stepId?{...s,done:doneVal,doneDate:doneVal?today():null}:{...s});
  await writeProj(pid,{steps,updatedAt:Date.now()});
}

document.addEventListener("submit",async e=>{
  const f=e.target;
  if(f.dataset&&f.dataset.addsub){e.preventDefault();const inp=f.querySelector("input");const title=inp.value.trim();if(!title)return;
    const p=tasks.find(x=>x.id===f.dataset.addsub);if(!p||p.parentId||p.course||p.book||p.repeat||p.repeatOf)return;inp.value="";
    const id="t"+sid(),was=undoOf(p.id);await write(id,{title,area:p.area,kind:p.kind||"",pri:p.pri||"blue",client:p.client||"",stage:"",due:"",notes:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,parentId:p.id},true);
    if(p.status==="done"){await applyDone(p,false);toast("التاسك الأساسي رجع مفتوح",undoAdd(id,was()),id)}
    render();return}
});

/* one tick in a day's routine or prayers: only that item is written, so another device's ticks that day stay (unticked = false) */
async function rtToggle(d,id){
  const cur=(routineDays[d]||{}).done||{},on=!cur[id];routineDays[d]={d,done:{...cur,[id]:on}};
  await routCol.doc(d).patch({done:{[id]:on}},{done:"map"},{d,done:{}})}
async function toggleRoutine(id){
  if(!routCol){toast("الحفظ مش متاح هنا");return}
  try{await rtToggle(today(),id)}catch(e){toast("ماتحفظش، جرّب تاني")}
}
/* true = saved. Say «اتحفظت» only then (#92) */
/* how: data is a change to be merged with what is stored (38_doc_merge.js); a note deleted elsewhere is not made again */
async function writeNote(id,data,isNew,how){
  if(!notesCol){toast("الحفظ مش متاح هنا، والنوت ما اتحفظتش");return false}
  try{const r=notesCol.doc(id);await(isNew?r.set(data):how?r.patch(data,how,null):r.update(data));return true}catch(e){toast("ماتحفظش، جرّب تاني");return false}
}
document.addEventListener("click",async e=>{
  const r=e.target.closest("[data-rt]");if(r){toggleRoutine(r.dataset.rt);return}
  const g=e.target.closest("[data-goto]");if(g){goView(g.dataset.goto);return}
  const nr=e.target.closest("[data-nresolve]");if(nr){const id=nr.dataset.nresolve;if(!await writeNote(id,{resolved:true,resolvedAt:Date.now()}))return;if(kmId===id)kClose(false);toast("اتأرشفت",()=>writeNote(id,{resolved:false,resolvedAt:null}));return}
  const nd=e.target.closest("[data-ndel]");if(nd){if(nd.dataset.sure!=="1"){nd.dataset.sure="1";nd.textContent="متأكد؟";setTimeout(()=>{nd.dataset.sure="";nd.textContent="امسح"},2500);return}
    await toTrash("note",notes.find(x=>x.id===nd.dataset.ndel),[]);
    try{await notesCol.doc(nd.dataset.ndel).delete();if(kmId===nd.dataset.ndel)kClose(false);toast("اتمسحت، تقدر ترجّعها من الإعدادات لمدة أسبوع")}catch(_){toast("ماتمسحش")}}
});
function renderChips(){
  $("#chips").innerHTML=`<button class="chip" data-area="" aria-pressed="${!areaFilter}">الكل</button>`+AREAS.map(([k,n])=>`<button class="chip" data-area="${esc(k)}" aria-pressed="${areaFilter===k}">${esc(n)}</button>`).join("")+
    `<button class="chip" data-noday="1" aria-pressed="${ndNoDay}">بدون يوم</button>`;
}

async function writeRaw(id,data,isNew){
  if(!col){toast("الحفظ مش متاح هنا");return false}
  const patch=()=>{const t=tasks.find(x=>x.id===id);if(t)Object.assign(t,data);else if(isNew)tasks.push({id,...data});return true};
  try{ isNew?await col.doc(id).set(data):await col.doc(id).update(data);return patch() }
  catch(e){ if(e&&e.code==="unavailable"){await new Promise(r=>setTimeout(r,600+Math.random()*600));try{isNew?await col.doc(id).set(data):await col.doc(id).update(data);return patch()}catch(e2){}}
    toast(e&&e.code==="quota_exceeded"?"المساحة اتملت، امسح تسكات قديمة":"ماتحفظش، جرّب تاني");return false }
}
const doneFields=d=>d?{status:"done",doneAt:Date.now(),doneDate:today()}:{status:"open",doneAt:null,doneDate:null,dropped:false,droppedDate:null};
async function applyDone(t,done,extra={}){
  if(!await write(t.id,{...doneFields(done),...extra}))return false;
  if(t.projectId&&t.stepId)await setStep(t.projectId,t.stepId,done);
  if(done&&t.noteId&&notes.some(n=>n.id===t.noteId))await writeNote(t.noteId,{resolved:true,resolvedAt:Date.now()});
  if(done&&t.videoId)ctOnTaskDone(t);
  return true;
}
async function syncParent(pid){
  const p=tasks.find(x=>x.id===pid);if(!p||p.course||p.book)return true;
  const subs=subsOf(pid);if(!subs.length)return true;
  const all=subs.every(s=>s.status==="done");let ok=true;
  if(all&&p.status!=="done"){ok=await applyDone(p,true);if(ok)toast(`كل الفرعيين خلصوا، فاتقفل «${clip(p.title,30)}»`)}
  else if(!all&&p.status==="done"){ok=await applyDone(p,false);if(ok)toast("التاسك الأساسي رجع مفتوح")}
  render();return ok;
}
const repPress=new Set();   // pressed a moment ago: the tick's animation runs before anything is saved
const repBusy=new Set();   // a repeating task being finished: a second press meanwhile must not make a second copy
async function toggleTask(t){t=tasks.find(x=>x.id===t.id)||t;   // as it is now: the caller may have waited since it looked
  if(t.repeat&&t.status!=="done"){if(repBusy.has(t.id))return;if(t.lastDone===today()){toast("مسجّل أنه تم اليوم");render();return false}repBusy.add(t.id);try{await repDone(t)}finally{repBusy.delete(t.id)}return}
  return toggleOne(t)}
async function repDone(t){const {id,repeat,lastDone,skip,...rest}=t;
  // one copy a day by its name: the same task finished on two devices with no network is still one
  if(await write("tr-"+t.id+"-"+today(),{...rest,planDate:"",status:"done",doneDate:today(),doneAt:Date.now(),repeatOf:t.id},true)===false)return;
  await write(t.id,{lastDone:today(),planDate:""});toast(`خلص النهارده، وراجع ${repText(t.repeat)}`);render()}
async function toggleOne(t){
  if(t.repeatOf&&t.status==="done"){const tpl=tasks.find(x=>x.id===t.repeatOf);
    try{await col.doc(t.id).delete();tasks=tasks.filter(x=>x.id!==t.id)}catch(_){toast("مارجعش");return}
    if(tpl&&tpl.lastDone===t.doneDate)await write(tpl.id,{lastDone:""});render();return}
  const done=t.status!=="done";
  if(done&&!t.parentId&&subsOf(t.id).some(s=>s.status!=="done")){openResolve(t.id);return}
  await applyDone(t,done,done?{}:{closeNote:""});
  if(t.lessonOf)await lessonSync(t,done);
  if(t.parentId)await syncParent(t.parentId);else render();
}

/* closing a main task that still has open subtasks */
let resolving=null, noteOpen=null;
function openResolve(pid){resolving=pid;noteOpen=null;paintResolve();$("#resolve-ov").hidden=false}
function closeResolve(){resolving=null;$("#resolve-ov").hidden=true}
function paintResolve(){
  const p=tasks.find(x=>x.id===resolving);if(!p){closeResolve();return}
  const open=subsOf(p.id).filter(s=>s.status!=="done");
  $("#resolve-box").innerHTML=`<h3>فاضل ${open.length} عشان «${esc(clip(p.title,50))}» يخلص</h3>
    <p class="note" style="margin:0">كل تاسك فرعي مفتوح لازم يتحل: يخلص، أو يتقفل بنوت، أو يبقى تاسك لوحده.</p>
    ${open.map(s=>`<div class="rs"><div class="title">${esc(s.title)}</div>
      <div class="note-actions"><button class="mini" type="button" data-rdone="${esc(s.id)}">خلص</button><button class="mini" type="button" data-rnote="${esc(s.id)}">اقفله بنوت</button><button class="mini" type="button" data-rsplit="${esc(s.id)}">حوّله لتاسك لوحده</button></div>
      ${noteOpen===s.id?`<form class="inline" data-rnoteform="${esc(s.id)}"><input id="rnote-${esc(s.id)}" required maxlength="300" placeholder="ليه اتقفل؟ مثلاً: العميل لغاه"><button class="btn primary" type="submit">اقفل</button></form>`:""}</div>`).join("")}
    <div class="actions"><span></span><button class="btn" type="button" id="resolve-close">رجوع</button></div>`;
  if(noteOpen){const el=document.getElementById("rnote-"+noteOpen);el&&el.focus()}
}
/* undo: of the step just taken out of the main task (undoOf), when it was the last open one and its message gives way to the one here */
async function afterResolveStep(undo){
  const p=tasks.find(x=>x.id===resolving);if(!p){closeResolve();return}
  const left=subsOf(p.id).filter(s=>s.status!=="done");
  if(left.length){paintResolve();render();return}
  closeResolve();
  if(p.status!=="done"&&await applyDone(p,true))toast((undo?"بقى تاسك لوحده · ":"")+`«${clip(p.title,30)}» خلص`,undo&&undo(),p.id);
  render();
}
$("#resolve-ov").addEventListener("click",async e=>{
  if(e.target.id==="resolve-ov"||e.target.id==="resolve-close"){closeResolve();return}
  const d=e.target.closest("[data-rdone]");if(d){const s=tasks.find(x=>x.id===d.dataset.rdone);if(s&&await applyDone(s,true))afterResolveStep();return}
  const n=e.target.closest("[data-rnote]");if(n){noteOpen=n.dataset.rnote;paintResolve();return}
  const sp=e.target.closest("[data-rsplit]");if(sp){const s=tasks.find(x=>x.id===sp.dataset.rsplit);const p=parentOf(s),undo=undoOf(sp.dataset.rsplit,p&&p.id);
    if(s&&await write(s.id,{parentId:"",splitFrom:p?p.id:"",notes:[s.notes,p?`كان تاسك فرعي تحت: ${p.title}`:""].filter(Boolean).join("\n")})){
      /* the window lists the step again */
      const back=undo();toast("بقى تاسك لوحده",async()=>{await back();if(!$("#resolve-ov").hidden)paintResolve()},s.id);afterResolveStep(undo)}return}
});
$("#resolve-ov").addEventListener("submit",async e=>{
  const f=e.target.closest("[data-rnoteform]");if(!f)return;e.preventDefault();
  const id=f.dataset.rnoteform;const txt=document.getElementById("rnote-"+id).value.trim();if(!txt)return;
  const s=tasks.find(x=>x.id===id);noteOpen=null;
  if(s&&await applyDone(s,true,{closeNote:txt}))afterResolveStep();
});

document.addEventListener("click",e=>{
  const tg=e.target.closest("[data-toggle]");
  if(tg){const t=tasks.find(x=>x.id===tg.dataset.toggle);if(!t)return;const wasOpen=t.status!=="done",rep=!!t.repeat,id=t.id;
    const ses=tg.closest("#editor")?edSes:null;
    edFlush();   // what was just typed is saved before the tick, or its save would come after it and open the task again
    if(rep&&wasOpen){if(repPress.has(id))return;repPress.add(id);setTimeout(()=>repPress.delete(id),1200)}
    (async()=>{const rowEl=tg.closest(".task,.sub");const blocked=wasOpen&&!t.parentId&&subsOf(t.id).some(s=>s.status!=="done");
      if(wasOpen&&!blocked){sndDone();if(rowEl&&!calm()){rowEl.classList.add("ticking");await sleep(260)}}else if(!wasOpen)sndUndo();
      if(await toggleTask(t)===false||!wasOpen)return;
      if(rep){const c=tasks.filter(x=>x.repeatOf===id&&x.doneDate===today()).pop();if(c){if(ses)ses.own=true;toast("خلص ✓",()=>{const cc=tasks.find(x=>x.id===c.id);if(cc)toggleTask(cc)})}}
      else{const x=tasks.find(y=>y.id===id);if(x&&x.status==="done"){if(ses)ses.own=true;toast(`خلص «${clip(x.title,30)}» ✓`,()=>{const y=tasks.find(z=>z.id===id);if(y&&y.status==="done")toggleTask(y)})}}})();return}
  const ex=e.target.closest("[data-expand]");
  if(ex){const id=ex.dataset.expand;expanded.has(id)?expanded.delete(id):expanded.add(id);saveExpanded();render();return}
  const pl=e.target.closest("[data-plan]");
  if(pl){const t=tasks.find(x=>x.id===pl.dataset.plan);if(!t)return;
    const un=undoMove(t);
    if(t.repeat){if(inToday(t)){write(t.id,{skip:today(),planDate:""});toast("اتشال النهارده بس، وراجع في يومه",un,t.id)}else{write(t.id,{skip:"",planDate:today()});toast("اتحط في خطة النهارده",un,t.id)}return}
    /* a button that says «+ النهارده» puts it there, also a task that has a later day */
    const on=pl.dataset.planOn===undefined?planOn(t):pl.dataset.planOn==="1";
    if(on&&!dueHolds(t)&&t.noteId&&t.noteKind!=="task"&&t.status!=="done"&&notes.some(n=>n.id===t.noteId)){
      const {id,...data}=t,n=notes.find(x=>x.id===t.noteId),was={resolved:!!n.resolved,resolvedAt:n.resolvedAt||null},r=col.doc(id);
      /* the row was deleted, so «رجوع» makes it again */
      const undo=async()=>{await (r.create||r.set)(data);undone(await writeNote(n.id,was));render()};
      (async()=>{try{await r.delete();tasks=tasks.filter(x=>x.id!==id);const back=await writeNote(n.id,{resolved:false,resolvedAt:null});render();if(back)toast("رجعت للنوتس",undo,id)}
        catch(_){toast("ماتأجلتش، جرّب تاني")}})();return}
    toast(on?(dueHolds(t)?"أُزيل يومها، وتبقى ظاهرة لأن موعدها النهائي قريب":t.planDate>today()?"اتشال من يومه":"اتشال من النهارده، ومالوش يوم"):"اتحط في خطة النهارده",un,t.id);write(t.id,{planDate:on?"":today()});return}
  const ed=e.target.closest("[data-edit]");
  if(ed){openEditor(tasks.find(x=>x.id===ed.dataset.edit));return}
  const ch=e.target.closest("[data-area]");
  if(ch){const a=ch.dataset.area;goView(a?"area:"+a:"all");const b=[...document.querySelectorAll("#chips [data-area]")].find(x=>x.dataset.area===a);if(b)b.focus({preventScroll:true});return}
});

function paintPri(){$("#f-pri").querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.p===edPri))}
function fillKinds(keep){const a=$("#f-area").value;const ks=(KINDS[a]||[]).filter(k=>!KHIDE.has(a+":"+k[0])||k[0]===keep);
  $("#f-kind").innerHTML=`<option value="">—</option>`+ks.map(([k,n])=>`<option value="${esc(k)}">${esc(n)}</option>`).join("")+`<option value="__new">+ نوع جديد…</option>`;{const n=$("#f-kindnew");if(n){n.hidden=true;n.value=""}}
  $("#f-kind").value=ks.some(k=>k[0]===keep)?keep:"";$("#kind-field").hidden=false;syncStage()}
function syncStage(){const a=$("#f-area").value,k=$("#f-kind").value;
  $("#client-lab").textContent=a==="work"?"العميل":"المشروع أو تفاصيل (اختياري)";clientInfo()}
function courseBox(){const w=$("#course-wrap");if(w)w.hidden=$("#f-area").value!=="study"||!!parentOf(editing)}
function clientInfo(){courseBox();const el=$("#client-info");const n=cname($("#f-client").value);
  {const s0=n&&$("#f-area").value==="work"?clientStats(n):null;$("#nopkg-wrap").hidden=!(s0&&s0.pkg)}
  if($("#f-area").value!=="work"||!n){el.textContent="";return}
  const s=clientStats(n);if(!s.c&&!s.open.length&&!s.done.length){el.textContent="عميل جديد، هيتضاف لصفحة العملاء.";return}
  el.textContent=[`${s.open.length} مفتوح`,`${s.done.length} خلص`,s.pkg?`الباكدج ${s.pkg.done} من ${s.pkg.target}`:s.deals.length?(d=>`تم تسليم ${dealNums(d,s.deals,n).done} من ${d.count}`)(dealNow(s.deals)):""].filter(Boolean).join(" · ")}
let fromNote=null;
document.addEventListener("click",e=>{const b=e.target.closest("[data-ntask]");if(!b)return;const n=notes.find(x=>x.id===b.dataset.ntask);if(!n)return;
  openEditor(null);fromNote=n.id;$("#ed-title").textContent="تاسك من نوت";
  const nt=kPlain(n);$("#f-title").value=[n.title||"",...kLines(n.text,true).map(i=>i.t),...(n.items||[]).map(i=>i.t)].join(" ").replace(/\s+/g," ").trim().slice(0,160);if(n.client)$("#f-area").value="work";else if(n.area&&AREA[n.area])$("#f-area").value=n.area;fillKinds("");
  if(n.client){$("#f-client").value=n.client;clientInfo()}
  const more=nt.length>160||/https?:\/\//.test(nt);$("#f-notes").value=more?nt:"";$("#notes-wrap").open=more;$("#f-today").checked=false;});
let edRep=[];
function paintRep(){const all=edRep.length===7;
  $("#f-rep").innerHTML=`<button type="button" class="chip" data-rp="none" aria-pressed="${!edRep.length}">لأ</button><button type="button" class="chip" data-rp="all" aria-pressed="${all}">كل يوم</button>`+
    [6,0,1,2,3,4,5].map(d=>`<button type="button" class="chip" data-rp="${d}" aria-pressed="${!all&&edRep.includes(d)}">${DOW[d]}</button>`).join("")}
document.addEventListener("click",e=>{const b=e.target.closest("[data-rp]");if(!b)return;const v=b.dataset.rp;
  if(v==="none")edRep=[];else if(v==="all")edRep=edRep.length===7?[]:[0,1,2,3,4,5,6];else{const d=+v;if(edRep.length===7)edRep=[d];else edRep=edRep.includes(d)?edRep.filter(x=>x!==d):[...edRep,d]}
  paintRep()});
/* per-window edit session (#147): records only writes the window itself made, and pending saves from the window */
var edSes=null,edWrite=Promise.resolve();
function edRec(ses,fn){if(!ses||!fn||fn.changed===false)return;ses.undos.push(fn);ses.own=false}
function edUndo(list){return async()=>{while(list.length){await list[list.length-1]();list.pop()}}}
function edToast(ses){
  if(!ses||!ses.undos.length||ses.own)return;
  const list=ses.undos.splice(0),failed=ses.failed;ses.failed=false;
  toast(failed?"تعذّر حفظ بعض التعديلات":"اتحفظ",edUndo(list),ses.id);
}
function edOffer(ses){
  if(!ses)return;
  const wait=edWrite;
  wait.then(()=>{if(editing&&editing.id===ses.id&&!$("#overlay").hidden)return;edToast(ses)});
}
function openEditor(t){
  const same=!!(t&&t.id&&edSes&&edSes.id===t.id&&!$("#overlay").hidden);
  const prev=!same&&!$("#overlay").hidden&&editing?edSes:null;
  editing=t||null;fromNote=null;
  const par=parentOf(t);
  edSes=same?edSes:(t&&t.id?{id:t.id,undos:[],failed:false,own:false}:null);
  if(prev)edOffer(prev);
  $("#ed-title").textContent=par?"تعديل تاسك فرعي":(t?"تعديل التاسك":"تاسك جديد");
  $("#ed-parent").hidden=!par;$("#ed-parent").textContent=par?`↳ تحت: ${par.title}`:"";$("#ed-par-row").hidden=!par;
  $("#area-row").hidden=!!par;$("#client-field").hidden=!!par;
  const subs=t&&!par?subsOf(t.id):[];
  $("#ed-subs").hidden=!t||!!par;
  $("#ed-subs").textContent=subs.length?`التسكات الفرعية (${subs.filter(s=>s.status==="done").length}/${subs.length})`:"+ تسكات فرعية";
  $("#f-title").value=t?.title||"";
  $("#f-area").value=t?.area||(areaFilter||"work");
  $("#f-client").value=t?.client||"";$("#f-course").checked=!!t?.course;$("#f-nopkg").checked=!!t?.noPkg;
  $("#f-due").value=t?.due||"";
  {const w=$("#f-who"),cur=t?.assignee||"";$("#who-field").hidden=!team.length&&!cur;
   w.innerHTML=`<option value="">أنا</option>`+team.map(p=>`<option value="${esc(p.id)}">${esc(p.name)}</option>`).join("")+(cur&&!team.some(p=>p.id===cur)?`<option value="${esc(cur)}">حد اتشال من الفريق</option>`:"");w.value=cur}
  $("#f-notes").value=t?.notes||"";$("#notes-wrap").open=!!(t&&t.notes);
  $("#f-done").value=t?.status==="done"?(t.doneDate||""):"";$("#f-done").dataset.was=$("#f-done").value;$("#f-done").max=today();$("#done-field").hidden=!(t&&t.status==="done");$("#done-field").open=false;paintDoneSum();
  $("#f-today").checked=t?onDay(t):view==="today";$("#f-today").dataset.was=$("#f-today").checked?"1":"";
  edPri=t?.pri||"blue";paintPri();edRep=t&&t.repeat?[...(t.repeat.days||[])]:[];paintRep();
  $("#rep-field").hidden=!!(t&&(t.parentId||subsOf(t.id).length||t.status==="done"||t.repeatOf));fillKinds(t?.kind||"");
  $("#ed-pomo").hidden=!t||t.status==="done";$("#ed-ai").hidden=!t||!!t.parentId||t.status==="done"||!!t.repeatOf;
  $("#ed-delete").hidden=!t;$("#ed-delete").dataset.sure="";$("#ed-delete").textContent="امسح";
  const names=clientNames();
  $("#clients-list").innerHTML=names.map(n=>`<option value="${esc(n)}">`).join("");
  $("#overlay").hidden=false;setTimeout(()=>$("#f-title").focus(),30);
}
function closeEditor(silent){
  const ses=!$("#overlay").hidden&&editing?edSes:null;
  edSes=null;$("#overlay").hidden=true;editing=null;
  if(!silent&&ses)edOffer(ses);
}

$("#f-area").innerHTML=AREAS.map(([k,n])=>`<option value="${esc(k)}">${esc(n)}</option>`).join("");
$("#f-pri").innerHTML=PRI.map(([k,n])=>`<button type="button" class="p-${esc(k)}" data-p="${esc(k)}" aria-pressed="false"><i class="dot"></i>${n}</button>`).join("");
$("#f-pri").addEventListener("click",e=>{const b=e.target.closest("[data-p]");if(b){edPri=b.dataset.p;paintPri()}});
$("#f-area").addEventListener("change",()=>{fillKinds("");courseBox()});$("#f-kind").addEventListener("change",syncStage);$("#f-client").addEventListener("input",clientInfo);
$("#add-btn").addEventListener("click",()=>openEditor(null));
$("#ed-cancel").addEventListener("click",()=>closeEditor());
$("#ed-pomo").addEventListener("click",()=>{const id=editing&&editing.id;closeEditor();if(id)startPomo(id)});
$("#ed-subs").addEventListener("click",()=>{const id=editing&&editing.id;closeEditor();if(!id)return;
  expanded.add(id);saveExpanded();if(view==="today"&&!tasks.find(x=>x.id===id&&inToday(x))){view="all";setTabs()}render();
  const el=document.getElementById("addsub-"+id);if(el){el.scrollIntoView({block:"center"});el.focus()}});
$("#overlay").addEventListener("click",e=>{if(e.target.id==="overlay")closeEditor()});
document.addEventListener("keydown",e=>{if(e.key==="Escape"){closeEditor();closeResolve();$("#paper-ov").hidden=true}});
$("#ed-delete").addEventListener("click",async()=>{
  const b=$("#ed-delete");const subs=subsOf(editing.id);
  if(b.dataset.sure!=="1"){b.dataset.sure="1";b.textContent=subs.length?`متأكد؟ هيتمسح معاه ${subs.length} فرعي`:"متأكد؟ اضغط تاني";setTimeout(()=>{b.dataset.sure="";b.textContent="امسح"},3000);return}
  const id=editing.id, pid=editing.parentId;if(edSes)edSes.own=true;closeEditor(true);await edWrite;
  const gone=tasks.find(x=>x.id===id);await toTrash("task",gone,subs);
  try{for(const s of subs)await col.doc(s.id).delete();await col.doc(id).delete();tasks=tasks.filter(x=>x.id!==id&&x.parentId!==id);toast("اتمسح",()=>{const tr=trash.filter(x=>x.kind==="task"&&x.oid===id).sort((a,b)=>b.deletedAt-a.deletedAt)[0];if(tr)restoreTrash(tr.id)});if(pid)await syncParent(pid);else render()}catch(e){toast("ماتمسحش، جرّب تاني")}
});
let edAdding=false;   // a new task on its way: a second press must not add it twice
$("#editor").addEventListener("submit",async e=>{
  e.preventDefault();const quiet=edQuiet;edQuiet=false;
  if(edT){clearTimeout(edT);edT=null}
  const title=$("#f-title").value.trim();if(!title)return;
  const par=parentOf(editing);
  const area=par?par.area:$("#f-area").value;
  const wantToday=$("#f-today").checked;
  if(editing){const _live=tasks.find(x=>x.id===editing.id);if(_live)editing=_live}
  const data={title,area,pri:edPri,client:par?(par.client||""):$("#f-client").value.trim(),kind:par?(par.kind||""):($("#f-kind").value==="__new"?"":$("#f-kind").value),noPkg:!$("#nopkg-wrap").hidden&&$("#f-nopkg").checked,...($("#rep-field").hidden?{}:edRep.length?{repeat:{days:edRep.slice().sort()}}:(editing&&editing.repeat?{repeat:null}:{})),...(!$("#course-wrap").hidden&&$("#f-course").checked?{course:(editing&&editing.course)||{chapters:[]}}:(editing&&editing.course&&!courseCount(editing.course)[1]?{course:null}:{})),due:$("#f-due").value,notes:$("#f-notes").value.trim(),...(!$("#who-field").hidden?{assignee:$("#f-who").value}:{})};
  let doneOn=$("#f-done").value, needResolve=false;
  /* finished, opened or delivered elsewhere while this was typed: a box nobody touched says nothing about it */
  const doneSet=!editing||doneOn!==($("#f-done").dataset.was||"");
  if(doneSet&&doneOn&&editing&&!par&&editing.status!=="done"&&subsOf(editing.id).some(s=>s.status!=="done")){doneOn="";needResolve=true}
  if(!doneSet){}
  else if(doneOn){const was=editing&&editing.status==="done"&&editing.doneDate===doneOn;
    if(!was)Object.assign(data,{status:"done",doneDate:doneOn,doneAt:doneOn===today()?Date.now():new Date(doneOn+"T20:00").getTime()});}
  else if(editing&&editing.status==="done"){Object.assign(data,{status:"open",doneDate:null,doneAt:null,closeNote:""});}
  if(editing){
    /* as the box was when it was filled: after midnight the same stored day can read differently */
    const was=$("#f-today").dataset.was==="1";
    if(wantToday!==was)data.planDate=wantToday?today():"";
    const id=editing.id, subs=par?[]:subsOf(id), _stCh=!!(data.status&&data.status!==editing.status), ses=edSes;
    if(!quiet){edSubKeep();closeEditor(true)}
    const run=(async()=>{
      const u=undoOf(id);
      const saved=await write(id,data,false);
      if(!saved){
        if(ses)ses.failed=true;
        if(quiet&&movedOn()){const t=tasks.find(x=>x.id===id);if(t&&editing&&editing.id===id&&!$("#overlay").hidden)openEditor(t)}
        return}
      if(ses)ses.failed=false;
      edRec(ses,u());
      $("#f-today").dataset.was=wantToday?"1":"";
      for(const s of subs)if(s.area!==data.area||(s.client||"")!==data.client||(s.kind||"")!==data.kind){
        const su=undoOf(s.id);
        if(await write(s.id,{area:data.area,client:data.client,kind:data.kind}))edRec(ses,su());else if(ses)ses.failed=true}
      if(par&&_stCh){
        const pu=undoOf(par.id);
        if(await syncParent(par.id)===false&&ses)ses.failed=true;
        edRec(ses,pu())}
      if(needResolve)openResolve(id);
      if(quiet)render();
    })();
    edWrite=Promise.allSettled([edWrite,run]);
    if(!quiet)edOffer(ses);
  }else{
    Object.assign(data,{stage:""},doneOn?{planDate:"",createdAt:Date.now()}:{status:"open",planDate:wantToday?today():"",createdAt:Date.now(),doneAt:null,doneDate:null});
    const id="t"+Date.now().toString(36)+Math.random().toString(36).slice(2,6);
    const nid=fromNote,n=nid&&notes.find(x=>x.id===nid);if(nid){data.noteId=nid;data.noteKind="task"}
    /* not saved: the window stays open with its words. Closed first and shown again, it would take one step back too many in the browser's history */
    if(edAdding)return;edAdding=true;let saved=false;
    try{saved=await write(id,data,true)}finally{edAdding=false}
    if(!saved)return;
    if(!editing)closeEditor();   // another task can be open by now
    const gone=undoAdd(id),was=n&&{review:!!n.review,resolved:!!n.resolved,resolvedAt:n.resolvedAt||null,taskId:n.taskId||null};
    if(nid)await writeNote(nid,{review:false,resolved:true,resolvedAt:Date.now(),taskId:id});
    toast(`تمت الإضافة إلى «${data.planDate?"اليوم":AREA[area]||""}»`+capHeld(),was?async()=>{undone(await writeNote(nid,was));await gone()}:gone,id);
  }
});

function paperLine(t){const p=parentOf(t);return `${t.title}${p?" ← "+p.title:(t.client?" — "+t.client:"")}`}
function paperText(){
  const {front:list,rest}=dayPlan();
  const lines=[`خطة ${fmtDay(today())}`,"","الروتين:",...routineItems.map(i=>i.t),""];
  const mt=upcoming().filter(m=>m.date===today());if(mt.length)lines.push("ميتنجات:",...mt.map(m=>`${fmtTime(m.time)} ${m.title}`),"");
  const groups=[["red","مهم جداً"],["blue","أقل أهمية"],["black",PRI_N.black]];
  for(const [p,n] of groups){const g=sortTasks(list.filter(t=>t.pri===p));if(!g.length)continue;
    lines.push(n+":");lines.push(...g.map(paperLine),"")}
  if(rest.length)lines.push("إن بقي وقت:",...rest.map(paperLine));
  if(!list.length&&!rest.length)lines.push("(الخطة فاضية)");
  return lines.join("\n").trim();
}
$("#paper-btn").addEventListener("click",()=>{const ta=$("#paper-text");ta.value=paperText();$("#paper-ov").hidden=false;ta.style.height="auto";ta.style.height=Math.min(ta.scrollHeight+4,window.innerHeight*0.7)+"px";ta.scrollTop=0});
$("#paper-close").addEventListener("click",()=>$("#paper-ov").hidden=true);
$("#paper-ov").addEventListener("click",e=>{if(e.target.id==="paper-ov")$("#paper-ov").hidden=true});
$("#paper-copy").addEventListener("click",()=>{
  const ta=$("#paper-text");
  const fallback=()=>{ta.focus();ta.select();toast("اتعلّم، اعمل نسخ")};
  try{navigator.clipboard.writeText(ta.value).then(()=>toast("اتنسخ"),fallback)}catch(e){fallback()}
});

document.addEventListener("click",async e=>{if(e.target.id!=="ed-promote"||!editing)return;
  const id=editing.id,p=parentOf(editing),ses=edSes;if(!p)return;closeEditor(true);
  /* wait for what was typed last to settle into the task and the session */
  await edWrite;
  const s=tasks.find(x=>x.id===id),u=undoOf(id,p.id),shut=shutBy(p.id);
  if(s&&await write(id,{parentId:"",splitFrom:p.id,notes:[s.notes,`كان تاسك فرعي تحت: ${p.title}`].filter(Boolean).join("\n")})){
    await syncParent(p.id);render();
    const list=ses?ses.undos.splice(0):[],pfn=u();
    if(pfn.changed)list.push(pfn);
    toast("بقى تاسك أساسي"+shut(),list.length?edUndo(list):undefined,id)}
  else if(ses){ses.failed=true;edToast(ses)}});
try{const v=localStorage.getItem("view");if(v&&["today","upcoming","focus","all","clients","notes","content","week","analytics","watch"].includes(v)&&!(v==="content"&&mnHidden("content")))view=v;const af=localStorage.getItem("areaFilter");if(view==="all"&&af)areaFilter=af}catch(_){}
{const rk=keyFromHash(location.hash);if(rk){if(rk.startsWith("area:")){view="all";areaFilter=rk.slice(5)}else if(rk.startsWith("project:")){view="project";projId=rk.slice(8)}
  else if(rk.startsWith("watch:")){view="watch";wvAt(rk.slice(6))}
  else if(rk==="notes"||rk==="journal"||rk==="files"){view="notes";notesMode=rk}else{view=rk;if(rk==="all")areaFilter=""}}}
if(view==="week")view="analytics";   // the old week page, saved here or in an address
setTimeout(()=>routeSync(false),0);
setTabs();renderChips();render();

