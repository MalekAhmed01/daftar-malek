# 22 Dec 2026 (Malek): a picture of your own behind a countdown. It is made small on the device, kept in the private data repo, and never put in a shared link.
import sys, base64, re, json, subprocess, tempfile, os
from harness import *
import testclock
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
T=testclock.today(); T=T if isinstance(T,str) else T.isoformat()
OUT=tempfile.mkdtemp()+"/c.html"; subprocess.check_call([sys.executable,S+"/../scripts/build_share.py",OUT]); SHARED=open(OUT,encoding="utf8").read()
AX=open(S+"/npmm/node_modules/axe-core/axe.min.js",encoding="utf8").read()
def photo(pg,w,h,color="#ffffff"):
    """a JPEG with a place written in its details, as a phone does"""
    b=base64.b64decode(pg.evaluate("([w,h,c])=>{const k=document.createElement('canvas');k.width=w;k.height=h;const x=k.getContext('2d');x.fillStyle=c;x.fillRect(0,0,w,h);return k.toDataURL('image/jpeg',.9).split(',')[1]}",[w,h,color]))
    seg=b"Exif\0\0GPS-SECRET-PLACE"; return b[:2]+b"\xff\xe1"+(len(seg)+2).to_bytes(2,"big")+seg+b[2:]
def pick(pg,data,name="IMG 1.jpg",mime="image/jpeg"): pg.set_input_files("#cdn-file",{"name":name,"mimeType":mime,"buffer":data})
size=lambda pg,b64:pg.evaluate("async s=>{const i=new Image();i.src='data:image/jpeg;base64,'+s;await i.decode();return [i.naturalWidth,i.naturalHeight]}",b64)
item=lambda pg:pg.evaluate("cdnItems[0]")
files=lambda pg:[p for p in getattr(pg.gh,"blobs",{}) if p.startswith("files/cdn/")]
bgOf=lambda pg,s:pg.evaluate("s=>getComputedStyle(document.querySelector(s)).backgroundImage",s)
def link(pg): return json.loads(base64.urlsafe_b64decode((lambda h:h+"="*(-len(h)%4))(pg.get_attribute(".cdn-card a.cdn-tile","href").split("#")[1])))
def start(pg,name="رحلة",**k):
    until(pg,"loaded&&cdnReady"); pg.evaluate("cdnOn=true;cdnSave()"); pg.tab("countdown"); pg.click("[data-cdn-add]"); pg.fill("#cdn-t",name); pg.fill("#cdn-d",T); pg.fill("#cdn-h","18:30")
