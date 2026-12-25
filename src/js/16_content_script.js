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
const ctChanged=now=>{ctHPush();if(ctOpenId===CT_TPL_ID)ctSaveTpl(!!now);else ctSaveScript(!!now)};
const ctOpenObj=()=>ctOpenId===CT_TPL_ID?{id:CT_TPL_ID,tpl:true}:(ctOpenId?videos.find(v=>v.id===ctOpenId):null);

function ctBlockHtml(b){
  const grip=`<span class="ct-grip" data-ctgrip="${esc(b.id)}" contenteditable="false" role="button" tabindex="-1" aria-label="قايمة البلوك: دوس أو اسحب للترتيب" title="دوس للقايمة، اسحب للترتيب">${ctIc("grip")}</span>`;
  if(b.t==="hr")return `<div class="ct-brow ct-brow-hr" data-ctrow="${esc(b.id)}" contenteditable="false">${grip}<div class="ct-bk ct-hr" role="separator"><i></i></div></div>`;
  const cls="ct-bk ct-bk-"+b.t+(b.c?" ct-c-"+b.c:"")+(b.x?"":" ct-bk-e");
  const ed=`<div class="${cls}" data-ctbk="${esc(b.id)}" data-ph="${CT_PH[b.t]}">${b.x?esc(b.x):"<br>"}</div>`;
  let lead="";
  if(b.t==="li")lead=`<span class="ct-bu" contenteditable="false" aria-hidden="true"></span>`;
  if(b.t==="td")lead=`<button type="button" class="ct-cb${b.d?" done":""}" data-ctcb="${esc(b.id)}" contenteditable="false" role="checkbox" aria-checked="${!!b.d}" aria-label="تمت">${b.d?ctIc("check"):""}</button>`;
  return `<div class="ct-brow ct-brow-${b.t}${b.d?" fin":""}" data-ctrow="${esc(b.id)}">${grip}${lead}${ed}</div>`;
}
// a third click selects that line only (the browser's own selection runs into the next one, and typing merged the two)
document.addEventListener("mousedown",e=>{
  const bk=e.detail>=3&&e.target.closest&&e.target.closest("#ct-blocks [data-ctbk]");
  if(!bk)return;
  e.preventDefault();
  const r=document.createRange();r.selectNodeContents(bk);const s=getSelection();s.removeAllRanges();s.addRange(r);
});
// the whole script is ONE editable area (like Notion): select all, drag across lines and copy work natively.
// The grip, bullet and checkbox inside it are contenteditable="false"; the data stays blocks[], rebuilt from what the user types.
function ctBlocksEditorHtml(blocks){
  ctHInit(blocks);
  const solo=blocks.length===1&&blocks[0].t==="p"&&!blocks[0].x;
  return `<div class="ct-page"><div class="ct-blocks${solo?" ct-solo":""}" id="ct-blocks" data-ctblocks="1" contenteditable="${!movedOn()}" role="textbox" aria-multiline="true" aria-label="السكريبت" spellcheck="false">${blocks.map(ctBlockHtml).join("")}</div><div class="ct-tail" data-ctbkadd="1" aria-hidden="true"></div></div>`;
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
  if(a===0&&b2===0&&b.x&&b.t!=="hr"){
    const up={id:ctBid(),t:(b.t==="li"||b.t==="td")?b.t:"p",x:""};
    bl.splice(i,0,up);ctChanged(false);ctRenderBlocks(b.id,0);return;
  }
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
  /* Tab goes to the menu of this line only: a stop on every line would be sixty in a long script */
  const tab=(bk,n)=>{const g=bk&&bk.closest(".ct-brow").querySelector("[data-ctgrip]");if(g)g.tabIndex=n};
  if(cur&&prev!==cur){box.querySelectorAll('[data-ctgrip][tabindex="0"]').forEach(g=>{g.tabIndex=-1});tab(cur,0)}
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
  ctSlashEl.innerHTML=items.map((t,k)=>`<button type="button" class="ct-mi ct-mi-btn${k===ctSlash.idx?" on":""}" role="option" aria-selected="${k===ctSlash.idx}" tabindex="-1" data-ctslash="${esc(t.k)}">${ctIc(t.ic)}<span>${t.n}</span></button>`).join("")+`<div class="ct-hint2">اكتب للتصفية. Esc يقفل من غير ما يضيف حاجة.</div>`;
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
  const conv=CT_BTYPES.map(t=>`<button type="button" class="ct-mi ct-mi-btn${b.t===t.k?" on":""}" role="menuitem" data-ctconv="${esc(id)}|${esc(t.k)}">${ctIc(t.ic)}<span>${t.n}</span>${b.t===t.k?`<span class="ct-ck">${ctIc("check")}</span>`:""}</button>`).join("");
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
  ctFlushScript();ctFlushTpl();
  toast(`اتمسح «${clip(label,24)}»`,ctUndoer(snap));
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

