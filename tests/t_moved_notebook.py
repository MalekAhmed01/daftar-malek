# 26 Dec 2026 (#45, review of #204): after the move to an account the old notebook (data in GitHub) is to read only. data/moved.json is the mark.
from harness import *
import testclock
T = testclock.today().isoformat()
MARK = "data/moved.json"
def mark(pg): pg.gh.put_text(MARK, "{}")
def unmark(pg): pg.gh.files.pop(MARK); pg.gh.shas.pop(MARK)
def look(pg): pg.evaluate("()=>{db.looked=0;return db.poll()}")
def wait(pg, f, timeout=8000):
    for _ in range(timeout // 100):
        if f(): return True
        pg.wait_for_timeout(100)
    return False
def ready(pg): ok(until(pg, "loaded&&!!notesCol&&!!meetCol&&!db.busy()", 15000), "setup: open"); pg.gh.commits.clear()
def moved(pg): return until(pg, "db.moved&&!document.querySelector('#moved').hidden")
def quick(pg, t): pg.tab("today"); pg.fill("#qa-title", t); pg.press("#qa-title", "Enter")
def sent(pg): return wait(pg, lambda: pg.evaluate("!db.busy()"), 15000)
NOTE = "db.collection('notes').doc('n1').set({title:'نوت',text:'قديم',createdAt:1})"
TASK = "db.collection('tasks').doc('t1').set({title:'مهمة قديمة',area:'work',pri:'blue',status:'open',planDate:%s,createdAt:1})" % json.dumps(T)

def open_when_it_moves():
    with page(1280, 900) as pg:
        ready(pg); pg.evaluate(NOTE); pg.evaluate(TASK); sent(pg); n = pg.gh.count("GET", "/contents/data$"); quick(pg, "مهمة عادية"); sent(pg)
        ok("مهمة عادية" in pg.gh.files["data/tasks.json"] and pg.gh.count("GET", "/contents/data$") == n and pg.locator("#moved").is_hidden(), "no mark: it saves as before, with no question more, and there is no bar")
        # words typed a moment before the mark is seen are sent first
        pg.tab("notes"); pg.evaluate("kOpen('n1')"); pg.wait_for_selector("#km-text"); pg.fill("#km-text", "آخر كلام"); mark(pg); look(pg)
        ok(moved(pg) and sent(pg) and pg.gh.load_json("notes")["n1"]["text"] == "آخر كلام", "the mark is seen: what was just typed is sent first"); a = pg.locator("#moved a"); ok("للقراءة فقط" in pg.inner_text("#moved") and a.get_attribute("href") == "beta/", "a bar says it is to read only, with a link: " + pg.inner_text("#moved"))
        ok(pg.evaluate("document.querySelector('#km-text').readOnly"), "the box that was open takes no more words"); pg.keyboard.press("Escape"); pg.gh.commits.clear()
        # nothing is saved, on the screen or in GitHub, and it says so
        pg.tab("today"); pg.click("#qa-title"); pg.keyboard.type("مهمة جديدة"); ok(pg.input_value("#qa-title") == "" and "انتقل" in pg.inner_text("#toast"), "a box cannot be typed in, and it says why: " + pg.inner_text("#toast"))
        pg.evaluate("toast('x')"); pg.click('[data-toggle="t1"]'); pg.wait_for_timeout(400); ok("انتقل" in pg.inner_text("#toast") and pg.evaluate("tasks.find(t=>t.id==='t1').status") == "open", "finishing a task: not saved, it says so, and the task is still open on the screen: " + pg.inner_text("#toast"))
        pg.wait_for_timeout(1500); ok(pg.gh.commits == [] and pg.evaluate("!db.busy()"), "nothing went to GitHub and nothing waits: %s" % pg.gh.commits)
        # reading, searching and the shared clients go on
        pg.click("[data-search]"); pg.keyboard.type("قديمة"); ok(until(pg, "document.querySelector('#search-ov').innerText.includes('مهمة قديمة')"), "searching works"); pg.keyboard.press("Escape")
        # with no network, and after a reload, it is still to read only
        pg.reload(); ok(moved(pg), "opened again: still to read only"); pg.gh.offline = True; pg.reload(); ok(moved(pg) and pg.evaluate("tasks.some(t=>t.id==='t1')"), "with no network too, and the notebook can be read"); pg.gh.offline = False
        unmark(pg); look(pg); ok(until(pg, "!db.moved&&document.querySelector('#moved').hidden"), "the mark is taken away: the bar goes"); quick(pg, "بعد الرجوع"); sent(pg); ok("بعد الرجوع" in pg.gh.files["data/tasks.json"], "and it saves again")

def late_edits():
    with page(420, 900) as pg:
        ready(pg); pg.evaluate(TASK); sent(pg)
        # a phone with no network on the day of the move
        pg.gh.offline = True; quick(pg, "كتبتها بلا شبكة"); until(pg, "tasks.some(t=>t.title==='كتبتها بلا شبكة')"); pg.evaluate("db.collection('tasks').doc('t1').update({title:'مهمة قديمة معدّلة'})"); pg.evaluate("db.looked=0"); mark(pg); pg.gh.offline = False; pg.evaluate("dispatchEvent(new Event('online'))")
        ok(sent(pg) and "كتبتها بلا شبكة" in pg.gh.files["data/tasks.json"], "back online: its edits still reach GitHub"); ok(moved(pg) and until(pg, "document.querySelector('#moved').innerText.includes('كتبتها بلا شبكة')") and "مهمة قديمة معدّلة" in pg.inner_text("#moved"), "and the bar names them, because the account may not have them: " + pg.inner_text("#moved"))
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "it fits a phone"); pg.reload(); ok(until(pg, "document.querySelector('#moved').innerText.includes('كتبتها بلا شبكة')"), "they stay after a reload")
        pg.click("[data-movedok]"); ok(until(pg, "!document.querySelector('#moved').innerText.includes('كتبتها')&&!document.querySelector('#moved').hidden"), "until they are ticked off"); pg.reload(); moved(pg); ok("كتبتها" not in pg.inner_text("#moved"), "for good")
    with page(420, 900) as pg:
        # saved in the minute before the mark was seen here
        ready(pg); pg.evaluate("db.look()"); mark(pg); quick(pg, "في آخر دقيقة"); sent(pg); ok("في آخر دقيقة" in pg.gh.files["data/tasks.json"] and not pg.evaluate("db.moved"), "setup: saved after the mark, before this page has seen it"); look(pg); ok(moved(pg) and "في آخر دقيقة" in pg.inner_text("#moved"), "it is named too")

