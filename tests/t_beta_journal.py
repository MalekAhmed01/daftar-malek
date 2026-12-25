# The journal in an account (Supabase) when its first read fails or this browser has an old offline copy: as t_journal_file.py, part 1.
import datetime
from beta_harness import *

T, Y = TODAY, (testclock.today() - datetime.timedelta(days=1)).isoformat()
OLD = "سطر أول\nسطر ثانٍ"
J = {T: {"d": T, "text": OLD, "at": 1000}, Y: {"d": Y, "text": "يوم سابق", "at": 900}}

with sync_playwright() as p:
    for n, (name, copy) in enumerate([("no offline copy", None), ("an old copy without the day", {Y: J[Y]})]):
        mail = f"journal{n}@example.com"
        uid = user(mail, "pw-test-1")
        for d in J:
            sb.put(uid, "journal", d, J[d])
        b, ctx = context(p, 1280, 900)
        pg = open_page(ctx)
        login(pg, mail, "pw-test-1")
        pg.evaluate("c=>{const x=JSON.parse(localStorage[db.ck]);if(c)x.journal={docs:c};else delete x.journal;localStorage[db.ck]=JSON.stringify(x)}", copy)
        sb.hold = lambda m, path, q: "eq.journal" in q
        pg.reload()
        pg.wait_for_function("typeof db!=='undefined'&&db&&db.files.journal")
        pg.evaluate("db.fail('journal',new Error('http 500'))")
        pg.evaluate("goView('journal')")
        pg.click("#j-text")
        ok(pg.input_value("#j-text") == "", f"{name}: the day looks empty")
        pg.keyboard.type("كلام جديد")
        pg.wait_for_function("(db.pending.journal||[]).length>0")
        sb.hold = None
        sb.release()
        pg.evaluate("db.load('journal')")
        pg.wait_for_function("db.files.journal.fresh&&!db.busy()", timeout=20000)
        got = {k: v["text"] for k, v in sb.rows_of(uid, "journal").items()}
        ok(got == {T: OLD + "\nكلام جديد", Y: "يوم سابق"}, f"{name}: nothing stored is lost: {got}")
        ok(pg.input_value("#j-text") == got[T], f"{name}: and the page shows it")
        ok(pg.errs == [], f"{name}: no script errors {pg.errs}")
        b.close()

done()
