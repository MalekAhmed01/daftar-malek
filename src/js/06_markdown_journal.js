function mdInline(s){const keep=[],put=h=>"\0"+(keep.push(h)-1)+"\0";
  return s.replace(/\0/g,"").replace(/`([^`]+)`/g,(m,a)=>put(`<code>${a}</code>`))
    .replace(/\[\[([^\]|\0]+)(?:\|([^\]]+))?\]\]/g,(m,a,b)=>put(`<a href="#" class="wl" data-wl="${a}">`)+(b||a)+put("</a>"))
    .replace(/!\[[^\]]*\]\(file:(files\/pics\/[a-z0-9]+\.jpg)\)/g,(m,a)=>put(`<img class="md-pic" data-pic="${a}" alt="صورة">`))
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

// ---------- journal: a page that looks like paper, the day's numbers beside it, the days you wrote on
let journal={}, jCol=null, jDay="", jSaveT=null, jState="", jFileSeen={};
/* journal mirrors the store. The box can be ahead of it (typing not saved yet, a newer Obsidian file): jBase is the stored text
   the box was made from, so what another device wrote since then is merged into the box, not written over. */
let jBase="", jFile={}, jComposing=false;
/* 25 Dec: the day's Obsidian file is read right before it is written, and what is new in it is merged in: writing without looking lost lines that
   were only in the file. What is new is told by J_FILES (kept in this browser): the text each file had when it was last read or written here.
   with the file's time then: an older copy that a sync program brings back takes nothing out.
   jFileSeen: days whose file was looked at in this visit (a text: what the file had, when the box was filled from it). jWait: days saved here whose file could not be written yet (only the dates, also kept for the next visit).
   jMem: what could not be kept in this browser (no room), for this visit. */
const J_FILES="jfiles:"+AT, J_WAIT="jwait:"+AT;
let jMem={}, jWait=new Set(), jFileQ=Promise.resolve();try{jWait=new Set(JSON.parse(localStorage.getItem(J_WAIT)||"[]"))}catch(_){}
/* the list is shared by the open tabs: only this day is put in or taken out */
function jWaits(d,on){if(on)jWait.add(d);else jWait.delete(d);if(!vault)return;
  try{const l=new Set(JSON.parse(localStorage.getItem(J_WAIT)||"[]"));if(on)l.add(d);else l.delete(d);localStorage.setItem(J_WAIT,JSON.stringify([...l].slice(-60)))}catch(_){}}
/* another account or data repo in this browser: the folder, and what is remembered of its files, belong to the first one.
   Without this, the first words typed in the new notebook would replace the other one's text in the file */
async function jForget(){vault=null;vaultOk=false;jFileSeen={};jFile={};jMem={};jWait.clear();try{localStorage.removeItem(J_WAIT)}catch(_){}await idbSet(J_FILES,null);await idbSet(VKEY,null);await idbSet(V_OF,null)}
/* before a reload: a second at most, vaultBoot looks again whose folder it is */
const jForgetThen=f=>Promise.race([jForget(),new Promise(r=>setTimeout(r,1000))]).then(f,f);
const jPath=d=>jFolder()+"/"+d+".md";
const jFolder=()=>{try{return (localStorage.getItem("jFolder")||"يوميات").replace(/^\/+|\/+$/g,"")}catch(_){return "يوميات"}};
const J_MARK="<!-- دفتر: أرقام اليوم -->";
const J_HEAD="## أرقام اليوم", J_ONE=/^\s*[-*+] (الروتين(?=: )|التركيز(?=: \d)|ميتنجات(?=: .*\d\d:\d\d)|خلص(?= \d+:)):? ?(\d+)?/, J_SUB=/^\s+[-*+] \[.\] /;
/* the text without the numbers daySummaryMd wrote: the hidden line, the heading, each kind of line it writes once, and under «خلص N:» N tasks at
   most. Whatever else is there, after them or between them, is the user's and stays. Empty lines a formatter put between them are skipped.
   Without the hidden line it is ours only when such a line follows the heading. */
function jStrip(t){t=String(t||"");if(!t.includes(J_MARK)&&!t.includes(J_HEAD))return t;
  const L=t.split("\n"),out=[],skip=i=>{while(i<L.length&&!L[i].trim())i++;return i};let found=false;
  for(let i=0;i<L.length;i++){
    const mark=L[i].includes(J_MARK),at=mark?skip(i+1):i,head=(L[at]||"").trim()===J_HEAD,seen=new Set(),own=[];
    const kind=l=>{const m=J_ONE.exec(l);return m&&!seen.has(m[1])?m:null};
    let end=head?at+1:mark?i+1:i,left=0;
    if(head)for(let k=skip(end),m;k<L.length;k=skip(k+1)){
      if(m=kind(L[k])){seen.add(m[1]);left=m[1]==="خلص"?+m[2]||0:0}
      else if(left&&J_SUB.test(L[k]))left--;
      else{let n=k;while(n<L.length&&L[n].trim()&&!/^#|<!--/.test(L[n])&&!kind(L[n]))n++;   // the user's own, when one of ours follows right after
        if(n===k||!kind(L[n]||""))break;own.push(...L.slice(k,n));k=n-1;end=n;continue}
      end=k+1}
    if(!mark&&!seen.size){out.push(L[i]);continue}
    found=true;while(out.length&&!out[out.length-1].trim())out.pop();
    const rest=mark?L[i].replace(J_MARK,"").trim():"";if(rest)out.push(rest);out.push(...own);i=skip(end)-1}
  return found?out.join("\n").replace(/\s+$/,""):t}
const jStored=d=>jStrip((journal[d]&&journal[d].text)||"");
/* the day as it is shown: the stored text, plus a newer Obsidian file that is not saved yet (merged with what was stored since it was read) */
function jText(d){const f=jFile[d];return f?textMerge(f.was,f.text,jStored(d)):jStored(d)}
const jWords=s=>(String(s).trim().match(/\S+/g)||[]).length;
const CHEV_R='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 5l7 7-7 7"/></svg>';
const CHEV_L='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>';
const J_PROMPTS=["إيه أحلى حاجة حصلت النهارده؟","اتعلمت إيه جديد؟","إيه اللي ضايقك؟","هتعمل إيه بكره؟"];
function dayData(d){const rd=(routineDays[d]||{}).done||{};
  const ss=sessions.filter(s=>s.date===d);const by={};ss.forEach(s=>{const a=AREA[LEGACY[s.area]?LEGACY[s.area][0]:s.area]||(s.taskId?"تاني":NOTASK);by[a]=(by[a]||0)+(s.min||0)});
  return {routine:routineItems.map(i=>({t:i.t,on:!!rd[i.id]})),focus:sumMin(ss),by:Object.entries(by).sort((a,b)=>b[1]-a[1]),
    done:tasks.filter(t=>t.status==="done"&&t.doneDate===d&&!subsOf(t.id).length).sort((a,b)=>(a.doneAt||0)-(b.doneAt||0)),
    meets:meetings.filter(m=>m.date===d).sort((a,b)=>a.time<b.time?-1:1)}}
function daySummaryMd(d){const x=dayData(d),o=[J_HEAD],one=t=>String(t).replace(/\s+/g," ");   // each on one line: jStrip knows them by it
  if(x.routine.length)o.push("- الروتين: "+x.routine.map(r=>one(r.t)+(r.on?" ✓":"")).join("، "));
  if(x.focus)o.push(`- التركيز: ${fmtMin(x.focus)} (${x.by.map(([a,m])=>a+" "+fmtMin(m)).join("، ")})`);
  if(x.done.length){o.push(`- خلص ${x.done.length}:`);x.done.forEach(t=>o.push(`  - [x] ${one(t.title)}${t.client?" ("+one(t.client)+")":""}`))}
  if(x.meets.length)o.push("- ميتنجات: "+x.meets.map(m=>one(m.title)+" "+m.time).join("، "));
  return o.join("\n")}
function dayCard(d){const x=dayData(d);const empty=!x.focus&&!x.done.length&&!x.meets.length&&!x.routine.some(r=>r.on);
  return `<section class="jcard"><h3>${d===today()?"النهارده بالأرقام":"اليوم ده بالأرقام"}</h3>
    ${x.routine.length?`<div class="jc-rt">${x.routine.map(r=>`<span class="${r.on?"on":""}">${r.on?"✓ ":""}${esc(r.t)}</span>`).join("")}</div>`:""}
    ${empty?`<p class="jc-empty">لسه مفيش حاجة متسجلة لليوم ده.</p>`:""}
    ${x.focus?`<div class="jc-row"><span>تركيز</span><b>${fmtMin(x.focus)}</b></div>${x.by.length>1?`<div class="jc-by">${x.by.map(([a,m])=>`${esc(a)} ${fmtMin(m)}`).join("، ")}</div>`:""}`:""}
    ${x.done.length?`<div class="jc-row"><span>خلص</span><b>${x.done.length}</b></div><ul class="jc-done">${x.done.slice(0,6).map(t=>`<li dir="auto">${esc(clip(t.title,46))}</li>`).join("")}${x.done.length>6?`<li class="more">و${x.done.length-6} كمان</li>`:""}</ul>`:""}
    ${x.meets.length?`<div class="jc-row"><span>ميتنجات</span><b>${x.meets.length}</b></div><ul class="jc-done">${x.meets.map(m=>`<li>${esc(m.title)} <small>${esc(fmtTime(m.time))}</small></li>`).join("")}</ul>`:""}</section>`}
/* stored text changed under the box: merge it in, keeping the cursor on the line being written */
function jSync(){const ta=$("#j-text");if(!ta||jComposing)return;const now=jStored(ta.dataset.day);if(now===jBase)return;
  const old=ta.value,v=textMerge(jBase,old,now);jBase=now;if(v===old)return;
  boxTake(ta,v);jGrow()}
/* a merged text into the box of the journal or of the open note: the cursor stays on its line. Not in a box without the focus: Safari would give it one */
function boxTake(ta,v){
  const old=ta.value,a=jCaret(old,v,ta.selectionStart),b=jCaret(old,v,ta.selectionEnd);
  ta.value=v;if(focusEl()===ta)ta.setSelectionRange(a,b)}
/* where position n of the text «old» is in the text «v»: the same line, moved by what was added or removed above it */
function jCaret(old,v,n){
  const before=old.slice(0,n).split("\n"),L=v.split("\n");let line=before.length-1;const col=before[line].length;
  for(const [s,e,add] of lineHunks(old.split("\n"),L))if(e<=before.length-1)line+=add.length-(e-s);
  line=Math.max(0,Math.min(line,L.length-1));
  return L.slice(0,line).reduce((a,l)=>a+l.length+1,0)+Math.min(col,L[line].length)}
function journalView(){if(!jDay)jDay=today();const d=jDay,t=today();
  const live=$("#j-text"),txt=live&&live.dataset.day===d?live.value:(jBase=jStored(d),jText(d));jComposing=false;/* a new box: nothing is being composed in it */
  const prevD=ymd(new Date(new Date(d+"T12:00").getTime()-864e5)),nextD=ymd(new Date(new Date(d+"T12:00").getTime()+864e5));
  const written=[...new Set([...Object.keys(journal),...Object.keys(jFile)])].filter(k=>jText(k).trim()).sort().reverse();
  const rel=d===t?"النهارده":d===daysAgo(1)?"امبارح":"";
  return `<div class="jwrap"><article class="jpage">
    <div class="jp-head">
      <button type="button" class="jp-nav" data-jday="${prevD}" aria-label="اليوم اللي قبله" title="اليوم اللي قبله">${CHEV_R}</button>
      <div class="jp-t"><h2>${esc(fmtDay(d))}</h2><small>${rel?`<span>${rel}</span>`:""}<span id="j-words">${jWords(txt)?jWords(txt)+" كلمة":"صفحة فاضية"}</span><span id="j-state" aria-live="polite">${esc(jState)}</span></small></div>
      <button type="button" class="jp-nav" data-jday="${nextD}" aria-label="اليوم اللي بعده" title="اليوم اللي بعده" ${d>=t?"disabled":""}>${CHEV_L}</button>
    </div>
    ${d!==t?`<div class="jp-back"><button type="button" class="h-link" data-jday="${t}">ارجع للنهارده</button></div>`:""}
    <textarea id="j-text" data-day="${esc(d)}" class="ruled" dir="auto" placeholder="اكتب براحتك…" aria-label="يوميات ${esc(fmtDay(d))}">${esc(txt)}</textarea>
    ${txt.trim()?"":`<div class="jp-prompts" aria-label="لو مش عارف تبدأ">${J_PROMPTS.map(p=>`<button type="button" class="chip" data-jprompt="${esc(p)}">${esc(p)}</button>`).join("")}</div>`}
    <div class="jp-foot">${vault&&vaultOk?`بيتحفظ لوحده هنا، وكمان في Obsidian: <span dir="auto">${esc(jFolder())}/${d}.md</span>`:"بيتحفظ لوحده وانت بتكتب."}</div>
  </article>
  <aside class="jside">${dayCard(d)}
    <section class="jcard"><h3>الأيام اللي كتبت فيها</h3>${written.length?`<div class="jdays">${written.slice(0,40).map(k=>`<button type="button" class="jday ${k===d?"on":""}" data-jday="${esc(k)}" ${k===d?'aria-current="date"':""}><b>${k===t?"النهارده":esc(fmtDay(k).split("،")[0])}<small>${esc(fmtShort(k))}</small></b><span dir="auto">${esc(clip(kPreview(jText(k)).replace(/\s+/g," "),60))}</span></button>`).join("")}</div>`:`<p class="jc-empty">أول صفحة هتظهر هنا.</p>`}</section>
  </aside></div>`}
function jGrow(){const ta=$("#j-text");if(!ta||ta.md)return;ta.style.height="auto";ta.style.height=Math.max(ta.scrollHeight+2,parseInt(getComputedStyle(ta).minHeight)||0)+"px"}
function jAfter(){requestAnimationFrame(jGrow);const d=jDay;if(!jFileSeen[d])jFileSync(d).catch(()=>{});jFilesOut()}
const jFilesOut=()=>jWait.forEach(d=>{jFileSync(d).catch(()=>{})});
const jFileSync=d=>jFileQ=jFileQ.catch(()=>{}).then(()=>jFileTurn(d));   // one at a time
async function jFileTurn(d){if(!(vault&&vaultOk))return;
  if(jFileSeen[d]&&!jWait.has(d))return;   // looked at while this waited for its turn: a second look would take the text it put in the box for typing
  const seen=jFileSeen,path=jPath(d),r=await vaultRead(path,true),rec=(await idbGet(J_FILES))||{},f=db.files&&db.files.journal;
  const ft=r?jStrip(r.text.replace(/\r\n?/g,"\n")).trimEnd():"";
  const old=jMem[path]||rec[path],back=!!(r&&old&&old.m&&r.mod<old.m-2000&&ft!==old.t);   // an older copy of the file came back
  const had=typeof seen[d]==="string"?seen[d]:back||!old?undefined:old.t===undefined?old:old.t,now=jStored(d),write=jWait.has(d)&&!movedOn();   // after the move the file belongs to the new notebook
 
  if(seen!==jFileSeen)return;   // another folder was chosen meanwhile
  if(f&&!f.fresh)return;   // the journal has not answered in this visit: what is here may be an old copy, or only the new words
  seen[d]=1;
  const note=async(t,m)=>{if(seen!==jFileSeen)return;delete rec[path];rec[path]=jMem[path]={t,m};if(await idbSet(J_FILES,Object.fromEntries(Object.entries(rec).slice(-90))))delete jMem[path]};   // the last used ones
  let text=now,took=!!ft;
  if(ft&&ft!==now.trimEnd()){
    if(had!==undefined){if(ft!==had)text=textMerge(had,ft,now)}
    else if(write||!journal[d]||r.mod>(journal[d].at||0))text=textMerge(jCommon(ft,now),ft,now);   // each one's own lines are all kept
    else took=false}   // older than what is stored: not shown, and looked at again before it is written
  if(text!==now){
    const ta=$("#j-text"),box=ta&&ta.dataset.day===d?ta:null;
    if(!write&&!(box&&(focusEl()===box||box.value!==jBase))){   // only shown, saved with the next edit
      jFile[d]={text,was:now,file:ft};if(box){box.value=text;jBase=now;jGrow()}else if(!ta)render();return}
    delete jFile[d];await jPut(d,text,now);jSync();jPaint()}   // the box takes it in, the caret stays
  if(took&&!back)await note(ft,r.mod);
  const all=jStored(d).trimEnd();if(!write||!all)return;
  await note(all,await vaultWrite(path,all+"\n\n"+J_MARK+"\n"+daySummaryMd(d)+"\n"));
  if(jStored(d).trimEnd()===all)jWaits(d,false)}   // else it was saved again during the write, and its turn is next
/* the lines two texts have in common, in order */
function jCommon(a,b){const A=a.split("\n"),h=lineHunks(A,b.split("\n"));return A.filter((_,i)=>!h.some(([s,e])=>i>=s&&i<e)).join("\n")}
/* journal[d] too, so it holds until the store answers (it may not have loaded the file yet) */
async function jPut(d,text,was){const at=Date.now();journal[d]={...journal[d],d,text,at};
  await jCol.doc(d).patch({d,text,at},{text:{was}},{d,text:"",at})}
function jPaint(){const w=$("#j-words"),ta=$("#j-text");if(w&&ta){const n=jWords(ta.value);w.textContent=n?n+" كلمة":"صفحة فاضية"}const s=$("#j-state");if(s)s.textContent=jState}
function jSaveSoon(){clearTimeout(jSaveT);jState="بيحفظ…";jPaint();jSaveT=setTimeout(jSave,700)}
async function jSave(){jSaveT=null;const ta=$("#j-text");if(!ta)return;const d=ta.dataset.day;jSync();
  const text=ta.value,was=jBase;
  if(jFile[d])jFileSeen[d]=jFile[d].file;   // the box has what the file had
  jBase=text;delete jFile[d];   // the box is now made from «text»
  const say=t=>{if(jDay===d){jState=t;jPaint()}};
  try{await jPut(d,text,was)}catch(_){say(movedOn()?"لم يُحفظ":"ماتحفظش، هيجرّب تاني");return}
  jWaits(d,true);
  try{await jFileSync(d);say("اتحفظ")}
  catch(e){if(e&&e.name==="NotAllowedError"){vaultOk=false;say("اتحفظ هنا. اسمح بمجلد Obsidian من «الملفات»")}else say("اتحفظ هنا، وملف Obsidian لم يُكتب بعد")}}
document.addEventListener("compositionstart",e=>{if(e.target.id==="j-text")jComposing=true});
document.addEventListener("compositionend",e=>{if(e.target.id==="j-text"){jComposing=false;jSync();jPaint()}});
/* the text is in the store before the first wait of jSave; the file can follow while the other day is already open */
async function jGo(d){if(jSaveT){clearTimeout(jSaveT);jSave()}jDay=d>today()?today():d;jState="";render();scrollTo(0,0)}
document.addEventListener("input",e=>{if(e.target.id==="j-text"){jGrow();jSaveSoon()}});
document.addEventListener("click",async e=>{
  const dd=e.target.closest("[data-jday]");if(dd&&!dd.disabled){jGo(dd.dataset.jday);return}
  const jp=e.target.closest("[data-jprompt]");if(jp){const ta=$("#j-text");if(!ta)return;ta.value=(ta.value.trim()?ta.value.replace(/\s+$/,"")+"\n\n":"")+jp.dataset.jprompt+"\n";ta.focus();ta.setSelectionRange(ta.value.length,ta.value.length);mdShow(ta);jGrow();jSaveSoon();
    const pr=document.querySelector(".jp-prompts");if(pr)pr.remove();return}});
document.addEventListener("keydown",e=>{if(mdOf(e.target).id!=="j-text"||!(e.altKey))return;if(e.key==="ArrowRight"){e.preventDefault();jGo(ymd(new Date(new Date(jDay+"T12:00").getTime()-864e5)))}if(e.key==="ArrowLeft"&&jDay<today()){e.preventDefault();jGo(ymd(new Date(new Date(jDay+"T12:00").getTime()+864e5)))}});

// ---------- the Obsidian folder
const FS_OK=typeof window.showDirectoryPicker==="function";
let vault=null, vaultOk=false, vaultBooted=false, vFiles=[], vScanning=false, vQuery="", vOpen=null, vEdit=false, vDirty=false, vNew=false, roFiles=[];
const VKEY="vault:"+AT, V_OF="vaultof:"+AT;   // the folder, and whose notebook it was linked to (an account or a data repo)
const vOwner=()=>String(db.uid||(db.cfg&&db.cfg.repo)||"").toLowerCase();
function idb(){return new Promise((res,rej)=>{const r=indexedDB.open("daftar-fs",1);r.onupgradeneeded=()=>r.result.createObjectStore("h");r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)})}
async function idbGet(k){try{const d=await idb();return await new Promise(r=>{const q=d.transaction("h").objectStore("h").get(k);q.onsuccess=()=>r(q.result||null);q.onerror=()=>r(null)})}catch(_){return null}}
/* true when it is kept */
async function idbSet(k,v){try{const d=await idb();return await new Promise(r=>{const t=d.transaction("h","readwrite");t.objectStore("h").put(v,k);t.oncomplete=()=>r(true);t.onerror=t.onabort=()=>r(false)})}catch(_){return false}}
async function vaultBoot(){if(vaultBooted||!FS_OK)return;vaultBooted=true;const h=await idbGet(VKEY);if(!h)return;
  while(!db)await new Promise(r=>setTimeout(r,200));   // still on the sign-in screen
  const of=await idbGet(V_OF);if(of&&of!==vOwner()){await jForget();return}   // another notebook's folder
  if(!of)idbSet(V_OF,vOwner());vault=h;
  try{vaultOk=(await h.queryPermission({mode:"readwrite"}))==="granted"}catch(_){vaultOk=false}
  if(vaultOk)vaultScan();else if(view==="notes")render()}
async function vaultPick(){try{const h=await window.showDirectoryPicker({id:"obsidian",mode:"readwrite"});vault=h;vaultOk=true;await idbSet(VKEY,h);await idbSet(V_OF,vOwner());await idbSet(J_FILES,null);jFileSeen={};jFile={};jMem={};vOpen=null;vaultScan()}catch(e){if(e&&e.name!=="AbortError")toast("مقدرتش أفتح الفولدر")}}
async function vaultAllow(){try{vaultOk=(await vault.requestPermission({mode:"readwrite"}))==="granted";if(vaultOk){jFileSeen=Object.fromEntries(Object.entries(jFileSeen).filter(([,v])=>typeof v==="string"));vaultScan()}else toast("لازم توافق عشان الدفتر يقرا الفولدر")}catch(_){toast("مقدرتش أفتح الفولدر")}}
const MDX=/\.(md|markdown|txt)$/i;
async function vaultScan(){if(!vault)return;jFilesOut();vScanning=true;if(view==="notes")render();const out=[];
  async function walk(dir,base,depth){if(depth>8||out.length>=3000)return;
    for await(const [name,h] of dir.entries()){if(name.startsWith(".")||name==="node_modules")continue;
      if(h.kind==="directory")await walk(h,base+name+"/",depth+1);else if(MDX.test(name)){out.push({path:base+name,name:name.replace(MDX,""),folder:base.replace(/\/$/,""),h,mod:0});if(out.length>=3000)return}}}
  try{await walk(vault,"",0);await Promise.all(out.map(async f=>{try{f.mod=(await f.h.getFile()).lastModified}catch(_){}}))}catch(_){toast("مقدرتش أقرا الفولدر كله")}
  vFiles=out.sort((a,b)=>b.mod-a.mod);vScanning=false;if(view==="notes")render()}
async function vaultHandle(path,create){let dir=vault;const parts=path.split("/").filter(Boolean);const name=parts.pop();
  for(const p of parts)dir=await dir.getDirectoryHandle(p,{create});return dir.getFileHandle(name,{create})}
/* null: no such file. strict: any other failure is thrown, it does not mean the file is not there */
async function vaultRead(path,strict){if(!vault||!vaultOk)return null;try{const h=await vaultHandle(path,false);const f=await h.getFile();return {text:await f.text(),mod:f.lastModified}}catch(e){if(strict&&!/NotFound/.test(e.name+e.message))throw e;return null}}
/* gives back the file's own time: the clock of a network drive can be behind this one, and closing can take a while */
async function vaultWrite(path,text){const h=await vaultHandle(path,true);const w=await h.createWritable();await w.write(text);await w.close();
  const f=vFiles.find(x=>x.path===path);let mod=Date.now();try{mod=(await h.getFile()).lastModified}catch(_){}if(f)f.mod=mod;else vFiles.unshift({path,name:path.split("/").pop().replace(MDX,""),folder:path.split("/").slice(0,-1).join("/"),h,mod});return mod}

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
const bKey=p=>AT+"|"+p;
async function idbB(mode,k,v){const d=await idb2();return new Promise((res,rej)=>{const t=d.transaction("b",mode==="get"?"readonly":"readwrite");const s=t.objectStore("b");
  const q=mode==="get"?s.get(k):mode==="put"?s.put(v,k):s.delete(k);q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error)})}
const blobCache=new Map(),blobShas=new Map();   // the sha says which version of the file the kept copy is
async function blobPut(path,blob,sha){
  if(isGH()){const body={message:`دفتر: ملف ${path.split("/").pop()}`,content:await toB64(blob),branch:db.cfg.branch||"main"};if(sha)body.sha=sha;
    const r=await db.req(`/contents/${encPath(path)}`,{method:"PUT",body:JSON.stringify(body)});if(sha&&(r.status===409||r.status===422)){blobCache.delete(path);db.load("files");throw new Error("moved")}   // another device saved it since
    if(!r.ok)throw new Error("http "+r.status);const n=(await r.json()).content.sha;blobCache.set(path,blob);blobShas.set(path,n);return n}
  await idbB("put",bKey(path),blob);blobCache.set(path,blob);return ""}
async function blobGet(path,type,sha){if(blobCache.has(path)&&(!sha||blobShas.get(path)===sha))return blobCache.get(path);let b,at;
  if(isGH()){const r=await db.req(`/contents/${encPath(path)}?ref=${encodeURIComponent(db.cfg.branch||"main")}`);if(!r.ok)throw new Error("http "+r.status);const j=await r.json();at=j.sha;let c=j.content;
    if(!c||j.encoding!=="base64"){const x=await db.req(`/git/blobs/${j.sha}`);if(!x.ok)throw new Error("blob "+x.status);c=(await x.json()).content}b=b64Blob(c,type)}
  else{b=await idbB("get",bKey(path));if(!b)throw new Error("missing")}
  blobCache.set(path,b);blobShas.set(path,at);return b}   // the two together: with a second request in between, the old copy would pass for the new version
async function blobDel(path,sha){blobCache.delete(path);
  if(isGH()){const r=await db.req(`/contents/${encPath(path)}`,{method:"DELETE",body:JSON.stringify({message:`دفتر: مسح ملف ${path.split("/").pop()}`,sha,branch:db.cfg.branch||"main"})});if(!r.ok&&r.status!==404)throw new Error("http "+r.status)}
  else await idbB("del",bKey(path))}
/* a library file's place, how an edit is saved and how it is removed. An account (patch_beta.py) writes a name once, so it replaces these */
let fPath=(id,safe)=>`files/${id}/${safe}`;
let fWrite=async(f,b)=>{let sha;const mine=f.sent;f.sent=await b.text();
  try{sha=await blobPut(f.path,b,f.sha)}
  catch(e){if(e.message!=="moved")throw e;
    /* not always another device: GitHub also refuses a save that met another one of this page's (the sha is still ours), and a save whose answer was lost is there already */
    const now=await(await blobGet(f.path,b.type)).text(),at=blobShas.get(f.path);
    if(at!==f.sha&&now!==mine&&now!==f.sent)throw e;sha=await blobPut(f.path,b,at)}
  f.sha=sha;f.sent=undefined;f.seen=fVer(f);f.size=b.size;await libCol.doc(f.id).update({sha,size:b.size,at:Date.now()})};
let fRemove=async m=>{await blobDel(m.path,m.sha);await libCol.doc(m.id).delete()};
async function fAdd(list){const files=[...list];if(!files.length)return;
  for(const f of files){if(f.size>F_MAX){toast(`«${clip(f.name,30)}» أكبر من 20 ميجا`);continue}
    const id="f"+sid(),safe=f.name.replace(/[\\/:*?"<>|#%]+/g,"-").slice(-120)||"file",path=fPath(id,safe),t=fType(f.name);
    fBusy++;render();
    try{const sha=await blobPut(path,f.slice(0,f.size,f.type||F_MIME[t]),"");
      /* create: sent again after a lost answer, it must not put back a row that another device has changed since (the demo's store has only set) */
      const r=libCol.doc(id);await (r.create||r.set)({name:f.name,type:t,size:f.size,path,sha,at:Date.now()});toast(`اتضاف «${clip(f.name,30)}»`)}
    catch(_){toast(`«${clip(f.name,30)}» ماترفعش. جرّب تاني`)}
    fBusy--;render()}}
/* f is this opening, not only this file: closed and opened again, the answer of the first time must not fill the second one */
async function fOpenLib(id){const m=lib.find(x=>x.id===id);if(!m)return;fClose();const f=fOpen={src:"lib",...m,seen:fVer(m),loading:true};fEdit=false;fDirty=false;render();scrollTo(0,0);
  try{const b=await blobGet(m.path,F_MIME[m.type],m.sha);if(fOpen!==f)return;f.sha=blobShas.get(m.path)||m.sha;
    if(m.type==="md"||m.type==="txt")f.text=await b.text();
    else if(m.type==="docx")f.html=await docxHtml(b);
    else f.url=fUrl=URL.createObjectURL(b);
    f.loading=false}catch(_){f.loading=false;f.err=true}
  if(fOpen!==f)return;
  fdBack(f);
  render();fFollow()}   // the list may have changed while the file was on its way
async function fOpenVault(path){const f=vFiles.find(x=>x.path===path);if(!f)return;fClose();
  try{const file=await f.h.getFile();fOpen={src:"vault",path,name:f.name+".md",type:"md",text:await file.text(),mod:file.lastModified,at:file.lastModified,size:file.size};fEdit=false;fDirty=false;fdBack(fOpen);render();scrollTo(0,0)}catch(_){toast("مقدرتش أفتح الملف")}}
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
let fSaving=false,fGoing=0;   // fGoing: files being deleted
/* fOpen.text is the file as it is stored, fOpen.draft what is typed over it: only a save that worked makes the draft the text, so a redraw or
   another section loses nothing, and «إلغاء» shows what is really stored */
async function fSave(){if(!fOpen||!fEdit||fSaving)return;const f=fOpen,ta=$("#fv-text"),sent=ta?ta.value:fText(f);fSaving=true;
  try{if(f.stale)throw new Error("moved");
    if(f.src==="vault"){
      // changed in Obsidian since it was opened: the new text is shown by «إلغاء», and is not written over
      const now=await vaultRead(f.path,true);
      if(now&&now.text!==f.text&&now.text!==sent){f.base=f.base||fdVer(f);Object.assign(f,{text:now.text,mod:now.mod,at:now.mod,stale:true});throw new Error("moved")}
      f.mod=f.at=await vaultWrite(f.path,sent)}
    else await fWrite(f,new Blob([sent],{type:F_MIME[f.type]}));
    f.text=sent;delete f.base;toast("اتحفظ");
    if(fText(f)===sent)fdDrop(f);
    if(fOpen===f&&fText(f)===sent){delete f.draft;fDirty=false;fEdit=false;render()}}catch(e){toast(e&&e.message==="moved"?f.src==="vault"?"تم تعديل الملف من خارج الدفتر. انسخ تعديلك، ثم اضغط «إلغاء» لترى النص الجديد.":"تم تعديل الملف من جهاز آخر. انسخ تعديلك، ثم اضغط «إلغاء» لترى النص الجديد.":"ماتحفظش. جرّب تاني")}finally{fSaving=false;fFollow()}}
const fVer=m=>m.path+"|"+(m.sha||"");   // which version of a file this is: in GitHub its sha changes, in an account its path
const fText=f=>f.draft===undefined?f.text||"":f.draft;
/* the file that is open for reading was changed on another device: show the new text, so that an edit starts from it. While it is being edited
   nothing is touched here: a save made from the older text is refused, and says why */
async function fFollow(){const f=fOpen;if(!f||f.src!=="lib"||f.loading||fEdit||fSaving)return;   // a save on its way was made from this version: fSave comes back here when it ends
  const m=lib.find(x=>x.id===f.id),v=m&&fVer(m);if(m&&v===fVer(f))f.seen=v;if(!m||v===f.seen)return;   // seen: what the list said when this text was read. The file itself may be newer than that
  if(f.err){if(view==="notes"&&notesMode==="files")fOpenLib(f.id);return}   // it did not open because it had moved
  if(f.type!=="md"&&f.type!=="txt")return;
  try{const t=await(await blobGet(m.path,F_MIME[m.type],m.sha)).text();if(fOpen!==f||fEdit)return;Object.assign(f,m,{text:t,seen:v,sha:blobShas.get(m.path)||m.sha});if(view==="notes"&&notesMode==="files")render()}
  catch(_){clearTimeout(fFollow.t);fFollow.t=setTimeout(fFollow,20000);return}   // no answer: the list will not say it again
  fFollow()}   // and once more, if it changed again meanwhile
/* the box is as tall as its text (it has no scrollbar). The height is kept in f.h, so a redraw does not move the page. again: only when the text does not fit */
function fGrow(again){const t=$("#fv-text");if(!t||again&&t.scrollHeight<=t.clientHeight)return;t.style.height="auto";t.style.height=Math.max(t.scrollHeight+2,320)+"px";if(fOpen)fOpen.h=t.style.height}
async function fDownload(f=fOpen){if(!f)return;try{let b;if(f.src==="vault")b=new Blob([f.text],{type:"text/markdown"});else b=await blobGet(f.path,F_MIME[f.type],f.sha);
  const u=URL.createObjectURL(b);const a=document.createElement("a");a.href=u;a.download=f.name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),4000)}catch(_){toast("مقدرتش أنزّله")}}
async function fDelete(id){const m=lib.find(x=>x.id===id);if(!m)return;fGoing++;
  try{await fRemove(m);fdDrop({src:"lib",id});if(fOpen&&fOpen.id===id)fClose();toast(`اتمسح «${clip(m.name,30)}»`);render()}catch(_){toast("ماتمسحش. جرّب تاني")}finally{fGoing--}}
const fAgo=ms=>{if(!ms)return"";const d=ymd(new Date(ms));return d===today()?"النهارده":d===daysAgo(1)?"امبارح":fmtShort(d)};
function filesView(){if(fOpen)return readerView();
  const q=fQuery.trim().toLowerCase();const L=lib.filter(f=>!q||f.name.toLowerCase().includes(q)).sort((a,b)=>(b.at||0)-(a.at||0));
  const V=vault&&vaultOk?vFiles.filter(f=>!q||f.path.toLowerCase().includes(q)):[];
  const row=f=>`<div class="frow2"><button type="button" class="fr-main" data-fopen="${esc(f.id)}">${fBadge(f.type)}<span class="fr-t"><b dir="auto">${esc(f.name.replace(/\.[^.]+$/,""))}</b><small>${fSize(f.size||0)}، ${fAgo(f.at)}</small></span></button>
    <button type="button" class="mini row-more" data-fmenu="${esc(f.id)}" aria-haspopup="menu" aria-expanded="false" aria-label="حاجات تانية لـ ${esc(f.name)}"><svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><circle cx="5.5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="18.5" cy="12" r="1.7"/></svg></button></div>`;
  const groups={};V.forEach(f=>{(groups[f.folder||""]=groups[f.folder||""]||[]).push(f)});
  const vaultHtml=!FS_OK?"":!vault?`<div class="lib-obs"><div><b>عندك Obsidian؟</b><span>اربط الفولدر بتاعه، وملفاته هتظهر هنا تقراها وتعدّلها. واليوميات هتتحفظ فيه.</span></div><button type="button" class="btn" data-vpick="1">اربط الفولدر</button></div>`
    :!vaultOk?`<div class="lib-obs"><div><b dir="auto">${esc(vault.name)}</b><span>المتصفح محتاج موافقتك تاني عشان يفتح الفولدر.</span></div><button type="button" class="btn" data-vallow="1">افتح الفولدر</button></div>`
    :`<section class="section"><h2><span class="h-t">Obsidian<small class="h-date" dir="auto">${esc(vault.name)}</small></span><small>${V.length}</small></h2>
      ${vScanning?`<div class="empty">بيقرا الفولدر…</div>`:Object.keys(groups).sort().map(g=>{const k="vf:"+g,shut=folded.has(k);
        return `<div class="vgroup"><button type="button" class="fold vg-h" data-fold="${esc(k)}" aria-expanded="${!shut}">${ARR}<span dir="auto">${esc(g||"الفولدر الرئيسي")}</span><small>${groups[g].length}</small></button>
          ${shut?"":groups[g].slice(0,300).map(f=>`<button type="button" class="vrow" data-vopen="${esc(f.path)}"><span dir="auto">${esc(f.name)}</span><small>${fAgo(f.mod)}</small></button>`).join("")}</div>`}).join("")}
      <div class="lib-obs-foot"><label>فولدر اليوميات<input id="j-folder" value="${esc(jFolder())}" dir="auto" maxlength="60"></label><button type="button" class="h-link" data-vrescan="1">حدّث</button><button type="button" class="h-link" data-vpick="1">فولدر تاني</button></div></section>`;
  return `<div class="lib" id="lib">
    <div class="lib-bar"><label class="lib-search"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4-4"/></svg><input type="search" id="f-q" value="${esc(fQuery)}" placeholder="دوّر في الملفات" aria-label="دوّر في الملفات" dir="auto"></label>
      <label class="btn primary lib-add">+ ضيف ملف<input type="file" id="f-up" multiple accept="${F_ACCEPT}" hidden></label></div>
    ${fBusy?`<div class="lib-busy" role="status"><i></i>بيرفع ${fBusy===1?"الملف":fBusy+" ملفات"}…</div>`:""}
    ${L.length?`<section class="section"><h2><span class="h-t">ملفاتك</span><small>${L.length}</small></h2><div class="flist">${L.map(row).join("")}</div></section>`
      :q?`<div class="empty">مفيش ملف بالاسم ده.</div>`
      :`<label class="lib-empty" for="f-up2"><svg viewBox="0 0 48 48" width="44" height="44" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6h17l9 9v27H12z"/><path d="M28 6v10h10M24 23v12M18 29l6-6 6 6"/></svg>
          <b>ضيف أول ملف</b><span><span class="drag-hint">اسحب ملف هنا أو </span>دوس عشان تختار. md أو PDF أو Word أو صورة، لحد 20 ميجا.<br>بيتحفظ مع داتا الدفتر، فتلاقيه على أي جهاز.</span><input type="file" id="f-up2" multiple accept="${F_ACCEPT}" hidden></label>`}
    ${vaultHtml}
    <div class="lib-drop" id="lib-drop" hidden><span>سيب الملفات هنا</span></div></div>`}
