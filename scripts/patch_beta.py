# 1 Nov: friends BETA (daftar-malek/beta/). Built from the demo page (patch_demo.py output): same sample data and welcome,
# but the data lives in a free Supabase project, one account per friend (Malek creates the accounts), so it follows them
# from phone to laptop. Row Level Security (supabase/beta/schema.sql) keeps every account's rows private.
# usage: python3 patch_beta.py demo.html beta.html
import sys, json, re
src = open(sys.argv[1], encoding="utf8").read()
def rep(old, new, count=1):
    global src
    n = src.count(old)
    if n != count: sys.exit("%s: expected %d match(es), found %d: %s" % (__file__.rsplit("/", 1)[-1], count, n, old[:80]))
    src = src.replace(old, new)

import os
SB_URL = os.environ.get("DAFTAR_SB_URL","https://example-project.supabase.co").strip().rstrip("/")  # your own Supabase project (also in the live page, for the shared clients: build.py)
SB_KEY = os.environ.get("DAFTAR_SB_KEY","sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS")   # publishable key: meant to be public, RLS protects the data

if not (SB_URL and SB_KEY): sys.exit("patch_beta.py: DAFTAR_SB_URL or DAFTAR_SB_KEY is empty: nobody could sign in")

# ---------- identity ----------
rep('"demo:"+x', '"beta:"+x')
rep('<title>دفتري (تجربة)</title>', '<title>دفتري</title>')
# 19 Nov, friend feedback F1 (zezooo1mazen): "don't give me edit/script, not everyone works like Malek".
# Friends start with no kinds except a neutral personal pair; each friend adds their own from Settings (+ نوع).
rep('''const KINDS={work:[],
  content:[["script","اسكريبت"],["shoot","تصوير"],["edit","إيديت"],["visual","تغذية بصرية"]],
  study:[["edit","إيديت"],["cyber","سايبر"]],
  side:[["spices","بهارات"],["cake","كيك"],["claude","كلود والدفتر"]],
  personal:[["family","عيلة ومشاوير"],["health","صحة ورياضة"]]};''',
'''const KINDS={work:[],content:[],study:[],side:[],
  personal:[["family","عيلة ومشاوير"],["health","صحة ورياضة"]]};''')
rep('placeholder="ضيف تاسك… مثلاً: تسليم فيديو فيا بكره !"', 'placeholder="ضيف تاسك… مثلاً: اشتري هدية بكره !"')
rep('placeholder="مثلاً: تسليم فيديو الطعمية"', 'placeholder="مثلاً: شراء هدية"')
# 9 Dec 2026: the assistant script now checks who is asking. The request carries the account's session token; the script asks Supabase whether it is valid and counts per account.
# 12 Dec 2026 (review 1.6), WHICH TOKEN: `token` is the signed-in account's Supabase ACCESS token (sbSess.access_token, a JWT that lives
# about an hour). It is NOT the refresh token and not the publishable key. Until it expires it is a bearer credential for every row of
# that account (RLS lets its holder read and change them), and it is posted together with the open tasks to the Apps Script web app in
# DEMO_AI_URL. That script's source is not in this repo (appscript/ is private), so it cannot be reviewed here: it must only pass
# the token to Supabase /auth/v1/user to check it, and never log or store the request body. Moving the call to a Supabase Edge
# Function (the platform checks the JWT, the token never leaves Supabase) is the owner's decision; nothing in the request changed here.
rep('const body={action:"ai",system:msgs[0].content,', 'const body={action:"ai",token:(typeof sbToken==="function"&&sbSess)?await sbToken().catch(()=>""):"",system:msgs[0].content,')
rep('throw aiErr(j.err==="limit"?"limit":"net",j.detail||j.err||"")', 'throw aiErr(j.err==="limit"||j.err==="user_limit"||j.err==="auth"?j.err:"net",j.detail||j.err||"")')
rep('e.message==="limit"?"خلصت الحدود المجانية للنهارده أو للدقيقة دي. جرّب كمان شوية، أو غيّر الموديل من الإعدادات.":', 'e.message==="user_limit"?"وصلت للحد اليومي للمساعد. كمّل بكره.":e.message==="auth"?"سجّل الدخول تاني عشان المساعد يشتغل.":e.message==="limit"?"خلصت الحدود المجانية للنهارده أو للدقيقة دي. جرّب كمان شوية، أو غيّر الموديل من الإعدادات.":')
a = src.index('<div class="test-flag demo-flag">'); b = src.index("</div>", a) + len("</div>")
src = src[:a] + src[b:]   # no permanent banner: the first-run card says what the beta is

# ---------- welcome: decided by the account (config/app.welcomed), samples are written into the account ----------
rep('if(LS.getItem("welcomed"))return;', '')
# the beta starts EMPTY (Malek, 1 Nov): no samples, no «بأمثلة / فاضي» choice; the tour explains the rest
rep('''const st=w.querySelector('input[name="wl-start"]:checked').value;''', 'const st="empty";')
a = src.index('if(st==="empty")'); e = "location.reload()})}"; b = src.index(e, a) + len(e)
src = src[:a] + '''db.collection("config").doc("app").update(Object.assign({welcomed:true},nm?{name:"دفتر "+nm}:{}));
    /* 9 Dec: a new account starts with a smaller menu (the journal is one tick away in Settings), so the first screen is not crowded */
    try{if(!menuHide.size){menuHide=new Set(["journal"]);db.collection("config").doc("menu").set({hidden:[...menuHide]});render()}}catch(_){}
    w.remove();setTimeout(betaIntro,250)})}''' + src[b:]
src = re.sub(r'<div class="wl-pick".*?</div>', '', src, count=1, flags=re.S)
rep("setTimeout(demoWelcome,0);\n", "")

# ---------- meetings: the calendar row in settings stays (#45: every account can link its own calendar) ----------
# 19 Nov: a friend opened «اربطه عشان يتضاف لوحده» from the meeting line and Google refused the Apps Script step.
# So that link goes from the quick line (the link-up is in Settings); and until it is done every meeting gets a calendar button that opens
# Google Calendar with the meeting filled in (a real link, so phone pop-up blockers don't eat it). He presses Save there.
rep('''هيفتح الكالندر متكتب · <a href="#" data-calsetup="1">اربطه عشان يتضاف لوحده</a>''', '''هيفتح جوجل كالندر متكتب، دوس Save هناك. وتقدر تفتحه تاني من زرار الكالندر جنب الميتنج''')
rep('''      <button type="button" class="x" data-meetdel="${esc(m.id)}" aria-label="امسح الميتنج">×</button></div>`}''',
'''      ${calCfg&&m.calId?"":`<a class="x meet-cal" href="${esc(calUrl(m))}" target="_blank" rel="noopener" aria-label="ضيفه لجوجل كالندر" title="ضيفه لجوجل كالندر"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="5" width="16" height="15" rx="2"/><path d="M8 3v4M16 3v4M4 10h16M12 13v5M9.5 15.5h5"/></svg></a>`}<button type="button" class="x" data-meetdel="${esc(m.id)}" aria-label="امسح الميتنج">×</button></div>`}''')
src = src.replace('</style>', '.meet .meet-cal{display:inline-grid;place-items:center;color:var(--muted);text-decoration:none}.meet .meet-cal:hover{color:var(--accent)}\n</style>', 1)

# a new account has no personal routine: the three defaults (الورد، أذكار الصباح والمساء) are Malek's; each person adds their own in Settings
rep('let routineItems=[{id:"ward",t:"الورد اليومي"},{id:"sabah",t:"أذكار الصباح"},{id:"masaa",t:"أذكار المساء"}], routineDays={}', 'let routineItems=[], routineDays={}')

