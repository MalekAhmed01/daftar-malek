-- Daftar beta: the place for library files and countdown pictures (#45). Run in Supabase > SQL Editor AFTER schema.sql. Safe to run again,
-- and it MUST be run again whenever this file changes. Nothing here deletes a file. Then run storage_test.sql.
--
-- One private bucket, «notebook». A file's name in it is  <user id>/<path>,  and the row in public.docs holds <path>:
--   a library file      files/<row id>-<version>     docs: files/<row id>, field "path". The file's own (Arabic) name stays in the row, because
--                                                    Storage refuses every letter outside ASCII in a name
--   a countdown picture files/cdn/<img>.jpg          docs: config/countdowns, items[].img
-- A name is written ONCE: there is no update policy, so Storage refuses to replace a file, whatever the page asks. An edited file goes to a new
-- <version>, then the row that names it is saved (only while its updated_at is the one that was read), then the old file is deleted. So an older
-- copy on another device cannot overwrite a newer file, and no cache can answer with the old text.
-- Files are deleted through the Storage API only: SQL would delete the entry and leave the bytes (Supabase refuses it).

-- 20 MB is the page's own limit (F_MAX in src/js/06_markdown_journal.js, MAX_FILE in scripts/sb_backup.py). The project's limit (Storage > Settings) must not be lower.
insert into storage.buckets (id, name, public, file_size_limit) values ('notebook', 'notebook', false, 20971520)
on conflict (id) do update set public = false, file_size_limit = excluded.file_size_limit;

-- without row security the policies below do nothing. Supabase turns it on, and only its own role can.
do $$ begin
  if not (select relrowsecurity from pg_class where oid = 'storage.objects'::regclass) then
    raise exception 'row level security is off on storage.objects: do not use the bucket, ask Supabase support';
  end if;
end $$;

-- the first folder of the name is the account: list and download (select), upload (insert), delete. No update: see above.
drop policy if exists notebook_select on storage.objects;
drop policy if exists notebook_insert on storage.objects;
drop policy if exists notebook_delete on storage.objects;
create policy notebook_select on storage.objects for select to authenticated
  using (bucket_id = 'notebook' and (storage.foldername(name))[1] = (select auth.uid())::text);
create policy notebook_insert on storage.objects for insert to authenticated
  with check (bucket_id = 'notebook' and (storage.foldername(name))[1] = (select auth.uid())::text);
create policy notebook_delete on storage.objects for delete to authenticated
  using (bucket_id = 'notebook' and (storage.foldername(name))[1] = (select auth.uid())::text);
