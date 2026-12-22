# Inviting to the shared space by email: the owner writes an address, and the person finds the invite in the page when they sign in.
import os
from playwright.sync_api import sync_playwright
from space_mock import Pair, SITE, btn, gone, new, person, sees, toast, until, val
S = os.path.dirname(os.path.abspath(__file__)); SHOTS = os.environ.get("SHOTS_DIR"); fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
HTML = open("../build/space_full.html", encoding="utf8").read(); XSS = '<img src=x onerror="window.pwned=1">'

with sync_playwright() as p:
    chrome = p.chromium.launch(); w = Pair(chrome, HTML); sb, db = w.sb, w.db
    sb.add_user("lina@example.invalid", "synthetic-pass-1"); own = new(); db.rpc(w.sara, "space_create", p_id=own, p_name="مساحة سارة", p_my_name="سارة")
    def signed(who, **k): pg = person(chrome, sb, HTML, **k); pg.goto(SITE); pg.wait_for_selector("[name=email]"); w.login(pg, who); pg.wait_for_selector("h1:not(:text('مساحة مشتركة'))"); return pg
    def back(pg): pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")   # the person looks at the page again
    def shot(pg, n):
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); pg.screenshot(path=f"{SHOTS}/{n}.png", full_page=True)
    axe = open(f"{S}/npmm/node_modules/axe-core/axe.min.js", encoding="utf8").read()
    def fits(pg, name):
        for wd in (400, 1280):
            for scheme in ("light", "dark"):
                pg.set_viewport_size({"width": wd, "height": 860}); pg.emulate_media(color_scheme=scheme); pg.evaluate(axe); bad = pg.evaluate("async()=>(await axe.run(document,{runOnly:['wcag2a','wcag2aa','wcag21aa','best-practice']})).violations.map(v=>v.id+': '+v.nodes[0].html.slice(0,140))")
                small = pg.evaluate("[...document.querySelectorAll('#app button,#app input,#app .link')].filter(e=>e.getBoundingClientRect().height<44).length"); ok(not bad and not small and pg.evaluate("document.documentElement.scrollWidth-innerWidth") <= 0, f"{name} at {wd}px {scheme}: fits, 44px, accessible {bad}"); shot(pg, f"{name}-{wd}-{scheme}")
    a = w.open(); btn(a, "الأعضاء واللينك").click(); mail = lambda t: (a.fill("#f-mail [name=email]", t), btn(a, "ادعيه").click())
    waits = lambda t: until(a, "t=>[...document.querySelectorAll('#panel .who')].some(e=>e.innerText.includes(t)&&e.innerText.includes('مستنيين رده'))", t)

    # ----- the owner
    ok("مفيش إيميل بيتبعت" in a.inner_text("#panel"), "it says that nothing is sent, before inviting")
    mail("lina@example.invalid"); ok(toast(a, "الدعوة اتسجلت") and waits("lina@example.invalid") and val(a, "#f-mail [name=email]") == "", "an address is invited and shown as waiting"); one = a.inner_text("#toast")
    mail("nobody-here@example.invalid"); ok(waits("nobody-here@example.invalid") and a.inner_text("#toast") == one, "an address without an account looks the same")
    mail("a@b"); ok(toast(a, "الإيميل ده مش مظبوط") and val(a, "#f-mail [name=email]") == "a@b", "a wrong address is refused and stays to be corrected"); mail("tarek@example.invalid"); ok(toast(a, "موجود في المساحة أصلًا"), "who is in already is not invited"); a.fill("#f-mail [name=email]", "")
    fits(a, "invite-panel"); b = w.open("tarek"); btn(b, "الأعضاء واللينك").click(); ok(b.locator("#f-mail").count() == 0 and "@example.invalid" not in b.inner_text("#panel").replace("tarek@example.invalid", ""), "a partner sees neither the form nor the addresses")

    # ----- a new person: the invite is the first thing they see
    l = signed("lina"); ok(sees(l, "نور بيدعوك لمساحة «شغل الفيديوهات»") and l.locator("#f-create").count() == 0 and "دفتر نور" in l.inner_text("#app"), "signing in shows the invite: who, to what, and what stays hidden"); fits(l, "invited-new")
    l.fill("[name=me]", "طارق"); btn(l, "قبول").click(); ok(sees(l, "الاسم ده موجود") and val(l, "[name=me]") == "طارق", "a name that is taken is refused, and stays")
    btn(l, "اعمل مساحة بتاعتك").click(); ok(l.locator("#f-create").count() == 1, "they can make a space of their own instead"); l.reload(); l.wait_for_selector("[name=me]")
    l.fill("[name=me]", "لينا"); btn(l, "قبول").click(); ok(sees(l, "لسه مفيش عملاء") and "شغل الفيديوهات" in l.inner_text("h1"), "«قبول» opens the space"); ok(until(a, "document.getElementById('panel').innerText.includes('لينا')&&!document.getElementById('panel').innerText.includes('lina@')"), "the owner sees them arrive, and the invite goes")

    # ----- someone who already has a space of their own, with the page open
    s = signed("sara"); ok("بيدعوك" not in s.inner_text("#app"), "no invite, nothing about one"); db.admin(f"update public.spaces set name='مساحة {XSS}', rev=rev+1 where id='{w.sp}'"); mail("sara@example.invalid"); waits("sara@"); back(s)
    ok(sees(s, "بيدعوك لمساحة «مساحة <img") and s.locator("#app img").count() == 0 and s.evaluate("window.pwned") is None and val(s, "[name=me]") == "سارة", "it shows above their clients when they look at the page again, as text, with their name filled in"); fits(s, "invited-home")
    s.locator("form[data-form=answer]").get_by_role("button", name="لأ").click(); ok(toast(s, "اتلغت") and gone(s, "بيدعوك") and "مساحة سارة" in s.inner_text("h1"), "«لأ» takes it away and leaves them where they were"); ok(until(a, "!document.getElementById('panel').innerText.includes('sara@')"), "and it no longer waits at the owner")
    mail("sara@example.invalid"); waits("sara@"); back(s); sees(s, "بيدعوك"); a.locator(".who", has_text="sara@").get_by_role("button", name="الغيها").click(); btn(a, "أيوه، الغيها").click(); ok(toast(a, "اتلغت") and until(a, "!document.getElementById('panel').innerText.includes('sara@')"), "the owner cancels one, after a question")
    btn(s, "قبول").click(); ok(toast(s, "الدعوة دي مبقتش شغالة") and gone(s, "بيدعوك"), "answering a cancelled one says so, and it goes")
    mail("sara@example.invalid"); waits("sara@"); back(s); sees(s, "بيدعوك"); sb.fail["space_invite_answer"] = "lost"; btn(s, "قبول").click(); toast(s, "مش متأكدين"); back(s)
    ok(until(s, "document.querySelectorAll('[data-pick=space] option').length===2") and gone(s, "بيدعوك"), "a yes whose answer got lost: the card goes and the space is there to open, without a reload")
    sb.add_user("omar@example.invalid", "synthetic-pass-1"); mail("omar@example.invalid"); waits("omar@"); o = signed("omar"); o.fill("[name=me]", "عمر"); sb.fail["space_invite_answer"] = "lost"; btn(o, "قبول").click(); sees(o, "مش متأكدين"); back(o)
    ok(until(o, "(document.querySelector('h1')||{innerText:''}).innerText.includes('<img')"), "and for someone new, the space opens by itself")
    ok(all(pg.errs == [] for pg in (a, b, l, s, o)), "no script errors"); chrome.close(); sb.db.close()
print(len(fails), "failures")
