# #263: the inbox of work that is with the client. Beside «العمل» in the side list, a small window: what needs an answer, and what is waiting.
# First asked a day after it was sent, «ليس بعد» asks again after two days. Both stores; in an account also my drafts in the shared space.
from shared_world import World, sync_playwright, until, sees, toast, new, BETA, BETA_HTML, LAST, mail, PW, wait_db
import shared_world
from harness import *

def put(pg, i, **x):
    base = {"title": "مهمة " + i, "area": "work", "kind": "", "pri": "blue", "client": "عميل تجريبي", "stage": "review", "due": "", "notes": "",
            "status": "open", "planDate": "", "doneAt": None, "doneDate": None, "sentOn": "@ago"}
    pg.evaluate("([i,d])=>{for(const k in d)if(d[k]==='@today')d[k]=today();else if(d[k]==='@ago')d[k]=plusDays(-1);d.createdAt=Date.now()-5*864e5;return db.collection('tasks').doc(i).set(d)}", [i, {**base, **x}])
    until(pg, "tasks.some(x=>x.id==='%s')" % i)
def get(pg, i): return pg.evaluate("i=>({...tasks.find(t=>t.id===i)})", i)
T = lambda pg, n=0: pg.evaluate("n=>plusDays(n)", n)
item = lambda pg, i: pg.locator(f'#ibx [data-ibxid="{i}"]')
act = lambda pg, i, a: pg.locator(f'#ibx [data-ibxid="{i}"] [data-ibxa="{a}"]')
is_open = lambda pg: pg.evaluate("!!document.getElementById('ibx')&&!document.getElementById('ibx').hidden")
def open_side(pg): pg.click("#side [data-ibx]")
def undo(pg): pg.click("#toast .toast-undo"); pg.wait_for_timeout(150)

def window(pg):
    pg.tab("today")
    pg.set_viewport_size({"width": 1100, "height": 860}); pg.wait_for_timeout(100); pg.set_viewport_size({"width": 1280, "height": 860}); pg.wait_for_timeout(100)
    ok(pg.errs == [], "a screen resized before the inbox was ever opened breaks nothing %s" % pg.errs[:1])
    ok(pg.locator("#side [data-ibx]").is_visible(), "«الإنبوكس» is in the side list")
    ok(pg.evaluate("document.querySelector('#side [data-nav=\"clients\"],#side [data-nav=\"proj\"],#side [data-nav=\"team\"]').nextElementSibling===document.querySelector('#side [data-ibx]')"), "…right under «العمل»")
    ok(pg.locator("#side [data-ibx] .nc").count() == 0, "no number while nothing needs me")
    put(pg, "a1"); put(pg, "w1", sentOn="@today"); put(pg, "me", client="", stage="", planDate="@today", sentOn=""); pg.tab("today")
    ok(until(pg, "document.querySelector('#side [data-ibx] .nc')?.textContent==='1'"), "the number is what needs an answer today")
    ok(not is_open(pg), "it does not open by itself")
    open_side(pg)
    ok(is_open(pg) and pg.evaluate("document.activeElement.closest('#ibx')!==null"), "it opens and takes the focus")
    b = pg.evaluate("()=>{const r=document.getElementById('ibx').getBoundingClientRect(),a=document.querySelector('#side [data-ibx]').getBoundingClientRect();return {w:r.width,h:r.height,gap:a.left-r.right,vh:innerHeight,x:r.x}}")
    ok(b["w"] == 340 and b["h"] < b["vh"] - 100 and 0 <= b["gap"] <= 24 and b["x"] >= 0, "340px, beside the item, not the height of the screen: %s" % b)
    ok(item(pg, "a1").locator("[data-ibxa]").count() == 3 and item(pg, "w1").locator("[data-ibxa]").count() == 0 and item(pg, "me").count() == 0, "what needs me has three answers, what waits has none")
    t = pg.inner_text("#ibx"); ok(t.index("يحتاج منك") < t.index("مهمة a1") < t.index("في انتظار العميل") < t.index("مهمة w1") and "غداً" in item(pg, "w1").inner_text(), "what needs me first; what waits says when I will be asked")
    css = pg.evaluate("()=>{const c=getComputedStyle(document.querySelector('#ibx [data-ibxa=done]'));return [c.backgroundColor,getComputedStyle(document.querySelector('#side .side-add')).backgroundColor,parseFloat(c.borderTopWidth)]}")
    ok(css[0] != css[1] and css[2] >= 1, "«وافق» has a border and a light ground, it is not the filled button: %s" % css)
    for _ in range(8): pg.keyboard.press("Tab")
    ok(pg.evaluate("document.activeElement.closest('#ibx')!==null"), "Tab stays inside")
    pg.keyboard.press("Escape")
    ok(not is_open(pg) and pg.evaluate("document.activeElement.matches('#side [data-ibx]')"), "Escape closes it and the focus goes back to the item")
    open_side(pg); pg.mouse.click(400, 600)
    ok(until(pg, "document.getElementById('ibx').hidden"), "a press outside closes it")
    open_side(pg); open_side(pg); ok(not is_open(pg), "a second press on the item closes it")
    ok("#ibx" in pg.evaluate("OVS"), "the phone's Back closes it")

