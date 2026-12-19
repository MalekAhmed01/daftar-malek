/* ===== Templates: pages of blocks that new videos copy; editing one never changes old videos ===== */
function ctSyncTplDraft(id){
  const cfg=ctCfg();
  const t=cfg.templates.find(x=>x.id===id)||cfg.templates.find(x=>x.id===cfg.defaultTemplate)||cfg.templates[0];
  ctTplSel=t.id;
  ctTplDraft={id:t.id,name:t.name,blocks:ctClone(t.blocks)};
  ctDirtyT=false;
}
function ctOpenTpl(id){
  if(ctOpenId&&ctOpenId!==CT_TPL_ID)ctFlush();
  ctOpenId=CT_TPL_ID;ctCardMode="panel";ctExtra=new Set();ctVDraft=null;ctSDraft=null;ctDirtyV=false;ctDirtyS=false;
  ctSyncTplDraft(id||ctCfg().defaultTemplate);
  render();
}
function ctSaveTpl(now){
  clearTimeout(ctTplT);ctTplT=null;
  if(!ctTplDraft)return;
  ctDirtyT=true;ctSetSaved("saving");
  const go=()=>{
    ctTplT=null;
    if(!ctTplDraft||!ctDirtyT)return;
    ctDirtyT=false;
    const cfg=ctCfg(),d=ctTplDraft;
    const templates=cfg.templates.map(t=>t.id===d.id?{id:d.id,name:(d.name||"").trim()||"قالب",blocks:ctNormBlocks(ctClone(d.blocks))}:t);
    ctSaveConfig({...cfg,templates}).then(ok=>ctSetSaved(ok?"saved":"err"));
  };
  if(now)go();else ctTplT=setTimeout(go,500);
}
function ctFlushTpl(){if(ctTplT||ctDirtyT)ctSaveTpl(true)}
// change the list of templates (add / copy / delete / default / switch), after saving the open one
async function ctTplCommit(fn){
  ctFlushTpl();
  const cfg=ctCfg();
  const templates=cfg.templates.map(t=>({...t,blocks:ctClone(t.blocks)}));
  const out=fn(templates,cfg.defaultTemplate);
  if(!out)return;
  await ctSaveConfig({...cfg,templates:out.templates,defaultTemplate:out.def});
  ctSyncTplDraft(out.sel);
  ctPaintDetail();
  return cfg;
}
function ctTplHtml(cfg,isModal){
  if(!ctTplDraft)ctSyncTplDraft(cfg.defaultTemplate);
  const d=ctTplDraft,only=cfg.templates.length<2;
  const savedHtml=ctSaved==="saving"?"بيحفظ…":ctSaved==="err"?"ماتحفظش":`${ctIc("check")}اتحفظ`;
  return `<div class="ct-detail" data-ctopen="${CT_TPL_ID}">
    <div class="ct-dtop">
      <button type="button" class="ct-btn ct-icbtn" data-ctclose="1" aria-label="إغلاق" title="إغلاق">${ctIc("x")}</button>
      <span class="ct-saved${ctSaved==="err"?" err":""}" id="ct-saved">${savedHtml}</span>
      <span class="ct-sp"></span>
      <button type="button" class="ct-btn ct-icbtn ct-modebtn" data-ctmode="1" aria-label="${isModal?"رجّعها للوحة الجنب":"كبّرها"}" title="${isModal?"رجّعها للوحة الجنب":"كبّرها"}">${ctIc(isModal?"shrink":"expand")}</button>
    </div>
    <div class="ct-notice">${ctIc("info")}<span>انت بتعدّل <b>قالب</b>. بتضيفه لأي فيديو من زرار «+ قالب»، وتعديله ما بيغيّرش الفيديوهات اللي ضفته فيها قبل كده.</span></div>
    <div class="ct-tpls" role="group" aria-label="القوالب">${cfg.templates.map(t=>`<button type="button" class="ct-chip${t.id===d.id?" on":""}" data-cttpl="${esc(t.id)}" aria-pressed="${t.id===d.id}">${esc(t.id===d.id?d.name:t.name)}</button>`).join("")}<button type="button" class="ct-chip" data-cttpladd="1">${ctIc("plus")}قالب جديد</button></div>
    <input id="ct-tplname" class="ct-tplname" type="text" maxlength="60" value="${esc(d.name)}" aria-label="اسم القالب" placeholder="اسم القالب">
    <div class="ct-tplacts"><span class="ct-sp"></span>
      <button type="button" class="ct-btn ct-icbtn" data-cttplcopy="1" aria-label="نسخة من القالب" title="نسخة من القالب">${ctIc("copy")}</button>
      <button type="button" class="ct-btn ct-icbtn ct-delbtn" data-cttpldel="1" aria-label="امسح القالب" title="امسح القالب"${only?" disabled":""}>${ctIc("trash")}</button></div>
    <div class="ct-script">${ctBlocksEditorHtml(d.blocks)}</div>
  </div>`;
}

function ctSmartRepaint(stageOnly){
  const ae=document.activeElement;
  const inDetail=ae&&ae.closest&&ae.closest(".ct-detail");
  if((stageOnly||inDetail)&&ctOpenId){
    const stage=document.querySelector(".ct-stage");
    if(stage){const cfg=ctCfg();stage.innerHTML=ctView==="table"?ctTableHtml(cfg):ctBoardHtml(cfg)}
    return;
  }
  render();
}

function ctSyncVideoDraft(id){
  const v=videos.find(x=>x.id===id);
  if(!v){ctVDraft=null;return}
  ctVDraft={id:v.id,title:v.title||"",f:ctClone(v.f||{})};
  ctDirtyV=false;
}
function ctSyncScriptDraft(id){
  const cfg=ctCfg();
  const s=vscripts[id];
  ctSDraft={id,blocks:ctBlocksOf(s,cfg)};
  if(!ctSDraft.blocks.length)ctSDraft.blocks.push({id:ctBid(),t:"p",x:""});
  ctDirtyS=false;
}

function ctSetSaved(st){
  ctSaved=st;
  const el=document.getElementById("ct-saved");
  if(!el)return;
  el.innerHTML=st==="saving"?"بيحفظ…":st==="err"?"ماتحفظش":`${ctIc("check")}اتحفظ`;
  el.classList.toggle("err",st==="err");
}

async function ctWriteVideo(id,patch,isNew){
  if(!videosCol){toast("الحفظ مش متاح هنا");return false}
  ctSelfV=true;
  try{
    if(isNew)await videosCol.doc(id).set(patch);
    else await videosCol.doc(id).update(patch);
    ctSetSaved("saved");
    return true;
  }catch(_){
    ctSetSaved("err");
    toast("ماتحفظش، جرّب تاني");
    return false;
  }finally{ctSelfV=false}
}
async function ctWriteScript(id,doc){
  if(!db){toast("الحفظ مش متاح هنا");return false}
  const colS=vscriptsCol||db.collection("videoscripts");
  ctSelfS=true;
  try{
    vscripts[id]=ctClone(doc);
    await colS.doc(id).set(doc);
    ctSetSaved("saved");
    return true;
  }catch(_){
    ctSetSaved("err");
    toast("ماتحفظش، جرّب تاني");
    return false;
  }finally{ctSelfS=false}
}
async function ctSaveConfig(nextCfg){
  if(!db){toast("الحفظ مش متاح هنا");return false}
  try{
    ctRawCfg=ctClone(nextCfg);
    // the write echoes to every config listener at once; while the template editor is open that must not rebuild the page under the cursor
    ctMute=true;
    let pr;
    try{pr=db.collection("config").doc("content").set(ctRawCfg)}finally{ctMute=false}
    await pr;
    return true;
  }catch(_){
    toast("ماتحفظش، جرّب تاني");
    return false;
  }
}

