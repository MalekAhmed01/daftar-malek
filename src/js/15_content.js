/* ===== Content section (المحتوى) ===== */
NI.content='<svg viewBox="0 0 24 24"><path d="M3 3h5v14H3zM10 3h5v9h-5zM17 3h4v6h-4z"/></svg>';

const CT_TPL=[
  {id:"full",name:"السكريبت الكامل",blocks:[{t:"h",x:"Hook",c:"green"},{t:"p",x:""},{t:"h",x:"Context",c:"green"},{t:"p",x:""},{t:"h",x:"Value",c:"green"},{t:"p",x:""},{t:"h",x:"Payoff",c:"green"},{t:"p",x:""},{t:"h",x:"CTA",c:"green"},{t:"p",x:""}]}
];
const CT_DEF={
  statuses:[
    {id:"idea",name:"Idea"},
    {id:"script",name:"Scripting"},
    {id:"film",name:"To Film"},
    {id:"edit",name:"To Edit"},
    {id:"post",name:"To Post"},
    {id:"done",name:"Posted"}
  ],
  fields:[
    {id:"type",label:"النوع",type:"select",options:["قصة شخصية","دراسة حالة","خبرة مونتاج","جذب عملاء"]},
    {id:"publishDate",label:"تاريخ النشر",type:"date"},
    {id:"lesson",label:"الدرس",type:"text"},
    {id:"ref",label:"ريفرانس",type:"url"},
    {id:"tiktok",label:"تيك توك",type:"number",views:true},
    {id:"facebook",label:"فيسبوك",type:"number",views:true},
    {id:"youtube",label:"يوتيوب",type:"number",views:true},
    {id:"note",label:"ملاحظة",type:"text"}
  ],
  sections:[
    {id:"hook",name:"Hook"},
    {id:"context",name:"Context"},
    {id:"value",name:"Value"},
    {id:"payoff",name:"Payoff"},
    {id:"cta",name:"CTA"}
  ],
  templates:CT_TPL,
  defaultTemplate:"full",
  taskVerbs:{idea:"اكتب سكريبت",script:"اكتب سكريبت",film:"صوّر",edit:"ايديت",post:"انشر"},
  taskKinds:{idea:"script",script:"script",film:"shoot",edit:"edit",post:""}
};
const CT_PAL=["--ct-s-0","--ct-s-1","--ct-s-2","--ct-s-3","--ct-s-4","--ct-s-5"];
const CT_IC={
  plus:'<path d="M12 5v14M5 12h14"/>',
  down:'<path d="m6 9 6 6 6-6"/>',
  up:'<path d="m18 15-6-6-6 6"/>',
  cal:'<path d="M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/>',
  link:'<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
  check:'<path d="M20 6 9 17l-5-5"/>',
  x:'<path d="M18 6 6 18M6 6l12 12"/>',
  task:'<path d="m9 11 3 3L22 4M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>',
  table:'<path d="M3 3h18v18H3zM3 9h18M3 15h18M9 3v18"/>',
  board:'<path d="M3 3h5v14H3zM10 3h5v9h-5zM17 3h4v6h-4z"/>',
  filter:'<path d="M22 3H2l8 9.46V19l4 2v-8.54z"/>',
  expand:'<path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/>',
  shrink:'<path d="M4 14h6v6M20 10h-6V4M14 10l7-7M10 14l-7 7"/>',
  trash:'<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
  pen:'<path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  grip:'<path d="M9 6h.01M9 12h.01M9 18h.01M15 6h.01M15 12h.01M15 18h.01"/>',
  copy:'<path d="M9 9h11v11H9zM5 15H4V4h11v1"/>',
  info:'<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
  text:'<path d="M4 7V5h16v2M9 19h6M12 5v14"/>',
  heading:'<path d="M6 4v16M18 4v16M6 12h12"/>',
  h2:'<path d="M4 12h8M4 18V6M12 18V6M21 18h-4c0-4 4-3 4-6 0-1.5-2-2.5-4-1"/>',
  list:'<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
  checks:'<path d="m3 7 2 2 4-4M3 17l2 2 4-4M13 6h8M13 18h8"/>',
  minus:'<path d="M5 12h14"/>',
  dots:'<circle cx="5.5" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="18.5" cy="12" r="1.7" fill="currentColor" stroke="none"/>'
};
const ctIc=n=>`<svg class="ct-ico" viewBox="0 0 24 24" aria-hidden="true">${CT_IC[n]||""}</svg>`;

