# The shared space's database (supabase/space/schema.sql) on a real Postgres: who sees what, who may change what, the log, and conflicts.
import datetime, uuid
import testclock
from space_db import SpaceDB, Refused
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
def refused(status, fn, m, word=""):
    try: fn(); ok(False, m + " (it was allowed)")
    except Refused as e: ok(e.status == status and word in e.message, f"{m} ({e})")
new = lambda: str(uuid.uuid4())
day = lambda n: (testclock.today() + datetime.timedelta(days=n)).isoformat()
TABLES = ["spaces", "space_members", "space_invites", "space_clients", "space_deals", "space_prices", "space_approvals", "space_items", "space_log"]
READ = {"space_members": "id", "space_invites": "id"}   # these two hide a column, so «select *» is refused for everybody

db = SpaceDB()
nour, tarek, sara = db.user("nour@example.invalid"), db.user("tarek@example.invalid"), db.user("sara@example.invalid")
count = lambda uid, t: len(db.sql(uid, f"select {READ.get(t, '*')} from public.{t}")["rows"])
state = lambda uid: db.rpc(uid, "space_state", p_space=sp)
item = lambda uid, i: next((x for x in state(uid)["items"] if x["id"] == i), None)

# ----- a space and an invite for one person
sp = new(); db.rpc(nour, "space_create", p_id=sp, p_name="شغل نور وطارق", p_my_name="نور")
db.rpc(nour, "space_create", p_id=sp, p_name="شغل نور وطارق", p_my_name="نور")
ok(db.rpc(nour, "space_list") == [{"id": sp, "name": "شغل نور وطارق", "role": "owner"}], "sending the same new space twice makes one space")
db.rpc(nour, "space_create", p_id=sp, p_name="اسم اتصلّح", p_my_name="نورا"); ok(db.rpc(nour, "space_list")[0]["name"] == "اسم اتصلّح" and state(nour)["members"][0]["name"] == "نورا", "sent again with a corrected name (the first answer got lost): the correction is kept")
db.rpc(nour, "space_create", p_id=sp, p_name="شغل نور وطارق", p_my_name="نور")
me_n = state(nour)["me"]
inv = db.rpc(nour, "space_invite_create", p_space=sp)
left = datetime.datetime.fromisoformat(inv["expires_at"]) - datetime.datetime.now(datetime.timezone.utc)
ok(datetime.timedelta(days=6, hours=23) < left <= datetime.timedelta(days=7), "an invite lasts 7 days")
peek = db.rpc(None, "space_invite_peek", p_token=inv["token"])
ok(peek["space"] == "شغل نور وطارق" and peek["by"] == "نور" and set(peek) == {"space", "by", "expires_at"}, "a visitor with the link sees who invites, to what, and until when, only")
ok(db.rpc(None, "space_invite_peek", p_token="0" * 64) is None, "a made-up link shows nothing")
ok(inv["token"] not in str(db.admin("select * from public.space_invites")["rows"]) + str(db.admin("select * from public.space_log")["rows"]), "the link itself is not stored, only its hash")
refused(422, lambda: db.rpc(tarek, "space_invite_accept", p_token=inv["token"], p_name="  "), "a name is needed", "bad_text")
refused(409, lambda: db.rpc(tarek, "space_invite_accept", p_token=inv["token"], p_name=" نور "), "two people cannot carry one name", "name_taken")
ok(db.rpc(tarek, "space_invite_accept", p_token=inv["token"], p_name="طارق") == sp, "the partner joins")
ok(db.rpc(tarek, "space_invite_accept", p_token=inv["token"], p_name="طارق") == sp, "opening it again when already in is fine")
refused(410, lambda: db.rpc(sara, "space_invite_accept", p_token=inv["token"], p_name="سارة"), "a used link does not let a second person in", "invite_dead")
ok(db.rpc(None, "space_invite_peek", p_token=inv["token"]) is None, "a used link shows nothing")
me_t = state(tarek)["me"]
ok({m["name"]: m["role"] for m in state(tarek)["members"]} == {"نور": "owner", "طارق": "partner"}, "both see who is in")
ok("user_id" not in str(state(tarek)), "account ids do not reach the page")

