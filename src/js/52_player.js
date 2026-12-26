/* ===== the watch page's one player =====
   It lives in #wv-player, outside #view: an iframe that is moved or redrawn loads again and stops. On the page of what it plays
   it is laid over that page's .wv-slot; on every other page it is a small box in a corner, once something was played.
   There is never more than one, and it is never hidden while it plays: YouTube's rules forbid both that and sound alone.
   YouTube's frame is the one without cookies, spoken to with messages; Spotify's is its embed. Neither's script runs in this page. */
function wvItem(){return watchList.find(v=>v.id===wvPid)}
function wvFrame(){return document.querySelector("#wv-player iframe.wv-frame")}
function wvStart(v){
  if(v.id===wvPid&&wvFrame())return;
  wvStop();
  const k=wvKind(v),sp=k==="spotify",list=k==="list";
  wvPid=v.id;wvTime=v.pos||0;wvDur=v.dur||0;wvPosSaved=wvTime;wvPosAt=Date.now();wvStarted=wvUsed=false;
  wvVid=k==="video"?v.ytId:"";wvIdx=wvIdxSaved=v.idx||0;wvIds=[];
  /* the address cannot say which video of a list to start at: the player is told once it listens */
  wvCue=list&&(wvIdx||wvTime)?{listType:"playlist",list:v.ref,index:wvIdx,startSeconds:Math.floor(wvTime)}:null;
  const common=`enablejsapi=1&playsinline=1&rel=0&origin=${encodeURIComponent(location.origin)}`;
  const src=sp?"https://open.spotify.com/embed/"+v.ref:
    list?`${WV_HOST}/embed?listType=playlist&list=${v.ref}&${common}`:`${WV_HOST}/embed/${v.ytId}?${common}&start=${Math.floor(wvTime)}`;
  const box=document.querySelector("#wv-player");
  box.querySelector(".wv-screen").innerHTML=`<iframe class="wv-frame" src="${esc(src)}" title="المشغل" referrerpolicy="strict-origin-when-cross-origin"
    sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox allow-presentation${sp?" allow-forms allow-storage-access-by-user-activation":""}"
    allow="autoplay; encrypted-media; picture-in-picture; fullscreen${sp?"; clipboard-write":""}" allowfullscreen></iframe>`;
  if(!sp)wvFrame().addEventListener("load",wvHello);
  wvPlace()}
/* keep=false: the row is gone, there is no place to write */
function wvStop(keep=true){
  if(!wvPid)return;
  if(keep)wvKeepPos(true);
  clearInterval(wvHi);wvPid="";wvStarted=wvUsed=false;
  document.querySelector("#wv-player .wv-screen").innerHTML="";
  wvPlace()}
/* where the player is now. A player nothing was played in does not follow to another page */
function wvPlace(){
  const box=document.querySelector("#wv-player");if(!box)return;
  const v=wvPid&&wvItem();
  const slot=wvPid&&view==="watch"&&wvId===wvPid&&document.querySelector("#view .wv-slot");
  if(wvPid&&!slot&&!wvStarted&&!wvUsed){wvStop();return}
  const mini=!!wvPid&&!slot;
  box.hidden=!wvPid;box.classList.toggle("wv-inpage",!!slot);box.classList.toggle("wv-float",mini);   // not «mini»: that class is the app's small button
  document.body.classList.toggle("has-wvmini",mini);
  if(mini&&v)box.querySelector(".wv-mini-title").textContent=wvTitle(v);
  const r=slot&&slot.getBoundingClientRect();
  const to=r?{top:r.top+scrollY+"px",left:r.left+scrollX+"px",width:r.width+"px",height:r.height+"px"}:{top:"",left:"",width:"",height:""};
  for(const k in to)if(box.style[k]!==to[k])box.style[k]=to[k]}
/* the page was drawn again, or changed its size */
{const view_=document.querySelector("#view");
  new MutationObserver(()=>{if(wvPid)wvPlace()}).observe(view_,{childList:true,subtree:true});
  const sized=new ResizeObserver(()=>{if(wvPid)wvPlace()});sized.observe(view_);sized.observe(document.body);
  addEventListener("resize",()=>{if(wvPid)wvPlace()})}
