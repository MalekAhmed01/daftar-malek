/* ===== the watch page's one player =====
   It lives in #wv-player, outside #view: an iframe that is moved or redrawn loads again and stops. On the page of what it plays
   it is laid over that page's .wv-slot; on every other page it is a small box in a corner, once something was played.
   There is never more than one, and it is never hidden while it plays: YouTube's rules forbid both that and sound alone.
   YouTube's frame is its ordinary address (the one without cookies does not know a Premium account, and shows it ads), spoken to with messages; Spotify's is its embed. Neither's script runs in this page. */
/* one press on something from a listening list: it plays in the small card, where the press was */
function wvListen(v){
  wvCol().doc(v.id).update({openedAt:Date.now()}).catch(()=>{});
  if(v.id===wvPid&&wvFrame()){
    if(!wvDead){if(!wvOn&&wvKind(v)!=="spotify")wvPress("play");return}
    wvStop()}
  if(!v.title)wvName(v.id,{ytId:v.ytId,kind:v.kind,ref:v.ref});
  wvAuto=true;wvStart(v,true)}
/* put where CSS says on a phone on its side: beside the page, so it is not moved there */
function wvSide(){return matchMedia("(max-width:959px) and (max-height:500px)").matches}
function wvItem(){return watchList.find(v=>v.id===wvPid)}
function wvFrame(){return document.querySelector("#wv-player iframe.wv-frame")}
/* keep: asked for away from its page, so it is not taken away for not being on it */
function wvStart(v,keep){
  if(v.id===wvPid&&wvFrame())return;
  wvStop();
  if(v.id===wvPid&&wvFrame())return;   // stopping saves, saving redraws, and the redraw may have started it already
  /* back after a reload: the place this tab had may not have reached the store. Its own page asks for it too, and it stays used */
  const back=wvKeptOpen&&wvKeptOpen.id===v.id&&wvKeptOpen.of===vOwner()?wvKeptOpen:null,stored=v,at=wvKey(v.pos,v.idx);wvKeptOpen=null;
  /* the store has a place this tab knew: its own last one is as new or newer. Any other was written elsewhere, and wins */
  const mine=!!back&&back.was.includes(at);
  if(back)keep=true;
  if(mine)v={...v,pos:back.pos,idx:back.idx,vid:back.vid||v.vid};
  wvKnown=mine?back.was.slice():[at];
  const k=wvKind(v),sp=k==="spotify",list=k==="list";
  if(sp)wvAuto=false;   // it takes no orders
  wvSound=wvSoundRead()||wvSound;   // another tab may have set it
  wvOn=false;wvRate=1;wvMute=!!wvSound&&wvSound.m;wvVol=wvSound?wvSound.v:100;wvSaidVol=wvSaidMute=null;
  wvPid=v.id;wvTime=v.pos||0;wvDur=v.dur||0;wvPosSaved=wvTime;wvPosAt=Date.now();wvStarted=false;wvUsed=!!keep;
  wvVid=k==="video"?v.ytId:"";wvIdx=wvIdxSaved=v.idx||0;wvIds=[];wvState=-1;wvLive=false;wvTo=null;
  /* what the store has, not what is shown: else wvNewer takes it for another device's place */
  if(mine){wvPosSaved=stored.pos||0;wvIdxSaved=stored.idx||0}
  /* the address cannot say which video of a list to start at: the player is told once it listens */
  wvCue=list&&(wvIdx||wvTime)?wvListAt(v,wvIdx,wvTime):null;
  /* the list may have changed since: its place is the video, and the number only says where that was */
  wvWant=list&&v.vid?{vid:v.vid,idx:wvIdx,pos:wvTime}:null;
  const common=`enablejsapi=1&playsinline=1&rel=0&origin=${encodeURIComponent(location.origin)}`;
  const src=sp?"https://open.spotify.com/embed/"+v.ref:
    list?`${WV_HOST}/embed?listType=playlist&list=${v.ref}&${common}`:`${WV_HOST}/embed/${v.ytId}?${common}&start=${Math.floor(wvTime)}`;
  const box=document.querySelector("#wv-player");
  box.querySelector(".wv-screen").innerHTML=`<iframe class="wv-frame" src="${esc(src)}" title="المشغل" referrerpolicy="strict-origin-when-cross-origin"
    sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox allow-presentation${sp?" allow-forms allow-storage-access-by-user-activation":""}"
    allow="autoplay; encrypted-media; picture-in-picture; fullscreen${sp?"; clipboard-write":""}" allowfullscreen></iframe>`;
  clearTimeout(wvDeaf);wvDead=false;wvQuiet(false);
  if(!sp){wvFrame().addEventListener("load",wvHello);wvDeaf=setTimeout(()=>{wvOn=false;wvDead=true;wvQuiet(true);wvCtl();
    if(!document.querySelector("#view .wv-noans"))toast("لم يستجب مشغل YouTube. تحقق من الاتصال، ثم اضغط عليه مرة أخرى.")},wvWait)}
  wvPlace();wvCtl()}