let videos=[], videosCol=null, videosLoaded=false;
let vscripts={}, vscriptsCol=null, vscriptsLoaded=false, vscriptsSub=false;
/* 24 Dec: a script is editable only when it really loaded (or was made on this page); a failed load is not an empty script */
let vscriptsErr=false, ctCfgReady=false, videosErr=false;
const ctNewIds=new Set();
/* the store has read all the scripts, not only this device's offline copy: a script missing from an old copy is not an empty one */
const ctScriptsRead=()=>{const f=db&&db.files&&db.files.videoscripts;return !f||!!(f.fresh||f.st)};
const ctScriptReady=id=>ctNewIds.has(id)||(vscriptsLoaded&&(!!vscripts[id]||ctScriptsRead()));
let ctRawCfg=null, ctView="board", ctCardMode="panel", ctOpenId="";
let ctFStatus="", ctFFields={}, ctSort={key:"",dir:1}, ctColMore=new Set();
let ctPopEl=null, ctPopAnchor=null, ctExtra=new Set();
let ctVDraft=null, ctSDraft=null, ctDirtyV=false, ctDirtyS=false, ctSaveVT=null, ctSaveST=null, ctSaved="", ctSelfV=false, ctSelfS=false;
let ctd=null, ctNoClick=0, ctMute=false;
try{
  const cv=localStorage.getItem("ctView");if(cv==="table"||cv==="board")ctView=cv;
}catch(_){}

function ctCfg(){
  const c=ctRawCfg;
  if(!c||typeof c!=="object")return {...CT_DEF,templates:ctTemplatesOf({}),defaultTemplate:ctDefaultTplOf({})};
  return {
    statuses:Array.isArray(c.statuses)&&c.statuses.length?c.statuses:CT_DEF.statuses,
    fields:Array.isArray(c.fields)?c.fields:CT_DEF.fields,
    sections:Array.isArray(c.sections)?c.sections:CT_DEF.sections,
    templates:ctTemplatesOf(c),
    defaultTemplate:ctDefaultTplOf(c),
    taskVerbs:c.taskVerbs&&typeof c.taskVerbs==="object"?c.taskVerbs:CT_DEF.taskVerbs,
    taskKinds:c.taskKinds&&typeof c.taskKinds==="object"?c.taskKinds:CT_DEF.taskKinds
  };
}
const ctClone=o=>JSON.parse(JSON.stringify(o));
// templates: saved ones, else built from the old «sections» list (a custom section list becomes «السكريبت الكامل»)
function ctTemplatesOf(c){
  if(Array.isArray(c.templates)&&c.templates.length)return c.templates.map(ctNormTpl);
  const base=CT_TPL.map(ctNormTpl);
  if(Array.isArray(c.sections)&&c.sections.length){
    base[0]={...base[0],blocks:ctNormBlocks(c.sections.flatMap(x=>[{t:"h",x:String(x.name||""),c:"green"},{t:"p",x:""}]))};
  }
  return base;
}
function ctDefaultTplOf(c){
  const list=ctTemplatesOf(c);
  return list.some(t=>t.id===c.defaultTemplate)?c.defaultTemplate:list[0].id;
}
const ctOrd=v=>typeof v.order==="number"&&!Number.isNaN(v.order)?v.order:(v.createdAt||0);
const ctStIdx=(id,cfg)=>cfg.statuses.findIndex(s=>s.id===id);
const ctStColor=(id,cfg)=>{const i=ctStIdx(id,cfg);return CT_PAL[(i>=0?i:0)%CT_PAL.length]};
const ctStObj=(id,cfg)=>cfg.statuses.find(s=>s.id===id)||{id:id||"",name:id||""};
const ctStBadge=(id,cfg)=>{const s=ctStObj(id,cfg);return `<span class="ct-st"><span class="ct-dot" style="--c:var(${ctStColor(s.id,cfg)})"></span><span>${esc(s.name)}</span></span>`};
const ctK=n=>n>=1000?(n/1000).toFixed(1).replace(/\.0$/,"")+"K":String(n);
const ctUsePanel=()=>innerWidth>=1280&&ctCardMode==="panel";
// panel width the user dragged to (per-browser convenience, 0 = default)
const ctPanelW=()=>{try{const n=+localStorage.getItem("ctPanelW");return n>=320&&n<=900?n:0}catch(_){return 0}};
// the board always keeps at least 420px (+16 gap) beside the panel
const ctPanelMax=()=>{const sh=document.querySelector(".ct-shell");const sw=sh?sh.getBoundingClientRect().width:innerWidth;return Math.max(320,Math.min(900,Math.round(sw-436)))};
const ctIsMobile=()=>innerWidth<960;
// from 2400px the page is zoomed: rects and pointers are in screen pixels, styles in page pixels
const ctZoom=()=>parseFloat(getComputedStyle(document.documentElement).zoom)||1;