def files_and_calendar():
    with page(1280, 900) as pg:
        calls = []; pg.context.route("https://script.google.com/**", lambda r: (calls.append(json.loads(r.request.post_data or "{}").get("action")), r.fulfill(status=200, body='{"ok":true,"id":"ev1"}', headers={"access-control-allow-origin": "*"})))
        ready(pg); pg.tab("files"); pg.set_input_files("#f-up2", {"name": "a.md", "mimeType": "text/markdown", "buffer": b"old"}); until(pg, "lib.length===1&&!fBusy"); sent(pg); pg.evaluate("fOpenLib(lib[0].id)"); pg.click("[data-fedit]"); pg.fill("#fv-text", "typed before")
        pg.evaluate("d=>{calCfg={url:'https://script.google.com/macros/s/A/exec',key:'k'};db.collection('meetings').doc('m1').set({title:'اجتماع',date:d,time:'23:30',calId:'ev1'})}", T); sent(pg); mark(pg); look(pg); ok(moved(pg), "moved"); path = pg.evaluate("lib[0].path")
        import base64; ok(sent(pg) and wait(pg, lambda: base64.b64decode(pg.gh.blobs[path]).decode() == "typed before"), "an open file with unsaved words is saved first"); pg.gh.commits.clear(); n = len(pg.gh.blobs)
        pg.evaluate("fClose();render()"); pg.set_input_files("#f-up", {"name": "b.md", "mimeType": "text/markdown", "buffer": b"new"}); pg.wait_for_timeout(700); ok(len(pg.gh.blobs) == n and pg.evaluate("lib.length") == 1 and "انتقل" in pg.inner_text("#toast"), "a new file is not uploaded")
        pg.tab("today"); pg.click('[data-meetdel="m1"]'); pg.click('[data-meetdel="m1"]'); pg.wait_for_timeout(700); ok(calls == [] and pg.evaluate("meetings.some(m=>m.id==='m1')"), "a meeting deleted here stays, and so does its event in the calendar: %s" % calls)
        ok(pg.gh.commits == [], "nothing went to GitHub: %s" % pg.gh.commits)

def by_itself():
    """what the page writes on its own is not said and not tried again and again"""
    with page(420, 900) as pg:
        ready(pg); mark(pg); look(pg); moved(pg); pg.evaluate("()=>{window.said=[];const t=toast;toast=(m,...a)=>{said.push(m);t(m,...a)}}"); pg.wait_for_timeout(2100); pg.evaluate("db.collection('config').doc('eventlog').update({x:1})"); c = len(pg.gh.calls); pg.clock.run_for(130000); pg.wait_for_timeout(500)
        sentc = [c for c in pg.gh.commits if c[0] != MARK]; ok(pg.evaluate("said") == [] and sentc == [], "nothing is said or sent: %s %s" % (pg.evaluate("said"), sentc)); ok(len(pg.gh.calls) - c < 12, "and GitHub is asked no more than before: %d" % (len(pg.gh.calls) - c))

def new_and_other_notebooks():
    with page(420, 900) as pg:
        # a repo with no data folder yet: the list is 404, and the first save makes it
        ready(pg); pg.gh.fail(404, "GET", "/contents/data$", times=None); pg.evaluate("db.looked=0"); quick(pg, "أول مهمة"); ok(sent(pg) and "أول مهمة" in pg.gh.files["data/tasks.json"], "no list of files: it still saves"); pg.gh.rules.clear()
        mark(pg); look(pg); moved(pg); pg.evaluate("ghConnectView('')"); pg.wait_for_selector("#gh-token"); pg.click("#gh-token"); ok(not pg.evaluate("document.querySelector('#gh-token').readOnly"), "the connect screen can be typed in"); pg.on("dialog", lambda d: d.accept()); pg.click("#gh-forget"); pg.click("#gh-forget"); pg.wait_for_timeout(1500)
        ok(pg.evaluate("[localStorage.getItem('test:gh-moved'),localStorage.getItem('test:gh-late')]") == [None, None], "disconnected: neither the mark nor the names stay in the browser")
    with page(420, 900, build=SB_BUILD) as pg:
        until(pg, "loaded&&!db.busy()"); ok(pg.locator("#moved").is_hidden(), "an account has no such bar"); quick(pg, "مهمة في الحساب"); ok(wait(pg, lambda: "مهمة في الحساب" in json.dumps(pg.gh.load_json("tasks"), ensure_ascii=False)), "and saves")

only = sys.argv[1:]
for f in (open_when_it_moves, late_edits, files_and_calendar, by_itself, new_and_other_notebooks):
    if only and f.__name__ not in only: continue
    try: f()
    except Exception as e: ok(False, "%s: crashed: %s" % (f.__name__, str(e)[:500]))
done()
