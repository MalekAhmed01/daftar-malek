/* ===== «جديد في دفترك» (22 Dec, was the beta's «اللي جد» card of 30 Nov) =====
   After an update, every account sees ONE small card with what changed since it last looked. It does not block the page; closing it is
   remembered in the account (config/app.seenRelease and seenNews), so it goes away on the person's other devices too. Settings keeps the
   whole list. To announce a change: add a file in changes/ (see changes/README.md); build.py adds it after the ones below, which are
   from before that folder. */
const NEWS=[
  {id:"2026-11-30",items:[
    "«المحتوى»: قسم جديد في القايمة. لوحة لفيديوهاتك بحالاتها (فكرة، سكريبت، تصوير، مونتاج، نشر)، ولكل فيديو صفحة سكريبت بتكتب فيها زي نوشن، وزرار يحطه في النهارده. ولو مش عايزه، تقدر تخبّيه من الإعدادات وبياناتك بتفضل محفوظة.",
    "لو حطيت تاسك على «بكره» وبعدين عدّلت ملاحظاته، اليوم مابقاش بيتمسح.",
    "لما ترجّع تاسك فرعي من المحذوفات، التاسك الأساسي بيتفتح معاه.",
    "أسماء الأقسام والأنواع بتظهر زي ما كتبتها بالظبط."]},
  {id:"2026-12-03",items:[
    "«شغل» بقى ليه تابات بتقسّمه (مثلاً شغل الشركة وشغل خاص). تقدر تضيف تاب جديد، وتختار نوع التاسك من نافذته أو من الخانة السريعة، وتضيف نوع جديد من نفس القايمة.",
    "المشروع ليه هدف وديدلاين بيظهروا في صفحته وفي قايمة المشاريع.",
    "على أي خطوة في مشروع تقدر تكتب «مستني فلان»، والدفتر بيعرض بقاله كام يوم."]},
  {id:"2026-12-03b",items:[
    "التركيز: لو التاسك ليه خطوات، بتختار الخطوة اللي هتشتغل عليها من قايمة جنبه. وفيه زرار «افتح التاسك» و«غيّر التاسك» قبل الجلسة وأثناءها وبعدها (والجلسة اللي خلصت بتتنقل للتاسك الصح).",
    "«يوم تاني» في قايمة اليوم رجع يشتغل، والقايمة بقت أخف: النهارده، ويوم تاني، ومن غير يوم.",
    "شريط التايمر اللي تحت بقى مابيغطيش القايمة الجانبية."]},
  {id:"2026-12-09",items:[
    "من الإعدادات تقدر تختار المظهر: تلقائي (زي جهازك) أو فاتح أو غامق.",
    "من الإعدادات تقدر تخبّي أي قسم مش بتستخدمه من القايمة (العملاء، المشاريع، تركيز، النوتس…). بياناتك بتفضل محفوظة وترجّعه وقت ما تحب.",
    "تحسينات لسهولة الاستخدام بالكيبورد وقارئ الشاشة: زرار «تخطّي للمحتوى»، ونافذة التاسك بتحبس التنقل جواها وترجّعك لمكانك، وعناوين مترتبة، ووصف لشاشة الدخول والجولة.",
    "أيقونة الإعدادات بقت ترس واضح."]},
  {id:"2026-12-21",items:[
    "«العد التنازلي»: صفحة جديدة بتعد الأيام لحاجة مستنيها أو من يوم فات، بأشكال وألوان، ومنها تبعت لينك يفتح عند أي حد. شغّلها من الإعدادات."]},
  {id:"2026-12-22",items:[
    "صفحة الإعدادات اترتبت من جديد: كل مجموعة في كارت لوحدها، وفهرس يوصّلك للي عايزه على طول.",
    "كل إضافة جديدة في الدفتر هتوصلك في إشعار زي ده، وتلاقي اللي فات كله في الإعدادات تحت «الجديد في الدفتر»."]},
  {id:"2026-12-22c",items:[
    "على الكمبيوتر، أي خانة تاريخ أو ساعة بتفتح تقويم وساعة بالعربي وبألوان الدفتر.",
    "«العد التنازلي»: كل رقم بقى في مربع لوحده، والأيام أو الساعات اللي تخلص بتختفي والباقي بيكبر. واللي تختار تظهره في «النهارده» بيبان برقم كبير في «ملخص النهارده» اللي في الجنب (وعلى الموبايل تحت التاسكات)، وكل ما ميعاده يقرّب يبان بالساعات والدقايق."]},
  {id:"2026-12-22d",items:[
    "خانة الإضافة بقت تفهم «غداً» و«بعد غد» و«اليوم» كمان، جنب «بكره» و«النهارده»."]}
@@owner@@  ,{id:"2026-12-22e",items:["النوم بيتجاب لوحده من الكالندر لأي يوم ناقص، حتى لو ما فتحتش الشيت اليومي. وفي الإعدادات عند «النوم من الكالندر» هتلاقي المود والنوم متسجلين في كام يوم من آخر 14.","التاسك اللي تخلصه بعد نص الليل بيتحسب في الشيت على اليوم اللي قبله."]}
@@owner@@  ,{id:"2026-12-22f",items:["«العد التنازلي»: تقدر تحط صورة من عندك خلفية للعد. هتلاقيها جنب الألوان وإنت بتضيف العد أو بتعدّله."]}
  ,{id:"2026-12-22g",items:["ألوان أهدى في الدفتر كله، وغامق أوضح. من الإعدادات تختار «ميرمية» أو «رمل».",
    "التاسك المهم جداً عليه «!» في مربعه."]}
@@news@@
];
const newsLast=()=>NEWS[NEWS.length-1].id;
const newsItems=r=>r.items.map(t=>`<li>${esc(t)}</li>`).join("");
function newsClose(){const w=document.getElementById("news");if(w)w.remove()}
/* what this account has not read. seen = the last release it closed; ids = the releases it has read (since 22 Dec). With ids, one that landed
   late is found too: two changes can be announced for the same day, and the second to land may sort before the one already read.
   Never closed one: only the latest, not the whole history. */
