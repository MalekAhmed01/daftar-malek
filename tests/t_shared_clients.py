# The shared clients (#115, 44_shared.js): sign in, a space, an invite link, every client on one page, for two people with an account each.
# The database is the real schema (shared_mock.py). Everybody here is invented.
from shared_world import *

def whole_way(p):
    w = World(p, space=False)
    nour = w.tab(w.browser(notebook=True)); until(nour, "loaded")
    nour.evaluate("goView('clients')"); ok(sees(nour, "عميل خاص"), "the private clients are where they were")
    btn(nour, "المشتركون").click(); nour.wait_for_selector("#sh-email")
    ok(nour.evaluate("location.hash") == "#/shared" and nour.locator("#segs [aria-pressed=true]").inner_text() == "العملاء", "the shared clients are a part of «العملاء», with their own address")
    login(nour, "nour", "wrong"); ok(sees(nour, "البريد أو كلمة المرور غير صحيحة"), "a wrong password is said")
    ok(nour.input_value("#sh-email") == mail("nour"), "and the address stays typed")
    login(nour, "nour"); nour.wait_for_selector("#sh-create")
    nour.fill("#sh-name", "عملاء الفيديو"); nour.fill("#sh-me", "نور"); btn(nour, "إنشاء المساحة").click()
    ok(sees(nour, "أنت فقط حتى الآن") and sees(nour, "لا عملاء بعد"), "the space is there, with nobody else and no client")
    btn(nour, "الأعضاء والرابط").click(); btn(nour, "إنشاء رابط دعوة").click(); nour.wait_for_selector("#sh-link")
    link = nour.input_value("#sh-link"); ok(link.startswith(SITE + "#/invite/") and len(link.split("/")[-1]) == 64, "an invite link to this same page")

    t = w.browser(); tarek = w.tab(t, link[len(SITE):])
    ok(sees(tarek, "دعوة من نور إلى مساحة") and sees(tarek, "عملاء الفيديو") and sees(tarek, "لن ترى"), "before signing in the link says who invites, to what, and what stays private")
    ok(tarek.locator("#gh-form").count() == 0 and not tarek.locator("#tabs").is_visible(), "and asks for no notebook")
    login(tarek, "tarek"); tarek.wait_for_selector("#sh-join"); tarek.fill("#sh-me", "نور"); btn(tarek, "قبول الدعوة").click()
    ok(sees(tarek, "هذا الاسم مستخدم"), "a name that is taken is said"); ok(tarek.input_value("#sh-me") == "نور", "and stays typed")
    tarek.fill("#sh-me", "طارق"); btn(tarek, "قبول الدعوة").click()
    ok(sees(tarek, "أنت ونور") and tarek.evaluate("location.hash") == "#/shared", "he is in, and the link is out of the address")
    ok(sees(tarek, "يضيف صاحب المساحة أول عميل") and tarek.locator("[data-shadd]").count() == 0, "the first client is the owner's to add, and it says so")
    ok(sees(nour, "أنت وطارق"), "she sees him come in, with no reload")

    evil = '<img src=x onerror="window.pwn=1">'
    add = lambda pg, n: (pg.fill("[data-shadd] input", n), pg.press("[data-shadd] input", "Enter"))
    add(nour, "أكاديمية سطور"); ok(sees(nour, "أكاديمية سطور") and until(nour, "document.querySelector('[data-shadd] input').value===''"), "she adds a client, and the line is empty for the next")
    ok(sees(tarek, "أكاديمية سطور"), "he sees it with no reload")
    add(tarek, evil); ok(sees(nour, evil) and sees(tarek, evil), "what he adds she sees, as text")
    ok(not any(pg.evaluate("window.pwn||document.querySelector('#sh img')") for pg in (nour, tarek)), "and it is not run")
    ok(w.clients() == ["أكاديمية سطور", evil], "two clients in the database")
    ok(nour.evaluate("tasks.length") == 1 and "أكاديمية" not in json.dumps(list(w.pages[0].context.gh.files.values()), ensure_ascii=False, default=str), "nothing of it goes into her notebook")
    nour.evaluate("goView('clients')"); ok(sees(nour, "عميل خاص") and "أكاديمية" not in nour.inner_text("#view"), "and not among her private clients")

    tarek.reload(); ok(sees(tarek, "أكاديمية سطور"), "a reload keeps him signed in")
    again = w.tab(t); ok(sees(again, "أكاديمية سطور"), "the plain link opens the shared clients too: he has no notebook")
    sara = w.tab(w.browser(), link[len(SITE):]); ok(sees(sara, "لم يعد صالحاً"), "the used link is dead for anybody else")
    btn(sara, "متابعة").click(); login(sara, "sara"); ok(until(sara, "!!document.querySelector('#sh-create')") and "عملاء الفيديو" not in sara.inner_text("#view"), "and a stranger's account sees nothing of theirs")
    w.end("the whole way")