# ----- clients and the agreement
c1, c2 = new(), new()
db.rpc(nour, "space_client_save", p_space=sp, p_id=c1, p_name="أكاديمية سطور"); db.rpc(tarek, "space_client_save", p_space=sp, p_id=c2, p_name="كافيه ركن")
db.rpc(nour, "space_client_save", p_space=sp, p_id=c1, p_name="أكاديمية سطور")
ok([c["name"] for c in state(tarek)["clients"]] == ["أكاديمية سطور", "كافيه ركن"], "a client added by one is there for the other, once")
refused(409, lambda: db.rpc(nour, "space_client_save", p_space=sp, p_id=c1, p_name="عميل تاني"), "the same new id with another name is not taken for the first one", "changed")
refused(409, lambda: db.rpc(tarek, "space_client_save", p_space=sp, p_id=new(), p_name="كافيه  ركن"), "the same client twice is refused", "name_taken")
db.rpc(tarek, "space_client_save", p_space=sp, p_id=c1, p_name="سطور", p_rev=0)
refused(409, lambda: db.rpc(nour, "space_client_save", p_space=sp, p_id=c1, p_name="أكاديمية", p_rev=0), "renaming from an old copy is refused", "changed")
D = dict(p_count=3, p_starts=day(-10), p_ends=day(20), p_price=100, p_currency="USD", p_terms="تعديلين", p_link="https://example.com/c")
d1 = new(); db.rpc(nour, "space_deal_save", p_space=sp, p_client=c1, p_id=d1, **D)
deal = lambda uid=None: next((x for x in state(uid or nour)["deals"] if x["client_id"] == c1), None)
appr = lambda: {a["member_id"] for a in deal()["approvals"]}
ok(deal(tarek)["count"] == 3 and float(deal(tarek)["price"]) == 100 and deal()["currency"] == "USD", "the partner sees the agreement and its price")
ok(appr() == {me_n}, "who wrote it has agreed, the other has not yet")
db.rpc(nour, "space_deal_save", p_space=sp, p_client=c1, p_id=d1, **D); ok(deal()["version"] == 1, "sending the same new agreement twice is fine")
for diff in [{"p_price": 150}, {"p_count": 4}, {"p_terms": ""}, {"p_link": ""}, {"p_ends": day(21)}]:
    refused(409, lambda: db.rpc(nour, "space_deal_save", p_space=sp, p_client=c1, p_id=d1, **{**D, **diff}), f"but not with other words {diff}", "changed")
refused(409, lambda: db.rpc(nour, "space_deal_save", p_space=sp, p_client=c2, p_id=d1, **D), "nor for another client", "changed")
db.rpc(tarek, "space_deal_approve", p_space=sp, p_id=d1, p_version=1); db.rpc(tarek, "space_deal_approve", p_space=sp, p_id=d1, p_version=1)
ok(appr() == {me_n, me_t}, "both agreed")
db.rpc(nour, "space_deal_save", p_space=sp, p_client=c1, p_id=d1, p_version=1, **D)
ok(deal()["version"] == 1 and appr() == {me_n, me_t}, "saving with no change keeps both approvals")
db.rpc(tarek, "space_deal_save", p_space=sp, p_client=c1, p_id=d1, p_version=1, **{**D, "p_price": 150})
ok(deal()["version"] == 2 and appr() == {me_t}, "an edit, even of the price only, needs approval again")
refused(409, lambda: db.rpc(nour, "space_deal_save", p_space=sp, p_client=c1, p_id=d1, p_version=1, **D), "saving over the other's edit is refused", "changed")
refused(409, lambda: db.rpc(nour, "space_deal_approve", p_space=sp, p_id=d1, p_version=1), "nobody agrees to a text that changed under them", "changed")
for bad, why in [({"p_link": "javascript:alert(1)"}, "a script link"), ({"p_link": "https://a b"}, "a link with a space"), ({"p_count": 0}, "zero videos"), ({"p_ends": day(-11)}, "an end before the start"),
                 ({"p_ends": "infinity"}, "an endless date"), ({"p_price": -1}, "a negative price"), ({"p_currency": None}, "a price without a currency"), ({"p_currency": "<b>"}, "a made-up currency")]:
    refused(422, lambda: db.rpc(nour, "space_deal_save", p_space=sp, p_client=c1, p_id=d1, p_version=2, **{**D, **bad}), "the agreement refuses " + why)
refused(409, lambda: db.rpc(nour, "space_deal_save", p_space=sp, p_client=c1, p_id=new(), **D), "a second agreement does not replace the first unnoticed", "changed")

# ----- videos, tasks and the counter
def add(uid, title, who, kind="video", c=None, due=None):
    i = new(); db.rpc(uid, "space_item_save", p_space=sp, p_client=c or c1, p_id=i, p_kind=kind, p_title=title, p_assignees=who, p_due=due); return i
def stage(uid, i, a, b): db.rpc(uid, "space_item_stage", p_space=sp, p_id=i, p_from=a, p_to=b)
def counted(uid):
    d = deal(uid); return sum(1 for x in state(uid)["items"] if x["client_id"] == c1 and x["stage"] == "delivered" and not x["deal_id"] and x["done_on"] >= d["starts_on"])
v1 = add(nour, "الفيديو التعريفي", [me_n], due=day(3)); t1 = add(nour, "مونتاج", [me_n], "task")
for a, b in [("todo", "doing"), ("doing", "draft"), ("draft", "changes")]:
    stage(nour, v1, a, b); ok(counted(tarek) == 0, f"«{b}» is not a delivery")
