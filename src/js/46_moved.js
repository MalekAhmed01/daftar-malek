/* ===== the old notebook after the move to an account (#45) =====
   data/moved.json in the data repo is the mark: when it is there, this notebook (data in GitHub) is to read only. It is seen in the list of files that is asked
   for anyway, at the start, every minute and before a save (look and mark in 35_github_store.js), and remembered on the device, so it holds with no network.
   What was typed before is still sent, and what reaches GitHub from then on is named here, because the account may have been filled before it.
   Taking the file away opens the notebook again. An account has none of this. */
const MOVED_TEXT="انتقل الدفتر إلى حسابك، فلا يُحفظ شيء هنا";
var movedPress=0;   // var: the first draw can come before this file has run
/* the end of an action counts too: a list of the phone, a drag and a file window end long after the press */
for(const t of ["pointerdown","pointerup","keydown","input","change","drop"])addEventListener(t,()=>{movedPress=Date.now()},true);
/* somebody did this, not the page by itself */
function movedPressed(){return Date.now()-movedPress<2000}
function movedOn(){return !!db&&isGH()&&!!db.moved}
function movedSay(){toast(MOVED_TEXT)}
/* right after a refused edit, no message may say that it was saved, or offer to take it back */
{const _t=toast;toast=function(m,...a){return movedOn()&&Date.now()-db.refused<1500?_t(MOVED_TEXT):_t(m,...a)}}
addEventListener("unhandledrejection",e=>{if(e.reason&&e.reason.closed)e.preventDefault()});   // refused, and said already

/* what is still typed goes into the queue: first the box in use (some save only when they are left), then what waits for a pause in the typing, a file with
   unsaved words, and a note kept on the device. The 400 ms: a change of many notes goes on by itself, and some boxes wait 350 ms */
const movedSleep=ms=>new Promise(r=>setTimeout(r,ms));
async function movedWords(){
  const a=document.activeElement;if(movedBox(a)||a&&(a.isContentEditable||a.matches&&a.matches("select")))a.blur();
  const all=[()=>{if(jSaveT){clearTimeout(jSaveT);return jSave()}},edFlush,wvSave,()=>dsDraft&&dsSave.t&&dsSave(dsDraft,true),ctFlush,()=>{lwBack();lwItem("kc");return kc.open&&kcClose()},()=>{lwItem("km");return kSave()},
    ()=>bkOpen&&bkNote().then(bkKeep),()=>fDirty&&fSave()];
  await Promise.race([Promise.allSettled(all.map(f=>{try{return f()}catch(_){}})),movedSleep(20000)]);await movedSleep(400)}
/* a file or a calendar event on its way is waited for, up to 5 minutes: its row comes after it. Words typed meanwhile are taken too */
async function movedLastWords(){
  const busy=()=>picBusy||fBusy||fSaving||fGoing||cdnSending||calBusy,end=Date.now()+300000;let t;
  do{t=Date.now();await movedWords();while(busy()&&Date.now()<end)await movedSleep(500)}while(Date.now()-t>1000&&Date.now()<end)}

/* names of edits, for somebody who may have to make them again. Not what the page writes by itself, and not the bin: what was deleted is named itself */
const MOVED_KIND={notes:"نوت",tasks:"مهمة",meetings:"اجتماع",journal:"يوميات",daysheet:"الشيت اليومي",clients:"عميل",files:"ملف",projects:"مشروع",ledger:"المعاملات",watch:"فيديو للمشاهدة",videos:"فيديو",videoscripts:"سكريبت",moneymonths:"الفلوس",
  deals:"اتفاق",dealpays:"دفعة",routine:"الروتين",focus:"جلسة تركيز"};
const MOVED_SET={goals:"الأهداف",areas:"الأقسام",team:"الفريق",countdowns:"العد التنازلي",habits:"العادات",money:"الفلوس",wallets:"المحافظ",menu:"القائمة",notelabels:"تصنيفات الملاحظات",content:"قوالب المحتوى",
  routine:"الروتين",assistant:"المساعد",calendar:"التقويم",sleepcal:"النوم",pomo:"التركيز"};
function movedTitle(c,id,d){
  if(c==="config"||c==="settings")return MOVED_SET[id]||"";if(!d)return "";
  const of=(n,i)=>((db.files[n]||db.cache[n]||{docs:{}}).docs||{})[i]||{},item=(Array.isArray(d.items)?d.items:[]).find(i=>i&&i.t);
  return String(c==="deals"?of("clients",d.clientId).name||"":c==="videoscripts"?of("videos",id).title||""
    :c==="dealpays"?[of("clients",of("deals",d.dealId).clientId).name,d.amount,d.day].filter(Boolean).join(" · ")
    :d.title||d.name||d.text||item&&item.t||(/^\d{4}-\d\d(-\d\d)?$/.test(id)?id:"")).slice(0,60)}
