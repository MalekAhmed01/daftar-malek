# «يوميات» and «ملفات» inside the notes tab.
# - Journal: one page per day, saved in the data (collection `journal`, id = date {d,text,at}) so it works everywhere and Claude can read it;
#   if an Obsidian folder is connected it's also written as <folder>/<YYYY-MM-DD>.md. «ضيف ملخص اليوم» drops in the day's numbers.
# - Files: pick the Obsidian vault folder once (File System Access API, Chrome/Edge on the computer); list, search, read (Markdown preview),
#   edit and save .md files, make new ones. Elsewhere: open files read-only.

# keep the caret (and scroll) when something re-renders while typing
rep('''const keepVal=keepId?ae.value:"";''', '''const keepVal=keepId?ae.value:"";const kSel=keepId&&ae.tagName!=="SELECT"&&typeof ae.selectionStart==="number"?[ae.selectionStart,ae.selectionEnd,ae.scrollTop]:null;''')
rep('''if(el){el.value=keepVal;el.focus()}''', '''if(el){el.value=keepVal;el.focus();if(kSel)try{el.setSelectionRange(kSel[0],kSel[1]);el.scrollTop=kSel[2]}catch(_){}}''')

rep('''}else if(view==="notes"){v.innerHTML=notesView();''', '''}else if(view==="notes"){v.innerHTML=notesTabs()+(notesMode==="journal"?journalView():notesMode==="files"?filesView():notesView());if(notesMode==="journal")jAfter();''')