def double_tap(pg):
    for i in ("g1", "g2"): put(pg, i)
    pg.tab("today"); open_side(pg); pg.wait_for_timeout(500); n = pg.evaluate("ibxList().due.length"); r = act(pg, pg.evaluate("ibxList().due[0].id"), "done").bounding_box(); pg.mouse.dblclick(r["x"] + r["width"] / 2, r["y"] + r["height"] / 2); pg.wait_for_timeout(900)
    ok(n >= 2 and pg.evaluate("ibxList().due.length") == n - 1, "a double tap answers for one task only: %s %s" % (n, pg.evaluate("ibxList().due.length")))
    pg.evaluate("()=>{ibxClose()}"); pg.evaluate("async()=>{for(const i of ['g1','g2'])await db.collection('tasks').doc(i).delete()}")

def answers(pg):
    for i in ("b1", "b2", "b3"): put(pg, i)
    pg.tab("today"); open_side(pg)
    act(pg, "b1", "later").click(); ok(until(pg, "tasks.find(t=>t.id==='b1').askOn===plusDays(2)"), "«ليس بعد» asks again in two days")
    ok("بعد يومين" in item(pg, "b1").inner_text() and get(pg, "b1")["stage"] == "review" and is_open(pg), "it moves down to waiting, and the window stays")
    undo(pg); ok(until(pg, "!tasks.find(t=>t.id==='b1').askOn"), "…and «رجوع» asks now again")
    ok(is_open(pg), "pressing «رجوع» does not close the window")
    act(pg, "b2", "edits").click(); ok(until(pg, "tasks.find(t=>t.id==='b2').stage==='edits'"), "«تعديلات»")
    t = get(pg, "b2"); ok(t["planDate"] == T(pg) and pg.evaluate("inToday(tasks.find(t=>t.id==='b2'))") and item(pg, "b2").count() == 0, "back to today, out of the inbox")
    act(pg, "b3", "done").click(); ok(until(pg, "tasks.find(t=>t.id==='b3').status==='done'"), "«وافق»")
    ok(get(pg, "b3").get("deliveredOn") == T(pg) and item(pg, "b3").count() == 0, "delivered and done")
    ok(pg.evaluate("document.activeElement.closest('#ibx')!==null"), "the focus stays in the window after a row leaves")
    pg.keyboard.press("Escape")
    # sent again after edits: the old «not yet» does not count
    pg.evaluate("async()=>{await write('b1',{askOn:plusDays(9)});await stSet('b1','edits');await stSet('b1','review')}")
    ok(until(pg, "!tasks.find(t=>t.id==='b1').askOn&&ibxNext(tasks.find(t=>t.id==='b1'))===plusDays(1)"), "sent again: asked tomorrow")

