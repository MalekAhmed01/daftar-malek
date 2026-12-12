# 30 Nov 2026: each person can hide the «المحتوى» section from the menu (Settings > الدفتر). It is shown by default, and hiding never deletes
# anything: the videos and scripts stay saved, and the task section called «محتوى» is a different thing and is not affected.
# Saved per account in config/menu = {"hidden":["content"]} (in the beta that is the person's own account). Test: tests/t_menu.py.

before_section(r"""let menuHide=new Set();
const mnHidden=k=>menuHide.has(k);
function mnApply(d){
  const x=d&&d.exists&&d.data?d.data():null,h=x&&Array.isArray(x.hidden)?x.hidden.filter(k=>typeof k==="string"):[];
  menuHide=new Set(h);
  if(view==="content"&&mnHidden("content"))goView("today");else render();
}
{const _mnGo=goView;goView=function(k){if(k==="content"&&mnHidden("content"))k="today";return _mnGo.call(this,k)}}
document.addEventListener("change",async e=>{
  if(!e.target||e.target.id!=="mn-content")return;
  if(e.target.checked)menuHide.delete("content");else menuHide.add("content");
  render();
  try{await db.collection("config").doc("menu").set({hidden:[...menuHide]})}catch(_){toast("ماتحفظش، جرّب تاني")}
});""")

# the three places the menu lists «المحتوى» (side menu, phone «المزيد», collapsed rail)
rep('''${it("content","content",NI.content,"المحتوى")}''', '''${mnHidden("content")?"":it("content","content",NI.content,"المحتوى")}''')
rep('''${it("content",NI.content,"المحتوى",0)}''', '''${mnHidden("content")?"":it("content",NI.content,"المحتوى",0)}''')
rep('''${it("content","content","المحتوى",0)}''', '''${mnHidden("content")?"":it("content","content","المحتوى",0)}''')

# a link straight to the section while it is hidden goes to a normal page
rep('''"notes","content","week"].includes(v))view=v;''', '''"notes","content","week"].includes(v)&&!(v==="content"&&mnHidden("content")))view=v;''')

# loads with the other per-account config
rep('''db.doc("config/team").onSnapshot(''', '''db.doc("config/menu").onSnapshot(mnApply);db.doc("config/team").onSnapshot(''')

# the option, in Settings > الدفتر
rep('''  <div class="srow"><span>مش فاكر القوايم بتعمل إيه؟</span>''', '''  <div class="srow"><label class="sw"><input type="checkbox" id="mn-content" ${mnHidden("content")?"":"checked"}> اظهر «المحتوى» في القايمة</label></div><div class="note">لو شيلته، الفيديوهات والسكريبتات بتفضل محفوظة ومش بتتمسح، وتقدر ترجّعه من هنا في أي وقت.</div>
  <div class="srow"><span>مش فاكر القوايم بتعمل إيه؟</span>''')
