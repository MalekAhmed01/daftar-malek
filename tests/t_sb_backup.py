# 24 Dec 2026, #45: scripts/sb_backup.py (backup, restore, compare of one account's rows in the docs table), run as a real
# program against the fake Supabase (sb_mock.py) behind a small local HTTP server. All data here is invented.
import json, os, shutil, subprocess, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit, parse_qs, urlencode
from sb_mock import FakeSupabase

S = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(S, "..", "scripts", "sb_backup.py")
TEMPLATE = os.path.join(S, "..", "scripts", "templates", "supabase-backup.yml")
KEY = "sb_publishable_EXAMPLE"
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + str(m)); c or fails.append(m)

sb = FakeSupabase(KEY)
# what the server does wrong in one test: cap = most rows per answer, fail = f(method, url) -> "500" | "cut", after = f(method, url)
net = {"cap": None, "fail": None, "after": None}
seen = []   # (method, path, authorization) of every request that reached the server

class Req:
    def __init__(self, method, url, headers, data): self.method, self.url, self.headers, self.post_data, self.failure = method, url, headers, data, None
class Route:
    def __init__(self, req): self.request, self.answer = req, None
    def fulfill(self, status=200, headers=None, body="", **_): self.answer = (status, headers or {}, body)
    def abort(self, *_): self.answer = None

