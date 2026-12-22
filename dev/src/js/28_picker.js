
/* ===== date and time picker (22 Dec) =====
   On a computer the browser's grey popup is English, left to right and ignores the notebook's colours. This is ours, for every
   <input type=date|time> on the page without touching the field: the value is still written in the input, followed by the usual input and
   change events. The field shows its value in Arabic (data-pkv, drawn by app.css); reached with Tab, or typed in, it shows itself for typing.
   Where the main pointer is a finger nothing changes: the phone's own picker is better there. */
const PK_SEL="input[type=date],input[type=time]",PK_DOW=["س","ح","ن","ث","ر","خ","ج"];
const PK_KEEP=["dpick","ds-time","ev-time","qa-date-in","me-date","me-time"];   // empty means nothing in these, so no «امسح»
const PK_HID=["dpick","f-due"];   // these are never seen themselves, a button opens them
const pkFine=matchMedia("(pointer:fine)"),pkIs=e=>!!(e&&e.matches&&e.matches(PK_SEL));
let pkI=null,pkBad=false,pkShut=null,pkEl=null,pkFrom=null,pkView="d",pkDay="",pkTm="",pkTab=false;   // the open field, its popup, what had focus before, d/m/y or t, the day in focus, the time so far
                                   // pkBad: the typed minute is not one; pkShut: the field whose popup this very press has just closed
// the field someone is in: while the popup is open that is its field, though the focus itself is in the popup. For every «do not redraw while typing»
const focusEl=()=>pkI||document.activeElement;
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
function pkClock(){const [h,m]=pkTm?pkTm.split(":").map(Number):[-1,-1],b=(k,v,on,t,l)=>`<button type="button" data-${k}="${v}" aria-pressed="${on}" ${l?`aria-label="${l}"`:""}>${t}</button>`;
  return `<div class="pk-now">${pkTm?fmtTime(pkTm):"اختار الساعة"}</div>
    <div class="pk-two" role="group" aria-label="صباحًا أو مساءً">${b("pkap",0,h>=0&&h<12,"ص","صباحًا")}${b("pkap",1,h>=12,"م","مساءً")}</div>
    <div class="pk-l">الساعة</div><div class="pk-grid pk-four" role="group" aria-label="الساعة">${[12,1,2,3,4,5,6,7,8,9,10,11].map(x=>b("pkh",x,h>=0&&(h%12||12)===x,x)).join("")}</div>
    <div class="pk-l">الدقيقة</div><div class="pk-grid pk-four" role="group" aria-label="الدقيقة">${Array.from({length:12},(_,i)=>b("pkmi",i*5,m===i*5,String(i*5).padStart(2,"0"))).join("")}</div>
    <label class="pk-l pk-any">أو اكتب الدقيقة<input class="pk-mi" inputmode="numeric" maxlength="2" autocomplete="off" value="${m<0?"":String(m).padStart(2,"0")}"></label>`}
/* a screen reader hears a change only in an element that stays: the new month, the time so far */
const pkSay=t=>{const l=pkEl.lastChild;if(l.textContent!==t)l.textContent=t};
/* foc: what gets the focus after drawing */
function pkDraw(foc){
  pkBad=false;
  const time=pkView==="t",clear=pkI.value&&!PK_KEEP.includes(pkI.id)&&!pkI.dataset.setdayin,T=today();
  const nav=(n,t,l)=>`<button type="button" class="pk-nav" data-pknav="${n}" aria-label="${l}">${t}</button>`,what=pkView==="d"?["الشهر اللي قبله","الشهر اللي بعده"]:pkView==="m"?["السنة اللي قبلها","السنة اللي بعدها"]:["السنين اللي قبلها","السنين اللي بعدها"];
  const ttl=pkView==="d"?pkFmt(pkDay,{month:"long",year:"numeric"}):pkView==="m"?pkDay.slice(0,4):`${pkY0()} لـ ${pkY0()+11}`;
  pkEl.firstChild.innerHTML=(time?"":`<div class="pk-head">${nav(-1,"›",what[0])}<button type="button" class="pk-ttl" ${pkView==="y"?"disabled":""}>${esc(ttl)}</button>${nav(1,"‹",what[1])}</div>`)+
    (time?pkClock():pkView==="d"?pkDays():pkView==="m"?pkMonths():pkYears())+
    `<div class="pk-foot">${clear?'<button type="button" data-pkclear="1">امسح</button>':""}${time?'<button type="button" class="pk-main" data-pkok="1">تمام</button>':T<pkMin()||T>pkMax()?"":'<button type="button" class="pk-main" data-pktoday="1">النهارده</button>'}</div>`;
  pkSay(time?pkTm&&fmtTime(pkTm):ttl);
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
  if(i.type==="time"){pkView="t";pkTm=i.value.slice(0,5);pkDraw(pkTm?`[data-pkh="${+pkTm.slice(0,2)%12||12}"]`:"[data-pkh]")}
  else{pkView="d";pkDay=pkClamp(cdnValid(i.value)?i.value:today());pkDraw(pkFocusDay())}
  pkPlace();return true}
/* save: a time chosen so far is written; a day is written by pkSet as soon as it is chosen */
function pkClose(save){if(!pkEl)return;const i=pkLive(),v=pkView==="t"&&save&&!pkBad?pkTm:null;pkSet(i,v)}
function pkSet(i,v){const from=pkFrom&&pkFrom.isConnected?pkFrom:i,back=pkEl.contains(document.activeElement);
  pkEl.remove();pkEl=pkI=pkFrom=null;pkTab=false;if(back&&from)from.focus({preventScroll:true});
  if(!i||v===null||v===i.value)return;
  i.value=v;["input","change"].forEach(t=>i.dispatchEvent(new Event(t,{bubbles:true})))}
