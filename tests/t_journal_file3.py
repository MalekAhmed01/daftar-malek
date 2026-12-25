# The journal and its Obsidian file, part 3: what the review of #190 found (25 Dec 2026). Each part went wrong before its fix.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until
from journal_kit import *

LOOKED = "!!jFileSeen[today()]"
commits = lambda pg: len([1 for c in pg.gh.commits if "journal" in c[0]])
at_file = lambda pg, js: pg.evaluate(EDIT, [T, js])
whole = lambda pg: pg.evaluate("async d=>(await vaultRead(jFolder()+'/'+d+'.md')).text", T)
NUMBERS = "<!-- دفتر: أرقام اليوم -->\n## أرقام اليوم\n- الروتين: الورد ✓، أذكار الصباح\n- خلص 2:\n  - [x] مهمة أولى\n  - [x] مهمة ثانية (عميل)\n- ميتنجات: لقاء 17:00"

# 14. opening the journal only shows what is new in the file: nothing is saved before the user writes, and the file is read once
with page(1280, 900) as pg:
    start(pg)
    pg.evaluate("(()=>{const v=vaultRead;window.reads=0;vaultRead=(...a)=>{reads++;return v(...a)}})()")
    n = commits(pg)
    folder(pg, slow=400)
    pg.evaluate("for(let i=0;i<5;i++)render()")   # tasks, notes and the rest arrive while the file is being read
    until(pg, "/من الملف/.test(document.querySelector('#j-text').value)", 5000)
    pg.wait_for_timeout(2500)
    ok(commits(pg) == n and stored(pg) == OLD, f"only opened: nothing is written to the notebook: {stored(pg)!r}")
    ok("من الملف" in pg.input_value("#j-text"), "the file's line is shown")
    ok(pg.evaluate("reads") <= 2, f"and the file is read once, not on every redraw: {pg.evaluate('reads')}")

# 15. a sync program brings an older, shorter copy of the file back: what is stored stays, also after typing
with page(1280, 900) as pg:
    start(pg)
    folder(pg)
    until(pg, "/من الملف/.test(document.querySelector('#j-text').value)", 5000)
    typ(pg, "\nكلام جديد")
    saved(pg)
    full = stored(pg)
    pg.evaluate(FILE_AT, [T, "يوميات", "سطر أول", 5000])   # its time is old too
    pg.evaluate("jFileSeen={};render()")
    until(pg, LOOKED, 5000)
    pg.wait_for_timeout(500)
    ok(stored(pg) == full == pg.input_value("#j-text"), f"an older copy of the file: nothing is taken out: {stored(pg)!r}")
    typ(pg, "!")
    saved(pg)
    ok(stored(pg) == full + "!" == in_file(pg), f"nor after typing: {stored(pg)!r}")

# 16. lines written in Obsidian under the numbers, the end of the file, are taken in like any other
with page(1280, 900) as pg:
    start(pg)
    folder(pg)
    until(pg, "/من الملف/.test(document.querySelector('#j-text').value)", 5000)
    typ(pg, "+")
    saved(pg)
    at_file(pg, r"t.trimEnd()+'\nسطر تحت الأرقام\n- عنصر من عندي\n\nوفقرة أخيرة\n'")
    typ(pg, "!")
    saved(pg)
    for w in ("سطر تحت الأرقام", "- عنصر من عندي", "وفقرة أخيرة"):
        ok(w in stored(pg).split("\n") and whole(pg).count(w) == 1, f"«{w}» is in the journal and once in the file")
    ok(whole(pg).count("## أرقام اليوم") == 1 and "أرقام اليوم" not in stored(pg), "the numbers are in the file once and not in the journal")
    for how, js in (("the hidden line was removed", r"t.replace(/<!--.*-->\n/,'')"), ("a formatter changed the list", r"t.replace(/^( *)- /gm,'$1* ')")):
        before = stored(pg)
        at_file(pg, js)
        typ(pg, "؟")
        saved(pg)
        ok("أرقام اليوم" not in stored(pg) and "الروتين:" not in stored(pg) and whole(pg).count("## أرقام اليوم") == 1, f"{how}: the numbers do not become journal text: {stored(pg)!r}")

with page(1280, 900) as pg:
    r = pg.evaluate("t=>[jStrip('أ\\n\\n'+t),jStrip('أ\\n\\n'+t+'\\nب'),jStrip('أ\\n## أرقام اليوم\\nكتبتها بنفسي'),jStrip('أ  \\n')]", NUMBERS)
    ok(r == ["أ", "أ\nب", "أ\n## أرقام اليوم\nكتبتها بنفسي", "أ  \n"], f"only the block the notebook writes is taken out, a heading of one's own stays: {r}")

