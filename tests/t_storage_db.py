# 24 Dec 2026, #45: supabase/beta/storage.sql (the bucket for library files and countdown pictures, and who may touch what in it) on a real Postgres,
# with Supabase's storage tables from storage_stub.sql. There is no Storage server here: what the page or sb_backup.py asks it is in t_sb_files.
import os
from space_db import SpaceDB, S
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
BETA = f"{S}/../supabase/beta/"
read = lambda f: open(BETA + f, encoding="utf8").read()
def test(db, f="storage_test.sql"):
    st, body = db.ask(op="admin", sql=read(f)); return "" if st == 200 else body["message"]

db = SpaceDB(BETA + "storage.sql")
said = test(db); ok(said.startswith("ALL PASSED"), "storage_test.sql: " + said)
ok(not db.admin("select 1 from storage.objects union all select 1 from auth.users union all select 1 from storage.buckets where id <> 'notebook'")["rows"], "and it leaves nothing behind")
ok(test(db, "rls_test.sql").startswith("ALL PASSED"), "rls_test.sql still passes")

# safe to run again, on a bucket that has files, and it puts back what was changed by hand
a = db.user("a@example.invalid"); name = a + "/files/f1-v1"
db.sql(a, f"insert into storage.objects (bucket_id, name) values ('notebook', '{name}')")
db.admin("update storage.buckets set public = true, file_size_limit = null"); ok("bucket" in test(db), "the test sees a bucket made public by hand: " + test(db))
db.admin(read("storage.sql")); ok(test(db).startswith("ALL PASSED") and [r["name"] for r in db.sql(a, "select name from storage.objects")["rows"]] == [name], "run again: the bucket is private again and the files are still there")

# the test itself: each of these mistakes must be seen
def broken(what, sql, word):
    db.admin(sql); said = test(db); ok(said.startswith("FAILED") and word in said, f"{what} is seen: {said[:160]}"); db.admin(read("storage.sql"))
broken("an update policy", "create policy oops on storage.objects for update to authenticated using (true) with check (true)", "replaced"); db.admin("drop policy oops on storage.objects")
broken("a policy without the folder", "drop policy notebook_select on storage.objects; create policy notebook_select on storage.objects for select to authenticated using (bucket_id = 'notebook')", "B sees")
broken("a policy for visitors", "create policy oops on storage.objects for select to anon using (true)", "anon sees"); db.admin("drop policy oops on storage.objects")
broken("an upload policy without the folder", "drop policy notebook_insert on storage.objects; create policy notebook_insert on storage.objects for insert to authenticated with check (bucket_id = 'notebook')", "A wrote to")
broken("a delete policy without the folder", "drop policy notebook_delete on storage.objects; create policy notebook_delete on storage.objects for delete to authenticated using (bucket_id = 'notebook')", "B deleted files of A")
db.admin("alter table storage.objects disable row level security"); st, body = db.ask(op="admin", sql=read("storage.sql")); ok(st != 200 and "row level security is off" in body["message"], "storage.sql stops when row security is off")
db.admin("alter table storage.objects enable row level security")

# an account that still has files is not deleted: its bytes would stay, out of everybody's reach
st, body = db.ask(op="rpc", uid=a, fn="delete_my_account", args={}); ok(st == 400 and body["message"] == "files_left" and len(db.sql(a, "select 1 from storage.objects")["rows"]) == 1, f"delete_my_account with files: refused ({body})")
db.close()
print(len(fails), "failures")