save=lambda pg:pg.click("#cdn-form button[type=submit]")
with page(1280,800,build=B) as pg:
    pg.context.route(SITE+"c/**",lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=SHARED))
    start(pg); ok(pg.locator("#cdn-file").count()==1 and pg.locator('input[name="cdn-bg"][value=photo]').count()==0,"the form offers a picture of your own")
    pick(pg,photo(pg,3000,2000)); ok(until(pg,"cdnDraft.bg==='photo'&&!!document.querySelector('#cdn-prev .cdn-photo')"),"picked: it is the background")
    ok("blob:" in bgOf(pg,"#cdn-prev .cdn-tile") and pg.is_checked('input[name="cdn-bg"][value=photo]') and pg.input_value("#cdn-t")=="رحلة","the preview shows it, and what was typed stays")
    ok(files(pg)==[],"nothing is sent before saving")
    pg.evaluate(AX); r=pg.evaluate("axe.run({include:[['#cdn-form']]},{runOnly:['wcag2a','wcag2aa']}).then(r=>r.violations.map(v=>v.id+v.nodes[0].html.slice(0,90)))"); ok(r==[],"axe: form %s"%r)
    pg.check('input[name="cdn-bg"][value=blue]',force=True); ok(pg.locator("#cdn-prev .cdn-blue").count()==1,"a colour can be tried"); pg.check('input[name="cdn-bg"][value=photo]',force=True); ok("blob:" in bgOf(pg,"#cdn-prev .cdn-tile"),"and the picture taken back")
    pg.check("#cdn-p"); save(pg); ok(until(pg,"cdnItems.length===1&&!cdnDraft"),"saved")
    it=item(pg); p=f"files/cdn/{it['img']}.jpg"; ok(files(pg)==[p],"one file in the private data repo %s"%files(pg))
    raw=pg.gh.blobs[p]; ok(size(pg,raw)==[1600,1067],"made smaller %s"%size(pg,raw)); ok(b"SECRET" not in base64.b64decode(raw),"where it was taken is not in it")
    ok("blob:" in bgOf(pg,".cdn-card .cdn-tile"),"on its card")
    n=pg.evaluate("""()=>{const l=c=>{const f=v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4};return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2])};
      const g=getComputedStyle(document.querySelector('.cdn-card .cdn-tile')).backgroundImage,a=[...g.matchAll(/rgba\\(0, 0, 0, ([\\d.]+)\\)/g)].map(m=>+m[1]);return a.map(x=>{const v=255*(1-x);return (l([251,248,241])+.05)/(l([v,v,v])+.05)})}""")
    ok(len(n)>=3 and n[0]>=4.5 and n[-1]>=4.5 and min(n)>=4.5,"the words can be read even over a white picture %s"%[round(x,1) for x in n])
    x=link(pg); ok(x["bg"]=="photo" and x["mini"].startswith("data:image/") and len(x["mini"])<1500 and "sha" not in x,"the link has only a tiny copy (%d characters)"%len(x["mini"]))
    ok(max(pg.evaluate("async u=>{const i=new Image();i.src=u;await i.decode();return [i.naturalWidth,i.naturalHeight]}",x["mini"]))<=16,"16 dots at most: its colours, not the picture")
    pg.tab("today"); ok("blob:" in bgOf(pg,".cdn-pin"),"and on the card in Today")
    # the big page: on this device the picture itself; for anyone else its colours
    href=pg.evaluate("cdnLink(cdnItems[0])"); two=pg.context.new_page(); two.errs=[]; two.on("console",lambda m:m.type=="error" and two.errs.append(m.text)); two.on("pageerror",lambda e:two.errs.append(str(e))); two.goto(href)
    look=lambda q:q.evaluate("getComputedStyle(document.body,'::before').backgroundImage")
    ok(until(two,"getComputedStyle(document.body,'::before').backgroundImage.includes('blob:')"),"opened big on this device: the picture itself"); ok(two.errs==[],"no errors %s"%two.errs); two.close()
    c2=pg.context.browser.new_context(timezone_id=testclock.TZ); testclock.install(c2); reqs=[]; c2.route("**/*",lambda r:(reqs.append(r.request.url),r.fulfill(status=200,content_type="text/html; charset=utf-8",body=SHARED))[1]); q=c2.new_page(); errs=[]; q.on("console",lambda m:m.type=="error" and errs.append(m.text)); q.on("pageerror",lambda e:errs.append(str(e))); q.goto(href); q.wait_for_timeout(400)
    ok("data:image/" in look(q) and "blob:" not in look(q) and "blur" in q.evaluate("getComputedStyle(document.body,'::before').filter"),"on someone else's: only its colours, blurred"); ok(errs==[] and len(reqs)==1,"no errors, nothing else asked for %s %s"%(errs,reqs[1:]))
    ok(q.evaluate("indexedDB.databases().then(d=>d.length)")==0,"and nothing is stored there"); c2.close()
    pg.tab("countdown"); pg.click("[data-cdn-share]"); ok("الصورة نفسها" in pg.inner_text("#cdn-share"),"the link box says so"); pg.click("[data-cdn-shut]")
    # another device: it comes from the data repo, once
    pg.wait_for_timeout(900); pg.evaluate("indexedDB.deleteDatabase('daftar-cdn')"); get=lambda:len([1 for m,u in pg.gh.calls if m=="GET" and "files/cdn/" in u]); g0=get()
    pg.reload(); until(pg,"loaded&&cdnReady"); pg.tab("countdown"); ok(until(pg,"getComputedStyle(document.querySelector('.cdn-card .cdn-tile')).backgroundImage.includes('blob:')"),"another device gets the picture"); ok(get()==g0+1,"asked for once")
    pg.reload(); until(pg,"loaded&&cdnReady"); pg.tab("countdown"); until(pg,"getComputedStyle(document.querySelector('.cdn-card .cdn-tile')).backgroundImage.includes('blob:')"); ok(get()==g0+1,"then it is kept on the device")
    # change it, leave it, delete it
    pg.click("[data-cdn-edit]"); pick(pg,photo(pg,500,900,"#335577")); until(pg,"cdnDraft.img!==cdnItems[0].img"); pg.click("[data-cdn-cancel]"); ok(files(pg)==[p] and item(pg)["img"]==it["img"],"cancel keeps the old one")
    pg.click("[data-cdn-edit]"); pick(pg,photo(pg,500,900,"#335577")); until(pg,"cdnDraft.img!==cdnItems[0].img"); save(pg); until(pg,"!cdnDraft"); new=f"files/cdn/{item(pg)['img']}.jpg"
    ok(new!=p and size(pg,pg.gh.blobs[new])==[500,900],"a small picture keeps its size"); pg.clock.run_for(9000); pg.wait_for_timeout(400); ok(files(pg)==[new],"the replaced file is removed %s"%files(pg))
    pg.click("[data-cdn-edit]"); pg.click("[data-cdn-del]"); until(pg,"!cdnItems.length"); pg.click(".toast-undo"); until(pg,"cdnItems.length===1"); pg.clock.run_for(9000); pg.wait_for_timeout(400); ok(files(pg)==[new],"deleted then «رجوع»: the picture is still there")
    pg.click("[data-cdn-edit]"); pg.click("[data-cdn-del]"); until(pg,"!cdnItems.length"); pg.clock.run_for(9000); pg.wait_for_timeout(400); ok(files(pg)==[],"deleted for good: so is the picture")
