let nFilter="",nNewLabels=[],kd=null,kFall=null,kNoClick=0;
const kOrd=n=>typeof n.order==="number"?n.order:-(n.createdAt||0);
// masonry: cards go round the columns in order, so the order reads row by row like Keep
function kLayout(g){const ids=g._ids||[];const cards={};g.querySelectorAll(".kcard").forEach(c=>cards[c.dataset.nid]=c);
  const w=g.clientWidth,n=kListView?1:w<600?2:Math.max(1,Math.floor((w+16)/256));g.textContent="";const cols=[...Array(n)].map(()=>{const c=document.createElement("div");c.className="kcol";g.appendChild(c);return c});
  ids.forEach((id,i)=>{if(cards[id])cols[i%n].appendChild(cards[id])})}
function kAfter(){document.querySelectorAll(".kgrid").forEach(g=>{g._ids=[...g.querySelectorAll(".kcard")].map(c=>c.dataset.nid);kLayout(g)});if(kFall)kSettle(document.querySelector(`.kcard[data-nid="${CSS.escape(kFall.id)}"]`));if(kmId)kSync()}
addEventListener("resize",()=>{if(view==="notes"&&notesMode==="notes"&&!kd)kAfter()});
function kPlace(x,y){const c=kd.card;c.style.transform="none";const r=c.getBoundingClientRect();c.style.transform=`translate(${x-kd.gx-r.left}px,${y-kd.gy-r.top}px)`}
// slide a card from where it was drawn to where it is now (first/last/invert/play)
function kSlide(c,from){const to=c.getBoundingClientRect(),dx=from.left-to.left,dy=from.top-to.top;
  if((Math.abs(dx)<1&&Math.abs(dy)<1)||!c.animate||matchMedia("(prefers-reduced-motion: reduce)").matches)return null;
  return c._fa=c.animate([{transform:`translate(${dx}px,${dy}px)`},{transform:"none"}],{duration:200,easing:"cubic-bezier(.2,.8,.2,1)"})}
function kRelayout(g,skip){const was=[...g.querySelectorAll(".kcard")].filter(c=>c!==skip).map(c=>[c,c.getBoundingClientRect()]);
  was.forEach(([c])=>c._fa&&c._fa.cancel());kLayout(g);was.forEach(([c,r])=>kSlide(c,r))}
// move the others once per card the pointer enters; a card still sliding doesn't count, so nothing bounces back
function kSwap(){const t=document.elementFromPoint(kd.x,kd.y);let o=t&&t.closest(".kcard");
  if(o&&(o===kd.card||o.closest(".kgrid")!==kd.grid))o=null;if(o&&o._fa&&o._fa.playState==="running")return;
  if(o===kd.over)return;kd.over=o;if(!o)return;const ids=kd.grid._ids,from=ids.indexOf(kd.id),to=ids.indexOf(o.dataset.nid);
  if(from<0||to<0)return;ids.splice(from,1);ids.splice(to,0,kd.id);kRelayout(kd.grid,kd.card);kPlace(kd.x,kd.y)}
// holding a card near the top or bottom edge scrolls the page
function kScroll(){if(!kd||!kd.on)return;const edge=70,y=kd.y,v=y<edge?y-edge:y>innerHeight-edge?y-(innerHeight-edge):0;
  if(v){const was=scrollY;scrollBy({top:Math.max(-18,Math.min(18,v/3)),behavior:"instant"});if(scrollY!==was){kPlace(kd.x,kd.y);kSwap()}}
  requestAnimationFrame(kScroll)}
function kStart(){kd.on=true;const r=kd.card.getBoundingClientRect();kd.gx=kd.x0-r.left;kd.gy=kd.y0-r.top;kd.start=[...kd.grid._ids];
  if(kd.card._fa)kd.card._fa.cancel();
  kd.card.classList.add("kdragging");document.body.classList.add("kdrag-on");try{navigator.vibrate&&navigator.vibrate(15)}catch(_){}kPlace(kd.x,kd.y);requestAnimationFrame(kScroll)}
// saving redraws the page at once, so the settling carries on on the new card
function kSettle(c){const f=kFall,done=f?performance.now()-f.t:200;if(!c||done>=200)return;const a=kSlide(c,f.from);if(!a)return;
  a.currentTime=done;c.classList.add("ksettle");a.onfinish=a.oncancel=()=>c.classList.remove("ksettle")}
function kEnd(save){const k=kd;kd=null;if(!k)return;clearTimeout(k.timer);if(!k.on)return;
  const at=k.card.getBoundingClientRect();k.card.classList.remove("kdragging");k.card.style.transform="";document.body.classList.remove("kdrag-on");kNoClick=Date.now();
  if(!save){k.grid._ids=k.start;kRelayout(k.grid,k.card)}
  kFall={id:k.id,from:at,t:performance.now()};kSettle(k.card);
  if(!save)return;
  const ids=k.grid._ids;if(ids.join()===k.start.join())return;
  const vals=ids.map(id=>kOrd(notes.find(n=>n.id===id)||{})).sort((a,b)=>a-b);
  for(let i=1;i<vals.length;i++)if(vals[i]<=vals[i-1])vals[i]=vals[i-1]+1;
  ids.forEach((id,i)=>{const n=notes.find(x=>x.id===id);if(n&&kOrd(n)!==vals[i]){n.order=vals[i];writeNote(id,{order:vals[i]})}})}
