#!/usr/bin/env python3
"""Backup, restore and compare one account in Supabase: its rows in the `docs` table and its files in Storage (#45). Standard library only.

  sb_backup.py backup  DIR                  write every row and file of the account into DIR
  sb_backup.py compare DIR                  DIR against the account
  sb_backup.py compare DIR --github DATA    the GitHub store's data/*.json, and files/ beside it, against DIR (no sign-in; it asks GitHub if DATA is the newest copy)
  sb_backup.py restore DIR                  say what would change; writes nothing
  sb_backup.py restore DIR --apply          write the rows that are missing or different, and the files they name (--only-missing: missing only;
                                            --delete-extra: also delete what DIR does not have; --col NAME: one collection;
                                            --other-account: DIR is of another account and this one has rows)
  sb_backup.py import DATA                  the GitHub store's data/ folder, and files/ beside it, into the account (the move): say what would be copied
  sb_backup.py import DATA --apply          copy it, then compare every row and file (--rehearsal: into a test account, without the links to the owner's
                                            own scripts; --replace: the account has other rows, make it the same as DATA;
                                            --any-copy: DATA cannot be checked to be what is on GitHub now)

Signs in as the account (row security keeps it to its own rows) with DAFTAR_SB_URL, DAFTAR_SB_KEY (the publishable
key), DAFTAR_SB_EMAIL and DAFTAR_SB_PASSWORD from the environment.
restore --apply and import --replace first save what the account has now in a folder .before-<time>, so a wrong one can be undone.
Exit code: 0 done / no difference, 1 compare found a difference, 2 error, 3 backed up, but look at it: more than half of the rows are gone, or a file could not be read.
Only names, ids and counts are printed: never a row's contents, a server's error text or a password.

DIR holds data/<collection>.json = {"<id>": data} (the GitHub store's shape), files/<sha256> (a file's contents), updated_at.json and manifest.json, which
has a hash for each collection and file. No "files" in the manifest: the backup has the rows only (as all did before files were kept).
"""
import argparse, glob, hashlib, http.client, io, json, os, re, shutil, subprocess, sys, tempfile, time, unicodedata
import urllib.error, urllib.request
from urllib.parse import quote, urlsplit

PAGE = 1000          # rows asked for at once; the server may give fewer, so paging goes on until an empty answer
BATCH = 200          # rows written in one request
BATCH_BYTES = 1000000   # and about how much: a request has 60 s, also on a slow line
IDS = 50             # ids in one delete
SHOW = 40            # ids printed per collection and kind of difference
TRIES = 3            # reads of the whole account before giving up on rows that keep changing
MAX_ROW = 262144     # bytes of one row as text (docs_data_size in supabase/beta/schema.sql)
BUCKET = "notebook"  # supabase/beta/storage.sql. A file's name there is <user id>/<path>, and <path> is what the row holds
MAX_FILE = 20971520  # its limit for one file, which is the page's too (F_MAX in src/js/06_markdown_journal.js)
LAYOUT = {"manifest.json", "updated_at.json", "data", "files"}

class Stop(Exception):
    """an error to show the user; its text never holds row contents"""
    def __init__(self, msg, status=None, code=None):
        super().__init__(msg); self.status, self.code = status, code

class Late(Stop):
    """GitHub has a newer notebook than the one that was copied"""

class NoList(Stop):
    """Storage did not give the list of files"""

def reason(e): return (e.strerror if isinstance(e, OSError) else str(e)) or "stopped"        # an OSError's own text can hold a file's name

