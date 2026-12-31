/* ===== storage on GitHub =====
   each collection is one JSON file in the private data repo: data/<collection>.json = {"<doc id>": {...}}.
   writes apply on screen at once, then go to GitHub in one commit per file (debounced);
   a conflict (someone else committed first) re-reads the file and replays our changes on top.
   unsent changes are kept in this browser and sent on the next open.
   12 Dec 2026 (review 7.1-7.8, 3.1-3.3): a failure never empties the notebook and is named in the pill; retries back off and stop;
   every call has a timeout; the unsent queue is shared safely between tabs. */
const GH_CFG_KEY="gh-cfg", GH_PENDING_KEY="gh-pending", GH_CACHE_KEY="gh-cache", GH_MOVED_KEY="gh-moved", GH_LATE_KEY="gh-late";   // the last two: 46_moved.js
const ghLoad=k=>{try{return JSON.parse(localStorage.getItem(k)||"null")}catch(_){return null}};
const ghSave=(k,v)=>{try{v==null?localStorage.removeItem(k):localStorage.setItem(k,JSON.stringify(v));return true}catch(_){return false}};
/* the unsent queue: patches under their own key (38_doc_merge.js). null clears both */
const GH_PATCH_KEY="gh-patches:";   // + the repo: a tab on an older version that changes the repo does not know them, and they must never go to another one
const ghPatchKey=repo=>GH_PATCH_KEY+String(repo||(ghLoad(GH_CFG_KEY)||{}).repo||"").toLowerCase();
const ghQueue=()=>queueJoin(ghLoad(GH_PENDING_KEY),ghLoad(ghPatchKey()));
const ghKeepQueue=(q,repo)=>{const a=ghSave(ghPatchKey(repo),q&&queuePatches(q));return ghSave(GH_PENDING_KEY,q&&queueRest(q))&&a};
/* every GitHub call gives up after 20 s without an answer (then 60 s for the body), so a request that never settles cannot leave a file stuck on «بيحفظ…».
   the 20 s include sending the request, so a big file gets 1 s more per 50 KB over the first 100 KB (a slow upload is not cut off on every try) */
const ghFetch=async(url,opt)=>{const c=new AbortController(),t=setTimeout(()=>c.abort(),20000+Math.max(0,((opt&&opt.body)||"").length-100000)/50);
  try{return await fetch(url,{...opt,signal:c.signal})}finally{clearTimeout(t);setTimeout(()=>c.abort(),60000)}};
/* why a call failed, in words the user can act on. wait = ms before the next try (none = normal back-off), 0 = a retry cannot help */
function ghErr(r,name,write){const s=r.status,h=k=>r.headers.get(k);let m,wait;
  if(s===429||(s===403&&(h("retry-after")||h("x-ratelimit-remaining")==="0"))){const ra=+h("retry-after")*1000,rs=+h("x-ratelimit-reset")*1000-Date.now();
    m="GitHub بيقول استنى شوية، هيحاول تاني";wait=Math.min(Math.max(ra||rs||0,60000),3600000)}
  else if(s===403){m=write?"المفتاح مش مسموحله يكتب في الريبو":"المفتاح مش مسموحله يدخل على الريبو";wait=0}
  else if(s===404){m="مش لاقي الريبو، أو المفتاح مش مسموحله يدخل عليه";wait=0}
  else if(s===422){m="GitHub رفض الحفظ ("+name+")";wait=0}
  else m=(s>=500?"GitHub واقع":"GitHub رد بغلط")+" ("+s+")، هيحاول تاني";
  return Object.assign(new Error("http "+s),{status:s,m,wait})}
const b64enc=s=>{const b=new TextEncoder().encode(s);let bin="";for(let i=0;i<b.length;i+=0x8000)bin+=String.fromCharCode.apply(null,b.subarray(i,i+0x8000));return btoa(bin)};
const b64dec=s=>new TextDecoder().decode(Uint8Array.from(atob(String(s).replace(/\s/g,"")),c=>c.charCodeAt(0)));
const clone=o=>JSON.parse(JSON.stringify(o));
var ghScreen=false,ghLeaving=false;
/* a reload the user asked for (reconnect, «رجوع», disconnect) or that settings in another tab need: no "leave site?" question,
   except when the browser storage is full: the waiting edits are then only in memory. lose = the user already agreed to drop them */
const ghReload=lose=>{ghLeaving=!!lose||!(typeof db!=="undefined"&&db&&db.lsBad);setTimeout(()=>{ghLeaving=false},5000);location.reload()};
const syncWhy=t=>String(t).replace(/، \d+ تعديل مستني$/,"").replace(/، هيحاول تاني$/,"");
/* the reason was asked for by tapping the pill: do not show it again over that answer */
const syncSeen=()=>{clearTimeout(setSync._w);setSync._err=syncWhy($("#sync-t").textContent)};
function setSync(state,text){const el=$("#sync");if(!el)return;clearTimeout(setSync._t);el.hidden=false;el.className="sync"+(state?" "+state:"");$("#sync-t").textContent=text;
  /* a button only while there is a reason to press it (#143); not «disabled», which would drop the keyboard focus when the next try starts */
  el.tabIndex=state==="err"?0:-1;el.setAttribute("aria-disabled",String(state!=="err"));
  /* phones hide the pill text, so a new reason is shown once as a toast; the count of waiting edits changes on every edit and is not a new reason
     (a toast per edit would also cover the app's own toast and its «رجوع») */
  const why=syncWhy(text);
  /* for a screen reader: a new reason, never each save */
  const say=$("#sync-say");if(say&&(state==="err"?say.textContent!==why:!state))say.textContent=state?why:"";
  /* an open «رجوع» toast is never covered: the reason is shown when it closes, if it is still true. only «اتحفظ» ends a reason, «بيحفظ…» between tries does not */
  clearTimeout(setSync._w);
  if(state==="err"&&why!==setSync._err){
    if(window.toastUndo&&!$("#toast").hidden)setSync._w=setTimeout(()=>{if(el.classList.contains("err"))setSync("err",$("#sync-t").textContent)},1000);
    else{setSync._err=why;if(matchMedia("(max-width:640px)").matches)try{toast(text);clearTimeout(toast._t);toast._t=setTimeout(()=>{$("#toast").hidden=true},6000)}catch(_){}}}
  if(!state)setSync._err="";
  if(!state)setSync._t=setTimeout(()=>{el.hidden=true},1800)}
