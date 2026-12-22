
"use strict";
/* The shared space (#115, 1A). Everything on the page is drawn from one answer of the database (space_state) plus a little state of its own
   (S). A change goes to the database first and shows here when the new answer comes back, so what a person sees is what is saved. */
const SB_URL=@@url@@, SB_KEY=@@key@@, SB_SESS="daftar-space-session";
/* the session code asks who this page is showing: another account's sign-in is then never taken, used or removed */
const db={get uid(){return S.uid},busy:()=>false,savePending(){}};
@@session@@

const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const bdi=s=>`<bdi>${esc(s)}</bdi>`;
const okLink=u=>typeof u==="string"&&/^https?:\/\/\S+$/i.test(u);
const $=id=>document.getElementById(id);
const POLL=4000, POLL_MAX=30000, LAST="daftar-space-last";
const S={screen:"load",view:{v:"clients"},tab:"open",sp:null,list:[],off:false,busy:false,ids:{},sent:{},invites:[]};

/* ---------- talking to the database ---------- */
class Refused extends Error{}   // message = one word: a reason from schema.sql, or net / auth / server
async function answer(r){
  if(r.ok)return r.status===204?null:r.json().catch(()=>null);
  const j=await r.json().catch(()=>null);
  throw new Refused(r.status===429||r.status>=500?"server":j&&ERR[j.message]?j.message:"server")}
async function rpc(fn,args){
  if(S.sp&&!S.relog&&strangers()){location.reload();throw new Refused("auth")}   // never write in the name of whoever signed in from another tab
  let r;try{r=await sbRest("rpc/"+fn,{method:"POST",body:JSON.stringify(args||{}),signal:AbortSignal.timeout(15000)})}
  catch(e){throw new Refused(e.message==="auth"?"auth":"net")}
  return answer(r)}
/* the one call that works before signing in: what does this invite say? */
async function peek(token){
  let r;try{r=await fetch(SB_URL+"/rest/v1/rpc/space_invite_peek",{method:"POST",cache:"no-store",headers:{"apikey":SB_KEY,"Content-Type":"application/json"},body:JSON.stringify({p_token:token}),signal:AbortSignal.timeout(15000)})}
  catch(_){throw new Refused("net")}
  return answer(r)}
const ERR={
  net:"مفيش رد، فمش متأكدين إنه اتحفظ. جرّب تاني، ومش هيتكرر.",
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
  invite_dead:"الدعوة دي مبقتش شغالة. اطلب واحدة جديدة.",bad_email:"الإيميل ده مش مظبوط.",already_in:"ده موجود في المساحة أصلًا.",
  full:"المساحة كملت 10، باللي مستنيين ردهم.",too_many:"وصلت لأكبر عدد مساحات."};

/* ---------- live: ask «anything after rev?» while the page is on screen ---------- */
let pullT=null,pulling=null,wait=POLL,drawn="";
const stamp=()=>JSON.stringify([S.sp&&S.sp.rev,S.off,S.screen,S.relog,S.invites,S.list,today()]);   // what the last drawing was made from
/* another tab signed out, or in as someone else (S.kept: this browser does keep the session, so a missing one means signed out) */
const strangers=()=>{sbAdopt();return sbOther||!sbSess||sbSess.user.id!==S.uid||(S.kept&&!sbLS.get(SB_SESS))};
addEventListener("storage",e=>{if(e.key===SB_SESS&&S.screen==="space")pull()});
/* the session is over: the sign-in opens above the page, and what was being written stays under it */
function sessionOver(){S.note=ERR.auth;if(S.sp&&S.screen==="space"){S.relog=true;say(ERR.auth)}else S.screen="login"}
async function pullOnce(){
  const id=S.want;
  try{
    if(!id||(S.relog&&!sbSess))return;
    if(strangers()){location.reload();return}
    if(S.relog){S.relog=false;S.note=""}
    const n=await rpc("space_state",{p_space:id,p_rev:S.sp?S.sp.rev:null});
    if(id!==S.want)return;   // another space was opened while this one answered
    if(n&&(!S.sp||n.rev>S.sp.rev)){S.sp=n;if(!S.busy){settle();landed()}}
    S.off=false;wait=POLL;
    if(Date.now()-S.asked>30000)await askInvites()}
  catch(e){
    if(id!==S.want)return;
    if(e.message==="not_member"){S.sp=null;S.want=null;S.screen="out"}
    else if(e.message==="auth")sessionOver();
    else{S.off=e.message;wait=Math.min(wait*2,POLL_MAX)}}
  if(stamp()!==drawn)render()}
/* invites by email wait here for whoever is signed in: asked for now and then, and at once when they look at the page again.
   The list of spaces comes with them: a yes whose answer got lost takes the invite away and adds a space */
const askMine=async()=>{S.asked=Date.now();[S.list,S.invites]=await Promise.all([rpc("space_list"),rpc("space_invites_mine")])};
const askInvites=()=>askMine().catch(()=>{});
const lookAgain=async()=>{if(S.screen==="create"&&!document.hidden){await askInvites();if(S.screen!=="create"||S.busy)return;if(S.list.length)boot();else if(stamp()!==drawn)render()}};
setInterval(lookAgain,15000);
/* the partner saved a first agreement while ours is half written: keep our form, and show what is saved now */
function settle(){const d=S.deal&&S.deal.mode==="first"&&dealOf(S.view.id);if(d)S.deal={mode:"edit",id:d.id,version:d.version,clash:true,form:"first"}}
/* fresh=true: after a save, an answer that was already on its way may be from before it, so ask again */
async function pull(fresh){
  if(pulling){await pulling;if(!fresh)return}
  clearTimeout(pullT);
  pulling=pullOnce();await pulling;pulling=null;
  clearTimeout(pullT);if(S.screen==="space"&&!S.relog&&!document.hidden)pullT=setTimeout(pull,wait)}
