
/* ===== date and time picker (22 Dec) =====
   On a computer the browser's grey popup is English, left to right and ignores the notebook's colours. This is ours, for every
   <input type=date|time> on the page without touching the field: the value is still written in the input, followed by the usual input and
   change events. The field shows its value in Arabic (data-pkv, drawn by app.css); reached with Tab, or typed in, it shows itself for typing.
   Where the main pointer is a finger nothing changes: the phone's own picker is better there. */
const PK_SEL="input[type=date],input[type=time]",PK_DOW=["س","ح","ن","ث","ر","خ","ج"];
const PK_KEEP=["dpick","ds-time","ev-time","qa-date-in","me-date","me-time"];   // empty means nothing in these, so no «امسح»
const PK_HID=["dpick","f-due"];   // these are never seen themselves, a button opens them
const pkFine=matchMedia("(pointer:fine)"),pkIs=e=>!!(e&&e.matches&&e.matches(PK_SEL));
let pkI=null,pkShut=null,pkEl=null,pkFrom=null,pkView="d",pkDay="",pkTm="",pkTouch=false,pkBuf="",pkBufT=0,pkTab=false;   // the open field, its popup, what had focus before, d/m/y or t, the day in focus, the time in the middle
                                   // pkTouch: the time was changed here; pkBuf: digits typed so far; pkShut: the field whose popup this very press has just closed
// the field someone is in: while the popup is open that is its field, though the focus itself is in the popup. For every «do not redraw while typing»
const focusEl=()=>pkI||mdOf(document.activeElement);   // the writing box counts as its textarea (47_md_editor.js)
const pkFmt=(d,o)=>new Date(cdnMs(d)).toLocaleDateString("ar-u-nu-latn",{timeZone:"UTC",...o});
const pkLong=d=>pkFmt(d,{day:"numeric",month:"long",year:"numeric"});
const pkAdd=(d,n)=>cdnDay(cdnMs(d)+n*864e5);
const pkWk=d=>(new Date(cdnMs(d)).getUTCDay()+1)%7;   // Saturday = 0
// the same day n months later; the 31st falls on the last day of a shorter month
function pkMon(d,n){const [y,m,dd]=d.split("-").map(Number),a=new Date(Date.UTC(y,m-1+n,1)),last=new Date(Date.UTC(y,m+n,0)).getUTCDate();return cdnDay(a.getTime()+(Math.min(dd,last)-1)*864e5)}
const pkMin=()=>cdnValid(pkI.min)?pkI.min:"1000-01-01",pkMax=()=>cdnValid(pkI.max)?pkI.max:"2999-12-31";
const pkClamp=d=>d<pkMin()?pkMin():d>pkMax()?pkMax():d;
function pkSync(){document.querySelectorAll(PK_SEL).forEach(i=>{
  const v=!i.value?(i.type==="date"?"اختار يوم":"اختار الساعة"):i.type==="time"?fmtTime(i.value):cdnValid(i.value)?pkLong(i.value):`راجع السنة (${+i.value.split("-")[0]})`;
  if(i.dataset.pkv!==v)i.dataset.pkv=v;i.classList.toggle("pk-empty",!i.value)})}
/* the field may have been drawn again while the popup was open */
function pkLive(){if(!pkI||pkI.isConnected)return pkI;const n=pkI.id&&document.getElementById(pkI.id);return pkIs(n)?(pkI=n):null}
function pkDays(){const first=pkDay.slice(0,8)+"01",s=pkAdd(first,-pkWk(first)),T=today(),m=pkDay.slice(0,7);
  return `<div class="pk-dow" aria-hidden="true">${PK_DOW.map(x=>`<span>${x}</span>`).join("")}</div><div class="pk-grid pk-days">${Array.from({length:42},(_,i)=>{const d=pkAdd(s,i);
    return `<button type="button" data-pkd="${d}" tabindex="${d===pkDay?0:-1}" class="${d.slice(0,7)===m?"":"pk-out"}" aria-pressed="${d===pkI.value}" ${d===T?'aria-current="date"':""} ${d<pkMin()||d>pkMax()?"disabled":""} aria-label="${esc(pkFmt(d,{weekday:"long",day:"numeric",month:"long",year:"numeric"}))}">${+d.slice(8)}</button>`}).join("")}</div>`}
