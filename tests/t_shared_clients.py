# The shared clients (#115, 41_shared.js): sign in, a space, an invite link, every client on one page, for two people with an account each.
# The database is the real schema (shared_mock.py). Everybody here is invented.
import testclock, fontmock
import json, re, sys, uuid
from playwright.sync_api import sync_playwright
from gh_mock import FakeGitHub
from shared_mock import FakeShared
SITE, BETA = "https://malekahmed01.github.io/daftar-malek/test/", "https://malekahmed01.github.io/daftar-malek/beta/"
def built(name):
    """the built page; it asks for news every half second instead of every 4, so the tests do not wait"""
    s = open("../build/" + name, encoding="utf8").read(); assert s.count("SH_POLL=4000") == 1; return s.replace("SH_POLL=4000", "SH_POLL=500")
HTML, BETA_HTML = built("stage_full.html"), built("beta_full.html")
LAST = re.findall(r'\{id:"([0-9a-z-]+)",items:\[', HTML)[-1]   # the «what is new» card counts as read
PW = "synthetic-pass-1"
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
def until(pg, js, arg=None, ms=12000):
    try: pg.wait_for_function(js, arg=arg, timeout=ms); return True
    except Exception: return False
sees = lambda pg, t, **k: until(pg, "t=>document.getElementById('view').innerText.includes(t)", t, **k)
gone = lambda pg, t: until(pg, "t=>!document.getElementById('view').innerText.includes(t)", t)
toast = lambda pg, t: until(pg, "t=>document.getElementById('toast').innerText.includes(t)", t)
btn = lambda pg, name, within="#view": pg.locator(within).get_by_role("button", name=name, exact=True)
new = lambda: str(uuid.uuid4())
mail = lambda who: who + "@example.invalid"

class World:
    """Nour owns a space and has a notebook on GitHub; Tarek has only an account; Sara has an account and nothing to do with them."""
    def __init__(self, p, space=True, joined=True):
        self.b = p.chromium.launch(); self.sb = FakeShared(); self.db = self.sb.db; self.pages = []
        self.nour, self.tarek, self.sara = (self.sb.add_user(mail(n), PW) for n in ("nour", "tarek", "sara"))
        if space: self.sp = new(); self.db.rpc(self.nour, "project_save", p_id=self.sp, p_name="عملاء الفيديو", p_my_name="نور")
        if space and joined: self.db.rpc(self.tarek, "project_invite_accept", p_token=self.token(), p_name="طارق")
    def token(self): return self.db.rpc(self.nour, "project_invite_create", p_project=self.sp)["token"]
    def client(self, name, uid=None): c = new(); self.db.rpc(uid or self.nour, "project_save", p_id=c, p_name=name, p_parent=self.sp); return c
    def clients(self): return [r["name"] for r in self.db.admin("select name from public.projects where parent_id is not null order by created_at, id")["rows"]]
    def browser(self, notebook=False, w=400, h=900, scheme="light", site=SITE, html=HTML):
        ctx = self.b.new_context(viewport={"width": w, "height": h}, color_scheme=scheme, reduced_motion="reduce", timezone_id=testclock.TZ); testclock.install(ctx)
        ctx.route("https://*.supabase.co/**", self.sb.handle); ctx.route(site + "**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)); fontmock.install(ctx)
        ctx.site = site; ctx.gh = None
        if notebook:
            ctx.gh = FakeGitHub(); ctx.gh.seed({"config": {"app": {"seenRelease": LAST}}, "tasks": {"t1": {"title": "مهمة خاصة", "area": "work", "pri": "blue", "status": "open", "client": "عميل خاص", "planDate": testclock.today().isoformat(), "createdAt": 1, "notes": ""}}})
            ctx.route("https://api.github.com/**", ctx.gh.handle)
            ctx.add_init_script("if(!localStorage.getItem('gh-cfg'))localStorage.setItem('gh-cfg',JSON.stringify({repo:'MalekAhmed01/daftar-malek-data',token:'good-token'}))")
        return ctx
    def tab(self, ctx, at=""):
        pg = ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e))); self.pages.append(pg)
        pg.goto(ctx.site + at); return pg
    def open(self, who, at="#/shared", **k):
        """someone who is signed in, on the shared clients"""
        pg = self.tab(self.browser(**k), at); login(pg, who); return pg
    def end(self, name):
        errs = [e for pg in self.pages for e in pg.errs]; ok(errs == [], "%s: no script errors %s" % (name, errs[:3])); self.b.close(); self.db.close()
