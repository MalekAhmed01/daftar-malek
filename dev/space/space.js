
"use strict";
/* The shared space (#115, 1A). Everything on the page is drawn from one answer of the database (space_state) plus a little state of its own
   (S). A change goes to the database first and shows here when the new answer comes back, so what a person sees is what is saved. */
const SB_URL=@@url@@, SB_KEY=@@key@@, SB_SESS="daftar-space-session";
@@session@@

const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const bdi=s=>`<bdi>${esc(s)}</bdi>`;
const okLink=u=>typeof u==="string"&&/^https?:\/\/\S+$/i.test(u);
const $=id=>document.getElementById(id);
const POLL=4000, POLL_MAX=30000, LAST="daftar-space-last";
const S={screen:"load",view:{v:"clients"},tab:"open",sp:null,list:[],off:false,busy:false};

/* ---------- talking to the database ---------- */
class Refused extends Error{}   // message = one word: a reason from schema.sql, or net / auth / server
async function answer(r){
  if(r.ok)return r.status===204?null:r.json().catch(()=>null);
  const j=await r.json().catch(()=>null);
  throw new Refused(r.status===429||r.status>=500?"server":j&&ERR[j.message]?j.message:"server")}
async function rpc(fn,args){
  let r;try{r=await sbRest("rpc/"+fn,{method:"POST",body:JSON.stringify(args||{}),signal:AbortSignal.timeout(15000)})}
  catch(e){throw new Refused(e.message==="auth"?"auth":"net")}
  return answer(r)}
/* the one call that works before signing in: what does this invite say? */
async function peek(token){
  let r;try{r=await fetch(SB_URL+"/rest/v1/rpc/space_invite_peek",{method:"POST",cache:"no-store",headers:{"apikey":SB_KEY,"Content-Type":"application/json"},body:JSON.stringify({p_token:token}),signal:AbortSignal.timeout(15000)})}
  catch(_){throw new Refused("net")}
  return answer(r)}
const ERR={
  net:"ما اتحفظش، مفيش نت. اللي كتبته لسه مكانه، جرّب تاني.",
  server:"ما اتحفظش، فيه مشكلة عندنا. جرّب تاني كمان شوية.",
  auth:"سجّل دخول تاني عشان تكمّل.",
  changed:"ده اتعدّل من ساعة ما فتحته، فما اتحفظش. بصّ على الجديد وجرّب تاني.",
  gone:"ده مبقاش موجود.",
  not_yours:"ده على حد تاني، هو اللي يعدّله.",
  not_owner:"ده لصاحب المساحة بس.",
  not_member:"مبقتش في المساحة دي.",
  name_taken:"الاسم ده موجود قبل كده. اكتب اسم مختلف.",
  bad_text:"الاسم فاضي أو طويل أوي.",
  bad_deal:"راجع الاتفاق: العدد من 1 لـ999، والنهاية بعد البداية، واللينك يبدأ بـ https.",
  bad_item:"راجع الاسم والميعاد.",bad_who:"اللي اخترته مبقاش في المساحة.",bad_stage:"المرحلة دي مش مظبوطة.",
  has_open:"فيه شغل مفتوح على غيرك عند العميل ده. يتقفل الأول.",
  finished:"رجّعها للمفتوح الأول وبعدين أرشفها.",
  invite_dead:"اللينك ده مبقاش شغال. اطلب لينك جديد.",
  full:"المساحة كملت 10.",too_many:"وصلت لأكبر عدد مساحات."};

/* ---------- live: ask «anything after rev?» while the page is on screen ---------- */
let pullT=null,pulling=null,wait=POLL,day="";
async function pullOnce(){
  const id=S.sp?S.sp.id:S.want;
  try{
    if(!id)return;
    if(!sbSess||sbSess.user.id!==S.uid){location.reload();return}   // another tab signed out, or in as someone else
    const n=await rpc("space_state",{p_space:id,p_rev:S.sp?S.sp.rev:null});
    if(n&&(!S.sp||(n.id===S.sp.id&&n.rev>S.sp.rev)))S.sp=n;
    S.off=false;wait=POLL}
  catch(e){
    if(e.message==="not_member"){S.sp=null;S.want=null;S.screen="out"}
    else if(e.message==="auth"){S.screen="login";S.note=ERR.auth}
    else{S.off=true;wait=Math.min(wait*2,POLL_MAX)}}
  const t=today(),key=JSON.stringify([S.sp&&S.sp.rev,S.off,S.screen,t]);
  if(key!==day){day=key;render()}}
/* fresh=true: after a save, an answer that was already on its way may be from before it, so ask again */
async function pull(fresh){
  if(pulling){await pulling;if(!fresh)return}
  clearTimeout(pullT);
  pulling=pullOnce();await pulling;pulling=null;
  clearTimeout(pullT);if(S.screen==="space"&&!document.hidden)pullT=setTimeout(pull,wait)}
document.addEventListener("visibilitychange",()=>{if(S.screen!=="space")return;if(document.hidden)clearTimeout(pullT);else pull()});
addEventListener("online",()=>{if(S.screen==="space")pull()});

/* ---------- dates and words ---------- */
const MONTHS=["يناير","فبراير","مارس","أبريل","مايو","يونيو","يوليو","أغسطس","سبتمبر","أكتوبر","نوفمبر","ديسمبر"];
const cairo=d=>new Intl.DateTimeFormat("en-CA",{timeZone:"Africa/Cairo",year:"numeric",month:"2-digit",day:"2-digit"}).format(d);
const today=()=>cairo(new Date());   // the database counts days in Cairo too, so both partners see one number
const utc=s=>Date.UTC(+s.slice(0,4),+s.slice(5,7)-1,+s.slice(8,10));
const diff=(a,b)=>Math.round((utc(b)-utc(a))/864e5);
const plus=(s,n)=>new Date(utc(s)+n*864e5).toISOString().slice(0,10);
const date=s=>`${+s.slice(8,10)} ${MONTHS[+s.slice(5,7)-1]}${s.slice(0,4)===today().slice(0,4)?"":" "+s.slice(0,4)}`;
const near=s=>({"-1":"امبارح","0":"النهارده","1":"بكره"}[diff(today(),s)]||date(s));
const num=(x,one,two,few,many)=>x===1?one:x===2?two:x%100>=3&&x%100<=10?x+" "+few:x+" "+many;
const videos=n=>num(n,"فيديو واحد","فيديوهين","فيديوهات","فيديو");
const STAGE={todo:"لسه",doing:"شغال",draft:"درافت",changes:"تعديلات",delivered:"اتسلم",done:"خلصت"};
const CUR={EGP:"جنيه",USD:"دولار",SAR:"ريال سعودي",AED:"درهم",KWD:"دينار كويتي",QAR:"ريال قطري",EUR:"يورو"};