/* the page is being left, maybe for a reload: only a player that would follow to another page is kept */
function wvRemember(){
  const v=wvPid&&wvItem();if(!v||!wvStarted&&!wvUsed)return;
  const list=wvKind(v)==="list",over=wvState===0&&(!list||wvIds.length>0&&wvIdx>=wvIds.length-1);   // played to the end: it starts over
  const vid=list&&!over?wvListVid()||(wvWant&&wvWant.vid)||v.vid||"":"";
  try{sessionStorage.setItem("wvOpen",JSON.stringify({id:v.id,pos:over?0:Math.floor(wvTime),idx:over?0:wvIdx,vid,of:vOwner(),was:wvKnown}))}
  catch(_){try{sessionStorage.removeItem("wvOpen")}catch(_e){}}}
function wvKey(pos,idx){return Math.floor(pos||0)+":"+(idx||0)}
function wvKnow(pos,idx){const k=wvKey(pos,idx);if(!wvKnown.includes(k))wvKnown=[...wvKnown,k].slice(-20)}
/* the rows are here: what was open before the reload opens again, without playing */
function wvResume(){
  const v=wvKeptOpen&&!wvPid&&wvKeptOpen.of===vOwner()&&watchList.find(x=>x.id===wvKeptOpen.id);
  if(v&&!document.querySelector("#bt-login"))wvStart(v,true)}
function wvListAt(v,index,pos){return {listType:"playlist",list:v.ref,index,startSeconds:Math.floor(pos)}}
/* keep=false: the row is gone, there is no place to write */
function wvStop(keep=true){
  if(!wvPid)return;
  try{sessionStorage.removeItem("wvOpen")}catch(_){}
  /* the place is read now and written last: a store can redraw the page from inside the write */
  const write=keep&&wvPlaceToKeep(true);
  clearInterval(wvHi);clearTimeout(wvDeaf);wvPid="";wvStarted=wvUsed=false;wvCue=wvWant=wvTo=null;
  document.querySelector("#wv-player .wv-screen").innerHTML="";
  wvPlace();
  if(write)write()}
/* a window over the page: the player moves to its corner, above it, so that what plays stays in sight. A phone's add sheet is at the bottom, away from it,
   and a note or a task beside the list is not a window */
function wvCovered(){return [...OVS,"#ai-ov","#resolve-ov"].some(s=>{const e=document.querySelector(s),beside={"#kmodal":"k-docked","#overlay":"dock-on"}[s];
  return s!=="#cap-back"&&e&&!e.hidden&&!(beside&&document.body.classList.contains(beside))})}
/* the small player is in its first corner, whatever place was chosen: a window, the add window of a computer (at the top), the phone's sections sheet, which comes up
   from the bottom */
