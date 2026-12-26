/* ===== the watch page: YouTube videos kept here, played in the page, with notes tied to the minute =====
   watch/w<ytId> holds the video. Its notes are one ordinary note, notes/nw<ytId>: search, #tags, [[links]] and Obsidian work on them as on any note.
   The player is YouTube's frame from the address without cookies, spoken to with messages: none of YouTube's script runs in this page.
   Functions and vars, no const at the top: the first draw can come before this file has run. */
var watchList=[],wvId="",wvList="",wvAdd="",wvErr="",wvTime=0,wvDur=0,wvText="",wvBase="",wvT=0,wvPosAt=0,wvPosSaved=0,wvStarted=false,wvHi=0;
var WV_HOST="https://www.youtube-nocookie.com",WV_YT=/^[\w-]{11}$/;
const wvCol=()=>db.collection("watch");
const wvVideo=()=>watchList.find(v=>v.id===wvId);
/* a row that is not a video of ours is not drawn: its id goes into addresses */
function watchCame(snap){
  const list=snap.docs.map(d=>({id:d.id,...d.data()})).filter(v=>WV_YT.test(v.ytId||""));
  /* removed on another device while it was open: the words still go to its note */
  if(wvId&&!list.some(v=>v.id===wvId))wvSave();
  watchList=list;
  if(view!=="watch")return;
  /* its place is stored while it plays: only what changed is written. A redraw would move the page and the cursor */
  if(wvVideo()&&document.querySelector("#wv-root"))wvPlayerPage($("#view"),wvVideo());else render()}
function watchFail(){if(arrived.watch)return;arrived.watch="bad";if(view==="watch")render()}
/* false while a store is still reading: what is not loaded may well exist */
const wvLoaded=c=>{const f=db.files&&db.files[c];return f?!!f.loaded:true};

/* ---------- addresses and times */
function wvSecs(t){
  const m=/^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s?)?$/.exec(t||"");
  return m?(+m[1]||0)*3600+(+m[2]||0)*60+(+m[3]||0):0}
function wvParse(word){
  let u;try{u=new URL(word)}catch(_){return null}
  if(u.protocol!=="https:"&&u.protocol!=="http:")return null;
  const host=u.hostname.replace(/^(www|m|music)\./,""),parts=u.pathname.split("/");
  let id="";
  if(host==="youtu.be")id=parts[1];
  else if(host==="youtube.com"||host==="youtube-nocookie.com")id=parts[1]==="watch"?u.searchParams.get("v"):["shorts","live","embed"].includes(parts[1])?parts[2]:"";
  return WV_YT.test(id||"")?{ytId:id,at:wvSecs(u.searchParams.get("t")||u.searchParams.get("start"))}:null}
function wvClock(s){
  s=Math.max(0,Math.floor(s||0));
  const h=Math.floor(s/3600),m=Math.floor(s%3600/60),c=String(s%60).padStart(2,"0");
  return h?`${h}:${String(m).padStart(2,"0")}:${c}`:`${m}:${c}`}

/* ---------- adding, finishing, removing */
async function wvAddLinks(){
  const words=wvAdd.split(/\s+/).filter(Boolean),found=new Map();
  let bad=0;
  for(const w of words){const p=wvParse(w);if(p)found.set(p.ytId,found.get(p.ytId)||p);else bad++}
  if(!found.size){wvErr="لم يتم العثور على رابط YouTube. الصق رابط الفيديو كاملًا.";render();return}
  if(!wvLoaded("watch")){toast("جارٍ التحميل…");return}
  wvAdd="";
  /* a redraw keeps the words of the box that has the cursor */
  const box=document.querySelector("#wv-url");if(box)box.value="";
  wvErr=bad?`لم تتم إضافة ${bad}: ليست روابط YouTube.`:"";
  const fresh=[...found.values()].filter(p=>!watchList.some(v=>v.ytId===p.ytId));
  if(!fresh.length)toast("الفيديو موجود في القائمة");
  render();
  let i=0;
  for(const p of fresh){
    const id="w"+p.ytId,row={ytId:p.ytId,title:"",channel:"",list:wvList,done:false,pos:p.at,dur:0,addedAt:Date.now()-i++,openedAt:0};
    try{const r=wvCol().doc(id);await (r.create||r.set)(row)}catch(_){toast("تعذّر الحفظ. أعد المحاولة.");wvAdd=words.join(" ");render();return}
    wvName(id,p.ytId)}}
