/* ===== money ledger: what was spent and earned, day by day, in wallets =====
   One document per month (ledger/YYYY-MM: {m, tx:[rows]}) changed row by row (docPatch), and the wallets in config/wallets.
   A row: {id, d, k: exp|inc|move|lend|borrow, a, w, to, a2, fee, cat, note, who, at}. «a» is always positive, the kind says the
   direction; a2 is what arrived when a transfer changes currency; the fee leaves «w» on top of «a». Imported rows have no «at».
   The first draw, and data already on the device, can come before this file has run: so what they read is a var that keeps what
   is there, and what they call is a function. */
var ldM=ldM||{},ldW=ldW||[],ldTab="tx",ldEdit=null;
function ldCame(s){ldM=ldM||{};weekCame("ledger");let ch=false;s.docs.forEach(x=>{const d=x.data(),sig=y=>y&&JSON.stringify(y.tx);if(sig(d)!==sig(ldM[x.id]))ch=true;ldM[x.id]=d});
  if(ldTab&&view==="money"&&(!ldCame.seen||(ch&&ldTab!=="sheets"))||view==="analytics"&&(!ldCame.seen||ch))render();if(ch||!ldCame.seen)dsMoneyCame();ldCame.seen=true}
function ldWalletsCame(d){const first=arrived.config!==true;weekCame("config");const l=d.exists&&d.data().list;const next=Array.isArray(l)?l.filter(w=>w&&w.id):[];
  const same=JSON.stringify(next)===JSON.stringify(ldW);ldW=next;if((first||!same)&&(ldTab&&ldTab!=="sheets"&&view==="money"||view==="analytics"))render();if(first||!same)dsMoneyCame()}
const LD_CUR={EGP:"ج.م",SAR:"ر.س",USD:"$",AED:"د.إ",KWD:"د.ك",QAR:"ر.ق"};
const LD_KIND={exp:"مصروف",inc:"دخل",move:"تحويل",lend:"سلفة",borrow:"سلفة"};
const LD_CATS={exp:["طعام","مواصلات","فواتير","اشتراكات","صدقة","صحة","تسوق"],inc:["دخل من العمل","هدية"]};
// before the first wallet there is one to write in; it is stored with the first thing that uses it
const LD_FIRST={id:"cash",name:"المحفظة",cur:"EGP",open:0};
function ldWallets(){return ldW.length?ldW:[LD_FIRST]}
const ldWallet=id=>ldWallets().find(w=>w.id===id);
// a wallet that is gone (deleted on another device) has no known currency: its rows are never counted as pounds
const ldGone=id=>!!id&&!ldWallet(id);
const ldCur=id=>ldGone(id)?"":(ldWallet(id)||{}).cur||"EGP";
const ldRound=n=>Math.round(n*1000)/1000;
const ldNum=(n,cur)=>(+n||0).toLocaleString("ar-EG-u-nu-latn",{maximumFractionDigits:cur==="KWD"?3:2});
const ldAll=()=>Object.keys(ldM).sort().flatMap(m=>((ldM[m]||{}).tx||[]).map(r=>({m,r})));
function ldBalance(id){let s=+(ldWallet(id)||{}).open||0;
  ldAll().forEach(({r})=>{if(r.w===id)s+=(r.k==="inc"||r.k==="borrow"?r.a:-r.a)-(+r.fee||0);if(r.k==="move"&&r.to===id)s+=+r.a2||r.a});
  return ldRound(s)}
// the month in pounds: transfers and loans are neither income nor spending, a fee is spending
function ldSum(m){let inc=0,out=0;((ldM[m]||{}).tx||[]).forEach(r=>{if(ldCur(r.w)!=="EGP")return;
  if(r.k==="inc")inc+=r.a;if(r.k==="exp")out+=r.a;out+=+r.fee||0});return {inc:ldRound(inc),out:ldRound(out)}}
// «not loaded» is not «no wallets» or «no rows» (code rules 2)
const ldWait=()=>weekWait("ledger")||weekWait("config");
// the sheets share the chosen month and go into the future; the ledger stops at today, or at its own last row
const ldLast=()=>{const now=today().slice(0,7),has=Object.keys(ldM).filter(m=>((ldM[m]||{}).tx||[]).length).sort().pop();return has>now?has:now};
const ldMonth=()=>{const m=mnyMonth||today().slice(0,7),last=ldLast();return m>last?last:m};

