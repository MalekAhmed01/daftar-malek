/* ===== one shared client: its videos and tasks (#115) =====
   The page of one client under the shared clients (44_shared.js), at #/shared/<id>. A video has one owner, a due date and a stage, and counts only when it
   is delivered. The server lets a person change what is on them, or on nobody (share_private.item), so the others' rows are to read.
   Function declarations only: 44_shared.js may draw before this file has run. */
function shItem(id){for(const [p,s] of Object.entries(shS.st))for(const i of s.items||[])if(i.id===id)return {p,s,i};return null}
function shStages(){return {todo:"لم يبدأ",doing:"قيد العمل",draft:"مسودة",changes:"تعديلات",delivered:"تم تسليمه",done:"تمت"}}
/* the owner first, then by who joined first (in a client the owner's row is the newest) */
function shActive(st){return st.members.filter(m=>!m.removed).sort((a,b)=>(b.role==="owner")-(a.role==="owner"))}
/* on me, or on nobody who is still here: the same rule as the server's */
function shMine(st,i){return i.assignees.includes(st.me)||!shActive(st).some(m=>i.assignees.includes(m.id))}
function shPerson(st,id){const m=st.members.find(x=>x.id===id);return m?shBdi(m.name):"عضو سابق"}
function shWho(st,i){const on=shHolders(st,i);return on.length?"على "+on.map(a=>shPerson(st,a)).join(" و"):"بلا مسؤول"}
function shDue(i){return !i.due_on?"بلا موعد":`${i.kind==="video"?"التسليم":"الموعد"} ${esc(fmtShort(i.due_on))}`}
function shOpenItems(st){return st.items.filter(i=>!i.done_at).sort((a,b)=>(a.due_on||"9999").localeCompare(b.due_on||"9999"))}
function shOpenCount(n){return n===0?"لا شيء مفتوح":n===1?"عمل واحد مفتوح":n===2?"عملان مفتوحان":n%100>=3&&n%100<=10?n+" أعمال مفتوحة":n%100>10?n+" عملاً مفتوحاً":n+" عمل مفتوح"}
/* who it is on now, of those who are still here, and what a choice in its form means: a person, everybody, or as it is */
function shHolders(st,i){return shActive(st).filter(m=>i.assignees.includes(m.id)).map(m=>m.id)}
function shPick(st,i,w){return w==="all"?shActive(st).map(m=>m.id):w==="keep"?shHolders(st,i):[w]}
/* a form stays in shS.drafts, and what was typed in it in shS.typed, until it is saved or cancelled: whoever looks elsewhere and comes back finds both,
   with the rev it was opened with, so it still does not write over the partner's in silence. back: opened again with words from before */
function shEditBoxes(id){return ["it","iw","id","cn"].map(k=>`sh-${k}-${id}`)}
function shEditKept(id){return !!shS.drafts[id]&&shEditBoxes(id).some(k=>k in shS.typed)}
function shEditOpen(e){const d=shS.drafts[e.id],back=shEditKept(e.id);if(shS.edit&&shS.edit.id!==e.id)shNameLeft();
  if(!back)for(const k of shEditBoxes(e.id))delete shS.typed[k];
  shS.edit=shS.drafts[e.id]=back?Object.assign(d,{back}):e;shS.ask=""}
function shEditDrop(e){if(shS.edit===e)shS.edit=null;if(shS.drafts[e.id]!==e)return;
  delete shS.drafts[e.id];for(const k of shEditBoxes(e.id))delete shS.typed[k]}
