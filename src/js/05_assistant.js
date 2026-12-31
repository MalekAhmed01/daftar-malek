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
  const later=new Set(dayPlan().rest);
  const rank=t=>(inToday(t)?0:1)*10+({red:0,blue:1,black:2}[t.pri]??3)+(t.due?-.5:0);
  const allOpen=tasks.filter(t=>t.status!=="done").sort((a,b)=>rank(a)-rank(b)||(a.due||"9").localeCompare(b.due||"9"));
  const open=allOpen.slice(0,120), more=allOpen.length-open.length;
  const line=t=>{const p=parentOf(t);return [t.id,t.title,AREA[t.area]||t.area,t.pri,t.client||"",t.due?"ديدلاين "+t.due:"",inToday(t)?(later.has(t)?"في النهارده، تحت «إن بقي وقت»":"في النهارده"):needsDay(t)?"تحتاج إلى موعد":(t.planDate?"متحط "+t.planDate:""),p?"فرعي تحت "+p.id:"",t.repeat?"بيتكرر "+repText(t.repeat):"",subsOf(t.id).length?`${subsOf(t.id).filter(s=>s.status==="done").length}/${subsOf(t.id).length} فرعي`:""].filter(Boolean).join(" | ")};
  const d7=plusDays(-6);
  const done=tasks.filter(t=>t.status==="done"&&t.doneDate>=d7&&isTop(t)).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0)).slice(0,40).map(t=>`${t.doneDate} | ${t.title} | ${AREA[t.area]||""}`);
  const rd=(routineDays[today()]||{}).done||{};
  const meets=upcoming().slice(0,8).map(m=>`${m.date} ${m.time} | ${m.title}`);
  return `النهارده ${today()} (${DOW[new Date().getDay()]})، الساعة ${new Date().toTimeString().slice(0,5)} بتوقيت القاهرة.
الأقسام: ${AREAS.map(a=>a[0]+"="+a[1]).join("، ")}.
العادات النهارده: ${routineItems.map(i=>i.t+(rd[i.id]?" ✓":" ✗")).join("، ")}.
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
- اليوم بيعرض 5 مهام بالكتير، والباقي تحت «إن بقي وقت». لو طُلبت منك خطة، متحطش في النهارده أكتر من 5.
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

/* what the owner says about their work and day (config/assistant), added to the instructions of every question */
let aiAbout="";
const AI_ABOUT_MAX=1000;
const aiAboutText=v=>typeof v==="string"?v.trim().slice(0,AI_ABOUT_MAX):"";
function aiAboutHtml(){return `<div class="set-row set-wide"><label class="set-t" for="ai-about"><span>عرّف المساعد بنفسك</span><small>عملك ومواعيدك وما يهمك. يُرسل هذا النص مع كل رسالة إلى خدمة المساعد، فلا تكتب فيه شيئاً سرياً.</small></label><div class="set-c"><textarea id="ai-about" rows="4" maxlength="${AI_ABOUT_MAX}" dir="auto" placeholder="مثال: أعمل في التصميم، وأبدأ يومي بعد الظهر.">${esc(aiAbout)}</textarea></div></div>`}
document.addEventListener("change",async e=>{if(e.target.id!=="ai-about")return;aiAbout=aiAboutText(e.target.value);
  try{await db.collection("config").doc("assistant").set({about:aiAbout});toast("اتحفظ ✓")}catch(_){toast("ماتحفظش، جرّب تاني")}});

async function aiCall(userText){
  const ctx=aiContext();
  const hist=aiMsgs.slice(-8).map(m=>({role:m.role==="ai"?"assistant":"user",content:m.role==="ai"?JSON.stringify({reply:m.text,actions:[]}):m.text}));
  const msgs=[{role:"system",content:AI_SYS+(aiAbout?"\n\nعن صاحب الدفتر (بكلامه):\n"+aiAbout:"")+"\n\nحالة الدفتر دلوقتي:\n"+ctx},...hist,{role:"user",content:userText}];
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
    if(x.type==="sub")return typeof x.title==="string"&&x.title.trim()&&tasks.some(t=>t.id===x.parent&&!t.parentId&&!t.course&&!t.book&&!t.repeat&&!t.repeatOf);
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
  const m=aiMsgs[mi];if(!m)return;if(movedOn()){movedSay();return}
  const did=[];   // [action, its undo]
  for(const a of m.actions.filter(x=>x.on&&!x.applied)){
    const t=tasks.find(x=>x.id===a.id),id=sid(),was=undoOf(a.type==="sub"?a.parent:a.id,t&&t.parentId,t&&t.lessonOf);
    let undo=()=>{};   // there is nothing to take back when the task is already so, or gone
    const put=async d=>{if(!t)return true;if(!await write(t.id,d))return false;undo=was();return true};
    try{
      if(a.type==="plan"){if(!await put(t&&t.repeat?{skip:"",planDate:today()}:{planDate:today()}))continue}
      else if(a.type==="unplan"){if(!await put(t&&t.repeat?{skip:today(),planDate:""}:{planDate:""}))continue}
      else if(a.type==="pri"){if(!await put({pri:a.pri}))continue}
      else if(a.type==="done"&&t&&t.status!=="done"){
        if(subsOf(t.id).some(s=>s.status!=="done")){toast("فيه فرعيين مفتوحين، علّمهم الأول");continue}
        /* a repeating task that is finished leaves a copy for today */
        const copy="tr-"+t.id+"-"+today();
        if(await toggleTask(t)!==false){const back=was();undo=async()=>{await back();if(t.repeat)await undoAdd(copy)()}}}
      else if(a.type==="add"){const area=AREA[a.area]?a.area:"work";if(!await write("t"+id,{title:a.title.trim().slice(0,160),area,kind:"",pri:["red","blue","black"].includes(a.pri)?a.pri:"blue",client:area==="work"?(a.client||findClient(a.title)||""):"",stage:"",due:"",notes:"",status:"open",planDate:a.today?today():"",createdAt:Date.now(),doneAt:null,doneDate:null},true))continue;undo=undoAdd("t"+id)}
      else if(a.type==="sub"){const p=tasks.find(x=>x.id===a.parent);if(!p)continue;
        if(!await write("t"+id,{title:a.title.trim().slice(0,160),area:p.area,kind:p.kind||"",pri:p.pri||"blue",client:p.client||"",stage:"",due:"",notes:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,parentId:p.id},true))continue;
        if(p.status==="done")await applyDone(p,false);expanded.add(p.id);saveExpanded();
        undo=undoAdd("t"+id,was())}
      else if(a.type==="note"){if(!await writeNote("n"+id,{text:a.text.trim().slice(0,2000),area:"",review:false,resolved:false,by:"claude",d:today(),createdAt:Date.now()},true))continue;
        undo=()=>notesCol.doc("n"+id).delete()}
      a.applied=true;did.unshift([a,undo])}catch(_){}
  }
  const show=()=>{aiKeep();paintAi();render()};show();
  /* last one first: two changes can be to the same task. A finished task of a video asks whether to move the video: that goes too */
  if(did.length)toast(`اتطبق ${did.length}`,async()=>{ctAskClose();for(const [a,undo] of did){await undo();a.applied=false}show()});
  else toast("مفيش حاجة اتطبقت")}

function aiSetupHtml(msg){const c=aiCfg||{prov:"gemini",key:"",model:""};const p=AI_PROV[c.prov]||AI_PROV.gemini;
  return `<form class="ai-setup" id="ai-form" autocomplete="off">
    <div class="note">المساعد بيشتغل بمفتاح مجاني من حسابك، والمفتاح بيتحفظ في المتصفح ده بس.</div>
    <div class="chips" role="group" aria-label="الخدمة">${Object.entries(AI_PROV).map(([k,v])=>`<button type="button" class="chip" data-aiprov="${esc(k)}" aria-pressed="${c.prov===k}">${v.name}</button>`).join("")}</div>
    <div class="note">${esc(p.hint)} اعمل مفتاح من <a href="${p.keyUrl}" target="_blank" rel="noopener">${p.keyUrl.replace(/^https:\/\//,"")}</a> والزقه هنا.</div>
    <label>المفتاح<input id="ai-key" type="password" placeholder="${c.key?"محفوظ، سيبه فاضي لو مش هتغيره":"الصق المفتاح"}" spellcheck="false"></label>
    ${c.models&&c.models.length?`<label>الموديل<select id="ai-model">${c.models.map(m=>`<option ${m===c.model?"selected":""}>${esc(m)}</option>`).join("")}</select></label>`:""}
    ${msg?`<div class="err">${esc(msg)}</div>`:""}
    <div class="srow"><button class="btn primary" type="submit">${c.key?"احفظ":"اربط"}</button>${c.key?`<button class="btn danger" type="button" data-aioff="1">افصل</button>`:""}</div></form>`}

function aiPanel(){
  if(!aiCfg||!aiCfg.key)return `<div class="ai-body">${aiSetupHtml("")}</div>`;
  const chips=[["رتّبلي النهارده","رتّبلي النهارده. لو محتاج تعرف صحيت إمتى وقدامي كام ساعة اسألني."],["إيه المتأخر؟","إيه التسكات المتأجلة من أيام أو اللي الديدلاين بتاعها قرب أو عدّى؟ واقترح أعمل فيها إيه."],["قسّم تاسك كبير","اختار أكبر تاسك مفتوح مالوش فرعيين وقسّمه لخطوات صغيرة."],["أنا عملت إيه الأسبوع ده؟","لخّصلي عملت إيه آخر 7 أيام، وإيه القسم اللي مخدش حقه."]];
  return `<div class="ai-msgs" id="ai-msgs">${aiMsgs.length?"":`<div class="ai-hello"><span class="ai-spark" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 3c.6 4.6 2.4 6.4 7 7-4.6.6-6.4 2.4-7 7-.6-4.6-2.4-6.4-7-7 4.6-.6 6.4-2.4 7-7z"/></svg></span><b>${new Date().getHours()<12?"صباح الخير":"مساء الخير"}</b><span>أقدر أساعدك في إيه؟</span></div>`}
    ${aiMsgs.map((m,i)=>m.role==="user"?`<div class="ai-m me">${esc(m.text)}</div>`:`<div class="ai-m bot"><div>${esc(m.text).replace(/\n/g,"<br>")}</div>
      ${(m.actions||[]).length?`<div class="ai-acts">${m.actions.map((a,j)=>`<label class="ai-act ${a.applied?"done":""}"><input type="checkbox" data-aiact="${i}|${j}" ${a.on?"checked":""} ${a.applied?"disabled":""}> <span>${esc(aiActText(a))}</span>${a.applied?" ✓":""}</label>`).join("")}
        ${m.actions.some(a=>!a.applied)?`<button class="btn primary" type="button" data-aiapply="${i}">طبّق اللي متعلّم</button>`:""}</div>`:""}</div>`).join("")}
    ${aiBusy?`<div class="ai-m bot ai-wait">بيفكر…</div>`:""}</div>
  <div class="ai-chips ${aiMsgs.length?"":"big"}">${chips.map(([l,q])=>`<button type="button" class="chip" data-aiq="${esc(q)}">${l}</button>`).join("")}</div>
  <form class="ai-in" id="ai-in"><textarea id="ai-text" rows="2" placeholder="فضّي دماغك أو اكتب خطتك…" aria-label="اكتب للمساعد"></textarea><button class="btn primary" type="submit" ${aiBusy?"disabled":""}>ابعت</button></form>
  <div class="ai-foot"><button type="button" data-aiclear="1">مسح المحادثة</button><span class="note" style="font-size:12px">نسخة ${AI_VER}</span><button type="button" data-aiset="1">إعدادات المساعد</button></div>`;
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
/* closed: the cursor goes back to what opened it, or to the assistant's button when that is gone (it was in a menu) */
let aiFrom=null;
function aiShut(){aiOpen=false;const a=document.activeElement,lost=!a||a===document.body||!!a.closest("#ai-ov");paintAi();
  if(lost){const b=aiFrom&&aiFrom!==document.body&&aiFrom.getClientRects().length?aiFrom:$("#ai-fab");if(b)b.focus({preventScroll:true})}
  aiFrom=null}
function openAi(q,focusId){if(!aiOpen)aiFrom=document.activeElement;aiOpen=true;aiShowSet=false;aiFocus=focusId||"";paintAi();if(q&&aiCfg&&aiCfg.key)aiSend(q);else setTimeout(()=>{const t=$("#ai-text")||$("#ai-key");t&&t.focus()},30)}
document.addEventListener("click",async e=>{
  if(e.target.closest("#ai-fab")){aiOpen?aiShut():openAi();return}
  if(e.target.closest("[data-aiclose]")||e.target.id==="ai-ov"){aiShut();return}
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
  if(e.key==="Escape"&&aiOpen)aiShut()});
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

let qaPick="blue";
const qaBang=s=>/^\s*[!！]+|[!！]+\s*$/.test(s);


let justAdded=0;
const calm=()=>matchMedia("(prefers-reduced-motion: reduce)").matches;
let tickOn=true;try{tickOn=LS0("tickSound")!=="0"}catch(_){}

function tone(seq){try{audioCtx=audioCtx||new (window.AudioContext||window.webkitAudioContext)();if(audioCtx.state==="suspended")audioCtx.resume();const t0=audioCtx.currentTime+.005,v=(pset.vol??80)/100;
  const out=audioCtx.createGain();out.gain.value=v;const lp=audioCtx.createBiquadFilter();lp.type="lowpass";lp.frequency.value=5200;out.connect(lp);lp.connect(audioCtx.destination);
  seq.forEach(([f,d,len,g,f2])=>{[1,2.01].forEach((h,hi)=>{const o=audioCtx.createOscillator(),gg=audioCtx.createGain();o.type="sine";o.frequency.setValueAtTime(f*h,t0+d);if(f2)o.frequency.exponentialRampToValueAtTime(f2*h,t0+d+len);
    const a=g*(hi?.18:1);gg.gain.setValueAtTime(0,t0+d);gg.gain.linearRampToValueAtTime(a,t0+d+.006);gg.gain.exponentialRampToValueAtTime(.0001,t0+d+len);o.connect(gg);gg.connect(out);o.start(t0+d);o.stop(t0+d+len+.02)})})}catch(_){}}
const sndDone=()=>{if(tickOn)tone([[1046.5,0,.22,.16],[1568,.075,.42,.13]])};
const sndUndo=()=>{if(tickOn)tone([[784,0,.16,.09,587]])};
function LS0(k){return localStorage.getItem(k)}
function tick(){sndDone();return;try{audioCtx=audioCtx||new (window.AudioContext||window.webkitAudioContext)();const t0=audioCtx.currentTime;
  [[1320,.0],[1980,.045]].forEach(([f,d])=>{const o=audioCtx.createOscillator(),g=audioCtx.createGain();o.type="triangle";o.frequency.value=f;
    g.gain.setValueAtTime(0,t0+d);g.gain.linearRampToValueAtTime(.09*(pset.vol??80)/100,t0+d+.008);g.gain.exponentialRampToValueAtTime(.0001,t0+d+.16);
    o.connect(g);g.connect(audioCtx.destination);o.start(t0+d);o.stop(t0+d+.18)})}catch(_){}}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function courseNext(c){for(const ch of (c&&c.chapters)||[])for(const l of ch.lessons||[])if(!l.done)return {ch,l};return null}
let chEdit="";
function courseBlock2(t){const chs=t.course.chapters||[];const [d,n]=courseCount(t.course);const nx=courseNext(t.course);
  const pct=n?Math.round(d/n*100):0;
  const head=n?`<div class="c-head"><div class="c-bar"><i style="transform:scaleX(${pct/100})"></i></div><span><b>${pct}%</b> · ${d} من ${n} درس${nx?"":" · خلصت كل الدروس"}</span></div>`:`<p class="c-empty">ضيف الدروس تحت. الفصول اختيارية.</p>`;
  return `<div class="course2">${head}
    ${n&&d===n&&t.status!=="done"?`<div class="next"><b>كل الدروس خلصت.</b> <button class="mini" type="button" data-toggle="${esc(t.id)}">علّم الكورس خلص</button></div>`:""}
    ${chs.map(ch=>{const ld=ch.lessons.filter(l=>l.done).length,all=ch.lessons.length,open=!folded.has("ch:"+ch.id),ed=chEdit===ch.id;
      return `<div class="c-ch ${ld===all&&all?"full":""}">
        <div class="c-ch-h"><button type="button" class="fold" data-fold="ch:${esc(ch.id)}" aria-expanded="${open}">${ARR}<span>${esc(ch.t||"الدروس")}</span></button><span class="c-n">${ld}/${all}</span>
          <button type="button" class="mini" data-chedit="${esc(t.id)}|${esc(ch.id)}">${ed?"تمام":"تعديل"}</button></div>
        ${open||ed?`<div class="c-les">${ed?`<div class="c-l ed"><input class="c-in" data-chname="${esc(t.id)}|${esc(ch.id)}" value="${esc(ch.t)}" aria-label="اسم الفصل"></div>`:""}
          ${ch.lessons.map(l=>ed?`<div class="c-l ed"><input class="c-in" data-lesname="${esc(t.id)}|${esc(ch.id)}|${esc(l.id)}" value="${esc(l.t)}" aria-label="اسم الدرس"><button type="button" class="x" data-lesdel="${esc(t.id)}|${esc(ch.id)}|${esc(l.id)}" aria-label="امسح الدرس">×</button></div>`
            :`<div class="c-lw"><button type="button" class="c-l ${l.done?"on":""} ${nx&&nx.l.id===l.id?"nx":""}" data-les="${esc(t.id)}|${esc(ch.id)}|${esc(l.id)}" aria-pressed="${!!l.done}"><span class="c-box"></span><span class="c-t">${esc(l.t)}</span>${l.done&&l.doneDate?`<small>${esc(fmtShort(l.doneDate))}</small>`:""}</button>${l.done?"":lesTodayBtn(t,ch,l)}</div>`).join("")}
          ${ed?`<div class="c-tools"><form class="inline" data-lesadd2="${esc(t.id)}|${esc(ch.id)}"><input placeholder="درس جديد" maxlength="80" aria-label="درس جديد"><button class="btn" type="submit">+ درس</button></form><button class="mini danger" type="button" data-chdel="${esc(t.id)}|${esc(ch.id)}">امسح الفصل</button></div>`:""}</div>`:""}
      </div>`}).join("")}
    <form class="c-add" data-chadd2="${esc(t.id)}"><input id="chname2-${esc(t.id)}" placeholder="اسم الفصل (اختياري)" maxlength="80" aria-label="اسم الفصل، اختياري">
      <textarea id="chles-${esc(t.id)}" rows="2" placeholder="الدروس أو الفيديوهات: كل واحد في سطر، أو عددهم بس (مثلاً 5)" aria-label="الدروس"></textarea>
      <button class="btn" type="submit">+ دروس</button></form></div>`}
document.addEventListener("click",async e=>{
  const ce=e.target.closest("[data-chedit]");if(ce){const cid=ce.dataset.chedit.split("|")[1];chEdit=chEdit===cid?"":cid;render();
    const f=document.querySelector(`[data-chname$="|${CSS.escape(cid)}"]`);if(f)f.focus();return}
  const ld=e.target.closest("[data-lesdel]");if(ld){const [tid,cid,lid]=ld.dataset.lesdel.split("|");
    await setCourse(tid,c=>{const h=c.chapters.find(x=>x.id===cid);h.lessons=h.lessons.filter(x=>x.id!==lid)});return}
});
document.addEventListener("change",async e=>{const el=e.target;if(!el.dataset)return;
  if(el.dataset.chname){const [tid,cid]=el.dataset.chname.split("|");const v=el.value.trim();if(v)await setCourse(tid,c=>{c.chapters.find(x=>x.id===cid).t=v})}
  if(el.dataset.lesname){const [tid,cid,lid]=el.dataset.lesname.split("|");const v=el.value.trim();if(v)await setCourse(tid,c=>{c.chapters.find(x=>x.id===cid).lessons.find(x=>x.id===lid).t=v})}});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset)return;
  if(f.dataset.lesadd2){e.preventDefault();const [tid,cid]=f.dataset.lesadd2.split("|");const v=f.querySelector("input").value.trim();if(!v)return;
    await setCourse(tid,c=>{c.chapters.find(x=>x.id===cid).lessons.push({id:"l"+sid(),t:v,done:false,doneDate:null})});
    const n=document.querySelector(`[data-lesadd2="${CSS.escape(tid+"|"+cid)}"] input`);if(n)n.focus();return}
  if(f.dataset.chadd2){e.preventDefault();const id=f.dataset.chadd2;const t=tasks.find(x=>x.id===id);if(!t)return;
    const name=document.getElementById("chname2-"+id).value.trim();const raw=document.getElementById("chles-"+id).value.trim();
    const loose=!name&&(((t.course||{}).chapters)||[]).find(x=>!x.t),from=loose?loose.lessons.length:0;
    let names=[];if(/^\d+$/.test(raw)){const k=Math.min(200,+raw);names=[...Array(k)].map((_,i)=>"درس "+(from+i+1))}
    else names=raw.split(/\n|،|,/).map(x=>x.trim()).filter(Boolean).slice(0,200);
    if(!names.length){toast("اكتب الدروس أو عددهم");document.getElementById("chles-"+id).focus();return}
    const base=sid();
    const les=names.map((x,i)=>({id:"l"+base+"_"+i,t:x,done:false,doneDate:null}));
    await setCourse(id,c=>{const g=!name&&c.chapters.find(x=>!x.t);if(g)g.lessons.push(...les);else c.chapters.push({id:"ch"+base,t:name,lessons:les})});
    toast(name?`اتضاف «${name}»: ${names.length} درس`:`اتضاف ${names.length} درس`)}});

let goals=[];
const weekFrom=()=>{const back=(new Date().getDay()+1)%7;return {start:daysAgo(back),left:7-back}};
const goalLabel=g=>(g.name||"").trim()||goalName(g.on);
function goalName(on){const [ty,a,b]=on.split(":");
  if(ty==="area")return AREA[a]||"قسم اتشال";
  if(ty==="kind"){const k=(KINDS[a]||[]).find(x=>x[0]===b);return (k?k[1]:"نوع")+` (${AREA[a]||""})`}
  if(ty==="client")return a;
  if(ty==="task"){const t=tasks.find(x=>x.id===on.slice(5));return t?t.title:"تاسك اتمسح"}
  return on}
function goalMatch(on){const [ty,a,b]=on.split(":");const ar=s=>LEGACY[s.area]?LEGACY[s.area][0]:s.area;
  const kindOf=s=>{if(s.kind!==undefined)return s.kind;const t=tasks.find(x=>x.id===s.taskId);if(t)return t.kind||"";const L=LEGACY[s.area];return L&&L[0]!==s.area?L[1]:""};   // a section from before there were types. The others say nothing about a type
  if(ty==="area")return s=>ar(s)===a;
  if(ty==="kind")return s=>ar(s)===a&&kindOf(s)===b;
  if(ty==="client")return s=>ar(s)==="work"&&(s.client||"")===a;
  if(ty==="task"){const id=on.slice(5);const ids=new Set([id]);let grow=true;while(grow){grow=false;tasks.forEach(t=>{if(t.parentId&&ids.has(t.parentId)&&!ids.has(t.id)){ids.add(t.id);grow=true}})}return s=>ids.has(s.taskId)}
  return ()=>false}
function goalStats(g){const w=weekFrom();const m=sumMin(sessions.filter(s=>s.date>=w.start&&goalMatch(g.on)(s)));const tgt=Math.round((+g.h||0)*60);
  const rest=Math.max(0,tgt-m);return {m,tgt,rest,perDay:rest?Math.ceil(rest/w.left/5)*5:0,pct:tgt?Math.min(100,m/tgt*100):0,left:w.left}}
// «+ هدف» on the focus page asks first: nothing is saved before «احفظ» (#97). The draft survives redraws.
let goalDraft=null;
const goalForm=()=>`<form id="goal-new" class="hint goal-hint"><label>على إيه <select id="gn-on">${goalOptions(goalDraft.on)}</select></label>
  <label>ساعات في الأسبوع <input id="gn-h" type="number" required min="0.5" max="80" step="0.5" value="${esc(goalDraft.h)}"></label>
  <button type="submit" class="btn">احفظ الهدف</button><button type="button" class="btn" data-goalcancel="1">إلغاء</button></form>`;
const goalHours=v=>Math.min(80,Math.max(.5,Math.round((parseFloat(v)||0)*2)/2));
function goalsBox(where){
  if(!goals.length)return where==="focus"?(goalDraft?goalForm():`<div class="hint goal-hint"><span>حط هدف ساعات لكل حاجة في الأسبوع، مثلاً 4 ساعات مذاكرة.</span><button type="button" class="mini" data-goalnew="1">+ هدف</button></div>`):"";
  const rows=goals.map(g=>({g,s:goalStats(g),n:goalLabel(g)}));
  if(where==="today"){
    return `<div class="goal-pills" aria-label="أهداف الأسبوع">${rows.map(({s,n})=>`<button type="button" class="goal-pill ${s.rest?"":"met"}" data-goto="focus" title="${esc(n)}: ${fmtMin(s.m)} من ${fmtMin(s.tgt)} الأسبوع ده">
      <span class="gp-n">${esc(clip(n,18))}</span><span class="gp-bar"><i style="width:${s.pct}%"></i></span><span class="gp-v">${s.rest?`${(s.m/60).toFixed(s.m%60?1:0)}/${+(s.tgt/60).toFixed(1)} س`:"✓"}</span></button>`).join("")}</div>`}
  const w=weekFrom();
  return `<section class="section"><h2>أهداف الأسبوع<small>${w.left===1?"آخر يوم في الأسبوع":`فاضل ${w.left} أيام`}</small></h2><div class="goals">
    ${rows.map(({s,n})=>`<div class="goal ${s.rest?"":"met"}"><div class="g-top"><span class="g-n">${esc(n)}</span><span class="g-v"><b>${fmtMin(s.m)}</b> من ${fmtMin(s.tgt)}</span></div>
      <div class="g-bar"><i style="transform:scaleX(${s.pct/100})"></i></div>
      <div class="g-sub">${s.rest?`فاضل ${fmtMin(s.rest)}${s.left>1?`، يعني حوالي ${fmtMin(s.perDay)} في اليوم`:" النهارده"}`:"وصلت للهدف ✓"}</div></div>`).join("")}
    <div class="flinks" style="padding:4px 0 0"><button type="button" data-goto-goals="1">عدّل الأهداف</button></div></div></section>`}
function goalOptions(sel){const o=[];
  o.push(`<optgroup label="قسم كامل">${AREAS.map(([k,n])=>`<option value="area:${esc(k)}">${esc(n)}</option>`).join("")}</optgroup>`);
  const ks=AREAS.flatMap(([k,n])=>(KINDS[k]||[]).map(([kk,nn])=>`<option value="kind:${esc(k)}:${kk}">${esc(nn)} (${esc(n)})</option>`));
  if(ks.length)o.push(`<optgroup label="نوع">${ks.join("")}</optgroup>`);
  const cl=[...new Set(tasks.filter(t=>t.area==="work"&&t.client).map(t=>t.client))];
  if(cl.length)o.push(`<optgroup label="عميل">${cl.map(c=>`<option value="client:${esc(c)}">${esc(c)}</option>`).join("")}</optgroup>`);
  const big=tasks.filter(t=>!t.parentId&&t.status!=="done"&&t.area!=="work"&&(t.course||subsOf(t.id).length||t.area==="side"));
  if(big.length)o.push(`<optgroup label="مشروع أو كورس">${big.map(t=>`<option value="task:${esc(t.id)}">${esc(clip(t.title,40))}</option>`).join("")}</optgroup>`);
  let h=o.join("");if(sel&&!h.includes(`value="${esc(sel)}"`))h=`<option value="${esc(sel)}">${esc(goalName(sel))}</option>`+h;
  return h.replace(`value="${esc(sel)}"`,`value="${esc(sel)}" selected`)}
function goalsSetHtml(){
  return setSec("goals","الأهداف","أهداف الساعات",`${goals.map((g,i)=>`<div class="set-row set-ed goal-ed"><input type="text" class="g-name" data-goalname="${i}" value="${esc(g.name||"")}" maxlength="40" placeholder="${esc(goalName(g.on))}" aria-label="اسم الهدف"><span class="g-on">بيتحسب من</span><select data-goalon="${i}" aria-label="بيتحسب من إيه">${goalOptions(g.on)}</select>
      <label class="g-h"><input type="number" min="0.5" max="80" step="0.5" value="${esc(g.h)}" data-goalh="${i}" aria-label="ساعات في الأسبوع"> ساعة</label>
      <button type="button" class="x" data-goaldel="${i}" aria-label="امسح الهدف">×</button></div>`).join("")}<div class="set-add"><button type="button" class="mini" data-goaladd="1">+ هدف</button></div>`,
    {id:"goals-set",small:"في الأسبوع",note:"اكتب اسم الهدف زي ما تحب، واختار هو بيتحسب من أنهي قسم أو نوع أو عميل أو مشروع أو كورس. الوقت بيتحسب من جلسات التركيز، والأسبوع بيبدأ السبت."})}
async function saveGoals(){try{await db.collection("config").doc("goals").set({items:goals});toast("اتحفظ ✓");return true}catch(_){toast("ماتحفظش، جرّب تاني");return false}}
document.addEventListener("click",e=>{
  if(e.target.closest("[data-goalnew]")){goalDraft={on:"area:"+AREAS[0][0],h:3};render();const f=$("#gn-on");if(f)f.focus();return}
  if(e.target.closest("[data-goalcancel]")){goalDraft=null;render();const b=$("[data-goalnew]");if(b)b.focus()}});
document.addEventListener("input",e=>{if(!goalDraft)return;if(e.target.id==="gn-on")goalDraft.on=e.target.value;if(e.target.id==="gn-h")goalDraft.h=e.target.value});
document.addEventListener("submit",async e=>{if(e.target.id!=="goal-new")return;e.preventDefault();
  const draft=goalDraft,g={id:"g"+sid(),name:"",on:$("#gn-on").value,h:goalHours($("#gn-h").value)};goals.push(g);goalDraft=null;render();
  if(!await saveGoals()){goals=goals.filter(x=>x!==g);goalDraft=draft;render();return}
  const b=$("[data-goto-goals]");if(b)b.focus()});
document.addEventListener("click",async e=>{
  if(e.target.closest("[data-goto-goals]")){view="settings";setDraft=null;setTabs();render();
    const s=document.getElementById("goals-set"),k=s&&s.closest("[data-setsec]");if(k)setGo(k.dataset.setsec);else if(s)s.scrollIntoView({block:"start"});return}
  const a=e.target.closest("[data-goaladd]");if(a){const used=new Set(goals.map(g=>g.on));const pick=AREAS.map(x=>"area:"+x[0]).find(x=>!used.has(x))||"area:"+AREAS[0][0];
    goals.push({id:"g"+sid(),name:"",on:pick,h:3});render();await saveGoals();const l=[...document.querySelectorAll("[data-goalname]")].pop();if(l)l.focus();return}
  const d=e.target.closest("[data-goaldel]");if(d){goals.splice(+d.dataset.goaldel,1);render();await saveGoals();return}});
document.addEventListener("change",async e=>{const t=e.target;if(!t.dataset)return;
  if(t.dataset.goalon!==undefined){goals[+t.dataset.goalon].on=t.value;await saveGoals();render()}
  if(t.dataset.goalname!==undefined){goals[+t.dataset.goalname].name=t.value.trim().slice(0,40);await saveGoals();render()}
  if(t.dataset.goalh!==undefined){const v=goalHours(t.value);goals[+t.dataset.goalh].h=v;await saveGoals();render()}});

let arFrom=-1;
document.addEventListener("dragstart",e=>{const g=e.target.closest&&e.target.closest("[data-ardrag]");if(!g)return;arFrom=+g.dataset.ardrag;
  e.dataTransfer.effectAllowed="move";try{e.dataTransfer.setData("text/plain",String(arFrom))}catch(_){}
  const row=g.closest(".ar");if(row){row.classList.add("dragging");try{e.dataTransfer.setDragImage(row,20,20)}catch(_){}}});
document.addEventListener("dragover",e=>{if(arFrom<0)return;const r=e.target.closest&&e.target.closest(".ar");if(!r)return;e.preventDefault();
  document.querySelectorAll(".ar.over").forEach(x=>x!==r&&x.classList.remove("over"));r.classList.add("over")});
document.addEventListener("dragend",()=>{arFrom=-1;document.querySelectorAll(".ar.over,.ar.dragging").forEach(x=>x.classList.remove("over","dragging"))});
document.addEventListener("drop",e=>{if(arFrom<0||!setDraft)return;const r=e.target.closest&&e.target.closest(".ar");if(!r)return;e.preventDefault();
  const to=+r.dataset.ari,from=arFrom;arFrom=-1;if(to===from){render();return}
  const it=setDraft.list.splice(from,1)[0];setDraft.list.splice(to,0,it);setDraft.ask=-1;render();queueSave()});
document.addEventListener("input",e=>{const t=e.target;if(t.dataset&&t.dataset.skind)t.size=Math.max(3,[...t.value].length)});

const APP_DEFAULT="دفتر مالك";let appName="";const TITLE_TAIL=document.title.replace(APP_DEFAULT,"");
function applyAppName(){const n=(appName||"").trim()||APP_DEFAULT;const h=document.getElementById("app-name");if(h)h.textContent=n;document.title=n+TITLE_TAIL;if(loaded)routeTitle();
  const m=document.querySelector('meta[name="apple-mobile-web-app-title"]');if(m)m.content=n}
function appSetHtml(){
  return `<label class="set-row">${setText("اسم الدفتر","بيظهر فوق وفي اسم التاب.")}<input type="text" id="app-name-in" value="${esc(appName||APP_DEFAULT)}" maxlength="30" aria-label="اسم الدفتر"></label>`
  +setRow("الألوان","بتتحفظ على الجهاز ده.",`<div class="set-seg">${[["sage","ميرمية"],["sand","رمل"]].map(([k,t])=>`<button type="button" data-look-set="${esc(k)}" aria-pressed="${lookGet()===k}">${t}</button>`).join("")}</div>`)
  +setRow("المظهر","",`<div class="set-seg">${[["auto","تلقائي"],["light","فاتح"],["dark","غامق"]].map(([k,t])=>`<button type="button" data-theme-set="${esc(k)}" aria-pressed="${themeGet()===k}">${t}</button>`).join("")}</div>`)
  +setRow("لون الغامق","بيبان لما الدفتر يبقى غامق.",`<div class="set-seg">${[["black","أسود"],["graphite","جرافيت"]].map(([k,t])=>`<button type="button" data-dark-set="${esc(k)}" aria-pressed="${darkGet()===k}">${t}</button>`).join("")}</div>`)
  +`<div class="set-row"><label class="set-t" for="snd-on"><span>صوت لما أعلّم على تاسك</span></label><button type="button" class="mini" data-sndtest="1">اسمعه</button><input type="checkbox" role="switch" class="swt" id="snd-on" ${tickOn?"checked":""}></div>`
  +setRow("تفاصيل التاسك على الشاشات الكبيرة","",`<select id="dock-sel" aria-label="تفاصيل التاسك"><option value="side" ${detailMode!=="popup"?"selected":""}>لوحة في الجنب</option><option value="popup" ${detailMode==="popup"?"selected":""}>نافذة منبثقة</option></select>`,"dk-set")
  +setRow("الجولة التعريفية","لو مش فاكر القوايم بتعمل إيه.",`<button type="button" class="mini" data-tour="1">ابدأ الجولة</button>`)}
function menuSetHtml(){
  return MN_OPT.map(([k,t])=>setSwitch(t,"",`id="mn-${esc(k)}" data-mn="${esc(k)}"`,!mnHidden(k))).join("")
  +setSwitch("المحتوى","فيديوهاتك وسكريبتاتها.",'id="mn-content"',!mnHidden("content"))
  +setSwitch("العادات","جدول شهري للروتين والصلوات.",'id="hb-on"',hbOn)
  +setSwitch("الفلوس","الدخل والمصاريف لكل شهر وملخص السنة.",'id="mny-on"',mnyOn)
  +setSwitch("العد التنازلي","باقي كام يوم على حاجة مستنيها.",'id="cdn-on"',cdnOn)}
document.addEventListener("change",async e=>{if(e.target.id!=="app-name-in")return;const v=e.target.value.trim()||APP_DEFAULT;appName=v;applyAppName();
  try{await db.collection("config").doc("app").update({name:v});toast("اتحفظ ✓")}catch(_){toast("ماتحفظش، جرّب تاني")}});

// ---------- markdown → html (small, safe: everything is escaped first)
// 12 Dec (review 1.8): code spans and the tags of links / wikilinks are set aside (\0n\0) before the emphasis and #tag rules run,
// then put back. A page name or an address never holds a set-aside piece ([^\0]), so nothing set aside lands inside an attribute. Before, those rules also fired inside data-wl="…" and href="…" and the #tag rule put raw quotes in them.
