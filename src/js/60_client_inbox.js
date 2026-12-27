/* ===== the inbox of work that is with the client (#263, after 59_client_status.js) =====
   «الإنبوكس» under «العمل» in the side list, or in the header while the side list is not on the screen (a phone, or closed): a small window beside it.
   A task in review is asked about a day after it was sent (sentOn), and «ليس بعد» asks again two days later (askOn). In an account, my videos that are
   a draft in the shared space are with the client too. The server keeps no day for them, so config/inbox {shared:{id: the day to ask}} does, counted
   from the first time this notebook saw the draft. var and function: the first draw can come before this file runs. */
var ibxDoc=ibxDoc||{},ibxDocIn=ibxDocIn||false,ibxHtml="",ibxFrom="",ibxBusy=false;
function ibxNext(t){return t.askOn||(t.sentOn?evAdd(t.sentOn,1):today())}
function ibxTasks(){return tasks.filter(inReview).map(t=>({id:t.id,title:t.title,client:cname(t.client),sent:t.sentOn||"",ask:ibxNext(t)}))}
/* my drafts in the shared space: in an account only */
function ibxOn(){return !!(SB_URL&&sbDb()&&sbSess&&!shAlone)}
function ibxDrafts(){
  if(!ibxOn()||!shS||!shS.list)return [];
  return shS.list.filter(c=>c.parent_id&&shS.st[c.id]).flatMap(c=>{const st=shS.st[c.id];
    return st.items.filter(i=>i.kind==="video"&&i.stage==="draft"&&!i.done_at&&i.assignees.includes(st.me)).map(i=>({id:i.id,title:i.title,client:c.name,shared:true}))})}
function ibxShared(){const k=ibxDoc.shared||{};return ibxDrafts().map(x=>({...x,ask:k[x.id]||plusDays(1)}))}
function ibxList(){const all=[...ibxTasks(),...ibxShared()].sort((a,b)=>a.ask.localeCompare(b.ask));
  return {all,due:all.filter(x=>x.ask<=today()),wait:all.filter(x=>x.ask>today())}}
function ibxCame(d){ibxDoc=d.exists?d.data():{};ibxDocIn=true;ibxRefresh();ibxPull()}
/* asked from here, so the number is right also while the shared clients are not open */
function ibxPull(){if(ibxOn()&&!shNow)shPull()}
/* a draft seen for the first time is asked about tomorrow; one that is no longer a draft is forgotten, so the next time starts again */
async function ibxKeep(){
  if(ibxBusy||!ibxDocIn||!ibxOn()||!shS.list)return;
  const k=ibxDoc.shared||{},now=ibxDrafts(),set={};
  for(const x of now)if(!k[x.id])set[x.id]=plusDays(1);
  for(const id in k)if(k[id]&&!now.some(x=>x.id===id)&&shItem(id))set[id]=null;
  if(!Object.keys(set).length)return;
  ibxBusy=true;
  try{if(!db.current||await db.current(["config"]))await ibxPut(set)}catch(_){}
  ibxBusy=false}
function ibxPut(set){
  const d={shared:set},how={shared:"map"};ibxDoc=docMerge(ibxDoc,d,how);
  return db.collection("config").doc("inbox").patch(d,how,{shared:{}})}

/* ---- drawing ---- */
function ibxAnchor(){return document.querySelector(ibxFrom)}
function ibxEl(){return document.getElementById("ibx")}
function ibxIsOpen(){const el=ibxEl();return !!el&&!el.hidden}
/* the item of the side list: under «العمل», with what needs an answer today (07_shell_nav.js) */
function ibxNav(){
  const n=ibxList().due.length;
  return `<button type="button" class="nv" id="ibx-side" data-ibx="1" aria-haspopup="dialog" aria-expanded="${ibxIsOpen()}"><span class="ni">${IBX_ICON}</span><span class="nn">الإنبوكس</span>${n?`<i class="nc">${n}</i>`:""}</button>`}