function ctSaveVideo(now){
  clearTimeout(ctSaveVT);ctSaveVT=null;
  if(!ctVDraft||!ctOpenId||ctVDraft.id!==ctOpenId)return;
  ctDirtyV=true;ctSetSaved("saving");
  const go=()=>{
    ctSaveVT=null;
    if(!ctVDraft||!ctDirtyV)return;
    const d=ctVDraft;
    ctDirtyV=false;
    const title=(d.title||"").trim()||"بدون عنوان";
    const v=videos.find(x=>x.id===d.id);
    if(v){v.title=title;v.f=ctClone(d.f);v.updatedAt=Date.now()}
    ctWriteVideo(d.id,{title,f:ctClone(d.f),updatedAt:Date.now()},false);
  };
  if(now)go();else ctSaveVT=setTimeout(go,500);
}
function ctSaveScript(now){
  clearTimeout(ctSaveST);ctSaveST=null;
  if(!ctSDraft||!ctOpenId||ctSDraft.id!==ctOpenId)return;
  ctDirtyS=true;ctSetSaved("saving");
  const go=()=>{
    ctSaveST=null;
    if(!ctSDraft||!ctDirtyS)return;
    const d=ctSDraft;
    ctDirtyS=false;
    ctWriteScript(d.id,{blocks:ctNormBlocks(ctClone(d.blocks)),at:Date.now()});
  };
  if(now)go();else ctSaveST=setTimeout(go,500);
}
function ctFlushVideo(){if(ctSaveVT||ctDirtyV)ctSaveVideo(true)}
function ctFlushScript(){if(ctSaveST||ctDirtyS)ctSaveScript(true)}
function ctFlush(){ctFlushVideo();ctFlushScript();ctFlushTpl()}

function ctFilteredVideos(cfg){
  return videos.filter(v=>{
    if(ctFStatus&&v.status!==ctFStatus)return false;
    const vf=v.f||{};
    for(const fid of Object.keys(ctFFields)){
      const want=ctFFields[fid];
      if(want&&vf[fid]!==want)return false;
    }
    return true;
  });
}

function ctViewsSum(v,cfg){
  const vf=v.f||{};let sum=0,has=false;
  cfg.fields.forEach(f=>{if(f.views){const n=Number(vf[f.id]);if(!Number.isNaN(n)&&n>0){sum+=n;has=true}}});
  return has?sum:0;
}

function ctCardHtml(v,cfg){
  const vf=v.f||{};
  const selF=cfg.fields.find(f=>f.type==="select");
  const dateF=cfg.fields.find(f=>f.type==="date");
  const selVal=selF&&vf[selF.id]?String(vf[selF.id]):"";
  const dateVal=dateF&&vf[dateF.id]?String(vf[dateF.id]):"";
  const vSum=ctViewsSum(v,cfg);
  let m="";
  if(selVal)m+=`<span class="ct-tag">${esc(selVal)}</span>`;
  if(dateVal)m+=`<span>${esc(fmtShort(dateVal))}</span>`;
  if(vSum)m+=`<span class="ct-num">${esc(ctK(vSum))} مشاهدة</span>`;
  return `<article class="ct-card${v.id===ctOpenId?" sel":""}" data-vid="${esc(v.id)}" data-ctdrag="1" tabindex="0" role="button" aria-label="${esc(v.title||"بدون عنوان")}">
    <div class="ct-card-top"><span class="ct-t">${esc(v.title||"بدون عنوان")}</span><button type="button" class="ct-card-mv" data-ctmove="${esc(v.id)}" aria-label="انقل إلى" title="انقل إلى">${ctIc("dots")}</button></div>
    ${m?`<div class="ct-meta">${m}</div>`:""}
  </article>`;
}

function ctBoardHtml(cfg){
  const list=ctFilteredVideos(cfg);
  const cols=ctFStatus?cfg.statuses.filter(s=>s.id===ctFStatus):cfg.statuses;
  return `<div class="ct-board" id="ct-board">${cols.map(s=>{
    const all=list.filter(v=>v.status===s.id).sort((a,b)=>ctOrd(a)-ctOrd(b));
    const expandedCol=ctColMore.has(s.id);
    const shown=expandedCol?all:all.slice(0,8);
    const rest=all.length-shown.length;
    return `<section class="ct-col" data-ctcol="${esc(s.id)}" aria-label="${esc(s.name)}">
      <div class="ct-ch"><span class="ct-dot" style="--c:var(${ctStColor(s.id,cfg)})"></span><span class="ct-cname">${esc(s.name)}</span><span class="ct-cnt">${all.length}</span>
        <button type="button" class="ct-add" data-ctnew="${esc(s.id)}" aria-label="فيديو جديد في ${esc(s.name)}" title="فيديو جديد في ${esc(s.name)}">${ctIc("plus")}</button></div>
      <div class="ct-col-list">${all.length?shown.map(v=>ctCardHtml(v,cfg)).join(""):`<div class="ct-empty">اسحب فيديو هنا أو دوس +</div>`}</div>
      ${rest>0?`<button type="button" class="ct-more" data-ctmore="${esc(s.id)}">+ ${rest} كمان</button>`:""}
    </section>`;
  }).join("")}</div>`;
}

