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

def download(pg, where):
    a, b = add(pg, "big.png", b"\x89PNG\r\n\x1a\n" + b"0" * 300, "image/png"), add(pg, "b.md"); pg.evaluate("fClose();render()")
    pg.evaluate("()=>{window.bg=blobGet;blobGet=async(p,...r)=>{const x=await bg(p,...r);if(p.includes(%s))await new Promise(r=>window.go=r);return x}}" % json.dumps(pg.evaluate("id=>lib.find(x=>x.id===id).path", a)))
    pg.click(f'[data-fmenu="{a}"]'); pg.click(f'[data-fdlid="{a}"]'); until(pg, "!!window.go"); pg.evaluate("render()")
    ok(pg.locator(".frow2").count() >= 2, f"{where}: a redraw during the download still shows the list")
    opened(pg, b); edit(pg, NEW)
    with pg.expect_download() as d: pg.evaluate("go()")
    ok(d.value.suggested_filename == "big.png", f"{where}: the download has its own name: {d.value.suggested_filename}")
    pg.wait_for_timeout(200); ok(saved(pg) and until(pg, "lib.find(x=>x.name==='b.md').size===%d" % len(NEW.encode())), f"{where}: and the file opened meanwhile is still saved")

with page(1280, 900, build="beta_full.html") as pg:
    typed_text(pg, "account"); download(pg, "account")
    # the second save of an open file: the stored one stays until the new one is up
    fid = pg.evaluate("lib.find(x=>x.name==='b.md').id"); opened(pg, fid); edit(pg, "أول"); saved(pg); wait(pg, lambda: rows(pg)[fid]["path"] in files(pg)); now = rows(pg)[fid]["path"]
    pg.gh.sb.hold = lambda m, p, q: m == "POST" and "/storage/v1/object/notebook/" in p
    edit(pg, "ثاني"); pg.click("[data-fsave]"); wait(pg, lambda: pg.gh.sb.held); pg.wait_for_timeout(500)
    ok(rows(pg)[fid]["path"] == now and now in files(pg), "a second save: the stored file is there while the new one uploads: %s" % sorted(files(pg)))
    for r in pg.gh.sb.held: r.abort()
    pg.gh.sb.held = []; pg.gh.sb.hold = None; until(pg, "!fSaving")
    ok(rows(pg)[fid]["path"] == now and files(pg)[now].decode() == "أول", "the upload failed: the last saved text is still there"); ok(val(pg) == "ثاني", "and what was typed is still in the box")
    ok(saved(pg) and wait(pg, lambda: files(pg)[rows(pg)[fid]["path"]].decode() == "ثاني" and now not in files(pg)), "saving again works, and the old file goes")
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
    typed_text(pg, "GitHub"); download(pg, "GitHub")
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
    ok(base64.b64decode(pg.gh.blobs[path]).decode() == "# تعديل ثان", "GitHub: and the other device's text is not written over"); pg.click("[data-fcancel]")
    ok(until(pg, "document.querySelector('.rd-md').innerText.includes('تعديل ثان')"), "GitHub: «إلغاء» then shows the text that is stored now")
done()
