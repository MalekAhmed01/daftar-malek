# Shared by t_journal_file and t_journal_file2: a journal of two invented days, an Obsidian folder (fsmock.js) and small helpers.
from harness import SELECT_ALL, TO_END  # noqa: F401
import datetime, json
from harness import until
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
    pg.keyboard.press(TO_END)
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


EDIT = "async([d,js])=>{const h=await vaultHandle(jFolder()+'/'+d+'.md',true);h.text=new Function('t','return '+js)(h.text);h.mod=Date.now()}"
once = lambda text, *more: sorted(text.split("\n")) == sorted([*FILE.split("\n"), *more])
FILE_AT = "async([d,f,t,m])=>{const h=await vaultHandle(f+'/'+d+'.md',true);h.text=t;h.mod=m}"
