/* ===== the watch page: YouTube videos and playlists and Spotify links kept here, with notes, tied to the minute for YouTube =====
   watch/<id> holds one: a video (w<ytId>, no kind), a YouTube playlist (l<list id>, kind "list") or a Spotify link (s_<type>_<id>, kind "spotify").
   Its notes are one ordinary note, notes/n<id>: search, #tags, [[links]] and Obsidian work on them as on any note.
   The player itself is in 52_player.js, the pages, their menus and their window in 53_watch_pages.js. The store can deliver the rows, and the first draw can come, before this file has run:
   the variables are in 00_watch_state.js, and everything here is a function declaration, not a const. */
/* a row that is one of the three kinds, with an address that is safe to put in the page */
function wvOk(v){const k=wvKind(v);if(v.vid&&!WV_YT.test(v.vid))return false;return k==="video"?WV_YT.test(v.ytId||""):k==="list"?WV_LIST.test(v.ref||""):k==="spotify"&&WV_SP.test(v.ref||"")}
function wvCol(){return db.collection("watch")}
function wvVideo(){return watchList.find(v=>v.id===wvId)}
/* a row that is not of ours is not drawn: its address goes into the page */
function watchCame(snap){
  const all=snap.docs.map(d=>({id:d.id,...d.data()})),list=all.filter(wvOk);
  wvLists=all.filter(wvListOk).sort((a,b)=>(a.order||0)-(b.order||0)||(a.id<b.id?-1:1));
  /* removed on another device while it was open: the words still go to its note */
  if(wvId&&!list.some(v=>v.id===wvId))wvSave();
  watchList=list;
  if(wvPid&&!list.some(v=>v.id===wvPid))wvStop(false);else{wvNewer();wvPlace()}
  if(wvKeptOpen)setTimeout(wvResume);   // later: a store can deliver while the script is still running
  if(view!=="watch")return;
  /* its place is stored while it plays: only what changed is written. A redraw would move the page and the cursor */
  if(wvVideo()&&document.querySelector("#wv-root")){wvPlayerPage($("#view"),wvVideo());routeTitle()}else render()}
function watchFail(){if(arrived.watch)return;arrived.watch="bad";if(view==="watch")render()}
/* false while a store is still reading: what is not loaded may well exist */
function wvLoaded(c){const f=db.files&&db.files[c];return f?!!f.loaded:true}

/* ---------- addresses and times */
function wvSecs(t){
  const m=/^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s?)?$/.exec(t||"");
  return m?(+m[1]||0)*3600+(+m[2]||0)*60+(+m[3]||0):0}
/* one pasted word: what it is, or null */
function wvParse(word){
  let u;try{u=new URL(word)}catch(_){return null}
  if(u.protocol!=="https:"&&u.protocol!=="http:")return null;
  const parts=u.pathname.split("/");
  if(u.hostname==="open.spotify.com"){
    const p=parts.filter(Boolean);if(/^(intl-[a-z-]+|embed)$/i.test(p[0]||""))p.shift();
    const ref=p[0]+"/"+p[1];
    return WV_SP.test(ref)?{kind:"spotify",id:"s_"+p[0]+"_"+p[1],ref,at:0}:null}
  const host=u.hostname.replace(/^(www|m|music)\./,"");
  const yt=host==="youtube.com"||host==="youtube-nocookie.com";
  const list=WV_LIST.test(u.searchParams.get("list")||"")?u.searchParams.get("list"):"";
  if(yt&&(parts[1]==="playlist"||parts[1]==="embed"&&(!parts[2]||parts[2]==="videoseries")))return list?{kind:"list",id:"l"+list,ref:list,at:0}:null;
  if(yt&&list&&parts[1]==="watch"&&!u.searchParams.get("v"))return {kind:"list",id:"l"+list,ref:list,at:0};
  let id="";
  if(host==="youtu.be")id=parts[1];
  else if(yt)id=parts[1]==="watch"?u.searchParams.get("v"):["shorts","live","embed"].includes(parts[1])?parts[2]:"";
  return WV_YT.test(id||"")?{kind:"video",id:"w"+id,ytId:id,list,at:wvSecs(u.searchParams.get("t")||u.searchParams.get("start"))}:null}
/* why a word was refused, when there is more to say than «not a link of ours» */
function wvWhy(word){
  let u;try{u=new URL(word)}catch(_){return ""}
  if(u.hostname==="spotify.link")return "افتح رابط Spotify القصير، ثم انسخ العنوان الكامل من المتصفح.";
  if(/(^|\.)youtube\.com$/.test(u.hostname)&&u.searchParams.get("list"))return "هذه القائمة خاصة أو تلقائية، ولا يمكن تشغيلها هنا.";
  return ""}
