# Sharing on two levels (supabase/space/schema.sql, #115): a project may sit under one parent. A member of the parent sees every
# project under it; a member of one of them sees that one only. Every rule is tried both ways: allowed and refused.
import json, uuid
import testclock
from space_db import SpaceDB, Refused
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
def refused(status, fn, m, word=""):
    try: fn(); ok(False, m + " (it was allowed)")
    except Refused as e: ok(e.status == status and word in e.message, f"{m} ({e})")
new = lambda: str(uuid.uuid4())
day = lambda n: str(testclock.today() + __import__("datetime").timedelta(days=n))

db = SpaceDB()
TABLES = {"projects": "id,name", "project_members": "project_id,role", "project_invites": "id,project_id", "project_deals": "*",
          "project_prices": "*", "project_approvals": "*", "project_items": "*", "project_log": "project_id, at, member_id, entity, entity_id, action, changes"}
rows = lambda uid, t, p: db.sql(uid, f"select {TABLES[t]} from public.{t} where {'id' if t == 'projects' else 'project_id'}='{p}'")["rows"]
sees = lambda uid, p: {t for t in TABLES if rows(uid, t, p)}
state = lambda uid, p: db.rpc(uid, "project_state", p_project=p)
listed = lambda uid: {x["id"]: x for x in db.rpc(uid, "project_list")}
names = lambda uid, p: {m["name"] for m in state(uid, p)["members"] if not m["removed"]}
pid = lambda uid, p: state(uid, p)["me"]
items = lambda uid, p: {i["id"]: i for i in state(uid, p)["items"]}
def make(uid, name, parent=None, me=None):
    p = new(); db.rpc(uid, "project_save", p_id=p, p_name=name, p_parent=parent, p_my_name=me); return p
def join(owner, p, uid, name):
    token = db.rpc(owner, "project_invite_create", p_project=p)["token"]
    return db.rpc(uid, "project_invite_accept", p_token=token, p_name=name)
def item(uid, p, title, who):
    i = new(); db.rpc(uid, "project_item_save", p_project=p, p_id=i, p_kind="video", p_title=title, p_assignees=who); return i
def move(uid, p, to):
    seen = db.rpc(uid, "project_move", p_project=p, p_parent=to)
    return db.rpc(uid, "project_move", p_project=p, p_parent=to, p_confirm=seen["check"])
def remove(uid, p, person): return db.rpc(uid, "project_member_remove", p_project=p, p_person=person)

owner, partner, client, other, outsider = (db.user(f"{n}@example.invalid") for n in ("owner", "partner", "client", "other", "outsider"))

# ----- a parent, two projects under it, one outside
co = make(owner, "الشركة", me="صاحب")
a = make(owner, "مشروع أ", co); b = make(owner, "مشروع ب", co)
solo = make(owner, "مشروع لوحده", me="صاحب")
join(owner, co, partner, "شريك")
join(owner, a, client, "عميل أ")
join(owner, b, other, "عميل ب")
ids = {"owner": pid(owner, co), "partner": pid(partner, co), "client": pid(client, a), "other": pid(other, b)}
for p in (co, a, b):
    i = item(owner, p, "شغل", [ids["owner"]])
    db.rpc(owner, "project_deal_save", p_project=p, p_id=new(), p_count=4, p_starts=day(-1), p_ends=day(20), p_price=100, p_currency="USD")

# ----- a member of the parent sees all children, including later ones
ok(set(listed(partner)) == {co, a, b}, "a member of the parent sees the parent and every project under it, not the one outside")
ok(listed(partner)[a]["parent_id"] == co and listed(partner)[co]["parent_id"] is None, "and which sits under which")
ok(all({"projects", "project_items", "project_deals", "project_prices", "project_log"} <= sees(partner, p) for p in (co, a, b)), "with their work, agreements, prices and log")
later = make(owner, "مشروع جديد", co); item(owner, later, "x", [])
ok(later in listed(partner) and state(partner, later)["items"], "also one added after they joined")
mine = make(partner, "أضافه الشريك", co)
ok(mine in listed(owner) and listed(owner)[mine]["role"] == "owner" and listed(partner)[mine]["role"] == "member", "a partner may add a project under the parent, and it is the parent owner's")

