# 26 Dec 2026: the light/dark switch in the header of every page. One press goes to the opposite of what is on screen; when that is what the
# device shows anyway, the choice goes back to «تلقائي». It writes the same setting as «المظهر» in Settings, and the look is on the page before it is drawn.
import http.server, threading
import harness, fontmock, testcsp
from harness import *
from playwright.sync_api import Browser
_new = Browser.new_context
def screen(w, touch=False, h=900, **k):
    """page(); touch=True is a phone's or a tablet's screen: the css for fingers applies"""
    Browser.new_context = (lambda self, **c: _new(self, **{**c, "has_touch": True, "is_mobile": True})) if touch else _new
    return page(w, h, **k)
RAW = "header [data-theme-flip]"   # two in the page, like the search button: beside the title on a computer, with the round buttons under 960px
BTN = RAW + ":visible"
TO_DARK, TO_LIGHT = "تغيير المظهر إلى الغامق", "تغيير المظهر إلى الفاتح"
PAPER = {"light": "rgb(248, 247, 242)", "black": "rgb(14, 14, 14)", "graphite": "rgb(28, 28, 30)"}
paper = lambda pg: pg.evaluate("getComputedStyle(document.body).backgroundColor")
name = lambda pg, s=BTN: pg.get_attribute(s, "aria-label")
kept = lambda pg: pg.evaluate("LS.getItem('daftar-theme')||'auto'")
marked = lambda pg: pg.evaluate("[...document.querySelectorAll('[data-theme-set][aria-pressed=true]')].map(b=>b.dataset.themeSet)")
VIEWS = ["today", "upcoming", "all", "work", "clients", "proj", "team", "notes", "journal", "files", "content", "focus", "week", "analytics", "settings", "habits", "money", "countdown", "shared"]
PROJECT = "goView('project:'+tasks.find(t=>!t.parentId&&subsOf(t.id).length).id)"
# the button is on screen, and nothing lies over it
SEEN = "s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length)"
ON_TOP = "s=>{const b=(" + SEEN + ")(s)[0];if(!b)return false;const r=b.getBoundingClientRect(),e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.width>0&&r.left>=0&&r.right<=innerWidth&&r.top>=0&&b.contains(e)}"

