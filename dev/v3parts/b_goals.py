# Weekly hour goals: «4 ساعات سايبر، 3 ساعات بهارات في الأسبوع».
# config/goals = {items:[{id, on:"area:study" | "kind:study:cyber" | "client:فيا" | "task:<id>", h:4}]}
# The week starts Saturday (Cairo). Counted from focus sessions; a task goal includes its subtasks.
before_section(r"""let goals=[];
const weekFrom=()=>{const back=(new Date().getDay()+1)%7;return {start:daysAgo(back),left:7-back}};
function goalName(on){const [ty,a,b]=on.split(":");
  if(ty==="area")return AREA[a]||"قسم اتشال";
  if(ty==="kind"){const k=(KINDS[a]||[]).find(x=>x[0]===b);return (k?k[1]:"نوع")+` (${AREA[a]||""})`}
  if(ty==="client")return a;
  if(ty==="task"){const t=tasks.find(x=>x.id===on.slice(5));return t?t.title:"تاسك اتمسح"}
  return on}
function goalMatch(on){const [ty,a,b]=on.split(":");const ar=s=>LEGACY[s.area]?LEGACY[s.area][0]:s.area;
  const kindOf=s=>{if(s.kind!==undefined)return s.kind;const t=tasks.find(x=>x.id===s.taskId);if(t)return t.kind||"";const L=LEGACY[s.area];return L?L[1]:""};
  if(ty==="area")return s=>ar(s)===a;
  if(ty==="kind")return s=>ar(s)===a&&kindOf(s)===b;
  if(ty==="client")return s=>ar(s)==="work"&&(s.client||"")===a;
  if(ty==="task"){const id=on.slice(5);const ids=new Set([id]);let grow=true;while(grow){grow=false;tasks.forEach(t=>{if(t.parentId&&ids.has(t.parentId)&&!ids.has(t.id)){ids.add(t.id);grow=true}})}return s=>ids.has(s.taskId)}
  return ()=>false}
function goalStats(g){const w=weekFrom();const m=sumMin(sessions.filter(s=>s.date>=w.start&&goalMatch(g.on)(s)));const tgt=Math.round((+g.h||0)*60);
  const rest=Math.max(0,tgt-m);return {m,tgt,rest,perDay:rest?Math.ceil(rest/w.left/5)*5:0,pct:tgt?Math.min(100,m/tgt*100):0,left:w.left}}
function goalsBox(where){
  if(!goals.length)return where==="focus"?`<div class="hint goal-hint"><span>حط هدف ساعات لكل حاجة في الأسبوع، مثلاً 4 ساعات سايبر.</span><button type="button" class="mini" data-goto-goals="1">+ هدف</button></div>`:"";
  const rows=goals.map(g=>({g,s:goalStats(g),n:goalName(g.on)}));
  if(where==="today"){
    return `<div class="goal-pills" aria-label="أهداف الأسبوع">${rows.map(({s,n})=>`<button type="button" class="goal-pill ${s.rest?"":"met"}" data-goto="focus" title="${esc(n)}: ${fmtMin(s.m)} من ${fmtMin(s.tgt)} الأسبوع ده">
      <span class="gp-n">${esc(clip(n,18))}</span><span class="gp-bar"><i style="width:${s.pct}%"></i></span><span class="gp-v">${s.rest?`${(s.m/60).toFixed(s.m%60?1:0)}/${+(s.tgt/60).toFixed(1)} س`:"✓"}</span></button>`).join("")}</div>`}
  const w=weekFrom();
  return `<section class="section"><h2>أهداف الأسبوع<small>${w.left===1?"آخر يوم في الأسبوع":`فاضل ${w.left} أيام`}</small></h2><div class="goals">
    ${rows.map(({s,n})=>`<div class="goal ${s.rest?"":"met"}"><div class="g-top"><span class="g-n">${esc(n)}</span><span class="g-v"><b>${fmtMin(s.m)}</b> من ${fmtMin(s.tgt)}</span></div>
      <div class="g-bar"><i style="transform:scaleX(${s.pct/100})"></i></div>
      <div class="g-sub">${s.rest?`فاضل ${fmtMin(s.rest)}${s.left>1?`، يعني حوالي ${fmtMin(s.perDay)} في اليوم`:" النهارده"}`:"وصلت للهدف ✓"}</div></div>`).join("")}
    <div class="flinks" style="padding:4px 0 0"><button type="button" data-goto-goals="1">عدّل الأهداف</button></div></div></section>`}
function goalOptions(sel){const o=[];
  o.push(`<optgroup label="قسم كامل">${AREAS.map(([k,n])=>`<option value="area:${k}">${esc(n)}</option>`).join("")}</optgroup>`);
  const ks=AREAS.flatMap(([k,n])=>(KINDS[k]||[]).map(([kk,nn])=>`<option value="kind:${k}:${kk}">${esc(nn)} (${esc(n)})</option>`));
  if(ks.length)o.push(`<optgroup label="نوع">${ks.join("")}</optgroup>`);
  const cl=[...new Set(tasks.filter(t=>t.area==="work"&&t.client).map(t=>t.client))];
  if(cl.length)o.push(`<optgroup label="عميل">${cl.map(c=>`<option value="client:${esc(c)}">${esc(c)}</option>`).join("")}</optgroup>`);
  const big=tasks.filter(t=>!t.parentId&&t.status!=="done"&&t.area!=="work"&&(t.course||subsOf(t.id).length||t.area==="side"));
  if(big.length)o.push(`<optgroup label="مشروع أو كورس">${big.map(t=>`<option value="task:${t.id}">${esc(clip(t.title,40))}</option>`).join("")}</optgroup>`);
  let h=o.join("");if(sel&&!h.includes(`value="${esc(sel)}"`))h=`<option value="${esc(sel)}">${esc(goalName(sel))}</option>`+h;
  return h.replace(`value="${esc(sel)}"`,`value="${esc(sel)}" selected`)}
function goalsSetHtml(){
  return `<section class="section" id="goals-set"><h2>أهداف الساعات<small>في الأسبوع</small></h2><div class="sets">
    ${goals.map((g,i)=>`<div class="srow goal-ed"><select data-goalon="${i}" aria-label="الهدف على إيه">${goalOptions(g.on)}</select>
      <label class="g-h"><input type="number" min="0.5" max="80" step="0.5" value="${g.h}" data-goalh="${i}" aria-label="ساعات في الأسبوع"> ساعة</label>
      <button type="button" class="x" data-goaldel="${i}" aria-label="امسح الهدف">×</button></div>`).join("")}
    <div class="srow"><button type="button" class="mini" data-goaladd="1">+ هدف</button></div>
    <div class="note">الوقت بيتحسب من جلسات التركيز، والأسبوع بيبدأ السبت. هدف المشروع بيحسب وقت خطواته كمان.</div></div></section>`}
async function saveGoals(){try{await db.collection("config").doc("goals").set({items:goals});toast("اتحفظ ✓")}catch(_){toast("ماتحفظش، جرّب تاني")}}
document.addEventListener("click",async e=>{
  if(e.target.closest("[data-goto-goals]")){view="settings";setDraft=null;setTabs();if(!goals.length)goals=[{id:"g"+sid(),on:"area:study",h:3}],saveGoals();render();
    const s=document.getElementById("goals-set");if(s)s.scrollIntoView({block:"start"});return}
  const a=e.target.closest("[data-goaladd]");if(a){const used=new Set(goals.map(g=>g.on));const pick=AREAS.map(x=>"area:"+x[0]).find(x=>!used.has(x))||"area:"+AREAS[0][0];
    goals.push({id:"g"+sid(),on:pick,h:3});render();await saveGoals();const l=[...document.querySelectorAll("[data-goalon]")].pop();if(l)l.focus();return}
  const d=e.target.closest("[data-goaldel]");if(d){goals.splice(+d.dataset.goaldel,1);render();await saveGoals();return}});
document.addEventListener("change",async e=>{const t=e.target;if(!t.dataset)return;
  if(t.dataset.goalon!==undefined){goals[+t.dataset.goalon].on=t.value;await saveGoals();render()}
  if(t.dataset.goalh!==undefined){const v=Math.min(80,Math.max(.5,Math.round((parseFloat(t.value)||0)*2)/2));goals[+t.dataset.goalh].h=v;await saveGoals();render()}});
""")
# load
rep('''  db.doc("config/routine").onSnapshot(''', '''  db.doc("config/goals").onSnapshot(d=>{const it=d.exists&&d.data().items;goals=Array.isArray(it)?it.filter(g=>g&&g.on):[];if(!(view==="settings"&&document.activeElement&&document.activeElement.closest("#goals-set")))render()},()=>{});
  db.doc("config/routine").onSnapshot(''')