def leaving(p):
    w = World(p); w.client("عميل أول"); nour, tarek = w.open("nour", notebook=True), w.open("tarek")
    ok(sees(tarek, "عميل أول") and sees(nour, "أنت وطارق"), "two people in a space")
    btn(nour, "الأعضاء والرابط").click(); btn(nour, "إنشاء رابط دعوة").click(); nour.wait_for_selector("#sh-link"); link = nour.input_value("#sh-link")
    btn(nour, "إلغاء الرابط").click(); ok(nour.evaluate("document.activeElement.innerText") == "إلغاء", "«sure?» puts the keyboard on «no»")
    nour.keyboard.press("Escape"); ok(nour.evaluate("document.activeElement.innerText") == "إلغاء الرابط", "Escape closes it, and the keyboard is back on the button")
    btn(nour, "إلغاء الرابط").click(); btn(nour, "تأكيد الإلغاء").click(); ok(sees(nour, "لشخص واحد، وصالح لمدة 7 أيام"), "a link can be cancelled")
    late = w.tab(w.browser(), link[len(SITE):]); ok(sees(late, "لم يعد صالحاً"), "and is dead then")
    btn(tarek, "الأعضاء والرابط").click(); ok(btn(tarek, "إزالة").count() == 0 and btn(tarek, "إنشاء رابط دعوة").count() == 0 and btn(tarek, "مغادرة").count() == 1, "a member cannot invite or remove, only leave")
    btn(nour, "إزالة").click(); btn(nour, "تأكيد الإزالة").click()
    ok(sees(nour, "أنت فقط حتى الآن") and toast(nour, "تمت إزالة طارق"), "she removes him")
    ok(gone(tarek, "عميل أول") and until(tarek, "!!document.querySelector('#sh-create')"), "and it is gone from his page")
    w.db.rpc(w.tarek, "project_invite_accept", p_token=w.token(), p_name="طارق"); ok(sees(tarek, "عميل أول"), "invited again, it is back")
    if btn(tarek, "مغادرة").count() == 0: btn(tarek, "الأعضاء والرابط").click()
    btn(tarek, "مغادرة").click(); btn(tarek, "تأكيد المغادرة").click(); ok(gone(tarek, "عميل أول") and sees(nour, "أنت فقط حتى الآن"), "he can leave by himself")
    w.end("leaving")

def lost(p):
    w = World(p); w.client("عميل أول"); nour = w.open("nour", notebook=True); sees(nour, "عميل أول")
    f = "[data-shadd] input"; send = lambda n: (nour.fill(f, n), nour.press(f, "Enter"))
    w.sb.fail["project_save"] = "lost"; send("عميل ثانٍ")
    ok(sees(nour, "عميل ثانٍ") and until(nour, "document.querySelector('[data-shadd] input').value===''") and gone(nour, "لا يوجد رد"), "saved with its answer lost: it turns up, and the warning goes")
    w.sb.fail["project_save"] = "drop"; send("عميل ثالث"); ok(sees(nour, "لا يوجد رد") and nour.input_value(f) == "عميل ثالث", "not saved: it says so, and the name stays")
    nour.press(f, "Enter"); ok(until(nour, "[...document.querySelectorAll('.sh-list li')].length===3"), "sent again it is there")
    ok(w.clients() == ["عميل أول", "عميل ثانٍ", "عميل ثالث"], "once each: %s" % w.clients())
    w.sb.fail.update(project_save="lost", project_list=500); send("عميل مرة واحدة"); sees(nour, "لا يوجد رد"); nour.press(f, "Enter")
    until(nour, "!shS.busy"); w.sb.fail.clear(); ok(sees(nour, "عميل مرة واحدة") and w.clients().count("عميل مرة واحدة") == 1, "saved, its answer lost, and sent again before the page knew: one client, not two")
    w.sb.fail["project_save"] = 500; send("عميل رابع"); ok(sees(nour, "مشكلة في الخادم") and nour.input_value(f) == "عميل رابع", "a server error is said too"); w.sb.fail.clear()
    nour.fill(f, "نصف اس"); nour.evaluate("document.querySelector('[data-shadd] input').setSelectionRange(2,2)"); w.client("من شريكي", w.tarek)
    ok(sees(nour, "من شريكي") and nour.input_value(f) == "نصف اس" and nour.evaluate("[document.activeElement.id,document.activeElement.selectionStart]") == ["sh-c-" + w.sp, 2], "a client the partner adds does not touch what is being typed")
    w.sb.offline = True; ok(sees(nour, "آخر نسخة وصلت") and "عميل أول" in nour.inner_text("#view"), "with no network the last copy stays, and it says so")
    w.sb.offline = False; nour.evaluate("dispatchEvent(new Event('online'))"); ok(gone(nour, "آخر نسخة وصلت"), "and it goes away when the network is back")
    w.end("lost answers")

def sessions(p):
    w = World(p); w.client("عميل أول"); ctx = w.browser(notebook=True); nour = w.tab(ctx, "#/shared"); login(nour, "nour"); sees(nour, "عميل أول"); two = w.tab(ctx, "#/shared")
    ok(sees(two, "عميل أول"), "a second tab is signed in too")
    nour.evaluate("window.same=1"); w.sb.access.clear(); w.client("بعد التجديد"); ok(sees(nour, "بعد التجديد") and nour.locator("#sh-email").count() == 0, "an access token that ran out is renewed, and the page goes on")
    btn(two, "تسجيل الخروج").click(); two.wait_for_selector("#sh-email"); nour.wait_for_selector("#sh-email")
    ok("عميل أول" not in nour.inner_text("#view"), "signing out in one tab signs the other out, and nothing of it stays on the screen")
    nour.evaluate("goView('today')"); ok(sees(nour, "مهمة خاصة") and nour.evaluate("window.same") == 1 and nour.evaluate("!!localStorage.getItem('gh-cfg')"), "the notebook goes on as it was: not reloaded, not disconnected")
    login(two, "nour"); sees(two, "عميل أول"); nour.evaluate("goView('shared')"); ok(sees(nour, "عميل أول"), "signed in from one tab, in from both")
    # another account signs in from the second tab while the first still shows Nour's: nothing is written in the other's name
    s = w.sb._session(w.sara, mail("sara")); w.sb.calls.clear()
    nour.evaluate("""s=>{const e=document.querySelector('[data-shadd] input');sbLS.set(SB_SESS,{...s,user:{id:s.user.id,email:s.user.email}});e.value='كتبتها نور';e.form.requestSubmit()}""", s)
    ok(until(nour, "!!document.querySelector('#sh-create')") and "عميل أول" not in nour.inner_text("#view"), "another account signed in from another tab: the page is theirs, not a mix")
    ok(("project_save", w.sara) not in w.sb.calls and "كتبتها نور" not in w.clients(), "and nothing was saved in the wrong name")
    btn(two, "تسجيل الخروج").click() if btn(two, "تسجيل الخروج").count() else None
    w.sb.refresh.clear(); w.sb.access.clear(); ok(until(nour, "!!document.querySelector('#sh-email')"), "a session the server ended asks to sign in again")
    w.end("sessions")

