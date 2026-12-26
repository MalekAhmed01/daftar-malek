# 26 Dec 2026 (#45): the trial copy (/test/ and the preview of every pull request). It is the page people use at / (patch_beta.py's output) with nobody
# signed in: the rows it asks Supabase for come from this browser instead, and start as invented examples. No key, no project, no data repo.
# usage: python3 patch_trial.py accounts.html trial.html
import sys, re
src = open(sys.argv[1], encoding="utf8").read()
def cut(start, end, new, keep_end=True):
    """replace what is between two marks that are each there once (the end is looked for after the start)"""
    global src
    if src.count(start) != 1: sys.exit("patch_trial.py: expected 1 match, found %d: %s" % (src.count(start), start[:80]))
    a = src.index(start); b = src.find(end, a + len(start))
    if b < 0: sys.exit("patch_trial.py: no end for: %s" % start[:80])
    src = src[:a] + new + src[b if keep_end else b + len(end):]
def rep(old, new): cut(old, "", new)

# ---------- names of its own ----------
# The whole site shares one storage, with the real notebook in it. Every use of localStorage and indexedDB in the app goes to trLS and trDB instead, which put
# the page's address before each name: no line of the app, also a new one, can then reach what another copy keeps.
for name, own in (("localStorage", "trLS"), ("indexedDB", "trDB")):
    src, n = re.subn(r"\b%s\b" % name, own, src)
    if n < 5: sys.exit("patch_trial.py: expected at least 5 uses of %s, found %d" % (name, n))
cut("const AT=", "\n", r'''const AT=new URL("./",location.href).pathname, TRIAL="trial:"+AT+":";
const trLS=(()=>{const real=()=>window.localStorage,own=()=>Object.keys(real()).filter(k=>k.startsWith(TRIAL)).map(k=>k.slice(TRIAL.length));
  const as={getItem:k=>real().getItem(TRIAL+k),setItem:(k,v)=>real().setItem(TRIAL+k,v),removeItem:k=>real().removeItem(TRIAL+k),key:i=>own()[i]??null};
  return new Proxy({},{get:(_,k)=>k==="length"?own().length:as[k],ownKeys:own,getOwnPropertyDescriptor:()=>({enumerable:true,configurable:true})})})();
const trDB={open:(n,v)=>window.indexedDB.open(TRIAL+n,v),deleteDatabase:n=>window.indexedDB.deleteDatabase(TRIAL+n)};
/* what another tab stored: passed on under the app's own name when it is this copy's, and not at all when it is not */
addEventListener("storage",e=>{if(!e.isTrusted)return;e.stopImmediatePropagation();
  if(e.key&&e.key.startsWith(TRIAL))dispatchEvent(new StorageEvent("storage",{key:e.key.slice(TRIAL.length),oldValue:e.oldValue,newValue:e.newValue}))});''')

# ---------- no project, no key, no sign-in ----------
m = re.search(r'const SB_URL="([^"]+)", SB_KEY="([^"]+)",', src)
if not m: sys.exit("patch_trial.py: no Supabase project found: is this patch_beta.py's output?")
rep(m[0], 'const SB_URL="", SB_KEY="",')   # without a project the page has no shared clients either
if m[1] in src or m[2] in src: sys.exit("patch_trial.py: the project's address or key is still in the page")
rep("let sbSess=sbLS.get(SB_SESS),", 'let sbSess={access_token:"trial",expires_at:Infinity,user:{id:TRIAL,email:""}},')
cut("const DEMO_AI_URL=", ";", 'const DEMO_AI_URL=""')   # the shared assistant asks for an account