for store, B in (("GitHub", "stage_full.html"), ("account", SB_BUILD)):
    with screen(390, True, build=B, motion="reduce") as pg:
        ok(pg.locator(BTN).count() == 1, f"{store}: one switch in the header")
        if not pg.locator(BTN).count(): continue
        missing = []
        for v in VIEWS + ["project"]:
            pg.evaluate(PROJECT) if v == "project" else pg.evaluate("v=>goView(v)", v); pg.wait_for_timeout(60)
            if not pg.evaluate(ON_TOP, RAW): missing.append(v)
        ok(not missing, f"{store}: the switch can be pressed on every page {missing}")

        # one press, from a page that is not Settings: the look changes, the page and what is typed in it stay
        pg.tab("today"); pg.evaluate("LS.setItem('daftar-dark','graphite')"); pg.reload(); pg.wait_for_timeout(900)
        box = pg.locator("#view input[type=text]:visible, #view input:not([type]):visible, #view textarea:visible").first
        box.fill("كلام لم يحفظ بعد")
        ok(paper(pg) == PAPER["light"] and name(pg) == TO_DARK, f"{store}: light, and the switch says it goes to dark ({name(pg)})")
        pg.evaluate("window.drawn=document.querySelector('#view').firstElementChild"); pg.click(BTN)
        ok(paper(pg) == PAPER["graphite"] and name(pg) == TO_LIGHT, f"{store}: one press: dark, the graphite that was chosen {paper(pg)}")
        ok(box.input_value() == "كلام لم يحفظ بعد" and pg.evaluate("drawn.isConnected"), f"{store}: the page is not drawn again: whatever is typed in it stays")
        ok(pg.get_attribute(BTN, "title") == TO_LIGHT and pg.get_attribute(BTN, "aria-pressed") is None, f"{store}: the name changes, so it is not a pressed button too")
        # a press is not a press «outside»: the new note stays open with the item being typed, and a box that only the focus keeps is not emptied by the next redraw
        pg.tab("notes"); pg.click("[data-kcopen=list]"); pg.wait_for_selector('[data-klnew="kc"]'); pg.fill('[data-klnew="kc"]', "لبن"); pg.click(BTN); pg.wait_for_timeout(150)
        ok(pg.evaluate("kc.open&&document.querySelector('[data-klnew=\"kc\"]').value") == "لبن", f"{store}: a new note stays open, with the half-typed item")
        pg.evaluate("kcClose()"); pg.evaluate(PROJECT); step = pg.locator("#view input[id^=addsub]").first; step.fill("خطوة جديدة"); pg.click(BTN); pg.evaluate("render()")
        ok(step.input_value() == "خطوة جديدة", f"{store}: a half-typed step is still there after the next redraw")
        pg.reload(); pg.wait_for_timeout(900)
        ok(paper(pg) == PAPER["graphite"] and name(pg) == TO_LIGHT, f"{store}: dark stays after a reload")

        # in step with Settings, both ways
        pg.tab("settings"); ok(marked(pg) == ["dark"], f"{store}: Settings shows it {marked(pg)}")
        pg.click(BTN); ok(paper(pg) == PAPER["light"] and marked(pg) == ["auto"] and kept(pg) == "auto", f"{store}: back to what the device shows is «تلقائي» again, marked at once {marked(pg)} {kept(pg)}")
        pg.click("[data-theme-set=dark]"); ok(name(pg) == TO_LIGHT, f"{store}: a choice in Settings turns the switch")
        pg.click("[data-theme-set=auto]"); ok(name(pg) == TO_DARK, f"{store}: and so does «تلقائي»")
        pg.click("[data-theme-set=light]"); pg.click(BTN); pg.click(BTN); ok(kept(pg) == "light", f"{store}: two presses change nothing, also when «فاتح» was chosen by hand ({kept(pg)})")
        pg.click("[data-theme-set=auto]"); pg.click(BTN); pg.click(BTN); ok(kept(pg) == "auto", f"{store}: nor when it was «تلقائي» ({kept(pg)})")
        pg.emulate_media(color_scheme="dark"); ok(until(pg, f"document.querySelector('{RAW}').getAttribute('aria-label')==='{TO_LIGHT}'") and paper(pg) == PAPER["graphite"], f"{store}: the device turns dark: the page and the switch follow")
        pg.click(BTN); ok(paper(pg) == PAPER["light"] and kept(pg) == "light" and marked(pg) == ["light"], f"{store}: a press on a dark device keeps «فاتح»")
        pg.emulate_media(color_scheme="light"); pg.wait_for_timeout(100); pg.emulate_media(color_scheme="dark"); pg.wait_for_timeout(100)
        ok(kept(pg) == "light" and paper(pg) == PAPER["light"], f"{store}: the device changing back and forth does not undo a choice")

with screen(1280) as pg:
    if pg.locator(BTN).count():
        for key, want in (("Enter", PAPER["black"]), ("Space", PAPER["light"])):
            pg.focus(BTN); pg.keyboard.press(key)
            ok(paper(pg) == want and pg.evaluate("s=>document.activeElement.matches(s)", RAW), f"keyboard: {key} works and the focus stays")
        ok(pg.evaluate(f"s=>({SEEN})(s+' svg').length", RAW) == 1 and not pg.inner_text(BTN).strip(), "a drawn icon, one at a time, no typed sign")
        # the same notebook in another tab
        two = pg.context.new_page(); two.goto(pg.url); two.wait_for_timeout(900)
        pg.click(BTN); ok(until(two, "getComputedStyle(document.body).backgroundColor==='rgb(14, 14, 14)'") and name(two) == TO_LIGHT, "another open tab follows")
        two.click(BTN); ok(paper(two) == PAPER["light"], "and one press there is one change"); two.close()
        # an open note, with words still being typed
        pg.evaluate("goView('notes')"); pg.locator(".kcard").first.click(); pg.wait_for_timeout(300)
        note = pg.evaluate("kmId"); pg.click(BTN)
        ok(bool(note) and pg.evaluate("kmId") == note, "an open note stays open")
        # a device that refuses to keep the choice says so
        pg.evaluate("()=>{Storage.prototype.setItem=()=>{throw new Error('full')}}"); pg.click(BTN)
        ok(until(pg, "/ماتحفظش/.test(document.querySelector('.toast')?.textContent||'')"), "a choice that was not saved says so")