# this page was at /beta/ until it became the main address (#45): what the device keeps for it by address keeps those names, so nothing has to be copied
rep('const AT=location.pathname.replace(/\\/old\\/$/,"/");', 'const AT=/\\/beta\\/[^/]*$/.test(location.pathname)?location.pathname:new URL("beta/",location.href).pathname;')
# the owner's look and the name of his journal folder, from the GitHub notebook that was at this address: once, and not again after
# signing out (the mark has no «beta:»), or the next person would get them. In the small script at the top, before the look is read
rep('const THEME_KEY="daftar-theme";', '''try{if(localStorage.getItem("gh-cfg")&&!localStorage.getItem("daftar-look-from-gh")){for(const k of ["daftar-theme","daftar-dark","daftar-look","jFolder"]){const v=localStorage.getItem(k);if(v!==null&&LS.getItem(k)===null)LS.setItem(k,v)}localStorage.setItem("daftar-look-from-gh","1")}}catch(_){}
const THEME_KEY="daftar-theme";''')
# ---------- accounts, storage, feedback ----------
# the session is the notebook's own (src/js/43_account.js): the beta's project, and the storage names friends' browsers already have, without «beta:»
rep('const SB_URL="", SB_KEY="", SB_SESS="daftar-share-session";', "const SB_URL=%s, SB_KEY=%s, SB_SESS=\"daftar-beta-session\";" % (json.dumps(SB_URL), json.dumps(SB_KEY)))
a = src.index("const sbLS={"); b = src.index("\n", a); src = src[:a] + src[a:b].replace("LS.getItem", "localStorage.getItem").replace("LS.removeItem", "localStorage.removeItem").replace("LS.setItem", "localStorage.setItem") + src[b:]
# someone who had only the shared clients, signed in at the main address before the accounts came there: that session is this one now. Moved, never copied: a refresh
# token works once. Another account's does not stay behind on the device
rep('let sbSess=sbLS.get(SB_SESS);', '''let sbSess=sbLS.get(SB_SESS),btShared=/^#\\/shared/.test(location.hash)||!!LS.getItem("shared-first");   // btShared: they came for the shared clients. Kept until the tour is done
{const k="daftar-share-session",s=sbLS.get(k);if(s){if(!sbSess&&sbLS.set(SB_SESS,s)){sbSess=s;btShared=true}sbLS.set(k,null)}if(btShared)try{LS.setItem("shared-first","1")}catch(_){}}''')
# the page opens where it was left, also at the shared clients: for a partner they are all there is
rep('["today","upcoming","focus","all","clients","notes","content","week","analytics","watch"].includes(v)', '["today","upcoming","focus","all","clients","notes","content","week","analytics","watch","shared"].includes(v)')
beta = r'''/* ===== beta: accounts and storage on Supabase =====
   one generic table docs(user_id, col, id, data): every collection of the app is a set of rows. Writes show on screen at once,
   then go out per collection (debounced): new rows in one request, changed rows one by one; unsent changes stay in this browser and go out on the next open.
   The session itself (sbSess, sbToken, sbRest) is src/js/43_account.js. What a user can read or change is decided by Row Level Security on the server. */
const sbStable=o=>o&&typeof o==="object"?Array.isArray(o)?"["+o.map(sbStable).join(",")+"]":"{"+Object.keys(o).sort().map(k=>JSON.stringify(k)+":"+sbStable(o[k])).join(",")+"}":JSON.stringify(o);
/* another tab logged out, or the browser data was cleared (key null): drop the session here too and go to the login screen.
   Another tab signed in: a tab waiting on the login screen, or running as another account, starts again. */
addEventListener("storage",e=>{if(e.key!==null&&e.key!==SB_SESS)return;
  /* a logout clears the stored queue: put this tab's unsent edits back before the reload. Only then: a sign-in does not clear it, and
     storing it again could bring back an edit the other tab has already sent. */
  if(!sbLS.get(SB_SESS)){if(sbSess){const d=sbDb();if(d)btPut();sbSess=null;if(d){d.sync();if(d.busy())d.savePending();
      /* the first tab removed the offline copy, and putting the words in the queue stored it again. Then nothing more is written here, unless something is still unsent or unsaved: the browser asks before leaving, and after «stay» the page goes on */
      sbLS.set(d.ck,null);d.noCache=true;if(!d.busy()&&!fDirty&&!fBusy&&!fSaving&&!calBusy)btStop()}location.reload()}return}
  if(document.getElementById("bt-login")){location.reload();return}
  sbAdopt();if(sbOther)location.reload()});
async function sbUser(body){
  const t=await sbToken(),r=await sbAuthReq("user",body,"PUT",t);
  if(r.status!==401&&r.status!==403)return r;
  sbRefused(t);return sbAuthReq("user",body,"PUT",await sbToken())}
/* why the server refused a row for what is in it: "big" = over the size limit in schema.sql (check violation 23514, or 413), "text" = a character
   Postgres cannot store. "" = anything else (network, 5xx, another 400): not about one row, thrown and tried again later. */
const sbBad=(status,t)=>status===413||(status===400&&/"23514"/.test(t))?"big":status===400&&/"(22P02|22P05|PGRST102)"/.test(t)?"text":"";
/* Postgres refuses half an emoji (a text cut in the middle of one) and the NUL character: they are left out of every edit, names of fields too */
const sbClean=v=>typeof v==="string"?v.replace(/[\0\uD800-\uDFFF]/gu,""):Array.isArray(v)?v.map(sbClean):v&&typeof v==="object"?Object.fromEntries(Object.entries(v).map(([k,x])=>[sbClean(k),sbClean(x)])):v;
/* add rows that are not there yet; returns the refused ones [{id, why}]. added(ids) is called after each request that worked, so what is on the server
   is known even when a later one fails. A row in neither list was there already, and is left as it is.
   One refused row fails the whole request, so the batch is halved until only the bad ones are left. */
async function sbInsert(rows,added){if(!rows.length)return[];
  const r=await sbRest("docs?on_conflict=user_id,col,id&select=id",{method:"POST",headers:{"Prefer":"resolution=ignore-duplicates,return=representation"},body:JSON.stringify(rows)});
  if(r.ok){if(added)added((await r.json()).map(x=>x.id));return[]}let t="";try{t=(await r.text()).slice(0,200)}catch(_){}
  const why=sbBad(r.status,t);if(!why)throw sbErr(r,t);
  if(rows.length===1)return[{id:rows[0].id,why}];const h=rows.length>>1;
  return[...await sbInsert(rows.slice(0,h),added),...await sbInsert(rows.slice(h),added)]}
/* 24 Dec (#45): replace a row only while it is the one we read (its updated_at, which the server changes on every write). "ok", "miss" = another
   device changed or deleted it meanwhile and nothing was written, else why it was refused. Before, two devices saving a row at the same
   moment both wrote it whole, and the first one's edit was lost even when it was to another field. The same field is still the last one's. */
async function sbReplace(col,id,data,at){
  const r=await sbRest("docs?col=eq."+encodeURIComponent(col)+"&id=eq."+encodeURIComponent(id)+"&updated_at=eq."+encodeURIComponent(at)+"&select=id",{method:"PATCH",headers:{"Prefer":"return=representation"},body:JSON.stringify({data,updated_at:new Date().toISOString()})});
  if(r.ok)return(await r.json()).length?"ok":"miss";let t="";try{t=(await r.text()).slice(0,200)}catch(_){}
  const why=sbBad(r.status,t);if(!why)throw sbErr(r,t);return why}
/* ids for a PostgREST in.(…) filter, 50 at a time and encoded, so a big batch cannot make a URL the server refuses */
const sbIdParts=ids=>{const out=[];for(let i=0;i<ids.length;i+=50)out.push(encodeURIComponent(ids.slice(i,i+50).map(x=>'"'+String(x).replace(/"/g,"")+'"').join(",")));return out};
const sbLog=name=>/^events-/.test(name);
const sbErr=(r,t)=>Object.assign(new Error("http "+r.status+" "+t),{wait:sbWait(r)});
async function sbHttp(r){let t="";try{t=(await r.text()).slice(0,200)}catch(_){}throw sbErr(r,t)}
/* one tab at a time saves a section: a save reads the rows, puts the edits on top and writes them, and a second tab doing the same in between
   would be written over. A browser can freeze a tab that holds its turn, so after 90 s of waiting the save goes ahead without it. A big save on a slow line can also take
   that long: send() notes every row as it is written, so the tab that goes ahead leaves those out, and a tab that wakes later sees that its edits are gone. */
async function sbTurn(key,fn){if(!navigator.locks)return fn();
  const c=new AbortController(),t=setTimeout(()=>c.abort(),90000);let mine=false;
  try{return await navigator.locks.request(key,{signal:c.signal},()=>{mine=true;clearTimeout(t);return fn()})}
  catch(e){if(mine||!c.signal.aborted)throw e;return fn()}
  finally{clearTimeout(t)}}
/* an edit's key: when it was made, a number that goes up within the same millisecond, and a random end */
let sbAt=0,sbSeq=0;const sbKey=()=>{const t=Math.max(Date.now(),sbAt);sbSeq=t===sbAt?sbSeq+1:0;sbAt=t;return t.toString(36)+"_"+sbSeq.toString(36).padStart(3,"0")+Math.random().toString(36).slice(2,8)};
/* the order edits were made in. A key from before 25 Dec has no number, and an older edit has no key at all: it goes first */
const sbWhen=o=>(o.k||"").slice(0,(o.k||"")[8]==="_"?12:8), sbOrder=(a,b)=>{a=sbWhen(a);b=sbWhen(b);return a<b?-1:a>b?1:0};
/* edits a tab from before 25 Dec does not know: create, and an update with conditions. It would take them for a delete, so they wait
   under a key of their own that it does not read. Every edit of a sheet and of the switch goes there (r), with or without a condition: they stay together and in order. */
const sbRule=o=>o.t==="create"||!!o.r;
class SupabaseDB{
  constructor(uid){this.uid=uid;this.files={};this.authBad=false;
    this.pk="sbdb:"+uid+":pending";this.xk="sbdb:"+uid+":patches";this.nk="sbdb:"+uid+":rules";this.ck="sbdb:"+uid+":cache";this.sk="sbdb:"+uid+":sent";
    this.until=0;this.lsBad=this.noCache=false;this.mySent=new Set();this.oldKeys={};
    this.pending=this.stored()||{};this.cache=sbLS.get(this.ck)||{};
    this.sync();   // a page closed in the middle of a save left edits here that are already on the server: they must not be shown over newer ones
    /* lists of sent edits of sections nobody writes any more (the event history has one a month). After sync(), which needs them */
    try{Object.keys(localStorage).filter(k=>k.startsWith(this.sk+":")).forEach(k=>{if(!Object.values(sbLS.get(k)||{}).some(t=>Date.now()-t<6048e5))localStorage.removeItem(k)})}catch(_){}
    /* another tab of this account changed the shared queue or the offline copy */
    addEventListener("storage",e=>{if(e.key===this.pk||e.key===this.xk||e.key===this.nk)this.sync();
      else if(e.key===this.ck){const c=sbLS.get(this.ck)||{};for(const n in c)if(!this.files[n])this.cache[n]=c[n]}});
    setTimeout(()=>this.openWaiting(),5000);
    addEventListener("online",()=>this.resume());
    setInterval(()=>{if(!document.hidden)this.poll()},60000);   // 12 Dec (review 4.1): not in a hidden tab; the line below polls when it is shown again
    document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="visible"){this.resume();this.poll()}});
    addEventListener("beforeunload",e=>{if(this.busy()){e.preventDefault();e.returnValue=""}});}
  busy(){return !sbGone&&(Object.values(this.files).some(f=>f.inflight||f.timer)||Object.values(this.pending).some(a=>a&&a.length))}
  /* edits that can still go out: not the ones on a row the server refused, until that row is edited again (f.bad[id].k = the keys of its edits then) */
  open(name){const f=this.files[name],l=this.pending[name]||[];if(!f)return l;const more=new Set(l.filter(o=>f.bad[o.id]&&!f.bad[o.id].k.includes(o.k)).map(o=>o.id));return l.filter(o=>!f.bad[o.id]||more.has(o.id))}
  sending(){return Object.values(this.files).some(f=>f.inflight||f.timer)||Object.keys(this.pending).some(n=>this.open(n).length)}
  big(){for(const n in this.files)for(const id in this.files[n].bad){const b=this.files[n].bad[id];return "«"+b.t+"» "+(b.why==="text"?"فيه رمز تالف ولا يمكن حفظه. احذفه وأضفه من جديد":"كبير أوي ومش بيتحفظ. قصّره أو قسّمه")}return ""}
  saved(){if(this.sending())return;const t=this.big();if(t)setSync("err",t);else if(Object.values(this.files).every(x=>x.loaded))setSync("","اتحفظ")}
  /* ms left of the wait the server asked for. sbWait gives an hour at most, so more than that means the device's clock was put back: the wait is over */
  left(){const l=this.until-Date.now();if(l>3600000)this.until=0;return l>0&&l<=3600000?l:0}
  /* why nothing goes out now. No minutes in the pill: on a phone every new text there is shown as a toast. tap = asked for by hand, so say how long */
  why(tap){const left=this.left();return sbOther?"فيه حساب تاني مفتوح على المتصفح ده. افتح الصفحة من جديد":this.lsBad&&this.busy()?"مساحة المتصفح مليانة، ماتقفلش الصفحة"
    :left>0?"السيرفر طالب نستنى"+(tap?". هيحاول لوحده بعد "+fmtMin(Math.ceil(left/60000)):""):"مش متصل، هيحاول تاني"}
  /* true when waiting a few seconds cannot help (logout, export and import wait for the queue) */
  held(){return sbOther||(this.lsBad&&this.busy())||this.left()>0}
  /* true when what is saved now stays on this device for a while: no message may say only «saved». Wider than held(): the network may come back in a second */
  onlyHere(){return this.authBad||this.held()||navigator.onLine===false||Object.values(this.files).some(f=>(f.retry||f.down)&&(this.pending[f.name]||[]).length)}
  /* the stored queue, null when there is none. An edit stored by the version before 23 Dec has no key: it gets one here, and is marked
     (old) because a page of that version keeps no list of what it sent */
  stored(){const x=sbLS.get(this.xk),r=sbLS.get(this.nk),st=queueJoin(queueJoin(sbLS.get(this.pk),x),r);let put=false;if(!st)return null;
    /* a new edit comes after all that wait, also when the clock was put back since */
    for(const n in st)for(const o of st[n]||[])if(o.k)sbAt=Math.max(sbAt,(parseInt(o.k.slice(0,8),36)||0)+1);
    if(x||r)for(const n in st)st[n]=[...(st[n]||[])].sort(sbOrder);   // joined from three lists: back in the order they were made
    const seen={};   // in a full storage the keys cannot be stored: remembered here, or each look would give the same edit another key
    for(const n in st)for(const o of st[n]||[])if(!o.k){const j=n+JSON.stringify(o),i=j+(seen[j]=(seen[j]||0)+1);o.k=this.oldKeys[i]=this.oldKeys[i]||sbKey();o.old=1;put=true}
    if(put&&this.keep(st))this.oldKeys={};return st}
  /* the queue is kept in three keys: conditions (sbRule), patches (38_doc_merge.js) and the rest */
  keep(q){const by=f=>Object.fromEntries(Object.entries(q).map(([n,l])=>[n,(l||[]).filter(f)])),r=by(sbRule),rest=by(o=>!sbRule(o));
    const a=this.store(this.nk,Object.values(r).some(l=>l.length)?Object.fromEntries(Object.entries(r).filter(y=>y[1].length)):null),b=this.store(this.xk,queuePatches(rest));
    return this.store(this.pk,queueRest(rest))&&a&&b}
  /* a section with waiting edits that this page has not opened (another tab's, or left from the last visit: the daily sheet, a video script) is opened, so they go out */
  openWaiting(){if(!this.authBad)for(const n in this.pending)if((this.pending[n]||[]).length&&!this.files[n])this.file(n)}
  /* keys of a section's edits that were sent, by any tab: {key: when}, kept for a week in case a frozen tab wakes with one of them. Written only
     in that section's turn, so tabs do not write over each other. Only random keys, so a logout leaves them: a frozen tab may wake after it.
     mySent: what this tab sent, for when the browser storage is full and the list cannot be stored. */
  sentKeys(name){return sbLS.get(this.sk+":"+name)||{}}
  noteSent(name,keys){const now=Date.now(),l=this.sentKeys(name);for(const k in l)if(now-l[k]>6048e5)delete l[k];
    keys.forEach(k=>{l[k]=now;this.mySent.add(k)});this.store(this.sk+":"+name,l)}
  /* 23 Dec (#45 step 3): the stored queue is shared by every open tab of the account. Before using it: take in what other tabs added (and show it),
     drop what was already sent (sending it again could undo a newer edit), and put back an edit that is in neither, because another tab
     stored the queue without it.
     No stored queue at all = it was cleared by a logout or with the browser data: nothing is put back here (the session's storage event does that).
     Another tab's edits are sent from here too, but only after 5 s, in case that tab was closed before it could. */
  sync(){const all=this.stored(),st=all||{};let put=false;
    for(const name of new Set([...Object.keys(st),...Object.keys(this.pending)])){
      const mine=this.pending[name]||[],inQ=st[name]||[];if(!mine.length&&!inQ.length)continue;
      const keys=this.sentKeys(name),gone=o=>o.k in keys||this.mySent.has(o.k),f=this.files[name];
      const has=new Set(mine.map(o=>o.k)),inSt=new Set(inQ.map(o=>o.k)),left=inQ.filter(o=>!gone(o)),got=left.filter(o=>!has.has(o.k));
      const past=o=>gone(o)||(all&&o.old&&!inSt.has(o.k)),sent=mine.filter(past),lost=mine.filter(o=>!past(o)&&!inSt.has(o.k));
      if(all&&(lost.length||left.length<inQ.length))put=true;
      /* edits put back go where they were made: a key starts with its time */
      this.pending[name]=lost.length&&left.length?left.concat(lost).sort(sbOrder):left.concat(lost);
      if(got.length&&!f)setTimeout(()=>this.openWaiting(),5000);
      if(!f)continue;
      /* sent by another tab: an answer being read now may be older than that, the poll must know the row (see send), and a row refused here may have been shortened there */
      if(sent.length){const wait=new Set(this.pending[name].map(o=>o.id));f.w++;sent.forEach(o=>{if(f.st&&f.docs[o.id])f.st[o.id]="";if(!wait.has(o.id))delete f.bad[o.id]});
        if(!this.pending[name].length&&!f.inflight){clearTimeout(f.timer);f.timer=null;this.saved()}}
      if(got.length){got.forEach(o=>this.apply(f.docs,o,name));f.w++;this.emit(name);if(!f.timer&&!f.inflight)this.flushSoon(name,5000)}}
    if(put)this.savePending()}
  file(name){if(!this.files[name]){const c=this.cache[name];
      this.files[name]={name,docs:c?c.docs:{},subs:[],loaded:!!c,inflight:false,timer:null,again:false,retry:0,w:0,bad:{},gone:{},down:false};
      if(c)setTimeout(()=>onArrival(()=>this.emit(name)),0);
      /* the event history is only added to: what is there is not read, a month of it for one line */
      if(sbLog(name)){Object.assign(this.files[name],{loaded:true,fresh:true,st:{}});setTimeout(()=>this.flushSoon(name,10),0)}
      else this.load(name);}
    return this.files[name]}
  /* the server said how long to wait, and the limit is on the account or the device, not on one section: nothing is asked for before then */
  load(name){const f=this.files[name],left=this.left();clearTimeout(f.retryT);f.retryT=null;
    if(left>0){f.retryT=setTimeout(()=>this.load(name),left);return Promise.resolve()}
    return f.reading=this.fetch(name).then(()=>this.flushSoon(name,10)).catch(e=>this.fail(name,e))}
  /* the network is back, or the page is shown again: what waits for its next try goes now, unless the server asked to wait */
  resume(){if(this.authBad||this.left()>0)return;
    for(const n in this.files){const f=this.files[n];if(f.retryT)this.load(n);else if(f.retry&&f.timer)this.flushSoon(n,10)}}
  /* asked before the page writes something by itself (closing old sheets, logging postponements): true = the server answered just now that these
     sections are the ones in memory, a newer row is read first. Having been read once is not enough: a phone keeps a page for days. */
  async current(names){const fs=names.map(n=>this.files[n]);
    if(this.authBad||this.left()>0||!fs.every(Boolean))return false;
    await Promise.all(fs.map(f=>f.fresh||f.reading));   // the first read may still be on its way
    for(const f of fs){if(!f.fresh||this.left()>0)return false;
      try{let ok=false;for(let i=0;i<3&&!ok;i++)ok=await this.fetchNew(f.name);   // not up to date = something was written here while it was read
        if(!ok)return false}
      catch(e){if(e&&e.message==="auth"){this.authBad=true;sbNeedLogin()}else this.waitFor(e);return false}}
    return true}
  waitFor(e){if(e&&e.wait)this.until=Math.max(this.until,Date.now()+e.wait)}
  /* 12 Dec (review 4.1): light=true reads only id + updated_at (the poll); the full read also keeps each row's updated_at in f.st */
  async rows(name,light){const out={},st={};let off=0;
    for(;;){const r=await sbRest("docs?select=id,"+(light?"":"data,")+"updated_at&col=eq."+encodeURIComponent(name)+"&order=id.asc&limit=1000&offset="+off);
      if(!r.ok)await sbHttp(r);const rows=await r.json();rows.forEach(x=>{out[x.id]=x.data;st[x.id]=x.updated_at});
      if(rows.length<1000)break;off+=1000}
    return light?st:(this.files[name].st=st,out)}
  /* the poll: compare every row's updated_at with the one we hold; download the data of rows that are new or whose stamp differs,
     drop rows that are gone. Nothing changed = one small request and no comparing of whole collections. The stamps are compared for
     equality only, so a device with a wrong clock cannot hide a change. */
  /* true when it is up to date now */
  async fetchNew(name){const f=this.files[name];if(!f.st)return this.fetch(name);
    const w=f.w,old=f.st,st=await this.rows(name,true);
    const ch=Object.keys(st).filter(id=>st[id]!==old[id]),gone=Object.keys(old).filter(id=>!(id in st));
    if(ch.length>300)return this.fetch(name);   // after a big import elsewhere one full read is fewer requests than 50 rows at a time
    if(ch.length||gone.length){
      const got=ch.length?await this.rowsByIds(name,ch):{},ids=[...ch,...gone],was=sbStable(ids.map(id=>f.docs[id]));
      if(f.w!==w||f.st!==old)return;   // something was written here while we were reading, or another read finished first: this answer is older than the screen, the next poll looks again
      ch.forEach(id=>{if(id in got)f.docs[id]=got[id];else if(id in old)st[id]=old[id];else delete st[id]});const left={...f.docs};gone.forEach(id=>{delete left[id]});this.keepGone(name,left);f.docs=left;
      f.st=st;this.replay(name);
      if(sbStable(ids.map(id=>f.docs[id]))!==was){this.remember(name);onArrival(()=>this.emit(name))}}
    this.saved();return true}
  async fetch(name){const f=this.files[name];let docs;
    for(let i=0;i<3;i++){const w=f.w;docs=await this.rows(name);if(f.w===w)break}   // written here meanwhile: this answer is older than the screen, read again
    const before=f.loaded?sbStable(f.docs):null;this.keepGone(name,docs);f.docs=docs;f.down=false;this.replay(name);
    const first=!f.loaded,answered=!f.fresh;f.loaded=f.fresh=true;
    if(first||sbStable(f.docs)!==before){this.remember(name);onArrival(()=>this.emit(name))}
    else if(answered&&name==="journal")onArrival(()=>this.emit(name));   // nothing new, but the server has answered: days waiting for their Obsidian file go on (jFileTurn)
    this.saved();return true}
  /* a row that is not on the server any more and has an edit waiting here: the copy we had is kept for «رجوع» (see send), also when the page was closed meanwhile */
  keepGone(name,docs){const f=this.files[name];for(const o of this.pending[name]||[])if((o.t==="update"||o.patch)&&!(o.id in docs)&&f.docs[o.id])f.gone[o.id]=f.docs[o.id]}
  replay(name){const f=this.files[name];for(const op of this.pending[name]||[])this.apply(f.docs,op,name)}
  /* 23 Dec (#45 step 3, as in the GitHub store): update never creates. An edit that arrives after the row was deleted (here or on another device) is
     dropped, not turned into a row with only the edited fields. Settings rows (config) are never deleted and are first written with update, so there it still creates.
     create, unless and merge as in the GitHub store (35_github_store.js): made only when there is none; left out when the status is one of these;
     groups of answers are added into the stored group. */
  applyOne(d,op,name){
    if(op.patch)return docPatch(d,op.patch);
    if(op.t==="set")return clone(op.d);
    if(op.t==="create")return d||clone(op.d);
    if(op.t!=="update"||!(d||name==="config"))return undefined;
    if(d&&op.unless&&op.unless.includes(d.status))return d;
    const x=clone(op.d);for(const k of op.merge||[])if(x[k])x[k]={...((d||{})[k]||{}),...x[k]};
    return{...(d||{}),...x}}
  /* st, when given, gets each row's updated_at */
  async rowsByIds(name,ids,st){const out={};
    for(const part of sbIdParts(ids)){
      const r=await sbRest("docs?select=id,data"+(st?",updated_at":"")+"&col=eq."+encodeURIComponent(name)+"&id=in.("+part+")");
      if(!r.ok)await sbHttp(r);(await r.json()).forEach(x=>{out[x.id]=x.data;if(st)st[x.id]=x.updated_at})}
    return out}
  apply(docs,op,name){const d=this.applyOne(docs[op.id],op,name);if(d===undefined)delete docs[op.id];else docs[op.id]=d}
  /* the offline copy can be rebuilt, the queue cannot: when the browser storage is full the copy is dropped to make room */
  store(k,v){if(sbLS.set(k,v))return true;sbLS.set(this.ck,null);this.noCache=true;return sbLS.set(k,v)}
  /* the event history is written by this device alone and never shown: kept, it would only fill the browser, month after month */
  remember(name){if(sbLog(name))return;const f=this.files[name];
    /* 24 Dec: the offline copy is only ever a copy of something loaded (as in the GitHub store) */
    if((name==="videoscripts"||name==="config")&&!f.loaded&&!this.cache[name])return;
    this.cache[name]={docs:f.docs};if(this.noCache||sbLS.set(this.ck,this.cache))return;
    sbLS.set(this.ck,null);this.noCache=true;toast("مساحة المتصفح مليانة: الدفتر مش هيفتح من غير نت")}
  savePending(){this.lsBad=!this.keep(this.pending)}
  fail(name,e){const f=this.files[name];
    if(e&&e.message==="auth"){this.authBad=true;sbNeedLogin();return}
    f.down=true;this.waitFor(e);this.lastErr=String(e&&e.message);setSync("err",this.why());f.subs.forEach(s=>!f.loaded&&s.err&&s.err(e));
    clearTimeout(f.retryT);f.retryT=setTimeout(()=>this.load(name),(e&&e.wait)||15000)}
  emit(name){const f=this.files[name];if(!f.loaded&&!this.cache[name])return;for(const s of f.subs)this.deliver(f,s)}
  deliver(f,s){
    /* the settings rows are one section: a row's subscriber is called only when its own row changed */
    if(s.docId){const d=f.docs[s.docId],sig=sbStable(d)||"-";if(s.sig===sig)return;s.sig=sig;s.fn({id:s.docId,exists:!!d,data:()=>d?clone(d):undefined});return}
    let ids=Object.keys(f.docs);if(s.where){const [k,op,v]=s.where;ids=ids.filter(id=>{const x=f.docs[id][k];return op===">="?x>=v:op==="=="?x===v:op==="<="?x<=v:true})}
    s.fn({docs:ids.map(id=>({id,exists:true,data:()=>clone(f.docs[id])}))})}
  write(name,op){if(sbGone)return Promise.resolve();const f=this.file(name);this.sync();op=sbClean(op);op.k=sbKey();(this.pending[name]=this.pending[name]||[]).push(op);f.w++;this.savePending();
    this.apply(f.docs,op,name);this.remember(name);this.emit(name);this.flushSoon(name,700);return Promise.resolve()}
  flushSoon(name,ms){const f=this.files[name];if(!f||!(this.pending[name]||[]).length)return;clearTimeout(f.timer);f.timer=setTimeout(()=>{f.timer=null;this.flush(name)},ms);if(this.lsBad||this.left()>0)setSync("err",this.why());else setSync("busy","بيحفظ…")}
  flushAll(){Object.keys(this.files).forEach(n=>this.flushSoon(n,10))}
  async flush(name){
    const f=this.files[name];if(!f.loaded||this.authBad)return;
    if(f.inflight){f.again=true;return}
    const left=this.left();
    if(left>0&&this.open(name).length){clearTimeout(f.timer);f.timer=setTimeout(()=>{f.timer=null;this.flush(name)},left);setSync("err",this.why());return}
    this.sync();clearTimeout(f.timer);f.timer=null;if(!this.open(name).length){this.saved();return}
    f.inflight=true;if(!this.lsBad)setSync("busy","بيحفظ…");
    try{await sbTurn(this.pk+":"+name,()=>this.send(name))}
    catch(e){f.inflight=false;
      if(e.message==="auth"){this.authBad=true;sbNeedLogin();return}
      this.waitFor(e);this.lastErr=String(e&&e.message);f.retry=Math.min(f.retry+1,5);setSync("err",this.why());
      clearTimeout(f.timer);f.timer=setTimeout(()=>{f.timer=null;this.flush(name)},e.wait||2000*2**f.retry);return}
    f.retry=0;f.inflight=false;
    if(f.again||this.open(name).length){f.again=false;return this.flush(name)}
    this.saved()}
  /* one save of a section, in this tab's turn: another tab may have sent some of the edits while we waited for it */
  async send(name){const f=this.files[name];this.sync();
    const ops=this.open(name);if(!ops.length)return;
    const ids=[...new Set(ops.map(o=>o.id))],add=[],put=[],del=[],fresh={},st={},done=new Set(),no={};let err=null;
    /* noted row by row: a page closed in the middle, or a tab that takes over, must not send a row again over a newer edit */
    const wrote=l=>{l.forEach(id=>done.add(id));this.noteSent(name,ops.filter(o=>l.includes(o.id)).map(o=>o.k))};
    /* re-read the rows we are about to write and apply our changes on top, so an edit made on another device meanwhile is not overwritten by an older copy */
    /* 12 Dec (review 7.10): if the re-read fails nothing is written. It used to send the whole local copy, which could replace a newer edit
       from another device while the pill said «اتحفظ». The error goes to the retry in flush; the queue is kept in this browser. */
    const remote=await this.rowsByIds(name,ids,st);
    /* another tab went ahead while this one was frozen: what was read is older than what that tab wrote. flush starts again with what is left */
    this.sync();{const now=new Set((this.pending[name]||[]).map(o=>o.k));if(ops.some(o=>!now.has(o.k)))return}
    ids.forEach(id=>{let d=remote[id];for(const op of ops)if(op.id===id)d=this.applyOne(d,op,name);fresh[id]=d=sbClean(d);
      if(d===undefined)(id in remote?del.push(id):done.add(id));else if(id in remote)sbStable(d)===sbStable(remote[id])?done.add(id):put.push(id);else add.push({user_id:this.uid,col:name,id,data:d,updated_at:new Date().toISOString()})});
    /* a row changed by another device since it was read is not written: its edits stay in the queue, and flush starts again with what is there now.
       When something fails, what was written before it still counts as sent. */
    try{(await sbInsert(add,wrote)).forEach(x=>{no[x.id]=x.why});
      const left=put.slice();   // twelve at a time
      await Promise.all(Array.from({length:12},async()=>{while(left.length&&!err){const id=left.shift();
        try{const w=await sbReplace(name,id,fresh[id],st[id]);if(w==="ok")wrote([id]);else if(w!=="miss")no[id]=w}catch(e){err=err||e}}}));
      if(err)throw err;
      const parts=sbIdParts(del);for(let i=0;i<parts.length;i++){const r=await sbRest("docs?col=eq."+encodeURIComponent(name)+"&id=in.("+parts[i]+")",{method:"DELETE"});if(!r.ok)await sbHttp(r);
        wrote(del.slice(i*50,i*50+50))}}
    catch(e){err=e}
    /* an edit of a row deleted elsewhere is dropped (see applyOne): say so, and «رجوع» brings the row back as it was here, with the edit.
       Not for a script: it goes with its video, and bringing it back alone would show nothing */
    const lost=name==="videoscripts"?[]:[...done].filter(id=>fresh[id]===undefined&&!(id in remote)&&!ops.some(o=>o.id===id&&o.t==="delete")).map(id=>[id,f.docs[id]||f.gone[id]]).filter(x=>x[1]);done.forEach(id=>{delete f.gone[id]});
    if(lost.length){const t=lost.length>1?lost.length+" حاجات اتمسحوا":"«"+String(lost[0][1].title||lost[0][1].name||lost[0][1].text||{deals:"اتفاق عميل",dealpays:"دفعة من عميل",dealedits:"تعديل اتفاق",daysheet:"الشيت اليومي"}[name]||"").slice(0,30)+"» اتمسح";
      toast(t+" من جهاز أو تاب تاني، فتعديلك ماتحفظش",()=>lost.forEach(([id,d])=>{this.write(name,{t:"set",id,d});if(name==="meetings"&&calCfg)calSave(id)}))}   // its event went with it: it gets another
    /* a refused row keeps its edits in the queue of this browser, and is named in the pill */
    ids.forEach(id=>{if(no[id]){const d=fresh[id]||{};f.bad[id]={why:no[id],k:ops.filter(o=>o.id===id).map(o=>o.k),t:String(d.title||d.name||d.text||id).slice(0,30)}}else if(done.has(id))delete f.bad[id]});
    const sent=new Set(ops.filter(o=>done.has(o.id)).map(o=>o.k));this.sync();
    const rest=(this.pending[name]||[]).filter(o=>!sent.has(o.k)),later=new Set(rest.map(o=>o.id));let moved=false;
    done.forEach(id=>{if(later.has(id))return;if(sbStable(f.docs[id])!==sbStable(fresh[id])){if(fresh[id]===undefined)delete f.docs[id];else f.docs[id]=fresh[id];moved=true}});
    /* the poll's "gone" check only knows rows in f.st: note the rows just written (stamp unknown = '', so the next poll downloads
       them once) and forget the deleted ones. Without this a row this tab wrote and another device then deleted stayed on screen. */
    f.w++;if(f.st)done.forEach(id=>{if(fresh[id]===undefined)delete f.st[id];else f.st[id]=""});
    /* the keys first, then the queue without them: a tab that sees them gone must already see that they were sent */
    this.noteSent(name,sent);
    this.pending[name]=rest;this.savePending();this.remember(name);if(moved)this.emit(name);
    if(err)throw err;
    /* the same rows missed again and again with nothing written: wait longer each time instead of asking without end */
    if(done.size||ids.every(id=>no[id]))f.miss=0;else if((f.miss=(f.miss||0)+1)>5)throw new Error("conflict")}
  /* a section that was not read yet is left to its own first read. A section with edits still waiting is left out: its own save reads the rows it needs, and the others must not stop with it */
  async poll(){if(this.polling){this.pollAgain=true;return}this.polling=true;
    try{do{this.pollAgain=false;await this.pollAll()}while(this.pollAgain)}finally{this.polling=false}}
  async pollAll(){
    if(this.authBad||this.left()>0)return;let silent=0;   // sections in a row that got no answer at all: two, and the rest are not asked
    for(const name of Object.keys(this.files)){const f=this.files[name];if(!f.fresh||f.inflight||f.timer||this.open(name).length||sbLog(name))continue;try{await this.fetchNew(name);silent=0}catch(e){if(e&&e.message==="auth"){this.authBad=true;sbNeedLogin();return}this.waitFor(e);if(e&&e.wait)return;if(e&&/^http /.test(e.message))silent=0;else if(++silent>1)return}}
  }
  collection(name){const self=this;
    const sub=(fn,err,where)=>{const f=self.file(name);const s={fn,err,where};f.subs.push(s);if(f.loaded)onArrival(()=>self.deliver(f,s));return()=>{f.subs=f.subs.filter(x=>x!==s)}};
    return{doc:id=>({set:d=>self.write(name,{t:"set",id,d}),create:d=>self.write(name,{t:"create",id,d}),update:(...a)=>self.write(name,{t:"update",id,d:a[0],...(a.length>1||name==="daysheet"||id==="eventlog"?{r:1,unless:a[1],merge:a[2]}:{})}),patch:(d,how,empty)=>self.write(name,{t:"patch",id,patch:docPatchOp(d,how,empty)}),delete:()=>self.write(name,{t:"delete",id})}),
      onSnapshot:(fn,err)=>sub(fn,err),
      where:(k,op,v)=>({onSnapshot:(fn,err)=>sub(fn,err,[k,op,v])})}}
  doc(path){const [c,id]=path.split("/");const self=this;
    return{onSnapshot:(fn,err)=>{const f=self.file(c);const s={fn,err,docId:id};f.subs.push(s);if(f.loaded)onArrival(()=>self.deliver(f,s));return()=>{f.subs=f.subs.filter(x=>x!==s)}}}}
}

/* ----- files (#45): the library and the pictures behind countdowns, in Supabase Storage (supabase/beta/storage.sql).
   One private bucket, a folder per account. A name is written once, so nothing here replaces a file. ----- */
async function sbStore(method,path,body,type,again){
  const t=await sbToken(),r=await sbFetch(SB_URL+"/storage/v1/object/"+path,{method,cache:"no-store",body,headers:{"apikey":SB_KEY,"Authorization":"Bearer "+t,...(type?{"Content-Type":type}:{})}},
    method==="GET"?900000:0);   // 20 MB on a slow phone line
  if(r.ok)return r;let j={};try{j=await r.json()}catch(_){}
  if((r.status===401||j.code==="InvalidJWT"||j.statusCode==="401"||(j.statusCode==="403"&&/exp|jwt/i.test(j.message||"")))&&again!==false){sbRefused(t);return sbStore(method,path,body,type,false)}
  throw new Error(j.code==="NoSuchKey"||j.statusCode==="404"?"missing":"storage "+(j.statusCode||r.status))}
const sbName=path=>"notebook/"+db.uid+"/"+path.split("/").map(encodeURIComponent).join("/");
const sbDrop=paths=>sbStore("DELETE","notebook",JSON.stringify({prefixes:paths.map(p=>db.uid+"/"+p)}),"application/json");
blobPut=async(path,blob)=>{await sbStore("POST",sbName(path),blob,blob.type||"application/octet-stream");blobCache.set(path,blob);return ""};
/* the type is the one the page expects from the file's name, never the server's */
blobGet=async(path,type)=>{if(blobCache.has(path))return blobCache.get(path);
  const r=await sbStore("GET","authenticated/"+sbName(path)).catch(e=>{if(e.message==="missing")db.load("files");throw e}),b=new Blob([await r.arrayBuffer()],{type});if(sbGone)throw new Error("auth");blobCache.set(path,b);return b};
blobDel=async path=>{await sbDrop([path]);blobCache.delete(path)};
fPath=id=>`files/${id}-${sid()}`;
async function sbFileRow(id){const r=await sbRest("docs?select=data,updated_at&col=eq.files&id=in.("+sbIdParts([id])[0]+")");if(!r.ok)throw new Error("net");return (await r.json())[0]}
const sbUnsent=id=>(db.pending.files||[]).some(o=>o.id===id);
/* an edit: the new text under a new name, then the row moves to it (only while it is the row that was read), then the old file goes */
fWrite=async(f,b)=>{
  const row=await sbFileRow(f.id);
  if(row&&f.tried&&f.tried!==f.path&&row.data.path===f.tried){blobDel(f.path).catch(()=>{});f.path=f.tried}   // our last save arrived, its answer did not
  if(!row||row.data.path!==f.path){if(!row&&sbUnsent(f.id))throw new Error("net");db.load("files");throw new Error("moved")}
  const path=fPath(f.id),old=f.path;await blobPut(path,b);f.tried=path;
  const res=await sbReplace("files",f.id,{...row.data,path,size:b.size,at:Date.now()},row.updated_at);   // no answer: the new file stays, the row may name it
  if(res!=="ok"){await blobDel(path).catch(()=>{});db.load("files");throw new Error(res==="miss"?"moved":"net")}
  f.path=path;f.tried="";f.size=b.size;{const m=lib.find(x=>x.id===f.id);if(m)Object.assign(m,{path,size:b.size})}db.load("files");blobDel(old).catch(()=>{})};
/* the file the row names now, which another device may have changed since this list was read */
fRemove=async m=>{const row=await sbFileRow(m.id);await blobDel(row?row.data.path:m.path);await libCol.doc(m.id).delete()};
/* every file of this account, for deleting it: SQL cannot delete a file's contents, so delete_my_account() refuses while there are any */
async function sbAllFiles(under){const out=[];
  for(let at=0;;at+=1000){const r=await sbStore("POST","list/notebook",JSON.stringify({prefix:db.uid+(under?"/"+under:""),limit:1000,offset:at,sortBy:{column:"name",order:"asc"}}),"application/json"),part=await r.json();
    for(const x of part){const p=(under?under+"/":"")+x.name;if(x.id)out.push(p);else out.push(...await sbAllFiles(p))}
    if(part.length<1000)return out}}
async function sbDeleteAccount(){
  const rpc=()=>sbRest("rpc/delete_my_account",{method:"POST",body:"{}"});
  let r=await rpc();
  if(!r.ok&&/files_left/.test(await r.text())){const all=await sbAllFiles("");for(let i=0;i<all.length;i+=100)await sbDrop(all.slice(i,i+100));r=await rpc();if(!r.ok)throw new Error("files-gone")}
  if(!r.ok)throw new Error("http")}
{const _ohm=openHdMenu;openHdMenu=function(){_ohm();const m=document.getElementById("hd-menu");if(m&&!m.querySelector("[data-bt]"))
  m.insertAdjacentHTML("beforeend",`<button type="button" role="menuitem" data-bt="feedback">${lsvg("note",19)}<span>ابعت رأيك</span></button><button type="button" role="menuitem" data-bt="account">${lsvg("gear",19)}<span>حسابي</span></button>`)}}
/* ----- sign in ----- */
const BT_LOGO='<svg width="28" height="28" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3.5h11a1.5 1.5 0 0 1 1.5 1.5v14a1.5 1.5 0 0 1-1.5 1.5H6z"/><path d="M6 3.5v17M10.5 8.5h5M10.5 12h5"/></svg>';
function btAsk(id,html,onForm){const w=document.createElement("div");w.className="welcome";w.id=id;w.setAttribute("role","dialog");w.setAttribute("aria-modal","true");w.innerHTML=html;{const h=w.querySelector("h1,h2,h3");if(h){if(!h.id)h.id=id+"-h";w.setAttribute("aria-labelledby",h.id)}}w.btFrom=document.activeElement;document.body.appendChild(w);
  // the cursor goes in, unless the box has put it in one of its fields by then
  w.tabIndex=-1;setTimeout(()=>{if(w.isConnected&&!w.contains(document.activeElement))w.focus({preventScroll:true})},60);
  const f=w.querySelector("form");if(f&&onForm)f.addEventListener("submit",e=>{e.preventDefault();onForm(w,e)});return w}
/* who opened an invite reads in this window who sent it, and to what: it covers the page that says so */
async function btInvited(w){const t=shInvite,p=w.querySelector(".bt-sub"),say=x=>{if(w.isConnected&&shInvite===t)p.innerHTML=x};if(!t)return;
  p.id="bt-sub";p.setAttribute("role","status");w.setAttribute("aria-describedby","bt-sub");
  say("وصلتك دعوة إلى مساحة مشتركة. سجّل الدخول لقراءتها.");
  try{const i=await shPeek(t);say(i?`دعاك ${shBdi(i.by)} إلى مساحة «${shBdi(i.project)}». سجّل الدخول لقراءة الدعوة.`:"رابط الدعوة هذا لم يعد صالحاً. إن كان لديك حساب، فسجّل الدخول.")}catch(_){}}
function sbLoginScreen(){return new Promise(res=>{
  if(document.getElementById("bt-login"))return;
  wvStop(false);   // nothing plays on behind the wall, where it could not be closed; the session cannot write the place
  flShut();   // nor does the timer stay over other programs, with the task's name and buttons that save
  const w=btAsk("bt-login",`<form class="wl-card" id="bt-form" autocomplete="on"><div class="wl-top"><span class="wl-logo" aria-hidden="true">${BT_LOGO}</span><h2>دفتري</h2><p class="bt-sub">ادخل بالإيميل والباسورد اللي اتبعتولك.</p></div>
    <label>الإيميل<input class="bt-in" id="bt-email" type="email" inputmode="email" autocomplete="username" required dir="ltr" autocapitalize="off" spellcheck="false"></label>
    <label>الباسورد<input class="bt-in" id="bt-pw" type="password" autocomplete="current-password" required dir="ltr"></label>
    <label class="bt-show"><input type="checkbox" id="bt-show"> اظهر الباسورد</label>
    <div class="bt-err" id="bt-err" role="alert"></div>
    <button class="btn primary" type="submit" id="bt-go">ادخل</button>
    <p class="bt-note">مفيش تسجيل جديد: الحسابات بيعملها مالك. لو معندكش حساب أو نسيت الباسورد كلّمه.</p></form>`,async(w)=>{
    const go=document.getElementById("bt-go"),er=document.getElementById("bt-err");er.textContent="";go.disabled=true;go.textContent="بيدخّل…";
    try{await sbSignIn(document.getElementById("bt-email").value.trim(),document.getElementById("bt-pw").value);w.remove();res()}
    catch(e){er.textContent=e.message==="bad"?"الإيميل أو الباسورد غلط.":e.message==="rate"?"محاولات كتير. استنى دقيقة وجرّب تاني.":"مفيش نت أو فيه مشكلة. جرّب تاني.";go.disabled=false;go.textContent="ادخل"}});
  setTimeout(()=>btInvited(w),0);   // shPeek is in a file that has not run yet
  document.getElementById("bt-show").addEventListener("change",e=>{document.getElementById("bt-pw").type=e.target.checked?"text":"password"});
  setTimeout(()=>{const n=document.getElementById("bt-email");if(n&&!w.contains(document.activeElement))n.focus()},50)})}   // not away from a field someone is already typing in
let sbRelogin=false;
async function sbNeedLogin(){if(sbRelogin||sbGone)return;sbRelogin=true;setSync("err","سجّل دخول تاني");
  await sbLoginScreen();sbRelogin=false;
  const cur=typeof db!=="undefined"?db:null;
  if(cur&&cur.uid&&sbSess&&sbSess.user.id!==cur.uid){location.reload();return}
  if(cur&&cur.flushAll){cur.authBad=false;for(const n in cur.files)if(!cur.files[n].fresh)cur.load(n);cur.flushAll();cur.openWaiting();cur.poll()}}
/* the last page of a deleted account. After a reload, so that nothing of the notebook is still running behind it */
const BT_BYE="bt-deleted";
async function bootBeta(){
  let bye="";try{bye=sessionStorage.getItem(BT_BYE);sessionStorage.removeItem(BT_BYE)}catch(_){}
  if(bye){btAsk("bt-bye",'<div class="wl-card"><p class="bt-sub" role="status">الحساب واتمسحت داتاه. شكراً إنك جرّبت الدفتر.</p></div>');return new Promise(()=>{})}
  if(!sbSess)await sbLoginScreen();
  const d=new SupabaseDB(sbSess.user.id);
  const ft=document.getElementById("foot");if(ft){ft.hidden=false;ft.innerHTML='<button type="button" data-bt="feedback">ابعت رأيك</button><button type="button" data-bt="account">حسابي</button>'}
  setSync("busy","بيحمّل…");
  setTimeout(()=>{let seen=false;const off=d.doc("config/app").onSnapshot(s=>{if(seen)return;seen=true;setTimeout(()=>{try{off&&off()}catch(_){}},0);
    const x=s.exists?s.data():{};if(!x.welcomed){if(!document.getElementById("wl-form"))demoWelcome()}else if(!x.introDone)betaIntro();else btAfter()});
    d.doc("config/app").onSnapshot(s=>{const x=s.exists?s.data():{};if(x.welcomed&&x.introDone)newsBoot(s)})},0);
  return d}


/* ----- first run: the guided tour (startTour is in the shared parts), shown once per account ----- */
function betaIntro(){startTour({feedback:true,onDone:()=>{db.collection("config").doc("app").update({introDone:true,...newsMark()});const sh=shInvite||btShared;btShared=false;LS.removeItem("shared-first");if(sh)goView("shared");else setTimeout(btAfter,300)}})}   // someone who came for the shared clients gets back to them

/* ----- feedback and account ----- */
/* back to what opened it, or to the header's menu when it was an item there */
const btClose=id=>{const e=document.getElementById(id);if(!e)return;const from=e.btFrom;e.remove();
  if(document.activeElement!==document.body)return;
  const b=from&&from!==document.body&&from.isConnected?from:document.getElementById("hd-more");if(b)b.focus({preventScroll:true})};
let btFbText="";   // an opinion that was not sent: closing the box, also by mistake, does not lose it
function btFeedback(){if(document.getElementById("bt-fb"))return;
  btAsk("bt-fb",`<form class="wl-card"><h2>ابعت رأيك</h2><p class="bt-sub">إيه اللي لخبطك أو عجبك أو عايز تغيّره؟ اكتب بحرية.</p>
    <label>رأيك<textarea class="bt-in" id="bt-msg" rows="5" maxlength="2000" required></textarea></label>
    <div class="bt-err" id="bt-fe" role="alert"></div>
    <div class="bt-row"><button class="btn primary" type="submit" id="bt-send">ابعت</button><button class="btn" type="button" data-bt="close-fb">قفل</button></div></form>`,async()=>{
    const b=document.getElementById("bt-send"),er=document.getElementById("bt-fe");er.textContent="";b.disabled=true;
    try{const r=await sbRest("feedback",{method:"POST",headers:{"Prefer":"return=minimal"},body:JSON.stringify({message:sbClean(document.getElementById("bt-msg").value).trim(),email:sbSess&&sbSess.user.email,page:(typeof view==="string"?view:"")+" | "+innerWidth+"x"+innerHeight})});
      if(!r.ok)throw new Error("http "+r.status);btFbText="";
      document.getElementById("bt-fb").querySelector("form").innerHTML='<h2>اتبعت، شكراً</h2><p class="bt-sub">رأيك وصل لمالك.</p>';setTimeout(()=>btClose("bt-fb"),1400)}
    catch(e){er.textContent="معرفتش أبعت. اتأكد من النت وجرّب تاني.";b.disabled=false}});
  {const n=document.getElementById("bt-msg");n.value=btFbText;n.addEventListener("input",()=>{btFbText=n.value})}
  setTimeout(()=>{const n=document.getElementById("bt-msg");if(n)n.focus()},50)}
function btAccount(){if(document.getElementById("bt-acc"))return;
  const w=btAsk("bt-acc",`<div class="wl-card"><h2>حسابي</h2><p class="bt-sub" dir="ltr">${esc(sbSess?sbSess.user.email:"")}</p>
    <label>باسورد جديد (6 حروف على الأقل)<input class="bt-in" id="bt-newpw" type="password" autocomplete="new-password" minlength="6" dir="ltr"></label>
    <button class="btn" type="button" data-bt="chpw">غيّر الباسورد</button>
    <div class="bt-err" id="bt-ae" role="status"></div>
    <button class="btn" type="button" data-bt="tour">شوف الجولة التعريفية</button>
    <div class="bt-row"><button class="btn" type="button" data-bt="export">نزّل داتاي</button><button class="btn" type="button" data-bt="import">رجّع داتا من ملف</button><input type="file" id="bt-imp" accept=".json,application/json" hidden></div>
    <p class="bt-note" id="bt-expnote">ملف الداتا لا يحتوي على الملفات وصور العد التنازلي ولا صور الملاحظات. الملفات تنزّلها من الملاحظات، ثم الملفات.</p>
    <div class="bt-row"><button class="btn" type="button" data-bt="logout">اخرج</button></div>
    <div class="bt-danger-zone"><button class="btn bt-danger" type="button" data-bt="del">امسح حسابي وكل داتاي</button>
      <div class="bt-delbox" id="bt-delbox" hidden><p id="bt-delwarn">هيتمسح الحساب وكل الداتا اللي فيه (تاسكات، نوتس، عملاء، يوميات…)، ومش هترجع. لو عايز نسخة، دوس «نزّل داتاي» الأول.</p><p id="bt-delsh">العملاء المشتركون ليسوا في الملف، ولا يتم حذفهم مع الحساب. المساحة التي فيها شريك تبقى عند شريكك، ويبقى اسمك على عملك القديم فيها. والمساحة التي ليس فيها غيرك يتم إغلاقها، ولا يمكن فتحها بعد ذلك.</p>
        <label>اكتب «امسح» للتأكيد<input class="bt-in" id="bt-delw" type="text" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" aria-describedby="bt-delwarn bt-delsh"></label>
        <p class="bt-err" id="bt-dele" role="alert"></p>
        <div class="bt-row"><button class="btn" type="button" data-bt="del-no">لا، خلاص</button><button class="btn bt-danger" type="button" data-bt="del-go" disabled>امسح نهائياً</button></div></div></div>
    <button class="btn" type="button" data-bt="close-acc">قفل</button></div>`);
  /* the shared clients (44_shared.js) are not in the file, and the database gives them to the partner (account_gone in supabase/space/schema.sql).
     The delete box says it from the start, as the answer can come after the account is gone; it goes when the server says that there are none */
  shRpc("project_list").catch(e=>{if(e.message==="auth")sbNeedLogin();return null}).then(l=>{if(l&&!l.length)w.querySelector("#bt-delsh").textContent="";
    else w.querySelector("#bt-expnote").append(" ولا يحتوي أيضاً على العملاء المشتركين.")})}
/* "saved" must not be said while the edit can only stay in this browser (as in the GitHub store) */
{const _toast=toast;toast=function(m,...rest){const d=sbDb();
  if(d&&typeof m==="string"&&/^(النوت |الشيت )?اتحفظ|^اتقفل، .*اتحفظ/.test(m)&&d.onlyHere())
    m=d.lsBad?"مساحة المتصفح مليانة: التعديل في الصفحة دي بس، ماتقفلهاش":"اتسجّل هنا، هيتبعت لما "+(d.authBad||sbOther?"تدخل بحسابك تاني":d.left()>0?"السيرفر يرد":"الاتصال يرجع");
  return _toast(m,...rest)}}
const btMsg=(t,bad)=>{const e=document.getElementById("bt-ae");if(e){e.textContent=t;e.style.color=bad?"var(--red)":"var(--accent)"}};
/* waits up to 6 s for the queue to go out, with the unsent edits of every open tab in it. "" = all sent, else what to tell the user. */
/* a library file or a countdown picture on its way: it is not in the queue */
const btSendingFile=()=>fBusy||fSaving||cdnSending||picBusy?"فيه ملف لسه بيترفع. استنى لحظة وجرّب تاني.":"";
/* what was typed a moment ago waits for a pause (a note 5 s): into the queue with it now. Four seconds at most, the journal's file can be slow */
function btPut(){return Promise.allSettled([wvLeave,setsFlush,()=>{edFlush();return edWrite},dsFlush,ctFlush,slFlush,()=>kc.open&&kcClose(),()=>{lwItem("km");return kSave()},()=>bkOpen&&bkKeep(),()=>{if(jSaveT){clearTimeout(jSaveT);return jSave()}}].map(f=>{try{return f()}catch(_){}}))}
const btTyped=()=>Promise.race([btPut(),new Promise(r=>setTimeout(r,4000))]);
async function btUnsaved(){const w=btSendingFile();if(w)return w;if(fDirty)return"يوجد تعديل غير محفوظ في ملف مفتوح. احفظه أو ألغه، ثم حاول من جديد.";await btTyped();db.sync();for(let i=0;i<30&&(calBusy||db.busy()&&!db.held());i++){if(!calBusy&&db.big()&&!db.sending())break;await new Promise(r=>setTimeout(r,200))}
  return calBusy?"لم يرد التقويم بعد. انتظر لحظة ثم حاول من جديد.":!db.busy()?"":db.held()?"فيه تعديلات لسه مابعتتش. "+db.why(true)+".":db.big()?db.big()+" الأول.":"فيه تعديلات لسه مابعتتش. استنى لحظة وجرّب تاني."}
/* 26 Nov: «رجّع داتا من ملف»: takes a file from «نزّل داتاي» (or one Claude prepared) and ADDS its rows; an id that already exists is left as it is */
/* 12 Dec (review 3.8): the list is every collection the beta notebook writes, so a file from «نزّل داتاي» comes back whole (projects, daily
   sheets and money months were dropped without a word). «files» stays out: a file's contents are not in the JSON, and its row alone would point at nothing. A new db.collection("…") in the
   app needs its name here; anything else in the file is left out and the message names it. */
const BT_COLS=new Set(["tasks","notes","clients","focus","routine","meetings","journal","config","settings","trash","videos","videoscripts","projects","daysheet","moneymonths","ledger","deals","dealpays","dealedits","watch"]);
const BT_ID=/^[A-Za-z0-9_.:-]{1,80}$/, BT_MAXFILE=20*1024*1024, BT_MAXROWS=5000, BT_MAXLOGS=30000;
/* 12 Dec (review 1.1): a row is taken only when the fields the page reads as text, enums or dates have that shape.
   Before, any object passed, so a crafted file could store HTML in pri / colour / date / time. A row that fails is skipped, like a bad id. */
const btStr=x=>x==null||typeof x==="string", btIs=(x,re)=>x==null||x===""||(typeof x==="string"&&re.test(x));
/* review round: ids inside a row (checklist items, course chapters and lessons, money rows, …) go into HTML attributes too,
   so every "id" at any depth must be a plain id; a book's total and page must be numbers */
const btIds=(v,d)=>{if(d>8)return false;if(Array.isArray(v))return v.every(x=>btIds(x,d+1));if(v&&typeof v==="object")return Object.entries(v).every(([k,x])=>(k!=="id"||(typeof x==="string"&&BT_ID.test(x))||typeof x==="number")&&btIds(x,d+1));return true};
const btNum=x=>x==null||x===""||(typeof x==="number"&&isFinite(x));
const BT_DAY=/^\d{4}-\d\d-\d\d$/, btObjs=x=>x==null||(Array.isArray(x)&&x.every(r=>r&&typeof r==="object"&&!Array.isArray(r)));
// one month's step (65_month_report.js): null once removed
const btStep=x=>x===null||(typeof x==="object"&&btStr(x.t)&&btIs(x.d,BT_DAY)&&(x.c==null||(Array.isArray(x.c)&&x.c.every(k=>typeof k==="string"))));
const BT_ROW={
  config:(v,id)=>id==="monthstep"?v.steps==null||(typeof v.steps==="object"&&!Array.isArray(v.steps)&&Object.values(v.steps).every(btStep))
    :id!=="inbox"||(v.shared==null||(typeof v.shared==="object"&&Object.values(v.shared).every(x=>x===null||(typeof x==="string"&&BT_DAY.test(x))))),
  focus:v=>btIs(v.date,BT_DAY)&&btNum(v.min)&&btStr(v.title),
  settings:(v,id)=>id!=="pomo"||Object.values(v).every(x=>typeof x==="boolean"||btNum(x)),
  moneymonths:v=>btObjs(v.jobs)&&btObjs(v.exp),
  ledger:v=>Array.isArray(v.tx)&&btObjs(v.tx)&&v.tx.every(r=>typeof r.id==="string"&&BT_DAY.test(r.d)&&typeof r.a==="number"&&isFinite(r.a)&&btNum(r.a2)&&btNum(r.fee)&&btIs(r.k,/^(exp|inc|move|lend|borrow)$/)&&btStr(r.cat)&&btStr(r.note)&&btStr(r.who)),
  tasks:v=>btIs(v.planDate,BT_DAY)&&btIs(v.due,BT_DAY)&&btIs(v.doneDate,BT_DAY)&&btIs(v.deliveredOn,BT_DAY)&&btIs(v.ppFrom,BT_DAY)&&btIs(v.pick,BT_DAY)&&btIs(v.out,BT_DAY)&&btIs(v.sentOn,BT_DAY)&&btIs(v.askOn,BT_DAY)&&(v.pp==null||(Array.isArray(v.pp)&&v.pp.every(x=>typeof x==="string"&&BT_DAY.test(x))))&&btNum(v.closedAt)&&(v.book==null||(typeof v.book==="object"&&btNum(v.book.total)&&btNum(v.book.page)))&&btStr(v.title)&&btStr(v.notes)&&btStr(v.client)&&btStr(v.area)&&btStr(v.kind)&&btStr(v.stage)&&btIs(v.pri,/^(red|blue|black|yellow)$/),
  notes:v=>btStr(v.title)&&btStr(v.text)&&btStr(v.client)&&(v.color==null||KC.some(c=>c[0]===v.color))&&(v.labels==null||(Array.isArray(v.labels)&&v.labels.every(x=>typeof x==="string"))),
  meetings:v=>btStr(v.title)&&btIs(v.date,BT_DAY)&&btIs(v.time,/^\d\d:\d\d$/),
  deals:v=>btStr(v.clientId)&&btNum(v.count)&&btIs(v.start,BT_DAY)&&btIs(v.end,BT_DAY)&&btNum(v.price)&&btIs(v.cur,/^[A-Z]{3}$/)&&btNum(v.bdone)&&btNum(v.bpaid),
  dealpays:v=>btStr(v.dealId)&&btNum(v.amount)&&btNum(v.egp)&&btIs(v.day,BT_DAY),
  dealedits:v=>btStr(v.dealId)&&btNum(v.at)&&btStr(v.note),
  clients:v=>btStr(v.name),
  watch:v=>v.kind==="shelf"?wvListOk(v)&&btNum(v.order)&&btNum(v.addedAt)&&(v.listen==null||typeof v.listen==="boolean"):wvOk(v)&&btIs(v.ytId,WV_YT)&&btIs(v.thumb,WV_THUMB)&&btStr(v.title)&&btStr(v.channel)&&btStr(v.list)&&btNum(v.pos)&&btNum(v.dur)&&btNum(v.idx)&&btNum(v.addedAt)&&btNum(v.openedAt)};
document.addEventListener("change",async e=>{if(e.target.id!=="bt-imp"||!e.target.files||!e.target.files[0])return;
  if(e.target.files[0].size>BT_MAXFILE){btMsg("الملف كبير أوي (أكتر من "+BT_MAXFILE/1048576+" ميجا).",true);return}
  let j;try{j=JSON.parse(await e.target.files[0].text())}catch(_){btMsg("الملف ده مش ملف داتا للدفتر.",true);return}
  const d=j&&j.data;if(!d||typeof d!=="object"){btMsg("الملف ده مش ملف داتا للدفتر.",true);return}
  await btAddRows(d,btMsg)});
/* adds {collection:{id:row}} to the account; say(text,bad) shows how it went. The counts, or null when it can be tried again */
async function btAddRows(d,say){
  /* the event history goes in last and has its own limit: it must not take the place of tasks and notes */
  const rows=[],logs=[],left=[];let skipped=0;for(const [col,docs] of Object.entries(d)){if(!BT_COLS.has(col)&&!/^events-\d{4}-\d\d-[a-z0-9]{1,8}$/.test(col)){left.push(String(col).slice(0,40));continue}if(!docs||typeof docs!=="object"||Array.isArray(docs))continue;
    for(const [id,raw] of Object.entries(docs)){const v=sbClean(raw);if(col==="config"&&id==="app")continue;if(col==="settings"&&(id==="calendar"||id==="sleepcal"))continue;   // links to a script: the file may be someone else's
      const to=sbLog(col)?logs:rows;if(to.length<(to===logs?BT_MAXLOGS:BT_MAXROWS)&&BT_ID.test(id)&&v&&typeof v==="object"&&!Array.isArray(v)&&btIds(v,0)&&(!BT_ROW[col]||BT_ROW[col](v,id)))to.push({user_id:db.uid,col,id,data:v});else skipped++}}
  const btSkip=()=>skipped?" اتساب "+skipped+" صف: شكلهم غلط، أو أكبر من المسموح"+(rows.length-logs.length>=BT_MAXROWS?"، أو زيادة عن "+BT_MAXROWS+" صف":logs.length>=BT_MAXLOGS?"، أو السجل أطول من المسموح":"")+".":"";
  const btLeft=left.length?" فيه حاجات في الملف الدفتر مش عارفها فاتسابت: "+left.slice(0,6).join("، ")+(left.length>6?" و"+(left.length-6)+" كمان":"")+".":"";
  rows.push(...logs);if(!rows.length){say("مفيش حاجة في الملف تتضاف."+btSkip()+btLeft,true);return{added:0,there:0,skipped}}
  {const w=await btSending();if(w){say(w,true);return null}}
  say("بيتضاف "+rows.length+"…");
  /* no page reload: every open collection is read again, so the message about what was left out stays on screen */
  let added=0,refused=0;
  try{for(let i=0;i<rows.length;i+=300)refused+=(await sbInsert(rows.slice(i,i+300),ids=>{added+=ids.length})).length;
    skipped+=refused;
    say("اتضافوا."+btSkip()+btLeft,!!(skipped||left.length));
    await Promise.all(Object.keys(db.files).filter(n=>!sbLog(n)).map(n=>db.load(n)));
    /* an account that has wallets keeps its own list, so those of the file's rows are added to it: without them the rows have no currency */
    {const w=rows.find(r=>r.col==="config"&&r.id==="wallets"),l=(w&&Array.isArray(w.data.list)?w.data.list:[]).filter(x=>x&&typeof x.id==="string"&&typeof x.name==="string"&&LD_CUR[x.cur]&&!ldW.some(y=>y.id===x.id));
      if(l.length)await ldPatchWallets(l.map((x,i)=>({id:x.id,name:x.name.slice(0,40),cur:x.cur,open:+x.open||0,_add:ldW.length+i})))}
    /* the same for the monthly steps: the months the account has no step for are added. The account is asked first: the
       copy in the page may not have a step another device chose, and this would take its place */
    {const s=rows.find(r=>r.col==="config"&&r.id==="monthstep"),fresh=s&&await db.current(["config"]),add=Object.entries((s&&s.data.steps)||{}).filter(([k,v])=>/^\d{4}-\d\d$/.test(k)&&v&&!(mrSteps||{})[k]);
      if(add.length&&!fresh)say("تمت إضافة بيانات الملف، ولم تُضف خطوات الشهر لأن الخادم لم يرد. أعد استيراد الملف لإضافتها."+btSkip()+btLeft,true);
      else if(add.length)await db.collection("config").doc("monthstep").patch({steps:Object.fromEntries(add)},{steps:"map"},{steps:{}})}
    setDraft=null;render()}   // Settings left open holds a draft of the sections and routine from before the import; its next edit would save that over them
  catch(_){say("معرفتش أضيف الداتا. جرّب تاني.",true);return null}
  return{added,there:rows.length-added-refused,skipped}}
/* 25 Dec (#45): what someone wrote in the retired trial page (/demo/) is still in this browser, under demo:db:*. Offered after the welcome. The browser may be
   shared: the card names the account and some titles, and «no» is this account's only. The old copy stays where it is. Left out: the examples while their
   words are the same (their dates follow the day) with what was made from them, the bin, and the settings. */
const BT_DEMO="daftar-demo-asked";
function btDemoRows(){const all={},ex={},out={},txt=v=>JSON.stringify([v.title,v.text,v.name,v.notes].map(x=>x||""));
  [DEMO_SEED(),DEMO_EXTRA()].forEach(s=>Object.entries(s).forEach(([c,d])=>Object.entries(d).forEach(([id,v])=>{(ex[c]=ex[c]||{})[id]=txt(v)})));
  for(const c of BT_COLS){if(c==="config"||c==="settings"||c==="trash")continue;
    try{const d=JSON.parse(localStorage.getItem("demo:db:"+c)||"null");if(d&&typeof d==="object"&&!Array.isArray(d))all[c]=d}catch(_){}}
  const isEx=(c,id,v)=>!!(ex[c]&&id in ex[c]&&(!v||ex[c][id]===txt(v))),task=id=>id!=null&&isEx("tasks",id,(all.tasks||{})[id]);
  const known=new Set(AREAS.map(a=>a[0])),home=known.has("personal")?"personal":AREAS[0][0],titles=[];let n=0;
  for(const [c,d] of Object.entries(all))for(const [id,v] of Object.entries(d)){
    if(!v||typeof v!=="object"||isEx(c,id,v)||task(v.repeatOf)||(c==="focus"&&task(v.taskId)))continue;
    const r={...v};if(typeof r.area==="string"&&r.area&&!known.has(r.area))r.area=home;   // a section made there: a task in a section the account lacks shows nowhere
    (out[c]=out[c]||{})[id]=r;n++;const t=r.title||r.text||r.name;if(titles.length<3&&typeof t==="string")titles.push(t.slice(0,40))}
  for(const r of Object.values(out.tasks||{}))if(r.parentId&&!out.tasks[r.parentId])delete r.parentId;   // its project was an example
  return{n,out,titles}}
/* a card over the page that the keyboard starts in and Escape closes */
function btCard(id,html){const w=btAsk(id,`<div class="wl-card">${html}</div>`);w.addEventListener("keydown",e=>{if(e.key==="Escape"){e.preventDefault();e.stopPropagation();w.remove()}});const f=w.querySelector("a,button");if(f)f.focus();return w}
function btDemoOffer(){const seen=sbLS.get(BT_DEMO)||{};if(seen.done||seen[db.uid]||document.querySelector(".welcome"))return;const {n,titles}=btDemoRows();if(!n)return;
  btCard("bt-demo",`<h2>بيانات من النسخة التجريبية</h2><p class="bt-sub">في هذا المتصفح بيانات كُتبت في النسخة التجريبية (العدد: ${n})${titles.length?"، منها: "+titles.map(t=>"«"+esc(t)+"»").join("، "):""}. هل تريد إضافتها إلى حسابك <bdi dir="ltr">${esc(sbSess.user.email)}</bdi>؟</p>
    <p class="bt-err" id="bt-demo-m" role="status"></p>
    <div class="bt-row"><button class="btn primary" type="button" data-bt="demo-yes">إضافة إلى حسابي</button><button class="btn" type="button" data-bt="demo-no">لا، شكراً</button></div>`)}
const btDemoSeen=k=>sbLS.set(BT_DEMO,{...(sbLS.get(BT_DEMO)||{}),[k]:1});
async function btDemoAdd(b){const no=b.nextElementSibling,say=(t,bad)=>{const e=document.getElementById("bt-demo-m");if(e){e.textContent=t;e.style.color=bad?"var(--red)":"var(--accent)"}};
  b.disabled=no.disabled=true;say("جارٍ الإضافة…");const r=await btAddRows(btDemoRows().out,()=>{});b.disabled=no.disabled=false;
  if(!r){say("تعذّرت الإضافة. تحقق من الاتصال ثم حاول مرة أخرى.",true);b.focus();return}
  btDemoSeen("done");say("أُضيف: "+r.added+"."+(r.there?" موجود في حسابك من قبل: "+r.there+"، وبقي كما هو.":"")+(r.skipped?" لم يُضف: "+r.skipped+"، لأن شكله غير صحيح أو حجمه كبير.":""),!!r.skipped);
  b.remove();no.textContent="إغلاق";no.dataset.bt="demo-close";no.focus()}
/* edits that the notebook with its data in GitHub (it was at this address, now /old/) did not send from this device: they are not in the account */
function btOldEdits(){const all=new Set();try{if(sessionStorage.getItem("daftar-old-later"))return false}catch(_){}
  /* counted as /old/ will name them (movedNames), without the rows that page writes by itself */
  for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k==="gh-pending"||k.startsWith("gh-patches:"))for(const [c,l] of Object.entries(sbLS.get(k)||{}))if(Array.isArray(l))movedNames(c,l,{}).forEach(x=>all.add(movedKey(x)))}
  if(!all.size||!sbLS.get("gh-cfg")||document.querySelector(".welcome"))return false;
  btCard("bt-old",`<h2>تعديلات لم تُرسل</h2><p class="bt-sub">على هذا الجهاز تعديلات من الدفتر القديم (على GitHub) لم تُرسل بعد (العدد: ${all.size})، وهي غير موجودة في حسابك ${btMe()}. افتح الدفتر القديم وانتظر حتى يتم الحفظ، ثم أضفها هنا بنفسك: ستجد أسماءها أعلى الصفحة هناك.</p>
    <div class="bt-row"><a class="btn primary" href="old/">فتح الدفتر القديم</a><button class="btn" type="button" data-bt="old-later">لاحقاً</button></div>`);return true}
const btMe=()=>`<bdi dir="ltr">${esc(sbSess.user.email)}</bdi>`;   // the browser may be shared
/* edits that reached the GitHub notebook after it was closed (46_moved.js), from this device: they are named here too. «Added» is this account's answer only (until it
   signs out): the list itself stays for its owner */
let btLateShown=[];
function btLate(){const seen=new Set(btLateSeen()),l=(sbLS.get("gh-late")||[]);if(!Array.isArray(l))return false;btLateShown=l.filter(x=>x&&!seen.has(movedKey(x)));if(!btLateShown.length||document.querySelector(".welcome"))return false;
  btCard("bt-late",`<h2>تعديلات وصلت متأخرة إلى الدفتر القديم</h2><p class="bt-sub">أُرسلت من هذا الجهاز إلى الدفتر القديم (على GitHub) بعد إغلاقه. ابحث عنها في حسابك ${btMe()}، وأضف ما لا تجده:</p>${movedList(btLateShown)}
    <div class="bt-row"><button class="btn primary" type="button" data-bt="late-done">أضفتها، إخفاء القائمة</button><button class="btn" type="button" data-bt="late-later">لاحقاً</button></div>`);return true}
const btLateSeen=()=>{try{const l=JSON.parse(LS.getItem("late-seen")||"[]");return Array.isArray(l)?l:[]}catch(_){return []}};
/* what is asked after signing in, one card at a time */
const btAfter=()=>{btOldBooks();if(!btOldEdits()&&!btLate())btDemoOffer()};
/* the PDFs the owner added to his books in the GitHub notebook, which was at this address: they are only on the device. Each is copied once for an account that has the
   book, also after it signed out, so one that was deleted here stays deleted. The originals stay, for /old/ */
const BT_BOOKS="daftar-books-from-gh";   // {account: [ids]}
async function btOldBooks(){if(!sbLS.get("gh-cfg"))return;const name="daftar-books:"+new URL("./",location.href).pathname,me=db.uid;
  try{if(name===BK_DB||!(await indexedDB.databases()).some(d=>d.name===name))return;
    while(!(db.files.tasks&&db.files.tasks.fresh)){if(sbGone)return;await movedSleep(500)}   // which books this account has
    const old=await new Promise((res,rej)=>{const o=indexedDB.open(name);o.onsuccess=()=>res(o.result);o.onerror=()=>rej(o.error)}),ask=(m,k)=>new Promise((res,rej)=>{const q=old.transaction("files").objectStore("files")[m](k);q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error)});
    try{for(const id of await ask("getAllKeys")){const had=(sbLS.get(BT_BOOKS)||{})[me]||[];if(had.includes(id)||!tasks.some(t=>t.id===id&&t.book))continue;
      const f=await ask("get",id);if(!f||f.of)continue;if(sbGone)return;
      if(!await bkGet(id)){await bkStore("readwrite",s=>s.put({...f,of:me},id));delete bkMeta[id];bkLook(id)}
      sbLS.set(BT_BOOKS,{...(sbLS.get(BT_BOOKS)||{}),[me]:[...had,id]})}}
    finally{old.close()}}catch(_){}}   // no room, or the browser refuses: tried again next time
/* export and import only need what can go out to be out: a row that is too big must not stop someone from taking a copy */
async function btSending(){for(let i=0;i<30&&db.sending()&&!db.held();i++)await new Promise(r=>setTimeout(r,200));return db.sending()?"فيه تعديلات لسه مابعتتش. "+(db.held()?db.why(true)+".":"استنى لحظة وجرّب تاني."):""}
const btStop=()=>{sbGone=true;calBusy=0;LS.setItem=()=>{}};   // LS: what the page keeps by itself (the assistant's chat, the place in the menu, …)
function btWipeLocal(){btStop();try{wvStop(false);sessionStorage.removeItem("wvOpen")}catch(_){}try{indexedDB.deleteDatabase("daftar-cdn")}catch(_){}db.authBad=true;const uid=db.uid;sbSess=null;sbLS.set("sbdb:"+uid+":pending",null);sbLS.set("sbdb:"+uid+":patches",null);sbLS.set("sbdb:"+uid+":rules",null);sbLS.set("sbdb:"+uid+":cache",null);sbLS.set(SB_SESS,null);
  Object.keys(localStorage).filter(k=>k.startsWith("beta:")&&k!=="beta:ev-dev").forEach(k=>localStorage.removeItem(k))}   // the device's id stays (3 random letters): with another one, the event history of the same days would be written again
/* the red pill used to open the GitHub connect screen (the notebook's own behaviour): here it says why it is red instead */
document.addEventListener("click",e=>{if(!e.target.closest("#sync.err"))return;e.stopImmediatePropagation();e.preventDefault();
  syncSeen();const d=sbDb(),le=d&&d.lastErr;toast(d&&d.held()?d.why(true):d&&!d.sending()&&d.big()?d.big():le?"السبب: "+le:"مش متصل، وهيحاول تاني لوحده.")},true);
/* 15 Dec (#90): the delete-account word. Hamza forms of alef, tatweel, short vowels, direction marks and the «» from the label
   do not count against the user. */
const BT_DELW="امسح";let btDeleting=false,btLeaving=false;const btBooks=new Set();   // btBooks: ids of this account's books, taken before the server deletes them: a second try finds none
const btDelOk=v=>String(v||"").normalize("NFC").replace(/[\u064B-\u0652\u0640\u200B-\u200F\u061C\u2066-\u2069«»"']/g,"").replace(/[أإآٱ]/g,"ا").trim()===BT_DELW;
document.addEventListener("click",async e=>{const b=e.target.closest("[data-bt]");if(!b||btLeaving)return;const a=b.dataset.bt;   // signing out: the box stays, what is typed behind it now would be lost
  if(a==="feedback"){btFeedback();return}
  if(a==="account"){btAccount();return}
  if(a==="demo-yes"){btDemoAdd(b);return}
  if(a==="demo-no"){btDemoSeen(db.uid);btClose("bt-demo");return}
  if(a==="demo-close"){btClose("bt-demo");return}
  if(a==="late-done"){try{LS.setItem("late-seen",JSON.stringify([...new Set([...btLateSeen(),...btLateShown.map(movedKey)])].slice(-400)))}catch(_){}btClose("bt-late");btDemoOffer();return}
  if(a==="late-later"){btClose("bt-late");btDemoOffer();return}
  if(a==="old-later"){try{sessionStorage.setItem("daftar-old-later","1")}catch(_){}btClose("bt-old");if(!btLate())btDemoOffer();return}
  if(a==="close-fb"){btClose("bt-fb");return}
  if(a==="close-acc"){if(btDeleting)return;btClose("bt-acc");return}
  if(a==="tour"){btClose("bt-acc");startTour({feedback:true});return}
  if(a==="logout"){if(b.disabled)return;b.disabled=true;b.textContent="بيخرج…";
    btLeaving=true;const w=await btUnsaved().catch(()=>"معرفتش أخرج. جرّب تاني.");if(w){btLeaving=false;b.disabled=false;b.textContent="اخرج";btMsg(w,true);return}
    sbRelogin=true;   // the server ends the session before this page is left: a poll answered in between must not open the sign-in window over it
    /* 12 Dec (review 1.4): end this session on the server too, so its refresh token stops working (the other devices of the account stay signed in). With no network, or no answer in 4 seconds, we still sign out here. */
    try{await Promise.race([sbToken().then(t=>sbAuthReq("logout?scope=local",null,"POST",t)),new Promise(r=>setTimeout(r,4000))])}catch(_){}
    btWipeLocal();jForgetThen(()=>location.reload());return}
  if(a==="chpw"){const p=document.getElementById("bt-newpw").value;if(p.length<6){btMsg("الباسورد لازم 6 حروف على الأقل.",true);return}
    /* 12 Dec (review 1.4): a new password signs the other devices out (this one stays in). The server ends their sessions; a token they
       already hold works until it runs out, about an hour. */
    try{const r=await sbUser({password:p});if(!r.ok){btMsg("معرفتش أغيّره. جرّب باسورد تاني.",true);return}
      document.getElementById("bt-newpw").value="";let out=false;try{out=(await sbAuthReq("logout?scope=others",null,"POST",await sbToken())).ok}catch(_){}
      btMsg(out?"الباسورد اتغيّر. الأجهزة التانية هتخرج خلال ساعة.":"الباسورد اتغيّر، بس معرفتش أخرّج الأجهزة التانية. غيّره تاني كمان شوية.",!out)}
    catch(_){btMsg("مفيش نت. جرّب تاني.",true)}return}
  if(a==="export"){const w=await btSending();if(w){btMsg(w,true);return}
    try{const out={};let off=0;for(;;){const r=await sbRest("docs?select=col,id,data&order=col.asc,id.asc&limit=1000&offset="+off);if(!r.ok)throw new Error("http");const rows=await r.json();rows.forEach(x=>{(out[x.col]=out[x.col]||{})[x.id]=x.data});if(rows.length<1000)break;off+=1000}
      for(const n in db.files)for(const id in db.files[n].bad)if(db.files[n].docs[id])(out[n]=out[n]||{})[id]=db.files[n].docs[id];   // too big for the server: this browser's copy
      const a2=document.createElement("a");a2.href=URL.createObjectURL(new Blob([JSON.stringify({exportedAt:new Date().toISOString(),email:sbSess.user.email,data:out},null,1)],{type:"application/json"}));a2.download="daftar-data-"+new Date().toISOString().slice(0,10)+".json";document.body.appendChild(a2);a2.click();a2.remove();btMsg("الملف نزل.")}
    catch(_){btMsg("معرفتش أنزّل الداتا. جرّب تاني.",true)}return}
  if(a==="import"){const i=document.getElementById("bt-imp");if(i){i.value="";i.click()}return}
  /* 15 Dec (#90): a double tap on the old two-tap button deleted everything. The first tap now only opens a box; deleting
     needs the typed word (btDelOk) and a different button, and the box is locked while the request runs. */
  if(a==="del"){document.getElementById("bt-delbox").hidden=false;b.hidden=true;const w=document.getElementById("bt-delw");w.value="";
    document.querySelector('[data-bt="del-go"]').disabled=true;document.getElementById("bt-dele").textContent="";w.focus();return}
  if(a==="del-no"){if(btDeleting)return;document.getElementById("bt-delbox").hidden=true;const d=document.querySelector('[data-bt="del"]');d.hidden=false;d.focus();return}
  if(a==="del-go"){const w=document.getElementById("bt-delw"),no=document.querySelector('[data-bt="del-no"]'),lbl=b.textContent;
    if(btDeleting||!btDelOk(w.value))return;
    /* it would arrive after the account is gone, and nobody could delete it any more */
    {const up=btSendingFile(),m=document.getElementById("bt-dele");m.textContent=up;if(up)return}[...tasks.map(t=>t.id),...trash.map(x=>x.oid)].forEach(x=>btBooks.add(x));btDeleting=true;b.disabled=true;no.disabled=true;w.readOnly=true;b.textContent="بيتمسح…";
    try{await sbDeleteAccount();fClose();btWipeLocal();try{sessionStorage.setItem(BT_BYE,"1")}catch(_){}
      await Promise.race([bkWipe(db.uid,btBooks).catch(()=>{}),new Promise(r=>setTimeout(r,3000))]);jForgetThen(()=>location.reload())}
    catch(err){btDeleting=false;b.textContent=lbl;b.disabled=false;no.disabled=false;w.readOnly=false;
      const m=document.getElementById("bt-dele");if(m)m.textContent=err&&err.message==="auth"?"الجلسة خلصت. اخرج وادخل تاني، وبعدين جرّب تاني.":"معرفتش أمسح الحساب. جرّب تاني أو كلّم مالك.";if(m&&err&&err.message==="files-gone")m.textContent="اتمسحت الملفات، لكن الحساب لم يُمسح بعد. أعد المحاولة.";b.focus()}return}
});
document.addEventListener("input",e=>{if(e.target&&e.target.id==="bt-delw"){const g=document.querySelector('[data-bt="del-go"]');if(g)g.disabled=btDeleting||!btDelOk(e.target.value)}});
'''
rep("/* ===== storage on GitHub =====", beta + "/* ===== storage on GitHub =====")
rep("else{db=new LocalDB();}", "else{await 0;db=await bootBeta();}")   # after the whole script: 43_account.js comes later

