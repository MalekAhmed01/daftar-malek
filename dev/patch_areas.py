import sys
src = open(sys.argv[1], encoding="utf8").read()

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:80])
    src = src.replace(old, new)

# five sections instead of ten; each section has its own "type" list, and the old section becomes the type
rep('''const AREAS=[
  ["clients","شغل العملاء"],["leads","كلاينتس جداد"],["content","المحتوى بتاعي"],
  ["edit","مذاكرة الإيديت"],["cyber","سايبر سيكيوريتي"],["spices","البهارات"],
  ["cake","الكيك"],["claude","تدريب كلود"],["personal","عيلة ومشاوير"],["health","صحة ورياضة"]];
const PERSONAL=new Set(["personal","health"]);''',
'''const AREAS=[["work","شغل"],["content","محتوى"],["study","مذاكرة"],["side","مشاريع جانبية"],["personal","شخصي"]];
const PERSONAL=new Set(["personal"]);
const KINDS={work:[],
  content:[["script","اسكريبت"],["shoot","تصوير"],["edit","إيديت"],["visual","تغذية بصرية"]],
  study:[["edit","إيديت"],["cyber","سايبر"]],
  side:[["spices","بهارات"],["cake","كيك"],["claude","كلود والدفتر"]],
  personal:[["family","عيلة ومشاوير"],["health","صحة ورياضة"]]};
const kindName=t=>((KINDS[t.area]||[]).find(k=>k[0]===t.kind)||[])[1]||"";
const LEGACY={clients:["work",""],leads:["work",""],content:["content",""],edit:["study","edit"],cyber:["study","cyber"],
  spices:["side","spices"],cake:["side","cake"],claude:["side","claude"],personal:["personal","family"],health:["personal","health"]};
const normArea=x=>{const m=LEGACY[x.area];if(m&&m[0]!==x.area){x.area=m[0];x.kind=x.kind||m[1]}else if(m&&!x.kind&&m[1])x.kind=m[1];if(x.ctype&&!x.kind)x.kind=x.ctype;return x};''')

# read old data in the new shape (the live notebook gets a one-time migration when we move)
rep('''tasks=snap.docs.map(d=>{const x={id:d.id,...d.data()};if(x.pri==="yellow")x.pri="blue";return x});''',
    '''tasks=snap.docs.map(d=>{const x=normArea({id:d.id,...d.data()});if(x.pri==="yellow")x.pri="blue";return x});''')
rep('''projects=snap.docs.map(d=>({id:d.id,...d.data()}));''',
    '''projects=snap.docs.map(d=>{const x={id:d.id,...d.data()};const m=LEGACY[x.area];if(m)x.area=m[0];return x});''')
rep('''notes=snap.docs.map(d=>({id:d.id,...d.data()}));''',
    '''notes=snap.docs.map(d=>{const x={id:d.id,...d.data()};const m=LEGACY[x.area];if(m)x.area=m[0];return x});''')

# editor: section + its type side by side; client/project on its own line; stage only for a client video
rep('''    <div class="row2" id="area-row">
      <div class="field"><label for="f-area">القسم</label><select id="f-area"></select></div>
      <div class="field"><label for="f-client">العميل أو المشروع</label><input id="f-client" maxlength="60" placeholder="اختياري" list="clients-list"><datalist id="clients-list"></datalist></div>
    </div>''',
'''    <div class="row2" id="area-row">
      <div class="field"><label for="f-area">القسم</label><select id="f-area"></select></div>
      <div class="field" id="kind-field"><label for="f-kind">النوع</label><select id="f-kind"></select></div>
    </div>
    <div class="field" id="client-field"><label for="f-client" id="client-lab">العميل</label><input id="f-client" maxlength="60" placeholder="اختياري" list="clients-list"><datalist id="clients-list"></datalist></div>''')
rep('''function syncStage(){$("#stage-wrap").style.visibility=$("#f-area").value==="clients"?"visible":"hidden"}''',
'''function fillKinds(keep){const a=$("#f-area").value;const ks=KINDS[a]||[];
  $("#f-kind").innerHTML=`<option value="">—</option>`+ks.map(([k,n])=>`<option value="${k}">${n}</option>`).join("");
  $("#f-kind").value=ks.some(k=>k[0]===keep)?keep:"";$("#kind-field").hidden=!ks.length;syncStage()}
function syncStage(){const a=$("#f-area").value,k=$("#f-kind").value;
  $("#stage-wrap").style.visibility=a==="work"?"visible":"hidden";
  $("#client-lab").textContent=a==="work"?"العميل":"المشروع أو تفاصيل (اختياري)"}''')
