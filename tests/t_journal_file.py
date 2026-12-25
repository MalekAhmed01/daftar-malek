# The journal when something was not read yet (25 Dec 2026): its data (failed read, old offline copy) or the day's Obsidian file.
# What is stored, and what is only in the file, must stay beside what is typed meanwhile.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until
from journal_kit import *

# 1. the journal did not load, or this browser has an old copy without the day: what is stored stays, with what is typed after it
for name, copy in [("no offline copy", None), ("an old copy without the day", {Y: J[Y]})]:
    with page(1280, 900) as pg:
        start(pg, copy, fail=True)
        ok(pg.input_value("#j-text") == "", f"{name}: the day looks empty")
        typ(pg, "كلام جديد")
        pg.wait_for_timeout(900)
        loads(pg)
        ok(stored(pg) == OLD + "\nكلام جديد" and stored(pg, Y) == "يوم سابق", f"{name}: nothing stored is lost: {stored(pg)!r}")
        ok(until(pg, "document.querySelector('#j-text').value.startsWith('سطر أول')"), f"{name}: and the page shows it")


# 2. the same with an Obsidian folder: the file is left alone until the journal has really loaded, then each line is there once
for name, copy in [("no offline copy", None), ("an old copy without the day", {Y: J[Y]})]:
    with page(1280, 900) as pg:
        start(pg, copy, fail=True)
        folder(pg)
        typ(pg, "كلام جديد")
        pg.wait_for_timeout(1000)
        ok(in_file(pg) == FILE, f"file, {name}: left as it is: {in_file(pg)!r}")
        loads(pg)
        until(pg, "/من الملف/.test((journal[today()]||{}).text)&&!jWait.size", 5000)
        saved(pg)
        ok(once(stored(pg), "كلام جديد") and in_file(pg) == stored(pg), f"file, {name}: each line once, in both places: {stored(pg)!r}")

# 3. something is typed before the folder is allowed (the browser asks in every visit), or while the file is being read
for name, kw in [("before the folder is allowed", {"allowed": False}), ("while the file is read", {"slow": 1500})]:
    with page(1280, 900) as pg:
        start(pg)
        folder(pg, **kw)
        typ(pg, "\nكلام جديد")
        pg.wait_for_timeout(1000)
        if "allowed" in kw:
            pg.evaluate("vaultAllow()")
        until(pg, "/من الملف/.test(document.querySelector('#j-text').value)", 5000)
        typ(pg, "!")
        saved(pg)
        ok(once(stored(pg).replace("!", ""), "كلام جديد"), f"{name}: the file's line and the typed one are both kept: {stored(pg)!r}")
        ok(stored(pg).count("!") == 1 and in_file(pg) == stored(pg), f"{name}: typing goes on, and the file has the same: {in_file(pg)!r}")

# 4. typed before allowing, then closed: the next visit still keeps the file's line. Allowing it from another page writes what waits
with page(1280, 900) as pg:
    start(pg)
    folder(pg, allowed=False)
    typ(pg, "\nكلام جديد")
    saved(pg)
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('journal')")
    until(pg, "db.files.journal.fresh&&/كلام/.test((document.querySelector('#j-text')||{}).value)", 9000)
    folder(pg, allowed=False)
    typ(pg, "!")
    saved(pg)
    pg.evaluate("goView('today');vaultAllow()")
    ok(until(pg, "!jWait.size", 5000), "allowed from another page: nothing waits any more")
    saved(pg)
    ok(once(stored(pg).replace("!", ""), "كلام جديد") and in_file(pg) == stored(pg), f"the next visit keeps the file's line: {stored(pg)!r}")

# 5. the file is edited in Obsidian while the page is open: a line added there is taken in, a line removed there goes, an emptied or unreadable file harms nothing
with page(1280, 900) as pg:
    start(pg)
    folder(pg)
    until(pg, "/من الملف/.test(document.querySelector('#j-text').value)", 5000)
    typ(pg, "+")
    saved(pg)
    ok(in_file(pg) == FILE + "+" == stored(pg), f"a line shown from the file and then changed is there once: {stored(pg)!r}")
    pg.evaluate(EDIT, [T, r"t.replace('سطر ثانٍ\n','').replace('\n\n<!--','\nسطر من هناك\n\n<!--')"])
    typ(pg, "!")
    saved(pg)
    ok(stored(pg).split("\n") == ["سطر أول", "من الملف+!", "سطر من هناك"], f"both edits are kept: {stored(pg)!r}")
    ok(in_file(pg) == stored(pg), f"in both places: {in_file(pg)!r}")
    pg.evaluate(EDIT, [T, "''"])
    typ(pg, "؟")
    saved(pg)
    ok("سطر أول" in stored(pg) and in_file(pg) == stored(pg), f"an emptied file does not empty the day: {stored(pg)!r}")
    before = in_file(pg)
    pg.evaluate("d=>vaultHandle(jFolder()+'/'+d+'.md').then(h=>{const g=h.getFile.bind(h);h.getFile=async()=>{h.getFile=g;throw new Error('busy')}})", T)
    typ(pg, "1")
    saved(pg)
    ok(in_file(pg) == before and stored(pg) != before, "a file that could not be read is not written over")
    typ(pg, "2")
    saved(pg)
    ok(in_file(pg) == stored(pg), f"it is written the next time: {in_file(pg)!r}")

done()