/* ---------- what the answer means ---------- */
const member=id=>S.sp.members.find(m=>m.id===id);
const active=()=>S.sp.members.filter(m=>!m.removed);
const isOwner=()=>{const m=member(S.sp.me);return !!m&&m.role==="owner"};
const and=L=>L.join(" و");
const nameOf=id=>{const m=member(id);return m?bdi(m.name)+(m.removed?" (خرج)":""):"حد"};
const names=ids=>and(ids.map(nameOf));
const onMe=i=>i.assignees.includes(S.sp.me);
const canEdit=i=>onMe(i)||!i.assignees.some(a=>{const m=member(a);return m&&!m.removed});
const finished=i=>i.stage==="delivered"||i.stage==="done";
const byDue=(a,b)=>(a.due_on||"9999").localeCompare(b.due_on||"9999");
const openOf=c=>S.sp.items.filter(i=>i.client_id===c&&!finished(i)).sort(byDue);
const doneOf=c=>S.sp.items.filter(i=>i.client_id===c&&finished(i)).sort((a,b)=>b.done_at.localeCompare(a.done_at));
const dealOf=c=>S.sp.deals.find(d=>d.client_id===c);
/* only videos that reached «اتسلم» count, from the agreement's first day; deal_id = already counted in an agreement that was closed */
function counts(d){const done=S.sp.items.filter(i=>i.client_id===d.client_id&&i.stage==="delivered"&&!i.deal_id&&i.done_on>=d.starts_on).length;
  return {done,left:Math.max(0,d.count-done)}}
function span(d){
  const end=plus(d.ends_on,1),m=(+end.slice(0,4)-+d.starts_on.slice(0,4))*12+(+end.slice(5,7)-+d.starts_on.slice(5,7));
  return m>0&&end.slice(8)===d.starts_on.slice(8)?num(m,"شهر","شهرين","شهور","شهر"):num(diff(d.starts_on,d.ends_on)+1,"يوم واحد","يومين","أيام","يوم")}
/* «عشان نلحق الميعاد»: silent about speed while the work is ahead of the calendar */
function pace(d){
  const {done,left}=counts(d),t=today(),days=diff(t,d.ends_on),all=diff(d.starts_on,d.ends_on)+1;
  if(!left)return "الاتفاق خلص كله.";
  if(t<d.starts_on)return "بيبدأ "+near(d.starts_on)+".";
  if(days<0)return "الميعاد عدّى، وفاضل "+videos(left)+".";
  if(days===0)return "النهارده آخر يوم، وفاضل "+videos(left)+".";
  if(done>=Math.floor(d.count*(all-days)/all))return "ماشيين على الميعاد.";
  const every=Math.floor(days/left);
  return "عشان نلحق الميعاد: "+(every>1?"فيديو كل "+num(every,"","يومين","أيام","يوم"):every===1?"فيديو كل يوم":videos(Math.ceil(left/days))+" في اليوم")+"."}
const dueText=i=>{if(!i.due_on)return "من غير ميعاد";const w=i.kind==="video"?"تسليم ":"ديدلاين ";
  return i.due_on<today()&&!finished(i)?`<span class="red">${w+near(i.due_on)}، متأخر</span>`:w+near(i.due_on)};
const priceText=d=>d.price==null?"":Number(d.price).toLocaleString("en-US")+" "+(CUR[d.currency]||"");
const dealLine=d=>`${videos(d.count)}، من ${date(d.starts_on)} لحد ${date(d.ends_on)}${d.price==null?"":"، "+priceText(d)}`;

/* ---------- drawing ---------- */
const I={down:'<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>',
  go:'<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg>',
  back:'<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>',
  logo:n=>`<svg class="logo" viewBox="0 0 64 64" width="${n}" height="${n}" aria-hidden="true"><rect class="bk" x="10" y="5" width="44" height="54" rx="10"/><path class="rb" d="M17 5h8v15l-4-3.2-4 3.2z"/><path class="mk" d="M18 36l7 7 12.5-15" fill="none" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/></svg>`};
const btn=(act,label,o={})=>`<button type="button" class="${o.cls||"btn"}" data-do="${act}"${o.id?` data-id="${esc(o.id)}"`:""}${o.x||""}>${label}</button>`;
/* «sure?» in place, before anything that takes something away from other people */
const ask=(key,label,q,yes)=>S.ask===key?`<span class="row"><span class="grow">${q}</span>${btn("yes",yes,{cls:"btn red",id:key})}${btn("no","لأ")}</span>`:btn("ask",label,{cls:"link red",id:key});

const loginForm=(label)=>`<form class="stack" id="f-login" data-form="login">
  <label>إيميلك<input name="email" type="email" dir="ltr" autocomplete="username" required></label>
  <label>الباسورد<input name="pw" type="password" dir="ltr" autocomplete="current-password" required></label>
  <button class="btn main">${label}</button></form>`;