function wvCorner(){return wvCovered()||innerWidth>=960&&capIsOpen()||matchMedia("(max-width:959px)").matches&&document.body.classList.contains("side-open")}
/* out from under the windows, before going to the player's own page. false: a task has words that are not saved, so it stays open */
function wvUncover(){
  if(!$("#overlay").hidden&&edDirty){toast("احفظ المهمة أو ألغِها أولًا");return false}
  /* more than once: a menu inside the window closes first, or a script goes from the whole screen to its window */
  for(let i=0;i<3&&(ovOpen()||aiOpen);i++)document.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true,cancelable:true}));
  ovShut();closeSide();return true}
/* where the player is now. A player nothing was played in does not follow to another page */
function wvPlace(){
  const box=document.querySelector("#wv-player");if(!box)return;
  const v=wvPid&&wvItem();
  const slot=wvPid&&view==="watch"&&wvId===wvPid&&document.querySelector("#view .wv-slot");
  if(wvPid&&!slot&&!wvStarted&&!wvUsed){wvAuto=false;wvStop();return}
  const over=!!slot&&(wvStarted||wvUsed)&&wvCovered();
  /* a wide full screen is all writing, and the video floats over it */
  const afloat=!!slot&&wvAfloat();document.body.classList.toggle("wv-afloat",afloat);
  const mini=!!wvPid&&(!slot||over||afloat);box.classList.toggle("wv-yt",!!v&&wvKind(v)!=="spotify");
  box.hidden=!wvPid;box.classList.toggle("wv-inpage",!!slot&&!mini);box.classList.toggle("wv-float",mini);   // not «mini»: that class is the app's small button
  wvSpot(mini);document.body.classList.toggle("wv-short",mini&&!!v&&wvKind(v)==="spotify");
  /* written only when it changes: a write is itself a change the observer sees, and would call this again forever */
  const name=box.querySelector(".wv-mini-title");if(mini&&v&&name.textContent!==wvTitle(v))name.textContent=wvTitle(v);
  /* a very wide screen draws the page larger: what is measured is of the screen, what is written is of the page (ctZoom) */
  const r=slot&&!mini&&slot.getBoundingClientRect(),z=r?ctZoom():1;
  const to=r?{top:(r.top+scrollY)/z+"px",left:(r.left+scrollX)/z+"px",width:r.width/z+"px",height:r.height/z+"px"}:{top:"",left:"",width:"",height:""};
  for(const k in to)if(box.style[k]!==to[k])box.style[k]=to[k]}
/* a narrow or a low screen has no room to float it over the writing: the two stay apart there */
function wvAfloat(){return wvFull&&innerWidth>=960&&!document.body.classList.contains("wv-low")}
/* the small player where it was put (app.css does the sums). A window over the page has it in its own corner, at its own size */
function wvSpot(mini){
  const over=mini&&wvCorner();
  const b=document.body,to=mini&&!over?{"--wv-fx":wvSeat.fx,"--wv-up":wvSeat.up,"--wv-w":wvSeat.w?wvSeat.w+"px":""}:{"--wv-fx":"","--wv-up":"","--wv-w":""};
  for(const k in to)if(b.style.getPropertyValue(k)!==String(to[k]))b.style.setProperty(k,to[k]);
  b.classList.toggle("wv-moved",mini&&!over&&!!wvSeat.moved);b.classList.toggle("wv-over",over);
  /* the page and its messages make room for it only while it is near the bottom */
    /* the wide full screen: the card starts above the controls, however high they are */
  const side=b.classList.contains("wv-afloat")&&document.querySelector("#view .wv-side"),foot=side?side.offsetHeight+8+"px":"";
  if(b.style.getPropertyValue("--wv-foot")!==foot)b.style.setProperty("--wv-foot",foot);
  /* where it really is, after the floor of the timer and the tabs: the page makes room for it while it is low, and messages go above it
     (or, when there is no room above, to the top of the screen), never over the video */
  const p=document.querySelector("#wv-player"),r=mini&&p.getBoundingClientRect(),z=ctZoom(),low=r?innerHeight-r.bottom:0;
  b.classList.toggle("has-wvmini",mini&&(over||wvSide()||low<170*z||wvSeat.up<.15));
  const lift=!!r&&!wvSide()&&low<230*z,msg=lift?(r.top>90*z?(innerHeight-r.top)/z+8:innerHeight/z-64)+"px":"";
  b.classList.toggle("wv-lift",lift);if(b.style.getPropertyValue("--wv-msg")!==msg)b.style.setProperty("--wv-msg",msg)}
