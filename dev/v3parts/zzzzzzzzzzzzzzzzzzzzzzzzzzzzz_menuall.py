# 9 Dec 2026: every optional section can be hidden from the menu (same config/menu.hidden as «المحتوى»). Default = everything shown, so the author's
import json
# menu is unchanged; a new account can keep it small. Hiding never deletes data. Test: tests/t_menuall.py.
MN_OPT=[["clients","العملاء"],["proj","المشاريع"],["focus","تركيز"],["notes","النوتس"],["week","الأسبوع"],["journal","يوميات"],["files","ملفات"]]
rep('''const it=(k,ic,name,n)=>`<button type="button" class="nv" data-nav="${k}" ${cur===k?'aria-current="page"':""} ${rail?''','''const it=(k,ic,name,n)=>mnHidden(k)?"":`<button type="button" class="nv" data-nav="${k}" ${cur===k?'aria-current="page"':""} ${rail?''')
rep('''const it=(k,ic,name,n)=>`<button type="button" class="nv" data-nav="${k}" ${cur===k?'aria-current="page"':""}><span class="ni">${ic}''','''const it=(k,ic,name,n)=>mnHidden(k)?"":`<button type="button" class="nv" data-nav="${k}" ${cur===k?'aria-current="page"':""}><span class="ni">${ic}''')
rep('''const it=(key,nav,ic,name)=>`<button type="button" class="rl"''','''const it=(key,nav,ic,name)=>mnHidden(key)?"":`<button type="button" class="rl"''')
before_section(r"""const MN_OPT=%s;
const MN_TAB={focus:"focus",notes:"notes",proj:"projects"};
function mnTabs(){document.querySelectorAll('[role="tab"][data-view]').forEach(b=>{const v=b.dataset.view;b.hidden=!!(MN_OPT.some(o=>o[0]===v)&&mnHidden(v))})}
{const _mnR=render;render=function(){try{mnTabs()}catch(_){}return _mnR.apply(this,arguments)}}
{const _mnGo2=goView;goView=function(k){if(mnHidden(k)&&MN_OPT.some(o=>o[0]===k))k="today";return _mnGo2.call(this,k)}}
document.addEventListener("change",async e=>{
  const k=e.target&&e.target.dataset&&e.target.dataset.mn;if(!k)return;
  if(e.target.checked)menuHide.delete(k);else menuHide.add(k);
  if(mnHidden(view))goView("today");else render();
  try{await db.collection("config").doc("menu").set({hidden:[...menuHide]})}catch(_){toast("ماتحفظش، جرّب تاني")}
});""" % json.dumps(MN_OPT,ensure_ascii=False))
rep('''  <div class="srow" role="group" aria-label="المظهر">''','''  <div class="mn-set" role="group" aria-label="الأقسام في القايمة"><div class="mn-h">الأقسام اللي تظهر في القايمة</div><div class="mn-grid">${MN_OPT.map(([k,t])=>`<label class="sw"><input type="checkbox" data-mn="${k}" ${mnHidden(k)?"":"checked"}> ${t}</label>`).join("")}</div><div class="note">لو شيلت قسم، بياناته بتفضل محفوظة وتقدر ترجّعه في أي وقت.</div></div>
  <div class="srow" role="group" aria-label="المظهر">''')
css('''.mn-set{margin:10px 0}.mn-h{font-weight:600;margin-bottom:6px}.mn-grid .sw{min-height:40px;display:flex;align-items:center;gap:8px}.mn-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:6px 12px}''')
