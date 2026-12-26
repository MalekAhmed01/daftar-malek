/* ===== the watch page: YouTube videos kept here, played in the page, with notes tied to the minute =====
   watch/w<ytId> holds the video. Its notes are one ordinary note, notes/nw<ytId>: search, #tags, [[links]] and Obsidian work on them as on any note.
   The player is YouTube's frame from the address without cookies, spoken to with messages: none of YouTube's script runs in this page.
   Functions and vars, no const at the top: the first draw can come before this file has run. */
var watchList=[],watchTie=true,wvId="",wvList="",wvAdd="",wvErr="",wvTime=0,wvDur=0,wvText="",wvBase="",wvT=0,wvPosAt=0,wvPosSaved=0;
var WV_HOST="https://www.youtube-nocookie.com",WV_YT=/^[\w-]{11}$/;
const wvCol=()=>db.collection("watch");
const wvVideo=()=>watchList.find(v=>v.id===wvId);
/* a row that is not a video of ours is not drawn: its id goes into addresses */
function watchCame(snap){
  const list=snap.docs.map(d=>({id:d.id,...d.data()})).filter(v=>WV_YT.test(v.ytId||""));
  /* removed on another device while it was open: the words still go to its note */
  if(wvId&&!list.some(v=>v.id===wvId))wvSave();
  watchList=list;
  if(view==="watch")render()}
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
  wvAdd="";wvErr=bad?`لم تتم إضافة ${bad}: ليست روابط YouTube.`:"";
  const fresh=[...found.values()].filter(p=>!watchList.some(v=>v.ytId===p.ytId));
  if(!fresh.length)toast("الفيديو موجود في القائمة");
  render();
  let i=0;
  for(const p of fresh){
    const id="w"+p.ytId,row={ytId:p.ytId,title:"",channel:"",list:wvList,done:false,pos:p.at,dur:0,addedAt:Date.now()-i++,openedAt:0};
    try{await wvCol().doc(id).create(row)}catch(_){toast("تعذّر الحفظ. أعد المحاولة.");wvAdd=words.join(" ");render();return}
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
  toast("تم حذف الفيديو، وملاحظاته باقية في الملاحظات",()=>wvCol().doc(id).create(row))}

/* ---------- the page */
function wvOpen(id){
  const v=watchList.find(x=>x.id===id);if(!v)return;
  wvId=id;wvTime=v.pos||0;wvDur=v.dur||0;wvPosSaved=wvTime;wvPosAt=Date.now();wvText=wvBase="";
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
  const shelf=(key,name,l)=>l.length?`<section class="section" data-wv-shelf="${key}"><h2>${name}<small>${l.length}</small></h2>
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
        <label class="wv-tie"><input type="checkbox" id="wv-tie"> ربط كل سطر جديد بدقيقة الفيديو</label>
        <div class="wv-box"></div>
        <p class="wv-drop">اسحب صورة وأفلتها على الملاحظات<span class="wv-touch"> أو <label>اختيار من الهاتف<input type="file" id="wv-file" accept="image/*" hidden></label></span></p>
      </div></div></div>`;
    root=v.querySelector("#wv-root");
    root.querySelector("iframe").addEventListener("load",wvHello)}
  root.querySelector(".wv-title").textContent=wvTitle(video);
  root.querySelector("[data-wv-done]").textContent=video.done?"الإرجاع إلى القائمة":"تم الإنهاء";
  root.querySelector("#wv-tie").checked=watchTie;
  root.querySelector("#wv-lists").innerHTML=[...new Set(watchList.map(x=>x.list).filter(Boolean))].map(l=>`<option value="${esc(l)}"></option>`).join("");
  const name=root.querySelector("#wv-listname");if(focusEl()!==name)name.value=video.list||"";
  wvBox(video)}
/* the notes' box appears when the notes are here: an empty box over a note that is still on its way would be written over it */
function wvBox(video){
  const at=document.querySelector("#view .wv-box");if(!at)return;
  if(at.querySelector("#w-text")){wvSync();return}
  if(!wvLoaded("notes")){at.innerHTML=`<div class="empty">جارٍ التحميل…</div>`;return}
  const n=notes.find(x=>x.id==="n"+video.id);
  wvText=wvBase=(n&&n.text)||"";
  at.innerHTML=`<textarea id="w-text" data-v="${esc(video.id)}" maxlength="20000" placeholder="فكرة خطرت لك؟ اكتبها هنا" aria-label="ملاحظات الفيديو">${esc(wvText)}</textarea>`;
  mdMount()}
