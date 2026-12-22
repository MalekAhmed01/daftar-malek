const fmtShort=s=>{try{return new Date(s+"T12:00").toLocaleDateString("ar-u-nu-latn",{day:"numeric",month:"short"})}catch(e){return s}};
const sid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,6);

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
    await write("t"+sid(),{title,area:p.area,kind:p.kind||"",pri:p.pri||"blue",client:p.client||"",stage:"",due:"",notes:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,parentId:p.id},true);
    if(p.status==="done"){await applyDone(p,false);toast("التاسك الأساسي رجع مفتوح")}
    render();return}
  if(f.id==="new-proj"){e.preventDefault();
    const name=$("#np-name").value.trim();if(!name)return;document.activeElement&&document.activeElement.blur();
    await writeProj("p"+sid(),{name,area:$("#np-area").value,goal:$("#np-goal").value.trim(),steps:[],log:[],createdAt:Date.now(),updatedAt:Date.now()},true);
    toast("المشروع اتضاف");return}
  if(f.dataset.addstep){e.preventDefault();const inp=f.querySelector("input");const t=inp.value.trim();if(!t)return;
    const p=projects.find(x=>x.id===f.dataset.addstep);if(!p)return;
    inp.value="";inp.blur();await writeProj(p.id,{steps:[...(p.steps||[]),{id:"s"+sid(),t,done:false,doneDate:null}],updatedAt:Date.now()});return}
  if(f.dataset.addlog){e.preventDefault();const inp=f.querySelector("input");const t=inp.value.trim();if(!t)return;
    const p=projects.find(x=>x.id===f.dataset.addlog);if(!p)return;
    inp.value="";inp.blur();await writeProj(p.id,{log:[...(p.log||[]),{d:today(),t}].slice(-60),updatedAt:Date.now()});toast("اتسجل");return}
});

document.addEventListener("click",async e=>{
  const st=e.target.closest("[data-step]");
  if(st){const [pid,s]=st.dataset.step.split("|");const p=projects.find(x=>x.id===pid);const step=p&&(p.steps||[]).find(x=>x.id===s);if(!step)return;
    const val=!step.done;await setStep(pid,s,val);
    const t=tasks.find(x=>x.projectId===pid&&x.stepId===s&&(val?isOpen(x):x.status==="done"));
    if(t){await write(t.id,doneFields(val));if(t.parentId)await syncParent(t.parentId)}return}
  const td=e.target.closest("[data-steptoday]");
  if(td){const [pid,s]=td.dataset.steptoday.split("|");const p=projects.find(x=>x.id===pid);const step=p&&(p.steps||[]).find(x=>x.id===s);if(!step)return;
    const t=tasks.find(x=>isOpen(x)&&x.projectId===pid&&x.stepId===s);
    if(t){await write(t.id,{planDate:t.planDate?"":today()});toast(t.planDate?"اتشال من النهارده":"اتحط في خطة النهارده");return}
    await write("t"+sid(),{title:step.t,area:p.area,pri:"blue",client:p.name,stage:"",due:"",notes:"",status:"open",planDate:today(),createdAt:Date.now(),doneAt:null,doneDate:null,projectId:pid,stepId:s},true);
    toast("اتحط في خطة النهارده");return}
  const sd=e.target.closest("[data-stepdel]");
  if(sd){const [pid,s]=sd.dataset.stepdel.split("|");const p=projects.find(x=>x.id===pid);if(!p)return;
    if(sd.dataset.sure!=="1"){sd.dataset.sure="1";sd.textContent="؟";setTimeout(()=>{sd.dataset.sure="";sd.textContent="×"},2500);return}
    await writeProj(pid,{steps:(p.steps||[]).filter(x=>x.id!==s),updatedAt:Date.now()});return}
  const pd=e.target.closest("[data-projdel]");
  if(pd){if(pd.dataset.sure!=="1"){pd.dataset.sure="1";pd.textContent="متأكد؟ اضغط تاني";setTimeout(()=>{pd.dataset.sure="";pd.textContent="امسح المشروع"},3000);return}
    try{await projCol.doc(pd.dataset.projdel).delete();toast("اتمسح")}catch(_){toast("ماتمسحش، جرّب تاني")}}
});

