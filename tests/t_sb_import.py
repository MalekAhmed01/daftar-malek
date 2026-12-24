# 24 Dec 2026, #45: `sb_backup.py import DATA`, the copy of the GitHub store's data folder into a Supabase account, run as a real program
# against the fake Supabase. All data here is invented.
from sb_server import *

A = sb.add_user("owner@example.com", "pass-a-123"); B = sb.add_user("sara@example.com", "pass-b-123")
SECRET = "نص-سري-لا-يظهر"
def base():
    return {"tasks": {"t1": {"title": SECRET, "pri": "green", "min": 25.0, "due": "15 Dec"}, "تاسك عربي": {"title": "id عربي"}},
            "notes": {"n%03d" % i: {"text": "نوت %d" % i} for i in range(450)},
            "config": {"app": {"name": "دفتر تجربة", "seenRelease": "r9"}, "menu": {"hidden": ["team"]}},
            "settings": {"calendar": {"url": "https://example.com/x", "key": "k"}},
            "events-2026-12-abc123": {"e1": {"k": "add", "ts": 1}}, "files": {"f1": {"name": "ملف", "path": "files/x.pdf"}}, "trash": {}}
tmp = tempfile.mkdtemp(); data = os.path.join(tmp, "clone", "data")
def github(d, head=None):
    shutil.rmtree(os.path.join(tmp, "clone"), ignore_errors=True); os.makedirs(data)
    for c, rows in d.items(): open(os.path.join(data, c + ".json"), "w", encoding="utf8").write(json.dumps(rows, ensure_ascii=True))
    if head: os.mkdir(os.path.join(tmp, "clone", ".git")); open(os.path.join(tmp, "clone", ".git", "HEAD"), "w").write("ref: refs/heads/%s\n" % head)
def mine(): return {(c, i): v for (u, c, i), v in sb.docs.items() if u == A}
def clear(): sb.docs.clear(); sb.stamp.clear()
def writes(n0): return [m for m, p in sb.log[n0:] if m in ("POST", "DELETE", "PATCH") and p == "/rest/v1/docs"]
def copies(): return [n for n in os.listdir(os.path.join(tmp, "clone")) if ".before-" in n]
try:
    # ---------- a dry run writes nothing
    github(base(), "main"); tree0 = tree(tmp); n0 = len(sb.log); code, log = run("import", data)
    ok(code == 0 and not writes(n0) and tree(tmp) == tree0, "without --apply nothing is written anywhere (%s)" % log[-200:])
    ok("459" in log and "events-2026-12-abc123" in log and "--apply" in log, "it counts the rows of every collection")
    ok("owner@example.com" in log and "main" in log, "it names the account and the branch the data is of")
    ok("1 library file" in log and "not copied" in log.lower(), "it says the files themselves are not copied")
    ok(SECRET not in log and "pass-a-123" not in log, "it prints no contents and no password")

    # ---------- the copy
    code, log = run("import", data, "--apply"); d = base()
    ok(code == 0 and "PASS" in log, "--apply copies, reads the account again and says PASS (%s)" % log[-300:])
    same = [(c, i) for c, rows in d.items() for i, v in rows.items() if (c, i) != ("config", "app") and mine().get((c, i)) != v]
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
    ok(run("import", data)[0] == 0, "the dry run only says so")
    sb.put(B, "notes", "hers", {"text": "حساب تاني"}); code, log = run("import", data, "--apply", "--replace")
    ok(code == 0 and "PASS" in log and ("notes", "mine") not in mine() and mine()[("tasks", "t1")]["title"] == SECRET, "--replace makes it the same as GitHub")
    ok((B, "notes", "hers") in sb.docs, "and never touches another account")
    ok(len(copies()) == 1, "what was there is saved first"); run("restore", os.path.join(tmp, "clone", copies()[0]), "--apply", "--delete-extra"); ok(mine() == was, "and can be put back")

    # ---------- stopped half way, then run again
    clear(); github(base()); net["fail"] = lambda m, p: "500" if m == "POST" and "/rest/v1/docs" in p and len(mine()) >= 200 else None
    code, log = run("import", data, "--apply"); net["fail"] = None; ok(code == 2 and 0 < len(mine()) < 459 and "again" in log, "the server fails half way: an error that says to run it again")
    code, log = run("import", data, "--apply"); ok(code == 0 and "PASS" in log and len(mine()) == 459, "and running it again finishes it, without --replace")

    # ---------- rows that cannot be stored: nothing is written at all
    for what, col, id, v in (("over 256 KB", "notes", "big", {"text": "ك" * 140000}), ("not a row", "notes", "list", [1]), ("not a row", "notes", "none", None), ("a long id", "notes", "x" * 81, {"a": 1}),
                             ("a long collection name", "c" * 41, "a", {"a": 1}), ("NaN", "notes", "nan", {"a": float("nan")}), ("two names that become one", "notes", "twice", {"a": 1, "a\0": 2})):
        clear(); d = base(); d.setdefault(col, {})[id] = v; github(d); n0 = len(sb.log); code, log = run("import", data, "--apply")
        ok(code == 2 and not mine() and id[:20] in log and "Nothing was written" in log and len(sb.log) == n0, "%s: named, and nothing is written" % what)
    clear(); d = base(); d["notes"]["near"] = {"text": "x" * 262100}; github(d); sb.max_row = 262144; code, log = run("import", data, "--apply"); sb.max_row = None; ok(code == 0 and "PASS" in log, "a row just under the limit is copied: %s" % log[-200:])
    clear(); d = base(); d["notes"]["emo"] = {"text": "نص \ud83d", "ok": "😀\0"}; github(d); code, log = run("import", data, "--apply")
    ok(code == 0 and mine()[("notes", "emo")] == {"text": "نص ", "ok": "😀"} and "emo" in log, "half an emoji and NUL are left out, and the row is named")

    # ---------- the wrong folder
    github(base(), "test"); code, log = run("import", data); ok("trial" in log, "the trial copy's branch is pointed out")
    ok(run("import", os.path.join(tmp, "clone"))[0] == 2, "the repo's folder instead of data/ is an error"); github(base()); open(os.path.join(data, "tasks.json"), "w").write('{"t1": {"title": "' + SECRET)
    clear(); code, log = run("import", data, "--apply"); ok(code == 2 and not mine() and SECRET not in log, "a damaged file: nothing is written, nothing is quoted")
    d = base(); d["config"]["countdowns"] = {"on": True, "items": [{"id": "a", "bg": "photo", "img": "abcdef12"}, {"id": "b", "bg": "red"}]}; github(d); ok("1 countdown picture" in run("import", data)[1], "countdown pictures are counted too")
finally:
    httpd.shutdown(); shutil.rmtree(tmp, ignore_errors=True)
print(len(fails), "failures")
