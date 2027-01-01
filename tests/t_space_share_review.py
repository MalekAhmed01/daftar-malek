# What the review of the shared projects' database (#154) found. Each case was seen to go wrong before its fix.
import datetime, uuid
import testclock
from space_db import SpaceDB, Refused
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
def word(fn):
    try: fn(); return "allowed"
    except Refused as e: return f"{e.status} {e.message}"
new = lambda: str(uuid.uuid4())
day = lambda n: (testclock.today() + datetime.timedelta(days=n)).isoformat()
db = SpaceDB(); U = {n: db.user(f"{n}@example.invalid") for n in ("owner", "partner", "client", "other", "third")}
def rpc(who, fn, **a): return db.rpc(U[who], "project_" + fn, **a)
state = lambda who, p: rpc(who, "state", p_project=p)
pid = lambda who, p: state(who, p)["me"]
def make(who, name, parent=None): p = new(); rpc(who, "save", p_id=p, p_name=name, p_parent=parent, p_my_name=who); return p
def invite(p, who, by="owner"): rpc(by, "invite_email", p_project=p, p_email=f"{who}@example.invalid")
def answer(who, yes=True, i=None): i = i or rpc(who, "invites_mine")[-1]["id"]; rpc(who, "invite_answer", p_id=i, p_yes=yes, p_name=who); return i
def add(p, who, by="owner"): invite(p, who, by); answer(who)
def item(who, p, on=(), kind="video"): i = new(); rpc(who, "item_save", p_project=p, p_id=i, p_kind=kind, p_title="شغل", p_assignees=list(on)); return i
def deliver(p, i, on=None):
    rpc("owner", "item_stage", p_project=p, p_id=i, p_from="todo", p_to="delivered")
    if on is not None: db.admin(f"update public.project_items set done_on='{day(on)}' where id='{i}'")
def deal(p, start, end=60, old=None, **k): d = new(); rpc("owner", "deal_save", p_project=p, p_id=d, p_count=9, p_starts=day(start), p_ends=day(end), p_replaces=old, **k); return d
held = lambda p: {i["id"]: i["deal_id"] for i in state("owner", p)["items"]}
def move(p, to): a = rpc("owner", "move", p_project=p, p_parent=to); return a, rpc("owner", "move", p_project=p, p_parent=to, p_confirm=a["check"])

co = make("owner", "الشركة"); kid = make("owner", "عميل", co); add(co, "partner")

# ----- an invite to one project, then the project moves out: it would now open the price
deal(kid, -5, p_price=777, p_currency="EGP"); invite(kid, "client"); link = rpc("owner", "invite_create", p_project=kid)["token"]
item("owner", kid, [pid("partner", kid)], "task"); both = item("owner", kid, [pid("partner", kid), pid("owner", kid)], "task")
asked, _ = move(kid, None)
ok(rpc("client", "invites_mine") == [] and "invite_dead" in word(lambda: rpc("client", "invite_accept", p_token=link, p_name="c")), "a move cancels the invites that were given before it, by email and by link")
ok(asked.get("cancels") == 2, f"and says so before it is confirmed {asked.get('cancels')}")
ok(asked["loses"] == ["partner"] and asked.get("unassigns") == 1, f"it also says how much open work will be on nobody {asked.get('unassigns')}")
move(kid, co)

# ----- an agreement written before its first day: what is delivered meanwhile belongs to the one still running
p = make("owner", "اتفاقات"); a = deal(p, -30, 5); early = item("owner", p); again = item("owner", p); deliver(p, again, -3); b = deal(p, 6, 36, a)
deliver(p, early); ok(held(p)[early] == a, "a delivery before the new agreement's first day counts on the closed one")
rpc("owner", "item_stage", p_project=p, p_id=again, p_from="delivered", p_to="todo"); deliver(p, again); ok(held(p)[again] == a, "also one taken back and delivered again")
# ----- three agreements
q = make("owner", "تلاتة"); a = deal(q, -50, -20); x = item("owner", q); deliver(q, x, -10); y = item("owner", q); deliver(q, y, -40); b = deal(q, -3, 9, a)
ok(held(q) == {x: a, y: a}, "both are on the first"); c = deal(q, -15, 9, b); ok(held(q) == {x: None, y: a}, "a third that starts earlier takes what is after its first day, whichever agreement held it")
rpc("owner", "deal_save", p_project=q, p_id=c, p_count=9, p_starts=day(-5), p_ends=day(9), p_version=1); ok(held(q) == {x: a, y: a}, "and moving that day gives it back to the one that had started by then")
early = item("owner", q); deliver(q, early, -60); rpc("owner", "deal_save", p_project=q, p_id=c, p_count=9, p_starts=day(-6), p_ends=day(9), p_version=2); ok(held(q)[early] is None, "what was delivered before any agreement is on none")

