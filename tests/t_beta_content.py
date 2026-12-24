# The content section in an account (Supabase): the same rules as t_content_safety.py, on the other store. All data is invented.
from beta_harness import *

V = lambda t, o=0: {"title": t, "status": "idea", "order": o, "f": {}, "createdAt": 1}
L = lambda i, x: {"id": i, "t": "p", "x": x}


def lines(uid, v):
    return [b["x"] for b in sb.rows_of(uid, "videoscripts").get(v, {}).get("blocks", [])]


def idle(pg):
    pg.wait_for_function("!db.busy()&&!ctSaveST&&!ctSaveVT", timeout=15000)


def open_(pg, v):
    pg.evaluate("goView('content')")
    pg.wait_for_selector(f"[data-vid={v}]")
    pg.evaluate(f"ctOpen('{v}')")
    pg.wait_for_selector("#ct-blocks [data-ctbk]")


with sync_playwright() as p:
    uid = user("content@example.com", "pw-test-1")
    for i, v in enumerate("abc"):
        sb.put(uid, "videos", v, V(f"video {v}", i * 100))
        sb.put(uid, "videoscripts", v, {"blocks": [L(v + "1", "one"), L(v + "2", "two")], "at": 1})
    b, ctx = context(p, 1440, 900)
    pg = open_page(ctx)
    login(pg, "content@example.com", "pw-test-1")

    # the scripts did not load: «إعادة المحاولة» asks again now, not in 15 seconds
    sb.hold = lambda m, path, q: "videoscripts" in q
    pg.evaluate("goView('content')")
    pg.wait_for_selector("[data-vid=a]")
    pg.evaluate("ctOpen('a')")
    pg.wait_for_function("db.files.videoscripts")
    pg.evaluate("db.fail('videoscripts',new Error('http 500'))")
    pg.wait_for_selector("[data-ctretry]")
    ok(pg.locator("#ct-blocks").count() == 0, "a script that did not load has no editor")
    sb.hold = None
    pg.click("[data-ctretry]")
    try:
        pg.wait_for_selector("#ct-blocks [data-ctbk]", timeout=6000)
        ok(True, "the retry button loads it")
    except Exception:
        ok(False, "the retry button loads it")
        pg.wait_for_selector("#ct-blocks [data-ctbk]", timeout=20000)

    # title and field saved together, then the title again: the last title is stored
    pg.evaluate("(()=>{ctVDraft.title='first';ctVDraft.f.lesson='L';ctSaveVideo(true)})()")
    pg.wait_for_timeout(20)
    pg.evaluate("(()=>{ctVDraft.title='last';ctSaveVideo(true)})()")
    idle(pg)
    a = sb.rows_of(uid, "videos")["a"]
    ok(a["title"] == "last" and a["f"].get("lesson") == "L", f"the last title wins: {a}")

    # another device removed the line being typed in, and added one above
    sb.put(uid, "videoscripts", "a", {"blocks": [L("p1", "phone"), L("a1", "one")], "at": 2})
    pg.evaluate("ctFocusAt('a2',null)")
    pg.keyboard.type(" typed")
    pg.wait_for_timeout(700)
    idle(pg)
    ok(lines(uid, "a") == ["phone", "one", "two typed"], f"typed words stay, in their place: {lines(uid, 'a')}")

    # the video was deleted on another device: an edit does not make a nearly empty script again
    open_(pg, "b")
    sb.drop(uid, "videos", "b")
    sb.drop(uid, "videoscripts", "b")
    pg.evaluate("ctFocusAt('b1',null)")
    pg.keyboard.type("!")
    pg.wait_for_timeout(700)
    idle(pg)
    ok("b" not in sb.rows_of(uid, "videoscripts"), f"no leftover script: {sb.rows_of(uid, 'videoscripts').get('b')}")

    # no network: the open card says the words are only here; back online it says saved
    open_(pg, "c")
    sb.offline = True
    pg.evaluate("ctFocusAt('c1',null)")
    pg.keyboard.type("!")
    try:
        pg.wait_for_function("/على هذا الجهاز/.test(document.querySelector('#ct-saved').textContent)", timeout=9000)
        ok(True, "offline is not «saved»")
    except Exception:
        ok(False, f"offline is not «saved»: {pg.inner_text('#ct-saved')}")
    sb.offline = False
    pg.evaluate("db.flushAll()")
    idle(pg)
    ok("اتحفظ" in pg.inner_text("#ct-saved") and lines(uid, "c")[0] == "one!", f"sent and saved: {pg.inner_text('#ct-saved')}")
    ok(pg.errs == [], f"no script errors {pg.errs}")
    b.close()

done()