# ----- a member of a child sees only that child
ok(list(listed(client)) == [a] and listed(client)[a]["parent_id"] is None, "a member of one project sees that one only, and no parent")
ok(all(sees(client, p) == set() for p in (co, b, later, solo)), "no row of the parent, a sibling or an outside project, in any table")
for p, what in [(co, "the parent"), (b, "a sibling")]:
    refused(403, lambda: state(client, p), f"nor can they open {what} by its id", "not_member")
    refused(403, lambda: item(client, p, "x", []), f"nor add work to {what}", "not_member")
refused(403, lambda: db.sql(client, "select parent_id from public.projects"), "the parent's id cannot be read from the table")
refused(403, lambda: db.sql(client, "select * from public.people"), "nor who has which account")
refused(403, lambda: db.sql(client, "select user_id from public.project_members"), "nor account ids")
s = json.dumps(state(client, a), ensure_ascii=False)
ok(all(x not in s for x in (co, b, "الشركة", "مشروع ب", "عميل ب", ids["other"])), "nothing of the parent or a sibling is in what they get")
ok(names(client, a) == {"صاحب", "شريك", "عميل أ"}, "the people on their project are there, inherited ones too")
ok(not any(m.get("inherited") for m in state(client, a)["members"]) and {m["name"] for m in state(owner, a)["members"] if m["inherited"]} == {"شريك"}, "only the parent's people are told who is inherited")
refused(403, lambda: make(client, "x", co), "they cannot add a project under the parent", "not_member")
ok(db.sql(client, "select project_id, at, member_id, entity, entity_id, action, changes from public.project_log where changes ? 'parent_id'")["rows"] == [], "the log never names a parent")

# ----- the price and the agreement are for the parent's people
ok(state(client, a)["deals"][0]["count"] == 4 and state(client, a)["deals"][0]["price"] is None and rows(client, "project_prices", a) == [], "a member of one project sees the count, not the price")
ok(not [r for r in rows(client, "project_log", a) if r["entity"] == "price"] and [r for r in rows(partner, "project_log", a) if r["entity"] == "price"], "nor the price in the log")
d = state(owner, a)["deals"][0]
refused(403, lambda: db.rpc(client, "project_deal_save", p_project=a, p_id=d["id"], p_count=9, p_starts=d["starts_on"], p_ends=d["ends_on"], p_version=1), "nor do they change the agreement", "not_yours")
refused(403, lambda: db.rpc(client, "project_deal_approve", p_project=a, p_id=d["id"], p_version=1), "or approve it", "not_yours")

# ----- one level only, held by the database itself
refused(422, lambda: make(owner, "x", a), "nothing goes under a project that has a parent", "one_level")
refused(422, lambda: move(owner, solo, a), "nor is moved there", "one_level")
refused(422, lambda: move(owner, co, solo), "a project with projects under it does not go under another", "one_level")
refused(422, lambda: move(owner, solo, solo), "nor under itself", "one_level")
for sql, why in [(f"update public.projects set parent_id='{a}' where id='{solo}'", "a third level"), (f"update public.projects set parent_id='{solo}' where id='{co}'", "a parent that moves"),
                 (f"update public.projects set parent_id=id where id='{solo}'", "itself")]:
    refused(422, lambda: db.admin(sql), f"even by hand in the database: {why}", "one_level")

# ----- invite, move, archive and remove are the owner's
for uid, p, who in [(partner, co, "a member of the parent"), (partner, a, "a member of the parent, on a child"), (client, a, "a member of a child")]:
    refused(403, lambda: db.rpc(uid, "project_invite_create", p_project=p), f"{who} does not invite", "not_owner")
    refused(403, lambda: db.rpc(uid, "project_invite_email", p_project=p, p_email="x@example.invalid"), f"{who} does not invite by email", "not_owner")
    refused(403, lambda: db.rpc(uid, "project_invite_revoke", p_project=p), f"{who} does not cancel invites", "not_owner")
    refused(403, lambda: db.rpc(uid, "project_move", p_project=p, p_parent=None), f"{who} does not move", "not_owner")
    refused(403, lambda: db.rpc(uid, "project_archive", p_project=p, p_on=True), f"{who} does not archive", "not_owner")
    refused(403, lambda: remove(uid, p, ids["owner"]), f"{who} does not remove", "not_owner")
