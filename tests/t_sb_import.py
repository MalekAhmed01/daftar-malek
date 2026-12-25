# 24 Dec 2026, #45: `sb_backup.py import DATA`, the copy of the GitHub store's data folder into a Supabase account, run as a real program
# against the fake Supabase. All data here is invented.
import time
from sb_server import *
from sb_server import run as run_script

A = sb.add_user("owner@example.com", "pass-a-123"); B = sb.add_user("sara@example.com", "pass-b-123")
SECRET = "نص-سري-لا-يظهر"
def base():
    return {"tasks": {"t1": {"title": SECRET, "pri": "green", "min": 25.0, "due": "15 Dec"}, "تاسك عربي": {"title": "id عربي"}},
            "notes": {"n%03d" % i: {"text": "نوت %d" % i} for i in range(450)},
            "config": {"app": {"name": "دفتر تجربة", "seenRelease": "r9"}, "menu": {"hidden": ["team"]}},
            "settings": {"calendar": {"url": "https://example.com/x", "key": "k"}},
            "events-2026-12-abc123": {"e1": {"k": "add", "ts": 1}}, "files": {"f1": {"name": "ملف", "path": "files/x.pdf"}}, "trash": {}}
tmp = tempfile.mkdtemp(); data = os.path.join(tmp, "clone", "data")
def run(*a, **k): return run_script(*a, *(["--any-copy"] if a[0] == "import" and not k.pop("strict", 0) else []), **k)   # most parts use a plain folder, not a git copy
def git(where, *a): subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-C", where, *a], check=True, capture_output=True)
def github(d):
    for n in os.listdir(tmp):
        if n.startswith(("clone", "origin")): shutil.rmtree(os.path.join(tmp, n))
    os.makedirs(data)
    for c, rows in d.items(): open(os.path.join(data, c + ".json"), "w", encoding="utf8").write(json.dumps(rows, ensure_ascii=True))
    os.makedirs(os.path.join(tmp, "clone", "files", "cdn")); open(os.path.join(tmp, "clone", "files", "x.pdf"), "wb").write(b"%PDF"); open(os.path.join(tmp, "clone", "files", "cdn", "abcdef12.jpg"), "wb").write(b"jpg")   # the files themselves: t_sb_files
def repo(branch="main"):
    """makes the folder a git copy of an «origin» beside it, like the owner's"""
    c, o = os.path.join(tmp, "clone"), os.path.join(tmp, "origin")
    git(tmp, "init", "-q", "--bare", "-b", branch, o); git(tmp, "init", "-q", "-b", branch, c); git(c, "add", "-A"); git(c, "commit", "-qm", "x"); git(c, "remote", "add", "origin", o); git(c, "push", "-q", "-u", "origin", branch)
