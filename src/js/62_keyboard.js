/* #16: the page by keyboard. What draws the page calls these, also before this file has run, so they are functions. */

/* A redraw makes new buttons, and the cursor falls to the top of the page. kbPlace notes the button it was on, kbReturn finds the same one again.
   If it is gone: a tick button gives the cursor to the tick button of the row that came in its place, any other button to its row's title, so that
   a second Enter never finishes a task by mistake. Only for who moves with the keyboard: :focus-visible */
function kbPlace(){
  const a=document.activeElement;
  if(!a||!a.closest||!a.closest("#view")||/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)||a.isContentEditable||!a.matches(":focus-visible"))return null;
  const tick=!!a.dataset.toggle,line=kbLine(a,tick),done=!!line&&line.classList.contains("is-done"),sel=kbSel(a);
  return {sel,done,tick,id:line?kbId(line):"",
    nth:sel?kbAll(sel).indexOf(a):-1,row:line?kbRows(tick,done).indexOf(line):-1}}
/* the row a button is in. The box «needs a day» has rows of its own, and places the cursor itself except after a tick */
function kbLine(e,tick){return e.closest(tick?".task,.sub,.nd-row":".task,.sub")}
/* the first tick button is the row's own: a task has those of its steps inside it too */
function kbId(row){const b=row.querySelector("[data-toggle]");return b?b.dataset.toggle:""}
/* what names this button: its id, or its data-…, without those that only say its state. «today» and «tomorrow» are one button that changes */
function kbSel(a){
  if(a.id)return "#"+CSS.escape(a.id);
  const plan=a.dataset.plan||a.dataset.tomorrow;if(plan)return `:is([data-plan="${CSS.escape(plan)}"],[data-tomorrow="${CSS.escape(plan)}"])`;
  const d=[...a.attributes].filter(x=>x.name.startsWith("data-")&&!/^data-(sure|plan-on)$/.test(x.name));
  if(d.length)return a.tagName.toLowerCase()+d.map(x=>`[${x.name}="${CSS.escape(x.value)}"]`).join("");
  const own=a.closest("[data-edit]");return own&&a.matches(".title")?`[data-edit="${CSS.escape(own.dataset.edit)}"] .title`:""}
function kbAll(sel){return [...document.querySelectorAll("#view "+sel)].filter(e=>e.getClientRects().length)}
/* after a tick only rows of the same kind count: open after an open one, so that a second Enter does not open a finished task again */
function kbRows(tick,done){const l=kbAll(tick?":is(.task,.sub,.nd-row)":":is(.task,.sub)");return tick?l.filter(r=>r.classList.contains("is-done")===done):l}
function kbReturn(p){
  if(!p||document.activeElement&&document.activeElement!==document.body)return;
  // a finished task moves to another list with the same button: that is not where the cursor was
  const line=e=>kbLine(e,p.tick),same=(p.sel?kbAll(p.sel):[]).filter(e=>!p.tick||!line(e)||line(e).classList.contains("is-done")===p.done);
  let el=same[p.nth]||same[0];
  if(!el&&p.row>=0){
    const rows=kbRows(p.tick,p.done),mine=p.tick?null:rows.find(r=>kbId(r)===p.id),r=mine||rows[Math.min(p.row,rows.length-1)];
    el=r?p.tick?r.querySelector("[data-toggle]"):r.querySelector(".title[role=button]")||r.querySelector("button"):kbAll(".title[role=button]")[0]||kbAll("[data-fdfold]")[0]||kbAll(".fold")[0]}
  if(el)el.focus({preventScroll:true})}

/* the open window or menu that has no Tab of its own. The others (the task window, the quick add, notes, content, the ledger…) keep the cursor by themselves */
function kbWin(){
  const up=e=>e&&!e.hidden&&e.getClientRects().length?e:null;
  const box=[...document.querySelectorAll(".welcome[role=dialog]")].filter(up).pop();
  return up(menuEl)||up(hdMenuEl)||box||["#search-ov","#paper-ov","#klab"].map(s=>up($(s))).find(Boolean)||
    // the assistant is beside the page, which can still be used: only the cursor that is in it stays
    (aiOpen&&(document.activeElement===document.body||$("#ai-ov").contains(document.activeElement))?up($("#ai-ov")):null)||(document.body.classList.contains("side-open")?up($("#side")):null)}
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
