# 9 Dec 2026: «الفلوس», built like the owner's two Google Sheets: a page per month with INCOME (like «Malek Work»: job, client, price, paid, remaining, charity = paid × rate, «اتصدقت؟», notes;
# summary: total work, paid, remaining, charity, after charity) and EXPENSES (like «مصاريف 2026»: item, amount, due day, «اتدفع؟», notes; summary: available to spend (typed), paid, remaining),
# plus a year summary (like the Dashboard tab). Optional add-on, OFF by default (Settings switch). Data: config/money {on,charity%} + collection moneymonths (one doc per month {m,avail,exp[],jobs[]}).
# Money numbers stay in the user's own data only (never sent anywhere else). Not in this slice: price/paid on the task itself, goals, gold/cash.
rep('''const mnHidden=k=>k==="habits"?!hbOn:menuHide.has(k);''','''const mnHidden=k=>k==="habits"?!hbOn:k==="money"?!mnyOn:menuHide.has(k);''')
rep('''it("habits","habits","العادات",0),MORE.includes(cur))''','''it("habits","habits","العادات",0)+it("money","money","الفلوس",0),MORE.includes(cur))''')
rep('''const MORE=["week","journal","files","habits"];''','''const MORE=["week","journal","files","habits","money"];''')
rep('''${it("habits",NI.habits,"العادات",0)}</div>`}`}''','''${it("habits",NI.habits,"العادات",0)}${it("money",NI.money,"الفلوس",0)}</div>`}`}''')
rep('''habits:"العادات",settings:"الإعدادات"};''','''habits:"العادات",money:"الفلوس",settings:"الإعدادات"};''')
rep('''habits:"habits",settings:"settings"};''','''habits:"habits",money:"money",settings:"settings"};''')
rep('''  }else if(view==="habits"){
    v.innerHTML=habitsView();''','''  }else if(view==="money"){
    v.innerHTML=moneyView();
  }else if(view==="habits"){
    v.innerHTML=habitsView();''')
rep('''  week:'<svg viewBox="0 0 24 24"><path d="M4 20V10M10 20V4M16 20v-7M21 20H3"/></svg>',''','''  week:'<svg viewBox="0 0 24 24"><path d="M4 20V10M10 20V4M16 20v-7M21 20H3"/></svg>',
  money:'<svg viewBox="0 0 24 24"><rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.6"/><path d="M6 9.5v.01M18 14.5v.01"/></svg>',''')
rep('''  db.doc("config/habits").onSnapshot(''','''  db.doc("config/money").onSnapshot(d=>{const x=d.exists?d.data():{};const on=!!x.on;const chv=x.charity==null?15:Math.max(0,Math.min(100,+x.charity||0)),chg=on!==mnyOn||chv!==mnyCfg.charity;mnyCfg={charity:chv};if(on!==mnyOn){mnyOn=on;if(!on&&view==="money")view="today"}if(chg&&!mnyBusy())render()},()=>{});
  db.collection("moneymonths").onSnapshot(s=>{let ch=false;s.docs.forEach(x=>{const dd=x.data(),c=mnyM[x.id];if(!c||(+dd.upd||0)>(+c.upd||0)){mnyM[x.id]=dd;ch=true}});if(ch&&view==="money"&&!mnyBusy())render()},()=>{});
  db.doc("config/habits").onSnapshot(''')
rep('''  <div class="srow" role="group" aria-label="العادات">''','''  <div class="srow" role="group" aria-label="الفلوس"><label class="sw"><input type="checkbox" id="mny-on" ${mnyOn?"checked":""}> الفلوس: الدخل والمصاريف لكل شهر وملخص السنة (قسم إضافي في «المزيد»)</label></div>
  <div class="srow" role="group" aria-label="العادات">''')