const nameField=`<label>اسمك، زي ما شريكك يعرفك<input name="me" maxlength="40" autocomplete="given-name" required></label>`;
const note=()=>S.note?`<p class="warn" role="alert">${S.note}</p>`:"";
const SCREEN={
  load:()=>`<main class="page"><p class="muted">بيفتح…</p></main>`,
  error:()=>`<main class="page narrow">${I.logo(56)}<h1 tabindex="-1">مش عارفين نفتح المساحة</h1><p>اتأكد من النت وجرّب تاني. شغلكم محفوظ زي ما هو.</p>${btn("retry","جرّب تاني",{cls:"btn main"})}</main>`,
  login:()=>`<main class="page narrow">${I.logo(56)}<div><h1 tabindex="-1">مساحة مشتركة</h1><p class="muted">عملاء واتفاقات وشغل، ليك إنت وشريكك.</p></div>${note()}${loginForm("ادخل")}<p class="sm">معندكش حساب؟ اطلبه من اللي دعاك.</p></main>`,
  out:()=>`<main class="page narrow">${I.logo(56)}<h1 tabindex="-1">مبقتش في المساحة دي</h1><p>صاحب المساحة شالك منها أو قفلها. لو ده غلط، اطلب منه لينك جديد.</p>${btn("retry","تمام",{cls:"btn main"})}</main>`,
  invite:()=>{const v=S.invite.info;
    if(!v)return `<main class="page narrow">${I.logo(56)}<h1 tabindex="-1">اللينك ده مبقاش شغال</h1><p>يا إما اتستخدم، يا إما اتلغى، يا إما وقته عدّى. اطلب لينك جديد من اللي بعتهولك.</p>${btn("home","ادخل بحسابي")}</main>`;
    return `<main class="page narrow">${I.logo(56)}<div><p class="muted">${bdi(v.by)} بيدعوك لمساحة</p><h1 tabindex="-1">${bdi(v.space)}</h1></div>
      <div class="list"><div class="item"><b>هتشوف وتكتب في</b><span class="muted">عملاء المساحة دي، واتفاقاتها وفيديوهاتها وتاسكاتها</span></div>
      <div class="item"><b>مش هتشوف</b><span class="muted">أي حاجة تانية من دفتر ${bdi(v.by)}، وهو مش هيشوف دفترك</span></div></div>${note()}
      ${sbSess?`<form class="stack" id="f-join" data-form="join">${nameField}<button class="btn main">ادخل المساحة</button><p class="sm">داخل بحساب ${bdi(sbSess.user.email)}. ${btn("logout","مش إنت؟",{cls:"link"})}</p></form>`
        :`${loginForm("كمّل")}<p class="sm">الحساب عشان كل واحد فيكم يعرف مين كتب إيه. معندكش حساب؟ اطلبه من ${bdi(v.by)}.</p>`}
      <p class="sm">الدعوة دي ليك إنت بس، وشغالة لحد ${date(cairo(new Date(v.expires_at)))}.</p></main>`},
  create:()=>`<main class="page narrow">${I.logo(56)}<div><h1 tabindex="-1">اعمل مساحة مشتركة</h1><p class="muted">مكان واحد فيه عملاءكم واتفقتوا على إيه وفاضل إيه. بعدها تبعت لينك لشريكك.</p></div>${note()}
    <form class="stack" id="f-create" data-form="create"><label>اسم المساحة<input name="name" maxlength="80" placeholder="مثلًا: شغل الفيديوهات" required></label>${nameField}<button class="btn main">اعمل المساحة</button></form>
    <p class="sm">حد دعاك؟ افتح اللينك اللي بعتهولك. ${btn("logout","اخرج من الحساب",{cls:"link"})}</p></main>`,
  space:()=>`<main class="page">${S.off?`<p class="warn" id="off" role="alert">مش متصل. اللي قدامك آخر نسخة وصلت، والجديد هيبان أول ما النت يرجع.</p>`:""}${S.view.v==="client"?clientPage():homePage()}</main>`};

function homePage(){
  const c=S.sp.clients,me=S.view.v==="mine";
  return `<header class="top" id="top">${I.logo(40)}<div class="grow"><h1 tabindex="-1">${bdi(S.sp.name)}</h1><p class="sm">${c.length?num(c.length,"عميل واحد","عميلين","عملاء","عميل"):"لسه مفيش عملاء"} · ${active().length>1?"مساحة مشتركة":"إنت لوحدك لحد دلوقتي"}</p></div>
    ${S.list.length>1?`<label class="sm">المساحة<select data-pick="space">${S.list.map(s=>`<option value="${esc(s.id)}"${s.id===S.sp.id?" selected":""}>${esc(s.name)}</option>`).join("")}</select></label>`:""}
    ${btn("panel","الأعضاء واللينك",{x:` aria-expanded="${!!S.panel}"`})}</header>
  ${S.panel?panel():""}
  <nav class="tabs" id="tabs" aria-label="أجزاء المساحة"><a href="#/"${me?"":' aria-current="page"'}>العملاء</a><a href="#/mine"${me?' aria-current="page"':""}>اللي عليّا</a></nav>
  ${me?minePage():`<section id="clients" aria-label="العملاء">${c.length?"":`<p class="muted">ضيف أول عميل، واكتب اتفقتوا معاه على كام فيديو ولحد إمتى.</p>`}<div class="list">${c.map(clientRow).join("")}</div>
    <form class="add" id="f-client" data-form="client"><input name="name" aria-label="اسم العميل الجديد" placeholder="ضيف عميل…" maxlength="120" required><button class="btn main">ضيف</button></form>
    <p class="sm">العميل اللي هنا بيشوفه كل اللي في المساحة. الخاص بيك خليه في دفترك.</p></section>`}`}
function clientRow(c){
  const d=dealOf(c.id),o=openOf(c.id),nx=o[0],n=d&&counts(d);
  return `<a class="client" id="c-${esc(c.id)}" href="#/c/${esc(c.id)}"><span><b>${bdi(c.name)}</b><span class="sm">${d?`${videos(d.count)} في ${span(d)}`:"من غير اتفاق مكتوب"} · ${o.length?num(o.length,"حاجة واحدة مفتوحة","حاجتين مفتوحين","حاجات مفتوحة","حاجة مفتوحة"):"مفيش حاجة مفتوحة"}</span></span>
    <span>${d?`<span class="split"><span>اتسلم ${n.done} من ${d.count}</span><span>${n.left?"فاضل "+n.left:"خلص"}</span></span><progress max="${d.count}" value="${Math.min(n.done,d.count)}" aria-hidden="true"></progress>`:"من غير عدد"}</span>
    <span class="grow2"><span class="sm">الجاي</span><br>${nx?`${bdi(nx.title)} · على ${names(nx.assignees)}، ${dueText(nx)}`:"مفيش حاجة مكتوبة"}</span><span class="go">افتح شغله${I.go}</span></a>`}
