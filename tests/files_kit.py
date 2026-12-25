# 24 Dec 2026, #45: what the tests of files in Supabase Storage share (t_sb_files, t_sb_files_backup, t_sb_files_review): an invented data repo with a
# library file with an Arabic name, a text file and a countdown picture. sb_backup.py runs as a real program against the fake Supabase.
import hashlib, time
from sb_server import *

A = sb.add_user("owner@example.com", "pass-a-123"); B = sb.add_user("sara@example.com", "pass-b-123")
NAME = "تقرير سري.pdf"; IMG = "0a1b2c3d4e5f60718293"; PIC = "files/cdn/%s.jpg" % IMG
sha = lambda b: hashlib.sha256(b).hexdigest()
FILES = {"files/f1/" + NAME: b"%PDF\r\n\x00\xff" * 50, "files/f2/ملاحظات.md": "# نص\nسطر\n".encode(), PIC: b"\xff\xd8\xff" + bytes(range(256)) * 20}
def base():
    return {"tasks": {"t1": {"title": "تاسك"}},
            "files": {"f1": {"name": NAME, "type": "pdf", "size": 400, "path": "files/f1/" + NAME, "sha": "a" * 40, "at": 1}, "f2": {"name": "ملاحظات.md", "type": "md", "size": 14, "path": "files/f2/ملاحظات.md", "sha": "b" * 40, "at": 2}},
            "config": {"countdowns": {"on": True, "items": [{"id": "c1", "bg": "photo", "img": IMG, "sha": "c" * 40}, {"id": "c2", "bg": "red"}]}}}
# what each file is called in the account: only the row's id and what is in it
f1, f2 = ("files/f%d-%s" % (n, sha(b)[:32]) for n, b in ((1, FILES["files/f1/" + NAME]), (2, FILES["files/f2/ملاحظات.md"])))
WANT = {f1: FILES["files/f1/" + NAME], f2: FILES["files/f2/ملاحظات.md"], PIC: FILES[PIC]}

tmp = tempfile.mkdtemp(); clone = os.path.join(tmp, "clone"); data = os.path.join(clone, "data"); out = os.path.join(tmp, "b")
def git(where, *a): subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-C", where, *a], check=True, capture_output=True)
def github(d=None, files=FILES, repo=False):
    for n in os.listdir(tmp):
        if n.startswith(("clone", "origin")): shutil.rmtree(os.path.join(tmp, n))
    os.makedirs(data)
    for c, rows in (d or base()).items(): open(os.path.join(data, c + ".json"), "w", encoding="utf8").write(json.dumps(rows, ensure_ascii=False))
    for p, b in files.items(): os.makedirs(os.path.dirname(os.path.join(clone, p)), exist_ok=True); open(os.path.join(clone, p), "wb").write(b)
    if repo:
        o = os.path.join(tmp, "origin"); git(tmp, "init", "-q", "--bare", "-b", "main", o); git(tmp, "init", "-q", "-b", "main", clone); git(clone, "add", "-A"); git(clone, "commit", "-qm", "x"); git(clone, "remote", "add", "origin", o); git(clone, "push", "-q", "-u", "origin", "main")
def imp(*a, **k): return run("import", data, *a, *([] if k.pop("strict", 0) else ["--any-copy"]), **k)
def clear():
    sb.docs.clear(); sb.stamp.clear(); sb.files.clear(); sb.no_bytes.clear(); net["fail"] = net["after"] = None
    for n in os.listdir(tmp):
        if n == "b" or ".before-" in n: shutil.rmtree(os.path.join(tmp, n))
def rows(u=A): return {(c, i): v for (x, c, i), v in sb.docs.items() if x == u}
def wrote(n0): return [(m, p) for m, p in sb.log[n0:] if m in ("DELETE", "PATCH") or m == "POST" and (p == "/rest/v1/docs" or "/object/notebook" in p)]
def gets(n0): return [p for m, p in sb.log[n0:] if m == "GET" and "/object/" in p]
def saved(): return sorted(os.path.join(b, n) for b, ds, _ in os.walk(tmp) for n in ds if ".before-" in n)
def filled(): clear(); github(); imp("--apply")
man = lambda d=out: {"missing": [], **json.load(open(os.path.join(d, "manifest.json"), encoding="utf8"))}
def end(): httpd.shutdown(); shutil.rmtree(tmp, ignore_errors=True)
