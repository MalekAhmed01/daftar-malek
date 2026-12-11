# 9 Dec 2026: «العادات»: a month grid (row = routine item incl. the five prayers, column = day, one square per day). Optional add-on, OFF by default (Settings switch,
# saved in config/habits {on}). It reads the data that already exists (collection `routine`, one doc per day {d,done:{id:true}}), so nothing is migrated.
# The same grid component is meant to be reused later for paying subscriptions (PLAN-next-period.md stage 2).
rep('''routCol.where("d",">=",ymd(new Date(Date.now()-13*864e5)))''','''routCol.where("d",">=",ymd(new Date(Date.now()-99*864e5)))''')
rep('''const mnHidden=k=>menuHide.has(k);''','''const mnHidden=k=>k==="habits"?!hbOn:menuHide.has(k);''')
rep('''it("files","files","ملفات",0),MORE.includes(cur))''','''it("files","files","ملفات",0)+it("habits","habits","العادات",0),MORE.includes(cur))''')
rep('''const MORE=["week","journal","files"];''','''const MORE=["week","journal","files","habits"];''')
rep('''${it("files",NI.files,"ملفات",0)}</div>`}`}''','''${it("files",NI.files,"ملفات",0)}${it("habits",NI.habits,"العادات",0)}</div>`}`}''')
rep('''files:"ملفات",settings:"الإعدادات"};''','''files:"ملفات",habits:"العادات",settings:"الإعدادات"};''')
rep('''journal:"journal",files:"files",settings:"settings"};''','''journal:"journal",files:"files",habits:"habits",settings:"settings"};''')
rep('''  }else if(view==="week"){
    const since=''','''  }else if(view==="habits"){
    v.innerHTML=habitsView();
  }else if(view==="week"){
    const since=''')
rep('''  week:'<svg viewBox="0 0 24 24"><path d="M4 20V10M10 20V4M16 20v-7M21 20H3"/></svg>',''','''  week:'<svg viewBox="0 0 24 24"><path d="M4 20V10M10 20V4M16 20v-7M21 20H3"/></svg>',
  habits:'<svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M14 17.5l2.5 2.5 4.5-5"/></svg>',''')
rep('''  db.doc("config/app").onSnapshot(d=>{appName=''','''  db.doc("config/habits").onSnapshot(d=>{const on=!!(d.exists&&d.data().on);if(on!==hbOn){hbOn=on;if(!on&&view==="habits")view="today";render()}},()=>{});
  db.doc("config/app").onSnapshot(d=>{appName=''')
rep('''  <div class="srow" role="group" aria-label="المظهر">''','''  <div class="srow" role="group" aria-label="العادات"><label class="sw"><input type="checkbox" id="hb-on" ${hbOn?"checked":""}> العادات: جدول شهري للروتين والصلوات (قسم إضافي في «المزيد»)</label></div>
  <div class="srow" role="group" aria-label="المظهر">''')