function shEditWords(e){return JSON.stringify(shEditBoxes(e.id).map(k=>shS.typed[k]))}
function shEditBack(){return shS.edit.back?`<p class="note">هذا تعديلك السابق، ولم يتم حفظه بعد.</p>`:""}
/* the form of a name: a client's, a space's, or my own in a space (its id ends with «-me»). version: the one that is stored now */
/* which name form is on the page of the spaces, by its id: a space's, or mine while its members are open. An edit of a client or an item is on the client's page */
function shNamed(){const e=shS.edit;return !shClient&&e&&(e.what==="me"?shS.panel===e.p:e.what==="client"&&shSpaces().some(p=>p.id===e.id))?e.id:""}
/* a name form is left for another, or with the panel it was in: what was refused in it is not about anything that is still there. A row of work keeps its own */
function shNameLeft(){if(shS.edit&&shS.edit.what!=="item"&&shS.at===shS.edit.id)shS.note=""}
function shNameForm(label,name,max,version){const e=shS.edit;
  return `<form class="sh-form sh-ed" id="sh-rename"><label>${label}<input id="sh-cn-${esc(e.id)}" name="n" maxlength="${max}" value="${esc(name)}" required>${shClient?"":"<small>يظهر لكل من في المساحة.</small>"}</label>${e.was!==version?`<p class="note">تغيّر أثناء تعديلك إلى: ${shBdi(name)}</p>`:""}${shEditBack()}${shClient?"":shHere(e.id)}<div class="sh-row">${shGo("rename","حفظ","جارٍ الحفظ…")}${shBtn("edit-no","إلغاء")}</div></form>`}
/* what I was editing was finished, handed over or deleted by someone else: say so, with what I typed (the part of the message with the words is returned).
   A client that did not load is not one that is gone. A save that is running may be what changed it, so it waits for its end, unless the space is lost (now) */
function shEditGone(now){if(shS.busy&&!now)return "";let said=false;const words=[];
  for(const e of Object.values(shS.drafts)){const f=shItem(e.id);
    if(e.what!=="item"||f&&!f.i.done_at&&shMine(f.s,f.i)||!f&&!shS.st[e.p]&&shS.list&&shS.list.some(c=>c.id===e.p))continue;
    const t=shS.typed["sh-it-"+e.id];if(shS.edit===e)shS.ask="";if(shS.edit===e||shEditKept(e.id))said=true;if(t)words.push(shBdi(t));shEditDrop(e)}
  const mine=words.length?" ما كتبته: "+words.join("، "):"";
  if(said)shSay("تم إغلاق التعديل: هذا العمل اكتمل أو انتقل إلى غيرك أو تم حذفه."+mine);return mine}
/* a client in the list of its space */
function shClientRow(c){const st=shS.st[c.id],open=st?shOpenItems(st):[],n=open[0];
  return `<li><button type="button" class="sh-open" data-sh="open" data-id="${esc(c.id)}"><span class="sh-n">${shBdi(c.name)}</span>
    ${st?`<small>${shOpenCount(open.length)}</small>${n?`<small>التالي: ${shBdi(n.title)} · ${shWho(st,n)}${n.due_on?" · "+esc(fmtShort(n.due_on)):""}</small>`:""}`:""}${shSign()}</button></li>`}

