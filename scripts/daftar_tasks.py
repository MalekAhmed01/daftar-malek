#!/usr/bin/env python3
"""Add and edit the tasks of one Daftar account from the Mac (#45). Standard library only.

  daftar_tasks.py login                     once: type the account's email and password; only the session is kept, in the Keychain
  daftar_tasks.py list [--all] [--search X] open tasks (--all: done ones too)
  daftar_tasks.py show ID                   one task with its notes
  daftar_tasks.py add TITLE [--area A] [--pri red|blue|black] [--day D] [--due D] [--client C] [--notes N] [--parent ID]
  daftar_tasks.py edit ID [--title T] [--area A] [--pri P] [--day D] [--due D] [--client C] [--append-notes N | --notes N --replace-notes]
  daftar_tasks.py done ID | reopen ID
  daftar_tasks.py export DIR                tasks.json and focus.json, as the GitHub store has them (for reports)
  daftar_tasks.py logout

D is YYYY-MM-DD or "today"; "" clears it. It writes as the app does: only the fields that changed, on the row as it is now,
and again if another device saved in between. Nothing is deleted. A task tied to a project, note, video or lesson is
finished in the app, which updates the other side too. Exit code: 0 done, 2 refused or error.
"""
import argparse, base64, datetime, fcntl, getpass, json, os, random, re, ssl, subprocess, sys, tempfile, time
from urllib.parse import quote, urlsplit

# python.org's Python on a Mac has no certificates of its own; this must be set before sb_backup builds its opener
if not os.path.exists(ssl.get_default_verify_paths().cafile or "") and os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sb_backup import Account, Stop

SERVICE = ["-s", "daftar-tasks", "-a", "session"]
PAGE_URL = "https://malekahmed01.github.io/daftar-malek/"
AREAS = [["work", "شغل"], ["content", "محتوى"], ["study", "مذاكرة"], ["side", "مشاريع جانبية"], ["personal", "شخصي"]]
LINKS = ("projectId", "noteId", "videoId", "lessonOf", "book", "course")

# ---------- the session, in the Keychain
def keep(acc):
    blob = base64.b64encode(json.dumps({"url": acc.url, "key": acc.key, "refresh": acc.again}).encode()).decode()
    # through standard input, so the token is never in the list of running programs
    subprocess.run(["security", "-i"], input="add-generic-password -U %s -w %s\n" % (" ".join(SERVICE), blob), text=True, capture_output=True)
    if kept() != blob: raise Stop("the session could not be saved in the Keychain")

def kept():
    r = subprocess.run(["security", "find-generic-password", *SERVICE, "-w"], text=True, capture_output=True)
    if r.returncode == 0: return r.stdout.strip()
    if r.returncode == 44: return None      # no such item
    raise Stop("the Keychain did not answer (security exit %d). Is it locked?" % r.returncode)

def forget(): return subprocess.run(["security", "delete-generic-password", *SERVICE], capture_output=True).returncode in (0, 44)

def lock():
    """one run at a time: the token changes on every use, and two runs at once would spoil it for each other"""
    # in the home folder: TMPDIR differs between Terminal, a scheduled job and an assistant
    f = open(os.path.expanduser("~/.daftar-tasks.lock"), "w")
    fcntl.flock(f, fcntl.LOCK_EX)
    return f

def local(url): return urlsplit(url).hostname in ("127.0.0.1", "localhost")

def account(url, key):
    acc = Account.__new__(Account)       # Account() itself wants a password; here there is only a session
    acc.url, acc.key, acc.token, acc.again = url.rstrip("/"), key, None, None
    if not (urlsplit(acc.url).scheme == "https" or local(acc.url)): raise Stop("the server's address must start with https://")
    return acc