# 17. another day is opened while the folder is slow: the page changes at once, and each word goes to its own day
with page(1280, 900) as pg:
    start(pg)
    folder(pg, slow=1200)
    until(pg, LOOKED, 9000)
    pg.click("#j-text"); pg.keyboard.press("Control+End"); pg.keyboard.type("\nقبل الانتقال")
    pg.keyboard.press("Alt+ArrowRight")
    ok(until(pg, f"document.querySelector('#j-text').dataset.day==='{Y}'", 600), "the other day opens without waiting for the file")
    typ(pg, " وبعده")
    until(pg, "!jSaveT&&!jWait.size&&!db.busy()", 15000)
    ok("قبل الانتقال" in stored(pg) and "وبعده" not in stored(pg) and stored(pg, Y) == "يوم سابق وبعده", f"each text is in its day: {stored(pg)!r} / {stored(pg, Y)!r}")

# 18. a file written before this browser remembered it, and a line that went on growing on the phone: not doubled. Nor when the browser cannot remember
with page(1280, 900) as pg:
    start(pg)
    folder(pg, allowed=False)
    pg.evaluate("vaultOk=true")
    pg.evaluate(FILE_AT, [T, "يوميات", "سطر أول\nسطر\n\n" + NUMBERS, 500])
    pg.evaluate("jFileSeen={}")
    typ(pg, "!")
    saved(pg)
    ok(stored(pg).split("\n") == ["سطر أول", "سطر ثانٍ!"], f"the shorter line of the older file is not added: {stored(pg)!r}")
with page(1280, 900) as pg:
    start(pg)
    pg.evaluate("()=>{idbSet=async()=>false}")
    folder(pg)
    until(pg, "/من الملف/.test(document.querySelector('#j-text').value)", 5000)
    for c in "123":
        typ(pg, c)
        saved(pg)
    ok(stored(pg) == FILE + "123" == in_file(pg), f"no room in the browser: the line being written is there once: {stored(pg)!r}")

# 19. another data repo in the same browser: the folder and what is remembered of its files go with the first one
with page(1280, 900) as pg:
    start(pg)
    folder(pg)
    until(pg, "/من الملف/.test(document.querySelector('#j-text').value)", 5000)
    typ(pg, "!")
    saved(pg)
    pg.evaluate("idbSet(VKEY,'folder')")
    ok(pg.evaluate("idbGet(J_FILES).then(r=>Object.keys(r||{}).length)") == 1, "setup: the file is remembered")
    pg.evaluate("jForget()")
    ok(pg.evaluate("Promise.all([idbGet(J_FILES),idbGet(VKEY)])") == [None, None] and pg.evaluate("vault===null&&jWait.size===0"), "forgotten: the files' text and the folder")
    # the same when the folder was linked by another notebook: seen at the next start
    for of, kept in (("someone/other-data", None), (None, "folder")):
        pg.evaluate("async of=>{await idbSet(VKEY,'folder');await idbSet(V_OF,of);await idbSet(J_FILES,{x:{t:'نص',m:1}})}", of)
        pg.reload()
        pg.wait_for_function("typeof db!=='undefined'&&db")
        pg.evaluate("goView('journal')")
        pg.wait_for_timeout(1500)
        ok(pg.evaluate("idbGet(VKEY)") == kept and (pg.evaluate("idbGet(J_FILES)") is None) == (kept is None), f"a folder linked by {of or 'this notebook (before today, so not written)'}: {'dropped' if kept is None else 'kept'}")
    pg.evaluate("ghConnectView('')")
    pg.click("#gh-forget"); pg.click("#gh-forget")
    pg.wait_for_selector("#gh-form")
    pg.wait_for_timeout(800)
    ok(pg.evaluate("Promise.all([idbGet(J_FILES),idbGet(VKEY)])") == [None, None], "and when this browser is disconnected")

# 20. the notebook has the text but the file cannot be written: the page says which of the two failed
with page(1280, 900) as pg:
    start(pg)
    folder(pg)
    until(pg, LOOKED, 5000)
    pg.evaluate("()=>{vaultWrite=async()=>{throw Object.assign(new Error('no'),{name:'NotAllowedError'})}}")
    typ(pg, "\nكلام جديد")
    saved(pg)
    until(pg, "/Obsidian/.test(jState)", 5000)
    ok("كلام جديد" in stored(pg) and "اتحفظ" in pg.evaluate("jState") and "ماتحفظش" not in pg.evaluate("jState"), "saved here, the file waits: " + pg.evaluate("jState"))
    ok(pg.evaluate("vaultOk") is False and pg.evaluate("jWait.size") == 1, "and the folder has to be allowed again")

# 21. two tabs, each with a day whose file waits: both days are remembered
with page(1280, 900) as pg:
    start(pg)
    pg.evaluate("d=>{vault={};LS.setItem(J_WAIT,JSON.stringify([d]));jWaits(today(),true)}", Y)
    ok(sorted(pg.evaluate("JSON.parse(LS.getItem(J_WAIT))")) == [Y, T], "the other tab's day stays in the list")
    pg.evaluate("jWaits(today(),false)")
    ok(pg.evaluate("JSON.parse(LS.getItem(J_WAIT))") == [Y], "and only the written one leaves it")

done()