async function wvName(id,ytId){
  try{
    const r=await fetch("https://www.youtube.com/oembed?format=json&url="+encodeURIComponent("https://www.youtube.com/watch?v="+ytId),{signal:inTime(15000)});
    const j=await r.json();
    await wvCol().doc(id).update({title:String(j.title||"").slice(0,200),channel:String(j.author_name||"").slice(0,100)});
  }catch(_){}}   // no title: the card says so, and the next opening asks again
const wvTitle=v=>v.title||"فيديو بدون عنوان";
async function wvSetDone(){
  const v=wvVideo();if(!v)return;
  const done=!v.done;
  try{await wvCol().doc(v.id).update({done})}catch(_){toast("تعذّر الحفظ. أعد المحاولة.");return}
  if(done){wvClose();toast("تم الإنهاء",()=>wvCol().doc(v.id).update({done:false}))}else render()}
async function wvRemove(id){
  const v=watchList.find(x=>x.id===id);if(!v)return;
  const {id:_,...row}=v;
  try{await wvCol().doc(id).delete()}catch(_e){toast("تعذّر الحذف. أعد المحاولة.");return}
  toast("تم حذف الفيديو، وملاحظاته باقية في الملاحظات",()=>{const r=wvCol().doc(id);return (r.create||r.set)(row)})}

/* ---------- the page */
function wvOpen(id){
  const v=watchList.find(x=>x.id===id);if(!v)return;
  wvId=id;wvTime=v.pos||0;wvDur=v.dur||0;wvPosSaved=wvTime;wvPosAt=Date.now();wvText=wvBase="";wvStarted=false;
  render();
  wvCol().doc(id).update({openedAt:Date.now()}).catch(()=>{});
  if(!v.title)wvName(id,v.ytId);
  scrollTo(0,0)}
function wvClose(){wvLeave();wvId="";render()}
/* what must be kept when the video is left, by any way: the words and the place */
function wvLeave(){wvSave();wvKeepPos(true)}
function watchDraw(v){
  const video=wvVideo();
  if(wvId&&video){wvPlayerPage(v,video);return}
  wvId="";
  const wait=weekWait("watch");
  const lists=[...new Set(watchList.map(x=>x.list).filter(Boolean))].sort();
  if(wvList&&!lists.includes(wvList))wvList="";
  const shown=watchList.filter(x=>!wvList||x.list===wvList);
  const by=k=>(a,b)=>(b[k]||0)-(a[k]||0);
  const shelf=(key,name,l)=>l.length?`<section class="section" data-wv-shelf="${esc(key)}"><h2>${name}<small>${l.length}</small></h2>
    <div class="wv-grid">${l.map(wvCard).join("")}</div></section>`:"";
  const body=wait||shelf("now","أتابعها الآن",shown.filter(x=>!x.done&&x.openedAt).sort(by("openedAt")))
    +shelf("new","لم أبدأها",shown.filter(x=>!x.done&&!x.openedAt).sort(by("addedAt")))
    +shelf("done","انتهيت منها",shown.filter(x=>x.done).sort(by("openedAt")))
    ||`<div class="empty wv-empty">لا توجد فيديوهات بعد. الصق رابط فيديو من YouTube في الخانة أعلاه.</div>`;
  v.innerHTML=`<div class="wv"><form class="wv-add" id="wv-add" autocomplete="off">
      <input id="wv-url" dir="auto" inputmode="url" value="${esc(wvAdd)}" placeholder="رابط فيديو أو عدة روابط" aria-label="روابط الفيديو">
      <button type="submit" class="btn primary">إضافة</button></form>
    <p class="wv-err" role="alert" ${wvErr?"":"hidden"}>${esc(wvErr)}</p>
    ${lists.length?`<div class="chips" role="group" aria-label="القوائم">${["",...lists].map(l=>
      `<button type="button" class="chip" data-wv-list="${esc(l)}" aria-pressed="${l===wvList}">${esc(l||"الكل")}</button>`).join("")}</div>`:""}
    ${body}</div>`}