// the site's clock (the Date header of the page itself), or null when it cannot be known now (no network). Asked again every time,
// because a device's clock can change while the page stays open. siteOff: how far it was from this device's, for stamping
let siteAsk,siteOff=0;
function siteNow(){return siteAsk=siteAsk||fetch(location.pathname,{method:"HEAD",cache:"no-store",signal:inTime(10000)})
  .then(r=>{const t=r.ok&&Date.parse(r.headers.get("date"));if(!t)return null;siteOff=t-Date.now();return t})
  .catch(()=>null).finally(()=>{siteAsk=null})}
class GitHubDB{
  constructor(cfg){this.cfg=cfg;this.files={};this.pending=ghQueue()||{};this.cache=ghLoad(GH_CACHE_KEY)||{};this.authBad=false;this.until=0;this.own=new Set();this.seen=new Set();
    this.api=`https://api.github.com/repos/${cfg.repo}`;
    /* the notebook moved to an account: to read only (46_moved.js). looked: when GitHub was asked last, recent: what was saved since then */
    this.moved=ghLoad(GH_MOVED_KEY)===cfg.repo.toLowerCase();this.closing=null;this.looked=0;this.recent=[];this.refused=0;setTimeout(()=>this.look().catch(()=>{}),0);
    setInterval(()=>{if(!document.hidden)this.poll()},60000);
    document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="visible"){this.resume();this.poll()}});
    addEventListener("online",()=>{this.looked=0;this.resume()});   // what was written with no network is sent after a look, so it is named if the notebook moved
    /* edits left from last time in a section no screen opens by itself (a video script, last month's event log) must be sent too (#42) */
    setTimeout(()=>this.openWaiting(),5000);
    /* another tab of the notebook changed the shared queue or the offline copy */
    addEventListener("storage",e=>{
      /* another tab changed the repo or disconnected, or the browser data was cleared (key null): this tab must not put the old repo's edits back (gone() also stops every write until the reload) */
      if(this.gone()){ghReload(true);return}
      if(!e.key)return;
      if(e.key.endsWith(GH_PENDING_KEY)||e.key.includes(GH_PATCH_KEY))this.sync(true);
      else if(e.key.endsWith(GH_CACHE_KEY)){const c=ghLoad(GH_CACHE_KEY)||{};for(const n in c)if(!this.files[n])this.cache[n]=c[n]}
      else if(e.key===GH_CFG_KEY){const c=ghLoad(GH_CFG_KEY)||{};if(c.token&&c.token!==this.cfg.token)this.takeKey(c.token)}});
    addEventListener("beforeunload",e=>{if(!ghLeaving&&this.busy()){e.preventDefault();e.returnValue=""}});}
  /* a new key for the same repo, without a reload: load what the dead key could not, send what waits */
  takeKey(token){this.cfg.token=token;this.authBad=false;this.until=0;
    this.openWaiting();for(const n in this.files){const f=this.files[n];clearTimeout(f.retryT);f.retryT=null;f.stuck=false;f.retry=0;if(f.fresh)this.flushSoon(n,300);else this.load(n)}
    this.note()}
  /* the stored settings no longer point at this tab's repo */
  gone(){const c=ghLoad(GH_CFG_KEY);return !c||!c.repo||c.repo.toLowerCase()!==this.cfg.repo.toLowerCase()}
  openWaiting(){if(this.authBad||this.gone())return;for(const n in this.pending)if((this.pending[n]||[]).length&&!this.files[n])this.file(n)}
  busy(){return Object.values(this.files).some(f=>f.inflight||f.timer)||Object.values(this.pending).some(a=>a&&a.length)}
  async req(path,opt={}){const key=this.cfg.token;
    if(this.moved&&(opt.method==="PUT"||opt.method==="DELETE")&&!opt.queued){this.refuse();return new Response("{}",{status:403})}   // files; the queue still goes out
    const r=await ghFetch(this.api+path,{cache:"no-store",...opt,headers:{"Accept":"application/vnd.github+json","Authorization":"Bearer "+key,"X-GitHub-Api-Version":"2022-11-28",...(opt.body?{"Content-Type":"application/json"}:{})}});
    if(r.status===401&&key===this.cfg.token){this.authBad=true;this.note()}
    return r;
  }
  /* the pill tells the worst thing that is true: dead key, full browser storage, a failed file, saving, saved; with how many edits still wait in this browser */
  note(){const n=Object.values(this.pending).reduce((a,l)=>a+(l?l.length:0),0),w=n?"، "+n+" تعديل مستني":"",bad=this.fatal()||Object.values(this.files).find(f=>f.why);
    if(this.gone())setSync("err","الدفتر اتفصل من المتصفح ده. افتح الصفحة من جديد"+w);
    else if(this.authBad)setSync("err","المفتاح مش شغال"+w);
    else if(this.lsBad&&n)setSync("err","مساحة المتصفح مليانة، ماتقفلش الصفحة"+w);
    else if(bad)setSync("err",bad.why+w);
    else if(n&&this.until>Date.now())setSync("err","GitHub بيقول استنى شوية"+w);
    else if(this.busy())setSync("busy","بيحفظ…");
    else setSync("","اتحفظ")}
  /* a file a retry cannot help (no permission, repo or branch gone, refused, broken) */
  fatal(){return Object.values(this.files).find(f=>f.why&&f.fatal)}
  /* true while edits can only stay in this browser: the "saved" toasts say so */
  held(){return this.authBad||navigator.onLine===false||(this.until>Date.now()&&Object.values(this.pending).some(l=>l&&l.length))||Object.values(this.files).some(f=>f.why&&(this.pending[f.name]||[]).length)}
  file(name){if(!this.files[name]){const c=this.cache[name];
      this.files[name]={name,docs:c?c.docs:{},sha:c?c.sha:null,subs:[],loaded:!!c,inflight:false,timer:null,again:false,retry:0};
      if(c)setTimeout(()=>onArrival(()=>this.emit(name)),0);
      this.load(name);}
    return this.files[name]}
  load(name){if(this.hold(name))return Promise.resolve();return this.fetch(name).then(()=>{this.files[name].retry=0;this.flushSoon(name,10)}).catch(e=>this.fail(name,e))}
  /* GitHub also answers 404 when the key lost the repo, the repo was renamed or the branch is gone.
     a missing file is a new file only when the branch is listed (or the repo has no branch yet: a brand-new empty repo).
     asked at most once a minute and shared by every file that got a 404. */
  branch(){const br=this.cfg.branch||"main";
    if(!this.brP||Date.now()-this.brAt>60000){this.brAt=Date.now();
      this.brP=this.req("/branches?per_page=100").then(async r=>{if(!r.ok)throw ghErr(r);const l=await r.json();
        if(l.length&&!l.some(b=>b.name===br))throw Object.assign(new Error("branch"),{status:404,m:"الفرع "+br+" مش موجود في الريبو",wait:0})});
      this.brP.catch(()=>{this.brP=null})}
    return this.brP}
  async fetch(name){
    const f=this.files[name];let docs={},sha=null;const r=await this.req(`/contents/data/${name}.json?ref=${encodeURIComponent(this.cfg.branch||"main")}`);
    if(r.status===404){await this.branch()}
    else if(!r.ok)throw ghErr(r,name);
    else{const j=await r.json();let txt;
      if(j.content&&j.encoding==="base64")txt=b64dec(j.content);
      else{const b=await this.req(`/git/blobs/${j.sha}`);if(!b.ok)throw new Error("blob "+b.status);txt=b64dec((await b.json()).content)}
      /* a file that is not a JSON object is named and left alone: no retry, and it is never written over */
      let d;try{d=txt.trim()?JSON.parse(txt):{}}catch(_){}
      if(!d||typeof d!=="object"||Array.isArray(d))throw Object.assign(new Error("json"),{m:"ملف "+name+".json بايظ، صلّحه على GitHub",wait:0});
      docs=d;sha=j.sha}
    /* take in the other tabs' edits first, then put all that waits on the new copy in order: a later patch put on it first would make replay skip the earlier ones */
    this.sync();f.docs=docs;f.sha=sha;
    const old=(this.pending[name]||[]).filter(o=>o.t==="delete"&&o.n===undefined);if(old.length){old.forEach(o=>{o.n=movedTitle(name,o.id,docs[o.id])});this.savePending()}   // from an older version, see write
    this.replay(name);f.loaded=f.fresh=true;f.why="";f.stuck=f.fatal=false;this.remember(name);onArrival(()=>this.emit(name));
    if(Object.values(this.files).every(x=>x.loaded)&&!this.busy())this.note();
  }
  waitFor(e){if(e&&e.wait)this.until=Math.max(this.until,Date.now()+e.wait)}
  /* GitHub said how long to wait (429 / rate limit), and the limit is on the key, not on one file: nothing goes out before then */
  hold(name){const f=this.files[name],left=this.until-Date.now();if(left<=0)return false;
    if(!f.retryT)f.retryT=setTimeout(()=>{f.retryT=null;this.go(name)},left);this.note();return true}
  replay(name){const f=this.files[name];for(const op of this.pending[name]||[])this.apply(f.docs,op,name)}
  /* update never creates: an edit that arrives after the document was deleted (here or on another device) is dropped,
     not turned into a document with only the edited fields. settings docs (config) are never deleted and are first written with update, so there it still creates.
     create writes only when the document is absent (default settings must not replace real ones on replay).
     unless: an update left out when the document's status is one of these (a day closed elsewhere is not closed again).
     merge: fields that are groups of answers, added into the stored group instead of replacing it.
     patch: a change to some entries of a document (38_doc_merge.js); it makes the document if there is none. */
  apply(docs,op,name){if(op.t==="set")docs[op.id]=clone(op.d);
    else if(op.t==="create"){if(!docs[op.id])docs[op.id]=clone(op.d)}
    else if(op.patch){const d=docPatch(docs[op.id],op.patch);if(d)docs[op.id]=d}
    else if(op.t==="update"){const o=docs[op.id];if(op.unless&&o&&op.unless.includes(o.status))return;
      if(o||name==="config"){const d=clone(op.d);for(const k of op.merge||[])if(d[k])d[k]={...((o||{})[k]||{}),...d[k]};docs[op.id]={...(o||{}),...d}}}
    else if(op.t==="delete")delete docs[op.id]}
  /* the offline copy can be rebuilt, the queue cannot: when the browser storage is full the copy is dropped to make room */
  remember(name){if(this.gone())return;const f=this.files[name];
    /* 24 Dec: the offline copy is only ever a copy of something loaded. A script (or a setting) written before the others arrived would
       otherwise stand for all of them: the old scripts would look empty, and the default templates would look like the user's own */
    if((name==="videoscripts"||name==="config")&&!f.loaded&&!this.cache[name])return;
    this.cache[name]={docs:f.docs,sha:f.sha};if(this.noCache)return;
    if(!ghSave(GH_CACHE_KEY,this.cache)){ghSave(GH_CACHE_KEY,null);this.noCache=true;toast("مساحة المتصفح مليانة: الدفتر مش هيفتح من غير نت")}}
  savePending(){if(this.gone())return;if(ghKeepQueue(this.pending)){this.lsBad=false;return}
    ghSave(GH_CACHE_KEY,null);this.noCache=true;this.lsBad=!ghKeepQueue(this.pending)}
  /* the queue in localStorage is shared by every open tab, so before using it: take in what other tabs added (and show it),
     drop what they already sent, and keep this tab's own unsent edits even if another tab wrote the key without them
     (only edits never seen in the stored queue: one that was there and is gone was sent by another tab, sending it again could undo a newer edit).
     an edit is put back at most once: it then counts as seen, so a tab that cannot send (dead key) and a tab that sends it do not pass it back and forth forever.
     later = called from the storage event: send the other tab's edits from here too, but only after 5 s, in case that tab was closed before it could. */
  sync(later){if(this.lsBad||this.gone())return;const st=ghQueue()||{};let put=false;
    for(const name of new Set([...Object.keys(st),...Object.keys(this.pending)])){
      const mine=this.pending[name]||[],has=new Set(mine.map(o=>o.k)),in_st=new Set((st[name]||[]).map(o=>o.k)),f=this.files[name];let got=false;
      for(const op of st[name]||[])if(!has.has(op.k)){got=true;if(f)this.apply(f.docs,op,name)}
      const lost=mine.filter(o=>this.own.has(o.k)&&!in_st.has(o.k)&&!this.seen.has(o.k));if(lost.length)put=true;lost.forEach(o=>this.seen.add(o.k));in_st.forEach(k=>this.seen.add(k));
      this.pending[name]=(st[name]||[]).concat(lost);
      if(got&&!f)setTimeout(()=>this.openWaiting(),5000);   // from a tab that may be closed before it can send
      if(got&&f){this.emit(name);if(later&&!f.timer&&!f.inflight)this.flushSoon(name,5000)}}
    if(put)this.savePending()}
  /* one place for every failed read or write: say why, retry with back-off (2 s doubling, about 8.5 min in all) and stop after 8 tries.
     wait 0 = a retry cannot help (no permission, repo or branch gone, broken file). the red pill opens the connect screen.
     tries start again on a new edit, when the network comes back, or when the tab is shown again (resume). */
  fail(name,e){const f=this.files[name];f.subs.forEach(s=>!f.loaded&&s.err&&s.err(e));
    if(this.authBad){this.note();return}
    this.lastErr={file:name,status:(e&&e.status)||0,msg:String(e&&(e.m||e.message)),at:Date.now()};
    clearTimeout(f.retryT);f.retryT=null;f.retry++;f.why=(e&&e.m)||"مش متصل، هيحاول تاني";f.fatal=!!(e&&e.wait===0);
    this.waitFor(e);
    if(f.fatal||(f.retry>8&&!(e&&e.wait))){f.stuck=true;f.why=(e&&e.m)?f.why.replace("، هيحاول تاني",""):"مش متصل"}
    else f.retryT=setTimeout(()=>{f.retryT=null;this.go(name)},(e&&e.wait)||Math.min(1000*2**f.retry,300000));
    this.note()}
  go(name){const f=this.files[name];if(f.fresh)this.flush(name);else this.load(name)}
  /* try again now (tab shown again, network back, red pill), unless GitHub asked to wait */
  resume(){if(this.until>Date.now())return;this.openWaiting();for(const name in this.files){const f=this.files[name];
    if(f.stuck||f.retryT){clearTimeout(f.retryT);f.retryT=null;f.stuck=false;f.retry=0;this.go(name)}}}
  emit(name){const f=this.files[name];if(!f.loaded&&!this.cache[name])return;
    for(const s of f.subs)this.deliver(f,s)}
  deliver(f,s){
    /* fromCache: this answer is the saved copy, GitHub has not answered yet (defaults must not be seeded from it).
       all settings docs share one file, so a doc subscriber is called only when its own doc changed. */
    if(s.docId){const d=f.docs[s.docId],sig=(f.fresh?"s":"c")+JSON.stringify(d);if(s.sig===sig)return;s.sig=sig;
      s.fn({id:s.docId,exists:!!d,fromCache:!f.fresh,data:()=>d?clone(d):undefined});return}
    let ids=Object.keys(f.docs);if(s.where){const [k,op,v]=s.where;ids=ids.filter(id=>{const x=f.docs[id][k];return op===">="?x>=v:op==="=="?x===v:op==="<="?x<=v:true})}
    s.fn({docs:ids.map(id=>({id,exists:true,data:()=>clone(f.docs[id])}))})}
  /* n: the name of what is deleted, for the list of late edits (46_moved.js) */
  write(name,op){if(this.moved)return this.refuse(name,op);const f=this.file(name);this.sync();if(op.t==="delete")op.n=movedTitle(name,op.id,f.docs[op.id]);op.k=Date.now().toString(36)+Math.random().toString(36).slice(2,8);this.own.add(op.k);
    (this.pending[name]=this.pending[name]||[]).push(op);this.savePending();
    this.apply(f.docs,op,name);this.remember(name);this.emit(name);f.retry=0;this.flushSoon(name,700);return Promise.resolve()}
  flushSoon(name,ms){const f=this.files[name];if(!f||!(this.pending[name]||[]).length)return;
    if(this.authBad){this.note();return}
    clearTimeout(f.timer);f.timer=setTimeout(()=>{f.timer=null;this.flush(name)},ms);this.note()}
  async flush(name){
    const f=this.files[name];if(!f.loaded||this.authBad||this.gone())return;
    if(f.inflight){f.again=true;return}
    if(this.hold(name))return;
    /* did the notebook move? What is sent after that is named (movedLate). A list that fails does not hold the save back: it is named when the list works again */
    if((this.lookP||Date.now()-this.looked>60000)&&(this.pending[name]||[]).length){f.inflight=true;this.looked=Date.now();   // also when it fails: asked once a minute
      const p=this.look();await Promise.race([p.catch(e=>this.waitFor(e)),new Promise(r=>setTimeout(r,Math.max(0,this.lookAt+5000-Date.now())))]);
      f.inflight=false;if(this.authBad||this.gone()||this.hold(name))return}
    this.sync();
    const ops=(this.pending[name]||[]).slice();if(!ops.length){if(f.fresh){f.why="";f.stuck=f.fatal=false}if(!this.busy())this.note();return}
    f.inflight=true;clearTimeout(f.retryT);f.retryT=null;this.note();
    try{
      const body={message:`دفتر: ${name} (${ops.length} تعديل)`,content:b64enc(JSON.stringify(f.docs,null,1)+"\n"),branch:this.cfg.branch||"main"};
      if(f.sha)body.sha=f.sha;
      const r=await this.req(`/contents/data/${name}.json`,{method:"PUT",queued:true,body:JSON.stringify(body)});
      /* someone else committed first: 409 (our sha is old), or 422 when we sent no sha for a file that exists by now.
         re-read and put our edits on top, at most 3 times in a row. any other 422 is a refusal, not a conflict. */
      if((r.status===409||(r.status===422&&!body.sha))&&(f.clash=(f.clash||0)+1)<=3){await this.fetch(name);f.inflight=false;return this.flush(name)}
      if(!r.ok)throw ghErr(r,name,true);
      const j=await r.json();f.sha=j.content.sha;f.clash=0;
      {const l=movedNames(name,ops,f.docs);if(this.moved||this.closing)movedLate(l);else this.recent.push(...l)}
      const sent=new Set(ops.map(o=>o.k));this.sync();
      this.pending[name]=(this.pending[name]||[]).filter(o=>!sent.has(o.k));this.savePending();this.remember(name);
      f.retry=0;f.why="";f.stuck=f.fatal=false;f.inflight=false;
      if(f.again||(this.pending[name]||[]).length){f.again=false;return this.flush(name)}
      if(!this.busy())this.note();
    }catch(e){f.inflight=false;f.clash=0;this.fail(name,e)}
  }
  async shas(){const r=await this.req(`/contents/data?ref=${encodeURIComponent(this.cfg.branch||"main")}`);if(!r.ok)throw ghErr(r);
    const l=Object.fromEntries((await r.json()).map(it=>[it.name.replace(/\.json$/,""),it.sha]));this.mark("moved" in l);return l}
  /* the list of files, asked for the mark alone. A new repo has no data folder yet */
  look(){if(!this.lookP)this.lookAt=Date.now();return this.lookP=this.lookP||this.shas().catch(e=>{if(!e||e.status!==404)throw e;this.looked=Date.now()}).finally(()=>{this.lookP=null})}
  mark(on){this.looked=Date.now();
    if(!on){this.recent=[];this.closing=null;if(this.moved){this.moved=false;ghSave(GH_MOVED_KEY,null);movedPaint()}return}
    if(this.moved||this.closing)return;
    /* what is being typed goes into the queue first; the queue is still sent */
    const c=this.closing={};movedLate(this.recent);this.recent=[];
    movedLastWords().finally(()=>{if(this.closing!==c)return;this.closing=null;this.moved=true;ghSave(GH_MOVED_KEY,this.cfg.repo.toLowerCase());movedPaint()})}
  /* an edit that is not taken is an error for the one who asked, so a form keeps its words. The screen goes back to what is stored (for what the page tries
     by itself at most every 10 s: a redraw must not start the next try at once), and it is said when somebody did it */
  refuse(name,op){const now=this.refused=Date.now(),f=name&&this.files[name],own=name==="config"&&op.id==="app",did=movedPressed()&&!own;if(did)movedSay();
    if(f&&!own&&(did||!(now-f.back<10000))){f.back=now;setTimeout(()=>{f.subs.forEach(s=>{if(s.docId===op.id)s.sig=null});this.emit(name)},50)}
    const p=Promise.reject(Object.assign(new Error("closed"),{closed:true}));p.catch(()=>{});return p}
  /* 24 Dec: asked before the page writes something by itself. true = GitHub answered just now that these files are the ones in memory
     (a newer one is read first). fresh alone is not enough: a page a phone kept in memory for days is still "fresh". */
  async current(names){
    if(this.authBad||this.until>Date.now()||!names.every(n=>this.files[n]&&this.files[n].fresh))return false;
    let sha;try{sha=await this.shas()}catch(e){this.waitFor(e);return false}
    if(this.moved||this.closing)return false;   // nothing is written by itself any more
    for(const n of names){const f=this.files[n];if((sha[n]||null)===f.sha)continue;
      if(f.inflight)return false;
      /* the read clears a "gave up" mark, so what waits is sent again from here */
      try{await this.fetch(n);this.flushSoon(n,10)}catch(e){this.fail(n,e);return false}}
    return true}
  async poll(){
    if(this.authBad||this.until>Date.now()||!Object.keys(this.files).length)return;
    try{const sha=await this.shas();
      for(const name in sha){const f=this.files[name];
        if(f&&f.loaded&&f.sha!==sha[name]&&!f.inflight&&!f.timer&&!(this.pending[name]||[]).length){await this.fetch(name)}}
      if(!this.busy())this.note();
    }catch(e){this.waitFor(e)}
  }
  collection(name){const self=this;
    const sub=(fn,err,where)=>{const f=self.file(name);const s={fn,err,where};f.subs.push(s);if(f.loaded)onArrival(()=>self.deliver(f,s));return()=>{f.subs=f.subs.filter(x=>x!==s)}};
    return{doc:id=>({set:d=>self.write(name,{t:"set",id,d}),create:d=>self.write(name,{t:"create",id,d}),update:(d,unless,merge)=>self.write(name,{t:"update",id,d,unless,merge}),patch:(d,how,empty)=>self.write(name,{t:"patch",id,patch:docPatchOp(d,how,empty)}),delete:()=>self.write(name,{t:"delete",id})}),
      onSnapshot:(fn,err)=>sub(fn,err),
      where:(k,op,v)=>({onSnapshot:(fn,err)=>sub(fn,err,[k,op,v])})}}
  doc(path){const [c,id]=path.split("/");const self=this;
    return{onSnapshot:(fn,err)=>{const f=self.file(c);const s={fn,err,docId:id};f.subs.push(s);if(f.loaded)onArrival(()=>self.deliver(f,s));return()=>{f.subs=f.subs.filter(x=>x!==s)}}}}
}
/* "saved" must not be said while the edit can only stay in this browser (no network, dead key, GitHub refusing) */
{const _toast=toast;toast=function(m,...rest){   /* pass every argument on: toast(m,undo,tid) since #104 */
  if(typeof m==="string"&&/^(النوت |الشيت )?اتحفظ|^اتقفل، .*اتحفظ/.test(m)&&typeof db!=="undefined"&&db instanceof GitHubDB&&db.held())
    m=db.authBad?"اتسجّل هنا، هيتبعت لما تحط مفتاح جديد":db.fatal()?"اتسجّل هنا، ومش هيتبعت قبل ما تحل اللي في الخانة الحمرا"
      :navigator.onLine===false||Object.values(db.files).some(f=>/^مش متصل/.test(f.why||""))?"اتسجّل هنا، هيتبعت لما الاتصال يرجع":"اتسجّل هنا، هيتبعت لما GitHub يرد";
  return _toast(m,...rest)}}