stage(nour, t1, "todo", "done"); ok(counted(tarek) == 0, "a finished task does not move the counter")
stage(nour, v1, "changes", "delivered")
ok(counted(tarek) == 1 and counted(nour) == 1, "«delivered» moves it for both")
x = item(tarek, v1); ok(x["done_by"] == me_n and x["done_on"] == testclock.today().isoformat(), "the other sees who delivered it and the day in Cairo")
stage(nour, v1, "delivered", "changes")
x = item(tarek, v1); ok(counted(tarek) == 0 and x["stage"] == "changes" and x["done_by"] is None and x["done_on"] is None, "undo gives it back for both")
refused(422, lambda: stage(nour, t1, "done", "delivered"), "a task cannot be delivered")
refused(422, lambda: stage(nour, v1, "changes", "done"), "a video cannot be just done")
refused(403, lambda: stage(tarek, v1, "changes", "delivered"), "nobody delivers the other's video", "not_yours")
refused(403, lambda: db.rpc(tarek, "space_item_save", p_space=sp, p_client=c1, p_id=v1, p_kind="video", p_title="x", p_assignees=[me_t], p_due=None, p_rev=item(nour, v1)["rev"]), "nobody edits or takes the other's item", "not_yours")
refused(403, lambda: db.rpc(tarek, "space_item_archive", p_space=sp, p_id=v1, p_on=True), "nobody archives the other's item", "not_yours")
both = add(tarek, "نراجع الصفحة", [me_n, me_t], "task")
stage(nour, both, "todo", "done"); ok(item(tarek, both)["done_by"] == me_n, "a task on both: one finishes it, the other sees who")
stage(tarek, both, "todo", "done"); ok(item(tarek, both)["done_by"] == me_n, "finishing it again at the same moment changes nothing")
stage(tarek, both, "done", "todo"); ok(item(nour, both)["stage"] == "todo", "the other one can bring it back")
stage(nour, both, "todo", "done")
refused(409, lambda: stage(nour, v1, "doing", "draft"), "a stage change from an old copy is refused", "changed")
r = item(nour, v1)["rev"]; E = dict(p_space=sp, p_client=c1, p_id=v1, p_kind="video", p_assignees=[me_n], p_due=day(5))
db.rpc(nour, "space_item_save", p_title="عنوان جديد", p_rev=r, **E)
refused(409, lambda: db.rpc(nour, "space_item_save", p_title="عنوان تاني", p_rev=r, **E), "an edit from an old copy (another tab) is refused", "changed")
ok(item(tarek, v1)["title"] == "عنوان جديد" and item(tarek, v1)["due_on"] == day(5), "the first edit stays")
for who, why in [([], "nobody"), ([new()], "a stranger"), (None, "null")]:
    refused(422, lambda: add(nour, "x", who), "an item cannot be on " + why)
ok(item(nour, add(nour, "x", [me_n, me_n]))["assignees"] == [me_n], "the same person twice counts once")
refused(422, lambda: add(nour, " \n ", [me_n]), "an item needs a title", "bad_text"); refused(422, lambda: add(nour, "ا" * 201, [me_n]), "a title has a limit", "bad_text")
gone = add(nour, "غلط", [me_n]); db.rpc(nour, "space_item_archive", p_space=sp, p_id=gone, p_on=True); ok(item(tarek, gone) is None, "an archived item goes away for both")
ok(db.admin(f"select title from public.space_items where id='{gone}'")["rows"], "and is still in the database")
db.rpc(nour, "space_item_archive", p_space=sp, p_id=gone, p_on=False); ok(item(tarek, gone) is not None, "and can come back")
db.rpc(nour, "space_item_archive", p_space=sp, p_id=gone, p_on=True); refused(409, lambda: stage(nour, gone, "todo", "doing"), "an archived item does not move", "gone"); db.rpc(nour, "space_item_archive", p_space=sp, p_id=gone, p_on=False)
N = dict(p_space=sp, p_client=c1, p_id=new(), p_kind="video", p_title="فيديو  أ", p_assignees=[me_n], p_due=day(1))
db.rpc(nour, "space_item_save", **N); db.rpc(nour, "space_item_save", **N); ok(sum(x["title"] == "فيديو أ" for x in state(tarek)["items"]) == 1, "sending the same new video twice makes one")
for diff in [{"p_title": "فيديو ب"}, {"p_client": c2}, {"p_assignees": [me_n, me_t]}, {"p_due": None}, {"p_kind": "task"}]:
    refused(409, lambda: db.rpc(nour, "space_item_save", **{**N, **diff}), f"another video under the same id is not reported as saved {list(diff)}", "changed")
db.rpc(nour, "space_item_archive", p_space=sp, p_id=N["p_id"], p_on=True); refused(409, lambda: db.rpc(nour, "space_item_save", **N), "nor one that was archived since", "changed")
stage(nour, v1, "changes", "delivered")
refused(409, lambda: db.rpc(nour, "space_item_archive", p_space=sp, p_id=v1, p_on=True), "a delivered video cannot be archived out of the counter", "finished")