/* ---- saving ---- */
async function ldPatch(m,changes){
  const was=ldM[m],d={m,tx:changes},how={tx:"rows"};ldM[m]=docMerge(was||{m,tx:[]},d,how);
  try{await db.collection("ledger").doc(m).patch(d,how,{m,tx:[]});return true}
  catch(_){if(was)ldM[m]=was;else delete ldM[m];render();toast("تعذّر الحفظ، أعد المحاولة");return false}}
async function ldPatchWallets(changes){
  const was=ldW,d={list:changes},how={list:"rows"};ldW=docMerge({list:was},d,how).list;
  try{await db.collection("config").doc("wallets").patch(d,how,{list:[]});return true}
  catch(_){ldW=was;render();toast("تعذّر الحفظ، أعد المحاولة");return false}}
const ldKeepFirst=()=>ldW.length?Promise.resolve(true):ldPatchWallets([{...LD_FIRST,_add:0}]);

/* ---- the page ---- */
function mnyPage(){
  if(!ldTab)return `<div id="mny"><p class="note">جارٍ التحميل…</p></div>`;
  const tab=(k,l)=>`<button type="button" class="ds-c" data-ldtab="${esc(k)}" aria-pressed="${ldTab===k}">${l}</button>`;
  const tabs=`<div class="ds-chips ld-tabs" role="group" aria-label="أقسام المالية">${tab("tx","المعاملات")}${tab("wal","المحافظ")}${tab("sheets","الشغل والمصاريف")}</div>`;
  if(ldTab==="sheets")return tabs+moneyView();
  const wait=ldWait();
  return `<div id="mny">${tabs}${wait||(ldTab==="wal"?ldWalletsView():ldTxView())}</div>`}
const ldImportBtn=`<button type="button" class="btn" data-ldimport="1">استيراد ملف</button>`;
function ldRowHtml(m,r){
  const out=r.k==="exp"||r.k==="lend",move=r.k==="move",w=ldWallet(r.w),to=ldWallet(r.to),cur=ldCur(r.w||r.to);
  const title=r.note||r.cat||LD_KIND[r.k]||"";
  const sub=[r.note?r.cat:"",(r.k==="lend"||r.k==="borrow"||move)&&LD_KIND[r.k]!==title?LD_KIND[r.k]:"",r.who,move?[w&&w.name,to&&to.name].filter(Boolean).join(" ← "):w&&w.name,ldGone(r.w)||ldGone(r.to)?"محفظة محذوفة":"",+r.fee?"رسوم "+ldNum(r.fee,cur):""].filter(Boolean).join(" · ");
  return `<li><button type="button" class="ld-row" id="${esc("ldr-"+r.id)}" data-ldrow="${esc(m+"|"+r.id)}"><span class="mny-who"><span dir="auto">${esc(title)}</span><small dir="auto">${esc(sub)}</small></span>
    <b class="${move||r.k==="lend"||r.k==="borrow"?"ld-mute":out?"":"ld-in"}" dir="ltr">${move?"":out?"−":"+"}${ldNum(r.a,cur)}${!cur||cur==="EGP"?"":" "+esc(LD_CUR[cur]||cur)}</b></button></li>`}
function ldTxView(){
  const m=ldMonth(),s=ldSum(m),rows=((ldM[m]||{}).tx||[]).slice().sort((a,b)=>b.d.localeCompare(a.d)||(b.at||0)-(a.at||0));
  const days=[...new Set(rows.map(r=>r.d))].map(d=>{const list=rows.filter(r=>r.d===d),spent=list.reduce((t,r)=>t+(ldCur(r.w)==="EGP"?(r.k==="exp"?r.a:0)+(+r.fee||0):0),0);
    return `<section class="ld-day"><h3><span>${esc(fmtDay(d))}</span>${spent?`<b dir="ltr">−${ldNum(spent)}</b>`:""}</h3><ul>${list.map(r=>ldRowHtml(m,r)).join("")}</ul></section>`}).join("");
  const nav=`<div class="ld-mn"><button type="button" class="btn" data-ldmv="-1" aria-label="الشهر السابق">${pkArr(-1)}</button><b aria-live="polite">${esc(mnyMName(m,"long")+" "+m.slice(0,4))}</b><button type="button" class="btn" data-ldmv="1" aria-label="الشهر التالي" ${m>=ldLast()?"disabled":""}>${pkArr(1)}</button></div>`;
  return `${nav}<div class="hb-sum">${mnyCard(ldNum(s.inc),"الداخل")}${mnyCard(ldNum(s.out),"الخارج")}${mnyCard(ldNum(s.inc-s.out),"الفرق")}</div>
    ${days||`<p class="note ld-none">${ldAll().length?"لا توجد معاملات في هذا الشهر.":"أضف أول معاملة بالزر «+ معاملة»، أو استورد ملفًا من تطبيق آخر."}</p>`}
    ${rows.some(r=>ldGone(r.w))?`<p class="note">معاملات المحافظ المحذوفة لا تدخل في المجاميع. افتح المعاملة واختر محفظتها.</p>`:""}
    ${ldWallets().some(w=>w.cur!=="EGP")?`<p class="note">المجاميع بالجنيه فقط.</p>`:""}
    <div class="ld-foot">${ldImportBtn}</div><button type="button" class="btn primary ld-fab" id="ld-add">+ معاملة</button>`}
