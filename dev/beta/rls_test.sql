-- Daftar beta: isolation test. Run in Supabase > SQL Editor AFTER schema.sql.
-- It makes two fake users, checks that neither can see or change the other's rows, and that a visitor who
-- is not signed in gets nothing. It ends with an error ON PURPOSE: that rolls everything back so nothing
-- is left behind. Read the error text: it must start with "ALL PASSED".

do $$
declare
  a uuid := '00000000-0000-0000-0000-0000000000a1';
  b uuid := '00000000-0000-0000-0000-0000000000b2';
  n int;
  failed text := '';
begin
  insert into auth.users (id, instance_id, aud, role, email, raw_app_meta_data, raw_user_meta_data, created_at, updated_at)
  values
   (a,'00000000-0000-0000-0000-000000000000','authenticated','authenticated','a-test@example.invalid','{}','{}',now(),now()),
   (b,'00000000-0000-0000-0000-000000000000','authenticated','authenticated','b-test@example.invalid','{}','{}',now(),now());

  -- user A writes a task and can read it
  set local role authenticated;
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  insert into public.docs(col,id,data) values ('tasks','t1','{"title":"A secret"}');
  select count(*) into n from public.docs;
  if n <> 1 then failed := failed || ' [A cannot read own row]'; end if;

  -- user B: sees nothing, cannot update, cannot delete, cannot insert as A
  perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
  select count(*) into n from public.docs;
  if n <> 0 then failed := failed || ' [B sees A rows]'; end if;
  update public.docs set data = '{"title":"hacked"}';
  get diagnostics n = row_count;
  if n <> 0 then failed := failed || ' [B updated A]'; end if;
  delete from public.docs;
  get diagnostics n = row_count;
  if n <> 0 then failed := failed || ' [B deleted A]'; end if;
  begin
    insert into public.docs(user_id,col,id,data) values (a,'tasks','t2','{}');
    failed := failed || ' [B inserted as A]';
  exception when others then null;
  end;

  -- A's row is intact
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  select count(*) into n from public.docs where data->>'title' = 'A secret';
  if n <> 1 then failed := failed || ' [A row changed]'; end if;

  -- visitor not signed in
  reset role;
  set local role anon;
  begin
    perform count(*) from public.docs;
    failed := failed || ' [anon can read]';
  exception when others then null;
  end;

  reset role;
  if failed = '' then
    raise exception 'ALL PASSED (rolled back on purpose, nothing was saved)';
  else
    raise exception 'FAILED:%', failed;
  end if;
end $$;
