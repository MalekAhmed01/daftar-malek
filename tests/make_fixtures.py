#!/usr/bin/env python3
"""Generate SYNTHETIC test data into tests/db_live/ (tasks, notes, routine, clients, focus).

Everything here is invented. The test harness (harness.py) seeds its fake GitHub backend from db_live/,
so run this once after cloning:   cd tests && python3 make_fixtures.py
Dates are relative to today, so the board always has overdue / today / upcoming / done items.
Re-running overwrites db_live/. Edit the lists below to add more cases for your own features.
"""
import json, os, random, shutil, zoneinfo, datetime as dt

random.seed(7)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "db_live")
shutil.rmtree(OUT, ignore_errors=True)
for c in ("tasks", "notes", "routine", "clients", "focus"):
    os.makedirs(os.path.join(OUT, c))

ZONE = zoneinfo.ZoneInfo("Africa/Cairo")   # the same zone as testclock.py: the test browsers run on Cairo time
today = dt.datetime.now(ZONE).date()
def day(n): return (today + dt.timedelta(days=n)).isoformat()
def ms(n): return int(dt.datetime.combine(today + dt.timedelta(days=n), dt.time(10, 0), tzinfo=ZONE).timestamp() * 1000)

def put(coll, key, obj):
    json.dump(obj, open(os.path.join(OUT, coll, key + ".json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)

def task(title, area="personal", plan=None, status="open", pri="blue", kind="", client="", notes="",
         parent=None, stage="", due="", done_ago=None, created_ago=5, **extra):
    t = {"area": area, "client": client, "createdAt": ms(-created_ago), "doneAt": None, "doneDate": None,
         "due": due, "kind": kind, "notes": notes, "planDate": plan if plan is not None else "",
         "pri": pri, "stage": stage, "status": status, "title": title}
    if parent: t["parentId"] = parent
    if status == "done":
        n = -(done_ago if done_ago is not None else 1)
        t["doneAt"], t["doneDate"] = ms(n), day(n)
    t.update(extra)
    return t

T = {}
# --- projects (id "pj-...") with sub-tasks (parentId) ---
projects = {
    "pj-sample-app": ("Sample app", "side", "claude"),
    "pj-sample-course": ("Sample course", "study", ""),
    "pj-sample-shop": ("Sample shop", "side", "spices"),
}
for pid, (title, area, kind) in projects.items():
    T[pid] = task(title, area=area, kind=kind, created_ago=40)
    for i in range(1, 6):
        done = i <= 2
        T[f"{pid}-s{i}"] = task(f"{title} step {i}", area=area, kind=kind, parent=pid,
                                status="done" if done else "open", done_ago=i + 1,
                                plan=day(i - 2) if i < 5 else "", created_ago=30)
# --- plain tasks across every area, spread around today ---
areas = ["work", "side", "study", "content", "personal"]
for i in range(1, 41):
    a = areas[i % 5]
    off = random.randint(-8, 10)
    done = off < -2 and random.random() < .6
    T[f"t-fix-{i:02d}"] = task(f"Sample task {i}", area=a, plan=day(off) if i % 6 else "", status="done" if done else "open",
                                pri="red" if i % 9 == 0 else "blue", done_ago=-off if done else None,
                                client="Acme" if a == "work" and i % 2 else "", created_ago=random.randint(1, 60),
                                notes="Free-text note." if i % 4 == 0 else "")
# --- special cases the event-log / drop flow needs ---
T["t-fix-dropped"] = task("A dropped task", plan=day(-1), status="open", dropped=True, droppedDate=day(0))
T["t-fix-postponed"] = task("Postponed twice", plan=day(1), postponed=2)
T["t-fix-inbox-1"] = task("Inbox task, no day", plan="")
T["t-fix-inbox-2"] = task("Another inbox task", plan="", area="study")
T["t-fix-old"] = task("Forgotten old task", plan="", created_ago=120)
T["t-fix-due"] = task("Has a due date", plan=day(3), due=day(5), pri="red")
# --- fixed ids and shapes that older tests address directly. All content is invented; only the ids and shapes matter.
#     These lines use no random call, so the generated tasks above stay the same.
# d1018-3: an open work task planned today; many tests tick it on the Today list or open it in the editor.
T["d1018-3"] = task("فيديو المقابلة التجريبي", area="work", plan=day(0), created_ago=3)
# d1018-4 and s04: the two oldest open work tasks on purpose. An area section in «كل التسكات» shows only its first six rows
# (colour, then due, then oldest first) and tests click these two there (t_ai, t_settings_save, t_undo_keys).
T["d1018-4"] = task("تجهيز عرض تجريبي", area="work", created_ago=190)
T["s04"] = task("قائمة 10 عملاء", area="work", created_ago=200)
# s08: an open study task with no day, older than every random task so it is inside the first six rows of its area (gh_test).
T["s08"] = task("سيشن مذاكرة كورس الإيديت", area="study", plan="", created_ago=61)
# s01-s03: an invented client with exactly three tasks, one open (t_clients).
T["s01"] = task("مراجعة فيديوهات الواحة مع الفريق", area="work", client="الواحة", created_ago=12)
T["s02"] = task("فيديو الواحة الأول", area="work", client="الواحة", status="done", done_ago=20, created_ago=30)
T["s03"] = task("فيديو الواحة التاني", area="work", client="الواحة", status="done", done_ago=15, created_ago=30)
# pj-dafter: a long-term project with one done and one open step (t_late_projects).
T["pj-dafter"] = task("مشروع الدفتر التجريبي", area="side", kind="claude", created_ago=50)
T["pj-dafter-s1"] = task("خطوة أولى في مشروع الدفتر", area="side", kind="claude", parent="pj-dafter", status="done", done_ago=20, created_ago=45)
T["pj-dafter-s2"] = task("خطوة تانية في مشروع الدفتر", area="side", kind="claude", parent="pj-dafter", created_ago=45)
# pj-site: a side project with four steps, the first done, none planned (t_step_to_task, gh_test).
T["pj-site"] = task("Sample site", area="side", kind="claude", created_ago=40)
for i in range(1, 5):
    T[f"pj-site-s{i}"] = task(f"Sample site step {i}", area="side", kind="claude", parent="pj-site",
                              status="done" if i == 1 else "open", done_ago=20, plan="", created_ago=30)
# an open project step planned today: the Today list then has a row with the «↳ project» tag (t_steps_rules).
T["pj-sample-app-s6"] = task("Sample app step 6", area="side", kind="claude", parent="pj-sample-app", plan=day(0), created_ago=30)
# one open study task of kind "cyber", planned today, with a deadline (t_goals, t_kinds, t_today_phone).
T["t-fix-cyber"] = task("Sample cyber lesson", area="study", kind="cyber", plan=day(0), due=day(20))
# an invented client found through a title, a note and the client name; all done long ago, so out of the open lists (t_search).
T["t-fix-search-1"] = task("فيديو المقابلة لزيتونة", area="work", client="زيتونة", status="done", done_ago=25,
                           created_ago=30, notes="أسئلة الانترفيو لزيتونة قبل التصوير.")
T["t-fix-search-2"] = task("عرض سعر لزيتونة", area="work", client="زيتونة", status="done", done_ago=26, created_ago=31)
T["t-fix-search-3"] = task("فاتورة زيتونة", area="work", client="زيتونة", status="done", done_ago=27, created_ago=32)
for k, v in T.items(): put("tasks", k, v)

# --- notes (AI/assistant notes + user notes) ---
for i, (by, resolved) in enumerate([("claude", False), ("claude", True), ("user", False), ("user", False)], 1):
    put("notes", f"n-fix-{i:02d}", {"area": areas[i % 5], "by": by, "createdAt": ms(-i), "d": day(-i),
                                      "resolved": resolved, "review": False, "text": f"Sample note {i}."})
# --- routine: last 14 days ---
for n in range(14):
    put("routine", day(-n), {"d": day(-n), "done": {"sabah": n % 3 != 0, "ward": n % 2 == 0}})
# --- clients ---
for i, (name, mode) in enumerate([("Acme", "single"), ("Globex", "single"), ("Initech", "single"), ("النخلة", "single"), ("الواحة", "single")], 1):
    put("clients", f"c-fix-{i}", {"createdAt": ms(-60), "mode": mode, "name": name, "since": day(-60), "target": None})
# --- focus sessions ---
for i in range(12):
    tid = f"t-fix-{(i % 8) + 1:02d}"
    put("focus", f"f-fix-{i:02d}", {"area": areas[i % 5], "at": ms(-(i % 6)), "client": "", "date": day(-(i % 6)),
                                     "min": random.choice([25, 25, 50]), "taskId": tid, "title": T[tid]["title"]})
# --- sample files that t_library.py uploads to the library (tests/sample.md, .pdf, .docx, .png). Invented content, standard library only. ---
def sample_files():
    import struct, zipfile, zlib
    here = os.path.dirname(os.path.abspath(__file__))
    def w(name, data): open(os.path.join(here, name), "wb").write(data)
    # markdown: a heading, a paragraph and a task list (the reader shows task lines as .task-li)
    w("sample.md", "# Sample note\n\nA short synthetic file for the library test.\n\n- [ ] first thing\n- [x] second thing\n".encode("utf8"))
    # png: 16x16, one colour
    def chunk(kind, body): return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xffffffff)
    rows = b"".join(b"\x00" + b"\x2f\x80\xed" * 16 for _ in range(16))
    w("sample.png", b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 2, 0, 0, 0))
      + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
    # pdf: one page, one line of text, with a correct xref table
    stream = b"BT /F1 24 Tf 72 720 Td (Sample PDF) Tj ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    pdf, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(pdf)); pdf += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    w("sample.pdf", pdf)
    # docx: the smallest zip mammoth reads: content types, root rels, styles (so "Heading1" becomes <h1>), document
    W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    parts = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>',
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/_rels/document.xml.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
        "word/styles.xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/></w:style></w:styles>',
        "word/document.xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Sample document</w:t></w:r></w:p><w:p><w:r><w:t>A short synthetic paragraph for the library test.</w:t></w:r></w:p></w:body></w:document>',
    }
    with zipfile.ZipFile(os.path.join(here, "sample.docx"), "w", zipfile.ZIP_DEFLATED) as z:
        for name, xml in parts.items():
            z.writestr(zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0)), xml.encode("utf8"))  # fixed date: same bytes on every run
sample_files()
open(os.path.join(OUT, "made_on.txt"), "w").write(today.isoformat())  # harness regenerates when the day changes (testclock.fresh)
print("wrote", sum(len(f) for _, _, f in os.walk(OUT)), "files to", OUT)