function wvDragTo(left,top){
  const r=document.querySelector("#wv-player").getBoundingClientRect(),part=(x,n)=>n>0?Math.min(1,Math.max(0,x/n)):0,m=16*ctZoom();
  /* only what moved: a move up must not forget the sideways place, where there is no room for it now or the floor holds the card up */
  if(Math.abs(left-r.left)>1&&innerWidth-2*m>r.width)wvSeat.fx=part(left-m,innerWidth-2*m-r.width);
  if(Math.abs(top-r.top)>1&&innerHeight-2*m>r.height)wvSeat.up=part(innerHeight-m-r.height-top,innerHeight-2*m-r.height);
  wvSeat.moved=true;wvPlace()}
function wvWide(w){wvSeat.w=Math.round(Math.min(4000,Math.max(280,w/ctZoom())));wvPlace()}
function wvSeatKeep(){try{localStorage.setItem("wvSeat",JSON.stringify(wvSeat))}catch(_){}}
/* moved by its bar, sized from its edges. They are beside the frame, never over it; while one is held the frame lets the mouse pass */
{const p=document.querySelector("#wv-player");
  p.addEventListener("pointerdown",e=>{
    if(wvHold&&wvHold.on)return;   // a second finger
    const edge=e.target.closest(".wv-edge"),bar=e.target.closest(".wv-mini");
    if(e.button||!p.classList.contains("wv-float")||wvCorner()||wvSide()||!edge&&(!bar||e.target.closest(".wv-mini-b,.wv-mini-shut")))return;
    wvHold={id:e.pointerId,x:e.clientX,y:e.clientY,r:p.getBoundingClientRect(),e:edge?edge.dataset.e:"",on:false}});
  addEventListener("pointermove",e=>{
    const h=wvHold;if(!h||e.pointerId!==h.id)return;
    if(!e.buttons){drop(e);return}   // the release was never heard
    const dx=e.clientX-h.x,dy=e.clientY-h.y;
    if(!h.on){if(Math.hypot(dx,dy)<5)return;h.on=true;p.setPointerCapture(h.id);document.body.classList.add("wv-held")}
    if(!h.e){wvDragTo(h.r.left+dx,h.r.top+dy);return}
    const x=h.e.includes("l")?-dx:dx,y=(h.e[0]==="t"?-dy:dy)*16/9;   // the height follows the width, in the shape of the video
    wvWide(h.r.width+(h.e==="t"||h.e==="b"||h.e.length>1&&Math.abs(y)>Math.abs(x)?y:x));
    const r=p.getBoundingClientRect();   // the opposite side stays where it was
    wvDragTo(h.e.includes("l")?h.r.right-r.width:h.r.left,h.e[0]==="t"?h.r.bottom-r.height:h.r.top)});
  const drop=e=>{
    const h=wvHold;if(!h||e.pointerId!==h.id)return;wvHold=null;if(!h.on)return;
    document.body.classList.remove("wv-held");wvSeatKeep();
    /* the press that ends a drag is not a press on the name */
    const no=ev=>{ev.stopPropagation();ev.preventDefault()};addEventListener("click",no,{capture:true,once:true});setTimeout(()=>removeEventListener("click",no,true),0)};
  addEventListener("pointerup",drop);addEventListener("pointercancel",drop);
  p.addEventListener("keydown",e=>{
    const d={ArrowUp:[0,-40],ArrowDown:[0,40],ArrowLeft:[-40,0],ArrowRight:[40,0]}[e.key];
    if(!d||!e.target.closest(".wv-mini-title")||wvCorner()||wvSide())return;
    e.preventDefault();e.stopPropagation();const r=p.getBoundingClientRect();wvDragTo(r.left+d[0],r.top+d[1]);wvSeatKeep()});
  p.addEventListener("click",e=>{
    if(!e.target.closest("[data-wv-size]")||wvCorner())return;
    const r=p.getBoundingClientRect(),w=[356,520,720].find(x=>x>r.width+8)||356;
    wvWide(w);if(w>356&&p.getBoundingClientRect().width<=r.width+8)wvWide(356);   // no room for a larger one
    /* one that was never moved keeps its first corner, beside an open side panel */
    if(wvSeat.moved){const n=p.getBoundingClientRect();wvDragTo(r.left+(r.width-n.width)/2,r.bottom-n.height)}
    wvSeatKeep()})}