def signed_in():
    blob = kept()
    if not blob: raise Stop("not signed in. Run first: daftar_tasks.py login")
    try:
        s = json.loads(base64.b64decode(blob)); url, key, refresh = s["url"], s["key"], s["refresh"]
    except (ValueError, KeyError, TypeError): raise Stop("the saved sign-in cannot be read. Run: daftar_tasks.py login") from None
    acc = account(url, key)
    try: acc.uid = acc.enter("refresh_token", {"refresh_token": refresh})["user"]["id"]
    except Stop as e:
        if e.status in (400, 401): raise Stop("the sign-in has ended. Run: daftar_tasks.py login") from None
        raise
    keep(acc)       # the server gives a new token each time, and the old one stops working
    return acc

def server():
    url, key = os.environ.get("DAFTAR_SB_URL", "").strip(), os.environ.get("DAFTAR_SB_KEY", "").strip()
    if url and key: return url, key
    # both are public: they are in the published page
    page = subprocess.run(["curl", "-fsSL", "--max-time", "30", PAGE_URL], capture_output=True, text=True).stdout
    u, k = re.search(r"https://[a-z0-9]+\.supabase\.co", page), re.search(r"sb_publishable_[A-Za-z0-9_-]+", page)
    if not (u and k): raise Stop("could not read the server's address from " + PAGE_URL)
    return u.group(), k.group()

def login(a):
    acc = account(*server())
    ask = sys.stdin.isatty()
    email = (input("Email: ") if ask else sys.stdin.readline()).strip()
    password = getpass.getpass("Password: ") if ask else sys.stdin.readline().rstrip("\n")
    try: acc.uid = acc.enter("password", {"email": email, "password": password})["user"]["id"]
    except Stop as e:
        if e.status in (400, 401, 422): raise Stop("wrong email or password") from None
        raise
    keep(acc)
    print("signed in")

def logout(a):
    ended = False
    try:
        acc = signed_in(); acc.call("POST", "/auth/v1/logout?scope=local"); ended = True
    except Stop: pass
    if not forget(): raise Stop("the saved sign-in could not be removed from the Keychain")
    print("signed out" if ended else "removed from this Mac; the server could not be told to end the session")

# ---------- rows
def today():
    # the tests' clock: heeded only against a server on this computer
    t = local(os.environ.get("DAFTAR_SB_URL", "")) and os.environ.get("DAFTAR_TODAY")
    return t or datetime.date.today().isoformat()
def now_ms(): return int(time.time() * 1000)

def where(col, rid): return "/rest/v1/docs?col=eq.%s&id=eq.%s" % (quote(col, safe=""), quote(rid, safe=""))

def read(acc, col, rid):
    """(data, updated_at), or None when there is no such row"""
    # in.("…") as the page asks
    got = acc.call("GET", "/rest/v1/docs?col=eq.%s&id=in.(%s)&select=data,updated_at" % (quote(col, safe=""), quote('"%s"' % rid.replace('"', ""), safe="")), what="reading")
    return (got[0]["data"], got[0]["updated_at"]) if got else None

def tasks(acc): return rows(acc, "tasks")

def rows(acc, col):
    out, at = {}, 0
    while True:
        got = acc.call("GET", "/rest/v1/docs?col=eq.%s&select=id,data&order=id.asc&limit=1000&offset=%d" % (col, at), what="reading " + col)
        # an empty body is not an empty list: it must not pass for the last page
        if not isinstance(got, list): raise Stop("reading %s: unexpected answer" % col)
        if not got: return out
        out.update({r["id"]: r["data"] for r in got}); at += len(got)

