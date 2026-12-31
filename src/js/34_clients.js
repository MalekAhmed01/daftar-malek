/* ===== clients ===== */
function clientMonthMin(n){const m=today().slice(0,8)+"01";return sessions.filter(s=>cname(s.client)===n&&s.date>=m).reduce((a,s)=>a+(s.min||0),0)}
function clientLast(n){let d="";tasks.forEach(t=>{if(cname(t.client)!==n)return;const x=t.status==="done"?t.doneDate:ymd(new Date(t.createdAt||0));if(x&&x>d)d=x});
  sessions.forEach(s=>{if(cname(s.client)===n&&s.date>d)d=s.date});return d}
function findClient(text){const t=" "+String(text).toLowerCase()+" ";return clientNames().sort((a,b)=>b.length-a.length).find(n=>n.length>1&&t.includes(n.toLowerCase()))||""}
function clientsList(names){
  const rows=names.map(n=>({n,...clientStats(n)}));
  const busy=rows.filter(r=>r.open.length||(r.pkg&&r.pkg.done<r.pkg.target)||(r.deals.length&&dealBusy(r.deals,r.n))||(dlForm&&dlForm.client===r.n)).sort((a,b)=>b.open.length-a.open.length||a.n.localeCompare(b.n,"ar"));
  const idle=rows.filter(r=>!busy.includes(r)).map(r=>({...r,last:clientLast(r.n)})).sort((a,b)=>(b.last||"").localeCompare(a.last||""));
  const shut=!folded.has("cl-idle-open");
  return (dlReady()?"":`<p class="note">لم تُحمَّل الاتفاقات بعد. تحقق من الاتصال.</p>`)+busy.map(r=>clientCard2(r.n)).join("")+(busy.length?"":`<div class="empty" style="padding-top:16px">مفيش شغل مفتوح لأي عميل دلوقتي.</div>`)+
    (idle.length?`<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="cl-idle-open" aria-expanded="${!shut}">${ARR}مفيش ليهم شغل مفتوح</button><small>${idle.length}</small></h2>
      ${shut?"":idle.map(r=>clOpen===r.n?clientCard2(r.n):`<button type="button" class="cl-line" data-clopen="${esc(r.n)}"><b>${esc(r.n)}</b><span>${r.done.length} خلص${r.last?` · آخر شغل ${esc(dayName(r.last))}`:""}${r.pkg?` · باكدج ${r.pkg.done}/${r.pkg.target}`:""}</span></button>`).join("")}</section>`:"");
}
let clOpen=null;
function clientCard2(name){
  const {c,open,done,pkg,deals:dl}=clientStats(name);const mm=clientMonthMin(name);const shutC=folded.has("cl:"+name)&&clEdit!==name;
  const pct=pkg?Math.min(100,Math.round(pkg.done/pkg.target*100)):0;
  const sub=[`${open.length} مفتوح`,`${done.length} خلص`,mm?`⏱ ${fmtMin(mm)} الشهر ده`:""].filter(Boolean).join(" · ");
  const pkgHtml=pkg?`<div class="prog"><div class="track"><div class="fill" style="width:${pct}%"></div></div><span>${pkg.done} من ${pkg.target}</span></div>
      <div class="next">${pkg.done>=pkg.target?`<b>الباكدج خلصت.</b> <button class="mini" type="button" data-clrenew="${esc(name)}">ابدأ باكدج جديدة</button>`:`<b>فاضل ${pkg.target-pkg.done}</b> من الباكدج`}${pkg.since?` · من ${esc(fmtDay(pkg.since))}`:""}</div>`:"";
  const mode=clEdit===name?(clMode||(pkg?"package":"single")):"";
  const form=clEdit===name?`<form class="cl-form" data-clsave2="${esc(name)}">
      <label style="flex:1 1 160px">الاسم<input id="cl-name" maxlength="60" value="${esc(name)}" required></label>
      ${dl.length?"":`<div class="chips" role="group" aria-label="نوع الشغل"><button type="button" class="chip" data-clmode="single" aria-pressed="${mode==="single"}">بالقطعة</button><button type="button" class="chip" data-clmode="package" aria-pressed="${mode==="package"}">باكدج</button></div>`}
      ${mode==="package"?`<label>عدد الفيديوهات<input id="cl-target" type="number" min="1" max="999" value="${esc(pkg?pkg.target:"")}" required></label>
      <label>من يوم<input id="cl-since" type="date" value="${esc(pkg&&pkg.since?pkg.since:today().slice(0,8)+"01")}"></label>`:""}
      <button class="btn${dlForm||dlPay?"":" primary"}" type="submit">احفظ</button><button class="btn" type="button" data-clcancel="1">إلغاء</button></form>`:"";
  return `<article class="proj">
    <div class="proj-head"><h2><button type="button" class="fold" data-fold="cl:${esc(name)}" aria-expanded="${!shutC}">${ARR}${esc(name)}</button></h2><span class="cl-tools">${clEdit===name?"":`<button class="mini" type="button" data-cladd="${esc(name)}">+ تاسك</button><button class="mini" type="button" data-cledit="${esc(name)}">تعديل</button>`}</span></div>
    <div class="note">${sub}${pkg||dl.length?"":" · بالقطعة"}</div>
    ${shutC?"":pkgHtml+form}${dealBlock(name,shutC)}
    ${open.length&&!shutC?`<div class="cl-tasks">${sortTasks(open).map(t=>row(t,{noArea:true,noClient:true,extra:dl.length&&dealFor(dl,today())?x=>canDeliver(x)?dlvBtn(x):"":null})).join("")}</div>`:""}
    ${shutC?"":clNotes(name)}
  </article>`;
}
/* the notes tied to this client, all of them but the archived ones */
function clNotes(name){if(mnHidden("notes"))return "";const list=notes.filter(n=>!n.resolved&&cname(n.client)===name).sort((a,b)=>kOrd(a)-kOrd(b));
  return `<div class="cl-notes"><div class="cl-notes-h"><b>ملاحظات العميل${list.length?` (${list.length})`:""}</b><button class="mini" type="button" data-clnew="${esc(name)}">+ ملاحظة</button></div>
    ${list.length?"":arrived.notes===true?`<p class="note">لا ملاحظات بعد.</p>`:weekWait("notes")}${list.map(n=>`<button type="button" class="cl-note" data-clnote="${esc(n.id)}" dir="auto">${esc(clip((n.title||kPreview((n.text||"").slice(0,200))||(n.items||[]).map(i=>i.t).join("، ")||"ملاحظة فارغة").split("\n")[0],90))}</button>`).join("")}</div>`}
