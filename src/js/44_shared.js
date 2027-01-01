/* ===== the shared clients (#115) =====
   Projects shared between accounts, in Supabase (supabase/space/schema.sql): a space is a project, and each client in it is a project under it.
   Whoever is in the space sees every client in it. The section needs an account but no notebook: someone who was invited opens the same page and sees
   only this (shAlone). Nothing here reads or writes the notebook, and the private clients (34_clients.js) never come here.
   What the others wrote goes through esc() like everything else. */
var shS={uid:null,      // whose rows are on the screen
  list:null, st:{},      // project_list, and project_state of each space
  inv:null,              // {token, info}: the opened invite; info null = the link is dead
  used:"", left:"",      // the invite that was accepted, and the space I left myself
  typed:{},              // what is typed in every box and not saved yet, by the box's id: it outlives the box
  drafts:{},             // {id: edit}: the forms that were opened and neither saved nor cancelled (45_shared_client.js)
  kept:null,             // the session ended: {uid, typed, drafts, ids, edit} wait for the same person
  from:{},               // {id: the stage a video had before I finished it}
  checks:[],             // after a save with no answer, or one refused because it may be there already: [{yes}]: did it happen after all?
  noteOf:null,           // the check whose save the note is about: only that one takes it back
  edit:null, tab:"", arch:null,   // of one client's page (45_shared_client.js), and the archived ones
  off:"", note:"", at:"", seen:"", told:"",   // note: what went wrong, at: the line or row it is about ("" = the top), seen: the last one that was in sight, told: the last one a message said
  busy:"", panel:"", ask:"", link:{}, ids:{}, focus:"", html:""};
const SH_POLL=4000, SH_POLL_MAX=30000;
const SH_ERR={
  net:"لا يوجد رد، ولا نعرف هل تم الحفظ. أعد المحاولة، ولن يتكرر.",
  server:"تعذّر الحفظ بسبب مشكلة في الخادم. أعد المحاولة بعد قليل.",
  other:"دخل حساب آخر من تبويب آخر، فتعذّر الحفظ.",
  auth:"انتهت الجلسة. سجّل الدخول للمتابعة.",
  not_signed_in:"انتهت الجلسة. سجّل الدخول للمتابعة.",
  changed:"تغيّر هذا قبل لحظات، فلم يتم الحفظ. راجع الجديد ثم أعد المحاولة.",
  gone:"هذا لم يعد موجوداً.",
  not_yours:"هذا التعديل ليس متاحاً لك.",
  not_owner:"هذا لصاحب المساحة فقط. وأول عميل يضيفه صاحب المساحة.",
  not_member:"لم تعد عضواً في هذه المساحة.",
  name_taken:"هذا الاسم مستخدم في المساحة. اكتب اسماً مختلفاً.",
  bad_text:"الاسم فارغ أو طويل جداً.",
  invite_dead:"لم تعد الدعوة صالحة. اطلب رابطاً جديداً.",
  full:"اكتملت المساحة: 10 أعضاء.",
  too_many:"وصلت إلى أكبر عدد مسموح.",
  not_yet:"هذا غير متاح على الخادم بعد. أعد المحاولة لاحقاً.",   // the page is newer than the database, which is updated by hand
  owner_stays:"صاحب المساحة لا يخرج منها."};
const shBdi=s=>`<bdi>${esc(s)}</bdi>`;
const shDay=s=>esc(fmtShort(ymd(new Date(s))));
const shCount=n=>n===0?"لا عملاء بعد":n===1?"عميل واحد":n===2?"عميلان":n%100>=3&&n%100<=10?n+" عملاء":n+" عميلاً";
const shSpaces=()=>shS.list.filter(p=>!p.parent_id);
const shOpenInvite=st=>st.invite&&new Date(st.invite.expires_at)>new Date()?st.invite:null;

/* ---------- asking the server ---------- */
async function shAnswer(r){
  if(r.ok){if(r.status===204)return null;try{return await r.json()}catch(_){throw new Error("net")}}
  const j=await r.json().catch(()=>null);if(j&&j.code==="PGRST202")throw new Error("not_yet");throw Object.assign(new Error(r.status!==429&&r.status<500&&j&&SH_ERR[j.message]?j.message:"server"),{wait:sbWait(r)})}
async function shRpc(fn,args){const uid=sbSess&&sbSess.user.id;let r;
  try{r=await sbRest("rpc/"+fn,{method:"POST",body:JSON.stringify(args||{})})}catch(e){throw Object.assign(new Error(e.message==="auth"?"auth":sbOther||sbSess&&sbSess.user.id!==uid?"other":"net"),{wait:e.wait})}
  return shAnswer(r)}