def hint(status, what):
    if what == "sign in" and status in (400, 401, 422): return ". Check DAFTAR_SB_EMAIL and DAFTAR_SB_PASSWORD (a new password has to be put there too)"
    if status in (401, 403) and what != "sign in": return ". The sign-in may have run out: run the same command again"
    if status == 402: return ". The project is over a limit of its Supabase plan (see Usage in its dashboard)"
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
        self.uid = self.enter("password", {"email": env["EMAIL"], "password": env["PASSWORD"]})["user"]["id"]

    def enter(self, how, body):
        """a session lasts about an hour, and hundreds of files on a slow line can take longer: at three quarters of it send() asks for the next part"""
        self.token = None
        j = self.call("POST", "/auth/v1/token?grant_type=" + how, body, what="sign in")
        self.token, self.again, self.until = j["access_token"], j.get("refresh_token"), time.time() + (j.get("expires_in") or 3600) * 0.75
        return j

    def send(self, method, path, data, head, what):
        """the bytes of the answer"""
        if self.token and self.again and time.time() >= self.until: self.enter("refresh_token", {"refresh_token": self.again})
        head = {"apikey": self.key, **head}
        if self.token: head["Authorization"] = "Bearer " + self.token
        try:
            with OPENER.open(urllib.request.Request(self.url + path, data=data, headers=head, method=method), timeout=60) as r: return r.read()
        except urllib.error.HTTPError as e:
            # the body can quote a row: only its short error code is read, and the status, because Storage answers 400 to everything with the real one inside
            code, status = "", e.code
            try: j = json.loads(e.read()); code = str(j.get("code") or ""); status = int(j.get("statusCode") or status)
            except Exception: pass
            raise Stop("%s: the server answered %d%s" % (what, status, hint(status, what)), status, code) from None
        except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
            raise Stop("%s: no complete answer (%s)%s" % (what, type(e).__name__, hint(None, what))) from None

    def call(self, method, path, body=None, prefer=None, what=None):
        what = what or method + " " + path.split("?")[0]
        raw = self.send(method, path, None if body is None else json.dumps(body, ensure_ascii=False).encode(),
                        {"Content-Type": "application/json", **({"Prefer": prefer} if prefer else {})}, what)
        try: return json.loads(raw) if raw else None
        except ValueError: raise Stop("%s: the answer is not JSON" % what) from None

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

    # ----- files. Storage calls them objects; "path" is a name without the account's folder
    def folder(self, under=""):
        """{path: (size, when it was written)} of everything in one folder and the folders in it"""
        got, at = {}, 0
        while True:
            part = self.call("POST", "/storage/v1/object/list/" + BUCKET, {"prefix": self.uid + "/" + under, "limit": PAGE, "offset": at,
                                                                           "sortBy": {"column": "name", "order": "asc"}}, what="reading the list of files")
            if not isinstance(part, list): raise Stop("reading the list of files: unexpected answer")
            if not part: return got
            at += len(part)
            for x in part:
                if x.get("id") is None: got.update(self.folder(under + x["name"] + "/"))       # a folder
                else: got[under + x["name"]] = ((x.get("metadata") or {}).get("size"), x.get("updated_at"))

    def files(self):
        """every file of the account. Like read(): the list comes in pages, so it must be the same twice"""
        try:
            got = self.folder()
            for _ in range(TRIES):
                again = self.folder()
                if again == got: return got
                got = again
        except Stop as e: raise NoList(str(e), e.status, e.code) from None
        raise NoList("the files kept changing while they were listed. Close the app and run it again")

    def snapshot(self):
        """rows and files that fit together. An edited file gets a new name and the old one is deleted, so one saved between the two reads looks
        lost. Read again: what is still missing is really gone."""
        lost = None
        for _ in range(TRIES):
            rows, files = self.read(), self.files()
            was, lost = lost, named(data_of(rows)).keys() - files.keys()
            if not lost or lost == was: break
        return rows, files

    def url_of(self, path): return "%s/%s/%s" % (BUCKET, self.uid, quote(path))

    def get_file(self, path):
        """its bytes, None = there is no such file. One failed answer of hundreds does not throw the others away."""
        for n in range(TRIES):
            try: return self.send("GET", "/storage/v1/object/authenticated/" + self.url_of(path), None, {}, "reading " + safe(path))
            except Stop as e:
                if e.status == 404: return None
                if n == TRIES - 1 or (e.status and e.status < 500): raise
                time.sleep(n + 1)

    def hashes(self, files, paths):
        """{path: sha256} of what the server really gives for `paths`; one that it cannot give is not in it"""
        todo, out = sorted(files.keys() & set(paths)), {}
        if todo: print("downloading %d files to check them, %s..." % (len(todo), size_of(sum(files[p][0] or 0 for p in todo))), flush=True)
        for p in counted(todo, "checked"):
            body = self.get_file(p)
            if body is not None: out[p] = sha256(body)
        return out

    def put_file(self, path, body):
        """A name is written once (there is no update policy). One that is there already is left: reading the file again tells if it is the same."""
        try:      # sent in small parts, so the 60 seconds are for each part and not for a whole file on a slow line
            self.send("POST", "/storage/v1/object/" + self.url_of(path), io.BytesIO(body), {"Content-Type": "application/octet-stream", "Content-Length": str(len(body))}, "writing " + safe(path))
        except Stop as e:
            if e.status == 409: return
            if e.status == 404 or e.code == "AccessDenied": raise Stop("this project has no place for files yet: run supabase/beta/storage.sql in Supabase > SQL Editor") from None
            if e.status == 413: raise Stop("%s is refused by the server as too big (%d bytes): in Supabase > Storage > Settings the limit must be 20 MB or more" % (safe(path), len(body))) from None
            raise

    def drop_files(self, paths):
        for i in range(0, len(paths), IDS):
            self.call("DELETE", "/storage/v1/object/" + BUCKET, {"prefixes": [self.uid + "/" + p for p in paths[i:i + IDS]]}, what="deleting files")

PICTURE = "files/cdn/%s.jpg"
def pictures(rows):
    """[(card id, img)] of the countdown cards with a picture of their own, by the page's rule (cdnPhoto in src/js/29_countdown.js)"""
    v = rows.get(("config", "countdowns")); items = v.get("items") if isinstance(v, dict) else None
    return [(str(x.get("id")), x["img"]) for x in items if isinstance(x, dict) and x.get("bg") == "photo" and isinstance(x.get("img"), str)
            and re.fullmatch("[a-z0-9]{6,40}", x["img"])] if isinstance(items, list) else []