def two_tabs_renew(p):
    """two tabs renew at once: the server takes the token once, and refuses the second tab before the first one has its answer"""
    w = World(p); w.client("عميل أول"); real, kept = w.sb.handle, []
    class Later:   # the first renewal is done on the server at once, its answer is kept back
        def __init__(self, route): self.route, self.request = route, route.request
        def fulfill(self, **k): kept.append((self.route, k))
    w.sb.handle = lambda route: real(Later(route) if "grant_type=refresh_token" in route.request.url and route.request.method == "POST" and not kept else route)
    ctx = w.browser(); nour = w.tab(ctx, "#/shared"); login(nour, "nour"); sees(nour, "عميل أول"); two = w.tab(ctx, "#/shared"); sees(two, "عميل أول")
    w.sb.access.clear(); w.client("بعد التجديد")
    for _ in range(100):
        if w.sb.refresh_calls >= 2: break
        nour.wait_for_timeout(100)
    ok(w.sb.refresh_calls >= 2 and len(kept) == 1, "both tabs asked with the same token: %s" % w.sb.refresh_calls)
    nour.wait_for_timeout(500); kept[0][0].fulfill(**kept[0][1])
    for pg in (nour, two): ok(sees(pg, "بعد التجديد") and pg.locator("#sh-email").count() == 0, "and neither is signed out")
    w.end("two tabs renew")

def late_refusal(p):
    """a tab that has not yet seen the session another tab just stored is refused with the old token: it must not write the old one over the new"""
    w = World(p); w.client("عميل أول"); pg = w.open("nour"); sees(pg, "عميل أول")
    stored = pg.evaluate("""()=>{const old=sbLS.get(SB_SESS),real=sbLS.get;sbLS.set(SB_SESS,{...old,access_token:"newer",refresh_token:"newer-rt"});
        sbLS.get=k=>k===SB_SESS?old:real(k);try{sbRefused(old.access_token)}catch(_){}sbLS.get=real;return real(SB_SESS).access_token}""")
    ok(stored == "newer", "the newer session stays in storage: %s" % stored[:12])
    w.end("late refusal")

def no_notebook(p):
    w = World(p); w.client("عميل أول"); ctx = w.browser(); pg = w.tab(ctx)
    ok(pg.locator("#gh-form").count() == 1, "a browser with nothing: the connect screen, as before")
    pg.locator("#gh-form").get_by_role("button", name="العملاء المشتركون").click(); login(pg, "tarek"); ok(sees(pg, "عميل أول"), "from there someone with an account gets to the shared clients")
    ok(not any(pg.locator(s).is_visible() for s in ("#side", "#tabs", "#segs", "#ai-fab", "#hd-more", "#foot", "#gh-settings")) and "العملاء المشتركون" in pg.title(), "only the shared clients are on the page " + pg.title())
    pg.evaluate("location.hash='#/today'"); pg.wait_for_timeout(300); ok(sees(pg, "عميل أول") and pg.evaluate("location.hash") == "#/shared", "another address leads back to them")
    btn(pg, "توصيل الدفتر").click(); ok(pg.locator("#gh-form").count() == 1, "and a notebook can still be connected")
    pg.reload(); ok(sees(pg, "عميل أول"), "opened again: the shared clients")
    btn(pg, "تسجيل الخروج").click(); pg.wait_for_selector("#sh-email"); pg.goto("about:blank"); pg.goto(SITE); ok(until(pg, "!!document.querySelector('#gh-form')"), "signed out, the plain link is the connect screen again")
    plain = w.tab(w.browser(notebook=True, html=open("../build/site_full.html", encoding="utf8").read())); until(plain, "loaded"); plain.evaluate("goView('clients')")
    ok(sees(plain, "عميل خاص") and btn(plain, "المشتركون").count() == 0, "a build with no Supabase project has no shared clients")
    w.end("no notebook")

def no_notebook_on_a_computer(p):
    """the menu of a notebook that is not there would leave a dead page"""
    w = World(p); w.client("عميل أول"); pg = w.tab(w.browser(w=1280)); pg.locator("#gh-form").get_by_role("button", name="العملاء المشتركون").click(); login(pg, "tarek"); ok(sees(pg, "عميل أول"), "a computer, someone with no notebook: his shared clients")
    ok(not any(pg.locator(s).first.is_visible() for s in ("#side", "#segs", "#ai-fab", "#hd-more")) and pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "and nothing of a notebook, no menu")
    pg.evaluate("goView('today')"); pg.keyboard.press("Control+k"); pg.wait_for_timeout(300); ok(pg.evaluate("location.hash") == "#/shared" and pg.locator("#search-ov").is_hidden(), "nothing leads out of them"); w.client("عميل ثان"); ok(sees(pg, "عميل ثان"), "and the page goes on asking for news")
    w.end("no notebook on a computer")

