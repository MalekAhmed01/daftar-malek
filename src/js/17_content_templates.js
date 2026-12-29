/* ===== Templates: pages of blocks that new videos copy; editing one never changes old videos ===== */
function ctSyncTplDraft(id){
  const cfg=ctCfg();
  const t=cfg.templates.find(x=>x.id===id)||cfg.templates.find(x=>x.id===cfg.defaultTemplate)||cfg.templates[0];
  ctTplSel=t.id;
  ctTplDraft={id:t.id,name:t.name,blocks:ctClone(t.blocks)};
  ctDirtyT=false;
}
function ctOpenTpl(id){
  if(!ctCfgReady){toast("لم يكتمل تحميل القوالب. حاول بعد لحظة");return}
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
    ctTplT=null;ctSince.t=0;
    if(!ctTplDraft||!ctDirtyT)return;
    ctDirtyT=false;
    const cfg=ctCfg(),d=ctTplDraft;
    const templates=cfg.templates.map(t=>t.id===d.id?{id:d.id,name:(d.name||"").trim()||"قالب",blocks:ctNormBlocks(ctClone(d.blocks))}:t);
    ctSaveConfig({...cfg,templates}).then(ok=>ctSetSaved(ok?"saved":"err"));
  };
  if(now)go();else ctTplT=setTimeout(go,ctWait("t"));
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
  const savedHtml=ctSavedHtml();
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

// the board or the table keeps its sideways place through a repaint
function ctSideways(){
  const q="#ct-board,.ct-tbl-wrap",e=document.querySelector(q),x=e?e.scrollLeft:0;
  return()=>{const n=x&&document.querySelector(q);if(n&&n.className===e.className)n.scrollLeft=x};
}
function ctSmartRepaint(stageOnly){
  const ae=focusEl();
  const inDetail=ae&&ae.closest&&ae.closest(".ct-detail");
  if((stageOnly||inDetail)&&ctOpenId){
    const stage=document.querySelector(".ct-stage");
    /* the stage comes from contentView, so the archive list and «تحديد» stay as they are */
    if(stage){const back=ctSideways(),t=document.createElement("div");t.innerHTML=contentView();
      const s=t.querySelector(".ct-stage");if(s){stage.innerHTML=s.innerHTML;back()}}
    return;
  }
  render();
}

/* 24 Dec: an open card may be older than what is stored (another device). A draft remembers what it was made from (base), writes only
   what changed against it, and takes in the rest; the script's lines are merged by id (docPatch «rows»). */
function ctSyncVideoDraft(id){
  const v=videos.find(x=>x.id===id);
  if(!v){ctVDraft=null;return}
  ctVDraft={id:v.id,title:v.title||"",f:ctClone(v.f||{}),base:{title:v.title||"",f:ctClone(v.f||{})}};
  ctDirtyV=false;
}
// what another device changed, taken into the open card; what was typed here and not yet written stays
function ctRefreshVideoDraft(){
  const d=ctVDraft,v=d&&videos.find(x=>x.id===d.id);
  if(!v||!d.base)return false;
  let changed=false;
  const title=v.title||"";
  if(title!==d.base.title){if(d.title===d.base.title){d.title=title;changed=true}d.base.title=title}
  const vf=v.f||{};
  for(const k of new Set([...Object.keys(vf),...Object.keys(d.base.f)])){
    if(JSON.stringify(vf[k])===JSON.stringify(d.base.f[k]))continue;
    if(JSON.stringify(d.f[k])===JSON.stringify(d.base.f[k])){if(vf[k]===undefined)delete d.f[k];else d.f[k]=vf[k];changed=true}
    if(vf[k]===undefined)delete d.base.f[k];else d.base.f[k]=ctClone(vf[k]);
  }
  return changed;
}
// a card with the focus inside is not rebuilt: the other fields get their new values in place
function ctFillDraft(){
  const put=(id,val)=>{const el=document.getElementById(id);if(el&&el!==document.activeElement&&"value" in el&&el.value!==String(val))el.value=val};
  put("ct-title",ctVDraft.title);
  document.querySelectorAll(".ct-detail [data-ctfield]").forEach(el=>put(el.id,ctVDraft.f[el.dataset.ctfield]??""));
  /* the status and what hangs on it are buttons: made again, unless the focus or an open menu is on them */
  const det=document.querySelector(".ct-detail[data-ctopen]"),v=det&&videos.find(x=>x.id===det.dataset.ctopen);
  if(v&&!ctPopEl){
    const t=document.createElement("div");t.innerHTML=ctDetailHtml(v,ctCfg(),false);
    for(const s of [".ct-notice",".ct-today-row",".ct-fields"]){
      const cur=det.querySelector(s),next=t.querySelector(s);
      if(cur&&cur.contains(document.activeElement))continue;
      if(cur&&next)cur.replaceWith(next);else if(cur)cur.remove();else if(next)det.querySelector(".ct-dtitle")[s===".ct-notice"?"before":"after"](next);
    }
  }
  ctGrowAll();
}
// lines can be merged by id: every line has its own, and it is text (an imported number id is written whole once)
const ctStored=s=>!!s&&Array.isArray(s.blocks)&&s.blocks.every(b=>b&&b.id&&typeof b.id==="string")&&new Set(s.blocks.map(b=>b.id)).size===s.blocks.length;
function ctSyncScriptDraft(id){
  const cfg=ctCfg();
  const s=vscripts[id];
  ctSDraft={id,blocks:ctBlocksOf(s,cfg),base:ctStored(s)?ctNormBlocks(s.blocks):s?null:[]};   // null: an older shape, written whole once
  if(!ctSDraft.blocks.length)ctSDraft.blocks.push({id:ctBid(),t:"p",x:""});
  ctDirtyS=false;
}
// the stored script changed under an open, saved card: show it, with the caret where it was
function ctResyncScript(){
  const d=ctSDraft;
  if(!d||d.id!==ctOpenId||ctDirtyS||!vscriptsLoaded)return;
  const s=vscripts[d.id];
  if(!ctStored(s))return;
  const stored=ctNormBlocks(s.blocks),same=JSON.stringify(stored)===JSON.stringify(ctNormBlocks(d.blocks));
  d.base=stored;
  if(same||!stored.length)return;
  const inBox=document.activeElement&&document.activeElement.id==="ct-blocks",p=inBox?ctSelPts():null,b=p&&d.blocks[p.s.i];
  d.blocks=ctClone(stored);
  ctH=null;ctHInit(d.blocks);   // Ctrl+Z from here: an older step would take the other device's lines out again
  if(!document.getElementById("ct-blocks"))return;
  ctRenderBlocks(null);
  if(b&&stored.some(x=>x.id===b.id))ctFocusAt(b.id,p.s.o);
}
// the changes that turn the lines «base» into «now», for docPatch «rows»: removed, then added or moved (at its place), then edited
function ctRowChanges(base,now){
  const a=ctNormBlocks(base),b=ctNormBlocks(now),old=new Map(a.map((x,i)=>[x.id,{x,i}]));
  /* lines that did not move: the longest run that kept its order */
  const seq=b.filter(x=>old.has(x.id)),len=[],prev=[];let end=-1;
  seq.forEach((x,i)=>{len[i]=1;prev[i]=-1;
    for(let j=0;j<i;j++)if(old.get(seq[j].id).i<old.get(x.id).i&&len[j]+1>len[i]){len[i]=len[j]+1;prev[i]=j}
    if(end<0||len[i]>len[end])end=i});
  const stay=new Set();for(let i=end;i>=0;i=prev[i])stay.add(seq[i].id);
  const now_=new Set(b.map(x=>x.id)),dels=a.filter(x=>!now_.has(x.id)).map(x=>({id:x.id,_del:true})),rest=[];
  /* only the fields this page changed. New words in a line that another device removed meanwhile are not dropped: the line comes back (_back) */
  const edit=(x,was,_after)=>{const o={id:x.id};for(const k of ["t","x","c","d"])if((x[k]||"")!==(was[k]||""))o[k]=k==="d"?!!x[k]:x[k]||"";
    if(o.x){const {id,x:_,...f}=x;o._back=f;o._after=_after}return o};
  b.forEach((x,i)=>{
    const was=old.get(x.id),_after=i?b[i-1].id:"";   // beside the same line, wherever that line is in the stored script
    if(!was)rest.push({...x,_add:i,_after});
    else if(!stay.has(x.id))rest.push({...edit(x,was.x,_after),_move:i,_after});
    else if(JSON.stringify(x)!==JSON.stringify(was.x))rest.push(edit(x,was.x,_after));
  });
  return [...dels,...rest];
}