function minePage(){
  const L=S.sp.items.filter(i=>onMe(i)&&!finished(i)).sort(byDue);
  return `<section id="mine"><h2>اللي عليّا في كل العملاء</h2><div class="list">${L.map(i=>{const others=i.assignees.filter(a=>a!==S.sp.me),c=S.sp.clients.find(x=>x.id===i.client_id);
    return `<div class="item" id="i-${esc(i.id)}"><div class="row"><div class="grow"><b>${bdi(i.title)}</b><span class="sm"><a href="#/c/${esc(c.id)}">${bdi(c.name)}</a> · ${dueText(i)} · ${others.length?"عليك إنت و"+names(others):STAGE[i.stage]}</span></div>${finishBtn(i,"btn")}</div></div>`}).join("")}</div>
    ${L.length?"":`<p class="muted">مفيش حاجة عليك دلوقتي.</p>`}</section>`}
const finishBtn=(i,cls="btn main")=>btn("finish",i.kind==="video"?"اتسلم":"خلصت",{cls,id:i.id,x:` aria-label="${i.kind==="video"?"اتسلم":"خلصت"}: ${esc(i.title)}"`});

function panel(){
  const own=isOwner(),open=S.sp.invite&&new Date(S.sp.invite.expires_at)>new Date(),until=open?date(cairo(new Date(S.sp.invite.expires_at))):"";
  return `<section class="card cols" id="panel" aria-label="الأعضاء واللينك"><div><h2>اللي في المساحة</h2>${active().map(m=>`<div class="who" id="m-${esc(m.id)}"><span class="grow">${bdi(m.name)} <span class="sm">${m.role==="owner"?"صاحب المساحة":"شريك، من "+date(cairo(new Date(m.joined_at)))}${m.id===S.sp.me?" · إنت":""}</span></span>
      ${own&&m.id!==S.sp.me?ask("member:"+m.id,"شيله",`${bdi(m.name)} مش هيشوف المساحة بعدها، وشغله هيفضل باسمه.`,"أيوه، شيله"):""}</div>`).join("")}
      ${own?`<div class="who">${ask("space","امسح المساحة","هتختفي عندك وعند كل اللي فيها.","أيوه، امسحها")}</div>`:""}</div>
    ${own?`<div><h2>لينك الدعوة</h2>${S.link&&open?`<p class="sm">لشخص واحد، وشغال لحد ${until}. لازم يدخل بحساب.</p><input id="link" aria-label="لينك الدعوة" dir="ltr" readonly value="${esc(S.link)}">
        <div class="row">${btn("copy","انسخ اللينك",{cls:"btn main"})}${btn("unlink","الغي اللينك",{cls:"link red"})}</div>`
      :open?`<p class="sm">فيه لينك شغال لحد ${until}. اللينك بيبان مرة واحدة بس، فلو ضاع اعمل جديد والقديم هيتلغي.</p><div class="row">${btn("invite","اعمل لينك جديد",{cls:"btn main"})}${btn("unlink","الغي اللينك",{cls:"link red"})}</div>`
      :`<p class="sm">لشخص واحد، وبيشتغل 7 أيام. لازم يدخل بحساب.</p>${btn("invite","اعمل لينك دعوة",{cls:"btn main"})}`}</div>`:""}
    <div><h2>حسابي</h2><p class="sm"><bdi>${esc(sbSess&&sbSess.user.email)}</bdi></p><form class="add" id="f-pw" data-form="pw"><input name="pw" type="password" dir="ltr" minlength="8" autocomplete="new-password" aria-label="باسورد جديد، 8 حروف على الأقل" placeholder="باسورد جديد" required><button class="btn">غيّره</button></form>${btn("logout","اخرج من الحساب",{cls:"link"})}</div></section>`}

function clientPage(){
  const c=S.sp.clients.find(x=>x.id===S.view.id);
  const back=`<a class="link" href="#/">${I.back}كل العملاء</a>`;
  if(!c)return `<header id="top">${back}<h1 tabindex="-1">العميل ده مش موجود</h1><p class="muted">ممكن يكون اتأرشف.</p></header>`;
  const o=openOf(c.id),f=doneOf(c.id),d=dealOf(c.id),v=o.filter(i=>i.kind==="video"),t=o.filter(i=>i.kind==="task"),un=d?Math.max(0,counts(d).left-v.length):0;
  return `<header id="top">${back}<div class="row"><h1 class="grow" tabindex="-1">${bdi(c.name)}</h1>${btn("client","عدّل العميل",{cls:"link",x:` aria-expanded="${!!S.client}"`})}</div>
    ${S.client?`<form class="add" id="f-rename" data-form="rename"><input name="name" aria-label="اسم العميل" value="${esc(c.name)}" maxlength="120" required><button class="btn main">احفظ</button>${c.created_by===S.sp.me||isOwner()?ask("client","أرشف العميل","هيختفي هو وشغله من عند الكل.","أيوه، أرشفه"):""}</form>`:""}</header>
  ${dealCard(c,d)}
  <section id="work"><h2>كل شغل العميل</h2><div class="tabs" role="group" aria-label="اعرض">${[["open","المفتوح",o.length],["done","خلص",f.length]].map(([k,l,n])=>btn("tab",`${l} <span class="sm">${n}</span>`,{cls:"",id:k,x:` aria-pressed="${S.tab===k}"`})).join("")}</div></section>
  ${S.tab==="open"?`<div class="works" id="open"><section id="videos"><h3>الفيديوهات</h3><div class="list">${v.map(itemRow).join("")}</div>${d?`<p class="sm">${un?`لسه ${videos(un)} من الاتفاق ما اتكتبوش.`:"كل اللي فاضل في الاتفاق مكتوب."}</p>`:""}${addForm("video","ضيف فيديو…")}</section>
    <section id="tasks"><h3>التاسكات</h3><div class="list">${t.map(itemRow).join("")}</div>${addForm("task","ضيف تاسك…")}</section></div>`
  :`<section id="done" aria-label="خلص"><div class="list">${f.map(i=>`<div class="item" id="i-${esc(i.id)}"><div class="row"><div class="grow"><b>${bdi(i.title)}</b><span class="sm">${i.kind==="video"?"فيديو · اتسلم":"تاسك · خلصت"} ${near(i.done_on)} · ${nameOf(i.done_by)}</span></div>${canEdit(i)?btn("reopen","رجّعها",{cls:"link",id:i.id,x:` aria-label="رجّعها: ${esc(i.title)}"`}):""}</div></div>`).join("")}</div>${f.length?"":`<p class="muted">لسه مفيش حاجة خلصت للعميل ده.</p>`}</section>`}`}

