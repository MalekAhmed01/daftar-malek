/* ===== the watch page: YouTube videos and playlists and Spotify links kept here, with notes, tied to the minute for YouTube =====
   watch/<id> holds one: a video (w<ytId>, no kind), a YouTube playlist (l<list id>, kind "list") or a Spotify link (s_<type>_<id>, kind "spotify").
   Its notes are one ordinary note, notes/n<id>: search, #tags, [[links]] and Obsidian work on them as on any note.
   The player itself is in 52_player.js. The store can deliver the rows, and the first draw can come, before this file has run:
   the variables are in 00_watch_state.js, and everything here is a function declaration, not a const. */
/* a row that is one of the three kinds, with an address that is safe to put in the page */
function wvOk(v){const k=wvKind(v);if(v.vid&&!WV_YT.test(v.vid))return false;return k==="video"?WV_YT.test(v.ytId||""):k==="list"?WV_LIST.test(v.ref||""):k==="spotify"&&WV_SP.test(v.ref||"")}
function wvCol(){return db.collection("watch")}
function wvVideo(){return watchList.find(v=>v.id===wvId)}
/* a row that is not of ours is not drawn: its address goes into the page */
function watchCame(snap){
  const list=snap.docs.map(d=>({id:d.id,...d.data()})).filter(wvOk);
  /* removed on another device while it was open: the words still go to its note */
  if(wvId&&!list.some(v=>v.id===wvId))wvSave();
  watchList=list;
  if(wvPid&&!list.some(v=>v.id===wvPid))wvStop(false);else{wvNewer();wvPlace()}
  if(view!=="watch")return;
  /* its place is stored while it plays: only what changed is written. A redraw would move the page and the cursor */
  if(wvVideo()&&document.querySelector("#wv-root"))wvPlayerPage($("#view"),wvVideo());else render()}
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
  let bad=0,why="";
  for(const w of words){const p=wvParse(w);if(p)found.set(p.id,found.get(p.id)||p);else{bad++;why=why||wvWhy(w)}}
  if(!found.size){wvErr=why||"لم يتم العثور على رابط YouTube أو Spotify. الصق الرابط كاملًا.";render();return}
  if(!wvLoaded("watch")){toast("جارٍ التحميل…");return}
  wvAdd="";
  /* a redraw keeps the words of the box that has the cursor */
  const box=document.querySelector("#wv-url");if(box)box.value="";
  wvErr=bad?why||`لم تتم إضافة ${bad}: ليست روابط YouTube أو Spotify.`:"";
  const list=wvAddList.trim().slice(0,40);
  const fresh=[...found.values()].filter(p=>!watchList.some(v=>v.id===p.id));
  if(!fresh.length)toast("الرابط موجود في القائمة");
  else if(wvList&&wvList!==list)wvList="";   // the list being shown would hide what was just added
  render();
  /* an address copied while a list plays names one video of it */
  if(fresh.some(p=>p.list)&&![...found.values()].some(p=>p.kind==="list"))toast("تمت إضافة الفيديو وحده. لإضافة القائمة كاملة، الصق رابط صفحة القائمة.");
  let i=0;
  for(const p of fresh){
    const row={ytId:p.ytId||"",title:"",channel:"",list,done:false,pos:p.at,dur:0,addedAt:Date.now()-i++,openedAt:0};
    if(p.kind!=="video"){row.kind=p.kind;row.ref=p.ref}
    try{const r=wvCol().doc(p.id);await (r.create||r.set)(row)}catch(_){toast("تعذّر الحفظ. أعد المحاولة.");wvAdd=words.join(" ");render();return}
    wvName(p.id,row)}}