refused(422, lambda: remove(owner, co, ids["owner"]), "the owner is not removed", "owner_stays")
refused(422, lambda: db.rpc(owner, "project_leave", p_project=co), "and does not walk out", "owner_stays")
foreign = make(outsider, "مشروع غريب", me="غريب")
refused(403, lambda: move(owner, solo, foreign), "nobody moves a project under a parent that is not theirs", "not_member")
join(outsider, foreign, owner, "ضيف")
refused(403, lambda: move(owner, solo, foreign), "nor under one where they are only a member", "not_owner")

# ----- moving asks first, says who gains and loses, and only then happens
join(owner, solo, client, "عميل أ")
db.rpc(owner, "project_deal_save", p_project=solo, p_id=new(), p_count=2, p_starts=day(-1), p_ends=day(20), p_price=50, p_currency="EGP")
old_item = item(client, solo, "شغل قديم", [ids["client"]])
seen = db.rpc(owner, "project_move", p_project=solo, p_parent=co)
ok(seen["moved"] is False and seen["gains"] == ["شريك"] and seen["loses"] == [] and solo not in listed(partner), "asking only: it says who would see it, and nothing moves")
refused(409, lambda: db.rpc(owner, "project_move", p_project=solo, p_parent=co, p_confirm="yes"), "a made-up confirmation is refused", "changed")
join(owner, co, outsider, "جديد")
refused(409, lambda: db.rpc(owner, "project_move", p_project=solo, p_parent=co, p_confirm=seen["check"]), "so is one given before the people changed", "changed")
ids["new"] = pid(outsider, co)
done = move(owner, solo, co)
ok(done["moved"] and set(done["gains"]) == {"شريك", "جديد"} and solo in listed(partner), "confirmed: the parent's people see it")
ok(old_item in items(partner, solo) and any(r["entity_id"] == old_item for r in rows(partner, "project_log", solo)), "its old work and old log too")
ok(listed(client)[solo]["parent_id"] is None and co not in listed(client), "its own member still sees it, and not the parent")
ok(state(client, solo)["deals"][0]["price"] is None, "and no longer the price")
tp = item(owner, solo, "على الشريك", [ids["partner"]]); td = item(owner, solo, "خلّصه الشريك", [ids["partner"]])
db.rpc(partner, "project_item_stage", p_project=solo, p_id=td, p_from="todo", p_to="delivered")
tc = item(owner, solo, "على العميل", [ids["client"], ids["partner"]])
seen = db.rpc(owner, "project_move", p_project=solo, p_parent=None)
ok(seen["gains"] == [] and set(seen["loses"]) == {"شريك", "جديد"}, "moving out says who stops seeing it")
move(owner, solo, None)
ok(solo not in listed(partner) and sees(partner, solo) == set(), "and they see nothing of it")
x = items(owner, solo)
ok(x[tp]["assignees"] == [] and x[td]["assignees"] == [] and x[tc]["assignees"] == [ids["client"]], "what was on them is on nobody now, the others stay")
ok(x[td]["done_by"] == ids["partner"] and {m["name"] for m in state(client, solo)["members"] if m["removed"]} == {"شريك"}, "who did the work keeps their name")
db.rpc(client, "project_item_stage", p_project=solo, p_id=tp, p_from="todo", p_to="doing"); ok(items(client, solo)[tp]["stage"] == "doing", "work on nobody can be taken up by a member")
ok(listed(client)[solo]["role"] == "member" and state(client, solo)["deals"][0]["price"] == 50, "outside a parent its members see the price again")

