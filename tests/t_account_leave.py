# 25 Dec 2026 (review of #191): leaving an account. Signing out sends what was just typed and leaves nothing of the notebook in the browser;
# deleting the account waits for a file on its way, and takes the books' PDFs of this account off the device.
from beta_harness import *
A = user("sara@example.com", "pass-a-123"); B = user("omar@example.com", "pass-b-456")
LEFT = "Object.keys(localStorage).filter(k=>/^sbdb:.*:(cache|pending|patches|rules)$/.test(k)||k==='daftar-beta-session')"
FILE = {"name": "a.md", "mimeType": "text/markdown", "buffer": "خاص".encode()}
def start(ctx, who=("sara@example.com", "pass-a-123")):
    pg = open_page(ctx); pg.on("dialog", lambda d: d.accept())
    if pg.locator("#bt-login").count(): login(pg, *who)
    return pg
def leave(pg): pg.evaluate("btAccount()"); pg.click('[data-bt="logout"]')
def says(pg): return pg.inner_text("#bt-ae") if pg.locator("#bt-ae").count() else ""
def gone(pg): return until(pg, lambda: pg.locator("#bt-login").count() == 1)
def upload(pg):
    """a file on its way: the server has not answered yet"""
    pg.evaluate("goView('files')"); sb.hold = lambda m, p, q: m == "POST" and "/storage/v1/object/notebook/" in p
    pg.wait_for_selector("#f-up", state="attached"); pg.set_input_files("#f-up", FILE); until(pg, lambda: sb.held)
def delete(pg): pg.click('[data-bt="del"]'); pg.fill("#bt-delw", "امسح"); pg.click('[data-bt="del-go"]')

def sign_out_after_typing(b):
    ctx = device(b, 1280, 900); sb.put(A, "notes", "n1", {"title": "نوت", "text": "قديم", "createdAt": 1}); pg = start(ctx)
    pg.evaluate("goView('notes')"); until(pg, lambda: pg.evaluate("notes.length") == 1); pg.evaluate("kOpen('n1')"); pg.wait_for_selector("#km-text"); pg.fill("#km-text", "آخر كلام"); leave(pg)
    ok(gone(pg), "signed out right after typing in a note"); pg.wait_for_timeout(500)
    ok(sb.rows_of(A, "notes")["n1"]["text"] == "آخر كلام", "the words were sent first: " + sb.rows_of(A, "notes")["n1"]["text"])
    ok(pg.evaluate(LEFT) == [], "and nothing of the notebook is left in the browser: %s" % pg.evaluate(LEFT)); ctx.close()

def sign_out_after_typing_in_the_journal(b):
    ctx = device(b, 1280, 900); pg = start(ctx); pg.evaluate("goView('journal')"); pg.click("#j-text"); pg.keyboard.type("يوم جميل"); leave(pg)
    ok(gone(pg), "signed out right after typing in the journal"); pg.wait_for_timeout(500)
    ok("يوم جميل" in json.dumps(sb.rows_of(A, "journal"), ensure_ascii=False), "the day was sent first"); ok(pg.evaluate(LEFT) == [], "nothing is left: %s" % pg.evaluate(LEFT)); ctx.close()

def sign_out_with_no_network(b):
    ctx = device(b, 1280, 900); sb.put(A, "notes", "n1", {"title": "نوت", "text": "قديم", "createdAt": 1}); pg = start(ctx)
    pg.evaluate("goView('notes')"); until(pg, lambda: pg.evaluate("notes.length") == 1); pg.evaluate("kOpen('n1')"); pg.wait_for_selector("#km-text"); sb.offline = True; pg.fill("#km-text", "من غير نت"); leave(pg)
    ok(until(pg, lambda: says(pg)) and pg.locator("#bt-login").count() == 0, "with no network the words cannot be sent: it does not sign out, and says why: " + says(pg)); sb.offline = False; ctx.close()

def sign_out_with_an_unsaved_file(b):
    ctx = device(b, 1280, 900); pg = start(ctx); pg.evaluate("goView('files')"); pg.set_input_files("#f-up", FILE); until(pg, lambda: pg.evaluate("lib.length&&!db.busy()"))
    pg.evaluate("fOpenLib(lib[0].id)"); pg.click("[data-fedit]"); pg.fill("#fv-text", "لم يُحفظ"); leave(pg)
    ok(until(pg, lambda: "غير محفوظ" in says(pg)), "text in an open file that was not saved: it says so instead of signing out: " + says(pg))
    pg.evaluate("btClose('bt-acc')"); ok(pg.input_value("#fv-text") == "لم يُحفظ", "and the text is still there"); pg.click("[data-fsave]"); until(pg, lambda: pg.evaluate("!fEdit&&!fSaving")); leave(pg); ok(gone(pg), "saved: now it signs out"); ctx.close()