# ----- the next agreement: its first day splits the videos. Delivered before it = the old one's, from that day on = the new one's
early = add(nour, "اتسلم قبل الاتفاق", [me_n]); stage(nour, early, "todo", "delivered"); db.admin(f"update public.space_items set done_on='{day(-11)}' where id='{early}'")
db.admin(f"update public.space_items set done_on='{day(-1)}' where id='{v1}'")   # delivered yesterday: the old agreement's
d2 = new(); db.rpc(nour, "space_deal_save", p_space=sp, p_client=c1, p_id=d2, p_replaces=d1, **{**D, "p_starts": day(0), "p_ends": day(30)})
ok(deal()["id"] == d2 and counted(tarek) == 0, "videos delivered before the new one starts are not counted in it")
ok(item(nour, v1)["deal_id"] == d1 and item(nour, early)["deal_id"] is None, "only the ones it counted stay with it, not one delivered before it began")
refused(409, lambda: db.rpc(tarek, "space_deal_approve", p_space=sp, p_id=d1, p_version=2), "a closed agreement is not approved", "changed")
v2 = add(nour, "فيديو الاتفاق الجديد", [me_n]); stage(nour, v2, "todo", "delivered"); ok(counted(tarek) == 1, "a new delivery is")
stage(nour, v1, "delivered", "changes"); stage(nour, v1, "changes", "delivered"); ok(counted(tarek) == 2, "a video taken back and delivered again counts now")

# ----- archiving a client
refused(403, lambda: db.rpc(tarek, "space_client_archive", p_space=sp, p_id=c1, p_on=True), "a partner does not archive a client the other added", "not_yours")
tv = add(tarek, "ريل", [me_t], c=c2)
refused(409, lambda: db.rpc(nour, "space_client_archive", p_space=sp, p_id=c2, p_on=True), "archiving a client must not hide open work of the other", "has_open")
joint = add(tarek, "على الاتنين", [me_n, me_t], "task", c=c2); stage(tarek, tv, "todo", "delivered")
refused(409, lambda: db.rpc(tarek, "space_client_archive", p_space=sp, p_id=c2, p_on=True), "nor work that is on both", "has_open")
stage(tarek, joint, "todo", "done"); stage(tarek, tv, "delivered", "todo")
db.rpc(tarek, "space_client_archive", p_space=sp, p_id=c2, p_on=True); ok(all(x["id"] != tv for x in state(nour)["items"]) and len(state(nour)["clients"]) == 1, "who added it can archive it")
refused(409, lambda: add(tarek, "x", [me_t], c=c2), "nothing is added to an archived client", "gone")
refused(409, lambda: db.rpc(tarek, "space_deal_save", p_space=sp, p_client=c2, p_id=new(), **D), "nor an agreement", "gone")
db.rpc(tarek, "space_client_archive", p_space=sp, p_id=c2, p_on=False); ok(item(nour, tv) is not None, "and bring it back with its work")

# ----- the log is written by the database, and nobody can change it
log = lambda e: db.sql(tarek, f"select * from public.space_log where entity='{e}' order by id")["rows"]
mv = [r for r in log("item") if r["entity_id"] == v1 and "due_on" in r["changes"] and r["action"] == "update"]
ok(mv and mv[0]["changes"]["due_on"] == [day(3), day(5)] and mv[0]["member_id"] == me_n and mv[0]["client_id"] == c1, "a moved deadline is in the log: from, to, by whom")
ok([r["changes"]["price"] for r in log("price")][:2] == [[None, 100], [100, 150]] and not any("price" in r["changes"] for r in log("deal")), "a price change is logged on its own, apart from the agreement")
ok({"invite", "member", "client", "deal", "approval", "price", "item"} <= {r["entity"] for r in db.sql(nour, "select entity from public.space_log")["rows"]}, "every part writes to the log")
nameless = [r["entity_id"] for r in db.sql(nour, "select member_id, entity_id from public.space_log")["rows"] if not r["member_id"]]
ok(sorted(nameless) == sorted([early, v1]), "every line has a name, except the two days moved above by hand, as no person")

# ----- a renewal written late: what was delivered since its first day counts on it, and moving that day moves the line
c9 = new(); db.rpc(nour, "space_client_save", p_space=sp, p_id=c9, p_name="عميل الشهر")
jan = new(); db.rpc(nour, "space_deal_save", p_space=sp, p_client=c9, p_id=jan, **{**D, "p_starts": day(-35), "p_ends": day(-5)})
def done_on(n):
    i = add(nour, f"فيديو يوم {n}", [me_n], c=c9); stage(nour, i, "todo", "delivered"); db.admin(f"update public.space_items set done_on='{day(n)}' where id='{i}'"); return i
a1, a2, a3 = done_on(-10), done_on(-3), done_on(-2)
where = lambda: [item(tarek, i)["deal_id"] for i in (a1, a2, a3)]
feb = new(); F = dict(p_space=sp, p_client=c9, p_id=feb); db.rpc(nour, "space_deal_save", p_replaces=jan, **F, **{**D, "p_starts": day(-4), "p_ends": day(26)})
ok(where() == [jan, None, None], f"two videos delivered after the new first day count on the new agreement {where()}")
db.rpc(nour, "space_deal_save", p_version=1, **F, **{**D, "p_starts": day(-2), "p_ends": day(26)}); ok(where() == [jan, jan, None], f"a later first day gives the earlier one back {where()}")
db.rpc(nour, "space_deal_save", p_version=2, **F, **{**D, "p_starts": day(-12), "p_ends": day(26)}); ok(where() == [None, None, None], f"an earlier first day takes them {where()}")