/* the page was drawn again, or changed its size */
{const again=()=>{
    if(wvPid){wvPlace();return}
    /* closed with its button while a window was over its own page: the page has a player again when the window goes */
    if(!wvReturn)return;
    if(view!=="watch"||wvId!==wvReturn){wvReturn="";return}
    const v=document.querySelector("#view .wv-slot")&&!wvCovered()&&!document.querySelector("#bt-login")&&wvVideo();
    if(v){wvReturn="";wvStart(v)}};
  /* drawn again, something shown or hidden (a banner above the page, a window over it), a size, the end of the page's entrance */
  new MutationObserver(again).observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:["hidden"]});
  const sized=new ResizeObserver(again);sized.observe(document.querySelector("#view"));sized.observe(document.body);
  addEventListener("resize",again);document.addEventListener("animationend",again)
  /* the lists beside the page shown or hidden: the page moves without another size */
  const paint=paintShell2;paintShell2=function(){paint();again()}}
/* a press inside the frame is all that is known of Spotify's player: it then follows to the other pages */
addEventListener("blur",()=>setTimeout(()=>{if(wvPid&&document.activeElement===wvFrame())wvUsed=true},0));

/* the player has said nothing since it was opened: no connection, or YouTube is blocked here */
function wvQuiet(on){const p=document.querySelector("#view .wv-noans");if(p&&p.hidden===on)p.hidden=!on}
function wvSay(msg){const f=wvFrame();if(f&&f.contentWindow)f.contentWindow.postMessage(JSON.stringify(msg),WV_HOST)}
function wvDo(func,...args){wvSay({event:"command",func,args})}
/* asked again until the player answers: one message can arrive before it listens */
function wvHello(){
  clearInterval(wvHi);let left=40;
  const ask=()=>{wvSay({event:"listening",id:1,channel:"widget"});if(--left<1)clearInterval(wvHi)};
  ask();wvHi=setInterval(ask,500)}
/* ytId: which video of a playlist the minute belongs to */
function wvSeek(s,ytId){
  const v=wvItem();if(!v)return;
  const other=wvKind(v)==="list"&&ytId&&ytId!==wvVid,i=other?wvIds.indexOf(ytId):0;
  if(other&&!wvIds.length){toast("جارٍ تحميل القائمة. أعد المحاولة بعد قليل.");return}
  if(i<0){toast("هذا الفيديو لم يعد في القائمة");return}
  wvCue=wvWant=wvTo=null;   // a minute that was asked for comes before the place kept from last time
  if(other){wvTime=s;wvIdx=i;wvVid=ytId;wvStarted=true;wvDo("loadPlaylist",wvListAt(v,i,s));return}
  wvTime=s;wvStarted=true;wvDo("seekTo",s,true);wvDo("playVideo")}
/* a video repeats by being started again at its end; a list is told to go round */
async function wvLoop(){
  const v=wvItem();if(!v)return;
  const on=!v.loop;
  if(await wvFlag(v.id,"loop")&&wvPid===v.id&&wvKind(v)==="list")wvDo("setLoop",on)}
