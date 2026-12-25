/* ===== one shared client: its videos and tasks (#115) =====
   The page of one client under the shared clients (41_shared.js), at #/shared/<id>. A video has one owner, a due date and a stage, and counts only when it
   is delivered. The server lets a person change what is on them, or on nobody (share_private.item), so the others' rows are to read.
   Function declarations only: 41_shared.js may draw before this file has run. */
function shItem(id){for(const [p,s] of Object.entries(shS.st))for(const i of s.items||[])if(i.id===id)return {p,s,i};return null}
function shStages(){return {todo:"لم يبدأ",doing:"قيد العمل",draft:"مسودة",changes:"تعديلات",delivered:"تم تسليمه",done:"تمت"}}
/* the owner first, then by who joined first (in a client the owner's row is the newest) */
function shActive(st){return st.members.filter(m=>!m.removed).sort((a,b)=>(b.role==="owner")-(a.role==="owner"))}
/* on me, or on nobody who is still here: the same rule as the server's */
function shMine(st,i){return i.assignees.includes(st.me)||!shActive(st).some(m=>i.assignees.includes(m.id))}
function shPerson(st,id){const m=st.members.find(x=>x.id===id);return m?shBdi(m.name):"عضو سابق"}
function shWho(st,i){const on=shActive(st).filter(m=>i.assignees.includes(m.id));return on.length?"على "+on.map(m=>shBdi(m.name)).join(" و"):"بلا مسؤول"}
function shDue(i){return !i.due_on?"بلا موعد":`${i.kind==="video"?"التسليم":"الموعد"} ${esc(fmtShort(i.due_on))}`}
function shOpenItems(st){return st.items.filter(i=>!i.done_at).sort((a,b)=>(a.due_on||"9999").localeCompare(b.due_on||"9999"))}
function shOpenCount(n){return n===0?"لا شيء مفتوح":n===1?"عمل واحد مفتوح":n===2?"عملان مفتوحان":n<=10?n+" أعمال مفتوحة":n+" عملاً مفتوحاً"}
/* a client in the list of its space */
function shClientRow(c){const st=shS.st[c.id],open=st?shOpenItems(st):[],n=open[0];
  return `<li><button type="button" class="sh-open" data-sh="open" data-id="${esc(c.id)}"><span class="sh-n">${shBdi(c.name)}</span>
    ${st?`<small>${shOpenCount(open.length)}</small>${n?`<small>التالي: ${shBdi(n.title)} · ${shWho(st,n)}${n.due_on?" · "+esc(fmtShort(n.due_on)):""}</small>`:""}`:""}</button></li>`}

function shClientView(){
  const c=shS.list.find(p=>p.id===shClient&&p.parent_id),st=c&&shS.st[c.id],back=shBtn("all","‹ كل العملاء","","mini sh-back");
  if(!st)return shCard(`<h2>هذا العميل غير متاح</h2><p>ربما أُرشف، أو لم تعد عضواً في مساحته، أو أنك دخلت بحساب آخر.</p>${shNote()}${shBtn("all","كل العملاء","","btn primary")}`);
  const open=shOpenItems(st),done=st.items.filter(i=>i.done_at).sort((a,b)=>b.done_at.localeCompare(a.done_at)),tab=shS.tab==="done"?"done":"open";
  const ed=shS.edit&&shS.edit.what==="client"&&shS.edit.id===c.id;
  return `<section class="section sh-client">${back}
    ${ed?`<form class="sh-form sh-ed" id="sh-rename"><label>اسم العميل<input id="sh-cn" maxlength="120" value="${esc(c.name)}" required></label><div class="sh-row">${shGo("rename","حفظ","جارٍ الحفظ…")}${shBtn("edit-no","إلغاء")}</div></form>`
      :`<div class="sh-head"><h2>${shBdi(c.name)}</h2><div class="sh-row">${shBtn("rename","تعديل الاسم",c.id,"mini")}${c.role==="owner"?shAsk("archive|"+c.id,"أرشفة","يختفي العميل عند الجميع، ويمكنك استعادته.","تأكيد الأرشفة"):""}</div></div>`}
    ${shNote()}
    <div class="segs sh-switch" role="group" aria-label="أي عمل">${[["open","المفتوح",open.length],["done","المكتمل",done.length]].map(([k,n,q])=>`<button type="button" data-sh="tab" data-id="${esc(k)}" aria-pressed="${k===tab}">${n} ${q}</button>`).join("")}</div>
    ${tab==="done"?done.length?`<ul class="sh-list sh-items">${done.map(i=>shDoneRow(st,i)).join("")}</ul>`:`<p class="note">لم يكتمل شيء بعد.</p>`
      :[["video","الفيديوهات","إضافة فيديو عليك…","عنوان الفيديو الجديد"],["task","المهام","إضافة مهمة عليك…","عنوان المهمة الجديدة"]].map(([k,h,ph,l])=>{const rows=open.filter(i=>i.kind===k);
        return `<h3>${h}</h3>${rows.length?`<ul class="sh-list sh-items">${rows.map(i=>shItemRow(st,i)).join("")}</ul>`:""}
          <form class="sh-add" data-shitem="${esc(k)}"><input id="sh-new-${esc(k)}" maxlength="200" aria-label="${l}" placeholder="${ph}" required>${shGo(k,"إضافة","جارٍ الحفظ…",k==="video"&&!shS.edit?"btn primary":"btn")}</form>`}).join("")}</section>`}