function ldWalletsView(){
  const cards=ldWallets().map(w=>`<button type="button" class="ld-wal" id="${esc("ldw-"+w.id)}" data-ldwal="${esc(w.id)}"><span dir="auto">${esc(w.name)}</span><b><bdi dir="ltr">${ldNum(ldBalance(w.id),w.cur)}</bdi> ${esc(LD_CUR[w.cur]||w.cur)}</b></button>`).join("");
  return `<div class="ld-wals">${cards}</div><div class="ld-foot"><button type="button" class="btn primary" id="ld-wadd">+ محفظة</button>${ldImportBtn}</div>`}

/* ---- the form, for a row or a wallet ---- */
function ldShut(){const el=$("#ldov");if(el.hidden)return;el.hidden=true;document.body.classList.remove("cap-on");
  const o=ldEdit&&ldEdit.opener;ldEdit=null;const back=o&&(document.contains(o)?o:o.id&&document.getElementById(o.id));if(back)back.focus()}
function ldShow(html,edit){const el=$("#ldov");ldEdit={...edit,opener:document.activeElement};
  el.innerHTML=`<form class="cap ld-form" id="ld-form" novalidate><div class="cap-head"><b id="ld-title">${esc(edit.title)}</b><button type="button" class="cap-x" data-ldshut="1" aria-label="إغلاق">×</button></div>${html}<p class="cap-err" id="ld-err" role="alert" hidden></p></form>`;
  el.hidden=false;document.body.classList.add("cap-on");ldFit()}
function ldFit(){["#ldov","#ldimp"].forEach(s=>{const el=$(s),v=window.visualViewport;if(el&&!el.hidden&&v){el.style.top=v.offsetTop+"px";el.style.height=v.height+"px"}})}
if(window.visualViewport){visualViewport.addEventListener("resize",ldFit);visualViewport.addEventListener("scroll",ldFit)}
// a row may have one side only, or a wallet that is gone: it keeps what it has, never the first of the list
const ldOpts=(sel,keep)=>(keep&&!ldWallet(sel)?`<option value="${esc(sel||"")}" selected>غير محددة</option>`:"")+ldWallets().map(w=>`<option value="${esc(w.id)}"${w.id===sel?" selected":""}>${esc(w.name)}${w.cur==="EGP"?"":" ("+esc(LD_CUR[w.cur]||w.cur)+")"}</option>`).join("");
function ldLastWallet(){let best=null;ldAll().forEach(({r})=>{if(r.at&&ldWallet(r.w)&&(!best||r.at>best.at))best=r});return best?best.w:ldWallets()[0].id}
// the categories most used come first
function ldCats(kind){const n={};ldAll().forEach(({r})=>{if(r.k===kind&&r.cat)n[r.cat]=(n[r.cat]||0)+1});
  return [...new Set([...Object.keys(n).sort((a,b)=>n[b]-n[a]),...(LD_CATS[kind]||[])])].slice(0,14)}