def named(rows):
    """{path: the rows that name this file}"""
    out = {}
    for (c, i), v in rows.items():
        if c == "files" and isinstance(v, dict) and v.get("path") and isinstance(v["path"], str): out.setdefault(v["path"], []).append((c, i))
    for _, img in pictures(rows): out.setdefault(PICTURE % img, []).append(("config", "countdowns"))
    for (c, i), v in rows.items():
        # pictures written into a note or a journal day (src/js/50_watch.js)
        if c in ("notes", "journal", "trash"):
            for p in re.findall(r"\(file:(files/pics/[a-z0-9]+\.jpg)\)", json.dumps(v)): out.setdefault(p, []).append((c, i))
    return out

def data_of(rows): return {k: v[0] for k, v in rows.items()}       # read() gives (data, updated_at)

def without_file(rows, there):
    """the rows that name a file which is not `there`"""
    return sorted({k for p, ks in named(rows).items() if p not in there for k in ks})

def counted(todo, word):
    """the same things, and a line every 10 seconds"""
    t = time.time()
    for n, x in enumerate(todo, 1):
        yield x
        if time.time() - t > 10: t = time.time(); print("  %d of %d files %s" % (n, len(todo), word), flush=True)

def sha256(body): return hashlib.sha256(body).hexdigest()
def size_of(n): return "%.1f MB" % (n / 1048576) if n >= 104858 else "%.1f KB" % (n / 1024)

# ---------- folders on this computer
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

def whole(body, sha):
    """what the backup wrote, None = it was cut or edited. Git for Windows writes other line ends (inside a value a line end is written \\n)"""
    unix = body.replace(b"\r\n", b"\n")
    for b in (body, unix, unix.replace(b"\n", b"\r\n")):
        if sha256(b) == sha: return b

def kept_file(d, sha):
    """a file's contents in the backup in d, None = missing or damaged"""
    try:
        with open(os.path.join(d, "files", sha), "rb") as f: return whole(f.read(), sha)
    except OSError: return None

def files_of(m):
    """the files in a manifest, None = it has the rows only"""
    f = m.get("files")
    if f is None: return None
    if not isinstance(f, dict) or not all(isinstance(x, dict) and re.fullmatch("[0-9a-f]{64}", str(x.get("sha256"))) and isinstance(x.get("size"), int) for x in f.values()):
        raise Stop("manifest.json is damaged: its list of files is not what the backup wrote")
    return f

def write_backup(out, uid, rows, allow_empty, files=None, get=None, near=None, strict=False):
    """files: {path: (size, written at)}, None = not known; get(path) gives the bytes, None = there are none, or Stop. What `near`, an earlier backup, already has is not
    downloaded again: a month of nights would use up the free plan's traffic. A file that a row names and the account cannot give now stays as `near` has it, because that
    may be the last copy, and is in the manifest's «missing». strict: a failed answer stops it (what is saved here is about to be deleted)."""
    old = old_manifest(out)
    if old is not None:
        if old["user_id"] != uid: raise Stop("the backup in %s is of another account. Nothing changed (to start one for this account, move that folder away)" % out)
        if not rows and old.get("rows") != 0 and not allow_empty:
            raise Stop("the account reads as empty but the backup has rows. Nothing changed (--allow-empty if it really is empty)")
    cols, stamps = {}, {}
    for (col, id), (data, stamp) in rows.items():
        cols.setdefault(col, {})[id] = data; stamps.setdefault(col, {})[id] = stamp
    texts = {col: text(docs) for col, docs in cols.items()}
    manifest = {"format": 1, "user_id": uid, "rows": len(rows),
                "collections": {col: {"rows": len(cols[col]), "sha256": sha256(texts[col])} for col in cols}}
    try: had = near and old_manifest(near) or {}
    except Stop: had = {}
    gone = had.get("missing") or []
    try: had = files_of(had) if had.get("user_id") == uid else None
    except Stop: had = None
    need, failed = named(data_of(rows)), 0
    if files is not None or had is not None: manifest.update(files={}, missing=[])
    if files is None: todo, need = had or {}, had or {}                   # not known: everything stays as it was
    else: todo = files.keys() | need.keys()
    # all of it is written beside the old backup, then put in its place: a stop half way leaves the old one whole
    out = os.path.abspath(out); parent = os.path.dirname(out); os.makedirs(parent, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="." + os.path.basename(out) + ".new-", dir=parent)
    aside = None
    try:
        os.mkdir(os.path.join(tmp, "data"))
        os.mkdir(os.path.join(tmp, "files"))
        for p in counted(sorted(todo), "saved"):
            size, at = (files or {}).get(p, (None, None)); h = (had or {}).get(p); body = None
            if at and h and (h["size"], h.get("at")) == (size, at): body = kept_file(near, h["sha256"])
            if body is None and p in (files or {}) and failed < TRIES:      # after three that fail Storage is not asked again: each one takes minutes
                try: body = get(p)
                except Stop as e:
                    if strict: raise
                    failed += 1; print("WARNING: %s" % e, file=sys.stderr)
            if body is None:
                manifest["missing"].append(p)
                body, at = h and p in need and kept_file(near, h["sha256"]), h and h.get("at")
                if not isinstance(body, bytes): continue
            manifest["files"][p] = {"size": len(body), "sha256": sha256(body), "at": at}
            with open(os.path.join(tmp, "files", sha256(body)), "wb") as f: f.write(body)
        if files is None and had is not None: manifest["missing"] = gone
        if not manifest.get("files"): os.rmdir(os.path.join(tmp, "files"))
        for name, body in [(os.path.join("data", file_name(c)), b) for c, b in texts.items()] + [("updated_at.json", text(stamps)), ("manifest.json", text(manifest))]:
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
    """{(col, id): data} of a backup, checked against its manifest, the account it is of, and {path: {size, sha256}} (None: it was made before files were kept)"""
    if not os.path.isfile(os.path.join(d, "manifest.json")): raise Stop("there is no backup in " + d)
    m = read_json(os.path.join(d, "manifest.json"), "manifest.json")
    if not isinstance(m, dict) or m.get("format") != 1 or not isinstance(m.get("collections"), dict): raise Stop("manifest.json is not this backup's kind")
    rows, names = {}, set()
    for col, want in m["collections"].items():
        name = file_name(col); names.add(name)
        try:
            with open(os.path.join(d, "data", name), "rb") as f: body = f.read()
        except OSError: raise Stop("the backup is not whole: data/%s is missing" % name) from None
        body = whole(body, want.get("sha256"))
        if body is None:
            raise Stop("data/%s is not what the backup wrote (cut or edited). Take it again, or an earlier one from git" % name)
        for id, v in json.loads(body).items(): rows[(col, id)] = v
    there = entries(os.path.join(d, "data")) if os.path.isdir(os.path.join(d, "data")) else set()
    files = files_of(m); shas = {x["sha256"] for x in (files or {}).values()}
    kept = entries(os.path.join(d, "files")) if os.path.isdir(os.path.join(d, "files")) else set()
    if there - names or kept - shas or len(rows) != m.get("rows"): raise Stop("the backup's files do not match manifest.json")
    for p, x in (files or {}).items():
        if kept_file(d, x["sha256"]) is None:
            raise Stop("%s is missing in the backup, or not what it wrote (files/%s). Take it again, or an earlier one from git" % (safe(p), x["sha256"]))
    if files is None: print("NOTE: this backup has the rows only, no files.")
    return rows, m.get("user_id"), files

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