function shItemRow(st,i){
  const mine=shMine(st,i),S=shStages(),late=i.due_on&&i.due_on<today(),v=i.kind==="video";
  if(mine&&shS.edit&&shS.edit.what==="item"&&shS.edit.id===i.id)return `<li>${shItemForm(st,i)}</li>`;
  const text=`<span class="sh-n">${shBdi(i.title)}</span><small>${shWho(st,i)} · <span${late?' class="sh-late"':""}>${shDue(i)}${late?" (متأخر)":""}</span></small>`;
  return `<li>${mine?`<button type="button" class="sh-open" data-sh="edit" data-id="${esc(i.id)}" title="تعديل">${text}</button>`:`<div class="sh-open">${text}</div>`}
    ${mine?`<span class="sh-acts">${v?`<select id="sh-st-${esc(i.id)}" data-shstage="${esc(i.id)}" aria-label="مرحلة ${esc(i.title)}">${["todo","doing","draft","changes"].map(k=>`<option value="${esc(k)}"${k===i.stage?" selected":""}>${S[k]}</option>`).join("")}</select>`:""}
      ${shBtn("finish",v?"تم التسليم":"تمت",i.id)}</span>`:`<small class="sh-stage">${v?S[i.stage]||"":"مفتوحة"}</small>`}</li>`}
function shDoneRow(st,i){const S=shStages();
  return `<li><div class="sh-open"><span class="sh-n">${shBdi(i.title)}</span><small>${i.kind==="video"?"فيديو":"مهمة"} · ${S[i.stage]||""} ${esc(fmtShort(i.done_on))} · ${shPerson(st,i.done_by)}</small></div>${shMine(st,i)?shBtn("reopen","تراجع",i.id,"mini"):""}</li>`}
/* what I typed stays when the partner saved first: theirs is shown beside it, and saving again is on purpose */
function shItemForm(st,i){
  const v=i.kind==="video",all=shActive(st),every=all.length>1&&all.every(m=>i.assignees.includes(m.id)),e=shS.edit;
  return `<form class="sh-form sh-ed" id="sh-item"><label>العنوان<input id="sh-it" maxlength="200" value="${esc(i.title)}" required></label>
    <div class="sh-two"><label>المسؤول<select id="sh-iw">${all.map(m=>`<option value="${esc(m.id)}"${!every&&i.assignees[0]===m.id?" selected":""}>${esc(m.name)}</option>`).join("")}${!v&&all.length>1?`<option value="all"${every?" selected":""}>الجميع، ويكفي أن ينجزها واحد</option>`:""}</select></label>
    <label>${v?"موعد التسليم":"الموعد"}<input id="sh-id" type="date" value="${esc(i.due_on||"")}"></label></div>
    ${e.was!==i.rev?`<p class="note">الجديد من شريكك: ${shBdi(i.title)} · ${shWho(st,i)} · ${shDue(i)}</p>`:""}
    <div class="sh-row">${shGo("item","حفظ","جارٍ الحفظ…")}${shBtn("edit-no","إلغاء")}${shAsk("item-del|"+i.id,"حذف","يختفي عند الجميع.","تأكيد الحذف")}</div></form>`}
/* the owner's archived clients, under the list of the space */
function shArchive(p){
  if(p.role!=="owner")return "";const a=shS.arch;
  return `<div class="sh-arch">${shBtn("arch",a?"إخفاء المؤرشف":"العملاء المؤرشفون",p.id,"mini")}${!a?"":!a.length?`<p class="note">لا يوجد عملاء مؤرشفون.</p>`:`<ul class="sh-list sh-items">${a.map(c=>`<li><div class="sh-open"><span class="sh-n">${shBdi(c.name)}</span></div>${shBtn("unarchive","استعادة",c.id,"mini")}</li>`).join("")}</ul>`}</div>`}

function shStage(id,to,msg){const f=shItem(id);if(!f)return;const from=f.i.stage;
  return shSave("stage","project_item_stage",{p_project:f.p,p_id:id,p_from:from,p_to:to},()=>msg&&toast(msg),()=>{const n=shItem(id);return !!n&&n.i.stage===to})}
