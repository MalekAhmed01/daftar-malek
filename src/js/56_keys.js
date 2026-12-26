/* ===== the keyboard: the video's keys, and «Escape» on the page of a video =====
   A key is known by its place (e.code), so an Arabic keyboard and an English one do the same.
   On the video's page: space or K plays and pauses, the arrows go 10 seconds back or on, M mutes, F is the full screen.
   On the other pages only K, for the small player: the other keys stay the page's (space starts the focus timer there). */
let keysTab=false,keysDown=0,keysEsc=false;   // keysTab: what has the cursor was reached with Tab, and space is its own
addEventListener("pointerdown",()=>{keysTab=false},true);
addEventListener("keydown",e=>{keysDown=Date.now();if(e.key==="Tab")keysTab=true},true);
function keysWriting(t){return !!t&&(t.isContentEditable||/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)&&t.type!=="range")}
/* something is open over the page: the keys are its own */
function keysBusy(){
  if(menuEl||hdMenuEl||aiOpen||wvCovered()||document.body.classList.contains("side-open"))return true;
  const docked=el=>(document.body.classList.contains("dock-on")&&el.closest("#overlay"))||(document.body.classList.contains("k-docked")&&el.closest("#kmodal"));
  return [...document.querySelectorAll('[role="dialog"],[role="alertdialog"],.overlay,.pop')].some(el=>el.getClientRects().length&&!docked(el))}
/* the key's work, or null when it is not one here */
function keysDo(e){
  const page=view==="watch"&&!!wvId&&!!wvVideo(),v=page?wvVideo():wvPid&&wvFrame()&&wvItem();
  if(!v)return null;
  const t=e.target,el=t&&t.closest?t:document.body,takes=wvKind(v)!=="spotify",play=()=>wvPress("play");
  if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey)return e.key==="Enter"&&page&&takes&&el.closest("#view .wv-box")?play:null;
  if(e.ctrlKey||e.metaKey||e.altKey||e.shiftKey||e.isComposing||keysWriting(t)||keysBusy())return null;
  if(e.code==="KeyK")return takes&&!e.repeat?play:null;
  if(!page)return null;
  if(e.code==="KeyF")return e.repeat?null:()=>wvFull?wvUnfull():wvSetLay("full");
  if(!takes)return null;
  if(e.code==="KeyM")return e.repeat?null:()=>wvPress("mute");
  if(e.code==="Space"){
    if(keysTab&&el.closest("button,a,input,summary,[role=button],[role=link],[role=checkbox]"))return null;
    return e.repeat?()=>{}:play}
  /* the arrows move inside a row of choices, the volume, and the small player's bar */
  if((e.key==="ArrowLeft"||e.key==="ArrowRight")&&!el.closest("input,.md-bar,.wv-mini,[role=toolbar],[role=radiogroup],[role=slider]"))
    return ()=>wvPress(e.key==="ArrowLeft"?"back":"fwd");
  return null}
addEventListener("keydown",e=>{
  if(e.defaultPrevented)return;
  const run=keysDo(e);if(!run)return;
  e.preventDefault();e.stopPropagation();run()},true);
/* a button is pressed when space is let go, in some browsers: not the one that was last clicked */
addEventListener("keyup",e=>{if(e.code==="Space"&&!keysTab&&view==="watch"&&wvId&&!keysWriting(e.target)&&!keysBusy())e.preventDefault()},true);

/* «Escape» with nothing open: out of the writing box first, then back from the video. Asked before anything has closed itself */
addEventListener("keydown",e=>{if(e.key==="Escape")keysEsc=view==="watch"&&!!wvId&&!wvFull&&!keysBusy()},true);
document.addEventListener("keydown",e=>{
  if(e.key!=="Escape"||!keysEsc||e.defaultPrevented||e.repeat)return;
  keysEsc=false;
  if(keysWriting(e.target)){document.activeElement.blur();return}
  wvGoUp(wvVideo())});

/* a press on the video takes the keyboard into YouTube's frame, where none of these keys arrive: it is taken back.
   Not from a keyboard's way in («skip to the player»), from Spotify, which takes no orders, or from the player's own full screen */
addEventListener("blur",()=>setTimeout(()=>{
  const f=wvFrame(),v=f&&wvItem();
  if(!v||wvKind(v)==="spotify"||document.activeElement!==f||document.fullscreenElement===f||Date.now()-keysDown<1000)return;
  if(!document.querySelector("#wv-player:hover")||!matchMedia("(pointer:fine)").matches)return;
  keysTab=false;f.blur();window.focus()},300));