def change(acc, rid, fields):
    """only these fields, on the row as it is now; read again if another device saved it in between. Returns the task as saved.
    fields can be a function of the row, for what has to be worked out from it: called again on every try"""
    for _ in range(5):
        row = read(acc, "tasks", rid)
        if not row: raise Stop("no task with this id")
        new = {**row[0], **(fields(row[0]) if callable(fields) else fields)}
        stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:
            if acc.call("PATCH", where("tasks", rid) + "&updated_at=eq.%s&select=id" % quote(row[1], safe=""),
                        {"data": new, "updated_at": stamp}, prefer="return=representation", what="saving"): return new
        except Stop as e:
            if e.status and e.status < 500: raise
            # it may be saved, with only the answer lost: a line added to the notes would be there twice after another run
            try: now = read(acc, "tasks", rid)
            except Stop: now = None
            if now and now[0] == new: return new
            if now and now[1] == row[1]: raise      # as it was: not saved
            raise Stop("%s. It may or may not be saved: look with show %s before running it again" % (e, rid)) from None
    raise Stop("the task kept changing on another device. Try again")

def create(acc, rid, data):
    """a row that is there already is left as it is, so sending it twice does no harm"""
    for again in (True, False):
        try:
            if acc.write([("tasks", rid, data)], "ignore-duplicates"): raise Stop("the server refused it as too big")
            return
        except Stop as e:
            if not again or (e.status and e.status < 500):
                raise Stop("%s. It may or may not be saved: look for the id %s with show before adding it again" % (e, rid)) from None

def one(all_, rid):
    if rid not in all_: raise Stop("no task with this id")
    return all_[rid]

# ---------- commands
def day(v):
    if v in ("", None): return v
    if v == "today": return today()
    try:
        if re.fullmatch(r"\d{4}-\d\d-\d\d", v): return datetime.date.fromisoformat(v).isoformat()
    except ValueError: pass
    raise Stop('a day is YYYY-MM-DD or "today"')

def areas(acc):
    row = read(acc, "config", "areas")
    return [x[0] for x in (row and row[0].get("list")) or AREAS]

def check_area(acc, area):
    known = areas(acc)
    if area not in known: raise Stop("unknown area (give --area). This account has: " + ", ".join(known))

def fields(acc, a):
    out = {}
    for name, most in (("title", 160), ("client", 60), ("notes", 1000), ("pri", 9)):
        v = getattr(a, name)
        if v is None: continue
        v = v if name == "notes" else v.strip()
        # refused, not cut: the app's own limits
        if len(v) > most: raise Stop("the %s is too long (at most %d characters)" % (name, most))
        out[name] = v
    if out.get("title") == "": raise Stop("the title is empty")
    if a.area is not None: check_area(acc, a.area); out["area"] = a.area
    if a.day is not None:
        out["planDate"] = day(a.day)
        if out["planDate"]: out["park"] = None      # a day unparks it, as in the app
    if a.due is not None: out["due"] = day(a.due)
    return out

def add(acc, a):
    new = fields(acc, a); new.pop("park", None); p = None
    if a.parent:
        p = one(tasks(acc), a.parent)
        if any(p.get(k) for k in ("parentId", "course", "book", "repeat", "repeatOf")): raise Stop("this task cannot have sub-tasks")
        # as in the app: the main task's, whatever was asked
        new.update(area=p.get("area") or "work", kind=p.get("kind") or "", client=p.get("client") or "", parentId=a.parent)
        new.setdefault("pri", p.get("pri") or "blue")
    elif "area" not in new: check_area(acc, "work")
    rid = "t%x%04x" % (now_ms(), random.randrange(65536))
    create(acc, rid, {"area": "work", "kind": "", "pri": "blue", "client": "", "stage": "", "due": "", "notes": "", "status": "open",
                      "planDate": "", "createdAt": now_ms(), "doneAt": None, "doneDate": None, **new})
    print("added", rid)
    if p and p.get("status") == "done": after(rid, lambda: sync(acc, a.parent), "Do not add it again: run reopen %s" % a.parent)

def in_today(t):
    """a repeating task: is it in Today now? As the page's inToday (01_core.js); its days count from Sunday"""
    due = (datetime.date.fromisoformat(today()).weekday() + 1) % 7 in ((t.get("repeat") or {}).get("days") or [])
    return today() not in (t.get("lastDone"), t.get("skip")) and (due or bool(t.get("planDate")) and t["planDate"] <= today())