function ctBoot(){
  if(!db)return;
  videosCol=db.collection("videos");
  videosCol.onSnapshot(snap=>{
    const was=ctOpenId&&videos.find(v=>v.id===ctOpenId);
    videos=snap.docs.map(d=>({id:d.id,...d.data()}));
    videosLoaded=true;videosErr=false;
    if(ctOpenId&&ctOpenId!==CT_TPL_ID&&!videos.some(v=>v.id===ctOpenId)){ctClose(false);if(!ctSelfV)toast("تم حذف الفيديو من جهاز آخر")}
    const fresh=!ctSelfV&&ctOpenId&&ctOpenId!==CT_TPL_ID&&ctRefreshVideoDraft();
    if(view==="content")ctSmartRepaint(ctSelfV);
    const moved=!ctSelfV&&was&&videos.some(v=>v.id===was.id&&(v.status!==was.status||!v.arch!==!was.arch));
    if((fresh||moved)&&view==="content")ctFillDraft();
  },()=>{videosLoaded=true;videosErr=true;if(view==="content")render()});
  db.doc("config/content").onSnapshot(d=>{
    ctRawCfg=d.exists?d.data():null;
    ctCfgReady=true;
    // while a template is being edited the page is driven by its draft (and its own saves echo back here): only the board repaints
    if(view==="content")ctSmartRepaint(ctOpenId===CT_TPL_ID);
  },()=>{});
}

function ctEnsureScripts(){
  if(vscriptsSub||!db)return;
  vscriptsSub=true;
  vscriptsCol=db.collection("videoscripts");
  vscriptsCol.onSnapshot(snap=>{
    const wasLoaded=vscriptsLoaded;
    const next={};
    snap.docs.forEach(d=>{next[d.id]=d.data()});
    vscripts=next;
    vscriptsLoaded=true;vscriptsErr=false;
    if(!$("#search-ov").hidden)paintSearch();
    if(ctArchView){const l=document.getElementById("ct-arch-list");if(l)l.innerHTML=ctArchList()}
    if(ctSelfS&&wasLoaded)return;
    if(!ctOpenId||ctOpenId===CT_TPL_ID||ctDirtyS)return;
    if(document.getElementById("ct-blocks"))ctResyncScript();
    else{ctSyncScriptDraft(ctOpenId);if(view==="content")render()}   // render keeps the caret in the title
  },()=>{vscriptsErr=true;if(!$("#search-ov").hidden)paintSearch();
    const al=ctArchView&&document.getElementById("ct-arch-list");if(al)al.innerHTML=ctArchList();if(ctOpenId&&!ctScriptReady(ctOpenId))ctPaintDetail()});
}

