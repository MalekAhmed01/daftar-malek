/* ===== storage on GitHub =====
   each collection is one JSON file in the private data repo: data/<collection>.json = {"<doc id>": {...}}.
   writes apply on screen at once, then go to GitHub in one commit per file (debounced);
   a conflict (someone else committed first) re-reads the file and replays our changes on top.
   unsent changes are kept in this browser and sent on the next open. */
const GH_CFG_KEY="gh-cfg", GH_PENDING_KEY="gh-pending", GH_CACHE_KEY="gh-cache";
const ghLoad=k=>{try{return JSON.parse(localStorage.getItem(k)||"null")}catch(_){return null}};
const ghSave=(k,v)=>{try{v==null?localStorage.removeItem(k):localStorage.setItem(k,JSON.stringify(v))}catch(_){}};
const b64enc=s=>{const b=new TextEncoder().encode(s);let bin="";for(let i=0;i<b.length;i+=0x8000)bin+=String.fromCharCode.apply(null,b.subarray(i,i+0x8000));return btoa(bin)};
const b64dec=s=>new TextDecoder().decode(Uint8Array.from(atob(String(s).replace(/\s/g,"")),c=>c.charCodeAt(0)));
const clone=o=>JSON.parse(JSON.stringify(o));
var ghScreen=false;
function setSync(state,text){const el=$("#sync");if(!el)return;clearTimeout(setSync._t);el.hidden=false;el.className="sync"+(state?" "+state:"");$("#sync-t").textContent=text;
  if(state==="err"&&text!==setSync._err&&matchMedia("(max-width:440px)").matches)try{toast(text)}catch(_){}setSync._err=state==="err"?text:"";
  if(!state)setSync._t=setTimeout(()=>{el.hidden=true},1800)}
