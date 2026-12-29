/* ===== money ledger: importing the CSV that Khazen Ameen exports =====
   A row's id comes from what the row says (and which one it is among equal rows), so the same file, or a later export that holds
   the same rows, adds nothing twice. A transfer is two rows in the file (out and in) and one row here. */
let ldPlan=null;
function ldCsv(text){
  const rows=[];let row=[],v="",q=false;const s=text.replace(/^\uFEFF/,"");
  for(let i=0;i<s.length;i++){const c=s[i];
    if(q){if(c!=='"')v+=c;else if(s[i+1]==='"'){v+='"';i++}else q=false}
    else if(c==='"'&&!v)q=true;else if(c===","){row.push(v);v=""}else if(c==="\n"){row.push(v.replace(/\r$/,""));rows.push(row);row=[];v=""}else v+=c}
  if(q)return [];   // a quote that never closes: what follows it cannot be told apart
  if(v||row.length){row.push(v.replace(/\r$/,""));rows.push(row)}
  return rows}
// two 32-bit FNV hashes: short, the same everywhere, and it needs nothing from the browser
function ldHash(s){let a=2166136261,b=5381;for(let i=0;i<s.length;i++){const c=s.charCodeAt(i);a=Math.imul(a^c,16777619);b=Math.imul(b,33)^c}
  return (a>>>0).toString(36)+(b>>>0).toString(36)}
/* the file as its own lines: {no, d, acc, cur, type, cat, note, who, fee, a (signed)}; null when it is not this kind of file */
function ldRead(text){
  const all=ldCsv(text),h=all.findIndex(r=>["التاريخ","الحساب","نوع المعاملة","المبلغ"].every(n=>r.includes(n)));if(h<0)return null;
  const col=n=>all[h].indexOf(n),C={no:col("#"),d:col("التاريخ"),acc:col("الحساب"),cur:col("العملة/الأصل"),type:col("نوع المعاملة"),cat:col("التصنيف"),
    note:col("البيان / الوصف"),who:col("المستفيد / الدافع"),fee:col("رسوم التحويل"),a:col("المبلغ")};
  const out=[];let bad=0;
  for(const r of all.slice(h+1)){
    if(r.length<all[h].length){if(/^\d+$/.test((r[0]||"").trim()))bad++;continue}const get=k=>(r[C[k]]||"").trim();
    const a=Number(get("a")),d=get("d");// a currency the notebook does not know is not read as pounds
    if(!/^\d{4}-\d\d-\d\d$/.test(d)||!isFinite(a)||!a||!get("acc")||(get("cur")&&!LD_CUR[get("cur")])){bad++;continue}
    out.push({no:+get("no")||0,d,acc:get("acc").slice(0,40),cur:get("cur")||"EGP",type:get("type"),cat:get("cat").slice(0,40),
      note:get("note").slice(0,120),who:get("who").slice(0,60),fee:Math.abs(Number(get("fee"))||0),a})}
  return {lines:out,bad}}