function pkMonths(){const y=pkDay.slice(0,4);return `<div class="pk-grid pk-three">${Array.from({length:12},(_,i)=>{const m=y+"-"+String(i+1).padStart(2,"0");
  return `<button type="button" data-pkm="${i+1}" aria-pressed="${m===pkDay.slice(0,7)}" ${m<pkMin().slice(0,7)||m>pkMax().slice(0,7)?"disabled":""}>${esc(pkFmt(m+"-01",{month:"long"}))}</button>`}).join("")}</div>`}
const pkY0=()=>Math.floor(+pkDay.slice(0,4)/12)*12;
function pkYears(){return `<div class="pk-grid pk-three">${Array.from({length:12},(_,i)=>{const y=pkY0()+i;
  return `<button type="button" data-pky="${y}" aria-pressed="${y===+pkDay.slice(0,4)}" ${y<+pkMin().slice(0,4)||y>+pkMax().slice(0,4)?"disabled":""}>${y}</button>`}).join("")}</div>`}
/* the time (Malek, 22 Dec: a grid of every hour and minute was too much at once): three columns that turn, hour, minute and ص/م, and the line in the
   middle is the time. ص/م is never guessed or changed by the other two. A minute between the fives is typed. PK_H is the height of a line (app.css) */
const PK_H=36,PK_COL={h:"الساعة",m:"الدقيقة",p:"صباحًا أو مساءً"};
const pkVals=()=>{const [h,m]=pkTm.split(":").map(Number);return {h:h%12||12,m,p:h>=12?1:0}};
const pkOpts=k=>k==="h"?Array.from({length:12},(_,i)=>i+1):k==="p"?[0,1]:[...new Set([...Array.from({length:12},(_,i)=>i*5),pkVals().m])].sort((a,b)=>a-b);
const pkLines=k=>pkOpts(k).map(v=>`<div role="option" id="pk-${esc(k)}-${v}" data-v="${v}" ${k==="p"?`aria-label="${v?"مساءً":"صباحًا"}"`:""}>${k==="p"?(v?"م":"ص"):k==="m"?String(v).padStart(2,"0"):v}</div>`).join("");
const pkCol=k=>`<div class="pk-col" role="listbox" tabindex="0" data-pkc="${esc(k)}" aria-label="${PK_COL[k]}">${pkLines(k)}</div>`;
const pkClock=()=>`<div class="pk-wheel" dir="ltr">${pkCol("h")}<b aria-hidden="true">:</b>${pkCol("m")}${pkCol("p")}</div>`;
// marks what is chosen and brings it to the middle; not in the column that is being turned by hand
function pkTurn(by){const x=pkVals();pkEl.querySelectorAll(".pk-col").forEach(c=>{const k=c.dataset.pkc;
  if(k==="m"&&by!=="m"&&!c.querySelector(`[data-v="${x.m}"]`))c.innerHTML=pkLines("m");
  [...c.children].forEach((o,n)=>{const on=+o.dataset.v===x[k];o.setAttribute("aria-selected",on);if(on){c.setAttribute("aria-activedescendant",o.id);if(by!==k)c.scrollTop=n*PK_H}})})}
