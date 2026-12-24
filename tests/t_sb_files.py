# 24 Dec 2026, #45: sb_backup.py and the files themselves (library files, countdown pictures) in Supabase Storage: import, backup, compare, restore.
# Run as a real program against the fake Supabase. All data here is invented.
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
try:
    # ---------- import: the dry run, then the copy
    github(repo=True); n0 = len(sb.log); code, log = imp(strict=1)
    ok(code == 0 and not wrote(n0) and not sb.files, "a dry run copies no file")
    ok("2 library files" in log and "1 countdown picture" in log and "KB" in log and "NOT COPIED" not in log, "it counts the files and their size: " + log[-500:])
    ok(NAME not in log and "سري" not in log, "a file's own name is not printed")
    code, log = imp("--apply", strict=1)
    ok(code == 0 and "PASS" in log and sb.files_of(A) == WANT, "--apply copies every file, whole: %s %s" % (sorted(sb.files_of(A)), log[-300:]))
    ok(all(p.isascii() for p in sb.files_of(A)), "their names there have no Arabic letters")
    r = rows()[("files", "f1")]; ok(r == {**base()["files"]["f1"], "path": f1}, "the row keeps the file's own name and says where it is now: %s" % r)
    ok(rows()[("config", "countdowns")] == base()["config"]["countdowns"], "a countdown card stays as it is")
    first_row = next(i for i, x in enumerate(sb.log) if x == ("POST", "/rest/v1/docs")); ups = [i for i, (m, p) in enumerate(sb.log) if m == "POST" and "/object/notebook/" in p]
    ok(len(ups) == 3 and max(ups) < first_row, "files go first, so a row never names a file that is not there yet")
    n0 = len(sb.log); code, log = imp("--apply"); ok(code == 0 and "PASS" in log and not wrote(n0) and len(gets(n0)) == 3, "again: nothing is written, and every file is read and checked again")

    # ---------- never PASS while a file is missing or different
    del sb.files[A + "/" + f1]; code, log = imp(); ok(code == 0 and "PASS" not in log and "files/f1" in log, "the dry run sees that one is missing in the account")
    code, log = imp("--apply"); ok(code == 0 and "PASS" in log and sb.files_of(A) == WANT, "and --apply copies that one")
    clear(); net["fail"] = lambda m, p: "lost" if m == "POST" and f2 in p else None; code, log = imp("--apply"); net["fail"] = None
    ok(code == 1 and "PASS" not in log and "FAIL" in log and f2 in log and "same command again" in log, "a server that says yes and keeps nothing: FAIL, with the file's name: " + log[-300:])
    clear(); sb.put_file(A, f2, b"x"); code, log = imp("--apply"); ok(code == 1 and "PASS" not in log and f2 in log and "different" in log, "another content under that name: FAIL: " + log[-300:])
    clear(); imp("--apply"); sb.no_bytes.add(A + "/" + PIC); code, log = imp("--apply"); ok(code == 1 and "PASS" not in log and PIC in log, "in the list, but it cannot be downloaded: FAIL")

    # ---------- rows without a file, files without a row
    for what, d, files, word in (("a library file", base(), {p: b for p, b in FILES.items() if "f1" not in p}, "files/f1"), ("a picture", base(), {p: b for p, b in FILES.items() if p != PIC}, IMG),
                                 ("a row that names no file", {**base(), "files": {"f9": {"name": "x"}}}, FILES, "files/f9"), ("a path that leaves files/", {**base(), "files": {"f9": {"path": "files/../data/tasks.json"}}}, FILES, "files/f9"),
                                 ("a path outside files/", {**base(), "files": {"f9": {"path": "data/tasks.json"}}}, FILES, "files/f9")):
        clear(); github(d, files); n0 = len(sb.log); code, log = imp("--apply")
        ok(code == 2 and word in log and "Nothing was written" in log and len(sb.log) == n0 and "PASS" not in log, "%s is missing: named, and nothing is written: %s" % (what, log[-250:]))
        ok(imp()[0] == 2, "%s is missing: the dry run says so too" % what)
    clear(); github(files={**FILES, "files/old/متروك.pdf": b"1", "files/.DS_Store": b"2", "files/cdn/._x.jpg": b"3"}); code, log = imp("--apply")
    ok(code == 0 and "PASS" in log and "files/old/متروك.pdf" in log and "DS_Store" not in log and "._x" not in log and sb.files_of(A) == WANT, "a file no row names is listed and left out")
    clear(); github(files={**FILES, "files/f1/" + NAME: b"x" * (20 * 1024 * 1024 + 1)}); n0 = len(sb.log); code, log = imp("--apply"); ok(code == 2 and "files/f1" in log and "too big" in log and len(sb.log) == n0, "a file over 20 MB: named, and nothing is written")
    os.symlink("/etc/hostname", os.path.join(clone, "files", "link")); d = base(); d["files"]["f1"]["path"] = "files/link"; json.dump(d["files"], open(os.path.join(data, "files.json"), "w")); ok(imp("--apply")[0] == 2 and not sb.files, "a link that leads out of files/ is not followed")
    clear(); d = base(); d["files"] = {"معرف عربي": {**d["files"]["f1"]}, "f2": d["files"]["f2"]}; github(d); code, log = imp("--apply"); ok(code == 0 and "PASS" in log and all(p.isascii() for p in sb.files_of(A)) and len(sb.files_of(A)) == 3, "a row id with Arabic letters: " + log[-200:])
    clear(); github(files={**FILES, "files/f2/ملاحظات.md": b""}); code, log = imp("--apply"); ok(code == 0 and "PASS" in log and b"" in sb.files_of(A).values(), "an empty file is copied too")
    clear(); d = base(); d["config"]["countdowns"]["items"][0]["bg"] = "blue"; github(d, {p: b for p, b in FILES.items() if p != PIC}); ok(imp("--apply")[0] == 0, "a card that went back to a colour needs no picture, as in the page")

    # ---------- files that are not what is on GitHub
    def refused(why):
        clear(); n0 = len(sb.log); code, log = imp("--apply", strict=1); ok(code == 2 and len(sb.log) == n0 and "files/f2" in log and "--any-copy" in log, "%s: refused before signing in: %s" % (why, log[-250:])); ok(imp(strict=1)[0] == 0, "%s: the dry run still answers" % why)
    github(repo=True); open(os.path.join(clone, "files/f2/ملاحظات.md"), "wb").write(FILES["files/f2/ملاحظات.md"].replace(b"\n", b"\r\n")); refused("line ends that git changed")
    github(repo=True); git(clone, "update-index", "--assume-unchanged", "files/f2/ملاحظات.md"); open(os.path.join(clone, "files/f2/ملاحظات.md"), "ab").write(b"z"); refused("an edit git was told to ignore")
    github(files={p: b for p, b in FILES.items() if "f2" not in p}, repo=True); os.makedirs(os.path.join(clone, "files/f2")); open(os.path.join(clone, "files/f2/ملاحظات.md"), "wb").write(b"new"); refused("a file that was never sent")

    # ---------- the bucket and its limits
    clear(); github(); sb.bucket = False; code, log = imp("--apply"); sb.bucket = True
    ok(code == 2 and not rows() and "storage.sql" in log, "no bucket yet: no row is written, and it says what to run: " + log[-200:])
    clear(); sb.max_file = 100; code, log = imp("--apply"); sb.max_file = 20971520; ok(code == 2 and not rows() and "too big" in log and "files/" in log, "a file the server finds too big: no row is written: " + log[-250:])
    clear(); net["fail"] = lambda m, p: "500" if m == "POST" and f2 in p else None; code, log = imp("--apply"); net["fail"] = None
    ok(code == 2 and not rows() and "again" in log and "SECRET" not in log, "an upload fails half way: an error, no row written"); n0 = len(sb.log); code, log = imp("--apply")
    ok(code == 0 and "PASS" in log and len([1 for m, p in wrote(n0) if "/object/" in p]) < 3, "and running it again goes on where it was")
    clear(); lost = [0]
    def answer_lost(m, p):
        if m == "POST" and f1 in p and not lost[0]: lost[0] = 1; sb.put_file(A, f1, WANT[f1]); return "500"
    net["fail"] = answer_lost; imp("--apply"); net["fail"] = None; code, log = imp("--apply"); ok(code == 0 and "PASS" in log, "an upload that arrived although its answer was lost is not a problem")

    # ---------- an account that has something else, and another account
    clear(); sb.put_file(B, "files/hers-1", b"hers"); sb.put(B, "files", "h", {"path": "files/hers-1"}); sb.put(A, "files", "old", {"name": "قديم", "path": "files/old-1"}); sb.put_file(A, "files/old-1", b"old"); n0 = len(sb.log)
    code, log = imp("--apply"); ok(code == 2 and not wrote(n0) and "--replace" in log, "an account with other files is not touched")
    code, log = imp("--apply", "--replace"); ok(code == 0 and "PASS" in log and sb.files_of(A) == WANT and sb.files_of(B) == {"files/hers-1": b"hers"}, "--replace: the same files as GitHub, and another account's stay: " + log[-300:])
    code, log = run("restore", saved()[0], "--apply", "--delete-extra"); ok(code == 0 and sb.files_of(A) == {"files/old-1": b"old"} and list(rows()) == [("files", "old")], "and the copy that was saved first brings the old ones back: " + log[-300:])
    clear(); sb.put_file(A, "files/loose-1", b"loose"); code, log = imp("--apply"); ok(code == 0 and "PASS" in log and "files/loose-1" in log and "files/loose-1" in sb.files_of(A), "a file in the account that no row names is said, and left")
    clear(); code, log = imp("--apply", "--rehearsal", email="sara@example.com", pw="pass-b-123"); ok(code == 0 and sb.files_of(B) == WANT and not sb.files_of(A), "--rehearsal copies the files into the test account")

    # ---------- backup
    filled(); n0 = len(sb.log); code, log = run("backup", out); man = lambda d=out: json.load(open(os.path.join(d, "manifest.json"), encoding="utf8"))
    ok(code == 0 and {p: x["sha256"] for p, x in man()["files"].items()} == {p: sha(b) for p, b in WANT.items()} and man()["format"] == 1, "backup: the manifest has every file with its hash (%s)" % log[-200:])
    ok({n: open(os.path.join(out, "files", n), "rb").read() for n in os.listdir(os.path.join(out, "files"))} == {sha(b): b for b in WANT.values()}, "backup: the contents, each under its hash")
    ok(len(gets(n0)) == 3 and "files" in log, "the first one downloads them all"); first = tree(out); n0 = len(sb.log); code, log = run("backup", out); ok(code == 0 and tree(out) == first and not gets(n0), "the next night downloads none again, and writes the same backup")
    p = os.path.join(out, "files", sha(WANT[f2])); open(p, "wb").write(b"damaged"); n0 = len(sb.log); run("backup", out); ok(tree(out) == first and len(gets(n0)) == 1, "a copy that was damaged is downloaded again")
    sb.put(A, "files", "f2", {**rows()[("files", "f2")], "path": "files/f2-v2"}); sb.put_file(A, "files/f2-v2", b"v2"); del sb.files[A + "/" + f2]; n0 = len(sb.log); run("backup", out)
    ok(sorted(man()["files"]) == sorted([f1, PIC, "files/f2-v2"]) and len(gets(n0)) == 1 and len(os.listdir(os.path.join(out, "files"))) == 3, "an edited file: only the new one is downloaded, and the old one leaves the backup")
    sb.put_file(A, "files/copy-1", b"v2"); run("backup", out); ok(len(os.listdir(os.path.join(out, "files"))) == 3 and "files/copy-1" in man()["files"], "a file no row names is kept too, and the same content is kept once"); good = tree(out)
    for how in ("500", "cut"):
        sb.put_file(A, "files/new-" + how, b"n" * 100); net["fail"] = lambda m, p: how if m == "GET" and "/object/" in p else None; code, log = run("backup", out); net["fail"] = None
        ok(code == 2 and tree(out) == good and sorted(n for n in os.listdir(tmp) if n.startswith(".")) == [], "a download that fails (%s): an error, and the backup stays as it was" % how)
    once = [0]
    def hiccup(m, p):
        if m == "GET" and "/object/" in p and not once[0]: once[0] = 1; return "500"
    net["fail"] = hiccup; code, log = run("backup", out); net["fail"] = None; ok(code == 0 and once[0], "one failed answer is asked for again")
    for i in range(12): sb.put_file(A, "files/many-%02d" % i, b"%d" % i)
    net["list"] = 5; code, log = run("backup", out); net["list"] = None; ok(code == 0 and len([p for p in man()["files"] if "many" in p]) == 12, "a server that lists fewer at a time: all of them are found")

    # a file that is gone must be heard of, without losing the backup of everything else
    filled(); run("backup", out); del sb.files[A + "/" + f1]; code, log = run("backup", out); ok(code == 3 and "missing (1): f1" in log and "WARNING" in log and len(man()["files"]) == 2 and man()["rows"] == len(rows()), "a row whose file is gone: backed up, named, and its own exit code: " + log[-250:])
    filled(); run("backup", out); sb.no_bytes.add(A + "/" + f1); sb.put_file(A, f1, b"changed"); code, log = run("backup", out); ok(code == 3 and "missing (1): f1" in log and len(man()["files"]) == 2, "and one that is listed but cannot be downloaded")
    filled(); moved = [0]
    def edit(m, p):
        if m == "GET" and "/rest/v1/docs" in p and "data" not in p and "offset=0" not in p and not moved[0]: moved[0] = 1; sb.put(A, "files", "f2", {**rows()[("files", "f2")], "path": "files/f2-v2"}); sb.put_file(A, "files/f2-v2", b"v2"); del sb.files[A + "/" + f2]
    net["after"] = edit; code, log = run("backup", out); net["after"] = None; ok(moved[0] and code == 0 and load(out, "files")["f2"]["path"] in man()["files"], "a file edited while the backup runs: rows and files are read again until they fit: " + log[-200:])

    # ---------- compare
    filled(); run("backup", out); code, log = run("compare", out); ok(code == 0 and "PASS" in log and "files" in log, "compare: the same files pass")
    del sb.files[A + "/" + f1]; code, log = run("compare", out); ok(code == 1 and "PASS" not in log and f1 in log, "compare: a file that is gone from the account: FAIL")
    sb.put_file(A, f1, WANT[f1][:-1] + b"!"); code, log = run("compare", out); ok(code == 1 and "different" in log and f1 in log, "compare: one with other contents of the same size: FAIL")
    sb.put_file(A, f1, WANT[f1]); sb.put_file(A, "files/loose-1", b"l"); code, log = run("compare", out); ok(code == 0 and "files/loose-1" in log, "compare: one no row names is said, and is not a difference")
    code, log = run("compare", out, "--github", data); ok(code == 0 and "PASS" in log, "compare --github: rows and files agree with the data repo: " + log[-300:])
    open(os.path.join(clone, "files/f2/ملاحظات.md"), "ab").write(b"more"); code, log = run("compare", out, "--github", data); ok(code == 1 and "f2" in log, "compare --github: a file edited in the old notebook since is seen"); os.remove(os.path.join(clone, "files/f2/ملاحظات.md")); ok(run("compare", out, "--github", data)[0] == 1, "and one that is gone there"); github()

    # a backup someone cut or edited
    whole = tree(out)
    def put_back(): shutil.rmtree(out); [(os.makedirs(os.path.dirname(os.path.join(out, p)), exist_ok=True), open(os.path.join(out, p), "wb").write(b)) for p, b in whole.items()]
    p = os.path.join(out, "files", sha(WANT[f1])); open(p, "ab").write(b"z"); ok(run("compare", out)[0] == 2 and run("restore", out, "--apply")[0] == 2, "a file that is not what the backup wrote: an error"); os.remove(p); ok(run("compare", out)[0] == 2, "a missing one too")
    put_back(); open(os.path.join(out, "files", "0" * 64), "w").write("x"); ok(run("compare", out)[0] == 2, "and one the manifest does not know"); put_back()
    p = os.path.join(out, "files", sha(WANT[f2])); open(p, "wb").write(WANT[f2].replace(b"\n", b"\r\n")); ok(run("compare", out)[0] == 0, "a text file whose line ends Git for Windows changed is still whole"); clear_f2 = sb.files.pop(A + "/" + f2); run("restore", out, "--apply"); ok(sb.files_of(A).get(f2) == WANT[f2], "and goes back as it was"); put_back()

    # ---------- restore
    filled(); run("backup", out); sb.put(A, "files", "f2", {**rows()[("files", "f2")], "path": "files/f2-v2"}); sb.put_file(A, "files/f2-v2", b"v2"); del sb.files[A + "/" + f2]; del sb.files[A + "/" + PIC]; sb.put(A, "files", "f3", {"path": "files/f3-1"}); sb.put_file(A, "files/f3-1", b"f3")
    was, was_f = rows(), sb.files_of(A); n0 = len(sb.log); code, log = run("restore", out); ok(code == 0 and not wrote(n0) and f2 in log and PIC in log and "--apply" in log, "restore: the dry run names the files it would add")
    code, log = run("restore", out, "--only-missing", "--apply"); ok(code == 0 and PIC in sb.files_of(A) and f2 not in sb.files_of(A) and "files/f2-v2" in sb.files_of(A), "--only-missing brings back the lost picture and leaves the edited file: " + log[-250:])
    code, log = run("restore", out, "--apply"); ok(code == 0 and {p: sb.files_of(A).get(p) for p in WANT} == WANT and "files/f3-1" in sb.files_of(A), "--apply brings back the files its rows name, and deletes none")
    code, log = run("restore", out, "--apply", "--delete-extra"); ok(code == 0 and sb.files_of(A) == WANT and run("compare", out)[0] == 0, "--delete-extra: the same files as the backup: " + log[-250:])
    code, log = run("restore", saved()[0], "--apply", "--delete-extra"); ok(sb.files_of(A) == {**was_f, PIC: WANT[PIC]} or sb.files_of(A) == was_f, "and the copy saved first undoes it")
    filled(); run("backup", out); sb.files.clear(); sb.put(A, "tasks", "t1", {"title": "تاني"}); code, log = run("restore", out, "--col", "config", "--apply"); ok(code == 0 and list(sb.files_of(A)) == [PIC], "--col config brings the pictures only: %s" % list(sb.files_of(A)))
    code, log = run("restore", out, "--col", "files", "--apply"); ok(code == 0 and sb.files_of(A) == WANT and rows()[("tasks", "t1")] == {"title": "تاني"}, "--col files brings the library")
    T = sb.add_user("test@example.com", "pass-t-123"); who = dict(email="test@example.com", pw="pass-t-123"); code, log = run("restore", out, "--apply", **who); ok(code == 0 and sb.files_of(T) == WANT and run("compare", out, **who)[0] == 0, "into an empty test account: rows and files")
    sb.files.clear(); net["fail"] = lambda m, p: "lost" if m == "POST" and f1 in p else None; code, log = run("restore", out, "--apply"); net["fail"] = None; ok(code == 2 and f1 in log and "not as asked" in log, "a file the server did not keep is found by reading again: " + log[-200:])
    filled(); run("backup", out); sb.put(A, "files", "x1", {"path": f1}); code, log = run("restore", out, "--apply", "--delete-extra"); ok(code == 0 and sb.files_of(A) == WANT, "deleting a row does not delete a file that another row names")

    # a backup made before files were kept (the nightly one of 24 Dec): it still works, and says what it does not have
    filled(); run("backup", out); m = man(); del m["files"]; json.dump(m, open(os.path.join(out, "manifest.json"), "w")); shutil.rmtree(os.path.join(out, "files"))
    code, log = run("compare", out); ok(code == 0 and "PASS" in log and "before files were kept" in log, "compare with an older backup: the rows, and a note: " + log[-200:])
    sb.put(A, "tasks", "t2", {"title": "x"}); code, log = run("restore", out, "--apply", "--delete-extra"); ok(code == 0 and sb.files_of(A) == WANT and ("tasks", "t2") not in rows(), "restoring one never deletes a file")
    clear_files = dict(sb.files); sb.files.clear(); code, log = run("restore", out, "--apply", **who); ok("no file" in log and "WARNING" in log, "and says which rows are left without one: " + log[-250:]); sb.files.update(clear_files)
    code, log = run("backup", out); ok(code == 0 and sorted(man()["files"]) == sorted(WANT), "and the next backup in that folder has them")
    ok("pass-a-123" not in log and NAME not in log, "no password and no file name is printed")
finally:
    httpd.shutdown(); shutil.rmtree(tmp, ignore_errors=True)
print(len(fails), "failures")