async function toggleRoutine(id){
  if(!routCol){toast("الحفظ مش متاح هنا");return}
  const cur={...((routineDays[today()]||{}).done||{})};
  if(cur[id])delete cur[id];else cur[id]=true;
  try{await routCol.doc(today()).set({d:today(),done:cur})}catch(e){toast("ماتحفظش، جرّب تاني")}
}
/* true = saved. Say «اتحفظت» only then (#92) */
async function writeNote(id,data,isNew){
  if(!notesCol){toast("الحفظ مش متاح هنا، والنوت ما اتحفظتش");return false}
  try{isNew?await notesCol.doc(id).set(data):await notesCol.doc(id).update(data);return true}catch(e){toast("ماتحفظش، جرّب تاني");return false}
}
document.addEventListener("click",async e=>{
  const r=e.target.closest("[data-rt]");if(r){toggleRoutine(r.dataset.rt);return}
  const g=e.target.closest("[data-goto]");if(g){goView(g.dataset.goto);return}
  const nr=e.target.closest("[data-nresolve]");if(nr){const id=nr.dataset.nresolve;if(!await writeNote(id,{resolved:true,resolvedAt:Date.now()}))return;if(kmId===id)kClose(false);toast("اتأرشفت",()=>writeNote(id,{resolved:false,resolvedAt:null}));return}
  const nf=e.target.closest("[data-nflag]");if(nf){await writeNote(nf.dataset.nflag,{review:true});return}
  const nt=e.target.closest("[data-ntoday]");if(nt){const n=notes.find(x=>x.id===nt.dataset.ntoday);if(!n)return;
    const had=tasks.find(t=>t.noteId===n.id&&t.status!=="done");if(had){await write(had.id,{planDate:today()});toast("اتحطت في خطة النهارده");return}
    const short=n.text.length>70?n.text.slice(0,70)+"…":n.text;
    await write("t"+sid(),{title:"مراجعة: "+short,area:n.area||"personal",pri:"blue",client:"",stage:"",due:"",notes:n.text,status:"open",planDate:today(),createdAt:Date.now(),doneAt:null,doneDate:null,noteId:n.id},true);
    toast("اتحطت في خطة النهارده");return}
  const nd=e.target.closest("[data-ndel]");if(nd){if(nd.dataset.sure!=="1"){nd.dataset.sure="1";nd.textContent="متأكد؟";setTimeout(()=>{nd.dataset.sure="";nd.textContent="امسح"},2500);return}
    await toTrash("note",notes.find(x=>x.id===nd.dataset.ndel),[]);
    try{await notesCol.doc(nd.dataset.ndel).delete();toast("اتمسحت، تقدر ترجّعها من الإعدادات لمدة أسبوع")}catch(_){toast("ماتمسحش")}}
});
document.addEventListener("submit",async e=>{
  if(e.target.id!=="note-form")return;e.preventDefault();
  const text=$("#n-text").value.trim();if(!text)return;
  const data={text,area:$("#n-area").value,labels:[...nNewLabels],order:-Date.now(),review:false,resolved:false,by:"malek",d:today(),createdAt:Date.now()};nNewLabels=nFilter&&nFilter!=="__none"?[nFilter]:[];
  $("#n-text").value="";$("#n-text").blur();
  await writeNote("n"+sid(),data,true);toast("النوت اتحفظت");
});