class Found:
    """a file of the data repo that a row names"""
    def __init__(self, disk, body): self.disk, self.sha256, self.size = disk, sha256(body), len(body)

def root_of(d):
    """what a row's path starts from: the folder that has data/ and files/, else the repo's own"""
    here = os.path.dirname(os.path.abspath(d))
    return here if os.path.isdir(os.path.join(here, "files")) else git(d, "rev-parse", "--show-toplevel") or here

def github_files(rows, base):
    """The files the rows name, in files/ of the data repo's own folder: ({its path in the account: Found}, {row: why it has no file}, the files no row names,
    {path in the repo: git's own hash of what is on the disk}). The rows of the library get the new path: Storage refuses Arabic letters in a name, and with
    the contents' hash in it a run that stopped goes on where it was."""
    root = os.path.join(base, "files")
    found, bad, blobs, used = {}, {}, {}, set()
    def look(path):
        full = os.path.join(base, *path.split("/"))
        if not path.startswith("files/") or not os.path.realpath(full).startswith(os.path.realpath(root) + os.sep): raise ValueError("it names no file in files/")
        used.add(unicodedata.normalize("NFC", path))                    # a Mac may give the name of the same file in other letters
        try:
            with open(full, "rb") as f: body = f.read()
        except OSError: raise ValueError("its file is not in files/ of this copy") from None
        if len(body) > MAX_FILE: raise ValueError(BIG % (len(body), MAX_FILE))
        blobs[path] = hashlib.sha1(b"blob %d\0" % len(body) + body).hexdigest()
        return Found(full, body)
    for k, v in list(rows.items()):
        if k[0] != "files": continue
        try: one = look(v["path"] if isinstance(v.get("path"), str) else "")
        except ValueError as e: bad[k] = str(e); continue
        name = k[1] if re.fullmatch("[A-Za-z0-9_-]+", k[1]) else "x" + sha256(k[1].encode())[:20]
        new = "files/%s-%s" % (name, one.sha256[:32]); found[new] = one; rows[k] = {**v, "path": new}
    for card, img in pictures(rows):
        try: found[PICTURE % img] = look(PICTURE % img)
        except ValueError as e: bad[("config", "countdowns: card %s, picture %s" % (card, img))] = str(e)
    for path in named(rows):                                            # pictures written into notes and the journal
        if not path.startswith("files/pics/"): continue
        try: found[path] = look(path)
        except ValueError as e: bad[("notes", "picture %s" % path)] = str(e)
    loose = []
    for b, _, names in os.walk(root):
        for n in entries(b) & set(names):
            p = "/".join(["files", *os.path.relpath(os.path.join(b, n), root).split(os.sep)])
            if unicodedata.normalize("NFC", p) not in used: loose.append(p)
    return found, bad, sorted(loose), blobs