def left(t):
    """what the page's fdPrep keeps (63_five_a_day.js) on a task that leaves Today: its place stays taken until midnight, so nothing comes up instead of it"""
    here = in_today(t) if t.get("repeat") else any(t.get(k) and t[k] <= today() for k in ("planDate", "due"))
    return {"out": today()} if here and t.get("status") != "done" else {}

def edit(acc, a):
    new = fields(acc, a); all_ = tasks(acc); t = one(all_, a.id)
    if not new and not a.append_notes: raise Stop("nothing to change")
    if "planDate" in new and new["planDate"] != (t.get("planDate") or "") and not t.get("repeat"):
        # as the page's ndFresh: a day chosen, or removed, on purpose starts the count of postponements again («تحتاج إلى موعد»)
        day_ = new["planDate"]
        before = (datetime.date.fromisoformat(day_) - datetime.timedelta(days=1)).isoformat() if day_ else today()
        new["ppFrom"] = min(before, today())
        if not day_ or day_ > today(): new.update(left(t))
    # a deadline is an appointment too: it takes «later» off, as in the page
    if new.get("due") and new["due"] != (t.get("due") or "") and t.get("park"): new["park"] = None
    if new.get("planDate") and t.get("stage") == "review" and t.get("status") != "done": new["stage"] = ""   # worked on again
    if t.get("repeat") and "planDate" in new:
        # `skip` keeps it out of today, whatever its day is: the page writes the two together
        if new["planDate"] == today(): new["skip"] = ""
        elif not new["planDate"] and in_today(t): new.update(left(t), skip=today())
    if t.get("parentId") and ("area" in new or "client" in new): raise Stop("a sub-task keeps its main task's area and client: edit the main task")
    if "area" in new and new["area"] != t.get("area"):
        new.update(kind="", stage="")       # both belong to the old area
    elif "area" in new: del new["area"]
    # no longer a client's work: it must not stay with no day and no status (stPrep in 59_client_status.js)
    if t.get("stage") == "review" and t.get("status") != "done" and not client_job({**t, **new}):
        new["stage"] = ""
        if not new.get("planDate"): new["planDate"] = today()
    def asked(row):
        """the notes, from the row as it is when it is saved: another device may have written some since the list was read"""
        if a.append_notes:
            notes = "\n".join(x for x in (row.get("notes"), a.append_notes) if x)
            if len(notes) > 1000: raise Stop("the notes would be too long (at most 1000 characters)")
            return {**new, "notes": notes}
        if a.notes is not None and row.get("notes") and not a.replace_notes: raise Stop("it has notes already: use --append-notes, or add --replace-notes")
        return new
    saved = change(acc, a.id, asked)
    if a.area is not None or a.client is not None:
        # every sub-task that differs from it, not only when this run changed it: an earlier run may have stopped half way
        shared = {k: saved.get(k) or "" for k in ("area", "kind", "client")}
        # the notes are saved by now: again they would be added twice, or refused
        then = "Run the command again" + (" without the notes" if a.append_notes or a.notes is not None else "")
        for i, s in all_.items():
            if s.get("parentId") == a.id and any((s.get(k) or "") != v for k, v in shared.items()): after(a.id, lambda: change(acc, i, shared), then)
    print("saved", a.id)

def after(saved, job, then="Run the command again"):
    """a second write of the same command: when it fails, say what is already saved, and what to run"""
    try: job()
    # the error's first sentence: the rest can say to run it again, which add must not
    except Stop as e: raise Stop("%s was saved, but not the task that goes with it (%s). %s, or finish it in the app" % (saved, str(e).split(". ")[0], then)) from None

def client_job(t):
    """a client's work, as the page's stJob: finishing it delivers it"""
    return (t.get("area") or "work") == "work" and bool((t.get("client") or "").strip()) and t.get("kind") != "leads" and \
        not any(t.get(k) for k in ("parentId", "repeat", "repeatOf", "course", "book"))