/* the name (and, for a list or a Spotify link, the picture) as its own site gives it */
async function wvName(id,row){
  const k=wvKind(row),sp=k==="spotify";
  const page=sp?"https://open.spotify.com/"+row.ref:k==="list"?"https://www.youtube.com/playlist?list="+row.ref:"https://www.youtube.com/watch?v="+row.ytId;
  try{
    const r=await fetch((sp?"https://open.spotify.com/oembed?url=":"https://www.youtube.com/oembed?format=json&url=")+encodeURIComponent(page),{signal:inTime(15000)});
    if(!r.ok)return;   // a private Spotify playlist: it plays for its owner, but has no name here. The page has a box to write one
    const j=await r.json(),got={title:String(j.title||"").slice(0,200),channel:String(j.author_name||"").slice(0,100)};
    const pic=String(j.thumbnail_url||"");
    if(sp&&WV_THUMB.test(pic))got.thumb=pic;
    const first=k==="list"&&/^https:\/\/i\.ytimg\.com\/vi\/([\w-]{11})\//.exec(pic);
    if(first)got.ytId=first[1];
    const now=watchList.find(x=>x.id===id);if(now&&now.title)delete got.title;   // written by hand meanwhile
    await wvCol().doc(id).update(got);
  }catch(_){}}   // no title: the card says so, and the next opening asks again
function wvTitle(v){return v.title||{video:"فيديو بدون عنوان",list:"قائمة تشغيل",spotify:"من Spotify"}[wvKind(v)]}
/* false when it was not saved */
async function wvFlag(id,key){
  const v=watchList.find(x=>x.id===id);if(!v)return false;
  try{await wvCol().doc(id).update({[key]:!v[key]});return true}catch(_){toast("تعذّر الحفظ. أعد المحاولة.");return false}}
async function wvSetDone(){
  const v=wvVideo();if(!v)return;
  const done=!v.done;
  try{await wvCol().doc(v.id).update({done})}catch(_){toast("تعذّر الحفظ. أعد المحاولة.");return}
  /* what is open may be another one by now */
  if(done){if(wvPid===v.id)wvStop();if(wvId===v.id)wvClose();toast("تم الإنهاء",()=>wvCol().doc(v.id).update({done:false}))}else render()}
async function wvRemove(id){
  if(wvPid===id)wvStop();   // first: the undo row below then has the place just saved
  const v=watchList.find(x=>x.id===id);if(!v)return;
  const {id:_,...row}=v;
  try{await wvCol().doc(id).delete()}catch(_e){toast("تعذّر الحذف. أعد المحاولة.");return}
  toast("تم الحذف، والملاحظات باقية في صفحة الملاحظات",()=>{const r=wvCol().doc(id);return (r.create||r.set)(row)})}

/* ---------- the page */
function wvOpen(id){
  const v=watchList.find(x=>x.id===id);if(!v)return;
  wvId=id;wvText=wvBase="";
  render();
  wvCol().doc(id).update({openedAt:Date.now()}).catch(()=>{});
  if(!v.title)wvName(id,v);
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
  /* a pinned one stays on its own shelf, at the top, and only there */
  const rest=shown.filter(x=>!x.pin);
  const body=wait||shelf("pin","المثبت",shown.filter(x=>x.pin).sort(by("addedAt")))
    +shelf("now","أتابعها الآن",rest.filter(x=>!x.done&&x.openedAt).sort(by("openedAt")))
    +shelf("new","لم أبدأها",rest.filter(x=>!x.done&&!x.openedAt).sort(by("addedAt")))
    +shelf("done","انتهيت منها",rest.filter(x=>x.done).sort(by("openedAt")))
    ||`<div class="empty wv-empty">لا يوجد شيء بعد. الصق رابطًا من YouTube أو Spotify في الخانة أعلاه.</div>`;
  /* a redraw, after pinning for one, keeps the focus on the same card's button */
  const f=v.contains(focusEl())&&focusEl(),k=f&&["wvPin","wvOpen","wvDel","wvList"].find(x=>x in f.dataset);
  const same=k&&`[data-${k.replace(/[A-Z]/g,c=>"-"+c.toLowerCase())}="${CSS.escape(f.dataset[k])}"]`;
  v.innerHTML=`<div class="wv"><form class="wv-add" id="wv-add" autocomplete="off">
      <input id="wv-url" dir="auto" inputmode="url" value="${esc(wvAdd)}" placeholder="رابط YouTube أو Spotify" aria-label="الروابط">
      <input id="wv-addlist" list="wv-lists-add" maxlength="40" dir="auto" value="${esc(wvAddList)}" placeholder="القائمة (اختياري)" aria-label="القائمة التي تضاف إليها">
      <datalist id="wv-lists-add">${lists.map(l=>`<option value="${esc(l)}"></option>`).join("")}</datalist>
      <button type="submit" class="btn primary">إضافة</button></form>
    <p class="wv-err" role="alert" ${wvErr?"":"hidden"}>${esc(wvErr)}</p>
    ${lists.length?`<div class="chips" role="group" aria-label="القوائم">${["",...lists].map(l=>
      `<button type="button" class="chip" data-wv-list="${esc(l)}" aria-pressed="${l===wvList}">${esc(l||"الكل")}</button>`).join("")}</div>`:""}
    ${body}</div>`;
  const again=same&&v.querySelector(same);if(again)again.focus({preventScroll:true})}
