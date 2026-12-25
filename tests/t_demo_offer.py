# 25 Dec 2026 (#45): what someone wrote in the retired trial page (/demo/) is still in their browser under demo:db:*. After signing in,
# the notebook offers to add it to the account: only what they wrote, not the examples, and never over a row that is already there.
from beta_harness import *
A = user("sara@example.com", "pass-a-123")
XSS = '<img src=x onerror="window.__xss=1">'
OWN = {"tasks": {"t1": T("مثال كان في النسخة التجريبية"), "k3x9ab": T("تاسك كتبته بنفسي"), "k3x9ac": T("تاسك تاني"), "bad": T("شكل غلط", pri=XSS)}, "notes": {"n1": {"text": "مثال"}, "nn77": {"text": "نوت كتبتها"}},
       "config": {"app": {"name": "اسم من التجربة"}}, "files": {"f9": {"path": "x"}}}
def seed(ctx, data): ctx.add_init_script("if(!localStorage.getItem('demo:seeded')){localStorage.setItem('demo:seeded','1');for(const [c,d] of Object.entries(%s))localStorage.setItem('demo:db:'+c,JSON.stringify(d))}" % json.dumps(data))
card = lambda pg: pg.locator("#bt-demo")
def yes(ctx):
    sb.put(A, "tasks", "k3x9ac", T("النسخة اللي في الحساب"))
    seed(ctx, OWN); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123")
    card(pg).wait_for(timeout=5000)
    ok("sara@example.com" in card(pg).inner_text() and "4" in card(pg).inner_text(), "it says which account and how many: " + card(pg).inner_text())
    pg.click('[data-bt="demo-yes"]'); pg.wait_for_timeout(1500); got = sb.rows_of(A, "tasks")
    ok("k3x9ab" in got and "nn77" in sb.rows_of(A, "notes"), "what they wrote is in the account")
    ok("t1" not in got and "n1" not in sb.rows_of(A, "notes"), "the examples are not")
    ok(got["k3x9ac"]["title"] == "النسخة اللي في الحساب", "a row that was in the account is as it was")
    ok("bad" not in got and pg.evaluate("!window.__xss"), "a row with a wrong shape is left out")
    ok(sb.rows_of(A, "config")["app"]["name"] == "دفتر تجربة" and not sb.rows_of(A, "files"), "the notebook's name and the file rows are not touched")
    ok("1" in card(pg).inner_text(), "and it says one was left out: " + card(pg).inner_text())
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
def nothing(ctx):
    seed(ctx, {"tasks": {"t1": T("مثال"), "x3": T("مثال")}, "notes": {"n2": {"text": "مثال"}}}); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); pg.wait_for_timeout(1000)
    ok(card(pg).count() == 0, "with only the examples there is no question")
with sync_playwright() as p:
    for f in (yes, no, fails_then_works, nothing):
        sb.offline = False; b, ctx = context(p)
        try: f(ctx)
        except Exception as e: ok(False, "%s: crashed: %s" % (f.__name__, str(e).splitlines()[0][:200]))
        b.close()
done()