def my_link_again(p):
    """the link that was used once is what the member kept: it leads to the space, not to «ask for a new one»"""
    w = World(p, joined=False); w.client("عميل أول"); t = w.token(); ctx = w.browser(); pg = w.tab(ctx, "#/invite/" + t); login(pg, "tarek"); pg.wait_for_selector("#sh-join"); pg.fill("#sh-me", "طارق"); btn(pg, "قبول الدعوة").click(); sees(pg, "عميل أول")
    two = w.tab(ctx, "#/invite/" + t); ok(sees(two, "عميل أول") and "لم يعد صالح" not in two.inner_text("#view") and two.evaluate("location.hash") == "#/shared", "a member opens his link again: his clients")
    w.sb.fail["project_invite_accept"] = 500; three = w.tab(ctx, "#/invite/" + t); three.wait_for_timeout(1500); ok("لم يعد صالح" not in three.inner_text("#view"), "the server cannot say yet whether it is his: it does not tell him to ask for a new one: " + three.inner_text("#view")[:80]); w.sb.fail.clear(); ok(sees(three, "عميل أول"), "and then it opens")
    late = w.tab(w.browser(), "#/invite/" + t); ok(sees(late, "لم يعد صالحاً") and "سجّل الدخول" in late.inner_text("#view"), "signed out: the link is used, and he can sign in"); sara = w.open("sara", "#/shared"); sees(sara, "مساحة مشتركة جديدة"); sara.evaluate("t=>{location.hash='#/invite/'+t}", t); ok(sees(sara, "لم يعد صالحاً"), "somebody else still gets nothing from it"); ok([m["name"] for m in w.db.rpc(w.nour, "project_state", p_project=w.sp)["members"]] == ["نور", "طارق"], "and nobody joined by asking")
    w.end("my link again")

def work_left_behind(p):
    """said before someone is taken off, or leaves: what nobody will be doing any more"""
    w = World(p); c = w.client("عميل أول"); ids = {m["name"]: m["id"] for m in w.db.rpc(w.nour, "project_state", p_project=c)["members"]}
    for n, who in (("أ", ["طارق"]), ("ب", ["طارق"]), ("ج", ["طارق", "نور"]), ("د", ["نور"])): w.db.rpc(w.tarek if "طارق" in who else w.nour, "project_item_save", p_project=c, p_id=new(), p_kind="task", p_title=n, p_assignees=[ids[x] for x in who])
    nour = w.open("nour", notebook=True); sees(nour, "عميل أول"); btn(nour, "الأعضاء والرابط").click(); btn(nour, "إزالة").click(); ok(sees(nour, "بلا مسؤول: عملان مفتوحان"), "removing him: two of his are on nobody then, the one they share is not: " + nour.inner_text(".sh-ask"))
    tarek = w.open("tarek"); sees(tarek, "عميل أول"); btn(tarek, "الأعضاء والرابط").click(); btn(tarek, "مغادرة").click(); ok(sees(tarek, "بلا مسؤول: عملان مفتوحان"), "and he is told the same when he leaves")
    w.end("work left behind")

def in_beta(p):
    """there the notebook is the account's own, so the shared clients use the same sign-in"""
    w = World(p, joined=False); w.client("عميل أول"); w.sb.put(w.tarek, "config", "app", {"welcomed": True, "introDone": True, "seenRelease": LAST})
    ctx = w.browser(site=BETA, html=BETA_HTML); pg = w.tab(ctx, "#/invite/" + w.token())
    pg.fill("#bt-email", mail("tarek")); pg.fill("#bt-pw", PW); pg.click("#bt-go"); pg.wait_for_selector("#sh-join"); pg.fill("#sh-me", "طارق"); btn(pg, "قبول الدعوة").click()
    ok(sees(pg, "عميل أول") and pg.locator("#sh-email").count() == 0 and btn(pg, "تسجيل الخروج").count() == 0, "the beta: one sign-in for the notebook and the shared clients")
    ok(pg.evaluate("Object.keys(localStorage).includes('daftar-beta-session')&&!Object.keys(localStorage).some(k=>k.startsWith('beta:sbdb')||k.endsWith(':daftar-beta-session'))"), "kept under the names friends' browsers already have")
    pg.evaluate("goView('today')"); pg.reload(); ok(until(pg, "loaded&&!document.querySelector('#bt-login')"), "a reload stays signed in")
    w.end("beta")

