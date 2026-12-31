/* ===== the watch page's pages: the first page, a list, an item; their menus and their window =====
   Each has an address (#/watch, #/watch/list/<id>, #/watch/item/<id>, …/full), so Back and Forward work: wvGo() goes to one, wvAt() reads it.
   A list is a row of its own in watch, c_<id> {kind:"shelf",title,order}, and an item names it by its id: renaming a list or removing it is
   one write. An item whose list is not there is under «no list». Only function declarations here, as in 50_watch.js. */
function wvGo(at,replace){
  const k="watch"+(at?":"+at:"");
  if(!replace){goView(k);return}
  routeLock=true;try{goView(k)}finally{routeLock=false}routeSync(false)}
/* null: another section of the app */
function wvAt(at){
  const [a,b,c]=(at||"").split("/"),id=a==="item"&&b||"";
  if(id!==wvId){wvId=id;wvText=wvBase=""}
  const list=a==="list"&&b||"";
  wvList=list;wvQ="";wvTab="";wvSort="new";wvChan="";wvShown=20;wvFull=!!id&&c==="full";
  /* Back, or the page above an item: as it was left */
  const was=routeLock&&at!==null&&wvKept[wvRoute()];if(was){wvQ=was.q;wvTab=was.tab;wvSort=was.sort;wvChan=was.chan;wvShown=was.shown}
  if(at===null)wvFullPaint()}
function wvKeep(){wvKept[wvRoute()]={ids:wvList?wvShownIds:[],y:wvTyping&&wvWas?wvWas.y:scrollY,q:wvQ,tab:wvTab,sort:wvSort,chan:wvChan,shown:wvShown}}
function wvRoute(){return wvId?"watch/item/"+wvId+(wvFull?"/full":""):wvList?"watch/list/"+wvList:"watch"}
/* what the browser's tab and history call this page */
function wvPageName(){const v=wvVideo(),l=wvLists.find(x=>x.id===wvList);return v?wvTitle(v):l?l.title:""}
/* the page above an item: its list, or the first page */
function wvUp(v){const l=v&&wvListOf(v);return l?"list/"+l:""}
/* a step back when that page is the one before, so that it is not in the history twice */
function wvGoUp(v,replace){
  const up=wvUp(v),st=history.state||{};
  if(st.v&&st.from==="#/watch"+(up?"/"+up:""))history.back();else wvGo(up,replace)}

/* ---------- lists */
function wvListOk(v){return v.kind==="shelf"&&typeof v.title==="string"&&!!v.title.trim()}
function wvListOf(v){return wvLists.some(l=>l.id===v.list)?v.list:""}
/* a list is for watching, or for listening (listen:true on its row): what is listened to is never finished */
function wvHears(id){return wvLists.some(l=>l.id===id&&l.listen===true)}
function wvDoneIs(v){return !!v.done&&!wvHears(v.list)}
function wvListName(id){const l=wvLists.find(x=>x.id===id);return l?l.title:wvLists.length?"بدون قائمة":"كل الروابط"}
/* the items of a list ("none": those in no list), the newest first */
function wvIn(id){return watchList.filter(v=>(wvListOf(v)||"none")===id).sort((a,b)=>(b.addedAt||0)-(a.addedAt||0))}
/* its id, or "" when it was not saved. A name that is there already is that list */
async function wvNewList(name,listen){
  name=name.trim().replace(/\s+/g," ").slice(0,40);if(!name)return "";
  const same=wvLists.find(l=>l.title===name);if(same)return same.id;
  const id="c_"+sid(),row={kind:"shelf",title:name,order:Date.now(),addedAt:Date.now(),...listen?{listen:true}:{}};
  try{const r=wvCol().doc(id);await (r.create||r.set)(row)}catch(_){if(wvWin)wvSaid("تعذّر حفظ القائمة. تحقق من الاتصال، ثم أعد المحاولة.");else toast("تعذّر الحفظ. أعد المحاولة.");return ""}
  if(!wvLists.some(l=>l.id===id))wvLists.push({id,...row});
  return id}
async function wvListMove(id,by){
  const i=wvLists.findIndex(l=>l.id===id),l=[...wvLists];if(i<0||!l[i+by])return;
  l.splice(i+by,0,l.splice(i,1)[0]);
  /* rising numbers, written only where one has to change: two devices, or a save that failed, can leave two lists with the same one */
  let last=-Infinity;const writes=[];
  for(const x of l){const o=x.order||0,n=o>last?o:last+1;if(n!==x.order)writes.push([x.id,n]);last=n}
  try{await Promise.all(writes.map(([k,order])=>wvCol().doc(k).update({order})))}catch(_){toast("تعذّر الحفظ. أعد المحاولة.")}}
async function wvListKind(id){
  const l=wvLists.find(x=>x.id===id);if(!l)return;
  const to=l.listen!==true,set=listen=>wvCol().doc(id).update({listen});
  try{await set(to)}catch(_){toast("تعذّر الحفظ. أعد المحاولة.");return}
  toast((to?"أصبحت قائمة استماع":"أصبحت قائمة مشاهدة")+capHeld(),()=>set(!to))}
async function wvListRemove(id){
  const l=wvLists.find(x=>x.id===id);if(!l)return;
  const {id:_,...row}=l;
  try{await wvCol().doc(id).delete()}catch(_e){toast("تعذّر الحذف. أعد المحاولة.");return}
  if(view==="watch"&&wvList===id)wvGo("",true);
  toast("تم حذف القائمة، وروابطها باقية",()=>{const r=wvCol().doc(id);return (r.create||r.set)(row)})}
async function wvMoveTo(id,list){
  const v=watchList.find(x=>x.id===id);if(!v)return;
  const was=v.list||"";if(was===list)return;
  try{await wvCol().doc(id).update({list})}catch(_){toast("تعذّر الحفظ. أعد المحاولة.");return}
  toast(list?`تم النقل إلى «${clip(wvListName(list),30)}»`:"تمت الإزالة من القائمة",()=>wvCol().doc(id).update({list:was}))}