# ---------- styles ----------
css = """
.wl-card .bt-in{font:inherit;font-size:17px;font-weight:500;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:12px 14px;min-height:48px;box-sizing:border-box;width:100%}
.wl-card label.bt-show{flex-direction:row;align-items:center;gap:8px;font-weight:500;font-size:15px}
.wl-card label.bt-show input{width:18px;height:18px;margin:0}
.wl-card textarea.bt-in{resize:vertical;min-height:110px;line-height:1.6}
.wl-card .bt-in:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.bt-sub{margin:0;color:var(--muted);font-size:15px;text-align:center;line-height:1.6}
.bt-note{margin:0;color:var(--muted);font-size:13px;text-align:center;line-height:1.6}
.bt-err{min-height:20px;color:var(--red);font-size:15px;line-height:1.5}
.bt-row{display:flex;gap:10px}.bt-row .btn{flex:1;justify-content:center;min-height:46px}
.wl-card .btn{min-height:46px;justify-content:center}
.bt-danger-zone{border-top:1px solid var(--line);padding-top:12px;display:flex;flex-direction:column;gap:8px}
.bt-delbox{display:flex;flex-direction:column;gap:8px}.bt-delbox[hidden]{display:none}.bt-delbox p{margin:0;color:var(--red);font-size:15px}.bt-delbox p:empty{display:none}
.btn.bt-danger{color:var(--red);border-color:var(--red)}
#bt-login,#bt-acc,#bt-fb{overflow:auto}
html body .wrap .foot{display:flex!important;padding:12px 0 6px}
html body .wrap .foot button{min-height:40px;padding:0 10px}
"""
src = src.replace(".test-flag{", css + ".test-flag{", 1)
open(sys.argv[2], "w", encoding="utf8").write(src); print("ok")