def choosing(pg):
    put(pg, "c1", stage="", planDate="@today", sentOn=""); pg.tab("today")
    pg.evaluate("async()=>{await stSet('c1','review')}")
    ok(not is_open(pg) and get(pg, "c1")["sentOn"] == T(pg), "choosing «مراجعة» does not open the inbox")
    pg.tab("today")
    pg.evaluate("async()=>{await db.collection('tasks').doc('c1').update({sentOn:''})}")
    ok(until(pg, "ibxNext(tasks.find(t=>t.id==='c1'))===today()"), "a task in review with no day sent is asked about today")

def hidden_list(pg):
    put(pg, "h1"); pg.tab("today")
    ok(pg.locator("#ibx-top").is_hidden(), "with the side list open there is no second button")
    pg.click("[data-sidewide]"); ok(until(pg, "!document.getElementById('ibx-top').hidden"), "with the list closed it is in the header")
    pg.click("#ibx-top"); b = pg.evaluate("()=>{const r=document.getElementById('ibx').getBoundingClientRect();return [r.x,r.right,r.y,innerWidth]}")
    ok(b[0] >= 0 and b[1] <= b[3] and b[2] > 0, "…and the window opens on the screen: %s" % b)
    pg.keyboard.press("Escape"); ok(pg.evaluate("document.activeElement.id") == "ibx-top", "the focus goes back to it")
    pg.click("[data-sidewide]")

def phone(pg):
    pg.tab("today")
    ok(pg.locator("#ibx-top").is_hidden(), "on a phone there is no button while nothing is with a client")
    put(pg, "p1", title="عنوان طويل جداً " * 6); put(pg, "p2", sentOn="@today"); pg.tab("today")
    ok(until(pg, "!document.getElementById('ibx-top').hidden"), "on a phone it is in the header")
    s = pg.evaluate("()=>{const r=document.getElementById('ibx-top').getBoundingClientRect();return [r.width,r.height]}")
    ok(min(s) >= 44, "a finger's size: %s" % s)
    ok("1" in pg.inner_text("#ibx-top"), "with the number")
    tops = pg.evaluate("[...document.querySelectorAll('header button')].filter(b=>b.getClientRects().length&&!b.closest('.h-sub,#counts')).map(b=>Math.round(b.getBoundingClientRect().top+b.getBoundingClientRect().height/2))")
    ok(max(tops) - min(tops) <= 6, "the header's buttons stay on one line: %s" % tops)
    pg.tap("#ibx-top")
    r = pg.evaluate("()=>{const r=document.getElementById('ibx').getBoundingClientRect();return [r.x,r.right,r.bottom,innerWidth,innerHeight,document.documentElement.scrollWidth]}")
    ok(r[0] >= 0 and r[1] <= r[3] and r[2] <= r[4] and r[5] <= r[3], "the window is inside the screen, no sideways scroll: %s" % r)
    h = pg.evaluate("[...document.querySelectorAll('#ibx button')].map(b=>b.getBoundingClientRect().height)")
    ok(min(h) >= 44, "every button in it is 44px: %s" % h)
    pg.tap("#ibx [data-ibxclose]"); ok(not is_open(pg), "it has a close button")