class Server(BaseHTTPRequestHandler):
    def log_message(self, *_): pass
    def go(self):
        n = int(self.headers.get("content-length") or 0)
        data = self.rfile.read(n).decode() if n else None
        path = self.path
        u = urlsplit(path); q = parse_qs(u.query)
        if net["cap"] and "limit" in q:
            q["limit"] = [str(min(int(q["limit"][0]), net["cap"]))]; path = u.path + "?" + urlencode(q, doseq=True)
        seen.append((self.command, self.path, self.headers.get("authorization")))
        how = net["fail"] and net["fail"](self.command, self.path)
        if how == "302":
            self.send_response(302); self.send_header("location", "/elsewhere"); self.send_header("content-length", "0"); self.end_headers(); return
        if how == "lost":   # says the write was done and does nothing
            self.send_response(201); self.send_header("content-length", "0"); self.end_headers(); return
        if how == "500":
            self.send_response(500); self.send_header("content-length", "46"); self.end_headers()
            self.wfile.write(b'{"message":"SECRET-ROW-CONTENT failing row!!"}'); return
        r = Route(Req(self.command, "http://x" + path, {k.lower(): v for k, v in self.headers.items()}, data))
        sb.handle(r)
        status, headers, body = r.answer
        raw = body.encode() if isinstance(body, str) else body
        self.send_response(status)
        for k, v in headers.items():
            if k.lower() != "content-length": self.send_header(k, v)
        self.send_header("content-length", str(len(raw) + (100 if how == "cut" else 0)))
        self.end_headers(); self.wfile.write(raw[: len(raw) // 2] if how == "cut" else raw)
        if how == "cut": self.close_connection = True
        if net["after"]: net["after"](self.command, self.path)
    do_GET = do_POST = do_DELETE = go

httpd = HTTPServer(("127.0.0.1", 0), Server)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:%d" % httpd.server_address[1]

def run(*args, email="owner@example.com", pw="pass-a-123", url=URL):
    env = {**os.environ, "DAFTAR_SB_URL": url, "DAFTAR_SB_KEY": KEY, "DAFTAR_SB_EMAIL": email, "DAFTAR_SB_PASSWORD": pw, "NO_PROXY": "127.0.0.1"}
    r = subprocess.run([sys.executable, SCRIPT, *args], env=env, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr

def tree(d):
    out = {}
    for base, _, files in os.walk(d):
        for f in files:
            p = os.path.join(base, f); out[os.path.relpath(p, d)] = open(p, "rb").read()
    return out
def load(d, col): return json.load(open(os.path.join(d, "data", col + ".json"), encoding="utf8"))

A = sb.add_user("owner@example.com", "pass-a-123")
B = sb.add_user("sara@example.com", "pass-b-123")
SECRET = "نص-سري-لا-يظهر"
def seed():
    sb.docs.clear(); sb.stamp.clear()
    sb.put(A, "tasks", "t1", {"title": SECRET, "min": 25, "tags": ["a", "b"], "done": False})
    sb.put(A, "tasks", "t2", {"title": "تاسك تاني"})
    sb.put(A, "config", "app", {"name": "دفتر تجربة"})
    sb.put(A, "events-2026-12-abc123", "e1", {"k": "add", "ts": 1})
    sb.put(A, "files", "f1", {"name": "ملف", "size": 10})
    for i in range(23): sb.put(A, "notes", "n%02d" % i, {"text": "نوت %d" % i})
    sb.put(B, "tasks", "other", {"title": "حساب تاني"})

tmp = tempfile.mkdtemp()
out = os.path.join(tmp, "backup")
try:
    # ---------- backup
    seed()
    code, log = run("backup", out)
    ok(code == 0, "backup: exits 0 (%s)" % log[-200:])
    ok(sorted(os.listdir(os.path.join(out, "data"))) == ["config.json", "events-2026-12-abc123.json", "files.json", "notes.json", "tasks.json"], "backup: one file per collection, events-* and files too")
    ok(load(out, "tasks") == {"t1": sb.docs[(A, "tasks", "t1")], "t2": sb.docs[(A, "tasks", "t2")]}, "backup: rows as they are, and only this account's")
    ok(len(load(out, "notes")) == 23, "backup: every note")
    stamps = json.load(open(os.path.join(out, "updated_at.json"), encoding="utf8"))
    ok(stamps["tasks"]["t1"] == sb.stamp[(A, "tasks", "t1")], "backup: updated_at is kept")
    man = json.load(open(os.path.join(out, "manifest.json"), encoding="utf8"))
    ok(man["rows"] == 28 and man["collections"]["notes"]["rows"] == 23 and man["user_id"] == A, "backup: the manifest counts the rows")
    ok(SECRET not in log and "pass-a-123" not in log, "backup: prints no contents and no password")
    ok(not any(k for k, t in sb.sid.items() if k in sb.refresh and sb.refresh[k] == A), "backup: its own session is signed out")
    ok(any(p == "/auth/v1/logout" for _, p in sb.log) and all("scope=local" in q for _, p, q in sb.reqs if p == "/auth/v1/logout"), "backup: signs out this session only, never the other devices")
    first = tree(out)
    code, log = run("backup", out)
    ok(code == 0 and tree(out) == first, "backup again, nothing changed: byte for byte the same files")
    ok(sorted(os.listdir(tmp)) == ["backup"], "backup: no temporary folder left beside it")

    # ---------- a server that answers fewer rows than asked (PostgREST's max-rows)
    net["cap"] = 10
    code, log = run("backup", out); net["cap"] = None
    ok(code == 0 and tree(out) == first, "server caps a page at 10 rows: the backup still has all of them")

    # ---------- a failed or partial read never touches the good backup
    sb.put(A, "tasks", "t3", {"title": "جديد"})
    for what, how in (("500", "500"), ("cut", "cut")):
        net["cap"] = 10
        net["fail"] = lambda m, p, how=how: how if m == "GET" and "offset=10&" in p + "&" else None
        code, log = run("backup", out); net["fail"] = net["cap"] = None
        ok(code != 0 and tree(out) == first, "second page fails (%s): error, and the old backup is as it was" % what)
        ok("SECRET-ROW-CONTENT" not in log and "Traceback" not in log, "a server error (%s) is reported without its body" % what)
    code, log = run("backup", out, pw="wrong-password")
    ok(code != 0 and tree(out) == first and "wrong-password" not in log, "wrong password: error, old backup kept")
    fresh_dir = os.path.join(tmp, "new")
    net["fail"] = lambda m, p: "500" if "/rest/v1/docs" in p else None
    code, log = run("backup", fresh_dir); net["fail"] = None
    ok(code != 0 and not os.path.exists(fresh_dir), "failed first backup: nothing is created")

    # rows that change while the pages are being read (offset paging would skip one): read again
    seed(); moved = []
    def drop_once(m, p):
        if m == "GET" and "offset=0&" in p + "&" and not moved: moved.append(1); sb.drop(A, "config", "app")
    net["cap"] = 10; net["after"] = drop_once
    code, log = run("backup", out); net["cap"] = net["after"] = None
    ok(code == 0 and len(load(out, "notes")) == 23 and not os.path.exists(os.path.join(out, "data", "config.json")), "a row deleted during the read: the backup is read again, whole")
    def churn(m, p):
        if m == "GET" and "/rest/v1/docs" in p: sb.put(A, "tasks", "t1", {"title": "متغير", "n": sb.n})
    before = tree(out); net["after"] = churn
    code, log = run("backup", out); net["after"] = None
    ok(code != 0 and tree(out) == before, "rows that never stop changing: error, old backup kept")

    # an empty answer or another account must not replace a good backup
    seed(); run("backup", out); good = tree(out)
    keep = dict(sb.docs); sb.docs = {k: v for k, v in keep.items() if k[0] != A}
    code, log = run("backup", out)
    ok(code != 0 and tree(out) == good, "account reads as empty: the backup with rows is kept")
    code, log = run("backup", out, "--allow-empty")
    ok(code == 0 and json.load(open(os.path.join(out, "manifest.json")))["rows"] == 0, "--allow-empty writes the empty backup")
    sb.docs = keep; run("backup", out); good = tree(out)
    code, log = run("backup", out, email="sara@example.com", pw="pass-b-123")
    ok(code != 0 and tree(out) == good, "another account's sign-in: does not replace this backup")
    mine = os.path.join(tmp, "mine"); os.mkdir(mine); open(os.path.join(mine, "keep.txt"), "w").write("x")
    code, log = run("backup", mine)
    ok(code != 0 and os.listdir(mine) == ["keep.txt"], "a folder with other files is never replaced")
    code, log = run("backup", out, url="http://example.com")
    ok(code != 0 and "https" in log, "a plain http address is refused (the password would go in the clear)")

    # collection names that are not safe file names
    sb.put(A, "../up", "x", {"a": 1}); sb.put(A, "Tasks", "x", {"a": 2})
    code, log = run("backup", out)
    names = os.listdir(os.path.join(out, "data"))
    ok(code == 0 and len({n.lower() for n in names}) == len(names) == 7 and not os.path.exists(os.path.join(out, "up.json")), "odd collection names stay inside data/, also on a disk that ignores case: %s" % names)
    code, log = run("compare", out)
    ok(code == 0, "and they compare equal again")

    # ---------- compare: backup against the account
    seed(); shutil.rmtree(out); run("backup", out)
    code, log = run("compare", out)
    ok(code == 0 and "PASS" in log, "compare: no difference is a clear pass, exit 0")
    sb.put(A, "tasks", "t1", {"done": False, "tags": ["a", "b"], "min": 25.0, "title": SECRET})
    ok(run("compare", out)[0] == 0, "compare: key order and 25 / 25.0 are not differences")
    sb.put(A, "tasks", "t1", {"title": SECRET, "min": 25, "tags": ["b", "a"], "done": 0})
    sb.put(A, "tasks", "t-new", {"title": SECRET}); sb.drop(A, "notes", "n05")
    code, log = run("compare", out)
    ok(code == 1 and "FAIL" in log, "compare: a difference exits 1")
    ok("t1" in log and "t-new" in log and "n05" in log and "tasks" in log and "notes" in log, "compare: names the collections and ids")
    ok("23" in log and "22" in log, "compare: shows the row counts")
    ok(SECRET not in log, "compare: never prints field contents")
    for a, b_ in ((0, False), (1, True), (None, ""), ("1", 1)):
        sb.put(A, "tasks", "t2", {"v": a}); run("backup", out); sb.put(A, "tasks", "t2", {"v": b_})
        ok(run("compare", out)[0] == 1, "compare: %r and %r differ" % (a, b_))

    # a backup someone cut or edited is not used
    seed(); run("backup", out)
    notes = os.path.join(out, "data", "notes.json"); whole = open(notes, "rb").read()
    d = json.loads(whole); d.pop("n00"); open(notes, "w").write(json.dumps(d))
    ok(run("compare", out)[0] == 2, "compare: a backup file that does not match the manifest is an error")
    ok(run("restore", out, "--apply")[0] == 2 and (A, "notes", "n00") in sb.docs, "restore: a damaged backup is not used")
    d = json.loads(whole); d["n00"]["text"] = "حد عدّلها"; open(notes, "w").write(json.dumps(d))
    ok(run("compare", out)[0] == 2, "compare: an edited file with the same number of rows is an error too")
    open(notes, "wb").write(whole); os.remove(os.path.join(out, "data", "files.json"))
    ok(run("compare", out)[0] == 2, "compare: a missing collection file is an error")
    ok(run("compare", os.path.join(tmp, "nothing"))[0] == 2, "compare: no backup there is an error")

    # ---------- compare: the GitHub store's data/ files against a backup
    seed(); shutil.rmtree(out); run("backup", out)
    gh = os.path.join(tmp, "gh", "data"); os.makedirs(gh)
    for col in ("tasks", "config", "events-2026-12-abc123", "files", "notes"):
        rows = {k[2]: v for k, v in sb.docs.items() if k[0] == A and k[1] == col}
        open(os.path.join(gh, col + ".json"), "w", encoding="utf8").write(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")
    open(os.path.join(gh, "trash.json"), "w").write("{}\n"); open(os.path.join(gh, "journal.json"), "w").write("")
    n0 = len(sb.reqs)
    code, log = run("compare", out, "--github", gh)
    ok(code == 0 and "PASS" in log and len(sb.reqs) == n0, "github files equal the backup: pass, without asking the server (%s)" % log[-200:])
    d = json.load(open(os.path.join(gh, "tasks.json"))); d["t2"]["title"] = SECRET + "2"; d["t9"] = {"title": SECRET}
    open(os.path.join(gh, "tasks.json"), "w").write(json.dumps(d))
    open(os.path.join(gh, "daysheet.json"), "w").write('{"2026-12-01":{"d":"2026-12-01"}}')
    os.remove(os.path.join(gh, "files.json"))
    code, log = run("compare", out, "--github", gh)
    ok(code == 1 and "t2" in log and "t9" in log and "daysheet" in log and "files" in log and SECRET not in log, "github differences: exit 1, ids and collections only")
    open(os.path.join(gh, "tasks.json"), "w").write('{"t1": {"title": "' + SECRET)
    code, log = run("compare", out, "--github", gh)
    ok(code == 2 and SECRET not in log and "tasks.json" in log, "a broken github file is an error, not a pass, and is not quoted")
    ok(run("compare", out, "--github", os.path.join(tmp, "nowhere"))[0] == 2, "a github folder that is not there is an error")
    empty = os.path.join(tmp, "empty"); os.mkdir(empty)
    ok(run("compare", out, "--github", empty)[0] == 2, "a github folder with no data files is an error")

    # ---------- restore
    seed(); shutil.rmtree(out); run("backup", out)
    wanted = {k: v for k, v in sb.docs.items() if k[0] == A}
    other = dict(sb.rows_of(B))
    def mess():
        seed(); sb.drop(A, "notes", "n01"); sb.drop(A, "files", "f1")
        sb.put(A, "tasks", "t2", {"title": "اتغيّر"}); sb.put(A, "tasks", "t-extra", {"title": "زيادة"})
    mine_now = lambda: {k: v for k, v in sb.docs.items() if k[0] == A}
    mess(); was = mine_now(); n0 = len(sb.log)
    code, log = run("restore", out)
    ok(code == 0 and mine_now() == was and not any(m in ("POST", "DELETE") and p == "/rest/v1/docs" for m, p in sb.log[n0:]), "restore without --apply writes nothing")
    ok("n01" in log and "t2" in log and "t-extra" in log and "f1" in log and SECRET not in log and "--apply" in log, "the dry run names what would change")
    code, log = run("restore", out, "--only-missing", "--apply")
    ok(code == 0 and (A, "notes", "n01") in sb.docs and sb.docs[(A, "tasks", "t2")]["title"] == "اتغيّر", "--only-missing adds lost rows and leaves changed ones (%s)" % log[-200:])
    code, log = run("restore", out, "--apply")
    ok(code == 0 and all(sb.docs.get(k) == v for k, v in wanted.items()), "--apply brings the rows back as in the backup")
    ok((A, "tasks", "t-extra") in sb.docs, "--apply alone deletes nothing")
    ok(run("restore", out, "--delete-extra")[0] == 0 and (A, "tasks", "t-extra") in sb.docs, "--delete-extra without --apply deletes nothing")
    code, log = run("restore", out, "--apply", "--delete-extra")
    ok(code == 0 and mine_now() == wanted, "--apply --delete-extra: the account equals the backup")
    ok(sb.rows_of(B) == other, "the other account is untouched")
    ok(run("compare", out)[0] == 0, "compare after restore passes")
    mess(); code, log = run("restore", out, "--col", "notes", "--apply")
    ok(code == 0 and (A, "notes", "n01") in sb.docs and (A, "files", "f1") not in sb.docs and sb.docs[(A, "tasks", "t2")]["title"] == "اتغيّر", "--col restores that collection only")
    ok(run("restore", out, "--col", "nots", "--apply")[0] == 2, "--col with a name that exists nowhere is an error")
    # an empty test account: the rehearsal
    T = sb.add_user("test@example.com", "pass-t-123")
    code, log = run("restore", out, "--apply", email="test@example.com", pw="pass-t-123")
    ok(code == 0 and {k[1:]: v for k, v in sb.docs.items() if k[0] == T} == {k[1:]: v for k, v in wanted.items()}, "restore into an empty account copies everything, under that account")
    # many rows, and a server that refuses a write
    for i in range(450): sb.put(A, "notes", "big%03d" % i, {"i": i})
    shutil.rmtree(out); run("backup", out); seed()
    sb.fail_post = True; code, log = run("restore", out, "--apply"); sb.fail_post = False
    ok(code != 0 and "Traceback" not in log and "PASS" not in log, "a refused write: error, not success")
    n0 = len(sb.log); code, log = run("restore", out, "--apply")
    posts = sum(1 for m, p in sb.log[n0:] if m == "POST" and p == "/rest/v1/docs")
    ok(posts == 3, "450 rows are written in 3 requests: %d" % posts)
    ok(code == 0 and len(sb.rows_of(A, "notes")) == 473, "450 rows go back in batches, and running it again finishes the job")
    for i in range(450): sb.drop(A, "notes", "big%03d" % i)
    shutil.rmtree(out); run("backup", out)
    for i in range(130): sb.put(A, "notes", "x%03d" % i, {"i": i})
    n0 = len(sb.log); code, log = run("restore", out, "--apply", "--delete-extra")
    ok(sum(1 for m, p in sb.log[n0:] if m == "DELETE") == 3, "130 ids go in 3 deletes")
    ok(code == 0 and len(sb.rows_of(A, "notes")) == 23, "130 extra rows are deleted in parts")

    # ---------- review, 24 Dec: folders that are not ours
    def folder(name, files):
        d = os.path.join(tmp, name)
        for rel, body in files.items():
            os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True); open(os.path.join(d, rel), "w").write(body)
        return d
    seed()
    for name, files in (("onlydata", {"data/journal.json": "{}"}), ("webapp", {"manifest.json": '{"name":"app"}', "data/x.json": "{}"}),
                        ("conflict", {"manifest.json": "<<<<<<< HEAD\n", "data/x.json": "{}"})):
        d = folder(name, files); before = tree(d); code, log = run("backup", d)
        ok(code != 0 and tree(d) == before, "%s: a folder without this tool's manifest is never replaced" % name)
    shutil.rmtree(out, ignore_errors=True); run("backup", out)
    for rel in (".DS_Store", "data/.DS_Store", "data/._tasks.json"): open(os.path.join(out, rel), "wb").write(b"\x00\x05")
    ok(run("compare", out)[0] == 0 and run("restore", out)[0] == 0 and run("backup", out)[0] == 0, "files macOS leaves behind do not break the backup")
    gh2 = folder("gh2", {"tasks.json": "{}", "._tasks.json": "\x00junk"})
    code, log = run("compare", out, "--github", gh2)
    ok(code == 1 and "._tasks" not in log, "and are not read as collections")
    open(os.path.join(out, "data", "extra.json"), "w").write("{}")
    ok(run("compare", out)[0] == 2, "an extra file in data/ is an error")
    os.remove(os.path.join(out, "data", "extra.json"))
    m = json.load(open(os.path.join(out, "manifest.json"))); m["rows"] += 1; json.dump(m, open(os.path.join(out, "manifest.json"), "w"))
    ok(run("compare", out)[0] == 2, "a manifest whose total is wrong is an error")
    shutil.rmtree(out); run("backup", out)
    ok(os.stat(out).st_mode & 0o077 == 0, "the backup folder is readable by its owner only")

    # the swap: a failure or Ctrl-C half way leaves the old backup where it was
    sys.path.insert(0, os.path.dirname(SCRIPT)); import sb_backup
    good = tree(out)
    for err in (OSError, KeyboardInterrupt):
        for fail_at in (1, 2):
            real, n = os.rename, [0]
            def rename(a, b, real=real, n=n, fail_at=fail_at, err=err):
                n[0] += 1
                if n[0] == fail_at: raise err()
                return real(a, b)
            os.rename = rename
            try: sb_backup.write_backup(out, A, {("tasks", "z"): ({"a": 1}, "s")}, False); raised = False
            except BaseException: raised = True
            finally: os.rename = real
            ok(raised and tree(out) == good and sorted(os.listdir(tmp)).count("backup") == 1, "%s at step %d of the swap: the old backup is still there" % (err.__name__, fail_at))
    ok(not [n for n in os.listdir(tmp) if n.startswith(".backup.")], "and nothing is left beside it")

    # pasted secrets with spaces or a new line, and errors that say what to do
    code, log = run("compare", out, url=URL + " \n", email=" owner@example.com\n", pw="pass-a-123\n")
    ok(code == 0, "spaces and new lines around the secrets are dropped (%s)" % log[-150:])
    code, log = run("compare", out, pw="nope")
    ok(code == 2 and "DAFTAR_SB_PASSWORD" in log, "a wrong password says which values to check")
    net["fail"] = lambda m, p: "500" if "/rest/v1/docs" in p else None
    code, log = run("compare", out); net["fail"] = None
    ok("paused" in log, "a server that fails says to check the project")
    del seen[:]; net["fail"] = lambda m, p: "302" if "/rest/v1/docs" in p else None
    code, log = run("compare", out); net["fail"] = None
    ok(code == 2 and not [1 for _, p, _ in seen if p.startswith("/elsewhere")], "a redirect is not followed, so the token goes nowhere else")

    # restore: whose backup, a refused row, a half-done write
    mess(); shutil.rmtree(out); seed(); run("backup", out)
    T2 = sb.add_user("other@example.com", "pass-o-123"); sb.put(T2, "tasks", "keep", {"title": "خاص"})
    who = dict(email="other@example.com", pw="pass-o-123")
    code, log = run("restore", out, "--delete-extra", **who)
    ok(code == 0 and "another account" in log, "the dry run says the backup is of another account")
    code, log = run("restore", out, "--apply", "--delete-extra", **who)
    ok(code == 2 and sb.rows_of(T2) == {"keep": {"title": "خاص"}}, "it is not written over another account's rows")
    code, log = run("restore", out, "--apply", "--other-account", **who)
    ok(code == 0 and len(sb.rows_of(T2, "notes")) == 23, "--other-account does it")
    ok("another account" not in run("restore", out)[1], "its own account: no such warning")

    sb.put(A, "notes", "huge", {"text": "x" * 3000}); shutil.rmtree(out); run("backup", out); seed()
    sb.drop(A, "tasks", "t2"); sb.max_row = 2000
    code, log = run("restore", out, "--apply"); sb.max_row = None
    ok(code == 2 and "huge" in log and (A, "tasks", "t2") in sb.docs and len(sb.rows_of(A, "notes")) == 23, "one refused row is named and the others are restored (%s)" % log[-200:])
    seed(); shutil.rmtree(out); run("backup", out); mess()
    net["fail"] = lambda m, p: "500" if m == "DELETE" else None
    code, log = run("restore", out, "--apply", "--delete-extra"); net["fail"] = None
    ok(code == 2 and "may already be" in log, "a failure after writing started says that rows may have changed")
    mess(); net["fail"] = lambda m, p: "lost" if m == "POST" and "/rest/v1/docs" in p else None
    code, log = run("restore", out, "--apply"); net["fail"] = None
    ok(code == 2 and "not as asked" in log, "a write the server did not keep is found by reading again")
    mess(); came = []
    def arrives(m, p):
        if m == "GET" and "select=col,id,updated_at" in p and not came: came.append(1); net["late"] = True
        elif net.pop("late", False): sb.put(A, "notes", "n01", {"text": "من الموبايل"})
    net["after"] = arrives
    code, log = run("restore", out, "--only-missing", "--apply"); net["after"] = None
    ok(sb.docs[(A, "notes", "n01")] == {"text": "من الموبايل"}, "--only-missing does not write over a row that arrived after the read")
    ok("1 rows differ and are left as they are" in log, "--only-missing says how many differ")

    # ids with quotes and backslashes are deleted, and only them
    seed(); shutil.rmtree(out); run("backup", out)
    for i in ('a"b', "c\\d", "e,f)"): sb.put(A, "notes", i, {"i": 1})
    code, log = run("restore", out, "--apply", "--delete-extra")
    ok(code == 0 and {k[1:] for k in sb.docs if k[0] == A} == {(c, i) for c, d in ((c[:-5], load(out, c[:-5])) for c in os.listdir(os.path.join(out, "data"))) for i in d}, "odd ids are deleted (%s)" % log[-200:])

    # the old and new totals are said, so a big loss is seen
    for i in range(20): sb.drop(A, "notes", "n%02d" % i)
    code, log = run("backup", out)
    ok("was 28" in log, "backup says how many rows it had before")

    ok(code == 3 and len(load(out, "notes")) == 3, "a loss of more than half is backed up and answered with its own exit code, so the night can fail (%s)" % code)
    ok(run("backup", out)[0] == 0, "and the next one, with the same rows, is a normal one")

    # ---------- the way back from a wrong restore: what the account had is kept first
    before = lambda: [n for n in os.listdir(tmp) if "before" in n]
    for n in before(): shutil.rmtree(os.path.join(tmp, n))
    seed(); shutil.rmtree(out); run("backup", out); mess(); had = dict(sb.rows_of(A, "notes")), dict(sb.rows_of(A, "tasks"))
    run("restore", out); ok(not before(), "a dry run keeps nothing")
    code, log = run("restore", out, "--apply", "--delete-extra"); kept = before()
    ok(code == 0 and len(kept) == 1 and kept[0] in log, "a restore first saves what the account had, and says where: %s" % log[-300:])
    if kept: code, log = run("restore", os.path.join(tmp, kept[0]), "--apply", "--delete-extra"); ok(code == 0 and (dict(sb.rows_of(A, "notes")), dict(sb.rows_of(A, "tasks"))) == had, "and it can be put back")
    mess(); was = dict(sb.rows_of(A, "notes")); os.chmod(tmp, 0o500); code, log = run("restore", out, "--apply"); os.chmod(tmp, 0o700)
    ok(os.geteuid() == 0 or (code == 2 and dict(sb.rows_of(A, "notes")) == was), "when it cannot be saved, nothing is written (%s)" % log[-200:])
    for k in [k for k in sb.docs if k[0] == A]: del sb.docs[k]
    n = len(os.listdir(tmp)); code, log = run("restore", out, "--apply"); ok(code == 0 and len(os.listdir(tmp)) == n, "an empty account has nothing to keep")
    ok("newest change in it: 20" in log, "a restore says how old the backup is: " + log[:200])
    # ---------- Git for Windows changes the line ends when it takes the repo down
    for f in os.listdir(os.path.join(out, "data")): p = os.path.join(out, "data", f); raw = open(p, "rb").read(); open(p, "wb").write(raw.replace(b"\n", b"\r\n"))
    ok(run("compare", out)[0] == 0, "a backup whose line ends Git changed is still whole")

    # ---------- the nightly workflow template
    y = open(TEMPLATE, encoding="utf8").read()
    ok(all("secrets.%s" % s in y for s in ("DAFTAR_SB_URL", "DAFTAR_SB_KEY", "DAFTAR_SB_EMAIL", "DAFTAR_SB_PASSWORD")), "template: the four values come from secrets")
    ok("schedule:" in y and "workflow_dispatch" in y and "sb_backup.py backup backup" in y, "template: nightly and by hand, runs the backup")
    ok("github.event.repository" not in y and "--jq .private" in y, "template: asks GitHub itself whether the repo is private; a scheduled run may not carry it")
    ok("backup-last-check" in y and "steps.b.outputs.drop" in y, "template: every night leaves a date, and a big loss fails the run after it is saved")
    ok("rebase --abort" in y and "ref: ${{ github.ref_name }}" in y, "template: a second run starts from the newest commit")
    ok("\n    if:" not in y and 'test "$PRIVATE" = true' in y, "template: in a public repo the run fails, it is not skipped in silence")
    ok("REPLACE_WITH_COMMIT_SHA" in y, "template: the script is taken at one commit the owner chooses")
    ok("git add -- backup" in y and "git add -A" not in y and "git add ." not in y, "template: commits the backup folder only")
    ok(not os.path.exists(os.path.join(S, "..", ".github", "workflows", "supabase-backup.yml")), "template: does not run in this repo")
finally:
    httpd.shutdown(); shutil.rmtree(tmp, ignore_errors=True)
print(len(fails), "failures")
