/* ===== money: a page per month, like the owner's two sheets ===== */
let mnyOn=false,mnyCfg={charity:15},mnyM={},mnyMonth="";
const mnyBusy=()=>{const a=document.activeElement;return !!(a&&a.closest&&a.closest("#mny"))};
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
const mnyIn=(kind,id,f,v,t,lab,extra)=>`<input class="mny-i" type="${t||"text"}" ${t==="number"?'step="0.01" min="0" inputmode="decimal"':""} data-mf="${kind}|${esc(id)}|${f}" value="${esc(v==null?"":v)}" aria-label="${esc(lab)}" ${extra||""}>`;
function mnyJobsTable(d){
  const rows=d.jobs.map(j=>`<tr data-row="${esc(j.id)}"><td class="hb-n">${mnyIn("job",j.id,"name",j.name,"text","اسم الشغلانة","maxlength=80")}</td><td>${mnyIn("job",j.id,"client",j.client,"text","العميل","maxlength=60")}</td>
    <td>${mnyIn("job",j.id,"price",j.price?mnyN(j.price):"","number","السعر")}</td><td>${mnyIn("job",j.id,"paid",j.paid?mnyN(j.paid):"","number","المدفوع")}</td>
    <td class="hb-s" data-calc="rem|${esc(j.id)}">${mnyFmt((+j.price||0)-(+j.paid||0))}</td><td class="hb-s" data-calc="ch|${esc(j.id)}">${mnyFmt(mnyJobCh(j))}</td>
    <td><input type="checkbox" class="mny-ck" data-mf="job|${esc(j.id)}|gave" ${j.gave?"checked":""} aria-label="اتصدقت؟ ${esc(j.name||"")}"></td><td>${mnyIn("job",j.id,"note",j.note,"text","ملاحظات","maxlength=120")}</td>
    <td><button type="button" class="mini" data-mnydel="job|${esc(j.id)}" aria-label="شيل سطر ${esc(j.name||"")}">×</button></td></tr>`).join("");
  return `<div class="hb-wrap" role="region" aria-label="جدول الدخل" tabindex="0"><table class="hb-t mny-t mny-in"><caption class="sr-only">الدخل: كل صف شغلانة</caption><thead><tr><th scope="col" class="hb-n">الشغلانة</th><th scope="col">العميل</th><th scope="col">السعر</th><th scope="col">المدفوع</th><th scope="col">الباقي</th><th scope="col">الصدقة</th><th scope="col">اتصدقت؟</th><th scope="col">ملاحظات</th><th scope="col"><span class="sr-only">شيل</span></th></tr></thead><tbody>${rows||`<tr><td colspan="9" class="hb-s">مفيش شغل متسجل الشهر ده</td></tr>`}</tbody></table></div>`}
function mnyExpTable(d){
  const rows=d.exp.map(e=>`<tr data-row="${esc(e.id)}"><td class="hb-n">${mnyIn("exp",e.id,"name",e.name,"text","المصروف","maxlength=60")}</td><td>${mnyIn("exp",e.id,"amount",e.amount?mnyN(e.amount):"","number","القيمة")}</td>
    <td>${mnyIn("exp",e.id,"day",e.day||"","number","يوم الاستحقاق",'min=1 max=31 step=1')}</td><td><input type="checkbox" class="mny-ck" data-mf="exp|${esc(e.id)}|done" ${e.done?"checked":""} aria-label="اتدفع؟ ${esc(e.name||"")}"></td>
    <td>${mnyIn("exp",e.id,"note",e.note,"text","ملاحظات","maxlength=120")}</td><td><button type="button" class="mini" data-mnydel="exp|${esc(e.id)}" aria-label="شيل ${esc(e.name||"")}">×</button></td></tr>`).join("");
  return `<div class="hb-wrap" role="region" aria-label="جدول المصاريف" tabindex="0"><table class="hb-t mny-t mny-in"><caption class="sr-only">المصاريف: كل صف مصروف</caption><thead><tr><th scope="col" class="hb-n">المصروف</th><th scope="col">القيمة</th><th scope="col">يوم الاستحقاق</th><th scope="col">اتدفع؟</th><th scope="col">ملاحظات</th><th scope="col"><span class="sr-only">شيل</span></th></tr></thead><tbody>${rows||`<tr><td colspan="6" class="hb-s">مفيش مصاريف متسجلة الشهر ده</td></tr>`}</tbody></table></div>`}
