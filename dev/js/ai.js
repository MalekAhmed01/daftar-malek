/* ===== المساعد: free AI that plans and organises tasks, like Claude does in the tracking chat.
   Provider: OpenRouter (free models) or Google Gemini (free tier), with Malek's own free key kept in this browser only (ai-cfg).
   The model answers with a short reply + a list of proposed changes; nothing is written until Malek ticks and presses «طبّق». */
const AI_KEY="ai-cfg", AI_VER="20/10 18:55";
const AI_PROV={
  gemini:{name:"Google Gemini (ننصح بيه)",keyUrl:"https://aistudio.google.com/apikey",hint:"مجاني ومستقر، ومش محتاج فيزا. ليه حد يومي (مئات الطلبات بموديلات Flash-Lite). جوجل ممكن تستخدم الكلام في تحسين خدماتها، فمتكتبش فيه حاجة سرية."},
  openrouter:{name:"OpenRouter",keyUrl:"https://openrouter.ai/settings/keys",hint:"بديل مجاني (موديلات آخرها :free)، حوالي 50 طلب في اليوم، والموديلات المجانية بتتغير كتير."}};
let aiCfg=null;try{aiCfg=JSON.parse(localStorage.getItem(AI_KEY)||"null")}catch(_){}
const aiSave=c=>{aiCfg=c;try{c?localStorage.setItem(AI_KEY,JSON.stringify(c)):localStorage.removeItem(AI_KEY)}catch(_){}};
let aiMsgs=[], aiBusy=false, aiOpen=false, aiFocus="";
try{aiMsgs=JSON.parse(localStorage.getItem("ai-chat")||"[]").slice(-20)}catch(_){}
const aiKeep=()=>{try{localStorage.setItem("ai-chat",JSON.stringify(aiMsgs.slice(-20).map(m=>({...m,actions:(m.actions||[]).map(a=>({...a}))}))))}catch(_){}};