function wvPic(x){return wvKind(x)==="spotify"?WV_THUMB.test(x.thumb||"")?x.thumb:"":WV_YT.test(x.ytId||"")?"https://i.ytimg.com/vi/"+x.ytId+"/mqdefault.jpg":""}
function wvCard(x){
  const k=wvKind(x),part=k==="video"&&x.dur&&x.pos?Math.min(100,Math.round(x.pos/x.dur*100)):0,pic=wvPic(x);
  const has=notes.some(n=>n.id==="n"+x.id&&(n.text||"").trim());
  const what={video:"",list:"قائمة تشغيل",spotify:"Spotify"}[k];
  return `<article class="wv-card"><button type="button" class="wv-go" data-wv-open="${esc(x.id)}">
      <span class="wv-th${k==="spotify"?" sq":""}">${pic?`<img src="${esc(pic)}" alt="" loading="lazy">`:NI.watch}${part?`<i style="width:${part}%"></i>`:""}</span>
      <b dir="auto">${esc(wvTitle(x))}</b></button>
    <div class="wv-meta"><small dir="auto">${esc([what,x.list,x.channel,has?"فيها ملاحظات":""].filter(Boolean).join(" · "))}</small>
      <span class="wv-acts">${wvPinButton(x)}
      <button type="button" class="h-link" data-wv-del="${esc(x.id)}" aria-label="حذف: ${esc(wvTitle(x))}">حذف</button></span></div></article>`}
