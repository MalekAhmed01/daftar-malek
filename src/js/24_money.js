/* ===== money: a page per month, like the owner's two sheets ===== */
let mnyOn=false,mnyCfg={charity:15},mnyM={},mnyMonth="",mnyOpen=new Set();   // mnyOpen: on a phone, the rows whose form is open ("job|id")
const mnyBusy=()=>{const a=document.activeElement;return !!(a&&a.closest&&a.closest("#mny")&&!a.closest(".mny-mn,.mny-open"))};   // typing is not interrupted; a pressed arrow or row is not typing
const mnyDoc=m=>{const x=mnyM[m]||{};return {m,upd:+x.upd||0,avail:+x.avail||0,exp:Array.isArray(x.exp)?x.exp:[],jobs:Array.isArray(x.jobs)?x.jobs:[]}};
const mnyN=n=>String(Math.round((+n||0)*100)/100);
const mnyFmt=n=>(Math.round((+n||0)*100)/100).toLocaleString("ar-EG-u-nu-latn");
const mnyMName=(m,w)=>{const [y,mo]=m.split("-").map(Number);return new Date(y,mo-1,1).toLocaleDateString("ar-EG-u-nu-latn",{month:w||"short"})};
const mnyMonths=y=>Array.from({length:12},(_,i)=>y+"-"+String(i+1).padStart(2,"0"));
const mnyJobCh=j=>(+j.paid||0)*(mnyCfg.charity||0)/100;
function mnyIncome(m){const d=mnyDoc(m);let work=0,paid=0,ch=0;d.jobs.forEach(j=>{work+=+j.price||0;paid+=+j.paid||0;ch+=mnyJobCh(j)});return {work,paid,left:work-paid,ch,after:work-ch,n:d.jobs.length}}
function mnyExpense(m){const d=mnyDoc(m);let total=0,paid=0;d.exp.forEach(e=>{total+=+e.amount||0;if(e.done)paid+=+e.amount||0});return {total,paid,avail:d.avail,left:d.avail-paid,n:d.exp.length}}
const mnyCard=(v,l)=>`<div><b>${v}</b><span>${l}</span></div>`;
const mnyIncomeSum=m=>{const s=mnyIncome(m);return mnyCard(mnyFmt(s.work),"إجمالي الشغل")+mnyCard(mnyFmt(s.paid),"إجمالي المدفوع")+mnyCard(mnyFmt(s.left),"باقي الفلوس")+mnyCard(mnyFmt(s.ch),"إجمالي الصدقة")+mnyCard(mnyFmt(s.after),"بعد الصدقة")};
const mnyExpSum=m=>{const s=mnyExpense(m);return mnyCard(mnyFmt(s.total),"قيمة المصاريف")+mnyCard(mnyFmt(s.paid),"المصاريف المدفوعة")+mnyCard(mnyFmt(s.left),"المتبقي المتاح")};
function mnyYearTable(y){
  const rows=mnyMonths(y).map(m=>{const i=mnyIncome(m),e=mnyExpense(m);if(!i.n&&!e.n)return `<tr><th scope="row" class="hb-n">${esc(mnyMName(m,"long"))}</th><td class="hb-s" colspan="6">–</td></tr>`;
    return `<tr><th scope="row" class="hb-n">${esc(mnyMName(m,"long"))}</th><td>${mnyFmt(i.work)}</td><td>${mnyFmt(i.paid)}</td><td>${mnyFmt(i.left)}</td><td>${mnyFmt(i.ch)}</td><td>${mnyFmt(i.after)}</td><td>${mnyFmt(e.paid)}</td></tr>`}).join("");
  return `<div class="hb-wrap" role="region" aria-label="ملخص السنة" tabindex="0"><table class="hb-t mny-t"><caption class="sr-only">ملخص سنة ${esc(y)} شهر بشهر (بالجنيه)</caption><thead><tr><th scope="col" class="hb-n">الشهر</th><th scope="col">إجمالي الشغل</th><th scope="col">المدفوع</th><th scope="col">باقي الفلوس</th><th scope="col">الصدقة</th><th scope="col">بعد الصدقة</th><th scope="col">مصاريف مدفوعة</th></tr></thead><tbody>${rows}</tbody></table></div>`}