function wvClock(s){
  s=Math.max(0,Math.floor(s||0));
  const h=Math.floor(s/3600),m=Math.floor(s%3600/60),c=String(s%60).padStart(2,"0");
  return h?`${h}:${String(m).padStart(2,"0")}:${c}`:`${m}:${c}`}

/* ---------- adding, finishing, removing */
async function wvAddLinks(){
  const words=wvAdd.split(/\s+/).filter(Boolean),found=new Map();
  let bad=[],why="";
  for(const w of words){const p=wvParse(w);if(p)found.set(p.id,found.get(p.id)||{...p,word:w});else{bad.push(w);why=why||wvWhy(w)}}
  if(!found.size){wvSaid(why||"لم يتم العثور على رابط YouTube أو Spotify. الصق الرابط كاملًا.");return}
  if(!wvLoaded("watch")){toast("جارٍ التحميل…");return}
  const w=wvWin,list=wvAddList,to=list?` إلى «${clip(wvListName(list),30)}»`:"",there=[],fresh=[],failed=[];
  for(const p of found.values()){const v=watchList.find(x=>x.id===p.id);if(v)there.push(v);else fresh.push(p)}
  let i=0;const at=Date.now();   // one moment for all: each save takes time, and the order they were pasted in is kept
  for(const p of fresh){
    const row={ytId:p.ytId||"",title:"",channel:"",list,done:false,pos:p.at,dur:0,addedAt:at-i++,openedAt:0};
    if(p.kind!=="video"){row.kind=p.kind;row.ref=p.ref}
    try{const r=wvCol().doc(p.id);await (r.create||r.set)(row);wvName(p.id,row)}catch(_){failed.push(p.word)}}
  /* what was not saved, or is not a link, stays in the box with the reason under it. What was typed there meanwhile stays too */
  const still=wvAdd===words.join(" ")||wvAdd.trim()===words.join(" ")?[]:wvAdd.split(/\s+/).filter(x=>x&&!words.includes(x));
  wvAdd=[...failed,...bad,...still].join(" ");
  if(wvWin===w&&(failed.length||bad.length)){document.querySelector("#wv-url").value=wvAdd;wvLook();
    wvSaid(failed.length?"تعذّر الحفظ. تحقق من الاتصال، ثم أعد المحاولة.":why||"ما بقي في الخانة ليس رابط YouTube أو Spotify، ولم تتم إضافته.")}
  else if(failed.length)toast("تعذّر حفظ الرابط. تجده في نافذة الإضافة.");
  else if(wvWin===w)wvShut();
  const added=fresh.length-failed.length,v=there[0];
  if(added){
    /* an address copied while a list plays names one video of it */
    if(fresh.some(p=>p.list)&&![...found.values()].some(p=>p.kind==="list"))toast("تمت إضافة الفيديو وحده. لإضافة القائمة كاملة، الصق رابط صفحة القائمة.");
    else toast("تمت الإضافة"+to+capHeld())}
  else if(v&&!failed.length){
    /* there already: it goes to the list that was chosen, or is said where it is */
    if(list&&wvListOf(v)!==list){
      const was=v.list||"";
      try{await wvCol().doc(v.id).update({list})}catch(_){toast("الرابط موجود بالفعل، وتعذّر نقله");return}
      toast("الرابط موجود بالفعل، وتم نقله"+to,()=>wvCol().doc(v.id).update({list:was}))}
    else toast(`الرابط موجود بالفعل في «${clip(wvListName(wvListOf(v)||"none"),30)}»`+(wvDoneIs(v)?"، ضمن ما انتهيت منه":""))}}
/* where it is on its own site */
function wvPage(v){const k=wvKind(v);return k==="spotify"?"https://open.spotify.com/"+v.ref:k==="list"?"https://www.youtube.com/playlist?list="+v.ref:"https://www.youtube.com/watch?v="+v.ytId}
/* the name (and, for a list or a Spotify link, the picture) as its own site gives it, or null. Asked once: the window that adds a link shows it first */
function wvAbout(id,row){
  const sp=wvKind(row)==="spotify";
  return wvSeen[id]=wvSeen[id]||(async()=>{
    try{
      const r=await fetch((sp?"https://open.spotify.com/oembed?url=":"https://www.youtube.com/oembed?format=json&url=")+encodeURIComponent(wvPage(row)),{signal:inTime(15000)});
      if(!r.ok)return null;   // a private Spotify playlist: it plays for its owner, but has no name here. Its menu can give it one
      const j=await r.json(),got={title:String(j.title||"").slice(0,200),channel:String(j.author_name||"").slice(0,100)},pic=String(j.thumbnail_url||"");
      if(sp&&WV_THUMB.test(pic))got.thumb=pic;
      const first=wvKind(row)==="list"&&/^https:\/\/i\.ytimg\.com\/vi\/([\w-]{11})\//.exec(pic);
      if(first)got.ytId=first[1];
      return got
    }catch(_){return null}
    finally{setTimeout(()=>{delete wvSeen[id]},60000)}})()}