function ctTableHtml(cfg){
  const list=ctFilteredVideos(cfg).slice();
  if(ctSort.key){
    const k=ctSort.key,d=ctSort.dir;
    list.sort((a,b)=>{
      let va,vb;
      if(k==="title"){va=a.title||"";vb=b.title||"";return d*va.localeCompare(vb,"ar")}
      if(k==="status"){va=ctStIdx(a.status,cfg);vb=ctStIdx(b.status,cfg);return d*(va-vb)}
      const f=cfg.fields.find(x=>x.id===k);
      va=(a.f||{})[k];vb=(b.f||{})[k];
      if(f&&f.type==="number"){return d*((Number(va)||0)-(Number(vb)||0))}
      return d*String(va||"").localeCompare(String(vb||""),"ar");
    });
  }else{
    list.sort((a,b)=>ctStIdx(a.status,cfg)-ctStIdx(b.status,cfg)||ctOrd(a)-ctOrd(b));
  }
  const th=(key,label)=>{
    const on=ctSort.key===key;
    const ar=on?(ctSort.dir>0?" ▲":" ▼"):"";
    return `<th aria-sort="${on?(ctSort.dir>0?"ascending":"descending"):"none"}"><button type="button" class="ct-th-btn${on?" on":""}" data-ctsort="${esc(key)}">${esc(label)}${ar}</button></th>`;
  };
  const cell=(v,f)=>{
    const raw=(v.f||{})[f.id];
    if(raw===""||raw==null)return `<span class="ct-dash">-</span>`;
    if(f.type==="select")return `<span class="ct-tag">${esc(raw)}</span>`;
    if(f.type==="date")return esc(fmtShort(String(raw)));
    if(f.type==="number"){const n=Number(raw);return Number.isNaN(n)?esc(raw):`<span class="ct-num">${n.toLocaleString("en-US")}</span>`}
    if(f.type==="url"){const s=String(raw);return /^https?:\/\//i.test(s)?`<a class="ct-tlink" href="${esc(s)}" target="_blank" rel="noopener" data-ctext="1">${esc(clip(s.replace(/^https?:\/\//i,""),28))}</a>`:esc(clip(s,28))}
    return esc(clip(String(raw),44));
  };
  const colsCount=2+cfg.fields.length;
  const rows=list.length?list.map(v=>`<tr class="${v.id===ctOpenId?"sel":""}" data-vid="${esc(v.id)}" tabindex="0">
    <td class="ct-td-t">${esc(v.title||"بدون عنوان")}</td>
    <td>${ctStBadge(v.status,cfg)}</td>
    ${cfg.fields.map(f=>`<td>${cell(v,f)}</td>`).join("")}
  </tr>`).join(""):`<tr><td colspan="${colsCount}" class="ct-tbl-empty">${videos.length?"مفيش فيديوهات تطابق الفلتر.":"لسه مفيش فيديوهات. دوس «فيديو جديد» عشان تبدأ."}</td></tr>`;
  return `<div class="ct-tbl-wrap"><table class="ct-tbl"><thead><tr>${th("title","العنوان")}${th("status","الحالة")}${cfg.fields.map(f=>th(f.id,f.label)).join("")}</tr></thead><tbody>${rows}</tbody></table></div>`;
}

function ctFindOpenTask(v,cfg){
  const verb=(cfg.taskVerbs||{})[v.status]||"";
  const kind=(cfg.taskKinds||{})[v.status]||"";
  return tasks.find(t=>t.status!=="done"&&t.videoId===v.id&&(t.videoStatus?t.videoStatus===v.status:((t.kind||"")===kind&&verb&&String(t.title||"").startsWith(verb+":"))));
}

function ctDetailHtml(v,cfg,isModal){
  if(v.tpl)return ctTplHtml(cfg,isModal);
  const d=ctVDraft&&ctVDraft.id===v.id?ctVDraft:{id:v.id,title:v.title||"",f:v.f||{}};
  const s=ctSDraft&&ctSDraft.id===v.id?ctSDraft:{id:v.id,blocks:[]};
  const verb=(cfg.taskVerbs||{})[v.status]||"";
  const openTask=verb?ctFindOpenTask(v,cfg):null;
  const inDay=!!(openTask&&inToday(openTask));
  const savedHtml=ctSaved==="saving"?"بيحفظ…":ctSaved==="err"?"ماتحفظش":`${ctIc("check")}اتحفظ`;
  const stObj=ctStObj(v.status,cfg);
  const lastSt=cfg.statuses[cfg.statuses.length-1];
  const selFs=cfg.fields.filter(f=>f.type==="select"), dateFs=cfg.fields.filter(f=>f.type==="date");
  const primaryIds=new Set([selFs[0]&&selFs[0].id,dateFs[0]&&dateFs[0].id].filter(Boolean));
  const viewFs=cfg.fields.filter(f=>f.type==="number"&&f.views);
  const hasVal=f=>{const x=(d.f||{})[f.id];return x!==undefined&&x!==null&&x!==""};
  const showViews=viewFs.length>0&&(viewFs.some(hasVal)||(lastSt&&v.status===lastSt.id)||ctExtra.has("@views"));
  const fieldRow=f=>{
    const val=(d.f||{})[f.id]??"";
    let inp="";
    if(f.type==="select"){
      inp=`<button type="button" id="ct-f-${esc(f.id)}" class="ct-sel${val?"":" ct-blank"}" data-ctselfield="${esc(f.id)}" aria-haspopup="menu" aria-expanded="false" aria-label="${esc(f.label)}">${val?`<span class="ct-tag">${esc(val)}</span>`:"فاضي"}${ctIc("down")}</button>`;
    }else if(f.type==="date"){
      inp=`<input id="ct-f-${esc(f.id)}" class="ct-in ct-date${val?"":" ct-blank"}" type="date" data-ctfield="${esc(f.id)}" value="${esc(val)}">`;
    }else if(f.type==="number"){
      inp=`<input id="ct-f-${esc(f.id)}" class="ct-in ct-num" type="number" inputmode="numeric" placeholder="فاضي" data-ctfield="${esc(f.id)}" value="${val===""?"":esc(val)}">`;
    }else if(f.type==="url"){
      const sv=String(val||"");
      inp=`<div class="ct-url-row"><input id="ct-f-${esc(f.id)}" class="ct-in ct-url" type="text" inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false" placeholder="فاضي" data-ctfield="${esc(f.id)}" value="${esc(sv)}">${/^https?:\/\//i.test(sv)?`<a class="ct-url-go" href="${esc(sv)}" target="_blank" rel="noopener" aria-label="افتح الرابط" title="افتح الرابط">${ctIc("link")}</a>`:""}</div>`;
    }else{
      inp=`<input id="ct-f-${esc(f.id)}" class="ct-in" type="text" placeholder="فاضي" data-ctfield="${esc(f.id)}" value="${esc(val)}">`;
    }
    return `<label class="ct-k" for="ct-f-${esc(f.id)}">${esc(f.label)}</label><div class="ct-v">${inp}</div>`;
  };
  // only what matters shows: status + the first select/date fields, filled fields, and fields the user added; the rest wait behind "+"
  const shownFs=cfg.fields.filter(f=>!f.views&&(primaryIds.has(f.id)||hasVal(f)||ctExtra.has(f.id)));
  const hiddenFs=cfg.fields.filter(f=>!f.views&&!primaryIds.has(f.id)&&!hasVal(f)&&!ctExtra.has(f.id));
  const viewsRow=showViews?`<span class="ct-k">المشاهدات</span><div class="ct-v ct-vrow">${viewFs.map(f=>`<label class="ct-vin"><span>${esc(f.label)}</span><input id="ct-f-${esc(f.id)}" class="ct-in ct-num" type="number" inputmode="numeric" placeholder="0" data-ctfield="${esc(f.id)}" value="${hasVal(f)?esc(d.f[f.id]):""}"></label>`).join("")}</div>`:"";
  const fieldsHtml=`<span class="ct-k" id="ct-status-lbl">الحالة</span>
    <div class="ct-v"><button type="button" class="ct-sel" data-ctselstatus="1" aria-haspopup="menu" aria-expanded="false" aria-label="الحالة: ${esc(stObj.name)}"><span class="ct-dot" style="--c:var(${ctStColor(v.status,cfg)})"></span>${esc(stObj.name)}${ctIc("down")}</button></div>`+
    shownFs.map(fieldRow).join("")+viewsRow;
  const addChips=hiddenFs.map(f=>`<button type="button" class="ct-chip" data-ctaddf="${esc(f.id)}">${ctIc("plus")}${esc(f.label)}</button>`).join("")+(viewFs.length&&!showViews?`<button type="button" class="ct-chip" data-ctaddf="@views">${ctIc("plus")}المشاهدات</button>`:"");
  // a page that already has headings has its structure: no template button. One template: one press applies it. Several: a menu.
  const hasHeads=s.blocks.some(b=>b.t==="h"||b.t==="h2");
  const tplChip=hasHeads?"":(cfg.templates.length>1
    ?`<button type="button" class="ct-chip" data-cttplmenu="1" aria-haspopup="menu" aria-expanded="false">${ctIc("plus")}قالب</button>`
    :`<button type="button" class="ct-chip" data-ctapply="${esc(cfg.templates[0].id)}">${ctIc("plus")}${esc(cfg.templates[0].name)}</button>`)
    +`<button type="button" class="ct-btn ct-icbtn" data-cttpledit="1" aria-label="تعديل القوالب" title="تعديل القوالب">${ctIc("pen")}</button>`;
  const addRow=`<div class="ct-addf" role="group" aria-label="حقول تانية">${addChips}${tplChip}</div>`;
  const scriptBody=vscriptsLoaded?ctBlocksEditorHtml(s.blocks):`<div class="ct-loading">بيحمّل السكريبت…</div>`;
    return `<div class="ct-detail" data-ctopen="${esc(v.id)}">
    <div class="ct-dtop">
      <button type="button" class="ct-btn ct-icbtn" data-ctclose="1" aria-label="إغلاق" title="إغلاق">${ctIc("x")}</button>
      <span class="ct-saved${ctSaved==="err"?" err":""}" id="ct-saved">${savedHtml}</span>
      <span class="ct-sp"></span>
      <button type="button" class="ct-btn ct-icbtn ct-modebtn" data-ctmode="1" aria-label="${isModal?"رجّعها للوحة الجنب":"كبّرها"}" title="${isModal?"رجّعها للوحة الجنب":"كبّرها"}">${ctIc(isModal?"shrink":"expand")}</button>
      <button type="button" class="ct-btn ct-icbtn ct-delbtn" data-ctdel="${esc(v.id)}" aria-label="امسح الفيديو" title="امسح الفيديو">${ctIc("trash")}</button>
    </div>
    <textarea id="ct-title" class="ct-dtitle" rows="1" maxlength="200" placeholder="عنوان الفيديو" aria-label="عنوان الفيديو">${esc(d.title||"")}</textarea>
    ${verb?`<div class="ct-today-row"><button type="button" class="ct-chip ct-today${inDay?" on":""}" data-cttoday="${esc(v.id)}" aria-pressed="${inDay}" title="${inDay?"دوس عشان تشيله من النهارده":"حطه في النهارده"}">${ctIc(inDay?"check":"task")}${inDay?"في النهارده":"حطه في النهارده"}: ${esc(verb)}</button></div>`:""}
    <div class="ct-fields">${fieldsHtml}</div>
    ${addRow}
    <div class="ct-script">${scriptBody}</div>
  </div>`;
}

function ctGrowAll(){
  document.querySelectorAll(".ct-dtitle").forEach(ta=>{
    ta.style.height="auto";
    ta.style.height=(ta.scrollHeight+2)+"px";
  });
}

function contentView(){
  document.body.classList.add("v-content");
  if(!videosLoaded)return `<div class="empty">بيحمّل المحتوى…</div>`;
  const cfg=ctCfg();
  if(ctFStatus&&!cfg.statuses.some(s=>s.id===ctFStatus))ctFStatus="";
  const selectFields=cfg.fields.filter(f=>f.type==="select");
  Object.keys(ctFFields).forEach(fid=>{if(!selectFields.some(f=>f.id===fid))delete ctFFields[fid]});
  const stLabel=ctFStatus?ctStObj(ctFStatus,cfg).name:"";
  const hasFilter=!!(ctFStatus||Object.values(ctFFields).some(Boolean));
  const openV=ctOpenId?ctOpenObj():null;
  if(ctOpenId&&!openV)ctOpenId="";
  const panelOpen=!!openV&&ctUsePanel();
  const chipsHtml=`<button type="button" class="ct-chip${ctFStatus?" on":""}" data-ctfstatus="1" aria-pressed="${!!ctFStatus}">${ctIc("filter")}${stLabel?esc(stLabel):"الحالة"}${ctIc("down")}</button>`+
    selectFields.map(f=>{
      const val=ctFFields[f.id]||"";
      return `<button type="button" class="ct-chip${val?" on":""}" data-ctffield="${esc(f.id)}" aria-pressed="${!!val}">${esc(val?f.label+": "+val:f.label)}${ctIc("down")}</button>`;
    }).join("")+
    (hasFilter?`<button type="button" class="ct-chip ct-clearf" data-ctclearf="1">مسح الفلتر</button>`:"");
  const headHtml=`<div class="ct-head">
    <div class="ct-views" role="group" aria-label="طريقة العرض">
      <button type="button" class="ct-vw${ctView==="board"?" on":""}" data-ctview="board" aria-pressed="${ctView==="board"}">${ctIc("board")}لوحة</button>
      <button type="button" class="ct-vw${ctView==="table"?" on":""}" data-ctview="table" aria-pressed="${ctView==="table"}">${ctIc("table")}جدول</button>
    </div>
    <div class="ct-tools">
      ${chipsHtml}
      <button type="button" class="ct-btn pri" data-ctnew="">${ctIc("plus")}فيديو جديد</button>
    </div>
  </div>`;
  const stageHtml=`<div class="ct-stage">${ctView==="table"?ctTableHtml(cfg):ctBoardHtml(cfg)}</div>`;
  const pw=ctPanelW();
  return `<div class="ct-shell${panelOpen?" has-panel":""}"${panelOpen&&pw?` style="--ct-panel-w:${pw}px"`:""}>
    <div class="ct-main">${headHtml}${stageHtml}</div>
    ${panelOpen?`<div class="ct-rz" id="ct-rz" role="separator" aria-orientation="vertical" aria-label="اسحب لتغيير عرض اللوحة" tabindex="0"></div><aside class="ct-panel" id="ct-panel" aria-label="تفاصيل الفيديو">${ctDetailHtml(openV,cfg,false)}</aside>`:""}
  </div>`;
}

function ctPaintOverlay(){
  const ov=document.getElementById("ct-ov");
  if(!ov)return;
  const openV=view==="content"&&ctOpenId?ctOpenObj():null;
  if(!openV||ctUsePanel()){ov.hidden=true;ov.innerHTML="";return}
  const cfg=ctCfg();
  ov.hidden=false;
  ov.innerHTML=`<div class="ct-modal${ctIsMobile()?" ct-full":""}" role="dialog" aria-modal="true" aria-label="${esc(openV.title||"تفاصيل الفيديو")}">${ctDetailHtml(openV,cfg,true)}</div>`;
  ctGrowAll();
}

function ctPaintDetail(){
  if(view!=="content"||!ctOpenId){ctPaintOverlay();return}
  const v=ctOpenObj();
  if(!v){ctClose(false);return}
  const cfg=ctCfg();
  if(ctUsePanel()){
    const p=document.getElementById("ct-panel");
    if(p){p.innerHTML=ctDetailHtml(v,cfg,false);ctGrowAll()}
    else render();
    ctPaintOverlay();
  }else{
    ctPaintOverlay();
  }
}

function ctAfter(){
  ctPaintOverlay();
  ctGrowAll();
}

function ctOpen(id){
  const v=videos.find(x=>x.id===id);
  if(!v)return;
  if(ctOpenId&&ctOpenId!==id)ctFlush();
  ctOpenId=id;
  ctCardMode="panel";
  ctExtra=new Set();ctTplDraft=null;
  ctSaved="saved";
  ctEnsureScripts();
  ctSyncVideoDraft(id);
  ctSyncScriptDraft(id);
  render();
}

function ctClose(flush=true){
  if(flush)ctFlush();
  ctOpenId="";ctCardMode="panel";ctExtra=new Set();ctVDraft=null;ctSDraft=null;ctDirtyV=false;ctDirtyS=false;ctTplDraft=null;ctDirtyT=false;ctSlashClose();
  const ov=document.getElementById("ct-ov");if(ov){ov.hidden=true;ov.innerHTML=""}
  if(view==="content")render();
}

// expanded window is temporary: outside click or Esc goes back to the side panel; the panel itself is closed by its own X
function ctCollapseOrClose(){
  if(innerWidth>=1280&&ctCardMode==="modal"){ctFlush();ctCardMode="panel";render();return}
  ctClose(true);
}

function ctPopClose(refocus){
  if(!ctPopEl)return;
  ctPopEl.remove();ctPopEl=null;
  if(ctPopAnchor){
    ctPopAnchor.setAttribute("aria-expanded","false");
    if(refocus&&document.contains(ctPopAnchor))ctPopAnchor.focus({preventScroll:true});
  }
  ctPopAnchor=null;
}
function ctPopOpen(anchor,html,label){
  ctPopClose(false);
  const el=document.createElement("div");
  el.className="ct-pop";el.dir="rtl";el.setAttribute("role","menu");
  if(label)el.setAttribute("aria-label",label);
  el.innerHTML=html;
  document.body.appendChild(el);
  ctPopEl=el;ctPopAnchor=anchor;
  if(anchor)anchor.setAttribute("aria-expanded","true");
  const r=anchor?anchor.getBoundingClientRect():{left:innerWidth/2,right:innerWidth/2,top:100,bottom:100};
  const w=el.offsetWidth,h=el.offsetHeight;
  let left=r.right-w;
  left=Math.max(8,Math.min(left,innerWidth-8-w));
  let top=r.bottom+6;
  if(top+h>innerHeight-8)top=Math.max(8,r.top-6-h);
  el.style.left=left+"px";el.style.top=top+"px";
  const f=el.querySelector("button,input");if(f)f.focus();
}

function ctNextOrderTop(statusId,excludeId){
  const colVs=videos.filter(v=>v.status===statusId&&v.id!==excludeId);
  if(!colVs.length)return 0;
  return Math.min(...colVs.map(ctOrd))-1000;
}

async function ctCreateVideo(statusId,tplId){
  const cfg=ctCfg();
  const st=statusId&&cfg.statuses.some(s=>s.id===statusId)?statusId:(ctFStatus||cfg.statuses[0].id);
  const id="v"+sid();
  const now=Date.now();
  const order=ctNextOrderTop(st);
  const vdoc={title:"فيديو جديد",status:st,order,f:{},createdAt:now,updatedAt:now};
  const tpl=tplId?cfg.templates.find(t=>t.id===tplId):null;
  const sdoc={blocks:tpl?ctFresh(tpl.blocks):[{id:ctBid(),t:"p",x:""}],at:now};
  ctEnsureScripts();
  videos.push({id,...vdoc});
  vscripts[id]=ctClone(sdoc);
  vscriptsLoaded=true;
  await ctWriteVideo(id,vdoc,true);
  await ctWriteScript(id,sdoc);
  ctOpen(id);
  const ti=document.getElementById("ct-title");
  if(ti){ti.focus();ti.select()}
}

async function ctMoveVideo(id,toStatus,customOrder){
  const v=videos.find(x=>x.id===id);
  if(!v)return;
  if(ctOpenId===id)ctFlushVideo();
  const order=typeof customOrder==="number"?customOrder:ctNextOrderTop(toStatus,id);
  const now=Date.now();
  v.status=toStatus;v.order=order;v.updatedAt=now;
  await ctWriteVideo(id,{status:toStatus,order,updatedAt:now},false);
  if(view==="content")render();
}

async function ctAddToToday(id){
  const v=videos.find(x=>x.id===id);
  if(!v)return;
  ctFlushVideo();
  const cfg=ctCfg();
  const verb=(cfg.taskVerbs||{})[v.status];
  if(!verb)return;
  const existing=ctFindOpenTask(v,cfg);
  if(existing){
    // same button, both ways: in today -> take it out; postponed or never planned -> put it back (no duplicate task)
    if(inToday(existing)){await write(existing.id,{planDate:""});toast("اتشال من النهارده")}
    else{await write(existing.id,{planDate:today()});toast("اتحط في النهارده")}
    if(view==="content")ctPaintDetail();
    return;
  }
  const kind=(cfg.taskKinds||{})[v.status]||"";
  const tid="t"+sid();
  const tdoc={
    title:`${verb}: ${v.title||"بدون عنوان"}`,
    area:"content",
    kind,
    pri:"blue",
    client:"",
    stage:"",
    due:"",
    notes:"",
    status:"open",
    planDate:today(),
    createdAt:Date.now(),
    doneAt:null,
    doneDate:null,
    videoId:v.id,
    videoStatus:v.status
  };
  const okWrite=await write(tid,tdoc,true);
  if(okWrite){toast("اتحط في النهارده");if(view==="content")ctPaintDetail()}
}

let ctAskBtns=[];
function ctAskClose(){
  const el=document.getElementById("ct-ask");
  if(el){el.hidden=true;el.innerHTML=""}
  ctAskBtns=[];
}
function ctAsk(msg,buttons){
  const el=document.getElementById("ct-ask");
  if(!el)return;
  const t=$("#toast");if(t)t.hidden=true;
  ctAskBtns=buttons||[];
  el.innerHTML=`<span class="ct-ask-msg">${esc(msg)}</span><span class="ct-ask-acts">${ctAskBtns.map((b,i)=>`<button type="button" class="ct-ask-btn${b.primary?" pri":""}" data-ctask="${i}">${esc(b.label)}</button>`).join("")}</span>`;
  el.hidden=false;
}

function ctOnTaskDone(t){
  if(!t||!t.videoId)return;
  const v=videos.find(x=>x.id===t.videoId);
  if(!v)return;
  const cfg=ctCfg();
  const idx=ctStIdx(v.status,cfg);
  if(idx<0||idx>=cfg.statuses.length-1)return;
  const next=cfg.statuses[idx+1];
  ctAsk(`خلصت «${clip(t.title||v.title||"",40)}». تنقل الفيديو لـ ${next.name}؟`,[
    {label:"نقل",primary:true,onClick:async()=>{await ctMoveVideo(v.id,next.id);toast(`اتنقل لـ ${next.name}`)}},
    {label:"لا",onClick:()=>{}}
  ]);
}

function ctFetchScriptOnce(id){return new Promise(res=>{
  let done=false,un=null,t=null;
  const fin=v=>{if(done)return;done=true;clearTimeout(t);try{if(un)un()}catch(_){}res(v)};
  t=setTimeout(()=>fin(undefined),4000);
  try{un=db.doc("videoscripts/"+id).onSnapshot(d=>fin(d&&d.exists?d.data():null),()=>fin(undefined));if(done&&un){try{un()}catch(_){}}}
  catch(_){fin(undefined)}
})}
async function ctDeleteVideo(id){
  const v=videos.find(x=>x.id===id);
  if(!v)return;
  if(ctOpenId===id)ctFlush();
  let sc=vscripts[id]?ctClone(vscripts[id]):null;
  if(!sc&&db){const got=await ctFetchScriptOnce(id);if(got===undefined){toast("السكريبت لسه بيتحمل، جرّب كمان لحظة");return}sc=got?ctClone(got):null}
  const item={...v,_script:sc};
  if(ctOpenId===id)ctClose(false);
  try{
    await toTrash("video",item);
    await videosCol.doc(id).delete();
    if(sc||vscriptsCol)await (vscriptsCol||db.collection("videoscripts")).doc(id).delete();
    videos=videos.filter(x=>x.id!==id);
    delete vscripts[id];
    render();
    toast("اتمسح",()=>{
      const tr=trash.filter(x=>x.kind==="video"&&x.oid===id).sort((a,b)=>b.deletedAt-a.deletedAt)[0];
      if(tr)restoreTrash(tr.id);
    });
  }catch(_){toast("ماتمسحش، جرّب تاني")}
}

async function ctRestoreVideo(x){
  const raw=x.data||{};
  const {_script,...vdata}=raw;
  if(videosCol)await videosCol.doc(x.oid).set(vdata);
  else if(db)await db.collection("videos").doc(x.oid).set(vdata);
  if(_script&&db){
    vscripts[x.oid]=ctClone(_script);
    await (vscriptsCol||db.collection("videoscripts")).doc(x.oid).set(_script);
  }
}

// Any full re-render (another setting saved, a snapshot arrives) keeps what the user is typing in: focus, caret and the panel's scroll
function ctSnapFocus(){
  const a=document.activeElement;
  if(!a||!a.closest||!a.closest(".ct-detail"))return null;
  if(a.id==="ct-blocks"){const p=ctSelPts(),b=p&&!p.multi&&ctEd().blocks[p.s.i];return b?{bk:b.id,pos:p.s.o}:null}
  if(a.id)return {id:a.id,s:typeof a.selectionStart==="number"?a.selectionStart:null,e:typeof a.selectionEnd==="number"?a.selectionEnd:null};
  return null;
}
{const _rn=render;render=function(){
  if(ctMute&&view==="content"&&ctOpenId===CT_TPL_ID)return;
  const f=view==="content"&&ctOpenId?ctSnapFocus():null;
  const pn=document.getElementById("ct-panel"),top=pn?pn.scrollTop:0;
  const r=_rn.apply(this,arguments);
  if(f){
    if(f.bk)ctFocusAt(f.bk,f.pos);
    else{const el=document.getElementById(f.id);if(el){el.focus({preventScroll:true});if(f.s!=null){try{el.setSelectionRange(f.s,f.e)}catch(_){}}}}
  }
  const pn2=document.getElementById("ct-panel");if(pn2&&top)pn2.scrollTop=top;
  return r;
}}

// Wrap goView to flush/close content card on leave
{const _g=goView;goView=function(k){
  if(view==="content"&&k!=="content"){ctPopClose(false);ctFlush();ctOpenId="";const ov=document.getElementById("ct-ov");if(ov){ov.hidden=true;ov.innerHTML=""}}
  return _g.apply(this,arguments);
}}

// ---------- Drag & drop on board (mouse + touch long-press + Esc cancel) ----------
function ctDragPlace(x,y){
  if(!ctd||!ctd.card)return;
  ctd.card.style.transform=`translate(${x-ctd.gx}px,${y-ctd.gy}px) rotate(-2.5deg)`;
}
function ctDragStart(){
  if(!ctd||ctd.on)return;
  ctd.on=true;
  const r=ctd.card.getBoundingClientRect();
  ctd.gx=ctd.x0-r.left;ctd.gy=ctd.y0-r.top;
  const slot=document.createElement("div");
  slot.className="ct-slot";slot.textContent="سيبه هنا";
  ctd.slot=slot;
  ctd.card.parentNode.insertBefore(slot,ctd.card);
  ctd.card.style.position="fixed";
  ctd.card.style.left="0";ctd.card.style.top="0";
  ctd.card.style.width=r.width+"px";
  ctd.card.classList.add("ct-lift");
  document.body.classList.add("ctdrag-on");
  try{navigator.vibrate&&navigator.vibrate(15)}catch(_){}
  ctDragPlace(ctd.x,ctd.y);
}
function ctDragEnd(save){
  const k=ctd;ctd=null;
  if(!k)return;
  clearTimeout(k.timer);
  if(!k.on)return;
  document.body.classList.remove("ctdrag-on");
  ctNoClick=Date.now();
  k.card.classList.remove("ct-lift");
  k.card.style.position="";k.card.style.left="";k.card.style.top="";k.card.style.width="";k.card.style.transform="";
  if(!save){
    if(k.slot)k.slot.remove();
    render();
    return;
  }
  const slot=k.slot;
  const targetCol=slot&&slot.closest(".ct-col");
  const newStatus=targetCol?targetCol.dataset.ctcol:k.fromStatus;
  let newOrder=null;
  if(targetCol&&slot){
    const listEl=targetCol.querySelector(".ct-col-list");
    const siblings=[...listEl.children].filter(el=>el===slot||(el.classList.contains("ct-card")&&el.dataset.vid!==k.id));
    const idx=siblings.indexOf(slot);
    const prevEl=idx>0?siblings[idx-1]:null;
    const nextEl=idx>=0&&idx<siblings.length-1?siblings[idx+1]:null;
    const prevV=prevEl&&prevEl.dataset&&prevEl.dataset.vid?videos.find(x=>x.id===prevEl.dataset.vid):null;
    const nextV=nextEl&&nextEl.dataset&&nextEl.dataset.vid?videos.find(x=>x.id===nextEl.dataset.vid):null;
    if(!prevV&&!nextV)newOrder=0;
    else if(!prevV)newOrder=ctOrd(nextV)-1000;
    else if(!nextV)newOrder=ctOrd(prevV)+1000;
    else newOrder=(ctOrd(prevV)+ctOrd(nextV))/2;
  }
  if(slot)slot.remove();
  const v=videos.find(x=>x.id===k.id);
  if(!v){render();return}
  const changed=newStatus!==k.fromStatus||(newOrder!==null&&newOrder!==ctOrd(v));
  if(changed){ctMoveVideo(k.id,newStatus,newOrder!==null?newOrder:ctNextOrderTop(newStatus,k.id))}
  else render();
}

document.addEventListener("pointerdown",e=>{
  if(view!=="content"||e.button!==0)return;
  const c=e.target.closest&&e.target.closest(".ct-card[data-ctdrag]");
  if(!c||e.target.closest("button,input,select,textarea,a"))return;
  const colEl=c.closest(".ct-col");if(!colEl)return;
  ctd={id:c.dataset.vid,card:c,fromStatus:colEl.dataset.ctcol,x0:e.clientX,y0:e.clientY,x:e.clientX,y:e.clientY,on:false,touch:e.pointerType!=="mouse",slot:null};
  if(ctd.touch)ctd.timer=setTimeout(()=>{if(ctd&&!ctd.on)ctDragStart()},380);
});
document.addEventListener("pointermove",e=>{
  if(!ctd)return;
  ctd.x=e.clientX;ctd.y=e.clientY;
  const far=Math.hypot(e.clientX-ctd.x0,e.clientY-ctd.y0);
  if(!ctd.on){
    if(ctd.touch){if(far>8){clearTimeout(ctd.timer);ctd=null}return}
    if(far<6)return;
    ctDragStart();
  }
  e.preventDefault();
  ctDragPlace(e.clientX,e.clientY);
  const hit=document.elementFromPoint(e.clientX,e.clientY);
  const colEl=hit&&hit.closest(".ct-col");
  if(colEl&&ctd.slot){
    const listEl=colEl.querySelector(".ct-col-list");
    if(listEl){
      const emptyEl=listEl.querySelector(".ct-empty");
      if(emptyEl)emptyEl.style.display="none";
      const cards=[...listEl.querySelectorAll(".ct-card:not(.ct-lift)")];
      let before=null;
      for(const cd of cards){
        const r=cd.getBoundingClientRect();
        if(e.clientY<r.top+r.height/2){before=cd;break}
      }
      if(before)listEl.insertBefore(ctd.slot,before);
      else listEl.appendChild(ctd.slot);
    }
  }
},{passive:false});
document.addEventListener("pointerup",()=>ctDragEnd(true));
document.addEventListener("pointercancel",()=>ctDragEnd(false));
document.addEventListener("touchmove",e=>{if(ctd&&ctd.on)e.preventDefault()},{passive:false});
document.addEventListener("click",e=>{
  if(Date.now()-ctNoClick<350&&e.target.closest&&e.target.closest(".ct-board")){e.stopPropagation();e.preventDefault()}
},true);

// ---------- Event delegation for Content UI ----------
document.addEventListener("click",async e=>{
  const t=e.target;
  // Persistent ctAsk buttons (active on any view)
  const ab=t.closest&&t.closest("[data-ctask]");
  if(ab){
    const fn=(ctAskBtns[+ab.dataset.ctask]||{}).onClick;
    ctAskClose();
    if(fn)await fn();
    return;
  }
  // Close popover if clicking outside
  if(ctPopEl&&!ctPopEl.contains(t)&&!(ctPopAnchor&&ctPopAnchor.contains(t))){ctPopClose(false)}

  if(view!=="content")return;

  // Popover actions
  // the app's own menus for status and select fields (same look everywhere, arrow next to the text)
  const selSt=t.closest("[data-ctselstatus]");
  if(selSt&&ctOpenId){
    const v=videos.find(x=>x.id===ctOpenId),cfg=ctCfg();
    if(!v)return;
    const html=cfg.statuses.map(s=>`<button type="button" class="ct-mi ct-mi-btn" role="menuitemradio" aria-checked="${v.status===s.id}" data-ctmoveto="${esc(v.id)}|${esc(s.id)}"><span class="ct-dot" style="--c:var(${ctStColor(s.id,cfg)})"></span><span>${esc(s.name)}</span>${v.status===s.id?`<span class="ct-ck">${ctIc("check")}</span>`:""}</button>`).join("");
    ctPopOpen(selSt,html,"الحالة");return;
  }
  const selF=t.closest("[data-ctselfield]");
  if(selF&&ctOpenId){
    const fid=selF.dataset.ctselfield,cfg=ctCfg(),f=cfg.fields.find(x=>x.id===fid);
    if(!f)return;
    const cur=String(((ctVDraft&&ctVDraft.f)||{})[fid]||"");
    const opts=[...(f.options||[])];
    if(cur&&!opts.includes(cur))opts.push(cur);
    const html=[""].concat(opts).map(o=>`<button type="button" class="ct-mi ct-mi-btn" role="menuitemradio" aria-checked="${cur===o}" data-ctsetfield="${esc(fid)}|${esc(o)}"><span>${o?esc(o):"فاضي"}</span>${cur===o?`<span class="ct-ck">${ctIc("check")}</span>`:""}</button>`).join("");
    ctPopOpen(selF,html,f.label);return;
  }
  const sfPick=t.closest("[data-ctsetfield]");
  if(sfPick){
    const s=sfPick.dataset.ctsetfield,i=s.indexOf("|"),fid=s.slice(0,i),val=s.slice(i+1);
    ctPopClose(false);
    if(!ctVDraft)return;
    ctVDraft.f[fid]=val;
    ctSaveVideo(true);
    ctPaintDetail();return;
  }
  const addF=t.closest("[data-ctaddf]");
  if(addF&&ctOpenId){
    ctFlushVideo();
    const k=addF.dataset.ctaddf;
    ctExtra.add(k);
    ctPaintDetail();
    const el=k==="@views"?document.querySelector(".ct-vrow input"):document.getElementById("ct-f-"+k);
    if(el)el.focus();
    return;
  }
  const mvDo=t.closest("[data-ctmoveto]");
  if(mvDo){
    const i=mvDo.dataset.ctmoveto.indexOf("|");
    const vid=mvDo.dataset.ctmoveto.slice(0,i),toSt=mvDo.dataset.ctmoveto.slice(i+1);
    ctPopClose(false);
    await ctMoveVideo(vid,toSt);
    return;
  }
  const fsPick=t.closest("[data-ctfset]");
  if(fsPick){ctFStatus=fsPick.dataset.ctfset;ctPopClose(false);render();return}
  const ffPick=t.closest("[data-ctffset]");
  if(ffPick){
    const i=ffPick.dataset.ctffset.indexOf("|");
    const fid=ffPick.dataset.ctffset.slice(0,i),val=ffPick.dataset.ctffset.slice(i+1);
    if(val)ctFFields[fid]=val;else delete ctFFields[fid];
    ctPopClose(false);render();return;
  }

  // View toggle (board / table)
  const vw=t.closest("[data-ctview]");
  if(vw){ctView=vw.dataset.ctview==="table"?"table":"board";try{localStorage.setItem("ctView",ctView)}catch(_){}render();return}

  // Filter chips
  const fsBtn=t.closest("[data-ctfstatus]");
  if(fsBtn){
    const cfg=ctCfg();
    const html=`<button type="button" class="ct-mi ct-mi-btn" role="menuitemradio" aria-checked="${!ctFStatus}" data-ctfset=""><span>الكل</span>${!ctFStatus?`<span class="ct-ck">${ctIc("check")}</span>`:""}</button>`+
      cfg.statuses.map(s=>`<button type="button" class="ct-mi ct-mi-btn" role="menuitemradio" aria-checked="${ctFStatus===s.id}" data-ctfset="${esc(s.id)}"><span class="ct-dot" style="--c:var(${ctStColor(s.id,cfg)})"></span><span>${esc(s.name)}</span>${ctFStatus===s.id?`<span class="ct-ck">${ctIc("check")}</span>`:""}</button>`).join("");
    ctPopOpen(fsBtn,html,"فلتر الحالة");return;
  }
  const ffBtn=t.closest("[data-ctffield]");
  if(ffBtn){
    const cfg=ctCfg(),fid=ffBtn.dataset.ctffield,f=cfg.fields.find(x=>x.id===fid);
    if(!f)return;
    const cur=ctFFields[fid]||"";
    const opts=[...(f.options||[])];
    videos.forEach(v=>{const val=(v.f||{})[fid];if(val&&!opts.includes(val))opts.push(val)});
    const html=`<button type="button" class="ct-mi ct-mi-btn" role="menuitemradio" aria-checked="${!cur}" data-ctffset="${esc(fid)}|"><span>الكل</span>${!cur?`<span class="ct-ck">${ctIc("check")}</span>`:""}</button>`+
      opts.map(o=>`<button type="button" class="ct-mi ct-mi-btn" role="menuitemradio" aria-checked="${cur===o}" data-ctffset="${esc(fid)}|${esc(o)}"><span>${esc(o)}</span>${cur===o?`<span class="ct-ck">${ctIc("check")}</span>`:""}</button>`).join("");
    ctPopOpen(ffBtn,html,"فلتر "+f.label);return;
  }
  if(t.closest("[data-ctclearf]")){ctFStatus="";ctFFields={};render();return}

  // New video popover
  const nw=t.closest("[data-ctnew]");
  if(nw){
    await ctCreateVideo(nw.dataset.ctnew||"");
    return;
  }

  // Move menu («انقل إلى»)
  const mv=t.closest("[data-ctmove]");
  if(mv){
    e.stopPropagation();
    const vid=mv.dataset.ctmove,v=videos.find(x=>x.id===vid),cfg=ctCfg();
    if(!v)return;
    const html=cfg.statuses.map(s=>`<button type="button" class="ct-mi ct-mi-btn" role="menuitemradio" aria-checked="${v.status===s.id}" data-ctmoveto="${esc(vid)}|${esc(s.id)}"><span class="ct-dot" style="--c:var(${ctStColor(s.id,cfg)})"></span><span>${esc(s.name)}</span>${v.status===s.id?`<span class="ct-ck">${ctIc("check")}</span>`:""}</button>`).join("");
    ctPopOpen(mv,html,"انقل إلى");return;
  }

  // Show more in column
  const mr=t.closest("[data-ctmore]");
  if(mr){ctColMore.add(mr.dataset.ctmore);render();return}

  // Table sort
  const sr=t.closest("[data-ctsort]");
  if(sr){
    const k=sr.dataset.ctsort;
    if(ctSort.key===k)ctSort.dir=-ctSort.dir;else ctSort={key:k,dir:1};
    render();return;
  }

  // Detail actions
  if(t.closest("[data-ctclose]")){ctClose(true);return}
  if(t.id==="ct-ov"){ctCollapseOrClose();return}
  if(t.closest("[data-ctmode]")){
    ctFlush();
    ctCardMode=ctCardMode==="modal"?"panel":"modal";
    render();return;
  }
  const td=t.closest("[data-cttoday]");
  if(td){await ctAddToToday(td.dataset.cttoday);return}
  const dl=t.closest("[data-ctdel]");
  if(dl){await ctDeleteVideo(dl.dataset.ctdel);return}

  // Script blocks
  const gp=t.closest("[data-ctgrip]");
  if(gp){if(Date.now()-ctGripAt<350)return;ctBlockMenu(gp,gp.dataset.ctgrip);return}
  const cbx=t.closest("[data-ctcb]");
  if(cbx){const ed=ctEd(),b=ed&&ed.blocks.find(x=>x.id===cbx.dataset.ctcb);if(b){b.d=!b.d;ctChanged(true);ctRenderBlocks(null)}return}
  if(t.closest("[data-ctbkadd]")){
    const ed=ctEd();
    if(ed){
      const last=ed.blocks[ed.blocks.length-1];
      if(last&&last.t==="p"&&!last.x)ctFocusAt(last.id,0);
      else{const nb={id:ctBid(),t:"p",x:""};ed.blocks.push(nb);ctChanged(false);ctRenderBlocks(nb.id,0)}
    }
    return;
  }
  const sl=t.closest("[data-ctslash]");
  if(sl){ctSlashPick(sl.dataset.ctslash);return}
  const cv=t.closest("[data-ctconv]");
  if(cv){const [id,k]=cv.dataset.ctconv.split("|");ctPopClose(false);ctBlockConvert(id,k);return}
  const cc=t.closest("[data-ctcolor]");
  if(cc){const [id,c]=cc.dataset.ctcolor.split("|");ctPopClose(false);const ed=ctEd(),b=ed&&ed.blocks.find(x=>x.id===id);if(b){if(c)b.c=c;else delete b.c;ctChanged(false);ctRenderBlocks(null)}return}
  const du=t.closest("[data-ctdup]");
  if(du){ctPopClose(false);const ed=ctEd();if(ed){const i=ed.blocks.findIndex(x=>x.id===du.dataset.ctdup);if(i>=0){const nb={...ctClone(ed.blocks[i]),id:ctBid()};ed.blocks.splice(i+1,0,nb);ctChanged(false);ctRenderBlocks(nb.id)}}return}
  const bd=t.closest("[data-ctbkdel]");
  if(bd){ctPopClose(false);ctBlockDelete(bd.dataset.ctbkdel);return}

  // Templates: the menu lists them, picking one adds its blocks at the end of the page (nothing is removed)
  const tm=t.closest("[data-cttplmenu]");
  if(tm){
    const cfg=ctCfg();
    const heads=x=>x.blocks.filter(b=>b.t==="h"||b.t==="h2").map(b=>b.x).filter(Boolean).join("، ")||"من غير عناوين";
    const html=cfg.templates.map(x=>`<button type="button" class="ct-opt" role="menuitem" data-ctapply="${esc(x.id)}"><b>${esc(x.name)}</b><small>${esc(heads(x))}</small></button>`).join("")+
      `<div class="ct-sep"></div><button type="button" class="ct-mi ct-mi-btn" role="menuitem" data-cttpledit="1"><span>تعديل القوالب</span></button>`;
    ctPopOpen(tm,html,"ضيف قالب");return;
  }
  const ap=t.closest("[data-ctapply]");
  if(ap){
    ctPopClose(false);
    const ed=ctEd(),tpl=ctCfg().templates.find(x=>x.id===ap.dataset.ctapply);
    if(ed&&tpl&&ctOpenId!==CT_TPL_ID&&!ed.blocks.some(b=>b.t==="h"||b.t==="h2")){
      const snap=ctClone(ed.blocks),add=ctFresh(tpl.blocks);
      const only=ed.blocks.length===1&&ed.blocks[0].t==="p"&&!ed.blocks[0].x;
      if(only)ed.blocks.splice(0,1);
      ed.blocks.push(...add);
      ctChanged(true);
      ctPaintDetail();
      const f=add.find(b=>(b.t==="p"||b.t==="li"||b.t==="td")&&!b.x)||add[0];
      ctFocusAt(f.id,0);
      toast("اتطبّق القالب",()=>{
        const e2=ctEd();if(!e2||ctOpenId===CT_TPL_ID)return;
        ctSDraft.blocks=snap;ctChanged(true);ctPaintDetail();
      });
    }
    return;
  }
  if(t.closest("[data-cttpledit]")){ctPopClose(false);ctOpenTpl();return}
  const tp=t.closest("[data-cttpl]");
  if(tp){ctFlushTpl();ctSyncTplDraft(tp.dataset.cttpl);ctPaintDetail();return}
  if(t.closest("[data-cttpladd]")){
    await ctTplCommit((list,def)=>{const nt={id:"t"+sid(),name:"قالب جديد",blocks:[{id:ctBid(),t:"p",x:""}]};list.push(nt);return {templates:list,def,sel:nt.id}});
    const ti=document.getElementById("ct-tplname");if(ti){ti.focus();ti.select()}
    return;
  }
  if(t.closest("[data-cttplcopy]")){
    await ctTplCommit((list,def)=>{const src=list.find(x=>x.id===ctTplSel);if(!src)return null;const nt={id:"t"+sid(),name:src.name+" (نسخة)",blocks:ctFresh(src.blocks)};list.push(nt);return {templates:list,def,sel:nt.id}});
    return;
  }
  if(t.closest("[data-cttpldel]")){
    const before=ctCfg();
    if(before.templates.length<2)return;
    await ctTplCommit((list,def)=>{
      const i=list.findIndex(x=>x.id===ctTplSel);if(i<0)return null;
      const gone=list.splice(i,1)[0];
      const nd=def===gone.id?list[0].id:def;
      return {templates:list,def:nd,sel:nd};
    });
    toast("اتمسح القالب. الفيديوهات اللي ضفته فيها زي ما هي",async()=>{await ctSaveConfig(before);ctSyncTplDraft(ctTplSel);ctPaintDetail()});
    return;
  }

  // Open card from board card or table row
  if(t.closest("[data-ctext]"))return;
  const openEl=t.closest(".ct-card[data-vid],.ct-tbl tr[data-vid]");
  if(openEl&&!t.closest("button,a,input,select,textarea")){ctOpen(openEl.dataset.vid);return}
});

document.addEventListener("input",e=>{
  if(view!=="content")return;
  const el=e.target;
  if(el.id==="ct-title"&&ctVDraft){
    if(/[\r\n]/.test(el.value)){const p=el.selectionStart;el.value=el.value.replace(/[\r\n]+/g," ");try{el.setSelectionRange(p,p)}catch(_){}}
    ctVDraft.title=el.value;
    el.style.height="auto";el.style.height=el.scrollHeight+"px";
    ctSaveVideo(false);return;
  }
  if(el.dataset&&el.dataset.ctfield&&ctVDraft){
    const fid=el.dataset.ctfield;
    const cfg=ctCfg(),f=cfg.fields.find(x=>x.id===fid);
    if(f&&f.type==="number")ctVDraft.f[fid]=el.value===""?"":Number(el.value);
    else ctVDraft.f[fid]=el.value;
    if(el.classList.contains("ct-date"))el.classList.toggle("ct-blank",!el.value);
    ctSaveVideo(false);return;
  }
  if(el.id==="ct-blocks"){ctOnInput();return}
  if(el.id==="ct-tplname"&&ctTplDraft){ctTplDraft.name=el.value;ctSaveTpl(false);return}
});

document.addEventListener("change",async e=>{
  if(view!=="content")return;
  const el=e.target;
  if(el.id==="ct-status-sel"&&ctOpenId){
    await ctMoveVideo(ctOpenId,el.value);
    return;
  }
  if(el.dataset&&el.dataset.ctfield&&ctVDraft){
    const fid=el.dataset.ctfield,cfg=ctCfg(),f=cfg.fields.find(x=>x.id===fid);
    if(f&&f.type==="number")ctVDraft.f[fid]=el.value===""?"":Number(el.value);
    else ctVDraft.f[fid]=el.value;
    ctSaveVideo(true);
    if(f&&f.type==="url")ctPaintDetail();
    return;
  }
});

document.addEventListener("focusout",e=>{
  if(view!=="content")return;
  const el=e.target;
  if(!el||!el.closest||!el.closest(".ct-detail"))return;
  if(el.id==="ct-title"||(el.dataset&&el.dataset.ctfield))ctFlushVideo();
  else if(el.id==="ct-blocks"){ctSlashClose();ctFlushScript();ctFlushTpl()}
  else if(el.id==="ct-tplname")ctFlushTpl();
});

document.addEventListener("keydown",e=>{
  if(e.key==="Escape"){
    if(ctd&&ctd.on){e.preventDefault();e.stopImmediatePropagation();ctDragEnd(false);return}
    if(ctGd&&ctGd.on){e.preventDefault();e.stopImmediatePropagation();ctGripEnd(false);return}
    if(ctSlash){e.preventDefault();e.stopImmediatePropagation();ctSlashClose();return}
    if(ctPopEl){e.preventDefault();e.stopImmediatePropagation();ctPopClose(true);return}
    if(view==="content"&&ctOpenId&&$("#overlay").hidden){e.preventDefault();e.stopImmediatePropagation();ctCollapseOrClose();return}
  }
  if(view!=="content")return;
  if(e.target&&e.target.id==="ct-title"&&e.key==="Enter"){e.preventDefault();ctFlushVideo();e.target.blur();return}
  if(e.target&&e.target.id==="ct-tplname"&&e.key==="Enter"){e.preventDefault();ctFlushTpl();e.target.blur();return}
  if(e.target&&e.target.id==="ct-blocks"){ctBlockKey(e);return}
  if((e.key==="Enter"||e.key===" ")&&e.target&&e.target.dataset&&e.target.dataset.ctgrip){e.preventDefault();ctBlockMenu(e.target,e.target.dataset.ctgrip);return}
  if((e.key==="Enter"||e.key===" ")&&e.target&&(e.target.matches(".ct-card[data-vid]")||e.target.matches(".ct-tbl tr[data-vid]"))){
    e.preventDefault();ctOpen(e.target.dataset.vid);return;
  }
},true);

// click on empty space outside the side panel closes it. It must be a real click: pressed AND released on empty space,
// barely moved, no text selected. A drag (resize near-miss, text selection that ends outside) never closes it.
const CT_KEEP=".ct-panel,.ct-rz,.ct-pop,.ct-card,.ct-tbl tr,button,a,input,textarea,select,[contenteditable]";
let ctDown={ok:false,x:0,y:0};
const ctEmptyOutside=t=>!!(t&&t.closest&&document.contains(t)&&t.closest(".ct-shell")&&!t.closest(CT_KEEP));
document.addEventListener("pointerdown",e=>{
  ctDown={ok:e.button===0&&e.isPrimary!==false&&ctEmptyOutside(e.target),x:e.clientX,y:e.clientY};
},true);
document.addEventListener("click",e=>{
  const d=ctDown;ctDown={ok:false,x:0,y:0};
  if(view!=="content"||!ctOpenId||!ctUsePanel()||ctPopEl||Date.now()-ctNoClick<350)return;
  if(!d.ok||!ctEmptyOutside(e.target))return;
  if(Math.hypot(e.clientX-d.x,e.clientY-d.y)>5)return;
  const sel=window.getSelection&&window.getSelection();
  if(sel&&!sel.isCollapsed)return;
  ctClose(true);
},true);

// drag the panel edge to resize it
(function(){
  let rz=null;
  const setW=(w,save)=>{
    const sh=document.querySelector(".ct-shell");if(!sh)return;
    w=Math.round(Math.max(320,Math.min(ctPanelMax(),w)));
    sh.style.setProperty("--ct-panel-w",w+"px");
    if(save){try{localStorage.setItem("ctPanelW",String(w))}catch(_){}}
  };
  document.addEventListener("pointerdown",e=>{
    const h=e.target&&e.target.closest&&e.target.closest("#ct-rz");
    const p=document.getElementById("ct-panel");
    if(!h||!p)return;
    e.preventDefault();
    const pr=p.getBoundingClientRect(),hr=h.getBoundingClientRect();
    rz={h,panelLeftOfHandle:pr.left<hr.left,x0:e.clientX,w0:pr.width};
    try{h.setPointerCapture(e.pointerId)}catch(_){}
    h.classList.add("on");document.body.classList.add("ct-resizing");
  });
  document.addEventListener("pointermove",e=>{
    if(!rz)return;
    setW(rz.w0+(rz.panelLeftOfHandle?e.clientX-rz.x0:rz.x0-e.clientX),false);
  });
  const end=e=>{
    if(!rz)return;
    const p=document.getElementById("ct-panel");
    if(p)setW(p.getBoundingClientRect().width,true);
    rz.h.classList.remove("on");document.body.classList.remove("ct-resizing");
    rz=null;
  };
  document.addEventListener("pointerup",end);
  document.addEventListener("pointercancel",end);
  document.addEventListener("keydown",e=>{
    if(!e.target||e.target.id!=="ct-rz")return;
    if(e.key!=="ArrowLeft"&&e.key!=="ArrowRight")return;
    e.preventDefault();
    const p=document.getElementById("ct-panel");if(!p)return;
    const h=e.target.getBoundingClientRect(),pr=p.getBoundingClientRect();
    const grow=(pr.left<h.left)===(e.key==="ArrowRight")?1:-1;
    setW(pr.width+grow*24,true);
  });
})();

addEventListener("resize",()=>{
  if(ctPopEl)ctPopClose(false);
  if(view==="content"&&ctOpenId&&!ctd)render();
});

function openCrumb(c){const id=c.dataset.crumb;if(!id||!tasks.some(x=>x.id===id))return;
  try{edFlush()}catch(_){}
  if(editing)closeEditor();
  goView("project:"+id)}
document.addEventListener("click",e=>{const c=e.target.closest("[data-crumb]");if(!c)return;e.preventDefault();e.stopPropagation();openCrumb(c)},true);
document.addEventListener("keydown",e=>{if(e.key!=="Enter"&&e.key!==" ")return;const c=e.target.closest&&e.target.closest("[data-crumb]");if(!c)return;e.preventDefault();e.stopPropagation();openCrumb(c)},true);