let clMode="";
document.addEventListener("click",async e=>{
  const cn=e.target.closest("[data-clnote]");if(cn){kOpen(cn.dataset.clnote);return}
  const nw=e.target.closest("[data-clnew]");if(nw){kNewFor(nw.dataset.clnew);return}
  const o=e.target.closest("[data-clopen]");if(o){clOpen=o.dataset.clopen;render();return}
  const ed=e.target.closest("[data-cledit]");if(ed){clEdit=ed.dataset.cledit;clMode="";render();const el=$("#cl-name");el&&el.focus();return}
  const md=e.target.closest("[data-clmode]");if(md){clMode=md.dataset.clmode;const keep=$("#cl-name").value;render();$("#cl-name").value=keep;return}
  const rn=e.target.closest("[data-clrenew]");if(rn){if(await writeClient(rn.dataset.clrenew,{since:today()}))toast("باكدج جديدة من النهارده");return}
});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset||!f.dataset.clsave2)return;e.preventDefault();
  const old=f.dataset.clsave2, nw=cname($("#cl-name").value);if(!nw)return;
  const pkgOn=!!$("#cl-target"), hasDeal=dealsOf(old).length>0;
  let data=hasDeal?{name:nw}:pkgOn?{mode:"package",target:parseInt($("#cl-target").value,10)||null,since:$("#cl-since").value||""}:{mode:"single",target:null,since:""};
  if(pkgOn&&!(data.target>0))return;
  let lost=0;
  if(nw!==old){
    const rows=clients.filter(x=>cname(x.name)===old), nc=clients.find(x=>cname(x.name)===nw);   // a client can have two rows, one from each device
    if(nc&&!dlReady()){toast("لم تُحمَّل الاتفاقات بعد، فلا يمكن دمج عميلين الآن.");return}
    if(nc&&hasDeal&&dealsOf(nw).length){toast("لكل من العميلين اتفاق، فلا يمكن دمجهما.");return}
    if(arrived.notes!==true){toast("لم تُحمَّل الملاحظات بعد، فلا يمكن تغيير الاسم الآن.");return}
    /* joined to a client that is there: its own package stays, and the form of the old card has nothing to say about it */
    const packed=c=>!!c&&c.mode==="package"&&c.target>0;
    if(nc&&pkgOn&&packed(nc)){toast("لكل من العميلين باكدج، فلا يمكن دمجهما.");return}
    if(nc&&!pkgOn)data={name:nw};
    for(const t of tasks.filter(x=>cname(x.client)===old))await write(t.id,{client:nw});
    for(const x of sessions.filter(x=>cname(x.client)===old))try{await sesCol.doc(x.id).update({client:nw})}catch(_){}
    for(const x of notes.filter(x=>cname(x.client)===old))if(await writeNote(x.id,{client:nw}))x.client=nw;else lost++;
    /* a note in the bin: restored later, it must not bring the old name back */
    for(const x of trash.filter(x=>x.kind==="note"&&x.data&&cname(x.data.client)===old))try{await trashCol.doc(x.id).update({data:{...x.data,client:nw}})}catch(_){}
    for(const oc of rows)if(!nc){try{await clientsCol.doc(oc.id).update({name:nw})}catch(_){}}else{try{for(const d of deals.filter(x=>x.clientId===oc.id))await dealsCol.doc(d.id).update({clientId:nc.id});await clientsCol.doc(oc.id).delete()}catch(_){}}
    if(dlForm&&dlForm.client===old)dlForm.client=nw;
  }
  if(await writeClient(nw,data)){clEdit=null;clMode="";if(clOpen===old)clOpen=nw;toast(lost?`تغيّر الاسم، وبقيت ${lost} من الملاحظات بالاسم القديم. اختر العميل فيها من جديد.`:nw!==old?`اتغير لـ«${nw}» في كل التسكات`:"اتحفظ");render()}
});
async function writeClient(name,data){
  if(!clientsCol){toast("الحفظ مش متاح هنا");return false}
  const c=clients.find(x=>cname(x.name)===cname(name));
  try{if(c)await clientsCol.doc(c.id).update(data);else await clientsCol.doc("c"+sid()).set({name:cname(name),createdAt:Date.now(),target:null,since:"",...data});return true}
  catch(e){toast("ماتحفظش، جرّب تاني");return false}
}
document.addEventListener("click",async e=>{
  if(e.target.closest("[data-clcancel]")){clEdit=null;clMode="";render();return}
  const nm=e.target.closest("[data-ncmode]");if(nm){$("#new-client").dataset.mode=nm.dataset.ncmode;$("#nc-target-wrap").hidden=nm.dataset.ncmode!=="package";
    document.querySelectorAll("[data-ncmode]").forEach(b=>b.setAttribute("aria-pressed",b===nm));if(nm.dataset.ncmode==="package")$("#nc-target").focus();return}
  const ad=e.target.closest("[data-cladd]");if(ad){openEditor(null);$("#f-area").value="work";fillKinds("");$("#f-client").value=ad.dataset.cladd;clientInfo();return}
});
document.addEventListener("submit",async e=>{
  const f=e.target;
  if(f.id==="new-client"){e.preventDefault();const name=cname($("#nc-name").value);if(!name)return;
    const pk=f.dataset.mode==="package", target=parseInt($("#nc-target").value,10);
    if(pk&&!(target>0)){toast("اكتب عدد الفيديوهات");$("#nc-target").focus();return}
    if(clientNames().includes(name)&&!pk){toast("العميل ده موجود");return}
    if(await writeClient(name,pk?{mode:"package",target,since:today().slice(0,8)+"01"}:{mode:"single"})){$("#nc-name").value="";$("#nc-target").value="";toast("العميل اتضاف")}}
});

/* ===== #167: a client's agreement (count, first and last day, price), what was delivered and what was paid =====
   Two collections, one row each: «deals» and «dealpays», so two devices never write over each other's row. The fields and the rules follow
   project_deals in supabase/space/schema.sql, for a client that becomes shared later (#115).
   Delivered = a finished task with deliveredOn. «Done» alone never counts. write() clears deliveredOn when a task is opened again. */