function pkPut(k,v,by){const x=pkVals();if(x[k]===v)return;x[k]=v;pkTouch=true;pkTm=String(x.h%12+x.p*12).padStart(2,"0")+":"+String(x.m).padStart(2,"0");pkTurn(by)}
// turned by hand: the line that stands in the middle
function pkRead(c){const o=c.children[Math.min(c.children.length-1,Math.round(c.scrollTop/PK_H))];if(o)pkPut(c.dataset.pkc,+o.dataset.v,c.dataset.pkc)}
function pkType(k,d){const now=Date.now(),b=now-pkBufT<1200?pkBuf+d:d,ok=t=>k==="h"?+t>=1&&+t<=12:t.length<3&&+t<60;pkBuf=ok(b)?b:d;pkBufT=now;if(ok(pkBuf))pkPut(k,+pkBuf)}
/* a screen reader hears a change only in an element that stays: the new month */
const pkSay=t=>{const l=pkEl.lastChild;if(l.textContent!==t)l.textContent=t};
/* the arrows are drawn: the letters ‹ › are mirrored in right-to-left text and pointed the wrong way. Before is on the right, after on the left */
const pkArr=n=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${n<0?"M9.5 6l6 6-6 6":"M14.5 6l-6 6 6 6"}"/></svg>`;
/* foc: what gets the focus after drawing; dir: -1 or 1 when an arrow was pressed, the new page comes in from that arrow's side */
function pkDraw(foc,dir){
  const time=pkView==="t",clear=pkI.value&&!PK_KEEP.includes(pkI.id)&&!pkI.dataset.setdayin,T=today();
  const nav=(n,l)=>`<button type="button" class="pk-nav" data-pknav="${n}" aria-label="${l}">${pkArr(n)}</button>`,what=pkView==="d"?["الشهر اللي قبله","الشهر اللي بعده"]:pkView==="m"?["السنة اللي قبلها","السنة اللي بعدها"]:["السنين اللي قبلها","السنين اللي بعدها"];
  const ttl=pkView==="d"?pkFmt(pkDay,{month:"long",year:"numeric"}):pkView==="m"?pkDay.slice(0,4):`${pkY0()} لـ ${pkY0()+11}`;
  pkEl.firstChild.innerHTML=(time?"":`<div class="pk-head">${nav(-1,what[0])}<button type="button" class="pk-ttl" ${pkView==="y"?"disabled":""}>${esc(ttl)}</button>${nav(1,what[1])}</div>`)+
    (time?pkClock():pkView==="d"?pkDays():pkView==="m"?pkMonths():pkYears())+
    `<div class="pk-foot">${clear?'<button type="button" data-pkclear="1">امسح</button>':""}${time?'<button type="button" class="pk-main" data-pkok="1">تمام</button>':T<pkMin()||T>pkMax()?"":'<button type="button" class="pk-main" data-pktoday="1">النهارده</button>'}</div>`;
  if(dir)pkEl.querySelector(".pk-grid").classList.add(dir<0?"pk-prev":"pk-next");
  if(time)pkTurn();else pkSay(ttl);
  const f=foc&&pkEl.querySelector(foc);if(f&&!f.disabled)f.focus({preventScroll:true});else if(!pkEl.contains(document.activeElement))(pkEl.querySelector("button:not(:disabled)")||pkEl).focus({preventScroll:true})}
function pkPlace(){const i=pkLive();if(!i){pkClose(false);return}
  const r=i.getBoundingClientRect(),w=pkEl.offsetWidth,h=pkEl.offsetHeight;let top=r.bottom+6;if(top+h>innerHeight-8)top=r.top-6-h;
  pkEl.style.left=Math.max(8,Math.min(r.right-w,innerWidth-8-w))+"px";pkEl.style.top=Math.max(8,Math.min(top,innerHeight-8-h))+"px"}