RPC = "/rest/v1/rpc/"
def accounts(p):
    """what the review of the first version found: whose name a save goes out in, and signing out"""
    w = World(p); w.client("عميل أول"); ctx = w.browser(); nour = w.tab(ctx, "#/shared"); login(nour, "nour"); sees(nour, "عميل أول"); two = w.tab(ctx, "#/shared"); sees(two, "عميل أول")
    # Tarek, who is in the same space, signs in from the second tab, and the server is slow to say what he sees
    w.sb.hold = lambda m, path, q: path == RPC + "project_list"; w.sb.calls.clear()
    until(two, "!!shNow"); two.evaluate("s=>sbLS.set(SB_SESS,{...s,user:{id:s.user.id,email:s.user.email}})", w.sb._session(w.tarek, mail("tarek"))); nour.wait_for_timeout(700)
    ok(nour.locator("[data-shadd]").count() == 0 and "nour@" not in nour.inner_text("#view"), "another account signed in from another tab: her forms go at once, before the server answers")
    w.sb.release(); ok(sees(nour, "عميل أول") and sees(nour, "tarek@"), "then it is his page"); ok(not any(c[0] == "project_save" for c in w.sb.calls), "and nothing was saved")
    # signing out while an answer is on its way, with a token that ran out and a server that does not answer
    w.sb.hold = lambda m, path, q: path == RPC + "project_list"; until(nour, "!!shNow"); nour.wait_for_timeout(600)
    w.sb.access.clear(); nour.evaluate("sbSess.expires_at=0;sbLS.set(SB_SESS,sbSess)"); btn(nour, "تسجيل الخروج").click()
    ok(until(nour, "!!document.querySelector('#sh-email')", ms=1500) and nour.evaluate("sbLS.get(SB_SESS)") is None, "signing out is at once, whatever the server does")
    w.sb.release(); nour.wait_for_timeout(1200); ok("انتهت الجلسة" not in nour.inner_text("#view"), "and does not say that the session ended")
    login(nour, "tarek"); sees(nour, "عميل أول"); w.sb.log.clear(); btn(nour, "تسجيل الخروج").click(); ok(until(nour, "!!document.querySelector('#sh-email')") and any(x[1] == "/auth/v1/logout" for x in (nour.wait_for_timeout(500), w.sb.log)[1]), "the server is told too")
    # the browser's storage is full: the renewed session cannot be kept, and the old one must not come back
    full = w.tab(w.browser(), "#/shared"); full.evaluate("()=>{const s=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k.endsWith('daftar-share-session')&&window.full)throw new Error('quota');return s.call(this,k,v)}}")
    login(full, "nour"); sees(full, "عميل أول"); full.evaluate("window.full=1"); w.sb.access.clear(); w.client("بعد الامتلاء"); ok(sees(full, "بعد الامتلاء"), "with full storage a renewed session goes on")
    w.sb.access.clear(); full.evaluate("sbSess.expires_at=0"); w.client("وبعده"); ok(sees(full, "وبعده") and full.locator("#sh-email").count() == 0, "more than once")
    btn(full, "تسجيل الخروج").click(); full.evaluate("localStorage.clear()"); login(full, "nour"); ok(sees(full, "ذاكرة المتصفح ممتلئة"), "signed in with full storage: it says that it will not be remembered")
    # disconnecting the notebook on a borrowed computer
    own = w.open("nour", notebook=True); sees(own, "عميل أول"); own.evaluate("window.dispatchEvent(new Event('x'));ghConnectView('')"); own.click("#gh-forget"); own.click("#gh-forget"); own.wait_for_timeout(800)
    ok(own.evaluate("sbLS.get(SB_SESS)") is None, "disconnecting this browser signs the shared clients out too")
    w.end("accounts")

def invites(p):
    w = World(p, joined=False); w.client("عميل أول"); link = lambda: "#/invite/" + w.token()
    pg = w.tab(w.browser()); pg.wait_for_selector("#gh-form"); at = link(); pg.evaluate("h=>{location.hash=h}", at)
    ok(sees(pg, "دعوة من نور") and pg.locator("#gh-form").count() == 0, "an invite opened in a tab that showed the connect screen")
    w.sb.limit = (503, {}); login(pg, "tarek"); ok(sees(pg, "الخادم لا يستجيب") and "تحقق من الشبكة" not in pg.inner_text("#view"), "a server that is down is not blamed on the network"); w.sb.limit = None
    w.sb.hold = lambda m, path, q: path == "/auth/v1/token"; login(pg, "tarek"); ok(until(pg, "document.querySelector('#sh-login button').innerText.includes('جارٍ')&&document.querySelector('#sh-login button').getAttribute('aria-disabled')==='true'"), "while it is signing in the button says so")
    w.sb.release(); pg.wait_for_selector("#sh-join"); w.db.rpc(w.nour, "project_invite_revoke", p_project=w.sp); pg.fill("#sh-me", "طارق"); btn(pg, "قبول الدعوة").click()
    ok(sees(pg, "لم يعد صالحاً"), "a link cancelled while it was open")
    at = link(); pg.evaluate("h=>{location.hash=h}", at); pg.wait_for_selector("#sh-join"); pg.fill("#sh-me", "طارق"); btn(pg, "قبول الدعوة").click(); ok(sees(pg, "عميل أول"), "the next one works")
    pg.evaluate("h=>{location.hash=h}", at); pg.wait_for_timeout(700); ok("عميل أول" in pg.inner_text("#view") and pg.evaluate("location.hash") == "#/shared", "going back to a link that was accepted shows the space")
    nour = w.open("nour", notebook=True); sees(nour, "عميل أول"); nour.evaluate("h=>{location.hash=h}", link()); ok(sees(nour, "هذا رابطك") and nour.locator("#sh-join").count() == 0, "her own link tells her that it is for her partner")
    btn(nour, "متابعة").click(); sees(nour, "عميل أول")
    # half a name is there after a look at the private clients
    nour.fill("[data-shadd] input", "نصف اسم"); btn(nour, "عملائي").click(); sees(nour, "عميل خاص"); btn(nour, "المشتركون").click(); ok(until(nour, "document.querySelector('[data-shadd] input')?.value==='نصف اسم'"), "half a name is kept while looking at the private clients")
    # an answer that got lost, for something other than adding
    btn(nour, "الأعضاء والرابط").click(); btn(nour, "إزالة").click(); w.sb.fail["project_member_remove"] = "lost"; btn(nour, "تأكيد الإزالة").click()
    ok(sees(nour, "أنت فقط حتى الآن") and gone(nour, "لا يوجد رد"), "removed with the answer lost: the page sees that it happened, and does not go on warning")
    ok(sees(pg, "لم تعد مساحة «عملاء الفيديو» متاحة لك"), "who was removed is told, not shown an empty page")
    pg.keyboard.press("Control+k"); ok(not pg.locator("#search-ov").is_visible(), "no search of a notebook that is not there")
    w.end("invites")