/* words from another device, when nothing typed here is waiting */
function wvSync(){
  const ta=document.querySelector("#w-text");if(!ta||ta.dataset.v!==wvId||wvText!==wvBase||focusEl()===ta)return;
  const n=notes.find(x=>x.id==="n"+wvId),text=(n&&n.text)||"";
  if(n&&text!==wvBase){wvText=wvBase=text;ta.value=text}}

/* ---------- the notes */
/* the first letters on an empty line, or after its point, bring the minute with them. Null when there is nothing to add */
function wvStamp(prev,next,link){
  let a=0;while(a<prev.length&&a<next.length&&prev[a]===next[a])a++;
  let z=0;while(z<prev.length-a&&z<next.length-a&&prev[prev.length-1-z]===next[next.length-1-z])z++;
  const put=next.slice(a,next.length-z);
  if(prev.length-z!==a||!put.trim()||/^[\s#>\-*+\[!`|=]/.test(put))return null;
  const from=next.lastIndexOf("\n",a-1)+1,head=next.slice(from,a),rest=prev.slice(a).split("\n")[0];
  if(!/^(- )?$/.test(head)||rest.trim())return null;
  const add=(head?"":"- ")+link+" ";
  return {value:next.slice(0,a)+add+next.slice(a),caret:a+add.length+put.length}}
const wvLink=()=>{const v=wvVideo(),s=Math.floor(wvTime);return `[${wvClock(s)}](https://youtu.be/${v.ytId}?t=${s})`};
function wvTyped(ta){
  if(ta.dataset.v!==wvId||!wvVideo())return;
  let value=ta.value;
  const stamp=watchTie&&!mdIme?wvStamp(wvText,value,wvLink()):null;
  if(stamp){value=stamp.value;wvText=value;ta.value=value;ta.setSelectionRange(stamp.caret,stamp.caret)}
  wvText=value;
  clearTimeout(wvT);wvT=setTimeout(wvSave,800)}
function wvSave(){
  clearTimeout(wvT);wvT=0;
  const v=wvVideo();if(!v||wvText===wvBase)return;
  const id="n"+v.id,n=notes.find(x=>x.id===id),was=n?wvBase:"",text=wvText;
  const empty={title:wvTitle(v),text:"",color:"",pinned:false,area:"",labels:[],order:-Date.now(),review:false,resolved:false,by:"malek",d:today(),createdAt:Date.now()};
  const before=wvBase;wvBase=text;
  /* a patch: it makes the note when there is none, and keeps the lines another device added */
  const sent=db.collection("notes").doc(id).patch({text},{text:{was}},empty);
  Promise.resolve(sent).catch(()=>{if(wvBase===text)wvBase=before;toast("تعذّر حفظ الملاحظة. أعد المحاولة.")})}

/* ---------- the player */
const wvFrame=()=>document.querySelector("#view iframe.wv-frame");
function wvSay(msg){const f=wvFrame();if(f&&f.contentWindow)f.contentWindow.postMessage(JSON.stringify(msg),WV_HOST)}
function wvHello(){wvSay({event:"listening",id:1,channel:"widget"})}
const wvNow=()=>wvTime;
function wvSeek(s){
  wvTime=s;
  wvSay({event:"command",func:"seekTo",args:[s,true]});wvSay({event:"command",func:"playVideo",args:[]})}
/* every 30 seconds of watching and when it is left: in the GitHub store each save is a commit */
function wvKeepPos(now){
  const v=wvVideo();if(!v||Math.abs(wvTime-wvPosSaved)<5||!now&&Date.now()-wvPosAt<30000)return;
  wvPosSaved=wvTime;wvPosAt=Date.now();
  wvCol().doc(v.id).update({pos:Math.floor(wvTime),dur:Math.floor(wvDur)}).catch(()=>{})}
addEventListener("message",e=>{
  const f=wvFrame();if(e.origin!==WV_HOST||!f||e.source!==f.contentWindow)return;
  let m;try{m=JSON.parse(e.data)}catch(_){return}
  const i=m&&m.info;if(!i||typeof i!=="object")return;
  if(Number.isFinite(i.currentTime))wvTime=i.currentTime;
  if(Number.isFinite(i.duration)&&i.duration>0)wvDur=i.duration;
  wvKeepPos(i.playerState===2||i.playerState===0)});

/* ---------- presses and typing */
/* a minute in the notes of the open video goes there; before the editor opens it as a link */
function wvMinute(e){
  const a=e.target.closest&&e.target.closest("#wv-root [data-href]"),v=wvVideo();if(!a||!v)return;
  const p=wvParse(a.dataset.href);if(!p||p.ytId!==v.ytId)return;
  e.preventDefault();e.stopPropagation();
  if(e.type==="click")wvSeek(p.at)}
addEventListener("mousedown",wvMinute,true);
addEventListener("click",wvMinute,true);
document.addEventListener("click",e=>{
  const b=e.target.closest("[data-wv-open],[data-wv-del],[data-wv-back],[data-wv-done],[data-wv-list]");if(!b)return;
  if(b.dataset.wvOpen)wvOpen(b.dataset.wvOpen);
  else if(b.dataset.wvDel)wvRemove(b.dataset.wvDel);
  else if(b.dataset.wvBack)wvClose();
  else if(b.dataset.wvDone)wvSetDone();
  else{wvList=b.dataset.wvList;render()}});
document.addEventListener("submit",e=>{if(e.target.id!=="wv-add")return;e.preventDefault();wvAddLinks()});
document.addEventListener("input",e=>{
  if(e.target.id==="wv-url"){wvAdd=e.target.value;if(wvErr){wvErr="";const p=document.querySelector(".wv-err");if(p)p.hidden=true}}
  else if(e.target.id==="w-text")wvTyped(e.target)});
/* a word that was composed (a phone's keyboard) gets its minute when it is finished */
document.addEventListener("compositionend",e=>{const ta=document.querySelector("#w-text");if(ta&&ta.closest(".wv-box").contains(e.target))setTimeout(()=>{
  const value=ta.value,was=wvBase;if(wvText===value&&watchTie){const s=wvStamp(was,value,wvLink());if(s){wvText=s.value;ta.value=s.value;ta.setSelectionRange(s.caret,s.caret)}}},80)});
document.addEventListener("change",async e=>{
  if(e.target.id==="wv-tie"){watchTie=e.target.checked;try{await db.doc("config/watch").update({tie:watchTie})}catch(_){toast("تعذّر الحفظ. أعد المحاولة.")}}
  else if(e.target.id==="wv-listname"){const v=wvVideo();if(v)try{await wvCol().doc(v.id).update({list:e.target.value.trim().slice(0,40)})}catch(_){toast("تعذّر الحفظ. أعد المحاولة.")}}});

/* ---------- pictures in any note: dropped or pasted on a writing box, kept as a file, written as ![](file:files/pics/<name>.jpg) */
var PIC_RE=/^file:(files\/pics\/[a-z0-9]+\.jpg)$/,picUrls=new Map();
function picUrl(path){
  if(!picUrls.has(path))picUrls.set(path,blobGet(path,"image/jpeg").then(b=>URL.createObjectURL(b)).catch(e=>{picUrls.delete(path);throw e}));
  return picUrls.get(path)}
function picFill(img){picUrl(img.dataset.pic).then(u=>{img.src=u}).catch(()=>{img.alt="تعذّر عرض الصورة"})}
/* the longest side 1600 at most: a screenshot stays readable and takes little room */
async function picShrink(file){
  const bmp=await createImageBitmap(file),k=Math.min(1,1600/Math.max(bmp.width,bmp.height)),c=document.createElement("canvas");
  c.width=Math.max(1,Math.round(bmp.width*k));c.height=Math.max(1,Math.round(bmp.height*k));
  const g=c.getContext("2d");g.fillStyle="#fff";g.fillRect(0,0,c.width,c.height);g.drawImage(bmp,0,0,c.width,c.height);
  return await new Promise((res,rej)=>c.toBlob(b=>b?res(b):rej(new Error("canvas")),"image/jpeg",0.85))}
const picKey=ta=>ta.id+"|"+(ta.id==="j-text"?ta.dataset.day:ta.id==="n-text"?"new":ta.id==="w-text"?ta.dataset.v:kmId);
/* the box under the pointer, or the one in the panel around it */
function picBox(t){
  if(!t||!t.closest)return null;
  const box=t.closest(".mdx-box");if(box)return box.mdBox.ta;
  if(t.matches("#j-text,#n-text,#km-text,#w-text"))return t;
  return t.closest(".wv-notes")?document.querySelector("#w-text"):null}
async function picAdd(ta,files){
  const pics=[...files].filter(f=>f.type.startsWith("image/"));
  if(!pics.length){toast("يمكن إضافة الصور فقط");return}
  const key=picKey(ta),id=ta.id;
  for(const f of pics){
    let path;
    toast("جارٍ رفع الصورة…");
    try{path="files/pics/"+sid()+sid()+".jpg";const blob=await picShrink(f);await blobPut(path,blob,"");picUrls.set(path,Promise.resolve(URL.createObjectURL(blob)))}
    catch(_){toast("تعذّر رفع الصورة. تحقق من الاتصال ثم أعد المحاولة.");return}
    /* the same box, on the same note: another one must not get it */
    const now=document.getElementById(id);
    if(!now||picKey(now)!==key){toast("لم تُضف الصورة: أُغلقت الملاحظة أثناء الرفع");return}
    picPut(now,path);toast("تمت إضافة الصورة")}}
/* on a line of its own, with the video's minute when that is switched on */
function picPut(ta,path){
  const v=ta.value,at=ta.selectionStart??v.length,eol=v.indexOf("\n",at),end=eol<0?v.length:eol;
  const from=v.lastIndexOf("\n",end-1)+1,line=v.slice(from,end),bare=/^(- )?$/.test(line);
  const tie=ta.id==="w-text"&&watchTie&&wvVideo()?"- "+wvLink()+" ":"";
  const put=(bare?"":"\n")+tie+`![](file:${path})`+"\n",a=bare?from:end;
  const value=v.slice(0,a)+put+v.slice(eol<0?v.length:end+1);
  if(value.length>(ta.maxLength>0?ta.maxLength:20000)){toast("الملاحظة طويلة جدًا، لا تتسع للصورة");return}
  /* told as typed before the box hears it, so no second minute is added */
  if(ta.id==="w-text")wvText=value;
  ta.value=value;ta.setSelectionRange(a+put.length,a+put.length);
  ta.dispatchEvent(new Event("input",{bubbles:true}))}
const picFiles=e=>e.dataTransfer&&[...e.dataTransfer.types].includes("Files");
const picOver=on=>document.querySelectorAll(".wv-notes").forEach(x=>x.classList.toggle("over",on));
for(const type of ["dragenter","dragover"])addEventListener(type,e=>{if(picFiles(e)&&picBox(e.target)){e.preventDefault();picOver(true)}},true);
addEventListener("dragleave",e=>{if(!picBox(e.relatedTarget))picOver(false)},true);
addEventListener("drop",e=>{
  picOver(false);if(!picFiles(e))return;
  const ta=picBox(e.target);if(!ta||ta.readOnly)return;
  e.preventDefault();e.stopPropagation();picAdd(ta,e.dataTransfer.files)},true);
addEventListener("paste",e=>{
  const ta=picBox(e.target),files=e.clipboardData?[...e.clipboardData.files].filter(f=>f.type.startsWith("image/")):[];
  if(!ta||ta.readOnly||!files.length||e.clipboardData.getData("text/plain"))return;
  e.preventDefault();e.stopPropagation();picAdd(ta,files)},true);
document.addEventListener("change",e=>{
  if(e.target.id!=="wv-file")return;
  const ta=document.querySelector("#w-text");if(ta&&e.target.files.length)picAdd(ta,[...e.target.files]);e.target.value=""});
/* pictures in the read view of a note or the journal are filled when they appear */
new MutationObserver(()=>document.querySelectorAll("img[data-pic]:not([src])").forEach(img=>{img.src="data:,";picFill(img)}))
  .observe(document.body,{childList:true,subtree:true});
