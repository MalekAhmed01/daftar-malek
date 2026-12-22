# What the review of the beta store's protection (#157) found; each part went wrong before its fix.
from beta_harness import *
A = user("sara@example.com", "pass-a-123")
def row(id, col="tasks"): return sb.rows_of(A, col).get(id)
def start(ctx): pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); pg.on("dialog", lambda d: d.accept()); return pg
SAID = "()=>{window._said=[];const o=toast;toast=function(m,...r){_said.push(m);return o(m,...r)}}"

def deleted_while_closed(ctx):
    """edited offline, the page closed, the task deleted on another device, opened again"""
    sb.put(A, "tasks", "d1", T("كانت هنا")); pg = start(ctx); sb.offline = True; upd(pg, "d1", {"notes": "كلام اتكتب من غير نت"}); pg.wait_for_timeout(400)
    sb.drop(A, "tasks", "d1"); pg.close(); sb.offline = False; pg = open_page(ctx); until(pg, lambda: pg.locator("#toast .toast-undo").count())
    ok("«كانت هنا» اتمسح" in pg.inner_text("#toast"), "opened again: the lost edit is named: " + pg.inner_text("#toast")); ok(row("d1") is None, "and no half-empty task comes back")
    if pg.locator("#toast .toast-undo").count(): pg.evaluate("document.querySelector('#toast .toast-undo').click()")
    until(pg, lambda: row("d1"), 3000); ok((row("d1") or {}).get("notes") == "كلام اتكتب من غير نت" and (row("d1") or {}).get("title") == "كانت هنا", f"«رجوع» brings it back whole, with the edit: {row('d1')}")

def said_saved(ctx):
    pg = start(ctx); pg.evaluate("()=>{const f=db.files.tasks;window.realRows=db.rows.bind(db);db.rows=async()=>{throw new Error('http 500')};f.loaded=false}")
    pg.evaluate("db.load('tasks')"); pg.wait_for_timeout(200); put(pg, "s1", T("والسيرفر واقع")); pg.evaluate("toast('اتحفظ')")
    ok("اتسجّل هنا" in pg.inner_text("#toast"), "a section that could not be read: an edit there is not called saved: " + pg.inner_text("#toast"))
    pg.evaluate("toast('النوت اتحفظت')"); ok("اتسجّل هنا" in pg.inner_text("#toast"), "nor is a note: " + pg.inner_text("#toast"))
    pg.evaluate("()=>{db.rows=realRows}"); ctx.clock.fast_forward(16000); ok(until(pg, lambda: row("s1")), "it is saved when the server is back"); loaded(pg)
    pg.evaluate("toast('اتحفظ')"); ok(pg.inner_text("#toast") == "اتحفظ", "and then the word is said")

def frozen_before_writing(ctx):
    """the phone sleeps between reading the row and writing it; another device changes the row meanwhile"""
    sb.put(A, "tasks", "z1", T("قديم")); pg = start(ctx)
    pg.evaluate("()=>{const o=db.rowsByIds.bind(db);let n=0;db.rowsByIds=async(...a)=>{const r=await o(...a);if(!n++)await new Promise(go=>{window.wake=go});return r}}")
    upd(pg, "z1", {"pri": "red"}); until(pg, lambda: pg.evaluate("!!window.wake")); sb.put(A, "tasks", "z1", T("اتغير من اللاب"))
    pg.clock.set_system_time(testclock.noon().timestamp() + 7200); pg.evaluate("wake()"); ok(until(pg, lambda: row("z1")["pri"] == "red"), "it is saved after waking")
    ok(row("z1")["title"] == "اتغير من اللاب", f"and the other device's change is still there: {row('z1')['title']}")

def clock_put_back(ctx):
    pg = start(ctx); sb.limit = (429, {}); put(pg, "c1", T("الساعة رجعت")); pg.wait_for_timeout(1500); sb.limit = None
    pg.clock.set_system_time(testclock.noon().timestamp() - 86400); pg.evaluate("db.flush('tasks')")
    ok(until(pg, lambda: row("c1")), "asked to wait a minute, then the clock is put back a day: saving does not stop for a day")

def old_queue_full_storage(ctx):
    """a queue stored by the version before, in a browser with no room left"""
    pg = start(ctx); reads = lambda: sum(1 for m, p in sb.log if m == "GET"); was = reads(); n = pg.evaluate("""async()=>{const set=sbLS.set;sbLS.set=(k,v)=>k===db.pk?false:set(k,v);
      const get=sbLS.get,q={tasks:[{t:'set',id:'q1',d:{title:'قديم',area:'work',pri:'blue',status:'open',createdAt:1}}]};sbLS.get=k=>k===db.pk?JSON.parse(JSON.stringify(q)):get(k);
      const a=db.stored().tasks[0].k,b=db.stored().tasks[0].k;db.sync();db.flush('tasks');await new Promise(r=>setTimeout(r,1500));sbLS.set=set;sbLS.get=get;return a===b}""")
    ok(n, "an old edit keeps one key even when the key cannot be stored"); ok(row("q1") is not None, "so it is sent, not read again for ever")
    ok(reads() - was < 12, f"with few requests ({reads() - was})")

run_parts((deleted_while_closed, said_saved, frozen_before_writing, clock_put_back, old_queue_full_storage))