let deals=[],dealPays=[],dealEdits=[],dealsCol=null,dealPaysCol=null,dealEditsCol=null,dlForm=null,dlPay=null,dlIn={};   // dlIn: what has loaded; dlForm / dlPay keep what is typed, so a render loses nothing
const DL_CUR={EGP:"جنيه",USD:"دولار",SAR:"ريال سعودي",AED:"درهم إماراتي",KWD:"دينار كويتي",QAR:"ريال قطري",EUR:"يورو"};
const dlDay=v=>typeof v==="string"&&/^\d{4}-\d\d-\d\d$/.test(v)?v:"";
/* the Kuwaiti dinar has 1000 fils: 3 decimals. Every other currency here has 2 */
const dlDec=cur=>cur==="KWD"?3:2;
const dlMoney=(v,cur)=>typeof v==="number"&&isFinite(v)&&v>0?Math.round(v*10**dlDec(cur))/10**dlDec(cur):0;
const dlInt=v=>typeof v==="number"&&v>0?Math.min(999,Math.floor(v)):0;
const dlSum=l=>Math.round(l.reduce((a,x)=>a+x*1000,0))/1000;   // in thousandths: exact for 2 and 3 decimals
const dealSafe=x=>{const cur=DL_CUR[x.cur]?x.cur:"EGP";return {...x,count:dlInt(x.count),start:dlDay(x.start),end:dlDay(x.end),price:dlMoney(x.price,cur)||null,cur,bdone:dlInt(x.bdone),bpaid:dlMoney(x.bpaid,cur),createdAt:+x.createdAt||0}};
/* a payment has no currency of its own (it is the agreement's): keep the finest one here; the form and dealNums round by the currency */
/* egp = the pounds the owner says they received for a payment in another currency: kept as typed, never worked out from a rate. No value, no field */
const dealPaySafe=({egp,...x})=>{const e=dlMoney(egp,"EGP");return {...x,amount:dlMoney(x.amount,"KWD"),day:dlDay(x.day),createdAt:+x.createdAt||0,...(e?{egp:e}:{})}};
/* history: one row in «dealedits» for every edit, with the whole agreement before and after it, so each line keeps the currency of its time */
const dlTerms=x=>{const {count,start,end,price,cur,bdone,bpaid}=dealSafe(x&&typeof x==="object"?x:{});return {count,start,end,price,cur,bdone,bpaid}};
const dealEditSafe=x=>({...x,at:typeof x.at==="number"&&x.at>0&&x.at<864e13?x.at:0,from:dlTerms(x.from),to:dlTerms(x.to),note:typeof x.note==="string"?x.note.slice(0,200):""});
const dealLog=d=>dealEdits.filter(x=>x.dealId===d.id).sort((a,b)=>b.at-a.at);
const dlSort=l=>l.sort((a,b)=>a.start.localeCompare(b.start)||a.createdAt-b.createdAt);
const dlReady=()=>!!(dlIn.deals&&dlIn.pays&&dlIn.clients);   // not loaded is not «no agreement», and not «no such client»
function dealsOf(name){if(!dlReady())return [];const n=cname(name),ids=new Set(clients.filter(c=>cname(c.name)===n).map(c=>c.id));return dlSort(deals.filter(d=>ids.has(d.clientId)))}
/* the first day of an agreement splits the deliveries (decided in #122): a day belongs to the last agreement that had started by then,
   and to none before the first. dealNow = the one in front on the card */
const dealFor=(list,day)=>list.filter(d=>d.start<=day).pop();
const dealNow=list=>dealFor(list,today())||list[0];
const dealDelivered=(d,list,name)=>tasks.filter(t=>t.status==="done"&&!t.dropped&&!t.parentId&&cname(t.client)===cname(name)&&dlDay(t.deliveredOn)&&dealFor(list,t.deliveredOn)===d);
function dealNums(d,list,name){
  const done=d.bdone+dealDelivered(d,list,name).length,paid=dlSum([d.bpaid,...dealPays.filter(p=>p.dealId===d.id).map(p=>dlMoney(p.amount,d.cur))]),due=dlSum([d.price||0,-paid]);
  return {done,left:Math.max(0,d.count-done),over:Math.max(0,done-d.count),paid,due:d.price?Math.max(0,due):0,overpaid:d.price?Math.max(0,-due):0}}
/* the pounds received on a foreign-currency agreement; partial = some of what was paid has no pounds written */
function dealEgp(d){if(d.cur==="EGP")return null;const l=dealPays.filter(p=>p.dealId===d.id),sum=dlSum(l.map(p=>p.egp||0));
  return sum?{text:dlAmt(sum,"EGP"),partial:d.bpaid>0||l.some(p=>!p.egp)}:null}
const dlEgpSay=e=>e?`المستلم ${e.text}${e.partial?" (لا يشمل كل المدفوع)":""}`:"";
const dealOwes=(d,list,name)=>{const n=dealNums(d,list,name);return n.left>0||n.due>0};
const canDeliver=t=>!t.parentId&&!t.repeat&&!t.repeatOf&&!t.course&&!t.book&&t.kind!=="leads";
/* finished after the first agreement was written here, and not delivered. Older work is in «delivered before», so it is not offered twice */
/* closedAt (from write()) is when it was marked; doneAt can be an earlier day chosen in the editor */
const dealWaiting=(list,name)=>{if(!dealFor(list,today()))return [];const from=Math.min(...list.map(d=>d.createdAt));
  return tasks.filter(t=>t.status==="done"&&!t.dropped&&canDeliver(t)&&!dlDay(t.deliveredOn)&&cname(t.client)===cname(name)&&(t.closedAt||t.doneAt||0)>from).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0))};
/* in front on the page: work or money left, a running agreement, something to deliver, or the last video delivered today (time to renew).
   A replaced agreement counts only for its money: its videos can no longer be delivered on it */
const dealBusy=(list,name)=>{const now=dealNow(list);
  return dealWaiting(list,name).length>0||dealDelivered(now,list,name).some(t=>t.deliveredOn===today())||list.some(d=>d===now||d.start>today()?d.end>=today()||dealOwes(d,list,name):dealNums(d,list,name).due>0)};