function wvPinButton(x){return `<button type="button" class="h-link" data-wv-pin="${esc(x.id)}" aria-label="${x.pin?"إلغاء تثبيت":"تثبيت"}: ${esc(wvTitle(x))}">${x.pin?"إلغاء التثبيت":"تثبيت"}</button>`}
/* drawn once for a video: a redraw must not restart the player or take the cursor out of the notes */
function wvPlayerPage(v,video){
  const k=wvKind(video),sp=k==="spotify";
  let root=v.querySelector("#wv-root");
  if(!root||root.dataset.v!==video.id){
    const link=sp?"https://open.spotify.com/"+video.ref:k==="list"?"https://www.youtube.com/playlist?list="+video.ref:"https://youtu.be/"+video.ytId;
    /* the player sits over .wv-slot: it lives outside #view, so that another page does not load it again (52_player.js) */
    v.innerHTML=`<div class="wv wv-one" id="wv-root" data-v="${esc(video.id)}">
      <button type="button" class="h-link" data-wv-back="1">رجوع إلى القائمة</button>
      <button type="button" class="btn wv-skip" data-wv-go="1">الانتقال إلى المشغل</button>
      <div class="wv-cols"><div class="wv-side">
        <div class="wv-slot${sp?/^(track|episode)\//.test(video.ref)?" sp low":" sp":""}"></div>
        <h2 class="wv-title" dir="auto"></h2>
        <div class="wv-meta"><a class="h-link" target="_blank" rel="noopener" href="${esc(link)}">الفتح في ${sp?"Spotify":"YouTube"}</a>
          <span class="wv-acts"><span class="wv-pinned"></span>
          ${sp?"":`<button type="button" class="btn" data-wv-loop="1">تكرار</button>`}
          <button type="button" class="btn" data-wv-done="1"></button></span></div>
        <label class="wv-list">الاسم<input id="wv-name" maxlength="200" dir="auto" placeholder="اكتب اسمًا"></label>
        <label class="wv-list">القائمة<input id="wv-listname" list="wv-lists" maxlength="40" dir="auto"></label><datalist id="wv-lists"></datalist>
      </div><div class="wv-notes">
        ${sp?"":`<div class="wv-bar"><button type="button" class="btn" data-wv-stamp="1">إضافة الدقيقة</button>
          <span class="wv-hint">أو اضغط سهمًا يمينًا أو يسارًا على سطر فارغ</span></div>`}
        <div class="wv-box"></div>
        <p class="wv-drop">اسحب صورة وأفلتها على الملاحظات<span class="wv-touch"> أو <label>اختيار من الهاتف<input type="file" id="wv-file" accept="image/*" hidden></label></span></p>
      </div></div></div>`;
    root=v.querySelector("#wv-root")}
  root.querySelector(".wv-title").textContent=wvTitle(video);
  root.querySelector("[data-wv-done]").textContent=video.done?"الإرجاع إلى القائمة":"تم الإنهاء";
  const loop=root.querySelector("[data-wv-loop]");if(loop)loop.setAttribute("aria-pressed",!!video.loop);
  const pinned=root.querySelector(".wv-pinned"),pin=wvPinButton(video);
  if(pinned.painted!==pin){
    const had=pinned.contains(focusEl());
    pinned.painted=pin;pinned.innerHTML=pin;
    if(had)pinned.firstChild.focus()}
  root.querySelector("#wv-lists").innerHTML=[...new Set(watchList.map(x=>x.list).filter(Boolean))].map(l=>`<option value="${esc(l)}"></option>`).join("");
  const list=root.querySelector("#wv-listname");if(focusEl()!==list)list.value=video.list||"";
  const name=root.querySelector("#wv-name");if(focusEl()!==name)name.value=video.title||"";
  wvStart(video);
  wvBox(video)}
/* the notes' box appears when the notes are here: an empty box over a note that is still on its way would be written over it */
function wvBox(video){
  const at=document.querySelector("#view .wv-box");if(!at||!video.id)return;
  const n=notes.find(x=>x.id==="n"+video.id);
  /* a note that was turned into a list has no text: words typed here would not be seen there */
  if(n&&n.items){at.innerHTML=`<div class="empty">هذه الملاحظة أصبحت قائمة. <button type="button" class="btn" data-wv-note="${esc(n.id)}">فتح الملاحظة</button></div>`;return}
  if(at.querySelector("#w-text")){wvSync();return}
  if(!wvLoaded("notes")){at.innerHTML=weekWait("notes")||`<div class="empty">جارٍ التحميل…</div>`;return}
  wvText=wvBase=(n&&n.text)||"";
  at.innerHTML=`<textarea id="w-text" data-v="${esc(video.id)}" maxlength="20000" placeholder="فكرة خطرت لك؟ اكتبها هنا" aria-label="الملاحظات">${esc(wvText)}</textarea>`;
  mdMount()}
/* words from another device, when nothing typed here is waiting */
function wvSync(){
  const ta=document.querySelector("#w-text");if(!ta||ta.dataset.v!==wvId||wvText!==wvBase||focusEl()===ta)return;
  const n=notes.find(x=>x.id==="n"+wvId),text=(n&&n.text)||"";
  if(n&&text!==wvBase){wvText=wvBase=text;ta.value=text}}

