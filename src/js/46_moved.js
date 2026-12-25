/* ===== the old notebook after the move to an account (#45) =====
   data/moved.json in the data repo is the mark: when it is there, this notebook (data in GitHub) is to read only. It is seen in the list of files that is asked
   for anyway, at the start, every minute and before a save (look and mark in 35_github_store.js), and remembered on the device, so it holds with no network.
   What was typed before is still sent, and what reaches GitHub from then on is named here, because the account may have been filled before it.
   Taking the file away opens the notebook again. An account has none of this. */
const MOVED_TEXT="انتقل الدفتر إلى حسابك، فلا يُحفظ شيء هنا";
var movedPress=0;   // var: the first draw can come before this file has run
for(const t of ["pointerdown","keydown"])addEventListener(t,()=>{movedPress=Date.now()},true);
/* somebody did this, not the page by itself */
function movedPressed(){return Date.now()-movedPress<2000}
function movedOn(){return !!db&&isGH()&&db.moved}
function movedSay(){toast(MOVED_TEXT)}
/* right after a refused edit, no message may say that it was saved, or offer to take it back */
{const _t=toast;toast=function(m,...a){return movedOn()&&movedPressed()&&Date.now()-db.refused<1500?_t(MOVED_TEXT):_t(m,...a)}}

/* what waits for a pause in the typing goes into the queue. A file with unsaved words is saved too */
async function movedLastWords(){
  const all=[()=>{if(jSaveT){clearTimeout(jSaveT);return jSave()}},edFlush,()=>dsDraft&&dsSave.t&&dsSave(dsDraft,true),ctFlush,()=>kc.open&&kcClose(),kSave,()=>bkOpen&&bkKeep(),()=>fDirty&&fSave()];
  const p=all.map(f=>{try{return f()}catch(_){}});
  await Promise.race([Promise.allSettled(p),new Promise(r=>setTimeout(r,20000))])}

/* names of edits, for somebody who may have to make them again. Not what the page writes by itself */
const MOVED_KIND={notes:"نوت",tasks:"مهمة",meetings:"اجتماع",journal:"يوميات",daysheet:"الشيت اليومي",clients:"عميل",files:"ملف",projects:"مشروع",videos:"فيديو",videoscripts:"سكريبت",moneymonths:"الفلوس",
  deals:"اتفاق",dealpays:"دفعة",routine:"الروتين",focus:"جلسة تركيز",trash:"السلة"};
function movedNames(name,ops,docs){
  if(/^events-/.test(name)||name==="dealedits")return[];
  return [...new Map(ops.map(o=>[o.id,o])).values()].filter(o=>!(name==="config"&&["app","eventlog"].includes(o.id))).map(o=>{const d=docs[o.id]||{},t=d.title||d.name||d.text||(/^\d{4}-\d\d(-\d\d)?$/.test(o.id)?o.id:"");
    return {c:name,id:o.id,t:String(t).slice(0,60),del:o.t==="delete"}})}
function movedLate(l){if(!l.length)return;const old=ghLoad(GH_LATE_KEY)||[],k=x=>x.c+"|"+x.id;
  ghSave(GH_LATE_KEY,[...new Map([...old,...l].map(x=>[k(x),x])).values()].slice(-200));movedPaint()}

function movedPaint(){const b=$("#moved");if(!b)return;const on=movedOn();b.hidden=!on;
  if(!on){document.querySelectorAll("[data-movedro]").forEach(e=>{e.readOnly=false;delete e.dataset.movedro});b.innerHTML="";return}
  movedShut(document.activeElement);
  const l=ghLoad(GH_LATE_KEY)||[],to=/\/old\/$/.test(location.pathname)?"../":"beta/";
  b.innerHTML=`<div class="mv-top"><p><b>انتقل دفترك إلى حسابك.</b> هذه النسخة القديمة للقراءة فقط، ولا يُحفظ فيها أي تعديل.</p><a class="btn" href="${esc(to)}">فتح الدفتر الجديد</a></div>
    ${l.length?`<p>وصلت من هذا الجهاز تعديلات بعد إغلاق الدفتر القديم. إن لم تجدها في الدفتر الجديد، فأضفها هناك:</p>
      <ul>${l.map(x=>`<li><small>${esc(x.del?"حذف":MOVED_KIND[x.c]||"إعدادات")}</small> <bdi>${esc(x.t)}</bdi></li>`).join("")}</ul><button type="button" class="btn" data-movedok="1">أضفتها، إخفاء القائمة</button>`:""}`}
document.addEventListener("click",e=>{if(e.target.closest("[data-movedok]")){ghSave(GH_LATE_KEY,null);movedPaint()}});

/* a box of the notebook takes no words, so none are lost. Searching, the connect screen, the assistant and the shared clients (their own account) go on.
   readOnly, not a refused key press: a phone's keyboard does not let one be refused */
function movedShut(e){if(!e||!e.matches||!e.matches("input,textarea")||e.type==="search"||e.id==="br-page"||e.closest("#gh-form,#sh,#ai-ov,#bt-login"))return false;
  if(!e.readOnly){e.readOnly=true;e.dataset.movedro="1"}return true}
document.addEventListener("focusin",e=>{if(movedOn()&&movedShut(e.target)&&movedPressed()&&!/^(checkbox|radio|file|button|submit)$/.test(e.target.type))movedSay()});
movedPaint();