# the header has room for it: long names, the running timer, a save that failed
FIT = """()=>{const all=['#view-title','#sync','#ai-fab','header .s-open','#hd-more','.th-b','.th-t','.s-title','header .h-sub .date','header .h-row .s-menu'].map(s=>[s,document.querySelector(s)]).filter(([,e])=>e&&e.getClientRects().length).map(([s,e])=>[s,e.getBoundingClientRect()]).filter(([,r])=>r.width&&r.height);
 const bad=[];for(const [s,r] of all){if(r.left<-.5||r.right>innerWidth+.5)bad.push(s+' off screen');for(const [t,q] of all)if(s<t&&r.left<q.right-.5&&q.left<r.right-.5&&r.top<q.bottom-.5&&q.top<r.bottom-.5)bad.push(s+' over '+t)}
 const t=document.querySelector('#view-title');if(t.scrollWidth>t.clientWidth+1)bad.push('title cut');
 if(document.documentElement.scrollWidth>innerWidth)bad.push('sideways scroll');return bad}"""
LONG = "تجهيز حملة الإطلاق مع فريق التصوير والمونتاج ومراجعة كل المواعيد قبل نهاية الشهر"
for w, t in ((360, True), (390, True), (800, True), (800, False), (1024, True), (1280, False)):
    with screen(w, t) as pg:
        how = f"{w}px{' touch' if t else ''}"
        if not pg.locator(BTN).count(): ok(False, f"{how}: no switch"); continue
        r = pg.locator(BTN).bounding_box(); low = 44 if t else 34
        ok(r["width"] >= low and r["height"] >= low, f"{how}: {r['width']:.0f} by {r['height']:.0f}")
        tops = pg.evaluate("[...document.querySelectorAll('#ai-fab,header .gear,.th-t,.s-title')].filter(e=>e.getClientRects().length).map(e=>{const r=e.getBoundingClientRect();return Math.round(r.top+r.height/2)})")
        ok(max(tops) - min(tops) <= 1, f"{how}: the buttons are in one line {tops}")
        left = pg.locator(BTN).bounding_box()["x"]
        pg.evaluate("startPomo(tasks.find(t=>isOpen(t)).id)"); bad = {}
        for v in ("today", "all", "countdown", "analytics", "settings"):
            pg.tab(v); l = pg.evaluate(FIT)
            if l: bad[v] = l
        one = pg.evaluate("(()=>{const t=document.querySelector('#view-title');goView('countdown');return Math.round(t.getBoundingClientRect().height/parseFloat(getComputedStyle(t).lineHeight))})()")
        ok(one == 1, f"{how}: the longest page name is on one line")
        pg.evaluate("setSync('err','سجّل دخول تاني')"); pg.tab("today"); l = pg.evaluate(FIT)
        if l: bad["not saved"] = l
        pg.evaluate("t=>{const p=tasks.find(x=>!x.parentId&&subsOf(x.id).length);p.title=t;goView('project:'+p.id)}", LONG); pg.wait_for_timeout(150); l = pg.evaluate(FIT)
        if l: bad["long name"] = l
        ok(not bad, f"{how}: the header fits, with the timer running {bad}")
        pg.evaluate("t=>{const p=tasks.find(x=>x.id===projId);p.title=t;render()}", "Documentation"); l = pg.evaluate(FIT); ok(not l, f"{how}: a name that is one long word fits {l}")
        pg.evaluate("t=>{const p=tasks.find(x=>x.id===projId);p.title=t;render()}", LONG)
        # beside three buttons this name made the header 199px high at 390 and 231px at 360; beside four it would be more, so on a phone it has a row of its own
        high = pg.evaluate("document.querySelector('header').getBoundingClientRect().height"); ok(high <= 160, f"{how}: a project's long name does not push the page down ({high:.0f}px)")
        if w < 960: ok(abs(pg.locator(BTN).bounding_box()["x"] - left) <= 1, f"{how}: and the switch is where it is on the other pages")

# between a phone and a tablet, where the words of a failed save are written out
with screen(440, True) as pg:
    pg.tab("settings"); pg.evaluate("setSync('err','مساحة المتصفح مليانة، ماتقفلش الصفحة')"); bad = {}
    for w in range(440, 641, 20):
        pg.set_viewport_size({"width": w, "height": 844}); pg.wait_for_timeout(50); l = pg.evaluate(FIT)
        if l: bad[w] = l
    ok(not bad, f"440 to 640px, a save that failed: every button is on screen {bad}")

# screens without the page's header, or with a part of it
with screen(390, True) as pg:
    pg.evaluate("ghConnectView('')"); ok(pg.evaluate(ON_TOP, RAW), "the GitHub connect screen has it")
    if pg.locator(BTN).count(): pg.click(BTN); ok(paper(pg) == PAPER["black"] and pg.is_visible("#gh-form"), "and it works there")
