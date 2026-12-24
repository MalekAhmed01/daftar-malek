#!/usr/bin/env python3
"""Backup, restore and compare one account's rows in the Supabase `docs` table (#45). Standard library only.

  sb_backup.py backup  DIR                  write every row of the account into DIR
  sb_backup.py compare DIR                  DIR against the account
  sb_backup.py compare DIR --github DATA    the GitHub store's data/*.json against DIR (asks the server nothing)
  sb_backup.py restore DIR                  say what would change; writes nothing
  sb_backup.py restore DIR --apply          write the rows that are missing or different (--only-missing: missing only;
                                            --delete-extra: also delete rows DIR does not have; --col NAME: one collection)

Signs in as the account (row security keeps it to its own rows) with DAFTAR_SB_URL, DAFTAR_SB_KEY (the publishable
key), DAFTAR_SB_EMAIL and DAFTAR_SB_PASSWORD from the environment.
Exit code: 0 done / no difference, 1 compare found a difference, 2 error. Only names, ids and counts are printed:
never a row's contents, a server's error text or a password.

DIR holds data/<collection>.json = {"<id>": data} (the GitHub store's shape), updated_at.json and manifest.json.
"""
import argparse, hashlib, http.client, json, os, shutil, sys, tempfile
import urllib.error, urllib.request
from urllib.parse import quote, unquote, urlsplit

PAGE = 1000          # rows asked for at once; the server may give fewer, so paging goes on until an empty answer
BATCH = 200          # rows written in one request
IDS = 50             # ids in one delete
SHOW = 40            # ids printed per collection and kind of difference
TRIES = 3            # reads of the whole account before giving up on rows that keep changing
LAYOUT = {"manifest.json", "updated_at.json", "data"}

class Stop(Exception):
    """an error to show the user; its text never holds row contents"""

# ---------- the server
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None       # the sign-in token never goes to another address
OPENER = urllib.request.build_opener(NoRedirect)

class Account:
    def __init__(self):
        env = {k: os.environ.get("DAFTAR_SB_" + k, "") for k in ("URL", "KEY", "EMAIL", "PASSWORD")}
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
            raise Stop("%s: the server answered %d" % (what, e.code)) from None   # its body can quote a row
        except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
            raise Stop("%s: no complete answer (%s)" % (what, type(e).__name__)) from None
        except ValueError:
            raise Stop("%s: the answer is not JSON" % what) from None

    def sign_out(self):
        # scope=local: only this session. The default would sign the owner's phones and computers out.
        try: self.call("POST", "/auth/v1/logout?scope=local")
        except Stop: pass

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
        for i in range(0, len(rows), BATCH):
            self.call("POST", "/rest/v1/docs?on_conflict=user_id,col,id", [{"user_id": self.uid, "col": c, "id": d, "data": v} for c, d, v in rows[i:i + BATCH]],
                      prefer="resolution=%s,return=minimal" % how, what="writing rows %d-%d of %d" % (i + 1, min(i + BATCH, len(rows)), len(rows)))

    def delete(self, col, ids):
        esc = lambda x: '"' + x.replace("\\", "\\\\").replace('"', '\\"') + '"'
        for i in range(0, len(ids), IDS):
            self.call("DELETE", "/rest/v1/docs?col=eq.%s&id=in.(%s)" % (quote(col, safe=""), quote(",".join(map(esc, ids[i:i + IDS])), safe="")), what="deleting rows of " + col)

# ---------- files
def file_name(col):
    """a collection name as a file name: nothing that leaves data/, and no two names that differ only in capitals"""
    return "".join(ch if ch in "abcdefghijklmnopqrstuvwxyz0123456789-_" else "".join("%%%02x" % b for b in ch.encode()) for ch in col) + ".json"