def review_fixes(pg):
    # found by the full review
    put(pg, "f1"); pg.tab("today")
    pg.evaluate("document.body.insertAdjacentHTML('beforeend','<input id=probe style=\"position:fixed;left:20px;bottom:20px;z-index:50\">')")
    open_side(pg); pg.click("#probe")
    ok(not is_open(pg) and pg.evaluate("document.activeElement.id") == "probe", "a press outside closes it, and the focus stays in what was pressed")
    pg.evaluate("document.getElementById('probe').remove()")
    pg.tab("all"); open_side(pg); act(pg, "f1", "edits").click(); until(pg, "tasks.find(t=>t.id==='f1').stage==='edits'"); pg.wait_for_timeout(150)
    ok(pg.evaluate("!!document.activeElement.closest('#ibx')"), "the focus stays in the window when the task's word is on the page")
    pg.keyboard.press("Escape")
    pg.evaluate("async()=>{for(const t of tasks.filter(x=>x.stage==='review'))await db.collection('tasks').doc(t.id).delete()}")
    put(pg, "f2"); pg.tab("today"); open_side(pg); pg.keyboard.press("Control+k")
    ok(until(pg, "!document.querySelector('#search-ov').hidden"), "search opens over it")
    pg.keyboard.press("Tab"); ok(pg.evaluate("!document.activeElement.closest('#ibx')"), "…and Tab is the search's")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(100); pg.evaluate("ibxClose()")
    pg.click("[data-sidewide]"); pg.click("#ibx-top")
    was = pg.evaluate("document.getElementById('ibx').getBoundingClientRect().y")
    act(pg, "f2", "done").click(); until(pg, "tasks.find(t=>t.id==='f2').status==='done'"); pg.wait_for_timeout(150)
    now = pg.evaluate("document.getElementById('ibx').getBoundingClientRect().y")
    ok(abs(now - was) < 2 and pg.locator("#ibx-top").is_visible(), "the last one answered from the header: the window stays put %s %s" % (was, now))
    pg.keyboard.press("Escape"); ok(pg.locator("#ibx-top").is_hidden(), "…and the button goes when it closes")
    pg.click("[data-sidewide]")
    # the task window beside the list (a wide screen) is not a window over the inbox
    put(pg, "f3"); put(pg, "f4", stage="", planDate="@today"); pg.tab("today"); pg.set_viewport_size({"width": 1440, "height": 860}); pg.wait_for_timeout(150)
    pg.evaluate("openEditor(tasks.find(t=>t.id==='f4'))"); pg.wait_for_timeout(150)
    if pg.evaluate("document.body.classList.contains('dock-on')&&!document.getElementById('overlay').hidden"):
        open_side(pg); pg.keyboard.press("Escape"); ok(not is_open(pg), "with a task open beside the list, Escape still closes the inbox")
    else: ok(False, "the task did not open beside the list")
    pg.evaluate("closeEditor()"); pg.set_viewport_size({"width": 1280, "height": 860})

def import_check(pg):
    ok(pg.evaluate("BT_ROW.tasks({askOn:'2026-01-02'})&&!BT_ROW.tasks({askOn:'<b>'})"), "a downloaded file keeps the next ask day, and refuses a strange one")
    ok(pg.evaluate("BT_ROW.config({shared:{x:'2026-01-02',y:null}},'inbox')&&!BT_ROW.config({shared:{x:'<b>'}},'inbox')&&BT_ROW.config({name:'x'},'app')"), "…and the shared ones")