const mnyIn=(kind,id,f,v,t,lab,extra)=>`<input class="mny-i" type="${t||"text"}" ${t!=="number"?'dir="auto"':'step="0.01" min="0" inputmode="decimal"'} data-mf="${kind}|${esc(id)}|${f}" value="${esc(v==null?"":v)}" aria-label="${esc(lab)}" ${extra||""}>`;
// a name, and the client under it: each keeps its own direction, so a long English one is cut at its end
const mnyWho=(name,client)=>`<span class="mny-who"><span dir="auto">${esc(name||"بدون اسم")}</span>${client?`<small dir="auto">${esc(client)}</small>`:""}</span>`;
// on a phone a row is this one line (the name, and what is left or due); pressing it opens the row's form under it
function mnyLine(kind,x){
  const [n,l]=kind==="job"?((+x.price||0)>(+x.paid||0)?[mnyFmt(x.price-(+x.paid||0)),"الباقي"]:+x.price?[mnyFmt(x.price),"مدفوع"]:+x.paid?[mnyFmt(x.paid),"مدفوع، بدون سعر"]:["–","بدون سعر"])
    :+x.amount?[mnyFmt(x.amount),x.done?"مدفوع":+x.day?"يوم "+(+x.day):"لم يُدفع"]:["–","بدون قيمة"];
  return `${mnyWho(x.name,x.client)}<span class="mny-amt"><b>${n}</b><small>${l}</small></span><i class="mny-chev" aria-hidden="true"></i>`}
const mnyLineTd=(kind,x)=>{const k=kind+"|"+x.id;return `<td class="mny-linetd"><button type="button" class="mny-open" data-mnyopen="${esc(k)}" aria-expanded="${mnyOpen.has(k)}">${mnyLine(kind,x)}</button></td>`};
const mnyTr=(kind,x)=>`<tr data-row="${esc(x.id)}"${mnyOpen.has(kind+"|"+x.id)?' class="open"':""}>${mnyLineTd(kind,x)}`;
// what is still owed to me (every month) and what I still have to pay this month, before the tables
function mnyOverview(m){
  const owed=[];Object.keys(mnyM).sort().forEach(mm=>mnyDoc(mm).jobs.forEach(j=>{const r=(+j.price||0)-(+j.paid||0);if(r>0)owed.push({mm,j,r})}));
  const due=mnyDoc(m).exp.filter(e=>!e.done&&(+e.amount||0)>0).sort((a,b)=>(+a.day||32)-(+b.day||32));
  const T=today(),past=e=>+e.day&&(m<T.slice(0,7)||(m===T.slice(0,7)&&+e.day<+T.slice(8)));
  const box=(cls,title,total,rows,none)=>`<section class="mny-sec ${cls}"><h2>${title}${rows.length?` · <b>${mnyFmt(total)}</b>`:""}</h2>${rows.length?`<ul tabindex="0" aria-label="${title}">${rows.join("")}</ul>`:`<p class="note">${none}</p>`}</section>`;
  return `<div class="mny-over">${box("mny-owed","فلوس لك عند الآخرين",owed.reduce((a,x)=>a+x.r,0),owed.map(x=>`<li><button type="button" data-mnym="${esc(x.mm)}" data-mnyrow="job|${esc(x.j.id)}">${mnyWho(x.j.name,x.j.client)}<small>${esc(mnyMName(x.mm,"long"))}</small><b>${mnyFmt(x.r)}</b></button></li>`),"لا يوجد مبلغ متبقٍ لك.")}
    ${box("mny-due","مصاريف لم تُدفع هذا الشهر",due.reduce((a,e)=>a+(+e.amount||0),0),due.map(e=>`<li class="${past(e)?"late":""}">${mnyWho(e.name)}<small>${+e.day?"يوم "+(+e.day)+(past(e)?" · فات موعدها":""):""}</small><b>${mnyFmt(e.amount)}</b></li>`),"كل المصاريف مدفوعة.")}</div>`}