/* ---------- drawing */
function wvSvg(d){return `<svg viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`}
function wvIcon(k){return wvSvg({plus:'<path d="M12 5v14M5 12h14"/>',listen:'<path d="M4 15v-3a8 8 0 0 1 16 0v3"/><rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/>',more:'<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
  play:'<path d="M8 5l11 7-11 7z"/>',pause:'<path d="M9 5v14M15 5v14"/>',right:'<path d="M9.500 6l6 6-6 6"/>',left:'<path d="M14.500 6l-6 6 6 6"/>',
  back:'<path d="M5 5v5h5"/><path d="M5.500 10a7.500 7.500 0 1 1-1 4"/><text x="12.300" y="16.200">10</text>',fwd:'<path d="M19 5v5h-5"/><path d="M18.500 10a7.500 7.500 0 1 0 1 4"/><text x="11.700" y="16.200">10</text>',
  prev:'<path d="M7 6v12M18 6l-8 6 8 6z"/>',next:'<path d="M17 6v12M6 6l8 6-8 6z"/>',
  sound:'<path d="M5 9.500v5h3l4.500 4v-13L8 9.500z"/><path d="M16 9.500a4 4 0 0 1 0 5M18.500 7a8 8 0 0 1 0 10"/>',muted:'<path d="M5 9.500v5h3l4.500 4v-13L8 9.500z"/><path d="M16.500 9.500l5 5M21.500 9.500l-5 5"/>',
  loop:'<path d="M4 12V9.500a3 3 0 0 1 3-3h12M16 3.500l3 3-3 3M20 12v2.500a3 3 0 0 1-3 3H5M8 20.500l-3-3 3-3"/>',pin:'<path d="M9 4h6l-1 6 4 4H6l4-4zM12 14v6"/>',
  beside:'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M10 5v14"/>',under:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 13h18"/>',up:'<path d="M4 12h15M13 6l6 6-6 6"/>',small:'<path d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5"/>',full:'<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
  check:'<path d="M5 12.500l4.500 4.500L19 7.500"/>',spotify:'<path d="M9 18V6l10-2v12"/><circle cx="6.500" cy="18" r="2.500"/><circle cx="16.500" cy="16" r="2.500"/>'}[k])}
/* the button that stands in for one that was drawn again: the same data-wv-… with the same value */
function wvTwin(b,el){
  for(const k in b.dataset)if(k.startsWith("wv")){
    const t=el.querySelector(`button[data-${k.replace(/[A-Z]/g,c=>"-"+c.toLowerCase())}="${CSS.escape(b.dataset[k])}"]`);if(t)return t}
  return null}
/* the same words again change nothing: pictures do not flash, and the cursor and the scroll place stay */
function wvPut(el,html){
  /* another section draws over the whole of #view: then what was put here is not there any more */
  if(el.wvHtml===html&&(el.id==="view"?el.querySelector(":scope>.wv"):el.firstChild))return;
  /* a menu that is open gives the focus back to its button: that button is drawn again too */
  const hung=menuAnchor&&el.contains(menuAnchor),f=hung?menuAnchor:focusEl(),had=f&&el.contains(f);
  if(had&&!hung&&wvComposing)return;   // a phone's keyboard is putting a word together in the box: drawn when it is done
  const val=had&&f.id&&f.setSelectionRange?[f.value,f.selectionStart,f.selectionEnd]:null,side=()=>el.querySelectorAll(".wv-tabs,.wv-filter,.wv-row,.wv-pins"),
    at=[...side()].map(r=>[r.getAttribute("aria-label")||r.parentElement.dataset.wvShelf||r.className,r.scrollLeft]);
  el.innerHTML=html;el.wvHtml=html;
  for(const r of side()){const was=at.find(a=>a[0]===(r.getAttribute("aria-label")||r.parentElement.dataset.wvShelf||r.className));if(was&&was[1])r.scrollLeft=was[1]}
  const again=!had?null:f.id?document.getElementById(f.id):wvTwin(f,el);
  if(hung){if(again)menuAnchor=again}
  else if(again){again.focus({preventScroll:true});if(val){again.value=val[0];again.setSelectionRange(val[1],val[2])}}}
function watchDraw(v){
  const wait=weekWait("watch"),one=wvVideo();
  routeTitle();
  if(wvId&&one){v.wvHtml="";wvPlayerPage(v,one);wvFullPaint();return}
  wvFull=wvFull&&!!wait;wvFullPaint();
  if(wait){wvPut(v,`<div class="wv">${wait}</div>`);return}
  if(wvId||wvList&&wvList!=="none"&&!wvLists.some(l=>l.id===wvList)){
    wvPut(v,`<div class="wv"><div class="empty wv-gone">${wvId?"هذا الرابط لم يعد موجودًا في دفترك.":"هذه القائمة لم تعد موجودة."}<br><button type="button" class="btn" data-wv-go="">العودة إلى المشاهدة</button></div></div>`);return}
  const two=wvView()==="cols";
  const seg=(k,n)=>`<button type="button" data-wv-view="${esc(k)}" aria-pressed="${wvView()===k}">${n}</button>`;
  const views=watchList.length||wvLists.length?`<div class="wv-views"><div class="wv-seg" role="group" aria-label="طريقة العرض">${seg("cards","بطاقات")}${seg("cols","عمودان")}</div></div>`:"";
  const back=!two&&wvList?`<button type="button" class="wv-more wv-home" data-wv-go="" data-wv-home="1">${wvIcon("right")}كل القوائم</button>`:"";
  const main=`${back}${wvList?wvListHead():""}<div class="wv-results"></div>`;
  wvPut(v,`<div class="wv"><div class="wv-top">${watchList.length?`<input type="search" id="wv-q" dir="auto" placeholder="${wvList?"بحث في القائمة":"بحث في كل القوائم"}" aria-label="بحث">`:""}
      <button type="button" class="btn primary" data-wv-add="1">${wvIcon("plus")}إضافة رابط</button></div>${views}
    ${two?`<div class="wv-two"><div class="wv-lists">${wvNav()}</div><div class="wv-main">${main}</div></div>`:main}</div>`);
  const q=v.querySelector("#wv-q");if(q&&q.value!==wvQ&&!wvComposing)q.value=wvQ;
  wvFind();
  /* on a phone the lists of the two columns are one row: the open one is in sight, when it is opened */
  const row=v.querySelector(".wv-two .wv-tabs"),on=row&&row.querySelector('[aria-pressed="true"]');
  if(on&&wvTabAt!==wvList){const a=on.getBoundingClientRect(),b=row.getBoundingClientRect();if(a.left<b.left||a.right>b.right)row.scrollLeft+=a.left+a.width/2-b.left-b.width/2}
  wvTabAt=wvList}
/* cards, or the lists in a column beside what is in them: remembered on this device */
function wvView(){
  let k=wvViewNow;if(!k)try{k=localStorage.getItem("wvView")}catch(_){}
  return k==="cols"?"cols":"cards"}