const newsFresh=(seen,ids)=>!(typeof seen==="string"&&seen)?NEWS.slice(-1):Array.isArray(ids)&&ids.length?NEWS.filter(r=>!ids.includes(r.id)&&r.id>ids[0]):NEWS.filter(r=>r.id>seen);
/* the mark after reading everything here. It adds to what this page knows of the account's mark, so a page older than the one that wrote it does not make newer pages show the news again */
const newsMark=()=>({seenRelease:newsSeen>newsLast()?newsSeen:newsLast(),seenNews:[...new Set([...(newsIds||[]),...NEWS.map(r=>r.id)])].sort().slice(-40)});
function newsRead(){newsClose();clearTimeout(newsT);if(newsSeen&&!newsFresh(newsSeen,newsIds).length)return;const m=newsMark();newsSeen=m.seenRelease;newsIds=m.seenNews;
  try{Promise.resolve(db.collection("config").doc("app").update(m)).catch(()=>{})}catch(_){}}
function newsShow(seen,ids){
  const fresh=newsFresh(seen,ids);
  const key=fresh.map(r=>r.id).join(),open=document.getElementById("news");
  if(open&&open.dataset.key===key)return;   // the same news already open: keep it (a rebuild replays it and drops the keyboard focus)
  newsClose();if(!fresh.length)return;
  const w=document.createElement("section");w.id="news";w.dataset.key=key;w.setAttribute("role","region");w.setAttribute("aria-labelledby","news-h");
  w.innerHTML=`<h2 id="news-h">جديد في دفترك</h2><ul>${fresh.map(newsItems).join("")}</ul><div class="news-b"><button type="button" class="btn primary" id="news-ok">تمام</button><button type="button" class="btn" id="news-all">كل الجديد</button></div>`;
  document.body.appendChild(w)}
/* Called with config/app every time it changes. The first copy comes from this device's cache and may be older than a «read» mark made on
   another device, so the card waits a moment for the fresh one; an open card goes away when the mark arrives. */
let newsSeen="",newsIds=null,newsT=null;
function newsBoot(d){if(movedOn()){newsClose();return}const x=d.exists?d.data():{};newsSeen=x.seenRelease||"";newsIds=Array.isArray(x.seenNews)?x.seenNews.filter(i=>typeof i==="string").sort():null;clearTimeout(newsT);
  if(document.getElementById("news")||newsSeen&&!newsFresh(newsSeen,newsIds).length)newsShow(newsSeen,newsIds);else newsT=setTimeout(()=>newsShow(newsSeen,newsIds),1500)}
document.addEventListener("click",e=>{if(!e.target.closest)return;
  if(e.target.closest("#news-ok"))newsRead();
  else if(e.target.closest("#news-all")){newsRead();goView("settings");setGo("news")}});
// Escape only while the keyboard is in the card: Escape (or the phone's Back button) for another window must not mark the news as read
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&e.target.closest&&e.target.closest("#news"))newsRead()});
/* what is open in the list survives a redraw of the page */
const newsOpen=new Set([newsLast().slice(0,10)]);
document.addEventListener("toggle",e=>{const k=e.target.dataset&&e.target.dataset.news;if(k&&e.target.isConnected)e.target.open?newsOpen.add(k):newsOpen.delete(k)},true);
/* Settings: one line per day, newest open; the older ones fold away so the list never makes the page long */
function newsSetHtml(){
  const days=new Map();NEWS.slice().reverse().forEach(r=>{const d=r.id.slice(0,10);days.set(d,newsItems(r)+(days.get(d)||""))});
  const L=[...days].map(([d,li])=>`<details class="news-rel" data-news="${esc(d)}" ${newsOpen.has(d)?"open":""}><summary>${esc(fmtShort(d))}</summary><ul>${li}</ul></details>`);
  return L.slice(0,3).join("")+(L.length>3?`<details class="news-old" data-news="old" ${newsOpen.has("old")?"open":""}><summary>الأقدم</summary>${L.slice(3).join("")}</details>`:"")}