const pkFocusDay=()=>`[data-pkd="${pkDay}"]`;
/* false: not ours to open (a touch screen), the caller goes on with the browser's own */
function pkOpen(i){
  if(!pkFine.matches||!pkIs(i)||i.disabled||i.readOnly)return false;
  if(pkShut===i){pkShut=null;return true}   // pressing the button or the label again closes it
  if(pkEl)pkClose(true);
  const a=document.activeElement;pkFrom=a&&a!==document.body?a:i;pkI=i;
  pkEl=document.createElement("div");pkEl.id="pk";pkEl.dir="rtl";pkEl.tabIndex=-1;pkEl.setAttribute("role","dialog");pkEl.setAttribute("aria-modal","true");pkEl.innerHTML='<div></div><span class="pk-live" role="status"></span>';pkEl.setAttribute("aria-label",i.type==="time"?"اختار الساعة":"اختار يوم");
  document.body.appendChild(pkEl);
  if(i.type==="time"){pkView="t";pkTouch=false;pkBuf="";pkEl.className="pk-t";pkTm=i.value.slice(0,5)||String((new Date().getHours()+1)%24).padStart(2,"0")+":00";pkDraw('[data-pkc="h"]')}
  else{pkView="d";pkDay=pkClamp(cdnValid(i.value)?i.value:today());pkDraw(pkFocusDay())}
  pkPlace();return true}
/* save: a time changed here is written, one that only stood there is not (unless «تمام» or Enter took it); a day is written by pkSet as soon as it is chosen */
function pkClose(save,take){if(!pkEl)return;if(pkView==="t"&&save)pkEl.querySelectorAll(".pk-col").forEach(pkRead);pkSet(pkLive(),pkView==="t"&&save&&(take||pkTouch)?pkTm:null)}
function pkSet(i,v){const from=pkFrom&&pkFrom.isConnected?pkFrom:i,back=pkEl.contains(document.activeElement);
  pkEl.remove();pkEl=pkI=pkFrom=null;pkTab=false;if(back&&from)from.focus({preventScroll:true});
  if(!i||v===null||v===i.value)return;
  i.value=v;["input","change"].forEach(t=>i.dispatchEvent(new Event(t,{bubbles:true})))}
const pkPick=v=>pkSet(pkLive(),v);
function pkClick(b){const d=b.dataset;
  if(d.pkd)return pkPick(d.pkd);
  if(d.pktoday)return pkPick(today());
  if(d.pkclear)return pkPick("");
  if(d.pkok)return pkClose(true,true);
  if(b.classList.contains("pk-ttl")){pkView=pkView==="d"?"m":"y";return pkDraw("[aria-pressed=true]")}
  if(d.pknav){pkDay=pkClamp(pkMon(pkDay,d.pknav*(pkView==="d"?1:pkView==="m"?12:144)));return pkDraw(`[data-pknav="${d.pknav}"]`,+d.pknav)}
  if(d.pkm){pkDay=pkClamp(pkMon(pkDay,d.pkm-+pkDay.slice(5,7)));pkView="d";return pkDraw(pkFocusDay())}
  if(d.pky){pkDay=pkClamp(pkMon(pkDay,(d.pky-+pkDay.slice(0,4))*12));pkView="m";return pkDraw("[aria-pressed=true]")}}