async function wvName(id,row){
  const about=await wvAbout(id,row);if(!about)return;   // no title: the card says so, and the next opening asks again
  const got={...about},now=watchList.find(x=>x.id===id);if(now&&now.title)delete got.title;   // written by hand meanwhile
  try{await wvCol().doc(id).update(got)}catch(_){}}
function wvTitle(v){return v.title||{video:"فيديو بدون عنوان",list:"قائمة تشغيل",spotify:"من Spotify"}[wvKind(v)]}
/* false when it was not saved */
async function wvFlag(id,key){
  const v=watchList.find(x=>x.id===id);if(!v)return false;
  try{await wvCol().doc(id).update({[key]:!v[key]});return true}catch(_){toast("تعذّر الحفظ. أعد المحاولة.");return false}}
async function wvSetDone(id){
  const v=watchList.find(x=>x.id===id);if(!v)return;
  const done=!v.done;
  try{await wvCol().doc(id).update({done})}catch(_){toast("تعذّر الحفظ. أعد المحاولة.");return}
  if(!done)return;
  /* what is open may be another one by now */
  if(wvPid===id)wvStop();
  if(view==="watch"&&wvId===id)wvGoUp(v,true);
  toast("تم الإنهاء",()=>wvCol().doc(id).update({done:false}))}
async function wvRemove(id){
  if(wvPid===id)wvStop();   // first: the undo row below then has the place just saved
  const v=watchList.find(x=>x.id===id);if(!v)return;
  if(wvId===id)wvSave();
  const {id:_,...row}=v;
  try{await wvCol().doc(id).delete()}catch(_e){toast("تعذّر الحذف. أعد المحاولة.");return}
  if(view==="watch"&&wvId===id)wvGoUp(v,true);
  toast("تم الحذف، والملاحظات باقية في صفحة الملاحظات",()=>{const r=wvCol().doc(id);return (r.create||r.set)(row)})}

/* ---------- the page */
/* play: a press that asks for playing, not only for the page */
function wvOpen(id,play){
  const v=watchList.find(x=>x.id===id);if(!v)return;
  wvAuto=!!play&&wvPid!==id;
  /* on the full screen the next one takes the place of this one: one step back leaves it */
  wvGo("item/"+id+(wvFull?"/full":""),wvFull);
  if(play&&wvPid===id&&wvStarted)wvDo("playVideo");
  wvCol().doc(id).update({openedAt:Date.now()}).catch(()=>{});
  if(!v.title)wvName(id,v)}
/* what must be kept when the video is left, by any way: the words and the place */
function wvLeave(){wvSave();wvKeepPos(true);wvRemember()}
/* the notes' box appears when the notes are here: an empty box over a note that is still on its way would be written over it */
function wvBox(video){
  const at=document.querySelector("#view .wv-box");if(!at||!video.id)return;
  const n=notes.find(x=>x.id==="n"+video.id);
  /* a note that was turned into a list has no text: words typed here would not be seen there */
  if(n&&n.items){at.innerHTML=`<div class="empty">هذه الملاحظة أصبحت قائمة. <button type="button" class="btn" data-wv-note="${esc(n.id)}">فتح الملاحظة</button></div>`;return}
  if(at.querySelector("#w-text")){wvSync();return}
  if(!wvLoaded("notes")){at.innerHTML=weekWait("notes")||`<div class="empty">جارٍ التحميل…</div>`;return}
  wvText=wvBase=(n&&n.text)||"";
  if(wvLost[video.id]!==undefined)wvText=wvLost[video.id];
  at.innerHTML=`<textarea id="w-text" data-v="${esc(video.id)}" maxlength="20000" placeholder="فكرة خطرت لك؟ اكتبها هنا" aria-label="الملاحظات">${esc(wvText)}</textarea>`;
  mdMount()}