const whoValue=i=>{const a=active();return i.assignees.length===1?i.assignees[0]:i.assignees.length===a.length&&a.every(m=>i.assignees.includes(m.id))?"all":"same"};
function whoSelect(i){
  const a=active(),v=i?whoValue(i):S.sp.me,here=v==="all"||v==="same"||a.some(m=>m.id===v);
  if(a.length<2&&here&&v!=="same")return "";
  const o=(val,l)=>`<option value="${esc(val)}"${(here?v:S.sp.me)===val?" selected":""}>${l}</option>`;
  return `<label>على مين<select name="who">${o(S.sp.me,"عليّا")}${a.filter(m=>m.id!==S.sp.me).map(m=>o(m.id,"على "+esc(m.name))).join("")}${a.length>1?o("all",a.length===2?"علينا إحنا الاتنين":"علينا كلنا"):""}${v==="same"?o("same","زي ما هي"):""}</select></label>`}
const readWho=(f,i)=>{const w=f.who?f.who.value:S.sp.me;return w==="all"?active().map(m=>m.id):w==="same"?i.assignees.filter(a=>!member(a).removed):[w]};
/* the date and the owner show up once there is a title to give them to */
const addForm=(kind,ph)=>`<form class="add" id="f-${kind}" data-form="item" data-kind="${kind}"><input name="title" aria-label="${kind==="video"?"فيديو جديد":"تاسك جديد"}" placeholder="${ph}" maxlength="200" required><button class="btn main">ضيف</button>
  ${S["typing-"+kind]?`<div class="more">${whoSelect()}<label>${kind==="video"?"التسليم":"الديدلاين"}<input type="date" name="due" min="2000-01-01" max="2099-12-31"></label></div>`:""}</form>`;
function itemRow(i){
  const mine=canEdit(i),ed=!!S.edit&&S.edit.id===i.id,st=S.stages===i.id,meta=`على ${names(i.assignees)} · ${dueText(i)}`;
  return `<div class="item" id="i-${esc(i.id)}"><div class="row"><div class="grow">${mine?btn("edit",`<b>${bdi(i.title)}</b><span class="sm">${meta} · <u>عدّل</u></span>`,{cls:"ttl",id:i.id,x:` aria-expanded="${ed}"`}):`<b>${bdi(i.title)}</b><span class="sm">${meta}</span>`}</div>
    ${mine?`<div class="row">${i.kind==="video"?btn("stages",STAGE[i.stage]+I.down,{cls:"pill",id:i.id,x:` aria-expanded="${st}" aria-label="المرحلة: ${STAGE[i.stage]}. ${esc(i.title)}"`}):""}${finishBtn(i)}</div>`:`<span class="still">${STAGE[i.stage]}</span>`}</div>
    ${st&&mine?`<div class="row stages" role="group" aria-label="وصل لإيه">${["todo","doing","draft","changes"].map(k=>btn("stage",STAGE[k],{cls:"pill",id:i.id,x:` data-to="${k}" aria-pressed="${i.stage===k}"`})).join("")}</div>`:""}
    ${ed&&mine?`<form class="grid" id="f-edit-${esc(i.id)}" data-form="edit">${S.edit.clash?`<p class="wide warn" role="alert">اتعدّل من ساعة ما فتحته. المحفوظ دلوقتي: «${bdi(i.title)}» · ${meta}. لو دوست «احفظ» هيتكتب كلامك مكانه.</p>`:""}
      <label class="wide">الاسم<input name="title" value="${esc(i.title)}" maxlength="200" required></label>${whoSelect(i)}<label>${i.kind==="video"?"التسليم":"الديدلاين"}<input type="date" name="due" min="2000-01-01" max="2099-12-31" value="${esc(i.due_on||"")}"></label>
      <button class="btn main">احفظ</button>${btn("archive","أرشفها",{cls:"link red",id:i.id})}</form>`:""}</div>`}

