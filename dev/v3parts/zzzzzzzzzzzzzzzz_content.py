# Content section («المحتوى»): Kanban board + table + card detail (side panel / modal / mobile) + sections/free script + Today task integration + trash/restore.
# Follows _system/briefs/content-section-spec.md and design/content-board/index.html.

# ---------- 1. Navigation, routing, shell, trash, task-done, boot hooks ----------
rep('''${it("notes","notes",NI.notes,"النوتس")}''',
    '''${it("notes","notes",NI.notes,"النوتس")}${it("content","content",NI.content,"المحتوى")}''')
rep('''${it("notes",NI.notes,"النوتس",0)}</div>''',
    '''${it("notes",NI.notes,"النوتس",0)}${it("content",NI.content,"المحتوى",0)}</div>''')
rep('''${it("notes","notes","النوتس",0)}</div>''',
    '''${it("notes","notes","النوتس",0)}${it("content","content","المحتوى",0)}</div>''')
rep('''notes:"النوتس",''', '''notes:"النوتس",content:"المحتوى",''')
rep('''const LISTV=k=>["focus","notes","journal","files","week","proj"].includes(k);''',
    '''const LISTV=k=>["focus","notes","journal","files","week","proj","content"].includes(k);''')
rep('''notes:"notes",journal:"journal",''', '''notes:"notes",content:"content",journal:"journal",''')
rep('''if(v&&["today","upcoming","focus","all","clients","notes","week"].includes(v))view=v;''',
    '''if(v&&["today","upcoming","focus","all","clients","notes","content","week"].includes(v))view=v;''')
rep('''document.body.classList.remove("v-keep");''',
    '''document.body.classList.remove("v-keep","v-content");''')
rep('''  }else if(view==="focus"){''',
    '''  }else if(view==="content"){
    v.innerHTML=contentView();ctAfter();
  }else if(view==="focus"){''')
rep('''if(x.kind==="note")await notesCol.doc(x.oid).set(x.data);''',
    '''if(x.kind==="note")await notesCol.doc(x.oid).set(x.data);
    else if(x.kind==="video"){await ctRestoreVideo(x)}''')
rep('''${x.kind==="note"?"نوت":"تاسك"}''',
    '''${x.kind==="note"?"نوت":x.kind==="video"?"فيديو":"تاسك"}''')
rep('''  if(done&&t.noteId&&notes.some(n=>n.id===t.noteId))await writeNote(t.noteId,{resolved:true,resolvedAt:Date.now()});''',
    '''  if(done&&t.noteId&&notes.some(n=>n.id===t.noteId))await writeNote(t.noteId,{resolved:true,resolvedAt:Date.now()});
  if(done&&t.videoId)ctOnTaskDone(t);''')
rep('''  clientsCol.onSnapshot(snap=>{clients=snap.docs.map(d=>({id:d.id,...d.data()}));render()},()=>{});''',
    '''  clientsCol.onSnapshot(snap=>{clients=snap.docs.map(d=>({id:d.id,...d.data()}));render()},()=>{});
  ctBoot();''')
rep('''(view==="projects"||view==="notes")};''',
    '''(view==="projects"||view==="notes"||view==="content")};''')
rep('''<div class="toast" id="toast" hidden></div>''',
    '''<div class="ct-scrim" id="ct-ov" hidden></div>
<div class="ct-ask" id="ct-ask" hidden role="status" aria-live="polite"></div>
<div class="toast" id="toast" hidden></div>''')