async function aiModels(c){
  /* the key goes in the x-goog-api-key header, not in the address: addresses end up in proxy logs, HAR files and "Copy as cURL".
     A custom header makes the browser send a CORS preflight first. Where the network blocks that, the call fails before it starts,
     so the last-resort retry is a simple request with the key in the address (the way it always worked). Same in aiOnce. */
  if(c.prov==="gemini"){const L="https://generativelanguage.googleapis.com/v1beta/models?pageSize=200";let r;
    try{r=await fetch(L,{headers:{"x-goog-api-key":c.key}})}catch(_){r=await fetch(L+"&key="+encodeURIComponent(c.key))}
    if(!r.ok){let m="";try{m=((await r.json()).error||{}).message||""}catch(_){}throw aiErr(r.status===400||r.status===403||r.status===401?"key":"net",r.status+": "+m)}const j=await r.json();
    return (j.models||[]).filter(m=>(m.supportedGenerationMethods||[]).includes("generateContent")&&/flash|gemma/i.test(m.name)&&!/image|tts|audio|live|embed/i.test(m.name)).map(m=>m.name.replace(/^models\//,""))}
  const r=await fetch("https://openrouter.ai/api/v1/models");if(!r.ok)throw new Error("net");const j=await r.json();
  return (j.data||[]).filter(m=>/:free$/.test(m.id)).map(m=>m.id)}
const aiVer=m=>{const x=String(m).match(/gemini-(\d+(?:\.\d+)?)/);return x?parseFloat(x[1]):0};
function aiPickModel(list){list=list.filter(m=>!/preview|exp|latest|omni/i.test(m)&&!(/^gemini-/i.test(m)&&aiVer(m)<3)).sort((a,b)=>aiVer(b)-aiVer(a)).concat(list);const pref=[/^gemini-[\d.]+-flash-lite$/i,/gemini.*flash-lite(?!.*preview)/i,/^gemini-[\d.]+-flash$/i,/gemini.*flash/i,/deepseek.*(v3|chat)/i,/qwen.*(235|72|32)/i,/gpt-oss-120b/i,/llama-?3\.3-70b|llama-4/i,/gemma/i,/flash/i];
  for(const p of pref){const m=list.find(x=>p.test(x));if(m)return m}return list[0]||""}

function aiContext(){
  const rank=t=>(inToday(t)?0:1)*10+({red:0,blue:1,black:2}[t.pri]??3)+(t.due?-.5:0);
  const allOpen=tasks.filter(t=>t.status!=="done").sort((a,b)=>rank(a)-rank(b)||(a.due||"9").localeCompare(b.due||"9"));
  const open=allOpen.slice(0,120), more=allOpen.length-open.length;
  const line=t=>{const p=parentOf(t);return [t.id,t.title,AREA[t.area]||t.area,t.pri,t.client||"",t.due?"ديدلاين "+t.due:"",inToday(t)?"في النهارده":(t.planDate?"متحط "+t.planDate:""),p?"فرعي تحت "+p.id:"",t.repeat?"بيتكرر "+repText(t.repeat):"",subsOf(t.id).length?`${subsOf(t.id).filter(s=>s.status==="done").length}/${subsOf(t.id).length} فرعي`:""].filter(Boolean).join(" | ")};
  const d7=ymd(new Date(Date.now()-6*864e5));
  const done=tasks.filter(t=>t.status==="done"&&t.doneDate>=d7&&isTop(t)).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0)).slice(0,40).map(t=>`${t.doneDate} | ${t.title} | ${AREA[t.area]||""}`);
  const rd=(routineDays[today()]||{}).done||{};
  const meets=upcoming().slice(0,8).map(m=>`${m.date} ${m.time} | ${m.title}`);
  return `النهارده ${today()} (${DOW[new Date().getDay()]})، الساعة ${new Date().toTimeString().slice(0,5)} بتوقيت القاهرة.
الأقسام: ${AREAS.map(a=>a[0]+"="+a[1]).join("، ")}.
الروتين النهارده: ${routineItems.map(i=>i.t+(rd[i.id]?" ✓":" ✗")).join("، ")}.
الميتنجات الجاية: ${meets.join(" ؛ ")||"مفيش"}.
التسكات المفتوحة (id | الاسم | القسم | اللون | العميل | ...):
${open.map(t=>line(t).slice(0,180)).join("\n")||"مفيش"}${more>0?`\n(و ${more} تاسك تاني مفتوح أقل أهمية مش ظاهرين هنا)`:""}
اللي خلص آخر 7 أيام:
${done.join("\n")||"مفيش"}`;
}
const AI_SYS=`انت «المساعد» جوه دفتر مالك. مالك فيديو إيديتور وموشن ديزاينر في مصر. بتساعده يقسّم تسكاته وينظّمها ويتابعها، بالمصري، مختصر وواضح.
قواعد الدفتر:
- الألوان: red مهم جداً، blue أقل أهمية (الافتراضي)، black ممكن يتأجل. الترتيب: الأحمر، بعده الأزرق، بعده الأسود.
- شغل العملاء (القسم work) أولوية أولى لما اليوم يتزنق.
- معاد نومه مش ثابت، فخطة اليوم بتتبني على عدد الساعات من وقت ما صحي. لو مقالش صحي إمتى وقدامه كام ساعة واتطلب منك خطة، اسأله.
- خلي بالك من اللي متأجل من أيام، واسأله يتعمل النهارده ولا يتأجل ولا يتشال.
- التاسك الكبير يتقسم لتسكات فرعية صغيرة واضحة (كل واحدة حاجة تتعمل في قعدة).
- متمسحش أي حاجة. ومتقترحش تغيير غير لما يكون مفيد.
رد دايماً بـ JSON بس، من غير أي كلام برّاه، بالشكل ده:
{"reply":"كلامك لمالك (سطور قصيرة)","actions":[...]}
الـ actions اقتراحات، مالك هو اللي هيوافق عليها. الأنواع المسموحة:
{"type":"plan","id":"<id>"} يحط التاسك في النهارده
{"type":"unplan","id":"<id>"} يشيله من النهارده
{"type":"pri","id":"<id>","pri":"red|blue|black"}
{"type":"add","title":"...","area":"work|content|study|side|personal","pri":"blue","client":"","today":true}
{"type":"sub","parent":"<id>","title":"..."} تاسك فرعي تحت تاسك موجود
{"type":"done","id":"<id>"} لو مالك قال إنه خلّصه
{"type":"note","text":"..."} نوت يرجعلها بعدين
استخدم الـ ids زي ما هي في القايمة بالظبط. لو مفيش تغيير، "actions":[]`;

async function aiCall(userText){
  const ctx=aiContext();
  const hist=aiMsgs.slice(-8).map(m=>({role:m.role==="ai"?"assistant":"user",content:m.role==="ai"?JSON.stringify({reply:m.text,actions:[]}):m.text}));
  const msgs=[{role:"system",content:AI_SYS+"\n\nحالة الدفتر دلوقتي:\n"+ctx},...hist,{role:"user",content:userText}];
  let raw="";
  const tryModels=[aiCfg.model,...(aiCfg.models||[]).filter(m=>m!==aiCfg.model&&/flash/i.test(m)).sort((a,b)=>aiRank(a)-aiRank(b)).slice(0,2)];
  for(let k=0;k<tryModels.length;k++){try{raw=await aiOnce(msgs,tryModels[k]);break}catch(e){if(!(e.message==="limit"||e.message==="busy"||e.message==="model"||(e.message==="net"&&/^400/.test(e.detail||"")))||k===tryModels.length-1)throw e}}
  return aiParse(raw);
}
const aiRank=m=>{const p=[/flash-lite$/i,/flash$/i,/flash-lite/i,/flash/i];const i=p.findIndex(x=>x.test(m));return i<0?9:i};
const aiErr=(k,d)=>{const e=new Error(k);e.detail=String(d||"").slice(0,180);return e};
async function aiOnce(msgs,model){let raw="";
  if(aiCfg.prov==="proxy"){
    const body={action:"ai",system:msgs[0].content,contents:msgs.slice(1).map(m=>({role:m.role==="assistant"?"model":"user",text:m.content}))};
    let r;try{r=await fetch(aiCfg.url,{method:"POST",headers:{"Content-Type":"text/plain;charset=UTF-8"},body:JSON.stringify(body)})}catch(e){throw aiErr("net","السكريبت مش بيرد ("+(e.message||"fetch")+")")}
    let j;try{j=await r.json()}catch(_){throw aiErr("net","رد غريب من السكريبت "+r.status)}
    if(!j.ok)throw aiErr(j.err==="limit"?"limit":"net",j.detail||j.err||"");
    return j.text||"";
  }
  if(aiCfg.prov==="gemini"){
    const body={systemInstruction:{parts:[{text:msgs[0].content}]},contents:msgs.slice(1).map(m=>({role:m.role==="assistant"?"model":"user",parts:[{text:m.content}]})),generationConfig:{responseMimeType:"application/json",temperature:.4}};
    const url=`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`;
    let r;
    try{r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json","x-goog-api-key":aiCfg.key},body:JSON.stringify(body)})}
    catch(_){try{r=await fetch(url+"?key="+encodeURIComponent(aiCfg.key),{method:"POST",headers:{"Content-Type":"text/plain;charset=UTF-8"},body:JSON.stringify(body)})}catch(e2){throw aiErr("net","مش قادر يوصل لـ generativelanguage.googleapis.com ("+(e2.message||"fetch")+")")}}
    if(!r.ok){let m="";try{m=((await r.json()).error||{}).message||""}catch(_){}
      if(r.status===429)throw aiErr("limit",m);if(r.status>=500)throw aiErr("busy",m);if(r.status===404)throw aiErr("model",m);
      if(r.status===400&&/api key|API_KEY/i.test(m))throw aiErr("key",m);if(r.status===403)throw aiErr("key",m);throw aiErr("net",r.status+": "+m)}
    const j=await r.json();raw=((j.candidates||[])[0]?.content?.parts||[]).map(p=>p.text||"").join("");
  }else{
    const r=await fetch("https://openrouter.ai/api/v1/chat/completions",{method:"POST",headers:{"Content-Type":"application/json","Authorization":"Bearer "+aiCfg.key,"X-Title":"Daftar Malek"},body:JSON.stringify({model,messages:msgs,temperature:.4})});
    if(r.status===429)throw new Error("limit");if(r.status>=500)throw new Error("busy");if(r.status===401||r.status===403)throw new Error("key");if(!r.ok)throw new Error("net");
    const j=await r.json();raw=(j.choices||[])[0]?.message?.content||"";
  }
  return raw;
}
function aiParse(raw){
  let s=String(raw||"").trim().replace(/^```(?:json)?\s*/i,"").replace(/```\s*$/,"");
  const a=s.indexOf("{"),b=s.lastIndexOf("}");let o=null;
  if(a>=0&&b>a){try{o=JSON.parse(s.slice(a,b+1))}catch(_){}}
  if(!o)return {reply:s||"مفهمتش، جرّب تاني.",actions:[]};
  const ok=x=>x&&typeof x==="object";
  const acts=(Array.isArray(o.actions)?o.actions:[]).filter(ok).filter(x=>{
    if(["plan","unplan","pri","done"].includes(x.type))return tasks.some(t=>t.id===x.id)&&(x.type!=="pri"||["red","blue","black"].includes(x.pri));
    if(x.type==="add")return typeof x.title==="string"&&x.title.trim();
    if(x.type==="sub")return typeof x.title==="string"&&x.title.trim()&&tasks.some(t=>t.id===x.parent&&!t.parentId);
    if(x.type==="note")return typeof x.text==="string"&&x.text.trim();
    return false}).slice(0,25).map(x=>({...x,on:true}));
  return {reply:String(o.reply||"").trim()||"تمام.",actions:acts};
}
function aiActText(a){const t=id=>{const x=tasks.find(y=>y.id===id);return x?"«"+clip(x.title,50)+"»":"تاسك"};
  const P={red:"أحمر",blue:"أزرق",black:"أسود"};
  switch(a.type){case "plan":return `حط ${t(a.id)} في النهارده`;case "unplan":return `شيل ${t(a.id)} من النهارده`;
    case "pri":return `خلي ${t(a.id)} ${P[a.pri]}`;case "done":return `علّم ${t(a.id)} خلص`;
    case "add":return `تاسك جديد: «${clip(a.title,60)}»${AREA[a.area]?" في "+AREA[a.area]:""}${a.today?" للنهارده":""}`;
    case "sub":return `فرعي تحت ${t(a.parent)}: «${clip(a.title,60)}»`;case "note":return `نوت: «${clip(a.text,70)}»`}return ""}
async function aiApply(mi){
  const m=aiMsgs[mi];if(!m)return;let n=0;
  for(const a of m.actions.filter(x=>x.on&&!x.applied)){
    try{
      if(a.type==="plan"){const t=tasks.find(x=>x.id===a.id);if(t)await write(t.id,t.repeat?{skip:"",planDate:today()}:{planDate:today()})}
      else if(a.type==="unplan"){const t=tasks.find(x=>x.id===a.id);if(t)await write(t.id,t.repeat?{skip:today(),planDate:""}:{planDate:""})}
      else if(a.type==="pri")await write(a.id,{pri:a.pri});
      else if(a.type==="done"){const t=tasks.find(x=>x.id===a.id);if(t&&t.status!=="done"&&!subsOf(t.id).some(s=>s.status!=="done"))await toggleTask(t);else if(t&&t.status!=="done"){toast("فيه فرعيين مفتوحين، علّمهم الأول");continue}}
      else if(a.type==="add"){const area=AREA[a.area]?a.area:"work";await write("t"+sid(),{title:a.title.trim().slice(0,160),area,kind:"",pri:["red","blue","black"].includes(a.pri)?a.pri:"blue",client:area==="work"?(a.client||findClient(a.title)||""):"",stage:"",due:"",notes:"",status:"open",planDate:a.today?today():"",createdAt:Date.now(),doneAt:null,doneDate:null},true)}
      else if(a.type==="sub"){const p=tasks.find(x=>x.id===a.parent);if(!p)continue;
        await write("t"+sid(),{title:a.title.trim().slice(0,160),area:p.area,kind:p.kind||"",pri:p.pri||"blue",client:p.client||"",stage:"",due:"",notes:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,parentId:p.id},true);
        if(p.status==="done")await applyDone(p,false);expanded.add(p.id);saveExpanded()}
      else if(a.type==="note"){await writeNote("n"+sid(),{text:a.text.trim().slice(0,2000),area:"",review:false,resolved:false,by:"claude",d:today(),createdAt:Date.now()},true)}
      a.applied=true;n++}catch(_){}
  }
  aiKeep();paintAi();render();toast(n?`اتطبق ${n}`:"مفيش حاجة اتطبقت")}

function aiSetupHtml(msg){const c=aiCfg||{prov:"gemini",key:"",model:""};const p=AI_PROV[c.prov]||AI_PROV.gemini;
  return `<form class="ai-setup" id="ai-form" autocomplete="off">
    <div class="note">المساعد بيشتغل بمفتاح مجاني من حسابك، والمفتاح بيتحفظ في المتصفح ده بس.</div>
    <div class="chips" role="group" aria-label="الخدمة">${Object.entries(AI_PROV).map(([k,v])=>`<button type="button" class="chip" data-aiprov="${k}" aria-pressed="${c.prov===k}">${v.name}</button>`).join("")}</div>
    <div class="note">${esc(p.hint)} اعمل مفتاح من <a href="${p.keyUrl}" target="_blank" rel="noopener">${p.keyUrl.replace(/^https:\/\//,"")}</a> والزقه هنا.</div>
    <label>المفتاح<input id="ai-key" type="password" placeholder="${c.key?"محفوظ، سيبه فاضي لو مش هتغيره":"الصق المفتاح"}" spellcheck="false"></label>
    ${c.models&&c.models.length?`<label>الموديل<select id="ai-model">${c.models.map(m=>`<option ${m===c.model?"selected":""}>${esc(m)}</option>`).join("")}</select></label>`:""}
    ${msg?`<div class="err">${esc(msg)}</div>`:""}
    <div class="srow"><button class="btn primary" type="submit">${c.key?"احفظ":"اربط"}</button>${c.key?`<button class="btn danger" type="button" data-aioff="1">افصل</button>`:""}</div></form>`}

function aiPanel(){
  if(!aiCfg||!aiCfg.key)return `<div class="ai-body">${aiSetupHtml("")}</div>`;
  const chips=[["رتّبلي النهارده","رتّبلي النهارده. لو محتاج تعرف صحيت إمتى وقدامي كام ساعة اسألني."],["إيه المتأخر؟","إيه التسكات المتأجلة من أيام أو اللي الديدلاين بتاعها قرب أو عدّى؟ واقترح أعمل فيها إيه."],["قسّم تاسك كبير","اختار أكبر تاسك مفتوح مالوش فرعيين وقسّمه لخطوات صغيرة."],["أنا عملت إيه الأسبوع ده؟","لخّصلي عملت إيه آخر 7 أيام، وإيه القسم اللي مخدش حقه."]];
  return `<div class="ai-msgs" id="ai-msgs">${aiMsgs.length?"":`<div class="note" style="padding:8px 2px">قوله أي حاجة: «صحيت 2 الضهر وقدامي 8 ساعات رتّبلي اليوم»، أو «قسّملي فيديو هايدي»، أو «خلّصت الكابشنز».</div>`}
    ${aiMsgs.map((m,i)=>m.role==="user"?`<div class="ai-m me">${esc(m.text)}</div>`:`<div class="ai-m bot"><div>${esc(m.text).replace(/\n/g,"<br>")}</div>
      ${(m.actions||[]).length?`<div class="ai-acts">${m.actions.map((a,j)=>`<label class="ai-act ${a.applied?"done":""}"><input type="checkbox" data-aiact="${i}|${j}" ${a.on?"checked":""} ${a.applied?"disabled":""}> <span>${esc(aiActText(a))}</span>${a.applied?" ✓":""}</label>`).join("")}
        ${m.actions.some(a=>!a.applied)?`<button class="btn primary" type="button" data-aiapply="${i}">طبّق اللي متعلّم</button>`:""}</div>`:""}</div>`).join("")}
    ${aiBusy?`<div class="ai-m bot ai-wait">بيفكر…</div>`:""}</div>
  <div class="ai-chips">${chips.map(([l,q])=>`<button type="button" class="chip" data-aiq="${esc(q)}">${l}</button>`).join("")}</div>
  <form class="ai-in" id="ai-in"><textarea id="ai-text" rows="2" placeholder="اكتب للمساعد…" aria-label="اكتب للمساعد"></textarea><button class="btn primary" type="submit" ${aiBusy?"disabled":""}>ابعت</button></form>
  <div class="ai-foot"><button type="button" data-aiclear="1">مسح المحادثة</button><span class="note" style="font-size:11px">نسخة ${AI_VER}</span><button type="button" data-aiset="1">إعدادات المساعد</button></div>`;
}
let aiShowSet=false;
function paintAi(){const ov=$("#ai-ov");if(!ov)return;ov.hidden=!aiOpen;document.body.classList.toggle("ai-on",aiOpen);if(!aiOpen)return;
  const keep=$("#ai-text")?$("#ai-text").value:"";
  $("#ai-panel-in").innerHTML=aiShowSet?`<div class="ai-body">${aiSetupHtml("")}<div class="ai-foot"><button type="button" data-aiback="1">رجوع للمحادثة</button></div></div>`:aiPanel();
  const t=$("#ai-text");if(t){t.value=keep}const ms=$("#ai-msgs");if(ms)ms.scrollTop=ms.scrollHeight}
async function aiSend(text){text=String(text||"").trim();if(!text||aiBusy)return;
  if(aiFocus){const t=tasks.find(x=>x.id===aiFocus);if(t)text+=`\n(التاسك المقصود: ${t.id} «${t.title}»)`;aiFocus=""}
  aiMsgs.push({role:"user",text});aiBusy=true;paintAi();const t=$("#ai-text");if(t)t.value="";
  try{const r=await aiCall(text);aiMsgs.push({role:"ai",text:r.reply,actions:r.actions})}
  catch(e){aiMsgs.push({role:"ai",text:e.message==="key"?"المفتاح مش شغال. افتح «إعدادات المساعد» وحط مفتاح جديد.":e.message==="limit"?"خلصت الحدود المجانية للنهارده أو للدقيقة دي. جرّب كمان شوية، أو غيّر الموديل من الإعدادات.":e.message==="model"?"الموديل ده مش متاح على حسابك. غيّره من «إعدادات المساعد».":"مقدرتش أوصل للخدمة. جرّب تاني، ولو فضلت ابعت الرسالة دي لكلود."+(e.detail?"\n("+e.detail+")":""),actions:[]})}
  aiBusy=false;aiKeep();paintAi()}
function openAi(q,focusId){aiOpen=true;aiShowSet=false;aiFocus=focusId||"";paintAi();if(q&&aiCfg&&aiCfg.key)aiSend(q);else setTimeout(()=>{const t=$("#ai-text")||$("#ai-key");t&&t.focus()},30)}
document.addEventListener("click",async e=>{
  if(e.target.closest("#ai-fab")){aiOpen?(aiOpen=false,paintAi()):openAi();return}
  if(e.target.closest("[data-aiclose]")||e.target.id==="ai-ov"){aiOpen=false;paintAi();return}
  const q=e.target.closest("[data-aiq]");if(q){aiSend(q.dataset.aiq);return}
  const ap=e.target.closest("[data-aiapply]");if(ap){aiApply(+ap.dataset.aiapply);return}
  if(e.target.closest("[data-aiclear]")){aiMsgs=[];aiKeep();paintAi();return}
  if(e.target.closest("[data-aiset]")){aiShowSet=true;paintAi();return}
  if(e.target.closest("[data-aiback]")){aiShowSet=false;paintAi();return}
  const pv=e.target.closest("[data-aiprov]");if(pv){const c={...(aiCfg||{}),prov:pv.dataset.aiprov};if(c.prov!==(aiCfg||{}).prov){c.key="";c.models=[];c.model=""}aiSave(c.key?c:{...c});
    const box=e.target.closest(".ai-setup");if(box)box.outerHTML=aiSetupHtml("");return}
  if(e.target.closest("[data-aioff]")){aiSave(null);aiMsgs=[];aiKeep();aiShowSet=false;if(view==="settings")render();paintAi();toast("المساعد اتفصل");return}
  const ed=e.target.closest("#ed-ai");if(ed&&editing){const id=editing.id,ti=editing.title;closeEditor();openAi(`قسّم التاسك «${ti}» لتسكات فرعية صغيرة واضحة.`,id);return}
});
document.addEventListener("change",e=>{const c=e.target.closest("[data-aiact]");if(!c)return;const [i,j]=c.dataset.aiact.split("|").map(Number);const a=aiMsgs[i]&&aiMsgs[i].actions[j];if(a){a.on=c.checked;aiKeep()}});
document.addEventListener("keydown",e=>{if(e.target.id==="ai-text"&&e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("#ai-in").requestSubmit()}
  if(e.key==="Escape"&&aiOpen){aiOpen=false;paintAi()}});
document.addEventListener("submit",async e=>{
  if(e.target.id==="ai-in"){e.preventDefault();aiSend($("#ai-text").value);return}
  if(e.target.id!=="ai-form")return;e.preventDefault();
  const box=e.target, base=aiCfg||{prov:"gemini"};const key=$("#ai-key").value.trim()||base.key||"";const sel=$("#ai-model");
  if(!key){box.outerHTML=aiSetupHtml("الصق المفتاح الأول.");return}
  const c={prov:base.prov||"gemini",key,model:sel?sel.value:base.model,models:base.models||[]};
  try{if(!c.models.length||c.key!==base.key){c.models=await aiModels(c);c.model=aiPickModel(c.models)}}
  catch(err){(document.getElementById("ai-form")||box).outerHTML=aiSetupHtml((err.message==="key"?"جوجل رفضت المفتاح. لو لسه عامله استنى دقيقة وجرّب تاني. ":"مقدرتش أوصل للخدمة. ")+"التفاصيل: "+(err.detail||err.message));return}
  if(!c.models.length){box.outerHTML=aiSetupHtml("ملقتش موديلات مجانية على الحساب ده.");return}
  const old=aiCfg;aiCfg=c;let okModel="";
  for(const m of [c.model,...c.models.filter(x=>x!==c.model&&/flash/i.test(x)).sort((a,b)=>aiRank(a)-aiRank(b)).slice(0,3)]){
    try{await aiOnce([{role:"system",content:'رد بـ JSON بس: {"reply":"تمام","actions":[]}'},{role:"user",content:"تجربة"}],m);okModel=m;break}
    catch(err){if(err.message==="key"){aiCfg=old;(document.getElementById("ai-form")||box).outerHTML=aiSetupHtml("المفتاح ده مش شغال. "+(err.detail||""));return}
      if(m===c.model)c.lastErr=err.message+": "+(err.detail||"")}}
  if(!okModel){aiCfg=old;(document.getElementById("ai-form")||box).outerHTML=aiSetupHtml("المفتاح اتقبل، بس مقدرتش أكلم الموديل. ابعت الرسالة دي لكلود: "+(c.lastErr||""));return}
  c.model=okModel;delete c.lastErr;
  aiSave(c);toast("المساعد اتربط ✓");aiShowSet=false;if(view==="settings")render();paintAi();
});
