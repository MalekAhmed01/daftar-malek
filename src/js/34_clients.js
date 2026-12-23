/* ===== clients ===== */
function clientMonthMin(n){const m=today().slice(0,8)+"01";return sessions.filter(s=>cname(s.client)===n&&s.date>=m).reduce((a,s)=>a+(s.min||0),0)}
function clientLast(n){let d="";tasks.forEach(t=>{if(cname(t.client)!==n)return;const x=t.status==="done"?t.doneDate:ymd(new Date(t.createdAt||0));if(x&&x>d)d=x});
  sessions.forEach(s=>{if(cname(s.client)===n&&s.date>d)d=s.date});return d}
function findClient(text){const t=" "+String(text).toLowerCase()+" ";return clientNames().sort((a,b)=>b.length-a.length).find(n=>n.length>1&&t.includes(n.toLowerCase()))||""}
function clientsList(names){
  const rows=names.map(n=>({n,...clientStats(n)}));
  const busy=rows.filter(r=>r.open.length||(r.pkg&&r.pkg.done<r.pkg.target)).sort((a,b)=>b.open.length-a.open.length||a.n.localeCompare(b.n,"ar"));
  const idle=rows.filter(r=>!busy.includes(r)).map(r=>({...r,last:clientLast(r.n)})).sort((a,b)=>(b.last||"").localeCompare(a.last||""));
  const shut=!folded.has("cl-idle-open");
  return busy.map(r=>clientCard2(r.n)).join("")+(busy.length?"":`<div class="empty" style="padding-top:16px">مفيش شغل مفتوح لأي عميل دلوقتي.</div>`)+
    (idle.length?`<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="cl-idle-open" aria-expanded="${!shut}">${ARR}مفيش ليهم شغل مفتوح</button><small>${idle.length}</small></h2>
      ${shut?"":idle.map(r=>clOpen===r.n?clientCard2(r.n):`<button type="button" class="cl-line" data-clopen="${esc(r.n)}"><b>${esc(r.n)}</b><span>${r.done.length} خلص${r.last?` · آخر شغل ${esc(dayName(r.last))}`:""}${r.pkg?` · باكدج ${r.pkg.done}/${r.pkg.target}`:""}</span></button>`).join("")}</section>`:"");
}
let clOpen=null;
function clientCard2(name){
  const {c,open,done,pkg}=clientStats(name);const mm=clientMonthMin(name);const shutC=folded.has("cl:"+name)&&clEdit!==name;
  const pct=pkg?Math.min(100,Math.round(pkg.done/pkg.target*100)):0;
  const sub=[`${open.length} مفتوح`,`${done.length} خلص`,mm?`⏱ ${fmtMin(mm)} الشهر ده`:""].filter(Boolean).join(" · ");
  const pkgHtml=pkg?`<div class="prog"><div class="track"><div class="fill" style="width:${pct}%"></div></div><span>${pkg.done} من ${pkg.target}</span></div>
      <div class="next">${pkg.done>=pkg.target?`<b>الباكدج خلصت.</b> <button class="mini" type="button" data-clrenew="${esc(name)}">ابدأ باكدج جديدة</button>`:`<b>فاضل ${pkg.target-pkg.done}</b> من الباكدج`}${pkg.since?` · من ${esc(fmtDay(pkg.since))}`:""}</div>`:"";
  const mode=clEdit===name?(clMode||(pkg?"package":"single")):"";
  const form=clEdit===name?`<form class="cl-form" data-clsave2="${esc(name)}">
      <label style="flex:1 1 160px">الاسم<input id="cl-name" maxlength="60" value="${esc(name)}" required></label>
      <div class="chips" role="group" aria-label="نوع الشغل"><button type="button" class="chip" data-clmode="single" aria-pressed="${mode==="single"}">بالقطعة</button><button type="button" class="chip" data-clmode="package" aria-pressed="${mode==="package"}">باكدج</button></div>
      ${mode==="package"?`<label>عدد الفيديوهات<input id="cl-target" type="number" min="1" max="999" value="${esc(pkg?pkg.target:"")}" required></label>
      <label>من يوم<input id="cl-since" type="date" value="${esc(pkg&&pkg.since?pkg.since:today().slice(0,8)+"01")}"></label>`:""}
      <button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" data-clcancel="1">إلغاء</button></form>`:"";
  return `<article class="proj">
    <div class="proj-head"><h2><button type="button" class="fold" data-fold="cl:${esc(name)}" aria-expanded="${!shutC}">${ARR}${esc(name)}</button></h2><span class="cl-tools">${clEdit===name?"":`<button class="mini" type="button" data-cladd="${esc(name)}">+ تاسك</button><button class="mini" type="button" data-cledit="${esc(name)}">تعديل</button>`}</span></div>
    <div class="note">${sub}${pkg?"":" · بالقطعة"}</div>
    ${shutC?"":pkgHtml+form}
    ${open.length&&!shutC?`<div class="cl-tasks">${sortTasks(open).map(t=>row(t,{noArea:true,noClient:true})).join("")}</div>`:""}
  </article>`;
}
let clMode="";
document.addEventListener("click",async e=>{
  const o=e.target.closest("[data-clopen]");if(o){clOpen=o.dataset.clopen;render();return}
  const ed=e.target.closest("[data-cledit]");if(ed){clEdit=ed.dataset.cledit;clMode="";render();const el=$("#cl-name");el&&el.focus();return}
  const md=e.target.closest("[data-clmode]");if(md){clMode=md.dataset.clmode;const keep=$("#cl-name").value;render();$("#cl-name").value=keep;return}
  const rn=e.target.closest("[data-clrenew]");if(rn){if(await writeClient(rn.dataset.clrenew,{since:today()}))toast("باكدج جديدة من النهارده");return}
});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset||!f.dataset.clsave2)return;e.preventDefault();
  const old=f.dataset.clsave2, nw=cname($("#cl-name").value);if(!nw)return;
  const pkgOn=!!$("#cl-target");
  const data=pkgOn?{mode:"package",target:parseInt($("#cl-target").value,10)||null,since:$("#cl-since").value||""}:{mode:"single",target:null,since:""};
  if(pkgOn&&!(data.target>0))return;
  if(nw!==old){
    for(const t of tasks.filter(x=>cname(x.client)===old))await write(t.id,{client:nw});
    for(const x of sessions.filter(x=>cname(x.client)===old))try{await sesCol.doc(x.id).update({client:nw})}catch(_){}
    const oc=clients.find(x=>cname(x.name)===old), nc=clients.find(x=>cname(x.name)===nw);
    if(oc&&!nc){try{await clientsCol.doc(oc.id).update({name:nw})}catch(_){}}else if(oc&&nc){try{await clientsCol.doc(oc.id).delete()}catch(_){}}
  }
  if(await writeClient(nw,data)){clEdit=null;clMode="";if(clOpen===old)clOpen=nw;toast(nw!==old?`اتغير لـ«${nw}» في كل التسكات`:"اتحفظ");render()}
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