def git(d, *a):
    """what git says in folder d, None when it fails. It never asks for a password and is not given ours."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("DAFTAR_")}
    try: r = subprocess.run(["git", "-C", d, *a], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf8", errors="replace", timeout=60, env={**env, "GIT_TERMINAL_PROMPT": "0"})
    except (OSError, subprocess.SubprocessError): return None
    return r.stdout.strip() if r.returncode == 0 else None

def on_github(d):
    """the last commit of main on GitHub, None when it could not be asked"""
    there = git(d, "ls-remote", "origin", "refs/heads/main")
    return None if there is None else (there.split() or [""])[0]

OLD_COPY = "it is not what is on GitHub now. Run git pull, and read what it answers (if it says «up to date», this copy has a change that was never sent)"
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
    now = on_github(d)
    if now is None: return top, "GitHub could not be asked if this is the newest copy"
    if now != head: return top, OLD_COPY
    return top, None

def changed_files(top, blobs):
    """the files whose bytes are not the ones in git's last commit. git status can miss one (told to ignore it, or other line ends)"""
    tree = dict(reversed(x.split("\t", 1)) for x in (git(top, "ls-tree", "-r", "-z", "HEAD", "--", "files") or "").split("\0") if x)
    return sorted(p for p, h in blobs.items() if tree.get(p, "").split(" ")[-1] != h)

def say_files(rows, found):
    lib = sum(1 for c, _ in rows if c == "files")
    notes = sum(1 for p in found if p.startswith("files/pics/"))
    say = ["%d %s%s" % (n, w, "" if n == 1 else "s") for n, w in ((lib, "library file"), (len(found) - lib - notes, "countdown picture"), (notes, "note picture")) if n]
    if say: print("files: %s, %s in all." % (" and ".join(say), size_of(sum(f.size for f in found.values()))))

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

def compare(a, b, a_name, b_name, fa=None, fb=None, listed_b=(), late=False):
    """rows a and b; fa and fb are {path: sha256} of the files that are really there, None = not known. listed_b: every path b has. A file no row names is said, and is no
    difference: nobody can open it. late: a is old already, so the same is no PASS."""
    na, nb = counts(a), counts(b)
    print("%-32s %10s %10s" % ("collection", a_name, b_name))
    for c in sorted(set(na) | set(nb)): print("%-32s %10d %10d" % (safe(c), na.get(c, 0), nb.get(c, 0)))
    print("%-32s %10d %10d" % ("all", len(a), len(b)))
    d = diff(a, b)
    listed(d, ("only in " + a_name, "only in " + b_name, "different"))
    n = sum(map(len, d)); f, lost, na, nb = ([], [], []), [], named(a), named(b)
    if fa or fb: print("%-32s %10s %10s" % ("files (contents)", *("?" if x is None else len(x.keys() & y.keys()) for x, y in ((fa, na), (fb, nb)))))
    if fb is not None: lost = without_file(b, fb)
    if fa is not None and fb is not None: f = diff({p: h for p, h in fa.items() if p in na}, {p: h for p, h in fb.items() if p in nb})
    listed([[("files", p) for p in x] for x in f], ("contents only in " + a_name, "contents only in " + b_name, "contents different"))
    listed((lost,), ("rows whose file is missing in " + b_name,))
    listed(([("files", p) for p in sorted(set(listed_b) - nb.keys())],), ("in %s, but no row names them" % b_name,))
    bad = ["%d %s" % (x, w) for x, w in ((n, "rows differ"), (sum(map(len, f)), "files differ"), (len(lost), "rows have no file")) if x]
    blind = "" if fa is not None and fb is not None or not (na or nb) else ". The files were NOT compared"
    print("FAIL: " + ", ".join(bad) if bad else "the same, but there is something newer" if late else "PASS: no difference" + (" in the rows" + blind if blind else ""))
    return 1 if bad else 0

# ---------- commands
def signed_in(job):
    acc = Account()
    try: return job(acc)
    finally: acc.sign_out()

def cmd_backup(a):
    old = old_manifest(a.dir)                               # a wrong folder is refused before signing in
    def job(acc):
        down = None
        try: rows, files = acc.snapshot()
        except NoList as e: rows, files, down = acc.read(), None, e       # the rows are saved whatever happens to the files
        m = write_backup(a.dir, acc.uid, rows, a.allow_empty, files, acc.get_file, a.dir)
        for c, x in sorted(m["collections"].items()): print("%-32s %6d" % (safe(c), x["rows"]))
        was = "" if old is None else " (it was %s)" % old.get("rows")
        kept = m.get("files") or {}
        if kept: print("files: %d, %s" % (len(kept), size_of(sum(x["size"] for x in kept.values()))))
        print("backed up %d rows in %d collections to %s%s" % (m["rows"], len(m["collections"]), a.dir, was))
        gone, code = m.get("missing") or [], 0
        if down: print("WARNING: only the rows are new in this backup, the files are as they were in the last one. %s" % down, file=sys.stderr); code = 3
        elif gone:
            print("WARNING: %d files could not be read from the account. Of these, %d are still in this backup from an earlier one: restore %s --only-missing --apply puts them back"
                  % (len(gone), len([p for p in gone if p in kept]), a.dir), file=sys.stderr)
            listed(([("files", p) for p in gone],), ("missing in the account",))
            if set(gone) - set((old or {}).get("missing") or []): code = 3      # once: a job that fails every night for the same file would hide the next loss
        if old and not a.allow_empty and isinstance(old.get("rows"), int) and old["rows"] >= 20 and m["rows"] * 2 < old["rows"]:
            print("WARNING: more than half of the rows are gone since the last backup. This one is written; the one before is in git", file=sys.stderr)
            code = 3
        return code
    return signed_in(job)