def quiet(p):
    """what it asks the server for"""
    w = World(p); w.client("عميل أول"); pg = w.open("tarek"); sees(pg, "عميل أول"); pg.wait_for_timeout(700); n = lambda fn: sum(c[0] == fn for c in w.sb.calls)
    w.sb.calls.clear(); pg.wait_for_timeout(2500); ok(n("project_list") >= 2 and n("project_state") == 0, "nothing changed: only the list is asked for %s" % w.sb.calls[:4])
    pg.evaluate("Object.defineProperty(document,'hidden',{get:()=>window.away,configurable:true});window.away=true"); pg.wait_for_timeout(1000); w.sb.calls.clear(); pg.wait_for_timeout(1800); ok(w.sb.calls == [], "a hidden tab asks for nothing")
    w.client("وهو غائب"); pg.evaluate("window.away=false;document.dispatchEvent(new Event('visibilitychange'))"); ok(sees(pg, "وهو غائب", ms=3000), "and catches up when it is looked at")
    w.sb.fail["project_list"] = 500; pg.wait_for_timeout(1200); w.sb.calls.clear(); pg.wait_for_timeout(3000); ok(1 <= n("project_list") <= 2, "a server in trouble is asked less and less: %d" % n("project_list")); w.sb.fail.clear()
    w.sb.fail["project_list"] = 429; pg.evaluate("shPull()"); pg.wait_for_timeout(1000); ok(pg.evaluate("shWait") >= 60000, "«too many requests» waits a minute")
    w.end("quiet")

def beta_first_time(p):
    w = World(p, joined=False); w.client("عميل أول"); ctx = w.browser(site=BETA, html=BETA_HTML); ctx.add_init_script("new MutationObserver((_,o)=>{const e=document.getElementById('bt-pw');if(e){o.disconnect();e.focus()}}).observe(document,{childList:true,subtree:true})")
    pg = w.tab(ctx, "#/invite/" + w.token()); pg.wait_for_selector("#bt-pw"); pg.wait_for_timeout(300); ok(pg.evaluate("document.activeElement.id") == "bt-pw", "a password typed at once is not moved into the email field")
    ok(until(pg, "!!document.querySelector('#bt-email')") and pg.locator("#sh-email").count() == 0, "one sign-in form in the beta, not two")
    pg.fill("#bt-email", mail("tarek")); pg.fill("#bt-pw", PW); pg.click("#bt-go"); pg.wait_for_selector("#wl-form"); pg.click("#wl-form button[type=submit]"); pg.locator(".tour-skip").click()
    ok(sees(pg, "دعوة من نور"), "after the welcome and the tour of a new account the invite is there"); w.end("beta, first time")

def keep_first(w, part):
    """the first request with this in its address gets no answer: (the server's own handler, [that request])"""
    real, kept = w.sb.handle, []
    w.sb.handle = lambda route: kept.append(route) if part in route.request.url and route.request.method == "POST" and not kept else real(route)
    return real, kept

def late_renewal(p):
    """the answer to the renewal of the account that left comes after somebody else signed in: it must not touch their session"""
    refused = json.dumps({"error": "invalid_grant"}); cors = {"access-control-allow-origin": "*", "content-type": "application/json"}
    for status, who in ((200, "tarek"), (400, "tarek"), (400, "nour")):
        name = "%s late, then %s" % (status, who); w = World(p); w.client("عميل أول"); real, kept = keep_first(w, "grant_type=refresh_token"); pg = w.open("nour"); sees(pg, "عميل أول"); pg.evaluate("sbSess.expires_at=0;sbLS.set(SB_SESS,sbSess)"); wait_db(pg, lambda: kept)
        btn(pg, "تسجيل الخروج").click(); pg.wait_for_selector("#sh-email"); login(pg, who); until(pg, "w=>sbSess&&sbSess.user.email.startsWith(w)", who)
        kept[0].fulfill(status=status, headers=cors, body=json.dumps(w.sb._session(w.nour, mail("nour"))) if status == 200 else refused)
        ok(sees(pg, who + "@") and sees(pg, "عميل أول"), name + ": the page is of whoever signed in"); pg.wait_for_timeout(1500)
        ok(pg.evaluate("[sbSess,sbLS.get(SB_SESS)].map(s=>s&&s.user.email.split('@')[0])") == [who, who] and who + "@" in pg.inner_text("#view"), name + ": and stays so: %s" % pg.evaluate("[sbSess,sbLS.get(SB_SESS)].map(s=>s&&s.user.email)"))
        w.sb.calls.clear(); pg.fill("[data-shadd] input", "عميل جديد"); pg.keyboard.press("Enter"); sees(pg, "عميل جديد"); ok({c[1] for c in w.sb.calls if c[0] == "project_save"} == {getattr(w, who)}, name + ": what is added is in that name")
        w.end(name)

def refused_then_another(p):
    """a save that the server refused for its token is not sent again with the token of whoever signed in meanwhile"""
    w = World(p); w.client("عميل أول"); real, kept = keep_first(w, "/project_save"); pg = w.open("nour"); sees(pg, "عميل أول")
    pg.fill("[data-shadd] input", "كتبته نور"); pg.keyboard.press("Enter"); wait_db(pg, lambda: kept)
    two = w.tab(pg.context, "#/shared"); sees(two, "عميل أول"); btn(two, "تسجيل الخروج").click(); login(two, "tarek"); sees(two, "tarek@"); sees(pg, "tarek@")
    kept[0].fulfill(status=401, headers={"access-control-allow-origin": "*", "content-type": "application/json"}, body="{}"); until(pg, "!shS.busy")
    ok("كتبته نور" not in w.clients() and ("project_save", w.tarek) not in w.sb.calls, "what she wrote is not saved in his name"); ok(sees(pg, "دخل حساب آخر"), "and the page says why")
    w.end("refused, then another account")

