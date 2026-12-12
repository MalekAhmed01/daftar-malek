# 10 Dec 2026: sleep from the calendar, filled SILENTLY into the daily sheet doc (dr.sleep) when the sheet opens. TEST BRANCH ONLY (dsOn()).
# Nothing about sleep is shown in the sheet (Malek, 10 Dec). The user only sees the key field in Settings.
# Reads through appscript/sleep-calendar.gs (separate Apps Script project, calendar.readonly only, reads "My Daily Routine" only).
# Auth = a random key the user generates here and pastes into the script's Script Properties (SLEEP_KEY). Stored in settings/sleepcal {url,key}
# in the private data branch. It only fills sleep when empty, so an older typed value is never overwritten.
# Built into the TEST and MAIN (Malek's own copies) only; deploy_live.sh sets DAFTAR_OWN=1, beta never does (build.sh passes "test" to patch_v3): the friends' beta and the live notebook never carry the script URL or this code.
_sl_on = (len(sys.argv) > 3 and sys.argv[3] == "test") or os.environ.get("DAFTAR_OWN") == "1"
def _slb(x):
    if _sl_on: before_section(x)
def _slr(a, b):
    if _sl_on: rep(a, b)
_su = ""
_p = os.path.join(D, "appscript", "sleep_url.txt")
if os.path.exists(_p): _su = open(_p, encoding="utf8").read().strip()
_slb(r"""/* ===== sleep from calendar (daily sheet), test branch only ===== */
const SL_URL=""" + json.dumps(_su) + r""";
let slCfg={url:SL_URL,key:""},slBusy=false,slSub=false;
function slLoad(){if(!dsOn()||slSub)return;slSub=true;try{db.collection("settings").onSnapshot(snap=>{const d=snap.docs.find(x=>x.id==="sleepcal");if(d){const x=d.data()||{};slCfg={url:x.url||SL_URL,key:x.key||""}}},()=>{})}catch(_){slSub=false}}
function slSave(){try{db.collection("settings").doc("sleepcal").set({url:slCfg.url||SL_URL,key:slCfg.key||""})}catch(_){}}
/* المدة بالساعات والدقايق بالمصري (للتحليلات ولعرض النوم لما نحتاجه، مش ظاهرة في الشيت دلوقتي): 4 ساعات ونص، 3 ساعات و25 دقيقة، ساعتين، 45 دقيقة */
function slHrs(m){m=Math.round(+m||0);if(m<=0)return"";const h=Math.floor(m/60),r=m%60;
  const hw=h===1?"ساعة":h===2?"ساعتين":h<=10?h+" ساعات":h+" ساعة";
  const mw=r===1?"دقيقة":r===2?"دقيقتين":r<=10?r+" دقايق":r+" دقيقة";
  if(!h)return r===30?"نص ساعة":mw;if(!r)return hw;return hw+(r===30?" ونص":" و"+mw)}
function slSpan(f,t){const a=/^(\d\d):(\d\d)$/.exec(f||""),b=/^(\d\d):(\d\d)$/.exec(t||"");if(!a||!b)return 0;
  return ((+b[1]*60+ +b[2])-(+a[1]*60+ +a[2])+1440)%1440}
function slKeyNew(){const a=new Uint8Array(24);crypto.getRandomValues(a);return [...a].map(b=>b.toString(16).padStart(2,"0")).join("")}
async function slFetch(day){
  if(!slCfg.url||!slCfg.key)throw new Error("setup");
  const r=await fetch(slCfg.url,{method:"POST",headers:{"Content-Type":"text/plain;charset=utf-8"},body:JSON.stringify({action:"sleep",day,key:slCfg.key})});
  const j=await r.json();if(!j||!j.ok)throw new Error((j&&j.err)||"fail");return j.sleep}
async function slGet(){
  slLoad();
  for(let i=0;i<20&&!slCfg.key;i++)await new Promise(r=>setTimeout(r,250));
  const dr=dsDraft;if(!dr||slBusy||dr.sleep.from||dr.sleep.to||!slCfg.key)return;
  slBusy=true;
  try{const s=await slFetch(dr.d);
    if(!s||!dsDraft||dsDraft.d!==dr.d||dsDraft.sleep.from||dsDraft.sleep.to)return;
    dsDraft.sleep={from:s.from,to:s.to,cuts:Math.max(0,+s.cuts||0),auto:true};dsSave(dsDraft)}
  catch(_){}finally{slBusy=false}}
function slSettingsRow(){
  if(!dsOn())return "";slLoad();
  return `<div class="srow" role="group" aria-label="النوم من الكالندر"><span>النوم من الكالندر</span><div class="ds-set"><label>مفتاح النوم <input type="text" id="sl-key" autocomplete="off" spellcheck="false" dir="ltr" style="width:min(100%,320px)" value="${esc(slCfg.key)}" placeholder="اضغط «اعمل مفتاح»"></label>
  <button type="button" class="mini" data-slmk="1">اعمل مفتاح</button><button type="button" class="mini" data-slcp="1">انسخ المفتاح</button></div>
  <p class="ds-dim">الصق المفتاح في Script Properties باسم SLEEP_KEY في سكربت daftar-sleep. السكربت بيقرأ الكالندر بس.</p></div>`}
{const _o=dsOpen;dsOpen=function(d){_o(d);setTimeout(slGet,50)}}
slLoad();
document.addEventListener("click",e=>{
  const b=e.target.closest&&e.target.closest("[data-slmk],[data-slcp]");if(!b||!dsOn())return;
  if(b.dataset.slmk){if(slCfg.key&&!confirm("ده هيبدّل المفتاح الحالي، ولازم تحط الجديد في السكربت. تكمّل؟"))return;slCfg.key=slKeyNew();slSave();render();toast("اتعمل مفتاح جديد، انسخه وحطه في السكربت");return}
  if(b.dataset.slcp){if(!slCfg.key){toast("اعمل مفتاح الأول");return}
    (navigator.clipboard?navigator.clipboard.writeText(slCfg.key):Promise.reject()).then(()=>toast("اتنسخ ✓")).catch(()=>{const i=document.getElementById("sl-key");if(i){i.select();toast("حدّد المفتاح وانسخه بإيدك")}})}});
document.addEventListener("change",e=>{const t=e.target;if(!t||t.id!=="sl-key"||!dsOn())return;slCfg.key=t.value.trim();slSave();toast("اتحفظ ✓")});""")
_slr('''  ${dsSettingsRow()}
''','''  ${dsSettingsRow()}
  ${slSettingsRow()}
''')