function wvSetView(k){wvViewNow=k;wvTabAt=null;try{localStorage.setItem("wvView",k)}catch(_){}render()}
function wvTabBtn(at,name,n,hear){
  return `<button type="button" class="chip" data-wv-go="${esc(at)}" aria-pressed="${at===(wvList?"list/"+wvList:"")}">${hear?wvIcon("listen"):""}<span dir="auto">${esc(name)}</span>${n===undefined?"":`<small>${n}</small>`}</button>`}
function wvNewBtn(){return `<button type="button" class="chip wv-new" data-wv-newlist="1" aria-label="قائمة جديدة">${wvIcon("plus")}<span>قائمة جديدة</span></button>`}
/* the lists as buttons: all of them beside what is open (two columns), or those to watch at the end of the first page (cards) */
function wvNav(tiles){
  const loose=wvIn("none"),left=id=>wvIn(id).filter(x=>!wvDoneIs(x)).length,one=l=>wvTabBtn("list/"+l.id,l.title,left(l.id),!tiles&&l.listen===true);
  const none=loose.length||wvList==="none"?wvTabBtn("list/none",wvListName("none"),left("none")):"";
  const add=wvNewBtn();
  const l=tiles?wvLists.filter(x=>x.listen!==true):wvLists;
  return `<div class="wv-tabs${tiles?" wv-tiles":""}" role="group" aria-label="القوائم">${tiles?"":wvTabBtn("","الرئيسية")}${l.map(one).join("")}${none}</div>${add}`}
/* what the list and the search show. The search box is above it, and is not drawn again while it is typed in */
function wvFind(){
  const at=document.querySelector("#view .wv-results");if(!at)return;
  wvPut(at,watchList.length||wvLists.length?wvResults():`<div class="empty wv-empty">لا يوجد شيء بعد.<br>اضغط «إضافة رابط» والصق رابطًا من YouTube أو Spotify، أو أنشئ قائمة أولًا، مثل: قرآن، تعليم، موسيقى.</div>${wvView()==="cols"?"":`<div class="wv-lists wv-alone wv-first">${wvNewBtn()}</div>`}`)}
function wvListHead(){
  const tab=(k,n)=>`<button type="button" data-wv-tab="${esc(k)}" aria-pressed="${wvTab===k}">${n}</button>`;
  return `<div class="wv-head"><h2 dir="auto">${esc(wvListName(wvList))}</h2>${wvList==="none"?"":`<button type="button" class="btn wv-ic" data-wv-lmenu="${esc(wvList)}" aria-haspopup="menu" aria-label="خيارات القائمة">${wvIcon("more")}</button>`}
    ${wvHears(wvList)?`<span class="wv-kind">${wvIcon("listen")}قائمة استماع</span>`:`<div class="wv-seg" role="group" aria-label="عرض">${tab("","للمشاهدة")}${tab("done","انتهيت منها")}</div>`}</div>`}
/* a list (newest first) as it is shown: one channel, or all, in the chosen order */
function wvOrder(all,sort,chan){
  const l=all.filter(x=>!chan||x.channel===chan);
  /* a length is known only after the first playing: those without one go last */
  if(sort==="old")l.reverse();else if(sort==="short"){const len=x=>wvKind(x)==="video"&&x.dur||Infinity;l.sort((a,b)=>len(a)===len(b)?0:len(a)-len(b))}
  return l}
function wvResults(){
  const q=wvQ.trim().toLowerCase(),noted=new Set(notes.filter(n=>(n.text||"").trim()).map(n=>n.id));
  const grid=(l,row)=>`<div class="wv-grid${row?" wv-row":""}">${l.map(x=>wvCard(x,noted.has("n"+x.id))).join("")}</div>`,none=t=>`<div class="empty wv-empty">${t}</div>`;
  const newest=(a,b)=>(b.addedAt||0)-(a.addedAt||0);
  if(wvList||q){
    const all=(wvList?wvIn(wvList):[...watchList].sort(newest)).filter(x=>(!wvList||wvDoneIs(x)===(wvTab==="done"&&!wvHears(wvList)))&&(!q||(wvTitle(x)+" "+(x.channel||"")).toLowerCase().includes(q)));
    const chans=wvList?[...new Set(all.map(x=>x.channel).filter(Boolean))]:[],chan=chans.length>1&&chans.includes(wvChan)?wvChan:"";
    const l=wvList?wvOrder(all,wvSort,chan):all;
    wvShownIds=l.map(x=>x.id);
    const chip=(key,val,name,on)=>`<button type="button" class="chip" data-wv-${key}="${esc(val)}" aria-pressed="${on}" dir="auto">${esc(name)}</button>`;
    const sorts=wvList&&all.length>1?`<div class="wv-filter" role="group" aria-label="الترتيب">${[["new","الأحدث"],["old","الأقدم"],["short","الأقصر"]].map(([k,n])=>chip("sort",k,n,wvSort===k)).join("")}</div>`:"";
    const by=chans.length>1?`<div class="wv-filter" role="group" aria-label="القناة">${chip("chan","","كل القنوات",!chan)}${chans.map(c=>chip("chan",c,c,chan===c)).join("")}</div>`:"";
    const more=l.length>wvShown?`<button type="button" class="btn wv-showmore" data-wv-showmore="1">عرض المزيد (${l.length-wvShown})</button>`:"";
    return l.length?sorts+by+grid(l.slice(0,wvShown))+more:none(q?"لا توجد نتيجة لهذا البحث.":wvTab==="done"&&!wvHears(wvList)?"لم تنتهِ من شيء في هذه القائمة بعد.":wvIn(wvList).length?"انتهيت من كل ما في هذه القائمة.":"هذه القائمة فارغة. اضغط «إضافة رابط» لتضيف إليها أول رابط.")}
  /* the first page has a fixed size: a few of each, however many are kept */
  const open=watchList.filter(x=>!wvDoneIs(x)),last=(a,b)=>(b.openedAt||0)-(a.openedAt||0);
  const pins=open.filter(x=>x.pin).sort(newest),watch=open.filter(x=>!x.pin&&!wvHears(x.list));
  const now=watch.filter(x=>x.openedAt).sort(last).slice(0,4),fresh=watch.filter(x=>!now.includes(x)).sort(newest).slice(0,4);
  const part=(key,name,body)=>`<section class="wv-part" data-wv-shelf="${esc(key)}"><div class="wv-parth"><h2 dir="auto">${esc(name)}</h2></div>${body}</section>`;
  const tile=x=>`<button type="button" class="wv-pin" data-wv-open="${esc(x.id)}" data-wv-play="1" aria-label="تشغيل: ${esc(wvTitle(x))}">${wvThumb(x)}<b dir="auto">${esc(wvTitle(x))}</b>${wvIcon("play")}</button>`;
  /* one card for a listening list: play what was played last, or open the list */
  const hear=l=>{const all=wvIn(l.id),x=all.filter(y=>y.openedAt).sort(last)[0]||all[0];
    return `<div class="wv-hear" data-wv-shelf="${esc(l.id)}">${x?`<button type="button" class="wv-hplay" data-wv-open="${esc(x.id)}" data-wv-play="1" aria-label="تشغيل: ${esc(wvTitle(x))}">${wvIcon("play")}</button>`:""}<button type="button" class="wv-hname" data-wv-go="list/${esc(l.id)}">${wvIcon("listen")}<b dir="auto">${esc(l.title)}</b><small dir="auto">${x?esc(wvTitle(x)):"قائمة فارغة"}</small></button></div>`};
  const hears=wvLists.filter(l=>l.listen===true),two=wvView()==="cols";
  /* a pinned one is not under «new» or «continue»: its menu is here, to take the pin off */
  const pinned=x=>`<div class="wv-pinw">${tile(x)}<button type="button" class="wv-dots" data-wv-menu="${esc(x.id)}" aria-haspopup="menu" aria-label="خيارات: ${esc(wvTitle(x))}">${wvIcon("more")}</button></div>`;
  const nothing=pins.length||hears.length||now.length||fresh.length?"":none(watchList.length?"انتهيت من كل ما حفظته. اضغط «إضافة رابط» لتضيف جديدًا.":"لا توجد روابط بعد. اضغط «إضافة رابط» وأضف أول رابط.");
  return nothing+(pins.length?part("pin","المثبت",`<div class="wv-pins">${pins.map(pinned).join("")}</div>`):"")
    +(hears.length?`<section class="wv-part"><div class="wv-parth"><h2>استماع</h2></div><div class="wv-hears">${hears.map(hear).join("")}</div></section>`:"")
    +(now.length?part("now","أكمل من حيث توقفت",grid(now,true)):"")
    +(fresh.length?part("new","أضفتها حديثًا",grid(fresh,true)):"")
    /* in two columns they are beside this already */
    +(two?"":part("lists","قوائمك",`<div class="wv-lists wv-alone">${wvNav(true)}</div>`))}