def refused_twice(p):
    """refused, renewed, and refused again after somebody else signed in: it is not their session that ended"""
    w = World(p); w.client("عميل أول"); real, kept, armed = w.sb.handle, [], []
    w.sb.handle = lambda route: kept.append(route) if armed and "/project_save" in route.request.url and route.request.method == "POST" and len(kept) < 2 else real(route)
    refuse = lambda r: r.fulfill(status=401, headers={"access-control-allow-origin": "*", "content-type": "application/json"}, body="{}")
    pg = w.open("nour"); sees(pg, "عميل أول"); armed.append(1); pg.fill("[data-shadd] input", "كتبته نور"); pg.keyboard.press("Enter"); wait_db(pg, lambda: kept); refuse(kept[0]); wait_db(pg, lambda: len(kept) == 2)
    two = w.tab(pg.context, "#/shared"); sees(two, "عميل أول"); btn(two, "تسجيل الخروج").click(); login(two, "tarek"); sees(two, "tarek@"); until(pg, "sbSess&&sbSess.user.email.startsWith('tarek')&&!!shS.uid"); refuse(kept[1]); until(pg, "!shS.busy")
    pg.wait_for_timeout(500); ok(all(x.evaluate("sbSess&&sbSess.user.email") == mail("tarek") for x in (pg, two)) and "كتبته نور" not in w.clients(), "he stays signed in, in both tabs"); w.end("refused twice")

def note_of_another(p):
    """a message made of one account's data does not stay on the screen for the next one"""
    w = World(p); w.client("عميل أول"); pg = w.open("tarek"); sees(pg, "عميل أول"); two = w.tab(pg.context, "#/shared"); sees(two, "عميل أول")
    w.db.rpc(w.nour, "project_member_remove", p_project=w.sp, p_person=[m["id"] for m in w.db.rpc(w.nour, "project_state", p_project=w.sp)["members"] if m["name"] == "طارق"][0]); ok(sees(pg, "لم تعد مساحة «عملاء الفيديو»"), "setup: he is told which space is gone")
    btn(two, "تسجيل الخروج").click(); pg.wait_for_selector("#sh-email"); ok("عملاء الفيديو" not in pg.inner_text("#view"), "signed out from the other tab: the name of his space is not left above the sign-in")
    login(two, "sara"); ok(sees(pg, "sara@") and "عملاء الفيديو" not in pg.inner_text("#view"), "nor for the next account"); w.end("note of another")

def account_window(p):
    """the beta's account window says what happens to the shared clients: they are not in the file, and are not deleted with the account"""
    w = World(p); w.client("عميل أول")
    def window(who, name):
        w.sb.put(getattr(w, who), "config", "app", {"welcomed": True, "introDone": True, "seenRelease": LAST}); pg = w.tab(w.browser(site=BETA, html=BETA_HTML)); pg.fill("#bt-email", mail(who)); pg.fill("#bt-pw", PW); pg.click("#bt-go"); until(pg, "typeof loaded!=='undefined'&&loaded&&!document.querySelector('#bt-login')")
        n = len(w.sb.calls); pg.evaluate("btAccount()"); pg.click('[data-bt="del"]'); wait_db(pg, lambda: any(c[0] == "project_list" for c in w.sb.calls[n:])); return pg
    text = lambda pg: pg.inner_text("#bt-acc")
    pg = window("nour", "her"); ok(until(pg, "document.getElementById('bt-acc').querySelector('#bt-expnote').innerText.includes('ولا يحتوي أيضاً على العملاء المشتركين')"), "beside the download: the shared clients are not in the file")
    ok("العملاء المشتركون ليسوا في الملف، ولا يتم حذفهم" in pg.inner_text("#bt-delbox") and "تبقى عند شريكك" in pg.inner_text("#bt-delbox"), "in the delete box: they are not deleted, and who keeps them")
    ok(pg.evaluate("document.getElementById('bt-delw').getAttribute('aria-describedby').split(' ').every(id=>document.getElementById(id))"), "and it is read with the box for the word")
    pg = window("sara", "sara"); ok(until(pg, "document.getElementById('bt-delsh').textContent===''") and "المشترك" not in text(pg), "someone with no shared clients is not told about them")
    w.sb.hold = lambda m, path, q: path.endswith("project_list"); pg.click('[data-bt="close-acc"]'); pg.evaluate("btAccount()"); pg.click('[data-bt="del"]'); wait_db(pg, lambda: w.sb.held); ok("ولا يتم حذفهم" in pg.inner_text("#bt-delbox"), "while the server has not answered, the delete box says it already"); w.sb.release()
    pg = window("sara", "sara"); pg.click('[data-bt="close-acc"]'); w.sb.access.clear(); w.sb.refresh.clear(); pg.evaluate("btAccount()"); ok(until(pg, "!!document.querySelector('#bt-login')", ms=4000), "a session that ended is noticed there: the sign-in opens")
    w.sb.fail["project_list"] = 500; ok("العملاء المشتركون ليسوا في الملف، ولا يتم حذفهم" in text(window("sara", "sara")) and until(w.pages[-1], "document.querySelector('#bt-expnote').innerText.includes('المشتركين')"), "when the server does not say, it is said"); w.sb.fail.clear()
    w.end("account window")

