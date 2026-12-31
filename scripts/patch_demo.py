# demo copy for friends (daftar-malek/demo/): no GitHub, no real data. Everything lives in the visitor's own browser
# (localStorage, prefix demo:), seeded once with made-up sample tasks. Malek's data repo is never touched.
import sys, json, time
src = open(sys.argv[1], encoding="utf8").read()
def rep(old, new, count=1):
    global src
    n = src.count(old)
    if n != count: sys.exit("%s: expected %d match(es), found %d: %s" % (__file__.rsplit("/", 1)[-1], count, n, old[:80]))
    src = src.replace(old, new)
n = src.count("localStorage.")
if n <= 10: sys.exit("%s: expected more than 10 localStorage. uses, found %d" % (__file__.rsplit("/", 1)[-1], n))
src = src.replace("localStorage.", "LS.")
rep('<script id="look">\n', '''<script id="look">
const LS=(()=>{const k=x=>"demo:"+x;return{getItem:x=>localStorage.getItem(k(x)),setItem:(x,v)=>localStorage.setItem(k(x),v),removeItem:x=>localStorage.removeItem(k(x))}})();
''')
rep('<title>دفتر مالك</title>', '<title>دفتري (تجربة)</title>')
rep('<meta name="apple-mobile-web-app-title" content="دفتر مالك">', '<meta name="apple-mobile-web-app-title" content="دفتري">')
rep('const APP_DEFAULT="دفتر مالك";', 'const APP_DEFAULT="دفتري";')
rep('<b id="app-name">دفتر مالك</b>', '<b id="app-name">دفتري</b>')
i = src.index("  </header>") + len("  </header>")
src = src[:i] + '''
  <div class="test-flag demo-flag">نسخة تجربة: التسكات اللي هنا أمثلة، وأي حاجة تعملها بتتحفظ في متصفحك انت بس. محدش غيرك بيشوفها. <button type="button" class="h-link" data-demoreset="1">ابدأ من الأول</button></div>''' + src[i:]
rep('''  else{const cfg=ghLoad(GH_CFG_KEY);
    if(!cfg||!cfg.token){ghConnectView("");return}
    db=new GitHubDB(cfg);$("#foot").hidden=false;setSync("busy","بيحمّل…");}''', '''  else{db=new LocalDB();}''')