before_section(r"""// ---------- markdown → html (small, safe: everything is escaped first)
// 12 Dec (review 1.8): code spans and the tags of links / wikilinks are set aside (\0n\0) before the emphasis and #tag rules run,
// then put back. A page name or an address never holds a set-aside piece ([^\0]), so nothing set aside lands inside an attribute. Before, those rules also fired inside data-wl="…" and href="…" and the #tag rule put raw quotes in them.
function mdInline(s){const keep=[],put=h=>"\0"+(keep.push(h)-1)+"\0";
  return s.replace(/\0/g,"").replace(/`([^`]+)`/g,(m,a)=>put(`<code>${a}</code>`))
    .replace(/\[\[([^\]|\0]+)(?:\|([^\]]+))?\]\]/g,(m,a,b)=>put(`<a href="#" class="wl" data-wl="${a}">`)+(b||put(a))+put("</a>"))
    .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)\0]+)\)/g,(m,a,b)=>put(`<a href="${b}" target="_blank" rel="noopener">`)+a+put("</a>"))
    .replace(/\*\*([^*]+)\*\*/g,"<b>$1</b>").replace(/(^|[^*])\*([^*\s][^*]*)\*/g,"$1<i>$2</i>")
    .replace(/~~([^~]+)~~/g,"<s>$1</s>").replace(/==([^=]+)==/g,"<mark>$1</mark>")
    .replace(/(^|\s)#([\p{L}\p{N}_\-/]+)/gu,'$1<span class="md-tag" dir="ltr">#$2</span>')
    .replace(/\0(\d+)\0/g,(m,i)=>keep[i])}
function mdToHtml(text){let src=String(text||"").replace(/\r/g,"");
  if(src.startsWith("---\n")){const e=src.indexOf("\n---",4);if(e>0)src=src.slice(src.indexOf("\n",e+1)+1||src.length)}
  const L=esc(src).split("\n");let out=[],i=0;
  while(i<L.length){let l=L[i];
    if(/^```/.test(l)){const b=[];i++;while(i<L.length&&!/^```/.test(L[i]))b.push(L[i++]);i++;out.push(`<pre dir="ltr"><code>${b.join("\n")}</code></pre>`);continue}
    let m;
    if(m=l.match(/^(#{1,6})\s+(.*)$/)){const n=Math.min(4,m[1].length+1);out.push(`<h${n} dir="auto">${mdInline(m[2])}</h${n}>`);i++;continue}
    if(/^(-{3,}|\*{3,}|_{3,})\s*$/.test(l)){out.push("<hr>");i++;continue}
    if(/^&gt;\s?/.test(l)){const b=[];while(i<L.length&&/^&gt;\s?/.test(L[i]))b.push(mdInline(L[i++].replace(/^&gt;\s?/,"")));out.push(`<blockquote dir="auto">${b.join("<br>")}</blockquote>`);continue}
    if(/^\s*([-*+]|\d+[.)])\s+/.test(l)){const ord=/^\s*\d/.test(l);const b=[];
      while(i<L.length&&/^\s*([-*+]|\d+[.)])\s+/.test(L[i])){let t=L[i++].replace(/^\s*([-*+]|\d+[.)])\s+/,"");const ind=(L[i-1].match(/^\s*/)[0].length>=2)?' class="sub"':"";
        const tk=t.match(/^\[( |x|X)\]\s*(.*)$/);b.push(tk?`<li${ind} class="task-li${tk[1]===" "?"":" on"}"><span class="md-box"></span>${mdInline(tk[2])}</li>`:`<li${ind}>${mdInline(t)}</li>`)}
      out.push(`<${ord?"ol":"ul"} dir="auto">${b.join("")}</${ord?"ol":"ul"}>`);continue}
    if(!l.trim()){i++;continue}
    const b=[];while(i<L.length&&L[i].trim()&&!/^(#{1,6}\s|```|&gt;|\s*([-*+]|\d+[.)])\s+|(-{3,})\s*$)/.test(L[i]))b.push(mdInline(L[i++]));
    if(!b.length){b.push(mdInline(L[i++]))}
    out.push(`<p dir="auto">${b.join("<br>")}</p>`)}
  return out.join("")||`<p class="md-empty">الصفحة فاضية.</p>`}

// ---------- notes / journal / files are three places in the side list now
let notesMode="notes";try{notesMode=localStorage.getItem("notesMode")||"notes"}catch(_){}
function notesTabs(){return ""}

// ---------- journal: a page that looks like paper, the day's numbers beside it, the days you wrote on
let journal={}, jCol=null, jDay="", jSaveT=null, jState="", jFileSeen={};
const jFolder=()=>{try{return (localStorage.getItem("jFolder")||"يوميات").replace(/^\/+|\/+$/g,"")}catch(_){return "يوميات"}};
const J_MARK="<!-- دفتر: أرقام اليوم -->";
const jStrip=t=>{t=String(t||"");const i=t.indexOf(J_MARK);return i<0?t:t.slice(0,i).replace(/\s+$/,"")};
function jText(d){return jStrip((journal[d]&&journal[d].text)||"")}
const jWords=s=>(String(s).trim().match(/\S+/g)||[]).length;
const CHEV_R='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 5l7 7-7 7"/></svg>';
const CHEV_L='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>';
const J_PROMPTS=["إيه أحلى حاجة حصلت النهارده؟","اتعلمت إيه جديد؟","إيه اللي ضايقك؟","هتعمل إيه بكره؟"];
function dayData(d){const rd=(routineDays[d]||{}).done||{};
  const ss=sessions.filter(s=>s.date===d);const by={};ss.forEach(s=>{const a=AREA[LEGACY[s.area]?LEGACY[s.area][0]:s.area]||"تاني";by[a]=(by[a]||0)+(s.min||0)});
  return {routine:routineItems.map(i=>({t:i.t,on:!!rd[i.id]})),focus:sumMin(ss),by:Object.entries(by).sort((a,b)=>b[1]-a[1]),
    done:tasks.filter(t=>t.status==="done"&&t.doneDate===d&&!subsOf(t.id).length).sort((a,b)=>(a.doneAt||0)-(b.doneAt||0)),
    meets:meetings.filter(m=>m.date===d).sort((a,b)=>a.time<b.time?-1:1)}}
function daySummaryMd(d){const x=dayData(d),o=["## أرقام اليوم"];
  if(x.routine.length)o.push("- الروتين: "+x.routine.map(r=>r.t+(r.on?" ✓":"")).join("، "));
  if(x.focus)o.push(`- التركيز: ${fmtMin(x.focus)} (${x.by.map(([a,m])=>a+" "+fmtMin(m)).join("، ")})`);
  if(x.done.length){o.push(`- خلص ${x.done.length}:`);x.done.forEach(t=>o.push(`  - [x] ${t.title}${t.client?" ("+t.client+")":""}`))}
  if(x.meets.length)o.push("- ميتنجات: "+x.meets.map(m=>m.title+" "+m.time).join("، "));
  return o.join("\n")}
function dayCard(d){const x=dayData(d);const empty=!x.focus&&!x.done.length&&!x.meets.length&&!x.routine.some(r=>r.on);
  return `<section class="jcard"><h3>${d===today()?"النهارده بالأرقام":"اليوم ده بالأرقام"}</h3>
    ${x.routine.length?`<div class="jc-rt">${x.routine.map(r=>`<span class="${r.on?"on":""}">${r.on?"✓ ":""}${esc(r.t)}</span>`).join("")}</div>`:""}
    ${empty?`<p class="jc-empty">لسه مفيش حاجة متسجلة لليوم ده.</p>`:""}
    ${x.focus?`<div class="jc-row"><span>تركيز</span><b>${fmtMin(x.focus)}</b></div>${x.by.length>1?`<div class="jc-by">${x.by.map(([a,m])=>`${esc(a)} ${fmtMin(m)}`).join("، ")}</div>`:""}`:""}
    ${x.done.length?`<div class="jc-row"><span>خلص</span><b>${x.done.length}</b></div><ul class="jc-done">${x.done.slice(0,6).map(t=>`<li dir="auto">${esc(clip(t.title,46))}</li>`).join("")}${x.done.length>6?`<li class="more">و${x.done.length-6} كمان</li>`:""}</ul>`:""}
    ${x.meets.length?`<div class="jc-row"><span>ميتنجات</span><b>${x.meets.length}</b></div><ul class="jc-done">${x.meets.map(m=>`<li>${esc(m.title)} <small>${esc(fmtTime(m.time))}</small></li>`).join("")}</ul>`:""}</section>`}
function journalView(){if(!jDay)jDay=today();const d=jDay,t=today(),txt=jText(d);
  const prevD=ymd(new Date(new Date(d+"T12:00").getTime()-864e5)),nextD=ymd(new Date(new Date(d+"T12:00").getTime()+864e5));
  const written=Object.keys(journal).filter(k=>jText(k).trim()).sort().reverse();
  const rel=d===t?"النهارده":d===daysAgo(1)?"امبارح":"";
  return `<div class="jwrap"><article class="jpage">
    <div class="jp-head">
      <button type="button" class="jp-nav" data-jday="${prevD}" aria-label="اليوم اللي قبله" title="اليوم اللي قبله">${CHEV_R}</button>
      <div class="jp-t"><h2>${esc(fmtDay(d))}</h2><small>${rel?`<span>${rel}</span>`:""}<span id="j-words">${jWords(txt)?jWords(txt)+" كلمة":"صفحة فاضية"}</span><span id="j-state" aria-live="polite">${esc(jState)}</span></small></div>
      <button type="button" class="jp-nav" data-jday="${nextD}" aria-label="اليوم اللي بعده" title="اليوم اللي بعده" ${d>=t?"disabled":""}>${CHEV_L}</button>
    </div>
    ${d!==t?`<div class="jp-back"><button type="button" class="h-link" data-jday="${t}">ارجع للنهارده</button></div>`:""}
    <textarea id="j-text" class="ruled" dir="auto" placeholder="اكتب براحتك…" aria-label="يوميات ${esc(fmtDay(d))}">${esc(txt)}</textarea>
    ${txt.trim()?"":`<div class="jp-prompts" aria-label="لو مش عارف تبدأ">${J_PROMPTS.map(p=>`<button type="button" class="chip" data-jprompt="${esc(p)}">${esc(p)}</button>`).join("")}</div>`}
    <div class="jp-foot">${vault&&vaultOk?`بيتحفظ لوحده هنا، وكمان في Obsidian: <span dir="auto">${esc(jFolder())}/${d}.md</span>`:"بيتحفظ لوحده وانت بتكتب."}</div>
  </article>
  <aside class="jside">${dayCard(d)}
    <section class="jcard"><h3>الأيام اللي كتبت فيها</h3>${written.length?`<div class="jdays">${written.slice(0,40).map(k=>`<button type="button" class="jday ${k===d?"on":""}" data-jday="${k}" ${k===d?'aria-current="date"':""}><b>${k===t?"النهارده":esc(fmtDay(k).split("،")[0])}<small>${esc(fmtShort(k))}</small></b><span dir="auto">${esc(clip(jText(k).replace(/\s+/g," "),60))}</span></button>`).join("")}</div>`:`<p class="jc-empty">أول صفحة هتظهر هنا.</p>`}</section>
  </aside></div>`}
function jGrow(){const ta=$("#j-text");if(!ta)return;ta.style.height="auto";ta.style.height=Math.max(ta.scrollHeight+2,parseInt(getComputedStyle(ta).minHeight)||0)+"px"}
function jAfter(){requestAnimationFrame(jGrow);if(!(vault&&vaultOk))return;const d=jDay;if(jFileSeen[d])return;jFileSeen[d]=1;
  vaultRead(jFolder()+"/"+d+".md").then(r=>{if(!r)return;const ft=jStrip(r.text);const doc=journal[d];if(!doc||(r.mod>(doc.at||0)&&ft!==jStrip(doc.text))){journal[d]={d,text:ft,at:r.mod};
    const ta=$("#j-text");if(ta&&document.activeElement!==ta){ta.value=ft;jGrow()}else if(!ta)render()}}).catch(()=>{})}
function jPaint(){const w=$("#j-words"),ta=$("#j-text");if(w&&ta){const n=jWords(ta.value);w.textContent=n?n+" كلمة":"صفحة فاضية"}const s=$("#j-state");if(s)s.textContent=jState}
function jSaveSoon(){clearTimeout(jSaveT);jState="بيحفظ…";jPaint();jSaveT=setTimeout(jSave,700)}
async function jSave(){jSaveT=null;const d=jDay,ta=$("#j-text");if(!ta)return;const text=ta.value;journal[d]={d,text,at:Date.now()};
  try{await jCol.doc(d).set({d,text,at:journal[d].at});if(vault&&vaultOk&&text.trim())await vaultWrite(jFolder()+"/"+d+".md",text.replace(/\s+$/,"")+"\n\n"+J_MARK+"\n"+daySummaryMd(d)+"\n");jState="اتحفظ"}catch(_){jState="ماتحفظش، هيجرّب تاني"}
  jPaint()}
async function jGo(d){if(jSaveT){clearTimeout(jSaveT);await jSave()}jDay=d>today()?today():d;jState="";render();scrollTo(0,0)}
document.addEventListener("input",e=>{if(e.target.id==="j-text"){jGrow();jSaveSoon()}});
document.addEventListener("click",async e=>{
  const dd=e.target.closest("[data-jday]");if(dd&&!dd.disabled){jGo(dd.dataset.jday);return}
  const jp=e.target.closest("[data-jprompt]");if(jp){const ta=$("#j-text");if(!ta)return;ta.value=(ta.value.trim()?ta.value.replace(/\s+$/,"")+"\n\n":"")+jp.dataset.jprompt+"\n";ta.focus();ta.setSelectionRange(ta.value.length,ta.value.length);jGrow();jSaveSoon();
    const pr=document.querySelector(".jp-prompts");if(pr)pr.remove();return}});
document.addEventListener("keydown",e=>{if(e.target.id!=="j-text"||!(e.altKey))return;if(e.key==="ArrowRight"){e.preventDefault();jGo(ymd(new Date(new Date(jDay+"T12:00").getTime()-864e5)))}if(e.key==="ArrowLeft"&&jDay<today()){e.preventDefault();jGo(ymd(new Date(new Date(jDay+"T12:00").getTime()+864e5)))}});

// ---------- the Obsidian folder
const FS_OK=typeof window.showDirectoryPicker==="function";
let vault=null, vaultOk=false, vaultBooted=false, vFiles=[], vScanning=false, vQuery="", vOpen=null, vEdit=false, vDirty=false, vNew=false, roFiles=[];
const VKEY="vault:"+location.pathname;
function idb(){return new Promise((res,rej)=>{const r=indexedDB.open("daftar-fs",1);r.onupgradeneeded=()=>r.result.createObjectStore("h");r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)})}
async function idbGet(k){try{const d=await idb();return await new Promise(r=>{const q=d.transaction("h").objectStore("h").get(k);q.onsuccess=()=>r(q.result||null);q.onerror=()=>r(null)})}catch(_){return null}}
async function idbSet(k,v){try{const d=await idb();await new Promise(r=>{const t=d.transaction("h","readwrite");t.objectStore("h").put(v,k);t.oncomplete=r;t.onerror=r})}catch(_){}}
async function vaultBoot(){if(vaultBooted||!FS_OK)return;vaultBooted=true;const h=await idbGet(VKEY);if(!h)return;vault=h;
  try{vaultOk=(await h.queryPermission({mode:"readwrite"}))==="granted"}catch(_){vaultOk=false}
  if(vaultOk)vaultScan();else if(view==="notes")render()}
async function vaultPick(){try{const h=await window.showDirectoryPicker({id:"obsidian",mode:"readwrite"});vault=h;vaultOk=true;await idbSet(VKEY,h);jFileSeen={};vOpen=null;vaultScan()}catch(e){if(e&&e.name!=="AbortError")toast("مقدرتش أفتح الفولدر")}}
async function vaultAllow(){try{vaultOk=(await vault.requestPermission({mode:"readwrite"}))==="granted";if(vaultOk){jFileSeen={};vaultScan()}else toast("لازم توافق عشان الدفتر يقرا الفولدر")}catch(_){toast("مقدرتش أفتح الفولدر")}}
const MDX=/\.(md|markdown|txt)$/i;
async function vaultScan(){if(!vault)return;vScanning=true;if(view==="notes")render();const out=[];
  async function walk(dir,base,depth){if(depth>8||out.length>=3000)return;
    for await(const [name,h] of dir.entries()){if(name.startsWith(".")||name==="node_modules")continue;
      if(h.kind==="directory")await walk(h,base+name+"/",depth+1);else if(MDX.test(name)){out.push({path:base+name,name:name.replace(MDX,""),folder:base.replace(/\/$/,""),h,mod:0});if(out.length>=3000)return}}}
  try{await walk(vault,"",0);await Promise.all(out.map(async f=>{try{f.mod=(await f.h.getFile()).lastModified}catch(_){}}))}catch(_){toast("مقدرتش أقرا الفولدر كله")}
  vFiles=out.sort((a,b)=>b.mod-a.mod);vScanning=false;if(view==="notes")render()}
async function vaultHandle(path,create){let dir=vault;const parts=path.split("/").filter(Boolean);const name=parts.pop();
  for(const p of parts)dir=await dir.getDirectoryHandle(p,{create});return dir.getFileHandle(name,{create})}
async function vaultRead(path){if(!vault||!vaultOk)return null;try{const h=await vaultHandle(path,false);const f=await h.getFile();return {text:await f.text(),mod:f.lastModified}}catch(_){return null}}
async function vaultWrite(path,text){const h=await vaultHandle(path,true);const w=await h.createWritable();await w.write(text);await w.close();
  const f=vFiles.find(x=>x.path===path);const mod=Date.now();if(f)f.mod=mod;else vFiles.unshift({path,name:path.split("/").pop().replace(MDX,""),folder:path.split("/").slice(0,-1).join("/"),h,mod})}

// ---------- files: one library. Files you add (md, PDF, Word, images) are kept with the notebook's data
// (GitHub: files/<id>/<name> in the data repo; demo: this browser). The Obsidian folder is an optional second source.
let lib=[], libCol=null, fQuery="", fOpen=null, fEdit=false, fDirty=false, fBusy=0, fUrl="", fConfirm="";
const F_MAX=20*1024*1024;
const F_ACCEPT=".md,.markdown,.txt,.pdf,.docx,.png,.jpg,.jpeg,.webp,.gif";
const fType=n=>{const e=(String(n).split(".").pop()||"").toLowerCase();return /^(md|markdown)$/.test(e)?"md":e==="txt"?"txt":e==="pdf"?"pdf":e==="docx"?"docx":/^(png|jpe?g|webp|gif)$/.test(e)?"img":"other"};
const F_BADGE={md:["MD","t-md"],txt:["TXT","t-txt"],pdf:["PDF","t-pdf"],docx:["W","t-doc"],img:["صورة","t-img"],other:["ملف","t-oth"]};
const F_MIME={md:"text/markdown",txt:"text/plain",pdf:"application/pdf",docx:"application/vnd.openxmlformats-officedocument.wordprocessingml.document",img:"image/*",other:"application/octet-stream"};
const fSize=b=>b<1024?b+" بايت":b<1048576?Math.round(b/1024)+" ك.ب":(b/1048576).toFixed(1)+" م.ب";
const fBadge=t=>{const [l,c]=F_BADGE[t]||F_BADGE.other;return `<span class="fbadge ${c}" aria-hidden="true">${l}</span>`};
const isGH=()=>typeof GitHubDB!=="undefined"&&db instanceof GitHubDB;
const encPath=p=>p.split("/").map(encodeURIComponent).join("/");
const toB64=blob=>new Promise((res,rej)=>{const r=new FileReader();r.onload=()=>res(String(r.result).split(",")[1]||"");r.onerror=rej;r.readAsDataURL(blob)});
function b64Blob(b64,type){const s=atob(String(b64).replace(/\s/g,""));const a=new Uint8Array(s.length);for(let i=0;i<s.length;i++)a[i]=s.charCodeAt(i);return new Blob([a],{type})}
function idb2(){return new Promise((res,rej)=>{const r=indexedDB.open("daftar-blobs",1);r.onupgradeneeded=()=>r.result.createObjectStore("b");r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)})}
const bKey=p=>location.pathname+"|"+p;
async function idbB(mode,k,v){const d=await idb2();return new Promise((res,rej)=>{const t=d.transaction("b",mode==="get"?"readonly":"readwrite");const s=t.objectStore("b");
  const q=mode==="get"?s.get(k):mode==="put"?s.put(v,k):s.delete(k);q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error)})}
const blobCache=new Map();
async function blobPut(path,blob,sha){blobCache.set(path,blob);
  if(isGH()){const body={message:`دفتر: ملف ${path.split("/").pop()}`,content:await toB64(blob),branch:db.cfg.branch||"main"};if(sha)body.sha=sha;
    const r=await db.req(`/contents/${encPath(path)}`,{method:"PUT",body:JSON.stringify(body)});if(!r.ok)throw new Error("http "+r.status);return (await r.json()).content.sha}
  await idbB("put",bKey(path),blob);return ""}
async function blobGet(path,type){if(blobCache.has(path))return blobCache.get(path);let b;
  if(isGH()){const r=await db.req(`/contents/${encPath(path)}?ref=${encodeURIComponent(db.cfg.branch||"main")}`);if(!r.ok)throw new Error("http "+r.status);const j=await r.json();let c=j.content;
    if(!c||j.encoding!=="base64"){const x=await db.req(`/git/blobs/${j.sha}`);if(!x.ok)throw new Error("blob "+x.status);c=(await x.json()).content}b=b64Blob(c,type)}
  else{b=await idbB("get",bKey(path));if(!b)throw new Error("missing")}
  blobCache.set(path,b);return b}
async function blobDel(path,sha){blobCache.delete(path);
  if(isGH()){const r=await db.req(`/contents/${encPath(path)}`,{method:"DELETE",body:JSON.stringify({message:`دفتر: مسح ملف ${path.split("/").pop()}`,sha,branch:db.cfg.branch||"main"})});if(!r.ok&&r.status!==404)throw new Error("http "+r.status)}
  else await idbB("del",bKey(path))}
async function fAdd(list){const files=[...list];if(!files.length)return;
  for(const f of files){if(f.size>F_MAX){toast(`«${clip(f.name,30)}» أكبر من 20 ميجا`);continue}
    const id="f"+sid(),safe=f.name.replace(/[\\/:*?"<>|#%]+/g,"-").slice(-120)||"file",path=`files/${id}/${safe}`,t=fType(f.name);
    fBusy++;render();
    try{const sha=await blobPut(path,f.slice(0,f.size,f.type||F_MIME[t]),"");
      await libCol.doc(id).set({name:f.name,type:t,size:f.size,path,sha,at:Date.now()});toast(`اتضاف «${clip(f.name,30)}»`)}
    catch(_){toast(`«${clip(f.name,30)}» ماترفعش. جرّب تاني`)}
    fBusy--;render()}}
async function fOpenLib(id){const m=lib.find(x=>x.id===id);if(!m)return;fClose();fOpen={src:"lib",...m,loading:true};fEdit=false;fDirty=false;render();scrollTo(0,0);
  try{const b=await blobGet(m.path,F_MIME[m.type]);if(!fOpen||fOpen.id!==id)return;
    if(m.type==="md"||m.type==="txt")fOpen.text=await b.text();
    else if(m.type==="docx")fOpen.html=await docxHtml(b);
    else fOpen.url=fUrl=URL.createObjectURL(b);
    fOpen.loading=false}catch(_){if(fOpen)fOpen.err=true}
  render()}
async function fOpenVault(path){const f=vFiles.find(x=>x.path===path);if(!f)return;fClose();
  try{const file=await f.h.getFile();fOpen={src:"vault",path,name:f.name+".md",type:"md",text:await file.text(),mod:file.lastModified,at:file.lastModified,size:file.size};fEdit=false;fDirty=false;render();scrollTo(0,0)}catch(_){toast("مقدرتش أفتح الملف")}}
function fClose(){if(fUrl){URL.revokeObjectURL(fUrl);fUrl=""}fOpen=null;fEdit=false;fDirty=false;fConfirm=""}
let mammothP=null;
function docxHtml(blob){mammothP=mammothP||new Promise((res,rej)=>{if(window.mammoth)return res(window.mammoth);const s=document.createElement("script");s.src="https://cdn.jsdelivr.net/npm/mammoth@1.8.0/mammoth.browser.min.js";s.integrity="sha384-/cXAMbzovUIKbBERjPmR3SnPTh8siWr5lsvFYj1Uq4XP0yaJUZJmsh0YXyGv5P0y";s.crossOrigin="anonymous";s.onload=()=>res(window.mammoth);s.onerror=()=>{mammothP=null;rej(new Error("load"))};document.head.appendChild(s)});
  return mammothP.then(async m=>{const r=await m.convertToHtml({arrayBuffer:await blob.arrayBuffer()});const d=new DOMParser().parseFromString(r.value,"text/html");
    /* 12 Dec (review 1.9): an allowlist, not a blocklist. Kept: text elements, a[href=http(s)], img[src=data:image/…] (mammoth embeds pictures that way), colspan/rowspan.
       script/style/frames/svg/math go with their content; any other element (div, span, form, …) is replaced by what is inside it; every other attribute is removed. */
    const DX_OK=/^(p|h[1-6]|ul|ol|li|table|thead|tbody|tfoot|tr|td|th|b|strong|i|em|u|s|sup|sub|br|a|img)$/,DX_DROP=/^(script|style|iframe|object|embed|svg|math|template|noscript|title|select|textarea)$/;
    d.body.querySelectorAll("*").forEach(el=>{if(!el.isConnected)return;const t=el.localName;
      if(el.namespaceURI!=="http://www.w3.org/1999/xhtml"||DX_DROP.test(t)){el.remove();return}
      if(!DX_OK.test(t)){el.replaceWith(...el.childNodes);return}
      [...el.attributes].forEach(a=>{const n=a.name,v=a.value;
        if(!((t==="a"&&n==="href"&&/^https?:\/\//i.test(v))||(t==="img"&&(n==="alt"||(n==="src"&&/^data:image\//i.test(v))))||((t==="td"||t==="th")&&(n==="colspan"||n==="rowspan")&&/^\d+$/.test(v))))el.removeAttribute(n)});
      if(t==="img"&&!el.hasAttribute("src"))el.remove()});
    d.querySelectorAll("a").forEach(a=>{a.target="_blank";a.rel="noopener"});d.querySelectorAll("p,li,h1,h2,h3,h4,td").forEach(x=>x.setAttribute("dir","auto"));return d.body.innerHTML})}
async function fSave(){if(!fOpen||!fEdit)return;const ta=$("#fv-text");if(ta)fOpen.text=ta.value;
  try{if(fOpen.src==="vault"){await vaultWrite(fOpen.path,fOpen.text)}
    else{const b=new Blob([fOpen.text],{type:F_MIME[fOpen.type]});const sha=await blobPut(fOpen.path,b,fOpen.sha);fOpen.sha=sha;fOpen.size=b.size;await libCol.doc(fOpen.id).update({sha,size:b.size,at:Date.now()})}
    fDirty=false;fEdit=false;toast("اتحفظ");render()}catch(_){toast("ماتحفظش. جرّب تاني")}}
async function fDownload(){if(!fOpen)return;try{let b;if(fOpen.src==="vault")b=new Blob([fOpen.text],{type:"text/markdown"});else b=await blobGet(fOpen.path,F_MIME[fOpen.type]);
  const u=URL.createObjectURL(b);const a=document.createElement("a");a.href=u;a.download=fOpen.name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),4000)}catch(_){toast("مقدرتش أنزّله")}}
async function fDelete(id){const m=lib.find(x=>x.id===id);if(!m)return;try{await blobDel(m.path,m.sha);await libCol.doc(id).delete();if(fOpen&&fOpen.id===id)fClose();toast(`اتمسح «${clip(m.name,30)}»`);render()}catch(_){toast("ماتمسحش. جرّب تاني")}}
const fAgo=ms=>{if(!ms)return"";const d=ymd(new Date(ms));return d===today()?"النهارده":d===daysAgo(1)?"امبارح":fmtShort(d)};
function filesView(){if(fOpen)return readerView();
  const q=fQuery.trim().toLowerCase();const L=lib.filter(f=>!q||f.name.toLowerCase().includes(q)).sort((a,b)=>(b.at||0)-(a.at||0));
  const V=vault&&vaultOk?vFiles.filter(f=>!q||f.path.toLowerCase().includes(q)):[];
  const row=f=>`<div class="frow2"><button type="button" class="fr-main" data-fopen="${f.id}">${fBadge(f.type)}<span class="fr-t"><b dir="auto">${esc(f.name.replace(/\.[^.]+$/,""))}</b><small>${fSize(f.size||0)}، ${fAgo(f.at)}</small></span></button>
    <button type="button" class="mini row-more" data-fmenu="${f.id}" aria-haspopup="menu" aria-expanded="false" aria-label="حاجات تانية لـ ${esc(f.name)}"><svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><circle cx="5.5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="18.5" cy="12" r="1.7"/></svg></button></div>`;
  const groups={};V.forEach(f=>{(groups[f.folder||""]=groups[f.folder||""]||[]).push(f)});
  const vaultHtml=!FS_OK?"":!vault?`<div class="lib-obs"><div><b>عندك Obsidian؟</b><span>اربط الفولدر بتاعه، وملفاته هتظهر هنا تقراها وتعدّلها. واليوميات هتتحفظ فيه.</span></div><button type="button" class="btn" data-vpick="1">اربط الفولدر</button></div>`
    :!vaultOk?`<div class="lib-obs"><div><b dir="auto">${esc(vault.name)}</b><span>المتصفح محتاج موافقتك تاني عشان يفتح الفولدر.</span></div><button type="button" class="btn" data-vallow="1">افتح الفولدر</button></div>`
    :`<section class="section"><h2><span class="h-t">Obsidian<small class="h-date" dir="auto">${esc(vault.name)}</small></span><small>${V.length}</small></h2>
      ${vScanning?`<div class="empty">بيقرا الفولدر…</div>`:Object.keys(groups).sort().map(g=>{const k="vf:"+g,shut=folded.has(k);
        return `<div class="vgroup"><button type="button" class="fold vg-h" data-fold="${k}" aria-expanded="${!shut}">${ARR}<span dir="auto">${esc(g||"الفولدر الرئيسي")}</span><small>${groups[g].length}</small></button>
          ${shut?"":groups[g].slice(0,300).map(f=>`<button type="button" class="vrow" data-vopen="${esc(f.path)}"><span dir="auto">${esc(f.name)}</span><small>${fAgo(f.mod)}</small></button>`).join("")}</div>`}).join("")}
      <div class="lib-obs-foot"><label>فولدر اليوميات<input id="j-folder" value="${esc(jFolder())}" dir="auto" maxlength="60"></label><button type="button" class="h-link" data-vrescan="1">حدّث</button><button type="button" class="h-link" data-vpick="1">فولدر تاني</button></div></section>`;
  return `<div class="lib" id="lib">
    <div class="lib-bar"><label class="lib-search"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4-4"/></svg><input type="search" id="f-q" value="${esc(fQuery)}" placeholder="دوّر في الملفات" aria-label="دوّر في الملفات" dir="auto"></label>
      <label class="btn primary lib-add">+ ضيف ملف<input type="file" id="f-up" multiple accept="${F_ACCEPT}" hidden></label></div>
    ${fBusy?`<div class="lib-busy" role="status"><i></i>بيرفع ${fBusy===1?"الملف":fBusy+" ملفات"}…</div>`:""}
    ${L.length?`<section class="section"><h2><span class="h-t">ملفاتك</span><small>${L.length}</small></h2><div class="flist">${L.map(row).join("")}</div></section>`
      :q?`<div class="empty">مفيش ملف بالاسم ده.</div>`
      :`<label class="lib-empty" for="f-up2"><svg viewBox="0 0 48 48" width="44" height="44" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6h17l9 9v27H12z"/><path d="M28 6v10h10M24 23v12M18 29l6-6 6 6"/></svg>
          <b>ضيف أول ملف</b><span>اسحب ملف هنا أو دوس عشان تختار. md أو PDF أو Word أو صورة، لحد 20 ميجا.<br>بيتحفظ مع داتا الدفتر، فتلاقيه على أي جهاز.</span><input type="file" id="f-up2" multiple accept="${F_ACCEPT}" hidden></label>`}
    ${vaultHtml}
    <div class="lib-drop" id="lib-drop" hidden><span>سيب الملفات هنا</span></div></div>`}
function readerView(){const f=fOpen;const editable=(f.type==="md"||f.type==="txt")&&!f.loading&&!f.err;
  let body;
  if(f.loading)body=`<div class="empty">بيفتح الملف…</div>`;
  else if(f.err)body=`<div class="empty">مقدرتش أفتح الملف. اتأكد إنك متصل وجرّب تاني.</div>`;
  else if(fEdit)body=`<textarea id="fv-text" class="rd-edit" dir="auto" aria-label="محتوى الملف">${esc(f.text||"")}</textarea>`;
  else if(f.type==="md")body=`<div class="md rd-md">${mdToHtml(f.text)}</div>`;
  else if(f.type==="txt")body=`<div class="rd-txt" dir="auto">${esc(f.text||"")}</div>`;
  else if(f.type==="pdf")body=`<iframe class="rd-pdf" src="${f.url}" title="${esc(f.name)}"></iframe>`;
  else if(f.type==="docx")body=`<div class="md rd-md rd-doc">${f.html||""}</div><p class="rd-note">بيتعرض هنا للقراية. عشان تعدّله، نزّله وافتحه في Word.</p>`;
  else if(f.type==="img")body=`<div class="rd-img"><img src="${f.url}" alt="${esc(f.name)}"></div>`;
  else body=`<div class="empty">الملف ده مش بيتعرض هنا. نزّله وافتحه.</div>`;
  return `<article class="reader"><div class="rd-bar">
      <button type="button" class="mini rd-back" data-fback="1">${CHEV_R}<span>الملفات</span></button>
      <div class="rd-t">${fBadge(f.type)}<div><b dir="auto">${esc(f.name)}</b><small>${f.src==="vault"?"Obsidian، ":""}${fSize(f.size||0)}${f.at?"، "+fAgo(f.at):""}</small></div></div>
      <div class="rd-act">${editable?(fEdit?`<button type="button" class="mini" data-fcancel="1">إلغاء</button><button type="button" class="btn primary" data-fsave="1">احفظ</button>`:`<button type="button" class="btn" data-fedit="1">عدّل</button>`):""}
        <button type="button" class="mini" data-fdl="1">نزّله</button>${f.src==="lib"?`<button type="button" class="mini danger" data-fdel="${f.id}">${fConfirm===f.id?"متأكد؟ امسح":"امسح"}</button>`:""}</div>
    </div><div class="rd-body">${body}</div></article>`}
document.addEventListener("change",e=>{const t=e.target;
  if(t.id==="f-up"||t.id==="f-up2"){fAdd(t.files);t.value=""}
  if(t.id==="j-folder"){try{localStorage.setItem("jFolder",t.value.trim()||"يوميات")}catch(_){}jFileSeen={};toast("اتحفظ")}});
document.addEventListener("input",e=>{const t=e.target;
  if(t.id==="f-q"){fQuery=t.value;clearTimeout(window._fqT);window._fqT=setTimeout(render,120)}
  if(t.id==="fv-text"){fDirty=true;t.style.height="auto";t.style.height=Math.max(t.scrollHeight+2,320)+"px"}});
document.addEventListener("click",async e=>{if(view!=="notes"||notesMode!=="files")return;const b=e.target.closest("button,a");if(!b)return;
  if(b.dataset.fopen){fOpenLib(b.dataset.fopen);return}
  if(b.dataset.vopen){fOpenVault(b.dataset.vopen);return}
  if(b.dataset.fmenu){const id=b.dataset.fmenu;openMenu(b,`<button type="button" role="menuitem" data-fopen="${id}"><span>افتحه</span></button><button type="button" role="menuitem" data-fdlid="${id}"><span>نزّله</span></button><button type="button" role="menuitem" class="danger" data-fdelask="${id}"><span>امسحه</span></button>`,"الملف");return}
  if(b.dataset.fdlid){const m=lib.find(x=>x.id===b.dataset.fdlid);if(m){const keep=fOpen;fOpen={src:"lib",...m};await fDownload();fOpen=keep}return}
  if(b.dataset.fdelask){const m=lib.find(x=>x.id===b.dataset.fdelask);if(!m)return;fOpenLib(m.id).then(()=>{fConfirm=m.id;render()});return}
  if(b.dataset.fback){if(fDirty&&b.dataset.sure!=="1"){b.dataset.sure="1";b.querySelector("span").textContent="فيه تعديل مش محفوظ. ارجع برضه؟";return}fClose();render();return}
  if(b.dataset.fedit){fEdit=true;render();const t=$("#fv-text");if(t){t.focus();t.style.height=Math.max(t.scrollHeight+2,320)+"px"}return}
  if(b.dataset.fcancel){fEdit=false;fDirty=false;render();return}
  if(b.dataset.fsave){fSave();return}
  if(b.dataset.fdl){fDownload();return}
  if(b.dataset.fdel){if(fConfirm!==b.dataset.fdel){fConfirm=b.dataset.fdel;render();return}fDelete(b.dataset.fdel);return}
  if(b.dataset.vpick){vaultPick();return}
  if(b.dataset.vallow){vaultAllow();return}
  if(b.dataset.vrescan){vaultScan();return}
  if(b.dataset.wl!==undefined){e.preventDefault();const nm=b.dataset.wl.split("#")[0].trim().toLowerCase();const f=vFiles.find(x=>x.name.toLowerCase()===nm);if(f)fOpenVault(f.path);else toast("مش لاقي ملف بالاسم ده");return}});
let dragN=0;
document.addEventListener("dragenter",e=>{if(view!=="notes"||notesMode!=="files"||fOpen||!e.dataTransfer||![...e.dataTransfer.types].includes("Files"))return;dragN++;const d=$("#lib-drop");if(d)d.hidden=false});
document.addEventListener("dragleave",e=>{if(!dragN)return;dragN--;if(!dragN){const d=$("#lib-drop");if(d)d.hidden=true}});
document.addEventListener("dragover",e=>{if(view==="notes"&&notesMode==="files"&&e.dataTransfer&&[...e.dataTransfer.types].includes("Files"))e.preventDefault()});
document.addEventListener("drop",e=>{if(view!=="notes"||notesMode!=="files"||!e.dataTransfer||!e.dataTransfer.files.length)return;e.preventDefault();dragN=0;const d=$("#lib-drop");if(d)d.hidden=true;if(!fOpen)fAdd(e.dataTransfer.files)});
document.addEventListener("keydown",e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="s"&&fOpen&&fEdit&&view==="notes"){e.preventDefault();fSave()}});
window.addEventListener("beforeunload",e=>{if(fDirty){e.preventDefault();e.returnValue=""}});
if(notesMode==="files"||notesMode==="journal")setTimeout(vaultBoot,0);
""")