/* what an invite says; the only call that works before signing in */
async function shPeek(token){let r;
  try{r=await sbFetch(SB_URL+"/rest/v1/rpc/project_invite_peek",{method:"POST",cache:"no-store",headers:{"apikey":SB_KEY,"Content-Type":"application/json"},body:JSON.stringify({p_token:token})})}catch(_){throw new Error("net")}
  return shAnswer(r)}
/* a message that is not about one line or row: at the top */
const shSay=note=>{shS.note=note;shS.at="";shS.noteOf=null};
/* drawn at once: a form of the last account must not be there to send in the name of the next, nor a message made of its data.
   mine: the session ended, and nobody signed out here. What was typed is off the page too, and comes back if the same person signs in (shPullOnce) */
const shForget=mine=>{if(mine&&shS.uid)shS.kept={uid:shS.uid,typed:shS.typed,drafts:shS.drafts,ids:shS.ids,edit:shS.edit,panel:shS.panel};
  Object.assign(shS,{uid:null,list:null,st:{},off:"",note:"",at:"",panel:"",ask:"",link:{},ids:{},typed:{},drafts:{},from:{},checks:[],noteOf:null,edit:null,tab:"",arch:null});shRepaint()};
/* the session ended. In the beta the notebook's own sign-in opens over the page */
function shOver(){if(sbDb()){sbNeedLogin();return}
  sbSess=null;sbLS.set(SB_SESS,null);shForget(true);shSay(SH_ERR.auth)}
/* a dead link may be the one I came in with, and the only one I kept. For a member the server answers with the space, for anybody else that it is
   dead: nobody can join with it any more, so the name is never used */
async function shMyLink(inv){let mine=null;
  try{mine=await shRpc("project_invite_accept",{p_token:inv.token,p_name:"-"})}catch(e){if(e.message!=="invite_dead")throw e}
  inv.asked=true;
  if(mine&&shInvite===inv.token){shS.used=inv.token;SH_DO.home();toast("أنت عضو في هذه المساحة بالفعل")}}
async function shPullOnce(){
  try{
    if(shInvite&&(!shS.inv||shS.inv.token!==shInvite)){const token=shInvite,info=await shPeek(token);if(token===shInvite)shS.inv={token,info}}
    sbAdopt();if(sbOther&&!sbDb()){shForget();sbAdopt()}   // someone else signed in from another tab: their spaces, not a mix
    if(sbSess&&shInvite&&shS.inv&&!shS.inv.info&&!shS.inv.asked)await shMyLink(shS.inv);
    if(sbSess){
      const uid=shS.uid=sbSess.user.id,kept=shS.kept;shS.kept=null;if(kept&&kept.uid===uid)Object.assign(shS,kept);
      const list=await shRpc("project_list"),st={};
      const todo=list.filter(p=>{const old=shS.st[p.id];if(old&&old.rev===p.rev){st[p.id]=old;return false}return true});
      /* one that cannot be read keeps its last copy and does not stop the others; no connection, or asked to wait: the rest is left for the next time */
      let bad=null;const keep=p=>{if(shS.st[p.id])st[p.id]=shS.st[p.id]};
      await Promise.all(Array.from({length:6},async()=>{for(let p;shS.uid===uid&&(p=todo.shift());)try{st[p.id]=await shRpc("project_state",{p_project:p.id})}catch(e){
        if(["auth","not_member","other"].includes(e.message)){todo.length=0;throw e}
        bad=e;keep(p);if(e.message==="net"||e.wait)todo.splice(0).forEach(keep)}}));
      if(!sbSess||sbSess.user.id!==uid||shS.uid!==uid)return;   // signed out while this was on its way
      if(bad&&list.some(p=>!p.parent_id&&!st[p.id])){Object.assign(shS.st,st);throw bad}   // a space itself is missing: what did arrive is kept for the next time
      if(shS.left&&!shS.busy&&list.some(p=>p.id===shS.left))shS.left="";   // still in it, or in it again
      const lost=(shS.list||[]).find(p=>!p.parent_id&&p.id!==shS.left&&!list.some(q=>q.id===p.id));
      shS.list=list;shS.st=st;shLanded();
      for(const c of shS.checks.splice(0))if(c.yes()&&shS.noteOf===c)shS.note="";   // not the note of something that was pressed since
      const words=shEditGone(!!lost);
      if(lost)shSay(`لم تعد مساحة «${shBdi(lost.name)}» متاحة لك: أزالك صاحبها منها أو أغلقها.${words}`);
      if(bad)throw bad}
    else if(shS.uid)shForget(true);
    shS.off="";shWait=SH_POLL}
  catch(e){
    if(e.message==="auth"){if(shS.uid)shOver()}   // else they signed out themselves while it was on its way
    else if(e.message!=="not_member"&&e.message!=="other"){shS.off=e.message==="net"?"net":"server";shWait=Math.max(Math.min(shWait*2,SH_POLL_MAX),e.wait||0)}}}   // not_member: removed between the two calls, the next list says so
