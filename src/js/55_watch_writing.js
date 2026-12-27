/* ===== writing on a phone: the video and the writing share what the keyboard leaves of the screen (the look is under «wv-writing» in app.css) ===== */
/* a finger on a narrow screen: there is a keyboard on the screen. A computer's page stays as it is */
function wvTypes(){return matchMedia("(max-width:600px) and (pointer:coarse)").matches}
function wvWriting(on){
  if(wvTyping===on)return;
  wvTyping=on;
  document.body.classList.toggle("wv-writing",on);
  wvWritingFit()}
/* what is seen of the screen: an iPhone's keyboard covers the page without making it shorter */
function wvWritingFit(){
  const v=window.visualViewport,s=document.documentElement.style;
  if(wvTyping&&v){s.setProperty("--wv-vh",v.height/ctZoom()+"px");s.setProperty("--wv-top",v.offsetTop/ctZoom()+"px")}
  else{s.removeProperty("--wv-top");if(!wvFull)s.removeProperty("--wv-vh")}
  document.body.classList.toggle("wv-kb",wvTyping&&(v?v.height:innerHeight)<520);
  if(wvPid)wvPlace()}
if(window.visualViewport)for(const k of ["resize","scroll"])visualViewport.addEventListener(k,()=>{if(wvTyping)wvWritingFit()});
document.addEventListener("focusin",e=>{
  if(wvFull||view!=="watch"||!wvId||wvPid!==wvId||!wvTypes()||!e.target.closest("#view .wv-box"))return;
  /* Spotify's player has its own height, too high to stand above a keyboard */
  if(wvKind(wvItem())!=="spotify")wvWriting(true)});
/* the keyboard was put away. A menu of the writing's buttons has the focus for a moment: that is still writing */
document.addEventListener("focusout",()=>{if(wvTyping)setTimeout(()=>{if(wvTyping&&!menuEl&&!document.activeElement.closest("#view .wv-one"))wvWriting(false)},100)});
/* a press on a button must not take the focus from the writing, or the keyboard closes and the button moves away from the finger */
document.addEventListener("mousedown",e=>{if(wvTyping&&e.target.closest("#view .wv-one button"))e.preventDefault()});
/* a way out that does not depend on the keyboard: Android's Back closes it and leaves the focus where it was */
document.addEventListener("click",e=>{
  if(!e.target.closest("[data-wv-written]"))return;
  document.activeElement.blur();
  wvWriting(false)});