function mnyJobsTable(d){
  const rows=d.jobs.map(j=>`${mnyTr("job",j)}<td class="hb-n" data-label="الشغلانة">${mnyIn("job",j.id,"name",j.name,"text","اسم الشغلانة","maxlength=80")}</td><td data-label="العميل">${mnyIn("job",j.id,"client",j.client,"text","العميل","maxlength=60")}</td>
    <td data-label="السعر">${mnyIn("job",j.id,"price",j.price?mnyN(j.price):"","number","السعر")}</td><td data-label="المدفوع">${mnyIn("job",j.id,"paid",j.paid?mnyN(j.paid):"","number","المدفوع")}</td>
    <td class="hb-s" data-label="الباقي" data-calc="rem|${esc(j.id)}">${mnyFmt((+j.price||0)-(+j.paid||0))}</td><td class="hb-s" data-label="الصدقة" data-calc="ch|${esc(j.id)}">${mnyFmt(mnyJobCh(j))}</td>
    <td data-label="اتصدقت؟"><input type="checkbox" class="mny-ck" data-mf="job|${esc(j.id)}|gave" ${j.gave?"checked":""} aria-label="اتصدقت؟ ${esc(j.name||"")}"></td><td data-label="ملاحظات">${mnyIn("job",j.id,"note",j.note,"text","ملاحظات","maxlength=120")}</td>
    <td><button type="button" class="mini" data-mnydel="job|${esc(j.id)}" aria-label="شيل سطر ${esc(j.name||"")}">×</button></td></tr>`).join("");
  return `<div class="hb-wrap" role="region" aria-label="جدول الدخل" tabindex="0"><table class="hb-t mny-t mny-in"><caption class="sr-only">الدخل: كل صف شغلانة</caption><thead><tr><th scope="col" class="hb-n">الشغلانة</th><th scope="col">العميل</th><th scope="col">السعر</th><th scope="col">المدفوع</th><th scope="col">الباقي</th><th scope="col">الصدقة</th><th scope="col">اتصدقت؟</th><th scope="col">ملاحظات</th><th scope="col"><span class="sr-only">شيل</span></th></tr></thead><tbody>${rows||`<tr><td colspan="9" class="hb-s">مفيش شغل متسجل الشهر ده</td></tr>`}</tbody></table></div>`}
function mnyExpTable(d){
  const rows=d.exp.map(e=>`${mnyTr("exp",e)}<td class="hb-n" data-label="المصروف">${mnyIn("exp",e.id,"name",e.name,"text","المصروف","maxlength=60")}</td><td data-label="القيمة">${mnyIn("exp",e.id,"amount",e.amount?mnyN(e.amount):"","number","القيمة")}</td>
    <td data-label="يوم الاستحقاق">${mnyIn("exp",e.id,"day",e.day||"","number","يوم الاستحقاق",'min=1 max=31 step=1')}</td><td data-label="اتدفع؟"><input type="checkbox" class="mny-ck" data-mf="exp|${esc(e.id)}|done" ${e.done?"checked":""} aria-label="اتدفع؟ ${esc(e.name||"")}"></td>
    <td data-label="ملاحظات">${mnyIn("exp",e.id,"note",e.note,"text","ملاحظات","maxlength=120")}</td><td><button type="button" class="mini" data-mnydel="exp|${esc(e.id)}" aria-label="شيل ${esc(e.name||"")}">×</button></td></tr>`).join("");
  return `<div class="hb-wrap" role="region" aria-label="جدول المصاريف" tabindex="0"><table class="hb-t mny-t mny-in"><caption class="sr-only">المصاريف: كل صف مصروف</caption><thead><tr><th scope="col" class="hb-n">المصروف</th><th scope="col">القيمة</th><th scope="col">يوم الاستحقاق</th><th scope="col">اتدفع؟</th><th scope="col">ملاحظات</th><th scope="col"><span class="sr-only">شيل</span></th></tr></thead><tbody>${rows||`<tr><td colspan="6" class="hb-s">مفيش مصاريف متسجلة الشهر ده</td></tr>`}</tbody></table></div>`}
