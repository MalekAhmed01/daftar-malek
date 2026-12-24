# 24 Dec 2026 (#45): two ways the Supabase store could lose or hold back an edit. Each part failed before its fix.
#  1. two devices saving the same row at the same moment: the second write replaced the first, and both said «اتحفظ»
#  2. one row the database cannot store (half an emoji, a NUL character) stopped its whole section, and updates from other devices
from beta_harness import *
A = user("sara@example.com", "pass-a-123")
def row(id, col="tasks"): return sb.rows_of(A, col).get(id)
def start(ctx): pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); pg.on("dialog", lambda d: d.accept()); return pg
def two_devices(ctx): return start(ctx), start(device(ctx.browser))
def tick(pg, item): pg.evaluate("([d,i])=>{db.collection('routine').doc(d).patch({done:{[i]:true}},{done:'map'},{done:{}})}", [TODAY, item])
WRITES = lambda m, path, q: m in ("POST", "PATCH", "DELETE") and path.endswith("/docs")
def writes(id=None): return sum(1 for m, path, q in sb.reqs if WRITES(m, path, q) and (id is None or "id=eq." + id in q))
def saved(*pgs): return all(until(pg, lambda: pg.evaluate("!db.busy()") and pill(pg) == "اتحفظ") for pg in pgs)

def same_row(ctx):
    sb.put(A, "routine", TODAY, {"done": {"r0": True}}); one, two = two_devices(ctx); sb.hold = WRITES
    tick(one, "r1"); tick(two, "r2"); ok(until(one, lambda: two.evaluate("1") and len(sb.held) == 2), "setup: both devices are writing the same day")
    sb.release(); ok(saved(one, two), "both say it is saved")
    ok(row(TODAY, "routine")["done"] == {"r0": True, "r1": True, "r2": True}, f"and both ticks are there: {row(TODAY, 'routine')['done']}")

def same_new_row(ctx):
    one, two = two_devices(ctx); sb.hold = WRITES
    tick(one, "r1"); tick(two, "r2"); ok(until(one, lambda: two.evaluate("1") and len(sb.held) == 2), "setup: both devices are making the same day")
    sb.release(); ok(saved(one, two), "a new day, made on both: both say it is saved")
    ok(row(TODAY, "routine")["done"] == {"r1": True, "r2": True}, f"and both ticks are there: {row(TODAY, 'routine')['done']}")

def deleted_meanwhile(ctx):
    sb.put(A, "tasks", "d1", T("اتمسحت")); sb.put(A, "tasks", "d2", T("باقية")); pg = start(ctx); sb.hold = WRITES
    upd(pg, "d1", {"notes": "تعديل"}); upd(pg, "d2", {"notes": "تعديل"}); until(pg, lambda: sb.held); pg.wait_for_timeout(300); sb.drop(A, "tasks", "d1"); sb.release()
    ok(until(pg, lambda: pg.evaluate("!db.busy()")), "deleted elsewhere while it was being written: the save ends"); ok(row("d1") is None, "the task does not come back")
    ok("«اتمسحت» اتمسح" in pg.inner_text("#toast"), "the lost edit is named: " + pg.inner_text("#toast")); ok(row("d2")["notes"] == "تعديل", "the other edit is saved")

def one_fails(ctx):
    """what was written is not sent again because another row failed"""
    for i in "ab": sb.put(A, "tasks", i, T(i))
    pg = start(ctx); sb.fail_patch = {"b"}; upd(pg, "a", {"notes": "1"}); upd(pg, "b", {"notes": "1"})
    ok(until(pg, lambda: writes("b") >= 2), "setup: the failed row is tried again"); ok(row("a")["notes"] == "1" and writes("a") == 1, f"the row that was saved is sent once ({writes('a')})")
    ok("اتحفظ" != pill(pg), "the pill does not say saved: " + pill(pg)); sb.fail_patch = set(); ok(until(pg, lambda: row("b")["notes"] == "1", 20000), "the other goes out when the server is back")