function moneyView(){
  const T=today(),y0=(mnyMonth||T.slice(0,7)).slice(0,4),m=mnyMonth||T.slice(0,7),d=mnyDoc(m),prev=mnyDoc(mnyShift(m,-1));
  const tabs=`<div class="ds-chips mny-tabs" role="group" aria-label="الشهر">${mnyMonths(y0).map(mm=>`<button type="button" class="ds-c" data-mnym="${mm}" aria-pressed="${mm===m}">${esc(mnyMName(mm))}</button>`).join("")}</div>`;
  const yr=`<div class="hb-nav"><button type="button" class="btn" data-mnyy="-1" aria-label="السنة اللي قبلها">‹</button><b aria-live="polite">${esc(y0)}</b><button type="button" class="btn" data-mnyy="1" aria-label="السنة اللي بعدها" ${+y0>=+T.slice(0,4)?"disabled":""}>›</button></div>`;
  const doneTasks=tasks.filter(t=>t.status==="done"&&t.area==="work"&&t.client&&!parentOf(t)&&(t.doneDate||"").slice(0,7)===m&&!d.jobs.some(j=>j.taskId===t.id));
  const pick=doneTasks.length?`<details class="mny-pick"><summary>+ من تاسك عميل خلص الشهر ده (${doneTasks.length})</summary><div class="ds-chips">${doneTasks.slice(0,20).map(t=>`<button type="button" class="ds-c" data-mnytask="${esc(t.id)}">${esc(clip(t.title,40))} · ${esc(t.client)}</button>`).join("")}</div></details>`:"";
  return `<div id="mny"><div class="mny-top">${yr}${tabs}</div>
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
let mnyQ=Promise.resolve();
/* only what was changed is written (rows by id, see docMerge), so what another device added to the month stays */
const MNY_HOW={jobs:"rows",exp:"rows"};
function mnySave(m,change){
  const patch=JSON.parse(JSON.stringify({m,upd:Math.max(Date.now(),mnyDoc(m).upd+1),...change}));mnyM[m]=docMerge(mnyDoc(m),patch,MNY_HOW);
  mnyQ=mnyQ.then(()=>{const r=db.collection("moneymonths").doc(m);return Promise.all([r.create({m,upd:0,avail:0,exp:[],jobs:[]}),r.update(patch,undefined,MNY_HOW)])}).catch(()=>toast("ماتحفظش، جرّب تاني"));return mnyQ}
const MNY_LIST={job:"jobs",exp:"exp"};
function mnyRefresh(){
  const m=mnyMonth||today().slice(0,7),d=mnyDoc(m);
  const a=document.getElementById("mny-sum-job"),b=document.getElementById("mny-sum-exp");if(a)a.innerHTML=mnyIncomeSum(m);if(b)b.innerHTML=mnyExpSum(m);
  d.jobs.forEach(j=>{const r=document.querySelector('[data-calc="rem|'+CSS.escape(j.id)+'"]'),c=document.querySelector('[data-calc="ch|'+CSS.escape(j.id)+'"]');if(r)r.textContent=mnyFmt((+j.price||0)-(+j.paid||0));if(c)c.textContent=mnyFmt(mnyJobCh(j))});
  const yt=document.querySelector('[aria-label="ملخص السنة"]');if(yt)yt.outerHTML=mnyYearTable(m.slice(0,4))}
document.addEventListener("change",async e=>{
  const t=e.target;if(!t)return;
  if(t.id==="mny-on"){mnyOn=t.checked;try{await db.collection("config").doc("money").set({on:mnyOn,charity:mnyCfg.charity})}catch(_){toast("ماتحفظش، جرّب تاني")}if(!mnyOn&&view==="money")goView("today");else render();return}
  if(t.id==="mny-ch"){const v=Math.max(0,Math.min(100,+t.value||0));mnyCfg={charity:v};try{await db.collection("config").doc("money").set({on:mnyOn,charity:v})}catch(_){toast("ماتحفظش، جرّب تاني")}mnyRefresh();return}
  const f=t.dataset&&t.dataset.mf;if(!f||view!=="money")return;const [kind,id,field]=f.split("|"),m=mnyMonth||today().slice(0,7),d=mnyDoc(m);
  const num=["price","paid","amount","avail","day"].includes(field),val=t.type==="checkbox"?t.checked:num?Math.max(0,+t.value||0):t.value.slice(0,120);
  if(kind!=="doc"&&!d[MNY_LIST[kind]].some(r=>r.id===id))return;
  await mnySave(m,kind==="doc"?{[field]:val}:{[MNY_LIST[kind]]:[{id,[field]:val}]});mnyRefresh()});
document.addEventListener("click",async e=>{
  if(view!=="money")return;let b;const m=mnyMonth||today().slice(0,7);
  if((b=e.target.closest("[data-mnym]"))){mnyMonth=b.dataset.mnym;render();return}
  if((b=e.target.closest("[data-mnyy]"))){const y=+m.slice(0,4)+ +b.dataset.mnyy;mnyMonth=y+"-"+m.slice(5);render();return}
  const d=mnyDoc(m);
  if((b=e.target.closest("[data-mnyadd]"))){const k=b.dataset.mnyadd,id="r"+sid();
    const row=k==="job"?{id,name:"",client:"",price:0,paid:0,gave:false,note:""}:{id,name:"",amount:0,day:"",done:false,note:""};
    await mnySave(m,{[MNY_LIST[k]]:[{...row,_add:d[MNY_LIST[k]].length}]});render();const el=document.querySelector('[data-mf="'+CSS.escape(k+"|"+id+"|name")+'"]');if(el)el.focus();return}
  if((b=e.target.closest("[data-mnytask]"))){const t=tasks.find(x=>x.id===b.dataset.mnytask);if(!t)return;
    await mnySave(m,{jobs:[{id:"r"+sid(),name:t.title.slice(0,80),client:t.client||"",price:0,paid:0,gave:false,note:"",taskId:t.id,_add:d.jobs.length}]});render();return}
  if((b=e.target.closest("[data-mnycopy]"))){const p=mnyDoc(mnyShift(m,-1));
    const exp=p.exp.map((x,i)=>({id:"r"+sid(),name:x.name,amount:x.amount,day:x.day,done:false,note:"",_add:d.exp.length+i}));
    await mnySave(m,{exp,...(d.avail?{}:{avail:p.avail})});render();toast("اتنسخت، علّم اللي اتدفع");return}
  if((b=e.target.closest("[data-mnydel]"))){const [k,id]=b.dataset.mnydel.split("|"),key=MNY_LIST[k],i=d[key].findIndex(r=>r.id===id);if(i<0)return;
    const gone=d[key][i];await mnySave(m,{[key]:[{id,_del:true}]});render();toast("اتشال",async()=>{await mnySave(m,{[key]:[{...gone,_add:i}]});render()})}});