function wvPic(x){return wvKind(x)==="spotify"?WV_THUMB.test(x.thumb||"")?x.thumb:"":WV_YT.test(x.ytId||"")?"https://i.ytimg.com/vi/"+x.ytId+"/mqdefault.jpg":""}
function wvThumb(x){
  const k=wvKind(x),pic=wvPic(x),part=k==="video"&&x.dur&&x.pos?Math.min(100,Math.round(x.pos/x.dur*100)):0,tag=k==="list"?"قائمة تشغيل":k==="video"&&x.dur?wvClock(x.dur):"";
  return `<span class="wv-th${k==="spotify"?" sq":""}">${pic?`<img src="${esc(pic)}" alt="" loading="lazy">`:k==="spotify"?wvIcon("spotify"):NI.watch}${tag?`<em>${tag}</em>`:""}${part?`<i style="width:${part}%"></i>`:""}</span>`}
function wvCard(x,noted){
  const sp=wvKind(x)==="spotify";
  return `<article class="wv-card"><button type="button" class="wv-go" data-wv-open="${esc(x.id)}">${wvThumb(x)}<b dir="auto" title="${esc(wvTitle(x))}">${esc(wvTitle(x))}</b></button>
    <div class="wv-meta"><small dir="auto">${esc([wvDoneIs(x)?"انتهيت منه":"",x.channel||(sp?"Spotify":"YouTube"),noted?"فيها ملاحظات":""].filter(Boolean).join(" · "))}</small>
      <button type="button" class="wv-dots" data-wv-menu="${esc(x.id)}" aria-haspopup="menu" aria-label="خيارات: ${esc(wvTitle(x))}">${wvIcon("more")}</button></div></article>`}