function pkKey(e){const k=e.key,a=document.activeElement,go=f=>{e.preventDefault();f()};
  if(k==="Escape")return go(()=>pkClose(false));
  if(k==="Tab"){const l=[...pkEl.querySelectorAll("button:not(:disabled):not([tabindex='-1']),.pk-col")],n=l.indexOf(a)+(e.shiftKey?-1:1);return go(()=>l[(n+l.length)%l.length].focus())}
  if(a.matches(".pk-col")){const c=a.dataset.pkc,l=pkOpts(c),up={ArrowUp:-1,ArrowDown:1}[k],side={ArrowLeft:-1,ArrowRight:1}[k],n=l.indexOf(pkVals()[c]);
    if(k==="Enter")go(()=>pkClose(true,true));
    else if(up)go(()=>pkPut(c,c==="p"?(up>0?1:0):l[(n+up+l.length)%l.length]));
    else if(side)go(()=>{const cs=[...pkEl.querySelectorAll(".pk-col")],t=cs[cs.indexOf(a)+side];if(t)t.focus()});
    else if(c==="p"){if("صaA".includes(k))go(()=>pkPut("p",0));else if("مpP".includes(k))go(()=>pkPut("p",1))}
    else if(/^[0-9٠-٩]$/.test(k)&&!e.ctrlKey&&!e.metaKey&&!e.altKey)go(()=>pkType(c,k>"9"?String(k.charCodeAt(0)-1632):k));
    return}
  // digits typed over the calendar go to the field, as they would without it
  if(pkView!=="t"&&/^[0-9]$/.test(k)&&!e.ctrlKey&&!e.metaKey&&!e.altKey){const i=pkLive();if(!i||PK_HID.includes(i.id))return;pkClose(false);i.focus();i.classList.add("pk-typing");return}
  const step={ArrowLeft:1,ArrowRight:-1,ArrowUp:-7,ArrowDown:7}[k];
  if(a.dataset.pkd){const to=step?pkAdd(pkDay,step):k==="PageUp"?pkMon(pkDay,-1):k==="PageDown"?pkMon(pkDay,1):k==="Home"?pkAdd(pkDay,-pkWk(pkDay)):k==="End"?pkAdd(pkDay,6-pkWk(pkDay)):"";
    if(to)go(()=>{pkDay=pkClamp(to);pkDraw(pkFocusDay())});return}
  const g=step&&a.closest(".pk-grid");if(!g)return;
  const l=[...g.children],n=l[l.indexOf(a)+(Math.abs(step)===1?step:Math.sign(step)*3)];go(()=>{if(n&&!n.disabled)n.focus()})}
/* everything that happens inside the popup stays inside: a menu or a window under it would read a click or a key there as its own */
function pkEvent(e){
  if(!pkEl||!pkEl.contains(e.target))return false;e.stopPropagation();
  if(e.type==="click"){const b=e.target.closest("button");if(b&&!b.disabled)pkClick(b);const o=e.target.closest(".pk-col [data-v]");if(o)pkPut(o.parentNode.dataset.pkc,+o.dataset.v)}
  else if(e.type==="keydown")pkKey(e);
  return true}
["click","keydown","keyup","input","change","mousedown","mouseup","pointerup"].forEach(t=>addEventListener(t,pkEvent,true));
addEventListener("pointerdown",e=>{pkTab=false;pkShut=null;if(pkEvent(e)||!pkEl||e.target===pkI)return;pkShut=pkLive();pkClose(true)},true);
addEventListener("click",e=>{if(!pkIs(e.target)||!pkFine.matches)return;
  if(pkEl&&e.target===pkI){e.preventDefault();pkClose(true)}else if(pkOpen(e.target))e.preventDefault()},true);
addEventListener("keydown",e=>{pkTab=e.key==="Tab";pkShut=null;if(!pkIs(e.target)||pkEl)return;
  if(e.key===" "||e.key==="F4"||(e.altKey&&e.key==="ArrowDown")){if(pkOpen(e.target)){e.preventDefault();e.stopPropagation()}return}
  if(!["Tab","Escape","Enter","Shift","Alt","Control","Meta"].includes(e.key))e.target.classList.add("pk-typing")},true);
addEventListener("focusin",e=>{if(pkTab&&pkIs(e.target))e.target.classList.add("pk-typing")});
addEventListener("focusout",e=>{if(pkIs(e.target))e.target.classList.remove("pk-typing")});
["input","change"].forEach(t=>addEventListener(t,e=>{if(pkIs(e.target))pkSync()},true));
addEventListener("scroll",e=>{if(!pkEl)return;if(!pkEl.contains(e.target))pkPlace();else if(e.target.matches(".pk-col"))pkRead(e.target)},true);addEventListener("resize",()=>{if(pkEl)pkPlace()});
const pkMode=()=>{document.documentElement.classList.toggle("pk-on",pkFine.matches);if(!pkFine.matches)pkClose(false)};
pkMode();pkFine.addEventListener("change",pkMode);
new MutationObserver(()=>{pkSync();if(pkEl&&!pkLive())pkClose(false)}).observe(document.body,{childList:true,subtree:true});pkSync();