before_section(r'''/* ===== money: a page per month, like the owner's two sheets ===== */
let mnyOn=false,mnyCfg={charity:15},mnyM={},mnyMonth="";
const mnyBusy=()=>{const a=document.activeElement;return !!(a&&a.closest&&a.closest("#mny"))};
const mnyDoc=m=>{const x=mnyM[m]||{};return {m,upd:+x.upd||0,avail:+x.avail||0,exp:Array.isArray(x.exp)?x.exp:[],jobs:Array.isArray(x.jobs)?x.jobs:[]}};
const mnyN=n=>String(Math.round((+n||0)*100)/100);
const mnyFmt=n=>(Math.round((+n||0)*100)/100).toLocaleString("ar-EG");
const mnyMName=(m,w)=>{const [y,mo]=m.split("-").map(Number);return new Date(y,mo-1,1).toLocaleDateString("ar-EG",{month:w||"short"})};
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
const mnyIn=(kind,id,f,v,t,lab,extra)=>`<input class="mny-i" type="${t||"text"}" ${t==="number"?'step="0.01" min="0" inputmode="decimal"':""} data-mf="${kind}|${id}|${f}" value="${esc(v==null?"":v)}" aria-label="${esc(lab)}" ${extra||""}>`;
function mnyJobsTable(d){
  const rows=d.jobs.map(j=>`<tr data-row="${j.id}"><td class="hb-n">${mnyIn("job",j.id,"name",j.name,"text","اسم الشغلانة","maxlength=80")}</td><td>${mnyIn("job",j.id,"client",j.client,"text","العميل","maxlength=60")}</td>
    <td>${mnyIn("job",j.id,"price",j.price?mnyN(j.price):"","number","السعر")}</td><td>${mnyIn("job",j.id,"paid",j.paid?mnyN(j.paid):"","number","المدفوع")}</td>
    <td class="hb-s" data-calc="rem|${j.id}">${mnyFmt((+j.price||0)-(+j.paid||0))}</td><td class="hb-s" data-calc="ch|${j.id}">${mnyFmt(mnyJobCh(j))}</td>
    <td><input type="checkbox" class="mny-ck" data-mf="job|${j.id}|gave" ${j.gave?"checked":""} aria-label="اتصدقت؟ ${esc(j.name||"")}"></td><td>${mnyIn("job",j.id,"note",j.note,"text","ملاحظات","maxlength=120")}</td>
    <td><button type="button" class="mini" data-mnydel="job|${j.id}" aria-label="شيل سطر ${esc(j.name||"")}">×</button></td></tr>`).join("");
  return `<div class="hb-wrap" role="region" aria-label="جدول الدخل" tabindex="0"><table class="hb-t mny-t mny-in"><caption class="sr-only">الدخل: كل صف شغلانة</caption><thead><tr><th scope="col" class="hb-n">الشغلانة</th><th scope="col">العميل</th><th scope="col">السعر</th><th scope="col">المدفوع</th><th scope="col">الباقي</th><th scope="col">الصدقة</th><th scope="col">اتصدقت؟</th><th scope="col">ملاحظات</th><th scope="col"><span class="sr-only">شيل</span></th></tr></thead><tbody>${rows||`<tr><td colspan="9" class="hb-s">مفيش شغل متسجل الشهر ده</td></tr>`}</tbody></table></div>`}
function mnyExpTable(d){
  const rows=d.exp.map(e=>`<tr data-row="${e.id}"><td class="hb-n">${mnyIn("exp",e.id,"name",e.name,"text","المصروف","maxlength=60")}</td><td>${mnyIn("exp",e.id,"amount",e.amount?mnyN(e.amount):"","number","القيمة")}</td>
    <td>${mnyIn("exp",e.id,"day",e.day||"","number","يوم الاستحقاق",'min=1 max=31 step=1')}</td><td><input type="checkbox" class="mny-ck" data-mf="exp|${e.id}|done" ${e.done?"checked":""} aria-label="اتدفع؟ ${esc(e.name||"")}"></td>
    <td>${mnyIn("exp",e.id,"note",e.note,"text","ملاحظات","maxlength=120")}</td><td><button type="button" class="mini" data-mnydel="exp|${e.id}" aria-label="شيل ${esc(e.name||"")}">×</button></td></tr>`).join("");
  return `<div class="hb-wrap" role="region" aria-label="جدول المصاريف" tabindex="0"><table class="hb-t mny-t mny-in"><caption class="sr-only">المصاريف: كل صف مصروف</caption><thead><tr><th scope="col" class="hb-n">المصروف</th><th scope="col">القيمة</th><th scope="col">يوم الاستحقاق</th><th scope="col">اتدفع؟</th><th scope="col">ملاحظات</th><th scope="col"><span class="sr-only">شيل</span></th></tr></thead><tbody>${rows||`<tr><td colspan="6" class="hb-s">مفيش مصاريف متسجلة الشهر ده</td></tr>`}</tbody></table></div>`}
function moneyView(){
  const T=today(),y0=(mnyMonth||T.slice(0,7)).slice(0,4),m=mnyMonth||T.slice(0,7),d=mnyDoc(m),prev=mnyDoc(mnyShift(m,-1));
  const tabs=`<div class="ds-chips mny-tabs" role="group" aria-label="الشهر">${mnyMonths(y0).map(mm=>`<button type="button" class="ds-c" data-mnym="${mm}" aria-pressed="${mm===m}">${esc(mnyMName(mm))}</button>`).join("")}</div>`;
  const yr=`<div class="hb-nav"><button type="button" class="btn" data-mnyy="-1" aria-label="السنة اللي قبلها">‹</button><b aria-live="polite">${esc(y0)}</b><button type="button" class="btn" data-mnyy="1" aria-label="السنة اللي بعدها" ${+y0>=+T.slice(0,4)?"disabled":""}>›</button></div>`;
  const doneTasks=tasks.filter(t=>t.status==="done"&&t.area==="work"&&t.client&&!parentOf(t)&&(t.doneDate||"").slice(0,7)===m&&!d.jobs.some(j=>j.taskId===t.id));
  const pick=doneTasks.length?`<details class="mny-pick"><summary>+ من تاسك عميل خلص الشهر ده (${doneTasks.length})</summary><div class="ds-chips">${doneTasks.slice(0,20).map(t=>`<button type="button" class="ds-c" data-mnytask="${t.id}">${esc(clip(t.title,40))} · ${esc(t.client)}</button>`).join("")}</div></details>`:"";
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
function mnySave(d){d.upd=Math.max(Date.now(),((mnyM[d.m]||{}).upd||0)+1);mnyM[d.m]=d;const data=JSON.parse(JSON.stringify(d));mnyQ=mnyQ.then(()=>db.collection("moneymonths").doc(d.m).set(data)).catch(()=>toast("ماتحفظش، جرّب تاني"));return mnyQ}
function mnyRefresh(){
  const m=mnyMonth||today().slice(0,7),d=mnyDoc(m);
  const a=document.getElementById("mny-sum-job"),b=document.getElementById("mny-sum-exp");if(a)a.innerHTML=mnyIncomeSum(m);if(b)b.innerHTML=mnyExpSum(m);
  d.jobs.forEach(j=>{const r=document.querySelector('[data-calc="rem|'+j.id+'"]'),c=document.querySelector('[data-calc="ch|'+j.id+'"]');if(r)r.textContent=mnyFmt((+j.price||0)-(+j.paid||0));if(c)c.textContent=mnyFmt(mnyJobCh(j))});
  const yt=document.querySelector('[aria-label="ملخص السنة"]');if(yt)yt.outerHTML=mnyYearTable(m.slice(0,4))}
document.addEventListener("change",async e=>{
  const t=e.target;if(!t)return;
  if(t.id==="mny-on"){mnyOn=t.checked;try{await db.collection("config").doc("money").set({on:mnyOn,charity:mnyCfg.charity})}catch(_){toast("ماتحفظش، جرّب تاني")}if(!mnyOn&&view==="money")goView("today");else render();return}
  if(t.id==="mny-ch"){const v=Math.max(0,Math.min(100,+t.value||0));mnyCfg={charity:v};try{await db.collection("config").doc("money").set({on:mnyOn,charity:v})}catch(_){toast("ماتحفظش، جرّب تاني")}mnyRefresh();return}
  const f=t.dataset&&t.dataset.mf;if(!f||view!=="money")return;const [kind,id,field]=f.split("|"),m=mnyMonth||today().slice(0,7),d=mnyDoc(m);
  const num=["price","paid","amount","avail","day"].includes(field),val=t.type==="checkbox"?t.checked:num?Math.max(0,+t.value||0):t.value.slice(0,120);
  if(kind==="doc")d[field]=val;
  else{const row=(kind==="job"?d.jobs:d.exp).find(r=>r.id===id);if(!row)return;row[field]=val}
  await mnySave(d);mnyRefresh()});
document.addEventListener("click",async e=>{
  if(view!=="money")return;let b;const m=mnyMonth||today().slice(0,7);
  if((b=e.target.closest("[data-mnym]"))){mnyMonth=b.dataset.mnym;render();return}
  if((b=e.target.closest("[data-mnyy]"))){const y=+m.slice(0,4)+ +b.dataset.mnyy;mnyMonth=y+"-"+m.slice(5);render();return}
  const d=mnyDoc(m);
  if((b=e.target.closest("[data-mnyadd]"))){const k=b.dataset.mnyadd,id="r"+sid();
    if(k==="job")d.jobs.push({id,name:"",client:"",price:0,paid:0,gave:false,note:""});else d.exp.push({id,name:"",amount:0,day:"",done:false,note:""});
    await mnySave(d);render();const el=document.querySelector('[data-mf="'+k+'|'+id+'|name"]');if(el)el.focus();return}
  if((b=e.target.closest("[data-mnytask]"))){const t=tasks.find(x=>x.id===b.dataset.mnytask);if(!t)return;
    d.jobs.push({id:"r"+sid(),name:t.title.slice(0,80),client:t.client||"",price:0,paid:0,gave:false,note:"",taskId:t.id});await mnySave(d);render();return}
  if((b=e.target.closest("[data-mnycopy]"))){const p=mnyDoc(mnyShift(m,-1));
    p.exp.forEach(x=>d.exp.push({id:"r"+sid(),name:x.name,amount:x.amount,day:x.day,done:false,note:""}));if(!d.avail)d.avail=p.avail;await mnySave(d);render();toast("اتنسخت، علّم اللي اتدفع");return}
  if((b=e.target.closest("[data-mnydel]"))){const [k,id]=b.dataset.mnydel.split("|"),list=k==="job"?d.jobs:d.exp,i=list.findIndex(r=>r.id===id);if(i<0)return;
    const gone=list.splice(i,1)[0];await mnySave(d);render();toast("اتشال",async()=>{const d2=mnyDoc(m);(k==="job"?d2.jobs:d2.exp).splice(i,0,gone);await mnySave(d2);render()})}});''')