class GitHubDB{
  constructor(cfg){this.cfg=cfg;this.files={};this.pending=ghLoad(GH_PENDING_KEY)||{};this.cache=ghLoad(GH_CACHE_KEY)||{};this.authBad=false;
    this.api=`https://api.github.com/repos/${cfg.repo}`;
    setInterval(()=>this.poll(),60000);
    document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="visible")this.poll()});
    addEventListener("beforeunload",e=>{if(this.busy()){e.preventDefault();e.returnValue=""}});}
  busy(){return Object.values(this.files).some(f=>f.inflight||f.timer)||Object.values(this.pending).some(a=>a&&a.length)}
  async req(path,opt={}){
    const r=await fetch(this.api+path,{cache:"no-store",...opt,headers:{"Accept":"application/vnd.github+json","Authorization":"Bearer "+this.cfg.token,"X-GitHub-Api-Version":"2022-11-28",...(opt.body?{"Content-Type":"application/json"}:{})}});
    if(r.status===401){this.authBad=true;setSync("err","المفتاح مش شغال");}
    return r;
  }
  file(name){if(!this.files[name]){const c=this.cache[name];
      this.files[name]={name,docs:c?c.docs:{},sha:c?c.sha:null,subs:[],loaded:!!c,inflight:false,timer:null,again:false,retry:0};
      if(c)setTimeout(()=>this.emit(name),0);
      this.fetch(name).then(()=>this.flushSoon(name,10)).catch(e=>this.fail(name,e));}
    return this.files[name]}
  async fetch(name){
    const f=this.files[name];const r=await this.req(`/contents/data/${name}.json?ref=${encodeURIComponent(this.cfg.branch||"main")}`);
    if(r.status===404){f.docs={};f.sha=null}
    else if(!r.ok)throw new Error("http "+r.status);
    else{const j=await r.json();let txt;
      if(j.content&&j.encoding==="base64")txt=b64dec(j.content);
      else{const b=await this.req(`/git/blobs/${j.sha}`);if(!b.ok)throw new Error("blob "+b.status);txt=b64dec((await b.json()).content)}
      f.docs=txt.trim()?JSON.parse(txt):{};f.sha=j.sha}
    this.replay(name);f.loaded=true;this.remember(name);this.emit(name);
    if(Object.values(this.files).every(x=>x.loaded)&&!this.busy())setSync("","اتحفظ");
  }
  replay(name){const f=this.files[name];for(const op of this.pending[name]||[])this.apply(f.docs,op)}
  apply(docs,op){if(op.t==="set")docs[op.id]=clone(op.d);else if(op.t==="update")docs[op.id]={...(docs[op.id]||{}),...clone(op.d)};else if(op.t==="delete")delete docs[op.id]}
  remember(name){const f=this.files[name];this.cache[name]={docs:f.docs,sha:f.sha};ghSave(GH_CACHE_KEY,this.cache)}
  fail(name,e){const f=this.files[name];setSync("err","مش متصل، هيحاول تاني");f.subs.forEach(s=>!f.loaded&&s.err&&s.err(e));
    clearTimeout(f.retryT);f.retryT=setTimeout(()=>this.fetch(name).then(()=>this.flushSoon(name,10)).catch(err=>this.fail(name,err)),15000)}
  emit(name){const f=this.files[name];if(!f.loaded&&!this.cache[name])return;
    for(const s of f.subs)this.deliver(f,s)}
  deliver(f,s){
    if(s.docId){const d=f.docs[s.docId];s.fn({id:s.docId,exists:!!d,data:()=>d?clone(d):undefined});return}
    let ids=Object.keys(f.docs);if(s.where){const [k,op,v]=s.where;ids=ids.filter(id=>{const x=f.docs[id][k];return op===">="?x>=v:op==="=="?x===v:op==="<="?x<=v:true})}
    s.fn({docs:ids.map(id=>({id,exists:true,data:()=>clone(f.docs[id])}))})}
  write(name,op){const f=this.file(name);(this.pending[name]=this.pending[name]||[]).push(op);ghSave(GH_PENDING_KEY,this.pending);
    this.apply(f.docs,op);this.remember(name);this.emit(name);this.flushSoon(name,700);return Promise.resolve()}
  flushSoon(name,ms){const f=this.files[name];if(!f||!(this.pending[name]||[]).length)return;clearTimeout(f.timer);f.timer=setTimeout(()=>{f.timer=null;this.flush(name)},ms);setSync("busy","بيحفظ…")}
  async flush(name){
    const f=this.files[name];if(!f.loaded||this.authBad)return;
    if(f.inflight){f.again=true;return}
    const ops=(this.pending[name]||[]).slice();if(!ops.length)return;
    f.inflight=true;setSync("busy","بيحفظ…");
    try{
      const body={message:`دفتر: ${name} (${ops.length} تعديل)`,content:b64enc(JSON.stringify(f.docs,null,1)+"\n"),branch:this.cfg.branch||"main"};
      if(f.sha)body.sha=f.sha;
      const r=await this.req(`/contents/data/${name}.json`,{method:"PUT",body:JSON.stringify(body)});
      if(r.status===409||r.status===422){await this.fetch(name);f.inflight=false;return this.flush(name)}
      if(!r.ok)throw new Error("http "+r.status);
      const j=await r.json();f.sha=j.content.sha;
      this.pending[name]=(this.pending[name]||[]).slice(ops.length);ghSave(GH_PENDING_KEY,this.pending);this.remember(name);
      f.retry=0;f.inflight=false;
      if(f.again||(this.pending[name]||[]).length){f.again=false;return this.flush(name)}
      if(!this.busy())setSync("","اتحفظ");
    }catch(e){f.inflight=false;if(this.authBad)return;f.retry=Math.min(f.retry+1,5);setSync("err","مش متصل، هيحاول تاني");
      clearTimeout(f.timer);f.timer=setTimeout(()=>{f.timer=null;this.flush(name)},2000*2**f.retry)}
  }
  async poll(){
    if(this.authBad||!Object.keys(this.files).length)return;
    try{const r=await this.req(`/contents/data?ref=${encodeURIComponent(this.cfg.branch||"main")}`);if(!r.ok)return;
      const list=await r.json();for(const it of list){const name=it.name.replace(/\.json$/,"");const f=this.files[name];
        if(f&&f.loaded&&f.sha!==it.sha&&!f.inflight&&!f.timer&&!(this.pending[name]||[]).length){await this.fetch(name)}}
      if(!this.busy())setSync("","اتحفظ");
    }catch(_){}
  }
  collection(name){const self=this;
    const sub=(fn,err,where)=>{const f=self.file(name);const s={fn,err,where};f.subs.push(s);if(f.loaded)self.deliver(f,s);return()=>{f.subs=f.subs.filter(x=>x!==s)}};
    return{doc:id=>({set:d=>self.write(name,{t:"set",id,d}),update:d=>self.write(name,{t:"update",id,d}),delete:()=>self.write(name,{t:"delete",id})}),
      onSnapshot:(fn,err)=>sub(fn,err),
      where:(k,op,v)=>({onSnapshot:(fn,err)=>sub(fn,err,[k,op,v])})}}
  doc(path){const [c,id]=path.split("/");const self=this;
    return{onSnapshot:(fn,err)=>{const f=self.file(c);const s={fn,err,docId:id};f.subs.push(s);if(f.loaded)self.deliver(f,s);return()=>{f.subs=f.subs.filter(x=>x!==s)}}}}
}
async function ghCheck(cfg){
  try{const r=await fetch(`https://api.github.com/repos/${cfg.repo}`,{cache:"no-store",headers:{"Accept":"application/vnd.github+json","Authorization":"Bearer "+cfg.token}});
    if(r.status===401)return"المفتاح غلط أو انتهى. اعمل مفتاح جديد.";
    if(r.status===404||r.status===403)return"مش لاقي الريبو، أو المفتاح مش مسموحله يدخل عليه. اتأكد من اسم الريبو، وإن المفتاح مختار عليه الريبو ده.";
    if(!r.ok)return"GitHub مردش ("+r.status+"). جرّب تاني.";
    const j=await r.json();if(j.permissions&&j.permissions.push===false)return"المفتاح بيقرا بس. لازم Contents يبقى Read and write.";
    return"";
  }catch(_){return"مفيش نت، أو GitHub مش بيرد. جرّب تاني."}
}
function ghConnectView(msg){
  const cfg=ghLoad(GH_CFG_KEY)||{};ghScreen=true;$("#tabs").hidden=!cfg.token;$("#foot").hidden=true;
  $("#chips").hidden=true;const tb=document.querySelector(".wrap>.bar");if(tb)tb.hidden=true;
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
  if(old.repo&&old.repo!==cfg.repo){ghSave(GH_CACHE_KEY,null);ghSave(GH_PENDING_KEY,null)}
  ghSave(GH_CFG_KEY,cfg);location.reload();
});
document.addEventListener("click",e=>{
  if(e.target.id==="gh-settings"||(e.target.closest&&e.target.closest("#sync.err"))){ghConnectView("");return}
  if(e.target.id==="gh-back"){location.reload();return}
  if(e.target.id==="gh-forget"){if(e.target.dataset.sure!=="1"){e.target.dataset.sure="1";e.target.textContent="متأكد؟ اضغط تاني";return}
    ghSave(GH_CFG_KEY,null);ghSave(GH_CACHE_KEY,null);ghSave(GH_PENDING_KEY,null);location.reload()}
});

