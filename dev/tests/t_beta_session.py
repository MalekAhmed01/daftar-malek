# 12 Dec 2026, review 1.4, 3.9, 7.11: the beta session.
#  1.4  «اخرج» ends the session on the server, and another open tab drops its copy (it used to keep it and store it again)
#  1.4  changing the password signs the other devices out
#  3.9  a tab running as one account does not take over another account's session: it starts again as that account
#  3.9  if that tab has unsent changes and the user answers Stay, it does not refresh its old account over the new sign-in
#  7.11 a 401 that arrives after the session was dropped is a clean "auth", not a TypeError
from beta_harness import *
A = user("sara@example.com", "pass-a-123"); B = user("omar@example.com", "pass-b-456")
sb.put(B, "tasks", "tb1", {"title": "تاسك عمر الخاص", "area": "work", "pri": "blue", "status": "open", "planDate": "", "createdAt": 1})
stored = lambda pg: pg.evaluate("localStorage.getItem('%s')" % SESS)

def part(name, fn):
    """each part has its own browsers, so one that breaks (on an old build) does not hide the others"""
    try: fn()
    except Exception as e: ok(False, "%s: crashed: %s" % (name, str(e).splitlines()[0][:150]))

def logout():
    b, ctx = context(p)
    pg1 = open_page(ctx); login(pg1, "sara@example.com", "pass-a-123")
    pg2 = open_page(ctx); loaded(pg2)
    ok(len(sb.sessions_of(A)) == 1 and not pg2.is_visible("#bt-login"), "setup: two tabs share one session")
    pg2.click('[data-bt="account"]'); pg2.wait_for_timeout(300); pg2.click('[data-bt="logout"]'); pg2.wait_for_timeout(2000)
    ok(any(m == "POST" and path == "/auth/v1/logout" for m, path, q in sb.reqs), "logout calls the server logout")
    ok(not sb.sessions_of(A), "logout: the refresh token is dead on the server")
    ok(pg2.is_visible("#bt-login") and stored(pg2) is None, "logout: this tab is back on the login screen")
    ok(pg1.is_visible("#bt-login"), "logout in one tab: the other open tab goes to the login screen too")
    # the other tab used to refresh its in-memory copy within the hour and store the session again
    pg1.evaluate("(async()=>{if(sbSess){sbSess.expires_at=0;try{await sbToken()}catch(_){}}})()"); pg1.wait_for_timeout(400)
    ok(stored(pg1) is None, "the other tab does not store the session again")
    pg2.close()
    # with no network the logout still happens in this browser
    login(pg1, "sara@example.com", "pass-a-123")
    sb.offline = True
    pg1.click('[data-bt="account"]'); pg1.wait_for_timeout(300); pg1.click('[data-bt="logout"]'); pg1.wait_for_timeout(2000)
    sb.offline = False
    ok(pg1.is_visible("#bt-login") and stored(pg1) is None, "logout with no network: still signed out in this browser")
    b.close()

def password():
    sb.refresh.clear(); sb.access.clear()   # start with no session left over from the part before
    b, ctx = context(p); pg1 = open_page(ctx); login(pg1, "sara@example.com", "pass-a-123")
    b2, ctx2 = context(p); dev2 = open_page(ctx2); login(dev2, "sara@example.com", "pass-a-123")
    ok(len(sb.sessions_of(A)) == 2, "setup: the account is open on two devices")
    pg1.click('[data-bt="account"]'); pg1.wait_for_timeout(300)
    pg1.fill("#bt-newpw", "new-pass-789"); pg1.click('[data-bt="chpw"]'); pg1.wait_for_timeout(900)
    ok(sb.users["sara@example.com"]["password"] == "new-pass-789" and "اتغيّر" in pg1.inner_text("#bt-ae"), "password changed")
    ok(any(m == "POST" and path == "/auth/v1/logout" and "scope=others" in q for m, path, q in sb.reqs), "password change asks the server to end the other sessions")
    ok(len(sb.sessions_of(A)) == 1, "only this device's session is left on the server")
    pg1.click('[data-bt="close-acc"]')
    sb.expire_access()   # within the hour the other device's last token runs out; it cannot get a new one
    add_task(dev2, "من الجهاز التاني", 3000)
    ok(dev2.is_visible("#bt-login") and "من الجهاز التاني" not in titles(A), "within the hour the other device must sign in again with the new password")
    add_task(pg1, "من الجهاز ده")
    ok("من الجهاز ده" in titles(A) and not pg1.is_visible("#bt-login"), "this device stays signed in and saves")
    ok(dev2.errs == [], "no script errors on the other device " + str(dev2.errs))
    b2.close(); b.close()