# ----- one written by mistake and replaced, then the replacement ends too: it keeps what it held
r = make("owner", "غلطة"); a = deal(r, -50, -20); b = deal(r, -3, 9, a); c = deal(r, -15, 9, b); v = item("owner", r); deliver(r, v, -2); deal(r, 5, 40, c)
ok(held(r) == {v: c}, "a video stays on the agreement that replaced a mistaken one, not on the mistake")
# ----- «remove» cannot be used on somebody who was never there, to try addresses against a name
target = pid("partner", co); solo = make("client", "لوحدي"); invite(solo, "partner", "client")
ok("409 gone" in word(lambda: rpc("client", "member_remove", p_project=solo, p_person=target)) and len(state("client", solo)["invites"]) == 1, "removing a stranger is refused and cancels nothing")
# ----- removing twice (the first answer was lost), after they had made work there
z = make("owner", "إعادة"); add(z, "other"); him = pid("other", z); item("other", z); take = lambda: rpc("owner", "member_remove", p_project=z, p_person=him)
first = take(); link = rpc("owner", "invite_create", p_project=z)["token"]; ok(word(take) == "allowed" and take() == first, f"the same request again gets the same answer ({word(take)})")
ok(rpc("other", "invite_peek", p_token=link) is not None, "and leaves alone a link made meanwhile")
# ----- also on a project that is put away
away = make("owner", "في الأرشيف", co); add(away, "other"); add(co, "other"); rpc("owner", "archive", p_project=away, p_on=True)
ok(rpc("owner", "member_remove", p_project=co, p_person=pid("other", co))["also_on"] == [away], "removing from a parent also names the archived project they are still on")
# ----- the name of who changed something stays readable in the log
add(co, "third"); rpc("third", "save", p_id=kid, p_name="عميل بعد التعديل", p_version=0); him = pid("third", co); rpc("owner", "member_remove", p_project=co, p_person=him)
ok("third" in [m["name"] for m in state("owner", kid)["members"] if m["id"] == him and m["removed"]], "who renamed a project keeps their name there after leaving")

# ----- limits
big = make("owner", "كبير"); one = make("owner", "تحته", big); me = db.admin(f"select person_id p from public.project_members where project_id='{big}'")["rows"][0]["p"]
db.admin(f"insert into public.project_items (id, project_id, kind, title, assignees, created_by) select gen_random_uuid(), '{big}', 'task', 'x', '{{}}', '{me}' from generate_series(1, 3000)")
ok("too_many" in word(lambda: item("owner", big)), "a project holds 3000 items at most, so nobody can fill it until it stops opening")
db.admin(f"insert into public.projects (id, parent_id, name, created_by, archived_at) select gen_random_uuid(), '{big}', 'x', '{me}', now() from generate_series(1, 199)")
ok(word(lambda: make("owner", "جديد", big)) == "allowed", "archived projects do not use up the places under a parent")
db.admin(f"insert into public.projects (id, parent_id, name, created_by) select gen_random_uuid(), '{big}', 'x', '{me}' from generate_series(1, 198)"); rpc_old = db.admin(f"select id from public.projects where parent_id='{big}' and archived_at is not null limit 1")["rows"][0]["id"]
db.admin(f"insert into public.project_members (project_id, person_id, user_id, name, role) values ('{rpc_old}', '{me}', '{U['owner']}', 'owner', 'owner')")
ok("too_many" in word(lambda: rpc("owner", "archive", p_project=rpc_old, p_on=False)), "but bringing one back needs a place")
full = make("owner", "عشرة"); sub = make("owner", "تحت العشرة", full); crowd = []
for n in range(9): u = f"g{n}"; U[u] = db.user(u + "@example.invalid"); crowd.append(u); add(sub, u)
rpc("owner", "archive", p_project=sub, p_on=True); ok(word(lambda: add(full, "partner")) == "allowed", "nor do the people of an archived project use up the ten")
ok("409 full" in word(lambda: rpc("owner", "archive", p_project=sub, p_on=False)), "but it does not come back with eleven")