function dealCard(c,d){
  const mode=S.deal&&S.deal.mode;
  if(!d||mode)return `<section class="card deal" id="deal"><div><h2>${!d?"لسه مفيش اتفاق مكتوب":mode==="new"?"اتفاق جديد":"عدّل الاتفاق"}</h2><p class="sm">${!d?"اكتب اتفقتوا على كام ولحد إمتى، والمتبقي هيتحسب لوحده.":mode==="new"?"العدّ هيبدأ من الأول. الاتفاق القديم وفيديوهاته بيتحفظوا.":"أي تعديل محتاج موافقة الكل من جديد."}</p></div>${dealForm(d,mode)}</section>`;
  const n=counts(d),yes=new Set(d.approvals.map(a=>a.member_id)),wait=active().filter(m=>!yes.has(m.id)),mine=!yes.has(S.sp.me);
  const agreed=active().filter(m=>yes.has(m.id)),last=d.approvals.length?near(cairo(new Date(d.approvals[d.approvals.length-1].at))):"";
  return `<section class="card deal" id="deal"><div class="row"><h2 class="grow">الاتفاق: ${videos(d.count)} في ${span(d)}</h2><span class="sm">من ${date(d.starts_on)} لحد ${date(d.ends_on)}</span></div>
    <div class="nums"><dl><dt>اتسلم</dt><dd>${n.done}</dd></dl><dl><dt>فاضل</dt><dd>${n.left}</dd></dl><div class="bar"><progress max="${d.count}" value="${Math.min(n.done,d.count)}" aria-label="اتسلم ${n.done} من ${d.count}"></progress><p class="sm" id="pace">${pace(d)}</p></div></div>
    ${d.price!=null||d.terms||okLink(d.link)?`<div class="foot row"><div class="grow">${d.price!=null?`<p class="b">السعر: ${priceText(d)}</p>`:""}${d.terms?`<p class="sm terms">${bdi(d.terms)}</p>`:""}</div>${okLink(d.link)?`<a class="link" href="${esc(d.link)}" target="_blank" rel="noopener noreferrer">افتح العقد</a>`:""}</div>`:""}
    <div class="foot row"><p class="grow sm" id="agreed">${mine?`<span class="b">موافق على الاتفاق ده؟</span>${agreed.length?` ${and(agreed.map(m=>bdi(m.name)))} ${agreed.length>1?"موافقين":"موافق"}.`:""}`:wait.length?`مستني موافقة ${and(wait.map(m=>bdi(m.name)))}.`:`${and(agreed.map(m=>bdi(m.name)))} ${agreed.length>1?"موافقين":"موافق"}، ${last}.`}</p>
      ${mine?btn("approve","موافق",{cls:"btn main"}):""}<span class="row">${btn("deal-edit","عدّل الاتفاق",{cls:"link"})}${btn("deal-new","اتفاق جديد",{cls:"link"})}</span></div></section>`}
function dealForm(d,mode){
  const next=mode==="new"&&d.ends_on>=today()?today():mode==="new"?plus(d.ends_on,1):today();
  return `<form class="grid five" id="f-deal-${mode||"first"}" data-form="deal">${S.deal&&S.deal.clash&&d?`<p class="wide warn" role="alert">الاتفاق اتعدّل من ساعة ما فتحته. المحفوظ دلوقتي: ${dealLine(d)}. لو دوست «احفظ» هيتكتب كلامك مكانه.</p>`:""}
    <label class="first">عدد الفيديوهات<input name="count" type="number" inputmode="numeric" min="1" max="999" required value="${d?d.count:""}"></label>
    <label>من يوم<input name="starts" type="date" min="2000-01-01" max="2099-12-31" required value="${esc(mode==="edit"?d.starts_on:next)}"></label><label>لحد يوم<input name="ends" type="date" min="2000-01-01" max="2099-12-31" required value="${esc(mode==="edit"?d.ends_on:"")}"></label>
    <label>السعر (اختياري)<input name="price" type="number" inputmode="decimal" min="0" max="9999999999" step="0.01" value="${d&&d.price!=null?esc(d.price):""}"></label><label>العملة<select name="cur">${Object.entries(CUR).map(([k,l])=>`<option value="${k}"${(d&&d.currency||"EGP")===k?" selected":""}>${l}</option>`).join("")}</select></label>
    <label class="wide">الشروط (اختياري)<textarea name="terms" maxlength="2000" placeholder="مثلًا: تعديلين على كل فيديو">${esc(d?d.terms:"")}</textarea></label>
    <label class="wide">لينك العقد (اختياري)<input name="link" type="url" dir="ltr" maxlength="500" pattern="https?://.+" title="لينك يبدأ بـ https" value="${esc(mode==="edit"?d.link:"")}"></label>
    <button class="btn main">احفظ الاتفاق</button>${mode?btn("deal-close","سيبه زي ما هو",{cls:"link"}):""}</form>`}

/* Puts the new drawing over the old one and touches only what differs, so a change by the partner never takes the keyboard, the cursor or a
   half-written line away. Children with an id are matched by it: a focused button always stays the button of the same video. */
function morph(a,b){
  for(const {name} of [...a.attributes])if(!b.hasAttribute(name))a.removeAttribute(name);
  for(const {name,value} of b.attributes)if(a.getAttribute(name)!==value)a.setAttribute(name,value);
  const old=new Map([...a.children].filter(c=>c.id).map(c=>[c.id,c])),keep=new Set([...b.children].map(c=>c.id).filter(Boolean));
  let f=a.firstChild;const drop=()=>{const n=f.nextSibling;f.remove();f=n};
  for(const t of [...b.childNodes]){
    while(f&&f.id&&!keep.has(f.id))drop();
    const m=t.id?old.get(t.id):f&&!f.id&&f.nodeName===t.nodeName?f:null;
    if(!m||m.nodeName!==t.nodeName){a.insertBefore(t,f);continue}
    if(m===f)f=f.nextSibling;else a.insertBefore(m,f);
    if(t.nodeType===1)morph(m,t);else if(m.data!==t.data)m.data=t.data}
  while(f)drop()}
let shown="";
function render(){
  const app=$("app"),n=document.createElement("div");n.id="app";n.innerHTML=SCREEN[S.screen]();
  if(S.busy)n.setAttribute("aria-busy","true");
  morph(app,n);
  const where=S.screen+"|"+(S.screen==="space"?S.view.v+(S.view.id||""):""),h=app.querySelector("h1");
  document.title=h?h.textContent+(S.screen==="space"&&S.view.v==="mine"?": اللي عليّا":""):"مساحة مشتركة";
  if(where!==shown){const first=!shown||shown.startsWith("load");shown=where;scrollTo(0,0);if(h&&!first)h.focus()}}   // a new page: a screen reader starts from its title
let sayT=null;
function say(text,undo){
  clearTimeout(sayT);S.undo=undo||null;
  $("toast").innerHTML=text?`<div><span>${text}</span>${undo?btn("undo","رجوع"):""}</div>`:"";
  if(text)sayT=setTimeout(()=>{const t=$("toast");if(t.contains(document.activeElement)||t.matches(":hover"))say(text,undo);else say("")},undo?15000:7000);
  if(undo&&document.activeElement===document.body)$("toast").querySelector("button").focus({preventScroll:true})}   // the line that was pressed is gone: keep the keyboard next to it