function readerView(){const f=fOpen;const editable=(f.type==="md"||f.type==="txt")&&!f.loading&&!f.err;
  let body;
  if(f.loading)body=`<div class="empty">بيفتح الملف…</div>`;
  else if(f.err)body=`<div class="empty">مقدرتش أفتح الملف. اتأكد إنك متصل وجرّب تاني.</div>`;
  else if(fEdit)body=`<textarea id="fv-text" class="rd-edit" style="height:${esc(f.h||"320px")}" dir="auto" aria-label="محتوى الملف">${esc(fText(f))}</textarea>`;
  else if(f.type==="md")body=`<div class="md rd-md">${mdToHtml(f.text)}</div>`;
  else if(f.type==="txt")body=`<div class="rd-txt" dir="auto">${esc(f.text||"")}</div>`;
  /* no viewer in this browser: it would put a page of its own in the frame, which our policy refuses (scripts/csp.py) */
  else if(f.type==="pdf"&&navigator.pdfViewerEnabled===false)body=`<div class="empty">هذا المتصفح لا يعرض ملفات PDF هنا. نزّل الملف وافتحه.</div>`;
  else if(f.type==="pdf")body=`<iframe class="rd-pdf" src="${f.url}" title="${esc(f.name)}"></iframe>`;
  else if(f.type==="docx")body=`<div class="md rd-md rd-doc">${f.html||""}</div><p class="rd-note">بيتعرض هنا للقراية. عشان تعدّله، نزّله وافتحه في Word.</p>`;
  else if(f.type==="img")body=`<div class="rd-img"><img src="${f.url}" alt="${esc(f.name)}"></div>`;
  else body=`<div class="empty">الملف ده مش بيتعرض هنا. نزّله وافتحه.</div>`;
  return `<article class="reader"><div class="rd-bar">
      <button type="button" class="mini rd-back" data-fback="1">${CHEV_R}<span>الملفات</span></button>
      <div class="rd-t">${fBadge(f.type)}<div><b dir="auto">${esc(f.name)}</b><small>${f.src==="vault"?"Obsidian، ":""}${fSize(f.size||0)}${f.at?"، "+fAgo(f.at):""}</small></div></div>
      <div class="rd-act">${editable?(fEdit?`<button type="button" class="mini" data-fcancel="1">إلغاء</button><button type="button" class="btn primary" data-fsave="1">احفظ</button>`:`<button type="button" class="btn" data-fedit="1">عدّل</button>`):""}
        <button type="button" class="mini" data-fdl="1">نزّله</button>${f.src==="lib"?`<button type="button" class="mini danger" data-fdel="${esc(f.id)}">${fConfirm===f.id?"متأكد؟ امسح":"امسح"}</button>`:""}</div>
    </div><div class="rd-body">${body}</div></article>`}