/* ---------- the notes: plain words. An arrow on an empty line, or the button, writes the video's minute there */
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
  if(e.key!=="ArrowLeft"&&e.key!=="ArrowRight"||e.shiftKey||e.ctrlKey||e.metaKey||e.altKey||e.isComposing)return;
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
  Promise.resolve(sent).catch(()=>{if(wvBase===text)wvBase=before;toast("تعذّر حفظ الملاحظة. أعد المحاولة.")})}

/* ---------- presses and typing */
/* the minute a link stands for, when it is one of the open video or list */
function wvMine(href){
  const v=wvVideo(),p=v&&wvParse(href),k=v&&wvKind(v);
  return p&&p.kind==="video"&&k!=="spotify"&&(k==="list"?p.list===v.ref:p.ytId===v.ytId)?p:null}
/* a minute in the notes of the open video goes there; before the editor opens it as a link */
function wvMinute(e){
  const a=e.target.closest&&e.target.closest("#wv-root [data-href]"),p=a&&wvMine(a.dataset.href);if(!p)return;
  e.preventDefault();e.stopPropagation();
  if(e.type==="click")wvSeek(p.at,p.ytId)}
/* the same for the keyboard's way to a link (47_md_editor.js): true when it was a minute of what is open */
function wvGo(el,href){
  const p=el.closest("#wv-root")&&wvMine(href);if(!p)return false;
  wvSeek(p.at,p.ytId);return true}
addEventListener("mousedown",wvMinute,true);
document.addEventListener("mousedown",e=>{if(e.target.closest("[data-wv-stamp]"))e.preventDefault()});
addEventListener("click",wvMinute,true);
document.addEventListener("click",e=>{
  const b=e.target.closest("[data-wv-open],[data-wv-del],[data-wv-back],[data-wv-done],[data-wv-list],[data-wv-stamp],[data-wv-note],[data-wv-pin],[data-wv-loop],[data-wv-full],[data-wv-shut],[data-wv-go]");if(!b)return;
  if(b.dataset.wvOpen)wvOpen(b.dataset.wvOpen);
  else if(b.dataset.wvDel)wvRemove(b.dataset.wvDel);
  else if(b.dataset.wvBack)wvClose();
  else if(b.dataset.wvDone)wvSetDone();
  else if(b.dataset.wvStamp)wvStampButton();
  else if(b.dataset.wvNote)kOpen(b.dataset.wvNote);
  else if(b.dataset.wvPin)wvFlag(b.dataset.wvPin,"pin");
  else if(b.dataset.wvLoop)wvLoop();
  else if(b.dataset.wvFull){const id=wvPid;if(wvUncover()){goView("watch");wvOpen(id)}}
  else if(b.dataset.wvShut){wvStop();$("#view-title").focus({preventScroll:true})}
  else if(b.dataset.wvGo){const f=wvFrame();if(f)f.focus()}
  else{wvList=wvAddList=b.dataset.wvList;render()}});
document.addEventListener("submit",e=>{if(e.target.id!=="wv-add")return;e.preventDefault();wvAddLinks()});
document.addEventListener("input",e=>{
  if(e.target.id==="wv-url"){wvAdd=e.target.value;if(wvErr){wvErr="";const p=document.querySelector(".wv-err");if(p)p.hidden=true}}
  else if(e.target.id==="wv-addlist")wvAddList=e.target.value;
  else if(e.target.id==="w-text")wvTyped(e.target)});
document.addEventListener("change",async e=>{
  const id=e.target.id,said=(e.target.value||"").trim();if(id!=="wv-listname"&&id!=="wv-name")return;
  const v=wvVideo();if(v)try{await wvCol().doc(v.id).update(id==="wv-name"?{title:said.slice(0,200)}:{list:said.slice(0,40)})}catch(_){toast("تعذّر الحفظ. أعد المحاولة.")}});