var IBX_ICON='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 13.5 6 5h12l2.5 8.5V19h-17zM3.5 13.5H9a3 3 0 0 0 6 0h5.5"/></svg>';
/* the header's button: only while the side list is not on the screen, and only when there is something in it */
function ibxTop(){
  const b=document.getElementById("ibx-top");if(!b)return;
  const l=ibxList(),n=l.due.length;
  b.hidden=ghScreen||shAlone||isDesk()&&!listsHidden||!l.all.length;
  const html=IBX_ICON+(n?`<i>${n}</i>`:"");
  if(b.painted!==html){b.painted=html;b.innerHTML=html}
  b.setAttribute("aria-label",n?`الإنبوكس، ${n} يحتاج منك`:"الإنبوكس");b.setAttribute("aria-expanded",ibxIsOpen())}
function ibxAgo(d){const n=d?dayGap(d,today()):0;return !d?"":n<=0?"أُرسل اليوم":n===1?"أُرسل أمس":n===2?"أُرسل منذ يومين":`أُرسل منذ ${n} ${n<=10?"أيام":"يوماً"}`}
function ibxWhen(d){const n=dayGap(today(),d);return n===1?"نسألك غداً":n===2?"نسألك بعد يومين":"نسألك "+fmtShort(d)}
function ibxRow(x,due){
  const info=due?[x.client,x.shared?"المساحة المشتركة":ibxAgo(x.sent),"هل رد العميل؟"]:[x.client,x.shared?"المساحة المشتركة":"",ibxWhen(x.ask)];
  const btn=(a,label)=>`<button type="button" data-ibxa="${a}">${label}</button>`;
  return `<li data-ibxid="${esc(x.id)}"><b dir="auto">${esc(x.title)}</b><small>${esc(info.filter(Boolean).join(" · "))}</small>
    ${due?`<span class="ibx-acts">${btn("done","وافق")}${btn("edits","تعديلات")}${btn("later","ليس بعد")}</span>`:""}</li>`}
function ibxBody(){
  const l=ibxList(),part=(h,rows,due)=>rows.length?`<h3>${h}</h3><ul>${rows.map(x=>ibxRow(x,due)).join("")}</ul>`:"";
  const off=ibxOn()&&!shS.list?`<p class="ibx-note">${shS.off?"تعذّر تحميل المساحة المشتركة.":"جارٍ تحميل المساحة المشتركة…"}</p>`:"";
  const none=!loaded?"جارٍ التحميل…":l.all.length?l.due.length?"":"لا يوجد الآن ما يحتاج منك.":"لا يوجد شغل عند العميل. غيّر حالة مهمة عميل إلى «مراجعة» لتظهر هنا.";
  return `<div class="ibx-head"><h2>الإنبوكس</h2><button type="button" class="x" data-ibxclose="1" aria-label="إغلاق">×</button></div>
    ${off}${none?`<p class="ibx-note">${none}</p>`:""}${part("يحتاج منك",l.due,true)}${part("في انتظار العميل",l.wait,false)}`}
function ibxPaint(){
  const el=ibxEl();if(!el||el.hidden)return;
  const html=ibxBody();
  if(html!==ibxHtml){
    const a=el.contains(document.activeElement)?document.activeElement:null,li=a&&a.closest("li"),act=a&&a.dataset.ibxa;
    const at=li?[...el.querySelectorAll("li")].indexOf(li):-1;
    el.innerHTML=ibxHtml=html;
    if(a){const rows=[...el.querySelectorAll("li")],same=li&&rows.find(r=>r.dataset.ibxid===li.dataset.ibxid);
      const to=(same||rows[Math.min(at,rows.length-1)]);
      ((to&&to.querySelector(act?`[data-ibxa="${act}"]`:"button"))||el.querySelector(to?"button":"[data-ibxclose]")||el).focus({preventScroll:true})}}
  ibxPlace()}
/* beside the side item, or under the header's button: never off the screen */
function ibxPlace(){
  const el=ibxEl(),a=ibxAnchor();if(!el||el.hidden||!a)return;
  const r=a.getBoundingClientRect(),w=el.offsetWidth,side=a.id==="ibx-side";
  el.style.left=(side?Math.max(8,r.left-w-8):Math.max(8,Math.min(r.left+r.width/2-w/2,innerWidth-w-8)))+"px";
  const top=side?Math.max(12,Math.min(r.top-10,innerHeight-el.offsetHeight-12)):r.bottom+6;
  el.style.top=top+"px";el.style.maxHeight=(innerHeight-top-12)+"px"}
