/* ===== the end of a session, told outside the page, and a screen that stays on (#36) =====
   A notification when the time of a session or a break is up and nobody is looking at the page. The browser is asked for permission only when the person
   presses for it. The screen is kept on while the timer runs and the page is shown: a phone that sleeps stops the page, and with it the alert.
   What it cannot do: a page that the phone has stopped (another app is open, or the phone was locked by hand) tells nothing until it is opened again.
   var and function: the first draw can come before this file runs. Both can be turned off in the timer's settings (pset.notify, pset.awake).
   «timerAsk» on this device: «no» to the offer on the timer's page. */
var saLock = null, saAsking = false, saFailed = -1e9, saLast = null;
function saPerm(){ try{ return "Notification" in window ? Notification.permission : "none" }catch(_){ return "none" } }
/* also for meetings (03_meetings.js). On a phone only the page's worker may show one (37_offline.js); a page without a worker shows it itself */
async function sayOutside(title, body, tag){
  if(saPerm() !== "granted") return false;
  const how = {body, tag, icon:"icon-192.png", lang:"ar", dir:"rtl"};
  try{
    const r = navigator.serviceWorker && await navigator.serviceWorker.getRegistration();
    if(saMine(r)){ await r.showNotification(title, how); return true }
  }catch(_){}
  try{ const n = saLast = new Notification(title, how); n.onclick = () => { window.focus(); n.close() }; return true }catch(_){ return false }
}
/* the worker of this copy. A preview has none, and would get the real notebook's, which a press would then open */
function saMine(r){ return !!r && !!r.active && r.scope === new URL("./", location.href).href }
function saLooked(){ return !document.hidden && document.hasFocus() }
/* the page is looked at: what the timer said outside is old. A meeting's stays */
async function saClear(){
  if(!saLooked()) return;
  if(saLast && String(saLast.tag || "timer-").startsWith("timer-")){ saLast.close(); saLast = null }
  try{
    const r = navigator.serviceWorker && await navigator.serviceWorker.getRegistration();
    if(saMine(r)) (await r.getNotifications()).filter(n => n.tag.startsWith("timer-")).forEach(n => n.close());
  }catch(_){}
}
addEventListener("focus", saClear);

/* ---- the same notebook open in two tabs: one timer. «pomo» in the browser's storage is the truth, and each page follows what another wrote ---- */
function saStored(){ try{ return localStorage.getItem("pomo") }catch(_){ return null } }
/* takes what another tab wrote. pomoKept: this page could write its own (32_pomodoro.js); when it cannot, an empty storage says nothing */
function saFollow(){
  const was = pomo, late = !!was && !was.pausedAt && leftMs() <= 0;
  const raw = saStored(); if(!pomoKept || raw === (pomo ? JSON.stringify(pomo) : null)) return false;
  try{ pomo = JSON.parse(raw || "null"); cycle = +(localStorage.getItem("pomoCycle") || 0) }catch(_){ return false }
  /* the other tab saw the end first, and may be one that was never pressed in, which the browser keeps silent */
  const same = was && pomo && was.start === pomo.start, ended = same ? pomo.over && !was.over : late && was.kind === "break";
  if(ended && audioCtx && audioCtx.state === "running") beep();
  paintPomo(); render(); return true;
}
addEventListener("storage", e => { if(e.key === null || /(^|:)pomo$/.test(e.key)) saFollow() });
/* the tab that is looked at says so just before the end, so that a hidden one stays quiet */
function saHere(left){
  if(left > 0 && left < 5000 && saLooked()) try{ localStorage.setItem("pomoSeen", String(Date.now())) }catch(_){}
}
/* left a moment before the end: then nobody is looking any more */
function saGone(){ try{ localStorage.removeItem("pomoSeen") }catch(_){} }
addEventListener("blur", saGone);
function saSeen(){ try{ return Date.now() - (+localStorage.getItem("pomoSeen") || 0) < 8000 }catch(_){ return false } }
/* the tag is this timer's own start: two open tabs show one, and the break's does not take the place of the session's in silence */
function saEnd(title, body){
  if(pset.notify === false || saLooked() || saSeen()) return;
  sayOutside(title, body, "timer-" + pomo.start);
}
function saSessionEnd(){ saEnd("انتهت الجلسة", fmtMin(pomo.endMin) + (pomo.title ? ` على «${clip(pomo.title, 60)}»` : "")) }
function saBreakEnd(next){ saEnd("انتهت الاستراحة", next ? "بدأت الجلسة التالية." : "يمكنك بدء الجلسة التالية.") }

/* past its time only when the person chose to go on, and not for more than an hour: a forgotten timer does not empty the battery */
function saWanted(){
  return pset.awake !== false && !!pomo && !pomo.doneAt && !pomo.pausedAt && (!pomo.over || !!pomo.keep && leftMs() > -3600000)
    && !document.hidden && !!navigator.wakeLock;
}
function saAwake(){
  if(!saWanted()){ const l = saLock; saLock = null; if(l) l.release().catch(() => {}); return }
  if(saAsking || saLock && !saLock.released || Date.now() - saFailed < 60000) return;
  saAsking = true;
  navigator.wakeLock.request("screen").then(
    l => { saLock = l; saAsking = false; saAwake() },   // the timer may have stopped meanwhile
    () => { saAsking = false; saFailed = Date.now() });   // a low battery, for example: asked again in a minute
}
document.addEventListener("visibilitychange", () => { if(document.hidden) saGone(); saAwake(); saClear() });

/* ---- the offer on the timer's page, and the two settings ---- */
function saOffer(){
  let no = false; try{ no = localStorage.getItem("timerAsk") === "no" }catch(_){}
  if(no || pset.notify === false || saPerm() !== "default") return "";
  return `<div class="sa-ask"><span>هل تريد إشعاراً عند انتهاء الجلسة؟</span><button type="button" class="mini" data-saask="1">تفعيل الإشعارات</button>
    <button type="button" class="mini" data-sano="1">لا</button></div>`;
}
function saSettings(){
  const p = saPerm(), off = pset.notify === false;
  const say = {none:"هذا المتصفح لا يعرض الإشعارات. على آيفون: أضف الدفتر إلى الشاشة الرئيسية أولاً.",
    denied:"الإشعارات ممنوعة لهذا الموقع. اسمح بها من إعدادات المتصفح.", default:"", granted:"عندما تكون في صفحة أو برنامج آخر."}[p];
  return setSwitch("إشعار عند انتهاء الجلسة", say, 'id="ps-notify"', !off)
    + (p === "default" && !off ? setRow("الإشعارات غير مفعّلة على هذا الجهاز", "", `<button type="button" class="mini" data-saask="1">تفعيل الإشعارات</button>`) : "")
    + setSwitch("إبقاء الشاشة مضاءة أثناء الجلسة", navigator.wakeLock ? "" : "هذا المتصفح لا يدعم ذلك.", 'id="ps-awake"', pset.awake !== false);
}
document.addEventListener("click", async e => {
  if(e.target.closest("[data-sano]")){ try{ localStorage.setItem("timerAsk", "no") }catch(_){} render(); return }
  if(!e.target.closest("[data-saask]")) return;
  let p = "denied"; try{ p = await Notification.requestPermission() }catch(_){}
  render();
  toast(p === "granted" ? "سيصلك إشعار عند انتهاء الجلسة" : p === "denied" ? "لم يسمح المتصفح بالإشعارات. يمكنك تغيير ذلك من إعداداته" : "لم تُفعَّل الإشعارات");
});