with screen(390, True, build=SB_BUILD) as pg:
    pg.evaluate("()=>{sbNeedLogin()}"); pg.wait_for_selector("#bt-login"); IN = "#bt-login [data-theme-flip]"
    ok(pg.locator(IN).count() == 1 and pg.evaluate(ON_TOP, IN), "the sign-in screen has its own")
    if pg.locator(IN).count():
        pg.fill("#bt-email", "sara@example.com"); pg.click(IN)
        ok(paper(pg) == PAPER["black"] and name(pg, IN) == TO_LIGHT and pg.input_value("#bt-email") == "sara@example.com", "it works there, and the typed email stays")
        r = pg.locator(IN).bounding_box(); ok(r["width"] >= 44 and r["height"] >= 44, f"finger size there too {r}")

# no flash: the first part of the page arrives, the script at its end does not. What is drawn by then already has the chosen look
class Slow(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path not in PAGES: self.send_error(404); return
        a, b = PAGES[self.path]
        self.send_response(200); self.send_header("content-type", "text/html; charset=utf-8"); self.end_headers()
        self.wfile.write(a); self.wfile.flush(); GO.wait(20); self.wfile.write(b)
PAGES, GO = {}, threading.Event()
for path, build in (("/gh", "stage_full.html"), ("/sb", SB_BUILD)):
    html = testcsp.serve(open("../build/" + build, encoding="utf8").read()); cut = html.index('<main id="view"')
    PAGES[path] = (html[:cut].encode(), html[cut:].encode())
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Slow); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch()
    for path, pre in (("/gh", "test:"), ("/sb", "beta:")):
        for device, look, dark, want in (("light", "dark", "black", "black"), ("light", "dark", "graphite", "graphite"), ("dark", "light", "black", "light"), ("dark", "auto", "graphite", "graphite")):
            GO.clear(); ctx = _new(b, color_scheme=device); testclock.install(ctx); fontmock.install(ctx)
            ctx.route("https://api.github.com/**", lambda r: r.abort()); ctx.route("https://*.supabase.co/**", lambda r: r.abort())
            ctx.add_init_script(f"localStorage.setItem('{pre}daftar-theme','{look}');localStorage.setItem('{pre}daftar-dark','{dark}')")
            pg = ctx.new_page(); pg.goto(f"http://127.0.0.1:{srv.server_address[1]}{path}", wait_until="commit")
            here = until(pg, "document.querySelector('header')&&!document.querySelector('#view')")
            ok(here and paper(pg) == PAPER[want], f"{path[1:]}: {look} {dark} on a {device} device: the first thing drawn is {want} ({paper(pg)})")
            GO.set(); ctx.close()
    # the same while the font has not arrived: the page's colours do not wait for it. And the browser's own bar has them too
    PAGES["/font"] = (testcsp.serve(open("../build/stage_full.html", encoding="utf8").read()).encode(), b""); GO.set()
    ctx = _new(b, color_scheme="light"); ctx.route("https://api.github.com/**", lambda r: r.abort()); held = []; ctx.route("https://fonts.googleapis.com/**", held.append)
    ctx.add_init_script("localStorage.setItem('test:daftar-theme','dark')"); pg = ctx.new_page(); pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/font", wait_until="commit")
    ok(until(pg, "document.body&&getComputedStyle(document.body).backgroundColor==='rgb(14, 14, 14)'") and len(held) == 1 and not pg.evaluate("!!document.querySelector('#view')"), "a slow font does not leave the page white")
    ok(pg.evaluate("[...new Set([...document.querySelectorAll('meta[name=\"theme-color\"]')].map(m=>m.content))]") == ["#0E0E0E"], "the browser's bar is dark from the start"); ctx.close()
    # the first time at the main address after it became the accounts page: the look chosen in the notebook that was there
    GO.clear(); ctx = _new(b, color_scheme="light"); testclock.install(ctx); fontmock.install(ctx); ctx.route("https://*.supabase.co/**", lambda r: r.abort())
    ctx.add_init_script("localStorage.setItem('daftar-theme','dark');localStorage.setItem('gh-cfg','{}')"); pg = ctx.new_page(); pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/sb", wait_until="commit")
    ok(until(pg, "document.querySelector('header')&&!document.querySelector('#view')") and paper(pg) == PAPER["black"], "the look of the old notebook is there from the first drawing too"); GO.set(); ctx.close()
    b.close()
srv.shutdown()
done()
