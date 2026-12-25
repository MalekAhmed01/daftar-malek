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

def sign_out_with_a_new_note_open(b):
    ctx = device(b, 1280, 900); pg = start(ctx); pg.evaluate("goView('notes')"); pg.click("[data-kcopen]"); pg.wait_for_selector("#n-text"); pg.fill("#n-text", "نوت جديدة"); pg.evaluate("btAccount()"); pg.evaluate("document.querySelector('[data-bt=logout]').click()")   # from the keyboard: no press outside the box, which would save it
    ok(gone(pg), "signed out with a new note open"); ok("نوت جديدة" in json.dumps(sb.rows_of(A, "notes"), ensure_ascii=False), "it was saved first"); ctx.close()

def two_tabs(b):
    """signed out in one tab while a note is being written in the other"""
    ctx = device(b, 1280, 900); sb.put(A, "notes", "n1", {"title": "نوت", "text": "قديم", "createdAt": 1}); one = start(ctx); two = start(ctx)
    for t in ("kOpen('n1')", "kcOpen()"):
        two.evaluate("goView('notes')"); until(two, lambda: two.evaluate("notes.length") >= 1); two.evaluate(t); box = "#km-text" if "n1" in t else "#n-text"; two.wait_for_selector(box); two.fill(box, "من التاب الثاني"); leave(one); ok(gone(one) and gone(two), f"{t}: signed out in one tab: both are at the sign-in screen"); two.wait_for_timeout(600)
        left = two.evaluate("Object.keys(localStorage).filter(k=>/^sbdb:.*:cache$/.test(k))"); ok(left == [], f"{t}: the other tab does not write the notebook back: {left}")
        login(one, "sara@example.com", "pass-a-123"); ok(until(one, lambda: "من التاب الثاني" in json.dumps(sb.rows_of(A, "notes"), ensure_ascii=False)), f"{t}: and its words are sent at the next sign-in"); two.reload(); until(two, lambda: two.evaluate("typeof db!=='undefined'&&!!db&&!db.busy()")); sb.put(A, "notes", "n1", {"title": "نوت", "text": "قديم", "createdAt": 1}); [sb.drop(A, "notes", i) for i in list(sb.rows_of(A, "notes")) if i != "n1"]; two.reload(); one.reload(); two.wait_for_timeout(500)
    ctx.close()

def reading_in_the_other_tab(b):
    """a book open in the second tab: the page reached in it is kept"""
    ctx = device(b, 1280, 900); sb.put(A, "tasks", "r1", {"title": "كتاب", "area": "study", "kind": "book", "status": "open", "book": {"total": 200, "page": 40}, "createdAt": 1}); one = start(ctx); two = start(ctx); until(two, lambda: two.evaluate("tasks.some(t=>t.id==='r1')"))
    two.evaluate("()=>{bkOpen='r1';bkStart=40;bkDoc={numPages:200};const d=document.createElement('div');d.innerHTML='<input id=\"br-page\" value=\"90\"><textarea id=\"br-note\"></textarea>';document.body.append(d)}"); leave(one); ok(gone(two), "signed out in the first tab")
    login(one, "sara@example.com", "pass-a-123"); ok(until(one, lambda: sb.rows_of(A, "tasks")["r1"]["book"]["page"] == 90), "the page reached is sent at the next sign-in: %s" % sb.rows_of(A, "tasks")["r1"]["book"]["page"]); ctx.close()

def an_answer_on_its_way(b):
    """the second tab has unsent words, so it is not stopped: an answer that comes before it closes does not store the notebook again"""
    ctx = device(b, 1280, 900); pg = start(ctx); two = start(ctx)
    two.evaluate("()=>{const r=db.remember.bind(db);db.sync=(s=>function(){const x=s.apply(this,arguments);if(!sbSess)setTimeout(()=>r('tasks'),0);return x})(db.sync)}"); two.evaluate("goView('notes')"); two.evaluate("kcOpen()"); two.fill("#n-text", "كلام"); leave(pg); ok(gone(pg) and gone(two), "signed out")
    left = two.evaluate("Object.keys(localStorage).filter(k=>/^sbdb:.*:cache$/.test(k))"); ok(left == [], "no offline copy is left: %s" % left); ctx.close()