/* ---------- opening ---------- */
const ROUTE=()=>{const h=location.hash;return h==="#/mine"?{v:"mine"}:/^#\/c\/[0-9a-f-]{36}$/.test(h)?{v:"client",id:h.slice(4)}:{v:"clients"}};
const closeAll=()=>{S.edit=S.stages=S.deal=S.ask=S.client=S.panel=null;S["typing-video"]=S["typing-task"]=false};
async function boot(){
  clearTimeout(pullT);closeAll();S.sp=null;S.want=null;S.link=null;S.screen="load";render();
  const token=location.hash.startsWith("#i=")?location.hash.slice(3):"";
  try{
    S.invite=token?{token,info:await peek(token)}:null;
    if(!sbSess){S.screen=token?"invite":"login";return render()}
    S.uid=sbSess.user.id;S.list=await rpc("space_list");
    if(token&&(S.invite.info||!S.list.length)){S.screen="invite";return render()}
    if(token){history.replaceState(null,"","#/");say("لينك الدعوة ده مبقاش شغال. دي مساحتك.")}
    if(!S.list.length){S.screen="create";return render()}
    const last=sbLS.get(LAST);await enter((S.list.find(s=>s.id===last)||S.list[0]).id)}
  catch(e){if(e.message==="auth"){S.screen=token?"invite":"login";S.note=ERR.auth}else S.screen="error";render()}}
async function enter(id){
  S.want=id;S.sp=null;S.view=ROUTE();S.screen="load";day="";
  await pull(true);
  if(S.screen==="load"){S.screen=S.sp?"space":"error";sbLS.set(LAST,id);render();if(S.sp)pull()}}
addEventListener("hashchange",()=>{
  if(location.hash.startsWith("#i="))return boot();
  if(S.screen!=="space")return;
  closeAll();S.tab="open";S.view=ROUTE();render();
  if(S.view.v==="client"&&!S.sp.clients.some(c=>c.id===S.view.id))pull()});   // a client the partner added a moment ago

/* ---------- changing ---------- */
const newId=()=>crypto.randomUUID();
const draftId=k=>(S.ids=S.ids||{})[k]=S.ids[k]||newId();   // kept until the save is answered: sending it again never makes two
/* One change at a time. ok() runs after the new state arrived, so its words can use the new numbers. */
async function save(fn,args,ok,bad){
  if(S.busy)return false;
  S.busy=true;$("app").setAttribute("aria-busy","true");let done=false;
  try{const r=await rpc(fn,{...(S.sp?{p_space:S.sp.id}:{}),...args});done=true;if(S.sp)await pull(true);S.busy=false;if(ok)ok(r)}
  catch(e){S.busy=false;
    if(e.message==="auth"){S.screen="login";S.note=ERR.auth}
    else{if(S.sp&&!["net","server"].includes(e.message))await pull(true);if(e.message==="net")S.off=!!S.sp;if(bad)bad(e.message);
      if(S.screen==="space")say(ERR[e.message]);else S.note=ERR[e.message]}}
  render();return done}
const find=id=>S.sp.items.find(i=>i.id===id);
function setStage(i,to,ok){return save("space_item_stage",{p_id:i.id,p_from:i.stage,p_to:to},ok)}
/* undo: back to where it was, unless the partner moved it since (then the database refuses) */
const undoStage=(id,from,to)=>()=>save("space_item_stage",{p_id:id,p_from:from,p_to:to},()=>say("رجع زي ما كان."));

const DO={
  retry:()=>{history.replaceState(null,"","#/");boot()},
  home:()=>{history.replaceState(null,"","#/");boot()},
  panel:()=>{S.panel=!S.panel;S.ask=null},
  client:()=>{S.client=!S.client;S.ask=null},
  tab:id=>{S.tab=id;S.edit=S.stages=null},
  ask:id=>{S.ask=id},no:()=>{S.ask=null},
  undo:()=>{const u=S.undo;say("");if(u)return u()},
  stages:id=>{S.stages=S.stages===id?null:id;S.edit=null},
  edit:id=>{S.edit=S.edit&&S.edit.id===id?null:{id,rev:find(id).rev};S.stages=null},
  "deal-edit":()=>{const d=dealOf(S.view.id);S.deal={mode:"edit",id:d.id,version:d.version}},
  "deal-new":()=>{S.deal={mode:"new",id:dealOf(S.view.id).id}},
  "deal-close":()=>{S.deal=null},
  finish:id=>{const i=find(id),to=i.kind==="video"?"delivered":"done",c=S.sp.clients.find(x=>x.id===i.client_id);
    return setStage(i,to,()=>{const d=i.kind==="video"&&dealOf(c.id);
      say(`«${bdi(i.title)}» ${STAGE[to]}.${d?` فاضل ${counts(d).left} لـ${bdi(c.name)}.`:""}`,undoStage(id,to,i.stage))})},
  reopen:id=>{const i=find(id);return setStage(i,"todo",()=>say(`«${bdi(i.title)}» رجعت للمفتوح.`))},
  stage:(id,b)=>{const i=find(id),to=b.dataset.to;S.stages=null;if(i.stage!==to)return setStage(i,to,()=>say(`«${bdi(i.title)}» بقى ${STAGE[to]}.`,undoStage(id,to,i.stage)))},
  archive:id=>{const i=find(id);return save("space_item_archive",{p_id:id,p_on:true},()=>{S.edit=null;say(`«${bdi(i.title)}» اتأرشفت.`,()=>save("space_item_archive",{p_id:id,p_on:false},()=>say("رجعت.")))})},
  approve:()=>{const d=dealOf(S.view.id);return save("space_deal_approve",{p_id:d.id,p_version:d.version},()=>say("تمام، موافقتك اتسجلت."))},
  invite:()=>save("space_invite_create",{},r=>{S.link=location.origin+location.pathname+"#i="+r.token;render()}),
  unlink:()=>save("space_invite_revoke",{},()=>{S.link=null;say("اللينك اتلغى. اللي في المساحة فاضلين زي ما هم.")}),
  copy:async()=>{try{await navigator.clipboard.writeText(S.link);say("اللينك اتنسخ. ابعته لشريكك.")}catch(_){$("link").select();say("اللينك متعلّم، انسخه من عندك.")}},
  logout:async()=>{try{await sbAuthReq("logout",null,"POST",await sbToken())}catch(_){}sbSess=null;sbLS.set(SB_SESS,null);sbLS.set(LAST,null);location.reload()},
  yes:key=>{const [k,id]=key.split(":");S.ask=null;
    if(k==="member"){const n=nameOf(id);return save("space_member_remove",{p_member:id},()=>{S.link=null;say(`${n} مبقاش في المساحة.`)})}
    if(k==="space")return save("space_archive",{});   // the next answer is «not a member», and the page says so
    if(k==="client"){const c=S.view.id;return save("space_client_archive",{p_id:c,p_on:true},()=>{location.hash="#/";say("العميل اتأرشف.",()=>save("space_client_archive",{p_id:c,p_on:false},()=>say("رجع.")))})}}};

const FORM={
  login:async f=>{S.note="";try{await sbSignIn(f.email.value.trim(),f.pw.value);await boot()}
    catch(e){S.note={bad:"الإيميل أو الباسورد مش مظبوط.",rate:"محاولات كتير. استنى دقيقة وجرّب تاني."}[e.message]||"مش عارفين نوصل. اتأكد من النت وجرّب تاني.";render()}},
  join:f=>{S.note="";return save("space_invite_accept",{p_token:S.invite.token,p_name:f.me.value},id=>{history.replaceState(null,"","#/");sbLS.set(LAST,id);boot()},w=>{if(w==="invite_dead")S.invite.info=null})},
  create:f=>{S.note="";const id=draftId("space");return save("space_create",{p_id:id,p_name:f.name.value,p_my_name:f.me.value},()=>{S.ids={};sbLS.set(LAST,id);boot()})},
  client:f=>{const id=draftId("client");return save("space_client_save",{p_id:id,p_name:f.elements.name.value},()=>{delete S.ids.client;f.reset();location.hash="#/c/"+id})},
  rename:f=>{const c=S.sp.clients.find(x=>x.id===S.view.id);return save("space_client_save",{p_id:c.id,p_name:f.elements.name.value,p_rev:c.rev},()=>{S.client=null;say("اتحفظ.")})},
  item:f=>{const k=f.dataset.kind,id=draftId(k),due=f.due?f.due.value:"";
    return save("space_item_save",{p_client:S.view.id,p_id:id,p_kind:k,p_title:f.title.value,p_assignees:readWho(f),p_due:due||null},()=>{delete S.ids[k];f.reset();S["typing-"+k]=false;say("اتضاف.");f.title.focus()})},
  edit:f=>{const e=S.edit,i=find(e.id);
    return save("space_item_save",{p_client:i.client_id,p_id:i.id,p_kind:i.kind,p_title:f.title.value,p_assignees:readWho(f,i),p_due:f.due.value||null,p_rev:e.rev},()=>{S.edit=null;say("اتحفظ.")},
      w=>{const n=find(e.id);if(w==="changed"&&n){e.rev=n.rev;e.clash=true}})},
  deal:f=>{const m=S.deal,k="deal"+S.view.id;
    if(f.ends.value<f.starts.value){say("«لحد يوم» لازم يبقى بعد «من يوم».");f.ends.focus();return}
    return save("space_deal_save",{p_client:S.view.id,p_id:m&&m.mode==="edit"?m.id:draftId(k),p_count:+f.count.value,p_starts:f.starts.value,p_ends:f.ends.value,p_price:f.price.value===""?null:+f.price.value,p_currency:f.price.value===""?null:f.cur.value,
        p_terms:f.terms.value,p_link:f.link.value,p_version:m&&m.mode==="edit"?m.version:null,p_replaces:m&&m.mode==="new"?m.id:null},
      ()=>{delete S.ids?.[k];S.deal=null;const w=active().filter(x=>x.id!==S.sp.me),d=dealOf(S.view.id),left=d?w.filter(x=>!d.approvals.some(a=>a.member_id===x.id)):[];say(left.length?`اتحفظ، ومستني موافقة ${and(left.map(x=>bdi(x.name)))}.`:"اتحفظ.")},
      w=>{const n=dealOf(S.view.id);if(w==="changed"&&n)S.deal=m&&m.mode==="new"?{mode:"new",id:n.id,clash:true}:{mode:"edit",id:n.id,version:n.version,clash:true}})},
  pw:async f=>{let r=null;try{r=await sbAuthReq("user",{password:f.pw.value},"PUT",await sbToken())}catch(_){}
    say(r&&r.ok?"الباسورد اتغيّر.":r?"معرفناش نغيّره. جرّب باسورد أقوى.":"مفيش نت. جرّب تاني.");if(r&&r.ok)f.reset()}};

document.addEventListener("click",async e=>{const b=e.target.closest("[data-do]");if(!b)return;
  if(S.busy)return;
  const r=DO[b.dataset.do](b.dataset.id,b);if(r)await r;else render()});
document.addEventListener("submit",e=>{const f=e.target.closest("[data-form]");if(!f)return;e.preventDefault();if(!S.busy)FORM[f.dataset.form](f)});
document.addEventListener("input",e=>{const f=e.target.closest("[data-kind]");if(!f||e.target.name!=="title")return;
  const k="typing-"+f.dataset.kind,on=!!e.target.value.trim();if(on&&!S[k]){S[k]=true;render()}});
document.addEventListener("change",e=>{if(e.target.dataset.pick==="space"){closeAll();history.replaceState(null,"","#/");enter(e.target.value)}});
document.addEventListener("keydown",e=>{if(e.key!=="Escape"||S.screen!=="space")return;
  const at=S.edit?S.edit.id:S.stages;if(!at&&!S.ask&&!S.deal)return;
  if(S.ask)S.ask=null;else S.edit=S.stages=S.deal=null;render();
  if(at&&$("i-"+at)&&document.activeElement===document.body)$("i-"+at).querySelector("button").focus()});

if(window.top!==window.self)$("app").textContent="افتح الصفحة لوحدها، مش جوه صفحة تانية.";   // never framed, so nobody can lay buttons over ours
else boot();