/* drawn once for an item: a redraw must not restart the player or take the cursor out of the notes */
function wvPlayerPage(v,x){
  const k=wvKind(x),sp=k==="spotify";
  let root=v.querySelector("#wv-root");
  if(!root||root.dataset.v!==x.id){
    const lay=(id,name)=>`<button type="button" data-wv-lay="${esc(id)}" aria-label="${name}" title="${name}">${wvIcon(id)}<span>${name}</span></button>`;
    /* the player sits over .wv-slot: it lives outside #view, so that another page does not load it again (52_player.js) */
    v.innerHTML=`<div class="wv wv-one" id="wv-root" data-v="${esc(x.id)}">
      <div class="wv-crumb"><button type="button" class="btn wv-ic" data-wv-back="1">${wvIcon("up")}</button><button type="button" class="btn wv-skip" data-wv-skip="1">الانتقال إلى المشغل</button><nav class="wv-path" aria-label="المكان"></nav>
        <button type="button" class="btn wv-exit" data-wv-unfull="1" aria-label="الخروج من ملء الشاشة" title="الخروج من ملء الشاشة">${wvIcon("small")}<span>الخروج من ملء الشاشة</span></button><b class="wv-fullname" dir="auto"></b>
        <span class="wv-sib"><button type="button" class="btn wv-ic" data-wv-prev aria-label="السابق في القائمة">${wvIcon("right")}</button><button type="button" class="btn wv-ic" data-wv-next aria-label="التالي في القائمة">${wvIcon("left")}</button></span>
        <div class="wv-seg wv-lays" role="group" aria-label="مكان الملاحظات">${lay("beside","بجانب الفيديو")}${lay("under","تحت الفيديو")}${lay("full","ملء الشاشة")}</div></div>
      <div class="wv-cols"><div class="wv-side">
        <div class="wv-slot${sp?/^(track|episode)\//.test(x.ref)?" sp low":" sp":""}"></div>
        ${sp?"":wvControls(k)+`<div class="wv-noans" role="alert" hidden><span>لم يستجب مشغل YouTube. تحقق من الاتصال، أو من برنامج يمنعه.</span><button type="button" class="btn" data-wv-retry="1">إعادة المحاولة</button><button type="button" class="btn" data-wv-ext="${esc(x.id)}">الفتح في YouTube</button></div>`}
        <h2 class="wv-title" dir="auto"></h2>
        <div class="wv-tools"></div>
      </div><div class="wv-notes">
        <div class="wv-bar"><h2>الملاحظات</h2>${sp?"":`<span class="wv-hint">⌘ أو Ctrl مع سهم على سطر فارغ يكتب الدقيقة</span><button type="button" class="btn" data-wv-stamp="1">إضافة الدقيقة</button><button type="button" class="btn" data-wv-written="1">إنهاء الكتابة</button>`}</div>
        <div class="wv-box"></div>
        <p class="wv-drop">اسحب صورة وأفلتها على الملاحظات<span class="wv-touch"> أو <label>اختيار من الهاتف<input type="file" id="wv-file" accept="image/*" hidden></label></span></p>
      </div></div></div>`;
    root=v.querySelector("#wv-root")}
  const list=wvListOf(x),as=wvKept["watch/list/"+(list||"none")]||{},rest=wvIn(list||"none").filter(y=>!wvDoneIs(y)||y===x);
  /* next and previous go as the list was last shown: a length that is learnt while it plays does not move it. What came since is at the end */
  const line=as.ids&&as.ids.includes(x.id)?as.ids.map(id=>rest.find(y=>y.id===id)).filter(Boolean):null;
  const l=line?[...line,...rest.filter(y=>!line.includes(y)&&(!as.chan||y.channel===as.chan))]:wvOrder(rest,as.sort,x.channel===as.chan?as.chan:""),i=l.indexOf(x),q=s=>root.querySelector(s);
  wvPut(q(".wv-path"),`<button type="button" data-wv-go="">المشاهدة</button>${list?`<i aria-hidden="true">/</i><button type="button" data-wv-go="list/${esc(list)}" dir="auto">${esc(wvListName(list))}</button>`:""}`);
  q("[data-wv-back]").setAttribute("aria-label","رجوع إلى "+(list?wvListName(list):"المشاهدة"));
  for(const [s,y] of [["[data-wv-prev]",l[i-1]],["[data-wv-next]",l[i+1]]]){q(s).dataset.to=y?y.id:"";q(s).disabled=!y}
  q(".wv-title").textContent=q(".wv-fullname").textContent=wvTitle(x);
  wvPut(q(".wv-tools"),`<button type="button" class="btn" data-wv-move="${esc(x.id)}" aria-haspopup="menu"><span class="wv-cut" dir="auto">${esc(list?wvListName(list):"بدون قائمة")}</span><small>تغيير</small></button>
    <button type="button" class="btn" data-wv-pin="${esc(x.id)}" aria-pressed="${!!x.pin}">${wvIcon("pin")}${x.pin?"مثبت":"تثبيت"}</button>
    ${wvHears(list)?"":`<button type="button" class="btn" data-wv-done="${esc(x.id)}">${wvIcon("check")}${x.done?"الإرجاع إلى القائمة":"تم الإنهاء"}</button>`}
    <button type="button" class="btn wv-ic" data-wv-menu="${esc(x.id)}" aria-haspopup="menu" aria-label="خيارات أخرى">${wvIcon("more")}</button>`);
  root.classList.toggle("wv-under",wvLay()==="under");
  root.querySelectorAll("[data-wv-lay]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.wvLay===(wvFull?"full":wvLay())));
  wvStart(x);
  wvBox(x);
  wvCtl()}

/* ---------- the layout: the notes beside the video or under it (remembered on this device), or the two on the whole screen */
function wvLay(){try{return localStorage.getItem("wvLay")==="under"?"under":"beside"}catch(_){return "beside"}}
function wvSetLay(k){
  if(k==="full"){wvGo("item/"+wvId+"/full");wvInApp=true;   // after it: going there draws the page more than once
    /* the browser's own full screen too, where there is one (not on an iPhone) */
    const d=document.documentElement;if(d.requestFullscreen)d.requestFullscreen().then(()=>{if(wvFull)wvBig=true;else document.exitFullscreen()}).catch(()=>{});
    return}
  try{localStorage.setItem("wvLay",k)}catch(_){}
  if(wvFull)wvUnfull();else{render();wvPlace()}}
/* a step back, so that Back afterwards does not open it again */
function wvUnfull(){
  if(!wvFull||wvLeaving)return;
  /* from: also after a reload */
  if(!wvInApp&&!/^#\/watch\/item\/[^/]+$/.test((history.state||{}).from||"")){wvGo("item/"+wvId,true);return}
  /* the step comes a moment later: a second press before it must not go back twice, also on a slow device */
  wvLeaving=true;wvBacked(()=>{wvLeaving=false},4000);history.back()}
/* that step lands on the page of the item it was opened from; what is open now may be the next one, and it stays */
function wvOutOfFull(k){
  if(!wvFull||!/^watch:item\/[^/]+$/.test(k))return false;
  wvGo("item/"+wvId,true);return true}
function wvFullPaint(){
  if(!wvFull){const big=wvBig;wvBig=wvInApp=false;if(big&&document.fullscreenElement===document.documentElement)document.exitFullscreen().catch(()=>{})}
  if(document.body.classList.contains("wv-full")===wvFull)return;
  document.body.classList.toggle("wv-full",wvFull);wvFit();wvPlace()}
/* the phone's keyboard makes the screen shorter: the writing stays above it */
function wvFit(){const v=window.visualViewport;if(wvFull&&v)document.documentElement.style.setProperty("--wv-vh",v.height/ctZoom()+"px");else document.documentElement.style.removeProperty("--wv-vh");
  /* a phone on its side, or with its keyboard open */
  document.body.classList.toggle("wv-low",wvFull&&(v?v.height:innerHeight)<540);
  if(wvPid)wvPlace()}
if(window.visualViewport)visualViewport.addEventListener("resize",()=>{if(wvFull){wvFit();wvPlace()}});
document.addEventListener("fullscreenchange",()=>{if(wvBig&&!document.fullscreenElement){wvBig=false;if(!wvCovered())wvUnfull()}});
/* asked before any window has closed itself: the same Escape does not also leave the full screen */
addEventListener("keydown",e=>{if(e.key==="Escape")wvEsc=wvFull&&!wvCovered()&&!menuEl},true);
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&wvEsc&&wvFull&&!e.defaultPrevented)wvUnfull()});

/* the window of a new link, with the open list chosen: from the page's button, and from a phone's «+» (07_shell_nav.js) */
function wvAddOpen(){if(weekWait("watch")){toast("جارٍ التحميل…");return}if(wvList)wvAddList=wvList==="none"?"":wvList;wvShow({kind:"add"})}