def closing_the_box_meanwhile(b):
    ctx = device(b, 1280, 900); pg = start(ctx); sb.hold = lambda m, p, q: "/logout" in p; leave(pg); until(pg, lambda: sb.held); pg.evaluate("document.querySelector('[data-bt=close-acc]').click()")
    ok(pg.locator("#bt-acc").count() == 1, "while it signs out the box cannot be closed: nothing can be typed that would be lost"); sb.release(); ok(gone(pg), "signed out"); ctx.close()

def a_poll_while_it_signs_out(b):
    """the server ends the session first: a poll answered then must not open a sign-in window that the reload takes away a moment later, with what was typed in it"""
    ctx = device(b, 1280, 900); pg = start(ctx); sb.hold = lambda m, p, q: "/logout" in p; leave(pg); until(pg, lambda: sb.held); sb.access.clear(); sb.refresh.clear(); pg.evaluate("()=>{db.poll()}"); pg.wait_for_timeout(1200)
    ok(pg.locator("#bt-login").count() == 0, "no sign-in window over the page that is being left"); sb.release(); ok(gone(pg), "then the sign-in screen, once"); ctx.close()

def a_late_answer(b):
    """the assistant's answer that comes after the wipe does not leave the chat for the next person"""
    ctx = device(b, 1280, 900); pg = start(ctx); pg.evaluate("()=>{btWipeLocal();aiMsgs.push({role:'user',text:'سر'});aiKeep()}"); left = pg.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('beta:')&&k!=='beta:ev-dev')")
    ok(left == [], "the chat is not kept: %s" % left); ctx.close()

def written_after_the_wipe(b):
    ctx = device(b, 1280, 900); pg = start(ctx); sb.hold = lambda m, p, q: m == "GET" and "/rest/v1/docs" in p; pg.evaluate("()=>{db.poll()}"); until(pg, lambda: sb.held)
    pg.evaluate("()=>{btWipeLocal();db.collection('notes').doc('late').set({text:'متأخر'})}"); sb.release(); pg.wait_for_timeout(1000)
    ok(pg.evaluate(LEFT) == [], "an edit, or a poll on its way, that comes after the wipe stores nothing: %s" % pg.evaluate(LEFT)); ok(pg.locator("#bt-login").count() == 0, "and opens no sign-in window over the page"); ctx.close()

def delete_during_an_upload(b):
    ctx = device(b, 1280, 900); C = user("lina@example.com", "pass-c-789"); pg = start(ctx, ("lina@example.com", "pass-c-789")); upload(pg); pg.evaluate("btAccount()"); delete(pg)
    ok(until(pg, lambda: "بيترفع" in pg.inner_text("#bt-dele")) and "lina@example.com" in sb.users, "a file on its way: the account is not deleted yet, and it says why")
    sb.release(); until(pg, lambda: pg.evaluate("!fBusy&&!db.busy()")); ok(len(sb.files_of(C)) == 1, "setup: the file arrived"); pg.click('[data-bt="del-go"]')
    ok(until(pg, lambda: "اتمسحت داتاه" in pg.inner_text("body")), "then it is deleted"); pg.wait_for_timeout(800)
    ok("lina@example.com" not in sb.users and not sb.files_of(C) and not sb.rows_of(C), "with its file and rows"); ok(pg.evaluate(LEFT) == [], "nothing is left in the browser: %s" % pg.evaluate(LEFT))
    ok(pg.errs == [], "the page does not go on running without its parts: %s" % pg.errs); pg.reload(); ok(gone(pg), "opened again: the sign-in screen"); ctx.close()

def delete_while_a_picture_uploads(b):
    ctx = device(b, 1280, 900); C = user("mona@example.com", "pass-m-111"); pg = start(ctx, ("mona@example.com", "pass-m-111")); until(pg, lambda: pg.evaluate("loaded&&cdnReady")); pg.evaluate("cdnOn=true;cdnSave()"); pg.evaluate("goView('countdown')"); pg.click("[data-cdn-add]"); pg.fill("#cdn-t", "رحلة"); pg.fill("#cdn-d", TODAY)
    import base64; jpg = base64.b64decode(pg.evaluate("()=>{const k=document.createElement('canvas');k.width=60;k.height=40;k.getContext('2d').fillRect(0,0,9,9);return k.toDataURL('image/jpeg').split(',')[1]}"))
    pg.set_input_files("#cdn-file", {"name": "a.jpg", "mimeType": "image/jpeg", "buffer": jpg}); until(pg, lambda: pg.evaluate("cdnDraft.bg==='photo'")); sb.hold = lambda m, p, q: m == "POST" and "/storage/v1/object/notebook/" in p; pg.click("#cdn-form button[type=submit]"); until(pg, lambda: sb.held)
    pg.evaluate("btAccount()"); delete(pg); ok(until(pg, lambda: "بيترفع" in pg.inner_text("#bt-dele")) and "mona@example.com" in sb.users, "a countdown picture on its way: not deleted yet either"); sb.release(); ctx.close()