function renderChips(){
  $("#chips").innerHTML=`<button class="chip" data-area="" aria-pressed="${!areaFilter}">الكل</button>`+AREAS.map(([k,n])=>`<button class="chip" data-area="${k}" aria-pressed="${areaFilter===k}">${esc(n)}</button>`).join("");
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
  const p=tasks.find(x=>x.id===pid);if(!p||p.course||p.book)return;
  const subs=subsOf(pid);if(!subs.length)return;
  const all=subs.every(s=>s.status==="done");
  if(all&&p.status!=="done"){if(await applyDone(p,true))toast(`كل الفرعيين خلصوا، فاتقفل «${clip(p.title,30)}»`)}
  else if(!all&&p.status==="done"){if(await applyDone(p,false))toast("التاسك الأساسي رجع مفتوح")}
  render();
}
async function toggleTask(t){
  if(t.repeat&&t.status!=="done"){const {id,repeat,lastDone,skip,...rest}=t;const cid="t"+sid();
    await write(cid,{...rest,planDate:"",status:"done",doneDate:today(),doneAt:Date.now(),repeatOf:t.id},true);
    await write(t.id,{lastDone:today(),planDate:""});toast(`خلص النهارده، وراجع ${repText(t.repeat)}`);render();return}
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
      <div class="note-actions"><button class="mini" type="button" data-rdone="${s.id}">خلص</button><button class="mini" type="button" data-rnote="${s.id}">اقفله بنوت</button><button class="mini" type="button" data-rsplit="${s.id}">حوّله لتاسك لوحده</button></div>
      ${noteOpen===s.id?`<form class="inline" data-rnoteform="${s.id}"><input id="rnote-${s.id}" required maxlength="300" placeholder="ليه اتقفل؟ مثلاً: العميل لغاه"><button class="btn primary" type="submit">اقفل</button></form>`:""}</div>`).join("")}
    <div class="actions"><span></span><button class="btn" type="button" id="resolve-close">رجوع</button></div>`;
  if(noteOpen){const el=document.getElementById("rnote-"+noteOpen);el&&el.focus()}
}
async function afterResolveStep(){
  const p=tasks.find(x=>x.id===resolving);if(!p){closeResolve();return}
  const left=subsOf(p.id).filter(s=>s.status!=="done");
  if(left.length){paintResolve();render();return}
  closeResolve();
  if(p.status!=="done"&&await applyDone(p,true))toast(`«${clip(p.title,30)}» خلص`);
  render();
}
$("#resolve-ov").addEventListener("click",async e=>{
  if(e.target.id==="resolve-ov"||e.target.id==="resolve-close"){closeResolve();return}
  const d=e.target.closest("[data-rdone]");if(d){const s=tasks.find(x=>x.id===d.dataset.rdone);if(s&&await applyDone(s,true))afterResolveStep();return}
  const n=e.target.closest("[data-rnote]");if(n){noteOpen=n.dataset.rnote;paintResolve();return}
  const sp=e.target.closest("[data-rsplit]");if(sp){const s=tasks.find(x=>x.id===sp.dataset.rsplit);const p=parentOf(s);
    if(s&&await write(s.id,{parentId:"",splitFrom:p?p.id:"",notes:[s.notes,p?`كان تاسك فرعي تحت: ${p.title}`:""].filter(Boolean).join("\n")})){toast("بقى تاسك لوحده");afterResolveStep()}return}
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
    (async()=>{const rowEl=tg.closest(".task,.sub");const blocked=wasOpen&&!t.parentId&&subsOf(t.id).some(s=>s.status!=="done");
      if(wasOpen&&!blocked){sndDone();if(rowEl&&!calm()){rowEl.classList.add("ticking");await sleep(260)}}else if(!wasOpen)sndUndo();
      await toggleTask(t);if(!wasOpen)return;
      if(rep){const c=tasks.filter(x=>x.repeatOf===id&&x.doneDate===today()).pop();if(c)toast("خلص ✓",()=>{const cc=tasks.find(x=>x.id===c.id);if(cc)toggleTask(cc)})}
      else{const x=tasks.find(y=>y.id===id);if(x&&x.status==="done")toast(`خلص «${clip(x.title,30)}» ✓`,()=>{const y=tasks.find(z=>z.id===id);if(y&&y.status==="done")toggleTask(y)})}})();return}
  const ex=e.target.closest("[data-expand]");
  if(ex){const id=ex.dataset.expand;expanded.has(id)?expanded.delete(id):expanded.add(id);saveExpanded();render();return}
  const pl=e.target.closest("[data-plan]");
  if(pl){const t=tasks.find(x=>x.id===pl.dataset.plan);if(!t)return;
    const un=undoMove(t);
    if(t.repeat){if(inToday(t)){write(t.id,{skip:today(),planDate:""});toast("اتشال النهارده بس، وراجع في يومه",un,t.id)}else{write(t.id,{skip:"",planDate:today()});toast("اتحط في خطة النهارده",un,t.id)}return}
    const on=(t.planDate&&(isLong(t)?t.planDate===today():t.planDate<=today()))||t.planDate>today();
    if(on&&t.noteId&&t.noteKind!=="task"&&t.status!=="done"&&notes.some(n=>n.id===t.noteId)){
      (async()=>{try{await col.doc(t.id).delete();tasks=tasks.filter(x=>x.id!==t.id);const back=await writeNote(t.noteId,{resolved:false,resolvedAt:null});render();if(back)toast("رجعت للنوتس")}catch(_){toast("ماتأجلتش، جرّب تاني")}})();return}
    toast(on?(t.planDate>today()?"اتشال من يومه":"اتشال من النهارده، ومالوش يوم"):"اتحط في خطة النهارده",un,t.id);write(t.id,{planDate:on?"":today()});return}
  const ed=e.target.closest("[data-edit]");
  if(ed){openEditor(tasks.find(x=>x.id===ed.dataset.edit));return}
  const ch=e.target.closest("[data-area]");
  if(ch){areaFilter=ch.dataset.area;renderChips();render();return}
  const tb=e.target.closest("#tabs button");
  if(tb){view=tb.dataset.view;setTabs();render();paintPomo();try{localStorage.setItem("view",view)}catch(_){}}
});