function shClientView(){
  const c=shS.list.find(p=>p.id===shClient&&p.parent_id),st=c&&shS.st[c.id],back=shBtn("all","‹ كل العملاء","","mini sh-back");
  if(c&&!st)return shCard(`<h2>${shBdi(c.name)}</h2><p>لم يصل عمل هذا العميل بعد.</p>${shNote(false,true)}${shBtn("all","كل العملاء")}`);   // only not loaded
  if(!st)return shCard(`<h2>هذا العميل غير متاح</h2><p>ربما تمت أرشفته، أو لم تعد عضواً في مساحته، أو أنك دخلت بحساب آخر.</p>${shNote()}${shBtn("all","كل العملاء","","btn primary")}`);
  const open=shOpenItems(st),done=st.items.filter(i=>i.done_at).sort((a,b)=>b.done_at.localeCompare(a.done_at)),tab=shS.tab==="done"?"done":"open";
  const ed=shS.edit&&shS.edit.what==="client"&&shS.edit.id===c.id;
  const placed=(tab==="done"?done:open).some(i=>i.id===shS.at)||tab==="open"&&[shNewKey("video"),shNewKey("task")].includes(shS.at);
  return `<section class="section sh-client">${back}
    ${ed?shNameForm("اسم العميل",c.name,120,st.version)
      :`<div class="sh-head"><h2>${shBdi(c.name)}</h2><div class="sh-row">${shBtn("rename","تعديل الاسم",c.id,"mini")}${c.role==="owner"?shAsk("archive|"+c.id,"أرشفة","يختفي العميل عند الجميع، ويمكنك استعادته.","تأكيد الأرشفة"):""}</div></div>`}
    ${shNote(placed)}
    <div class="segs sh-switch" role="group" aria-label="أي عمل">${[["open","المفتوح",open.length],["done","المكتمل",done.length]].map(([k,n,q])=>`<button type="button" data-sh="tab" data-id="${esc(k)}" aria-pressed="${k===tab}">${n} ${q}</button>`).join("")}</div>
    ${tab==="done"?done.length?`<ul class="sh-list sh-items">${done.map(i=>shDoneRow(st,i)).join("")}</ul>`:`<p class="note">لم يكتمل شيء بعد.</p>`
      :[["video","الفيديوهات","إضافة فيديو عليك…","عنوان الفيديو الجديد"],["task","المهام","إضافة مهمة عليك…","عنوان المهمة الجديدة"]].map(([k,h,ph,l])=>{const rows=open.filter(i=>i.kind===k);
        return `<h3>${h}</h3>${rows.length?`<ul class="sh-list sh-items">${rows.map(i=>shItemRow(st,i)).join("")}</ul>`:""}
          <form class="sh-add" data-shitem="${esc(k)}"><input id="sh-${esc(shNewKey(k))}" maxlength="200" aria-label="${l}" placeholder="${ph}" required>${shGo(shNewKey(k),"إضافة","جارٍ الحفظ…",k==="video"&&!shS.edit?"btn primary":"btn")}</form>${shHere(shNewKey(k))}`}).join("")}</section>`}
/* the line for a new video or task of the client that is open: the same title may be on its way for another client */
function shNewKey(k){return `new-${k}-${shClient}`}
function shItemRow(st,i){
  const mine=shMine(st,i),S=shStages(),late=i.due_on&&i.due_on<today(),v=i.kind==="video";
  if(mine&&shS.edit&&shS.edit.what==="item"&&shS.edit.id===i.id)return `<li>${shItemForm(st,i)}</li>`;
  const text=`<span class="sh-n">${shBdi(i.title)}</span><small>${shWho(st,i)} · <span${late?' class="sh-late"':""}>${shDue(i)}${late?" (متأخر)":""}</span>${shEditKept(i.id)?" · تعديل غير محفوظ":""}</small>`;
  return `<li>${mine?`<button type="button" class="sh-open" data-sh="edit" data-id="${esc(i.id)}" title="تعديل">${text}${shSign(true)}</button>`:`<div class="sh-open">${text}</div>`}
    ${mine?`<span class="sh-acts">${v?`<select id="sh-st-${esc(i.id)}" data-shstage="${esc(i.id)}" aria-label="مرحلة ${esc(i.title)}">${["todo","doing","draft","changes"].map(k=>`<option value="${esc(k)}"${k===i.stage?" selected":""}>${S[k]}</option>`).join("")}</select>`:""}
      ${shBtn("finish",v?"تم التسليم":"تمت",i.id,"btn",i.title)}</span>`:`<small class="sh-stage">${v?S[i.stage]||"":"مفتوحة"}</small>`}${shHere(i.id)}</li>`}
function shDoneRow(st,i){const S=shStages();
  return `<li><div class="sh-open"><span class="sh-n">${shBdi(i.title)}</span><small>${i.kind==="video"?"فيديو":"مهمة"} · ${S[i.stage]||""} ${esc(fmtShort(i.done_on))} · ${shPerson(st,i.done_by)}</small></div>${shMine(st,i)?shBtn("reopen","تراجع",i.id,"mini",i.title):""}${shHere(i.id)}</li>`}