def deleted_but_the_answer_was_lost(b):
    """the second press finds an empty account: the PDFs kept before they had an owner still go"""
    ctx = device(b, 1280, 900); D = user("hana@example.com", "pass-h-222"); sb.put(D, "tasks", "h1", {"title": "كتاب", "status": "open", "book": {"total": 10}, "createdAt": 1}); pg = start(ctx, ("hana@example.com", "pass-h-222"))
    pg.evaluate("()=>bkStore('readwrite',s=>s.put({name:'x.pdf',blob:new Blob(['%PDF-']),at:'1'},'h1'))"); pg.evaluate("()=>{const r=sbDeleteAccount;sbDeleteAccount=async()=>{sbDeleteAccount=r;tasks=[];trash=[];throw new Error('net')}}")
    pg.evaluate("btAccount()"); delete(pg); until(pg, lambda: pg.inner_text("#bt-dele")); pg.click('[data-bt="del-go"]'); until(pg, lambda: "اتمسحت داتاه" in pg.inner_text("body")); ok(until(pg, lambda: pg.evaluate("()=>bkStore('readonly',s=>s.getAllKeys())") == []), "pressed again after a lost answer: the PDFs go too"); ctx.close()

def the_books_pdfs(b):
    ctx = device(b, 1280, 900); D = user("nour@example.com", "pass-d-000"); sb.put(D, "tasks", "b1", {"title": "كتاب", "kind": "book", "status": "open", "book": {"total": 10}, "createdAt": 1}); pg = start(ctx, ("nour@example.com", "pass-d-000"))
    keys = "()=>bkStore('readonly',s=>s.getAllKeys())"
    pg.evaluate("()=>bkStore('readwrite',(s,c)=>{s.put({name:'x.pdf',blob:new Blob(['%PDF-']),at:'1'},'b1');c.put({at:'1',data:''},'b1');s.put({name:'y.pdf',blob:new Blob(['%PDF-']),at:'2',of:'someone-else'},'b9')})")
    pg.evaluate("async()=>{tasks.push({id:'b2',title:'كتاب ثان',book:{}});await bkUpload('b2',new File(['%PDF-1.4'],'z.pdf',{type:'application/pdf'}))}"); pg.evaluate("()=>{tasks=tasks.filter(t=>t.id!=='b2')}")
    ok(sorted(pg.evaluate(keys)) == ["b1", "b2", "b9"], "setup: a book's PDF, one whose book was deleted since, and another account's: %s" % pg.evaluate(keys))
    pg.evaluate("btAccount()"); delete(pg); ok(until(pg, lambda: "اتمسحت داتاه" in pg.inner_text("body")), "the account is deleted")
    ok(until(pg, lambda: pg.evaluate(keys) == ["b9"]), "its PDFs are off the device, the other account's stays: %s" % pg.evaluate(keys)); ok(pg.evaluate("()=>bkStore('readonly',(s,c)=>c.getAllKeys())") == [], "the covers too"); ctx.close()

PARTS = (sign_out_after_typing, sign_out_after_typing_in_the_journal, sign_out_with_no_network, sign_out_with_an_unsaved_file, sign_out_with_a_new_note_open, two_tabs, reading_in_the_other_tab, an_answer_on_its_way, closing_the_box_meanwhile, a_poll_while_it_signs_out, a_late_answer,
         written_after_the_wipe, delete_during_an_upload, delete_while_a_picture_uploads, deleted_but_the_answer_was_lost, the_books_pdfs)
with sync_playwright() as p:
    b = p.chromium.launch()
    for f in PARTS:
        try: f(b)
        except Exception as e: ok(False, "%s: %s" % (f.__name__, str(e)[:300]))
        sb.offline = False; sb.hold = None; sb.held = []
    b.close()
done()
