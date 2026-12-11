# 30 Nov 2026: hardening from the two-sided audit (reports/audit-findings-reconciled-2026-11-30.md). No data shape change, no look change.
#  1. Section and kind names (typed in Settings, or written into config/areas) are never inserted as HTML.
#  2. A team sheet link is a link only if it starts with http:// or https://.
#  3. Renaming the notebook updates config/app instead of replacing it (it wiped «welcomed» and «introDone» in the beta).
#  4. Deleting a video reads its script first if it is not in memory, so the script goes to the trash with it.
# Test: tests/t_harden.py (and tests/t_harden_beta.py for the beta import).

# ---------- 1. names as text ----------
rep('''AREAS.map(([k,n])=>`<option value="${k}">${n}</option>`)''', '''AREAS.map(([k,n])=>`<option value="${k}">${esc(n)}</option>`)''', 5)
rep('''<option value="${k}" ${k===a?"selected":""}>${n}</option>`''', '''<option value="${k}" ${k===a?"selected":""}>${esc(n)}</option>`''')
rep('''<option value="${k}" ${(n?n.area:kc.area)===k?"selected":""}>${nm}</option>`''', '''<option value="${k}" ${(n?n.area:kc.area)===k?"selected":""}>${esc(nm)}</option>`''')
rep('''data-area="${k}" aria-pressed="${areaFilter===k}">${n}</button>`''', '''data-area="${k}" aria-pressed="${areaFilter===k}">${esc(n)}</button>`''')
rep('''ks.map(([k,n])=>`<option value="${k}">${n}</option>`)''', '''ks.map(([k,n])=>`<option value="${k}">${esc(n)}</option>`)''')
rep('''section(AREA[a],l,{noArea:true}''', '''section(esc(AREA[a]),l,{noArea:true}''')
rep('''foldSection(a,AREA[a],l,{noArea:true}''', '''foldSection(a,esc(AREA[a]),l,{noArea:true}''')
# keys go into attributes: a key with a quote, bracket, ampersand or space is dropped; names and kind names are always text
rep('''  list.forEach(([k,n])=>{AREAS.push([k,n]);AREA[k]=n;if(!KINDS[k])KINDS[k]=[]});''',
    '''  const _okKey=x=>Array.isArray(x)&&typeof x[0]==="string"&&x[0].length>0&&x[0].length<=60&&!/[\\s"'<>&`\\\\]/.test(x[0]);
  list.filter(_okKey).forEach(([k,n])=>{n=String(n??"");AREAS.push([k,n]);AREA[k]=n;if(!KINDS[k])KINDS[k]=[]});''')
rep('''l.forEach(x=>KINDS[k].push([x[0],x[1]]))''', '''l.filter(_okKey).forEach(x=>KINDS[k].push([x[0],String(x[1]??"")]))''')

# ---------- 2. team sheet link ----------
rep('''${p.sheet?`<a class="h-link" href="${esc(p.sheet)}"''', '''${p.sheet&&/^\\s*https?:\\/\\//i.test(p.sheet)?`<a class="h-link" href="${esc(p.sheet.trim())}"''')

# ---------- 3. renaming the notebook keeps the rest of config/app ----------
rep('''await db.collection("config").doc("app").set({name:v})''', '''await db.collection("config").doc("app").update({name:v})''')

# ---------- 4. deleting a video: its script must be in memory (or be read) before anything is removed ----------
rep('''async function ctDeleteVideo(id){''', '''function ctFetchScriptOnce(id){return new Promise(res=>{
  let done=false,un=null,t=null;
  const fin=v=>{if(done)return;done=true;clearTimeout(t);try{if(un)un()}catch(_){}res(v)};
  t=setTimeout(()=>fin(undefined),4000);
  try{un=db.doc("videoscripts/"+id).onSnapshot(d=>fin(d&&d.exists?d.data():null),()=>fin(undefined));if(done&&un){try{un()}catch(_){}}}
  catch(_){fin(undefined)}
})}
async function ctDeleteVideo(id){''')
rep('''  const sc=vscripts[id]?ctClone(vscripts[id]):null;
  const item={...v,_script:sc};''', '''  let sc=vscripts[id]?ctClone(vscripts[id]):null;
  if(!sc&&db){const got=await ctFetchScriptOnce(id);if(got===undefined){toast("السكريبت لسه بيتحمل، جرّب كمان لحظة");return}sc=got?ctClone(got):null}
  const item={...v,_script:sc};''')

# ---------- 1b. the week page and the focus page list sections too ----------
rep('''<span class="name">${n}</span><div class="track">''', '''<span class="name">${esc(n)}</span><div class="track">''')
rep('''${counts.filter(c=>!c[2]).map(c=>c[1]).join(" و")}''', '''${counts.filter(c=>!c[2]).map(c=>esc(c[1])).join(" و")}''')
rep('''<div class="frow"><span>${n}</span>''', '''<div class="frow"><span>${esc(n)}</span>''')