for uid, who in [(nour, "the owner"), (tarek, "a partner")]:
    for t in TABLES:
        for q in [f"update public.{t} set space_id = space_id" if t != "spaces" else "update public.spaces set name = 'x'", f"delete from public.{t}", f"insert into public.{t} default values", f"truncate public.{t} cascade"]:
            try: db.sql(uid, q); ok(False, f"{who} wrote straight to {t}: {q}")
            except Refused as e: e.status == 403 or ok(False, f"{q}: {e}")
ok(True, "no table can be written directly, the log included")
# a trigger function in public (the beta's docs_touch) cannot be called by anyone, so it is not counted there
can = lambda role, schema: {r["f"] for r in db.admin(f"select p.proname f from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='{schema}' and p.proname not like 'delete_my%' and (nspname <> 'public' or prorettype <> 'trigger'::regtype) and has_function_privilege('{role}', p.oid, 'execute')")["rows"]}
ok(can("anon", "public") == {"space_invite_peek"} and can("anon", "space_private") == set(), "a visitor can call one function only: what an invite says")
ok(can("authenticated", "space_private") == {"mine", "owned", "me"}, "the inner functions are closed, except the three the row rules use")

# ----- outsiders: another account with its own space, and a visitor
s2 = new(); db.rpc(sara, "space_create", p_id=s2, p_name="مساحة سارة", p_my_name="سارة")
ok([count(sara, t) for t in TABLES] == [1, 1, 0, 0, 0, 0, 0, 0, 1], "another account sees its own space only, in every table")
refused(403, lambda: state(sara), "it cannot open ours by its id", "not_member")
me_s = db.rpc(sara, "space_state", p_space=s2)["me"]; cs = new(); db.rpc(sara, "space_client_save", p_space=s2, p_id=cs, p_name="عميل سارة")
calls = {"space_client_save": dict(p_id=new(), p_name="x"), "space_item_stage": dict(p_id=v1, p_from="delivered", p_to="todo"), "space_item_archive": dict(p_id=v1, p_on=True), "space_archive": {},
         "space_item_save": dict(p_client=c1, p_id=new(), p_kind="task", p_title="x", p_assignees=[me_n], p_due=None), "space_deal_approve": dict(p_id=d2, p_version=1), "space_client_archive": dict(p_id=c1, p_on=True),
         "space_deal_save": dict(p_client=c1, p_id=new(), **D), "space_invite_create": {}, "space_invite_revoke": {}, "space_member_remove": dict(p_member=me_t)}
for fn, a in calls.items(): refused(403, lambda: db.rpc(sara, fn, p_space=sp, **a), f"an outsider cannot call {fn} on our space", "not_member")
for fn, a in calls.items(): refused(401, lambda: db.rpc(None, fn, p_space=sp, **a), f"a visitor cannot call {fn}")
for fn, a in [("space_state", dict(p_space=sp)), ("space_list", {}), ("space_create", dict(p_id=new(), p_name="x", p_my_name="x")), ("space_invite_accept", dict(p_token="x", p_name="x"))]:
    refused(401, lambda: db.rpc(None, fn, **a), f"a visitor cannot call {fn}")
for t in TABLES: refused(401, lambda: db.sql(None, f"select 1 from public.{t}"), f"a visitor cannot read {t}")
refused(409, lambda: db.rpc(sara, "space_item_save", p_space=s2, p_client=c1, p_id=new(), p_kind="task", p_title="x", p_assignees=[me_s], p_due=None), "our client cannot be used from another space", "gone")
refused(409, lambda: db.rpc(sara, "space_client_save", p_space=s2, p_id=c1, p_name="x"), "nor its id taken", "changed")
refused(409, lambda: db.rpc(sara, "space_item_stage", p_space=s2, p_id=v1, p_from="delivered", p_to="todo"), "nor our video moved through another space", "gone")

# ----- a private client stays in its owner's notebook
db.sql(nour, "insert into public.docs(col,id,data) values ('clients','c9','{\"name\":\"عميل خاص\",\"package\":{\"n\":4}}')")
ok(db.sql(tarek, "select * from public.docs")["rows"] == [] and "عميل خاص" not in str(state(tarek)), "the partner sees nothing of the owner's notebook, private clients included")
s3 = new(); db.rpc(nour, "space_create", p_id=s3, p_name="شغلي لوحدي", p_my_name="نور"); db.rpc(nour, "space_client_save", p_space=s3, p_id=new(), p_name="عميل لوحدي")
ok("عميل لوحدي" not in str([db.sql(tarek, f"select {READ.get(t, '*')} from public.{t}")["rows"] for t in TABLES if t not in READ]) and len(db.rpc(tarek, "space_list")) == 1, "nor of another space of the owner")

# ----- only what changed is sent
rev = state(tarek)["rev"]; ok(db.rpc(tarek, "space_state", p_space=sp, p_rev=rev) is None, "nothing new: the answer is empty")
stage(nour, v1, "delivered", "changes"); ok(db.rpc(tarek, "space_state", p_space=sp, p_rev=rev)["rev"] > rev, "a change by the other one is noticed")