# ---------- the answers ----------
cut("const sbFetch=", "\n/* ms the server asks to wait", r'''/* the trial's server: what the page asks Supabase for (the table docs of supabase/beta/schema.sql, and the files), answered from this browser. One request is one
   transaction, so two tabs cannot write over each other. A row is under [collection, id]. A request it does not know gets a 404, as from the real one */
const trAsk=q=>new Promise((res,rej)=>{q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error)});
function trFill(rows){rows.clear();const all=[DEMO_SEED(),DEMO_EXTRA(),{config:{app:{welcomed:true,introDone:true}}}];
  for(const part of all)for(const [col,docs] of Object.entries(part))for(const id in docs)rows.put({data:docs[id],updated_at:sid()},[col,id])}
async function trRows(mode,work){
  const o=window.indexedDB.open(TRIAL+"server",1);o.onupgradeneeded=()=>trFill(o.result.createObjectStore("rows"));
  const d=await trAsk(o);
  try{const t=d.transaction("rows",mode),kept=new Promise((res,rej)=>{t.oncomplete=res;t.onabort=()=>rej(t.error||new Error("aborted"))});
    return (await Promise.all([work(t.objectStore("rows")),kept]))[0]}   // saved only when the browser has kept it
  finally{d.close()}}
const trJson=(x,status)=>new Response(JSON.stringify(x),{status:status||200});
async function sbFetch(url,opt={}){
  const u=new URL(url,location.href),m=opt.method||"GET",path=decodeURIComponent(u.pathname);
  if(path==="/rest/v1/docs")return trDocs(m,k=>(u.searchParams.get(k)||"").replace(/^eq\./,""),opt.body&&JSON.parse(opt.body));
  const file=path.match(/^\/storage\/v1\/object\/(?:authenticated\/)?notebook\/?(.*)$/);
  return file?trFile(m,file[1],opt.body):trJson({message:"not in the trial"},404)}
const trDocs=(m,q,body)=>trRows(m==="GET"?"readonly":"readwrite",async rows=>{
  const col=q("col"),ids=(q("id").match(/"[^"]*"/g)||[]).map(x=>x.slice(1,-1));
  if(m==="GET"){const of=col?IDBKeyRange.bound([col],[col,[]]):null,[keys,vals]=await Promise.all([trAsk(rows.getAllKeys(of)),trAsk(rows.getAll(of))]);
    const at=+q("offset"),all=keys.map(([c,id],i)=>({col:c,id,...vals[i]})).filter(x=>!q("id")||ids.includes(x.id));
    return trJson(all.slice(at,at+(+q("limit")||all.length)))}
  if(m==="POST"){const made=[];
    for(const r of body)if(await trAsk(rows.count([r.col,r.id]))===0){rows.put({data:r.data,updated_at:sid()},[r.col,r.id]);made.push({id:r.id})}
    return trJson(made,201)}
  if(m==="PATCH"){const k=[col,q("id")],was=await trAsk(rows.get(k));
    if(!was||was.updated_at!==q("updated_at"))return trJson([]);
    rows.put({data:body.data,updated_at:sid()},k);return trJson([{id:k[1]}])}
  ids.forEach(id=>rows.delete([col,id]));return trJson([])});
async function trFile(m,path,body){
  if(m==="POST")await idbB("put",path,body);
  else if(m==="DELETE")for(const p of JSON.parse(body).prefixes)await idbB("del",p);
  else{const b=await idbB("get",path);return b?new Response(b):trJson({statusCode:"404",code:"NoSuchKey"},400)}
  return trJson({})}
/* start over: everything this copy keeps goes, as when an account is deleted, and the examples come back with today's dates */
document.addEventListener("click",async e=>{if(!e.target.closest("[data-trialreset]"))return;
  if(!confirm("سيتم حذف كل ما كتبته في هذه النسخة، وتعود الأمثلة كما كانت. هل تريد المتابعة؟"))return;
  const uid=db.uid,ids=new Set([...tasks.map(t=>t.id),...trash.map(x=>x.oid)]);btWipeLocal();
  await Promise.allSettled([trRows("readwrite",async rows=>trFill(rows)),idb2().then(d=>trAsk(d.transaction("b","readwrite").objectStore("b").clear())),bkWipe(uid,ids)]);
  jForgetThen(()=>location.reload())});''')
# the offline copy would only double what is here already, in the small storage that the real notebook needs
rep("const d=new SupabaseDB(sbSess.user.id);", "const d=new SupabaseDB(sbSess.user.id);d.noCache=true;")

# ---------- what it looks like ----------
rep("<title>دفتري</title>", "<title>دفتري (تجربة)</title>")
rep('<meta name="apple-mobile-web-app-title" content="دفتري">', '<meta name="apple-mobile-web-app-title" content="دفتري (تجربة)">')
cut("  </header>", "\n", '''  </header>
  <div class="test-flag">نسخة تجربة: البيانات هنا أمثلة، وما تكتبه يُحفظ في هذا المتصفح فقط، لا في أي حساب. <button type="button" class="h-link" data-trialreset="1">البدء من جديد</button></div>''')
src = src.replace("%2318A058", "%23E07A1F").replace("%23117040", "%23B35A10")   # the orange icon of src/pwa/test
# no account: no window for it, and no feedback to send
cut("{const _ohm=openHdMenu;", "/* ----- sign in ----- */", "")
cut('const ft=document.getElementById("foot");', "\n", 'document.getElementById("foot").remove();')

open(sys.argv[2], "w", encoding="utf8").write(src); print("ok")