def before_first(acc, t):
    """the client's agreements all start later: a delivery today would be counted in none, so it is left to be delivered by hand"""
    name = lambda x: " ".join(str(x or "").split())
    ids = {i for i, c in rows(acc, "clients").items() if name(c.get("name")) == name(t.get("client"))}
    starts = [d.get("start") or "" for d in rows(acc, "deals").values() if d.get("clientId") in ids]
    return bool(starts) and all(s > today() for s in starts)

def set_done(acc, rid, t, done):
    if done:
        new = {"status": "done", "doneAt": now_ms(), "doneDate": today(), **left(t)}
        if t.get("client"): new["closedAt"] = now_ms()      # what a client's agreement counts from
        if client_job(t) and not before_first(acc, t): new["deliveredOn"] = today()      # as the page's stPrep (59_client_status.js)
    else:
        new = {"status": "open", "doneAt": None, "doneDate": None, "dropped": False, "droppedDate": None, "closeNote": ""}
        if t.get("deliveredOn"): new["deliveredOn"] = None
        # a tick taken back the same day goes back to review, a later opening is new work
        if t.get("stage") == "review" and (t.get("doneDate") or "") < today(): new.update(stage="", planDate=today())
    change(acc, rid, new)

def sync(acc, pid):
    """the main task is done exactly when all its sub-tasks are; read again, another device may have changed them"""
    all_ = tasks(acc); p = all_.get(pid)
    subs = [s for s in all_.values() if s.get("parentId") == pid]
    if not p or not subs or p.get("course") or p.get("book"): return
    every = all(s.get("status") == "done" for s in subs)
    if every == (p.get("status") == "done"): return
    if any(p.get(k) for k in LINKS) or p.get("repeat"): print("finish or reopen the main task", pid, "in the app"); return
    set_done(acc, pid, p, every); print("the main task", pid, "is now", "done" if every else "open")

def finish(acc, a, done):
    all_ = tasks(acc); t = one(all_, a.id)
    if any(t.get(k) for k in LINKS) or t.get("repeatOf"): raise Stop("this task is tied to something else in the notebook: do it in the app")
    pid = t.get("parentId")
    if (t.get("status") == "done") == done:
        if pid: sync(acc, pid)      # an earlier run may have stopped before the main task
        print("already", "done" if done else "open", a.id); return
    if done and t.get("repeat"):
        if t.get("lastDone") == today(): raise Stop("already done today")
        rest = {k: v for k, v in t.items() if k not in ("repeat", "lastDone", "skip")}
        # one copy a day by its name, as in the app: finished twice is still one
        copy = "tr-%s-%s" % (a.id, today())
        create(acc, copy, {**rest, "planDate": "", "status": "done", "doneDate": today(), "doneAt": now_ms(), "repeatOf": a.id})
        after(copy, lambda: change(acc, a.id, {"lastDone": today(), "planDate": "", **left(t)}))
    else:
        if done and any(s.get("parentId") == a.id and s.get("status") != "done" for s in all_.values()):
            raise Stop("it has open sub-tasks: finish them first")
        set_done(acc, a.id, t, done)
        if pid: after(a.id, lambda: sync(acc, pid))
    print("done" if done else "reopened", a.id)

def fold(s):
    """as the app's search (sNorm)"""
    s = re.sub("[\u064b-\u0652\u0640]", "", str(s or "").lower())
    return s.translate(str.maketrans("\u0623\u0625\u0622\u0629\u0649", "\u0627\u0627\u0627\u0647\u064a"))

def clean(s): return "".join(c if c.isprintable() else " " for c in str(s or ""))

