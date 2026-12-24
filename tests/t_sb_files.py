# 24 Dec 2026, #45: import: library files and countdown pictures go from the data repo into Supabase Storage (sb_backup.py). All data here is invented.
from files_kit import *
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
finally: end()
print(len(fails), "failures")
