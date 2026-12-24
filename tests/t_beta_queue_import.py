# 22 Dec 2026 (#11): findings of the full review of the beta store port. Every check failed before its fix unless it says setup.
#  1. logout does not lose edits another tab has not sent: it refuses while the stored queue holds any, and the other tab keeps its queue
#  2. a tab that stayed on its account after a switch in another tab is asked once, says why it is not saving, and works after signing in again
#  3. a 401 refreshes the token once (a device with a slow clock had to log in every hour)
#  4. a refresh that ends after a logout or another account's sign-in never touches the stored session
#  5. a row the server refuses (too big) does not block the others: it is named, not retried for ever, and goes out once shortened
#  6. import: every row left out is counted, a refused row does not stop the rest, and the message stays until it is closed
#  7. crafted rows cannot run script: focus minutes, timer settings and task days, in an imported file and already in the account
#  8. a task saved while a poll is reading does not vanish; signing in again loads what could not load
#  9. the password message tells the truth about the other devices
from beta_harness import *
A = user("sara@example.com", "pass-a-123"); B = user("omar@example.com", "pass-b-456")
XSS = '<img src=x onerror="window.__xss=1">'
TODAY = testclock.today().isoformat()
stored = lambda pg: json.loads(pg.evaluate("localStorage.getItem('%s')" % SESS) or "null")
pill = lambda pg: pg.inner_text("#sync-t")
def part(fn):
    sb.refresh.clear(); sb.access.clear(); sb.offline = sb.fail_post = sb.fail_logout = False; sb.max_row = None
    b, ctx = context(p, *getattr(fn, "size", (400, 860)))
    try: fn(ctx)
    except Exception as e: ok(False, "%s: crashed: %s" % (fn.__name__, str(e).splitlines()[0][:200]))
    b.close()
def account(pg): pg.click('[data-bt="account"]'); pg.wait_for_timeout(300)
def put(pg, col, id, d): pg.evaluate("([c,i,d])=>{db.collection(c).doc(i).set(d)}", [col, id, d])

def logout_other_tab(ctx):
    one = open_page(ctx); login(one, "sara@example.com", "pass-a-123"); two = open_page(ctx); loaded(two)
    one.on("dialog", lambda d: d.accept())
    sb.fail_post = True; add_task(one, "تاسك لسه مابعتش", 1500)
    account(two); two.click('[data-bt="logout"]'); two.wait_for_timeout(7500)
    ok(not two.is_visible("#bt-login") and "لسه مابعتتش" in two.inner_text("#bt-ae"), "logout waits for the other tab's unsent edit: " + two.inner_text("#bt-ae"))
    # another tab on an older page (or a cleared session) still wipes the queue: this tab puts its own edits back before it reloads
    two.evaluate("btWipeLocal()"); one.wait_for_timeout(2500)
    ok(one.is_visible("#bt-login"), "setup: the other tab is on the login screen")
    sb.fail_post = False; login(one, "sara@example.com", "pass-a-123"); one.wait_for_timeout(1500)
    ok("تاسك لسه مابعتش" in titles(A), "after signing in again the unsent edit goes out")

def stay(ctx):
    one = open_page(ctx); login(one, "sara@example.com", "pass-a-123"); two = open_page(ctx); loaded(two)
    asked = []; one.on("dialog", lambda d: (asked.append(1), d.dismiss()))
    sb.fail_post = True; add_task(one, "تاسك سارة", 1500)
    two.evaluate("sbSignIn('omar@example.com','pass-b-456')"); one.wait_for_timeout(1000)
    sb.fail_post = False; one.wait_for_timeout(9000)
    ok(len(asked) == 1, "Stay: the question is not asked again on every try: %d" % len(asked))
    ok("حساب تاني" in pill(one), "Stay: the pill says why nothing is saved: " + pill(one))
    two.close(); three = open_page(ctx); three.evaluate("sbLS.set(SB_SESS,null)"); one.wait_for_timeout(1000)
    one.evaluate("db.flushAll()"); one.wait_for_selector("#bt-login", timeout=8000)
    one.fill("#bt-email", "sara@example.com"); one.fill("#bt-pw", "pass-a-123"); one.click("#bt-go"); one.wait_for_timeout(3000)
    ok("تاسك سارة" in titles(A) and "تاسك سارة" not in titles(B), "back on the first account the waiting edit goes out, to that account only")

def refresh_on_401(ctx):
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); n = sb.refresh_calls
    sb.expire_access(); add_task(pg, "بعد ما التوكن انتهى", 3000)
    ok(not pg.is_visible("#bt-login") and "بعد ما التوكن انتهى" in titles(A), "401: the token is refreshed and the edit saved, no login screen")
    ok(sb.refresh_calls == n + 1, "401: one refresh, not one per request: %d" % (sb.refresh_calls - n))

