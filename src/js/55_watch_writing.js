/* ===== writing on a phone: the video and the writing share what the keyboard leaves of the screen (the look is under «wv-writing» in app.css) ===== */
/* the page's place before, the tallest the screen was seen, and whether the keyboard has taken from it */
var wvWas=null,wvTall=0,wvShrank=false;
/* a finger on a narrow screen: there is a keyboard on the screen. A computer's page stays as it is */
function wvTypes(){return matchMedia("(max-width:600px) and (pointer:coarse)").matches}
function wvShownH(){return window.visualViewport?visualViewport.height:innerHeight}
function wvWriting(on){
  if(wvTyping===on)return;
  if(on){wvWas={id:wvId,y:scrollY};wvTall=wvShownH();wvShrank=false}
  wvTyping=on;
  document.body.classList.toggle("wv-writing",on);
  /* the page was shorter while it held still: back to where it was, unless another page is open by now */
  if(!on&&wvWas&&view==="watch"&&wvId===wvWas.id)scrollTo(0,wvWas.y);
  wvWritingFit()}
function wvWritingEnd(){
  if(document.activeElement)document.activeElement.blur();
  wvWriting(false)}
/* what is seen of the screen: an iPhone's keyboard covers the page without making it shorter */
function wvWritingFit(){
  const v=window.visualViewport,s=document.documentElement.style,h=wvShownH();
  if(wvTyping&&v){s.setProperty("--wv-vh",h/ctZoom()+"px");s.setProperty("--wv-top",v.offsetTop/ctZoom()+"px")}
  else{s.removeProperty("--wv-top");if(!wvFull)s.removeProperty("--wv-vh")}
  document.body.classList.toggle("wv-kb",wvTyping&&h<520);
  document.body.classList.toggle("wv-tight",wvTyping&&h<340);
  if(wvPid)wvPlace()}
function wvResized(){
  if(!wvTyping)return;
  /* turned on its side: no room for the two above a keyboard */
  if(!wvTypes()){wvWritingEnd();return}
  const h=wvShownH();
  wvTall=Math.max(wvTall,h);
  if(h<wvTall-150)wvShrank=true;
  /* the keyboard went and left the focus where it was (Android's Back). A press on the video also puts it away: that is still the writing page */
  else if(wvShrank&&h>wvTall-80&&!menuEl&&!document.activeElement.closest("#wv-player")){wvWritingEnd();return}
  wvWritingFit();
  mdShow(document.querySelector("#w-text"))}
addEventListener("resize",wvResized);
if(window.visualViewport)for(const k of ["resize","scroll"])visualViewport.addEventListener(k,wvResized);
document.addEventListener("focusin",e=>{
  if(wvFull||view!=="watch"||!wvId||wvPid!==wvId||!wvTypes()||!e.target.closest("#view .wv-box .cm-content,#view .wv-box textarea"))return;
  /* Spotify's player has its own height, too high to stand above a keyboard */
  if(wvKind(wvItem())==="spotify")return;
  wvWriting(true);
  /* the writing has its own scroll only from now: the line that was pressed is brought into it */
  setTimeout(()=>{if(wvTyping)mdShow(document.querySelector("#w-text"))})});
/* the keyboard was put away by its own key. A menu of the writing's buttons, or the video, has the focus for a moment: that is still writing */
document.addEventListener("focusout",()=>{if(wvTyping)setTimeout(()=>{if(wvTyping&&!menuEl&&!document.activeElement.closest("#view .wv-one,#wv-player"))wvWriting(false)},100)});
/* a press beside the writing must not take the focus from it, or the keyboard closes and the button moves away from the finger */
document.addEventListener("mousedown",e=>{if(wvTyping&&e.target.closest("#view .wv-one")&&!e.target.closest(".wv-box"))e.preventDefault()});
/* a way out that does not depend on the keyboard */
document.addEventListener("click",e=>{if(e.target.closest("[data-wv-written]"))wvWritingEnd()});