const dlDate=d=>d?new Date(d+"T12:00").toLocaleDateString("ar-u-nu-latn",{day:"numeric",month:"long",...(d.slice(0,4)===today().slice(0,4)?{}:{year:"numeric"})}):"";
const dlNum=(n,cur)=>(+n||0).toLocaleString("ar-EG-u-nu-latn",{maximumFractionDigits:dlDec(cur)});
const dlAmt=(n,cur)=>`${dlNum(n,cur)} ${DL_CUR[cur]}`;
const dlStep=cur=>dlDec(cur)===3?"0.001":"0.01";
function dlWhen(d,owes){
  if(d.start>today())return "يبدأ "+dlDate(d.start);if(!d.end)return "";
  const n=Math.round((Date.parse(d.end)-Date.parse(today()))/864e5),h=n%100;
  return n<0?(owes?"انتهت المدة":"اكتمل"):n===0?"ينتهي اليوم":n===1?"ينتهي غداً":n===2?"ينتهي بعد يومين":`ينتهي بعد ${n} ${h>=3&&h<=10?"أيام":h>10?"يوماً":"يوم"}`}
const dlvBtn=t=>`<button type="button" class="mini dl-b dl-go" data-dlv="${esc(t.id)}" aria-label="تم تسليم ${esc(t.title)}">تم التسليم</button>`;
const dlCell=(k,l,v,more)=>`<div><span>${l}</span><b data-n="${esc(k)}">${esc(v)}</b>${more?` <small>${esc(more)}</small>`:""}</div>`;

const dlPrice=x=>x.price?dlAmt(x.price,x.cur):"بلا سعر";
function dealHistory(d){const l=dealLog(d);if(!l.length)return "";
  const show={count:["عدد الفيديوهات",x=>x.count],start:["أول يوم",x=>dlDate(x.start)||"غير محدد"],end:["آخر يوم",x=>dlDate(x.end)||"غير محدد"],price:["السعر",dlPrice],bdone:["تم تسليمه قبل الكتابة هنا",x=>x.bdone],bpaid:["المدفوع قبل الكتابة هنا",x=>dlAmt(x.bpaid,x.cur)]};
  const o=l[l.length-1].from;
  return `<h3>سجل التعديلات</h3><ol class="dl-hist" data-dlhist="${esc(d.id)}">${l.map(e=>`<li>${e.at?`<span>${esc(dlDate(ymd(new Date(e.at))))}، ${esc(new Date(e.at).toLocaleTimeString("ar-u-nu-latn",{hour:"numeric",minute:"2-digit"}))}</span>`:""}${
    Object.values(show).filter(([,f])=>f(e.from)!==f(e.to)).map(([n,f])=>`<b>${n}: من ${esc(f(e.from))} إلى ${esc(f(e.to))}</b>`).join("")}${e.note?`<p dir="auto">${esc(e.note)}</p>`:""}</li>`).join("")}
    <li><span>الاتفاق الأول</span><b>${o.count} فيديو، ${esc(dlPrice(o))}، من ${esc(dlDate(o.start))} إلى ${esc(dlDate(o.end))}</b></li></ol>`}
const dlLine=(a,b,c,html)=>`<div class="dl-l"><div><b>${esc(a)}</b>${b?`<span>${esc(b)}</span>`:""}${html||""}</div>${c||""}</div>`;
const dlDayIn=t=>`<input type="date" class="dl-day" id="dl-day-${esc(t.id)}" data-dlday="${esc(t.id)}" min="2000-01-01" max="${esc(today())}" value="${esc(t.deliveredOn)}" aria-label="يوم تسليم ${esc(t.title)}">`;
function dealLists(d,list,name){
  const pays=dealPays.filter(p=>p.dealId===d.id).sort((a,b)=>b.day.localeCompare(a.day)||b.createdAt-a.createdAt),got=dealDelivered(d,list,name).sort((a,b)=>b.deliveredOn.localeCompare(a.deliveredOn));
  const egp=dealEgp(d);
  return `<h3>تم تسليمها</h3>${got.map(t=>dlLine(t.title,"",`<button type="button" class="mini dl-b" data-dlback="${esc(t.id)}" aria-label="تراجع عن تسليم ${esc(t.title)}">تراجع</button>`,dlDayIn(t))).join("")}${d.bdone?dlLine(`${d.bdone} قبل كتابة الاتفاق هنا`,""):""}${got.length||d.bdone?"":`<p class="note">لا تسليمات بعد.</p>`}
      ${d.price||pays.length||d.bpaid?`<h3>الدفعات</h3>${pays.map(p=>dlLine(dlAmt(p.amount,d.cur),dlDate(p.day)+(p.egp&&d.cur!=="EGP"?` · المستلم ${dlAmt(p.egp,"EGP")}`:""),`<button type="button" class="mini dl-b" data-dlpaydel="${esc(p.id)}" aria-label="حذف دفعة ${esc(dlAmt(p.amount,d.cur))}">حذف</button>`)).join("")}${d.bpaid?dlLine(dlAmt(d.bpaid,d.cur),"قبل كتابة الاتفاق هنا"):""}${pays.length||d.bpaid?"":`<p class="note">لا دفعات بعد.</p>`}${egp?`<p class="note">${esc(dlEgpSay(egp))}</p>`:""}`:""}${dealHistory(d)}`}