# ----- a link that was cancelled, replaced or ran out; a member who was removed
refused(403, lambda: db.rpc(tarek, "space_invite_create", p_space=sp), "a partner does not invite", "not_owner")
i1 = db.rpc(nour, "space_invite_create", p_space=sp)["token"]; i2 = db.rpc(nour, "space_invite_create", p_space=sp)["token"]
refused(410, lambda: db.rpc(sara, "space_invite_accept", p_token=i1, p_name="سارة"), "a new link cancels the old one", "invite_dead")
ok(state(nour)["invite"] and state(tarek)["invite"] is None and count(tarek, "space_invites") == 0, "only the owner sees that a link is open")
db.rpc(nour, "space_invite_revoke", p_space=sp)
refused(410, lambda: db.rpc(sara, "space_invite_accept", p_token=i2, p_name="سارة"), "a cancelled link lets nobody in", "invite_dead")
ok(db.rpc(None, "space_invite_peek", p_token=i2) is None and state(nour)["invite"] is None, "and shows nothing")
i3 = db.rpc(nour, "space_invite_create", p_space=sp)["token"]; db.admin("update public.space_invites set expires_at = now() - interval '1 minute' where used_at is null and revoked_at is null")
refused(410, lambda: db.rpc(sara, "space_invite_accept", p_token=i3, p_name="سارة"), "nor does one that ran out", "invite_dead")
ok(db.rpc(None, "space_invite_peek", p_token=i3) is None and state(nour)["invite"] is None, "it shows nothing either")
refused(403, lambda: db.rpc(tarek, "space_member_remove", p_space=sp, p_member=me_n), "a partner removes nobody", "not_owner")
refused(422, lambda: db.rpc(nour, "space_member_remove", p_space=sp, p_member=me_n), "the owner cannot remove themself")
i4 = db.rpc(nour, "space_invite_create", p_space=sp)["token"]
db.rpc(nour, "space_member_remove", p_space=sp, p_member=me_t)
ok([count(tarek, t) for t in TABLES] == [0] * 9, "a removed member sees nothing, in every table"); refused(403, lambda: state(tarek), "nor opens the space", "not_member")
refused(403, lambda: stage(tarek, tv, "todo", "doing"), "nor changes what was on them", "not_member")
refused(410, lambda: db.rpc(tarek, "space_invite_accept", p_token=i4, p_name="طارق"), "nor comes back with a link that was open", "invite_dead")
ok(next(m for m in state(nour)["members"] if m["id"] == me_t)["removed"], "their name stays on the old work")
db.rpc(nour, "space_item_save", p_space=sp, p_client=c2, p_id=tv, p_kind="video", p_title="ريل", p_assignees=[me_n], p_due=None, p_rev=item(nour, tv)["rev"]); ok(item(nour, tv)["assignees"] == [me_n], "work left by someone who is out can be taken")
db.rpc(tarek, "space_invite_accept", p_token=db.rpc(nour, "space_invite_create", p_space=sp)["token"], p_name="طارق")
ok(state(tarek)["me"] == me_t, "a new invite brings them back as the same person")

# ----- deleting an account keeps the space for the other; closing the space is for the owner
db.rpc(sara, "space_invite_accept", p_token=db.rpc(nour, "space_invite_create", p_space=sp)["token"], p_name="سارة"); st = add(sara, "تاسك سارة", [state(sara)["me"]], "task")
db.rpc(sara, "delete_my_account")
m = next(m for m in state(nour)["members"] if m["name"] == "سارة"); ok(m["removed"] and item(nour, st) is not None, "a deleted account leaves its work and name behind")
refused(403, lambda: db.rpc(tarek, "space_archive", p_space=sp), "a partner cannot delete the space", "not_owner")
db.rpc(nour, "space_archive", p_space=sp)
ok(count(tarek, "space_items") == 0 and [s["id"] for s in db.rpc(nour, "space_list")] == [s3], "the owner can: it goes away for both")
ok(db.admin(f"select 1 from public.space_items where space_id='{sp}'")["rows"], "and stays in the database")

# ----- the owner's account is deleted: the space goes on with the one who has been in it the longest
u1, u2, u3 = (db.user(f"o{n}@example.invalid") for n in "123"); s4 = new(); db.rpc(u1, "space_create", p_id=s4, p_name="مساحة تالتة", p_my_name="أول")
for u, n in [(u2, "تاني"), (u3, "تالت")]: db.rpc(u, "space_invite_accept", p_token=db.rpc(u1, "space_invite_create", p_space=s4)["token"], p_name=n)
db.rpc(u1, "delete_my_account"); roles = {m["name"]: (m["role"], m["removed"]) for m in db.rpc(u3, "space_state", p_space=s4)["members"]}
ok(roles == {"أول": ("partner", True), "تاني": ("owner", False), "تالت": ("partner", False)}, f"the oldest partner becomes the owner {roles}")
ok(db.rpc(u2, "space_invite_create", p_space=s4)["token"] and any(r["changes"].get("role") == ["partner", "owner"] for r in db.sql(u3, "select * from public.space_log where entity='member'")["rows"]), "can invite and close it, and the log says so")
db.rpc(u3, "delete_my_account"); db.rpc(u2, "delete_my_account"); ok(db.admin(f"select 1 from public.space_members where space_id='{s4}' and removed_at is null")["rows"] == [], "the last one out leaves it empty, without an error")
# the only one in a space deletes the account while a link and an email invite are open: nobody can walk into what is left
alone, late, mailed = (db.user(f"{m}@example.invalid") for m in ("alone", "late", "mailed")); s5 = new(); db.rpc(alone, "space_create", p_id=s5, p_name="مساحة وحيدة", p_my_name="وحيد")
open_link = db.rpc(alone, "space_invite_create", p_space=s5)["token"]; db.rpc(alone, "space_invite_email", p_space=s5, p_email="mailed@example.invalid"); db.rpc(alone, "delete_my_account")
refused(410, lambda: db.rpc(late, "space_invite_accept", p_token=open_link, p_name="متأخر"), "an open link dies with the last account in the space", "invite_dead")
ok(db.rpc(None, "space_invite_peek", p_token=open_link) is None and db.rpc(mailed, "space_invites_mine") == [], "so does an email invite, and neither shows the space's name")
ok(db.admin(f"select 1 from public.spaces where id='{s5}' and archived_at is null")["rows"] == [] and db.admin(f"select 1 from public.space_invites where space_id='{s5}' and email is not null")["rows"] == [], "the space is closed and the invited address is not kept")

