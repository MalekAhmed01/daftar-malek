/* ===== «جديد في دفترك» (22 Dec, was the beta's «اللي جد» card of 30 Nov) =====
   After an update, every account sees ONE small card with what changed since it last looked. It does not block the page; closing it is
   remembered in the account (config/app.seenRelease), so it goes away on the person's other devices too. Settings keeps the whole list.
   To announce a feature: add a release at the END (id = the day, "2026-12-22b" for a second one that day; items = plain sentences that also
   say where to find it). Every notebook gets it: own, trial and beta. t_whatsnew.py fails when a CHANGELOG day has no release. */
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
    "كل إضافة جديدة في الدفتر هتوصلك في إشعار زي ده، وتلاقي اللي فات كله في الإعدادات تحت «الجديد في الدفتر»."]}
];
const newsLast=()=>NEWS[NEWS.length-1].id;
const newsItems=r=>r.items.map(t=>`<li>${esc(t)}</li>`).join("");
function newsClose(){const w=document.getElementById("news");if(w)w.remove()}
function newsRead(){newsClose();try{Promise.resolve(db.collection("config").doc("app").update({seenRelease:newsLast()})).catch(()=>{})}catch(_){}}
/* seen = the last release this account closed; never closed one: only the latest, not the whole history */
function newsShow(seen){
  const fresh=typeof seen==="string"&&seen?NEWS.filter(r=>r.id>seen):NEWS.slice(-1);   // ids are dates, so this also holds on a page older than the mark
  if(!fresh.length){newsClose();return}if(document.getElementById("news"))return;
  const w=document.createElement("section");w.id="news";w.setAttribute("role","status");w.setAttribute("aria-label","جديد في دفترك");
  w.innerHTML=`<h2>جديد في دفترك</h2><ul>${fresh.map(newsItems).join("")}</ul><div class="news-b"><button type="button" class="btn primary" id="news-ok">تمام</button><button type="button" class="btn" id="news-all">كل الجديد</button></div>`;
  document.body.appendChild(w)}
/* Malek's own notebook; the beta calls newsShow itself, after its welcome and tour */
function newsBoot(d){newsShow(d.exists?d.data().seenRelease:"")}
document.addEventListener("click",e=>{if(!e.target.closest)return;
  if(e.target.closest("#news-ok"))newsRead();
  else if(e.target.closest("#news-all")){newsRead();goView("settings");setGo("news")}});
document.addEventListener("keydown",e=>{const w=e.key==="Escape"&&document.getElementById("news"),a=document.activeElement;
  if(w&&(w.contains(a)||!a||a===document.body))newsRead()});
/* Settings: one line per day, newest open; the older ones fold away so the list never makes the page long */
function newsSetHtml(){
  const days=new Map();NEWS.slice().reverse().forEach(r=>{const d=r.id.slice(0,10);days.set(d,newsItems(r)+(days.get(d)||""))});
  const L=[...days].map(([d,li],i)=>`<details class="news-rel" ${i?"":"open"}><summary>${esc(fmtShort(d))}</summary><ul>${li}</ul></details>`);
  return L.slice(0,3).join("")+(L.length>3?`<details class="news-old"><summary>الأقدم</summary>${L.slice(3).join("")}</details>`:"")}
