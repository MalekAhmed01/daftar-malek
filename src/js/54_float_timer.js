/* ===== the timer in a window of its own, over every other program (documentPictureInPicture: Chrome and Edge on a computer) =====
   Opened with a button, never where the browser cannot. It takes the page's styles and its look, and is drawn again with the bar (paintPomo).
   It lives only while this page is open. «pomoFloat» on this device: it was left open, so the next timer started by hand opens it again. */
var flWin=null, flBusy=false, flLeaving=false, flMsg="", flMsgT=0;
function flCan(){return !!window.documentPictureInPicture}
function flKept(){try{return localStorage.getItem("pomoFloat")==="1"}catch(_){return false}}
function flKeep(on){try{on?localStorage.setItem("pomoFloat","1"):localStorage.removeItem("pomoFloat")}catch(_){}}
// on the bar it is a small picture, so the bar stays as high as it was; the focus page says it in words
function floatBtn(small){
  if(!flCan())return "";
  const pip='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">'
    +'<rect x="3" y="5" width="18" height="14" rx="2"/><rect x="12" y="12" width="6.5" height="4.5" rx="1" fill="currentColor"/></svg>';
  return `<button class="btn${small?" fl-small":""}" type="button" data-float="1" aria-pressed="${!!flWin}" ${small?'aria-label="نافذة عائمة" ':""}title="نافذة عائمة: التايمر فوق كل البرامج">${small?pip:"نافذة عائمة"}</button>`;
}
// the browser allows it only right after a press, so this is called before anything is awaited
async function flOpen(){
  if(flWin||flBusy||!flCan())return;
  flBusy=true;
  let w=null;
  try{
    w=await documentPictureInPicture.requestWindow({width:300,height:190});
    const d=w.document;
    document.querySelectorAll('style,link[rel="stylesheet"]').forEach(x=>d.head.appendChild(d.importNode(x,true)));
    d.title="دفتر · التايمر";d.body.className="fl";
    d.addEventListener("click",flPress);
    w.addEventListener("pagehide",()=>{if(flWin!==w)return;w.clearInterval(w.flTick);flWin=null;if(!flLeaving){flKeep(false);paintPomo();render()}});
    flWin=w;
    // the window's own clock: a page that is behind other windows is slowed down by the browser
    w.flTick=w.setInterval(pomoTickNow,1000);
    flKeep(true);paintPomo();render();
  }catch(err){
    console.warn("float window",err);if(w&&flWin!==w)w.close();
    toast("تعذر فتح النافذة العائمة");
  }
  flBusy=false;
}
// a start that nobody pressed (the focus after a break) may not open a window: the browser would refuse it
function flAuto(){if(flKept()&&navigator.userActivation&&navigator.userActivation.isActive)flOpen()}
function flToggle(){if(!flWin){flOpen();return}const w=flWin;flShut();flKeep(false);paintPomo();render()}
// closed by the page itself: the choice that was kept stays
function flShut(){const w=flWin;if(!w)return;flWin=null;w.clearInterval(w.flTick);w.close()}
// a message of the page is said in the window too: the page is behind other programs
function flSay(m){if(!flWin)return;flMsg=m;clearTimeout(flMsgT);flMsgT=setTimeout(()=>{flMsg="";paintFloat()},4000);paintFloat()}
function flPress(e){
  const b=e.target.closest("[data-fl]");if(!b)return;
  const act={pause:pausePomo,resume:resumePomo,skip:skipPomo,plus:plusFive,stopat:stopAtEnd,break:startBreak,
    keep:keepPomo,again:againPomo,
    start:()=>startPomo("")}[b.dataset.fl];
  if(act)act();
}
function paintFloat(){
  if(!flWin)return;
  const d=flWin.document, root=d.documentElement;
  // the same theme and look as the page, also when they are changed while the window is open
  const own=document.documentElement;
  ["data-theme","data-look","data-dark"].forEach(n=>own.hasAttribute(n)?root.setAttribute(n,own.getAttribute(n)):root.removeAttribute(n));
  const had=d.activeElement&&d.activeElement.dataset?d.activeElement.dataset.fl:"";
  root.dir="rtl";
  const btn=(k,t,main)=>`<button class="btn${main?" primary":""}" type="button" data-fl="${esc(k)}">${t}</button>`;
  let time="",what="",note="",btns="";
  if(!pomo){time=clock(pset.focus*60000);note="لا يوجد تايمر الآن";btns=btn("start",IC.play+"ابدأ التايمر",1)}
  else if(pomo.doneAt){time="✓";what=pomo.title||NOTASK;
    note=movedOn()&&!pomo.sesId?"لم تُسجل":"انتهت الجلسة";btns=btn("break","استراحة",1)+btn("again","جلسة كمان")}
  else{const brk=pomo.kind==="break", over=pomo.over&&!pomo.keep;
    what=brk?(pomo.long?"استراحة طويلة":"استراحة"):(pomo.title||NOTASK);
    note=pomo.pausedAt?"واقف مؤقتاً":pomo.over?`انتهى الوقت عند ${fmtMin(pomo.endMin)}`:brk?"":"تركيز";
    time=pomo.over?overClock():clock(leftMs());
    btns=brk?btn("skip","خلّص الاستراحة",1)
      :over?btn("stopat",`✓ اقف عند ${fmtMin(pomo.endMin)}`,1)+btn("keep",IC.play+"كمّل")
      :btn(pomo.pausedAt?"resume":"pause",pomo.pausedAt?IC.play+"كمّل":IC.pause+"وقفة",1)+btn("skip","✓ خلّصت")+(pomo.over?"":btn("plus","+5 دقايق"))}
  d.body.innerHTML=`<div class="fl-t" id="fl-t">${esc(time)}</div>${what?`<div class="fl-what" dir="auto" title="${esc(what)}">${esc(what)}</div>`:""}
    <div class="fl-note">${esc(flMsg||note)}</div><div class="fl-btns">${btns}</div>`;
  // the body was drawn again: the cursor goes back to the same button, or to the one that took its place
  if(had){const again=d.querySelector(`[data-fl="${CSS.escape(had)}"]`)||d.querySelector("[data-fl]");if(again)again.focus()}
}
document.addEventListener("click",e=>{if(e.target.closest("[data-float]"))flToggle()});
addEventListener("pagehide",()=>{flLeaving=true});
addEventListener("pageshow",()=>{flLeaving=false});
// theme and look are attributes of <html> (21_theme.js): a change reaches the window at once
new MutationObserver(paintFloat).observe(document.documentElement,{attributeFilter:["data-theme","data-look","data-dark"]});