def text(obj): return (json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode()

def old_manifest(out):
    """the manifest of the backup already in `out`; None = nothing there; {} = a backup whose manifest cannot be read"""
    if not os.path.lexists(out) or (os.path.isdir(out) and not os.listdir(out)): return None
    if os.path.islink(out) or not os.path.isdir(out) or set(os.listdir(out)) - LAYOUT:
        raise Stop("%s holds other things: give an empty folder, or one made by this backup" % out)
    try:
        with open(os.path.join(out, "manifest.json"), "rb") as f: m = json.load(f)
        return m if isinstance(m, dict) else {}
    except (OSError, ValueError): return {}

def write_backup(out, uid, rows, allow_empty):
    old = old_manifest(out)
    if old is not None:
        if old.get("user_id") not in (None, uid): raise Stop("the backup in %s is of another account. Nothing changed" % out)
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
    try:
        os.mkdir(os.path.join(tmp, "data"))
        for name, body in [(os.path.join("data", file_name(c)), b) for c, b in files.items()] + [("updated_at.json", text(stamps)), ("manifest.json", text(manifest))]:
            with open(os.path.join(tmp, name), "wb") as f: f.write(body)
        os.chmod(tmp, 0o755)
        aside = None
        if os.path.exists(out):
            aside = tempfile.mkdtemp(prefix="." + os.path.basename(out) + ".old-", dir=parent)
            os.rename(out, os.path.join(aside, "b"))
        try: os.rename(tmp, out)
        except OSError:
            if aside: os.rename(os.path.join(aside, "b"), out)
            raise
        if aside: shutil.rmtree(aside, ignore_errors=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return manifest

def read_json(path, name):
    try:
        with open(path, encoding="utf-8-sig") as f: s = f.read()
        return json.loads(s) if s.strip() else {}
    except (OSError, ValueError) as e:
        raise Stop("%s cannot be read (%s)" % (name, type(e).__name__)) from None

def read_backup(d):
    """{(col, id): data} of a backup, checked against its manifest"""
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
            raise Stop("data/%s is not what the backup wrote (cut or edited). Take it again, or an earlier one from git" % name)
        for id, v in json.loads(body).items(): rows[(col, id)] = v
    there = set(os.listdir(os.path.join(d, "data"))) if os.path.isdir(os.path.join(d, "data")) else set()
    if there - names or len(rows) != m.get("rows"): raise Stop("the backup's files do not match manifest.json")
    return rows

def read_github(d):
    """{(col, id): data} of the GitHub store's data folder"""
    if not os.path.isdir(d): raise Stop("there is no folder " + d)
    files = sorted(f for f in os.listdir(d) if f.endswith(".json"))
    if not files: raise Stop("no .json files in " + d)
    rows = {}
    for f in files:
        docs = read_json(os.path.join(d, f), f)
        if not isinstance(docs, dict): raise Stop(f + " is not a collection file")
        for id, v in docs.items(): rows[(f[:-5], id)] = v
    return rows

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
    old_manifest(a.dir)                                     # a wrong folder is refused before signing in
    def job(acc):
        m = write_backup(a.dir, acc.uid, acc.read(), a.allow_empty)
        for c, x in sorted(m["collections"].items()): print("%-32s %6d" % (safe(c), x["rows"]))
        print("backed up %d rows in %d collections to %s" % (m["rows"], len(m["collections"]), a.dir))
        return 0
    return signed_in(job)

def cmd_compare(a):
    b = read_backup(a.dir)
    if a.github: return compare(read_github(a.github), b, "github", "backup")
    return signed_in(lambda acc: compare(b, {k: v[0] for k, v in acc.read().items()}, "backup", "account"))

def cmd_restore(a):
    want = read_backup(a.dir)
    def job(acc):
        have = {k: v[0] for k, v in acc.read().items()}
        w, h = want, have
        if a.col:
            if not any(c == a.col for c, _ in list(want) + list(have)): raise Stop("no collection named %s in the backup or the account" % a.col)
            w = {k: v for k, v in want.items() if k[0] == a.col}; h = {k: v for k, v in have.items() if k[0] == a.col}
        missing, extra, changed = diff(w, h)
        if a.only_missing: changed = []
        print("backup: %d rows. account: %d rows." % (len(w), len(h)))
        listed((missing, changed, extra), ("to add", "to overwrite with the backup's copy",
               "to delete" if a.delete_extra else "only in the account, left alone (--delete-extra deletes them)"))
        gone = extra if a.delete_extra else []
        if not (missing or changed or gone): print("nothing to restore"); return 0
        if not a.apply:
            print("dry run: nothing was written. %d to add, %d to overwrite, %d to delete. Add --apply to do it." % (len(missing), len(changed), len(gone)))
            return 0
        # only-missing never writes over a row that appeared since the read
        acc.write([(c, i, w[(c, i)]) for c, i in missing + changed], "ignore-duplicates" if a.only_missing else "merge-duplicates")
        for col in sorted({c for c, _ in gone}): acc.delete(col, [i for c, i in gone if c == col])
        now = {k: v[0] for k, v in acc.read().items()}
        wrong = [k for k in missing if k not in now] + [k for k in changed if k not in now or norm(now[k]) != norm(w[k])] + [k for k in gone if k in now]
        if wrong:
            listed((wrong,), ("still not as asked",))
            raise Stop("the account was read again and %d rows are not as asked. Close the app and run it again" % len(wrong))
        print("restored: %d added, %d overwritten, %d deleted. Checked by reading the account again." % (len(missing), len(changed), len(gone)))
        return 0
    return signed_in(job)

def main():
    p = argparse.ArgumentParser(description="Backup, restore and compare one Daftar account (Supabase).")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("backup"); b.add_argument("dir"); b.add_argument("--allow-empty", action="store_true"); b.set_defaults(run=cmd_backup)
    c = sub.add_parser("compare"); c.add_argument("dir"); c.add_argument("--github", metavar="DATA"); c.set_defaults(run=cmd_compare)
    r = sub.add_parser("restore"); r.add_argument("dir"); r.add_argument("--apply", action="store_true")
    g = r.add_mutually_exclusive_group(); g.add_argument("--only-missing", action="store_true"); g.add_argument("--delete-extra", action="store_true")
    r.add_argument("--col"); r.set_defaults(run=cmd_restore)
    a = p.parse_args()
    for s in (sys.stdout, sys.stderr): s.reconfigure(errors="backslashreplace")   # an Arabic id on a terminal that cannot show it
    try: return a.run(a)
    except Stop as e: print("ERROR: %s" % e, file=sys.stderr)
    except KeyboardInterrupt: print("ERROR: stopped", file=sys.stderr)
    except Exception as e:                                   # a traceback could show a row
        tb = e.__traceback__
        while tb.tb_next: tb = tb.tb_next
        print("ERROR: unexpected %s at line %d" % (type(e).__name__, tb.tb_lineno), file=sys.stderr)
    return 2

if __name__ == "__main__":
    sys.exit(main())