# ----- removing: from a child while inherited, from the parent while also on a child
join(owner, co, client, "عميل أ")     # on «a» by themself, and now on the parent too
ta = item(owner, a, "على العميل في أ", [ids["client"]])
r = remove(owner, a, ids["client"])
ok(r == {"still_sees": True, "also_on": []} and a in listed(client) and items(owner, a)[ta]["assignees"] == [ids["client"]], "removed from a child they also inherit: it says they still see it, and nothing is unassigned")
refused(409, lambda: remove(owner, a, ids["partner"]), "there is nothing to remove from a child they only inherit", "inherited")
refused(409, lambda: db.rpc(client, "project_leave", p_project=a), "nor to leave", "inherited")
join(owner, co, other, "عميل ب")     # on «b» by themself, and now on the parent too
tb = item(owner, b, "على التاني في ب", [ids["other"]]); ta2 = item(owner, a, "على التاني في أ", [ids["other"]])
r = remove(owner, co, ids["other"])
ok(r == {"still_sees": False, "also_on": [b]}, f"removed from the parent: it says they are still on a child {r}")
ok(set(listed(other)) == {b} and items(owner, a)[ta2]["assignees"] == [] and items(owner, b)[tb]["assignees"] == [ids["other"]], "they lose what they inherited, keep what they were added to")
tp1 = item(owner, a, "على الشريك في أ", [ids["partner"]]); tp2 = item(owner, b, "على الشريك في ب", [ids["partner"]])
remove(owner, co, ids["partner"])
ok(listed(partner) == {} and items(owner, a)[tp1]["assignees"] == [] and items(owner, b)[tp2]["assignees"] == [], "removed from the parent with no child of their own: nothing left, nothing on them")
refused(403, lambda: state(partner, a), "and no way in", "not_member")
r = db.rpc(client, "project_leave", p_project=co); ok(set(listed(client)) == {solo} and items(owner, a)[ta]["assignees"] == [], "leaving does the same")
refused(403, lambda: db.rpc(client, "project_leave", p_project=a), "one who is not on it cannot leave it", "not_member")

# ----- links and email invites for a child show the child only
t = db.rpc(owner, "project_invite_create", p_project=a)["token"]
peek = db.rpc(None, "project_invite_peek", p_token=t)
ok(set(peek) == {"project", "by", "expires_at"} and peek["project"] == "مشروع أ", "a link to a child names the child and who invites, nothing above it")
db.rpc(owner, "project_invite_email", p_project=a, p_email="client@example.invalid")
w = db.rpc(client, "project_invites_mine")
ok(len(w) == 1 and w[0]["project"] == "مشروع أ" and "الشركة" not in str(w), "so does an email invite")
db.rpc(client, "project_invite_answer", p_id=w[0]["id"], p_yes=True, p_name="عميل أ"); ok(a in listed(client) and co not in listed(client), "and accepting it opens the child only")
db.rpc(owner, "project_invite_revoke", p_project=a)
join(owner, co, partner, "شريك")
refused(409, lambda: db.rpc(owner, "project_invite_email", p_project=a, p_email="partner@example.invalid"), "who inherits a child is not invited to it", "already_in")

# ----- ten people on any project, the inherited ones counted
top = make(owner, "حد الأعضاء", me="صاحب"); kid = make(owner, "ابن", top); kid2 = make(owner, "ابن تاني", top)
u = [db.user(f"m{n}@example.invalid") for n in range(12)]
for n in range(6): join(owner, top, u[n], f"أب {n}")
for n in range(6, 9): join(owner, kid, u[n], f"ابن {n}")
refused(409, lambda: join(owner, kid, u[9], "ابن 9"), "the eleventh on a child does not fit, the parent's people counted", "full")
refused(409, lambda: join(owner, top, u[9], "أب 9"), "nor one more on the parent: a child would have eleven", "full")
refused(409, lambda: db.rpc(owner, "project_invite_email", p_project=top, p_email="x@example.invalid"), "nor an email invite for one", "full")
join(owner, kid2, u[9], "ابن 9"); ok(True, "another child still has room")
join(owner, top, u[6], "ابن 6"); ok(True, "one who is on the child already may join the parent")
big = make(owner, "كبير", me="صاحب")
for n in range(9, 12): join(owner, big, u[n], f"ك {n}")
refused(409, lambda: move(owner, big, top), "a move that would pass ten is refused", "full")