def cmd_compare(a):
    b, _, kept = read_backup(a.dir); say_age(a.dir)
    kept = None if kept is None else {p: x["sha256"] for p, x in kept.items()}
    if a.github:
        doubt = source(a.github)[1]; want = read_github(a.github)
        # a row `import` completed or cleaned is right as it left it, and as it is in GitHub
        made, notes, _ = for_account(want); found, nofile, _, _ = github_files(made, root_of(a.github))
        if nofile: print("rows in github without a file:")
        for (c, i), why in sorted(nofile.items()): print("  %s/%s: %s" % (safe(c), safe(i), why))
        want.update({k: made[k] for k in made if (k in notes or k[0] == "files") and k in b and norm(b[k]) == norm(made[k])})
        code = compare(want, b, "github", "backup", {p: f.sha256 for p, f in found.items()}, kept, kept or (), late=doubt == OLD_COPY)
        if doubt: print("NOTE: " + doubt)
        return 1 if doubt == OLD_COPY else code          # an edit that reached GitHub since is not in this answer
    def job(acc):
        rows, files = acc.snapshot(); rows = data_of(rows)
        there = dict.fromkeys(files) if kept is None else acc.hashes(files, named(rows))      # nothing to compare the contents with: the list is enough
        return compare(b, rows, "backup", "account", kept, there, files)
    return signed_in(job)

def cmd_restore(a):
    want, whose, saved = read_backup(a.dir); say_age(a.dir)
    def job(acc):
        with_files = a.col in (None, "files", "config", "notes", "journal", "trash")                   # tasks can be restored while Storage is down
        now_there, files = acc.snapshot() if with_files else (acc.read(), None); have = data_of(now_there)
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
        # the files: what the rows will name when this is done, and all of them when the whole account goes back
        cut = set(gone); after = {**{k: v for k, v in have.items() if k not in cut}, **{k: w[k] for k in missing + changed}}
        need, whole_account, left = named(after), not (a.col or a.only_missing), named({k: have[k] for k in gone})
        scope = {k: v for k, v in after.items() if not a.col or k[0] == a.col}; asked = named(scope)
        put, spare, hurt, lost, there = [], [], [], [], files or {}
        if with_files:
            asked = [p for p in saved or {} if whole_account or p in asked]
            got = acc.hashes(files, asked)
            # a name is written once, so other contents under it are damage. --only-missing puts back only what cannot be read at all
            hurt = sorted(p for p in asked if p in files and got.get(p) != saved[p]["sha256"] and not (a.only_missing and p in got))
            put = sorted([p for p in asked if p not in files] + hurt)
            spare = sorted(p for p in files if a.delete_extra and saved is not None and p not in saved and p not in need and (whole_account or p in left))
            lost = without_file(scope, files.keys() | set(saved or {}))
        listed([[("files", p) for p in x] for x in (put, hurt, spare)], ("contents to add", "of these, damaged in the account", "contents to delete"))
        listed((lost,), ("no file, neither in this backup nor in the account",))
        def end():
            if lost and a.apply: raise Stop("%d rows have no file (they are named above): a backup from another night may have it. Everything else is as asked" % len(lost))
            return 0
        if not (missing or changed or gone or put or spare): print("nothing to restore"); return end()
        if not a.apply:
            print("dry run: nothing was written. %d to add, %d to overwrite, %d to delete; files: %d to add, %d to delete. Add --apply to do it."
                  % (len(missing), len(changed), len(gone), len(put), len(spare)))
            return 0
        if foreign and (have or files) and not a.other_account: raise Stop("this account has rows and the backup is of another one. Nothing was written (--other-account if you mean it)")
        if have or files:
            save_first(os.path.abspath(a.dir), acc, now_there, files, "restore", a.dir)
        try:
            # files first: a row never names one that is not there yet
            for p in counted(put, "copied"):
                body = kept_file(a.dir, saved[p]["sha256"])
                if body is None: raise Stop("the backup in %s changed while it was read" % a.dir)
                if p in hurt: acc.drop_files([p])
                acc.put_file(p, body)
            # only-missing never writes over a row that appeared since the read
            refused = acc.write([(c, i, w[(c, i)]) for c, i in missing + changed], "ignore-duplicates" if a.only_missing else "merge-duplicates")
            for col in sorted({c for c, _ in gone}): acc.delete(col, [i for c, i in gone if c == col])
            now = data_of(acc.read())
            if with_files:
                spare = sorted(set(spare) - named(now).keys())              # a row the app saved meanwhile may name one
                acc.drop_files(spare)
                there = acc.files(); got = acc.hashes(there, put)
        except (Stop, KeyboardInterrupt, OSError) as e:
            raise Stop("%s\nSome rows or files may already be written or deleted. Running the same command again is safe" % reason(e)) from None
        wrong = [k for k in missing if k not in now] + [k for k in changed if k not in now or norm(now[k]) != norm(w[k])] + [k for k in gone if k in now]
        wrong = [k for k in wrong if k not in refused] + [("files", p) for p in put if got.get(p) != saved[p]["sha256"]] + [("files", p) for p in spare if p in there]
        if refused:
            listed((refused,), ("refused by the server as too big",))
            if not wrong: raise Stop("%d rows were refused; the rest is as asked" % len(refused))
        if wrong:
            listed((wrong,), ("still not as asked",))
            raise Stop("the account was read again and %d rows or files are not as asked. Close the app and run it again" % len(wrong))
        if put or spare: print("files: %d added, %d deleted" % (len(put), len(spare)))
        print("restored: %d added, %d overwritten, %d deleted. Checked by reading the account again." % (len(missing), len(changed), len(gone)))
        return end()
    return signed_in(job)