function ldOpenRow(m,id){
  const r=id?((ldM[m]||{}).tx||[]).find(x=>x.id===id):null;if(id&&!r)return;
  const t=today(),w=r?r.w||"":ldLastWallet();
  const kind=r?(r.k==="borrow"?"lend":r.k):"exp";
  const kinds=["exp","inc","move","lend"].map(k=>`<button type="button" data-ldk="${esc(k)}" aria-pressed="${k===kind}">${LD_KIND[k]}</button>`).join("");
  ldShow(`<div class="cap-kinds" role="group" aria-label="نوع المعاملة">${kinds}</div>
    <input id="ld-amt" class="ld-amt" type="text" inputmode="decimal" autocomplete="off" aria-label="المبلغ" placeholder="0" value="${r?esc(r.a):""}">
    <label data-for="lend">الاتجاه <select id="ld-dir"><option value="lend">أعطيت</option><option value="borrow"${r&&r.k==="borrow"?" selected":""}>استلمت</option></select></label>
    <label data-for="lend">الشخص <input id="ld-who" type="text" dir="auto" maxlength="60" value="${esc(r&&r.who||"")}"></label>
    <div class="ld-cats" data-for="exp inc" role="group" aria-label="التصنيف"></div>
    <label><span id="ld-wl">المحفظة</span> <select id="ld-w">${ldOpts(w,!!r)}</select></label>
    <label data-for="move">إلى <select id="ld-to">${ldOpts(r&&r.to,r&&r.k==="move")}</select></label>
    <label data-for="move" id="ld-a2l">المبلغ المستلم <input id="ld-a2" type="text" inputmode="decimal" value="${r&&r.a2?esc(r.a2):""}"></label>
    <label data-for="move">رسوم التحويل <input id="ld-fee" type="text" inputmode="decimal" value="${r&&r.fee?esc(r.fee):""}"></label>
    <label>التاريخ <input id="ld-d" type="date" value="${esc(r?r.d:ldMonth()===t.slice(0,7)?t:ldMonth()+"-01")}"></label>
    <label>ملاحظة <input id="ld-note" type="text" dir="auto" maxlength="120" value="${esc(r&&r.note||"")}"></label>
    <div class="cap-row ld-acts"><button type="submit" class="btn primary" id="ld-save">حفظ</button>${r?`<button type="button" class="btn" id="ld-del">حذف</button>`:""}</div>`,
    {title:r?"تعديل المعاملة":"معاملة جديدة",row:true,was:r&&{...r},m,id,kind,cat:r&&r.cat||""});
  if(!r&&ldWallets().length>1){const to=$("#ld-to");const other=ldWallets().find(x=>x.id!==w);if(other)to.value=other.id}
  ldPaint();$("#ld-amt").focus()}