def never_matches(ctx):
    """a stamp that never fits (it cannot happen on the real server) must not become an endless stream of requests"""
    sb.put(A, "tasks", "n1", T("ثابتة")); pg = start(ctx)
    pg.evaluate("()=>{const o=db.rowsByIds.bind(db);db.rowsByIds=async(n,ids,st)=>{const r=await o(n,ids,st);if(st)for(const k in st)st[k]='2000-01-01T00:00:00+00:00';return r}}")
    n = writes(); upd(pg, "n1", {"notes": "1"}); pg.wait_for_timeout(3500); ok(2 <= writes() - n <= 14, f"few requests: {writes() - n}"); ok(pill(pg) != "اتحفظ", "and it is not called saved: " + pill(pg))

BAD = "['نص ايموجي '+'😀'.slice(0,1),'صفر\\u0000هنا']"
def bad_text(ctx):
    sb.put(A, "notes", "old", {"title": "قديمة", "text": "", "createdAt": 1}); pg = start(ctx)
    pg.evaluate(f"()=>{{const b={BAD},c=db.collection('notes');c.doc('b0').set({{title:'أ',text:b[0],createdAt:1,x:{{[b[0]]:1}}}});c.doc('b1').set({{title:'ب',text:b[1],createdAt:1}});c.doc('ok').set({{title:'سليمة 😀',text:'',createdAt:1}});c.doc('old').update({{text:b[0]}})}}")
    ok(saved(pg), "text with half an emoji or a NUL character is saved: " + pill(pg))
    ok([(row(i, "notes") or {}).get("text") for i in ("b0", "b1", "old")] == ["نص ايموجي ", "صفرهنا", "نص ايموجي "], "without the broken character: %s" % [(row(i, "notes") or {}).get("text") for i in ("b0", "b1", "old")])
    ok(list(row("b0", "notes")["x"]) == ["نص ايموجي "], "nor in the name of a field"); ok((row("ok", "notes") or {}).get("title") == "سليمة 😀", "a whole emoji stays, and the note next to it is saved")

def refused_row(ctx):
    """a row that is still refused holds back only itself"""
    sb.put(A, "tasks", "t1", T("قبل")); sb.refuse = {"bad"}; pg = start(ctx)
    pg.evaluate("()=>{const c=db.collection('notes');c.doc('bad').set({title:'مكسورة',createdAt:1});for(let i=0;i<5;i++)c.doc('g'+i).set({title:'سليمة',createdAt:1})}")
    ok(until(pg, lambda: len(sb.rows_of(A, "notes")) == 5), "the other notes are saved: %d" % len(sb.rows_of(A, "notes")))
    until(pg, lambda: "مكسورة" in pill(pg)); ok("مكسورة" in pill(pg) and "كبير" not in pill(pg), "the pill names the row, and does not call it too big: " + pill(pg))
    n = writes(); pg.wait_for_timeout(3000); ok(writes() == n, "and it is not sent again and again"); sb.put(A, "tasks", "t1", T("بعد")); pg.evaluate("db.poll()")
    ok(until(pg, lambda: pg.evaluate("tasks.find(t=>t.id==='t1').title") == "بعد"), "changes from other devices still arrive")

def poll_goes_on(ctx):
    """one section cannot be saved for now: the others still get what other devices wrote"""
    sb.put(A, "tasks", "t1", T("قبل")); sb.put(A, "notes", "p1", {"title": "ن", "text": "", "createdAt": 1}); pg = start(ctx); sb.fail_patch = {"p1"}
    upd(pg, "p1", {"text": "هنا"}, "notes"); until(pg, lambda: writes("p1")); sb.put(A, "tasks", "t1", T("بعد")); sb.put(A, "notes", "p1", {"title": "من جهاز تاني", "text": "", "createdAt": 1}); pg.evaluate("db.poll()")
    n = len(sb.reqs); pg.evaluate("db.poll()"); ok(not any(m == "GET" and "col=eq.notes" in q and "id=in" not in q for m, _, q in sb.reqs[n:]), "the waiting section itself is not read by the minute check")
    ok(until(pg, lambda: pg.evaluate("tasks.find(t=>t.id==='t1').title") == "بعد", 3000), "a section waiting to be saved does not stop updates of the others")
    ok(pill(pg) != "اتحفظ", "the pill still says it is not saved: " + pill(pg)); sb.fail_patch = set(); ok(until(pg, lambda: row("p1", "notes") == {"title": "من جهاز تاني", "text": "هنا", "createdAt": 1}, 20000), f"and the waiting edit joins the other device's: {row('p1', 'notes')}")