/* everything about agreements on a client's card; shut = the card is folded, so only what is left */
function dealBlock(name,shut){
  const list=dealsOf(name),form=dlForm&&dlForm.client===name?dlForm:null;
  if(!dlReady()&&!form)return "";
  if(!list.length)return form?dealFormHtml(form):shut?"":`<div><button type="button" class="mini dl-b" data-dlnew="${esc(name)}">إضافة اتفاق</button></div>`;
  const d=dealNow(list),n=dealNums(d,list,name),owes=n.left>0||n.due>0,late=owes&&d.end&&d.end<today();
  const when=dlWhen(d,owes),ed=dealLog(d)[0],head=`<div class="dl-h"><span>${d.count} فيديو، من ${esc(dlDate(d.start))} إلى ${esc(dlDate(d.end))}</span>${when?`<span class="${late?"late":""}">${esc(when)}</span>`:""}${ed&&ed.at?`<span class="dl-ed">عُدّل الاتفاق في ${esc(dlDate(ymd(new Date(ed.at))))}</span>`:""}</div>`;
  const left=dlCell("left","المتبقي",n.left,n.over?`زيادة ${n.over}`:shut?`من ${d.count} فيديو`:""),due=d.price?dlCell("due","غير المدفوع",dlAmt(n.due,d.cur),n.overpaid?`زيادة ${dlAmt(n.overpaid,d.cur)}`:shut?`من ${dlNum(d.price,d.cur)}`:""):"";
  if(shut&&!form)return `<div class="dl" data-dl="${esc(d.id)}">${head}<div class="dl-n">${left}${due}</div></div>`;
  const isOpen=x=>folded.has("dl-open:"+x.id),more=isOpen(d);
  const old=list.filter(x=>x!==d).reverse(),renew=`<button type="button" class="mini dl-b" data-dlnew="${esc(name)}">اتفاق جديد</button>`,over=!n.left||(d.end&&d.end<today());
  const foldBtn=x=>`<button type="button" class="mini dl-b fold" data-fold="dl-open:${esc(x.id)}" aria-expanded="${isOpen(x)}">${ARR}التفاصيل</button>`;
  const oldRow=x=>{if(form&&form.id===x.id)return dealFormHtml(form);const m=dealNums(x,list,name);
    return `<div class="dl-old" data-dlold="${esc(x.id)}"><span>${x.start>today()?esc(dlWhen(x))+": "+x.count+" فيديو":`اتفاق سابق حتى ${esc(dlDate(x.end))}: تم تسليم ${m.done} من ${x.count}`}${m.due?` · غير المدفوع ${esc(dlAmt(m.due,x.cur))}`:m.overpaid?` · زيادة ${esc(dlAmt(m.overpaid,x.cur))}`:""}</span>
        <span class="dl-a">${m.due?`<button type="button" class="mini dl-b dl-go" data-dlpay="${esc(x.id)}">+ دفعة</button>`:""}<button type="button" class="mini dl-b" data-dledit="${esc(x.id)}">تعديل</button>${foldBtn(x)}</span>${dealPayHtml(x,m)}${isOpen(x)?`<div class="dl-more">${dealLists(x,list,name)}</div>`:""}</div>`};
  const front=x=>{const m=dealNums(x,list,name);return x.start>today()||m.due>0||m.overpaid>0||(form&&form.id===x.id)},rest=old.filter(x=>!front(x));
  const box=form&&form.id===d.id?dealFormHtml(form):`<div class="dl" data-dl="${esc(d.id)}">${head}
    <div class="dl-n">${dlCell("done","تم تسليم",n.done)}${left}</div>
    <div class="track" role="img" aria-label="تم تسليم ${n.done} من ${d.count}"><div class="fill" style="width:${d.count?Math.min(100,Math.round(n.done/d.count*100)):0}%"></div></div>
    ${d.price?`<div class="dl-n">${dlCell("paid","المدفوع",dlAmt(n.paid,d.cur),dlEgpSay(dealEgp(d)))}${due}</div>`:""}
    <div class="dl-a">${d.price?`<button type="button" class="mini dl-b dl-go" data-dlpay="${esc(d.id)}">+ دفعة</button>`:""}<button type="button" class="mini dl-b" data-dledit="${esc(d.id)}">تعديل الاتفاق</button>${over?renew:""}${foldBtn(d)}</div>
    ${dealPayHtml(d,n)}
    ${more?`<div class="dl-more">${dealLists(d,list,name)}
      ${over?"":`<div class="dl-a">${renew}</div>`}${rest.length?`<h3>اتفاقات سابقة</h3>${rest.map(oldRow).join("")}`:""}</div>`:""}</div>`;
  const wait=dealWaiting(list,name);
  return (form&&!list.some(x=>x.id===form.id)?dealFormHtml(form):"")+box+
    old.filter(front).map(oldRow).join("")+
    (wait.length?`<div class="dl-wait"><h3>مكتملة بانتظار التسليم</h3>${wait.map(t=>dlLine(t.title,"اكتملت "+dlDate(t.doneDate),dlvBtn(t))).join("")}</div>`:"")}

/* ---- the form ---- */
/* «before» is asked for the client's first agreement only, when it began before the day it was written here; once answered it stays in the form */
const dlOthers=f=>dealsOf(f.client).filter(x=>x.id!==f.id);
const dlBefore=f=>{const r=f.row,s=dlDay(f.v.start);if(r&&(r.bdone||r.bpaid))return true;
  return !!s&&s<(r&&r.createdAt?ymd(new Date(r.createdAt)):today())&&!dlOthers(f).some(x=>x.start<=s)};
const dlChanged=f=>!!f.row&&Object.entries(dealRead(f)).some(([k,x])=>x!==f.row[k]);
const dlMe=(f,d)=>{const me={...d,id:f.id||"",createdAt:0};return [me,dlSort([...dlOthers(f),me]),f.client]};
function dlRec(f){const d=dealRead(f),n=d.start?dealDelivered(...dlMe(f,d)).length:0;return n?`تسليمات مسجّلة هنا ومحسوبة: ${n}. اكتب غيرها فقط.`:""}
function dealRead(f){const v=f.v,before=dlBefore(f),cur=DL_CUR[v.cur]?v.cur:"EGP",price=dlMoney(parseFloat(v.price),cur);
  return {count:/^\d{1,3}$/.test(String(v.count).trim())?+v.count:0,start:dlDay(v.start),end:dlDay(v.end),price:price||null,cur,bdone:before?dlInt(parseFloat(v.bdone)):0,bpaid:before?dlMoney(parseFloat(v.bpaid),cur):0}}
/* a number field gives "" for text it cannot read, and the next redraw empties it: f.odd remembers that, until the user has been told once */
const DL_ODD="تعذّرت قراءة المكتوب في هذه الخانة. اكتبه رقماً، أو اترك الخانة فارغة.";
function dealCheck(f,d){const others=dlOthers(f),odd=id=>f.odd[id];
  if(!d.count)return ["dl-count","اكتب عدد الفيديوهات، من 1 إلى 999."];
  if(!d.start)return ["dl-start","اختر أول يوم في الاتفاق."];
  if(!d.end)return ["dl-end","اختر آخر يوم في الاتفاق."];
  if(d.end<d.start)return ["dl-end","آخر يوم يجب أن يكون بعد أول يوم."];
  if(odd("dl-price"))return ["dl-price",DL_ODD];
  if(String(f.v.price).trim()&&!d.price)return ["dl-price","اكتب السعر رقماً أكبر من صفر، أو اترك الخانة فارغة."];
  if(!f.id&&others.some(x=>x.start>=d.start))return ["dl-start",`الاتفاق الجديد يبدأ بعد ${dlDate(others[others.length-1].start)}، أول يوم في الاتفاق السابق. لتغيير السابق استخدم «تعديل».`];
  for(const id of ["dl-bdone","dl-bpaid"])if(dlBefore(f)&&odd(id))return [id,DL_ODD];
  if(dlBefore(f)&&!/^\d{0,3}$/.test(String(f.v.bdone).trim()))return ["dl-bdone","اكتب عدد ما تم تسليمه رقماً صحيحاً، أو اترك الخانة فارغة."];
  if(dlBefore(f)&&parseFloat(f.v.bpaid)<0)return ["dl-bpaid","اكتب المبلغ المدفوع رقماً، أو اترك الخانة فارغة."];
  if(f.row&&d.cur!==f.row.cur&&dealPays.some(p=>p.dealId===f.id))return ["dl-cur","لهذا الاتفاق دفعات مسجّلة بالعملة السابقة. احذفها قبل تغيير العملة."];
  if(others.some(x=>x.start===d.start))return ["dl-start","يوجد اتفاق آخر يبدأ في اليوم نفسه."];
  return null}