/* every 30 seconds of playing and when it is left: in the GitHub store each save is a commit */
function wvPlaceToKeep(now){
  const v=wvItem();if(!v||wvKind(v)==="spotify"||!wvStarted)return null;
  if(Math.abs(wvTime-wvPosSaved)<5&&wvIdx===wvIdxSaved||!now&&Date.now()-wvPosAt<30000)return null;
  wvPosSaved=wvTime;wvIdxSaved=wvIdx;wvPosAt=Date.now();wvKnow(wvTime,wvIdx);
  const id=v.id,place={pos:Math.floor(wvTime),dur:Math.floor(wvDur),...wvKind(v)==="list"?{idx:wvIdx,vid:wvListVid()}:{}};
  return ()=>wvCol().doc(id).update(place).catch(()=>{})}
function wvListVid(){const id=wvIds[wvIdx]||wvVid;return WV_YT.test(id||"")?id:""}
/* the row came with another place than the one this player saved: it was watched on another device. Taken unless something plays here, so that the old
   place is not saved over it */
function wvNewer(){
  const v=wvItem();if(!v||!wvFrame()||wvKind(v)==="spotify"||[0,1,3].includes(wvState))return;
  const pos=v.pos||0,idx=v.idx||0;
  if(Math.floor(pos)===Math.floor(wvPosSaved)&&idx===wvIdxSaved)return;
  wvTime=wvPosSaved=pos;wvIdx=wvIdxSaved=idx;wvPosAt=Date.now();wvKnow(pos,idx);
  if(wvKind(v)==="list"){
    /* not played yet at the new place, but it was here: it stays on the other pages */
    wvUsed=wvUsed||wvStarted;wvStarted=false;wvWant=v.vid?{vid:v.vid,idx,pos}:null;
    if(wvIds.length){wvDo("cuePlaylist",wvListAt(v,idx,pos));wvListFix(v)}else wvCue=wvListAt(v,idx,pos)}
  else if(wvStarted){wvTo=pos;wvDo("seekTo",pos,true);wvDo("pauseVideo")}
  else{
    const cue={videoId:v.ytId,startSeconds:Math.floor(pos)};
    if(wvLive)wvDo("cueVideoById",cue);else wvCue=cue}}   // it does not listen yet: told with its first answer
/* the player gave the list as it is now: the video of the place is found in it. When it was taken out, the one that has its number starts from its beginning.
   YouTube gives the first 200 at most, so in a long list one that is not seen may still be there */
function wvListFix(v){
  const w=wvWant;wvWant=null;if(!w||wvStarted&&!w.play)return;
  const at=wvIds.indexOf(w.vid);
  if(at===w.idx||at<0&&wvIds.length>=200)return;
  wvIdx=at<0?Math.min(w.idx,wvIds.length-1):at;wvTime=at<0?0:w.pos;
  wvDo(w.play?"loadPlaylist":"cuePlaylist",wvListAt(v,wvIdx,wvTime))}
function wvKeepPos(now){const write=wvPlaceToKeep(now);if(write)write()}
function wvSoundKeep(){
  wvSound={v:wvVol,m:wvMute};try{localStorage.setItem("wvSound",JSON.stringify(wvSound))}catch(_){}}
/* told to a player with its first answer, before it is told to play */
function wvSoundTell(){
  if(!wvSound)return;
  wvDo("setVolume",wvSound.v);wvDo(wvSound.m?"mute":"unMute")}
/* also a change made on the player's own speaker, inside the frame. A change is what differs both from what the player said before and from what is set here:
   so its first words, what it says before it has heard, its answer to what it was told, and a volume that cannot be set (a phone) are none */
function wvHeardSound(i){
  let changed=false;
  if(Number.isFinite(i.volume)){
    if(wvSaidVol===null){if(!wvSound)wvVol=i.volume}
    else if(i.volume!==wvSaidVol&&i.volume!==wvVol){wvVol=i.volume;changed=true}
    wvSaidVol=i.volume}
  if(typeof i.muted==="boolean"){
    if(wvSaidMute===null){if(!wvSound)wvMute=i.muted}
    else if(i.muted!==wvSaidMute&&i.muted!==wvMute){wvMute=i.muted;changed=true}
    wvSaidMute=i.muted}
  if(changed)wvSoundKeep()}
