#!/usr/bin/env python3
"""Backup, restore and compare one account's rows in the Supabase `docs` table (#45). Standard library only.

  sb_backup.py backup  DIR                  write every row of the account into DIR
  sb_backup.py compare DIR                  DIR against the account
  sb_backup.py compare DIR --github DATA    the GitHub store's data/*.json against DIR (asks the server nothing)
  sb_backup.py restore DIR                  say what would change; writes nothing
  sb_backup.py restore DIR --apply          write the rows that are missing or different (--only-missing: missing only;
                                            --delete-extra: also delete rows DIR does not have; --col NAME: one collection;
                                            --other-account: DIR is of another account and this one has rows)
  sb_backup.py import DATA                  the GitHub store's data/ folder into the account (the move): say what would be copied
  sb_backup.py import DATA --apply          copy it, then compare every row (--rehearsal: into a test account, without the links to the owner's
                                            own scripts; --replace: the account has other rows, make it the same as DATA;
                                            --any-copy: DATA cannot be checked to be what is on GitHub now)

Signs in as the account (row security keeps it to its own rows) with DAFTAR_SB_URL, DAFTAR_SB_KEY (the publishable
key), DAFTAR_SB_EMAIL and DAFTAR_SB_PASSWORD from the environment.
restore --apply and import --replace first save what the account has now in a folder .before-<time>, so a wrong one can be undone.
Exit code: 0 done / no difference, 1 compare found a difference, 2 error, 3 backed up but more than half of the rows are gone. Only names, ids and counts are printed:
never a row's contents, a server's error text or a password.

DIR holds data/<collection>.json = {"<id>": data} (the GitHub store's shape), updated_at.json and manifest.json.
"""
import argparse, glob, hashlib, http.client, json, os, shutil, subprocess, sys, tempfile, time
import urllib.error, urllib.request
from urllib.parse import quote, urlsplit

PAGE = 1000          # rows asked for at once; the server may give fewer, so paging goes on until an empty answer
BATCH = 200          # rows written in one request
BATCH_BYTES = 1000000   # and about how much: a request has 60 s, also on a slow line
IDS = 50             # ids in one delete
SHOW = 40            # ids printed per collection and kind of difference
TRIES = 3            # reads of the whole account before giving up on rows that keep changing
MAX_ROW = 262144     # bytes of one row as text (docs_data_size in supabase/beta/schema.sql)
LAYOUT = {"manifest.json", "updated_at.json", "data"}

class Stop(Exception):
    """an error to show the user; its text never holds row contents"""
    def __init__(self, msg, status=None, code=None):
        super().__init__(msg); self.status, self.code = status, code

def hint(status, what):
    if what == "sign in" and status in (400, 401, 422): return ". Check DAFTAR_SB_EMAIL and DAFTAR_SB_PASSWORD (a new password has to be put there too)"
    if status == 429: return ". Too many requests: wait some minutes and run it again"
    if status is None or status >= 500: return ". Check the network, and that the Supabase project is not paused, then run it again"
    return ""

# ---------- the server
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None       # the sign-in token never goes to another address
OPENER = urllib.request.build_opener(NoRedirect)

