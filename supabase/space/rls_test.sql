-- Shared projects: isolation test. Run in Supabase > SQL Editor AFTER schema.sql.
-- It makes fake accounts (an owner, a partner, a client of one project, an outsider) and checks who sees what. It ends with an
-- error ON PURPOSE: that rolls everything back, so nothing is left behind. Read the error text: it must start with "ALL PASSED".
do $$
declare
  a uuid := gen_random_uuid(); b uuid := gen_random_uuid(); c uuid := gen_random_uuid(); d uuid := gen_random_uuid();   -- owner, partner, client, outsider
  top uuid := gen_random_uuid(); kid uuid := gen_random_uuid(); sib uuid := gen_random_uuid(); solo uuid := gen_random_uuid(); s2 uuid := gen_random_uuid();
  it uuid := gen_random_uuid(); dl uuid := gen_random_uuid(); d2 uuid := gen_random_uuid(); inv uuid;
  tables text[] := array['projects','project_members','project_deals','project_prices','project_approvals','project_items','project_log','project_invites'];
  t text; col text; link text; dead text; ma uuid; mb uuid; mc uuid; n int; failed text := '';
begin
  insert into auth.users (id, instance_id, aud, role, email, raw_app_meta_data, raw_user_meta_data, email_confirmed_at, created_at, updated_at)
  select x.id, '00000000-0000-0000-0000-000000000000', 'authenticated', 'authenticated', x.who || '-space-test@example.invalid', '{}', '{}', now(), now(), now()
  from (values (a, 'owner'), (b, 'partner'), (c, 'client'), (d, 'outsider')) x(id, who);

  -- the owner: a parent with two projects under it, work and an agreement, and a private client in their own notebook
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  set local role authenticated;
  perform public.project_save(top, 'test parent', p_my_name => 'owner');
  perform public.project_save(kid, 'test child', top);
  perform public.project_save(sib, 'test sibling', top);
  ma := (public.project_state(top) ->> 'me')::uuid;
  perform public.project_deal_save(kid, dl, 3, '2026-01-01', '2026-02-01', 100, 'USD');
  perform public.project_item_save(kid, it, 'video', 'a video', array[ma]);
  perform public.project_item_save(sib, gen_random_uuid(), 'task', 'a task', '{}');
  insert into public.docs (col, id, data) values ('clients', 'private-1', '{"name":"private client"}');
  dead := public.project_invite_create(top) ->> 'token';
  perform public.project_invite_revoke(top);

  -- a cancelled link lets nobody in; an outsider sees nothing and changes nothing
  perform set_config('request.jwt.claims', json_build_object('sub', d, 'role', 'authenticated')::text, true);
  begin perform public.project_invite_accept(dead, 'outsider'); failed := failed || ' [cancelled link works]'; exception when others then null; end;
  foreach t in array tables loop
    execute format('select count(*) from (select 1 from public.%I) x', t) into n;
    if n <> 0 then failed := failed || format(' [outsider sees %s]', t); end if;
  end loop;
  begin perform public.project_state(top); failed := failed || ' [outsider opens the project]'; exception when others then null; end;
  begin perform public.project_item_stage(kid, it, 'todo', 'doing'); failed := failed || ' [outsider moves a video]'; exception when others then null; end;

  begin execute 'select 1 from public.people'; failed := failed || ' [accounts are readable]'; exception when insufficient_privilege then null; end;

  -- the partner joins the parent: sees everything under it, not the owner's notebook; cannot write to tables
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  link := public.project_invite_create(top) ->> 'token';
  perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
  perform public.project_invite_accept(link, 'partner');
  mb := (public.project_state(top) ->> 'me')::uuid;
  if jsonb_array_length(public.project_list()) <> 3 then failed := failed || ' [a parent member does not see all]'; end if;
  foreach t in array tables loop
    col := case when t = 'projects' then 'id' else 'project_id' end;
    execute format('select count(*) from (select 1 from public.%I) x', t) into n;
    if n = 0 and t <> 'project_invites' then failed := failed || format(' [partner does not see %s]', t); end if;
    if n <> 0 and t = 'project_invites' then failed := failed || ' [partner reads the invites]'; end if;
    begin execute format('delete from public.%I', t); failed := failed || format(' [partner deletes from %s]', t); exception when insufficient_privilege then null; end;
  end loop;
  select count(*) into n from public.docs;
  if n <> 0 then failed := failed || ' [partner sees a private client]'; end if;
  begin update public.project_log set member_id = mb; failed := failed || ' [partner edits the log]'; exception when insufficient_privilege then null; end;
  begin perform public.project_item_stage(kid, it, 'todo', 'delivered'); failed := failed || ' [partner delivers the owner''s video]'; exception when others then null; end;
  begin perform public.project_invite_create(top); failed := failed || ' [partner invites]'; exception when others then null; end;
  begin perform public.project_move(sib, null); failed := failed || ' [partner moves]'; exception when others then null; end;
  perform set_config('request.jwt.claims', json_build_object('sub', d, 'role', 'authenticated')::text, true);
  begin perform public.project_invite_accept(link, 'outsider'); failed := failed || ' [used link works again]'; exception when others then null; end;

  -- the client of one project: that one only, no parent, no sibling, no price
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  link := public.project_invite_create(kid) ->> 'token';
  perform set_config('request.jwt.claims', json_build_object('sub', c, 'role', 'authenticated')::text, true);
  if public.project_invite_peek(link) ->> 'project' <> 'test child' then failed := failed || ' [the link names the wrong project]'; end if;
  perform public.project_invite_accept(link, 'client');
  mc := (public.project_state(kid) ->> 'me')::uuid;
  if public.project_list() #>> '{0,id}' <> kid::text or jsonb_array_length(public.project_list()) <> 1 or public.project_list() #>> '{0,parent_id}' is not null then
    failed := failed || ' [a child member sees more than the child]'; end if;
  foreach t in array tables loop
    col := case when t = 'projects' then 'id' else 'project_id' end;
    execute format('select count(*) from (select 1 from public.%I where %I <> %L) x', t, col, kid) into n;
    if n <> 0 then failed := failed || format(' [child member sees other rows in %s]', t); end if;
  end loop;
  select count(*) into n from public.project_prices;
  if n <> 0 then failed := failed || ' [child member sees the price]'; end if;
  begin perform public.project_state(top); failed := failed || ' [child member opens the parent]'; exception when others then null; end;
  begin execute 'select parent_id from public.projects'; failed := failed || ' [child member reads parent_id]'; exception when insufficient_privilege then null; end;
  begin perform public.project_deal_approve(kid, dl, 1); failed := failed || ' [child member approves]'; exception when others then null; end;

  -- the everyday functions once each, so nothing runs for the first time on the live project in real use
  perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
  perform public.project_deal_approve(kid, dl, 1);
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  perform public.project_save(kid, 'renamed child', p_version => 0);
  perform public.project_item_save(kid, it, 'video', 'renamed video', array[ma, mc], '2026-01-05', 0);
  perform public.project_item_stage(kid, it, 'todo', 'delivered');
  perform public.project_deal_save(kid, dl, 4, '2026-01-01', '2026-02-01', 150, 'USD', 'terms', 'https://example.com/c', 1);
  perform public.project_deal_save(kid, d2, 2, '2026-02-02', '2026-03-01', p_replaces => dl);
  if public.project_state(kid) #>> '{items,0,deal_id}' <> dl::text or public.project_state(kid) #>> '{deals,0,id}' <> d2::text then failed := failed || ' [the next agreement]'; end if;
  perform public.project_item_stage(kid, it, 'delivered', 'todo');
  perform public.project_item_archive(kid, it, true);
  perform public.project_archive(sib, true);
  if jsonb_array_length(public.project_list()) <> 2 then failed := failed || ' [archiving a project]'; end if;
  perform public.project_archive(sib, false);

  -- moving asks first; out of the parent, its people stop seeing it
  perform public.project_save(solo, 'test solo', p_my_name => 'owner');
  if public.project_move(solo, top) ->> 'moved' <> 'false' then failed := failed || ' [moved without asking]'; end if;
  perform public.project_move(solo, top, public.project_move(solo, top) ->> 'check');
  perform public.project_move(sib, null, public.project_move(sib, null) ->> 'check');
  perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
  if not (public.project_list() @> jsonb_build_array(jsonb_build_object('id', solo))) then failed := failed || ' [moving in]'; end if;
  if public.project_list() @> jsonb_build_array(jsonb_build_object('id', sib)) then failed := failed || ' [moving out]'; end if;

  -- leaving a child and removed from the parent: nothing left
  perform set_config('request.jwt.claims', json_build_object('sub', c, 'role', 'authenticated')::text, true);
  perform public.project_leave(kid);
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  perform public.project_member_remove(top, mb);
  foreach t in array array[b::text, c::text] loop
    perform set_config('request.jwt.claims', json_build_object('sub', t, 'role', 'authenticated')::text, true);
    if public.project_list() <> '[]' then failed := failed || ' [a removed member still sees]'; end if;
    select count(*) into n from public.project_items;
    if n <> 0 then failed := failed || ' [a removed member reads work]'; end if;
  end loop;

  -- archived: gone for the owner too, with what is under it
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  perform public.project_archive(top, true);
  if public.project_list() @> jsonb_build_array(jsonb_build_object('id', kid)) then failed := failed || ' [an archived parent keeps a child open]'; end if;

  -- an invite by email: only the account with that address finds it and can answer it
  perform public.project_save(s2, 'second test project', p_my_name => 'owner');
  perform public.project_invite_email(s2, 'Partner-space-test@example.invalid');
  inv := (public.project_state(s2) #>> '{invites,0,id}')::uuid;
  perform set_config('request.jwt.claims', json_build_object('sub', d, 'role', 'authenticated')::text, true);
  if public.project_invites_mine() <> '[]' then failed := failed || ' [outsider finds an invite for another address]'; end if;
  begin perform public.project_invite_answer(inv, true, 'outsider'); failed := failed || ' [outsider answers it]'; exception when others then null; end;
  perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
  if public.project_invites_mine() #>> '{0,id}' is distinct from inv::text then failed := failed || ' [the invited account does not find its invite]'; end if;
  perform public.project_invite_answer(inv, true, 'partner');
  if public.project_state(s2) ->> 'id' is null then failed := failed || ' [the invited account is not in]'; end if;

  -- a deleted account: run as the person, the way the page does it
  perform public.delete_my_account();

  -- a visitor who is not signed in
  reset role;
  perform set_config('request.jwt.claims', '', true);
  set local role anon;
  foreach t in array tables loop
    begin execute format('select 1 from (select 1 from public.%I) x', t); failed := failed || format(' [visitor reads %s]', t); exception when insufficient_privilege then null; end;
  end loop;
  begin perform public.project_list(); failed := failed || ' [visitor calls project_list]'; exception when insufficient_privilege then null; end;

  reset role;
  if failed = '' then raise exception 'ALL PASSED (rolled back on purpose, nothing was saved)';
  else raise exception 'FAILED:%', failed; end if;
end $$;