/* what the file would add: {rows, same (typed by hand, probably), have, wallets (new)} */
function ldPlanFile(text){
  const f=ldRead(text);if(!f||!f.lines.length)return null;
  const wallets=[],byName=new Map(ldW.map(w=>[w.name,w]));
  // an account name in a second currency is a wallet of its own
  // one that was renamed here is known by the id an import gave it
  const find=name=>byName.get(name)||ldW.find(w=>w.id==="w"+ldHash(name));
  const walletOf=l=>{let name=l.acc,w=find(name);if(w&&w.cur!==l.cur){name=l.acc+" ("+l.cur+")";w=find(name)}
    if(w&&w.cur!==l.cur){name+=" 2";w=find(name)}
    if(!w){w={id:"w"+ldHash(name),name,cur:l.cur,open:0};byName.set(name,w);wallets.push(w)}return w};
  const seen={},keyed=f.lines.map(l=>{const k=[l.d,l.acc,l.a,l.type,l.note,l.who].join("|");seen[k]=(seen[k]||0)+1;return {...l,key:k+"|"+seen[k]}});
  const moves=keyed.filter(l=>l.type==="تحويل"),used=new Set(),found=[];
  const pairOf=out=>{const can=moves.filter(x=>x.a>0&&!used.has(x)&&x.d===out.d&&x.acc!==out.acc);
    const near=(a,b)=>Math.abs(a.no-out.no)-Math.abs(b.no-out.no);
    return can.filter(x=>x.cur===out.cur&&x.a===-out.a).sort(near)[0]||can.find(x=>Math.abs(x.no-out.no)===1&&x.cur!==out.cur)};
  for(const l of keyed){
    const base={d:l.d,a:Math.abs(l.a),fee:l.fee,cat:l.cat,note:l.note,who:l.who,to:"",a2:0};
    if(l.type==="تحويل"){
      if(l.a>0)continue;
      const into=pairOf(l);if(into)used.add(into);
      found.push({...base,id:"i"+ldHash(l.key),in:into?"i"+ldHash(into.key):"",k:"move",w:walletOf(l).id,to:into?walletOf(into).id:"",a2:into&&into.cur!==l.cur?into.a:0});continue}
    const k=l.type==="دين / سلفة"?(l.a<0?"lend":"borrow"):l.a<0?"exp":"inc";
    found.push({...base,id:"i"+ldHash(l.key),k,w:walletOf(l).id,cat:l.type==="تعجيل زكاة"?"زكاة":l.cat})}
  // money that came into an account with no «out» line beside it
  for(const l of moves)if(l.a>0&&!used.has(l))found.push({d:l.d,a:l.a,fee:0,cat:"",note:l.note,who:"",a2:0,id:"i"+ldHash(l.key),k:"move",w:"",to:walletOf(l).id});
  const all=ldAll(),stored=all.map(x=>x.r),ids=new Set(stored.flatMap(r=>[r.id,r.in].filter(Boolean)));
  // typed by hand, or imported before and not in this file as it was: a word corrected in the other app makes it another row
  const here=new Set(found.flatMap(r=>[r.id,r.in].filter(Boolean)));
  const alike=stored.filter(r=>r.at||!here.has(r.id)&&!here.has(r.in)),taken=new Set();
  const rows=[],same=[],drop=[];let have=0;
  for(const r of found){
    if(ids.has(r.id)){
      // only its «out» line was imported before: the whole transfer takes its place
      const half=r.in&&all.find(x=>x.r.id===r.id&&!x.r.to);if(half){drop.push(half);rows.push(r)}else have++;continue}
    // only its «in» line was imported before
    if(r.in&&ids.has(r.in)){const half=all.find(x=>x.r.id===r.in);if(half){drop.push(half);rows.push(r)}else have++;continue}
    const t=alike.find(x=>!taken.has(x)&&x.d===r.d&&x.k===r.k&&x.a===r.a&&x.w===r.w&&(r.k!=="move"||x.to===r.to));
    if(t){taken.add(t);same.push(r)}else rows.push(r)}
  // the server refuses a month over 256 KB
  const size={};for(const r of [...rows,...same])(size[r.d.slice(0,7)]=size[r.d.slice(0,7)]||[]).push(r);
  const big=Object.keys(size).filter(m=>new TextEncoder().encode(JSON.stringify([...((ldM[m]||{}).tx||[]),...size[m]])).length>24e4).sort();
  return {rows,same,have,drop,wallets,bad:f.bad,big}}

let ldImpOpener=null;
function ldImpShut(){const el=$("#ldimp");if(el.hidden)return;el.hidden=true;document.body.classList.remove("cap-on");ldPlan=null;
  if(ldImpOpener&&document.contains(ldImpOpener))ldImpOpener.focus()}
function ldImpCount(){const n=ldPlan.rows.length+$("#ldimp").querySelectorAll("[data-ldsame]:checked").length,b=$("#ld-imp-go");
  b.textContent=n?"استيراد "+n+" معاملة":"لا توجد معاملات جديدة";b.disabled=!n||ldPlan.big.length>0}