let shT=null,shNow=null,shWait=SH_POLL;
const shOn=()=>SB_URL&&view==="shared"&&(shAlone||!ghScreen)&&!document.hidden;
/* fresh: after a save, an answer that was already on its way may be from before it, so ask again */
async function shPull(fresh){
  while(shNow){await shNow;if(!fresh)return}
  clearTimeout(shT);shT=null;shNow=shPullOnce();await shNow;shNow=null;
  clearTimeout(shT);shT=shOn()?setTimeout(()=>{shT=null;shPull()},shWait):null;
  shRepaint();ibxRefresh()}
/* a new client or space whose save arrived, also when its answer was lost: its line is emptied, unless other words were typed meanwhile */
function shLanded(){for(const [k,d] of Object.entries(shS.ids))if(shS.list.some(p=>p.id===d.id)||shItem(d.id)){
  delete shS.ids[k];const i=document.getElementById(d.input);if(i&&i.value.trim()===d.name)i.value="";
  if((shS.typed[d.input]||"").trim()===d.name)delete shS.typed[d.input];
  if(k==="space"&&shClient){shClient="";routeSync(false)}   // made after losing the space of the client in the address: it opens on its own list
  if(d.note&&shS.note===d.note&&shS.at===k)shS.note="";toast(`تمت إضافة «${d.name}»`)}}   // the note may be about something pressed since
/* sent again after an answer that was lost, a save is refused with these: the list says which it was */
const SH_MAYBE=["net","server","changed","gone","not_yours"];
/* one change at a time. what = which button is working; check(): with no answer, does the list say that it happened? */
async function shSave(what,fn,args,ok,check,at){
  at=at||"";if(shS.busy)return;shS.busy=what;
  if(shS.note===shS.seen||shS.at===at){shS.note="";shS.at=at}   // an error about something else that was not seen yet stays
  shRepaint();
  try{const r=await shRpc(fn,args);if(ok)ok(r);await shPull(true)}
  catch(e){
    if(e.message==="auth"){if(shS.uid)shOver()}
    else{if(e.message==="invite_dead"&&shS.inv)shS.inv.info=null;
      if(e.message!=="other"){shS.note=SH_ERR[e.message];shS.at=at;const c=check&&SH_MAYBE.includes(e.message)?{yes:check}:null;shS.noteOf=c;if(c)shS.checks.push(c);if(shS.ids[what])shS.ids[what].note=shS.note}
      if(e.message==="changed"){const old=shS.st[args.p_project||args.p_id];if(old)old.rev=null}   // our copy is old, whatever the list says: read it again
      await shPull(true);if(e.message==="other")shSay(SH_ERR.other);
      /* they went to another page meanwhile: a save that failed is not kept for when they come back */
      if(view!=="shared"&&shS.note){const x=document.createElement("div");x.innerHTML=shS.note;toast(x.textContent)}}}
  shS.busy="";shEditGone();shRepaint()}
/* sent again with the same words it keeps its id, so a save whose answer was lost never makes two */
function shNew(key,input,name,args,fn,make){name=name.trim();
  const d=shS.ids[key],id=d&&d.name===name?d.id:crypto.randomUUID();shS.ids[key]={id,name,input};
  return shSave(key,fn||"project_save",make?make(id,name):{p_id:id,p_name:name,...args},null,()=>!shS.ids[key],key)}
const shWaitSay=()=>{if(window.toastUndo&&!window.toastUndo.fn.light&&!$("#toast").hidden)return;   // the undo of a delete is the only way back; light: there is another
  toast("انتظر حتى يكتمل الحفظ، ثم اضغط مرة أخرى")};