def mine(): return {(c, i): v for (u, c, i), v in sb.docs.items() if u == A}
def clear(): sb.docs.clear(); sb.stamp.clear(); sb.files.clear()
def writes(n0): return [m for m, p in sb.log[n0:] if m in ("POST", "DELETE", "PATCH") and p == "/rest/v1/docs"]
def copies(): return sorted(os.path.join(b, n) for b, ds, _ in os.walk(tmp) for n in ds if ".before-" in n)
try:
    # ---------- a dry run writes nothing
    github(base()); repo(); tree0 = tree(tmp); n0 = len(sb.log); code, log = run("import", data, strict=1)
    ok(code == 0 and not writes(n0) and tree(tmp) == tree0, "without --apply nothing is written anywhere (%s)" % log[-200:])
    ok("459" in log and "events-2026-12-abc123" in log and "--apply" in log, "it counts the rows of every collection")
    ok("owner@example.com" in log and "main" in log, "it names the account and the branch the data is of")
    ok("1 library file," in log and "1 of them to add" in log, "it counts the files that go with the rows")
    ok(SECRET not in log and "pass-a-123" not in log, "it prints no contents and no password")

    # ---------- the copy
    ok("trash" in log, "an empty collection is listed too")
    code, log = run("import", data, "--apply", strict=1); d = base()
    ok(code == 0 and "PASS" in log, "--apply copies, reads the account again and says PASS (%s)" % log[-300:])
    same = [(c, i) for c, rows in d.items() for i, v in rows.items() if (c, i) != ("config", "app") and mine().get((c, i)) != (v if c != "files" else {**v, "path": "files/f1-" + __import__("hashlib").sha256(b"%PDF").hexdigest()[:32]})]
    ok(not same, "every row arrives as it is, odd values and ids too: %s" % same[:3])
    ok(mine()[("config", "app")] == {"name": "دفتر تجربة", "seenRelease": "r9", "welcomed": True, "introDone": True}, "the owner is not welcomed as a new user, and the name stays")
    ok(mine()[("config", "areas")]["kinds"].keys() == {"content", "study", "side"} and [x["id"] for x in mine()[("config", "routine")]["items"]] == ["ward", "sabah", "masaa"],
       "the kinds and routine that were only in the page's code are written down")
    ok(all(x in log for x in ("config/app", "config/areas", "config/routine")), "and it says which rows it completes")
    ok(not copies(), "an empty account has nothing to save first"); ok(not any(k for k in sb.refresh if sb.refresh[k] == A), "its session is signed out")
    n0 = len(sb.log); code, log = run("import", data, "--apply"); ok(code == 0 and not writes(n0) and "PASS" in log, "again: nothing left to write, still PASS")
    out = os.path.join(tmp, "b"); run("backup", out); code, log = run("compare", out, "--github", data); ok(code == 0 and "PASS" in log, "`compare --github` agrees: %s" % log[-200:])
    d = json.load(open(os.path.join(out, "data", "config.json"), encoding="utf8")); sb.put(A, "config", "app", {**d["app"], "name": "اسم تاني"}); run("backup", out)
    ok(run("compare", out, "--github", data)[0] == 1, "and still sees another change in a completed row")

    # ---------- what the owner saved is not replaced by the page's defaults
    clear(); d = base(); d["config"].update({"areas": {"list": [["content", "محتوى"]], "kinds": {"content": [["x", "نوع"]], "study": []}, "hidden": []}, "routine": {"items": [{"id": "r1", "t": "روتين"}]}}); github(d)
    run("import", data, "--apply"); k = mine()[("config", "areas")]["kinds"]
    ok(k["content"] == [["x", "نوع"]] and k["study"] == [] and len(k["side"]) == 3 and mine()[("config", "areas")]["list"] == [["content", "محتوى"]], "saved kinds stay, an emptied list too; only a section never saved gets the page's")
    ok(mine()[("config", "routine")] == {"items": [{"id": "r1", "t": "روتين"}]}, "a saved routine stays")
    src = open(os.path.join(S, "..", "src", "js", "01_core.js"), encoding="utf8").read(); sys.path.insert(0, os.path.join(S, "..", "scripts")); import re, sb_backup
    ks = json.loads(re.sub(r"(\w+):\[", r'"\1":[', src.split("const KINDS=")[1].split(";")[0])); ri = json.loads(re.sub(r"\b(id|t):", r'"\1":', src.split("let routineItems=")[1].split("], routineDays")[0] + "]"))
    ok(sb_backup.PAGE_KINDS == {c: ks[c] for c in ("content", "study", "side")} and sb_backup.PAGE_ROUTINE == ri, "the defaults in the script are the ones in src/js/01_core.js")

    # ---------- an account that has something else
    clear(); github(base()); sb.put(A, "tasks", "t1", {"title": "تعديل هنا"}); sb.put(A, "notes", "mine", {"text": "هنا بس"}); was = mine(); n0 = len(sb.log)
    code, log = run("import", data, "--apply"); ok(code == 2 and mine() == was and not writes(n0) and "--replace" in log and "mine" in log and "t1" in log, "an account with other rows is not touched, and they are named")
    ok("DELETE" in log and "owner@example.com" in log and "already use" in log, "the refusal says --replace deletes, whose account it is, and when not to use it: " + log[-420:])
    ok(run("import", data)[0] == 0, "the dry run only says so")
    sb.put(B, "notes", "hers", {"text": "حساب تاني"}); code, log = run("import", data, "--apply", "--replace")
    ok(code == 0 and "PASS" in log and ("notes", "mine") not in mine() and mine()[("tasks", "t1")]["title"] == SECRET, "--replace makes it the same as GitHub")
    ok((B, "notes", "hers") in sb.docs, "and never touches another account")
    ok(len(copies()) == 1, "what was there is saved first"); run("restore", copies()[0], "--apply", "--delete-extra"); ok(mine() == was, "and can be put back")

    # ---------- stopped half way, then run again
    clear(); github(base()); net["fail"] = lambda m, p: "500" if m == "POST" and "/rest/v1/docs" in p and len(mine()) >= 200 else None
    code, log = run("import", data, "--apply"); net["fail"] = None; ok(code == 2 and 0 < len(mine()) < 459 and "again" in log, "the server fails half way: an error that says to run it again")
    code, log = run("import", data, "--apply"); ok(code == 0 and "PASS" in log and len(mine()) == 459, "and running it again finishes it, without --replace")

    clear(); github(base()); repo(); sb.put(A, "tasks", "t1", {"title": "الأصل"}); sb.put(A, "tasks", "x1", {"title": "زيادة"}); was = mine(); net["fail"] = lambda m, p: "500" if m == "DELETE" else None
    code, log = run("import", data, "--apply", "--replace"); net["fail"] = None; first = copies(); ok(code == 2 and len(first) == 1 and first[0] in log.split("ERROR")[1], "--replace dies half way: the error names the copy from before")
    ok(not first[0].startswith(os.path.join(tmp, "clone") + os.sep), "the copy is not inside the data repo, where it could be committed: " + first[0])
    code, log = run("import", data, "--apply", "--replace"); ok(code == 0 and "PASS" in log and first[0] in log, "run again: it finishes, and points at the copy of the run that stopped")
    run("restore", first[0], "--apply", "--delete-extra"); ok(mine() == was, "which brings everything back")

    # ---------- PASS is about what is in the account now
    clear(); github(base()); net["fail"] = lambda m, p: "lost" if m == "POST" and "/rest/v1/docs" in p else None
    code, log = run("import", data, "--apply"); net["fail"] = None; ok(code == 1 and "PASS" not in log and "FAIL" in log and "same command again" in log, "a server that says yes and stores nothing: FAIL, and what to do")
    def once(m, p, c=[]):
        if m == "GET" and "/rest/v1/docs" in p and "data" not in p and not c: c.append(1); sb.put(A, "tasks", "t1", {"title": "من الموبايل"})
    clear(); net["after"] = once; code, log = run("import", data, "--apply"); net["after"] = None
    ok(code == 1 and mine()[("tasks", "t1")] == {"title": "من الموبايل"} and "FAIL" in log and "close" in log.lower(), "a row written by an open app meanwhile is not overwritten: FAIL, and it says to close the app")
    clear(); sb.put(A, "tasks", "t1", {"title": "قبل"}); stamp = [0]
    def late(m, p):
        if m == "GET" and "/rest/v1/docs" in p and "data" not in p and not stamp[0] and "offset=0" not in p: stamp[0] = 1; sb.put(A, "tasks", "t1", {"title": "تعديل متأخر"})
    net["after"] = late; code, log = run("import", data, "--apply", "--replace"); net["after"] = None
    ok(stamp[0] and code == 2 and mine() == {("tasks", "t1"): {"title": "تعديل متأخر"}} and "close" in log.lower(), "--replace: an edit made after the copy was saved is not lost: nothing is written")
    clear(); github(base()); sb.put(A, "tasks", "t1", base()["tasks"]["t1"]); hit = []
    def new_row(m, p):
        if m == "GET" and "/rest/v1/docs" in p and "data" not in p and "offset=0" not in p and not hit: hit.append(1); sb.put(A, "notes", "n001", {"text": "من الموبايل"})
    net["after"] = new_row; code, log = run("import", data, "--apply", "--replace"); net["after"] = None
    ok(hit and code == 1 and mine()[("notes", "n001")] == {"text": "من الموبايل"}, "--replace with nothing to replace: a row that appears meanwhile is not overwritten without a copy")

    # ---------- an edit that reaches GitHub while the copy runs (26 Dec, found in the rehearsal of the move): it is not in the account, so this is no PASS
    def meanwhile(what):
        """runs the copy; what() happens at its first written row"""
        clear(); github(base()); repo(); return again(what)
    def again(what, *a, at=lambda m, p: m == "POST" and "/rest/v1/docs" in p):
        hit = []; net["after"] = lambda m, p: at(m, p) and not hit and (hit.append(1), what()); r = run("import", data, "--apply", *a, strict=1); net["after"] = None; return (len(hit), *r)
    def phone():
        other = os.path.join(tmp, "clone2"); shutil.rmtree(other, ignore_errors=True); git(tmp, "clone", "-q", os.path.join(tmp, "origin"), other); open(os.path.join(other, "data", "notes.json"), "w").write('{"late":{"text":"a"}}'); git(other, "commit", "-qam", "y"); git(other, "push", "-q")
    hit, code, log = meanwhile(phone); ok(hit and code == 2 and "PASS" not in log and "git pull" in log and "--replace" in log, "an edit that reached GitHub during the copy: no PASS, and what to do: %s" % log[-420:])
    git(os.path.join(tmp, "clone"), "pull", "-q"); code, log = run("import", data, "--apply", "--replace", strict=1); ok(code == 0 and "PASS" in log and mine()[("notes", "late")] == {"text": "a"}, "after git pull the same command with --replace brings it: %s" % log[-200:])
    hit, code, log = meanwhile(lambda: (phone(), git(os.path.join(tmp, "clone"), "pull", "-q"))); ok(hit and code == 2 and "PASS" not in log, "also when git pull was run in another window meanwhile: what was read is the old copy")
    hit, code, log = meanwhile(lambda: shutil.rmtree(os.path.join(tmp, "origin"))); ok(hit and code == 0 and "PASS" in log and "could not be asked" in log, "GitHub does not answer at the end: PASS, and it says that this was not checked: %s" % log[-300:])
    ok("does not count" in log, "and what it means if git pull brings something")
    hit, code, log = meanwhile(lambda: (phone(), sb.put(A, "tasks", "t1", {"title": "من الموبايل"}))); ok(hit and code == 2 and "different" in log and "t1" in log.split("only in github")[0], "a row changed in the account meanwhile is still named: %s" % log[-700:-400])
    ok("DELETES" in log.split("ERROR")[1] and "is safe" not in log.split("ERROR")[1], "and nothing says that --replace is safe: " + log.split("ERROR")[1][-300:])
    clear(); github(base()); repo(); run("import", data, "--apply", strict=1); hit, code, log = again(phone, at=lambda m, p: "/token" in p); ok(hit and code == 2 and "PASS" not in log, "also when there was nothing left to write: %s %s %s" % (hit, code, log[-300:]))
    clear(); github(base()); repo(); sb.put(A, "tasks", "x1", {"title": "زيادة"}); hit, code, log = again(phone, "--replace"); ok(hit and code == 2 and "PASS" not in log and copies() and copies()[-1] in log, "and with --replace; the copy from before is named")
    # rows that cannot be stored, in an old copy: they may be corrected on GitHub already
    d = base(); d["notes"]["big"] = {"text": "x" * 270000}; clear(); github(d); repo(); phone(); code, log = run("import", data, strict=1); ok(code == 2 and "notes/big" in log and "not what is on GitHub now" in log.split("notes/big")[0], "the dry run says that the copy is old, then names them: %s" % log[:300])

    # ---------- after the move: an edit that still reached GitHub, and a copy of it that was not brought up to date
    clear(); github(base()); repo(); run("import", data, "--apply", strict=1); shutil.rmtree(out, ignore_errors=True); run("backup", out); code, log = run("compare", out, "--github", data); ok(code == 0 and log.strip().split("\n")[-1] == "PASS: no difference", "compare --github with the newest copy: PASS is the last line")
    phone(); code, log = run("compare", out, "--github", data); ok(code == 1 and "PASS" not in log and "git pull" in log.strip().split("\n")[-1], "compare --github with an old copy: no PASS, and the last line says to run git pull: %s" % log[-300:])
    git(os.path.join(tmp, "clone"), "pull", "-q"); code, log = run("compare", out, "--github", data); ok(code == 1 and "late" in log and "FAIL" in log.strip().split("\n")[-1], "after git pull it names the edit: %r" % log[-200:])

    # ---------- the old notebook is closed on the day by data/moved.json (46_moved.js): a real copy says when it is not
    says = lambda l: "still takes edits" in l
    clear(); github(base()); repo(); ok(says(run("import", data, strict=1)[1]) and says(run("import", data, "--apply", strict=1)[1]), "not closed: the dry run and the copy say so")
    clear(); ok(not says(run("import", data, "--apply", "--rehearsal", strict=1)[1]), "not for a rehearsal")
    clear(); github({**base(), "moved": {}}); repo(); code, log = run("import", data, "--apply", strict=1); ok(code == 0 and "PASS" in log and not says(log) and not [k for k in mine() if k[0] == "moved"], "closed: nothing is said, and nothing of the mark is copied: %s" % log[-200:])

    # ---------- the copy to undo with is this run's, not one from another time or account
    def dies(who, **k):
        net["fail"] = lambda m, p: "500" if m == "DELETE" else None; b4 = copies(); code, log = run("import", data, "--apply", "--replace", **k); net["fail"] = None
        return [c for c in copies() if c not in b4], log.split("ERROR")[1]
    clear(); github(base()); sb.put(A, "tasks", "x1", {"title": "قديم"}); run("import", data, "--apply", "--replace"); old = copies(); sb.put(A, "tasks", "x2", {"title": "شغل جديد"}); time.sleep(1.1); new, err = dies(A)
    ok(len(old) == len(new) == 1 and new[0] in err and old[0] not in err, "a second run that fails names its own copy")
    time.sleep(1.1); sb.put(B, "tasks", "x3", {"title": "حساب تاني"}); b4 = copies(); code, log = run("import", data, "--apply", "--replace", email="sara@example.com", pw="pass-b-123")
    ok(code == 0 and not any(c in log for c in b4), "copies of another account are not mentioned")

    # ---------- Ctrl-C
    import signal
    def ctrl_c(args, when):
        env = {**os.environ, "DAFTAR_SB_URL": URL, "DAFTAR_SB_KEY": KEY, "DAFTAR_SB_EMAIL": "owner@example.com", "DAFTAR_SB_PASSWORD": "pass-a-123", "NO_PROXY": "127.0.0.1"}; box = []
        def hook(m, p):
            if when(m, p) and box: box.pop().send_signal(signal.SIGINT); time.sleep(0.3)
        net["fail"] = hook; q = subprocess.Popen([sys.executable, SCRIPT, *args], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); box.append(q); log = q.communicate(timeout=30)[0]; net["fail"] = None; return q.returncode, log
    second = lambda m, p: m == "POST" and "/rest/v1/docs" in p and len(mine()) >= 200
    clear(); code, log = ctrl_c(["import", data, "--apply", "--any-copy"], second); ok(code == 2 and "may already be written" in log and mine(), "Ctrl-C while copying says that rows may be written: " + log[-160:])
    clear(); code, log = ctrl_c(["import", data, "--apply", "--any-copy"], lambda m, p: m == "POST" and "/object/notebook/" in p); ok(code == 2 and "may already be written" in log and not mine(), "and while a file is on its way: no row is written yet: " + log[-160:])
    run("import", data, "--apply"); shutil.rmtree(out, ignore_errors=True); run("backup", out); clear(); code, log = ctrl_c(["restore", out, "--apply"], second); ok(code == 2 and "may already be written" in log and mine(), "and so does restore: " + log[-160:])
    clear(); code, log = ctrl_c(["import", data, "--apply", "--any-copy"], lambda m, p: "logout" in p); ok(code == 0 and "PASS" in log and "ERROR" not in log, "Ctrl-C while signing out does not turn PASS into an error: " + log[-160:])
    clear(); sb.max_row = 2000; d = base(); d["notes"]["long"] = {"text": "x" * 3000}; github(d); code, log = run("import", data, "--apply"); sb.max_row = None; ok(code == 1 and "long" in log and "refused" in log and "same command again" not in log, "a row only the server finds too big is named")
    clear(); d = base(); d["videoscripts"] = {"v%d" % i: {"text": "x" * 100000} for i in range(40)}; github(d); big = []; net["fail"] = lambda m, p: None
    import sb_server; go = sb_server.Req.__init__
    def size(self, m, u, h, body): go(self, m, u, h, body); big.append(len(body or ""))
    sb_server.Req.__init__ = size; code, log = run("import", data, "--apply"); sb_server.Req.__init__ = go; net["fail"] = None
    ok(code == 0 and max(big) < 1300000, "big rows go in requests of about 1 MB, so a slow line can finish them: %d" % max(big))

    # ---------- a rehearsal must not reach the owner's real calendar
    clear(); d = base(); d["settings"]["sleepcal"] = {"url": "https://example.com/y"}; github(d); code, log = run("import", data); ok("calendar" in log and "--rehearsal" in log, "the dry run warns that the copy can change the real calendar")
    code, log = run("import", data, "--apply", "--rehearsal"); ok(code == 0 and "PASS" in log and not [k for k in mine() if k[0] == "settings"] and "settings/calendar" in log, "--rehearsal leaves the script links out, and says so")

    # ---------- rows that cannot be stored: nothing is written at all
    for what, col, id, v in (("over 256 KB", "notes", "big", {"text": "ك" * 140000}), ("not a row", "notes", "list", [1]), ("not a row", "notes", "none", None), ("a long id", "notes", "x" * 81, {"a": 1}),
                             ("a long collection name", "c" * 41, "a", {"a": 1}), ("NaN", "notes", "nan", {"a": float("nan")}), ("two names that become one", "notes", "twice", {"a": 1, "a\0": 2})):
        clear(); d = base(); d.setdefault(col, {})[id] = v; github(d); n0 = len(sb.log); code, log = run("import", data, "--apply")
        ok(code == 2 and not mine() and id[:20] in log and "Nothing was written" in log and len(sb.log) == n0, "%s: named, and nothing is written" % what)
        ok(("shorten" in log) == (what == "over 256 KB") and ("data/%s.json" % col in log), "%s: advice that fits" % what)
    clear(); d = base(); d["notes"]["near"] = {"text": "x" * 262100}; github(d); sb.max_row = 262144; code, log = run("import", data, "--apply"); sb.max_row = None; ok(code == 0 and "PASS" in log, "a row just under the limit is copied: %s" % log[-200:])
    clear(); d = base(); d["notes"]["emo"] = {"text": "نص \ud83d", "ok": "😀\0"}; d["config"]["app"]["name"] = "ا\ud83d"; github(d); code, log = run("import", data, "--apply")
    ok(code == 0 and mine()[("notes", "emo")] == {"text": "نص ", "ok": "😀"} and "emo" in log, "half an emoji and NUL are left out, and the row is named")
    line = [l for l in log.split("\n") if "config/app" in l][0]; ok("broken" in line and "new user" in line, "a row both cleaned and completed says both: " + line)
    shutil.rmtree(out); run("backup", out); ok(run("compare", out, "--github", data)[0] == 0, "`compare --github` takes a cleaned row as equal"); sb.put(A, "notes", "emo", {"text": "تاني"}); run("backup", out); ok(run("compare", out, "--github", data)[0] == 1, "but not another change in it")

    # ---------- the wrong folder
    clone = os.path.join(tmp, "clone")
    def refused(why, word):
        clear(); n0 = len(sb.log); code, log = run("import", data, "--apply", strict=1); ok(code == 2 and not mine() and len(sb.log) == n0 and word in log and "--any-copy" in log, "%s: refused before signing in: %s" % (why, log[-260:]))
        ok(run("import", data, strict=1)[0] == 0, "%s: the dry run still answers" % why)
    github(base()); refused("not a git copy", "unknown")
    github(base()); repo("test"); refused("the trial copy's branch", "trial")
    github(base()); repo(); other = os.path.join(tmp, "clone2"); git(tmp, "clone", "-q", os.path.join(tmp, "origin"), other); open(os.path.join(other, "data", "notes.json"), "w").write('{"new":{"text":"a"}}'); git(other, "commit", "-qam", "y"); git(other, "push", "-q")
    refused("GitHub has newer data", "git pull"); git(clone, "fetch", "-q"); refused("fetched but not pulled", "git pull"); git(clone, "pull", "-q"); code, log = run("import", data, "--apply", strict=1); ok(code == 0 and ("notes", "new") in mine(), "after git pull it copies")
    os.remove(os.path.join(data, "tasks.json")); refused("a file is missing", "changed or missing"); git(clone, "checkout", "-q", "."); shutil.rmtree(os.path.join(tmp, "origin")); refused("GitHub cannot be reached", "could not")
    github(base()); repo("old-copy"); refused("another branch than main", "main")
    github(base()); repo(); inner = os.path.join(clone, "backup", "data"); shutil.copytree(data, inner); git(clone, "add", "-A"); git(clone, "commit", "-qm", "b"); git(clone, "push", "-q"); real, data = data, inner; refused("another folder of the repo", "data"); data = real
    github(base()); open(os.path.join(data, "._notes.json"), "w").write("x"); repo(); open(os.path.join(data, ".DS_Store"), "w").write("x"); clear(); code, log = run("import", data, "--apply", strict=1)
    ok(code == 0 and "PASS" in log, "files a Mac leaves in the folder do not stop it: " + log[-200:])
    github(base()); repo(); open(os.path.join(clone, ".git", "info", "exclude"), "w").write("data/extra.json\n"); open(os.path.join(data, "extra.json"), "w").write('{"a":{"b":1}}'); refused("an ignored file git says nothing about", "changed or missing")
    github(base()); repo(); git(clone, "update-index", "--skip-worktree", "data/notes.json"); os.remove(os.path.join(data, "notes.json")); refused("a missing file git was told to skip", "changed or missing")
    github(base()); repo(); git(clone, "commit", "-q", "--allow-empty", "-m", "local"); refused("a commit that was never sent", "never sent")
    github(base()); repo(); git(clone, "checkout", "-q", "--detach"); refused("an older commit", "older commit")
    for blank in (b"", b"\n\n", b"\xef\xbb\xbf"):
        github(base()); open(os.path.join(data, "tasks.json"), "wb").write(blank); clear(); code, log = run("import", data, "--apply"); ok(code == 2 and not mine() and "tasks.json" in log, "a blank file (%r) is a damaged copy, not an empty section" % blank)
    github(base()); repo(); hook = os.path.join(tmp, "fake"); os.makedirs(hook, exist_ok=True); open(os.path.join(hook, "git"), "w").write("#!/bin/sh\nenv | grep -c DAFTAR_ >> %s/seen\nexit 1\n" % hook); os.chmod(os.path.join(hook, "git"), 0o755)
    path = os.environ["PATH"]; os.environ["PATH"] = hook + ":" + path; run("import", data, strict=1); os.environ["PATH"] = path; ok(set(open(os.path.join(hook, "seen")).read().split()) == {"0"}, "git is not given the password")
    ok(run("import", os.path.join(tmp, "clone"))[0] == 2, "the repo's folder instead of data/ is an error"); github(base()); open(os.path.join(data, "tasks.json"), "w").write('{"t1": {"title": "' + SECRET)
    clear(); code, log = run("import", data, "--apply"); ok(code == 2 and not mine() and SECRET not in log, "a damaged file: nothing is written, nothing is quoted")
    d = base(); d["config"]["countdowns"] = {"on": True, "items": [{"id": "a", "bg": "photo", "img": "abcdef12"}, {"id": "b", "bg": "red"}]}; github(d); ok("1 countdown picture" in run("import", data)[1], "countdown pictures are counted too")
finally:
    httpd.shutdown(); shutil.rmtree(tmp, ignore_errors=True)
print(len(fails), "failures")
