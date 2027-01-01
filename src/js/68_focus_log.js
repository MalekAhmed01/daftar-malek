/* ===== the sessions of a day, and one that was forgotten (#66) =====
   The list on the timer's page: today's, and with the arrows any day before it. The minutes and the task of a session of any day can be changed.
   The form under it logs a session that was not timed, on the day that is shown or another one. Such a session has man:true: its «at» is when it was
   written down, not when the work was done, so the list shows «يدوي» and not an hour.
   var and function: the first draw can come before this file runs. */
var focDay = "";                                            // "" = today, also after midnight
var focForm = {task:null, min:"", day:"", err:"", at:""};   // what is typed and not saved. task null, day "" = not chosen here
var focBusy = false;
function focShown(){ return focDay && focDay < today() ? focDay : today() }
function focArea(s){ return {taskId:s.taskId || "", title:s.title || "", area:s.area || "", client:s.client || ""} }
/* the tasks a session can be on: the open ones, today's first, then what was finished lately. Not the copy that a repeating task leaves for each day it was
   done: the task itself is open, and its time is counted on it */
function focTasks(first){
  const by = (a, b) => (b.id === first) - (a.id === first) || inToday(b) - inToday(a) || String(a.title).localeCompare(String(b.title), "ar");
  const from = plusDays(-30), done = tasks.filter(t => t.status === "done" && (!t.repeatOf || t.id === first) && (t.id === first || (t.doneDate || "") >= from));
  return {open:tasks.filter(t => t.status !== "done").sort(by), done:done.sort((a, b) => String(b.doneDate || "").localeCompare(String(a.doneDate || "")))};
}
function focName(t){ const p = parentOf(t); return p ? `${t.title} (${p.title})` : t.title }
function focOptions(sel){
  const l = focTasks(sel), one = t => `<option value="${esc(t.id)}"${t.id === sel ? " selected" : ""}>${esc(focName(t))}</option>`;
  return `<option value=""${sel ? "" : " selected"}>${NOTASK}</option>` + l.open.map(one).join("")
    + (l.done.length ? `<optgroup label="انتهت آخر 30 يومًا">${l.done.map(one).join("")}</optgroup>` : "");
}
function focRow(s){
  const at = s.man ? "يدوي" : new Date(s.at || Date.now()).toLocaleTimeString("ar-u-nu-latn", {hour:"numeric", minute:"2-digit"});
  const name = s.title || (s.taskId ? "تاسك اتمسح" : NOTASK);
  return `<div class="ses"><time>${at}</time><button type="button" class="st" dir="auto" data-sestask="${esc(s.id)}" aria-label="تغيير المهمة: ${esc(name)}">${esc(name)}</button>
    <input id="ses-${esc(s.id)}" type="number" min="1" max="600" value="${esc(s.min)}" aria-label="الدقايق" data-sesmin="${esc(s.id)}"><button class="x" type="button" data-sesdel="${esc(s.id)}" aria-label="امسح الجلسة">×</button></div>`;
}
function focBox(){
  const day = focShown(), now = day === today(), list = sessions.filter(s => s.date === day).sort((a, b) => (b.at || 0) - (a.at || 0));
  const arrow = (n, label, off) => `<button type="button" class="ds-x ds-go" data-sl="${n}" aria-label="${label}"${off ? " disabled" : ""}>${pkArr(n)}</button>`;
  const first = (dayFirst() || {}).id || "", sel = focForm.task === null ? (fsTask || first) : focForm.task, known = tasks.some(t => t.id === sel) ? sel : "";
  const err = focForm.err, bad = id => err && focForm.at === id ? ` aria-invalid="true" aria-describedby="ma-err"` : "";
  const wait = arrived.focus === true ? "" : weekWait("focus");
  return `<section class="section sl"><div class="mr-nav sl-nav">${arrow(-1, "اليوم السابق", false)}<h2>${now ? "النهارده" : esc(fmtDay(day))}${wait ? "" : `<small>${fmtMin(sumMin(list))}</small>`}</h2>${arrow(1, "اليوم التالي", now)}</div>
    ${list.length ? list.map(focRow).join("") : wait || `<div class="empty">${now ? "لسه مفيش جلسات النهارده." : "لا توجد جلسات في هذا اليوم."}</div>`}
    <form class="fman" id="f-manual" novalidate><b class="fman-h">جلسة نسيت تسجيلها</b>
      <label class="fman-t">المهمة<select id="ma-task">${focOptions(known)}</select></label>
      <label>الدقائق<input id="ma-min" type="number" inputmode="numeric" min="1" max="600" value="${esc(focForm.min)}"${bad("ma-min")}></label>
      <label>اليوم<input id="ma-day" type="date" min="2000-01-01" max="${esc(today())}" value="${esc(focForm.day === "" ? day : focForm.day)}"${bad("ma-day")}></label>
      <button class="btn" type="submit" id="ma-go">تسجيل</button>${err ? `<p class="fman-err" id="ma-err" role="alert">${err}</p>` : ""}</form></section>`;
}
/* what is in the boxes now. A day that was emptied stays empty: «-» */
function focRead(){
  const f = document.getElementById("f-manual"); if(!f) return null;
  const get = id => document.getElementById(id).value;
  return {task:get("ma-task"), min:get("ma-min"), day:get("ma-day")};
}
function focWrong(v){
  const m = Number(v.min);
  if(!v.min || !Number.isInteger(m) || m < 1 || m > 600) return ["ma-min", "اكتب الدقائق: من 1 إلى 600."];
  if(!/^\d{4}-\d\d-\d\d$/.test(v.day) || v.day < "2000-01-01" || v.day > today()) return ["ma-day", "اختر يومًا لا يأتي بعد اليوم."];
  return null;
}
document.addEventListener("input", e => {
  if(!["ma-min", "ma-day", "ma-task"].includes(e.target.id)) return;
  const v = focRead(), id = e.target.id;
  focForm = {task:id === "ma-task" ? v.task : focForm.task, min:v.min, day:id === "ma-day" ? v.day || "-" : focForm.day, err:"", at:""};
  const p = document.getElementById("ma-err"); if(p) p.remove();
  for(const k of ["ma-min", "ma-day"]) for(const a of ["aria-invalid", "aria-describedby"]) document.getElementById(k).removeAttribute(a);
});
document.addEventListener("submit", async e => {
  if(e.target.id !== "f-manual") return;
  e.preventDefault(); if(focBusy) return;
  const v = focRead(), err = focWrong(v);
  if(err){ focForm = {task:v.task, min:v.min, day:v.day || "-", err:err[1], at:err[0]}; render(); document.getElementById(err[0]).focus(); return }
  focBusy = true; let saved = false, id = "";
  try{ window.lastSesId = null; saved = await addSession(v.task, Number(v.min), v.day, true); id = window.lastSesId }finally{ focBusy = false }
  if(!saved) return;
  /* what was typed while it was saved is the next one */
  const now = focRead(); if(!now || now.min === v.min){ focForm = {task:v.task, min:"", day:"", err:"", at:""}; if(now) document.getElementById("ma-min").value = "" }
  focDay = v.day < today() ? v.day : ""; if(view === "focus"){ render(); document.getElementById("ma-go").focus({preventScroll:true}) }
  toast(`اتسجل ${fmtMin(Number(v.min))}` + (v.day < today() ? ` في ${fmtDay(v.day)}` : "") + capHeld(), async () => { await sesCol.doc(id).delete() });
});
document.addEventListener("click", async e => {
  const go = e.target.closest("[data-sl]");
  if(go && !go.disabled){
    const to = evAdd(focShown(), +go.dataset.sl); focDay = to < today() ? to : ""; focForm.day = ""; render();
    const h = document.querySelector("#view .sl-nav h2"), b = document.querySelector(`#view [data-sl="${go.dataset.sl}"]:not([disabled])`) || document.querySelector("#view [data-sl]");
    b.focus({preventScroll:true}); toastSay(h.innerText.replace(/\s+/g, " ")); return;
  }
  const b = e.target.closest("[data-sestask]");
  if(b){
    e.preventDefault(); e.stopPropagation();
    const s = sessions.find(x => x.id === b.dataset.sestask); if(!s) return;
    const l = drawing(() => focTasks(s.taskId)), row = t => mi(`data-sesto="${esc(t.id)}" data-sid="${esc(s.id)}"`, esc(t.title), {checked:t.id === s.taskId, hint:parentOf(t) ? esc(parentOf(t).title) : ""});
    openMenu(b, mi(`data-sesto="" data-sid="${esc(s.id)}"`, NOTASK, {checked:!s.taskId}) + l.open.map(row).join("")
      + (l.done.length ? `<div class="pop-date">انتهت آخر 30 يومًا</div>` + l.done.map(row).join("") : ""), "تغيير المهمة"); return;
  }
  const to = e.target.closest("[data-sesto]");
  if(!to) return;
  e.preventDefault(); e.stopPropagation(); closeMenu();
  const s = sessions.find(x => x.id === to.dataset.sid), t = tasks.find(x => x.id === to.dataset.sesto); if(!s || (s.taskId || "") === to.dataset.sesto || to.dataset.sesto && !t) return;
  const was = focArea(s), put = async d => { await sesCol.doc(s.id).update(d); focPomo(s.id, d) };
  try{ await put(t ? {taskId:t.id, title:t.title, area:t.area || "", client:t.client || ""} : focArea({})) }catch(_){ toast("تعذّر الحفظ، أعد المحاولة"); return }
  toast((t ? `انتقلت الجلسة إلى «${clip(t.title, 30)}»` : "الجلسة الآن " + NOTASK) + capHeld(), () => put(was));
}, true);
/* the session that has just ended, still in the bar: it names its task too */
function focPomo(id, d){
  if(!pomo || pomo.sesId !== id) return;
  pomo.id = d.taskId; pomo.title = d.title; savePomo(); paintPomo(); if(view === "focus") render();
}