with page(400,850,scheme="dark",build=B) as pg:
    # what goes wrong
    start(pg); pick(pg,b"not a picture","a.heic","image/heic"); ok(until(pg,"document.getElementById('cdn-err').textContent.includes('JPG')") and pg.evaluate("cdnDraft.bg")=="","a file that is no picture: it says so")
    pick(pg,b"0"*(21*1024*1024)); ok(until(pg,"document.getElementById('cdn-err').textContent.includes('20')"),"too big: it says so")
    pick(pg,photo(pg,900,600)); until(pg,"cdnDraft.bg==='photo'"); ok(pg.inner_text("#cdn-err")=="","the message goes when a good one comes")
    pg.context.route("https://api.github.com/**/files/cdn/**",lambda r:r.abort()); save(pg); ok(until(pg,"document.getElementById('cdn-err').textContent.includes('ماترفعتش')") and pg.evaluate("!!cdnDraft&&!cdnItems.length"),"no connection: it says so, and the form stays as it was")
    pg.context.unroute("https://api.github.com/**/files/cdn/**"); save(pg); ok(until(pg,"cdnItems.length===1&&!cdnDraft") and len(files(pg))==1,"tried again, it saves")
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),"nothing sticks out on a phone")
    r=pg.evaluate("""cdnClean([{id:'a',t:'x',d:'2026-12-30',bg:'photo',img:'x");}',mini:'data:image/webp;base64,AA'},{id:'b',t:'x',d:'2026-12-30',bg:'photo',img:'abcdef12',mini:'https://evil.example/a.png'},{id:'c',t:'x',d:'2026-12-30',bg:'photo'}]).map(x=>[x.bg,x.img||'',x.mini||''])""")
    ok(r==[["","",""],["photo","abcdef12",""],["","",""]],"a made-up name or address never gets in %s"%r)
# 22 Dec review: what happens while a picture is still being made or sent
SLOW="""()=>{const o=blobPut;window._up=0;window.blobPut=blobPut=async(...a)=>{_up++;const r=await o(...a);await new Promise(r=>window._go=r);return r}}"""
with page(1280,800,build=B) as pg:
    start(pg); pg.evaluate("()=>{const o=createImageBitmap;window.createImageBitmap=async f=>{await new Promise(r=>window._made=r);return o(f)}}")
    pick(pg,photo(pg,900,600)); until(pg,"!!window._made"); save(pg); pg.wait_for_timeout(300); pg.evaluate("_made()")
    ok(until(pg,"cdnItems.length===1&&!cdnDraft") and item(pg)["bg"]=="photo" and len(files(pg))==1,"saved while the picture is being made: it waits for it")