function dealLive(f){const d=dealRead(f);if(!d.count||!d.start)return "";
  const n=dealNums(...dlMe(f,d));
  return `المتبقي ${n.left} فيديو${d.price?`، وغير المدفوع ${dlAmt(n.due,d.cur)}`:""}.`}
/* the first day of a new agreement: after a running one, and never on a day that would take a delivery from the last one */
function dlFirst(name){const list=dealsOf(name),d=list[list.length-1],T=today();if(!d)return T;
  if(d.end>=T&&(d.start>T||dealNums(d,list,name).left))return evAdd(d.end,1);
  return d.start>=T||dealDelivered(d,list,name).some(t=>t.deliveredOn===T)?evAdd(T,1):T}
/* what the chosen first day does to the other agreements; it informs and does not block */
function dlWarn(f){const d=dealRead(f),T=today();if(!d.start||(f.row&&d.start===f.row.start))return "";
  const [me,list,name]=dlMe(f,d),was=dealsOf(name),p=list[list.indexOf(me)-1],left=p&&p.end>=T?dealNums(p,was,name).left:0;
  const n=dealDelivered(me,list,name).filter(t=>{const o=dealFor(was,t.deliveredOn);return o&&o.id!==f.id}).length;
  return [n?`تسليمات تنتقل من اتفاق آخر إلى هذا الاتفاق: ${n}.`:"",left?`الاتفاق السابق مستمر حتى ${dlDate(p.end)}، والمتبقي فيه ${left} فيديو.${d.start<=p.end?" يتوقف حساب التسليمات عليه من أول يوم في هذا الاتفاق.":""}`:""].filter(Boolean).join(" ")}
function dealFormHtml(f){const v=f.v,inp=(id,k,l,at)=>`<label>${l}<input id="${esc(id)}" data-dlf="${esc(k)}" value="${esc(v[k])}" ${at}></label>`;
  return `<form class="dl dl-form" id="dl-form" autocomplete="off" novalidate><h3>${f.id?"تعديل الاتفاق":"اتفاق جديد"}</h3>
    <div class="dl-g">${inp("dl-count","count","عدد الفيديوهات",'type="number" min="1" max="999" step="1" inputmode="numeric"')}<span></span>
      ${inp("dl-start","start","من يوم",'type="date"')}${inp("dl-end","end","إلى يوم",'type="date"')}
      ${inp("dl-price","price","السعر الكامل (اختياري)",`type="number" min="0" step="${dlStep(v.cur)}" inputmode="decimal"`)}<label>العملة<select id="dl-cur" data-dlf="cur">${Object.entries(DL_CUR).map(([k,n])=>`<option value="${esc(k)}" ${k===v.cur?"selected":""}>${n}</option>`).join("")}</select></label></div>
    <div id="dl-before" ${dlBefore(f)?"":"hidden"}><p class="note">بدأ الاتفاق قبل اليوم. ما الذي تم قبل كتابته هنا؟ <span id="dl-rec">${esc(dlRec(f))}</span></p><div class="dl-g">${inp("dl-bdone","bdone","فيديوهات تم تسليمها",'type="number" min="0" max="999" step="1" inputmode="numeric"')}${inp("dl-bpaid","bpaid","المبلغ المدفوع",`type="number" min="0" step="${dlStep(v.cur)}" inputmode="decimal"`)}</div></div>
    <label id="dl-why" ${dlChanged(f)?"":"hidden"}>سبب التعديل (اختياري)، ويُحفظ في سجل التعديلات<input id="dl-note" data-dlf="note" maxlength="200" dir="auto" value="${esc(v.note||"")}"></label>
    <p class="dl-live" id="dl-warn" aria-live="polite">${esc(dlWarn(f))}</p>
    <p class="dl-live" id="dl-live" aria-live="polite">${esc(dealLive(f))}</p>${f.err?`<p class="dl-err" id="dl-err" role="alert">${esc(f.err)}</p>`:""}
    <div class="dl-a"><button class="btn primary" type="submit">حفظ</button><button class="btn" type="button" data-dlcancel="1">إلغاء</button>${f.id?`<button class="btn dl-del" type="button" data-dldel="${esc(f.id)}">حذف</button>`:""}</div></form>`}
function dealPayHtml(d,n){if(!dlPay||dlPay.deal!==d.id)return "";
  return `<form class="dl-form" id="dl-pay" autocomplete="off" novalidate><div class="dl-g"><label>المبلغ (${DL_CUR[d.cur]})<input id="dl-amt" data-dlp="amt" type="number" min="0" step="${dlStep(d.cur)}" inputmode="decimal" value="${esc(dlPay.amt)}"></label><label>يوم الدفع<input id="dl-pday" data-dlp="day" type="date" value="${esc(dlPay.day)}"></label>${d.cur==="EGP"?"":`<label>المستلم بالجنيه (اختياري)<input id="dl-egp" data-dlp="egp" type="number" min="0" step="0.01" inputmode="decimal" value="${esc(dlPay.egp||"")}"></label>`}</div>
    <p class="dl-live" id="dl-paylive" aria-live="polite">${esc(dealPayLive(d,n))}</p>${dlPay.err?`<p class="dl-err" id="dl-err" role="alert">${esc(dlPay.err)}</p>`:""}
    <div class="dl-a"><button class="btn primary" type="submit">حفظ الدفعة</button><button class="btn" type="button" data-dlcancel="1">إلغاء</button></div></form>`}