document.addEventListener("visibilitychange",()=>{S.asked=0;lookAgain();if(S.screen!=="space")return;if(document.hidden)clearTimeout(pullT);else pull()});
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
const ask=(key,label,q,yes,x)=>S.ask===key?`<span class="row"><span class="grow">${q}</span>${btn("yes",yes,{cls:"btn red",id:key})}${btn("no","لأ")}</span>`:btn("ask",label,{cls:x?"link":"link red",id:key,x});

const loginForm=(label)=>`<form class="stack" id="f-login" data-form="login">
  <label>إيميلك<input name="email" type="email" dir="ltr" autocomplete="username" required></label>
  <label>الباسورد<input name="pw" type="password" dir="ltr" autocomplete="current-password" required></label>
  <button class="btn main">${label}</button></form>`;
const nameField=(v="")=>`<label>اسمك، زي ما شريكك يعرفك<input name="me" maxlength="40" autocomplete="given-name" value="${esc(v)}" required></label>`;
const inviteCard=v=>`<form class="card stack" id="f-inv-${esc(v.id)}" data-form="answer" data-id="${esc(v.id)}"><div><h2>${bdi(v.by)} بيدعوك لمساحة «${bdi(v.space)}»</h2>
  <p class="sm">هتشوف وتكتب في عملاءها واتفاقاتها وشغلها. مش هتشوف دفتر ${bdi(v.by)}، وهو مش هيشوف دفترك. شغالة لحد ${date(cairo(new Date(v.expires_at)))}.</p></div>
  ${nameField(S.sp?member(S.sp.me).name:"")}<div class="row"><button class="btn main">قبول</button>${btn("decline","لأ",{id:v.id})}</div></form>`;
const note=()=>S.note?`<p class="warn" role="alert">${S.note}</p>`:"";
const SCREEN={
  load:()=>`<main class="page"><p class="muted">بيفتح…</p></main>`,
  error:()=>`<main class="page narrow">${I.logo(56)}<h1 tabindex="-1">مش عارفين نفتح المساحة</h1><p>${S.off==="net"?"اتأكد من النت وجرّب تاني.":"المشكلة من عندنا. جرّب تاني كمان شوية."} شغلكم محفوظ زي ما هو.</p>${btn("retry","جرّب تاني",{cls:"btn main"})}${sbSess?btn("logout","اخرج من الحساب",{cls:"link"}):""}</main>`,
  login:()=>`<main class="page narrow">${I.logo(56)}<div><h1 tabindex="-1">مساحة مشتركة</h1><p class="muted">عملاء واتفاقات وشغل، ليك إنت وشريكك.</p></div>${note()}${loginForm("ادخل")}<p class="sm">معندكش حساب؟ اطلبه من اللي دعاك.</p></main>`,
  out:()=>`<main class="page narrow">${I.logo(56)}${S.closed?`<h1 tabindex="-1">المساحة اتقفلت</h1><p>مبقتش بتبان عندك ولا عند اللي كانوا فيها.</p>`:`<h1 tabindex="-1">مبقتش في المساحة دي</h1><p>صاحب المساحة شالك منها أو قفلها. لو ده غلط، اطلب منه لينك جديد.</p>`}${btn("home","تمام",{cls:"btn main"})}</main>`,
  invite:()=>{const v=S.invite.info;
    if(!v)return `<main class="page narrow">${I.logo(56)}<h1 tabindex="-1">اللينك ده مبقاش شغال</h1><p>يا إما اتستخدم، يا إما اتلغى، يا إما وقته عدّى. اطلب لينك جديد من اللي بعتهولك.</p>${btn("home","ادخل بحسابي")}</main>`;
    return `<main class="page narrow">${I.logo(56)}<div><p class="muted">${bdi(v.by)} بيدعوك لمساحة</p><h1 tabindex="-1">${bdi(v.space)}</h1></div>
      <div class="list"><div class="item"><b>هتشوف وتكتب في</b><span class="muted">عملاء المساحة دي، واتفاقاتها وفيديوهاتها وتاسكاتها</span></div>
      <div class="item"><b>مش هتشوف</b><span class="muted">أي حاجة تانية من دفتر ${bdi(v.by)}، وهو مش هيشوف دفترك</span></div></div>${note()}
      ${sbSess?`<form class="stack" id="f-join" data-form="join">${nameField()}<button class="btn main">ادخل المساحة</button><p class="sm">داخل بحساب ${bdi(sbSess.user.email)}. ${btn("logout","مش إنت؟",{cls:"link"})}</p></form>`
        :`${loginForm("كمّل")}<p class="sm">الحساب عشان كل واحد فيكم يعرف مين كتب إيه. معندكش حساب؟ اطلبه من ${bdi(v.by)}.</p>`}
      <p class="sm">الدعوة دي ليك إنت بس، وشغالة لحد ${date(cairo(new Date(v.expires_at)))}.</p></main>`},
  create:()=>S.invites.length&&!S.own?`<main class="page narrow">${I.logo(56)}<h1 tabindex="-1">${S.invites.length>1?"ليك دعوات":"ليك دعوة"}</h1>${note()}${S.invites.map(inviteCard).join("")}
    <p class="sm row">مش عايز؟ ${btn("own","اعمل مساحة بتاعتك",{cls:"link"})} ${btn("logout","اخرج من الحساب",{cls:"link"})}</p></main>`:`<main class="page narrow">${I.logo(56)}<div><h1 tabindex="-1">اعمل مساحة مشتركة</h1><p class="muted">مكان واحد فيه عملاءكم واتفقتوا على إيه وفاضل إيه. بعدها تبعت لينك لشريكك.</p></div>${note()}
    <form class="stack" id="f-create" data-form="create"><label>اسم المساحة<input name="name" maxlength="80" placeholder="مثلًا: شغل الفيديوهات" required></label>${nameField()}<button class="btn main">اعمل المساحة</button></form>
    <p class="sm">حد دعاك؟ افتح اللينك اللي بعتهولك، ولو دعاك بإيميلك الدعوة هتبان هنا لوحدها. ${btn("logout","اخرج من الحساب",{cls:"link"})}</p></main>`,
  space:()=>`<main class="page">${S.relog?`<section class="card narrow2" id="relog" aria-label="سجّل دخول تاني">${note()}${loginForm("ادخل")}</section>`:""}${S.off&&!S.relog?`<p class="warn" id="off" role="alert">${S.off==="net"?"مش متصل. اللي قدامك آخر نسخة وصلت، والجديد هيبان أول ما النت يرجع.":"المشكلة من عندنا. اللي قدامك آخر نسخة وصلت، وبنحاول تاني لوحدنا."}</p>`:""}${S.view.v==="client"?clientPage():homePage()}</main>`};

