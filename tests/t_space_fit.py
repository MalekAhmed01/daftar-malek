# The shared-space page on a phone and a laptop, light and dark, with very long names: nothing overflows, every control is 44px, axe is clean.
import os
from playwright.sync_api import sync_playwright
from space_mock import Pair, SITE, btn, day, row
S = os.path.dirname(os.path.abspath(__file__)); SHOTS = os.environ.get("SHOTS_DIR"); fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
def shot(pg, name):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); pg.screenshot(path=f"{SHOTS}/{name}.png", full_page=True)
HTML = open("../build/space_full.html", encoding="utf8").read()

with sync_playwright() as p:
    chrome = p.chromium.launch(); w = Pair(chrome, HTML)
    c = w.client("أكاديمية سطور"); d = w.deal(c, count=5, p_price=100, p_currency="USD", p_terms="تعديلين على كل فيديو", p_link="https://example.com/contract"); w.db.rpc(w.tarek, "space_deal_approve", p_space=w.sp, p_id=d, p_version=1)
    w.move(w.video(c, "فيديو اتسلم"), "todo", "delivered"); v = w.video(c, "الفيديو التعريفي", due=day(1)); w.move(v, "todo", "changes"); w.video(c, "إعلان الكورس", [w.him], w.tarek, day(-1)); w.video(c, "نراجع الصفحة", [w.me, w.him], due=day(2))
    x = w.client(("عميل اسمه طويل جدًا " * 5).strip()); w.video(x, "VeryLongLatinTitleWithoutAnySpaces" * 5, [w.him], w.tarek); w.video(x, ("فيديو بعنوان طويل " * 10).strip()); w.client("كافيه ركن"); ids = [c, None, x]
    w.db.rpc(w.nour, "space_invite_email", p_space=w.sp, p_email="a-very-long-address-that-does-not-break@a-very-long-domain-name.example.invalid"); a, b = w.open(), w.open("tarek")
    axe = open(f"{S}/npmm/node_modules/axe-core/axe.min.js", encoding="utf8").read()
    for wd, scheme in [(400, "light"), (400, "dark"), (320, "light"), (1280, "light"), (1280, "dark")]:
        for pg, who in ((a, "owner"), (b, "partner")):
            pg.set_viewport_size({"width": wd, "height": 860}); pg.emulate_media(color_scheme=scheme)
            for name, h in [("space", "#/"), ("mine", "#/mine"), ("client", "#/c/" + ids[0]), ("long", "#/c/" + ids[2])]:
                pg.goto(SITE + h); pg.wait_for_selector("#top" if h[2:3] != "c" else "#deal")
                if name == "space" and pg.locator("#panel").count() == 0: btn(pg, "الأعضاء واللينك").click()
                if name == "client" and who == "owner": row(pg, "الفيديو التعريفي").locator(".ttl").click()
                over = pg.evaluate("document.documentElement.scrollWidth-innerWidth"); small = pg.evaluate("[...document.querySelectorAll('#app button,#app input,#app select,#app .link,#app .tabs a')].filter(e=>e.getBoundingClientRect().height<44).map(e=>e.outerHTML.slice(0,80))")
                if wd in (400, 1280):
                    pg.evaluate(axe); bad = pg.evaluate("async()=>(await axe.run(document,{runOnly:['wcag2a','wcag2aa','wcag21aa','best-practice']})).violations.map(v=>v.id+': '+v.nodes[0].html.slice(0,140))")
                    ok(not bad, f"{name} for the {who} at {wd}px {scheme}: accessibility (axe) {bad}")
                ok(over <= 0 and not small, f"{name} for the {who} at {wd}px {scheme}: fits, and every control is 44px {over} {small}")
                if wd in (400, 1280): shot(pg, f"{name}-{who}-{wd}-{scheme}")
    ok(a.errs == [] and b.errs == [], "no script errors"); chrome.close(); w.db.close()
print(len(fails), "failures")