def switch():
    # 3.9 another tab signs in as someone else (the stored session changes from A to B with no logout in between)
    sb.users["sara@example.com"]["password"] = "pass-a-123"   # whatever the part before did
    b, ctx = context(p); pg1 = open_page(ctx); login(pg1, "sara@example.com", "pass-a-123")
    pg3 = open_page(ctx); loaded(pg3)
    pg3.evaluate("sbSignIn('omar@example.com','pass-b-456')"); pg3.wait_for_timeout(300); pg3.close()
    pg1.wait_for_timeout(2500)
    ok(pg1.evaluate("db&&db.uid") == B, "the tab starts again as the new account instead of mixing the two")
    pg1.evaluate("db.poll()"); pg1.wait_for_timeout(300)
    ok("تاسك عمر الخاص" not in (pg1.evaluate("localStorage.getItem('sbdb:%s:cache')" % A) or ""), "the first account's offline copy does not get the other account's rows")
    add_task(pg1, "تاسك بعد التبديل")
    ok("تاسك بعد التبديل" in titles(B) and "تاسك بعد التبديل" not in titles(A), "a task added after the switch is saved in the new account")
    ok(pg1.errs == [], "no script errors " + str(pg1.errs))
    b.close()

def switch_stay():
    # 3.9 tab 1 (A) has unsent changes; tab 2 signs in as B; tab 1 is told to reload and the user answers Stay to «leave page?».
    # Later tab 1's token runs out and it tries to send its queue: it must not refresh A and store A over B's sign-in.
    sb.refresh.clear(); sb.access.clear()
    b, ctx = context(p); pg1 = open_page(ctx); login(pg1, "sara@example.com", "pass-a-123")
    asked = []; pg1.on("dialog", lambda d: (asked.append(d.type), d.dismiss()))
    sb.offline = True
    add_task(pg1, "تاسك مستني", 1500)
    ok(pg1.evaluate("db.busy()"), "setup: tab 1 has a change it has not sent")
    pg2 = open_page(ctx); sb.offline = False
    pg2.evaluate("sbSignIn('omar@example.com','pass-b-456')"); pg2.wait_for_timeout(1500); pg2.reload(); loaded(pg2)
    ok(pg2.evaluate("db&&db.uid") == B, "setup: tab 2 runs as the new account")
    pg1.evaluate("sbSess.expires_at=0; db.flushAll()"); pg1.wait_for_timeout(3000)
    ok(asked == ["beforeunload"] and pg1.evaluate("db.uid") == A, "setup: tab 1 was asked once and stayed on its account: %s" % asked)
    st = json.loads(stored(pg1) or "null")
    ok(st and st["user"]["email"] == "omar@example.com", "Stay in tab 1: the stored session is still the new sign-in: %s" % (st and st["user"]["email"]))
    pg2.wait_for_timeout(1500)
    ok(pg2.evaluate("db&&db.uid") == B, "tab 2 keeps running as the account it signed in with")
    ok("تاسك مستني" not in titles(B), "tab 1's unsent task does not go to the new account")
    ok(pg1.evaluate("(JSON.parse(localStorage.getItem('sbdb:%s:pending'))||{}).tasks||[]" % A) != [], "tab 1's unsent task is kept in this browser for the first account")
    ok(pg1.errs == [] and pg2.errs == [], "no script errors " + str(pg1.errs + pg2.errs))
    b.close()

def revoked():
    # 7.11 a request is in flight when the session is revoked; meanwhile the token runs out, the refresh is refused and
    # the session is dropped; then the slow request's 401 arrives
    b, ctx = context(p); pg = open_page(ctx); login(pg, "omar@example.com", "pass-b-456")
    sb.revoke_refresh(); sb.expire_access()
    r = pg.evaluate("""(async()=>{const of=window.fetch;let release;const gate=new Promise(r=>release=r);
      window.fetch=async(u,o)=>{const r=await of(u,o);if(String(u).includes("slow=1"))await gate;return r};
      const slow=sbRest("docs?select=id&limit=1&slow=1").then(()=>"ok",e=>String(e&&e.message));
      await new Promise(r=>setTimeout(r,300));
      const s=JSON.parse(localStorage.getItem("daftar-beta-session"));s.expires_at=0;localStorage.setItem("daftar-beta-session",JSON.stringify(s));sbSess.expires_at=0;
      const fast=await sbRest("docs?select=id&limit=1").then(()=>"ok",e=>String(e&&e.message));
      const gone=sbSess===null;release();return [fast,gone,await slow]})()""")
    ok(r[0] == "auth" and r[1] is True, "setup: the refresh was refused and the session dropped: %s" % r)
    ok(r[2] == "auth", "the slower request reports auth too, not a TypeError: %s" % r[2])
    b.close()

with sync_playwright() as p:
    part("logout", logout); part("password", password); part("switch", switch); part("switch_stay", switch_stay); part("revoked", revoked)
done()
