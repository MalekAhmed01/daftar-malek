#!/usr/bin/env python3
"""Generate SYNTHETIC test data into tests/db_live/ (tasks, notes, routine, clients, focus).

Everything here is invented. The test harness (harness.py) seeds its fake GitHub backend from db_live/,
so run this once after cloning:   cd tests && python3 make_fixtures.py
Dates are relative to today, so the board always has overdue / today / upcoming / done items.
Re-running overwrites db_live/. Edit the lists below to add more cases for your own features.
"""
import json, os, random, shutil, datetime as dt

random.seed(7)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "db_live")
shutil.rmtree(OUT, ignore_errors=True)
for c in ("tasks", "notes", "routine", "clients", "focus"):
    os.makedirs(os.path.join(OUT, c))

today = dt.date.today()
def day(n): return (today + dt.timedelta(days=n)).isoformat()
def ms(n): return int(dt.datetime.combine(today + dt.timedelta(days=n), dt.time(10, 0)).timestamp() * 1000)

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
for k, v in T.items(): put("tasks", k, v)

# --- notes (AI/assistant notes + user notes) ---
for i, (by, resolved) in enumerate([("claude", False), ("claude", True), ("user", False), ("user", False)], 1):
    put("notes", f"n-fix-{i:02d}", {"area": areas[i % 5], "by": by, "createdAt": ms(-i), "d": day(-i),
                                      "resolved": resolved, "review": False, "text": f"Sample note {i}."})
# --- routine: last 14 days ---
for n in range(14):
    put("routine", day(-n), {"d": day(-n), "done": {"sabah": n % 3 != 0, "ward": n % 2 == 0}})
# --- clients ---
for i, (name, mode) in enumerate([("Acme", "single"), ("Globex", "single"), ("Initech", "single")], 1):
    put("clients", f"c-fix-{i}", {"createdAt": ms(-60), "mode": mode, "name": name, "since": day(-60), "target": None})
# --- focus sessions ---
for i in range(12):
    tid = f"t-fix-{(i % 8) + 1:02d}"
    put("focus", f"f-fix-{i:02d}", {"area": areas[i % 5], "at": ms(-(i % 6)), "client": "", "date": day(-(i % 6)),
                                     "min": random.choice([25, 25, 50]), "taskId": tid, "title": T[tid]["title"]})
print("wrote", sum(len(f) for _, _, f in os.walk(OUT)), "files to", OUT)
