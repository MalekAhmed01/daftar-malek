# 25 Dec 2026 (#45): what someone wrote in the retired trial page (/demo/) is still in their browser under demo:db:*. After signing in,
# the notebook offers to add it to the account: only what they wrote, not the examples, and never over a row that is already there.
from beta_harness import *
A = user("sara@example.com", "pass-a-123")
XSS = '<img src=x onerror="window.__xss=1">'
N1 = "جرّب «✦ المساعد»: قوله «صحيت 10 الصبح وقدامي 8 ساعات رتّبلي اليوم»."
OWN = {"tasks": {"t1": T("تسليم فيديو الإعلان للعميل"), "k3x9ab": T("تاسك كتبته بنفسي"), "k3x9ac": T("تاسك تاني"), "bad": T("شكل غلط", pri=XSS)}, "notes": {"n1": {"text": N1}, "nn77": {"text": "نوت كتبتها"}},
       "config": {"app": {"name": "اسم من التجربة"}}, "files": {"f9": {"path": "x"}}}
def seed(ctx, data): ctx.add_init_script("if(!localStorage.getItem('demo:seeded')){localStorage.setItem('demo:seeded','1');for(const [c,d] of Object.entries(%s))localStorage.setItem('demo:db:'+c,JSON.stringify(d))}" % json.dumps(data))
card = lambda pg: pg.locator("#bt-demo")
def yes(ctx):
    sb.put(A, "tasks", "k3x9ac", T("النسخة اللي في الحساب"))
    seed(ctx, OWN); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123")
    card(pg).wait_for(timeout=5000)
    ok("sara@example.com" in card(pg).inner_text() and "4" in card(pg).inner_text() and "تاسك كتبته بنفسي" in card(pg).inner_text(), "it says which account and how many: " + card(pg).inner_text())
    pg.click('[data-bt="demo-yes"]'); pg.wait_for_timeout(1500); got = sb.rows_of(A, "tasks")
    ok("k3x9ab" in got and "nn77" in sb.rows_of(A, "notes"), "what they wrote is in the account")
    ok("t1" not in got and "n1" not in sb.rows_of(A, "notes"), "the examples are not")
    ok(got["k3x9ac"]["title"] == "النسخة اللي في الحساب", "a row that was in the account is as it was")
    ok("bad" not in got and pg.evaluate("!window.__xss"), "a row with a wrong shape is left out")
    ok(sb.rows_of(A, "config")["app"]["name"] == "دفتر تجربة" and not sb.rows_of(A, "files"), "the notebook's name and the file rows are not touched")
    said = card(pg).inner_text(); ok("أُضيف: 2" in said and "موجود في حسابك من قبل: 1" in said and "لم يُضف: 1" in said, "it says what was added, what was there and what was left out: " + said)
    ok(pg.evaluate("document.activeElement.dataset.bt") == "demo-close", "the keyboard is on «close»")
    pg.click('[data-bt="demo-close"]'); ok(card(pg).count() == 0, "the card closes")
    ok(pg.evaluate("localStorage.getItem('demo:db:tasks')!==null"), "the old copy stays in the browser")
    pg.reload(); loaded(pg); pg.wait_for_timeout(800); ok(card(pg).count() == 0, "it is not offered again"); ok(pg.errs == [], "no page errors: %s" % pg.errs)
def no(ctx):
    seed(ctx, {"tasks": {"zz1": T("ليا أنا")}}); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); card(pg).wait_for(timeout=5000)
    pg.click('[data-bt="demo-no"]'); pg.reload(); loaded(pg); pg.wait_for_timeout(800)
    ok(card(pg).count() == 0 and "zz1" not in sb.rows_of(A, "tasks"), "«no» adds nothing and does not ask again")
def fails_then_works(ctx):
    seed(ctx, {"tasks": {"zz2": T("ليا أنا")}}); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); card(pg).wait_for(timeout=5000)
    sb.offline = True; pg.click('[data-bt="demo-yes"]'); pg.wait_for_timeout(1500)
    ok(pg.locator('[data-bt="demo-yes"]').is_enabled() and "zz2" not in sb.rows_of(A, "tasks"), "with no network it can be tried again: " + card(pg).inner_text())
    sb.offline = False; pg.click('[data-bt="demo-yes"]'); pg.wait_for_timeout(1500); ok("zz2" in sb.rows_of(A, "tasks"), "and then it is added")