/* ---------- drawing ---------- */
/* about: which one it is about, for who hears the button and does not see its row */
const shBtn=(act,label,id="",cls="btn",about="")=>`<button type="button" class="${cls}" data-sh="${act}" data-id="${esc(id)}"${about?` aria-label="${label}: ${esc(about)}"`:""}>${label}</button>`;
const shGo=(what,label,busy,cls="btn primary")=>`<button class="${cls}" type="submit" id="sh-go-${esc(what)}" aria-disabled="${shS.busy===what}">${shS.busy===what?busy:label}</button>`;
/* «sure?» in place, before anything that takes something from somebody */
const shAsk=(key,label,q,yes,about)=>shS.ask===key?`<span class="sh-ask"><span>${q}</span>${shBtn("yes",yes,key,"btn danger")}${shBtn("no","إلغاء",key)}</span>`:shBtn("ask",label,key,"mini",about);
/* the switch at the top of the two clients pages */
function shSwitch(on){if(!shS||!SB_URL||shAlone)return "";
  return `<div class="segs sh-switch" role="group" aria-label="أي عملاء">${[["clients","عملائي"],["shared","المشتركون"]].map(([k,n])=>`<button type="button" data-nav="${esc(k)}" aria-pressed="${k===on}">${n}</button>`).join("")}</div>`}
/* what went wrong, once: in the line or the row it is about when that is on the page (shHere), else at the top */
const shHere=at=>shS.note&&shS.at===at?`<p class="sh-warn" role="alert">${shS.note}</p>`:"";
const shNote=(placed,none)=>(shS.note&&!placed?`<p class="sh-warn" role="alert">${shS.note}</p>`:"")+
  (shS.off?`<p class="sh-warn" role="status">${shS.off==="net"?"لا يوجد اتصال.":"الخادم لا يستجيب الآن."} ${shS.list&&!none?"المعروض آخر نسخة وصلت، وسيظهر الجديد تلقائياً.":"تتكرر المحاولة تلقائياً."}</p>`:"");
/* the beta signs in with its own window, over this page */
const shLogin=label=>document.getElementById("bt-login")?"":`<form class="sh-form" id="sh-login">
  <label>البريد الإلكتروني<input id="sh-email" type="email" dir="ltr" autocomplete="username" required></label>
  <label>كلمة المرور<input id="sh-pw" type="password" dir="ltr" autocomplete="current-password" required></label>
  ${shGo("login",label,"جارٍ الدخول…")}</form>`;
const shMe=`<label>اسمك كما يعرفه شريكك<input id="sh-me" maxlength="40" autocomplete="given-name" required><small>يظهر لكل من في المساحة، ويمكنك تغييره لاحقاً.</small></label>`;
const shAccount=()=>sbSess&&!sbDb()?`<p class="note sh-acc"><span>الحساب: <bdi dir="ltr">${esc(sbSess.user.email)}</bdi></span>${shBtn("logout","تسجيل الخروج","","mini")}</p>`:"";
const shCard=x=>`<section class="section sh-card">${x}</section>`;
function shView(){
  const body=!SB_URL?shCard(`<p>العملاء المشتركون غير متاحين في هذه النسخة.</p>`):
    shInvite?shInviteView():
    !sbSess?shCard(`<h2>${shAlone?"تسجيل الدخول":"العملاء المشتركون"}</h2><p>عملاء تعمل عليهم مع شريكك، ويراهم كلاكما. الدخول بحسابك.</p>${shNote()}${shLogin("دخول")}<p class="note">ليس لديك حساب؟ اطلبه من مالك، فهو من ينشئ الحسابات.</p>`):
    !shS.list?shCard(shNote()||`<p>جارٍ التحميل…</p>`)+shAccount():
    !shSpaces().length?shCard(`<h2>مساحة مشتركة جديدة</h2><p>مكان واحد لعملاء تعمل عليهم مع شريكك. بعدها ترسل إليه رابط الدعوة.</p>${shNote()}
      <form class="sh-form" id="sh-create"><label>اسم المساحة<input id="sh-name" maxlength="120" placeholder="مثال: عملاء الفيديو" required></label>${shMe}
      ${shGo("space","إنشاء المساحة","جارٍ الحفظ…")}</form><p class="note">دعاك شخص؟ افتح الرابط الذي أرسله إليك.</p>`)+shAccount():
    shClient?shClientView():
    shSpacesView()+shAccount();
  return `<div id="sh" aria-busy="${!!shS.busy}">${shSwitch("shared")}${body}${shAlone?`<p class="note sh-acc"><span>لديك دفتر على GitHub؟</span>${shBtn("notebook","توصيل الدفتر","","mini")}</p>`:""}</div>`}