/* 24 Dec: «رجوع» can be pressed after another video was opened: it remembers its own page, and takes back only its own change */
function ctUndoer(before){
  const id=ctOpenId,tpl=ctTplSel,changes=ctRowChanges(ctEd().blocks,before);
  return async()=>{
    const ed=ctEd();
    if(ed&&ctOpenId===id&&(id!==CT_TPL_ID||ctTplSel===tpl)){
      ed.blocks.splice(0,ed.blocks.length,...ctNormBlocks(rowsMerge(ed.blocks,changes)));
      ctChanged(true);ctPaintDetail();return;
    }
    if(id===CT_TPL_ID){
      const cfg=ctCfg();
      await ctSaveConfig({...cfg,templates:cfg.templates.map(t=>t.id===tpl?{...t,blocks:ctNormBlocks(rowsMerge(t.blocks,changes))}:t)});
      return;
    }
    const s=vscripts[id];
    if(ctStored(s)&&videos.some(v=>v.id===id))await ctWriteScript(id,{blocks:ctNormBlocks(rowsMerge(s.blocks,changes)),at:Date.now()},changes);
  };
}

/* an edit of this section that can only stay in this browser now. Not held() alone: in an account it leaves out «no network» and a failed save */
function ctWaits(){
  const d=typeof db!=="undefined"&&db,l=d&&d.pending?["videos","videoscripts","config"].filter(n=>(d.pending[n]||[]).length):[];
  return !!l.length&&(navigator.onLine===false||!!(d.held&&d.held())||l.some(n=>{const f=d.files[n];return !!f&&!!(f.why||f.down||f.retry)}));
}
const ctSavedHtml=()=>ctSaved==="saving"?"بيحفظ…":ctSaved==="err"?"ماتحفظش":!ctWaits()?`${ctIc("check")}اتحفظ`:db.lsBad?"لم يُحفظ على الجهاز: لا تغلق الصفحة":"محفوظ هنا، ولم يتم الإرسال بعد";
function ctPaintSaved(){const el=document.getElementById("ct-saved");if(el){el.innerHTML=ctSavedHtml();el.classList.toggle("err",ctSaved==="err")}}
{const _s=setSync;setSync=function(){const r=_s.apply(this,arguments);ctPaintSaved();return r}}
function ctSetSaved(st){
  ctSaved=st;
  ctPaintSaved();
}

