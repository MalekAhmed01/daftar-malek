# 25 Dec 2026, #45: scripts/daftar_tasks.py (add and edit the tasks of an account from the Mac), run as a real program against
# the fake Supabase. The Keychain is a fake `security` program first on PATH. All data here is invented.
import base64, re, stat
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
           "NO_PROXY": "127.0.0.1", "TZ": "Africa/Cairo", "DAFTAR_TODAY": T}
    r = subprocess.run([sys.executable, TOOL, *args], input=stdin, env=env, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr
def task(i): return sb.docs.get((A, "tasks", i))
def mine(): return {k[2]: v for k, v in sb.docs.items() if k[0] == A and k[1] == "tasks"}
def seed(i, **d): sb.put(A, "tasks", i, {"title": "تاسك " + i, "area": "work", "status": "open", "pri": "blue", **d})

try:
    code, log = tool("list")
    ok(code == 2 and "login" in log, "before login: says to log in")
    code, log = tool("login", stdin="owner@example.com\nwrong\n")
    ok(code == 2 and not os.path.exists(chain) and "wrong" not in log, "wrong password: nothing is kept")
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
finally:
    httpd.shutdown(); shutil.rmtree(tmp, ignore_errors=True)

print(len(fails), "failures"); sys.exit(1 if fails else 0)