def closed_midway(ctx):
    """the page is closed in the middle of a big save: what was already written is not sent again over a newer edit"""
    ids = ["m%02d" % i for i in range(40)]
    for i in ids: sb.put(A, "tasks", i, T(i))
    pg = start(ctx); n = [0]
    def hold(m, path, q): n[0] += m == "PATCH"; return m == "PATCH" and n[0] > 15
    sb.hold = hold; pg.evaluate("ids=>ids.forEach(i=>db.collection('tasks').doc(i).update({pri:'red'}))", ids); until(pg, lambda: len(sb.held) >= 6); pg.wait_for_timeout(300)
    done = [i for i in ids if row(i)["pri"] == "red"]; ok(0 < len(done) < 40, f"setup: {len(done)} of 40 rows are written"); pg.close(); held, sb.hold, sb.held = sb.held, None, []
    for h in held:
        try: h.abort()
        except Exception: pass
    for i in done: sb.put(A, "tasks", i, T(i, pri="black"))
    pg = open_page(ctx); ok(until(pg, lambda: all(row(i)["pri"] != "blue" for i in ids), 20000), "opened again: the rest is saved"); saved(pg)
    seen = pg.evaluate("ids=>ids.map(i=>tasks.find(t=>t.id===i).pri)", done); ok(set(seen) == {"black"}, "and the screen shows what is on the server: %s" % set(seen))
    ok(all(row(i)["pri"] == "black" for i in done), "and another device's newer edits stay: %s" % {row(i)["pri"] for i in done})

def half_added(ctx):
    """new rows, one refused: the request is split, and a later part fails. The rows already added are not sent again"""
    pg = start(ctx); sb.refuse = {"h3"}; n = [0]
    def after(m, path, q):
        if m == "POST" and path.endswith("/docs"): n[0] += 1; sb.fail_post = n[0] == 3
        return False
    sb.hold = after; pg.evaluate("()=>{for(let i=0;i<4;i++)db.collection('notes').doc('h'+i).set({title:'h'+i,text:'',createdAt:i})}")
    ok(until(pg, lambda: n[0] >= 3), "setup: a later part failed"); pg.wait_for_timeout(300); ok(set(sb.rows_of(A, "notes")) == {"h0", "h1"}, "setup: the first half is added: %s" % set(sb.rows_of(A, "notes")))
    sb.put(A, "notes", "h0", {"title": "من جهاز تاني", "text": "", "createdAt": 0}); sb.fail_post = False; ok(until(pg, lambda: row("h2", "notes"), 15000), "the rest is tried again")
    ok(row("h0", "notes")["title"] == "من جهاز تاني", "a row added before the failure is not written again: " + row("h0", "notes")["title"])

def typed_after_bad(ctx):
    """a journal line with half an emoji, and more typed on it while it is being saved: the line is not doubled"""
    pg = start(ctx); sb.hold = WRITES; pg.evaluate("()=>{window._b='يوم حلو '+'😀'.slice(0,1);db.collection('journal').doc('%s').patch({text:_b},{text:{was:''}},{text:''})}" % TODAY)
    until(pg, lambda: sb.held); pg.evaluate("()=>db.collection('journal').doc('%s').patch({text:_b+' وكمان'},{text:{was:_b}},{text:''})" % TODAY); sb.release()
    ok(saved(pg) and row(TODAY, "journal")["text"] == "يوم حلو  وكمان", "the line is there once: %r" % (row(TODAY, "journal") or {}).get("text"))