function paintPri(){$("#f-pri").querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.p===edPri))}
function fillKinds(keep){const a=$("#f-area").value;const ks=(KINDS[a]||[]).filter(k=>!KHIDE.has(a+":"+k[0])||k[0]===keep);
  $("#f-kind").innerHTML=`<option value="">—</option>`+ks.map(([k,n])=>`<option value="${k}">${esc(n)}</option>`).join("")+`<option value="__new">+ نوع جديد…</option>`;{const n=$("#f-kindnew");if(n){n.hidden=true;n.value=""}}
  $("#f-kind").value=ks.some(k=>k[0]===keep)?keep:"";$("#kind-field").hidden=false;syncStage()}
function syncStage(){const a=$("#f-area").value,k=$("#f-kind").value;
  $("#stage-wrap").style.visibility=a==="work"?"visible":"hidden";
  $("#client-lab").textContent=a==="work"?"العميل":"المشروع أو تفاصيل (اختياري)";clientInfo()}
function courseBox(){const w=$("#course-wrap");if(w)w.hidden=$("#f-area").value!=="study"||!!parentOf(editing)}
function clientInfo(){courseBox();const el=$("#client-info");const n=cname($("#f-client").value);
  {const s0=n&&$("#f-area").value==="work"?clientStats(n):null;$("#nopkg-wrap").hidden=!(s0&&s0.pkg)}
  if($("#f-area").value!=="work"||!n){el.textContent="";return}
  const s=clientStats(n);if(!s.c&&!s.open.length&&!s.done.length){el.textContent="عميل جديد، هيتضاف لصفحة العملاء.";return}
  el.textContent=[`${s.open.length} مفتوح`,`${s.done.length} خلص`,s.pkg?`الباكدج ${s.pkg.done} من ${s.pkg.target}`:""].filter(Boolean).join(" · ")}
let fromNote=null;
document.addEventListener("click",e=>{const b=e.target.closest("[data-ntask]");if(!b)return;const n=notes.find(x=>x.id===b.dataset.ntask);if(!n)return;
  openEditor(null);fromNote=n.id;$("#ed-title").textContent="تاسك من نوت";
  const nt=kPlain(n);$("#f-title").value=nt.replace(/\s+/g," ").slice(0,160);if(n.area&&AREA[n.area])$("#f-area").value=n.area;fillKinds("");
  $("#f-notes").value=nt.length>160?nt:"";$("#notes-wrap").open=nt.length>160;$("#f-today").checked=false;});
let edRep=[];
function paintRep(){const all=edRep.length===7;
  $("#f-rep").innerHTML=`<button type="button" class="chip" data-rp="none" aria-pressed="${!edRep.length}">لأ</button><button type="button" class="chip" data-rp="all" aria-pressed="${all}">كل يوم</button>`+
    [6,0,1,2,3,4,5].map(d=>`<button type="button" class="chip" data-rp="${d}" aria-pressed="${!all&&edRep.includes(d)}">${DOW[d]}</button>`).join("")}
document.addEventListener("click",e=>{const b=e.target.closest("[data-rp]");if(!b)return;const v=b.dataset.rp;
  if(v==="none")edRep=[];else if(v==="all")edRep=edRep.length===7?[]:[0,1,2,3,4,5,6];else{const d=+v;if(edRep.length===7)edRep=[d];else edRep=edRep.includes(d)?edRep.filter(x=>x!==d):[...edRep,d]}
  paintRep()});
