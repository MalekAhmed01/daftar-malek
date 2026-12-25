# 25 Dec 2026 (review of #191): what is typed in a library file, and the file itself, are not lost. In an account and in the GitHub notebook.
import base64
from harness import *
OLD, NEW = "# نص قديم", "# نص جديد"
val = lambda pg: pg.input_value("#fv-text") if pg.locator("#fv-text").count() else None
rows = lambda pg: pg.gh.sb.rows_of(pg.gh.uid, "files")
files = lambda pg: pg.gh.sb.files_of(pg.gh.uid)

def wait(pg, f, timeout=8000):
    """until f() is true (a Python check of the fake server)"""
    for _ in range(timeout // 100):
        if f(): return True
        pg.wait_for_timeout(100)
    return False

def add(pg, name, body=OLD.encode(), mime="text/markdown"):
    pg.evaluate("fClose()"); pg.tab("files"); until(pg, "!!document.querySelector('#f-up')"); pg.set_input_files("#f-up", {"name": name, "mimeType": mime, "buffer": body})
    q = "lib.find(x=>x.name===%s)" % json.dumps(name); until(pg, "!!%s&&!fBusy&&!db.busy()" % q); return pg.evaluate(q + ".id")
def opened(pg, fid):
    pg.evaluate("id=>fOpenLib(id)", fid); return until(pg, "fOpen&&!fOpen.loading&&!!document.querySelector('[data-fedit]')")
def edit(pg, text): pg.click("[data-fedit]"); pg.fill("#fv-text", text)
def saved(pg): pg.click("[data-fsave]"); return until(pg, "!fEdit&&!fSaving&&!db.busy()")

def typed_text(pg, where):
    fid = add(pg, "a.md"); opened(pg, fid); edit(pg, NEW)
    pg.tab("today"); pg.tab("files"); ok(val(pg) == NEW, f"{where}: another section and back: what was typed is there: {val(pg)}")
    pg.evaluate("()=>{document.activeElement.blur();render()}"); ok(val(pg) == NEW, f"{where}: a redraw while the box is not focused keeps it: {val(pg)}")
    # a note changed on another device while typing: the page is redrawn when the box loses focus, which is when «احفظ» is pressed
    pg.focus("#fv-text"); pg.evaluate("notesCol.doc(notes[0].id).update({editedAt:5})"); until(pg, "pendingRender")
    b = pg.locator("[data-fsave]").bounding_box(); pg.mouse.move(b["x"] + 8, b["y"] + 8); pg.mouse.down(); pg.wait_for_timeout(120); pg.mouse.up()
    ok(until(pg, "!fEdit&&!fSaving") and NEW[2:] in pg.inner_text(".rd-md"), f"{where}: «احفظ» works on the first press then")
    # a save that fails, then «إلغاء»: the file as it is stored, not what was typed
    pg.evaluate("()=>{window.fw=fWrite;fWrite=async()=>{throw new Error('net')}}"); edit(pg, "لم يُحفظ"); pg.click("[data-fsave]"); until(pg, "document.body.innerText.includes('ماتحفظش')")
    ok(val(pg) == "لم يُحفظ", f"{where}: a failed save keeps the box"); pg.evaluate("()=>{fWrite=fw}"); pg.click("[data-fcancel]")
    ok(until(pg, "!!document.querySelector('.rd-md')") and "لم يُحفظ" not in pg.inner_text(".rd-md"), f"{where}: «إلغاء» after it shows the stored text: {pg.inner_text('.rd-md')}")
    pg.click("[data-fedit]"); ok(val(pg) == NEW, f"{where}: and so does «عدّل» again: {val(pg)}"); pg.click("[data-fcancel]")

def long_draft(pg, where):
    """the box is as tall as its text also when the page draws it again: it has no scrollbar of its own"""
    fid = add(pg, "long.md", ("سطر\n" * 80).encode()); opened(pg, fid); pg.click("[data-fedit]"); fits = "()=>{const t=$('#fv-text');return t.scrollHeight<=t.clientHeight+4}"
    pg.tab("today"); pg.tab("files"); ok(pg.evaluate(fits), f"{where}: a long draft is all there after another section")
    pg.fill("#fv-text", "سطر\n" * 120); pg.evaluate("()=>{const e=document.scrollingElement;e.scrollTop=900;window.at=e.scrollTop;document.activeElement.blur();render()}")
    ok(pg.evaluate(fits) and pg.evaluate("Math.abs(document.scrollingElement.scrollTop-at)<30"), f"{where}: and after a redraw, at the same place: {pg.evaluate('[at,document.scrollingElement.scrollTop]')}"); pg.click("[data-fcancel]")

def download(pg, where):
    a, b = add(pg, "big.png", b"\x89PNG\r\n\x1a\n" + b"0" * 300, "image/png"), add(pg, "b.md"); pg.evaluate("fClose();render()")
    pg.evaluate("()=>{const g=blobGet;blobGet=async(p,...r)=>{const x=await g(p,...r);if(p.includes(%s)){blobGet=g;await new Promise(r=>window.go=r)}return x}}" % json.dumps(pg.evaluate("id=>lib.find(x=>x.id===id).path", a)))
    pg.click(f'[data-fmenu="{a}"]'); pg.click(f'[data-fdlid="{a}"]'); until(pg, "!!window.go"); pg.evaluate("render()")
    ok(pg.locator(".frow2").count() >= 2, f"{where}: a redraw during the download still shows the list")
    opened(pg, b); edit(pg, NEW)
    with pg.expect_download() as d: pg.evaluate("go()")
    ok(d.value.suggested_filename == "big.png", f"{where}: the download has its own name: {d.value.suggested_filename}")
    pg.wait_for_timeout(200); ok(saved(pg) and until(pg, "lib.find(x=>x.name==='b.md').size===%d" % len(NEW.encode())), f"{where}: and the file opened meanwhile is still saved")

with page(1280, 900, build="beta_full.html") as pg:
    typed_text(pg, "account"); long_draft(pg, "account"); download(pg, "account")
    # no network: a save that failed must not take away the copy this page already has of the stored file
    fid = pg.evaluate("lib.find(x=>x.name==='a.md').id"); pg.evaluate("fClose()"); opened(pg, fid); edit(pg, "لم يصل"); pg.gh.offline = True; pg.click("[data-fsave]"); until(pg, "!fSaving"); pg.click("[data-fcancel]")
    ok(opened(pg, fid) and pg.inner_text(".rd-md").strip() == NEW[2:], "account: the file still opens with no network after a failed save"); pg.gh.offline = False
    # the second save of an open file: the stored one stays until the new one is up
    fid = pg.evaluate("lib.find(x=>x.name==='b.md').id"); opened(pg, fid); edit(pg, "أول"); saved(pg); wait(pg, lambda: rows(pg)[fid]["path"] in files(pg)); now = rows(pg)[fid]["path"]
    pg.gh.sb.hold = lambda m, p, q: m == "POST" and "/storage/v1/object/notebook/" in p
    edit(pg, "ثاني"); pg.click("[data-fsave]"); wait(pg, lambda: pg.gh.sb.held); pg.wait_for_timeout(500)
    ok(rows(pg)[fid]["path"] == now and now in files(pg), "a second save: the stored file is there while the new one uploads: %s" % sorted(files(pg)))
    for r in pg.gh.sb.held: r.abort()
    pg.gh.sb.held = []; pg.gh.sb.hold = None; until(pg, "!fSaving")
    ok(rows(pg)[fid]["path"] == now and files(pg)[now].decode() == "أول", "the upload failed: the last saved text is still there"); ok(val(pg) == "ثاني", "and what was typed is still in the box")
    ok(saved(pg) and wait(pg, lambda: files(pg)[rows(pg)[fid]["path"]].decode() == "ثاني" and now not in files(pg)), "saving again works, and the old file goes")
    # «إلغاء» while a save made from the older file is on its way (the same as on GitHub, below)
    edit(pg, "أُلغي"); cur = rows(pg)[fid]["path"]; pg.gh.sb.hold = lambda m, p, q: m == "GET" and "col=eq.files" in q and "in.(" in q.replace("%28", "("); pg.click("[data-fsave]"); wait(pg, lambda: pg.gh.sb.held); held = pg.gh.sb.held; pg.gh.sb.held = []; pg.gh.sb.hold = None
    two = "files/%s-other2" % fid; pg.gh.sb.put_file(pg.gh.uid, two, "# الثاني".encode()); pg.gh.sb.put(pg.gh.uid, "files", fid, {**rows(pg)[fid], "path": two}); pg.evaluate("db.load('files')"); until(pg, "lib.find(x=>x.id==='%s').path==='%s'" % (fid, two)); pg.click("[data-fcancel]"); pg.wait_for_timeout(300)
    for r in held: pg.gh.sb.handle(r)
    until(pg, "!fSaving"); ok(rows(pg)[fid]["path"] == two and files(pg)[two].decode() == "# الثاني", "cancelled while it was being saved: the other device's file stays: %s" % rows(pg)[fid]["path"])
    ok(until(pg, "document.querySelector('.rd-md').innerText.includes('الثاني')"), "and is what the page shows")
    # changed on another device while it is open here for reading: the new text is shown, and an edit starts from it
    other = "files/%s-other1" % fid; pg.gh.sb.put_file(pg.gh.uid, other, "# من الموبايل".encode()); pg.gh.sb.put(pg.gh.uid, "files", fid, {**rows(pg)[fid], "path": other}); pg.evaluate("db.load('files')")
    ok(until(pg, "document.querySelector('.rd-md').innerText.includes('من الموبايل')"), "open for reading: another device's edit is shown")
    edit(pg, "بعد الموبايل"); ok(saved(pg) and wait(pg, lambda: files(pg)[rows(pg)[fid]["path"]].decode() == "بعد الموبايل"), "and an edit made on it is saved")

with page(1280, 900, build="beta_full.html") as pg:
    # a new file whose row was saved, but the answer was lost; another device edits it; then this page sends the row again
    pg.tab("files"); until(pg, "!!document.querySelector('#f-up')")
    pg.evaluate("""()=>{const f=fetch;window.fetch=async(...x)=>{const y=await f(...x);if(String(x[0]).includes('/rest/v1/docs')&&(x[1]||{}).method==='POST'){window.fetch=f;await new Promise(r=>window.lost=r);throw new TypeError('lost')}return y}}""")
    pg.set_input_files("#f-up", {"name": "a.md", "mimeType": "text/markdown", "buffer": b"one"}); ok(wait(pg, lambda: len(rows(pg)) == 1) and until(pg, "!!window.lost"), "setup: the row is on the server, the page does not know")
    fid = list(rows(pg))[0]; old = rows(pg)[fid]["path"]; new = "files/%s-other1" % fid
    pg.gh.sb.put_file(pg.gh.uid, new, b"laptop"); pg.gh.sb.files.pop(pg.gh.uid + "/" + old); pg.gh.sb.put(pg.gh.uid, "files", fid, {**rows(pg)[fid], "path": new})
    pg.evaluate("lost()"); ok(until(pg, "!db.busy()", 20000), "sent again")
    ok(rows(pg)[fid]["path"] == new, "the row still names the other device's file: %s" % rows(pg)[fid]["path"])

with page(1280, 900) as pg:
    typed_text(pg, "GitHub"); long_draft(pg, "GitHub"); download(pg, "GitHub")
    # GitHub: the other device's edit must not be replaced by one made from the old text
    fid = pg.evaluate("lib.find(x=>x.name==='a.md').id"); opened(pg, fid); path = pg.evaluate("id=>lib.find(x=>x.id===id).path", fid)
    idx = pg.gh.load_json("files"); idx[fid]["sha"] = pg.gh.bshas[path] = "sha-phone"; pg.gh.blobs[path] = base64.b64encode("# من الموبايل".encode()).decode()
    pg.gh.put_text("data/files.json", json.dumps(idx, ensure_ascii=False)); pg.evaluate("db.load('files')")
    ok(until(pg, "document.querySelector('.rd-md').innerText.includes('من الموبايل')"), "GitHub: open for reading: another device's edit is shown, not kept out until it is written over")
    edit(pg, "بعد الموبايل"); saved(pg); ok(base64.b64decode(pg.gh.blobs[path]).decode() == "بعد الموبايل", "GitHub: and an edit made on it is saved")
    # a save GitHub did not take: neither «إلغاء» nor opening the file again shows it as if it were stored
    pg.gh.offline = True; edit(pg, "لم يصل"); pg.click("[data-fsave]"); until(pg, "!fSaving"); pg.gh.offline = False; pg.click("[data-fcancel]"); opened(pg, fid)
    ok(pg.inner_text(".rd-md").strip() == "بعد الموبايل", "GitHub: a save that failed, then the file opened again: the stored text: " + pg.inner_text(".rd-md"))
    # not while it is being edited: the save is refused, because it was made from the older text
    pg.click("[data-fedit]"); pg.fill("#fv-text", "من القديم"); idx = pg.gh.load_json("files"); idx[fid]["sha"] = pg.gh.bshas[path] = "sha-phone2"; pg.gh.blobs[path] = base64.b64encode("# تعديل ثان".encode()).decode()
    pg.gh.put_text("data/files.json", json.dumps(idx, ensure_ascii=False)); pg.evaluate("db.load('files')"); until(pg, "lib.find(x=>x.id==='%s').sha==='sha-phone2'" % fid)
    ok(val(pg) == "من القديم", "GitHub: open for editing: the box is left alone"); pg.click("[data-fsave]"); until(pg, "!fSaving")
    ok(base64.b64decode(pg.gh.blobs[path]).decode() == "# تعديل ثان", "GitHub: and the other device's text is not written over"); ok("جهاز آخر" in pg.inner_text("#toast"), "GitHub: and it says why: " + pg.inner_text("#toast")); pg.click("[data-fcancel]")
    ok(until(pg, "document.querySelector('.rd-md').innerText.includes('تعديل ثان')"), "GitHub: «إلغاء» then shows the text that is stored now")
    def phone(n):
        """another device saves the file"""
        idx = pg.gh.load_json("files"); idx[fid]["sha"] = pg.gh.bshas[path] = "sha-" + n; pg.gh.blobs[path] = base64.b64encode(("# نص " + n).encode()).decode(); pg.gh.put_text("data/files.json", json.dumps(idx, ensure_ascii=False))
    now = lambda: base64.b64decode(pg.gh.blobs[path]).decode()
    # changed while it was closed here: opened again it is the new text, not the copy kept from before
    pg.evaluate("fClose();render()"); phone("p3"); pg.evaluate("db.load('files')"); until(pg, "lib.find(x=>x.id==='%s').sha==='sha-p3'" % fid); opened(pg, fid)
    ok("p3" in pg.inner_text(".rd-md"), "GitHub: closed, changed on another device, opened again: the new text: " + pg.inner_text(".rd-md"))
    # refused, then «افتح الملف من جديد» before the next look at the list: it is the new text, and it can be edited
    edit(pg, "قبل القائمة"); phone("p5"); pg.click("[data-fsave]"); until(pg, "!fSaving"); ok("جهاز آخر" in pg.inner_text("#toast") and now() == "# نص p5", "GitHub: refused, it was changed on another device"); pg.evaluate("fClose();render()"); opened(pg, fid)
    ok("p5" in pg.inner_text(".rd-md"), "GitHub: opened again as it says: the new text: " + pg.inner_text(".rd-md")); edit(pg, "بعد p5"); saved(pg); ok(now() == "بعد p5", "GitHub: and it can be edited: " + now())
    # a 409 that is not another device: GitHub refuses two saves at the same moment, and a save whose answer was lost is there already
    pg.evaluate("()=>{const r=db.req.bind(db);db.req=async(u,o)=>{if((o||{}).method==='PUT'&&u.includes('/files/')){db.req=r;return new Response('{}',{status:409})}return r(u,o)}}")
    edit(pg, "حفظان معا"); ok(saved(pg) and now() == "حفظان معا", "GitHub: refused because of another save of this page: sent again by itself: " + now())
    pg.evaluate("()=>{const r=db.req.bind(db);db.req=async(u,o)=>{const x=await r(u,o);if((o||{}).method==='PUT'&&u.includes('/files/')){db.req=r;throw new TypeError('lost')}return x}}")
    edit(pg, "ضاع الرد"); pg.click("[data-fsave]"); until(pg, "!fSaving"); ok(now() == "ضاع الرد" and val(pg) == "ضاع الرد", "setup: it arrived, the page does not know"); pg.fill("#fv-text", "ضاع الرد وكمل"); ok(saved(pg) and now() == "ضاع الرد وكمل", "GitHub: the next save goes on from it: " + now())
    # an answer that left before the other device's save arrives after the file was opened again
    pg.evaluate("fClose();render()"); pg.evaluate("()=>{blobCache.clear();const r=db.req.bind(db);window.go=null;db.req=async(u,o)=>{const x=await r(u,o);if(u.includes('/files/')){db.req=r;await new Promise(k=>window.go=k)}return x}}")
    pg.evaluate("id=>{fOpenLib(id)}", fid); until(pg, "!!window.go"); pg.evaluate("fClose();render()"); phone("p6"); pg.evaluate("db.load('files')"); until(pg, "lib.find(x=>x.id==='%s').sha==='sha-p6'" % fid); opened(pg, fid); pg.evaluate("go()"); pg.wait_for_timeout(300)
    ok("p6" in pg.inner_text(".rd-md"), "GitHub: an old answer does not replace the new text: " + pg.inner_text(".rd-md")); pg.evaluate("fClose();render()"); opened(pg, fid); ok("p6" in pg.inner_text(".rd-md"), "GitHub: nor the next time it is opened"); pg.evaluate("fClose();render()")
    def follow(n): phone(n); pg.evaluate("db.load('files')"); return until(pg, "lib.find(x=>x.id==='%s').sha==='sha-%s'" % (fid, n))
    # «إلغاء» while a save made from the older text is on its way: it stays refused, the other device's text is not replaced by what was cancelled
    follow("q1"); opened(pg, fid); edit(pg, "أُلغي"); follow("q2"); pg.evaluate("()=>{const r=db.req.bind(db);window.go=null;db.req=async(u,o)=>{if((o||{}).method==='PUT'&&u.includes('/files/')){db.req=r;await new Promise(k=>window.go=k)}return r(u,o)}}")
    pg.click("[data-fsave]"); until(pg, "!!window.go"); pg.click("[data-fcancel]"); pg.wait_for_timeout(300); pg.evaluate("go()"); until(pg, "!fSaving"); ok(now() == "# نص q2", "GitHub: cancelled while it was being saved: the other device's text stays: " + now())
    ok(until(pg, "document.querySelector('.rd-md').innerText.includes('q2')"), "GitHub: and is what the page shows")
    # another device puts back the text this page was opened with: GitHub gives the same text the same sha
    follow("z0"); pg.evaluate("fClose();render()"); opened(pg, fid); edit(pg, "واحد"); saved(pg); follow("z0"); ok(until(pg, "document.querySelector('.rd-md').innerText.includes('z0')"), "GitHub: an earlier text put back on another device is shown: " + pg.inner_text(".rd-md"))
    # … or a text this page saved before: that is not a save of ours whose answer was lost
    edit(pg, "من z0"); phone("q3"); pg.gh.blobs[path] = base64.b64encode("واحد".encode()).decode(); pg.click("[data-fsave]"); until(pg, "!fSaving"); ok(now() == "واحد", "GitHub: nor written over: " + now()); pg.click("[data-fcancel]")
    # over 1 MB the text comes in a second request: when that one fails, the old text is not kept as the new version
    until(pg, "!db.busy()"); pg.evaluate("fClose();render()"); follow("q4"); opened(pg, fid); pg.evaluate("""()=>{const r=db.req.bind(db);window.n=0;db.req=async(u,o)=>{if(u.includes('/git/blobs/')){if(!n++)throw new TypeError('lost');db.req=r;return new Response(JSON.stringify({content:window.big,encoding:'base64'}))}
      const x=await r(u,o);if(!u.includes('/files/')||(o||{}).method==='PUT')return x;const j=await x.json();window.big=j.content;return new Response(JSON.stringify({content:'',encoding:'none',sha:j.sha}))}}""")
    follow("q5"); until(pg, "n===1"); pg.evaluate("fFollow()"); ok(until(pg, "document.querySelector('.rd-md').innerText.includes('q5')"), "GitHub: a big file whose text did not arrive is asked for again: " + pg.inner_text(".rd-md")); pg.evaluate("fClose();render()")
    # a new list that finds a failed file on a page the user has left: the page they are on does not jump
    pg.evaluate("()=>{blobCache.clear();window.bg=blobGet;blobGet=async()=>{throw new Error('net')}}"); pg.evaluate("id=>fOpenLib(id)", fid); pg.evaluate("()=>{blobGet=bg}"); pg.tab("today"); pg.evaluate("()=>{window.jumps=0;const s=scrollTo;window.scrollTo=(...a)=>{jumps++;s(...a)}}"); phone("p7"); pg.evaluate("db.load('files')"); until(pg, "lib.find(x=>x.id==='%s').sha==='sha-p7'" % fid); pg.wait_for_timeout(200)
    ok(pg.evaluate("jumps") == 0, "GitHub: a file that failed to open does not move another section"); pg.evaluate("fClose()")
    # the list with the change arrives while the file is still opening
    pg.evaluate("fClose()"); pg.tab("files"); phone("p4"); pg.evaluate("()=>{blobCache.clear();const g=blobGet;window.go=null;blobGet=async(...a)=>{const x=await g(...a);blobGet=g;await new Promise(r=>window.go=r);return x}}")
    pg.evaluate("id=>{fOpenLib(id)}", fid); until(pg, "!!window.go"); pg.evaluate("db.load('files')"); until(pg, "lib.find(x=>x.id==='%s').sha==='sha-p4'" % fid); pg.evaluate("go()"); until(pg, "!fOpen.loading&&fOpen.sha==='sha-p4'", 3000)
    edit(pg, "بعد p4"); pg.click("[data-fsave]"); until(pg, "!fSaving&&!fEdit", 3000); ok(now() == "بعد p4", "GitHub: the list arrived while the file was opening: an edit is saved, not refused for good: " + now()); pg.evaluate("fClose()")
done()