/* ---------- the player's controls, under it and in the small player. Spotify's has its own, and takes no orders without its script */
function wvControls(k){
  const b=(id,name,x="")=>`<button type="button" data-wv-do="${esc(id)}" aria-label="${name}" title="${name}" ${x}>${wvIcon(id)}</button>`;
  return `<div class="wv-ctl" dir="ltr" role="group" aria-label="التحكم في المشغل">${k==="list"?b("prev","الفيديو السابق"):""}${b("back","ترجيع 10 ثوانٍ")}${b("play","تشغيل")}${b("fwd","تقديم 10 ثوانٍ")}${k==="list"?b("next","الفيديو التالي"):""}
    <span class="wv-time" data-wv-time></span><span class="wv-ctl2">${b("mute","كتم الصوت").replace(/<svg.*<\/svg>/,wvIcon("sound"))}<input type="range" id="wv-vol" min="0" max="100" step="5" value="100" aria-label="مستوى الصوت">
    <button type="button" class="wv-rate" data-wv-rates="1" aria-haspopup="menu" aria-label="سرعة التشغيل">1×</button>
    <button type="button" data-wv-loop="1" aria-label="تكرار" title="تكرار" aria-pressed="false">${wvIcon("loop")}</button></span></div>`}
/* written only where something changed: each write is seen by the observer in 52_player.js */
function wvCtl(){
  const v=wvItem();if(!v)return;
  const set=(b,k,x)=>{if(b.getAttribute(k)!==x)b.setAttribute(k,x)},sign=(b,k)=>{if(b.wvSign!==k){b.wvSign=k;b.innerHTML=wvIcon(k)}};
  document.querySelectorAll("[data-wv-do=play]").forEach(b=>{sign(b,wvOn?"pause":"play");const n=wvOn?"إيقاف مؤقت":"تشغيل";set(b,"aria-label",n);set(b,"title",n)});
  document.querySelectorAll("[data-wv-do=mute]").forEach(b=>{sign(b,wvMute?"muted":"sound");set(b,"aria-pressed",String(wvMute))});
  const bar=document.querySelector("#view .wv-ctl");if(!bar||wvId!==wvPid)return;
  const t=bar.querySelector("[data-wv-time]"),now=wvClock(wvTime)+(wvDur?" / "+wvClock(wvDur):"");if(t.textContent!==now)t.textContent=now;
  const vol=bar.querySelector("#wv-vol"),n=String(wvMute?0:wvVol);if(focusEl()!==vol&&vol.value!==n)vol.value=n;
  const r=bar.querySelector("[data-wv-rates]");if(r.textContent!==wvRate+"×")r.textContent=wvRate+"×";
  set(bar.querySelector("[data-wv-loop]"),"aria-pressed",String(!!v.loop))}
/* the button changes at once; what the player then says corrects it */
function wvPress(k){
  if(!wvItem()){   // closed while a window was over its page
    if(wvVideo()){wvAuto=k==="play";wvStart(wvVideo())}
    return}
  if(k==="play"){wvDo(wvOn?"pauseVideo":"playVideo");wvOn=!wvOn}
  else if(k==="mute"){wvDo(wvMute?"unMute":"mute");wvMute=!wvMute;wvSoundKeep()}
  else if(k==="up"||k==="down"){   // the arrows of the keyboard, by 5 as the slider goes. Only «up» brings a muted sound back
    wvVol=Math.max(0,Math.min(100,wvVol+(k==="up"?5:-5)));if(k==="up"&&wvMute){wvMute=false;wvDo("unMute")}wvDo("setVolume",wvVol);wvSoundKeep()}
  else if(k==="prev"||k==="next"){wvWant=null;wvDo(k==="prev"?"previousVideo":"nextVideo")}
  else{
    wvTime=Math.max(0,wvTime+(k==="back"?-10:10));if(wvDur)wvTime=Math.min(wvTime,wvDur);
    /* the player does not listen yet: it is told the new minute with the place it will be given */
    wvTo=null;if(wvWant)wvWant.pos=wvTime;
    if(wvCue)wvCue.startSeconds=Math.floor(wvTime);else wvDo("seekTo",wvTime,true)}
  wvCtl()}

/* ---------- menus */
function wvLine(attr,name,on){return `<button type="button" class="wv-line" role="${on===undefined?"menuitem":"menuitemradio"}" ${on===undefined?"":`aria-checked="${on}"`} ${attr}><span dir="auto">${esc(name)}</span>${on?'<b class="ck" aria-hidden="true">✓</b>':""}</button>`}
function wvMenu(b){
  const x=watchList.find(v=>v.id===b.dataset.wvMenu);if(!x)return;
  const id=`="${esc(x.id)}"`;
  openMenu(b,wvLine("data-wv-pin"+id,x.pin?"إلغاء التثبيت":"تثبيت")+wvLine("data-wv-move"+id,"تغيير القائمة")+wvLine("data-wv-ren"+id,"إعادة التسمية")
    +(wvHears(x.list)?wvLine("data-wv-page"+id,"فتح الصفحة والملاحظات"):wvLine("data-wv-done"+id,x.done?"الإرجاع إلى القائمة":"تم الإنهاء"))+wvLine("data-wv-ext"+id,"الفتح في "+(wvKind(x)==="spotify"?"Spotify":"YouTube"))+wvLine("data-wv-del"+id,"حذف"),"خيارات")}
/* b: the button the menu hangs on: the row's own, not the line of the menu that has just closed */
function wvMoveMenu(b,id){
  const x=watchList.find(v=>v.id===id);if(!x)return;
  const cur=wvListOf(x);wvMoving=id;
  openMenu(b,wvLists.map(l=>wvLine(`data-wv-to="${esc(l.id)}"`,l.title,l.id===cur)).join("")+wvLine('data-wv-to=""',"بدون قائمة",!cur)+wvLine('data-wv-tonew="1"',"قائمة جديدة…"),"القائمة")}
function wvListMenu(b){
  const id=b.dataset.wvLmenu,i=wvLists.findIndex(l=>l.id===id);if(i<0)return;
  const at=`="${esc(id)}"`;
  openMenu(b,wvLine("data-wv-lren"+at,"إعادة التسمية")+wvLine("data-wv-lkind"+at,wvHears(id)?"جعلها قائمة مشاهدة":"جعلها قائمة استماع")+(i?wvLine('data-wv-lmove="-1"',"نقل القائمة للأمام"):"")+(i<wvLists.length-1?wvLine('data-wv-lmove="1"',"نقل القائمة للخلف"):"")+wvLine("data-wv-ldel"+at,"حذف القائمة، مع بقاء روابطها"),"خيارات القائمة")}