/* what I typed stays when the partner saved first: theirs is shown beside it, and saving again is on purpose */
function shItemForm(st,i){
  const v=i.kind==="video",all=shActive(st),on=shHolders(st,i),many=!v&&all.length>1,now=on.length===1?on[0]:many&&on.length===all.length?"all":"keep",e=shS.edit,
    opt=(x,n)=>`<option value="${esc(x)}"${x===now?" selected":""}>${n}</option>`;
  return `<form class="sh-form sh-ed" id="sh-item"><label>العنوان<input id="sh-it-${esc(i.id)}" name="t" maxlength="200" value="${esc(i.title)}" required></label>
    <div class="sh-two"><label>المسؤول<select id="sh-iw-${esc(i.id)}" name="w">${now==="keep"?opt("keep",on.length?on.map(a=>esc(all.find(m=>m.id===a).name)).join(" و"):"بلا مسؤول"):""}${all.map(m=>opt(m.id,esc(m.name))).join("")}${many?opt("all","الجميع، ويكفي أن ينجزها واحد"):""}</select></label>
    <label>${v?"موعد التسليم":"الموعد"}<input id="sh-id-${esc(i.id)}" name="d" type="date" value="${esc(i.due_on||"")}"></label></div>
    <p class="note sh-away" role="status" hidden>بعد الحفظ ينتقل العمل إلى من اخترته، ولن تستطيع التعديل عليه إلا إذا أعاده إليك.</p>
    ${e.was!==i.rev?`<p class="note">تغيّر أثناء تعديلك إلى: ${shBdi(i.title)} · ${shWho(st,i)} · ${shDue(i)}</p>`:""}
    ${shEditBack()}${shHere(i.id)}<div class="sh-row">${shGo("item","حفظ","جارٍ الحفظ…")}${shBtn("edit-no","إلغاء")}${shAsk("item-del|"+i.id,"حذف","يختفي عند الجميع.","تأكيد الحذف")}</div></form>`}
/* the form hands it to somebody else: after that only they can change it, also for the owner of the space */
function shAway(){const p=document.querySelector("#sh-item .sh-away");if(!p)return;const s=document.querySelector("#sh-item [name=w]"),st=shS.st[(shS.edit||{}).p];
  p.hidden=!st||["all","keep",st.me].includes(s.value)}
/* what a press on a row does: opens it, or edits it */
function shSign(edit){return `<svg class="sh-sign" width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${edit?"M4 20h4L19 9l-4-4L4 16zM13 7l4 4":"m14 6-6 6 6 6"}"/></svg>`}
/* the owner's archived clients, under the list of the space */
function shArchive(p){
  if(p.role!=="owner")return "";const a=shS.arch;
  return `<div class="sh-arch">${shBtn("arch",a?"إخفاء المؤرشف":"العملاء المؤرشفون",p.id,"mini")}${shHere("arch")}${!a?"":!a.length?`<p class="note">لا يوجد عملاء مؤرشفون.</p>`:`<ul class="sh-list sh-items">${a.map(c=>`<li><div class="sh-open"><span class="sh-n">${shBdi(c.name)}</span></div>${shBtn("unarchive","استعادة",c.id,"mini",c.name)}</li>`).join("")}</ul>`}</div>`}

function shStage(id,to,msg,saved,undo){const f=shItem(id);if(!f)return;const from=f.i.stage,d=shS.drafts[id],rev=f.i.rev;
  /* my own change is not «changed meanwhile» for the words that wait in its form; somebody else's from before (was) still is */
  const ok=()=>{if(saved)saved();if(d&&d.rev===rev){if(d.was===rev)d.was++;d.rev++}if(msg)toast(msg,undo)};
  return shSave("stage","project_item_stage",{p_project:f.p,p_id:id,p_from:from,p_to:to},ok,()=>{const n=shItem(id);return !!n&&n.i.stage===to},id)}
function shGoTo(id){routeLeft();shClient=id;Object.assign(shS,{edit:null,ask:"",note:"",tab:"",arch:null});shRepaint();routeSync(true);scrollTo(0,0)}
const SH_TAB='[data-sh="tab"][aria-pressed="true"]';   // where the keyboard goes when the row it was on is gone
/* the undo of a delete: waits for the change that is running, and can be pressed again when it did not arrive */
async function shRestore(p,id,uid){while(shS.busy)await new Promise(r=>setTimeout(r,100));
  if(shS.uid!==uid)return;let ok=false;const yes=()=>{ok=true;toast("تمت الاستعادة")};
  await shSave("item-back","project_item_archive",{p_project:p,p_id:id,p_on:false},yes,()=>{if(shItem(id))yes();return ok});
  if(!ok&&shS.uid===uid)toast("لم تتم الاستعادة. اضغط للمحاولة مرة أخرى.",()=>shRestore(p,id,uid))}