function dealPayLive(d,n){const a=dlMoney(parseFloat(dlPay.amt),d.cur),r=dlSum([d.price||0,-n.paid,-a]);return !a?"":r<0?`زيادة ${dlAmt(-r,d.cur)} عن السعر.`:`غير المدفوع بعدها ${dlAmt(r,d.cur)}.`}
const dealName=d=>{const c=clients.find(x=>x.id===d.clientId);return c?cname(c.name):""};
document.addEventListener("input",e=>{const t=e.target;if(!t.dataset)return;
  if(t.dataset.dlf&&dlForm){dlForm.v[t.dataset.dlf]=t.value;dlForm.odd[t.id]=t.validity.badInput;if(t.dataset.dlf==="cur")for(const i of ["#dl-price","#dl-bpaid"]){const el=$(i);if(el)el.step=dlStep(t.value)}const m=$("#dl-warn");if(m)m.textContent=dlWarn(dlForm);const b=$("#dl-before"),l=$("#dl-live"),r=$("#dl-rec");if(b)b.hidden=!dlBefore(dlForm);if(r)r.textContent=dlRec(dlForm);const w=$("#dl-why");if(w)w.hidden=!dlChanged(dlForm);if(l)l.textContent=dealLive(dlForm)}
  if(t.dataset.dlp&&dlPay){dlPay[t.dataset.dlp]=t.value;if(t.dataset.dlp==="egp")dlPay.odd=t.validity.badInput;const d=deals.find(x=>x.id===dlPay.deal),l=$("#dl-paylive");if(d&&l){const n=dealName(d);l.textContent=dealPayLive(d,dealNums(d,dealsOf(n),n))}}});
const dlFocus=s=>{const el=document.querySelector(s);if(el)el.focus()};
/* after a press that removes its own button: the next one like it on the card, or the card's name */
function dlKeep(b,name){const sel=["[data-dlv]","[data-dlback]","[data-dlpaydel]"].find(s=>b.matches(s)),card=()=>{const f=document.querySelector(`[data-fold="cl:${CSS.escape(name)}"]`);return f&&f.closest(".proj")},all=()=>card()?[...card().querySelectorAll(sel)]:[],at=all().indexOf(b);
  return ()=>{const l=all(),el=l[Math.min(at,l.length-1)]||(card()&&card().querySelector(".fold"));if(el)el.focus({preventScroll:true})}}
const dlFail=()=>toast("تعذّر الحفظ. تحقق من الاتصال ثم أعد المحاولة.");

document.addEventListener("submit",async e=>{
  if(e.target.id==="dl-form"){e.preventDefault();const f=dlForm;if(!f||f.busy)return;
    if(f.id&&!deals.some(x=>x.id===f.id)){f.id="";f.row=null;f.err="حُذف هذا الاتفاق من جهاز آخر. اضغط «حفظ» لكتابته من جديد.";render();dlFocus("#dl-count");return}
    const d=dealRead(f),bad=dealCheck(f,d);
    if(bad){f.err=bad[1];f.odd[bad[0]]=false;render();dlFocus("#"+bad[0]);return}
    if(!dealsCol||!clientsCol){dlFail();return}
    f.busy=true;let id=f.id;
    try{if(id){const now=deals.find(x=>x.id===id),ch=Object.entries(d).filter(([k,x])=>x!==f.row[k]&&x!==now[k]);
      if(ch.length){const from=dlTerms(now),to=Object.fromEntries(ch);await dealsCol.doc(id).update(to);await dealEditsCol.doc("e"+sid()).set({dealId:id,at:Date.now(),from,to:{...from,...to},note:String(f.v.note||"").trim().slice(0,200)})}}   // only what changed here: another device may have changed the rest

      else{let c=clients.find(x=>cname(x.name)===f.client),cid=c&&c.id;
        if(!cid){cid="c"+sid();await clientsCol.doc(cid).set({name:f.client,createdAt:Date.now(),mode:"single",target:null,since:""})}
        id="d"+sid();await dealsCol.doc(id).set({clientId:cid,...d,createdAt:Date.now()})}}
    catch(_){f.busy=false;dlFail();return}
    dlForm=null;render();dlFocus(`[data-dledit="${CSS.escape(id)}"]`);toast("تم حفظ الاتفاق"+capHeld());return}
  if(e.target.id==="dl-pay"){e.preventDefault();const p=dlPay;if(!p||p.busy)return;const cur=(deals.find(x=>x.id===p.deal)||{}).cur,amount=dlMoney(parseFloat(p.amt),cur),day=dlDay(p.day),egp=cur==="EGP"?0:dlMoney(parseFloat(p.egp),"EGP");
    if(!amount||!day){p.err=amount?"اختر يوم الدفع.":"اكتب مبلغاً أكبر من صفر.";render();dlFocus(amount?"#dl-pday":"#dl-amt");return}
    const bad=cur==="EGP"?"":p.odd?DL_ODD:String(p.egp||"").trim()&&!egp?"اكتب المبلغ المستلم بالجنيه رقماً أكبر من صفر، أو اترك الخانة فارغة.":"";
    if(bad){p.err=bad;p.odd=false;render();dlFocus("#dl-egp");return}
    if(!dealPaysCol){dlFail();return}
    p.busy=true;const id="p"+sid();
    try{await dealPaysCol.doc(id).set({dealId:p.deal,amount,...(egp?{egp}:{}),day,createdAt:Date.now()})}catch(_){p.busy=false;dlFail();return}
    dlPay=null;render();dlFocus(`[data-dlpay="${CSS.escape(p.deal)}"]`);
    toast("تم حفظ الدفعة"+capHeld(),async()=>{try{await dealPaysCol.doc(id).delete();render()}catch(_){dlFail()}})}});

async function dealDeliver(t){
  if(subsOf(t.id).some(s=>s.status!=="done")){openResolve(t.id);return false}
  const was=t.status==="done",on={deliveredOn:today()};
  if(!(was?await write(t.id,on):await applyDone(t,true,on)))return false;
  sndDone();render();
  toast(`تم تسليم «${clip(t.title,30)}»`+capHeld(),async()=>{const c=tasks.find(x=>x.id===t.id);if(!c||!c.deliveredOn)return;
    window.evSrc="undo";const p=was?write(c.id,{deliveredOn:null}):applyDone(c,false);window.evSrc=null;await p;render()});
  return true}
