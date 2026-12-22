-- Daftar beta: isolation test. Run in Supabase > SQL Editor AFTER schema.sql.
-- It makes two fake users, checks that neither can see or change the other's rows (docs AND feedback), that the size limits hold,
-- that "delete my account" removes only the caller, and that a visitor who is not signed in gets nothing.
-- It ends with an error ON PURPOSE: that rolls everything back so nothing is left behind. Read the error text: it must start
-- with "ALL PASSED". Any other error text (a missing table, a typo, "FAILED: ...") means the test did NOT pass: a denial counts
-- only when Postgres answers "insufficient_privilege" (42501) or, where a policy filters rows, when no row changed; a size
-- limit counts only when Postgres answers "check_violation" (23514).
--
-- FIRST, BY HAND (review 1.3; this cannot be checked from SQL): sign-ups must be OFF. From any terminal, with the project URL
-- and the publishable key that are in beta/index.html:
--   curl -s -X POST "$SB_URL/auth/v1/signup" -H "apikey: $SB_KEY" -H "Content-Type: application/json" \
--        -d '{"email":"signup-check@example.invalid","password":"not-a-real-password-1"}'
-- Expected: an error, "Signups not allowed for this instance" (error_code signup_disabled).
-- If the answer has a user or an id in it, sign-ups are ON: turn them off (see the top of schema.sql) and delete that user
-- in Authentication > Users.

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

  -- user A writes a task and a feedback message and can read them
  set local role authenticated;
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  insert into public.docs(col,id,data) values ('tasks','t1','{"title":"A secret"}');
  select count(*) into n from public.docs;
  if n <> 1 then failed := failed || ' [A cannot read own row]'; end if;
  insert into public.feedback(email,message,page) values ('a-test@example.invalid','A feedback','today | 400x800');
  select count(*) into n from public.feedback;
  if n <> 1 then failed := failed || ' [A cannot read own feedback]'; end if;
  -- nobody changes or deletes feedback once it is sent, not even its author. Supabase's default privileges may grant update/delete
  -- on new tables to "authenticated"; then RLS (no update or delete policy) makes them change 0 rows instead of failing. Both
  -- answers are a pass: what counts is that no row changed.
  begin
    update public.feedback set message = 'edited';
    get diagnostics n = row_count;
    if n <> 0 then failed := failed || ' [A updated own feedback]'; end if;
  exception when insufficient_privilege then null;
  end;
  begin
    delete from public.feedback;
    get diagnostics n = row_count;
    if n <> 0 then failed := failed || ' [A deleted own feedback]'; end if;
  exception when insufficient_privilege then null;
  end;

  -- A cannot hand a row to B (the "with check" of docs_update)
  begin
    update public.docs set user_id = b where id = 't1';
    failed := failed || ' [A moved a row to B]';
  exception when insufficient_privilege then null;
  end;

  -- size limits: a row over 256 KB, a feedback page over 200 characters, an email over 320
  begin
    insert into public.docs(col,id,data) values ('tasks','big', jsonb_build_object('x', repeat('x', 300000)));
    failed := failed || ' [docs row over 256 KB accepted]';
  exception when check_violation then null;
  end;
  begin
    insert into public.feedback(message,page) values ('m', repeat('p', 201));
    failed := failed || ' [feedback page over 200 accepted]';
  exception when check_violation then null;
  end;
  begin
    insert into public.feedback(message,email) values ('m', repeat('e', 321));
    failed := failed || ' [feedback email over 320 accepted]';
  exception when check_violation then null;
  end;
  insert into public.docs(col,id,data) values ('tasks','ok200k', jsonb_build_object('x', repeat('x', 200000)));   -- under the limit: accepted
  delete from public.docs where id = 'ok200k';

  -- user B: sees nothing, cannot update, cannot delete, cannot insert as A, cannot take A's row
  perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
  select count(*) into n from public.docs;
  if n <> 0 then failed := failed || ' [B sees A rows]'; end if;
  update public.docs set data = '{"title":"hacked"}';
  get diagnostics n = row_count;
  if n <> 0 then failed := failed || ' [B updated A]'; end if;
  update public.docs set user_id = b;
  get diagnostics n = row_count;
  if n <> 0 then failed := failed || ' [B took A rows]'; end if;
  delete from public.docs;
  get diagnostics n = row_count;
  if n <> 0 then failed := failed || ' [B deleted A]'; end if;
  begin
    insert into public.docs(user_id,col,id,data) values (a,'tasks','t2','{}');
    failed := failed || ' [B inserted as A]';
  exception when insufficient_privilege then null;
  end;

  -- user B and feedback: sees none of A's, cannot write as A, nobody can change or delete feedback
  select count(*) into n from public.feedback;
  if n <> 0 then failed := failed || ' [B sees A feedback]'; end if;
  begin
    insert into public.feedback(user_id,message) values (a,'as A');
    failed := failed || ' [B wrote feedback as A]';
  exception when insufficient_privilege then null;
  end;
  begin
    update public.feedback set message = 'hacked';
    get diagnostics n = row_count;
    if n <> 0 then failed := failed || ' [B updated feedback]'; end if;
  exception when insufficient_privilege then null;
  end;
  begin
    delete from public.feedback;
    get diagnostics n = row_count;
    if n <> 0 then failed := failed || ' [B deleted feedback]'; end if;
  exception when insufficient_privilege then null;
  end;
  insert into public.docs(col,id,data) values ('tasks','tb','{"title":"B row"}');   -- B's own row, for the delete-account check below

  -- A's rows are intact
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  select count(*) into n from public.docs where data->>'title' = 'A secret';
  if n <> 1 then failed := failed || ' [A row changed]'; end if;
  select count(*) into n from public.feedback where message = 'A feedback';
  if n <> 1 then failed := failed || ' [A feedback changed]'; end if;

  -- visitor not signed in: no table, no function
  reset role;
  set local role anon;
  perform set_config('request.jwt.claims', json_build_object('role', 'anon')::text, true);
  begin
    perform count(*) from public.docs;
    failed := failed || ' [anon can read docs]';
  exception when insufficient_privilege then null;
  end;
  begin
    perform count(*) from public.feedback;
    failed := failed || ' [anon can read feedback]';
  exception when insufficient_privilege then null;
  end;
  begin
    insert into public.feedback(message) values ('anon');
    failed := failed || ' [anon can write feedback]';
  exception when insufficient_privilege then null;
  end;
  begin
    perform public.delete_my_account();
    failed := failed || ' [anon can call delete_my_account]';
  exception
    when insufficient_privilege then null;
    when raise_exception then failed := failed || ' [anon can call delete_my_account]';   -- it got in and the function itself said "not signed in"
  end;

  -- "delete my account" as A removes A and A's rows only
  reset role;
  set local role authenticated;
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  perform public.delete_my_account();
  reset role;
  select count(*) into n from auth.users where id = a;
  if n <> 0 then failed := failed || ' [delete_my_account left the user]'; end if;
  select (select count(*) from public.docs where user_id = a) + (select count(*) from public.feedback where user_id = a) into n;
  if n <> 0 then failed := failed || ' [delete_my_account left rows]'; end if;
  select (select count(*) from auth.users where id = b) + (select count(*) from public.docs where user_id = b) into n;
  if n <> 2 then failed := failed || ' [delete_my_account touched B]'; end if;

  if failed = '' then
    raise exception 'ALL PASSED (rolled back on purpose, nothing was saved)';
  else
    raise exception 'FAILED:%', failed;
  end if;
end $$;