function moneyView(){
  const T=today(),y0=(mnyMonth||T.slice(0,7)).slice(0,4),m=mnyMonth||T.slice(0,7),d=mnyDoc(m),prev=mnyDoc(mnyShift(m,-1));
  const tabs=`<div class="ds-chips mny-tabs" role="group" aria-label="الشهر">${mnyMonths(y0).map(mm=>`<button type="button" class="ds-c" data-mnym="${mm}" aria-pressed="${mm===m}">${esc(mnyMName(mm))}</button>`).join("")}</div>`;
  // a phone has one line for the month: the one before, a list to pick from, the one after
  const ys=[...new Set([...Object.keys(mnyM).map(k=>k.slice(0,4)),y0,T.slice(0,4),String(+T.slice(0,4)-1)])].filter(y=>/^\d{4}$/.test(y)).sort(),last=ys[ys.length-1]+"-12";
  const all=[];for(let y=+ys[0];y<=+ys[ys.length-1];y++)all.unshift(String(y));
  const name=mm=>mnyMName(mm,"long")+" "+mm.slice(0,4);
  const one=`<div class="mny-mn"><button type="button" class="btn" data-mnymv="-1" aria-label="الشهر السابق: ${esc(name(mnyShift(m,-1)))}">${pkArr(-1)}</button><select id="mny-ms" aria-label="الشهر">${all.map(y=>`<optgroup label="${esc(y)}">${mnyMonths(y).map(mm=>`<option value="${esc(mm)}"${mm===m?" selected":""}>${esc(name(mm))}</option>`).join("")}</optgroup>`).join("")}</select><button type="button" class="btn" data-mnymv="1" aria-label="الشهر التالي: ${esc(name(mnyShift(m,1)))}" ${m>=last?"disabled":""}>${pkArr(1)}</button></div>`;
  const yr=`<div class="hb-nav mny-yr"><button type="button" class="btn" data-mnyy="-1" aria-label="السنة اللي قبلها">${pkArr(-1)}</button><b aria-live="polite">${esc(y0)}</b><button type="button" class="btn" data-mnyy="1" aria-label="السنة اللي بعدها" ${+y0>=+T.slice(0,4)?"disabled":""}>${pkArr(1)}</button></div>`;
  const doneTasks=tasks.filter(t=>t.status==="done"&&t.area==="work"&&t.client&&!parentOf(t)&&(t.doneDate||"").slice(0,7)===m&&!d.jobs.some(j=>j.taskId===t.id));
  const pick=doneTasks.length?`<details class="mny-pick"><summary>+ من تاسك عميل خلص الشهر ده (${doneTasks.length})</summary><div class="ds-chips">${doneTasks.slice(0,20).map(t=>`<button type="button" class="ds-c" data-mnytask="${esc(t.id)}">${esc(clip(t.title,40))} · ${esc(t.client)}</button>`).join("")}</div></details>`:"";
  return `<div id="mny"><div class="mny-top">${one}${yr}${tabs}</div>
   <div id="mny-over">${mnyOverview(m)}</div>
   <section class="mny-sec"><h2>الدخل · ${esc(mnyMName(m,"long"))}</h2>
    <label class="mny-rate">نسبة الصدقة % من المدفوع <input type="number" id="mny-ch" min="0" max="100" step="0.5" inputmode="decimal" value="${mnyN(mnyCfg.charity)}"></label>
    <div class="hb-sum mny-sum5" id="mny-sum-job">${mnyIncomeSum(m)}</div>${mnyJobsTable(d)}
    <div class="mny-row"><button type="button" class="btn" data-mnyadd="job">+ سطر شغل</button></div>${pick}</section>
   <section class="mny-sec"><h2>المصاريف · ${esc(mnyMName(m,"long"))}</h2>
    <label class="mny-rate">المتاح للصرف <input type="number" id="mny-av" min="0" step="0.01" inputmode="decimal" data-mf="doc|${m}|avail" value="${d.avail?mnyN(d.avail):""}" placeholder="اكتبه بإيدك"></label>
    <div class="hb-sum" id="mny-sum-exp">${mnyExpSum(m)}</div>${mnyExpTable(d)}
    <div class="mny-row"><button type="button" class="btn" data-mnyadd="exp">+ مصروف</button>${prev.exp.length?`<button type="button" class="btn" data-mnycopy="1">انسخ مصاريف ${esc(mnyMName(mnyShift(m,-1),"long"))} (${prev.exp.length})</button>`:""}</div></section>
   <section class="mny-sec"><h2>ملخص السنة · ${esc(y0)}</h2>${mnyYearTable(y0)}<p class="note">كل الأرقام بالجنيه. الصدقة = المدفوع × النسبة، وبعد الصدقة = إجمالي الشغل − الصدقة.</p></section></div>`}
