# 30 Nov 2026: Ctrl/Cmd+Z (and Ctrl+Shift+Z / Ctrl+Y) work on the script page of «المحتوى».
# Why it didn't: the page redraws its blocks itself after every structural change (Enter, drag by the handle, convert, delete…),
# so the browser's own undo history is lost. We keep our own history of the blocks instead.
# Also: Enter with the caret at the very START of a filled block used to leave the block empty and push its text into a new plain
# paragraph (a heading «Value» became an empty heading + a plain «Value»). Now it adds an empty line ABOVE and keeps the block as it was.

rep('''const ctChanged=now=>{if(ctOpenId===CT_TPL_ID)ctSaveTpl(!!now);else ctSaveScript(!!now)};''',
    '''const ctChanged=now=>{ctHPush();if(ctOpenId===CT_TPL_ID)ctSaveTpl(!!now);else ctSaveScript(!!now)};''')
rep('''function ctBlocksEditorHtml(blocks){
  const solo=''', '''function ctBlocksEditorHtml(blocks){
  ctHInit(blocks);
  const solo=''')
rep('''  const before=b.x.slice(0,a),after=b.x.slice(b2);
  b.x=before;
  const nb=''', '''  if(a===0&&b2===0&&b.x&&b.t!=="hr"){
    const up={id:ctBid(),t:(b.t==="li"||b.t==="td")?b.t:"p",x:""};
    bl.splice(i,0,up);ctChanged(false);ctRenderBlocks(b.id,0);return;
  }
  const before=b.x.slice(0,a),after=b.x.slice(b2);
  b.x=before;
  const nb=''')

before_section(r'''/* ===== undo / redo for the script page ===== */
let ctH=null,ctHBusy=false;
const ctHKey=()=>ctOpenId===CT_TPL_ID?"tpl:"+ctTplSel:ctOpenId;
function ctHCaret(){
  try{const ed=ctEd(),p=ed&&ctSelPts();const b=p&&ed.blocks[p.s.i];return b?{id:b.id,o:p.s.o}:{id:null,o:0}}catch(_){return {id:null,o:0}}
}
function ctHInit(blocks){
  const key=ctHKey();if(!key)return;
  const js=JSON.stringify(blocks);
  if(ctH&&ctH.key===key&&JSON.stringify(ctH.st[ctH.i].b)===js)return;
  ctH={key,st:[{b:JSON.parse(js),id:null,o:0}],i:0,typ:null,at:0};
}
// only one block's text changed (typing)? returns that block's id
function ctHTypedId(a,b){
  if(a.length!==b.length)return null;let id=null;
  for(let k=0;k<a.length;k++){
    if(a[k].id!==b[k].id||a[k].t!==b[k].t||a[k].c!==b[k].c||a[k].d!==b[k].d)return null;
    if(a[k].x!==b[k].x){if(id)return null;id=b[k].id}
  }
  return id;
}
function ctHPush(){
  if(ctHBusy)return;
  const ed=ctEd();if(!ed||!ctH||ctH.key!==ctHKey())return;
  const top=ctH.st[ctH.i],js=JSON.stringify(ed.blocks);
  if(JSON.stringify(top.b)===js)return;
  const snap={b:JSON.parse(js),...ctHCaret()},typed=ctHTypedId(top.b,snap.b),now=Date.now();
  if(typed&&ctH.typ===typed&&now-ctH.at<1000&&ctH.i>0){ctH.st[ctH.i]=snap;ctH.at=now;return}   // one burst of typing = one step
  ctH.st.length=ctH.i+1;ctH.st.push(snap);ctH.i++;
  if(ctH.st.length>150){ctH.st.shift();ctH.i--}
  ctH.typ=typed||null;ctH.at=now;
}
function ctUndo(d){
  const ed=ctEd();if(!ed||!ctH||ctH.key!==ctHKey())return false;
  const j=ctH.i+d;if(j<0||j>=ctH.st.length)return true;
  ctH.i=j;ctH.typ=null;
  const s=ctH.st[j];
  ctHBusy=true;
  try{
    const nb=JSON.parse(JSON.stringify(s.b));
    ed.blocks.length=0;ed.blocks.push(...nb);
    ctChanged(false);
    ctRenderBlocks(s.id&&nb.some(b=>b.id===s.id)?s.id:null,s.o);
  }finally{ctHBusy=false}
  return true;
}
document.addEventListener("keydown",e=>{
  if(view!=="content"||e.isComposing||!(e.metaKey||e.ctrlKey)||e.altKey)return;
  const z=e.code==="KeyZ",y=e.code==="KeyY";if(!z&&!y)return;
  const t=e.target,box=document.getElementById("ct-blocks");if(!box)return;
  const inBox=t===box||(t&&box.contains(t));
  const field=t&&t.closest&&t.closest("input,textarea,select,[contenteditable='true']");
  if(!inBox&&field)return;
  if(ctUndo(y||e.shiftKey?1:-1)){e.preventDefault();e.stopPropagation()}
},true);
document.addEventListener("beforeinput",e=>{
  if(view!=="content"||!e.target||e.target.id!=="ct-blocks")return;
  const t=e.inputType||"";
  if(t==="historyUndo"){e.preventDefault();ctUndo(-1)}else if(t==="historyRedo"){e.preventDefault();ctUndo(1)}
},true);''')