/* words from another device, when nothing typed here is waiting */
function wvSync(){
  const ta=document.querySelector("#w-text");if(!ta||ta.dataset.v!==wvId||wvText!==wvBase||focusEl()===ta)return;
  const n=notes.find(x=>x.id==="n"+wvId),text=(n&&n.text)||"";
  if(n&&text!==wvBase){wvText=wvBase=text;ta.value=text}}

/* ---------- the notes: plain words. ⌘ or Ctrl with an arrow on an empty line, or the button, writes the video's minute there.
   The arrow alone only moves: it wrote a minute nobody asked for while the cursor passed an empty line */
/* "" when there is no minute to write: a Spotify link, or a list whose video is not known yet */
function wvLink(){
  const v=wvVideo();if(!v||wvKind(v)==="spotify")return "";
  const list=wvKind(v)==="list",id=list?wvVid:v.ytId,s=Math.floor(wvTime);
  return id?`[${wvClock(s)}](https://youtu.be/${id}?${list?"list="+v.ref+"&":""}t=${s})`:""}
/* the line the cursor is in, when it is empty or only a list's point */
function wvEmptyLine(ta){
  const v=ta.value,a=ta.selectionStart;if(a!==ta.selectionEnd)return null;
  const from=a?v.lastIndexOf("\n",a-1)+1:0,eol=v.indexOf("\n",a),line=v.slice(from,eol<0?v.length:eol);
  return /^(- ?)?$/.test(line)?{from,to:from+line.length}:null}
function wvStampAt(ta,at){
  const link=wvLink();if(!link){toast("شغّل الفيديو أولًا لتسجيل الدقيقة");return}
  const add=(at.under?"\n":"")+"- "+link+" ";
  if(ta.value.length-(at.to-at.from)+add.length>(ta.maxLength>0?ta.maxLength:20000)){toast("الملاحظة طويلة جدًا، لا تتسع للدقيقة");return}
  mdInsert(ta,at.from,at.to,add,at.from+add.length)}
function wvStampButton(){
  const ta=document.querySelector("#w-text");if(!ta||ta.readOnly)return;
  ta.focus();
  let at=wvEmptyLine(ta);
  if(!at){const v=ta.value,eol=v.indexOf("\n",ta.selectionStart),end=eol<0?v.length:eol;at={from:end,to:end,under:true}}
  wvStampAt(ta,at)}
addEventListener("keydown",e=>{
  if(e.key!=="ArrowLeft"&&e.key!=="ArrowRight"||!(e.ctrlKey||e.metaKey)||e.shiftKey||e.altKey||e.isComposing)return;
  const box=e.target.closest&&e.target.closest("#view .wv-box");if(!box||e.target.closest(".md-bar"))return;
  const v=wvVideo();if(!v||wvKind(v)==="spotify")return;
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
  Promise.resolve(sent).then(()=>{if(wvLost[v.id]===text)delete wvLost[v.id]},()=>{
    /* the page may be another one by now: the words wait for this item to be opened again */
    wvLost[v.id]=text;if(wvId===v.id&&wvBase===text)wvBase=before;toast("تعذّر حفظ الملاحظة. أعد المحاولة.")})}

/* ---------- presses and typing */
/* the minute a link stands for, when it is one of the open video or list */
function wvMine(href){
  const v=wvVideo(),p=v&&wvParse(href),k=v&&wvKind(v);
  return p&&p.kind==="video"&&k!=="spotify"&&(k==="list"?p.list===v.ref:p.ytId===v.ytId)?p:null}
/* a minute in the notes of the open video goes there; before the editor opens it as a link */
function wvMinute(e){
  const a=e.target.closest&&e.target.closest("#wv-root [data-href]"),p=a&&wvMine(a.dataset.href);if(!p)return;
  e.preventDefault();e.stopPropagation();
  if(e.type==="click")wvMinuteGo(p)}
/* the player may have been closed with its button: it starts again at that minute */
function wvMinuteGo(p){
  if(wvPid){wvSeek(p.at,p.ytId);return}
  const v=wvVideo();if(!v)return;
  wvAuto=true;wvStart(wvKind(v)==="list"?v:{...v,pos:p.at})}
/* the same for the keyboard's way to a link (47_md_editor.js): true when it was a minute of what is open */
function wvHref(el,href){
  const p=el.closest("#wv-root")&&wvMine(href);if(!p)return false;
  wvMinuteGo(p);return true}
addEventListener("mousedown",wvMinute,true);
document.addEventListener("mousedown",e=>{if(e.target.closest("[data-wv-stamp]"))e.preventDefault()});
addEventListener("click",wvMinute,true);
