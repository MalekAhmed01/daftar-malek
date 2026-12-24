-- Daftar beta: isolation test of the files (#45). Run in Supabase > SQL Editor AFTER schema.sql and storage.sql.
-- Like rls_test.sql it ends with an error ON PURPOSE, which rolls everything back: the text must start with "ALL PASSED". Any other text means
-- the test did NOT pass. It makes two fake users and entries without contents, and checks what each may do with them: the Storage server asks
-- the same policies before it takes, gives or deletes a file.
do $$
declare
  a uuid := '00000000-0000-0000-0000-0000000000a1';
  b uuid := '00000000-0000-0000-0000-0000000000b2';
  mine text := a::text || '/files/f1-v1';
  n int; bad text; who text;
  failed text := '';
begin
  insert into auth.users (id, instance_id, aud, role, email, raw_app_meta_data, raw_user_meta_data, created_at, updated_at)
  values
   (a,'00000000-0000-0000-0000-000000000000','authenticated','authenticated','a-test@example.invalid','{}','{}',now(),now()),
   (b,'00000000-0000-0000-0000-000000000000','authenticated','authenticated','b-test@example.invalid','{}','{}',now(),now());
  insert into storage.buckets (id, name) values ('notebook-test-other', 'notebook-test-other');
  perform set_config('storage.allow_delete_query', 'true', true);   -- what the Storage server sets for its own deletes; until the rollback only

  select count(*) into n from storage.buckets where id = 'notebook' and not public and file_size_limit = 20971520;
  if n <> 1 then failed := failed || ' [the bucket is missing, public or without its limit]'; end if;
  select count(*) into n from pg_class where oid = 'storage.objects'::regclass and relrowsecurity;
  if n <> 1 then failed := failed || ' [row security is off]'; end if;

  -- A adds a file and sees it
  set local role authenticated;
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  insert into storage.objects (bucket_id, name) values ('notebook', mine), ('notebook', a::text || '/files/cdn/abc123.jpg');
  select count(*) into n from storage.objects;
  if n <> 2 then failed := failed || ' [A cannot see own files]'; end if;

  -- nowhere but in A's own folder: B's, no folder, a folder that only begins like A's, a folder lower down, capitals, another bucket
  foreach bad in array array[b::text || '/files/x', 'x', a::text, a::text || 'x/files/x', 'files/' || a::text || '/x', upper(a::text) || '/files/x', '/' || a::text || '/x', ''] loop
    begin
      insert into storage.objects (bucket_id, name) values ('notebook', bad);
      failed := failed || ' [A wrote to ' || bad || ']';
    exception when insufficient_privilege then null;
    end;
  end loop;
  begin
    insert into storage.objects (bucket_id, name) values ('notebook-test-other', mine);
    failed := failed || ' [A wrote to another bucket]';
  exception when insufficient_privilege then null;
  end;

  -- a file is written once: not replaced, renamed or given away, not even by its owner (an upload with upsert needs an update)
  begin
    update storage.objects set metadata = '{"size": 1}';
    get diagnostics n = row_count;
    if n <> 0 then failed := failed || ' [A replaced a file]'; end if;
  exception when insufficient_privilege then null;
  end;
  begin
    update storage.objects set name = b::text || '/files/f1-v1' where name = mine;
    get diagnostics n = row_count;
    if n <> 0 then failed := failed || ' [A moved a file to B]'; end if;
  exception when insufficient_privilege then null;
  end;

  -- B, and a visitor who is not signed in: they see nothing of A's, change nothing, delete nothing, and cannot write in A's folder
  foreach who in array array['B', 'anon'] loop
    reset role;
    if who = 'B' then
      set local role authenticated;
      perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
    else
      set local role anon;
      perform set_config('request.jwt.claims', json_build_object('role', 'anon')::text, true);
    end if;
    begin
      select count(*) into n from storage.objects where bucket_id = 'notebook';
      if n <> 0 then failed := failed || ' [' || who || ' sees files of A]'; end if;
    exception when insufficient_privilege then null;
    end;
    begin
      update storage.objects set name = b::text || '/files/taken' where bucket_id = 'notebook';
      get diagnostics n = row_count;
      if n <> 0 then failed := failed || ' [' || who || ' took files of A]'; end if;
    exception when insufficient_privilege then null;
    end;
    begin
      delete from storage.objects;   -- no "where": with one, Postgres would hide the rows by the select policy too, and a delete policy that is too wide would not show
    exception when insufficient_privilege then null;
    end;
    begin
      insert into storage.objects (bucket_id, name) values ('notebook', a::text || '/files/from-' || who);
      failed := failed || ' [' || who || ' wrote to A]';
    exception when insufficient_privilege then null;
    end;
    reset role;
    select count(*) into n from storage.objects where bucket_id = 'notebook' and starts_with(name, a::text || '/');
    if n <> 2 then failed := failed || ' [' || who || ' deleted files of A]'; end if;
  end loop;

  -- «delete my account» is refused while the account has files, because SQL cannot delete their bytes and nobody could reach them after
  reset role;
  set local role authenticated;
  perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
  insert into storage.objects (bucket_id, name) values ('notebook', b::text || '/files/f1-v1');
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  begin
    perform public.delete_my_account();
    failed := failed || ' [an account with files was deleted: run the newest schema.sql]';
  exception when raise_exception then null;
  end;

  -- A deletes own files, and only those; then the account can go
  delete from storage.objects;
  get diagnostics n = row_count;
  if n <> 2 then failed := failed || ' [A cannot delete own files]'; end if;
  perform public.delete_my_account();
  reset role;
  select count(*) into n from auth.users where id = a;
  if n <> 0 then failed := failed || ' [an account without files was not deleted]'; end if;
  select count(*) into n from storage.objects where name = b::text || '/files/f1-v1';
  if n <> 1 then failed := failed || ' [a file of B is gone]'; end if;

  if failed = '' then
    raise exception 'ALL PASSED (rolled back on purpose, nothing was saved)';
  else
    raise exception 'FAILED:%', failed;
  end if;
end $$;