function movedNames(name,ops,docs){
  if(/^events-/.test(name)||name==="dealedits"||name==="trash")return[];
  return [...new Map(ops.map(o=>[o.id,o])).values()].filter(o=>!(name==="config"&&["app","eventlog"].includes(o.id)))
    .map(o=>({c:name,id:o.id,t:o.t==="delete"&&o.n||movedTitle(name,o.id,docs[o.id]),del:o.t==="delete"}))}
const movedKey=x=>x.c+"|"+x.id;
const movedList=l=>`<ul>${l.map(x=>`<li><small>${x.del?"حذف ":""}${esc(MOVED_KIND[x.c]||"إعدادات")}</small> <bdi>${esc(x.t)}</bdi></li>`).join("")}</ul>`;   // the accounts page shows it too (btAfter)
function movedLate(l){if(!l.length)return;
  ghSave(GH_LATE_KEY,[...new Map([...(ghLoad(GH_LATE_KEY)||[]),...l].map(x=>[movedKey(x),x])).values()].slice(-200));movedPaint()}

var movedShown=[];   // the names on the bar
function movedPaint(){const b=$("#moved");if(!b)return;const on=movedOn();b.hidden=!on;
  document.body.classList.toggle("nb-moved",on);const ct=$("#ct-blocks");if(ct)ct.contentEditable=String(!on);   // the script of a video is no box
  if(!on){document.querySelectorAll("[data-movedro]").forEach(e=>{e.readOnly=false;delete e.dataset.movedro});b.innerHTML="";return}
  document.querySelectorAll("input,textarea").forEach(movedShut);
  newsClose();   // a question that only an edit can answer
  const l=movedShown=ghLoad(GH_LATE_KEY)||[],to=/\/old\/$/.test(location.pathname)?"../":"beta/";
  b.innerHTML=`<div class="mv-top"><p><b>انتقل دفترك إلى حسابك.</b> هذه النسخة القديمة للقراءة فقط، ولا يُحفظ فيها أي تعديل.</p><a class="btn" href="${esc(to)}">فتح الدفتر الجديد</a></div>
    ${l.length?`<p>وصلت من هذا الجهاز تعديلات بعد إغلاق الدفتر القديم. إن لم تجدها في الدفتر الجديد، فأضفها هناك:</p>
      ${movedList(l)}<button type="button" class="btn" data-movedok="1">أضفتها، إخفاء القائمة</button>`:""}`}
document.addEventListener("click",e=>{if(!e.target.closest("[data-movedok]"))return;const seen=new Set(movedShown.map(movedKey)),l=(ghLoad(GH_LATE_KEY)||[]).filter(x=>!seen.has(movedKey(x)));
  ghSave(GH_LATE_KEY,l.length?l:null);movedPaint()});
addEventListener("storage",e=>{if(e.key&&e.key.endsWith(GH_LATE_KEY))movedPaint()});   // another tab sent late edits

/* a box of the notebook takes no words, so none are lost. Searching, the connect screen, the assistant and the shared clients (their own account) go on.
   readOnly, not a refused key press: a phone's keyboard does not let one be refused */
const MOVED_FREE="#gh-form,#sh,#ai-ov,#bt-login";
function movedBox(e){return !!(e&&e.matches&&e.matches("input,textarea")&&!/^(search|range)$/.test(e.type)&&!["br-page","dpick"].includes(e.id)&&!e.closest(MOVED_FREE))}   // the page of a book, a day to look at
function movedShut(e){if(!movedBox(e))return false;if(!e.readOnly){e.readOnly=true;e.dataset.movedro="1"}return true}
document.addEventListener("focusin",e=>{if(movedOn())movedShut(mdOf(e.target))});
/* said when somebody wants to write in it, not when the page itself puts the cursor there */
for(const t of ["click","keydown"])addEventListener(t,e=>{if(!movedOn()||!movedShut(mdOf(e.target))||/^(checkbox|radio|file|button|submit)$/.test(e.target.type))return;
  if(t==="click"||!e.ctrlKey&&!e.metaKey&&(e.key.length===1||e.key==="Backspace"))movedSay()},true);
document.addEventListener("click",e=>{if(movedOn()&&e.target.closest("#ct-blocks"))movedSay()});
/* a form that was open when the mark was seen stays open with its words, to be copied. The task window also saves by itself (edQuiet): that goes on to refuse() */
addEventListener("submit",e=>{if(!movedOn()||edQuiet||e.target.closest(MOVED_FREE))return;e.preventDefault();e.stopImmediatePropagation();movedSay()},true);
movedPaint();