/* ---------- the window: adding links, or a name (of a new list, a list, an item) */
function wvShow(win){
  closeMenu(true);   // or it closes a moment later, and takes the focus back from the box
  const el=document.querySelector("#wv-ov");wvWin={...win,opener:win.opener||document.activeElement};wvErr="";
  const add=win.kind==="add",name=win.kind==="list"?"قائمة جديدة":"إعادة التسمية";
  el.innerHTML=`<form class="wv-win" role="dialog" aria-modal="true" aria-label="${add?"إضافة رابط":name}" autocomplete="off"><h3>${add?"إضافة رابط":name}</h3>
    ${add?`<label class="wv-lab" for="wv-url">الرابط من YouTube أو Spotify</label><input id="wv-url" dir="auto" inputmode="url" value="${esc(wvAdd)}" placeholder="الصق الرابط هنا">
      <div class="wv-found" aria-live="polite" hidden></div><p class="wv-err" role="alert" hidden></p>
      <div class="wv-lab">القائمة</div><div class="wv-picks"></div>`
    :`<input id="wv-name" dir="auto" maxlength="${win.kind==="name"?200:40}" value="${esc(win.val||"")}" placeholder="${win.kind==="name"?"الاسم":"مثل: قرآن، تعليم، موسيقى"}" aria-label="الاسم"><p class="wv-err" role="alert" hidden></p>${win.kind==="list"?`<div class="wv-seg wv-kinds" role="group" aria-label="نوع القائمة"><button type="button" data-wv-kind="watch" aria-pressed="true">للمشاهدة</button><button type="button" data-wv-kind="listen" aria-pressed="false">${wvIcon("listen")}للاستماع</button></div>`:""}`}
    <div class="wv-foot"><button type="submit" class="btn primary">${add?"إضافة":"حفظ"}</button><button type="button" class="btn" data-wv-winshut="1">إلغاء</button></div></form>`;
  el.hidden=false;if(add){wvPicks();wvLook()}
  const f=el.querySelector("input");f.focus();if(!add)f.select()}
/* then: what goes to another page. Closing takes back the window's step in the history, and that comes a moment later (14_layout_routes.js) */
function wvShut(then){
  const el=document.querySelector("#wv-ov");if(el.hidden){if(then)then();return}
  const o=wvWin&&wvWin.opener;wvWin=null;el.hidden=true;el.innerHTML="";
  const f=o&&(document.contains(o)?o:o.dataset&&wvTwin(o,document)||$("#view-title"));if(f&&f.focus)f.focus({preventScroll:true});
  if(then)wvBacked(then)}
/* after the step back that is on its way, or soon when there is none */
function wvBacked(then,most=400){
  let went=false;const go=()=>{if(went)return;went=true;removeEventListener("popstate",go);then()};
  addEventListener("popstate",go);setTimeout(go,most)}
function wvSaid(t){wvErr=t;const p=document.querySelector("#wv-ov .wv-err");if(p){p.textContent=t;p.hidden=!t}}
function wvPicks(){
  const at=document.querySelector("#wv-ov .wv-picks");if(!at)return;
  if(wvAddList&&!wvLists.some(l=>l.id===wvAddList))wvAddList="";
  const chip=(id,name)=>`<button type="button" class="chip" data-wv-pick="${esc(id)}" aria-pressed="${id===wvAddList}" dir="auto">${esc(name)}</button>`;
  at.innerHTML=wvLists.map(l=>chip(l.id,l.title)).join("")+chip("","بدون قائمة")+(wvWin.typing?`<input id="wv-newlist" dir="auto" maxlength="40" placeholder="اسم القائمة الجديدة" aria-label="اسم القائمة الجديدة">`:`<button type="button" class="chip wv-new" data-wv-newin="1">${wvIcon("plus")}قائمة جديدة</button>`)}
async function wvPickNew(){
  const i=document.querySelector("#wv-newlist");if(!i||!i.value.trim()||i.disabled)return !i||!i.value.trim();
  i.disabled=true;const id=await wvNewList(i.value);
  if(!id){i.disabled=false;return false}
  wvAddList=id;if(wvWin){wvWin.typing=false;wvPicks();const u=document.querySelector("#wv-url");if(u)u.focus()}
  return true}
/* what the pasted link is, before it is added */
async function wvLook(){
  const at=document.querySelector("#wv-ov .wv-found");if(!at)return;
  const got=[...new Map(wvAdd.split(/\s+/).map(w=>wvParse(w)).filter(Boolean).map(p=>[p.id,p])).values()];
  const show=(name,row)=>{at.hidden=false;at.innerHTML=(row?wvThumb(row):"")+`<b dir="auto">${esc(name)}</b>`};
  if(!got.length){at.hidden=true;at.innerHTML="";return}
  if(got.length>1){show(`${got.length} روابط`);return}
  const p=got[0],row={kind:p.kind==="video"?undefined:p.kind,ref:p.ref,ytId:p.ytId||""},words=wvAdd;
  show("جارٍ التعرف على الرابط…",row);
  const about=await wvAbout(p.id,row);
  if(wvAdd===words&&document.contains(at))show(about&&about.title||wvTitle(row),{...row,...about})}
async function wvSubmit(){
  const w=wvWin;if(!w||w.busy)return;w.busy=true;
  try{
    if(w.kind==="add"){if(await wvPickNew()&&wvWin===w)await wvAddLinks();return}
    const name=document.querySelector("#wv-name").value.trim();
    if(!name){wvSaid("اكتب اسمًا أولًا.");return}
    if(w.kind==="list"){
      const hear=!!document.querySelector('#wv-ov [data-wv-kind="listen"][aria-pressed="true"]');
      if(hear&&wvLists.some(l=>l.title===name.replace(/\s+/g," ").slice(0,40)&&l.listen!==true)){wvSaid("توجد قائمة مشاهدة بهذا الاسم. غيّر نوعها من خيارات القائمة.");return}
      const id=await wvNewList(name,hear);if(id&&wvWin===w)wvShut(()=>{if(w.item)wvMoveTo(w.item,id);else wvGo("list/"+id)});return}
    if(w.kind==="ren"&&wvLists.some(l=>l.id!==w.id&&l.title===name)){wvSaid("توجد قائمة بهذا الاسم.");return}
    try{await wvCol().doc(w.id).update({title:name})}catch(_){wvSaid("تعذّر الحفظ. أعد المحاولة.");return}
    if(wvWin===w)wvShut()
  }finally{w.busy=false}}