rep('''$("#f-area").addEventListener("change",syncStage);''',
    '''$("#f-area").addEventListener("change",()=>fillKinds(""));$("#f-kind").addEventListener("change",syncStage);''')
rep('''$("#f-area").value=t?.area||(view==="personal"?"personal":(areaFilter||"clients"));''',
    '''$("#f-area").value=t?.area||(view==="personal"?"personal":(areaFilter||"work"));''')
rep('''edPri=t?.pri||"blue";paintPri();syncStage();''', '''edPri=t?.pri||"blue";paintPri();fillKinds(t?.kind||"");''')
rep('''  $("#area-row").hidden=!!par;''', '''  $("#area-row").hidden=!!par;$("#client-field").hidden=!!par;''')
# save
rep('''stage:area==="clients"?$("#f-stage").value:"",due:''',
    '''kind:par?(par.kind||""):(area==="work"?"":$("#f-kind").value),stage:area==="work"?$("#f-stage").value:"",due:''')
rep('''for(const s of subs)if(s.area!==data.area||(s.client||"")!==data.client)await write(s.id,{area:data.area,client:data.client});''',
    '''for(const s of subs)if(s.area!==data.area||(s.client||"")!==data.client||(s.kind||"")!==data.kind)await write(s.id,{area:data.area,client:data.client,kind:data.kind});''')
rep('''{title,area:p.area,pri:p.pri||"blue",client:p.client||"",stage:"",''',
    '''{title,area:p.area,kind:p.kind||"",pri:p.pri||"blue",client:p.client||"",stage:"",''')
# row: show the type
rep('''  if(t.stage)meta.push(`<span class="tag">${esc(STAGE[t.stage])}</span>`);''',
    '''  if(kindName(t)&&!parent)meta.push(`<span class="tag">${esc(kindName(t))}</span>`);
  if(t.stage)meta.push(`<span class="tag">${esc(STAGE[t.stage])}</span>`);''')

# personal tab: one list now
rep('''    v.innerHTML=section("عيلة ومشاوير",sortTasks(open.filter(t=>t.area==="personal")),{},"مفيش حاجة مفتوحة. اضغط «+ تاسك جديد» واختار القسم ده.")+
      section("صحة ورياضة",sortTasks(open.filter(t=>t.area==="health")),{},"مفيش حاجة مفتوحة.")+''',
'''    v.innerHTML=section("شخصي",sortTasks(open.filter(t=>t.area==="personal")),{},"مفيش حاجة مفتوحة. اضغط «+ تاسك جديد» واختار «شخصي».")+''')

# week: per section, then which type inside it took the time
rep('''    const counts=AREAS.map(([k,n])=>[k,n,done.filter(t=>t.area===k).length]);
    const max=Math.max(1,...counts.map(c=>c[2]));''',
'''    const counts=AREAS.map(([k,n])=>{const ds=done.filter(t=>t.area===k);const by={};
      ds.forEach(t=>{const key=k==="work"?(t.client||"من غير عميل"):(kindName(t)||"بدون نوع");by[key]=(by[key]||0)+1});return [k,n,ds.length,by]});
    const max=Math.max(1,...counts.map(c=>c[2]));''')
rep('''<div class="week">${counts.map(([k,n,c])=>`<div class="wrow ${c?"":"zero"}"><span class="name">${n}</span><div class="track"><div class="fill" style="width:${c/max*100}%"></div></div><span>${c}</span></div>`).join("")}</div>''',
'''<div class="week">${counts.map(([k,n,c,by])=>`<div class="wrow ${c?"":"zero"}"><span class="name">${n}</span><div class="track"><div class="fill" style="width:${c/max*100}%"></div></div><span>${c}</span></div>${c?`<div class="wby">${Object.entries(by).sort((a,b)=>b[1]-a[1]).map(([x,y])=>`<span>${esc(x)} ${y}</span>`).join("")}</div>`:""}`).join("")}</div>''')
rep('''.wrow.zero .name{color:var(--red)}''', '''.wrow.zero .name{color:var(--red)}
.wby{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:12.5px;color:var(--muted);padding-inline-start:140px;margin-top:-4px}
@media (max-width:440px){.wby{padding-inline-start:110px}}''')

open(sys.argv[2], "w", encoding="utf8").write(src)
print("ok")