function openEditor(t){
  editing=t||null;fromNote=null;
  const par=parentOf(t);
  $("#ed-title").textContent=par?"تعديل تاسك فرعي":(t?"تعديل التاسك":"تاسك جديد");
  $("#ed-parent").hidden=!par;$("#ed-parent").textContent=par?`↳ تحت: ${par.title}`:"";$("#ed-par-row").hidden=!par;
  $("#area-row").hidden=!!par;$("#client-field").hidden=!!par;
  const subs=t&&!par?subsOf(t.id):[];
  $("#ed-subs").hidden=!t||!!par;
  $("#ed-subs").textContent=subs.length?`التسكات الفرعية (${subs.filter(s=>s.status==="done").length}/${subs.length})`:"+ تسكات فرعية";
  $("#f-title").value=t?.title||"";
  $("#f-area").value=t?.area||(view==="personal"?"personal":(areaFilter||"work"));
  $("#f-client").value=t?.client||"";$("#f-course").checked=!!t?.course;$("#f-nopkg").checked=!!t?.noPkg;
  $("#f-stage").value=t?.stage||"";
  $("#f-due").value=t?.due||"";
  {const w=$("#f-who"),cur=t?.assignee||"";$("#who-field").hidden=!team.length&&!cur;
   w.innerHTML=`<option value="">أنا</option>`+team.map(p=>`<option value="${esc(p.id)}">${esc(p.name)}</option>`).join("")+(cur&&!team.some(p=>p.id===cur)?`<option value="${esc(cur)}">حد اتشال من الفريق</option>`:"");w.value=cur}
  $("#f-notes").value=t?.notes||"";$("#notes-wrap").open=!!(t&&t.notes);
  $("#f-done").value=t?.status==="done"?(t.doneDate||""):"";$("#f-done").max=today();$("#done-field").hidden=!(t&&t.status==="done");$("#done-field").open=false;paintDoneSum();
  $("#f-today").checked=t?!!(t.planDate&&t.planDate<=today()):view==="today";
  edPri=t?.pri||"blue";paintPri();edRep=t&&t.repeat?[...(t.repeat.days||[])]:[];paintRep();
  $("#rep-field").hidden=!!(t&&(t.parentId||subsOf(t.id).length||t.status==="done"||t.repeatOf));fillKinds(t?.kind||"");
  $("#ed-pomo").hidden=!t||t.status==="done";$("#ed-ai").hidden=!t||!!t.parentId||t.status==="done"||!!t.repeatOf;
  $("#ed-delete").hidden=!t;$("#ed-delete").dataset.sure="";$("#ed-delete").textContent="امسح";
  const names=clientNames();
  $("#clients-list").innerHTML=names.map(n=>`<option value="${esc(n)}">`).join("");
  $("#overlay").hidden=false;setTimeout(()=>$("#f-title").focus(),30);
}
function closeEditor(){$("#overlay").hidden=true;editing=null}

$("#f-area").innerHTML=AREAS.map(([k,n])=>`<option value="${k}">${esc(n)}</option>`).join("");
$("#f-pri").innerHTML=PRI.map(([k,n])=>`<button type="button" class="p-${k}" data-p="${k}" aria-pressed="false"><i class="dot"></i>${n}</button>`).join("");
$("#f-pri").addEventListener("click",e=>{const b=e.target.closest("[data-p]");if(b){edPri=b.dataset.p;paintPri()}});
$("#f-area").addEventListener("change",()=>{fillKinds("");courseBox()});$("#f-kind").addEventListener("change",syncStage);$("#f-client").addEventListener("input",clientInfo);
$("#add-btn").addEventListener("click",()=>openEditor(null));
$("#ed-cancel").addEventListener("click",closeEditor);
$("#ed-pomo").addEventListener("click",()=>{const id=editing&&editing.id;closeEditor();if(id)startPomo(id)});
$("#ed-subs").addEventListener("click",()=>{const id=editing&&editing.id;closeEditor();if(!id)return;
  expanded.add(id);saveExpanded();if(view==="today"&&!tasks.find(x=>x.id===id&&inToday(x))){view="all";setTabs()}render();
  const el=document.getElementById("addsub-"+id);if(el){el.scrollIntoView({block:"center"});el.focus()}});