css(r'''html body .mny-top{display:flex;flex-direction:column;gap:8px;margin-bottom:12px}.mny-tabs .ds-c{min-width:56px}
.mny-sec{margin:0 0 22px}.mny-sec h2{font-size:17px;margin:0 0 8px}.mny-rate{display:inline-flex;align-items:center;gap:8px;font-size:13px;margin-bottom:8px}
.mny-rate input{font:inherit;width:120px;min-height:44px;padding:4px 10px;border:1px solid var(--line);border-radius:10px;background:var(--paper);color:var(--ink)}
html body .mny-sum5{grid-template-columns:repeat(auto-fit,minmax(110px,1fr))}
.mny-in .mny-i{font:inherit;font-size:13px;min-height:36px;width:100%;min-width:70px;padding:2px 8px;border:1px solid transparent;border-radius:8px;background:transparent;color:var(--ink)}
.mny-in .mny-i:hover{border-color:var(--line)}.mny-in .mny-i:focus-visible{border-color:var(--ink);background:var(--paper);outline:2px solid var(--accent)}
.mny-in td{vertical-align:middle}.mny-in .hb-n .mny-i{min-width:130px;font-weight:600}.mny-ck{width:22px;height:22px}
.mny-in th{font-size:12px;font-weight:600;color:var(--muted);white-space:nowrap;padding:6px 8px}.mny-in .hb-s{padding:2px 10px!important;color:var(--ink)}.mny-t td{padding:2px 4px}
.mny-row{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.mny-row .btn{min-height:44px}.mny-pick{margin:6px 0}.mny-pick summary{min-height:44px;display:flex;align-items:center;cursor:pointer}
.mny-t .mini{min-height:36px;min-width:36px}''')