# ----- archiving
refused(409, lambda: (item(u[0], kid, "مفتوح", [pid(u[0], kid)]), db.rpc(owner, "project_archive", p_project=kid, p_on=True)), "a child with someone's open work is not archived", "has_open")
db.rpc(owner, "project_archive", p_project=kid2, p_on=True); ok(kid2 not in listed(u[0]) and kid2 not in listed(u[9]), "an archived child is gone for everyone")
refused(403, lambda: db.rpc(u[0], "project_archive", p_project=kid2, p_on=False), "a member does not bring it back", "not_owner")
db.rpc(owner, "project_archive", p_project=kid2, p_on=False); ok(kid2 in listed(u[9]), "the owner does")
db.rpc(owner, "project_archive", p_project=top, p_on=True); ok(top not in listed(u[0]) and kid not in listed(u[0]) and kid not in listed(u[7]), "an archived parent takes its children with it")
refused(403, lambda: state(u[7], kid), "for the child's own members too", "not_member")
db.rpc(owner, "project_archive", p_project=top, p_on=False); ok({top, kid} <= set(listed(u[0])) and kid in listed(u[7]), "and brings them back")

# ----- the owner's account is deleted
o1, p1, c1 = (db.user(f"{n}@example.invalid") for n in ("o1", "p1", "c1"))
t1 = make(o1, "أب", me="أول"); k1 = make(o1, "ابن", t1)
join(o1, k1, c1, "عميل")     # on the child longest
join(o1, t1, p1, "شريك")
db.rpc(o1, "delete_my_account")
ok(listed(p1)[t1]["role"] == "owner" and listed(p1)[k1]["role"] == "owner" and listed(c1)[k1]["role"] == "member", "a member of the parent takes over, never one who is on a child only")
o2, c2 = db.user("o2@example.invalid"), db.user("c2@example.invalid")
t2 = make(o2, "أب 2", me="أول"); k2 = make(o2, "ابن 2", t2); empty = make(o2, "فاضي", t2)
join(o2, k2, c2, "عميل")
link = db.rpc(o2, "project_invite_create", p_project=k2)["token"]
work = item(o2, k2, "على الصاحب", [pid(o2, k2)])
db.rpc(o2, "delete_my_account")
ok(set(listed(c2)) == {k2} and listed(c2)[k2]["role"] == "member", "with nobody on the parent, the child goes on for its members and none of them becomes owner")
ok(items(c2, k2)[work]["assignees"] == [], "what was on the deleted account is on nobody")
refused(403, lambda: db.rpc(c2, "project_invite_create", p_project=k2), "so nobody invites", "not_owner")
ok(db.rpc(None, "project_invite_peek", p_token=link) is None, "and no open link is left")
ok(db.admin(f"select 1 from public.projects where id in ('{t2}','{empty}') and archived_at is null and parent_id is null")["rows"] == [], "the parent with nobody is closed, the empty child hidden with it")

# ===== found by the review =====
def fresh(*n): return [db.user(f"{x}@example.invalid") for x in n]
def family(o, *members):
    top = make(o, "عيلة", me="صاحب"); kid = make(o, "ابنها", top)
    for uid, p, name in members: join(o, top if p == "top" else kid, uid, name)
    return top, kid
def priced(o, p): db.rpc(o, "project_deal_save", p_project=p, p_id=new(), p_count=1, p_starts=day(-1), p_ends=day(9), p_price=999, p_currency="USD")
price = lambda uid, p: state(uid, p)["deals"][0]["price"]
waiting = lambda uid: [w["project"] for w in db.rpc(uid, "project_invites_mine")]
invite = lambda o, p, mail: db.rpc(o, "project_invite_email", p_project=p, p_email=f"{mail}@example.invalid")