function ldImpShow(p){
  ldPlan=p;const el=$("#ldimp"),days=[...p.rows,...p.same].map(r=>r.d).sort();
  const same=p.same.map((r,i)=>`<li><label><input type="checkbox" data-ldsame="${i}"> <span dir="auto">${esc(r.note||r.cat||LD_KIND[r.k])}</span> <small>${esc(fmtShort(r.d))}</small> <b dir="ltr">${ldNum(r.a)}</b></label></li>`).join("");
  el.innerHTML=`<div class="cap ld-form"><div class="cap-head"><b id="ld-imp-title">استيراد ملف</b><button type="button" class="cap-x" data-ldimpshut="1" aria-label="إغلاق">×</button></div>
    ${days.length?`<p class="note">من ${esc(fmtShort(days[0]))} إلى ${esc(fmtShort(days[days.length-1]))}</p>`:""}
    <div class="hb-sum">${mnyCard(p.rows.length,"جديدة")}${mnyCard(p.have,"موجودة من قبل")}${mnyCard(p.same.length,"تحتاج مراجعتك")}</div>
    ${p.wallets.length?`<p class="note">محافظ جديدة: <span dir="auto">${esc(p.wallets.map(w=>w.name).join("، "))}</span></p>`:""}
    ${p.bad?`<p class="note">${p.bad} سطر في الملف لم يُقرأ.</p>`:""}
    ${p.big.length?`<p class="cap-err" role="alert">معاملات شهر ${esc(p.big.map(m=>mnyMName(m,"long")+" "+m.slice(0,4)).join("، "))} أكثر مما يتسع له الدفتر. قسّم الملف أو احذف منه.</p>`:""}
    ${same?`<p>تشبه معاملات موجودة عندك. اختر ما تريد إضافته أيضًا:</p><ul class="ld-same">${same}</ul>`:""}
    <div class="cap-row ld-acts"><button type="button" class="btn primary" id="ld-imp-go"></button></div></div>`;
  ldImpOpener=document.querySelector("[data-ldimport]");el.hidden=false;document.body.classList.add("cap-on");ldImpCount();ldFit();el.querySelector(".cap-x").focus()}
async function ldImport(){
  const p=ldPlan,picked=[...$("#ldimp").querySelectorAll("[data-ldsame]:checked")].map(x=>p.same[+x.dataset.ldsame]),add=[...p.rows,...picked];ldImpShut();
  const used=new Set(add.flatMap(r=>[r.w,r.to])),wallets=p.wallets.filter(w=>used.has(w.id));
  if(wallets.length&&!await ldPatchWallets(wallets.map((w,i)=>({...w,_add:ldW.length+i}))))return;
  const byMonth=(list,change)=>{const o={};list.forEach(x=>(o[x.m]=o[x.m]||[]).push(change(x)));return Object.entries(o).sort()};
  const added=byMonth(add.map(r=>({m:r.d.slice(0,7),r})),x=>({...x.r,_add:1e6}));
  // the halves go after the whole rows are saved
  const halves=p.drop.filter(x=>add.some(r=>r.id===x.r.id||r.in===x.r.id));
  const same=new Set(halves.filter(x=>add.some(r=>r.id===x.r.id&&r.d.slice(0,7)===x.m)).map(x=>x.r.id));
  for(const [m,list] of added)if(!await ldPatch(m,list.map(r=>same.has(r.id)?(({_add,...f})=>f)(r):r))){render();return}
  for(const [m,list] of byMonth(halves.filter(x=>!add.some(r=>r.id===x.r.id&&r.d.slice(0,7)===x.m)),x=>({id:x.r.id,_del:true})))if(!await ldPatch(m,list)){render();return}
  if(added.length)mnyMonth=added[added.length-1][0];ldTab="tx";render();
  // the whole import can be taken back: its rows, the halves it replaced, and the wallets it made
  toast("تم استيراد "+add.length+" معاملة"+capHeld(),async()=>{
    for(const [m,list] of added)undone(await ldPatch(m,list.map(r=>({id:r.id,_del:true}))));
    for(const [m,list] of byMonth(halves,x=>({...x.r,_add:1e6})))undone(await ldPatch(m,list));
    const still=new Set(ldAll().flatMap(x=>[x.r.w,x.r.to])),gone=wallets.filter(w=>!still.has(w.id));
    if(gone.length)undone(await ldPatchWallets(gone.map(w=>({id:w.id,_del:true}))));
    render()})}
document.addEventListener("click",e=>{
  if(e.target.id==="ldimp"||e.target.closest("[data-ldimpshut]")){ldImpShut();return}
  if(e.target.closest("#ld-imp-go"))return ldImport();
  if(view==="money"&&e.target.closest("[data-ldimport]")){
    // «not loaded» is not «not there»: without the stored rows a row typed by hand could not be found
    if(ldWait()){toast("جارٍ التحميل…");return}
    $("#ld-file").click()}});
document.addEventListener("change",async e=>{
  if(e.target.matches("[data-ldsame]")){ldImpCount();return}
  if(e.target.id!=="ld-file")return;const f=e.target.files[0];if(!f)return;
  if(f.size>5*1048576){e.target.value="";toast("الملف أكبر من 5 ميجابايت.");return}
  let p=null;try{p=ldPlanFile(await f.text())}catch(err){console.error(err)}
  e.target.value="";
  if(!p){toast("تعذّرت قراءة الملف. اختر ملف CSV المصدَّر من خازن أمين.");return}
  if(view==="money")ldImpShow(p)});
// a page opened on «المالية» was drawn before the ledger's files had run
if(view==="money")render();
