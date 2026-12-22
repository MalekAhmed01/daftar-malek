-- Shared space: isolation test. Run in Supabase > SQL Editor AFTER schema.sql.
-- It makes three fake accounts (an owner, a partner, an outsider) and checks who sees what. It ends with an error ON PURPOSE:
-- that rolls everything back, so nothing is left behind. Read the error text: it must start with "ALL PASSED".
do $$
declare
  a uuid := gen_random_uuid(); b uuid := gen_random_uuid(); c uuid := gen_random_uuid();   -- owner, partner, outsider
  sp uuid := gen_random_uuid(); cl uuid := gen_random_uuid(); it uuid := gen_random_uuid(); dl uuid := gen_random_uuid(); d2 uuid := gen_random_uuid(); s2 uuid := gen_random_uuid(); inv uuid;
  tables text[] := array['spaces','space_members','space_clients','space_deals','space_prices','space_approvals','space_items','space_log'];
  t text; link text; dead text; ma uuid; mb uuid; n int; failed text := '';
begin
  insert into auth.users (id, instance_id, aud, role, email, raw_app_meta_data, raw_user_meta_data, email_confirmed_at, created_at, updated_at)
  select x.id, '00000000-0000-0000-0000-000000000000', 'authenticated', 'authenticated', x.who || '-space-test@example.invalid', '{}', '{}', now(), now(), now()
  from (values (a, 'owner'), (b, 'partner'), (c, 'outsider')) x(id, who);

  -- the owner: a space, a client with an agreement and a video, and a private client in their own notebook
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  set local role authenticated;
  perform public.space_create(sp, 'test space', 'owner');
  ma := (public.space_state(sp) ->> 'me')::uuid;
  perform public.space_client_save(sp, cl, 'shared client');
  perform public.space_deal_save(sp, cl, dl, 3, '2026-01-01', '2026-02-01', 100, 'USD');
  perform public.space_item_save(sp, cl, it, 'video', 'a video', array[ma]);
  insert into public.docs (col, id, data) values ('clients', 'private-1', '{"name":"private client"}');
  dead := public.space_invite_create(sp) ->> 'token';
  perform public.space_invite_revoke(sp);

  -- a cancelled link lets nobody in; an outsider sees nothing and changes nothing
  perform set_config('request.jwt.claims', json_build_object('sub', c, 'role', 'authenticated')::text, true);
  begin perform public.space_invite_accept(dead, 'outsider'); failed := failed || ' [cancelled link works]'; exception when others then null; end;
  foreach t in array tables loop
    execute format('select count(*) from (select 1 from public.%I) x', t) into n;
    if n <> 0 then failed := failed || format(' [outsider sees %s]', t); end if;
  end loop;
  begin perform public.space_state(sp); failed := failed || ' [outsider opens the space]'; exception when others then null; end;
  begin perform public.space_item_stage(sp, it, 'todo', 'doing'); failed := failed || ' [outsider moves a video]'; exception when others then null; end;

  -- the partner joins: sees the space, not the owner's notebook; cannot write to tables or finish the owner's video
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  link := public.space_invite_create(sp) ->> 'token';
  perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
  perform public.space_invite_accept(link, 'partner');
  mb := (public.space_state(sp) ->> 'me')::uuid;
  foreach t in array tables loop
    execute format('select count(*) from (select 1 from public.%I) x', t) into n;
    if n = 0 then failed := failed || format(' [partner does not see %s]', t); end if;
    begin execute format('delete from public.%I', t); failed := failed || format(' [partner deletes from %s]', t); exception when insufficient_privilege then null; end;
  end loop;
  select count(*) into n from public.docs;
  if n <> 0 then failed := failed || ' [partner sees a private client]'; end if;
  begin update public.space_log set member_id = mb; failed := failed || ' [partner edits the log]'; exception when insufficient_privilege then null; end;
  begin perform public.space_item_stage(sp, it, 'todo', 'delivered'); failed := failed || ' [partner delivers the owner''s video]'; exception when others then null; end;
  perform set_config('request.jwt.claims', json_build_object('sub', c, 'role', 'authenticated')::text, true);
  begin perform public.space_invite_accept(link, 'outsider'); failed := failed || ' [used link works again]'; exception when others then null; end;

  -- the everyday functions once each, so nothing runs for the first time on the live project in real use
  perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
  perform public.space_deal_approve(sp, dl, 1);
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  perform public.space_client_save(sp, cl, 'renamed client', 0);
  perform public.space_item_save(sp, cl, it, 'video', 'renamed video', array[ma, mb], '2026-01-05', 0);
  perform public.space_item_stage(sp, it, 'todo', 'delivered');
  perform public.space_deal_save(sp, cl, dl, 4, '2026-01-01', '2026-02-01', 150, 'USD', 'terms', 'https://example.com/c', 1);
  perform public.space_deal_save(sp, cl, d2, 2, '2026-02-02', '2026-03-01', p_replaces => dl);
  if public.space_state(sp) #>> '{items,0,deal_id}' <> dl::text or public.space_state(sp) #>> '{deals,0,id}' <> d2::text then failed := failed || ' [the next agreement]'; end if;
  perform public.space_item_stage(sp, it, 'delivered', 'todo');
  perform public.space_item_archive(sp, it, true);
  perform public.space_client_archive(sp, cl, true);
  if public.space_state(sp) -> 'clients' <> '[]' then failed := failed || ' [archiving a client]'; end if;
  perform public.space_client_archive(sp, cl, false);

  -- removed: sees nothing
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  perform public.space_member_remove(sp, mb);
  perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
  foreach t in array tables loop
    execute format('select count(*) from (select 1 from public.%I) x', t) into n;
    if n <> 0 then failed := failed || format(' [removed member sees %s]', t); end if;
  end loop;

  -- closed: gone for the owner too
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  perform public.space_archive(sp);
  if public.space_list() <> '[]' then failed := failed || ' [a closed space is still open]'; end if;

  -- an invite by email: only the account with that address finds it and can answer it
  perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
  perform public.space_create(s2, 'second test space', 'owner');
  perform public.space_invite_email(s2, 'Partner-space-test@example.invalid');
  inv := (public.space_state(s2) #>> '{invites,0,id}')::uuid;
  perform set_config('request.jwt.claims', json_build_object('sub', c, 'role', 'authenticated')::text, true);
  if public.space_invites_mine() <> '[]' then failed := failed || ' [outsider finds an invite for another address]'; end if;
  begin perform public.space_invite_answer(inv, true, 'outsider'); failed := failed || ' [outsider answers it]'; exception when others then null; end;
  perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
  if public.space_invites_mine() #>> '{0,id}' is distinct from inv::text then failed := failed || ' [the invited account does not find its invite]'; end if;
  perform public.space_invite_answer(inv, true, 'partner');
  if public.space_state(s2) ->> 'id' is null then failed := failed || ' [the invited account is not in]'; end if;

  -- a visitor who is not signed in
  reset role;
  perform set_config('request.jwt.claims', '', true);
  set local role anon;
  foreach t in array tables loop
    begin execute format('select 1 from public.%I', t); failed := failed || format(' [visitor reads %s]', t); exception when insufficient_privilege then null; end;
  end loop;
  begin perform public.space_list(); failed := failed || ' [visitor calls space_list]'; exception when insufficient_privilege then null; end;

  reset role;
  if failed = '' then raise exception 'ALL PASSED (rolled back on purpose, nothing was saved)';
  else raise exception 'FAILED:%', failed; end if;
end $$;