# ----- an invite by email: seen by that one account only, inside the page
lina, omar, sara2 = (db.user(f"{m}@example.invalid") for m in ("lina", "omar", "sara2")); s6 = new(); db.rpc(nour, "space_create", p_id=s6, p_name="مساحة بالإيميل", p_my_name="نور")
invite = lambda mail, uid=nour, sp=s6: db.rpc(uid, "space_invite_email", p_space=sp, p_email=mail)
waiting = lambda uid=nour, sp=s6: [i["email"] for i in db.rpc(uid, "space_state", p_space=sp)["invites"]]
mine = lambda uid: db.rpc(uid, "space_invites_mine"); say = lambda uid, i, yes=True, name="لينا": db.rpc(uid, "space_invite_answer", p_id=i, p_yes=yes, p_name=name)
ok(not invite(" Lina@Example.invalid ") and waiting() == ["lina@example.invalid"], "the owner invites by email and sees who has not answered")
got = mine(lina); ok(len(got) == 1 and got[0]["space"] == "مساحة بالإيميل" and got[0]["by"] == "نور" and set(got[0]) == {"id", "space", "by", "expires_at"}, "she finds it in her account: who, and to what, only")
ok(mine(omar) == [] and mine(sara2) == [], "nobody else does"); i6 = got[0]["id"]
refused(410, lambda: say(omar, i6, name="عمر"), "nor can they answer it, even with its id", "invite_dead"); refused(410, lambda: say(omar, i6, False), "or turn it down", "invite_dead")
ok(not invite("nobody-here@example.invalid") and "nobody-here@example.invalid" in waiting(), "an address without an account gets the same answer, so the page does not tell who has one")
invite("lina@example.invalid"); ok(waiting().count("lina@example.invalid") == 1 and len(mine(lina)) == 1, "inviting the same one again leaves one invite"); i7 = mine(lina)[0]["id"]
refused(410, lambda: say(lina, i6), "the older one is dead", "invite_dead"); refused(409, lambda: say(lina, i7, name="نور"), "a name that is taken is refused", "name_taken"); refused(422, lambda: say(lina, i7, name=" "), "and an empty one", "bad_text")
ok(count(lina, "space_items") + count(lina, "space_clients") == 0 and db.rpc(lina, "space_list") == [], "before she says yes she sees nothing of the space")
token = db.rpc(nour, "space_invite_create", p_space=s6)["token"]; ok(len(mine(lina)) == 1, "making a link does not cancel it"); db.rpc(nour, "space_invite_revoke", p_space=s6)
ok(len(mine(lina)) == 1 and db.rpc(None, "space_invite_peek", p_token=token) is None, "nor does cancelling the link"); ok(db.rpc(nour, "space_state", p_space=s6)["invite"] is None, "and it is not shown as a link")
ok(say(lina, i7) == s6 and db.rpc(lina, "space_list")[0]["id"] == s6 and "lina@example.invalid" not in waiting(), "she says yes and is in")
ok(waiting(lina) == [] and count(lina, "space_invites") == 0 and "example.invalid" not in str(db.sql(lina, "select * from public.space_log")["rows"]), "a partner sees no invited address, in the list or in the log")
refused(409, lambda: invite("LINA@example.invalid"), "who is in is not invited again", "already_in"); refused(409, lambda: invite("nour@example.invalid"), "nor the owner", "already_in")
ok(say(lina, i7) == s6 and len(db.rpc(nour, "space_state", p_space=s6)["members"]) == 2, "sending her yes again (the answer got lost) is fine, and adds nobody"); refused(410, lambda: say(omar, i7, name="عمر"), "but not from someone else", "invite_dead")
ok(db.admin(f"select 1 from public.space_invites where space_id='{s6}' and email like 'lina%'")["rows"] == [], "her address is not kept after the answer")
invite("omar@example.invalid"); say(omar, mine(omar)[0]["id"], False, ""); ok(mine(omar) == [] and "omar@example.invalid" not in waiting() and db.rpc(omar, "space_list") == [], "«no» closes it for both")
invite("omar@example.invalid"); o = next(i["id"] for i in db.rpc(nour, "space_state", p_space=s6)["invites"] if i["email"].startswith("omar")); d = mine(omar)[0]["id"]; db.rpc(nour, "space_invite_revoke", p_space=s6, p_id=o)
ok(mine(omar) == [], "the owner can cancel one"); refused(410, lambda: say(omar, d, name="عمر"), "and it no longer works", "invite_dead")
invite("omar@example.invalid"); db.admin("update public.space_invites set expires_at = now() - interval '1 minute' where email like 'omar%'"); ok(mine(omar) == [] and "omar@example.invalid" not in waiting(), "nor does one that ran out")
invite("nobody-here@example.invalid"); ok(db.admin("select 1 from public.space_invites where email like 'omar%'")["rows"] == [], "whose address goes with the next invite")
invite("omar@example.invalid"); db.admin(f"update auth.users set email_confirmed_at = null where id='{omar}'"); ok(mine(omar) == [], "an address that was not confirmed finds nothing: anyone can type one"); refused(410, lambda: say(omar, next(i["id"] for i in db.rpc(nour, "space_state", p_space=s6)["invites"] if i["email"].startswith("omar")), name="عمر"), "and cannot answer", "invite_dead")
db.admin(f"update auth.users set email_confirmed_at = now() where id='{omar}'"); db.rpc(omar, "space_invite_accept", p_token=db.rpc(nour, "space_invite_create", p_space=s6)["token"], p_name="عمر"); ok("omar@example.invalid" not in waiting(), "who came in by the link is no longer waited for")
for bad in ["", "x", "a b@example.invalid", "a@b", "a@@example.invalid", "x" * 250 + "@example.invalid", None]: refused(422, lambda: invite(bad), f"not an address: {str(bad)[:20]}", "bad_email")
refused(403, lambda: invite("x@example.invalid", lina), "a partner does not invite by email", "not_owner"); refused(403, lambda: invite("x@example.invalid", sara2), "nor an outsider", "not_member")
for fn, a in [("space_invite_email", dict(p_space=s6, p_email="x@example.invalid")), ("space_invites_mine", {}), ("space_invite_answer", dict(p_id=i7, p_yes=True, p_name="x"))]: refused(401, lambda: db.rpc(None, fn, **a), f"a visitor cannot call {fn}")
for n in range(6): invite(f"many{n}@example.invalid")
refused(409, lambda: invite("many9@example.invalid"), "people and open invites together are ten at most", "full")
invite("many0@example.invalid"); ok(True, "asking one of them again still works")
lm = next(m["id"] for m in db.rpc(nour, "space_state", p_space=s6)["members"] if m["name"] == "لينا"); db.rpc(nour, "space_member_remove", p_space=s6, p_member=lm); ok(len(waiting()) == 7, "removing someone leaves the invites of the others")
db.rpc(nour, "space_invite_revoke", p_space=s6, p_id=next(i["id"] for i in db.rpc(nour, "space_state", p_space=s6)["invites"])); invite("lina@example.invalid"); say(lina, mine(lina)[0]["id"]); ok(db.rpc(lina, "space_state", p_space=s6)["me"] == lm, "and an email brings her back as the same person")
db.rpc(nour, "space_archive", p_space=s6); m1 = db.user("many1@example.invalid"); ok(mine(m1) == [], "a closed space invites nobody")