document.addEventListener("submit",e=>{if(e.target.closest("#wv-ov")){e.preventDefault();wvSubmit()}});
document.addEventListener("mousedown",e=>{if(e.target.id==="wv-ov"){e.preventDefault();wvShut()}});
document.addEventListener("keydown",e=>{
  if(!wvWin)return;
  if(e.key==="Escape"){e.preventDefault();wvShut();return}
  if(e.key==="Enter"&&e.target.id==="wv-newlist"){e.preventDefault();wvPickNew();return}
  if(e.key!=="Tab")return;
  const l=[...document.querySelectorAll("#wv-ov button,#wv-ov input")].filter(x=>!x.disabled),i=l.indexOf(document.activeElement);
  if(e.shiftKey?i<=0:i===l.length-1){e.preventDefault();l[e.shiftKey?l.length-1:0].focus()}});

/* ---------- presses */
document.addEventListener("click",e=>{
  const b=e.target.closest("button");if(!b)return;
  const d=b.dataset,has=k=>d[k]!==undefined,v=wvVideo(),line=!!b.closest(".pop"),anchor=line&&menuAnchor||b;
  if(has("wvOpen")){const x=watchList.find(y=>y.id===d.wvOpen);if(x&&wvHears(x.list))wvListen(x);else wvOpen(d.wvOpen,has("wvPlay"))}
  else if(has("wvPage"))wvOpen(d.wvPage);
  else if(has("wvKind"))document.querySelectorAll("#wv-ov [data-wv-kind]").forEach(k=>k.setAttribute("aria-pressed",String(k===b)));
  else if(has("wvLkind"))wvListKind(d.wvLkind);
  else if(has("wvHome")){const st=history.state||{};if(st.v&&st.from==="#/watch")history.back();else wvGo("")}
  else if(has("wvGo"))wvGo(d.wvGo);
  else if(has("wvBack"))wvGoUp(v);
  else if(has("wvPrev")||has("wvNext")){
    if(!d.to)return;
    const at=has("wvNext")?["next","prev"]:["prev","next"];wvOpen(d.to);
    const f=at.map(k=>document.querySelector(`#wv-root [data-wv-${k}]`)).find(x=>x&&!x.disabled);if(f)f.focus({preventScroll:true})}
  else if(has("wvRetry")){wvStop();if(v)wvStart(v)}
  else if(has("wvMenu"))wvMenu(b);
  else if(has("wvMove"))wvMoveMenu(anchor,d.wvMove);
  else if(has("wvTo"))wvMoveTo(wvMoving,d.wvTo);
  else if(has("wvTonew"))wvShow({kind:"list",item:wvMoving,opener:anchor});
  else if(has("wvRen")){const x=watchList.find(y=>y.id===d.wvRen);if(x)wvShow({kind:"name",id:x.id,val:x.title||"",opener:anchor})}
  else if(has("wvExt")){const x=watchList.find(y=>y.id===d.wvExt);if(x)window.open(wvPage(x),"_blank","noopener")}
  else if(has("wvPin"))wvFlag(d.wvPin,"pin");
  else if(has("wvDone"))wvSetDone(d.wvDone);
  else if(has("wvDel"))wvRemove(d.wvDel);
  else if(has("wvNewlist"))wvShow({kind:"list"});
  else if(has("wvAdd"))wvAddOpen();
  else if(has("wvPick")){wvAddList=d.wvPick;wvWin.typing=false;wvPicks();const c=document.querySelector('#wv-ov [data-wv-pick][aria-pressed="true"]');if(c)c.focus()}
  else if(has("wvNewin")){wvWin.typing=true;wvPicks();document.querySelector("#wv-newlist").focus()}
  else if(has("wvWinshut"))wvShut();
  else if(has("wvTab")){wvTab=d.wvTab;wvShown=20;render()}
  else if(has("wvView"))wvSetView(d.wvView);
  else if(has("wvSort")){wvSort=d.wvSort;wvShown=20;wvFind()}
  else if(has("wvChan")){wvChan=d.wvChan;wvShown=20;wvFind()}
  else if(has("wvShowmore")){
    const n=wvShown;wvShown+=20;wvFind();
    /* the keyboard goes on from the first one that came, not from the button under them all */
    const c=document.querySelectorAll("#view .wv-results .wv-go")[n];if(c)c.focus({preventScroll:true})}
  else if(has("wvLmenu"))wvListMenu(b);
  else if(has("wvLren")){const l=wvLists.find(x=>x.id===d.wvLren);if(l)wvShow({kind:"ren",id:l.id,val:l.title,opener:anchor})}
  else if(has("wvLmove"))wvListMove(wvList,+d.wvLmove);
  else if(has("wvLdel"))wvListRemove(d.wvLdel);
  else if(has("wvLay"))wvSetLay(d.wvLay);
  else if(has("wvUnfull"))wvUnfull();
  else if(has("wvDo"))wvPress(d.wvDo);
  else if(has("wvLoop"))wvLoop();
  else if(has("wvRates"))openMenu(b,[.75,1,1.25,1.5,1.75,2].map(r=>wvLine(`data-wv-rate="${r}"`,r+"×",r===wvRate)).join(""),"سرعة التشغيل");
  else if(has("wvRate")){wvRate=+d.wvRate;wvDo("setPlaybackRate",wvRate);wvCtl()}
  else if(has("wvStamp"))wvStampButton();
  else if(has("wvNote"))kOpen(d.wvNote);
  else if(has("wvFull")){
    /* a window over the page closes first */
    const id=wvPid;if(wvUncover()&&wvId!==id)wvOpen(id)}
  /* its button is gone with it: the keyboard goes on from the page's title */
  else if(has("wvShut")){wvReturn=wvCovered()?wvId:"";wvStop();$("#view-title").focus({preventScroll:true})}
  else if(has("wvSkip")){const f=wvFrame();if(f)f.focus()}});
document.addEventListener("input",e=>{
  const id=e.target.id;
  if(id==="wv-url"){wvAdd=e.target.value;if(wvErr)wvSaid("");clearTimeout(wvLookT);wvLookT=setTimeout(wvLook,250)}
  else if(id==="wv-name"){if(wvErr)wvSaid("")}
  else if(id==="wv-q"){wvQ=e.target.value;wvShown=20;wvFind()}
  else if(id==="wv-vol"){wvVol=+e.target.value;if(wvMute&&wvVol){wvMute=false;wvDo("unMute")}wvDo("setVolume",wvVol);wvSoundKeep();wvCtl()}
  else if(id==="w-text")wvTyped(e.target)});
document.addEventListener("compositionstart",()=>{wvComposing=true});
document.addEventListener("compositionend",()=>{wvComposing=false;if(view==="watch"&&!wvId)render()});