$("#overlay").addEventListener("click",e=>{if(e.target.id==="overlay")closeEditor()});
document.addEventListener("keydown",e=>{if(e.key==="Escape"){closeEditor();closeResolve();$("#paper-ov").hidden=true}});
$("#ed-delete").addEventListener("click",async()=>{
  const b=$("#ed-delete");const subs=subsOf(editing.id);
  if(b.dataset.sure!=="1"){b.dataset.sure="1";b.textContent=subs.length?`متأكد؟ هيتمسح معاه ${subs.length} فرعي`:"متأكد؟ اضغط تاني";setTimeout(()=>{b.dataset.sure="";b.textContent="امسح"},3000);return}
  const id=editing.id, pid=editing.parentId, gone=tasks.find(x=>x.id===id);closeEditor();await toTrash("task",gone,subs);
  try{for(const s of subs)await col.doc(s.id).delete();await col.doc(id).delete();tasks=tasks.filter(x=>x.id!==id&&x.parentId!==id);toast("اتمسح",()=>{const tr=trash.filter(x=>x.kind==="task"&&x.oid===id).sort((a,b)=>b.deletedAt-a.deletedAt)[0];if(tr)restoreTrash(tr.id)});if(pid)await syncParent(pid);else render()}catch(e){toast("ماتمسحش، جرّب تاني")}
});
$("#editor").addEventListener("submit",async e=>{
  e.preventDefault();const quiet=edQuiet;edQuiet=false;
  const title=$("#f-title").value.trim();if(!title)return;
  const par=parentOf(editing);
  const area=par?par.area:$("#f-area").value;
  const wantToday=$("#f-today").checked;
  if(editing){const _live=tasks.find(x=>x.id===editing.id);if(_live)editing=_live}
  const data={title,area,pri:edPri,client:par?(par.client||""):$("#f-client").value.trim(),kind:par?(par.kind||""):($("#f-kind").value==="__new"?"":$("#f-kind").value),stage:area==="work"?$("#f-stage").value:"",noPkg:!$("#nopkg-wrap").hidden&&$("#f-nopkg").checked,...($("#rep-field").hidden?{}:edRep.length?{repeat:{days:edRep.slice().sort()}}:(editing&&editing.repeat?{repeat:null}:{})),...(!$("#course-wrap").hidden&&$("#f-course").checked?{course:(editing&&editing.course)||{chapters:[]}}:(editing&&editing.course&&!courseCount(editing.course)[1]?{course:null}:{})),due:$("#f-due").value,notes:$("#f-notes").value.trim(),...(!$("#who-field").hidden?{assignee:$("#f-who").value}:{})};
  let doneOn=$("#f-done").value, needResolve=false;
  if(doneOn&&editing&&!par&&editing.status!=="done"&&subsOf(editing.id).some(s=>s.status!=="done")){doneOn="";needResolve=true}
  if(doneOn){const was=editing&&editing.status==="done"&&editing.doneDate===doneOn;
    if(!was)Object.assign(data,{status:"done",doneDate:doneOn,doneAt:doneOn===today()?Date.now():new Date(doneOn+"T20:00").getTime()});}
  else if(editing&&editing.status==="done"){Object.assign(data,{status:"open",doneDate:null,doneAt:null,closeNote:""});}
  if(editing){
    const was=!!(editing.planDate&&editing.planDate<=today());
    if(wantToday!==was)data.planDate=wantToday?today():"";
    const id=editing.id, subs=par?[]:subsOf(id), _stCh=!!(data.status&&data.status!==editing.status);if(!quiet)closeEditor();
    if(await write(id,data,false)){
      for(const s of subs)if(s.area!==data.area||(s.client||"")!==data.client||(s.kind||"")!==data.kind)await write(s.id,{area:data.area,client:data.client,kind:data.kind});
      if(par&&_stCh)await syncParent(par.id);
      if(needResolve)openResolve(id);else if(!quiet)toast("اتحفظ");else render()}
  }else{
    Object.assign(data,doneOn?{planDate:"",createdAt:Date.now()}:{status:"open",planDate:wantToday?today():"",createdAt:Date.now(),doneAt:null,doneDate:null});
    const id="t"+Date.now().toString(36)+Math.random().toString(36).slice(2,6);
    const nid=fromNote;if(nid){data.noteId=nid;data.noteKind="task"}
    closeEditor();await write(id,data,true);if(nid)await writeNote(nid,{review:false,resolved:true,resolvedAt:Date.now(),taskId:id});toast("اتضاف");
  }
});