function homePage(){
  const c=S.sp.clients,me=S.view.v==="mine";
  return `<header class="top" id="top">${I.logo(40)}<div class="grow"><h1 tabindex="-1">${bdi(S.sp.name)}</h1><p class="sm">${c.length?num(c.length,"عميل واحد","عميلين","عملاء","عميل"):"لسه مفيش عملاء"} · ${active().length>1?"مساحة مشتركة":"إنت لوحدك لحد دلوقتي"}</p></div>
    ${S.list.length>1?`<label class="sm">المساحة<select data-pick="space">${S.list.map(s=>`<option value="${esc(s.id)}"${s.id===S.sp.id?" selected":""}>${esc(s.name)}</option>`).join("")}</select></label>`:""}
    ${btn("panel","الأعضاء واللينك",{x:` aria-expanded="${!!S.panel}"`})}</header>
  ${S.panel?panel():""}${S.invites.map(inviteCard).join("")}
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
  const own=isOwner(),open=S.sp.invite&&new Date(S.sp.invite.expires_at)>new Date(),link=open&&S.link&&+new Date(S.link.until)===+new Date(S.sp.invite.expires_at)&&S.link.url,until=open?date(cairo(new Date(S.sp.invite.expires_at))):"";
  return `<section class="card cols" id="panel" aria-label="الأعضاء واللينك"><div><h2>اللي في المساحة</h2>${active().map(m=>`<div class="who" id="m-${esc(m.id)}"><span class="grow">${bdi(m.name)} <span class="sm">${m.role==="owner"?"صاحب المساحة":"شريك، من "+date(cairo(new Date(m.joined_at)))}${m.id===S.sp.me?" · إنت":""}</span></span>
      ${own&&m.id!==S.sp.me?ask("member:"+m.id,"شيله",`${bdi(m.name)} مش هيشوف المساحة بعدها، وشغله هيفضل باسمه.`,"أيوه، شيله"):""}</div>`).join("")}
      ${own?`<div class="who">${ask("space","امسح المساحة","هتختفي عندك وعند كل اللي فيها.","أيوه، امسحها")}</div>`:""}</div>
    ${own?`<div><h2>ادعي بالإيميل</h2><form class="add" id="f-mail" data-form="mail"><input name="email" type="email" dir="ltr" maxlength="254" autocomplete="off" aria-label="إيميل اللي هتدعيه" placeholder="name@example.com" required><button class="btn main">ادعيه</button></form>
      <p class="sm">لازم يكون له حساب بالإيميل ده. الدعوة هتستناه هنا أول ما يدخل، بس مفيش إيميل بيتبعت، فقوله بنفسك.</p>${S.sp.invites.map(v=>`<div class="who" id="v-${esc(v.id)}"><span class="grow"><bdi dir="ltr">${esc(v.email)}</bdi><br><span class="sm">مستنيين رده، لحد ${date(cairo(new Date(v.expires_at)))}</span></span>${ask("mail:"+v.id,"الغيها","الدعوة هتختفي من عنده.","أيوه، الغيها")}</div>`).join("")}</div>
    <div><h2>أو ابعت لينك</h2>${link?`<p class="sm">لشخص واحد، وشغال لحد ${until}. لازم يدخل بحساب.</p><input id="link" aria-label="لينك الدعوة" dir="ltr" readonly value="${esc(link)}">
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
    ${S.client?`${S.client.clash?`<p class="warn" role="alert">الاسم اتغيّر من ساعة ما فتحته. المحفوظ دلوقتي: «${bdi(c.name)}». لو دوست «احفظ» هيتكتب كلامك مكانه.</p>`:""}<form class="add" id="f-rename" data-form="rename"><input name="name" aria-label="اسم العميل" value="${esc(c.name)}" maxlength="120" required><button class="btn main">احفظ</button>${c.created_by===S.sp.me||isOwner()?ask("client","أرشف العميل","هيختفي هو وشغله من عند الكل. تقدر ترجّعه من «رجوع» اللي هتظهر على طول بعدها.","أيوه، أرشفه"):""}</form>`:""}</header>
  ${dealCard(c,d)}
  <section id="work"><h2>كل شغل العميل</h2><div class="tabs" role="group" aria-label="اعرض">${[["open","المفتوح",o.length],["done","خلص",f.length]].map(([k,l,n])=>btn("tab",`${l} <span class="sm">${n}</span>`,{cls:"",id:k,x:` aria-pressed="${S.tab===k}"`})).join("")}</div></section>
  ${S.tab==="open"?`<div class="works" id="open"><section id="videos"><h3>الفيديوهات</h3><div class="list">${v.map(itemRow).join("")}</div>${d?`<p class="sm">${un?`لسه ${videos(un)} من الاتفاق ما اتكتبوش.`:"كل اللي فاضل في الاتفاق مكتوب."}</p>`:""}${addForm("video","ضيف فيديو…")}</section>
    <section id="tasks"><h3>التاسكات</h3><div class="list">${t.map(itemRow).join("")}</div>${addForm("task","ضيف تاسك…")}</section></div>`
  :`<section id="done" aria-label="خلص"><div class="list">${f.map(i=>`<div class="item" id="i-${esc(i.id)}"><div class="row"><div class="grow"><b>${bdi(i.title)}</b><span class="sm">${i.kind==="video"?"فيديو · اتسلم":"تاسك · خلصت"} ${near(i.done_on)} · ${nameOf(i.done_by)}</span></div>${canEdit(i)?reopenBtn(i):""}</div></div>`).join("")}</div>${f.length?"":`<p class="muted">لسه مفيش حاجة خلصت للعميل ده.</p>`}</section>`}`}

/* bringing back something finished today loses nothing; an older one loses its day, its name and its place in the old agreement */
function reopenBtn(i){const x=` aria-label="رجّعها: ${esc(i.title)}"`;
  return i.done_on===today()&&!i.deal_id?btn("reopen","رجّعها",{cls:"link",id:i.id,x}):ask("reopen:"+i.id,"رجّعها",`تاريخها واسم اللي خلّصها هيتمسحوا.${i.deal_id?" ولو اتسلمت تاني هتتحسب في الاتفاق الجديد.":""}`,"أيوه، رجّعها",x)}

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
  if(!d||mode)return `<section class="card deal" id="deal"><div><h2>${!d?"لسه مفيش اتفاق مكتوب":mode==="new"?"اتفاق جديد":"عدّل الاتفاق"}</h2><p class="sm">${!d?"اكتب اتفقتوا على كام ولحد إمتى، والمتبقي هيتحسب لوحده.":mode==="new"?"الاتفاق القديم بيتحفظ. اللي اتسلم قبل «من يوم» بيفضل عليه، واللي اتسلم من يومها بيتحسب على الجديد.":"أي تعديل محتاج موافقة الكل من جديد."}</p></div>${dealForm(d,mode)}</section>`;
  const n=counts(d),yes=new Set(d.approvals.map(a=>a.member_id)),wait=active().filter(m=>!yes.has(m.id)),mine=!yes.has(S.sp.me);
  const agreed=active().filter(m=>yes.has(m.id)),last=d.approvals.length?near(cairo(new Date(d.approvals[d.approvals.length-1].at))):"";
  return `<section class="card deal" id="deal"><div class="row"><h2 class="grow">الاتفاق: ${videos(d.count)} في ${span(d)}</h2><span class="sm">من ${date(d.starts_on)} لحد ${date(d.ends_on)}</span></div>
    <div class="nums"><dl><dt>اتسلم</dt><dd>${n.done}</dd></dl><dl><dt>فاضل</dt><dd>${n.left}</dd></dl><div class="bar"><progress max="${d.count}" value="${Math.min(n.done,d.count)}" aria-label="اتسلم ${n.done} من ${d.count}"></progress><p class="sm" id="pace">${pace(d)}</p></div></div>
    ${d.price!=null||d.terms||okLink(d.link)?`<div class="foot row"><div class="grow">${d.price!=null?`<p class="b">السعر: ${priceText(d)}</p>`:""}${d.terms?`<p class="sm terms">${bdi(d.terms)}</p>`:""}</div>${okLink(d.link)?`<a class="link" href="${esc(d.link)}" target="_blank" rel="noopener noreferrer">افتح العقد</a>`:""}</div>`:""}
    <div class="foot row"><p class="grow sm" id="agreed">${mine?`<span class="b">موافق على الاتفاق ده؟</span>${agreed.length?` ${and(agreed.map(m=>bdi(m.name)))} ${agreed.length>1?"موافقين":"موافق"}.`:""}`:wait.length?`مستني موافقة ${and(wait.map(m=>bdi(m.name)))}.`:`${and(agreed.map(m=>bdi(m.name)))} ${agreed.length>1?"موافقين":"موافق"}، ${last}.`}</p>
      ${mine?btn("approve","موافق",{cls:"btn main"}):""}<span class="row">${btn("deal-edit","عدّل الاتفاق",{cls:"link"})}${btn("deal-new","اتفاق جديد",{cls:"link"})}</span></div></section>`}
function dealForm(d,mode){
  const next=mode==="new"&&d.ends_on>=today()?today():mode==="new"?plus(d.ends_on,1):today();
  return `<form class="grid five" id="f-deal-${S.deal&&(S.deal.form||S.deal.mode)||"first"}" data-form="deal">${S.deal&&S.deal.clash&&d?`<p class="wide warn" role="alert">فيه اتفاق اتحفظ من ساعة ما فتحت ده. المحفوظ دلوقتي: ${dealLine(d)}. لو دوست «احفظ» هيتكتب كلامك مكانه.</p>`:""}
    <label class="first">عدد الفيديوهات<input name="count" type="number" inputmode="numeric" min="1" max="999" required value="${d?d.count:""}"></label>
    <label>من يوم<input name="starts" type="date" min="2000-01-01" max="2099-12-31" required value="${esc(mode==="edit"?d.starts_on:next)}"></label><label>لحد يوم<input name="ends" type="date" min="2000-01-01" max="2099-12-31" required value="${esc(mode==="edit"?d.ends_on:"")}"></label>
    <label>السعر (اختياري)<input name="price" type="number" inputmode="decimal" min="0" max="9999999999" step="0.01" value="${d&&d.price!=null?esc(d.price):""}"></label><label>العملة<select name="cur">${Object.entries(CUR).map(([k,l])=>`<option value="${k}"${(d&&d.currency||"EGP")===k?" selected":""}>${l}</option>`).join("")}</select></label>
    <label class="wide">الشروط (اختياري)<textarea name="terms" maxlength="2000" placeholder="مثلًا: تعديلين على كل فيديو">${esc(d?d.terms:"")}</textarea></label>
    <label class="wide">لينك العقد (اختياري)<input name="link" type="url" dir="ltr" maxlength="500" pattern="https?://.+" title="لينك يبدأ بـ https" value="${esc(mode==="edit"?d.link:"")}"></label>
    ${S.deal&&S.deal.gap?`<p class="wide warn" role="alert">الاتفاق الحالي هيتقفل أول ما تحفظ، واللي يتسلم قبل ${date(S.deal.gap)} مش هيتحسب في أي اتفاق. لو ده قصدك، دوس «احفظ الاتفاق» تاني. لو لأ، خلّي «من يوم» النهارده.</p>`:""}
    <button class="btn main">احفظ الاتفاق</button>${mode&&mode!=="first"?btn("deal-close","سيبه زي ما هو",{cls:"link"}):""}</form>`}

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
    if(m!==f&&m.contains(document.activeElement))while(f!==m){const n=f.nextSibling;a.append(f);f=n}   // moving it would close the keyboard: the others move around it
    if(m===f)f=f.nextSibling;else a.insertBefore(m,f);
    if(t.nodeType===1)morph(m,t);else if(m.data!==t.data)m.data=t.data}
  while(f)drop()}
let shown="";
const dirty=e=>e.tagName==="SELECT"?!e.selectedOptions[0]?.defaultSelected:e.value!==e.defaultValue;
const pick=(e,v)=>{if(e.tagName!=="SELECT"||[...e.options].some(o=>o.value===v))e.value=v};
function render(){
  const app=$("app"),picked=[...app.querySelectorAll("select[name]")].filter(dirty).map(e=>[e,e.value]);drawn=stamp();
  const n=document.createElement("div");n.id="app";n.innerHTML=SCREEN[S.screen]();
  if(S.busy)n.setAttribute("aria-busy","true");
  morph(app,n);for(const [e,v] of picked)pick(e,v);   // a new member shifts the options: the choice stays on the person, not on the line
  const where=S.screen+"|"+(S.screen==="space"?S.view.v+(S.view.id||""):""),h=app.querySelector("h1");
  document.title=h?h.textContent+(S.screen==="space"&&S.view.v==="mine"?": اللي عليّا":""):"مساحة مشتركة";
  if(where!==shown){const first=!shown||shown.startsWith("load");shown=where;scrollTo(0,0);if(h&&!first)h.focus()}}   // a new page: a screen reader starts from its title
let sayT=null;
function say(text,undo){
  S.undo=undo||null;
  $("toast").innerHTML=text?`<div><span>${text}</span>${undo?btn("undo","رجوع"):""}</div>`:"";
  /* it waits while the keyboard or the mouse is on it, a minute at most */
  const leave=more=>{clearTimeout(sayT);if(text)sayT=setTimeout(()=>{const t=$("toast");if(more&&(t.contains(document.activeElement)||t.matches(":hover")))leave(more-1);else say("")},undo?15000:7000)};leave(3);
  if(undo&&document.activeElement===document.body)$("toast").querySelector("button").focus({preventScroll:true})}   // the line that was pressed is gone: keep the keyboard next to it

/* ---------- opening ---------- */
const ROUTE=()=>{const h=location.hash;return h==="#/mine"?{v:"mine"}:/^#\/c\/[0-9a-f-]{36}$/.test(h)?{v:"client",id:h.slice(4)}:{v:"clients"}};
const closeAll=()=>{S.edit=S.stages=S.deal=S.ask=S.client=S.panel=null;S["typing-video"]=S["typing-task"]=false};
/* a half-written form is kept when the person leaves its page (the phone's back button), and is there when they return */
let drafts={};
const spot=()=>S.sp.id+S.view.v+(S.view.id||"");
function putAway(){
  const L=[...$("app").querySelectorAll("form[id]")].filter(f=>!["f-login","f-pw"].includes(f.id)).map(f=>[f.id,[...f.elements].filter(e=>e.name&&dirty(e)).map(e=>[e.name,e.value])]).filter(x=>x[1].length);
  if(L.length)drafts[spot()]={L,deal:S.deal,edit:S.edit,client:S.client};else delete drafts[spot()];
  for(const f of $("app").querySelectorAll("form"))if(f.id!=="f-login")f.reset()}   // the next page may draw the same form: it starts empty
function takeOut(){
  const d=drafts[spot()];if(!d)return;delete drafts[spot()];
  S.deal=d.deal;S.edit=d.edit;S.client=d.client;for(const k of ["video","task"])S["typing-"+k]=d.L.some(x=>x[0]==="f-"+k);
  settle();render();
  for(const [id,L] of d.L)for(const [name,v] of L){const e=$(id)&&$(id).elements.namedItem(name);if(e)pick(e,v)}}
async function boot(){
  clearTimeout(pullT);closeAll();drafts={};S.ids={};S.sent={};S.sp=null;S.want=null;S.link=null;S.relog=S.closed=S.off=S.own=false;S.invites=[];S.screen="load";render();
  const token=location.hash.startsWith("#i=")?location.hash.slice(3):"";
  try{
    S.invite=token?{token,info:await peek(token)}:null;
    if(!sbSess){S.screen=token?"invite":"login";return render()}
    S.uid=sbSess.user.id;S.kept=!!sbLS.get(SB_SESS);await askMine();
    if(token&&(S.invite.info||!S.list.length)){S.screen="invite";return render()}
    if(token){history.replaceState(null,"","#/");say("لينك الدعوة ده مبقاش شغال. دي مساحتك.")}
    if(!S.list.length){S.screen="create";return render()}
    const last=sbLS.get(LAST);await enter((S.list.find(s=>s.id===last)||S.list[0]).id)}
  catch(e){if(e.message==="auth"){S.screen=token?"invite":"login";S.note=ERR.auth}else{S.screen="error";S.off=e.message}render()}}
async function enter(id){
  S.want=id;S.sp=null;S.view=ROUTE();S.screen="load";render();
  await pull(true);
  if(S.screen==="load"){S.screen=S.sp?"space":"error";sbLS.set(LAST,id);render();if(S.sp)pull()}}
addEventListener("hashchange",()=>{
  if(location.hash.startsWith("#i="))return boot();
  if(S.screen!=="space")return;
  putAway();closeAll();S.tab="open";S.view=ROUTE();render();takeOut();
  if(S.view.v==="client"&&!S.sp.clients.some(c=>c.id===S.view.id))pull()});   // a client the partner added a moment ago

/* ---------- changing ---------- */
const newId=()=>crypto.randomUUID();
const draftId=k=>S.ids[k]=S.ids[k]||newId();   // kept until the save is answered: sending it again never makes two
/* A new row whose answer got lost: when it turns up in what the database says, it is saved. Its line is emptied and its id let go, or the same
   words added again later would be taken for the same row and quietly not added. Other words typed meanwhile stay. */
const values=f=>Object.fromEntries([...f.elements].filter(e=>e.name).map(e=>[e.name,e.value]));
function sending(k,f){S.sent[k]={at:spot(),form:f.id,vals:values(f)};return k}
function landed(){let any=false;
  for(const [k,s] of Object.entries(S.sent)){
    if(!S.ids[k]){delete S.sent[k];continue}
    const row=S.sp&&[...S.sp.items,...S.sp.clients].find(x=>x.id===S.ids[k]);if(!row)continue;
    delete S.ids[k];delete S.sent[k];any=true;
    const same=L=>L.every(([n,v])=>s.vals[n]===v),d=drafts[s.at],f=spot()===s.at&&$(s.form);
    if(d)d.L=d.L.filter(([id,L])=>id!==s.form||!same(L));
    if(f&&same(Object.entries(values(f)))){f.reset();if(f.dataset.kind)S["typing-"+f.dataset.kind]=false}
    say(`«${bdi(row.title||row.name)}» اتحفظ.`)}
  return any}
/* One change at a time. ok() runs after the new state arrived, so its words can use the new numbers. k names the draft id of a new row:
   when the database says that id already holds something else (its answer got lost, then other words were typed), this is a new row. */
async function save(fn,args,ok,bad,k){
  if(S.busy)return false;
  S.busy=true;$("app").setAttribute("aria-busy","true");let done=false;
  const send=()=>rpc(fn,{...(S.sp?{p_space:S.sp.id}:{}),...(k?{p_id:draftId(k)}:{}),...args});
  try{let r;try{r=await send()}catch(e){if(!k||e.message!=="changed")throw e;delete S.ids[k];r=await send()}
    const id=k&&S.ids[k];if(k)delete S.ids[k];
    done=true;if(S.sp)await pull(true);S.busy=false;if(ok&&!S.relog)ok(r,id)}
  catch(e){S.busy=false;
    if(e.message==="auth"){sessionOver();scrollTo(0,0)}
    else{if(S.sp&&!["net","server"].includes(e.message))await pull(true);if(e.message==="net"&&S.sp)S.off="net";if(bad)bad(e.message);
      if(landed());else if(S.screen==="space")say(ERR[e.message]);else S.note=ERR[e.message]}}
  render();return done}
const answered=id=>{S.invites=S.invites.filter(v=>v.id!==id)};
const find=id=>S.sp.items.find(i=>i.id===id);
function setStage(i,to,ok){return save("space_item_stage",{p_id:i.id,p_from:i.stage,p_to:to},ok)}
/* undo: back to where it was, unless the partner moved it since (then the database refuses) */
const undoStage=(id,from,to)=>()=>save("space_item_stage",{p_id:id,p_from:from,p_to:to},()=>say("رجع زي ما كان."));

const DO={
  retry:()=>boot(),   // the address stays: it may hold an invite
  home:()=>{history.replaceState(null,"","#/");boot()},
  panel:()=>{S.panel=!S.panel;S.ask=null},
  client:()=>{const c=S.sp.clients.find(x=>x.id===S.view.id);S.client=S.client?null:{rev:c.rev};S.ask=null},
  tab:id=>{S.tab=id;S.edit=S.stages=null},
  ask:id=>{S.ask=id;render();$("app").querySelector('[data-do="no"]')?.focus()},
  no:()=>{const k=S.ask;S.ask=null;render();[...$("app").querySelectorAll('[data-do="ask"]')].find(b=>b.dataset.id===k)?.focus()},
  undo:()=>{const u=S.undo;say("");if(u)return u()},
  stages:id=>{S.stages=S.stages===id?null:id;S.edit=null},
  edit:id=>{S.edit=S.edit&&S.edit.id===id?null:{id,rev:find(id).rev};S.stages=null},
  "deal-edit":()=>{const d=dealOf(S.view.id);S.deal={mode:"edit",id:d.id,version:d.version}},
  "deal-new":()=>{S.deal={mode:"new",id:dealOf(S.view.id).id}},
  "deal-close":()=>{S.deal=null},
  finish:id=>{const i=find(id),to=i.kind==="video"?"delivered":"done",c=S.sp.clients.find(x=>x.id===i.client_id);
    return setStage(i,to,()=>{const d=i.kind==="video"&&dealOf(c.id);
      say(`«${bdi(i.title)}» ${STAGE[to]}.${d&&!S.off?` فاضل ${counts(d).left} لـ${bdi(c.name)}.`:""}`,undoStage(id,to,i.stage))})},
  reopen:id=>{const i=find(id);return setStage(i,"todo",()=>say(`«${bdi(i.title)}» رجعت للمفتوح.`))},
  stage:(id,b)=>{const i=find(id),to=b.dataset.to;S.stages=null;if(i.stage!==to)return setStage(i,to,()=>say(`«${bdi(i.title)}» بقى ${STAGE[to]}.`,undoStage(id,to,i.stage)))},
  archive:id=>{const i=find(id);return save("space_item_archive",{p_id:id,p_on:true},()=>{S.edit=null;say(`«${bdi(i.title)}» اتأرشفت.`,()=>save("space_item_archive",{p_id:id,p_on:false},()=>say("رجعت.")))})},
  approve:()=>{const d=dealOf(S.view.id);return save("space_deal_approve",{p_id:d.id,p_version:d.version},()=>say("تمام، موافقتك اتسجلت."))},
  invite:()=>save("space_invite_create",{},r=>{S.link={url:location.origin+location.pathname+"#i="+r.token,until:r.expires_at};render()}),
  own:()=>{S.own=true},
  decline:id=>save("space_invite_answer",{p_space:undefined,p_id:id,p_yes:false,p_name:""},()=>{answered(id);say("تمام، الدعوة اتلغت.")},w=>{if(w==="invite_dead")answered(id)}),
  unlink:()=>save("space_invite_revoke",{},()=>{S.link=null;say("اللينك اتلغى. اللي في المساحة فاضلين زي ما هم.")}),
  copy:async()=>{try{await navigator.clipboard.writeText(S.link.url);say("اللينك اتنسخ. ابعته لشريكك.")}catch(_){$("link").select();say("اللينك متعلّم، انسخه من عندك.")}},
  logout:async()=>{try{await sbAuthReq("logout?scope=local",null,"POST",await sbToken())}catch(_){}   // this session only: the other devices, and the beta, stay signed in
    sbAdopt();if(!sbOther){sbSess=null;sbLS.set(SB_SESS,null);sbLS.set(LAST,null)}location.reload()},
  yes:key=>{const [k,id]=key.split(":");S.ask=null;
    if(k==="member"){const n=nameOf(id);return save("space_member_remove",{p_member:id},()=>{S.link=null;say(`${n} مبقاش في المساحة.`)})}
    if(k==="space"){S.closed=true;return save("space_archive",{},null,()=>{S.closed=false})}   // the next answer is «not a member»: SCREEN.out
    if(k==="mail")return save("space_invite_revoke",{p_id:id},()=>say("الدعوة اتلغت."));
    if(k==="reopen")return DO.reopen(id);
    if(k==="client"){const c=S.view.id;return save("space_client_archive",{p_id:c,p_on:true},()=>{location.hash="#/";say("العميل اتأرشف.",()=>save("space_client_archive",{p_id:c,p_on:false},()=>say("رجع.")))})}}};

const FORM={
  login:async f=>{S.note="";try{await sbSignIn(f.email.value.trim(),f.pw.value);
      if(S.relog&&sbSess.user.id===S.uid){say("");S.kept=!!sbLS.get(SB_SESS);await pull(true);render()}else await boot()}
    catch(e){S.note={bad:"الإيميل أو الباسورد مش مظبوط.",rate:"محاولات كتير. استنى دقيقة وجرّب تاني."}[e.message]||"مش عارفين نوصل. اتأكد من النت وجرّب تاني.";render()}},
  join:f=>{S.note="";return save("space_invite_accept",{p_token:S.invite.token,p_name:f.me.value},id=>{history.replaceState(null,"","#/");sbLS.set(LAST,id);boot()},w=>{if(w==="invite_dead")S.invite.info=null})},
  mail:f=>save("space_invite_email",{p_email:f.email.value},()=>{f.reset();say("الدعوة اتسجلت. قوله يدخل هنا بحسابه.")}),
  answer:f=>{S.note="";const id=f.dataset.id;return save("space_invite_answer",{p_space:undefined,p_id:id,p_yes:true,p_name:f.me.value},sp=>{history.replaceState(null,"","#/");sbLS.set(LAST,sp);boot()},w=>{if(w==="invite_dead")answered(id)})},
  create:f=>{S.note="";const id=draftId("space");return save("space_create",{p_id:id,p_name:f.name.value,p_my_name:f.me.value},()=>{S.ids={};sbLS.set(LAST,id);boot()})},
  client:f=>save("space_client_save",{p_name:f.elements.name.value},(_,id)=>{f.reset();location.hash="#/c/"+id},null,sending("client",f)),
  rename:f=>{const c=S.sp.clients.find(x=>x.id===S.view.id);return save("space_client_save",{p_id:c.id,p_name:f.elements.name.value,p_rev:S.client.rev},()=>{S.client=null;say("اتحفظ.")},
      w=>{const n=S.sp&&S.sp.clients.find(x=>x.id===c.id);if(w==="changed"&&n)S.client={rev:n.rev,clash:true}})},
  item:f=>{const k=f.dataset.kind,due=f.due?f.due.value:"",sent=f.title.value;
    return save("space_item_save",{p_client:S.view.id,p_kind:k,p_title:sent,p_assignees:readWho(f),p_due:due||null},()=>{say("اتضاف.");f.title.focus();
      if(f.title.value===sent){f.reset();S["typing-"+k]=false}},null,sending(k+S.view.id,f))},   // the next title may have been typed meanwhile
  edit:f=>{const e=S.edit,i=find(e.id);
    return save("space_item_save",{p_client:i.client_id,p_id:i.id,p_kind:i.kind,p_title:f.title.value,p_assignees:readWho(f,i),p_due:f.due.value||null,p_rev:e.rev},()=>{S.edit=null;say("اتحفظ.")},
      w=>{const n=find(e.id);if(w==="changed"&&n){e.rev=n.rev;e.clash=true}})},
  deal:f=>{const m=S.deal,k="deal"+S.view.id;
    if(f.ends.value<f.starts.value){say("«لحد يوم» لازم يبقى بعد «من يوم».");f.ends.focus();return}
    const old=dealOf(S.view.id);
    if(m&&m.mode==="new"&&old&&old.ends_on>=today()&&f.starts.value>today()&&m.gap!==f.starts.value){m.gap=f.starts.value;render();return}
    return save("space_deal_save",{p_client:S.view.id,p_id:m&&m.mode==="edit"?m.id:draftId(k),p_count:+f.count.value,p_starts:f.starts.value,p_ends:f.ends.value,p_price:f.price.value===""?null:+f.price.value,p_currency:f.price.value===""?null:f.cur.value,
        p_terms:f.terms.value,p_link:f.link.value,p_version:m&&m.mode==="edit"?m.version:null,p_replaces:m&&m.mode==="new"?m.id:null},
      ()=>{delete S.ids[k];S.deal=null;const w=active().filter(x=>x.id!==S.sp.me),d=dealOf(S.view.id),left=d?w.filter(x=>!d.approvals.some(a=>a.member_id===x.id)):[];say(left.length?`اتحفظ، ومستني موافقة ${and(left.map(x=>bdi(x.name)))}.`:"اتحفظ.")},
      w=>{const n=S.sp&&dealOf(S.view.id),mine=n&&n.id===S.ids[k];if(w!=="changed")return;delete S.ids[k];   // mine: saved before, its answer got lost
        if(n)S.deal=m&&m.mode==="new"&&!mine?{mode:"new",id:n.id,clash:true}:{mode:"edit",id:n.id,version:n.version,clash:true,form:m&&(m.form||m.mode)||"first"}})},
  pw:async f=>{let r=null;try{r=await sbUser({password:f.pw.value})}catch(_){}
    say(r&&r.ok?"الباسورد اتغيّر.":r?"معرفناش نغيّره. جرّب باسورد أقوى.":"مفيش نت. جرّب تاني.");if(r&&r.ok)f.reset()}};

document.addEventListener("click",async e=>{const b=e.target.closest("[data-do]");if(!b)return;
  if(S.busy)return;
  const r=DO[b.dataset.do](b.dataset.id,b);if(r)await r;else render()});
document.addEventListener("submit",e=>{const f=e.target.closest("[data-form]");if(!f)return;e.preventDefault();if(!S.busy)FORM[f.dataset.form](f)});
document.addEventListener("input",e=>{if(e.target.form&&e.target.form.id==="f-deal-first"&&!S.deal)S.deal={mode:"first"};
  const f=e.target.closest("[data-kind]");if(!f||e.target.name!=="title")return;
  const k="typing-"+f.dataset.kind,on=!!e.target.value.trim();if(on&&!S[k]){S[k]=true;render()}});
document.addEventListener("change",e=>{if(e.target.dataset.pick==="space"){if(S.busy){e.target.value=S.sp.id;return}putAway();closeAll();history.replaceState(null,"","#/");enter(e.target.value)}});
document.addEventListener("keydown",e=>{if(e.key!=="Escape"||S.screen!=="space")return;
  if(S.ask)return DO.no();
  const at=S.edit?S.edit.id:S.stages;if(!at&&!S.deal)return;
  S.edit=S.stages=S.deal=null;render();
  if(at&&$("i-"+at)&&document.activeElement===document.body)$("i-"+at).querySelector("button").focus()});

if(window.top!==window.self)$("app").textContent="افتح الصفحة لوحدها، مش جوه صفحة تانية.";   // never framed, so nobody can lay buttons over ours
else boot();