function wvCard(x){
  const part=x.dur&&x.pos?Math.min(100,Math.round(x.pos/x.dur*100)):0;
  const has=notes.some(n=>n.id==="n"+x.id&&(n.text||"").trim());
  return `<article class="wv-card"><button type="button" class="wv-go" data-wv-open="${esc(x.id)}">
      <span class="wv-th"><img src="https://i.ytimg.com/vi/${esc(x.ytId)}/mqdefault.jpg" alt="" loading="lazy">${part?`<i style="width:${part}%"></i>`:""}</span>
      <b dir="auto">${esc(wvTitle(x))}</b></button>
    <div class="wv-meta"><small dir="auto">${esc([x.list,x.channel,has?"فيها ملاحظات":""].filter(Boolean).join(" · "))}</small>
      <button type="button" class="h-link" data-wv-del="${esc(x.id)}" aria-label="حذف: ${esc(wvTitle(x))}">حذف</button></div></article>`}
/* drawn once for a video: a redraw must not restart the player or take the cursor out of the notes */
function wvPlayerPage(v,video){
  let root=v.querySelector("#wv-root");
  if(!root||root.dataset.v!==video.id){
    const src=`${WV_HOST}/embed/${video.ytId}?enablejsapi=1&playsinline=1&rel=0&start=${Math.floor(wvTime)}&origin=${encodeURIComponent(location.origin)}`;
    v.innerHTML=`<div class="wv wv-one" id="wv-root" data-v="${esc(video.id)}">
      <button type="button" class="h-link" data-wv-back="1">رجوع إلى القائمة</button>
      <div class="wv-cols"><div class="wv-side">
        <div class="wv-player"><iframe class="wv-frame" src="${esc(src)}" title="مشغّل الفيديو" referrerpolicy="strict-origin-when-cross-origin"
          sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox allow-presentation"
          allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>
        <h2 class="wv-title" dir="auto"></h2>
        <div class="wv-meta"><a class="h-link" target="_blank" rel="noopener" href="https://youtu.be/${esc(video.ytId)}">الفتح في YouTube</a>
          <button type="button" class="btn" data-wv-done="1"></button></div>
        <label class="wv-list">القائمة<input id="wv-listname" list="wv-lists" maxlength="40" dir="auto"></label><datalist id="wv-lists"></datalist>
      </div><div class="wv-notes">
        <div class="wv-bar"><button type="button" class="btn" data-wv-stamp="1">إضافة الدقيقة</button>
          <span class="wv-hint">أو اضغط سهمًا يمينًا أو يسارًا على سطر فارغ</span></div>
        <div class="wv-box"></div>
        <p class="wv-drop">اسحب صورة وأفلتها على الملاحظات<span class="wv-touch"> أو <label>اختيار من الهاتف<input type="file" id="wv-file" accept="image/*" hidden></label></span></p>
      </div></div></div>`;
    root=v.querySelector("#wv-root");
    /* a new player: until it plays it says 0, which is not the place */
    wvStarted=false;
    root.querySelector("iframe").addEventListener("load",wvHello)}
  root.querySelector(".wv-title").textContent=wvTitle(video);
  root.querySelector("[data-wv-done]").textContent=video.done?"الإرجاع إلى القائمة":"تم الإنهاء";
  root.querySelector("#wv-lists").innerHTML=[...new Set(watchList.map(x=>x.list).filter(Boolean))].map(l=>`<option value="${esc(l)}"></option>`).join("");
  const name=root.querySelector("#wv-listname");if(focusEl()!==name)name.value=video.list||"";
  wvBox(video)}
/* the notes' box appears when the notes are here: an empty box over a note that is still on its way would be written over it */
function wvBox(video){
  const at=document.querySelector("#view .wv-box");if(!at||!video.id)return;
  const n=notes.find(x=>x.id==="n"+video.id);
  /* a note that was turned into a list has no text: words typed here would not be seen there */
  if(n&&n.items){at.innerHTML=`<div class="empty">ملاحظة هذا الفيديو أصبحت قائمة. <button type="button" class="btn" data-wv-note="${esc(n.id)}">فتح الملاحظة</button></div>`;return}
  if(at.querySelector("#w-text")){wvSync();return}
  if(!wvLoaded("notes")){at.innerHTML=weekWait("notes")||`<div class="empty">جارٍ التحميل…</div>`;return}
  wvText=wvBase=(n&&n.text)||"";
  at.innerHTML=`<textarea id="w-text" data-v="${esc(video.id)}" maxlength="20000" placeholder="فكرة خطرت لك؟ اكتبها هنا" aria-label="ملاحظات الفيديو">${esc(wvText)}</textarea>`;
  mdMount()}
