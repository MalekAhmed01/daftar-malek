# 25 Oct: the full audit (tests/audit.py) and Malek's «في اكتر من حد اشتكى من موضوع التليفون» + «يظهر فوق في اللينك زي المواقع الكبيرة».
#
# 1. Touch: on a finger screen (pointer: coarse) every control is at least 44px to tap (Apple/Google size).
#    The tick box keeps its look and gets a bigger invisible tap area; «⋯», the header buttons, chips, inputs and selects grow.
#    On the computer nothing changes.
# 1b. Every input box is 16px on a finger screen: under that the iPhone zooms in by itself and stays zoomed (the page looked cut on the right).
#     And nothing can push the page sideways (overflow-x: clip).
# 2. No text under 12px (week days, chart labels, small counts).
# 3. Pages with their own address: #/today, #/area/work, #/projects, #/project/<id>, #/notes, #/journal, #/settings…
#    Refresh stays on the page, a link opens that page, the tab title says the page.
#    The phone's back gesture/button goes to the page before; if a window is open (a task, a note, search) it closes that first.

before_section(r"""const ROUTES={today:"today",upcoming:"upcoming",all:"all",clients:"clients",team:"team",proj:"projects",focus:"focus",week:"week",notes:"notes",journal:"journal",files:"files",settings:"settings"};
function routeKey(){if(view==="project")return "project/"+projId;if(view==="all"&&areaFilter)return "area/"+areaFilter;
  if(view==="notes")return notesMode==="notes"?"notes":notesMode;return ROUTES[view]||view}
function keyFromHash(h){const p=(h||"").replace(/^#\/?/,"").split("/").filter(Boolean).map(x=>{try{return decodeURIComponent(x)}catch(_){return x}});if(!p.length)return null;
  if(p[0]==="area"&&p[1])return AREA[p[1]]?"area:"+p[1]:null;if(p[0]==="project"&&p[1])return "project:"+p[1];if(p[0]==="projects")return "proj";
  return ROUTES[p[0]]&&p[0]!=="proj"?p[0]:null}
let routeLock=false;
function routeSync(push){const h="#/"+routeKey().split("/").map(encodeURIComponent).join("/");
  if(location.hash!==h){try{push?history.pushState({v:1},"",h):history.replaceState({v:1},"",h)}catch(_){}}
  const t=document.getElementById("view-title");if(t&&t.textContent)document.title=t.textContent+" · "+(((typeof appName!=="undefined"&&appName)||"").trim()||"دفتر مالك")}
{const _go=goView;goView=function(k){_go(k);if(!routeLock&&k!=="more")routeSync(true)}}
// windows (task, note, search, labels, paper) take one step of «back» on the phone
const OVS=["#overlay","#kmodal","#search-ov","#paper-ov","#klab"];let ovDepth=0,ovIgnore=0;
const ovOpen=()=>OVS.some(s=>{const e=document.querySelector(s);return e&&!e.hidden});
new MutationObserver(()=>{const o=ovOpen();
  if(o&&!ovDepth){ovDepth=1;try{history.pushState({ov:1},"",location.hash)}catch(_){}}
  else if(!o&&ovDepth){ovDepth=0;ovIgnore++;try{history.back()}catch(_){ovIgnore--}}}).observe(document.body,{subtree:true,attributes:true,attributeFilter:["hidden"]});
addEventListener("popstate",()=>{if(ovIgnore){ovIgnore--;return}
  if(ovDepth&&ovOpen()){ovDepth=0;document.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true,cancelable:true}));
    setTimeout(()=>{OVS.forEach(s=>{const e=document.querySelector(s);if(e&&!e.hidden&&s!=="#overlay"&&s!=="#kmodal")e.hidden=true});if(!$("#overlay").hidden&&typeof closeEditor==="function")closeEditor();if(!$("#kmodal").hidden&&typeof kClose==="function")kClose()},0);return}
  const k=keyFromHash(location.hash);if(!k){routeSync(false);return}
  routeLock=true;try{goView(k)}finally{routeLock=false}routeSync(false)});""")
# the address wins over the remembered page when the notebook opens
rep('''if(view==="all"&&af)areaFilter=af}catch(_){}''', '''if(view==="all"&&af)areaFilter=af}catch(_){}
{const rk=keyFromHash(location.hash);if(rk){if(rk.startsWith("area:")){view="all";areaFilter=rk.slice(5)}else if(rk.startsWith("project:")){view="project";projId=rk.slice(8)}
  else if(rk==="notes"||rk==="journal"||rk==="files"){view="notes";notesMode=rk}else{view=rk;if(rk==="all")areaFilter=""}}}
setTimeout(()=>routeSync(false),0);''')

css(r"""/* nothing can push the page sideways (an iPhone then shows it cut on one side) */
html,body{overflow-x:clip}
/* 12px is the smallest text */
body .tb b,body .tb-days span,body .rt .box,body .k-h,body .lab-chip small,body .fbadge,body .wrap .dnav .car{font-size:12px}
body .rd-t .fbadge{font-size:11px}
/* finger screens: 44px to tap */
@media (pointer:coarse){
  body .check{position:relative}
  body .check::before{content:"";position:absolute;inset:-11px;border-radius:12px}
  body .row-more{width:44px!important;height:44px!important}
  body header .gear,body header .ai-fab,body header .s-open{width:42px!important;height:42px!important}
  body .chip,body .lab-chip,body .kb-chip,body .hint-chip,body .h-link,body .mini,body .c-today,body .late-all,body .rt-done,body .sub-tg,body .qa-t{min-height:40px;box-sizing:border-box}
  body .lab-chip,body .h-link,body .mini,body .c-today{display:inline-flex;align-items:center}
  body #view input:not([type=checkbox]):not([type=radio]):not([type=range]),body #view select,body .editor input:not([type=checkbox]),body .editor select,body .btn{min-height:44px;box-sizing:border-box}
  body .k-ic{width:42px;height:42px}
  body .tabs button{min-height:52px}
  body header .ts-act button,body .rt,body .late-all,body .fold,body .dnav button,body .kb-chip,body .kc.add,body #view summary,body .sw{min-height:40px!important;box-sizing:border-box}
  body .dnav button{min-width:44px!important}
  body .qa-more,body .k-viewrow .k-ic{min-width:44px!important;min-height:44px!important}
  body .ar-btns .x{width:40px!important;height:40px!important}
  body .kx{min-width:32px!important;min-height:32px!important;position:relative}
  body .subprog::before{content:"";position:absolute;inset:-8px}
  body .subprog{position:relative}
  /* an iPhone zooms in on any box with text under 16px and stays zoomed, cutting the page: 16px everywhere on a finger screen */
  body input:not([type=checkbox]):not([type=radio]):not([type=range]),body textarea,body select{font-size:16px!important}
}""")