def shared(p):
    w = World(p); c = w.client("عميل مشترك"); me = {m["name"]: m["id"] for m in w.db.rpc(w.nour, "project_state", p_project=w.sp)["members"]}
    def add(title, who=("نور",), stage="draft"):
        i = new(); w.db.rpc(w.nour, "project_item_save", p_project=c, p_id=i, p_kind="video", p_title=title, p_assignees=[me[x] for x in who], p_due=None)
        if stage != "todo": w.db.rpc(w.tarek if who == ["طارق"] else w.nour, "project_item_stage", p_project=c, p_id=i, p_from="todo", p_to=stage)
        return i
    v1, v2, v3 = add("مسودة أولى"), add("مسودة ثانية"), add("مسودة ثالثة")
    other = add("مسودة شريكي", ["طارق"]); todo = add("لم يبدأ بعد", stage="todo")
    stored = lambda i: {x["id"]: x for x in w.db.rpc(w.nour, "project_state", p_project=c)["items"]}[i]
    cfg = lambda: (w.sb.rows_of(w.nour, "config").get("inbox") or {}).get("shared") or {}
    w.sb.put(w.nour, "config", "app", {"welcomed": True, "introDone": True, "seenRelease": LAST})
    pg = w.tab(w.browser(site=BETA, html=BETA_HTML, w=1280, h=860)); pg.fill("#bt-email", mail("nour")); pg.fill("#bt-pw", PW); pg.click("#bt-go")
    ok(until(pg, "typeof loaded!=='undefined'&&loaded&&!document.querySelector('#bt-login')"), "signed in")
    ok(wait_db(pg, lambda: set(cfg()) >= {v1, v2, v3}), "my drafts are remembered without opening the shared clients: %s" % cfg())
    ok(other not in cfg() and todo not in cfg(), "not my partner's, and not what is not a draft")
    pg.click("#side [data-ibx]")
    ok(until(pg, "document.querySelector('#ibx').innerText.includes('مسودة أولى')"), "my draft is in the inbox")
    ok("مسودة شريكي" not in pg.inner_text("#ibx") and item(pg, v1).locator("[data-ibxa]").count() == 0 and "عميل مشترك" in item(pg, v1).inner_text(), "waiting at first, with its client")
    pg.evaluate("ids=>db.collection('config').doc('inbox').patch({shared:Object.fromEntries(ids.map(i=>[i,today()]))},{shared:'map'},{shared:{}})", [v1, v2, v3])
    ok(until(pg, "document.querySelectorAll('#ibx [data-ibxa=done]').length===3") and until(pg, "document.querySelector('#side [data-ibx] .nc')?.textContent==='3'"), "a day later they need me")
    act(pg, v1, "later").click(); ok(wait_db(pg, lambda: cfg().get(v1) == T(pg, 2)), "«ليس بعد»: two days")
    act(pg, v2, "edits").click(); ok(wait_db(pg, lambda: stored(v2)["stage"] == "changes"), "«تعديلات» changes the stage in the shared space")
    ok(until(pg, "!document.querySelector('#ibx [data-ibxid=\"%s\"]')" % v2), "…and it leaves the inbox")
    act(pg, v3, "done").click(); ok(wait_db(pg, lambda: stored(v3)["stage"] == "delivered" and stored(v3)["done_on"]), "«وافق» delivers it")
    ok(until(pg, "!!document.querySelector('#toast .toast-undo')"), "with a way back"); undo(pg)
    ok(wait_db(pg, lambda: stored(v3)["stage"] == "draft" and not stored(v3)["done_on"]), "…which makes it a draft again")
    ok(wait_db(pg, lambda: cfg().get(v3) == T(pg)) and until(pg, "!!document.querySelector('#ibx [data-ibxid=\"%s\"] [data-ibxa]')" % v3), "…and it needs me again, today: %s" % cfg().get(v3))
    # the change is saved but the list cannot be read after it: still «saved»
    pg.evaluate("()=>{toastUndo=null;document.querySelector('#toast').hidden=true}"); w.sb.fail["project_state"] = 500
    act(pg, v3, "edits").click(); ok(wait_db(pg, lambda: stored(v3)["stage"] == "changes") and until(pg, "document.getElementById('toast').innerText.includes('تعديلات')"), "saved, and said so: %s" % pg.inner_text("#toast"))
    w.end("shared inbox")

for build in ("stage_full.html", SB_BUILD):
    print("==", build)
    with page(1280, 860, build=build) as pg:
        window(pg); double_tap(pg); answers(pg); choosing(pg); hidden_list(pg); review_fixes(pg)
        if build == SB_BUILD: import_check(pg)
from playwright.sync_api import Browser
_new = Browser.new_context
Browser.new_context = lambda self, **k: _new(self, **{**k, "has_touch": True, "is_mobile": True})
with page(390, 844) as pg: phone(pg)
Browser.new_context = _new
with sync_playwright() as p: shared(p)
fails.extend(shared_world.fails)
done()