# ---------- 2. Content section logic ----------
before_section(r"""/* ===== Content section (المحتوى) ===== */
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

function ctBoot(){
  if(!db)return;
  videosCol=db.collection("videos");
  videosCol.onSnapshot(snap=>{
    videos=snap.docs.map(d=>({id:d.id,...d.data()}));
    videosLoaded=true;
    if(ctOpenId&&ctOpenId!==CT_TPL_ID&&!videos.some(v=>v.id===ctOpenId))ctClose(false);
    if(view==="content")ctSmartRepaint(ctSelfV);
  },()=>{videosLoaded=true;if(view==="content")render()});
  db.doc("config/content").onSnapshot(d=>{
    ctRawCfg=d.exists?d.data():null;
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
    if(ctOpenId&&ctDirtyS&&ctSDraft&&ctSDraft.id===ctOpenId){
      next[ctOpenId]={blocks:ctClone(ctSDraft.blocks),at:Date.now()};
    }
    vscripts=next;
    vscriptsLoaded=true;
    if(ctSelfS&&wasLoaded)return;
    if(ctOpenId&&!ctDirtyS){
      ctSyncScriptDraft(ctOpenId);
      ctPaintDetail();
    }
  },()=>{vscriptsLoaded=true;if(ctOpenId)ctPaintDetail()});
}

/* ===== Script = page of blocks (Notion-style): text, heading, small heading, bullets, tasks, divider ===== */
const CT_COLORS=["green","blue","orange","purple","teal","red","gray"];
const CT_COLNAME={green:"أخضر",blue:"أزرق",orange:"برتقالي",purple:"بنفسجي",teal:"تركواز",red:"أحمر",gray:"رمادي"};
const CT_TYPES=["p","h","h2","li","td","hr"];
const CT_BTYPES=[{k:"p",n:"نص",ic:"text"},{k:"h",n:"عنوان",ic:"heading"},{k:"h2",n:"عنوان صغير",ic:"h2"},{k:"li",n:"نقط",ic:"list"},{k:"td",n:"مهام",ic:"checks"},{k:"hr",n:"فاصل",ic:"minus"}];
const CT_PH={p:"اكتب هنا، أو دوس / للبلوكات",h:"عنوان",h2:"عنوان صغير",li:"عنصر",td:"مهمة"};
const CT_LBL={p:"نص",h:"عنوان",h2:"عنوان صغير",li:"عنصر قايمة",td:"مهمة"};
const CT_TPL_ID="@tpl";
const ctBid=()=>"b"+sid();
function ctNormBlocks(arr){
  return (Array.isArray(arr)?arr:[]).filter(b=>b&&typeof b==="object").map(b=>{
    const t=CT_TYPES.includes(b.t)?b.t:"p";
    const o={id:b.id?String(b.id):ctBid(),t,x:t==="hr"?"":String(b.x==null?"":b.x)};
    if((t==="h"||t==="h2")&&CT_COLORS.includes(b.c))o.c=b.c;
    if(t==="td"&&b.d)o.d=true;
    return o;
  });
}
const ctFresh=blocks=>ctNormBlocks(blocks).map(b=>({...b,id:ctBid()}));
function ctNormTpl(t){
  const blocks=ctNormBlocks(t&&t.blocks);
  return {id:String(t&&t.id||"t"+sid()),name:String(t&&t.name||"").trim()||"قالب",blocks:blocks.length?blocks:[{id:ctBid(),t:"p",x:""}]};
}
// old scripts (sections / free text) show as blocks: every section is a heading with its text under it, free text is paragraphs
function ctTextBlocks(text){
  const out=[];
  String(text||"").split(/\r?\n/).forEach(line=>{
    if(!line.trim())return;
    const m=line.match(/^\s*[-•*]\s+(.*)$/);
    out.push(m?{id:ctBid(),t:"li",x:m[1]}:{id:ctBid(),t:"p",x:line.trim()});
  });
  return out;
}
function ctBlocksOf(doc,cfg){
  if(doc&&Array.isArray(doc.blocks)){const b=ctNormBlocks(doc.blocks);return b.length?b:[{id:ctBid(),t:"p",x:""}]}
  const out=[];
  if(doc&&doc.mode==="sections"){
    const map=doc.sections&&typeof doc.sections==="object"?doc.sections:{};
    const seen=new Set();
    (cfg.sections||[]).forEach(s=>{
      seen.add(s.id);
      out.push({id:ctBid(),t:"h",x:String(s.name||""),c:"green"});
      const tb=ctTextBlocks(map[s.id]);
      out.push(...(tb.length?tb:[{id:ctBid(),t:"p",x:""}]));
    });
    Object.keys(map).forEach(k=>{
      if(seen.has(k)||!String(map[k]||"").trim())return;
      out.push({id:ctBid(),t:"h",x:k,c:"green"},...ctTextBlocks(map[k]));
    });
  }
  out.push(...ctTextBlocks(doc&&doc.body));
  return out.length?out:[{id:ctBid(),t:"p",x:""}];
}

let ctTplDraft=null, ctTplSel="", ctTplT=null, ctDirtyT=false;
let ctSlash=null, ctSlashEl=null, ctGd=null, ctGripAt=0;
// the blocks being edited: a video's script, or the template in the template editor
const ctEd=()=>ctOpenId===CT_TPL_ID?(ctTplDraft?{blocks:ctTplDraft.blocks}:null):(ctSDraft&&ctSDraft.id===ctOpenId?{blocks:ctSDraft.blocks}:null);
const ctChanged=now=>{if(ctOpenId===CT_TPL_ID)ctSaveTpl(!!now);else ctSaveScript(!!now)};
const ctOpenObj=()=>ctOpenId===CT_TPL_ID?{id:CT_TPL_ID,tpl:true}:(ctOpenId?videos.find(v=>v.id===ctOpenId):null);

function ctBlockHtml(b){
  const grip=`<span class="ct-grip" data-ctgrip="${esc(b.id)}" contenteditable="false" role="button" aria-label="قايمة البلوك: دوس أو اسحب للترتيب" title="دوس للقايمة، اسحب للترتيب">${ctIc("grip")}</span>`;
  if(b.t==="hr")return `<div class="ct-brow ct-brow-hr" data-ctrow="${esc(b.id)}" contenteditable="false">${grip}<div class="ct-bk ct-hr" role="separator"><i></i></div></div>`;
  const cls="ct-bk ct-bk-"+b.t+(b.c?" ct-c-"+b.c:"")+(b.x?"":" ct-bk-e");
  const ed=`<div class="${cls}" data-ctbk="${esc(b.id)}" data-ph="${CT_PH[b.t]}">${b.x?esc(b.x):"<br>"}</div>`;
  let lead="";
  if(b.t==="li")lead=`<span class="ct-bu" contenteditable="false" aria-hidden="true"></span>`;
  if(b.t==="td")lead=`<button type="button" class="ct-cb${b.d?" done":""}" data-ctcb="${esc(b.id)}" contenteditable="false" role="checkbox" aria-checked="${!!b.d}" aria-label="تمت">${b.d?ctIc("check"):""}</button>`;
  return `<div class="ct-brow ct-brow-${b.t}${b.d?" fin":""}" data-ctrow="${esc(b.id)}">${grip}${lead}${ed}</div>`;
}
// the whole script is ONE editable area (like Notion): select all, drag across lines and copy work natively.
// The grip, bullet and checkbox inside it are contenteditable="false"; the data stays blocks[], rebuilt from what the user types.
function ctBlocksEditorHtml(blocks){
  const solo=blocks.length===1&&blocks[0].t==="p"&&!blocks[0].x;
  return `<div class="ct-page"><div class="ct-blocks${solo?" ct-solo":""}" id="ct-blocks" data-ctblocks="1" contenteditable="true" role="textbox" aria-multiline="true" aria-label="السكريبت" spellcheck="false">${blocks.map(ctBlockHtml).join("")}</div><div class="ct-tail" data-ctbkadd="1" aria-hidden="true"></div></div>`;
}
function ctRenderBlocks(focusId,pos){
  const box=document.getElementById("ct-blocks"),a=ctEd();
  if(!box||!a)return;
  box.classList.toggle("ct-solo",a.blocks.length===1&&a.blocks[0].t==="p"&&!a.blocks[0].x);
  box.innerHTML=a.blocks.map(ctBlockHtml).join("");
  if(focusId)ctFocusAt(focusId,pos);
}
function ctPosToRange(el,pos){
  const w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
  let n,acc=0;
  while((n=w.nextNode())){const l=n.nodeValue.length;if(pos<=acc+l)return [n,pos-acc];acc+=l}
  return [el,0];
}
function ctFocusAt(id,pos){
  const box=document.getElementById("ct-blocks"),el=box&&box.querySelector(`[data-ctbk="${CSS.escape(id)}"]`);
  if(!el)return;
  box.focus({preventScroll:true});
  const len=el.textContent.length;
  pos=pos==null?len:Math.max(0,Math.min(pos,len));
  const [n,o]=ctPosToRange(el,pos),r=document.createRange();
  r.setStart(n,o);r.collapse(true);
  const s=getSelection();s.removeAllRanges();s.addRange(r);
  el.scrollIntoView({block:"nearest"});
}
// selection <-> blocks: {s:{i,o},e:{i,o}} = block index and character offset of both ends
const ctIsRow=n=>!!(n&&n.nodeType===1&&n.classList.contains("ct-brow"));
function ctPoint(box,node,off,ed){
  const rows=[...box.children].filter(ctIsRow);
  let row=null,n=node;
  while(n&&n!==box){if(ctIsRow(n)&&n.parentNode===box){row=n;break}n=n.parentNode}
  if(!row){
    if(node!==box||!rows.length)return null;
    if(off>=rows.length){const i=rows.length-1,b=ed.blocks[i];return {i,o:b&&b.t!=="hr"?b.x.length:0}}
    return {i:off,o:0};
  }
  const i=ed.blocks.findIndex(b=>b.id===row.dataset.ctrow);
  if(i<0)return null;
  const bk=row.querySelector("[data-ctbk]");
  if(!bk)return {i,o:0};
  if(bk===node||bk.contains(node)){
    const r=document.createRange();r.selectNodeContents(bk);r.setEnd(node,off);
    return {i,o:r.toString().length};
  }
  return {i,o:(bk.compareDocumentPosition(node)&Node.DOCUMENT_POSITION_PRECEDING)?0:bk.textContent.length};
}
function ctSelPts(){
  const box=document.getElementById("ct-blocks"),ed=ctEd(),sel=getSelection();
  if(!box||!ed||!sel.rangeCount)return null;
  const r=sel.getRangeAt(0);
  if(!box.contains(r.startContainer)||!box.contains(r.endContainer))return null;
  const s=ctPoint(box,r.startContainer,r.startOffset,ed),e=ctPoint(box,r.endContainer,r.endOffset,ed);
  if(!s||!e)return null;
  return {s,e,collapsed:r.collapsed,multi:s.i!==e.i};
}
function ctSelText(p){
  const bl=ctEd().blocks,out=[];
  for(let i=p.s.i;i<=p.e.i;i++){
    const b=bl[i];
    if(b.t==="hr"){out.push("---");continue}
    out.push(b.x.slice(i===p.s.i?p.s.o:0,i===p.e.i?p.e.o:b.x.length));
  }
  return out.join("\n");
}
// replace what is selected (one or many blocks) with text; a «\n» in the text starts a new block
function ctReplaceSel(p,text){
  const ed=ctEd();if(!ed)return;
  const bl=ed.blocks,{s,e}=p,a=bl[s.i],z=bl[e.i];
  if(!a||!z||(a===z&&a.t==="hr"))return;
  const pre=a.t==="hr"?"":a.x.slice(0,s.o),post=z.t==="hr"?"":z.x.slice(e.o);
  const kind=(a.t==="li"||a.t==="td")?a.t:"p";
  const lines=String(text).split("\n");
  if(a.t==="hr"){a.t="p";delete a.c;delete a.d}
  let fid,fpos;
  if(lines.length===1){
    a.x=pre+lines[0]+post;bl.splice(s.i+1,e.i-s.i);
    fid=a.id;fpos=(pre+lines[0]).length;
  }else{
    a.x=pre+lines[0];
    const last={id:ctBid(),t:kind,x:lines[lines.length-1]+post};
    bl.splice(s.i+1,e.i-s.i,...lines.slice(1,-1).map(x=>({id:ctBid(),t:kind,x})),last);
    fid=last.id;fpos=lines[lines.length-1].length;
  }
  ctChanged(false);ctRenderBlocks(fid,fpos);
}
function ctSplit(i,a,b2){
  const ed=ctEd();if(!ed)return;
  const bl=ed.blocks,b=bl[i];
  if((b.t==="li"||b.t==="td")&&!b.x){b.t="p";delete b.d;ctChanged(false);ctRenderBlocks(b.id,0);return}
  const before=b.x.slice(0,a),after=b.x.slice(b2);
  b.x=before;
  const nb={id:ctBid(),t:(b.t==="li"||b.t==="td")?b.t:"p",x:after};
  bl.splice(i+1,0,nb);
  ctChanged(false);ctRenderBlocks(nb.id,0);
}
// Backspace at the start of a block: turn it into text, or join it to the one before
function ctBackStart(i){
  const ed=ctEd();if(!ed)return;
  const bl=ed.blocks,b=bl[i];
  if(!b)return;
  if(b.t!=="p"){b.t="p";delete b.c;delete b.d;ctChanged(false);ctRenderBlocks(b.id,0);return}
  if(i===0)return;
  const prev=bl[i-1];
  if(prev.t==="hr"){bl.splice(i-1,1);ctChanged(false);ctRenderBlocks(b.id,0);return}
  const plen=prev.x.length;
  prev.x+=b.x;bl.splice(i,1);
  ctChanged(false);ctRenderBlocks(prev.id,plen);
}
// Delete at the end of a block: pull the next one up
function ctForwardEnd(i){
  const ed=ctEd();if(!ed)return;
  const bl=ed.blocks,b=bl[i],nx=bl[i+1];
  if(!b||!nx)return;
  if(nx.t==="hr"){bl.splice(i+1,1);ctChanged(false);ctRenderBlocks(b.id,b.x.length);return}
  const plen=b.x.length;
  b.x+=nx.x;bl.splice(i+1,1);
  ctChanged(false);ctRenderBlocks(b.id,plen);
}
// the browser may change the structure itself (undo, drop…): rebuild the blocks from what is on the page
function ctSyncFromDom(box,ed,p){
  const old=new Map(ed.blocks.map(b=>[b.id,b])),seen=new Set(),out=[];
  [...box.childNodes].forEach(n=>{
    if(ctIsRow(n)){
      const b=old.get(n.dataset.ctrow);
      const bk=n.querySelector("[data-ctbk]");
      if(b&&!seen.has(b.id)){seen.add(b.id);if(b.t!=="hr"&&bk)b.x=bk.textContent;out.push(b)}
      else if(bk)out.push({id:ctBid(),t:"p",x:bk.textContent});
    }else if(n.textContent&&n.textContent.trim())out.push({id:ctBid(),t:"p",x:n.textContent});
  });
  ed.blocks.length=0;ed.blocks.push(...(out.length?out:[{id:ctBid(),t:"p",x:""}]));
  const k=Math.max(0,Math.min(p?p.s.i:0,ed.blocks.length-1));
  ctChanged(false);ctRenderBlocks(ed.blocks[k].id,p?p.s.o:0);
}
function ctOnInput(){
  const box=document.getElementById("ct-blocks"),ed=ctEd();
  if(!box||!ed)return;
  const p=ctSelPts();
  const rows=[...box.children].filter(ctIsRow);
  const same=rows.length===ed.blocks.length&&rows.every((r,k)=>r.dataset.ctrow===ed.blocks[k].id)&&box.children.length===rows.length;
  if(!same){ctSyncFromDom(box,ed,p);return}
  rows.forEach((r,k)=>{
    const b=ed.blocks[k],bk=r.querySelector("[data-ctbk]");
    if(!bk||b.t==="hr")return;
    const x=bk.textContent;
    if(x!==b.x){b.x=x}
    bk.classList.toggle("ct-bk-e",!b.x);
  });
  box.classList.toggle("ct-solo",ed.blocks.length===1&&ed.blocks[0].t==="p"&&!ed.blocks[0].x);
  const cur=p&&ed.blocks[p.s.i];
  if(cur&&cur.t==="p"&&p.collapsed&&/^\/[^\s/]*$/.test(cur.x)){
    const bk=box.querySelector(`[data-ctbk="${CSS.escape(cur.id)}"]`);
    if(bk)ctSlashOpen(bk,cur.id,cur.x.slice(1));
  }else ctSlashClose();
  ctChanged(false);
}
function ctSelectAll(e){
  const box=document.getElementById("ct-blocks"),p=ctSelPts();
  if(!box||!p)return;
  e.preventDefault();
  const b=ctEd().blocks[p.s.i],sel=getSelection(),r=document.createRange();
  // first press selects the line you are in, the next one selects the whole page (like Notion)
  if(!p.multi&&b.t!=="hr"&&b.x&&!(!p.collapsed&&p.s.o===0&&p.e.o===b.x.length)){
    const bk=box.querySelector(`[data-ctbk="${CSS.escape(b.id)}"]`);
    if(bk){r.selectNodeContents(bk);sel.removeAllRanges();sel.addRange(r);return}
  }
  r.selectNodeContents(box);sel.removeAllRanges();sel.addRange(r);
}
function ctBlockKey(e){
  const ed=ctEd();
  if(!ed||e.isComposing)return;
  if(ctSlash){
    if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();ctSlashMove(e.key==="ArrowDown"?1:-1);return}
    if(e.key==="Enter"){const it=ctSlashItems()[ctSlash.idx];if(it){e.preventDefault();ctSlashPick(it.k);return}ctSlashClose()}
  }
  const mod=e.metaKey||e.ctrlKey,k=(e.key||"").toLowerCase();
  if(mod&&!e.altKey&&k==="a"){ctSelectAll(e);return}
  if(mod&&!e.altKey&&(k==="b"||k==="i"||k==="u")){e.preventDefault();return}
  if(e.altKey&&(e.key==="ArrowUp"||e.key==="ArrowDown")){
    const p=ctSelPts();if(!p)return;
    e.preventDefault();
    const bl=ed.blocks,i=p.s.i,j=i+(e.key==="ArrowUp"?-1:1);
    if(j<0||j>=bl.length)return;
    const id=bl[i].id,pos=p.s.o;
    [bl[i],bl[j]]=[bl[j],bl[i]];
    ctChanged(false);ctRenderBlocks(id,pos);
  }
}
// structural edits go through the blocks; plain typing and deleting inside a line stay native
document.addEventListener("beforeinput",e=>{
  if(view!=="content"||!e.target||e.target.id!=="ct-blocks")return;
  const ed=ctEd(),p=ctSelPts();
  if(!ed||!p)return;
  const t=e.inputType||"";
  if(t==="insertFromDrop"||t==="deleteByDrag"){e.preventDefault();return}
  if(t==="insertParagraph"){
    e.preventDefault();
    if(p.multi||!p.collapsed&&p.s.i!==p.e.i)ctReplaceSel(p,"\n");else ctSplit(p.s.i,p.s.o,p.e.o);
    return;
  }
  if(t==="insertLineBreak"){
    e.preventDefault();
    if(p.multi||!p.collapsed)ctReplaceSel(p,"\n");
    else{const b=ed.blocks[p.s.i];if(b&&b.t!=="hr"){b.x=b.x.slice(0,p.s.o)+"\n"+b.x.slice(p.s.o);ctChanged(false);ctRenderBlocks(b.id,p.s.o+1)}}
    return;
  }
  const back=t==="deleteContentBackward"||t==="deleteWordBackward"||t==="deleteSoftLineBackward"||t==="deleteHardLineBackward";
  const fwd=t==="deleteContentForward"||t==="deleteWordForward"||t==="deleteSoftLineForward"||t==="deleteHardLineForward";
  if(back||fwd||t==="deleteByCut"||t==="deleteContent"){
    if(p.multi){e.preventDefault();ctReplaceSel(p,"");return}
    if(p.collapsed&&back&&p.s.o===0){e.preventDefault();ctBackStart(p.s.i);return}
    if(p.collapsed&&fwd){const b=ed.blocks[p.s.i];if(b&&b.t!=="hr"&&p.s.o>=b.x.length){e.preventDefault();ctForwardEnd(p.s.i);return}}
    return;
  }
  if((t==="insertText"||t==="insertReplacementText")&&p.multi){e.preventDefault();ctReplaceSel(p,e.data||"")}
},true);
document.addEventListener("compositionstart",e=>{
  if(view!=="content"||!e.target||e.target.id!=="ct-blocks")return;
  const p=ctSelPts();
  if(p&&p.multi)ctReplaceSel(p,"");
},true);
document.addEventListener("copy",e=>{
  if(view!=="content"||!e.target||!e.target.closest||!e.target.closest("#ct-blocks"))return;
  const p=ctSelPts();
  if(!p||p.collapsed)return;
  e.preventDefault();e.clipboardData.setData("text/plain",ctSelText(p));
},true);
document.addEventListener("cut",e=>{
  if(view!=="content"||!e.target||!e.target.closest||!e.target.closest("#ct-blocks"))return;
  const p=ctSelPts();
  if(!p||p.collapsed)return;
  e.preventDefault();e.clipboardData.setData("text/plain",ctSelText(p));
  ctReplaceSel(p,"");
},true);
document.addEventListener("paste",e=>{
  if(view!=="content"||!e.target||!e.target.closest||!e.target.closest("#ct-blocks"))return;
  const p=ctSelPts();
  if(!p)return;
  e.preventDefault();
  const txt=((e.clipboardData&&e.clipboardData.getData("text/plain"))||"").replace(/\r\n?/g,"\n");
  if(txt)ctReplaceSel(p,txt);
},true);
// the line you are in shows its placeholder; the grip and checkbox never take the caret or the selection
document.addEventListener("selectionchange",()=>{
  const box=document.getElementById("ct-blocks");
  if(!box)return;
  const s=getSelection(),prev=box.querySelector(".ct-here");
  let cur=null;
  if(s.rangeCount&&box.contains(s.anchorNode)){const n=s.anchorNode,el=n.nodeType===1?n:n.parentElement;cur=el&&el.closest?el.closest("[data-ctbk]"):null}
  if(prev&&prev!==cur)prev.classList.remove("ct-here");
  if(cur&&!cur.classList.contains("ct-here"))cur.classList.add("ct-here");
});
document.addEventListener("mousedown",e=>{
  if(e.target&&e.target.closest&&e.target.closest("#ct-blocks [data-ctgrip],#ct-blocks [data-ctcb]"))e.preventDefault();
},true);

// «/» menu
const ctSlashItems=()=>{const q=((ctSlash&&ctSlash.q)||"").trim();return CT_BTYPES.filter(t=>!q||t.n.includes(q)||t.k===q.toLowerCase())};
function ctSlashOpen(el,id,q,keepIdx){
  const idx=keepIdx&&ctSlash&&ctSlash.id===id?ctSlash.idx:0;
  ctSlash={id,q,idx};
  const items=ctSlashItems();
  if(!items.length){ctSlashClose();return}
  if(ctSlash.idx>=items.length)ctSlash.idx=0;
  if(!ctSlashEl){
    ctSlashEl=document.createElement("div");
    ctSlashEl.className="ct-pop ct-slash";ctSlashEl.dir="rtl";ctSlashEl.setAttribute("role","listbox");ctSlashEl.setAttribute("aria-label","البلوكات");
    ctSlashEl.addEventListener("pointerdown",ev=>ev.preventDefault());
    document.body.appendChild(ctSlashEl);
  }
  ctSlashEl.innerHTML=items.map((t,k)=>`<button type="button" class="ct-mi ct-mi-btn${k===ctSlash.idx?" on":""}" role="option" aria-selected="${k===ctSlash.idx}" tabindex="-1" data-ctslash="${t.k}">${ctIc(t.ic)}<span>${t.n}</span></button>`).join("")+`<div class="ct-hint2">اكتب للتصفية. Esc يقفل من غير ما يضيف حاجة.</div>`;
  const r=el.getBoundingClientRect(),w=ctSlashEl.offsetWidth,h=ctSlashEl.offsetHeight;
  const left=Math.max(8,Math.min(r.right-w,innerWidth-8-w));
  let top=r.bottom+6;if(top+h>innerHeight-8)top=Math.max(8,r.top-6-h);
  ctSlashEl.style.left=left+"px";ctSlashEl.style.top=top+"px";
}
function ctSlashMove(d){
  if(!ctSlash)return;
  const n=ctSlashItems().length;if(!n)return;
  ctSlash.idx=(ctSlash.idx+d+n)%n;
  const el=document.querySelector(`[data-ctbk="${CSS.escape(ctSlash.id)}"]`);
  if(el)ctSlashOpen(el,ctSlash.id,ctSlash.q,true);
}
function ctSlashClose(){ctSlash=null;if(ctSlashEl){ctSlashEl.remove();ctSlashEl=null}}
function ctSlashPick(k){
  const ed=ctEd();
  if(!ed||!ctSlash)return;
  const id=ctSlash.id,i=ed.blocks.findIndex(b=>b.id===id);
  ctSlashClose();
  if(i<0)return;
  const b=ed.blocks[i];
  b.t=k;b.x="";delete b.c;delete b.d;
  if(k==="hr"){const nb={id:ctBid(),t:"p",x:""};ed.blocks.splice(i+1,0,nb);ctChanged(false);ctRenderBlocks(nb.id,0);return}
  ctChanged(false);ctRenderBlocks(id,0);
}

// block menu (the handle)
function ctBlockMenu(grip,id){
  const ed=ctEd(),b=ed&&ed.blocks.find(x=>x.id===id);
  if(!b)return;
  const conv=CT_BTYPES.map(t=>`<button type="button" class="ct-mi ct-mi-btn${b.t===t.k?" on":""}" role="menuitem" data-ctconv="${esc(id)}|${t.k}">${ctIc(t.ic)}<span>${t.n}</span>${b.t===t.k?`<span class="ct-ck">${ctIc("check")}</span>`:""}</button>`).join("");
  const colors=(b.t==="h"||b.t==="h2")?`<div class="ct-grp">لون الخلفية</div><div class="ct-swatches"><button type="button" class="ct-sw none${b.c?"":" on"}" data-ctcolor="${esc(id)}|" aria-label="من غير لون"></button>${CT_COLORS.map(c=>`<button type="button" class="ct-sw ct-c-${c}${b.c===c?" on":""}" data-ctcolor="${esc(id)}|${c}" aria-label="${CT_COLNAME[c]}"></button>`).join("")}</div>`:"";
  ctPopOpen(grip,`<div class="ct-grp">حوّل لـ</div>${conv}${colors}<div class="ct-sep"></div><button type="button" class="ct-mi ct-mi-btn" role="menuitem" data-ctdup="${esc(id)}">${ctIc("copy")}<span>كرر</span></button><button type="button" class="ct-mi ct-mi-btn danger" role="menuitem" data-ctbkdel="${esc(id)}">${ctIc("trash")}<span>امسح</span></button>`,"قايمة البلوك");
}
function ctBlockConvert(id,k){
  const ed=ctEd();if(!ed)return;
  const i=ed.blocks.findIndex(b=>b.id===id);if(i<0)return;
  const b=ed.blocks[i];
  if(k==="hr"){
    const nb={id:ctBid(),t:"hr",x:""};
    if(!b.x)ed.blocks[i]=nb;else ed.blocks.splice(i+1,0,nb);
    ctChanged(false);ctRenderBlocks(null);return;
  }
  b.t=k;
  if(k!=="h"&&k!=="h2")delete b.c;
  if(k!=="td")delete b.d;
  ctChanged(false);ctRenderBlocks(id);
}
function ctBlockDelete(id){
  const ed=ctEd();if(!ed)return;
  const i=ed.blocks.findIndex(b=>b.id===id);if(i<0)return;
  const snap=ctClone(ed.blocks),label=ed.blocks[i].x||CT_LBL[ed.blocks[i].t]||"بلوك";
  ed.blocks.splice(i,1);
  if(!ed.blocks.length)ed.blocks.push({id:ctBid(),t:"p",x:""});
  ctChanged(false);ctRenderBlocks(null);
  toast(`اتمسح «${clip(label,24)}»`,()=>{
    const e2=ctEd();if(!e2)return;
    if(ctOpenId===CT_TPL_ID)ctTplDraft.blocks=snap;else ctSDraft.blocks=snap;
    ctChanged(false);ctRenderBlocks(null);
  });
}

// drag a block by its handle
function ctGripEnd(commit){
  if(!ctGd)return;
  const d=ctGd;ctGd=null;
  document.body.classList.remove("ct-gripping");
  const box=document.getElementById("ct-blocks");
  if(box){const ln=box.querySelector(".ct-dropln");if(ln)ln.remove()}
  d.row.classList.remove("ct-dragging");
  if(!d.on)return;
  ctGripAt=Date.now();
  if(!commit)return;
  const ed=ctEd();if(!ed)return;
  const from=ed.blocks.findIndex(b=>b.id===d.id);if(from<0)return;
  const [mv]=ed.blocks.splice(from,1);
  ed.blocks.splice(d.to,0,mv);
  ctChanged(false);ctRenderBlocks(null);
}
document.addEventListener("pointerdown",e=>{
  const g=e.target&&e.target.closest&&e.target.closest("[data-ctgrip]");
  if(!g||(e.pointerType==="mouse"&&e.button!==0))return;
  ctGd={id:g.dataset.ctgrip,x0:e.clientX,y0:e.clientY,on:false,row:g.closest(".ct-brow"),to:0};
  try{g.setPointerCapture(e.pointerId)}catch(_){}
});
document.addEventListener("pointermove",e=>{
  if(!ctGd)return;
  if(!ctGd.on){
    if(Math.hypot(e.clientX-ctGd.x0,e.clientY-ctGd.y0)<6)return;
    ctGd.on=true;ctGd.row.classList.add("ct-dragging");document.body.classList.add("ct-gripping");ctPopClose(false);
  }
  const box=document.getElementById("ct-blocks");if(!box)return;
  const rows=[...box.querySelectorAll(".ct-brow")].filter(r=>r!==ctGd.row);
  let idx=rows.length;
  for(let k=0;k<rows.length;k++){const r=rows[k].getBoundingClientRect();if(e.clientY<r.top+r.height/2){idx=k;break}}
  ctGd.to=idx;
  let ln=box.querySelector(".ct-dropln");
  if(!ln){ln=document.createElement("div");ln.className="ct-dropln";ln.contentEditable="false"}
  box.insertBefore(ln,rows[idx]||null);
});
document.addEventListener("pointerup",()=>ctGripEnd(true));
document.addEventListener("pointercancel",()=>ctGripEnd(false));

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

async function ctDeleteVideo(id){
  const v=videos.find(x=>x.id===id);
  if(!v)return;
  if(ctOpenId===id)ctFlush();
  const sc=vscripts[id]?ctClone(vscripts[id]):null;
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
""")