/* what the player says about itself. Before it plays it may say 0, which is not the place */
function wvHeard(i){
  const v=wvItem();if(!v)return;
  const list=wvKind(v)==="list";
  if(Number.isInteger(i.playerState))wvState=i.playerState;
  if(i.playerState===1)wvStarted=true;
  if(Number.isInteger(i.playerState))wvOn=i.playerState===1||i.playerState===3;
  wvHeardSound(i);
  if(Number.isFinite(i.playbackRate))wvRate=i.playbackRate;
  if(Number.isFinite(i.duration)&&i.duration>0)wvDur=i.duration;
  if(Array.isArray(i.playlist)){wvIds=i.playlist;if(list&&wvIds.length)wvListFix(v)}
  if(list&&i.videoData&&WV_YT.test(i.videoData.video_id||""))wvVid=i.videoData.video_id;
  if(!wvStarted)return;
  /* told to go to the place from another device: what it says until it is there is the old place */
  if(wvTo!==null&&i.playerState!==1&&!(Math.abs(i.currentTime-wvTo)<5))return;
  wvTo=null;
  if(list&&Number.isInteger(i.playlistIndex)&&i.playlistIndex>=0)wvIdx=i.playlistIndex;
  if(Number.isFinite(i.currentTime))wvTime=i.currentTime;
  /* played to the end: next time it starts over. A list goes on to its next video by itself */
  if(i.playerState===0){
    if(!list&&v.loop){wvDo("seekTo",0,true);wvDo("playVideo")}
    if((!list||wvIds.length&&wvIdx>=wvIds.length-1)&&(wvPosSaved!==wvTime||wvIdxSaved!==wvIdx)){
      wvPosSaved=wvTime;wvIdxSaved=wvIdx;wvKnow(0,0);wvCol().doc(v.id).update({pos:0,dur:Math.floor(wvDur),...list?{idx:0,vid:""}:{}}).catch(()=>{})}
    return}
  wvKeepPos(i.playerState===2)}
addEventListener("message",e=>{
  const f=wvFrame();if(e.origin!==WV_HOST||!f||e.source!==f.contentWindow)return;
  clearInterval(wvHi);wvDead=false;if(wvDeaf){clearTimeout(wvDeaf);wvDeaf=0;wvQuiet(false)}
  let m;try{m=JSON.parse(e.data)}catch(_){return}
  const v=wvItem();if(!wvLive)wvSoundTell();wvLive=true;
  if(v&&wvKind(v)==="list"){
    if(wvWant&&wvAuto)wvWant.play=true;
    if(wvCue){const cue=wvCue;wvCue=null;wvDo(wvAuto?"loadPlaylist":"cuePlaylist",cue)}
    else if(wvAuto)wvDo("playVideo")
    if(v.loop&&m&&m.event==="onReady")wvDo("setLoop",true)}
  else if(wvCue){const cue=wvCue;wvCue=null;wvDo(wvAuto?"loadVideoById":"cueVideoById",cue)}
  else if(wvAuto)wvDo("playVideo");
  wvAuto=false;
  if(m&&m.info&&typeof m.info==="object"){wvHeard(m.info);wvCtl()}});
/* typing on the wide full screen: the line being written comes out from under the video */
function wvClearCaret(){
  if(!document.body.classList.contains("wv-afloat"))return;
  const s=getSelection(),at=s.rangeCount&&s.anchorNode,el=at&&(at.nodeType===1?at:at.parentElement),box=el&&el.closest("#view .wv-box");if(!box)return;
  let r=s.getRangeAt(0).getBoundingClientRect();if(!r.height)r=el.getBoundingClientRect();
  const c=document.querySelector("#wv-player").getBoundingClientRect();
  if(r.left<c.right&&r.right>c.left&&r.top<c.bottom&&r.bottom>c.top&&c.top-box.getBoundingClientRect().top>r.height+8)box.scrollTop+=(r.bottom-c.top+12)}
document.addEventListener("selectionchange",()=>requestAnimationFrame(wvClearCaret));