function shSpacesView(){const all=shSpaces().map(shSpace).join("");return shNote(shS.at==="arch"&&shSpaces().some(p=>p.role==="owner")||shSpaces().some(p=>shS.at==="c"+p.id)||!!shNamed()&&shS.at===shNamed())+all}
function shInviteView(){
  const v=shS.inv&&shS.inv.token===shInvite?shS.inv:null;
  if(!v||!v.info&&sbSess&&!v.asked)return shCard(shNote()||`<p>جارٍ فتح الدعوة…</p>`);   // asked: only then is it known not to be mine (shMyLink)
  if(!v.info)return shCard(`<h2>هذا الرابط لم يعد صالحاً</h2><p>تم استخدامه أو إلغاؤه أو انتهت مدته. ${sbSess?"اطلب":"إن كنت قبلته من قبل، فسجّل الدخول لتفتح مساحتك. وإلا فاطلب"} رابطاً جديداً ممن أرسله.</p>${shBtn("home","متابعة","","btn primary")}`);
  const {by,project,expires_at}=v.info,mine=shS.list&&shSpaces().find(p=>p.role==="owner"&&shS.st[p.id].invite&&+new Date(shS.st[p.id].invite.expires_at)===+new Date(expires_at));
  if(mine)return shCard(`<h2>هذا رابطك إلى ${shBdi(project)}</h2><p>أرسله إلى شريكك ليفتحه بحسابه. ما زال صالحاً حتى ${shDay(expires_at)}.</p>${shBtn("home","متابعة","","btn primary")}`);
  return shCard(`<p class="sh-by">دعوة من ${shBdi(by)} إلى مساحة</p><h2>${shBdi(project)}</h2>
    <dl><dt>سترى وتكتب في</dt><dd>عملاء هذه المساحة وعملها</dd><dt>لن ترى</dt><dd>أي شيء آخر من دفتر ${shBdi(by)}، ولن يرى أحد دفترك</dd></dl>${shNote()}
    ${sbSess?`<form class="sh-form" id="sh-join">${shMe}${sbDb()?`<p class="note">ستنضم بحساب <bdi dir="ltr">${esc(sbSess.user.email)}</bdi>. إن لم يكن حسابك، فاخرج منه أولاً من «حسابي».</p>`:""}<div class="sh-row">${shGo("join","قبول الدعوة","جارٍ الحفظ…")}${shBtn("home","ليس الآن")}</div></form>`
      :`${shLogin("متابعة")}<p class="note">الحساب ليعرف كل منكما من كتب ماذا. ليس لديك حساب؟ اطلبه من مالك، فهو من ينشئ الحسابات.</p>`}
    <p class="note">الدعوة لشخص واحد، وصالحة حتى ${shDay(expires_at)}.</p>`)+shAccount()}
function shSpace(p){
  const st=shS.st[p.id],cl=shS.list.filter(c=>c.parent_id===p.id),on=st.members.filter(m=>!m.removed),others=on.filter(m=>m.id!==st.me),open=shS.panel===p.id;
  return `<section class="section sh-space" data-space="${esc(p.id)}"><div class="sh-head">${shNamed()===p.id?shNameForm("اسم المساحة",p.name,120,st.version):`<div><h2>${shBdi(p.name)}</h2><p class="note">${shCount(cl.length)} · ${others.length?"أنت و"+others.map(m=>shBdi(m.name)).join(" و"):"أنت فقط حتى الآن"}${shEditKept(p.id)?" · تعديل غير محفوظ":""}</p></div>`}
      <div class="sh-row">${p.role==="owner"&&shNamed()!==p.id?shBtn("rename","تعديل الاسم",p.id,"mini",p.name):""}<button type="button" class="btn" data-sh="panel" data-id="${esc(p.id)}" aria-expanded="${open}">الأعضاء والرابط</button></div></div>
    ${open?shPanel(p,st,on):""}
    ${cl.length?`<ul class="sh-list">${cl.map(shClientRow).join("")}</ul>`:""}
    ${cl.length||p.role==="owner"?`<form class="sh-add" data-shadd="${esc(p.id)}"><input id="sh-c-${esc(p.id)}" maxlength="120" aria-label="اسم العميل الجديد" placeholder="إضافة عميل…" required>${shGo("c"+p.id,"إضافة","جارٍ الحفظ…",shS.panel||shSpaces().length>1?"btn":"btn primary")}</form>${shHere("c"+p.id)}
      <p class="note">يراه كل من في المساحة.${shAlone?"":" العميل الخاص بك أضفه في «عملائي»."}</p>`:`<p class="note">يضيف صاحب المساحة أول عميل، وبعدها يمكنك الإضافة.</p>`}${shSpaces().find(x=>x.role==="owner")===p?shArchive(p):""}</section>`}
