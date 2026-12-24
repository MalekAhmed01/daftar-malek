# 24 Dec 2026, #45: backup, compare and restore of the files in Supabase Storage (sb_backup.py). All data here is invented.
from files_kit import *
try:
    # ---------- backup
    filled(); n0 = len(sb.log); code, log = run("backup", out)
    ok(code == 0 and {p: x["sha256"] for p, x in man()["files"].items()} == {p: sha(b) for p, b in WANT.items()} and man()["format"] == 1, "backup: the manifest has every file with its hash (%s)" % log[-200:])
    ok({n: open(os.path.join(out, "files", n), "rb").read() for n in os.listdir(os.path.join(out, "files"))} == {sha(b): b for b in WANT.values()}, "backup: the contents, each under its hash")
    ok(len(gets(n0)) == 3 and "files" in log, "the first one downloads them all"); first = tree(out); n0 = len(sb.log); code, log = run("backup", out); ok(code == 0 and tree(out) == first and not gets(n0), "the next night downloads none again, and writes the same backup")
    p = os.path.join(out, "files", sha(WANT[f2])); open(p, "wb").write(b"damaged"); n0 = len(sb.log); run("backup", out); ok(tree(out) == first and len(gets(n0)) == 1, "a copy that was damaged is downloaded again")
    sb.put(A, "files", "f2", {**rows()[("files", "f2")], "path": "files/f2-v2"}); sb.put_file(A, "files/f2-v2", b"v2"); del sb.files[A + "/" + f2]; n0 = len(sb.log); run("backup", out)
    ok(sorted(man()["files"]) == sorted([f1, PIC, "files/f2-v2"]) and len(gets(n0)) == 1 and len(os.listdir(os.path.join(out, "files"))) == 3, "an edited file: only the new one is downloaded, and the old one leaves the backup")
    sb.put_file(A, "files/copy-1", b"v2"); run("backup", out); ok(len(os.listdir(os.path.join(out, "files"))) == 3 and "files/copy-1" in man()["files"], "a file no row names is kept too, and the same content is kept once"); good = tree(out)
    for how in ("500", "cut"):
        sb.put_file(A, "files/new-" + how, b"n" * 100); sb.put(A, "tasks", "t-" + how, {"title": "x"}); net["fail"] = lambda m, p: how if m == "GET" and "/object/" in p else None; code, log = run("backup", out); net["fail"] = None
        ok(code == 3 and "t-" + how in load(out, "tasks") and {p for p in good if p.startswith("files")} <= tree(out).keys() and "files/new-" + how in log and [n for n in os.listdir(tmp) if n.startswith(".")] == [],
           "a download that fails (%s): the rows are saved, the files of the last backup stay, and it says which one" % how)
    run("backup", out); ok("files/new-cut" in man()["files"] and not man()["missing"], "and the next one has it")
    for i in range(6): sb.put_file(A, "files/slow-%d" % i, b"s%d" % i)
    net["fail"] = lambda m, p: "500" if "slow" in p else None; n0 = len(seen); code, log = run("backup", out); net["fail"] = None; ok(code == 3 and len({p for _, p, _ in seen[n0:] if "slow" in p}) == 3, "after three files that fail it stops asking for more: minutes each")
    sb.put(A, "tasks", "t-down", {"title": "x"}); was = man(); net["fail"] = lambda m, p: "500" if "/storage/" in p else None; code, log = run("backup", out); net["fail"] = None
    ok(code == 3 and "t-down" in load(out, "tasks") and man()["files"] == was["files"] and man()["missing"] == was["missing"] and "only the rows" in log, "Storage is down: the rows are saved, the files stay as they were in the last backup: " + log[-250:])
    once = [0]
    def hiccup(m, p):
        if m == "GET" and "/object/" in p and not once[0]: once[0] = 1; return "500"
    net["fail"] = hiccup; code, log = run("backup", out); net["fail"] = None; ok(code == 0 and once[0], "one failed answer is asked for again")
    for i in range(12): sb.put_file(A, "files/many-%02d" % i, b"%d" % i)
    net["list"] = 5; code, log = run("backup", out); net["list"] = None; ok(code == 0 and len([p for p in man()["files"] if "many" in p]) == 12, "a server that lists fewer at a time: all of them are found")

    # a file that is gone must be heard of, without losing the backup of everything else
    filled(); run("backup", out); del sb.files[A + "/" + f1]; code, log = run("backup", out); ok(code == 3 and "missing in the account (1): " + f1 in log and "WARNING" in log and man()["rows"] == len(rows()), "a row whose file is gone: backed up, named, and its own exit code: " + log[-250:])
    ok(man()["missing"] == [f1] and man()["files"][f1]["sha256"] == sha(WANT[f1]) and run("compare", out)[0] == 1, "its last copy stays in the backup, and compare still says FAIL")
    code, log = run("backup", out); ok(code == 0 and "WARNING" in log and f1 in man()["files"], "the next nights warn only, or they would hide another loss"); del sb.files[A + "/" + PIC]; ok(run("backup", out)[0] == 3, "which is told again")
    code, log = run("restore", out, "--only-missing", "--apply"); ok(code == 0 and sb.files_of(A) == WANT, "and what the warning says puts them back: " + log[-200:]); ok(run("backup", out)[0] == 0 and not man()["missing"], "after that all is well")
    for k in [k for k in sb.files if k.startswith(A)]: del sb.files[k]
    code, log = run("backup", out); ok(code == 3 and sorted(man()["files"]) == sorted(WANT), "all files gone at once (a deleted bucket lists as empty): the backup keeps every one"); clear()
    filled(); run("backup", out); sb.put_file(A, f1, b"changed"); sb.no_bytes.add(A + "/" + f1); code, log = run("backup", out); ok(code == 3 and "missing in the account (1): " + f1 in log and man()["files"][f1]["sha256"] == sha(WANT[f1]), "and one that is listed but cannot be downloaded")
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
    code, log = run("restore", saved()[0], "--apply", "--delete-extra"); ok(code == 0 and sb.files_of(A) == {**was_f, PIC: WANT[PIC]} and {k: v for k, v in rows().items() if k[0] == "files"} == {k: v for k, v in was.items() if k[0] == "files"}, "and the copy saved first undoes it")
    filled(); run("backup", out); sb.files.clear(); sb.put(A, "tasks", "t1", {"title": "تاني"}); code, log = run("restore", out, "--col", "config", "--apply"); ok(code == 0 and list(sb.files_of(A)) == [PIC], "--col config brings the pictures only: %s" % list(sb.files_of(A)))
    code, log = run("restore", out, "--col", "files", "--apply"); ok(code == 0 and sb.files_of(A) == WANT and rows()[("tasks", "t1")] == {"title": "تاني"}, "--col files brings the library")
    T = sb.add_user("test@example.com", "pass-t-123"); who = dict(email="test@example.com", pw="pass-t-123"); code, log = run("restore", out, "--apply", **who); ok(code == 0 and sb.files_of(T) == WANT and run("compare", out, **who)[0] == 0, "into an empty test account: rows and files")
    sb.files.clear(); net["fail"] = lambda m, p: "lost" if m == "POST" and f1 in p else None; code, log = run("restore", out, "--apply"); net["fail"] = None; ok(code == 2 and f1 in log and "not as asked" in log, "a file the server did not keep is found by reading again: " + log[-200:])
    filled(); run("backup", out); sb.put(A, "files", "x1", {"path": f1}); code, log = run("restore", out, "--apply", "--delete-extra"); ok(code == 0 and sb.files_of(A) == WANT, "deleting a row does not delete a file that another row names")

    # a backup made before files were kept (the nightly one of 24 Dec): it still works, and says what it does not have
    filled(); run("backup", out); m = man(); del m["files"]; json.dump(m, open(os.path.join(out, "manifest.json"), "w")); shutil.rmtree(os.path.join(out, "files"))
    code, log = run("compare", out); ok(code == 0 and "PASS" in log and "NOT compared" in log, "compare with an older backup: the rows, and a note: " + log[-200:])
    sb.put(A, "tasks", "t2", {"title": "x"}); code, log = run("restore", out, "--apply", "--delete-extra"); ok(code == 0 and sb.files_of(A) == WANT and ("tasks", "t2") not in rows(), "restoring one never deletes a file")
    clear_files = dict(sb.files); sb.files.clear(); code, log = run("restore", out, "--apply", **who); ok(code == 2 and "no file" in log and rows(T), "and says which rows are left without one, not «done»: " + log[-250:]); sb.files.update(clear_files)
    code, log = run("compare", out, "--github", data); ok("have no file" not in log and "NOT compared" in log, "compare --github with it: the files are not known, which is not the same as missing: " + log[-200:])
    code, log = run("backup", out); ok(code == 0 and sorted(man()["files"]) == sorted(WANT), "and the next backup in that folder has them")
    ok("pass-a-123" not in log and NAME not in log, "no password and no file name is printed")
    filled(); run("backup", out); m = man()
    for what, v in (("a list", []), ("an entry that is no object", {f1: 1}), ("a hash that is a path", {f1: {"size": 1, "sha256": "../x"}})):
        m["files"] = v; json.dump(m, open(os.path.join(out, "manifest.json"), "w")); code, log = run("compare", out); ok(code == 2 and "damaged" in log and "unexpected" not in log, "a manifest edited by hand (%s): %s" % (what, log[-120:]))
finally: end()
print(len(fails), "failures")