def login(pg, who, pw=PW): pg.wait_for_selector("#sh-email"); pg.fill("#sh-email", mail(who)); pg.fill("#sh-pw", pw); pg.locator("#sh-login button[type=submit]").click()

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
    nour.evaluate("window.same=1"); w.sb.access.clear(); ok(sees(nour, "عميل أول") and until(nour, "()=>sbSess&&!document.querySelector('#sh-email')"), "an access token that ran out is renewed")
    w.client("بعد التجديد"); ok(sees(nour, "بعد التجديد"), "and the page goes on")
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

def in_beta(p):
    """there the notebook is the account's own, so the shared clients use the same sign-in"""
    w = World(p, joined=False); w.client("عميل أول"); w.sb.put(w.tarek, "config", "app", {"welcomed": True, "introDone": True, "seenRelease": LAST})
    ctx = w.browser(site=BETA, html=BETA_HTML); pg = w.tab(ctx, "#/invite/" + w.token())
    pg.fill("#bt-email", mail("tarek")); pg.fill("#bt-pw", PW); pg.click("#bt-go"); pg.wait_for_selector("#sh-join"); pg.fill("#sh-me", "طارق"); btn(pg, "قبول الدعوة").click()
    ok(sees(pg, "عميل أول") and pg.locator("#sh-email").count() == 0 and btn(pg, "تسجيل الخروج").count() == 0, "the beta: one sign-in for the notebook and the shared clients")
    ok(pg.evaluate("Object.keys(localStorage).includes('daftar-beta-session')&&!Object.keys(localStorage).some(k=>k.startsWith('beta:sbdb')||k.endsWith(':daftar-beta-session'))"), "kept under the names friends' browsers already have")
    pg.evaluate("goView('today')"); pg.reload(); ok(until(pg, "loaded&&!document.querySelector('#bt-login')"), "a reload stays signed in")
    w.end("beta")

def looks(p):
    w = World(p); long = "شركة طويلة الاسم جداً للإنتاج الإعلامي والتسويق الرقمي وصناعة المحتوى المرئي والمسموع"
    for n in (long, "x" * 110, "Café 24"): w.client(n)
    axe = open("npmm/node_modules/axe-core/axe.min.js", encoding="utf8").read()
    for width, scheme in ((360, "light"), (400, "dark"), (1280, "light"), (1280, "dark")):
        pg = w.open("nour", notebook=True, w=width, scheme=scheme); sees(pg, "Café 24"); btn(pg, "الأعضاء والرابط").click(); btn(pg, "إنشاء رابط دعوة").or_(btn(pg, "رابط جديد")).first.click(); pg.wait_for_selector("#sh-link"); btn(pg, "إزالة").click()
        tag = "%s-%s" % (width, scheme)
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('#sh *')].every(e=>{const r=e.getBoundingClientRect();return !r.width||(r.left>=-1&&r.right<=innerWidth+1)})"), tag + ": nothing is wider than the screen")
        small = pg.evaluate("[...document.querySelectorAll('#sh button,#sh input')].filter(e=>e.getBoundingClientRect().height<36).map(e=>e.outerHTML.slice(0,80))"); ok(small == [], tag + ": everything is big enough to press %s" % small[:2])
        pg.evaluate(axe); bad = pg.evaluate("axe.run('#view',{resultTypes:['violations']}).then(r=>r.violations.map(v=>v.id+': '+v.nodes[0].html.slice(0,120)))"); ok(bad == [], tag + ": accessibility %s" % bad[:3])
        if "--shots" in sys.argv: pg.screenshot(path="../build/shared-%s.png" % tag, full_page=True)
    for name, at in (("invite", "#/invite/" + w.token()), ("login", "#/shared")):
        pg = w.tab(w.browser(w=390), at); pg.wait_for_selector("#sh-email")
        if "--shots" in sys.argv: pg.screenshot(path="../build/shared-%s.png" % name, full_page=True)
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), name + ": fits a phone")
    w.end("looks")

only = [a for a in sys.argv[1:] if not a.startswith("--")]
with sync_playwright() as p:
    for fn in (whole_way, leaving, lost, sessions, no_notebook, in_beta, looks):
        if only and fn.__name__ not in only: continue
        try: fn(p)
        except Exception as e: ok(False, "%s: crashed: %s" % (fn.__name__, str(e)[:1500]))
print(len(fails), "failures")