/* the open work that is only on this person: whoever goes leaves it on nobody (#115) */
function shLeft(p,who){const n=shS.list.filter(c=>c.parent_id===p.id&&shS.st[c.id]).reduce((n,c)=>n+shOpenItems(shS.st[c.id]).filter(i=>shHolders(shS.st[c.id],i).join()===who).length,0);
  const more=shS.list.some(c=>c.parent_id===p.id&&!shS.st[c.id]);
  return n?` وسيبقى بلا مسؤول: ${shOpenCount(n)}${more?"، وربما أكثر، فلم يصل عمل بعض العملاء بعد":""}.`:more?" وقد يبقى عمل بلا مسؤول، فلم يصل عمل بعض العملاء بعد.":""}
function shPanel(p,st,on){
  const own=p.role==="owner",inv=shOpenInvite(st),l=inv&&shS.link[p.id],link=l&&+new Date(l.until)===+new Date(inv.expires_at)?l.url:"";
  const main=shNamed()?"btn":"btn primary",mine=p.id+"-me",form=shNamed()===mine;
  return `<div class="sh-panel"><h3>الأعضاء</h3><ul>${on.map(m=>`<li><span>${shBdi(m.name)} <small>${m.role==="owner"?"صاحب المساحة":"شريك منذ "+shDay(m.joined_at)}${m.id===st.me?" · أنت":""}${m.id===st.me&&!form&&shEditKept(mine)?" · تعديل غير محفوظ":""}</small></span>${m.id!==st.me?"":form?shNameForm("اسمك في هذه المساحة",m.name,40,shS.edit.was):shBtn("rename","تعديل اسمي",mine,"mini")}
      ${own&&m.id!==st.me?shAsk("remove|"+p.id+"|"+m.id,"إزالة",`لن يرى ${shBdi(m.name)} هذه المساحة بعدها.${shLeft(p,m.id)}`,"تأكيد الإزالة",m.name):!own&&m.id===st.me&&!form?shAsk("leave|"+p.id,"مغادرة",`لن ترى هذه المساحة بعدها.${shLeft(p,m.id)}`,"تأكيد المغادرة"):""}</li>`).join("")}</ul>
    ${own?`<h3>رابط الدعوة</h3><p>يحتاج شريكك إلى حساب أولاً. مالك هو من ينشئ الحسابات.</p>${link?`<p>لشخص واحد، وصالح حتى ${shDay(inv.expires_at)}.</p><input class="sh-link" id="sh-link" dir="ltr" readonly aria-label="رابط الدعوة" value="${esc(link)}">
        <div class="sh-row">${shBtn("copy","نسخ الرابط",p.id,main)}${shAsk("unlink|"+p.id,"إلغاء الرابط","لن يعمل الرابط بعدها.","تأكيد الإلغاء")}</div>`
      :inv?`<p>يوجد رابط صالح حتى ${shDay(inv.expires_at)}. الرابط يظهر مرة واحدة، وإنشاء رابط جديد يلغي القديم.</p><div class="sh-row">${shBtn("invite","رابط جديد",p.id,main)}${shAsk("unlink|"+p.id,"إلغاء الرابط","لن يعمل الرابط بعدها.","تأكيد الإلغاء")}</div>`
      :`<p>لشخص واحد، وصالح لمدة 7 أيام.</p>${shBtn("invite","إنشاء رابط دعوة",p.id,main)}`}`:""}</div>`}