(async()=>{
  if(window.claude?.use){db=await window.claude.use("db")}
  else{const cfg=ghLoad(GH_CFG_KEY);
    if(!cfg||!cfg.token){ghConnectView("");return}
    db=new GitHubDB(cfg);$("#foot").hidden=false;setSync("busy","بيحمّل…");}
  if(!db){loaded=true;$("#view").innerHTML=`<div class="empty">التسكات مش متاحة في العرض ده. افتح الصفحة من حسابك على claude.ai.</div>`;return}
  col=db.collection("tasks");
  col.onSnapshot(snap=>{
    tasks=snap.docs.map(d=>{const x=normArea({id:d.id,...d.data()});if(x.pri==="yellow")x.pri="blue";if(x.pri&&!PRI.some(p=>p[0]===x.pri))x.pri="blue";if(x.book&&typeof x.book==="object")x.book={...x.book,total:Math.max(0,parseInt(x.book.total,10)||0),page:Math.max(0,parseInt(x.book.page,10)||0)};return x});const first=!loaded;loaded=true;render();if(first&&pomo)paintPomo();
  },err=>{if(loaded)return;loaded=true;$("#view").innerHTML=`<div class="empty">مقدرتش أجيب التسكات. اتأكد إن النت شغال، أو دوس على الترس فوق ← «الاتصال بـ GitHub».</div>`});
  const keepTyping=()=>{const a=pkI||document.activeElement;return a&&(a.tagName==="INPUT"||a.tagName==="TEXTAREA")&&(view==="projects"||view==="notes"||view==="content")};
  routCol=db.collection("routine");
  routCol.where("d",">=",ymd(new Date(Date.now()-99*864e5))).onSnapshot(snap=>{
    routineDays={};snap.docs.forEach(d=>{routineDays[d.id]=d.data()});render();
  },()=>{});
  trashCol=db.collection("trash");const purged=new Set();
  trashCol.onSnapshot(snap=>{trash=snap.docs.map(d=>{const x=d.data();return {...x,oid:x.id,id:d.id}});
    trash.filter(x=>Date.now()-(x.deletedAt||0)>WEEK&&!purged.has(x.id)).forEach(x=>{purged.add(x.id);trashCol.doc(x.id).delete().catch(()=>{})});trash=trash.filter(x=>!purged.has(x.id));
    if(view==="settings")render()},()=>{});
  db.doc("config/areas").onSnapshot(d=>{areaCfg=d.exists?d.data():null;applyAreaCfg();if(view!=="settings"||!setDraft)render()},()=>{});
  jCol=db.collection("journal");
  jCol.onSnapshot(snap=>{const n={};snap.docs.forEach(d=>{n[d.id]=d.data()});
    Object.keys(journal).forEach(k=>{if(journal[k]&&n[k]&&(journal[k].at||0)>(n[k].at||0))n[k]=journal[k]});journal=n;
    if(view==="notes"&&notesMode==="journal"&&document.activeElement&&document.activeElement.id==="j-text")return;if(view==="notes"&&notesMode==="journal")render()},()=>{});
  libCol=db.collection("files");
  libCol.onSnapshot(snap=>{lib=snap.docs.map(d=>({id:d.id,...d.data()}));if(fOpen&&fOpen.src==="lib"){const m=lib.find(x=>x.id===fOpen.id);if(m&&m.sha!==fOpen.sha&&!fEdit){fOpen.sha=m.sha}}
    if(view==="notes"&&notesMode==="files"&&!fEdit&&!(document.activeElement&&document.activeElement.id==="f-q"))render()},()=>{});
  db.doc("config/eventlog").onSnapshot(d=>{evBoot(d)},()=>{});
  db.doc("config/money").onSnapshot(d=>{const x=d.exists?d.data():{};const on=!!x.on;const chv=x.charity==null?15:Math.max(0,Math.min(100,+x.charity||0)),chg=on!==mnyOn||chv!==mnyCfg.charity;mnyCfg={charity:chv};if(on!==mnyOn){mnyOn=on;if(!on&&view==="money")view="today"}if(chg&&!mnyBusy())render()},()=>{});
  db.collection("moneymonths").onSnapshot(s=>{let ch=false;s.docs.forEach(x=>{const dd=x.data(),c=mnyM[x.id];if(!c||(+dd.upd||0)>(+c.upd||0)){mnyM[x.id]=dd;ch=true}});if(ch&&view==="money"&&!mnyBusy())render()},()=>{});
  db.doc("config/countdowns").onSnapshot(d=>{cdnBoot(d)},()=>{});
  db.doc("config/habits").onSnapshot(d=>{const on=!!(d.exists&&d.data().on);if(on!==hbOn){hbOn=on;if(!on&&view==="habits")view="today";render()}},()=>{});
@@owner@@  db.doc("config/app").onSnapshot(newsBoot,()=>{});
  db.doc("config/app").onSnapshot(d=>{appName=d.exists?(d.data().name||""):"";applyAppName()},()=>{});
  db.doc("config/notelabels").onSnapshot(d=>{const l=d.exists&&d.data().list;kLabStore=Array.isArray(l)?l.filter(x=>typeof x==="string"&&x):[];if(view==="notes"&&$("#klab").hidden)render()},()=>{});
  db.doc("config/menu").onSnapshot(mnApply);db.doc("config/team").onSnapshot(d=>{const p=d.exists&&d.data().people;team=Array.isArray(p)?p.filter(x=>x&&x.id&&x.name):[];if(!(view==="team"&&document.activeElement&&document.activeElement.closest("form")))render()},()=>{});
  db.doc("config/goals").onSnapshot(d=>{const it=d.exists&&d.data().items;goals=Array.isArray(it)?it.filter(g=>g&&g.on):[];if(!(view==="settings"&&document.activeElement&&document.activeElement.closest("#goals-set")))render()},()=>{});
  db.doc("config/routine").onSnapshot(d=>{const items=d.exists&&d.data().items;if(Array.isArray(items)&&items.length){routineItems=items;render()}},()=>{});
  meetCol=db.collection("meetings");
  meetCol.onSnapshot(snap=>{meetings=snap.docs.map(d=>{const x={id:d.id,...d.data()};if(typeof x.date!=="string"||!/^\d{4}-\d\d-\d\d$/.test(x.date))x.date="";if(typeof x.time!=="string"||!/^\d\d:\d\d$/.test(x.time))x.time="";return x});meetAlerts();if(view==="today"&&!meetEdit)render()},()=>{});
  notesCol=db.collection("notes");
  notesCol.onSnapshot(snap=>{notes=snap.docs.map(d=>{const x={id:d.id,...d.data()};const m=LEGACY[x.area];if(m)x.area=m[0];if(x.color&&!KC.some(c=>c[0]===x.color))x.color="";return x});if(keepTyping())pendingRender=true;else render()},()=>{});
  projCol=db.collection("projects");
  projCol.onSnapshot(snap=>{
    const active=pkI||document.activeElement;const keep=active&&active.tagName==="INPUT"&&view==="projects";
    projects=snap.docs.map(d=>{const x={id:d.id,...d.data()};const m=LEGACY[x.area];if(m)x.area=m[0];return x});
    if(keep)pendingRender=true;else render();
  },()=>{});
  sesCol=db.collection("focus");
  sesCol.onSnapshot(snap=>{sessions=snap.docs.map(d=>({id:d.id,...d.data()}));render()},()=>{});
  setCol=db.collection("settings");
  setCol.onSnapshot(snap=>{const cc=snap.docs.find(x=>x.id==="calendar");calCfg=cc&&okScriptUrl(cc.data().url)?cc.data():null;const d=snap.docs.find(x=>x.id==="pomo");if(d){pset={...pset,...d.data()};render();if(pomo)paintPomo()}},()=>{});
  clientsCol=db.collection("clients");
  clientsCol.onSnapshot(snap=>{clients=snap.docs.map(d=>({id:d.id,...d.data()}));render()},()=>{});
  ctBoot();
})();