document.addEventListener("change",e=>{const t=e.target;
  if(t.id==="f-up"||t.id==="f-up2"){fAdd(t.files);t.value=""}
  if(t.id==="j-folder"){try{localStorage.setItem("jFolder",t.value.trim()||"يوميات")}catch(_){}jFileSeen={};jFile={};toast("اتحفظ")}});
document.addEventListener("input",e=>{const t=e.target;
  if(t.id==="f-q"){fQuery=t.value;clearTimeout(window._fqT);window._fqT=setTimeout(render,120)}
  if(t.id==="fv-text"){fDirty=true;if(fOpen)fOpen.draft=t.value;fGrow()}});
document.addEventListener("click",async e=>{if(view!=="notes"||notesMode!=="files")return;const b=e.target.closest("button,a");if(!b)return;
  if(b.dataset.fopen){fOpenLib(b.dataset.fopen);return}
  if(b.dataset.vopen){fOpenVault(b.dataset.vopen);return}
  if(b.dataset.fmenu){const id=b.dataset.fmenu;openMenu(b,`<button type="button" role="menuitem" data-fopen="${esc(id)}"><span>افتحه</span></button><button type="button" role="menuitem" data-fdlid="${esc(id)}"><span>نزّله</span></button><button type="button" role="menuitem" class="danger" data-fdelask="${esc(id)}"><span>امسحه</span></button>`,"الملف");return}
  if(b.dataset.fdlid){const m=lib.find(x=>x.id===b.dataset.fdlid);if(m)fDownload(m);return}
  if(b.dataset.fdelask){const m=lib.find(x=>x.id===b.dataset.fdelask);if(!m)return;fOpenLib(m.id).then(()=>{fConfirm=m.id;render()});return}
  if(b.dataset.fback){if(fDirty&&b.dataset.sure!=="1"){b.dataset.sure="1";b.querySelector("span").textContent="فيه تعديل مش محفوظ. ارجع برضه؟";return}fdDrop(fOpen);fClose();render();return}
  if(b.dataset.fedit){fEdit=true;render();const t=$("#fv-text");if(t){t.focus();fGrow()}return}
  if(b.dataset.fcancel){fEdit=false;fDirty=false;if(fOpen){fdDrop(fOpen);delete fOpen.draft;delete fOpen.base;delete fOpen.stale}render();fFollow();return}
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
window.addEventListener("beforeunload",e=>{if(fDirty||fBusy||fSaving){e.preventDefault();e.returnValue=""}});
if(notesMode==="files"||notesMode==="journal")setTimeout(vaultBoot,0);