def drawn_after_a_save(p):
    """between the answer to a save and the list that follows, the page does not show what is not true"""
    w = World(p, joined=False); w.client("عميل أول"); pg = w.tab(w.browser(), "#/invite/" + w.token()); login(pg, "tarek"); pg.wait_for_selector("#sh-join"); pg.fill("#sh-me", "طارق"); slow = lambda: setattr(w.sb, "hold", lambda m, path, q: path.endswith("project_list")); slow(); btn(pg, "قبول الدعوة").click(); wait_db(pg, lambda: w.db.admin("select 1 from public.project_members where name = 'طارق'")["rows"] and w.sb.held); pg.wait_for_timeout(200)
    ok(pg.locator("#sh-create").count() == 0, "an invite was accepted and the list is slow: no form to make a space"); w.sb.release(); ok(sees(pg, "عميل أول"), "then the space")
    nour = w.open("nour", notebook=True); sees(nour, "عميل أول"); btn(nour, "الأعضاء والرابط").click(); btn(nour, "إنشاء رابط دعوة").click(); nour.wait_for_selector("#sh-link"); until(nour, "!shS.busy"); ok(nour.evaluate("document.activeElement.dataset.sh") == "copy", "a new link: the keyboard is on copying it: %s" % nour.evaluate("document.activeElement.outerHTML.slice(0,60)")); w.end("drawn after a save")

def own_space_after_removal(p):
    """removed while on a client's page, then a space of his own: he sees the new space"""
    w = World(p); c = w.client("عميل أول"); pg = w.open("tarek", "#/shared/" + c); sees(pg, "الفيديوهات")
    w.db.rpc(w.nour, "project_member_remove", p_project=w.sp, p_person=[m["id"] for m in w.db.rpc(w.nour, "project_state", p_project=w.sp)["members"] if m["name"] == "طارق"][0]); pg.wait_for_selector("#sh-create")
    sees(pg, "لم تعد مساحة"); pg.fill("#sh-name", "مساحتي"); pg.fill("#sh-me", "طارق"); btn(pg, "إنشاء المساحة").click()
    ok(sees(pg, "أنت فقط حتى الآن") and "غير متاح" not in pg.inner_text("#view") and pg.evaluate("location.hash") == "#/shared", "his new space is there: " + pg.inner_text("#view")[:80])
    link = w.tab(w.browser(), "#/shared/" + c); login(link, "sara"); link.wait_for_selector("#sh-create"); btn(link, "تسجيل الخروج").click(); login(link, "nour"); ok(sees(link, "الفيديوهات"), "a client's address opened with the wrong account still opens after signing in with the right one"); w.end("own space after removal")

def looks(p):
    w = World(p); long = "شركة طويلة الاسم جداً للإنتاج الإعلامي والتسويق الرقمي وصناعة المحتوى المرئي والمسموع"
    for n in (long, "x" * 110, "Café 24"): w.client(n)
    axe = open("npmm/node_modules/axe-core/axe.min.js", encoding="utf8").read()
    for width, scheme in ((360, "light"), (400, "dark"), (1280, "light"), (1280, "dark")):
        pg = w.open("nour", notebook=True, w=width, scheme=scheme); sees(pg, "Café 24"); btn(pg, "الأعضاء والرابط").click(); btn(pg, "إنشاء رابط دعوة").or_(btn(pg, "رابط جديد")).first.click(); pg.wait_for_selector("#sh-link"); btn(pg, "إزالة").click()
        tag = "%s-%s" % (width, scheme)
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('#sh *')].every(e=>{const r=e.getBoundingClientRect();return !r.width||(r.left>=-1&&r.right<=innerWidth+1)})"), tag + ": nothing is wider than the screen")
        small = pg.evaluate("[...document.querySelectorAll('#sh button,#sh input')].filter(e=>e.getBoundingClientRect().height<(e.closest('.segs')?40:44)).map(e=>e.outerHTML.slice(0,80))"); ok(small == [], tag + ": everything is big enough to press %s" % small[:2])
        ok(pg.locator("#sh .btn.primary").count() == 1, tag + ": one main button, the open panel's: %s" % pg.locator("#sh .btn.primary").all_inner_texts())
        ok(pg.evaluate("Math.abs(document.querySelector('#sh h2').getBoundingClientRect().right-document.querySelector('.sh-switch').getBoundingClientRect().right)<=1"), tag + ": the page's text starts on the same line as the switch")
        if width == 1280: ok(pg.evaluate("(([y,n])=>Math.abs(y-n)<2)([...document.querySelectorAll('.sh-ask .btn')].map(e=>e.getBoundingClientRect().top))"), tag + ": yes and no are side by side")
        pg.evaluate(axe); bad = pg.evaluate("axe.run('#view',{resultTypes:['violations']}).then(r=>r.violations.map(v=>v.id+': '+v.nodes[0].html.slice(0,120)))"); ok(bad == [], tag + ": accessibility %s" % bad[:3])
        if "--shots" in sys.argv: pg.screenshot(path="../build/shared-%s.png" % tag, full_page=True)
    for name, at in (("invite", "#/invite/" + w.token()), ("login", "#/shared")):
        pg = w.tab(w.browser(w=390), at); pg.wait_for_selector("#sh-email")
        if "--shots" in sys.argv: pg.screenshot(path="../build/shared-%s.png" % name, full_page=True)
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), name + ": fits a phone")
        h = pg.locator("h1:visible,h2:visible").all_inner_texts(); ok(len(h) == len(set(h)), name + ": no heading twice %s" % h)
    w.end("looks")

run(whole_way, leaving, lost, sessions, two_tabs_renew, late_refusal, late_renewal, refused_then_another, refused_twice, note_of_another, account_window, drawn_after_a_save, own_space_after_removal, no_notebook, no_notebook_on_a_computer, my_link_again, work_left_behind, in_beta, beta_first_time, invites, accounts, quiet, looks)