const pkPick=v=>pkSet(pkLive(),v);
function pkTime(h12,m,pm){pkTm=String(h12%12+(pm?12:0)).padStart(2,"0")+":"+String(m).padStart(2,"0")}
function pkClick(b){const d=b.dataset;
  if(d.pkd)return pkPick(d.pkd);
  if(d.pktoday)return pkPick(today());
  if(d.pkclear)return pkPick("");
  if(d.pkok)return pkBad?pkEl.querySelector(".pk-mi").focus():pkClose(true);
  if(b.classList.contains("pk-ttl")){pkView=pkView==="d"?"m":"y";return pkDraw("[aria-pressed=true]")}
  if(d.pknav){pkDay=pkClamp(pkMon(pkDay,d.pknav*(pkView==="d"?1:pkView==="m"?12:144)));return pkDraw(`[data-pknav="${d.pknav}"]`)}
  if(d.pkm){pkDay=pkClamp(pkMon(pkDay,d.pkm-+pkDay.slice(5,7)));pkView="d";return pkDraw(pkFocusDay())}
  if(d.pky){pkDay=pkClamp(pkMon(pkDay,(d.pky-+pkDay.slice(0,4))*12));pkView="m";return pkDraw("[aria-pressed=true]")}
  const [h,m]=pkTm?pkTm.split(":").map(Number):[-1,0];
  // no time yet: 8 to 11 are taken as morning, the rest as afternoon; one press on ص / م changes it
  if(d.pkh){pkTime(+d.pkh,m,h<0?!(d.pkh>=8&&d.pkh<=11):h>=12);return pkDraw(`[data-pkh="${d.pkh}"]`)}
  if(d.pkmi){pkTime(h<0?12:h,+d.pkmi,h<0||h>=12);return pkDraw(`[data-pkmi="${d.pkmi}"]`)}
  if(d.pkap){pkTime(h<0?12:h,m,d.pkap==="1");return pkDraw(`[data-pkap="${d.pkap}"]`)}}
function pkKey(e){const k=e.key,a=document.activeElement,go=f=>{e.preventDefault();f()};
  if(k==="Escape")return go(()=>pkClose(false));
  if(k==="Tab"){const l=[...pkEl.querySelectorAll("button:not(:disabled):not([tabindex='-1']),input")],n=l.indexOf(a)+(e.shiftKey?-1:1);return go(()=>l[(n+l.length)%l.length].focus())}
  if(a.matches(".pk-mi")){if(k==="Enter")go(()=>{if(!pkBad)pkClose(true)});return}
  // digits typed over the calendar go to the field, as they would without it
  if(pkView!=="t"&&/^[0-9]$/.test(k)&&!e.ctrlKey&&!e.metaKey&&!e.altKey){const i=pkLive();if(!i||PK_HID.includes(i.id))return;pkClose(false);i.focus();i.classList.add("pk-typing");return}
  const step={ArrowLeft:1,ArrowRight:-1,ArrowUp:-7,ArrowDown:7}[k];
  if(a.dataset.pkd){const to=step?pkAdd(pkDay,step):k==="PageUp"?pkMon(pkDay,-1):k==="PageDown"?pkMon(pkDay,1):k==="Home"?pkAdd(pkDay,-pkWk(pkDay)):k==="End"?pkAdd(pkDay,6-pkWk(pkDay)):"";
    if(to)go(()=>{pkDay=pkClamp(to);pkDraw(pkFocusDay())});return}
  const g=step&&a.closest(".pk-grid,.pk-two");if(!g)return;
  const l=[...g.children],n=l[l.indexOf(a)+(Math.abs(step)===1?step:Math.sign(step)*(g.matches(".pk-three")?3:g.matches(".pk-four")?4:1))];go(()=>{if(n&&!n.disabled)n.focus()})}
/* everything that happens inside the popup stays inside: a menu or a window under it would read a click or a key there as its own */
function pkEvent(e){
  if(!pkEl||!pkEl.contains(e.target))return false;e.stopPropagation();
  if(e.type==="click"){const b=e.target.closest("button");if(b&&!b.disabled)pkClick(b)}
  else if(e.type==="keydown")pkKey(e);
  else if(e.type==="input"){const t=e.target,v=t.value=t.value.replace(/[٠-٩]/g,c=>c.charCodeAt(0)-1632).replace(/\D/g,"");
    pkBad=+v>59;t.setAttribute("aria-invalid",pkBad);if(pkBad){pkEl.querySelector(".pk-now").textContent="الدقيقة من 0 لـ 59";pkSay("الدقيقة من 0 لـ 59")}
    else if(v||pkTm){const h=pkTm?+pkTm.slice(0,2):12;pkTime(h,+v,h>=12);pkEl.querySelector(".pk-now").textContent=fmtTime(pkTm);pkSay(fmtTime(pkTm));pkEl.querySelectorAll("[data-pkmi],[data-pkh],[data-pkap]").forEach(b=>{const d=b.dataset;b.setAttribute("aria-pressed",d.pkmi?+d.pkmi===+v:d.pkh?+d.pkh===(h%12||12):(d.pkap==="1")===(h>=12))})}}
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
addEventListener("scroll",e=>{if(pkEl&&!pkEl.contains(e.target))pkPlace()},true);addEventListener("resize",()=>{if(pkEl)pkPlace()});
const pkMode=()=>{document.documentElement.classList.toggle("pk-on",pkFine.matches);if(!pkFine.matches)pkClose(false)};
pkMode();pkFine.addEventListener("change",pkMode);
new MutationObserver(()=>{pkSync();if(pkEl&&!pkLive())pkClose(false)}).observe(document.body,{childList:true,subtree:true});pkSync();
