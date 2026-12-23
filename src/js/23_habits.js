/* ===== habits grid ===== */
let hbOn=false,hbMonth="";
const hbDim=m=>{const [y,mo]=m.split("-").map(Number);return new Date(y,mo,0).getDate()};
const hbShift=(m,n)=>{const [y,mo]=m.split("-").map(Number);const d=new Date(y,mo-1+n,1);return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")};
const hbMonthName=m=>{const [y,mo]=m.split("-").map(Number);return new Date(y,mo-1,1).toLocaleDateString("ar-EG-u-nu-latn",{month:"long",year:"numeric"})};
const hbDone=(d,id)=>!!(((routineDays[d]||{}).done||{})[id]);
function hbStats(it,m){
  const T=today(),n=hbDim(m),last=m===T.slice(0,7)?+T.slice(8):(m<T.slice(0,7)?n:0);let c=0,best=0,run=0;
  for(let i=1;i<=last;i++){const d=m+"-"+String(i).padStart(2,"0");if(hbDone(d,it.id)){c++;run++;if(run>best)best=run}else run=0}
  let cur=0;const start=m===T.slice(0,7)?+T.slice(8):last;
  for(let i=start;i>=1;i--){const d=m+"-"+String(i).padStart(2,"0");if(hbDone(d,it.id))cur++;else if(i===start&&m===T.slice(0,7)&&d===T)continue;else break}
  return {c,last,pct:last?Math.round(c/last*100):0,cur,best}}
function habitsView(){
  const T=today();if(!hbMonth)hbMonth=T.slice(0,7);const m=hbMonth,n=hbDim(m),items=routineItems;
  const head=`<div class="hb-head"><div class="hb-nav"><button type="button" class="btn" data-hbm="-1" aria-label="الشهر اللي قبله">‹</button><b aria-live="polite">${esc(hbMonthName(m))}</b><button type="button" class="btn" data-hbm="1" aria-label="الشهر اللي بعده" ${m>=T.slice(0,7)?"disabled":""}>›</button>${m!==T.slice(0,7)?`<button type="button" class="btn" data-hbm="0">الشهر ده</button>`:""}</div></div>`;
  if(!items.length)return head+`<div class="empty">مفيش عناصر في الروتين لسه. ضيفها من الإعدادات ← الروتين الثابت (وفيه زرار «الصلوات الخمس»).</div>`;
  const dayN=Array.from({length:n},(_,i)=>i+1),dk=i=>m+"-"+String(i).padStart(2,"0");
  const stats=items.map(it=>hbStats(it,m));
  const totalCells=stats.reduce((a,s)=>a+s.last,0)||0,totalDone=stats.reduce((a,s)=>a+s.c,0);
  const monthPct=totalCells?Math.round(totalDone/totalCells*100):0;
  const top=items.map((it,i)=>[it,stats[i]]).filter(x=>x[1].last).sort((a,b)=>b[1].pct-a[1].pct)[0];
  const sum=`<div class="hb-sum"><div><b>${monthPct}%</b><span>نسبة الشهر</span></div><div><b>${totalDone}</b><span>مربع اتعلّم</span></div><div><b>${top?esc(top[0].t):"-"}</b><span>الأكتر تطبيقاً${top?" ("+top[1].pct+"%)":""}</span></div></div>`;
  const rows=items.map((it,i)=>`<tr><th scope="row" class="hb-n">${esc(it.t)}</th>${dayN.map(d=>{const k=dk(d),fut=k>T;return `<td><button type="button" class="hb-c" data-hb="${esc(it.id)}|${esc(k)}" aria-pressed="${hbDone(k,it.id)}" aria-label="${esc(it.t)}، ${d} ${esc(hbMonthName(m).split(" ")[0])}" ${fut?"disabled":""}${k===T?' data-today="1"':""}></button></td>`}).join("")}<td class="hb-s">${stats[i].c}/${stats[i].last}</td><td class="hb-s">${stats[i].pct}%</td><td class="hb-s">${stats[i].cur}${stats[i].best?` <i>(أفضل ${stats[i].best})</i>`:""}</td></tr>`).join("");
  const dayPct=`<tr class="hb-tot"><th scope="row" class="hb-n">نسبة اليوم</th>${dayN.map(d=>{const k=dk(d);if(k>T)return `<td></td>`;const c=items.filter(it=>hbDone(k,it.id)).length;return `<td class="hb-p">${Math.round(c/items.length*100)}</td>`}).join("")}<td colspan="3"></td></tr>`;
  return head+sum+`<div class="hb-wrap" role="region" aria-label="جدول العادات" tabindex="0"><table class="hb-t"><caption class="sr-only">جدول العادات لشهر ${esc(hbMonthName(m))}. كل صف عادة وكل عمود يوم.</caption><thead><tr><th scope="col" class="hb-n">العادة</th>${dayN.map(d=>`<th scope="col" class="hb-d">${d}</th>`).join("")}<th scope="col" class="hb-s">مكتمل</th><th scope="col" class="hb-s">نسبة</th><th scope="col" class="hb-s">سلسلة</th></tr></thead><tbody>${rows}${dayPct}</tbody></table></div>`}
/* opens on today's column (#146); a redraw keeps the grid where it was scrolled */
function hbDraw(v){const old=v.querySelector(".hb-wrap[data-m]"),at=old&&old.dataset.m===hbMonth?old.scrollLeft:null;
  v.innerHTML=habitsView();const w=v.querySelector(".hb-wrap");if(!w)return;w.dataset.m=hbMonth;
  if(at!==null){w.scrollLeft=at;return}
  const c=w.querySelector("[data-today]");if(!c)return;
  const n=w.querySelector("tbody th").getBoundingClientRect(),b=c.getBoundingClientRect();
  w.scrollLeft-=(w.getBoundingClientRect().left+n.left)/2-(b.left+b.right)/2}   // the middle of what the sticky names column leaves free
async function hbToggle(id,d){
  if(!routCol){toast("الحفظ مش متاح هنا");return}
  const cur={...((routineDays[d]||{}).done||{})};cur[id]?delete cur[id]:cur[id]=true;routineDays[d]={d,done:cur};render();
  try{await routCol.doc(d).set({d,done:cur})}catch(_){toast("ماتحفظش، جرّب تاني")}}
document.addEventListener("click",e=>{
  if(view!=="habits")return;let b;
  if((b=e.target.closest("[data-hb]"))){const [id,d]=b.dataset.hb.split("|");const k=b.dataset.hb;hbToggle(id,d);setTimeout(()=>{const n=document.querySelector('[data-hb="'+CSS.escape(k)+'"]');if(n)n.focus()},50);return}
  if((b=e.target.closest("[data-hbm]"))){const v=+b.dataset.hbm;hbMonth=v?hbShift(hbMonth||today().slice(0,7),v):today().slice(0,7);render()}});
document.addEventListener("change",async e=>{if(!e.target||e.target.id!=="hb-on")return;hbOn=e.target.checked;
  try{await db.collection("config").doc("habits").set({on:hbOn})}catch(_){toast("ماتحفظش، جرّب تاني")}if(!hbOn&&view==="habits")goView("today");else render()});
