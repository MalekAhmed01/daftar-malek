# 11 Dec 2026: «نسخة جديدة» bar, ALL builds. The notebook is a plain web page: a tab left open for hours keeps running the OLD code (on 10 Dec the daily sheet was deployed at 17:55 and the tab opened before it never showed it at 21:00).
# Every build carries an id (NV_ID, a hash of the page since 12 Dec; see below). The page re-reads itself (no-store) shortly after load, every 15 min and when the tab comes back to the front; a different id -> a small bar with «حدّث». It never reloads by itself (nothing typed is lost) and it waits while a save is pending.
# 12 Dec 2026: the id is no longer the build time. The part writes a fixed placeholder and wrap.py replaces it with a hash of the
# finished page, so the same source always gives the same id: rebuilding an unchanged page (every deploy rebuilds all of them)
# no longer shows «نسخة جديدة» to everyone. Digits only: pages already open compare it with /const NV_ID="(\d+)"/.
_nv_id = "1000000000"
before_section(r'''/* ===== new-version bar (11 Dec) ===== */
const NV_ID="''' + _nv_id + r'''";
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
''')
css(r'''#newver{position:fixed;top:10px;left:50%;transform:translateX(-50%);z-index:80;display:flex;align-items:center;gap:12px;padding:8px 8px 8px 16px;background:var(--sheet);color:var(--ink);border:1px solid var(--line);border-radius:999px;box-shadow:0 4px 18px rgba(0,0,0,.25);font-size:14px}
#newver .btn{min-height:44px}''')