def late_refresh(ctx):
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123")
    js = """(async([mode])=>{const S='%s',of=window.fetch;const s=JSON.parse(localStorage.getItem(S));const other={...s,access_token:'b',refresh_token:'rb',user:{id:'other',email:'omar@example.com'}};
      window.fetch=async(u,o)=>{if(!String(u).includes('refresh_token'))return of(u,o);
        if(mode==='other'){localStorage.setItem(S,JSON.stringify(other));return new Response('{}',{status:400})}
        localStorage.removeItem(S);sbSess=null;return new Response(JSON.stringify({...s,expires_at:9e9}),{status:200})};
      s.expires_at=0;localStorage.setItem(S,JSON.stringify(s));sbSess.expires_at=0;let r='ok';try{await sbToken()}catch(e){r=e.message}return r})""" % SESS
    try: pg.evaluate(js, ["other"])
    except Exception: pass
    pg.wait_for_timeout(1200); st = stored(pg)
    ok(st and st["user"]["id"] == "other", "a refused refresh of the old account leaves the new sign-in alone: %s" % (st and st["user"]["email"]))
    pg.evaluate("localStorage.removeItem('%s')" % SESS); pg.reload(); pg.wait_for_timeout(700); login(pg, "sara@example.com", "pass-a-123")
    r = pg.evaluate(js, ["logout"]); pg.wait_for_timeout(300)
    ok(stored(pg) is None and r == "auth", "a refresh that ends after the logout does not store the session again: " + r)

def too_big(ctx):
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); sb.max_row = 3000
    put(pg, "notes", "nbig", {"title": "نوت طويلة", "text": "ك" * 4000, "createdAt": 1, "d": TODAY}); put(pg, "notes", "nsmall", {"text": "نوت قصيرة", "createdAt": 2, "d": TODAY}); pg.wait_for_timeout(2500)
    n = sb.rows_of(A, "notes")
    ok("nsmall" in n and "nbig" not in n, "a refused row does not stop the others: " + str(sorted(n)))
    ok("نوت طويلة" in pill(pg) and "كبير" in pill(pg), "the pill names what is too big: " + pill(pg))
    c = sum(1 for m, path in sb.log if m in ("POST", "PATCH") and path.endswith("/docs")); pg.wait_for_timeout(9000)
    ok(sum(1 for m, path in sb.log if m in ("POST", "PATCH") and path.endswith("/docs")) == c, "it is not sent again until it changes")
    sb.put(A, "tasks", "tfar", {"title": "من جهاز تاني", "area": "work", "pri": "blue", "status": "open", "planDate": TODAY, "createdAt": 1})
    pg.evaluate("db.poll()"); pg.wait_for_timeout(800)
    ok(pg.evaluate("tasks.some(t=>t.id==='tfar')"), "the minute check still brings changes from other devices")
    account(pg); pg.click('[data-bt="logout"]'); pg.wait_for_timeout(7500)
    ok(not pg.is_visible("#bt-login") and "نوت طويلة" in pg.inner_text("#bt-ae"), "logout says what is not saved yet: " + pg.inner_text("#bt-ae"))
    pg.click('[data-bt="close-acc"]')
    pg.evaluate("db.collection('notes').doc('nbig').update({text:'قصيرة'})"); pg.wait_for_timeout(2500)
    ok(sb.rows_of(A, "notes").get("nbig", {}).get("text") == "قصيرة" and "كبير" not in pill(pg), "shortened: it is saved and the pill clears")

def imports(ctx):
    pg = open_page(ctx); login(pg, "omar@example.com", "pass-b-456"); sb.max_row = 3000
    T = lambda **k: dict({"title": "تاسك من الملف", "area": "work", "pri": "blue", "status": "open", "planDate": TODAY, "createdAt": 1}, **k)
    d = {"tasks": {"iok": T(), "bad id!": T(), "iday": T(planDate='9">' + XSS), "idue": T(due=XSS)}, "notes": {"ibig": {"text": "ك" * 4000, "createdAt": 1}, "iok2": {"text": "نوت", "createdAt": 1}},
         "focus": {"f1": {"date": TODAY, "min": XSS, "title": "x"}, "f2": {"date": TODAY, "min": 25, "title": "تركيز"}}, "settings": {"pomo": {"focus": XSS}},
         "moneymonths": {"2026-12": {"jobs": [None], "exp": []}}, "links": {"a": {"x": 1}},
         "deals": {"gok": {"clientId": "c1", "count": 3, "start": TODAY, "end": TODAY, "price": None, "cur": "EGP"}, "gday": {"clientId": "c1", "count": 3, "start": XSS, "end": TODAY, "cur": "EGP"}, "gcur": {"clientId": "c1", "count": 3, "start": TODAY, "end": TODAY, "cur": XSS}},
         "dealpays": {"yok": {"dealId": "gok", "amount": 5, "day": TODAY}, "yamt": {"dealId": "gok", "amount": XSS, "day": TODAY}, "yegp": {"dealId": "gok", "amount": 5, "egp": 250.5, "day": TODAY}, "yjunk": {"dealId": "gok", "amount": 5, "egp": XSS, "day": TODAY}}}
    d["tasks"]["idlv"] = T(status="done", deliveredOn=XSS)
    open("beta_imp_review.json", "w", encoding="utf8").write(json.dumps({"data": d}, ensure_ascii=False))
    account(pg); pg.set_input_files("#bt-imp", "beta_imp_review.json"); pg.wait_for_timeout(5000); os.remove("beta_imp_review.json")
    got = {c: sorted(sb.rows_of(B, c)) for c in ("tasks", "notes", "focus", "settings", "moneymonths")}
    ok(sorted(sb.rows_of(B, "deals")) == ["gok"] and sorted(sb.rows_of(B, "dealpays")) == ["yegp", "yok"] and "idlv" not in got["tasks"], "import: agreements and payments come in, rows with a wrong day, amount or currency do not")
    ok("iok" in got["tasks"] and "iok2" in got["notes"] and "f2" in got["focus"], "import: good rows come in, also next to one the server refuses: %s" % got)
    ok(not {"iday", "idue"} & set(got["tasks"]) and "f1" not in got["focus"] and "pomo" not in got["settings"] and got["moneymonths"] == [], "import: rows with a wrong day, minutes, timer or money list are refused")
    m = pg.inner_text("#bt-ae") if pg.locator("#bt-ae").count() else "(gone)"
    ok("12" in m and "links" in m, "import: all 12 left-out rows are counted, the section named, and the message is still there after 5 s: " + m)
    pg.click('[data-bt="close-acc"]') if pg.locator('[data-bt="close-acc"]').count() else None
    pg.wait_for_timeout(2500); ok(pg.evaluate("tasks.some(t=>t.id==='iok')"), "closing the window opens the page with the new rows")