function shGoTo(id){shClient=id;Object.assign(shS,{edit:null,ask:"",note:"",tab:"",arch:null});shRepaint();routeSync(true);scrollTo(0,0)}
Object.assign(SH_ERR,{bad_who:"المسؤول لم يعد عضواً في المساحة. اختر شخصاً آخر.",bad_item:"العنوان أو الموعد غير صحيح.",bad_stage:"هذه المرحلة غير متاحة.",finished:"هذا العمل مكتمل. اضغط «تراجع» أولاً.",
  has_open:"على شريكك عمل مفتوح عند هذا العميل. ينتهي منه أو ينقله أولاً، ثم أرشف العميل."});
Object.assign(SH_DO,{
  open:id=>{shGoTo(id);shS.focus='[data-sh="all"]'},
  all:()=>{const id=shClient;shGoTo("");shS.focus='[data-sh="open"]'+shKey(id)},
  tab:id=>{shS.tab=id;shS.edit=null;shS.ask=""},
  rename:id=>{shS.edit={what:"client",id};shS.focus="#sh-cn"},
  edit:id=>{const f=shItem(id);if(f){shS.edit={what:"item",id,rev:f.i.rev,was:f.i.rev};shS.ask="";shS.focus="#sh-it"}},
  "edit-no":()=>{const e=shS.edit;shS.edit=null;shS.ask="";shS.note="";if(e)shS.focus=`[data-sh="${e.what==="item"?"edit":"rename"}"]`+shKey(e.id)},
  finish:id=>{const f=shItem(id);if(f)return shStage(id,f.i.kind==="video"?"delivered":"done",f.i.kind==="video"?"تم التسليم. للتراجع افتح «المكتمل»":"تمت المهمة. للتراجع افتح «المكتمل»")},
  reopen:id=>{const f=shItem(id);if(f)return shStage(id,f.i.kind==="video"?"doing":"todo","عاد إلى المفتوح")},
  arch:async()=>{if(shS.arch){shS.arch=null;return}
    try{const l=await shRpc("project_archived");shS.arch=l;shS.note=""}catch(e){shS.note=e.message==="net"?"لا يوجد اتصال. أعد المحاولة.":SH_ERR[e.message]}},
  unarchive:id=>shSave("unarchive","project_archive",{p_project:id,p_on:false},()=>{shS.arch=(shS.arch||[]).filter(c=>c.id!==id);toast("تمت استعادة العميل")},()=>shS.list.some(p=>p.id===id))});
Object.assign(SH_YES,{
  archive:id=>shSave("archive","project_archive",{p_project:id,p_on:true},()=>{shGoTo("");toast("تمت الأرشفة")},()=>!shS.list.some(p=>p.id===id)),
  "item-del":id=>{const f=shItem(id);if(f)return shSave("item-del","project_item_archive",{p_project:f.p,p_id:id,p_on:true},()=>{shS.edit=null;toast("تم الحذف",()=>shSave("item-back","project_item_archive",{p_project:f.p,p_id:id,p_on:false},()=>toast("تمت الاستعادة")))},()=>!shItem(id))}});
/* a select that the server refused, or that was changed while another save was running, goes back to what is true */
document.addEventListener("change",async e=>{const id=e.target.dataset&&e.target.dataset.shstage;if(!id)return;
  const to=e.target.value;if(!shS.busy)await shStage(id,to);shS.html="";shRepaint()});
document.addEventListener("submit",e=>{const f=e.target,st=shS.st[shClient];if(!f.closest("#sh")||shS.busy||!st)return;
  if(f.dataset.shitem){const k=f.dataset.shitem,i=f.querySelector("input");shS.focus="#"+i.id;
    return shNew(k,i.id,i.value,{},"project_item_save",(id,name)=>({p_project:shClient,p_id:id,p_kind:k,p_title:name,p_assignees:[st.me]}))}
  if(f.id==="sh-rename")return shSave("rename","project_save",{p_id:shClient,p_name:$("#sh-cn").value.trim(),p_version:st.version},()=>{shS.edit=null;toast("تم حفظ الاسم")});
  if(f.id==="sh-item"){const x=shItem(shS.edit.id);if(!x)return;const w=$("#sh-iw").value,title=$("#sh-it").value.trim(),due=$("#sh-id").value||null,ed=shS.edit;
    return shSave("item","project_item_save",{p_project:x.p,p_id:x.i.id,p_kind:x.i.kind,p_title:title,p_assignees:w==="all"?shActive(x.s).map(m=>m.id):[w],p_due:due,p_rev:ed.rev},
      ()=>{shS.edit=null;toast("تم الحفظ")},()=>{const n=shItem(ed.id);const same=!!n&&n.i.title===title&&n.i.due_on===due;if(same)shS.edit=null;return same})
      .then(()=>{const n=shItem(ed.id);if(shS.edit===ed&&n&&n.i.rev!==ed.rev){ed.rev=n.i.rev;shRepaint()}})}});