SCRIPT_LINKS = [("settings", "calendar"), ("settings", "sleepcal")]     # address and key of the owner's own Google scripts
def cmd_import(a):
    top, doubt = source(a.data)
    ask = top and not doubt and not a.any_copy; head = git(top, "rev-parse", "HEAD") if ask else None       # the commit that is copied
    raw = read_github(a.data)
    want, notes, bad = for_account(raw)
    if a.rehearsal:
        for k in SCRIPT_LINKS:
            if want.pop(k, None) is not None: notes[k] = "left out (--rehearsal)"
    def refuse(doubt):
        if not doubt or a.any_copy: return
        if a.apply: raise Stop("%s. Nothing was written (--any-copy if you are sure this is the data you want)" % doubt)
        print("NOTE: %s. --apply will refuse it (--any-copy if you are sure this is the data you want)." % doubt)
    refuse(doubt)              # before the rows that cannot be stored are named: they may be corrected on GitHub already
    for title, what in (("completed, cleaned or left out:", notes), ("CANNOT BE STORED:", bad)):
        if what: print(title)
        for (c, i), why in sorted(what.items()): print("  %s/%s: %s" % (safe(c), safe(i), why))
    if bad:
        do = []
        if any(w.startswith("too big") for w in bad.values()): do.append("shorten or split a big one in the notebook (one in trash: bring it back first)")
        if not all(w.startswith("too big") for w in bad.values()): do.append("the others cannot be fixed in the app: they need an edit in the data file itself, so ask for help")
        raise Stop("%d rows cannot be stored. Nothing was written. To see which one it is, search for its id in %s. Then: %s. After that git pull, and run it again"
                   % (len(bad), ", ".join(sorted({"data/%s.json" % safe(c) for c, _ in bad})), "; ".join(do)))
    if SCRIPT_LINKS[0] in want: print("NOTE: the link to Google Calendar is copied too, so a meeting changed or deleted in this account changes the REAL calendar. For a test account use --rehearsal.")
    found, nofile, loose, blobs = github_files(want, root_of(a.data))
    if nofile:
        print("NO FILE TO COPY:")
        for (c, i), why in sorted(nofile.items()): print("  %s/%s: %s" % (safe(c), safe(i), why))
        raise Stop("%d rows name a file that cannot be copied. Nothing was written. If git status shows files as deleted, run git checkout -- files in that repo. If not, the notebook itself does not have it: "
                   "open it there, and delete the library entry or add the file again (for a countdown: another picture, or a colour). After that git pull, and run it again" % len(nofile))
    say_files(want, found)
    listed(([("files", p) for p in loose],), ("in files/, but no row names them, so they are not copied",))
    other = changed_files(top, blobs) if top and not doubt else []
    if other: refuse("%d files are not the ones in git's last commit (changed here, never sent, or with other line ends; for the last: git config core.autocrlf false, delete the folder files, git checkout -- files): %s" % (len(other), ", ".join(safe(c + "/" + i) for c, i in rows_of(other, raw))))
    mail = safe(os.environ.get("DAFTAR_SB_EMAIL", "").strip()); base = os.path.abspath(top or a.data)
    if not a.rehearsal and not os.path.exists(os.path.join(a.data, "moved.json")):       # src/js/46_moved.js
        print("NOTE: the old notebook still takes edits: there is no moved.json in %s. On the day of the move close it first (docs/move-to-accounts.md, 3.1), or what is written there after this copy is not in the account." % a.data)
    def job(acc):
        print("into the account: %s" % mail)
        now_there, files = acc.snapshot(); have = data_of(now_there)
        missing, extra, changed = diff(want, have); put = sorted(found.keys() - files.keys()); spare = sorted(files.keys() - found.keys())
        def finish(now):
            """compare everything, and say what to do about a difference"""
            there = acc.files(); got = acc.hashes(there, named(now)); newest = on_github(top) if ask else None
            late = bool(head and newest and newest != head)
            code = compare(want, now, "github", "account", {p: f.sha256 for p, f in found.items()}, got, there, late)
            if ask and not (head and newest):
                print("NOTE: GitHub could not be asked again if an edit arrived while this ran. Run git pull. If it brings anything, this result does not count: run the same command again.")
            if code and refused: print("The copy is not complete: the rows the server refused have to be made smaller in the notebook first. Then git pull, and run it again.")
            elif code:
                print("The copy is not complete. Rows or contents «only in github»: run the same command again. If the same contents are named again, or they are «different», that file is damaged in "
                      "the account: delete it in Supabase > Storage > notebook, then run the same command again. Rows «different» or «only in account»: the app was open with this account. "
                      "Close it on every device and run it again; if it asks for --replace, that is right only when nobody has used this account yet.")
            if late:
                raise Late("an edit reached GitHub while this ran, so the account has an older notebook. Close the notebook on every device, run git pull, then copy again. "
                           "That needs --replace, which DELETES whatever was written in this account: right only while nobody has used it")
            return code
        refused = []
        if not (missing or extra or changed or put): return finish(have)
        if not a.apply:
            n = counts(want)
            for c in sorted({f[:-5] for f in entries(a.data) if f.endswith(".json")} | set(n)): print("%-32s %6d" % (safe(c), n.get(c, 0)))
        listed((changed, extra, [("files", p) for p in put] if have else []), ("different in the account", "only in the account", "contents missing in the account"))
        if changed or extra: listed(([("files", p) for p in spare],), ("contents that --replace deletes",))
        other = ("the account %s is not empty: --replace would overwrite %d rows and DELETE %d, and DELETE %d files. Is it the right account? If you already use it, do NOT use --replace: "
                 "your work in it since the copy would go. It is only for filling an account again from the start (a copy is saved first)" % (mail, len(changed), len(extra), len(spare)))
        if not a.apply:
            print("dry run: nothing was written. %d rows, %d of them to add; %d files, %d of them to add. Add --apply to do it." % (len(want), len(missing), len(found), len(put)))
            if changed or extra: print("NOTE: " + other)
            return 0
        keep = None
        if (changed or extra) and not a.replace: raise Stop("%s. Nothing was written" % other)
        if changed or extra:
            keep = save_first(base, acc, now_there, files, "import")
            if {k: v[1] for k, v in acc.read().items()} != {k: v[1] for k, v in now_there.items()} or acc.files() != files:
                raise Stop("the account changed while it was being saved. Nothing was written. Close the app on every device and run it again")
        print("copying %d files and %d rows..." % (len(put), len(missing + changed)), flush=True)
        try:
            # files first: a row never names one that is not there yet
            for p in counted(put, "copied"):
                with open(found[p].disk, "rb") as f: body = f.read()
                if sha256(body) != found[p].sha256: raise Stop("a file changed on this computer while it was copied")
                acc.put_file(p, body)
            # only rows that are in the saved copy are ever overwritten
            refused = acc.write([(c, i, want[(c, i)]) for c, i in missing], "ignore-duplicates") + acc.write([(c, i, want[(c, i)]) for c, i in changed], "merge-duplicates")
            for col in sorted({c for c, _ in extra}): acc.delete(col, [i for c, i in extra if c == col])
            now = data_of(acc.read())
            if keep: acc.drop_files(sorted(set(spare) - named(now).keys()))   # a row the app saved meanwhile may name one
            if refused: listed((refused,), ("refused by the server as too big",))
            return finish(now)
        except Late: raise
        except (Stop, KeyboardInterrupt, OSError) as e:
            raise Stop("%s\nSome rows or files may already be written. Running the same command again is safe%s" % (reason(e),
                       ". Keep %s: it is the account as it was before this run" % keep if keep else "")) from None
    return signed_in(job)

def rows_of(paths, rows): return sorted({k for p, ks in named(rows).items() if p in paths for k in ks})

def saved_of(d):
    """the account a saved copy is of, None when it is not one"""
    try: return (old_manifest(d) or {}).get("user_id")
    except Stop: return None

def save_first(d, acc, rows, files, what, near=None):
    keep = d + ".before-" + time.strftime("%Y%m%d-%H%M%S")
    while os.path.lexists(keep): keep += "x"
    def get(p):
        body = acc.get_file(p)
        if body is None: print("NOTE: %s cannot be saved: it is in the list, but its contents are gone" % safe(p))
        return body
    write_backup(keep, acc.uid, rows, False, files, get, near, strict=True)
    older = [k for k in sorted(glob.glob(glob.escape(d) + ".before-*")) if k != keep and saved_of(k) == acc.uid]
    if older: print("NOTE: this account was saved before, by an earlier run. If that run stopped half way and the account was not used since, undo with the first copy after it began: " + ", ".join(older))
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