document.addEventListener("pointerdown",e=>{if(e.button!==0)return;const c=e.target.closest&&e.target.closest(".kcard[data-kdrag]");
  if(!c||e.target.closest("button,input,textarea,select,a,.lab-pick"))return;const g=c.closest(".kgrid");if(!g||!g._ids)return;
  kd={id:c.dataset.nid,card:c,grid:g,x0:e.clientX,y0:e.clientY,x:e.clientX,y:e.clientY,on:false,touch:e.pointerType!=="mouse",over:null};
  if(kd.touch)kd.timer=setTimeout(()=>{if(kd&&!kd.on)kStart()},280)});
document.addEventListener("pointermove",e=>{if(!kd)return;kd.x=e.clientX;kd.y=e.clientY;const far=Math.hypot(e.clientX-kd.x0,e.clientY-kd.y0);
  if(!kd.on){if(kd.touch){if(far>8){clearTimeout(kd.timer);kd=null}return}if(far<6)return;kStart()}
  e.preventDefault();kPlace(e.clientX,e.clientY);kSwap()},{passive:false});
document.addEventListener("pointerup",()=>kEnd(true));
document.addEventListener("pointercancel",()=>kEnd(false));
document.addEventListener("touchmove",e=>{if(kd&&kd.on)e.preventDefault()},{passive:false});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&kd&&kd.on){e.preventDefault();kEnd(false)}},true);
document.addEventListener("click",e=>{if(Date.now()-kNoClick<350&&e.target.closest(".kgrid")){e.stopPropagation();e.preventDefault()}},true);
document.addEventListener("click",async e=>{const p=e.target.closest("[data-npin]");if(!p)return;const n=notes.find(x=>x.id===p.dataset.npin);if(!n)return;
  await writeNote(n.id,{pinned:!n.pinned});toast(n.pinned?"اتشال التثبيت":"اتثبتت فوق")});
try{nFilter=localStorage.getItem("noteLabel")||""}catch(_){}
const nLabelsOf=n=>Array.isArray(n.labels)?n.labels.filter(Boolean):[];
function allLabels(){const c={};notes.forEach(n=>nLabelsOf(n).forEach(l=>c[l]=(c[l]||0)+1));kLabStore.forEach(l=>{if(!(l in c))c[l]=0});return Object.keys(c).sort((a,b)=>c[b]-c[a]||a.localeCompare(b,"ar"))}
function labHue(s){let h=0;for(const ch of String(s))h=(h*31+ch.codePointAt(0))%360;return [12,35,95,150,190,215,265,320][h%8]}
const labChip=(l,attrs="",on=null)=>`<button type="button" class="lab-chip" style="--lh:${labHue(l)}" ${on===null?"":`aria-pressed="${on}"`} ${attrs}>${esc(l)}</button>`;
function labPicker(key,cur){const ls=[...new Set([...allLabels(),...cur])];
  return `<div class="lab-pick" data-labpick="${esc(key)}">${ls.map(l=>labChip(l,`data-labtog="${esc(key)}|${esc(l)}"`,cur.includes(l))).join("")}
    <input class="lab-new" data-labnew="${esc(key)}" maxlength="24" placeholder="+ تصنيف جديد" aria-label="تصنيف جديد"></div>`}
function setNFilter(v){nFilter=v;try{localStorage.setItem("noteLabel",v)}catch(_){}nNewLabels=v&&v!=="__none"?[v]:[];render()}
async function setNoteLabels(key,ls){if(key==="new"){nNewLabels=ls;const keep=$("#n-text")?$("#n-text").value:"";render();if($("#n-text"))$("#n-text").value=keep;return}
  await writeNote(key,{labels:ls})}
document.addEventListener("click",async e=>{
  const f=e.target.closest("[data-labfilter]");if(f){setNFilter(f.dataset.labfilter);return}
  const t=e.target.closest("[data-labtog]");if(t){const s=t.dataset.labtog,i=s.indexOf("|"),key=s.slice(0,i),l=s.slice(i+1);
    const cur=key==="new"?[...nNewLabels]:nLabelsOf(notes.find(x=>x.id===key)||{});
    await setNoteLabels(key,cur.includes(l)?cur.filter(x=>x!==l):[...cur,l]);return}});
document.addEventListener("keydown",async e=>{const el=e.target;
  if(el.dataset&&el.dataset.labnew&&e.key==="Enter"){e.preventDefault();const l=el.value.trim().replace(/\s+/g," ").slice(0,24);if(!l)return;const key=el.dataset.labnew;
    const cur=key==="new"?[...nNewLabels]:nLabelsOf(notes.find(x=>x.id===key)||{});if(!cur.includes(l))await setNoteLabels(key,[...cur,l]);
    const i=document.querySelector(`[data-labnew="${CSS.escape(key)}"]`);if(i)i.focus()}});
