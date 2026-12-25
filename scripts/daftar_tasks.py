#!/usr/bin/env python3
"""Add and edit the tasks of one Daftar account from the Mac (#45). Standard library only.

  daftar_tasks.py login                     once: type the account's email and password; only the session is kept, in the Keychain
  daftar_tasks.py list [--all] [--search X] open tasks (--all: done ones too)
  daftar_tasks.py add TITLE [--area A] [--pri red|blue|black] [--day D] [--due D] [--client C] [--notes N] [--parent ID]
  daftar_tasks.py edit ID [--title T] [--area A] [--pri P] [--day D] [--due D] [--client C] [--notes N]
  daftar_tasks.py done ID | reopen ID
  daftar_tasks.py logout

D is YYYY-MM-DD or "today"; "" clears it. It writes as the app does: only the fields that changed, on the row as it is now,
and again if another device saved in between. Nothing is deleted. A task tied to a project, note, video or lesson is
finished in the app, which updates the other side too. Exit code: 0 done, 2 refused or error.
"""
import argparse, base64, datetime, getpass, json, os, random, re, ssl, subprocess, sys, time
from urllib.parse import quote

# python.org's Python on a Mac has no certificates of its own; this must be set before sb_backup builds its opener
if not os.path.exists(ssl.get_default_verify_paths().cafile or "") and os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sb_backup import Account, Stop

SERVICE = ["-s", "daftar-tasks", "-a", "session"]
PAGE_URL = "https://malekahmed01.github.io/daftar-malek/beta/"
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
    return r.stdout.strip() if r.returncode == 0 else None

def account(url, key):
    acc = Account.__new__(Account)       # Account() itself wants a password; here there is only a session
    acc.url, acc.key, acc.token, acc.again = url.rstrip("/"), key, None, None
    if not (acc.url.startswith("https://") or re.match(r"http://(127\.0\.0\.1|localhost)[:/]", acc.url)): raise Stop("the server's address must start with https://")
    return acc

def signed_in():
    blob = kept()
    if not blob: raise Stop("not signed in. Run first: daftar_tasks.py login")
    s = json.loads(base64.b64decode(blob))
    acc = account(s["url"], s["key"])
    try: acc.uid = acc.enter("refresh_token", {"refresh_token": s["refresh"]})["user"]["id"]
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
    acc.uid = acc.enter("password", {"email": email, "password": password})["user"]["id"]
    keep(acc)
    print("signed in")

def logout(a):
    signed_in().sign_out()
    subprocess.run(["security", "delete-generic-password", *SERVICE], capture_output=True)
    print("signed out")

# ---------- rows
def today(): return os.environ.get("DAFTAR_TODAY") or datetime.date.today().isoformat()
def now_ms(): return int(time.time() * 1000)

def where(col, rid): return "/rest/v1/docs?col=eq.%s&id=eq.%s" % (quote(col, safe=""), quote(rid, safe=""))

def read(acc, col, rid):
    """(data, updated_at), or None when there is no such row"""
    # in.("…") as the page asks
    got = acc.call("GET", "/rest/v1/docs?col=eq.%s&id=in.(%s)&select=data,updated_at" % (quote(col, safe=""), quote('"%s"' % rid.replace('"', ""), safe="")), what="reading")
    return (got[0]["data"], got[0]["updated_at"]) if got else None

def tasks(acc):
    out, at = {}, 0
    while True:
        got = acc.call("GET", "/rest/v1/docs?col=eq.tasks&select=id,data&order=id.asc&limit=1000&offset=%d" % at, what="reading tasks")
        if not got: return out
        out.update({r["id"]: r["data"] for r in got}); at += len(got)

def change(acc, rid, fields):
    """only these fields, on the row as it is now; read again if another device saved it in between"""
    for _ in range(5):
        row = read(acc, "tasks", rid)
        if not row: raise Stop("no task with this id")
        stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        got = acc.call("PATCH", where("tasks", rid) + "&updated_at=eq.%s&select=id" % quote(row[1], safe=""),
                       {"data": {**row[0], **fields}, "updated_at": stamp}, prefer="return=representation", what="saving")
        if got: return
    raise Stop("the task kept changing on another device. Try again")

def create(acc, rid, data):
    """a row that is there already is left as it is"""
    acc.call("POST", "/rest/v1/docs?on_conflict=user_id,col,id", [{"user_id": acc.uid, "col": "tasks", "id": rid, "data": data}],
             prefer="resolution=ignore-duplicates,return=minimal", what="saving")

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

