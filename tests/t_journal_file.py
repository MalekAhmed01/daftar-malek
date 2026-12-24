# The journal when something was not read yet (25 Dec 2026): its data (failed read, old offline copy) or the day's Obsidian file.
# What is stored, and what is only in the file, must stay beside what is typed meanwhile.
import datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until
import testclock

DAY = testclock.today()
T, Y = DAY.isoformat(), (DAY - datetime.timedelta(days=1)).isoformat()
OLD = "سطر أول\nسطر ثانٍ"
J = {T: {"d": T, "text": OLD, "at": 1000}, Y: {"d": Y, "text": "يوم سابق", "at": 900}}
FILE = OLD + "\nمن الملف"
FS = open("fsmock.js", encoding="utf8").read()


def start(pg, copy=None, fail=False):
    """the journal page. copy: what this browser's offline copy has (None = no copy); fail: the journal cannot be read"""
    pg.gh.put_text("data/journal.json", json.dumps(J, ensure_ascii=False))
    pg.evaluate("""c=>{for(const k of Object.keys(localStorage))if(/gh-cache$/.test(k)){const x=JSON.parse(localStorage[k]);
      if(c)x.journal={docs:c,sha:'old'};else delete x.journal;localStorage[k]=JSON.stringify(x)}}""", copy)
    if fail:
        pg.gh.fail(500, "GET", r"data/journal", times=None)
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('journal')")
    pg.wait_for_selector("#j-text")
    until(pg, "db.files.journal.why" if fail else "db.files.journal.fresh", 9000)


def folder(pg, allowed=True, slow=0, mod=5000):
    """an Obsidian folder whose file for today has one line of its own, written after the stored text"""
    pg.evaluate(FS)
    pg.evaluate("""async([d,t,m,ok,slow])=>{vault=window.__vault;vaultOk=true;jFileSeen={};const h=await vaultHandle(jFolder()+'/'+d+'.md',true);h.text=t;h.mod=m;vaultOk=ok;
      if(slow){const v=vaultRead;vaultRead=async p=>{await new Promise(r=>setTimeout(r,slow));return v(p)}}render()}""", [T, FILE, mod, allowed, slow])


def typ(pg, t):
    pg.click("#j-text")
    pg.keyboard.press("Control+End")
    pg.keyboard.type(t)


def saved(pg):
    pg.wait_for_timeout(900)   # the pause after the last key
    until(pg, "!jSaveT&&!db.busy()", 9000)


def loads(pg):
    pg.gh.rules.clear()
    pg.evaluate("db.resume()")
    until(pg, "db.files.journal.fresh&&!jSaveT&&!db.busy()", 15000)


def stored(pg, d=T):
    return pg.gh.load_json("journal").get(d, {}).get("text", "")


def in_file(pg):
    return pg.evaluate("async d=>(await vaultRead(jFolder()+'/'+d+'.md')).text.split('<!--')[0].trim()", T)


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

EDIT = "async([d,js])=>{const h=await vaultHandle(jFolder()+'/'+d+'.md',true);h.text=new Function('t','return '+js)(h.text);h.mod=Date.now()}"
once = lambda text, *more: sorted(text.split("\n")) == sorted([*FILE.split("\n"), *more])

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

done()