# ----- the limits: ten people in a space, ten spaces for one owner
u = [db.user(f"m{n}@example.invalid") for n in range(11)]; s5 = new(); db.rpc(u[0], "space_create", p_id=s5, p_name="مساحة كبيرة", p_my_name="رقم 0")
for n in range(1, 10): db.rpc(u[n], "space_invite_accept", p_token=db.rpc(u[0], "space_invite_create", p_space=s5)["token"], p_name=f"رقم {n}")
refused(409, lambda: db.rpc(u[10], "space_invite_accept", p_token=db.rpc(u[0], "space_invite_create", p_space=s5)["token"], p_name="رقم 10"), "the eleventh person does not fit", "full")
for n in range(9): db.rpc(u[0], "space_create", p_id=new(), p_name=f"مساحة {n}", p_my_name="رقم 0")
refused(409, lambda: db.rpc(u[0], "space_create", p_id=new(), p_name="زيادة", p_my_name="رقم 0"), "nor does an eleventh space", "too_many")

# ----- the file Malek runs on the live project after the schema
try: db.admin(open("../supabase/space/rls_test.sql", encoding="utf8").read()); ok(False, "rls_test.sql must end with an error that rolls it back")
except Refused as e: ok(e.message.startswith("ALL PASSED"), "rls_test.sql: " + e.message)
ok(db.admin("select 1 from auth.users where email like '%-space-test@example.invalid'")["rows"] == [], "it leaves nothing behind")
db.admin(open("../supabase/space/schema.sql", encoding="utf8").read()); ok(True, "running the schema twice is safe")
db.close()
print(len(fails), "failures")