/* words from another device, when nothing typed here is waiting */
function wvSync(){
  const ta=document.querySelector("#w-text");if(!ta||ta.dataset.v!==wvId||wvText!==wvBase||focusEl()===ta)return;
  const n=notes.find(x=>x.id==="n"+wvId),text=(n&&n.text)||"";
  if(n&&text!==wvBase){wvText=wvBase=text;ta.value=text}}

/* ---------- the notes: plain words. An arrow on an empty line, or the button, writes the video's minute there */
const wvLink=()=>{const v=wvVideo(),s=Math.floor(wvTime);return `[${wvClock(s)}](https://youtu.be/${v.ytId}?t=${s})`};
/* the line the cursor is in, when it is empty or only a list's point */
function wvEmptyLine(ta){
  const v=ta.value,a=ta.selectionStart;if(a!==ta.selectionEnd)return null;
  const from=a?v.lastIndexOf("\n",a-1)+1:0,eol=v.indexOf("\n",a),line=v.slice(from,eol<0?v.length:eol);
  return /^(- ?)?$/.test(line)?{from,to:from+line.length}:null}
function wvStampAt(ta,at){
  if(!wvVideo())return;
  const add=(at.under?"\n":"")+"- "+wvLink()+" ";
  if(ta.value.length-(at.to-at.from)+add.length>(ta.maxLength>0?ta.maxLength:20000)){toast("الملاحظة طويلة جدًا، لا تتسع للدقيقة");return}
  mdInsert(ta,at.from,at.to,add,at.from+add.length)}
function wvStampButton(){
  const ta=document.querySelector("#w-text");if(!ta||ta.readOnly)return;
  ta.focus();
  let at=wvEmptyLine(ta);
  if(!at){const v=ta.value,eol=v.indexOf("\n",ta.selectionStart),end=eol<0?v.length:eol;at={from:end,to:end,under:true}}
  wvStampAt(ta,at)}
addEventListener("keydown",e=>{
  if(e.key!=="ArrowLeft"&&e.key!=="ArrowRight"||e.shiftKey||e.ctrlKey||e.metaKey||e.altKey||e.isComposing)return;
  const box=e.target.closest&&e.target.closest("#view .wv-box");if(!box||e.target.closest(".md-bar"))return;
  const ta=box.querySelector("#w-text"),at=ta&&!ta.readOnly&&wvEmptyLine(ta);if(!at)return;
  e.preventDefault();e.stopPropagation();wvStampAt(ta,at)},true);
function wvTyped(ta){
  if(ta.dataset.v!==wvId||!wvVideo())return;
  wvText=ta.value;
  /* as long as the notes window waits: in the GitHub store each save is a commit. Leaving saves at once */
  clearTimeout(wvT);wvT=setTimeout(wvSave,5000)}
function wvSave(){
  clearTimeout(wvT);wvT=0;
  const v=wvVideo();if(!v||wvText===wvBase)return;
  const id="n"+v.id,n=notes.find(x=>x.id===id),was=n?wvBase:"",text=wvText;
  const empty={title:wvTitle(v),text:"",color:"",pinned:false,area:"",labels:[],order:-Date.now(),review:false,resolved:false,by:"malek",d:today(),createdAt:Date.now()};
  const before=wvBase;wvBase=text;
  /* a patch: it makes the note when there is none, and keeps the lines another device added */
  const sent=db.collection("notes").doc(id).patch({text,editedAt:Date.now()},{text:{was}},empty);
  Promise.resolve(sent).catch(()=>{if(wvBase===text)wvBase=before;toast("تعذّر حفظ الملاحظة. أعد المحاولة.")})}

/* ---------- the player */
const wvFrame=()=>document.querySelector("#view iframe.wv-frame");
function wvSay(msg){const f=wvFrame();if(f&&f.contentWindow)f.contentWindow.postMessage(JSON.stringify(msg),WV_HOST)}
/* asked again until the player answers: one message can arrive before it listens */
function wvHello(){
  clearInterval(wvHi);let left=40;
  const ask=()=>{wvSay({event:"listening",id:1,channel:"widget"});if(--left<1)clearInterval(wvHi)};
  ask();wvHi=setInterval(ask,500)}