function ldPaint(){const k=ldEdit.kind,el=$("#ldov");
  el.querySelectorAll("[data-ldk]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.ldk===k));
  el.querySelectorAll("[data-for]").forEach(x=>x.hidden=!x.dataset.for.split(" ").includes(k));
  $("#ld-wl").textContent=k==="move"?"من":"المحفظة";
  $("#ld-a2l").hidden=k!=="move"||ldCur($("#ld-w").value)===ldCur($("#ld-to").value);
  const c=el.querySelector(".ld-cats"),list=ldCats(k);if(ldEdit.cat&&!list.includes(ldEdit.cat))list.unshift(ldEdit.cat);
  c.innerHTML=list.map(n=>`<button type="button" class="ds-c" data-ldcat="${esc(n)}" aria-pressed="${n===ldEdit.cat}" dir="auto">${esc(n)}</button>`).join("")}
function ldOpenWallet(id){
  const w=id?ldWallet(id):null;if(id&&!w)return;
  const used=w&&ldAll().some(({r})=>r.w===id||r.to===id);
  ldShow(`<label>اسم المحفظة <input id="ld-wname" type="text" dir="auto" maxlength="40" value="${esc(w?w.name:"")}"></label>
    <label>العملة <select id="ld-wcur" ${used?"disabled":""}>${Object.keys(LD_CUR).map(c=>`<option value="${c}"${(w?w.cur:"EGP")===c?" selected":""}>${esc(LD_CUR[c])} · ${c}</option>`).join("")}</select></label>
    <label>الرصيد الافتتاحي <input id="ld-wopen" type="text" inputmode="decimal" value="${w&&w.open?esc(w.open):""}" placeholder="0"></label>
    <div class="cap-row ld-acts"><button type="submit" class="btn primary" id="ld-wsave">حفظ</button>${w&&!used&&ldW.length?`<button type="button" class="btn" id="ld-wdel">حذف</button>`:""}</div>`,
    {title:w?"تعديل المحفظة":"محفظة جديدة",was:w&&{...w},id});
  $("#ld-wname").focus()}
function ldErr(id,text){const e=$("#ld-err");e.textContent=text;e.hidden=false;$("#"+id).focus()}
// a box that may stay empty; false when what is in it is not a number
function ldOptional(id){const v=$("#"+id).value.trim();if(!v)return 0;const n=dsNum(v);return n===null||n<0?false:n}

async function ldSaveWallet(){
  const id=ldEdit.id,was=ldEdit.was,name=$("#ld-wname").value.trim(),cur=$("#ld-wcur").value;
  if(!name)return ldErr("ld-wname","اكتب اسم المحفظة.");
  const raw=$("#ld-wopen").value.trim(),neg=/^[-−]/.test(raw),n=raw?dsNum(raw.replace(/^[-−]/,"")):0;
  if(n===null)return ldErr("ld-wopen","اكتب الرصيد بالأرقام.");
  const w={name,cur,open:neg?-n:n};ldShut();
  if(!id){await ldKeepFirst();await ldPatchWallets([{id:"w"+sid(),...w,_add:ldW.length}])}
  // only what was changed here since the window opened: another device may have changed the rest
  else{const diff={id};for(const k in w)if((was[k]||"")!==(w[k]||""))diff[k]=w[k];await ldKeepFirst();if(Object.keys(diff).length>1)await ldPatchWallets([diff])}
  render();toast("حُفظت المحفظة"+capHeld())}

async function ldSaveRow(){
  const e=ldEdit,amt=$("#ld-amt").value.trim(),a=amt?dsNum(amt):null;
  if(a===null||!(a>0))return ldErr("ld-amt","اكتب المبلغ.");
  const d=$("#ld-d").value;if(!/^\d{4}-\d\d-\d\d$/.test(d))return ldErr("ld-d","اختر التاريخ.");
  const k=e.kind==="lend"?$("#ld-dir").value:e.kind,w=$("#ld-w").value,move=k==="move";
  let to="",a2=0,fee=0;
  // now: the row as it is. old: as it was when the window opened, which is what the boxes were filled from
  const now=e.id?((ldM[e.m]||{}).tx||[]).find(x=>x.id===e.id):null,old=now&&e.was;
  if(e.id&&!now)return ldErr("ld-amt","حُذفت هذه المعاملة أو انتقلت من جهاز آخر. أغلق النافذة.");
  const oneSide=old&&old.k==="move"&&(!old.w||!old.to);
  if(move){to=$("#ld-to").value;
    if((!oneSide&&(!to||!w))||to===w)return ldErr("ld-to",ldWallets().length<2?"أضف محفظة أخرى أولًا.":"اختر محفظة أخرى للتحويل.");
    fee=ldOptional("ld-fee");if(fee===false)return ldErr("ld-fee","اكتب الرسوم بالأرقام.");
    if(to&&w&&ldCur(w)!==ldCur(to)){a2=ldOptional("ld-a2");if(!a2)return ldErr("ld-a2","اكتب المبلغ المستلم بعملة المحفظة الأخرى.")}}
  // a fee that came with an imported expense stays with it
  if(!move&&old&&old.k===k)fee=+old.fee||0;
  const row={id:e.id||"t"+sid(),d,k,a,w,to,a2,fee,cat:k==="exp"||k==="inc"?e.cat:"",note:$("#ld-note").value.trim(),who:k==="lend"||k==="borrow"?$("#ld-who").value.trim():""};
  // what the form does not show for this kind (an imported payee or category) stays
  if(old&&old.k===k){if(k!=="exp"&&k!=="inc")row.cat=old.cat||"";if(k!=="lend"&&k!=="borrow")row.who=old.who||""}
  if(!old||old.at)row.at=old?old.at:Date.now();
  const m=d.slice(0,7),from=e.m;ldShut();await ldKeepFirst();
  let ok;const diff={id:row.id};if(old)for(const k in row)if((old[k]||"")!==(row[k]||""))diff[k]=row[k];
  if(!old){const p=ldPatch(m,[{...row,_add:((ldM[m]||{}).tx||[]).length}]);mnyMonth=m;render();ok=await p}
  // only what was changed here, so another device's change to another field stays
  else if(m===from){const p=ldPatch(m,[diff]);render();ok=await p}
  // the new one is saved before the old one goes
  else{ok=await ldPatch(m,[{...now,...diff,_add:((ldM[m]||{}).tx||[]).length}]);if(ok)ok=await ldPatch(from,[{id:row.id,_del:true}]);mnyMonth=m;render()}
  if(!ok)return;
  render();
  toast("حُفظت المعاملة"+capHeld(),old?null:async()=>{undone(await ldPatch(m,[{id:row.id,_del:true}]));render()})}

async function ldDelete(){
  const {m,id}=ldEdit,list=(ldM[m]||{}).tx||[],i=list.findIndex(r=>r.id===id);if(i<0)return ldShut();
  const gone=list[i];ldShut();const p=ldPatch(m,[{id,_del:true}]);render();
  if(await p)toast("حُذفت المعاملة"+capHeld(),async()=>{undone(await ldPatch(m,[{...gone,_add:i}]));render()})}

document.addEventListener("click",async e=>{
  if(e.target.id==="ldov"||e.target.closest("[data-ldshut]")){ldShut();return}
  let b;
  if((b=e.target.closest("[data-ldk]"))){ldEdit.kind=b.dataset.ldk;ldEdit.cat="";ldPaint();return}
  if((b=e.target.closest("[data-ldcat]"))){const n=b.dataset.ldcat;ldEdit.cat=ldEdit.cat===n?"":n;
    b.parentNode.querySelectorAll("[data-ldcat]").forEach(x=>x.setAttribute("aria-pressed",x.dataset.ldcat===ldEdit.cat));return}
  if(e.target.closest("#ld-del"))return ldDelete();
  if(e.target.closest("#ld-wdel")){const i=ldW.findIndex(w=>w.id===ldEdit.id),gone=ldW[i];ldShut();if(!gone)return;
    // a row may have come from another device since the window opened
    if(ldAll().some(({r})=>r.w===gone.id||r.to===gone.id)){render();toast("لم تُحذف: فيها معاملات.");return}
    if(await ldPatchWallets([{id:gone.id,_del:true}]))toast("حُذفت المحفظة"+capHeld(),async()=>{undone(await ldPatchWallets([{...gone,_add:i}]));render()});
    render();return}
  if(view!=="money")return;
  if((b=e.target.closest("[data-ldtab]"))){ldTab=b.dataset.ldtab;render();const t=document.querySelector('[data-ldtab="'+ldTab+'"]');if(t)t.focus();return}
  if((b=e.target.closest("[data-ldmv]"))){const v=b.dataset.ldmv;mnyMonth=mnyShift(ldMonth(),+v);render();const n=document.querySelector('[data-ldmv="'+(v==="1"?1:-1)+'"]');if(n&&!n.disabled)n.focus();return}
  if((b=e.target.closest("[data-ldrow]"))){const [m,id]=b.dataset.ldrow.split("|");ldOpenRow(m,id);return}
  if(e.target.closest("#ld-add")){ldOpenRow(ldMonth());return}
  if(e.target.closest("#ld-wadd")){ldOpenWallet();return}
  if((b=e.target.closest("[data-ldwal]"))){ldOpenWallet(b.dataset.ldwal);return}});
document.addEventListener("submit",e=>{if(e.target.id!=="ld-form")return;e.preventDefault();if(ldEdit)(ldEdit.row?ldSaveRow:ldSaveWallet)()});
document.addEventListener("change",e=>{if(ldEdit&&ldEdit.row&&(e.target.id==="ld-w"||e.target.id==="ld-to"))ldPaint()});
document.addEventListener("input",e=>{if(e.target.closest("#ld-form")){const x=$("#ld-err");if(x)x.hidden=true}});
// while a window of the ledger is open the keyboard stays in it, and Escape closes it
document.addEventListener("keydown",e=>{
  const el=["#ldov","#ldimp"].map(s=>$(s)).find(x=>x&&!x.hidden);if(!el)return;e.stopPropagation();
  if(e.key==="Escape"){e.preventDefault();ldShut();ldImpShut()}
  else if(e.key==="Tab"){const f=[...el.querySelectorAll("input,select,button")].filter(x=>!x.disabled&&x.getClientRects().length),i=f.indexOf(document.activeElement);
    e.preventDefault();if(f.length)f[e.shiftKey?(i<=0?f.length-1:i-1):(i+1)%f.length].focus()}},true);