/* saved: its form closes at once, before the list comes, so nothing more is typed in it. What was typed after it was sent (sent: shEditWords then) keeps it
   open, on the number that my save gave it. Known late, after an answer that was lost, another form may be open by then */
function shEdited(e,sent){if(sent&&sent!==shEditWords(e)){e.was=++e[e.what==="item"?"rev":"ver"];return}
  const open=shS.edit===e;shEditDrop(e);if(!open)return;
  shS.focus=`[data-sh="${e.what==="item"?"edit":"rename"}"]`+shKey(e.id);shRepaint()}
Object.assign(SH_ERR,{bad_who:"المسؤول لم يعد عضواً في المساحة. اختر شخصاً آخر.",bad_item:"العنوان أو الموعد غير صحيح.",bad_stage:"هذه المرحلة غير متاحة.",finished:"هذا العمل مكتمل. اضغط «تراجع» أولاً.",
  has_open:"على شريكك عمل مفتوح عند هذا العميل. ينتهي منه أو ينقله أولاً، ثم أرشف العميل."});
Object.assign(SH_DO,{
  open:id=>{shGoTo(id);shS.focus='[data-sh="all"]'},
  all:()=>{const id=shClient;shGoTo("");shS.focus='[data-sh="open"]'+shKey(id)},
  tab:id=>{shS.tab=id;shS.edit=null;shS.ask=""},
  rename:id=>{const me=id.endsWith("-me"),p=me?id.slice(0,-3):id,st=shS.st[p];if(st){shEditOpen(me?{what:"me",id,p,ver:0,was:0}:{what:"client",id,ver:st.version,was:st.version});shS.focus="#sh-rename [name=n]"}},
  edit:id=>{const f=shItem(id);if(f){shEditOpen({what:"item",id,p:f.p,rev:f.i.rev,was:f.i.rev});shS.focus="#sh-item [name=t]"}},
  "edit-no":()=>{const e=shS.edit;shS.ask="";shS.note="";if(!e)return;shEditDrop(e);shS.focus=`[data-sh="${e.what==="item"?"edit":"rename"}"]`+shKey(e.id)},
  finish:id=>{const f=shItem(id);if(!f||f.i.done_at)return;shS.from[id]=f.i.stage;shS.focus=SH_TAB;
    const uid=shS.uid,undo=async()=>{while(shS.busy)await new Promise(r=>setTimeout(r,100));if(shS.uid!==uid)return;await SH_DO.reopen(id);shRepaint()};undo.light=true;   // «المكتمل» has it too
    return shStage(id,f.i.kind==="video"?"delivered":"done",f.i.kind==="video"?"تم التسليم، وتجده في «المكتمل»":"تمت المهمة، وتجدها في «المكتمل»",null,undo)},
  reopen:async id=>{const f=shItem(id);if(!f||!f.i.done_at)return;shS.focus=SH_TAB;await shStage(id,f.i.kind==="video"?shS.from[id]||"doing":"todo","عاد إلى المفتوح");
    const n=shItem(id);if(n&&!n.i.done_at)delete shS.from[id]},   // the next delivery may be from another device
  arch:async()=>{if(shS.arch){shS.arch=null;return}shS.note="";shRepaint();
    try{const l=await shRpc("project_archived");shS.arch=l}catch(e){shSay(e.message==="net"?"لا يوجد اتصال. أعد المحاولة.":SH_ERR[e.message]);shS.at="arch"}},
  unarchive:id=>shSave("unarchive","project_archive",{p_project:id,p_on:false},()=>{shS.arch=(shS.arch||[]).filter(c=>c.id!==id);toast("تمت استعادة العميل")},()=>shS.list.some(p=>p.id===id))});
