# 25 Dec 2026 (#45 step 5): the library and the picture behind a countdown, in an account (Supabase Storage, beta/storage.sql).
# A file's name is written once: an edit goes to a new name, then the row moves to it, then the old file goes.
import base64, os, subprocess, sys
os.environ["DAFTAR_BUILD"] = "beta_full.html"
from harness import *
import testclock
T = testclock.today(); T = T if isinstance(T, str) else T.isoformat()
SAMPLES = [S + "/sample." + x for x in ("md", "pdf", "docx", "png")]
if not all(os.path.exists(f) for f in SAMPLES):
    subprocess.run([sys.executable, S + "/make_fixtures.py"], check=True, stdout=subprocess.DEVNULL)
B = "beta_full.html"
files = lambda pg: pg.gh.sb.files_of(pg.gh.uid)
rows = lambda pg: pg.gh.sb.rows_of(pg.gh.uid, "files")

def wait(pg, f, timeout=6000):
    """until f() is true (a Python check of the fake server)"""
    for _ in range(timeout // 100):
        if f(): return True
        pg.wait_for_timeout(100)
    return False

def md_id(pg): return pg.evaluate("lib.find(x=>x.type==='md').id")
def open_md(pg):
    fid = md_id(pg); pg.click(f'[data-fopen="{fid}"]'); until(pg, "fOpen&&!fOpen.loading&&!!document.querySelector('[data-fedit]')"); return fid

with page(1280, 900, build=B) as pg:
    ok(pg.evaluate("NV_NOTES.includes('files')"), "the library is in the switch at the top of the notes")
    pg.tab("files"); ok(until(pg, "!!document.querySelector('#f-up2')"), "the library opens in an account")
    pg.set_input_files("#f-up2", SAMPLES)
    ok(wait(pg, lambda: len(files(pg)) == 4 and len(rows(pg)) == 4), "4 files in the account's folder and 4 rows: %s" % sorted(files(pg)))
    ok(all(r["path"] in files(pg) for r in rows(pg).values()), "every row names its file")
    ok(all(re.fullmatch(r"files/f[a-z0-9]+-[a-z0-9]+", p) for p in files(pg)), "names Storage accepts, with a version: %s" % sorted(files(pg)))
    ok(files(pg)[rows(pg)[md_id(pg)]["path"]] == open(SAMPLES[0], "rb").read(), "the bytes are the file's")
    until(pg, "document.querySelectorAll('.frow2').length===4")
    pg.evaluate("Object.defineProperty(navigator,'pdfViewerEnabled',{get:()=>true,configurable:true})")   # the headless browser of the tests has no viewer
    for t, sel in [("md", ".rd-md .task-li"), ("docx", ".rd-doc h2,.rd-doc h1,.rd-doc p"), ("pdf", ".rd-pdf"), ("img", ".rd-img img")]:
        fid = pg.evaluate(f"lib.find(x=>x.type==='{t}').id"); pg.click(f'[data-fopen="{fid}"]')
        ok(until(pg, f"!!document.querySelector({json.dumps(sel)})"), f"{t} renders"); pg.click("[data-fback]"); until(pg, "!fOpen")
    # an edit: a new name, the row moves to it, the old file goes
    fid = open_md(pg); old = rows(pg)[fid]["path"]
    pg.click("[data-fedit]"); pg.fill("#fv-text", "# جديد\nسطر"); pg.click("[data-fsave]")
    ok(wait(pg, lambda: rows(pg)[fid]["path"] != old and old not in files(pg)), "saved under a new name, the old one deleted")
    ok(files(pg)[rows(pg)[fid]["path"]].decode() == "# جديد\nسطر", "with what was typed")
    ok(until(pg, "!fEdit"), "back to reading")
    # a second edit straight after works too
    now = rows(pg)[fid]["path"]; pg.click("[data-fedit]"); pg.fill("#fv-text", "تاني"); pg.click("[data-fsave]")
    ok(wait(pg, lambda: rows(pg)[fid]["path"] != now and len(files(pg)) == 4) and files(pg)[rows(pg)[fid]["path"]].decode() == "تاني", "and again")
    until(pg, "!fEdit")
    # another device saved this file meanwhile: this older copy does not replace it
    other = "files/%s-other1" % fid
    pg.gh.sb.put_file(pg.gh.uid, other, "من الموبايل".encode()); pg.gh.sb.put(pg.gh.uid, "files", fid, {**rows(pg)[fid], "path": other})
    count = len(files(pg))
    pg.click("[data-fedit]"); pg.fill("#fv-text", "نسخة قديمة"); pg.click("[data-fsave]")
    ok(until(pg, "document.body.innerText.includes('من جهاز آخر')"), "it says the file was changed on another device")
    pg.wait_for_timeout(600)
    ok(rows(pg)[fid]["path"] == other and files(pg)[other].decode() == "من الموبايل", "the other device's edit stays")
    ok(len(files(pg)) == count, "and nothing is left behind: %s" % sorted(files(pg)))
    ok(pg.input_value("#fv-text") == "نسخة قديمة", "what was typed is still on screen")
    pg.click("[data-fback]"); pg.click("[data-fback]"); until(pg, "!fOpen")
    ok(open_md(pg) == fid and "من الموبايل" in pg.inner_text(".rd-md"), "opened again: the other device's text")
    pg.click("[data-fback]"); until(pg, "!fOpen")
    # saved twice on a slow line: one save, and no false «another device»
    fid = open_md(pg); pg.click("[data-fedit]"); pg.fill("#fv-text", "مرتين"); was = len(files(pg))
    pg.evaluate("()=>{window.said=[];const t=toast;toast=m=>{said.push(m);t(m)};fSave();fSave()}")
    ok(until(pg, "!fEdit") and not pg.evaluate("said.some(m=>m.includes('من جهاز آخر'))"), "a double save is one save: %s" % pg.evaluate("said"))
    ok(len(files(pg)) == was and files(pg)[rows(pg)[fid]["path"]].decode() == "مرتين", "and one file")
    # the row was saved but the answer was lost: the next save goes on, it was this device
    pg.click("[data-fedit]"); pg.fill("#fv-text", "الرد ضاع")
    pg.evaluate("()=>{window.real=sbReplace;sbReplace=async(...a)=>{await real(...a);sbReplace=real;throw new Error('net')}}")
    pg.click("[data-fsave]"); ok(until(pg, "said.some(m=>m.includes('ماتحفظش'))"), "a lost answer: not said to be saved")
    pg.fill("#fv-text", "تاني بعد الرد"); pg.click("[data-fsave]")
    ok(until(pg, "!fEdit") and not pg.evaluate("said.some(m=>m.includes('من جهاز آخر'))"), "saving again works")
    ok(files(pg)[rows(pg)[fid]["path"]].decode() == "تاني بعد الرد" and len(files(pg)) == was, "one file, the last text: %s" % sorted(files(pg)))
    # the sign-in ran out in the middle: it is renewed and the file is saved
    pg.click("[data-fedit]"); pg.fill("#fv-text", "بعد انتهاء الجلسة"); pg.gh.sb.expire_access(); pg.click("[data-fsave]")
    ok(until(pg, "!fEdit") and files(pg)[rows(pg)[fid]["path"]].decode() == "بعد انتهاء الجلسة", "an expired sign-in is renewed")
    # an upload on its way counts as unsent work
    ok(pg.evaluate("()=>{fBusy++;const e=new Event('beforeunload',{cancelable:true});dispatchEvent(e);fBusy--;return e.defaultPrevented}"), "closing the page during an upload asks first")
    ok(pg.evaluate("async()=>{fBusy++;const w=await btUnsaved();fBusy--;return !!w}"), "and so does signing out")
    # the copy of the data says that it has no files
    pg.evaluate("btAccount()"); ok("الملفات" in pg.inner_text("#bt-acc"), "the account box says the copy has no files"); pg.evaluate("btClose('bt-acc')")
    pg.click("[data-fback]"); until(pg, "!fOpen")
    # delete: the file and the row, also when another device moved the row after this list was read
    pg.click(f'[data-fopen="{fid}"]'); until(pg, "!!document.querySelector('[data-fdel]')")
    path = "files/%s-moved1" % fid; old = rows(pg)[fid]["path"]
    pg.gh.sb.put_file(pg.gh.uid, path, b"x"); pg.gh.sb.files.pop(pg.gh.uid + "/" + old); pg.gh.sb.put(pg.gh.uid, "files", fid, {**rows(pg)[fid], "path": path})
    pg.click(f'[data-fdel="{fid}"]'); pg.click(f'[data-fdel="{fid}"]')
    ok(wait(pg, lambda: path not in files(pg) and fid not in rows(pg)), "deleted: the file and its row")
    # no network: nothing is half saved
    pg.gh.offline = True; n = len(rows(pg))
    pg.set_input_files("#f-up", [SAMPLES[0]])
    ok(until(pg, "document.body.innerText.includes('ماترفعش')"), "with no network it says the file was not uploaded")
    ok(len(rows(pg)) == n and pg.evaluate("lib.length") == n, "and no row without a file")
    pg.gh.offline = False
    # the account can be deleted while it has files
    ok(len(files(pg)) > 0, "there are files")
    pg.evaluate("btAccount()"); pg.click('[data-bt="del"]'); pg.fill("#bt-delw", "امسح"); pg.click('[data-bt="del-go"]')
    ok(until(pg, "document.body.innerText.includes('اتمسحت داتاه')"), "the account is deleted")
    ok(not pg.gh.sb.files and not pg.gh.sb.docs, "with its files and rows")

with page(400, 850, build=B) as pg:
    pg.tab("files"); until(pg, "!!document.querySelector('#f-up2')")
    pg.gh.sb.bucket = False; pg.set_input_files("#f-up2", [SAMPLES[0]])
    ok(until(pg, "document.body.innerText.includes('ماترفعش')") and not rows(pg), "no place for files on the server: it says so, no row")
    pg.gh.sb.bucket = True
    # the picture behind a countdown
    until(pg, "loaded&&cdnReady"); pg.evaluate("cdnOn=true;cdnSave()"); pg.tab("countdown"); pg.click("[data-cdn-add]")
    pg.fill("#cdn-t", "رحلة"); pg.fill("#cdn-d", T); pg.fill("#cdn-h", "18:30")
    ok(pg.locator("#cdn-file").count() == 1, "an account's countdown offers a picture of your own")
    b = base64.b64decode(pg.evaluate("()=>{const k=document.createElement('canvas');k.width=600;k.height=400;k.getContext('2d').fillRect(0,0,9,9);return k.toDataURL('image/jpeg').split(',')[1]}"))
    pg.set_input_files("#cdn-file", {"name": "a.jpg", "mimeType": "image/jpeg", "buffer": b}); until(pg, "cdnDraft.bg==='photo'")
    pg.click("#cdn-form button[type=submit]"); ok(until(pg, "cdnItems.length===1&&!cdnDraft"), "saved")
    p = "files/cdn/%s.jpg" % pg.evaluate("cdnItems[0].img")
    ok(wait(pg, lambda: list(files(pg)) == [p]), "one file in the account's folder %s" % sorted(files(pg)))
    pg.evaluate("indexedDB.deleteDatabase('daftar-cdn')"); pg.reload(); until(pg, "loaded&&cdnReady"); pg.evaluate("goView('countdown')")
    ok(until(pg, "getComputedStyle(document.querySelector('.cdn-card .cdn-tile')).backgroundImage.includes('blob:')"), "another device gets the picture")
    pg.click("[data-cdn-edit]"); pg.click("[data-cdn-del]"); until(pg, "!cdnItems.length"); pg.clock.run_for(9000)
    ok(wait(pg, lambda: not files(pg)), "a deleted card takes its picture with it")
done()
