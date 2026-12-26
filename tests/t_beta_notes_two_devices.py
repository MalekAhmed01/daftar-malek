# 26 Dec: the case as it was reported, on two real pages of one account: both have the note open, one adds at the end, the other at the start.
from beta_harness import *

OLD = "سطر أول\nسطر ثان\nسطر ثالث"
A = user("sara@example.com", "pass-a-123")
sb.put(A, "notes", "k1", {"title": "مشترك", "text": OLD, "area": "", "by": "malek", "resolved": False, "createdAt": 1})


def start(ctx):
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); pg.evaluate("goView('notes')"); until(pg, lambda: pg.evaluate("notes.length") == 1)
    pg.evaluate("kOpen('k1')"); until(pg, lambda: pg.locator("#km-text").count() == 1); return pg


def typed(pg, at, t):
    pg.evaluate("n=>{const b=document.getElementById('km-text');b.focus();b.setSelectionRange(n,n)}", at); pg.keyboard.type(t); pg.evaluate("kSave()")
    until(pg, lambda: pg.evaluate("!db.busy()"))


text = lambda: sb.rows_of(A, "notes")["k1"]["text"]
box = lambda pg: pg.input_value("#km-text")
with sync_playwright() as p:
    b, ctx = context(p, 1280, 900); one, two = start(ctx), start(device(b, 1280, 900))
    typed(one, len(OLD), " من الأول"); typed(two, 0, "من الثاني ")
    both = "من الثاني " + OLD + " من الأول"
    ok(text() == both, f"the words of both devices are stored: {text()!r}")
    ok(until(two, lambda: box(two) == both), f"the second shows them: {box(two)!r}")
    one.evaluate("db.poll()"); ok(until(one, lambda: box(one) == both), f"and the first, with the note still open: {box(one)!r}")
    typed(one, len(box(one)), "!"); ok(text() == both + "!", f"what is typed next is added once: {text()!r}")
    ok(one.errs == [] and two.errs == [], f"no script errors {one.errs} {two.errs}"); b.close()
done()