# ---------- 3. Styles (single --ct-* token block, zero raw px below it) ----------
css(r"""/* ===== Content section tokens (from design/content-board/index.html) ===== */
:root{
  --ct-on-accent:#FFFFFF;--ct-red:#B5352B;
  --ct-s-0:#6E665A;--ct-s-1:#2557B8;--ct-s-2:#9A5A12;--ct-s-3:#6B46B0;--ct-s-4:#1B6F61;--ct-s-5:#2F7339;
  --ct-shadow:0 10px 24px rgba(36,32,27,.18);
  --ct-scrim:rgba(36,32,27,.42);
  --ct-on-ink-hover:var(--muted);
  --ct-sp-0:2px;--ct-sp-1:4px;--ct-sp-2:8px;--ct-sp-3:12px;--ct-sp-4:16px;--ct-sp-5:20px;--ct-sp-6:24px;--ct-sp-7:32px;--ct-sp-8:48px;
  --ct-fs-xs:12px;--ct-fs-sm:13px;--ct-fs-md:14px;--ct-fs-base:15px;--ct-fs-xl:24px;
  --ct-r-xs:6px;--ct-r-sm:8px;--ct-r-card:10px;--ct-r-md:12px;--ct-r-lg:16px;--ct-r-pill:999px;
  --ct-bw:1px;--ct-bw-strong:2px;--ct-bw-dash:1.5px;
  --ct-ctl:40px;--ct-ctl-touch:44px;--ct-icon:16px;--ct-dot:9px;--ct-add:28px;
  --ct-col-w:164px;--ct-panel-w:400px;--ct-main-min:420px;--ct-modal-w:700px;--ct-modal-h:86vh;
  --ct-row:32px;--ct-label-w:96px;--ct-pop-w:320px;--ct-rows-w:560px;
  --ct-slot-h:64px;--ct-dur:.12s;
  --ct-fs-lg:18px;--ct-bw-dot:3px;--ct-tint:24%;--ct-bu:6px;--ct-bu-top:14px;--ct-cb:20px;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --ct-on-accent:#101114;--ct-red:#E5645F;
  --ct-s-0:#B3B7BE;--ct-s-1:#8DB6F7;--ct-s-2:#E0A15E;--ct-s-3:#B79CF0;--ct-s-4:#6CC3B2;--ct-s-5:#7DC48A;
  --ct-shadow:0 10px 24px rgba(0,0,0,.5);--ct-scrim:rgba(0,0,0,.55);
}}
:root[data-theme="dark"]{
  --ct-on-accent:#101114;--ct-red:#E5645F;
  --ct-s-0:#B3B7BE;--ct-s-1:#8DB6F7;--ct-s-2:#E0A15E;--ct-s-3:#B79CF0;--ct-s-4:#6CC3B2;--ct-s-5:#7DC48A;
  --ct-shadow:0 10px 24px rgba(0,0,0,.5);--ct-scrim:rgba(0,0,0,.55);
}

/* Full-width content workspace & hide old dock on content page */
html body.v-content #dock-empty,html body.v-content #dk-grip,html body.v-content #dk-show{display:none!important}
html body.dz.v-content .wrap>.maincol>*:not(.tabs){max-width:none!important;margin-inline:0}
html body.dz.v-content .wrap>.maincol{padding:var(--ct-sp-4) var(--ct-sp-6) var(--ct-sp-7);min-width:0}
html body.v-content .wrap{max-width:none!important}
html body.v-content #view{min-width:0;width:100%}

/* Layout shell */
html body .ct-shell{display:flex;gap:var(--ct-sp-4);align-items:flex-start;width:100%;min-width:0}
html body .ct-main{flex:1;min-width:0;display:flex;flex-direction:column;gap:var(--ct-sp-4)}
html body .ct-head{display:flex;align-items:center;gap:var(--ct-sp-3);flex-wrap:wrap}
html body .ct-views{display:inline-flex;gap:var(--ct-sp-1);background:var(--grid);border-radius:var(--ct-r-md);padding:var(--ct-sp-1)}
html body .ct-vw{all:unset;box-sizing:border-box;cursor:pointer;display:inline-flex;align-items:center;gap:var(--ct-sp-2);border-radius:var(--ct-r-sm);padding:var(--ct-sp-1) var(--ct-sp-3);font-size:var(--ct-fs-sm);color:var(--muted)}
html body .ct-vw.on{background:var(--sheet);color:var(--ink);font-weight:600}
html body .ct-tools{margin-inline-start:auto;display:flex;gap:var(--ct-sp-2);align-items:center;flex-wrap:wrap}
html body .ct-chip{all:unset;box-sizing:border-box;cursor:pointer;display:inline-flex;align-items:center;gap:var(--ct-sp-2);border:var(--ct-bw) solid var(--line);background:var(--sheet);border-radius:var(--ct-r-pill);padding:var(--ct-sp-1) var(--ct-sp-3);font-size:var(--ct-fs-sm);color:var(--ink);min-height:var(--ct-row)}
html body .ct-chip:hover{background:var(--grid)}
html body .ct-chip.on{background:var(--accent-soft);border-color:var(--accent);color:var(--accent);font-weight:600}
html body .ct-clearf{color:var(--muted)}
html body .ct-btn{all:unset;box-sizing:border-box;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:var(--ct-sp-2);border:var(--ct-bw) solid var(--line);background:var(--sheet);border-radius:var(--ct-r-md);padding:var(--ct-sp-2) var(--ct-sp-4);min-height:var(--ct-ctl);font-size:var(--ct-fs-md);color:var(--ink);white-space:nowrap}
html body .ct-btn:hover{background:var(--grid)}
html body .ct-btn.pri{background:var(--accent);border-color:var(--accent);color:var(--ct-on-accent);font-weight:600}
html body .ct-btn.pri:hover{filter:brightness(1.08)}
html body .ct-btn.wide{width:100%}
html body .ct-btn.ct-icbtn{padding:var(--ct-sp-2);min-width:var(--ct-ctl)}
html body .ct-btn.ct-delbtn{padding:var(--ct-sp-2);min-width:var(--ct-ctl);color:var(--muted)}
html body .ct-btn.ct-delbtn:hover{color:var(--ct-red);border-color:var(--ct-red)}
html body .ct-ico{width:var(--ct-icon);height:var(--ct-icon);flex:none;stroke:currentColor;fill:none;stroke-width:var(--ct-bw-strong);stroke-linecap:round;stroke-linejoin:round}
html body .ct-dot{width:var(--ct-dot);height:var(--ct-dot);border-radius:50%;background:var(--c,var(--muted));flex:none;display:inline-block}
html body .ct-st{display:inline-flex;align-items:center;gap:var(--ct-sp-2)}
html body .ct-tag{background:var(--grid);border-radius:var(--ct-r-xs);padding:var(--ct-bw) var(--ct-sp-2);color:var(--ink);display:inline-block}
html body .ct-num{font-variant-numeric:tabular-nums;color:var(--ink)}
html body .ct-dash{color:var(--muted)}
html body .ct-muted{color:var(--muted)}

/* Focus rings */
html body .ct-btn:focus-visible,html body .ct-chip:focus-visible,html body .ct-vw:focus-visible,html body .ct-card:focus-visible,html body .ct-add:focus-visible,html body .ct-card-mv:focus-visible,html body .ct-more:focus-visible,html body .ct-th-btn:focus-visible,html body .ct-opt:focus-visible,html body .ct-mi-btn:focus-visible,html body .ct-act:focus-visible,html body .ct-ask-btn:focus-visible{outline:var(--ct-bw-strong) solid var(--accent);outline-offset:var(--ct-sp-0)}

/* Board */
html body .ct-stage{width:100%;min-width:0}
html body .ct-board{display:flex;gap:var(--ct-sp-3);align-items:flex-start;overflow-x:auto;padding-bottom:var(--ct-sp-4);min-width:0;-webkit-overflow-scrolling:touch}
html body .ct-col{flex:1 0 var(--ct-col-w);min-width:var(--ct-col-w);position:relative;background:var(--grid);border-radius:var(--ct-r-md);padding:var(--ct-sp-2);display:flex;flex-direction:column;gap:var(--ct-sp-2)}
html body .ct-col-list{display:flex;flex-direction:column;gap:var(--ct-sp-2)}
html body .ct-ch{display:flex;align-items:center;gap:var(--ct-sp-2);padding:var(--ct-sp-1) var(--ct-sp-2);font-size:var(--ct-fs-sm);font-weight:600}
html body .ct-cname{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
html body .ct-cnt{color:var(--muted);font-weight:400;font-variant-numeric:tabular-nums}
html body .ct-add{all:unset;box-sizing:border-box;cursor:pointer;margin-inline-start:auto;color:var(--muted);width:var(--ct-add);height:var(--ct-add);border-radius:var(--ct-r-sm);display:grid;place-items:center;flex:none}
html body .ct-add:hover{background:var(--sheet);color:var(--ink)}
html body .ct-card{background:var(--sheet);border:var(--ct-bw) solid var(--line);border-radius:var(--ct-r-card);padding:var(--ct-sp-3);font-size:var(--ct-fs-md);line-height:1.5;display:flex;flex-direction:column;gap:var(--ct-sp-2);text-align:start;cursor:pointer;user-select:none;-webkit-touch-callout:none}
html body .ct-card:hover{border-color:var(--muted)}
html body .ct-card.sel{border-color:var(--accent);box-shadow:0 0 0 var(--ct-bw) var(--accent)}
html body .ct-card-top{display:flex;align-items:flex-start;gap:var(--ct-sp-1)}
html body .ct-card .ct-t{flex:1;min-width:0;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-weight:500;overflow-wrap:anywhere}
html body .ct-card-mv{all:unset;box-sizing:border-box;cursor:pointer;color:var(--muted);width:var(--ct-add);height:var(--ct-add);border-radius:var(--ct-r-xs);display:grid;place-items:center;flex:none;margin-top:calc(var(--ct-sp-0) * -1);margin-inline-end:calc(var(--ct-sp-1) * -1)}
html body .ct-card-mv:hover{background:var(--grid);color:var(--ink)}
html body .ct-meta{display:flex;align-items:center;gap:var(--ct-sp-2);flex-wrap:wrap;font-size:var(--ct-fs-xs);color:var(--muted)}
html body .ct-more{all:unset;box-sizing:border-box;cursor:pointer;color:var(--muted);font-size:var(--ct-fs-xs);padding:var(--ct-sp-1) var(--ct-sp-2);border-radius:var(--ct-r-sm);text-align:start}
html body .ct-more:hover{background:var(--sheet);color:var(--ink)}
html body .ct-empty{border:var(--ct-bw-dash) dashed var(--line);border-radius:var(--ct-r-card);padding:var(--ct-sp-5) var(--ct-sp-3);text-align:center;color:var(--muted);font-size:var(--ct-fs-sm)}
html body .ct-card.ct-lift{box-shadow:var(--ct-shadow);border-color:var(--accent);z-index:40;pointer-events:none;transition:none}
html body .ct-slot{border:var(--ct-bw-dash) dashed var(--accent);border-radius:var(--ct-r-card);min-height:var(--ct-slot-h);display:grid;place-items:center;color:var(--accent);font-size:var(--ct-fs-xs);background:var(--accent-soft)}
body.ctdrag-on,body.ctdrag-on *{user-select:none!important;-webkit-user-select:none!important;cursor:grabbing!important}

/* Table */
html body .ct-tbl-wrap{width:100%;overflow-x:auto;border:var(--ct-bw) solid var(--line);border-radius:var(--ct-r-md);background:var(--sheet)}
html body .ct-tbl{width:100%;border-collapse:separate;border-spacing:0;font-size:var(--ct-fs-md);background:var(--sheet)}
html body .ct-tbl th{font-weight:500;color:var(--muted);text-align:start;padding:0;background:var(--grid);font-size:var(--ct-fs-sm);white-space:nowrap}
html body .ct-th-btn{all:unset;box-sizing:border-box;cursor:pointer;display:flex;align-items:center;gap:var(--ct-sp-1);width:100%;padding:var(--ct-sp-3) var(--ct-sp-4);color:inherit;font-weight:inherit}
html body .ct-th-btn:hover,html body .ct-th-btn.on{color:var(--ink)}
html body .ct-tbl td{padding:var(--ct-sp-3) var(--ct-sp-4);border-top:var(--ct-bw) solid var(--line);vertical-align:middle}
html body .ct-tbl tbody tr{cursor:pointer}
html body .ct-tbl tbody tr:hover td{background:var(--paper)}
html body .ct-tbl tbody tr.sel td{background:var(--accent-soft)}
html body .ct-td-t{font-weight:500;min-width:var(--ct-col-w)}
html body .ct-tlink{color:var(--accent);text-decoration:underline;text-underline-offset:var(--ct-sp-0)}
html body .ct-tbl-empty{text-align:center;color:var(--muted);padding:var(--ct-sp-7)!important;cursor:default}

/* Side panel (desktop 1280+) & modal / mobile */
html body .ct-panel{width:var(--ct-panel-w);max-width:calc(100% - var(--ct-main-min) - var(--ct-sp-4));flex:none;border:var(--ct-bw) solid var(--line);background:var(--sheet);border-radius:var(--ct-r-lg);padding:var(--ct-sp-5);max-height:calc(100vh - var(--ct-sp-7));overflow-y:auto;position:sticky;top:var(--ct-sp-4)}
html body .ct-rz{flex:none;align-self:stretch;width:var(--ct-sp-4);margin-inline:calc(var(--ct-sp-4) * -1);cursor:col-resize;position:relative;touch-action:none;border-radius:var(--ct-r-lg);outline:none}
html body .ct-rz::after{content:"";position:absolute;inset-block:calc(50% - var(--ct-sp-6));inset-inline:calc(50% - var(--ct-sp-0));background:var(--line);border-radius:var(--ct-r-lg)}
html body .ct-rz:hover::after,html body .ct-rz:focus-visible::after,html body .ct-rz.on::after{background:var(--accent);inset-block:0}
html body.ct-resizing{user-select:none;cursor:col-resize}
html body .ct-scrim{position:fixed;inset:0;background:var(--ct-scrim);display:grid;place-items:center;z-index:50;padding:var(--ct-sp-4)}
html body .ct-scrim[hidden]{display:none!important}
html body .ct-modal{width:min(var(--ct-modal-w),100%);max-height:var(--ct-modal-h);background:var(--sheet);border:var(--ct-bw) solid var(--line);border-radius:var(--ct-r-lg);padding:var(--ct-sp-6);overflow-y:auto;box-shadow:var(--ct-shadow)}
html body .ct-modal.ct-full{width:100%;height:100%;max-height:none;border-radius:0;border:0;padding:var(--ct-sp-4)}
html body .ct-scrim:has(.ct-full){padding:0}
html body .ct-modebtn{display:none}
@media (min-width:1280px){html body .ct-modebtn{display:inline-flex}}

/* Card detail internals */
html body .ct-detail{display:flex;flex-direction:column;gap:var(--ct-sp-4);min-height:0}
html body .ct-dtop{display:flex;align-items:center;gap:var(--ct-sp-1);flex-wrap:nowrap}
html body .ct-dtop .ct-btn:not(.ct-icbtn):not(.ct-delbtn){padding:var(--ct-sp-2) var(--ct-sp-3)}
html body .ct-dtop .ct-sp{flex:1;min-width:0}
html body .ct-saved{font-size:var(--ct-fs-xs);color:var(--muted);display:inline-flex;align-items:center;gap:var(--ct-sp-1);white-space:nowrap;flex:none}
html body .ct-saved.err{color:var(--ct-red)}
html body .ct-dtitle{width:100%;border:0;background:transparent;color:var(--ink);font:inherit;font-size:var(--ct-fs-xl);font-weight:700;line-height:1.35;margin:0;padding:var(--ct-sp-1) 0;resize:none;overflow:hidden;outline:none;border-radius:var(--ct-r-xs)}
html body .ct-dtitle:focus-visible{box-shadow:0 var(--ct-bw-strong) 0 var(--accent)}
html body .ct-fields{display:grid;grid-template-columns:var(--ct-label-w) minmax(0,1fr);gap:var(--ct-sp-1) var(--ct-sp-3);font-size:var(--ct-fs-md);align-items:center;padding:var(--ct-sp-3) 0;border-top:var(--ct-bw) solid var(--line);border-bottom:var(--ct-bw) solid var(--line)}
html body .ct-modal:not(.ct-full) .ct-fields{grid-template-columns:var(--ct-label-w) minmax(0,1fr) var(--ct-label-w) minmax(0,1fr)}
html body .ct-fields .ct-k{color:var(--muted);font-size:var(--ct-fs-sm)}
html body .ct-fields .ct-v{min-height:var(--ct-row);display:flex;align-items:center;gap:var(--ct-sp-2);border-radius:var(--ct-r-sm);min-width:0}
html body .ct-in{width:100%;min-width:0;min-height:var(--ct-row);border:var(--ct-bw) solid transparent;background:transparent;color:var(--ink);font:inherit;font-size:var(--ct-fs-md);border-radius:var(--ct-r-sm);padding:var(--ct-sp-1) var(--ct-sp-2);box-sizing:border-box}
html body .ct-in:hover{background:var(--grid)}
html body .ct-in:focus{outline:none;background:var(--paper);border-color:var(--accent)}
html body .ct-url-row{display:flex;align-items:center;gap:var(--ct-sp-1);width:100%;min-width:0}
html body .ct-url-go{display:grid;place-items:center;width:var(--ct-add);height:var(--ct-add);border-radius:var(--ct-r-xs);color:var(--accent);flex:none}
html body .ct-url-go:hover{background:var(--grid)}
html body .ct-in.ct-date{width:auto;max-width:100%}
html body .ct-sel{all:unset;box-sizing:border-box;cursor:pointer;display:inline-flex;align-items:center;gap:var(--ct-sp-2);min-height:var(--ct-row);padding:var(--ct-sp-1) var(--ct-sp-2);border-radius:var(--ct-r-sm);color:var(--ink);font-size:var(--ct-fs-md);max-width:100%}
html body .ct-sel:hover,html body .ct-sel[aria-expanded="true"]{background:var(--grid)}
html body .ct-sel:focus-visible{outline:var(--ct-bw-strong) solid var(--accent);outline-offset:var(--ct-sp-0)}
html body .ct-sel.ct-blank{color:var(--muted)}
html body .ct-sel svg{color:var(--muted)}
html body .ct-vrow{display:flex;gap:var(--ct-sp-2);align-items:flex-end;width:100%}
html body .ct-vin{display:flex;flex-direction:column;gap:var(--ct-sp-0);flex:1;min-width:0;font-size:var(--ct-fs-xs);color:var(--muted)}
html body .ct-vin .ct-in{border-color:var(--line)}
html body .ct-addf{display:flex;flex-wrap:wrap;gap:var(--ct-sp-2)}
html body .ct-today-row{display:flex}
html body .ct-in.ct-date.ct-blank{color:var(--muted)}
html body .ct-in.ct-url{direction:rtl;text-align:right;unicode-bidi:plaintext}
html body .ct-btn.ct-on{background:var(--accent-soft);border-color:var(--accent);color:var(--ink);font-weight:600}

/* Script area */
html body .ct-script{display:flex;flex-direction:column;gap:var(--ct-sp-3)}
/* script blocks */
html body .ct-page{display:flex;flex-direction:column;min-height:50vh}
html body .ct-blocks{display:flex;flex-direction:column;gap:var(--ct-sp-1);position:relative;outline:none}
html body .ct-tail{flex:1;min-height:var(--ct-sp-5);cursor:text}
html body .ct-grip,html body .ct-bu,html body .ct-cb,html body .ct-hr{user-select:none;-webkit-user-select:none}
html body .ct-brow{display:flex;align-items:flex-start;gap:var(--ct-sp-2);position:relative}
html body .ct-brow-h{margin-top:var(--ct-sp-2)}
/* break-spaces + !important: with a rich editing area Chrome sometimes dropped the space before the next typed letter (measured ~10% of lines) */
html body .ct-bk{flex:1;min-width:0;padding:var(--ct-sp-1) var(--ct-sp-2);border-radius:var(--ct-r-sm);line-height:1.85;font-size:var(--ct-fs-base);color:var(--ink);white-space:break-spaces!important;word-break:break-word;outline:none;caret-color:var(--accent);cursor:text}
html body .ct-blocks:focus{outline:none}
html body .ct-bk-h{font-size:var(--ct-fs-lg);font-weight:600}
html body .ct-bk-h2{font-weight:600}
html body .ct-bk[class*="ct-c-"]{background:color-mix(in srgb,var(--ct-bk-c) var(--ct-tint),var(--sheet))}
html body .ct-c-green{--ct-bk-c:var(--ct-s-5)}html body .ct-c-blue{--ct-bk-c:var(--ct-s-1)}html body .ct-c-orange{--ct-bk-c:var(--ct-s-2)}
html body .ct-c-purple{--ct-bk-c:var(--ct-s-3)}html body .ct-c-teal{--ct-bk-c:var(--ct-s-4)}html body .ct-c-red{--ct-bk-c:var(--ct-red)}html body .ct-c-gray{--ct-bk-c:var(--ct-s-0)}
/* the hint floats over the empty line, so the caret sits at the START of the line, not after the hint */
html body .ct-bk.ct-bk-e{position:relative}
html body .ct-bk.ct-bk-e::before{content:attr(data-ph);color:var(--muted);pointer-events:none;position:absolute;inset-inline-start:var(--ct-sp-2);inset-block-start:var(--ct-sp-1);white-space:nowrap;user-select:none}
html body .ct-bk-p.ct-bk-e:not(.ct-here)::before{content:none}
html body .ct-solo .ct-bk-p.ct-bk-e::before{content:attr(data-ph)}
html body .ct-bu{width:var(--ct-bu);height:var(--ct-bu);border-radius:50%;background:var(--ink);flex:none;margin-top:var(--ct-bu-top)}
html body .ct-cb{all:unset;box-sizing:border-box;cursor:pointer;width:var(--ct-cb);height:var(--ct-cb);flex:none;margin-top:var(--ct-sp-2);border:var(--ct-bw-strong) solid var(--accent);border-radius:var(--ct-r-xs);display:grid;place-items:center}
html body .ct-cb.done{background:var(--accent);color:var(--ct-on-accent)}
html body .ct-cb:focus-visible{outline:var(--ct-bw-strong) solid var(--accent);outline-offset:var(--ct-sp-0)}
html body .ct-brow.fin .ct-bk{color:var(--muted);text-decoration:line-through}
html body .ct-hr{padding:var(--ct-sp-3) var(--ct-sp-2);flex:1}
html body .ct-hr i{display:block;height:var(--ct-bw);background:var(--line)}
html body .ct-grip{position:absolute;inset-inline-start:calc(var(--ct-sp-5) * -1);top:0;width:var(--ct-sp-5);height:var(--ct-row);display:flex;align-items:center;justify-content:center;color:var(--muted);opacity:0;cursor:grab;touch-action:none;border-radius:var(--ct-r-sm)}
html body .ct-brow:hover .ct-grip,html body .ct-grip:focus-visible{opacity:1}
html body .ct-grip:hover{background:var(--grid);color:var(--ink)}
html body .ct-grip .ct-ico{stroke-width:var(--ct-bw-dot)}
@media (hover:none){html body .ct-grip{opacity:.6}}
html body .ct-full .ct-blocks{padding-inline-start:var(--ct-sp-5)}
html body .ct-brow.ct-dragging{opacity:.5}
html body .ct-dropln{height:var(--ct-bw-strong);background:var(--accent);border-radius:var(--ct-r-pill)}
html body.ct-gripping,html body.ct-gripping *{cursor:grabbing!important;user-select:none!important}
html body .ct-grp{font-size:var(--ct-fs-xs);color:var(--muted);padding:var(--ct-sp-2) var(--ct-sp-3) var(--ct-sp-0)}
html body .ct-sep{height:var(--ct-bw);background:var(--line);margin:var(--ct-sp-2) var(--ct-sp-1)}
html body .ct-swatches{display:flex;gap:var(--ct-sp-2);padding:var(--ct-sp-2) var(--ct-sp-3);align-items:center;flex-wrap:wrap}
html body .ct-sw{all:unset;box-sizing:border-box;cursor:pointer;width:var(--ct-cb);height:var(--ct-cb);border-radius:50%;flex:none;background:color-mix(in srgb,var(--ct-bk-c,var(--sheet)) calc(var(--ct-tint) + var(--ct-tint)),var(--sheet));border:var(--ct-bw) solid var(--line)}
html body .ct-sw.on{outline:var(--ct-bw-strong) solid var(--accent);outline-offset:var(--ct-sp-0)}
html body .ct-sw:focus-visible{outline:var(--ct-bw-strong) solid var(--accent);outline-offset:var(--ct-sp-0)}
html body .ct-mi-btn.on{background:var(--accent-soft)}
html body .ct-mi-btn.danger{color:var(--ct-red)}
html body .ct-notice{display:flex;gap:var(--ct-sp-3);align-items:flex-start;border:var(--ct-bw) solid var(--line);background:var(--accent-soft);border-radius:var(--ct-r-md);padding:var(--ct-sp-3) var(--ct-sp-4);font-size:var(--ct-fs-sm);color:var(--ink)}
html body .ct-tpls{display:flex;gap:var(--ct-sp-2);flex-wrap:wrap}
html body .ct-tplname{width:100%;box-sizing:border-box;border:0;background:transparent;color:var(--ink);font:inherit;font-size:var(--ct-fs-xl);font-weight:700;padding:var(--ct-sp-1) 0;margin:0;outline:none}
html body .ct-tplname:focus-visible{box-shadow:0 var(--ct-bw-strong) 0 var(--accent)}
html body .ct-tplacts{display:flex;align-items:center;gap:var(--ct-sp-2)}
html body .ct-badge{display:inline-flex;align-items:center;background:var(--grid);border-radius:var(--ct-r-pill);padding:var(--ct-sp-0) var(--ct-sp-3);font-size:var(--ct-fs-xs);color:var(--muted)}
html body .ct-delbtn:disabled{background:var(--grid);color:var(--muted);cursor:not-allowed}
html body .ct-loading{color:var(--muted);font-size:var(--ct-fs-sm);padding:var(--ct-sp-4) 0}

/* Section editor & popovers */
html body .ct-pop{position:fixed;z-index:60;border:var(--ct-bw) solid var(--line);background:var(--sheet);border-radius:var(--ct-r-md);padding:var(--ct-sp-2);box-shadow:var(--ct-shadow);width:min(var(--ct-pop-w),calc(100% - var(--ct-sp-4)));display:flex;flex-direction:column;gap:var(--ct-sp-0)}
html body .ct-opt{all:unset;box-sizing:border-box;cursor:pointer;display:flex;flex-direction:column;gap:var(--ct-sp-0);padding:var(--ct-sp-3);border-radius:var(--ct-r-sm);font-size:var(--ct-fs-md);color:var(--ink);width:100%;text-align:start}
html body .ct-opt small{color:var(--muted);font-size:var(--ct-fs-sm)}
html body .ct-opt.on,html body .ct-opt:hover{background:var(--accent-soft)}
html body .ct-mi{display:flex;align-items:center;gap:var(--ct-sp-3);padding:var(--ct-sp-2) var(--ct-sp-3);border-radius:var(--ct-r-sm);font-size:var(--ct-fs-md);color:var(--ink)}
html body .ct-mi-btn{all:unset;box-sizing:border-box;cursor:pointer;display:flex;align-items:center;gap:var(--ct-sp-3);padding:var(--ct-sp-2) var(--ct-sp-3);border-radius:var(--ct-r-sm);font-size:var(--ct-fs-md);color:var(--ink);width:100%;text-align:start}
html body .ct-mi-btn:hover{background:var(--grid)}
html body .ct-ck{margin-inline-start:auto;color:var(--accent);display:inline-flex}
html body .ct-acts{margin-inline-start:auto;display:flex;gap:var(--ct-sp-1);flex:none}
html body .ct-act{all:unset;box-sizing:border-box;cursor:pointer;width:var(--ct-add);height:var(--ct-add);display:grid;place-items:center;border-radius:var(--ct-r-sm);color:var(--muted)}
html body .ct-act:hover:not(:disabled){background:var(--grid);color:var(--ink)}
html body .ct-act.danger:hover{color:var(--ct-red)}
html body .ct-act:disabled{background:var(--grid);color:var(--muted);cursor:not-allowed}
html body .ct-hint2{font-size:var(--ct-fs-sm);color:var(--muted);padding:var(--ct-sp-2) var(--ct-sp-3)}

/* Persistent ask toast (never auto-dismisses) */
html body .ct-ask{position:fixed;bottom:calc(var(--ct-sp-5) + env(safe-area-inset-bottom,0px));left:50%;transform:translateX(-50%);z-index:92;display:flex;align-items:center;gap:var(--ct-sp-3);flex-wrap:wrap;border:var(--ct-bw) solid var(--line);background:var(--ink);color:var(--paper);border-radius:var(--ct-r-md);padding:var(--ct-sp-3) var(--ct-sp-4);font-size:var(--ct-fs-md);max-width:min(var(--ct-rows-w),calc(100vw - var(--ct-sp-4)));box-shadow:var(--ct-shadow)}
html body .ct-ask[hidden]{display:none!important}
html body .ct-ask-msg{flex:1;min-width:0}
html body .ct-ask-acts{display:flex;gap:var(--ct-sp-2);flex:none}
html body .ct-ask-btn{all:unset;box-sizing:border-box;cursor:pointer;min-height:var(--ct-ctl);padding:var(--ct-sp-1) var(--ct-sp-3);border-radius:var(--ct-r-md);border:var(--ct-bw) solid var(--muted);color:var(--paper);font-size:var(--ct-fs-md);display:inline-flex;align-items:center;justify-content:center}
html body .ct-ask-btn.pri{background:var(--accent);border-color:var(--accent);color:var(--ct-on-accent);font-weight:600}
html body .ct-ask-btn:hover{background:var(--ct-on-ink-hover)}
html body .ct-ask-btn.pri:hover{filter:brightness(1.08)}

/* Touch targets (44px) & reduced motion */
@media (pointer:coarse){
  html body .ct-btn,html body .ct-chip,html body .ct-vw,html body .ct-add,html body .ct-card-mv,html body .ct-act,html body .ct-mi-btn,html body .ct-opt,html body .ct-ask-btn,html body .ct-more{min-height:var(--ct-ctl-touch);min-width:var(--ct-ctl-touch)}
}
@media (max-width:959px){
  html body .ct-tools{margin-inline-start:0;width:100%}
  html body .ct-ask{bottom:calc(var(--ct-sp-8) + var(--ct-sp-6) + env(safe-area-inset-bottom,0px))}
}
@media (prefers-reduced-motion:no-preference){
  html body .ct-card,html body .ct-btn,html body .ct-vw,html body .ct-chip{transition:border-color var(--ct-dur),background var(--ct-dur)}
}
""")