const wvNow=()=>wvTime;
function wvSeek(s){
  wvTime=s;wvStarted=true;
  wvSay({event:"command",func:"seekTo",args:[s,true]});wvSay({event:"command",func:"playVideo",args:[]})}
/* every 30 seconds of watching and when it is left: in the GitHub store each save is a commit */
function wvKeepPos(now){
  const v=wvVideo();if(!v||Math.abs(wvTime-wvPosSaved)<5||!now&&Date.now()-wvPosAt<30000)return;
  wvPosSaved=wvTime;wvPosAt=Date.now();
  wvCol().doc(v.id).update({pos:Math.floor(wvTime),dur:Math.floor(wvDur)}).catch(()=>{})}
/* what the player says about itself. Before it plays it may say 0, which is not the place */
function wvHeard(i){
  if(i.playerState===1)wvStarted=true;
  if(Number.isFinite(i.duration)&&i.duration>0)wvDur=i.duration;
  if(!wvStarted)return;
  if(Number.isFinite(i.currentTime))wvTime=i.currentTime;
  /* watched to the end: next time it starts over */
  if(i.playerState===0){const v=wvVideo();if(v&&wvPosSaved!==wvTime){wvPosSaved=wvTime;wvCol().doc(v.id).update({pos:0,dur:Math.floor(wvDur)}).catch(()=>{})}return}
  wvKeepPos(i.playerState===2)}
addEventListener("message",e=>{
  const f=wvFrame();if(e.origin!==WV_HOST||!f||e.source!==f.contentWindow)return;
  clearInterval(wvHi);
  let m;try{m=JSON.parse(e.data)}catch(_){return}
  if(m&&m.info&&typeof m.info==="object")wvHeard(m.info)});

/* ---------- presses and typing */
/* a minute in the notes of the open video goes there; before the editor opens it as a link */
function wvMinute(e){
  const a=e.target.closest&&e.target.closest("#wv-root [data-href]"),v=wvVideo();if(!a||!v)return;
  const p=wvParse(a.dataset.href);if(!p||p.ytId!==v.ytId)return;
  e.preventDefault();e.stopPropagation();
  if(e.type==="click")wvSeek(p.at)}
/* the same for the keyboard's way to a link (47_md_editor.js): true when it was a minute of the open video */
function wvGo(el,href){
  const p=el.closest("#wv-root")&&wvParse(href),v=wvVideo();if(!p||!v||p.ytId!==v.ytId)return false;
  wvSeek(p.at);return true}
addEventListener("mousedown",wvMinute,true);
document.addEventListener("mousedown",e=>{if(e.target.closest("[data-wv-stamp]"))e.preventDefault()});
addEventListener("click",wvMinute,true);
document.addEventListener("click",e=>{
  const b=e.target.closest("[data-wv-open],[data-wv-del],[data-wv-back],[data-wv-done],[data-wv-list],[data-wv-stamp],[data-wv-note]");if(!b)return;
  if(b.dataset.wvOpen)wvOpen(b.dataset.wvOpen);
  else if(b.dataset.wvDel)wvRemove(b.dataset.wvDel);
  else if(b.dataset.wvBack)wvClose();
  else if(b.dataset.wvDone)wvSetDone();
  else if(b.dataset.wvStamp)wvStampButton();
  else if(b.dataset.wvNote)kOpen(b.dataset.wvNote);
  else{wvList=b.dataset.wvList;render()}});
document.addEventListener("submit",e=>{if(e.target.id!=="wv-add")return;e.preventDefault();wvAddLinks()});
document.addEventListener("input",e=>{
  if(e.target.id==="wv-url"){wvAdd=e.target.value;if(wvErr){wvErr="";const p=document.querySelector(".wv-err");if(p)p.hidden=true}}
  else if(e.target.id==="w-text")wvTyped(e.target)});
document.addEventListener("change",async e=>{
  if(e.target.id!=="wv-listname")return;
  const v=wvVideo();if(v)try{await wvCol().doc(v.id).update({list:e.target.value.trim().slice(0,40)})}catch(_){toast("تعذّر الحفظ. أعد المحاولة.")}});