def line(i, t):
    extra = [t.get("area"), t.get("client"), t.get("pri"), t.get("planDate") and "day " + t["planDate"], t.get("due") and "due " + t["due"],
             t.get("parentId") and "under " + t["parentId"], t.get("repeat") and "repeats",
             t.get("repeat") and t.get("lastDone") == today() and "done today", t.get("park") and "parked", t.get("notes") and "has notes"]
    return "%s [%s] %s (%s)" % (i, "x" if t.get("status") == "done" else " ", clean(t.get("title")), ", ".join(clean(x) for x in extra if x))

def listing(acc, a):
    n = 0
    for i, t in sorted(tasks(acc).items(), key=lambda x: (x[1].get("planDate") or "9999", x[0])):
        if (not a.all and t.get("status") == "done") or (a.search and fold(a.search) not in fold(t.get("title"))): continue
        print(line(i, t)); n += 1
    if not n: print("no tasks found")

def show(acc, a):
    t = one(tasks(acc), a.id)
    print(line(a.id, t))
    for x in str(t.get("notes") or "").splitlines(): print("  " + clean(x))

def export(acc, a):
    folder = os.path.realpath(a.dir)
    repo = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
    if os.path.commonpath([repo, folder]) == repo: raise Stop("that folder is inside this public code repo: choose one outside it")
    # everything is read and written aside before anything is replaced, so a failure leaves the old copy as it was
    try:
        got = {col: rows(acc, col) for col in ("tasks", "focus")}
        if not got["tasks"]: raise Stop("the account has no tasks")
    except Stop as e: raise Stop("%s. The old copy was not changed" % e) from None
    aside = {}
    try:
        os.makedirs(folder, mode=0o700, exist_ok=True)
        for col, data in got.items():
            path = os.path.join(folder, col + ".json")
            if os.path.isdir(path): raise IsADirectoryError(21, "a folder is in the way of " + col + ".json")
            fd, aside[path] = tempfile.mkstemp(dir=folder, suffix=".new")      # readable by this user only
            with os.fdopen(fd, "w", encoding="utf8") as f: json.dump(data, f, ensure_ascii=False, indent=1)
        for path, new in aside.items(): os.replace(new, path)
    except OSError as e: raise Stop("could not write in that folder (%s). Run it again: the two files may not be from the same time" % e.strerror) from None
    finally:
        for new in aside.values():
            if os.path.exists(new): os.remove(new)
    print("saved %d tasks and %d focus sessions" % (len(got["tasks"]), len(got["focus"])))

def main():
    p = argparse.ArgumentParser(prog="daftar_tasks.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("login"); sub.add_parser("logout")
    s = sub.add_parser("list"); s.add_argument("--all", action="store_true"); s.add_argument("--search")
    sub.add_parser("show").add_argument("id")
    sub.add_parser("export").add_argument("dir")
    for name in ("add", "edit"):
        s = sub.add_parser(name)
        if name == "add": s.add_argument("title"); s.add_argument("--parent")
        else:
            s.add_argument("id"); s.add_argument("--title"); s.add_argument("--append-notes"); s.add_argument("--replace-notes", action="store_true")
        for f in ("area", "day", "due", "client", "notes"): s.add_argument("--" + f)
        s.add_argument("--pri", choices=("red", "blue", "black"))
    for name in ("done", "reopen"): sub.add_parser(name).add_argument("id")
    a = p.parse_args()
    try:
        held = lock()
        if a.cmd == "login": login(a)
        elif a.cmd == "logout": logout(a)
        else:
            run = {"list": listing, "show": show, "export": export, "add": add, "edit": edit,
                   "done": lambda c, x: finish(c, x, True), "reopen": lambda c, x: finish(c, x, False)}[a.cmd]
            run(signed_in(), a)
    except Stop as e:
        print("ERROR: %s" % e, file=sys.stderr); sys.exit(2)
    except (KeyboardInterrupt, EOFError):
        print("ERROR: stopped", file=sys.stderr); sys.exit(2)

if __name__ == "__main__": main()