Object.assign(SH_YES,{
  archive:id=>shSave("archive","project_archive",{p_project:id,p_on:true},()=>{if(shClient===id)shGoTo("");toast("تمت الأرشفة")},()=>!shS.list.some(p=>p.id===id)),
  "item-del":id=>{const f=shItem(id),uid=shS.uid,gone=()=>{if(shS.drafts[id])shEditDrop(shS.drafts[id]);toast("تم الحذف",()=>shRestore(f.p,id,uid))};
    if(f)return shSave("item-del","project_item_archive",{p_project:f.p,p_id:id,p_on:true},gone,()=>{const x=!shItem(id);if(x)gone();return x},id)}});
/* a select that the server refused, or that was changed while another save was running, goes back to what is true */
document.addEventListener("change",async e=>{const id=e.target.dataset&&e.target.dataset.shstage;if(!id)return;
  const to=e.target.value;if(shS.busy)shWaitSay();else await shStage(id,to);shS.html="";shRepaint()});
document.addEventListener("submit",e=>{const f=e.target,ed=shS.edit,st=shS.st[shClient||ed&&(ed.p||ed.id)];if(!f.closest("#sh")||shS.busy||!st)return;   // busy: 44_shared.js says so
  const same=()=>{shS.note="";shEdited(shS.edit);toast("لم يتغير شيء");shRepaint()};   // not sent: the server would number it, and then refuse the next real edit
  if(f.dataset.shitem){const k=f.dataset.shitem,i=f.querySelector("input");shS.focus="#"+i.id;
    return shNew(shNewKey(k),i.id,i.value,{},"project_item_save",(id,name)=>({p_project:shClient,p_id:id,p_kind:k,p_title:name,p_assignees:[st.me]}))}
  const val=n=>f.elements[n].value.trim();if(!ed)return;const sent=shEditWords(ed);
  if(f.id==="sh-rename"&&ed.what==="me"){const name=val("n"),now=()=>{const s=shS.st[ed.p],m=s&&s.members.find(m=>m.id===s.me);return m?m.name:""};if(name===now())return same();
    return shSave("rename","project_member_name",{p_project:ed.p,p_name:name},()=>{shEdited(ed,sent);toast("تم حفظ الاسم")},()=>{const x=now()===name;if(x)shEdited(ed,sent);return x},ed.id)}
  if(f.id==="sh-rename"){const name=val("n");if(name===st.name&&ed.ver===st.version)return same();
    return shSave("rename","project_save",{p_id:ed.id,p_name:name,p_version:ed.ver},()=>{shEdited(ed,sent);toast("تم حفظ الاسم")},()=>{const x=shS.list.some(p=>p.id===ed.id&&p.name===name);if(x)shEdited(ed,sent);return x},shClient?"":ed.id)
      .then(()=>{const n=shS.st[ed.id];if(shS.edit===ed&&n&&n.version!==ed.ver){ed.ver=n.version;shRepaint()}})}
  if(f.id==="sh-item"){const x=shItem(ed.id);if(!x)return;const title=val("t"),due=val("d")||null,who=shPick(x.s,x.i,val("w")),key=l=>[...l].sort().join();
    if(title===x.i.title&&due===(x.i.due_on||null)&&key(who)===key(shHolders(x.s,x.i))&&ed.rev===x.i.rev)return same();
    return shSave("item","project_item_save",{p_project:x.p,p_id:x.i.id,p_kind:x.i.kind,p_title:title,p_assignees:who,p_due:due,p_rev:ed.rev},()=>{shEdited(ed,sent);toast("تم الحفظ")},
      ()=>{const n=shItem(ed.id),same=!!n&&n.i.title===title&&n.i.due_on===due&&key(n.i.assignees)===key(who);if(same)shEdited(ed,sent);return same},ed.id)
      .then(()=>{const n=shItem(ed.id);if(shS.edit===ed&&n&&n.i.rev!==ed.rev){ed.rev=n.i.rev;shRepaint()}})}});