def crafted(ctx):
    sb.put(A, "focus", "fx", {"date": TODAY, "min": XSS, "title": "x"}); sb.put(A, "settings", "pomo", {"focus": XSS, "brk": XSS})
    sb.put(A, "tasks", "tx", {"title": "تاسك", "area": "work", "pri": "blue", "status": "open", "planDate": '9">' + XSS, "due": XSS, "createdAt": 1})
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123")
    for v in ("today", "focus", "all", "week", "settings"):
        pg.evaluate("v=>goView(v)", v); pg.wait_for_timeout(400)
        pg.evaluate("document.querySelectorAll('[data-dmenu],[data-day-menu],[data-more],[data-setdate]').forEach(b=>{try{b.click()}catch(_){}})"); pg.wait_for_timeout(200)
        ok(not pg.evaluate("window.__xss") and pg.locator('img[src="x"]').count() == 0, "a crafted row already in the account runs nothing in: " + v)
    r = pg.evaluate("[sessions.find(s=>s.id==='fx').min,pset.focus,tasks.find(t=>t.id==='tx').planDate,tasks.find(t=>t.id==='tx').due]")
    ok(r == [0, 25, "", ""], "wrong minutes, timer and days are read as empty: %s" % r)
    for c, i in (("focus", "fx"), ("settings", "pomo"), ("tasks", "tx")): sb.drop(A, c, i)
crafted.size = (1400, 900)

def poll_race(ctx):
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); pg.evaluate("db.poll()"); pg.wait_for_timeout(600)
    pg.evaluate("(()=>{const o=db.rows;db.rows=async function(n,l){const r=await o.call(this,n,l);if(l&&n==='tasks')await new Promise(r=>setTimeout(r,2500));return r};window._p=db.fetchNew('tasks')})()"); pg.wait_for_timeout(200)
    add_task(pg, "تاسك وقت المزامنة", 1600); ok("تاسك وقت المزامنة" in titles(A), "setup: saved while the check is reading")
    pg.evaluate("_p"); ok(pg.evaluate("tasks.some(t=>t.title==='تاسك وقت المزامنة')"), "a task saved during the check does not vanish")
    sb.refresh.clear(); sb.access.clear(); sb.put(A, "videoscripts", "vs1", {"blocks": []})
    pg.evaluate("db.file('videoscripts');0"); pg.wait_for_selector("#bt-login", timeout=8000); login(pg, "sara@example.com", "pass-a-123"); pg.wait_for_timeout(1000)
    ok(pg.evaluate("db.files.videoscripts.loaded&&!!db.files.videoscripts.docs.vs1"), "signing in again loads what could not load")

def password(ctx):
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); account(pg)
    pg.fill("#bt-newpw", "new-pass-789"); pg.click('[data-bt="chpw"]'); pg.wait_for_timeout(900); m = pg.inner_text("#bt-ae")
    ok("ساعة" in m, "password: says the other devices are signed out within an hour: " + m)
    sb.fail_logout = True; pg.fill("#bt-newpw", "pass-a-123"); pg.click('[data-bt="chpw"]'); pg.wait_for_timeout(900); m = pg.inner_text("#bt-ae")
    ok("اتغيّر" in m and "معرفتش" in m, "password: says so when the other devices could not be signed out: " + m)

with sync_playwright() as p:
    for fn in (logout_other_tab, stay, refresh_on_401, late_refresh, too_big, imports, crafted, poll_race, password): part(fn)
done()