/* the boxes a person types in. An id says whose words it holds (which client, which item), so they never land in another one's box */
const SH_BOXES="#sh input:not([readonly]),#sh form select";
document.addEventListener("input",e=>{if(e.target.matches(SH_BOXES)&&e.target.id!=="sh-pw")shS.typed[e.target.id]=e.target.value;shAway()});
/* draws only what changed, and keeps what is being typed and where the keyboard is */
function shPaint(v){
  if(!shS)return;   // the first render runs before this file
  if(shOn()&&!shT&&!shNow)shPull();
  const html=shView(),old=v.querySelector("#sh");
  if(!old||shS.html!==html){
    const vals={...shS.typed};if(old)for(const e of v.querySelectorAll(SH_BOXES))vals[e.id]=e.value;   // on the page: also what was not touched, and the password
    const a=old&&old.contains(document.activeElement)?document.activeElement:null;
    const at=a?a.id?"#"+CSS.escape(a.id):a.dataset.sh?`[data-sh="${a.dataset.sh}"][data-id="${CSS.escape(a.dataset.id)}"]`:"":"";
    let sel=null;try{sel=a&&a.selectionStart!=null?[a.selectionStart,a.selectionEnd]:null}catch(_){}
    v.innerHTML=shS.html=html;
    for(const e of v.querySelectorAll(SH_BOXES)){const x=vals[e.id];if(x===undefined||e.tagName==="SELECT"&&!(e.id in shS.typed))continue;   // a choice nobody made follows the news: «everybody» was other people a moment ago
      if(e.tagName==="SELECT"&&![...e.options].some(o=>o.value===x)){delete shS.typed[e.id];toast("من اخترته لم يعد في المساحة. اختر المسؤول مرة أخرى.")}else e.value=x}
    const f=at&&(v.querySelector(at)||v.querySelector(SH_TAB));if(f){f.focus({preventScroll:true});if(sel)try{f.setSelectionRange(...sel)}catch(_){}}
    shAway()}
  const typing=v.contains(document.activeElement)&&document.activeElement.matches("input,select")?document.activeElement:null;
  if(shS.note!==shS.seen){const n=shS.note&&v.querySelector(".sh-warn[role=alert]"),r=n&&n.getBoundingClientRect();
    /* off the screen: brought into sight, but not away from a box that is being typed in, unless it is about that box. Then a message says it, and it comes when the typing ends */
    if(r&&(r.top<60||r.bottom>innerHeight-90)&&typing&&![n.previousElementSibling,n.closest("form")].some(x=>x&&x.contains(typing))){if(shS.told!==shS.note)toast(n.textContent);shS.told=shS.note}
    else{if(r&&(r.top<60||r.bottom>innerHeight-90))n.scrollIntoView({block:"center"});shS.seen=shS.told=shS.note}}
  if(shS.focus){const f=v.querySelector(shS.focus)||v.querySelector(SH_TAB);shS.focus="";if(f&&(!typing||f===typing))f.focus({preventScroll:f.dataset.sh==="tab"})}}   // the end of a save does not take the keyboard from another box
const shRepaint=()=>{if(view==="shared"&&(shAlone||!ghScreen))shPaint($("#view"))};

/* ---------- doing ---------- */
const shKey=k=>`[data-id="${CSS.escape(k)}"]`;
const SH_YES={
  remove:(p,m)=>{const on=()=>shS.st[p]&&shS.st[p].members.find(y=>y.id===m&&!y.removed),x=on();
    return shSave("remove","project_member_remove",{p_project:p,p_person:m},()=>toast(`تمت إزالة ${x?x.name:"العضو"} من المساحة`),()=>!on())},
  leave:p=>{shS.left=p;return shSave("leave","project_leave",{p_project:p},()=>toast("غادرت المساحة"),()=>!shS.st[p])},
  unlink:p=>shSave("unlink","project_invite_revoke",{p_project:p},()=>{delete shS.link[p];toast("تم إلغاء الرابط")},()=>!shS.st[p]||!shOpenInvite(shS.st[p]))};
const SH_DO={
  panel:id=>{shS.panel=shS.panel===id?"":id;shS.ask="";if(shS.edit&&shS.edit.what==="me"){shNameLeft();shS.edit=null}},
  ask:id=>{shS.ask=id;shS.focus='[data-sh="no"]'},
  no:id=>{shS.ask="";shS.focus='[data-sh="ask"]'+shKey(id)},
  yes:id=>{const [k,...a]=id.split("|");shS.ask="";shS.focus=shClient?k==="archive"?'[data-sh="all"]':SH_TAB:'[data-sh="panel"]'+shKey(a[0]);return SH_YES[k](...a)},
  invite:id=>shSave("invite","project_invite_create",{p_project:id},r=>{shS.link[id]={url:location.origin+location.pathname+"#/invite/"+r.token,until:r.expires_at};shS.focus='[data-sh="copy"]'}),
  copy:async id=>{try{await navigator.clipboard.writeText(shS.link[id].url);toast("تم نسخ الرابط. أرسله إلى شريكك")}catch(_){const i=$("#sh-link");i.focus();i.select();toast("الرابط محدد، انسخه من جهازك")}},
  home:()=>{shInvite="";shS.inv=null;shS.note="";routeSync(false)},
  notebook:()=>ghConnectView(""),
  alone:()=>shStandAlone(),
  logout:()=>shLogout()};
/* this session only: the account's other devices, and its beta, stay signed in. Gone from the screen and the browser at once; the server is told after */
function shLogout(){const s=sbSess;sbSess=null;sbLS.set(SB_SESS,null);shForget();
  if(s)(async()=>{let t=s.access_token;
    if(s.expires_at-60<Date.now()/1000){const r=await sbAuthReq("token?grant_type=refresh_token",{refresh_token:s.refresh_token});if(!r.ok)return;t=r.j.access_token}
    await sbAuthReq("logout?scope=local",null,"POST",t)})().catch(()=>{})}