# places
rep('''section(`<span class="h-t">تسكات اليوم''', '''goalsBox("today")+section(`<span class="h-t">تسكات اليوم''')
rep('''</section>`+todayBox+focusChart(false)+focusBySection();''', '''</section>`+goalsBox("focus")+todayBox+focusChart(false)+focusBySection();''')
rep('''    v.innerHTML=(trendMode==="focus"?focusChart(true):trendChart(true))+`<section class="section"><h2>اللي خلص آخر 7 أيام''', '''    v.innerHTML=goalsBox("week")+(trendMode==="focus"?focusChart(true):trendChart(true))+`<section class="section"><h2>اللي خلص آخر 7 أيام''')
rep('''    <section class="section">${pomoBox}</section>''', '''    ${goalsSetHtml()}
    <section class="section">${pomoBox}</section>''')
css(""".goals{padding:4px 16px 14px;display:flex;flex-direction:column;gap:14px}
.goal .g-top{display:flex;justify-content:space-between;gap:10px;align-items:baseline;font-size:14.5px}.g-n{font-weight:600}.g-v{color:var(--muted);font-size:13.5px;font-variant-numeric:tabular-nums}.g-v b{color:var(--ink)}
.g-bar{height:10px;border-radius:99px;background:var(--line);overflow:hidden;margin:6px 0 4px}.g-bar i{display:block;width:100%;height:100%;border-radius:99px;background:var(--accent);transform-origin:right center;transition:transform .5s}
.goal.met .g-bar i{background:var(--done)}.g-sub{font-size:13px;color:var(--muted)}.goal.met .g-sub{color:var(--done)}
.goal-pills{display:flex;gap:8px;overflow-x:auto;padding:2px 2px 10px;scrollbar-width:none}.goal-pills::-webkit-scrollbar{display:none}
.goal-pill{all:unset;cursor:pointer;flex:0 0 auto;display:flex;align-items:center;gap:8px;padding:7px 12px;border:1px solid var(--line);border-radius:99px;background:var(--sheet);font-size:13px}
.goal-pill:hover{border-color:var(--accent)}.goal-pill:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.gp-bar{width:44px;height:6px;border-radius:99px;background:var(--line);overflow:hidden}.gp-bar i{display:block;height:100%;background:var(--accent)}
.goal-pill.met .gp-bar i{background:var(--done)}.goal-pill.met .gp-v{color:var(--done)}.gp-v{color:var(--muted);font-variant-numeric:tabular-nums}
.goal-hint{display:flex;align-items:center;gap:10px;justify-content:space-between}
.goal-ed select{flex:1;min-width:0}.g-h{display:flex;align-items:center;gap:6px;font-size:13.5px;color:var(--muted)}.g-h input{width:5em}""")