def written_after_the_wipe(b):
    ctx = device(b, 1280, 900); pg = start(ctx); pg.evaluate("()=>{btWipeLocal();db.collection('notes').doc('late').set({text:'متأخر'});db.poll()}"); pg.wait_for_timeout(1200)
    ok(pg.evaluate(LEFT) == [], "an edit that comes after the wipe stores nothing: %s" % pg.evaluate(LEFT)); ok(pg.locator("#bt-login").count() == 0, "and opens no sign-in window over the page"); ctx.close()

def delete_during_an_upload(b):
    ctx = device(b, 1280, 900); C = user("lina@example.com", "pass-c-789"); pg = start(ctx, ("lina@example.com", "pass-c-789")); upload(pg); pg.evaluate("btAccount()"); delete(pg)
    ok(until(pg, lambda: "بيترفع" in pg.inner_text("#bt-dele")) and "lina@example.com" in sb.users, "a file on its way: the account is not deleted yet, and it says why")
    sb.release(); until(pg, lambda: pg.evaluate("!fBusy&&!db.busy()")); ok(len(sb.files_of(C)) == 1, "setup: the file arrived"); pg.click('[data-bt="del-go"]')
    ok(until(pg, lambda: "اتمسحت داتاه" in pg.inner_text("body")), "then it is deleted"); pg.wait_for_timeout(800)
    ok("lina@example.com" not in sb.users and not sb.files_of(C) and not sb.rows_of(C), "with its file and rows"); ok(pg.evaluate(LEFT) == [], "nothing is left in the browser: %s" % pg.evaluate(LEFT))
    ok(pg.errs == [], "the page does not go on running without its parts: %s" % pg.errs); pg.reload(); ok(gone(pg), "opened again: the sign-in screen"); ctx.close()

def the_books_pdfs(b):
    ctx = device(b, 1280, 900); D = user("nour@example.com", "pass-d-000"); sb.put(D, "tasks", "b1", {"title": "كتاب", "kind": "book", "status": "open", "book": {"total": 10}, "createdAt": 1}); pg = start(ctx, ("nour@example.com", "pass-d-000"))
    keys = "()=>bkStore('readonly',s=>s.getAllKeys())"
    pg.evaluate("()=>bkStore('readwrite',(s,c)=>{s.put({name:'x.pdf',blob:new Blob(['%PDF-']),at:'1'},'b1');c.put({at:'1',data:''},'b1');s.put({name:'y.pdf',blob:new Blob(['%PDF-']),at:'2',of:'someone-else'},'b9')})")
    pg.evaluate("async()=>{tasks.push({id:'b2',title:'كتاب ثان',book:{}});await bkUpload('b2',new File(['%PDF-1.4'],'z.pdf',{type:'application/pdf'}))}"); pg.evaluate("()=>{tasks=tasks.filter(t=>t.id!=='b2')}")
    ok(sorted(pg.evaluate(keys)) == ["b1", "b2", "b9"], "setup: a book's PDF, one whose book was deleted since, and another account's: %s" % pg.evaluate(keys))
    pg.evaluate("btAccount()"); delete(pg); ok(until(pg, lambda: "اتمسحت داتاه" in pg.inner_text("body")), "the account is deleted")
    ok(until(pg, lambda: pg.evaluate(keys) == ["b9"]), "its PDFs are off the device, the other account's stays: %s" % pg.evaluate(keys)); ok(pg.evaluate("()=>bkStore('readonly',(s,c)=>c.getAllKeys())") == [], "the covers too"); ctx.close()

PARTS = (sign_out_after_typing, sign_out_after_typing_in_the_journal, sign_out_with_no_network, sign_out_with_an_unsaved_file, written_after_the_wipe, delete_during_an_upload, the_books_pdfs)
with sync_playwright() as p:
    b = p.chromium.launch()
    for f in PARTS:
        try: f(b)
        except Exception as e: ok(False, "%s: %s" % (f.__name__, str(e)[:300]))
        sb.offline = False; sb.hold = None; sb.held = []
    b.close()
done()