async function ghCheck(cfg){
  try{const r=await ghFetch(`https://api.github.com/repos/${cfg.repo}`,{cache:"no-store",headers:{"Accept":"application/vnd.github+json","Authorization":"Bearer "+cfg.token}});
    if(r.status===401)return"المفتاح غلط أو انتهى. اعمل مفتاح جديد.";
    if(r.status===404||r.status===403)return"مش لاقي الريبو، أو المفتاح مش مسموحله يدخل عليه. اتأكد من اسم الريبو، وإن المفتاح مختار عليه الريبو ده.";
    if(!r.ok)return"GitHub مردش ("+r.status+"). جرّب تاني.";
    const j=await r.json();if(j.permissions&&j.permissions.push===false)return"المفتاح بيقرا بس. لازم Contents يبقى Read and write.";
    return"";
  }catch(_){return"مفيش نت، أو GitHub مش بيرد. جرّب تاني."}
}
/* edits that are still only in this browser (review 7.6: changing the repo or disconnecting deletes them, so say how many first) */
const ghWaiting=()=>Object.values((typeof db!=="undefined"&&db&&db.pending)||ghQueue()||{}).reduce((a,l)=>a+(Array.isArray(l)?l.length:0),0);
function ghConnectView(msg){
  const cfg=ghLoad(GH_CFG_KEY)||{};ghScreen=true;$("#tabs").hidden=!cfg.token;$("#foot").hidden=true;
  $("#chips").hidden=true;$("#segs").hidden=true;const tb=document.querySelector(".wrap>.bar");if(tb)tb.hidden=true;
  $("#view").innerHTML=`<section class="section"><form class="gh" id="gh-form" autocomplete="off">
    <h2>وصّل الدفتر بالداتا بتاعتك</h2>
    <p class="note" style="margin:0">التسكات محفوظة في الريبو الخاص بتاعك على GitHub. الصفحة محتاجة مفتاح يدخل على الريبو ده بس. المفتاح بيتحفظ في المتصفح ده بس، ومحدش غيرك بيشوفه.</p>
    <ol>
      <li>افتح <a href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noopener">github.com/settings/personal-access-tokens/new</a></li>
      <li>الاسم: <code>daftar-malek</code>. والـ Expiration: سنة.</li>
      <li>Repository access: <b>Only select repositories</b>، واختار <code>daftar-malek-data</code> بس.</li>
      <li>Permissions ← Repository permissions ← <b>Contents</b>: <b>Read and write</b>.</li>
      <li>Generate token، وانسخه وحطه تحت.</li>
    </ol>
    <label>الريبو<input id="gh-repo" value="${esc(cfg.repo||"MalekAhmed01/daftar-malek-data")}" spellcheck="false"></label>
    <label>المفتاح<input id="gh-token" type="password" value="" placeholder="github_pat_…" spellcheck="false"></label>
    ${msg?`<div class="err">${esc(msg)}</div>`:""}
    <div class="actions"><div class="grow"><button class="btn primary" type="submit">اتصل</button>${cfg.token?`<button class="btn" type="button" id="gh-back">رجوع</button>`:""}</div>
    ${cfg.token?`<button class="btn danger" type="button" id="gh-forget">افصل المتصفح ده</button>`:""}</div>
  </form></section>`;
}
document.addEventListener("submit",async e=>{
  if(e.target.id!=="gh-form")return;e.preventDefault();
  const old=ghLoad(GH_CFG_KEY)||{};
  const cfg={repo:$("#gh-repo").value.trim().replace(/^https?:\/\/github\.com\//,"").replace(/\/$/,""),token:$("#gh-token").value.trim()||old.token||"",branch:"main"};
  if(!/^[\w.-]+\/[\w.-]+$/.test(cfg.repo)){ghConnectView("اكتب الريبو بالشكل ده: MalekAhmed01/daftar-malek-data");return}
  if(!cfg.token){ghConnectView("حط المفتاح.");return}
  const btn=e.target.querySelector("button[type=submit]");btn.disabled=true;btn.textContent="بيتأكد…";
  const err=await ghCheck(cfg);if(err){ghConnectView(err);return}
  /* GitHub repo names ignore case: the same repo typed in other letters keeps the waiting edits.
     another repo with edits waiting: the first press only warns (the form keeps what was typed), the second switches */
  if(old.repo&&old.repo.toLowerCase()!==cfg.repo.toLowerCase()){const n=ghWaiting(),typed=$("#gh-token").value;
    if(n&&e.target.dataset.sure!==cfg.repo){ghConnectView(`فيه ${n} تعديل ماتبعتش للريبو القديم لسه، ولو غيّرت الريبو هيتمسحوا. لو متأكد دوس «اتصل» تاني.`);
      $("#gh-repo").value=cfg.repo;$("#gh-token").value=typed;$("#gh-form").dataset.sure=cfg.repo;return}
    /* the settings first: another open tab that sees the queue go must already see that the repo changed (gone()) */
    ghSave(GH_CFG_KEY,cfg);ghSave(GH_CACHE_KEY,null);ghSave(GH_LATE_KEY,null);ghKeepQueue(null,old.repo);jForgetThen(()=>ghReload(true));return}
  ghSave(GH_CFG_KEY,cfg);
  /* full browser storage: the waiting edits are only in this page's memory, a reload would lose them */
  if(old.repo&&typeof db!=="undefined"&&db instanceof GitHubDB&&db.lsBad){db.takeKey(cfg.token);ghScreen=false;$("#tabs").hidden=$("#foot").hidden=false;setTabs();render();return}
  ghReload();
});
document.addEventListener("click",e=>{
  if(e.target.id==="gh-settings"){ghConnectView("");return}
  if(e.target.closest&&e.target.closest("#sync.err")){syncSeen();
    if(typeof db!=="undefined"&&db instanceof GitHubDB&&!db.authBad&&!db.fatal()&&!db.gone()){const left=db.until-Date.now();
      if(left>0)toast("GitHub طالب نستنى. هيحاول لوحده بعد "+fmtMin(Math.ceil(left/60000)));
      else{db.resume();toast(db.lsBad?"بيحاول تاني. مساحة المتصفح مليانة، ماتقفلش الصفحة":"بيحاول تاني")}return}
    ghConnectView($("#sync-t").textContent);return}
  if(e.target.id==="gh-back"){ghReload();return}
  if(e.target.id==="gh-forget"){if(e.target.dataset.sure!=="1"){const n=ghWaiting();e.target.dataset.sure="1";e.target.textContent=n?`فيه ${n} تعديل ماتبعتش وهيتمسحوا. اضغط تاني لو متأكد`:"متأكد؟ اضغط تاني";return}
    try{indexedDB.deleteDatabase("daftar-cdn")}catch(_){}   // the countdown pictures kept on this device
    try{wvStop(false);sessionStorage.removeItem("wvOpen")}catch(_){}
    const {repo}=ghLoad(GH_CFG_KEY)||{};ghSave(GH_CFG_KEY,null);ghSave(GH_CACHE_KEY,null);ghSave(GH_MOVED_KEY,null);ghSave(GH_LATE_KEY,null);ghKeepQueue(null,repo);if(sbSess)shLogout();
    jForgetThen(()=>ghReload(true))}   // the Obsidian folder, and the journal text kept for its files
});

(async()=>{
  if(window.claude?.use){db=await window.claude.use("db")}
  else{const cfg=ghLoad(GH_CFG_KEY);
    if(!cfg||!cfg.token){ghConnectView("");return}
    db=new GitHubDB(cfg);$("#foot").hidden=false;setSync("busy","بيحمّل…");}
  if(!db){loaded=true;$("#view").innerHTML=`<div class="empty">التسكات مش متاحة في العرض ده. افتح الصفحة من حسابك على claude.ai.</div>`;return}
  col=db.collection("tasks");
  col.onSnapshot(snap=>{
    tasks=snap.docs.map(d=>{const x=safeDays(normArea({id:d.id,...d.data()}));if(x.pri==="yellow")x.pri="blue";if(x.pri&&!PRI.some(p=>p[0]===x.pri))x.pri="blue";if(x.book&&typeof x.book==="object")x.book={...x.book,total:Math.max(0,parseInt(x.book.total,10)||0),page:Math.max(0,parseInt(x.book.page,10)||0)};return x});const first=!loaded;loaded=true;weekCame("tasks");render();if(first&&pomo)paintPomo();
  },()=>{const first=!loaded;loaded=true;weekFail("tasks");
    if(first&&view!=="analytics")$("#view").innerHTML=`<div class="empty">مقدرتش أجيب التسكات. اتأكد إن النت شغال، أو دوس على الترس فوق ← «الاتصال بـ GitHub».</div>`});
  const keepTyping=()=>{const a=focusEl();return a&&(a.tagName==="INPUT"||a.tagName==="TEXTAREA")&&(view==="notes"||view==="content")};
  routCol=db.collection("routine");
  routCol.onSnapshot(snap=>{
    routineDays={};snap.docs.forEach(d=>{routineDays[d.id]=d.data()});weekCame("routine");render();
  },()=>weekFail("routine"));
  trashCol=db.collection("trash");const purged=new Set();siteNow();
  trashCol.onSnapshot(snap=>{weekCame("trash");trash=snap.docs.map(d=>{const x=d.data();return {...x,oid:x.id,id:d.id}});
    trash=trash.filter(x=>!purged.has(x.id));
    // for good only by the site's clock: a device with a wrong date must not empty the trash
    if(trash.some(x=>Date.now()+siteOff-(x.deletedAt||0)>WEEK))siteNow().then(now=>{if(now===null)return;
      const old=trash.filter(x=>now-(x.deletedAt||0)>WEEK&&!purged.has(x.id));if(!old.length)return;
      old.forEach(x=>{purged.add(x.id);trashCol.doc(x.id).delete().catch(()=>{})});trash=trash.filter(x=>!purged.has(x.id));
      if(view==="settings"||view==="notes"&&nFilter==="__trash")render()});
    if(view==="settings")render()},()=>{});
  db.doc("config/areas").onSnapshot(d=>{areaCfg=d.exists?d.data():null;applyAreaCfg();if(view!=="settings"||!setDraft)render()},()=>{});
  jCol=db.collection("journal");
  jCol.onSnapshot(snap=>{weekCame("journal");const n={};snap.docs.forEach(d=>{n[d.id]=d.data()});journal=n;jSync();if(view==="notes"&&notesMode==="journal")jAfter();else jFilesOut();
    if(view==="notes"&&notesMode==="journal"&&(focusEl()||{}).id==="j-text"){jPaint();return}if(view==="notes"&&notesMode==="journal")render()},()=>{});
  libCol=db.collection("files");
  libCol.onSnapshot(snap=>{lib=snap.docs.map(d=>({id:d.id,...d.data()}));fFollow();
    if(view==="notes"&&notesMode==="files"&&!fEdit&&!(document.activeElement&&document.activeElement.id==="f-q"))render()},()=>{});
  db.doc("config/eventlog").onSnapshot(d=>{evBoot(d)},()=>{});
  db.doc("config/money").onSnapshot(d=>{const x=d.exists?d.data():{};const on=!!x.on;const chv=x.charity==null?15:Math.max(0,Math.min(100,+x.charity||0)),chg=on!==mnyOn||chv!==mnyCfg.charity;mnyCfg={charity:chv};if(on!==mnyOn){mnyOn=on;if(!on&&view==="money")view="today"}if(chg&&!mnyBusy())render()},()=>{});
  db.collection("moneymonths").onSnapshot(s=>{const first=arrived.moneymonths!==true;weekCame("moneymonths");let ch=false;s.docs.forEach(x=>{const dd=x.data(),sig=y=>y&&JSON.stringify([y.avail,y.jobs,y.exp]);if(sig(dd)!==sig(mnyM[x.id]))ch=true;mnyM[x.id]=dd});if(ch&&view==="money"&&!mnyBusy()||(first||ch)&&view==="analytics")render()},()=>weekFail("moneymonths"));
  db.collection("ledger").onSnapshot(s=>ldCame(s),()=>weekFail("ledger"));
  db.doc("config/wallets").onSnapshot(d=>ldWalletsCame(d),()=>weekFail("config"));
  db.doc("config/monthstep").onSnapshot(d=>mrStepCame(d),()=>weekFail("config"));
  db.doc("config/inbox").onSnapshot(d=>{ibxCame(d)},()=>{});
  db.doc("config/countdowns").onSnapshot(d=>{cdnBoot(d)},()=>{});
  db.doc("config/habits").onSnapshot(d=>{const on=!!(d.exists&&d.data().on);if(on!==hbOn){hbOn=on;if(!on&&view==="habits")view="today";render()}},()=>{});
@@owner@@  db.doc("config/app").onSnapshot(newsBoot,()=>{});
  db.doc("config/app").onSnapshot(d=>{appName=d.exists?(d.data().name||""):"";applyAppName()},()=>{});
  db.doc("config/notelabels").onSnapshot(d=>{const l=d.exists&&d.data().list;kLabStore=Array.isArray(l)?l.filter(x=>typeof x==="string"&&x):[];if(view==="notes"&&$("#klab").hidden)render()},()=>{});
  db.doc("config/assistant").onSnapshot(d=>{const v=aiAboutText(d.exists&&d.data().about);if(v===aiAbout)return;aiAbout=v;if(view==="settings")render()},()=>{});
  db.doc("config/menu").onSnapshot(mnApply);db.doc("config/team").onSnapshot(d=>{const p=d.exists&&d.data().people;team=Array.isArray(p)?p.filter(x=>x&&x.id&&x.name):[];if(!(view==="team"&&document.activeElement&&document.activeElement.closest("form")))render()},()=>{});
  db.doc("config/goals").onSnapshot(d=>{const it=d.exists&&d.data().items;goals=Array.isArray(it)?it.filter(g=>g&&g.on):[];if(!(view==="settings"&&document.activeElement&&document.activeElement.closest("#goals-set")))render()},()=>{});
  db.doc("config/routine").onSnapshot(d=>{const items=d.exists&&d.data().items;if(Array.isArray(items)){routineItems=items;render()}},()=>{});
  meetCol=db.collection("meetings");
  meetCol.onSnapshot(snap=>{meetings=snap.docs.map(d=>{const x={id:d.id,...d.data()};if(typeof x.date!=="string"||!/^\d{4}-\d\d-\d\d$/.test(x.date))x.date="";if(typeof x.time!=="string"||!/^\d\d:\d\d$/.test(x.time))x.time="";return x});meetAlerts();if((view==="today"||view==="upcoming")&&!meetEdit)render()},()=>{});
  notesCol=db.collection("notes");
  db.collection("watch").onSnapshot(s=>{arrived.watch=true;watchCame(s)},watchFail);
  /* the watch page draws its notes box only when the notes are here, so it says when they failed */
  notesCol.onSnapshot(snap=>{weekCame("notes");notes=snap.docs.map(d=>{const x={id:d.id,...d.data()};const m=LEGACY[x.area];if(m)x.area=m[0];if(x.color&&!KC.some(c=>c[0]===x.color))x.color="";return kOne(x)});kSync();if(view==="watch"&&!kmId&&wvVideo()&&document.querySelector("#wv-root")){wvBox(wvVideo());return}if(keepTyping())pendingRender=true;else render()},()=>weekFail("notes"));
  projCol=db.collection("projects");
  projCol.onSnapshot(snap=>{
    projects=snap.docs.map(d=>{const x={id:d.id,...d.data()};const m=LEGACY[x.area];if(m)x.area=m[0];return x});
    render();
  },()=>{});
  sesCol=db.collection("focus");
  sesCol.onSnapshot(snap=>{weekCame("focus");sessions=snap.docs.map(d=>safeSession({id:d.id,...d.data()}));render()},()=>weekFail("focus"));
  setCol=db.collection("settings");
  setCol.onSnapshot(snap=>{const cc=snap.docs.find(x=>x.id==="calendar"),was=calCfg&&calCfg.url;calCfg=cc&&okScriptUrl(cc.data().url)?cc.data():null;if(calCfg&&calCfg.url!==was)calRetrySoon();const d=snap.docs.find(x=>x.id==="pomo");if(d){pset=safeNums(pset,d.data());render();if(pomo)paintPomo()}},()=>{});
  clientsCol=db.collection("clients");
  clientsCol.onSnapshot(snap=>{dlIn.clients=true;clients=snap.docs.map(d=>({id:d.id,...d.data()}));render()},()=>{});
  dealsCol=db.collection("deals");dealsCol.onSnapshot(snap=>{dlIn.deals=true;deals=snap.docs.map(d=>dealSafe({id:d.id,...d.data()}));if(view==="clients")render()},()=>{});
  dealEditsCol=db.collection("dealedits");dealEditsCol.onSnapshot(snap=>{dealEdits=snap.docs.map(d=>dealEditSafe({id:d.id,...d.data()}));if(view==="clients")render()},()=>{});
  dealPaysCol=db.collection("dealpays");dealPaysCol.onSnapshot(snap=>{dlIn.pays=true;dealPays=snap.docs.map(d=>dealPaySafe({id:d.id,...d.data()}));if(view==="clients")render()},()=>{});
  ctBoot();
})();