/* while a change is on its way a press says to wait. Not queued, and no leaving: the form keeps its words until the answer, and an error stays beside its line */
document.addEventListener("click",async e=>{const b=e.target.closest("[data-sh]");if(!b)return;if(shS.busy){shWaitSay();return}
  await SH_DO[b.dataset.sh](b.dataset.id);shRepaint()});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.closest("#sh"))return;e.preventDefault();if(shS.busy){shWaitSay();return}
  if(f.dataset.shadd){const p=f.dataset.shadd,i=f.querySelector("input");shS.focus="#"+i.id;return shNew("c"+p,i.id,i.value,{p_parent:p})}
  if(f.id==="sh-create")return shNew("space","sh-name",$("#sh-name").value,{p_my_name:$("#sh-me").value});
  if(f.id==="sh-join")return shSave("join","project_invite_accept",{p_token:shInvite,p_name:$("#sh-me").value},()=>{shS.used=shInvite;SH_DO.home();toast("تم الدخول إلى المساحة")});
  if(f.id==="sh-login"){shS.busy="login";shS.note="";shRepaint();
    try{const s=await sbSignIn($("#sh-email").value.trim(),$("#sh-pw").value);shForget();await shPull(true);
      if(!sbStored()&&sbSess===s)shSay("ذاكرة المتصفح ممتلئة، فستحتاج إلى الدخول مرة أخرى عند فتح الصفحة.")}
    catch(x){shSay(x.message==="bad"?"البريد أو كلمة المرور غير صحيحة.":x.message==="rate"?"محاولات كثيرة. انتظر دقيقة ثم أعد المحاولة.":x.message==="other"?"الخادم لا يستجيب الآن. أعد المحاولة بعد قليل.":"تعذّر الاتصال. تحقق من الشبكة ثم أعد المحاولة.")}
    shS.busy="";shRepaint()}});
/* asked before any window or menu has closed itself: the same Escape does not also close the form under it (also «back» on a phone, which sends one) */
let shEsc=false;addEventListener("keydown",e=>{if(e.key==="Escape")shEsc=!keysBusy()},true);
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&shEsc&&!e.defaultPrevented&&view==="shared"&&(shS.ask||$("#sh-item,#sh-rename"))&&!document.getElementById("pk")){if(shS.busy){shWaitSay();return}shS.ask?SH_DO.no(shS.ask):SH_DO["edit-no"]();shRepaint()}});
document.addEventListener("focusout",()=>{if(view==="shared"&&shS.note!==shS.seen)setTimeout(shRepaint,0)});   // an error that waited for the typing to end
document.addEventListener("visibilitychange",()=>{if(shOn())shPull()});
addEventListener("online",()=>{if(shOn())shPull()});
/* signed in or out from another tab. The notebook on GitHub has nothing to do with the account, so it is not touched; the beta has its own (patch_beta.py) */
addEventListener("storage",e=>{if(sbDb()||(e.key!==null&&!e.key.endsWith(SB_SESS)))return;
  const s=sbStored();if(!s||s.user.id!==shS.uid){sbSess=s;shForget(!s)}if(shOn())shPull(true)});

/* ---------- with no notebook in this browser ---------- */
function shStandAlone(){shAlone=ghScreen=true;view="shared";document.body.classList.add("sh-alone");$("#tabs").hidden=$("#foot").hidden=true;$("#view").innerHTML="";render();routeSync(false)}
function shConnectLine(){const f=$("#gh-form");if(SB_URL&&f&&!$("#gh-back"))f.insertAdjacentHTML("beforeend",`<p class="note sh-acc"><span>لديك حساب، أو دعاك شخص؟</span>${shBtn("alone","العملاء المشتركون","","mini")}</p>`)}
/* the address changed to the shared clients, or an invite, in a tab that shows the connect screen */
{const _g=goView;goView=function(k){
  if(shAlone&&k!=="shared")return;   // there is no other page: no notebook here
  if(k==="shared"&&view==="shared"&&shS.busy&&!routeLock){shWaitSay();return}
  if(k==="shared"&&!routeLock){shNameLeft();shClient="";shS.edit=null}   // «المشتركون» is always the list, also from a client's page
  if(k==="shared"&&SB_URL&&ghScreen&&!shAlone&&!$("#gh-back")){shStandAlone();return}
  if(k!=="shared"&&view==="shared")shS.note="";
  return _g.apply(this,arguments)}}
{const _g=ghConnectView;ghConnectView=function(m){shAlone=false;document.body.classList.remove("sh-alone");_g(m);shConnectLine()}}
if(ghScreen){if(SB_URL&&(view==="shared"||sbSess))shStandAlone();else shConnectLine()}
else if(view==="shared")render();