class Account:
    def __init__(self):
        # a pasted secret often ends with a space or a new line; inside a password a space counts
        env = {k: os.environ.get("DAFTAR_SB_" + k, "") for k in ("URL", "KEY", "EMAIL", "PASSWORD")}
        env = {k: v.strip("\r\n") if k == "PASSWORD" else v.strip() for k, v in env.items()}
        missing = ["DAFTAR_SB_" + k for k, v in env.items() if not v]
        if missing: raise Stop("set these first: " + ", ".join(missing))
        self.url, self.key = env["URL"].rstrip("/"), env["KEY"]
        u = urlsplit(self.url)
        if u.scheme != "https" and u.hostname not in ("127.0.0.1", "localhost"): raise Stop("DAFTAR_SB_URL must start with https://")
        self.token = None
        j = self.call("POST", "/auth/v1/token?grant_type=password", {"email": env["EMAIL"], "password": env["PASSWORD"]}, what="sign in")
        self.token, self.uid = j["access_token"], j["user"]["id"]

    def call(self, method, path, body=None, prefer=None, what=None):
        what = what or method + " " + path.split("?")[0]
        head = {"apikey": self.key, "Content-Type": "application/json"}
        if self.token: head["Authorization"] = "Bearer " + self.token
        if prefer: head["Prefer"] = prefer
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode()
        try:
            with OPENER.open(urllib.request.Request(self.url + path, data=data, headers=head, method=method), timeout=60) as r:
                raw = r.read()
            return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            # the body can quote a row: only its short error code is read
            try: code = str(json.loads(e.read()).get("code") or "")
            except Exception: code = ""
            raise Stop("%s: the server answered %d%s" % (what, e.code, hint(e.code, what)), e.code, code) from None
        except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
            raise Stop("%s: no complete answer (%s)%s" % (what, type(e).__name__, hint(None, what))) from None
        except ValueError:
            raise Stop("%s: the answer is not JSON" % what) from None

    def sign_out(self):
        # scope=local: only this session. The default would sign the owner's phones and computers out.
        try: self.call("POST", "/auth/v1/logout?scope=local")
        except (Stop, KeyboardInterrupt): pass             # the work is done: Ctrl-C here must not turn its result into an error

    def pages(self, select):
        rows = []
        while True:
            got = self.call("GET", "/rest/v1/docs?select=%s&order=col.asc,id.asc&limit=%d&offset=%d" % (select, PAGE, len(rows)), what="reading rows")
            if not isinstance(got, list): raise Stop("reading rows: unexpected answer")
            if not got: return rows
            rows += got

    def read(self):
        """every row, as {(col, id): (data, updated_at)}. Paging by position skips or repeats rows when one is added or deleted
        meanwhile, so the ids and stamps are read once more and must be the same."""
        for _ in range(TRIES):
            rows = self.pages("col,id,data,updated_at")
            got = {(r["col"], r["id"]): (r["data"], r["updated_at"]) for r in rows}
            again = {(r["col"], r["id"]): r["updated_at"] for r in self.pages("col,id,updated_at")}
            if len(got) == len(rows) and again == {k: v[1] for k, v in got.items()}: return got
        raise Stop("the rows kept changing while they were read. Close the app and run it again")

    def write(self, rows, how):
        """returns the (col, id) the server refuses as too big. One such row fails its whole request, so the batch is halved
        until only the bad ones are left (as the app's sbInsert does)."""
        def send(part, what):
            try:
                self.call("POST", "/rest/v1/docs?on_conflict=user_id,col,id", [{"user_id": self.uid, "col": c, "id": d, "data": v} for c, d, v in part],
                          prefer="resolution=%s,return=minimal" % how, what=what)
                return []
            except Stop as e:
                if e.status != 413 and not (e.status == 400 and e.code == "23514"): raise
                if len(part) == 1: return [part[0][:2]]
                return send(part[:len(part) // 2], what) + send(part[len(part) // 2:], what)
        refused, part, size, done = [], [], 0, 0
        for row in rows + [None]:
            n = len(json.dumps(row[2], ensure_ascii=False).encode()) if row else 0
            if part and (row is None or len(part) == BATCH or size + n > BATCH_BYTES):
                refused += send(part, "writing rows %d-%d of %d" % (done + 1, done + len(part), len(rows)))
                done += len(part); part, size = [], 0
            part.append(row); size += n
        return refused

    def delete(self, col, ids):
        esc = lambda x: '"' + x.replace("\\", "\\\\").replace('"', '\\"') + '"'
        for i in range(0, len(ids), IDS):
            self.call("DELETE", "/rest/v1/docs?col=eq.%s&id=in.(%s)" % (quote(col, safe=""), quote(",".join(map(esc, ids[i:i + IDS])), safe="")), what="deleting rows of " + col)

# ---------- files
def file_name(col):
    """a collection name as a file name: nothing that leaves data/, and no two names that differ only in capitals"""
    return "".join(ch if ch in "abcdefghijklmnopqrstuvwxyz0123456789-_" else "".join("%%%02x" % b for b in ch.encode()) for ch in col) + ".json"

def text(obj): return (json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode()

def entries(d):
    """what is in a folder, without the files macOS leaves behind (.DS_Store, ._name)"""
    return {n for n in os.listdir(d) if n != ".DS_Store" and not n.startswith("._")}

def old_manifest(out):
    """the manifest of the backup already in `out`, None = nothing there. A folder is only replaced when this tool made it."""
    if not os.path.lexists(out) or (os.path.isdir(out) and not entries(out)): return None
    other = Stop("%s is not a backup this tool made (or its manifest.json is damaged). Give an empty folder, or move this one away" % out)
    if os.path.islink(out) or not os.path.isdir(out) or entries(out) - LAYOUT: raise other
    try:
        with open(os.path.join(out, "manifest.json"), "rb") as f: m = json.load(f)
    except (OSError, ValueError): raise other from None
    if not isinstance(m, dict) or m.get("format") != 1 or not m.get("user_id"): raise other
    return m

def write_backup(out, uid, rows, allow_empty):
    old = old_manifest(out)
    if old is not None:
        if old["user_id"] != uid: raise Stop("the backup in %s is of another account. Nothing changed (to start one for this account, move that folder away)" % out)
        if not rows and old.get("rows") != 0 and not allow_empty:
            raise Stop("the account reads as empty but the backup has rows. Nothing changed (--allow-empty if it really is empty)")
    cols, stamps = {}, {}
    for (col, id), (data, stamp) in rows.items():
        cols.setdefault(col, {})[id] = data; stamps.setdefault(col, {})[id] = stamp
    files = {col: text(docs) for col, docs in cols.items()}
    manifest = {"format": 1, "user_id": uid, "rows": len(rows),
                "collections": {col: {"rows": len(cols[col]), "sha256": hashlib.sha256(files[col]).hexdigest()} for col in cols}}
    # all of it is written beside the old backup, then put in its place: a stop half way leaves the old one whole
    out = os.path.abspath(out); parent = os.path.dirname(out); os.makedirs(parent, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="." + os.path.basename(out) + ".new-", dir=parent)
    aside = None
    try:
        os.mkdir(os.path.join(tmp, "data"))
        for name, body in [(os.path.join("data", file_name(c)), b) for c, b in files.items()] + [("updated_at.json", text(stamps)), ("manifest.json", text(manifest))]:
            with open(os.path.join(tmp, name), "wb") as f: f.write(body)
        if os.path.exists(out):
            aside = tempfile.mkdtemp(prefix="." + os.path.basename(out) + ".old-", dir=parent)
            os.rename(out, os.path.join(aside, "b"))
        os.rename(tmp, out)
    finally:
        # also on Ctrl-C: when the new one did not get there, the old one goes back
        if aside:
            kept = os.path.join(aside, "b")
            if os.path.exists(kept) and not os.path.exists(out): os.rename(kept, out)
            shutil.rmtree(aside, ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)
    return manifest

def read_json(path, name):
    try:
        with open(path, encoding="utf-8-sig") as f: s = f.read()
        return json.loads(s) if s.strip() else {}
    except (OSError, ValueError) as e:
        raise Stop("%s cannot be read (%s)" % (name, type(e).__name__)) from None

def read_backup(d):
    """{(col, id): data} of a backup, checked against its manifest, and the account it is of"""
    if not os.path.isfile(os.path.join(d, "manifest.json")): raise Stop("there is no backup in " + d)
    m = read_json(os.path.join(d, "manifest.json"), "manifest.json")
    if not isinstance(m, dict) or m.get("format") != 1 or not isinstance(m.get("collections"), dict): raise Stop("manifest.json is not this backup's kind")
    rows, names = {}, set()
    for col, want in m["collections"].items():
        name = file_name(col); names.add(name)
        try:
            with open(os.path.join(d, "data", name), "rb") as f: body = f.read()
        except OSError: raise Stop("the backup is not whole: data/%s is missing" % name) from None
        if hashlib.sha256(body).hexdigest() != want.get("sha256"):
            body = body.replace(b"\r\n", b"\n")               # Git for Windows writes other line ends (inside a value a line end is written \n)
        if hashlib.sha256(body).hexdigest() != want.get("sha256"):
            raise Stop("data/%s is not what the backup wrote (cut or edited). Take it again, or an earlier one from git" % name)
        for id, v in json.loads(body).items(): rows[(col, id)] = v
    there = entries(os.path.join(d, "data")) if os.path.isdir(os.path.join(d, "data")) else set()
    if there - names or len(rows) != m.get("rows"): raise Stop("the backup's files do not match manifest.json")
    return rows, m.get("user_id")

def say_age(d):
    """a nightly job can stop without a word: say how old the backup is, before it is used"""
    stamps = [s for ids in read_json(os.path.join(d, "updated_at.json"), "updated_at.json").values() for s in ids.values()]
    if stamps: print("newest change in it: %s" % str(max(stamps))[:19])

def read_github(d):
    """{(col, id): data} of the GitHub store's data folder"""
    if not os.path.isdir(d): raise Stop("there is no folder " + d)
    files = sorted(f for f in entries(d) if f.endswith(".json"))
    if not files: raise Stop("no .json files in " + d)
    rows = {}
    for f in files:
        docs = read_json(os.path.join(d, f), f)
        if not isinstance(docs, dict): raise Stop(f + " is not a collection file")
        # the store writes {} for an empty collection, so a blank file is one that git or the disk cut
        if not docs:
            with open(os.path.join(d, f), "rb") as g: blank = not g.read().strip(b"\xef\xbb\xbf \r\n\t")
            if blank: raise Stop("%s is blank: this copy of the data repo is damaged. In that repo run git checkout -- . and git pull, then run it again. If it is still blank, it is blank on GitHub: look at the file's history there" % f)
        for id, v in docs.items(): rows[(f[:-5], id)] = v
    return rows

# ---------- the move from the GitHub store
# what the owner's page uses when a section's kinds or the routine were never saved (src/js/01_core.js). They are in no data file, and the
# Supabase page starts without them (scripts/patch_beta.py), so they are written down. t_sb_import checks that they are the page's.
PAGE_KINDS = {"content": [["script", "اسكريبت"], ["shoot", "تصوير"], ["edit", "إيديت"], ["visual", "تغذية بصرية"]],
              "study": [["edit", "إيديت"], ["cyber", "سايبر"]],
              "side": [["spices", "بهارات"], ["cake", "كيك"], ["claude", "كلود والدفتر"]]}
PAGE_ROUTINE = [{"id": "ward", "t": "الورد اليومي"}, {"id": "sabah", "t": "أذكار الصباح"}, {"id": "masaa", "t": "أذكار المساء"}]

def storable(v):
    """the value without what Postgres refuses in a text (half an emoji, NUL), as sbClean in the page does"""
    if isinstance(v, str): return "".join(ch for ch in v if ch != "\0" and not "\ud800" <= ch <= "\udfff")
    if isinstance(v, list): return [storable(x) for x in v]
    if isinstance(v, dict):
        out = {storable(k): storable(x) for k, x in v.items()}
        if len(out) != len(v): raise ValueError("two field names become one")
        return out
    return v

BIG = "too big: %d bytes, and the most is %d"
def for_account(raw):
    """the GitHub rows as the account should hold them: (rows, {row: what was added or left out}, {row: why it cannot be stored})"""
    rows, notes, bad = {}, {}, {}
    for (col, id), v in raw.items():
        k = (col, id)
        if not isinstance(v, dict): bad[k] = "not a row"; continue
        if not 1 <= len(col) <= 40 or not 1 <= len(id) <= 80: bad[k] = "its name is too long or empty"; continue
        if storable(col) != col or storable(id) != id: bad[k] = "a broken character in its name"; continue
        try:
            rows[k] = storable(v); size = len(json.dumps(rows[k], ensure_ascii=False, allow_nan=False).encode())
        except ValueError as e: bad[k] = str(e) if "become" in str(e) else "a number that is not JSON"; continue
        if size > MAX_ROW: bad[k] = BIG % (size, MAX_ROW)
        elif rows[k] != v: notes[k] = "broken characters left out"
    def fill(id, new, why):
        k = ("config", id)
        if k not in bad: rows[k] = {**rows.get(k, {}), **new}; notes[k] = "; ".join(filter(None, (notes.get(k), why)))
    fill("app", {"welcomed": True, "introDone": True}, "marked as not a new user")
    kinds = rows.get(("config", "areas"), {}).get("kinds"); kinds = kinds if isinstance(kinds, dict) else {}
    missing = {c: l for c, l in PAGE_KINDS.items() if kinds.get(c) is None}
    if missing: fill("areas", {"kinds": {**kinds, **missing}}, "the page's own kinds written down: " + ", ".join(missing))
    if not rows.get(("config", "routine"), {}).get("items"): fill("routine", {"items": PAGE_ROUTINE}, "the page's own routine written down")
    return rows, notes, bad

def git(d, *a):
    """what git says in folder d, None when it fails. It never asks for a password and is not given ours."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("DAFTAR_")}
    try: r = subprocess.run(["git", "-C", d, *a], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf8", errors="replace", timeout=60, env={**env, "GIT_TERMINAL_PROMPT": "0"})
    except (OSError, subprocess.SubprocessError): return None
    return r.stdout.strip() if r.returncode == 0 else None

def source(d):
    """(the git copy DATA is in, why it may not be the notebook as it is now on GitHub). An old copy looks just like the right one, also after a git
    pull that failed, so GitHub itself is asked."""
    if not os.path.isdir(d): raise Stop("there is no folder " + d)
    top, head = git(d, "rev-parse", "--show-toplevel"), git(d, "rev-parse", "HEAD")
    if not top or not head: return None, "git could not read this folder as a copy of the data repo, so its age is unknown"
    branch = git(d, "symbolic-ref", "--short", "-q", "HEAD")
    print("GitHub data: %s, last saved change %s" % (safe(branch or "no branch"), git(d, "log", "-1", "--format=%cd", "--date=format:%Y-%m-%d %H:%M")))
    if not branch: return top, "this is an older commit, not a branch"
    if branch == "test": return top, "this is the trial copy's data (branch test), not the notebook's"
    if branch != "main": return top, "this is the branch %s, and the notebook is on main" % safe(branch)
    nb = os.path.join(top, "data")
    if not os.path.isdir(nb) or not os.path.samefile(d, nb): return top, "this is another folder of the repo: the notebook is in its data folder"
    # git status says nothing about a file it was told to ignore or skip, so the names are compared too
    known = git(d, "ls-tree", "-z", "--name-only", "HEAD", "./")
    if git(d, "status", "--porcelain", "--untracked-files=no", "--", ".") != "" or {n for n in (known or "").split("\0") if n.endswith(".json") and not n.startswith("._")} != {n for n in entries(d) if n.endswith(".json")}:
        return top, "files in it are changed or missing (git status shows most of them)"
    there = git(d, "ls-remote", "origin", "refs/heads/main")
    if there is None: return top, "GitHub could not be asked if this is the newest copy"
    if not there or there.split()[0] != head: return top, "it is not what is on GitHub now. Run git pull, and read what it answers (if it says «up to date», this copy has a change that was never sent)"
    return top, None

def say_files(rows):
    lib = sum(1 for c, _ in rows if c == "files"); items = rows.get(("config", "countdowns"), {}).get("items")
    pics = sum(1 for x in items if isinstance(x, dict) and x.get("img")) if isinstance(items, list) else 0
    say = ["%d %s%s" % (n, w, "" if n == 1 else "s") for n, w in ((lib, "library file"), (pics, "countdown picture")) if n]
    if say: print("NOT COPIED: the contents of %s. They are in files/ of the GitHub repo; only their list is copied." % " and ".join(say))
    if any(c == "daysheet" or c.startswith("events-") for c, _ in rows):
        print("COPIED BUT NOT SHOWN YET: the daily sheet and the event history. The Supabase page does not have them yet, and records no new events.")

# ---------- compare
def norm(v):
    """the same value, one spelling: keys in any order, 25.0 is 25; true is not 1"""
    def clean(x):
        if isinstance(x, float) and x.is_integer(): return int(x)
        if isinstance(x, dict): return {k: clean(y) for k, y in x.items()}
        if isinstance(x, list): return [clean(y) for y in x]
        return x
    return json.dumps(clean(v), sort_keys=True, ensure_ascii=False)

def diff(want, have):
    """(only in want, only in have, different)"""
    return (sorted(want.keys() - have.keys()), sorted(have.keys() - want.keys()),
            sorted(k for k in want.keys() & have.keys() if norm(want[k]) != norm(have[k])))

def listed(keys, labels):
    """print ids by collection; `keys` are (col, id)"""
    for keys_, label in zip(keys, labels):
        cols = {}
        for c, i in keys_: cols.setdefault(c, []).append(i)
        for c, ids in cols.items():
            more = " and %d more" % (len(ids) - SHOW) if len(ids) > SHOW else ""
            print("  %s: %s (%d): %s%s" % (safe(c), label, len(ids), ", ".join(map(safe, ids[:SHOW])), more))

def safe(s): return s if s.isprintable() else repr(s)

def counts(rows):
    n = {}
    for c, _ in rows: n[c] = n.get(c, 0) + 1
    return n

def compare(a, b, a_name, b_name):
    na, nb = counts(a), counts(b)
    print("%-32s %10s %10s" % ("collection", a_name, b_name))
    for c in sorted(set(na) | set(nb)): print("%-32s %10d %10d" % (safe(c), na.get(c, 0), nb.get(c, 0)))
    print("%-32s %10d %10d" % ("all", len(a), len(b)))
    d = diff(a, b)
    listed(d, ("only in " + a_name, "only in " + b_name, "different"))
    n = sum(map(len, d))
    print("PASS: no difference" if not n else "FAIL: %d rows differ" % n)
    return 0 if not n else 1

# ---------- commands
def signed_in(job):
    acc = Account()
    try: return job(acc)
    finally: acc.sign_out()

def cmd_backup(a):
    old = old_manifest(a.dir)                               # a wrong folder is refused before signing in
    def job(acc):
        m = write_backup(a.dir, acc.uid, acc.read(), a.allow_empty)
        for c, x in sorted(m["collections"].items()): print("%-32s %6d" % (safe(c), x["rows"]))
        was = "" if old is None else " (it was %s)" % old.get("rows")
        print("backed up %d rows in %d collections to %s%s" % (m["rows"], len(m["collections"]), a.dir, was))
        if old and not a.allow_empty and isinstance(old.get("rows"), int) and old["rows"] >= 20 and m["rows"] * 2 < old["rows"]:
            print("WARNING: more than half of the rows are gone since the last backup. This one is written; the one before is in git", file=sys.stderr)
            return 3
        return 0
    return signed_in(job)

def cmd_compare(a):
    b = read_backup(a.dir)[0]; say_age(a.dir)
    if a.github:
        want = read_github(a.github)
        # a row `import` completed or cleaned is right as it left it, and as it is in GitHub
        made, notes, _ = for_account(want)
        want.update({k: made[k] for k in notes if k in b and norm(b[k]) == norm(made[k])})
        return compare(want, b, "github", "backup")
    return signed_in(lambda acc: compare(b, {k: v[0] for k, v in acc.read().items()}, "backup", "account"))

def cmd_restore(a):
    want, whose = read_backup(a.dir); say_age(a.dir)
    def job(acc):
        now_there = acc.read(); have = {k: v[0] for k, v in now_there.items()}
        w, h = want, have
        if a.col:
            if not any(c == a.col for c, _ in list(want) + list(have)): raise Stop("no collection named %s in the backup or the account" % a.col)
            w = {k: v for k, v in want.items() if k[0] == a.col}; h = {k: v for k, v in have.items() if k[0] == a.col}
        missing, extra, changed = diff(w, h)
        kept = 0
        if a.only_missing: kept, changed = len(changed), []
        print("backup: %d rows. account: %d rows." % (len(w), len(h)))
        foreign = whose != acc.uid
        if foreign: print("NOTE: this backup is of another account than the one signed in (%s)." % safe(os.environ["DAFTAR_SB_EMAIL"].strip()))
        listed((missing, changed, extra), ("to add", "to overwrite with the backup's copy",
               "to delete" if a.delete_extra else "only in the account, left alone (--delete-extra deletes them)"))
        if kept: print("%d rows differ and are left as they are (without --only-missing they are overwritten)." % kept)
        gone = extra if a.delete_extra else []
        if not (missing or changed or gone): print("nothing to restore"); return 0
        if not a.apply:
            print("dry run: nothing was written. %d to add, %d to overwrite, %d to delete. Add --apply to do it." % (len(missing), len(changed), len(gone)))
            return 0
        if foreign and have and not a.other_account: raise Stop("this account has rows and the backup is of another one. Nothing was written (--other-account if you mean it)")
        if have:
            save_first(os.path.abspath(a.dir), acc.uid, now_there, "restore")
        try:
            # only-missing never writes over a row that appeared since the read
            refused = acc.write([(c, i, w[(c, i)]) for c, i in missing + changed], "ignore-duplicates" if a.only_missing else "merge-duplicates")
            for col in sorted({c for c, _ in gone}): acc.delete(col, [i for c, i in gone if c == col])
            now = {k: v[0] for k, v in acc.read().items()}
        except (Stop, KeyboardInterrupt) as e:
            raise Stop("%s\nSome rows may already be written or deleted. Running the same command again is safe" % (str(e) or "stopped")) from None
        wrong = [k for k in missing if k not in now] + [k for k in changed if k not in now or norm(now[k]) != norm(w[k])] + [k for k in gone if k in now]
        wrong = [k for k in wrong if k not in refused]
        if refused:
            listed((refused,), ("refused by the server as too big",))
            if not wrong: raise Stop("%d rows were refused; the rest is as asked" % len(refused))
        if wrong:
            listed((wrong,), ("still not as asked",))
            raise Stop("the account was read again and %d rows are not as asked. Close the app and run it again" % len(wrong))
        print("restored: %d added, %d overwritten, %d deleted. Checked by reading the account again." % (len(missing), len(changed), len(gone)))
        return 0
    return signed_in(job)

SCRIPT_LINKS = [("settings", "calendar"), ("settings", "sleepcal")]     # address and key of the owner's own Google scripts
def cmd_import(a):
    top, doubt = source(a.data)
    raw = read_github(a.data)
    want, notes, bad = for_account(raw)
    if a.rehearsal:
        for k in SCRIPT_LINKS:
            if want.pop(k, None) is not None: notes[k] = "left out (--rehearsal)"
    for title, what in (("completed, cleaned or left out:", notes), ("CANNOT BE STORED:", bad)):
        if what: print(title)
        for (c, i), why in sorted(what.items()): print("  %s/%s: %s" % (safe(c), safe(i), why))
    if bad:
        do = []
        if any(w.startswith("too big") for w in bad.values()): do.append("shorten or split a big one in the notebook (one in trash: bring it back first)")
        if not all(w.startswith("too big") for w in bad.values()): do.append("the others cannot be fixed in the app: they need an edit in the data file itself, so ask for help")
        raise Stop("%d rows cannot be stored. Nothing was written. To see which one it is, search for its id in %s. Then: %s. After that git pull, and run it again"
                   % (len(bad), ", ".join(sorted({"data/%s.json" % safe(c) for c, _ in bad})), "; ".join(do)))
    say_files(want)
    if SCRIPT_LINKS[0] in want: print("NOTE: the link to Google Calendar is copied too, so a meeting changed or deleted in this account changes the REAL calendar. For a test account use --rehearsal.")
    if doubt and not a.any_copy:
        if a.apply: raise Stop("%s. Nothing was written (--any-copy if you are sure this is the data you want)" % doubt)
        print("NOTE: %s. --apply will refuse it (--any-copy if you are sure this is the data you want)." % doubt)
    mail = safe(os.environ.get("DAFTAR_SB_EMAIL", "").strip()); base = os.path.abspath(top or a.data)
    def job(acc):
        print("into the account: %s" % mail)
        now_there = acc.read(); have = {k: v[0] for k, v in now_there.items()}
        missing, extra, changed = diff(want, have)
        if not (missing or extra or changed): return compare(want, have, "github", "account")
        if not a.apply:
            n = counts(want)
            for c in sorted({f[:-5] for f in entries(a.data) if f.endswith(".json")} | set(n)): print("%-32s %6d" % (safe(c), n.get(c, 0)))
        listed((changed, extra), ("different in the account", "only in the account"))
        other = ("the account %s is not empty: --replace would overwrite %d rows and DELETE %d. Is it the right account? If you already use it, do NOT use --replace: "
                 "your work in it since the copy would go. It is only for filling an account again from the start (a copy is saved first)" % (mail, len(changed), len(extra)))
        if not a.apply:
            print("dry run: nothing was written. %d rows, %d of them to add. Add --apply to do it." % (len(want), len(missing)))
            if changed or extra: print("NOTE: " + other)
            return 0
        keep = None
        if (changed or extra) and not a.replace: raise Stop("%s. Nothing was written" % other)
        if changed or extra:
            keep = save_first(base, acc.uid, now_there, "import")
            older = [k for k in sorted(glob.glob(glob.escape(base) + ".before-*")) if k != keep and saved_of(k) == acc.uid]
            if older: print("NOTE: this account was saved before, by an earlier run. If that run stopped half way and the account was not used since, undo with the first copy after it began: " + ", ".join(older))
            if {k: v[1] for k, v in acc.read().items()} != {k: v[1] for k, v in now_there.items()}:
                raise Stop("the account changed while it was being saved. Nothing was written. Close the app on every device and run it again")
        print("copying %d rows..." % len(missing + changed), flush=True)
        try:
            # only rows that are in the saved copy are ever overwritten
            refused = acc.write([(c, i, want[(c, i)]) for c, i in missing], "ignore-duplicates") + acc.write([(c, i, want[(c, i)]) for c, i in changed], "merge-duplicates")
            for col in sorted({c for c, _ in extra}): acc.delete(col, [i for c, i in extra if c == col])
            now = {k: v[0] for k, v in acc.read().items()}
        except (Stop, KeyboardInterrupt) as e:
            raise Stop("%s\nSome rows may already be written. Running the same command again is safe%s" % (str(e) or "stopped",
                       ". Keep %s: it is the account as it was before this run" % keep if keep else "")) from None
        if refused: listed((refused,), ("refused by the server as too big",))
        code = compare(want, now, "github", "account")
        if code and refused: print("The copy is not complete: the rows the server refused have to be made smaller in the notebook first. Then git pull, and run it again.")
        elif code:
            print("The copy is not complete. Rows «only in github»: run the same command again. Rows «different» or «only in account»: the app was open with this account. "
                  "Close it on every device and run it again; if it asks for --replace, that is right only when nobody has used this account yet.")
        return code
    return signed_in(job)

def saved_of(d):
    """the account a saved copy is of, None when it is not one"""
    try: return (old_manifest(d) or {}).get("user_id")
    except Stop: return None

def save_first(d, uid, rows, what):
    keep = d + ".before-" + time.strftime("%Y%m%d-%H%M%S")
    while os.path.lexists(keep): keep += "x"
    write_backup(keep, uid, rows, False)
    print("what the account has now is saved in %s. To undo this %s: restore that folder with --apply --delete-extra" % (keep, what))
    return keep

def main():
    p = argparse.ArgumentParser(description="Backup, restore and compare one Daftar account (Supabase).")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("backup"); b.add_argument("dir"); b.add_argument("--allow-empty", action="store_true"); b.set_defaults(run=cmd_backup)
    c = sub.add_parser("compare"); c.add_argument("dir"); c.add_argument("--github", metavar="DATA"); c.set_defaults(run=cmd_compare)
    r = sub.add_parser("restore"); r.add_argument("dir"); r.add_argument("--apply", action="store_true")
    g = r.add_mutually_exclusive_group(); g.add_argument("--only-missing", action="store_true"); g.add_argument("--delete-extra", action="store_true")
    r.add_argument("--col"); r.add_argument("--other-account", action="store_true"); r.set_defaults(run=cmd_restore)
    i = sub.add_parser("import"); i.add_argument("data"); i.add_argument("--apply", action="store_true"); i.add_argument("--replace", action="store_true")
    i.add_argument("--rehearsal", action="store_true"); i.add_argument("--any-copy", action="store_true"); i.set_defaults(run=cmd_import)
    a = p.parse_args()
    for s in (sys.stdout, sys.stderr): s.reconfigure(errors="backslashreplace")   # an Arabic id on a terminal that cannot show it
    try: return a.run(a)
    except Stop as e: print("ERROR: %s" % e, file=sys.stderr)
    except KeyboardInterrupt: print("ERROR: stopped", file=sys.stderr)
    except OSError as e: print("ERROR: %s: %s" % (type(e).__name__, e.strerror), file=sys.stderr)
    except Exception as e:                                   # a traceback could show a row
        tb = e.__traceback__
        while tb.tb_next: tb = tb.tb_next
        print("ERROR: unexpected %s at line %d" % (type(e).__name__, tb.tb_lineno), file=sys.stderr)
    return 2

if __name__ == "__main__":
    sys.exit(main())
