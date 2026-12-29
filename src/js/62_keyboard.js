/* #16: the page by keyboard. What draws the page calls these, also before this file has run, so they are functions. */

/* A redraw makes new buttons, and the cursor falls to the top of the page. kbPlace notes the button it was on, kbReturn finds the same one again,
   or the tick button of the row that came in its place (the task was finished or deleted). Only for who moves with the keyboard: :focus-visible */
function kbPlace(){
  const a=document.activeElement;
  if(!a||!a.closest||!a.closest("#view")||/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)||a.isContentEditable||!a.matches(":focus-visible"))return null;
  const data=[...a.attributes].filter(x=>x.name.startsWith("data-")&&x.name!=="data-sure");
  let sel=a.id?"#"+CSS.escape(a.id):data.length?a.tagName.toLowerCase()+data.map(x=>`[${x.name}="${CSS.escape(x.value)}"]`).join(""):"";
  const own=a.closest("[data-edit]");
  if(!sel&&own)sel=`[data-edit="${CSS.escape(own.dataset.edit)}"] .title`;
  const line=a.closest(".task,.sub");
  return {sel,nth:sel?kbAll(sel).indexOf(a):-1,row:line?kbRows().indexOf(line):-1}}
function kbAll(sel){return [...document.querySelectorAll("#view "+sel)].filter(e=>e.getClientRects().length)}
function kbRows(){return kbAll(".task").concat(kbAll(".sub")).sort((a,b)=>a.compareDocumentPosition(b)&4?-1:1)}
function kbReturn(p){
  if(!p||document.activeElement&&document.activeElement!==document.body)return;
  const same=p.sel?kbAll(p.sel):[],rows=p.row<0?[]:kbRows();
  const el=same[p.nth]||same[0]||(rows.length?rows[Math.min(p.row,rows.length-1)].querySelector("[data-toggle],button"):null);
  if(el)el.focus({preventScroll:true})}

/* the open window or menu that has no Tab of its own. The others (the task window, the quick add, notes, content, the ledger…) keep the cursor by themselves */
function kbWin(){
  const up=e=>e&&!e.hidden&&e.getClientRects().length?e:null;
  const box=[...document.querySelectorAll(".welcome[role=dialog]")].filter(up).pop();
  return up(menuEl)||up(hdMenuEl)||box||["#search-ov","#paper-ov","#klab"].map(s=>up($(s))).find(Boolean)||
    (aiOpen?up($("#ai-panel-in"))||up($("#ai-ov")):null)||(document.body.classList.contains("side-open")?up($("#side")):null)}
const KB_CAN='a[href],button,input:not([type=hidden]),select,textarea,summary,[tabindex]:not([tabindex="-1"])';
addEventListener("keydown",e=>{
  if(e.key!=="Tab"||e.defaultPrevented)return;
  const w=kbWin(),a=document.activeElement;if(!w)return;
  // the cursor is in another window, over this one
  const other=a&&a.closest&&a.closest("[role=dialog],[role=alertdialog]");if(other&&!w.contains(a)&&!other.contains(w))return;
  const can=[...w.querySelectorAll(KB_CAN)].filter(x=>!x.disabled&&x.tabIndex>=0&&x.getClientRects().length&&getComputedStyle(x).visibility!=="hidden");
  if(!can.length){e.preventDefault();return}
  const i=can.indexOf(a),last=can.length-1;
  if(e.shiftKey?i>0:i>=0&&i<last)return;
  e.preventDefault();can[e.shiftKey?last:0].focus()});

/* a title is a button: Enter or space opens its task, as a press on the row does */
document.addEventListener("keydown",e=>{
  if(e.key!=="Enter"&&e.key!==" "||e.repeat||e.ctrlKey||e.metaKey||e.altKey)return;
  const t=e.target;if(!t.matches||!t.matches(".title[role=button]"))return;
  e.preventDefault();e.stopPropagation();t.click()},true);

/* the account's boxes (patch_beta.py) that have a close button close with Escape too */
addEventListener("keydown",e=>{
  if(e.key!=="Escape"||e.defaultPrevented||menuEl)return;
  const w=[...document.querySelectorAll(".welcome[role=dialog]")].pop(),b=w&&w.querySelector('[data-bt^="close-"]');if(!b)return;
  e.preventDefault();e.stopPropagation();b.click()},true);