with page(1280,800,build=B) as pg:
    start(pg); pick(pg,photo(pg,900,600)); until(pg,"cdnDraft.bg==='photo'"); pg.evaluate(SLOW); save(pg); until(pg,"!!window._go")
    pick(pg,photo(pg,500,400,"#335577")); pg.wait_for_timeout(500); pg.evaluate("_go()"); until(pg,"cdnItems.length===1&&!cdnDraft"); pg.clock.run_for(9000); pg.wait_for_timeout(400)
    ok(files(pg)==[f"files/cdn/{item(pg)['img']}.jpg"],"another picture chosen during the upload: the card names the one that was sent %s"%files(pg))
for name,act in (("cancelled","document.querySelector('[data-cdn-cancel]').click()"),("changed to a colour","(e=>{e.checked=true;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))})(document.querySelector('input[name=cdn-bg][value=blue]'))")):
    with page(1280,800,build=B) as pg:
        start(pg); pick(pg,photo(pg,900,600)); until(pg,"cdnDraft.bg==='photo'"); pg.evaluate(SLOW); save(pg); until(pg,"!!window._go")
        pg.evaluate(act); pg.evaluate("_go()"); pg.wait_for_timeout(500); pg.clock.run_for(9000); pg.wait_for_timeout(500)
        ok(files(pg)==[],"%s during the upload: no picture is left behind %s"%(name,files(pg)))
with page(1280,800,build=B) as pg:
    start(pg); pick(pg,photo(pg,900,600)); until(pg,"cdnDraft.bg==='photo'"); a=item(pg) if pg.evaluate("cdnItems.length") else pg.evaluate("cdnDraft.img")
    save(pg); until(pg,"cdnItems.length===1&&!cdnDraft"); pg.wait_for_timeout(500)
    ok(pg.evaluate("indexedDB.databases().then(d=>d.some(x=>x.name==='daftar-cdn'))"),"setup: the picture is kept on this device")
    pg.evaluate("ghConnectView('')"); pg.click("#gh-forget"); pg.click("#gh-forget"); pg.wait_for_timeout(1500)
    ok(not pg.evaluate("indexedDB.databases().then(d=>d.some(x=>x.name==='daftar-cdn'))"),"«افصل المتصفح ده» takes the pictures off this device too")
with page(1280,800,build=B) as pg:
    # another device changes the picture while this form is open: saving something else here must not bring the old one back and delete the new one
    start(pg); pick(pg,photo(pg,900,600)); until(pg,"cdnDraft.bg==='photo'"); save(pg); until(pg,"cdnItems.length===1&&!cdnDraft"); pg.wait_for_timeout(900)
    other="""async id=>{const old=cdnItems[0];await blobPut('files/cdn/'+id+'.jpg',new Blob(['x']),'');await blobDel('files/cdn/'+old.img+'.jpg',old.sha);
      cdnBoot({exists:true,data:()=>({on:true,items:[{...old,img:id,sha:''}]})})}"""
    pg.click("[data-cdn-edit]"); pg.evaluate(other,"otherpic1"); pg.fill("#cdn-t","اسم جديد"); save(pg); until(pg,"!cdnDraft"); pg.wait_for_timeout(900); pg.clock.run_for(9000); pg.wait_for_timeout(500)
    ok(item(pg)["img"]=="otherpic1" and item(pg)["t"]=="اسم جديد","a new name keeps the other device's picture: %s"%item(pg)["img"]); ok(files(pg)==["files/cdn/otherpic1.jpg"],"and its file is still there %s"%files(pg))
    pg.click("[data-cdn-edit]"); pg.evaluate("cdnBoot({exists:true,data:()=>({on:true,items:[{...cdnItems[0],bg:'red',img:undefined}]})})"); save(pg); until(pg,"!cdnDraft")
    ok(item(pg)["bg"]=="red","a colour chosen there, untouched here, stays: %s"%item(pg)["bg"])
if B=="stage_full.html":
    beta=open("../build/beta_full.html",encoding="utf8").read(); ok('id="cdn-file"' in beta,"accounts have it too (25 Dec, #45): t_library_supabase saves one")
done(); sys.exit(bool(fails))