/* a press inside the frame is all that is known of Spotify's player: it then follows to the other pages */
addEventListener("blur",()=>setTimeout(()=>{if(wvPid&&document.activeElement===wvFrame())wvUsed=true},0));

function wvSay(msg){const f=wvFrame();if(f&&f.contentWindow)f.contentWindow.postMessage(JSON.stringify(msg),WV_HOST)}
function wvDo(func,...args){wvSay({event:"command",func,args})}
/* asked again until the player answers: one message can arrive before it listens */
function wvHello(){
  clearInterval(wvHi);let left=40;
  const ask=()=>{wvSay({event:"listening",id:1,channel:"widget"});if(--left<1)clearInterval(wvHi)};
  ask();wvHi=setInterval(ask,500)}
function wvNow(){return wvTime}
/* ytId: which video of a playlist the minute belongs to */
function wvSeek(s,ytId){
  const v=wvItem();if(!v)return;
  if(wvKind(v)==="list"&&ytId&&ytId!==wvVid){
    const i=wvIds.indexOf(ytId);if(i<0){toast("هذا الفيديو لم يعد في القائمة");return}
    wvTime=s;wvIdx=i;wvVid=ytId;wvStarted=true;wvDo("loadPlaylist",{listType:"playlist",list:v.ref,index:i,startSeconds:s});return}
  wvTime=s;wvStarted=true;wvDo("seekTo",s,true);wvDo("playVideo")}
/* a video repeats by being started again at its end; a list is told to go round */
async function wvLoop(){
  const v=wvItem();if(!v)return;
  if(wvKind(v)==="list")wvDo("setLoop",!v.loop);
  await wvFlag(v.id,"loop")}
/* every 30 seconds of playing and when it is left: in the GitHub store each save is a commit */
function wvKeepPos(now){
  const v=wvItem();if(!v||wvKind(v)==="spotify"||!wvStarted)return;
  if(Math.abs(wvTime-wvPosSaved)<5&&wvIdx===wvIdxSaved||!now&&Date.now()-wvPosAt<30000)return;
  wvPosSaved=wvTime;wvIdxSaved=wvIdx;wvPosAt=Date.now();
  wvCol().doc(v.id).update({pos:Math.floor(wvTime),dur:Math.floor(wvDur),...wvKind(v)==="list"?{idx:wvIdx}:{}}).catch(()=>{})}
/* what the player says about itself. Before it plays it may say 0, which is not the place */
function wvHeard(i){
  const v=wvItem();if(!v)return;
  const list=wvKind(v)==="list";
  if(i.playerState===1)wvStarted=true;
  if(Number.isFinite(i.duration)&&i.duration>0)wvDur=i.duration;
  if(Array.isArray(i.playlist))wvIds=i.playlist;
  if(list&&i.videoData&&WV_YT.test(i.videoData.video_id||""))wvVid=i.videoData.video_id;
  if(!wvStarted)return;
  if(list&&Number.isInteger(i.playlistIndex)&&i.playlistIndex>=0)wvIdx=i.playlistIndex;
  if(Number.isFinite(i.currentTime))wvTime=i.currentTime;
  /* played to the end: next time it starts over. A list goes on to its next video by itself */
  if(i.playerState===0){
    if(!list&&v.loop){wvDo("seekTo",0,true);wvDo("playVideo")}
    if((!list||wvIdx>=wvIds.length-1)&&(wvPosSaved!==wvTime||wvIdxSaved!==wvIdx)){
      wvPosSaved=wvTime;wvIdxSaved=wvIdx;wvCol().doc(v.id).update({pos:0,dur:Math.floor(wvDur),...list?{idx:0}:{}}).catch(()=>{})}
    return}
  wvKeepPos(i.playerState===2)}
addEventListener("message",e=>{
  const f=wvFrame();if(e.origin!==WV_HOST||!f||e.source!==f.contentWindow)return;
  clearInterval(wvHi);
  let m;try{m=JSON.parse(e.data)}catch(_){return}
  const v=wvItem();
  if(v&&wvKind(v)==="list"){
    if(wvCue){const cue=wvCue;wvCue=null;wvDo("cuePlaylist",cue)}
    if(v.loop&&m&&m.event==="onReady")wvDo("setLoop",true)}
  if(m&&m.info&&typeof m.info==="object")wvHeard(m.info)});