function ibxRefresh(){
  try{ibxKeep();paintShell();ibxPaint()}catch(_){}}

/* ---- opening and closing ---- */
function ibxOpen(from){
  let el=ibxEl();
  if(!el){el=document.createElement("div");el.id="ibx";el.hidden=true;el.tabIndex=-1;el.setAttribute("role","dialog");el.setAttribute("aria-label","الإنبوكس");document.body.append(el)}
  ibxFrom=from;closeMenu(true);el.hidden=false;ibxHtml="";ibxPaint();paintShell();ibxPull();
  (el.querySelector("[data-ibxa]")||el).focus({preventScroll:true})}
function ibxClose(back){
  if(!ibxIsOpen())return;
  ibxEl().hidden=true;paintShell();
  const a=back&&ibxAnchor();if(a&&a.getClientRects().length)a.focus({preventScroll:true})}

/* ---- answering ---- */
async function ibxAnswer(id,a){
  const t=tasks.find(x=>x.id===id);
  if(t){
    if(a==="later"){const undo=undoOf(id);window.evSrc="decision";let p;try{p=write(id,{askOn:plusDays(2)})}finally{window.evSrc=null}
      if(await p){render();toast("نسألك بعد يومين"+capHeld(),undo(),id)}return}
    /* with open sub-tasks dealDeliver asks what to do with them, in the task's own window */
    if(a==="done"&&subsOf(id).some(s=>s.status!=="done"))ibxClose();
    await stSet(id,a);ibxPaint();return}
  const item=()=>shItem(id);if(!item())return;
  if(a==="later"){const was=(ibxDoc.shared||{})[id]||plusDays(1);
    try{await ibxPut({[id]:plusDays(2)})}catch(_){toast("تعذّر الحفظ، أعد المحاولة");return}
    ibxRefresh();toast("نسألك بعد يومين"+capHeld(),async()=>{await ibxPut({[id]:was});ibxRefresh()});return}
  if(shS.busy){shWaitSay();return}
  const to=a==="done"?"delivered":"changes",move=async s=>{await shStage(id,s);const n=item();if(!n||n.i.stage!==s)return false;ibxRefresh();return true};
  if(!await move(to)){toast(shS.note||"لم يتم الحفظ، أعد المحاولة");ibxRefresh();return}
  toast(a==="done"?"تم التسليم":"تعديلات",async()=>{if(!await move("draft"))throw new Error("undo")})}

document.addEventListener("click",e=>{
  const from=e.target.closest("[data-ibx]");
  if(from){e.preventDefault();e.stopPropagation();const s="#"+from.id;if(ibxIsOpen()&&ibxFrom===s)ibxClose(true);else ibxOpen(s);return}
  if(!ibxIsOpen())return;
  if(!e.target.closest("#ibx")){if(!e.target.closest("#toast"))ibxClose(true);return}
  e.stopPropagation();
  if(e.target.closest("[data-ibxclose]")){ibxClose(true);return}
  const b=e.target.closest("[data-ibxa]");if(b)ibxAnswer(b.closest("li").dataset.ibxid,b.dataset.ibxa)},true);
document.addEventListener("keydown",e=>{
  if(!ibxIsOpen()||menuEl||ibxEl().parentElement.querySelector("#overlay:not([hidden]),#cap-back:not([hidden])"))return;
  if(e.key==="Escape"){e.preventDefault();e.stopPropagation();ibxClose(true);return}
  if(e.key!=="Tab")return;
  const el=ibxEl(),f=[...el.querySelectorAll("button")];if(!f.length){e.preventDefault();return}
  const i=f.indexOf(document.activeElement),n=e.shiftKey?(i<=0?f.length-1:i-1):(i<0||i===f.length-1?0:i+1);
  e.preventDefault();f[n].focus()},true);
addEventListener("resize",()=>{ibxPlace()});
document.addEventListener("visibilitychange",()=>{if(!document.hidden)ibxPull()});
setInterval(()=>{if(!document.hidden)ibxPull()},300000);