# an account deletion never opens the price, or an archived project, to who is on one project only
o, c = fresh("ra", "rb"); top, kid = family(o, (c, "kid", "عميل")); priced(o, kid); db.rpc(o, "delete_my_account")
ok(price(c, kid) is None and rows(c, "project_prices", kid) == [] and not state(c, kid)["money"], "a project left without an owner does not show its members the price")
refused(403, lambda: db.rpc(c, "project_save", p_id=kid, p_name="x", p_version=0), "nor let them rename it", "not_yours")
ok([r for r in rows(c, "project_log", kid) if "owner" in r["changes"]], "and the log says it lost its owner")
o, c = fresh("rc", "rd"); top, kid = family(o, (c, "kid", "عميل")); db.rpc(o, "project_archive", p_project=top, p_on=True); db.rpc(o, "delete_my_account")
ok(listed(c) == {}, "deleting the account does not bring an archived family back")

# invites do not outlive the reason for them
o, z = fresh("re", "rf"); top, kid = family(o); invite(o, kid, "rf"); join(o, top, z, "زائر")
remove(o, top, pid(z, top)); ok(waiting(z) == [], "removing someone also cancels the invites waiting for them under it")
o, z = fresh("rg", "rh"); top, kid = family(o); join(o, kid, z, "زائر"); invite(o, top, "rh"); remove(o, kid, pid(z, kid))
ok(waiting(z) == [], "and, removed from a child, the one to its parent")
o, m = fresh("ri", "rj"); top, kid = family(o, (m, "top", "زميل")); link = db.rpc(o, "project_invite_create", p_project=kid)["token"]; move(o, kid, None)
ok(db.rpc(None, "project_invite_peek", p_token=link) is None, "moving a project out cancels the link someone who lost it may hold")
o, h, late = fresh("rk", "rl", "rm"); top, kid = family(o, (h, "top", "شريك")); link = db.rpc(o, "project_invite_create", p_project=top)["token"]; invite(o, kid, "rm"); db.rpc(o, "delete_my_account")
ok(db.rpc(None, "project_invite_peek", p_token=link) is None and waiting(late) == [], "a deleted owner's invites do not let people into the new owner's projects")

# moving out says who starts seeing the price; names stay one per person
o, c = fresh("rn", "ro"); top, kid = family(o, (c, "kid", "عميل"))
ok(db.rpc(o, "project_move", p_project=kid, p_parent=None)["sees_price"] == ["عميل"], "moving out says who will start seeing the price")
seen = db.rpc(o, "project_move", p_project=kid, p_parent=None); db.rpc(o, "project_move", p_project=kid, p_parent=None, p_confirm=seen["check"])
ok(db.rpc(o, "project_move", p_project=kid, p_parent=None, p_confirm=seen["check"])["moved"], "a confirmed move sent again (the answer got lost) is fine")
o, x, y = fresh("rp", "rq", "rr"); top, kid = family(o, (x, "top", "علي")); solo2 = make(o, "تاني", me="صاحب"); join(o, solo2, y, "علي")
refused(409, lambda: db.rpc(o, "project_move", p_project=solo2, p_parent=top), "a move that puts two people with one name together is refused", "name_taken")
refused(409, lambda: join(o, kid, y, "علي"), "a name on the parent is taken under it", "name_taken")
refused(409, lambda: join(o, kid, y, "صاحب"), "so is the owner's", "name_taken")
refused(409, lambda: db.rpc(o, "project_save", p_id=top, p_name="عيلة", p_my_name="علي"), "the owner cannot take a member's name by sending the project again", "name_taken")
db.rpc(x, "project_save", p_id=top, p_name="اسم جديد", p_version=0)
refused(409, lambda: db.rpc(o, "project_save", p_id=top, p_name="عيلة", p_my_name="صاحب"), "nor does a late resend undo a rename", "changed")
refused(422, lambda: db.rpc(o, "project_move", p_project=None, p_parent=top), "moving nothing is refused", "bad_project")

# a member of one project learns nothing from how a call is refused; only the owner makes a project a parent
o, c, m = fresh("rs", "rt", "ru"); top, kid = family(o, (c, "kid", "عميل")); lone = make(o, "لوحده", me="صاحب"); join(o, lone, m, "عضو")
for uid, p, what in [(c, kid, "a member of a child"), (m, lone, "a member of a project by itself")]:
    refused(403, lambda: make(uid, "x", p), f"{what} does not put a project under it", "not_owner")
    ok(not db.rpc(uid, "project_save", p_id=p, p_name=state(uid, p)["name"]), f"{what} sending it again gets the same answer")

