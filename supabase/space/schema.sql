-- The shared space (issue #115, phase 1A): clients, agreements and work that two partners see and change together.
-- Run in Supabase > SQL Editor, AFTER supabase/beta/schema.sql, in the same project. Safe to run again. Then run rls_test.sql.
--
-- How it is kept safe:
--   * Reading: Row Level Security. A signed-in person sees rows of the spaces they are in now, and nothing else.
--   * Writing: nobody can write to a table. Every change goes through a function below, which checks who is asking, so nobody can
--     write in someone else's name. The personal table (docs) is not touched and stays closed to its owner.
--   * The log is written by triggers, and no function or grant can change it.
--   * An invite by email is for the account with that address, so «Confirm email» must be ON in Supabase > Authentication.
-- Errors the page understands: the HTTP status is in the code (PT403 = 403, PostgREST), the reason is one word in the message.

create schema if not exists space_private;
revoke all on schema space_private from public, anon, authenticated;
grant usage on schema space_private to authenticated;

-- ---------- tables ----------
create table if not exists public.spaces (
  id          uuid primary key,
  name        text not null check (length(name) between 1 and 80),
  rev         bigint not null default 0,          -- moves with every change in the space: the page asks «anything after rev?»
  created_at  timestamptz not null default now(),
  archived_at timestamptz
);

-- A member keeps their row after leaving, so old work keeps its name. The role lives here; phase 4 adds an employee role.
create table if not exists public.space_members (
  id         uuid primary key default gen_random_uuid(),
  space_id   uuid not null references public.spaces(id),
  user_id    uuid references auth.users(id) on delete set null,   -- empty after the account is deleted
  name       text not null check (length(name) between 1 and 40),
  role       text not null default 'partner' check (role in ('owner','partner')),
  joined_at  timestamptz not null default now(),
  removed_at timestamptz,
  unique (space_id, user_id)
);
create unique index if not exists space_members_name on public.space_members (space_id, lower(name)) where removed_at is null;
create unique index if not exists space_members_owner on public.space_members (space_id) where role = 'owner';
create index if not exists space_members_user on public.space_members (user_id) where removed_at is null;

create table if not exists public.space_invites (
  id         uuid primary key default gen_random_uuid(),
  space_id   uuid not null references public.spaces(id),
  token_hash text unique,                         -- a link: it is shown once and never stored
  email      text,                                -- or an address: only the account that has it can answer. Emptied when the invite is closed
  created_by uuid not null references public.space_members(id),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default now() + interval '7 days',
  used_at    timestamptz,
  used_by    uuid references public.space_members(id),
  revoked_at timestamptz,
  check (used_at is not null or revoked_at is not null or (token_hash is null) <> (email is null))
);
create index if not exists space_invites_space on public.space_invites (space_id);
create index if not exists space_invites_email on public.space_invites (email) where email is not null;

create table if not exists public.space_clients (
  id          uuid primary key,
  space_id    uuid not null references public.spaces(id),
  name        text not null check (length(name) between 1 and 120),
  rev         int not null default 0,
  created_by  uuid not null references public.space_members(id),
  created_at  timestamptz not null default now(),
  archived_at timestamptz,
  unique (id, space_id)
);
create unique index if not exists space_clients_name on public.space_clients (space_id, lower(name)) where archived_at is null;

-- What was agreed with the client. One is current per client; a new one archives the one before it.
create table if not exists public.space_deals (
  id          uuid primary key,
  space_id    uuid not null references public.spaces(id),
  client_id   uuid not null,
  count       int  not null check (count between 1 and 999),
  starts_on   date not null check (starts_on between '2000-01-01' and '2100-01-01'),
  ends_on     date not null check (ends_on between '2000-01-01' and '2100-01-01'),
  terms       text not null default '' check (length(terms) <= 2000),
  link        text not null default '' check (link = '' or (length(link) <= 500 and link ~* '^https?://[^[:space:]]+$')),
  version     int  not null default 1,            -- an approval belongs to one version, so an edit needs approval again
  created_by  uuid not null references public.space_members(id),
  created_at  timestamptz not null default now(),
  archived_at timestamptz,
  check (ends_on >= starts_on),
  unique (id, space_id),
  foreign key (client_id, space_id) references public.space_clients (id, space_id)
);
create unique index if not exists space_deals_current on public.space_deals (client_id) where archived_at is null;

-- The price is apart from the agreement so that phase 4 can close it to employees here, not only in the page.
create table if not exists public.space_prices (
  deal_id  uuid primary key,
  space_id uuid not null,
  price    numeric(12,2) check (price >= 0),
  currency text check (currency in ('EGP','USD','SAR','AED','KWD','QAR','EUR')),
  check ((price is null) = (currency is null)),
  foreign key (deal_id, space_id) references public.space_deals (id, space_id)
);

create table if not exists public.space_approvals (
  deal_id     uuid not null,
  space_id    uuid not null,
  member_id   uuid not null references public.space_members(id),
  version     int  not null,
  approved_at timestamptz not null default now(),
  primary key (deal_id, member_id, version),
  foreign key (deal_id, space_id) references public.space_deals (id, space_id)
);

-- Videos and simple tasks. Only a video that reached «delivered» counts in the agreement.
create table if not exists public.space_items (
  id          uuid primary key,
  space_id    uuid not null references public.spaces(id),
  client_id   uuid not null,
  kind        text not null check (kind in ('video','task')),
  title       text not null check (length(title) between 1 and 200),
  assignees   uuid[] not null check (cardinality(assignees) between 1 and 10),   -- member ids; more than one = any of them can finish it
  due_on      date check (due_on between '2000-01-01' and '2100-01-01'),
  stage       text not null default 'todo',
  done_on     date,                               -- the day in Cairo, so both partners count the same
  done_at     timestamptz,
  done_by     uuid references public.space_members(id),
  deal_id     uuid references public.space_deals(id),   -- set when an agreement is closed: this video was counted there
  rev         int not null default 0,
  created_by  uuid not null references public.space_members(id),
  created_at  timestamptz not null default now(),
  archived_at timestamptz,
  constraint space_items_stage check ((kind = 'video' and stage in ('todo','doing','draft','changes','delivered')) or (kind = 'task' and stage in ('todo','done'))),
  constraint space_items_done check ((stage in ('delivered','done')) = (done_at is not null) and (done_at is null) = (done_on is null) and (done_at is null) = (done_by is null)),
  foreign key (client_id, space_id) references public.space_clients (id, space_id)
);
create index if not exists space_items_space on public.space_items (space_id) where archived_at is null;

create table if not exists public.space_log (
  id        bigint generated always as identity primary key,
  space_id  uuid not null references public.spaces(id),
  at        timestamptz not null default now(),
  member_id uuid references public.space_members(id),
  entity    text not null,
  entity_id uuid not null,
  client_id uuid,
  action    text not null check (action in ('insert','update')),
  changes   jsonb not null                        -- {"field": [from, to]}
);
create index if not exists space_log_space on public.space_log (space_id, id);

-- ---------- who is asking ----------
-- security definer: these read the members table for the row rules without going through the rules again
create or replace function space_private.mine() returns setof uuid
language sql stable security definer set search_path = '' as $$
  select m.space_id from public.space_members m join public.spaces s on s.id = m.space_id
  where m.user_id = auth.uid() and m.removed_at is null and s.archived_at is null
$$;
create or replace function space_private.owned() returns setof uuid
language sql stable security definer set search_path = '' as $$
  select m.space_id from public.space_members m join public.spaces s on s.id = m.space_id
  where m.user_id = auth.uid() and m.removed_at is null and s.archived_at is null and m.role = 'owner'
$$;
create or replace function space_private.me(p_space uuid) returns uuid
language sql stable security definer set search_path = '' as $$
  select id from public.space_members where space_id = p_space and user_id = auth.uid() and removed_at is null
$$;
-- The address of whoever is signed in, once Supabase has confirmed it: an account that only typed an address must not find its invites.
create or replace function space_private.my_email() returns text
language sql stable security definer set search_path = '' as $$
  select lower(email) from auth.users where id = auth.uid() and email_confirmed_at is not null
$$;

-- ---------- reading ----------
do $$
declare t text;
begin
  foreach t in array array['spaces','space_members','space_invites','space_clients','space_deals','space_prices','space_approvals','space_items','space_log'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('revoke all on public.%I from public, anon, authenticated', t);
    execute format('drop policy if exists %I on public.%I', t || '_select', t);
  end loop;
end $$;
grant select on public.spaces, public.space_clients, public.space_deals, public.space_prices, public.space_approvals, public.space_items, public.space_log to authenticated;
grant select (id, space_id, name, role, joined_at, removed_at) on public.space_members to authenticated;          -- not the account id
grant select (id, space_id, email, created_by, created_at, expires_at, used_at, used_by, revoked_at) on public.space_invites to authenticated;   -- not the hash

create policy spaces_select          on public.spaces          for select to authenticated using (id       in (select space_private.mine()));
create policy space_members_select   on public.space_members   for select to authenticated using (space_id in (select space_private.mine()));
create policy space_invites_select   on public.space_invites   for select to authenticated using (space_id in (select space_private.owned()));
create policy space_clients_select   on public.space_clients   for select to authenticated using (space_id in (select space_private.mine()));
create policy space_deals_select     on public.space_deals     for select to authenticated using (space_id in (select space_private.mine()));
create policy space_prices_select    on public.space_prices    for select to authenticated using (space_id in (select space_private.mine()));
create policy space_approvals_select on public.space_approvals for select to authenticated using (space_id in (select space_private.mine()));
create policy space_items_select     on public.space_items     for select to authenticated using (space_id in (select space_private.mine()));
create policy space_log_select       on public.space_log       for select to authenticated using (space_id in (select space_private.mine()));

-- These two run as the person asking (security invoker), so the rules above decide what is in the answer.
create or replace function public.space_list() returns jsonb
language sql stable security invoker set search_path = '' as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', s.id, 'name', s.name, 'role', m.role) order by s.created_at), '[]')
  from public.spaces s join public.space_members m on m.id = space_private.me(s.id)
$$;

-- Everything the page shows, in one answer; null when nothing changed since p_rev.
create or replace function public.space_state(p_space uuid, p_rev bigint default null) returns jsonb
language plpgsql stable security invoker set search_path = '' as $$
declare s public.spaces;
begin
  select * into s from public.spaces where id = p_space;
  if not found then raise exception using errcode = 'PT403', message = 'not_member'; end if;
  if s.rev = p_rev then return null; end if;
  return jsonb_build_object(
    'id', s.id, 'name', s.name, 'rev', s.rev, 'me', space_private.me(s.id),
    'members', (select jsonb_agg(jsonb_build_object('id', id, 'name', name, 'role', role, 'joined_at', joined_at, 'removed', removed_at is not null) order by joined_at, id)
                from public.space_members where space_id = s.id),
    'invite',  (select jsonb_build_object('expires_at', expires_at) from public.space_invites
                where space_id = s.id and used_at is null and revoked_at is null and expires_at > now() and email is null order by created_at desc limit 1),
    'invites', (select coalesce(jsonb_agg(jsonb_build_object('id', id, 'email', email, 'expires_at', expires_at) order by created_at, id), '[]') from public.space_invites
                where space_id = s.id and used_at is null and revoked_at is null and expires_at > now() and email is not null),   -- the row rules leave this empty for a partner
    'clients', (select coalesce(jsonb_agg(jsonb_build_object('id', id, 'name', name, 'rev', rev, 'created_by', created_by) order by created_at, id), '[]')
                from public.space_clients where space_id = s.id and archived_at is null),
    'deals',   (select coalesce(jsonb_agg(jsonb_build_object('id', d.id, 'client_id', d.client_id, 'count', d.count, 'starts_on', d.starts_on, 'ends_on', d.ends_on,
                    'terms', d.terms, 'link', d.link, 'version', d.version, 'price', p.price, 'currency', p.currency,
                    'approvals', (select coalesce(jsonb_agg(jsonb_build_object('member_id', a.member_id, 'at', a.approved_at) order by a.approved_at), '[]')
                                  from public.space_approvals a where a.deal_id = d.id and a.version = d.version))), '[]')
                from public.space_deals d left join public.space_prices p on p.deal_id = d.id where d.space_id = s.id and d.archived_at is null),
    'items',   (select coalesce(jsonb_agg(jsonb_build_object('id', i.id, 'client_id', i.client_id, 'kind', i.kind, 'title', i.title, 'assignees', i.assignees, 'due_on', i.due_on,
                    'stage', i.stage, 'done_on', i.done_on, 'done_at', i.done_at, 'done_by', i.done_by, 'deal_id', i.deal_id, 'rev', i.rev) order by i.created_at, i.id), '[]')
                from public.space_items i join public.space_clients c on c.id = i.client_id and c.archived_at is null
                where i.space_id = s.id and i.archived_at is null));
end $$;

-- ---------- helpers for the write functions (closed to everybody) ----------
-- Every write starts here: it checks that the person is in the space and locks it, so changes in one space run one after the other.
create or replace function space_private.enter(p_space uuid, p_owner boolean default false) returns uuid
language plpgsql security definer set search_path = '' as $$
declare m public.space_members;
begin
  if not exists (select 1 from space_private.mine() x where x = p_space) then raise exception using errcode = 'PT403', message = 'not_member'; end if;
  perform 1 from public.spaces where id = p_space for update;
  -- read again: they may have been removed, or the space closed, while this waited for the lock
  select mm.* into m from public.space_members mm join public.spaces s on s.id = mm.space_id
    where mm.space_id = p_space and mm.user_id = auth.uid() and mm.removed_at is null and s.archived_at is null;
  if not found then raise exception using errcode = 'PT403', message = 'not_member'; end if;
  if p_owner and m.role <> 'owner' then raise exception using errcode = 'PT403', message = 'not_owner'; end if;
  return m.id;
end $$;

-- one clean line of text: no line breaks or control characters, single spaces, not empty, not longer than p_max
create or replace function space_private.txt(p_text text, p_max int) returns text
language plpgsql immutable set search_path = '' as $$
declare t text := btrim(regexp_replace(coalesce(p_text, ''), '[[:space:][:cntrl:]]+', ' ', 'g'));
begin
  if t = '' or length(t) > p_max then raise exception using errcode = 'PT422', message = 'bad_text'; end if;
  return t;
end $$;

-- may this person change this item? it is on them, or everybody it was on has left the space
create or replace function space_private.can_edit(p_me uuid, p_assignees uuid[]) returns boolean
language sql stable security definer set search_path = '' as $$
  select p_me = any(p_assignees) or not exists (select 1 from public.space_members where id = any(p_assignees) and removed_at is null)
$$;

create or replace function space_private.item(p_space uuid, p_id uuid, p_me uuid) returns public.space_items
language plpgsql security definer set search_path = '' as $$
declare i public.space_items;
begin
  select * into i from public.space_items where id = p_id and space_id = p_space;
  if not found then raise exception using errcode = 'PT409', message = 'gone'; end if;
  if not space_private.can_edit(p_me, i.assignees) then raise exception using errcode = 'PT403', message = 'not_yours'; end if;
  return i;
end $$;

create or replace function space_private.need_client(p_space uuid, p_client uuid) returns void
language plpgsql security definer set search_path = '' as $$
begin
  perform 1 from public.space_clients where id = p_client and space_id = p_space and archived_at is null;
  if not found then raise exception using errcode = 'PT409', message = 'gone'; end if;
end $$;

-- ---------- the log ----------
create or replace function space_private.log() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
  o jsonb := case when tg_op = 'UPDATE' then to_jsonb(old) else '{}' end;
  n jsonb := to_jsonb(new);
  sid uuid := coalesce(n ->> 'space_id', n ->> 'id')::uuid;
  ch jsonb;
begin
  select jsonb_object_agg(k, jsonb_build_array(o -> k, n -> k)) into ch from jsonb_object_keys(n) k
  where k <> all (array['id','space_id','client_id','user_id','token_hash','email','rev','created_by','created_at','joined_at'])
    and coalesce(o -> k, 'null') <> coalesce(n -> k, 'null');
  if ch is null then return null; end if;
  insert into public.space_log (space_id, member_id, entity, entity_id, client_id, action, changes)
  values (sid, (select id from public.space_members where space_id = sid and user_id = auth.uid()), tg_argv[0],
          coalesce(n ->> 'id', n ->> 'deal_id')::uuid, (n ->> 'client_id')::uuid, lower(tg_op), ch);
  update public.spaces set rev = rev + 1 where id = sid;
  return null;
end $$;

-- a deleted account (user_id becomes empty) leaves the space like a removed member; if it was the owner, the one who has been in the
-- space the longest takes over, or nobody could invite, remove or close it any more
create or replace function space_private.left_account() returns trigger
language plpgsql set search_path = '' as $$
begin
  if new.user_id is null then new.removed_at := coalesce(new.removed_at, now()); new.role := 'partner'; end if;
  return new;
end $$;
create or replace function space_private.next_owner() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  update public.space_members set role = 'owner'
    where id = (select id from public.space_members where space_id = new.space_id and removed_at is null order by joined_at, id limit 1);
  if not found then   -- nobody is left: close it, or an invite still open would let someone in to a space with no owner
    update public.space_invites set revoked_at = now(), email = null where space_id = new.space_id and used_at is null and revoked_at is null;
    update public.spaces set archived_at = coalesce(archived_at, now()) where id = new.space_id;
  end if;
  return null;
end $$;
drop trigger if exists space_left_account on public.space_members;
create trigger space_left_account before update of user_id on public.space_members for each row execute function space_private.left_account();
drop trigger if exists space_next_owner on public.space_members;
create trigger space_next_owner after update of user_id on public.space_members for each row when (old.role = 'owner' and new.user_id is null) execute function space_private.next_owner();

do $$
declare t text[];
begin
  foreach t slice 1 in array array[['space_members','member'],['space_invites','invite'],['space_clients','client'],['space_deals','deal'],
                                   ['space_prices','price'],['space_approvals','approval'],['space_items','item']] loop
    execute format('drop trigger if exists space_log on public.%I', t[1]);
    execute format('create trigger space_log after insert or update on public.%I for each row execute function space_private.log(%L)', t[1], t[2]);
  end loop;
end $$;
drop trigger if exists space_log on public.spaces;   -- its first line is the owner joining
create trigger space_log after update of name, archived_at on public.spaces for each row execute function space_private.log('space');

-- ---------- writing: the space and its people ----------
-- The page makes the ids, so a request that is sent twice (the answer got lost) makes one row. The same id with other content is not a
-- repeat: it is refused as «changed», never answered as if it were saved.
create or replace function public.space_create(p_id uuid, p_name text, p_my_name text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception using errcode = 'PT401', message = 'not_signed_in'; end if;
  if p_id in (select space_private.owned()) then   -- sent again: the names may have been corrected meanwhile
    update public.spaces set name = space_private.txt(p_name, 80) where id = p_id;
    update public.space_members set name = space_private.txt(p_my_name, 40) where space_id = p_id and user_id = auth.uid();
    return;
  end if;
  if (select count(*) from space_private.owned()) >= 10 then raise exception using errcode = 'PT409', message = 'too_many'; end if;
  insert into public.spaces (id, name) values (p_id, space_private.txt(p_name, 80));
  insert into public.space_members (space_id, user_id, name, role) values (p_id, auth.uid(), space_private.txt(p_my_name, 40), 'owner');
end $$;

create or replace function public.space_archive(p_space uuid) returns void
language plpgsql security definer set search_path = '' as $$
begin
  perform space_private.enter(p_space, true);
  update public.space_invites set revoked_at = now(), email = null where space_id = p_space and used_at is null and revoked_at is null;
  update public.spaces set archived_at = now() where id = p_space;
end $$;

-- One open link at a time, for one person. The link is in this answer only.
create or replace function public.space_invite_create(p_space uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare me uuid := space_private.enter(p_space, true);
  token text := replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '');
  until timestamptz;
begin
  update public.space_invites set revoked_at = now() where space_id = p_space and used_at is null and revoked_at is null and email is null;
  insert into public.space_invites (space_id, token_hash, created_by) values (p_space, encode(sha256(token::bytea), 'hex'), me) returning expires_at into until;
  return jsonb_build_object('token', token, 'expires_at', until);
end $$;

-- p_id empty = the open link; otherwise one invite by email
create or replace function public.space_invite_revoke(p_space uuid, p_id uuid default null) returns void
language plpgsql security definer set search_path = '' as $$
begin
  perform space_private.enter(p_space, true);
  update public.space_invites set revoked_at = now(), email = null where space_id = p_space and used_at is null and revoked_at is null
    and case when p_id is null then email is null else id = p_id end;
end $$;

-- The only thing a visitor who is not signed in can call: what the person holding the link needs to know before signing in.
create or replace function public.space_invite_peek(p_token text) returns jsonb
language sql stable security definer set search_path = '' as $$
  select jsonb_build_object('space', s.name, 'by', m.name, 'expires_at', i.expires_at)
  from public.space_invites i join public.spaces s on s.id = i.space_id join public.space_members m on m.id = i.created_by
  where i.token_hash = encode(sha256(convert_to(p_token, 'UTF8')), 'hex') and i.used_at is null and i.revoked_at is null and i.expires_at > now() and s.archived_at is null
$$;

-- Both ways in end here. The space is locked first, so of two people opening one link the second waits, then finds it used.
create or replace function space_private.join_space(p_invite uuid, p_name text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare inv public.space_invites; me uuid; nm text;
begin
  perform 1 from public.spaces where id = (select space_id from public.space_invites where id = p_invite) for update;
  select i.* into inv from public.space_invites i join public.spaces s on s.id = i.space_id
    where i.id = p_invite and i.used_at is null and i.revoked_at is null and i.expires_at > now() and s.archived_at is null;
  if not found then raise exception using errcode = 'PT410', message = 'invite_dead'; end if;
  nm := space_private.txt(p_name, 40);
  if (select count(*) from public.space_members where space_id = inv.space_id and removed_at is null) >= 10 then raise exception using errcode = 'PT409', message = 'full'; end if;
  begin
    insert into public.space_members (space_id, user_id, name) values (inv.space_id, auth.uid(), nm)
      on conflict (space_id, user_id) do update set removed_at = null, name = excluded.name returning id into me;
  exception when unique_violation then raise exception using errcode = 'PT409', message = 'name_taken'; end;
  update public.space_invites set used_at = now(), used_by = me, email = null where id = inv.id;
  update public.space_invites set revoked_at = now(), email = null where space_id = inv.space_id and used_at is null and revoked_at is null and email = space_private.my_email();   -- the other way in
  return inv.space_id;
end $$;

create or replace function public.space_invite_accept(p_token text, p_name text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare inv public.space_invites;
begin
  if auth.uid() is null then raise exception using errcode = 'PT401', message = 'not_signed_in'; end if;
  select * into inv from public.space_invites where token_hash = encode(sha256(convert_to(p_token, 'UTF8')), 'hex');
  if inv.space_id in (select space_private.mine()) then return inv.space_id; end if;
  return space_private.join_space(inv.id, p_name);
end $$;

-- An invite by email waits inside the page for the account with that address; no message is sent. The answer is the same whether the address
-- has an account or not, so nobody can use this to find out who has one.
create or replace function public.space_invite_email(p_space uuid, p_email text) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := space_private.enter(p_space, true); mail text := lower(btrim(coalesce(p_email, '')));
begin
  if length(mail) > 254 or mail !~ '^[^@[:space:][:cntrl:]]+@[^@[:space:][:cntrl:]]+[.][^@[:space:][:cntrl:]]+$' then raise exception using errcode = 'PT422', message = 'bad_email'; end if;
  if exists (select 1 from public.space_members m join auth.users u on u.id = m.user_id where m.space_id = p_space and m.removed_at is null and lower(u.email) = mail) then
    raise exception using errcode = 'PT409', message = 'already_in'; end if;
  update public.space_invites set revoked_at = now(), email = null where space_id = p_space and used_at is null and revoked_at is null and (email = mail or email is not null and expires_at <= now());
  if (select count(*) from public.space_members where space_id = p_space and removed_at is null)
     + (select count(*) from public.space_invites where space_id = p_space and used_at is null and revoked_at is null and expires_at > now() and email is not null) >= 10 then
    raise exception using errcode = 'PT409', message = 'full'; end if;
  insert into public.space_invites (space_id, email, created_by) values (p_space, mail, me);
end $$;

-- the invites waiting for whoever is signed in
create or replace function public.space_invites_mine() returns jsonb
language sql stable security definer set search_path = '' as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', i.id, 'space', s.name, 'by', m.name, 'expires_at', i.expires_at) order by i.created_at), '[]')
  from public.space_invites i join public.spaces s on s.id = i.space_id join public.space_members m on m.id = i.created_by
  where i.email = space_private.my_email() and i.used_at is null and i.revoked_at is null and i.expires_at > now() and s.archived_at is null
$$;

create or replace function public.space_invite_answer(p_id uuid, p_yes boolean, p_name text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare sid uuid;
begin
  if auth.uid() is null then raise exception using errcode = 'PT401', message = 'not_signed_in'; end if;
  select i.space_id into sid from public.space_invites i where i.id = p_id and i.used_by = space_private.me(i.space_id);
  if p_yes and sid is not null then return sid; end if;   -- the same yes, sent again
  perform 1 from public.space_invites where id = p_id and email = space_private.my_email();
  if not found then raise exception using errcode = 'PT410', message = 'invite_dead'; end if;
  if p_yes then return space_private.join_space(p_id, p_name); end if;
  update public.space_invites set revoked_at = now(), email = null where id = p_id and used_at is null and revoked_at is null;
  return null;
end $$;

create or replace function public.space_member_remove(p_space uuid, p_member uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := space_private.enter(p_space, true);
begin
  if p_member = me then raise exception using errcode = 'PT422', message = 'owner_stays'; end if;
  update public.space_members set removed_at = now() where id = p_member and space_id = p_space and removed_at is null;
  update public.space_invites set revoked_at = now() where space_id = p_space and used_at is null and revoked_at is null and email is null;   -- they may hold an open link
end $$;

-- ---------- writing: clients and agreements ----------
create or replace function public.space_client_save(p_space uuid, p_id uuid, p_name text, p_rev int default null) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := space_private.enter(p_space); nm text := space_private.txt(p_name, 120);
begin
  if p_rev is null then
    if exists (select 1 from public.space_clients where id = p_id and space_id = p_space and name = nm and archived_at is null) then return; end if;
    if exists (select 1 from public.space_clients where id = p_id) then raise exception using errcode = 'PT409', message = 'changed'; end if;
    insert into public.space_clients (id, space_id, name, created_by) values (p_id, p_space, nm, me);
  else
    update public.space_clients set name = nm, rev = rev + 1 where id = p_id and space_id = p_space and rev = p_rev and archived_at is null;
    if not found then raise exception using errcode = 'PT409', message = 'changed'; end if;
  end if;
exception when unique_violation then raise exception using errcode = 'PT409', message = 'name_taken';
end $$;

-- By whoever added it, or the owner; never while someone else still has open work there, alone or together with them.
create or replace function public.space_client_archive(p_space uuid, p_id uuid, p_on boolean) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := space_private.enter(p_space); c public.space_clients;
begin
  select * into c from public.space_clients where id = p_id and space_id = p_space;
  if not found then raise exception using errcode = 'PT409', message = 'gone'; end if;
  if c.created_by <> me and p_space not in (select space_private.owned()) then raise exception using errcode = 'PT403', message = 'not_yours'; end if;
  if p_on and exists (select 1 from public.space_items i join public.space_members m on m.id = any(i.assignees) and m.id <> me and m.removed_at is null
      where i.client_id = p_id and i.archived_at is null and i.done_at is null) then
    raise exception using errcode = 'PT409', message = 'has_open'; end if;
  update public.space_clients set archived_at = case when p_on then now() end, rev = rev + 1 where id = p_id and (archived_at is null) = p_on;
exception when unique_violation then raise exception using errcode = 'PT409', message = 'name_taken';
end $$;

-- p_version empty = a new agreement; then p_replaces names the current one the person was looking at (empty when there was none).
-- Whoever saves has agreed to what they wrote; the others agree to that version.
create or replace function public.space_deal_save(p_space uuid, p_client uuid, p_id uuid, p_count int, p_starts date, p_ends date,
  p_price numeric default null, p_currency text default null, p_terms text default '', p_link text default '', p_version int default null, p_replaces uuid default null) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := space_private.enter(p_space); d public.space_deals; pr public.space_prices; cur uuid; prev uuid; moved boolean := false;
  tr text := btrim(coalesce(p_terms, '')); ln text := btrim(coalesce(p_link, '')); v int := 1;
begin
  perform space_private.need_client(p_space, p_client);
  if p_version is null then
    if exists (select 1 from public.space_deals x join public.space_prices y on y.deal_id = x.id where x.id = p_id and x.space_id = p_space and x.client_id = p_client and x.archived_at is null
      and (x.count, x.starts_on, x.ends_on, x.terms, x.link, y.price, y.currency) is not distinct from (p_count, p_starts, p_ends, tr, ln, p_price::numeric(12,2), p_currency)) then return; end if;
    select id into cur from public.space_deals where client_id = p_client and archived_at is null;
    if cur is distinct from p_replaces or exists (select 1 from public.space_deals where id = p_id) then raise exception using errcode = 'PT409', message = 'changed'; end if;
    prev := cur; moved := true;
    if cur is not null then
      update public.space_deals set archived_at = now() where id = cur;
    end if;
    insert into public.space_deals (id, space_id, client_id, count, starts_on, ends_on, terms, link, created_by) values (p_id, p_space, p_client, p_count, p_starts, p_ends, tr, ln, me);
    insert into public.space_prices (deal_id, space_id, price, currency) values (p_id, p_space, p_price, p_currency);
  else
    select * into d from public.space_deals where id = p_id and space_id = p_space and client_id = p_client and archived_at is null and version = p_version;
    if not found then raise exception using errcode = 'PT409', message = 'changed'; end if;
    select * into pr from public.space_prices where deal_id = p_id;
    if (d.count, d.starts_on, d.ends_on, d.terms, d.link, pr.price, pr.currency) is not distinct from (p_count, p_starts, p_ends, tr, ln, p_price::numeric(12,2), p_currency) then return; end if;
    v := d.version + 1; moved := d.starts_on <> p_starts;
    select id into prev from public.space_deals where client_id = p_client and archived_at is not null order by archived_at desc limit 1;
    update public.space_deals set count = p_count, starts_on = p_starts, ends_on = p_ends, terms = tr, link = ln, version = v where id = p_id;
    update public.space_prices set price = p_price, currency = p_currency where deal_id = p_id;
  end if;
  -- the first day of the current agreement splits the delivered videos: before it they are the closed agreement's, from it on they are this one's,
  -- also when the renewal is written days after that day
  if moved and prev is not null then
    update public.space_items set deal_id = null where deal_id = prev and done_on >= p_starts;
    update public.space_items i set deal_id = prev from public.space_deals o
      where o.id = prev and i.client_id = p_client and i.stage = 'delivered' and i.deal_id is null and i.done_on >= o.starts_on and i.done_on < p_starts and i.archived_at is null;
  end if;
  insert into public.space_approvals (deal_id, space_id, member_id, version) values (p_id, p_space, me, v);
exception when check_violation or not_null_violation or numeric_value_out_of_range then raise exception using errcode = 'PT422', message = 'bad_deal';
end $$;

create or replace function public.space_deal_approve(p_space uuid, p_id uuid, p_version int) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := space_private.enter(p_space);
begin
  perform 1 from public.space_deals where id = p_id and space_id = p_space and version = p_version and archived_at is null;
  if not found then raise exception using errcode = 'PT409', message = 'changed'; end if;
  insert into public.space_approvals (deal_id, space_id, member_id, version) values (p_id, p_space, me, p_version) on conflict do nothing;
end $$;

-- ---------- writing: videos and tasks ----------
create or replace function public.space_item_save(p_space uuid, p_client uuid, p_id uuid, p_kind text, p_title text, p_assignees uuid[], p_due date default null, p_rev int default null) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := space_private.enter(p_space); i public.space_items; who uuid[]; t text := space_private.txt(p_title, 200);
begin
  select array_agg(id order by joined_at, id) into who from public.space_members where space_id = p_space and id = any(p_assignees) and removed_at is null;
  if who is null or cardinality(who) <> (select count(distinct x) from unnest(p_assignees) x) then raise exception using errcode = 'PT422', message = 'bad_who'; end if;
  perform space_private.need_client(p_space, p_client);
  if p_rev is null then
    if exists (select 1 from public.space_items where id = p_id and space_id = p_space and archived_at is null
      and (client_id, kind, title, assignees, due_on) is not distinct from (p_client, p_kind, t, who, p_due)) then return; end if;
    if exists (select 1 from public.space_items where id = p_id) then raise exception using errcode = 'PT409', message = 'changed'; end if;
    insert into public.space_items (id, space_id, client_id, kind, title, assignees, due_on, created_by) values (p_id, p_space, p_client, p_kind, t, who, p_due, me);
  else
    i := space_private.item(p_space, p_id, me);
    if i.rev <> p_rev or i.archived_at is not null then raise exception using errcode = 'PT409', message = 'changed'; end if;
    update public.space_items set title = t, assignees = who, due_on = p_due, rev = rev + 1 where id = p_id;
  end if;
exception when check_violation or not_null_violation then raise exception using errcode = 'PT422', message = 'bad_item';
end $$;

-- p_from is the stage the person was looking at, so two people never move an item past each other. Already there = nothing to do.
create or replace function public.space_item_stage(p_space uuid, p_id uuid, p_from text, p_to text) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := space_private.enter(p_space); i public.space_items := space_private.item(p_space, p_id, me); fin boolean := p_to in ('delivered','done');
begin
  if i.archived_at is not null then raise exception using errcode = 'PT409', message = 'gone'; end if;
  if i.stage = p_to then return; end if;
  if i.stage is distinct from p_from then raise exception using errcode = 'PT409', message = 'changed'; end if;
  update public.space_items set stage = p_to, rev = rev + 1, deal_id = null,
    done_at = case when fin then now() end, done_on = case when fin then (now() at time zone 'Africa/Cairo')::date end, done_by = case when fin then me end
    where id = p_id;
exception when check_violation or not_null_violation then raise exception using errcode = 'PT422', message = 'bad_stage';
end $$;

-- «Delete» is archive. A finished item has to be reopened first, so a delivery never leaves the counter unseen.
create or replace function public.space_item_archive(p_space uuid, p_id uuid, p_on boolean) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := space_private.enter(p_space); i public.space_items := space_private.item(p_space, p_id, me);
begin
  if p_on and i.done_at is not null then raise exception using errcode = 'PT409', message = 'finished'; end if;
  update public.space_items set archived_at = case when p_on then now() end, rev = rev + 1 where id = p_id and (archived_at is null) = p_on;
end $$;

-- ---------- who may call what ----------
revoke execute on all functions in schema space_private from public, anon, authenticated;
grant execute on function space_private.mine(), space_private.owned(), space_private.me(uuid) to authenticated;
do $$
declare f regprocedure;
begin
  for f in select p.oid from pg_catalog.pg_proc p join pg_catalog.pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname like 'space\_%' loop
    execute format('revoke execute on function %s from public, anon, authenticated', f);
    execute format('grant execute on function %s to authenticated', f);
  end loop;
end $$;
grant execute on function public.space_invite_peek(text) to anon;