const mnyShift=(m,n)=>{const [y,mo]=m.split("-").map(Number);const d=new Date(y,mo-1+n,1);return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")};
/* only what was changed is written (rows by id, see docPatch), so what another device added to the month stays. It is written at
   once: a save that waited would redraw the page under the click or Tab that left the cell. */
const MNY_HOW={jobs:"rows",exp:"rows"};
async function mnySave(m,change){
  const d={m,upd:Date.now(),...change},was=mnyM[m];mnyM[m]=docMerge(mnyDoc(m),d,MNY_HOW);
  try{await db.collection("moneymonths").doc(m).patch(d,MNY_HOW,{m,avail:0,exp:[],jobs:[]})}catch(_){if(was)mnyM[m]=was;else delete mnyM[m];render();toast("ماتحفظش، جرّب تاني")}}
const MNY_LIST={job:"jobs",exp:"exp"};
function mnyRefresh(){
  const m=mnyMonth||today().slice(0,7),d=mnyDoc(m);
  // a moment later, and only when it changed: redrawing under a press that left a cell would swallow it
  setTimeout(()=>{const o=document.getElementById("mny-over");if(!o)return;const next=document.createElement("div");next.innerHTML=mnyOverview(m);if(next.innerHTML!==o.innerHTML)o.innerHTML=next.innerHTML},300);
  const a=document.getElementById("mny-sum-job"),b=document.getElementById("mny-sum-exp");if(a)a.innerHTML=mnyIncomeSum(m);if(b)b.innerHTML=mnyExpSum(m);
  d.jobs.forEach(j=>{const r=document.querySelector('[data-calc="rem|'+CSS.escape(j.id)+'"]'),c=document.querySelector('[data-calc="ch|'+CSS.escape(j.id)+'"]');if(r)r.textContent=mnyFmt((+j.price||0)-(+j.paid||0));if(c)c.textContent=mnyFmt(mnyJobCh(j))});
  for(const [kind,rows] of [["job",d.jobs],["exp",d.exp]])rows.forEach(x=>{const b=document.querySelector('[data-mnyopen="'+CSS.escape(kind+"|"+x.id)+'"]'),h=mnyLine(kind,x);if(b&&b.dataset.h!==h){b.dataset.h=h;b.innerHTML=h}});
  const yt=document.querySelector('[aria-label="ملخص السنة"]');if(yt)yt.outerHTML=mnyYearTable(m.slice(0,4))}
document.addEventListener("change",async e=>{
  const t=e.target;if(!t)return;
  if(t.id==="mny-on"){mnyOn=t.checked;try{await db.collection("config").doc("money").set({on:mnyOn,charity:mnyCfg.charity})}catch(_){toast("ماتحفظش، جرّب تاني")}if(!mnyOn&&view==="money")goView("today");else render();return}
  if(t.id==="mny-ch"){const v=Math.max(0,Math.min(100,+t.value||0));mnyCfg={charity:v};try{await db.collection("config").doc("money").set({on:mnyOn,charity:v})}catch(_){toast("ماتحفظش، جرّب تاني")}mnyRefresh();return}
  if(t.id==="mny-ms"){mnyMonth=t.value;render();const s=$("#mny-ms");if(s)s.focus();return}
  const f=t.dataset&&t.dataset.mf;if(!f||view!=="money")return;const [kind,id,field]=f.split("|"),m=mnyMonth||today().slice(0,7),d=mnyDoc(m);
  const num=["price","paid","amount","avail","day"].includes(field),val=t.type==="checkbox"?t.checked:num?Math.max(0,+t.value||0):t.value.slice(0,120);
  if(kind!=="doc"&&!d[MNY_LIST[kind]].some(r=>r.id===id))return;
  await mnySave(m,kind==="doc"?{[field]:val}:{[MNY_LIST[kind]]:[{id,[field]:val}]});mnyRefresh()});
document.addEventListener("click",async e=>{
  if(view!=="money")return;let b;const m=mnyMonth||today().slice(0,7);
  if((b=e.target.closest("[data-mnym]"))){const k=b.dataset.mnyrow;mnyMonth=b.dataset.mnym;if(k)mnyOpen=new Set([k]);render();
    const r=k&&document.querySelector('[data-mnyopen="'+CSS.escape(k)+'"]');if(r){(r.offsetParent?r:r.closest("tr")).scrollIntoView({block:"center"});r.focus({preventScroll:true})}return}
  if((b=e.target.closest("[data-mnyopen]"))){const k=b.dataset.mnyopen,on=!mnyOpen.has(k);if(on)mnyOpen.add(k);else mnyOpen.delete(k);b.setAttribute("aria-expanded",on);b.closest("tr").classList.toggle("open",on);return}
  if((b=e.target.closest("[data-mnymv]"))){const v=b.dataset.mnymv;mnyMonth=mnyShift(m,+v);render();const n=document.querySelector('[data-mnymv="'+(v==="1"?1:-1)+'"]');if(n)(n.disabled?$("#mny-ms"):n).focus();return}
  if((b=e.target.closest("[data-mnyy]"))){const y=+m.slice(0,4)+ +b.dataset.mnyy;mnyMonth=y+"-"+m.slice(5);render();return}
  const d=mnyDoc(m);
  if((b=e.target.closest("[data-mnyadd]"))){const k=b.dataset.mnyadd,id="r"+sid();
    const row=k==="job"?{id,name:"",client:"",price:0,paid:0,gave:false,note:""}:{id,name:"",amount:0,day:"",done:false,note:""};
    await mnySave(m,{[MNY_LIST[k]]:[{...row,_add:d[MNY_LIST[k]].length}]});mnyOpen=new Set([k+"|"+id]);render();const el=document.querySelector('[data-mf="'+CSS.escape(k+"|"+id+"|name")+'"]');if(el)el.focus();return}
  if((b=e.target.closest("[data-mnytask]"))){const t=tasks.find(x=>x.id===b.dataset.mnytask);if(!t)return;
    const id="r"+sid();await mnySave(m,{jobs:[{id,name:t.title.slice(0,80),client:t.client||"",price:0,paid:0,gave:false,note:"",taskId:t.id,_add:d.jobs.length}]});mnyOpen=new Set(["job|"+id]);render();return}
  if((b=e.target.closest("[data-mnycopy]"))){const p=mnyDoc(mnyShift(m,-1));
    const exp=p.exp.map((x,i)=>({id:"r"+sid(),name:x.name,amount:x.amount,day:x.day,done:false,note:"",_add:d.exp.length+i}));
    await mnySave(m,{exp,...(d.avail?{}:{avail:p.avail})});render();toast("اتنسخت، علّم اللي اتدفع");return}
  if((b=e.target.closest("[data-mnydel]"))){const [k,id]=b.dataset.mnydel.split("|"),key=MNY_LIST[k],i=d[key].findIndex(r=>r.id===id);if(i<0)return;
    const gone=d[key][i];await mnySave(m,{[key]:[{id,_del:true}]});render();toast("اتشال",async()=>{await mnySave(m,{[key]:[{...gone,_add:i}]});render()})}});
