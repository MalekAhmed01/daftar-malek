# 24 Dec 2026, #45: what a review of the files in Supabase Storage found: damage, the app saving meanwhile, a long run, Storage down (sb_backup.py). All data here is invented.
from files_kit import *
try:
    # ---------- review, 24 Dec
    # damaged or unreadable in the account, whole in the backup: restore repairs it, and does not say «nothing to restore»
    for how in ("damaged", "unreadable"):
        for flags in (["--apply"], ["--apply", "--only-missing"]):
            filled(); run("backup", out); sb.put_file(A, f1, b"damaged") if how == "damaged" else sb.no_bytes.add(A + "/" + f1); n0 = len(sb.log); code, log = run("restore", out); ok(code == 0 and f1 in log and "nothing to restore" not in log and not wrote(n0), "%s: the dry run names it" % how)
            code, log = run("restore", out, *flags); fixed = sb.files_of(A)[f1] == WANT[f1] and not sb.no_bytes; sb.no_bytes.clear(); ok(code == 0 and fixed == (how == "unreadable" or len(flags) == 1), "%s: restore %s: %s" % (how, " ".join(flags), log[-200:]))
    # the app saves a row while restore --delete-extra or import --replace is busy: the file it names stays
    for what in ("restore", "import"):
        filled(); run("backup", out); sb.put_file(A, "files/f3-1", b"f3"); sb.put(A, "tasks", "extra", {"title": "x"}); hit = []
        def late(m, p):
            if m == "POST" and "/object/list/" in p and len(hit) < 99: hit.append(1)
            if m == "DELETE" and "/rest/v1/docs" in p: sb.put(A, "files", "f3", {"path": "files/f3-1"})
        net["after"] = late; code, log = run("restore", out, "--apply", "--delete-extra") if what == "restore" else imp("--apply", "--replace"); net["after"] = None
        ok("files/f3-1" in sb.files_of(A) and ("files", "f3") in rows(), "%s: a file that a new row names is not deleted" % what)
    filled(); sb.put(A, "tasks", "x", {"title": "x"}); hit = []
    def new_file(m, p):
        if m == "GET" and "/object/authenticated/" in p and not hit: hit.append(1); sb.put_file(A, "files/new-1", b"new")
    net["after"] = new_file; n0 = len(sb.log); code, log = imp("--apply", "--replace"); net["after"] = None; ok(code == 2 and not wrote(n0) and "close" in log.lower(), "--replace: a file that appears while the copy is saved stops it")
    # what --replace deletes is said before
    filled(); sb.put(A, "files", "old", {"path": "files/old-1"}); sb.put_file(A, "files/old-1", b"old"); code, log = imp(); ok("DELETE 1 files" in log and "files/old-1" in log, "--replace: the dry run says which files it would delete")
    sb.no_bytes.add(A + "/files/old-1"); code, log = imp("--apply", "--replace"); ok(code == 0 and "files/old-1 cannot be saved" in log, "one that cannot be saved first, because its contents are gone, is named")
    filled(); sb.put(A, "files", "old", {"path": "files/old-1"}); sb.put_file(A, "files/old-1", b"old"); net["fail"] = lambda m, p: "500" if "old-1" in p else None; n0 = len(sb.log); code, log = imp("--apply", "--replace"); net["fail"] = None; ok(code == 2 and not wrote(n0) and "files/old-1" in log, "and when it cannot be downloaded now, nothing is written")
    # run again after a FAIL: the advice is there too
    filled(); sb.no_bytes.add(A + "/" + PIC); code, log = imp("--apply"); ok(code == 1 and "not complete" in log and "delete it in Supabase" in log, "a file that cannot be read, on a second run: it says what to do")
    # Storage down does not stop a restore of tasks
    filled(); run("backup", out); sb.drop(A, "tasks", "t1"); net["fail"] = lambda m, p: "500" if "/storage/" in p else None; code, log = run("restore", out, "--col", "tasks", "--apply"); ok(code == 0 and ("tasks", "t1") in rows(), "restore --col tasks works while Storage is down: " + log[-200:])
    code, log = run("restore", out, "--apply"); net["fail"] = None; ok(code == 2 and "Traceback" not in log, "a whole restore says that it cannot"); code, log = run("restore", saved()[-1], "--apply", "--delete-extra"); ok(code in (0, 2) and sb.files_of(A) == WANT, "and undoing the first one deletes no file")
    # an account with files and no rows is somebody's too
    filled(); run("backup", out); T3 = sb.add_user("third@example.com", "pass-3-123"); sb.put_file(T3, "files/z-1", b"z"); code, log = run("restore", out, "--apply", "--delete-extra", email="third@example.com", pw="pass-3-123"); ok(code == 2 and sb.files_of(T3) == {"files/z-1": b"z"}, "a backup of another account is not put over files either")
    # an hour of uploads: the session is renewed, and one that ran out is not taken for a missing bucket
    clear(); sb.lasts = 0.001; r0 = sb.refresh_calls; code, log = imp("--apply"); ok(code == 0 and "PASS" in log and sb.refresh_calls > r0 and not [1 for u in sb.refresh.values() if u == A], "a long run renews its session, and signs out at the end"); sb.lasts = 3600
    clear(); net["fail"] = lambda m, p: sb.expire_access() if m == "POST" and f2 in p else None; code, log = imp("--apply"); net["fail"] = None; ok(code == 2 and "sign-in" in log and "storage.sql" not in log, "a sign-in that ran out: " + log[-250:])
    # an upload whose name is taken: read again, never replaced
    clear(); hit = []
    def taken(m, p):
        if m == "POST" and "/object/notebook/" + A + "/" + f1 in p and not hit: hit.append(1); sb.put_file(A, f1, b"other")
    net["fail"] = taken; code, log = imp("--apply"); net["fail"] = None; ok(hit and code == 1 and "PASS" not in log and sb.files_of(A)[f1] == b"other", "a name that is taken by then is not replaced, and is seen")
    filled(); run("backup", out)
    for i in range(130): sb.put_file(A, "files/x%03d-1" % i, b"x")
    n0 = len(sb.log); code, log = run("restore", out, "--apply", "--delete-extra"); ok(code == 0 and sb.files_of(A) == WANT and len([1 for m, p in sb.log[n0:] if m == "DELETE" and "/object/" in p]) == 3, "130 extra files are deleted in 3 requests")
    p = os.path.join(out, "files", sha(WANT[f1])); clear(); github(files={**FILES, "files/f2/ملاحظات.md": b"a\r\nb\r\n"}); imp("--apply"); run("backup", out); p = os.path.join(out, "files", sha(b"a\r\nb\r\n")); open(p, "wb").write(b"a\nb\n"); ok(run("compare", out)[0] == 0, "a text file with Windows line ends that git turned into the others is still whole")
    inner = os.path.join(tmp, "clone3", "x"); shutil.copytree(clone, inner); git(tmp, "init", "-q", os.path.join(tmp, "clone3")); clear(); code, log = run("import", os.path.join(inner, "data"), "--apply", "--any-copy"); ok(code == 0 and "PASS" in log, "a copy of the data inside another git repo: files/ is the one beside data/: " + log[-200:]); shutil.rmtree(os.path.join(tmp, "clone3"))
finally: end()
print(len(fails), "failures")