# no GitHub row in settings
a = src.index('    setRow("GitHub",'); b = src.index("\n", a) + 1
src = src[:a] + src[b:]
d = lambda n: time.strftime("%Y-%m-%d", time.localtime(time.time() + n * 86400))
local = r'''
class LocalDB{
  constructor(){this.subs={};if(!LS.getItem("seeded")){const S=DEMO_SEED();Object.entries(S).forEach(([c,docs])=>this.save(c,docs));LS.setItem("seeded","1")}
    // 30 Oct: more examples (steps planned today, a done red task, a late one, a project); added next to what's there, nothing is replaced
    if(!LS.getItem("seeded2")){Object.entries(DEMO_EXTRA()).forEach(([c,docs])=>{const cur=this.load(c);Object.keys(docs).forEach(id=>{if(!(id in cur))cur[id]=docs[id]});this.save(c,cur)});LS.setItem("seeded2","1")}}
  load(c){try{return JSON.parse(LS.getItem("db:"+c)||"{}")}catch(_){return {}}}
  save(c,docs){try{LS.setItem("db:"+c,JSON.stringify(docs))}catch(_){}}
  emit(c){(this.subs[c]||[]).forEach(s=>setTimeout(()=>this.deliver(c,s),0))}
  deliver(c,s){const docs=this.load(c);
    if(s.docId){const x=docs[s.docId];s.fn({id:s.docId,exists:!!x,data:()=>x?JSON.parse(JSON.stringify(x)):undefined});return}
    let ids=Object.keys(docs);if(s.where){const [k,op,v]=s.where;ids=ids.filter(id=>{const x=docs[id][k];return op===">="?x>=v:op==="=="?x===v:op==="<="?x<=v:true})}
    s.fn({docs:ids.map(id=>({id,exists:true,data:()=>JSON.parse(JSON.stringify(docs[id]))}))})}
  sub(c,s){(this.subs[c]=this.subs[c]||[]).push(s);setTimeout(()=>this.deliver(c,s),0);return()=>{this.subs[c]=this.subs[c].filter(x=>x!==s)}}
  op(c,id,fn){const docs=this.load(c);fn(docs);this.save(c,docs);this.emit(c);return Promise.resolve()}
  collection(c){const self=this;return{
    doc:id=>({set:d=>self.op(c,id,x=>{x[id]=JSON.parse(JSON.stringify(d))}),update:d=>self.op(c,id,x=>{x[id]=Object.assign(x[id]||{},JSON.parse(JSON.stringify(d)))}),patch:(d,how,empty)=>self.op(c,id,x=>{x[id]=docPatch(x[id],docPatchOp(d,how,empty))}),delete:()=>self.op(c,id,x=>{delete x[id]})}),
    onSnapshot:(fn,err)=>self.sub(c,{fn,err}),where:(k,op,v)=>({onSnapshot:(fn,err)=>self.sub(c,{fn,err,where:[k,op,v]})})}}
  doc(path){const [c,id]=path.split("/");return{onSnapshot:(fn,err)=>this.sub(c,{fn,err,docId:id})}}
}
function DEMO_SEED(){const d=n=>ymd(new Date(Date.now()+n*864e5)),now=Date.now();let i=0;
  const T=(title,area,pri,o={})=>["t"+(++i),{title,area,kind:o.kind||"",pri,client:o.client||"",stage:"",due:o.due||"",notes:o.notes||"",status:o.done?"done":"open",planDate:o.plan||"",createdAt:now-(50-i)*36e5,doneAt:o.done?now-o.done*864e5:null,doneDate:o.done?d(-o.done):null,...(o.parentId?{parentId:o.parentId}:{}),...(o.repeat?{repeat:o.repeat}:{}),...(o.course?{course:o.course}:{}),...(o.book?{book:o.book}:{})}];
  const tasks=Object.fromEntries([
    T("تسليم فيديو الإعلان للعميل","work","red",{client:"شركة النور",plan:d(0),due:d(1)}),
    T("تعديلات فيديو اللاندينج","work","blue",{client:"استوديو سما",plan:d(0)}),
    T("اكتب اسكريبت الفيديو الجاي","content","blue",{kind:"script",plan:d(0)}),
    T("موقع البورتفوليو","side","blue",{notes:"الهدف: موقع بسيط فيه أحسن 10 شغلانات."}),
    T("كورس موشن جرافيك","study","blue",{course:{chapters:[{id:"c1",t:"الفصل الأول",lessons:[1,2,3,4].map(n=>({id:"l1"+n,t:"درس "+n,done:n<3,doneDate:n<3?d(-2):null}))},{id:"c2",t:"الفصل التاني",lessons:[1,2,3].map(n=>({id:"l2"+n,t:"درس "+n,done:false,doneDate:null}))}]}}),
    T("الجيم","personal","blue",{kind:"health",repeat:{days:[0,2,4,6]}}),
    T("مشوار البنك","personal","black",{kind:"family"}),
    T("رتّب ملفات المشاريع القديمة","side","black"),
    T("فيديو المنيو","work","blue",{client:"شركة النور",done:1}),
    T("تصوير ريلز المطعم","content","blue",{kind:"shoot",done:2}),
    T("العادات الذرية","study","blue",{book:{total:320,page:85,author:"جيمس كلير",log:[{d:d(-3),from:40,to:62},{d:d(-1),from:62,to:85}]}}),
  ]);
  const pid="t4";[["اختار الشغل اللي هيتعرض","red"],["صمم الصفحة الرئيسية","blue"],["ارفعه على النت","blue"]].forEach(([t,p],k)=>{tasks["t"+(++i)]={title:t,area:"side",kind:"",pri:p,client:"",stage:"",due:"",notes:"",status:k===0?"done":"open",planDate:"",createdAt:now-k*1000,doneAt:k===0?now-864e5:null,doneDate:k===0?d(-1):null,parentId:pid}});
  return {tasks,
    notes:{n1:{text:"جرّب «✦ المساعد»: قوله «صحيت 10 الصبح وقدامي 8 ساعات رتّبلي اليوم».",area:"",review:false,resolved:false,by:"claude",d:d(0),createdAt:now},
      n2:{text:"اشتراك الأدوبي بيتجدد أول الشهر، افتكر تراجع الكارت.",area:"",labels:["مالي"],review:false,resolved:false,by:"malek",d:d(-1),createdAt:now-864e5},
      n3:{text:"أفكار ريلز: قبل وبعد الإيديت، أخطاء المونتيرين الجداد، أدوات ببلاش.",area:"content",labels:["أفكار"],review:false,resolved:false,by:"malek",d:d(-2),createdAt:now-2*864e5}},
    meetings:{m1:{title:"ميتنج مع العميل",date:d(1),time:"17:00",calId:"",createdAt:now}},
    clients:{c1:{name:"شركة النور",mode:"package",target:8,since:d(-10),createdAt:now}},
    focus:{f1:{taskId:"t1",title:"تسليم فيديو الإعلان للعميل",area:"work",client:"شركة النور",min:50,date:d(0),at:now-3600e3},f2:{taskId:"t9",title:"فيديو المنيو",area:"work",client:"شركة النور",min:90,date:d(-1),at:now-864e5}},
    routine:{}}}
function DEMO_EXTRA(){const d=n=>ymd(new Date(Date.now()+n*864e5)),now=Date.now();let k=0;
  const X=(id,title,area,pri,o={})=>[id,{title,area,kind:o.kind||"",pri,client:o.client||"",stage:"",due:o.due||"",notes:o.notes||"",status:o.done!=null?"done":"open",planDate:o.plan||"",createdAt:now-(++k)*6e4,doneAt:o.done!=null?now-o.done*864e5:null,doneDate:o.done!=null?d(-o.done):null,...(o.parentId?{parentId:o.parentId}:{}),...(o.long?{long:true}:{})}];
  return {tasks:Object.fromEntries([
    X("x1","فيديو يوتيوب: 5 أخطاء في المونتاج","content","blue",{kind:"edit",due:d(4),notes:"افتحه: الخطوات جوه التاسك، وأي تعديل بيتحفظ لوحده."}),
    X("x2","اكتب الاسكريبت","content","blue",{parentId:"x1",done:1}),
    X("x3","صوّر الفيديو","content","red",{parentId:"x1",plan:d(0)}),
    X("x4","المونتاج","content","blue",{parentId:"x1"}),
    X("x5","اعمل الثمبنيل","content","black",{parentId:"x1"}),
    X("x6","بوستر العرض","work","red",{client:"استوديو سما",plan:d(0),done:0}),
    X("x7","ابعت الفاتورة لشركة النور","work","red",{client:"شركة النور",due:d(-2),plan:d(-2)}),
    X("x8","إطلاق قناة اليوتيوب","side","blue",{long:true,notes:"مشروع طويل: بيظهر في «المشاريع»."}),
    X("x9","اختار اسم القناة","side","blue",{parentId:"x8",done:3}),
    X("x10","صمم اللوجو والبانر","side","blue",{parentId:"x8",plan:d(1)}),
    X("x11","أول 3 فيديوهات","side","black",{parentId:"x8"}),
    X("x12","اتصل بالسباك","personal","black",{plan:d(1)}),
  ])}}
document.addEventListener("click",e=>{const b=e.target.closest("[data-demoreset]");if(!b)return;
  if(b.dataset.sure!=="1"){b.dataset.sure="1";b.textContent="متأكد؟ هيتمسح كل اللي عملته";return}
  Object.keys(localStorage).filter(k=>k.startsWith("demo:")).forEach(k=>localStorage.removeItem(k));location.reload()});
'''
rep("/* ===== storage on GitHub =====", local + "/* ===== storage on GitHub =====")
src = src.replace(".test-flag{", ".demo-flag .h-link{margin-inline-start:6px}\n.test-flag{", 1) if ".test-flag{" in src else src.replace("</style>", ".test-flag{font-size:13px;background:var(--accent-soft);color:var(--accent);border-radius:8px;padding:7px 10px}\n</style>", 1)
src = src.replace("%232747A0", "%2318A058").replace("%231B3478", "%23117040")
# the shared assistant: an Apps Script on Malek's account holds his key and a daily cap; friends need no key
import os
u = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "appscript", "demo_url.txt")
DEMO_AI_URL = open(u).read().strip() if os.path.exists(u) else ""
rep('''let aiCfg=null;try{aiCfg=JSON.parse(LS.getItem(AI_KEY)||"null")}catch(_){}''', '''let aiCfg=null;try{aiCfg=JSON.parse(LS.getItem(AI_KEY)||"null")}catch(_){}
const DEMO_AI_URL=''' + json.dumps(DEMO_AI_URL) + ''';if(!(aiCfg&&aiCfg.key)&&DEMO_AI_URL)aiCfg={prov:"proxy",url:DEMO_AI_URL,key:"proxy",model:"auto",models:[]};''')
# first visit: a short welcome — your name, and start with examples or empty
welcome = r"""
function demoWelcome(){if(LS.getItem("welcomed"))return;const w=document.createElement("div");w.className="welcome";w.setAttribute("role","dialog");w.setAttribute("aria-modal","true");w.setAttribute("aria-labelledby","wl-h");
  w.innerHTML=`<form class="wl-card" id="wl-form"><div class="wl-top"><span class="wl-logo" aria-hidden="true"><svg width="28" height="28" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3.5h9l3 3v14H6z"/><path d="M15 3.5v3h3M9 12h6M9 15.5h6"/></svg></span><h2 id="wl-h">فضّي دماغك هنا</h2></div>
    <ul class="wl-steps" aria-label="الدفتر بيشتغل إزاي"><li><span aria-hidden="true"><svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M5 12h14"/></svg></span>اكتب</li><li><span aria-hidden="true"><svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m6 12.5 4 4 8-9"/></svg></span>علّم</li><li><span aria-hidden="true"><svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="13.5" r="7"/><path d="M12 10v3.8l2.2 1.4M9.5 3h5"/></svg></span>ركّز</li></ul>
    <label>اسمك<input id="wl-name" maxlength="20" placeholder="مثلاً: سارة" autocomplete="given-name"></label>
    <div class="wl-pick" role="radiogroup" aria-label="تبدأ إزاي">
      <label class="wl-opt"><input type="radio" name="wl-start" value="samples" checked><span aria-hidden="true"><svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6.5h11M9 12h11M9 17.5h11"/><circle cx="4.7" cy="6.5" r=".9"/><circle cx="4.7" cy="12" r=".9"/><circle cx="4.7" cy="17.5" r=".9"/></svg></span><b>بأمثلة</b></label>
      <label class="wl-opt"><input type="radio" name="wl-start" value="empty"><span aria-hidden="true"><svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3.5h9l3 3v14H6z"/><path d="M15 3.5v3h3"/></svg></span><b>فاضي</b></label></div>
    <button class="btn primary" type="submit">يلا نبدأ</button></form>`;
  document.body.appendChild(w);setTimeout(()=>{const n=document.getElementById("wl-name");if(n)n.focus()},50);
  w.querySelector("form").addEventListener("submit",async e=>{e.preventDefault();const nm=document.getElementById("wl-name").value.trim();const st=w.querySelector('input[name="wl-start"]:checked').value;
    if(st==="empty")["tasks","notes","meetings","clients","focus","routine"].forEach(c=>LS.setItem("db:"+c,"{}"));
    LS.setItem("welcomed","1");if(nm)await db.collection("config").doc("app").set({name:"دفتر "+nm});location.reload()})}
setTimeout(demoWelcome,0);
setTimeout(()=>{if(LS.getItem("welcomed")&&!LS.getItem("toured")&&typeof startTour==="function"){LS.setItem("toured","1");startTour()}},900);
"""
rep("/* ===== storage on GitHub =====", welcome + "/* ===== storage on GitHub =====")
src = src.replace(".test-flag{", """.welcome{position:fixed;inset:0;z-index:90;background:var(--ct-scrim);display:grid;place-items:center;padding:16px}
.wl-card{background:var(--sheet);color:var(--ink);border-radius:16px;padding:22px 20px;max-width:420px;width:100%;display:flex;flex-direction:column;gap:14px;box-shadow:0 20px 60px rgba(0,0,0,.25)}
.wl-top{display:flex;flex-direction:column;align-items:center;gap:12px;padding-top:6px}
.wl-logo{width:56px;height:56px;border-radius:16px;background:var(--logo);color:var(--ct-on-accent);display:grid;place-items:center}
.wl-card h2{margin:0;font-size:26px;font-weight:700;text-align:center}
.wl-steps{display:flex;gap:8px;margin:0;padding:0;list-style:none}
.wl-steps li{flex:1;display:flex;flex-direction:column;align-items:center;gap:8px;font-size:15px;font-weight:600}
.wl-steps li span{width:52px;height:52px;border-radius:50%;background:var(--accent-soft);color:var(--accent);display:grid;place-items:center}
.wl-card label{display:flex;flex-direction:column;gap:6px;font-size:15px;color:var(--muted);font-weight:600}
.wl-card input#wl-name{font:inherit;font-size:17px;font-weight:500;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:12px 14px;min-height:48px;box-sizing:border-box}
.wl-pick{display:flex;flex-direction:row;gap:10px}
.wl-opt{position:relative;flex:1;flex-direction:column!important;align-items:center;gap:8px!important;border:1.5px solid var(--line);border-radius:14px;padding:16px 8px!important;cursor:pointer;font-size:15px;color:var(--ink)!important;background:var(--sheet)}
.wl-opt input{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:pointer}
.wl-opt span{color:var(--muted);display:grid}
.wl-opt:has(input:checked){border-color:var(--accent);background:var(--accent-soft)}.wl-opt:has(input:checked) span{color:var(--accent)}
.wl-opt:has(input:focus-visible){box-shadow:0 0 0 2px var(--accent)}
.wl-card .btn{align-self:stretch;justify-content:center;padding:14px;min-height:50px;font-size:17px;font-weight:700}
.test-flag{""", 1)
# the assistant in the demo talks to whoever is using it, not to Malek
for a, b in [("انت «المساعد» جوه دفتر مالك. مالك فيديو إيديتور وموشن ديزاينر في مصر.", "انت «المساعد» جوه دفتر تسكات شخصي. صاحب الدفتر بيستخدمه ينظّم شغله ويومه."),
             ("كلامك لمالك", "كلامك لصاحب الدفتر"), ("مالك هو اللي هيوافق", "صاحب الدفتر هو اللي هيوافق"), ("لو مالك قال", "لو صاحب الدفتر قال")]:
    if a in src: src = src.replace(a, b)
# nor is it told how Malek's days go (#87). «عرّف المساعد بنفسك» in Settings is the place for that
rep("- شغل العملاء (القسم work) أولوية أولى لما اليوم يتزنق.\n", "")
rep("- معاد نومه مش ثابت، فخطة اليوم بتتبني", "- خطة اليوم بتتبني")

open(sys.argv[2], "w", encoding="utf8").write(src); print("ok")