# a deleted account keeps its name on old work under the parent; who came back counts from when they came back
o, a, b = fresh("rv", "rw", "rx"); top, kid = family(o, (a, "top", "أول"), (b, "top", "تاني")); aid = pid(a, top)
w = item(a, kid, "شغله", [aid]); db.rpc(a, "project_item_stage", p_project=kid, p_id=w, p_from="todo", p_to="delivered"); db.rpc(a, "delete_my_account")
ok([x["name"] for x in state(o, kid)["members"] if x["id"] == aid] == ["أول"], "a deleted parent member keeps their name on the work under it")
o, a, b = fresh("ry", "rz", "sa"); top, kid = family(o, (a, "top", "أول"), (b, "top", "تاني")); remove(o, top, pid(a, top)); join(o, top, a, "أول"); db.rpc(o, "delete_my_account")
ok(listed(b)[top]["role"] == "owner" and listed(a)[top]["role"] == "member", "the one who has been there longest without a break takes over")

# removal keeps the name, and a repeated removal answers the same
o, m = fresh("sb", "sc"); top, kid = family(o, (m, "top", "زميل")); mid = pid(m, top); join(o, lone := make(o, "آخر", me="صاحب"), m, "زميل")
item(o, kid, "له", [mid]); rev = state(o, kid)["rev"]; remove(o, top, mid)
ok([x["name"] for x in state(o, kid)["members"] if x["id"] == mid and x["removed"]] == ["زميل"] and state(o, kid)["rev"] > rev, "their name stays on work under the parent, and it is news there")
ok(remove(o, top, mid) == {"still_sees": False, "also_on": []}, "removing again (the answer got lost) is fine")
o, m = fresh("sd", "se"); top, kid = family(o, (m, "kid", "ابن")); join(o, top, m, "ابن"); mid = pid(m, top)
remove(o, kid, mid); ok(remove(o, kid, mid)["still_sees"], "so is removing again from a child they still inherit")

# the log, the revisions and the archive
o, m = fresh("sf", "sg"); top, kid = family(o, (m, "top", "زميل")); free = make(o, "حر", me="صاحب")
before = state(o, top)["rev"]; move(o, free, top)
ok([r for r in rows(m, "project_log", top) if r["entity_id"] == free] and state(o, top)["rev"] > before, "a move is written in the parent's log")
ok([r for r in rows(o, "project_log", top) if r["entity"] == "invite"] and not [r for r in rows(m, "project_log", top) if r["entity"] == "invite"], "who was invited is in the owner's log only")
link = db.rpc(o, "project_invite_create", p_project=kid)["token"]; invite(o, kid, "sh"); db.rpc(o, "project_archive", p_project=kid, p_on=True)
ok(db.admin(f"select 1 from public.project_invites where project_id='{kid}' and used_at is null and revoked_at is null")["rows"] == [], "archiving cancels the invites")
ok([x["id"] for x in db.rpc(o, "project_archived")] == [kid] and db.rpc(m, "project_archived") == [], "the owner, only, can list what is archived, to bring it back")
db.rpc(o, "project_archive", p_project=top, p_on=True)
refused(409, lambda: db.rpc(o, "project_archive", p_project=kid, p_on=False), "nothing is brought back under an archived parent", "gone")
ok([x["id"] for x in db.rpc(o, "project_archived")] == [top], "which is listed for the parent only")

# ----- closed by default
ok(db.admin("select relname from pg_class where relnamespace='public'::regnamespace and relkind='r' and not relrowsecurity")["rows"] == [], "row level security is on for every table")
ok(db.admin("select p.proname from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname in ('public','share_private') and prosecdef and not coalesce(proconfig,'{}') @> array['search_path=\"\"']")["rows"] == [], "every security definer function has an empty search_path")
db.close()
print(len(fails), "failures")
