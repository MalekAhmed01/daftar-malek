"""The shared space under parallel writes: a real Postgres in Docker, many connections at once. Run by hand after a change to
supabase/space/schema.sql (CI has no Docker, and PGlite, which the other tests use, has one connection):
  python3 tests/space_locks.py            the pairs, one by one, then 20 seconds of random writes
  python3 tests/space_locks.py 60         60 seconds of random writes
It starts its own container (postgres:17, no network port, data in memory) and removes it at the end. All data is invented."""
import json, os, random, re, subprocess, sys, threading, time, uuid
S = os.path.dirname(os.path.abspath(__file__)); BOX = "daftar-space-locks-%d" % os.getpid(); fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m, flush=True); c or fails.append(m)
STUB = re.search(r"await db\.exec\(`(.*?)`\);", open(f"{S}/space_db.mjs", encoding="utf8").read(), re.S)[1]   # Supabase's roles and auth.uid(), the same as in the other tests
FILES = [f"{S}/storage_stub.sql", f"{S}/../supabase/beta/schema.sql", f"{S}/../supabase/space/schema.sql"]

class Conn:
    """one connection, as somebody (None: the project's owner in the SQL editor)"""
    def __init__(self, uid=None):
        self.uid = uid
        self.p = subprocess.Popen(["docker", "exec", "-i", BOX, "sh", "-c", "exec psql -XqAt -U postgres 2>&1"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,   # 2>&1 inside: Docker mixes the order of two streams
            text=True, encoding="utf8", bufsize=1)
        self.send("\\set VERBOSITY verbose\nset statement_timeout='15s'"); self.read()
    def send(self, sql): self.p.stdin.write(sql + ";\n\\echo <<:SQLSTATE>>\n"); self.p.stdin.flush()
    def read(self):
        out = []
        for l in self.p.stdout:
            m = re.match(r"<<(.*)>>$", l)
            if m: return (m[1], "".join(out).strip())
            out.append(l)
        raise RuntimeError("psql ended: " + "".join(out))
    def do(self, sql): self.send(sql); return self.read()
    def begin(self):
        self.do("begin")
        if self.uid: self.do("select set_config('request.jwt.claims', '%s', true) \\g /dev/null\nset local role authenticated" % json.dumps({"sub": self.uid, "role": "authenticated"}))
    def end(self): self.do("commit")
    def call(self, sql):
        """one request, as PostgREST makes it: (error word or '', answer)"""
        self.begin(); r = self.do(sql); self.end(); return word(r)
    def close(self): self.p.stdin.close(); self.p.wait(10)
def word(r):
    if r[0] == "00000": return ("", r[1])
    m = re.search(r"ERROR:\s+\S+:\s*(.*)", r[1]); assert m, r   # an error without its text is never read as «done»
    return (m[1].strip() if r[0].startswith("PT") else r[0] + " " + m[1].strip(), "")
def q(x): return "null" if x is None else "'%s'" % str(x).replace("'", "''")
def fn(name, *a): return "select public.%s(%s)" % (name, ", ".join(x if isinstance(x, str) and x.startswith("array[") else str(x).lower() if isinstance(x, (bool, int)) else q(x) for x in a))
def who(*ids): return "array[%s]::uuid[]" % ", ".join(map(q, ids))
new = lambda: str(uuid.uuid4())

# what must hold at any moment, whatever ran together
RULES = {
 "three levels": "select count(*) from public.projects a join public.projects b on b.id=a.parent_id where b.parent_id is not null",
 "more than ten people on a project": "select count(*) from public.projects p where p.archived_at is null and (select count(*) from share_private.people_on(p.id))>10",
 "a parent with members and no owner": "select count(*) from public.projects p where p.parent_id is null and p.archived_at is null and exists (select 1 from public.projects c where c.parent_id=p.id) and not exists (select 1 from public.project_members m where m.project_id=p.id and m.role='owner' and m.removed_at is null)",
 "a project whose owner is not its parent's": "select count(*) from public.projects c join public.project_members o on o.project_id=c.parent_id and o.role='owner' and o.removed_at is null where not exists (select 1 from public.project_members m where m.project_id=c.id and m.role='owner' and m.removed_at is null and m.person_id=o.person_id)",
 "a member without an account": "select count(*) from public.project_members m join public.people w on w.id=m.person_id where m.removed_at is null and (w.user_id is null or m.user_id is null)",
 "open work on somebody who cannot see it": "select count(*) from public.project_items i, unnest(i.assignees) a where i.archived_at is null and a not in (select share_private.people_on(i.project_id))",
 "two people with one name": "select count(*) from public.projects p join public.project_members a on a.project_id in (p.id,p.parent_id) and a.removed_at is null join public.project_members b on b.project_id in (p.id,p.parent_id) and b.removed_at is null and b.person_id<>a.person_id and share_private.name_key(a.name)=share_private.name_key(b.name)",
 "two current agreements": "select count(*) from (select 1 from public.project_deals where archived_at is null group by project_id having count(*)>1) x",
 "an open invite to something archived": "select count(*) from public.project_invites i join public.projects p on p.id=i.project_id where p.archived_at is not null and i.used_at is null and i.revoked_at is null",
}
def rules(at):
    bad = [n for n, s in RULES.items() if ADM.do(s) != ("00000", "0")]; ok(not bad, at + ": everything still holds" + ("" if not bad else ": " + ", ".join(bad)))

def user(tag):
    uid = new(); ADM.do("insert into auth.users (id, email, email_confirmed_at) values ('%s', '%s@example.com', now())" % (uid, tag + uid[:8])); return uid
def space(owner, name="مساحة", parent=None):
    pid = new(); c = Conn(owner); r = c.call(fn("project_save", pid, name, parent, None if parent else "صاحب")); c.close(); assert not r[0], r; return pid
def link(owner, pid): c = Conn(owner); r = c.call(fn("project_invite_create", pid)); c.close(); assert not r[0], r; return json.loads(r[1])["token"]
def join(uid, owner, pid, name): t = link(owner, pid); c = Conn(uid); r = c.call(fn("project_invite_accept", t, name)); c.close(); assert not r[0], r
def person(uid): return ADM.do("select id from public.people where user_id='%s'" % uid)[1]
def waits(c): return ADM.do("select count(*) from pg_stat_activity where wait_event_type='Lock'")[1] != "0"

def pair(name, a, sa, b, sb, want):
    """a's request runs and is not committed yet when b's comes. want(word of a, word of b) says if the two answers are right"""
    A, B = Conn(a), Conn(b); A.begin(); ra = word(A.do(sa)); B.begin(); B.send(sb); held = False
    for _ in range(40):
        if waits(B): held = True; break
        time.sleep(.02)
    A.end(); rb = word(B.read()); B.end(); A.close(); B.close()
    ok(held and want(ra[0], rb[0]), f"{name}: the second waits, then: {ra[0] or 'done'} / {rb[0] or 'done'}{'' if held else ' (IT DID NOT WAIT)'}"); rules(name); return ra, rb

def pairs():
    o, a, b = user("o"), user("a"), user("b"); p = space(o); t = link(o, p)
    pair("two people open one link", a, fn("project_invite_accept", t, "ألف"), b, fn("project_invite_accept", t, "باء"), lambda x, y: (x, y) == ("", "invite_dead"))
    t = link(o, p); c = user("c")
    pair("the same person opens it twice", b, fn("project_invite_accept", t, "باء"), b, fn("project_invite_accept", t, "باء"), lambda x, y: x == "" and y in ("", "invite_dead"))
    pair("a link is cancelled while it is used", o, fn("project_invite_revoke", p, None), c, fn("project_invite_accept", link(o, p), "جيم"), lambda x, y: (x, y) == ("", "invite_dead"))
    # the tenth and the eleventh, by two ways in that do not cancel each other
    full = space(o, "ممتلئة"); ms = [user("m") for _ in range(8)]
    for i, m in enumerate(ms): join(m, o, full, "عضو %d" % i)
    child = space(o, "تحتها", full); l1, l2 = link(o, full), link(o, child)
    pair("the tenth and the eleventh person", a, fn("project_invite_accept", l1, "عاشر"), b, fn("project_invite_accept", l2, "حادي عشر"), lambda x, y: (x, y) == ("", "full"))
    pr = space(o, "أسماء"); ch = space(o, "فرع", pr); l1, l2 = link(o, pr), link(o, ch)
    pair("one name for two people", a, fn("project_invite_accept", l1, "سارة"), b, fn("project_invite_accept", l2, "سارة"), lambda x, y: (x, y) == ("", "name_taken"))
    w = space(o, "عمل"); join(a, o, w, "ألف"); join(b, o, w, "باء"); pa, pb = person(a), person(b)
    pair("somebody is removed while they write", o, fn("project_member_remove", w, pa), a, fn("project_item_save", w, new(), "task", "مهمة", who()), lambda x, y: (x, y) == ("", "not_member"))
    pair("somebody is removed while work is put on them", o, fn("project_member_remove", w, pb), o, fn("project_item_save", w, new(), "task", "مهمة", who(pb)), lambda x, y: (x, y) == ("", "bad_who"))
    join(a, o, w, "ألف"); join(b, o, w, "باء")
    pair("work is put on somebody who is leaving", o, fn("project_item_save", w, new(), "task", "مهمة", who(pb)), b, fn("project_leave", w), lambda x, y: (x, y) == ("", ""))
    i = new(); Conn(o).call(fn("project_item_save", w, i, "video", "فيديو", who()))
    pair("two people move one video", o, fn("project_item_stage", w, i, "todo", "doing"), a, fn("project_item_stage", w, i, "todo", "draft"), lambda x, y: (x, y) == ("", "changed"))
    pair("two people edit one video", o, fn("project_item_save", w, i, "video", "أول", who(), None, 1), a, fn("project_item_save", w, i, "video", "ثان", who(), None, 1), lambda x, y: (x, y) == ("", "changed"))
    d = lambda: fn("project_deal_save", w, new(), 4, "2027-01-01", "2027-01-31", None, None)
    pair("two agreements at once", o, d(), a, d(), lambda x, y: (x, y) == ("", "changed"))
    one = new(); s = fn("project_item_save", w, one, "task", "مرة واحدة", who())
    pair("one request sent twice", o, s, o, s, lambda x, y: (x, y) == ("", ""))
    n = new(); s = fn("project_save", n, "جديد", None, "صاحب")
    pair("one new project sent twice", o, s, o, s, lambda x, y: x == "" and y in ("", "changed"))
    x, y_, z = space(o, "س"), space(o, "ص"), space(o, "ع")
    ck = lambda p, up: json.loads(Conn(o).call(fn("project_move", p, up))[1])["check"]
    pair("two projects move under each other", o, fn("project_move", x, y_, ck(x, y_)), o, fn("project_move", y_, x, ck(y_, x)), lambda a, b: a == "" and b in ("changed", "one_level"))
    pair("a project moves while one is added under it", o, fn("project_save", new(), "تحت ع", z), o, fn("project_move", z, y_, ck(z, y_)), lambda a, b: a == "" and b in ("changed", "one_level"))
    k = space(o, "أصل"); m = space(o, "ينتقل"); t = link(o, m); c1 = ck(m, k)
    pair("somebody joins a project that is moving", o, fn("project_move", m, k, c1), c, fn("project_invite_accept", t, "جيم"), lambda a, b: a == "" and b in ("changed", "invite_dead"))
    t = link(o, k)
    pair("somebody joins a project that is archived", o, fn("project_archive", k, True), c, fn("project_invite_accept", t, "جيم"), lambda a, b: (a, b) == ("", "invite_dead"))
    # accounts deleted by the project's owner in Supabase
    gone = lambda u: "delete from auth.users where id='%s'" % u
    o2, h, j = user("o"), user("h"), user("j"); g = space(o2, "يحذف صاحبها"); join(h, o2, g, "وريث"); t = link(o2, g)
    pair("somebody joins while the owner's account is deleted", None, gone(o2), j, fn("project_invite_accept", t, "جيم"), lambda a, b: (a, b) == ("", "invite_dead"))
    o3, h3 = user("o"), user("h"); g3 = space(o3, "ثانية"); join(h3, o3, g3, "وريث")
    pair("a project is added while the owner's account is deleted", None, gone(o3), h3, fn("project_save", new(), "تحتها", g3), lambda a, b: a == "")
    o4, j4 = user("o"), user("j"); g4 = space(o4, "ثالثة"); t = link(o4, g4)
    pair("an account is deleted while it joins", j4, fn("project_invite_accept", t, "جيم"), None, gone(j4), lambda a, b: (a, b) == ("", ""))
    o5, j5 = user("o"), user("j"); g5 = space(o5, "رابعة"); t = link(o5, g5)
    pair("somebody joins while their account is deleted", None, gone(j5), j5, fn("project_invite_accept", t, "جيم"), lambda a, b: a == "" and b.startswith("23503"))   # their token still works for a moment: nothing is written
    o6 = user("o")
    pair("the owner makes a project while the account is deleted", o6, fn("project_save", new(), "أخيرة", None, "صاحب"), None, gone(o6), lambda a, b: (a, b) == ("", ""))

    # a deletion holds the account's row, and a write under the parent needs it: they must not wait for each other in a circle
    o7, h7 = user("o"), user("h"); g7 = space(o7, "خامسة"); space(o7, "فرع", g7); join(h7, o7, g7, "وريث"); A, B = Conn(h7), Conn(o7)
    A.begin(); w1 = word(A.do(fn("project_save", g7, "اسم جديد", None, None, 0))); B.begin(); B.send("select public.delete_my_account()"); held = any(waits(B) or time.sleep(.02) for _ in range(100))
    w2 = word(A.do(fn("project_save", new(), "عميل جديد", g7))); A.end(); w3 = word(B.read()); B.end(); A.close(); B.close()
    ok(held and (w1[0], w2[0], w3[0]) == ("", "", ""), f"a partner adds a project while the owner deletes the account: {w1[0] or 'done'} / {w2[0] or 'done'} / {w3[0] or 'done'}"); rules("then")
    # a project moves away while somebody on it deletes the account: the new parent is locked only after the old hold is let go
    o9, m9, q9 = user("o"), user("m"), user("q"); x9, y9 = space(o9, "تنتقل"), space(o9, "الأصل الجديد"); join(m9, o9, x9, "عضو"); t9, c9 = link(o9, y9), json.loads(Conn(o9).call(fn("project_move", x9, y9))[1])["check"]
    A, B, C = Conn(o9), Conn(m9), Conn(q9); A.begin(); w1 = word(A.do(fn("project_move", x9, y9, c9))); B.begin(); B.send("select public.delete_my_account()"); one = any(waits(B) or time.sleep(.02) for _ in range(100))
    C.begin(); C.send(fn("project_invite_accept", t9, "قادم")); two = any(ADM.do("select count(*) from pg_stat_activity where wait_event_type='Lock'")[1] == "2" or time.sleep(.02) for _ in range(100)); A.end(); w3 = word(C.read()); C.end(); w2 = word(B.read()); B.end(); [c.close() for c in (A, B, C)]
    ok(one and two and (w1[0], w2[0], w3[0]) == ("", "", ""), f"a project moves while a member deletes the account and somebody joins the new parent: {w1[0] or 'done'} / {w2[0] or 'done'} / {w3[0] or 'done'}"); rules("after the three")
    o8, h8 = user("o"), user("h"); g8 = space(o8, "سادسة"); join(h8, o8, g8, "شريك")
    pair("a new project is sent again while a partner renames it", h8, fn("project_save", g8, "اسم الشريك", None, None, 0), o8, fn("project_save", g8, "سادسة", None, "صاحب"), lambda x, y: (x, y) == ("", "changed"))
    ok(ADM.do("select name from public.projects where id='%s'" % g8)[1] == "اسم الشريك", "the partner's name stays")

    oa, ha, ja = user("o"), user("h"), user("j"); ga = space(oa, "سابعة"); ka = space(oa, "فرع", ga); join(ha, oa, ga, "شريك"); t = link(oa, ka)
    pair("one person takes a name while another joins with it", ha, fn("project_member_name", ga, "سارة"), ja, fn("project_invite_accept", t, "سارة"), lambda x, y: (x, y) == ("", "name_taken"))
    pair("two people take one name", ha, fn("project_member_name", ga, "نور"), oa, fn("project_member_name", ga, "نور"), lambda x, y: (x, y) == ("", "name_taken"))

def storm(seconds, workers=8):
    """random writes by people who share projects; only answers the page knows, no deadlock, and every rule holds at the end"""
    users = [user("u%d" % i) for i in range(14)]; tops = []; spare = [user("s%d" % i) for i in range(60)]; gone = set()
    for u in users[:4]:
        tops.append((u, space(u, "أصل"))); c = Conn(u); c.call(fn("project_save", new(), "فرع", tops[-1][1])); c.close()
    stop = time.time() + seconds; odd, n, seen, lock, done = [], [0], {}, threading.Lock(), [0]; links = []
    def work(k):
        r = random.Random(k); me = Conn(); real = me.call
        def call(sql):
            """every answer is looked at, also of the questions in between"""
            w, a = real(sql)
            if re.match(r"[0-9A-Z]{5} ", w) and not (w.startswith("23503") and me.uid in gone):   # a deleted account's token still works for a moment
                with lock: odd.append(w + " <- " + sql[:90])
            return w, a
        me.call = call
        while time.time() < stop:
            u = r.choice(users)
            me.uid = u; ids = [x["id"] for x in json.loads(me.call(fn("project_list"))[1] or "[]")]; pid = r.choice(ids) if ids else None
            st = json.loads(me.call(fn("project_state", pid))[1] or "{}") if pid else {}; on = [m["id"] for m in st.get("members", []) if not m["removed"]]; items = st.get("items", [])
            it = r.choice(items) if items else None; other = r.choice(ids) if ids else None; act = r.randrange(14); s = None
            if r.random() < .01 and spare and u in users:
                gone.add(u); w, _ = me.call("select public.delete_my_account()")
                with lock:
                    if u in users and spare: users[users.index(u)] = spare.pop()
                continue
            if act == 0 or not pid: s = fn("project_invite_accept", r.choice(links), "شخص %s" % r.choice([u[:4], "واحد"])) if links else None
            elif act == 1:
                w, a = me.call(fn("project_invite_create", pid))
                if not w: links.append(json.loads(a)["token"])
            elif act in (2, 3): s = fn("project_item_save", pid, new(), r.choice(["video", "task"]), "عمل", who(*r.sample(on, min(len(on), r.randrange(3)))))
            elif act in (4, 5) and it: s = fn("project_item_stage", pid, it["id"], it["stage"], r.choice(["doing", "delivered"] if it["kind"] == "video" else ["todo", "done"]))
            elif act == 6 and it: s = fn("project_item_archive", pid, it["id"], True)
            elif act == 7 and on: s = fn("project_member_remove", pid, r.choice(on))
            elif act == 8: s = fn("project_leave", pid) if r.random() < .4 else None
            elif act == 9: s = fn("project_save", new(), "فرع", pid)
            elif act == 10:
                up = r.choice([None, other]); w, a = me.call(fn("project_move", pid, up))
                if not w: s = fn("project_move", pid, up, json.loads(a)["check"])
            elif act == 11: s = fn("project_deal_save", pid, new(), 3, "2027-01-01", "2027-02-01", 100, "EGP", "", "", None, (st.get("deals") or [{}])[0].get("id"))
            elif act == 12 and r.random() < .3: s = fn("project_archive", pid, r.random() < .5)
            elif act == 13: s = fn("project_member_name", pid, r.choice(["سارة", "نور", "واحد", "ش" + str(r.randrange(9))]))
            if not s: continue
            w, _ = me.call(s)
            with lock:
                n[0] += 1; seen[w or "done"] = seen.get(w or "done", 0) + 1
        me.close(); done[0] += 1
    ts = [threading.Thread(target=work, args=(k,)) for k in range(workers)]; [t.start() for t in ts]; [t.join() for t in ts]; ok(done[0] == workers, "every worker got to the end")
    print("    answers:", dict(sorted(seen.items(), key=lambda x: -x[1])))
    ok(n[0] > 100 and not odd, f"{n[0]} random writes from {workers} connections at once, and {len(gone)} deleted accounts: no deadlock and no unknown error {odd[:4]}"); rules("after them")

subprocess.run(["docker", "run", "-d", "--rm", "--name", BOX, "--network", "none", "--tmpfs", "/var/lib/postgresql/data", "--memory", "1g", "-e", "POSTGRES_HOST_AUTH_METHOD=trust", "postgres:17"], check=True, stdout=subprocess.DEVNULL)
try:
    for _ in range(60):
        if subprocess.run(["docker", "exec", BOX, "psql", "-XqAt", "-h", "127.0.0.1", "-U", "postgres", "-c", "select 1"], capture_output=True).returncode == 0: break
        time.sleep(.5)
    for n, sql in [("Supabase stand-in", STUB)] + [(f, open(f, encoding="utf8").read()) for f in FILES + FILES[2:]]:   # the last one twice: it is safe to run again
        r = subprocess.run(["docker", "exec", "-i", BOX, "psql", "-Xq", "-U", "postgres", "-v", "ON_ERROR_STOP=1", "-1"], input=sql, capture_output=True, text=True); assert r.returncode == 0, (n, r.stderr[-600:])
    r = subprocess.run(["docker", "exec", "-i", BOX, "psql", "-Xq", "-U", "postgres"], input=open(f"{S}/../supabase/space/rls_test.sql", encoding="utf8").read(), capture_output=True, text=True)
    ok("ALL PASSED" in r.stderr and "FAILED" not in r.stderr, "rls_test.sql on Postgres 17: " + (re.search(r"ERROR:\s*(.{0,160})", r.stderr) or [0, r.stderr[-200:]])[1])
    ADM = Conn(); pairs(); storm(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
finally: subprocess.run(["docker", "rm", "-f", BOX], capture_output=True)
print(len(fails), "failures"); sys.exit(1 if fails else 0)