def feedback_text(ctx):
    pg = start(ctx); pg.evaluate("()=>{const o=fetch;window._fb=null;window.fetch=(u,x)=>{if(String(u).includes('/feedback'))window._fb=x.body;return o(u,x)}}")
    pg.evaluate("btFeedback()"); pg.evaluate("()=>{document.getElementById('bt-msg').value='رأي '+'😀'.slice(0,1)+'هنا'}"); pg.evaluate("()=>document.getElementById('bt-send').click()")
    until(pg, lambda: pg.evaluate("!!_fb")); ok("ud83d" not in (pg.evaluate("_fb") or "ud83d"), "feedback is sent without half an emoji: %s" % pg.evaluate("_fb"))

def offline_poll(ctx):
    pg = start(ctx); n = [0]; pg.on("requestfailed", lambda q: n.__setitem__(0, n[0] + (q.method == "GET" and "/docs" in q.url)))
    sb.offline = True; pg.evaluate("()=>{db.poll();db.poll()}"); pg.wait_for_timeout(1500); ok(1 <= n[0] <= 4, f"no network: the minute check gives up after two failures in a row, and two do not run together ({n[0]})")

def one_section_down(ctx):
    """the read of one section gets no answer: the sections after it are still read"""
    pg = start(ctx); pg.evaluate("()=>{const o=db.fetchNew.bind(db);db.fetchNew=n=>n===Object.keys(db.files)[0]?Promise.reject(new Error('السيرفر مابيردش')):o(n)}")
    sb.put(A, "notes", "far", {"title": "من جهاز تاني", "text": "", "createdAt": 1}); pg.evaluate("db.poll()"); ok(until(pg, lambda: pg.evaluate("notes.some(n=>n.id==='far')"), 4000), "one section without an answer does not stop the ones after it")

def shown_again(ctx):
    """asked to look while a look is running (the phone was hidden and shown again): it looks once more after it"""
    sb.put(A, "tasks", "w1", T("قبل")); pg = start(ctx); pg.evaluate("()=>{const o=db.fetchNew.bind(db);let n=0;db.fetchNew=async x=>{if(!n++){await new Promise(k=>{window.go=k});throw new Error('net')}return o(x)};db.poll();db.poll()}")
    sb.put(A, "tasks", "w1", T("بعد")); pg.evaluate("go()"); ok(until(pg, lambda: pg.evaluate("tasks.find(t=>t.id==='w1').title") == "بعد", 4000), "a look asked for during another one is not dropped")

def import_bad_text(ctx):
    pg = start(ctx); f = "beta_imp_conflicts.json"
    open(f, "w", encoding="utf8").write('{"data":{"notes":{"i1":{"title":"م","text":"\\ud83d نص","createdAt":1},"i2":{"title":"ن","text":"سليم","createdAt":1}},"tasks":{"x1":{"title":"م","pri\\u0000":"<b>"},"x2":{"title":"م","pri":"red"}}}}')
    pg.click('[data-bt="account"]'); pg.wait_for_timeout(300); pg.set_input_files("#bt-imp", f); until(pg, lambda: len(sb.rows_of(A, "notes")) == 2, 4000); os.remove(f)
    ok({k: v["text"] for k, v in sb.rows_of(A, "notes").items()} == {"i1": " نص", "i2": "سليم"}, "import: a row with half an emoji comes in without it, and the rest too: " + pg.inner_text("#bt-ae"))
    ok(until(pg, lambda: set(sb.rows_of(A, "tasks")) == {"x2"}, 3000), "a field name with a NUL in it does not get past the checks: %s" % sb.rows_of(A, "tasks"))

run_parts((same_row, same_new_row, deleted_meanwhile, one_fails, never_matches, bad_text, refused_row, poll_goes_on, closed_midway, half_added, typed_after_bad, feedback_text, offline_poll, one_section_down, shown_again, import_bad_text))