old = db.admin(f"with x as (select id from public.project_items where project_id='{big}' limit 1) update public.project_items i set archived_at=now() from x where i.id=x.id returning i.id")["rows"][0]["id"]; item("owner", big)
ok("too_many" in word(lambda: rpc("owner", "item_archive", p_project=big, p_id=old, p_on=False)), "nor by archiving items and bringing them back")
# ----- arguments
ok("bad_deal" in word(lambda: deal(z, 0, p_price="NaN", p_currency="EGP")), "a price must be a number")
ok("422 bad_project" in word(lambda: rpc("owner", "save", p_id=None, p_name="x", p_my_name="o")), "a project without an id is refused in words")
i = item("owner", z); ok("422 bad_item" in word(lambda: rpc("owner", "item_save", p_project=z, p_id=i, p_kind="task", p_title="شغل", p_assignees=[], p_rev=0)), "a video does not become a task, and it is not answered as if it did")
hid = ["\u200b", "\u200f\u202e", "\u2060\ufeff", "\u200d", "\u00ad", "\U000E0041"]; ok(all("bad_text" in word(lambda h=h: make("owner", h)) for h in hid), "a name of invisible characters is empty")
invite(z, "partner"); w = rpc("partner", "invites_mine")[-1]["id"]
ok(all("name_taken" in word(lambda n=n: rpc("partner", "invite_answer", p_id=w, p_yes=True, p_name=n)) for n in ("own\u200ber", "own\u200der", "\u202aowner", "ｏｗｎｅｒ", "owner \u200d", "owner \u2800", "owner\U000E0041", "owner\U000E0100")), "nor can someone carry the owner's name with an invisible difference")
family = "أسرة 👨\u200d👩\u200d👧"; f = make("owner", family); ok(state("owner", f)["name"] == family, "an emoji made of several stays whole")

# ----- #130: taken off one project, the open link to the parent does not bring them back
top = make("owner", "أصل"); kid = make("owner", "فرع", top); add(kid, "client"); link = rpc("owner", "invite_create", p_project=top)["token"]
rpc("owner", "member_remove", p_project=kid, p_person=next(m["id"] for m in state("owner", kid)["members"] if m["name"] == "client"))
ok("invite_dead" in word(lambda: rpc("client", "invite_accept", p_token=link, p_name="client")), "removed from a project under a parent: the open link to the parent is cancelled too")
other = make("owner", "فرع ثان", top); add(other, "third"); link = rpc("owner", "invite_create", p_project=top)["token"]; rpc("third", "leave", p_project=other)
ok("invite_dead" in word(lambda: rpc("third", "invite_accept", p_token=link, p_name="third")), "and when they left by themselves")
# the log's own number is one counter for everybody: the gaps in it would tell how much is written where the reader cannot see
for col in ("id", "xmin"): ok("403" in word(lambda c=col: db.sql(U["client"], f"select {c} from public.project_log")), f"the log does not show «{col}»")
for t in ("project_items", "project_deals", "project_prices", "project_approvals"): ok("403" in word(lambda t=t: db.sql(U["client"], f"select xmin from public.{t}")), f"nor does {t} show the database's own counter")
for u in (U["client"], None): ok(word(lambda u=u: db.sql(u, "select last_value from public.project_log_id_seq")) != "allowed", "nor is the counter itself read, by a member or a visitor")
ok(db.sql(U["owner"], "select project_id, at, member_id, entity, entity_id, action, changes from public.project_log limit 1")["rows"], "the rest of it is read as before")
# a new project sent again after somebody renamed it
again = new(); rpc("owner", "save", p_id=again, p_name="أول", p_my_name="owner"); rpc("owner", "save", p_id=again, p_name="ثان", p_my_name="owner")
ok(state("owner", again)["name"] == "ثان", "a new project sent again with a corrected name takes it")
rpc("owner", "save", p_id=again, p_name="بعد التعديل", p_version=0)
ok("409 changed" in word(lambda: rpc("owner", "save", p_id=again, p_name="ثان", p_my_name="owner")) and state("owner", again)["name"] == "بعد التعديل", "but not after a rename")

