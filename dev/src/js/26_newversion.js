/* ===== new-version bar (11 Dec) ===== */
const NV_ID="1000000000";
(function(){
  if(location.protocol!=="https:"&&location.hostname!=="localhost")return;
  let shown=false,last=0;
  async function nvCheck(force){
    if(shown||document.hidden||!force&&Date.now()-last<300000)return;last=Date.now();
    try{const r=await fetch(location.pathname,{cache:"no-store"});if(!r.ok)return;const m=(await r.text()).match(/const NV_ID="(\d+)"/);
      if(m&&m[1]!==NV_ID){shown=true;nvShow()}}catch(_){}}
  function nvShow(){
    if(document.getElementById("newver"))return;const d=document.createElement("div");d.id="newver";d.setAttribute("role","status");
    d.innerHTML='<span>فيه نسخة جديدة من الدفتر</span><button type="button" class="btn primary" id="newver-go">حدّث</button>';
    document.body.appendChild(d);
    document.getElementById("newver-go").onclick=()=>{try{if(db&&db.busy&&db.busy()){toast("استنى لحظة، لسه بيحفظ…");return}}catch(_){}location.reload()}}
  window.nvCheck=nvCheck;
  setTimeout(()=>nvCheck(true),4000);setInterval(()=>nvCheck(false),900000);
  document.addEventListener("visibilitychange",()=>{if(!document.hidden)nvCheck(false)});
})();

const okScriptUrl=u=>typeof u==="string"&&(u.startsWith("https://script.google.com/")||u.startsWith("https://script.googleusercontent.com/"));
document.addEventListener("keydown",e=>{const te=document.getElementById("toast"),b=te&&!te.hidden&&te.querySelector(".toast-undo");if(!b)return;
  const inField=e.target.closest&&e.target.closest("input,textarea,select,[contenteditable]");
  if(e.code==="KeyZ"&&!inField&&!e.shiftKey&&!e.altKey){e.preventDefault();b.click()}});