# data
rep('''  db.doc("config/app").onSnapshot(''', '''  jCol=db.collection("journal");
  jCol.onSnapshot(snap=>{const n={};snap.docs.forEach(d=>{n[d.id]=d.data()});
    Object.keys(journal).forEach(k=>{if(journal[k]&&n[k]&&(journal[k].at||0)>(n[k].at||0))n[k]=journal[k]});journal=n;
    if(view==="notes"&&notesMode==="journal"&&document.activeElement&&document.activeElement.id==="j-text")return;if(view==="notes"&&notesMode==="journal")render()},()=>{});
  libCol=db.collection("files");
  libCol.onSnapshot(snap=>{lib=snap.docs.map(d=>({id:d.id,...d.data()}));if(fOpen&&fOpen.src==="lib"){const m=lib.find(x=>x.id===fOpen.id);if(m&&m.sha!==fOpen.sha&&!fEdit){fOpen.sha=m.sha}}
    if(view==="notes"&&notesMode==="files"&&!fEdit&&!(document.activeElement&&document.activeElement.id==="f-q"))render()},()=>{});
  db.doc("config/app").onSnapshot(''')

css(r"""/* journal */
.jwrap{display:grid;grid-template-columns:minmax(0,1fr);gap:16px}
@media (min-width:1180px){.jwrap{grid-template-columns:minmax(0,1fr) 240px;align-items:start}.jside{position:sticky;top:14px}}
.jpage{background:var(--sheet);border:1px solid var(--line);border-radius:16px;padding:18px 0 14px;box-shadow:0 1px 0 var(--line)}
.jp-head{display:flex;align-items:center;gap:8px;padding:0 14px 6px}
.jp-t{flex:1;text-align:center;min-width:0}.jp-t h2{margin:0;padding:0;font-size:20px;font-weight:700}
.jp-t small{display:flex;justify-content:center;gap:10px;flex-wrap:wrap;color:var(--muted);font-size:13px;margin-top:2px}
.jp-t small span:empty{display:none}
.jp-nav{all:unset;cursor:pointer;width:40px;height:40px;display:grid;place-items:center;border-radius:50%;color:var(--muted)}
.jp-nav:hover{background:var(--paper);color:var(--ink)}.jp-nav:focus-visible{box-shadow:0 0 0 2px var(--accent)}.jp-nav[disabled]{background:var(--grid);color:var(--muted);cursor:not-allowed}
.jp-back{text-align:center;margin:-2px 0 6px}
#j-text.ruled{--lh:34px;--rule:color-mix(in srgb,var(--line) 70%,transparent);display:block;box-sizing:border-box;width:100%;min-height:calc(var(--lh)*12 + 12px);margin:0;border:0;border-radius:0;resize:none;overflow:hidden;
  font:inherit;font-size:17px;line-height:var(--lh);color:var(--ink);background-color:transparent;padding:6px 28px 6px;
  background-image:linear-gradient(to bottom,transparent calc(var(--lh) - 1px),var(--rule) calc(var(--lh) - 1px),var(--rule) var(--lh));background-size:100% var(--lh);background-position:0 6px;background-attachment:local;outline:none;box-shadow:none}
#j-text.ruled::placeholder{color:var(--muted)}
.jp-prompts{display:flex;flex-wrap:wrap;gap:8px;padding:8px 28px 4px}
.jp-prompts .chip{font-size:13.5px;padding:6px 12px}
.jp-foot{padding:10px 28px 0;font-size:13px;color:var(--muted)}
.jcard{background:var(--sheet);border:1px solid var(--line);border-radius:14px;padding:14px 14px 12px;margin-bottom:12px}
.jcard h3{margin:0 0 10px;font-size:14px;color:var(--muted);font-weight:600}
.jc-rt{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}.jc-rt span{font-size:13px;padding:3px 10px;border-radius:99px;background:var(--paper);color:var(--muted)}
.jc-rt span.on{background:color-mix(in srgb,var(--done) 14%,transparent);color:var(--done)}
.jc-row{display:flex;justify-content:space-between;align-items:baseline;font-size:14px;margin-top:6px}.jc-row b{font-size:16px}
.jc-by{font-size:13px;color:var(--muted)}
.jc-done{list-style:none;margin:6px 0 0;padding:0;display:flex;flex-direction:column;gap:4px;font-size:13.5px}
.jc-done li{position:relative;padding-inline-start:16px}.jc-done li::before{content:"";position:absolute;inset-inline-start:0;top:.55em;width:7px;height:7px;border-radius:50%;background:var(--done)}
.jc-done li.more::before{display:none}.jc-done li.more{color:var(--muted)}.jc-done small{color:var(--muted)}
.jc-empty{margin:0;font-size:13.5px;color:var(--muted)}
.jdays{display:flex;flex-direction:column;gap:2px;max-height:420px;overflow-y:auto;margin:0 -6px}
.jday{all:unset;box-sizing:border-box;cursor:pointer;display:flex;flex-direction:column;gap:2px;padding:8px 8px;border-radius:9px}
.jday:hover{background:var(--paper)}.jday:focus-visible{box-shadow:inset 0 0 0 2px var(--accent)}.jday.on{background:var(--accent-soft)}
.jday b{font-size:14px;display:flex;justify-content:space-between;gap:8px}.jday b small{font-weight:400;color:var(--muted);font-size:12.5px}
.jday span{font-size:13px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
@media (max-width:640px){#j-text.ruled{padding:6px 18px;font-size:16.5px}.jp-prompts,.jp-foot{padding-inline:18px}}
/* library */
.lib{position:relative;display:flex;flex-direction:column;gap:14px}
.lib-bar{display:flex;gap:10px;align-items:center}
.lib-search{flex:1;display:flex;align-items:center;gap:8px;background:var(--sheet);border:1px solid var(--line);border-radius:12px;padding:0 12px;color:var(--muted)}
.lib-search:focus-within{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft)}
.lib-search input{flex:1;min-width:0;border:0;background:none;font:inherit;font-size:15px;color:var(--ink);padding:11px 0;outline:none}
.lib-add{cursor:pointer;white-space:nowrap;height:44px;display:inline-flex;align-items:center;padding:0 18px}
.lib-busy{display:flex;align-items:center;gap:10px;font-size:14px;color:var(--accent)}
.lib-busy i{width:14px;height:14px;border:2px solid var(--accent-soft);border-top-color:var(--accent);border-radius:50%;animation:spin .8s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.flist{display:flex;flex-direction:column}
.frow2{display:flex;align-items:center;gap:4px;border-top:1px solid var(--line);padding:0 8px 0 0}
.frow2:first-child{border-top:0}
.fr-main{all:unset;box-sizing:border-box;cursor:pointer;flex:1;min-width:0;display:flex;align-items:center;gap:12px;padding:11px 8px 11px 0;border-radius:10px}
.fr-main:focus-visible{box-shadow:inset 0 0 0 2px var(--accent)}
.frow2:hover{background:color-mix(in srgb,var(--paper) 60%,var(--sheet))}
.fr-t{min-width:0;display:flex;flex-direction:column}.fr-t b{font-size:15px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.fr-t small{font-size:13px;color:var(--muted)}
.fbadge{flex:none;width:40px;height:46px;border-radius:7px;display:grid;place-items:end center;padding-bottom:6px;box-sizing:border-box;font-size:11px;font-weight:700;letter-spacing:.3px;color:#fff;position:relative}
.fbadge::before{content:"";position:absolute;top:0;inset-inline-start:0;border-style:solid;border-width:0 0 11px 11px;border-color:transparent transparent color-mix(in srgb,#fff 45%,transparent) transparent;border-start-end-radius:0}
.t-md{background:#5B5FC7}.t-txt{background:#6B7280}.t-pdf{background:#D9473B}.t-doc{background:#2B5DB8}.t-img{background:#1F8A70}.t-oth{background:#8A8F98}
.frow2 .row-more{border:0;background:none;color:var(--muted);height:36px;width:36px;border-radius:8px}
@media (hover:hover){.frow2 .row-more{opacity:0}.frow2:hover .row-more,.frow2:focus-within .row-more,.frow2 .row-more[aria-expanded="true"]{opacity:1}}
.lib-empty{cursor:pointer;display:flex;flex-direction:column;align-items:center;text-align:center;gap:8px;padding:44px 20px;border:2px dashed var(--line);border-radius:16px;background:var(--sheet);color:var(--muted);font-size:14.5px;line-height:1.8}
.lib-empty:hover,.lib-empty:focus-within{border-color:var(--accent);color:var(--accent)}
.lib-empty b{font-size:18px;color:var(--ink)}
.lib-obs{display:flex;align-items:center;gap:14px;justify-content:space-between;padding:14px 16px;border:1px solid var(--line);border-radius:14px;background:var(--sheet)}
.lib-obs div{display:flex;flex-direction:column;gap:2px;font-size:14px;color:var(--muted)}.lib-obs b{color:var(--ink);font-size:15px}
.vgroup{border-top:1px solid var(--line)}
.vg-h{width:100%;padding:10px 16px!important;font-size:14.5px;font-weight:600;text-align:start;display:flex;align-items:center;gap:6px}
.vg-h small{margin-inline-start:auto;color:var(--muted);font-weight:400}
.vrow{all:unset;box-sizing:border-box;cursor:pointer;display:flex;justify-content:space-between;gap:10px;width:100%;padding:8px 16px 8px 16px;padding-inline-start:40px;font-size:14.5px}
.vrow:hover{background:var(--paper)}.vrow:focus-visible{box-shadow:inset 0 0 0 2px var(--accent)}.vrow small{color:var(--muted);font-size:12.5px;white-space:nowrap}
.lib-obs-foot{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;padding:12px 16px;border-top:1px solid var(--line);font-size:13px;color:var(--muted)}
.lib-obs-foot label{display:flex;align-items:center;gap:8px}.lib-obs-foot input{font:inherit;font-size:13px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:5px 8px;width:9em}
.lib-drop{position:fixed;inset:0;z-index:70;display:grid;place-items:center;background:color-mix(in srgb,var(--accent) 16%,transparent);border:3px dashed var(--accent);pointer-events:none}
.lib-drop span{background:var(--sheet);color:var(--accent);font-size:18px;font-weight:600;padding:14px 24px;border-radius:12px}
/* reader */
.reader{background:var(--sheet);border:1px solid var(--line);border-radius:16px;overflow:hidden}
.rd-bar{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:10px 12px;border-bottom:1px solid var(--line)}
.rd-back{display:inline-flex!important;align-items:center;gap:2px;border:0!important;background:none!important}
.rd-t{flex:1;min-width:0;display:flex;align-items:center;gap:10px}.rd-t .fbadge{width:30px;height:36px;font-size:9.5px;padding-bottom:4px}
.rd-t div{min-width:0;display:flex;flex-direction:column}.rd-t b{font-size:16px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.rd-t small{font-size:13px;color:var(--muted)}
.rd-act{display:flex;gap:6px;align-items:center}
.rd-body{min-height:240px}
.rd-md{max-width:72ch;margin:0 auto;padding:20px 24px 28px;font-size:16px}
.rd-txt{white-space:pre-wrap;padding:20px 24px;font-size:15.5px;line-height:1.85;max-width:72ch;margin:0 auto}
.rd-pdf{display:block;width:100%;height:calc(100vh - 170px);min-height:420px;border:0;background:#525659}
.rd-img{padding:16px;display:grid;place-items:center}.rd-img img{max-width:100%;max-height:75vh;border-radius:8px}
.rd-doc table{border-collapse:collapse;margin:10px 0}.rd-doc td,.rd-doc th{border:1px solid var(--line);padding:4px 8px}
.rd-doc img{max-width:100%}
.rd-note{margin:0;padding:0 24px 18px;font-size:13px;color:var(--muted);max-width:72ch;margin-inline:auto}
.rd-edit{display:block;box-sizing:border-box;width:100%;min-height:320px;border:0;resize:none;overflow:hidden;font:inherit;font-size:15.5px;line-height:1.9;color:var(--ink);background:var(--sheet);padding:20px 24px;outline:none}
@media (max-width:640px){.lib-bar{flex-wrap:wrap}.lib-add{width:100%;justify-content:center}.rd-md,.rd-txt,.rd-edit{padding:16px}.rd-pdf{height:calc(100vh - 230px)}}
@media (prefers-reduced-motion:reduce){.lib-busy i{animation:none}}
/* markdown */
.md{line-height:1.85;overflow-wrap:anywhere}
.md h2,.md h3,.md h4,.md h5{margin:20px 0 8px;line-height:1.4;padding:0;font-size:18px}.md h2{font-size:21px}.md h4,.md h5{font-size:16px}
.md p{margin:0 0 12px}.md ul,.md ol{margin:0 0 12px;padding-inline-start:22px}.md li{margin:3px 0}.md li.sub{margin-inline-start:18px}
.md li.task-li{list-style:none;margin-inline-start:-20px;display:flex;gap:8px;align-items:baseline}.md-box{width:13px;height:13px;border:2px solid var(--muted);border-radius:4px;flex:none;transform:translateY(2px)}
.md li.task-li.on{color:var(--muted);text-decoration:line-through}.md li.task-li.on .md-box{background:var(--done);border-color:var(--done)}
.md blockquote{margin:0 0 12px;padding:4px 14px;border-inline-start:3px solid var(--line);color:var(--muted)}
.md code{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.88em;background:var(--paper);border:1px solid var(--line);border-radius:5px;padding:0 4px}
.md pre{background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:10px 12px;overflow-x:auto;text-align:left}.md pre code{border:0;padding:0;background:none}
.md hr{border:0;border-top:1px solid var(--line);margin:16px 0}.md mark{background:#F6E58D;color:#222;border-radius:3px;padding:0 2px}
.md a{color:var(--accent)}.md a.wl{text-decoration:none;border-bottom:1px dashed var(--accent)}.md-tag{color:var(--accent);font-size:.92em}.md-empty{color:var(--muted)}
.btn[disabled]{background:var(--grid);color:var(--muted);cursor:not-allowed}""")
