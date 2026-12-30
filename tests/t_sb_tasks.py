# 25 Dec 2026, #45: scripts/daftar_tasks.py (add and edit the tasks of an account from the Mac), run as a real program against
# the fake Supabase. The Keychain is a fake `security` program first on PATH. All data here is invented.
import base64, datetime, re, stat
from sb_server import *
import testclock
TOOL = os.path.join(S, "..", "scripts", "daftar_tasks.py")
PW = "pass-a-123"
A = sb.add_user("owner@example.com", PW)
B = sb.add_user("sara@example.com", "pass-b-123")
T = testclock.today().isoformat()

tmp = tempfile.mkdtemp(); chain = os.path.join(tmp, "keychain")
fake = os.path.join(tmp, "security")
open(fake, "w").write('''#!%s
import os, sys
F = os.environ["FAKE_CHAIN"]
a = sys.argv[1:]
if a == ["-i"]: a = sys.stdin.read().split()
if a[0] == "add-generic-password": open(F, "w").write(a[a.index("-w") + 1])
elif not os.path.exists(F): sys.exit(44)
elif a[0] == "find-generic-password": print(open(F).read())
else: os.remove(F)
''' % sys.executable)
os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)

def tool(*args, stdin=""):
    env = {**os.environ, "PATH": tmp + os.pathsep + os.environ["PATH"], "FAKE_CHAIN": chain, "DAFTAR_SB_URL": URL, "DAFTAR_SB_KEY": KEY,
           "HOME": tmp, "NO_PROXY": "127.0.0.1", "TZ": "Africa/Cairo", "DAFTAR_TODAY": T}
    r = subprocess.run([sys.executable, TOOL, *args], input=stdin, env=env, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr
def task(i): return sb.docs.get((A, "tasks", i))
def mine(): return {k[2]: v for k, v in sb.docs.items() if k[0] == A and k[1] == "tasks"}
def seed(i, **d): sb.put(A, "tasks", i, {"title": "تاسك " + i, "area": "work", "status": "open", "pri": "blue", **d})

try:
    code, log = tool("list")
    ok(code == 2 and "login" in log, "before login: says to log in")
    code, log = tool("login", stdin="owner@example.com\nzz-typed-9\n")
    ok(code == 2 and not os.path.exists(chain) and "zz-typed-9" not in log, "wrong password: nothing is kept")
    code, log = tool("login", stdin="owner@example.com\n" + PW + "\n")
    ok(code == 0, "login (%s)" % log[-300:])
    kept = base64.b64decode(open(chain).read()).decode()
    ok(PW not in kept and PW not in log and "owner@example.com" not in kept, "login: keeps the session, never the password or the address")

    sb.put(B, "tasks", "theirs", {"title": "حساب تاني", "status": "open"})
    code, log = tool("add", "اتصال بالعميل", "--area", "work", "--pri", "red", "--day", "today")
    ok(code == 0 and len(mine()) == 1, "add (%s)" % log[-300:])
    nid, row = next(iter(mine().items()))
    ok(re.fullmatch(r"t[0-9a-z]+", nid) and nid in log, "add: an id like the app's, printed")
    ok({k: row[k] for k in ("title", "area", "pri", "status", "planDate", "doneAt", "doneDate", "kind", "client", "stage", "due", "notes")}
       == {"title": "اتصال بالعميل", "area": "work", "pri": "red", "status": "open", "planDate": T, "doneAt": None, "doneDate": None,
           "kind": "", "client": "", "stage": "", "due": "", "notes": ""}, "add: the fields the app writes")
    ok(isinstance(row["createdAt"], int), "add: createdAt in milliseconds")

    for bad, what in ((("add", "  "), "empty title"), (("add", "x", "--area", "nope"), "unknown area"), (("add", "x", "--day", "غدا"), "bad day"),
                      (("add", "x", "--due", "2026-02-31"), "a day that does not exist"), (("add", "x", "--parent", "nope"), "unknown parent")):
        code, log = tool(*bad)
        ok(code == 2 and len(mine()) == 1 and "Traceback" not in log, "refused: " + what)

    sb.put(A, "config", "areas", {"list": [["garden", "الحديقة"]]})
    code, log = tool("add", "ري", "--area", "garden")
    ok(code == 0, "an area the account added is known (%s)" % log[-200:])

    seed("e1", notes="ملاحظة", est=30)
    code, log = tool("edit", "e1", "--title", "عنوان جديد", "--due", T)
    ok(code == 0 and task("e1") == {"title": "عنوان جديد", "area": "work", "status": "open", "pri": "blue", "notes": "ملاحظة", "est": 30, "due": T},
       "edit: changes only what was asked")
    code, log = tool("edit", "e1", "--due", "")
    ok(code == 0 and task("e1")["due"] == "", "edit: an empty value clears a day")
    seed("k1", planDate="", park={"at": 1, "why": ""}, pp=["2026-01-01"])
    code, log = tool("edit", "k1", "--day", "today")
    ok(code == 0 and task("k1")["ppFrom"] < T and task("k1")["park"] is None, "edit: a day given on purpose starts the count again")
    seed("k2", planDate="", park={"at": 1, "why": ""})
    code, log = tool("edit", "k2", "--due", T)
    ok(code == 0 and task("k2")["park"] is None, "edit: a deadline takes «later» off")
    seed("k3", planDate=T)
    code, log = tool("edit", "k3", "--day", "")
    ok(code == 0 and task("k3")["ppFrom"] == T, "edit: a day removed by hand is not asked about again")
    code, log = tool("edit", "nope", "--title", "x")
    ok(code == 2 and task("nope") is None, "edit: a task that is not there is not created")
    code, log = tool("edit", "theirs", "--title", "x")
    ok(code == 2 and sb.docs[(B, "tasks", "theirs")]["title"] == "حساب تاني", "another account's task is not reached")

    # another device saves between the read and the write: both changes stay
    def other(m, p):
        if m == "GET" and "id=in." in p and "e1" in p:
            net["after"] = None; sb.put(A, "tasks", "e1", {**task("e1"), "notes": "من الموبايل"})
    net["after"] = other
    code, log = tool("edit", "e1", "--title", "بعد السباق"); net["after"] = None
    ok(code == 0 and task("e1")["title"] == "بعد السباق" and task("e1")["notes"] == "من الموبايل", "a save from another device in between is kept")

    seed("d1")
    code, log = tool("done", "d1")
    ok(code == 0 and task("d1")["status"] == "done" and task("d1")["doneDate"] == T and isinstance(task("d1")["doneAt"], int), "done")
    code, log = tool("reopen", "d1")
    ok(code == 0 and (task("d1")["status"], task("d1")["doneAt"], task("d1")["doneDate"], task("d1")["dropped"]) == ("open", None, None, False), "reopen")

    seed("p"); seed("s1", parentId="p"); seed("s2", parentId="p")
    code, log = tool("done", "p")
    ok(code == 2 and task("p")["status"] == "open", "a main task with open sub-tasks is not closed")
    tool("done", "s1"); ok(task("p")["status"] == "open", "one sub-task left: the main task stays open")
    tool("done", "s2"); ok(task("p")["status"] == "done", "last sub-task done: the main task closes")
    tool("reopen", "s2"); ok(task("p")["status"] == "open", "a sub-task reopened: the main task opens again")

    seed("r1", repeat={"t": "day"}, planDate=T)
    code, log = tool("done", "r1")
    copy = task("tr-r1-" + T)
    ok(code == 0 and task("r1")["status"] == "open" and task("r1")["lastDone"] == T and task("r1")["planDate"] == "", "repeating: the task stays open")
    ok(copy and copy["status"] == "done" and copy["repeatOf"] == "r1" and "repeat" not in copy and copy["planDate"] == "", "repeating: a done copy for today")
    code, log = tool("done", "r1")
    ok(code == 2, "repeating: not twice a day")
    # a repeating task that was put off today, and one that is due today: `skip` is what the page looks at (inToday)
    WD = (datetime.date.fromisoformat(T).weekday() + 1) % 7
    seed("r5", repeat={"days": [(WD + 3) % 7]}, planDate="", skip=T); tool("edit", "r5", "--day", "today"); ok(task("r5")["planDate"] == T and task("r5").get("skip") == "", "repeating, put off today, then planned for today: it is back in today: %s" % task("r5"))
    seed("r6", repeat={"days": [WD]}, planDate=""); tool("edit", "r6", "--day", ""); ok(task("r6").get("skip") == T and task("r6")["planDate"] == "", "repeating, due today, then taken off: not in today: %s" % task("r6"))
    seed("r7", repeat={"days": [(WD + 3) % 7]}, planDate=T); tool("edit", "r7", "--day", ""); ok(task("r7").get("skip") == T and task("r7")["planDate"] == "", "planned for today by hand, then taken off: as the page writes it")
    # a task that leaves Today keeps its place among the five until midnight, as in the page (63_five_a_day.js)
    ok(task("r6").get("out") == T and task("r1").get("out") == T and not task("r5").get("out"), "repeating, taken off today or finished: marked as out of today")
    seed("o1", planDate=T); tool("done", "o1"); ok(task("o1").get("out") == T and not task("d1").get("out"), "finished on its day: marked; with no day: not")
    seed("o2", planDate=T); tool("edit", "o2", "--day", ""); ok(task("o2").get("out") == T, "its day taken off: marked")
    seed("o3", planDate="2099-01-01"); tool("edit", "o3", "--day", ""); ok(not task("o3").get("out"), "a later day taken off: not marked")
    ok(not any(t.get("pick") for t in mine().values()), "a day given from here is not one put by hand in the page: it can wait under the five")
    seed("r8", repeat={"days": [WD]}, skip=T, planDate=""); tool("edit", "r8", "--title", "اسم"); ok(task("r8")["skip"] == T, "another edit leaves it put off")

    for f in ("projectId", "noteId", "videoId", "lessonOf"):
        seed("l-" + f, **{f: "x"})
        code, log = tool("done", "l-" + f)
        ok(code == 2 and task("l-" + f)["status"] == "open", "a task linked by %s is closed in the app, not here" % f)

    code, log = tool("list")
    ok(code == 0 and "بعد السباق" in log and "حساب تاني" not in log and "تاسك d1" in log, "list: the open tasks of this account")
    ok("تاسك p " in log or "تاسك p\n" in log, "list: shows the main task")
    code, log = tool("list", "--search", "السباق")
    ok("بعد السباق" in log and "تاسك d1" not in log, "list --search")

    code, log = tool("logout")
    ok(code == 0 and not os.path.exists(chain), "logout: the session is removed")
    # ---------- from the full review
    sb.docs.pop((A, "config", "areas"))
    code, log = tool("login", stdin="owner@example.com\n" + PW + "\n"); ok(code == 0, "login again")
    code, log = tool("login", stdin="owner@example.com\nwrong\n")
    ok(code == 2 and "wrong email or password" in log and "DAFTAR_SB_EMAIL" not in log, "wrong password: says so in the tool's own words")
    seed("m", area="personal", kind="family", client="عميل", pri="red", status="done", doneAt=1, doneDate=T)
    code, log = tool("add", "فرعي", "--parent", "m", "--area", "work")
    sub = [v for v in mine().values() if v.get("title") == "فرعي"]
    ok(code == 0 and sub and sub[0]["parentId"] == "m" and (sub[0]["area"], sub[0]["kind"], sub[0]["client"], sub[0]["pri"]) == ("personal", "family", "عميل", "red"),
       "add --parent: takes the main task's area, kind, client and priority (%s)" % log[-200:])
    ok(task("m")["status"] == "open", "add --parent: a done main task opens again")
    sid_ = [i for i, v in mine().items() if v.get("title") == "فرعي"][0]
    for what, extra in (("a sub-task", {"parentId": "m"}), ("a repeating task", {"repeat": {"days": [1]}}), ("a repeat copy", {"repeatOf": "r"}),
                        ("a course", {"course": {"chapters": []}}), ("a book", {"book": {"total": 1}})):
        seed("par", **extra); n = len(mine()); code, log = tool("add", "x", "--parent", "par")
        ok(code == 2 and len(mine()) == n, "no sub-task under " + what); sb.docs.pop((A, "tasks", "par"))
    for f in ("area", "client"):
        code, log = tool("edit", sid_, "--" + f, "work")
        ok(code == 2 and task(sid_)[f] != "work", "a sub-task keeps its main task's " + f)
    sb.put(A, "tasks", "m", {**task("m"), "stage": "x"})
    code, log = tool("edit", "m", "--area", "work")
    ok(code == 0 and (task("m")["area"], task("m")["kind"], task("m")["stage"]) == ("work", "", ""), "area change: the old kind and stage are dropped")
    ok((task(sid_)["area"], task(sid_)["kind"]) == ("work", ""), "area change: the sub-tasks follow")
    tool("edit", "m", "--client", " آخر "); ok(task("m")["client"] == "آخر" and task(sid_)["client"] == "آخر", "client change: trimmed, and the sub-tasks follow")

    seed("pk", park={"at": 1}); code, log = tool("edit", "pk", "--day", "today")
    ok(code == 0 and task("pk")["park"] is None, "a day unparks the task")
    seed("dl", client="عميل", status="done", doneAt=1, doneDate=T, deliveredOn=T, closedAt=1)
    tool("reopen", "dl"); ok(task("dl")["deliveredOn"] is None, "reopen: not delivered any more")
    tool("done", "dl"); ok(task("dl")["closedAt"] > 1, "done: a client's task gets closedAt now")
    ok(task("dl")["deliveredOn"] == T, "done: a client's work is delivered that day (#263)")
    sb.put(A, "clients", "cf", {"name": "قادم"}); sb.put(A, "deals", "df", {"clientId": "cf", "count": 2, "start": "2999-01-01"}); seed("bf", client="قادم")
    tool("done", "bf"); ok(task("bf")["status"] == "done" and not task("bf").get("deliveredOn"), "done before the client's first agreement starts: left to be delivered by hand")
    seed("lc", client="عميل", stage="review", planDate=""); tool("edit", "lc", "--client", ""); ok((task("lc")["stage"], task("lc")["planDate"]) == ("", T), "no client any more: out of review, and in today")
    seed("rv", client="عميل", stage="review", planDate="")
    code, log = tool("edit", "rv", "--day", "today")
    ok(code == 0 and task("rv")["stage"] == "" and task("rv")["planDate"] == T, "edit: a task in review that is given a day is in progress again")

    seed("q"); seed("q1", parentId="q")
    seen.clear(); net["fail"] = lambda m, p: "500" if m == "PATCH" and "id=eq.q&" in p else None
    code, log = tool("done", "q1"); net["fail"] = None
    ok(code == 2 and task("q1")["status"] == "done" and task("q")["status"] == "open" and "q1 was saved" in log, "main task fails to save: says what was saved")
    code, log = tool("done", "q1"); ok(code == 0 and task("q")["status"] == "done", "running it again finishes the main task")
    seed("lp", projectId="x"); seed("lp1", parentId="lp")
    code, log = tool("done", "lp1"); ok(code == 0 and "in the app" in log and task("lp")["status"] == "open", "a linked main task: says to close it in the app")
    seed("z"); seed("z1", parentId="z")
    def late(m, p):
        if m == "PATCH" and "id=eq.z1&" in p: net["after"] = None; seed("z2", parentId="z")
    net["after"] = late; tool("done", "z1"); net["after"] = None
    ok(task("z")["status"] == "open", "a sub-task added meanwhile keeps the main task open")

    net["fail"] = lambda m, p: "500" if m == "POST" and "/rest/" in p else None
    code, log = tool("add", "ضايعة"); net["fail"] = None
    ok(code == 2 and re.search(r"id t[0-9a-f]+", log) and "before adding it again" in log, "add fails: gives the id to look for")

    seed("n1", notes="من الموبايل", repeat={"days": [1]})
    code, log = tool("show", "n1"); ok(code == 0 and "من الموبايل" in log, "show: the notes")
    tool("edit", "n1", "--append-notes", "سطر جديد"); ok(task("n1")["notes"] == "من الموبايل\nسطر جديد", "--append-notes keeps what was there")
    code, log = tool("edit", "n1", "--notes", "غيره"); ok(code == 2 and task("n1")["notes"].startswith("من"), "--notes does not replace notes without --replace-notes")
    code, log = tool("edit", "n1", "--notes", "غيره", "--replace-notes"); ok(code == 0 and task("n1")["notes"] == "غيره", "--replace-notes")
    # ---------- from the review of #220: notes written on another device while the tool runs
    def phone(i, text, where):
        """the phone saves its notes right after the tool read: the list, or the row itself"""
        def go(m, p):
            if m == "GET" and ("id=in." in p if where == "row" else "offset=0" in p and "col=eq.tasks" in p): net["after"] = None; sb.put(A, "tasks", i, {**task(i), "notes": text})
        net["after"] = go
    for w in ("list", "row"):
        seed("nr", notes="سطر 1"); phone("nr", "سطر 1\nمن الموبايل", w); code, log = tool("edit", "nr", "--append-notes", "من الأداة"); net["after"] = None
        ok(code == 0 and task("nr")["notes"] == "سطر 1\nمن الموبايل\nمن الأداة", "--append-notes, the phone wrote after the %s was read: both stay: %r" % (w, task("nr")["notes"]))
        seed("ne"); phone("ne", "من الموبايل", w); code, log = tool("edit", "ne", "--notes", "من الأداة", "--title", "اسم"); net["after"] = None
        ok(code == 2 and task("ne")["notes"] == "من الموبايل" and task("ne")["title"] != "اسم" and "--replace-notes" in log, "--notes, the phone wrote after the %s was read: refused, nothing changed" % w)
        seed("nl", notes="سطر"); phone("nl", "x" * 990, w); code, log = tool("edit", "nl", "--append-notes", "y" * 20); net["after"] = None
        ok(code == 2 and "too long" in log and task("nl")["notes"] == "x" * 990, "the length is checked on the notes as they are when it saves (%s)" % w)
    # the answer to a save is lost: saved or not is looked up, so a line is not added twice
    seed("nc", notes="سطر 1"); net["fail"] = lambda m, p: "cut" if m == "PATCH" else None; code, log = tool("edit", "nc", "--append-notes", "اتصل الساعة 5"); net["fail"] = None
    ok(code == 0 and task("nc")["notes"] == "سطر 1\nاتصل الساعة 5", "--append-notes, saved but its answer lost: it says saved (%s)" % log[-200:])
    cut = []
    def dark(m, p): m == "PATCH" and cut.append(1); return "cut" if m == "PATCH" else "500" if cut else None   # and nothing can be read after it
    net["fail"] = dark; code, log = tool("edit", "nc", "--append-notes", "سطر أخير"); net["fail"] = None
    ok(code == 2 and "may or may not be saved" in log and "show nc" in log, "and when it cannot be looked up, it says to look before running it again (%s)" % log[-250:])
    net["fail"] = lambda m, p: "500" if m == "PATCH" else None; code, log = tool("edit", "nc", "--append-notes", "لم يصل"); net["fail"] = None
    ok(code == 2 and "لم يصل" not in task("nc")["notes"] and "may or may not" not in log, "not saved: the plain error (%s)" % log[-200:])
    # a second write of the same command fails
    seed("dm", status="done", doneAt=1, doneDate=T); net["fail"] = lambda m, p: "500" if m == "PATCH" and "id=eq.dm&" in p else None; code, log = tool("add", "شراء ورق", "--parent", "dm"); net["fail"] = None
    ok(code == 2 and not re.search("run (it|the command) again", log, re.I) and "reopen dm" in log, "add --parent, the main task did not reopen: it does not say to add it again (%s)" % log[-250:])
    code, log = tool("reopen", "dm"); ok(code == 0 and task("dm")["status"] == "open" and sum(v.get("title") == "شراء ورق" for v in mine().values()) == 1, "and what it says to run finishes it, with one sub-task")
    seed("ap", kind="k"); [seed(i, parentId="ap", kind="k") for i in ("ap1", "ap2")]; net["fail"] = lambda m, p: "500" if m == "PATCH" and "id=eq.ap1&" in p else None; code, log = tool("edit", "ap", "--area", "personal"); net["fail"] = None
    ok(code == 2 and task("ap")["area"] == "personal" and "Run the command again" in log, "setup: a new area, and the first sub-task fails"); code, log = tool("edit", "ap", "--area", "personal")
    ok(code == 0 and all((task(i)["area"], task(i)["kind"]) == ("personal", "") for i in ("ap", "ap1", "ap2")), "run again as it says: the sub-tasks follow: %s" % [(task(i)["area"], task(i)["kind"]) for i in ("ap", "ap1", "ap2")])
    # with notes in the same command, the same command again would add them twice, or be refused
    stop = lambda m, p: "500" if m == "PATCH" and "id=eq.ap1&" in p else None
    for extra in (("--append-notes", "سطر"), ("--notes", "سطر")):
        seed("ap", kind="k"); [seed(i, parentId="ap", kind="k") for i in ("ap1", "ap2")]; net["fail"] = stop; code, log = tool("edit", "ap", "--area", "personal", *extra); net["fail"] = None
        ok(code == 2 and "Run the command again without the notes" in log, "%s with it: it says to leave the notes out (%s)" % (extra[0], log[-120:])); code, log = tool("edit", "ap", "--area", "personal"); ok(code == 0 and task("ap2")["area"] == "personal" and task("ap")["notes"] == "سطر", "and that finishes it, with the notes once")
    # saved, its answer lost, and another device saves before it is looked up: not known, so it does not say to run it again
    seed("nd", notes="سطر 1"); net["fail"] = lambda m, p: "cut" if m == "PATCH" else None
    def then(m, p):
        if m == "PATCH": net["after"] = None; sb.put(A, "tasks", "nd", {**task("nd"), "title": "من الموبايل"})
    net["after"] = then; code, log = tool("edit", "nd", "--append-notes", "سطر 2"); net["fail"] = net["after"] = None
    ok(code == 2 and task("nd")["notes"] == "سطر 1\nسطر 2" and "may or may not be saved" in log, "saved, and changed again before it was looked up: it says to look first (%s)" % log[-160:])
    n = len([x for x in seen if x[0] == "PATCH"]); tool("edit", "ap", "--title", "اسم"); ok(len([x for x in seen if x[0] == "PATCH"]) == n + 1, "another edit does not touch the sub-tasks")
    for f, n in (("title", 161), ("client", 61), ("notes", 1001)):
        code, log = tool("add", *(["x" * n] if f == "title" else ["y", "--" + f, "x" * n]))
        ok(code == 2 and "too long" in log, "a %s that is too long is refused" % f)

    seed("sr", title="أرسل Report\nfake [x] line")
    code, log = tool("list", "--search", "ارسل report")
    ok(code == 0 and "sr " in log and "\nfake" not in log, "search folds case and hamza; a title cannot add a line")
    ok("repeats" in tool("list", "--search", "n1")[1] + tool("list")[1], "list marks a repeating task")

    net["cap"] = 2; code, log = tool("list"); net["cap"] = None
    ok(code == 0 and "sr " in log and "p" in log and len(log.splitlines()) > 5, "list reads every page")
    create_before = dict(task("tr-r1-" + T)); seed("r1", repeat={"t": "day"}, title="تغيّر"); tool("done", "r1")
    ok(task("tr-r1-" + T) == create_before, "a repeat copy that is there is not overwritten")

    sb.revoke_refresh(); code, log = tool("list"); ok(code == 2 and "login" in log and "Traceback" not in log, "ended sign-in: says to log in")
    code, log = tool("logout"); ok(code == 0 and not os.path.exists(chain) and "could not" in log, "logout with an ended session still forgets it")
    open(chain, "w").write("not-a-session"); code, log = tool("list"); ok(code == 2 and "Traceback" not in log, "a broken Keychain item: no traceback")
    os.remove(chain)
    env_url = URL; URL = "http://localhost:x@example.invalid"; code, log = tool("login", stdin="a@b.c\npw\n"); URL = env_url
    ok(code == 2 and "https://" in log, "plain http to another host is refused")
    # ---------- export, for the dashboard
    tool("login", stdin="owner@example.com\n" + PW + "\n")
    sb.put(A, "focus", "f1", {"date": T, "min": 25})
    out = os.path.join(tmp, "live")
    net["cap"] = 2; code, log = tool("export", out); net["cap"] = None
    got = lambda n: json.load(open(os.path.join(out, n + ".json"), encoding="utf8"))
    ok(code == 0 and got("tasks") == mine() and got("focus") == {"f1": {"date": T, "min": 25}}, "export: tasks and focus, every page, as {id: data} (%s)" % log[-200:])
    ok("حساب تاني" not in open(os.path.join(out, "tasks.json"), encoding="utf8").read(), "export: this account only")
    old = tree(out)
    seed("changed")
    net["fail"] = lambda m, p: "500" if "col=eq.focus" in p else None
    code, log = tool("export", out); net["fail"] = None
    ok(code == 2 and tree(out) == old and "not changed" in log, "export fails half way: the old copy stays whole, and it says so")
    net["fail"] = lambda m, p: "lost" if "col=eq.focus" in p else None
    code, log = tool("export", out); net["fail"] = None
    ok(code == 2 and tree(out) == old and "Traceback" not in log, "an empty answer is not the last page")
    blocked = os.path.join(out, "focus.json"); os.replace(blocked, blocked + ".keep"); os.mkdir(blocked)
    before = open(os.path.join(out, "tasks.json"), "rb").read()
    code, log = tool("export", out)
    ok(code == 2 and "Traceback" not in log and open(os.path.join(out, "tasks.json"), "rb").read() == before,
       "the second file cannot be written: the first is not replaced")
    os.rmdir(blocked); os.replace(blocked + ".keep", blocked)
    ok(sorted(os.listdir(out)) == ["focus.json", "tasks.json"], "a failed write leaves no temporary file")
    ok(all(stat.S_IMODE(os.stat(os.path.join(out, n)).st_mode) == 0o600 for n in os.listdir(out)), "export: only this user can read the files")
    inside = os.path.join(S, "..", "zz-export-test")
    code, log = tool("export", inside)
    ok(code == 2 and not os.path.exists(inside), "export into this public repo is refused"); shutil.rmtree(inside, ignore_errors=True)
    kept_docs = dict(sb.docs)
    for k in [k for k in sb.docs if k[0] == A and k[1] == "tasks"]: del sb.docs[k]
    code, log = tool("export", out)
    ok(code == 2 and tree(out) == old, "export: an account with no tasks does not wipe the copy")
    sb.docs.update(kept_docs)
    ok(sorted(os.listdir(out)) == ["focus.json", "tasks.json"], "export: no temporary file left")
finally:
    httpd.shutdown(); shutil.rmtree(tmp, ignore_errors=True)

print(len(fails), "failures"); sys.exit(1 if fails else 0)
