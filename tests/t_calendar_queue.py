# 25 Dec 2026 (review of #209): the calendar saves of one meeting wait for each other. What must still be right while one is on its way. Both stores.
from harness import *
import testclock
T = testclock.today().isoformat()
class Script:
    """the person's Google script: keeps the events, and holds its answers while hold is on"""
    def __init__(s, pg): s.events, s.held, s.hold, s.n, s.fail, s.which = {}, [], False, 0, False, ("save",); pg.context.route("https://script.google.com/**", s.take)
    def take(s, r):
        d = json.loads(r.request.post_data or "{}"); i = d.get("id")
        if d["action"] == "save":
            if i not in s.events: s.n += 1; i = "ev%d" % s.n
            s.events[i] = (d["title"], d["start"])
        if d["action"] == "delete": s.events.pop(i, None)
        if s.fail and d["action"] == "save": return r.abort()
        if s.hold and d["action"] in s.which: s.held.append((r, i))
        else: s.answer(r, i)
    def answer(s, r, i): r.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True, "id": i}), headers={"access-control-allow-origin": "*"})
    def release(s): s.hold = False; h, s.held = s.held, []; [s.answer(*x) for x in h]
def wait(pg, f, timeout=8000):
    for _ in range(timeout // 100):
        if f(): return True
        pg.wait_for_timeout(100)
    return False
UNDO = "!!document.querySelector('#toast:not([hidden]) .toast-undo')"
def linked(pg): s = Script(pg); until(pg, "loaded"); pg.evaluate("()=>{window.open=()=>{};calCfg={url:'https://script.google.com/macros/s/A/exec',key:'k'}}"); return s
def add(pg, title): pg.tab("today"); pg.fill("#qa-title", title + " بكره الساعة 5"); pg.press("#qa-title", "Enter"); until(pg, "meetings.some(m=>m.title===%s)" % json.dumps(title)); return pg.evaluate("t=>meetings.find(m=>m.title===t).id", title)
def edit(pg, i, time): pg.click(f'[data-meetedit="{i}"]'); pg.fill("#me-time", time); pg.click(".meet-ed button[type=submit]")
rows = lambda pg: pg.gh.load_json("meetings")
at = lambda pg, i: pg.evaluate("i=>(meetings.find(m=>m.id===i)||{}).calId||''", i)

for build in ("stage_full.html", SB_BUILD):
    with page(420, 900, build=build) as pg:
        s = linked(pg)
        # changed before the calendar answered: «رجوع» would take the whole meeting away, so it is not offered any more
        s.hold = True; i = add(pg, "كول مع زيتونة"); wait(pg, lambda: s.held); edit(pg, i, "18:30"); until(pg, "meetings.some(m=>m.time==='18:30')")
        r = s.held.pop(0); s.answer(*r); wait(pg, lambda: s.held); pg.wait_for_timeout(300)
        ok(not pg.evaluate(UNDO), f"{build}: the first answer comes while an edit waits: no «رجوع» that deletes the meeting"); s.release()
        ok(wait(pg, lambda: at(pg, i) in s.events) and len(s.events) == 1, f"{build}: one event, and the meeting points at it: {s.events}"); ok(until(pg, "document.querySelector('#toast').innerText.includes('الكالندر')") and not pg.evaluate(UNDO), f"{build}: the last answer says it was edited: {pg.inner_text('#toast')}")
        # changed while the message of the new meeting is still on screen
        i = add(pg, "اجتماع ثان"); until(pg, UNDO); s.hold = True; edit(pg, i, "19:30"); ok(until(pg, "!(%s)" % UNDO, 1500), f"{build}: an edit takes the older «رجوع» off at once"); s.release(); until(pg, "!calBusy")
        # an older answer of the store leaves the meeting out for a moment: it was not deleted
        s.hold = True; i = add(pg, "اجتماع ثالث"); wait(pg, lambda: s.held); until(pg, "!db.busy()", 15000); n = len(s.events)
        pg.evaluate("i=>{const f=db.files.meetings,d={...f.docs};delete d[i];f.docs=d;if(f.st){f.st={...f.st};delete f.st[i]}else f.sha='older';db.emit('meetings')}", i); ok(pg.evaluate("i=>!meetings.some(m=>m.id===i)", i), f"{build}: setup: not in the list")
        s.release(); until(pg, "!calBusy", 15000); ok(len(s.events) == n, f"{build}: not in the list for a moment: its event is not deleted: {len(s.events)} of {n}"); ok(wait(pg, lambda: at(pg, i) in s.events, 15000), f"{build}: and it gets its event: {at(pg, i)!r}")
        # deleted here while the answer is on its way: no event stays
        s.hold = True; i = add(pg, "اجتماع رابع"); wait(pg, lambda: s.held); n = len(s.events); pg.click(f'[data-meetdel="{i}"]'); pg.click(f'[data-meetdel="{i}"]'); until(pg, "!meetings.some(m=>m.id==='%s')" % i); s.release(); ok(wait(pg, lambda: len(s.events) == n - 1), f"{build}: deleted before the answer: no event stays")
        # «رجوع» on a new meeting while the calendar is slow to delete: the meeting goes at once, and closing the page asks
        s.hold = False; i = add(pg, "اجتماع للتراجع"); until(pg, UNDO); s.hold, s.which = True, ("delete",); pg.click("#toast .toast-undo"); wait(pg, lambda: s.held)
        ok(until(pg, "!meetings.some(m=>m.id==='%s')" % i, 1500), f"{build}: undo: the meeting is gone before the calendar has answered"); ok(pg.evaluate("!dispatchEvent(new Event('beforeunload',{cancelable:true}))"), f"{build}: and closing the page meanwhile asks first")
        s.release(); s.which = ("save",); until(pg, "!calBusy"); ok(i not in rows(pg), f"{build}: it is not in the store either")
        # the first save works and the change after it fails: there is an event, at the old time
        s.hold = True; i = add(pg, "اجتماع سادس"); wait(pg, lambda: s.held); edit(pg, i, "20:30"); s.fail = True; s.release(); until(pg, "!calBusy", 15000); t = pg.inner_text("#toast"); ok("لم يتغير" in t and "ماتضافش" not in t, f"{build}: the change did not reach the calendar: it does not say that there is no event: {t}"); s.fail = False
        # deleted on another device while its form is open here
        i = add(pg, "اجتماع سابع"); until(pg, "!calBusy&&!db.busy()", 15000); pg.click(f'[data-meetedit="{i}"]'); pg.fill("#me-time", "21:30"); pg.evaluate("i=>{const f=db.files.meetings,d={...f.docs};delete d[i];f.docs=d;db.emit('meetings')}", i)
        n = s.n; pg.click(".meet-ed button[type=submit]"); pg.wait_for_timeout(300); t = pg.inner_text("#toast"); ok("حُذف" in t and "اتعدل" not in t and s.n == n, f"{build}: the meeting is gone: it does not say it was changed: {t}")
        if build != SB_BUILD:
            # disconnected while a save waits: there is nothing left to stay for
            s.hold = True; add(pg, "اجتماع ثامن"); wait(pg, lambda: s.held); pg.evaluate("()=>{window._g=db.gone;db.gone=()=>true;ghLeaving=true}"); ok(pg.evaluate("dispatchEvent(new Event('beforeunload',{cancelable:true}))"), "GitHub: disconnected: the reload asks nothing"); pg.evaluate("()=>{db.gone=_g;ghLeaving=false}"); s.release(); until(pg, "!calBusy")
        if build == SB_BUILD:
            # changed here after it was deleted on another device: «رجوع» of the store brings it back with an event
            i = add(pg, "اجتماع تاسع"); until(pg, "!calBusy&&!db.busy()", 15000); s.events.pop(at(pg, i), None); pg.gh.sb.drop(pg.gh.uid, "meetings", i); s.hold = True; edit(pg, i, "22:30"); until(pg, "document.querySelector('#toast').innerText.includes('ماتحفظش')", 9000); pg.evaluate("()=>{window._u=window.toastUndo.fn}"); s.release(); until(pg, "!calBusy", 15000)
            pg.evaluate("()=>{_u()}"); ok(wait(pg, lambda: at(pg, i) in s.events, 12000), "account: a meeting brought back has an event again: %r of %s" % (at(pg, i), list(s.events)))
            # signing out waits for the calendar, and does not leave a page that saves nothing
            s.hold = True; i = add(pg, "اجتماع خامس"); wait(pg, lambda: s.held); pg.evaluate("window.same=1;btAccount()"); pg.click('[data-bt="logout"]')
            ok(until(pg, "document.querySelector('#bt-ae')&&document.querySelector('#bt-ae').textContent.includes('التقويم')", 9000), f"account: the calendar has not answered: it says so instead of signing out"); s.release(); until(pg, "!calBusy")
            if pg.evaluate("window.same===1&&!!document.querySelector('[data-bt=logout]')"): pg.click('[data-bt="logout"]')
            ok(until(pg, "window.same!==1", 12000), "account: after the answer it signs out")
    # a browser without AbortSignal.timeout (before iOS 16): the notebook opens and the calendar works
    with page(420, 900, build=build, init="delete AbortSignal.timeout") as pg:
        ok(pg.evaluate("!AbortSignal.timeout") and until(pg, "loaded&&!!(meetCol&&notesCol&&setCol&&clientsCol)"), f"{build}: an older browser: every section is loaded"); s = linked(pg); i = add(pg, "كول") if pg.evaluate("!!meetCol") else ""; ok(wait(pg, lambda: at(pg, i) in s.events, 5000), f"{build}: and the calendar works there")
done()
