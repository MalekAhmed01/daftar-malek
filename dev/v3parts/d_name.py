# The notebook's name is a setting (config/app {name}), so anyone can make it theirs. Default stays «دفتر مالك».
rep('''      <h1>دفتر مالك</h1>''', '''      <h1 id="app-name">دفتر مالك</h1>''')
before_section(r"""const APP_DEFAULT="دفتر مالك";let appName="";const TITLE_TAIL=document.title.replace(APP_DEFAULT,"");
function applyAppName(){const n=(appName||"").trim()||APP_DEFAULT;const h=document.getElementById("app-name");if(h)h.textContent=n;document.title=n+TITLE_TAIL;
  const m=document.querySelector('meta[name="apple-mobile-web-app-title"]');if(m)m.content=n}
function appSetHtml(){return `<section class="section"><h2>الدفتر</h2><div class="sets"><div class="srow"><label for="app-name-in" style="font-size:14px;color:var(--muted)">الاسم</label>
  <input type="text" id="app-name-in" value="${esc(appName||APP_DEFAULT)}" maxlength="30" aria-label="اسم الدفتر"></div><div class="note">بيظهر فوق وفي اسم التاب.</div></div></section>`}
document.addEventListener("change",async e=>{if(e.target.id!=="app-name-in")return;const v=e.target.value.trim()||APP_DEFAULT;appName=v;applyAppName();
  try{await db.collection("config").doc("app").set({name:v});toast("اتحفظ ✓")}catch(_){toast("ماتحفظش، جرّب تاني")}});
""")
rep('''  db.doc("config/goals").onSnapshot(''', '''  db.doc("config/app").onSnapshot(d=>{appName=d.exists?(d.data().name||""):"";applyAppName()},()=>{});
  db.doc("config/goals").onSnapshot(''')
rep('''  return `<section class="section"><h2>الأقسام وأنواعها</h2><div class="sets">${areasHtml}''', '''  return appSetHtml()+`<section class="section"><h2>الأقسام وأنواعها</h2><div class="sets">${areasHtml}''')