before_section(r'''/* ===== habits grid ===== */
let hbOn=false,hbMonth="";
const hbDim=m=>{const [y,mo]=m.split("-").map(Number);return new Date(y,mo,0).getDate()};
const hbShift=(m,n)=>{const [y,mo]=m.split("-").map(Number);const d=new Date(y,mo-1+n,1);return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")};
const hbMonthName=m=>{const [y,mo]=m.split("-").map(Number);return new Date(y,mo-1,1).toLocaleDateString("ar-EG",{month:"long",year:"numeric"})};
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
  const rows=items.map((it,i)=>`<tr><th scope="row" class="hb-n">${esc(it.t)}</th>${dayN.map(d=>{const k=dk(d),fut=k>T;return `<td><button type="button" class="hb-c" data-hb="${it.id}|${k}" aria-pressed="${hbDone(k,it.id)}" aria-label="${esc(it.t)}، ${d} ${esc(hbMonthName(m).split(" ")[0])}" ${fut?"disabled":""}${k===T?' data-today="1"':""}></button></td>`}).join("")}<td class="hb-s">${stats[i].c}/${stats[i].last}</td><td class="hb-s">${stats[i].pct}%</td><td class="hb-s">${stats[i].cur}${stats[i].best?` <i>(أفضل ${stats[i].best})</i>`:""}</td></tr>`).join("");
  const dayPct=`<tr class="hb-tot"><th scope="row" class="hb-n">نسبة اليوم</th>${dayN.map(d=>{const k=dk(d);if(k>T)return `<td></td>`;const c=items.filter(it=>hbDone(k,it.id)).length;return `<td class="hb-p">${Math.round(c/items.length*100)}</td>`}).join("")}<td colspan="3"></td></tr>`;
  return head+sum+`<div class="hb-wrap" role="region" aria-label="جدول العادات" tabindex="0"><table class="hb-t"><caption class="sr-only">جدول العادات لشهر ${esc(hbMonthName(m))}. كل صف عادة وكل عمود يوم.</caption><thead><tr><th scope="col" class="hb-n">العادة</th>${dayN.map(d=>`<th scope="col" class="hb-d">${d}</th>`).join("")}<th scope="col" class="hb-s">مكتمل</th><th scope="col" class="hb-s">نسبة</th><th scope="col" class="hb-s">سلسلة</th></tr></thead><tbody>${rows}${dayPct}</tbody></table></div>`}
async function hbToggle(id,d){
  if(!routCol){toast("الحفظ مش متاح هنا");return}
  const cur={...((routineDays[d]||{}).done||{})};cur[id]?delete cur[id]:cur[id]=true;routineDays[d]={d,done:cur};render();
  try{await routCol.doc(d).set({d,done:cur})}catch(_){toast("ماتحفظش، جرّب تاني")}}
document.addEventListener("click",e=>{
  if(view!=="habits")return;let b;
  if((b=e.target.closest("[data-hb]"))){const [id,d]=b.dataset.hb.split("|");const k=b.dataset.hb;hbToggle(id,d);setTimeout(()=>{const n=document.querySelector('[data-hb="'+k+'"]');if(n)n.focus()},50);return}
  if((b=e.target.closest("[data-hbm]"))){const v=+b.dataset.hbm;hbMonth=v?hbShift(hbMonth||today().slice(0,7),v):today().slice(0,7);render()}});
document.addEventListener("change",async e=>{if(!e.target||e.target.id!=="hb-on")return;hbOn=e.target.checked;
  try{await db.collection("config").doc("habits").set({on:hbOn})}catch(_){toast("ماتحفظش، جرّب تاني")}if(!hbOn&&view==="habits")goView("today");else render()});''')
css(r'''.hb-head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin-bottom:10px}.hb-head h1{margin:0}
.hb-nav{display:flex;align-items:center;gap:8px}.hb-nav .btn{min-height:44px;min-width:44px}
.hb-sum{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin-bottom:12px}.hb-sum>div{display:flex;flex-direction:column;gap:2px;padding:10px 12px;border:1px solid var(--line);border-radius:12px;background:var(--sheet)}
.hb-sum b{font-size:20px}.hb-sum span{font-size:12px;color:var(--muted)}
.hb-wrap{position:relative;overflow-x:auto;border:1px solid var(--line);border-radius:12px;background:var(--sheet)}.hb-wrap:focus-visible{outline:3px solid var(--accent)}
.hb-t{border-collapse:separate;border-spacing:0;font-size:12px;min-width:100%}.hb-t th,.hb-t td{padding:2px;text-align:center;white-space:nowrap}
.hb-t .hb-n{position:sticky;inset-inline-start:0;background:var(--sheet);text-align:start;padding:4px 10px;font-weight:600;font-size:13px;z-index:1;min-width:92px}
.hb-d{color:var(--muted);font-weight:500;min-width:30px}.hb-s{padding:2px 8px!important;color:var(--muted)}.hb-s i{font-style:normal;font-size:11px}
.hb-c{width:28px;height:28px;border:1px solid var(--line);border-radius:7px;background:var(--paper);cursor:pointer;padding:0}
.hb-c[disabled]{opacity:.35;cursor:default}.hb-c[data-today="1"]{border-color:var(--ink)}
html body .hb-c[aria-pressed="true"]{background:var(--ink);border-color:var(--ink);box-shadow:inset 0 0 0 4px var(--sheet)}
.hb-p{font-size:11px;color:var(--muted)}.hb-tot th{font-weight:500;color:var(--muted)}''')
css('''.sr-only{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}''')
css('''.hb-head{justify-content:flex-start}@media(max-width:600px){html body .hb-sum{grid-template-columns:repeat(3,1fr);gap:6px}html body .hb-sum>div{padding:8px 8px}html body .hb-sum b{font-size:16px;overflow-wrap:anywhere}html body .hb-sum span{font-size:11px}}''')
