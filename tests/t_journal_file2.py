# The journal and its Obsidian file, part 2: other folders, old files, many files, slow or failing writes, the next visit (see t_journal_file.py).
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until
from journal_kit import *

# 6. a newer file that never had what is stored (made from a template) does not take it out; an empty one neither
with page(1280, 900) as pg:
    start(pg)
    folder(pg, allowed=False)
    pg.evaluate("vaultOk=true")
    pg.evaluate(EDIT, [T, "'من القالب'"])
    pg.evaluate("vaultOk=false")
    typ(pg, "\nكلام جديد")
    pg.wait_for_timeout(1000)
    pg.evaluate("vaultAllow()")
    until(pg, "!jWait.size", 5000)
    saved(pg)
    ok(sorted(stored(pg).split("\n")) == sorted([*OLD.split("\n"), "كلام جديد", "من القالب"]), f"nothing stored goes: {stored(pg)!r}")

# 6b. a file older than what is stored, never read here before: only looking at the page changes nothing, and typing does not lose its line
with page(1280, 900) as pg:
    start(pg)
    folder(pg, mod=500)
    until(pg, "jFileSeen[today()]", 5000)
    ok(pg.input_value("#j-text") == OLD, "an old file is not shown as something new")
    typ(pg, "\nكلام جديد")
    saved(pg)
    ok(once(stored(pg), "كلام جديد") and in_file(pg) == stored(pg), f"its line is kept when the file is written: {stored(pg)!r}")

# 7. a day changed on another device: the file written here earlier does not bring the old line back
with page(1280, 900) as pg:
    start(pg)
    folder(pg)
    until(pg, "/من الملف/.test(document.querySelector('#j-text').value)", 5000)
    typ(pg, "\nكلام جديد")
    saved(pg)
    now = pg.gh.load_json("journal")
    now[T]["text"] = now[T]["text"].replace("سطر ثانٍ", "سطر تغيّر")
    pg.gh.put_text("data/journal.json", json.dumps(now, ensure_ascii=False))
    pg.evaluate("db.poll()")
    until(pg, "/تغيّر/.test(document.querySelector('#j-text').value)", 9000)
    typ(pg, "!")
    saved(pg)
    ok("سطر ثانٍ" not in stored(pg) and in_file(pg) == stored(pg), f"only the new line: {stored(pg)!r}")


# 8. another folder is chosen while a line of the old one is only shown: the new folder's note does not take out what is stored
with page(1280, 900) as pg:
    start(pg)
    folder(pg)
    until(pg, "/من الملف/.test(document.querySelector('#j-text').value)", 5000)
    pg.evaluate(FILE_AT, [T, "other", "ملاحظة أخرى", 500])
    pg.evaluate("localStorage.setItem('jFolder','other');document.body.insertAdjacentHTML('beforeend','<input id=\"j-folder\" value=\"other\">');document.querySelector('#j-folder').dispatchEvent(new Event('change',{bubbles:true}))")
    typ(pg, "\nكلام جديد")
    saved(pg)
    ok(all(x in stored(pg).split("\n") for x in [*OLD.split("\n"), "كلام جديد", "ملاحظة أخرى"]), f"another folder: nothing stored goes: {stored(pg)!r}")

# 9. an old day, when many newer files are remembered: a changed line is there once
with page(1280, 900) as pg:
    start(pg)
    pg.evaluate("idbSet(J_FILES,Object.fromEntries(Array.from({length:90},(_,i)=>[jFolder()+'/2999-01-'+String(i).padStart(3,'0')+'.md','x'])))")
    folder(pg)
    until(pg, "/من الملف/.test(document.querySelector('#j-text').value)", 5000)
    for c in "123":
        typ(pg, c)
        saved(pg)
    ok(stored(pg) == FILE + "123" == in_file(pg), f"an old day is not doubled: {stored(pg)!r}")
    ok(pg.evaluate("idbGet(J_FILES).then(r=>Object.keys(r).length)") == 90, "and the list stays short")

# 10. a second save while the file is being written still reaches the file; a write that fails is tried again
with page(1280, 900) as pg:
    start(pg)
    folder(pg)
    until(pg, "jFileSeen[today()]", 5000)
    pg.evaluate("(()=>{const w=vaultWrite;let n=0;vaultWrite=async(...a)=>{n++;await new Promise(r=>setTimeout(r,1500));if(n===3)throw new Error('full');return w(...a)}})()")
    typ(pg, "1")
    pg.wait_for_timeout(900)
    typ(pg, "2")
    until(pg, "!jSaveT&&!jWait.size", 9000)
    ok(in_file(pg) == stored(pg) and stored(pg).endswith("12"), f"both saves are in the file: {in_file(pg)!r}")
    typ(pg, "3")
    until(pg, "/لم يُكتب/.test(jState)", 6000)   # 25 Dec: the text is saved in the notebook, only the file is not
    ok(pg.evaluate("jWait.size") == 1, "a failed write still waits")
    pg.evaluate("jAfter()")
    until(pg, "!jWait.size", 6000)
    ok(in_file(pg) == stored(pg) and stored(pg).endswith("123"), f"and is written later: {in_file(pg)!r}")

# 11. known file, but the journal has not loaded: the file is not cut to the new words
with page(1280, 900) as pg:
    start(pg, fail=True)
    folder(pg)
    pg.evaluate("t=>idbSet(J_FILES,{[jPath(today())]:t})", FILE)
    typ(pg, "كلام جديد")
    pg.wait_for_timeout(1000)
    ok(in_file(pg) == FILE, f"the file keeps its lines: {in_file(pg)!r}")
    # 12. closed before it could be written: the next visit writes it, without opening the journal
    pg.on("dialog", lambda d: d.accept())
    pg.gh.rules.clear()
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('today')")
    until(pg, "db.files.journal.fresh&&!db.busy()", 15000)
    folder(pg)
    pg.evaluate("vaultScan()")
    ok(until(pg, "!jWait.size", 5000) and "كلام جديد" in in_file(pg) and "سطر أول" in in_file(pg), f"a day that waited is written in the next visit: {in_file(pg)!r}")

# 13. a file with Windows line ends
with page(1280, 900) as pg:
    start(pg)
    folder(pg, allowed=False)
    pg.evaluate("vaultOk=true")
    pg.evaluate(FILE_AT, [T, "يوميات", FILE.replace("\n", "\r\n"), 5000])
    pg.evaluate("vaultOk=false")
    typ(pg, "\nكلام جديد")
    pg.wait_for_timeout(1000)
    pg.evaluate("vaultAllow()")
    until(pg, "!jWait.size", 5000)
    saved(pg)
    ok(once(stored(pg), "كلام جديد"), f"each line once: {stored(pg)!r}")

done()