async function ctWriteVideo(id,patch,isNew){
  if(!videosCol){toast("الحفظ مش متاح هنا");return false}
  ctSelfV=true;
  try{
    if(isNew)await videosCol.doc(id).set(patch);
    else if(patch.f)await videosCol.doc(id).patch(patch,{f:"map"},null);   // null: a video deleted elsewhere is not made again
    else await videosCol.doc(id).update(patch);
    ctSetSaved("saved");
    return true;
  }catch(_){
    ctSetSaved("err");
    toast("ماتحفظش، جرّب تاني");
    return false;
  }finally{ctSelfV=false}
}
// «changes» (when given) writes only those lines into the stored script; «doc» is the whole script as this page has it
async function ctWriteScript(id,doc,changes){
  if(!db){toast("الحفظ مش متاح هنا");return false}
  const colS=vscriptsCol||db.collection("videoscripts");
  ctSelfS=true;
  try{
    if(changes){
      const had=vscripts[id];
      /* this page's own copy is current at once: before the scripts load no snapshot comes back, and in the demo it comes later */
      if(had)vscripts[id]={...had,blocks:rowsMerge(had.blocks,changes),at:doc.at};
      /* a script that was there and is gone went with its video: it is not made again from the changed lines alone */
      await colS.doc(id).patch({blocks:changes,at:doc.at},{blocks:"rows"},had?null:{blocks:[],at:0});
    }
    else{vscripts[id]=ctClone(doc);await colS.doc(id).set(doc)}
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
  /* before the settings loaded, what is on screen is the defaults: writing them would replace the real ones */
  if(!ctCfgReady){toast("لم يكتمل تحميل القوالب. حاول بعد لحظة");return false}
  /* only the templates are edited here: statuses and fields are never written from this page */
  const part={templates:ctClone(nextCfg.templates),defaultTemplate:nextCfg.defaultTemplate};
  try{
    ctRawCfg={...(ctRawCfg||{}),...part};
    // the write echoes to every config listener at once; while the template editor is open that must not rebuild the page under the cursor
    ctMute=true;
    let pr;
    try{pr=db.collection("config").doc("content").update(part)}finally{ctMute=false}
    await pr;
    return true;
  }catch(_){
    toast("ماتحفظش، جرّب تاني");
    return false;
  }
}

// half a second after the last key, and at least every 2 seconds while the typing goes on
const ctSince={v:0,s:0,t:0};
const ctWait=k=>{ctSince[k]=ctSince[k]||Date.now();return Math.max(0,Math.min(500,ctSince[k]+2000-Date.now()))};
function ctSaveVideo(now){
  clearTimeout(ctSaveVT);ctSaveVT=null;
  if(!ctVDraft||!ctOpenId||ctVDraft.id!==ctOpenId)return;
  ctDirtyV=true;ctSetSaved("saving");
  const go=()=>{
    ctSaveVT=null;ctSince.v=0;
    if(!ctVDraft||!ctDirtyV)return;
    const d=ctVDraft,base=d.base||{title:"",f:{}};
    ctDirtyV=false;
    const v=videos.find(x=>x.id===d.id);
    if(!v)return;
    const patch={updatedAt:Date.now()},f={};
    if(d.title!==base.title)patch.title=(d.title||"").trim()||"بدون عنوان";
    for(const k in d.f)if(JSON.stringify(d.f[k])!==JSON.stringify(base.f[k]))f[k]=d.f[k];
    if(Object.keys(f).length)patch.f=f;
    if(patch.title===undefined&&!patch.f){ctSetSaved("saved");return}
    d.base={title:d.title,f:ctClone(d.f)};
    if(patch.title!==undefined)v.title=patch.title;
    v.f={...(v.f||{}),...ctClone(f)};v.updatedAt=patch.updatedAt;
    ctWriteVideo(d.id,patch,false);
  };
  if(now)go();else ctSaveVT=setTimeout(go,ctWait("v"));
}
function ctSaveScript(now){
  clearTimeout(ctSaveST);ctSaveST=null;
  if(!ctSDraft||!ctOpenId||ctSDraft.id!==ctOpenId||!ctScriptReady(ctOpenId))return;
  ctDirtyS=true;ctSetSaved("saving");
  const go=()=>{
    ctSaveST=null;ctSince.s=0;
    if(!ctSDraft||!ctDirtyS)return;
    const d=ctSDraft;
    ctDirtyS=false;
    const blocks=ctNormBlocks(ctClone(d.blocks));
    /* a script in the old shape (sections / free text) is written whole once; after that only what changed */
    const s=vscripts[d.id],changes=!d.base||(s&&!ctStored(s))?null:ctRowChanges(s?d.base:[],blocks);
    d.base=blocks;
    if(changes&&!changes.length){ctSetSaved("saved");return}
    ctWriteScript(d.id,{blocks,at:Date.now()},changes).then(()=>{if(!ctSaveST)ctResyncScript()});
  };
  if(now)go();else ctSaveST=setTimeout(go,ctWait("s"));
}
function ctFlushVideo(){if(ctSaveVT||ctDirtyV)ctSaveVideo(true)}
function ctFlushScript(){if(ctSaveST||ctDirtyS)ctSaveScript(true)}
function ctFlush(){ctFlushVideo();ctFlushScript();ctFlushTpl()}
/* closing, reloading or leaving the page right after typing: what waits for the pause goes into the store's queue now.
   These listen before the store does (it is made later), so its «leave the page?» check sees the edit. */
addEventListener("beforeunload",ctFlush);
addEventListener("pagehide",ctFlush);
document.addEventListener("visibilitychange",()=>{if(document.hidden)ctFlush()});

function ctFilteredVideos(cfg){
  return videos.filter(v=>{
    if(v.arch)return false;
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
  return `<article class="ct-card${v.id===ctOpenId?" sel":""}" data-vid="${esc(v.id)}" data-ctdrag="1">
    <div class="ct-card-top"><button type="button" class="ct-t"><span class="ct-tx" dir="auto">${esc(v.title||"بدون عنوان")}</span></button><button type="button" class="ct-card-mv" data-ctmove="${esc(v.id)}" aria-label="خيارات" title="خيارات">${ctIc("dots")}</button></div>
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
      <div class="ct-col-list">${all.length?shown.map(v=>ctCardHtml(v,cfg)).join(""):`<div class="ct-empty"><span class="drag-hint">اسحب فيديو هنا أو </span>دوس +</div>`}</div>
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
  const colsCount=3+cfg.fields.length;
  const rows=list.length?list.map(v=>`<tr class="${v.id===ctOpenId?"sel":""}" data-vid="${esc(v.id)}" tabindex="0">
    <td class="ct-td-t">${esc(v.title||"بدون عنوان")}</td>
    <td>${ctStBadge(v.status,cfg)}</td>
    ${cfg.fields.map(f=>`<td>${cell(v,f)}</td>`).join("")}
    <td><button type="button" class="ct-card-mv" data-ctmove="${esc(v.id)}" aria-label="خيارات ${esc(v.title||"بدون عنوان")}" title="خيارات">${ctIc("dots")}</button></td>
  </tr>`).join(""):`<tr><td colspan="${colsCount}" class="ct-tbl-empty">${videos.some(v=>!v.arch)?"مفيش فيديوهات تطابق الفلتر.":"لسه مفيش فيديوهات. دوس «فيديو جديد» عشان تبدأ."}</td></tr>`;
  return `<div class="ct-tbl-wrap"><table class="ct-tbl"><thead><tr>${th("title","العنوان")}${th("status","الحالة")}${cfg.fields.map(f=>th(f.id,f.label)).join("")}<th><span class="ct-sr">خيارات</span></th></tr></thead><tbody>${rows}</tbody></table></div>`;
}

function ctFindOpenTask(v,cfg){
  const verb=(cfg.taskVerbs||{})[v.status]||"";
  const kind=(cfg.taskKinds||{})[v.status]||"";
  return tasks.find(t=>t.status!=="done"&&t.videoId===v.id&&(t.videoStatus?t.videoStatus===v.status:((t.kind||"")===kind&&verb&&String(t.title||"").startsWith(verb+":"))));
}

const ctStatusMenu=(v,cfg)=>cfg.statuses.map(s=>`<button type="button" class="ct-mi ct-mi-btn" role="menuitemradio" aria-checked="${v.status===s.id}" data-ctmoveto="${esc(v.id)}|${esc(s.id)}"><span class="ct-dot" style="--c:var(${ctStColor(s.id,cfg)})"></span><span>${esc(s.name)}</span>${v.status===s.id?`<span class="ct-ck">${ctIc("check")}</span>`:""}</button>`).join("");

function ctDetailHtml(v,cfg,isModal){
  if(v.tpl)return ctTplHtml(cfg,isModal);
  const d=ctVDraft&&ctVDraft.id===v.id?ctVDraft:{id:v.id,title:v.title||"",f:v.f||{}};
  const s=ctSDraft&&ctSDraft.id===v.id?ctSDraft:{id:v.id,blocks:[]};
  const verb=(cfg.taskVerbs||{})[v.status]||"";
  const openTask=verb?ctFindOpenTask(v,cfg):null;
  const inDay=!!(openTask&&inToday(openTask));
  const savedHtml=ctSavedHtml();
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
  const tplChip=hasHeads||!ctScriptReady(v.id)?"":(cfg.templates.length>1
    ?`<button type="button" class="ct-chip" data-cttplmenu="1" aria-haspopup="menu" aria-expanded="false">${ctIc("plus")}قالب</button>`
    :`<button type="button" class="ct-chip" data-ctapply="${esc(cfg.templates[0].id)}">${ctIc("plus")}${esc(cfg.templates[0].name)}</button>`)
    +`<button type="button" class="ct-btn ct-icbtn" data-cttpledit="1" aria-label="تعديل القوالب" title="تعديل القوالب">${ctIc("pen")}</button>`;
  const addRow=`<div class="ct-addf" role="group" aria-label="حقول تانية">${addChips}${tplChip}</div>`;
  const scriptBody=ctScriptReady(v.id)?ctBlocksEditorHtml(s.blocks)
    :vscriptsErr||vscriptsLoaded?`<div class="ct-loading" role="alert">${vscriptsErr?"تعذّر تحميل السكريبت.":"هذا السكريبت لم يصل إلى هذا الجهاز بعد."} <button type="button" class="ct-btn" data-ctretry="1">إعادة المحاولة</button></div>`
    :`<div class="ct-loading">بيحمّل السكريبت…</div>`;
    return `<div class="ct-detail" data-ctopen="${esc(v.id)}">
    <div class="ct-dtop">
      <button type="button" class="ct-btn ct-icbtn" data-ctclose="1" aria-label="إغلاق" title="إغلاق">${ctIc("x")}</button>
      <span class="ct-saved${ctSaved==="err"?" err":""}" id="ct-saved">${savedHtml}</span>
      <span class="ct-sp"></span>
      <button type="button" class="ct-btn ct-icbtn ct-modebtn" data-ctmode="1" aria-label="${isModal?"رجّعها للوحة الجنب":"كبّرها"}" title="${isModal?"رجّعها للوحة الجنب":"كبّرها"}">${ctIc(isModal?"shrink":"expand")}</button>
      ${v.arch?"":`<button type="button" class="ct-btn ct-icbtn" data-ctarch="${esc(v.id)}" aria-label="أرشفة" title="أرشفة">${ctIc("archive")}</button>`}
      <button type="button" class="ct-btn ct-icbtn ct-delbtn" data-ctdel="${esc(v.id)}" aria-label="امسح الفيديو" title="امسح الفيديو">${ctIc("trash")}</button>
    </div>
    <textarea id="ct-title" class="ct-dtitle" rows="1" maxlength="200" placeholder="عنوان الفيديو" aria-label="عنوان الفيديو">${esc(d.title||"")}</textarea>
    ${verb&&!v.arch?`<div class="ct-today-row"><button type="button" class="ct-chip ct-today${inDay?" on":""}" data-cttoday="${esc(v.id)}" aria-pressed="${inDay}" title="${inDay?"دوس عشان تشيله من النهارده":"حطه في النهارده"}">${ctIc(inDay?"check":"task")}${inDay?"في النهارده":"حطه في النهارده"}: ${esc(verb)}</button></div>`:""}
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
  if(videosErr&&!videos.length)return `<div class="empty" role="alert">تعذّر تحميل المحتوى. <button type="button" class="ct-btn" data-ctretry="1">إعادة المحاولة</button></div>`;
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
  const newBtn=`<button type="button" class="ct-btn pri" data-ctnew="">${ctIc("plus")}فيديو جديد</button>`;   // first on a phone, where the tools slide
  const headHtml=`<div class="ct-head">
    <div class="ct-views" role="group" aria-label="طريقة العرض">
      <button type="button" class="ct-vw${ctView==="board"?" on":""}" data-ctview="board" aria-pressed="${ctView==="board"}">${ctIc("board")}لوحة</button>
      <button type="button" class="ct-vw${ctView==="table"?" on":""}" data-ctview="table" aria-pressed="${ctView==="table"}">${ctIc("table")}جدول</button>
    </div>
    <div class="ct-tools">
      ${matchMedia("(max-width:600px)").matches?newBtn+chipsHtml:chipsHtml+newBtn}
    </div>
  </div>`;
  const stageHtml=`<div class="ct-stage">${ctView==="table"?ctTableHtml(cfg):ctBoardHtml(cfg)}</div>`;
  const pw=ctPanelW();
  return `<div class="ct-shell${panelOpen?" has-panel":""}"${panelOpen&&pw?` style="--ct-panel-w:${pw}px"`:""}>
    <div class="ct-main">${headHtml}${stageHtml}</div>
    ${panelOpen?`<div class="ct-rz" id="ct-rz" role="separator" aria-orientation="vertical" aria-label="اسحب لتغيير عرض اللوحة" tabindex="0"></div><aside class="ct-panel" id="ct-panel" aria-label="تفاصيل الفيديو">${ctDetailHtml(openV,cfg,false)}</aside>`:""}
  </div>`;
}

// the side panel is as tall as what is left of the screen under it, so its last line can be reached
function ctFitPanel(){
  const p=document.getElementById("ct-panel");
  if(p)p.style.maxHeight=Math.max(240,(innerHeight-Math.max(16,p.getBoundingClientRect().top)-16)/ctZoom())+"px";
}
addEventListener("scroll",()=>{if(view==="content"&&ctOpenId)ctFitPanel()},{passive:true});
// while the full card is up the page behind does not scroll
const ctLock=on=>document.documentElement.classList.toggle("ct-lock",on);
// a phone keyboard covers the bottom of the page without resizing it: the full card follows what is visible
function ctFitKeyboard(){
  const ov=document.getElementById("ct-ov"),vv=window.visualViewport;
  if(!ov||!vv)return;
  const full=!ov.hidden&&ctIsMobile()&&vv.height<innerHeight-80;
  ov.style.height=full?vv.height+"px":"";ov.style.top=full?vv.offsetTop+"px":"";ov.style.bottom=full?"auto":"";
}
if(window.visualViewport){visualViewport.addEventListener("resize",ctFitKeyboard);visualViewport.addEventListener("scroll",ctFitKeyboard)}
function ctPaintOverlay(){
  const ov=document.getElementById("ct-ov");
  if(!ov)return;
  const openV=view==="content"&&ctOpenId?ctOpenObj():null;
  if(!openV||ctUsePanel()){ov.hidden=true;ov.innerHTML="";ctLock(false);return}
  const cfg=ctCfg();
  ov.hidden=false;
  const old=ov.querySelector(".ct-modal"),det=old&&old.querySelector(".ct-detail"),top=det&&det.dataset.ctopen===openV.id?old.scrollTop:0;
  const f=document.activeElement,held=f&&ov.contains(f)?(f.hasAttribute("data-ctclose")?"[data-ctclose]":f.id&&f.id!=="ct-blocks"?"#"+CSS.escape(f.id):""):"";
  const caret=held&&f.selectionStart!=null?[f.selectionStart,f.selectionEnd]:null;
  ov.innerHTML=`<div class="ct-modal${ctIsMobile()?" ct-full":""}" role="dialog" aria-modal="true" aria-label="${esc(openV.title||"تفاصيل الفيديو")}">${ctDetailHtml(openV,cfg,true)}</div>`;
  ctGrowAll();
  const again=held&&ov.querySelector(held);
  if(again&&document.activeElement===document.body){again.focus({preventScroll:true});if(caret)try{again.setSelectionRange(...caret)}catch(_){}}
  ov.querySelector(".ct-modal").scrollTop=top;
  ctLock(true);ctFitKeyboard();
}

function ctPaintDetail(){
  if(view!=="content"||!ctOpenId){ctPaintOverlay();return}
  const v=ctOpenObj();
  if(!v){ctClose(false);return}
  const cfg=ctCfg();
  if(ctUsePanel()){
    const p=document.getElementById("ct-panel");
    if(p){p.innerHTML=ctDetailHtml(v,cfg,false);ctGrowAll();ctFitPanel()}
    else render();
    ctPaintOverlay();
  }else{
    ctPaintOverlay();
  }
}

function ctAfter(){
  ctPaintOverlay();
  ctGrowAll();
  ctFitPanel();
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
  const card=document.querySelector(`.ct-board [data-vid="${CSS.escape(id)}"]`),board=document.getElementById("ct-board");
  if(card&&board&&ctUsePanel()){
    const c=card.getBoundingClientRect(),b=board.getBoundingClientRect(),z=ctZoom();
    if(c.left<b.left)board.scrollLeft-=(b.left-c.left)/z+8;
    else if(c.right>b.right)board.scrollLeft+=(c.right-b.right)/z+8;
  }
  const x=document.querySelector(".ct-modal [data-ctclose]");
  if(x)x.focus({preventScroll:true});
}

// a card takes the focus on its title, a table row on itself
function ctVidFocus(el){(el.querySelector("button.ct-t")||el).focus({preventScroll:true})}
function ctClose(flush=true){
  if(flush)ctFlush();
  const back=ctOpenId,inModal=!!(document.activeElement&&document.activeElement.closest&&document.activeElement.closest(".ct-modal"));
  ctLock(false);
  ctOpenId="";ctCardMode="panel";ctExtra=new Set();ctVDraft=null;ctSDraft=null;ctDirtyV=false;ctDirtyS=false;ctTplDraft=null;ctDirtyT=false;ctSlashClose();
  const ov=document.getElementById("ct-ov");if(ov){ov.hidden=true;ov.innerHTML=""}
  if(view==="content")render();
  if(inModal&&back){const c=document.querySelector(`#view [data-vid="${CSS.escape(back)}"]`);if(c)ctVidFocus(c)}
}
// Tab stays inside the full card
document.addEventListener("keydown",e=>{
  const m=e.key==="Tab"&&view==="content"&&!ctPopEl&&(document.querySelector("#ct-arch:not([hidden]) .ct-modal")||document.querySelector("#ct-ov:not([hidden]) .ct-modal"));
  if(!m||(e.target&&e.target.id==="ct-blocks"&&m.contains(e.target)))return;
  const list=[...m.querySelectorAll("button,input,textarea,select,a[href],[contenteditable='true'],[tabindex='0']")].filter(el=>!el.disabled&&el.offsetParent);
  if(!list.length)return;
  const first=list[0],last=list[list.length-1],a=document.activeElement;
  if(!m.contains(a)&&a!==document.body)return;   // a window above the card (search, a message) has the keyboard
  if(!m.contains(a)||(e.shiftKey?a===first:a===last)){e.preventDefault();(e.shiftKey?last:first).focus()}
},true);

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
  const z=ctZoom(),w=el.offsetWidth*z,h=el.offsetHeight*z;
  let left=r.right-w;
  left=Math.max(8,Math.min(left,innerWidth-8-w));
  let top=r.bottom+6;
  if(top+h>innerHeight-8)top=Math.max(8,r.top-6-h);
  el.style.left=left/z+"px";el.style.top=top/z+"px";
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
  ctNewIds.add(id);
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
  if(!v||v.arch)return;
  ctFlushVideo();
  const cfg=ctCfg();
  const verb=(cfg.taskVerbs||{})[v.status];
  if(!verb)return;
  const existing=ctFindOpenTask(v,cfg);
  const paint=()=>{if(view==="content")ctPaintDetail()},back=undo=>async()=>{ctFlushVideo();await undo();paint()};
  if(existing){
    const undo=back(undoMove(existing)),id=existing.id;
    // same button, both ways: in today -> take it out; postponed or never planned -> put it back (no duplicate task)
    if(inToday(existing)){if(await write(id,{planDate:""}))toast(dueHolds(existing)?"تبقى ظاهرة في «اليوم» لأن موعدها النهائي قريب":"اتشال من النهارده",undo,id)}
    else if(await write(id,{planDate:today()}))toast("اتحط في النهارده",undo,id);
    paint();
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
  if(okWrite){toast("اتحط في النهارده",back(undoAdd(tid)),tid);paint()}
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
  /* a message with «رجوع» can come while this waits for an answer: it goes above it (.toast in app.css) */
  document.body.style.setProperty("--ask-top",innerHeight-el.getBoundingClientRect().top+"px");
}

function ctOnTaskDone(t){
  if(!t||!t.videoId)return;
  const v=videos.find(x=>x.id===t.videoId);
  if(!v||v.arch)return;
  const cfg=ctCfg(),job=s=>(cfg.taskVerbs||{})[s];
  const idx=ctStIdx(v.status,cfg),from=t.videoStatus||v.status;
  /* the video already moved on from that stage. Two stages in a row can be one job («اكتب سكريبت»): then the task still counts */
  if(from!==v.status&&!(job(from)&&job(from)===job(v.status)&&ctStIdx(from,cfg)<idx))return;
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
  try{un=db.doc("videoscripts/"+id).onSnapshot(d=>{if(!(d&&d.exists)&&!ctScriptsRead())return;fin(d&&d.exists?d.data():null)},()=>fin(undefined));if(done&&un){try{un()}catch(_){}}}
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
  // create: as for a task (restoreTrash)
  const put=(c,d)=>{const r=c.doc(x.oid);return (r.create||r.set)(d)};
  if(videosCol||db)await put(videosCol||db.collection("videos"),vdata);
  if(_script&&db){
    if(!vscripts[x.oid])vscripts[x.oid]=ctClone(_script);
    await put(vscriptsCol||db.collection("videoscripts"),_script);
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
  const back=view==="content"?ctSideways():null;
  const r=_rn.apply(this,arguments);
  if(back)back();
  if(ctFall)ctSettle();
  if(f){
    if(f.bk)ctFocusAt(f.bk,f.pos);
    else{const el=document.getElementById(f.id);if(el){el.focus({preventScroll:true});if(f.s!=null){try{el.setSelectionRange(f.s,f.e)}catch(_){}}}}
  }
  const pn2=document.getElementById("ct-panel");if(pn2&&top)pn2.scrollTop=top;
  return r;
}}

// Wrap goView to flush/close content card on leave
{const _g=goView;goView=function(k){
  if(view==="content"&&k!=="content"){ctPopClose(false);ctFlush();ctLock(false);ctOpenId="";const ov=document.getElementById("ct-ov");if(ov){ov.hidden=true;ov.innerHTML=""}}
  return _g.apply(this,arguments);
}}

// ---------- Drag & drop on board (mouse + touch long-press + Esc cancel) ----------
function ctDragPlace(x,y){
  if(!ctd||!ctd.card)return;
  const z=ctZoom();
  ctd.card.style.transform=`translate(${(x-ctd.gx)/z}px,${(y-ctd.gy)/z}px)`;
}
// slide a card from where it was drawn to where it is now; done = how much of it (ms) has already been shown
function ctSlide(c,from,done){
  const to=c.getBoundingClientRect(),z=ctZoom(),dx=(from.left-to.left)/z,dy=(from.top-to.top)/z;
  if((Math.abs(dx)<1&&Math.abs(dy)<1)||!c.animate||matchMedia("(prefers-reduced-motion: reduce)").matches)return null;
  c._fa=c.animate([{transform:`translate(${dx}px,${dy}px)`},{transform:"none"}],{duration:200,easing:"cubic-bezier(.2,.8,.2,1)"});
  if(done)c._fa.currentTime=done;
  return c._fa;
}
function ctSlotMove(move){
  const was=[...document.querySelectorAll("#ct-board .ct-card:not(.ct-lift)")].map(c=>[c,c.getBoundingClientRect()]);
  was.forEach(([c])=>c._fa&&c._fa.cancel());
  move();
  was.forEach(([c,q])=>ctSlide(c,q));
}
// the dropped card glides into its place. Saving redraws the board at once, so this carries on on the new card
let ctFall=null;
function ctSettle(){
  const done=ctFall?performance.now()-ctFall.t:200;
  if(done>=200){ctFall=null;return}
  const c=document.querySelector(`#ct-board .ct-card[data-vid="${CSS.escape(ctFall.id)}"]`);if(!c)return;
  if(c._fa)c._fa.cancel();
  const a=ctSlide(c,ctFall.at,done);if(!a)return;
  c.classList.add("ct-settle");a.onfinish=a.oncancel=()=>c.classList.remove("ct-settle");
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
  ctd.card.style.width=r.width/ctZoom()+"px";
  ctd.card.classList.add("ct-lift");
  document.body.classList.add("ctdrag-on");
  try{navigator.vibrate&&navigator.vibrate(15)}catch(_){}
  ctDragPlace(ctd.x,ctd.y);
  ctd.edge=setInterval(ctDragEdge,16);
}
// held near an edge, the board (or the page) scrolls, so far columns can be reached
function ctDragEdge(){
  const br=document.getElementById("ct-board");
  if(!ctd||!ctd.on||!ctd.moved||!br)return;   // a finger that only holds the card must not scroll the board away under it
  const r=br.getBoundingClientRect(),near=48,step=14;
  const dx=ctd.x<Math.max(r.left,0)+near?-step:ctd.x>Math.min(r.right,innerWidth)-near?step:0;
  const dy=ctd.y<near?-step:ctd.y>innerHeight-near?step:0;
  if(!dx&&!dy)return;
  if(dx)br.scrollLeft+=dx;
  if(dy)scrollBy(0,dy);
  ctDragSlot(ctd.x,ctd.y);
}
// a column takes a card anywhere under its head, also below its last card, and the gap belongs to the nearest one; above the board, beside it or on another bar: none
function ctColAt(x,y){
  const br=document.getElementById("ct-board"),hit=document.elementFromPoint(x,y);
  if(!br||!hit||!(br.contains(hit)||hit.contains(br)))return null;
  const b=br.getBoundingClientRect();
  if(x<b.left-16||x>b.right+16||y<b.top)return null;
  const far=c=>{const q=c.getBoundingClientRect();return Math.max(q.left-x,x-q.right,0)};
  return [...br.querySelectorAll(".ct-col")].sort((a,b)=>far(a)-far(b))[0]||null;
}
// the drop place follows the pointer, and is not shown where a release would move nothing
function ctDragSlot(x,y){
  if(!ctd.slot)return;
  const colEl=ctColAt(x,y),listEl=colEl&&colEl.querySelector(".ct-col-list");
  if(!listEl){if(ctd.slot.parentNode)ctSlotMove(()=>ctd.slot.remove());return}
  const emptyEl=listEl.querySelector(".ct-empty");
  if(emptyEl)emptyEl.style.display="none";
  // measured where a card is going, not where its slide has got to: otherwise the place jumps back and forth
  const cards=[...listEl.querySelectorAll(".ct-card:not(.ct-lift)")],z=ctZoom();
  const before=cards.find(cd=>{const r=cd.getBoundingClientRect(),go=new DOMMatrix(getComputedStyle(cd).transform).m42*z;return y<r.top-go+r.height/2})||null;
  const after=cards.find(cd=>ctd.slot.compareDocumentPosition(cd)&Node.DOCUMENT_POSITION_FOLLOWING)||null;
  if(ctd.slot.parentNode===listEl&&after===before)return;
  ctSlotMove(()=>before?listEl.insertBefore(ctd.slot,before):listEl.appendChild(ctd.slot));
}
// the order between two neighbours; a column shows only its first cards, so the other neighbour comes from all of them
function ctDropOrder(status,id,prevId,nextId){
  const col=videos.filter(v=>v.status===status&&!v.arch&&v.id!==id).sort((a,b)=>ctOrd(a)-ctOrd(b));
  const n=nextId?col.findIndex(v=>v.id===nextId):-1,p=prevId?col.findIndex(v=>v.id===prevId):-1;
  const prev=n>=0?col[n-1]:col[p],next=n>=0?col[n]:col[p+1];
  if(!prev&&!next)return 0;
  if(!prev)return ctOrd(next)-1000;
  if(!next)return ctOrd(prev)+1000;
  return (ctOrd(prev)+ctOrd(next))/2;
}
function ctDragEnd(save){
  const k=ctd;ctd=null;
  if(!k)return;
  clearTimeout(k.timer);clearInterval(k.edge);
  if(!k.on)return;
  document.body.classList.remove("ctdrag-on");
  ctNoClick=Date.now();
  ctFall={id:k.id,at:k.card.getBoundingClientRect(),t:performance.now()};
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
    newOrder=ctDropOrder(newStatus,k.id,prevEl&&prevEl.dataset.vid,nextEl&&nextEl.dataset.vid);
  }
  if(slot)slot.remove();
  const v=videos.find(x=>x.id===k.id);
  if(!v){render();return}
  const changed=newStatus!==k.fromStatus||(newOrder!==null&&newOrder!==ctOrd(v));
  if(changed){ctMoveVideo(k.id,newStatus,newOrder!==null?newOrder:ctNextOrderTop(newStatus,k.id))}
  else render();
}

document.addEventListener("pointerdown",e=>{
  if(view!=="content"||e.button!==0||(ctd&&ctd.on))return;   // a second finger does not take over a drag
  const c=!ctPick&&e.target.closest&&e.target.closest(".ct-card[data-ctdrag]");
  if(!c||e.target.closest("button:not(.ct-t),input,select,textarea,a"))return;
  const colEl=c.closest(".ct-col");if(!colEl)return;
  ctd={id:c.dataset.vid,card:c,fromStatus:colEl.dataset.ctcol,x0:e.clientX,y0:e.clientY,x:e.clientX,y:e.clientY,on:false,touch:e.pointerType!=="mouse",slot:null};
  if(ctd.touch)ctd.timer=setTimeout(()=>{if(ctd&&!ctd.on)ctDragStart()},280);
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
  if(far>8)ctd.moved=true;
  e.preventDefault();
  ctDragPlace(e.clientX,e.clientY);
  ctDragSlot(e.clientX,e.clientY);
},{passive:false});
// released outside every column: nothing moves
document.addEventListener("pointerup",e=>{
  const col=ctd&&ctd.on&&ctColAt(e.clientX,e.clientY);
  if(col)ctDragSlot(e.clientX,e.clientY);
  ctDragEnd(!!col);
});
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
    ctPopOpen(selSt,ctStatusMenu(v,cfg),"الحالة");return;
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
    ctPopOpen(mv,ctStatusMenu(v,cfg)+ctArchMenuItem(v),"خيارات");return;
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
      toast("اتطبّق القالب",ctUndoer(snap));
    }
    return;
  }
  if(t.closest("[data-cttpledit]")){ctPopClose(false);ctOpenTpl();return}
  if(t.closest("[data-ctretry]")){
    vscriptsErr=false;const all=videosErr;if(all){videosErr=false;videosLoaded=false}
    render();ctPaintDetail();
    if(all&&db.load)db.load("videos");
    if(db.load&&ctOpenId)db.load("videoscripts").then(()=>{if(ctOpenId&&!document.getElementById("ct-blocks"))ctPaintDetail()});return}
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
    let gone=null,at=0,wasDef=false;
    await ctTplCommit((list,def)=>{
      const i=list.findIndex(x=>x.id===ctTplSel);if(i<0)return null;
      gone=list.splice(i,1)[0];at=i;wasDef=def===gone.id;
      const nd=wasDef?list[0].id:def;
      return {templates:list,def:nd,sel:nd};
    });
    /* only the deleted template comes back: what was edited since stays */
    toast("اتمسح القالب. الفيديوهات اللي ضفته فيها زي ما هي",async()=>{
      if(!gone)return;
      ctFlushTpl();
      const cfg=ctCfg(),templates=cfg.templates.slice();
      if(!templates.some(t=>t.id===gone.id))templates.splice(at,0,gone);
      await ctSaveConfig({...cfg,templates,defaultTemplate:wasDef?gone.id:cfg.defaultTemplate});
      ctSyncTplDraft(gone.id);ctPaintDetail();
    });
    return;
  }

  // Open card from board card or table row
  if(t.closest("[data-ctext]"))return;
  const openEl=t.closest(".ct-card[data-vid],.ct-tbl tr[data-vid]");
  if(openEl&&!t.closest("button:not(.ct-t),a,input,select,textarea")){ctOpen(openEl.dataset.vid);return}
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
    if(ctArchAsk)return;   // the archive sheet is on top: its own handler closes it
    if(view==="content"&&ctOpenId&&$("#overlay").hidden){e.preventDefault();e.stopImmediatePropagation();ctCollapseOrClose();return}
  }
  if(view!=="content")return;
  if(e.target&&e.target.id==="ct-title"&&e.key==="Enter"){e.preventDefault();ctFlushVideo();e.target.blur();return}
  if(e.target&&e.target.id==="ct-tplname"&&e.key==="Enter"){e.preventDefault();ctFlushTpl();e.target.blur();return}
  if(e.target&&e.target.id==="ct-blocks"){ctBlockKey(e);return}
  if((e.key==="Enter"||e.key===" ")&&e.target&&e.target.dataset&&e.target.dataset.ctgrip){e.preventDefault();ctBlockMenu(e.target,e.target.dataset.ctgrip);return}
  if((e.key==="Enter"||e.key===" ")&&e.target&&e.target.matches(".ct-tbl tr[data-vid]")){
    e.preventDefault();
    if(ctPick)ctPickToggle(e.target.dataset.vid);else ctOpen(e.target.dataset.vid);
    return;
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
  /* only the height changed (a keyboard, a browser bar): the card is not rebuilt, so it keeps its place */
  const wider=innerWidth!==ctLastW;ctLastW=innerWidth;
  if(view==="content"&&ctOpenId&&!ctd){if(wider)render();else ctFitPanel()}
});
let ctLastW=innerWidth;

function openCrumb(c){const id=c.dataset.crumb;if(!id||!tasks.some(x=>x.id===id))return;
  try{edFlush()}catch(_){}
  if(editing)closeEditor();
  goView("project:"+id)}
document.addEventListener("click",e=>{const c=e.target.closest("[data-crumb]");if(!c)return;e.preventDefault();e.stopPropagation();openCrumb(c)},true);
document.addEventListener("keydown",e=>{if(e.key!=="Enter"&&e.key!==" ")return;const c=e.target.closest&&e.target.closest("[data-crumb]");if(!c)return;e.preventDefault();e.stopPropagation();openCrumb(c)},true);