def fields(acc, a):
    out = {}
    if a.title is not None:
        out["title"] = a.title.strip()[:160]
        if not out["title"]: raise Stop("the title is empty")
    if a.area is not None:
        row = read(acc, "config", "areas")
        known = [x[0] for x in (row and row[0].get("list")) or AREAS]
        if a.area not in known: raise Stop("unknown area. This account has: " + ", ".join(known))
        out["area"] = a.area
    for name, key in (("pri", "pri"), ("client", "client"), ("notes", "notes")):
        if getattr(a, name) is not None: out[key] = getattr(a, name)
    if a.day is not None: out["planDate"] = day(a.day)
    if a.due is not None: out["due"] = day(a.due)
    return out

def add(acc, a):
    new = fields(acc, a)
    if a.parent:
        p = one(tasks(acc), a.parent)
        if p.get("parentId"): raise Stop("a sub-task cannot have sub-tasks")
        for k in ("area", "kind", "pri", "client"):
            if k not in new and p.get(k): new[k] = p[k]
        new["parentId"] = a.parent
    rid = "t%x%04x" % (now_ms(), random.randrange(65536))
    create(acc, rid, {"area": "work", "kind": "", "pri": "blue", "client": "", "stage": "", "due": "", "notes": "", "status": "open",
                      "planDate": "", "createdAt": now_ms(), "doneAt": None, "doneDate": None, **new})
    print("added", rid)

def edit(acc, a):
    new = fields(acc, a)
    if not new: raise Stop("nothing to change")
    change(acc, a.id, new)
    print("saved", a.id)

def set_done(acc, rid, done):
    change(acc, rid, {"status": "done", "doneAt": now_ms(), "doneDate": today()} if done else
                     {"status": "open", "doneAt": None, "doneDate": None, "dropped": False, "droppedDate": None, "closeNote": ""})

def finish(acc, a, done):
    all_ = tasks(acc); t = one(all_, a.id)
    if any(t.get(k) for k in LINKS) or t.get("repeatOf"): raise Stop("this task is tied to something else in the notebook: do it in the app")
    if (t.get("status") == "done") == done: raise Stop("it is already " + ("done" if done else "open"))
    if done and t.get("repeat"):
        if t.get("lastDone") == today(): raise Stop("already done today")
        rest = {k: v for k, v in t.items() if k not in ("repeat", "lastDone", "skip")}
        # one copy a day by its name, as in the app: finished twice is still one
        create(acc, "tr-%s-%s" % (a.id, today()), {**rest, "planDate": "", "status": "done", "doneDate": today(), "doneAt": now_ms(), "repeatOf": a.id})
        change(acc, a.id, {"lastDone": today(), "planDate": ""})
    else:
        subs = {i: s for i, s in all_.items() if s.get("parentId") == a.id}
        if done and any(s.get("status") != "done" for s in subs.values()): raise Stop("it has open sub-tasks: finish them first")
        set_done(acc, a.id, done)
        pid = t.get("parentId"); p = all_.get(pid)
        if p and not any(p.get(k) for k in LINKS):
            every = all(s.get("status") == "done" for i, s in {**all_, a.id: {**t, "status": "done" if done else "open"}}.items() if s.get("parentId") == pid)
            if every != (p.get("status") == "done"): set_done(acc, pid, every); print("the main task", pid, "is now", "done" if every else "open")
    print("done" if done else "reopened", a.id)

def show(acc, a):
    for i, t in sorted(tasks(acc).items(), key=lambda x: (x[1].get("planDate") or "9999", x[0])):
        if not a.all and t.get("status") == "done": continue
        if a.search and a.search not in (t.get("title") or ""): continue
        extra = [t.get("area"), t.get("client"), t.get("planDate") and "day " + t["planDate"], t.get("due") and "due " + t["due"],
                 t.get("parentId") and "under " + t["parentId"]]
        print("%s [%s] %s (%s)" % (i, "x" if t.get("status") == "done" else " ", t.get("title"), ", ".join(x for x in extra if x)))

def main():
    p = argparse.ArgumentParser(prog="daftar_tasks.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("login"); sub.add_parser("logout")
    s = sub.add_parser("list"); s.add_argument("--all", action="store_true"); s.add_argument("--search")
    for name in ("add", "edit"):
        s = sub.add_parser(name)
        if name == "add": s.add_argument("title"); s.add_argument("--parent")
        else: s.add_argument("id"); s.add_argument("--title")
        for f in ("area", "day", "due", "client", "notes"): s.add_argument("--" + f)
        s.add_argument("--pri", choices=("red", "blue", "black"))
    for name in ("done", "reopen"): sub.add_parser(name).add_argument("id")
    a = p.parse_args()
    try:
        if a.cmd == "login": login(a)
        elif a.cmd == "logout": logout(a)
        else:
            run = {"list": show, "add": add, "edit": edit, "done": lambda c, x: finish(c, x, True), "reopen": lambda c, x: finish(c, x, False)}[a.cmd]
            run(signed_in(), a)
    except Stop as e:
        print("ERROR: %s" % e, file=sys.stderr); sys.exit(2)

if __name__ == "__main__": main()