# ----- my own name in a space: everywhere in it at once, and only mine
def me_named(p, n, who="owner"): return rpc(who, "member_name", p_project=p, p_name=n)
names = lambda who, p: {m["name"] for m in state(who, p)["members"] if not m["removed"]}
top = make("owner", "أسماؤنا"); kid = make("owner", "عميل أ", top); add(top, "partner"); add(kid, "client"); other = make("owner", "مساحة أخرى"); v = state("client", kid)["rev"]
me_named(top, "  صاحب   المساحة ")
ok(names("owner", top) == {"صاحب المساحة", "partner"} and names("client", kid) == {"صاحب المساحة", "partner", "client"}, "my new name shows in the space and in every client of it, also to who is on one client only: %s %s" % (names("owner", top), names("client", kid)))
ok(state("client", kid)["rev"] > v and names("owner", other) == {"owner"}, "their page hears of it, and my other spaces keep the name I have there")
me_named(top, "الشريك", "partner"); ok(names("client", kid) == {"صاحب المساحة", "الشريك", "client"}, "a partner changes their own")
v = state("owner", top)["rev"]; me_named(top, "الشريك", "partner"); ok(state("owner", top)["rev"] == v, "the same name sent again changes nothing")
for n in ("صاحب المساحة", "client", "cl\u200bient"): ok("409 name_taken" in word(lambda n=n: me_named(top, n, "partner")), "not a name somebody else has, in the space or in a client under it: " + repr(n))
ok("409 name_taken" in word(lambda: me_named(kid, "الشريك", "client")), "nor, for who is on one client only, one of the people above")
me_named(kid, "عميلنا", "client"); ok(names("owner", kid) == {"صاحب المساحة", "الشريك", "عميلنا"}, "who is on one client only changes it there")
ok("409 inherited" in word(lambda: me_named(kid, "x", "partner")), "a name that comes from the space is changed in the space")
for n in ("", "  ", "س" * 41, None): ok("422 bad_text" in word(lambda n=n: me_named(top, n)), "refused: " + repr(n)[:12])
ok("403 not_member" in word(lambda: me_named(top, "متسلل", "third")) and "403 not_member" in word(lambda: me_named(top, "x", "client")), "a stranger, or who is on one client only, changes nothing in the space")
rpc("owner", "member_remove", p_project=top, p_person=pid("partner", top)); ok("not_member" in word(lambda: me_named(top, "عدت", "partner")), "nor who was removed")
ok({"name"} <= {k for r in db.sql(U["owner"], "select changes from public.project_log where entity='member' and action='update'")["rows"] for k in r["changes"]}, "the change is in the log")
# left, came back, took another name, left again: the old work carries the last name, and the old one may be somebody else's by then
top = make("owner", "رجوع"); kid = make("owner", "عميل", top); add(top, "partner"); i = item("partner", kid, kind="task"); rpc("partner", "item_stage", p_project=kid, p_id=i, p_from="todo", p_to="done"); me = pid("partner", kid)
rpc("partner", "leave", p_project=top); add(top, "partner"); me_named(top, "اسمي الأخير", "partner"); rpc("partner", "leave", p_project=top)
ok([m["name"] for m in state("owner", kid)["members"] if m["id"] == me] == ["اسمي الأخير"], "old work shows the last name somebody had: %s" % [m["name"] for m in state("owner", kid)["members"]])
# a new space sent again after its owner took another name
again = new(); rpc("owner", "save", p_id=again, p_name="أول", p_my_name="محمد"); me_named(again, "أبو علي"); rpc("owner", "save", p_id=again, p_name="أول", p_my_name="محمد")
ok(names("owner", again) == {"أبو علي"}, "a new space sent again does not bring back the name I left")
ok(not [r for r in db.sql(U["owner"], "select changes from public.project_log where entity='member'")["rows"] if "named_at" in r["changes"]], "and the log says only the name")
db.close(); print(len(fails), "failures")