def changed(ctx):
    """an example they rewrote is theirs; a section they made and a parent that is not coming must not hide what is added"""
    seed(ctx, {"tasks": {"t4": T("مشروعي الحقيقي"), "s1": T("خطوة", parentId="t4"), "s2": T("خطوة يتيمة", parentId="x1"), "x1": T("فيديو يوتيوب: 5 أخطاء في المونتاج", notes="افتحه: الخطوات جوه التاسك، وأي تعديل بيتحفظ لوحده."),
        "a1": T("في قسم عملته", area="a7k2")}}); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); card(pg).wait_for(timeout=5000)
    ok(pg.evaluate("document.activeElement.dataset.bt") == "demo-yes", "the keyboard starts in the card")
    pg.click('[data-bt="demo-yes"]'); pg.wait_for_timeout(1500); got = sb.rows_of(A, "tasks")
    ok(got.get("t4", {}).get("title") == "مشروعي الحقيقي" and got["s1"].get("parentId") == "t4", "a rewritten example comes with its step")
    ok("x1" not in got and "parentId" not in got["s2"], "a step of an example that stays behind becomes a task by itself")
    ok(got["a1"]["area"] == "personal", "a task from a section the account does not have goes to one it has: " + got["a1"]["area"])
def later(ctx):
    seed(ctx, {"tasks": {"zz3": T("ليا أنا")}}); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); card(pg).wait_for(timeout=5000)
    pg.keyboard.press("Escape"); ok(card(pg).count() == 0, "Escape closes it"); pg.reload(); loaded(pg)
    card(pg).wait_for(timeout=5000); ok(True, "and it asks again next time")
def shared_browser(ctx):
    user("omar@example.com", "pass-b-456"); seed(ctx, {"tasks": {"zz4": T("ليا أنا")}}); pg = open_page(ctx); login(pg, "omar@example.com", "pass-b-456"); card(pg).wait_for(timeout=5000)
    pg.click('[data-bt="demo-no"]'); pg.click('[data-bt="account"]'); pg.click('[data-bt="logout"]'); pg.wait_for_selector("#bt-email"); login(pg, "sara@example.com", "pass-a-123")
    card(pg).wait_for(timeout=5000); ok(True, "someone else's «no» in the same browser does not answer for this account")
def new_account(ctx):
    sb.add_user("nour@example.com", "pass-n-123"); seed(ctx, {"tasks": {"zz5": T("ليا أنا")}}); pg = open_page(ctx); login(pg, "nour@example.com", "pass-n-123"); pg.wait_for_selector("#wl-form")
    ok(card(pg).count() == 0, "a new account sees the welcome first"); pg.click('#wl-form button[type=submit]'); pg.wait_for_timeout(700); ok(card(pg).count() == 0, "then the tour")
    pg.keyboard.press("Escape"); card(pg).wait_for(timeout=5000); ok(True, "then the question")
def old_edits(ctx):
    """edits that the GitHub notebook (now at /old/) did not send from this device"""
    ctx.add_init_script("localStorage.setItem('gh-cfg',JSON.stringify({repo:'Me/data',token:'x'}));localStorage.setItem('gh-pending',JSON.stringify({tasks:[{k:1,id:'q1',t:'set',d:{}}]}));localStorage.setItem('gh-patches:me/data',JSON.stringify({journal:[{k:2,id:'d',patch:{}}]}))")
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); c = pg.locator("#bt-old"); c.wait_for(timeout=5000)
    ok("2" in c.inner_text() and pg.get_attribute("#bt-old a", "href") == "old/", "it says how many and opens the old notebook: " + c.inner_text())
    pg.click('[data-bt="old-later"]'); ok(c.count() == 0 and pg.evaluate("localStorage.getItem('gh-pending')!==null"), "«later» closes it and the edits stay")
def nothing(ctx):
    seed(ctx, {"tasks": {"t1": T("تسليم فيديو الإعلان للعميل"), "x12": T("اتصل بالسباك")}, "notes": {"n1": {"text": N1}},
      "trash": {"x99": {"col": "tasks", "oid": "t2", "data": T("تعديلات فيديو اللاندينج")}}, "focus": {"f7": {"taskId": "t1", "title": "تسليم فيديو الإعلان للعميل", "min": 25, "date": TODAY}}}); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); pg.wait_for_timeout(1000)
    ok(card(pg).count() == 0, "with only the examples there is no question")
with sync_playwright() as p:
    for f in (yes, no, fails_then_works, changed, later, shared_browser, new_account, old_edits, nothing):
        sb.offline = False; b, ctx = context(p)
        try: f(ctx)
        except Exception as e: ok(False, "%s: crashed: %s" % (f.__name__, str(e).splitlines()[0][:200]))
        b.close()
done()