/* the day of a delivery, corrected. The line can move to another agreement or lose its place in the list, so the focus is put back by hand */
async function dealDay(id,v){
  const t=tasks.find(x=>x.id===id),was=t?dlDay(t.deliveredOn):"",el=document.getElementById("dl-day-"+id);if(!was||v===was)return;
  if(!dlDay(v)||v<"2000-01-01"||v>today()){if(el){el.value=was;pkSync()}toast("لم يتغيّر يوم التسليم. اختر يوماً لا يأتي بعد اليوم.");return}
  const name=cname(t.client),list=dealsOf(name),to=dealFor(list,v),a=document.activeElement,k=[...a.attributes].find(x=>/^data-(dl|fold)/.test(x.name)),keep=dlKeep(a,name);
  const okk=await write(id,{deliveredOn:v});render();
  if(a!==document.body&&document.activeElement===document.body){const n=k&&document.querySelector(`[${k.name}="${CSS.escape(k.value)}"]`);if(n)n.focus({preventScroll:true});else keep()}
  if(okk)toast((!to?"تم تغيير يوم التسليم، وهو قبل أول اتفاق، لذلك لا يُحسب":to!==dealFor(list,was)?"تم تغيير يوم التسليم، وانتقل إلى اتفاق آخر":"تم تغيير يوم التسليم")+capHeld(),async()=>{const c=tasks.find(x=>x.id===id);if(!c||c.deliveredOn!==v||!await write(id,{deliveredOn:was}))return;
    /* a redraw keeps what is in the field while the cursor is there, and leaving it would save the undone day again */
    const f=document.getElementById("dl-day-"+id);if(f&&f.value===v){f.value=was;pkSync()}render()})}
/* a day chosen in the picker is saved at once. A typed one (.pk-typing) passes through other whole days, and a redraw loses the place in the field:
   it is saved with Enter or on leaving, a moment later, so the press that left the field still finds its button */
document.addEventListener("change",e=>{const t=e.target;if(t.dataset&&t.dataset.dlday&&!t.classList.contains("pk-typing"))dealDay(t.dataset.dlday,t.value)});
document.addEventListener("keydown",e=>{const t=e.target;if(e.key==="Enter"&&t.dataset&&t.dataset.dlday)dealDay(t.dataset.dlday,t.value)});
document.addEventListener("focusout",e=>{const t=e.target;if(!t.dataset||!t.dataset.dlday)return;const v=t.value;
  setTimeout(()=>{const a=focusEl();if(!a||a.id!==t.id)dealDay(t.dataset.dlday,v)},300)});
async function dealDelete(id){
  const row=deals.find(d=>d.id===id),pays=dealPays.filter(p=>p.dealId===id),log=dealEdits.filter(p=>p.dealId===id);if(!row)return;const name=dealName(row);
  try{await dealsCol.doc(id).delete();for(const p of pays)await dealPaysCol.doc(p.id).delete();for(const p of log)await dealEditsCol.doc(p.id).delete()}catch(_){dlFail();return}
  dlForm=null;render();dlFocus(`[data-fold="cl:${CSS.escape(name)}"]`);
  toast("تم حذف الاتفاق"+capHeld(),async()=>{const put=(c,{id,...x})=>c.doc(id).set(x);try{await put(dealsCol,row);for(const p of pays)await put(dealPaysCol,p);for(const p of log)await put(dealEditsCol,p);render()}catch(_){dlFail()}})}
/* capture: these buttons sit inside a task's row, and a click on the row opens the editor */
document.addEventListener("click",async e=>{
  const b=e.target.closest&&e.target.closest("[data-dlv],[data-dlback],[data-dlnew],[data-dledit],[data-dldel],[data-dlpay],[data-dlpaydel],[data-dlcancel]");if(!b)return;
  e.stopPropagation();const x=b.dataset;
  if(x.dlv||x.dlback){const t=tasks.find(y=>y.id===(x.dlv||x.dlback));if(!t)return;
    const keep=dlKeep(b,cname(t.client));
    if(x.dlv){if(await dealDeliver(t))keep()}else{const was=t.deliveredOn;if(!await write(t.id,{deliveredOn:null}))return;render();keep();
      toast(`تم التراجع عن تسليم «${clip(t.title,30)}»`+capHeld(),async()=>{const c=tasks.find(y=>y.id===t.id);if(c&&c.status==="done"&&!c.deliveredOn&&await write(c.id,{deliveredOn:was}))render()})}return}
  if((x.dlnew||x.dledit||x.dlpay||x.dlcancel)&&document.activeElement)document.activeElement.blur();   // render() keeps what is typed in the focused field: not for another form
  if(x.dlcancel){const f=dlForm,p=dlPay;dlForm=dlPay=null;render();dlFocus(p?`[data-dlpay="${CSS.escape(p.deal)}"]`:f&&f.id?`[data-dledit="${CSS.escape(f.id)}"]`:f?`[data-dlnew="${CSS.escape(f.client)}"]`:"#view");return}
  if(x.dlnew!==undefined){const c=clients.find(y=>cname(y.name)===x.dlnew),pk=c&&c.mode!=="single"&&c.target>0&&!dealsOf(x.dlnew).length?c:null,last=dealsOf(x.dlnew).pop();
    dlPay=null;dlForm={client:x.dlnew,id:"",row:null,odd:{},v:{count:pk?pk.target:last?last.count:"",start:pk&&dlDay(pk.since)||dlFirst(x.dlnew),end:"",price:last&&last.price||"",cur:last?last.cur:"EGP",bdone:"",bpaid:""}};folded.delete("cl:"+x.dlnew);render();dlFocus("#dl-count");return}
  if(x.dledit){const d=deals.find(y=>y.id===x.dledit);if(!d)return;
    dlPay=null;dlForm={client:dealName(d),id:d.id,row:d,odd:{},v:{count:d.count||"",start:d.start,end:d.end,price:d.price||"",cur:d.cur,bdone:d.bdone||"",bpaid:d.bpaid||""}};render();dlFocus("#dl-count");return}
  if(x.dldel){if(x.sure!=="1"){x.sure="1";const n=dealPays.filter(p=>p.dealId===x.dldel).length;b.textContent=n?`حذف نهائياً مع دفعاته (${n})؟`:"حذف نهائياً؟";return}await dealDelete(x.dldel);return}
  if(x.dlpay){dlForm=null;dlPay={deal:x.dlpay,amt:"",day:today()};render();dlFocus("#dl-amt");return}
  if(x.dlpaydel){const p=dealPays.find(y=>y.id===x.dlpaydel);if(!p)return;const {id,...row}=p,d=deals.find(y=>y.id===p.dealId),keep=dlKeep(b,d?dealName(d):"");
    try{await dealPaysCol.doc(id).delete()}catch(_){dlFail();return}render();keep();
    toast("تم حذف الدفعة"+capHeld(),async()=>{try{await dealPaysCol.doc(id).set(row);render()}catch(_){dlFail()}})}
},true);