function paperText(){
  const list=tasks.filter(inToday);
  const lines=[`خطة ${fmtDay(today())}`,"","الروتين:",...routineItems.map(i=>i.t),""];
  const mt=upcoming().filter(m=>m.date===today());if(mt.length)lines.push("ميتنجات:",...mt.map(m=>`${fmtTime(m.time)} ${m.title}`),"");
  const groups=[["red","مهم جداً"],["blue","أقل أهمية"],["black","لو فضل وقت"]];
  for(const [p,n] of groups){const g=sortTasks(list.filter(t=>t.pri===p));if(!g.length)continue;
    lines.push(n+":");g.forEach(t=>{const p=parentOf(t);lines.push(`${t.title}${p?" ← "+p.title:(t.client?" — "+t.client:"")}`)});lines.push("")}
  if(!list.length)lines.push("(الخطة فاضية)");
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

async function writeClient(name,data){
  if(!clientsCol){toast("الحفظ مش متاح هنا");return false}
  const c=clients.find(x=>cname(x.name)===cname(name));
  try{if(c)await clientsCol.doc(c.id).update(data);else await clientsCol.doc("c"+sid()).set({name:cname(name),createdAt:Date.now(),target:null,since:"",...data});return true}
  catch(e){toast("ماتحفظش، جرّب تاني");return false}
}
document.addEventListener("click",async e=>{
  const pk=e.target.closest("[data-clpkg]");if(pk){clEdit=pk.dataset.clpkg;render();const el=$("#cl-target");el&&el.focus();return}
  if(e.target.closest("[data-clcancel]")){clEdit=null;clMode="";render();return}
  const dl=e.target.closest("[data-cldel]");if(dl){if(await writeClient(dl.dataset.cldel,{mode:"single",target:null,since:""})){clEdit=null;toast("بقى بالقطعة")}return}
  const nm=e.target.closest("[data-ncmode]");if(nm){$("#new-client").dataset.mode=nm.dataset.ncmode;$("#nc-target-wrap").hidden=nm.dataset.ncmode!=="package";
    document.querySelectorAll("[data-ncmode]").forEach(b=>b.setAttribute("aria-pressed",b===nm));if(nm.dataset.ncmode==="package")$("#nc-target").focus();return}
  const ad=e.target.closest("[data-cladd]");if(ad){openEditor(null);$("#f-area").value="work";fillKinds("");$("#f-client").value=ad.dataset.cladd;clientInfo();return}
});
document.addEventListener("submit",async e=>{
  const f=e.target;
  if(f.dataset&&f.dataset.clsave){e.preventDefault();const target=parseInt($("#cl-target").value,10);if(!(target>0))return;
    if(await writeClient(f.dataset.clsave,{mode:"package",target,since:$("#cl-since").value||""})){clEdit=null;toast("الباكدج اتحفظت")}return}
  if(f.id==="new-client"){e.preventDefault();const name=cname($("#nc-name").value);if(!name)return;
    const pk=f.dataset.mode==="package", target=parseInt($("#nc-target").value,10);
    if(pk&&!(target>0)){toast("اكتب عدد الفيديوهات");$("#nc-target").focus();return}
    if(clientNames().includes(name)&&!pk){toast("العميل ده موجود");return}
    if(await writeClient(name,pk?{mode:"package",target,since:today().slice(0,8)+"01"}:{mode:"single"})){$("#nc-name").value="";$("#nc-target").value="";toast("العميل اتضاف")}}
});
try{const v=localStorage.getItem("view");if(v&&["today","upcoming","focus","all","clients","notes","content","week"].includes(v)&&!(v==="content"&&mnHidden("content")))view=v;const af=localStorage.getItem("areaFilter");if(view==="all"&&af)areaFilter=af}catch(_){}
{const rk=keyFromHash(location.hash);if(rk){if(rk.startsWith("area:")){view="all";areaFilter=rk.slice(5)}else if(rk.startsWith("project:")){view="project";projId=rk.slice(8)}
  else if(rk==="notes"||rk==="journal"||rk==="files"){view="notes";notesMode=rk}else{view=rk;if(rk==="all")areaFilter=""}}}
setTimeout(()=>routeSync(false),0);
setTabs();renderChips();render();

